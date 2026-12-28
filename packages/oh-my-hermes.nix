{
  pkgs,
  ...
}:
pkgs.python3Packages.buildPythonApplication rec {
  pname = "oh-my-hermes";
  version = "7.0.0";
  format = "wheel";

  src = pkgs.fetchurl {
    url = "https://github.com/rlaope/oh-my-hermes/releases/download/v${version}/oh_my_hermes-${version}-py3-none-any.whl";
    hash = "sha256-mOZE11eBJiI1fOopEKpYMqROC/t04+/C7eqXu0eZMi0=";
  };

  doCheck = false;

  pythonImportsCheck = [ "omh" ];

  meta = {
    description = "Operating layer and agentic coding framework for Hermes Agent";
    homepage = "https://omher.app";
    license = pkgs.lib.licenses.mit;
    mainProgram = "omh";
    platforms = pkgs.lib.platforms.unix;
  };
}
