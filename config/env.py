"""Environment loading shared by settings and entry points.

The `.env` file (if present) is loaded *without* overriding variables that are
already set in the process environment, so real environment variables always win.
"""

from __future__ import annotations

from pathlib import Path

import environ

BASE_DIR: Path = Path(__file__).resolve().parent.parent

env = environ.Env()


def load_env_file() -> None:
    """Load `BASE_DIR/.env` into `os.environ` if the file exists."""
    env_file = BASE_DIR / ".env"
    if env_file.is_file():
        environ.Env.read_env(str(env_file), overwrite=False)
