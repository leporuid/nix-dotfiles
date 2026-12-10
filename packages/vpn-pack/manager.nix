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
    # Re-derived for nixpkgs tailscale 1.106.3 (the go.mod replace points at
    # the patched nixpkgs tailscale, so this hash must be re-derived whenever
    # nixpkgs' tailscale version changes).
    # NOTE (2026-12-11): the manager build is currently BLOCKED upstream of
    # this hash — against tailscale 1.106.3 it fails with "go: updates to
    # go.mod needed; to update it: go mod tidy", because vpn-pack 1.6.4's
    # go.mod predates tailscale 1.106.3's module requirements. Fixing it
    # needs a `go mod tidy` against the replaced tailscale (go.mod/go.sum
    # update), which is out of scope for this audit; the v1.6.4 pin is kept.
    vendorHash = "sha256-crPll/hkgus2ilEIKXhfwDHH/PS/oxrQuMG099I12to=";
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
    doCheck = false;
  };
in
{
  inherit managerBin ui;
}
