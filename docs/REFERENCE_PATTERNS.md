# External Reference Patterns (`~/Developer` Archive Notes)

Distilled architectural patterns and reusable Nix snippets extracted from local reference clones prior to cleanup.

---

## 1. `moni-dz/nix-config` & `moni-dz/nixpkgs-f2k`

- **Full Repository Layout (`moni-dz/nix-config`)**:
  - `hosts/` (per-machine configs: `hands` NixOS, `riscake` nix-darwin), `modules/` (`common`, `nixos`, `darwin`, `hjem` option definitions), `profiles/` (reusable host/user presets enabling modules), `packages/` (overlays & custom packages), `dev/` (`treefmt` partition), `secrets/` (`agenix-rekey`), `.github/` + `.tangled/workflows/`.
- **Module Style (`modules/hjem/`)**:
  - Consistently import `inherit (lib.modules) mkIf mkDefault;` and `inherit (lib.options) mkEnableOption mkPackageOption;`, separate option schema (`modules/`) from enabled presets (`profiles/` / `users/leporuid/home-configuration.nix`), and gate shell hooks via `integrations.<shell>.enable` + `lib.mkMerge`.
- **Closure Diff on Activation (`profiles/dix.nix`)**:
  - Run `dix diff --full --color=always /run/current-system "$systemConfig" >&2 || true` inside `system.activationScripts.preActivation.text` (Darwin) and `system.activationScripts.dix` with `supportsDryActivation = true` (NixOS). Already adopted in `modules/common/dix.nix`.
- **Darwin Nushell Path Mirroring (`modules/hjem/nushell-darwin.nix`)**:
  - When `XDG_CONFIG_HOME` is not inherited by GUI-launched tools on macOS, mirror `config.xdg.config.files."nushell/{config.nu,env.nu}".source` into `Library/Application Support/nushell/`.
- **Remote Builders (`profiles/remote-builders.nix`)**:
  - Use `ssh-ng://<user>@<host> <arch> <keyPath> <jobs> <speed> big-parallel,benchmark -` under `nix.settings.builders` (or `determinateNix.customSettings.builders` on macOS Determinate Nix). Already adopted in `hosts/MacBook-Pro/darwin-configuration.nix` for `nixos`.
- **Personal Package Flake (`moni-dz/nixpkgs-f2k`)**:
  - Dedicated flake for custom/git packages with scheduled GitHub Actions updates and binary cache. In `nix-dotfiles`, `red-tape` already auto-discovers `packages/*.nix`; split into a separate cached repo only if build times justify Cachix overhead.

---

## 2. `snugnug/hjem-rum` (`hjr-wrapped`)

- **Cross-Shell Integration Pattern (`modules/collection/programs/zoxide.nix`)**:
  - Expose `integrations.{fish,nushell,zsh}.enable` boolean sub-options; emit `mkAfter` init hooks for Fish/Zsh and `pkgs.runCommand` generated `.nu` files for Nushell.
  - **Collision Guard**: Never enable `integrations.<shell>.enable = true` if `my.config.source` already manages that shell's main config file (e.g., `fish/config.fish`).

---

## 3. `Malix-Labs/Nix_Schemas-Evaluator` (`Nix_Schemas-Evaluator`)

- **Pure-Nix Schema Unit Tests (`flake.nix`, `test/*.nix`)**:
  - Validate `flake-schemas` (`inventory`, `manifest`, `options`, `frameworks`) using pure Nix assertions (`assert allPassing; pkgs.runCommand "unit-tests" { } "touch $out"`). Useful if adding regression checks to `leporuid/red-tape`'s `hjemSchemas`.
- **Formatter Exit-Code Handling**:
  - When wrapping `pre-commit` as a `nix fmt` formatter, re-run once on exit code `1` (which indicates files were reformatted) to distinguish clean auto-formatting from real syntax failures.

---

## 4. `pyndys/nixugen` (`nixugen`)

- **Dynamic Matugen Theming for Hjem**:
  - Exposes `hjemModules.default` and `overlays.default` (`pkgs.matugenTemplates`). Enables runtime wallpaper-driven theme regeneration for Ghostty/Starship without Nix rebuilds if moving beyond static themes (e.g., Soft Neon Violet).

---

## 5. `jakeisnt/nixcfg`, `different-name/bundle-of-nix`, `azukit-dev`, `age-plugin-se`

- **`nixcfg`**: Confirms `determinateNix.customSettings` writes `/etc/nix/nix.custom.conf` alongside Determinate Nix daemon management.
- **`bundle-of-nix`**: Feature-grouped `flake-parts` alternative; lacks standalone `hjem` host support (our `leporuid/red-tape` + `hjemConfigurations` Manifest v3 is already further ahead).
- **`azukit-dev`**: Fast cached `sheldon` Zsh plugin initialization (already integrated into `config/zsh/.zshrc`).
- **`age-plugin-se`**: Upstream SwiftPM/Secure Enclave source; already packaged cleanly in `packages/age-plugin-se.nix`.

---

## 6. `4evy/ndw` (`ndw`)

- **Minimal `nix-darwin` Hard Fork**: Strips `nix-darwin` down to `aarch64-darwin` (macOS 27+) core modules (`determinate`, `system`, `environment`, `files`, `users`, `networking`, `bash`, `zsh`, `launchd`, `homebrew`).
- **Why Not Replace `nix-darwin` in `nix-dotfiles`**: Drops `programs.fish`, `security.pam` (`sudo_local` Touch ID), `services.openssh`, `ids.gids.nixbld`, and `nix-index-database`, and conflicts with `hjem.darwinModules.default` (`system.activationScripts`) and `modules/darwin/determinate/`.
- **Adopted Pattern (`system.settings` / `settings-current`)**: Exposes `apps.aarch64-darwin.settings-{current,capture,apply}` (ported from `nix-plist-manager`). Useful as an on-demand scanner (`nix run github:4evy/ndw#settings-current`) to audit live macOS preferences and sync missing keys into `modules/darwin/system-defaults.nix`.

---

## 7. `SushyDev/nix-plist-manager`

- **Scope**: 552 macOS 27 System Settings (506 per-user via `home-manager`, 46 system-wide via `nix-darwin`; 398 verified round-tripped against System Settings UI).
- **Hjem-First Feasibility**:
  - **Recommended (CLI Diff)**: `nix run github:sushydev/nix-plist-manager#current -- mac.nix` and `--against mac.nix` to track UI changes on demand without adding flake inputs.
  - **Full Module Integration**: Not drop-in for Hjem because the 506 user settings target `home-manager`; keeping `modules/darwin/system-defaults.nix` avoids maintaining a custom Hjem shim.

---

## 8. `sk4rd/mikos-den` & `cnsta/cnix`

- **`sk4rd/mikos-den` (Dendritic `den` + `import-tree` + `hjem`)**:
  - **Aspect-per-Feature (`modules/features/*.nix`)**: Combines NixOS system and `hjem` user configuration inside a single dendritic aspect (`den.aspects.<name>.{nixos,hjem}`).
  - **VM Testing Variant (`modules/features/nixos-testing-vm.nix`)**: Uses `virtualisation.vmVariant` to override normal user passwords to `"test"` and disable `age.secrets` for frictionless VM boot tests.
  - **Pure-Data Semantic Theme (`lib/theme/`)**: Maps raw palette hexes to semantic roles (`colors.bg`, `colors.syntax.*`, `colors.diff.*`) and keeps font packages as attribute paths (`[ "nerd-fonts" "blex-mono" ]`).
- **`cnsta/cnix` (`flake-parts` + `hjem` + `agenix`)**:
  - **Script Factory (`scripts/default.nix`)**: Wraps `pkgs.writeShellApplication` with typed `enable` + `readOnly` `package` options and `lib.pipe` filtering into `environment.systemPackages`.
  - **Host-Letter Scoping (`hosts/registry.nix`, `lib/default.nix`)**: `clib.mkWhen` / `clib.mkEn` / `clib.mkPer` with duplicate-letter and unknown-host assertions.

---

## Cross-Host `hjem` Verification & Scoped `overrideAttrs` Patterns

### 1. Read-Only Cross-Host Evaluation Checklist

Stage any new or modified `.nix` / `.patch` files (`git add <path>`) before evaluation. Judge strictly by exit code (`$status -eq 0` in Fish; `$? -eq 0` in POSIX shell) without `head` or `tail`.

#### Fish Shell

```fish
# 1. Global flake structure and cross-platform check (no build)
nix flake check --no-build
test $status -eq 0; or return $status

# 2. Evaluate hjem manifest (build.json.drv), parity check, and host system toplevel drvPaths
set -l targets \
  ".#hjemConfigurations.leporuid.build.drvPath" \
  ".#checks.aarch64-darwin.hjem-parity.drvPath" \
  ".#darwinConfigurations.MacBook-Pro.config.system.build.toplevel.drvPath" \
  ".#nixosConfigurations.nixos.config.system.build.toplevel.drvPath" \
  ".#nixosConfigurations.nixos-vm.config.system.build.toplevel.drvPath"

for attr in $targets
  set -l drv (nix eval --raw "$attr")
  set -l rc $status
  if test $rc -ne 0
    echo "FAIL [$rc]: $attr" >&2
    return $rc
  end
  echo "OK: $attr -> $drv"
end
```

#### Bash / POSIX Shell

```bash
# 1. Global flake structure and cross-platform check (no build)
nix flake check --no-build || exit $?

# 2. Evaluate hjem manifest (build.json.drv), parity check, and host system toplevel drvPaths
targets=(
  ".#hjemConfigurations.leporuid.build.drvPath"
  ".#checks.aarch64-darwin.hjem-parity.drvPath"
  ".#darwinConfigurations.MacBook-Pro.config.system.build.toplevel.drvPath"
  ".#nixosConfigurations.nixos.config.system.build.toplevel.drvPath"
  ".#nixosConfigurations.nixos-vm.config.system.build.toplevel.drvPath"
)

for attr in "${targets[@]}"; do
  drv="$(nix eval --raw "$attr")"
  rc=$?
  if [ "$rc" -ne 0 ]; then
    printf 'FAIL [%d]: %s\n' "$rc" "$attr" >&2
    exit "$rc"
  fi
  printf 'OK: %s -> %s\n' "$attr" "$drv"
done
```

#### Cross-Host `hjem` Evaluation Checkpoints

- `hjemConfigurations.leporuid.build.drvPath`: outputs `build.json.drv` (Manifest v3 / `smfh` schema); do not use `.activationPackage.drvPath`.
- `smfh` phases and attributes: verify `directory` -> `copy` -> `symlink` -> `modify` -> `delete` ordering, `follow_symlinks`, and `clobber_by_default`.
- Platform symlinks and loaders: verify `aarch64-darwin` (`useOutOfStoreSymlinks = true`) vs. `aarch64-linux` (`useOutOfStoreSymlinks = false`) semantics and `hjem-rum` `sessionVariables` shell/desktop loaders.

### 2. Scoped `overrideAttrs` for `cargo-bundle` (`tests-env.patch`)

Keep all `overrideAttrs` inside local `let ... in` scopes (never in global `overlays`).

#### Pattern A: Filter drifted `tests-env.patch` by filename and run `--release` tests

```nix
let
  cargo-bundle-fixed = pkgs.cargo-bundle.overrideAttrs (old: {
    patches = builtins.filter (
      p: baseNameOf (toString p) != "tests-env.patch"
    ) (old.patches or [ ]);

    nativeCheckInputs = (old.nativeCheckInputs or [ ]) ++ [
      pkgs.writableTmpDirAsHomeHook
    ];

    checkPhase = ''
      runHook preCheck
      cargo test --offline --frozen --release --lib --bins
      runHook postCheck
    '';
  });
in
cargo-bundle-fixed
```

#### Pattern B: Replace `tests-env.patch` in place with a local rebased patch

```nix
let
  cargo-bundle-rebased = pkgs.cargo-bundle.overrideAttrs (old: {
    patches = map (
      p: if baseNameOf (toString p) == "tests-env.patch" then ./tests-env.patch else p
    ) (old.patches or [ ]);

    checkPhase = ''
      runHook preCheck
      cargo test --offline --frozen --release --lib --bins
      runHook postCheck
    '';
  });
in
cargo-bundle-rebased
```

#### `fetchCargoVendor` & External Dependency Hash Boundaries

- Modifying only `patches` or `checkPhase` preserves existing `cargoDeps` (`fetchCargoVendor`) FOD hashes.
- Changing `pname`, `version`, `src`, or `Cargo.lock` requires updating `cargoDeps`.
- Zig toolchain and Ghostty sources live outside `cargoDeps` with independent FOD hashes.

---

## `smfh` 5-Phase Checklist & `hjem-rum` Loaders

### 1. Manifest v3 5-Phase Pipeline

`smfh` executes file operations in strict phase order:

1. `directory`: create target directories before any file placement.
2. `copy`: materialize copied files (used when `type = "copy"`).
3. `symlink`: link store paths or out-of-store paths.
4. `modify`: apply in-place file modifications/merges after placement.
5. `delete`: prune stale managed entries no longer in the manifest.

### 2. Platform & Collision Semantics

- **Symlink Mode Split**:
  - `aarch64-darwin` (`useOutOfStoreSymlinks = true`): links `config/` directly for live edits without rebuilds.
  - `aarch64-linux` (`useOutOfStoreSymlinks = false`): links immutable `/nix/store/...` paths; changes require host evaluation/rebuild.
- **Parent-Symlink / Child-Entry Collisions**: Never declare both a symlinked parent directory (e.g. `.agents/skills`) and a child entry underneath it (e.g. `.agents/skills/foo`) in the same manifest; `smfh` cannot create children inside a symlinked directory without mutating the target.
- **`follow_symlinks` & `smfh verify`**: `smfh verify` checks managed links and exits with code `3` when drift or broken/missing targets are detected.
- **`clobber_by_default`**:
  - `true` (repo invariant): overwrites pre-existing unmanaged targets cleanly.
  - `false`: preserves pre-existing files by renaming them with a `backup-` prefix (or failing if blocked).
- **`smfh diff` Blind Spot**: Because `useOutOfStoreSymlinks = true` on Darwin points to mutable `config/` paths, `smfh diff` compares manifest structure/targets rather than content edits inside live-linked files.
- **`hjem-rum` `sessionVariables` Loaders**:
  - Cross-platform shell loaders: `programs/fish`, `programs/zsh`, `programs/nushell`.
  - Linux desktop loader: `desktops/hyprland` (not applicable on Darwin).

---

## Standalone `zed-nightly` Invocation Template

Keep `packages/zed-nightly/` (`HaukurPall/zed` + `cargo-bundle` `0.6.1-zed`) decoupled from `darwin-rebuild switch` and `mkAppSyncScript` in `modules/darwin/applications.nix`.

### 1. Scoped `overrideAttrs` Reference

Keep `cargo-bundle` test/patch workarounds scoped inside a local `let ... in` block (never in global `overlays/`):

- Filter drifted `tests-env.patch` by filename: `builtins.filter (p: baseNameOf (toString p) != "tests-env.patch") (old.patches or [ ])`.
- Run `cargo test --offline --frozen --release --lib --bins` inside `checkPhase` to avoid redundant debug rebuilds.
- Respect FOD boundaries: `patches` / `checkPhase` overrides preserve `cargoDeps`; changing `pname`, `version`, `src`, or `Cargo.lock` requires updating `cargoDeps`, while Zig toolchain and Ghostty sources live outside `cargoDeps`.

### 2. Build, Launch, Prune & Rollback (No `head` / `tail`)

#### Fish Shell

```fish
# Build standalone zed-nightly package (or DMG via .#zed-nightly.dmg)
nix build .#zed-nightly -o result-zed-nightly
test $status -eq 0; or return $status

# Launch directly from build result
open ./result-zed-nightly/Applications/Zed\ Nightly.app
test $status -eq 0; or return $status

# Prune stale /Applications copy left from prior rsync-based sync
if test -d "/Applications/Zed Nightly.app"
  rm -rf "/Applications/Zed Nightly.app"
  test $status -eq 0; or return $status
end

# Rollback: remove result symlink and GC unreferenced store paths
rm -f result-zed-nightly
test $status -eq 0; or return $status
nix store gc --verbose
test $status -eq 0; or return $status
```

#### Bash / POSIX Shell

```bash
# Build standalone zed-nightly package (or DMG via .#zed-nightly.dmg)
nix build .#zed-nightly -o result-zed-nightly || exit $?

# Launch directly from build result
open "./result-zed-nightly/Applications/Zed Nightly.app" || exit $?

# Prune stale /Applications copy left from prior rsync-based sync
if [ -d "/Applications/Zed Nightly.app" ]; then
  rm -rf "/Applications/Zed Nightly.app" || exit $?
fi

# Rollback: remove result symlink and GC unreferenced store paths
rm -f result-zed-nightly || exit $?
nix store gc --verbose || exit $?
```
