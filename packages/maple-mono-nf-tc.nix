{
  lib,
  pkgs,
}:
import ../lib/mkMapleMono.nix {
  inherit lib pkgs;
  locale = "tc";
  cjkSource = pkgs.fetchurl {
    url = "https://github.com/chiron-fonts/chiron-go-round-tc/raw/v1.011/VAR_TTF/ChironGoRoundTCVF.ttf";
    hash = "sha256-rj5HjYL/XrLUxihVkVaDJ3oJu/PHvZE2Yx05TFFOoXs=";
  };
  cjkSourceFilename = "ChironGoRoundTCVF.ttf";
}
