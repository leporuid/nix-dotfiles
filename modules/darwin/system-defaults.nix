{
  inputs,
  config,
  lib,
  pkgs,
  vars,
  ...
}:
let
  inherit (lib.lists) optionals;
  inherit (lib.modules) mkForce mkIf;
  inherit (lib.options) mkEnableOption;

  cfg = config.my.darwin.system;
  primaryUser = config.system.primaryUser;
  primaryUserHome =
    let
      home = config.users.users.${primaryUser}.home or null;
    in
    assert lib.assertMsg (home != null && home != "")
      "modules/darwin/system-defaults: config.users.users.${primaryUser}.home must not be null or empty";
    home;
in
{
  imports = [
    inputs.self.darwinModules.determinate
    inputs.nix-index-database.darwinModules.nix-index
  ];

  options.my.darwin.system = {
    enable = mkEnableOption "Darwin system defaults, launchd daemons, and core settings" // {
      default = true;
    };
  };

  config = mkIf cfg.enable {
    environment = {
      # =========================================================================
      # 1. Environment, System Packages, and Local DNS Settings
      # =========================================================================
      etc = {
        "resolver/ts.net".text = ''
          nameserver 100.100.100.100
        '';
      };
      systemPackages = [
        (pkgs.writeShellApplication {
          name = "tailscale";
          text = ''
            export TAILSCALE_BE_CLI=1
            exec /Applications/Tailscale.app/Contents/MacOS/Tailscale "$@"
          '';
        })

        (pkgs.writeShellApplication {
          name = "apfs-purge";
          text = ''
            date
            exec sudo /System/Library/Filesystems/apfs.fs/Contents/Resources/apfs.util -P -minsize 0 /System/Volumes/Data
          '';
        })
      ];
      enableAllTerminfo = true;
      # Make Nushell (and other XDG-aware tools) read ~/.config instead of ~/Library/Application Support
      variables.XDG_CONFIG_HOME = "${primaryUserHome}/.config";
      # Exclude ~/.nix-profile and /nix/var/nix/profiles/default when Determinate Nix
      # is declaratively managed in /run/current-system/sw.
      profiles = mkForce (
        [
          "/etc/profiles/per-user/${config.system.primaryUser}"
          "/run/current-system/sw"
        ]
        ++ optionals (!config.determinateNix.enable) [
          "/nix/var/nix/profiles/default"
        ]
      );
      pathsToLink = [
        "/share/fish/vendor_completions.d"
        "/share/fish/vendor_functions.d"
      ];
    };
    programs = {
      # =========================================================================
      # 3. Nix Core and Determinate Installer Integration
      # =========================================================================
      nix-index-database.comma.enable = true;
      zsh = {
        promptInit = "";
        enableGlobalCompInit = false;
        enableBashCompletion = false;
      };
      fish = {
        enable = true;
        useBabelfish = true;
      };
    };
    documentation.doc.enable = false;
    nix.enable = false;
    determinateNix = {
      enable = true;

      determinateNixd = {
        authentication.additionalNetrcSources = [ config.age.secrets.flakehub.path ];
        # Disable the Native Linux Builder; this also drops `external-builders` from nix.conf.
        builder.state = "disabled";
        garbageCollector.strategy = "automatic";
      };

      customSettings = inputs.self.lib.nixSettings { inherit (vars) username; };
    };
    launchd = {
      daemons = {
        # macOS default kern.tty.ptmx_max is 511. Heavy developer/Electron tools (VS Code, Cursor, Ghostty)
        # leak PTYs over long sessions, leading to `posix_openpt: Device not configured (ENXIO)`.
        # Raise to XNU's safe upper ceiling (999).
        sysctl-ptmx = {
          # Tolerate failure: sysctl may be restricted in recovery mode or sandbox.
          script = "/usr/sbin/sysctl -w kern.tty.ptmx_max=999 || echo 'sysctl-ptmx: failed' >&2";
          serviceConfig = {
            RunAtLoad = true;
            KeepAlive = false;
          };
        };
        # Weekly automated APFS purgeable space and local snapshot reclamation
        apfs-purge = {
          serviceConfig = {
            ProgramArguments = [
              "/System/Library/Filesystems/apfs.fs/Contents/Resources/apfs.util"
              "-P"
              "-minsize"
              "0"
              "/System/Volumes/Data"
            ];
            StartCalendarInterval = [
              {
                Hour = 3;
                Minute = 0;
                Weekday = 0;
              }
            ];
          };
        };
      };
    };
    # =========================================================================
    # 4. macOS System Architecture and Native Configurations
    # =========================================================================
    system = {
      tools.darwin-uninstaller.enable = false;
      configurationRevision = inputs.self.sourceInfo.shortRev or inputs.self.dirtyShortRev or null;

      activationScripts = {
        # Session-aware settings activation without requiring user logout
        postActivation.text = ''
          _uid=$(id -u ${lib.escapeShellArg config.system.primaryUser})
          if [ -n "$_uid" ]; then
            # Tolerate failure: activateSettings is best-effort post-activation.
            launchctl asuser "$_uid" sudo --user=${lib.escapeShellArg config.system.primaryUser} -- \
              /System/Library/PrivateFrameworks/SystemAdministration.framework/Resources/activateSettings -u || echo "activateSettings: failed" >&2
          fi
        '';
      };

      defaults = {
        loginwindow.GuestEnabled = false;

        LaunchServices.LSQuarantine = false;

        finder = {
          AppleShowAllFiles = true;
          ShowPathbar = true;
          ShowStatusBar = true;
          FXDefaultSearchScope = "SCcf";
          FXPreferredViewStyle = "clmv";
          FXEnableExtensionChangeWarning = false;
          FXRemoveOldTrashItems = true;
          NewWindowTarget = "Home";
          QuitMenuItem = true;
          ShowExternalHardDrivesOnDesktop = true;
          ShowHardDrivesOnDesktop = false;
          ShowRemovableMediaOnDesktop = true;
          _FXSortFoldersFirst = true;
          _FXSortFoldersFirstOnDesktop = true;
        };

        dock = {
          autohide = true;
          autohide-delay = 0.0;
          autohide-time-modifier = 0.0;
          expose-animation-duration = 0.1;
          launchanim = false;
          mineffect = "scale";
          minimize-to-application = true;
          mru-spaces = false;
          orientation = "right";
          show-process-indicators = true;
          show-recents = false;
          showhidden = true;
          tilesize = 36;
          wvous-br-corner = 14;
        };

        menuExtraClock = {
          Show24Hour = false;
          ShowDayOfWeek = true;
        };

        trackpad = {
          Clicking = true;
          Dragging = true;
          TrackpadFourFingerHorizSwipeGesture = 2;
          TrackpadFourFingerVertSwipeGesture = 2;
          TrackpadPinch = true;
          TrackpadRotate = true;
          TrackpadThreeFingerTapGesture = 2;
        };

        screencapture = {
          disable-shadow = true;
          location = "/Volumes/SDXC/Screenshots";
          show-thumbnail = false;
          target = "clipboard";
          type = "png";
        };

        NSGlobalDomain = {
          AppleKeyboardUIMode = 3;
          ApplePressAndHoldEnabled = true;
          AppleShowAllExtensions = true;
          NSAutomaticDashSubstitutionEnabled = false;
          NSAutomaticQuoteSubstitutionEnabled = false;
          NSAutomaticSpellingCorrectionEnabled = false;
          NSAutomaticWindowAnimationsEnabled = false;
          NSNavPanelExpandedStateForSaveMode = true;
          NSWindowResizeTime = 0.001;
          NSWindowShouldDragOnGesture = true;
          InitialKeyRepeat = 15;
          KeyRepeat = 2;
          "com.apple.sound.beep.feedback" = 0;
          "com.apple.trackpad.scaling" = 3.0;
        };

        CustomUserPreferences = {
          NSGlobalDomain = {
            QLPanelAnimationDuration = 0.0;
          };
          "com.apple.AdLib" = {
            allowApplePersonalizedAdvertising = false;
          };
          "com.apple.finder" = {
            FinderSpawnTab = false;
          };
          "com.apple.symbolichotkeys" = {
            AppleSymbolicHotKeys = {
              "64".enabled = false;
              "65".enabled = false;
            };
          };
          "com.apple.desktopservices" = {
            DSDontWriteNetworkStores = true;
            DSDontWriteUSBStores = true;
          };
        };
      };
    };
  };
}
