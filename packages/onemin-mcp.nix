{ pkgs, ... }:
let
  src = pkgs.fetchFromGitHub {
    owner = "werewolf004";
    repo = "onemin-mcp";
    rev = "f4d388d2fefe0dba578056683ebdad7dd9dba6aa";
    hash = "sha256-wYyi2XzQAzGbDCBMbOavpx6S1rjcNI9KcYxqIZGNl+U=";
  };
in
pkgs.stdenvNoCC.mkDerivation {
  pname = "onemin-mcp";
  version = "0.9.1";
  inherit src;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/share/onemin-mcp"
    cp onemin_mcp.py onemin_prices.json "$out/share/onemin-mcp/"
    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/onemin-mcp" \
      --add-flags "$out/share/onemin-mcp/onemin_mcp.py"
    runHook postInstall
  '';

  meta = {
    description = "Zero-dependency MCP stdio server for 1min.ai";
    homepage = "https://github.com/werewolf004/onemin-mcp";
    license = pkgs.lib.licenses.mit;
    mainProgram = "onemin-mcp";
  };
}
