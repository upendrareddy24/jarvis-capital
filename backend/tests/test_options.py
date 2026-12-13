from datetime import date, datetime, timezone
from uuid import uuid4

import pandas as pd

from jarvis_core.config import OptionRules
from jarvis_core.models import (
    AssetType,
    FundamentalSnapshot,
    Instrument,
    MarketRegime,
    ScanResult,
    TechnicalSnapshot,
)
from jarvis_core.options import eligible_expirations, research_bullish_calls
from jarvis_core.scoring import score_candidate
from jarvis_core.storage import ResearchLedger


AS_OF = datetime(2026, 9, 8, tzinfo=timezone.utc)
EXPIRATION = "2026-11-20"
REGIME = MarketRegime(
    as_of=AS_OF,
    label="CONSTRUCTIVE / SELECTIVE",
    score=65,
    spy_above_200d=True,
    qqq_above_200d=True,
    breadth=60,
)


def candidate():
    technicals = TechnicalSnapshot(
        ticker="TEST",
        price=100,
        as_of=AS_OF,
        return_5d=3,
        return_21d=8,
        return_63d=20,
        return_126d=30,
        return_252d=50,
        sma_50=95,
        sma_150=90,
        sma_200=80,
        rsi_14=62,
        atr_percent=2.5,
        average_dollar_volume=100_000_000,
        volume_ratio=1.6,
        distance_from_52w_high=-5,
        relative_strength_63d=12,
        volatility_contraction=0.30,
        realized_volatility_21d=0.19,
        realized_volatility_63d=0.20,
        history_days=300,
    )
    fundamentals = FundamentalSnapshot(
        ticker="TEST",
        as_of=AS_OF,
        revenue_growth=0.25,
        earnings_growth=0.30,
        gross_margin=0.60,
        operating_margin=0.25,
        profit_margin=0.20,
        return_on_equity=0.25,
        return_on_assets=0.15,
        debt_to_equity=50,
        current_ratio=1.8,
        free_cashflow=1_000_000,
        market_cap=10_000_000_000,
        trailing_pe=18,
        forward_pe=16,
        peg_ratio=1.1,
        price_to_book=2.5,
    )
    return score_candidate(
        Instrument("TEST", "Test Company", AssetType.STOCK, "Technology"),
        technicals,
        fundamentals,
        [],
        REGIME,
    )


def valid_chain() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "contractSymbol": "TEST261120C00102000",
                "strike": 102.0,
                "bid": 4.50,
                "ask": 4.70,
                "lastPrice": 4.60,
                "volume": 350,
                "openInterest": 1_200,
                "impliedVolatility": 0.22,
            }
        ]
    )


def test_options_research_uses_iv_to_realized_volatility_not_an_invented_iv_rank() -> None:
    setups = research_bullish_calls(
        candidate(),
        [(EXPIRATION, valid_chain())],
        OptionRules(enabled=True),
        market_regime_score=65,
        as_of=date(2026, 9, 8),
    )

    assert len(setups) == 1
    setup = setups[0]
    assert setup.contract.option_type == "CALL"
    assert setup.contract.days_to_expiry == 73
    assert setup.iv_to_realized_volatility == 1.1
    assert setup.contract.spread_percent < 10
    assert any("IV Rank and IV percentile" in warning for warning in setup.warnings)


def test_options_research_rejects_wide_spreads_and_expensive_iv_context() -> None:
    chain = pd.concat(
        [
            valid_chain().assign(ask=6.50),
            valid_chain().assign(contractSymbol="TEST261120C00104000", strike=104.0, impliedVolatility=0.40),
        ],
        ignore_index=True,
    )
    setups = research_bullish_calls(
        candidate(),
        [(EXPIRATION, chain)],
        OptionRules(enabled=True),
        market_regime_score=65,
        as_of=date(2026, 9, 8),
    )

    assert not setups


def test_expiration_filter_respects_the_swing_horizon() -> None:
    rules = OptionRules(minimum_days_to_expiry=45, maximum_days_to_expiry=120)
    assert eligible_expirations(
        ["2026-09-18", "2026-10-23", "2026-11-20", "2027-02-19"],
        rules,
        as_of=date(2026, 9, 8),
    ) == ["2026-10-23", "2026-11-20"]


def test_option_research_is_persisted_with_its_parent_scan(tmp_path) -> None:
    option_setup = research_bullish_calls(
        candidate(),
        [(EXPIRATION, valid_chain())],
        OptionRules(enabled=True),
        market_regime_score=65,
        as_of=date(2026, 9, 8),
    )[0]
    database_path = tmp_path / "jarvis_options_test.db"
    result = ScanResult(
        run_id=str(uuid4()),
        generated_at=AS_OF,
        config={"database_path": str(database_path)},
        regime=REGIME,
        rotations=[],
        candidates=[candidate()],
        source_status={"Options": "Test source"},
        option_setups=[option_setup],
    )

    ledger = ResearchLedger(database_path)
    ledger.save(result)
    persisted = ledger.option_leaderboard(result.run_id)

    assert len(persisted) == 1
    assert persisted[0]["contract_symbol"] == "TEST261120C00102000"
