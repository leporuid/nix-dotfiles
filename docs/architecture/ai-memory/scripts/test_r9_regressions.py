#!/usr/bin/env python3
"""Comprehensive v2.2-r9 regression suite covering Policy A, R8-P1-01..07, R8-P2-01..07, and RT-01..08."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_spec import (  # noqa: E402
    ValidationError,
    audit_schema,
    evaluate_ttl_eligibility,
    load_schemas,
    require_full_conformance,
    require_ttl_eligibility,
    validate_conformance,
    validate_safe_relpath,
    validate_structure,
)
from verify_format_profile import make_conforming_validator, structural_errors  # noqa: E402
from verify_ttl_expiry import ExpiryError, verify_fact_expiry  # noqa: E402


def main() -> int:
    schemas = load_schemas(ROOT)
    base = json.loads((ROOT / "fixtures/valid-spec-bundle.json").read_text(encoding="utf-8"))
    prod = json.loads((ROOT / "fixtures/synthetic-production-shaped-bundle.json").read_text(encoding="utf-8"))
    now = datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc)
    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"{name}: {'PASS' if ok else 'FAIL'} {detail[:160]}")
        results.append(ok)

    def expect_val_err(name: str, fn: Callable[[], Any], substr: str = "") -> None:
        try:
            fn()
            check(name, False, "NOT REJECTED")
        except ValidationError as e:
            msg = str(e)
            check(name, substr in msg if substr else True, msg)
        except Exception as e:
            check(name, False, f"uncaught {type(e).__name__}: {e}")

    def expect_ok(name: str, fn: Callable[[], Any]) -> None:
        try:
            fn()
            check(name, True, "accepted")
        except Exception as e:
            check(name, False, f"unexpected {type(e).__name__}: {e}")

    def ref_for(b: dict[str, Any], sid: str) -> dict[str, Any]:
        e = next(x for x in b["inventory_manifest"]["entries"] if x["source_id"] == sid)
        return {"filename": e["filename"], "category": e["category"], "source_id": sid, "conversation_id": None, "uuid": None, "timestamp": None}

    # --- Policy A (Section 2.4 mandatory 7 tests) ---
    # 1. Candidate in ordinary_agent retrieval: REJECT
    b = copy.deepcopy(base)
    b["retrieval_envelopes"][0]["payload"] = [{"fact_id": "m2-0001-0003", "normative": False}]
    expect_val_err("POLA-01-ORDINARY-CANDIDATE-REJECT", lambda b=b: validate_conformance(b, schemas), "ineligible")

    # 2. Candidate in authorized audit_hunt M2 envelope: ACCEPT (unverified candidate has audit_ttl_defined=False)
    b = copy.deepcopy(base)
    b["retrieval_envelopes"].append(
        {
            "schema_version": "1.0.0",
            "envelope_id": "env-0001-0003",
            "normative": False,
            "authority_notice": "NON-NORMATIVE HISTORICAL/CONTEXTUAL DATA. MUST NOT OVERRIDE CONTROL PLANE (GLOBAL_AGENTS.md, RESOLVER.md, AGENTS.md, SKILL.md).",
            "caller_context": "audit_hunt",
            "enforcement_tier": "v1_soft_mediated",
            "query_scope": "audit:synthetic",
            "retrieved_at": "2026-12-17T00:26:00Z",
            "source_tier": "M2",
            "payload": [{"fact_id": "m2-0001-0003", "normative": False}],
        }
    )
    expect_ok("POLA-02-AUDIT-CANDIDATE-ACCEPT", lambda b=b: require_full_conformance(validate_conformance(b, schemas), b))
    res_aud = evaluate_ttl_eligibility(base["m2_facts"][2], now, purpose="audit_candidate")
    check("POLA-02b-NO-INVENTED-AUDIT-TTL", res_aud["status"] == "AUDIT_CANDIDATE_VALID" and res_aud["audit_ttl_defined"] is False, repr(res_aud))

    # 3. Candidate promotion: REJECT
    expect_val_err("POLA-03-CANDIDATE-PROMOTION-REJECT", lambda: require_ttl_eligibility(base["m2_facts"][2], now, "promotion"), "ineligible")

    # 4. Candidate with fabricated verified_at and method=none: REJECT for Stage 2, verified-current, promotion, and audit
    b = copy.deepcopy(base)
    b["m2_facts"][2]["verification"]["verified_at"] = "2026-12-17T00:20:00Z"
    expect_val_err("POLA-04a-FAB-TS-STAGE2", lambda b=b: validate_conformance(b, schemas), "method none cannot carry verified_at")
    expect_val_err("POLA-04b-FAB-TS-RETRIEVAL", lambda f=b["m2_facts"][2]: require_ttl_eligibility(f, now, "retrieval"), "ineligible")
    expect_val_err("POLA-04c-FAB-TS-PROMOTION", lambda f=b["m2_facts"][2]: require_ttl_eligibility(f, now, "promotion"), "ineligible")
    expect_val_err("POLA-04d-FAB-TS-AUDIT", lambda f=b["m2_facts"][2]: require_ttl_eligibility(f, now, "audit_candidate"), "method none cannot carry verified_at")

    # 5. Candidate with invalid provenance: REJECT
    b = copy.deepcopy(base)
    b["m2_facts"][2]["provenance"]["m0_source_refs"][0]["filename"] = "wrong.json"
    expect_val_err("POLA-05-CANDIDATE-BAD-PROVENANCE", lambda b=b: validate_conformance(b, schemas), "provenance metadata mismatch")

    # 6. Candidate with quarantined source without approved exception: REJECT
    b = copy.deepcopy(base)
    b["m2_facts"][2]["provenance"]["m0_source_refs"] = [ref_for(b, "src-0007")]
    expect_val_err("POLA-06-CANDIDATE-QUARANTINED", lambda b=b: validate_conformance(b, schemas), "M2 eligibility rejected")

    # 7. Candidate with explicit expired verification+expires_at under audit_candidate: REJECT
    f_exp_cand = copy.deepcopy(base["m2_facts"][0])
    f_exp_cand["lifecycle_status"] = "candidate"
    expect_val_err(
        "POLA-07-CANDIDATE-EXPIRED-AUDIT",
        lambda f=f_exp_cand: require_ttl_eligibility(f, datetime(2028, 1, 1, tzinfo=timezone.utc), "audit_candidate"),
        "expired fact",
    )

    # --- R8-P1-03: Stage 2 expires_at & ordinary_agent retrieval filtering ---
    for label, exp in [("null", None), ("far_future", "2099-12-31T23:59:59Z"), ("before_verified", "2020-01-01T00:00:00Z")]:
        b = copy.deepcopy(base)
        b["m2_facts"][0]["expires_at"] = exp
        expect_val_err(f"P103-STAGE2-EXPIRES-{label}", lambda b=b: validate_conformance(b, schemas), "expires_at")
    b = copy.deepcopy(base)
    del b["m2_facts"][0]["expires_at"]
    expect_val_err("P103-STAGE2-EXPIRES-missing", lambda b=b: validate_conformance(b, schemas), "missing required expires_at")
    b = copy.deepcopy(base)
    b["m2_facts"][2]["expires_at"] = "2027-03-17T00:20:00Z"
    expect_val_err("P103-STAGE2-UNGROUNDED-EXPIRES", lambda b=b: validate_conformance(b, schemas), "expires_at present without verified_at")

    for st in ["tombstoned", "superseded", "stale", "unverified", "needs_human_review", "candidate"]:
        b = copy.deepcopy(base)
        f = b["m2_facts"][0]
        f["lifecycle_status"] = st
        if st == "tombstoned":
            f["tombstone"] = {"deleted_at": "2026-12-17T00:00:00Z", "reason": "x", "human_approval_id": "APPR-TB-1"}
        if st == "superseded":
            f["superseded_by"] = "m2-0001-0002"
        expect_val_err(f"P103-ORDINARY-ENV-{st}", lambda b=b: validate_conformance(b, schemas), "ineligible")

    b = copy.deepcopy(base)
    b["retrieval_envelopes"][0]["retrieved_at"] = b["m2_facts"][0]["expires_at"]
    expect_val_err("P103-ORDINARY-ENV-EXPIRED-EQ", lambda b=b: validate_conformance(b, schemas), "expired fact")

    b = copy.deepcopy(base)
    b["retrieval_envelopes"][0]["query_scope"] = "project:other"
    expect_val_err("P103-ORDINARY-ENV-CROSS-SCOPE", lambda b=b: validate_conformance(b, schemas), "retrieval scope mismatch")

    # --- R8-P1-04: Terminal newline & visual ID collision across ALL ID/hash fields ---
    id_mutations: list[tuple[str, Callable[[dict[str, Any], str], Any], str]] = [
        ("fact_id", lambda b, s: b["m2_facts"][0].update(fact_id="m2-0001-0001" + s), "m2-0001-0001"),
        ("record_id", lambda b, s: b["m1_episodes"][0].update(record_id="m1-0001-0001" + s), "m1-0001-0001"),
        ("envelope_id", lambda b, s: b["retrieval_envelopes"][0].update(envelope_id="env-0001-0001" + s), "env-0001-0001"),
        ("inventory_id", lambda b, s: b["inventory_manifest"].update(inventory_id="inv-0001-0001" + s), "inv-0001-0001"),
        ("m0_generation_id", lambda b, s: b["m0_generation_manifests"][0].update(m0_generation_id="m0-gen-0001" + s), "m0-gen-0001"),
        ("derivation_version", lambda b, s: b["inventory_manifest"].update(derivation_version="v1.0.0" + s), "v1.0.0"),
        ("ruleset_hash", lambda b, s: b["inventory_manifest"]["entries"][0]["detection_method"].update(ruleset_hash=("a" * 64) + s), "a" * 64),
        ("deletion_request_id", lambda b, s: b["inventory_manifest"]["entries"][9].update(deletion_request_id="del-req-0001" + s), "del-req-0001"),
        ("m0a_location_id", lambda b, s: b["m0_generation_manifests"][0].update(m0a_location_id="local-cold-vault-20261216" + s), "vault"),
        ("m0a_sha256", lambda b, s: b["m0_generation_manifests"][1]["files"][0].update(m0a_sha256=("1" * 64) + s), "1" * 64),
        ("repo_head", lambda b, s: b["m2_facts"][0]["verification"].update(repo_head=("0" * 39 + "1") + s), "0" * 39 + "1"),
        ("watched_sha256", lambda b, s: b["m2_facts"][0]["verification"]["watched_file_hashes"][0].update(sha256=("b" * 64) + s), "b" * 64),
        ("source_id", lambda b, s: b["inventory_manifest"]["entries"][0].update(source_id="src-0001" + s), "src-0001"),
        ("conversation_id", lambda b, s: b["m1_episodes"][0]["m0_source_refs"][0].update(conversation_id="conv-src-0001" + s), "conv"),
        ("uuid", lambda b, s: b["m1_episodes"][0]["m0_source_refs"][1].update(uuid="uuid-src-0002" + s), "uuid"),
    ]
    for field, mut, _base_v in id_mutations:
        for sname, sfx in [("LF", "\n"), ("CR", "\r"), ("CRLF", "\r\n"), ("TAB", "\t"), ("NUL", "\x00")]:
            b = copy.deepcopy(base)
            mut(b, sfx)
            expect_val_err(f"P104-{field}-{sname}", lambda b=b: validate_conformance(b, schemas))

    # Visually identical ID collision test (Schema AND Stage 2)
    b_col = copy.deepcopy(base)
    dup_fact = copy.deepcopy(b_col["m2_facts"][0])
    dup_fact["fact_id"] = "m2-0001-0001\n"
    b_col["m2_facts"].append(dup_fact)
    s1_errs = structural_errors(schemas["m2-fact.schema.json"], dup_fact)
    check("P104-VISUAL-ID-COLLISION-SCHEMA", bool(s1_errs), str(s1_errs)[:120])
    expect_val_err("P104-VISUAL-ID-COLLISION-STAGE2", lambda b=b_col: validate_conformance(b, schemas))

    # --- R8-P1-05: Approval ID anti-aliasing & cross-action uniqueness ---
    b = copy.deepcopy(base)
    b["m1_episodes"][1]["sanitized_exception"]["human_approval_id"] = " APPR-20261217-01 "
    expect_val_err("P105-PADDED-APPROVAL-STAGE2", lambda b=b: validate_conformance(b, schemas))
    s1_appr = structural_errors(schemas["m1-episode.schema.json"], b["m1_episodes"][1])
    check("P105-PADDED-APPROVAL-SCHEMA", bool(s1_appr), str(s1_appr)[:120])

    # Cross-action reuse: sanitized_exception vs control_plane_link
    b = copy.deepcopy(base)
    b["m2_facts"][1]["control_plane_link"]["human_approval_id"] = "APPR-20261217-01"
    expect_val_err("P105-CROSS-ACTION-EXC-LINK", lambda b=b: validate_conformance(b, schemas), "approval ID reuse")

    # Cross-action reuse: control_plane_link vs tombstone
    b = copy.deepcopy(base)
    b["m2_facts"][2]["lifecycle_status"] = "tombstoned"
    b["m2_facts"][2]["tombstone"] = {"deleted_at": "2026-12-17T00:00:00Z", "reason": "dup", "human_approval_id": "APPR-20261217-02"}
    expect_val_err("P105-CROSS-ACTION-LINK-TOMBSTONE", lambda b=b: validate_conformance(b, schemas), "approval ID reuse")

    # --- R8-P1-07: Universal path safety across ALL lifecycle states and ALL path fields ---
    bad_paths = [
        ("abs", "/etc/passwd"),
        ("dotdot", "../escape"),
        ("backslash", r"..\..\etc\passwd"),
        ("win_drive_bs", r"C:\Windows\win.ini"),
        ("win_drive_fs", "C:/Windows/win.ini"),
        ("nul", "AGENTS\x00.md"),
        ("lf", "AGENTS.md\n"),
        ("padded", " AGENTS.md "),
        ("zwsp", "AGENTS\u200b.md"),
    ]
    for pname, bp in bad_paths:
        w_exp = "unsafe watched path syntax" if pname == "dotdot" else "pattern mismatch"
        c_exp = "unsafe path syntax" if pname == "dotdot" else "oneOf must match exactly one"
        m_exp = "unsafe path syntax" if pname == "dotdot" else "pattern mismatch"
        b = copy.deepcopy(base)
        b["m2_facts"][2]["verification"]["watched_file_hashes"] = [{"path": bp, "sha256": "c" * 64}]
        expect_val_err(f"P107-CANDIDATE-WATCHED-{pname}", lambda b=b: validate_conformance(b, schemas), w_exp)
        b = copy.deepcopy(base)
        b["m2_facts"][1]["control_plane_link"]["file_path"] = bp
        expect_val_err(f"P107-CPLINK-{pname}", lambda b=b: validate_conformance(b, schemas), c_exp)
        b = copy.deepcopy(base)
        b["m0_generation_manifests"][0]["files"][0]["filename"] = bp
        expect_val_err(f"P107-M0-FILENAME-{pname}", lambda b=b: validate_conformance(b, schemas), m_exp)
        expect_val_err(f"P107-STAGE2-DIRECT-{pname}", lambda bp=bp: validate_safe_relpath(bp, "watched path"), "unsafe watched path syntax")

    # --- R8-P2-01: Non-synthetic bundle sealed manifest requires mechanical_count ---
    b_prod = copy.deepcopy(prod)
    b_prod["m0_generation_manifests"][0]["files"][0]["record_count_basis"] = "prior_unverified_claim"
    expect_val_err("P201-NONSYNTH-SEALED-PRIOR-CLAIM", lambda b=b_prod: validate_conformance(b, schemas), "mechanical_count")
    expect_ok("P201-NONSYNTH-SEALED-MECHANICAL-OK", lambda b=prod: require_full_conformance(validate_conformance(b, schemas), b))

    # --- R8-P2-02 (STOP-01/02/03): Fail-closed preservation ---
    b = copy.deepcopy(base)
    b["m0_generation_manifests"][1]["m0a_m0b_relationship"] = "diverged"
    expect_val_err("P202-SEALED-DIVERGED-FAIL-CLOSED", lambda b=b: validate_conformance(b, schemas))
    b = copy.deepcopy(base)
    b["m0_generation_manifests"][1]["files"][0]["verification_status"] = "checksum_mismatch"
    expect_val_err("P202-SEALED-CHECKSUM-MISMATCH-FAIL-CLOSED", lambda b=b: validate_conformance(b, schemas))
    b = copy.deepcopy(base)
    b["m0_generation_manifests"][1]["parent_generation_id"] = "m0-gen-0001"
    expect_val_err("P202-NO-INVENTED-PARENT-GEN-ID", lambda b=b: validate_conformance(b, schemas), "additional property")
    b = copy.deepcopy(base)
    b["m0_generation_manifests"][1]["immutability_state"] = "purged_generation"
    expect_val_err("P202-NO-PURGED-GEN", lambda b=b: validate_conformance(b, schemas), "enum mismatch")

    # --- R8-P2-03 (bounded + STOP-04) ---
    b = copy.deepcopy(base)
    b["m2_facts"][2].update(historical_validity="unconfirmed_claim", lifecycle_status="historically_valid")
    expect_val_err("P203-UNCONFIRMED-HISTORICALLY-VALID", lambda b=b: validate_conformance(b, schemas), "historical/lifecycle incompatibility")
    b = copy.deepcopy(base)
    b["m2_facts"][2].update(lifecycle_status="tombstoned", tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "x", "human_approval_id": "APPR-TB-2"})
    b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-0001-0003")
    expect_val_err("P203-SUPERSEDED-BY-TOMBSTONED", lambda b=b: validate_conformance(b, schemas), "tombstoned target")
    b = copy.deepcopy(base)
    b["m2_facts"][2].update(historical_validity="refuted_historical", lifecycle_status="unverified")
    b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-0001-0003")
    expect_val_err("P203-SUPERSEDED-BY-REFUTED", lambda b=b: validate_conformance(b, schemas), "refuted_historical target")
    b = copy.deepcopy(base)
    b["m2_facts"][1].update(lifecycle_status="tombstoned", tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "x", "human_approval_id": "APPR-TB-3"})
    expect_val_err("P203-STOP04-TOMBSTONED-WITH-PROMOTED-LINK", lambda b=b: validate_conformance(b, schemas), "promoted_active link/lifecycle inconsistency")

    # --- R8-P2-04: RecursionError, schema audit bypass, dup required/type, int title/$id ---
    deep: Any = "leaf"
    for _ in range(1500):
        deep = {"a": deep}
    deep_schema: Any = {"type": "string"}
    for _ in range(1500):
        deep_schema = {"type": "object", "properties": {"a": deep_schema}}
    expect_val_err("P204-DEEP-RECURSION-CONFORMANCE", lambda d=deep: validate_conformance(d, schemas), "missing required bundle_version")
    expect_val_err("P204-DEEP-RECURSION-REQUIRE-GATE", lambda d=deep: require_full_conformance(validate_conformance(copy.deepcopy(base), schemas), d), "recursion")
    expect_val_err("P204-DEEP-RECURSION-AUDIT-SCHEMA", lambda ds=deep_schema: audit_schema(ds), "recursion")
    expect_val_err("P204-DEEP-RECURSION-VALIDATE-DIRECT", lambda d=deep, ds=deep_schema: __import__("validate_spec").validate(d, ds), "RecursionError")
    bad_schemas = copy.deepcopy(schemas)
    bad_schemas["m1-episode.schema.json"]["properties"]["summary"]["allOf"] = [{"type": "string"}]
    expect_val_err("P204-BYPASS-LOAD-SCHEMAS-ALLOF", lambda s=bad_schemas: validate_conformance(copy.deepcopy(base), s), "unsupported schema keyword")
    expect_val_err("P204-DUP-REQUIRED", lambda: audit_schema({"type": "object", "required": ["a", "a"]}), "duplicate")
    expect_val_err("P204-DUP-TYPE", lambda: audit_schema({"type": ["string", "string"]}), "duplicate")
    expect_val_err("P204-INT-TITLE", lambda: audit_schema({"title": 123, "type": "string"}), "malformed title")
    expect_val_err("P204-INT-ID", lambda: audit_schema({"$id": 123, "type": "string"}), "malformed $id")
    try:
        verify_fact_expiry("bad", now)  # type: ignore[arg-type]
        check("P204-EXPIRY-NON-DICT", False, "NOT REJECTED")
    except ExpiryError as e:
        check("P204-EXPIRY-NON-DICT", "dict" in str(e), str(e))
    try:
        verify_fact_expiry(base["m2_facts"][0], "not-a-datetime")  # type: ignore[arg-type]
        check("P204-EXPIRY-NON-DATETIME", False, "NOT REJECTED")
    except ExpiryError as e:
        check("P204-EXPIRY-NON-DATETIME", "datetime" in str(e), str(e))

    # --- R8-P2-06: Inventory/M0 category mismatch, quarantined null class, dup flags, blank text ---
    b = copy.deepcopy(base)
    b["inventory_manifest"]["entries"][0]["category"] = "wrong_category"
    expect_val_err("P206-INV-M0-CAT-MISMATCH", lambda b=b: validate_conformance(b, schemas), "category mismatch")
    b = copy.deepcopy(base)
    b["inventory_manifest"]["entries"][6]["coarse_classification"] = None
    expect_val_err("P206-QUARANTINED-NULL-CLASS", lambda b=b: validate_conformance(b, schemas), "coarse_classification")
    b = copy.deepcopy(base)
    b["m1_episodes"][0]["untrusted_content_flags"] = ["contains_tool_output", "contains_tool_output"]
    expect_val_err("P206-DUP-UNTRUSTED-FLAGS", lambda b=b: validate_conformance(b, schemas), "duplicate untrusted_content_flags")
    for fname, mut in [
        ("statement_ws", lambda b: b["m2_facts"][0].update(statement="   ")),
        ("statement_zwsp", lambda b: b["m2_facts"][0].update(statement="\u200b\u200c")),
        ("summary_ws", lambda b: b["m1_episodes"][0].update(summary="   ")),
        ("cplink_file_ws", lambda b: b["m2_facts"][1]["control_plane_link"].update(file_path="   ")),
        ("cplink_rule_ws", lambda b: b["m2_facts"][1]["control_plane_link"].update(rule_id="   ")),
        ("tombstone_reason_ws", lambda b: b["m2_facts"][2].update(lifecycle_status="tombstoned", tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "   ", "human_approval_id": "APPR-TB-9"})),
    ]:
        b = copy.deepcopy(base)
        mut(b)
        expect_val_err(f"P206-BLANK-{fname}", lambda b=b: validate_conformance(b, schemas))
    b = copy.deepcopy(base)
    b["m2_facts"][0]["statement"] = "合法的繁體中文歷史事實陳述（非規範性）。"
    b["m1_episodes"][0]["summary"] = "合法的繁體中文衍生紀錄摘要。"
    expect_ok("P206-VALID-UNICODE-PROSE", lambda b=b: require_full_conformance(validate_conformance(b, schemas), b))

    # --- R8-P2-07: Explicit test of 6 divergence chars + 5 invisible format chars ---
    for cp in [0x001C, 0x001D, 0x001E, 0x001F, 0x0085, 0xFEFF, 0x200B, 0x200C, 0x200D, 0x2060, 0x180E]:
        ch = chr(cp)
        b = copy.deepcopy(base)
        b["m2_facts"][0]["verification"]["evidence_ref"] = f"ev{ch}1"
        expect_val_err(f"P207-EVREF-U{cp:04X}", lambda b=b: validate_conformance(b, schemas))
        expect_val_err(f"P207-GATE-U{cp:04X}", lambda f=b["m2_facts"][0]: require_ttl_eligibility(f, now, "retrieval"), "evidence_ref")

    # Sanity check: validate_structure rejects Stage 2 bypass only after full gate & still audits schema
    expect_val_err("P204-STAGE1-AUDITS-SCHEMA", lambda s=bad_schemas: validate_structure(copy.deepcopy(base), s), "unsupported schema keyword")

    # Verify make_conforming_validator works cleanly with all 6 schemas
    for name, schema in schemas.items():
        expect_ok(f"SCHEMA-FACTORY-{name}", lambda s=schema: make_conforming_validator(s))

    # Also verify timestamp arithmetic preserves microsecond truncation consistently (RT-08)
    ts_hi = "2026-12-17T00:20:00.123456789Z"
    b = copy.deepcopy(base)
    b["m2_facts"][0]["verification"]["verified_at"] = ts_hi
    b["m2_facts"][0]["expires_at"] = (datetime(2026, 12, 17, 0, 20, 0, 123456, tzinfo=timezone.utc) + timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    expect_ok("RT08-MICROSECOND-EXPIRES-CONSISTENCY", lambda b=b: require_full_conformance(validate_conformance(b, schemas), b))

    print(f"r9 regressions: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
