{
  inputs,
  lib,
  pkgs,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/darwin/agenix.nix requires inputs.nix-secrets";
{
  imports = [
    inputs.agenix.darwinModules.default
  ];
  age = {
    ageBin = "${pkgs.age}/bin/age";
    identityPaths = [
      "/etc/ssh/ssh_host_ed25519_key"
    ];
    secrets = {
      github = {
        file = "${inputs.nix-secrets}/secrets/github.age";
        owner = "leporuid";
        path = "/etc/nix/nix.secrets.conf";
      };
      onemin-api-key = {
        file = "${inputs.nix-secrets}/secrets/onemin-api-key.age";
        owner = "leporuid";
      };
    };
  };

  determinateNix.secretIncludes = [ "nix.secrets.conf" ];
}
