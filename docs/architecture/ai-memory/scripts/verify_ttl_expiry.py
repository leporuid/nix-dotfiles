#!/usr/bin/env python3
"""Isolated Retrieval / Audit-Candidate / Promotion TTL-expiry verifier for AI Memory Architecture."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Reuse the single normative RFC 3339 and TTL/eligibility contract from validate_spec.py (no drift).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_spec import evaluate_ttl_eligibility, parse_rfc3339  # noqa: E402


class ExpiryError(Exception):
    pass


def fail(msg: str) -> None:
    raise ExpiryError(msg)


def parse_utc_timestamp(raw: Any, field: str) -> datetime:
    if not isinstance(raw, str) or not raw.strip():
        fail(f"missing or non-string {field}")
    try:
        dt = parse_rfc3339(raw)
    except ValueError as e:
        if "missing timezone" in str(e):
            fail(f"missing timezone in {field}: {raw!r}")
        fail(f"invalid RFC 3339 {field}: {e}")
    if dt.tzinfo is None or dt.utcoffset() is None:
        fail(f"missing timezone in {field}: {raw!r}")
    return dt.astimezone(timezone.utc)


def verify_fact_expiry(fact: dict[str, Any], now_utc: datetime, purpose: str = "retrieval") -> dict[str, Any]:
    if not isinstance(now_utc, datetime):
        fail(f"now_utc must be a timezone-aware datetime, got {type(now_utc).__name__}")
    if now_utc.tzinfo is None or now_utc.utcoffset() is None:
        fail("now_utc must be timezone-aware")
    if not isinstance(fact, dict):
        fail(f"fact must be a dict, got {type(fact).__name__}")
    try:
        return evaluate_ttl_eligibility(fact, now_utc, purpose=purpose, fail_fn=fail)
    except RecursionError as e:
        fail(f"malformed input rejected: RecursionError: {e}")


def run_self_tests() -> int:
    now = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)
    base_fact = {
        "fact_id": "m2-0001-0001",
        "lifecycle_status": "verified_current",
        "ttl_days": 10,
        "expires_at": "2026-12-20T12:00:00Z",
        "historical_validity": "confirmed_historical",
        "scope": "repo:test",
        "verification": {
            "method": "git_head_check",
            "evidence_ref": "ev-test",
            "verified_at": "2026-12-10T12:00:00Z",
            "repo_head": "0" * 40,
            "watched_file_hashes": [{"path": "AGENTS.md", "sha256": "a" * 64}],
        },
    }

    passed = 0
    total = 0

    def expect_pass(name: str, fact: dict[str, Any]) -> None:
        nonlocal passed, total
        total += 1
        res = verify_fact_expiry(fact, now)
        assert res["status"] == "VALID"
        print(f"{name}: PASS")
        passed += 1

    def expect_fail(name: str, fact: dict[str, Any], substr: str) -> None:
        nonlocal passed, total
        total += 1
        try:
            verify_fact_expiry(fact, now)
            print(f"{name}: FAIL (NOT REJECTED)")
        except ExpiryError as e:
            if substr in str(e):
                print(f"{name}: PASS ({e})")
                passed += 1
            else:
                print(f"{name}: FAIL (unexpected: {e})")

    # 1. Fresh fact within TTL
    expect_pass("TTL-01 fresh_within_ttl", copy.deepcopy(base_fact))

    # 2. Fact exactly at expiry boundary (2026-12-09T12:00:00Z + 10d == 2026-12-19T12:00:00Z)
    f2 = copy.deepcopy(base_fact)
    f2["verification"]["verified_at"] = "2026-12-09T12:00:00Z"
    f2["expires_at"] = "2026-12-19T12:00:00Z"
    expect_fail("TTL-02 exact_expiry_boundary_expired", f2, "==")

    # 3. Fact past expiry boundary (1 second past)
    f3 = copy.deepcopy(base_fact)
    f3["verification"]["verified_at"] = "2026-12-09T11:59:59Z"
    f3["expires_at"] = "2026-12-19T11:59:59Z"
    expect_fail("TTL-03 past_expiry_boundary", f3, "expired fact")

    # 4. Future verified_at timestamp
    f4 = copy.deepcopy(base_fact)
    f4["verification"]["verified_at"] = "2026-12-20T00:00:00Z"
    expect_fail("TTL-04 future_verified_at", f4, "future verified_at")

    # 5. Missing timezone
    f5 = copy.deepcopy(base_fact)
    f5["verification"]["verified_at"] = "2026-12-10T12:00:00"
    expect_fail("TTL-05 missing_timezone", f5, "missing timezone")

    # 6. Invalid timestamp
    f6 = copy.deepcopy(base_fact)
    f6["verification"]["verified_at"] = "not-a-timestamp"
    expect_fail("TTL-06 invalid_timestamp", f6, "invalid RFC 3339")

    # 7. Expired verified_current
    f7 = copy.deepcopy(base_fact)
    f7["lifecycle_status"] = "verified_current"
    f7["verification"]["verified_at"] = "2026-12-01T00:00:00Z"
    f7["expires_at"] = "2026-12-11T00:00:00Z"
    expect_fail("TTL-07 expired_verified_current", f7, "status=verified_current")

    # 8. Expired promoted_to_control_plane
    f8 = copy.deepcopy(base_fact)
    f8["lifecycle_status"] = "promoted_to_control_plane"
    f8["verification"]["verified_at"] = "2026-12-01T00:00:00Z"
    f8["expires_at"] = "2026-12-11T00:00:00Z"
    expect_fail("TTL-08 expired_promoted", f8, "status=promoted_to_control_plane")

    # 9. Legal TTL with missing repo_head
    f9 = copy.deepcopy(base_fact)
    f9["verification"]["repo_head"] = None
    expect_fail("TTL-09 missing_repo_head", f9, "missing repo_head")

    # 10. Legal TTL with empty watched_file_hashes
    f10 = copy.deepcopy(base_fact)
    f10["verification"]["watched_file_hashes"] = []
    expect_fail("TTL-10 empty_watched_file_hashes", f10, "empty watched_file_hashes")

    # 11. Zero TTL rejected (AUD-01)
    f11 = copy.deepcopy(base_fact)
    f11["ttl_days"] = 0
    expect_fail("TTL-11 zero_ttl", f11, "invalid ttl_days")

    # R-03 strict RFC 3339 bypass regressions (same profile as validate_spec.py)
    for tname, val in [
        ("TTL-12 comma_decimal", "2026-12-10T12:00:00,5Z"),
        ("TTL-13 compact_offset", "2026-12-10T12:00:00+0800"),
        ("TTL-14 hour_only_offset", "2026-12-10T12:00:00+08"),
        ("TTL-15 seconds_offset", "2026-12-10T12:00:00+08:00:00"),
        ("TTL-16 invalid_calendar", "2026-02-30T12:00:00Z"),
    ]:
        fx = copy.deepcopy(base_fact)
        fx["verification"]["verified_at"] = val
        expect_fail(tname, fx, "invalid RFC 3339")

    for tname, val in [
        ("TTL-17 positive_offset", "2026-12-10T20:00:00+08:00"),
        ("TTL-18 negative_offset", "2026-12-10T07:00:00-05:00"),
        ("TTL-19 fractional_seconds", "2026-12-10T12:00:00.250Z"),
    ]:
        fx = copy.deepcopy(base_fact)
        fx["verification"]["verified_at"] = val
        fx["expires_at"] = "2026-12-20T12:00:00.250Z" if "fractional" in tname else "2026-12-20T12:00:00Z"
        expect_pass(tname, fx)

    for nm, mut in [
        ("TTL-20 missing_expires_at", lambda f: f.pop("expires_at")),
        ("TTL-21 null_expires_at", lambda f: f.update(expires_at=None)),
    ]:
        fx = copy.deepcopy(base_fact)
        mut(fx)
        expect_fail(nm, fx, "missing expires_at")

    print(f"ttl expiry tests: {passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(run_self_tests())
