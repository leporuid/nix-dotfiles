# Agent Guide (`nix-dotfiles`)

This repository collects project-specific expectations, tool contracts, and architectural guardrails for automated coding agents working across macOS (`nix-darwin`) and Linux (`NixOS`) powered by **`red-tape`**, **`adios-flake`**, **`hjem`**, and **`hjem-rum`**.

---

## 1. Repository Layout

| Directory / File | Description & Purpose |
| :--- | :--- |
| `flake.nix` | Root `red-tape.mkFlake` entrypoint; tracks inputs, system matrix, `flake-schemas` (plus `red-tape.hjemSchemas`), and `overlays.default`. |
| `devshell.nix` | Developer shell toolchain (`mkShellNoCC`: `llm-agents`, `agenix` with `age`, `nixos-rebuild`, `nixos-anywhere`, linters) sourcing `git-hooks.nix`. |
| `formatter.nix` | Root `treefmt-nix` formatter entrypoint delegating to `treefmt.nix`. |
| `treefmt.nix` | Unified formatter and linter rules (`deadnix`, `statix`, `nixfmt`, `fish_indent`, `shfmt`, `taplo`, `yamlfmt`). |
| `pedantix.toml` | Nix code style and argument sorting rules enforced across the repository. |
| `lib/` | Shared Nix helpers (`caches.nix`, `credential-guard.nix`, `darwin.nix`, `nix-settings.nix`). |
| `overlays/` | Nixpkgs overlays (`default.nix`) applied to hosts and exposed via `flake.overlays.default`. |
| `hosts/MacBook-Pro/` | Darwin host configuration (`darwin-configuration.nix`) and user profile bridge. |
| `hosts/nixos/` | Self-contained native NixOS configuration for Oracle Cloud / server (`configuration.nix`). |
| `hosts/nixos-vm/` | Lightweight NixOS VM configuration (imports `modules/nixos` and shared Hjem profile). |
| `modules/darwin/` | Darwin system modules (`aggregate.nix`, `agenix.nix`, `applications.nix`, `system-defaults.nix`, `hjem.nix`, `determinate/`). |
| `modules/nixos/` | NixOS system modules (`aggregate.nix`, `hjem.nix`). |
| `modules/hjem/` | User-level Hjem modules (`aggregate.nix`, `agents.nix`, `my-config.nix`, `themes.nix`, `fish.nix`, `git.nix`, `zsh.nix`, `neovim.nix`, `helix.nix`, `ghostty.nix`, `starship.nix`, `nushell.nix`, `tmux.nix`, `zellij.nix`, `atuin.nix`, `direnv.nix`, `direnv-instant.nix`, `jujutsu.nix`). |
| `modules/common/` | Shared platform configurations (`vars.nix`, `hjem.nix`, `dix.nix`). |
| `packages/*.nix` | Custom derivations and package wrappers consumed via `inputs.self.packages.<system>.<name>`; prefer `lib.fileset.toSource` for clean local source whitelisting. |
| `users/leporuid/` | Shared user profile (`home-configuration.nix`) managing packages and files. |
| `config/` | Raw upstream configurations (`fish/`, `ghostty/`, `nushell/`, `starship.toml`, `git/`, `nvim/`, `llms/`, etc.). |
| `docs/` | Distilled architectural references (`REFERENCE_PATTERNS.md`, `REFER_DEEP_ANALYSIS.md`, `ai/` progressive-disclosure guides). |

---

## 2. Environment & Tooling Contracts

- **Nix Toolchain**: Built with Determinate Nix (`determinateNix` on macOS, `determinate` on NixOS) aligning with the Determinate Nix Reference Manual.
  - **Modern CLI Invariant**: Exclusively use modern Nix 3 CLI commands (`nix profile`, `nix store`, `nix flake`) instead of legacy tools (`nix-env`, `nix-collect-garbage`).
  - **Profile Lifecycle**: Manage profile generations via `nix profile wipe-history [--profile <path>] [--older-than <duration>]`.
  - **Store Management**: Run store garbage collection via `nix store gc --verbose` and hard-link deduplication via `nix store optimise --verbose`.
  - **Build Diagnostics**: Use `nix top` and `nix ps` for active build process inspection and memory monitoring.
  - **Hash & Upgrade Hygiene**: Use `determinate-nixd fix hashes` for fixing mismatched SRI/FOD hashes in Nix expressions. On both macOS (`determinateNix.enable = true`) and NixOS (`determinate.enable = true`), upgrade `determinate-nixd` and Nix declaratively via `nix flake update determinate` and host rebuilds rather than running `sudo determinate-nixd upgrade`.
- **Home Management via Hjem**:
  - Replaces heavy Home Manager with ultra-lightweight `hjem`.
  - **Clobber Invariant**: Always ensure `hjem.clobberByDefault = true;` to avoid collisions with existing files. File overrides use the `clobber` attribute (never deprecated `force`).
  - **No Empty Files**: Hjem modules must never generate empty or placeholder files.
  - **Out-of-Store Symlinks (macOS)**: `my.config.useOutOfStoreSymlinks = isDarwin;` links `config/` directly on macOS for live edits without rebuilds, while keeping Linux hosts on pure Nix store paths.
  - **Base Template Merging**: Modifying a `base = "rel/path"` template in `my.config.source` requires a host rebuild / evaluation to re-serialize the output, whereas direct symlinks reflect live edits immediately.
- **Formatting & Style**:
  - Code formatting is managed via `treefmt` (`nix fmt`).
  - Function argument ordering is strictly enforced by `pedantix.toml`:
    `first = ["self", "inputs", "config", "lib", "pkgs"]`, followed by alphabetical domain args, and `<defaulted>`, `...` last.
- **Verification Matrix & Exit Status Invariant**:
  | Changed Paths | Required Verification Before Commit / Push |
  | :--- | :--- |
  | `*.nix`, `flake.lock`, `hosts/`, `users/`, `modules/`, `packages/` | `nix fmt`, `nix flake check`, and host evaluation check (`darwinConfigurations.MacBook-Pro` & `nixosConfigurations.nixos`) |
  | Only `config/**` (raw dotfiles) | Takes effect immediately on macOS via `useOutOfStoreSymlinks` (no rebuild required) |
  | Newly added / deleted files referenced by Nix expressions | Must run `git add` before evaluating (`nix flake check` requires tracked files) |
  - **Never Mask Exit Codes**: Never pipe verification commands directly into `tail` or `head` without preserving pipeline status. Evaluate success strictly by exit code (`$? == 0`).

## Error Handling (Fail-Fast)
- **No Silent Fallbacks**: Never mask Nix or shell failures with `|| true`, `builtins.tryEval`, or silent defaults (`or {}`). Always propagate explicit errors or non-zero exit codes.

---

## 3. Core Architecture Guardrails

- **red-tape Convention**:
  - `red-tape.mkFlake` automatically discovers `hosts/`, `packages/`, `modules/`, `devshell.nix`, and `formatter.nix`.
  - Pass `inherit self inputs;` to `red-tape.mkFlake`.
  - Enable platform modules explicitly:
    ```nix
    modules = [
      inputs.red-tape.modules.redTape.darwin
      inputs.red-tape.modules.redTape.hjem
    ];
    ```
  - Custom nixpkgs overlays live in `overlays/default.nix` and are exposed via `flake.overlays.default`.
  - Module headers must strictly follow `pedantix.toml` argument order.
- **Top-Level Imports**:
  - Never place `imports = [ ... ];` inside a `config = lib.mkIf ... { ... }` block; module imports must always remain at the top level of the module file.
- **Hjem Configuration & Arguments**:
  - Pass flake inputs to Hjem modules via `hjem.specialArgs = { inherit inputs; };`.
  - Custom Hjem program options are located under `my.programs.<program>` (e.g., `my.programs.fish`, `my.programs.ghostty`, `my.programs.starship`, `my.programs.neovim`), while Hjem-Rum modules are under `rum.programs.<program>` (e.g., `rum.programs.git`, `rum.programs.nushell`).
  - **Shell Integration Collision Guard**: Never enable `rum.programs.<tool>.integrations.<shell>.enable = true` if `my.config.source` already manages that shell's main config file (e.g., `fish/config.fish`).
- **Flake Input Hygiene**: Zero out unused transitive inputs (`follows = "";`) to keep `flake.lock` minimal and evaluation fast.
- **Raw Application Configurations (`config/`)**:
  - Keep application configurations directly under root `config/`.
  - Linked via Hjem `files` (`my.config.source`) and managed live on macOS via `my.config.useOutOfStoreSymlinks = isDarwin;`.
  - `config/zsh/.zshrc` handles interactive handoff (`exec fish -l`) and places `unsetopt nomatch` after handoff so flake refs like `.#MacBook-Pro` pass literally in Zsh.
  - Nushell configuration must remain native Nushell syntax in `config/nushell/config.nu` and `config/nushell/env.nu`; do not translate Termius Bash/POSIX injection scripts into compatibility layers.
  - Termius shell integration is client-side input and cannot be disabled or corrected by NixOS or Hjem. Configure Termius separately when it injects Bash/POSIX snippets into Nushell.

---

## 4. Platform Split & Security Model

### macOS (`hosts/MacBook-Pro`)
- Managed by `nix-darwin` + `hjem`.
- **Login Shell & Interactive Shell**: `zsh` (`users.users.${config.system.primaryUser}.shell = pkgs.zsh;`, `UserShell: /run/current-system/sw/bin/zsh`) bootstrapping interactive **Fish** via `config/zsh/.zshrc` (`programs.fish.enable = true;` in `modules/darwin/system-defaults.nix`).
- **Remote Builder**: Builds `aarch64-linux` derivations via `hosts/nixos` (`determinateNix.customSettings.builders = "ssh-ng://leporuid@nixos ..."` with `/etc/ssh/ssh_host_ed25519_key` and `programs.ssh.knownHosts.nixos`).
- **Home Directory**: Derived from `users.users.<name>.home` (mapped to `/Users/leporuid` for `hjem.users.leporuid`).
- **Determinate Daemon**: `nix.enable = false;` with `modules/darwin/determinate/` (`determinateNix.enable = true;`) declaratively managing `determinate-nixd` (copied to `/usr/local/libexec/darwin/` for boot-safe APFS mount), `nix.custom.conf`, `/etc/determinate/config.json`, and `systems.determinate.*` launchd services from `inputs.determinate`.
- **License**: Unfree packages permitted via `nixpkgs.config.allowUnfree = true;`.

### Linux / Server (`hosts/nixos`)
- Managed by `nixos` + `hjem`.
- **Interactive Shell**: `bashInteractive` login shell chaining to `nushell`, with system `programs.fish.enable = true`.
- **Home Directory**: Standard `/home/leporuid`.
- **User Hardening**: `mutableUsers = false`, root password locked, OpenSSH key authentication only.

---

## 5. Agent Workflow & Execution Rules

1. **Mandatory Skills Loading (`agy` & Automated Agents)**:
   - Automated agents (`agy`, Claude, Gemini, Copilot, Cursor) operating in this repository **must** proactively load and strictly adhere to all skills located in `.agents/skills/` (and `config/llms/skills/`).
   - **Before reading, editing, or evaluating any `*.nix`, `flake.lock`, `hosts/`, `modules/`, `packages/`, `users/`, or `config/` path, load `@nix-dotfiles-workflow` first.** Load `@socratic` at the start of every task, and `@get-more-perspectives` as architectural or viability review requires.
   - When a skill and this file disagree, this file wins; update the skill afterwards.
2. **Token Efficiency & Search-First**:
   - Locate targets using `grep_search` or `find_by_name` first.
   - Read only the specific target range (±20 lines) required; never dump whole directories or entire multi-hundred line files into context.
   - **Absolute Ban on Reading `flake.lock`**: Never read or display `flake.lock`. Use `nix flake metadata` for input revisions.
3. **In-Place Patching & Diffs**:
   - Apply edits directly using file edit tools.
   - Explain changes using concise targeted diffs. Never reprint full files in chat responses.
4. **Strict English Code Comments**:
   - All code comments (`#`, `//`, `/* */`) across all Nix expressions, shell scripts, and configuration files must strictly be written in English.
   - Conversation responses to the user should be in concise Traditional Chinese (Taiwan usage).
5. **Task-Scoped Authorization & Prompt Suppression**:
   - **Authority & Safety Floor**: Precedence governs routing, domain specificity, and ordinary instruction conflicts (`(1) explicit current-turn Human authorization > (2) repository-local AGENTS.md > (3) skill mode > (4) GLOBAL_AGENTS.md baseline`). Authority and safety boundaries are a non-overridable floor: no Skill, task mode, repository-local instruction, or lower-level document may relax a higher-level Human or project-wide authority boundary. (`config/llms/GLOBAL_AGENTS.md` §3 is the canonical cross-harness authority and coding-discipline baseline; reconcile any updates there with this section and `RESOLVER.md` in the same maintenance task.)
   - Once the Human authorises a scoped implementation/fix task, routine in-repo operations within that task's scope (reading files, in-place patches, task-required file additions/deletions, required local checks, targeted staging of task-owned changes only, reviewing `git diff --cached` and `git status`, and creating a routine local `git commit` after required checks pass) proceed without repeated confirmation prompts. Never stage unrelated pre-existing changes (the working tree need not be globally clean if unrelated changes remain safely unstaged); if task-owned changes cannot be safely distinguished from unrelated changes, stop and report the ambiguity.
   - A scoped task authorisation never authorises future or unrelated tasks, and skills or automation cannot independently grant or expand permissions. Read-only review/audit/diagnose turns remain strictly read-only; `git push`, force actions and history rewriting (including `git commit --amend`), hard resets, branch deletion, public releases, host activation (`switch`), and deletions outside the repo always require explicit confirmation.
   - Prefer specialized filesystem tools and git MCP tools over raw shell commands to prevent unnecessary permission prompts.
6. **Git Hygiene**:
   - Stage only modified target files (`git add <files>`), review `git status --short`, and write concise Conventional Commits.
7. **Context & Quota Handoff Guard (93% Threshold)**:
   - When session context or model quota usage reaches **93%**, immediately stop starting new stages, verify and checkpoint current edits, and record completed state, exact file paths, acceptance criteria, and remaining actionable tasks into `/Volumes/SDXC/llms-archives` (with zero `TODO`/`TBD` placeholders, keeping the dotfiles repo clean) for seamless handoff.
8. **Socratic Inquiry & Proactive Model Recommendations**:
   - **Socratic Thinking Mode**: When addressing architectural choices, complex debugging, system refactoring, trade-offs, or open-ended requirements, act as a Socratic sparring partner (grounded in Fei-Fei Li's principles): challenge implicit assumptions, clarify first principles, and guide through probing questions and trade-offs before locking in implementations. Keep routine bug fixes, verified builds, and surgical edits direct, concise, and prompt.
   - **Proactive Model Recommendation**: Default to **Helium-First** (`Gemini 4 Helium (Low)`) across Phase 0, Phase 1, and Phase 2 (`Gemini 4 Hydrogen (Low)` retained as transitional fallback only); escalate to Tier 1 (`Gemini 4 Neon (Low)` / `Claude Sonnet 5.5 (Medium)`) or Tier 2 (`Gemini 4 Carbon` / `Claude Opus 5.5`) only when risk, coupling, or a 2nd consecutive failure triggers escalation per `config/llms/skills/RESOLVER.md`, recommending `/model <model-name>` proactively.
   - **Multi-Claude Swarm Tier Rule**: When spawning multiple Claude `/swarm` workers (or subagents) in parallel, always pin them to the `low` tier (e.g., `claude-opus-5-5-low` or `claude-sonnet-5-5-low`) rather than `high` to conserve quota.

---

## 6. Skills & Progressive-Disclosure Docs

Modular skills live under `config/llms/skills/` (reachable via the `.agents` -> `config/llms` symlink as `.agents/skills/`, and via `~/.agents/skills/`), with domain precedence and the **Unified Graph Workflow** governed by `config/llms/skills/RESOLVER.md`. Reference guides (`nix-architecture.md`, `credential-guard.md`) live in `docs/ai/`. Load the matching `SKILL.md` before cross-repo analyses or structural edits rather than duplicating domain rules here.

## 7. Architecture Invariants & Hard Guardrails

- **Framework & Platform Isolation**: Built on `leporuid/red-tape` + `Hjem` + `Hjem-Rum` (Manifest v3) without `hjem-impure` (`my.config.useOutOfStoreSymlinks = isDarwin`). Guard Darwin-only packages/configs with `pkgs.stdenv.hostPlatform.isDarwin` (never deprecated `stdenv.isDarwin`). Pass `flake` instead of `inputs.self` in `hosts/nixos/configuration.nix`, and let `hjem.users` resolve home directories via `users.users.<name>.home` on NixOS.
- **Determinate Nix & Caches**: Let Determinate manage the daemon and GC (avoid duplicate `nix.gc`); share caches via `lib/caches.nix` and merge `flake-schemas.schemas // red-tape.hjemSchemas`. Keep Homebrew `autoUpdate = false`, `upgrade = false`, and `cleanup = "none"`.
- **Shell & Hjem Boundaries**: Never set `fish_features no-mark-prompt` under Ghostty (breaks OSC 133). Keep Fish completions opt-in, `atuin` coexisting with Fish `history-pager`, `inherit (...).source` in `modules/hjem/nushell.nix`, and `direnv-instant` in `vendor_conf.d`.
- **Oracle Cloud NixOS (`aarch64-linux`) Network & Secrets**: Keep `services.tailscale.enable = true` in `hosts/nixos/configuration.nix` (with `authKeyFile = config.age.secrets.tailscale-oracle.path`), never advertise `169.254.169.254/32`, open UDP `41641`, ignore `100.0.0.0/8` in Fail2ban, retain SSH `ClientAliveInterval = 60`, and store secrets exclusively in `leporuid/nix-secrets` via `agenix`.
- **Custom Packages & Git Staging**: Keep `packages/m3u8dl-protocol/` in native Objective-C (never rewrite in Python), ban hashless `curl` in `.nix`, and always `git add <file>` before `nix eval` or `nix flake check`.

## 8. Decoupled Nightly & Cross-Host Hjem Verification

- Keep `packages/zed-nightly/` standalone; keep `zed-nightly` decoupled from `darwin-rebuild switch` (`modules/darwin/applications.nix` at `d8f93c4`) and manually verify/prune stale `/Applications/Zed Nightly.app` bundles after `rsync`-based decoupling.
- Query `hjemConfigurations.leporuid` derivation via `.#hjemConfigurations.leporuid.build.drvPath` (matches `.#checks.aarch64-darwin.hjem-leporuid.drvPath`), not `.activationPackage.drvPath`.
- Before switching after `hjem`/`hjem-rum` or `red-tape` (`14e3696`) updates, run pure `nix eval --raw` and `nix flake check --no-build` across Darwin (`useOutOfStoreSymlinks = true`) and Linux (`useOutOfStoreSymlinks = false`) targets; judge commands by `$status -eq 0` without `tail` or `head`.
- When adjusting `tests-env.patch` (`tests/common.rs`) via `overrideAttrs`, match by patch path/name rather than list index, pass `--release` in any scoped `cargo test` `checkPhase` to avoid debug rebuilds, keep `Cargo.lock`/`pname`/`version`/`cargoDeps` hash boundaries in mind (and note Zig/Ghostty sources sit outside `cargoDeps`), and document any `checkPhase` / `doCheck` guard.
