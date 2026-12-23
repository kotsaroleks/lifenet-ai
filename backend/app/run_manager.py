from __future__ import annotations

import asyncio
import logging
import random
import uuid
from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app import alert_service
from app.config import settings
from app.connection_manager import connection_manager
from app.db import async_session_factory
from app.ecg_generator import EcgGenerator
from app.models_db import RunRow
from app.schemas import EcgSource, StreamFrame, VitalsPayload
from app.triage_engine import Beat, can_evaluate, classify, detect_beats, extract_features
from app.vitals_generator import VitalsGenerator

logger = logging.getLogger(__name__)

FRAME_DT = settings.frame_interval_ms / 1000.0

_UNIT_IDS = ["M12", "M17", "M23", "M31", "R8"]
_AGE_BANDS = ["30-40", "40-50", "50-60", "60-70", "70-80"]
_SEXES = ["M", "F"]

_CHIEF_COMPLAINT_TEMPLATES = {
    "STEMI": "chest pain, diaphoresis, shortness of breath",
    "Neither": "minor laceration, stable, ambulatory prior to transport",
    "Stroke": "sudden facial droop, left-sided weakness, slurred speech, onset ~{onset} min ago",
}


async def _mark_stopped(run_id: str) -> None:
    async with async_session_factory() as session:
        row = await session.get(RunRow, run_id)
        if row is not None:
            row.status = "stopped"
            await session.commit()


def _build_patient_context(scenario: str, rng: random.Random) -> dict:
    age_estimate = rng.choice(_AGE_BANDS)
    sex = rng.choice(_SEXES)

    if scenario == "Stroke":
        onset = rng.randint(20, 40)
        return {
            "age_estimate": age_estimate,
            "sex": sex,
            "chief_complaint": _CHIEF_COMPLAINT_TEMPLATES["Stroke"].format(onset=onset),
            "stroke_scale": {"facial_droop": True, "arm_drift": True, "speech_slurred": True},
            "last_known_well_minutes": onset,
        }

    return {
        "age_estimate": age_estimate,
        "sex": sex,
        "chief_complaint": _CHIEF_COMPLAINT_TEMPLATES[scenario],
        "stroke_scale": {"facial_droop": False, "arm_drift": False, "speech_slurred": False},
        "last_known_well_minutes": 999,
    }


@dataclass
class RunState:
    run_id: str
    scenario: str
    unit_id: str
    eta_minutes: int
    started_at: datetime
    patient_context: dict
    ecg: EcgGenerator
    vitals: VitalsGenerator
    status: str = "running"
    stop_requested: bool = False
    latest_vitals: dict = field(default_factory=dict)
    beats: list[Beat] = field(default_factory=list)
    smoothed_vitals: dict | None = None
    alert_created: bool = False
    task: asyncio.Task | None = None
    timestamps: list[float] = field(default_factory=list)
    samples: list[float] = field(default_factory=list)


MAX_ACTIVE_RUNS = 10
MAX_FINISHED_RUNS = 50  # kept in memory for their last vitals; the database keeps all


class TooManyRunsError(Exception):
    pass


class RunManager:
    def __init__(self) -> None:
        self._runs: dict[str, RunState] = {}

    def get_run(self, run_id: str) -> RunState | None:
        return self._runs.get(run_id)

    def active_run_ids(self) -> list[str]:
        return [run_id for run_id, state in self._runs.items() if state.status == "running"]

    # A stream is asked to stop and leaves its loop between frames. Cancelling
    # the task could cut a database write in half and leave SQLite locked.

    def forget(self, run_id: str) -> None:
        state = self._runs.pop(run_id, None)
        if state is not None:
            state.stop_requested = True

    async def shutdown(self) -> None:
        for state in self._runs.values():
            state.stop_requested = True
        tasks = [state.task for state in self._runs.values() if state.task is not None and not state.task.done()]
        await asyncio.gather(*tasks, return_exceptions=True)

    def _evict_finished(self) -> None:
        finished = [run_id for run_id, state in self._runs.items() if state.status != "running"]
        for run_id in finished[: max(0, len(finished) - MAX_FINISHED_RUNS)]:
            del self._runs[run_id]

    async def start_run(self, scenario: str) -> RunState:
        if len(self.active_run_ids()) >= MAX_ACTIVE_RUNS:
            raise TooManyRunsError()
        self._evict_finished()
        run_id = f"run_{uuid.uuid4().hex[:8]}"
        rng = random.Random()
        unit_id = rng.choice(_UNIT_IDS)
        eta_minutes = rng.randint(4, 9)
        started_at = datetime.now(timezone.utc)
        patient_context = _build_patient_context(scenario, rng)

        state = RunState(
            run_id=run_id,
            scenario=scenario,
            unit_id=unit_id,
            eta_minutes=eta_minutes,
            started_at=started_at,
            patient_context=patient_context,
            ecg=EcgGenerator(scenario=scenario),
            vitals=VitalsGenerator(scenario=scenario),
        )
        self._runs[run_id] = state

        async with async_session_factory() as session:
            session.add(
                RunRow(
                    run_id=run_id,
                    scenario=scenario,
                    status="running",
                    started_at=started_at,
                    unit_id=unit_id,
                    eta_minutes=eta_minutes,
                    patient_context=patient_context,
                )
            )
            await session.commit()

        state.task = asyncio.create_task(self._stream_run(state))
        return state

    async def _maybe_fire_alert(self, state: RunState, elapsed: float) -> None:
        features = extract_features(
            state.beats,
            elapsed_s=elapsed,
            latest_vitals=state.latest_vitals,
            previous_smoothed_vitals=state.smoothed_vitals,
        )
        state.smoothed_vitals = features.smoothed_vitals

        if not can_evaluate(features):
            return

        result = classify(features, state.patient_context)

        # STEMI/Stroke-suspect fire the moment they're detected. A "Routine"
        # verdict waits out routine_confirm_elapsed_s first, so an acute
        # signal that just hasn't accumulated enough beats yet isn't
        # pre-empted by a premature routine call (no re-drafting happens
        # once an alert exists, so this first call is final).
        if result.suspected_condition == "Routine" and elapsed < settings.routine_confirm_elapsed_s:
            return

        state.alert_created = True
        async with async_session_factory() as session:
            await alert_service.create_alert(
                session,
                run_id=state.run_id,
                patient_snapshot={
                    "age_estimate": state.patient_context["age_estimate"],
                    "sex": state.patient_context["sex"],
                    "chief_complaint": state.patient_context["chief_complaint"],
                },
                eta_minutes=state.eta_minutes,
                result=result,
            )

    async def _stream_run(self, state: RunState) -> None:
        elapsed = 0.0
        frame_index = 0
        loop = asyncio.get_running_loop()
        next_frame_at = loop.time()
        try:
            while elapsed < settings.max_run_duration_s and not state.stop_requested:
                state.latest_vitals = state.vitals.step(FRAME_DT)
                frame = state.ecg.sample_frame(
                    t_start=elapsed,
                    n_samples=settings.samples_per_frame,
                    sample_rate_hz=settings.sample_rate_hz,
                    current_hr_bpm=state.latest_vitals["heart_rate_bpm"],
                )

                for i, value in enumerate(frame.samples_mv):
                    state.timestamps.append(elapsed + i / settings.sample_rate_hz)
                    state.samples.append(value)

                cutoff = elapsed - (settings.triage_window_s + 1.0)
                expired = bisect_left(state.timestamps, cutoff)
                del state.timestamps[:expired]
                del state.samples[:expired]

                message = StreamFrame(
                    run_id=state.run_id,
                    unit_id=state.unit_id,
                    timestamp=datetime.now(timezone.utc),
                    vitals=VitalsPayload(**state.latest_vitals),
                    ecg_lead_ii_mv=frame.samples_mv,
                    source=EcgSource(record_id=f"{state.run_id}_{frame_index:04d}"),
                )
                await connection_manager.broadcast_to_run(state.run_id, message.model_dump(mode="json"))

                if not state.alert_created:
                    state.beats = detect_beats(state.timestamps, state.samples)
                    await self._maybe_fire_alert(state, elapsed)

                frame_index += 1
                elapsed += FRAME_DT
                # Sleep until the next frame is due, so analysis time does not slow the stream.
                next_frame_at += FRAME_DT
                await asyncio.sleep(max(0.0, next_frame_at - loop.time()))
        except Exception:
            logger.exception("run %s stopped on an error", state.run_id)
        finally:
            state.status = "stopped"
            await _mark_stopped(state.run_id)


run_manager = RunManager()
