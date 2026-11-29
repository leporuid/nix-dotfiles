{ pkgs, ... }:
pkgs.curl-impersonate.overrideAttrs (
  old:
  pkgs.lib.optionalAttrs pkgs.stdenv.hostPlatform.isDarwin {
    postFixup = (old.postFixup or "") + ''
      for f in "$out"/lib/libcurl-impersonate*.dylib; do
        # lib/ also holds version symlinks (libcurl-impersonate.4.dylib ->
        # libcurl-impersonate.4.8.0.dylib); only the real Mach-O has an id.
        [ -L "$f" ] || install_name_tool -id "$f" "$f"
      done
    '';
  }
)
