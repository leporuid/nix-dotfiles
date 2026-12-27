#!/usr/bin/env python3
"""Comprehensive v2.2-r10 regression & adversarial suite (R10-01..R10-06, P3-01..P3-04).

Covers:
  - R10-01: Embedded & trailing Unicode line terminators (U+2028, U+2029) across Stage 1,
            Stage 2, standalone verifiers, and ECMA-262 '.' / '$' regex parity.
  - R10-02: Human approval ID canonicalization (NFC + casefold), internal whitespace,
            controls/invisible/line-terminator rejection, cross-action/cross-target/
            cross-episode-same-source uniqueness.
  - R10-03: Standalone verify_repo_freshness() path syntax validation for ALL lifecycle
            states (active and inactive) without reading/hashing inactive files, CLI +
            imported invocation, and preserved symlink-escape / canonical-alias / HEAD guards.
  - R10-04: audit_candidate fail-closed expiry contract (method=none unverified allowed,
            non-none missing verified_at rejected, non-none missing expires_at rejected
            without inventing an audit TTL, valid explicit expiry allowed if unexpired).
  - R10-05: Strict standalone TTL fact_id validation (M2_ID_RE + strict identifier).
  - R10-06: Empty retrieval payload query_scope syntax & caller authorization parity.
  - P3-02: Strict JSON-type-aware const equality (bool vs int vs float).
  - P3-03: audit_schema() duplicate enum detection (JSON-type-aware, incl. nested).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_spec import (  # noqa: E402
    ValidationError,
    audit_schema,
    canonical_approval_id,
    ecma_pattern_match,
    evaluate_ttl_eligibility,
    is_valid_approval_id,
    is_valid_evidence_ref,
    is_valid_strict_identifier,
    load_schemas,
    require_ttl_eligibility,
    validate,
    validate_conformance,
    validate_structure,
)
from verify_format_profile import make_conforming_validator  # noqa: E402
from verify_repo_freshness import FreshnessError, verify_repo_freshness  # noqa: E402
from verify_ttl_expiry import ExpiryError, verify_fact_expiry  # noqa: E402


def _make_git_repo(td: Path) -> tuple[Path, str, str]:
    repo = td / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    (repo / "AGENTS.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "AGENTS.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    sha = hashlib.sha256(b"hello\n").hexdigest()
    return repo, head, sha


def _make_valid_repo_fact(head: str, sha: str, **overrides: Any) -> dict[str, Any]:
    fact: dict[str, Any] = {
        "schema_version": "1.0.0",
        "fact_id": "m2-0001-0001",
        "normative": False,
        "scope": "repo:synthetic",
        "topic": "t",
        "statement": "s",
        "historical_validity": "confirmed_historical",
        "lifecycle_status": "verified_current",
        "curation_mode": "via_m1",
        "provenance": {
            "m0_generation_id": "m0-gen-0001",
            "m1_episode_ids": ["m1-0001-0001"],
            "m0_source_refs": [
                {
                    "filename": "conv.json",
                    "category": "conversations",
                    "source_id": "src-0001",
                    "conversation_id": "conv-1",
                    "uuid": "uuid-1",
                    "timestamp": "2026-12-17T00:00:00Z",
                }
            ],
        },
        "verification": {
            "method": "git_head_check",
            "verified_at": "2026-12-17T00:20:00Z",
            "evidence_ref": "ev-valid",
            "repo_head": head,
            "watched_file_hashes": [{"path": "AGENTS.md", "sha256": sha}],
        },
        "ttl_days": 90,
        "expires_at": "2027-03-17T00:20:00Z",
        "superseded_by": None,
        "tombstone": None,
        "control_plane_link": None,
    }
    fact.update(overrides)
    return fact


def main() -> int:
    schemas = load_schemas(ROOT)
    base = json.loads((ROOT / "fixtures/valid-spec-bundle.json").read_text(encoding="utf-8"))
    now = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)
    results: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        print(f"{name}: {'PASS' if ok else 'FAIL'} {detail}".rstrip())

    def expect_exc(name: str, exc_cls: type[Exception], fn: Any, substr: str = "") -> None:
        try:
            fn()
            rec(name, False, "(NOT REJECTED)")
        except exc_cls as e:
            msg = str(e)
            ok = substr in msg if substr else True
            rec(name, ok, msg if ok else f"(unexpected: {msg})")

    def expect_ok(name: str, fn: Any) -> None:
        try:
            fn()
            rec(name, True, "accepted")
        except Exception as e:
            rec(name, False, f"(unexpected {type(e).__name__}: {e})")

    # =========================================================================
    # R10-01: Embedded & trailing Unicode line terminators (U+2028, U+2029)
    # =========================================================================
    rec("R10-01-ECMA-DOT-U2028", not ecma_pattern_match(r"^a.b$", "a\u2028b"))
    rec("R10-01-ECMA-DOT-U2029", not ecma_pattern_match(r"^a.b$", "a\u2029b"))
    rec("R10-01-ECMA-DOT-ASCII", ecma_pattern_match(r"^a.b$", "axb"))
    rec("R10-01-ECMA-DOLLAR-LF", not ecma_pattern_match(r"^abc$", "abc\n"))

    for label, ch in [("U2028", "\u2028"), ("U2029", "\u2029")]:
        # Helpers
        rec(f"R10-01-HELPER-EVREF-{label}", not is_valid_evidence_ref(f"ev{ch}1"))
        rec(f"R10-01-HELPER-STRICT-ID-{label}", not is_valid_strict_identifier(f"id{ch}1"))
        rec(f"R10-01-HELPER-APPROVAL-{label}", not is_valid_approval_id(f"APPR{ch}1"))

        # Stage 1 + Stage 2 across all required fields
        def mut_source_id(b: dict[str, Any], c: str = ch) -> None:
            sid = f"src{c}0001"
            b["inventory_manifest"]["entries"][0]["source_id"] = sid
            b["m1_episodes"][0]["m0_source_refs"][0]["source_id"] = sid
            b["m2_facts"][0]["provenance"]["m0_source_refs"][0]["source_id"] = sid

        field_muts: list[tuple[str, Any]] = [
            ("SOURCE-ID-EMB", mut_source_id),
            ("FACT-ID-TRL", lambda b, c=ch: b["m2_facts"][0].update(fact_id=f"m2-0001-0001{c}")),
            ("RECORD-ID-TRL", lambda b, c=ch: b["m1_episodes"][0].update(record_id=f"m1-0001-0001{c}")),
            ("EVREF-EMB", lambda b, c=ch: b["m2_facts"][0]["verification"].update(evidence_ref=f"ev{c}valid")),
            ("EVREF-TRL", lambda b, c=ch: b["m2_facts"][0]["verification"].update(evidence_ref=f"ev-valid{c}")),
            ("APPROVAL-M1-EMB", lambda b, c=ch: b["m1_episodes"][1]["sanitized_exception"].update(human_approval_id=f"APPR{c}01")),
            ("APPROVAL-CP-EMB", lambda b, c=ch: b["m2_facts"][1]["control_plane_link"].update(human_approval_id=f"APPR{c}02")),
            ("QSCOPE-EMB", lambda b, c=ch: b["retrieval_envelopes"][0].update(query_scope=f"project:syn{c}thetic")),
            ("SCOPE-EMB", lambda b, c=ch: b["m2_facts"][0].update(scope=f"repo:syn{c}thetic")),
            ("FILENAME-M1-EMB", lambda b, c=ch: b["m1_episodes"][0]["m0_source_refs"][0].update(filename=f"a{c}b.json")),
            ("WATCHED-PATH-EMB", lambda b, c=ch: b["m2_facts"][0]["verification"]["watched_file_hashes"].__setitem__(0, {"path": f"AG{c}ENTS.md", "sha256": "a" * 64})),
            ("CP-FILEPATH-EMB", lambda b, c=ch: b["m2_facts"][1]["control_plane_link"].update(file_path=f"config/{c}AGENTS.md")),
        ]
        for fname, mut in field_muts:
            b = copy.deepcopy(base)
            mut(b)
            expect_exc(f"R10-01-S1-{fname}-{label}", ValidationError, lambda b=b: validate_structure(b, schemas))
            expect_exc(f"R10-01-S2-{fname}-{label}", ValidationError, lambda b=b: validate_conformance(b, schemas))

        # Direct Draft202012Validator via make_conforming_validator
        f_bad = copy.deepcopy(base["m2_facts"][0])
        f_bad["verification"]["evidence_ref"] = f"ev{ch}valid"
        v_m2 = make_conforming_validator(schemas["m2-fact.schema.json"])
        rec(f"R10-01-D2020-EVREF-{label}", any(True for _ in v_m2.iter_errors(f_bad)))

    # Evidence ref still allows internal ASCII spaces (distinct from strict identifier)
    rec("R10-01-EVREF-INTERNAL-SPACE-OK", is_valid_evidence_ref("git rev-parse HEAD"))
    rec("R10-01-STRICT-ID-INTERNAL-SPACE-REJECT", not is_valid_strict_identifier("APPR 01"))

    # =========================================================================
    # R10-02: Human approval ID canonicalization & uniqueness
    # =========================================================================
    rec("R10-02-CANON-CASE", canonical_approval_id("APPR-20261217-01") == canonical_approval_id("appr-20261217-01"))
    nfc = "APPR-caf\u00e9-1"
    nfd = "APPR-cafe\u0301-1"
    rec("R10-02-CANON-NFC-NFD", canonical_approval_id(nfc) == canonical_approval_id(nfd))

    # Case alias across action (sanitized_exception vs control_plane_link)
    b = copy.deepcopy(base)
    b["m2_facts"][1]["control_plane_link"]["human_approval_id"] = "appr-20261217-01"
    expect_exc("R10-02-CASE-ALIAS-CROSS-ACTION", ValidationError, lambda b=b: validate_conformance(b, schemas), "approval ID reuse")

    # NFC vs NFD alias across action
    b = copy.deepcopy(base)
    b["m1_episodes"][1]["sanitized_exception"]["human_approval_id"] = nfc
    b["m2_facts"][1]["control_plane_link"]["human_approval_id"] = nfd
    expect_exc("R10-02-NFC-NFD-ALIAS-CROSS-ACTION", ValidationError, lambda b=b: validate_conformance(b, schemas), "approval ID reuse")

    # Internal space rejected in Stage 1 and Stage 2
    b = copy.deepcopy(base)
    b["m1_episodes"][1]["sanitized_exception"]["human_approval_id"] = "APPR 20261217 01"
    expect_exc("R10-02-INTERNAL-SPACE-S1", ValidationError, lambda b=b: validate_structure(b, schemas))
    expect_exc("R10-02-INTERNAL-SPACE-S2", ValidationError, lambda b=b: validate_conformance(b, schemas))

    # Leading/trailing whitespace & invisible/control chars rejected
    for label, aid in [
        ("LEAD-SPACE", " APPR-1"),
        ("TRAIL-SPACE", "APPR-1 "),
        ("U200B", "APPR\u200b-1"),
        ("UFEFF", "\ufeffAPPR-1"),
        ("U0085", "APPR\u0085-1"),
        ("NUL", "APPR\x00-1"),
    ]:
        b = copy.deepcopy(base)
        b["m2_facts"][1]["control_plane_link"]["human_approval_id"] = aid
        expect_exc(f"R10-02-BAD-{label}", ValidationError, lambda b=b: validate_conformance(b, schemas))

    # Repeated ID across targets (control_plane_link vs tombstone on distinct fact)
    b = copy.deepcopy(base)
    b["m2_facts"][2].update(
        lifecycle_status="tombstoned",
        tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "dup", "human_approval_id": "appr-20261217-02"},
    )
    expect_exc("R10-02-CASE-ALIAS-CP-TOMBSTONE", ValidationError, lambda b=b: validate_conformance(b, schemas), "approval ID reuse")

    # Same source referenced by two separate M1 episodes reusing the same approval ID (exact + case alias)
    for label, aid2 in [("EXACT", "APPR-20261217-01"), ("CASE", "appr-20261217-01")]:
        b = copy.deepcopy(base)
        ep2 = copy.deepcopy(b["m1_episodes"][1])
        ep2["record_id"] = "m1-0001-0009"
        ep2["sanitized_exception"]["human_approval_id"] = aid2
        b["m1_episodes"].append(ep2)
        expect_exc(
            f"R10-02-SAME-SOURCE-TWO-EPISODES-{label}",
            ValidationError,
            lambda b=b: validate_conformance(b, schemas),
            "distinct episodes for same source",
        )

    # Valid distinct canonical IDs across two episodes referencing same source -> ACCEPT
    b = copy.deepcopy(base)
    ep2 = copy.deepcopy(b["m1_episodes"][1])
    ep2["record_id"] = "m1-0001-0009"
    ep2["sanitized_exception"]["human_approval_id"] = "APPR-20261217-99"
    b["m1_episodes"].append(ep2)
    expect_ok("R10-02-DISTINCT-IDS-SAME-SOURCE-OK", lambda b=b: validate_conformance(b, schemas))

    # =========================================================================
    # R10-03: Standalone verify_repo_freshness() inactive-state path syntax
    # =========================================================================
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        repo, head, sha = _make_git_repo(td)
        nogit = td / "nogit"
        nogit.mkdir()

        def write_bundle(name: str, facts: list[dict[str, Any]]) -> Path:
            bp = td / name
            bp.write_text(json.dumps({"m2_facts": facts}), encoding="utf-8")
            return bp

        # Valid inactive facts with NONEXISTENT watched files & non-Git dir -> ACCEPT (no read/hash/git)
        inactive_states = ["candidate", "stale", "tombstoned", "superseded", "historically_valid", "unverified", "needs_human_review"]
        for st in inactive_states:
            f_ok = _make_valid_repo_fact(
                head,
                sha,
                lifecycle_status=st,
                verification={
                    "method": "none",
                    "verified_at": None,
                    "evidence_ref": None,
                    "repo_head": None,
                    "watched_file_hashes": [{"path": "does/not/exist.md", "sha256": "c" * 64}],
                },
                expires_at=None,
            )
            bp = write_bundle(f"ok-{st}.json", [f_ok])
            res_cnt = verify_repo_freshness(bp, nogit)
            rec(f"R10-03-INACTIVE-VALID-NO-READ-{st}", res_cnt == 0, f"checked={res_cnt}")

        # Bad paths across inactive states (imported AND CLI subprocess)
        bad_paths = [
            ("TRAVERSAL", "../etc/passwd"),
            ("ABS-UNIX", "/etc/passwd"),
            ("WIN-DRIVE", "C:foo/bar"),
            ("UNC-BS", r"\\server\share\file"),
            ("UNC-FS", "//server/share/file"),
            ("NUL", "a\x00b.md"),
            ("U2028", "a\u2028b.md"),
            ("U2029", "a\u2029b.md"),
            ("U200B", "a\u200bb.md"),
            ("UFEFF", "\ufeffa.md"),
        ]
        for st in ("candidate", "stale", "tombstoned"):
            for pname, badp in bad_paths:
                f_bad = _make_valid_repo_fact(
                    head,
                    sha,
                    lifecycle_status=st,
                    verification={
                        "method": "none",
                        "verified_at": None,
                        "evidence_ref": None,
                        "repo_head": None,
                        "watched_file_hashes": [{"path": badp, "sha256": "c" * 64}],
                    },
                    expires_at=None,
                )
                bp = write_bundle(f"bad-{st}-{pname}.json", [f_bad])
                expect_exc(f"R10-03-INACTIVE-WATCHED-{st}-{pname}", FreshnessError, lambda bp=bp: verify_repo_freshness(bp, nogit))

        # CLI subprocess test for inactive traversal (from /tmp CWD)
        f_cli = _make_valid_repo_fact(
            head,
            sha,
            lifecycle_status="candidate",
            verification={
                "method": "none",
                "verified_at": None,
                "evidence_ref": None,
                "repo_head": None,
                "watched_file_hashes": [{"path": "../escape.md", "sha256": "c" * 64}],
            },
            expires_at=None,
        )
        bp_cli = write_bundle("cli-bad.json", [f_cli])
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts/verify_repo_freshness.py"), str(bp_cli), str(nogit)],
            cwd="/tmp",
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
        rec("R10-03-CLI-INACTIVE-TRAVERSAL", proc.returncode == 1 and "unsafe watched path syntax" in proc.stderr, f"rc={proc.returncode}")

        # Duplicate raw watched path on inactive candidate
        f_dup = _make_valid_repo_fact(
            head,
            sha,
            lifecycle_status="candidate",
            verification={
                "method": "none",
                "verified_at": None,
                "evidence_ref": None,
                "repo_head": None,
                "watched_file_hashes": [
                    {"path": "a.md", "sha256": "c" * 64},
                    {"path": "a.md", "sha256": "c" * 64},
                ],
            },
            expires_at=None,
        )
        bp_dup = write_bundle("bad-dup.json", [f_dup])
        expect_exc("R10-03-INACTIVE-DUP-WATCHED", FreshnessError, lambda bp=bp_dup: verify_repo_freshness(bp, nogit), "duplicate watched path")

        # Bad control_plane_link.file_path & m0_source_refs[].filename on inactive candidate
        f_cp = _make_valid_repo_fact(
            head,
            sha,
            lifecycle_status="candidate",
            control_plane_link={"file_path": "../AGENTS.md", "rule_id": "R1", "back_reference_present": True, "link_status": "demoted_historical", "human_approval_id": "APPR-1"},
            verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []},
            expires_at=None,
        )
        expect_exc("R10-03-INACTIVE-CP-PATH", FreshnessError, lambda: verify_repo_freshness(write_bundle("bad-cp.json", [f_cp]), nogit))

        f_ref = _make_valid_repo_fact(
            head,
            sha,
            lifecycle_status="stale",
            verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []},
            expires_at=None,
        )
        f_ref["provenance"]["m0_source_refs"][0]["filename"] = "/abs/conv.json"
        expect_exc("R10-03-INACTIVE-REF-PATH", FreshnessError, lambda: verify_repo_freshness(write_bundle("bad-ref.json", [f_ref]), nogit))

        # Active symlink protections preserved
        ext = td / "outside.txt"
        ext.write_text("secret\n", encoding="utf-8")
        sym_ext = repo / "ext_link.txt"
        sym_ext.symlink_to(ext)
        f_ext = _make_valid_repo_fact(
            head,
            sha,
            verification={
                "method": "git_head_check",
                "verified_at": "2026-12-17T00:20:00Z",
                "evidence_ref": "ev-1",
                "repo_head": head,
                "watched_file_hashes": [{"path": "ext_link.txt", "sha256": hashlib.sha256(b"secret\n").hexdigest()}],
            },
        )
        expect_exc("R10-03-ACTIVE-SYMLINK-ESCAPE", FreshnessError, lambda: verify_repo_freshness(write_bundle("sym-ext.json", [f_ext]), repo), "escapes repo root")

        sym_alias = repo / "alias.md"
        sym_alias.symlink_to(repo / "AGENTS.md")
        f_alias = _make_valid_repo_fact(
            head,
            sha,
            verification={
                "method": "git_head_check",
                "verified_at": "2026-12-17T00:20:00Z",
                "evidence_ref": "ev-1",
                "repo_head": head,
                "watched_file_hashes": [
                    {"path": "AGENTS.md", "sha256": sha},
                    {"path": "alias.md", "sha256": sha},
                ],
            },
        )
        expect_exc("R10-03-ACTIVE-SYMLINK-ALIAS", FreshnessError, lambda: verify_repo_freshness(write_bundle("sym-alias.json", [f_alias]), repo), "duplicate canonical watched path")

    # =========================================================================
    # R10-04: audit_candidate fail-closed expiry contract
    # =========================================================================
    def make_cand(**ver_ov: Any) -> dict[str, Any]:
        c = copy.deepcopy(base["m2_facts"][2])
        c["lifecycle_status"] = "candidate"
        c["verification"].update(ver_ov)
        return c

    # 1. method=none, verified_at=null, expires_at=null -> ACCEPT
    c_none = make_cand(method="none", verified_at=None, evidence_ref=None, repo_head=None, watched_file_hashes=[])
    c_none["expires_at"] = None
    res_none = evaluate_ttl_eligibility(c_none, now, purpose="audit_candidate")
    rec("R10-04-NONE-UNVERIFIED-OK", res_none["status"] == "AUDIT_CANDIDATE_VALID" and res_none["audit_ttl_defined"] is False)

    # 2. non-none method + verified_at=null + expires_at=null -> REJECT (TTL gate + standalone + Stage 2)
    c_null_ts = make_cand(method="git_head_check", verified_at=None, evidence_ref="ev-1", repo_head="a" * 40, watched_file_hashes=[{"path": "AGENTS.md", "sha256": "b" * 64}])
    c_null_ts["expires_at"] = None
    expect_exc("R10-04-NONNONE-NULL-TS-GATE", ValidationError, lambda: require_ttl_eligibility(c_null_ts, now, "audit_candidate"), "requires verified_at")
    expect_exc("R10-04-NONNONE-NULL-TS-TTL", ExpiryError, lambda: verify_fact_expiry(c_null_ts, now, "audit_candidate"), "requires verified_at")
    b_nt = copy.deepcopy(base)
    b_nt["m2_facts"][2] = copy.deepcopy(c_null_ts)
    expect_exc("R10-04-NONNONE-NULL-TS-STAGE2", ValidationError, lambda b=b_nt: validate_conformance(b, schemas), "requires verified_at")

    # 3. non-none method + old verified_at + expires_at=null -> REJECT (no invented audit TTL!)
    c_old_noexp = make_cand(method="git_head_check", verified_at="2020-01-01T00:00:00Z", evidence_ref="ev-1", repo_head="a" * 40, watched_file_hashes=[{"path": "AGENTS.md", "sha256": "b" * 64}])
    c_old_noexp["expires_at"] = None
    expect_exc("R10-04-NONNONE-NOEXP-GATE", ValidationError, lambda: require_ttl_eligibility(c_old_noexp, now, "audit_candidate"), "no normative audit TTL defined")
    expect_exc("R10-04-NONNONE-NOEXP-TTL", ExpiryError, lambda: verify_fact_expiry(c_old_noexp, now, "audit_candidate"), "no normative audit TTL defined")
    b_ne = copy.deepcopy(base)
    b_ne["m2_facts"][2] = copy.deepcopy(c_old_noexp)
    expect_exc("R10-04-NONNONE-NOEXP-STAGE2", ValidationError, lambda b=b_ne: validate_conformance(b, schemas), "no normative audit TTL defined")

    # 4. non-none method + missing verified_at / malformed / future
    c_miss = copy.deepcopy(c_old_noexp)
    del c_miss["verification"]["verified_at"]
    expect_exc("R10-04-NONNONE-MISSING-TS", ValidationError, lambda: require_ttl_eligibility(c_miss, now, "audit_candidate"), "requires verified_at")

    c_mal = copy.deepcopy(c_old_noexp)
    c_mal["verification"]["verified_at"] = "2026-12-17T00:00:00"
    expect_exc("R10-04-NONNONE-MALFORMED-TS", ValidationError, lambda: require_ttl_eligibility(c_mal, now, "audit_candidate"), "missing timezone")

    c_fut = make_cand(method="git_head_check", verified_at="2027-01-01T00:00:00Z", evidence_ref="ev-1", repo_head="a" * 40, watched_file_hashes=[{"path": "AGENTS.md", "sha256": "b" * 64}])
    c_fut["ttl_days"] = 30
    c_fut["expires_at"] = "2027-01-31T00:00:00Z"
    expect_exc("R10-04-NONNONE-FUTURE-TS", ValidationError, lambda: require_ttl_eligibility(c_fut, now, "audit_candidate"), "future verified_at")

    # 5. non-none method + valid explicit expires_at -> ACCEPT if unexpired, REJECT at == and >
    c_exp_ok = make_cand(method="git_head_check", verified_at="2026-12-17T00:00:00Z", evidence_ref="ev-1", repo_head="a" * 40, watched_file_hashes=[{"path": "AGENTS.md", "sha256": "b" * 64}])
    c_exp_ok["ttl_days"] = 10
    c_exp_ok["expires_at"] = "2026-12-27T00:00:00Z"
    res_eo = evaluate_ttl_eligibility(c_exp_ok, now, purpose="audit_candidate")
    rec("R10-04-NONNONE-EXPLICIT-EXP-OK", res_eo["status"] == "AUDIT_CANDIDATE_VALID" and res_eo["audit_ttl_defined"] is True)
    eq_now = datetime(2026, 12, 27, 0, 0, 0, tzinfo=timezone.utc)
    expect_exc("R10-04-NONNONE-EXACT-EXPIRY", ExpiryError, lambda: verify_fact_expiry(c_exp_ok, eq_now, "audit_candidate"), "==")
    expect_exc("R10-04-NONNONE-PAST-EXPIRY", ExpiryError, lambda: verify_fact_expiry(c_exp_ok, eq_now + timedelta(seconds=1), "audit_candidate"), ">")
    expect_exc("R10-04-CAND-ORDINARY-REJECT", ValidationError, lambda: require_ttl_eligibility(c_exp_ok, now, "retrieval"), "ineligible")
    expect_exc("R10-04-CAND-PROMOTION-REJECT", ValidationError, lambda: require_ttl_eligibility(c_exp_ok, now, "promotion"), "ineligible")

    # =========================================================================
    # R10-05: Strict standalone TTL fact_id validation
    # =========================================================================
    good_f = copy.deepcopy(base["m2_facts"][0])
    expect_ok("R10-05-VALID-FACTID", lambda: verify_fact_expiry(good_f, now))
    f_miss_id = copy.deepcopy(good_f)
    del f_miss_id["fact_id"]
    expect_exc("R10-05-MISSING-FACTID-TTL", ExpiryError, lambda: verify_fact_expiry(f_miss_id, now), "malformed fact_id")
    expect_exc("R10-05-MISSING-FACTID-GATE", ValidationError, lambda: require_ttl_eligibility(f_miss_id, now, "retrieval"), "malformed fact_id")
    for label, fid in [
        ("NONE", None),
        ("EMPTY", ""),
        ("SPACES", "   "),
        ("PADDED", " m2-0001-0001 "),
        ("LF", "m2-0001-0001\n"),
        ("U2028", "m2-0001-0001\u2028"),
        ("UFEFF", "m2-0001-0001\ufeff"),
        ("BAD-FMT", "m2-test"),
        ("NOT-ID", "not-an-id"),
        ("INT", 123),
    ]:
        f_bad_id = copy.deepcopy(good_f)
        f_bad_id["fact_id"] = fid
        expect_exc(f"R10-05-BAD-FACTID-TTL-{label}", ExpiryError, lambda f=f_bad_id: verify_fact_expiry(f, now), "malformed fact_id")
        expect_exc(f"R10-05-BAD-FACTID-GATE-{label}", ValidationError, lambda f=f_bad_id: require_ttl_eligibility(f, now, "retrieval"), "malformed fact_id")

    # =========================================================================
    # R10-06: Empty retrieval payload query_scope validation & parity
    # =========================================================================
    for is_empty in (True, False):
        pl_lbl = "EMPTY" if is_empty else "NONEMPTY"
        for ctx, qscope, expect_pass in [
            ("ordinary_agent", "bad", False),
            ("ordinary_agent", "repo:", False),
            ("ordinary_agent", "audit:", False),
            ("ordinary_agent", "foo:bar", False),
            ("ordinary_agent", "audit:synthetic", False),
            ("ordinary_agent", "project:synthetic", True),
            ("audit_hunt", "bad", False),
            ("audit_hunt", "audit:", False),
            ("audit_hunt", "repo:", False),
            ("audit_hunt", "foo:bar", False),
            ("audit_hunt", "audit:synthetic", True),
            ("audit_hunt", "project:synthetic", True),
        ]:
            b = copy.deepcopy(base)
            env_idx = 0 if ctx == "ordinary_agent" else 1
            b["retrieval_envelopes"][env_idx]["query_scope"] = qscope
            if is_empty:
                b["retrieval_envelopes"][env_idx]["payload"] = []
            tname = f"R10-06-{pl_lbl}-{ctx}-{qscope}"
            if expect_pass:
                expect_ok(tname, lambda b=b: validate_conformance(b, schemas))
            else:
                expect_exc(tname, ValidationError, lambda b=b: validate_conformance(b, schemas))

    # =========================================================================
    # P3-02: Strict JSON-type-aware const equality
    # =========================================================================
    for label, cval, ival, expect_pass in [
        ("TRUE-VS-1.0", 1.0, True, False),
        ("FALSE-VS-0.0", 0.0, False, False),
        ("1.0-VS-1", 1, 1.0, False),
        ("1-VS-1.0", 1.0, 1, False),
        ("TRUE-VS-1", 1, True, False),
        ("FALSE-VS-0", 0, False, False),
        ("LIST-TRUE-VS-1", [1], [True], False),
        ("SAME-INT", 1, 1, True),
        ("SAME-FLOAT", 1.0, 1.0, True),
        ("SAME-BOOL-T", True, True, True),
        ("SAME-BOOL-F", False, False, True),
    ]:
        tname = f"P3-02-CONST-{label}"
        if expect_pass:
            expect_ok(tname, lambda c=cval, i=ival: validate(i, {"const": c}))
        else:
            expect_exc(tname, ValidationError, lambda c=cval, i=ival: validate(i, {"const": c}), "const mismatch")

    # =========================================================================
    # P3-03: audit_schema() duplicate enum detection (JSON-type-aware)
    # =========================================================================
    for label, evals, expect_pass in [
        ("DUP-STR", ["a", "a"], False),
        ("DUP-INT", [1, 1], False),
        ("DUP-NESTED-LIST", [[1], [1]], False),
        ("DUP-NESTED-DICT", [{"a": 1}, {"a": 1}], False),
        ("INT-VS-BOOL-DISTINCT", [1, True], True),
        ("ZERO-VS-FALSE-DISTINCT", [0, False], True),
        ("INT-VS-FLOAT-DISTINCT", [1, 1.0], True),
        ("NESTED-INT-VS-BOOL-DISTINCT", [[1], [True]], True),
    ]:
        tname = f"P3-03-ENUM-{label}"
        if expect_pass:
            expect_ok(tname, lambda ev=evals: audit_schema({"enum": ev}))
        else:
            expect_exc(tname, ValidationError, lambda ev=evals: audit_schema({"enum": ev}), "duplicate")

    # =========================================================================
    # Independent-Review Hardening Regressions (Neon P2-01..05, P3-01..02)
    # =========================================================================
    with tempfile.TemporaryDirectory() as td2_str:
        td2 = Path(td2_str)
        repo2, head2, sha2 = _make_git_repo(td2)
        nogit2 = td2 / "nogit"
        nogit2.mkdir()

        def wb(name: str, text: str) -> Path:
            p = td2 / name
            p.write_text(text, encoding="utf-8")
            return p

        # P2-01: symlink loop (watched file AND repo_root) raises FreshnessError, never RuntimeError
        os.symlink(repo2 / "loop_b", repo2 / "loop_a")
        os.symlink(repo2 / "loop_a", repo2 / "loop_b")
        f_loop = _make_valid_repo_fact(
            head2,
            sha2,
            verification={
                "method": "git_head_check",
                "verified_at": "2026-12-17T00:20:00Z",
                "evidence_ref": "ev-1",
                "repo_head": head2,
                "watched_file_hashes": [{"path": "loop_a", "sha256": sha2}],
            },
        )
        expect_exc("R10-HARDEN-P201-SYMLINK-LOOP-TARGET", FreshnessError, lambda: verify_repo_freshness(wb("loop.json", json.dumps({"m2_facts": [f_loop]})), repo2), "resolution failed")
        expect_exc("R10-HARDEN-P201-SYMLINK-LOOP-ROOT", FreshnessError, lambda: verify_repo_freshness(wb("loop2.json", json.dumps({"m2_facts": []})), repo2 / "loop_a"), "invalid repo_root")

        # P2-02: expected_scope enforced on active environment:* facts
        f_env = _make_valid_repo_fact(
            head2,
            sha2,
            scope="environment:dev",
            verification={"method": "live_env_probe", "verified_at": "2026-12-17T00:20:00Z", "evidence_ref": "ev-1", "repo_head": None, "watched_file_hashes": []},
        )
        bp_env = wb("env.json", json.dumps({"m2_facts": [f_env]}))
        expect_exc("R10-HARDEN-P202-ENV-EXPECTED-SCOPE-MISMATCH", FreshnessError, lambda: verify_repo_freshness(bp_env, nogit2, expected_scope="environment:prod"), "scope binding mismatch")
        expect_exc("R10-HARDEN-P202-ENV-EXPECTED-REPO-SCOPE", FreshnessError, lambda: verify_repo_freshness(bp_env, nogit2, expected_scope="repo:only"), "scope binding mismatch")
        rec("R10-HARDEN-P202-ENV-EXPECTED-SCOPE-MATCH", verify_repo_freshness(bp_env, nogit2, expected_scope="environment:dev") == 1)

        # P2-05: non-JSON NaN, typo lifecycle_status, malformed control_plane_link / provenance
        expect_exc("R10-HARDEN-P205-JSON-NAN", FreshnessError, lambda: verify_repo_freshness(wb("nan.json", '{"m2_facts": [{"x": NaN}]}'), nogit2), "non-JSON")
        f_typo = _make_valid_repo_fact(head2, sha2, lifecycle_status="verified_current ")
        expect_exc("R10-HARDEN-P205-TYPO-LIFECYCLE", FreshnessError, lambda: verify_repo_freshness(wb("typo.json", json.dumps({"m2_facts": [f_typo]})), nogit2), "unknown lifecycle_status")
        f_bad_cp = _make_valid_repo_fact(head2, sha2, lifecycle_status="candidate", control_plane_link="../bad", verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []}, expires_at=None)
        expect_exc("R10-HARDEN-P205-NONDICT-CPLINK", FreshnessError, lambda: verify_repo_freshness(wb("cp1.json", json.dumps({"m2_facts": [f_bad_cp]})), nogit2), "malformed control_plane_link")
        f_miss_fp = _make_valid_repo_fact(head2, sha2, lifecycle_status="candidate", control_plane_link={"rule_id": "R1"}, verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []}, expires_at=None)
        expect_exc("R10-HARDEN-P205-CPLINK-MISSING-FILEPATH", FreshnessError, lambda: verify_repo_freshness(wb("cp2.json", json.dumps({"m2_facts": [f_miss_fp]})), nogit2), "missing file_path")
        f_bad_prov = _make_valid_repo_fact(head2, sha2, lifecycle_status="candidate", provenance="bad", verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []}, expires_at=None)
        expect_exc("R10-HARDEN-P205-NONDICT-PROV", FreshnessError, lambda: verify_repo_freshness(wb("prov1.json", json.dumps({"m2_facts": [f_bad_prov]})), nogit2), "malformed provenance")
        f_bad_srefs = _make_valid_repo_fact(head2, sha2, lifecycle_status="candidate", provenance={"m0_source_refs": "bad"}, verification={"method": "none", "verified_at": None, "evidence_ref": None, "repo_head": None, "watched_file_hashes": []}, expires_at=None)
        expect_exc("R10-HARDEN-P205-NONLIST-SREFS", FreshnessError, lambda: verify_repo_freshness(wb("prov2.json", json.dumps({"m2_facts": [f_bad_srefs]})), nogit2), "must be list")

    # P2-03: Stage 2 rejects non-none method with null expires_at / wrong method on other inactive states
    for st in ("historically_valid", "stale", "unverified", "needs_human_review"):
        b_in = copy.deepcopy(base)
        b_in["m2_facts"][2]["lifecycle_status"] = st
        b_in["m2_facts"][2]["verification"] = {"method": "live_env_probe", "verified_at": "2026-12-10T12:00:00Z", "evidence_ref": None, "repo_head": None, "watched_file_hashes": []}
        b_in["m2_facts"][2]["expires_at"] = None
        expect_exc(f"R10-HARDEN-P203-INACTIVE-{st}", ValidationError, lambda b=b_in: validate_conformance(b, schemas))

    # P2-04: standalone audit_candidate method=none rejects malformed non-null evidence_ref / repo_head
    c_bad_ev = make_cand(method="none", verified_at=None, evidence_ref="  \x00bad  ", repo_head=None, watched_file_hashes=[])
    c_bad_ev["expires_at"] = None
    expect_exc("R10-HARDEN-P204-NONE-BAD-EVREF", ExpiryError, lambda: verify_fact_expiry(c_bad_ev, now, "audit_candidate"), "invalid evidence_ref")
    c_bad_rh = make_cand(method="none", verified_at=None, evidence_ref=None, repo_head="NOT_HEX", watched_file_hashes=[])
    c_bad_rh["expires_at"] = None
    expect_exc("R10-HARDEN-P204-NONE-BAD-HEAD", ExpiryError, lambda: verify_fact_expiry(c_bad_rh, now, "audit_candidate"), "malformed repo_head")

    # P3-01 & P3-02: audit_schema rejects NaN/Inf in const/enum; validate applies minimum to floats & NaN
    expect_exc("R10-HARDEN-P301-AUDIT-CONST-NAN", ValidationError, lambda: audit_schema({"const": float("nan")}), "non-finite float")
    expect_exc("R10-HARDEN-P301-AUDIT-ENUM-NAN", ValidationError, lambda: audit_schema({"enum": [float("nan"), float("nan")]}), "non-finite float")
    expect_exc("R10-HARDEN-P302-MIN-FLOAT", ValidationError, lambda: validate(0.5, {"minimum": 1}), "minimum")
    expect_exc("R10-HARDEN-P302-MIN-NAN", ValidationError, lambda: validate(float("nan"), {"minimum": 1}), "non-finite float")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"r10 regression tests: {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
