{
  inputs,
  config,
  lib,
  pkgs,
  perSystem,
  ...
}:
let
  isDarwin = pkgs.stdenv.hostPlatform.isDarwin;
in
{
  # 1. Modular feature imports in moni-dz style
  imports = [
    inputs.self.hjemModules.aggregate
    ../../config/nvim/plugins.nix
  ];
  my = {
    # 2. Enable domain modules
    themes.enable = true;
    programs = {
      agents.enable = true;
      atuin.enable = true;
      direnv.enable = true;
      fish.enable = true;
      ghostty.enable = true;
      git.enable = true;
      helix.enable = true;
      jujutsu.enable = true;
      neovim.enable = true;
      nushell.enable = true;
      rex.enable = true;
      starship.enable = true;
      tmux.enable = true;
      zellij.enable = true;
      zsh.enable = true;
    };
    # 4. Declarative configuration synthesis engine (my-config)
    config = {
      directory = "${config.directory}/Developer/nix-dotfiles/config";
      storeDirectory = ../../config;
      useOutOfStoreSymlinks = isDarwin;
      source = {
        ".config/mise" = "mise";
        ".config/gallery-dl" = "gallery-dl";
        ".npmrc" = "npm/npmrc";
      }
      // lib.optionalAttrs isDarwin {
        # macOS GUI & Utilities
        ".config/foot" = "foot";
        ".config/kitty" = "kitty";
        ".config/zed" = "zed";
        ".config/unifiedql" = "unifiedql";
      };
    };
  };
  files = lib.optionalAttrs isDarwin {
    # Copilot for Xcode rewrites its MCP config at runtime, so copy a writable file.
    ".config/github-copilot/xcode/mcp.json" = {
      type = "copy";
      permissions = "0644";
      clobber = true;
      source = ../../config/github-copilot/xcode/mcp.json;
    };
    ".config/btt/Default.bttpreset".source =
      "${config.directory}/Library/Mobile Documents/com~apple~CloudDocs/Default.bttpreset";
  };
  # 5. Core developer tools & productivity utilities
  packages =
    (with pkgs; [
      # Editors
      vim

      # Modern CLI & search (ripgrep, eza, fzf are provided via modules/hjem/fish.nix)
      fd
      zoxide
      tree
      jq
      curl
      wget

      # Build tools, languages & dev environments
      just
      mise
      bun
      uv
      gum
      tealdeer

      # Nix & formatting tools (nil + nixd run side by side in helix)
      nil
      nixd
      nixfmt
      nix-output-monitor
      taplo
      ast-grep
      # Scheme formatter used by helix (config/helix/languages.toml); the
      # redundant custom packages/schemat.nix was removed in favor of nixpkgs.
      schemat

      # Lightweight language servers & formatters wired in config/helix/languages.toml
      # (heavy JVM ltex-ls, deno, steel-language-server, and rust-analyzer
      # are intentionally not provisioned globally; use project-local devshells)
      ty
      ruff
      vtsls
      marksman
      gopls
      # gotools provides goimports, the helix Go formatter
      gotools

      # Fonts
      nerd-fonts.roboto-mono

      # Custom / specialized derivations from flake
      perSystem.self.has-ancestor
      # ccase is identical in nixpkgs (0.5.1, same commit); use it directly.
      ccase
      perSystem.self.ktoolbox

      # Media & network tools
      tdl
    ])
    ++ lib.optionals isDarwin [
      pkgs.ffmpeg
      pkgs.gnused
      pkgs.mas
      pkgs.oci-cli
      pkgs.qpdf
      pkgs.xcodegen
      perSystem.self.age-plugin-se
      perSystem.self.agx
      perSystem.self.gallery-dl
      perSystem.self.geminidock
      perSystem.self.kumono
      # megabasterd is identical in nixpkgs (8.61, same src hash); use it directly.
      pkgs.megabasterd
      perSystem.self.mole-cleaner
      perSystem.self.oci-import-image
      perSystem.self.onemin-mcp
      perSystem.self.studio-relay-mcp
      perSystem.self.unxip
      perSystem.self.yt-dlp
    ];
  # 6. Session environment variables (POSIX script via Hjem environment.loadEnv)
  environment.sessionVariables = {
    NIX_CONFIG_REV = inputs.self.rev or inputs.self.dirtyRev or "dirty";
    NIX_CONFIG_DIR = config.my.config.directory;
    NIX_CONFIG_LAST_MODIFIED = builtins.toString (inputs.self.lastModified or 0);
  }
  // lib.optionalAttrs isDarwin {
    FISH_GREETING_CHECK_SUDO_TOUCHID = "1";
    SWIFTLY_HOME_DIR = "${config.directory}/.swiftly";
    SWIFTLY_BIN_DIR = "${config.directory}/.swiftly/bin";
    SWIFTLY_TOOLCHAINS_DIR = "${config.directory}/Library/Developer/Toolchains";
  };
}
