#!/usr/bin/env python3
"""R-03 conformance-profile verifier: Draft 2020-12 date-time format assertion + ECMA-262 '$' compensation.

Requires the third-party `jsonschema` package (Draft202012Validator). Exits
non-zero if it is unavailable; it never silently skips.

Profile rule: a consumer's Draft 2020-12 Stage 1 is conforming only when a
FormatChecker with an ACTIVE `date-time` checker bound to the strict RFC 3339
profile (`validate_spec.is_rfc3339`) is passed to the validator AND schema
auditing passes AND pattern matching enforces ECMA-262 end-of-string semantics.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import json
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_spec import (  # noqa: E402
    LIFECYCLE_CASES,
    LIFECYCLE_STATES,
    ValidationError,
    audit_schema,
    ecma_pattern_match,
    is_rfc3339,
    load_schemas,
    parse_rfc3339,
    validate_conformance,
)
from verify_ttl_expiry import ExpiryError, parse_utc_timestamp  # noqa: E402

try:
    from jsonschema import Draft202012Validator, FormatChecker
    from jsonschema.exceptions import ValidationError as JsonSchemaValidationError
    from jsonschema.validators import extend
except ImportError as e:  # explicit failure, no fallback
    print(f"FORMAT_PROFILE_FAIL: jsonschema not importable: {e}", file=sys.stderr)
    raise SystemExit(2)


class ProfileError(Exception):
    pass


def _ecma_pattern_validator(validator: Any, patrn: str, instance: Any, schema: Any) -> Any:
    del validator, schema
    if isinstance(instance, str) and not ecma_pattern_match(patrn, instance):
        yield JsonSchemaValidationError(f"{instance!r} does not match {patrn!r} (ECMA-262 semantics)")


_ConformingValidatorCls = extend(Draft202012Validator, {"pattern": _ecma_pattern_validator})


def conformance_format_checker() -> FormatChecker:
    fc = FormatChecker(formats=())
    fc.checks("date-time")(is_rfc3339)
    return fc


def require_active_datetime_checker(fc: FormatChecker | None) -> None:
    if fc is None:
        raise ProfileError("non-conforming: no FormatChecker (date-time is annotation-only)")
    entry = fc.checkers.get("date-time")
    if entry is None:
        raise ProfileError("non-conforming: FormatChecker has no registered date-time checker")
    if entry[0] is not is_rfc3339:
        raise ProfileError("non-conforming: date-time checker is not the strict RFC 3339 profile")
    if fc.conforms("2026-12-10T12:00:00", "date-time") or not fc.conforms("2026-12-10T12:00:00Z", "date-time"):
        raise ProfileError("non-conforming: date-time checker failed behavioural probe")


def make_conforming_validator(schema: dict[str, Any]) -> Any:
    """Single controlled factory: schema audit + Draft 2020-12 check_schema + strict RFC 3339
    date-time checker + ECMA-262 pattern compensation."""
    audit_schema(schema)
    Draft202012Validator.check_schema(schema)
    fc = conformance_format_checker()
    require_active_datetime_checker(fc)
    return _ConformingValidatorCls(schema, format_checker=fc)


def structural_errors(schema: dict[str, Any], inst: object, fc: FormatChecker | None = None) -> list[str]:
    if fc is None:
        v = make_conforming_validator(schema)
    else:
        require_active_datetime_checker(fc)
        audit_schema(schema)
        Draft202012Validator.check_schema(schema)
        v = _ConformingValidatorCls(schema, format_checker=fc)
    return [e.message for e in v.iter_errors(inst)]


REJECT = [
    "2026-12-10T12:00:00",
    "2026-12-10T12:00:00,5Z",
    "2026-12-10T12:00:00+0800",
    "2026-12-10T12:00:00+08",
    "2026-12-10T12:00:00+08:00:00",
    "not-a-timestamp",
    "2026-02-30T00:00:00Z",
    "2026-12-10T24:00:00Z",
    "2026-12-10T12:00:00+24:00",
]
ACCEPT = [
    "2026-12-10T12:00:00Z",
    "2026-12-10T20:00:00+08:00",
    "2026-12-10T07:00:00-05:00",
    "2026-12-10T12:00:00.123456Z",
]


def main() -> int:
    base = Path(__file__).resolve().parent.parent
    schemas = load_schemas(base)
    for name, s in schemas.items():
        Draft202012Validator.check_schema(s)
    bundle = json.loads((base / "fixtures" / "valid-spec-bundle.json").read_text(encoding="utf-8"))
    env_schema = schemas["retrieval-envelope.schema.json"]
    fact_schema = schemas["m2-fact.schema.json"]
    results: list[tuple[str, bool, str]] = []
    active = conformance_format_checker()

    # FMT-01: checker absent -> naive timestamp passes structurally, profile non-conforming
    env = copy.deepcopy(bundle["retrieval_envelopes"][0])
    env["retrieved_at"] = "2026-12-10T12:00:00"
    absent_errs = [e.message for e in Draft202012Validator(env_schema).iter_errors(env)]
    try:
        require_active_datetime_checker(None)
        prof = "NOT REJECTED"
    except ProfileError as e:
        prof = str(e)
    results.append(("FMT-01 checker_absent_non_conforming", not absent_errs and "non-conforming" in prof, f"schema errors={absent_errs}; profile={prof}"))

    # FMT-02: FormatChecker instance without date-time checker is non-conforming
    for label, fc in [("empty_formatchecker", FormatChecker(formats=())), ("default_formatchecker", FormatChecker())]:
        try:
            require_active_datetime_checker(fc)
            prof = "NOT REJECTED"
        except ProfileError as e:
            prof = str(e)
        results.append((f"FMT-02 {label}_non_conforming", "non-conforming" in prof, prof))

    # FMT-03: active strict checker passes profile gate
    try:
        require_active_datetime_checker(active)
        results.append(("FMT-03 active_checker_conforming", True, "conforming"))
    except ProfileError as e:
        results.append(("FMT-03 active_checker_conforming", False, str(e)))

    # FMT-04/05: strict RFC 3339 under Draft 2020-12 format assertion
    for val in REJECT:
        env = copy.deepcopy(bundle["retrieval_envelopes"][0])
        env["retrieved_at"] = val
        errs = structural_errors(env_schema, env, active)
        results.append((f"FMT-04 reject {val!r}", any("date-time" in m for m in errs), "; ".join(errs) or "NOT REJECTED"))
    for val in ACCEPT:
        env = copy.deepcopy(bundle["retrieval_envelopes"][0])
        env["retrieved_at"] = val
        errs = structural_errors(env_schema, env, active)
        results.append((f"FMT-05 accept {val!r}", not errs, "; ".join(errs) or "accepted"))

    # FMT-LC: all nine lifecycle states (Stage 1 structural only; null-in-freshness is Stage 2)
    for state in LIFECYCLE_STATES:
        for case, val in LIFECYCLE_CASES:
            fact = copy.deepcopy(bundle["m2_facts"][1])
            fact["lifecycle_status"] = state
            if val is KeyError:
                del fact["verification"]["verified_at"]
            else:
                fact["verification"]["verified_at"] = val
            errs = structural_errors(fact_schema, fact, active)
            if case in ("naive", "malformed"):
                ok = any("date-time" in m for m in errs)
            elif case == "missing":
                ok = any("verified_at" in m and "required" in m for m in errs)
            else:
                ok = not errs
            results.append((f"FMT-LC-{state}-{case}", ok, "; ".join(errs) or "accepted"))

    # F-01: non-ASCII Unicode decimal digits must be rejected at every layer.
    unicode_digit_cases = [
        ("ARABIC-INDIC", "\u0662\u0660\u0662\u0666-\u0661\u0662-\u0661\u0660T\u0661\u0662:\u0660\u0660:\u0660\u0660Z"),
        ("FULLWIDTH", "\uff12\uff10\uff12\uff16-\uff11\uff12-\uff11\uff10T\uff11\uff12:\uff10\uff10:\uff10\uff10Z"),
    ]
    assert unicode_digit_cases[0][1] == "٢٠٢٦-١٢-١٠T١٢:٠٠:٠٠Z"
    assert unicode_digit_cases[1][1] == "２０２６-１２-１０T１２:００:００Z"

    def raises(exc: type[Exception], fn: Any) -> tuple[bool, str]:
        try:
            fn()
        except exc as e:
            return True, str(e)
        return False, "NOT REJECTED"

    for label, val in unicode_digit_cases:
        ok, msg = raises(ValueError, lambda: parse_rfc3339(val))
        results.append((f"UNI-{label} parse_rfc3339", ok, msg))
        results.append((f"UNI-{label} is_rfc3339", is_rfc3339(val) is False, "rejected" if not is_rfc3339(val) else "NOT REJECTED"))
        env = copy.deepcopy(bundle["retrieval_envelopes"][0])
        env["retrieved_at"] = val
        errs = structural_errors(env_schema, env, active)
        results.append((f"UNI-{label} Draft202012Validator", any("date-time" in m for m in errs), "; ".join(errs) or "NOT REJECTED"))
        ok, msg = raises(ExpiryError, lambda: parse_utc_timestamp(val, "verified_at"))
        results.append((f"UNI-{label} parse_utc_timestamp", ok and "invalid RFC 3339" in msg, msg))
        for field, mut in [
            ("verified_at", lambda b: b["m2_facts"][0]["verification"].update(verified_at=val)),
            ("retrieved_at", lambda b: b["retrieval_envelopes"][0].update(retrieved_at=val)),
        ]:
            b = copy.deepcopy(bundle)
            mut(b)
            ok, msg = raises(ValidationError, lambda: validate_conformance(b, schemas))
            results.append((f"UNI-{label} validate_conformance {field}", ok and "date-time" in msg, msg))

    # FMT-06/07: factory enforcement
    env2 = copy.deepcopy(bundle["retrieval_envelopes"][0])
    env2["retrieved_at"] = "2026-12-10T12:00:00"
    ferrs = [e.message for e in make_conforming_validator(env_schema).iter_errors(env2)]
    results.append(("FMT-06 factory_rejects_naive_bypass", any("date-time" in m for m in ferrs), "; ".join(ferrs) or "NOT REJECTED"))
    try:
        structural_errors(env_schema, env2, FormatChecker(formats=()))
        prof = "NOT REJECTED"
    except ProfileError as e:
        prof = str(e)
    results.append(("FMT-07 unchecked_checker_bypass_rejected", "non-conforming" in prof, prof))

    # r9: FMT-08..11 terminal newline compensation + schema audit inside make_conforming_validator
    raw_pat_schema = {"type": "string", "pattern": r"^m2-[0-9]{4}-[0-9]{4}$"}
    for label, val in [("LF", "m2-0001-0001\n"), ("CR", "m2-0001-0001\r"), ("CRLF", "m2-0001-0001\r\n")]:
        perrs = structural_errors(raw_pat_schema, val, active)
        results.append((f"FMT-08-ECMA-DOLLAR-{label}", bool(perrs), "; ".join(perrs) or "NOT REJECTED"))
    ok_audit, msg_audit = raises(ValidationError, lambda: make_conforming_validator({"type": "string", "allOf": [{"type": "string"}]}))
    results.append(("FMT-09-FACTORY-AUDITS-UNSUPPORTED-KW", ok_audit and "unsupported schema keyword" in msg_audit, msg_audit))
    ok_fact_nl = structural_errors(fact_schema, copy.deepcopy(bundle["m2_facts"][0]) | {"fact_id": "m2-0001-0001\n"}, active)
    results.append(("FMT-10-FACT-ID-TRAILING-LF", bool(ok_fact_nl), "; ".join(ok_fact_nl) or "NOT REJECTED"))
    ok_fact_valid = structural_errors(fact_schema, copy.deepcopy(bundle["m2_facts"][0]), active)
    results.append(("FMT-11-FACT-VALID", not ok_fact_valid, "; ".join(ok_fact_valid) or "accepted"))

    # r10: FMT-12..15 ECMA-262 '.' line-terminator parity (U+2028, U+2029) & Stage 1 schema rejection
    dot_schema = {"type": "string", "pattern": r"^a.b$"}
    for label, ch in [("LS-U2028", "\u2028"), ("PS-U2029", "\u2029"), ("LF", "\n"), ("CR", "\r")]:
        derrs = structural_errors(dot_schema, f"a{ch}b", active)
        results.append((f"FMT-12-ECMA-DOT-{label}", bool(derrs), "; ".join(derrs) or "NOT REJECTED"))
    for label, ch in [("LS-U2028", "\u2028"), ("PS-U2029", "\u2029")]:
        f_bad = copy.deepcopy(bundle["m2_facts"][0])
        f_bad["verification"]["evidence_ref"] = f"ev{ch}1"
        eerrs = structural_errors(fact_schema, f_bad, active)
        results.append((f"FMT-13-SCHEMA-EVREF-{label}", bool(eerrs), "; ".join(eerrs) or "NOT REJECTED"))
        f_bad2 = copy.deepcopy(bundle["m2_facts"][0])
        f_bad2["fact_id"] = f"m2-0001-0001{ch}"
        ferrs2 = structural_errors(fact_schema, f_bad2, active)
        results.append((f"FMT-14-SCHEMA-FACTID-{label}", bool(ferrs2), "; ".join(ferrs2) or "NOT REJECTED"))
    env_ok_ls = copy.deepcopy(bundle["retrieval_envelopes"][0])
    env_ok_ls["query_scope"] = "project:a\u2028b"
    qerrs = structural_errors(env_schema, env_ok_ls, active)
    results.append(("FMT-15-SCHEMA-QSCOPE-U2028", bool(qerrs), "; ".join(qerrs) or "NOT REJECTED"))

    for name, ok, msg in results:
        print(f"{name}: {'PASS' if ok else 'FAIL'} ({msg})")
    passed = sum(1 for r in results if r[1])
    print(f"format profile tests: {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
