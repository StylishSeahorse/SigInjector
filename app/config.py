"""
Configuration via environment variables.

Every credential and tunable setting is read from the environment at startup.
Nothing sensitive lives in code or git — see .env.example for the full list.

Load a local .env file automatically if present (for development):
    pip install python-dotenv   # already optional; falls back gracefully
"""

import os
from dataclasses import dataclass, field


def _load_dotenv() -> None:
    """Minimal .env loader — no dependency required."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip()
            # Strip surrounding quotes if present
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            os.environ.setdefault(key, value)


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Immutable settings object, populated from environment variables."""

    # --- SMTP2GO ---
    smtp2go_api_key: str = field(
        default_factory=lambda: os.environ.get("SMTP2GO_API_KEY", "")
    )
    smtp2go_api_url: str = field(
        default_factory=lambda: os.environ.get(
            "SMTP2GO_API_URL", "https://api.smtp2go.com/v3/email/send"
        )
    )
    smtp2go_smtp_user: str = field(
        default_factory=lambda: os.environ.get("SMTP2GO_SMTP_USER", "")
    )
    smtp2go_smtp_pass: str = field(
        default_factory=lambda: os.environ.get("SMTP2GO_SMTP_PASS", "")
    )

    # --- App ---
    database_url: str = field(
        default_factory=lambda: os.environ.get(
            "DATABASE_URL", "sqlite:///./sigforge.db"
        )
    )
    secret_key: str = field(
        default_factory=lambda: os.environ.get("SECRET_KEY", "")
    )
    default_from_email: str = field(
        default_factory=lambda: os.environ.get("SIGFORGE_DEFAULT_FROM", "")
    )

    # --- Optional directory sync (placeholders for now) ---
    google_workspace_credentials: str = field(
        default_factory=lambda: os.environ.get("GOOGLE_WORKSPACE_CREDENTIALS", "")
    )
    azure_client_id: str = field(
        default_factory=lambda: os.environ.get("AZURE_CLIENT_ID", "")
    )
    azure_client_secret: str = field(
        default_factory=lambda: os.environ.get("AZURE_CLIENT_SECRET", "")
    )
    azure_tenant_id: str = field(
        default_factory=lambda: os.environ.get("AZURE_TENANT_ID", "")
    )

    @property
    def smtp2go_configured(self) -> bool:
        return bool(self.smtp2go_api_key)


# Singleton — import this everywhere instead of reading os.environ directly
settings = Settings()