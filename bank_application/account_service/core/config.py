from pathlib import Path

from core.config import get_settings

SERVICE_DIR = Path(__file__).resolve().parents[1]

settings = get_settings(SERVICE_DIR / ".env")
