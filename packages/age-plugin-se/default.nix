{ pkgs, ... }:

pkgs.swift.stdenv.mkDerivation (finalAttrs: {
  pname = "age-plugin-se";
  version = "0.3.0";

  src = pkgs.fetchFromGitHub {
    owner = "remko";
    repo = "age-plugin-se";
    rev = "bbb6677af86ac6721ed4710872bf3b4bc4ec19cc";
    hash = "sha256-PbIGjf5E23YKT687yLEE+YWtiiN5XoOmad0ZIFsbzxs=";
  };

  # Strip swift-crypto via patch so SwiftPM stays offline with zero external packages on Darwin.
  patches = [ ./darwin-no-swift-crypto.patch ];

  postPatch = ''
    # Remove Package.resolved so SwiftPM does not attempt to resolve unused Linux dependencies
    rm -f Package.resolved
  '';

  nativeBuildInputs = [
    pkgs.swift
    pkgs.swiftpm
  ];

  buildInputs = [
    pkgs.apple-sdk_26
    (pkgs.darwinMinVersionHook "26.0")
  ];

  swiftpmFlags = [
    "-Xcc"
    "-O3"
    "-Xswiftc"
    "-cross-module-optimization"
  ];

  enableParallelBuilding = true;

  installPhase = ''
    runHook preInstall

    install -Dm755 \
      "$(swiftpmBinPath)/${finalAttrs.pname}" \
      "$out/bin/${finalAttrs.pname}"

    runHook postInstall
  '';

  nativeInstallCheckInputs = [ pkgs.versionCheckHook ];
  doInstallCheck = pkgs.stdenv.buildPlatform.canExecute pkgs.stdenv.hostPlatform;

  meta = {
    description = "Age plugin for Apple's Secure Enclave";
    homepage = "https://github.com/remko/age-plugin-se";
    license = pkgs.lib.licenses.mit;
    mainProgram = "age-plugin-se";
    platforms = pkgs.lib.platforms.darwin;
  };
})
