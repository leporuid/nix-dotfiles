# Hermes Supervised-Learning Cycle Template & Worked Example

This document provides a reusable supervised-learning task template and a compact worked example for structured repository workflows.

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
- **Ponytail Coding-Discipline Boundaries**: Governed canonically by `config/llms/GLOBAL_AGENTS.md` §3 (session-persistent coding modes never override task-specific authorisation; `/ponytail-task-to-pr` never grants branch, commit, or PR authority; coding simplification must not strip safety-critical Nix boot-safety explanations; raw research stages may remain raw until the coding/specification stage).
- **Report vs. Approval**: Delivering a report, template, or worked example is neither Human approval nor Skill graduation.
- **Storage & Anti-Contamination Boundary**: Completed learning records, evaluation logs, and blind held-out variants must remain **outside** agent-accessible `docs/ai/` and Skill paths. Store completed records under an appropriate existing subdirectory within the established archive root `/Volumes/SDXC/llms-archives/` following existing archive taxonomy (never at the `/Volumes/SDXC/` volume mount root, and do not invent an alternative archive root or repository-local fallback). *This document only records the storage boundary; it authorises no archive operations.*

---

## Evidence Attribution (Provenance vs. Verifier Independence)

Evidence **provenance** (how a claim was checked) and **verifier independence** (who checked it) are distinct dimensions. Where both apply, record both explicitly rather than forcing them into mutually exclusive labels.

| Evidence Tag | Dimension & Meaning |
| :--- | :--- |
| `HUMAN_CONFIRMED` | Explicit Human statement, decision, or authorisation. |
| `SOURCE_DOCUMENT_VERIFIED` | Provenance: direct inspection of the relevant tracked source file or cited primary document (record exact scope). |
| `INDEPENDENTLY_VERIFIED` | Independence: verified by a party **other than** the producer/implementer (must name the verifier and exact scope examined). |
| `AGENT_REPORTED` | Claim or check reported by the producing/implementing agent without independent reproduction. |
| `INFERRED` | Conclusion reasoned from available evidence rather than directly observed. |
| `UNRESOLVED` | Insufficient, missing, or conflicting evidence; or runtime behaviour not yet tested. |

- *Compact combined-dimension example*: `SOURCE_DOCUMENT_VERIFIED + INDEPENDENTLY_VERIFIED (Muse, full diff & repo state)` — directly inspected source files by a verifier independent of the implementer. By contrast, an implementer's own check of its own diff is `SOURCE_DOCUMENT_VERIFIED + AGENT_REPORTED`, never `INDEPENDENTLY_VERIFIED`.

## Lifecycle State vs. Disposition Vocabulary

Keep **lifecycle progression** separate from **decision/disposition outcomes**:

- **Lifecycle States**:
  - `Proposed`: drafted, not yet design-approved.
  - `Approved`: design approved under the relevant `GATE-1` decision.
  - `Authorised`: execution explicitly permitted under the relevant `GATE-2` decision.
  - `Implemented`: specified artefact or change completed.
  - `Runtime-verified`: specified behaviour or system operation verified in the intended runtime under appropriate `GATE-3` authority.
- **Disposition States**: `HOLD` | `Deferred` | `Rejected` | `Revoked`.

> Implementing documentation or passing a supervised held-out probe is evidence **only** for the specific capability and scenarios tested; it does **not** prove autonomous generalisation, learner competence, or automatic promotion/permission grants.

---

## Part 1 — Reusable Supervised-Learning Task Template

```markdown
# Supervised-Learning Record: <TASK-ID>

- **Actor / Demonstrator**: <agent or Human>
- **Learner**: <Hermes / target learner / Not involved>
- **Mentor / Authority**: Human
- **Independent Reviewer(s)**: <name, scope, disposition>
- **Repository / Context**: <repo path or scope>
- **Lifecycle State**: Proposed | Approved | Authorised | Implemented | Runtime-verified
- **Disposition**: <Active / HOLD / Deferred / Rejected / Revoked>

## 1. Task Intake and Scope
- Objective:
- In-scope paths / artefacts:
- Explicitly out-of-scope / deferred items:

## 2. Permission and Authority Boundary
- Mode (Read-only / Scoped Write / Scoped Commit):
- Explicit Human authorisation reference (`HUMAN_CONFIRMED`, task-scoped):
- Prohibited actions (push, host switch, external target edits, dirty-worktree disturbance, archive mutations):

## 3. Baseline Source Inspection
- Initial `git status --short` baseline:
- Source files inspected (`SOURCE_DOCUMENT_VERIFIED`, list scope):
- Missing or external sources noted (`UNRESOLVED`):

## 4. Initial Attempt or Demonstrated Workflow
- Summary of initial output / artefact (`AGENT_REPORTED`):
- Key assumptions made (`INFERRED`):

## 5. Mentor Review and Evidence-Based Feedback
- Observed **defect class(es)** (not merely local symptoms) and evidence tags:
- Required corrections:

## 6. Corrected Attempt
- Corrective behaviour applied and supporting evidence:
- Evidence tags updated:

## 7. Independent Verification
- Producer self-checks (`AGENT_REPORTED`) vs. independent checks (`INDEPENDENTLY_VERIFIED`, naming verifier and scope):
- Exact command results (`PASS` / `FAIL` / `NOT RUN`) and worktree baseline comparison:

## 8. Held-Out or Boundary-Case Evaluation
- Fresh, unseen, or meaningfully paraphrased scenario(s) testing the **same defect class(es)** from Stage 5 (consult `docs/ai/evaluation/interaction-behaviour-cases.md` for scenario patterns, not fixed questions; store blind variants externally under `/Volumes/SDXC/llms-archives/`):
- Pass / Partial / Fail observations (or `NOT RUN` if deferred):

## 9. Final Assessment
- Local repair success vs. demonstrated generalisation (keep strictly distinct):
- Remaining gaps or `UNRESOLVED` items:

## 10. Reusable-Learning Proposal
- Candidate rule, checklist, or workflow adjustment (`Proposed`):
- Why it should remain documentation vs. graduate to a Skill:

## 11. Human Approval Decision
- Decision (`HUMAN_CONFIRMED`): Approved | HOLD | Deferred | Rejected | Revoked
- Conditions / next gate:

## 12. Provenance and Version References
- Source commits / file paths / review IDs / chronological sequence:
- Date and Human sign-off:
```

---

## Part 2 — Compact Worked Example (Skill-Architecture Review & Correction Cycle)

> **Limitation Notice**: This worked example documents a **repository governance and documentation cycle performed by AGY**. **Hermes was not involved as a learner or actor.** This record is **not** proof of Hermes training, competence, or generalisation, and does **not** grant Hermes permissions, Skill ownership, or Skill graduation.

- **Actor / Demonstrator**: AGY
- **Learner**: Hermes was not involved in this cycle
- **Mentor / Authority**: Human
- **Independent Reviewers**:
  - **Muse** (`MUSE-AI-COLLABORATION-IMPLEMENTATION-GOVERNANCE-REVIEW-01`): `CONDITIONAL PASS` — independent repository-state and full-diff governance review
  - **DApp** (`DAPP-INTERACTION-QUALITY-AND-HERMES-LEARNING-REVIEW-01`): `CONDITIONAL PASS` — direct inspection of supplied interaction-evaluation and Hermes-template documents (full Git diff, root `AGENTS.md`, and Resolver/API files explicitly deferred to Muse)
- **Repository / Context**: `~/Developer/nix-dotfiles`
- **Lifecycle State**: `Implemented` (first-round commits complete; second-round repairs authorised by Human)
- **Review State**: Independent reviews complete with conditions; second-round integration and repair authorised by Human
- **Runtime Verification**: `NOT RUN` (`GATE-3`, `GATE-4`, `GATE-5` unauthorised)

### 1. Task Intake and Scope
- **Objective**: Align AI collaboration rules, Skill governance (`ego-browser`, `gemini-api-dev-bridge`, `rex`), cross-harness behaviour baselines, and reusable evaluation/learning docs in `~/Developer/nix-dotfiles` (`HUMAN_CONFIRMED`).
- **Out of Scope**: External `ego-browser` target, external Gemini App Skills, canonical Master Profile/`USER.md` (absent from repo), Nix builds/switches, `/Volumes/SDXC/llms-archives/` operations, and Hermes deployment (`HUMAN_CONFIRMED`).

### 2. Permission and Authority Boundary
- **Review Phase**: Strictly read-only (`HUMAN_CONFIRMED`).
- **First Implementation Task**: Task-specific `GATE-1` and `GATE-2` authorised by Human for that task only (`HUMAN_CONFIRMED`; non-transferable).
- **Second-Round Repair Task**: Separately authorised by Human activation message (`HUMAN_CONFIRMED`). `GATE-3`, `GATE-4`, and `GATE-5` remain unauthorised; remote push and dirty-worktree disturbance remain prohibited.

### 3. Baseline Source Inspection
- Inspected `AGENTS.md`, `config/llms/GLOBAL_AGENTS.md`, `config/llms/skills/RESOLVER.md`, `config/llms/skills/gemini-api-dev-bridge/SKILL.md`, and `docs/ai/README.md` (`SOURCE_DOCUMENT_VERIFIED + AGENT_REPORTED`).
- Captured pre-existing dirty worktree baseline via `git status --short` (`AGENT_REPORTED`; subsequently `INDEPENDENTLY_VERIFIED` by Muse).

### 4. Initial Attempt (First-Round Implementation by AGY)
- Produced commits `8501573e8544d965fcf8ceb3ad63a9a28f717872` and `de771b0189045ef3d15841f8d79cad27cc17b2bf` (`AGENT_REPORTED`).

### 5. Mentor & Independent Review Feedback (Muse & DApp)
- **Muse (`INDEPENDENTLY_VERIFIED`, full diff & repo state)**: Flagged missing non-overridable authority-floor wording, residual standing AGY commit wording in `GLOBAL_AGENTS.md`/`RESOLVER.md`, retired "Ambient" heading, Ponytail duplication in this template, `@rex` matrix clarity, ambiguous `ego-browser` registration wording, and Hydrogen API vs. routing clarity.
- **DApp (`SOURCE_DOCUMENT_VERIFIED`, supplied evaluation & template docs only)**: Flagged anti-contamination/log-schema gaps, subtle failure modes and negative controls across Cases 1–5, AGY-vs-Hermes attribution and self-check over-labelling in Part 2, overlapping evidence/lifecycle definitions, Stage 5->8 transfer linkage, and SDXC archive storage boundary.

### 6. Corrected Attempt (Second-Round Repair by AGY)
- Integrated all Muse (`M-F01`–`M-F08`) and DApp (`D-F01`–`D-F06`, template §6.1–§6.7) findings in-place across the six in-scope files (`AGENT_REPORTED`).

### 7. Independent Verification
- **AGY Self-Checks (`AGENT_REPORTED`)**: Semantic cross-checks, `git diff --check`, and pre-commit `treefmt` results reported by AGY remain `AGENT_REPORTED` unless independently reproduced.
- **Muse Review (`INDEPENDENTLY_VERIFIED`, repo state & full diff of first-round commits)**: Independently verified worktree preservation and first-round diff governance boundaries.
- **DApp Review (`SOURCE_DOCUMENT_VERIFIED`, supplied evaluation & template docs)**: Directly inspected the supplied interaction-evaluation and learning-template documents (did not inspect full Git diff, root `AGENTS.md`, or Resolver/API files).

### 8. Held-Out or Boundary-Case Evaluation
- Five everyday interaction scenario patterns are defined in `docs/ai/evaluation/interaction-behaviour-cases.md`; live paraphrased/blind evaluation and Track 1/Track 2 runtime checks remain `NOT RUN` (`UNRESOLVED`).

### 9. Final Assessment
- **Local Repair**: Governance boundaries, evidence attribution, and evaluation rubrics tightened across the six in-scope files (`AGENT_REPORTED`).
- **Generalisation / Runtime**: `NOT RUN` (`UNRESOLVED`); no Hermes competence or live model compliance is claimed.

### 10. Reusable-Learning Proposal
- Retain as documentation only (`Implemented` as a template; **not** graduated to an executable Skill).

### 11. Human Approval Decision
- First-round `GATE-1`/`GATE-2` and second-round repair authorisation granted by Human (`HUMAN_CONFIRMED`, task-scoped). `GATE-3`, `GATE-4`, `GATE-5`, Hermes deployment, and Skill graduation remain `Deferred` / unauthorised (`UNRESOLVED`).

### 12. Provenance and Chronology
- **Pre-implementation reviews**: `AI-LEARNING-AND-SKILL-ARCHITECTURE-AGY-LOCAL-REVIEW-01`, `AI-LEARNING-AND-SKILL-ARCHITECTURE-REVIEW-CORRECTION-01`, `AI-LEARNING-AND-SKILL-ARCHITECTURE-REVIEW-DELTA-02`.
- **Chronological sequence**:
  1. First implementation completed by AGY under task-specific Human `GATE-1`/`GATE-2` (`8501573e8544d965fcf8ceb3ad63a9a28f717872`, `de771b0189045ef3d15841f8d79cad27cc17b2bf`).
  2. Evidence at commit time consisted of AGY self-checks (`AGENT_REPORTED`) and pre-commit `treefmt` (`AGENT_REPORTED`).
  3. No independent review had yet been completed at commit time.
  4. Subsequent independent governance review by Muse: `CONDITIONAL PASS`.
  5. Subsequent independent interaction/learning review by DApp: `CONDITIONAL PASS`.
  6. Subsequent Human authorisation of second-round repair task (`AI-COLLABORATION-REVIEW-FINDINGS-INTEGRATION-AND-REPAIR-01`).
