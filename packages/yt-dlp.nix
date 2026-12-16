{ inputs, pkgs, ... }:
let
  ytAiSrc = inputs.yt-ai or (throw "packages/yt-dlp.nix: missing inputs.yt-ai");
in
pkgs.yt-dlp.overrideAttrs (
  finalAttrs: prevAttrs: {
    version = "0.0.0-unstable-${ytAiSrc.shortRev or "dirty"}";
    src = ytAiSrc;
    patches = [ ];
    # Skip the test suite and runtime-deps check: the pinned fork snapshot's tests need network/extra deps.
    doCheck = false;
    doInstallCheck = false;
    # Unstable snapshot may declare dependency bounds newer than nixpkgs provides.
    dontCheckRuntimeDeps = true;

    passthru = (prevAttrs.passthru or { }) // {
      tests = (prevAttrs.passthru.tests or { }) // {
        smoke = pkgs.runCommand "${finalAttrs.pname}-smoke" { } ''
          ${pkgs.lib.getExe finalAttrs.finalPackage} --version > /dev/null
          ${pkgs.lib.getExe finalAttrs.finalPackage} --help > /dev/null
          touch "$out"
        '';
      };
    };
  }
)
