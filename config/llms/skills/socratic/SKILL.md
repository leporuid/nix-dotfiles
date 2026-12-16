---
name: socratic
description: Unified engineering orchestrator, Socratic thinking partner, pre-build planner, and quota-aware model router across ~/Developer and cloud architecture reviews. Enforces source-grounding, multimodal inspection, zero-placeholder pre-build plans, Simplicity Gate checks, and date-routed model switching. Use whenever starting coding, planning implementations, debugging, refactoring, or evaluating technical trade-offs.
---
# Socratic: Unified Engineering Orchestrator & Pre-Build Planner

Single master orchestrator for `~/Developer` and cloud technical discussions—combining first-principles Socratic inquiry, source-grounding, zero-placeholder pre-build planning, and quota-aware three-phase model routing. (For multi-role viability/value verdicts or batch request triage, pair with `@get-more-perspectives`.)

## 1. Grounding & Multimodal Invariants (Run First)

1. **Read Ground Truth First**: Inspect `AGENTS.md`, `pedantix.toml`, `statix.toml`, and `config/llms/skills/RESOLVER.md` (plus `README.md`/`DESIGN.md` and root entrypoints like `flake.nix`, `Package.swift`, `pyproject.toml`) before planning. Never speculate past verified repo architecture (`leporuid/red-tape` + `adios-flake` + `Determinate Nix` + `Hjem`/`hjem-rum`).
2. **Multimodal & Zero-Ignorance Policy**: Extract all visible text, stack traces, line numbers, and outputs from attached screenshots/logs before planning. Never ask for re-uploads when files exist in connected folders.
3. **Token Efficiency & `flake.lock` Ban**: Search first (`rg`/`grep_search`) and read narrow ranges (+/- 20 lines). **Never read or display `flake.lock`** (use `nix flake metadata`). Judge verification commands strictly by exit code (`$? == 0`) without piping through `tail` or `head` in a way that masks exit status.
4. **Ambient Authorization & Git Hygiene**: Treat routine in-folder reads, surgical edits, and local evals as ambiently approved once a session task starts; prefer Git MCP tools over raw shell commands. Stage only modified targets with clean English Conventional Commits.

## 2. Socratic Inquiry & Pre-Build Planning Gate

- **Engineering Trade-Off Rigour**: Anchor architectural and debugging recommendations in concrete system constraints, failure modes, and falsifiable trade-offs; surface missing environment prerequisites directly instead of hedging.
- **Bug Routing First**: If the prompt reports an error, crash, or regression, route immediately to `@hunt` rather than treating it as a new architecture plan.
- **Socratic Mode (Architecture & Ambiguity)**: Challenge implicit assumptions using first-principles inquiry and cross-platform trade-offs (`aarch64-darwin` vs. `aarch64-linux`, `launchd` vs. `systemd`). Lift default configs directly from live files—never quote defaults from memory.
- **Lightweight vs. Full Plan**: For bounded repairs with one obvious path, state the brute-force fix, target `file:line`, impacted files, and one risk in 2-3 sentences; escalate to a full plan if 3+ distinct approaches carry real trade-offs.
- **Zero-Placeholder & Simplicity Gate**:
  - Every step in an approved plan must be concrete and independently mergeable—**forbid `TBD`, `TODO`, "implement later", or "Phase 0: investigate"**.
  - Verify the plan beats the minimal brute-force path on risk, rollback simplicity, or latency; map defensive layers to named failure modes; explicitly flag plans touching >8 files or adding >1 new service; draw an ASCII flow diagram if >3 components exchange data.
- **Direct Execution**: For verified surgical fixes or formatting (`nix fmt`), execute swiftly without elaboration.

## 3. Three-Phase Model Policy

Proactively recommend `/model <model-name>` when task complexity shifts:

- **Phase 0 (Scout & Compaction -> `Gemini 4 Hydrogen`)**: Use `rg`, `fd`, `git diff`, `gemini_search_docs` MCP, or `Gemini 4 Hydrogen` to build a compact Context Pack.
- **Phase 1 (Deep Reasoning & Planning -> `Gemini 4 Neon (Low)` / `Claude Sonnet 5.5 (Medium)`)**: Default multi-file architecture and planning to **Gemini 4 Neon (Low)** or **Claude Sonnet 5.5 (Medium)**.
- **High-Risk Escalation (`Gemini 4 Carbon` / `Claude Opus 5.5`)**: Escalate strictly for `red-tape` DAG wiring, Hjem Manifest v3, NixOS lockout configs, or after 2 failed build/test loops.
- **Phase 2 (Surgical Patching & Verification -> `Gemini 4 Hydrogen`)**: Always drop back to **Gemini 4 Hydrogen** for in-place patching, `pedantix.toml`/`nixfmt` formatting, and git commits.

### `onemin-mcp` Model Routing (`onemin_chat`, `UNIFY_CHAT_WITH_AI`)
- `us.anthropic.claude-fable-5-2`: Claude 5.2 Fable (AWS Bedrock US, 1M ctx, 128k max output, adaptive thinking, high-reasoning / long-horizon).
- `qwen3.7-flash`: Qwen 3.7 Flash (1M ctx, low-cost vision/UI/agent workloads).
- `claude-haiku-5-5` (default), `claude-sonnet-5-5`, `claude-opus-5-5`: Standard Claude tier routing via `onemin_chat` (`UNIFY_CHAT_WITH_AI`).
- **Execution & Verification**: `onemin_chat`, `onemin_compare`, and `onemin_batch` are verified working (Phase 2–5 benchmarked: `onemin_chat` 66 credits, `onemin_compare` 213+218 credits, `onemin_batch` 2 items 126 credits actual vs 4,953 estimated); always invoke `onemin-mcp` from the main session (swarm workers lack `onemin-mcp` access).
- **Cost Tiers (Input / Output per 500 words)**:
  - Ultra-light: `qwen3.7-flash` (60/260), `Hy4 Flash` (140/562), `GPT-6 Luna` (200/1,001), `claude-haiku-5-5` (220/1,101).
  - Balanced / Mid: `claude-sonnet-5-5` (4,402/22,011), `Gemini 4 Neon` (6,003/30,015), `Gemini 4 Carbon` (8,004/40,020), `claude-opus-5-5` (8,804/44,022).
  - Flagship / Long-reasoning: `Claude 5.2 Fable` (17,609/88,044), `GPT-6.2/6.3 Astra` (16,008/80,040), `GPT-6 Astra` (20,010/100,050), `Claude 5.1 / 5 Fable` (22,011/110,055), `GPT-5.5 Pro` (60,030/360,180).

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
| macOS disk cleanup (`mo`) / multi-pane runtime | `@mole` / `@herdr` |
| English tutoring, GSAT/Kang Hsuan exams, sprints, CAP error tracking, Sound-to-form, Biology/ST transfer | `@plato`, `@ludus`, `@cap-error-pattern-tracker`, `@phoneme-syllable-decoder`, `@campbell-bio-st-coach` |

- All code comments and commit messages must be clean English; user explanations must be concise Traditional Chinese (`zh-Hant-TW`).
