{
  inputs,
  config,
  lib,
  pkgs,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/darwin/agenix.nix requires inputs.nix-secrets";
let
  hostDeployEnabled = config.my.darwin.git-signing.enable;
  hjemSigningEnabled = config.hjem.users.${vars.username}.my.programs.git.signing.enable;
in
{
  imports = [
    inputs.agenix.darwinModules.default
    inputs.self.modules.common.agenix
  ];

  options.my.darwin.git-signing.enable =
    lib.mkEnableOption "Deploy git-signing-key secret via agenix on this explicitly authorized host";

  config = {
    assertions = [
      {
        assertion =
          !hostDeployEnabled
          || (pkgs.stdenv.hostPlatform.isDarwin && config.networking.hostName == "MacBook-Pro");
        message = "my.darwin.git-signing.enable may only be enabled on Darwin host MacBook-Pro.";
      }
      {
        assertion = !hjemSigningEnabled || hostDeployEnabled;
        message = "my.programs.git.signing.enable requires my.darwin.git-signing.enable = true.";
      }
    ];

    age = {
      ageBin = "${pkgs.age}/bin/age";
      identityPaths = [
        "/etc/ssh/ssh_host_ed25519_key"
      ];
      secrets = {
        github = {
          file = "${inputs.nix-secrets}/secrets/github.age";
          owner = vars.username;
          path = "/etc/nix/nix.secrets.conf";
        };
        onemin-api-key = {
          file = "${inputs.nix-secrets}/secrets/onemin-api-key.age";
          owner = vars.username;
        };
        muse2api-key = {
          file = "${inputs.nix-secrets}/secrets/muse2api-key.age";
          owner = vars.username;
          mode = "0400";
        };
      }
      // lib.optionalAttrs hostDeployEnabled {
        git-signing-key = {
          file = "${inputs.nix-secrets}/secrets/git-signing-key.age";
          owner = vars.username;
          mode = "0400";
        };
      };
    };

    determinateNix.secretIncludes = [ "nix.secrets.conf" ];
  };
}
