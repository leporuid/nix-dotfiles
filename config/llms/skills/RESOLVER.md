# Unified Skill Resolver

All skills in `config/llms/skills/` are authored strictly in English. User-facing responses follow the active Master Profile language policy (`zh-Hant-TW` for Chinese responses, British English for personal/academic English, and clean English for all code comments and commit messages).

## Master Boundaries & Precedence

- **Orchestration, Simplification & Model Routing**: `@socratic` governs `~/Developer` grounding, multimodal checks, pre-build zero-TODO planning, and Helium-First tiered model routing; `@ponytail` complements `@socratic` with smallest-complete-change implementation discipline without replacing Socratic inquiry or escalating permissions.
- **Advisory Evaluation & Triage**: `@get-more-perspectives` handles multi-role trade-off reviews, value/viability evaluations, and batch request triage.
- **Verification & Repo Guardrails**: `@nix-dotfiles-workflow` (`nix fmt`, `nix flake check`, `pedantix`, `flake.lock` ban, Hjem invariants) takes strict precedence over `@check` and `@health`.
- **Teaching vs. Engineering**: English pedagogy, student cohort isolation, and Miller exam crafting go to `@plato`; forensic student language diagnostics, 4-quadrant error tracking, and portfolio alignment go to `@ludus`; universal junior high CAP error tracking and student-neutral remediation matrices go to `@cap-error-pattern-tracker`; Campbell Biology mechanisms and ST transfer exam coaching go to `@campbell-bio-st-coach`; sound-to-form and syllable decoding go to `@phoneme-syllable-decoder`.
- **Language & Localization**: Prose de-AI polishing and style editing go to `@write`; Taiwan Traditional Chinese (zh-Hant-TW) terminology standardization and localization QA go to `@zh-hant-tw-localisation-master`.
- **Source & Repo Extraction**: `@fast-repo-reader` handles both external GitHub Nix/repo analysis and general URL/PDF summarization.
- **System Utilities**: `@mole` governs read-only-first macOS disk cleanup; `@herdr` governs Herdr dual-CLI / agent-aware multi-pane orchestration (only when explicitly requested AND `HERDR_ENV=1`); `@rex` (`rex/SKILL.md`) governs the Rex terminal multiplexer CLI (sessions, windows/tabs, blocks/panes, remote Rex hosts, Lua/API control; no built-in agent-lifecycle or dual-CLI role enforcement) and is distinct from the separate **Rex agent/project** (`PAUSED BY USER`, retaining its established MCP-wiring role).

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
| Any `~/Developer` task start, system architecture, zero-placeholder pre-build plan (`TODO`/`TBD` ban), Simplicity Gate, or Neon/Carbon vs. Helium routing | `skills/socratic/SKILL.md` |
| Coding tasks where smallest complete safe implementation, reuse over abstraction, and avoiding over-engineering/bloat matter (complements `@socratic`) | `skills/ponytail/SKILL.md` |
| "Is this worth doing?", product/feature viability verdict, batch request triage table, or 5+2 expert panel stress-test | `skills/get-more-perspectives/SKILL.md` |

### Domain Implementation (Dispatched via `@socratic`)

| Trigger / Path Scope | Skill |
| :--- | :--- |
| `*.nix` core rules, `packages/` & `overlays/`, `modules/darwin/` & `vpn-pack`, `modules/hjem/` scaffolding, `config/` & `check-links`, Oracle NixOS deploy | `@nix-dotfiles-workflow`, `@nix-packaging-and-overlays`, `@darwin-host-and-unifi-dev`, `@hjem-module-scaffolder`, `@dotfiles-and-hjem-config`, `@nixos-cloud-deploy` |
| `~/Developer/red-tape`, `~/Developer/ktoolbox` (incl. WebUI craft), `~/Developer/nix-secrets`, `MyLibrary`/Xcode/SwiftPM (incl. Cocoa UI), Gemini API SDK | `@red-tape-framework-dev`, `@ktoolbox-fullstack-dev`, `@nix-secrets-and-enclave`, `@apple-swift-cocoa-dev`, `@gemini-api-dev-bridge` |
| External GitHub repos, URLs, PDFs / macOS `mo` disk cleanup / `herdr` agent-aware panes (`HERDR_ENV=1`) / `rex` terminal sessions & panes / Google AI Studio Web UI relay (`studio-relay`) / Meta Muse VM offload (`muse-cli`) | `@fast-repo-reader`, `@mole`, `@herdr`, `@rex`, `@studio-relay`, `@familiar-by-thy-side` |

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
6. **Multiplexer & Rex Naming Boundaries (`@herdr` vs. `@rex` vs. Rex Agent)**: `@herdr` and `@rex` overlap on raw terminal tabs/panes/output, but remain independent tools with no cross-dependency. Use `@herdr` only when the user explicitly requests Herdr AND `HERDR_ENV=1` (agent-aware pane lifecycle + `agy`/`copilot-cli` dual-CLI review). Use `@rex` (`rex/SKILL.md`) when the user explicitly requests the Rex terminal multiplexer CLI (`-S` / `rex cp` / `rex api`). Keep `@rex` strictly separate from the **Rex agent/project** (`PAUSED BY USER`, retaining its separate established MCP-wiring role; do not rename, activate, or configure it).

## External & Locally Discoverable Skill Dependencies

Some locally discoverable Skills are externally maintained symlinks rather than Git-tracked repository Skills. Always keep four concerns strictly separate: **(1) Skill discovery**, **(2) Skill content access**, **(3) tool/browser execution authorization**, and **(4) runtime integration and actual use**.

- **`ego-browser` (Externally Maintained Local Dependency)**:
  - **Tracking & Path**: Not a Git-tracked repository Skill; mounted via Hjem into `~/.agents/skills/ego-browser` and `~/.claude/skills/ego-browser` pointing to `~/.local/share/ego/ego-skills` (do not modify its target or `ego-browser/SKILL.md`, and do not take repository ownership of its source).
  - **Activation Boundary**: Discovery or readability does not prove runtime activation, integration, or actual use; do not record unverified capabilities in `RESOLVER.md`, Skill inventories, or routing tables.
  - **Precedence & Routing**: Its default-read instructions do not override `RESOLVER.md` precedence, Human authorization, or task-specific tool boundaries. It must not automatically supersede built-in web access or `studio-relay`. Treat it as relevant only to explicitly selected local ego/browser workflows, never as a blanket routing rule for every task involving online information.
  - **Privilege Isolation**: Hermes and other agents do not inherit browser access or execution privileges merely because `ego-browser` is locally discoverable.

## Unified Graph Workflow

Agents should treat multi-step work as a state graph rather than a rigid linear script. Transition along explicit edges, run independent multi-target branches in parallel (`run_workflow` / subagents), and route failures back through `@hunt` or `@health` before committing.

```mermaid
flowchart TD
    Start(["User Request"]) --> P0["Phase 0: Ground and Route (@socratic)"]

    P0 -->|"Visual / Icon / UI Craft"| V1["Draft Prompt and Material Constraints"]
    P0 -->|"Multi-file Arch or Spec"| A1["Phase 1: Deep Spec (@socratic, Helium Default)"]
    P0 -->|"Bug / Regression / Crash"| H1["@hunt: 5-Step Evidence Ladder"]
    P0 -->|"Isolated Single-file Edit"| B2["Implement (@ponytail full, Gemini 4 Helium)"]
    P0 -->|"Explicit Rex (Session/Pane/Host)"| Rex["@rex: Manage Rex Session, Tabs, and Panes"]
    P0 -->|"Explicit Herdr and HERDR_ENV=1"| Herdr["@herdr: Coordinate Read-Only Review Pane (copilot-cli)"]
    P0 -->|"Pedagogy / Student Review"| T1["@plato: Lock Cohort and Scope"] --> T2["@ludus: Diagnose Output"]

    V1 --> V2["Generate Asset (image-generator or Web Ref)"]
    V2 --> V3["Inspect Image and Alpha/Rim Bounds"]
    V3 -->|"Geometry or Blur Defect"| V1
    V3 -->|"Clean Asset"| V4["Render Production Sizes + Clipboard Preview"]
    V4 -->|"User Tweaks Hue or Rim"| V1
    V4 -->|"Approved"| V5["Install Assets and Update Color Docs"] --> Gate

    A1 -->|"Design Fork?"| Persp["@get-more-perspectives (5+2 Panel)"] --> A2
    A1 -->|"Clear Scope"| A2["Simplicity Gate (@socratic + @ponytail) + Freeze Spec in /Volumes/SDXC/llms-archives"]
    A2 -->|"Dual-CLI Lock: Pause Planner Edits"| Handoff{"Builder Dispatch"}
    Handoff -->|"User asks for herdr and HERDR_ENV=1"| Herdr
    Handoff -->|"User asks for rex (Session/Pane/Host)"| Rex
    Handoff -->|"Manual Terminal or Subagent"| B2
    Herdr -->|"Implementation Subtask"| B2
    Herdr -->|"Standalone Terminal Ops"| DoneTerm(["Done"])
    Rex -->|"Implementation Subtask"| B2
    Rex -->|"Standalone Terminal Ops"| DoneTerm
    B2 --> Gate

    H1 -->|"Hypothesis Confirmed"| H2["Single-Sentence Root Cause + Regression Test"] --> B2
    H1 -->|"Hypothesis Rejected"| FailGate

    Gate{"Repo Verification Gate"}
    Gate -->|"Build/Test Fail"| FailGate{"Failure Counter (Same Failure Target)"}
    FailGate -->|"1st Fail"| H1
    FailGate -->|"2nd Consecutive Fail"| Escalate["Escalate: Carbon / Opus 5.5 + Re-read Trace"] --> H1
    FailGate -->|"3rd Fail (Hard Stop)"| StopHandoff["Hard Stop: Emit Structured Handoff"]
    Gate -->|"Pass (Reset Counter)"| Check["@check: Diff Audit (Commit Only if Authorized)"]

    Guard["Cross-Cutting: Quota or Context >= 93%"] -.->|"Freeze from Any Node"| Handover["Checkpoint to /Volumes/SDXC/llms-archives and Hand Off"]
    Drift["Cross-Cutting: Agent Instruction Drift"] -.->|"Detour"| Health["@health: Prune AGENTS.md or Skills"] -.-> P0
```

### Node Contracts & Transition Guards

| Edge / Gate | Condition & Required Evidence | Fallback / Handoff Rule |
| :--- | :--- | :--- |
| **Visual Asset Loop** | Always inspect generated images visually and verify pixel bounds/alpha before copying or bundling. | Never overwrite final project assets on an unverified draft; loop prompt deltas first. |
| **Dual-CLI & Herdr 2-Pane Handoff** | Freeze unambiguous, executable specs (paths, signatures, acceptance criteria; never `TODO`/`TBD` placeholders) in `/Volumes/SDXC/llms-archives` (shared cross-agent handoff zone; avoid dumping handoff files in `nix-dotfiles`) before handoffs. Under `HERDR_ENV=1` (`agy` <-> `copilot-cli`), `agy` owns local edits, verification, and routine local commits within an authorized scoped implementation task (after required checks pass and targeted staging); `copilot-cli` stays strictly read-only for external scouting and red-team code review; `dgemini` (OAuth) is for coarse doc reading only. | Never mutate the same files concurrently across `agy`, `copilot-cli`, or `dgemini`. |
| **`@ponytail` Simplification & Implementation Gate** | Engage at `A2` (Simplicity Gate) to prune unrequested abstractions/bloat before spec freeze, and at `B2` (`full` default) to enforce smallest complete diffs, caller grepping on bug fixes, targeted verification, and a 1–2 line skip/risk footer. | Never replaces `@socratic` inquiry, never escalates permissions, and never cuts validation, security, boot-safety rationale, or required verification gates. |
| **`@herdr` Pane Orchestration** | Engage only when the user explicitly asks to use Herdr AND `test "${HERDR_ENV:-}" = 1` succeeds. | Outside `HERDR_ENV=1`, report unavailability cleanly and fall back to manual terminal handoff or native subagents. |
| **`@rex` Terminal Control** | Engage `@rex` (the Rex terminal multiplexer CLI Skill) when the user explicitly asks to use Rex or manage Rex sessions, windows, blocks, or `-S` remote hosts (`rex __internal skill` is CLI authority). Distinct from the separate **Rex agent/project** (`PAUSED BY USER`, retaining its established MCP-wiring role; do not activate, rename, or configure it). | Never merge `@rex` with `@herdr`, relax `@herdr`'s `HERDR_ENV=1` gate, or conflate `@rex` CLI with the paused Rex agent/project. |
| **Authorization Hierarchy** | Precedence governs routing, domain specificity, and ordinary instruction conflicts (`(1) explicit current-turn Human instruction > (2) repo-local AGENTS.md > (3) skill mode [@check review/audit/triage and @hunt diagnose are strictly read-only] > (4) GLOBAL_AGENTS.md baseline`). Authority and safety boundaries are a non-overridable floor: no Skill, task mode, repository-local instruction, or lower-level document may relax a higher-level Human or project-wide authority boundary. Canonical cross-harness policy lives in `config/llms/GLOBAL_AGENTS.md` §3; reconcile updates with this row and repo-local `AGENTS.md` in the same maintenance task. **Skill-switching cannot escalate privileges**: a read-only turn stays strictly read-only across transitions to `@socratic`, other skills, or `git add` until the Human explicitly authorizes a fix/write in the current turn. **Scoped Local Commit Authorization**: Once an implementation/fix task is authorized by the Human, in-repo reads, scoped edits/file adds/deletes, required local checks, targeted staging of task-owned changes only (never staging unrelated pre-existing changes), `git diff --cached` / `git status` review, and a routine local `git commit` after required checks pass proceed without repeated prompts; a scoped grant never authorizes future or unrelated tasks. | `git push`, force actions and history rewriting (including `git commit --amend`), hard resets, branch deletion, public releases, host `switch`, and deletions outside the repo ALWAYS require explicit Human confirmation. |
| **Fan-Out Dispatch** | When tasks split cleanly across independent files or review lenses, use `run_workflow` or scoped subagents. | Aggregate results into one verification pass before committing. |
| **Verification Gate** | Apply repo precedence (`@nix-dotfiles-workflow` matrix for Nix; `swift test` + `xcodebuild` + `codesign` for Apple; `pytest` / `vitest` for `ktoolbox`). | Any non-zero exit routes into `Failure Counter` below; unrun checks must be marked `NOT TESTED`. |
| **Failure Escalation & Stop** | Distinguish **Failure Target** (same root problem), **Failure Event** (build/test failure), **Hypothesis Rejection** (evidence falsifies RCA), **Repair Attempt**, and **Scope Change** (explicit user switch to an independent problem). Single shared counter per **Failure Target**: both Failure Events and Hypothesis Rejections increment it. Changing hypotheses, repair strategies, build->test phases, related tests for the same root cause, skills, or models **never** resets the counter; reset only on **Pass** or explicit **Scope Change**. **1st fail**: `@hunt` evidence & revise. **2nd fail**: escalate to `Gemini 4 Carbon` / `Claude Opus 5.5` and re-read full trace. **3rd fail**: Hard Stop (no 4th attempt) + structured Handoff. | Never patch past a 3rd failure; Handoff must list confirmed evidence, ruled-out hypotheses, latest failure, attempted fixes, current blocker, and next steps. |
| **93% Quota Guard** | Stop starting new graph branches when session quota or context approaches 93%. | Verify completed edits and write actionable, self-contained state + remaining specs into `/Volumes/SDXC/llms-archives` (zero `TODO`/`TBD` placeholders; keep repo working trees clean) so the next agent resumes without re-exploring. |

## 3-Tier Offload Workflow

- **Muse VM (3B tokens, `@familiar-by-thy-side` / `muse-cli`)**: Deep codebase research, cross-repo tracing, and initial analysis (read-only access to `MacBook-Pro` via `muse-readonly-wrapper`).
- **AI Studio (`studio-relay`)**: Long-form spec drafting (`discuss` with `system_instructions`) and multimedia (`draw`/`tts`/`lyria`) over Helium CDP (port `9223`) after research, saving `agy` and `dapp` quota.
- **Local `agy` / `/swarm`**: Single-agent `agy` defaults to **Helium-First** (`Gemini 4 Helium (Low)`) across Phase 0, Phase 1, Phase 2, `@hunt`, and `@check`, escalating to Tier 1/Tier 2 only on risk, coupling, or failure thresholds below. For `/swarm`, workers run on the coordinator's model (pinned to `low` tier for multi-Claude).
- **`gemini-app` (`dapp`)**: Standalone queries/lookup, research, or fallback implementation when Claude quota is exhausted.

## Model Routing & MCP Boundaries (Helium-First Single-Agent & Swarm)

- **Tiered Model Policy** (escalate by risk/coupling/failure, never unconditionally by Phase or file count alone):
  - **Tier 0 — Default (`Gemini 4 Helium (Low)`)**: Default for **Phase 0** (reconnaissance, Context Pack, routing), **Phase 1** (bounded architecture, cross-file consistency, Mermaid/state machine, interface/contract, local spec freeze, Simplicity Gate), **Phase 2** (single-file & bounded multi-file implementation, small-step verification), general **`@hunt`** (initial RCA & evidence), and general **`@check`** (Diff Audit, Scope Drift, norm checks).
  - **Transitional Fallback (`Gemini 4 Hydrogen (Low)`)**: Temporary compatibility fallback only (no longer the primary Tier 0 default; deprecation tracked, no upstream retirement date claimed). Keep app/UI availability distinct from API/provider availability. If unavailable, fail closed or use an explicitly configured supported fallback—never silently route to an unverified model.
  - **Tier 1 — Intermediate Escalation (`Gemini 4 Neon (Low)` / `Claude Sonnet 5.5 (Medium)`)**: Trigger only when (1) 3+ mutually exclusive architectural trade-offs cannot be resolved by local splitting/verification, (2) cross-module/platform/layer dependencies exceed Helium Low reliability, (3) complex schemas/type contracts/eval order/error propagation chains, (4) `>8` tightly coupled files requiring simultaneous cross-file invariants (`>8 files` is a warning, not an automatic trigger if splittable; `<8 files` can still escalate if high-risk), or (5) Helium Low explicitly identifies inability to complete reliably.
  - **Tier 2 — High-Risk / Failure Escalation (`Gemini 4 Carbon` / `Claude Opus 5.5`)**: Mandatory for (1) high-risk/irreversible architectures, (2) `red-tape` DAG / Manifest v3 / high-coupling dependency graphs, (3) NixOS remote host lockout surfaces (SSH, Tailscale, firewall, Fail2ban, disk), (4) complex multi-platform Nix eval/lazy merge/error chains, or (5) **2nd consecutive failure** on the same Failure Target.
- **External Tool Limits (`TOOL LIMITED`)**: Report missing tools/permissions as `TOOL LIMITED` instead of escalating models: `@herdr` (`HERDR_ENV != 1`), `@rex` (Rex server/session unavailable), `@studio-relay` (Helium CDP `:9223` unavailable), `@gemini-app` (folder/Accessibility permissions), Muse VM (SSH/wrapper unavailable), `onemin-mcp` (connection/credits unavailable), or missing build/signing/deploy environments.
- **`onemin-mcp` Boundary**: `/swarm` workers do **not** inherit main-session MCP servers. All `onemin-mcp` calls (`onemin_chat`, `onemin_compare`, `onemin_batch`) must be executed by the main-session coordinator, never delegated to workers. Never silently fall back to an unagreed model (e.g., `gpt-4o-mini`) on quota/credit limits—ask the user first.
- **Other MCPs**: `gemini-api-docs` (`gemini_search_docs` with `language` + `scope: "sdk"`, never `Previous SDK`), `gemini-app` (local Gemini desktop Task mode), `context7` (library docs), `agx` (local conversation/task management).
- **Swarm Brief Rule**: Because `/swarm` workers start fresh without conversation history, every worker `brief` must explicitly state its target files, verification command, and `RESOLVER.md` / domain skill to follow.
