from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3007,http://localhost:5181"

    anomaly_classifier_path: str = "./app/data/anomaly_classifier.joblib"
    anomaly_classifier_meta_path: str = "./app/data/anomaly_classifier_meta.json"
    demo_attack_pool_path: str = "./app/data/demo_attack_pool.json"
    nsl_kdd_train_path: str = "./app/data/KDDTrain+.txt"
    nsl_kdd_test_path: str = "./app/data/KDDTest+.txt"

    telemetry_tick_interval_s: float = 0.25
    telemetry_backfill_size: int = 50

    # Detection Service rolling-window escalation thresholds.
    # Window must stay small relative to tick_interval * attack_burst_ticks, or a single burst's
    # anomalous flows get diluted below the rate threshold by the window's steady-state background
    # volume (at 0.25s/tick, a 15s window holds ~60 flows -- an 18-tick burst at ~70% anomalous
    # yields ~12-13 anomalous flows, giving a rate of ~0.20-0.22, comfortably above 0.15).
    detection_window_seconds: float = 15.0
    detection_anomaly_rate_threshold: float = 0.15
    detection_min_anomalous_floor: int = 5
    detection_cooldown_seconds: float = 20.0

    # Inject-attack demo control: interleaved burst, not a pure on/off block.
    attack_burst_ticks: int = 18
    attack_burst_anomalous_prob: float = 0.7

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
