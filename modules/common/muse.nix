{
  inputs,
  lib,
  pkgs,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/common/muse.nix requires inputs.nix-secrets";
let
  inherit (lib.options) mkEnableOption mkOption;
  inherit (lib.types) package;

  cookieSync = pkgs.writers.writePython3 "sync-muse-cli-cookies" { } ''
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
  '';
in
{
  options.my.muse = {
    enable = mkEnableOption "System-level Muse sandbox/workspace isolation and agenix cookie sync";
    cookieSyncScript = mkOption {
      type = package;
      internal = true;
      readOnly = true;
      default = cookieSync;
      description = "Internal helper script syncing /run/agenix/muse-cookies into muse-cli cookies.txt.";
    };
  };
}
