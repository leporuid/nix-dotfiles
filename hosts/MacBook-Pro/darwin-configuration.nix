{
  inputs,
  lib,
  pkgs,
  vars,
  ...
}:
assert lib.assertMsg (inputs ? nix-secrets) "hosts/MacBook-Pro: inputs.nix-secrets is required";
{
  imports = [
    inputs.self.darwinModules.aggregate
  ];
  networking = {
    hostName = "MacBook-Pro";
    computerName = "🐰MacBook Pro";
    localHostName = "MacBook-Pro";
    knownNetworkServices = [
      "Wi-Fi"
      "Thunderbolt Bridge"
    ];
  };
  nixpkgs = {
    hostPlatform = "aarch64-darwin";
    config.allowUnfree = true;
  };
  system = {
    primaryUser = vars.username;
    stateVersion = 6;
  };
  users.users.${vars.username} = {
    home = vars.homeDirectory;
    openssh.authorizedKeys.keyFiles = vars.sshKeyFiles;
    # Use zsh as the login shell by design; interactive sessions hand off to fish via .zshrc.
    shell = pkgs.zsh;
  };
  my.darwin = {
    git-signing.enable = true;
    muse-bridge.enable = true;
    muse-ssh.enable = true;
  };
  hjem.users.${vars.username}.my.programs.git.signing.enable = true;
  services.openssh.enable = true;
  # Use a dedicated builder SSH key instead of the host SSH key.
  determinateNix.customSettings.builders = "ssh-ng://${vars.username}@nixos aarch64-linux /etc/nix/builder_ed25519 4 1 big-parallel,benchmark -";
  programs.ssh.knownHosts = {
    nixos.publicKeyFile = "${inputs.nix-secrets}/keys/nixos-system.pub";
  };
  security = {
    pam = {
      services = {
        sudo_local = {
          touchIdAuth = true;
          reattach = true;
        };
      };
    };
  };
}
