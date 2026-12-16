{
  lib,
  pkgs,
  ...
}:
pkgs.python3Packages.buildPythonApplication {
  pname = "muse-bridge";
  version = "0.1.0";
  pyproject = true;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./pyproject.toml
      ./muse_bridge
    ];
  };

  build-system = with pkgs.python3Packages; [
    setuptools
  ];

  dependencies = with pkgs.python3Packages; [
    pydantic
  ];

  # fastmcp is an optional runtime dependency for muse-bridge-mcp (and fastmcp-slim is marked broken in nixpkgs)
  pythonRemoveDeps = [ "fastmcp" ];
  # Tests are not run: they need network access and optional dependencies removed above.
  doCheck = false;

  meta = {
    description = "Local bridge daemon, CLI, and FastMCP server for Muse";
    mainProgram = "muse-bridge";
  };
}
