"""Plug-and-play paid data adapters (Financial Modeling Prep & Polygon.io/Massive)
plus transparent cost/value catalog for future subscription upgrades.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ProviderCatalogItem:
    id: str
    name: str
    tier: str
    monthly_cost: str
    affordability_score: int  # 1-10
    value_score: int  # 1-10
    best_for: str
    data_coverage: list[str]
    limitations: str
    env_var: str | None
    recommended: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


PROVIDER_CATALOG: tuple[ProviderCatalogItem, ...] = (
    ProviderCatalogItem(
        id="free_hybrid",
        name="Yahoo Finance + SEC EDGAR + FRED + Nasdaq + RSS",
        tier="Free Tier ($0/mo)",
        monthly_cost="$0 / month",
        affordability_score=10,
        value_score=9,
        best_for="Zero-cost daily research, 10-K/Form 4 verification, macro yields, & EOD options",
        data_coverage=[
            "OHLCV daily bars & adjusted close (yfinance + Yahoo chart API)",
            "SEC EDGAR Form 4 insider buys/sells & 10-K/10-Q/8-K filings",
            "FRED live 10Y/2Y/3M Treasury yields & VIX",
            "Current option chain snapshots (Yahoo Finance + Nasdaq fallback)",
            "Catalyst headlines (Google News & Yahoo Finance RSS)",
        ],
        limitations="Delayed EOD quotes, no historical IV Rank series, public rate limits on large scans.",
        env_var=None,
        recommended=True,
    ),
    ProviderCatalogItem(
        id="fmp",
        name="Financial Modeling Prep (FMP)",
        tier="Paid Upgrade — Best Overall Value for Buffett/Munger/Ackman",
        monthly_cost="$0 free (250/day) | Starter ~$19–$29/mo",
        affordability_score=9,
        value_score=10,
        best_for="Deep multi-year fundamentals: ROIC, Owner Earnings DCF, FCF history, balance sheets",
        data_coverage=[
            "30+ years standardized Income, Balance Sheet & Cash Flow statements",
            "Pre-computed ROIC, FCF Yield, EV/EBIT, & Graham/Altman ratios",
            "Analyst consensus estimates, earnings surprises & institutional 13F",
            "300 calls/minute on Starter plan (~$19/mo annual or $29/mo monthly)",
        ],
        limitations="Does not specialize in granular options chains or live Greeks.",
        env_var="FMP_API_KEY",
        recommended=True,
    ),
    ProviderCatalogItem(
        id="polygon",
        name="Polygon.io (Massive)",
        tier="Paid Upgrade — Best for Live Options Chains & Greeks",
        monthly_cost="$0 free (5/min) | Stocks $29/mo | Options Starter separate",
        affordability_score=7,
        value_score=8,
        best_for="Real-time/historical options chains, exchange Greeks, open interest & tick bars",
        data_coverage=[
            "Full US Options chain snapshots with exchange Greeks & IV",
            "Unlimited API calls, minute/second aggregates & flat files",
            "WebSocket live streaming & corporate actions",
        ],
        limitations="Asset classes are siloed (Stocks and Options require separate subscriptions).",
        env_var="POLYGON_API_KEY",
        recommended=False,
    ),
    ProviderCatalogItem(
        id="tradier",
        name="Tradier Brokerage / Market API",
        tier="Alternative — Low-Cost Options Chains + Live Greeks",
        monthly_cost="$0–$10/mo (with funded account or sandbox)",
        affordability_score=9,
        value_score=8,
        best_for="Live ORATS-powered options Greeks & chains for active options traders",
        data_coverage=[
            "Live option chains with Greeks (Delta, Gamma, Theta, Vega, Rho)",
            "Real-time equity quotes & historical bars",
        ],
        limitations="Requires opening/linking a Tradier brokerage or developer account.",
        env_var="TRADIER_ACCESS_TOKEN",
        recommended=False,
    ),
)


def _fetch_json(url: str) -> Any:
    req = Request(url, headers={"User-Agent": "JarvisCapital/6.0", "Accept": "application/json"})
    with urlopen(req, timeout=8) as resp:
        return json.load(resp)


class FMPAdapter:
    """Financial Modeling Prep adapter (activated automatically when FMP_API_KEY is set)."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = (api_key or os.getenv("FMP_API_KEY", "")).strip()

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def test_connection(self) -> dict[str, Any]:
        if not self.configured:
            return {"ok": False, "provider": "fmp", "message": "FMP_API_KEY is not configured."}
        try:
            url = f"https://financialmodelingprep.com/stable/profile?symbol=AAPL&apikey={quote(self.api_key)}"
            data = _fetch_json(url)
            if isinstance(data, list) and data:
                return {"ok": True, "provider": "fmp", "message": "FMP connection verified (AAPL profile loaded)."}
            return {"ok": False, "provider": "fmp", "message": f"Unexpected FMP response: {str(data)[:140]}"}
        except Exception as exc:
            return {"ok": False, "provider": "fmp", "message": f"FMP check failed: {exc}"}

    def fetch_key_metrics(self, ticker: str) -> dict[str, Any] | None:
        if not self.configured:
            return None
        try:
            url = (
                f"https://financialmodelingprep.com/stable/key-metrics-ttm"
                f"?symbol={quote(ticker.upper())}&apikey={quote(self.api_key)}"
            )
            data = _fetch_json(url)
            if isinstance(data, list) and data:
                return data[0]
        except Exception:
            return None
        return None


class PolygonAdapter:
    """Polygon.io / Massive adapter (activated automatically when POLYGON_API_KEY is set)."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = (api_key or os.getenv("POLYGON_API_KEY", "")).strip()

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def test_connection(self) -> dict[str, Any]:
        if not self.configured:
            return {"ok": False, "provider": "polygon", "message": "POLYGON_API_KEY is not configured."}
        try:
            url = f"https://api.polygon.io/v2/aggs/ticker/SPY/prev?adjusted=true&apiKey={quote(self.api_key)}"
            data = _fetch_json(url)
            if data.get("status") in {"OK", "DELAYED"}:
                return {"ok": True, "provider": "polygon", "message": "Polygon.io / Massive connection verified."}
            return {"ok": False, "provider": "polygon", "message": str(data.get("error") or data)[:140]}
        except Exception as exc:
            return {"ok": False, "provider": "polygon", "message": f"Polygon check failed: {exc}"}
