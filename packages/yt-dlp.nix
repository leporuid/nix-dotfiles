{ inputs, pkgs, ... }:
let
  ytAiSrc = inputs.yt-ai or (throw "packages/yt-dlp.nix: missing inputs.yt-ai");
in
pkgs.yt-dlp.overrideAttrs (_: {
  version = "0.0.0-unstable-${ytAiSrc.shortRev or "dirty"}";
  src = ytAiSrc;
  patches = [ ];
  doCheck = false;
  doInstallCheck = false;
  dontCheckRuntimeDeps = true;
})
