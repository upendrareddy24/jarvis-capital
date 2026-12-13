"""Runtime configuration for the JARVIS research application.

No credential belongs in this file. Environment variables are intentionally
used for optional data-provider settings so the repository remains safe to
share.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
DEFAULT_UNIVERSE_PATH = DATA_DIR / "universe_seed.csv"
DEFAULT_SEED_BOARD_PATH = DATA_DIR / "seed_board.json"
DEFAULT_DATABASE_PATH = Path(
    os.getenv(
        "JARVIS_DB_PATH",
        "/tmp/jarvis_v5.db" if os.getenv("VERCEL") else str(DATA_DIR / "jarvis_v5.db"),
    )
)


@dataclass(frozen=True)
class LiquidityRules:
    """Minimum standards for an idea that may appear in the public rank."""

    minimum_price: float = 5.0
    minimum_average_dollar_volume: float = 10_000_000.0
    minimum_history_days: int = 252
    allow_etfs: bool = True
    allow_leveraged_or_inverse_etfs: bool = False
    allow_otc: bool = False


@dataclass(frozen=True)
class OptionRules:
    """Guardrails for long-call research on 1–6 month bullish swing ideas.

    These are quality filters, not an options strategy or a recommendation to
    trade. They intentionally require both a strong underlying and a liquid
    listed contract before anything is ranked.
    """

    enabled: bool = False
    minimum_days_to_expiry: int = 45
    maximum_days_to_expiry: int = 180
    maximum_underlyings: int = 12
    contracts_per_underlying: int = 3
    minimum_open_interest: int = 500
    maximum_bid_ask_spread_percent: float = 10.0
    minimum_moneyness_percent: float = -5.0
    maximum_moneyness_percent: float = 8.0
    maximum_iv_to_realized_volatility: float = 1.35
    minimum_underlying_composite_score: float = 65.0
    minimum_underlying_evidence_coverage: float = 70.0
    maximum_underlying_risk: float = 55.0
    minimum_market_regime_score: float = 55.0


@dataclass(frozen=True)
class ScanConfig:
    """A reproducible scan request.

    universe_path can point to a licensed, point-in-time universe export in
    production. The bundled seed file is deliberately a liquid demo universe,
    not a claim to cover every broker-eligible security.
    """

    universe_path: Path = DEFAULT_UNIVERSE_PATH
    database_path: Path = DEFAULT_DATABASE_PATH
    max_instruments: int | None = None
    minimum_composite_score: float = 55.0
    top_fundamental_research_count: int = 30
    top_catalyst_research_count: int = 20
    lookback_period: str = "2y"
    liquidity: LiquidityRules = field(default_factory=LiquidityRules)
    options: OptionRules = field(default_factory=OptionRules)
    include_catalysts: bool = True
