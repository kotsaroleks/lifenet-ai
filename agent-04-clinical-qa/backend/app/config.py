from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3003,http://localhost:5176"

    default_batch_size: int = 200
    rng_seed: int | None = None  # None = true randomness per batch

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
