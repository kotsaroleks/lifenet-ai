from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3005,http://localhost:5178"

    agent02_base_url: str = "http://host.docker.internal:8021"
    agent02_fetch_timeout_s: float = 3.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
