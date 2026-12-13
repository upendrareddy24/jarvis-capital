"""Warren Buffett, Charlie Munger, and Bill Ackman Institutional Council.

Synthesizes deterministic, auditable fundamentals, owner-earnings DCF, inversion
risk gates, SEC EDGAR Form 4 insider buying, and asymmetric swing entry/exit
levels without fabricating unavailable numbers.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .models import AssetType, Candidate, CatalystEvent, FundamentalSnapshot, MarketRegime, TechnicalSnapshot
from .providers.sec_edgar import SecSummary


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


@dataclass(frozen=True)
class BuffettAssessment:
    score: float
    intrinsic_value_per_share: float | None
    margin_of_safety_pct: float | None
    fcf_yield_pct: float | None
    moat_rating: str
    verdict: str
    wacc_used_pct: float
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MungerAssessment:
    score: float
    quality_grade: str
    too_hard_pile: bool
    inversion_flags: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SwingTradePlan:
    entry_zone_low: float
    entry_zone_high: float
    stop_loss: float
    target_3_6m: float
    risk_per_share_pct: float
    upside_to_target_pct: float
    reward_risk_ratio: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AckmanAssessment:
    score: float
    catalyst_score: float
    asymmetry_rating: str
    insider_signal: str
    trade_plan: SwingTradePlan
    evidence: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["trade_plan"] = self.trade_plan.to_dict()
        return data


def _owner_earnings_dcf_per_share(
    f: FundamentalSnapshot | None,
    price: float,
    risk_free_rate_pct: float,
) -> tuple[float | None, float | None, float | None, float]:
    """Conservative 10-year two-stage Owner Earnings / FCF DCF model."""

    rf = max(0.025, min(0.065, risk_free_rate_pct / 100.0))
    wacc = max(0.085, min(0.115, rf + 0.052))

    if not f or not f.market_cap or f.market_cap <= 0 or price <= 0:
        return None, None, None, round(wacc * 100, 2)

    fcf = f.free_cashflow
    fcf_yield_pct = (fcf / f.market_cap * 100.0) if fcf is not None else None
    if fcf is None or fcf <= 0:
        return None, None, round(fcf_yield_pct, 2) if fcf_yield_pct is not None else None, round(wacc * 100, 2)

    shares = f.market_cap / price
    if shares <= 0:
        return None, None, round(fcf_yield_pct, 2) if fcf_yield_pct is not None else None, round(wacc * 100, 2)

    raw_growth = f.earnings_growth if f.earnings_growth is not None else f.revenue_growth
    # Cap conservative Buffett 10-year FCF compounding at 3%..12%
    stage1_growth = 0.06
    if raw_growth is not None:
        stage1_growth = max(0.03, min(0.12, raw_growth * 0.55))

    terminal_growth = 0.025
    pv_cashflows = 0.0
    projected = fcf
    for year in range(1, 11):
        # Taper growth gently in years 6-10
        g_yr = stage1_growth if year <= 5 else (stage1_growth + terminal_growth) / 2.0
        projected *= 1.0 + g_yr
        pv_cashflows += projected / ((1.0 + wacc) ** year)

    terminal_val = (projected * (1.0 + terminal_growth)) / max(0.03, (wacc - terminal_growth))
    pv_terminal = terminal_val / ((1.0 + wacc) ** 10)
    intrinsic_equity_val = pv_cashflows + pv_terminal
    iv_per_share = intrinsic_equity_val / shares
    mos_pct = ((iv_per_share - price) / iv_per_share) * 100.0 if iv_per_share > 0 else None

    return (
        round(iv_per_share, 2),
        round(mos_pct, 1) if mos_pct is not None else None,
        round(fcf_yield_pct, 2) if fcf_yield_pct is not None else None,
        round(wacc * 100, 2),
    )


def evaluate_buffett(
    candidate: Candidate,
    risk_free_rate_pct: float = 4.25,
) -> BuffettAssessment:
    f = candidate.fundamentals
    price = candidate.technicals.price
    iv, mos, fcf_yield, wacc_pct = _owner_earnings_dcf_per_share(f, price, risk_free_rate_pct)

    if candidate.instrument.asset_type is AssetType.ETF or f is None:
        return BuffettAssessment(
            score=40.0 if candidate.instrument.asset_type is AssetType.ETF else 20.0,
            intrinsic_value_per_share=None,
            margin_of_safety_pct=None,
            fcf_yield_pct=None,
            moat_rating="Index / Fund Basket" if candidate.instrument.asset_type is AssetType.ETF else "Insufficient Data",
            verdict="ETF / Non-Operating Entity" if candidate.instrument.asset_type is AssetType.ETF else "Insufficient Fundamentals",
            wacc_used_pct=wacc_pct,
            evidence=[],
            warnings=["Company-level Buffett DCF applies to operating businesses only."],
        )

    score = 32.0
    evidence: list[str] = []
    warnings: list[str] = []

    # 1. Economic Moat (ROE & Margins)
    moat_pts = 0
    if f.return_on_equity is not None:
        if f.return_on_equity >= 0.20:
            score += 18
            moat_pts += 2
            evidence.append(f"Durable ROE of {f.return_on_equity * 100:.1f}% signals a wide capital moat.")
        elif f.return_on_equity >= 0.14:
            score += 11
            moat_pts += 1
            evidence.append(f"Healthy ROE of {f.return_on_equity * 100:.1f}%.")
        elif f.return_on_equity < 0.08:
            score -= 8
            warnings.append(f"Low ROE ({f.return_on_equity * 100:.1f}%) questions moat strength.")

    if f.operating_margin is not None:
        if f.operating_margin >= 0.22:
            score += 14
            moat_pts += 2
            evidence.append(f"Pricing-power operating margin: {f.operating_margin * 100:.1f}%.")
        elif f.operating_margin >= 0.12:
            score += 8
            moat_pts += 1
        elif f.operating_margin < 0.05:
            score -= 8
            warnings.append("Thin operating margins leave little cushion.")

    if f.gross_margin is not None and f.gross_margin >= 0.45:
        score += 6
        moat_pts += 1

    # 2. Fortress Balance Sheet
    if f.debt_to_equity is not None:
        if f.debt_to_equity <= 60:
            score += 10
            evidence.append(f"Conservative leverage (Debt/Equity {f.debt_to_equity:.1f}).")
        elif f.debt_to_equity <= 120:
            score += 4
        else:
            score -= 12
            warnings.append(f"Elevated Debt/Equity ({f.debt_to_equity:.1f}) reduces margin of safety.")

    # 3. Intrinsic Value Margin of Safety + FCF Yield + Valuation Discipline
    if mos is not None:
        if mos >= 20:
            score += 24
            evidence.append(f"Owner-Earnings DCF implies ${iv:.2f}/sh ({mos:+.1f}% Margin of Safety).")
        elif mos >= 0:
            score += 16
            evidence.append(f"Owner-Earnings DCF implies ${iv:.2f}/sh ({mos:+.1f}% Margin of Safety).")
        elif mos >= -25:
            score += 4
            evidence.append(f"Modest premium to conservative DCF (${iv:.2f}/sh; {mos:+.1f}% spread).")
        elif mos >= -60:
            score -= 10
            warnings.append(f"Market price exceeds conservative DCF (${iv:.2f}/sh; {mos:+.1f}%).")
        else:
            score -= 22
            warnings.append(f"Severe valuation stretch vs conservative DCF (${iv:.2f}/sh; {mos:+.1f}%).")

    if f.trailing_pe is not None:
        if 6 <= f.trailing_pe <= 24:
            score += 10
            evidence.append(f"Disciplined earnings multiple (Trailing P/E {f.trailing_pe:.1f}×).")
        elif f.trailing_pe > 45:
            score -= 14
            warnings.append(f"Rich trailing P/E ({f.trailing_pe:.1f}×) leaves little margin of safety.")

    if fcf_yield is not None:
        if fcf_yield >= 5.0:
            score += 8
            evidence.append(f"Strong Free Cash Flow yield: {fcf_yield:.2f}%.")
        elif fcf_yield >= 3.0:
            score += 4
        elif fcf_yield < 0:
            score -= 15
            warnings.append("Negative free cash flow.")

    if moat_pts >= 4:
        moat_rating = "Wide Moat"
    elif moat_pts >= 2:
        moat_rating = "Narrow Moat"
    else:
        moat_rating = "No Clear Moat"

    final_score = round(_clamp(score), 1)
    if final_score >= 76 and (mos is None or mos >= 0):
        verdict = "Wonderful Business at Attractive Price"
    elif final_score >= 62:
        verdict = "Quality Compounder at Fair Price"
    else:
        verdict = "Insufficient Value / Pass"

    return BuffettAssessment(
        score=final_score,
        intrinsic_value_per_share=iv,
        margin_of_safety_pct=mos,
        fcf_yield_pct=fcf_yield,
        moat_rating=moat_rating,
        verdict=verdict,
        wacc_used_pct=wacc_pct,
        evidence=evidence[:5],
        warnings=warnings[:4],
    )


def evaluate_munger(candidate: Candidate) -> MungerAssessment:
    f = candidate.fundamentals
    too_hard = candidate.evidence_coverage < 70.0 or f is None or candidate.instrument.asset_type is AssetType.ETF

    if candidate.instrument.asset_type is AssetType.ETF or f is None:
        return MungerAssessment(
            score=35.0 if candidate.instrument.asset_type is AssetType.ETF else 15.0,
            quality_grade="Too-Hard / Non-Operating",
            too_hard_pile=True,
            inversion_flags=["Insufficient company-level financial statements for Munger inversion."],
            evidence=[],
            warnings=["Placed in Munger's 'Too-Hard Pile' until full company fundamentals verify."],
        )

    score = 45.0
    inversion_flags: list[str] = []
    evidence: list[str] = []
    warnings: list[str] = []

    roic_proxy = f.return_on_assets if f.return_on_assets is not None else f.return_on_equity
    if roic_proxy is not None:
        if roic_proxy >= 0.15:
            score += 24
            evidence.append(f"High capital efficiency ({roic_proxy * 100:.1f}% ROA/ROE proxy).")
        elif roic_proxy >= 0.08:
            score += 12
        else:
            score -= 10
            inversion_flags.append("Sub-par return on capital.")

    if f.gross_margin is not None:
        if f.gross_margin >= 0.50:
            score += 14
            evidence.append(f"Superior gross margin ({f.gross_margin * 100:.1f}%) demonstrates product desirability.")
        elif f.gross_margin >= 0.30:
            score += 7

    # Invert, always invert — how could this lose permanent capital?
    if f.debt_to_equity is not None and f.debt_to_equity > 150:
        score -= 18
        inversion_flags.append(f"High debt/equity ({f.debt_to_equity:.0f}%) creates fragility in downturns.")
    if f.free_cashflow is not None and f.free_cashflow <= 0:
        score -= 20
        inversion_flags.append("Negative free cash flow — business consumes rather than produces cash.")
    if f.earnings_growth is not None and f.earnings_growth < -0.10:
        score -= 14
        inversion_flags.append(f"Earnings contracting ({f.earnings_growth * 100:.1f}%).")
    if f.trailing_pe is not None:
        if 8 <= f.trailing_pe <= 26:
            score += 14
            evidence.append(f"Sensible P/E multiple ({f.trailing_pe:.1f}×) avoids paying for perfection.")
        elif f.trailing_pe > 45:
            score -= 14
            inversion_flags.append(f"Demanding P/E ({f.trailing_pe:.1f}×) leaves zero room for error.")
    if f.current_ratio is not None and f.current_ratio < 1.0:
        score -= 10
        inversion_flags.append(f"Tight short-term liquidity (current ratio {f.current_ratio:.2f}).")

    if len(inversion_flags) >= 2:
        warnings.append("Multiple Munger inversion risks triggered; demand larger margin of safety.")

    final_score = round(_clamp(score), 1)
    if final_score >= 80 and not inversion_flags:
        grade = "A+ Sit-on-Your-Ass Compounder"
    elif final_score >= 65:
        grade = "A Quality Business"
    elif final_score >= 50:
        grade = "B Mixed / Selective"
    else:
        grade = "C / Too-Hard Pile"

    return MungerAssessment(
        score=final_score,
        quality_grade=grade,
        too_hard_pile=too_hard,
        inversion_flags=inversion_flags[:4],
        evidence=evidence[:4],
        warnings=warnings[:3],
    )


def _compute_swing_plan(t: TechnicalSnapshot) -> SwingTradePlan:
    price = t.price
    atr_pct = t.atr_percent if (t.atr_percent and t.atr_percent > 0) else 2.5
    atr_dollars = price * (atr_pct / 100.0)

    # Entry discipline: pullback toward SMA50 or current price - 0.5 ATR
    anchor = t.sma_50 if (t.sma_50 and 0.90 * price <= t.sma_50 <= price) else price - 0.75 * atr_dollars
    entry_low = round(min(price, max(anchor, price * 0.94)), 2)
    entry_high = round(price * 1.01, 2)

    # Stop loss below swing support (2.2x ATR or 2% below SMA50, whichever tighter within 4%..11%)
    raw_stop = price - 2.4 * atr_dollars
    if t.sma_50 and t.sma_50 < price:
        raw_stop = max(raw_stop, t.sma_50 * 0.97)
    stop_loss = round(max(price * 0.88, min(price * 0.955, raw_stop)), 2)

    risk_dollars = max(0.01, price - stop_loss)
    # 3-6M target: 2.5x - 3.2x risk or 22%..35% momentum extension
    target = round(max(price + 2.6 * risk_dollars, price * (1.0 + min(0.35, max(0.14, atr_pct * 0.055)))), 2)

    risk_pct = round((price - stop_loss) / price * 100.0, 1)
    upside_pct = round((target - price) / price * 100.0, 1)
    rr = round(upside_pct / max(0.5, risk_pct), 2)

    return SwingTradePlan(
        entry_zone_low=entry_low,
        entry_zone_high=entry_high,
        stop_loss=stop_loss,
        target_3_6m=target,
        risk_per_share_pct=risk_pct,
        upside_to_target_pct=upside_pct,
        reward_risk_ratio=rr,
    )


def evaluate_ackman(
    candidate: Candidate,
    sec: SecSummary | None = None,
) -> AckmanAssessment:
    f = candidate.fundamentals
    t = candidate.technicals
    catalysts: list[CatalystEvent] = candidate.catalysts or []
    plan = _compute_swing_plan(t)

    score = 40.0
    catalyst_score = 35.0
    evidence: list[str] = []
    warnings: list[str] = []

    # 1. Free Cash Flow & Fortress Balance Sheet (Ackman core)
    if f is not None:
        if f.free_cashflow is not None and f.market_cap and f.market_cap > 0:
            fcf_yield = f.free_cashflow / f.market_cap * 100.0
            if fcf_yield >= 4.0:
                score += 18
                evidence.append(f"Predictable FCF yield ({fcf_yield:.1f}%) funds buybacks and downside floor.")
            elif fcf_yield > 0:
                score += 10
            else:
                score -= 14
                warnings.append("Negative FCF weakens Ackman downside protection.")
        if f.current_ratio is not None and f.current_ratio >= 1.25:
            score += 8
        if f.revenue_growth is not None and f.revenue_growth >= 0.12:
            score += 8
            catalyst_score += 12

    # 2. Inflection & Relative Strength (3-6M Catalyst Timing)
    if t.relative_strength_63d is not None:
        if t.relative_strength_63d >= 8:
            score += 14
            catalyst_score += 20
            evidence.append(f"Outperforming SPY by {t.relative_strength_63d:+.1f}% over 63 trading days.")
        elif t.relative_strength_63d > 0:
            score += 7
            catalyst_score += 10
    if t.volume_ratio is not None and t.volume_ratio >= 1.25:
        score += 8
        catalyst_score += 12
        evidence.append(f"Institutional volume footprint ({t.volume_ratio:.2f}× 20D average).")

    # 3. SEC EDGAR Form 4 Open-Market Insider Buying
    insider_signal = "Neutral / No Recent Form 4 Buys"
    if sec is not None:
        if sec.open_market_buys_count > 0:
            score += 12
            catalyst_score += 18
            val_str = f"${sec.open_market_buys_value:,.0f}" if sec.open_market_buys_value > 0 else ""
            insider_signal = f"Bullish: {sec.open_market_buys_count} Form 4 Open-Market Buy(s) {val_str}".strip()
            evidence.append(insider_signal)
        elif sec.open_market_sells_count >= 4:
            score -= 5
            insider_signal = f"Caution: {sec.open_market_sells_count} recent Form 4 sales"

    # 4. News Catalyst Materiality
    pos_cats = [c for c in catalysts if c.sentiment > 0]
    neg_cats = [c for c in catalysts if c.sentiment < 0]
    if pos_cats:
        catalyst_score += min(18, len(pos_cats) * 6)
        evidence.append(f"Positive catalyst lead: {pos_cats[0].headline[:110]}")
    if neg_cats:
        score -= 10
        catalyst_score -= 15
        warnings.append(f"Negative headline risk: {neg_cats[0].headline[:95]}")

    if t.rsi_14 is not None and t.rsi_14 > 76:
        score -= 8
        warnings.append(f"RSI ({t.rsi_14:.1f}) is stretched; wait for entry inside ${plan.entry_zone_low:.2f}–${plan.entry_zone_high:.2f}.")

    if plan.reward_risk_ratio >= 2.8:
        asym = "Elite Asymmetric (≥ 2.8:1 R/R)"
    elif plan.reward_risk_ratio >= 2.0:
        asym = "Favorable Asymmetric (≥ 2.0:1 R/R)"
    else:
        asym = "Moderate R/R"

    return AckmanAssessment(
        score=round(_clamp(score), 1),
        catalyst_score=round(_clamp(catalyst_score), 1),
        asymmetry_rating=asym,
        insider_signal=insider_signal,
        trade_plan=plan,
        evidence=evidence[:5],
        warnings=warnings[:4],
    )
