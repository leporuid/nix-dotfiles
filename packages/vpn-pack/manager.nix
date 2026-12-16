{
  pkgs,
  gitCommit,
  tailscalePatched,
  tailscaleVersion,
  version,
  vpnPackSrc,
  buildGoModule ? (
    pkgs.pkgsCross.aarch64-multiplatform.buildGoModule.override {
      go = pkgs.pkgsCross.aarch64-multiplatform.buildPackages.go_1_27;
    }
  ),
  ...
}:

let
  ui = pkgs.stdenvNoCC.mkDerivation {
    pname = "vpn-pack-ui";
    inherit version;
    # Prebuilt UI assets only; .DS_Store files in ui-dist are excluded.
    src = pkgs.lib.fileset.toSource {
      root = ./ui-dist;
      fileset = pkgs.lib.fileset.unions [
        ./ui-dist/index.html
        ./ui-dist/assets
        ./ui-dist/fonts
      ];
    };
    dontBuild = true;
    installPhase = ''
      mkdir -p $out
      cp -r * $out/
    '';
  };

  managerSrc = pkgs.runCommand "manager-src" { } ''
    cp -r ${vpnPackSrc}/manager $out
    chmod -R u+w $out
    substituteInPlace $out/go.mod --replace-fail "../reference/tailscale" "${tailscalePatched}"
  '';

  managerBin = buildGoModule {
    pname = "vpn-pack-manager";
    inherit version;
    src = managerSrc;
    proxyVendor = true;
    # go-mod-tidy.patch updates go.mod and go.sum for current nixpkgs
    # Go/Tailscale compatibility: vpn-pack 1.6.4's go.mod predates
    # tailscale 1.106.3's module requirements, so it is regenerated with
    # `go mod tidy` against the replaced tailscale source.
    # The DERP region patch adapts the manager to Tailscale 1.106.3, where
    # DERP region IDs are int64 and the NetMap watch bit was removed.
    patches = [
      ./patches/go-mod-tidy.patch
      ./patches/derp-region-id.patch
    ];
    # Re-derived for nixpkgs tailscale 1.106.3 (the go.mod replace points at
    # the patched nixpkgs tailscale, so this hash must be re-derived whenever
    # nixpkgs' tailscale version changes).
    vendorHash = "sha256-WRSDDR7n8Of6mSadBi++b0mx1ryLmJabqW8afrauxPc=";
    postPatch = ''
      mkdir -p ui/dist
      cp -r ${ui}/* ui/dist/
    '';
    ldflags = [
      "-s"
      "-w"
      ("-X unifi-tailscale/manager/config.Version=" + version)
      ("-X unifi-tailscale/manager/config.TailscaleVersion=" + tailscaleVersion)
      ("-X unifi-tailscale/manager/config.GitCommit=" + gitCommit)
      "-X unifi-tailscale/manager/config.GithubRepo=eds-ch/vpn-pack"
    ];
    hardeningDisable = [ "all" ];
    dontPatchELF = true;
    env = {
      CGO_ENABLED = 0;
      GOFLAGS = "-mod=mod";
    };
    preBuild = ''
      chmod -R u+w .
      export CGO_ENABLED=0
    '';
    postInstall = ''
      if [ -f $out/bin/manager ]; then
        mv $out/bin/manager $out/bin/vpn-pack-manager
      elif [ ! -f $out/bin/vpn-pack-manager ]; then
        for f in $out/bin/*; do
          if [ -f "$f" ]; then
            mv "$f" $out/bin/vpn-pack-manager
            break
          fi
        done
      fi
      if [ ! -f $out/bin/vpn-pack-manager ]; then
        echo "ERROR: vpn-pack-manager binary missing after install" >&2
        exit 1
      fi
    '';
    # Skip tests: upstream suites are not sandbox-friendly (network / TUN access) and cross-built.
    doCheck = false;
  };
in
{
  inherit managerBin ui;
}
