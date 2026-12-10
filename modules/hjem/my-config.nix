# Hjem-native my-config module: Declarative configuration synthesizer
# Supports out-of-store symlinking, base file inheritance, and automatic format serialization (TOML/JSON/Key-Value)
{
  config,
  lib,
  options,
  pkgs,
  ...
}:
let
  inherit (lib.attrsets)
    filterAttrs
    isDerivation
    mapAttrs
    mapAttrsToList
    recursiveUpdate
    ;
  inherit (lib.lists) elemAt optional;
  inherit (lib.options) literalExpression mkOption;
  inherit (lib.strings)
    concatMapStringsSep
    concatStringsSep
    hasPrefix
    hasSuffix
    removeSuffix
    splitString
    trim
    ;
  inherit (lib.types)
    anything
    attrsOf
    bool
    either
    lines
    nullOr
    path
    str
    ;

  cfg = config.my.config;

  jsonFormat = pkgs.formats.json { };
  tomlFormat = pkgs.formats.toml { };
  sanitizeName =
    name:
    let
      hash = builtins.substring 0 8 (builtins.hashString "sha256" name);
      sanitized = lib.strings.sanitizeDerivationName (
        lib.strings.replaceStrings [ "/" " " ] [ "-" "-" ] name
      );
    in
    lib.strings.sanitizeDerivationName "${hash}-${sanitized}";

  assertRelativePath =
    field: relPath:
    assert
      builtins.isString relPath
      || throw "my.config: ${field} must be a string, got ${builtins.typeOf relPath}";
    assert
      relPath != "" && relPath != "."
      || throw "my.config: ${field} cannot be empty or '.' (linking the entire config directory is forbidden)";
    assert !(hasPrefix "/" relPath) || throw "my.config: ${field} cannot be absolute: ${relPath}";
    assert
      !(builtins.elem ".." (splitString "/" relPath))
      || throw "my.config: ${field} cannot contain '..' path segment: ${relPath}";
    relPath;

  mkConfigSymlink =
    relativePath:
    let
      cleanRel = assertRelativePath "relativePath" relativePath;
      cleanDir = removeSuffix "/" cfg.directory;
    in
    if cfg.useOutOfStoreSymlinks then
      "${cleanDir}/${cleanRel}"
    else
      cfg.storeDirectory + "/${cleanRel}";

  # Parses key-value formatted text (such as Ghostty themes) into a structured AttrSet.
  # Handles repeated keys like `palette = 0=...` as lists.
  # NOTE: When using `base` merging on macOS, modifying the base file on disk requires
  # a host rebuild (e.g. darwin-rebuild / nix flake check) to re-evaluate and re-serialize the output.
  parseKeyValue =
    text:
    let
      rawLines = splitString "\n" text;
      validLines = builtins.filter (
        line:
        let
          trimmed = trim line;
        in
        trimmed != "" && !hasPrefix "#" trimmed && !hasPrefix "//" trimmed
      ) rawLines;

      parseLine =
        acc: line:
        let
          parts = builtins.match "([^=]+)=(.*)" line;
        in
        if parts == null then
          throw "my.config: invalid key-value line '${line}' (expected 'key = value')"
        else
          let
            key = trim (elemAt parts 0);
            val = trim (elemAt parts 1);
          in
          if key == "palette" then
            acc // { palette = (if builtins.hasAttr "palette" acc then acc.palette else [ ]) ++ [ val ]; }
          else
            acc // { ${key} = val; };
    in
    builtins.foldl' parseLine { } validLines;

  # Serializes an AttrSet into key-value configuration text (Ghostty/INI).
  # Lists are expanded into repeated `key = item` lines.
  renderConfigText =
    val:
    if builtins.isString val then
      val
    else if builtins.isAttrs val then
      let
        renderEntry =
          key: v:
          if builtins.isList v then
            concatMapStringsSep "\n" (item: "${key} = ${toString item}") v
          else if builtins.isBool v then
            "${key} = ${if v then "true" else "false"}"
          else if builtins.isString v || builtins.isInt v || builtins.isFloat v then
            "${key} = ${toString v}"
          else
            throw "my.config: renderEntry expects string, int, float, bool, or list for key '${key}', got ${builtins.typeOf v}";

        # Keep palette entries grouped first if present, followed by remaining keys
        hasPalette = builtins.hasAttr "palette" val;
        paletteLines =
          if hasPalette then
            let
              p = val.palette;
            in
            if builtins.isList p then
              concatMapStringsSep "\n" (item: "palette = ${toString item}") p
            else
              "palette = ${toString p}"
          else
            null;

        otherAttrs = builtins.removeAttrs val [ "palette" ];
        otherLines = mapAttrsToList renderEntry otherAttrs;
        allLines = optional (paletteLines != null) paletteLines ++ otherLines;
      in
      concatStringsSep "\n" allLines + "\n"
    else if builtins.isBool val then
      (if val then "true" else "false")
    else if builtins.isInt val || builtins.isFloat val then
      builtins.toString val
    else
      throw "my.config: renderConfigText expects string, attrs, bool, int, or float, got ${builtins.typeOf val}";

  # Renders content for a given target path:
  # - If string/path/derivation: symlink directly or via mkConfigSymlink.
  # - If AttrSet:
  #   - If it has `base`, read and parse base file (TOML, JSON, or key-value), then merge overrides.
  #   - Automatically serialize to TOML, JSON, or key-value text based on target file extension.
  renderConfigContent =
    targetPath: val:
    if builtins.isPath val || isDerivation val then
      { source = val; }
    else if builtins.isString val then
      if trim val == "" then
        throw "my.config.source: empty or whitespace-only source path for '${targetPath}'"
      else
        { source = mkConfigSymlink val; }
    else if builtins.isAttrs val then
      let
        hasBase = builtins.hasAttr "base" val;
        baseFile =
          if hasBase then
            let
              cleanBase = assertRelativePath "val.base" val.base;
            in
            cfg.storeDirectory + "/${cleanBase}"
          else
            null;
        overrides = builtins.removeAttrs val [ "base" ];

        isBaseToml = hasBase && hasSuffix ".toml" val.base;
        isBaseJson = hasBase && hasSuffix ".json" val.base;
        isBaseKeyValue =
          hasBase
          && (
            hasSuffix ".conf" val.base
            || hasSuffix ".ini" val.base
            || hasSuffix ".theme" val.base
            || hasSuffix ".ghostty" val.base
            || hasPrefix "ghostty/" val.base
          );

        baseAttrs =
          if !hasBase then
            { }
          else if isBaseToml then
            builtins.fromTOML (builtins.readFile baseFile)
          else if isBaseJson then
            builtins.fromJSON (builtins.readFile baseFile)
          else if isBaseKeyValue then
            parseKeyValue (builtins.readFile baseFile)
          else
            throw "my.config: unsupported base template format for '${val.base}' (supported formats: .toml, .json, .conf, .ini, .theme, .ghostty, ghostty/*)";

        merged = recursiveUpdate baseAttrs overrides;

        isTargetToml = hasSuffix ".toml" targetPath;
        isTargetJson = hasSuffix ".json" targetPath;
        isTargetKeyValue =
          hasSuffix ".conf" targetPath
          || hasSuffix ".ini" targetPath
          || hasSuffix ".theme" targetPath
          || hasSuffix ".ghostty" targetPath
          || hasPrefix ".config/ghostty/" targetPath
          || hasPrefix "ghostty/" targetPath;
      in
      if merged == { } then
        throw "my.config.source: rendered configuration for '${targetPath}' is empty ({})"
      else if isTargetToml then
        { source = tomlFormat.generate (sanitizeName targetPath) merged; }
      else if isTargetJson then
        { source = jsonFormat.generate (sanitizeName targetPath) merged; }
      else if isTargetKeyValue then
        let
          renderedKeyValue = renderConfigText merged;
        in
        if trim renderedKeyValue == "" then
          throw "my.config.source: rendered key-value output for '${targetPath}' is empty or whitespace-only"
        else
          { text = renderedKeyValue; }
      else
        throw "my.config.source: unsupported target format for '${targetPath}' (structured attrsets require .toml, .json, .conf, .ini, .theme, or ghostty/*)"
    else
      throw "my.config.source: unsupported value for ${targetPath}";
in
{
  options.my.config = {
    directory = mkOption {
      default = "${config.directory}/Developer/nix-dotfiles/config";
      defaultText = literalExpression ''
        "''${config.directory}/Developer/nix-dotfiles/config"
      '';
      type = str;
      description = ''
        Local absolute path to the configuration directory when useOutOfStoreSymlinks is enabled.
      '';
    };

    storeDirectory = mkOption {
      default = ../../config;
      type = path;
      description = ''
        Pure repository path to the configuration directory used for store-backed builds and base files.
      '';
    };

    useOutOfStoreSymlinks = mkOption {
      default = false;
      type = bool;
      description = ''
        Whether to link directly to the local checkout directory instead of the Nix store.
      '';
    };

    source = mkOption {
      default = { };
      type = attrsOf (nullOr (either (either str path) (attrsOf anything)));
      description = ''
        Mapping from target configuration path to:
        - Relative path string: creates symlink to the repo file.
        - Attribute set: supports `{ base = "rel/path"; ...overrides }` or pure attributes,
          with automatic TOML/JSON/key-value serialization and native Nix merging.
          Note: modifying the base template file on disk requires a host rebuild / re-evaluation
          to regenerate the serialized output, unlike direct symlinks which reflect edits immediately.
      '';
    };

    text = mkOption {
      default = { };
      type = attrsOf (nullOr (either lines (attrsOf anything)));
      description = ''
        Mapping from target configuration path to direct string content or structured attribute set.
        Structured attribute sets natively support Nix merging and are automatically rendered.
      '';
    };

    clobber = mkOption {
      default = config.clobberFiles;
      defaultText = literalExpression "config.clobberFiles";
      type = bool;
      description = "Whether the configuration links should override whatever exists already.";
    };
  };

  config =
    let
      nonNullSource = filterAttrs (_: v: v != null) cfg.source;
      sourceFiles = mapAttrs (
        targetPath: val:
        if val == { } then
          throw "my.config.source.${targetPath}: empty attrset `{}` is not allowed"
        else
          (renderConfigContent targetPath val) // { inherit (cfg) clobber; }
      ) nonNullSource;

      nonNullText = filterAttrs (_: v: v != null && v != "" && v != { }) cfg.text;
      renderedTextFiles = mapAttrs (
        targetPath: v:
        let
          rendered = renderConfigText v;
        in
        if trim rendered == "" then
          throw "my.config.text: whitespace-only text for '${targetPath}'"
        else
          {
            text = rendered;
            inherit (cfg) clobber;
          }
      ) nonNullText;
      textFiles = renderedTextFiles;

      collisions = builtins.filter (k: builtins.hasAttr k textFiles) (builtins.attrNames sourceFiles);
      generatedFiles =
        if collisions != [ ] then
          throw "my.config: collision between my.config.source and my.config.text on target paths: ${builtins.toJSON collisions}"
        else
          sourceFiles // textFiles;

      # Detect targets defined in both my.config.{source,text} and raw files.*
      # via options.files.definitions to avoid infinite recursion on config.files.
      rawFileDefs = options.files.definitions;
      crossFunnelDuplicates = builtins.filter (
        target:
        builtins.length (builtins.filter (def: builtins.isAttrs def && (def ? ${target})) rawFileDefs) > 1
      ) (builtins.attrNames generatedFiles);
    in
    {
      # Seamlessly map outputs to native Hjem file attributes
      files = generatedFiles;

      assertions = [
        {
          assertion = crossFunnelDuplicates == [ ];
          message = "my.config: duplicate target(s) defined in both my.config.{source,text} and raw files.*: ${builtins.concatStringsSep ", " crossFunnelDuplicates}";
        }
      ];
    };
}
