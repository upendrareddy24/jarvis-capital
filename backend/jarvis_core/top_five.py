"""Strict Top-5 Finalizer for the three core JARVIS Capital tabs:
  1. Top 5 Best Value Stocks to Buy (Buffett × Munger × Ackman Value Council)
  2. Top 5 Stocks to Trade for 3-6 Months (Ackman Catalyst × Minervini × O'Neil × Weinstein)
  3. Top 5 Options for 3-12 Months (90-365 DTE Asymmetric Long Calls / LEAPS)
"""

from __future__ import annotations

from typing import Any

from .council import evaluate_ackman, evaluate_buffett, evaluate_munger
from .kev_engine import evaluate_kev_system_one
from .models import AssetType, Candidate, ScanResult, as_jsonable
from .providers.macro import MacroSnapshot
from .providers.sec_edgar import SecSummary


def _book_score(c: Candidate, key: str) -> float:
    for b in c.book_scores:
        if b.key == key and b.score is not None:
            return b.score
    return 50.0


def _enrich_candidate(
    c: Candidate,
    macro: MacroSnapshot,
    sec: SecSummary | None,
) -> dict[str, Any]:
    buffett = evaluate_buffett(c, risk_free_rate_pct=macro.treasury_10y)
    munger = evaluate_munger(c)
    ackman = evaluate_ackman(c, sec=sec)

    graham_s = _book_score(c, "graham")
    greenblatt_s = _book_score(c, "greenblatt")
    gray_s = _book_score(c, "gray")
    oneil_s = _book_score(c, "oneil")
    minervini_s = _book_score(c, "minervini")
    weinstein_s = _book_score(c, "weinstein")
    marks_s = _book_score(c, "marks")

    value_council_score = round(
        0.35 * buffett.score
        + 0.30 * munger.score
        + 0.20 * ackman.score
        + 0.15 * ((graham_s + greenblatt_s + gray_s) / 3.0),
        1,
    )
    swing_council_score = round(
        0.28 * ackman.score
        + 0.25 * minervini_s
        + 0.22 * oneil_s
        + 0.15 * weinstein_s
        + 0.10 * marks_s,
        1,
    )

    kev = evaluate_kev_system_one(
        ticker=c.instrument.ticker,
        buffett_score=buffett.score,
        munger_score=munger.score,
        ackman_score=ackman.score,
        swing_score=swing_council_score,
        risk_score=c.risks.overall,
        evidence_coverage=c.evidence_coverage,
        regime_score=65.0,
    )

    t = c.technicals
    f = c.fundamentals
    return {
        "ticker": c.instrument.ticker,
        "name": c.instrument.name,
        "asset_type": c.instrument.asset_type.value,
        "sector": c.instrument.sector,
        "industry": c.instrument.industry,
        "price": round(t.price, 2),
        "as_of": t.as_of.isoformat(),
        "composite_score": c.composite_score,
        "evidence_coverage": c.evidence_coverage,
        "status": c.status,
        "value_council_score": value_council_score,
        "swing_council_score": swing_council_score,
        "technicals": {
            "return_5d": round(t.return_5d, 2) if t.return_5d is not None else None,
            "return_21d": round(t.return_21d, 2) if t.return_21d is not None else None,
            "return_63d": round(t.return_63d, 2) if t.return_63d is not None else None,
            "return_126d": round(t.return_126d, 2) if t.return_126d is not None else None,
            "return_252d": round(t.return_252d, 2) if t.return_252d is not None else None,
            "sma_50": round(t.sma_50, 2) if t.sma_50 is not None else None,
            "sma_150": round(t.sma_150, 2) if t.sma_150 is not None else None,
            "sma_200": round(t.sma_200, 2) if t.sma_200 is not None else None,
            "rsi_14": round(t.rsi_14, 1) if t.rsi_14 is not None else None,
            "atr_percent": round(t.atr_percent, 2) if t.atr_percent is not None else None,
            "volume_ratio": round(t.volume_ratio, 2) if t.volume_ratio is not None else None,
            "distance_from_52w_high": round(t.distance_from_52w_high, 1) if t.distance_from_52w_high is not None else None,
            "relative_strength_63d": round(t.relative_strength_63d, 1) if t.relative_strength_63d is not None else None,
            "realized_volatility_63d": round(t.realized_volatility_63d * 100, 1) if t.realized_volatility_63d is not None else None,
        },
        "fundamentals": as_jsonable(f) if f else None,
        "buffett": buffett.to_dict(),
        "munger": munger.to_dict(),
        "ackman": ackman.to_dict(),
        "kev_system_one": kev.to_dict(),
        "book_scores": [as_jsonable(b) for b in c.book_scores],
        "risks": as_jsonable(c.risks),
        "catalysts": [as_jsonable(cat) for cat in c.catalysts[:6]],
        "sec_edgar": sec.to_dict() if sec else None,
    }


def finalize_top_five_boards(
    scan: ScanResult,
    macro: MacroSnapshot,
    sec_by_ticker: dict[str, SecSummary],
    options_3_12m: list[dict[str, Any]],
) -> dict[str, Any]:
    """Strictly finalize 5 picks for each of the 3 tabs from a full ScanResult."""

    enriched: list[dict[str, Any]] = [
        _enrich_candidate(c, macro, sec_by_ticker.get(c.instrument.ticker))
        for c in scan.candidates
    ]

    # Tab 1: Top 5 Best Value Stocks (Equities/ADRs, not in Munger's Too-Hard Pile)
    value_pool = [
        item
        for item in enriched
        if item["asset_type"] != AssetType.ETF.value
        and not item["munger"]["too_hard_pile"]
        and item["evidence_coverage"] >= 70.0
    ]
    if len(value_pool) < 5:
        # Fallback if a small scan had fewer complete stocks
        value_pool = [item for item in enriched if item["asset_type"] != AssetType.ETF.value]

    value_pool.sort(
        key=lambda item: (
            item["value_council_score"],
            item["buffett"]["margin_of_safety_pct"] if item["buffett"]["margin_of_safety_pct"] is not None else -999,
            item["evidence_coverage"],
        ),
        reverse=True,
    )
    top_5_value = []
    for idx, item in enumerate(value_pool[:5], start=1):
        copy = dict(item)
        copy["rank"] = idx
        top_5_value.append(copy)

    # Tab 2: Top 5 Stocks to Trade (3-6 Months Swing)
    swing_pool = [
        item
        for item in enriched
        if item["asset_type"] != AssetType.ETF.value
        and item["risks"]["overall"] < 68.0
    ]
    if len(swing_pool) < 5:
        swing_pool = list(enriched)

    swing_pool.sort(
        key=lambda item: (
            item["swing_council_score"],
            item["ackman"]["trade_plan"]["reward_risk_ratio"],
            item["kev_system_one"]["p_outperform_6m"],
        ),
        reverse=True,
    )
    top_5_swing = []
    for idx, item in enumerate(swing_pool[:5], start=1):
        copy = dict(item)
        copy["rank"] = idx
        top_5_swing.append(copy)

    # Tab 3: Top 5 Options (3-12 Months / 90-365 DTE) — 1 best contract per distinct underlying
    seen_underlyings: set[str] = set()
    distinct_options: list[dict[str, Any]] = []
    sorted_opts = sorted(
        options_3_12m,
        key=lambda o: (o["setup_score"], o["liquidity_score"]),
        reverse=True,
    )
    enriched_map = {item["ticker"]: item for item in enriched}
    for opt in sorted_opts:
        tkr = opt["underlying_ticker"]
        if tkr in seen_underlyings:
            continue
        seen_underlyings.add(tkr)
        opt_copy = dict(opt)
        opt_copy["rank"] = len(distinct_options) + 1
        parent = enriched_map.get(tkr)
        if parent:
            opt_copy["council_summary"] = {
                "buffett_score": parent["buffett"]["score"],
                "munger_score": parent["munger"]["score"],
                "ackman_score": parent["ackman"]["score"],
                "kev_p_outperform": parent["kev_system_one"]["p_outperform_6m"],
                "kev_conviction": parent["kev_system_one"]["conviction_label"],
            }
        distinct_options.append(opt_copy)
        if len(distinct_options) >= 5:
            break

    return {
        "top_5_value": top_5_value,
        "top_5_swing": top_5_swing,
        "top_5_options": distinct_options,
        "universe_analyzed": len(enriched),
    }
