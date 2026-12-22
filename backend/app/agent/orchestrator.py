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
    "assign_detailer_work_order",
    "complete_work_order_task",
    "complete_work_order",
    "log_car_cost",
    "update_inventory_view",
}

MAX_TOOL_ROUNDS = 8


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


def _load_session(session_id: str | None) -> dict[str, Any]:
    if session_id:
        existing = chat_sessions.get(session_id)
        if existing:
            return existing
    sid = session_id or str(uuid.uuid4())
    doc = {"session_id": sid, "messages": [], "created_at": now_iso(), "updated_at": now_iso()}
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


def _run_tool_loop(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    client = _client()
    events: list[dict[str, Any]] = []
    working = list(messages)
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
            working.append({"role": "assistant", "content": msg.content or ""})
            return working, events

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
            try:
                raw = call_tool(name, args)
            except MCPClientError as exc:
                raw = json.dumps({"ok": False, "error": str(exc)})
            payload = _parse_tool_payload(raw)
            working.append({"role": "tool", "tool_call_id": tc.id, "content": raw})
            if name in WRITE_TOOLS:
                ok = payload.get("success", payload.get("ok", True)) is not False and not payload.get("error")
                pill = payload.get("action_pill") or (
                    f"{name} failed: {payload.get('error')}" if not ok else f"{name} completed"
                )
                events.append({"type": "action_pill", "ok": bool(ok), "text": pill, "tool": name, "result": payload})
            photos = _photo_requests_from_payload(payload)
            if photos:
                events.append({"type": "photo_evidence", "photos": photos, "tool": name})
            if name == "update_inventory_view":
                ui = payload.get("ui_action") or {
                    "sort": args.get("sort"),
                    "group_by": args.get("group_by"),
                    "filters": args.get("filters") or {},
                    "flag_overdue": bool(args.get("flag_overdue")),
                }
                events.append({"type": "ui_action", "action": ui})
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
) -> Iterator[dict[str, Any]]:
    session = _load_session(session_id)
    yield {"type": "session", "session_id": session["session_id"]}

    _client()

    try:
        tools = openai_tools()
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

    working, events = _run_tool_loop(model_messages, tools)
    for event in events:
        yield event

    # If the last assistant message already has content and no pending tool calls, stream it as tokens.
    last = working[-1] if working else {}
    final_text = ""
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
            "at": now_iso(),
        }
    )
    _save_session(session)
    yield {"type": "done", "session_id": session["session_id"], "content": final_text}


def run_oneshot(prompt: str, **context: Any) -> str:
    chunks: list[str] = []
    for event in run_chat(prompt, session_id=str(uuid.uuid4()), **context):
        if event.get("type") == "token":
            chunks.append(event.get("text") or "")
        elif event.get("type") == "error":
            raise AgentUnavailable(event.get("message") or "AI agent unavailable")
    text = "".join(chunks).strip()
    if not text:
        raise AgentUnavailable("AI agent unavailable: the AI service returned an error (empty response). Please try again.")
    return text
