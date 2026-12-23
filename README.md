# Codex Desktop Bridge (`codex-desktop-bridge`)

**简体中文** · [English](./README.en.md)

一个**纯 Python 标准库、零第三方依赖**的 **Google Antigravity 原生插件 + MCP App 控制面板**，让你在 Antigravity 中直接操控本机运行的 **Codex 桌面端**——无需脆弱的 Electron CDP 注入、不改 `.asar`、不碰 Antigravity / Google 账号凭证，100% 走 OpenAI 官方本地 CLI（`codex queue`）与 `codex app-server --stdio` 协议。

---

## 为什么做这个项目？

很多 Antigravity × Codex 插件只调用无头命令行 `codex exec`：
- `codex exec` 产生的对话标记为 `source='exec'`，**不会出现在 Codex 桌面端侧栏里**；
- 独立 CLI 往往拿不到 **Codex 桌面端原生 Browser Use（内置浏览器 / Chrome）**；
- 无法直接在 Antigravity 里管理桌面端的 **Projects、已有对话、Plan 模式、Goal、Skills、实时上下文用量与官方 5 小时 / 周额度**。

**Codex Desktop Bridge** 补上了「桌面端 UI 轨」：
- 通过官方 **`codex queue`** 直接向正在运行的 Codex 桌面端投递消息，让你在桌面端窗口里**实时看到完整执行过程**，并完整保留桌面端原生 **Browser Use + Computer Use**；
- 通过官方 **`codex app-server --stdio`** 管理项目、新建同源 `source='vscode'` 对话、切换模型 / 推理强度（含 `GPT-6.3-Astra` 的 `persistent`）/ Plan 模式 / Fast 档位、挂载 Skills、设置 Goal、读取 **5 小时 & 7 天周官方额度（零 Token 消耗）**；
- 通过只读解析本地 `~/.codex` 会话日志提供 **实时上下文占用率（70% 橙色 / 85% 红色提醒）**、文件 `mtime+size` 内存缓存、以及 **GitHub Release 校验自更新 + 本机 Codex CLI 版本检测**；
- 内置符合 **MCP Apps（SEP-1865）** 规范的 Antigravity **可选右侧边栏 & 左侧全局控制面板**，终端用户安装**无需 Node.js，无需 `pip install`**。

> **双轨协作**：推荐与 [antigravity-codex-monitor](https://github.com/Lyl101010/antigravity-codex-monitor) 搭配使用——后台独立写代码 / Worktree 隔离 / Diff 直播走 CLI 编码轨；需要桌面端可见对话、Browser Use、已有桌面端项目上下文或查额度时走本插件的桌面端 UI 轨。

---

## 零依赖与可用边界（Availability Boundaries）

| 维度 | 支持情况 / 明确边界 |
| :--- | :--- |
| **运行依赖** | 服务端与安装器 **100% Python 3.10+ 标准库**（零 `pip install`、零虚拟环境、终端用户无需 Node.js）；仅修改 `ui-src/` 重新打包面板时才需要 Node.js。 |
| **操作系统** | **Windows / macOS / Linux 全平台支持**：自动适配各平台 Codex CLI（含 Windows 独立版 / Microsoft Store 版 / 桌面端缓存与 `.cmd` shim、macOS `Codex.app`、Linux `/opt/codex-desktop`）与桌面端进程检测（Windows `tasklist` + `CREATE_NO_WINDOW` 无黑框、macOS/Linux `ps -eo pid,args`），并强制 UTF-8 stdio 防止中文乱码。 |
| **控制范围** | 仅控制 **Codex 模式**（`source='vscode'` 桌面端会话与官方 `codex app-server`）；桌面端里独立的「ChatGPT Chat 网页聊天标签页」不走本地 `codex app-server`，不在控制范围内。 |
| **桌面端依赖** | 查额度、建项目、列模型/Skills、读历史记录仅需已登录的 `codex` CLI 与 `~/.codex/`；**执行队列消息（`delivery="queue"`，保留 Browser Use / Computer Use）需要本机 Codex 桌面端正在运行**。 |
| **大日志保护** | 读取单会话 rollout 日志时内置 `mtime+size` 缓存（最多 64 项）、纯文本超 50 MB 自动只读尾部、`.jsonl.zst` 超 100 MB 压缩体积自动跳过，避免超大截图日志触发 OOM。 |
| **侧栏面板策略** | 所有动作都会直接同步到本机 Codex 桌面端窗口，内置规则默认**按需开启面板**（日常直接调用无界面 MCP 工具，不主动占侧栏宽度；仅在用户明确要求时打开面板）。 |
| **安全与隐私** | 绝不读取/修改 Antigravity / Google 账号凭证，不读取 `~/.codex/auth.json`，不做 Electron CDP 注入或 `.asar` 篡改；面板自更新强制 HTTPS 白名单 + SHA-256 哈希 + 精确大小 + Zip-Slip 校验。 |

---

## 内置 MCP App 控制面板（暖纸浅色 · 深色书卷 · 窄宽双适配）

需要可视化操作时，在 Antigravity 右侧边栏 `+` 菜单或左侧栏打开 **Codex Desktop**（也可用浏览器直接打开 `plugin/ui/panel.html?demo=1` 或 `?demo=1&theme=dark` 离线预览）：

### 暖纸浅色模式（Light）
![Codex Desktop Bridge Light Preview](assets/preview-light.png)

### 深色书卷模式（Dark）
![Codex Desktop Bridge Dark Preview](assets/preview-dark.png)

面板特性：
- **自适应轮询**：有会话执行/排队时 `2.5s` 快刷，全部空闲时自动降频到 `10s`，隐藏标签页自动暂停。
- **实时额度与上下文**：左侧 5h/7d 官方额度条 + 倒计时；对话标题旁实时显示 **上下文占用百分比**（≥70% 琥珀提醒、≥85% 红色提醒）。
- **更新推送条**：自动静默检测 GitHub Releases 新版与本机 Codex CLI 版本（60s 节流 + 限流回退 `bridge-update.json`），支持面板内 **一键 SHA-256 校验更新**。

---

## 快速安装与升级

### 前置条件
- **Google Antigravity 2.x**
- **Python 3.10+**（仅标准库）
- 已安装并登录官方 **Codex CLI**（建议 `>= 0.177.3` 以支持 GPT-6.3-Astra，确认 `codex login status` 正常）与 **Codex 桌面端**

### 安装 / 验收 / 卸载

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

# 卸载（仅删除插件目录，绝不触碰 ~/.codex/ 或项目代码）
python3 install.py uninstall
```

安装或升级完成后，在 Antigravity 中进入 **Customizations → Installed → MCP Servers** 重启 `codex-desktop-bridge_desktop`（或新开对话）即可生效。

---

## 使用示例（Usage）

安装后，内置全局规则 `plugin/rules/AGENTS.md` 与技能 `codex-desktop` 会自动在每个新对话生效。你可以直接用自然语言指挥 Antigravity：

1. **大任务前查官方剩余额度（零 Token 消耗）**
   > “查一下我 Codex 现在的 5 小时额度和周额度还剩多少”
2. **在 Codex 桌面端打开新项目并创建带 Plan / Goal / Skill 的对话**
   > “把 `/path/to/my-repo` 在 Codex 桌面端打开为项目，在里面新建一个对话，用 `gpt-6.3-astra` + `high` + Plan 模式，设一个 Goal：重构登录模块并跑通测试”
3. **读取并继续已有桌面端对话（触发桌面端 Browser Use / Computer Use）**
   > “列出我 Codex 桌面端里最近的对话，读一下某某项目的最新进度，然后发消息让它用桌面端内置浏览器验证页面”
4. **随时动态调参**
   > “把这个 Codex 桌面端对话切到 `gpt-6.3-astra`、`persistent` 强度并开启 Fast 档位”
5. **可选打开右侧控制面板**
   > “打开 Codex 桌面端控制面板”

---

## MCP API 参考（18 个工具）

所有工具均通过 `codex-desktop-bridge_desktop` MCP Server 提供，返回结构化 JSON（`structuredContent` + 文本序列化）。

### 1. Agent 可调用工具（15 个）

| 工具名 | 关键参数 | 返回与行为说明 |
| :--- | :--- | :--- |
| `codex_desktop_health` | 无 | 返回 `ok`、`desktop_running`、`codex_bin`、`codex_version`、本地 DB 路径、可见项目与对话数、`defaults`。 |
| `codex_desktop_get_quota` | 无 | 调用官方 `account/rateLimits/read`，返回 `plan_type`、`five_hour_window` 与 `weekly_window`（`used_percent`、`remaining_percent`、`resets_at`、`resets_in`）。 |
| `codex_desktop_list_projects` | 无 | 返回桌面端侧栏项目列表（`project_id`、`name`、`roots`、`thread_count`）。 |
| `codex_desktop_open_project` | `path` *(必填)*, `name?` | 幂等登记本地目录为 Codex 桌面端项目；若已存在则直接返回原 `project_id`。 |
| `codex_desktop_list_models` | 无 | 返回本机官方可用模型列表（`id`、`display_name`、`default_effort`、`supported_efforts`、`is_default`）及 `configured_defaults`。 |
| `codex_desktop_list_skills` | `cwd?`, `query?` | 列出全局与指定项目目录下已安装的 Codex Skills。 |
| `codex_desktop_list_threads` | `project_id?`, `cwd?`, `query?`, `limit?` | 仅返回桌面端同源对话（`source='vscode'`），包含 `thread_id`、`title`、`model`、`queued_count`、`updated_at`。 |
| `codex_desktop_read_thread` | `thread_id` *(必填)*, `last_turns?`, `max_chars?` | 读取对话状态（`queued`/`running`/`idle`）、`last_turn_outcome`、`context_usage`（`used_tokens`/`context_window`/`used_percent`/`warning_level`/`compaction_count`）、`goal`、`last_assistant_reply`、`recent_messages`。 |
| `codex_desktop_create_thread` | `cwd` *(必填)*, `prompt?`, `project_id?`, `ensure_project?`, `name?`, `model?`, `effort?`, `mode?`, `service_tier?`, `skills?`, `goal_objective?`, `delivery?`, `wait_seconds?` | 新建 `source='vscode'` 桌面端对话；`effort` 支持 `low`/`medium`/`high`/`xhigh`/`max`/`ultra`/`persistent`；`mode` 支持 `default`/`plan`。 |
| `codex_desktop_configure_thread` | `thread_id` *(必填)*, `model?`, `effort?`, `mode?`, `service_tier?`, `name?` | 动态更新已有对话的模型、思考强度、Plan/Default 模式、Fast 档位或标题。 |
| `codex_desktop_set_goal` | `thread_id` *(必填)*, `action` (`get`/`set`/`clear`), `objective?`, `status?`, `token_budget?` | 原生读取、设置或清除对话 Goal。 |
| `codex_desktop_send_message` | `thread_id` *(必填)*, `message` *(必填)*, `delivery?` (`queue`/`app_server`), `model?`, `effort?`, `mode?`, `service_tier?`, `skills?`, `wait_seconds?` | 默认 `delivery="queue"` 走官方 `codex queue` 唤醒桌面端窗口实时执行（保留 Browser Use + Computer Use）；`wait_seconds > 0` 时轮询至回合结束（含 `turn_aborted` 终止态）。 |
| `codex_desktop_export_thread` | `thread_id` *(必填)*, `output_path?`, `max_turns?`, `max_chars_per_message?` | 将桌面端对话的元数据、Goal、上下文用量与完整对话记录导出为 Markdown（可选直接写入文件）。 |
| `codex_desktop_compact_thread` | `thread_id` *(必填)*, `wait_seconds?` | 对空闲桌面端对话调用官方 `thread/compact/start` 手动压缩上下文，并返回压缩前后上下文占用对比。 |
| `codex_desktop_open_panel` | `limit?` | *(按需调用)* 在右侧边栏或左侧全局打开 MCP App 交互面板（资源 URI：`ui://codex-desktop/panel.html`）。 |

### 2. 面板专用工具（App-only，`visibility: ["app"]`，3 个）

不暴露给主模型上下文，仅由 MCP App 面板前端直接调用（零主模型 Token 消耗）：

| 工具名 | 关键参数 | 说明 |
| :--- | :--- | :--- |
| `codex_desktop_app_snapshot` | `force_quota?`, `limit?` | 拉取实时健康状态、会话列表与 120s 缓存的额度 / 项目 / 模型 / Skills 快照。 |
| `codex_desktop_check_update` | `manual?` | 检查 GitHub Releases 最新正式版（含双语亮点与限流回退）及本机 Codex CLI vs npm 最新版。 |
| `codex_desktop_install_update` | `version` *(必填)* | 下载指定正式版 ZIP，执行 SHA-256 + 精确大小 + Zip-Slip 校验并原地覆盖安装。 |

---

## 测试、开发与发版（Testing & Development）

### 1. 隔离单元测试（不触碰真实 `~/.codex`）

```bash
python3 -m unittest discover -s tests -v
```

测试套件 [tests/test_server.py](./tests/test_server.py) 使用临时 SQLite 与临时 JSONL 覆盖：
- `source='vscode'` 桌面端会话过滤（屏蔽 `exec` 会话）
- 注入时间上下文 `<codex_apps_client_time_context>` 清洗
- `turn_aborted` 状态机防卡死（历史中止回合不再误报 `running`）
- rollout `mtime+size` 内存缓存命中与文件变更自动失效
- `token_count` 实时上下文用量与 70% / 85% 告警阈值解析
- 真实 `server.py` MCP stdio 握手、16 个工具注册与 `ui://codex-desktop/panel.html` 资源读取
- GitHub Release 双语亮点解析、发布包解包校验与 Zip-Slip 路径穿越拦截

### 2. 面板 UI 二次开发与离线预览

```bash
# 重新打包单文件 plugin/ui/panel.html（含 @modelcontextprotocol/ext-apps）
cd ui-src
npm install
npm run build
```

打包后可直接用任意浏览器打开 `plugin/ui/panel.html?demo=1`（或 `&theme=dark`）离线检查浅色/深色与窄屏抽屉布局。

### 3. 打包与发布 GitHub Release（供面板更新推送）

```bash
# 生成 dist/codex-desktop-bridge-v<ver>.zip 与带 SHA-256 的 dist/bridge-update.json
python3 scripts/package_release.py --out-dir dist --notes release-notes.md

# 上传到 GitHub Releases（面板即可收到自动更新推送）
gh release create v<ver> dist/codex-desktop-bridge-v<ver>.zip dist/bridge-update.json --notes-file release-notes.md
```

---

## License

[MIT](./LICENSE)
