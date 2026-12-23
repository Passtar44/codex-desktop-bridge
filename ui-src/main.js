import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

const I18N = {
  zh: {
    brandSub: "桌面端实时桥接",
    running: "桌面端运行中",
    stopped: "桌面端未启动",
    syncing: "实时同步",
    search: "搜索项目或对话...",
    quotaTitle: "官方 Codex 额度",
    fiveHour: "5 小时窗口",
    weekly: "7 天周窗口",
    left: "剩余",
    resetIn: "重置",
    openProj: "打开项目",
    newChat: "新建对话",
    otherChats: "其他桌面端对话",
    noMatch: "未找到匹配的桌面端对话",
    pickHint: "在左侧选择一个 Codex 桌面端对话，或点击右上角新建对话。",
    queued: "排队中",
    active: "执行中",
    idle: "空闲",
    goal: "Goal",
    noGoal: "未设置 Goal",
    setGoal: "设置 Goal",
    editGoal: "修改",
    clearGoal: "清除",
    noSkill: "无 Skill",
    deliveryQueue: "桌面端队列 (Browser/CUA)",
    deliveryApp: "App-Server 直连",
    placeholder: "发消息给这条 Codex 桌面端对话（Ctrl+Enter 发送，支持 Browser Use / Computer Use）...",
    send: "发送到桌面端",
    sending: "发送中...",
    runningNote: "Codex 桌面端正在处理任务...",
    queuedNote: "消息已入队，等待 Codex 桌面端接管...",
    turnBadge: (n) => `第 ${n} 轮`,
    modalOpenTitle: "在 Codex 桌面端打开项目",
    modalNewTitle: "新建 Codex 桌面端对话",
    dirLabel: "项目目录绝对路径",
    projNameLabel: "项目名称（可选）",
    chatNameLabel: "对话标题（可选）",
    modelLabel: "模型",
    effortLabel: "思考强度",
    modeLabel: "协作模式",
    skillLabel: "附带 Skill（可选）",
    goalLabel: "Goal 目标（可选）",
    promptLabel: "首条指令",
    cancel: "取消",
    confirmOpen: "打开项目",
    confirmCreate: "创建对话",
    creating: "创建中...",
    goalPrompt: "输入 Goal 目标描述",
    save: "保存",
    checkUpdate: "检查更新",
    checkingUpdate: "正在检查 GitHub 最新正式版...",
    updateModalTitle: "插件与 CLI 更新",
    currentVer: "当前版本",
    latestVer: "最新正式版",
    updateAvail: (v) => `发现新版本 v${v}`,
    updateTo: (v) => `更新到 v${v}`,
    updateNow: "一键更新",
    updating: "正在下载并校验 SHA-256...",
    reloadNeeded: (v) => `已安装 v${v}，请重载 MCP 生效`,
    reloadGuide: "请在 Antigravity 左侧打开「Customizations → Installed → MCP Servers」，找到 codex-desktop-bridge_desktop，点击「⋮ → Restart」，然后重新打开面板。",
    upToDate: (v) => `当前已是最新正式版 (v${v})`,
    recheck: "重新检查",
    later: "稍后再说",
    close: "关闭",
    cliOutdated: (cur, lat) => `本机 Codex CLI v${cur} 可升级至 v${lat}`,
    cliStatusTitle: "本机 Codex CLI",
    releaseNotes: "查看发布说明",
    dismiss: "忽略",
    copyId: "复制 Thread ID",
    copiedId: "已复制 Thread ID",
    exportMd: "导出 Markdown",
    exportedMd: "已导出对话 Markdown",
    compactTitle: "手动压缩上下文",
    compactDesc: "Codex 将把当前对话较早的内容整理为摘要，降低上下文占用（可能消耗少量额度）。仅在会话空闲时可执行。",
    compactBtn: "立即压缩",
    compacting: "正在压缩上下文...",
    compactedOk: "上下文压缩完成",
  },
  en: {
    brandSub: "Live Desktop Bridge",
    running: "Desktop Running",
    stopped: "Desktop Stopped",
    syncing: "Live Sync",
    search: "Search projects or chats...",
    quotaTitle: "Official Codex Quota",
    fiveHour: "5-Hour Window",
    weekly: "7-Day Weekly",
    left: "left",
    resetIn: "resets",
    openProj: "Open Project",
    newChat: "New Chat",
    otherChats: "Other Desktop Chats",
    noMatch: "No matching Codex Desktop threads",
    pickHint: "Select a Codex Desktop conversation from the sidebar, or start a new one.",
    queued: "Queued",
    active: "Running",
    idle: "Idle",
    goal: "Goal",
    noGoal: "No Goal set",
    setGoal: "Set Goal",
    editGoal: "Edit",
    clearGoal: "Clear",
    noSkill: "No skill",
    deliveryQueue: "Desktop Queue (Browser/CUA)",
    deliveryApp: "App-Server Direct",
    placeholder: "Send a message to this Codex Desktop thread (Ctrl+Enter to send, supports Browser Use & Computer Use)...",
    send: "Send to Desktop",
    sending: "Sending...",
    runningNote: "Codex Desktop is working on this turn...",
    queuedNote: "Queued for Codex Desktop pickup...",
    turnBadge: (n) => `Turn ${n}`,
    modalOpenTitle: "Open Project in Codex Desktop",
    modalNewTitle: "New Codex Desktop Chat",
    dirLabel: "Absolute project directory path",
    projNameLabel: "Display name (optional)",
    chatNameLabel: "Chat title (optional)",
    modelLabel: "Model",
    effortLabel: "Reasoning effort",
    modeLabel: "Mode",
    skillLabel: "Attach Skill (optional)",
    goalLabel: "Goal objective (optional)",
    promptLabel: "Initial prompt",
    cancel: "Cancel",
    confirmOpen: "Open Project",
    confirmCreate: "Create Chat",
    creating: "Creating...",
    goalPrompt: "Enter Goal objective",
    save: "Save",
    checkUpdate: "Check Updates",
    checkingUpdate: "Checking GitHub Releases...",
    updateModalTitle: "Plugin & CLI Updates",
    currentVer: "Installed",
    latestVer: "Latest Release",
    updateAvail: (v) => `New version v${v} available`,
    updateTo: (v) => `Update to v${v}`,
    updateNow: "Update Now",
    updating: "Downloading & verifying SHA-256...",
    reloadNeeded: (v) => `Installed v${v} — reload MCP to activate`,
    reloadGuide: "Open Customizations → Installed → MCP Servers in Antigravity, find codex-desktop-bridge_desktop, click ⋮ → Restart, then reopen this panel.",
    upToDate: (v) => `You're on the latest release (v${v})`,
    recheck: "Check Again",
    later: "Later",
    close: "Close",
    cliOutdated: (cur, lat) => `Local Codex CLI v${cur} -> v${lat} available`,
    cliStatusTitle: "Local Codex CLI",
    releaseNotes: "Release Notes",
    dismiss: "Dismiss",
    copyId: "Copy Thread ID",
    copiedId: "Thread ID copied",
    exportMd: "Export Markdown",
    exportedMd: "Exported Markdown transcript",
    compactTitle: "Compact Context",
    compactDesc: "Codex will summarize earlier turns in this desktop thread to free context window space (may use quota). Requires the thread to be idle.",
    compactBtn: "Compact Now",
    compacting: "Compacting context...",
    compactedOk: "Context compacted",
  },
};

const SVG = {
  star: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M12 2L14.8 9.2L22 12L14.8 14.8L12 22L9.2 14.8L2 12L9.2 9.2L12 2Z" fill="url(#agG)"/><defs><linearGradient id="agG" x1="2" y1="2" x2="22" y2="22"><stop stop-color="#4285F4"/><stop offset="0.55" stop-color="#7B61FF"/><stop offset="1" stop-color="#10A37F"/></linearGradient></defs></svg>`,
  codex: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="13" rx="2.5"/><path d="M8 20h8M12 17v3M8 9l2.6 2L8 13M13 13h3.2"/></svg>`,
  search: `<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>`,
  chev: `<svg class="proj-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 4l4 4-4 4"/></svg>`,
  folder: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/></svg>`,
  menu: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>`,
  refresh: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/></svg>`,
  update: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M5 20h14"/></svg>`,
  copy: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`,
  exportMd: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M12 18v-6"/><path d="M9 15l3 3 3-3"/></svg>`,
  sun: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`,
  moon: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/></svg>`,
  bolt: `<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"/></svg>`,
  plus: `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>`,
};

const DEMO_SNAPSHOT = {
  health: {
    ok: true,
    desktop_running: true,
    codex_version: "codex-cli 0.173.0",
    defaults: { model: "gpt-6.1-terra", reasoning_effort: "high", service_tier: "default" },
  },
  quota: {
    plan_type: "plus",
    five_hour_window: { used_percent: 42, remaining_percent: 58, resets_in: "3h 18m", resets_at: "19:45" },
    weekly_window: { used_percent: 15, remaining_percent: 85, resets_in: "6d 8h", resets_at: "12-09" },
  },
  models: [
    { id: "gpt-6.2-sol", display_name: "GPT-6.2-Sol" },
    { id: "gpt-6.2-astra", display_name: "GPT-6.2-Astra" },
    { id: "gpt-6.1-terra", display_name: "GPT-6.1-Terra" },
  ],
  skills: [
    { name: "academic-ppt", path: "/skills/academic-ppt/SKILL.md" },
    { name: "browser-check", path: "/skills/browser-check/SKILL.md" },
  ],
  projects: [
    { project_id: "p1", name: "web-dashboard", roots: ["/workspace/web-dashboard"], thread_count: 2 },
    { project_id: "p2", name: "research-notes", roots: ["/workspace/research-notes"], thread_count: 1 },
  ],
  threads: [
    {
      thread_id: "demo-1",
      project_id: "p1",
      title: "检查登录页键盘焦点与浏览器交互",
      cwd: "/workspace/web-dashboard",
      model: "gpt-6.2-astra",
      reasoning_effort: "medium",
      updated_at: "2026-12-03 16:28:10",
      queued_count: 0,
    },
    {
      thread_id: "demo-2",
      project_id: "p1",
      title: "修复暗色主题卡片边框对比度",
      cwd: "/workspace/web-dashboard",
      model: "gpt-6.1-terra",
      reasoning_effort: "high",
      updated_at: "2026-12-03 15:40:00",
      queued_count: 0,
    },
    {
      thread_id: "demo-3",
      project_id: "p2",
      title: "整理实验图表并验证引用格式",
      cwd: "/workspace/research-notes",
      model: "gpt-6.2-sol",
      reasoning_effort: "high",
      updated_at: "2026-12-03 11:12:00",
      queued_count: 0,
    },
  ],
};

const DEMO_DETAIL = {
  thread_id: "demo-1",
  title: "检查登录页键盘焦点与浏览器交互",
  cwd: "/workspace/web-dashboard",
  model: "gpt-6.2-astra",
  reasoning_effort: "medium",
  status: "running",
  queued_count: 0,
  goal: { objective: "完成登录页无障碍键盘导航并在内置浏览器验证通过", status: "active" },
  recent_messages: [
    { role: "user", text: "请在 Codex 桌面端打开登录页，检查 Tab 焦点顺序，并修复焦点环不可见的问题。" },
    { role: "assistant", text: "已在 `src/login.css` 补全 `:focus-visible` 暖铜色焦点环，并正在通过 Codex 内置浏览器验证键盘 Tab 跳转顺序。\n\n```css\n.login-btn:focus-visible {\n  outline: 2px solid #c96442;\n  outline-offset: 2px;\n}\n```" },
  ],
};

const params = new URLSearchParams(location.search);
const isDemo = params.get("demo") === "1";

const state = {
  lang: (navigator.language || "").toLowerCase().startsWith("zh") ? "zh" : "en",
  theme: params.get("theme") === "dark" ? "dark" : "light",
  snapshot: isDemo ? DEMO_SNAPSHOT : null,
  selectedThreadId: isDemo ? "demo-1" : "",
  threadDetail: isDemo ? DEMO_DETAIL : null,
  search: "",
  drawerOpen: false,
  mode: "default",
  fast: false,
  modal: "", // "", "openProject", "newChat", "goal"
  busy: false,
  polling: false,
  updateInfo: null,
  checkingUpdate: false,
  updating: false,
  updateDismissed: false,
  autoUpdatePrompted: false,
  toast: "",
  toastTimer: null,
  lastStreamSig: "",
};

const app = new App({ name: "Codex Desktop Bridge", version: "2.5.0" }, {});

function t(k) {
  return (I18N[state.lang] && I18N[state.lang][k]) || I18N.en[k] || k;
}

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMarkdownLite(raw) {
  const text = String(raw || "");
  const parts = text.split(/(```[\s\S]*?```)/g);
  return parts
    .map((part) => {
      if (part.startsWith("```") && part.endsWith("```")) {
        const inner = part.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, "");
        return `<pre><code>${esc(inner)}</code></pre>`;
      }
      let safe = esc(part);
      safe = safe.replace(/`([^`\n]+)`/g, "<code>$1</code>");
      safe = safe.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
      return safe
        .split(/\n{2,}/)
        .filter((p) => p.trim())
        .map((p) => `<p>${p.replace(/\n/g, "<br/>")}</p>`)
        .join("");
    })
    .join("");
}

function shortTime(ts) {
  if (!ts) return "";
  const m = String(ts).match(/(\d{2}-\d{2}\s+\d{2}:\d{2})|(\d{2}:\d{2})/);
  return m ? m[0] : String(ts).slice(0, 16);
}

function showToast(msg) {
  state.toast = msg;
  const host = document.getElementById("toast-host");
  if (host) host.innerHTML = msg ? `<div class="toast">${esc(msg)}</div>` : "";
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    state.toast = "";
    const h = document.getElementById("toast-host");
    if (h) h.innerHTML = "";
  }, 3000);
}

function parseResult(res) {
  if (!res) return null;
  if (res.structuredContent && typeof res.structuredContent === "object") return res.structuredContent;
  const txt = (res.content || []).find((c) => c.type === "text")?.text;
  if (!txt) return null;
  try { return JSON.parse(txt); } catch { return { raw: txt }; }
}

async function callTool(name, args = {}) {
  if (isDemo) {
    showToast(`Demo mode: ${name}`);
    return null;
  }
  const res = await app.callServerTool({ name, arguments: args });
  const data = parseResult(res);
  if (res?.isError) throw new Error((data && (data.raw || data.error)) || `${name} failed`);
  return data;
}

function buildSkeleton() {
  document.getElementById("root").innerHTML = `
    <div class="shell" id="shell">
      <div class="drawer-scrim" id="drawer-scrim"></div>
      <aside class="sidebar">
        <div class="brand-bar">
          <div class="medals">
            <span class="medal">${SVG.star}</span>
            <span class="medal medal-codex">${SVG.codex}</span>
          </div>
          <div style="min-width:0">
            <div class="brand-name">Antigravity<span class="brand-x">×</span>Codex</div>
            <div class="brand-sub" id="brand-sub"></div>
          </div>
        </div>
        <div class="side-pad">
          <div class="search-wrap">
            ${SVG.search}
            <input class="search-input" id="search-input" type="search" />
          </div>
        </div>
        <div class="quota-box" id="quota-box"></div>
        <div class="side-actions">
          <button class="btn" id="btn-open-proj">${SVG.plus}<span id="lbl-open-proj"></span></button>
          <button class="btn clay" id="btn-new-chat">${SVG.plus}<span id="lbl-new-chat"></span></button>
        </div>
        <div class="tree-scroll" id="tree-scroll"></div>
      </aside>

      <main class="stage">
        <header class="stage-header">
          <div class="head-left">
            <button class="btn ghost icon-only drawer-toggle" id="btn-drawer" aria-label="Menu">${SVG.menu}</button>
            <div class="head-title-wrap">
              <div class="head-title" id="head-title">Codex Desktop</div>
              <div class="head-sub" id="head-sub"></div>
            </div>
          </div>
          <div class="head-controls">
            <select class="compact-select" id="sel-model" title="Model"></select>
            <select class="compact-select" id="sel-effort" title="Effort">
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
              <option value="xhigh">xhigh</option>
              <option value="max">max</option>
              <option value="ultra">ultra</option>
            </select>
            <div class="seg" id="seg-mode">
              <button class="seg-btn on" data-mode="default">Default</button>
              <button class="seg-btn" data-mode="plan">Plan</button>
            </div>
            <button class="fast-toggle" id="btn-fast" role="switch" aria-checked="false" title="Codex Fast">
              <span class="switch-track"><span class="switch-thumb"></span></span>
              <span>${SVG.bolt}Fast</span>
            </button>
            <span class="sync-pill"><span class="status-dot ok"></span><span id="lbl-sync"></span></span>
            <button class="btn ghost icon-only" id="btn-copy-id" title="Copy Thread ID">${SVG.copy}</button>
            <button class="btn ghost icon-only" id="btn-export-md" title="Export Markdown">${SVG.exportMd}</button>
            <button class="btn ghost icon-only" id="btn-theme" title="Theme"></button>
            <button class="btn ghost" id="btn-lang" style="font-size:11px;padding:3px 6px"></button>
            <button class="btn ghost icon-only" id="btn-update-check" title="Check Updates">${SVG.update}</button>
            <button class="btn ghost icon-only" id="btn-refresh" title="Refresh">${SVG.refresh}</button>
          </div>
        </header>

        <div class="update-ribbon" id="update-ribbon" hidden></div>
        <div class="goal-ribbon" id="goal-ribbon" hidden></div>
        <div class="stream" id="stream"></div>

        <div class="composer-dock" id="composer-dock">
          <div class="composer-box">
            <textarea class="composer-input" id="composer-input" rows="2"></textarea>
            <div class="composer-foot">
              <div class="composer-left">
                <select class="compact-select" id="sel-skill"></select>
                <select class="compact-select" id="sel-delivery">
                  <option value="queue"></option>
                  <option value="app_server"></option>
                </select>
              </div>
              <button class="btn clay" id="btn-send"></button>
            </div>
          </div>
        </div>
      </main>
    </div>
    <div id="modal-host"></div>
    <div id="toast-host"></div>
  `;

  document.getElementById("btn-drawer").addEventListener("click", () => {
    state.drawerOpen = !state.drawerOpen;
    document.getElementById("shell").classList.toggle("drawer-open", state.drawerOpen);
  });
  document.getElementById("drawer-scrim").addEventListener("click", () => {
    state.drawerOpen = false;
    document.getElementById("shell").classList.remove("drawer-open");
  });
  document.getElementById("search-input").addEventListener("input", (e) => {
    state.search = e.target.value;
    renderTree();
  });
  document.getElementById("btn-theme").addEventListener("click", () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", state.theme);
    renderChromeText();
  });
  document.getElementById("btn-lang").addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    renderAll();
  });
  document.getElementById("btn-copy-id").addEventListener("click", async () => {
    if (!state.selectedThreadId) return;
    try {
      await navigator.clipboard.writeText(state.selectedThreadId);
      showToast(`${t("copiedId")}: ${state.selectedThreadId.slice(0, 8)}...`);
    } catch {
      showToast(state.selectedThreadId);
    }
  });
  document.getElementById("btn-export-md").addEventListener("click", async () => {
    if (!state.selectedThreadId) return;
    try {
      const res = await callTool("codex_desktop_export_thread", { thread_id: state.selectedThreadId });
      if (res?.markdown) {
        const blob = new Blob([res.markdown], { type: "text/markdown;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `codex-${state.selectedThreadId.slice(0, 8)}.md`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        showToast(`${t("exportedMd")} (${res.message_count || 0})`);
      }
    } catch (err) {
      showToast(err.message);
    }
  });
  document.getElementById("btn-update-check").addEventListener("click", () => {
    openModal("update");
    checkForUpdates(true);
  });
  document.getElementById("btn-refresh").addEventListener("click", () => refreshSnapshot(true));
  document.getElementById("btn-open-proj").addEventListener("click", () => openModal("openProject"));
  document.getElementById("btn-new-chat").addEventListener("click", () => openModal("newChat"));

  document.getElementById("sel-model").addEventListener("change", () => applyThreadConfig());
  document.getElementById("sel-effort").addEventListener("change", () => applyThreadConfig());
  document.querySelectorAll("#seg-mode .seg-btn").forEach((b) => {
    b.addEventListener("click", () => {
      state.mode = b.getAttribute("data-mode");
      renderControls();
      applyThreadConfig();
    });
  });
  document.getElementById("btn-fast").addEventListener("click", () => {
    state.fast = !state.fast;
    renderControls();
    applyThreadConfig();
  });

  const inp = document.getElementById("composer-input");
  inp.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      handleSend();
    }
  });
  document.getElementById("btn-send").addEventListener("click", handleSend);
}

function renderChromeText() {
  const health = state.snapshot?.health || {};
  const dotCls = health.desktop_running ? "ok" : "warn";
  document.getElementById("brand-sub").innerHTML =
    `<span class="status-dot ${dotCls}"></span><span>${health.desktop_running ? t("running") : t("stopped")}</span>`;
  document.getElementById("search-input").placeholder = t("search");
  document.getElementById("lbl-open-proj").textContent = t("openProj");
  document.getElementById("lbl-new-chat").textContent = t("newChat");
  document.getElementById("lbl-sync").textContent = t("syncing");
  document.getElementById("btn-theme").innerHTML = state.theme === "dark" ? SVG.sun : SVG.moon;
  document.getElementById("btn-lang").textContent = state.lang === "zh" ? "EN" : "中文";
  document.getElementById("composer-input").placeholder = t("placeholder");
  const delSel = document.getElementById("sel-delivery");
  delSel.options[0].textContent = t("deliveryQueue");
  delSel.options[1].textContent = t("deliveryApp");
  const sendBtn = document.getElementById("btn-send");
  sendBtn.textContent = state.busy ? t("sending") : t("send");
  sendBtn.disabled = state.busy || !state.selectedThreadId;
}

function fillClass(used) {
  if (typeof used !== "number") return "sage";
  if (used >= 90) return "crimson";
  if (used >= 70) return "amber";
  return "sage";
}

function renderQuota() {
  const q = state.snapshot?.quota || {};
  const w5 = q.five_hour_window;
  const wk = q.weekly_window;
  const plan = q.plan_type ? String(q.plan_type).toUpperCase() : "";
  const row = (label, win) => {
    if (!win) return `<div class="q-row"><div class="q-meta"><span class="q-label">${esc(label)}</span><span class="q-val">--</span></div><div class="q-track"><div class="q-fill" style="width:0%"></div></div></div>`;
    const used = Number(win.used_percent ?? 0);
    const rem = Number(win.remaining_percent ?? (100 - used));
    return `
      <div class="q-row">
        <div class="q-meta">
          <span class="q-label">${esc(label)}</span>
          <span class="q-val">${rem}% ${t("left")}<span class="q-reset">${win.resets_in ? `· ${esc(win.resets_in)}` : ""}</span></span>
        </div>
        <div class="q-track"><div class="q-fill ${fillClass(used)}" style="width:${Math.min(100, Math.max(0, rem))}%"></div></div>
      </div>
    `;
  };
  document.getElementById("quota-box").innerHTML = `
    <div class="quota-top">
      <span>${t("quotaTitle")}</span>
      ${plan ? `<span class="plan-chip">${esc(plan)}</span>` : ""}
    </div>
    ${row(t("fiveHour"), w5)}
    ${row(t("weekly"), wk)}
  `;
}

function renderTree() {
  const snap = state.snapshot;
  const box = document.getElementById("tree-scroll");
  if (!snap) {
    box.innerHTML = `<div class="empty-stage">Loading...</div>`;
    return;
  }
  const q = state.search.trim().toLowerCase();
  const projects = snap.projects || [];
  const threads = (snap.threads || []).filter((th) => {
    if (!q) return true;
    const hay = `${th.title || ""} ${th.name || ""} ${th.cwd || ""} ${th.thread_id || ""}`.toLowerCase();
    return hay.includes(q);
  });

  const buckets = projects.map((p) => ({
    id: p.project_id,
    name: p.name,
    roots: (p.roots || []).map((r) => r.toLowerCase()),
    threads: [],
  }));
  const unassigned = [];

  for (const th of threads) {
    let target = buckets.find((b) => th.project_id && b.id === th.project_id);
    if (!target && th.cwd) {
      const lc = th.cwd.toLowerCase();
      target = buckets.find((b) => b.roots.includes(lc));
    }
    if (target) target.threads.push(th);
    else unassigned.push(th);
  }

  const visibleBuckets = buckets.filter((b) => !q || b.threads.length > 0 || b.name.toLowerCase().includes(q));
  if (unassigned.length) {
    visibleBuckets.push({ id: "__other__", name: t("otherChats"), roots: [], threads: unassigned });
  }

  if (!visibleBuckets.length) {
    box.innerHTML = `<div class="empty-stage">${t("noMatch")}</div>`;
    return;
  }

  box.innerHTML = visibleBuckets
    .map((b, idx) => {
      const openAttr = idx < 3 || b.threads.some((x) => x.thread_id === state.selectedThreadId) || q ? "open" : "";
      const cards = b.threads
        .map((th) => {
          const isAct = th.thread_id === state.selectedThreadId;
          const dot = (th.queued_count || 0) > 0 ? "warn" : isAct && state.threadDetail?.status === "running" ? "run" : "ok";
          return `
            <button class="t-card ${isAct ? "active" : ""}" data-tid="${esc(th.thread_id)}">
              <div class="t-row1">
                <span class="t-title">${esc(th.title)}</span>
                <span class="status-dot ${dot}"></span>
              </div>
              <div class="t-row2">
                <span class="mini-flow">✦ → ⌘</span>
                <span>${esc(shortTime(th.updated_at))}</span>
                ${th.model ? `<span>· ${esc(th.model)}</span>` : ""}
              </div>
            </button>
          `;
        })
        .join("");
      return `
        <details class="proj-group" ${openAttr}>
          <summary class="proj-summary">
            ${SVG.chev}
            ${SVG.folder}
            <span class="proj-name">${esc(b.name)}</span>
            <span class="proj-count">${b.threads.length}</span>
          </summary>
          <div class="thread-stack">${cards || `<div style="padding:4px 8px;font-size:11px;color:var(--ink-3)">--</div>`}</div>
        </details>
      `;
    })
    .join("");

  box.querySelectorAll(".t-card").forEach((el) => {
    el.addEventListener("click", () => {
      const tid = el.getAttribute("data-tid");
      state.drawerOpen = false;
      document.getElementById("shell").classList.remove("drawer-open");
      selectThread(tid);
    });
  });
}

function renderControls() {
  const models = state.snapshot?.models || [];
  const skills = state.snapshot?.skills || [];
  const d = state.threadDetail;

  const selModel = document.getElementById("sel-model");
  const curModel = d?.model || state.snapshot?.health?.defaults?.model || "";
  const modelHtml = models
    .map((m) => `<option value="${esc(m.id)}">${esc(m.display_name || m.id)}</option>`)
    .join("");
  if (selModel.dataset.sig !== modelHtml) {
    selModel.innerHTML = modelHtml;
    selModel.dataset.sig = modelHtml;
  }
  if (curModel) selModel.value = curModel;
  selModel.disabled = !state.selectedThreadId;

  const selEff = document.getElementById("sel-effort");
  const curModelObj = models.find((m) => m.id === (selModel.value || curModel));
  const efforts = (curModelObj?.supported_efforts?.length ? curModelObj.supported_efforts : ["low", "medium", "high", "xhigh", "max", "ultra", "persistent"]);
  const curEff = d?.reasoning_effort || state.snapshot?.health?.defaults?.reasoning_effort || "high";
  const allEfforts = efforts.includes(curEff) ? efforts : [...efforts, curEff];
  const effHtml = allEfforts.map((e) => `<option value="${esc(e)}">${esc(e)}</option>`).join("");
  if (selEff.dataset.sig !== effHtml) {
    selEff.innerHTML = effHtml;
    selEff.dataset.sig = effHtml;
  }
  selEff.value = curEff;
  selEff.disabled = !state.selectedThreadId;

  document.querySelectorAll("#seg-mode .seg-btn").forEach((b) => {
    b.classList.toggle("on", b.getAttribute("data-mode") === state.mode);
    b.disabled = !state.selectedThreadId;
  });
  const fastBtn = document.getElementById("btn-fast");
  fastBtn.setAttribute("aria-checked", state.fast ? "true" : "false");
  fastBtn.disabled = !state.selectedThreadId;

  const selSkill = document.getElementById("sel-skill");
  const prevSkill = selSkill.value;
  const skHtml = [`<option value="">${t("noSkill")}</option>`]
    .concat(skills.map((s) => `<option value="${esc(s.name)}">$${esc(s.name)}</option>`))
    .join("");
  if (selSkill.dataset.sig !== skHtml) {
    selSkill.innerHTML = skHtml;
    selSkill.dataset.sig = skHtml;
    if (prevSkill) selSkill.value = prevSkill;
  }
}

function renderHeaderAndGoal() {
  const d = state.threadDetail;
  const titleEl = document.getElementById("head-title");
  const subEl = document.getElementById("head-sub");
  const goalEl = document.getElementById("goal-ribbon");

  if (!state.selectedThreadId || !d) {
    titleEl.innerHTML = `<span>Codex Desktop</span>`;
    subEl.textContent = state.snapshot?.health?.codex_version || "";
    goalEl.hidden = true;
    return;
  }

  const stCls = d.status === "running" ? "run" : d.status === "queued" ? "queued" : "done";
  const stTxt = d.status === "running" ? t("active") : d.status === "queued" ? t("queued") : t("idle");
  const ctx = d.context_usage;
  const ctxBadge = ctx && typeof ctx.used_percent === "number"
    ? `<button type="button" class="ctx-chip ${esc(ctx.warning_level || "ok")}" id="btn-ctx-compact" style="cursor:pointer" title="${esc(`${ctx.used_tokens.toLocaleString()} / ${ctx.context_window.toLocaleString()} tokens — ${t("compactTitle")}`)}">${state.lang === "zh" ? "上下文" : "Ctx"} ${esc(String(Math.round(ctx.used_percent)))}%</button>`
    : "";
  titleEl.innerHTML = `<span style="overflow:hidden;text-overflow:ellipsis">${esc(d.title)}</span><span class="state-chip ${stCls}"><span class="status-dot ${stCls === "done" ? "ok" : stCls === "run" ? "run" : "warn"}"></span>${stTxt}</span>${ctxBadge}`;
  titleEl.querySelector("#btn-ctx-compact")?.addEventListener("click", () => openModal("compact"));
  subEl.textContent = `${d.model || ""} · ${d.reasoning_effort || ""} · ${d.cwd || ""}`;

  const obj = d.goal?.objective || "";
  goalEl.hidden = false;
  goalEl.innerHTML = `
    <div class="goal-text">
      <span class="goal-badge">${t("goal")}</span>
      <span>${obj ? esc(obj) : `<span style="color:var(--ink-3)">${t("noGoal")}</span>`}</span>
    </div>
    <div style="display:flex;gap:5px;flex-shrink:0">
      <button class="btn" id="btn-goal-edit">${obj ? t("editGoal") : t("setGoal")}</button>
      ${obj ? `<button class="btn ghost" id="btn-goal-clear" style="color:var(--crimson)">${t("clearGoal")}</button>` : ""}
    </div>
  `;
  document.getElementById("btn-goal-edit")?.addEventListener("click", () => openModal("goal"));
  document.getElementById("btn-goal-clear")?.addEventListener("click", async () => {
    try {
      await callTool("codex_desktop_set_goal", { thread_id: state.selectedThreadId, action: "clear" });
      showToast("Goal cleared");
      await selectThread(state.selectedThreadId);
    } catch (err) { showToast(err.message); }
  });
}

function renderStream() {
  const stream = document.getElementById("stream");
  const d = state.threadDetail;
  if (!state.selectedThreadId || !d) {
    stream.innerHTML = `
      <div class="empty-stage">
        <div class="medals">
          <span class="medal">${SVG.star}</span>
          <span class="medal medal-codex">${SVG.codex}</span>
        </div>
        <div style="font-family:var(--serif);font-size:16px;color:var(--ink)">Antigravity × Codex Desktop</div>
        <div>${t("pickHint")}</div>
      </div>
    `;
    state.lastStreamSig = "";
    return;
  }

  const msgs = d.recent_messages || [];
  const sig = JSON.stringify([d.thread_id, d.status, d.queued_count, msgs.length, msgs[msgs.length - 1]?.text?.slice(-60)]);
  if (sig === state.lastStreamSig) return;
  const nearBottom = stream.scrollHeight - stream.scrollTop - stream.clientHeight < 90;
  state.lastStreamSig = sig;

  let turnNo = 0;
  const blocks = msgs
    .map((m) => {
      if (m.role === "user") {
        turnNo += 1;
        return `
          <div class="turn-user">
            <div class="turn-meta">
              <span class="turn-pill">${t("turnBadge")(turnNo)}</span>
              <span>Antigravity</span>
              <span class="avatar-sm">${SVG.star}</span>
            </div>
            <div class="user-bubble">${esc(m.text)}</div>
          </div>
        `;
      }
      return `
        <div class="turn-codex">
          <span class="avatar-sm" style="color:var(--clay)">${SVG.codex}</span>
          <div class="codex-col">
            <div class="codex-head">
              <span class="codex-name">Codex</span>
              <span class="codex-model">${esc(d.model || "")}${d.reasoning_effort ? ` · ${esc(d.reasoning_effort)}` : ""}</span>
            </div>
            <div class="reply-card">${renderMarkdownLite(m.text)}</div>
          </div>
        </div>
      `;
    })
    .join("");

  const liveBlock =
    d.status === "running" || d.status === "queued"
      ? `
        <div class="turn-codex">
          <span class="avatar-sm" style="color:var(--clay)">${SVG.codex}</span>
          <div class="codex-col">
            <div class="live-card">
              <div class="live-head">
                <span>${d.status === "queued" ? t("queuedNote") : t("runningNote")}</span>
                <span class="state-chip ${d.status === "queued" ? "queued" : "run"}">${d.status === "queued" ? t("queued") : t("active")}</span>
              </div>
              <div class="spark-track"><div class="spark-bar"></div></div>
              <div class="dots-anim"><span></span><span></span><span></span><em style="font-style:normal;margin-left:4px">${t("syncing")}</em></div>
            </div>
          </div>
        </div>
      `
      : "";

  stream.innerHTML = `<div class="stream-inner">${blocks}${liveBlock}</div>`;
  if (nearBottom || !msgs.length) {
    stream.scrollTop = stream.scrollHeight;
  }
}

function renderUpdateBanner() {
  const btn = document.getElementById("btn-update-check");
  const u = state.updateInfo;
  if (btn) {
    btn.classList.toggle("has-update", Boolean(u && (u.update_available || u.reload_required)));
    btn.title = t("checkUpdate");
  }
  const el = document.getElementById("update-ribbon");
  if (!el) return;
  if (!u || state.updateDismissed) {
    el.hidden = true;
    el.innerHTML = "";
    return;
  }
  if (u.reload_required) {
    el.className = "update-ribbon reload";
    el.hidden = false;
    el.innerHTML = `
      <div class="update-ribbon-main">
        <div class="update-ribbon-title">
          <span class="update-badge">v${esc(u.installed_version)}</span>
          <span>${esc(t("reloadNeeded")(u.installed_version))}</span>
        </div>
      </div>
      <div class="update-ribbon-actions">
        <button class="btn ghost" id="btn-upd-detail">${t("checkUpdate")}</button>
        <button class="btn ghost" id="btn-upd-dismiss">${t("dismiss")}</button>
      </div>
    `;
    el.querySelector("#btn-upd-detail")?.addEventListener("click", () => openModal("update"));
    el.querySelector("#btn-upd-dismiss")?.addEventListener("click", () => {
      state.updateDismissed = true;
      renderUpdateBanner();
    });
    return;
  }
  if (u.update_available && u.available_version) {
    const langKey = state.lang === "zh" ? "zh" : "en";
    const notes = (u.highlights?.[langKey]?.length ? u.highlights[langKey] : u.highlights?.zh || u.highlights?.en || []);
    el.className = "update-ribbon";
    el.hidden = false;
    el.innerHTML = `
      <div class="update-ribbon-main">
        <div class="update-ribbon-title">
          <span class="update-badge">v${esc(u.available_version)}</span>
          <span>${esc(t("updateAvail")(u.available_version))}</span>
        </div>
        ${notes.length ? `<div class="update-ribbon-notes">${notes.map((n) => `• ${esc(n)}`).join(" &nbsp; ")}</div>` : ""}
      </div>
      <div class="update-ribbon-actions">
        <button class="btn clay" id="btn-upd-open">${t("updateTo")(u.available_version)}</button>
        <button class="btn ghost" id="btn-upd-dismiss">${t("dismiss")}</button>
      </div>
    `;
    el.querySelector("#btn-upd-open")?.addEventListener("click", () => openModal("update"));
    el.querySelector("#btn-upd-dismiss")?.addEventListener("click", () => {
      state.updateDismissed = true;
      renderUpdateBanner();
    });
    return;
  }
  const cli = u.cli;
  if (cli?.update_available && cli.standalone_version && cli.latest_version) {
    el.className = "update-ribbon";
    el.hidden = false;
    el.innerHTML = `
      <div class="update-ribbon-main">
        <div class="update-ribbon-title">
          <span class="update-badge">CLI</span>
          <span>${esc(t("cliOutdated")(cli.standalone_version, cli.latest_version))}</span>
        </div>
        <div class="update-ribbon-notes"><code>${esc(cli.upgrade_command)}</code></div>
      </div>
      <div class="update-ribbon-actions">
        <button class="btn ghost" id="btn-upd-dismiss">${t("dismiss")}</button>
      </div>
    `;
    el.querySelector("#btn-upd-dismiss")?.addEventListener("click", () => {
      state.updateDismissed = true;
      renderUpdateBanner();
    });
    return;
  }
  el.hidden = true;
  el.innerHTML = "";
}

async function checkForUpdates(manual = false) {
  if (isDemo) {
    state.updateInfo = {
      installed_version: "2.4.1",
      latest_version: "2.4.2",
      available_version: "2.4.2",
      update_available: true,
      can_auto_install: true,
      reload_required: false,
      release_url: "https://github.com/Passtar44/codex-desktop-bridge/releases/latest",
      highlights: {
        zh: ["新增居中弹窗式更新提示与一键校验升级", "修复额度进度条宽度按剩余百分比显示"],
        en: ["Added centered update dialog with one-click verified upgrade", "Fixed quota bars to fill by remaining percentage"],
      },
      cli: { standalone_version: "0.177.4", desktop_version: "0.177.1", latest_version: "0.177.4", update_available: false },
    };
    renderUpdateBanner();
    if (state.modal === "update") openModal("update");
    return;
  }
  state.checkingUpdate = true;
  if (state.modal === "update") openModal("update");
  try {
    const info = await callTool("codex_desktop_check_update", { manual });
    if (info) {
      state.updateInfo = info;
      if (manual) state.updateDismissed = false;
      renderUpdateBanner();
      if (!manual && !state.autoUpdatePrompted && !state.modal && (info.update_available || info.reload_required)) {
        state.autoUpdatePrompted = true;
        openModal("update");
      } else if (state.modal === "update") {
        openModal("update");
      }
    }
  } catch (err) {
    if (manual) {
      state.updateInfo = { ...(state.updateInfo || {}), check_error: err.message };
      if (state.modal === "update") openModal("update");
      else showToast(err.message);
    }
  } finally {
    state.checkingUpdate = false;
    if (state.modal === "update") openModal("update");
  }
}

async function installPluginUpdate(version) {
  if (state.updating || !version) return;
  state.updating = true;
  renderUpdateBanner();
  if (state.modal === "update") openModal("update");
  try {
    const res = await callTool("codex_desktop_install_update", { version });
    if (res) {
      state.updateInfo = { ...(state.updateInfo || {}), ...res, update_available: false };
      state.updateDismissed = false;
      renderUpdateBanner();
      if (state.modal === "update") openModal("update");
      showToast(t("reloadNeeded")(res.installed_version || version));
    }
  } catch (err) {
    showToast(err.message);
  } finally {
    state.updating = false;
    renderUpdateBanner();
    if (state.modal === "update") openModal("update");
  }
}

function renderAll() {
  renderChromeText();
  renderQuota();
  renderTree();
  renderControls();
  renderHeaderAndGoal();
  renderUpdateBanner();
  renderStream();
}

function openModal(kind) {
  state.modal = kind;
  const host = document.getElementById("modal-host");
  if (!kind) {
    host.innerHTML = "";
    return;
  }
  const models = state.snapshot?.models || [];
  const skills = state.snapshot?.skills || [];
  const defCwd = state.threadDetail?.cwd || state.snapshot?.projects?.[0]?.roots?.[0] || "";
  const defModel = state.snapshot?.health?.defaults?.model || models[0]?.id || "";

  if (kind === "openProject") {
    host.innerHTML = `
      <div class="modal-backdrop" id="m-bg">
        <div class="modal-card">
          <div class="modal-title">${t("modalOpenTitle")}</div>
          <div class="field"><label>${t("dirLabel")}</label><input id="m-path" placeholder="/path/to/project" /></div>
          <div class="field"><label>${t("projNameLabel")}</label><input id="m-pname" placeholder="My Project" /></div>
          <div class="modal-foot">
            <button class="btn" id="m-cancel">${t("cancel")}</button>
            <button class="btn clay" id="m-ok">${t("confirmOpen")}</button>
          </div>
        </div>
      </div>
    `;
    document.getElementById("m-ok").addEventListener("click", async () => {
      const path = document.getElementById("m-path").value.trim();
      const name = document.getElementById("m-pname").value.trim();
      if (!path) return;
      try {
        const res = await callTool("codex_desktop_open_project", { path, ...(name ? { name } : {}) });
        openModal("");
        showToast(res?.created ? `Opened: ${res.name}` : `Project ready: ${res?.name || path}`);
        await refreshSnapshot(true);
      } catch (err) { showToast(err.message); }
    });
  } else if (kind === "update") {
    const u = state.updateInfo || {};
    const curVer = u.installed_version || "2.4.2";
    const langKey = state.lang === "zh" ? "zh" : "en";
    const notes = (u.highlights?.[langKey]?.length ? u.highlights[langKey] : u.highlights?.zh || u.highlights?.en || []);
    const cli = u.cli || {};
    const rowCls = u.reload_required ? "reload" : u.update_available ? "available" : "";
    let statusHtml = "";
    if (state.checkingUpdate && !u.latest_version && !u.reload_required) {
      statusHtml = `<div class="upd-ver-row"><span>${esc(t("checkingUpdate"))}</span></div>`;
    } else if (u.reload_required) {
      statusHtml = `
        <div class="upd-ver-row reload">
          <span><strong>${esc(t("reloadNeeded")(curVer))}</strong></span>
          <span class="update-badge">v${esc(curVer)}</span>
        </div>
        <p class="upd-guide">${esc(t("reloadGuide"))}</p>
      `;
    } else if (u.update_available && u.available_version) {
      statusHtml = `
        <div class="upd-ver-row available">
          <span><strong>${esc(t("updateAvail")(u.available_version))}</strong></span>
          <span>v${esc(curVer)} → <strong>v${esc(u.available_version)}</strong></span>
        </div>
        ${notes.length ? `<ul class="upd-list">${notes.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>` : ""}
      `;
    } else if (u.check_error) {
      statusHtml = `<div class="upd-ver-row"><span>${esc(u.check_error)}</span></div>`;
    } else {
      statusHtml = `
        <div class="upd-ver-row">
          <span>${esc(t("upToDate")(curVer))}</span>
          <span class="update-badge" style="background:#10a37f">v${esc(curVer)}</span>
        </div>
      `;
    }
    const cliHtml = (cli.standalone_version || cli.desktop_version)
      ? `
        <div class="upd-cli-box">
          <div><strong>${esc(t("cliStatusTitle"))}</strong>: ${cli.standalone_version ? `CLI v${esc(cli.standalone_version)}` : "--"}${cli.desktop_version ? ` · Desktop v${esc(cli.desktop_version)}` : ""}${cli.latest_version ? ` · npm v${esc(cli.latest_version)}` : ""}</div>
          ${cli.update_available && cli.upgrade_command ? `<div>${esc(t("cliOutdated")(cli.standalone_version, cli.latest_version))}</div><code>${esc(cli.upgrade_command)}</code>` : ""}
        </div>
      `
      : "";
    const primaryBtn = u.update_available && u.available_version && u.can_auto_install && !u.reload_required
      ? `<button class="btn clay" id="m-upd-install" ${state.updating ? "disabled" : ""}>${esc(state.updating ? t("updating") : t("updateTo")(u.available_version))}</button>`
      : `<button class="btn clay" id="m-upd-recheck" ${state.checkingUpdate ? "disabled" : ""}>${esc(state.checkingUpdate ? t("checkingUpdate") : t("recheck"))}</button>`;
    host.innerHTML = `
      <div class="modal-backdrop" id="m-bg">
        <div class="modal-card upd-modal-card">
          <div class="modal-title">${esc(t("updateModalTitle"))}</div>
          ${statusHtml}
          ${cliHtml}
          <div class="modal-foot">
            ${u.release_url ? `<a class="btn ghost" href="${esc(u.release_url)}" target="_blank" rel="noreferrer">${esc(t("releaseNotes"))}</a>` : ""}
            <button class="btn" id="m-cancel">${esc(u.update_available ? t("later") : t("close"))}</button>
            ${primaryBtn}
          </div>
        </div>
      </div>
    `;
    document.getElementById("m-upd-install")?.addEventListener("click", () => installPluginUpdate(u.available_version));
    document.getElementById("m-upd-recheck")?.addEventListener("click", () => checkForUpdates(true));
  } else if (kind === "compact") {
    const ctx = state.threadDetail?.context_usage;
    const ctxText = ctx
      ? `${ctx.used_percent}% (${ctx.used_tokens.toLocaleString()} / ${ctx.context_window.toLocaleString()} tokens)`
      : "--";
    host.innerHTML = `
      <div class="modal-backdrop" id="m-bg">
        <div class="modal-card upd-modal-card">
          <div class="modal-title">${esc(t("compactTitle"))}</div>
          <div class="upd-ver-row"><span>${state.lang === "zh" ? "当前上下文" : "Current Context"}</span><strong>${esc(ctxText)}</strong></div>
          <p class="upd-guide">${esc(t("compactDesc"))}</p>
          <div class="modal-foot">
            <button class="btn" id="m-cancel">${esc(t("cancel"))}</button>
            <button class="btn clay" id="m-compact-ok">${esc(t("compactBtn"))}</button>
          </div>
        </div>
      </div>
    `;
    document.getElementById("m-compact-ok")?.addEventListener("click", async (ev) => {
      if (!state.selectedThreadId) return;
      const btn = ev.currentTarget;
      btn.disabled = true;
      btn.textContent = t("compacting");
      try {
        await callTool("codex_desktop_compact_thread", { thread_id: state.selectedThreadId, wait_seconds: 90 });
        openModal("");
        showToast(t("compactedOk"));
        await selectThread(state.selectedThreadId);
      } catch (err) {
        showToast(err.message);
        btn.disabled = false;
        btn.textContent = t("compactBtn");
      }
    });
  } else if (kind === "goal") {
    const cur = state.threadDetail?.goal?.objective || "";
    host.innerHTML = `
      <div class="modal-backdrop" id="m-bg">
        <div class="modal-card">
          <div class="modal-title">${t("setGoal")}</div>
          <div class="field"><label>${t("goalPrompt")}</label><textarea id="m-goal">${esc(cur)}</textarea></div>
          <div class="modal-foot">
            <button class="btn" id="m-cancel">${t("cancel")}</button>
            <button class="btn clay" id="m-ok">${t("save")}</button>
          </div>
        </div>
      </div>
    `;
    document.getElementById("m-ok").addEventListener("click", async () => {
      const objective = document.getElementById("m-goal").value.trim();
      if (!objective || !state.selectedThreadId) return;
      try {
        await callTool("codex_desktop_set_goal", { thread_id: state.selectedThreadId, action: "set", objective, status: "active" });
        openModal("");
        showToast("Goal saved");
        await selectThread(state.selectedThreadId);
      } catch (err) { showToast(err.message); }
    });
  } else if (kind === "newChat") {
    const mOpts = models.map((m) => `<option value="${esc(m.id)}" ${m.id === defModel ? "selected" : ""}>${esc(m.display_name || m.id)}</option>`).join("");
    const sOpts = [`<option value="">${t("noSkill")}</option>`].concat(skills.map((s) => `<option value="${esc(s.name)}">$${esc(s.name)}</option>`)).join("");
    host.innerHTML = `
      <div class="modal-backdrop" id="m-bg">
        <div class="modal-card">
          <div class="modal-title">${t("modalNewTitle")}</div>
          <div class="field-grid">
            <div class="field"><label>${t("dirLabel")}</label><input id="m-cwd" value="${esc(defCwd)}" /></div>
            <div class="field"><label>${t("chatNameLabel")}</label><input id="m-name" /></div>
            <div class="field"><label>${t("modelLabel")}</label><select id="m-model">${mOpts}</select></div>
            <div class="field"><label>${t("effortLabel")}</label><select id="m-effort"><option>low</option><option selected>medium</option><option>high</option><option>xhigh</option><option>max</option><option>ultra</option><option>persistent</option></select></div>
            <div class="field"><label>${t("modeLabel")}</label><select id="m-mode"><option value="default">Default</option><option value="plan">Plan</option></select></div>
            <div class="field"><label>${t("skillLabel")}</label><select id="m-skill">${sOpts}</select></div>
          </div>
          <div class="field"><label>${t("goalLabel")}</label><input id="m-goal" /></div>
          <div class="field"><label>${t("promptLabel")}</label><textarea id="m-prompt"></textarea></div>
          <div class="modal-foot">
            <button class="btn" id="m-cancel">${t("cancel")}</button>
            <button class="btn clay" id="m-ok">${t("confirmCreate")}</button>
          </div>
        </div>
      </div>
    `;
    document.getElementById("m-ok").addEventListener("click", async () => {
      const cwd = document.getElementById("m-cwd").value.trim();
      const prompt = document.getElementById("m-prompt").value.trim();
      if (!cwd || !prompt) return;
      const okBtn = document.getElementById("m-ok");
      okBtn.disabled = true;
      okBtn.textContent = t("creating");
      try {
        const args = {
          cwd,
          prompt,
          model: document.getElementById("m-model").value,
          effort: document.getElementById("m-effort").value,
          mode: document.getElementById("m-mode").value,
        };
        const name = document.getElementById("m-name").value.trim();
        const skill = document.getElementById("m-skill").value;
        const goal = document.getElementById("m-goal").value.trim();
        if (name) args.name = name;
        if (skill) args.skills = [skill];
        if (goal) args.goal_objective = goal;
        const res = await callTool("codex_desktop_create_thread", args);
        openModal("");
        if (res?.thread_id) state.selectedThreadId = res.thread_id;
        showToast("Desktop chat created");
        await refreshSnapshot(true);
      } catch (err) {
        okBtn.disabled = false;
        okBtn.textContent = t("confirmCreate");
        showToast(err.message);
      }
    });
  }

  document.getElementById("m-cancel")?.addEventListener("click", () => openModal(""));
  document.getElementById("m-bg")?.addEventListener("click", (e) => {
    if (e.target.id === "m-bg") openModal("");
  });
}

async function selectThread(tid) {
  state.selectedThreadId = tid;
  state.lastStreamSig = "";
  renderTree();
  renderChromeText();
  if (isDemo) {
    const found = DEMO_SNAPSHOT.threads.find((x) => x.thread_id === tid);
    state.threadDetail = { ...DEMO_DETAIL, thread_id: tid, title: found?.title || DEMO_DETAIL.title, model: found?.model || DEMO_DETAIL.model, cwd: found?.cwd || DEMO_DETAIL.cwd };
    renderControls();
    renderHeaderAndGoal();
    renderStream();
    return;
  }
  try {
    state.threadDetail = await callTool("codex_desktop_read_thread", { thread_id: tid, last_turns: 8 });
    renderControls();
    renderHeaderAndGoal();
    renderStream();
  } catch (err) {
    showToast(err.message);
  }
}

async function applyThreadConfig() {
  if (!state.selectedThreadId || isDemo) return;
  try {
    await callTool("codex_desktop_configure_thread", {
      thread_id: state.selectedThreadId,
      model: document.getElementById("sel-model").value,
      effort: document.getElementById("sel-effort").value,
      mode: state.mode,
      service_tier: state.fast ? "fast" : "default",
    });
    showToast("Settings updated");
    await selectThread(state.selectedThreadId);
  } catch (err) {
    showToast(err.message);
  }
}

async function handleSend() {
  const inp = document.getElementById("composer-input");
  const message = inp.value.trim();
  if (!message || !state.selectedThreadId || state.busy) return;
  state.busy = true;
  renderChromeText();
  try {
    const skill = document.getElementById("sel-skill").value;
    const delivery = document.getElementById("sel-delivery").value;
    const args = { thread_id: state.selectedThreadId, message, delivery, wait_seconds: 0 };
    if (skill) args.skills = [skill];
    await callTool("codex_desktop_send_message", args);
    inp.value = "";
    showToast(delivery === "queue" ? "Queued to Codex Desktop" : "Sent via app-server");
    await refreshSnapshot(false);
  } catch (err) {
    showToast(err.message);
  } finally {
    state.busy = false;
    renderChromeText();
  }
}

async function refreshSnapshot(forceQuota = false) {
  if (state.polling || isDemo) return;
  state.polling = true;
  try {
    const data = await callTool("codex_desktop_app_snapshot", { force_quota: forceQuota, limit: 50 });
    if (data) {
      state.snapshot = data;
      if (!state.selectedThreadId && data.threads?.length) {
        state.selectedThreadId = data.threads[0].thread_id;
      }
      if (state.selectedThreadId) {
        state.threadDetail = await callTool("codex_desktop_read_thread", {
          thread_id: state.selectedThreadId,
          last_turns: 8,
        });
      }
      renderAll();
    }
  } catch (err) {
    showToast(err.message);
  } finally {
    state.polling = false;
    if (pollStarted) scheduleNextPoll();
  }
}

function applyHostTheme(ctx) {
  if (!ctx) return;
  if (ctx.theme) {
    state.theme = ctx.theme;
    applyDocumentTheme(ctx.theme);
    document.documentElement.setAttribute("data-theme", ctx.theme);
  }
  if (ctx.styles?.variables) {
    applyHostStyleVariables(ctx.styles.variables);
  }
  renderChromeText();
}

app.ontoolinput = () => {};
app.ontoolresult = (result) => {
  const data = parseResult(result);
  if (data && (data.health || data.threads)) {
    state.snapshot = data;
    if (!state.selectedThreadId && data.threads?.length) {
      state.selectedThreadId = data.threads[0].thread_id;
      selectThread(state.selectedThreadId);
    }
    renderAll();
  }
};
app.onhostcontextchanged = (ctx) => applyHostTheme(ctx);

const POLL_ACTIVE_MS = 2500;
const POLL_IDLE_MS = 10000;
let pollTimer = null;
let pollStarted = false;

function isPanelActive() {
  const st = state.threadDetail?.status;
  if (st === "running" || st === "queued") return true;
  return Boolean((state.snapshot?.threads || []).some((th) => (th.queued_count || 0) > 0));
}

function scheduleNextPoll() {
  if (pollTimer) clearTimeout(pollTimer);
  const delay = isPanelActive() ? POLL_ACTIVE_MS : POLL_IDLE_MS;
  pollTimer = setTimeout(async () => {
    try {
      if (!document.hidden && !state.busy && !state.modal) {
        await refreshSnapshot(false);
      }
    } finally {
      scheduleNextPoll();
    }
  }, delay);
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden && pollStarted && !isDemo && !state.busy && !state.modal) {
    refreshSnapshot(false);
  }
});

async function boot() {
  document.documentElement.setAttribute("data-theme", state.theme);
  buildSkeleton();
  renderAll();
  if (isDemo) return;
  try {
    await app.connect();
    applyHostTheme(app.getHostContext());
    if (!state.snapshot) await refreshSnapshot(false);
    checkForUpdates(false);
    pollStarted = true;
    scheduleNextPoll();
  } catch (err) {
    showToast(err.message || String(err));
  }
}

boot();
