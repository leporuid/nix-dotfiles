{
  inputs,
  pkgs,
  ...
}:
let
  system = pkgs.stdenv.hostPlatform.system;
  ktoolboxFlake = inputs.ktoolbox or (throw "packages/ktoolbox.nix: missing inputs.ktoolbox");
  pkg =
    ktoolboxFlake.packages.${system}.default
      or (throw "packages/ktoolbox.nix: system '${system}' not supported by inputs.ktoolbox");
in
pkg.overrideAttrs (_: {
  meta.platforms = pkgs.lib.platforms.unix;
})
