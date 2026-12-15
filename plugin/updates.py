"""Zero-dependency GitHub Release update checker, verified self-updater, and Codex CLI version monitor."""

from __future__ import annotations

import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any
from urllib import request
from urllib.error import HTTPError
from urllib.parse import urlsplit
import zipfile

NAME = "codex-desktop-bridge"
REPO = "Passtar44/" + NAME
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
LATEST_METADATA = f"https://github.com/{REPO}/releases/latest/download/bridge-update.json"
NPM_CODEX_LATEST = "https://registry.npmjs.org/@openai/codex/latest"
ALLOWED_GITHUB_HOSTS = frozenset({
    "api.github.com",
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
})
MAX_ZIP_BYTES = 16 * 1024 * 1024
MAX_UNPACKED_BYTES = 64 * 1024 * 1024
SEMVER_RE = re.compile(r"^(?:0|[1-9]\d{0,7})(?:\.(?:0|[1-9]\d{0,7})){2}$", re.ASCII)
CLI_VERSION_RE = re.compile(r"(\d+\.\d+\.\d+)")


def version_tuple(value: Any) -> tuple[int, ...]:
    if isinstance(value, str) and SEMVER_RE.fullmatch(value.strip()):
        return tuple(int(p) for p in value.strip().split("."))
    return ()


def installed_version(root: Path) -> str:
    try:
        manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    if isinstance(manifest, dict) and manifest.get("name") == NAME:
        return str(manifest.get("version") or "")
    return ""


class _SafeGitHubRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != "https" or dest.netloc not in ALLOWED_GITHUB_HOSTS:
            raise ValueError(f"Blocked unexpected redirect host: {dest.netloc}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_github(url: str, accept: str, timeout: float = 10.0):
    req = request.Request(url, headers={"Accept": accept, "User-Agent": NAME})
    opener = request.build_opener(_SafeGitHubRedirect())
    return opener.open(req, timeout=timeout)


def _extract_highlights(body: str) -> list[str]:
    if not isinstance(body, str) or not body.strip():
        return []
    text = re.sub(r"<details\b[^>]*>.*?(?:</details>|$)|```.*?(?:```|$)", "", body, flags=re.I | re.S)
    items: list[str] = []
    for raw in text.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or line.startswith((">", "<", "!", "---")):
            continue
        m_head = re.match(r"^#{1,6}\s+(.+)", line)
        m_bul = re.match(r"^(?:[-*+]\s+|\d+[.)、]\s*)(.+)", line)
        if m_head:
            h = m_head.group(1).strip()
            if re.match(r"如何(?:升级|安装)|安装|upgrade|install|full changelog", h, re.I):
                break
            continue
        if not m_bul:
            continue
        clean = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m_bul.group(1))
        clean = re.sub(r"<[^>]+>|\*\*|__|`", "", clean).strip()
        if len(clean) > 84:
            clean = clean[:83].rstrip() + "…"
        if clean and clean not in items:
            items.append(clean)
            if len(items) >= 4:
                break
    return items


def localized_highlights(body: Any) -> dict[str, list[str]]:
    text = body if isinstance(body, str) else ""
    headings = list(re.finditer(r"(?im)^##[ \t]+(English|简体中文|中文)[ \t]*\r?$", text))
    if not headings:
        legacy = _extract_highlights(text)
        has_zh = any(re.search(r"[\u3400-\u9fff]", s) for s in legacy)
        return {"zh": legacy if has_zh else [], "en": [] if has_zh else legacy}
    by_lang: dict[str, list[str]] = {"zh": [], "en": []}
    for i, h in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        key = "en" if h.group(1).lower() == "english" else "zh"
        by_lang[key] = _extract_highlights(text[h.end():end])
    return by_lang


def fetch_latest_release() -> dict[str, Any]:
    try:
        resp = _open_github(LATEST_API, "application/vnd.github+json")
    except HTTPError as exc:
        if exc.code not in (403, 429):
            raise
        exc.close()
        resp = _open_github(LATEST_METADATA, "application/json")
    with resp:
        raw = resp.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError("GitHub release metadata too large")
    release = json.loads(raw.decode("utf-8", errors="replace"))
    if not isinstance(release, dict) or release.get("draft") is True or release.get("prerelease") is True:
        raise ValueError("No stable GitHub release available")
    tag = str(release.get("tag_name") or "")
    if not tag.startswith("v") or not version_tuple(tag[1:]):
        raise ValueError(f"Invalid release tag: {tag!r}")
    version = tag[1:]
    asset_name = f"{NAME}-{tag}.zip"
    expected_url = f"https://github.com/{REPO}/releases/download/{tag}/{asset_name}"
    html_url = str(release.get("html_url") or f"https://github.com/{REPO}/releases/tag/{tag}")
    highlights = localized_highlights(release.get("body"))

    asset_info: dict[str, Any] | None = None
    for asset in release.get("assets") or []:
        if not isinstance(asset, dict) or asset.get("name") != asset_name:
            continue
        if asset.get("state") not in (None, "uploaded"):
            continue
        size = asset.get("size")
        digest = str(asset.get("digest") or "")
        url = str(asset.get("browser_download_url") or "")
        if (
            url == expected_url
            and isinstance(size, int)
            and 0 < size <= MAX_ZIP_BYTES
            and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        ):
            asset_info = {"url": url, "size": size, "digest": digest[7:]}
            break

    return {
        "version": version,
        "tag": tag,
        "html_url": html_url,
        "highlights": highlights,
        "asset": asset_info,
    }


def _download_verified_zip(asset: dict[str, Any], destination: Path) -> None:
    hasher = hashlib.sha256()
    received = 0
    with _open_github(asset["url"], "application/octet-stream", timeout=30.0) as resp, destination.open("xb") as dst:
        while chunk := resp.read(128 * 1024):
            received += len(chunk)
            if received > asset["size"]:
                raise ValueError("Downloaded package exceeded expected size")
            hasher.update(chunk)
            dst.write(chunk)
    if received != asset["size"] or hasher.hexdigest() != asset["digest"]:
        raise ValueError("Package SHA-256 verification failed; update aborted")


def _extract_verified_zip(archive: Path, dest: Path, expected_version: str) -> None:
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > 1024 or sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
            raise ValueError("Release archive exceeded safety limits")
        prefix = f"{NAME}-v{expected_version}/" if f"{NAME}-v{expected_version}/install.py" in zf.namelist() else ""
        seen: set[str] = set()
        for info in infos:
            if info.is_dir() or not info.filename.startswith(prefix):
                continue
            rel = info.filename[len(prefix):]
            if rel != "install.py" and not rel.startswith("plugin/"):
                continue
            parts = rel.split("/")
            if (
                any(not p or p in {".", ".."} or re.search(r'[\\:<>"|?*\x00-\x1f]', p) for p in parts)
                or stat.S_IFMT(info.external_attr >> 16) not in {0, stat.S_IFREG}
                or rel.casefold() in seen
            ):
                raise ValueError(f"Unsafe archive entry: {rel}")
            seen.add(rel.casefold())
            out = dest.joinpath(*parts)
            out.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, out.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    if not (dest / "install.py").is_file() or installed_version(dest / "plugin") != expected_version:
        raise ValueError("Extracted package manifest/version mismatch")


def _subprocess_kwargs() -> dict[str, Any]:
    if sys.platform == "win32":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {}


def _probe_cli_version(binary: str | None) -> str:
    if not binary or not Path(binary).is_file():
        return ""
    cmd = ["cmd", "/c", binary, "--version"] if (sys.platform == "win32" and Path(binary).suffix.lower() in (".cmd", ".bat")) else [binary, "--version"]
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
            **_subprocess_kwargs(),
        )
        m = CLI_VERSION_RE.search(p.stdout or p.stderr or "")
        return m.group(1) if m else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _fetch_npm_codex_latest() -> str:
    req = request.Request(NPM_CODEX_LATEST, headers={"Accept": "application/json", "User-Agent": NAME})
    with request.urlopen(req, timeout=8.0) as resp:
        data = json.loads(resp.read(256 * 1024).decode("utf-8", errors="replace"))
    ver = str(data.get("version") or "").strip()
    return ver if version_tuple(ver) else ""


class BridgeUpdater:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.loaded_version = installed_version(root)
        self._check_lock = threading.Lock()
        self._apply_lock = threading.Lock()
        self._checked_at = float("-inf")
        self._latest: dict[str, Any] | None = None
        self._check_error = ""
        self._cli_checked_at = float("-inf")
        self._cli_latest = ""

    def local_state(self) -> dict[str, Any]:
        installed = installed_version(self.root)
        return {
            "installed_version": installed or self.loaded_version,
            "loaded_version": self.loaded_version,
            "reload_required": bool(installed and self.loaded_version and installed != self.loaded_version),
            "repo_url": f"https://github.com/{REPO}",
        }

    def _cli_status(self, *, manual: bool = False) -> dict[str, Any]:
        if sys.platform == "win32":
            standalone_bin = shutil.which("codex.exe") or shutil.which("codex") or shutil.which("codex.cmd")
            desktop_bin = None
            local = os.environ.get("LOCALAPPDATA", "").strip()
            if local:
                root = Path(local) / "OpenAI" / "Codex" / "bin"
                try:
                    bins = [
                        (f.stat().st_mtime_ns, str(f / "codex.exe"))
                        for f in root.iterdir()
                        if re.fullmatch(r"[0-9a-fA-F]{16}", f.name) and (f / "codex.exe").is_file()
                    ]
                    desktop_bin = sorted(bins, reverse=True)[0][1] if bins else None
                except OSError:
                    desktop_bin = None
            upgrade_cmd = "npm install -g @openai/codex@latest"
        elif sys.platform == "darwin":
            standalone_bin = shutil.which("codex") or (
                str(Path.home() / ".local" / "bin" / "codex")
                if (Path.home() / ".local" / "bin" / "codex").is_file()
                else None
            )
            desktop_bin = next(
                (
                    str(p)
                    for p in (
                        Path.home() / "Applications" / "Codex.app" / "Contents" / "Resources" / "codex",
                        Path("/Applications/Codex.app/Contents/Resources/codex"),
                    )
                    if p.is_file()
                ),
                None,
            )
            upgrade_cmd = "npm install -g @openai/codex@latest"
        else:
            standalone_bin = shutil.which("codex") or (
                str(Path.home() / ".local" / "bin" / "codex")
                if (Path.home() / ".local" / "bin" / "codex").is_file()
                else None
            )
            desktop_bin = "/opt/codex-desktop/resources/codex" if Path("/opt/codex-desktop/resources/codex").is_file() else None
            upgrade_cmd = 'npm install -g --prefix "$HOME/.local" @openai/codex@latest'
        standalone_ver = _probe_cli_version(standalone_bin)
        desktop_ver = _probe_cli_version(desktop_bin)
        now = time.monotonic()
        if manual or (now - self._cli_checked_at >= 600.0):
            try:
                self._cli_latest = _fetch_npm_codex_latest()
            except (OSError, ValueError, http.client.HTTPException):
                pass
            self._cli_checked_at = now
        outdated = bool(
            standalone_ver
            and self._cli_latest
            and version_tuple(self._cli_latest) > version_tuple(standalone_ver)
        )
        return {
            "standalone_version": standalone_ver or None,
            "desktop_version": desktop_ver or None,
            "latest_version": self._cli_latest or None,
            "update_available": outdated,
            "upgrade_command": upgrade_cmd,
        }

    def check(self, *, manual: bool = False) -> dict[str, Any]:
        state = self.local_state()
        with self._check_lock:
            now = time.monotonic()
            if manual or (now - self._checked_at >= 60.0):
                try:
                    self._latest = fetch_latest_release()
                    self._check_error = ""
                except (ValueError, OSError, http.client.HTTPException) as exc:
                    self._check_error = str(exc)
                self._checked_at = now

            if self._check_error and not self._latest:
                state["check_error"] = self._check_error
            elif self._latest:
                latest_ver = self._latest["version"]
                state["latest_version"] = latest_ver
                state["release_url"] = self._latest["html_url"]
                cur = state["installed_version"]
                if version_tuple(cur) and version_tuple(latest_ver) > version_tuple(cur):
                    state["update_available"] = True
                    state["available_version"] = latest_ver
                    state["highlights"] = self._latest["highlights"]
                    state["can_auto_install"] = bool(self._latest.get("asset"))
                else:
                    state["update_available"] = False
            state["cli"] = self._cli_status(manual=manual)
        return state

    def install(self, version: str) -> dict[str, Any]:
        target_ver = str(version or "").strip()
        if not version_tuple(target_ver):
            raise ValueError(f"Invalid target version: {target_ver!r}")
        if not self._apply_lock.acquire(blocking=False):
            raise ValueError("Another update is already in progress")
        try:
            current = installed_version(self.root)
            if not version_tuple(current) or not (self.root / "mcp_config.json").is_file():
                raise ValueError("Self-update is only available from an installed plugin directory")
            if current == target_ver:
                return self.local_state()
            if version_tuple(target_ver) <= version_tuple(current):
                raise ValueError(f"Target version {target_ver} is not newer than installed {current}")

            release = fetch_latest_release()
            if release["version"] != target_ver:
                with self._check_lock:
                    self._latest, self._check_error, self._checked_at = release, "", time.monotonic()
                raise ValueError(f"Latest release changed to v{release['version']}; please check again")
            asset = release.get("asset")
            if not asset:
                raise ValueError("Release ZIP asset with SHA-256 digest is not published for this version")

            with tempfile.TemporaryDirectory(prefix="codex-bridge-update-") as tmp:
                work = Path(tmp)
                archive = work / "release.zip"
                src_dir = work / "source"
                src_dir.mkdir()
                _download_verified_zip(asset, archive)
                _extract_verified_zip(archive, src_dir, target_ver)
                cmd = [
                    sys.executable,
                    "-B",
                    str(src_dir / "install.py"),
                    "install",
                    "--target",
                    str(self.root),
                    "--json",
                ]
                proc = subprocess.run(
                    cmd,
                    cwd=src_dir,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=90,
                    check=False,
                )
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "Installer failed")

            if installed_version(self.root) != target_ver:
                raise RuntimeError("Post-install version verification failed")
            return {**self.local_state(), "updated_to": target_ver}
        finally:
            self._apply_lock.release()


updater = BridgeUpdater(Path(__file__).resolve().parent)
