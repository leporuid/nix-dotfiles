# Zed Nightly (HaukurPall/zed ghostty-stable-haukurpj) packaged for Darwin with libghostty-vt.
{
  inputs,
  pkgs,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;
  zedFlake = inputs.zed or (throw "packages/zed-nightly/default.nix: missing inputs.zed");
  zedPkgs =
    zedFlake.inputs.nixpkgs.legacyPackages.${system}
      or (throw "packages/zed-nightly/default.nix: system '${system}' not supported by inputs.zed");
  rustBin = zedFlake.inputs.rust-overlay.lib.mkRustBin { } zedPkgs;
  zedApp = zedPkgs.callPackage ./build.nix {
    crane = zedFlake.inputs.crane.mkLib zedPkgs;
    rustToolchain = rustBin.fromRustupToolchainFile "${zedFlake}/rust-toolchain.toml";
    srcRoot = zedFlake;
    commitSha = zedFlake.rev or null;
  };
in
zedApp.overrideAttrs (old: {
  passthru = (old.passthru or { }) // {
    dmg = pkgs.callPackage ./dmg.nix { zedNightly = zedApp; };
  };
})
