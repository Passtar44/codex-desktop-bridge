---
name: codex-desktop
description: Control the local Codex Desktop app via official `codex queue` and `codex app-server`: check 5h/weekly quotas, open/list projects, create/list/read desktop threads, switch models/effort/Plan mode, invoke Skills, set Goals, and drive live desktop Browser Use and Computer Use.
---

# Controlling Codex Desktop (`codex-desktop-bridge`)

Use the `codex-desktop-bridge_desktop` MCP server whenever the user wants to:
- Check official **5-hour / 7-day weekly Codex quotas** before planning work (`codex_desktop_get_quota`).
- List or open local folders as **Codex Desktop Projects** (`codex_desktop_list_projects`, `codex_desktop_open_project`).
- Read existing desktop conversations (`codex_desktop_list_threads` + `codex_desktop_read_thread`) and send follow-up instructions (`codex_desktop_send_message`).
- Create a brand-new Codex Desktop thread inside a project (`codex_desktop_create_thread`) with specific `cwd`, `project_id`, `model`, `effort`, `mode` (`plan` or `default`), `skills`, `service_tier` (`fast`/`default`), or `goal_objective`.
- Switch model, effort, Plan/Default mode, Fast tier, or rename an existing desktop thread (`codex_desktop_configure_thread`), or manage its native Goal (`codex_desktop_set_goal`).

## Key Rules & Workflow

1. **Check quota before large tasks:**
   Call `codex_desktop_get_quota` (zero token cost) to inspect `five_hour_window.remaining_percent` and `weekly_window.remaining_percent` plus reset countdowns.
2. **Open or find a project:**
   - Use `codex_desktop_list_projects` to inspect existing desktop sidebar projects.
   - Use `codex_desktop_open_project(path="/abs/path", name="...")` to register a new folder as a Codex Desktop project (idempotent).
3. **Read & continue existing conversations vs create new ones:**
   - Existing chat: call `codex_desktop_list_threads(project_id=...)` -> `codex_desktop_read_thread(thread_id=...)` -> `codex_desktop_send_message(thread_id=..., message=..., delivery="queue")`.
   - Never send messages into an unrelated active project thread without confirmation.
   - New chat inside a project: call `codex_desktop_create_thread(cwd=..., prompt=..., name=..., model=..., effort=..., mode=..., skills=..., goal_objective=...)`. By default `ensure_project=true` binds the thread to the matching project (or opens one).
4. **Live Desktop UI execution (Browser Use / Computer Use):**
   Use `codex_desktop_send_message(..., delivery="queue", wait_seconds=...)`. Set `wait_seconds` to `45`–`90` for short tasks, or `0` for long tasks and follow up later with `codex_desktop_read_thread`.
5. **Keep the side-pane panel opt-in:**
   Every action syncs directly to the user's native Codex Desktop window. Prefer calling headless tools directly (`codex_desktop_get_quota`, `codex_desktop_open_project`, `codex_desktop_create_thread`, `codex_desktop_send_message`, `codex_desktop_read_thread`, etc.) and do **not** proactively call `codex_desktop_open_panel` unless the user explicitly asks to open the side panel.
6. **Scope boundary:**
   Only Codex mode is controllable via official local CLI/app-server protocols; the separate ChatGPT web Chat tab inside the app is not exposed by `codex app-server`.
