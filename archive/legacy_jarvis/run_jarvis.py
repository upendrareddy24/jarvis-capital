"""Run the JARVIS V5 research pipeline without the dashboard."""

from __future__ import annotations

import argparse

from jarvis_core.config import OptionRules, ScanConfig
from jarvis_core.pipeline import JarvisPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the JARVIS U.S. research scan.")
    parser.add_argument("--limit", type=int, default=80, help="Maximum instruments from the configured universe.")
    parser.add_argument("--minimum-score", type=float, default=55, help="Minimum composite score to retain.")
    parser.add_argument("--no-catalysts", action="store_true", help="Skip headline lead collection.")
    parser.add_argument(
        "--options",
        action="store_true",
        help="Add bounded bullish-call timing research for qualified underlyings.",
    )
    args = parser.parse_args()

    result = JarvisPipeline().run(
        ScanConfig(
            max_instruments=args.limit,
            minimum_composite_score=args.minimum_score,
            include_catalysts=not args.no_catalysts,
            options=OptionRules(enabled=args.options),
        )
    )
    print(f"JARVIS V5 | {result.regime.label} ({result.regime.score:.0f}/100)")
    print(f"Run: {result.run_id} | Qualified ideas: {len(result.candidates)}")
    for rank, item in enumerate(result.candidates[:20], start=1):
        print(
            f"{rank:>2}. {item.instrument.ticker:<6} "
            f"{item.composite_score:>5.1f}/100 | "
            f"Evidence {item.evidence_coverage:>4.0f}% | "
            f"Risk {item.risks.overall:>4.0f} | {item.status}"
        )
    if args.options:
        print(f"Options research records: {len(result.option_setups)}")
        for rank, setup in enumerate(result.option_setups[:10], start=1):
            contract = setup.contract
            print(
                f"{rank:>2}. {setup.underlying_ticker:<6} "
                f"${contract.strike:>8.2f} call | {contract.days_to_expiry:>3} DTE | "
                f"Setup {setup.setup_score:>5.1f}/100 | IV/RV {setup.iv_to_realized_volatility:.2f}×"
            )


if __name__ == "__main__":
    main()
