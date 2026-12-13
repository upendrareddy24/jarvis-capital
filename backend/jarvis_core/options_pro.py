"""3-12 Month (90-365 DTE) Institutional Options Engine with Black-Scholes Modeled Greeks
and Interactive Payoff Curves.

Honesty contract:
- Public Yahoo Finance / Nasdaq option chains provide current IV, bid/ask, OI, and volume,
  NOT historical IV Rank or exchange-transmitted Greeks.
- Greeks (Delta, Gamma, Theta/day, Vega/1% IV) and payoff curves are transparently labeled
  as Black-Scholes Modeled from the public IV snapshot and live FRED risk-free rate.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Iterable

import pandas as pd

from .config import OptionRules
from .models import Candidate, OptionContract, OptionsSetup
from .options import _contract_from_row, _iv_value_score, _liquidity_score, _parse_expiration, underlying_readiness_score


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


@dataclass(frozen=True)
class BlackScholesGreeks:
    delta: float
    gamma: float
    theta_daily: float
    vega_per_1pct_iv: float
    theoretical_price: float
    model_note: str = "Black-Scholes modeled from public IV snapshot & FRED rate"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def bs_call_metrics(
    spot: float,
    strike: float,
    days_to_expiry: int,
    risk_free_rate: float,
    implied_volatility: float,
) -> BlackScholesGreeks:
    """Exact European Black-Scholes call price and Greeks using stdlib math."""

    t = max(days_to_expiry, 1) / 365.0
    sigma = max(0.05, min(3.0, implied_volatility))
    r = max(0.0, min(0.15, risk_free_rate))
    sqrt_t = math.sqrt(t)

    d1 = (math.log(max(spot, 1e-6) / max(strike, 1e-6)) + (r + 0.5 * sigma * sigma) * t) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t

    nd1 = _norm_cdf(d1)
    nd2 = _norm_cdf(d2)
    pdf_d1 = _norm_pdf(d1)
    disc = math.exp(-r * t)

    theo = max(0.0, spot * nd1 - strike * disc * nd2)
    gamma = pdf_d1 / (spot * sigma * sqrt_t) if spot > 0 else 0.0
    theta_annual = -(spot * pdf_d1 * sigma) / (2.0 * sqrt_t) - r * strike * disc * nd2
    theta_daily = theta_annual / 365.0
    vega_1pct = (spot * pdf_d1 * sqrt_t) / 100.0

    return BlackScholesGreeks(
        delta=round(nd1, 3),
        gamma=round(gamma, 4),
        theta_daily=round(theta_daily, 3),
        vega_per_1pct_iv=round(vega_1pct, 3),
        theoretical_price=round(theo, 2),
    )


def build_payoff_curve(
    spot: float,
    strike: float,
    entry_midpoint: float,
    days_to_expiry: int,
    risk_free_rate: float,
    implied_volatility: float,
) -> list[dict[str, float]]:
    """Build a 13-point price scenario grid from -25% to +45% underlying move."""

    pct_moves = [-25, -18, -12, -6, 0, 6, 12, 18, 25, 32, 40, 48]
    cost_per_contract = max(0.01, entry_midpoint * 100.0)
    half_dte = max(15, days_to_expiry // 2)
    points: list[dict[str, float]] = []

    for pct in pct_moves:
        sim_spot = round(spot * (1.0 + pct / 100.0), 2)
        intrinsic = max(0.0, sim_spot - strike)
        expiry_pnl_dollar = round((intrinsic - entry_midpoint) * 100.0, 0)
        expiry_pnl_pct = round((expiry_pnl_dollar / cost_per_contract) * 100.0, 1)

        mid_val = bs_call_metrics(sim_spot, strike, half_dte, risk_free_rate, implied_volatility).theoretical_price
        mid_pnl_dollar = round((mid_val - entry_midpoint) * 100.0, 0)
        mid_pnl_pct = round((mid_pnl_dollar / cost_per_contract) * 100.0, 1)

        points.append(
            {
                "move_pct": float(pct),
                "spot_price": sim_spot,
                "expiry_pnl_dollars": expiry_pnl_dollar,
                "expiry_pnl_pct": expiry_pnl_pct,
                "mid_horizon_pnl_dollars": mid_pnl_dollar,
                "mid_horizon_pnl_pct": mid_pnl_pct,
            }
        )
    return points


DEFAULT_3_12M_RULES = OptionRules(
    enabled=True,
    minimum_days_to_expiry=85,  # ~3 months
    maximum_days_to_expiry=370,  # ~12 months LEAPS
    maximum_underlyings=14,
    contracts_per_underlying=2,
    minimum_open_interest=200,
    maximum_bid_ask_spread_percent=12.0,
    minimum_moneyness_percent=-12.0,  # Allow slight ITM high-delta calls (LEAPS sweet spot)
    maximum_moneyness_percent=10.0,
    maximum_iv_to_realized_volatility=1.45,
    minimum_underlying_composite_score=60.0,
    minimum_underlying_evidence_coverage=70.0,
    maximum_underlying_risk=58.0,
    minimum_market_regime_score=45.0,
)


def screen_3_to_12m_options(
    candidate: Candidate,
    expiration_chains: Iterable[tuple[str, pd.DataFrame]],
    risk_free_rate: float = 0.0425,
    rules: OptionRules = DEFAULT_3_12M_RULES,
    as_of: date | None = None,
) -> list[dict[str, Any]]:
    """Evaluate 3-12 month calls (90-365 DTE) with Black-Scholes Greeks & payoff data."""

    today = as_of or date.today()
    realized_vol = candidate.technicals.realized_volatility_63d
    if realized_vol is None or realized_vol <= 0:
        return []
    readiness = underlying_readiness_score(candidate)
    results: list[dict[str, Any]] = []

    for expiration, chain in expiration_chains:
        expiry = _parse_expiration(expiration)
        if expiry is None or chain is None or chain.empty:
            continue
        dte = (expiry - today).days
        if not (rules.minimum_days_to_expiry <= dte <= rules.maximum_days_to_expiry):
            continue
        for _, row in chain.iterrows():
            contract = _contract_from_row(
                candidate.instrument.ticker,
                expiration,
                dte,
                candidate.technicals.price,
                row,
            )
            if contract is None:
                continue
            if (contract.open_interest or 0) < rules.minimum_open_interest:
                continue
            if contract.spread_percent > rules.maximum_bid_ask_spread_percent:
                continue
            if not (rules.minimum_moneyness_percent <= contract.moneyness_percent <= rules.maximum_moneyness_percent):
                continue

            iv_rv = contract.implied_volatility / realized_vol
            if iv_rv > rules.maximum_iv_to_realized_volatility:
                continue

            greeks = bs_call_metrics(
                contract.underlying_price,
                contract.strike,
                dte,
                risk_free_rate,
                contract.implied_volatility,
            )
            # Sweet spot for 3-12M institutional long calls: 0.45..0.75 delta
            if not (0.38 <= greeks.delta <= 0.80):
                continue
            delta_fit = 100.0 if 0.52 <= greeks.delta <= 0.72 else 78.0

            iv_score = _iv_value_score(iv_rv)
            liq_score = _liquidity_score(contract)
            setup_score = round(
                0.45 * readiness + 0.25 * iv_score + 0.20 * liq_score + 0.10 * delta_fit,
                1,
            )
            horizon_bucket = "6–12M Institutional LEAPS" if dte >= 180 else "3–6M Tactical Swing Call"
            breakeven_move_pct = round(((contract.break_even / contract.underlying_price) - 1.0) * 100.0, 1)
            cost_per_contract = round(contract.midpoint * 100.0, 2)
            payoff = build_payoff_curve(
                contract.underlying_price,
                contract.strike,
                contract.midpoint,
                dte,
                risk_free_rate,
                contract.implied_volatility,
            )

            results.append(
                {
                    "underlying_ticker": candidate.instrument.ticker,
                    "underlying_name": candidate.instrument.name,
                    "sector": candidate.instrument.sector,
                    "underlying_score": candidate.composite_score,
                    "underlying_risk": candidate.risks.overall,
                    "technical_readiness_score": readiness,
                    "iv_value_score": iv_score,
                    "liquidity_score": liq_score,
                    "iv_to_realized_volatility": round(iv_rv, 3),
                    "setup_score": setup_score,
                    "horizon_bucket": horizon_bucket,
                    "cost_per_contract": cost_per_contract,
                    "breakeven_move_pct": breakeven_move_pct,
                    "greeks": greeks.to_dict(),
                    "payoff_curve": payoff,
                    "contract": {
                        "ticker": contract.ticker,
                        "contract_symbol": contract.contract_symbol,
                        "option_type": contract.option_type,
                        "expiration": contract.expiration,
                        "days_to_expiry": contract.days_to_expiry,
                        "strike": contract.strike,
                        "bid": contract.bid,
                        "ask": contract.ask,
                        "midpoint": contract.midpoint,
                        "last_price": contract.last_price,
                        "volume": contract.volume,
                        "open_interest": contract.open_interest,
                        "implied_volatility": round(contract.implied_volatility * 100.0, 1),
                        "underlying_price": round(contract.underlying_price, 2),
                        "spread_percent": round(contract.spread_percent, 2),
                        "moneyness_percent": round(contract.moneyness_percent, 2),
                        "iv_implied_move_percent": round(contract.iv_implied_move_percent, 1),
                        "iv_implied_move_dollars": round(contract.iv_implied_move_dollars, 2),
                        "break_even": round(contract.break_even, 2),
                    },
                    "evidence": [
                        f"{horizon_bucket} ({dte} DTE) on {candidate.instrument.ticker} (composite {candidate.composite_score:.1f}/100).",
                        f"Modeled Delta {greeks.delta:.2f} | Theta ${greeks.theta_daily:.2f}/day | Vega ${greeks.vega_per_1pct_iv:.2f}/1% IV.",
                        f"IV {contract.implied_volatility * 100:.1f}% vs 63D Realized Vol {realized_vol * 100:.1f}% ({iv_rv:.2f}× ratio).",
                        f"Liquidity: {contract.open_interest or 0:,} OI, {contract.spread_percent:.1f}% spread, 1-contract cost ${cost_per_contract:,.0f}.",
                        f"Break-even at expiry: ${contract.break_even:.2f} ({breakeven_move_pct:+.1f}% from current ${contract.underlying_price:.2f}).",
                    ],
                    "warnings": [
                        "Greeks & mid-horizon curves are Black-Scholes modeled from public IV snapshots, not exchange-streamed Greeks.",
                        "Long calls carry 100% premium-loss risk if the stock stalls below strike at expiration.",
                        "Verify earnings calendar & live bid-ask spread before placing any order.",
                    ],
                }
            )

    results.sort(key=lambda item: (item["setup_score"], item["liquidity_score"]), reverse=True)
    return results[: rules.contracts_per_underlying]
