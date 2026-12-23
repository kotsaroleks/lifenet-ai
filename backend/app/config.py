from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./data/app.db"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    sample_rate_hz: int = 500
    frame_interval_ms: int = 200
    samples_per_frame: int = 100  # sample_rate_hz * frame_interval_ms / 1000

    max_run_duration_s: int = 90
    triage_min_beats: int = 3
    triage_min_elapsed_s: float = 3.0
    triage_window_beats: int = 8
    triage_window_s: float = 4.0
    # A "Routine" verdict only locks in an alert after this much time has
    # elapsed, so a STEMI/Stroke signal has a fair chance to accumulate
    # enough beats/consistency first (STEMI/Stroke verdicts always fire
    # immediately once evaluable -- only Routine waits it out).
    routine_confirm_elapsed_s: float = 6.0

    # ST-elevation / STEMI thresholds
    st_elevation_threshold_mv: float = 0.15
    st_elevation_consistency_min: float = 0.70
    st_elevation_range_max_mv: float = 0.40

    # vitals thresholds
    tachycardia_hr_bpm: float = 100.0
    hypertension_systolic_stemi: float = 140.0
    hypertension_systolic_stroke: float = 160.0
    low_spo2_pct: float = 96.0

    # stroke scale
    stroke_scale_positive_count: int = 2

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
