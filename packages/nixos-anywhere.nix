{ lib, pkgs, ... }:
let
  bin = pkgs.writeShellScriptBin "nixos-anywhere" ''
    exec env TMPDIR=/tmp ${lib.getExe pkgs.nixos-anywhere} "$@"
  '';
in
bin.overrideAttrs (_: {
  # Smoke-test the wrapper script when the build host can execute it.
  checkPhase = lib.optionalString (pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform) ''
    HOME="$TMPDIR" "$out/bin/nixos-anywhere" --help > /dev/null
  '';

  meta = {
    description = "nixos-anywhere wrapper enforcing TMPDIR=/tmp";
    homepage = "https://github.com/nix-community/nixos-anywhere";
    license = lib.licenses.mit;
    mainProgram = "nixos-anywhere";
    platforms = lib.platforms.unix;
  };
})
