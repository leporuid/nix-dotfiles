#!/usr/bin/env python3
"""Portable scope-dispatch, multi-repo binding, evidence_ref, and path-safety tests: tempfile only, no hardcoded paths."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from verify_repo_freshness import FreshnessError, verify_repo_freshness  # noqa: E402


def _init_repo(path: Path, content: str) -> tuple[str, str]:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "t"], check=True)
    (path / "AGENTS.md").write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "AGENTS.md"], check=True)
    subprocess.run(["git", "-C", str(path), "commit", "-qm", "init"], check=True)
    head = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return head, sha


def main() -> int:
    base = json.loads((ROOT / "fixtures/valid-spec-bundle.json").read_text(encoding="utf-8"))
    results: list[bool] = []

    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        repo = td / "repo"
        repo_b = td / "repo_b"
        nogit = td / "nogit"
        nogit.mkdir()
        outside = td / "outside.txt"
        outside.write_text("secret\n", encoding="utf-8")

        head, sha = _init_repo(repo, "hello\n")
        head_b, sha_b = _init_repo(repo_b, "beta\n")

        # Symlinks inside repo for RT-06 tests
        (repo / "link_internal.md").symlink_to(repo / "AGENTS.md")
        (repo / "link_external.md").symlink_to(outside)

        gitb = copy.deepcopy(base)
        for f in gitb["m2_facts"]:
            if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                f["scope"] = "repo:test"
                f["verification"].update(repo_head=head, watched_file_hashes=[{"path": "AGENTS.md", "sha256": sha}])

        def run_cli(name: str, bundle: dict[str, Any], root: Path, ok: bool, substr: str) -> None:
            p = td / "b.json"
            p.write_text(json.dumps(bundle), encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(ROOT / "scripts/verify_repo_freshness.py"), str(p), str(root)],
                capture_output=True,
                text=True,
            )
            good = (r.returncode == 0) == ok and substr in (r.stdout + r.stderr)
            print(name, "PASS" if good else "FAIL", r.returncode, (r.stdout + r.stderr).strip()[:140])
            results.append(good)

        def run_api(
            name: str,
            bundle: dict[str, Any],
            root: Path,
            ok: bool,
            substr: str,
            *,
            expected_scope: str | None = None,
            repo_roots: dict[str, Path | str] | None = None,
        ) -> None:
            p = td / "b_api.json"
            p.write_text(json.dumps(bundle), encoding="utf-8")
            err = ""
            try:
                verify_repo_freshness(p, root, expected_scope=expected_scope, repo_roots=repo_roots)
            except FreshnessError as e:
                err = str(e)
            good = ((err == "") == ok) and (substr in err if not ok else True)
            print(name, "PASS" if good else "FAIL", err[:140] or "PASS")
            results.append(good)

        def env(method: str = "live_env_probe", **kw: Any) -> dict[str, Any]:
            b = copy.deepcopy(gitb)
            for f in b["m2_facts"]:
                if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                    f["scope"] = "environment:mcp"
                    f["verification"].update(method=method, repo_head=None, watched_file_hashes=[], evidence_ref="ev-1", verified_at="2026-12-17T00:20:00Z")
            b["m2_facts"][0]["verification"].update(kw)
            return b

        # Original 16 scope dispatch tests (with POS-REPO using uniform repo:test across both active facts)
        run_cli("POS-ENV-LIVE-NONGIT", env(), nogit, True, "REPO_FRESHNESS_PASS")
        run_cli("POS-ENV-ATTEST-NONGIT", env("human_attestation"), nogit, True, "REPO_FRESHNESS_PASS")
        run_cli("NEG-ENV-METHOD", env("git_head_check"), nogit, False, "environment fact requires")
        run_cli("NEG-ENV-NO-EVIDENCE", env(evidence_ref=None), nogit, False, "missing environment evidence")
        run_cli("NEG-ENV-NAIVE-TS", env(verified_at="2026-12-19T10:00:00"), nogit, False, "invalid verified_at")
        run_cli("NEG-ENV-BAD-TS", env(verified_at="2026-02-30T00:00:00Z"), nogit, False, "invalid verified_at")
        run_cli("NEG-ENV-BAD-HEAD", env(repo_head="xyz"), nogit, False, "malformed repo_head")
        run_cli("NEG-ENV-BAD-WATCHED", env(watched_file_hashes=[{"path": "x", "sha256": "nope"}]), nogit, False, "invalid sha256 format")
        b = copy.deepcopy(gitb)
        b["m2_facts"][0]["scope"] = "other:x"
        run_cli("NEG-UNSUPPORTED-SCOPE", b, repo, False, "unsupported scope")
        run_cli("POS-REPO", copy.deepcopy(gitb), repo, True, "REPO_FRESHNESS_PASS")
        b = copy.deepcopy(gitb)
        b["m2_facts"][0]["verification"]["method"] = "live_env_probe"
        run_cli("NEG-REPO-LIVE-PROBE", b, repo, False, "repo fact requires git_head_check")
        b = copy.deepcopy(gitb)
        b["m2_facts"][0]["verification"]["method"] = "human_attestation"
        run_cli("NEG-REPO-ATTEST", b, repo, False, "repo fact requires git_head_check")
        b = copy.deepcopy(gitb)
        b["m2_facts"][0]["verification"]["repo_head"] = None
        run_cli("NEG-REPO-NULL-HEAD", b, repo, False, "malformed repo_head")
        b = copy.deepcopy(gitb)
        b["m2_facts"][0]["verification"]["watched_file_hashes"] = []
        run_cli("NEG-REPO-EMPTY-WATCHED", b, repo, False, "empty watched_file_hashes")
        b_proj = copy.deepcopy(gitb)
        for f in b_proj["m2_facts"]:
            if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                f["scope"] = "project:synthetic"
        run_cli("POS-PROJECT", b_proj, repo, True, "REPO_FRESHNESS_PASS")
        b = copy.deepcopy(b_proj)
        b["m2_facts"][0]["verification"]["method"] = "live_env_probe"
        run_cli("NEG-PROJECT-METHOD", b, repo, False, "project fact requires")

        # r9: R8-P1-02 evidence_ref enforcement for repo and project scopes
        for scope_val in ["repo:test", "project:test"]:
            for label, ev in [("null", None), ("empty", ""), ("spaces", "   "), ("int", 42), ("ufeff", "\ufeff")]:
                b = copy.deepcopy(gitb)
                for f in b["m2_facts"]:
                    if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                        f["scope"] = scope_val
                b["m2_facts"][0]["verification"]["evidence_ref"] = ev
                run_api(f"NEG-EVREF-{scope_val}-{label}", b, repo, False, "missing evidence_ref")
            b_miss = copy.deepcopy(gitb)
            for f in b_miss["m2_facts"]:
                if f["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
                    f["scope"] = scope_val
            del b_miss["m2_facts"][0]["verification"]["evidence_ref"]
            run_api(f"NEG-EVREF-{scope_val}-missing", b_miss, repo, False, "missing evidence_ref")

        # r9: R8-P2-05 empty scope suffixes & multi-repository scope binding
        for bad_scope in ["repo:", "project:", "environment:"]:
            b = copy.deepcopy(gitb)
            b["m2_facts"][0]["scope"] = bad_scope
            run_api(f"NEG-EMPTY-SCOPE-{bad_scope}", b, repo, False, "unsupported scope")

        multi_repo = copy.deepcopy(gitb)
        multi_repo["m2_facts"][0]["scope"] = "repo:alpha"
        multi_repo["m2_facts"][0]["verification"].update(repo_head=head, watched_file_hashes=[{"path": "AGENTS.md", "sha256": sha}])
        multi_repo["m2_facts"][1]["scope"] = "repo:beta"
        multi_repo["m2_facts"][1]["verification"].update(repo_head=head_b, watched_file_hashes=[{"path": "AGENTS.md", "sha256": sha_b}])
        run_api("NEG-MULTI-REPO-SINGLE-ROOT", multi_repo, repo, False, "multiple distinct repo/project scopes")
        run_api(
            "POS-MULTI-REPO-MAPPED-ROOTS",
            multi_repo,
            repo,
            True,
            "",
            repo_roots={"repo:alpha": repo, "repo:beta": repo_b},
        )
        run_api(
            "NEG-MULTI-REPO-AMBIGUOUS-ROOTS",
            multi_repo,
            repo,
            False,
            "ambiguous repo_roots",
            repo_roots={"repo:alpha": repo, "repo:beta": repo},
        )
        run_api("NEG-WRONG-EXPECTED-SCOPE", copy.deepcopy(gitb), repo, False, "scope binding mismatch", expected_scope="repo:other")
        run_api("NEG-WRONG-REPO-ROOT", copy.deepcopy(gitb), repo_b, False, "repo_head mismatch")

        # r9: R8-P2-05 same-HEAD wrong repo identity (matching HEAD, wrong expected_scope)
        run_api("NEG-MATCHING-HEAD-WRONG-SCOPE", copy.deepcopy(gitb), repo, False, "scope binding mismatch", expected_scope="project:wrong")

        # r9: R8-P1-07 universal path safety (no uncaught ValueError on NUL, backslash, Windows drive, symlinks)
        for label, bad_path in [
            ("nul", "AGENTS\x00.md"),
            ("backslash", r"..\etc\passwd"),
            ("win_drive", "C:/Windows/win.ini"),
            ("abs", "/etc/passwd"),
            ("dotdot", "../outside.txt"),
            ("env_padded", " AGENTS.md "),
        ]:
            b = copy.deepcopy(gitb)
            b["m2_facts"][0]["verification"]["watched_file_hashes"] = [{"path": bad_path, "sha256": sha}]
            run_api(f"NEG-PATH-REPO-{label}", b, repo, False, "unsafe watched path syntax")
        b_env_bad = env(watched_file_hashes=[{"path": r"..\secret", "sha256": sha}])
        run_api("NEG-PATH-ENV-BACKSLASH", b_env_bad, nogit, False, "unsafe watched path syntax")

        # Symlink escape & canonical alias duplicate protections preserved
        b_esc = copy.deepcopy(gitb)
        b_esc["m2_facts"][0]["verification"]["watched_file_hashes"] = [{"path": "link_external.md", "sha256": hashlib.sha256(b"secret\n").hexdigest()}]
        run_api("NEG-SYMLINK-EXTERNAL-ESCAPE", b_esc, repo, False, "escapes repo root")
        b_alias = copy.deepcopy(gitb)
        b_alias["m2_facts"][0]["verification"]["watched_file_hashes"] = [
            {"path": "AGENTS.md", "sha256": sha},
            {"path": "link_internal.md", "sha256": sha},
        ]
        run_api("NEG-SYMLINK-CANONICAL-ALIAS", b_alias, repo, False, "duplicate canonical watched path")

    print(f"scope tests: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
