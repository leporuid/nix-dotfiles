# Shared uv2nix application builder for external Python sources with local lockfiles.
{
  inputs,
  lib,
  pkgs,
}:
{
  lockfile,
  pname,
  src,
  depsAttr ? "default",
  pyproject ? null,
  sourcePreference ? "wheel",
  version ? "0.0.0-unstable-${src.shortRev or "dirty"}",
}:
let
  lockEntries = [
    {
      name = "uv.lock";
      path = lockfile;
    }
  ]
  ++ lib.optional (pyproject != null) {
    name = "pyproject.toml";
    path = pyproject;
  };

  srcWithLock = pkgs.symlinkJoin {
    name = "${pname}-${version}";
    paths = [
      src
      (pkgs.linkFarm "${pname}-lock" lockEntries)
    ];
  };

  workspace = inputs.uv2nix.lib.workspace.loadWorkspace {
    workspaceRoot = srcWithLock;
  };

  uvLockedOverlay = workspace.mkPyprojectOverlay {
    inherit sourcePreference;
  };

  matchingInterpreters = inputs.pyproject-nix.lib.util.filterPythonInterpreters {
    inherit (workspace) requires-python;
    inherit (pkgs) pythonInterpreters;
  };
  python =
    if matchingInterpreters == [ ] then
      throw "mk-uv2nix-app (${pname}): no Python interpreter satisfies requires-python = ${builtins.toJSON workspace.requires-python}"
    else
      lib.head matchingInterpreters;

  pythonSet =
    (pkgs.callPackage inputs.pyproject-nix.build.packages {
      inherit python;
    }).overrideScope
      (
        lib.composeManyExtensions [
          inputs.pyproject-build-systems.overlays.default
          uvLockedOverlay
        ]
      );
in
{
  inherit version workspace;
  venv = pythonSet.mkVirtualEnv "${pname}-env" workspace.deps.${depsAttr};
}
