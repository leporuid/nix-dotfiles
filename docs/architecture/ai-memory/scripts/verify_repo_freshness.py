#!/usr/bin/env python3
"""Read-only repo-level freshness verifier for AI Memory Architecture bundles."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_spec import (  # noqa: E402
    GIT_SHA_RE,
    LIFECYCLE_STATES,
    M2_ID_RE,
    SHA_RE,
    is_valid_evidence_ref,
    is_valid_strict_identifier,
    parse_rfc3339,
    parse_scope,
    validate_safe_relpath,
)


class FreshnessError(Exception):
    pass


def fail(msg: str) -> None:
    raise FreshnessError(msg)


def _git_head(repo_root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError) as e:
        fail(f"git rev-parse HEAD invocation failed: {e}")
    if proc.returncode != 0:
        fail(f"git rev-parse HEAD failed: {proc.stderr.strip()}")
    head = proc.stdout.strip()
    if not GIT_SHA_RE.fullmatch(head):
        fail(f"unexpected git HEAD format: {head}")
    return head


def _reject_json_constant(val: str) -> Any:
    fail(f"non-JSON numeric constant forbidden: {val!r}")


def _resolve_root(p: Any, label: str) -> Path:
    if not isinstance(p, (Path, str)):
        fail(f"invalid {label}: must be Path or str")
    try:
        return Path(p).resolve()
    except (OSError, ValueError, RuntimeError) as e:
        fail(f"invalid {label}: {e}")


def verify_repo_freshness(
    bundle_path: Path,
    repo_root: Path,
    *,
    expected_scope: str | None = None,
    repo_roots: dict[str, Path | str] | None = None,
) -> int:
    if not isinstance(bundle_path, (Path, str)):
        fail("invalid bundle_path: must be Path or str")
    try:
        raw_text = Path(bundle_path).read_text(encoding="utf-8")
        bundle = json.loads(raw_text, parse_constant=_reject_json_constant)
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as e:
        fail(f"malformed bundle JSON: {e}")

    if not isinstance(bundle, dict) or not isinstance(bundle.get("m2_facts"), list):
        fail("malformed bundle structure: missing m2_facts list")

    default_root = _resolve_root(repo_root, "repo_root")

    if expected_scope is not None:
        parse_scope(expected_scope, "<expected_scope>", fail_fn=fail)

    resolved_repo_roots: dict[str, Path] | None = None
    if repo_roots is not None:
        if not isinstance(repo_roots, dict):
            fail("repo_roots must be a dict mapping scope strings to repository paths")
        resolved_repo_roots = {}
        seen_mapped_roots: dict[Path, str] = {}
        for sk, sv in repo_roots.items():
            parse_scope(sk, "<repo_roots>", fail_fn=fail)
            rpath = _resolve_root(sv, f"repo_roots[{sk!r}]")
            if rpath in seen_mapped_roots and seen_mapped_roots[rpath] != sk:
                fail(f"ambiguous repo_roots: distinct scopes {seen_mapped_roots[rpath]!r} and {sk!r} mapped to same root")
            seen_mapped_roots[rpath] = sk
            resolved_repo_roots[sk] = rpath

    # Lazy HEAD tracking per resolved repository root: environment-only bundles never invoke git.
    initial_heads: dict[Path, str] = {}
    git_scopes_seen: set[str] = set()

    checked = 0
    for fact in bundle["m2_facts"]:
        if not isinstance(fact, dict):
            fail("malformed m2_fact entry")
        fact_id = fact.get("fact_id")
        if not is_valid_strict_identifier(fact_id) or M2_ID_RE.fullmatch(fact_id) is None:
            fail(f"malformed fact_id: {fact_id!r}")
        ver = fact.get("verification")
        if not isinstance(ver, dict):
            fail(f"missing verification object for {fact_id}")

        # R10-03: validate path syntax for ALL lifecycle states BEFORE skipping inactive facts.
        # Inactive facts never trigger git rev-parse, Path.resolve(), or file reads/hashing.
        watched_raw = ver.get("watched_file_hashes")
        if not isinstance(watched_raw, list):
            fail(f"malformed watched_file_hashes for {fact_id}")
        seen_syntax_paths: set[str] = set()
        for w in watched_raw:
            if not isinstance(w, dict):
                fail(f"malformed watched_file_hashes entry for {fact_id}")
            raw_path = validate_safe_relpath(w.get("path"), f"watched path for {fact_id}", fail_fn=fail)
            if raw_path in seen_syntax_paths:
                fail(f"duplicate watched path: {raw_path}")
            seen_syntax_paths.add(raw_path)
            expected_sha = w.get("sha256")
            if not isinstance(expected_sha, str) or not SHA_RE.fullmatch(expected_sha):
                fail(f"invalid sha256 format for {raw_path}")

        cp_link = fact.get("control_plane_link")
        if cp_link is not None:
            if not isinstance(cp_link, dict):
                fail(f"malformed control_plane_link for {fact_id}: must be object or null")
            if "file_path" not in cp_link:
                fail(f"malformed control_plane_link for {fact_id}: missing file_path")
            validate_safe_relpath(cp_link.get("file_path"), f"control_plane_link.file_path for {fact_id}", fail_fn=fail)

        prov = fact.get("provenance")
        if prov is not None:
            if not isinstance(prov, dict):
                fail(f"malformed provenance for {fact_id}: must be object or null")
            if "m0_source_refs" in prov:
                srefs = prov.get("m0_source_refs")
                if not isinstance(srefs, list):
                    fail(f"malformed provenance.m0_source_refs for {fact_id}: must be list")
                for sref in srefs:
                    if not isinstance(sref, dict) or "filename" not in sref:
                        fail(f"malformed m0_source_refs entry for {fact_id}")
                    validate_safe_relpath(sref.get("filename"), f"m0_source_refs.filename for {fact_id}", fail_fn=fail)

        lifecycle_status = fact.get("lifecycle_status")
        if lifecycle_status not in LIFECYCLE_STATES:
            fail(f"unknown lifecycle_status for {fact_id}: {lifecycle_status!r}")
        if lifecycle_status not in ("verified_current", "promoted_to_control_plane"):
            continue

        scope = fact.get("scope")
        scope_kind, _scope_target = parse_scope(scope, fact_id, fail_fn=fail)
        if expected_scope is not None and scope != expected_scope:
            fail(f"scope binding mismatch for {fact_id}: expected {expected_scope!r}, got {scope!r}")

        if scope_kind == "environment":
            if ver.get("method") not in ("live_env_probe", "human_attestation"):
                fail(f"environment fact requires live_env_probe/human_attestation for {fact_id}")
            if not ver.get("verified_at") or not is_valid_evidence_ref(ver.get("evidence_ref")):
                fail(f"missing environment evidence for {fact_id}")
            try:
                parse_rfc3339(ver["verified_at"])
            except ValueError as e:
                fail(f"invalid verified_at timestamp for {fact_id}: {e}")
            rh = ver.get("repo_head")
            if rh is not None and (not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh)):
                fail(f"malformed repo_head for {fact_id}: {rh!r}")
            seen_env_paths: set[str] = set()
            for w in watched_raw:
                if not isinstance(w, dict):
                    fail(f"malformed watched_file_hashes entry for {fact_id}")
                raw_path = validate_safe_relpath(w.get("path"), f"watched path for {fact_id}", fail_fn=fail)
                if raw_path in seen_env_paths:
                    fail(f"duplicate watched path: {raw_path}")
                seen_env_paths.add(raw_path)
                expected_sha = w.get("sha256")
                if not isinstance(expected_sha, str) or not SHA_RE.fullmatch(expected_sha):
                    fail(f"malformed watched_file_hashes entry for {fact_id}")
            checked += 1
            continue

        # repo / project scopes
        if ver.get("method") != "git_head_check":
            fail(f"{scope_kind} fact requires git_head_check for {fact_id}")
        if not is_valid_evidence_ref(ver.get("evidence_ref")):
            fail(f"missing evidence_ref for {fact_id}")
        try:
            parse_rfc3339(ver.get("verified_at"))
        except ValueError as e:
            fail(f"invalid verified_at timestamp for {fact_id}: {e}")

        git_scopes_seen.add(scope)
        if resolved_repo_roots is not None:
            if scope not in resolved_repo_roots:
                fail(f"unmapped repository scope for {fact_id}: {scope!r}")
            active_root = resolved_repo_roots[scope]
        else:
            if len(git_scopes_seen) > 1:
                fail(
                    f"multiple distinct repo/project scopes cannot share a single repo_root "
                    f"without explicit repo_roots mapping: {sorted(git_scopes_seen)}"
                )
            active_root = default_root

        if active_root not in initial_heads:
            initial_heads[active_root] = _git_head(active_root)
        initial_head = initial_heads[active_root]

        repo_head = ver.get("repo_head")
        if not isinstance(repo_head, str) or not GIT_SHA_RE.fullmatch(repo_head):
            fail(f"malformed repo_head for {fact_id}: {repo_head!r}")
        if repo_head != initial_head:
            fail(f"repo_head mismatch for {fact_id}: {repo_head} != {initial_head}")

        if not watched_raw:
            fail(f"empty watched_file_hashes for {fact_id}")

        seen_paths: set[str] = set()
        seen_resolved: set[Path] = set()
        for w in watched_raw:
            if not isinstance(w, dict):
                fail(f"malformed watched_file_hashes entry for {fact_id}")
            raw_path = validate_safe_relpath(w.get("path"), f"watched path for {fact_id}", fail_fn=fail)
            if raw_path in seen_paths:
                fail(f"duplicate watched path: {raw_path}")
            seen_paths.add(raw_path)
            expected_sha = w.get("sha256")
            if not isinstance(expected_sha, str) or not SHA_RE.fullmatch(expected_sha):
                fail(f"invalid sha256 format for {raw_path}")
            try:
                target = (active_root / Path(raw_path)).resolve()
            except (ValueError, OSError, RuntimeError) as e:
                fail(f"unsafe watched path resolution failed for {raw_path!r}: {e}")
            try:
                target.relative_to(active_root)
            except ValueError:
                fail(f"watched path escapes repo root: {raw_path}")
            if target in seen_resolved:
                fail(f"duplicate canonical watched path: {raw_path} -> {target.relative_to(active_root)}")
            seen_resolved.add(target)
            try:
                if not target.is_file():
                    fail(f"missing watched file: {raw_path}")
                data = target.read_bytes()
            except FreshnessError:
                raise
            except (ValueError, OSError) as e:
                fail(f"unable to read watched file {raw_path!r}: {e}")
            actual_sha = hashlib.sha256(data).hexdigest()
            if actual_sha != expected_sha:
                fail(f"sha256 mismatch for {raw_path}: {actual_sha} != {expected_sha}")
        checked += 1

    for active_root, initial_head in initial_heads.items():
        final_head = _git_head(active_root)
        if final_head != initial_head:
            fail(f"git HEAD changed during verification: {initial_head} -> {final_head}")
    return checked


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: verify_repo_freshness.py <bundle.json> <repo_root>", file=sys.stderr)
        return 2
    try:
        checked = verify_repo_freshness(Path(sys.argv[1]), Path(sys.argv[2]))
        print(f"REPO_FRESHNESS_PASS (verified_facts={checked})")
        return 0
    except FreshnessError as e:
        print(f"REPO_FRESHNESS_FAIL: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
