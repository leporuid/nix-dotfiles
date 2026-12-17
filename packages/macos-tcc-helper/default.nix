{
  lib,
  pkgs,
  ...
}:
pkgs.stdenv.mkDerivation {
  pname = "macos-tcc-helper";
  version = "0.1.0";

  src = lib.fileset.toSource {
    root = ./.;
    fileset = ./main.swift;
  };

  nativeBuildInputs = lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
    pkgs.darwin.sigtool
    pkgs.swift
  ];

  dontUnpack = true;

  buildPhase = ''
    runHook preBuild
    swiftc -O "$src/main.swift" -o macos-tcc-helper
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/Applications/macos-tcc-helper.app/Contents/MacOS" "$out/bin"
    cp macos-tcc-helper "$out/Applications/macos-tcc-helper.app/Contents/MacOS/macos-tcc-helper"
    cat > "$out/Applications/macos-tcc-helper.app/Contents/Info.plist" << 'EOF'
    <?xml version="1.0" encoding="UTF-8"?>
    <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
    <plist version="1.0">
    <dict>
      <key>CFBundleIdentifier</key>
      <string>org.leporuid.macos-tcc-helper</string>
      <key>CFBundleName</key>
      <string>macos-tcc-helper</string>
      <key>CFBundleExecutable</key>
      <string>macos-tcc-helper</string>
      <key>CFBundlePackageType</key>
      <string>APPL</string>
    </dict>
    </plist>
    EOF
    codesign --force --sign - "$out/Applications/macos-tcc-helper.app"
    ln -s "$out/Applications/macos-tcc-helper.app/Contents/MacOS/macos-tcc-helper" "$out/bin/macos-tcc-helper"
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    test -x "$out/bin/macos-tcc-helper"
    test -f "$out/Applications/macos-tcc-helper.app/Contents/Info.plist"
    runHook postInstallCheck
  '';

  meta = {
    description = "Minimal Swift stdio NDJSON JSON-RPC helper for macOS TCC permissions";
    mainProgram = "macos-tcc-helper";
    platforms = lib.platforms.darwin;
  };
}
