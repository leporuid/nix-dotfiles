{ pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-rebuild" ''
    exec env TMPDIR=/tmp ${pkgs.nixos-rebuild-ng}/bin/nixos-rebuild "$@"
  '';
in
bin.overrideAttrs (_: {
  meta = {
    description = "nixos-rebuild wrapper enforcing TMPDIR=/tmp";
    mainProgram = "nixos-rebuild";
    platforms = pkgs.lib.platforms.unix;
  };
})
