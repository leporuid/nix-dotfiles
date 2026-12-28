{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  muse2apiSrc = inputs.muse2api or (throw "packages/muse2api/default.nix: missing inputs.muse2api");
  version = "0.0.0-unstable-${muse2apiSrc.shortRev or "dirty"}";

  # Overlay local pyproject.toml and uv.lock onto upstream source without deep-copying src.
  srcWithLock = pkgs.symlinkJoin {
    name = "muse2api-${version}";
    paths = [
      muse2apiSrc
      (pkgs.linkFarm "muse2api-lock" [
        {
          name = "pyproject.toml";
          path = ./pyproject.toml;
        }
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

  venv = pythonSet.mkVirtualEnv "muse2api-env" workspace.deps.default;
in
pkgs.stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "muse2api";
  inherit version;
  dontUnpack = true;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/share/muse2api" "$out/bin"
    cp -r ${muse2apiSrc}/* "$out/share/muse2api/"

    makeWrapper "${venv}/bin/uvicorn" "$out/bin/muse2api" \
      --chdir "$out/share/muse2api" \
      --add-flags "app:app" \
      --prefix PATH : "${
        lib.makeBinPath [
          pkgs.chromium
          pkgs.ffmpeg
        ]
      }" \
      --set MUSE2API_CHROMIUM "${lib.getExe pkgs.chromium}" \
      --set MUSE2API_MANAGED_DEPLOYMENT "1"
    runHook postInstall
  '';

  passthru.tests.smoke = pkgs.runCommand "${finalAttrs.pname}-smoke" { } ''
    ${lib.getExe finalAttrs.finalPackage} --help > /dev/null
    touch "$out"
  '';

  meta = {
    description = "OpenAI-compatible API gateway for Muse.ai";
    homepage = "https://github.com";
    license = lib.licenses.mit;
    mainProgram = "muse2api";
    platforms = lib.platforms.linux;
  };
})
