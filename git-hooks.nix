{ inputs, pkgs, ... }:
let
  treefmtEval = (inputs.treefmt or inputs.treefmt-nix).lib.evalModule pkgs ./treefmt.nix;
in
(inputs.git-hooks or inputs.pre-commit-hooks).lib.${pkgs.stdenv.hostPlatform.system}.run {
  src = inputs.self;
  hooks = {
    nil.enable = true;
    pedantix = {
      enable = true;
      name = "pedantix";
      entry = "${pkgs.pedantix}/bin/pedantix --check";
      files = "\\.nix$";
      excludes = [ "^hosts/nixos/hardware-configuration\\.nix$" ];
    };
    treefmt = {
      enable = true;
      package = treefmtEval.config.build.wrapper;
    };
  };
}
