{
  inputs,
  config,
  lib,
  pkgs,
  vars,
  ...
}:
let
  cfg = config.my.darwin.muse-bridge;
  museBridge = inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.muse-bridge;
  pythonEnv = pkgs.python3.withPackages (ps: [ ps.pydantic ]);
in
{
  options.my.darwin.muse-bridge.enable = lib.mkEnableOption "Muse bridge launchd agent";

  config = lib.mkIf cfg.enable {
    launchd.user.agents.muse-bridge = {
      serviceConfig = {
        ProgramArguments = [
          "${pythonEnv}/bin/python3"
          "-c"
          "from muse_bridge.daemon import serve; serve()"
        ];
        EnvironmentVariables = {
          PYTHONPATH = "${museBridge}/${pkgs.python3.sitePackages}";
        };
        KeepAlive = true;
        ThrottleInterval = 5;
        StandardOutPath = "${vars.homeDirectory}/Library/Logs/muse-bridge.log";
        StandardErrorPath = "${vars.homeDirectory}/Library/Logs/muse-bridge.err.log";
      };
    };

    # Re-sign macos-tcc-helper.app after application sync with an identifier-based
    # designated requirement so TCC permissions persist across rebuilds instead of binding to cdhash.
    system.activationScripts.postActivation.text = lib.mkAfter ''
      if [ -d "/Applications/macos-tcc-helper.app" ]; then
        /usr/bin/codesign -s - -r='designated => identifier "org.leporuid.macos-tcc-helper"' --force "/Applications/macos-tcc-helper.app"
      fi
      if [ -r "/run/agenix/muse-cookies" ]; then
        mkdir -p "${vars.homeDirectory}/.config/muse-cli"
        ${pkgs.writers.writePython3 "sync-muse-cli-cookies-darwin" { } ''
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
        chown -R ${vars.username}:staff "${vars.homeDirectory}/.config/muse-cli"
      fi
    '';
  };
}
