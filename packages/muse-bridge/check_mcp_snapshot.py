"""Check that muse_bridge.mcp_server tool schemas match mcp_tools_snapshot.json."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAPSHOT_PATH = ROOT / "mcp_tools_snapshot.json"

sys.path.insert(0, str(ROOT))
import muse_bridge.mcp_server as mcp_server  # noqa: E402


def main() -> int:
    tools = asyncio.run(mcp_server.mcp.list_tools())
    live = [
        {"name": t.name, "description": t.description, "parameters": t.parameters}
        for t in sorted(tools, key=lambda x: x.name)
    ]
    expected = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    if live != expected:
        print(
            "MCP tool schema drift detected! Regenerate packages/muse-bridge/mcp_tools_snapshot.json.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
