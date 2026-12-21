#!/usr/bin/env python3
"""modal_720p24_runner.py — Multi-GPU Parallel Modal 720p @ 24fps Final MP4 Renderer.

Renders QA-approved Season-2 episodes (720x1280 @ 24fps, 14 spp OPTIX + OIDN,
burned subtitles.ass + 320k AAC master_audio.wav) across parallel Modal L4 GPUs
(`1 GPU = 1 episode`, zero duplicate OPTIX compile tax, `scaledown_window=15`).

Usage:
  modal run scripts/modal_720p24_runner.py --slugs "how-pistol-works,how-landmine-explodes"
  modal run scripts/modal_720p24_runner.py --slugs "..." --samples 14 --release season2-v2-720p24
"""
from __future__ import annotations

import glob
import io
import os
import subprocess
import tarfile
import time
from pathlib import Path

import modal

APP_NAME = "studio-s2-720p24-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
LOCAL_REPO = Path(__file__).resolve().parents[1]

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Identical layer stack to modal_qa_runner.py -> 100% instant Modal image cache hit!
render_image = (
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

EP_NUM: dict[str, str] = {
    "how-pistol-works": "S2-01",
    "how-bullet-works": "S2-02",
    "how-machine-gun-works": "S2-03",
    "how-rpg-destroys-tank": "S2-04",
    "how-tank-fires-shell": "S2-05",
    "how-heat-seeking-missile-works": "S2-06",
    "how-landmine-explodes": "S2-07",
    "how-torpedo-sinks-ship": "S2-08",
    "how-flamethrower-works": "S2-09",
    "how-taser-freezes-body": "S2-10",
    "how-bulletproof-glass-works": "S2-11",
    "how-flashbang-works": "S2-12",
    "how-claymore-mine-works": "S2-13",
    "how-old-war-cannon-works": "S2-14",
    "how-submarine-dives-surfaces": "S2-15",
    "how-fighter-jet-launches-ship": "S2-16",
    "how-fighter-jet-lands-ship": "S2-17",
    "how-bomb-disposal-suit-works": "S2-18",
    "how-grenade-launcher-works": "S2-19",
    "how-crossbow-launches-bolt": "S2-20",
    "how-molotov-cocktail-explodes": "S2-21",
    "how-c4-explosive-works": "S2-22",
    "how-bunker-buster-bomb-works": "S2-23",
    "how-tank-explosive-armor-works": "S2-24",
    "how-navy-railgun-works": "S2-25",
    "how-parachute-opens-works": "S2-26",
    "how-car-airbag-works": "S2-27",
    "how-rocket-engine-works-space": "S2-28",
    "how-smoke-grenade-works": "S2-29",
    "what-happens-plug-gun-barrel-mud": "S2-30",
    "how-many-dollar-bills-stop-bullet": "S3-01",
    "can-knights-armor-stop-bullet": "S3-02",
    "can-katana-cut-bullet-in-half": "S3-03",
    "two-bullets-collide-mid-air": "S3-04",
    "how-many-water-jugs-stop-bullet": "S3-05",
    "can-car-door-stop-bullet": "S3-06",
    "can-frying-pan-stop-bullet": "S3-07",
    "can-chainmail-stop-bullet": "S3-08",
    "how-many-iphones-stop-bullet": "S3-09",
    "shoot-car-gas-tank-explode": "S3-10",
}

BLENDER_SEQ_PY = r'''import importlib, sys, time
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod = Path(args[0]), args[1], args[2]
total_src, total_out, seq_dir = int(args[3]), int(args[4]), Path(args[5])
samples, scale = int(args[6]), int(args[7])

sys.path.insert(0, str(repo / "src"))
sys.path.insert(0, str(repo / "episodes" / slug / "src"))
t0 = time.time()
mod = importlib.import_module(bmod)
built = mod.build_scene(samples=samples, scale_pct=scale, use_8bit=True)
scene = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(scene.cycles, "denoising_use_gpu"):
    scene.cycles.denoising_use_gpu = True
scene.cycles.adaptive_threshold = 0.03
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
            print(f"[GPU {slug}] {bt}: {[d.name for d in devs]} | built in {time.time()-t0:.1f}s", flush=True)
            break
    except Exception:
        pass

seq_dir.mkdir(parents=True, exist_ok=True)
src_frames = [
    min(total_src, max(1, int(round(1 + i * ((total_src - 1.0) / max(1, total_out - 1))))))
    for i in range(total_out)
]
tr = time.time()
for idx, f in enumerate(src_frames, 1):
    scene.frame_set(f)
    scene.render.filepath = str(seq_dir / f"f_{idx:04d}.png")
    bpy.ops.render.render(write_still=True)
    if idx == 1 or idx % 60 == 0 or idx == total_out:
        el = time.time() - tr
        eta = (el / idx) * (total_out - idx)
        print(f"[720p24 {slug}] {idx}/{total_out} ({100*idx/total_out:.0f}%) el={el:.0f}s eta={eta:.0f}s", flush=True)
'''


def _pack_episode_full(slug: str) -> bytes:
    """Pack local `src/*.py` + episode `src/`, `subtitles/`, `assets/`, `master_audio.wav`."""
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
        aud = ep_dir / "audio" / "output" / "master_audio.wav"
        if aud.is_file():
            tf.add(aud, arcname=str(aud.relative_to(LOCAL_REPO)))
    return buf.getvalue()


def _resolve_episode(slug: str, fps_out: int = 24) -> dict:
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    cfile = [c for c in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in c][0]
    bfile = sorted(glob.glob(str(src_dir / "build_*_scene.py")))[0]
    ns: dict = {}
    exec(Path(cfile).read_text(encoding="utf-8"), ns)
    total_src = int(ns.get("TOTAL_FRAMES", 1440))
    fps_src = int(ns.get("FPS", 60))
    total_out = int(round(total_src * fps_out / fps_src))
    ep_code = EP_NUM.get(slug, "S3-XX")
    return {
        "slug": slug,
        "ep_code": ep_code,
        "builder": Path(bfile).stem,
        "total_src": total_src,
        "total_out": total_out,
        "fps_out": fps_out,
        "patch": _pack_episode_full(slug),
    }


@app.function(
    image=render_image,
    gpu="L4",
    cpu=4.0,
    memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    scaledown_window=15,
    timeout=5400,
    max_containers=10,
)
def render_episode_720p24(spec: dict, samples: int = 14, scale: int = 67) -> dict:
    return _run_720p24(spec, samples=samples, scale=scale)


@app.function(
    image=render_image,
    gpu="L40S",
    cpu=4.0,
    memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    scaledown_window=15,
    timeout=5400,
    max_containers=6,
)
def render_episode_720p24_fast(spec: dict, samples: int = 14, scale: int = 67) -> dict:
    return _run_720p24(spec, samples=samples, scale=scale)


def _run_720p24(spec: dict, samples: int = 14, scale: int = 67) -> dict:
    t0 = time.time()
    slug, ep_code = spec["slug"], spec["ep_code"]
    fps_out = int(spec.get("fps_out", 24))
    repo = Path("/opt/newton_repo")
    try:
        studio_volume.reload()
    except Exception:
        pass
    vol_dir = Path(STUDIO_MOUNT_PATH) / "renders_720p24"
    mp4_name = f"{ep_code}_{slug}_720p{fps_out}.mp4"
    existing = vol_dir / mp4_name
    if existing.is_file() and existing.stat().st_size > 500_000:
        print(f"[SKIP DONE] {mp4_name} already on volume ({existing.stat().st_size/1e6:.2f} MB)", flush=True)
        return {"slug": slug, "ep_code": ep_code, "mp4_name": mp4_name, "elapsed": 0.1, "mp4": b"", "error": ""}

    with tarfile.open(fileobj=io.BytesIO(spec["patch"]), mode="r:gz") as tf:
        tf.extractall(path=repo)

    cc0_cache = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_cache.mkdir(parents=True, exist_ok=True)
    seq_dir = Path("/tmp/seq_720p") / slug
    seq_dir.mkdir(parents=True, exist_ok=True)
    wrapper = Path("/tmp/seq_worker.py")
    wrapper.write_text(BLENDER_SEQ_PY, encoding="utf-8")

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = str(cc0_cache)
    cmd = [
        "/opt/blender/blender", "--background", "--factory-startup",
        "--python-exit-code", "1", "--python", str(wrapper), "--",
        str(repo), slug, spec["builder"], str(spec["total_src"]), str(spec["total_out"]),
        str(seq_dir), str(samples), str(scale),
    ]
    print(f"[START 720p{fps_out}] {ep_code} {slug} | {spec['total_out']}f @ {samples}spp", flush=True)
    proc = subprocess.run(cmd, env=env, text=True)
    if proc.returncode != 0:
        return {"slug": slug, "ep_code": ep_code, "elapsed": time.time() - t0, "mp4": b"", "error": f"blender rc={proc.returncode}"}

    ep_dir = repo / "episodes" / slug
    ass_path = ep_dir / "subtitles" / "subtitles.ass"
    fonts_dir = ep_dir / "subtitles" / "fonts"
    wav_path = ep_dir / "audio" / "output" / "master_audio.wav"
    out_mp4 = Path("/tmp") / mp4_name
    vf = f"scale=720:1280:flags=lanczos,unsharp=5:5:0.35:5:5:0.0,ass={ass_path}:fontsdir={fonts_dir}"
    ff_cmd = [
        "ffmpeg", "-y", "-v", "error", "-framerate", str(fps_out), "-i", str(seq_dir / "f_%04d.png"),
        "-i", str(wav_path), "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    ff = subprocess.run(ff_cmd, text=True)
    if ff.returncode != 0 or not out_mp4.is_file():
        return {"slug": slug, "ep_code": ep_code, "elapsed": time.time() - t0, "mp4": b"", "error": f"ffmpeg rc={ff.returncode}"}

    vol_dir.mkdir(parents=True, exist_ok=True)
    mp4_bytes = out_mp4.read_bytes()
    (vol_dir / mp4_name).write_bytes(mp4_bytes)
    try:
        studio_volume.commit()
    except Exception:
        pass

    elapsed = time.time() - t0
    print(f"[DONE 720p{fps_out}] {mp4_name}: {len(mp4_bytes)/1e6:.2f} MB in {elapsed/60:.1f}m", flush=True)
    return {"slug": slug, "ep_code": ep_code, "mp4_name": mp4_name, "elapsed": elapsed, "mp4": b"", "error": ""}


@app.local_entrypoint()
def main(
    slugs: str = "",
    samples: int = 16,
    scale: int = 67,
    fps_out: int = 24,
    detached: bool = True,
    fast: bool = False,
) -> None:
    slug_list = [s.strip() for s in slugs.split(",") if s.strip()]
    if not slug_list:
        raise SystemExit("Pass --slugs 'slug1,slug2,...'")
    resolved = [_resolve_episode(s, fps_out=fps_out) for s in slug_list]
    fn = render_episode_720p24_fast if fast else render_episode_720p24
    gpu_lbl = "L40S" if fast else "L4"
    print(f"=== Modal 720p{fps_out} Render ({len(resolved)} eps @ {samples}spp, {gpu_lbl}, detached={detached}) ===", flush=True)
    for r in resolved:
        print(f"  - {r['ep_code']} {r['slug']:36s} {r['total_out']}f ({r['total_src']}@60)", flush=True)

    calls = [fn.spawn(r, samples=samples, scale=scale) for r in resolved]
    for r, c in zip(resolved, calls):
        print(f"[SPAWNED] {r['ep_code']} {r['slug']} -> {c.object_id}", flush=True)
    if not detached:
        for c in calls:
            res = c.get()
            print(f"[RESULT] {res['ep_code']} {res['slug']}: {res.get('mp4_name','')} err={res['error']}", flush=True)
    else:
        print("=== ALL SPAWNED IN DETACHED CLOUD MODE (outputs -> studio-cc0-volume/renders_720p24/) ===", flush=True)
