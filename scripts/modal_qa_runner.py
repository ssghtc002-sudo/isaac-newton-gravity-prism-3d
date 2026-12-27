#!/usr/bin/env python3
"""modal_qa_runner.py — Multi-GPU Parallel Sharded Modal FHD QA Runner (<= 350 lines).

Runs 100% Full-HD (1080x1920, 20 spp) Cycles OPTIX + OIDN GPU QA frames across
concurrent Modal L4/L40S GPUs (`scaledown_window=15`, zero idle cost), auto-sharding
multi-frame specs round-robin across `--shards N` parallel GPUs.

Usage:
  modal run scripts/modal_qa_runner.py --wave w1
  modal run scripts/modal_qa_runner.py --specs "how-pistol-works:1545;how-navy-railgun-works"
  modal run scripts/modal_qa_runner.py --specs "how-navy-railgun-works" --shards 4
"""
from __future__ import annotations

import glob
import io
import json
import os
import shutil
import subprocess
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

WAVES: dict[str, list[str]] = {
    "fast4": ["how-pistol-works:1545", "how-landmine-explodes:651,1215,1465", "how-old-war-cannon-works:1028,1054,1236", "how-c4-explosive-works:300,1398,1548"],
    "w1": ["how-pistol-works:1545", "how-landmine-explodes:651,1215,1465", "how-old-war-cannon-works:1028,1054,1236", "how-c4-explosive-works:300,1398,1548", "how-navy-railgun-works", "how-fighter-jet-lands-ship", "how-torpedo-sinks-ship", "how-flamethrower-works", "how-grenade-launcher-works", "how-molotov-cocktail-explodes"],
    "w2": ["how-bulletproof-glass-works", "how-claymore-mine-works", "how-submarine-dives-surfaces", "how-bunker-buster-bomb-works", "how-fighter-jet-launches-ship", "how-rocket-engine-works-space", "how-taser-freezes-body", "how-tank-explosive-armor-works"],
    "w3": ["how-flashbang-works", "how-bomb-disposal-suit-works", "how-crossbow-launches-bolt", "how-parachute-opens-works", "how-car-airbag-works", "how-smoke-grenade-works", "what-happens-plug-gun-barrel-mud"],
}
WAVES["all25"] = WAVES["w1"] + WAVES["w2"] + WAVES["w3"]

BLENDER_WORKER_PY = r'''import importlib, sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, frames_csv, out_dir = Path(args[0]), args[1], args[2], args[3], Path(args[4])
samples, scale = int(args[5]), int(args[6])
cache_blend = Path(args[7]) if len(args) > 7 and args[7] else None
use_cache = (len(args) > 8 and args[8] == "1")
save_cache = (args[9] == "1") if len(args) > 9 else bool(cache_blend)
sys.path.insert(0, str(repo / "src"))
sys.path.insert(0, str(repo / "episodes" / slug / "src"))
if use_cache and cache_blend and cache_blend.is_file():
    print(f"[CACHE HIT] Loading {cache_blend}", flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(cache_blend))
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.resolution_percentage = scale
else:
    mod = importlib.import_module(bmod)
    built = mod.build_scene(samples=samples, scale_pct=scale, use_8bit=True)
    scene = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
    if cache_blend and save_cache:
        cache_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(cache_blend), compress=True)
        print(f"[CACHE SAVED] {cache_blend}", flush=True)
scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(scene.cycles, "denoising_input_passes"): scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
if hasattr(scene.cycles, "denoising_prefilter"): scene.cycles.denoising_prefilter = "ACCURATE"
if hasattr(scene.cycles, "denoising_use_gpu"):
    scene.cycles.denoising_use_gpu = True
scene.cycles.adaptive_threshold = min(float(scene.cycles.adaptive_threshold), 0.012 if samples >= 32 else 0.020)
scene.render.image_settings.compression = 1
prefs = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr_type = bt
        prefs.compute_device_type = pr_type
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == pr_type]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == pr_type)
            print(f"[GPU] Using {pr_type}: {[d.name for d in devs]}", flush=True)
            break
    except Exception:
        pass
out_dir.mkdir(parents=True, exist_ok=True)
for f in [int(x) for x in frames_csv.split(",") if x]:
    scene.frame_set(f)
    scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
'''


def _sync_episode_assets(slug: str) -> None:
    """Incrementally sync episode `assets/` + cached HDRIs once to `studio_volume` (0B on unchanged runs)."""
    ep_assets = LOCAL_REPO / "episodes" / slug / "assets"
    stamp_path = Path(f"/tmp/modal_ep_assets_{slug}.json")
    prev = json.loads(stamp_path.read_text(encoding="utf-8")) if stamp_path.is_file() else {}
    has_master = (ep_assets / "goyal_hero_master.blend").is_file()
    wanted: list[tuple[Path, str, list[int]]] = []
    if ep_assets.is_dir():
        for p in sorted(ep_assets.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.name.endswith(".blend1"):
                continue
            if has_master and p.name == "shooter_mpfb.blend":
                continue
            rel = str(p.relative_to(ep_assets)).replace("\\", "/")
            st = p.stat()
            wanted.append((p, f"ep_assets/{slug}/{rel}", [st.st_size, int(st.st_mtime)]))
    local_hdris = Path("/tmp/studio_cc0_cache/hdris")
    if local_hdris.is_dir():
        for p in sorted(local_hdris.glob("*.exr")):
            st = p.stat()
            wanted.append((p, f"cc0/hdris/{p.name}", [st.st_size, int(st.st_mtime)]))
    root_assets = LOCAL_REPO / "assets"
    if root_assets.is_dir():
        for p in sorted(root_assets.glob("*.blend")) + sorted(root_assets.glob("*.json")):
            if p.name != "goyal_hero_master.blend":
                st = p.stat()
                wanted.append((p, f"root_assets/{p.name}", [st.st_size, int(st.st_mtime)]))
    to_upload = [(p, dst, sig) for p, dst, sig in wanted if prev.get(dst) != sig]
    if to_upload:
        tot_mb = sum(sig[0] for _, _, sig in to_upload) / (1024 * 1024)
        print(f"[VOL SYNC] {slug}: uploading {len(to_upload)}/{len(wanted)} changed assets ({tot_mb:.1f} MB)...", flush=True)
        t0 = time.time()
        with studio_volume.batch_upload(force=True) as batch:
            for p, dst, _ in to_upload:
                batch.put_file(str(p), dst)
        for _, dst, sig in to_upload:
            prev[dst] = sig
        stamp_path.write_text(json.dumps(prev), encoding="utf-8")
        print(f"[VOL SYNC] {slug}: synced in {time.time() - t0:.1f}s", flush=True)
    else:
        print(f"[VOL SYNC] {slug}: 0 changed assets (volume cache warm!)", flush=True)


def _pack_episode_patch(slug: str) -> bytes:
    """Pack lightweight local `src/*.py` + episode `src/`, `subtitles/` overlay (~100 KB)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for p in sorted((LOCAL_REPO / "src").glob("*.py")):
            tf.add(p, arcname=f"src/{p.name}")
        ep_dir = LOCAL_REPO / "episodes" / slug
        for sub in ("src", "subtitles"):
            d = ep_dir / sub
            if d.is_dir():
                for p in sorted(d.rglob("*")):
                    if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".blend1"):
                        tf.add(p, arcname=str(p.relative_to(LOCAL_REPO)))
    return buf.getvalue()


def _resolve_spec(entry: str) -> dict:
    parts = entry.strip().split(":", 1)
    head = parts[0].strip()
    builder_ovr, contract_ovr, ass_ovr = "", "", ""
    if "#" in head:
        segs = head.split("#")
        head = segs[0].strip()
        if len(segs) >= 2: builder_ovr = segs[1].strip()
        if len(segs) >= 3: contract_ovr = segs[2].strip()
        if len(segs) >= 4: ass_ovr = segs[3].strip()
    if "@" in head:
        slug, tag = head.split("@", 1)
        slug, tag = slug.strip(), tag.strip()
        if "," in tag:
            lay, sty = [t.strip() for t in tag.split(",", 1)]
            extra_env = {"DOLLARS_LAYOUT": lay, "DOLLARS_STYLE": sty}
            label = f"{slug}__{lay}_{sty}"
        else:
            extra_env = {"DOLLARS_LAYOUT": tag}
            label = f"{slug}__{tag}"
    else:
        slug, extra_env, label = head, {}, (f"{head}__{builder_ovr}" if builder_ovr else head)
    _sync_episode_assets(slug)
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    cfile = str(src_dir / f"{contract_ovr}.py") if contract_ovr else [c for c in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in c][0]
    bfile = str(src_dir / f"{builder_ovr}.py") if builder_ovr else sorted(glob.glob(str(src_dir / "build_*_scene.py")))[0]
    ns: dict = {}
    exec(Path(cfile).read_text(encoding="utf-8"), ns)
    fps = int(ns.get("FPS", 60))
    if len(parts) == 2 and parts[1].strip():
        frames = [int(x) for x in parts[1].split(",") if x.strip()]
        sub_frames: list[int] = [frames[2], frames[-2]] if len(frames) >= 4 else []
    else:
        frames = [int(x) for x in ns["QA_HERO_FRAMES"]]
        cfg_sub = [int(x) for x in ns.get("SUBTITLE_QA_FRAMES", ()) if int(x) in frames]
        sub_frames = cfg_sub if cfg_sub else ([frames[2], frames[-3]] if len(frames) >= 4 else frames[:2])
    return {
        "slug": slug, "label": label, "extra_env": extra_env, "builder": Path(bfile).stem,
        "ass_name": ass_ovr or "subtitles.ass", "frames": frames, "sub_frames": sub_frames,
        "fps": fps, "patch": _pack_episode_patch(slug),
    }


def _shard_specs(resolved: list[dict], shards: int) -> list[dict]:
    jobs: list[dict] = []
    for spec in resolved:
        frames = spec["frames"]
        n = min(shards, max(1, (len(frames) + 1) // 2)) if (shards > 1 and len(frames) > 2) else 1
        if n <= 1:
            jobs.append({**spec, "shard_idx": 0, "shard_total": 1})
            continue
        assigned: set[int] = set()
        for i in range(n):
            sf = frames[i::n]
            owned = set(sf)
            sub_f = [f for f in spec["sub_frames"] if f in owned and f not in assigned]
            assigned.update(sub_f)
            jobs.append({**spec, "frames": sf, "sub_frames": sub_f, "shard_idx": i, "shard_total": n})
    return jobs


@app.function(
    image=qa_image, gpu=["L4", "L40S"], cpu=4.0, memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, scaledown_window=15, timeout=900, max_containers=10,
)
def render_episode_qa(spec: dict, samples: int = 36, scale: int = 100, cache_scene: bool = False, use_cache: bool = False) -> dict:
    t0 = time.time()
    slug, label = spec["slug"], spec.get("label", spec["slug"])
    s_idx, s_tot = int(spec.get("shard_idx", 0)), int(spec.get("shard_total", 1))
    tag = f"{label}[{s_idx + 1}/{s_tot}]" if s_tot > 1 else label
    repo = Path("/opt/newton_repo")
    try:
        studio_volume.reload()
    except Exception:
        pass

    with tarfile.open(fileobj=io.BytesIO(spec["patch"]), mode="r:gz") as tf:
        tf.extractall(path=repo)
    vol_assets = Path(STUDIO_MOUNT_PATH) / "ep_assets" / slug
    if vol_assets.is_dir():
        dst_assets = repo / "episodes" / slug / "assets"
        if dst_assets.is_symlink():
            dst_assets.unlink()
        elif dst_assets.exists():
            shutil.rmtree(dst_assets)
        dst_assets.parent.mkdir(parents=True, exist_ok=True)
        dst_assets.symlink_to(vol_assets)
    vol_root = Path(STUDIO_MOUNT_PATH) / "root_assets"
    if vol_root.is_dir():
        (repo / "assets").mkdir(parents=True, exist_ok=True)
        for p in list(vol_root.glob("*.blend")) + list(vol_root.glob("*.json")):
            d = repo / "assets" / p.name
            if d.is_symlink() or d.exists(): d.unlink()
            d.symlink_to(p)

    cc0_cache = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_cache.mkdir(parents=True, exist_ok=True)
    save_cache = (cache_scene or use_cache) and (s_idx == 0)
    cache_blend = str(Path(STUDIO_MOUNT_PATH) / "scenes" / f"{label}.blend") if (save_cache or use_cache) else ""
    out_dir = Path("/tmp/qa_out") / (f"{label}__s{s_idx}" if s_tot > 1 else label)
    if out_dir.exists():
        for old in out_dir.glob("*.png"):
            old.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)
    wrapper = Path("/tmp/qa_worker.py")
    wrapper.write_text(BLENDER_WORKER_PY, encoding="utf-8")

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = str(cc0_cache)
    for ek, ev in spec.get("extra_env", {}).items():
        env[str(ek)] = str(ev)
    frames_csv = ",".join(str(f) for f in spec["frames"])
    cmd = [
        "/opt/blender/blender", "--background", "--factory-startup",
        "--python-exit-code", "1", "--python", str(wrapper), "--",
        str(repo), slug, spec["builder"], frames_csv, str(out_dir), str(samples), str(scale),
        cache_blend, "1" if use_cache else "0", "1" if save_cache else "0",
    ]
    print(f"[START] {tag} | frames={spec['frames']} | {samples}spp scale={scale}% env={spec.get('extra_env', {})}", flush=True)
    proc = subprocess.run(cmd, env=env, text=True)
    if proc.returncode != 0:
        print(f"[FAIL] {tag} rc={proc.returncode}", flush=True)
        return {"slug": label, "shard_idx": s_idx, "shard_total": s_tot, "elapsed": time.time() - t0, "files": {}, "error": f"rc={proc.returncode}"}

    ep_dir = repo / "episodes" / slug
    ass_path = ep_dir / "subtitles" / spec.get("ass_name", "subtitles.ass")
    fonts_dir = ep_dir / "subtitles" / "fonts"
    fps = float(spec.get("fps", 60))
    if ass_path.is_file():
        for f in spec.get("sub_frames", []):
            src_png, dst_png = out_dir / f"frame_{f:04d}.png", out_dir / f"sub_frame_{f:04d}.png"
            if src_png.is_file():
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", str(src_png),
                    "-vf", f"setpts={f / fps:.3f}/TB,subtitles={ass_path}:fontsdir={fonts_dir}",
                    "-frames:v", "1", str(dst_png),
                ], check=False)

    try:
        studio_volume.commit()
    except Exception:
        pass

    files = {p.name: p.read_bytes() for p in sorted(out_dir.glob("*.png"))}
    elapsed = time.time() - t0
    print(f"[DONE] {tag}: {len(files)} PNGs in {elapsed:.1f}s", flush=True)
    return {"slug": label, "shard_idx": s_idx, "shard_total": s_tot, "elapsed": elapsed, "files": files, "error": ""}


@app.local_entrypoint()
def main(
    wave: str = "w1",
    specs: str = "",
    samples: int = 36,
    scale: int = 100,
    out_dir: str = "/tmp/qa_modal",
    cache_scene: bool = False,
    use_cache: bool = False,
    shards: int = 4,
) -> None:
    entries = [x.strip() for x in specs.split(";") if x.strip()] if specs else WAVES.get(wave, [])
    if not entries:
        print(f"Unknown wave '{wave}'. Valid: {list(WAVES.keys())}")
        raise SystemExit(1)

    resolved = [_resolve_spec(e) for e in entries]
    jobs = _shard_specs(resolved, shards)
    total_f = sum(len(s["frames"]) for s in resolved)
    print(f"=== Modal Multi-GPU QA ({len(resolved)} specs -> {len(jobs)} GPU shards, {total_f} frames @ {samples} spp, scale={scale}%, shards={shards}, cache={cache_scene}/{use_cache}) ===")
    for s in resolved:
        n_s = min(shards, max(1, (len(s["frames"]) + 1) // 2)) if (shards > 1 and len(s["frames"]) > 2) else 1
        print(f"  - {s['label']:42s} frames={s['frames']} sub={s['sub_frames']} (x{n_s} shard{'s' if n_s > 1 else ''})")

    t0 = time.time()
    out_root = Path(out_dir)
    ok, fail = 0, 0
    merged: dict[str, list[tuple[int, float, int]]] = {}
    for res in render_episode_qa.starmap([(j, samples, scale, cache_scene, use_cache) for j in jobs], order_outputs=False):
        label, s_idx, s_tot = res["slug"], res.get("shard_idx", 0), res.get("shard_total", 1)
        tag = f"{label} [shard {s_idx + 1}/{s_tot}]" if s_tot > 1 else label
        if res["error"]:
            fail += 1
            print(f"[ERR] {tag} ({res['elapsed']:.1f}s): {res['error'][-300:]}")
            continue
        ep_out = out_root / label
        ep_out.mkdir(parents=True, exist_ok=True)
        for fn, data in res["files"].items():
            (ep_out / fn).write_bytes(data)
        ok += 1
        merged.setdefault(label, []).append((s_idx, res["elapsed"], len(res["files"])))
        print(f"[SAVED] {tag}: {len(res['files'])} PNGs -> {ep_out} ({res['elapsed']:.1f}s)")

    for label, stats in merged.items():
        if len(stats) > 1:
            stats.sort(key=lambda x: x[0])
            tot_pngs = sum(c for _, _, c in stats)
            timings = ", ".join(f"s{i + 1}={el:.1f}s" for i, el, _ in stats)
            print(f"[MERGED] {label}: {tot_pngs} PNGs -> {out_root / label} ({timings})")
    print(f"=== COMPLETE: {ok}/{len(jobs)} shards OK, {fail} FAIL | wall={time.time() - t0:.1f}s ===")
    if fail:
        raise SystemExit(1)
