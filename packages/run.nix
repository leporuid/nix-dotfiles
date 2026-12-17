{ pkgs, ... }:
pkgs.stdenvNoCC.mkDerivation {
  name = "run";

  src = pkgs.lib.fileset.toSource {
    root = ../.;
    fileset = pkgs.lib.fileset.unions [
      ../config/fish/completions/run.fish
      ../config/fish/functions/run.fish
    ];
  };

  dontBuild = true;

  installPhase = ''
    mkdir -p $out/bin
    echo "#!${pkgs.fish}/bin/fish" > $out/bin/run
    echo "" >> $out/bin/run
    cat $src/config/fish/functions/run.fish >> $out/bin/run
    echo "" >> $out/bin/run
    echo "run \$argv" >> $out/bin/run
    chmod +x $out/bin/run

    mkdir -p $out/share/fish/vendor_completions.d
    cp $src/config/fish/completions/run.fish $out/share/fish/vendor_completions.d/

    mkdir -p $out/share/fish/vendor_functions.d
    cp $src/config/fish/functions/run.fish $out/share/fish/vendor_functions.d/
  '';

  meta = {
    description = "Wrapper script and fish completions for running commands";
    homepage = "https://github.com/leporuid/nix-dotfiles";
    license = pkgs.lib.licenses.mit;
    platforms = pkgs.lib.platforms.unix;
    mainProgram = "run";
  };
}
