{
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib.attrsets) optionalAttrs;
  inherit (lib.modules) mkIf mkMerge;
  inherit (lib.options) mkEnableOption mkPackageOption;
  inherit (pkgs.stdenv.hostPlatform) isDarwin;

  cfg = config.my.programs.nushell;
  atuinPackage = config.my.programs.atuin.package or pkgs.atuin;

  # Generate Nushell vendor autoload scripts at build time to avoid runtime startup writes.
  atuinAutoload =
    pkgs.runCommand "nushell-atuin-autoload.nu"
      {
        nativeBuildInputs = [ atuinPackage ];
      }
      ''
        HOME="$TMPDIR" atuin init nu --disable-up-arrow > "$out"
      '';

  zoxideAutoload =
    pkgs.runCommand "nushell-zoxide-autoload.nu"
      {
        nativeBuildInputs = [ pkgs.zoxide ];
      }
      ''
        zoxide init nushell > "$out"
      '';

  mkAutoloadFiles =
    baseDir:
    optionalAttrs config.my.programs.atuin.enable {
      "${baseDir}/vendor/autoload/atuin.nu" = {
        clobber = true;
        source = atuinAutoload;
      };
    }
    // {
      "${baseDir}/vendor/autoload/.zoxide.nu" = {
        clobber = true;
        source = zoxideAutoload;
      };
    };
in
{
  options.my.programs.nushell = {
    enable = mkEnableOption "Nushell configuration via Hjem";

    package = mkPackageOption pkgs "nushell" { };
  };

  config = mkIf cfg.enable (mkMerge [
    {
      rum.programs.nushell = {
        enable = true;
        inherit (cfg) package;
        extraConfig = "source ($nu.default-config-dir | path join 'local.nu')";
      };

      packages = [
        pkgs.carapace
      ];

      my.config.source = {
        ".config/nushell/env.nu" = "nushell/env.nu";
        ".config/nushell/local.nu" = "nushell/config.nu";
      };

      files = mkAutoloadFiles ".local/share/nushell";
    }
    # Mirror Nushell files into Application Support on macOS so GUI-launched
    # sessions without XDG_CONFIG_HOME inherit the exact same configuration.
    (mkIf isDarwin {
      my.config.source = {
        "Library/Application Support/nushell/env.nu" = "nushell/env.nu";
        "Library/Application Support/nushell/local.nu" = "nushell/config.nu";
      };

      files = mkAutoloadFiles "Library/Application Support/nushell" // {
        "Library/Application Support/nushell/config.nu" =
          let
            target = config.xdg.config.files."nushell/config.nu";
          in
          if target ? source && target.source != null then
            { inherit (target) source; }
          else if target ? text && target.text != null then
            { inherit (target) text; }
          else
            throw "modules/hjem/nushell: xdg.config.files.\"nushell/config.nu\" lacks both 'source' and 'text'";
      };
    })
  ]);
}
