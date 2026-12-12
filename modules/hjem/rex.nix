{
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption;

  cfg = config.my.programs.rex;
in
{
  options.my.programs.rex = {
    enable = mkEnableOption "Rex terminal multiplexer configuration via Hjem";
  };

  config = mkIf (cfg.enable && pkgs.stdenv.hostPlatform.isDarwin) {
    my.config.source = {
      ".config/rex" = "rex";
    };
  };
}
