from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "./db_data/app.db"
    cors_origins: str = "http://localhost:3006,http://localhost:5179"

    # A fixed, small set of demo trainees standing in for a real cohort roster
    # -- see cohort_service.py / README.
    demo_cohort_id: str = "demo_cohort_alpha"
    demo_cohort_trainee_ids: list[str] = [
        "trainee_demo_01",
        "trainee_demo_02",
        "trainee_demo_03",
        "trainee_demo_04",
        "trainee_demo_05",
        "trainee_demo_06",
    ]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
