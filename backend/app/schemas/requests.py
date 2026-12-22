from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class StatusUpdateRequest(BaseModel):
    status: Literal["in_use", "idle", "detailing"]
    driver_id: str | None = None
    detailer_id: str | None = None
    override: bool = False
    reason: str | None = None


class SendToDetailerRequest(BaseModel):
    detailer_id: str
    reason: str = "Weekly clean"
    tasks: list[str] | None = None


class AssignDriverRequest(BaseModel):
    driver_id: str


class CompleteTaskRequest(BaseModel):
    completed: bool = True


class PhotoRequestCreate(BaseModel):
    prompt: str = Field(min_length=1)
    requested_by: Literal["admin", "simulated_random"] = "admin"


class CostLogRequest(BaseModel):
    car_id: str
    category: Literal["servicing", "cleaning", "repair", "idle_maintenance", "insurance", "other_operating"]
    amount_hkd: float = Field(gt=0)
    date: str | None = None
    note: str | None = None
    period: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = None
    filters: dict[str, Any] | None = None
    selected_car_id: str | None = None
    period: str | None = None
    page: str | None = None


class InventoryViewRequest(BaseModel):
    sort: str | None = None
    group_by: str | None = None
    filters: dict[str, Any] | None = None
    flag_overdue: bool | None = None


class AgentContextRequest(BaseModel):
    filters: dict[str, Any] | None = None
    selected_car_id: str | None = None
    period: str | None = None
    car_id: str | None = None
