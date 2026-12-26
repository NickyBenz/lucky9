from __future__ import annotations

import json
import uuid
from typing import Any, Iterator

from flask import current_app
from openai import OpenAI

from app.agent.mcp_client import MCPClientError, call_tool, openai_tools
from app.agent.system_prompt import SYSTEM_PROMPT, build_context_block
from app.repositories import chat_sessions
from app.services.clock import demo_today, now_iso

WRITE_TOOLS = {
    "update_car_status",
    "request_photo_evidence",
    "simulate_random_photo_check",
    "assign_detailer_work_order",
    "complete_work_order_task",
    "complete_work_order",
    "sign_off_car",
    "reject_car",
    "add_work_order_task",
    "remove_work_order_task",
    "add_detailer",
    "remove_detailer",
    "log_car_cost",
    "update_inventory_view",
    "create_rental",
    "log_rental_entry",
    "update_rental",
}

MAX_TOOL_ROUNDS = 8

ASK_USER_TOOL = {
    "type": "function",
    "function": {
        "name": "ask_user",
        "description": (
            "Ask the user a multiple-choice question when a task cannot continue without their choice. "
            "Use this instead of listing options in the chat and asking them to type an answer. "
            "Include every valid option from live data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "Short question for the user."},
                "options": {
                    "type": "array",
                    "description": "Choices the user can pick. Each item needs a label, and may include a short description.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "label": {"type": "string"},
                            "description": {"type": "string"},
                        },
                        "required": ["label"],
                    },
                },
                "allow_custom": {
                    "type": "boolean",
                    "description": "Whether the user may type a different answer. Defaults to true.",
                },
            },
            "required": ["question", "options"],
        },
    },
}


class AgentNotConfigured(RuntimeError):
    pass


class AgentUnavailable(RuntimeError):
    pass


def _client() -> OpenAI:
    key = current_app.config.get("DEEPSEEK_API_KEY") or ""
    if not key:
        raise AgentNotConfigured("AI agent not configured: set DEEPSEEK_API_KEY in the server .env file and restart.")
    return OpenAI(api_key=key, base_url=current_app.config.get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com")


def _model() -> str:
    return current_app.config.get("DEEPSEEK_MODEL") or "deepseek-flash"


def _completion_kwargs(**extra: Any) -> dict[str, Any]:
    # Flash defaults to thinking mode; disable it for demo latency and tool-call compatibility.
    kwargs: dict[str, Any] = {
        "model": _model(),
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    kwargs.update(extra)
    return kwargs


def _parse_tool_payload(raw: str) -> dict[str, Any]:
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {"result": data}
    except json.JSONDecodeError:
        return {"raw": raw}


def _photo_requests_from_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []

    def add(item: Any) -> None:
        if isinstance(item, dict) and item.get("request_id"):
            found.append(item)

    add(payload.get("photo_request"))
    for item in payload.get("photo_requests") or []:
        add(item)
    work_order = payload.get("work_order")
    if isinstance(work_order, dict):
        for item in work_order.get("photo_requests") or []:
            add(item)
    for work_order in payload.get("work_orders") or []:
        if isinstance(work_order, dict):
            for item in work_order.get("photo_requests") or []:
                add(item)

    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in found:
        request_id = str(item.get("request_id"))
        if request_id in seen:
            continue
        seen.add(request_id)
        unique.append(item)
    return unique


def _load_session(session_id: str | None, kind: str = "chat") -> dict[str, Any]:
    if session_id:
        existing = chat_sessions.get(session_id)
        if existing:
            existing.setdefault("kind", kind)
            return existing
    sid = session_id or str(uuid.uuid4())
    doc = {"session_id": sid, "kind": kind, "messages": [], "created_at": now_iso(), "updated_at": now_iso()}
    chat_sessions.save(doc)
    return doc


def _save_session(doc: dict[str, Any]) -> None:
    doc["updated_at"] = now_iso()
    chat_sessions.save(doc)


def _history_for_model(session: dict[str, Any]) -> list[dict[str, Any]]:
    messages = []
    for item in session.get("messages") or []:
        role = item.get("role")
        if role in {"user", "assistant"} and item.get("content"):
            messages.append({"role": role, "content": item["content"]})
    return messages


STEP_LABELS = {
    "list_cars": "Checking the fleet",
    "get_car": "Checking the car",
    "get_inventory_stats": "Checking fleet counts",
    "list_detailers": "Checking detailers",
    "list_drivers": "Checking drivers",
    "list_work_orders": "Checking work orders",
    "list_photo_requests": "Checking photo evidence",
    "get_fleet_telemetry": "Checking live locations",
    "get_margins_summary": "Checking margins",
    "get_car_financials": "Checking car margin",
    "list_rentals": "Checking rented cars",
    "get_rental": "Checking the rental",
    "update_car_status": "Updating car status",
    "request_photo_evidence": "Requesting photo evidence",
    "simulate_random_photo_check": "Running a random photo check",
    "assign_detailer_work_order": "Sending the car to servicing",
    "complete_work_order_task": "Marking the task done",
    "complete_work_order": "Checking servicing sign-off",
    "sign_off_car": "Signing off the car",
    "reject_car": "Sending the car back",
    "add_work_order_task": "Adding a servicing task",
    "remove_work_order_task": "Removing a servicing task",
    "add_detailer": "Adding servicing staff",
    "remove_detailer": "Removing servicing staff",
    "log_car_cost": "Logging the cost",
    "update_inventory_view": "Updating the inventory view",
    "create_rental": "Starting the rental",
    "log_rental_entry": "Logging the rental entry",
    "update_rental": "Updating the rental",
    "ask_user": "Waiting for your choice",
}


def _normalize_question(args: dict[str, Any]) -> dict[str, Any]:
    options = []
    for index, item in enumerate(args.get("options") or [], start=1):
        if isinstance(item, str) and item.strip():
            options.append({"id": str(index), "label": item.strip(), "description": ""})
        elif isinstance(item, dict) and str(item.get("label") or "").strip():
            options.append(
                {
                    "id": str(item.get("id") or index),
                    "label": str(item.get("label")).strip(),
                    "description": str(item.get("description") or "").strip(),
                }
            )
    return {
        "question": str(args.get("question") or "Which option should I use?").strip(),
        "options": options[:24],
        "allow_custom": args.get("allow_custom", True) is not False,
    }


def _step_label(name: str, args: dict[str, Any]) -> str:
    base = STEP_LABELS.get(name, name.replace("_", " "))
    target = args.get("car_id") or args.get("rental_id") or args.get("work_order_id")
    return f"{base}: {target}" if target else base


def _windows_from_payload(name: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    windows: list[dict[str, Any]] = []

    def add(kind: str, record_id: str | None, title: str, href: str, record: dict[str, Any]) -> None:
        if not record_id:
            return
        windows.append({"kind": kind, "id": record_id, "title": title, "href": href, "record": record})

    car = payload.get("car")
    if isinstance(car, dict) and car.get("car_id"):
        add("car", car["car_id"], f"{car['car_id']} · {car.get('plate') or ''}".strip(" ·"), f"/?car={car['car_id']}", car)
    for item in payload.get("cars") or []:
        if isinstance(item, dict) and item.get("car_id") and not item.get("rented"):
            add("car", item["car_id"], f"{item['car_id']} · {item.get('plate') or ''}".strip(" ·"), f"/?car={item['car_id']}", item)
    work_order = payload.get("work_order")
    if isinstance(work_order, dict) and work_order.get("work_order_id"):
        add(
            "work_order",
            work_order["work_order_id"],
            f"{work_order['work_order_id']} · {work_order.get('car_id') or ''}".strip(" ·"),
            "/detailers",
            work_order,
        )
    rental = payload.get("rental")
    if isinstance(rental, dict) and rental.get("rental_id"):
        add("rental", rental["rental_id"], f"{rental['rental_id']} · {rental.get('plate') or ''}".strip(" ·"), f"/?rental={rental['rental_id']}", rental)
    for item in payload.get("rentals") or []:
        if isinstance(item, dict) and item.get("rental_id"):
            add("rental", item["rental_id"], f"{item['rental_id']} · {item.get('plate') or ''}".strip(" ·"), f"/?rental={item['rental_id']}", item)
    photos = _photo_requests_from_payload(payload)
    for photo in photos[:4]:
        add("photo", photo.get("request_id"), photo.get("prompt") or photo.get("request_id"), "/detailers", photo)
    if name in {"get_margins_summary", "get_car_financials"}:
        record_id = payload.get("car_id") or payload.get("period") or "margin"
        label = payload.get("period_label") or "Margin"
        add("margin", str(record_id), str(label), "/margin", payload)
    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    for window in windows:
        key = f"{window['kind']}:{window['id']}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(window)
    return unique


def _run_tool_loop(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    client = _client()
    working = list(messages)
    grounding_retry = False
    for _ in range(MAX_TOOL_ROUNDS):
        try:
            response = client.chat.completions.create(
                **_completion_kwargs(
                    messages=working,
                    tools=tools,
                    tool_choice="auto",
                    temperature=0.2,
                )
            )
        except AgentNotConfigured:
            raise
        except Exception as exc:  # noqa: BLE001
            raise AgentUnavailable(f"AI agent unavailable: the AI service returned an error ({exc}). Please try again.") from exc

        choice = response.choices[0]
        msg = choice.message
        tool_calls = msg.tool_calls or []
        if not tool_calls:
            used_tools = any(item.get("role") == "tool" for item in working)
            if not used_tools and not grounding_retry:
                grounding_retry = True
                working.append(
                    {
                        "role": "system",
                        "content": "This is a new turn. Call the live data tools before answering. Do not rely on earlier turns or memory.",
                    }
                )
                continue
            working.append({"role": "assistant", "content": msg.content or ""})
            yield {"type": "_loop_done", "working": working}
            return

        assistant_payload: dict[str, Any] = {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"},
                }
                for tc in tool_calls
            ],
        }
        working.append(assistant_payload)

        for tc in tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            if name == "ask_user":
                question = _normalize_question(args)
                working.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps({"ok": True, "waiting_for_user": True, "question": question}),
                    }
                )
                yield {"type": "question", "question": question}
                yield {"type": "_loop_done", "working": working, "question": question}
                return
            step_id = tc.id
            yield {"type": "step", "id": step_id, "status": "working", "text": _step_label(name, args), "tool": name}
            try:
                raw = call_tool(name, args)
            except MCPClientError as exc:
                raw = json.dumps({"ok": False, "error": str(exc)})
            payload = _parse_tool_payload(raw)
            working.append({"role": "tool", "tool_call_id": tc.id, "content": raw})
            ok = payload.get("success", payload.get("ok", True)) is not False and not payload.get("error")
            yield {
                "type": "step",
                "id": step_id,
                "status": "done" if ok else "failed",
                "text": _step_label(name, args),
                "tool": name,
            }
            if name in WRITE_TOOLS:
                pill = payload.get("action_pill") or (
                    f"{name} failed: {payload.get('error')}" if not ok else f"{name} completed"
                )
                yield {"type": "action_pill", "ok": bool(ok), "text": pill, "tool": name, "result": payload}
            photos = _photo_requests_from_payload(payload)
            if photos:
                yield {"type": "photo_evidence", "photos": photos, "tool": name}
            for window in _windows_from_payload(name, payload):
                yield {"type": "window", "window": window, "tool": name}
            if name == "update_inventory_view":
                ui = payload.get("ui_action") or {
                    "sort": args.get("sort"),
                    "group_by": args.get("group_by"),
                    "filters": args.get("filters") or {},
                    "flag_overdue": bool(args.get("flag_overdue")),
                }
                yield {"type": "ui_action", "action": ui}
    raise AgentUnavailable("AI agent unavailable: the AI service returned an error (too many tool calls). Please try again.")


def _stream_final(messages: list[dict[str, Any]]) -> Iterator[str]:
    client = _client()
    try:
        stream = client.chat.completions.create(
            **_completion_kwargs(
                messages=messages,
                temperature=0.2,
                stream=True,
            )
        )
    except Exception as exc:  # noqa: BLE001
        raise AgentUnavailable(f"AI agent unavailable: the AI service returned an error ({exc}). Please try again.") from exc
    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            yield delta


def run_chat(
    message: str,
    session_id: str | None = None,
    filters: dict | None = None,
    selected_car_id: str | None = None,
    period: str | None = None,
    page: str | None = None,
    kind: str = "chat",
) -> Iterator[dict[str, Any]]:
    session = _load_session(session_id, kind=kind)
    yield {"type": "session", "session_id": session["session_id"]}

    _client()

    try:
        tools = [*openai_tools(), ASK_USER_TOOL]
    except MCPClientError as exc:
        raise AgentUnavailable(f"AI agent unavailable: the AI service returned an error ({exc}). Please try again.") from exc

    context = build_context_block(
        filters=filters,
        selected_car_id=selected_car_id,
        period=period,
        demo_today=demo_today(),
        page=page,
    )
    model_messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": context},
        *_history_for_model(session),
        {"role": "user", "content": message},
    ]

    session["messages"].append({"role": "user", "content": message, "at": now_iso()})
    _save_session(session)

    working: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    question: dict[str, Any] | None = None
    for event in _run_tool_loop(model_messages, tools):
        if event.get("type") == "_loop_done":
            working = event.get("working") or []
            question = event.get("question") or question
            continue
        events.append(event)
        yield event

    final_text = ""
    if question:
        final_text = question["question"]
        yield {"type": "token", "text": final_text}
    else:
        # If the last assistant message already has content and no pending tool calls, stream it as tokens.
        last = working[-1] if working else {}
        if last.get("role") == "assistant" and last.get("content") and not last.get("tool_calls"):
            final_text = last["content"]
            # Re-stream by yielding the already generated text in small chunks for a live feel,
            # then we still prefer a true streamed completion when the tool loop ended without content.
            if final_text:
                yield {"type": "token", "text": final_text}
        else:
            # Ask the model for the final answer with streaming, without tools.
            collected = []
            for token in _stream_final(working):
                collected.append(token)
                yield {"type": "token", "text": token}
            final_text = "".join(collected)

    session["messages"].append(
        {
            "role": "assistant",
            "content": final_text,
            "action_pills": [e for e in events if e.get("type") == "action_pill"],
            "photos": [photo for e in events if e.get("type") == "photo_evidence" for photo in (e.get("photos") or [])],
            "steps": [e for e in events if e.get("type") == "step" and e.get("status") != "working"],
            "windows": [e.get("window") for e in events if e.get("type") == "window"],
            "question": question,
            "at": now_iso(),
        }
    )
    _save_session(session)
    yield {"type": "done", "session_id": session["session_id"], "content": final_text}


def run_oneshot(prompt: str, **context: Any) -> str:
    chunks: list[str] = []
    for event in run_chat(prompt, session_id=str(uuid.uuid4()), kind="oneshot", **context):
        if event.get("type") == "token":
            chunks.append(event.get("text") or "")
        elif event.get("type") == "error":
            raise AgentUnavailable(event.get("message") or "AI agent unavailable")
    text = "".join(chunks).strip()
    if not text:
        raise AgentUnavailable("AI agent unavailable: the AI service returned an error (empty response). Please try again.")
    return text
