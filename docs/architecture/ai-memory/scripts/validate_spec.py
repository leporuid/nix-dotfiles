#!/usr/bin/env python3
"""Zero-dependency validator for AI Memory Architecture spec bundle."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import dataclasses
import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

SCHEMA_NAMES = [
    "bundle.schema.json",
    "m0-generation-manifest.schema.json",
    "inventory-manifest.schema.json",
    "m1-episode.schema.json",
    "m2-fact.schema.json",
    "retrieval-envelope.schema.json",
]
SUPPORTED = {
    "$schema",
    "$id",
    "title",
    "type",
    "additionalProperties",
    "required",
    "properties",
    "items",
    "oneOf",
    "const",
    "enum",
    "pattern",
    "format",
    "minLength",
    "minimum",
    "minItems",
}

# All anchored Python regexes use \A...\Z and .fullmatch() so trailing newlines are rejected.
SHA_RE = re.compile(r"\A[0-9a-f]{64}\Z")
GIT_SHA_RE = re.compile(r"\A(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
SCOPE_RE = re.compile(r"\A(environment|repo|project):([A-Za-z0-9._-]+)\Z")
AUDIT_SCOPE_RE = re.compile(r"\Aaudit:[A-Za-z0-9._-]+\Z")
M0_GEN_RE = re.compile(r"\Am0-gen-[0-9]{4}\Z")
INV_ID_RE = re.compile(r"\Ainv-[0-9]{4}-[0-9]{4}\Z")
M1_ID_RE = re.compile(r"\Am1-[0-9]{4}-[0-9]{4}\Z")
M2_ID_RE = re.compile(r"\Am2-[0-9]{4}-[0-9]{4}\Z")
ENV_ID_RE = re.compile(r"\Aenv-[0-9]{4}-[0-9]{4}\Z")
DERIV_VER_RE = re.compile(r"\Av[0-9]+\.[0-9]+\.[0-9]+\Z")
DEL_REQ_RE = re.compile(r"\Adel-req-[0-9]{4}\Z")
LOC_ID_RE = re.compile(r"\A[a-z0-9][a-z0-9._-]{2,63}\Z")
FILE_PERM_RE = re.compile(r"\A0[46]00\Z")
DIR_PERM_RE = re.compile(r"\A0[57]00\Z")
WIN_DRIVE_RE = re.compile(r"\A[A-Za-z]:")

ELIGIBLE = {"included"}
ALL_DISPOSITIONS = [
    "included",
    "excluded_duplicate",
    "excluded_low_value",
    "excluded_superseded",
    "quarantined_sensitive",
    "unreadable_or_malformed",
    "pending_review",
    "deleted_tombstone",
]

# Unicode whitespace divergence between ECMA-262 Draft 2020-12 \s and Python re \s / str.strip().
# Python rejects U+001C..U+001F, U+0085 (ECMA-262 accepts); ECMA-262 rejects U+FEFF (Python accepts).
ECMA_PY_WS_DIVERGENCE = frozenset("\x1c\x1d\x1e\x1f\x85\ufeff")
INVISIBLE_FORMAT_CHARS = frozenset("\ufeff\u200b\u200c\u200d\u2060\u180e")
UNICODE_LINE_TERMINATORS = frozenset("\u2028\u2029")
LINE_TERMINATORS = frozenset("\r\n\u2028\u2029")


class ValidationError(Exception):
    pass


# R-03 strict RFC 3339 acceptance profile (single source of truth for Python
# validation, the Draft 2020-12 date-time format checker, and the TTL verifier).
# Profile: YYYY-MM-DD 'T' HH:MM:SS [ '.' 1*DIGIT ] ( 'Z' | ('+'|'-') HH ':' MM )
# Uppercase 'T'/'Z' only; leap second :60 is rejected (not representable).
# DIGIT is ASCII 0-9 only (explicit [0-9] classes; never \d, which matches Unicode decimals).
RFC3339_RE = re.compile(
    r"\A([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]+))?(Z|[+-][0-9]{2}:[0-9]{2})\Z"
)
RFC3339_NAIVE_RE = re.compile(
    r"\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?\Z"
)


def parse_rfc3339(raw: Any) -> datetime:
    """Parse a strict RFC 3339 date-time; raise ValueError on any deviation."""
    if not isinstance(raw, str):
        raise ValueError("date-time must be a string")
    mt = RFC3339_RE.fullmatch(raw)
    if mt is None:
        if RFC3339_NAIVE_RE.fullmatch(raw):
            raise ValueError(f"missing timezone offset: {raw!r}")
        raise ValueError(f"invalid RFC 3339 date-time syntax: {raw!r}")
    year, month, day, hour, minute, second = (int(mt.group(i)) for i in range(1, 7))
    frac = mt.group(7)
    off = mt.group(8)
    if off == "Z":
        tz = timezone.utc
    else:
        oh, om = int(off[1:3]), int(off[4:6])
        if oh > 23 or om > 59:
            raise ValueError(f"invalid RFC 3339 offset: {raw!r}")
        delta = timedelta(hours=oh, minutes=om)
        tz = timezone(-delta if off[0] == "-" else delta)
    micro = int((frac + "000000")[:6]) if frac else 0
    try:
        dt = datetime(year, month, day, hour, minute, second, micro, tzinfo=tz)
    except ValueError as e:
        raise ValueError(f"invalid RFC 3339 calendar/time value: {raw!r} ({e})") from e
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"missing timezone offset: {raw!r}")
    return dt


def is_rfc3339(raw: Any) -> bool:
    """Boolean form for format-checker registration (non-strings are not date-time instances)."""
    if not isinstance(raw, str):
        return True
    try:
        parse_rfc3339(raw)
    except ValueError:
        return False
    return True


def fail(msg: str) -> None:
    raise ValidationError(msg)


def is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def type_ok(v: Any, t: str) -> bool:
    return {
        "object": isinstance(v, dict),
        "array": isinstance(v, list),
        "string": isinstance(v, str),
        "boolean": isinstance(v, bool),
        "integer": is_int(v),
        "null": v is None,
    }.get(t, False)


def has_control_chars(s: str) -> bool:
    """Return True if string contains C0 (0x00..0x1F), DEL (0x7F), or C1 (0x80..0x9F) chars."""
    return any(ord(c) < 0x20 or 0x7F <= ord(c) <= 0x9F for c in s)


def has_invisible_format_chars(s: str) -> bool:
    """Return True if string contains BOM or zero-width/invisible format characters."""
    return any(c in INVISIBLE_FORMAT_CHARS for c in s)


def has_line_terminators(s: str) -> bool:
    """Return True if string contains CR, LF, U+2028 LINE SEPARATOR, or U+2029 PARAGRAPH SEPARATOR."""
    return any(c in LINE_TERMINATORS for c in s)


def has_visible_text(s: Any) -> bool:
    """Semantic prose check: non-empty string with no control chars or Unicode line terminators and >=1 visible char."""
    if not isinstance(s, str) or not s:
        return False
    if has_control_chars(s) or any(c in UNICODE_LINE_TERMINATORS for c in s):
        return False
    return any(not c.isspace() and c not in INVISIBLE_FORMAT_CHARS for c in s)


def is_valid_evidence_ref(val: Any) -> bool:
    """Canonical evidence_ref contract: permits internal spaces; rejects blanks, padding, controls, line terminators, invisible chars."""
    if not isinstance(val, str) or not val:
        return False
    if has_control_chars(val) or has_line_terminators(val) or has_invisible_format_chars(val):
        return False
    if val != val.strip():
        return False
    return any(not c.isspace() for c in val)


def is_valid_strict_identifier(val: Any) -> bool:
    """Canonical strict identifier contract: no whitespace (leading/trailing/internal), controls, line terminators, or invisible chars."""
    if not isinstance(val, str) or not val:
        return False
    if has_control_chars(val) or has_line_terminators(val) or has_invisible_format_chars(val):
        return False
    return not any(c.isspace() for c in val)


def is_valid_approval_id(val: Any) -> bool:
    """Canonical human_approval_id validation (R10-02): strict identifier with no whitespace, controls, line terminators, or invisible chars."""
    return is_valid_strict_identifier(val)


def canonical_approval_id(aid: str) -> str:
    """Canonical comparison key for human_approval_id uniqueness: NFC-normalized and casefolded.

    Raw string values are preserved unmodified in JSON. Case-only differences and
    NFC/NFD Unicode decomposition variants collide under this key and are rejected
    when bound to distinct actions, episodes, or target records.
    """
    return unicodedata.normalize("NFC", aid).casefold()


def _has_nonfinite_float(v: Any) -> bool:
    if isinstance(v, float):
        return math.isnan(v) or math.isinf(v)
    if isinstance(v, list):
        return any(_has_nonfinite_float(x) for x in v)
    if isinstance(v, dict):
        return any(_has_nonfinite_float(x) for x in v.values())
    return False


def _strict_json_equal(a: Any, b: Any) -> bool:
    """JSON-type-aware recursive equality (bool, int, and float are strictly distinct)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        if math.isnan(a) or math.isnan(b):
            return False
        return a == b
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_strict_json_equal(a[k], b[k]) for k in a)
    return a == b


def _translate_ecma_pattern(pattern: str) -> str:
    """Translate ECMA-262 '$' and '.' semantics to Python regex equivalents.

    Outside character classes:
      - '$' becomes '\\Z' (never matching before trailing '\\n').
      - '.' becomes '[^\\n\\r\\u2028\\u2029]' (matching ECMA-262 LineTerminator exclusion).
    """
    out: list[str] = []
    i = 0
    in_class = False
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "\\" and i + 1 < n:
            out.append(pattern[i : i + 2])
            i += 2
            continue
        if ch == "[" and not in_class:
            in_class = True
            out.append(ch)
        elif ch == "]" and in_class:
            in_class = False
            out.append(ch)
        elif ch == "$" and not in_class:
            out.append(r"\Z")
        elif ch == "." and not in_class:
            out.append(r"[^\n\r\u2028\u2029]")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


_translate_ecma_dollars = _translate_ecma_pattern


def ecma_pattern_match(pattern: str, value: str) -> bool:
    """Match regex with ECMA-262 '$' and '.' semantics (rejecting trailing '\\n' and U+2028/U+2029 dot matches)."""
    if not isinstance(pattern, str) or not isinstance(value, str):
        return False
    return re.search(_translate_ecma_pattern(pattern), value) is not None


def validate_safe_relpath(raw_path: Any, label: str, fail_fn: Callable[[str], None] = fail) -> str:
    """Shared relative-path syntax validator used across Stage 2, TTL, and runtime verifiers."""
    is_watched = "watched" in label
    prefix = f"unsafe watched path syntax ({label})" if is_watched else f"unsafe path syntax ({label})"
    if not isinstance(raw_path, str) or not raw_path:
        fail_fn(f"{prefix}: missing or empty path {raw_path!r}")
    if has_control_chars(raw_path) or has_line_terminators(raw_path) or has_invisible_format_chars(raw_path):
        fail_fn(f"{prefix}: control, line terminator, or invisible character in {raw_path!r}")
    if raw_path != raw_path.strip():
        fail_fn(f"{prefix}: leading/trailing whitespace in {raw_path!r}")
    if "\\" in raw_path:
        fail_fn(f"{prefix}: backslash forbidden in {raw_path!r}")
    if raw_path.startswith("/"):
        fail_fn(f"{prefix}: absolute path rejected {raw_path!r}")
    if WIN_DRIVE_RE.match(raw_path):
        fail_fn(f"{prefix}: Windows drive path rejected {raw_path!r}")
    parts = raw_path.split("/")
    if any(part == "" or part in (".", "..") for part in parts):
        fail_fn(f"{prefix}: empty or traversal segment rejected {raw_path!r}")
    return raw_path


def parse_scope(scope: Any, fact_id: Any = "<unknown>", fail_fn: Callable[[str], None] = fail) -> tuple[str, str]:
    """Strict scope parser: '<kind>:<target>' with no silent fallback."""
    if (
        not isinstance(scope, str)
        or has_control_chars(scope)
        or has_line_terminators(scope)
        or has_invisible_format_chars(scope)
    ):
        fail_fn(f"unsupported scope for {fact_id}: {scope!r}")
    mt = SCOPE_RE.fullmatch(scope)
    if mt is None:
        fail_fn(f"unsupported scope for {fact_id}: {scope!r}")
    return mt.group(1), mt.group(2)


def _check_strict_id_field(value: Any, regex: re.Pattern[str], label: str) -> None:
    if (
        not isinstance(value, str)
        or has_control_chars(value)
        or has_line_terminators(value)
        or has_invisible_format_chars(value)
    ):
        fail(f"invalid {label} syntax: {value!r}")
    if regex.fullmatch(value) is None:
        fail(f"invalid {label} syntax: {value!r}")


def audit_schema(node: Any, path: str = "$") -> None:
    """Audit schema declaration against the supported Draft 2020-12 subset."""
    try:
        if not isinstance(node, dict):
            fail(f"malformed schema node at {path}")
        for k in node:
            if k not in SUPPORTED:
                fail(f"unsupported schema keyword: {k} at {path}")
        for meta_kw in ("$schema", "$id", "title"):
            if meta_kw in node:
                if not isinstance(node[meta_kw], str):
                    fail(f"malformed {meta_kw} declaration at {path}")
                if meta_kw in ("$schema", "$id") and not node[meta_kw].strip():
                    fail(f"malformed {meta_kw} declaration at {path}")
        if "properties" in node:
            if not isinstance(node["properties"], dict):
                fail(f"malformed schema properties at {path}")
            for pk, pv in node["properties"].items():
                if not isinstance(pk, str):
                    fail(f"malformed schema property key at {path}")
                audit_schema(pv, f"{path}.properties.{pk}")
        if "items" in node:
            audit_schema(node["items"], f"{path}.items")
        if "oneOf" in node:
            if not isinstance(node["oneOf"], list) or not node["oneOf"]:
                fail(f"malformed oneOf at {path}")
            for i, b in enumerate(node["oneOf"]):
                audit_schema(b, f"{path}.oneOf[{i}]")
        if "format" in node and node["format"] != "date-time":
            fail(f"unsupported format at {path}")
        if "type" in node:
            tv = node["type"]
            if isinstance(tv, list):
                types = tv
            elif isinstance(tv, str):
                types = [tv]
            else:
                fail(f"malformed type declaration at {path}")
            if not types or any(not isinstance(x, str) or x not in ("object", "array", "string", "boolean", "integer", "null") for x in types):
                fail(f"malformed type declaration at {path}")
            if len(types) != len(set(types)):
                fail(f"malformed type declaration (duplicate) at {path}")
        if "required" in node:
            req = node["required"]
            if not isinstance(req, list) or any(not isinstance(x, str) for x in req):
                fail(f"malformed required declaration at {path}")
            if len(req) != len(set(req)):
                fail(f"malformed required declaration (duplicate) at {path}")
        if "const" in node and _has_nonfinite_float(node["const"]):
            fail(f"malformed const declaration (non-finite float) at {path}")
        if "enum" in node:
            enum_vals = node["enum"]
            if not isinstance(enum_vals, list) or not enum_vals:
                fail(f"malformed enum declaration at {path}")
            if any(_has_nonfinite_float(ev) for ev in enum_vals):
                fail(f"malformed enum declaration (non-finite float) at {path}")
            for i in range(len(enum_vals)):
                for j in range(i + 1, len(enum_vals)):
                    if _strict_json_equal(enum_vals[i], enum_vals[j]):
                        fail(f"malformed enum declaration (duplicate) at {path}")
        if "pattern" in node:
            if not isinstance(node["pattern"], str):
                fail(f"malformed pattern declaration at {path}")
            try:
                re.compile(_translate_ecma_dollars(node["pattern"]))
            except re.error:
                fail(f"malformed pattern declaration at {path}")
        for kw in ("minLength", "minItems"):
            if kw in node and (not is_int(node[kw]) or node[kw] < 0):
                fail(f"malformed {kw} declaration at {path}")
        if "minimum" in node and not is_int(node["minimum"]):
            fail(f"malformed minimum declaration at {path}")
        if "additionalProperties" in node and not isinstance(node["additionalProperties"], bool):
            fail(f"malformed additionalProperties declaration at {path}")
    except RecursionError as e:
        fail(f"malformed schema recursion limit exceeded at {path}: {e}")


def _audit_schemas_bundle(schemas: Any) -> None:
    if not isinstance(schemas, dict):
        fail("schemas must be a dict mapping schema names to schema objects")
    for name in SCHEMA_NAMES:
        if name not in schemas:
            fail(f"missing required schema: {name}")
        audit_schema(schemas[name], f"${name}")


def validate(v: Any, schema: Any, path: str = "$") -> None:
    try:
        if not isinstance(schema, dict):
            fail(f"malformed schema at {path}")
        if "const" in schema:
            if not _strict_json_equal(v, schema["const"]):
                fail(f"{path}: const mismatch")
        if "enum" in schema and not any(_strict_json_equal(v, e) for e in schema["enum"]):
            fail(f"{path}: enum mismatch {v!r}")
        if "oneOf" in schema:
            sibling = {k: val for k, val in schema.items() if k != "oneOf"}
            if sibling:
                validate(v, sibling, path)
            matches = 0
            for b in schema["oneOf"]:
                try:
                    validate(v, b, path)
                    matches += 1
                except ValidationError:
                    pass
            if matches != 1:
                fail(f"{path}: oneOf must match exactly one branch (matched {matches})")
            return
        t = schema.get("type")
        if t is not None:
            types = t if isinstance(t, list) else [t]
            if not any(type_ok(v, x) for x in types):
                fail(f"{path}: type mismatch expected {types}")
        if isinstance(v, str):
            if "minLength" in schema and len(v) < schema["minLength"]:
                fail(f"{path}: minLength")
            if "pattern" in schema and not ecma_pattern_match(schema["pattern"], v):
                fail(f"{path}: pattern mismatch {v!r}")
            if schema.get("format") == "date-time":
                try:
                    parse_rfc3339(v)
                except ValueError as e:
                    fail(f"{path}: invalid date-time ({e})")
        if (is_int(v) or isinstance(v, float)) and "minimum" in schema:
            if isinstance(v, float) and math.isnan(v):
                fail(f"{path}: minimum (non-finite float)")
            if v < schema["minimum"]:
                fail(f"{path}: minimum")
        if isinstance(v, list):
            if "minItems" in schema and len(v) < schema["minItems"]:
                fail(f"{path}: minItems")
            if "items" in schema:
                for i, item in enumerate(v):
                    validate(item, schema["items"], f"{path}[{i}]")
        if isinstance(v, dict):
            for req in schema.get("required", []):
                if req not in v:
                    fail(f"{path}: missing required {req}")
            props = schema.get("properties", {})
            if schema.get("additionalProperties") is False:
                for k in v:
                    if k not in props:
                        fail(f"{path}: additional property {k}")
            for k, val in v.items():
                if k in props:
                    validate(val, props[k], f"{path}.{k}")
    except RecursionError as e:
        fail(f"malformed input rejected: RecursionError: {e}")


# In-process misuse guard ONLY: it stops accidental construction of a "full" report. It is NOT a
# security boundary; malicious code running in the same Python process can obtain this token.
_ISSUER = object()


def _canonical_snapshot(bundle: Any) -> str:
    """Canonical JSON text of a bundle (sorted keys, compact, ASCII-escaped)."""
    return json.dumps(bundle, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def _snapshot_sha256(snapshot: str) -> str:
    return hashlib.sha256(snapshot.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class ConformanceReport:
    """R-01: full conformance requires BOTH stages to have executed and passed, and the
    report is structurally bound to the exact validated input via an immutable canonical
    snapshot (JSON text) and its SHA-256. Consumers must present the bundle they consume."""

    stage1_structural: bool
    stage2_semantic: bool
    issuer: object = None
    bundle_snapshot: str = ""
    bundle_sha256: str = ""

    @property
    def full_conformance(self) -> bool:
        return self.stage1_structural is True and self.stage2_semantic is True and self.issuer is _ISSUER


def _fail_closed(fn: Callable[..., Any]) -> Callable[..., Any]:
    def w(*a: Any, **k: Any) -> Any:
        try:
            return fn(*a, **k)
        except ValidationError:
            raise
        except (KeyError, TypeError, AttributeError, IndexError, ValueError, RecursionError) as e:
            fail(f"malformed input rejected: {type(e).__name__}: {e}")

    return w


@_fail_closed
def validate_structure(bundle: Any, schemas: Any) -> ConformanceReport:
    """Stage 1 ONLY: Draft 2020-12 structural validation (supported keyword subset,
    strict RFC 3339 date-time assertion, mandatory schema audit). A Stage 1 PASS is NOT a conformance PASS."""
    _audit_schemas_bundle(schemas)
    if not isinstance(bundle, dict):
        fail("bundle must be object")
    validate(bundle, schemas["bundle.schema.json"], "$")
    for sec in ("m0_generation_manifests", "m1_episodes", "m2_facts", "retrieval_envelopes"):
        if not isinstance(bundle.get(sec), list):
            fail(f"{sec} must be array")
    for i, m in enumerate(bundle["m0_generation_manifests"]):
        validate(m, schemas["m0-generation-manifest.schema.json"], f"$.m0_generation_manifests[{i}]")
    validate(bundle["inventory_manifest"], schemas["inventory-manifest.schema.json"], "$.inventory_manifest")
    for i, e in enumerate(bundle["m1_episodes"]):
        validate(e, schemas["m1-episode.schema.json"], f"$.m1_episodes[{i}]")
    for i, f in enumerate(bundle["m2_facts"]):
        validate(f, schemas["m2-fact.schema.json"], f"$.m2_facts[{i}]")
    for i, e in enumerate(bundle["retrieval_envelopes"]):
        validate(e, schemas["retrieval-envelope.schema.json"], f"$.retrieval_envelopes[{i}]")
    snap = _canonical_snapshot(bundle)
    return ConformanceReport(
        stage1_structural=True,
        stage2_semantic=False,
        bundle_snapshot=snap,
        bundle_sha256=_snapshot_sha256(snap),
    )


@_fail_closed
def validate_conformance(bundle: Any, schemas: Any) -> ConformanceReport:
    """MANDATORY consumer entry point (R-01). Executes Stage 1 then Stage 2 in order;
    any failure raises ValidationError. Only this function returns full_conformance=True."""
    stage1 = validate_structure(bundle, schemas)
    if stage1.stage1_structural is not True:
        fail("R-01: Stage 1 structural validation did not pass")
    _validate_semantics(bundle, schemas)
    if _canonical_snapshot(bundle) != stage1.bundle_snapshot:
        fail("R-01: bundle mutated during validation")
    return ConformanceReport(
        stage1_structural=True,
        stage2_semantic=True,
        issuer=_ISSUER,
        bundle_snapshot=stage1.bundle_snapshot,
        bundle_sha256=stage1.bundle_sha256,
    )


@_fail_closed
def require_full_conformance(report: Any, bundle: Any) -> bool:
    """Gate for consumers: reject any report lacking either stage AND any report that was not
    issued for exactly this bundle (snapshot + SHA-256 binding). `bundle` is mandatory."""
    if not isinstance(report, ConformanceReport):
        fail("R-01 non-conforming: no conformance report")
    if not report.stage1_structural:
        fail("R-01 non-conforming: Stage 1 structural validation omitted or failed")
    if not report.stage2_semantic:
        fail("R-01 non-conforming: Stage 2 semantic validation omitted or failed")
    if not report.full_conformance:
        fail("R-01 non-conforming: report not issued by validate_conformance()")
    if not isinstance(report.bundle_snapshot, str) or not isinstance(report.bundle_sha256, str):
        fail("R-01 non-conforming: report binding malformed")
    if _snapshot_sha256(report.bundle_snapshot) != report.bundle_sha256:
        fail("R-01 non-conforming: report binding inconsistent (snapshot/digest mismatch)")
    try:
        current = _canonical_snapshot(bundle)
    except (TypeError, ValueError, RecursionError) as e:
        fail(f"R-01 non-conforming: bundle not canonicalisable ({e})")
    if current != report.bundle_snapshot:
        fail("R-01 non-conforming: report not bound to this bundle (input differs from validated snapshot)")
    return True


@_fail_closed
def validate_bundle(bundle: Any, schemas: Any) -> bool:
    """Backward-compatible alias of the mandatory two-stage entry point (single gate:
    validates, then verifies the report binding against the same bundle)."""
    return require_full_conformance(validate_conformance(bundle, schemas), bundle)


def _validate_watched_file_hashes(
    watched: Any,
    fact_id: Any,
    *,
    require_nonempty: bool,
    fail_fn: Callable[[str], None] = fail,
) -> None:
    if not isinstance(watched, list):
        fail_fn(f"malformed watched_file_hashes for {fact_id}")
    if require_nonempty and not watched:
        fail_fn(f"empty watched_file_hashes for {fact_id}")
    seen_paths: set[str] = set()
    for w in watched:
        if not isinstance(w, dict):
            fail_fn(f"malformed watched_file_hashes entry for {fact_id}")
        raw_path = validate_safe_relpath(w.get("path"), f"watched path for {fact_id}", fail_fn=fail_fn)
        if raw_path in seen_paths:
            fail_fn(f"duplicate watched_file_hashes path for {fact_id}: {raw_path}")
        seen_paths.add(raw_path)
        sha = w.get("sha256")
        if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            fail_fn(f"malformed watched_file_hashes for {fact_id}: invalid sha256")


def evaluate_ttl_eligibility(
    fact: Any,
    now: Any,
    purpose: str = "retrieval",
    fail_fn: Callable[[str], None] = fail,
) -> dict[str, Any]:
    """Unified normative TTL/freshness/eligibility contract (single source of truth).

    Supports three distinct Policy A purposes:
      - 'audit_candidate': Candidate Audit Eligibility (audit_hunt inspection only; no invented audit TTL).
      - 'retrieval': Verified-Current Retrieval Eligibility (candidates EXCLUDED per Policy A).
      - 'promotion': Promotion Eligibility (verified_current + confirmed_historical only).
    """
    if purpose not in ("retrieval", "promotion", "audit_candidate"):
        fail_fn(f"RT-01 unknown TTL gate purpose: {purpose!r}")
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        fail_fn("RT-01 TTL gate requires explicit timezone-aware now")
    now_utc = now.astimezone(timezone.utc)

    if not isinstance(fact, dict):
        fail_fn("malformed fact: must be object")

    if "fact_id" not in fact:
        fail_fn("malformed fact_id: missing fact_id")
    fact_id = fact["fact_id"]
    if not is_valid_strict_identifier(fact_id) or M2_ID_RE.fullmatch(fact_id) is None:
        fail_fn(f"malformed fact_id: {fact_id!r}")
    if "normative" in fact and fact["normative"] is not False:
        fail_fn(f"normative fact rejected for {fact_id}")

    ttl = fact.get("ttl_days")
    if not is_int(ttl) or ttl < 1:
        fail_fn(f"invalid ttl_days for {fact_id}: {ttl!r}")

    scope_kind, _scope_target = parse_scope(fact.get("scope"), fact_id, fail_fn=fail_fn)
    cap = 90 if scope_kind == "environment" else 365
    if ttl > cap:
        fail_fn(f"ttl_days exceeds {scope_kind} maximum {cap} for {fact_id}: {ttl}")

    ver = fact.get("verification")
    if not isinstance(ver, dict):
        fail_fn(f"missing verification object for {fact_id}")

    status = fact.get("lifecycle_status")
    hv = fact.get("historical_validity")
    method = ver.get("method")

    # Always validate watched_file_hashes syntax regardless of purpose or lifecycle.
    _validate_watched_file_hashes(
        ver.get("watched_file_hashes"),
        fact_id,
        require_nonempty=False,
        fail_fn=fail_fn,
    )

    if purpose == "audit_candidate":
        if status != "candidate":
            fail_fn(f"audit_candidate eligibility requires lifecycle candidate for {fact_id}, got {status!r}")
        if hv not in ("confirmed_historical", "unconfirmed_claim", "refuted_historical"):
            fail_fn(f"invalid historical_validity for {fact_id}: {hv!r}")
        if method not in ("none", "git_head_check", "live_env_probe", "human_attestation"):
            fail_fn(f"invalid verification method for {fact_id}: {method!r}")
        va_raw = ver.get("verified_at")
        exp_raw = fact.get("expires_at")
        if method == "none":
            if va_raw is not None:
                fail_fn(f"method none cannot carry verified_at for {fact_id}")
            if exp_raw is not None:
                fail_fn(f"unverified candidate cannot carry expires_at without verified_at for {fact_id}")
            ev_raw = ver.get("evidence_ref")
            if ev_raw is not None and not is_valid_evidence_ref(ev_raw):
                fail_fn(f"invalid evidence_ref for {fact_id}")
            rh = ver.get("repo_head")
            if rh is not None and (not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh)):
                fail_fn(f"malformed repo_head for {fact_id}: {rh!r}")
            return {
                "fact_id": fact_id,
                "purpose": purpose,
                "verified_at_utc": None,
                "expires_at_utc": None,
                "now_utc": now_utc.isoformat(),
                "status": "AUDIT_CANDIDATE_VALID",
                "audit_ttl_defined": False,
            }
        # Candidate with non-'none' verification method must satisfy scope method & evidence rules.
        if scope_kind == "environment":
            if method not in ("live_env_probe", "human_attestation"):
                fail_fn(f"environment fact requires live_env_probe/human_attestation for {fact_id}")
            if not is_valid_evidence_ref(ver.get("evidence_ref")):
                fail_fn(f"missing evidence_ref for {fact_id}")
            rh = ver.get("repo_head")
            if rh is not None and (not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh)):
                fail_fn(f"malformed repo_head for {fact_id}: {rh!r}")
        else:
            if method != "git_head_check":
                fail_fn(f"{scope_kind} fact requires git_head_check for {fact_id}")
            if not is_valid_evidence_ref(ver.get("evidence_ref")):
                fail_fn(f"missing evidence_ref for {fact_id}")
            rh = ver.get("repo_head")
            if not rh:
                fail_fn(f"missing repo_head for {fact_id}")
            if not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh):
                fail_fn(f"malformed repo_head for {fact_id}: {rh!r}")
            if not ver.get("watched_file_hashes"):
                fail_fn(f"empty watched_file_hashes for {fact_id}")
        # R10-04 fail-closed rule: non-'none' verification method requires BOTH valid verified_at AND explicit expires_at.
        # No audit TTL is invented (pending human normative decision).
        if va_raw is None:
            fail_fn(f"candidate with non-none verification method requires verified_at for {fact_id}")
        if not isinstance(va_raw, str) or not va_raw.strip():
            fail_fn(f"missing or non-string verified_at for {fact_id}")
        try:
            v_utc = parse_rfc3339(va_raw).astimezone(timezone.utc)
        except ValueError as e:
            if "missing timezone" in str(e):
                fail_fn(f"missing timezone in verified_at: {va_raw!r}")
            fail_fn(f"invalid RFC 3339 verified_at: {e}")
        if v_utc > now_utc:
            fail_fn(f"future verified_at timestamp for {fact_id}: {v_utc.isoformat()} > {now_utc.isoformat()}")
        if exp_raw is None:
            fail_fn(
                f"candidate with non-none verification method requires explicit expires_at for {fact_id} "
                f"(no normative audit TTL defined; fail closed)"
            )
        if not isinstance(exp_raw, str) or not exp_raw.strip():
            fail_fn(f"missing or non-string expires_at for {fact_id}")
        try:
            exp_utc = parse_rfc3339(exp_raw).astimezone(timezone.utc)
        except ValueError as e:
            if "missing timezone" in str(e):
                fail_fn(f"missing timezone in expires_at: {exp_raw!r}")
            fail_fn(f"invalid RFC 3339 expires_at: {e}")
        expected_exp = v_utc + timedelta(days=ttl)
        if exp_utc != expected_exp:
            fail_fn(f"expires_at inconsistent with verified_at+ttl_days for {fact_id}")
        if now_utc >= expected_exp:
            op = "==" if now_utc == expected_exp else ">"
            fail_fn(f"expired fact {fact_id} (status={status}): {now_utc.isoformat()} {op} {expected_exp.isoformat()}")
        return {
            "fact_id": fact_id,
            "purpose": purpose,
            "verified_at_utc": v_utc.isoformat(),
            "expires_at_utc": expected_exp.isoformat(),
            "now_utc": now_utc.isoformat(),
            "status": "AUDIT_CANDIDATE_VALID",
            "audit_ttl_defined": True,
        }

    # Policy A: Verified-current retrieval (candidate EXCLUDED) and promotion eligibility.
    allow = {
        "retrieval": {"verified_current", "promoted_to_control_plane", "historically_valid"},
        "promotion": {"verified_current"},
    }
    if status not in allow[purpose]:
        fail_fn(f"RT-01 TTL eligibility: lifecycle {status} ineligible for {purpose}")
    if hv != "confirmed_historical":
        fail_fn(f"RT-01 TTL eligibility: historical_validity {hv} ineligible for {purpose}")

    if scope_kind == "environment":
        if method not in ("live_env_probe", "human_attestation"):
            fail_fn(f"environment fact requires live_env_probe/human_attestation for {fact_id}")
        if not is_valid_evidence_ref(ver.get("evidence_ref")):
            fail_fn(f"missing evidence_ref for {fact_id}")
        rh = ver.get("repo_head")
        if rh is not None and (not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh)):
            fail_fn(f"malformed repo_head for {fact_id}: {rh!r}")
    else:
        if method != "git_head_check":
            fail_fn(f"{scope_kind} fact requires git_head_check for {fact_id}")
        if not is_valid_evidence_ref(ver.get("evidence_ref")):
            fail_fn(f"missing evidence_ref for {fact_id}")
        rh = ver.get("repo_head")
        if not rh:
            fail_fn(f"missing repo_head for {fact_id}")
        if not isinstance(rh, str) or not GIT_SHA_RE.fullmatch(rh):
            fail_fn(f"malformed repo_head for {fact_id}: {rh!r}")
        if not ver.get("watched_file_hashes"):
            fail_fn(f"empty watched_file_hashes for {fact_id}")

    va_raw = ver.get("verified_at")
    if not isinstance(va_raw, str) or not va_raw.strip():
        fail_fn(f"missing verified_at for {fact_id}")
    try:
        v_utc = parse_rfc3339(va_raw).astimezone(timezone.utc)
    except ValueError as e:
        if "missing timezone" in str(e):
            fail_fn(f"missing timezone in verified_at: {va_raw!r}")
        fail_fn(f"invalid RFC 3339 verified_at: {e}")
    if v_utc > now_utc:
        fail_fn(f"future verified_at timestamp for {fact_id}: {v_utc.isoformat()} > {now_utc.isoformat()}")

    expected_exp = v_utc + timedelta(days=ttl)
    exp_raw = fact.get("expires_at")
    if exp_raw is None:
        fail_fn(f"missing expires_at for {fact_id}")
    if not isinstance(exp_raw, str) or not exp_raw.strip():
        fail_fn(f"missing or non-string expires_at for {fact_id}")
    try:
        exp_utc = parse_rfc3339(exp_raw).astimezone(timezone.utc)
    except ValueError as e:
        if "missing timezone" in str(e):
            fail_fn(f"missing timezone in expires_at: {exp_raw!r}")
        fail_fn(f"invalid RFC 3339 expires_at: {e}")
    if exp_utc != expected_exp:
        fail_fn(f"expires_at inconsistent with verified_at+ttl_days for {fact_id}")
    if now_utc >= expected_exp:
        op = "==" if now_utc == expected_exp else ">"
        fail_fn(f"expired fact {fact_id} (status={status}) at {purpose}: {now_utc.isoformat()} {op} {expected_exp.isoformat()}")

    return {
        "fact_id": fact_id,
        "verified_at_utc": v_utc.isoformat(),
        "expires_at_utc": expected_exp.isoformat(),
        "now_utc": now_utc.isoformat(),
        "status": "VALID",
    }


@_fail_closed
def require_ttl_eligibility(fact: Any, now: Any, purpose: str) -> bool:
    """RT-01 consumer contract: before retrieval, audit_candidate inspection, or promotion use,
    the consumer MUST call this with an explicit timezone-aware now. validate_bundle proves
    conformance and evidence consistency, not current wall-clock unexpired status.
    purpose must be 'retrieval', 'promotion', or 'audit_candidate'."""
    evaluate_ttl_eligibility(fact, now, purpose=purpose, fail_fn=fail)
    return True


def _validate_semantics(bundle: dict[str, Any], schemas: dict[str, Any]) -> bool:
    """Stage 2: mandatory semantic validation. Private; reached only via validate_conformance()."""
    del schemas  # validated in Stage 1

    # uniqueness before any lookup construction (with strict control/invisible/newline guards)
    def uniq(items: list[Any], key: str, label: str, id_re: re.Pattern[str] | None = None) -> None:
        seen: set[str] = set()
        for it in items:
            if not isinstance(it, dict) or key not in it:
                fail(f"missing {label} identifier")
            val = it[key]
            if not isinstance(val, str):
                fail(f"malformed {label} identifier: {val!r}")
            if not is_valid_strict_identifier(val):
                fail(f"invalid {label} identifier syntax: {val!r}")
            if id_re is not None and id_re.fullmatch(val) is None:
                fail(f"invalid {label} identifier format: {val!r}")
            if val in seen:
                fail(f"duplicate {label} id: {val}")
            seen.add(val)

    if isinstance(bundle.get("m0_generation_manifests"), list):
        uniq(bundle["m0_generation_manifests"], "m0_generation_id", "generation", M0_GEN_RE)
    if isinstance(bundle.get("m1_episodes"), list):
        uniq(bundle["m1_episodes"], "record_id", "M1 episode", M1_ID_RE)
    if isinstance(bundle.get("m2_facts"), list):
        uniq(bundle["m2_facts"], "fact_id", "M2 fact", M2_ID_RE)
    if isinstance(bundle.get("retrieval_envelopes"), list):
        uniq(bundle["retrieval_envelopes"], "envelope_id", "retrieval envelope", ENV_ID_RE)
    inv0 = bundle.get("inventory_manifest")
    if isinstance(inv0, dict) and isinstance(inv0.get("entries"), list):
        uniq(inv0["entries"], "source_id", "inventory source")

    manifests = bundle["m0_generation_manifests"]
    if not isinstance(manifests, list) or not manifests:
        fail("m0_generation_manifests must be non-empty array")
    if not isinstance(bundle["m1_episodes"], list):
        fail("m1_episodes must be array")
    if not isinstance(bundle["m2_facts"], list):
        fail("m2_facts must be array")
    if not isinstance(bundle["retrieval_envelopes"], list):
        fail("retrieval_envelopes must be array")

    # basis preservation (R8-P2-01: sealed manifests in non-synthetic bundles MUST use mechanical_count)
    bases = {f["record_count_basis"] for m in manifests for f in m["files"]}
    if bundle["synthetic_fixture"] is True and bases != {"mechanical_count", "prior_unverified_claim", "synthetic_fixture_count"}:
        fail(f"record_count_basis values not preserved in synthetic fixture: {sorted(bases)}")
    if bundle["synthetic_fixture"] is False and "synthetic_fixture_count" in bases:
        fail("production bundle must not use synthetic_fixture_count basis")

    # M0 invariants
    by_gen: dict[str, dict[str, Any]] = {}
    for m in manifests:
        _check_strict_id_field(m["m0_generation_id"], M0_GEN_RE, "m0_generation_id")
        _check_strict_id_field(m["m0a_location_id"], LOC_ID_RE, "m0a_location_id")
        by_gen[m["m0_generation_id"]] = m
        sc = m["storage_compliance"]
        for k in ("m0a_encrypted_volume", "m0b_encrypted_volume", "cloud_sync_excluded"):
            if sc[k] is not True:
                fail(f"M0 storage security invariant violated: {k} must be true")
        for k in ("m0a_permissions", "m0b_permissions"):
            if not isinstance(sc[k], str) or not FILE_PERM_RE.fullmatch(sc[k]):
                fail(f"invalid file permissions {k}={sc[k]}")
        for k in ("m0a_directory_permissions", "m0b_directory_permissions"):
            if not isinstance(sc[k], str) or not DIR_PERM_RE.fullmatch(sc[k]):
                fail(f"invalid directory permissions {k}={sc[k]}")
        if m["immutability_state"] == "sealed_immutable":
            if not m["sealed_at"]:
                fail("sealed manifest missing sealed_at")
            if m["m0a_m0b_relationship"] != "verified_identical":
                fail("sealed manifest relationship must be verified_identical")
            for f in m["files"]:
                validate_safe_relpath(f["filename"], f"M0 manifest {m['m0_generation_id']} filename")
                if not has_visible_text(f["category"]):
                    fail(f"blank or invalid category in manifest {m['m0_generation_id']}")
                if bundle["synthetic_fixture"] is False and f["record_count_basis"] != "mechanical_count":
                    fail(f"sealed manifest in non-synthetic bundle must use mechanical_count basis, got {f['record_count_basis']!r}")
                if f["verification_status"] != "verified" or not f["verified_at"]:
                    fail("sealed file not verified")
                for k in ("m0a_sha256", "m0b_sha256"):
                    if not isinstance(f[k], str) or not SHA_RE.fullmatch(f[k]):
                        fail(f"invalid SHA-256 {k}")
                if f["m0a_sha256"] != f["m0b_sha256"]:
                    fail("sealed SHA-256 mismatch")
                for k in ("m0a_byte_size", "m0b_byte_size"):
                    if not is_int(f[k]) or f[k] < 0:
                        fail(f"invalid byte size {k}")
                if f["m0a_byte_size"] != f["m0b_byte_size"]:
                    fail("sealed byte size mismatch")
        elif m["immutability_state"] == "draft_unsealed":
            if m["sealed_at"] is not None:
                fail("draft manifest sealed_at must be null")
            if m["m0a_m0b_relationship"] != "not_verified":
                fail("draft relationship must be not_verified")
            for f in m["files"]:
                validate_safe_relpath(f["filename"], f"M0 manifest {m['m0_generation_id']} filename")
                if not has_visible_text(f["category"]):
                    fail(f"blank or invalid category in manifest {m['m0_generation_id']}")
                if f["verification_status"] != "not_verified" or f["verified_at"] is not None:
                    fail("draft file must be not_verified with null verified_at")
        else:
            fail(f"unsupported immutability_state: {m['immutability_state']!r}")

    for m in manifests:
        fnames = [f["filename"] for f in m["files"]]
        if len(fnames) != len(set(fnames)):
            fail(f"duplicate filename in manifest {m['m0_generation_id']}")
    if bundle["synthetic_fixture"] is True:
        sealed_counts = [
            {f["filename"]: f["record_count"] for f in m["files"]}
            for m in manifests
            if m["immutability_state"] == "sealed_immutable"
        ]
        if sealed_counts and any(c != sealed_counts[0] for c in sealed_counts[1:]):
            fail("non-referenced sealed manifest count disagreement in synthetic fixture")

    inv = bundle["inventory_manifest"]
    _check_strict_id_field(inv["inventory_id"], INV_ID_RE, "inventory_id")
    _check_strict_id_field(inv["m0_generation_id"], M0_GEN_RE, "inventory m0_generation_id")
    _check_strict_id_field(inv["derivation_version"], DERIV_VER_RE, "inventory derivation_version")
    gen = inv["m0_generation_id"]
    if gen not in by_gen:
        fail("inventory generation not in manifests")
    sealed = by_gen[gen]
    if sealed["immutability_state"] != "sealed_immutable":
        fail("inventory must reference sealed generation")
    sealed_file_cat = {f["filename"]: f["category"] for f in sealed["files"]}

    # count reconciliation per file + category consistency + quarantined classification + strict field hygiene
    counts: dict[str, int] = {}
    entries_by_id: dict[str, dict[str, Any]] = {}
    for e in inv["entries"]:
        sid = e["source_id"]
        if sid in entries_by_id:
            fail(f"duplicate inventory source_id {sid}")
        validate_safe_relpath(e["filename"], f"inventory entry {sid} filename")
        if not has_visible_text(e["category"]):
            fail(f"blank or invalid category for inventory entry {sid}")
        if e["filename"] in sealed_file_cat and e["category"] != sealed_file_cat[e["filename"]]:
            fail(f"inventory category mismatch for {sid}: {e['category']!r} != {sealed_file_cat[e['filename']]!r}")
        if e["disposition"] == "deleted_tombstone":
            _check_strict_id_field(e["deletion_request_id"], DEL_REQ_RE, "deletion_request_id")
        else:
            sel = e["selector_identity"]
            if not is_valid_strict_identifier(sel["actor_id"]):
                fail(f"invalid selector_identity.actor_id for {sid}")
            if sel["model_version"] is not None and not is_valid_strict_identifier(sel["model_version"]):
                fail(f"invalid selector_identity.model_version for {sid}")
            if not has_visible_text(e["selection_rationale_code"]):
                fail(f"blank or invalid selection_rationale_code for {sid}")
            dm = e["detection_method"]
            if not is_valid_strict_identifier(dm["scanner_id"]):
                fail(f"invalid detection_method.scanner_id for {sid}")
            if not is_valid_strict_identifier(dm["scanner_version"]):
                fail(f"invalid detection_method.scanner_version for {sid}")
            _check_strict_id_field(dm["ruleset_hash"], SHA_RE, "ruleset_hash")
            if e["disposition"] == "quarantined_sensitive" and e["coarse_classification"] is None:
                fail(f"quarantined_sensitive entry missing coarse_classification for {sid}")
        entries_by_id[sid] = e
        counts[e["filename"]] = counts.get(e["filename"], 0) + 1

    for f in sealed["files"]:
        if counts.get(f["filename"], 0) != f["record_count"]:
            fail(f"inventory count reconciliation failed for {f['filename']}: {counts.get(f['filename'], 0)} != {f['record_count']}")
    if set(counts) != set(sealed_file_cat):
        fail("inventory filenames do not match sealed manifest")

    # Approval ID registry (R8-P1-05, R10-02): NFC+casefold canonicalization & uniqueness across actions, episodes, and targets.
    approval_registry: dict[str, tuple[str, str, str]] = {}

    def register_approval(
        aid: Any,
        action_kind: str,
        target_id: str,
        label: str,
        source_id: str | None = None,
    ) -> None:
        if not is_valid_approval_id(aid):
            fail(f"blank or invalid human_approval_id in {label}: {aid!r}")
        canon = canonical_approval_id(aid)
        scope_detail = source_id if source_id is not None else target_id
        key = (action_kind, target_id, scope_detail)
        if canon in approval_registry and approval_registry[canon] != key:
            prev = approval_registry[canon]
            if action_kind == "sanitized_exception" and prev[0] == "sanitized_exception":
                if prev[2] != scope_detail:
                    fail(f"approval ID reuse across distinct sources: {aid} (canonical={canon})")
                if prev[1] != target_id:
                    fail(f"approval ID reuse across distinct episodes for same source: {aid} (source={scope_detail}, canonical={canon})")
            fail(f"approval ID reuse across distinct actions/targets: {aid} (canonical={canon})")
        approval_registry[canon] = key

    def check_source_ref_fields(ref: dict[str, Any], label: str) -> None:
        validate_safe_relpath(ref["filename"], f"{label} filename")
        if not is_valid_strict_identifier(ref["source_id"]):
            fail(f"invalid source_id in {label}: {ref['source_id']!r}")
        if not has_visible_text(ref["category"]):
            fail(f"invalid category in {label}: {ref['category']!r}")
        if ref["conversation_id"] is not None and not is_valid_strict_identifier(ref["conversation_id"]):
            fail(f"invalid conversation_id in {label}: {ref['conversation_id']!r}")
        if ref["uuid"] is not None and not is_valid_strict_identifier(ref["uuid"]):
            fail(f"invalid uuid in {label}: {ref['uuid']!r}")

    # M2 disposition eligibility pre-pass (so via_m1 rejection reason is M2, not M1)
    for _fact in bundle["m2_facts"]:
        for _ref in _fact["provenance"]["m0_source_refs"]:
            check_source_ref_fields(_ref, f"M2 {_fact['fact_id']} ref")
            _e = entries_by_id.get(_ref.get("source_id")) if isinstance(_ref, dict) else None
            if _e is not None and _e["disposition"] not in ELIGIBLE:
                _ok = False
                if _e["disposition"] == "quarantined_sensitive" and _fact["curation_mode"] == "via_m1":
                    for _eid in _fact["provenance"]["m1_episode_ids"]:
                        _ep = next((x for x in bundle["m1_episodes"] if x["record_id"] == _eid), None)
                        _exc = _ep.get("sanitized_exception") if isinstance(_ep, dict) else None
                        if (
                            isinstance(_exc, dict)
                            and _exc.get("sanitized_from") == _ref["source_id"]
                            and is_valid_approval_id(_exc.get("human_approval_id"))
                            and _ref["source_id"] in [r.get("source_id") for r in _ep["m0_source_refs"]]
                        ):
                            _ok = True
                if not _ok:
                    for _eid in _fact["provenance"]["m1_episode_ids"]:
                        _ep = next((x for x in bundle["m1_episodes"] if x["record_id"] == _eid), None)
                        _exc = _ep.get("sanitized_exception") if isinstance(_ep, dict) else None
                        if isinstance(_exc, dict) and _exc.get("sanitized_from") not in [r.get("source_id") for r in _ep["m0_source_refs"]]:
                            fail(f"sanitized exception source not in episode refs: {_exc.get('sanitized_from')}")
                    fail(f"M2 eligibility rejected: disposition {_e['disposition']} for {_ref['source_id']} in {_fact['curation_mode']} mode (fail closed, included only)")

    # M1 eligibility + provenance
    m1_by_id: dict[str, dict[str, Any]] = {}
    for ep in bundle["m1_episodes"]:
        _check_strict_id_field(ep["record_id"], M1_ID_RE, "M1 record_id")
        _check_strict_id_field(ep["m0_generation_id"], M0_GEN_RE, "M1 m0_generation_id")
        _check_strict_id_field(ep["derivation_version"], DERIV_VER_RE, "M1 derivation_version")
        if not has_visible_text(ep["summary"]):
            fail(f"blank or invalid summary for {ep['record_id']}")
        _exc = ep.get("sanitized_exception")
        if isinstance(_exc, dict):
            _aid = _exc.get("human_approval_id")
            if not is_valid_approval_id(_aid):
                fail(f"blank or invalid human_approval_id in sanitized exception: {_aid!r}")
            _sf = _exc.get("sanitized_from")
            if not is_valid_strict_identifier(_sf):
                fail(f"invalid sanitized_from in sanitized exception: {_sf!r}")
            if not is_valid_strict_identifier(_exc.get("approver")):
                fail(f"invalid approver in sanitized exception for {ep['record_id']}")
            if _sf not in [r.get("source_id") for r in ep["m0_source_refs"] if isinstance(r, dict)]:
                fail(f"sanitized exception source not in episode refs: {_sf}")
            if _sf not in entries_by_id or entries_by_id[_sf]["disposition"] != "quarantined_sensitive":
                fail(f"sanitized exception source not quarantined_sensitive: {_sf}")
            register_approval(_aid, "sanitized_exception", ep["record_id"], f"sanitized exception ({ep['record_id']})", source_id=_sf)
        m1_by_id[ep["record_id"]] = ep
        if ep["m0_generation_id"] != gen:
            fail("M1 generation mismatch")
        flags = ep["untrusted_content_flags"]
        if len(flags) != len(set(flags)):
            fail(f"duplicate untrusted_content_flags for {ep['record_id']}")
        if "none" in flags and len(flags) > 1:
            fail(f"untrusted_content_flags none is exclusive for {ep['record_id']}")
        _refs = [r.get("source_id") for r in ep["m0_source_refs"] if isinstance(r, dict)]
        if len(_refs) != len(set(_refs)):
            fail(f"duplicate refs within M1 record {ep['record_id']}")
        for ref in ep["m0_source_refs"]:
            check_source_ref_fields(ref, f"M1 {ep['record_id']} ref")
            sid = ref["source_id"]
            if sid not in entries_by_id:
                fail(f"M1 source not in inventory: {sid}")
            entry = entries_by_id[sid]
            if ref["filename"] != entry["filename"] or ref["category"] != entry["category"]:
                fail(f"M1 provenance metadata mismatch for {sid}")
            disp = entry["disposition"]
            if disp in ELIGIBLE:
                continue
            exc = ep["sanitized_exception"]
            if disp == "quarantined_sensitive" and isinstance(exc, dict) and exc.get("sanitized_from") == sid and is_valid_approval_id(exc.get("human_approval_id")):
                continue
            fail(f"M1 eligibility rejected: disposition {disp} for {sid} without approved exception")

    # M2 provenance consistency + freshness + lifecycle invariants
    _fact_by_id = {f["fact_id"]: f for f in bundle["m2_facts"]}
    for fact in bundle["m2_facts"]:
        fid = fact["fact_id"]
        _check_strict_id_field(fid, M2_ID_RE, "M2 fact_id")
        if not has_visible_text(fact["topic"]):
            fail(f"blank or invalid topic for {fid}")
        if not has_visible_text(fact["statement"]):
            fail(f"blank or invalid statement for {fid}")
        prov = fact["provenance"]
        _check_strict_id_field(prov["m0_generation_id"], M0_GEN_RE, "M2 m0_generation_id")
        if prov["m0_generation_id"] != gen:
            fail("M2 generation mismatch")
        for ref in prov["m0_source_refs"]:
            sid = ref["source_id"]
            if sid not in entries_by_id:
                fail(f"M2 source not in inventory: {sid}")
            entry = entries_by_id[sid]
            if ref["filename"] != entry["filename"] or ref["category"] != entry["category"]:
                fail(f"M2 provenance metadata mismatch for {sid}")
            if entry["disposition"] not in ELIGIBLE:
                _ok = False
                if entry["disposition"] == "quarantined_sensitive" and fact["curation_mode"] == "via_m1":
                    for _eid in prov["m1_episode_ids"]:
                        _ep = m1_by_id.get(_eid)
                        _exc = _ep.get("sanitized_exception") if isinstance(_ep, dict) else None
                        if isinstance(_exc, dict) and _exc.get("sanitized_from") == sid and is_valid_approval_id(_exc.get("human_approval_id")):
                            _ok = True
                if not _ok:
                    fail(f"M2 eligibility rejected: disposition {entry['disposition']} for {sid} in {fact['curation_mode']} mode (fail closed, included only)")
        _mrefs = [r.get("source_id") for r in prov["m0_source_refs"] if isinstance(r, dict)]
        if len(_mrefs) != len(set(_mrefs)):
            fail(f"duplicate refs within M2 record {fid}")
        for eid in prov["m1_episode_ids"]:
            _check_strict_id_field(eid, M1_ID_RE, "M1 episode ref")
        if len(prov["m1_episode_ids"]) != len(set(prov["m1_episode_ids"])):
            fail(f"duplicate m1_episode_ids within M2 record {fid}")
        if fact["curation_mode"] == "via_m1":
            if not prov["m1_episode_ids"]:
                fail("via_m1 fact missing m1_episode_ids")
            cited_refs = []
            for eid in prov["m1_episode_ids"]:
                if eid not in m1_by_id:
                    fail(f"M2 cites unknown M1 episode {eid}")
                cited_refs.extend(m1_by_id[eid]["m0_source_refs"])
            for ref in prov["m0_source_refs"]:
                if ref not in cited_refs:
                    fail(f"M1/M2 provenance metadata mismatch for {ref['source_id']}")
        else:
            if prov["m1_episode_ids"]:
                fail("direct_m0_audit fact must have empty m1_episode_ids")

        # scope-specific TTL
        scope = fact["scope"]
        ttl = fact["ttl_days"]
        scope_kind, _scope_target = parse_scope(scope, fid, fail_fn=fail)
        if not is_int(ttl) or ttl < 1:
            fail(f"invalid ttl_days for {fid}: {ttl!r}")
        if scope_kind == "environment" and ttl > 90:
            fail(f"environment fact TTL must be <=90 days for {fid}")
        elif scope_kind in ("repo", "project") and ttl > 365:
            fail(f"repo/project fact TTL must be <=365 days for {fid}")

        ver = fact["verification"]
        # R8-P1-07: universal watched path syntax check across ALL lifecycle states and ALL scopes.
        _validate_watched_file_hashes(ver["watched_file_hashes"], fid, require_nonempty=False, fail_fn=fail)

        v_dt: datetime | None = None
        if ver.get("verified_at") is not None:
            try:
                v_dt = parse_rfc3339(ver["verified_at"]).astimezone(timezone.utc)
            except ValueError as e:
                fail(f"invalid verified_at timestamp for {fid}: {e}")
            if v_dt.tzinfo is None or v_dt.utcoffset() is None:
                fail(f"missing timezone in verified_at for {fid}")

        if ver["method"] == "none" and ver.get("verified_at") is not None:
            fail(f"method none cannot carry verified_at for {fid}")

        exp_raw = fact.get("expires_at")
        if fact["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
            if ver["method"] == "none" or not ver["verified_at"] or not is_valid_evidence_ref(ver["evidence_ref"]):
                fail(f"missing Repo freshness evidence for {fid}")
            if exp_raw is None:
                fail(f"missing expires_at for {fid}")
            try:
                exp_dt = parse_rfc3339(exp_raw).astimezone(timezone.utc)
            except ValueError as e:
                fail(f"invalid expires_at timestamp for {fid}: {e}")
            assert v_dt is not None
            if exp_dt != v_dt + timedelta(days=ttl):
                fail(f"expires_at inconsistent with verified_at+ttl_days for {fid}")
            if scope_kind in ("repo", "project"):
                if not ver["repo_head"]:
                    fail(f"missing Repo freshness evidence for {fid}")
                if not isinstance(ver["repo_head"], str) or not GIT_SHA_RE.fullmatch(ver["repo_head"]):
                    fail(f"invalid repo_head format for {fid}")
                if not ver["watched_file_hashes"]:
                    fail(f"empty watched_file_hashes for {fid}")
            elif ver["repo_head"] is not None and (not isinstance(ver["repo_head"], str) or not GIT_SHA_RE.fullmatch(ver["repo_head"])):
                fail(f"invalid repo_head format for {fid}")
        else:
            if ver["evidence_ref"] is not None and not is_valid_evidence_ref(ver["evidence_ref"]):
                fail(f"invalid evidence_ref for {fid}")
            if ver["repo_head"] is not None and (not isinstance(ver["repo_head"], str) or not GIT_SHA_RE.fullmatch(ver["repo_head"])):
                fail(f"invalid repo_head format for {fid}")
            if ver["method"] != "none":
                # R10-04 / Neon P2-03 fail-closed Stage 2 rule: ANY non-active fact with non-none method requires full evidence + explicit expires_at.
                if scope_kind == "environment":
                    if ver["method"] not in ("live_env_probe", "human_attestation"):
                        fail(f"environment fact requires live_env_probe/human_attestation evidence for {fid}")
                elif ver["method"] != "git_head_check":
                    fail(f"{scope_kind} fact requires git_head_check evidence for {fid}")
                if not is_valid_evidence_ref(ver["evidence_ref"]):
                    fail(f"missing evidence_ref for {fid}")
                if scope_kind in ("repo", "project"):
                    if not ver["repo_head"]:
                        fail(f"missing repo_head for {fid}")
                    if not ver["watched_file_hashes"]:
                        fail(f"empty watched_file_hashes for {fid}")
                if v_dt is None:
                    fail(f"candidate with non-none verification method requires verified_at for {fid}")
                if exp_raw is None:
                    fail(
                        f"candidate with non-none verification method requires explicit expires_at for {fid} "
                        f"(no normative audit TTL defined; fail closed)"
                    )
            if v_dt is None and exp_raw is not None:
                fail(f"expires_at present without verified_at for {fid}")
            if v_dt is not None and exp_raw is not None:
                try:
                    exp_dt = parse_rfc3339(exp_raw).astimezone(timezone.utc)
                except ValueError as e:
                    fail(f"invalid expires_at timestamp for {fid}: {e}")
                if exp_dt != v_dt + timedelta(days=ttl):
                    fail(f"expires_at inconsistent with verified_at+ttl_days for {fid}")

        if fact["lifecycle_status"] == "promoted_to_control_plane":
            link = fact["control_plane_link"]
            if not isinstance(link, dict) or link.get("back_reference_present") is not True or link.get("link_status") != "promoted_active":
                fail("promoted fact missing D-06 back-reference link")

        if isinstance(fact["tombstone"], dict):
            tb = fact["tombstone"]
            if not has_visible_text(tb.get("reason")):
                fail(f"blank or invalid tombstone reason for {fid}")
            register_approval(tb.get("human_approval_id"), "tombstone", fid, f"tombstone ({fid})")

        if isinstance(fact["control_plane_link"], dict):
            cl = fact["control_plane_link"]
            validate_safe_relpath(cl.get("file_path"), f"control_plane_link.file_path for {fid}")
            if not has_visible_text(cl.get("rule_id")):
                fail(f"blank or invalid control_plane_link.rule_id for {fid}")
            register_approval(cl.get("human_approval_id"), "control_plane_link", fid, f"control_plane_link ({fid})")

        # RT-04 & R8-P2-03 lifecycle cross-field invariants
        if (fact["lifecycle_status"] == "tombstoned") != isinstance(fact["tombstone"], dict):
            fail(f"tombstone/lifecycle inconsistency for {fid}")
        if fact["lifecycle_status"] == "superseded" and fact["superseded_by"] is None:
            fail(f"superseded fact missing superseded_by for {fid}")
        if fact["lifecycle_status"] != "superseded" and fact["superseded_by"] is not None:
            fail(f"non-superseded fact carries supersession link for {fid}")
        if fact["superseded_by"] is not None:
            target_id = fact["superseded_by"]
            _check_strict_id_field(target_id, M2_ID_RE, "superseded_by")
            if target_id == fid:
                fail(f"superseded_by self-reference for {fid}")
            if target_id not in _fact_by_id:
                fail(f"superseded_by nonexistent target for {fid}")
            target_fact = _fact_by_id[target_id]
            if target_fact["lifecycle_status"] == "tombstoned":
                fail(f"superseded_by references tombstoned target {target_id} for {fid}")
            if target_fact["historical_validity"] == "refuted_historical":
                fail(f"superseded_by references refuted_historical target {target_id} for {fid}")

        # historical/lifecycle compatibility matrix (R8-P2-03: unconfirmed_claim + historically_valid rejected)
        _compat = {
            "confirmed_historical": None,
            "unconfirmed_claim": {"candidate", "unverified", "needs_human_review", "stale", "superseded", "tombstoned"},
            "refuted_historical": {"candidate", "unverified", "needs_human_review", "stale", "superseded", "tombstoned"},
        }
        _allowed = _compat.get(fact["historical_validity"])
        if _allowed is not None and fact["lifecycle_status"] not in _allowed:
            fail(f"historical/lifecycle incompatibility for {fid}")

        # scope-specific verification evidence for current/promoted
        if fact["lifecycle_status"] in ("verified_current", "promoted_to_control_plane"):
            if scope_kind == "repo" and ver["method"] != "git_head_check":
                fail(f"repo fact requires git_head_check evidence for {fid}")
            if scope_kind == "environment" and ver["method"] not in ("live_env_probe", "human_attestation"):
                fail(f"environment fact requires live_env_probe/human_attestation evidence for {fid}")
            if scope_kind == "project" and ver["method"] != "git_head_check":
                fail(f"project fact requires git_head_check evidence for {fid}")

        _link = fact["control_plane_link"]
        if isinstance(_link, dict):
            if _link["link_status"] == "promoted_active" and fact["lifecycle_status"] != "promoted_to_control_plane":
                fail(f"promoted_active link/lifecycle inconsistency for {fid}")
            if _link["link_status"] == "demoted_historical" and fact["lifecycle_status"] not in ("historically_valid", "superseded", "stale"):
                fail(f"demoted_historical link/lifecycle inconsistency for {fid}")

    _sup = {f["fact_id"]: f["superseded_by"] for f in bundle["m2_facts"] if f["superseded_by"]}
    for _start in _sup:
        _seen: set[str] = set()
        _cur = _start
        while _cur in _sup:
            if _cur in _seen:
                fail(f"supersession cycle detected at {_cur}")
            _seen.add(_cur)
            _cur = _sup[_cur]

    # retrieval isolation + Policy A + TTL/expiry/scope enforcement (R8-P1-03, R8-P1-06)
    m1_ids = {ep["record_id"] for ep in bundle["m1_episodes"]}
    for env in bundle["retrieval_envelopes"]:
        eid_env = env["envelope_id"]
        _check_strict_id_field(eid_env, ENV_ID_RE, "envelope_id")
        qscope = env["query_scope"]
        if not is_valid_strict_identifier(qscope):
            fail(f"invalid query_scope for {eid_env}: {qscope!r}")
        env_retrieved_at = parse_rfc3339(env["retrieved_at"]).astimezone(timezone.utc)
        if env["caller_context"] == "ordinary_agent" and env["source_tier"] != "M2":
            fail("retrieval context isolation: ordinary_agent may only retrieve M2")
        if env["caller_context"] == "derivation_curator" and env["source_tier"] == "M1":
            fail("retrieval context isolation: derivation_curator may not retrieve M1 via envelope")
        # R10-06: validate query_scope syntax and caller authorization even when payload is empty.
        if env["caller_context"] in ("ordinary_agent", "derivation_curator"):
            if SCOPE_RE.fullmatch(qscope) is None:
                fail(f"invalid or unauthorized query_scope for {eid_env} ({env['caller_context']}): {qscope!r}")
        else:
            if SCOPE_RE.fullmatch(qscope) is None and AUDIT_SCOPE_RE.fullmatch(qscope) is None:
                fail(f"invalid query_scope for {eid_env} ({env['caller_context']}): {qscope!r}")
        seen_payload_ids: set[tuple[str, str]] = set()
        for idx, item in enumerate(env["payload"]):
            if item.get("normative") is not False:
                fail(f"retrieval payload isolation: {eid_env}.payload[{idx}] normative must be false")
            has_fact = "fact_id" in item
            has_rec = "record_id" in item
            if has_fact and has_rec:
                fail(f"retrieval payload isolation: mixed M1/M2 classification in {eid_env}.payload[{idx}]")
            if not has_fact and not has_rec:
                fail(f"retrieval payload isolation: missing record classification in {eid_env}.payload[{idx}]")
            if has_rec:
                rid = item["record_id"]
                _check_strict_id_field(rid, M1_ID_RE, "payload record_id")
                if env["source_tier"] != "M1":
                    fail(f"retrieval payload isolation: M1 record {rid} inside {env['source_tier']} envelope")
                if env["caller_context"] in ("ordinary_agent", "derivation_curator"):
                    fail(f"retrieval payload isolation: M1 record {rid} forbidden in {env['caller_context']} context")
                if rid not in m1_ids:
                    fail(f"retrieval payload isolation: unknown/forged M1 record_id {rid}")
                if ("M1", rid) in seen_payload_ids:
                    fail(f"retrieval payload isolation: duplicate canonical M1 record_id {rid} in {eid_env}")
                seen_payload_ids.add(("M1", rid))
            else:
                fid = item["fact_id"]
                _check_strict_id_field(fid, M2_ID_RE, "payload fact_id")
                if env["source_tier"] != "M2":
                    fail(f"retrieval payload isolation: M2 fact {fid} inside {env['source_tier']} envelope")
                if fid not in _fact_by_id:
                    fail(f"retrieval payload isolation: unknown/forged M2 fact_id {fid}")
                if ("M2", fid) in seen_payload_ids:
                    fail(f"retrieval payload isolation: duplicate canonical M2 fact_id {fid} in {eid_env}")
                seen_payload_ids.add(("M2", fid))
                target_fact = _fact_by_id[fid]
                if env["caller_context"] in ("ordinary_agent", "derivation_curator"):
                    # Policy A: candidates, tombstoned, superseded, refuted, expired, unconfirmed are rejected.
                    require_ttl_eligibility(target_fact, env_retrieved_at, "retrieval")
                    if env["query_scope"] != target_fact["scope"]:
                        fail(f"retrieval scope mismatch: envelope {env['query_scope']!r} != fact {target_fact['scope']!r}")
                else:
                    # Authorized audit_hunt path: candidates use separate Policy A audit_candidate contract.
                    if target_fact["lifecycle_status"] == "candidate":
                        require_ttl_eligibility(target_fact, env_retrieved_at, "audit_candidate")
                    else:
                        require_ttl_eligibility(target_fact, env_retrieved_at, "retrieval")
                    if env["query_scope"] != target_fact["scope"] and not AUDIT_SCOPE_RE.fullmatch(env["query_scope"]):
                        fail(f"retrieval scope mismatch: envelope {env['query_scope']!r} incompatible with fact {target_fact['scope']!r}")
    return True


def load_schemas(base: Path) -> dict[str, Any]:
    schemas: dict[str, Any] = {}
    for name in SCHEMA_NAMES:
        p = base / "schemas" / name
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            fail(f"{name}: $schema URI mismatch")
        if data.get("$id") != f"https://ai-memory.spec/schemas/{name}":
            fail(f"{name}: $id URI mismatch")
        audit_schema(data)
        schemas[name] = data
    return schemas


def _shift_expires_at(verified_at_raw: str, ttl_days: int) -> str:
    dt = parse_rfc3339(verified_at_raw).astimezone(timezone.utc) + timedelta(days=ttl_days)
    if "." in verified_at_raw:
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def negative_tests(bundle: dict[str, Any], schemas: dict[str, Any]) -> list[tuple[str, bool, str, str]]:
    tests: list[tuple[str, Callable[[dict[str, Any]], Any], str]] = []

    def add(name: str, mut: Callable[[dict[str, Any]], Any], reason: str) -> None:
        tests.append((name, mut, reason))

    add("NEG-01 normative true", lambda b: b["m1_episodes"][0].update(normative=True), "const mismatch")
    add("NEG-02 draft sealed_at set", lambda b: b["m0_generation_manifests"][0].update(sealed_at="2026-12-17T00:05:00Z"), "draft manifest sealed_at")
    add("NEG-03 sealed sha mismatch", lambda b: b["m0_generation_manifests"][1]["files"][0].update(m0b_sha256="f" * 64), "sealed SHA-256 mismatch")
    add("NEG-04 inventory count mismatch", lambda b: b["inventory_manifest"]["entries"].pop(), "inventory count reconciliation")
    add("NEG-05 ordinary retrieves M1", lambda b: b["retrieval_envelopes"][0].update(source_tier="M1"), "retrieval context isolation")
    add("NEG-06 promoted without link", lambda b: b["m2_facts"][1].update(control_plane_link=None), "D-06 back-reference")
    add("NEG-07 sanitized checklist false", lambda b: b["m1_episodes"][1]["sanitized_exception"]["checklist_completed"].update(full_secret_removed=False), "oneOf must match exactly one")
    add("NEG-08 additional property", lambda b: b["m2_facts"][0].update(extra=1), "additional property")
    add("NEG-09 basis value lost", lambda b: [f.update(record_count_basis="mechanical_count") for f in b["m0_generation_manifests"][0]["files"]], "record_count_basis")
    add("NEG-10 oneOf zero-branch tombstone", lambda b: b["inventory_manifest"]["entries"][-1].update(selector_identity={"actor_type": "human", "actor_id": "x", "model_version": None}), "oneOf must match exactly one")
    # disposition eligibility: point M1 ref at each non-included disposition
    disp_to_src: dict[str, dict[str, Any]] = {}
    for e in bundle["inventory_manifest"]["entries"]:
        disp_to_src.setdefault(e["disposition"], e)
    for disp in ALL_DISPOSITIONS:
        if disp == "included":
            continue
        entry = disp_to_src[disp]

        def make(entry: dict[str, Any] = entry) -> Callable[[dict[str, Any]], Any]:
            def mut(b: dict[str, Any]) -> None:
                b["m1_episodes"][0]["m0_source_refs"] = [
                    {"filename": entry["filename"], "category": entry["category"], "source_id": entry["source_id"], "conversation_id": None, "uuid": None, "timestamp": None}
                ]
                b["m1_episodes"][0]["sanitized_exception"] = None

            return mut

        add(f"NEG-DISP-{disp}", make(), "M1 eligibility rejected")
    add("NEG-DIR-PERM", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(m0b_directory_permissions="0777"), "pattern mismatch")
    add("NEG-FILE-PERM", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(m0b_permissions="0644"), "pattern mismatch")
    add("NEG-SHA-INVALID", lambda b: b["m0_generation_manifests"][1]["files"][0].update(m0a_sha256="XYZ"), "pattern mismatch")
    add("NEG-WATCHED-EMPTY", lambda b: b["m2_facts"][0]["verification"].update(watched_file_hashes=[]), "empty watched_file_hashes")
    add("NEG-WATCHED-MALFORMED", lambda b: b["m2_facts"][0]["verification"].update(watched_file_hashes=[{"path": "AGENTS.md", "sha256": "nope"}]), "pattern mismatch")
    add("NEG-FRESHNESS-MISSING", lambda b: b["m2_facts"][0]["verification"].update(repo_head=None), "missing Repo freshness")
    add("NEG-M1M2-MISMATCH", lambda b: b["m2_facts"][0]["provenance"]["m0_source_refs"][0].update(uuid="different-uuid"), "M1/M2 provenance metadata mismatch")
    add("NEG-M2-META-MISMATCH", lambda b: b["m2_facts"][2]["provenance"]["m0_source_refs"][0].update(filename="memory_coding.json"), "M2 provenance metadata mismatch")
    add("NEG-MALFORMED-NESTED", lambda b: b["m2_facts"][0].update(verification="oops"), "type mismatch")
    add("NEG-MALFORMED-ENTRIES", lambda b: b["inventory_manifest"].update(entries="oops"), "type mismatch")
    add("NEG-MALFORMED-REF", lambda b: b["m1_episodes"][0].update(m0_source_refs=[42]), "type mismatch")
    add("NEG-DUP-GENERATION", lambda b: b["m0_generation_manifests"][2].update(m0_generation_id="m0-gen-0002"), "duplicate generation id")
    add("NEG-DUP-M2", lambda b: b["m2_facts"][1].update(fact_id="m2-0001-0001"), "duplicate M2 fact id")
    add("NEG-DUP-M1", lambda b: b["m1_episodes"][1].update(record_id="m1-0001-0001"), "duplicate M1 episode id")
    add("NEG-DUP-SOURCE", lambda b: b["inventory_manifest"]["entries"][1].update(source_id="src-0001"), "duplicate inventory source id")
    add("NEG-DUP-ENVELOPE", lambda b: b["retrieval_envelopes"][1].update(envelope_id="env-0001-0001"), "duplicate retrieval envelope id")
    add("NEG-BUNDLE-VERSION", lambda b: b.update(bundle_version="9.9.9"), "const mismatch")
    add("NEG-BUNDLE-FLAG-TYPE", lambda b: b.update(synthetic_fixture="yes"), "type mismatch")
    add("NEG-BUNDLE-MISSING-SECTION", lambda b: b.pop("m2_facts"), "missing required")
    add("NEG-BUNDLE-EXTRA-PROPERTY", lambda b: b.update(extra_section=[]), "additional property")
    add("NEG-NONREF-SEALED-COUNT", lambda b: b["m0_generation_manifests"][2]["files"][0].update(record_count=42), "non-referenced sealed manifest count disagreement")
    add("NEG-DUP-FILENAME", lambda b: b["m0_generation_manifests"][2]["files"][1].update(filename="memory_coding.json"), "duplicate filename")
    add("NEG-STORAGE-M0A-UNENCRYPTED", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(m0a_encrypted_volume=False), "const mismatch")
    add("NEG-STORAGE-M0B-UNENCRYPTED", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(m0b_encrypted_volume=False), "const mismatch")
    add("NEG-STORAGE-CLOUD-SYNC", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(cloud_sync_excluded=False), "const mismatch")
    add("NEG-PURGED-GENERATION", lambda b: b["m0_generation_manifests"][1].update(immutability_state="purged_generation"), "enum mismatch")
    add("NEG-NESTED-SYNTHETIC-FLAG", lambda b: b["m0_generation_manifests"][1].update(synthetic_fixture=False), "additional property")
    add("NEG-NESTED-SYNTHETIC-FLAG-INV", lambda b: b["inventory_manifest"].update(synthetic_fixture=False), "additional property")
    add("NEG-TTL-ENV-TOO-LONG", lambda b: b["m2_facts"][0].update(scope="environment:mcp", ttl_days=365), "environment fact TTL")
    add("NEG-TTL-REPO-TOO-LONG", lambda b: b["m2_facts"][0].update(ttl_days=999), "repo/project fact TTL")
    add("NEG-SCOPE-BARE-REPO", lambda b: b["m2_facts"][0].update(scope="repo", ttl_days=9999), "pattern mismatch")
    add("NEG-SCOPE-BARE-ENV", lambda b: b["m2_facts"][0].update(scope="environment", ttl_days=9999), "pattern mismatch")
    add("NEG-SCOPE-UNKNOWN-TTL", lambda b: b["m2_facts"][0].update(scope="other:x", ttl_days=9999), "pattern mismatch")
    add("NEG-SCOPE-UNKNOWN-NULL-TTL", lambda b: b["m2_facts"][0].update(scope="other:x", ttl_days=None), "pattern mismatch")
    add("NEG-SCOPE-EMPTY-ID-REPO", lambda b: b["m2_facts"][0].update(scope="repo:", ttl_days=30), "pattern mismatch")
    add("NEG-SCOPE-EMPTY-ID-ENV", lambda b: b["m2_facts"][0].update(scope="environment:", ttl_days=30), "pattern mismatch")
    add("NEG-TTL-REPO-366", lambda b: b["m2_facts"][0].update(scope="repo:demo", ttl_days=366), "repo/project fact TTL")
    add("NEG-TTL-ENV-91", lambda b: b["m2_facts"][0].update(scope="environment:mcp", ttl_days=91), "environment fact TTL")
    add("NEG-TTL-BOOL", lambda b: b["m2_facts"][0].update(ttl_days=True), "type mismatch")
    add("NEG-TTL-NEGATIVE", lambda b: b["m2_facts"][0].update(ttl_days=-1), "minimum")
    add("NEG-TTL-ZERO", lambda b: b["m2_facts"][0].update(ttl_days=0), "minimum")
    add("NEG-VERIFIED-AT-NAIVE", lambda b: b["m2_facts"][0]["verification"].update(verified_at="2026-12-10T12:00:00"), "missing timezone")
    add("NEG-REPO-HEAD-INVALID", lambda b: b["m2_facts"][0]["verification"].update(repo_head="not-a-sha"), "pattern mismatch")
    add("NEG-WATCHED-EMPTY-PATH", lambda b: b["m2_facts"][0]["verification"].update(watched_file_hashes=[{"path": "", "sha256": "a" * 64}]), "minLength")
    add("NEG-WATCHED-DUP-PATH", lambda b: b["m2_facts"][0]["verification"].update(watched_file_hashes=[{"path": "AGENTS.md", "sha256": "a" * 64}, {"path": "AGENTS.md", "sha256": "b" * 64}]), "duplicate watched_file_hashes path")
    # R-01 retrieval payload isolation
    add("NEG-R01-M1-IN-M2-ENV", lambda b: b["retrieval_envelopes"][0]["payload"].__setitem__(0, {"record_id": "m1-0001-0001", "normative": False}), "M1 record")
    add("NEG-R01-M1-IN-ORDINARY", lambda b: b["retrieval_envelopes"][1].update(caller_context="ordinary_agent"), "ordinary_agent may only retrieve M2")
    add("NEG-R01-M1-IN-CURATOR", lambda b: b["retrieval_envelopes"][1].update(caller_context="derivation_curator"), "derivation_curator may not retrieve M1")
    add("NEG-R01-MIXED-PAYLOAD", lambda b: b["retrieval_envelopes"][0]["payload"].append({"record_id": "m1-0001-0001", "normative": False}), "M1 record")
    add("NEG-R01-FORGED-M2-ID", lambda b: b["retrieval_envelopes"][0]["payload"].__setitem__(0, {"fact_id": "m2-9999-9999", "normative": False}), "unknown/forged M2 fact_id")
    add("NEG-R01-MISSING-CLASS", lambda b: b["retrieval_envelopes"][0]["payload"].__setitem__(0, {"normative": False}), "oneOf")
    add("NEG-R01A-DUP-M1-ID", lambda b: b["retrieval_envelopes"][1]["payload"].append({"record_id": "m1-0001-0001", "normative": False}), "duplicate canonical M1 record_id")
    add("NEG-R01A-DUP-M2-ID", lambda b: b["retrieval_envelopes"][0]["payload"].append({"fact_id": "m2-0001-0001", "normative": False}), "duplicate canonical M2 fact_id")
    add("NEG-R01C-M2-EXTRA-FIELD", lambda b: b["retrieval_envelopes"][0]["payload"][0].update(extra="x"), "oneOf")
    add("NEG-R01C-M1-EXTRA-FIELD", lambda b: b["retrieval_envelopes"][1]["payload"][0].update(extra="x"), "oneOf")
    # R-02 boolean const type confusion
    add("NEG-R02-M1-NORMATIVE-INT0", lambda b: b["m1_episodes"][0].update(normative=0), "const mismatch")
    add("NEG-R02-M2-NORMATIVE-INT0", lambda b: b["m2_facts"][0].update(normative=0), "const mismatch")
    add("NEG-R02-STORAGE-INT1", lambda b: b["m0_generation_manifests"][1]["storage_compliance"].update(m0a_encrypted_volume=1), "const mismatch")
    add("NEG-R02-CHECKLIST-INT1", lambda b: b["m1_episodes"][1]["sanitized_exception"].update(checklist_completed=1), "oneOf")
    # R-03 candidate naive timestamp
    add("NEG-R03-CANDIDATE-NAIVE-TS", lambda b: b["m2_facts"][1]["verification"].update(verified_at="2026-12-10T12:00:00"), "missing timezone")
    add("NEG-R03-CANDIDATE-MALFORMED-TS", lambda b: b["m2_facts"][1]["verification"].update(verified_at="not-a-timestamp"), "invalid date-time")
    add("NEG-R03-PROMOTED-NAIVE-TS", lambda b: b["m2_facts"][0]["verification"].update(verified_at="2026-12-10T12:00:00"), "missing timezone")
    # R-03 strict RFC 3339 profile: reproduced bypasses (Stage 1 format assertion)
    for tname, val, reason in [
        ("NAIVE", "2026-12-10T12:00:00", "missing timezone"),
        ("COMMA-DECIMAL", "2026-12-10T12:00:00,5Z", "invalid RFC 3339 date-time syntax"),
        ("COMPACT-OFFSET", "2026-12-10T12:00:00+0800", "invalid RFC 3339 date-time syntax"),
        ("HOUR-ONLY-OFFSET", "2026-12-10T12:00:00+08", "invalid RFC 3339 date-time syntax"),
        ("SECONDS-OFFSET", "2026-12-10T12:00:00+08:00:00", "invalid RFC 3339 date-time syntax"),
        ("SPACE-SEPARATOR", "2026-12-10 12:00:00Z", "invalid RFC 3339 date-time syntax"),
        ("DATE-ONLY", "2026-12-10", "invalid RFC 3339 date-time syntax"),
        ("NO-SECONDS", "2026-12-10T12:00Z", "invalid RFC 3339 date-time syntax"),
        ("EMPTY-FRACTION", "2026-12-10T12:00:00.Z", "invalid RFC 3339 date-time syntax"),
        ("LOWERCASE-Z", "2026-12-10T12:00:00z", "invalid RFC 3339 date-time syntax"),
        ("MALFORMED", "not-a-timestamp", "invalid RFC 3339 date-time syntax"),
        ("FEB-30", "2026-02-30T00:00:00Z", "invalid RFC 3339 calendar/time value"),
        ("MONTH-13", "2026-13-01T00:00:00Z", "invalid RFC 3339 calendar/time value"),
        ("HOUR-24", "2026-12-10T24:00:00Z", "invalid RFC 3339 calendar/time value"),
        ("MINUTE-60", "2026-12-10T12:60:00Z", "invalid RFC 3339 calendar/time value"),
        ("LEAP-SECOND-60", "2026-12-31T23:59:60Z", "invalid RFC 3339 calendar/time value"),
        ("OFFSET-HOUR-24", "2026-12-10T12:00:00+24:00", "invalid RFC 3339 offset"),
        ("OFFSET-MINUTE-60", "2026-12-10T12:00:00-05:60", "invalid RFC 3339 offset"),
    ]:
        add(f"NEG-R03-VERIFIED-AT-{tname}", lambda b, val=val: b["m2_facts"][0]["verification"].update(verified_at=val), reason)
        add(f"NEG-R03-RETRIEVED-AT-{tname}", lambda b, val=val: b["retrieval_envelopes"][0].update(retrieved_at=val), reason)
    results: list[tuple[str, bool, str, str]] = []
    for name, mut, reason in tests:
        b = copy.deepcopy(bundle)
        try:
            mut(b)
            validate_bundle(b, schemas)
            results.append((name, False, "NOT REJECTED", reason))
        except ValidationError as e:
            ok = reason in str(e)
            results.append((name, ok, str(e), reason))
        except Exception as e:
            results.append((name, False, f"uncaught {type(e).__name__}: {e}", reason))
    # unsupported keyword test
    bad = copy.deepcopy(schemas["m1-episode.schema.json"])
    bad["properties"]["summary"]["allOf"] = [{"type": "string"}]
    try:
        audit_schema(bad)
        results.append(("NEG-UNSUPPORTED-KEYWORD", False, "NOT REJECTED", "unsupported schema keyword"))
    except ValidationError as e:
        results.append(("NEG-UNSUPPORTED-KEYWORD", "unsupported schema keyword" in str(e), str(e), "unsupported schema keyword"))
    try:
        validate("x", {"oneOf": [{"type": "string"}, {"type": "string", "minLength": 1}]})
        results.append(("NEG-ONEOF-TWO-BRANCH", False, "NOT REJECTED", "oneOf must match exactly one"))
    except ValidationError as e:
        results.append(("NEG-ONEOF-TWO-BRANCH", "matched 2" in str(e), str(e), "oneOf must match exactly one (matched 2)"))
    try:
        validate(42, {"type": "string", "oneOf": [{"type": "integer"}]})
        results.append(("NEG-ONEOF-SIBLING", False, "NOT REJECTED", "type mismatch"))
    except ValidationError as e:
        results.append(("NEG-ONEOF-SIBLING", "type mismatch" in str(e), str(e), "sibling type mismatch"))
    for name, schema, val, reason in [
        ("NEG-ONEOF-SIBLING-REQUIRED", {"type": "object", "required": ["a"], "oneOf": [{"type": "object"}]}, {}, "missing required"),
        ("NEG-ONEOF-SIBLING-PROPERTIES", {"type": "object", "additionalProperties": False, "properties": {"a": {"type": "string"}}, "oneOf": [{"type": "object"}]}, {"b": 1}, "additional property"),
    ]:
        try:
            validate(val, schema)
            results.append((name, False, "NOT REJECTED", reason))
        except ValidationError as e:
            results.append((name, reason in str(e), str(e), reason))
    for name, bad_schema in [
        ("NEG-SCHEMA-MALFORMED-TYPE", {"type": "str"}),
        ("NEG-SCHEMA-MALFORMED-REQUIRED", {"type": "object", "required": "a"}),
        ("NEG-SCHEMA-MALFORMED-PATTERN", {"type": "string", "pattern": "["}),
        ("NEG-SCHEMA-MALFORMED-ENUM", {"enum": []}),
        ("NEG-SCHEMA-NEGATIVE-MINLENGTH", {"type": "string", "minLength": -1}),
        ("NEG-SCHEMA-NEGATIVE-MINITEMS", {"type": "array", "minItems": -1}),
        ("NEG-SCHEMA-BOOL-MINLENGTH", {"type": "string", "minLength": True}),
        ("NEG-SCHEMA-NULL-FORMAT", {"type": "string", "format": None}),
    ]:
        try:
            audit_schema(bad_schema)
            results.append((name, False, "NOT REJECTED", "malformed"))
        except ValidationError as e:
            results.append((name, ("malformed" in str(e) or "unsupported" in str(e)), str(e), "malformed schema declaration"))
    # R-03 accepted forms (positive): must pass the full two-stage gate (r9: keep expires_at = verified_at + ttl_days)
    for tname, val in [
        ("UTC-Z", "2026-12-10T12:00:00Z"),
        ("POS-OFFSET", "2026-12-10T20:00:00+08:00"),
        ("NEG-OFFSET", "2026-12-10T07:00:00-05:00"),
        ("FRACTION-Z", "2026-12-10T12:00:00.123456Z"),
        ("FRACTION-OFFSET", "2026-12-10T20:00:00.5+08:00"),
        ("LEAP-DAY", "2028-02-29T00:00:00Z"),
    ]:
        b = copy.deepcopy(bundle)
        b["m2_facts"][0]["verification"]["verified_at"] = val
        b["m2_facts"][0]["expires_at"] = _shift_expires_at(val, b["m2_facts"][0]["ttl_days"])
        b["retrieval_envelopes"][0]["retrieved_at"] = val
        try:
            validate_bundle(b, schemas)
            results.append((f"POS-R03-{tname}", True, "accepted", "accepted"))
        except ValidationError as e:
            results.append((f"POS-R03-{tname}", False, str(e), "accepted"))
    for val in ["2026-12-10T12:00:00Z", "2026-12-10T20:00:00+08:00", "2026-12-10T07:00:00-05:00"]:
        dt = parse_rfc3339(val)
        ok = dt.tzinfo is not None and dt.utcoffset() is not None
        results.append((f"POS-R03-TZ-AWARE {val}", ok, f"utcoffset={dt.utcoffset()}", "timezone-aware after parse"))
    results.extend(lifecycle_matrix(bundle, schemas))
    results.extend(consumer_gate_tests(bundle, schemas))
    return results


LIFECYCLE_STATES = [
    "candidate",
    "verified_current",
    "historically_valid",
    "unverified",
    "stale",
    "superseded",
    "needs_human_review",
    "promoted_to_control_plane",
    "tombstoned",
]
FRESHNESS_STATES = {"verified_current", "promoted_to_control_plane"}
LIFECYCLE_CASES = [
    ("naive", "2026-12-10T12:00:00"),
    ("malformed", "not-a-timestamp"),
    ("utc_z", "2026-12-17T00:20:00Z"),
    ("pos_offset", "2026-12-17T08:20:00+08:00"),
    ("neg_offset", "2026-12-16T19:20:00-05:00"),
    ("null", None),
    ("missing", KeyError),
]


def lifecycle_expectation(state: str, case: str) -> str | None:
    """Expected outcome per state/case; None means accept, else required error substring."""
    if case == "naive":
        return "missing timezone"
    if case == "malformed":
        return "invalid RFC 3339 date-time syntax"
    if case == "missing":
        return "missing required verified_at"
    if case == "null":
        return "missing Repo freshness" if state in FRESHNESS_STATES else None
    return None


def lifecycle_matrix(bundle: dict[str, Any], schemas: dict[str, Any]) -> list[tuple[str, bool, str, str]]:
    out: list[tuple[str, bool, str, str]] = []
    for state in LIFECYCLE_STATES:
        for case, val in LIFECYCLE_CASES:
            b = copy.deepcopy(bundle)
            fact = b["m2_facts"][1]
            fact["lifecycle_status"] = state
            if state != "promoted_to_control_plane":
                fact["control_plane_link"] = None
            fact["tombstone"] = {"deleted_at": "2026-12-17T00:00:00Z", "reason": "synthetic", "human_approval_id": "APPR-SYN"} if state == "tombstoned" else None
            fact["superseded_by"] = "m2-0001-0001" if state == "superseded" else None
            if val is KeyError:
                del fact["verification"]["verified_at"]
            else:
                fact["verification"]["verified_at"] = val
                if val is None and state not in FRESHNESS_STATES:
                    fact["verification"]["method"] = "none"
                    fact["expires_at"] = None
            exp = lifecycle_expectation(state, case)
            name = f"LC-{state}-{case}"
            try:
                validate_bundle(b, schemas)
                out.append((name, exp is None, "accepted" if exp is None else "NOT REJECTED", exp or "accepted"))
            except ValidationError as e:
                out.append((name, exp is not None and exp in str(e), str(e), exp or "accepted"))
    return out


def consumer_gate_tests(bundle: dict[str, Any], schemas: dict[str, Any]) -> list[tuple[str, bool, str, str]]:
    """R-01: Stage 2 bypass must be non-conforming. Each semantic violation passes
    Stage 1 (schema-only) yet must be rejected by the mandatory two-stage gate."""
    out: list[tuple[str, bool, str, str]] = []
    sem = [
        ("PER-ENVELOPE-DUP-M2", lambda b: b["retrieval_envelopes"][0]["payload"].append({"fact_id": "m2-0001-0001", "normative": False}), "duplicate canonical M2 fact_id"),
        ("PER-ENVELOPE-DUP-M1", lambda b: b["retrieval_envelopes"][1]["payload"].append({"record_id": "m1-0001-0001", "normative": False}), "duplicate canonical M1 record_id"),
        ("M1-IN-M2-NAMESPACE", lambda b: b["retrieval_envelopes"][0]["payload"].__setitem__(0, {"record_id": "m1-0001-0001", "normative": False}), "M1 record"),
        ("M2-IN-M1-NAMESPACE", lambda b: b["retrieval_envelopes"][1]["payload"].__setitem__(0, {"fact_id": "m2-0001-0001", "normative": False}), "M2 fact"),
        ("CALLER-TIER-ISOLATION", lambda b: b["retrieval_envelopes"][0].update(source_tier="M1"), "ordinary_agent may only retrieve M2"),
        ("M1-AUTHZ-CURATOR", lambda b: b["retrieval_envelopes"][1].update(caller_context="derivation_curator"), "derivation_curator may not retrieve M1"),
        ("PROVENANCE-M1M2", lambda b: b["m2_facts"][0]["provenance"]["m0_source_refs"][0].update(uuid="different-uuid"), "M1/M2 provenance metadata mismatch"),
        ("IDENTITY-DUP-FACT", lambda b: b["m2_facts"][1].update(fact_id="m2-0001-0001"), "duplicate M2 fact id"),
        ("FORGED-M2-ID", lambda b: b["retrieval_envelopes"][0]["payload"].__setitem__(0, {"fact_id": "m2-9999-9999", "normative": False}), "unknown/forged M2 fact_id"),
        ("FORGED-M1-ID", lambda b: b["retrieval_envelopes"][1]["payload"].__setitem__(0, {"record_id": "m1-9999-9999", "normative": False}), "unknown/forged M1 record_id"),
    ]
    for tname, mut, reason in sem:
        name = f"NEG-R01-STAGE2-BYPASS-{tname}"
        b = copy.deepcopy(bundle)
        mut(b)
        try:
            r1 = validate_structure(b, schemas)
        except ValidationError as e:
            out.append((name, False, f"Stage 1 unexpectedly rejected: {e}", "Stage 1 PASS"))
            continue
        if r1.full_conformance:
            out.append((name, False, "Stage 1 report claims full conformance", "non-conforming"))
            continue
        try:
            require_full_conformance(r1, b)
            out.append((name, False, "Stage-1-only report accepted", "Stage 2 omitted"))
            continue
        except ValidationError as e:
            if "Stage 2 semantic validation omitted" not in str(e):
                out.append((name, False, str(e), "Stage 2 omitted"))
                continue
        try:
            validate_conformance(b, schemas)
            out.append((name, False, "NOT REJECTED by full gate", reason))
        except ValidationError as e:
            out.append((name, reason in str(e), f"stage1=PASS stage1-only=non-conforming full-gate={e}", reason))
    for tname, rep, reason in [
        ("NO-REPORT", None, "no conformance report"),
        ("STAGE1-ONLY-REPORT", ConformanceReport(True, False), "Stage 2 semantic validation omitted"),
        ("STAGE2-ONLY-REPORT", ConformanceReport(False, True), "Stage 1 structural validation omitted"),
        ("FORGED-FULL-REPORT", ConformanceReport(True, True), "not issued by validate_conformance"),
    ]:
        try:
            require_full_conformance(rep, bundle)
            out.append((f"NEG-R01-GATE-{tname}", False, "NOT REJECTED", reason))
        except ValidationError as e:
            out.append((f"NEG-R01-GATE-{tname}", reason in str(e), str(e), reason))
    src = Path(__file__).read_text(encoding="utf-8")
    n = src.count("issuer=" + "_ISSUER,")  # split literal so this line is not counted
    out.append(("NEG-R01-SINGLE-ISSUER-PATH", n == 1, f"issuer=_ISSUER construction sites: {n}", "exactly one full-conformance issuance site"))
    r = validate_conformance(copy.deepcopy(bundle), schemas)
    out.append(("POS-R01-FULL-GATE", r.full_conformance and require_full_conformance(r, bundle), f"stage1={r.stage1_structural} stage2={r.stage2_semantic}", "full conformance"))
    # F-02: stale-report replay. A valid report for bundle A must not be consumable for bundle B.
    repA = validate_conformance(copy.deepcopy(bundle), schemas)
    bundleA = copy.deepcopy(bundle)
    bundleB = copy.deepcopy(bundle)
    env0 = bundleB["retrieval_envelopes"][0]
    env0["payload"][0] = {"record_id": "m1-0001-0001", "normative": False}
    out.append(("PRECOND-R01-REPLAY-B-IS-INVALID", env0["caller_context"] == "ordinary_agent" and _expect_reject(lambda: validate_conformance(bundleB, schemas), "M1 record"), "bundle B rejected by full gate", "B non-conforming"))
    for tname, tb in [("M1-IN-ORDINARY-ENVELOPE", bundleB), ("VALID-EDIT-DIFFERENT-BUNDLE", _edited_valid(bundle))]:
        try:
            require_full_conformance(repA, tb)
            out.append((f"NEG-R01-REPLAY-{tname}", False, "stale report accepted", "report not bound to this bundle"))
        except ValidationError as e:
            out.append((f"NEG-R01-REPLAY-{tname}", "not bound to this bundle" in str(e), str(e), "report not bound to this bundle"))
    out.append(("POS-R01-REPORT-BOUND-TO-OWN-BUNDLE", require_full_conformance(repA, bundleA), "report accepted for identical bundle", "accepted"))
    for tname, rep2, reason in [
        ("TAMPERED-SNAPSHOT", dataclasses.replace(repA, bundle_snapshot=_canonical_snapshot(bundleB)), "snapshot/digest mismatch"),
        ("TAMPERED-DIGEST", dataclasses.replace(repA, bundle_sha256="0" * 64), "snapshot/digest mismatch"),
        ("SWAPPED-SNAPSHOT-AND-DIGEST", dataclasses.replace(repA, bundle_snapshot=_canonical_snapshot(bundleB), bundle_sha256=_snapshot_sha256(_canonical_snapshot(bundleB))), "not bound to this bundle"),
    ]:
        try:
            require_full_conformance(rep2, bundleA)
            out.append((f"NEG-R01-REPLAY-{tname}", False, "NOT REJECTED", reason))
        except ValidationError as e:
            out.append((f"NEG-R01-REPLAY-{tname}", reason in str(e), str(e), reason))
    out.extend(rt_tests(bundle, schemas))
    return out


def rt_tests(bundle: dict[str, Any], schemas: dict[str, Any]) -> list[tuple[str, bool, str, str]]:
    out: list[tuple[str, bool, str, str]] = []

    def neg(name: str, mut: Callable[[dict[str, Any]], Any], reason: str) -> None:
        b = copy.deepcopy(bundle)
        mut(b)
        try:
            validate_bundle(b, schemas)
            out.append((name, False, "NOT REJECTED", reason))
        except ValidationError as e:
            out.append((name, reason in str(e), str(e), reason))

    def pos(name: str, mut: Callable[[dict[str, Any]], Any]) -> None:
        b = copy.deepcopy(bundle)
        mut(b)
        try:
            validate_bundle(b, schemas)
            out.append((name, True, "accepted", "accepted"))
        except ValidationError as e:
            out.append((name, False, str(e), "accepted"))

    entries = {e["source_id"]: e for e in bundle["inventory_manifest"]["entries"]}

    def ref(sid: str) -> dict[str, Any]:
        e = entries[sid]
        return {"filename": e["filename"], "category": e["category"], "source_id": sid, "conversation_id": None, "uuid": None, "timestamp": None}

    for sid in ["src-0003", "src-0004", "src-0005", "src-0007", "src-0008", "src-0009", "src-0010"]:
        neg(f"NEG-RT02-DIRECT-{entries[sid]['disposition']}", lambda b, s=sid: b["m2_facts"][2]["provenance"].update(m0_source_refs=[ref(s)]), "M2 eligibility rejected")

        def via(b: dict[str, Any], s: str = sid) -> None:
            b["m2_facts"][0]["provenance"].update(m0_source_refs=[ref(s)])
            b["m1_episodes"][0].update(m0_source_refs=[ref(s)], sanitized_exception=None)

        neg(f"NEG-RT02-VIA-{entries[sid]['disposition']}", via, "M2 eligibility rejected")
    neg("NEG-RT04-TOMBSTONE-NULL", lambda b: b["m2_facts"][2].update(lifecycle_status="tombstoned", tombstone=None), "tombstone/lifecycle inconsistency")
    neg("NEG-RT04-TOMBSTONE-ORPHAN", lambda b: b["m2_facts"][2].update(tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "x", "human_approval_id": "A"}), "tombstone/lifecycle inconsistency")
    neg("NEG-RT04-SUPERSEDED-SELF", lambda b: b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-0001-0001"), "superseded_by self-reference")
    neg("NEG-RT04-SUPERSEDED-NONEXISTENT", lambda b: b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-9999-9999"), "superseded_by nonexistent target")
    neg("NEG-RT04-CANDIDATE-PROMOTED-LINK", lambda b: b["m2_facts"][2].update(control_plane_link=copy.deepcopy(bundle["m2_facts"][1]["control_plane_link"])), "approval ID reuse")

    def cand_promoted_distinct(b: dict[str, Any]) -> None:
        link = copy.deepcopy(bundle["m2_facts"][1]["control_plane_link"])
        link["human_approval_id"] = "APPR-20261217-99"
        b["m2_facts"][2].update(control_plane_link=link)

    neg("NEG-RT04-CANDIDATE-PROMOTED-LINK-DISTINCT-APPR", cand_promoted_distinct, "promoted_active link/lifecycle inconsistency")

    def demoted_bad(b: dict[str, Any]) -> None:
        link = copy.deepcopy(bundle["m2_facts"][1]["control_plane_link"])
        link["link_status"] = "demoted_historical"
        link["human_approval_id"] = "APPR-20261217-98"
        b["m2_facts"][2].update(control_plane_link=link)

    neg("NEG-RT04-DEMOTED-CANDIDATE", demoted_bad, "demoted_historical link/lifecycle inconsistency")
    neg("NEG-RT04-REFUTED-VERIFIED", lambda b: b["m2_facts"][0].update(historical_validity="refuted_historical"), "historical/lifecycle incompatibility")
    neg("NEG-RT04-REFUTED-PROMOTED", lambda b: b["m2_facts"][1].update(historical_validity="refuted_historical"), "historical/lifecycle incompatibility")
    pos("POS-RT04-TOMBSTONED-VALID", lambda b: b["m2_facts"][2].update(lifecycle_status="tombstoned", tombstone={"deleted_at": "2026-12-17T00:00:00Z", "reason": "x", "human_approval_id": "A"}))

    def superseded_ok(b: dict[str, Any]) -> None:
        # r9: update ordinary_agent envelope so it no longer cites the newly-superseded fact.
        b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-0001-0002")
        b["retrieval_envelopes"][0]["payload"] = [{"fact_id": "m2-0001-0002", "normative": False}]

    pos("POS-RT04-SUPERSEDED-EXISTING", superseded_ok)
    neg("NEG-RT04-REFUTED-HISTORICALLY-VALID", lambda b: b["m2_facts"][2].update(historical_validity="refuted_historical", lifecycle_status="historically_valid"), "historical/lifecycle incompatibility")

    def demoted_ok(b: dict[str, Any]) -> None:
        # r9: assign a distinct human_approval_id for the demoted link on m2-0001-0003.
        link = copy.deepcopy(bundle["m2_facts"][1]["control_plane_link"])
        link["link_status"] = "demoted_historical"
        link["human_approval_id"] = "APPR-20261217-03"
        b["m2_facts"][2].update(control_plane_link=link, lifecycle_status="historically_valid")

    pos("POS-RT04-DEMOTED-HISTORICAL", demoted_ok)
    neg("NEG-RT05-DUP-REFS-M1", lambda b: b["m1_episodes"][0]["m0_source_refs"].append(copy.deepcopy(bundle["m1_episodes"][0]["m0_source_refs"][0])), "duplicate refs within M1 record")
    neg("NEG-RT05-DUP-REFS-M2", lambda b: b["m2_facts"][2]["provenance"]["m0_source_refs"].append(copy.deepcopy(bundle["m2_facts"][2]["provenance"]["m0_source_refs"][0])), "duplicate refs within M2 record")
    neg("NEG-RT05-DUP-EPISODE-IDS", lambda b: b["m2_facts"][0]["provenance"].update(m1_episode_ids=["m1-0001-0001", "m1-0001-0001"]), "duplicate m1_episode_ids")
    pos("POS-RT05-EMPTY-PAYLOAD", lambda b: b["retrieval_envelopes"][0].update(payload=[]))
    pos("POS-RT05-CROSS-ENVELOPE-DUP", lambda b: b["retrieval_envelopes"].append(copy.deepcopy(bundle["retrieval_envelopes"][0]) | {"envelope_id": "env-0001-0099"}))
    neg("NEG-RT06-ABSOLUTE-PATH", lambda b: b["m2_facts"][0]["verification"]["watched_file_hashes"].append({"path": "/etc/passwd", "sha256": "c" * 64}), "pattern mismatch")
    neg("NEG-RT06-DOTDOT-PATH", lambda b: b["m2_facts"][0]["verification"]["watched_file_hashes"].append({"path": "../escape", "sha256": "c" * 64}), "unsafe watched path syntax")
    neg("NEG-RT06-DUP-RAW-PATH", lambda b: b["m2_facts"][0]["verification"]["watched_file_hashes"].append(copy.deepcopy(bundle["m2_facts"][0]["verification"]["watched_file_hashes"][0])), "duplicate watched_file_hashes path")
    # RT-01 gate tests
    fact = copy.deepcopy(bundle["m2_facts"][0])
    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    out.append(("POS-RT01-TTL-GATE-RETRIEVAL", require_ttl_eligibility(fact, now, "retrieval"), "accepted", "accepted"))
    for name, f, n, purp, reason in [
        ("NEG-RT01-EXPIRED-RETRIEVAL", fact, datetime(2999, 1, 1, tzinfo=timezone.utc), "retrieval", "expired fact"),
        ("NEG-RT01-EXPIRED-PROMOTION", fact, datetime(2999, 1, 1, tzinfo=timezone.utc), "promotion", "expired fact"),
        ("NEG-RT01-NAIVE-NOW", fact, datetime(2026, 12, 19), "retrieval", "explicit timezone-aware now"),
        ("NEG-RT01-BAD-PURPOSE", fact, now, "display", "unknown TTL gate purpose"),
    ]:
        out.append((name, _expect_reject(lambda f=f, n=n, p=purp: require_ttl_eligibility(f, n, p), reason), reason, reason))
    # RT-08 boundary: >6 digit fraction truncated to microseconds (documented)
    dt = parse_rfc3339("2026-12-17T00:00:00.123456789Z")
    # v2.2-r1 tests
    neg("NEG-V22R1-EXC-SOURCE-NOT-IN-REFS", lambda b: b["m1_episodes"][1]["sanitized_exception"].update(sanitized_from="src-0001"), "sanitized exception source not in episode refs")
    neg("NEG-V22R1-EXC-NONQUARANTINED", lambda b: b["m1_episodes"][0].update(sanitized_exception=copy.deepcopy(bundle["m1_episodes"][1]["sanitized_exception"]) | {"sanitized_from": "src-0001"}), "sanitized exception source not quarantined_sensitive")
    for nm, aid in [("EMPTY", ""), ("SPACES", "   "), ("TABS", "\t\n")]:
        neg(f"NEG-V22R1-BLANK-APPROVAL-{nm}", lambda b, a=aid: b["m1_episodes"][1]["sanitized_exception"].update(human_approval_id=a), "oneOf must match exactly one")

    def reuse(b: dict[str, Any]) -> None:
        ep = copy.deepcopy(bundle["m1_episodes"][1])
        ep["record_id"] = "m1-0001-0003"
        for e in b["inventory_manifest"]["entries"]:
            if e["source_id"] == "src-0009":
                e.update(disposition="quarantined_sensitive", coarse_classification="credential_or_secret")
        ep["m0_source_refs"] = [ref("src-0009")]
        ep["sanitized_exception"]["sanitized_from"] = "src-0009"
        b["m1_episodes"].append(ep)

    neg("NEG-V22R1-APPROVAL-REUSE-CROSS-SOURCE", reuse, "approval ID reuse across distinct sources")
    neg("NEG-V22R1-SUPERSEDED-MISSING-TARGET", lambda b: b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by=None), "superseded fact missing superseded_by")
    neg("NEG-V22R1-NONSUPERSEDED-LINK", lambda b: b["m2_facts"][0].update(superseded_by="m2-0001-0002"), "non-superseded fact carries supersession link")

    def cycle2(b: dict[str, Any]) -> None:
        b["m2_facts"][0].update(lifecycle_status="superseded", superseded_by="m2-0001-0002")
        b["m2_facts"][1].update(lifecycle_status="superseded", superseded_by="m2-0001-0001", control_plane_link=None)

    neg("NEG-V22R1-SUPERSESSION-CYCLE-2", cycle2, "supersession cycle")

    def cycle3(b: dict[str, Any]) -> None:
        cycle2(b)
        b["m2_facts"][1].update(superseded_by="m2-0001-0003")
        b["m2_facts"][2].update(lifecycle_status="superseded", superseded_by="m2-0001-0001")

    neg("NEG-V22R1-SUPERSESSION-CYCLE-3", cycle3, "supersession cycle")
    neg("NEG-V22R1-UNCONFIRMED-VERIFIED", lambda b: b["m2_facts"][0].update(historical_validity="unconfirmed_claim"), "historical/lifecycle incompatibility")
    neg("NEG-V22R1-ENV-SCOPE-REPO-EVIDENCE", lambda b: b["m2_facts"][0].update(scope="environment:mcp", ttl_days=90), "environment fact requires")

    def env_live_ok(b: dict[str, Any]) -> None:
        b["m2_facts"][0].update(scope="environment:mcp", verification={**bundle["m2_facts"][0]["verification"], "method": "live_env_probe"})
        b["retrieval_envelopes"][0]["query_scope"] = "environment:mcp"

    pos("POS-V22R1-ENV-SCOPE-LIVE-PROBE", env_live_ok)
    neg("NEG-V22R1-REPO-SCOPE-WRONG-METHOD", lambda b: b["m2_facts"][0].update(scope="repo:synthetic", verification={**bundle["m2_facts"][0]["verification"], "method": "live_env_probe"}), "repo fact requires git_head_check")
    # TTL lifecycle gate per state/purpose (Policy A: candidate ineligible for ordinary retrieval)
    for state in ["candidate", "tombstoned", "superseded", "stale", "unverified", "needs_human_review"]:
        f = copy.deepcopy(bundle["m2_facts"][0])
        f["lifecycle_status"] = state
        out.append((f"NEG-V22R1-TTL-LIFECYCLE-{state}", _expect_reject(lambda f=f: require_ttl_eligibility(f, now, "retrieval"), "ineligible"), "ineligible", "ineligible"))
    f = copy.deepcopy(bundle["m2_facts"][0])
    f["historical_validity"] = "refuted_historical"
    out.append(("NEG-V22R1-TTL-REFUTED", _expect_reject(lambda: require_ttl_eligibility(f, now, "promotion"), "ineligible"), "ineligible", "ineligible"))
    f = copy.deepcopy(bundle["m2_facts"][0])
    exp = parse_rfc3339(f["expires_at"])
    out.append(("NEG-V22R1-TTL-EXACT-EXPIRY", _expect_reject(lambda: require_ttl_eligibility(f, exp, "retrieval"), "expired"), "expired at boundary", "expired"))

    def env_null_ok(b: dict[str, Any]) -> None:
        b["m2_facts"][0].update(scope="environment:mcp", verification={**bundle["m2_facts"][0]["verification"], "method": "live_env_probe", "repo_head": None, "watched_file_hashes": []})
        b["retrieval_envelopes"][0]["query_scope"] = "environment:mcp"

    pos("POS-V22R2-ENV-NULL-HEAD-EMPTY-HASHES", env_null_ok)
    neg("NEG-V22R2-REPO-NULL-HEAD", lambda b: b["m2_facts"][0].update(scope="repo:synthetic", verification={**bundle["m2_facts"][0]["verification"], "repo_head": None}), "missing Repo freshness")
    neg("NEG-V22R2-WATCHED-WHITESPACE", lambda b: b["m2_facts"][0]["verification"]["watched_file_hashes"].append({"path": " AGENTS.md ", "sha256": "c" * 64}), "pattern mismatch")
    neg("NEG-V22R2-UNHASHABLE-ID", lambda b: b["m2_facts"][0].update(fact_id=["x"]), "type mismatch")
    neg("NEG-V22R3-UNTRUSTED-NONE-MIXED", lambda b: b["m1_episodes"][0].update(untrusted_content_flags=["none", "contains_tool_output"]), "untrusted_content_flags none is exclusive")
    f = copy.deepcopy(bundle["m2_facts"][0])
    f["lifecycle_status"] = "candidate"
    out.append(("NEG-V22R4-CANDIDATE-PROMOTION", _expect_reject(lambda: require_ttl_eligibility(f, now, "promotion"), "ineligible"), "ineligible", "ineligible"))
    out.append(("POS-RT08-FRACTION-TRUNCATION", dt.microsecond == 123456, f"microsecond={dt.microsecond}", "123456 (truncated)"))
    return out


def _expect_reject(fn: Callable[[], Any], substr: str) -> bool:
    try:
        fn()
    except ValidationError as e:
        return substr in str(e)
    return False


def _edited_valid(bundle: dict[str, Any]) -> dict[str, Any]:
    b = copy.deepcopy(bundle)
    b["retrieval_envelopes"][0]["retrieved_at"] = "2026-12-17T00:30:00Z"
    return b


def main() -> None:
    base = Path(__file__).resolve().parent.parent
    schemas = load_schemas(base)
    print(f"schema loading + keyword audit: PASS ({len(schemas)} schemas)")
    bundle = json.loads((base / "fixtures" / "valid-spec-bundle.json").read_text(encoding="utf-8"))
    print("JSON parsing: PASS")
    rep = validate_conformance(bundle, schemas)
    require_full_conformance(rep, bundle)
    print("valid synthetic fixture validation (Stage 1 structural + Stage 2 semantic): PASS")
    prod = json.loads((base / "fixtures" / "synthetic-production-shaped-bundle.json").read_text(encoding="utf-8"))
    print("synthetic production-shaped JSON parsing: PASS")
    rep = validate_conformance(prod, schemas)
    require_full_conformance(rep, prod)
    print("valid synthetic production-shaped fixture validation (mechanical_count only; Stage 1 + Stage 2): PASS")
    results = negative_tests(bundle, schemas)
    for name, ok, msg, reason in results:
        print(f"{name}: {'PASS' if ok else 'FAIL'} (expected: {reason}; got: {msg})")
    passed = sum(1 for r in results if r[1])
    print(f"regression tests (negative + positive + lifecycle + R-01 gate): {passed}/{len(results)} passed")
    if passed != len(results):
        sys.exit(1)
    print("ALL CHECKS PASS")


if __name__ == "__main__":
    main()
