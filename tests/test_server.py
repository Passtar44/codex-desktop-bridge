"""Unit tests for codex-desktop-bridge MCP server (isolated from real ~/.codex)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO_ROOT / "plugin"
sys.path.insert(0, str(PLUGIN_DIR))

import server  # noqa: E402


class TestCodexDesktopBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.codex_home = Path(self.tmp.name)
        self.orig_env = os.environ.get("CODEX_HOME")
        os.environ["CODEX_HOME"] = str(self.codex_home)

        self.rollout = self.codex_home / "rollout-test.jsonl"
        self.rollout.write_text(
            "\n".join(
                [
                    json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}),
                    json.dumps({
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "content": [{"type": "input_text", "text": "<codex_apps_client_time_context>ignore</codex_apps_client_time_context>"}],
                        },
                    }),
                    json.dumps({
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "content": [{"type": "input_text", "text": "hello desktop"}],
                        },
                    }),
                    json.dumps({
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "content": [{"type": "output_text", "text": "hello from codex desktop"}],
                        },
                    }),
                    json.dumps({"type": "event_msg", "payload": {"type": "task_complete"}}),
                ]
            )
            + "\n",
            encoding="utf-8",
        )

        db_path = self.codex_home / "state_5.sqlite"
        with sqlite3.connect(db_path) as con:
            con.execute(
                """
                CREATE TABLE threads (
                    id TEXT PRIMARY KEY,
                    rollout_path TEXT,
                    title TEXT,
                    name TEXT,
                    source TEXT,
                    cwd TEXT,
                    model TEXT,
                    reasoning_effort TEXT,
                    archived INTEGER,
                    created_at INTEGER,
                    updated_at INTEGER,
                    tokens_used INTEGER,
                    project_id TEXT
                )
                """
            )
            con.execute(
                "INSERT INTO threads VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "thread-1",
                    str(self.rollout),
                    "hello desktop",
                    "Test Chat",
                    "vscode",
                    "/tmp/demo-project",
                    "gpt-6.1-terra",
                    "high",
                    0,
                    1700000000,
                    1700000100,
                    1234,
                    "proj-1",
                ),
            )
            con.execute(
                "INSERT INTO threads VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "thread-exec",
                    "",
                    "cli task",
                    None,
                    "exec",
                    "/tmp/demo-project",
                    "gpt-6.1-terra",
                    "low",
                    0,
                    1700000000,
                    1700000200,
                    50,
                    None,
                ),
            )

    def tearDown(self) -> None:
        if self.orig_env is None:
            os.environ.pop("CODEX_HOME", None)
        else:
            os.environ["CODEX_HOME"] = self.orig_env
        self.tmp.cleanup()

    def test_list_threads_filters_only_desktop_vscode(self) -> None:
        res = server.tool_list_threads({"limit": 10})
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["threads"][0]["thread_id"], "thread-1")
        self.assertEqual(res["threads"][0]["project_id"], "proj-1")
        self.assertEqual(res["threads"][0]["title"], "Test Chat")

    def test_read_thread_skips_injected_time_context(self) -> None:
        res = server.tool_read_thread({"thread_id": "thread-1", "last_turns": 2})
        self.assertEqual(res["status"], "idle")
        self.assertEqual(res["last_assistant_reply"], "hello from codex desktop")
        self.assertEqual(len(res["recent_messages"]), 2)
        self.assertEqual(res["recent_messages"][0]["role"], "user")
        self.assertEqual(res["recent_messages"][0]["text"], "hello desktop")

    def test_turn_aborted_does_not_stick_running(self) -> None:
        aborted_lines = [
            json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}),
            json.dumps({"type": "event_msg", "payload": {"type": "turn_aborted"}}),
            json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}),
            json.dumps({"type": "event_msg", "payload": {"type": "task_complete"}}),
        ]
        parsed = server._parse_rollout(aborted_lines)
        self.assertFalse(parsed["in_turn"])
        self.assertEqual(parsed["last_turn_outcome"], "completed")
        self.assertEqual(parsed["turn_aborted_count"], 1)

        aborted_tail = [
            json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}),
            json.dumps({"type": "event_msg", "payload": {"type": "turn_aborted"}}),
        ]
        parsed2 = server._parse_rollout(aborted_tail)
        self.assertFalse(parsed2["in_turn"])
        self.assertEqual(parsed2["last_turn_outcome"], "aborted")

    def test_rollout_cache_hits_and_invalidates_on_change(self) -> None:
        server._ROLLOUT_PARSE_CACHE.clear()
        rp = str(self.rollout)
        first = server._parse_rollout_path(rp)
        second = server._parse_rollout_path(rp)
        self.assertIs(first, second)
        with self.rollout.open("a", encoding="utf-8") as f:
            f.write("\n" + json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}) + "\n")
        third = server._parse_rollout_path(rp)
        self.assertIsNot(first, third)
        self.assertTrue(third["in_turn"])

    def test_mcp_stdio_handshake_and_ui_resource(self) -> None:
        env = dict(os.environ, CODEX_HOME=str(self.codex_home))
        proc = subprocess.Popen(
            [sys.executable, str(PLUGIN_DIR / "server.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        assert proc.stdin and proc.stdout

        def rpc(rid: int | None, method: str, params: dict | None = None) -> dict | None:
            obj = {"jsonrpc": "2.0", "method": method, "params": params or {}}
            if rid is not None:
                obj["id"] = rid
            proc.stdin.write(json.dumps(obj) + "\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline()) if rid is not None else None

        init = rpc(1, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {}})
        self.assertIn("resources", init["result"]["capabilities"])
        rpc(None, "notifications/initialized", {})
        tools_res = rpc(2, "tools/list", {})
        names = [t["name"] for t in tools_res["result"]["tools"]]
        self.assertIn("codex_desktop_open_panel", names)
        self.assertIn("codex_desktop_check_update", names)
        self.assertIn("codex_desktop_install_update", names)
        self.assertIn("codex_desktop_get_quota", names)
        self.assertIn("codex_desktop_open_project", names)

        res_read = rpc(3, "resources/read", {"uri": "ui://codex-desktop/panel.html"})
        contents = res_read["result"]["contents"]
        self.assertEqual(contents[0]["mimeType"], "text/html;profile=mcp-app")
        self.assertIn("<!doctype html>", contents[0]["text"].lower())

        proc.stdin.close()
        proc.wait(timeout=5)

    def test_updates_highlights_and_zip_verification(self) -> None:
        import updates
        import zipfile

        self.assertGreater(updates.version_tuple("2.3.0"), updates.version_tuple("2.2.2"))
        self.assertEqual(updates.version_tuple("bad"), ())

        body = "## 简体中文\n- 新增自动更新推送\n- 支持 6.3 Astra persistent 档位\n\n## English\n- Added update push notifications\n- Added persistent effort support\n"
        hl = updates.localized_highlights(body)
        self.assertEqual(hl["zh"], ["新增自动更新推送", "支持 6.3 Astra persistent 档位"])
        self.assertEqual(hl["en"], ["Added update push notifications", "Added persistent effort support"])

        base = Path(self.tmp.name)
        zpath = base / "pkg.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            zf.writestr("codex-desktop-bridge-v2.3.0/install.py", "# installer\n")
            zf.writestr("codex-desktop-bridge-v2.3.0/plugin/plugin.json", json.dumps({"name": "codex-desktop-bridge", "version": "2.3.0"}))
        out = base / "extracted"
        out.mkdir()
        updates._extract_verified_zip(zpath, out, "2.3.0")
        self.assertTrue((out / "install.py").is_file())
        self.assertEqual(updates.installed_version(out / "plugin"), "2.3.0")

        bad_zip = base / "bad.zip"
        with zipfile.ZipFile(bad_zip, "w") as zf:
            zf.writestr("plugin/../../evil.txt", "nope")
        bad_out = base / "bad_out"
        bad_out.mkdir()
        with self.assertRaises(ValueError):
            updates._extract_verified_zip(bad_zip, bad_out, "2.3.0")

    def test_context_usage_and_warning_thresholds(self) -> None:
        lines = [
            json.dumps({
                "type": "event_msg",
                "payload": {
                    "type": "token_count",
                    "info": {
                        "model_context_window": 200000,
                        "last_token_usage": {"input_tokens": 150000, "output_tokens": 2000, "total_tokens": 152000},
                    },
                },
            }),
        ]
        parsed = server._parse_rollout(lines)
        ctx = parsed["context_usage"]
        self.assertEqual(ctx["used_tokens"], 152000)
        self.assertEqual(ctx["context_window"], 200000)
        self.assertEqual(ctx["used_percent"], 76.0)
        self.assertEqual(ctx["warning_level"], "warn")

        crit_lines = lines + [
            json.dumps({"type": "event_msg", "payload": {"type": "context_compacted"}}),
            json.dumps({
                "type": "event_msg",
                "payload": {
                    "type": "token_count",
                    "info": {
                        "model_context_window": 200000,
                        "last_token_usage": {"total_tokens": 180000},
                    },
                },
            }),
        ]
        parsed2 = server._parse_rollout(crit_lines)
        self.assertEqual(parsed2["context_usage"]["warning_level"], "critical")
        self.assertEqual(parsed2["context_usage"]["compaction_count"], 1)

    def test_cross_platform_windows_and_macos_discovery(self) -> None:
        from unittest.mock import patch

        base = Path(self.tmp.name)
        win_local = base / "LocalAppData"
        win_cli = win_local / "OpenAI" / "Codex" / "bin" / "0123456789abcdef" / "codex.exe"
        win_cli.parent.mkdir(parents=True, exist_ok=True)
        win_cli.write_bytes(b"MZ")
        win_cmd = base / "npm" / "codex.cmd"
        win_cmd.parent.mkdir(parents=True, exist_ok=True)
        win_cmd.write_text("@echo off\n", encoding="ascii")

        with patch.object(sys, "platform", "win32"), \
                patch.dict(os.environ, {"LOCALAPPDATA": str(win_local), "APPDATA": "", "CODEX_BIN": ""}, clear=False), \
                patch.object(server.shutil, "which", return_value=None), \
                patch.object(server, "_windows_store_codex_bins", return_value=[]):
            self.assertEqual(server._find_codex_bin(), str(win_cli))
            self.assertEqual(server._codex_cmd(str(win_cli), "--version"), [str(win_cli), "--version"])
            self.assertEqual(server._codex_cmd(str(win_cmd), "--version"), ["cmd", "/c", str(win_cmd), "--version"])
            fake_tasklist = subprocess.CompletedProcess([], 0, '"Codex.exe","1234","Console","1","120,000 K"\n', "")
            with patch.object(server.subprocess, "run", return_value=fake_tasklist):
                running, procs = server._is_desktop_running()
                self.assertTrue(running)
                self.assertIn("Codex.exe", procs[0])

        mac_app = base / "Applications" / "Codex.app" / "Contents" / "Resources" / "codex"
        mac_app.parent.mkdir(parents=True, exist_ok=True)
        mac_app.write_text("#!/bin/sh\n", encoding="ascii")
        mac_app.chmod(0o755)
        with patch.object(sys, "platform", "darwin"), \
                patch.dict(os.environ, {"CODEX_BIN": ""}, clear=False), \
                patch.object(Path, "home", return_value=base), \
                patch.object(server.shutil, "which", return_value=None):
            self.assertEqual(server._find_codex_bin(), str(mac_app))
            fake_ps = subprocess.CompletedProcess([], 0, "  421 /Applications/Codex.app/Contents/MacOS/Codex\n", "")
            with patch.object(server.subprocess, "run", return_value=fake_ps):
                running, procs = server._is_desktop_running()
                self.assertTrue(running)
                self.assertIn("Codex.app", procs[0])

    def test_export_thread_and_compact_busy_guard(self) -> None:
        out_md = Path(self.tmp.name) / "exported.md"
        res = server.tool_export_thread({"thread_id": "thread-1", "output_path": str(out_md)})
        self.assertEqual(res["thread_id"], "thread-1")
        self.assertEqual(res["message_count"], 2)
        self.assertEqual(res["output_path"], str(out_md.resolve()))
        text = out_md.read_text(encoding="utf-8")
        self.assertIn("# Test Chat", text)
        self.assertIn("hello from codex desktop", text)

        # Compact must reject while thread is actively in_turn.
        with self.rollout.open("a", encoding="utf-8") as f:
            f.write("\n" + json.dumps({"type": "event_msg", "payload": {"type": "task_started"}}) + "\n")
        server._ROLLOUT_PARSE_CACHE.clear()
        with self.assertRaisesRegex(RuntimeError, "currently running"):
            server.tool_compact_thread({"thread_id": "thread-1"})


if __name__ == "__main__":
    unittest.main()
