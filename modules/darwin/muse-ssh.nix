{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.my.darwin.muse-ssh;
  museReadonlyWrapper = pkgs.writeShellApplication {
    name = "muse-readonly-wrapper";
    runtimeInputs = with pkgs; [
      coreutils
      git
      ripgrep
    ];
    text = ''
      cmd="''${SSH_ORIGINAL_COMMAND:-}"

      if [[ -z "$cmd" ]]; then
        echo "Error: interactive shell is not permitted." >&2
        exit 1
      fi

      # Reject shell metacharacters, command substitution, and redirections
      # shellcheck disable=SC2016
      case "$cmd" in
        *';'* | *'&'* | *'|'* | *'`'* | *'$('* | *'>'* | *'<'* | *$'\n'* | *$'\r'*)
          echo "Error: shell metacharacters are not permitted." >&2
          exit 1
          ;;
      esac

      # Reject path traversal and sensitive paths anywhere in the command
      case "$cmd" in
        *'..'* | *'.ssh'* | *'nix-secrets'* | *'.env'* | *'.age'* | *'.key'* | *'.pem'* | *'id_ed25519'* | *'id_rsa'*)
          echo "Error: access to restricted path is not permitted." >&2
          exit 1
          ;;
      esac

      read -r -a args <<< "$cmd"
      if [[ "''${#args[@]}" -eq 0 ]]; then
        echo "Error: empty command." >&2
        exit 1
      fi

      validate_dev_path() {
        local p="$1"
        case "$p" in
          /Users/leporuid/Developer | /Users/leporuid/Developer/*)
            return 0
            ;;
          *)
            echo "Error: path must be under /Users/leporuid/Developer/: $p" >&2
            return 1
            ;;
        esac
      }

      case "''${args[0]}" in
        herdr)
          if [[ "''${#args[@]}" -eq 2 && "''${args[1]}" == "ls" ]]; then
            exec "''${args[@]}"
          fi
          echo "Error: only 'herdr ls' is permitted." >&2
          exit 1
          ;;
        git)
          # Require: git -C /Users/leporuid/Developer/... (status|diff|log) [args...]
          if [[ "''${#args[@]}" -lt 4 || "''${args[1]}" != "-C" ]]; then
            echo "Error: git must be scoped with -C /Users/leporuid/Developer/..." >&2
            exit 1
          fi
          validate_dev_path "''${args[2]}"
          case "''${args[3]}" in
            status | diff | log)
              exec "''${args[@]}"
              ;;
            *)
              echo "Error: only read-only git subcommands (status, diff, log) are permitted." >&2
              exit 1
              ;;
          esac
          ;;
        ls | cat | head | tail | rg)
          has_path=0
          for arg in "''${args[@]:1}"; do
            case "$arg" in
              -*)
                ;;
              *)
                validate_dev_path "$arg"
                has_path=1
                ;;
            esac
          done
          if [[ "$has_path" -eq 0 ]]; then
            echo "Error: explicit path under /Users/leporuid/Developer/ is required." >&2
            exit 1
          fi
          exec "''${args[@]}"
          ;;
        *)
          echo "Error: command not permitted: ''${args[0]}" >&2
          exit 1
          ;;
      esac
    '';
  };
in
{
  options.my.darwin.muse-ssh.enable = lib.mkEnableOption "Muse read-only SSH wrapper";

  config = lib.mkIf cfg.enable {
    environment = {
      systemPackages = [ museReadonlyWrapper ];
      etc."ssh/sshd_config.d/100-muse-readonly.conf".text = ''
        # Read-only ForceCommand configuration for the cloud Meta Muse VM.
        # Uncomment and replace <muse-vm-tailscale-ip> with the VM's Tailscale IP,
        # or enforce per-key in ~/.ssh/authorized_keys using:
        # command="${museReadonlyWrapper}/bin/muse-readonly-wrapper",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty <pubkey>
        #
        # Match Address <muse-vm-tailscale-ip>
        #   ForceCommand ${museReadonlyWrapper}/bin/muse-readonly-wrapper
        #   AllowTcpForwarding no
        #   X11Forwarding no
        #   AllowAgentForwarding no
        #   PermitTTY no
      '';
    };
  };
}
