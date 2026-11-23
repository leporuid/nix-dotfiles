{
  inputs,
  lib,
  pkgs,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/darwin/agenix.nix requires inputs.nix-secrets";
let
  inherit (inputs) nix-secrets;
in
{
  imports = [
    inputs.agenix.darwinModules.default
  ];
  age = {
    ageBin = "${pkgs.age}/bin/age";
    identityPaths = [
      "/etc/ssh/ssh_host_ed25519_key"
      "${vars.homeDirectory}/.ssh/id_ed25519"
    ];
    secrets = {
      tailscale-authkey = {
        file = "${nix-secrets}/hosts/MacBook-Pro/tailscale-authkey.age";
        owner = vars.username;
        group = "staff";
        mode = "0400";
      };

      flakehub = {
        file = "${nix-secrets}/hosts/MacBook-Pro/flakehub.age";
        owner = vars.username;
        group = "staff";
        mode = "0400";
      };
    };
  };
}
