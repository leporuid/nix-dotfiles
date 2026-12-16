{ lib, pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-rebuild" ''
    exec env TMPDIR=/tmp ${lib.getExe pkgs.nixos-rebuild-ng} "$@"
  '';
in
bin.overrideAttrs (_: {
  # Smoke-test the wrapper script when the build host can execute it.
  checkPhase = lib.optionalString (pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform) ''
    PATH="${lib.makeBinPath [ pkgs.man ]}:$PATH" HOME="$TMPDIR" "$out/bin/nixos-rebuild" --help > /dev/null
  '';

  meta = {
    description = "nixos-rebuild wrapper enforcing TMPDIR=/tmp";
    homepage = "https://github.com/NixOS/nixpkgs";
    license = lib.licenses.mit;
    mainProgram = "nixos-rebuild";
    platforms = lib.platforms.unix;
  };
})
