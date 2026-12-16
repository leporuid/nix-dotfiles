{ pkgs, ... }:
let
  inherit (pkgs.lib) licenses platforms;
in
pkgs.stdenv.mkDerivation {
  pname = "has-ancestor";
  version = "0.1.0";

  src = pkgs.lib.fileset.toSource {
    root = ./.;
    fileset = ./main.c;
  };

  buildPhase = ''
    $CC -O2 -Wall -Wextra -o has-ancestor main.c
  '';

  installPhase = ''
    install -Dm755 has-ancestor $out/bin/has-ancestor
  '';

  # Smoke-test the compiled binary when the build host can execute it (usage exits 2).
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    set +e
    "$out/bin/has-ancestor" 2>/dev/null
    rc=$?
    set -e
    if [ "$rc" -ne 2 ]; then
      echo "has-ancestor: expected usage exit code 2, got $rc" >&2
      exit 1
    fi
    runHook postInstallCheck
  '';

  meta = {
    description = "A tool to check ancestor relationships";
    homepage = "https://github.com/leporuid/nix-dotfiles";
    license = licenses.mit;
    mainProgram = "has-ancestor";
    maintainers = [ ];
    platforms = platforms.unix;
  };
}
