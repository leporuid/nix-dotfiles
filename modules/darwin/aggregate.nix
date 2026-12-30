{ inputs, ... }:
{
  imports = [
    inputs.self.darwinModules.hjem
    inputs.self.darwinModules.agenix
    inputs.self.modules.common.agenix
    inputs.self.modules.common.dix
    inputs.self.modules.common.muse
    inputs.self.modules.common.vars
    inputs.self.darwinModules.muse
    inputs.self.darwinModules.system-defaults
    inputs.self.darwinModules.applications
  ];
  nixpkgs.overlays = [ inputs.self.overlays.default ];
}
