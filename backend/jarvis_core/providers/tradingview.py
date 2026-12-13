"""TradingView public scanner adapter (zero-key, 1-request batch fundamentals)."""

from __future__ import annotations

import json
from typing import Iterable
from urllib.request import Request, urlopen

from ..models import FundamentalSnapshot, utc_now

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Content-Type": "application/json",
    "Origin": "https://www.tradingview.com",
    "Referer": "https://www.tradingview.com/",
}

_COLUMNS = [
    "name",
    "close",
    "market_cap_basic",
    "price_earnings_ttm",
    "price_earnings_forward_ttm",
    "price_book_fq",
    "free_cash_flow_ttm",
    "return_on_equity",
    "return_on_assets",
    "gross_margin",
    "operating_margin",
    "net_margin",
    "debt_to_equity",
    "current_ratio",
    "total_revenue_yoy_growth_ttm",
    "earnings_per_share_diluted_yoy_growth_ttm",
    "price_earnings_growth_ttm",
]


def _num(val: object) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _pct_to_dec(val: object) -> float | None:
    n = _num(val)
    return (n / 100.0) if n is not None else None


def batch_tradingview_fundamentals(tickers: Iterable[str]) -> dict[str, FundamentalSnapshot]:
    """Fetch standardized fundamentals for up to 200 US tickers in one fast HTTP call."""

    syms = [t.upper().strip() for t in dict.fromkeys(tickers) if t]
    if not syms:
        return {}

    body = json.dumps(
        {
            "filter": [{"left": "name", "operation": "in_range", "right": syms}],
            "columns": _COLUMNS,
            "range": [0, max(len(syms) * 2, 100)],
        }
    ).encode("utf-8")

    try:
        req = Request("https://scanner.tradingview.com/america/scan", data=body, headers=_HEADERS)
        with urlopen(req, timeout=10) as resp:
            payload = json.load(resp)
    except Exception:
        return {}

    now = utc_now()
    out: dict[str, FundamentalSnapshot] = {}
    for row in payload.get("data") or []:
        vals = row.get("d") or []
        if len(vals) < len(_COLUMNS):
            continue
        sym = str(vals[0] or "").upper().strip()
        if not sym or sym in out:
            continue

        d_to_e = _num(vals[12])
        # TradingView debt_to_equity is ratio (0.28 = 28%); Yahoo uses percentage (28.0)
        d_to_e_pct = (d_to_e * 100.0) if d_to_e is not None else None

        out[sym] = FundamentalSnapshot(
            ticker=sym,
            as_of=now,
            revenue_growth=_pct_to_dec(vals[14]),
            earnings_growth=_pct_to_dec(vals[15]),
            gross_margin=_pct_to_dec(vals[9]),
            operating_margin=_pct_to_dec(vals[10]),
            profit_margin=_pct_to_dec(vals[11]),
            return_on_equity=_pct_to_dec(vals[7]),
            return_on_assets=_pct_to_dec(vals[8]),
            debt_to_equity=d_to_e_pct,
            current_ratio=_num(vals[13]),
            free_cashflow=_num(vals[6]),
            market_cap=_num(vals[2]),
            trailing_pe=_num(vals[3]),
            forward_pe=_num(vals[4]),
            peg_ratio=_num(vals[16]),
            price_to_book=_num(vals[5]),
            source="TradingView Scanner + SEC",
            source_url=f"https://www.tradingview.com/symbols/{sym}/",
        )
    return out
