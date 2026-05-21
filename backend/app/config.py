from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./yoga_local.db"
    cors_origins: str = "http://localhost:3000"
    crawl_interval_days: int = 7
    user_agent: str = (
        "YogaAggregatorBot/1.0 (+https://github.com/yoga-aggregator; research crawler)"
    )
    request_timeout: float = 20.0
    max_schedule_age_days: int = 14
    min_future_classes: int = 1

    class Config:
        env_file = ".env"


settings = Settings()
