# Declarative systemd units, defaults, and nginx config for UniFi vpn-pack.
# Evaluated on the Nix controller and rendered into static files for /persistent/vpn-pack.
{
  lib,
  pkgs,
  ...
}:
let
  persistentDir = "/persistent/vpn-pack";
  socketPath = "/run/vpn-pack/manager.sock";
  tailscaleSocket = "/run/tailscale/tailscaled.sock";
  nginxConfigDir = "/data/unifi-core/config/http";

  unifiIncludes = [
    "/usr/share/unifi-core/http/cors.conf"
    "/usr/share/unifi-core/http/security.conf"
    "/usr/share/unifi-core/http/auth.conf"
    "/usr/share/unifi-core/http/proxy.conf"
  ];

  renderLocation =
    {
      path,
      upstream,
      extraLines ? [ ],
    }:
    let
      includeLines = map (inc: "    include ${inc};") unifiIncludes;
      body =
        includeLines
        ++ [
          ""
          "    proxy_set_header X-VpnPack-Token __VPNPACK_NGINX_TOKEN__;"
          ""
        ]
        ++ extraLines
        ++ [
          "    proxy_pass http://unix:${socketPath}:${upstream};"
        ];
    in
    ''
      location ${path} {
      ${lib.concatStringsSep "\n" body}
      }'';

  tailscaledServiceText = ''
    [Unit]
    Description=Tailscale node agent (UniFi)
    Documentation=https://tailscale.com/kb/
    Wants=network-pre.target
    After=network-pre.target ubios-udapi-server.service ubnt-dpkg-restore.service
    RequiresMountsFor=${persistentDir}
    # Disable systemd start rate limiting so boot retries survive slow mount/network init
    StartLimitIntervalSec=0

    [Service]
    EnvironmentFile=${persistentDir}/tailscaled.defaults
    ExecStart=${persistentDir}/bin/tailscaled \
      --state=${persistentDir}/state/tailscaled.state \
      --statedir=${persistentDir}/state \
      --socket=${tailscaleSocket} \
      --port=''${PORT} $FLAGS
    ExecStopPost=${persistentDir}/bin/tailscaled --cleanup

    Restart=on-failure
    RestartSec=5

    RuntimeDirectory=tailscale
    RuntimeDirectoryMode=0755
    Type=notify

    [Install]
    WantedBy=multi-user.target
  '';

  tailscaledDefaultsText = ''
    # Tailscale daemon configuration for UniFi devices
    PORT="41641"
    FLAGS=""
    # Work around UniFi Cloud Gateway LAN TSO stalls on forwarded Tailscale TCP traffic.
    # Set to "0" or remove if your gateway model is unaffected.
    TS_TUN_DISABLE_TCP_GRO="1"
  '';

  managerServiceText = ''
    [Unit]
    Description=VPN Pack Manager (UniFi)
    After=tailscaled.service ubios-udapi-server.service unifi-core.service ubnt-dpkg-restore.service vpn-pack-manager.socket
    Wants=tailscaled.service
    Requires=vpn-pack-manager.socket
    RequiresMountsFor=${persistentDir}
    StartLimitIntervalSec=0

    [Service]
    ExecStart=${persistentDir}/bin/vpn-pack-manager \
        --socket=${tailscaleSocket}
    Restart=on-failure
    RestartSec=5
    RestartPreventExitStatus=78

    # Hardening (SEC-B2)
    CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_RAW
    AmbientCapabilities=CAP_NET_ADMIN CAP_NET_RAW
    NoNewPrivileges=yes
    ProtectSystem=strict
    ReadWritePaths=${persistentDir} /run/vpn-pack -/proc/nf_dpi -${nginxConfigDir}
    ProtectHome=yes
    PrivateTmp=yes
    PrivateDevices=no
    ProtectKernelTunables=yes
    ProtectKernelModules=yes
    ProtectControlGroups=yes
    RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK
    RestrictNamespaces=yes
    RestrictSUIDSGID=yes
    LockPersonality=yes
    MemoryDenyWriteExecute=yes
    SystemCallFilter=@system-service
    SystemCallArchitectures=native

    [Install]
    WantedBy=multi-user.target
  '';

  managerSocketText = ''
    [Unit]
    Description=VPN Pack Manager API socket

    [Socket]
    ListenStream=${socketPath}
    SocketUser=root
    SocketGroup=nginx
    SocketMode=0660
    RuntimeDirectory=vpn-pack
    RuntimeDirectoryMode=0755
    RemoveOnStop=yes

    [Install]
    WantedBy=sockets.target
  '';

  nginxConfText = ''
    ${renderLocation {
      path = "/vpn-pack/api/";
      upstream = "/api/";
    }}

    ${renderLocation {
      path = "/vpn-pack/";
      upstream = "/";
      extraLines = [
        "    error_page 401 403 =302 /;"
        ""
      ];
    }}
  '';
in
{
  inherit
    managerServiceText
    managerSocketText
    nginxConfText
    tailscaledDefaultsText
    tailscaledServiceText
    ;

  tailscaledService = pkgs.writeText "tailscaled.service" tailscaledServiceText;
  tailscaledDefaults = pkgs.writeText "tailscaled.defaults" tailscaledDefaultsText;
  managerService = pkgs.writeText "vpn-pack-manager.service" managerServiceText;
  managerSocket = pkgs.writeText "vpn-pack-manager.socket" managerSocketText;
  nginxConf = pkgs.writeText "nginx-vpnpack.conf" nginxConfText;
}
