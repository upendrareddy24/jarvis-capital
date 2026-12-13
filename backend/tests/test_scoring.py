from datetime import datetime, timezone

from jarvis_core.models import AssetType, FundamentalSnapshot, Instrument, MarketRegime, TechnicalSnapshot
from jarvis_core.scoring import score_candidate, score_minervini


NOW = datetime(2026, 9, 8, tzinfo=timezone.utc)
REGIME = MarketRegime(
    as_of=NOW,
    label="CONSTRUCTIVE / SELECTIVE",
    score=62,
    spy_above_200d=True,
    qqq_above_200d=True,
    breadth=58,
)


def strong_technicals() -> TechnicalSnapshot:
    return TechnicalSnapshot(
        ticker="TEST",
        price=100,
        as_of=NOW,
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
        history_days=300,
    )


def complete_fundamentals() -> FundamentalSnapshot:
    return FundamentalSnapshot(
        ticker="TEST",
        as_of=NOW,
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


def test_minervini_rewards_a_valid_trend_template() -> None:
    score = score_minervini(strong_technicals())
    assert score.score is not None
    assert score.score >= 90
    assert "Price > 50D > 150D > 200D trend template." in score.evidence


def test_missing_fundamentals_cannot_become_high_conviction() -> None:
    candidate = score_candidate(
        Instrument("TEST", "Test Company", AssetType.STOCK, "Technology"),
        strong_technicals(),
        None,
        [],
        REGIME,
    )
    assert candidate.evidence_coverage < 70
    assert candidate.status == "RESEARCH — INCOMPLETE EVIDENCE"


def test_complete_evidence_is_visible_in_coverage() -> None:
    candidate = score_candidate(
        Instrument("TEST", "Test Company", AssetType.STOCK, "Technology"),
        strong_technicals(),
        complete_fundamentals(),
        [],
        REGIME,
    )
    assert candidate.evidence_coverage == 100
    assert candidate.composite_score > 70
