# Pure-Nix parity check: verifies that the standalone Hjem manifest and
# Darwin host generation define identical target-to-source mappings.
{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (inputs) self;
  isDarwin = pkgs.stdenv.hostPlatform.isDarwin;

  hasStandalone = self ? hjemConfigurations.leporuid;
  hasDarwinHost = self ? darwinConfigurations.MacBook-Pro;

  user = if isDarwin then self.darwinConfigurations.MacBook-Pro.config.hjem.users.leporuid else null;

  userDirectory = if isDarwin then user.directory else "/Users/leporuid";
  targetRoot = "${userDirectory}/";
  normalizeTarget = t: if lib.hasPrefix targetRoot t then lib.removePrefix targetRoot t else t;

  # Both evaluate on aarch64-darwin
  standaloneFiles =
    if isDarwin then
      let
        manifest = self.hjemConfigurations.leporuid.manifest;
      in
      map (f: {
        target = normalizeTarget f.target;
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

  hostFiles =
    if isDarwin then
      let
        mapFiles =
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

        files = mapFiles user.files;
        xdgConfigFiles = mapFiles user.xdg.config.files;
        xdgCacheFiles = mapFiles user.xdg.cache.files;
        xdgDataFiles = mapFiles user.xdg.data.files;
        xdgStateFiles = mapFiles user.xdg.state.files;
      in
      files ++ xdgConfigFiles ++ xdgCacheFiles ++ xdgDataFiles ++ xdgStateFiles
    else
      [ ];

  normalizeSource =
    let
      cfgDir =
        if isDarwin then
          lib.removeSuffix "/" user.my.config.directory
        else
          "/Users/leporuid/Developer/nix-dotfiles/config";
    in
    s:
    builtins.replaceStrings
      [
        "${toString ../config}/"
        "${cfgDir}/"
      ]
      [
        "config:/"
        "config:/"
      ]
      s;

  toKey = f: "${f.target}\t${toString f.clobber}\t${normalizeSource f.source}";
  standaloneKeys = lib.sort (a: b: a < b) (map toKey standaloneFiles);
  hostKeys = lib.sort (a: b: a < b) (map toKey hostFiles);

  missingInHost = lib.filter (k: !builtins.elem k hostKeys) standaloneKeys;
  missingInStandalone = lib.filter (k: !builtins.elem k standaloneKeys) hostKeys;
in
if isDarwin then
  assert lib.assertMsg hasStandalone
    "checks.hjem-parity: self.hjemConfigurations.leporuid is required on Darwin";
  assert lib.assertMsg hasDarwinHost
    "checks.hjem-parity: self.darwinConfigurations.MacBook-Pro is required on Darwin";
  assert lib.assertMsg (missingInHost == [ ] && missingInStandalone == [ ]) ''
    Hjem standalone manifest and Darwin host generation disagree!
    Missing in host: ${builtins.toJSON missingInHost}
    Missing in standalone: ${builtins.toJSON missingInStandalone}
  '';
  pkgs.runCommand "check-hjem-parity" { } ''
    touch "$out"
  ''
else
  pkgs.runCommand "check-hjem-parity-skipped" { } ''
    touch "$out"
  ''
