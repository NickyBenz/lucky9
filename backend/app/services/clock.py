from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import current_app

HKT = ZoneInfo("Asia/Hong_Kong")


def demo_today() -> str:
    return current_app.config.get("DEMO_TODAY", "2026-12-22")


def demo_today_date():
    return datetime.strptime(demo_today(), "%Y-%m-%d").date()


def now_hkt() -> datetime:
    return datetime.now(HKT)


def now_iso() -> str:
    return now_hkt().isoformat()


def add_days(date_str: str, days: int) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d").date()
    return (dt + timedelta(days=days)).isoformat()


def parse_date(date_str: str):
    return datetime.strptime(date_str[:10], "%Y-%m-%d").date()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
