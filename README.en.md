# Codex Desktop Bridge (`codex-desktop-bridge`)

[简体中文](./README.md) · **English**

A **zero-dependency Python stdlib** **Google Antigravity native plugin + MCP App control panel** for driving your local **Codex Desktop** app using strictly official OpenAI Codex CLI (`codex queue`) and `codex app-server --stdio` protocols — no Electron CDP injection, no `.asar` patching, and zero access to Antigravity / Google credentials.

---

## Why This Project?

Standard Antigravity × Codex wrappers only invoke headless `codex exec`:
- `codex exec` threads are tagged `source='exec'` and **do not appear in the Codex Desktop sidebar**;
- Standalone CLI runs typically lack **Codex Desktop's native Browser Use (in-app browser / Chrome)**;
- They cannot manage Desktop **Projects, existing threads, Plan mode, Goals, Skills, live context usage, or official 5-hour / 7-day weekly quotas**.

**Codex Desktop Bridge** provides the complementary **Desktop UI Track**:
- Delivers messages via official **`codex queue`** into the running Codex Desktop window so you can watch live execution with native **Browser Use + Computer Use**;
- Drives official **`codex app-server --stdio`** for Projects, `source='vscode'` threads, model/effort switching (including `GPT-6.3-Astra` `persistent`), Plan mode, Fast tier, Skills, native Goals, and **5-hour / weekly quota checks (zero LLM token cost)**;
- Parses local `~/.codex` rollouts read-only with `mtime+size` caching and **live context window tracking (70% warn / 85% critical)**;
- Ships a prebuilt **MCP App (SEP-1865)** side-pane & global panel with **SHA-256 verified GitHub Release self-update** and **Codex CLI version monitoring** — end users need **no Node.js and no `pip install`**.

> **Dual-Track Workflow**: Pairs cleanly with [antigravity-codex-monitor](https://github.com/Lyl101010/antigravity-codex-monitor) — use CLI Track for isolated background coding/worktrees/diff streaming, and Desktop UI Track for visible Codex Desktop threads, Browser Use, existing desktop projects, and quota checks.

---

## Zero-Dependency & Availability Boundaries

| Area | Guarantee / Scope Boundary |
| :--- | :--- |
| **Runtime Dependencies** | Server, updater, and installer use **100% Python 3.10+ stdlib** (no `pip install`, no venv, no Node.js required for end users). Node.js is only needed if you edit `ui-src/` and rebuild `plugin/ui/panel.html`. |
| **OS Support** | **Windows, macOS, and Linux**: auto-discovers platform Codex CLIs (Windows standalone / Microsoft Store / Desktop runtime & `.cmd` shims, macOS `Codex.app`, Linux `/opt/codex-desktop`), uses `tasklist` + `CREATE_NO_WINDOW` on Windows and POSIX `ps -eo pid,args` on macOS/Linux, with forced UTF-8 stdio and `file:///` SQLite URIs. |
| **App Mode Scope** | Controls **Codex mode** (`source='vscode'` threads & official `codex app-server`) only. The separate web-based ChatGPT Chat tab inside the desktop app is not exposed by `codex app-server`. |
| **Desktop App Requirement** | Quota checks, project/model/skill listing, and thread reading only require an authenticated `codex` CLI + `~/.codex/`; **executing queued messages (`delivery="queue"`, preserving Browser Use / Computer Use) requires Codex Desktop to be running**. |
| **Large Rollout Safety** | Rollout parsing uses an `mtime+size` LRU cache (64 entries), tail-reads plain `.jsonl` files over 50 MB, and skips `.jsonl.zst` archives over 100 MB compressed to prevent OOM on screenshot-heavy sessions. |
| **Side-Pane Panel Policy** | Every action syncs live to your native Codex Desktop window. Bundled rules keep the side-pane panel **opt-in** (agents call headless MCP tools by default and only open the panel when you explicitly ask). |
| **Security & Privacy** | Never reads or modifies Antigravity / Google credentials or `~/.codex/auth.json`; no CDP injection or `.asar` modification; self-updates enforce an HTTPS GitHub host allowlist, exact byte size, SHA-256 digest, and zip-slip path checks. |

---

## Quick Install & Upgrade

Requirements: **Google Antigravity 2.x**, **Python 3.10+**, and authenticated official **Codex CLI** (`>= 0.177.3` recommended for GPT-6.3-Astra) + **Codex Desktop**.

```bash
git clone https://github.com/Passtar44/codex-desktop-bridge.git
cd codex-desktop-bridge

# Linux / macOS
python3 install.py doctor --json
python3 install.py install --json
python3 install.py verify --json

# Windows (PowerShell)
py -3 install.py doctor --json
py -3 install.py install --json
py -3 install.py verify --json

# Uninstall (removes only the plugin folder; never touches ~/.codex/)
python3 install.py uninstall
```

Restart `codex-desktop-bridge_desktop` under **Customizations → Installed → MCP Servers** (or start a new Antigravity conversation).

---

## Usage Examples

Once installed, the bundled global rule (`plugin/rules/AGENTS.md`) and `codex-desktop` skill activate automatically:

- **Check official quotas (zero token cost):** *"Check my remaining Codex 5-hour and weekly quotas."*
- **Open a project & start a configured desktop chat:** *"Open `/path/to/repo` as a Codex Desktop project and create a new chat using `gpt-6.3-astra` with `high` effort and Plan mode."*
- **Continue an existing desktop thread with Browser Use:** *"List my Codex Desktop threads, read the latest status of `<project>`, and queue a follow-up to verify the UI in Codex Desktop's built-in browser."*
- **Reconfigure live settings:** *"Switch this Codex Desktop thread to `gpt-6.3-astra`, `persistent` effort, and Fast tier."*
- **Optional visual panel:** *"Open the Codex Desktop control panel."* (Offline UI preview: open `plugin/ui/panel.html?demo=1` or `?demo=1&theme=dark` in any browser.)

---

## MCP API Reference (18 Tools)

Exposed by MCP server `codex-desktop-bridge_desktop`.

### Agent-Callable Tools (15)

| Tool | Key Arguments | Behavior / Returns |
| :--- | :--- | :--- |
| `codex_desktop_health` | *(none)* | `ok`, `desktop_running`, `codex_bin`, `codex_version`, DB paths, visible project/thread counts, `defaults`. |
| `codex_desktop_get_quota` | *(none)* | Calls `account/rateLimits/read`: `plan_type`, `five_hour_window`, `weekly_window` (`used_percent`, `remaining_percent`, `resets_at`, `resets_in`). |
| `codex_desktop_list_projects` | *(none)* | Desktop sidebar projects (`project_id`, `name`, `roots`, `thread_count`). |
| `codex_desktop_open_project` | `path` *(required)*, `name?` | Idempotently registers a local directory as a Codex Desktop project. |
| `codex_desktop_list_models` | *(none)* | Available official Codex models (`id`, `display_name`, `default_effort`, `supported_efforts`, `is_default`) and `configured_defaults`. |
| `codex_desktop_list_skills` | `cwd?`, `query?` | Global and project-scoped Codex Skills. |
| `codex_desktop_list_threads` | `project_id?`, `cwd?`, `query?`, `limit?` | Desktop-only (`source='vscode'`) threads with `thread_id`, `title`, `model`, `queued_count`, `updated_at`. |
| `codex_desktop_read_thread` | `thread_id` *(required)*, `last_turns?`, `max_chars?` | Returns `status` (`queued`/`running`/`idle`), `last_turn_outcome`, `context_usage` (`used_tokens`, `context_window`, `used_percent`, `warning_level`, `compaction_count`), `goal`, `last_assistant_reply`, `recent_messages`. |
| `codex_desktop_create_thread` | `cwd` *(required)*, `prompt?`, `project_id?`, `ensure_project?`, `name?`, `model?`, `effort?`, `mode?`, `service_tier?`, `skills?`, `goal_objective?`, `delivery?`, `wait_seconds?` | Creates a `source='vscode'` desktop thread. `effort` supports `low`/`medium`/`high`/`xhigh`/`max`/`ultra`/`persistent`; `mode` supports `default`/`plan`. |
| `codex_desktop_configure_thread` | `thread_id` *(required)*, `model?`, `effort?`, `mode?`, `service_tier?`, `name?` | Updates model, effort, Plan/Default mode, Fast tier, or title on an existing thread. |
| `codex_desktop_set_goal` | `thread_id` *(required)*, `action` (`get`/`set`/`clear`), `objective?`, `status?`, `token_budget?` | Reads, sets, or clears native thread Goals. |
| `codex_desktop_send_message` | `thread_id` *(required)*, `message` *(required)*, `delivery?` (`queue`/`app_server`), `model?`, `effort?`, `mode?`, `service_tier?`, `skills?`, `wait_seconds?` | Defaults to `delivery="queue"` via official `codex queue` for live Desktop execution (retaining Browser Use + Computer Use); optionally polls until turn completion or abort. |
| `codex_desktop_export_thread` | `thread_id` *(required)*, `output_path?`, `max_turns?`, `max_chars_per_message?` | Exports thread metadata, Goal, live context usage, and full conversation transcript as Markdown (optionally writing to `output_path`). |
| `codex_desktop_compact_thread` | `thread_id` *(required)*, `wait_seconds?` | Triggers official `thread/compact/start` manual context compaction on an idle desktop thread and returns before/after context usage. |
| `codex_desktop_open_panel` | `limit?` | *(Opt-in)* Opens the MCP App control panel (`ui://codex-desktop/panel.html`) in the side pane or sidebar. |

### App-Only Panel Tools (`visibility: ["app"]`, 3)

Hidden from the LLM context window and invoked directly by the panel UI (zero LLM token cost):

| Tool | Key Arguments | Purpose |
| :--- | :--- | :--- |
| `codex_desktop_app_snapshot` | `force_quota?`, `limit?` | Live health & thread list plus 120s-cached quota/projects/models/skills snapshot. |
| `codex_desktop_check_update` | `manual?` | Checks GitHub Releases (with `bridge-update.json` rate-limit fallback) and local Codex CLI vs npm latest. |
| `codex_desktop_install_update` | `version` *(required)* | Downloads, SHA-256 verifies, zip-slip checks, and installs the selected GitHub Release in place. |

---

## Testing, UI Build & Release Packaging

```bash
# 1. Run isolated unit tests (never touches ~/.codex)
python3 -m unittest discover -s tests -v

# 2. Rebuild single-file panel UI from ui-src/
cd ui-src && npm install && npm run build

# 3. Package verified GitHub Release ZIP + bridge-update.json (SHA-256)
python3 scripts/package_release.py --out-dir dist --notes release-notes.md
```

[tests/test_server.py](./tests/test_server.py) covers `source='vscode'` filtering, injected time-context stripping, `turn_aborted` terminal-state handling, rollout `mtime+size` cache invalidation, `token_count` context-usage & 70%/85% warning thresholds, live MCP stdio handshake + UI resource serving, and release ZIP verification / zip-slip rejection.

---

## License

[MIT](./LICENSE)
