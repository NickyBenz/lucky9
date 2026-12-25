from __future__ import annotations

import random
import uuid
from typing import Any

from flask import current_app
from werkzeug.datastructures import FileStorage

from app.errors import APIError, NotFoundError
from app.repositories import cars, photo_requests, work_orders
from app.services.catalog import work_order_progress
from app.services.clock import now_iso
from app.services.event_bus import event_bus
from app.services.rental_service import refuse_if_rented

PROMPTS = [
    "Interior after vacuum",
    "Exterior — front and rear",
    "Dashboard and odometer",
    "Boot/trunk",
    "Damage close-up",
]

SAMPLE_FOR_PROMPT = {
    "Interior after vacuum": "interior-clean-sample.jpg",
    "Exterior — front and rear": "exterior-sample.jpg",
    "Dashboard and odometer": "dashboard-sample.jpg",
    "Boot/trunk": "exterior-sample.jpg",
    "Damage close-up": "exterior-sample.jpg",
}


def list_photo_requests(car_id: str | None = None, status: str | None = None, work_order_id: str | None = None) -> list[dict[str, Any]]:
    query: dict[str, Any] = {}
    if car_id:
        query["car_id"] = car_id
    if status:
        query["status"] = status
    if work_order_id:
        query["work_order_id"] = work_order_id
    return photo_requests.list_all(query)


def create_photo_request(work_order_id: str, prompt: str | None = None, requested_by: str = "admin", task_id: str | None = None) -> dict[str, Any]:
    wo = work_orders.get(work_order_id)
    if not wo:
        raise NotFoundError(f"Work order {work_order_id} was not found")
    if wo.get("status") != "open":
        raise APIError("Photo evidence can only be requested on an open work order")
    car = cars.get(wo["car_id"])
    if not car or car.get("status") != "pending":
        raise APIError("Photo evidence can only be requested while the car is pending")
    if not task_id:
        raise APIError("Choose the task this photo is for")
    task = next((item for item in wo.get("tasks") or [] if item.get("task_id") == task_id), None)
    if not task:
        raise NotFoundError(f"Task {task_id} was not found on {work_order_id}")
    existing = [
        photo
        for photo in photo_requests.list_all({"work_order_id": work_order_id})
        if photo.get("task_id") == task_id and photo.get("status") == "pending"
    ]
    if existing:
        raise APIError(f"A photo is already waiting for {task.get('title')}")
    prompt = (prompt or task.get("title") or "Photo evidence").strip()
    req = {
        "request_id": photo_requests.next_id(),
        "work_order_id": work_order_id,
        "task_id": task_id,
        "car_id": wo["car_id"],
        "requested_by": requested_by,
        "prompt": prompt,
        "status": "pending",
        "image_ref": None,
        "sample_image": SAMPLE_FOR_PROMPT.get(prompt, "demo-upload-sample.jpg"),
        "requested_at": now_iso(),
        "uploaded_at": None,
    }
    photo_requests.insert(req)
    event_bus.publish("photo_request.created", {"photo_request": req, "work_order": work_order_progress(wo)})
    event_bus.publish("work_order.updated", {"work_order": work_order_progress(wo)})
    return req


def create_photo_request_for_car(car_id: str, prompt: str, requested_by: str = "admin", task_id: str | None = None) -> dict[str, Any]:
    refuse_if_rented(car_id)
    car = cars.get(car_id)
    if not car:
        raise NotFoundError(f"Car {car_id} was not found")
    wo_id = car.get("active_work_order_id")
    if not wo_id:
        raise APIError(f"{car_id} does not have an open work order")
    return create_photo_request(wo_id, prompt, requested_by, task_id=task_id)


def simulate_random_request() -> dict[str, Any]:
    pending_tasks = []
    for wo in work_orders.list_all({"status": "open"}):
        car = cars.get(wo["car_id"])
        if not car or car.get("status") != "pending":
            continue
        waiting = {
            photo.get("task_id")
            for photo in photo_requests.list_all({"work_order_id": wo["work_order_id"]})
            if photo.get("status") == "pending"
        }
        for task in wo.get("tasks") or []:
            if task.get("task_id") not in waiting:
                pending_tasks.append((wo, task))
    if not pending_tasks:
        raise APIError("There are no pending cars to request photo evidence for")
    wo, task = random.choice(pending_tasks)
    return create_photo_request(wo["work_order_id"], task.get("title"), requested_by="simulated_random", task_id=task["task_id"])


def reopen_photos_after_reject(work_order_id: str) -> None:
    for photo in photo_requests.list_all({"work_order_id": work_order_id}):
        if photo.get("status") != "uploaded":
            continue
        photo["previous_image_ref"] = photo.get("image_ref")
        photo["previous_uploaded_at"] = photo.get("uploaded_at")
        photo["status"] = "pending"
        photo["image_ref"] = None
        photo["uploaded_at"] = None
        photo_requests.save(photo)


def upload_photo(request_id: str, file: FileStorage | None = None, use_sample: bool = False) -> dict[str, Any]:
    req = photo_requests.get(request_id)
    if not req:
        raise NotFoundError(f"Photo request {request_id} was not found")
    storage = current_app.extensions["photo_storage"]
    if use_sample:
        sample = req.get("sample_image") or "demo-upload-sample.jpg"
        filename = f"{request_id}-{sample}"
        storage.copy_sample(sample, filename)
    else:
        if file is None or not file.filename:
            raise APIError("A photo file is required unless sample=true")
        ext = ".jpg"
        if "." in file.filename:
            ext = "." + file.filename.rsplit(".", 1)[-1].lower()
        filename = f"{request_id}-{uuid.uuid4().hex[:8]}{ext}"
        storage.save_bytes(filename, file.read())
    req["status"] = "uploaded"
    req["image_ref"] = filename
    req["uploaded_at"] = now_iso()
    photo_requests.save(req)
    wo = work_orders.get(req["work_order_id"])
    event_bus.publish("photo_request.uploaded", {"photo_request": req})
    if wo:
        event_bus.publish("work_order.updated", {"work_order": work_order_progress(wo)})
    return req
