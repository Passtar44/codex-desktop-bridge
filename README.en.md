# Codex Desktop Bridge (`codex-desktop-bridge`)

[简体中文](./README.md) · **English**

A **zero-dependency Python** **Google Antigravity native plugin + MCP App control panel** for driving your local **Codex Desktop** app (Linux / macOS) using strictly official OpenAI Codex CLI & `codex app-server` protocols — no Electron CDP injection, no `.asar` patching, and zero access to Antigravity / Google credentials.

## Key Capabilities

- **Live Desktop UI Execution (`codex queue`)**: Send messages directly into running Codex Desktop threads so you can watch execution live in the Codex Desktop window with desktop-native **Browser Use** and **Computer Use**.
- **Official App-Server Control (`codex app-server --stdio`)**:
  - **5-Hour & 7-Day Weekly Quota Monitoring** (`account/rateLimits/read`, zero LLM token cost)
  - **Projects Management** (`project/list`, `project/create`) — open local folders as Codex Desktop projects and create threads inside them
  - **Create / Read / Continue Desktop Chats** (`source='vscode'`)
  - **Model, Reasoning Effort, Fast Tier, Plan Mode, Skills, and native Goals**
- **Native Antigravity MCP App Side-Pane & Global Panel** (SEP-1865): Prebuilt single-file HTML (`plugin/ui/panel.html`) bundled with `@modelcontextprotocol/ext-apps` — end users need **no Node.js and no `pip install`**.
- **Scope Boundary**: Controls **Codex mode** only. The separate web-based ChatGPT Chat tab inside the app is not exposed by `codex app-server`.

## Quick Install

Requirements: **Google Antigravity 2.x**, **Python 3.10+**, and authenticated official **Codex CLI** + **Codex Desktop**.

```bash
git clone https://github.com/Passtar44/codex-desktop-bridge.git
cd codex-desktop-bridge

python3 install.py doctor
python3 install.py install
python3 install.py verify
```

Restart `codex-desktop-bridge_desktop` under **Customizations → Installed → MCP Servers** (or open a new Antigravity conversation). Then open **Codex Desktop** from the side pane `+` menu or left sidebar.

## Testing & UI Development

```bash
# Run isolated unit tests (never touches ~/.codex)
python3 -m unittest discover -s tests -v

# Rebuild single-file panel UI from ui-src/
cd ui-src && npm install && npm run build
```

## License

[MIT](./LICENSE)
