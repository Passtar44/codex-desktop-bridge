#!/usr/bin/env python3
"""Zero-dependency Python stdio MCP server for controlling Linux Codex Desktop via official CLI/RPC.

Uses strictly official OpenAI Codex interfaces and read-only local state:
- Official `codex queue` CLI (drives the live Codex Desktop UI with native Browser Use & Computer Use)
- Official `codex app-server --stdio` JSON-RPC v2 (projects, threads, models, skills, Plan mode, Goals, quotas)
- Read-only ~/.codex SQLite/JSONL inspection (zero credential access, zero Electron/CDP patching).
"""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from typing import Any

SERVER_INFO = {"name": "codex-desktop-bridge", "version": "2.5.0"}
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
PANEL_URI = "ui://codex-desktop/panel.html"
MIME_MCP_APP = "text/html;profile=mcp-app"
UI_PANEL_PATH = Path(__file__).resolve().parent / "ui" / "panel.html"

RESOURCES: list[dict[str, Any]] = [
    {
        "uri": PANEL_URI,
        "name": "Codex Desktop Panel",
        "description": "Live side-pane and global control panel for local Codex Desktop: 5h/weekly quotas, projects, threads, model/Plan/Goal controls, and direct message composer.",
        "mimeType": MIME_MCP_APP,
        "_meta": {"ui": {"prefersBorder": False}},
    }
]

QUEUED_RE = re.compile(r"Queued message\s+([0-9a-fA-F-]+)\s+for thread\s+([0-9a-fA-F-]+)")
EFFORT_ENUM = ["low", "medium", "high", "xhigh", "max", "ultra", "persistent"]
_SNAPSHOT_CACHE: dict[str, Any] = {"ts": 0.0, "quota": None, "models": None, "skills": None, "projects": None}


def get_codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser()


TOOLS: list[dict[str, Any]] = [
    {
        "name": "codex_desktop_open_panel",
        "description": (
            "Open the optional interactive Codex Desktop control panel in the Antigravity side pane or sidebar "
            "(opt-in: only call when the user explicitly asks to open the panel; normal actions sync directly to "
            "the native Codex Desktop app without needing this panel)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 40},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
        "_meta": {
            "ui": {"resourceUri": PANEL_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {"type": "aux_pane", "title": "Codex Desktop"},
                    {"type": "global", "title": "Codex Desktop"},
                ]
            },
        },
    },
    {
        "name": "codex_desktop_app_snapshot",
        "description": "App-only tool: fetch live health, cached 5h/weekly quotas, projects, models, skills, and desktop threads for the panel.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "force_quota": {"type": "boolean", "default": False},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 40},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "codex_desktop_check_update",
        "description": "App-only tool: check GitHub Releases for newer codex-desktop-bridge versions and check local Codex CLI version against npm latest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manual": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "codex_desktop_install_update",
        "description": "App-only tool: download, SHA-256 verify, and install the selected GitHub Release of codex-desktop-bridge into the installed plugin directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "version": {"type": "string", "description": "Exact target semver version shown in the update banner."},
            },
            "required": ["version"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "codex_desktop_health",
        "description": (
            "Check local Linux Codex Desktop readiness: whether Codex Desktop is running, "
            "detected official `codex` CLI binary and version, state/queue DB availability, "
            "and count of visible desktop projects and threads."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_get_quota",
        "description": (
            "Read official Codex 5-hour sliding window quota and 7-day weekly quota via "
            "official `codex app-server --stdio` (`account/rateLimits/read`), including "
            "remaining percent, used percent, reset timestamp/countdown, and plan type. "
            "Zero token cost; ideal before planning large workloads."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_list_projects",
        "description": (
            "List projects currently opened in the Codex Desktop sidebar via official "
            "`codex app-server` (`project/list`), including `project_id`, `name`, `roots`, "
            "and existing desktop thread count per project."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional case-insensitive filter on project name or root path."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_open_project",
        "description": (
            "Open (register) a local directory as a Project in Codex Desktop via official "
            "`codex app-server` (`project/create`). Idempotent: if a project with the same "
            "root directory already exists, returns the existing project instead of duplicating it."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "description": "Absolute path to an existing local directory."},
                "name": {"type": "string", "description": "Optional display name in Codex Desktop (defaults to directory basename)."},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_list_models",
        "description": (
            "List official available Codex models and supported reasoning efforts via "
            "`codex app-server` (`model/list`), plus defaults from ~/.codex/config.toml."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_list_skills",
        "description": (
            "List installed Codex Skills available to Codex Desktop (global ~/.codex/skills and optional cwd) "
            "via official `codex app-server` (`skills/list`)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cwd": {"type": "string", "description": "Optional project directory to include workspace skills."},
                "query": {"type": "string", "description": "Optional case-insensitive filter on skill name/description."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_list_threads",
        "description": (
            "List existing conversations in Codex Desktop (read-only from ~/.codex/state_*.sqlite). "
            "Supports filtering by `project_id`, `cwd`, or `query`. Use this before reading or sending "
            "follow-up messages to an existing desktop conversation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional filter matching title, name, cwd, or thread_id."},
                "cwd": {"type": "string", "description": "Optional project directory substring filter."},
                "project_id": {"type": "string", "description": "Optional Codex Desktop project ID (from codex_desktop_list_projects)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
                "include_archived": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_create_thread",
        "description": (
            "Create a brand-new Codex Desktop conversation (`source='vscode'`) inside a project directory "
            "via official `codex app-server` (`thread/start` + initial `turn/start` + optional `thread/name/set` "
            "and `thread/goal/set`). Automatically associates with a matching Codex Desktop project (or opens "
            "one when `ensure_project=true`). Supports selecting model, reasoning effort, Plan mode, skills, "
            "Fast tier, and Goal in one call. Subsequent messages can be queued to the live Desktop UI via "
            "`codex_desktop_send_message`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cwd": {"type": "string", "minLength": 1, "description": "Project working directory for the new thread."},
                "prompt": {"type": "string", "minLength": 1, "description": "Initial prompt to start and persist the new thread."},
                "project_id": {"type": "string", "description": "Optional explicit Codex Desktop project ID."},
                "ensure_project": {
                    "type": "boolean",
                    "default": True,
                    "description": "When project_id is omitted, match or open a Codex Desktop project for `cwd` so the thread groups cleanly in the sidebar.",
                },
                "project_name": {"type": "string", "description": "Optional display name if a new project is opened for `cwd`."},
                "name": {"type": "string", "description": "Optional custom thread name shown in Codex Desktop."},
                "model": {"type": "string", "description": "Optional model ID (from codex_desktop_list_models)."},
                "effort": {"type": "string", "enum": EFFORT_ENUM},
                "mode": {
                    "type": "string",
                    "enum": ["default", "plan"],
                    "default": "default",
                    "description": "'plan' enables Codex Plan Mode; 'default' is standard mode.",
                },
                "service_tier": {"type": "string", "enum": ["default", "fast"]},
                "skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of Codex skill names to attach.",
                },
                "goal_objective": {"type": "string", "description": "Optional Goal objective to attach immediately."},
                "goal_token_budget": {"type": "integer", "minimum": 1},
                "sandbox": {
                    "type": "string",
                    "enum": ["read-only", "workspace-write", "danger-full-access"],
                    "default": "danger-full-access",
                },
                "timeout_seconds": {"type": "integer", "minimum": 15, "maximum": 600, "default": 180},
            },
            "required": ["cwd", "prompt"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
    },
    {
        "name": "codex_desktop_configure_thread",
        "description": (
            "Update settings on an existing Codex Desktop thread via official `codex app-server` "
            "(`thread/settings/update` and/or `thread/name/set`): switch model, reasoning effort, "
            "Plan/Default mode, Fast tier, or thread name."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 1},
                "model": {"type": "string"},
                "effort": {"type": "string", "enum": EFFORT_ENUM},
                "mode": {"type": "string", "enum": ["default", "plan"]},
                "service_tier": {"type": "string", "enum": ["default", "fast"]},
                "name": {"type": "string"},
            },
            "required": ["thread_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_set_goal",
        "description": (
            "Get, set, or clear the native Goal on a Codex Desktop thread via official "
            "`thread/goal/get`, `thread/goal/set`, and `thread/goal/clear` RPCs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 1},
                "action": {"type": "string", "enum": ["get", "set", "clear"], "default": "set"},
                "objective": {"type": "string", "description": "Goal objective text (required for action='set')."},
                "status": {"type": "string", "enum": ["active", "paused", "blocked", "complete"], "default": "active"},
                "token_budget": {"type": "integer", "minimum": 1},
            },
            "required": ["thread_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_send_message",
        "description": (
            "Send a message into an existing Codex Desktop conversation. "
            "By default (`delivery='queue'`), uses official `codex queue` so the live Codex Desktop app "
            "executes it visibly in its UI with native Browser Use and Computer Use. "
            "If `model`/`effort`/`mode`/`service_tier` are supplied, updates thread settings first; "
            "if `skills` are supplied in queue mode, prefixes `$skill` mentions. "
            "Set `delivery='app_server'` to run a synchronous turn directly via `codex app-server`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 1},
                "message": {"type": "string", "minLength": 1},
                "cwd": {"type": "string"},
                "delivery": {"type": "string", "enum": ["queue", "app_server"], "default": "queue"},
                "model": {"type": "string"},
                "effort": {"type": "string", "enum": EFFORT_ENUM},
                "mode": {"type": "string", "enum": ["default", "plan"]},
                "service_tier": {"type": "string", "enum": ["default", "fast"]},
                "skills": {"type": "array", "items": {"type": "string"}},
                "wait_seconds": {"type": "integer", "minimum": 0, "maximum": 300, "default": 0},
            },
            "required": ["thread_id", "message"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
    },
    {
        "name": "codex_desktop_read_thread",
        "description": (
            "Read existing conversation turns, latest assistant reply, live status (queued / running / idle), "
            "project association, and current Goal (if any) of a Codex Desktop thread (read-only)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 1},
                "last_turns": {"type": "integer", "minimum": 1, "maximum": 50, "default": 5},
                "max_chars": {"type": "integer", "minimum": 500, "maximum": 50000, "default": 12000},
            },
            "required": ["thread_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_export_thread",
        "description": (
            "Export a Codex Desktop thread's metadata, Goal, live context usage, and conversation history "
            "as clean Markdown. Optionally saves directly to `output_path`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 8},
                "output_path": {"type": "string", "description": "Optional absolute file path to write the exported Markdown."},
                "max_turns": {"type": "integer", "minimum": 1, "maximum": 500, "default": 200},
                "max_chars_per_message": {"type": "integer", "minimum": 500, "maximum": 50000, "default": 24000},
            },
            "required": ["thread_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "codex_desktop_compact_thread",
        "description": (
            "Trigger official Codex manual context compaction (`thread/compact/start`) on an idle "
            "Codex Desktop thread to reduce context window usage."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "thread_id": {"type": "string", "minLength": 8},
                "wait_seconds": {"type": "integer", "minimum": 0, "maximum": 180, "default": 90},
            },
            "required": ["thread_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    },
]


def _subprocess_kwargs() -> dict[str, Any]:
    if sys.platform == "win32":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {}


def _codex_cmd(exe: str, *extra: str) -> list[str]:
    if sys.platform == "win32" and Path(exe).suffix.lower() in (".cmd", ".bat"):
        return ["cmd", "/c", exe, *extra]
    return [exe, *extra]


def _windows_store_codex_bins() -> list[str]:
    if sys.platform != "win32":
        return []
    found: list[str] = []
    try:
        import winreg
        subkey = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as key:
            count, _, _ = winreg.QueryInfoKey(key)
            for idx in range(count):
                pkg = winreg.EnumKey(key, idx)
                if not pkg.startswith("OpenAI.Codex_"):
                    continue
                try:
                    with winreg.OpenKey(key, pkg, 0, winreg.KEY_READ) as pkey:
                        root_dir, _ = winreg.QueryValueEx(pkey, "PackageRootFolder")
                    cli = Path(root_dir) / "app" / "resources" / "codex.exe"
                    if cli.is_file():
                        found.append(str(cli))
                except OSError:
                    continue
    except OSError:
        pass
    return sorted(found, reverse=True)


def _windows_desktop_codex_bins() -> list[str]:
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if not local:
        return []
    root = Path(local) / "OpenAI" / "Codex" / "bin"
    found: list[tuple[int, str]] = []
    try:
        for folder in root.iterdir():
            if not re.fullmatch(r"[0-9a-fA-F]{16}", folder.name):
                continue
            cli = folder / "codex.exe"
            if cli.is_file():
                try:
                    found.append((cli.stat().st_mtime_ns, str(cli)))
                except OSError:
                    continue
    except OSError:
        return []
    return [p for _, p in sorted(found, reverse=True)]


def _is_runnable(path: str) -> bool:
    if not path or not os.path.isfile(path):
        return False
    if sys.platform == "win32":
        return Path(path).suffix.lower() in (".exe", ".cmd", ".bat", ".com")
    return os.access(path, os.X_OK)


def _find_codex_bin() -> str | None:
    env_bin = os.environ.get("CODEX_BIN", "").strip()
    if _is_runnable(env_bin):
        return env_bin
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "").strip()
        appdata = os.environ.get("APPDATA", "").strip()
        candidates: list[str] = [
            shutil.which("codex.exe") or "",
            shutil.which("codex") or "",
            shutil.which("codex.cmd") or "",
            str(get_codex_home() / "packages" / "standalone" / "current" / "bin" / "codex.exe"),
        ]
        if local:
            candidates.append(str(Path(local) / "Programs" / "OpenAI" / "Codex" / "bin" / "codex.exe"))
        if appdata:
            candidates.append(str(Path(appdata) / "npm" / "codex.cmd"))
        if local:
            candidates.append(str(Path(local) / "pnpm" / "codex.cmd"))
        candidates.extend(_windows_store_codex_bins())
        candidates.extend(_windows_desktop_codex_bins())
    elif sys.platform == "darwin":
        candidates = [
            shutil.which("codex") or "",
            str(get_codex_home() / "packages" / "standalone" / "current" / "bin" / "codex"),
            str(Path.home() / ".local" / "bin" / "codex"),
            "/opt/homebrew/bin/codex",
            "/usr/local/bin/codex",
            str(Path.home() / "Applications" / "Codex.app" / "Contents" / "Resources" / "codex"),
            "/Applications/Codex.app/Contents/Resources/codex",
        ]
    else:
        candidates = [
            str(Path.home() / ".local" / "bin" / "codex"),
            shutil.which("codex") or "",
            str(get_codex_home() / "packages" / "standalone" / "current" / "bin" / "codex"),
            "/usr/local/bin/codex",
            "/home/linuxbrew/.linuxbrew/bin/codex",
            "/opt/codex-desktop/resources/codex",
        ]
    for path in candidates:
        if _is_runnable(path):
            return path
    return None


def _read_config_defaults() -> dict[str, str]:
    cfg = get_codex_home() / "config.toml"
    out = {"model": "", "reasoning_effort": "", "service_tier": ""}
    if not cfg.is_file():
        return out
    try:
        for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s.startswith("["):
                break
            m = re.match(r'^(model|model_reasoning_effort|service_tier)\s*=\s*"([^"]+)"', s)
            if m:
                key = "reasoning_effort" if m.group(1) == "model_reasoning_effort" else m.group(1)
                out[key] = m.group(2)
    except OSError:
        pass
    return out


def _find_db(pattern: str) -> Path | None:
    candidates = sorted(get_codex_home().glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0] if candidates else None


def _connect_ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5.0)


def _norm_path(path_str: str) -> str:
    return os.path.normpath(os.path.abspath(os.path.expanduser(path_str)))


def _is_desktop_running() -> tuple[bool, list[str]]:
    matches: list[str] = []
    try:
        if sys.platform == "win32":
            proc = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
                **_subprocess_kwargs(),
            )
            for line in proc.stdout.splitlines():
                low = line.lower()
                if '"codex.exe"' in low or '"chatgpt.exe"' in low:
                    matches.append(line.strip())
        else:
            proc = subprocess.run(
                ["ps", "-eo", "pid,args"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            for line in proc.stdout.splitlines():
                if "--type=" in line:
                    continue
                if "/opt/codex-desktop/ChatGPT" in line or "--class=codex-desktop" in line:
                    matches.append(line.strip())
                elif "Codex.app/Contents/MacOS/" in line or "ChatGPT.app/Contents/MacOS/" in line:
                    matches.append(line.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return (len(matches) > 0, matches[:3])


def _queued_counts_by_thread() -> dict[str, int]:
    qdb = _find_db("queue_*.sqlite")
    if not qdb or not qdb.is_file():
        return {}
    counts: dict[str, int] = {}
    try:
        with _connect_ro(qdb) as con:
            cols = [r[1] for r in con.execute("PRAGMA table_info(queued_items)")]
            tcol = next((c for c in ("thread_id", "conversation_id", "session_id") if c in cols), None)
            if tcol:
                for tid, cnt in con.execute(f"SELECT {tcol}, COUNT(*) FROM queued_items GROUP BY {tcol}"):
                    if tid:
                        counts[str(tid)] = int(cnt)
    except sqlite3.Error:
        pass
    return counts


def _fmt_ts(epoch: Any) -> str:
    if epoch is None:
        return ""
    try:
        val = float(epoch)
        if val > 1e12:
            val /= 1000.0
        return datetime.fromtimestamp(val).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return ""


def _fmt_countdown(resets_at: Any) -> str:
    if resets_at is None:
        return ""
    try:
        secs = max(0, int(float(resets_at) - time.time()))
        days, rem = divmod(secs, 86400)
        hours, rem = divmod(rem, 3600)
        mins = rem // 60
        if days > 0:
            return f"{days}d {hours}h {mins}m"
        if hours > 0:
            return f"{hours}h {mins}m"
        return f"{mins}m"
    except (TypeError, ValueError):
        return ""


def _table_columns(con: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def _get_thread_row(thread_id: str) -> dict[str, Any] | None:
    db = _find_db("state_*.sqlite")
    if not db:
        return None
    with _connect_ro(db) as con:
        con.row_factory = sqlite3.Row
        cols = _table_columns(con, "threads")
        want = [
            c for c in (
                "id", "rollout_path", "title", "name", "source", "cwd",
                "model", "reasoning_effort", "archived", "created_at",
                "updated_at", "tokens_used", "project_id",
            )
            if c in cols
        ]
        row = con.execute(f"SELECT {', '.join(want)} FROM threads WHERE id = ?", (thread_id,)).fetchone()
        return dict(row) if row else None


def _get_goal_from_db(thread_id: str) -> dict[str, Any] | None:
    gdb = _find_db("goals_*.sqlite")
    if not gdb or not gdb.is_file():
        return None
    try:
        with _connect_ro(gdb) as con:
            con.row_factory = sqlite3.Row
            row = con.execute("SELECT * FROM thread_goals WHERE thread_id = ?", (thread_id,)).fetchone()
            return dict(row) if row else None
    except sqlite3.Error:
        return None


MAX_ROLLOUT_PLAIN_BYTES = 50 * 1024 * 1024
MAX_ROLLOUT_ZST_BYTES = 100 * 1024 * 1024


def _decompress_zst_lines(zst_path: Path) -> list[str]:
    try:
        if zst_path.stat().st_size > MAX_ROLLOUT_ZST_BYTES:
            return []
        zstd_bin = shutil.which("zstd")
        if zstd_bin:
            p = subprocess.run(
                [zstd_bin, "-dc", str(zst_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
                **_subprocess_kwargs(),
            )
            return p.stdout.splitlines() if p.returncode == 0 else []
        try:
            from compression import zstd as py_zstd  # type: ignore[import-not-found]
            return py_zstd.decompress(zst_path.read_bytes()).decode("utf-8", errors="replace").splitlines()
        except ImportError:
            return []
    except (OSError, subprocess.SubprocessError, ValueError):
        return []


def _read_rollout_lines(rollout_path_str: str) -> list[str]:
    if not rollout_path_str:
        return []
    path = Path(rollout_path_str)
    if path.is_file():
        if path.suffix == ".zst":
            return _decompress_zst_lines(path)
        try:
            size = path.stat().st_size
            if size > MAX_ROLLOUT_PLAIN_BYTES:
                with path.open("rb") as f:
                    f.seek(size - MAX_ROLLOUT_PLAIN_BYTES)
                    f.readline()  # discard partial first line
                    return f.read().decode("utf-8", errors="replace").splitlines()
            return path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return []
    zst_path = Path(f"{rollout_path_str}.zst")
    if zst_path.is_file():
        return _decompress_zst_lines(zst_path)
    return []


def _extract_message_text(payload: dict[str, Any]) -> tuple[str | None, str]:
    content = payload.get("content")
    role = payload.get("role")
    if not isinstance(content, list):
        return (role, "")
    texts: list[str] = []
    inferred_role = role
    for part in content:
        if not isinstance(part, dict):
            continue
        ptype = part.get("type")
        text = part.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        if ptype == "input_text":
            stripped = text.lstrip()
            if stripped.startswith("<codex_apps_client_time_context>") or stripped.startswith("<environment_context>"):
                continue
            inferred_role = inferred_role or "user"
            texts.append(text.strip())
        elif ptype == "output_text":
            inferred_role = inferred_role or "assistant"
            texts.append(text.strip())
    return (inferred_role, "\n".join(texts).strip())


TERMINAL_TURN_EVENTS = frozenset({"task_complete", "turn_aborted", "turn_failed", "task_failed", "turn_cancelled"})


def _parse_rollout(lines: list[str], *, max_chars: int = 12000) -> dict[str, Any]:
    messages: list[dict[str, Any]] = []
    task_started = 0
    task_complete = 0
    turn_aborted = 0
    turn_ended = 0
    in_turn = False
    last_turn_outcome = "idle"
    last_event_type = ""
    context_usage: dict[str, Any] | None = None
    compaction_count = 0
    for idx, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        ev_type = obj.get("type")
        payload = obj.get("payload")
        if ev_type == "event_msg" and isinstance(payload, dict):
            ptype = str(payload.get("type") or "")
            last_event_type = ptype
            if ptype == "task_started":
                task_started += 1
                in_turn = True
                last_turn_outcome = "running"
            elif ptype in TERMINAL_TURN_EVENTS:
                in_turn = False
                turn_ended += 1
                if ptype == "task_complete":
                    task_complete += 1
                    last_turn_outcome = "completed"
                else:
                    turn_aborted += 1
                    last_turn_outcome = "aborted"
            elif ptype == "context_compacted":
                compaction_count += 1
            elif ptype == "token_count":
                info = payload.get("info")
                if isinstance(info, dict):
                    win = info.get("model_context_window")
                    last_u = info.get("last_token_usage")
                    if isinstance(win, int) and win > 0 and isinstance(last_u, dict):
                        used = last_u.get("total_tokens")
                        if not isinstance(used, int):
                            used = int(last_u.get("input_tokens") or 0) + int(last_u.get("output_tokens") or 0)
                        pct = round(min(100.0, max(0.0, used * 100.0 / win)), 1)
                        context_usage = {
                            "used_tokens": used,
                            "context_window": win,
                            "remaining_tokens": max(0, win - used),
                            "used_percent": pct,
                            "warning_level": "critical" if pct >= 85.0 else ("warn" if pct >= 70.0 else "ok"),
                            "compaction_count": compaction_count,
                        }
        elif ev_type == "response_item" and isinstance(payload, dict) and payload.get("type") == "message":
            role, text = _extract_message_text(payload)
            if role in ("user", "assistant") and text:
                clipped = text if len(text) <= max_chars else (text[:max_chars] + "\n...[truncated]")
                messages.append({"line": idx, "role": role, "text": clipped})

    last_assistant = next((m["text"] for m in reversed(messages) if m["role"] == "assistant"), "")
    last_user = next((m["text"] for m in reversed(messages) if m["role"] == "user"), "")
    return {
        "line_count": len(lines),
        "task_started_count": task_started,
        "task_complete_count": task_complete,
        "turn_aborted_count": turn_aborted,
        "turn_ended_count": turn_ended,
        "in_turn": in_turn,
        "last_turn_outcome": last_turn_outcome,
        "last_event_type": last_event_type,
        "context_usage": context_usage,
        "messages": messages,
        "last_user_message": last_user,
        "last_assistant_reply": last_assistant,
    }


_ROLLOUT_PARSE_CACHE: dict[tuple[str, int, int, int], dict[str, Any]] = {}
_ROLLOUT_CACHE_MAX_ENTRIES = 64


def _resolve_rollout_file(rollout_path_str: str) -> Path | None:
    if not rollout_path_str:
        return None
    path = Path(rollout_path_str)
    if path.is_file():
        return path
    zst_path = Path(f"{rollout_path_str}.zst")
    if zst_path.is_file():
        return zst_path
    return None


def _parse_rollout_path(rollout_path_str: str, *, max_chars: int = 12000) -> dict[str, Any]:
    actual = _resolve_rollout_file(rollout_path_str)
    if actual is None:
        return _parse_rollout([], max_chars=max_chars)
    try:
        st = actual.stat()
        cache_key = (str(actual), st.st_mtime_ns, st.st_size, max_chars)
    except OSError:
        return _parse_rollout([], max_chars=max_chars)
    cached = _ROLLOUT_PARSE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    parsed = _parse_rollout(_read_rollout_lines(str(actual)), max_chars=max_chars)
    if len(_ROLLOUT_PARSE_CACHE) >= _ROLLOUT_CACHE_MAX_ENTRIES:
        _ROLLOUT_PARSE_CACHE.pop(next(iter(_ROLLOUT_PARSE_CACHE)))
    _ROLLOUT_PARSE_CACHE[cache_key] = parsed
    return parsed


class AppServerSession:
    """Short-lived official `codex app-server --stdio` RPC session."""

    def __init__(self, *, experimental: bool = True) -> None:
        self.experimental = experimental
        self.proc: subprocess.Popen[str] | None = None
        self._next_id = 1

    def __enter__(self) -> "AppServerSession":
        exe = _find_codex_bin()
        if not exe:
            raise RuntimeError("Official `codex` CLI binary not found.")
        self.proc = subprocess.Popen(
            _codex_cmd(exe, "app-server", "--stdio"),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            **_subprocess_kwargs(),
        )
        init_params: dict[str, Any] = {
            "clientInfo": {"name": SERVER_INFO["name"], "version": SERVER_INFO["version"]},
        }
        if self.experimental:
            init_params["capabilities"] = {"experimentalApi": True}
        self.request("initialize", init_params, timeout=20.0)
        self.notify("initialized", {})
        return self

    def __exit__(self, *_exc: Any) -> None:
        if self.proc:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
            except OSError:
                pass
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:
                try:
                    self.proc.kill()
                except OSError:
                    pass
            self.proc = None

    def notify(self, method: str, params: dict[str, Any]) -> None:
        assert self.proc and self.proc.stdin
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params}) + "\n")
        self.proc.stdin.flush()

    def request(self, method: str, params: dict[str, Any] | None = None, *, timeout: float = 30.0) -> Any:
        assert self.proc and self.proc.stdin and self.proc.stdout
        rid = self._next_id
        self._next_id += 1
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}) + "\n")
        self.proc.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                stderr_tail = (self.proc.stderr.read() if self.proc.stderr else "")[-600:]
                raise RuntimeError(f"codex app-server closed waiting for {method}. stderr: {stderr_tail}")
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("id") == rid:
                if "error" in msg and msg["error"] is not None:
                    raise RuntimeError(f"{method} failed: {json.dumps(msg['error'], ensure_ascii=False)}")
                return msg.get("result")
        raise TimeoutError(f"Timed out waiting for {method} after {timeout}s")

    def wait_turn_complete(self, *, timeout: float = 180.0) -> dict[str, Any]:
        assert self.proc and self.proc.stdout
        deadline = time.monotonic() + timeout
        assistant_chunks: list[str] = []
        last_item_text = ""
        while time.monotonic() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            method = msg.get("method")
            params = msg.get("params") or {}
            if method == "item/agentMessage/delta":
                delta = params.get("delta")
                if isinstance(delta, str):
                    assistant_chunks.append(delta)
            elif method == "item/completed":
                item = params.get("item") or {}
                if isinstance(item, dict) and item.get("type") == "agentMessage":
                    txt = item.get("text")
                    if isinstance(txt, str) and txt.strip():
                        last_item_text = txt.strip()
            elif method == "turn/completed":
                turn = params.get("turn") or {}
                return {
                    "status": turn.get("status", "completed"),
                    "turn_id": turn.get("id"),
                    "error": turn.get("error"),
                    "reply": last_item_text or "".join(assistant_chunks).strip(),
                }
        raise TimeoutError(f"Timed out waiting for turn/completed after {timeout}s")

    def wait_compaction_complete(self, *, timeout: float = 90.0) -> dict[str, Any]:
        assert self.proc and self.proc.stdout
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            method = msg.get("method")
            params = msg.get("params") or {}
            if method == "thread/compacted":
                return {"status": "compacted"}
            if method == "item/completed":
                item = params.get("item") or {}
                if isinstance(item, dict) and item.get("type") == "contextCompaction":
                    return {"status": "compacted"}
            elif method == "turn/completed":
                turn = params.get("turn") or {}
                return {"status": turn.get("status", "compacted"), "error": turn.get("error")}
        return {"status": "timeout"}


def _resolve_skills(app: AppServerSession, skill_names: list[str], cwd: str | None) -> tuple[list[dict[str, Any]], list[str]]:
    if not skill_names:
        return ([], [])
    params: dict[str, Any] = {}
    if cwd and os.path.isdir(cwd):
        params["cwds"] = [cwd]
    res = app.request("skills/list", params, timeout=20.0) or {}
    catalog: dict[str, dict[str, Any]] = {}
    for group in res.get("data") or []:
        for sk in group.get("skills") or []:
            name = str(sk.get("name") or "")
            if name:
                catalog[name.lower()] = sk
    inputs: list[dict[str, Any]] = []
    missing: list[str] = []
    for raw in skill_names:
        key = raw.strip().lstrip("$").lower()
        found = catalog.get(key)
        if found and found.get("path"):
            inputs.append({"type": "skill", "name": found["name"], "path": found["path"]})
        else:
            missing.append(raw)
    return (inputs, missing)


def _find_or_create_project(app: AppServerSession, dir_path: str, name: str | None = None, *, create: bool = True) -> dict[str, Any] | None:
    abs_path = _norm_path(dir_path)
    raw = app.request("project/list", {}, timeout=20.0) or {}
    for proj in raw.get("data") or []:
        roots = [(_norm_path(r.get("path") or "")) for r in (proj.get("roots") or []) if isinstance(r, dict) and r.get("path")]
        if abs_path in roots:
            return {
                "created": False,
                "project_id": proj.get("id"),
                "name": proj.get("name"),
                "roots": roots,
            }
    if not create:
        return None
    if not os.path.isdir(abs_path):
        raise ValueError(f"Directory does not exist: {abs_path}")
    display_name = (name or "").strip() or os.path.basename(abs_path) or abs_path
    idem = "cdb-" + hashlib.sha256(abs_path.encode("utf-8")).hexdigest()[:24]
    res = app.request(
        "project/create",
        {"idempotencyKey": idem, "name": display_name, "roots": [{"path": abs_path}]},
        timeout=20.0,
    ) or {}
    proj = res.get("project") or res
    roots = [r.get("path") for r in (proj.get("roots") or []) if isinstance(r, dict) and r.get("path")]
    return {
        "created": True,
        "project_id": proj.get("id"),
        "name": proj.get("name") or display_name,
        "roots": roots or [abs_path],
    }


def _build_collaboration_mode(mode: str, model: str | None, effort: str | None) -> dict[str, Any]:
    effective_model = (model or "").strip() or _read_config_defaults().get("model") or "gpt-6.1-terra"
    settings: dict[str, Any] = {"model": effective_model, "developer_instructions": None}
    if effort:
        settings["reasoning_effort"] = effort
    return {"mode": mode, "settings": settings}


def tool_health(_args: dict[str, Any]) -> dict[str, Any]:
    codex_bin = _find_codex_bin()
    codex_version = ""
    if codex_bin:
        try:
            p = subprocess.run(
                _codex_cmd(codex_bin, "--version"),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
                **_subprocess_kwargs(),
            )
            codex_version = (p.stdout or p.stderr).strip()
        except (OSError, subprocess.SubprocessError) as exc:
            codex_version = f"error: {exc}"
    desktop_running, desktop_procs = _is_desktop_running()
    state_db = _find_db("state_*.sqlite")
    queue_db = _find_db("queue_*.sqlite")
    desktop_thread_count = 0
    if state_db:
        try:
            with _connect_ro(state_db) as con:
                row = con.execute("SELECT COUNT(*) FROM threads WHERE source = 'vscode'").fetchone()
                desktop_thread_count = int(row[0]) if row else 0
        except sqlite3.Error:
            pass
    return {
        "ok": bool(codex_bin and state_db and desktop_running),
        "desktop_running": desktop_running,
        "desktop_processes": desktop_procs,
        "codex_bin": codex_bin,
        "codex_version": codex_version,
        "defaults": _read_config_defaults(),
        "codex_home": str(get_codex_home()),
        "state_db": str(state_db) if state_db else None,
        "queue_db": str(queue_db) if queue_db else None,
        "desktop_thread_count": desktop_thread_count,
        "mechanism": "official `codex queue` + official `codex app-server --stdio` + read-only ~/.codex",
    }


def tool_get_quota(_args: dict[str, Any]) -> dict[str, Any]:
    with AppServerSession() as app:
        raw = app.request("account/rateLimits/read", {}, timeout=20.0) or {}
    rl = raw.get("rateLimits") or {}

    def fmt_window(win: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(win, dict):
            return None
        used = win.get("usedPercent")
        remaining = (100 - used) if isinstance(used, (int, float)) else None
        mins = win.get("windowDurationMins")
        resets_at = win.get("resetsAt")
        return {
            "window_minutes": mins,
            "window_hours": round(mins / 60, 1) if isinstance(mins, (int, float)) else None,
            "used_percent": used,
            "remaining_percent": remaining,
            "resets_at": _fmt_ts(resets_at),
            "resets_in": _fmt_countdown(resets_at),
        }

    return {
        "plan_type": rl.get("planType"),
        "ordinary_usage_allowed": raw.get("ordinaryUsageAllowed"),
        "rate_limit_reached_type": rl.get("rateLimitReachedType"),
        "five_hour_window": fmt_window(rl.get("primary")),
        "weekly_window": fmt_window(rl.get("secondary")),
        "credits": rl.get("credits"),
        "source": "official codex app-server account/rateLimits/read",
    }


def tool_list_projects(args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query") or "").strip().lower()
    with AppServerSession() as app:
        raw = app.request("project/list", {}, timeout=20.0) or {}

    thread_counts_by_pid: dict[str, int] = {}
    thread_counts_by_cwd: dict[str, int] = {}
    db = _find_db("state_*.sqlite")
    if db:
        try:
            with _connect_ro(db) as con:
                cols = _table_columns(con, "threads")
                if "project_id" in cols:
                    for pid, cnt in con.execute("SELECT project_id, COUNT(*) FROM threads WHERE source='vscode' AND project_id IS NOT NULL GROUP BY project_id"):
                        thread_counts_by_pid[str(pid)] = int(cnt)
                for cwd, cnt in con.execute("SELECT cwd, COUNT(*) FROM threads WHERE source='vscode' GROUP BY cwd"):
                    if cwd:
                        thread_counts_by_cwd[_norm_path(str(cwd))] = int(cnt)
        except sqlite3.Error:
            pass

    projects: list[dict[str, Any]] = []
    for p in raw.get("data") or []:
        pid = str(p.get("id") or "")
        name = str(p.get("name") or "")
        roots = [r.get("path") for r in (p.get("roots") or []) if isinstance(r, dict) and r.get("path")]
        if query and not (query in name.lower() or query in pid.lower() or any(query in r.lower() for r in roots)):
            continue
        root_thread_cnt = sum(thread_counts_by_cwd.get(_norm_path(r), 0) for r in roots)
        projects.append({
            "project_id": pid,
            "name": name,
            "roots": roots,
            "thread_count": max(thread_counts_by_pid.get(pid, 0), root_thread_cnt),
            "updated_at": _fmt_ts(p.get("recencyAt") or p.get("updatedAt")),
        })

    return {"count": len(projects), "projects": projects}


def tool_open_project(args: dict[str, Any]) -> dict[str, Any]:
    raw_path = str(args.get("path") or "").strip()
    if not raw_path:
        raise ValueError("`path` is required")
    name = str(args.get("name") or "").strip() or None
    with AppServerSession() as app:
        res = _find_or_create_project(app, raw_path, name, create=True)
    return res or {"created": False}


def tool_list_models(_args: dict[str, Any]) -> dict[str, Any]:
    with AppServerSession() as app:
        raw = app.request("model/list", {}, timeout=20.0) or {}
    models = []
    for m in raw.get("data") or []:
        efforts = m.get("supportedReasoningEfforts") or []
        effort_names = [e.get("reasoningEffort") if isinstance(e, dict) else str(e) for e in efforts]
        models.append({
            "id": m.get("id") or m.get("model"),
            "display_name": m.get("displayName"),
            "default_effort": m.get("defaultReasoningEffort"),
            "supported_efforts": effort_names,
            "is_default": bool(m.get("isDefault")),
        })
    return {"configured_defaults": _read_config_defaults(), "count": len(models), "models": models}


def tool_list_skills(args: dict[str, Any]) -> dict[str, Any]:
    cwd = str(args.get("cwd") or "").strip()
    query = str(args.get("query") or "").strip().lower()
    params: dict[str, Any] = {}
    if cwd and os.path.isdir(cwd):
        params["cwds"] = [cwd]
    with AppServerSession() as app:
        raw = app.request("skills/list", params, timeout=20.0) or {}
    seen: set[str] = set()
    skills: list[dict[str, Any]] = []
    for grp in raw.get("data") or []:
        for sk in grp.get("skills") or []:
            name = str(sk.get("name") or "")
            if not name or name in seen:
                continue
            desc = str(sk.get("description") or "")
            if query and query not in name.lower() and query not in desc.lower():
                continue
            seen.add(name)
            skills.append({
                "name": name,
                "description": desc[:220],
                "path": sk.get("path"),
                "enabled": sk.get("enabled", True),
            })
    return {"count": len(skills), "skills": skills}


def tool_list_threads(args: dict[str, Any]) -> dict[str, Any]:
    db = _find_db("state_*.sqlite")
    if not db:
        return {"error": f"No state_*.sqlite found under {get_codex_home()}"}
    query = str(args.get("query") or "").strip().lower()
    cwd_filter = str(args.get("cwd") or "").strip().lower()
    project_filter = str(args.get("project_id") or "").strip()
    limit = max(1, min(100, int(args.get("limit") or 20)))
    include_archived = bool(args.get("include_archived", False))
    queued_map = _queued_counts_by_thread()

    with _connect_ro(db) as con:
        con.row_factory = sqlite3.Row
        cols = _table_columns(con, "threads")
        select_cols = [
            c for c in ("id", "title", "name", "cwd", "model", "reasoning_effort", "archived", "updated_at", "tokens_used", "project_id")
            if c in cols
        ]
        sql = f"SELECT {', '.join(select_cols)} FROM threads WHERE source = 'vscode' "
        if not include_archived and "archived" in cols:
            sql += "AND (archived IS NULL OR archived = 0) "
        sql += "ORDER BY updated_at DESC LIMIT 400"
        rows = con.execute(sql).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        rd = dict(r)
        tid = str(rd["id"])
        title = str(rd.get("title") or "").strip()
        name = str(rd.get("name") or "").strip()
        cwd = str(rd.get("cwd") or "")
        pid = str(rd.get("project_id") or "")
        if project_filter and pid != project_filter:
            continue
        if cwd_filter and cwd_filter not in cwd.lower():
            continue
        if query and not (query in title.lower() or query in name.lower() or query in cwd.lower() or query in tid.lower()):
            continue
        display_title = name or (title.splitlines()[0][:140] if title else "(untitled)")
        results.append({
            "thread_id": tid,
            "project_id": pid or None,
            "name": name or None,
            "title": display_title,
            "cwd": cwd,
            "model": rd.get("model"),
            "reasoning_effort": rd.get("reasoning_effort"),
            "updated_at": _fmt_ts(rd.get("updated_at")),
            "archived": bool(rd.get("archived")),
            "tokens_used": rd.get("tokens_used"),
            "queued_count": queued_map.get(tid, 0),
        })
        if len(results) >= limit:
            break

    desktop_running, _ = _is_desktop_running()
    return {"desktop_running": desktop_running, "count": len(results), "threads": results}


def tool_create_thread(args: dict[str, Any]) -> dict[str, Any]:
    cwd_raw = str(args.get("cwd") or "").strip()
    prompt = str(args.get("prompt") or "").strip()
    if not cwd_raw:
        raise ValueError("`cwd` is required.")
    cwd = _norm_path(cwd_raw)
    if not os.path.isdir(cwd):
        raise ValueError(f"Directory does not exist: {cwd}")
    if not prompt:
        raise ValueError("`prompt` is required to initialize and persist a new desktop thread.")

    project_id = str(args.get("project_id") or "").strip() or None
    ensure_project = bool(args.get("ensure_project", True))
    project_name = str(args.get("project_name") or "").strip() or None
    name = str(args.get("name") or "").strip()
    model = str(args.get("model") or "").strip() or None
    effort = str(args.get("effort") or "").strip() or None
    mode = str(args.get("mode") or "default").strip()
    service_tier = str(args.get("service_tier") or "").strip() or None
    sandbox = str(args.get("sandbox") or "danger-full-access").strip()
    skill_names = [str(s) for s in (args.get("skills") or []) if str(s).strip()]
    goal_objective = str(args.get("goal_objective") or "").strip()
    goal_budget = args.get("goal_token_budget")
    timeout_sec = max(15, min(600, int(args.get("timeout_seconds") or 180)))

    project_info = None
    with AppServerSession(experimental=True) as app:
        if not project_id and ensure_project:
            project_info = _find_or_create_project(app, cwd, project_name, create=True)
            if project_info:
                project_id = project_info.get("project_id")

        skill_inputs, missing_skills = _resolve_skills(app, skill_names, cwd)
        start_params: dict[str, Any] = {
            "cwd": cwd,
            "sandbox": sandbox,
            "approvalPolicy": "never",
            "ephemeral": False,
        }
        if project_id:
            start_params["projectId"] = project_id
        if model:
            start_params["model"] = model
        if service_tier:
            start_params["serviceTier"] = service_tier

        started = app.request("thread/start", start_params, timeout=25.0) or {}
        thread_obj = started.get("thread") or {}
        tid = thread_obj.get("id")
        if not tid:
            raise RuntimeError("codex app-server thread/start did not return a thread id.")

        eff_model = model or thread_obj.get("model")
        turn_input: list[dict[str, Any]] = list(skill_inputs) + [{"type": "text", "text": prompt}]
        turn_params: dict[str, Any] = {"threadId": tid, "input": turn_input}
        if mode == "plan":
            turn_params["collaborationMode"] = _build_collaboration_mode("plan", eff_model, effort)
        else:
            if model:
                turn_params["model"] = model
            if effort:
                turn_params["effort"] = effort
        if service_tier:
            turn_params["serviceTier"] = service_tier

        app.request("turn/start", turn_params, timeout=25.0)
        turn_outcome = app.wait_turn_complete(timeout=float(timeout_sec))

        if name:
            app.request("thread/name/set", {"threadId": tid, "name": name}, timeout=15.0)

        goal_res = None
        if goal_objective:
            gparams: dict[str, Any] = {
                "threadId": tid,
                "objective": goal_objective,
                "origin": "user",
                "status": "active",
            }
            if goal_budget is not None:
                gparams["tokenBudget"] = int(goal_budget)
            goal_res = app.request("thread/goal/set", gparams, timeout=15.0)

    return {
        "created": True,
        "thread_id": tid,
        "project_id": project_id,
        "project": project_info,
        "name": name or None,
        "cwd": cwd,
        "model": eff_model,
        "effort": effort,
        "mode": mode,
        "service_tier": service_tier,
        "skills_attached": [s["name"] for s in skill_inputs],
        "missing_skills": missing_skills,
        "goal": (goal_res or {}).get("goal") if isinstance(goal_res, dict) else None,
        "turn_status": turn_outcome.get("status"),
        "reply": turn_outcome.get("reply"),
        "note": "Created as source='vscode'. Follow-up messages can now be sent directly to Codex Desktop via codex_desktop_send_message.",
    }


def tool_configure_thread(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    row = _get_thread_row(thread_id)
    if not row:
        raise ValueError(f"Thread not found: {thread_id}")

    model = str(args.get("model") or "").strip() or None
    effort = str(args.get("effort") or "").strip() or None
    mode = str(args.get("mode") or "").strip() or None
    service_tier = str(args.get("service_tier") or "").strip() or None
    name = str(args.get("name") or "").strip() or None

    updated_fields: dict[str, Any] = {}
    with AppServerSession(experimental=True) as app:
        app.request("thread/resume", {"threadId": thread_id}, timeout=20.0)
        settings_params: dict[str, Any] = {"threadId": thread_id}
        if mode in ("plan", "default"):
            eff_model = model or row.get("model")
            eff_effort = effort or row.get("reasoning_effort")
            settings_params["collaborationMode"] = _build_collaboration_mode(mode, eff_model, eff_effort)
            updated_fields["mode"] = mode
        else:
            if model:
                settings_params["model"] = model
                updated_fields["model"] = model
            if effort:
                settings_params["effort"] = effort
                updated_fields["effort"] = effort
        if service_tier:
            settings_params["serviceTier"] = service_tier
            updated_fields["service_tier"] = service_tier

        if len(settings_params) > 1:
            app.request("thread/settings/update", settings_params, timeout=20.0)
        if name:
            app.request("thread/name/set", {"threadId": thread_id, "name": name}, timeout=15.0)
            updated_fields["name"] = name

    return {"ok": True, "thread_id": thread_id, "updated": updated_fields}


def tool_set_goal(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    action = str(args.get("action") or "set").strip()
    with AppServerSession(experimental=True) as app:
        if action == "get":
            res = app.request("thread/goal/get", {"threadId": thread_id}, timeout=15.0)
            return {"action": "get", "thread_id": thread_id, "goal": (res or {}).get("goal")}
        if action == "clear":
            res = app.request("thread/goal/clear", {"threadId": thread_id}, timeout=15.0)
            return {"action": "clear", "thread_id": thread_id, "result": res}
        objective = str(args.get("objective") or "").strip()
        if not objective:
            raise ValueError("`objective` is required when action='set'")
        params: dict[str, Any] = {
            "threadId": thread_id,
            "objective": objective,
            "origin": "user",
            "status": str(args.get("status") or "active"),
        }
        if args.get("token_budget") is not None:
            params["tokenBudget"] = int(args["token_budget"])
        res = app.request("thread/goal/set", params, timeout=15.0)
        return {"action": "set", "thread_id": thread_id, "goal": (res or {}).get("goal")}


def tool_read_thread(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    last_turns = max(1, min(50, int(args.get("last_turns") or 5)))
    max_chars = max(500, min(50000, int(args.get("max_chars") or 12000)))

    row = _get_thread_row(thread_id)
    if not row:
        return {"error": f"Thread not found in state DB: {thread_id}"}

    parsed = _parse_rollout_path(str(row.get("rollout_path") or ""), max_chars=max_chars)
    queued_count = _queued_counts_by_thread().get(thread_id, 0)
    if queued_count > 0:
        status = "queued"
    elif parsed["in_turn"]:
        status = "running"
    else:
        status = "idle"

    desktop_running, _ = _is_desktop_running()
    return {
        "thread_id": thread_id,
        "project_id": row.get("project_id") or None,
        "name": row.get("name") or None,
        "title": row.get("name") or (str(row.get("title") or "").splitlines()[0][:140] if row.get("title") else "(untitled)"),
        "cwd": row.get("cwd"),
        "model": row.get("model"),
        "reasoning_effort": row.get("reasoning_effort"),
        "updated_at": _fmt_ts(row.get("updated_at")),
        "desktop_running": desktop_running,
        "status": status,
        "last_turn_outcome": parsed["last_turn_outcome"],
        "queued_count": queued_count,
        "task_started_count": parsed["task_started_count"],
        "task_complete_count": parsed["task_complete_count"],
        "turn_aborted_count": parsed["turn_aborted_count"],
        "context_usage": parsed.get("context_usage"),
        "goal": _get_goal_from_db(thread_id),
        "last_assistant_reply": parsed["last_assistant_reply"],
        "recent_messages": parsed["messages"][-(last_turns * 2):],
    }


def tool_send_message(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    message = str(args.get("message") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    if not message:
        raise ValueError("message is required")

    delivery = str(args.get("delivery") or "queue").strip()
    model = str(args.get("model") or "").strip() or None
    effort = str(args.get("effort") or "").strip() or None
    mode = str(args.get("mode") or "").strip() or None
    service_tier = str(args.get("service_tier") or "").strip() or None
    skill_names = [str(s) for s in (args.get("skills") or []) if str(s).strip()]
    wait_seconds = max(0, min(300, int(args.get("wait_seconds") or 0)))

    row = _get_thread_row(thread_id)
    if not row:
        raise ValueError(f"Thread not found: {thread_id}. Call codex_desktop_list_threads or codex_desktop_create_thread first.")
    if row.get("source") != "vscode":
        raise ValueError(f"Thread {thread_id} has source={row.get('source')!r}, not a Codex Desktop ('vscode') thread.")

    cwd = str(args.get("cwd") or row.get("cwd") or "").strip()

    if delivery == "app_server":
        with AppServerSession(experimental=True) as app:
            app.request("thread/resume", {"threadId": thread_id}, timeout=20.0)
            skill_inputs, missing_skills = _resolve_skills(app, skill_names, cwd)
            turn_input: list[dict[str, Any]] = list(skill_inputs) + [{"type": "text", "text": message}]
            turn_params: dict[str, Any] = {"threadId": thread_id, "input": turn_input}
            if mode in ("plan", "default"):
                turn_params["collaborationMode"] = _build_collaboration_mode(mode, model or row.get("model"), effort or row.get("reasoning_effort"))
            else:
                if model:
                    turn_params["model"] = model
                if effort:
                    turn_params["effort"] = effort
            if service_tier:
                turn_params["serviceTier"] = service_tier
            app.request("turn/start", turn_params, timeout=25.0)
            outcome = app.wait_turn_complete(timeout=float(max(30, wait_seconds or 180)))
        return {
            "delivery": "app_server",
            "thread_id": thread_id,
            "status": outcome.get("status"),
            "skills_attached": [s["name"] for s in skill_inputs],
            "missing_skills": missing_skills,
            "reply": outcome.get("reply"),
        }

    applied_settings: dict[str, Any] = {}
    if any((model, effort, mode, service_tier)):
        cfg_res = tool_configure_thread({
            "thread_id": thread_id,
            "model": model,
            "effort": effort,
            "mode": mode,
            "service_tier": service_tier,
        })
        applied_settings = cfg_res.get("updated") or {}

    effective_msg = message
    if skill_names:
        prefix = " ".join(f"${s.strip().lstrip('$')}" for s in skill_names)
        effective_msg = f"{prefix}\n{message}"

    codex_bin = _find_codex_bin()
    if not codex_bin:
        raise RuntimeError("Could not find official `codex` CLI binary.")

    rollout_path = str(row.get("rollout_path") or "")
    baseline = _parse_rollout_path(rollout_path)
    baseline_ended = baseline["turn_ended_count"]
    baseline_msg_count = len(baseline["messages"])

    cmd = _codex_cmd(codex_bin, "queue", "--thread", thread_id, "--message", effective_msg, "--resume")
    if cwd and os.path.isdir(cwd):
        cmd.extend(["-C", cwd])
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
        **_subprocess_kwargs(),
    )
    combined = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
    if proc.returncode != 0:
        raise RuntimeError(f"`codex queue` failed (exit {proc.returncode}): {combined}")

    m = QUEUED_RE.search(combined)
    queued_id = m.group(1) if m else None
    desktop_running, _ = _is_desktop_running()

    result: dict[str, Any] = {
        "delivery": "queue",
        "queued": True,
        "queued_message_id": queued_id,
        "thread_id": thread_id,
        "cwd": cwd,
        "applied_settings": applied_settings,
        "desktop_running": desktop_running,
        "status": "queued",
    }
    if not desktop_running:
        result["warning"] = "Codex Desktop does not appear to be running; open Codex Desktop to execute the queued message."
        return result
    if wait_seconds <= 0:
        result["note"] = "Message queued for Codex Desktop. Call codex_desktop_read_thread to check progress and read the reply."
        return result

    deadline = time.monotonic() + wait_seconds
    t0 = time.monotonic()
    while time.monotonic() < deadline:
        time.sleep(1.0)
        cur_row = _get_thread_row(thread_id) or row
        cur = _parse_rollout_path(str(cur_row.get("rollout_path") or rollout_path))
        queued_now = _queued_counts_by_thread().get(thread_id, 0)
        if cur["turn_ended_count"] > baseline_ended and queued_now == 0:
            new_msgs = cur["messages"][baseline_msg_count:]
            new_reply = next((x["text"] for x in reversed(new_msgs) if x["role"] == "assistant"), cur["last_assistant_reply"])
            result.update({
                "status": cur["last_turn_outcome"],
                "elapsed_sec": round(time.monotonic() - t0, 1),
                "reply": new_reply,
                "task_complete_count": cur["task_complete_count"],
            })
            return result
        if queued_now == 0 and cur["in_turn"]:
            result["status"] = "running"

    result["elapsed_sec"] = round(time.monotonic() - t0, 1)
    result["note"] = "Still running or queued when wait_seconds elapsed; call codex_desktop_read_thread to check again."
    return result


def _read_panel_html() -> str:
    override = os.environ.get("CODEX_DESKTOP_PANEL_HTML", "").strip()
    path = Path(override).expanduser() if override else UI_PANEL_PATH
    if not path.is_file():
        raise FileNotFoundError(f"MCP App UI HTML not found at {path}")
    return path.read_text(encoding="utf-8")


SNAPSHOT_CACHE_TTL_SECONDS = 120.0


def tool_app_snapshot(args: dict[str, Any]) -> dict[str, Any]:
    force_quota = bool(args.get("force_quota", False))
    limit = max(1, min(100, int(args.get("limit") or 40)))
    now = time.monotonic()
    stale = force_quota or (now - float(_SNAPSHOT_CACHE.get("ts") or 0.0) > SNAPSHOT_CACHE_TTL_SECONDS)

    health = tool_health({})
    threads_res = tool_list_threads({"limit": limit})

    if stale or _SNAPSHOT_CACHE.get("quota") is None:
        quota_data: dict[str, Any] = {}
        models_data: list[dict[str, Any]] = []
        skills_data: list[dict[str, Any]] = []
        projects_data: list[dict[str, Any]] = []
        try:
            with AppServerSession() as app:
                rl_raw = app.request("account/rateLimits/read", {}, timeout=15.0) or {}
                rl = rl_raw.get("rateLimits") or {}

                def fmt_win(win: dict[str, Any] | None) -> dict[str, Any] | None:
                    if not isinstance(win, dict):
                        return None
                    used = win.get("usedPercent")
                    mins = win.get("windowDurationMins")
                    resets_at = win.get("resetsAt")
                    return {
                        "window_minutes": mins,
                        "window_hours": round(mins / 60, 1) if isinstance(mins, (int, float)) else None,
                        "used_percent": used,
                        "remaining_percent": (100 - used) if isinstance(used, (int, float)) else None,
                        "resets_at": _fmt_ts(resets_at),
                        "resets_in": _fmt_countdown(resets_at),
                    }

                quota_data = {
                    "plan_type": rl.get("planType"),
                    "ordinary_usage_allowed": rl_raw.get("ordinaryUsageAllowed"),
                    "five_hour_window": fmt_win(rl.get("primary")),
                    "weekly_window": fmt_win(rl.get("secondary")),
                }

                mod_raw = app.request("model/list", {}, timeout=15.0) or {}
                for m in mod_raw.get("data") or []:
                    efforts = m.get("supportedReasoningEfforts") or []
                    models_data.append({
                        "id": m.get("id") or m.get("model"),
                        "display_name": m.get("displayName"),
                        "default_effort": m.get("defaultReasoningEffort"),
                        "supported_efforts": [e.get("reasoningEffort") if isinstance(e, dict) else str(e) for e in efforts],
                    })

                sk_raw = app.request("skills/list", {}, timeout=15.0) or {}
                seen_sk: set[str] = set()
                for grp in sk_raw.get("data") or []:
                    for sk in grp.get("skills") or []:
                        sname = str(sk.get("name") or "")
                        if sname and sname not in seen_sk:
                            seen_sk.add(sname)
                            skills_data.append({"name": sname, "path": sk.get("path")})

                proj_raw = app.request("project/list", {}, timeout=15.0) or {}
                t_by_pid: dict[str, int] = {}
                t_by_cwd: dict[str, int] = {}
                for th in threads_res.get("threads") or []:
                    if th.get("project_id"):
                        t_by_pid[th["project_id"]] = t_by_pid.get(th["project_id"], 0) + 1
                    if th.get("cwd"):
                        nc = _norm_path(th["cwd"])
                        t_by_cwd[nc] = t_by_cwd.get(nc, 0) + 1
                for p in proj_raw.get("data") or []:
                    pid = str(p.get("id") or "")
                    roots = [r.get("path") for r in (p.get("roots") or []) if isinstance(r, dict) and r.get("path")]
                    rcnt = sum(t_by_cwd.get(_norm_path(r), 0) for r in roots)
                    projects_data.append({
                        "project_id": pid,
                        "name": str(p.get("name") or ""),
                        "roots": roots,
                        "thread_count": max(t_by_pid.get(pid, 0), rcnt),
                    })
        except Exception as exc:
            quota_data = {"error": str(exc)}

        _SNAPSHOT_CACHE.update({
            "ts": now,
            "quota": quota_data,
            "models": models_data,
            "skills": skills_data,
            "projects": projects_data,
        })

    return {
        "health": health,
        "quota": _SNAPSHOT_CACHE["quota"],
        "models": _SNAPSHOT_CACHE["models"] or [],
        "skills": _SNAPSHOT_CACHE["skills"] or [],
        "projects": _SNAPSHOT_CACHE["projects"] or [],
        "threads": threads_res.get("threads") or [],
    }


def tool_open_panel(args: dict[str, Any]) -> dict[str, Any]:
    return tool_app_snapshot({"force_quota": False, "limit": int(args.get("limit") or 40)})


def _load_updates_module():
    plugin_dir = str(Path(__file__).resolve().parent)
    if plugin_dir not in sys.path:
        sys.path.insert(0, plugin_dir)
    import updates
    return updates


def tool_check_update(args: dict[str, Any]) -> dict[str, Any]:
    return _load_updates_module().updater.check(manual=bool(args.get("manual", False)))


def tool_install_update(args: dict[str, Any]) -> dict[str, Any]:
    return _load_updates_module().updater.install(str(args.get("version") or "").strip())


def tool_export_thread(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    max_turns = max(1, min(500, int(args.get("max_turns") or 200)))
    max_chars = max(500, min(50000, int(args.get("max_chars_per_message") or 24000)))
    output_path_raw = str(args.get("output_path") or "").strip()

    row = _get_thread_row(thread_id)
    if not row:
        raise ValueError(f"Thread not found in state DB: {thread_id}")
    parsed = _parse_rollout_path(str(row.get("rollout_path") or ""), max_chars=max_chars)
    title = row.get("name") or (str(row.get("title") or "").splitlines()[0][:140] if row.get("title") else "(untitled)")
    goal = _get_goal_from_db(thread_id)
    ctx = parsed.get("context_usage")
    msgs = parsed["messages"][-(max_turns * 2):]

    md_lines = [
        f"# {title}",
        "",
        f"- **Thread ID**: `{thread_id}`",
        f"- **Model**: `{row.get('model') or ''}` ({row.get('reasoning_effort') or ''})",
        f"- **Directory**: `{row.get('cwd') or ''}`",
        f"- **Updated**: `{_fmt_ts(row.get('updated_at'))}`",
    ]
    if ctx:
        md_lines.append(
            f"- **Context Usage**: `{ctx['used_percent']}%` ({ctx['used_tokens']:,} / {ctx['context_window']:,} tokens, compactions: {ctx['compaction_count']})"
        )
    if goal and goal.get("objective"):
        md_lines.append(f"- **Goal**: {goal.get('objective')}")
    md_lines.extend(["", "---", ""])
    for idx, m in enumerate(msgs, 1):
        role_label = "User" if m["role"] == "user" else "Assistant"
        md_lines.extend([f"## {idx}. {role_label}", "", m["text"], ""])
    markdown = "\n".join(md_lines).rstrip() + "\n"

    saved_to: str | None = None
    if output_path_raw:
        out_path = Path(output_path_raw).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(markdown, encoding="utf-8")
        saved_to = str(out_path)

    return {
        "thread_id": thread_id,
        "title": title,
        "message_count": len(msgs),
        "output_path": saved_to,
        "markdown": markdown,
    }


def tool_compact_thread(args: dict[str, Any]) -> dict[str, Any]:
    thread_id = str(args.get("thread_id") or "").strip()
    if not thread_id:
        raise ValueError("thread_id is required")
    wait_seconds = max(0, min(180, int(args.get("wait_seconds") if args.get("wait_seconds") is not None else 90)))

    row = _get_thread_row(thread_id)
    if not row:
        raise ValueError(f"Thread not found: {thread_id}")
    if row.get("source") != "vscode":
        raise ValueError(f"Thread {thread_id} has source={row.get('source')!r}, not a Codex Desktop ('vscode') thread.")

    queued_count = _queued_counts_by_thread().get(thread_id, 0)
    before = _parse_rollout_path(str(row.get("rollout_path") or ""))
    if queued_count > 0 or before["in_turn"]:
        raise RuntimeError("Thread is currently running or queued; wait until idle before compacting.")

    with AppServerSession(experimental=True) as app:
        app.request("thread/resume", {"threadId": thread_id}, timeout=20.0)
        app.request("thread/compact/start", {"threadId": thread_id}, timeout=25.0)
        outcome = app.wait_compaction_complete(timeout=float(wait_seconds)) if wait_seconds > 0 else {"status": "started"}

    _ROLLOUT_PARSE_CACHE.clear()
    cur_row = _get_thread_row(thread_id) or row
    after = _parse_rollout_path(str(cur_row.get("rollout_path") or ""))
    return {
        "thread_id": thread_id,
        "status": outcome.get("status", "compacted"),
        "error": outcome.get("error"),
        "context_usage_before": before.get("context_usage"),
        "context_usage_after": after.get("context_usage"),
    }


HANDLERS = {
    "codex_desktop_open_panel": tool_open_panel,
    "codex_desktop_app_snapshot": tool_app_snapshot,
    "codex_desktop_check_update": tool_check_update,
    "codex_desktop_install_update": tool_install_update,
    "codex_desktop_health": tool_health,
    "codex_desktop_get_quota": tool_get_quota,
    "codex_desktop_list_projects": tool_list_projects,
    "codex_desktop_open_project": tool_open_project,
    "codex_desktop_list_models": tool_list_models,
    "codex_desktop_list_skills": tool_list_skills,
    "codex_desktop_list_threads": tool_list_threads,
    "codex_desktop_create_thread": tool_create_thread,
    "codex_desktop_configure_thread": tool_configure_thread,
    "codex_desktop_set_goal": tool_set_goal,
    "codex_desktop_send_message": tool_send_message,
    "codex_desktop_read_thread": tool_read_thread,
    "codex_desktop_export_thread": tool_export_thread,
    "codex_desktop_compact_thread": tool_compact_thread,
}


def _send(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _handle_request(req: dict[str, Any]) -> None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}
    if method == "notifications/initialized" or req_id is None:
        return
    if method == "initialize":
        client_ver = params.get("protocolVersion") if isinstance(params, dict) else None
        _send({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_ver or DEFAULT_PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": SERVER_INFO,
            },
        })
        return
    if method == "ping":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        return
    if method == "resources/list":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}})
        return
    if method == "resources/read":
        uri = params.get("uri") if isinstance(params, dict) else None
        if uri != PANEL_URI:
            _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": f"Unknown resource URI: {uri}"}})
            return
        try:
            html = _read_panel_html()
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": PANEL_URI,
                            "mimeType": MIME_MCP_APP,
                            "text": html,
                            "_meta": {"ui": {"prefersBorder": False}},
                        }
                    ]
                },
            })
        except Exception as exc:
            _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}})
        return
    if method == "tools/list":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        return
    if method == "tools/call":
        name = params.get("name") if isinstance(params, dict) else None
        arguments = params.get("arguments") if isinstance(params, dict) else {}
        if not isinstance(arguments, dict):
            arguments = {}
        handler = HANDLERS.get(str(name))
        if not handler:
            _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}})
            return
        try:
            data = handler(arguments)
            if name == "codex_desktop_open_panel":
                q = data.get("quota") or {}
                h5 = (q.get("five_hour_window") or {}).get("remaining_percent")
                wk = (q.get("weekly_window") or {}).get("remaining_percent")
                summary = (
                    f"Codex Desktop panel ready. Desktop running: {(data.get('health') or {}).get('desktop_running')}, "
                    f"5h remaining: {h5}%, weekly remaining: {wk}%, "
                    f"projects: {len(data.get('projects') or [])}, threads: {len(data.get('threads') or [])}."
                )
                content_text = summary
            else:
                content_text = json.dumps(data, ensure_ascii=False, indent=2)
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": content_text}],
                    "structuredContent": data,
                    "isError": False,
                },
            })
        except Exception as exc:
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True},
            })
        return
    _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}})


def main() -> None:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "--doctor":
        print(json.dumps(tool_health({}), ensure_ascii=False, indent=2))
        return
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(req, dict):
            _handle_request(req)


if __name__ == "__main__":
    main()
