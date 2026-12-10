{ lib, pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-anywhere" ''
    exec env TMPDIR=/tmp ${lib.getExe pkgs.nixos-anywhere} "$@"
  '';
in
bin.overrideAttrs (_: {
  meta = {
    description = "nixos-anywhere wrapper enforcing TMPDIR=/tmp";
    homepage = "https://github.com/nix-community/nixos-anywhere";
    license = lib.licenses.mit;
    mainProgram = "nixos-anywhere";
    platforms = lib.platforms.unix;
  };
})
