{
  lib,
  pkgs,
  ...
}:
let
  inherit (pkgs.python3Packages)
    buildPythonApplication
    pydantic
    setuptools
    ;
in
buildPythonApplication {
  pname = "muse-bridge";
  version = "0.1.0";
  pyproject = true;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./pyproject.toml
      (lib.fileset.fileFilter (file: file.hasExt "py") ./muse_bridge)
    ];
  };

  build-system = [ setuptools ];

  dependencies = [ pydantic ];

  # fastmcp is an optional runtime dependency for muse-bridge-mcp (and fastmcp-slim is marked broken in nixpkgs)
  pythonRemoveDeps = [ "fastmcp" ];
  # Verify core modules import cleanly (mcp_server is excluded because fastmcp is omitted).
  pythonImportsCheck = [
    "muse_bridge"
    "muse_bridge.cli"
    "muse_bridge.daemon"
    "muse_bridge.models"
    "muse_bridge.state"
  ];
  # Tests are not run: they need network access and optional dependencies removed above.
  doCheck = false;

  meta = {
    description = "Local bridge daemon, CLI, and FastMCP server for Muse";
    mainProgram = "muse-bridge";
    platforms = lib.platforms.unix;
  };
}
