{
  inputs,
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib.lists) unique;
  inherit (lib.modules) mkBefore mkForce mkIf;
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
  extraTaps = [
    "aninsomniacy/homebrew-rayburst"
  ];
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
        inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.zed-nightly
      ];
      variables = {
        HOMEBREW_NO_AUTO_UPDATE = "1";
        HOMEBREW_NO_ENV_HINTS = "1";
        HOMEBREW_NO_ANALYTICS = "1";
      };
    };
    # =========================================================================
    # 3. Discord & Vencord Configuration (nixcord)
    # =========================================================================
    programs.nixcord = {
      enable = true;
      user = config.system.primaryUser;
      discord = {
        enable = true;
        vencord.enable = true;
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

        postActivation.text = ''
          rm -rf "/Applications/Nix Apps"

          ${inputs.self.lib.darwin.mkAppSyncScript {
            inherit pkgs;
            apps = [
              "${
                inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.n-m3u8dl-re
              }/Applications/M3U8DLProtocol.app"
              "${
                config.programs.nixcord.finalPackage.discord
                  or (throw "modules/darwin/applications.nix: config.programs.nixcord.finalPackage.discord is not available")
              }/Applications/Discord.app"
              "${
                inputs.self.packages.${pkgs.stdenv.hostPlatform.system}.zed-nightly
              }/Applications/Zed Nightly.app"
            ];
          }}

          userHome="${primaryUserHome}"
          if [ -d "$userHome/.config/Vencord" ] && [ ! -e "$userHome/Library/Application Support/Vencord" ]; then
            mkdir -p "$userHome/Library/Application Support"
            ln -sfn "$userHome/.config/Vencord" "$userHome/Library/Application Support/Vencord"
            chown -h "${config.system.primaryUser}" "$userHome/Library/Application Support/Vencord" 2>/dev/null || true
          fi
        '';
      };
      # =========================================================================
      # 5. Homebrew & Casks Declarative Management
      # =========================================================================
      activationScripts.homebrew.text = mkBefore ''
        set +e
      '';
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
        inherit name;
        trusted = true;
      }) (unique (extraTaps ++ builtins.attrNames config.nix-homebrew.taps));

      casks = [
        "adguard-vpn"
        "aninsomniacy/rayburst/rayburst"
        "appcleaner"
        "archaeology"
        "bettertouchtool"
        "font-maple-mono-nf"
        "font-maple-mono-nf-cn"
        "font-maple-mono-normal-nf-cn"
        "font-sf-mono"
        "font-sf-pro"
        "font-sketchybar-app-font"
        "ghostty"
        "iina"
        "keka"
        "raycast"
        "sf-symbols"
        "suspicious-package"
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
