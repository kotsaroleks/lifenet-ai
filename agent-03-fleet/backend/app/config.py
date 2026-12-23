from pathlib import Path

from pydantic_settings import BaseSettings

_APP_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3002,http://localhost:5175"

    fleet_size: int = 30
    rng_seed: int = 42

    nasa_capacity_fade_csv: str = str(_APP_DIR / "data" / "nasa_pcoe_capacity_fade.csv")
    ai4i_csv: str = str(_APP_DIR / "data" / "ai4i_2020.csv")

    battery_ids: list[str] = ["nasa_pcoe_B0005", "nasa_pcoe_B0006", "nasa_pcoe_B0007", "nasa_pcoe_B0018"]
    capacity_replacement_threshold_pct: float = 70.0
    rul_rolling_window: int = 20
    cycles_per_day: float = 1.0

    battery_rul_ticket_days: float = 14.0
    self_test_ticket_threshold: float = 0.7
    self_test_fail_threshold: float = 0.5
    ticket_snooze_hours: float = 24.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
