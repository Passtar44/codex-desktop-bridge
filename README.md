# Codex Desktop Bridge (`codex-desktop-bridge`)

**简体中文** · [English](./README.en.md)

一个**纯 Python 零外部依赖**的 **Google Antigravity 原生插件 + MCP App 实时控制面板**，让你在 Antigravity 中直接操控本机运行的 **Codex 桌面端（Linux / macOS）**——无需脆弱的 Electron CDP 注入、不改 `.asar`、不碰 Antigravity / Google 账号凭证，100% 走 OpenAI 官方本地 CLI 与 `codex app-server` 协议。

---

## 为什么做这个项目？

很多 Antigravity × Codex 插件只调用无头命令行 `codex exec`：
- `codex exec` 产生的对话标记为 `source='exec'`，**不会出现在 Codex 桌面端侧栏里**；
- 独立 CLI 往往拿不到 **Codex 桌面端原生 Browser Use（内置浏览器 / Chrome）**；
- 无法直接在 Antigravity 里管理桌面端的 **Projects、已有对话、Plan 模式、Goal、Skills 与官方 5 小时 / 周额度**。

**Codex Desktop Bridge** 补上了“桌面端 UI 轨”：
- 通过官方 **`codex queue`** 直接向正在运行的 Codex 桌面端投递消息，让你在桌面端窗口里**实时看到完整执行过程**，并完整保留桌面端原生 **Browser Use + Computer Use**；
- 通过官方 **`codex app-server --stdio`** 管理项目、新建同源 `source='vscode'` 对话、切换模型/思考强度/Plan 模式/Fast 档位、挂载 Skills、设置 Goal、读取 **5 小时 & 7 天周官方额度（零 Token 消耗）**；
- 内置符合 **MCP Apps（SEP-1865）** 规范的 Antigravity **右侧边栏 & 左侧全局控制面板**，开箱即用，终端用户安装**无需 Node.js，无需 `pip install`**。

> **双轨协作**：推荐与 [antigravity-codex-monitor](https://github.com/Lyl101010/antigravity-codex-monitor) 搭配使用——后台独立写代码走 CLI 编码轨（Worktree 隔离 + 直播 Diff），需要桌面端可见对话 / Browser Use / 已有桌面端项目上下文 / 查额度时走本插件的桌面端 UI 轨。

---

## 安全与合规边界

- **100% 官方本地协议**：仅调用本机官方 `codex queue` 与 `codex app-server --stdio`，并只读读取 `~/.codex/` 本地 SQLite/JSONL。
- **零凭证触碰**：绝不读取、转发或修改任何 Antigravity / Google 账号凭证，也不读取 `~/.codex/auth.json`。
- **零客户端侵入**：不对 Antigravity 或 Codex Desktop 做 CDP 注入、不修改 `.asar` 文件。
- **能力边界说明**：仅控制 **Codex 模式**；桌面端里单独的「ChatGPT Chat 网页聊天标签页」不走本地 `codex app-server`，不在官方协议控制范围内。

---

## 内置 MCP App 控制面板（暖纸浅色 · 深色书卷 · 窄宽双适配）

安装后在 Antigravity 右侧边栏 `+` 菜单或左侧栏打开 **Codex Desktop**，即可看到（也可直接用浏览器离线打开 `plugin/ui/panel.html?demo=1` 或 `&theme=dark` 预览界面）：

### 暖纸浅色模式（Light）
![Codex Desktop Bridge Light Preview](assets/preview-light.png)

### 深色书卷模式（Dark）
![Codex Desktop Bridge Dark Preview](assets/preview-dark.png)

核心面板能力：
- **实时状态与官方额度**：5 小时滑动窗口剩余百分比 + 重置倒计时、7 天周窗口剩余百分比 + 重置倒计时、订阅档位（零主模型 Token 消耗）。
- **桌面端项目管理**：左侧可折叠项目树 + 搜索过滤 + `+ 打开项目` 一键登记新本地目录。
- **实时对话时间线与调参栏**：顶部直接切换模型、思考强度、Default/Plan 模式与 Fast 开关，下方按编辑风气泡展示对话流与执行中火花进度条，支持 Goal 管理、Skill 挂载和底部直接发送消息到桌面端窗口。
- **窄边栏自适应**：在 Antigravity 右侧窄面板自动切换为抽屉式目录，聊天流与底部输入框始终保持整洁不拥挤，支持中 / EN 与深浅主题一键切换。

---

## 快速安装（无需 Node.js，无需 `pip install`）

### 前置条件
- **Google Antigravity 2.x**
- **Python 3.10+**（仅使用标准库）
- 本机已安装并登录官方 **Codex CLI**（建议 `>= 0.170`，确认 `codex login status` 正常）与 **Codex 桌面端**

### 一键安装与验收

```bash
git clone https://github.com/Passtar44/codex-desktop-bridge.git
cd codex-desktop-bridge

# 1. 环境体检
python3 install.py doctor

# 2. 安装插件到 ~/.gemini/config/plugins/codex-desktop-bridge
python3 install.py install

# 3. 真实 MCP 握手 + UI 资源 + 桌面端健康检查
python3 install.py verify
```

安装完成后，在 Antigravity 中新开对话（或在 `Customizations → Installed → MCP Servers` 重启 `codex-desktop-bridge_desktop`）即可生效。

### 卸载

```bash
python3 install.py uninstall
```

仅删除 `~/.gemini/config/plugins/codex-desktop-bridge/`，绝不触碰 `~/.codex/` 或项目代码。

---

## MCP 工具一览（14 个）

| 工具名 | 作用 |
| :--- | :--- |
| `codex_desktop_open_panel` | 在右侧边栏 / 左侧全局打开 **Codex Desktop** 实时交互控制面板（MCP App） |
| `codex_desktop_app_snapshot` | *(App-only)* 供面板轮询健康状态、额度、项目、模型、Skills 与对话列表（零主模型 Token） |
| `codex_desktop_health` | 检查 Codex 桌面端运行状态、官方 `codex` 版本与本地数据库健康度 |
| `codex_desktop_get_quota` | 通过官方 `account/rateLimits/read` 读取 5 小时与 7 天周剩余额度及重置倒计时 |
| `codex_desktop_list_projects` | 列出 Codex 桌面端侧栏已有项目及各项目对话数 |
| `codex_desktop_open_project` | 在 Codex 桌面端打开/登记本地目录为项目（幂等，不重复创建） |
| `codex_desktop_list_models` | 列出本机官方可用 Codex 模型及支持的思考强度档位 |
| `codex_desktop_list_skills` | 列出全局与项目目录下已安装的 Codex Skills |
| `codex_desktop_list_threads` | 按项目 / 路径 / 关键词检索 Codex 桌面端已有对话 |
| `codex_desktop_read_thread` | 读取已有桌面端对话的历史轮次、状态（`queued`/`running`/`idle`）与 Goal |
| `codex_desktop_create_thread` | 在指定项目内新建 `source='vscode'` 桌面端同源对话（支持模型、思考强度、Plan 模式、Skills、Goal） |
| `codex_desktop_configure_thread` | 动态切换已有对话的模型、思考强度、Plan/Default 模式、Fast 档位或重命名 |
| `codex_desktop_set_goal` | 原生设置、查询或清除对话 Goal（支持目标、状态与 Token 预算） |
| `codex_desktop_send_message` | 向已有桌面端对话发送消息（默认走官方 `codex queue` 唤醒桌面端实时执行，保留 Browser Use + Computer Use） |

---

## 二次开发与测试

```bash
# 运行隔离单元测试（不触碰真实 ~/.codex）
python3 -m unittest discover -s tests -v

# 修改侧栏面板 UI 源码并重新打包为单文件 plugin/ui/panel.html
cd ui-src
npm install
npm run build
```

## License

[MIT](./LICENSE)
