#!/usr/bin/env python3
"""Build a verified GitHub Release ZIP and bridge-update.json metadata for codex-desktop-bridge."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

REPO_ROOT = Path(__file__).resolve().parent.parent
NAME = "codex-desktop-bridge"
REPO = f"Passtar44/{NAME}"


def build_release(out_dir: Path, notes_file: Path | None = None) -> dict:
    manifest = json.loads((REPO_ROOT / "plugin" / "plugin.json").read_text(encoding="utf-8"))
    version = str(manifest["version"])
    tag = f"v{version}"
    prefix = f"{NAME}-{tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{NAME}-{tag}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(REPO_ROOT / "install.py", f"{prefix}/install.py")
        plugin_dir = REPO_ROOT / "plugin"
        for p in sorted(plugin_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            rel = p.relative_to(REPO_ROOT).as_posix()
            zf.write(p, f"{prefix}/{rel}")

    data = zip_path.read_bytes()
    sha256 = hashlib.sha256(data).hexdigest()
    body = notes_file.read_text(encoding="utf-8") if (notes_file and notes_file.is_file()) else ""
    url = f"https://github.com/{REPO}/releases/download/{tag}/{zip_path.name}"
    metadata = {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "html_url": f"https://github.com/{REPO}/releases/tag/{tag}",
        "body": body,
        "assets": [
            {
                "name": zip_path.name,
                "state": "uploaded",
                "size": len(data),
                "digest": f"sha256:{sha256}",
                "browser_download_url": url,
            }
        ],
    }
    meta_path = out_dir / "bridge-update.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "version": version,
        "tag": tag,
        "zip_path": str(zip_path),
        "meta_path": str(meta_path),
        "size": len(data),
        "sha256": sha256,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Package a verified GitHub Release ZIP + bridge-update.json.")
    ap.add_argument("--out-dir", default=str(REPO_ROOT / "dist"))
    ap.add_argument("--notes", default="")
    args = ap.parse_args()
    info = build_release(Path(args.out_dir), Path(args.notes) if args.notes else None)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
