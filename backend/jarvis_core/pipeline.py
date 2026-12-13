"""The V5 JARVIS scan pipeline.

Preserves the original architecture:
market regime and sector rotation → discovery → early trend → catalyst leads →
fundamental research → risk-qualified ranking.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd

from .config import OptionRules, ScanConfig
from .data import RequiredBenchmarkUnavailable, ResearchDataGateway, technical_snapshot
from .models import (
    AssetType,
    Candidate,
    Instrument,
    MarketRegime,
    OptionsSetup,
    ScanResult,
    SectorRotation,
    TechnicalSnapshot,
)
from .options import eligible_expirations, research_bullish_calls, underlying_options_eligible
from .scoring import score_candidate
from .storage import ResearchLedger
from .universe import is_eligible, load_universe


BENCHMARKS = (
    Instrument("SPY", "SPDR S&P 500 ETF Trust", AssetType.ETF, "Market"),
    Instrument("QQQ", "Invesco QQQ Trust", AssetType.ETF, "Market"),
)
SECTOR_ETFS = (
    Instrument("XLK", "Technology Select Sector SPDR Fund", AssetType.ETF, "Technology"),
    Instrument("XLC", "Communication Services Select Sector SPDR Fund", AssetType.ETF, "Communication Services"),
    Instrument("XLY", "Consumer Discretionary Select Sector SPDR Fund", AssetType.ETF, "Consumer Discretionary"),
    Instrument("XLP", "Consumer Staples Select Sector SPDR Fund", AssetType.ETF, "Consumer Staples"),
    Instrument("XLF", "Financial Select Sector SPDR Fund", AssetType.ETF, "Financials"),
    Instrument("XLV", "Health Care Select Sector SPDR Fund", AssetType.ETF, "Health Care"),
    Instrument("XLI", "Industrial Select Sector SPDR Fund", AssetType.ETF, "Industrials"),
    Instrument("XLE", "Energy Select Sector SPDR Fund", AssetType.ETF, "Energy"),
    Instrument("XLB", "Materials Select Sector SPDR Fund", AssetType.ETF, "Materials"),
    Instrument("XLU", "Utilities Select Sector SPDR Fund", AssetType.ETF, "Utilities"),
    Instrument("XLRE", "Real Estate Select Sector SPDR Fund", AssetType.ETF, "Real Estate"),
)


def _regime(
    spy: TechnicalSnapshot | None,
    qqq: TechnicalSnapshot | None,
    breadth: float | None,
) -> MarketRegime:
    score, warnings = 35.0, []
    if spy and spy.price > (spy.sma_200 or float("inf")):
        score += 25
    else:
        warnings.append("SPY is not above its 200-day trend line.")
    if qqq and qqq.price > (qqq.sma_200 or float("inf")):
        score += 20
    elif qqq:
        warnings.append("QQQ is not above its 200-day trend line.")
    else:
        warnings.append("QQQ history is unavailable; regime coverage is reduced.")
    if breadth is not None:
        score += max(-10, min(20, (breadth - 50) * 0.4))
    score = max(0.0, min(100.0, score))
    if score >= 70:
        label = "FAVORABLE RISK-ON"
    elif score >= 55:
        label = "CONSTRUCTIVE / SELECTIVE"
    elif score >= 40:
        label = "MIXED / DEFENSIVE"
    else:
        label = "DEFENSIVE"
    as_of = (spy or qqq).as_of if (spy or qqq) else datetime.now(timezone.utc)
    return MarketRegime(
        as_of=as_of,
        label=label,
        score=round(score, 1),
        spy_above_200d=(spy.price > spy.sma_200) if spy and spy.sma_200 else None,
        qqq_above_200d=(qqq.price > qqq.sma_200) if qqq and qqq.sma_200 else None,
        breadth=breadth,
        warnings=warnings,
    )


def _rotation_records(
    histories: dict[str, pd.DataFrame],
    benchmark: pd.DataFrame | None,
) -> list[SectorRotation]:
    rotations: list[SectorRotation] = []
    for instrument in SECTOR_ETFS:
        snapshot = technical_snapshot(instrument.ticker, histories.get(instrument.ticker), benchmark)
        if not snapshot:
            continue
        score = 45.0
        if snapshot.return_21d is not None:
            score += max(-15, min(20, snapshot.return_21d * 1.5))
        if snapshot.relative_strength_63d is not None:
            score += max(-20, min(30, snapshot.relative_strength_63d * 2))
        if snapshot.price > (snapshot.sma_50 or float("inf")):
            score += 10
        if score >= 75:
            phase = "LEADING"
        elif score >= 60:
            phase = "DEVELOPING"
        elif score >= 45:
            phase = "NEUTRAL"
        else:
            phase = "LAGGING"
        rotations.append(
            SectorRotation(
                ticker=instrument.ticker,
                name=instrument.name,
                sector=instrument.sector,
                return_21d=snapshot.return_21d,
                return_63d=snapshot.return_63d,
                relative_strength_63d=snapshot.relative_strength_63d,
                score=round(max(0, min(100, score)), 1),
                phase=phase,
            )
        )
    return sorted(rotations, key=lambda item: item.score, reverse=True)


def _technical_priority(snapshot: TechnicalSnapshot) -> float:
    """Fast early-move shortlist score, distinct from the final book score."""

    score = 0.0
    for value, multiplier in (
        (snapshot.return_21d, 1.5),
        (snapshot.return_63d, 1.0),
        (snapshot.relative_strength_63d, 1.6),
    ):
        if value is not None:
            score += max(-20, min(35, value * multiplier))
    if snapshot.volume_ratio and snapshot.volume_ratio >= 1.3:
        score += 12
    if snapshot.price > (snapshot.sma_50 or float("inf")):
        score += 10
    return score


class JarvisPipeline:
    """Orchestrates one auditable end-of-day research scan."""

    def __init__(self, gateway: ResearchDataGateway | None = None) -> None:
        self.gateway = gateway or ResearchDataGateway()

    def run(self, config: ScanConfig) -> ScanResult:
        instruments = load_universe(config.universe_path, config.max_instruments)
        requests = [*instruments, *BENCHMARKS, *SECTOR_ETFS]
        histories = self.gateway.histories(requests, config.lookback_period)
        spy_history = histories.get("SPY")
        if spy_history is None or spy_history.empty:
            diagnostic = getattr(self.gateway, "history_diagnostic", lambda _: "No source diagnostic is available.")("SPY")
            raise RequiredBenchmarkUnavailable("SPY", diagnostic)

        spy = technical_snapshot("SPY", spy_history)
        qqq = technical_snapshot("QQQ", histories.get("QQQ"), spy_history)
        raw_technicals: dict[str, TechnicalSnapshot] = {}
        for instrument in instruments:
            snapshot = technical_snapshot(instrument.ticker, histories.get(instrument.ticker), spy_history)
            if snapshot:
                raw_technicals[instrument.ticker] = snapshot

        above_200 = [
            item.price > item.sma_200
            for item in raw_technicals.values()
            if item.sma_200 is not None
        ]
        breadth = (sum(above_200) / len(above_200) * 100) if above_200 else None
        regime = _regime(spy, qqq, breadth)
        rotations = _rotation_records(histories, spy_history)
        market_data_status = getattr(
            self.gateway,
            "market_data_status",
            lambda: "Research fallback: Yahoo Finance via yfinance",
        )()

        eligible: list[tuple[Instrument, TechnicalSnapshot]] = []
        screened_out = 0
        for instrument in instruments:
            snapshot = raw_technicals.get(instrument.ticker)
            if not snapshot:
                screened_out += 1
                continue
            passes, _ = is_eligible(instrument, snapshot, config.liquidity)
            if passes:
                eligible.append((instrument, snapshot))
            else:
                screened_out += 1

        eligible.sort(key=lambda item: _technical_priority(item[1]), reverse=True)
        fundamental_targets = eligible[: config.top_fundamental_research_count]
        fundamentals = self._parallel_fundamentals(fundamental_targets)
        catalyst_targets = fundamental_targets[: config.top_catalyst_research_count]
        catalysts = self._parallel_catalysts(catalyst_targets) if config.include_catalysts else {}

        candidates = [
            score_candidate(
                instrument,
                snapshot,
                fundamentals.get(instrument.ticker),
                catalysts.get(instrument.ticker, []),
                regime,
            )
            for instrument, snapshot in fundamental_targets
        ]
        candidates = [
            candidate
            for candidate in candidates
            if candidate.composite_score >= config.minimum_composite_score
        ]
        candidates.sort(
            key=lambda item: (
                item.status == "HIGH CONVICTION RESEARCH",
                item.composite_score,
                item.evidence_coverage,
            ),
            reverse=True,
        )
        option_setups: list[OptionsSetup] = []
        option_notices: list[str] = []
        if config.options.enabled:
            option_targets: list[Candidate] = []
            underlying_blockers = 0
            for candidate in candidates:
                passes, _ = underlying_options_eligible(candidate, config.options, regime.score)
                if passes:
                    option_targets.append(candidate)
                else:
                    underlying_blockers += 1
            option_targets = option_targets[: config.options.maximum_underlyings]
            option_setups, option_notices = self._parallel_options(option_targets, config.options, regime.score)
            if not option_targets:
                option_notices.append(
                    "No equity or ETF candidate cleared the separate bullish-options underlying gates in this run."
                )
            elif not option_setups:
                option_notices.append(
                    "No liquid call contract cleared the DTE, open-interest, spread, moneyness, and IV/RV gates."
                )
            if underlying_blockers:
                option_notices.append(
                    f"{underlying_blockers} ranked candidates were withheld from options research by the underlying-quality gates."
                )
        notices = [
            "End-of-day research scan only. Scores are not personalized investment advice or trade instructions.",
            "The bundled universe is a liquid demonstration set. Use a licensed point-in-time universe before public launch.",
            "News headlines are research leads and require primary-source verification.",
        ]
        if config.options.enabled:
            notices.extend(
                [
                    "Options timing research considers long calls only after the underlying clears separate trend, evidence, and risk gates.",
                    "The fallback chain has current IV only. IV/RV is a current proxy, not IV Rank, IV percentile, a forecast, or a claim that an option is cheap.",
                    "Option-chain quotes can be delayed. Re-check the live quote, bid–ask spread, corporate events, and broker eligibility before acting.",
                    *option_notices,
                ]
            )
        if screened_out:
            notices.append(f"{screened_out} symbols were excluded by history, liquidity, price, or product-risk gates.")
        result = ScanResult(
            run_id=str(uuid4()),
            generated_at=datetime.now(timezone.utc),
            config={
                "universe_path": str(config.universe_path),
                "database_path": str(config.database_path),
                "minimum_composite_score": config.minimum_composite_score,
                "lookback_period": config.lookback_period,
                "liquidity": asdict(config.liquidity),
                "options": asdict(config.options),
            },
            regime=regime,
            rotations=rotations,
            candidates=candidates,
            source_status={
                "Market data": market_data_status,
                "Fundamentals": "Research fallback: Yahoo Finance; not point-in-time",
                "Catalysts": "News RSS leads; verify against filings and company releases",
                "Options": (
                    "Research fallback: current Yahoo Finance option-chain snapshot; no IV history, Greeks, or broker inventory."
                    if config.options.enabled
                    else "Not requested for this scan."
                ),
            },
            option_setups=option_setups,
            notices=notices,
        )
        ResearchLedger(config.database_path).save(result)
        return result

    def _parallel_fundamentals(
        self,
        targets: list[tuple[Instrument, TechnicalSnapshot]],
    ) -> dict[str, object]:
        results: dict[str, object] = {}
        batch_fn = getattr(self.gateway, "batch_fundamentals", None)
        if callable(batch_fn):
            try:
                results.update(batch_fn([item.ticker for item, _ in targets]))
            except Exception:
                pass
        remaining = [(item, snap) for item, snap in targets if results.get(item.ticker) is None]
        if not remaining:
            return results
        with ThreadPoolExecutor(max_workers=2) as executor:
            pending = {executor.submit(self.gateway.fundamentals, item.ticker): item.ticker for item, _ in remaining}
            for future in as_completed(pending):
                ticker = pending[future]
                try:
                    results[ticker] = future.result()
                except Exception:
                    results[ticker] = None
        return results

    def _parallel_catalysts(
        self,
        targets: list[tuple[Instrument, TechnicalSnapshot]],
    ) -> dict[str, list[object]]:
        results: dict[str, list[object]] = {}
        with ThreadPoolExecutor(max_workers=3) as executor:
            pending = {executor.submit(self.gateway.catalysts, item.ticker): item.ticker for item, _ in targets}
            for future in as_completed(pending):
                ticker = pending[future]
                try:
                    results[ticker] = future.result()
                except Exception:
                    results[ticker] = []
        return results

    def _parallel_options(
        self,
        candidates: list[Candidate],
        rules: OptionRules,
        market_regime_score: float,
    ) -> tuple[list[OptionsSetup], list[str]]:
        """Bound fallback option requests so they cannot break the core scan."""

        option_expirations = getattr(self.gateway, "option_expirations", None)
        option_calls = getattr(self.gateway, "option_calls", None)
        if not callable(option_expirations) or not callable(option_calls):
            return [], ["The active data gateway does not provide option-chain research."]
        if not candidates:
            return [], []

        setups: list[OptionsSetup] = []
        notices: list[str] = []
        with ThreadPoolExecutor(max_workers=3) as executor:
            pending = {
                executor.submit(
                    self._options_for_candidate,
                    candidate,
                    rules,
                    market_regime_score,
                    option_expirations,
                    option_calls,
                ): candidate.instrument.ticker
                for candidate in candidates
            }
            for future in as_completed(pending):
                ticker = pending[future]
                try:
                    ticker_setups, notice = future.result()
                    setups.extend(ticker_setups)
                    if notice:
                        notices.append(notice)
                except Exception:
                    notices.append(f"{ticker}: option-chain research was unavailable for this scan.")
        setups.sort(key=lambda item: item.setup_score, reverse=True)
        return setups, notices

    @staticmethod
    def _options_for_candidate(
        candidate: Candidate,
        rules: OptionRules,
        market_regime_score: float,
        option_expirations: object,
        option_calls: object,
    ) -> tuple[list[OptionsSetup], str | None]:
        """Fetch a bounded set of expirations for one already-qualified underlying."""

        # Runtime guards keep custom gateways optional while normal V5 uses the
        # typed ResearchDataGateway implementation.
        if not callable(option_expirations) or not callable(option_calls):
            return [], f"{candidate.instrument.ticker}: option data adapter is unavailable."
        expirations = eligible_expirations(option_expirations(candidate.instrument.ticker), rules)
        if not expirations:
            return [], f"{candidate.instrument.ticker}: no listed expiration in the selected swing horizon."
        chains: list[tuple[str, pd.DataFrame]] = []
        for expiration in expirations:
            chain = option_calls(candidate.instrument.ticker, expiration)
            if chain is not None and not chain.empty:
                chains.append((expiration, chain))
        if not chains:
            return [], f"{candidate.instrument.ticker}: no readable call-chain snapshot was returned."
        setups = research_bullish_calls(candidate, chains, rules, market_regime_score)
        if not setups:
            return [], f"{candidate.instrument.ticker}: no contract met the stated quality gates."
        return setups, None
