{ lib, pkgs, ... }:
let
  src = pkgs.fetchFromGitHub {
    owner = "xsser";
    repo = "agx";
    rev = "51f8b9a823f64e67af7345398c587b745d1f6dc0";
    hash = "sha256-S7EWmy7fWXJt9rtL160g5/WWOxBx8LIXopwnnXpkWFg=";
  };
in
pkgs.stdenvNoCC.mkDerivation {
  pname = "agx";
  version = "0-unstable-2026-12-17";
  inherit src;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  dontBuild = true;

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/share/agx"
    cp -r . "$out/share/agx/"
    chmod -R u+w "$out/share/agx"
    chmod +x "$out/share/agx/bin/agx"

    makeWrapper "${pkgs.uv}/bin/uv" "$out/bin/agx" \
      --add-flag "run" \
      --add-flag "--no-project" \
      --add-flag "--no-config" \
      --add-flag "--no-python-downloads" \
      --add-flag "--quiet" \
      --add-flag "--python" \
      --add-flag "${pkgs.python3}/bin/python3" \
      --add-flag "$out/share/agx/bin/agx" \
      --set PYTHONDONTWRITEBYTECODE "1" \
      --set PYTHONUNBUFFERED "1" \
      --set PYTHONNOUSERSITE "1" \
      --set UV_NO_CONFIG "1" \
      --set UV_PYTHON "${pkgs.python3}/bin/python3" \
      --set UV_PYTHON_DOWNLOADS "never" \
      --set UV_PYTHON_PREFERENCE "only-system" \
      --set PYTHONPATH "$out/share/agx/src:$out/share/agx" \
      --suffix PATH : "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin"
    runHook postInstall
  '';

  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    mkdir -p "$TMPDIR/home" "$TMPDIR/xdg-cache" "$TMPDIR/xdg-config" "$TMPDIR/xdg-data" "$TMPDIR/uv-cache"
    HOME="$TMPDIR/home" \
    XDG_CACHE_HOME="$TMPDIR/xdg-cache" \
    XDG_CONFIG_HOME="$TMPDIR/xdg-config" \
    XDG_DATA_HOME="$TMPDIR/xdg-data" \
    UV_CACHE_DIR="$TMPDIR/uv-cache" \
    UV_NO_CONFIG=1 \
    UV_OFFLINE=1 \
    UV_PYTHON="${pkgs.python3}/bin/python3" \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON_PREFERENCE=only-system \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONNOUSERSITE=1 \
      "$out/bin/agx" --help > "$TMPDIR/agx-help.out"
    test -s "$TMPDIR/agx-help.out"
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
