# AI Memory Architecture — `SPEC.md` (v0 Draft)

- **Status**: `DRAFT / UNAPPROVED` (Stage 1A draft baseline; awaiting human review under `STOP-08`)
- **Governance State**: Architecture `HOLD` / Production `HOLD`
- **Candidate Artifact Basis**: `ai-memory-repair-v2.2-r10-2026-12-19.zip` (`121,287` bytes, SHA-256 `2a28494024f0aab9db5394c8bccfba09f782de03436d080d64b16b3f29f733d2`)
- **Open Stop Conditions**: `STOP-01`, `STOP-02`, `STOP-03`, `STOP-04`, `STOP-05`, `STOP-06`, `STOP-07`, `STOP-08`, `STOP-09` (all `OPEN`)

> [!IMPORTANT]
> Landing the `r10` schemas, validators, and synthetic fixtures in this directory does **not** certify production readiness, host-level immutability, authenticated caller identity, or `STOP-08` approval.

---

## 1. Normative Status Legend

Every requirement in this specification uses one of four explicit statuses:

| Status | Meaning |
| :--- | :--- |
| `APPROVED` | Permitted future state. No current item may claim it without explicit approval evidence; none does while STOP-08 is OPEN. |
| `RESERVED` | Intentionally deferred; no normative implementation contract is claimed yet. |
| `UNAPPROVED` | Candidate draft text or r10 artifact awaiting explicit human approval. |
| `FAIL-CLOSED` | Must be treated as denied/unavailable until externally implemented and verified. |

---

## 2. Four-Layer Security Boundary

Aligned with `provenance/KNOWN-LIMITATIONS.md`:

1. **Layer 1 — Artifact Enforcement (`UNAPPROVED` candidate)**: JSON Schema Draft 2020-12 structural validation (`schemas/*.schema.json`) plus Stage 2 semantic checks (`scripts/validate_spec.py`). Stage 1 alone is **never** full conformance. Residual Stage 1 vs Stage 2 delta (P3-01): `.`/`..`/empty path segments, `has_visible_text()`, cross-field/lineage invariants, NFC+casefold approval ID uniqueness and Policy A retrieval rules are Stage 2 only. `audit_ttl_defined: true` only means an explicit per-record `expires_at` was supplied (R10-04), not that a normative audit TTL policy exists.
2. **Layer 2 — Local Isolated Runtime Verification (`UNAPPROVED` candidate)**: `scripts/verify_repo_freshness.py` verifies watched files and Git HEAD in isolated local verification only; clean working tree guarantees and TOCTOU race resistance remain out of scope.
3. **Layer 3 — Infrastructure Controls (`FAIL-CLOSED`, `STOP-09`)**: OS read-only mounts, filesystem immutable flags (`chflags`/`chattr`), disk encryption, cloud-sync exclusion, POSIX permission enforcement, write-back prevention, and process isolation are **not** proven by JSON fields.
4. **Layer 4 — Human Authorization (`FAIL-CLOSED`, `STOP-06` / `STOP-07`)**: Declarative JSON fields such as `caller_context` and `human_approval_id` are not authenticated identities or cryptographic signatures.

---

## 3. Memory Plane Invariants

| ID | Requirement | Status |
| :--- | :--- | :--- |
| `MEM-01` | `M0-A` remains immutable and untouched. | `UNAPPROVED` (proposed policy boundary) / `FAIL-CLOSED` (host enforcement `STOP-09`) |
| `MEM-02` | `M0-A → M0-B` is a **one-way controlled copy** followed by per-file SHA-256 verification (source hash vs destination hash). No reverse data flow. | `RESERVED` (Stage 1; not authorized in Stage 1A) |
| `MEM-03` | `M0-B → M1/M2` is a one-way derivation into new generation directories with atomic publication. Failed runs must not overwrite prior generations. | `RESERVED` |
| `MEM-04` | Sensitive-data classification and quarantine must occur **before** ordinary M1 output is written. | `RESERVED` / `FAIL-CLOSED` |
| `MEM-05` | M1 episodic records are non-normative; M2 candidate facts must not become a shadow `AGENTS.md`. | `UNAPPROVED` (proposed policy boundary) |
| `MEM-06` | Missing provenance must remain explicitly `null` rather than fabricated. | `UNAPPROVED` (proposed policy boundary) |
| `MEM-07` | Ordinary Agent Context must not access M0 or M1. | `FAIL-CLOSED` |
| `MEM-08` | Authorized Audit Context read-only access requires explicit scoped authorization. | `FAIL-CLOSED` (`STOP-06` / `STOP-07`) |

---

## 4. Open Stop Conditions

All `STOP-01` through `STOP-09` remain **`OPEN`**. No Stage 1A action closes any STOP condition automatically. See `STOP-08-APPROVAL-RECORD.md` for the unsigned, unapproved Stage 1A template.
