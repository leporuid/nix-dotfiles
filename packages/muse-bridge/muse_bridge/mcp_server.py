"""Thin FastMCP front door for muse-bridge."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from .cli import _execute
from .models import ExecutionContext

mcp = FastMCP("muse-bridge")


def _mcp_context(execution_context: dict[str, Any] | None = None) -> dict[str, Any]:
    if execution_context is not None:
        return ExecutionContext.model_validate(execution_context).model_dump()
    return ExecutionContext(agent_role="mcp", runtime_id="fastmcp").model_dump()


@mcp.tool()
def muse_doctor(execution_context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check muse-bridge daemon and Muse adapter status."""
    return _execute({"op": "doctor", "execution_context": _mcp_context(execution_context)})


@mcp.tool()
def muse_send(
    target: str = "muse",
    payload: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
    execution_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Send a task payload to Muse via muse-bridge."""
    return _execute(
        {
            "op": "send",
            "target": target,
            "payload": payload or {},
            "idempotency_key": idempotency_key,
            "execution_context": _mcp_context(execution_context),
        }
    )


@mcp.tool()
def muse_status(
    run_id: str,
    execution_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Get the status of a muse-bridge run."""
    return _execute(
        {
            "op": "status",
            "run_id": run_id,
            "execution_context": _mcp_context(execution_context),
        }
    )


@mcp.tool()
def muse_result(
    run_id: str,
    execution_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Get the result of a muse-bridge run."""
    return _execute(
        {
            "op": "result",
            "run_id": run_id,
            "execution_context": _mcp_context(execution_context),
        }
    )


@mcp.tool()
def muse_handoff(
    run_id: str,
    target: str = "muse",
    payload: dict[str, Any] | None = None,
    execution_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a handoff for an existing muse-bridge run."""
    return _execute(
        {
            "op": "handoff",
            "run_id": run_id,
            "target": target,
            "payload": payload or {},
            "execution_context": _mcp_context(execution_context),
        }
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
