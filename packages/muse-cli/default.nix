{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  museCliSrc = inputs.muse-cli or (throw "packages/muse-cli/default.nix: missing inputs.muse-cli");
  version = "0.0.0-unstable-${museCliSrc.shortRev or "dirty"}";

  # Upstream does not commit uv.lock; overlay the local pinned lockfile without deep-copying src.
  srcWithLock = pkgs.symlinkJoin {
    name = "muse-cli-${version}";
    paths = [
      museCliSrc
      (pkgs.linkFarm "muse-cli-lock" [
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
    # Prefer prebuilt wheels for curl_cffi and protobuf.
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

  # Use default deps only (excludes optional voice/WebRTC stack).
  venv = pythonSet.mkVirtualEnv "muse-cli-env" workspace.deps.default;
in
pkgs.stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "muse-cli";
  inherit version;
  dontUnpack = true;

  nativeBuildInputs = [ pkgs.makeWrapper ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin"
    makeWrapper "${venv}/bin/muse-cli" "$out/bin/muse-cli" \
      --set-default MUSE_NO_UPDATE_CHECK "1" \
      --set-default MUSE_CLI_UI "plain"
    runHook postInstall
  '';

  passthru = {
    # Expose upstream source so hjem can link skills/muse-cli directly.
    src = museCliSrc;
    tests.smoke = pkgs.runCommand "${finalAttrs.pname}-smoke" { } ''
      HOME="$TMPDIR" ${lib.getExe finalAttrs.finalPackage} --help > /dev/null
      touch "$out"
    '';
  };

  meta = {
    description = "Headless CLI for personal muse.ai AI agent";
    homepage = "https://github.com";
    license = lib.licenses.mit;
    mainProgram = "muse-cli";
    platforms = lib.platforms.unix;
  };
})
