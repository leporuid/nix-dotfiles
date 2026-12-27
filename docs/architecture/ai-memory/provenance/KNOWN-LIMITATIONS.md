# Known Limitations & Trust Boundaries (v2.2-r10)

This artifact implements **artifact-level** and **local isolated runtime-verifier** checks only. Do NOT mistake passing bundle validation or isolated temporary Git tests for infrastructure security, authenticated authorization, or production readiness.

## 1. Four-Layer Security Boundary Separation

1. **Artifact enforcement (implemented and tested in r10)**: Draft 2020-12 structural validation, Stage 2 semantic conformance, unified TTL/freshness/`evidence_ref` contract, Candidate Policy A retrieval filtering, lifecycle invariants, universal relative-path syntax checks, provenance consistency, approval ID uniqueness/anti-aliasing, and ConformanceReport snapshot binding. **Stage 1 vs Stage 2 residual delta (P3-01)**: JSON Schemas reject leading/trailing whitespace, controls, `U+2028`/`U+2029`, invisible format chars, leading `/`, Windows drive prefixes, and backslashes, while `.`/`..`/empty path segments, semantic prose `has_visible_text()`, cross-field/lineage invariants, NFC+casefold approval ID uniqueness, and Policy A retrieval rules remain authoritative Stage 2 checks. Stage 1 alone is NEVER full conformance.
2. **Runtime enforcement (implemented for isolated local verification only)**: `verify_repo_freshness.py` checks Git HEAD (pre/post), watched-file SHA-256 digests, explicit `expected_scope` / `repo_roots` mapping, symlink escape, and canonical-path alias duplicates. Freshness verification proves watched files and HEAD only—not clean working trees, absence of untracked files, or completeness of the watched file list. Residual TOCTOU races under concurrent malicious filesystem modification remain out of scope.
3. **Infrastructure controls (NOT IMPLEMENTED / NOT PROVEN by this artifact — STOP-09)**: OS read-only mounts, filesystem immutable flags (`chflags`/`chattr`), actual disk encryption (FileVault/LUKS), cloud-sync exclusion, OS-level write-back prevention, process isolation, and POSIX permission enforcement are NOT proven by JSON fields such as `m0a_encrypted_volume: true`, `cloud_sync_excluded: true`, or `"0400"`.
4. **Human authorization (NOT IMPLEMENTED / NOT PROVEN by this artifact — STOP-06, STOP-07)**: `caller_context` (`"audit_hunt"`, `"ordinary_agent"`, `"derivation_curator"`) and `enforcement_tier` are declarative JSON claims, NOT authenticated caller identities. `human_approval_id` values are uniqueness-checked evidence references, NOT cryptographic signatures or proof of an external signed approval ledger.

## 2. Unresolved Normative Decisions (Human STOP Conditions)

- **STOP-01**: M0 generation lineage (`parent_generation_id`, ancestry) is not defined in authoritative docs; rejected fail-closed (`additionalProperties: false`).
- **STOP-02**: Lifecycle transitions for `diverged` and `checksum_mismatch` remain undefined; rejected fail-closed in Stage 2.
- **STOP-03**: Purge and provenance-revocation semantics remain undefined; `purged_generation` remains removed.
- **STOP-04**: Tombstoning previously promoted facts (preserving/revoking `control_plane_link` on `tombstoned` facts) remains undefined; `promoted_active` stays restricted to `promoted_to_control_plane` and `demoted_historical` stays restricted to `historically_valid`/`superseded`/`stale`.
- **STOP-05**: Authoritative scope-to-repository-root identity mapping is external; `verify_repo_freshness.py` fails closed when multiple distinct `repo`/`project` scopes share one `repo_root` without an explicit unambiguous `repo_roots` mapping.
- **STOP-06**: Authenticated audit/review caller identity is NOT IMPLEMENTED.
- **STOP-07**: Authenticated human approval ledger / signatures are NOT IMPLEMENTED.
- **STOP-08**: Missing authoritative sources (`NOT PROVIDED`): `docs/architecture/ai-memory/SPEC.md`, External Tool Contracts, and Scope I historical candidate records.
- **STOP-09**: Independent environmental evidence for encryption, immutable storage, and cloud-sync exclusion is NOT AVAILABLE.

## 3. Explicit Unverified / Unauthorized Boundaries

- **Production repository freshness**: NOT RUN.
- **Historical Scope I candidate records (8 items)**: NOT VERIFIED (`NOT PROVIDED`).
- **Audit TTL for `candidate` records**: NOT DEFINED in authoritative documents. In r10, `method == "none"` stays unverified (`audit_ttl_defined: false`), while `method != "none"` fails closed unless BOTH valid `verified_at` AND explicit `expires_at == verified_at + ttl_days` are present and unexpired (`audit_ttl_defined: true` in return payloads means explicit per-record `expires_at` was supplied, NOT that a normative audit TTL policy exists). Human decision required to define a normative audit TTL.
- **Migration, inventory generation, raw memory extraction, promotion, purge, Control Plane modification, M0-A/M0-B access or modification, and `agy` handoff**: NOT AUTHORIZED.
