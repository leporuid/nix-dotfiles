{ pkgs, ... }:

pkgs.unxip.overrideAttrs (_: {
  # Pinned to post-v3.3 upstream commit 82db959, newer than the v3.3 tag
  # nixpkgs tracks; fetch from upstream saagarjha/unxip.
  src = pkgs.fetchFromGitHub {
    owner = "saagarjha";
    repo = "unxip";
    rev = "82db95977781389688980ba494cf1dfb8c0e63c9";
    hash = "sha256-B3zS6B1fu4U/GnGwq/V5xSc4DjDfYM3xWNfYhIswIdQ=";
  };

  # Smoke-test the compiled binary when the build host can execute it.
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    "$out/bin/unxip" --help > /dev/null
    runHook postInstallCheck
  '';
})
