{ pkgs, ... }:
let
  pname = "studio-relay-mcp";
  version = "0.2.0-unstable-2026-12-27";

  src = pkgs.fetchFromGitHub {
    owner = "iazrael";
    repo = "studio-relay-mcp";
    rev = "d197bf0546a4ac7160276b59ae7bd0b359616eac";
    hash = "sha256-i644zHoEpOtKR/9r6ByXbmUUaqmyIo6cPTLNj1hpOUw=";
  };

  node_modules = pkgs.stdenvNoCC.mkDerivation {
    pname = "${pname}-node_modules";
    inherit src version;

    nativeBuildInputs = [ pkgs.bun ];

    PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = "1";

    dontConfigure = true;
    dontFixup = true;

    buildPhase = ''
      runHook preBuild
      export HOME="$TMPDIR"
      # No lockfile upstream; the FOD outputHash acts as the dependency lock.
      bun install --no-progress --ignore-scripts
      runHook postBuild
    '';

    installPhase = ''
      runHook preInstall
      cp -r node_modules "$out"
      runHook postInstall
    '';

    outputHashAlgo = "sha256";
    outputHashMode = "recursive";
    outputHash = "sha256-8JgwBbv5gJaX7mevkk+9DfcZFwYHXI5UTBe8VF2gX0E=";
  };
in
pkgs.stdenvNoCC.mkDerivation {
  inherit pname src version;
  patches = [ ./studio-relay-mcp-english.patch ];

  nativeBuildInputs = [ pkgs.makeWrapper ];

  PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = "1";

  dontBuild = true;

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/share/studio-relay-mcp"
    cp -r src package.json studio.example.json "$out/share/studio-relay-mcp/"
    ln -s "${node_modules}" "$out/share/studio-relay-mcp/node_modules"

    makeWrapper "${pkgs.bun}/bin/bun" "$out/bin/studio-relay-mcp" \
      --set-default STUDIO_NO_FOCUS "1" \
      --add-flags "run $out/share/studio-relay-mcp/src/server.mjs"
    runHook postInstall
  '';

  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  nativeInstallCheckInputs = [ pkgs.bun ];

  installCheckPhase = ''
    runHook preInstallCheck
    export HOME="$TMPDIR"
    bun -e 'import "node:sqlite"; import "'"$out/share/studio-relay-mcp/src/store.mjs"'"'
    runHook postInstallCheck
  '';

  meta = {
    description = "MCP server for Google AI Studio relay via CDP";
    homepage = "https://github.com";
    license = pkgs.lib.licenses.mit;
    mainProgram = "studio-relay-mcp";
    platforms = pkgs.bun.meta.platforms;
  };
}
