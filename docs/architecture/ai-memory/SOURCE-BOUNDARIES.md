# Source Boundaries (`M0-A`, `M0-B`, Legacy Derived Backup)

- **Status**: `UNAPPROVED` (Stage 1A draft baseline)

| Source | Path | Role | Stage 1A Access | Completeness / Provenance Notes |
| :--- | :--- | :--- | :--- | :--- |
| **M0-A** (Original immutable backup) | `/Volumes/SDXC/gemini-full-backup-20261216/` | Authoritative original source dataset (`5.9G`, `92,973` regular files; figures from the Stage 0.5 metadata-only scan, report `AI-MEMORY-STAGE-0.5-RECONCILIATION-REPORT`; not independently re-verified, not part of r10 provenance) | **PROHIBITED** (no read, parse, index, copy, or modification) | Contains two broken external-temp symlinks (`GEMINI.md`, `docs`). Not copied or verified in Stage 1A. |
| **M0-B** (Controlled working copy) | *Not created (`RESERVED`)* | Intended destination for one-way controlled copy of `M0-A` with per-file SHA-256 verification | **PROHIBITED** (must not be created in Stage 1A) | Requires separate Stage 1 authorization and `STOP-09` controls before production use. |
| **Legacy derived backup** | `/Users/leporuid/ai-memory-backup-20261216/` | Prior organized/derived export (`memory_chat.json`, `memory_coding.json`, `memory_prompts.json`, `extract_ai_memory.py`) | **PROHIBITED** (no JSON content read; script not executed) | **Not** a complete or authoritative substitute for `M0-A`. |

## Copy & Derivation Direction

1. `M0-A → M0-B`: **one-way controlled copy** + per-file SHA-256 comparison (source hash vs destination hash). No bidirectional sync or reverse data flow.
2. `M0-B → M1/M2`: one-way derivation into new generation directories. Not authorized in Stage 1A.
