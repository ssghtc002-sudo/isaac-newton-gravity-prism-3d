"""
colab_encode_publish.py — Zero-`bpy` encode, verify & publish helpers for `colab_render_runner.py` (`<= 350` lines).

  - `png_ok()`            : resume-safe PNG integrity gate (size + `IEND` trailer, so half-written frames never count).
  - `encode_chunk_cmd()`  : near-lossless intermediate chunk MP4 (`libx264 -crf 10`) so finished frames can be
                            checkpointed to Google Drive and deleted locally (4K PNGs are ~25 MB each!).
  - `final_mux_cmd()`     : byte-for-byte studio finish from `render_on_modal.py` (lanczos + unsharp + `.ass` subs,
                            `High@L5.2 CRF 15 yuv420p`, `AAC 320k @ 48 kHz`, `+faststart`).
  - `ffprobe_report()`    : `2160x3840 / 60/1 / 1800 frames / 30.0 s` delivery gate.
  - `publish_github_release()`: optional upload of the final MP4 to a GitHub Release via REST (`GITHUB_TOKEN`).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request

# mode -> (scale %, output "W:H", unsharp, crf, extra level args, file tag)
MODES: dict[str, tuple[int, str, str, str, list[str], str]] = {
    "4k": (200, "2160:3840", "5:5:0.45:5:5:0.0", "15", ["-level:v", "5.2"], "4k"),
    "1080p": (100, "1080:1920", "3:3:0.35:3:3:0.0", "15", [], "1080p"),
    "720p": (67, "720:1280", "3:3:0.35:3:3:0.0", "16", [], "720p"),
    "4k_up": (100, "2160:3840", "5:5:0.45:5:5:0.0", "15", ["-level:v", "5.2"], "4k_up"),  # 1080p Cycles -> Lanczos 4K
    "draft": (67, "724:1286", "3:3:0.30:3:3:0.0", "18", [], "draft_720p"),
}
MIN_PNG_BYTES = 10_000


def png_ok(path: Path) -> bool:
    """True only for complete PNGs (> 10 KB and ending with the `IEND` chunk)."""
    try:
        size = path.stat().st_size
        if size < MIN_PNG_BYTES:
            return False
        with open(path, "rb") as fh:
            fh.seek(-12, os.SEEK_END)
            return b"IEND" in fh.read(12)
    except OSError:
        return False


def chunk_ranges(total_frames: int, chunk_size: int) -> list[tuple[int, int]]:
    """Contiguous 1-based inclusive frame ranges `[(1, 150), (151, 300), ...]`."""
    cs = max(1, int(chunk_size))
    return [(a, min(a + cs - 1, total_frames)) for a in range(1, total_frames + 1, cs)]


def encode_chunk_cmd(frames_dir: Path, f0: int, f1: int, fps: int, out_path: Path) -> list[str]:
    """Near-lossless native-resolution intermediate (re-encoded once more by the final studio mux)."""
    return [
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", str(f0),
        "-i", str(frames_dir / "frame_%04d.png"), "-frames:v", str(f1 - f0 + 1),
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p",
        "-f", "mp4", str(out_path),
    ]


def final_mux_cmd(
    concat_list: Path, ep_dir: Path, mode: str, fps: int, out_path: Path, nvenc: bool = False,
) -> list[str]:
    """Studio finish identical to `episodes/*/render_on_modal.py` (run with `cwd=ep_dir`)."""
    _, wh, sharp, crf, lvl, _ = MODES[mode]
    vf = (
        f"[0:v]scale={wh}:flags=lanczos,unsharp={sharp},format=yuv420p,"
        "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
    )
    if nvenc:
        vcodec = ["-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "17", "-b:v", "0",
                  "-profile:v", "high", *lvl, "-pix_fmt", "yuv420p"]
    else:
        vcodec = ["-c:v", "libx264", "-preset", "fast", "-profile:v", "high", *lvl, "-crf", crf, "-pix_fmt", "yuv420p"]
    return [
        "ffmpeg", "-y", "-loglevel", "warning", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", "audio/output/master_audio.wav", "-filter_complex", vf, "-map", "[vout]", "-map", "1:a",
        *vcodec, "-r", str(fps), "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest",
        "-movflags", "+faststart", str(out_path),
    ]


def write_concat_list(chunk_files: list[Path], list_path: Path) -> Path:
    list_path.write_text("".join(f"file '{p.resolve()}'\n" for p in chunk_files), encoding="utf-8")
    return list_path


def ffprobe_report(mp4: Path) -> dict[str, str]:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration", "-of", "json", str(mp4),
    ]).decode()
    st = (json.loads(out).get("streams") or [{}])[0]
    return {k: str(st.get(k, "")) for k in ("width", "height", "r_frame_rate", "nb_frames", "duration")}


def verify_delivery(rep: dict[str, str], mode: str, fps: int, total_frames: int) -> list[str]:
    """Return a list of problems (empty == PASSED)."""
    w, h = MODES[mode][1].split(":")
    probs = []
    if (rep.get("width"), rep.get("height")) != (w, h):
        probs.append(f"resolution {rep.get('width')}x{rep.get('height')} != {w}x{h}")
    if rep.get("r_frame_rate") != f"{fps}/1":
        probs.append(f"fps {rep.get('r_frame_rate')} != {fps}/1")
    try:
        if abs(int(rep.get("nb_frames") or 0) - total_frames) > 1:
            probs.append(f"frames {rep.get('nb_frames')} != {total_frames}")
    except ValueError:
        probs.append(f"unreadable frame count {rep.get('nb_frames')}")
    return probs


def check_or_rebuild_audio(ep_dir: Path) -> None:
    """Pre-built audio is committed for every shipped episode; rebuild only when missing."""
    wav, ass = ep_dir / "audio/output/master_audio.wav", ep_dir / "subtitles/subtitles.ass"
    if wav.is_file() and wav.stat().st_size > 100_000 and ass.is_file():
        return
    print("[Audio] master_audio.wav / subtitles.ass missing -> rebuilding (edge-tts)...", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "scipy", "edge-tts"], check=True)
    subprocess.run([sys.executable, "audio/generate_audio.py", "--rebuild-all"], cwd=str(ep_dir), check=True)


def _gh(method: str, url: str, token: str, data: bytes | None = None, ctype: str = "application/json") -> dict:
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "Content-Type": ctype,
    })
    with urllib.request.urlopen(req, timeout=900) as resp:
        body = resp.read()
    return json.loads(body) if body else {}


def publish_github_release(mp4: Path, repo: str, tag: str, token: str, title: str = "", body: str = "") -> str:
    """Create (or reuse) Release `tag` on `repo` and upload/replace the MP4 asset. Returns the download URL."""
    api = f"https://api.github.com/repos/{repo}"
    try:
        rel = _gh("GET", f"{api}/releases/tags/{tag}", token)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        payload = {"tag_name": tag, "name": title or tag, "body": body, "target_commitish": "main"}
        rel = _gh("POST", f"{api}/releases", token, json.dumps(payload).encode())
    for asset in rel.get("assets", []):
        if asset.get("name") == mp4.name:
            _gh("DELETE", f"{api}/releases/assets/{asset['id']}", token)
    up = f"https://uploads.github.com/repos/{repo}/releases/{rel['id']}/assets?name={mp4.name}"
    asset = _gh("POST", up, token, mp4.read_bytes(), ctype="video/mp4")
    return str(asset.get("browser_download_url", rel.get("html_url", "")))
