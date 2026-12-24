from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class StatusUpdateRequest(BaseModel):
    status: Literal["in_use", "idle", "detailing", "pending"]
    driver_id: str | None = None
    detailer_id: str | None = None
    override: bool = False
    reason: str | None = None


class SendToDetailerRequest(BaseModel):
    detailer_id: str
    reason: str = "Servicing"
    tasks: list[str] | None = None


class AssignDriverRequest(BaseModel):
    driver_id: str


class DetailerCreateRequest(BaseModel):
    display_name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    default_tasks: list[str] | None = None


class CompleteTaskRequest(BaseModel):
    completed: bool = True


class PhotoRequestCreate(BaseModel):
    prompt: str | None = None
    requested_by: Literal["admin", "simulated_random"] = "admin"
    task_id: str | None = None


class AddTaskRequest(BaseModel):
    title: str = Field(min_length=1)


class ReviewRequest(BaseModel):
    note: str | None = None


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


class RentalCreateRequest(BaseModel):
    owner_name: str = Field(min_length=1)
    plate: str = Field(min_length=1)
    driver_name: str = Field(min_length=1)
    starts_at: str = Field(min_length=1)
    ends_at: str = Field(min_length=1)
    rent_hkd: float = Field(gt=0)
    make: str | None = None
    model: str | None = None
    year: int | None = None
    colour: str | None = None
    owner_phone: str | None = None
    driver_phone: str | None = None


class RentalEntryRequest(BaseModel):
    kind: Literal["revenue", "fuel", "tolls", "cost"]
    amount_hkd: float = Field(gt=0)
    date: str | None = None
    note: str | None = None


class RentalUpdateRequest(BaseModel):
    ends_at: str | None = None
    end: bool = False
    ended_at: str | None = None
