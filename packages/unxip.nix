{ pkgs, ... }:

pkgs.unxip.overrideAttrs (_: {
  # Pinned to post-v3.3 upstream commit 3182d07 (2026-10-13), newer than the
  # v3.3 tag nixpkgs tracks; fetch from upstream saagarjha/unxip (the rev
  # exists verbatim in the ranvel fork, same hash).
  src = pkgs.fetchFromGitHub {
    owner = "saagarjha";
    repo = "unxip";
    rev = "3182d078f302399700d0d4941dd555bbb3c6af04";
    hash = "sha256-jFChmKUA7+obHkZnd7ZpqeejZfeA+gTUELo1iYeFMFo=";
  };

  # Smoke-test the compiled binary when the build host can execute it.
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    "$out/bin/unxip" --help > /dev/null
    runHook postInstallCheck
  '';
})
