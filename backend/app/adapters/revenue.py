"""Revenue ingestion adapter.

Demo uses seeded financial_periods. Production can swap this module for Uber Fleet exports.
"""

from __future__ import annotations

from app.repositories import financial_periods


def load_period(period: str) -> list[dict]:
    return financial_periods.list_period(period)
