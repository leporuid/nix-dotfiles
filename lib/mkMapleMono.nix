{
  lib,
  pkgs,
  cjkSource,
  cjkSourceFilename,
  locale,
  frozenFeatures ? [
    "zero"
    "cv01"
    "cv02"
    "cv33"
    "cv34"
    "cv35"
    "cv36"
    "cv96"
    "cv97"
    "cv98"
    "cv99"
    "ss03"
    "ss05"
    "ss07"
    "ss08"
  ],
}:
let
  upperLocale = lib.toUpper locale;
  pythonEnv = pkgs.python3.withPackages (ps: [
    ps.fontmake
    ps.fonttools
    ps.glyphslib
    ps.py7zr
    ps.skia-pathops
    ps.ttfautohint-py
  ]);
  featArg = lib.concatStringsSep "," frozenFeatures;
in
pkgs.stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "maple-mono-nf-${locale}";
  version = "8.0-beta.4";

  src = pkgs.fetchFromGitHub {
    owner = "subframe7536";
    repo = "maple-font";
    rev = "6d4ea0d1f1317ce5b37829df8c880f7a822a1a2f";
    hash = "sha256-t/AbShYb1UWqn50evE4cLFyHVCvzIY7M8p//yu/URd0=";
  };

  nativeBuildInputs = [ pythonEnv ];

  postPatch = ''
    # Bound pool_size by NIX_BUILD_CORES (capped at 4, matching upstream default and CJK builder cap).
    # Upstream scripts/utils/process.py falls back to ThreadPoolExecutor if the Nix sandbox restricts semaphores.
    python3 -c '
    import json, os, pathlib
    p = pathlib.Path("config.json")
    cfg = json.loads(p.read_text())
    cores = int(os.environ.get("NIX_BUILD_CORES") or "1")
    cfg["pool_size"] = max(1, min(cores, 4))
    p.write_text(json.dumps(cfg, indent=2) + "\n")
    '

    # Copy CJK variable source as a regular writable file (hashing.py rejects symlinks).
    mkdir -p sources/cjk/variable-source
    cp ${cjkSource} "sources/cjk/variable-source/${cjkSourceFilename}"
    chmod u+w "sources/cjk/variable-source/${cjkSourceFilename}"
  '';

  buildPhase = ''
    runHook preBuild
    python3 build.py \
      --format ttf \
      --no-hinted \
      --no-cjk-hinted \
      --cjk ${lib.escapeShellArg locale} \
      ${lib.optionalString (frozenFeatures != [ ]) "--feat ${lib.escapeShellArg featArg}"}
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    install -Dm644 fonts/NF-${upperLocale}/*.ttf -t "$out/share/fonts/truetype"
    install -Dm644 OFL.txt -t "$out/share/licenses/${finalAttrs.pname}"
    runHook postInstall
  '';

  meta = {
    description = "Custom Maple Mono Nerd Font (${upperLocale}, unhinted, v8.0-beta.4)";
    homepage = "https://github.com/subframe7536/maple-font";
    license = lib.licenses.ofl;
    platforms = lib.platforms.unix;
  };
})
