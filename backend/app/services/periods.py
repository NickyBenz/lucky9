from __future__ import annotations

import re
from typing import Any

from app.errors import APIError

MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
YEAR_RE = re.compile(r"^\d{4}$")
MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def month_label(period: str, today: str) -> str:
    year, month = period.split("-")
    label = f"{MONTH_NAMES[int(month) - 1]} {year}"
    if period == today[:7]:
        return f"{label} MTD"
    return label


def resolve_period(period: str | None, available_months: list[str], today: str) -> dict[str, Any]:
    raw = (period or "2026-11").strip().lower()
    current_month = today[:7]
    current_year = today[:4]
    months = sorted(set(available_months))

    if raw in {"mtd", "month-to-date", "month to date"}:
        chosen = [current_month] if current_month in months else []
        return {"id": "mtd", "kind": "mtd", "label": month_label(current_month, today), "months": chosen}

    if raw in {"ytd", "year-to-date", "year to date"}:
        chosen = [item for item in months if item.startswith(current_year) and item <= current_month]
        return {"id": "ytd", "kind": "ytd", "label": f"{current_year} YTD", "months": chosen}

    if YEAR_RE.match(raw):
        chosen = [item for item in months if item.startswith(raw)]
        if raw == current_year:
            chosen = [item for item in chosen if item <= current_month]
        label = raw
        return {"id": raw, "kind": "year", "label": label, "months": chosen}

    if MONTH_RE.match(raw):
        if raw not in months:
            raise APIError(f"Unknown period {period}. Use mtd, ytd, a month like 2026-11, or a year like 2026.")
        return {"id": raw, "kind": "month", "label": month_label(raw, today), "months": [raw]}

    raise APIError(f"Unknown period {period}. Use mtd, ytd, a month like 2026-11, or a year like 2026.")


def period_catalog(available_months: list[str], today: str) -> dict[str, Any]:
    months = sorted(set(available_months), reverse=True)
    years = sorted({item[:4] for item in months}, reverse=True)
    return {
        "demo_today": today,
        "mtd": {"id": "mtd", "label": month_label(today[:7], today)},
        "ytd": {"id": "ytd", "label": f"{today[:4]} YTD"},
        "months": [{"id": item, "label": month_label(item, today)} for item in months],
        "years": [{"id": year, "label": year} for year in years],
    }
