"""JARVIS Capital FastAPI Backend — Institutional Equity & Derivatives Intelligence."""

from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from jarvis_core.data import ResearchDataGateway
from jarvis_core.providers.macro import fetch_macro_snapshot
from jarvis_core.providers.paid_adapters import PROVIDER_CATALOG, FMPAdapter, PolygonAdapter
from jarvis_core.providers.sec_edgar import fetch_sec_summary
from jarvis_core.service import get_or_hydrate_latest_board, run_live_council_scan

app = FastAPI(
    title="JARVIS Capital Institutional Research API",
    version="6.0.0",
    description="Buffett × Munger × Ackman Institutional Equity, 3-6M Swing, and 3-12M Options Intelligence",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_SCAN_LOCK = threading.Lock()
_SCAN_STATE: dict[str, Any] = {
    "running": False,
    "started_at": None,
    "finished_at": None,
    "last_error": None,
    "last_run_id": None,
}
_GATEWAY = ResearchDataGateway()


class ScanRequest(BaseModel):
    limit: int = 80
    include_options: bool = True
    include_sec: bool = True


class ProviderConfigRequest(BaseModel):
    fmp_api_key: str | None = None
    polygon_api_key: str | None = None
    kev_base_url: str | None = None
    sec_edgar_contact: str | None = None


class ProviderTestRequest(BaseModel):
    provider: str
    api_key: str


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "jarvis-capital-api",
        "version": "6.0.0",
        "zero_cost_mode": True,
        "scan_running": _SCAN_STATE["running"],
    }


@app.get("/api/dashboard")
def get_dashboard() -> dict[str, Any]:
    try:
        board = get_or_hydrate_latest_board()
        board["scan_status"] = _SCAN_STATE
        return board
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/scan/status")
def scan_status() -> dict[str, Any]:
    return dict(_SCAN_STATE)


@app.post("/api/scan")
def trigger_scan(req: ScanRequest) -> dict[str, Any]:
    with _SCAN_LOCK:
        if _SCAN_STATE["running"]:
            return {"accepted": False, "message": "A scan is already running.", "status": _SCAN_STATE}
        _SCAN_STATE["running"] = True
        _SCAN_STATE["started_at"] = datetime.now(timezone.utc).isoformat()
        _SCAN_STATE["last_error"] = None

    def _worker() -> None:
        try:
            board = run_live_council_scan(
                limit=max(15, min(90, req.limit)),
                include_options=req.include_options,
                include_sec=req.include_sec,
            )
            with _SCAN_LOCK:
                _SCAN_STATE["last_run_id"] = board.get("run_id")
                _SCAN_STATE["finished_at"] = datetime.now(timezone.utc).isoformat()
        except Exception as exc:
            with _SCAN_LOCK:
                _SCAN_STATE["last_error"] = str(exc)
                _SCAN_STATE["finished_at"] = datetime.now(timezone.utc).isoformat()
        finally:
            with _SCAN_LOCK:
                _SCAN_STATE["running"] = False

    if os.getenv("VERCEL"):
        _worker()
        return {"accepted": True, "message": "Live market scan completed.", "status": _SCAN_STATE}

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    return {"accepted": True, "message": "Live market scan started.", "status": _SCAN_STATE}


@app.get("/api/ticker/{ticker}")
def ticker_detail(ticker: str) -> dict[str, Any]:
    sym = ticker.upper().strip()
    if not sym or len(sym) > 12:
        raise HTTPException(status_code=400, detail="Invalid ticker symbol.")
    candles = _GATEWAY.daily_candles(sym, period="1y")
    sec = fetch_sec_summary(sym)
    catalysts = [
        {
            "headline": c.headline,
            "published_at": c.published_at.isoformat() if c.published_at else None,
            "source_name": c.source_name,
            "url": c.url,
            "categories": list(c.categories),
            "sentiment": c.sentiment,
        }
        for c in _GATEWAY.catalysts(sym)[:8]
    ]
    return {
        "ticker": sym,
        "candles": candles,
        "sec_edgar": sec.to_dict(),
        "catalysts": catalysts,
    }


@app.get("/api/macro")
def get_macro() -> dict[str, Any]:
    return fetch_macro_snapshot().to_dict()


@app.get("/api/providers")
def list_providers() -> dict[str, Any]:
    fmp = FMPAdapter()
    poly = PolygonAdapter()
    return {
        "catalog": [item.to_dict() for item in PROVIDER_CATALOG],
        "active": {
            "fmp_configured": fmp.configured,
            "polygon_configured": poly.configured,
            "kev_base_url": os.getenv("KEV_BASE_URL", ""),
            "sec_edgar_contact": os.getenv("SEC_EDGAR_CONTACT", "research@upendrareddy24.local"),
        },
    }


@app.post("/api/providers/config")
def save_provider_config(req: ProviderConfigRequest) -> dict[str, Any]:
    env_file = Path(__file__).resolve().parent / ".env.local"
    updates: dict[str, str] = {}
    if req.fmp_api_key is not None:
        os.environ["FMP_API_KEY"] = req.fmp_api_key.strip()
        updates["FMP_API_KEY"] = req.fmp_api_key.strip()
    if req.polygon_api_key is not None:
        os.environ["POLYGON_API_KEY"] = req.polygon_api_key.strip()
        updates["POLYGON_API_KEY"] = req.polygon_api_key.strip()
    if req.kev_base_url is not None:
        os.environ["KEV_BASE_URL"] = req.kev_base_url.strip()
        updates["KEV_BASE_URL"] = req.kev_base_url.strip()
    if req.sec_edgar_contact is not None:
        os.environ["SEC_EDGAR_CONTACT"] = req.sec_edgar_contact.strip()
        updates["SEC_EDGAR_CONTACT"] = req.sec_edgar_contact.strip()

    existing: dict[str, str] = {}
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
    existing.update(updates)
    env_file.write_text("\n".join(f"{k}={v}" for k, v in existing.items() if v) + "\n", encoding="utf-8")
    return {"saved": True, "active": list_providers()["active"]}


@app.post("/api/providers/test")
def test_provider(req: ProviderTestRequest) -> dict[str, Any]:
    prov = req.provider.lower().strip()
    if prov == "fmp":
        return FMPAdapter(api_key=req.api_key).test_connection()
    if prov == "polygon":
        return PolygonAdapter(api_key=req.api_key).test_connection()
    raise HTTPException(status_code=400, detail=f"Unknown provider: {req.provider}")
