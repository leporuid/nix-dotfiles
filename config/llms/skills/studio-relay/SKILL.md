---
name: studio-relay
description: Drive Google AI Studio Web UI via the studio-relay MCP worker (discuss with system_instructions, draw, tts, lyria) over Helium CDP on port 9223 to offload long-form generation and deep spec drafting, saving agy and dapp (Gemini.app) quota.
---

# Studio Relay (`studio-relay-mcp`)

Use `studio-relay` as an MCP worker for `agy` (and `Muse`) to drive the Google AI Studio Web UI (`discuss` with `system_instructions`, plus media tools `draw`, `tts`, `lyria`) over Chrome DevTools Protocol (CDP). Offload long-form text generation, prompt crafting, and deep specification drafting here to conserve `agy` and `dapp` (`Gemini.app`) quota.

## Helium CDP Startup Sequence

`Google AI Studio.app` (`app_mode_loader`) does not forward `--remote-debugging-port=9223`, so Helium must be started with the debugging flag first:

```bash
killall Helium
/Applications/Helium.app/Contents/MacOS/Helium \
  --remote-debugging-port=9223 \
  --user-data-dir="/Users/leporuid/Library/Application Support/net.imput.helium" &
```

## Configuration (`studio.json`)

In `/Users/leporuid/Developer/studio-relay-mcp/studio.json`:
- `"chromeEndpoint": "http://127.0.0.1:9223"`
- `"discuss.calibrated": true`

## Usage Notes

- **Long-form & Spec Drafting**: Use `discuss` with `session` (reuses the same AI Studio session) and optional `options.system_instructions` (e.g. for preset personas) and `thinking_level`.
- **Async Job Pattern**: `discuss` returns a `request_id`; poll `job_status(request_id=...)` to retrieve the completed output.

## Troubleshooting

- Verify CDP is listening before dispatching:
  ```bash
  lsof -i :9223
  curl -s http://127.0.0.1:9223/json/version
  ```
- If `lsof -i :9223` returns nothing, restart Helium using the startup sequence above.
- If `discuss` returns `"Local job operation failed; check configuration and storage."`, check that `studio.json` is readable (fallback to package root is in `src/config.mjs`) and local `.studio` storage is accessible.
