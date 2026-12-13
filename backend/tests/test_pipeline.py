from datetime import datetime, timezone

import numpy as np
import pandas as pd

from jarvis_core.config import ScanConfig
from jarvis_core.models import FundamentalSnapshot
from jarvis_core.pipeline import JarvisPipeline
from jarvis_core.storage import ResearchLedger


class FakeGateway:
    """Deterministic data source that makes the orchestration test network-free."""

    @staticmethod
    def history() -> pd.DataFrame:
        index = pd.bdate_range("2025-01-01", periods=320, tz="UTC")
        close = np.linspace(80, 110, len(index))
        volume = np.full(len(index), 2_000_000)
        return pd.DataFrame(
            {
                "Open": close - 0.5,
                "High": close + 1,
                "Low": close - 1,
                "Close": close,
                "Volume": volume,
            },
            index=index,
        )

    def histories(self, instruments, period):
        return {instrument.ticker: self.history() for instrument in instruments}

    def fundamentals(self, ticker):
        return FundamentalSnapshot(
            ticker=ticker,
            as_of=datetime.now(timezone.utc),
            revenue_growth=0.25,
            earnings_growth=0.25,
            gross_margin=0.60,
            operating_margin=0.25,
            profit_margin=0.20,
            return_on_equity=0.20,
            return_on_assets=0.15,
            debt_to_equity=50,
            current_ratio=1.8,
            free_cashflow=1_000_000,
            market_cap=10_000_000_000,
            trailing_pe=18,
            forward_pe=16,
            peg_ratio=1.1,
            price_to_book=2.5,
        )

    def catalysts(self, ticker):
        return []


def test_pipeline_persists_an_auditable_run(tmp_path) -> None:
    database_path = tmp_path / "jarvis_test.db"
    result = JarvisPipeline(FakeGateway()).run(
        ScanConfig(
            max_instruments=20,
            database_path=database_path,
            include_catalysts=False,
            minimum_composite_score=40,
        )
    )

    assert result.regime.score > 50
    assert len(result.rotations) == 11
    assert result.candidates
    assert database_path.exists()
    assert ResearchLedger(database_path).leaderboard(result.run_id)
