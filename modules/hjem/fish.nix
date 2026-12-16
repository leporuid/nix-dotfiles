# Fish module in moni-dz style: declarative shell settings, integrations, and packages
{
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib.asserts) assertMsg;
  inherit (lib.attrsets) filterAttrs mapAttrs' nameValuePair;
  inherit (lib.lists) all;
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption;
  inherit (lib.strings) hasSuffix;
  inherit (lib.trivial) pipe;

  cfg = config.my.programs.fish;
  confDDir = ../../config/fish/conf.d;

  # Link individual conf.d files so rum-environment-variables.fish is not clobbered
  rawConfDFiles =
    assert assertMsg (builtins.pathExists confDDir)
      "modules/hjem/fish: config/fish/conf.d directory must exist";
    pipe (builtins.readDir confDDir) [
      (filterAttrs (name: type: type == "regular" && hasSuffix ".fish" name))
      (mapAttrs' (name: _: nameValuePair ".config/fish/conf.d/${name}" "fish/conf.d/${name}"))
    ];

  confDFiles =
    assert
      !(builtins.hasAttr ".config/fish/conf.d/rum-environment-variables.fish" rawConfDFiles)
      || throw "modules/hjem/fish: config/fish/conf.d cannot contain 'rum-environment-variables.fish' (reserved for hjem-rum)";
    assert assertMsg (all (relPath: builtins.pathExists (../../config + "/${relPath}")) (
      builtins.attrValues rawConfDFiles
    )) "modules/hjem/fish: auto-discovered conf.d/*.fish source missing under config/";
    rawConfDFiles;
in
{
  options.my.programs.fish = {
    enable = mkEnableOption "Fish shell configuration" // {
      default = true;
    };
  };

  config = mkIf cfg.enable {
    rum.programs.fish.enable = true;

    my.config.source = {
      ".config/fish/completions" = "fish/completions";
      ".config/fish/config.fish" = "fish/config.fish";
      ".config/fish/functions" = "fish/functions";
    }
    // confDFiles;

    packages = [
      pkgs.fish-lsp
      pkgs.eza
      pkgs.fzf
      pkgs.ripgrep
    ];
  };
}
