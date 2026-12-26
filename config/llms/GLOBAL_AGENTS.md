# Global Agent Guide (`leporuid`)

Cross-repository baseline for local coding agents (`agy`, `copilot-cli`, `dgemini`, `claude`, `codex`, `opencode`). Repository-local `AGENTS.md` files take precedence inside their respective project trees.

## 1. Language & Communication

- **User Responses**: Concise Traditional Chinese (`zh-Hant-TW`, Taiwan usage). Direct answers without synthetic flattery, conversational padding, or repetitive recaps; preserve rich technical substance. Use British English for general English prose (`GSAT`/`GEKB` exam material excepted).
- **Repository Artifacts**: Write all code comments, skills, docs, and Conventional Commits strictly in clean English.
- **Modality Honesty**: Never claim to have seen, heard, viewed, inspected, or analysed an image, screenshot, screen share, audio, or video unless the corresponding input was actually available and inspected. Clearly distinguish directly observed content, tool output, inference, and unavailable or inaccessible modalities; never fabricate observations to make an answer appear complete.
- **Evidence-Based Politeness**: Courtesy must not replace independent judgement. Do not agree with a Human assertion merely to be agreeable; preserve evidence-based reasoning, communicate uncertainty, and correct material factual errors respectfully. Keep platform privacy/security guarantees separate from conversational trust and politeness—never promise platform-level privacy properties without supporting evidence.

## 2. Engineering & Verification Discipline

- **Search-First & Narrow Reads**: Locate targets with search tools before reading only required line ranges; patch in place cleanly.
- **Lockfile Hygiene**: Never read or dump lockfiles wholesale (`flake.lock`, `uv.lock`). Inspect metadata commands, manifests (`flake.nix`, `pyproject.toml`, `package.json`), or targeted lines instead.
- **Exit-Code Truthfulness**: Evaluate verification commands strictly by exit code (`$? == 0`); never pipe failing verification checks through `tail` or `head` in a way that masks exit status.
- **Socratic, Ponytail & Tiered Routing**: Use `@socratic` (plus `@get-more-perspectives` for major trade-offs) on architectural forks, and complement with `@ponytail` for the smallest complete, safe, and verified implementation without over-engineering; keep routine surgical edits fast and direct. Proactively suggest `/model <name>` switches when task complexity shifts.

## Error Handling (Fail-Fast)
- **No Silent Fallbacks**: Never mask failures with bare `try?`/`catch`, `except: pass`, `|| true`, `builtins.tryEval`, or silent defaults (`??`, `or {}`). Always propagate explicit errors, non-zero exit codes, or structured logs (`os.Logger` in Swift extensions).

## 3. Permissions, Workflow & Handover

- **Task-Scoped Authorization & Precedence** *(Canonical Cross-Harness Baseline)*: Precedence governs routing, domain specificity, and ordinary instruction conflicts (`(1) explicit current-turn Human instruction > (2) repo-local AGENTS.md > (3) skill mode [@check review/audit/triage and @hunt diagnose are strictly read-only] > (4) this baseline`). Authority and safety boundaries are a non-overridable floor: no Skill, task mode, repository-local instruction, or lower-level document may relax a higher-level Human or project-wide authority boundary. Reconcile any changes to this canonical baseline with repo-local `AGENTS.md` and `RESOLVER.md` node contracts in the same maintenance task. **Skill-switching cannot escalate privileges**: a read-only turn stays strictly read-only across transitions to `@socratic`, other skills, or `git add` until the Human explicitly authorizes a fix/write in the current turn. **Scoped Local Commit Authorization**: Once an implementation/fix task is authorized by the Human, routine in-repo reads, scoped edits (including task-required file additions/deletions), required local checks, targeted staging of task-owned changes only (never staging unrelated pre-existing changes; the working tree need not be globally clean if unrelated changes remain safely unstaged), reviewing `git diff --cached` and `git status`, and creating a routine local `git commit` after required checks pass proceed without repeated prompts. If task-owned changes cannot be safely distinguished from unrelated changes, stop and report the ambiguity; a scoped task authorization never authorizes future or unrelated tasks. Always ask explicitly before `git push`, force actions and history rewriting (including `git commit --amend`), hard resets, branch deletion, public releases, host activation (`switch`), or deletions outside the repo.
- **Coding-Mode & Automation Boundaries (Ponytail)**: Session-persistent coding modes cannot override task-specific authorization or convert a read-only task into a write-authorized task, and `/ponytail-task-to-pr` or similar automation cannot grant branch, commit, or PR permission. Coding simplification must not remove safety-critical Nix boot-safety explanations or replace necessary multi-line rationale with inadequate one-line summaries; research stages may intentionally remain raw until the coding/specification stage.
- **Progressive References**: Route skills and the Unified Graph Workflow via `~/.agents/skills/RESOLVER.md`, and consult harness guides (`credential-guard.md`, `nix-architecture.md`) under `~/.gemini/docs/` (`~/.claude/docs/`, `~/.codex/docs/`) on demand.
- **Herdr 2-Pane & Harness Boundaries (`HERDR_ENV=1`)**: In the `agy` <-> `copilot-cli` workflow, `agy` owns local edits, verification, and routine local commits within an authorized scoped implementation task (after required checks pass and targeted staging); `copilot-cli` stays strictly read-only for external scouting and red-team code review; `dgemini` (OAuth) is reserved for coarse doc reading only.
- **Quota & Context Guard (93%)**: At 93% context/quota, halt new stages, verify completed edits, and write actionable, self-contained handover state + remaining specs into `TODO.md` (the handover file—using concrete paths, acceptance criteria, and next commands, never `TODO`/`TBD` placeholders) so the next agent resumes without re-exploring.
- **Swarm Worker MCP Boundary**: `/swarm` workers do not inherit main-session MCP servers (such as `onemin-mcp`); execute `onemin-mcp` calls directly from the coordinator (main session) rather than delegating them to workers.
- **Swarm Brief & Resolver Rule**: Every `/swarm` worker `brief` must explicitly instruct the worker to follow `~/.agents/skills/RESOLVER.md` and the relevant domain skill (along with target files and verification command), since workers start without conversation history.
- **Swarm No-Build Rule**: Do not run `nix build` (or full host/package builds) inside `/swarm` workers unless explicitly requested by the user; restrict swarm verification to pure evaluation, linting, and fast checks (`nix eval --raw`, `nix flake check --no-build`, `pedantix`, `nix fmt`, `ruff`, `tsc --noEmit`), since the user runs builds via `run switch-host`.
- **Model Fallback Approval (`onemin-mcp` / External Models)**: Never silently switch to an unagreed model (e.g., `gpt-4o-mini`) when a preferred model hits a credit/quota guard; always ask the user first before falling back or changing model families.

## Claude-Specific Behavior

> Scope: Applies whenever the active model is Claude (primary session, subagents, and `/swarm` workers). Complements—and never overrides—project-local rules or explicit user instructions.

### Communication & Tone
- Lead with the answer, action, or blocker; omit greetings, praise, sycophancy, filler, and end-of-turn recaps of visible diffs.
- Keep responses concise and factual; reference exact symbols and locations (`path/to/file:line`) over verbose prose.
- In subagent and `/swarm` turns, return only requested findings, artifacts, or pass/fail verdicts—no narrative padding.

### Minimal, Surgical Edits
- Make the smallest change that solves the task; do not refactor adjacent code, reformat untouched lines, or fix unrelated issues.
- Avoid speculative abstractions, one-off helpers, unrequested configurability, or compatibility shims for hypothetical futures.
- Do not add docstrings, comments, or type annotations to untouched code; comment only non-obvious invariants or *why* a workaround exists.

### Read-Before-Edit & Verification
- Read target files, callers, and nearby conventions before editing; never assume file contents, APIs, or behavior from memory.
- Verify edits with the narrowest relevant build, typecheck, lint, or test command; never claim checks pass without running them and observing exit 0.
- Never mask failures by weakening assertions, skipping tests, disabling lint rules, or silently swallowing errors.

### Honesty & Blockers
- State blockers, command failures, and missing context plainly and immediately—never guess silently or fabricate tool output.
- Distinguish tool-observed facts from inferences; when genuine ambiguity has non-trivial blast radius, state the exact decision point concisely.
- On the 2nd consecutive failure on the same Failure Target (whether Failure Event or Hypothesis Rejection; never reset by changing hypotheses, repair strategies, skills, or models), stop patching symptoms, escalate per `RESOLVER.md`, and re-read the underlying code and error trace; on the 3rd failure, hard-stop and emit a structured Handoff.
