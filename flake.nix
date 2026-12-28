{
  description = "Sharing Hjem and Hjem-Rum modules between NixOS and Darwin with red-tape";

  nixConfig = {
    extra-substituters = [
      "https://cache.numtide.com"
      "https://nix-community.cachix.org"
      "https://crane.cachix.org"
      "https://zed.cachix.org"
    ];
    extra-trusted-public-keys = [
      "niks3.numtide.com-1:DTx8wZduET09hRmMtKdQDxNNthLQETkc/yaX7M4qK0g="
      "nix-community.cachix.org-1:mB9FSh9qf2dCimDSUo8Zy7bkq5CX+/rkCWyvRCYg3Fs="
      "crane.cachix.org-1:8Scfpmn9w+hGdXH/Q9tTLiYAE/2dnJYRJP7kl80GuRk="
      "zed.cachix.org-1:/pHQ6dpMsAZk2DiP4WCL0p9YDNKWj2Q5FL20bNmw1cU="
    ];
  };

  inputs = {
    red-tape.url = "github:leporuid/red-tape";
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    determinate = {
      # Share dev tooling without overriding nixpkgs so Determinate's prebuilt cache stays valid
      url = "https://flakehub.com/f/DeterminateSystems/determinate/3";
      inputs = {
        nix.inputs.git-hooks-nix.follows = "git-hooks";
      };
    };

    flake-schemas.url = "github:DeterminateSystems/flake-schemas";

    hjem = {
      # Hjem: lightweight $HOME manager alternative to Home Manager
      url = "github:feel-co/hjem";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    hjem-rum = {
      # Hjem-Rum: Home Manager-like module collection built on top of Hjem
      url = "github:snugnug/hjem-rum";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        hjem.follows = "hjem";
      };
    };
    nix-darwin = {
      url = "github:nix-darwin/nix-darwin/master";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    llm-agents = {
      url = "github:numtide/llm-agents.nix";
    };

    nix-homebrew.url = "github:zhaofengli-wip/nix-homebrew";
    # Shared uv2nix toolchain for external Python CLIs (e.g. muse-cli) and forks (e.g. ktoolbox)

    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        pyproject-nix.follows = "pyproject-nix";
      };
    };

    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        pyproject-nix.follows = "pyproject-nix";
        uv2nix.follows = "uv2nix";
      };
    };

    muse-cli = {
      url = "github:nikships/muse-cli";
      flake = false;
    };

    oh-my-hermes = {
      url = "github:rlaope/oh-my-hermes";
      flake = false;
    };

    muse2api = {
      url = "github:czg86389-hub/muse2api";
      flake = false;
    };

    ktoolbox = {
      url = "github:leporuid/KToolBox/uv2nix";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        pyproject-nix.follows = "pyproject-nix";
        uv2nix.follows = "uv2nix";
        pyproject-build-systems.follows = "pyproject-build-systems";
      };
    };

    direnv-instant = {
      url = "github:Mic92/direnv-instant";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    nix-index-database = {
      url = "github:nix-community/nix-index-database";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    homebrew-rayburst = {
      url = "github:AnInsomniacy/homebrew-rayburst";
      flake = false;
    };
    gallery-ai = {
      url = "github:CrimsonGlory/gallery-ai";
      flake = false;
    };
    yt-ai = {
      url = "github:CrimsonGlory/yt-ai";
      flake = false;
    };
    agenix = {
      url = "github:ryantm/agenix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    disko = {
      url = "github:nix-community/disko";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    nixcord = {
      url = "github:4evy/nixcord";
      inputs = {
        # These frameworks are only used by upstream module checks
        home-manager.follows = "";
        nix-darwin.follows = "";
        nixpkgs.follows = "nixpkgs";
        nixpkgs-ci.follows = "nixpkgs";
        nixpkgs-packages.follows = "nixpkgs";
        treefmt-nix.follows = "treefmt";
      };
    };
    treefmt = {
      url = "github:numtide/treefmt-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    git-hooks = {
      url = "github:cachix/git-hooks.nix";
      inputs = {
        nixpkgs.follows = "nixpkgs";
        flake-compat.follows = "";
      };
    };
    ghostty-cursor-shaders = {
      url = "github:sahaj-b/ghostty-cursor-shaders";
      flake = false;
    };

    vpn-pack = {
      url = "github:eds-ch/vpn-pack/v1.6.4";
      flake = false;
    };

    nix-secrets.url = "git+ssh://git@github.com/leporuid/nix-secrets.git";
  };

  # Load red-tape via mkFlake
  outputs =
    { self, ... }@inputs:
    let
      overlays = import ./overlays { inherit inputs; };
    in
    inputs.red-tape.mkFlake {
      inherit inputs overlays self;
      src = ./.;
      modules = [
        inputs.red-tape.modules.redTape.darwin
        inputs.red-tape.modules.redTape.hjem
      ];
      systems = [
        "aarch64-darwin"
        "aarch64-linux"
        "x86_64-linux"
      ];
      flake = {
        overlays.default = inputs.nixpkgs.lib.composeManyExtensions overlays;
        schemas = inputs.flake-schemas.schemas // inputs.red-tape.hjemSchemas;
      };
    };
}
