# lib/darwin.nix — macOS specific declarative activation and application sync helpers
_: {
  # Syncs Nix-managed .app bundles into targetDir via staging + rename swap without disturbing unmanaged apps.
  # Asserts unique basenames at eval time, skips unchanged store paths via stamp files, and preserves internal symlinks.
  mkAppSyncScript =
    {
      pkgs,
      apps,
      targetDir ? "/Applications",
    }:
    let
      inherit (pkgs) lib;
      appEntries = map (appPath: {
        name = builtins.unsafeDiscardStringContext (builtins.baseNameOf (toString appPath));
        path = appPath;
      }) apps;
      appNames = map (entry: entry.name) appEntries;
      uniqueAppNames = lib.unique appNames;
      checkedEntries =
        assert lib.assertMsg (
          builtins.length appNames == builtins.length uniqueAppNames
        ) "lib/darwin.nix: mkAppSyncScript apps must have unique basenames";
        appEntries;
      appFarm = pkgs.linkFarm "darwin-applications" checkedEntries;
      appNameArgs = lib.concatMapStringsSep " " (entry: lib.escapeShellArg entry.name) checkedEntries;
      syncScript = pkgs.writeShellApplication {
        name = "darwin-sync-applications";
        runtimeInputs = [
          pkgs.coreutils
          pkgs.rsync
        ];
        text = ''
          target_dir=${lib.escapeShellArg targetDir}
          source_dir="${appFarm}"
          stamp_dir="$target_dir/.darwin-app-stamps"
          mkdir -p -- "$target_dir" "$stamp_dir"

          probe_write() {
            local dir="$1"
            local probe
            probe="$(mktemp --tmpdir="$dir" .darwin-app-probe.XXXXXXXX)"
            rm -f -- "$probe"
          }

          probe_write "$target_dir"

          work_dir="$(mktemp -d)"
          stage_dir=""
          backup_dir=""
          cleanup() {
            rm -rf -- "$work_dir"
            if [ -n "$stage_dir" ] && [ -d "$stage_dir" ]; then
              chmod -R u+w -- "$stage_dir" 2>/dev/null || true
              rm -rf -- "$stage_dir"
            fi
            if [ -n "$backup_dir" ] && [ -d "$backup_dir" ]; then
              chmod -R u+w -- "$backup_dir" 2>/dev/null || true
              rm -rf -- "$backup_dir"
            fi
          }
          trap cleanup EXIT

          printf '%s\0' ${appNameArgs} > "$work_dir/names"

          chown_args=()
          if [ "$(id -u)" -eq 0 ]; then
            chown_args=(--owner --group --chown=0:0)
          fi

          while IFS= read -r -d "" app_name; do
            target_app="$target_dir/$app_name"
            source_path="$(readlink --canonicalize -- "$source_dir/$app_name")"
            stamp_file="$stamp_dir/$app_name.stamp"

            # Skip syncing when the existing bundle already matches the current Nix store path.
            if [ -d "$target_app" ] && [ ! -L "$target_app" ] && [ -f "$stamp_file" ] \
              && [ "$(cat "$stamp_file")" = "$source_path" ]; then
              continue
            fi

            if [ -e "$target_app" ] && [ ! -L "$target_app" ] && [ ! -d "$target_app" ]; then
              echo "darwin-sync-applications: refusing to overwrite non-directory $target_app" >&2
              exit 1
            fi

            # Stage on the same filesystem so replacing target_app is an atomic rename.
            stage_dir="$(mktemp -d --tmpdir="$target_dir" .darwin-app-stage.XXXXXXXX)"
            stage_app="$stage_dir/$app_name"
            mkdir -p -- "$stage_app"

            rsync \
              --recursive \
              --links \
              --perms \
              --specials \
              --copy-unsafe-links \
              --chmod=-w \
              ''${chown_args[@]+"''${chown_args[@]}"} \
              -- "$source_dir/$app_name/" "$stage_app/"

            if [ -L "$target_app" ]; then
              rm -f -- "$target_app"
              mv -- "$stage_app" "$target_app"
            elif [ -d "$target_app" ]; then
              backup_dir="$(mktemp -d --tmpdir="$target_dir" .darwin-app-backup.XXXXXXXX)"
              backup_app="$backup_dir/$app_name"
              mv -- "$target_app" "$backup_app"
              if ! mv -- "$stage_app" "$target_app"; then
                if ! mv -- "$backup_app" "$target_app"; then
                  echo "darwin-sync-applications: failed to restore $target_app; preserving backup at $backup_dir" >&2
                  backup_dir=""
                fi
                exit 1
              fi
              chmod -R u+w -- "$backup_app" 2>/dev/null || true
              rm -rf -- "$backup_dir"
              backup_dir=""
            else
              mv -- "$stage_app" "$target_app"
            fi

            rmdir -- "$stage_dir"
            stage_dir=""

            stamp_tmp="$(mktemp --tmpdir="$stamp_dir" .stamp.XXXXXXXX)"
            printf '%s\n' "$source_path" > "$stamp_tmp"
            mv --force -- "$stamp_tmp" "$stamp_file"

            /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$target_app"
            /usr/bin/mdimport "$target_app"
          done < "$work_dir/names"
        '';
      };
    in
    lib.optionalString (apps != [ ]) (lib.getExe syncScript);
}
