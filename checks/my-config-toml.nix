# Regression check: `my.config.source` TOML attrset targets must render via `pkgs.formats.toml`.
{
  lib,
  pkgs,
  ...
}:
let
  evaluated = lib.evalModules {
    modules = [
      ../modules/hjem/my-config.nix
      {
        options = {
          directory = lib.mkOption {
            type = lib.types.str;
            default = "/home/check";
          };
          clobberFiles = lib.mkOption {
            type = lib.types.bool;
            default = true;
          };
          files = lib.mkOption {
            type = lib.types.attrsOf lib.types.anything;
            default = { };
          };
          assertions = lib.mkOption {
            type = lib.types.listOf lib.types.anything;
            default = [ ];
          };
        };
        config = {
          _module.args = { inherit pkgs; };
          my.config.source.".config/f1-regression/sample.toml" = {
            title = "f1-regression";
            section = {
              enabled = true;
              count = 3;
            };
          };
        };
      }
    ];
  };
  sample = evaluated.config.files.".config/f1-regression/sample.toml";

  evalMyConfig =
    extraConfig:
    lib.evalModules {
      modules = [
        ../modules/hjem/my-config.nix
        {
          options = {
            directory = lib.mkOption {
              type = lib.types.str;
              default = "/home/check";
            };
            clobberFiles = lib.mkOption {
              type = lib.types.bool;
              default = true;
            };
            files = lib.mkOption {
              type = lib.types.attrsOf lib.types.anything;
              default = { };
            };
            assertions = lib.mkOption {
              type = lib.types.listOf lib.types.anything;
              default = [ ];
            };
          };
          config = {
            _module.args = { inherit pkgs; };
          }
          // extraConfig;
        }
      ];
    };

  emptyAttrsetEval =
    builtins.tryEval
      (evalMyConfig {
        my.config.source.".config/f1-regression/empty.toml" = { };
      }).config.files.".config/f1-regression/empty.toml";
  whitespaceSourceEval =
    builtins.tryEval
      (evalMyConfig {
        my.config.source.".config/f1-regression/ws" = "   ";
      }).config.files.".config/f1-regression/ws";
  duplicateTargetAssertions =
    (evalMyConfig {
      my.config.source.".config/f1-regression/dup" = "foo/bar";
      files.".config/f1-regression/dup".text = "raw";
    }).config.assertions;
in
assert lib.assertMsg (
  sample ? source
) "checks.my-config-toml: TOML targets must be emitted as a generated source";
assert lib.assertMsg (
  !emptyAttrsetEval.success
) "checks.my-config-toml: empty attrset must fail fast at eval time";
assert lib.assertMsg (
  !whitespaceSourceEval.success
) "checks.my-config-toml: whitespace-only source string must fail fast at eval time";
assert lib.assertMsg (builtins.any (a: !a.assertion && lib.hasInfix "duplicate target(s)" a.message)
  duplicateTargetAssertions
) "checks.my-config-toml: cross-funnel duplicate target must trigger assertion";
pkgs.runCommand "check-my-config-toml" { nativeBuildInputs = [ pkgs.python3 ]; } ''
  python3 - ${sample.source} <<'PY'
  import sys, tomllib
  with open(sys.argv[1], "rb") as handle:
      data = tomllib.load(handle)
  assert data["title"] == "f1-regression", data
  assert data["section"] == {"enabled": True, "count": 3}, data
  PY
  touch "$out"
''
