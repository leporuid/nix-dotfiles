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
  options.my.darwin.muse-ssh.enable = lib.mkEnableOption "Muse sandboxed SSH wrapper";

  config = lib.mkIf cfg.enable {
    environment = {
      systemPackages = [ museSandboxWrapper ];
      etc."ssh/sshd_config.d/100-muse-readonly.conf".text = ''
        # Sandboxed ForceCommand configuration for the cloud Meta Muse VM.
        # Enforce per-key in ~/.ssh/authorized_keys using:
        # command="${museSandboxWrapper}/bin/muse-readonly-wrapper",no-port-forwarding,no-X11-forwarding,no-agent-forwarding <pubkey>
      '';
    };
  };
}
