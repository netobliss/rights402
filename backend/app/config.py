"""Backend configuration.

Values come from real environment variables first, then backend/.env
(gitignored, testnet secrets only). .env.example lists the names.
"""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"


def _env_file_values() -> dict[str, str]:
    values: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def get(name: str, default: str = "") -> str:
    if name in os.environ:
        return os.environ[name]
    return _env_file_values().get(name, default)


def mock_payment_enabled() -> bool:
    """Clearly-labelled mock mode for fast tests / demo rehearsal.

    Default is real Stellar testnet payment when keys are present.
    Set RIGHTS402_MOCK_PAYMENT=1 to skip the chain; receipts then carry
    a `mock_tx_...` hash so they can never be mistaken for real ones.
    """
    return get("RIGHTS402_MOCK_PAYMENT", "0").lower() in ("1", "true", "yes")


def db_path() -> Path:
    raw = get("RIGHTS402_DB_PATH", "")
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else BACKEND_DIR / path
    return BACKEND_DIR / "rights402.db"
