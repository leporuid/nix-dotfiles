# Pure-Nix parity check: verifies that Hjem file generation maintains parity:
# - On Darwin: standalone Hjem manifest vs Darwin host generation (MacBook-Pro)
# - On Linux: NixOS production host (nixos) vs NixOS VM host (nixos-vm) store-mode generation
{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (inputs) self;
  isDarwin = pkgs.stdenv.hostPlatform.isDarwin;
  isLinux = pkgs.stdenv.hostPlatform.isLinux;

  hasStandalone = self ? hjemConfigurations.leporuid;
  hasDarwinHost = self ? darwinConfigurations.MacBook-Pro;
  hasNixosHost = self ? nixosConfigurations.nixos;
  hasNixosVmHost = self ? nixosConfigurations.nixos-vm;

  mapHostFiles =
    user:
    let
      targetRoot = "${user.directory}/";
      normalizeTarget = t: if lib.hasPrefix targetRoot t then lib.removePrefix targetRoot t else t;
      collect =
        fileSet:
        map (f: {
          target = normalizeTarget f.target;
          source =
            if f.source != null then
              toString f.source
            else if f ? text && f.text != null then
              "text:${f.text}"
            else
              throw "checks.hjem-parity: host file '${f.target}' missing both 'source' and 'text'";
          inherit (f) clobber;
        }) (lib.filter (f: f.enable or true) (builtins.attrValues fileSet));
      files = collect user.files;
      xdgConfigFiles = collect user.xdg.config.files;
      xdgCacheFiles = collect user.xdg.cache.files;
      xdgDataFiles = collect user.xdg.data.files;
      xdgStateFiles = collect user.xdg.state.files;
    in
    files ++ xdgConfigFiles ++ xdgCacheFiles ++ xdgDataFiles ++ xdgStateFiles;

  # Darwin evaluation targets
  darwinUser =
    if isDarwin then self.darwinConfigurations.MacBook-Pro.config.hjem.users.leporuid else null;
  darwinTargetRoot = if isDarwin then "${darwinUser.directory}/" else "/Users/leporuid/";
  normalizeDarwinTarget =
    t: if lib.hasPrefix darwinTargetRoot t then lib.removePrefix darwinTargetRoot t else t;

  darwinStandaloneFiles =
    if isDarwin then
      let
        manifest = self.hjemConfigurations.leporuid.manifest;
      in
      map (f: {
        target = normalizeDarwinTarget f.target;
        source =
          if f ? source && f.source != null then
            toString f.source
          else if f ? text && f.text != null then
            "text:${f.text}"
          else
            throw "checks.hjem-parity: standalone file '${f.target}' missing both 'source' and 'text'";
        clobber =
          f.clobber
            or (throw "checks.hjem-parity: standalone file '${f.target}' missing required 'clobber' attribute");
      }) manifest.files
    else
      [ ];

  darwinHostFiles = if isDarwin then mapHostFiles darwinUser else [ ];

  # Linux store-mode evaluation targets
  nixosUser = if isLinux then self.nixosConfigurations.nixos.config.hjem.users.leporuid else null;
  nixosVmUser =
    if isLinux then self.nixosConfigurations.nixos-vm.config.hjem.users.leporuid else null;

  nixosHostFiles = if isLinux then mapHostFiles nixosUser else [ ];
  nixosVmHostFiles = if isLinux then mapHostFiles nixosVmUser else [ ];

  normalizeSource =
    let
      cfgDir =
        if isDarwin then
          lib.removeSuffix "/" darwinUser.my.config.directory
        else if isLinux then
          lib.removeSuffix "/" nixosUser.my.config.directory
        else
          throw "checks.hjem-parity: unsupported platform '${pkgs.stdenv.hostPlatform.system}'";
    in
    s:
    let
      replaced =
        builtins.replaceStrings
          [
            "${toString ../config}/"
            "${cfgDir}/"
          ]
          [
            "<config>/"
            "<config>/"
          ]
          s;
      # Strip the 32-char Nix base32 store hash while preserving the derivation name
      # and leaving out-of-store paths intact to avoid false-positive parity churn.
      parts = builtins.split "/nix/store/[0-9a-df-np-sv-z]{32}-" replaced;
    in
    builtins.concatStringsSep "" (
      builtins.map (part: if builtins.isList part then "/nix/store/<normalized>-" else part) parts
    );

  toKey = f: "${f.target}\t${toString f.clobber}\t${normalizeSource f.source}";

  # Darwin keys
  standaloneKeys = lib.sort (a: b: a < b) (map toKey darwinStandaloneFiles);
  darwinHostKeys = lib.sort (a: b: a < b) (map toKey darwinHostFiles);
  missingInDarwinHost = lib.filter (k: !builtins.elem k darwinHostKeys) standaloneKeys;
  missingInDarwinStandalone = lib.filter (k: !builtins.elem k standaloneKeys) darwinHostKeys;

  # Host-only Git SSH signing is gated to MacBook-Pro via agenix; allow only this exact delta.
  darwinHostSigningEnabled = isDarwin && (darwinUser.my.programs.git.signing.enable or false);
  expectedMissingInDarwinHost =
    if darwinHostSigningEnabled then [ ".config/git/config\t1\t<config>/git/config" ] else [ ];
  expectedMissingInDarwinStandalone =
    if darwinHostSigningEnabled then
      [
        ".config/git/allowedSignersFile\t1\t<config>/git/allowedSignersFile"
        ".config/git/config\t1\t/nix/store/<normalized>-config-git-config"
      ]
    else
      [ ];

  # Linux keys
  nixosKeys = lib.sort (a: b: a < b) (map toKey nixosHostFiles);
  nixosVmKeys = lib.sort (a: b: a < b) (map toKey nixosVmHostFiles);
  missingInNixosVm = lib.filter (k: !builtins.elem k nixosVmKeys) nixosKeys;
  missingInNixos = lib.filter (k: !builtins.elem k nixosKeys) nixosVmKeys;
in
if isDarwin then
  assert lib.assertMsg hasStandalone
    "checks.hjem-parity: self.hjemConfigurations.leporuid is required on Darwin";
  assert lib.assertMsg hasDarwinHost
    "checks.hjem-parity: self.darwinConfigurations.MacBook-Pro is required on Darwin";
  assert lib.assertMsg
    (
      missingInDarwinHost == expectedMissingInDarwinHost
      && missingInDarwinStandalone == expectedMissingInDarwinStandalone
    )
    ''
      Hjem standalone manifest and Darwin host generation disagree!
      Missing in host: ${builtins.toJSON missingInDarwinHost}
      Missing in standalone: ${builtins.toJSON missingInDarwinStandalone}
    '';
  pkgs.runCommand "check-hjem-parity" { } ''
    touch "$out"
  ''
else if isLinux then
  assert lib.assertMsg hasNixosHost
    "checks.hjem-parity: self.nixosConfigurations.nixos is required on Linux";
  assert lib.assertMsg hasNixosVmHost
    "checks.hjem-parity: self.nixosConfigurations.nixos-vm is required on Linux";
  assert lib.assertMsg (
    !nixosUser.my.config.useOutOfStoreSymlinks
  ) "checks.hjem-parity: nixos host must evaluate in store mode (useOutOfStoreSymlinks == false)";
  assert lib.assertMsg (
    !nixosVmUser.my.config.useOutOfStoreSymlinks
  ) "checks.hjem-parity: nixos-vm host must evaluate in store mode (useOutOfStoreSymlinks == false)";
  assert lib.assertMsg (missingInNixos == [ ] && missingInNixosVm == [ ]) ''
    NixOS store-mode generation (nixos) and NixOS VM store-mode generation (nixos-vm) disagree!
    Missing in nixos: ${builtins.toJSON missingInNixos}
    Missing in nixos-vm: ${builtins.toJSON missingInNixosVm}
  '';
  pkgs.runCommand "check-hjem-parity" { } ''
    touch "$out"
  ''
else
  throw "checks.hjem-parity: unsupported platform '${pkgs.stdenv.hostPlatform.system}'"
