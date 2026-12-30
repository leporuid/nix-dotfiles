{ inputs, ... }:
{
  imports = [
    inputs.agenix.nixosModules.default
    inputs.self.nixosModules.hjem
    inputs.self.nixosModules.muse
    inputs.self.nixosModules.muse2api
    inputs.self.modules.common.agenix
    inputs.self.modules.common.dix
    inputs.self.modules.common.muse
    inputs.self.modules.common.vars
  ];
  nixpkgs.overlays = [ inputs.self.overlays.default ];
}
