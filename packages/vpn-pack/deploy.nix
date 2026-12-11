{
  lib ? pkgs.lib,
  pkgs,
  gitCommit,
  managerBin,
  tailscaleBin,
  tailscaleVersion,
  version,
  vpnPackSrc,
  ...
}:

let
  units = import ./units.nix { inherit lib pkgs; };
  inherit (units)
    managerService
    managerSocket
    nginxConf
    tailscaledDefaults
    tailscaledService
    ;
in
pkgs.stdenv.mkDerivation {
  pname = "vpn-pack-deploy";
  inherit version;

  dontUnpack = true;

  nativeBuildInputs = [
    pkgs.gnutar
    pkgs.gzip
    pkgs.patchelf
  ];

  phases = [ "installPhase" ];

  installPhase = ''
    mkdir -p $out/bin $out/dist
    distDir=$out/dist/vpn-pack
    mkdir -p $distDir/bin $distDir/systemd

    # Copy ARM64 binaries
    cp ${tailscaleBin}/bin/tailscale $distDir/bin/
    cp ${tailscaleBin}/bin/tailscaled $distDir/bin/
    cp ${managerBin}/bin/vpn-pack-manager $distDir/bin/

    # Verify all binaries are pure static CGO_ENABLED=0 without dynamic ELF interpreter
    chmod -R u+w $distDir/bin
    for b in $distDir/bin/*; do
      if patchelf --print-interpreter "$b" >/dev/null 2>&1; then
        echo "ERROR: binary $b has dynamic ELF interpreter, expected static CGO_ENABLED=0 binary" >&2
        exit 1
      fi
    done

    # Stage the re-link script with the other binaries so install.sh
    # can copy it to /persistent/vpn-pack/bin on the UDR.
    install -Dm755 ${./relink.sh} $distDir/bin/vpn-pack-relink.sh

    # Copy systemd units and nginx config
    cp ${tailscaledService} $distDir/systemd/tailscaled.service
    cp ${tailscaledDefaults} $distDir/systemd/tailscaled.defaults
    cp ${managerService} $distDir/systemd/vpn-pack-manager.service
    cp ${managerSocket} $distDir/systemd/vpn-pack-manager.socket
    cp ${nginxConf} $distDir/nginx-vpnpack.conf

    # Copy install & uninstall scripts
    cp ${vpnPackSrc}/install.sh $distDir/install.sh
    cp ${./uninstall.sh} $distDir/uninstall.sh
    chmod +x $distDir/install.sh $distDir/uninstall.sh

    # Write VERSION metadata
    echo "${version}" > $distDir/VERSION
    echo "tailscale_version: ${tailscaleVersion}" >> $distDir/VERSION
    echo "git_commit: ${gitCommit}" >> $distDir/VERSION

    # Copy binaries to top-level bin before removing dist
    cp $distDir/bin/tailscale $out/bin/
    cp $distDir/bin/tailscaled $out/bin/
    cp $distDir/bin/vpn-pack-manager $out/bin/
    install -Dm755 ${./relink.sh} $out/bin/vpn-pack-relink.sh

    # Package tarball
    tar -czf $out/vpn-pack-${version}.tar.gz -C $out/dist vpn-pack
    rm -rf $out/dist

    ln -s $out/vpn-pack-${version}.tar.gz $out/vpn-pack.tar.gz
  '';

  meta = with lib; {
    description = "Tailscale and web management pack for Ubiquiti Cloud Gateways";
    homepage = "https://github.com/eds-ch/vpn-pack";
    license = licenses.bsd3;
    mainProgram = "vpn-pack-manager";
    platforms = [ "aarch64-linux" ];
  };
}
