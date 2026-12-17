{
  lib,
  pkgs,
}:
import ../lib/mkMapleMono.nix {
  inherit lib pkgs;
  locale = "cn";
  cjkSource = pkgs.fetchurl {
    url = "https://github.com/takushun-wu/WenYuanFonts/releases/download/v1.110/WenYuanRoundedSCVF.ttf";
    hash = "sha256-ANIIm2xRuODtD7I3saUl0LQqzRUTu8okM+QNJ39wpjE=";
  };
  cjkSourceFilename = "WenYuanRoundedSCVF.ttf";
}
