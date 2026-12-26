from pathlib import Path

from core.config import get_settings

SERVICE_DIR = Path(__file__).resolve().parent

settings = get_settings(SERVICE_DIR / ".env")
