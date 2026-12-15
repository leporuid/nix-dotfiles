"""Execution identity and capability authorization models for muse-bridge."""

from __future__ import annotations

import socket
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExecutionContext(BaseModel):
    """Execution identity and capability profile for a muse-bridge invocation."""

    model_config = ConfigDict(extra="forbid")

    agent_role: str = "cli"
    runtime_id: str = "local"
    host: str = Field(default_factory=socket.gethostname)
    parent_run_id: str | None = None
    invocation_mode: Literal["persistent", "one-shot"] = "one-shot"
    capability_profile: list[str] = Field(default_factory=list)
    workspace_scope: str | None = None
    task_id: str | None = None


def authorize_capability(context: ExecutionContext, required: str) -> None:
    """Enforce explicit capability check; raises PermissionError if denied."""
    if context.capability_profile and required not in context.capability_profile:
        raise PermissionError(
            f"Capability '{required}' not permitted for role '{context.agent_role}'"
        )
