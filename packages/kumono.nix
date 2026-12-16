{ pkgs, pname, ... }:
let
  inherit (pkgs.lib) licenses;
in
pkgs.rustPlatform.buildRustPackage {
  inherit pname;
  # Upstream discontinued development (README, 2026-03-28); pinned to rev
  # 9024bc9 (2026-10-26). Do not auto-update; replace if it breaks.
  version = "0-unstable-2026-10-26";
  src = pkgs.fetchFromGitHub {
    owner = "APT37";
    repo = pname;
    rev = "9024bc9bee36c9d6ddf97b3516fcdfcf1f124526";
    hash = "sha256-jZquLkvYQz0RM2oJBmMMGJW56/w+yaPnPEdhCvCt1u0=";
  };
  cargoHash = "sha256-4uWdzPK3ER/ckdnIhDHm6FSzWTHr9/dagQ4ZyukJb9w=";

  # aws-lc-sys >= 0.42 is forced onto the system library by cargo-setup-hook (AWS_LC_SYS_USE_SYSTEM=1).
  nativeBuildInputs = [ pkgs.pkg-config ];
  buildInputs = [ pkgs.aws-lc ];

  # Smoke-test the compiled binary when the build host can execute it.
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;
  installCheckPhase = ''
    runHook preInstallCheck
    "$out/bin/kumono" --help > /dev/null
    runHook postInstallCheck
  '';

  meta = {
    description = "Media ripper for coomer.su and kemono.su";
    homepage = "https://github.com/APT37/kumono";
    license = licenses.mit;
    mainProgram = pname;
    maintainers = [ ];
    platforms = pkgs.lib.platforms.unix;
  };
}
