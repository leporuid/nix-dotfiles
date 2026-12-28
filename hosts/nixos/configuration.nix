# Self-contained native NixOS configuration for Oracle Cloud ARM A1 (nixos).
{
  inputs,
  config,
  lib,
  pkgs,
  flake,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "hosts/nixos: inputs.nix-secrets is required";
let
  inherit (inputs) nix-secrets;
in
{
  imports = [
    ./hardware-configuration.nix
    ./disk-config.nix

    inputs.agenix.nixosModules.default
    inputs.disko.nixosModules.disko
    inputs.determinate.nixosModules.default
    flake.nixosModules.aggregate
    "${inputs.nixpkgs}/nixos/modules/virtualisation/oci-image.nix"
  ];
  hardware.facter.reportPath = lib.mkIf (builtins.pathExists ./facter.json) ./facter.json;
  oci.efi = true;
  boot = {
    loader = {
      systemd-boot = {
        enable = true;
        configurationLimit = 10;
        editor = false;
      };

      efi = {
        canTouchEfiVariables = false;
        efiSysMountPoint = "/boot";
      };
    };

    kernel.sysctl = {
      "net.ipv4.ip_unprivileged_port_start" = 80;
      "net.core.default_qdisc" = "fq";
      "net.ipv4.tcp_congestion_control" = "bbr";
      "net.core.devconf_inherit_init_net" = 1;
      "net.ipv4.conf.all.forwarding" = true;
      "net.ipv4.conf.all.route_localnet" = lib.mkDefault 1;
      "net.ipv6.conf.all.forwarding" = lib.mkDefault 1;
      "net.core.rmem_default" = 2097152;
      "net.core.rmem_max" = 16777216;
    };

    tmp.cleanOnBoot = true;

    initrd.systemd.contents."/etc/terminfo/l/linux".source = lib.mkForce (
      pkgs.runCommand "initrd-terminfo-linux" { } ''
        if [ -f "${pkgs.ncurses}/share/terminfo/l/linux" ]; then
          cp "${pkgs.ncurses}/share/terminfo/l/linux" "$out"
        else
          cp ${pkgs.ncurses}/share/terminfo/l*case*hack*/linux "$out"
        fi
      ''
    );
  };
  fileSystems = {
    "/".device = lib.mkForce "/dev/disk/by-label/nixos";

    "/boot" = {
      device = lib.mkForce "/dev/disk/by-label/ESP";
      options = [ "umask=0077" ];
    };
  };
  systemd = {
    targets.multi-user.enable = true;

    services = {
      "serial-getty@ttyAMA0".enable = false;

      tailscaled = {
        serviceConfig = {
          Restart = lib.mkForce "always";
          RestartSec = "5s";
        };
        startLimitIntervalSec = 0;
      };

      tailscale-ethtool = {
        description = "Configure UDP GRO forwarding for Tailscale";
        after = [ "network-online.target" ];
        wants = [ "network-online.target" ];
        wantedBy = [ "multi-user.target" ];

        path = [
          pkgs.iproute2
          pkgs.ethtool
          pkgs.gawk
        ];

        serviceConfig = {
          Type = "oneshot";
          RemainAfterExit = true;
          Restart = "on-failure";
          RestartSec = "5s";
        };

        script = ''
          set -euo pipefail
          IFACE="$(ip -o -4 route show default | awk '{for (i = 1; i <= NF; i++) if ($i == "dev") { print $(i + 1); exit }}')"
          if [ -z "$IFACE" ]; then
            echo "tailscale-ethtool: default network interface not found" >&2
            exit 1
          fi
          ethtool -K "$IFACE" rx-udp-gro-forwarding on rx-gro-list off
        '';
      };

      iroh-ssh = {
        description = "Iroh P2P SSH Server";
        after = [
          "network-online.target"
          "sshd.service"
        ];
        wants = [ "network-online.target" ];
        wantedBy = [ "multi-user.target" ];

        serviceConfig = {
          ExecStart = "${pkgs.iroh-ssh}/bin/iroh-ssh server --persist --key-dir /var/lib/iroh-ssh";
          Restart = "always";
          RestartSec = "10s";
          StateDirectory = "iroh-ssh";
          WorkingDirectory = "/var/lib/iroh-ssh";
          PrivateTmp = true;
          NoNewPrivileges = true;
          ProtectHome = true;
          ProtectSystem = "strict";
          ProtectKernelTunables = true;
          ProtectKernelModules = true;
          ProtectControlGroups = true;
        };
      };
    };

    oomd.enable = true;

    network = {
      enable = true;
      wait-online.anyInterface = true;

      networks."10-eth" = {
        matchConfig = {
          Name = "ens*";
          Type = "ether";
        };

        networkConfig = {
          DHCP = "yes";
          IPv6AcceptRA = true;
        };

        linkConfig.MTUBytes = "9000";
      };
    };
  };
  zramSwap = {
    enable = true;
    algorithm = "zstd";
    memoryPercent = 50;
  };
  networking = {
    hostName = "nixos";
    useNetworkd = true;
    useDHCP = true;
    iproute2.enable = true;
    nftables.enable = true;

    firewall = {
      enable = true;
      checkReversePath = "loose";

      allowedTCPPorts = [ 22 ];
      trustedInterfaces = [ "tailscale0" ];
    };
  };
  services = {
    tailscale = {
      enable = true;
      openFirewall = true;
      useRoutingFeatures = "both";
      authKeyFile = config.age.secrets.tailscale-oracle.path;
      authKeyParameters.preauthorized = true;

      extraUpFlags = [
        "--reset"
        "--advertise-exit-node"
        "--accept-routes"
        "--accept-dns=false"
        "--ssh"
        "--advertise-tags=tag:all"
      ];

      extraSetFlags = [
        "--advertise-exit-node"
        "--accept-routes"
        "--accept-dns=false"
        "--ssh"
      ];
    };

    timesyncd = {
      enable = lib.mkForce true;
      servers = [ "169.254.169.254" ];
      fallbackServers = [ "pool.ntp.org" ];
    };

    resolved = {
      enable = true;

      settings.Resolve = {
        DNSSEC = "false";
        Domains = [ "~." ];
        FallbackDNS = [
          "1.1.1.1"
          "8.8.8.8"
        ];
      };
    };

    vnstat.enable = true;

    openssh = {
      enable = true;

      settings = {
        PasswordAuthentication = false;
        KbdInteractiveAuthentication = false;
        PermitRootLogin = "no";
        ClientAliveInterval = 60;
        ClientAliveCountMax = 3;
        X11Forwarding = false;

        AcceptEnv = [
          "COLORTERM"
          "TERM_PROGRAM"
          "TERM_PROGRAM_VERSION"
        ];
      };
    };

    fail2ban = {
      enable = true;
      maxretry = 5;
      bantime = "1h";
      bantime-increment.enable = true;
      ignoreIP = [ "100.0.0.0/8" ];
    };

    journald.settings.Journal = {
      SystemMaxUse = "500M";
      MaxRetentionSec = "2week";
    };

    getty.autologinUser = null;

    fstrim = {
      enable = true;
      interval = "weekly";
    };
  };
  age = {
    identityPaths = [
      "/etc/ssh/ssh_host_ed25519_key"
    ];

    secrets.tailscale-oracle = {
      file = "${nix-secrets}/hosts/nixos/tailscale-oracle.age";
      owner = "root";
      group = "root";
      mode = "0400";
    };
  };
  security = {
    sudo = {
      wheelNeedsPassword = false;

      extraConfig = ''
        Defaults env_keep += "SSH_AUTH_SOCK"
      '';
    };
  };
  programs = {
    ssh.knownHosts = {
      "github.com".publicKey =
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5A9WykxjBQj48tkmV";
    };

    bash = {
      completion.enable = true;

      # Source the Hjem session variables before any `exec nu` handoff so Nushell inherits them.
      loginShellInit = ''
        if [ -r "$HOME/.local/state/hjem/session-vars.sh" ]; then
          . "$HOME/.local/state/hjem/session-vars.sh"
        fi
      '';

      interactiveShellInit = ''
        if [ -r "$HOME/.local/state/hjem/session-vars.sh" ]; then
          . "$HOME/.local/state/hjem/session-vars.sh"
        fi

        export HISTFILE="$HOME/.local/share/bash/.bash_history"
        export HISTSIZE=10000
        export HISTFILESIZE=20000
        export HISTCONTROL="ignoreboth:erasedups"

        shopt -s histappend
        shopt -s cmdhist
        shopt -s lithist

        add_to_path() {
          case ":$PATH:" in
            *":$1:"*)
              ;;
            *)
              PATH="$1:$PATH"
              ;;
          esac
        }

        add_to_path "$HOME/.local/bin"
        export PATH

        if [[ $(${pkgs.procps}/bin/ps --no-header --pid=$PPID --format=comm) != "nu" &&
          -z ''${BASH_EXECUTION_STRING:-} ]] && tty -s; then
          if command -v nu >/dev/null 2>&1; then
            if shopt -q login_shell; then
              LOGIN_OPTION="--login"
            else
              LOGIN_OPTION=""
            fi

            exec "${pkgs.nushell}/bin/nu" $LOGIN_OPTION
          fi
        fi
      '';
    };

    fish = {
      enable = true;
      useBabelfish = true;

      interactiveShellInit = ''
        if test "$TERM" = "dumb"
          function fish_prompt
            echo "\$ "
          end

          function fish_right_prompt; end
          function fish_greeting; end
          function fish_title; end
        end
      '';
    };
  };
  time.timeZone = vars.timezone;
  i18n.defaultLocale = vars.locale;
  users = {
    mutableUsers = false;
    defaultUserShell = pkgs.bashInteractive;

    users = {
      root = {
        hashedPassword = "!";
        openssh.authorizedKeys.keyFiles = vars.sshKeyFiles;
      };

      ${vars.username} = {
        isNormalUser = true;
        shell = pkgs.bashInteractive;
        extraGroups = [ "wheel" ];
        hashedPassword = "!";
        openssh.authorizedKeys.keyFiles = vars.sshKeyFiles;
      };
    };
  };
  environment = {
    etc = {
      nixos.source = flake;

      configuration-revision.text = flake.rev or flake.dirtyRev or "dirty";

      "determinate/config.json".text = builtins.toJSON {
        garbageCollector.strategy = "automatic";
      };

      shells.text = lib.mkForce ''
        /bin/sh
        /run/current-system/sw/bin/sh
        /run/current-system/sw/bin/bash
        /run/current-system/sw/bin/fish
        /run/current-system/sw/bin/nu
      '';
    };

    systemPackages = [
      pkgs.age
      pkgs.rage

      (
        (inputs.agenix.packages.${pkgs.stdenv.hostPlatform.system}.default.override {
          ageBin = "${pkgs.rage}/bin/rage";
        }).overrideAttrs
          (_: {
            doCheck = false;
            doInstallCheck = false;
          })
      )

      pkgs.ethtool
      pkgs.lsof
      pkgs.inetutils
      pkgs.dig
      pkgs.traceroute
      pkgs.tcpdump
      pkgs.bashInteractive
      pkgs.fish
      pkgs.nushell
      pkgs.iroh-ssh
      pkgs.nixos-facter
      pkgs.git
      pkgs.ghostty.terminfo
      pkgs.curl
      pkgs.wget
      pkgs.yq-go
      pkgs.htop
      pkgs.btop
      pkgs.mosh
      pkgs.vim
    ];
  };
  system = {
    # Disabled because flake evaluation requires SSH access to private nix-secrets,
    # which fails during unattended 04:20 systemd runs.
    autoUpgrade = {
      enable = false;
      flake = "github:leporuid/nix-dotfiles";
      dates = "04:20";
      randomizedDelaySec = "45min";
      allowReboot = true;
      operation = "switch";
    };

    stateVersion = "25.05";
  };
  my = {
    nixos = {
      muse.enable = true;
      muse2api = {
        enable = true;
        host = "100.64.1.99";
      };
    };
  };
  determinate.enable = true;
  nix = {
    settings = flake.lib.nixSettings {
      inherit (vars) username;
    };

    optimise.automatic = true;
    channel.enable = false;
    nixPath = [ ];

    registry = {
      nixpkgs.flake = inputs.nixpkgs;
      self.flake = flake;
    };
  };
  documentation.man.cache.enable = false;
  nixpkgs.hostPlatform = lib.mkDefault "aarch64-linux";
  # Safe local VM testing overrides (keeps production Oracle config untouched)
  virtualisation.vmVariant = {
    virtualisation = {
      memorySize = 4096;
      cores = 4;
    };

    users.users = lib.mapAttrs (_: _: {
      initialPassword = lib.mkForce "test";
      password = lib.mkForce null;
      hashedPassword = lib.mkForce null;
      hashedPasswordFile = lib.mkForce null;
      initialHashedPassword = lib.mkForce null;
    }) (lib.filterAttrs (_: user: user.isNormalUser) config.users.users);

    age.secrets = lib.mapAttrs (_: _: { enable = lib.mkForce false; }) config.age.secrets;
    services.tailscale.enable = lib.mkForce false;
    systemd.services.tailscale-ethtool.enable = lib.mkForce false;
    my.nixos.muse2api.enable = lib.mkForce false;
  };
}
