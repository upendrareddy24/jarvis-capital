"""Transparent options-timing research for bullish swing candidates.

This module deliberately ranks data quality and current IV context rather than
claiming to predict a breakout. The public fallback feed supplies a current
implied-volatility snapshot, not a historical IV series or Greeks, so it cannot
produce a genuine IV Rank, IV percentile, or delta screen.
"""

from __future__ import annotations

from datetime import date
from math import sqrt
from typing import Iterable

import pandas as pd

from .config import OptionRules
from .models import Candidate, OptionContract, OptionsSetup


QUALIFIED_UNDERLYING_STATUSES = {
    "HIGH CONVICTION RESEARCH",
    "QUALIFIED RESEARCH",
}


def _number(value: object) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _integer(value: object) -> int | None:
    numeric = _number(value)
    return int(numeric) if numeric is not None else None


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, value))


def _parse_expiration(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def eligible_expirations(
    expirations: Iterable[str],
    rules: OptionRules,
    as_of: date | None = None,
) -> list[str]:
    """Keep only the defined swing horizon without assuming weekly expiry dates."""

    today = as_of or date.today()
    selected: list[tuple[int, str]] = []
    for expiration in expirations:
        expiry = _parse_expiration(expiration)
        if expiry is None:
            continue
        days_to_expiry = (expiry - today).days
        if rules.minimum_days_to_expiry <= days_to_expiry <= rules.maximum_days_to_expiry:
            selected.append((days_to_expiry, expiration))
    return [item[1] for item in sorted(selected)]


def underlying_options_eligible(
    candidate: Candidate,
    rules: OptionRules,
    market_regime_score: float | None = None,
) -> tuple[bool, list[str]]:
    """Require a high-quality bullish underlying before looking at a contract."""

    technicals = candidate.technicals
    blockers: list[str] = []
    if candidate.status not in QUALIFIED_UNDERLYING_STATUSES:
        blockers.append("The underlying did not reach qualified research status.")
    if candidate.composite_score < rules.minimum_underlying_composite_score:
        blockers.append("Underlying composite score is below the options-research gate.")
    if candidate.evidence_coverage < rules.minimum_underlying_evidence_coverage:
        blockers.append("Underlying evidence coverage is below the options-research gate.")
    if candidate.risks.overall > rules.maximum_underlying_risk:
        blockers.append("Underlying research risk is above the options-research limit.")
    if market_regime_score is not None and market_regime_score < rules.minimum_market_regime_score:
        blockers.append("Market regime is below the bullish-options research threshold.")
    if technicals.sma_50 is None or technicals.sma_200 is None:
        blockers.append("The required 50-day and 200-day trend evidence is unavailable.")
    elif technicals.price <= technicals.sma_50 or technicals.price <= technicals.sma_200:
        blockers.append("Price is not above both the 50-day and 200-day trend measures.")
    if technicals.relative_strength_63d is None or technicals.relative_strength_63d <= 0:
        blockers.append("Relative strength versus SPY is not positive.")
    if technicals.realized_volatility_63d is None or technicals.realized_volatility_63d <= 0:
        blockers.append("63-day realized-volatility evidence is unavailable.")
    return not blockers, blockers


def _book_score(candidate: Candidate, key: str) -> float:
    for item in candidate.book_scores:
        if item.key == key and item.score is not None:
            return item.score
    return candidate.composite_score


def _volume_quality(volume_ratio: float | None) -> float:
    if volume_ratio is None:
        return 45.0
    if volume_ratio >= 1.5:
        return 100.0
    if volume_ratio >= 1.25:
        return 82.0
    if volume_ratio >= 1.1:
        return 65.0
    return 40.0


def _contraction_quality(contraction: float | None) -> float:
    if contraction is None:
        return 45.0
    if contraction >= 0.20:
        return 100.0
    if contraction >= 0.05:
        return 75.0
    if contraction >= 0:
        return 55.0
    return 35.0


def underlying_readiness_score(candidate: Candidate) -> float:
    """Blend the existing trend frameworks into a timing-readiness measure."""

    score = (
        candidate.composite_score * 0.35
        + _book_score(candidate, "minervini") * 0.25
        + _book_score(candidate, "oneil") * 0.20
        + _book_score(candidate, "weinstein") * 0.10
        + _volume_quality(candidate.technicals.volume_ratio) * 0.05
        + _contraction_quality(candidate.technicals.volatility_contraction) * 0.05
    )
    return round(_clamp(score), 1)


def _iv_value_score(iv_to_realized_volatility: float) -> float:
    """Score a current IV/RV comparison, never a historical IV Rank."""

    if iv_to_realized_volatility <= 0:
        return 0.0
    if iv_to_realized_volatility <= 0.85:
        return 100.0
    if iv_to_realized_volatility <= 1.00:
        return 92.0
    if iv_to_realized_volatility <= 1.15:
        return 84.0
    if iv_to_realized_volatility <= 1.35:
        return 68.0
    return 25.0


def _liquidity_score(contract: OptionContract) -> float:
    if contract.spread_percent <= 3:
        spread_score = 100.0
    elif contract.spread_percent <= 5:
        spread_score = 88.0
    elif contract.spread_percent <= 10:
        spread_score = 70.0
    else:
        spread_score = 20.0

    open_interest = contract.open_interest or 0
    if open_interest >= 2_000:
        open_interest_score = 100.0
    elif open_interest >= 1_000:
        open_interest_score = 88.0
    elif open_interest >= 500:
        open_interest_score = 72.0
    else:
        open_interest_score = 20.0

    volume = contract.volume or 0
    if volume >= 1_000:
        volume_score = 100.0
    elif volume >= 250:
        volume_score = 82.0
    elif volume >= 50:
        volume_score = 65.0
    elif volume > 0:
        volume_score = 45.0
    else:
        # Open interest remains the main quality gate because public volume
        # snapshots can be stale or report zero outside regular hours.
        volume_score = 35.0
    return round(0.55 * spread_score + 0.35 * open_interest_score + 0.10 * volume_score, 1)


def _contract_from_row(
    ticker: str,
    expiration: str,
    days_to_expiry: int,
    underlying_price: float,
    row: pd.Series,
) -> OptionContract | None:
    strike = _number(row.get("strike"))
    bid = _number(row.get("bid"))
    ask = _number(row.get("ask"))
    implied_volatility = _number(row.get("impliedVolatility"))
    if (
        strike is None
        or bid is None
        or ask is None
        or implied_volatility is None
        or underlying_price <= 0
        or bid <= 0
        or ask < bid
        or implied_volatility <= 0
    ):
        return None
    midpoint = (bid + ask) / 2
    if midpoint <= 0:
        return None
    spread_percent = (ask - bid) / midpoint * 100
    moneyness_percent = (strike / underlying_price - 1) * 100
    iv_implied_move_percent = implied_volatility * sqrt(days_to_expiry / 365) * 100
    return OptionContract(
        ticker=ticker,
        contract_symbol=str(row.get("contractSymbol") or f"{ticker}-{expiration}-{strike:g}-C"),
        option_type="CALL",
        expiration=expiration,
        days_to_expiry=days_to_expiry,
        strike=strike,
        bid=bid,
        ask=ask,
        midpoint=midpoint,
        last_price=_number(row.get("lastPrice")),
        volume=_integer(row.get("volume")),
        open_interest=_integer(row.get("openInterest")),
        implied_volatility=implied_volatility,
        underlying_price=underlying_price,
        spread_percent=spread_percent,
        moneyness_percent=moneyness_percent,
        iv_implied_move_percent=iv_implied_move_percent,
        iv_implied_move_dollars=underlying_price * iv_implied_move_percent / 100,
        break_even=strike + midpoint,
    )


def _contract_passes_quality_gates(contract: OptionContract, rules: OptionRules) -> bool:
    return (
        (contract.open_interest or 0) >= rules.minimum_open_interest
        and contract.spread_percent <= rules.maximum_bid_ask_spread_percent
        and rules.minimum_moneyness_percent <= contract.moneyness_percent <= rules.maximum_moneyness_percent
    )


def research_bullish_calls(
    candidate: Candidate,
    expiration_chains: Iterable[tuple[str, pd.DataFrame]],
    rules: OptionRules,
    market_regime_score: float | None = None,
    as_of: date | None = None,
) -> list[OptionsSetup]:
    """Rank liquid long-call research candidates from already-qualified stocks/ETFs.

    A returned record means the observable inputs clear the research gates. It
    does not mean the contract should be bought, nor does it estimate a
    probability of profit.
    """

    passes_underlying, _ = underlying_options_eligible(candidate, rules, market_regime_score)
    if not passes_underlying:
        return []
    today = as_of or date.today()
    realized_volatility = candidate.technicals.realized_volatility_63d
    if realized_volatility is None or realized_volatility <= 0:
        return []
    readiness = underlying_readiness_score(candidate)
    setups: list[OptionsSetup] = []

    for expiration, chain in expiration_chains:
        expiry = _parse_expiration(expiration)
        if expiry is None or chain is None or chain.empty:
            continue
        days_to_expiry = (expiry - today).days
        if not rules.minimum_days_to_expiry <= days_to_expiry <= rules.maximum_days_to_expiry:
            continue
        for _, row in chain.iterrows():
            contract = _contract_from_row(
                candidate.instrument.ticker,
                expiration,
                days_to_expiry,
                candidate.technicals.price,
                row,
            )
            if contract is None or not _contract_passes_quality_gates(contract, rules):
                continue
            iv_to_realized_volatility = contract.implied_volatility / realized_volatility
            if iv_to_realized_volatility > rules.maximum_iv_to_realized_volatility:
                continue

            iv_score = _iv_value_score(iv_to_realized_volatility)
            liquidity = _liquidity_score(contract)
            setup_score = round(0.55 * readiness + 0.25 * iv_score + 0.20 * liquidity, 1)
            if setup_score >= 80 and iv_to_realized_volatility <= 1.15:
                status = "OPTIONS RESEARCH — MANUAL REVIEW"
            elif setup_score >= 70:
                status = "OPTIONS RESEARCH — WATCHLIST"
            else:
                status = "OPTIONS RESEARCH — MONITOR"

            setups.append(
                OptionsSetup(
                    underlying_ticker=candidate.instrument.ticker,
                    underlying_name=candidate.instrument.name,
                    underlying_score=candidate.composite_score,
                    underlying_evidence_coverage=candidate.evidence_coverage,
                    underlying_risk=candidate.risks.overall,
                    technical_readiness_score=readiness,
                    iv_value_score=iv_score,
                    liquidity_score=liquidity,
                    iv_to_realized_volatility=round(iv_to_realized_volatility, 3),
                    setup_score=setup_score,
                    status=status,
                    contract=contract,
                    evidence=[
                        f"Underlying research: {candidate.composite_score:.1f}/100 with {candidate.evidence_coverage:.0f}% evidence coverage.",
                        f"Trend readiness blends the O'Neil, Minervini, and Weinstein sleeves: {readiness:.1f}/100.",
                        f"Current IV: {contract.implied_volatility * 100:.1f}% vs 63D realized volatility: {realized_volatility * 100:.1f}% (IV/RV: {iv_to_realized_volatility:.2f}×).",
                        f"Liquidity snapshot: {contract.open_interest or 0:,} open interest, {contract.volume or 0:,} reported volume, {contract.spread_percent:.1f}% bid–ask spread.",
                        f"IV-implied one-standard-deviation move to expiry: ±${contract.iv_implied_move_dollars:.2f} (±{contract.iv_implied_move_percent:.1f}%).",
                    ],
                    warnings=[
                        "IV Rank and IV percentile are unavailable from this public option-chain source; IV/RV is a current-value proxy only.",
                        "Corporate-event and earnings-date risk are not assessed here; verify the live option quote, spread, and event calendar independently.",
                        "A long call can expire worthless, so the premium paid can be lost in full.",
                    ],
                )
            )

    setups.sort(
        key=lambda item: (
            item.setup_score,
            item.liquidity_score,
            -item.contract.spread_percent,
        ),
        reverse=True,
    )
    return setups[: rules.contracts_per_underlying]
