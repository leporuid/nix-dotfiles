{
  inputs,
  config,
  lib,
  pkgs,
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
        StandardOutPath = "/tmp/muse-bridge.log";
        StandardErrorPath = "/tmp/muse-bridge.err.log";
      };
    };

    # Re-sign macos-tcc-helper.app after application sync with an identifier-based
    # designated requirement so TCC permissions persist across rebuilds instead of binding to cdhash.
    system.activationScripts.postActivation.text = lib.mkAfter ''
      for app in "/Applications/Nix Apps/macos-tcc-helper.app" "/Applications/macos-tcc-helper.app"; do
        if [ -d "$app" ]; then
          /usr/bin/codesign -s - -r='designated => identifier "org.leporuid.macos-tcc-helper"' --force "$app"
        fi
      done
    '';
  };
}
