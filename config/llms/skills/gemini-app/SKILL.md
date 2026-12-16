---
name: gemini-app
description: Delegate standalone coding, refactoring, research, or debugging tasks to the local Gemini desktop app (Task mode) in the background, retrieve results, or follow up in the same conversation.
---

# Using the Local Gemini App as a Subagent

When you need to delegate a standalone task (such as implementing features, writing tests, code review, or repo research) to the local `/Applications/Gemini.app` in Task mode, use `gemini-app-run` (or the configured `gemini-app` MCP tool).

## Applicability & Limitations
- **Applicable**: The target directory is already linked to the Gemini App (or its parent directory is pre-linked, e.g., `~/work`), and the task can independently read/write files and run local commands within the project directory.
- **Not applicable**:
  - The target directory is not inside any connected parent directory (run `gemini-app-run resolve-mount --dir <dir>` to verify, or ask the user to add the parent directory in Gemini App under "Settings → Connected Folders").
  - The task requires network access (`curl`, package installation, `git push`) or local keychain/authenticated commands (`gh`, `ssh`, etc.) and `desktop-commander` MCP has not been configured per `MAIN-USE.md`.

## Writing a Task Brief (`brief.md`)
Write the full requirements into a temporary `.md` file (e.g., `/tmp/gemini-brief.md`) strictly in clean English (or `zh-Hant-TW` if Chinese is required—never Simplified Chinese `zh-CN`), including:
1. **Goal & Context**: What to change and what problem to solve.
2. **Explicit Scope & Constraints**: Which files/directories may be modified and what is forbidden.
3. **Acceptance Criteria**: Which tests or checks to run, requiring actual test results in the deliverable.
4. **Handoff Convention** (`gemini-app-run` prepends this automatically, though you can reiterate it in the brief): Write results to `result.md` in the task directory, and write `DONE` on the final line when completely finished.

## Dispatching, Reading Results, and Following Up
1. **Dispatch a new task and wait for results** (default timeout: 15 minutes; on exit code 0, the last line of stdout is the absolute path to `result.md`; use `--model` to specify a model):
   ```bash
   gemini-app-run --dir /path/to/project --brief /tmp/gemini-brief.md --timeout 20 [--model Neon]
   ```
   Read the `result.md` path from the output to verify. If using `gemini-app` MCP, call `dispatch(dir, brief_text, timeout_min, model, background, wait_seconds)` directly; if a long task returns `status: "running"` with a `task_id`, **do not re-dispatch**—call `status(task_id=...)` later to collect the result.

2. **Follow up in the same conversation** (additional edits, fixing tests, or requesting clarification):
   Retrieve the task's `conv_id` from `gemini-app-run status --all` or the state file, write the follow-up into a new file, and run:
   ```bash
   gemini-app-run --dir /path/to/project --conv-id <conv_id> --brief /tmp/followup.md
   ```
   Or call the MCP tool `followup(conv_id, dir, text, model, background, wait_seconds)` directly.

3. **Check running status and collect results by ID**:
   ```bash
   gemini-app-run status --all
   ```
   With MCP, call `status(task_id="<task_id>")` to get structured status and the latest `result.md`.

## Common Exit Codes
- `0`: Completed successfully; read the `result.md` path returned on stdout.
- `10`: Missing macOS Accessibility permissions; prompt the user to enable the terminal and `gemini-ax-helper` under "System Settings → Privacy & Security → Accessibility".
- `13`: Directory is not linked to the Gemini App or no session slots are available; run `gemini-app-run prepare-pool --dir <connected-parent-dir> --count 2` first, or guide the user to link the parent directory in the App.
- `16` / `17` / `124`: Conversation did not finish writing `DONE` / timed out waiting for manual confirmation / overall timeout; read the generated `result.md` to check progress, then resume with `--conv-id`.
