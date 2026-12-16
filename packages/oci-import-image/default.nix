{ pkgs, ... }:
let
  bin = pkgs.writers.writePython3Bin "oci-import-image" {
    libraries = with pkgs.python3Packages; [
      oci
      requests
    ];
    flakeIgnore = [
      "E501"
      "F541"
    ];
  } (builtins.readFile ./oci-import-image.py);
in
bin.overrideAttrs (_: {
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    "$out/bin/oci-import-image" --help >/dev/null
    runHook postInstallCheck
  '';

  meta = {
    description = "CLI helper to import disk images into Oracle Cloud Infrastructure (OCI)";
    # Local tool; the repo has no LICENSE file, so no license is claimed here.
    homepage = "https://github.com/leporuid/nix-dotfiles";
    mainProgram = "oci-import-image";
    platforms = pkgs.lib.platforms.unix;
  };
})
