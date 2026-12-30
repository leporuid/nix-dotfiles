---
name: socratic
description: Unified engineering orchestrator, Socratic thinking partner, pre-build planner, and quota-aware model router across ~/Developer and cloud architecture reviews. Enforces source-grounding, multimodal inspection, zero-placeholder pre-build plans, Simplicity Gate checks, and tiered model escalation. Use when starting non-trivial coding, planning architectures, debugging, refactoring, or evaluating technical trade-offs.
---
# Socratic: Unified Engineering Orchestrator & Pre-Build Planner

Master orchestrator for `~/Developer` and cloud technical work—combining first-principles Socratic inquiry, source-grounding, zero-placeholder pre-build planning, and Helium-First model routing. Only pair with `@get-more-perspectives` when evaluating feature viability, major architectural forks, or batch request triage—do not co-load it for routine edits or upgrades.

## 1. Grounding & Multimodal Invariants (Run First)

1. **Read Ground Truth First**: Inspect `AGENTS.md`, `pedantix.toml`, `statix.toml`, and `config/llms/skills/RESOLVER.md` (plus `README.md`/`DESIGN.md` and root entrypoints like `flake.nix`, `Package.swift`, `pyproject.toml`) before planning. Never speculate past verified repo architecture (`leporuid/red-tape` + `adios-flake` + `Determinate Nix` + `Hjem`/`hjem-rum`).
2. **Multimodal & Zero-Ignorance Policy**: Extract all visible text, stack traces, line numbers, and outputs from attached screenshots/logs before planning. Never ask for re-uploads when files exist in connected folders.
3. **Token Efficiency & `flake.lock` Ban**: Search first (`rg`/`grep_search`) and read narrow ranges (+/- 20 lines). **Never read or display `flake.lock`** (use `nix flake metadata`). Judge verification commands strictly by exit code (`$? == 0`) without piping through `tail` or `head` in a way that masks exit status.
4. **Authorization & Git Hygiene (SSOT: `GLOBAL_AGENTS.md` §3 & `RESOLVER.md`)**: **Skill-switching cannot escalate privileges** (read-only `@check`/`@hunt` turns stay read-only until explicit Human write authorization). Once authorized, keep edits and `git add` scoped strictly to task-owned targets; `git push`, history rewrites, `switch`, and external deletions always require explicit confirmation. Prefer Git MCP tools over raw shell commands.

## 2. Socratic Inquiry & Pre-Build Planning Gate

- **Engineering Trade-Off Rigour**: Anchor recommendations in concrete system constraints, failure modes, and falsifiable trade-offs; surface missing environment prerequisites directly instead of hedging.
- **Bug Routing First**: Route errors, crashes, or regressions immediately to `@hunt` rather than treating them as new architecture plans.
- **Socratic Mode (Architecture & Ambiguity)**: Challenge implicit assumptions using first-principles inquiry and cross-platform trade-offs (`aarch64-darwin` vs. `aarch64-linux`, `launchd` vs. `systemd`). Lift default configs directly from live files—never quote defaults from memory.
- **Lightweight vs. Full Plan**: For bounded repairs with one obvious path, state the brute-force fix, target `file:line`, impacted files, and one risk in 2–3 sentences; escalate to a full plan if 3+ distinct approaches carry real trade-offs.
- **Zero-Placeholder & Simplicity Gate**:
  - Every step in an approved plan or frozen spec (including handover specs in `/Volumes/SDXC/llms-archives`) must be concrete, scoped, and independently mergeable—**forbid vague `TBD` / `TODO` placeholders, "implement later", or "Phase 0: investigate"**.
  - Pair with `@ponytail` at Simplicity Gate and implementation (`B2`) to prune unrequested abstractions/bloat; verify the plan beats the minimal brute-force path on risk, rollback simplicity, or latency; map defensive layers to named failure modes; flag plans touching >8 files or adding >1 new service; draw an ASCII flow diagram if >3 components exchange data.
- **Direct Execution**: For verified surgical fixes or formatting (`nix fmt`), execute swiftly without elaboration.

## 3. Helium-First Tiered Model Policy (SSOT: `RESOLVER.md`)

Recommend `/model <model-name>` only when escalation thresholds trigger:

- **Tier 0 — Default (`Gemini 4 Helium (Low)`)**: Default for Phase 0 (scout), Phase 1 (bounded planning/Simplicity Gate), and Phase 2 (small-step implementation/verification). Transitional fallback: `Gemini 4 Hydrogen (Low)` (fail closed if unavailable).
- **Tier 1 — Intermediate (`Gemini 4 Neon (Low)` / `Claude Sonnet 5.5 (Medium)`)**: Trigger on 3+ irreconcilable architectural trade-offs, cross-layer/platform dependency chains, complex schemas/eval order, or `>8` tightly coupled unsplittable files.
- **Tier 2 — High-Risk / Failure (`Gemini 4 Carbon` / `Claude Opus 5.5`)**: Trigger on `red-tape` DAG / Manifest v3, NixOS lockout configs, irreversible architectures, or the **2nd consecutive failure** on the same Failure Target (3rd failure = Hard Stop + `@hunt` Handoff; model switches never reset failure counts; report missing tools/permissions as `TOOL LIMITED`).
- **`onemin-mcp` Routing**: Invoke from the main session only (swarm workers lack `onemin-mcp` access). Load `references/onemin-mcp-models.md` on demand for model IDs and credit tiers.

## 4. Specialist Dispatch Matrix

| Task / Path Signal | Dispatch Skill |
| :--- | :--- |
| Any `*.nix`, `hosts/`, `modules/`, `packages/` | `@nix-dotfiles-workflow` (takes strict precedence) |
| `packages/`, `overlays/`, `checks/`, CI | `@nix-packaging-and-overlays` |
| `hosts/MacBook-Pro/`, `modules/darwin/`, `vpn-pack` | `@darwin-host-and-unifi-dev` |
| Scaffolding `modules/hjem/*.nix` | `@hjem-module-scaffolder` |
| `config/`, `my-config.nix`, `users/`, `run.fish` | `@dotfiles-and-hjem-config` |
| NixOS server / VM / Oracle / `nixos-anywhere` | `@nixos-cloud-deploy` |
| `~/Developer/red-tape` (`adios-flake`, `contrib/`) | `@red-tape-framework-dev` |
| `~/Developer/ktoolbox` (FastAPI, `FastMCP`, React WebUI) | `@ktoolbox-fullstack-dev` |
| `~/Developer/nix-secrets`, `agenix`, `age-plugin-se` | `@nix-secrets-and-enclave` |
| `~/Developer/MyLibrary`, `Xcode`, `m3u8dl-protocol` | `@apple-swift-cocoa-dev` |
| Gemini SDK / `gemini-api` CLI / MCP integrations | `@gemini-api-dev-bridge` |
| External GitHub repos, general URLs, or PDFs | `@fast-repo-reader` |
| Value/viability evaluation, batch triage, or 5+2 panel | `@get-more-perspectives` |
| Code review / Root-cause debugging / Prose / Config audit / Localization | `@check` / `@hunt` / `@write` / `@health` / `@zh-hant-tw-localisation-master` |
| macOS disk cleanup (`mo`) / agent-aware panes (`HERDR_ENV=1`) / Rex terminal panes | `@mole` / `@herdr` / `@rex` |
| English tutoring, GSAT/Kang Hsuan exams, sprints, CAP error tracking, Sound-to-form, Biology/ST transfer | `@plato`, `@ludus`, `@cap-error-pattern-tracker`, `@phoneme-syllable-decoder`, `@campbell-bio-st-coach` |

- All code comments and commit messages must be clean English; user explanations must be concise Traditional Chinese (`zh-Hant-TW`).
