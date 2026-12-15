"""The web app's way into the MCP server: a real MCP client session, connected
in-process (no network hop), that lists and calls the same tools Claude
Desktop or VS Code would see."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from functools import lru_cache

from mcp import Client

from .mcp_server import build_server


@dataclass
class ToolCall:
    tool: str
    args: dict
    ok: bool = False
    data: dict | None = None
    error: str = ""
    ms: int = 0

    def as_dict(self) -> dict:
        return {"tool": self.tool, "args": self.args, "ok": self.ok, "error": self.error, "ms": self.ms}


@dataclass
class ToolInfo:
    name: str
    title: str
    description: str
    schema: dict
    read_only: bool = True
    params: list[str] = field(default_factory=list)


@lru_cache(maxsize=1)
def server():
    return build_server(log_level="ERROR")


def _run(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Already inside an event loop (rare): run in a fresh thread.
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _parse(result) -> tuple[bool, dict | None, str]:
    texts = [getattr(c, "text", "") for c in (result.content or [])]
    joined = "\n".join(t for t in texts if t)
    if result.is_error:
        message = joined.removeprefix("Error executing tool ")
        message = message.split(": ", 1)[1] if ": " in message and message.split(": ", 1)[0].isidentifier() \
            else message
        return False, None, message or "Tool failed."
    if result.structured_content:
        return True, dict(result.structured_content), ""
    try:
        data = json.loads(joined)
        return True, data if isinstance(data, dict) else {"result": data}, ""
    except ValueError:
        return True, {"text": joined}, ""


async def _call_many(calls: list[tuple[str, dict]]) -> list[ToolCall]:
    out: list[ToolCall] = []
    async with Client(server()) as client:
        for name, args in calls:
            start = time.perf_counter()
            call = ToolCall(tool=name, args=args)
            try:
                result = await client.call_tool(name, args)
                call.ok, call.data, call.error = _parse(result)
            except Exception as exc:  # noqa: BLE001 - transport or protocol problem
                call.error = str(exc) or type(exc).__name__
            call.ms = int((time.perf_counter() - start) * 1000)
            out.append(call)
    return out


def call_many(calls: list[tuple[str, dict]]) -> list[ToolCall]:
    """Call several tools in one MCP session, in order."""
    return _run(_call_many(calls)) if calls else []


def call(name: str, args: dict | None = None) -> ToolCall:
    return call_many([(name, args or {})])[0]


async def _list() -> list[ToolInfo]:
    async with Client(server()) as client:
        listed = await client.list_tools()
    tools = []
    for t in listed.tools:
        ann = t.annotations
        tools.append(ToolInfo(
            name=t.name,
            title=t.title or t.name.replace("_", " ").capitalize(),
            description=" ".join((t.description or "").split()),
            schema=t.input_schema or {},
            read_only=bool(ann and ann.read_only_hint),
            params=list((t.input_schema or {}).get("properties", {})),
        ))
    return tools


@lru_cache(maxsize=1)
def list_tools() -> tuple[ToolInfo, ...]:
    return tuple(_run(_list()))


async def _extras() -> dict:
    async with Client(server()) as client:
        templates = await client.list_resource_templates()
        static = await client.list_resources()
        prompts = await client.list_prompts()
    return {
        "resources": [{"uri": str(r.uri), "description": r.description or ""} for r in static.resources]
        + [{"uri": r.uri_template, "description": r.description or ""} for r in templates.resource_templates],
        "prompts": [{"name": p.name, "description": p.description or "",
                     "args": [a.name for a in (p.arguments or [])]} for p in prompts.prompts],
    }


@lru_cache(maxsize=1)
def extras() -> dict:
    return _run(_extras())


def tool_names() -> list[str]:
    return [t.name for t in list_tools()]


def clean_args(name: str, args: dict) -> dict:
    """Keep only arguments the tool declares (AI planners sometimes invent extras)."""
    info = next((t for t in list_tools() if t.name == name), None)
    if not info:
        return {}
    return {k: v for k, v in (args or {}).items() if k in info.params and v not in (None, "")}
