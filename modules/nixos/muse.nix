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
