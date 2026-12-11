# Structural invariant check for declarative UniFi vpn-pack systemd units and nginx config.
{
  lib,
  pkgs,
  ...
}:
let
  units = import ../packages/vpn-pack/units.nix { inherit lib pkgs; };
in
assert lib.assertMsg (lib.hasInfix "ubios-udapi-server.service" units.tailscaledServiceText)
  "checks.vpn-pack-units: tailscaled.service must order after ubios-udapi-server.service";
assert lib.assertMsg (lib.hasInfix "Requires=vpn-pack-manager.socket" units.managerServiceText)
  "checks.vpn-pack-units: vpn-pack-manager.service must require vpn-pack-manager.socket";
assert lib.assertMsg (lib.hasInfix "ProtectSystem=strict" units.managerServiceText)
  "checks.vpn-pack-units: vpn-pack-manager.service must enforce ProtectSystem=strict";
assert lib.assertMsg (lib.hasInfix "/data/unifi-core/config/http" units.managerServiceText)
  "checks.vpn-pack-units: vpn-pack-manager.service must allow ReadWritePaths on /data/unifi-core/config/http";
assert lib.assertMsg
  (lib.hasInfix "ListenStream=/run/vpn-pack/manager.sock" units.managerSocketText)
  "checks.vpn-pack-units: vpn-pack-manager.socket must listen on /run/vpn-pack/manager.sock";
assert lib.assertMsg (lib.hasInfix "__VPNPACK_NGINX_TOKEN__" units.nginxConfText)
  "checks.vpn-pack-units: nginx-vpnpack.conf must preserve __VPNPACK_NGINX_TOKEN__ placeholder";
pkgs.runCommand "check-vpn-pack-units" { } ''
  touch "$out"
''
