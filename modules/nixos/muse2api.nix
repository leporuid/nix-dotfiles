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
      after = [
        "network-online.target"
      ]
      ++ lib.optional config.services.tailscale.enable "tailscaled.service";
      wants = [ "network-online.target" ];
      wantedBy = [ "multi-user.target" ];

      path = [ pkgs.chromium ];

      environment = {
        MUSE2API_HOST = cfg.host;
        MUSE2API_PORT = toString cfg.port;
        MUSE2API_CONCURRENCY = toString cfg.concurrency;
        MUSE2API_CHROMIUM = lib.getExe pkgs.chromium;
        MUSE2API_HOME_DIR = "/var/lib/muse2api";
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
        exec ${lib.getExe muse2apiPkg} --app-dir /var/lib/muse2api --host "$MUSE2API_HOST" --port "$MUSE2API_PORT"
      '';

      postStart = ''
        ${pkgs.python3}/bin/python3 - << 'PY'
        import json, os, time, urllib.request

        cred_dir = os.environ["CREDENTIALS_DIRECTORY"]
        api_key = open(os.path.join(cred_dir, "api-key")).read().strip()
        raw_cookies = open(os.path.join(cred_dir, "cookies")).read().strip()
        base = f"http://{os.environ['MUSE2API_HOST']}:{os.environ['MUSE2API_PORT']}"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

        for _ in range(30):
            try:
                req = urllib.request.Request(f"{base}/v1/models", headers=headers)
                with urllib.request.urlopen(req, timeout=2):
                    break
            except Exception:
                time.sleep(0.5)

        if raw_cookies:
            lines = [l.strip() for l in raw_cookies.splitlines() if l.strip()]
            payload = {"batch": raw_cookies} if len(lines) > 1 else {"label": "default", "cookie_header": lines[0]}
            req = urllib.request.Request(
                f"{base}/admin/accounts",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                print("Imported muse2api accounts:", resp.read().decode("utf-8"))
        PY
      '';

      serviceConfig = {
        DynamicUser = true;
        StateDirectory = "muse2api";
        LoadCredential = [
          "api-key:${config.age.secrets.muse2api-key.path}"
          "cookies:${config.age.secrets.muse-cookies.path}"
        ];
        OOMScoreAdjust = 600;
        Restart = "on-failure";
        RestartSec = "5s";
        NoNewPrivileges = false;
        ProtectSystem = "strict";
        ProtectHome = true;
      };
    };
  };
}
