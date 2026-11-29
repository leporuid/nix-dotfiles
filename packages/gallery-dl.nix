{ inputs, pkgs, ... }:
let
  galleryAiSrc = inputs.gallery-ai or (throw "packages/gallery-dl.nix: missing inputs.gallery-ai");
in
pkgs.gallery-dl.overrideAttrs (_: {
  version = "0.0.0-unstable-${galleryAiSrc.shortRev or "dirty"}";
  src = galleryAiSrc;
  patches = [ ];
  doCheck = false;
  doInstallCheck = false;
  dontCheckRuntimeDeps = true;
})
