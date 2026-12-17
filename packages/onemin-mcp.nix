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

  doCheck = true;

  checkPhase = ''
    runHook preCheck
    ${pkgs.python3}/bin/python3 -m unittest discover -s tests -v
    runHook postCheck
  '';

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin" "$out/share/onemin-mcp"
    cp onemin_mcp.py onemin_prices.json "$out/share/onemin-mcp/"
    makeWrapper "${pkgs.python3}/bin/python3" "$out/bin/onemin-mcp" \
      --run 'umask 077; export ONEMIN_LOG="''${ONEMIN_LOG:-''${XDG_STATE_HOME:-$HOME/.local/state}/onemin-mcp/usage.jsonl}"; mkdir -p "$(dirname "$ONEMIN_LOG")" || echo "onemin-mcp: cannot create log dir" >&2; if [ -z "''${ONEMIN_API_KEY:-}" ] && [ -r /run/agenix/onemin-api-key ]; then ONEMIN_API_KEY="$(tr -d "\r\n" < /run/agenix/onemin-api-key)"; export ONEMIN_API_KEY; fi' \
      --add-flags "$out/share/onemin-mcp/onemin_mcp.py"
    runHook postInstall
  '';

  meta = {
    description = "Zero-dependency MCP stdio server for 1min.ai";
    homepage = "https://github.com/werewolf004/onemin-mcp";
    license = pkgs.lib.licenses.mit;
    mainProgram = "onemin-mcp";
    platforms = pkgs.lib.platforms.unix;
  };
}
