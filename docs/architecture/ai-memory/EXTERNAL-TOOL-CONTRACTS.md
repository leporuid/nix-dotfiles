# External Tool Contracts (Stage 1A Draft)

- **Status**: `UNAPPROVED`
- **Rule**: Do **not** invent missing external contracts. Any interface not backed by landed, inspected code in this directory is marked `RESERVED` or `FAIL-CLOSED`.

---

## 1. Landed Local Candidate Scripts (`UNAPPROVED`)

The following local Python scripts were landed byte-preservingly from `ai-memory-repair-v2.2-r10-2026-12-19.zip`:

- `scripts/validate_spec.py` — Candidate Stage 1 + Stage 2 conformance validator.
- `scripts/verify_format_profile.py` — Candidate format-profile checker.
- `scripts/verify_repo_freshness.py` — Candidate local isolated Git HEAD + watched-file SHA-256 checker.
- `scripts/verify_ttl_expiry.py` — Candidate TTL expiry checker.

Landed candidate test scripts (`UNAPPROVED`, not executed in Stage 1A; D-04 HOLD): `scripts/test_evidence_ref.py`, `scripts/test_r9_regressions.py`, `scripts/test_r10_regressions.py`, `scripts/test_scope_dispatch.py`, `scripts/test_ttl_adversarial.py`. Three of them plus `verify_repo_freshness.py` invoke bare `git` and inherit `os.environ` (draft static finding, `EXECUTOR_IDENTITY_UNVERIFIED`).

These scripts are **candidate implementation artifacts**, not approved production CLI contracts.

---

## 2. Unspecified / External Interfaces (`RESERVED` / `FAIL-CLOSED`)

| Interface | Status | Reason |
| :--- | :--- | :--- |
| External MCP read/write server for M0/M1/M2 | `RESERVED` | Not designed or landed |
| Host-level immutability API / mount enforcement | `FAIL-CLOSED` | Blocked on `STOP-09` |
| Authenticated caller identity / authorization verifier | `FAIL-CLOSED` | Blocked on `STOP-06` / `STOP-07` |
| Cryptographic human-approval signing service | `FAIL-CLOSED` | Not implemented |
| Automated sensitive-data classifier / quarantine engine | `RESERVED` | Must precede ordinary M1 output; not implemented |
| Model-based extraction / curation interface | `RESERVED` | Prohibited in Stage 1A |
