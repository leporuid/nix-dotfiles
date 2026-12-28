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

  system.activationScripts.postActivation.text = lib.mkAfter ''
    ${pkgs.writers.writePython3 "sync-codex-muse2api" { } ''
      import pathlib
      import re

      codex_dir = pathlib.Path("${vars.homeDirectory}/.codex")
      codex_dir.mkdir(parents=True, exist_ok=True)
      cfg_path = codex_dir / "config.toml"
      text = cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else ""

      for sec in ("model_providers.muse2api", "profiles.muse"):
          text = re.sub(
              rf"(?ms)^\[{re.escape(sec)}\]\n.*?(?=^\[|\Z)",
              "",
              text,
          )

      block = (
          "\n[model_providers.muse2api]\n"
          "name = \"Muse2API (Tailscale)\"\n"
          "base_url = \"http://100.64.1.99:18610/v1\"\n"
          "env_key = \"MUSE2API_API_KEY\"\n"
          "wire_api = \"chat\"\n"
          "\n[profiles.muse]\n"
          "model_provider = \"muse2api\"\n"
          "model = \"muse-spark\"\n"
      )

      cfg_path.write_text(text.rstrip() + "\n" + block, encoding="utf-8")
    ''}
    chown -R ${vars.username}:staff "${vars.homeDirectory}/.codex"
  '';
}
