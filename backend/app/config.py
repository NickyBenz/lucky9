from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]


class Config:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/lucky9")
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
    PHOTO_STORAGE = os.getenv("PHOTO_STORAGE", "local")
    PHOTO_UPLOAD_DIR = os.getenv("PHOTO_UPLOAD_DIR", str(ROOT / "uploads"))
    SAMPLE_PHOTO_DIR = os.getenv("SAMPLE_PHOTO_DIR", str(ROOT / "sample_photos"))
    MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001/mcp")
    DEMO_TODAY = os.getenv("DEMO_TODAY", "2026-12-22")
    COMPANY_SHARE = float(os.getenv("COMPANY_SHARE", "0.30"))
    TIMEZONE = "Asia/Hong_Kong"
    TESTING = False


class TestConfig(Config):
    TESTING = True
    MONGO_URI = os.getenv("TEST_MONGO_URI", "mongodb://localhost:27017/lucky9_test")
    PHOTO_UPLOAD_DIR = os.getenv("TEST_PHOTO_UPLOAD_DIR", str(ROOT / "uploads_test"))
