"""Simulated Gateway/Server flow telemetry, built from real NSL-KDD rows.

The Gateway/Server topology itself is entirely fictional (a small fixed set
of mock hostnames) -- illustrative of LIFENET's *publicly described*
Gateway -> Server architecture shape, not real infrastructure. But every
flow's actual feature values (duration, byte counts, connection flags, ...)
are real NSL-KDD data, not invented. Field mapping is an honest adaptation,
not a synthesized fabrication -- see README "Data & methodology".

Normal-mode ticks sample only from KDDTrain+ (KDDTest+ is reserved purely
for the classifier's held-out evaluation). Attack injection draws from
`demo_attack_pool.json` -- the model's own pre-validated high-confidence
real attack rows (see scripts/train_classifier.py), not randomly-selected
attack rows, so the injected demo is reliably detected without being a
scripted/fake score.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pandas as pd

from app.config import settings
from app.nsl_kdd_data import FEATURE_COLUMNS, load_dataframe

AttackCategory = Literal["dos", "probe", "r2l", "u2r"]
FlowCategory = Literal["normal", "dos", "probe", "r2l", "u2r"]

GATEWAYS: list[str] = [f"gateway-{i:02d}.demo.local" for i in range(1, 9)]
SERVER = "server.lifenet-demo.local"

ATTACK_CATEGORIES: tuple[AttackCategory, ...] = ("dos", "probe", "r2l", "u2r")


@dataclass(frozen=True)
class BurstState:
    category: AttackCategory | None = None
    ticks_remaining: int = 0


@dataclass(frozen=True)
class FlowSample:
    flow_record: dict
    feature_row: dict
    category: FlowCategory


_normal_rows_cache: pd.DataFrame | None = None
_demo_pool_cache: dict | None = None


def _get_normal_rows() -> pd.DataFrame:
    global _normal_rows_cache
    if _normal_rows_cache is None:
        df = load_dataframe(settings.nsl_kdd_train_path)
        _normal_rows_cache = df[df["label"] == "normal"].reset_index(drop=True)
    return _normal_rows_cache


def _get_demo_pool() -> dict:
    global _demo_pool_cache
    if _demo_pool_cache is None:
        _demo_pool_cache = json.loads(Path(settings.demo_attack_pool_path).read_text())
    return _demo_pool_cache


def _build_flow_record(rng, feature_row: dict, label: str, ref_suffix: str) -> dict:
    return {
        "flow_id": f"flow_{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "src_endpoint": rng.choice(GATEWAYS),
        "dst_endpoint": SERVER,
        "protocol": str(feature_row["protocol_type"]).upper(),
        "duration_ms": round(float(feature_row["duration"]) * 1000, 1),
        "bytes_sent": int(feature_row["src_bytes"]),
        "bytes_received": int(feature_row["dst_bytes"]),
        "flag_sequence": feature_row["flag"],
        "source_pattern_ref": f"nsl_kdd_{label}_{ref_suffix}",
    }


def sample_normal_flow(rng) -> FlowSample:
    df = _get_normal_rows()
    idx = rng.randrange(len(df))
    feature_row = df.iloc[idx][FEATURE_COLUMNS].to_dict()
    flow_record = _build_flow_record(rng, feature_row, label="normal", ref_suffix=str(idx))
    return FlowSample(flow_record=flow_record, feature_row=feature_row, category="normal")


def sample_attack_flow(rng, category: AttackCategory) -> FlowSample:
    pool = _get_demo_pool()
    if category not in pool or not pool[category]:
        raise ValueError(f"no demo attack pool entries for category: {category}")
    entry = rng.choice(pool[category])
    flow_record = _build_flow_record(
        rng, entry["features"], label=entry["label"], ref_suffix=uuid.uuid4().hex[:6]
    )
    return FlowSample(flow_record=flow_record, feature_row=entry["features"], category=category)


def start_burst(category: str) -> BurstState:
    if category not in ATTACK_CATEGORIES:
        raise ValueError(f"unknown attack category: {category!r}, expected one of {ATTACK_CATEGORIES}")
    return BurstState(category=category, ticks_remaining=settings.attack_burst_ticks)


def next_flow(rng, burst: BurstState) -> tuple[FlowSample, BurstState]:
    """Pure: given an rng and the current burst state, returns the next flow
    sample and the (possibly advanced/cleared) burst state. No burst active
    -> always normal. Burst active -> ~attack_burst_anomalous_prob chance of
    an attack-pool row each tick, ticks_remaining decrements either way,
    burst clears once it reaches zero."""
    if burst.ticks_remaining > 0:
        if rng.random() < settings.attack_burst_anomalous_prob:
            sample = sample_attack_flow(rng, burst.category)
        else:
            sample = sample_normal_flow(rng)
        remaining = burst.ticks_remaining - 1
        new_burst = BurstState(category=burst.category, ticks_remaining=remaining) if remaining > 0 else BurstState()
        return sample, new_burst

    return sample_normal_flow(rng), burst
