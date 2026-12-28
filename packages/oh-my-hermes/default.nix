{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  omhSrc =
    inputs.oh-my-hermes or (throw "packages/oh-my-hermes/default.nix: missing inputs.oh-my-hermes");
  pyproject = lib.importTOML "${omhSrc}/pyproject.toml";
  version = "${pyproject.project.version}";

  # Upstream does not commit uv.lock; overlay the local pinned lockfile without deep-copying src.
  srcWithLock = pkgs.symlinkJoin {
    name = "oh-my-hermes-${version}";
    paths = [
      omhSrc
      (pkgs.linkFarm "oh-my-hermes-lock" [
        {
          name = "uv.lock";
          path = ./uv.lock;
        }
      ])
    ];
  };

  workspace = inputs.uv2nix.lib.workspace.loadWorkspace {
    workspaceRoot = srcWithLock;
  };

  uvLockedOverlay = workspace.mkPyprojectOverlay {
    sourcePreference = "wheel";
  };

  matchingInterpreters = inputs.pyproject-nix.lib.util.filterPythonInterpreters {
    inherit (workspace) requires-python;
    inherit (pkgs) pythonInterpreters;
  };
  python = lib.head matchingInterpreters;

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

  venv = pythonSet.mkVirtualEnv "oh-my-hermes-env" workspace.deps.default;
in
pkgs.stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "oh-my-hermes";
  inherit version;
  dontUnpack = true;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin"
    makeWrapper "${venv}/bin/omh" "$out/bin/omh" \
      --prefix PATH : "${
        lib.makeBinPath [
          pkgs.bun
          pkgs.uv
          pkgs.git
        ]
      }"
    runHook postInstall
  '';

  passthru = {
    src = omhSrc;
    tests.smoke = pkgs.runCommand "${finalAttrs.pname}-smoke" { } ''
      HOME="$TMPDIR" ${lib.getExe finalAttrs.finalPackage} --help > /dev/null
      touch "$out"
    '';
  };

  meta = {
    description = "Operating layer and agentic coding framework for Hermes Agent";
    homepage = "https://omher.app";
    license = lib.licenses.mit;
    mainProgram = "omh";
    platforms = lib.platforms.unix;
  };
})
