#!/usr/bin/env python3
"""Adversarial TTL, scope, method, lifecycle, and Policy A tests for both verify_fact_expiry and require_ttl_eligibility."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_spec import ValidationError, require_ttl_eligibility  # noqa: E402
from verify_ttl_expiry import ExpiryError, verify_fact_expiry  # noqa: E402

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)


def fact(
    scope: str = "repo:x",
    method: str = "git_head_check",
    ev: Any = "ev-1",
    ttl: Any = 90,
    status: str = "verified_current",
    hv: str = "confirmed_historical",
) -> dict[str, Any]:
    va = datetime(2026, 12, 17, 0, 20, tzinfo=timezone.utc)
    days = ttl if isinstance(ttl, int) and not isinstance(ttl, bool) and ttl > 0 else 90
    return {
        "fact_id": "m2-0001-0001",
        "scope": scope,
        "lifecycle_status": status,
        "historical_validity": hv,
        "ttl_days": ttl,
        "expires_at": (va + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verification": {
            "method": method,
            "evidence_ref": ev,
            "verified_at": "2026-12-17T00:20:00Z",
            "repo_head": "a" * 40,
            "watched_file_hashes": [{"path": "AGENTS.md", "sha256": "b" * 64}],
        },
    }


def main() -> int:
    results: list[bool] = []

    def check_both(name: str, f: Any, ok: bool, substr: str = "", now: Any = NOW, purpose: str = "retrieval") -> None:
        e1 = ""
        try:
            verify_fact_expiry(f, now, purpose=purpose)
        except ExpiryError as e:
            e1 = str(e)
        e2 = ""
        try:
            require_ttl_eligibility(f, now, purpose)
        except ValidationError as e:
            e2 = str(e)
        g1 = ((e1 == "") == ok) and (ok or substr in e1)
        g2 = ((e2 == "") == ok) and (ok or substr in e2)
        good = g1 and g2
        detail = "" if good else f"expiry={e1!r} gate={e2!r}"
        print(f"{name}: {'PASS' if good else 'FAIL'} {detail[:180]}")
        results.append(good)

    # Repo / project method allowlist
    for m in [None, "live_env_probe", "human_attestation", "bogus"]:
        check_both(f"NEG-REPO-METHOD-{m}", fact(method=m), False, "repo fact requires git_head_check")
    f = fact()
    del f["verification"]["method"]
    check_both("NEG-REPO-METHOD-MISSING", f, False, "repo fact requires git_head_check")

    for scope in ["repo:x", "project:x"]:
        for ev in [None, "", "   ", "\t", "\n", " ev-1 ", "\ufeffev-1", "\u200b"]:
            check_both(f"NEG-{scope}-EVIDENCE-{ev!r}", fact(scope=scope, ev=ev), False, "missing evidence_ref")
        f = fact(scope=scope)
        del f["verification"]["evidence_ref"]
        check_both(f"NEG-{scope}-EVIDENCE-MISSING", f, False, "missing evidence_ref")
        check_both(f"POS-{scope}-EVIDENCE", fact(scope=scope), True)

    for m in [None, "live_env_probe", "human_attestation", "none"]:
        check_both(f"NEG-PROJECT-METHOD-{m}", fact(scope="project:x", method=m), False, "project fact requires git_head_check")
    check_both("POS-PROJECT-METHOD", fact(scope="project:x"), True)

    # Environment method allowlist & Git independence
    for m in ["live_env_probe", "human_attestation"]:
        fe = fact(scope="environment:x", method=m, ttl=90)
        fe["verification"]["repo_head"] = None
        fe["verification"]["watched_file_hashes"] = []
        check_both(f"POS-ENV-{m}", fe, True)
    check_both("NEG-ENV-GIT-METHOD", fact(scope="environment:x", method="git_head_check", ttl=90), False, "environment fact requires")

    # Scope TTL caps
    for scope, ttl, ok in [
        ("environment:x", 1, True),
        ("environment:x", 90, True),
        ("environment:x", 91, False),
        ("repo:x", 1, True),
        ("repo:x", 365, True),
        ("repo:x", 366, False),
        ("project:x", 1, True),
        ("project:x", 365, True),
        ("project:x", 366, False),
    ]:
        m = "live_env_probe" if scope.startswith("environment") else "git_head_check"
        check_both(f"TTL-{scope}-{ttl}", fact(scope=scope, method=m, ttl=ttl), ok, "" if ok else "exceeds")

    # Invalid TTL types
    for ttl in [0, -1, True, False, 1.5, "90", None]:
        check_both(f"NEG-TTL-TYPE-{ttl!r}", fact(ttl=ttl), False, "invalid ttl_days")

    # Missing/empty/unknown scopes (no silent repo:legacy fallback)
    for bad_scope in ["other:x", "repo:", "project:", "environment:", "repo", "repo:x\n", "", None]:
        check_both(f"NEG-BAD-SCOPE-{bad_scope!r}", fact(scope=bad_scope), False, "unsupported scope")
    f_noscope = fact()
    del f_noscope["scope"]
    check_both("NEG-MISSING-SCOPE", f_noscope, False, "unsupported scope")

    # Lifecycle & historical validity enforcement across BOTH entry points
    for st in ["candidate", "tombstoned", "superseded", "stale", "unverified", "needs_human_review"]:
        check_both(f"NEG-LIFECYCLE-{st}-RETRIEVAL", fact(status=st), False, "ineligible", purpose="retrieval")
    for hv in ["unconfirmed_claim", "refuted_historical", None, "bogus"]:
        check_both(f"NEG-HV-{hv}-RETRIEVAL", fact(hv=hv), False, "ineligible", purpose="retrieval")

    # Policy A: candidate audit vs retrieval vs promotion
    cand_unverified = fact(status="candidate", method="none", ev=None, ttl=90)
    cand_unverified["verification"].update(verified_at=None, repo_head=None, watched_file_hashes=[])
    cand_unverified["expires_at"] = None
    check_both("POS-CANDIDATE-AUDIT", cand_unverified, True, purpose="audit_candidate")
    check_both("NEG-CANDIDATE-ORDINARY-RETRIEVAL", cand_unverified, False, "ineligible", purpose="retrieval")
    check_both("NEG-CANDIDATE-PROMOTION", cand_unverified, False, "ineligible", purpose="promotion")

    cand_fab = copy.deepcopy(cand_unverified)
    cand_fab["verification"]["verified_at"] = "2026-12-17T00:20:00Z"
    check_both("NEG-CANDIDATE-FAB-TS-AUDIT", cand_fab, False, "method none cannot carry verified_at", purpose="audit_candidate")
    check_both("NEG-CANDIDATE-FAB-TS-RETRIEVAL", cand_fab, False, "ineligible", purpose="retrieval")
    check_both("NEG-CANDIDATE-FAB-TS-PROMOTION", cand_fab, False, "ineligible", purpose="promotion")

    # Exact expiry boundary uses '==' operator
    f_eq = fact(ttl=1)
    eq_now = datetime(2026, 12, 18, 0, 20, tzinfo=timezone.utc)
    check_both("NEG-EXACT-EXPIRY-EQ-OP", f_eq, False, "==", now=eq_now)

    # Malformed watched_file_hashes / repo_head / argument types
    f_bad_sha = fact()
    f_bad_sha["verification"]["watched_file_hashes"] = [{"path": "AGENTS.md", "sha256": "nope"}]
    check_both("NEG-BAD-WATCHED-SHA", f_bad_sha, False, "invalid sha256")
    f_bad_head = fact()
    f_bad_head["verification"]["repo_head"] = "xyz"
    check_both("NEG-BAD-REPO-HEAD", f_bad_head, False, "malformed repo_head")
    f_bslash = fact()
    f_bslash["verification"]["watched_file_hashes"] = [{"path": r"a\..\b", "sha256": "b" * 64}]
    check_both("NEG-BACKSLASH-WATCHED-PATH", f_bslash, False, "unsafe watched path syntax")

    check_both("NEG-NON-DICT-FACT", "not-a-dict", False, "must be")
    check_both("NEG-NON-DATETIME-NOW", fact(), False, "timezone-aware", now="2026-12-17T12:00:00Z")
    check_both("NEG-NAIVE-NOW", fact(), False, "timezone-aware", now=datetime(2026, 12, 17, 12))

    # verify_fact_expiry accepts non-dict/non-datetime without uncaught AttributeError
    print(f"ttl adversarial: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
