{ inputs, pkgs, ... }:
let
  galleryAiSrc = inputs.gallery-ai or (throw "packages/gallery-dl.nix: missing inputs.gallery-ai");
in
pkgs.gallery-dl.overrideAttrs (_: {
  version = "0.0.0-unstable-${galleryAiSrc.shortRev or "dirty"}";
  src = galleryAiSrc;
  patches = [ ];
  # Skip the test suite and runtime-deps check: the pinned fork snapshot's tests need network/extra deps.
  doCheck = false;
  doInstallCheck = false;
  # Unstable snapshot may declare dependency bounds newer than nixpkgs provides.
  dontCheckRuntimeDeps = true;
})
