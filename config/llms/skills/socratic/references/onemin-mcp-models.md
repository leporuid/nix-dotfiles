# `onemin-mcp` Model Routing & Cost Tiers

Reference for `onemin_chat` (`UNIFY_CHAT_WITH_AI`), `onemin_compare`, and `onemin_batch`.

- **Execution Boundary**: Always invoke `onemin-mcp` from the main session; `/swarm` workers do not inherit main-session MCP servers. Never silently fall back to an unagreed model (e.g., `gpt-4o-mini`) on quota/credit limits—ask the user first.
- **Verified Models**:
  - `us.anthropic.claude-fable-5-2`: Claude 5.2 Fable (AWS Bedrock US, 1M ctx, 128k max output, adaptive thinking, high-reasoning / long-horizon).
  - `qwen3.7-flash`: Qwen 3.7 Flash (1M ctx, low-cost vision/UI/agent workloads).
  - `claude-haiku-5-5` (default), `claude-sonnet-5-5`, `claude-opus-5-5`: Standard Claude tier routing via `onemin_chat`.
- **Benchmarks**: `onemin_chat` (~66 credits), `onemin_compare` (~213+218 credits), `onemin_batch` (2 items: 126 actual vs 4,953 estimated).
- **Cost Tiers (Input / Output per 500 words)**:
  - **Ultra-light**: `qwen3.7-flash` (60/260), `Hy4 Flash` (140/562), `GPT-6 Luna` (200/1,001), `claude-haiku-5-5` (220/1,101).
  - **Balanced / Mid**: `claude-sonnet-5-5` (4,402/22,011), `Gemini 4 Neon` (6,003/30,015), `Gemini 4 Carbon` (8,004/40,020), `claude-opus-5-5` (8,804/44,022).
  - **Flagship / Long-reasoning**: `Claude 5.2 Fable` (17,609/88,044), `GPT-6.2/6.3 Astra` (16,008/80,040), `GPT-6 Astra` (20,010/100,050), `Claude 5.1 / 5 Fable` (22,011/110,055), `GPT-5.5 Pro` (60,030/360,180).
