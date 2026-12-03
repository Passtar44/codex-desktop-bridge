import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

const I18N = {
  zh: {
    title: "Codex Desktop",
    running: "桌面端运行中",
    stopped: "桌面端未运行",
    refresh: "刷新",
    fiveHour: "5 小时额度",
    weekly: "7 天周额度",
    remaining: "剩余",
    used: "已用",
    resetIn: "重置",
    projects: "桌面端项目",
    allProjects: "全部项目",
    openProject: "+ 打开项目",
    newChat: "+ 新建对话",
    searchPlaceholder: "搜索桌面端对话标题 / 路径...",
    noThreads: "当前筛选下暂无 Codex 桌面端对话",
    queued: "排队中",
    active: "运行中",
    idle: "空闲",
    back: "收起详情",
    model: "模型",
    effort: "思考强度",
    mode: "模式",
    tier: "速度",
    applyConfig: "应用设置",
    goal: "Goal",
    noGoal: "未设置 Goal",
    setGoal: "设置 Goal",
    clearGoal: "清除",
    skillOpt: "附带 Skill（可选）",
    noSkill: "不使用 Skill",
    sendPlaceholder: "直接发消息到这条 Codex 桌面端对话（将唤醒桌面端执行，支持 Browser Use / Computer Use）...",
    sendBtn: "发送到 Codex 桌面端",
    creating: "创建中...",
    sending: "发送中...",
    dirLabel: "项目目录绝对路径",
    projNameLabel: "项目显示名（可选）",
    chatNameLabel: "对话名称（可选）",
    promptLabel: "首条指令",
    goalLabel: "Goal 目标（可选）",
    createBtn: "创建桌面端对话",
    cancel: "取消",
    openBtn: "打开/登记项目",
    loading: "正在连接 Codex Desktop Bridge...",
  },
  en: {
    title: "Codex Desktop",
    running: "Desktop Running",
    stopped: "Desktop Stopped",
    refresh: "Refresh",
    fiveHour: "5-Hour Window",
    weekly: "7-Day Weekly",
    remaining: "left",
    used: "used",
    resetIn: "resets",
    projects: "Desktop Projects",
    allProjects: "All Projects",
    openProject: "+ Open Project",
    newChat: "+ New Chat",
    searchPlaceholder: "Search desktop threads by title / path...",
    noThreads: "No Codex Desktop threads match this filter",
    queued: "Queued",
    active: "Running",
    idle: "Idle",
    back: "Close",
    model: "Model",
    effort: "Effort",
    mode: "Mode",
    tier: "Speed",
    applyConfig: "Apply",
    goal: "Goal",
    noGoal: "No Goal set",
    setGoal: "Set Goal",
    clearGoal: "Clear",
    skillOpt: "Attach Skill (optional)",
    noSkill: "No skill",
    sendPlaceholder: "Send message directly to this Codex Desktop thread (runs visibly with Browser Use & Computer Use)...",
    sendBtn: "Send to Codex Desktop",
    creating: "Creating...",
    sending: "Sending...",
    dirLabel: "Absolute project directory path",
    projNameLabel: "Project name (optional)",
    chatNameLabel: "Chat title (optional)",
    promptLabel: "Initial prompt",
    goalLabel: "Goal objective (optional)",
    createBtn: "Create Desktop Chat",
    cancel: "Cancel",
    openBtn: "Open Project",
    loading: "Connecting to Codex Desktop Bridge...",
  },
};

const state = {
  lang: (navigator.language || "").toLowerCase().startsWith("zh") ? "zh" : "en",
  snapshot: null,
  selectedProjectId: "",
  search: "",
  selectedThreadId: "",
  threadDetail: null,
  showOpenProject: false,
  showNewChat: false,
  showGoalEditor: false,
  busy: false,
  polling: false,
  toast: "",
  toastTimer: null,
};

const app = new App({ name: "Codex Desktop Bridge", version: "2.1.0" }, {});

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
}

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg) {
  state.toast = msg;
  renderToast();
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => {
    state.toast = "";
    renderToast();
  }, 3200);
}

function parseToolResult(res) {
  if (!res) return null;
  if (res.structuredContent && typeof res.structuredContent === "object") {
    return res.structuredContent;
  }
  const txt = (res.content || []).find((c) => c.type === "text")?.text;
  if (!txt) return null;
  try {
    return JSON.parse(txt);
  } catch {
    return { raw: txt };
  }
}

async function callTool(name, args = {}) {
  const res = await app.callServerTool({ name, arguments: args });
  const data = parseToolResult(res);
  if (res?.isError) {
    throw new Error((data && (data.raw || data.error)) || `Tool ${name} failed`);
  }
  return data;
}

async function refreshSnapshot(forceQuota = false) {
  if (state.polling) return;
  state.polling = true;
  try {
    const data = await callTool("codex_desktop_app_snapshot", {
      force_quota: forceQuota,
      limit: 40,
    });
    if (data) {
      state.snapshot = data;
      if (state.selectedThreadId) {
        const detail = await callTool("codex_desktop_read_thread", {
          thread_id: state.selectedThreadId,
          last_turns: 6,
        });
        state.threadDetail = detail;
      }
      render();
    }
  } catch (err) {
    showToast(err.message || String(err));
  } finally {
    state.polling = false;
  }
}

async function openThread(threadId) {
  state.selectedThreadId = threadId;
  state.showGoalEditor = false;
  render();
  try {
    state.threadDetail = await callTool("codex_desktop_read_thread", {
      thread_id: threadId,
      last_turns: 6,
    });
    render();
  } catch (err) {
    showToast(err.message || String(err));
  }
}

function barColorClass(used) {
  if (typeof used !== "number") return "";
  if (used >= 90) return "red";
  if (used >= 70) return "amber";
  return "";
}

function renderQuotaCard(label, win, extraBadge = "") {
  if (!win) {
    return `<div class="card"><div class="quota-head"><span class="quota-label">${esc(label)}</span></div><div class="quota-sub">--</div></div>`;
  }
  const rem = typeof win.remaining_percent === "number" ? win.remaining_percent : "--";
  const used = typeof win.used_percent === "number" ? win.used_percent : 0;
  return `
    <div class="card">
      <div class="quota-head">
        <span class="quota-label">${esc(label)} ${extraBadge ? `<span class="badge">${esc(extraBadge)}</span>` : ""}</span>
        <span class="quota-pct">${rem}% <span style="font-size:11px;font-weight:500;color:var(--fg2)">${t("remaining")}</span></span>
      </div>
      <div class="bar-track"><div class="bar-fill ${barColorClass(used)}" style="width:${Math.min(100, Math.max(0, used))}%"></div></div>
      <div class="quota-sub">
        <span>${t("used")} ${used}%</span>
        <span>${win.resets_in ? `${t("resetIn")} ${esc(win.resets_in)}` : esc(win.resets_at || "")}</span>
      </div>
    </div>
  `;
}

function renderToast() {
  const el = document.getElementById("toast-host");
  if (!el) return;
  el.innerHTML = state.toast ? `<div class="toast">${esc(state.toast)}</div>` : "";
}

function getFilteredThreads() {
  const all = state.snapshot?.threads || [];
  const q = state.search.trim().toLowerCase();
  const selProj = (state.snapshot?.projects || []).find((p) => p.project_id === state.selectedProjectId);
  const roots = (selProj?.roots || []).map((r) => r.toLowerCase());
  return all.filter((th) => {
    if (state.selectedProjectId) {
      const matchId = th.project_id === state.selectedProjectId;
      const matchRoot = th.cwd && roots.some((r) => th.cwd.toLowerCase() === r);
      if (!matchId && !matchRoot) return false;
    }
    if (q) {
      const hay = `${th.title || ""} ${th.name || ""} ${th.cwd || ""} ${th.thread_id || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderDetail() {
  const d = state.threadDetail;
  if (!state.selectedThreadId) return "";
  if (!d) return `<div class="detail-card"><div class="empty">${t("loading")}</div></div>`;
  const models = state.snapshot?.models || [];
  const skills = state.snapshot?.skills || [];
  const statusLabel = d.status === "running" ? t("active") : d.status === "queued" ? t("queued") : t("idle");
  const goalText = d.goal?.objective || "";

  const modelOpts = models
    .map((m) => `<option value="${esc(m.id)}" ${m.id === d.model ? "selected" : ""}>${esc(m.display_name || m.id)}</option>`)
    .join("");
  const effortOpts = ["low", "medium", "high", "xhigh", "max", "ultra"]
    .map((e) => `<option value="${e}" ${e === d.reasoning_effort ? "selected" : ""}>${e}</option>`)
    .join("");
  const skillOpts = [`<option value="">${t("noSkill")}</option>`]
    .concat(skills.map((s) => `<option value="${esc(s.name)}">$${esc(s.name)}</option>`))
    .join("");

  const msgsHtml = (d.recent_messages || []).length
    ? d.recent_messages
        .map(
          (m) => `
        <div class="msg ${m.role === "user" ? "user" : "assistant"}">
          <div class="msg-role">${m.role === "user" ? "User" : "Codex"}</div>
          <div>${esc(m.text)}</div>
        </div>`
        )
        .join("")
    : `<div class="empty">--</div>`;

  return `
    <div class="detail-card">
      <div class="thread-row1">
        <div class="thread-title">${esc(d.title)}</div>
        <div style="display:flex;gap:6px;align-items:center">
          <span class="badge ${d.status === "running" ? "running" : d.status === "queued" ? "queued" : ""}">${statusLabel}</span>
          <button class="btn" id="btn-close-detail">${t("back")}</button>
        </div>
      </div>
      <div class="cwd-text">${esc(d.cwd || "")} · ${esc(d.thread_id)}</div>

      <div class="goal-bar">
        <div style="min-width:0;overflow:hidden;text-overflow:ellipsis">
          <strong>${t("goal")}:</strong> ${goalText ? esc(goalText) : `<span style="color:var(--fg3)">${t("noGoal")}</span>`}
        </div>
        <div style="display:flex;gap:5px;flex-shrink:0">
          <button class="btn" id="btn-toggle-goal">${t("setGoal")}</button>
          ${goalText ? `<button class="btn danger" id="btn-clear-goal">${t("clearGoal")}</button>` : ""}
        </div>
      </div>

      ${
        state.showGoalEditor
          ? `<div style="display:flex;gap:6px">
               <input class="input" id="goal-input" placeholder="${t("goalLabel")}" value="${esc(goalText)}" />
               <button class="btn primary" id="btn-save-goal">${t("applyConfig")}</button>
             </div>`
          : ""
      }

      <div class="form-grid">
        <div>
          <label class="field-label">${t("model")}</label>
          <select class="select" id="cfg-model">${modelOpts}</select>
        </div>
        <div>
          <label class="field-label">${t("effort")}</label>
          <select class="select" id="cfg-effort">${effortOpts}</select>
        </div>
        <div>
          <label class="field-label">${t("mode")}</label>
          <select class="select" id="cfg-mode">
            <option value="default">Default</option>
            <option value="plan">Plan</option>
          </select>
        </div>
        <div>
          <label class="field-label">${t("tier")}</label>
          <select class="select" id="cfg-tier">
            <option value="default">Default</option>
            <option value="fast">Fast</option>
          </select>
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end">
        <button class="btn" id="btn-apply-cfg" ${state.busy ? "disabled" : ""}>${t("applyConfig")}</button>
      </div>

      <div class="msg-list">${msgsHtml}</div>

      <div>
        <label class="field-label">${t("skillOpt")}</label>
        <select class="select" id="send-skill">${skillOpts}</select>
      </div>
      <textarea class="textarea" id="send-msg" placeholder="${t("sendPlaceholder")}"></textarea>
      <div style="display:flex;justify-content:flex-end;gap:6px">
        <button class="btn primary" id="btn-send-msg" ${state.busy ? "disabled" : ""}>${state.busy ? t("sending") : t("sendBtn")}</button>
      </div>
    </div>
  `;
}

function renderForms() {
  let html = "";
  if (state.showOpenProject) {
    html += `
      <div class="form-box">
        <div class="section-title">${t("openProject")}</div>
        <div>
          <label class="field-label">${t("dirLabel")}</label>
          <input class="input" id="op-path" placeholder="/path/to/project" />
        </div>
        <div>
          <label class="field-label">${t("projNameLabel")}</label>
          <input class="input" id="op-name" placeholder="My Project" />
        </div>
        <div style="display:flex;justify-content:flex-end;gap:6px">
          <button class="btn" id="btn-op-cancel">${t("cancel")}</button>
          <button class="btn primary" id="btn-op-submit" ${state.busy ? "disabled" : ""}>${t("openBtn")}</button>
        </div>
      </div>
    `;
  }
  if (state.showNewChat) {
    const models = state.snapshot?.models || [];
    const skills = state.snapshot?.skills || [];
    const selProj = (state.snapshot?.projects || []).find((p) => p.project_id === state.selectedProjectId);
    const defaultCwd = selProj?.roots?.[0] || state.snapshot?.projects?.[0]?.roots?.[0] || "";
    const defModel = state.snapshot?.health?.defaults?.model || models[0]?.id || "";
    const modelOpts = models
      .map((m) => `<option value="${esc(m.id)}" ${m.id === defModel ? "selected" : ""}>${esc(m.display_name || m.id)}</option>`)
      .join("");
    const skillOpts = [`<option value="">${t("noSkill")}</option>`]
      .concat(skills.map((s) => `<option value="${esc(s.name)}">$${esc(s.name)}</option>`))
      .join("");

    html += `
      <div class="form-box">
        <div class="section-title">${t("newChat")}</div>
        <div class="form-grid">
          <div>
            <label class="field-label">${t("dirLabel")}</label>
            <input class="input" id="nc-cwd" value="${esc(defaultCwd)}" />
          </div>
          <div>
            <label class="field-label">${t("chatNameLabel")}</label>
            <input class="input" id="nc-name" placeholder="New Codex Chat" />
          </div>
          <div>
            <label class="field-label">${t("model")}</label>
            <select class="select" id="nc-model">${modelOpts}</select>
          </div>
          <div>
            <label class="field-label">${t("effort")}</label>
            <select class="select" id="nc-effort">
              <option value="low">low</option>
              <option value="medium" selected>medium</option>
              <option value="high">high</option>
              <option value="xhigh">xhigh</option>
              <option value="max">max</option>
              <option value="ultra">ultra</option>
            </select>
          </div>
          <div>
            <label class="field-label">${t("mode")}</label>
            <select class="select" id="nc-mode">
              <option value="default">Default</option>
              <option value="plan">Plan</option>
            </select>
          </div>
          <div>
            <label class="field-label">${t("skillOpt")}</label>
            <select class="select" id="nc-skill">${skillOpts}</select>
          </div>
        </div>
        <div>
          <label class="field-label">${t("goalLabel")}</label>
          <input class="input" id="nc-goal" />
        </div>
        <div>
          <label class="field-label">${t("promptLabel")}</label>
          <textarea class="textarea" id="nc-prompt"></textarea>
        </div>
        <div style="display:flex;justify-content:flex-end;gap:6px">
          <button class="btn" id="btn-nc-cancel">${t("cancel")}</button>
          <button class="btn primary" id="btn-nc-submit" ${state.busy ? "disabled" : ""}>${state.busy ? t("creating") : t("createBtn")}</button>
        </div>
      </div>
    `;
  }
  return html;
}

function render() {
  const root = document.getElementById("root");
  if (!root) return;
  const snap = state.snapshot;
  if (!snap) {
    root.innerHTML = `<div class="app"><div class="empty">${t("loading")}</div></div><div id="toast-host"></div>`;
    return;
  }

  const health = snap.health || {};
  const quota = snap.quota || {};
  const projects = snap.projects || [];
  const threads = getFilteredThreads();

  const pillsHtml = [
    `<button class="pill ${!state.selectedProjectId ? "active" : ""}" data-proj="">${t("allProjects")} <span class="pill-count">${(snap.threads || []).length}</span></button>`,
    ...projects.map(
      (p) =>
        `<button class="pill ${state.selectedProjectId === p.project_id ? "active" : ""}" data-proj="${esc(p.project_id)}" title="${esc((p.roots || []).join(", "))}">${esc(p.name)} <span class="pill-count">${p.thread_count ?? 0}</span></button>`
    ),
  ].join("");

  const threadsHtml = threads.length
    ? threads
        .map((th) => {
          const isQueued = (th.queued_count || 0) > 0;
          const badge = isQueued ? `<span class="badge queued">${t("queued")} ${th.queued_count}</span>` : "";
          return `
            <div class="thread-item ${state.selectedThreadId === th.thread_id ? "selected" : ""}" data-tid="${esc(th.thread_id)}">
              <div class="thread-row1">
                <div class="thread-title">${esc(th.title)}</div>
                <div style="display:flex;gap:4px;align-items:center">
                  ${badge}
                  ${th.model ? `<span class="badge">${esc(th.model)}</span>` : ""}
                </div>
              </div>
              <div class="thread-row2">
                <span>${esc(th.updated_at || "")}</span>
                ${th.reasoning_effort ? `<span>· ${esc(th.reasoning_effort)}</span>` : ""}
              </div>
              <div class="cwd-text">${esc(th.cwd || "")}</div>
            </div>
          `;
        })
        .join("")
    : `<div class="empty">${t("noThreads")}</div>`;

  root.innerHTML = `
    <div class="app">
      <div class="topbar">
        <div class="brand">
          <span class="dot ${health.desktop_running ? "ok" : "warn"}"></span>
          <div>
            <div class="brand-title">${t("title")}</div>
            <div class="brand-meta">${health.desktop_running ? t("running") : t("stopped")} · ${esc(health.codex_version || "")}</div>
          </div>
        </div>
        <div class="top-actions">
          <button class="btn" id="btn-lang">${state.lang === "zh" ? "EN" : "中文"}</button>
          <button class="btn" id="btn-refresh">${t("refresh")}</button>
        </div>
      </div>

      <div class="body-scroll">
        <div class="quota-grid">
          ${renderQuotaCard(t("fiveHour"), quota.five_hour_window, quota.plan_type ? String(quota.plan_type).toUpperCase() : "")}
          ${renderQuotaCard(t("weekly"), quota.weekly_window)}
        </div>

        <div class="section-bar">
          <span class="section-title">${t("projects")}</span>
          <div style="display:flex;gap:6px">
            <button class="btn" id="btn-open-proj">${t("openProject")}</button>
            <button class="btn primary" id="btn-new-chat">${t("newChat")}</button>
          </div>
        </div>

        <div class="pills">${pillsHtml}</div>

        ${renderForms()}

        ${renderDetail()}

        <div class="search-row">
          <input class="input" id="search-input" value="${esc(state.search)}" placeholder="${t("searchPlaceholder")}" />
        </div>

        <div class="thread-list">${threadsHtml}</div>
      </div>
    </div>
    <div id="toast-host"></div>
  `;
  bindEvents();
  renderToast();
}

function bindEvents() {
  document.getElementById("btn-lang")?.addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    render();
  });
  document.getElementById("btn-refresh")?.addEventListener("click", () => refreshSnapshot(true));
  document.getElementById("btn-open-proj")?.addEventListener("click", () => {
    state.showOpenProject = !state.showOpenProject;
    state.showNewChat = false;
    render();
  });
  document.getElementById("btn-new-chat")?.addEventListener("click", () => {
    state.showNewChat = !state.showNewChat;
    state.showOpenProject = false;
    render();
  });
  document.getElementById("btn-op-cancel")?.addEventListener("click", () => {
    state.showOpenProject = false;
    render();
  });
  document.getElementById("btn-nc-cancel")?.addEventListener("click", () => {
    state.showNewChat = false;
    render();
  });

  document.getElementById("btn-op-submit")?.addEventListener("click", async () => {
    const path = document.getElementById("op-path")?.value?.trim();
    const name = document.getElementById("op-name")?.value?.trim();
    if (!path) return;
    state.busy = true;
    render();
    try {
      const res = await callTool("codex_desktop_open_project", { path, ...(name ? { name } : {}) });
      state.showOpenProject = false;
      if (res?.project_id) state.selectedProjectId = res.project_id;
      showToast(res?.created ? `Opened: ${res.name}` : `Selected existing: ${res?.name || path}`);
      await refreshSnapshot(false);
    } catch (err) {
      showToast(err.message || String(err));
    } finally {
      state.busy = false;
      render();
    }
  });

  document.getElementById("btn-nc-submit")?.addEventListener("click", async () => {
    const cwd = document.getElementById("nc-cwd")?.value?.trim();
    const prompt = document.getElementById("nc-prompt")?.value?.trim();
    const name = document.getElementById("nc-name")?.value?.trim();
    const model = document.getElementById("nc-model")?.value;
    const effort = document.getElementById("nc-effort")?.value;
    const mode = document.getElementById("nc-mode")?.value;
    const skill = document.getElementById("nc-skill")?.value;
    const goal = document.getElementById("nc-goal")?.value?.trim();
    if (!cwd || !prompt) return;
    state.busy = true;
    render();
    try {
      const args = { cwd, prompt, model, effort, mode };
      if (name) args.name = name;
      if (skill) args.skills = [skill];
      if (goal) args.goal_objective = goal;
      const res = await callTool("codex_desktop_create_thread", args);
      state.showNewChat = false;
      if (res?.thread_id) {
        state.selectedThreadId = res.thread_id;
      }
      showToast(`Created thread ${res?.thread_id || ""}`);
      await refreshSnapshot(false);
    } catch (err) {
      showToast(err.message || String(err));
    } finally {
      state.busy = false;
      render();
    }
  });

  document.querySelectorAll(".pill").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedProjectId = el.getAttribute("data-proj") || "";
      render();
    });
  });

  document.getElementById("search-input")?.addEventListener("input", (e) => {
    state.search = e.target.value;
    render();
    const inp = document.getElementById("search-input");
    if (inp) {
      inp.focus();
      inp.setSelectionRange(inp.value.length, inp.value.length);
    }
  });

  document.querySelectorAll(".thread-item").forEach((el) => {
    el.addEventListener("click", () => openThread(el.getAttribute("data-tid")));
  });

  document.getElementById("btn-close-detail")?.addEventListener("click", () => {
    state.selectedThreadId = "";
    state.threadDetail = null;
    render();
  });

  document.getElementById("btn-toggle-goal")?.addEventListener("click", () => {
    state.showGoalEditor = !state.showGoalEditor;
    render();
  });

  document.getElementById("btn-save-goal")?.addEventListener("click", async () => {
    const obj = document.getElementById("goal-input")?.value?.trim();
    if (!obj || !state.selectedThreadId) return;
    try {
      await callTool("codex_desktop_set_goal", {
        thread_id: state.selectedThreadId,
        action: "set",
        objective: obj,
        status: "active",
      });
      state.showGoalEditor = false;
      showToast("Goal updated");
      await openThread(state.selectedThreadId);
    } catch (err) {
      showToast(err.message || String(err));
    }
  });

  document.getElementById("btn-clear-goal")?.addEventListener("click", async () => {
    if (!state.selectedThreadId) return;
    try {
      await callTool("codex_desktop_set_goal", {
        thread_id: state.selectedThreadId,
        action: "clear",
      });
      showToast("Goal cleared");
      await openThread(state.selectedThreadId);
    } catch (err) {
      showToast(err.message || String(err));
    }
  });

  document.getElementById("btn-apply-cfg")?.addEventListener("click", async () => {
    if (!state.selectedThreadId) return;
    state.busy = true;
    render();
    try {
      await callTool("codex_desktop_configure_thread", {
        thread_id: state.selectedThreadId,
        model: document.getElementById("cfg-model")?.value,
        effort: document.getElementById("cfg-effort")?.value,
        mode: document.getElementById("cfg-mode")?.value,
        service_tier: document.getElementById("cfg-tier")?.value,
      });
      showToast("Settings applied");
      await openThread(state.selectedThreadId);
    } catch (err) {
      showToast(err.message || String(err));
    } finally {
      state.busy = false;
      render();
    }
  });

  document.getElementById("btn-send-msg")?.addEventListener("click", async () => {
    const message = document.getElementById("send-msg")?.value?.trim();
    const skill = document.getElementById("send-skill")?.value;
    if (!message || !state.selectedThreadId) return;
    state.busy = true;
    render();
    try {
      const args = {
        thread_id: state.selectedThreadId,
        message,
        delivery: "queue",
        wait_seconds: 0,
      };
      if (skill) args.skills = [skill];
      await callTool("codex_desktop_send_message", args);
      showToast("Queued to Codex Desktop");
      await refreshSnapshot(false);
    } catch (err) {
      showToast(err.message || String(err));
    } finally {
      state.busy = false;
      render();
    }
  });
}

function applyTheme(ctx) {
  if (!ctx) return;
  if (ctx.theme) {
    applyDocumentTheme(ctx.theme);
    document.documentElement.setAttribute("data-theme", ctx.theme);
  }
  if (ctx.styles?.variables) {
    applyHostStyleVariables(ctx.styles.variables);
  }
}

app.ontoolinput = () => {
  if (!state.snapshot) render();
};

app.ontoolresult = (result) => {
  const data = parseToolResult(result);
  if (data && (data.health || data.threads)) {
    state.snapshot = data;
    render();
  }
};

app.onhostcontextchanged = (ctx) => applyTheme(ctx);

async function boot() {
  render();
  try {
    await app.connect();
    applyTheme(app.getHostContext());
    if (!state.snapshot) {
      await refreshSnapshot(false);
    }
    setInterval(() => {
      if (!document.hidden && !state.busy && !state.showNewChat && !state.showOpenProject) {
        refreshSnapshot(false);
      }
    }, 4000);
  } catch (err) {
    showToast(err.message || String(err));
  }
}

boot();
