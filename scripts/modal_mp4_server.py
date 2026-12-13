#!/usr/bin/env python3
"""modal_mp4_server.py — Zero-idle direct HTTPS MP4 server for studio-cc0-volume/renders_720p24/."""
from __future__ import annotations

from pathlib import Path
import modal

app = modal.App("studio-s2-videos")
vol = modal.Volume.from_name("studio-cc0-volume", create_if_missing=True)
img = modal.Image.debian_slim(python_version="3.11").pip_install("fastapi[standard]")
MOUNT = "/mnt/studio_cache"


@app.function(
    image=img,
    cpu=0.5,
    memory=512,
    volumes={MOUNT: vol},
    scaledown_window=15,
)
@modal.asgi_app()
def web():
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse, HTMLResponse

    api = FastAPI(title="Goyal S Mo — Season 2 720p24 Masters")
    root = Path(MOUNT) / "renders_720p24"

    @api.get("/", response_class=HTMLResponse)
    def index():
        vol.reload()
        files = sorted(p.name for p in root.glob("*.mp4")) if root.is_dir() else []
        items = "".join(
            f'<li style="margin:8px 0"><a href="/v/{f}">{f}</a> '
            f'({(root/f).stat().st_size/1e6:.1f} MB)</li>'
            for f in files
        )
        return f"<html><body style='font-family:sans-serif;padding:24px'><h2>Goyal S Mo — Season 2 720p24 ({len(files)} Videos)</h2><ol>{items}</ol></body></html>"

    @api.get("/v/{filename}")
    def download(filename: str):
        vol.reload()
        safe = Path(filename).name
        path = root / safe
        if not path.is_file() or not safe.endswith(".mp4"):
            raise HTTPException(status_code=404, detail="Video not found")
        return FileResponse(
            path,
            media_type="video/mp4",
            filename=safe,
            headers={"Content-Disposition": f'inline; filename="{safe}"'},
        )

    return api
