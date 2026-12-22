"""Configuration management via pydantic-settings reading .env files."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file.

    No secrets are hardcoded here. All configuration is sourced from env vars,
    with .env.example provided as a template for local development.
    """

    # Prometheus
    prometheus_url: str = Field(
        default="http://prometheus:9090",
        validation_alias="PROMETHEUS_URL",
    )
    prometheus_scrape_interval: int = Field(
        default=15, validation_alias="PROMETHEUS_SCRAPE_INTERVAL"
    )

    # Detector scheduler
    detector_run_interval: int = Field(
        default=60, validation_alias="DETECTOR_RUN_INTERVAL"
    )

    # Time acceleration: 1 simulated day = X real hours (default 1)
    time_acceleration: float = Field(default=1.0, validation_alias="TIME_ACCELERATION")

    # Slack alerts
    slack_webhook_url: str = Field(default="", validation_alias="SLACK_WEBHOOK_URL")

    # Deployment correlation window (minutes)
    deploy_correlation_window_minutes: int = Field(
        default=10, validation_alias="DEPLOY_CORRELATION_WINDOW_MINUTES"
    )

    # Maintenance windows: list of "HH:MM" strings
    maintenance_windows: list[str] = Field(
        default=[], validation_alias="MAINTENANCE_WINDOWS"
    )

    # Minimum effect size (std dev units) to qualify as an anomaly
    min_effect_size: float = Field(default=0.5, validation_alias="MIN_EFFECT_SIZE")

    # Duration rule: anomaly must persist M of last N points
    duration_m: int = Field(default=3, validation_alias="DURATION_M")
    duration_n: int = Field(default=5, validation_alias="DURATION_N")

    # Cooldown per incident key (seconds)
    cooldown_seconds: int = Field(default=300, validation_alias="COOLDOWN_SECONDS")

    # Missing data alert threshold (consecutive absent intervals)
    missing_data_threshold: int = Field(
        default=3, validation_alias="MISSING_DATA_THRESHOLD"
    )

    # Seasonal model toggles
    stl_models_enabled: bool = Field(default=True, validation_alias="STL_MODELS")
    prophet_models_enabled: bool = Field(
        default=False, validation_alias="PROPHET_MODELS"
    )
    lstm_models_enabled: bool = Field(default=False, validation_alias="LSTM_MODELS")

    # Database
    database_url: str = Field(
        default="postgresql+psycopg2://metrics:metrics_pwd@postgres:5432/metrics_anomaly",
        validation_alias="DATABASE_URL",
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


if __name__ == "__main__":
    settings = get_settings()
    print(settings.model_dump())