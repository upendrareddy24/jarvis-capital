"""Public macro-data adapter (FRED zero-key CSV + Yahoo Finance fallback)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from urllib.request import Request, urlopen

import yfinance as yf


@dataclass(frozen=True)
class MacroSnapshot:
    as_of: datetime
    treasury_10y: float
    treasury_2y: float | None
    tbill_3m: float
    yield_curve_10y_2y: float | None
    vix: float | None
    vix_regime: str
    source: str

    def to_dict(self) -> dict:
        data = asdict(self)
        data["as_of"] = self.as_of.isoformat()
        return data


def _fetch_fred_latest(series_id: str) -> float | None:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    req = Request(url, headers={"User-Agent": "JarvisCapital/6.0"})
    try:
        with urlopen(req, timeout=6) as resp:
            text = resp.read().decode("utf-8", errors="ignore")
        for line in reversed(text.strip().splitlines()[1:]):
            parts = line.split(",")
            if len(parts) != 2:
                continue
            try:
                val = float(parts[1])
                return val
            except ValueError:
                continue
    except Exception:
        return None
    return None


def _yahoo_last(symbol: str) -> float | None:
    try:
        hist = yf.Ticker(symbol).history(period="5d", interval="1d", progress=False)
        if hist is not None and not hist.empty and "Close" in hist.columns:
            val = float(hist["Close"].dropna().iloc[-1])
            return val
    except Exception:
        return None
    return None


def fetch_macro_snapshot() -> MacroSnapshot:
    """Fetch 10Y, 2Y, 3M Treasury yields and VIX without requiring API keys."""

    dgs10 = _fetch_fred_latest("DGS10")
    dgs2 = _fetch_fred_latest("DGS2")
    dtb3 = _fetch_fred_latest("DTB3")
    vix = _fetch_fred_latest("VIXCLS")
    source_parts: list[str] = []

    if dgs10 is not None:
        source_parts.append("FRED")
    else:
        tnx = _yahoo_last("^TNX")
        if tnx is not None:
            dgs10 = round(tnx, 2)
            source_parts.append("Yahoo ^TNX")

    if dtb3 is None:
        irx = _yahoo_last("^IRX")
        if irx is not None:
            dtb3 = round(irx, 2)

    if vix is None:
        vix_yf = _yahoo_last("^VIX")
        if vix_yf is not None:
            vix = round(vix_yf, 2)
            if "Yahoo" not in " ".join(source_parts):
                source_parts.append("Yahoo ^VIX")

    t10 = round(dgs10, 2) if dgs10 is not None else 4.25
    t3m = round(dtb3, 2) if dtb3 is not None else 4.30
    t2 = round(dgs2, 2) if dgs2 is not None else None
    curve = round(t10 - t2, 2) if t2 is not None else None

    if vix is None:
        vix_regime = "UNAVAILABLE"
    elif vix < 15:
        vix_regime = "LOW VOLATILITY (COMPLACENT)"
    elif vix < 22:
        vix_regime = "NORMAL INSTITUTIONAL REGIME"
    elif vix < 30:
        vix_regime = "ELEVATED CAUTION"
    else:
        vix_regime = "STRESS / HIGH VOLATILITY"

    return MacroSnapshot(
        as_of=datetime.now(timezone.utc),
        treasury_10y=t10,
        treasury_2y=t2,
        tbill_3m=t3m,
        yield_curve_10y_2y=curve,
        vix=round(vix, 2) if vix is not None else None,
        vix_regime=vix_regime,
        source=" + ".join(source_parts) if source_parts else "Default macro baseline",
    )
