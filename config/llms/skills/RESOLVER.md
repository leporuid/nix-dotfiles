# Unified Skill Resolver

All skills in `config/llms/skills/` are authored strictly in English. User-facing responses follow the active Master Profile language policy (`zh-Hant-TW` for Chinese responses, British English for personal/academic English, and clean English for all code comments and commit messages).

## Master Boundaries & Precedence

- **Orchestration & Model Routing**: `@socratic` governs `~/Developer` grounding, multimodal checks, pre-build zero-TODO planning, and date-routed Phase 0/1/2 model switching.
- **Advisory Evaluation & Triage**: `@get-more-perspectives` handles multi-role trade-off reviews, value/viability evaluations, and batch request triage.
- **Verification & Repo Guardrails**: `@nix-dotfiles-workflow` (`nix fmt`, `nix flake check`, `pedantix`, `flake.lock` ban, Hjem invariants) takes strict precedence over `@check` and `@health`.
- **Teaching vs. Engineering**: English pedagogy, student cohort isolation, and Miller exam crafting go to `@plato`; forensic student language diagnostics, 4-quadrant error tracking, and portfolio alignment go to `@ludus`; universal junior high CAP error tracking and student-neutral remediation matrices go to `@cap-error-pattern-tracker`; Campbell Biology mechanisms and ST transfer exam coaching go to `@campbell-bio-st-coach`; sound-to-form and syllable decoding go to `@phoneme-syllable-decoder`.
- **Language & Localization**: Prose de-AI polishing and style editing go to `@write`; Taiwan Traditional Chinese (zh-Hant-TW) terminology standardization and localization QA go to `@zh-hant-tw-localisation-master`.
- **Source & Repo Extraction**: `@fast-repo-reader` handles both external GitHub Nix/repo analysis and general URL/PDF summarization.
- **System Utilities**: `@mole` governs read-only-first macOS disk cleanup; `@herdr` governs multi-pane terminal orchestration (`HERDR_ENV=1`).

> **Read the skill file before acting.** When two skills match a chained workflow (e.g., `@socratic` -> implement -> `@check`), read both.

## Routing by Functional Phase

### Teaching & Diagnostics

| Trigger | Skill |
| :--- | :--- |
| Student cohort/edition scoping (Kang Hsuan junior high vs. GSAT Sanmin/Lungteng), sprint scheduling, Miller mutually exclusive exams, 4-phase lessons | `skills/plato/SKILL.md` |
| Student essay/transcript critique (Linguist/SLP/Hermit), 4-quadrant CAP/mock error diagnosis, learning portfolio authenticity | `skills/ludus/SKILL.md` |
| Universal junior high English CAP/midterm 4-quadrant error pattern tracking, wrong question triage, student-neutral remedial drills | `skills/cap-error-pattern-tracker/SKILL.md` |
| Campbell Biology bioenergetics, cellular respiration, and ST transfer exam coaching (laryngeal/auditory physiology, cranial nerves) | `skills/campbell-bio-st-coach/SKILL.md` |
| Sound-to-form orthographic decoding, phoneme-grapheme mapping, syllable division, stress-shift vowel recovery, morphophonemics | `skills/phoneme-syllable-decoder/SKILL.md` |

### Architecture, Planning & Advisory Evaluation

| Trigger | Skill |
| :--- | :--- |
| Any `~/Developer` task start, system architecture, zero-placeholder pre-build plan (`TODO`/`TBD` ban), Simplicity Gate, or Pro/Argon/Carbon vs. Flash routing | `skills/socratic/SKILL.md` |
| "Is this worth doing?", product/feature viability verdict, batch request triage table, or 5+2 expert panel stress-test | `skills/get-more-perspectives/SKILL.md` |

### Domain Implementation (Dispatched via `@socratic`)

| Trigger / Path Scope | Skill |
| :--- | :--- |
| `*.nix` core rules, `packages/` & `overlays/`, `modules/darwin/` & `vpn-pack`, `modules/hjem/` scaffolding, `config/` & `check-links`, Oracle NixOS deploy | `@nix-dotfiles-workflow`, `@nix-packaging-and-overlays`, `@darwin-host-and-unifi-dev`, `@hjem-module-scaffolder`, `@dotfiles-and-hjem-config`, `@nixos-cloud-deploy` |
| `~/Developer/red-tape`, `~/Developer/ktoolbox` (incl. WebUI craft), `~/Developer/nix-secrets`, `MyLibrary`/Xcode/SwiftPM (incl. Cocoa UI), Gemini API SDK | `@red-tape-framework-dev`, `@ktoolbox-fullstack-dev`, `@nix-secrets-and-enclave`, `@apple-swift-cocoa-dev`, `@gemini-api-dev-bridge` |
| External GitHub repos, URLs, PDFs / macOS `mo` disk cleanup / `herdr` multi-pane orchestration / Google AI Studio Web UI relay (`studio-relay`) | `@fast-repo-reader`, `@mole`, `@herdr`, `@studio-relay` |

### Verification, Debugging, Prose & Config Health

| Trigger | Skill |
| :--- | :--- |
| Post-build diff/PR review, release gate, issue/PR triage, codebase audit | `skills/check/SKILL.md` |
| Bug, crash, test failure, regression, `git bisect`, screenshot regression, native freeze | `skills/hunt/SKILL.md` |
| Agent ignoring instructions, hook/MCP failure, `AGENTS.md` drift, skill bloat audit | `skills/health/SKILL.md` |
| Polishing prose, cutting AI tone, release notes, maintainer replies, technical copy | `skills/write/SKILL.md` |
| Traditional Chinese (Taiwan, zh-Hant-TW) localization, NAER terminology standardization, CJK punctuation hygiene, cross-strait term auditing | `skills/zh-hant-tw-localisation-master/SKILL.md` |

## Disambiguation Rules

1. **Specificity Wins**: Domain specialists (e.g., `@nix-dotfiles-workflow`, `@ktoolbox-fullstack-dev`) take precedence over generic `@socratic` rules when editing domain paths.
2. **Plan Spec vs. Viability Judgment**: Need a concrete implementation plan -> `@socratic`; judging whether an idea or batch of requests is worth building -> `@get-more-perspectives`.
3. **Review vs. Debug vs. Config Audit**: Reviewing a clean diff or PR -> `@check`; diagnosing broken code or regression -> `@hunt`; diagnosing agent misbehavior or instruction drift -> `@health`.
4. **Release Action vs. Release Prose**: Writing changelog/announcement copy -> `@write`; tagging, verifying artifacts, pushing, or closing issues -> `@check`.
5. **Pedagogy vs. Diagnostics**: Designing sprints, scopes, or exam items -> `@plato`; dissecting student output, working-memory load, or 4-quadrant errors -> `@ludus`.

## Unified Graph Workflow

Agents should treat multi-step work as a state graph rather than a rigid linear script. Transition along explicit edges, run independent multi-target branches in parallel (`run_workflow` / subagents), and route failures back through `@hunt` or `@health` before committing.

```mermaid
flowchart TD
    Start(["User Request"]) --> P0["Phase 0: Ground and Route (@socratic)"]

    P0 -->|"Visual / Icon / UI Craft"| V1["Draft Prompt and Material Constraints"]
    P0 -->|"Multi-file Arch or Spec"| A1["Phase 1: Deep Spec (@socratic)"]
    P0 -->|"Bug / Regression / Crash"| H1["@hunt: 5-Step Evidence Ladder"]
    P0 -->|"Isolated Single-file Edit"| B2["Direct Implement (Flash / gcli)"]
    P0 -->|"Pedagogy / Student Review"| T1["@plato: Lock Cohort and Scope"] --> T2["@ludus: Diagnose Output"]

    V1 --> V2["Generate Asset (image-generator or Web Ref)"]
    V2 --> V3["Inspect Image and Alpha/Rim Bounds"]
    V3 -->|"Geometry or Blur Defect"| V1
    V3 -->|"Clean Asset"| V4["Render Production Sizes + Clipboard Preview"]
    V4 -->|"User Tweaks Hue or Rim"| V1
    V4 -->|"Approved"| V5["Install Assets and Update Color Docs"] --> Gate

    A1 -->|"Design Fork?"| Persp["@get-more-perspectives (5+2 Panel)"] --> A2
    A1 -->|"Clear Scope"| A2["Simplicity Gate + Freeze Spec in TODO.md"]
    A2 -->|"Dual-CLI Lock: Pause Planner Edits"| Handoff{"Builder Dispatch"}
    Handoff -->|"User asks for herdr and HERDR_ENV=1"| Herdr["@herdr: Start or Inspect gcli Pane"] --> B2
    Handoff -->|"Manual Terminal or Subagent"| B2
    B2 --> Gate

    H1 --> H2["Single-Sentence Root Cause + Regression Test"] --> B2

    Gate{"Repo Verification Gate"}
    Gate -->|"Fail / Regression"| H1
    Gate -->|"Pass"| Check["@check: Diff Audit and Conventional Commit"]

    Guard["Cross-Cutting: Quota or Context >= 93%"] -.->|"Freeze from Any Node"| Handover["Checkpoint TODO.md and Hand Off"]
    Drift["Cross-Cutting: Agent Instruction Drift"] -.->|"Detour"| Health["@health: Prune AGENTS.md or Skills"] -.-> P0
```

### Node Contracts & Transition Guards

| Edge / Gate | Condition & Required Evidence | Fallback / Handoff Rule |
| :--- | :--- | :--- |
| **Visual Asset Loop** | Always inspect generated images visually and verify pixel bounds/alpha before copying or bundling. | Never overwrite final project assets on an unverified draft; loop prompt deltas first. |
| **Dual-CLI & Herdr 2-Pane Handoff** | Freeze unambiguous values (paths, signatures, hex tokens) in `TODO.md` before handoffs. Under `HERDR_ENV=1` (`agy` <-> `copilot-cli`), `agy` owns local edits, verification, and commits; `copilot-cli` stays strictly read-only for external scouting and red-team code review; `dgemini` (OAuth) is for coarse doc reading only. | Never mutate the same files concurrently across `agy`, `copilot-cli`, or `gcli`. |
| **`@herdr` Pane Orchestration** | Engage only when the user explicitly asks to use Herdr AND `test "${HERDR_ENV:-}" = 1` succeeds. | Outside `HERDR_ENV=1`, report unavailability cleanly and fall back to manual terminal handoff or native subagents. |
| **Fan-Out Dispatch** | When tasks split cleanly across independent files or review lenses, use `run_workflow` or scoped subagents. | Aggregate results into one verification pass before committing. |
| **Verification Gate** | Apply repo precedence (`@nix-dotfiles-workflow` matrix for Nix; `swift test` + `xcodebuild` + `codesign` for Apple; `pytest` / `vitest` for `ktoolbox`). | Any non-zero exit routes directly back to `@hunt` instead of ad-hoc patches. |
| **93% Quota Guard** | Stop starting new graph branches when session quota or context approaches 93%. | Checkpoint completed state and exact remaining specs into `TODO.md`. |

## 3-Tier Offload Workflow

- **Muse VM (3B tokens)**: Deep codebase research, cross-repo tracing, and initial analysis (read-only access to `MacBook-Pro` via `muse-readonly-wrapper`).
- **AI Studio (`studio-relay`)**: Long-form spec drafting (`discuss` with `system_instructions`) and multimedia (`draw`/`tts`/`lyria`) over Helium CDP (port `9223`) after research, saving `agy` and `dapp` quota.
- **Local `agy` / `/swarm`**: Coordinator defaults to `Gemini 4 Neon (Low)`; handles surgical edits, `nix flake check` / `darwin-rebuild`, and git commits.
- **`gemini-app` (`dapp`)**: Standalone queries/lookup, research, or fallback implementation when Claude quota is exhausted.

## Model Routing & MCP Boundaries (Swarm & Main Session)

- **3-Phase Model Policy**:
  - **Phase 0 (Scout & Compaction)**: `Gemini 4 Hydrogen` (with `rg`, `fd`, `git diff`, `gemini_search_docs`).
  - **Phase 1 (Deep Reasoning & Planning)**: `Gemini 4 Neon (Low)` or `Claude Sonnet 5.5 (Medium)`.
  - **High-Risk Escalation**: `Gemini 4 Carbon` or `Claude Opus 5.5` (`red-tape` DAG, Hjem Manifest v3, NixOS lockout configs, or after 2 failed build/test loops).
  - **Phase 2 (Surgical Patching & Verification)**: Drop back to `Gemini 4 Hydrogen` for edits, `nixfmt`/`pedantix.toml`, and git commits.
- **`onemin-mcp` Boundary**: `/swarm` workers do **not** inherit main-session MCP servers. All `onemin-mcp` calls (`onemin_chat`, `onemin_compare`, `onemin_batch`) must be executed by the main-session coordinator, never delegated to workers. Never silently fall back to an unagreed model (e.g., `gpt-4o-mini`) on quota/credit limits—ask the user first.
- **Other MCPs**: `gemini-api-docs` (`gemini_search_docs` with `language` + `scope: "sdk"`, never `Previous SDK`), `gemini-app` (local Gemini desktop Task mode), `context7` (library docs), `agx` (local conversation/task management).
- **Swarm Brief Rule**: Because `/swarm` workers start fresh without conversation history, every worker `brief` must explicitly state its target files, verification command, and `RESOLVER.md` / domain skill to follow.
