"""External data adapters (free-tier zero-key + pre-wired paid slots)."""

from .macro import MacroSnapshot, fetch_macro_snapshot
from .nasdaq import fetch_nasdaq_option_calls
from .paid_adapters import PROVIDER_CATALOG, FMPAdapter, PolygonAdapter
from .sec_edgar import SecSummary, fetch_sec_summary

__all__ = [
    "MacroSnapshot",
    "fetch_macro_snapshot",
    "fetch_nasdaq_option_calls",
    "PROVIDER_CATALOG",
    "FMPAdapter",
    "PolygonAdapter",
    "SecSummary",
    "fetch_sec_summary",
]
