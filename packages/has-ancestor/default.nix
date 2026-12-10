{ pkgs, ... }:
let
  inherit (pkgs.lib) licenses platforms;
in
pkgs.stdenv.mkDerivation {
  pname = "has-ancestor";
  version = "0.1.0";

  src = pkgs.lib.fileset.toSource {
    root = ./.;
    fileset = ./main.c;
  };

  buildPhase = ''
    $CC -O2 -Wall -Wextra -o has-ancestor main.c
  '';

  installPhase = ''
    install -Dm755 has-ancestor $out/bin/has-ancestor
  '';

  meta = {
    description = "A tool to check ancestor relationships";
    homepage = "https://github.com/leporuid/nix-dotfiles";
    license = licenses.mit;
    mainProgram = "has-ancestor";
    maintainers = [ ];
    platforms = platforms.unix;
  };
}
