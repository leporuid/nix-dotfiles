{
  inputs,
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib.modules)
    mkAfter
    mkBefore
    mkForce
    mkIf
    mkMerge
    mkOrder
    ;
  inherit (lib.options) mkEnableOption;

  cfg = config.my.darwin.applications;
  primaryUser = config.system.primaryUser;
  primaryUserHome =
    let
      home = config.users.users.${primaryUser}.home or null;
    in
    assert lib.assertMsg (
      home != null && home != ""
    ) "modules/darwin/applications: config.users.users.${primaryUser}.home must not be null or empty";
    home;
  caskNames = map (c: if builtins.isString c then c else c.name) config.homebrew.casks;
  brewNames = map (b: if builtins.isString b then b else b.name) config.homebrew.brews;
in
{
  imports = [
    inputs.nix-homebrew.darwinModules.nix-homebrew
    inputs.nixcord.darwinModules.nixcord
  ];

  options.my.darwin.applications = {
    enable = mkEnableOption "Darwin applications, nixcord, and Homebrew management" // {
      default = true;
    };
  };

  config = mkIf cfg.enable {
    environment = {
      # =========================================================================
      # 1. System Packages & Applications
      # =========================================================================
      systemPackages = [
        inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.n-m3u8dl-re
        pkgs.iina
        pkgs.keka
        # inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.zed-nightly  # Decoupled from systemPackages
      ];
      variables = {
        HOMEBREW_NO_AUTO_UPDATE = "1";
        HOMEBREW_NO_ENV_HINTS = "1";
        HOMEBREW_NO_ANALYTICS = "1";
      };
    };

    fonts.packages = [
      pkgs.maple-mono.NF-unhinted
      inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.maple-mono-nf-tc
      inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.maple-mono-nf-cn
      pkgs.maple-mono.truetype
      pkgs.sketchybar-app-font
    ];
    # =========================================================================
    # 3. Discord & Vencord Configuration (nixcord)
    # =========================================================================
    programs.nixcord = {
      enable = true;
      user = config.system.primaryUser;
      discord.electron = {
        enable = true;
        clientMod = "vencord";
      };

      config = {
        useQuickCss = true;
        themeLinks = [
          "https://catppuccin.github.io/discord/dist/catppuccin-mocha.theme.css"
        ];
        plugins = {
          alwaysTrust.enable = true;
          betterFolders.enable = true;
          betterSettings.enable = true;
          callTimer.enable = true;
          copyUserUrls.enable = true;
          directFileDownload.enable = true;
          experiments.enable = true;
          fakeNitro.enable = true;
          messageLogger.enable = true;
          openInApp.enable = true;
          pictureInPicture.enable = true;
          previewMessage.enable = true;
          relationshipNotifier.enable = true;
          translate.enable = true;
          volumeBooster.enable = true;
        };
      };
    };
    system = {
      # =========================================================================
      # 4. Application Trampolines & Native Clones (Activation Scripts)
      # =========================================================================
      activationScripts = {
        applications.text = mkForce "";

        # Run app sync after Determinate (mkBefore) and before muse-bridge/system-defaults (mkAfter).
        postActivation.text = mkOrder 1000 ''
          rm -rf "/Applications/Nix Apps"

          ${inputs.self.lib.darwin.mkAppSyncScript {
            inherit pkgs;
            apps = [
              "${
                inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.n-m3u8dl-re
              }/Applications/M3U8DLProtocol.app"
              "${config.programs.nixcord.finalPackage.discord}/Applications/Discord.app"
              "${pkgs.iina}/Applications/IINA.app"
              "${pkgs.keka}/Applications/Keka.app"
              # Zed Nightly omitted
            ];
          }}

          userHome="${primaryUserHome}"
          if [ -d "$userHome/.config/Vencord" ] && [ ! -e "$userHome/Library/Application Support/Vencord" ]; then
            mkdir -p "$userHome/Library/Application Support"
            ln -sfn "$userHome/.config/Vencord" "$userHome/Library/Application Support/Vencord"
            # Tolerate failure: ownership change is cosmetic for Vencord symlink.
            chown -h "${config.system.primaryUser}" "$userHome/Library/Application Support/Vencord" || echo "vencord chown: failed" >&2
          fi
        '';

        # =======================================================================
        # 5. Homebrew & Casks Declarative Management
        # =======================================================================
        # Keep set +e / per-cask tolerance and summarize any failed casks/brews at the end.
        homebrew.text = mkMerge [
          (mkBefore ''
            set +e
            _hb_failures=0
            trap '_hb_failures=$((_hb_failures + 1))' ERR
          '')
          (mkAfter ''
            trap - ERR
            if [ "$_hb_failures" -gt 0 ]; then
              _hb_missing_casks=()
              _hb_missing_brews=()
              _brew_bin=""
              for _cand in /opt/homebrew/bin/brew /usr/local/bin/brew; do
                if [ -x "$_cand" ]; then
                  _brew_bin="$_cand"
                  break
                fi
              done
              if [ -z "$_brew_bin" ] && command -v brew >/dev/null 2>&1; then
                _brew_bin="$(command -v brew)"
              fi
              if [ -n "$_brew_bin" ]; then
                _hb_installed_casks="$("$_brew_bin" list --cask 2>/dev/null || true)"
                for _cask in ${lib.escapeShellArgs caskNames}; do
                  _token="''${_cask##*/}"
                  if ! printf '%s\n' "$_hb_installed_casks" | grep -Fxq "$_token"; then
                    _hb_missing_casks+=("$_cask")
                  fi
                done
                _hb_installed_brews="$("$_brew_bin" list --formula 2>/dev/null || true)"
                for _brew in ${lib.escapeShellArgs brewNames}; do
                  _token="''${_brew##*/}"
                  if ! printf '%s\n' "$_hb_installed_brews" | grep -Fxq "$_token"; then
                    _hb_missing_brews+=("$_brew")
                  fi
                done
              fi
              echo "homebrew activation warning: $_hb_failures command(s) failed (tolerated)" >&2
              if [ "''${#_hb_missing_casks[@]}" -gt 0 ]; then
                echo "homebrew failed/missing casks: ''${_hb_missing_casks[*]}" >&2
              fi
              if [ "''${#_hb_missing_brews[@]}" -gt 0 ]; then
                echo "homebrew failed/missing brews: ''${_hb_missing_brews[*]}" >&2
              fi
            fi
          '')
        ];
      };
    };
    homebrew = {
      enable = true;
      global.brewfile = true;

      onActivation = {
        autoUpdate = false;
        upgrade = false;
        cleanup = "none";
        extraFlags = [
          "--quiet"
        ];
      };

      taps = map (name: {
        name = lib.replaceStrings [ "/homebrew-" ] [ "/" ] name;
        trusted = true;
      }) (builtins.attrNames config.nix-homebrew.taps);

      casks = [
        "adguard-vpn"
        "aninsomniacy/rayburst/rayburst"
        "appcleaner"
        "bettertouchtool"
        "font-sf-mono"
        "font-sf-pro"
        "ghostty@tip"
        "google-gemini"
        "raycast"
        "tailscale-app"
        "zen"
      ];
    };
    nix-homebrew = {
      enable = true;
      user = config.system.primaryUser;
      autoMigrate = true;
      mutableTaps = true;
      enableFishIntegration = false;
      enableZshIntegration = false;
      enableBashIntegration = false;
      taps = {
        "aninsomniacy/homebrew-rayburst" = inputs.homebrew-rayburst;
      };
    };
  };
}
