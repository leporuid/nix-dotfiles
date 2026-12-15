"""CLI entrypoint for muse-bridge."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .daemon import DEFAULT_SOCKET_PATH, _dispatch, send_request
from .models import ExecutionContext
from .state import StateStore


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="muse-bridge", description="Muse bridge CLI")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--role", default="cli", help="ExecutionContext agent_role")
    parser.add_argument("--runtime-id", default="local", help="ExecutionContext runtime_id")
    parser.add_argument("--host", default=None, help="ExecutionContext host")
    parser.add_argument(
        "--capability",
        action="append",
        default=[],
        dest="capabilities",
        help="Allowed capability (repeatable)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check bridge daemon and adapter status")

    p_send = sub.add_parser("send", help="Send a prompt/payload to Muse")
    p_send.add_argument("target", nargs="?", default="muse")
    p_send.add_argument("--payload", default="{}", help="JSON payload")
    p_send.add_argument("--idempotency-key", default=None)

    p_status = sub.add_parser("status", help="Check run status")
    p_status.add_argument("run_id")

    p_result = sub.add_parser("result", help="Fetch run result")
    p_result.add_argument("run_id")

    p_handoff = sub.add_parser("handoff", help="Create a handoff for a run")
    p_handoff.add_argument("run_id")
    p_handoff.add_argument("--target", default="muse")
    p_handoff.add_argument("--payload", default="{}")

    return parser


def _execute(request: dict[str, Any]) -> dict[str, Any]:
    if DEFAULT_SOCKET_PATH.exists():
        return send_request(request)
    store = StateStore()
    try:
        return _dispatch(store, request)
    finally:
        store.close()


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        req: dict[str, Any] = {"op": "doctor"}
    elif args.command == "send":
        req = {
            "op": "send",
            "target": args.target,
            "payload": json.loads(args.payload),
            "idempotency_key": args.idempotency_key,
        }
    elif args.command == "status":
        req = {"op": "status", "run_id": args.run_id}
    elif args.command == "result":
        req = {"op": "result", "run_id": args.run_id}
    elif args.command == "handoff":
        req = {
            "op": "handoff",
            "run_id": args.run_id,
            "target": args.target,
            "payload": json.loads(args.payload),
        }
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    ctx_kwargs: dict[str, Any] = {
        "agent_role": args.role,
        "runtime_id": args.runtime_id,
        "capability_profile": args.capabilities,
    }
    if args.host is not None:
        ctx_kwargs["host"] = args.host
    req["execution_context"] = ExecutionContext(**ctx_kwargs).model_dump()

    resp = _execute(req)
    if args.as_json:
        print(json.dumps(resp))
    else:
        print(json.dumps(resp, indent=2))
    return 0 if resp.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
