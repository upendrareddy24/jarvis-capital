"""SEC EDGAR zero-key adapter for Form 4 insider buying and primary filings.

Assimilates the compliant SEC EDGAR User-Agent pattern from OpenTerminal & edgartools.
"""

from __future__ import annotations

import json
import os
import threading
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from typing import Any
from urllib.request import Request, urlopen


def _user_agent() -> str:
    contact = os.getenv("SEC_EDGAR_CONTACT", "research@upendrareddy24.local").strip()
    return f"JarvisCapital/6.0 ({contact})"


_CIK_LOCK = threading.Lock()
_CIK_MAP: dict[str, str] | None = None


@dataclass(frozen=True)
class SecFilingRef:
    form: str
    filing_date: str
    accession_number: str
    primary_document: str
    url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class InsiderTrade:
    filing_date: str
    transaction_date: str
    owner_name: str
    owner_title: str
    is_director: bool
    is_officer: bool
    transaction_code: str  # P = open-market buy, S = open-market sale
    acquired_disposed: str
    shares: float | None
    price_per_share: float | None
    value: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SecSummary:
    ticker: str
    cik: str | None
    recent_filings: list[SecFilingRef]
    insider_trades: list[InsiderTrade]
    open_market_buys_count: int
    open_market_buys_value: float
    open_market_sells_count: int
    source_status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "cik": self.cik,
            "recent_filings": [f.to_dict() for f in self.recent_filings],
            "insider_trades": [t.to_dict() for t in self.insider_trades],
            "open_market_buys_count": self.open_market_buys_count,
            "open_market_buys_value": round(self.open_market_buys_value, 2),
            "open_market_sells_count": self.open_market_sells_count,
            "source_status": self.source_status,
        }


def _edgar_json(url: str) -> Any:
    req = Request(url, headers={"User-Agent": _user_agent(), "Accept": "application/json"})
    with urlopen(req, timeout=8) as resp:
        return json.load(resp)


def resolve_cik(ticker: str) -> str | None:
    global _CIK_MAP
    sym = ticker.upper().strip()
    with _CIK_LOCK:
        if _CIK_MAP is None:
            try:
                data = _edgar_json("https://www.sec.gov/files/company_tickers.json")
                mapping: dict[str, str] = {}
                for row in data.values():
                    t = str(row.get("ticker", "")).upper().strip()
                    cik = row.get("cik_str")
                    if t and cik is not None:
                        mapping[t] = str(cik).zfill(10)
                _CIK_MAP = mapping
            except Exception:
                _CIK_MAP = {}
    return _CIK_MAP.get(sym) if _CIK_MAP else None


def _num(text: str | None) -> float | None:
    if text is None:
        return None
    try:
        return float(text.strip())
    except (ValueError, TypeError):
        return None


def _parse_form4_xml(cik: str, accession_number: str, filing_date: str, primary_doc: str) -> list[InsiderTrade]:
    acc_clean = accession_number.replace("-", "")
    filename = primary_doc.split("/")[-1]
    if not filename:
        return []
    url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_clean}/{filename}"
    try:
        req = Request(url, headers={"User-Agent": _user_agent()})
        with urlopen(req, timeout=7) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
    except Exception:
        return []

    owner_name = (root.findtext(".//reportingOwnerId/rptOwnerName") or "Unknown").strip()
    is_director = (root.findtext(".//reportingOwnerRelationship/isDirector") or "").strip().lower() in {"1", "true"}
    is_officer = (root.findtext(".//reportingOwnerRelationship/isOfficer") or "").strip().lower() in {"1", "true"}
    owner_title = (root.findtext(".//reportingOwnerRelationship/officerTitle") or "").strip()

    trades: list[InsiderTrade] = []
    for tx in root.findall(".//nonDerivativeTable/nonDerivativeTransaction"):
        code = (tx.findtext(".//transactionCoding/transactionCode") or "?").strip().upper()
        acq = (tx.findtext(".//transactionAmounts/transactionAcquiredDisposedCode/value") or "").strip().upper()
        shares = _num(tx.findtext(".//transactionAmounts/transactionShares/value"))
        price = _num(tx.findtext(".//transactionAmounts/transactionPricePerShare/value"))
        tx_date = (tx.findtext(".//transactionDate/value") or filing_date).strip()
        value = round(shares * price, 2) if shares is not None and price is not None else None
        trades.append(
            InsiderTrade(
                filing_date=filing_date,
                transaction_date=tx_date,
                owner_name=owner_name,
                owner_title=owner_title or ("Director" if is_director else "Insider"),
                is_director=is_director,
                is_officer=is_officer,
                transaction_code=code,
                acquired_disposed=acq,
                shares=shares,
                price_per_share=price,
                value=value,
            )
        )
    return trades


def fetch_sec_summary(ticker: str, max_form4: int = 4) -> SecSummary:
    """Fetch recent 10-K/10-Q/8-K links and Form 4 open-market insider trades."""

    cik = resolve_cik(ticker)
    if not cik:
        return SecSummary(
            ticker=ticker.upper(),
            cik=None,
            recent_filings=[],
            insider_trades=[],
            open_market_buys_count=0,
            open_market_buys_value=0.0,
            open_market_sells_count=0,
            source_status="CIK unavailable (ETF/ADR or lookup offline)",
        )

    try:
        sub = _edgar_json(f"https://data.sec.gov/submissions/CIK{cik}.json")
        recent = (sub.get("filings") or {}).get("recent") or {}
        forms = recent.get("form") or []
        dates = recent.get("filingDate") or []
        accessions = recent.get("accessionNumber") or []
        docs = recent.get("primaryDocument") or []
    except Exception as exc:
        return SecSummary(
            ticker=ticker.upper(),
            cik=cik,
            recent_filings=[],
            insider_trades=[],
            open_market_buys_count=0,
            open_market_buys_value=0.0,
            open_market_sells_count=0,
            source_status=f"SEC EDGAR unavailable: {exc}",
        )

    filings: list[SecFilingRef] = []
    form4_refs: list[tuple[str, str, str]] = []
    for form, fdate, acc, doc in zip(forms, dates, accessions, docs):
        form_u = str(form).upper()
        if form_u in {"10-K", "10-Q", "8-K"} and len(filings) < 5:
            acc_clean = str(acc).replace("-", "")
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_clean}/{doc}"
            filings.append(
                SecFilingRef(
                    form=form_u,
                    filing_date=str(fdate),
                    accession_number=str(acc),
                    primary_document=str(doc),
                    url=url,
                )
            )
        elif form_u == "4" and len(form4_refs) < max_form4:
            form4_refs.append((str(acc), str(fdate), str(doc)))
        if len(filings) >= 5 and len(form4_refs) >= max_form4:
            break

    trades: list[InsiderTrade] = []
    for acc, fdate, doc in form4_refs:
        trades.extend(_parse_form4_xml(cik, acc, fdate, doc))

    buys = [t for t in trades if t.transaction_code == "P" and t.acquired_disposed == "A"]
    sells = [t for t in trades if t.transaction_code == "S" and t.acquired_disposed == "D"]
    buys_val = sum(t.value or 0.0 for t in buys)

    return SecSummary(
        ticker=ticker.upper(),
        cik=cik,
        recent_filings=filings,
        insider_trades=trades[:10],
        open_market_buys_count=len(buys),
        open_market_buys_value=buys_val,
        open_market_sells_count=len(sells),
        source_status="SEC EDGAR Live",
    )
