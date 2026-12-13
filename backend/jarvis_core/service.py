"""Orchestration service connecting JarvisPipeline, Macro, SEC EDGAR,
Kev System One, 3-12M Black-Scholes Options, and the Top-5 Council Finalizer.
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from .config import DEFAULT_DATABASE_PATH, DEFAULT_SEED_BOARD_PATH, DEFAULT_UNIVERSE_PATH, OptionRules, ScanConfig
from .data import ResearchDataGateway
from .models import (
    AssetType,
    BookScore,
    Candidate,
    CatalystEvent,
    FundamentalSnapshot,
    Instrument,
    MarketRegime,
    RiskAssessment,
    ScanResult,
    SectorRotation,
    TechnicalSnapshot,
)
from .options import eligible_expirations, underlying_options_eligible
from .options_pro import DEFAULT_3_12M_RULES, screen_3_to_12m_options
from .pipeline import JarvisPipeline
from .providers.macro import MacroSnapshot, fetch_macro_snapshot
from .providers.paid_adapters import PROVIDER_CATALOG, FMPAdapter, PolygonAdapter
from .providers.sec_edgar import SecSummary, fetch_sec_summary
from .storage import ResearchLedger
from .top_five import finalize_top_five_boards


def _dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def _rehydrate_scan(raw: dict[str, Any]) -> ScanResult:
    regime_raw = raw["regime"]
    regime = MarketRegime(
        as_of=_dt(regime_raw.get("as_of")),
        label=regime_raw.get("label", "MIXED / DEFENSIVE"),
        score=float(regime_raw.get("score", 50.0)),
        spy_above_200d=regime_raw.get("spy_above_200d"),
        qqq_above_200d=regime_raw.get("qqq_above_200d"),
        breadth=regime_raw.get("breadth"),
        warnings=list(regime_raw.get("warnings") or []),
    )
    rotations = [
        SectorRotation(
            ticker=r["ticker"],
            name=r["name"],
            sector=r["sector"],
            return_21d=r.get("return_21d"),
            return_63d=r.get("return_63d"),
            relative_strength_63d=r.get("relative_strength_63d"),
            score=float(r["score"]),
            phase=r["phase"],
        )
        for r in raw.get("rotations") or []
    ]
    candidates: list[Candidate] = []
    for c in raw.get("candidates") or []:
        inst_raw = c["instrument"]
        inst = Instrument(
            ticker=inst_raw["ticker"],
            name=inst_raw["name"],
            asset_type=AssetType(inst_raw.get("asset_type", "stock")),
            sector=inst_raw.get("sector", "Unclassified"),
            industry=inst_raw.get("industry", ""),
            leveraged_or_inverse=bool(inst_raw.get("leveraged_or_inverse", False)),
            otc=bool(inst_raw.get("otc", False)),
            enabled=bool(inst_raw.get("enabled", True)),
        )
        tech_raw = c["technicals"]
        tech = TechnicalSnapshot(
            ticker=tech_raw["ticker"],
            price=float(tech_raw["price"]),
            as_of=_dt(tech_raw.get("as_of")),
            return_5d=tech_raw.get("return_5d"),
            return_21d=tech_raw.get("return_21d"),
            return_63d=tech_raw.get("return_63d"),
            return_126d=tech_raw.get("return_126d"),
            return_252d=tech_raw.get("return_252d"),
            sma_50=tech_raw.get("sma_50"),
            sma_150=tech_raw.get("sma_150"),
            sma_200=tech_raw.get("sma_200"),
            rsi_14=tech_raw.get("rsi_14"),
            atr_percent=tech_raw.get("atr_percent"),
            average_dollar_volume=tech_raw.get("average_dollar_volume"),
            volume_ratio=tech_raw.get("volume_ratio"),
            distance_from_52w_high=tech_raw.get("distance_from_52w_high"),
            relative_strength_63d=tech_raw.get("relative_strength_63d"),
            volatility_contraction=tech_raw.get("volatility_contraction"),
            realized_volatility_21d=tech_raw.get("realized_volatility_21d"),
            realized_volatility_63d=tech_raw.get("realized_volatility_63d"),
            history_days=int(tech_raw.get("history_days", 0)),
            source=tech_raw.get("source", "yfinance"),
        )
        fund_raw = c.get("fundamentals")
        fund = (
            FundamentalSnapshot(
                ticker=fund_raw["ticker"],
                as_of=_dt(fund_raw.get("as_of")),
                revenue_growth=fund_raw.get("revenue_growth"),
                earnings_growth=fund_raw.get("earnings_growth"),
                gross_margin=fund_raw.get("gross_margin"),
                operating_margin=fund_raw.get("operating_margin"),
                profit_margin=fund_raw.get("profit_margin"),
                return_on_equity=fund_raw.get("return_on_equity"),
                return_on_assets=fund_raw.get("return_on_assets"),
                debt_to_equity=fund_raw.get("debt_to_equity"),
                current_ratio=fund_raw.get("current_ratio"),
                free_cashflow=fund_raw.get("free_cashflow"),
                market_cap=fund_raw.get("market_cap"),
                trailing_pe=fund_raw.get("trailing_pe"),
                forward_pe=fund_raw.get("forward_pe"),
                peg_ratio=fund_raw.get("peg_ratio"),
                price_to_book=fund_raw.get("price_to_book"),
                source=fund_raw.get("source", "yfinance"),
                source_url=fund_raw.get("source_url"),
            )
            if fund_raw
            else None
        )
        cats = [
            CatalystEvent(
                headline=item["headline"],
                published_at=_dt(item.get("published_at")) if item.get("published_at") else None,
                source_name=item.get("source_name", "News RSS"),
                url=item.get("url", ""),
                categories=tuple(item.get("categories") or ()),
                materiality=float(item.get("materiality", 0.0)),
                sentiment=float(item.get("sentiment", 0.0)),
            )
            for item in c.get("catalysts") or []
        ]
        books = [
            BookScore(
                key=b["key"],
                title=b["title"],
                score=b.get("score"),
                weight=float(b["weight"]),
                evidence=list(b.get("evidence") or []),
                warnings=list(b.get("warnings") or []),
                missing_inputs=list(b.get("missing_inputs") or []),
            )
            for b in c.get("book_scores") or []
        ]
        risk_raw = c.get("risks") or {}
        risks = RiskAssessment(
            overall=float(risk_raw.get("overall", 50.0)),
            labels=list(risk_raw.get("labels") or []),
            thesis_breakers=list(risk_raw.get("thesis_breakers") or []),
            suitability=risk_raw.get("suitability", "Requires defined entry and risk limits"),
        )
        candidates.append(
            Candidate(
                instrument=inst,
                technicals=tech,
                fundamentals=fund,
                catalysts=cats,
                book_scores=books,
                composite_score=float(c.get("composite_score", 0.0)),
                evidence_coverage=float(c.get("evidence_coverage", 0.0)),
                status=c.get("status", "WATCHLIST"),
                thesis=list(c.get("thesis") or []),
                risks=risks,
                generated_at=_dt(c.get("generated_at")),
            )
        )

    return ScanResult(
        run_id=raw["run_id"],
        generated_at=_dt(raw.get("generated_at")),
        config=raw.get("config") or {},
        regime=regime,
        rotations=rotations,
        candidates=candidates,
        source_status=raw.get("source_status") or {},
        option_setups=[],
        notices=list(raw.get("notices") or []),
    )


def _parallel_sec_edgar(tickers: list[str]) -> dict[str, SecSummary]:
    results: dict[str, SecSummary] = {}
    if not tickers:
        return results
    with ThreadPoolExecutor(max_workers=3) as executor:
        pending = {executor.submit(fetch_sec_summary, t): t for t in tickers}
        for future in as_completed(pending):
            tkr = pending[future]
            try:
                results[tkr] = future.result()
            except Exception:
                pass
    return results


def _parallel_options_3_12m(
    gateway: ResearchDataGateway,
    candidates: list[Candidate],
    regime_score: float,
    risk_free_rate: float,
) -> list[dict[str, Any]]:
    eligible_underlyings: list[Candidate] = []
    for c in candidates:
        if c.instrument.asset_type is AssetType.ETF:
            continue
        ok, _ = underlying_options_eligible(c, DEFAULT_3_12M_RULES, regime_score)
        if ok:
            eligible_underlyings.append(c)

    if len(eligible_underlyings) < 6:
        # Relax trend strictness slightly while keeping risk & evidence gates
        for c in candidates:
            if c in eligible_underlyings or c.instrument.asset_type is AssetType.ETF:
                continue
            if (
                c.evidence_coverage >= 70.0
                and c.risks.overall <= 60.0
                and c.technicals.realized_volatility_63d
                and c.technicals.sma_200
                and c.technicals.price > c.technicals.sma_200 * 0.98
            ):
                eligible_underlyings.append(c)
            if len(eligible_underlyings) >= 10:
                break

    targets = eligible_underlyings[: DEFAULT_3_12M_RULES.maximum_underlyings]
    all_setups: list[dict[str, Any]] = []

    def _run_one(cand: Candidate) -> list[dict[str, Any]]:
        from .providers.nasdaq import fetch_nasdaq_option_chains_window

        chains: list[tuple[str, Any]] = []
        try:
            exps = eligible_expirations(gateway.option_expirations(cand.instrument.ticker), DEFAULT_3_12M_RULES)
        except Exception:
            exps = []
        if exps:
            picked = exps if len(exps) <= 4 else [exps[0], exps[len(exps) // 3], exps[(2 * len(exps)) // 3], exps[-1]]
            for exp in list(dict.fromkeys(picked)):
                frame = gateway.option_calls(cand.instrument.ticker, exp)
                if frame is not None and not frame.empty and "impliedVolatility" in frame.columns and frame["impliedVolatility"].notna().any():
                    chains.append((exp, frame))
        if not chains:
            chains = fetch_nasdaq_option_chains_window(
                cand.instrument.ticker,
                cand.technicals.price,
                min_dte=DEFAULT_3_12M_RULES.minimum_days_to_expiry,
                max_dte=DEFAULT_3_12M_RULES.maximum_days_to_expiry,
                risk_free_rate=risk_free_rate,
            )
        if not chains:
            return []
        return screen_3_to_12m_options(cand, chains, risk_free_rate=risk_free_rate, rules=DEFAULT_3_12M_RULES)

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(_run_one, cand) for cand in targets]
        for fut in as_completed(futures):
            try:
                all_setups.extend(fut.result())
            except Exception:
                continue
    return all_setups


def build_board_from_scan(
    scan: ScanResult,
    macro: MacroSnapshot,
    gateway: ResearchDataGateway,
    fetch_sec: bool = True,
    fetch_options: bool = True,
) -> dict[str, Any]:
    stock_tickers = [
        c.instrument.ticker
        for c in scan.candidates
        if c.instrument.asset_type is not AssetType.ETF
    ][:18]
    sec_map = _parallel_sec_edgar(stock_tickers) if fetch_sec else {}

    rf_decimal = max(0.01, min(0.08, macro.tbill_3m / 100.0))
    opts_3_12m = (
        _parallel_options_3_12m(gateway, scan.candidates, scan.regime.score, rf_decimal)
        if fetch_options
        else []
    )

    boards = finalize_top_five_boards(scan, macro, sec_map, opts_3_12m)

    fmp = FMPAdapter()
    poly = PolygonAdapter()
    kev_url = os.getenv("KEV_BASE_URL", "").strip()

    payload = {
        "run_id": scan.run_id,
        "generated_at": scan.generated_at.isoformat(),
        "regime": {
            "as_of": scan.regime.as_of.isoformat(),
            "label": scan.regime.label,
            "score": scan.regime.score,
            "spy_above_200d": scan.regime.spy_above_200d,
            "qqq_above_200d": scan.regime.qqq_above_200d,
            "breadth": scan.regime.breadth,
            "warnings": scan.regime.warnings,
        },
        "macro": macro.to_dict(),
        "sector_rotation": [
            {
                "ticker": r.ticker,
                "name": r.name,
                "sector": r.sector,
                "return_21d": round(r.return_21d, 2) if r.return_21d is not None else None,
                "return_63d": round(r.return_63d, 2) if r.return_63d is not None else None,
                "relative_strength_63d": round(r.relative_strength_63d, 2) if r.relative_strength_63d is not None else None,
                "score": r.score,
                "phase": r.phase,
            }
            for r in scan.rotations
        ],
        "top_5_value": boards["top_5_value"],
        "top_5_swing": boards["top_5_swing"],
        "top_5_options": boards["top_5_options"],
        "universe_analyzed": boards["universe_analyzed"],
        "source_status": {
            **scan.source_status,
            "Macro": macro.source,
            "SEC EDGAR": "Live Form 4 + 10-K/10-Q/8-K Submissions API" if fetch_sec else "Not fetched",
            "Kev / Jev Decision Engine": (
                f"Live Kev Server ({kev_url})" if kev_url else "Calibrated Local System One (Kev-compatible schema)"
            ),
            "Paid Adapters": {
                "fmp_configured": fmp.configured,
                "polygon_configured": poly.configured,
            },
        },
        "provider_catalog": [item.to_dict() for item in PROVIDER_CATALOG],
        "notices": scan.notices,
    }
    return payload


def run_live_council_scan(
    limit: int = 80,
    include_options: bool = True,
    include_sec: bool = True,
) -> dict[str, Any]:
    gateway = ResearchDataGateway()
    macro = fetch_macro_snapshot()
    config = ScanConfig(
        universe_path=DEFAULT_UNIVERSE_PATH,
        database_path=DEFAULT_DATABASE_PATH,
        max_instruments=limit,
        minimum_composite_score=45.0,
        top_fundamental_research_count=min(90, limit),
        top_catalyst_research_count=min(28, limit),
        include_catalysts=True,
        options=OptionRules(enabled=False),  # 3-12M options handled by options_pro
    )
    scan = JarvisPipeline(gateway=gateway).run(config)
    board = build_board_from_scan(scan, macro, gateway, fetch_sec=include_sec, fetch_options=include_options)
    ResearchLedger(DEFAULT_DATABASE_PATH).save_board(scan.run_id, scan.generated_at.isoformat(), board)
    return board


def get_or_hydrate_latest_board() -> dict[str, Any]:
    ledger = ResearchLedger(DEFAULT_DATABASE_PATH)
    cached = ledger.latest_board()
    if cached:
        return cached
    raw = ledger.latest_raw_scan()
    if raw:
        scan = _rehydrate_scan(raw)
        macro = fetch_macro_snapshot()
        gateway = ResearchDataGateway()
        board = build_board_from_scan(scan, macro, gateway, fetch_sec=True, fetch_options=True)
        ledger.save_board(scan.run_id, scan.generated_at.isoformat(), board)
        return board
    if DEFAULT_SEED_BOARD_PATH.exists():
        seed = json.loads(DEFAULT_SEED_BOARD_PATH.read_text(encoding="utf-8"))
        ledger.save_board(seed["run_id"], seed["generated_at"], seed)
        return seed
    return run_live_council_scan(limit=60, include_options=True, include_sec=True)
