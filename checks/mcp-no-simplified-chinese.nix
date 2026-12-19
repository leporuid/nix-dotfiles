# Verifies that MCP server packages do not emit Simplified Chinese tool schemas,
# runtime error strings, or untranslated source literals under English locale.
{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (inputs) self;
  system = pkgs.stdenv.hostPlatform.system;
  selfPkgs = self.packages.${system};
  isDarwin = pkgs.stdenv.hostPlatform.isDarwin;

  darwinEnv = lib.optionalAttrs isDarwin {
    GEMINIDOCK_PKG = selfPkgs.geminidock;
    GEMINIDOCK_PATCHED_SRC = pkgs.applyPatches {
      name = "geminidock-patched-src";
      src = selfPkgs.geminidock.src;
      patches = [ ../packages/geminidock-english.patch ];
      patchFlags = [
        "-p1"
        "--fuzz=0"
      ];
    };
  };

  checkScript = pkgs.writeText "check-mcp-no-simplified-chinese.py" ''
    import ast
    import inspect
    import json
    import os
    import pathlib
    import re
    import subprocess
    import sys
    import tempfile
    import zipfile

    CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
    FAILURES: list[str] = []


    def fail(msg: str) -> None:
        FAILURES.append(msg)
        print(f"FAIL: {msg}", file=sys.stderr)


    def base_env(home: str) -> dict[str, str]:
        env = os.environ.copy()
        env["HOME"] = home
        env["LANG"] = "en_US.UTF-8"
        env["LC_ALL"] = "en_US.UTF-8"
        for k in ("LC_MESSAGES", "LANGUAGE", "AGX_LANG"):
            env.pop(k, None)
        return env


    def probe_mcp_legacy(name: str, cmd: list[str]) -> None:
        with tempfile.TemporaryDirectory(prefix=f"mcp-{name}-") as home:
            reqs = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "nix-check", "version": "1.0"},
                    },
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ]
            inp = "\n".join(json.dumps(r) for r in reqs) + "\n"
            proc = subprocess.run(
                cmd,
                input=inp,
                capture_output=True,
                text=True,
                timeout=30,
                env=base_env(home),
            )
            if proc.returncode != 0:
                fail(f"{name}: exited {proc.returncode}; stderr={proc.stderr.strip()[:300]}")
                return
            tools = None
            for line in proc.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                msg = json.loads(line)
                if msg.get("id") == 2:
                    if "error" in msg:
                        fail(f"{name}: tools/list error: {msg['error']}")
                        return
                    tools = msg["result"]["tools"]
            if not tools:
                fail(f"{name}: tools/list returned empty or missing tool list")
                return
            for tool in tools:
                blob = json.dumps(tool, ensure_ascii=False)
                if CJK_RE.search(blob):
                    fail(f"{name}: tool '{tool.get('name')}' schema contains CJK: {blob[:160]}")
            if CJK_RE.search(proc.stderr):
                fail(f"{name}: stderr contains CJK: {proc.stderr.strip()[:160]}")
            print(f"OK: live stdio {name} ({len(tools)} tools, 0 CJK)")


    def probe_mcp_modern_v2(name: str, cmd: list[str]) -> None:
        with tempfile.TemporaryDirectory(prefix=f"mcp-{name}-") as home:
            req = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }
                },
            }
            proc = subprocess.run(
                cmd,
                input=json.dumps(req) + "\n",
                capture_output=True,
                text=True,
                timeout=30,
                env=base_env(home),
            )
            if proc.returncode != 0:
                fail(f"{name}: exited {proc.returncode}; stderr={proc.stderr.strip()[:300]}")
                return
            tools = None
            for line in proc.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                msg = json.loads(line)
                if msg.get("id") == 1:
                    if "error" in msg:
                        fail(f"{name}: tools/list error: {msg['error']}")
                        return
                    tools = msg["result"]["tools"]
            if not tools:
                fail(f"{name}: tools/list returned empty or missing tool list")
                return
            for tool in tools:
                blob = json.dumps(tool, ensure_ascii=False)
                if CJK_RE.search(blob):
                    fail(f"{name}: tool '{tool.get('name')}' schema contains CJK: {blob[:160]}")
            if CJK_RE.search(proc.stderr):
                fail(f"{name}: stderr contains CJK: {proc.stderr.strip()[:160]}")
            print(f"OK: live stdio {name} ({len(tools)} tools, 0 CJK)")


    def scan_dir_no_cjk(label: str, root: pathlib.Path, suffixes: set[str] | None = None) -> None:
        if not root.exists():
            fail(f"{label}: missing path {root}")
            return
        count = 0
        for p in sorted(root.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            if suffixes is not None and p.suffix not in suffixes:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            count += 1
            for lineno, line in enumerate(text.splitlines(), 1):
                if CJK_RE.search(line):
                    fail(f"{label}: {p.relative_to(root)}:{lineno}: CJK found: {line.strip()[:140]}")
        if count == 0:
            fail(f"{label}: scanned 0 files under {root}")
        else:
            print(f"OK: static scan {label} ({count} files)")


    def check_agx_zipapp(zip_path: pathlib.Path) -> None:
        # Keep the zipapp on sys.path while i18n lazily imports i18n_catalog.
        sys.path.insert(0, str(zip_path))
        try:
            import i18n

            i18n.set_ui_lang("en")
            with zipfile.ZipFile(zip_path) as zf:
                for mod in ("mcp_server.py", "mcp_http.py"):
                    src = zf.read(mod).decode("utf-8")
                    tree = ast.parse(src, filename=mod)
                    tr_nodes: set[int] = set()
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Call):
                            fn = node.func
                            is_tr = (isinstance(fn, ast.Attribute) and fn.attr == "tr") or (
                                isinstance(fn, ast.Name) and fn.id == "tr"
                            )
                            if is_tr and node.args:
                                arg = node.args[0]
                                for sub in ast.walk(arg):
                                    tr_nodes.add(id(sub))
                                sample = None
                                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                                    sample = arg.value
                                elif isinstance(arg, ast.JoinedStr):
                                    sample = "".join(
                                        v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "X"
                                        for v in arg.values
                                    )
                                if sample and CJK_RE.search(sample):
                                    translated = i18n.tr(sample)
                                    if CJK_RE.search(translated):
                                        fail(
                                            f"agx/{mod}:{arg.lineno}: i18n.tr(lang=en) still has CJK: {translated[:140]}"
                                        )
                    if mod == "mcp_server.py":
                        excluded_ids: set[int] = set(tr_nodes)
                        for node in ast.walk(tree):
                            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                                if (
                                    node.body
                                    and isinstance(node.body[0], ast.Expr)
                                    and isinstance(node.body[0].value, ast.Constant)
                                ):
                                    excluded_ids.add(id(node.body[0].value))
                        for stmt in tree.body:
                            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                                if stmt.target.id == "TOOL_DEFINITIONS":
                                    for sub in ast.walk(stmt.value):
                                        excluded_ids.add(id(sub))
                            elif isinstance(stmt, ast.Assign):
                                if any(isinstance(t, ast.Name) and t.id == "TOOL_DEFINITIONS" for t in stmt.targets):
                                    for sub in ast.walk(stmt.value):
                                        excluded_ids.add(id(sub))
                        for node in ast.walk(tree):
                            if (
                                isinstance(node, ast.Constant)
                                and isinstance(node.value, str)
                                and id(node) not in excluded_ids
                                and CJK_RE.search(node.value)
                            ):
                                fail(f"agx/{mod}:{node.lineno}: raw CJK literal: {node.value[:140]}")
        finally:
            sys.path.remove(str(zip_path))
        print("OK: static scan agx zipapp i18n coverage")


    def check_ktoolbox(ktoolbox_pkg: pathlib.Path) -> None:
        py = ktoolbox_pkg / "bin" / "python3"
        code = (
            "import inspect, re\n"
            "import ktoolbox.webui.mcp_server as ms\n"
            "import ktoolbox.webui.mcp_routes as mr\n"
            "import ktoolbox.webui.openapi_contract as oc\n"
            "pat = re.compile(r'[\\u3400-\\u4dbf\\u4e00-\\u9fff\\uf900-\\ufaff]')\n"
            "bad = []\n"
            "for mod in (ms, mr, oc):\n"
            "    for i, line in enumerate(inspect.getsource(mod).splitlines(), 1):\n"
            "        if pat.search(line):\n"
            "            bad.append(f'{mod.__name__}:{i}: {line.strip()[:120]}')\n"
            "if bad:\n"
            "    raise SystemExit('\\n'.join(bad))\n"
        )
        proc = subprocess.run([str(py), "-c", code], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            fail(f"ktoolbox MCP modules contain CJK or failed to inspect:\n{proc.stderr}{proc.stdout}")
            return
        print("OK: static scan ktoolbox MCP modules")


    def check_studio_relay_src(src_dir: pathlib.Path) -> None:
        allowed_codes = {"UNUSUAL_ACTIVITY", "QUOTA_OR_RATE_LIMIT", "CREDITS_INSUFFICIENT"}
        seen_codes: set[str] = set()
        for p in sorted(src_dir.rglob("*.mjs")):
            for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if not CJK_RE.search(line):
                    continue
                if p.name == "flow-native.mjs":
                    m = re.search(
                        r"^\s*\[/.+/[a-z]*,\s*'([A-Z_]+)',\s*'([^']*)'\],?\s*$",
                        line,
                    )
                    if m and m.group(1) in allowed_codes:
                        code, msg = m.group(1), m.group(2)
                        if CJK_RE.search(msg):
                            fail(f"studio-relay-mcp flow-native.mjs:{lineno}: {code} message has CJK: {msg}")
                        else:
                            seen_codes.add(code)
                        continue
                fail(f"studio-relay-mcp {p.relative_to(src_dir)}:{lineno}: CJK found: {line.strip()[:140]}")
        missing = allowed_codes - seen_codes
        if missing:
            print(f"NOTE: studio-relay-mcp allowlisted regex codes not matched (maybe removed upstream): {sorted(missing)}")
        print(f"OK: static scan studio-relay-mcp src ({len(seen_codes)} allowlisted bilingual banner regexes)")


    def strip_swift_line_comment(line: str) -> str:
        in_str = False
        esc = False
        for i, ch in enumerate(line):
            if esc:
                esc = False
                continue
            if ch == "\\" and in_str:
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
            elif ch == "/" and not in_str and i + 1 < len(line) and line[i + 1] == "/":
                return line[:i]
        return line


    def check_geminidock_ax_helper(ax_helper_swift: pathlib.Path, ax_helper_bin: pathlib.Path) -> None:
        forbidden_output_markers = (
            "error:",
            "message:",
            "fputs(",
            "mainWindowUnavailableError(",
            "JSONResult(",
            "FolderConnectOutcome(",
            "emitAndExit(",
            "invalidHint",
        )
        ui_matcher_patterns = (
            re.compile(r'Set\(\["打开应用"'),
            re.compile(r'axString\(\$0, kAXDescriptionAttribute\) == "取消"'),
            re.compile(r'desc\.contains\("分配任务"\)'),
            re.compile(r'd == "文件夹"'),
            re.compile(r'h == "移除此选择"'),
            re.compile(r'd\.contains\("分配任务"\)'),
            re.compile(r'h\.contains\("切换到对话"\)'),
            re.compile(r'desc\.contains\("需要注意"\)'),
            re.compile(r'desc\.contains\("进行中"\)'),
            re.compile(r'joined\.contains\("项目工作目录是 "\)'),
            re.compile(r'joined\.contains\("绝对路径 "\)'),
            re.compile(r'Set\(\["发起新对话"'),
            re.compile(r'd == "发起新对话"'),
            re.compile(r't == "切换到任务"'),
            re.compile(r'desc\.contains\("选择模型"\)'),
            re.compile(r'help\.contains\("下一个模型"\)'),
            re.compile(r'let suffixes = \["，选择模型"'),
            re.compile(r't == "下一个模型"'),
            re.compile(r'd == "允许"'),
            re.compile(r'id == "tab_stop_继续"'),
            re.compile(r'd == "继续"'),
            re.compile(r'd\.hasPrefix\("继续，"\)'),
            re.compile(r'text\.contains\("无法完成备份"\)'),
            re.compile(r'text\.contains\("备份上限"\)'),
            re.compile(r'text\.contains\("备份失败"\)'),
            re.compile(r'text\.contains\("不备份继续"\)'),
            re.compile(r't == "重命名"'),
            re.compile(r't\.contains\("重命名"\)'),
            re.compile(r'idTrim == "tab_stop_确认"'),
            re.compile(r'vals\.isDisjoint\(with: \["确认", "重命名"'),
            re.compile(r'#"\^要运行\\s\*'),
            re.compile(r'for prefix in \["允许", "Allow"\]'),
            re.compile(r'id == "tab_stop_允许"'),
            re.compile(r'all\.contains\("更多"\)'),
            re.compile(r'id == "tab_stop_取消"'),
            re.compile(r't == "取消"'),
        )
        matched_ui = 0
        for lineno, raw in enumerate(ax_helper_swift.read_text(encoding="utf-8").splitlines(), 1):
            code = strip_swift_line_comment(raw)
            if not CJK_RE.search(code):
                continue
            st = code.strip()
            if any(m in st for m in forbidden_output_markers) or st.startswith('return "'):
                fail(f"geminidock ax_helper.swift:{lineno}: runtime output contains CJK: {st[:140]}")
                continue
            if any(p.search(st) for p in ui_matcher_patterns):
                matched_ui += 1
            else:
                fail(f"geminidock ax_helper.swift:{lineno}: unexpected non-allowlisted CJK code: {st[:140]}")
        print(f"OK: static scan geminidock ax_helper.swift ({matched_ui} bilingual AX UI matcher lines)")

        # Live CLI argument-error probes (no GUI required).
        # Inside the Nix sandbox, ax_helper returns rc=10 (missing Accessibility permission)
        # before subcommand validation; outside, it returns rc=2. Both must emit English JSON.
        for args in (
            ["__unknown_subcmd__"],
            ["resolve-mount"],
            ["connect-folder"],
            ["dispatch"],
            ["conv-status"],
            ["continue-conv"],
            ["stop-conv"],
            ["rename-conv"],
        ):
            proc = subprocess.run([str(ax_helper_bin), *args], capture_output=True, text=True, timeout=10)
            allowed_rcs = (2,) if args[0] == "resolve-mount" else (2, 10)
            if proc.returncode not in allowed_rcs:
                fail(f"ax_helper {args[0]}: expected rc in {allowed_rcs}, got rc={proc.returncode}")
                continue
            combined = proc.stdout + "\n" + proc.stderr
            if CJK_RE.search(combined):
                fail(f"ax_helper {args[0]}: output contains CJK: {combined.strip()[:160]}")
            payload = json.loads(proc.stdout.strip())
            if not payload.get("error"):
                fail(f"ax_helper {args[0]}: missing 'error' field in JSON output: {payload}")
        print("OK: live CLI geminidock ax_helper argument-error probes (8 commands, 0 CJK)")


    def main() -> None:
        agx_pkg = pathlib.Path(os.environ["AGX_PKG"])
        onemin_pkg = pathlib.Path(os.environ["ONEMIN_PKG"])
        studio_pkg = pathlib.Path(os.environ["STUDIO_PKG"])
        ktoolbox_pkg = pathlib.Path(os.environ["KTOOLBOX_PKG"])
        muse_src = pathlib.Path(os.environ["MUSE_SRC"])

        # Cross-platform live stdio probes
        probe_mcp_legacy("agx", [str(agx_pkg / "bin" / "agx"), "mcp-serve"])
        probe_mcp_legacy("onemin-mcp", [str(onemin_pkg / "bin" / "onemin-mcp")])
        probe_mcp_modern_v2("studio-relay-mcp", [str(studio_pkg / "bin" / "studio-relay-mcp")])

        # Cross-platform static scans
        check_agx_zipapp(agx_pkg / "share" / "agx" / "agx")
        scan_dir_no_cjk("onemin-mcp", onemin_pkg / "share" / "onemin-mcp")
        scan_dir_no_cjk("muse-bridge/muse_bridge", muse_src / "muse_bridge", {".py"})
        scan_dir_no_cjk("muse-bridge/snapshot", muse_src, {".json"})
        check_ktoolbox(ktoolbox_pkg)
        check_studio_relay_src(studio_pkg / "share" / "studio-relay-mcp" / "src")

        # Darwin-only geminidock checks
        if "GEMINIDOCK_PKG" in os.environ:
            gd_pkg = pathlib.Path(os.environ["GEMINIDOCK_PKG"])
            gd_src = pathlib.Path(os.environ["GEMINIDOCK_PATCHED_SRC"])
            probe_mcp_legacy("geminidock-mcp", [str(gd_pkg / "bin" / "geminidock-mcp")])
            probe_mcp_legacy("geminidock-colab-mcp", [str(gd_pkg / "bin" / "geminidock-colab-mcp")])
            scan_dir_no_cjk("geminidock/share", gd_pkg / "share" / "geminidock")
            check_geminidock_ax_helper(
                gd_src / "ax_helper.swift",
                gd_pkg / "libexec" / "geminidock" / "ax_helper",
            )

        if FAILURES:
            raise SystemExit(f"mcp-no-simplified-chinese failed with {len(FAILURES)} issue(s)")
        print("ALL MCP Simplified Chinese checks PASSED")


    if __name__ == "__main__":
        main()
  '';
in
pkgs.runCommand "check-mcp-no-simplified-chinese"
  (
    {
      nativeBuildInputs = [ pkgs.python3 ];
      AGX_PKG = selfPkgs.agx;
      ONEMIN_PKG = selfPkgs.onemin-mcp;
      STUDIO_PKG = selfPkgs.studio-relay-mcp;
      KTOOLBOX_PKG = selfPkgs.ktoolbox;
      MUSE_SRC = ../packages/muse-bridge;
    }
    // darwinEnv
  )
  ''
    python3 ${checkScript}
    touch "$out"
  ''
