# overlays/default.nix — nixpkgs overlays applied to every host.
#
# This is a list of standard `final: prev:` overlays, consumed by host modules
# and exposed via `flake.overlays.default`.
{ inputs }:
[
  # Determinate Nix overrides (from malob/nix-config):
  # Ensure tools calling `nix` (comma, nix-update, nixpkgs-review) use Determinate Nix
  # instead of pulling upstream nixpkgs nix closure.
  (
    _final: prev:
    let
      system = prev.stdenv.hostPlatform.system;
      determinateNix =
        if !(inputs ? determinate) then
          throw "overlays/default.nix: missing 'determinate' input"
        else
          inputs.determinate.inputs.nix.packages.${system}.default
            or (throw "overlays/default.nix: unable to locate Determinate Nix package for '${system}' in inputs.determinate.inputs.nix");
    in
    {
      comma = prev.comma.override { nix = determinateNix; };
      nix-update = prev.nix-update.override { nix = determinateNix; };
      nixpkgs-review = prev.nixpkgs-review.override { nix = determinateNix; };
    }
  )
]
