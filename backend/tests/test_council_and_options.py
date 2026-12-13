from datetime import date, datetime, timedelta, timezone

import pandas as pd
from fastapi.testclient import TestClient

from jarvis_core.council import evaluate_ackman, evaluate_buffett, evaluate_munger
from jarvis_core.kev_engine import evaluate_kev_system_one
from jarvis_core.models import (
    AssetType,
    FundamentalSnapshot,
    Instrument,
    MarketRegime,
    ScanResult,
    TechnicalSnapshot,
)
from jarvis_core.options_pro import bs_call_metrics, build_payoff_curve, screen_3_to_12m_options
from jarvis_core.providers.macro import MacroSnapshot
from jarvis_core.providers.sec_edgar import SecFilingRef, SecSummary
from jarvis_core.scoring import score_candidate
from jarvis_core.top_five import finalize_top_five_boards
from main import app


NOW = datetime(2026, 9, 8, tzinfo=timezone.utc)
REGIME = MarketRegime(
    as_of=NOW,
    label="FAVORABLE RISK-ON",
    score=75.0,
    spy_above_200d=True,
    qqq_above_200d=True,
    breadth=68.0,
)
MACRO = MacroSnapshot(
    as_of=NOW,
    treasury_10y=4.20,
    treasury_2y=3.95,
    tbill_3m=4.30,
    yield_curve_10y_2y=0.25,
    vix=16.5,
    vix_regime="NORMAL INSTITUTIONAL REGIME",
    source="Test",
)


def _sample_candidate(ticker: str = "BRK", pe: float = 16.0, fcf: float = 8_000_000_000):
    tech = TechnicalSnapshot(
        ticker=ticker,
        price=100.0,
        as_of=NOW,
        return_5d=2.5,
        return_21d=7.0,
        return_63d=18.0,
        return_126d=28.0,
        return_252d=42.0,
        sma_50=95.0,
        sma_150=89.0,
        sma_200=82.0,
        rsi_14=59.0,
        atr_percent=2.2,
        average_dollar_volume=180_000_000.0,
        volume_ratio=1.45,
        distance_from_52w_high=-4.0,
        relative_strength_63d=11.0,
        volatility_contraction=0.25,
        realized_volatility_21d=0.18,
        realized_volatility_63d=0.21,
        history_days=300,
    )
    fund = FundamentalSnapshot(
        ticker=ticker,
        as_of=NOW,
        revenue_growth=0.18,
        earnings_growth=0.22,
        gross_margin=0.58,
        operating_margin=0.26,
        profit_margin=0.21,
        return_on_equity=0.24,
        return_on_assets=0.16,
        debt_to_equity=40.0,
        current_ratio=1.9,
        free_cashflow=fcf,
        market_cap=100_000_000_000.0,
        trailing_pe=pe,
        forward_pe=pe - 1.5,
        peg_ratio=1.1,
        price_to_book=2.6,
    )
    return score_candidate(Instrument(ticker, f"{ticker} Corp", AssetType.STOCK, "Financials"), tech, fund, [], REGIME)


def test_buffett_munger_ackman_council_scores() -> None:
    cand = _sample_candidate()
    sec = SecSummary(
        ticker="BRK",
        cik="0001067983",
        recent_filings=[SecFilingRef("10-K", "2026-02-24", "0001-26-000001", "brk10k.htm", "https://sec.gov")],
        insider_trades=[],
        open_market_buys_count=2,
        open_market_buys_value=1_500_000.0,
        open_market_sells_count=0,
        source_status="Test",
    )
    buffett = evaluate_buffett(cand, risk_free_rate_pct=4.2)
    munger = evaluate_munger(cand)
    ackman = evaluate_ackman(cand, sec=sec)

    assert buffett.score >= 75
    assert buffett.intrinsic_value_per_share is not None and buffett.intrinsic_value_per_share > 100
    assert munger.score >= 75 and not munger.too_hard_pile
    assert ackman.score >= 70
    assert ackman.trade_plan.stop_loss < cand.technicals.price < ackman.trade_plan.target_3_6m


def test_kev_system_one_calibration() -> None:
    kev = evaluate_kev_system_one(
        ticker="BRK",
        buffett_score=85,
        munger_score=82,
        ackman_score=78,
        swing_score=80,
        risk_score=28,
        evidence_coverage=100,
        regime_score=72,
    )
    assert 0.5 < kev.p_outperform_6m <= 1.0
    assert 0.5 < kev.p_capital_preservation <= 1.0
    assert abs(sum(kev.bucket_probabilities.values()) - 1.0) <= 0.02
    assert kev.conviction_tier >= 4


def test_black_scholes_and_3_to_12m_options() -> None:
    greeks = bs_call_metrics(spot=100.0, strike=100.0, days_to_expiry=180, risk_free_rate=0.042, implied_volatility=0.25)
    assert 0.50 <= greeks.delta <= 0.65
    assert greeks.theta_daily < 0
    assert greeks.vega_per_1pct_iv > 0

    curve = build_payoff_curve(100.0, 100.0, 8.5, 180, 0.042, 0.25)
    assert len(curve) == 12
    assert curve[-1]["expiry_pnl_dollars"] > 0

    cand = _sample_candidate("MSFT")
    exp_90 = (date.today() + timedelta(days=120)).isoformat()
    exp_270 = (date.today() + timedelta(days=270)).isoformat()
    chain = pd.DataFrame(
        [
            {
                "contractSymbol": "MSFT_CALL_95",
                "strike": 95.0,
                "bid": 11.0,
                "ask": 11.4,
                "lastPrice": 11.2,
                "volume": 400,
                "openInterest": 1500,
                "impliedVolatility": 0.22,
            }
        ]
    )
    setups = screen_3_to_12m_options(cand, [(exp_90, chain), (exp_270, chain)], risk_free_rate=0.042)
    assert len(setups) >= 1
    assert setups[0]["contract"]["days_to_expiry"] >= 85
    assert "delta" in setups[0]["greeks"]


def test_top_five_strictly_caps_at_five() -> None:
    cands = [_sample_candidate(f"T{i}", pe=14.0 + i) for i in range(8)]
    scan = ScanResult(
        run_id="test-run",
        generated_at=NOW,
        config={},
        regime=REGIME,
        rotations=[],
        candidates=cands,
        source_status={},
    )
    board = finalize_top_five_boards(scan, MACRO, {}, [])
    assert len(board["top_5_value"]) == 5
    assert len(board["top_5_swing"]) == 5
    assert len(board["top_5_options"]) == 0


def test_fastapi_health_and_providers() -> None:
    client = TestClient(app)
    r1 = client.get("/api/health")
    assert r1.status_code == 200
    assert r1.json()["zero_cost_mode"] is True

    r2 = client.get("/api/providers")
    assert r2.status_code == 200
    assert len(r2.json()["catalog"]) >= 3
