"""Configuración centralizada del backend de NeuroFly XR."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NeuroFly XR Backend"
    app_version: str = "0.1.0"

    # Base de datos MariaDB
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "neurofly_xr"
    db_user: str = "neurofly"
    db_password: str = "neurofly_secret"

    # Motor de simulación
    sim_tick_hz: int = 20
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
