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
      flakehub = {
        file = "${nix-secrets}/hosts/MacBook-Pro/flakehub.age";
        owner = "root";
        group = "wheel";
        mode = "0400";
      };
    };
  };
}
