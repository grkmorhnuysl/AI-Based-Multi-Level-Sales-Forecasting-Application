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
    def from_environment(cls, *, for_migration: bool = False) -> "Settings":
        max_forecast_horizon = int(os.getenv("MAX_FORECAST_HORIZON", "120"))
        if max_forecast_horizon < 12:
            raise ValueError("MAX_FORECAST_HORIZON must be at least 12 months")
        admin_user = os.getenv("POSTGRES_USER", "sales_forecasting")
        admin_password = os.getenv("POSTGRES_PASSWORD", "")
        runtime = runtime_credentials()
        if runtime and (
            runtime[0] == admin_user or (admin_password and runtime[1] == admin_password)
        ):
            raise ValueError("Use different runtime and migration database credentials")
        user, password = runtime if runtime and not for_migration else (admin_user, admin_password)
        return cls(
            db_host=os.getenv("PGHOST", "localhost"),
            db_port=int(os.getenv("PGPORT", "5432")),
            db_name=os.getenv("POSTGRES_DB", "sales_forecasting"),
            db_user=user,
            db_password=password,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            max_forecast_horizon=max_forecast_horizon,
            iowa_enabled=os.getenv("ENABLE_IOWA", "").lower() in {"1", "true"},
        )


def runtime_credentials() -> tuple[str, str] | None:
    user = os.getenv("APP_DB_USER")
    password = os.getenv("APP_DB_PASSWORD")
    if user is None and password is None:
        return None
    if not user or not password:
        raise ValueError("Set both APP_DB_USER and APP_DB_PASSWORD")
    return user, password
