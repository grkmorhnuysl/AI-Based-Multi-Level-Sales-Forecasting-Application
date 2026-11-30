import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str = field(repr=False)
    log_level: str
    max_forecast_horizon: int
    iowa_enabled: bool = False

    @classmethod
    def from_environment(cls) -> "Settings":
        max_forecast_horizon = int(os.getenv("MAX_FORECAST_HORIZON", "120"))
        if max_forecast_horizon < 12:
            raise ValueError("MAX_FORECAST_HORIZON must be at least 12 months")
        return cls(
            db_host=os.getenv("PGHOST", "localhost"),
            db_port=int(os.getenv("PGPORT", "5432")),
            db_name=os.getenv("POSTGRES_DB", "sales_forecasting"),
            db_user=os.getenv("POSTGRES_USER", "sales_forecasting"),
            db_password=os.getenv("POSTGRES_PASSWORD", ""),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            max_forecast_horizon=max_forecast_horizon,
            iowa_enabled=os.getenv("ENABLE_IOWA", "").lower() in {"1", "true"},
        )
