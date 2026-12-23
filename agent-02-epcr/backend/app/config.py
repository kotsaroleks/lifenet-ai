from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./data/app.db"
    cors_origins: str = "http://localhost:3001,http://localhost:5174"

    # Best-effort cross-agent integration with Agent 01's backend. Docker Desktop
    # resolves host.docker.internal to the host machine -- "localhost" from inside
    # this container would mean itself, not Agent 01's container.
    agent01_base_url: str = "http://host.docker.internal:8010"
    agent01_fetch_timeout_s: float = 1.5

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
