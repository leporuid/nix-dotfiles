{
  inputs,
  config,
  lib,
  pkgs,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/nixos/muse.nix requires inputs.nix-secrets";
let
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption;

  cfg = config.my.nixos.muse;
in
{
  options.my.nixos.muse = {
    enable = mkEnableOption "Isolated Muse VM compute workspace on NixOS";
  };

  config = mkIf cfg.enable {
    # Ensure muse-cli config dir is owned by the primary user so tokens.json remains writable
    systemd.tmpfiles.rules = [
      "d ${vars.homeDirectory}/.config/muse-cli 0700 ${vars.username} users -"
    ];

    system.activationScripts.museCliCookies = lib.stringAfter [ "agenix" "users" ] ''
      if [ -r "/run/agenix/muse-cookies" ]; then
        mkdir -p "${vars.homeDirectory}/.config/muse-cli"
        ${pkgs.writers.writePython3 "sync-muse-cli-cookies-nixos" { } ''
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
        chown -R ${vars.username}:users "${vars.homeDirectory}/.config/muse-cli"
      fi
    '';

    users.users.muse = {
      isNormalUser = true;
      description = "Isolated workspace user for Muse VM offload";
      home = "/srv/muse-workspace";
      createHome = true;
      shell = pkgs.bashInteractive;
      hashedPassword = "!";
      openssh.authorizedKeys.keyFiles = [
        "${inputs.nix-secrets}/keys/muse-vm.pub"
      ];
      packages = [
        pkgs.git
        pkgs.jq
        pkgs.python3
        pkgs.ripgrep
        pkgs.uv
      ];
    };

    services.openssh.extraConfig = ''
      Match User muse
        AllowAgentForwarding no
        X11Forwarding no
        PermitTTY yes
    '';
  };
}
