{
  inputs,
  config,
  lib,
  pkgs,
  ...
}:
assert lib.assertMsg (
  inputs ? nix-secrets
) "modules/nixos/muse2api.nix requires inputs.nix-secrets";
let
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption mkOption;
  inherit (lib.types) int port str;

  cfg = config.my.nixos.muse2api;
  muse2apiPkg = inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.muse2api;
in
{
  options.my.nixos.muse2api = {
    enable = mkEnableOption "OpenAI-compatible muse2api gateway service";

    host = mkOption {
      type = str;
      default = "127.0.0.1";
      description = "Bind IP address for muse2api (keep loopback or Tailscale IP only).";
    };

    port = mkOption {
      type = port;
      default = 18610;
      description = "Listening port for muse2api.";
    };

    concurrency = mkOption {
      type = int;
      default = 1;
      description = "Max concurrent browser contexts (1 recommended on 2GB VPS).";
    };
  };

  config = mkIf cfg.enable {
    age.secrets.muse2api-key = {
      file = "${inputs.nix-secrets}/secrets/muse2api-key.age";
      mode = "0400";
    };

    systemd.services.muse2api = {
      description = "muse2api OpenAI-compatible Gateway";
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      wantedBy = [ "multi-user.target" ];

      environment = {
        MUSE2API_HOST = cfg.host;
        MUSE2API_PORT = toString cfg.port;
        MUSE2API_CONCURRENCY = toString cfg.concurrency;
        MUSE2API_PROFILE_ROOT = "/var/lib/muse2api/profiles";
      };

      script = ''
        export MUSE2API_KEY="$(tr -d '\r\n' < "$CREDENTIALS_DIRECTORY/api-key")"
        mkdir -p /var/lib/muse2api/data /var/lib/muse2api/profiles
        cd /var/lib/muse2api
        for item in ${muse2apiPkg}/share/muse2api/*; do
          name="$(basename "$item")"
          if [ "$name" != "data" ]; then
            rm -rf "/var/lib/muse2api/$name"
            cp -r "$item" "/var/lib/muse2api/$name"
            chmod -R u+w "/var/lib/muse2api/$name"
          fi
        done
        export PYTHONPATH="/var/lib/muse2api''${PYTHONPATH:+:$PYTHONPATH}"
        exec ${muse2apiPkg}/bin/uvicorn app:app --app-dir /var/lib/muse2api --host "$MUSE2API_HOST" --port "$MUSE2API_PORT"
      '';

      serviceConfig = {
        DynamicUser = true;
        StateDirectory = "muse2api";
        LoadCredential = [
          "api-key:${config.age.secrets.muse2api-key.path}"
        ];
        OOMScoreAdjust = 600;
        Restart = "on-failure";
        RestartSec = "5s";
        NoNewPrivileges = true;
        ProtectSystem = "strict";
        ProtectHome = true;
      };
    };
  };
}
