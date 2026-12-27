{ lib, pkgs, ... }:
let
  src = pkgs.fetchFromGitHub {
    owner = "hejingzhouai";
    repo = "geminidock";
    rev = "e0f7c71e9387062ebeb22c651f088eb21c1ef572";
    hash = "sha256-wiRClQp6QY5srf/uBW0r5a+Ep4i/cY9YdHRZhOxnamI=";
  };
in
pkgs.stdenv.mkDerivation {
  pname = "geminidock";
  version = "1.4.4-unstable-2026-12-23";
  inherit src;
  patches = [ ./geminidock-english.patch ];

  nativeBuildInputs = [
    pkgs.makeWrapper
    pkgs.swift
  ];

  buildPhase = ''
    runHook preBuild
    swiftc -O -framework Cocoa -framework ApplicationServices ax_helper.swift -o ax_helper
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/libexec/geminidock" "$out/share/geminidock"

    cp ax_helper "$out/libexec/geminidock/ax_helper"
    cp gemini-app-run mcp_server.py run_status.py colab_mcp_bridge.py "$out/share/geminidock/"
    cp -r scripts skills "$out/share/geminidock/"
    chmod +x "$out/share/geminidock/gemini-app-run"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/gemini-app-run" \
      --set GEMINI_APP_RUN_HELPER_BIN "$out/libexec/geminidock/ax_helper" \
      --add-flags "$out/share/geminidock/gemini-app-run"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/geminidock" \
      --set GEMINI_APP_RUN_HELPER_BIN "$out/libexec/geminidock/ax_helper" \
      --add-flags "$out/share/geminidock/gemini-app-run"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/geminidock-mcp" \
      --set GEMINI_APP_RUN_BIN "$out/bin/gemini-app-run" \
      --set GEMINI_APP_RUN_HELPER_BIN "$out/libexec/geminidock/ax_helper" \
      --add-flags "$out/share/geminidock/mcp_server.py"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/geminidock-status" \
      --add-flags "$out/share/geminidock/run_status.py"

    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/geminidock-colab-mcp" \
      --add-flags "$out/share/geminidock/colab_mcp_bridge.py"

    runHook postInstall
  '';

  # Smoke-test the wrapped CLI when the build host can execute it.
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    HOME="$TMPDIR" "$out/bin/gemini-app-run" --help > /dev/null
    runHook postInstallCheck
  '';

  meta = {
    description = "macOS Accessibility automation CLI and MCP server for Gemini.app";
    homepage = "https://github.com";
    license = lib.licenses.mit;
    mainProgram = "gemini-app-run";
    platforms = lib.platforms.darwin;
  };
}
