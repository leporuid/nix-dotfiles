{ lib, pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-rebuild" ''
    exec env TMPDIR=/tmp ${lib.getExe pkgs.nixos-rebuild-ng} "$@"
  '';
in
bin.overrideAttrs (_: {
  meta = {
    description = "nixos-rebuild wrapper enforcing TMPDIR=/tmp";
    homepage = "https://github.com/NixOS/nixpkgs";
    license = lib.licenses.mit;
    mainProgram = "nixos-rebuild";
    platforms = lib.platforms.unix;
  };
})
