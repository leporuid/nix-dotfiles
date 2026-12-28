{
  inputs,
  lib,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "modules/common/agenix.nix requires inputs.nix-secrets";
{
  age.secrets.muse-cookies = {
    file = "${inputs.nix-secrets}/secrets/muse-cookies.age";
    owner = vars.username;
    mode = "0600";
  };
}
