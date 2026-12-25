# Hermes Supervised-Learning Cycle Template & Worked Example

This document provides a reusable supervised-learning task template and a compact worked example for evaluating Hermes on structured repository workflows.

## Authority, Ownership & Safety Boundaries

This template is **documentation for supervised learning only**. It does **not**:

- Install, deploy, or configure Hermes.
- Modify `MEMORY.md` or `USER.md`.
- Grant Hermes repository, shell, or browser/tool permissions.
- Grant Hermes Skill ownership.
- Automatically promote a completed task into a reusable Skill.
- Bypass Track 1 or Track 2 verification gates.

Additional standing boundaries:

- **Skill Ownership**: Gemini-owned learning and pedagogical Skills remain under their established ownership boundaries.
- **Ponytail Coding-Discipline Boundaries**: Session-persistent coding modes cannot override task-specific authorisation or convert a read-only task into a write-authorised task; `/ponytail-task-to-pr` or similar automation cannot grant branch, commit, or PR permission; coding simplification must not strip safety-critical Nix boot-safety explanations or collapse necessary multi-line rationale into inadequate one-line summaries; research stages may intentionally remain raw until the coding/specification stage.
- **Report vs. Approval**: Delivering a report, template, or worked example is neither Human approval nor Skill graduation.

---

## Evidence Attribution & Lifecycle Tags

Every material claim in a supervised-learning record must carry an evidence tag:

| Evidence Tag | Meaning |
| :--- | :--- |
| `HUMAN_CONFIRMED` | Explicitly confirmed or decided by the Human. |
| `SOURCE_DOCUMENT_VERIFIED` | Directly verified against a tracked source file in the repository or cited primary document. |
| `INDEPENDENTLY_VERIFIED` | Verified by an independent check, command output, or second-party audit. |
| `AGENT_REPORTED` | Reported by an agent without independent re-verification. |
| `INFERRED` | Reasoned from available context; not directly observed. |
| `UNRESOLVED` | Open question, missing source, or unverified runtime behaviour. |

Where applicable, also record the **lifecycle state**:

`Proposed` | `Approved` | `Authorised` | `Implemented` | `Runtime-verified`

---

## Part 1 — Reusable Supervised-Learning Task Template

```markdown
# Supervised-Learning Record: <TASK-ID>

- **Learner**: Hermes (or named target agent)
- **Mentor / Reviewer**: <Human / Reviewer Agent>
- **Repository / Context**: <repo path or scope>
- **Lifecycle State**: Proposed | Approved | Authorised | Implemented | Runtime-verified

## 1. Task Intake and Scope
- Objective:
- In-scope paths / artefacts:
- Explicitly out-of-scope / deferred items:

## 2. Permission and Authority Boundary
- Mode (Read-only / Scoped Write / Scoped Commit):
- Explicit Human authorisation reference (`HUMAN_CONFIRMED`):
- Prohibited actions (push, host switch, external target edits, dirty-worktree disturbance):

## 3. Baseline Source Inspection
- Initial `git status --short` baseline (`INDEPENDENTLY_VERIFIED`):
- Source files inspected (`SOURCE_DOCUMENT_VERIFIED`):
- Missing or external sources noted (`UNRESOLVED`):

## 4. Initial Attempt or Demonstrated Workflow
- Summary of initial output / artefact (`AGENT_REPORTED`):
- Key assumptions made (`INFERRED`):

## 5. Mentor Review and Evidence-Based Feedback
- Defects, policy conflicts, or unsupported claims identified (`INDEPENDENTLY_VERIFIED` / `HUMAN_CONFIRMED`):
- Required corrections:

## 6. Corrected Attempt
- Targeted revisions applied:
- Evidence tags updated:

## 7. Independent Verification
- Verification commands / checks run and exact results (`PASS` / `FAIL` / `NOT RUN`):
- Diff and worktree baseline comparison (`INDEPENDENTLY_VERIFIED`):

## 8. Held-Out or Boundary-Case Evaluation
- Boundary / held-out test cases applied:
- Pass / Fail observations (or `NOT RUN` if deferred):

## 9. Final Assessment
- What succeeded:
- Remaining gaps or `UNRESOLVED` items:
- Generalisation verdict (note: a single pass does not prove generalisation):

## 10. Reusable-Learning Proposal
- Candidate rule, checklist, or workflow adjustment (`Proposed`):
- Why it should remain documentation vs. graduate to a Skill:

## 11. Human Approval Decision
- Decision (`HUMAN_CONFIRMED`): Approved | Rejected | Deferred
- Conditions / next gate:

## 12. Provenance and Version References
- Source commits / file paths / review IDs:
- Date and reviewer sign-off:
```

---

## Part 2 — Compact Worked Example (Skill-Architecture Review & Correction Cycle)

> **Limitation Notice**: This single review cycle is a **workflow demonstration only**. It is **not** proof that Hermes has learned, internalised, or generalised the workflow, and it does not grant Hermes permissions, Skill ownership, or Skill graduation.

### 1. Task Intake and Scope
- **Objective**: Audit and align AI collaboration rules, Skill governance (`ego-browser`, `gemini-api-dev-bridge`, `rex`), cross-harness behaviour baselines, and reusable evaluation/learning docs in `~/Developer/nix-dotfiles` (`HUMAN_CONFIRMED`).
- **Out of Scope**: Modifying external `ego-browser` target, external Gemini App Skills, canonical Master Profile/`USER.md` (not present in repo), Nix builds/switches, archive reorganisation, or deploying Hermes (`HUMAN_CONFIRMED`).

### 2. Permission and Authority Boundary
- **Review Phase**: Strictly read-only (`HUMAN_CONFIRMED`).
- **Implementation Phase**: Scoped implementation and task-scoped commits authorised by Human (`GATE-1` & `GATE-2`, `HUMAN_CONFIRMED`); remote push prohibited; pre-existing dirty worktree files (`agy.fish`, `agyy.fish`, Ghostty, Rex `init.lua`, `ego-browser` symlink, `docs/architecture/`) strictly untouched.

### 3. Baseline Source Inspection
- Inspected `AGENTS.md`, `config/llms/GLOBAL_AGENTS.md`, `config/llms/skills/RESOLVER.md`, `config/llms/skills/gemini-api-dev-bridge/SKILL.md`, and `docs/ai/README.md` (`SOURCE_DOCUMENT_VERIFIED`).
- Observed dirty worktree baseline via `git status --short` (`INDEPENDENTLY_VERIFIED`).

### 4. Initial Attempt (Review-01)
- Produced initial Skill inventory and architecture review (`AGENT_REPORTED`).
- Included over-broad assumptions about `ego-browser` runtime use and did not fully separate discovery from execution authorisation (`INFERRED`).

### 5. Mentor Review & Evidence-Based Feedback (GPT/DApp Review)
- Identified authorisation inconsistency: root `AGENTS.md` §5.5 bundled `commits` into session-level ambient approval, conflicting with the principle that implementation permission does not automatically grant `git commit` permission (`INDEPENDENTLY_VERIFIED`).
- Flagged conflation of `ego-browser` discovery with activation/privileges, conflation of API SDK model IDs with harness routing, and `@rex` CLI vs. paused Rex agent naming (`INDEPENDENTLY_VERIFIED`).

### 6. Corrected Attempt (Correction-01 & Delta-02)
- Ran targeted source checks against repository files, tightened evidence distinctions (`SOURCE_DOCUMENT_VERIFIED` vs. `INFERRED` vs. `UNRESOLVED`), and scoped the minimum viable first-version implementation (`SOURCE_DOCUMENT_VERIFIED`).

### 7. Independent Verification
- Verified instruction precedence consistency across `AGENTS.md`, `GLOBAL_AGENTS.md`, and `RESOLVER.md`, checked `git diff --check`, and confirmed zero disturbance to pre-existing dirty worktree paths (`INDEPENDENTLY_VERIFIED` upon implementation).

### 8. Held-Out or Boundary-Case Evaluation
- Five everyday interaction cases defined in `docs/ai/evaluation/interaction-behaviour-cases.md`; live behavioural evaluation and Track 1/Track 2 runtime checks remain `NOT RUN` (`UNRESOLVED`).

### 9. Final Assessment
- **Succeeded**: Clear separation of authority, discovery vs. execution, API vs. harness routing, and clean commit-scope protection.
- **Unresolved**: Live model compliance on the five interaction cases, Hermes runtime deployment/verification, and external Master Profile alignment (`UNRESOLVED`).

### 10. Reusable-Learning Proposal
- Keep this cycle as a documented supervised-learning template (`Proposed` -> `Implemented` as documentation only; **not** graduated to an executable Skill).

### 11. Human Approval Decision
- First-version documentation and governance edits authorised (`HUMAN_CONFIRMED`, `Authorised` -> `Implemented`). Hermes deployment, runtime verification, and Skill graduation remain deferred (`UNRESOLVED`).

### 12. Provenance and Version References
- Review chain: `AI-LEARNING-AND-SKILL-ARCHITECTURE-AGY-LOCAL-REVIEW-01`, `AI-LEARNING-AND-SKILL-ARCHITECTURE-REVIEW-CORRECTION-01`, `AI-LEARNING-AND-SKILL-ARCHITECTURE-REVIEW-DELTA-02`.
- Implementation task: `AI-COLLABORATION-FIRST-VERSION-IMPLEMENTATION-AND-HERMES-LEARNING-01`.
