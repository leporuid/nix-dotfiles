{ inputs, ... }:
{
  imports = [
    inputs.self.darwinModules.hjem
    inputs.self.darwinModules.agenix
    inputs.self.modules.common.agenix
    inputs.self.modules.common.dix
    inputs.self.modules.common.vars
    inputs.self.darwinModules.system-defaults
    inputs.self.darwinModules.applications
    inputs.self.darwinModules.muse-bridge
    inputs.self.darwinModules.muse-ssh
  ];
  nixpkgs.overlays = [ inputs.self.overlays.default ];
}
