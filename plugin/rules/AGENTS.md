# 双轨操控 Codex 协作规范（Dual-Track Codex Control）

在本机环境中，Antigravity 从每个对话开始即拥有**两条独立且互补的官方 Codex 操控轨道**，均只使用 OpenAI 官方本地 CLI 与只读本地状态（绝不触碰 Antigravity / Google 账号凭证）：

1. **轨道一 · CLI 编码轨（`antigravity-codex-monitor` / `codex-worker` Skill，若已安装）**
   - **定位**：后台编码、重构、补测试、代码审查、多文件修改，以及不需要在 Codex 桌面端窗口展示过程的任务（也支持桌面原生 Computer Use）。
   - **入口**：按 `codex-worker` 技能调用 `open_codex_monitor`（通过本机官方 `codex exec`，带右侧 **Codex Monitor** 实时 Diff/命令直播与自动 Git 安全工作副本）。
   - **说明**：这一轨的会话在 `~/.codex` 中标记为 `exec`，不会出现在 Codex 桌面端侧栏，适合高频、干净的工程派单。

2. **轨道二 · 桌面端 UI 轨（`codex-desktop-bridge` / `codex-desktop` Skill）**
   - **定位**：通过官方 `codex queue` + 官方 `codex app-server --stdio` 操控本机 **Codex 桌面端**，支持：
     - **查询官方额度**：`codex_desktop_get_quota`（实时查 **5 小时窗口剩余额度**与 **7 天周剩余额度**，零 Token 消耗，适合规划大任务前先查余量）。
     - **项目管理**：`codex_desktop_list_projects`（列出桌面端侧栏已有项目）、`codex_desktop_open_project`（在桌面端打开/登记任意本地目录为项目）。
     - **新建/读取/续聊桌面端对话**：`codex_desktop_list_threads`（按项目或关键词检索已有对话）、`codex_desktop_read_thread`（读取已有对话历史、状态与 Goal）、`codex_desktop_create_thread`（在指定项目内新建 `source='vscode'` 同源聊天，支持模型、思考强度、Plan 模式、Skills、Goal）。
     - **动态调参**：`codex_desktop_list_models`、`codex_desktop_list_skills`、`codex_desktop_configure_thread`（切模型、思考强度、Plan/Default 模式、Fast 档位、重命名）、`codex_desktop_set_goal`（原生设置/查看/清除 Goal）。
     - **直接驱动桌面端窗口执行**：`codex_desktop_send_message`（默认走官方 `codex queue` 唤醒桌面端窗口实时执行，保留桌面端原生 **Browser Use + Computer Use**，用户能在桌面端窗口直接看到完整对话并接管）。
   - **能力边界**：仅控制 Codex 模式；桌面端里的普通「ChatGPT Chat 网页聊天模式」不走本地 `codex app-server`，无法通过官方 CLI 协议直接控制。

## 选轨与安全原则
- **默认分工**：纯代码实现/重构/单测优先走**轨道一（CLI 编码轨）**；当用户要求“发到 Codex 桌面端”“打开桌面端项目”“读取/续聊已有桌面端对话”“新建桌面端对话”“切换 Codex 模型/Plan/Goal/Skill”“查 5 小时/周额度”或需要用到**Codex 桌面端自带 Browser Use / 已有桌面端会话上下文**时，走**轨道二（桌面端 UI 轨）**；大任务规划前可先调用 `codex_desktop_get_quota` 看剩余额度。
- **尽量不开侧栏面板**：轨道二的所有操作都会直接实时同步到本机 Codex 桌面端窗口。日常默认直接调用无界面 MCP 工具（`codex_desktop_get_quota` / `open_project` / `create_thread` / `configure_thread` / `set_goal` / `send_message` / `read_thread` 等），**不要主动调用 `codex_desktop_open_panel` 弹出右侧控制面板**，仅在用户明确要求打开面板时再调用。
- **桌面端防误发**：往已有对话发消息前必须先查 `codex_desktop_list_threads` 确认目标 `thread_id`，**切勿擅自向用户无关的项目对话发送消息**；需要全新会话时可直接用 `codex_desktop_open_project` + `codex_desktop_create_thread` 在指定项目目录创建。
- **结果核验**：汇报前核对 `codex_desktop_read_thread` 的实际终态与交付产物。
