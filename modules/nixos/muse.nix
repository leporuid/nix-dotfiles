{
  config,
  lib,
  pkgs,
  vars,
  ...
}:
let
  inherit (lib.modules) mkIf;

  cfg = config.my.muse;
in
{
  config = mkIf cfg.enable {
    # Ensure muse-cli config dir is owned by the primary user so tokens.json remains writable
    systemd.tmpfiles.rules = [
      "d ${vars.homeDirectory}/.config/muse-cli 0700 ${vars.username} users -"
    ];

    system.activationScripts.museCliCookies = lib.stringAfter [ "agenix" "users" ] ''
      if [ -r "/run/agenix/muse-cookies" ]; then
        mkdir -p "${vars.homeDirectory}/.config/muse-cli"
        ${cfg.cookieSyncScript}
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
      openssh.authorizedKeys.keys = vars.restrictedSshKeys;
      packages = [
        pkgs.bun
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
