{
  config,
  lib,
  pkgs,
  perSystem,
  ...
}:
let
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption mkPackageOption;

  cfg = config.my.programs.git;
in
{
  options.my.programs.git = {
    enable = mkEnableOption "Git and companion CLI tools configuration via Hjem";

    package = mkPackageOption pkgs "git" { };

    signing = {
      enable = mkEnableOption "Git SSH commit signing via agenix-managed key";

      keyPath = lib.mkOption {
        type = lib.types.str;
        default = "/run/agenix/git-signing-key";
        description = "Path to the agenix-managed SSH signing private key.";
      };

      allowedSignersFile = lib.mkOption {
        type = lib.types.str;
        default = "${config.xdg.config.directory}/git/allowedSignersFile";
        description = "Path to the allowedSignersFile containing public keys only.";
      };
    };
  };

  config = mkIf cfg.enable {
    packages = [
      cfg.package
      pkgs.lazygit
      pkgs.delta
      pkgs.gh
      pkgs.git-open
      perSystem.self.comview
    ];

    my.config = {
      source =
        if cfg.signing.enable then
          { ".config/git/allowedSignersFile" = "git/allowedSignersFile"; }
        else
          { ".config/git/config" = "git/config"; };

      text = mkIf cfg.signing.enable {
        ".config/git/config" = ''
          ${builtins.readFile ../../config/git/config}

          [user]
          	signingkey = ${cfg.signing.keyPath}

          [gpg]
          	format = ssh

          [gpg "ssh"]
          	allowedSignersFile = ${cfg.signing.allowedSignersFile}

          [commit]
          	gpgsign = true
        '';
      };
    };
  };
}
