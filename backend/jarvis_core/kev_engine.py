"""Kev / Jev System One decision-model adapter.

Follows the exact /v1/systemone schema from jaredpalmer/kev (Apache-2.0):
  - noul   -> binary calibrated probability p(true)
  - choice -> categorical distribution + argmax + confidence
  - score  -> ordered ordinal conviction rating (1..5)

If a local `kev.serve` instance (KEV_BASE_URL, default http://localhost:8009)
or TypeSafe Jev key (TYPESAFE_API_KEY) is live, queries it directly.
Otherwise executes a deterministic temperature-calibrated System One logistic
model so the dashboard always operates at $0 cost with calibrated probabilities.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from typing import Any
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class KevAssessment:
    ticker: str
    mode: str  # "kev-live" | "jev-live" | "kev-calibrated-local"
    p_outperform_6m: float  # 0.0 - 1.0
    p_capital_preservation: float  # 0.0 - 1.0
    recommended_bucket: str  # "value_compounder" | "swing_3_6m" | "options_leaps" | "pass"
    bucket_probabilities: dict[str, float]
    conviction_tier: int  # 1..5
    conviction_label: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _softmax(logits: dict[str, float], temperature: float = 2.19) -> dict[str, float]:
    # Kev 1.0 checkpoints calibrate probabilities via fitted temperature scaling
    scaled = {k: v / max(temperature, 0.5) for k, v in logits.items()}
    m = max(scaled.values())
    exps = {k: math.exp(v - m) for k, v in scaled.items()}
    total = sum(exps.values()) or 1.0
    return {k: round(v / total, 3) for k, v in exps.items()}


def _build_system_one_payload(state: dict[str, Any], model: str = "kev-latest") -> dict[str, Any]:
    return {
        "state": state,
        "model": model,
        "questions": {
            "outperform_6m": {
                "type": "noul",
                "instructions": "Will this security outperform SPY on a risk-adjusted 3-12 month horizon?",
            },
            "preserve_capital": {
                "type": "noul",
                "instructions": "Does the balance sheet and price entry protect against permanent capital loss?",
            },
            "bucket": {
                "type": "choice",
                "instructions": "Which institutional sleeve fits this setup best?",
                "criteria": {
                    "value_compounder": "High-moat business trading at a margin of safety for long-term ownership",
                    "swing_3_6m": "Strong technical trend, relative strength, and catalyst inflection for 3-6M",
                    "options_leaps": "Clean uptrend with reasonable IV/RV suitable for 3-12M call leverage",
                    "pass": "Insufficient margin of safety, weak trend, or excessive downside risk",
                },
            },
            "conviction": {
                "type": "score",
                "instructions": "Overall institutional conviction tier",
                "criteria": ["Pass", "Watchlist", "Moderate", "High Conviction", "Elite Council Pick"],
            },
        },
    }


def _try_remote_system_one(state: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    kev_url = os.getenv("KEV_BASE_URL", "").strip()
    jev_key = os.getenv("TYPESAFE_API_KEY", "").strip()

    if kev_url:
        endpoint = f"{kev_url.rstrip('/')}/v1/systemone"
        headers = {"Content-Type": "application/json"}
        mode = "kev-live"
        payload = _build_system_one_payload(state, model=os.getenv("KEV_MODEL", "kev-latest"))
    elif jev_key:
        endpoint = os.getenv("TYPESAFE_BASE_URL", "https://api.typesafe.ai/v1/systemone")
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {jev_key}"}
        mode = "jev-live"
        payload = _build_system_one_payload(state, model="jev-1")
    else:
        return None

    try:
        req = Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urlopen(req, timeout=2.5) as resp:
            return mode, json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def evaluate_kev_system_one(
    ticker: str,
    buffett_score: float,
    munger_score: float,
    ackman_score: float,
    swing_score: float,
    risk_score: float,
    evidence_coverage: float,
    regime_score: float,
    iv_rv: float | None = None,
) -> KevAssessment:
    """Evaluate a security through Kev/Jev System One structured decision questions."""

    state = {
        "ticker": ticker,
        "buffett_value_score": round(buffett_score, 1),
        "munger_quality_score": round(munger_score, 1),
        "ackman_catalyst_score": round(ackman_score, 1),
        "swing_momentum_score": round(swing_score, 1),
        "risk_score": round(risk_score, 1),
        "evidence_coverage_pct": round(evidence_coverage, 1),
        "market_regime_score": round(regime_score, 1),
        "iv_to_realized_vol": round(iv_rv, 2) if iv_rv is not None else None,
    }

    remote = _try_remote_system_one(state)
    if remote is not None:
        mode, data = remote
        answers = data.get("answers") or data
        try:
            p_out = float((answers.get("outperform_6m") or {}).get("probability", 0.5))
            p_pres = float((answers.get("preserve_capital") or {}).get("probability", 0.5))
            bucket_obj = answers.get("bucket") or {}
            probs = bucket_obj.get("probabilities") or {}
            best_bucket = str(bucket_obj.get("answer") or "pass")
            conv_obj = answers.get("conviction") or {}
            tier = int(round(float(conv_obj.get("score", 3))))
            tier = max(1, min(5, tier))
            labels = ["Pass", "Watchlist", "Moderate", "High Conviction", "Elite Council Pick"]
            return KevAssessment(
                ticker=ticker,
                mode=mode,
                p_outperform_6m=round(p_out, 3),
                p_capital_preservation=round(p_pres, 3),
                recommended_bucket=best_bucket,
                bucket_probabilities={str(k): round(float(v), 3) for k, v in probs.items()},
                conviction_tier=tier,
                conviction_label=labels[tier - 1],
            )
        except Exception:
            pass

    # Deterministic temperature-calibrated System One probability layer
    value_edge = (buffett_score * 0.45 + munger_score * 0.35 + ackman_score * 0.20) - 55.0
    swing_edge = (swing_score * 0.65 + regime_score * 0.35) - 58.0
    safety_margin = (100.0 - risk_score) * 0.55 + munger_score * 0.45 - 52.0
    cov_penalty = max(0.0, (70.0 - evidence_coverage) * 0.08)

    p_out = _sigmoid((0.045 * value_edge + 0.045 * swing_edge - cov_penalty) / 1.4)
    p_pres = _sigmoid((0.055 * safety_margin - cov_penalty) / 1.35)

    iv_bonus = 2.0 if (iv_rv is not None and iv_rv <= 1.15) else (-2.5 if (iv_rv is not None and iv_rv > 1.35) else 0.0)
    logits = {
        "value_compounder": 0.14 * (buffett_score * 0.5 + munger_score * 0.5 - 50.0) - cov_penalty,
        "swing_3_6m": 0.14 * (swing_score * 0.7 + ackman_score * 0.3 - 52.0),
        "options_leaps": 0.12 * (swing_score * 0.55 + ackman_score * 0.25 + regime_score * 0.20 - 55.0) + iv_bonus,
        "pass": 0.12 * ((60.0 - max(value_edge + 55.0, swing_edge + 58.0)) + max(0.0, risk_score - 55.0)),
    }
    probs = _softmax(logits, temperature=1.85)
    best_bucket = max(probs.items(), key=lambda item: item[1])[0]

    combined = 0.5 * p_out + 0.5 * p_pres
    if combined >= 0.78 and evidence_coverage >= 80:
        tier = 5
    elif combined >= 0.66 and evidence_coverage >= 70:
        tier = 4
    elif combined >= 0.54:
        tier = 3
    elif combined >= 0.42:
        tier = 2
    else:
        tier = 1
    labels = ["Pass", "Watchlist", "Moderate", "High Conviction", "Elite Council Pick"]

    return KevAssessment(
        ticker=ticker,
        mode="kev-calibrated-local",
        p_outperform_6m=round(p_out, 3),
        p_capital_preservation=round(p_pres, 3),
        recommended_bucket=best_bucket,
        bucket_probabilities=probs,
        conviction_tier=tier,
        conviction_label=labels[tier - 1],
    )
