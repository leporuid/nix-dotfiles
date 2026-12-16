{ lib, pkgs, ... }:
let
  src = pkgs.fetchFromGitHub {
    owner = "xsser";
    repo = "agx";
    rev = "24bfd4083f5da867652fe8e0ab459712352409ed";
    hash = "sha256-2h8nfhYhvKM9O9ODnCdpuBpNB42S9h8hPO+WvyccHu0=";
  };
in
pkgs.stdenvNoCC.mkDerivation {
  pname = "agx";
  version = "0-unstable-2026-12-15";
  inherit src;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  dontBuild = true;

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/share/agx"
    cp bin/agx "$out/share/agx/agx"
    chmod +x "$out/share/agx/agx"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/agx" \
      --add-flags "$out/share/agx/agx"
    runHook postInstall
  '';

  # Smoke-test the wrapped CLI when the build host can execute it.
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    HOME="$TMPDIR" "$out/bin/agx" --help > /dev/null
    runHook postInstallCheck
  '';

  meta = {
    description = "Bridge Gemini Web Agent into Antigravity Subagents, Tailscale HTTPS MCP, Vertex AI SDK & Terminal TUI";
    homepage = "https://github.com/xsser/agx";
    license = lib.licenses.mit;
    mainProgram = "agx";
    platforms = lib.platforms.unix;
  };
}
