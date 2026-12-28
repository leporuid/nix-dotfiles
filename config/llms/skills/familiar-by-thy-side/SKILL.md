---
name: familiar-by-thy-side
description: Headless Muse VM research handoff via muse-cli (control plane) and Tailscale muse-readonly-wrapper (data plane).
---

# Familiar by Thy Side (Muse Headless Handoff)

Use `muse-cli` as the headless control plane for delegating long-context research and cross-repo tracing to the Muse VM, while keeping large files on the Tailscale data plane (`muse-readonly-wrapper`).

## Authority & Execution Boundaries

- **Coordinator-Only Dispatch**: Only the main-session coordinator (`agy` or `hermes-agent`) may invoke mutating/dispatch commands (`session-start`, `send`, `session-archive`). Do not delegate `muse-cli` writes to `/swarm` workers.
- **Credential Isolation**: Never read, print, or modify `~/.config/muse-cli/cookies.txt` or `tokens.json`. Never commit credentials.
- **Fail-Fast (`TOOL LIMITED`)**: If `muse-cli` fails due to expired cookies, auth errors, or VM unavailability, stop immediately and report `TOOL LIMITED` to the user so they can run `muse-cli auth export`. Do not retry blindly or switch models to compensate.

## Standard Handoff Workflow

1. **Verify Health**: Run `muse-cli status` and confirm exit code `0` with a valid VM ID.
2. **Isolate Context**: Create a dedicated side chat per task:
   ```bash
   muse-cli session-start --title "<task-id>"
   ```
3. **Dispatch Brief (Control Plane Only)**: Send a concise task brief referencing Tailscale paths accessible via `muse-readonly-wrapper` and the expected output structure. Never paste massive files into the prompt.
   ```bash
   muse-cli send "<brief>" --thread <session-id> --wait 300 --download ./out
   ```
4. **Verify Artifacts**: Parse the JSON response (e.g., via `jq`) and inspect downloaded or written artifacts before accepting the result.

## Useful Read-Only Commands

- `muse-cli threads` — list main chat and side chats.
- `muse-cli history --thread <session-id> --limit 10` — inspect recent messages in a side chat.
- `muse-cli watch --thread <session-id> --timeout 60` — tail live events for a long-running task.
