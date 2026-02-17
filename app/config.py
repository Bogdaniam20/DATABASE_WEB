from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "postgres"
    db_user: str = "postgres"
    db_password: str = "postgres"
    db_schema: str = "carshop"
    pg_dump_path: str = "pg_dump"
    auth_superuser_login: str = "admin"
    auth_superuser_password: str = "admin123"
    auth_session_ttl_minutes: int = 480

    project_root: Path = Path(__file__).resolve().parents[1]
    backup_dir: Path = project_root / "backups"
    export_dir: Path = project_root / "exports"
    auth_users_file: Path = project_root / "users.json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
