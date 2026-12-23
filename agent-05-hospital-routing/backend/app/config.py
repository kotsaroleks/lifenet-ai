from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3004,http://localhost:5177"

    osrm_base_url: str = "https://router.project-osrm.org"
    osrm_timeout_s: float = 4.0
    osrm_candidate_cap: int = 6
    osrm_min_interval_s: float = 1.05  # stay under OSRM's public-demo 1 req/sec cap

    # Fallback drive-time estimate when OSRM is unreachable: haversine_km *
    # this factor. Derived from an assumed ~40 km/h avg urban/suburban speed
    # (1.5 min/km) times a 1.3x road-network-vs-straight-line multiplier.
    haversine_fallback_min_per_km: float = 1.95

    minutes_per_tick: float = 30.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
