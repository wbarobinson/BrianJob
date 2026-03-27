import os
from pathlib import Path

import yaml
from dotenv import load_dotenv


load_dotenv()

_BASE_DIR = Path(__file__).parent


def load_profile(path: Path | None = None) -> dict:
    if path is None:
        path = _BASE_DIR / "profile.yaml"
    with open(path) as f:
        return yaml.safe_load(f)


def get_anthropic_api_key() -> str:
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key."
        )
    return key


def get_output_dir() -> Path:
    d = _BASE_DIR / "output"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_data_dir() -> Path:
    d = _BASE_DIR / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d
