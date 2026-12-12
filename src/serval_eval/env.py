"""Load .env into the environment, without overriding real environment variables.

Keeps the API key out of git and out of shell history. Real env vars win, so CI can set them
directly.
"""

from __future__ import annotations

import os
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path | None = None) -> None:
    """Read .env and set any variable that is not already in the environment."""
    env_path = Path(path) if path is not None else _ROOT / ".env"
    if not env_path.exists():
        return
    try:
        from dotenv import dotenv_values
    except ImportError:  # pragma: no cover - python-dotenv is a dependency
        return
    for key, value in dotenv_values(env_path).items():
        if value is None:
            continue
        os.environ.setdefault(key, value)

