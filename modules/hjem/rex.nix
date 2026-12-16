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

  rexTypes = pkgs.fetchFromGitHub {
    owner = "jocades";
    repo = "rex-types";
    rev = "876e9d3531aa5a245c9eaa9b1c34ae0d818c13b9";
    hash = "sha256-iEq4YTMfyYAmlNBVgmu6vBp6xVTZ7vytPwOb7YbRRFM=";
  };

  rexShellProgress = pkgs.fetchFromGitHub {
    owner = "bayoudhi";
    repo = "rex-shell-progress";
    rev = "c13fc96489dece9171fa81f42b4f463acd87de54";
    hash = "sha256-NB88sa0WRNE2Sa9a9sYvuVTuv2kIweOLc5uGxfQJCYM=";
  };

  rexNavigatorNvim = pkgs.fetchFromGitHub {
    owner = "baggiponte";
    repo = "rex-navigator.nvim";
    rev = "6dc3f2fd3e3abe4738b3f7ba4185d3a5fb1c247f";
    hash = "sha256-y9nz9j3GEHuoMqAvxpiAbAW69jErhZOfdJcLnpgVMjA=";
  };

  agyscopeSrc = pkgs.fetchFromGitHub {
    owner = "daehyeok";
    repo = "agyscope";
    rev = "927fbda4f6d331ba21a6c13c99e1bb0d56f9ebe7";
    hash = "sha256-/a7EVEKwZfboPM3CEwfqMpEEnrGf7WtIB+WVY5kciF0=";
  };

  agyscope = pkgs.python3Packages.buildPythonApplication {
    pname = "agyscope";
    version = "0.3.0";
    pyproject = true;
    src = agyscopeSrc;
    build-system = [ pkgs.python3Packages.hatchling ];
    dependencies = [
      pkgs.python3Packages.textual
      pkgs.python3Packages.anyio
    ];
    doCheck = false;
  };
in
{
  options.my.programs.rex = {
    enable = mkEnableOption "Rex terminal multiplexer configuration via Hjem";
  };

  config = mkIf (cfg.enable && pkgs.stdenv.hostPlatform.isDarwin) {
    packages = [ agyscope ];
    my = {
      config.source = {
        ".config/rex" = "rex";
      };
      programs.neovim.packages.rex = [
        {
          name = "rex-navigator.nvim";
          src = rexNavigatorNvim;
          start = true;
        }
      ];
    };
    xdg.config.files = {
      "rex/types".source = "${rexTypes}/types";
      "rex/plugins/agyscope".source = agyscopeSrc;
      "fish/conf.d/rex-shell-progress.fish".text = ''
        status is-interactive; or return
        test -n "$REX_BLOCK"; or return
        source ${rexShellProgress}/shell/rex-shell-progress.fish
      '';
    };
  };
}
