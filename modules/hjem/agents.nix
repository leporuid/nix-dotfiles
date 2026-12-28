{
  config,
  lib,
  pkgs,
  perSystem,
  ...
}:
let
  inherit (lib.modules) mkIf;
  inherit (lib.options) mkEnableOption;

  cfg = config.my.programs.agents;
  credentialGuard = import ../../lib/credential-guard.nix { inherit pkgs; };

  skillEntries = builtins.attrNames (builtins.readDir ../../config/llms/skills);
  mkSkillLinks =
    prefix:
    lib.listToAttrs (
      map (name: {
        name = "${prefix}/${name}";
        value = "llms/skills/${name}";
      }) skillEntries
    );
in
{
  options.my.programs.agents = {
    enable = mkEnableOption "AI coding agents, skills, and instruction links via Hjem";
  };

  config = mkIf cfg.enable {
    packages = [
      credentialGuard.askpass
      (credentialGuard.wrapPackage perSystem.llm-agents.copilot-cli)
      perSystem.llm-agents.copilot-language-server
      (credentialGuard.wrapPackage perSystem.llm-agents.antigravity-cli)
      (credentialGuard.wrapMuse2Api (credentialGuard.wrapPackage perSystem.llm-agents.hermes-agent))
      (credentialGuard.wrapMuse2Api (credentialGuard.wrapPackage perSystem.self.oh-my-hermes))
      (credentialGuard.wrapPackage perSystem.self.muse-cli)
    ];

    my.config.source = {
      ".claude/CLAUDE.md" = "llms/GLOBAL_AGENTS.md";
      ".codex/AGENTS.md" = "llms/GLOBAL_AGENTS.md";
      ".config/opencode/AGENTS.md" = "llms/GLOBAL_AGENTS.md";
      ".gemini/GEMINI.md" = "llms/GLOBAL_AGENTS.md";
      ".hermes/SOUL.md" = "hermes/SOUL.md";
    }
    // mkSkillLinks ".agents/skills"
    // mkSkillLinks ".claude/skills";

    # Unified progressive-disclosure docs across harnesses
    files = {
      # Claude Code rewrites its settings file at runtime, so copy a writable file instead of symlinking the store.
      ".claude/settings.json" = {
        type = "copy";
        permissions = "0644";
        clobber = true;
        source = (pkgs.formats.json { }).generate "claude-settings.json" (
          lib.importTOML ../../config/claude/settings.toml
        );
      };
      # OMH also updates routing/model-chains at runtime, so copy a writable baseline pointing to OCI muse2api.
      ".hermes/omh/config.json" = {
        type = "copy";
        permissions = "0644";
        clobber = true;
        source = (pkgs.formats.json { }).generate "omh-config.json" {
          routing = {
            enabled = true;
            default_provider = "custom";
            default_base_url = "http://100.64.1.99:18610/v1";
          };
          hud = {
            enabled = true;
          };
        };
      };
      ".claude/docs".source = ../../docs/ai;
      ".codex/docs".source = ../../docs/ai;
      ".config/opencode/docs".source = ../../docs/ai;
      ".gemini/docs".source = ../../docs/ai;

      # Externally maintained local skill (ego-lite), decoupled from Git-tracked config/llms/skills
      ".agents/skills/ego-browser" = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
        source = "${config.directory}/.local/share/ego/ego-skills";
      };
      ".claude/skills/ego-browser" = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
        source = "${config.directory}/.local/share/ego/ego-skills";
      };
    };
  };
}
