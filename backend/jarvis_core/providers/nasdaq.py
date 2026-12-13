"""Nasdaq public quote, daily chart, and 3-12M option-chain fallback adapter (zero-key)."""

from __future__ import annotations

import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Origin": "https://www.nasdaq.com",
    "Referer": "https://www.nasdaq.com/",
}

_KNOWN_ETFS = {
    "SPY", "QQQ", "IWM", "DIA", "XLK", "XLC", "XLY", "XLP", "XLF", "XLV",
    "XLI", "XLE", "XLB", "XLU", "XLRE", "SMH", "SOXX", "IGV", "XBI", "IBB",
    "KRE", "XRT", "ITA", "URA", "COPX", "GLD", "SLV", "TLT", "HYG", "LQD",
}

_OCC_RE = re.compile(r"--(\d{6})[cp]", re.IGNORECASE)


def _money(val: object) -> float | None:
    if val is None:
        return None
    s = str(val).replace("$", "").replace(",", "").strip()
    if not s or s in {"--", "N/A"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _bs_call_price(spot: float, strike: float, t: float, r: float, sigma: float) -> float:
    if t <= 0 or sigma <= 0 or spot <= 0 or strike <= 0:
        return max(0.0, spot - strike)
    sqrt_t = math.sqrt(t)
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma * sigma) * t) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    return spot * _norm_cdf(d1) - strike * math.exp(-r * t) * _norm_cdf(d2)


def _solve_implied_vol(spot: float, strike: float, dte: int, mid: float, r: float = 0.0425) -> float | None:
    t = max(dte, 1) / 365.0
    intrinsic = max(0.0, spot - strike * math.exp(-r * t))
    if mid <= intrinsic + 0.01 or spot <= 0 or strike <= 0:
        return None
    low, high = 0.04, 2.50
    for _ in range(32):
        mid_iv = 0.5 * (low + high)
        price = _bs_call_price(spot, strike, t, r, mid_iv)
        if price < mid:
            low = mid_iv
        else:
            high = mid_iv
    iv = 0.5 * (low + high)
    return round(iv, 4) if 0.04 < iv < 2.49 else None


def fetch_nasdaq_history(ticker: str, asset_type: str = "stock", days: int = 500) -> pd.DataFrame | None:
    """Fetch daily OHLCV bars from Nasdaq's public chart endpoint."""

    sym = ticker.upper().strip()
    assetclass = "etf" if (asset_type == "etf" or sym in _KNOWN_ETFS) else "stocks"
    to_dt = date.today()
    from_dt = to_dt - timedelta(days=days)
    url = (
        f"https://api.nasdaq.com/api/quote/{quote(sym)}/chart"
        f"?assetclass={assetclass}&fromdate={from_dt.isoformat()}&todate={to_dt.isoformat()}"
    )
    try:
        with urlopen(Request(url, headers=_HEADERS), timeout=8) as resp:
            payload = json.load(resp)
        points = ((payload.get("data") or {}).get("chart")) or []
    except Exception:
        return None

    rows = []
    dates = []
    for p in points:
        z = p.get("z") or {}
        o = _money(z.get("open"))
        h = _money(z.get("high"))
        l = _money(z.get("low"))
        c = _money(z.get("close"))
        v = _money(z.get("volume")) or 0.0
        ts = p.get("x")
        if c is None or ts is None:
            continue
        dates.append(datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc))
        rows.append({"Open": o or c, "High": h or c, "Low": l or c, "Close": c, "Volume": v})
    if not rows:
        return None
    return pd.DataFrame(rows, index=pd.DatetimeIndex(dates))


def fetch_nasdaq_option_chains_window(
    ticker: str,
    spot_price: float,
    min_dte: int = 85,
    max_dte: int = 370,
    risk_free_rate: float = 0.0425,
) -> list[tuple[str, pd.DataFrame]]:
    """Fetch 3-12M call chains directly from Nasdaq in 1 call and solve IV from midpoint."""

    sym = quote(ticker.upper().strip())
    today = date.today()
    from_dt = (today + timedelta(days=min_dte)).isoformat()
    to_dt = (today + timedelta(days=max_dte)).isoformat()
    url = (
        f"https://api.nasdaq.com/api/quote/{sym}/option-chain"
        f"?assetclass=stocks&fromdate={from_dt}&todate={to_dt}&money=at&limit=300"
    )
    try:
        with urlopen(Request(url, headers=_HEADERS), timeout=10) as resp:
            payload = json.load(resp)
        data = payload.get("data") or {}
        rows = ((data.get("table") or {}).get("rows")) or []
    except Exception:
        return []

    by_exp: dict[str, list[dict]] = {}
    for row in rows:
        strike = _money(row.get("strike"))
        bid = _money(row.get("c_Bid"))
        ask = _money(row.get("c_Ask"))
        if strike is None or bid is None or ask is None or bid <= 0 or ask < bid:
            continue
        drill = str(row.get("drillDownURL") or "")
        m = _OCC_RE.search(drill)
        if not m:
            continue
        yymmdd = m.group(1)
        try:
            exp_date = datetime.strptime(yymmdd, "%y%m%d").date()
        except ValueError:
            continue
        dte = (exp_date - today).days
        if not (min_dte <= dte <= max_dte):
            continue
        mid = 0.5 * (bid + ask)
        iv = _solve_implied_vol(spot_price, strike, dte, mid, risk_free_rate)
        if iv is None:
            continue
        exp_iso = exp_date.isoformat()
        by_exp.setdefault(exp_iso, []).append(
            {
                "contractSymbol": f"{ticker.upper()}{yymmdd}C{int(round(strike * 1000)):08d}",
                "strike": strike,
                "bid": bid,
                "ask": ask,
                "lastPrice": _money(row.get("c_Last")),
                "volume": _money(row.get("c_Volume")) or 0,
                "openInterest": _money(row.get("c_Openinterest")) or 0,
                "impliedVolatility": iv,
            }
        )

    return [(exp, pd.DataFrame(items)) for exp, items in sorted(by_exp.items())]


def fetch_nasdaq_option_calls(ticker: str, expiration: str) -> pd.DataFrame:
    """Fallback call option chain from Nasdaq public endpoint for one expiration."""

    sym = quote(ticker.upper().strip())
    url = (
        f"https://api.nasdaq.com/api/quote/{sym}/option-chain"
        f"?assetclass=stocks&fromdate={quote(expiration)}&todate={quote(expiration)}&money=at&limit=200"
    )
    try:
        with urlopen(Request(url, headers=_HEADERS), timeout=8) as resp:
            payload = json.load(resp)
        rows = (((payload.get("data") or {}).get("table") or {}).get("rows")) or []
    except Exception:
        return pd.DataFrame()

    records: list[dict] = []
    for row in rows:
        strike = _money(row.get("strike"))
        bid = _money(row.get("c_Bid"))
        ask = _money(row.get("c_Ask"))
        if strike is None or bid is None or ask is None or bid <= 0:
            continue
        records.append(
            {
                "contractSymbol": f"{ticker.upper()}-{expiration}-{strike:g}-C",
                "strike": strike,
                "bid": bid,
                "ask": ask,
                "lastPrice": _money(row.get("c_Last")),
                "volume": _money(row.get("c_Volume")) or 0,
                "openInterest": _money(row.get("c_Openinterest")) or 0,
                "impliedVolatility": float("nan"),
            }
        )
    return pd.DataFrame(records)
