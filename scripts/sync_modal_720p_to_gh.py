#!/usr/bin/env python3
"""sync_modal_720p_to_gh.py — Sync finished Modal 720p24 MP4s to GitHub Release."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VOLUME = "studio-cc0-volume"
VOL_DIR = "renders_720p24"
RELEASE = "season2-v2-720p24"
LOCAL_OUT = Path("/tmp/renders_720p24")


def main() -> None:
    LOCAL_OUT.mkdir(parents=True, exist_ok=True)
    ls = subprocess.run(
        ["modal", "volume", "ls", VOLUME, VOL_DIR, "--json"],
        capture_output=True, text=True,
    )
    if ls.returncode != 0:
        print("No renders_720p24 directory on volume yet.")
        return
    entries = json.loads(ls.stdout)
    mp4s = sorted(
        Path(e.get("filename", e.get("Path", ""))).name
        for e in entries
        if e.get("filename", e.get("Path", "")).endswith(".mp4")
    )
    rel = subprocess.run(
        ["gh", "release", "view", RELEASE, "--json", "assets"],
        cwd=str(REPO), capture_output=True, text=True, check=True,
    )
    uploaded = {a["name"] for a in json.loads(rel.stdout).get("assets", [])}

    for name in mp4s:
        if name not in uploaded:
            dst = LOCAL_OUT / name
            if not dst.is_file():
                subprocess.run(
                    ["modal", "volume", "get", VOLUME, f"{VOL_DIR}/{name}", str(dst), "--force"],
                    check=True,
                )
            subprocess.run(
                ["gh", "release", "upload", RELEASE, str(dst), "--clobber"],
                cwd=str(REPO), check=True,
            )
            uploaded.add(name)
            print(f"[UPLOADED] {name}", flush=True)

    print(f"\n=== PUBLISHED LINKS ({len(uploaded)} MP4s) ===")
    for name in sorted(uploaded):
        url = f"https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d/releases/download/{RELEASE}/{name}"
        print(f"- {name}: {url}")


if __name__ == "__main__":
    main()
