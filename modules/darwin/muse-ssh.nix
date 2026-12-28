{
  config,
  lib,
  pkgs,
  vars,
  ...
}:
let
  cfg = config.my.darwin.muse-ssh;

  seatbeltProfile = pkgs.writeText "muse-ssh.sb" ''
    (version 1)
    (allow default)

    ;; 1. Deny all writes across the user's home directory and external volumes by default
    (deny file-write*
      (subpath "${vars.homeDirectory}")
      (subpath "/Volumes")
    )

    ;; 2. Explicitly allow writes to nix-dotfiles, llms-archives, tool caches, and temp dirs
    (allow file-write*
      (subpath "${vars.homeDirectory}/Developer/nix-dotfiles")
      (subpath "${vars.homeDirectory}/Developer/llms-archives")
      (subpath "/Volumes/SDXC/llms-archives")
      (subpath "${vars.homeDirectory}/.cache")
      (subpath "/tmp")
      (subpath "/private/tmp")
      (subpath "/private/var/folders")
    )

    ;; 3. Prevent the sandboxed session from altering its own sandbox definition
    (deny file-write*
      (literal "${vars.homeDirectory}/Developer/nix-dotfiles/modules/darwin/muse-ssh.nix")
    )

    ;; 4. Protect sensitive credentials and secrets from both reads and writes
    (deny file-read* file-write*
      (subpath "${vars.homeDirectory}/.ssh")
      (subpath "${vars.homeDirectory}/.config/muse-cli")
      (subpath "${vars.homeDirectory}/Developer/nix-secrets")
      (regex #"^${vars.homeDirectory}/.*\.age$")
      (regex #"^${vars.homeDirectory}/.*\.key$")
      (regex #"^${vars.homeDirectory}/.*\.pem$")
      (regex #"^${vars.homeDirectory}/.*\.env(\..*)?$")
    )
  '';

  museSandboxWrapper = pkgs.writeShellApplication {
    name = "muse-readonly-wrapper";
    runtimeInputs = with pkgs; [
      coreutils
      git
      python3
      ripgrep
      uv
    ];
    text = ''
      export PATH="/run/current-system/sw/bin:${vars.homeDirectory}/.local/bin:$PATH"
      cmd="''${SSH_ORIGINAL_COMMAND:-}"

      if [[ -z "$cmd" ]]; then
        exec /usr/bin/sandbox-exec -f "${seatbeltProfile}" /run/current-system/sw/bin/bash -l
      fi

      exec /usr/bin/sandbox-exec -f "${seatbeltProfile}" /run/current-system/sw/bin/bash -lc "$cmd"
    '';
  };
in
{
  options.my.darwin.muse-ssh.enable =
    lib.mkEnableOption "Muse sandboxed SSH wrapper and local cookie sync";

  config = lib.mkIf cfg.enable {
    environment.systemPackages = [ museSandboxWrapper ];

    users.users.${vars.username}.openssh.authorizedKeys.keys = map (
      key:
      ''command="${museSandboxWrapper}/bin/muse-readonly-wrapper",no-port-forwarding,no-X11-forwarding,no-agent-forwarding ${key}''
    ) (vars.restrictedSshKeys or [ ]);

    # Re-sign macos-tcc-helper.app (if present) and sync agenix muse-cookies for local muse-cli.
    system.activationScripts.postActivation.text = lib.mkAfter ''
      if [ -d "/Applications/macos-tcc-helper.app" ]; then
        /usr/bin/codesign -s - -r='designated => identifier "org.leporuid.macos-tcc-helper"' --force "/Applications/macos-tcc-helper.app"
      fi
      if [ -r "/run/agenix/muse-cookies" ]; then
        mkdir -p "${vars.homeDirectory}/.config/muse-cli"
        ${pkgs.writers.writePython3 "sync-muse-cli-cookies-darwin" { } ''
          import pathlib

          src = pathlib.Path("/run/agenix/muse-cookies")
          lines = [
              line.strip()
              for line in src.read_text(encoding="utf-8").splitlines()
              if line.strip() and not line.strip().startswith("#")
          ]
          if lines:
              first = lines[0]
              if "|" in first and "=" not in first.split("|", 1)[0]:
                  first = first.split("|", 1)[1].strip()
              out = pathlib.Path("${vars.homeDirectory}/.config/muse-cli/cookies.txt")
              out.write_text(first + "\n", encoding="utf-8")
              out.chmod(0o600)
        ''}
        chown -R ${vars.username}:staff "${vars.homeDirectory}/.config/muse-cli"
      fi
    '';
  };
}
