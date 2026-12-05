# Shell-agnostic Hjem session variables loader (Darwin and NixOS).
# Hjem generates `environment.loadEnv` but never sources it; shells source this state file explicitly.
{ config, lib, ... }:
let
  inherit (lib.modules) mkIf;
in
{
  config = mkIf (config.environment.loadEnv != "") {
    files.".local/state/hjem/session-vars.sh".source = config.environment.loadEnv;
  };
}
