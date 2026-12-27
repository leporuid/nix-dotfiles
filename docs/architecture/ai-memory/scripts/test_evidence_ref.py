#!/usr/bin/env python3
"""Cross-layer evidence_ref tests across Schema/Stage 2, TTL gate, standalone TTL, and runtime repo freshness verifier."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import hashlib
import json
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_spec import ValidationError, load_schemas, require_ttl_eligibility, validate_conformance  # noqa: E402
from verify_repo_freshness import FreshnessError, verify_repo_freshness  # noqa: E402
from verify_ttl_expiry import ExpiryError, verify_fact_expiry  # noqa: E402

INVALID_VALUES: list[tuple[str, Any]] = [
    ("none", None),
    ("empty", ""),
    ("spaces", "   "),
    ("tabs", "\t\t"),
    ("newline", "\n"),
    ("mixed_ws", " \t\n "),
    ("padded_ascii", " ev-valid "),
    ("trailing_lf", "ev-valid\n"),
    ("trailing_cr", "ev-valid\r"),
    ("embedded_nul", "ev\x001"),
    ("int", 42),
    ("bool", True),
    ("list", []),
    ("dict", {}),
    # 6 ECMA-262 / Python \s divergence code points
    ("u001c", "\u001c"),
    ("u001d", "\u001d"),
    ("u001e", "\u001e"),
    ("u001f", "\u001f"),
    ("u0085", "\u0085"),
    ("ufeff", "\ufeff"),
    ("ufeff_prefix", "\ufeffev-valid"),
    # 5 invisible format characters
    ("u200b", "\u200b"),
    ("u200c", "\u200c"),
    ("u200d", "\u200d"),
    ("u2060", "\u2060"),
    ("u180e", "\u180e"),
]

VALID_VALUES: list[tuple[str, str]] = [
    ("ascii", "ev-valid"),
    ("unicode_cjk", "證據-2026"),
]


def _make_repo(td: Path) -> tuple[Path, Path, str, str]:
    repo = td / "repo"
    nogit = td / "nogit"
    repo.mkdir()
    nogit.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    (repo / "AGENTS.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "AGENTS.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    sha = hashlib.sha256(b"hello\n").hexdigest()
    return repo, nogit, head, sha


def main() -> int:
    schemas = load_schemas(ROOT)
    base = json.loads((ROOT / "fixtures/valid-spec-bundle.json").read_text(encoding="utf-8"))
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    results: list[bool] = []

    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        repo, nogit, head, sha = _make_repo(td)

        def build_bundle(scope: str, ev: Any, missing: bool = False) -> dict[str, Any]:
            b = copy.deepcopy(base)
            for f in b["m2_facts"]:
                if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                    f["scope"] = scope
                    if scope.startswith("environment:"):
                        f["verification"].update(method="live_env_probe", repo_head=None, watched_file_hashes=[])
                    else:
                        f["verification"].update(method="git_head_check", repo_head=head, watched_file_hashes=[{"path": "AGENTS.md", "sha256": sha}])
            b["retrieval_envelopes"][0]["query_scope"] = scope
            if missing:
                b["m2_facts"][0]["verification"].pop("evidence_ref", None)
            else:
                b["m2_facts"][0]["verification"]["evidence_ref"] = ev
            return b

        def check_all(scope: str, label: str, ev: Any, expect_ok: bool, missing: bool = False) -> None:
            b = build_bundle(scope, ev, missing=missing)
            f = b["m2_facts"][0]
            root = nogit if scope.startswith("environment:") else repo

            s2_err = ""
            try:
                validate_conformance(b, schemas)
            except ValidationError as e:
                s2_err = str(e)

            gate_err = ""
            try:
                require_ttl_eligibility(f, now, "retrieval")
            except ValidationError as e:
                gate_err = str(e)

            ttl_err = ""
            try:
                verify_fact_expiry(f, now)
            except ExpiryError as e:
                ttl_err = str(e)

            bp = td / "bundle.json"
            bp.write_text(json.dumps(b), encoding="utf-8")
            rf_err = ""
            try:
                verify_repo_freshness(bp, root)
            except FreshnessError as e:
                rf_err = str(e)

            errs = (s2_err, gate_err, ttl_err, rf_err)
            good = all(e == "" for e in errs) if expect_ok else all(bool(e) for e in errs)
            if good:
                print(f"{scope} {label}: PASS")
            else:
                print(f"{scope} {label}: FAIL s2={s2_err[:40]!r} gate={gate_err[:40]!r} ttl={ttl_err[:40]!r} rf={rf_err[:40]!r}")
            results.append(good)

        for scope in ["repo:x", "project:x", "environment:x"]:
            for label, ev in INVALID_VALUES:
                check_all(scope, label, ev, False)
            check_all(scope, "missing", None, False, missing=True)
            for label, ev in VALID_VALUES:
                check_all(scope, label, ev, True)

    print(f"evidence_ref cross-layer: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
