from __future__ import annotations

import asyncio
import json
from typing import Any

from flask import current_app


class MCPClientError(RuntimeError):
    pass


def _server_url() -> str:
    return current_app.config["MCP_SERVER_URL"]


async def _with_session(fn):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    url = _server_url()
    try:
        async with streamablehttp_client(url) as streams:
            read, write = streams[0], streams[1]
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await fn(session)
    except Exception as exc:  # noqa: BLE001
        raise MCPClientError(f"MCP server unavailable: {exc}") from exc


def list_tools() -> list[dict[str, Any]]:
    async def _run(session):
        result = await session.list_tools()
        tools = []
        for tool in result.tools:
            schema = tool.inputSchema if hasattr(tool, "inputSchema") else getattr(tool, "input_schema", {})
            tools.append(
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": schema or {"type": "object", "properties": {}},
                }
            )
        return tools

    return asyncio.run(_with_session(_run))


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> str:
    async def _run(session):
        result = await session.call_tool(name, arguments or {})
        chunks = []
        for item in result.content or []:
            text = getattr(item, "text", None)
            if text:
                chunks.append(text)
            else:
                chunks.append(str(item))
        if getattr(result, "isError", False) or getattr(result, "is_error", False):
            return json.dumps({"ok": False, "error": "\n".join(chunks) or "MCP tool error"})
        return "\n".join(chunks) if chunks else json.dumps({"ok": True})

    return asyncio.run(_with_session(_run))


def openai_tools() -> list[dict[str, Any]]:
    tools = []
    for tool in list_tools():
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["parameters"],
                },
            }
        )
    return tools
