from datetime import datetime, timezone

import numpy as np
import pandas as pd

from jarvis_core.data import ResearchDataGateway
from jarvis_core.models import AssetType, Instrument


def sample_history() -> pd.DataFrame:
    index = pd.bdate_range("2025-01-01", periods=300, tz="UTC")
    close = np.linspace(100, 140, len(index))
    return pd.DataFrame(
        {
            "Open": close - 0.5,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": np.full(len(index), 2_000_000),
        },
        index=index,
    )


def test_missing_yfinance_batch_uses_the_secure_chart_fallback() -> None:
    calls = {"batch": 0, "fallback": 0}

    def empty_batch(**_kwargs):
        calls["batch"] += 1
        return pd.DataFrame()

    def fallback(ticker: str, period: str):
        calls["fallback"] += 1
        assert ticker == "SPY"
        assert period == "2y"
        return sample_history()

    gateway = ResearchDataGateway(history_downloader=empty_batch, direct_history_fetcher=fallback)
    instrument = Instrument("SPY", "SPDR S&P 500 ETF Trust", AssetType.ETF, "Market")
    histories = gateway.histories([instrument], "2y")

    assert calls == {"batch": 1, "fallback": 1}
    assert "SPY" in histories
    assert gateway.history_status["SPY"] == "Yahoo Finance public chart fallback"


def test_successful_history_is_cached_for_the_short_research_window() -> None:
    calls = {"batch": 0, "fallback": 0}

    def empty_batch(**_kwargs):
        calls["batch"] += 1
        return pd.DataFrame()

    def fallback(_ticker: str, _period: str):
        calls["fallback"] += 1
        return sample_history()

    gateway = ResearchDataGateway(history_downloader=empty_batch, direct_history_fetcher=fallback)
    instrument = Instrument("SPY", "SPDR S&P 500 ETF Trust", AssetType.ETF, "Market")
    gateway.histories([instrument], "2y")
    gateway.histories([instrument], "2y")

    assert calls == {"batch": 1, "fallback": 1}
    assert gateway.history_status["SPY"].endswith("(cached)")
