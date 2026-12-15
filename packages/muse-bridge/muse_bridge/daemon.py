"""Unix domain socket daemon for muse-bridge."""

from __future__ import annotations

import json
import os
import socket
import socketserver
from pathlib import Path
from typing import Any

from .state import StateStore

DEFAULT_SOCKET_PATH = Path.home() / "Library" / "Application Support" / "muse-bridge" / "bridge.sock"


def _dispatch(store: StateStore, request: dict[str, Any]) -> dict[str, Any]:
    op = request.get("op")
    if op == "doctor":
        return {
            "ok": True,
            "adapter": "unsupported",
            "db_path": str(store.db_path),
            "socket_path": str(DEFAULT_SOCKET_PATH),
        }
    if op == "send":
        target = str(request.get("target", "muse"))
        payload = request.get("payload") or {}
        idempotency_key = request.get("idempotency_key")
        run = store.create_run(
            target=target,
            payload=payload,
            idempotency_key=idempotency_key,
            status="unsupported",
        )
        return {"ok": False, "error": "Muse app adapter is unsupported", "run": run}
    if op == "status":
        run_id = request.get("run_id")
        if not run_id:
            return {"ok": False, "error": "run_id is required"}
        run = store.get_run(str(run_id))
        if run is None:
            return {"ok": False, "error": f"Run not found: {run_id}"}
        return {"ok": True, "run": run}
    if op == "result":
        run_id = request.get("run_id")
        if not run_id:
            return {"ok": False, "error": "run_id is required"}
        run = store.get_run(str(run_id))
        if run is None:
            return {"ok": False, "error": f"Run not found: {run_id}"}
        return {
            "ok": True,
            "run_id": run["run_id"],
            "status": run["status"],
            "result": json.loads(run["result_json"]) if run["result_json"] else None,
            "error": run["error"],
        }
    if op == "handoff":
        run_id = request.get("run_id")
        if not run_id:
            return {"ok": False, "error": "run_id is required"}
        run = store.get_run(str(run_id))
        if run is None:
            return {"ok": False, "error": f"Run not found: {run_id}"}
        handoff = store.create_handoff(
            run_id=str(run_id),
            target=str(request.get("target", "muse")),
            payload=request.get("payload") or {},
            status="unsupported",
        )
        return {"ok": False, "error": "Muse app adapter is unsupported", "handoff": handoff}
    return {"ok": False, "error": f"Unknown operation: {op}"}


class _BridgeHandler(socketserver.StreamRequestHandler):
    store: StateStore

    def handle(self) -> None:
        raw = self.rfile.readline()
        if not raw:
            return
        try:
            req = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            resp = {"ok": False, "error": f"Invalid JSON: {exc}"}
        else:
            resp = _dispatch(self.server.store, req)  # type: ignore[attr-defined]
        self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))


class BridgeServer(socketserver.ThreadingUnixStreamServer):
    def __init__(self, socket_path: Path, store: StateStore) -> None:
        self.store = store
        super().__init__(str(socket_path), _BridgeHandler)


def serve(socket_path: Path = DEFAULT_SOCKET_PATH, store: StateStore | None = None) -> None:
    """Start the Unix domain socket server with 0700 dir and 0600 socket permissions."""
    socket_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(socket_path.parent, 0o700)
    if socket_path.exists():
        socket_path.unlink()

    owned_store = store is None
    active_store = store or StateStore()
    server = BridgeServer(socket_path, active_store)
    os.chmod(socket_path, 0o600)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        if owned_store:
            active_store.close()


def send_request(request: dict[str, Any], socket_path: Path = DEFAULT_SOCKET_PATH) -> dict[str, Any]:
    """Send a single JSON-line request to the bridge daemon."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.connect(str(socket_path))
        sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
        data = b""
        while not data.endswith(b"\n"):
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk
    return json.loads(data.decode("utf-8"))
