#!/usr/bin/env python3
"""Zero-dependency installer & verifier for Codex Desktop Bridge (Antigravity Plugin + MCP App)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent
PLUGIN_SRC = REPO_ROOT / "plugin"
DEFAULT_TARGET = Path.home() / ".gemini" / "config" / "plugins" / "codex-desktop-bridge"


def _emit(data: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        for k, v in data.items():
            print(f"{k}: {v}")


def cmd_doctor(args: argparse.Namespace) -> int:
    sys.path.insert(0, str(PLUGIN_SRC))
    import server  # type: ignore

    health = server.tool_health({})
    panel_path = PLUGIN_SRC / "ui" / "panel.html"
    report = {
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "panel_html_exists": panel_path.is_file(),
        "panel_html_bytes": panel_path.stat().st_size if panel_path.is_file() else 0,
        "target_dir": str(Path(args.target).expanduser()),
        "installed": (Path(args.target).expanduser() / "plugin.json").is_file(),
        "codex_health": health,
    }
    _emit(report, args.json)
    return 0 if health.get("codex_bin") and panel_path.is_file() else 1


def cmd_install(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    python_exe = str(Path(args.python).expanduser().resolve()) if args.python else sys.executable
    if not PLUGIN_SRC.is_dir():
        raise SystemExit(f"Plugin source directory not found: {PLUGIN_SRC}")

    target.parent.mkdir(parents=True, exist_ok=True)
    pid = os.getpid()
    staging = target.parent / f".{target.name}.staging-{pid}"
    backup = target.parent / f".{target.name}.bak-{pid}"
    if staging.exists():
        shutil.rmtree(staging)
    if backup.exists():
        shutil.rmtree(backup)

    moved_old = False
    try:
        shutil.copytree(PLUGIN_SRC, staging)
        server_py = staging / "server.py"
        try:
            mode = server_py.stat().st_mode
            server_py.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass

        mcp_config = {
            "mcpServers": {
                "desktop": {
                    "command": python_exe,
                    "args": ["${PLUGIN_ROOT}/server.py"],
                }
            }
        }
        (staging / "mcp_config.json").write_text(
            json.dumps(mcp_config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Verify staged manifest is readable before swapping.
        manifest = json.loads((staging / "plugin.json").read_text(encoding="utf-8"))
        if target.exists():
            target.rename(backup)
            moved_old = True
        staging.rename(target)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if moved_old and backup.exists() and not target.exists():
            backup.rename(target)
        raise
    else:
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)

    _emit(
        {
            "installed": str(target),
            "version": manifest.get("version"),
            "python": python_exe,
            "mcp_config": str(target / "mcp_config.json"),
        },
        args.json,
    )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    cfg_path = target / "mcp_config.json"
    if not cfg_path.is_file():
        raise SystemExit(f"Plugin not installed at {target}. Run `python3 install.py install` first.")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    srv = cfg["mcpServers"]["desktop"]
    cmd = [srv["command"]] + [a.replace("${PLUGIN_ROOT}", str(target)) for a in srv["args"]]

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.stdin and proc.stdout

    def rpc(rid: int | None, method: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        payload: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if rid is not None:
            payload["id"] = rid
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()
        if rid is None:
            return None
        return json.loads(proc.stdout.readline())

    r_init = rpc(1, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "installer-verify", "version": "1.0"}})
    rpc(None, "notifications/initialized", {})
    r_tools = rpc(2, "tools/list", {})
    r_res = rpc(3, "resources/list", {})
    r_html = rpc(4, "resources/read", {"uri": "ui://codex-desktop/panel.html"})
    r_health = rpc(5, "tools/call", {"name": "codex_desktop_health", "arguments": {}})
    proc.stdin.close()
    proc.wait(timeout=5)

    tools = [t["name"] for t in ((r_tools or {}).get("result") or {}).get("tools", [])]
    resources = ((r_res or {}).get("result") or {}).get("resources", [])
    html_contents = ((r_html or {}).get("result") or {}).get("contents", [])
    html_bytes = len((html_contents[0].get("text") or "").encode("utf-8")) if html_contents else 0
    health_res = ((r_health or {}).get("result") or {})
    health_data = health_res.get("structuredContent") or {}

    verified = (
        bool(r_init and "result" in r_init)
        and "codex_desktop_open_panel" in tools
        and "codex_desktop_send_message" in tools
        and "codex_desktop_get_quota" in tools
        and "codex_desktop_open_project" in tools
        and len(resources) >= 1
        and 0 < html_bytes < 10 * 1024 * 1024
        and not health_res.get("isError")
    )
    _emit(
        {
            "verified": verified,
            "server_info": ((r_init or {}).get("result") or {}).get("serverInfo"),
            "tool_count": len(tools),
            "tools": tools,
            "resource_count": len(resources),
            "html_bytes": html_bytes,
            "codex_desktop_running": health_data.get("desktop_running"),
            "codex_version": health_data.get("codex_version"),
        },
        args.json,
    )
    return 0 if verified else 1


def cmd_uninstall(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    removed = False
    if target.exists():
        shutil.rmtree(target)
        removed = True
    _emit({"uninstalled": str(target), "removed": removed}, args.json)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Install and verify Codex Desktop Bridge for Antigravity.")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("doctor", "install", "verify", "uninstall"):
        p = sub.add_parser(name)
        p.add_argument("--target", default=str(DEFAULT_TARGET), help="Target Antigravity plugin directory")
        p.add_argument("--json", action="store_true", help="Emit JSON output")
        if name == "install":
            p.add_argument("--python", default="", help="Explicit Python 3.10+ interpreter path")

    args = parser.parse_args()
    dispatch = {
        "doctor": cmd_doctor,
        "install": cmd_install,
        "verify": cmd_verify,
        "uninstall": cmd_uninstall,
    }
    return dispatch[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
