{ pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-anywhere" ''
    exec env TMPDIR=/tmp ${pkgs.nixos-anywhere}/bin/nixos-anywhere "$@"
  '';
in
bin.overrideAttrs (_: {
  meta = {
    description = "nixos-anywhere wrapper enforcing TMPDIR=/tmp";
    mainProgram = "nixos-anywhere";
    platforms = pkgs.lib.platforms.unix;
  };
})
