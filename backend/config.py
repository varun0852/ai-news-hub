"""Environment-driven application configuration."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import os


load_dotenv()


class ConfigurationError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"{name} must be a boolean value")


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer") from exc


@dataclass(frozen=True)
class Settings:
    database_path: str = "./data/ai_news.db"
    api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    wordpress_url: str = ""
    wordpress_username: str = ""
    wordpress_application_password: str = ""
    wordpress_status: str = "draft"
    allow_public_publishing: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_to: str = ""
    smtp_use_tls: bool = True
    api_url: str = "http://localhost:8000"

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            database_path=os.getenv("DATABASE_PATH", "./data/ai_news.db"),
            api_key=os.getenv("API_KEY", ""),
            groq_api_key=os.getenv("GROQ_API_KEY", ""),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            wordpress_url=os.getenv("WORDPRESS_URL", "").rstrip("/"),
            wordpress_username=os.getenv("WORDPRESS_USERNAME", ""),
            wordpress_application_password=os.getenv(
                "WORDPRESS_APPLICATION_PASSWORD", ""
            ),
            wordpress_status=os.getenv("WORDPRESS_STATUS", "draft").lower(),
            allow_public_publishing=_env_bool("ALLOW_PUBLIC_PUBLISHING", False),
            smtp_host=os.getenv("SMTP_HOST", ""),
            smtp_port=_env_int("SMTP_PORT", 587),
            smtp_username=os.getenv("SMTP_USERNAME", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv("SMTP_FROM", ""),
            smtp_to=os.getenv("SMTP_TO", ""),
            smtp_use_tls=_env_bool("SMTP_USE_TLS", True),
            api_url=os.getenv("API_URL", "http://localhost:8000").rstrip("/"),
        )

    def require_api_key(self) -> None:
        if not self.api_key:
            raise ConfigurationError("API_KEY is required")

    def require_groq(self) -> None:
        if not self.groq_api_key:
            raise ConfigurationError("GROQ_API_KEY is required")

    def require_wordpress(self) -> None:
        missing = [
            name
            for name, value in (
                ("WORDPRESS_URL", self.wordpress_url),
                ("WORDPRESS_USERNAME", self.wordpress_username),
                (
                    "WORDPRESS_APPLICATION_PASSWORD",
                    self.wordpress_application_password,
                ),
            )
            if not value
        ]
        if missing:
            raise ConfigurationError(
                "Missing WordPress configuration: " + ", ".join(missing)
            )
        if self.wordpress_status not in {"draft", "publish"}:
            raise ConfigurationError(
                "WORDPRESS_STATUS must be either 'draft' or 'publish'"
            )
        if self.wordpress_status == "publish" and not self.allow_public_publishing:
            raise ConfigurationError(
                "Public publishing requires ALLOW_PUBLIC_PUBLISHING=true"
            )

    def require_email(self) -> None:
        missing = [
            name
            for name, value in (
                ("SMTP_HOST", self.smtp_host),
                ("SMTP_FROM", self.smtp_from),
                ("SMTP_TO", self.smtp_to),
            )
            if not value
        ]
        if missing:
            raise ConfigurationError(
                "Missing email configuration: " + ", ".join(missing)
            )

    def ensure_database_directory(self) -> None:
        path = Path(self.database_path)
        if path.parent != Path("."):
            path.parent.mkdir(parents=True, exist_ok=True)
