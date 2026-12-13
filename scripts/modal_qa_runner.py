#!/usr/bin/env python3
"""modal_qa_runner.py — Multi-GPU Parallel Modal FHD QA Runner (<= 250 lines).

Runs 100% Full-HD (1080x1920, 20 spp) Cycles OPTIX + OIDN GPU QA frames across
up to 10 concurrent Modal L4/L40S GPUs (`scaledown_window=15`, zero idle cost).

Usage:
  modal run scripts/modal_qa_runner.py --wave w1
  modal run scripts/modal_qa_runner.py --wave w2
  modal run scripts/modal_qa_runner.py --wave w3
  modal run scripts/modal_qa_runner.py --specs "how-pistol-works:1545;how-navy-railgun-works"
"""
from __future__ import annotations

import glob
import io
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

import modal

APP_NAME = "studio-s2-multi-gpu-qa"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
LOCAL_REPO = Path(__file__).resolve().parents[1]

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

qa_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ca-certificates", "curl", "ffmpeg", "fontconfig", "git", "libass9",
        "libegl1", "libgl1", "libgomp1", "libsm6", "libxfixes3", "libxi6",
        "libxkbcommon0", "libxrender1", "libxxf86vm1", "unzip", "xz-utils", "zip",
    )
    .pip_install("pillow", "numpy")
    .env({"HOME": "/root", "CYCLES_BACKEND": "OPTIX", "OIDN_GPU": "1", "BLENDER_THREADS": "4", "OMP_NUM_THREADS": "4"})
    .run_commands(
        "curl -fSL --retry 3 https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz -o /tmp/blender.tar.xz "
        "&& mkdir -p /opt/blender && tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 && rm -f /tmp/blender.tar.xz",
        f"git clone --depth 1 {REPO_URL} /opt/newton_repo",
    )
)

# Exact Season-2 remaining 25-episode waves from PROGRESS_AND_HANDOFF.md
WAVES: dict[str, list[str]] = {
    "fast4": [
        "how-pistol-works:1545",
        "how-landmine-explodes:651,1215,1465",
        "how-old-war-cannon-works:1028,1054,1236",
        "how-c4-explosive-works:300,1398,1548",
    ],
    "w1": [
        "how-pistol-works:1545",
        "how-landmine-explodes:651,1215,1465",
        "how-old-war-cannon-works:1028,1054,1236",
        "how-c4-explosive-works:300,1398,1548",
        "how-navy-railgun-works",
        "how-fighter-jet-lands-ship",
        "how-torpedo-sinks-ship",
        "how-flamethrower-works",
        "how-grenade-launcher-works",
        "how-molotov-cocktail-explodes",
    ],
    "w2": [
        "how-bulletproof-glass-works",
        "how-claymore-mine-works",
        "how-submarine-dives-surfaces",
        "how-bunker-buster-bomb-works",
        "how-fighter-jet-launches-ship",
        "how-rocket-engine-works-space",
        "how-taser-freezes-body",
        "how-tank-explosive-armor-works",
    ],
    "w3": [
        "how-flashbang-works",
        "how-bomb-disposal-suit-works",
        "how-crossbow-launches-bolt",
        "how-parachute-opens-works",
        "how-car-airbag-works",
        "how-smoke-grenade-works",
        "what-happens-plug-gun-barrel-mud",
    ],
}
WAVES["all25"] = WAVES["w1"] + WAVES["w2"] + WAVES["w3"]

BLENDER_WORKER_PY = r'''import importlib, sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, frames_csv, out_dir = Path(args[0]), args[1], args[2], args[3], Path(args[4])
samples, scale = int(args[5]), int(args[6])
sys.path.insert(0, str(repo / "src"))
sys.path.insert(0, str(repo / "episodes" / slug / "src"))
mod = importlib.import_module(bmod)
built = mod.build_scene(samples=samples, scale_pct=scale, use_8bit=True)
scene = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(scene.cycles, "denoising_use_gpu"):
    scene.cycles.denoising_use_gpu = True
scene.cycles.adaptive_threshold = 0.025
scene.render.image_settings.compression = 1
prefs = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = bt
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == bt]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == bt)
            print(f"[GPU] Using {bt}: {[d.name for d in devs]}", flush=True)
            break
    except Exception:
        pass
out_dir.mkdir(parents=True, exist_ok=True)
for f in [int(x) for x in frames_csv.split(",") if x]:
    scene.frame_set(f)
    scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
'''


def _pack_episode_patch(slug: str) -> bytes:
    """Pack local `src/*.py` + episode `src/`, `subtitles/`, and `assets/` overlay."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for p in sorted((LOCAL_REPO / "src").glob("*.py")):
            tf.add(p, arcname=f"src/{p.name}")
        ep_dir = LOCAL_REPO / "episodes" / slug
        for sub in ("src", "subtitles", "assets"):
            d = ep_dir / sub
            if d.is_dir():
                for p in sorted(d.rglob("*")):
                    if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".blend1"):
                        tf.add(p, arcname=str(p.relative_to(LOCAL_REPO)))
    return buf.getvalue()


def _resolve_spec(entry: str) -> dict:
    parts = entry.strip().split(":", 1)
    slug = parts[0].strip()
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    cfile = [c for c in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in c][0]
    bfile = sorted(glob.glob(str(src_dir / "build_*_scene.py")))[0]
    ns: dict = {}
    exec(Path(cfile).read_text(encoding="utf-8"), ns)
    fps = int(ns.get("FPS", 60))
    if len(parts) == 2 and parts[1].strip():
        frames = [int(x) for x in parts[1].split(",") if x.strip()]
        sub_frames: list[int] = []
    else:
        frames = [int(x) for x in ns["QA_HERO_FRAMES"]]
        sub_frames = [frames[2], frames[-3]] if len(frames) >= 4 else frames[:2]
    return {
        "slug": slug,
        "builder": Path(bfile).stem,
        "frames": frames,
        "sub_frames": sub_frames,
        "fps": fps,
        "patch": _pack_episode_patch(slug),
    }


@app.function(
    image=qa_image,
    gpu=["L4", "L40S"],
    cpu=4.0,
    memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    scaledown_window=15,
    timeout=900,
    max_containers=10,
)
def render_episode_qa(spec: dict, samples: int = 20, scale: int = 100) -> dict:
    t0 = time.time()
    slug = spec["slug"]
    repo = Path("/opt/newton_repo")
    try:
        studio_volume.reload()
    except Exception:
        pass

    # Overlay local src/ & episode files onto baked repo
    with tarfile.open(fileobj=io.BytesIO(spec["patch"]), mode="r:gz") as tf:
        tf.extractall(path=repo)

    cc0_cache = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_cache.mkdir(parents=True, exist_ok=True)
    out_dir = Path("/tmp/qa_out") / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    wrapper = Path("/tmp/qa_worker.py")
    wrapper.write_text(BLENDER_WORKER_PY, encoding="utf-8")

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = str(cc0_cache)
    frames_csv = ",".join(str(f) for f in spec["frames"])
    cmd = [
        "/opt/blender/blender", "--background", "--factory-startup",
        "--python-exit-code", "1", "--python", str(wrapper), "--",
        str(repo), slug, spec["builder"], frames_csv, str(out_dir), str(samples), str(scale),
    ]
    print(f"[START] {slug} | frames={spec['frames']} | {samples}spp", flush=True)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stdout + "\n" + proc.stderr)[-2000:]
        print(f"[FAIL] {slug} rc={proc.returncode}\n{tail}", flush=True)
        return {"slug": slug, "elapsed": time.time() - t0, "files": {}, "error": tail}

    ep_dir = repo / "episodes" / slug
    ass_path = ep_dir / "subtitles" / "subtitles.ass"
    fonts_dir = ep_dir / "subtitles" / "fonts"
    fps = float(spec.get("fps", 60))
    if ass_path.is_file():
        for f in spec.get("sub_frames", []):
            src_png = out_dir / f"frame_{f:04d}.png"
            dst_png = out_dir / f"sub_frame_{f:04d}.png"
            if src_png.is_file():
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(src_png),
                        "-t", "20.0", "-vf", f"ass={ass_path}:fontsdir={fonts_dir}",
                        "-ss", f"{f / fps:.3f}", "-frames:v", "1", str(dst_png),
                    ],
                    check=False,
                )

    try:
        studio_volume.commit()
    except Exception:
        pass

    files = {p.name: p.read_bytes() for p in sorted(out_dir.glob("*.png"))}
    elapsed = time.time() - t0
    print(f"[DONE] {slug}: {len(files)} PNGs in {elapsed:.1f}s", flush=True)
    return {"slug": slug, "elapsed": elapsed, "files": files, "error": ""}


@app.local_entrypoint()
def main(
    wave: str = "w1",
    specs: str = "",
    samples: int = 20,
    scale: int = 100,
    out_dir: str = "/tmp/qa_modal",
) -> None:
    entries = [x.strip() for x in specs.split(";") if x.strip()] if specs else WAVES.get(wave, [])
    if not entries:
        print(f"Unknown wave '{wave}'. Valid: {list(WAVES.keys())}")
        raise SystemExit(1)

    resolved = [_resolve_spec(e) for e in entries]
    total_f = sum(len(s["frames"]) for s in resolved)
    print(f"=== Modal Multi-GPU QA ({len(resolved)} episodes, {total_f} frames @ {samples} spp, up to 10x L4/L40S) ===")
    for s in resolved:
        print(f"  - {s['slug']:35s} frames={s['frames']} sub={s['sub_frames']}")

    t0 = time.time()
    out_root = Path(out_dir)
    ok, fail = 0, 0
    for res in render_episode_qa.starmap([(s, samples, scale) for s in resolved]):
        slug = res["slug"]
        if res["error"]:
            fail += 1
            print(f"[ERR] {slug} ({res['elapsed']:.1f}s): {res['error'][-300:]}")
            continue
        ep_out = out_root / slug
        ep_out.mkdir(parents=True, exist_ok=True)
        for fn, data in res["files"].items():
            (ep_out / fn).write_bytes(data)
        ok += 1
        print(f"[SAVED] {slug}: {len(res['files'])} PNGs -> {ep_out} ({res['elapsed']:.1f}s)")

    print(f"=== COMPLETE: {ok}/{len(resolved)} OK, {fail} FAIL in {time.time() - t0:.1f}s ===")
    if fail:
        raise SystemExit(1)
