"""Append-only local research ledger.

The legacy database is left untouched. V5 stores every scan configuration and
candidate snapshot in its own database so results can be audited and compared.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import ScanResult, as_jsonable


class ResearchLedger:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS scan_runs (
                    run_id TEXT PRIMARY KEY,
                    generated_at TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    regime_json TEXT NOT NULL,
                    rotations_json TEXT NOT NULL,
                    source_status_json TEXT NOT NULL,
                    notices_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS candidate_snapshots (
                    run_id TEXT NOT NULL,
                    rank INTEGER NOT NULL,
                    ticker TEXT NOT NULL,
                    asset_type TEXT NOT NULL,
                    sector TEXT,
                    composite_score REAL NOT NULL,
                    coverage REAL NOT NULL,
                    status TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    candidate_json TEXT NOT NULL,
                    PRIMARY KEY (run_id, ticker),
                    FOREIGN KEY (run_id) REFERENCES scan_runs(run_id)
                );

                CREATE INDEX IF NOT EXISTS idx_candidate_snapshots_run_rank
                    ON candidate_snapshots(run_id, rank);

                CREATE TABLE IF NOT EXISTS option_setups (
                    run_id TEXT NOT NULL,
                    rank INTEGER NOT NULL,
                    ticker TEXT NOT NULL,
                    contract_symbol TEXT NOT NULL,
                    expiration TEXT NOT NULL,
                    days_to_expiry INTEGER NOT NULL,
                    setup_score REAL NOT NULL,
                    status TEXT NOT NULL,
                    implied_volatility REAL NOT NULL,
                    iv_to_realized_volatility REAL NOT NULL,
                    spread_percent REAL NOT NULL,
                    option_json TEXT NOT NULL,
                    PRIMARY KEY (run_id, contract_symbol),
                    FOREIGN KEY (run_id) REFERENCES scan_runs(run_id)
                );

                CREATE INDEX IF NOT EXISTS idx_option_setups_run_rank
                    ON option_setups(run_id, rank);

                CREATE TABLE IF NOT EXISTS council_boards (
                    run_id TEXT PRIMARY KEY,
                    generated_at TEXT NOT NULL,
                    board_json TEXT NOT NULL
                );
                """
            )

    def save_board(self, run_id: str, generated_at: str, board_payload: dict[str, Any]) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO council_boards (run_id, generated_at, board_json)
                VALUES (?, ?, ?)
                """,
                (run_id, generated_at, json.dumps(board_payload)),
            )

    def latest_board(self) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT run_id, generated_at, board_json
                FROM council_boards
                ORDER BY generated_at DESC
                LIMIT 1
                """
            ).fetchone()
        if not row:
            return None
        return json.loads(row["board_json"])

    def latest_raw_scan(self) -> dict[str, Any] | None:
        with self._connect() as connection:
            run = connection.execute(
                """
                SELECT run_id, generated_at, config_json, regime_json, rotations_json,
                       source_status_json, notices_json
                FROM scan_runs
                ORDER BY generated_at DESC
                LIMIT 1
                """
            ).fetchone()
            if not run:
                return None
            rows = connection.execute(
                """
                SELECT candidate_json
                FROM candidate_snapshots
                WHERE run_id = ?
                ORDER BY rank
                """,
                (run["run_id"],),
            ).fetchall()
        return {
            "run_id": run["run_id"],
            "generated_at": run["generated_at"],
            "config": json.loads(run["config_json"]),
            "regime": json.loads(run["regime_json"]),
            "rotations": json.loads(run["rotations_json"]),
            "source_status": json.loads(run["source_status_json"]),
            "notices": json.loads(run["notices_json"]),
            "candidates": [json.loads(r["candidate_json"]) for r in rows],
        }

    def save(self, result: ScanResult) -> None:
        payload = as_jsonable(result)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO scan_runs (
                    run_id, generated_at, config_json, regime_json, rotations_json,
                    source_status_json, notices_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.generated_at.isoformat(),
                    json.dumps(payload["config"]),
                    json.dumps(payload["regime"]),
                    json.dumps(payload["rotations"]),
                    json.dumps(payload["source_status"]),
                    json.dumps(payload["notices"]),
                ),
            )
            connection.executemany(
                """
                INSERT OR REPLACE INTO candidate_snapshots (
                    run_id, rank, ticker, asset_type, sector, composite_score,
                    coverage, status, risk_score, candidate_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        result.run_id,
                        index,
                        candidate.instrument.ticker,
                        candidate.instrument.asset_type.value,
                        candidate.instrument.sector,
                        candidate.composite_score,
                        candidate.evidence_coverage,
                        candidate.status,
                        candidate.risks.overall,
                        json.dumps(as_jsonable(candidate)),
                    )
                    for index, candidate in enumerate(result.candidates, start=1)
                ],
            )
            connection.executemany(
                """
                INSERT OR REPLACE INTO option_setups (
                    run_id, rank, ticker, contract_symbol, expiration, days_to_expiry,
                    setup_score, status, implied_volatility, iv_to_realized_volatility,
                    spread_percent, option_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        result.run_id,
                        index,
                        setup.underlying_ticker,
                        setup.contract.contract_symbol,
                        setup.contract.expiration,
                        setup.contract.days_to_expiry,
                        setup.setup_score,
                        setup.status,
                        setup.contract.implied_volatility,
                        setup.iv_to_realized_volatility,
                        setup.contract.spread_percent,
                        json.dumps(as_jsonable(setup)),
                    )
                    for index, setup in enumerate(result.option_setups, start=1)
                ],
            )

    def recent_runs(self, limit: int = 10) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT run_id, generated_at, regime_json, notices_json
                FROM scan_runs
                ORDER BY generated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "run_id": row["run_id"],
                "generated_at": row["generated_at"],
                "regime": json.loads(row["regime_json"]),
                "notices": json.loads(row["notices_json"]),
            }
            for row in rows
        ]

    def leaderboard(self, run_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT rank, ticker, asset_type, sector, composite_score, coverage,
                       status, risk_score
                FROM candidate_snapshots
                WHERE run_id = ?
                ORDER BY rank
                LIMIT ?
                """,
                (run_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def option_leaderboard(self, run_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT rank, ticker, contract_symbol, expiration, days_to_expiry,
                       setup_score, status, implied_volatility,
                       iv_to_realized_volatility, spread_percent
                FROM option_setups
                WHERE run_id = ?
                ORDER BY rank
                LIMIT ?
                """,
                (run_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]
