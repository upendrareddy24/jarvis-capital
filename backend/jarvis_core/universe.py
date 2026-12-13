"""Universe loading and investor-protection eligibility checks."""

from __future__ import annotations

import csv
from pathlib import Path

from .config import LiquidityRules
from .models import AssetType, Instrument, TechnicalSnapshot


def _as_bool(value: str | bool | None) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def load_universe(path: Path, maximum: int | None = None) -> list[Instrument]:
    """Load a transparent universe export.

    Required columns: ticker, name, asset_type. The seed file is intentionally
    editable; a production deployment should replace it with a licensed
    point-in-time constituent feed.
    """

    if not path.exists():
        raise FileNotFoundError(f"Universe file not found: {path}")

    instruments: list[Instrument] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if not row.get("ticker") or not _as_bool(row.get("enabled", "true")):
                continue
            try:
                asset_type = AssetType(row.get("asset_type", "stock").lower())
            except ValueError:
                continue
            instruments.append(
                Instrument(
                    ticker=row["ticker"].upper().strip(),
                    name=row.get("name", row["ticker"]).strip(),
                    asset_type=asset_type,
                    sector=row.get("sector", "Unclassified").strip() or "Unclassified",
                    industry=row.get("industry", "").strip(),
                    leveraged_or_inverse=_as_bool(row.get("leveraged_or_inverse")),
                    otc=_as_bool(row.get("otc")),
                    enabled=True,
                )
            )

    # Preserve first occurrence and make duplicate tickers impossible.
    unique = {item.ticker: item for item in instruments}
    loaded = list(unique.values())
    return loaded[:maximum] if maximum else loaded


def is_eligible(
    instrument: Instrument,
    technicals: TechnicalSnapshot,
    rules: LiquidityRules,
) -> tuple[bool, list[str]]:
    """Return eligibility and reasons; research visibility is kept separately."""

    reasons: list[str] = []
    if instrument.otc and not rules.allow_otc:
        reasons.append("OTC securities are outside the core universe.")
    if instrument.asset_type is AssetType.ETF and not rules.allow_etfs:
        reasons.append("ETFs are disabled for this scan.")
    if instrument.leveraged_or_inverse and not rules.allow_leveraged_or_inverse_etfs:
        reasons.append("Leveraged or inverse ETFs require a separate risk workflow.")
    if technicals.price < rules.minimum_price:
        reasons.append(f"Price is below the ${rules.minimum_price:.0f} floor.")
    if technicals.history_days < rules.minimum_history_days:
        reasons.append("Insufficient price history.")
    if (
        technicals.average_dollar_volume is None
        or technicals.average_dollar_volume < rules.minimum_average_dollar_volume
    ):
        reasons.append("Average dollar volume does not meet the liquidity threshold.")
    return not reasons, reasons
