"""MCP server exposing the Action Registry as MCP tools.

Run with `python -m app.mcp_server`. Compatible with any MCP-aware client
(Claude Desktop, Cursor, etc.).
"""
from __future__ import annotations

import asyncio
import json
import logging

from app.actions import registry
from app.actions.crm_actions import get_handler
from app.agent.verifier import verify
from app.data_sources import get_data_source
from app.guardrails.permissions import check_permission

logger = logging.getLogger(__name__)


def _build_tools() -> list[dict]:
    tools = []
    for action in registry.list_actions():
        tools.append({
            "name": action["name"],
            "description": action["description"],
            "input_schema": action["input_schema"],
        })
    return tools


async def _run() -> None:
    try:
        from mcp.server import Server
        from mcp.server.stdio import stdio_server
        from mcp.types import TextContent, Tool
    except ImportError as e:
        raise RuntimeError(
            "The mcp package is required to run the MCP server. "
            "Install it with `pip install mcp`."
        ) from e

    server = Server("crm-agent")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name=t["name"],
                description=t["description"],
                inputSchema=t["input_schema"],
            )
            for t in _build_tools()
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        action = registry.get_action(name)
        if action is None:
            return [TextContent(type="text", text=json.dumps({"error": f"Unknown action '{name}'"}))]

        permission = check_permission(action.get("type", "read"), arguments or {})
        if not permission.allowed:
            return [TextContent(
                type="text",
                text=json.dumps({"status": "blocked", "reason": permission.reason}),
            )]

        ds = get_data_source()
        handler = get_handler(name)
        if handler is None:
            return [TextContent(type="text", text=json.dumps({"error": f"No handler for '{name}'"}))]

        try:
            output = handler(arguments or {}, ds)
        except Exception as e:
            return [TextContent(type="text", text=json.dumps({"error": repr(e)}))]

        verification = verify(name, output, ds)
        payload = {
            "action": name,
            "output": output,
            "verified": verification.passed,
            "verification_reasons": verification.reasons,
        }
        return [TextContent(type="text", text=json.dumps(payload, default=str))]

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main() -> None:
    asyncio.run(_run())
