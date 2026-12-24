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


def demo_now() -> datetime:
    """Demo calendar date with the current Hong Kong clock time."""
    wall = now_hkt()
    day = demo_today_date()
    return datetime(day.year, day.month, day.day, wall.hour, wall.minute, wall.second, wall.microsecond, tzinfo=HKT)


def demo_now_iso() -> str:
    return demo_now().isoformat()


def parse_datetime(value: str) -> datetime:
    text = (value or "").strip()
    if not text:
        raise ValueError("datetime is required")
    if len(text) == 10:
        return datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=HKT)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=HKT)
    return dt.astimezone(HKT)


def add_days(date_str: str, days: int) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d").date()
    return (dt + timedelta(days=days)).isoformat()


def parse_date(date_str: str):
    return datetime.strptime(date_str[:10], "%Y-%m-%d").date()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
