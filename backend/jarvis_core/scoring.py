"""Explainable ten-framework selection model for a 1–6 month horizon.

Scores are research prioritization signals. They are intentionally not trading
instructions and never treat missing data as positive evidence.
"""

from __future__ import annotations

from typing import Callable

from .models import (
    AssetType,
    BookScore,
    CatalystEvent,
    Candidate,
    FundamentalSnapshot,
    Instrument,
    MarketRegime,
    RiskAssessment,
    TechnicalSnapshot,
)


BOOKS: tuple[tuple[str, str, float], ...] = (
    ("graham", "The Intelligent Investor — Benjamin Graham", 0.07),
    ("graham_dodd", "Security Analysis — Graham & Dodd", 0.08),
    ("fisher", "Common Stocks and Uncommon Profits — Philip Fisher", 0.10),
    ("lynch", "One Up On Wall Street — Peter Lynch", 0.07),
    ("oneil", "How to Make Money in Stocks — William O'Neil", 0.16),
    ("minervini", "Trade Like a Stock Market Wizard — Mark Minervini", 0.16),
    ("weinstein", "Secrets for Profiting in Bull and Bear Markets — Stan Weinstein", 0.10),
    ("greenblatt", "The Little Book That Beats the Market — Joel Greenblatt", 0.08),
    ("marks", "The Most Important Thing — Howard Marks", 0.08),
    ("gray", "Quantitative Value — Wesley Gray & Tobias Carlisle", 0.10),
)
WEIGHTS = {key: weight for key, _, weight in BOOKS}
TITLES = {key: title for key, title, _ in BOOKS}
ETF_NOT_APPLICABLE = {"graham", "graham_dodd", "fisher", "lynch", "greenblatt", "gray"}


def clamp(value: float, minimum: float = 0, maximum: float = 100) -> float:
    return max(minimum, min(maximum, value))


def _score(
    key: str,
    value: float | None,
    evidence: list[str] | None = None,
    warnings: list[str] | None = None,
    missing: list[str] | None = None,
) -> BookScore:
    return BookScore(
        key=key,
        title=TITLES[key],
        score=round(clamp(value), 1) if value is not None else None,
        weight=WEIGHTS[key],
        evidence=evidence or [],
        warnings=warnings or [],
        missing_inputs=missing or [],
    )


def _fundamental_missing(key: str) -> BookScore:
    return _score(key, None, missing=["Fundamental data is unavailable."])


def score_graham(f: FundamentalSnapshot | None) -> BookScore:
    if not f:
        return _fundamental_missing("graham")
    items = [f.current_ratio, f.debt_to_equity, f.trailing_pe, f.profit_margin]
    if all(value is None for value in items):
        return _fundamental_missing("graham")
    value, evidence, warnings = 42.0, [], []
    if f.current_ratio is not None:
        value += 20 if f.current_ratio >= 1.5 else (8 if f.current_ratio >= 1 else -12)
        evidence.append(f"Current ratio: {f.current_ratio:.2f}")
    if f.debt_to_equity is not None:
        value += 20 if f.debt_to_equity <= 80 else (5 if f.debt_to_equity <= 150 else -15)
        evidence.append(f"Debt/equity: {f.debt_to_equity:.1f}")
    if f.trailing_pe is not None:
        value += 12 if 0 < f.trailing_pe <= 25 else (-8 if f.trailing_pe > 60 else 0)
    if f.profit_margin is not None and f.profit_margin > 0:
        value += 10
    if f.debt_to_equity is not None and f.debt_to_equity > 150:
        warnings.append("Leverage is high for a margin-of-safety screen.")
    return _score("graham", value, evidence, warnings)


def score_graham_dodd(f: FundamentalSnapshot | None) -> BookScore:
    if not f:
        return _fundamental_missing("graham_dodd")
    items = [f.trailing_pe, f.forward_pe, f.price_to_book, f.free_cashflow, f.profit_margin]
    if all(value is None for value in items):
        return _fundamental_missing("graham_dodd")
    value, evidence, warnings = 38.0, [], []
    for label, metric, low, high in (
        ("Trailing P/E", f.trailing_pe, 8, 25),
        ("Forward P/E", f.forward_pe, 8, 22),
        ("Price/book", f.price_to_book, 0.5, 4),
    ):
        if metric is not None:
            if low <= metric <= high:
                value += 16
            elif metric > high * 2:
                value -= 10
                warnings.append(f"{label} is elevated.")
            evidence.append(f"{label}: {metric:.2f}")
    if f.free_cashflow is not None:
        value += 12 if f.free_cashflow > 0 else -12
    if f.profit_margin is not None and f.profit_margin > 0:
        value += 8
    return _score("graham_dodd", value, evidence, warnings)


def score_fisher(f: FundamentalSnapshot | None) -> BookScore:
    if not f:
        return _fundamental_missing("fisher")
    items = [f.revenue_growth, f.earnings_growth, f.gross_margin, f.operating_margin, f.return_on_equity]
    if all(value is None for value in items):
        return _fundamental_missing("fisher")
    value, evidence, warnings = 35.0, [], []
    for label, metric, strong, moderate in (
        ("Revenue growth", f.revenue_growth, 0.20, 0.10),
        ("Earnings growth", f.earnings_growth, 0.20, 0.10),
        ("Gross margin", f.gross_margin, 0.50, 0.30),
        ("Operating margin", f.operating_margin, 0.20, 0.10),
        ("Return on equity", f.return_on_equity, 0.18, 0.10),
    ):
        if metric is None:
            continue
        value += 13 if metric >= strong else (7 if metric >= moderate else -4)
        evidence.append(f"{label}: {metric * 100:.1f}%")
    if f.earnings_growth is not None and f.earnings_growth < 0:
        warnings.append("Earnings are contracting.")
    return _score("fisher", value, evidence, warnings)


def score_lynch(f: FundamentalSnapshot | None, t: TechnicalSnapshot) -> BookScore:
    if not f:
        return _fundamental_missing("lynch")
    if f.earnings_growth is None and f.peg_ratio is None and f.market_cap is None:
        return _fundamental_missing("lynch")
    value, evidence, warnings = 40.0, [], []
    if f.earnings_growth is not None:
        value += 25 if 0.15 <= f.earnings_growth <= 0.50 else (12 if f.earnings_growth > 0 else -15)
        evidence.append(f"Earnings growth: {f.earnings_growth * 100:.1f}%")
    if f.peg_ratio is not None:
        value += 20 if 0 < f.peg_ratio <= 1.5 else (-8 if f.peg_ratio > 3 else 0)
        evidence.append(f"PEG ratio: {f.peg_ratio:.2f}")
    if f.market_cap is not None:
        value += 8 if f.market_cap >= 2_000_000_000 else 0
    if t.return_126d is not None and t.return_126d < -20:
        warnings.append("Longer-term price trend conflicts with the growth story.")
        value -= 10
    return _score("lynch", value, evidence, warnings)


def score_oneil(f: FundamentalSnapshot | None, t: TechnicalSnapshot) -> BookScore:
    value, evidence, warnings = 15.0, [], []
    if t.relative_strength_63d is not None:
        value += clamp((t.relative_strength_63d + 5) * 4, 0, 35)
        evidence.append(f"63D relative strength vs SPY: {t.relative_strength_63d:+.1f}%")
    if t.distance_from_52w_high is not None:
        value += 18 if t.distance_from_52w_high >= -10 else (8 if t.distance_from_52w_high >= -20 else 0)
        evidence.append(f"Distance from 52W high: {t.distance_from_52w_high:.1f}%")
    if t.volume_ratio is not None:
        value += 17 if t.volume_ratio >= 1.5 else (8 if t.volume_ratio >= 1.1 else 0)
    if f and f.revenue_growth is not None:
        value += 15 if f.revenue_growth >= 0.20 else (7 if f.revenue_growth >= 0.10 else 0)
    else:
        warnings.append("Sales-growth input is unavailable.")
    if f and f.earnings_growth is not None:
        value += 15 if f.earnings_growth >= 0.20 else (7 if f.earnings_growth >= 0.10 else 0)
    else:
        warnings.append("Earnings-growth input is unavailable.")
    return _score("oneil", value, evidence, warnings)


def score_minervini(t: TechnicalSnapshot) -> BookScore:
    value, evidence, warnings = 0.0, [], []
    trend_inputs = [t.sma_50, t.sma_150, t.sma_200]
    if any(item is None for item in trend_inputs):
        return _score("minervini", None, missing=["50D, 150D, or 200D trend data is unavailable."])
    if t.price > t.sma_50 > t.sma_150 > t.sma_200:
        value += 45
        evidence.append("Price > 50D > 150D > 200D trend template.")
    elif t.price > t.sma_50 and t.price > t.sma_200:
        value += 25
    if t.distance_from_52w_high is not None:
        value += 25 if t.distance_from_52w_high >= -12 else (10 if t.distance_from_52w_high >= -25 else 0)
    if t.volatility_contraction is not None:
        value += 20 if t.volatility_contraction >= 0.20 else (10 if t.volatility_contraction >= 0 else 0)
    if t.volume_ratio is not None:
        value += 10 if t.volume_ratio >= 1.2 else 0
    if t.price < t.sma_200:
        warnings.append("Below the 200-day average.")
    return _score("minervini", value, evidence, warnings)


def score_weinstein(t: TechnicalSnapshot, regime: MarketRegime) -> BookScore:
    if t.sma_50 is None or t.sma_200 is None:
        return _score("weinstein", None, missing=["Trend-stage inputs are unavailable."])
    value, evidence, warnings = 20.0, [], []
    if t.price > t.sma_200:
        value += 30
        evidence.append("Price is above the 200-day trend line.")
    if t.sma_50 > t.sma_200:
        value += 25
    if t.return_126d is not None:
        value += 15 if t.return_126d > 10 else (-10 if t.return_126d < -10 else 0)
    value += max(-20, min(20, (regime.score - 50) * 0.4))
    if regime.score < 45:
        warnings.append("Broad market regime is defensive.")
    return _score("weinstein", value, evidence, warnings)


def score_greenblatt(f: FundamentalSnapshot | None) -> BookScore:
    if not f:
        return _fundamental_missing("greenblatt")
    if f.return_on_assets is None and f.return_on_equity is None and f.forward_pe is None:
        return _fundamental_missing("greenblatt")
    value, evidence, warnings = 35.0, [], []
    quality = f.return_on_assets if f.return_on_assets is not None else f.return_on_equity
    if quality is not None:
        value += 30 if quality >= 0.15 else (15 if quality >= 0.08 else 0)
        evidence.append(f"Capital-efficiency proxy: {quality * 100:.1f}%")
    valuation = f.forward_pe if f.forward_pe is not None else f.trailing_pe
    if valuation is not None:
        value += 25 if 0 < valuation <= 20 else (10 if valuation <= 35 else -5)
        evidence.append(f"Earnings multiple: {valuation:.1f}")
    if f.free_cashflow is not None:
        value += 10 if f.free_cashflow > 0 else -10
    return _score("greenblatt", value, evidence, warnings)


def score_marks(t: TechnicalSnapshot, regime: MarketRegime, catalysts: list[CatalystEvent]) -> BookScore:
    value, evidence, warnings = 65.0, [], []
    if regime.score < 45:
        value -= 25
        warnings.append("Defensive market regime.")
    elif regime.score >= 65:
        value += 10
    if t.atr_percent is not None:
        if t.atr_percent <= 3:
            value += 12
        elif t.atr_percent >= 7:
            value -= 20
            warnings.append("High daily range raises position-risk requirements.")
    if t.distance_from_52w_high is not None and t.distance_from_52w_high > -3:
        value -= 8
        warnings.append("Near a 52-week high; entry discipline matters.")
    if any(event.sentiment < 0 for event in catalysts):
        value -= 12
        warnings.append("Recent negative catalyst lead requires verification.")
    return _score("marks", value, evidence, warnings)


def score_gray(f: FundamentalSnapshot | None) -> BookScore:
    if not f:
        return _fundamental_missing("gray")
    if f.trailing_pe is None and f.price_to_book is None and f.free_cashflow is None:
        return _fundamental_missing("gray")
    value, evidence, warnings = 40.0, [], []
    if f.trailing_pe is not None:
        value += 25 if 0 < f.trailing_pe <= 20 else (-8 if f.trailing_pe > 50 else 5)
        evidence.append(f"Trailing P/E: {f.trailing_pe:.1f}")
    if f.price_to_book is not None:
        value += 18 if 0 < f.price_to_book <= 3 else (-8 if f.price_to_book > 10 else 4)
    if f.free_cashflow is not None:
        value += 17 if f.free_cashflow > 0 else -17
    if f.profit_margin is not None and f.profit_margin < 0:
        warnings.append("Unprofitable; value multiple may be a trap.")
        value -= 12
    return _score("gray", value, evidence, warnings)


def _composite(scores: list[BookScore], asset_type: AssetType) -> tuple[float, float]:
    expected = sum(
        score.weight
        for score in scores
        if not (asset_type is AssetType.ETF and score.key in ETF_NOT_APPLICABLE)
    )
    observed = sum(score.weight for score in scores if score.score is not None)
    if observed == 0 or expected == 0:
        return 0.0, 0.0
    average = sum(score.score * score.weight for score in scores if score.score is not None) / observed
    coverage = observed / expected
    # Missing evidence limits conviction rather than being silently normalized away.
    return round(average * (0.70 + 0.30 * coverage), 1), round(coverage * 100, 1)


def _risk(t: TechnicalSnapshot, regime: MarketRegime, scores: list[BookScore]) -> RiskAssessment:
    risk, labels, breakers = 20.0, [], []
    if t.atr_percent is not None and t.atr_percent >= 6:
        risk += 25
        labels.append("High volatility")
        breakers.append("Daily range expands beyond the risk budget.")
    if t.distance_from_52w_high is not None and t.distance_from_52w_high > -3:
        risk += 10
        labels.append("Extended entry")
        breakers.append("Price fails to hold a disciplined breakout level.")
    if regime.score < 45:
        risk += 20
        labels.append("Defensive market regime")
        breakers.append("Broad-market trend deteriorates.")
    if t.average_dollar_volume is not None and t.average_dollar_volume < 25_000_000:
        risk += 10
        labels.append("Moderate liquidity")
    for score in scores:
        labels.extend(score.warnings[:1])
    risk = clamp(risk)
    if risk < 35:
        suitability = "Normal research risk"
    elif risk < 60:
        suitability = "Requires defined entry and risk limits"
    else:
        suitability = "Watchlist only until risk improves"
    return RiskAssessment(round(risk, 1), labels[:6], breakers[:4], suitability)


def score_candidate(
    instrument: Instrument,
    technicals: TechnicalSnapshot,
    fundamentals: FundamentalSnapshot | None,
    catalysts: list[CatalystEvent],
    regime: MarketRegime,
) -> Candidate:
    """Generate one fully auditable candidate scorecard."""

    # Company fundamentals do not describe an ETF's underlying holdings. The
    # fund-specific technical and risk sleeves stay active; company sleeves are
    # explicitly marked not applicable below.
    company_fundamentals = None if instrument.asset_type is AssetType.ETF else fundamentals
    books = [
        score_graham(company_fundamentals),
        score_graham_dodd(company_fundamentals),
        score_fisher(company_fundamentals),
        score_lynch(company_fundamentals, technicals),
        score_oneil(company_fundamentals, technicals),
        score_minervini(technicals),
        score_weinstein(technicals, regime),
        score_greenblatt(company_fundamentals),
        score_marks(technicals, regime, catalysts),
        score_gray(company_fundamentals),
    ]
    if instrument.asset_type is AssetType.ETF:
        for score in books:
            if score.key in ETF_NOT_APPLICABLE:
                score.missing_inputs = ["Not applicable to an ETF; scored at the underlying-fund level."]

    composite, coverage = _composite(books, instrument.asset_type)
    risk = _risk(technicals, regime, books)
    thesis = [item for score in books for item in score.evidence][:5]
    if catalysts:
        thesis.append(f"Catalyst lead: {catalysts[0].headline[:130]}")
    if coverage < 70:
        status = "RESEARCH — INCOMPLETE EVIDENCE"
    elif risk.overall >= 60:
        status = "WATCH — ELEVATED RISK"
    elif composite >= 78 and regime.score >= 55:
        status = "HIGH CONVICTION RESEARCH"
    elif composite >= 65:
        status = "QUALIFIED RESEARCH"
    else:
        status = "WATCHLIST"
    return Candidate(
        instrument=instrument,
        technicals=technicals,
        fundamentals=company_fundamentals,
        catalysts=catalysts,
        book_scores=books,
        composite_score=composite,
        evidence_coverage=coverage,
        status=status,
        thesis=thesis,
        risks=risk,
    )
