"""Typed records exchanged by JARVIS stages.

The application stores scores and the evidence used to create them. A score
without its inputs is not a product-quality research result.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def as_jsonable(value: Any) -> Any:
    """Convert nested domain records into SQLite/JSON-friendly values."""

    if is_dataclass(value):
        return {key: as_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {str(key): as_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [as_jsonable(item) for item in value]
    return value


class AssetType(str, Enum):
    STOCK = "stock"
    ETF = "etf"
    ADR = "adr"
    CEF = "cef"


@dataclass(frozen=True)
class Instrument:
    ticker: str
    name: str
    asset_type: AssetType
    sector: str = "Unclassified"
    industry: str = ""
    leveraged_or_inverse: bool = False
    otc: bool = False
    enabled: bool = True


@dataclass(frozen=True)
class DataPoint:
    value: float | str | None
    source: str
    as_of: datetime | None
    label: str


@dataclass
class TechnicalSnapshot:
    ticker: str
    price: float
    as_of: datetime
    return_5d: float | None = None
    return_21d: float | None = None
    return_63d: float | None = None
    return_126d: float | None = None
    return_252d: float | None = None
    sma_50: float | None = None
    sma_150: float | None = None
    sma_200: float | None = None
    rsi_14: float | None = None
    atr_percent: float | None = None
    average_dollar_volume: float | None = None
    volume_ratio: float | None = None
    distance_from_52w_high: float | None = None
    relative_strength_63d: float | None = None
    volatility_contraction: float | None = None
    realized_volatility_21d: float | None = None
    realized_volatility_63d: float | None = None
    history_days: int = 0
    source: str = "yfinance"


@dataclass
class FundamentalSnapshot:
    ticker: str
    as_of: datetime
    revenue_growth: float | None = None
    earnings_growth: float | None = None
    gross_margin: float | None = None
    operating_margin: float | None = None
    profit_margin: float | None = None
    return_on_equity: float | None = None
    return_on_assets: float | None = None
    debt_to_equity: float | None = None
    current_ratio: float | None = None
    free_cashflow: float | None = None
    market_cap: float | None = None
    trailing_pe: float | None = None
    forward_pe: float | None = None
    peg_ratio: float | None = None
    price_to_book: float | None = None
    source: str = "yfinance"
    source_url: str | None = None


@dataclass(frozen=True)
class CatalystEvent:
    headline: str
    published_at: datetime | None
    source_name: str
    url: str
    categories: tuple[str, ...] = ()
    materiality: float = 0.0
    sentiment: float = 0.0


@dataclass
class BookScore:
    """One explainable framework assessment, from 0 to 100."""

    key: str
    title: str
    score: float | None
    weight: float
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)


@dataclass
class RiskAssessment:
    overall: float
    labels: list[str]
    thesis_breakers: list[str]
    suitability: str


@dataclass
class Candidate:
    instrument: Instrument
    technicals: TechnicalSnapshot
    fundamentals: FundamentalSnapshot | None
    catalysts: list[CatalystEvent]
    book_scores: list[BookScore]
    composite_score: float
    evidence_coverage: float
    status: str
    thesis: list[str]
    risks: RiskAssessment
    generated_at: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class OptionContract:
    """A single listed option contract from the research data source.

    The public fallback chain does not provide a reliable historical IV series
    or Greeks. Those intentionally remain absent rather than being estimated
    or silently fabricated.
    """

    ticker: str
    contract_symbol: str
    option_type: str
    expiration: str
    days_to_expiry: int
    strike: float
    bid: float
    ask: float
    midpoint: float
    last_price: float | None
    volume: int | None
    open_interest: int | None
    implied_volatility: float
    underlying_price: float
    spread_percent: float
    moneyness_percent: float
    iv_implied_move_percent: float
    iv_implied_move_dollars: float
    break_even: float


@dataclass
class OptionsSetup:
    """An auditable bullish-options research setup, not a trade instruction."""

    underlying_ticker: str
    underlying_name: str
    underlying_score: float
    underlying_evidence_coverage: float
    underlying_risk: float
    technical_readiness_score: float
    iv_value_score: float
    liquidity_score: float
    iv_to_realized_volatility: float
    setup_score: float
    status: str
    contract: OptionContract
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    generated_at: datetime = field(default_factory=utc_now)


@dataclass
class SectorRotation:
    ticker: str
    name: str
    sector: str
    return_21d: float | None
    return_63d: float | None
    relative_strength_63d: float | None
    score: float
    phase: str


@dataclass
class MarketRegime:
    as_of: datetime
    label: str
    score: float
    spy_above_200d: bool | None
    qqq_above_200d: bool | None
    breadth: float | None
    warnings: list[str] = field(default_factory=list)


@dataclass
class ScanResult:
    run_id: str
    generated_at: datetime
    config: dict[str, Any]
    regime: MarketRegime
    rotations: list[SectorRotation]
    candidates: list[Candidate]
    source_status: dict[str, str]
    option_setups: list[OptionsSetup] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
