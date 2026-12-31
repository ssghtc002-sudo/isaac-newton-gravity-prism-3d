#!/usr/bin/env python3
"""modal_qa_runner.py — Sharded Modal FHD Cycles 5.3 QA Runner + 5s Contact Sheets (<= 350L).

Usage:
  modal run scripts/modal_qa_runner.py --slug <slug> --half-sec --shards 8 --samples 20
  modal run scripts/modal_qa_runner.py --specs "slug1;slug2:2,30,120" --shards 6
"""
from __future__ import annotations

import math, os, re, shutil, subprocess, sys, tarfile, time
from pathlib import Path
import modal

APP_NAME = "studio-s2-multi-gpu-qa"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
STUDIO_VOLUME_NAME, STUDIO_MOUNT_PATH = "studio-cc0-volume", "/mnt/studio_cache"
LOCAL_REPO, LARGE_BYTES = Path(__file__).resolve().parents[1], 20_000_000
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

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

BLENDER_WORKER_PY = r'''import importlib, sys
from pathlib import Path
import bpy

a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, fcsv, out_dir = Path(a[0]), a[1], a[2], a[3], Path(a[4])
samples, scale = int(a[5]), int(a[6])
cache_blend = Path(a[7]) if len(a) > 7 and a[7] else None
use_cache, save_cache = (len(a) > 8 and a[8] == "1"), (a[9] == "1" if len(a) > 9 else bool(cache_blend))
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))

if use_cache and cache_blend and cache_blend.is_file():
    print(f"[CACHE HIT] {cache_blend}", flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(cache_blend)); scene = bpy.context.scene
else:
    built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=scale, use_8bit=True)
    scene = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
    if cache_blend and save_cache:
        cache_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(cache_blend), compress=True)

import studio_v4_cinema as V4CIN
V4CIN.apply_cycles53_optix_lock(scene, spp=samples, native_720=False)
scene.render.resolution_percentage = scale
scene.render.image_settings.compression = 15
if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
if (cg := getattr(scene, "compositing_node_group", None)) is not None:
    bpx = float(max(24, round(0.24 * scene.render.resolution_x * scene.render.resolution_percentage / 100.0)))
    for nd in cg.nodes:
        if nd.type == "BLUR" and "Size" in nd.inputs: nd.inputs["Size"].default_value = (bpx, bpx)

prefs = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = bt; prefs.get_devices()
        if devs := [d for d in prefs.devices if d.type == bt]:
            for d in prefs.devices: d.use = (d.type == bt)
            print(f"[GPU] {bt}: {[d.name for d in devs]}", flush=True); break
    except Exception: pass

out_dir.mkdir(parents=True, exist_ok=True)
for f in [int(x) for x in fcsv.split(",") if x]:
    scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
'''

_VOL_CACHE: dict[str, dict[str, int]] = {}


def _vol_sizes(prefix: str) -> dict[str, int]:
    if prefix not in _VOL_CACHE:
        try: _VOL_CACHE[prefix] = {e.path.lstrip("/"): int(e.size) for e in studio_volume.listdir(prefix)}
        except Exception: _VOL_CACHE[prefix] = {}
    return _VOL_CACHE[prefix]


def _sync_and_pack_bundle(slug: str, vol_dst: str) -> str:
    """Sync hero blend + HDRIs + >=20MB assets to volume & upload fresh local code/assets tarball."""
    wanted: list[tuple[Path, str]] = []
    root_s, ra_s, hdri_s = _vol_sizes("/"), _vol_sizes("/root_assets"), _vol_sizes("/cc0/hdris")
    if (hero := LOCAL_REPO / "assets" / "goyal_hero_master.blend").is_file():
        hsz = hero.stat().st_size
        if root_s.get("goyal_hero_master.blend") != hsz: wanted.append((hero, "goyal_hero_master.blend"))
        if ra_s.get("root_assets/goyal_hero_master.blend") != hsz: wanted.append((hero, "root_assets/goyal_hero_master.blend"))
    if (local_hdris := Path("/tmp/studio_cc0_cache/hdris")).is_dir():
        for p in sorted(local_hdris.glob("*.exr")):
            if hdri_s.get(f"cc0/hdris/{p.name}") != p.stat().st_size: wanted.append((p, f"cc0/hdris/{p.name}"))
    ep_assets = LOCAL_REPO / "episodes" / slug / "assets"
    if ep_assets.is_dir():
        ep_s = _vol_sizes(f"/ep_assets/{slug}")
        for p in sorted(ep_assets.rglob("*")):
            if not (p.exists() and p.is_file()) or "__pycache__" in p.parts or p.name.endswith(".blend1") or p.name in ("goyal_hero_master.blend", "shooter_mpfb.blend"):
                continue
            if p.stat().st_size >= LARGE_BYTES:
                dst = f"ep_assets/{slug}/{p.relative_to(ep_assets).as_posix()}"
                if ep_s.get(dst) != p.stat().st_size: wanted.append((p, dst))

    tgz = Path(f"/tmp/modal_qa_bundle_{slug}.tar.gz")
    with tarfile.open(tgz, "w:gz", compresslevel=3, dereference=True) as tf:
        for p in sorted((LOCAL_REPO / "src").glob("*.py")): tf.add(p, arcname=f"src/{p.name}")
        if (ra := LOCAL_REPO / "assets").is_dir():
            for p in sorted(ra.glob("*.blend")) + sorted(ra.glob("*.json")):
                if p.name != "goyal_hero_master.blend" and p.stat().st_size < LARGE_BYTES: tf.add(p, arcname=f"assets/{p.name}")
            if (dec := ra / "v4_decals").is_dir():
                for p in sorted(dec.rglob("*")):
                    if p.is_file(): tf.add(p, arcname=p.relative_to(LOCAL_REPO).as_posix())
        for sub in ("src", "subtitles", "assets"):
            if not (d := LOCAL_REPO / "episodes" / slug / sub).is_dir(): continue
            for p in sorted(d.rglob("*")):
                if not (p.exists() and p.is_file()) or "__pycache__" in p.parts or p.name.endswith(".blend1") or p.name in ("goyal_hero_master.blend", "shooter_mpfb.blend"):
                    continue
                if p.stat().st_size < LARGE_BYTES: tf.add(p, arcname=p.relative_to(LOCAL_REPO).as_posix())

    wanted.append((tgz, vol_dst))
    mb = sum(p.stat().st_size for p, _ in wanted) / 1e6
    print(f"[SYNC+BUNDLE] {slug}: uploading {len(wanted)} file(s) ({mb:.2f} MB) -> vol://{vol_dst}", flush=True)
    with studio_volume.batch_upload(force=True) as batch:
        for p, dst in wanted: batch.put_file(str(p), dst)
    if len(wanted) > 1: _VOL_CACHE.clear()
    return vol_dst


def _discover_episode(slug: str, builder_ovr: str = "", contract_ovr: str = "") -> tuple[Path, Path]:
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    if not src_dir.is_dir(): raise FileNotFoundError(f"Episode src dir not found: {src_dir}")
    bpath = (src_dir / f"{builder_ovr}.py") if builder_ovr else (sorted(src_dir.glob("build_*_scene.py")) or sorted(src_dir.glob("build_*.py")))[0]
    if contract_ovr:
        cpath = src_dir / f"{contract_ovr}.py"
    else:
        all_c = [p for p in sorted(src_dir.glob("*contract*.py")) if "_cam_" not in p.stem]
        btxt = bpath.read_text(encoding="utf-8", errors="ignore")
        imp = [p for p in all_c if re.search(rf"\b{re.escape(p.stem)}\b", btxt)]
        cpath = ([p for p in (imp or all_c) if p.stem.endswith("_contract")] or imp or all_c)[0]
    return bpath, cpath


def _resolve_spec(entry: str, half_sec: bool = True, frames_ovr: str = "", b_arg: str = "", c_arg: str = "") -> dict:
    parts = entry.strip().split(":", 1)
    head, b_ovr, c_ovr, ass_ovr = parts[0].strip(), b_arg.strip(), c_arg.strip(), "subtitles.ass"
    if "#" in head:
        segs = [s.strip() for s in head.split("#")]
        head = segs[0]
        if len(segs) >= 2 and segs[1]: b_ovr = segs[1]
        if len(segs) >= 3 and segs[2]: c_ovr = segs[2]
        if len(segs) >= 4 and segs[3]: ass_ovr = segs[3]
    slug, label = head, (f"{head}__{b_ovr}" if b_ovr else head)
    bpath, cpath = _discover_episode(slug, b_ovr, c_ovr)
    for p_ in (LOCAL_REPO / "src", bpath.parent):
        if str(p_) not in sys.path: sys.path.insert(0, str(p_))
    ns: dict = {"__file__": str(cpath.resolve()), "__name__": cpath.stem}
    exec(cpath.read_text(encoding="utf-8"), ns)
    fps = int(ns.get("FPS", 60))
    qa_hero = [int(x) for x in ns.get("QA_HERO_FRAMES", ())]
    total_f = int(ns.get("TOTAL_FRAMES", max(qa_hero) if qa_hero else 1440))
    cfg_sub = [int(x) for x in ns.get("SUBTITLE_QA_FRAMES", ())]
    explicit = frames_ovr.strip() or (parts[1].strip() if len(parts) == 2 else "")
    if explicit:
        frames = sorted({int(x) for x in explicit.split(",") if x.strip()})
        sub_f = [f for f in cfg_sub if f in frames] or ([frames[2], frames[-2]] if len(frames) >= 4 else [])
    else:
        fset = set(qa_hero) | {f for f in cfg_sub if 1 <= f <= total_f}
        if half_sec or not fset:
            step = max(1, int(round(fps * 0.5)))
            fset.update(range(step, total_f + 1, step)); fset.add(total_f)
        frames = sorted(f for f in fset if 1 <= f <= total_f)
        sub_f = [f for f in cfg_sub if f in frames] or ([frames[len(frames) // 6], frames[len(frames) // 2], frames[(len(frames) * 5) // 6]] if len(frames) >= 6 else frames[:2])
    bundle_rel = _sync_and_pack_bundle(slug, f"bundles/{slug}_qa.tar.gz")
    return {"slug": slug, "label": label, "builder": bpath.stem, "ass_name": ass_ovr, "frames": frames, "sub_frames": sub_f, "fps": fps, "bundle_rel": bundle_rel}


def _shard_specs(resolved: list[dict], shards: int) -> list[dict]:
    jobs: list[dict] = []
    for spec in resolved:
        frames = spec["frames"]
        n = min(shards, len(frames)) if shards > 1 else 1
        if n <= 1:
            jobs.append({**spec, "shard_idx": 0, "shard_total": 1}); continue
        assigned: set[int] = set()
        for i in range(n):
            sf = frames[i::n]
            sub_f = [f for f in spec["sub_frames"] if f in set(sf) and f not in assigned]
            assigned.update(sub_f)
            jobs.append({**spec, "frames": sf, "sub_frames": sub_f, "shard_idx": i, "shard_total": n})
    return jobs


@app.function(
    image=qa_image, gpu=["L4", "L40S"], cpu=4.0, memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, scaledown_window=15, timeout=900, max_containers=10,
)
def render_episode_qa(spec: dict, samples: int = 20, scale: int = 100, cache_scene: bool = False, use_cache: bool = False) -> dict:
    t0, slug, label = time.time(), spec["slug"], spec.get("label", spec["slug"])
    s_idx, s_tot = int(spec.get("shard_idx", 0)), int(spec.get("shard_total", 1))
    tag, repo, vol = (f"{label}[{s_idx + 1}/{s_tot}]" if s_tot > 1 else label), Path("/opt/newton_repo"), Path(STUDIO_MOUNT_PATH)
    try: studio_volume.reload()
    except Exception: pass

    for rm in (repo / "src", repo / "episodes" / slug, repo / "assets" / "v4_decals"): shutil.rmtree(rm, ignore_errors=True)
    with tarfile.open(vol / spec["bundle_rel"], "r:gz") as tf: tf.extractall(path=repo)
    hero_src = vol / "goyal_hero_master.blend"
    if not hero_src.is_file(): hero_src = vol / "root_assets" / "goyal_hero_master.blend"
    if hero_src.is_file():
        for dst in (repo / "assets" / "goyal_hero_master.blend", repo / "episodes" / slug / "assets" / "goyal_hero_master.blend"):
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.is_symlink() or dst.exists(): dst.unlink()
            dst.symlink_to(hero_src)
    if (vol_ep := vol / "ep_assets" / slug).is_dir():
        for p in vol_ep.rglob("*"):
            if p.is_file() and p.name not in ("goyal_hero_master.blend", "shooter_mpfb.blend"):
                dst = repo / "episodes" / slug / "assets" / p.relative_to(vol_ep)
                if not dst.exists(): dst.parent.mkdir(parents=True, exist_ok=True); dst.symlink_to(p)

    cc0 = vol / "cc0"; cc0.mkdir(parents=True, exist_ok=True)
    save_cache = (cache_scene or use_cache) and (s_idx == 0)
    cache_blend = str(vol / "scenes" / f"{label}.blend") if (save_cache or use_cache) else ""
    out_dir = Path("/tmp/qa_out") / f"{label}__s{s_idx}"; shutil.rmtree(out_dir, ignore_errors=True); out_dir.mkdir(parents=True)
    wrapper = Path("/tmp/qa_worker.py"); wrapper.write_text(BLENDER_WORKER_PY, encoding="utf-8")

    env, fcsv = {**os.environ, "STUDIO_CC0_CACHE": str(cc0)}, ",".join(str(f) for f in spec["frames"])
    cmd = ["/opt/blender/blender", "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(wrapper), "--",
           str(repo), slug, spec["builder"], fcsv, str(out_dir), str(samples), str(scale), cache_blend, "1" if use_cache else "0", "1" if save_cache else "0"]
    print(f"[START] {tag} | {len(spec['frames'])}f @ {samples}spp scale={scale}%", flush=True)
    proc = subprocess.run(cmd, env=env, text=True)
    if proc.returncode != 0:
        return {"slug": label, "shard_idx": s_idx, "shard_total": s_tot, "elapsed": time.time() - t0, "files": {}, "vol_tar": "", "error": f"rc={proc.returncode}"}

    ep_dir, fps = repo / "episodes" / slug, float(spec.get("fps", 60))
    ass_p, fonts_d = ep_dir / "subtitles" / spec.get("ass_name", "subtitles.ass"), ep_dir / "subtitles" / "fonts"
    if ass_p.is_file():
        vf_sub = f"subtitles={ass_p}:fontsdir={fonts_d}" if fonts_d.is_dir() else f"subtitles={ass_p}"
        for f in spec.get("sub_frames", []):
            src_png, dst_png = out_dir / f"frame_{f:04d}.png", out_dir / f"sub_frame_{f:04d}.png"
            if src_png.is_file():
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src_png), "-vf", f"setpts={f / fps:.3f}/TB,{vf_sub}", "-frames:v", "1", str(dst_png)], check=False)

    pngs, files, vol_tar = sorted(out_dir.glob("*.png")), {}, ""
    if sum(p.stat().st_size for p in pngs) < 24_000_000:
        files = {p.name: p.read_bytes() for p in pngs}
    else:
        vol_tar = f"qa_shards/{label}/shard_{s_idx}.tar"
        abs_tar = vol / vol_tar; abs_tar.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(abs_tar, "w") as tf:
            for p in pngs: tf.add(p, arcname=p.name)
    try: studio_volume.commit()
    except Exception: pass
    el = time.time() - t0
    print(f"[DONE] {tag}: {len(pngs)} PNGs in {el:.1f}s", flush=True)
    return {"slug": label, "shard_idx": s_idx, "shard_total": s_tot, "elapsed": el, "files": files, "vol_tar": vol_tar, "error": ""}


def _build_5s_contact_sheets(ep_out: Path, label: str, fps: int) -> list[str]:
    """Generate 5-second contact sheets (`qa_sheet_00_05s.jpg`, ...) alongside individual full-res PNGs."""
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        try: return ImageFont.truetype(FONT_BOLD, sz)
        except OSError: return ImageFont.load_default()

    frames = sorted(((int(m.group(1)), p) for p in ep_out.glob("frame_*.png") if (m := re.match(r"frame_(\d+)\.png$", p.name))), key=lambda x: x[0])
    if not frames: return []
    buckets: dict[int, list[tuple[int, Path]]] = {}
    for f, p in frames: buckets.setdefault(max(0, f - 1) // max(1, 5 * fps), []).append((f, p))
    f_hdr, f_lbl, sheets, cols, tw, th, hh = _font(22), _font(16), [], 5, 360, 640, 44
    for bidx in sorted(buckets):
        items, s0, s1 = buckets[bidx], bidx * 5, (bidx + 1) * 5
        rows = max(1, math.ceil(len(items) / cols))
        canvas = Image.new("RGB", (cols * tw, hh + rows * th), (14, 16, 20))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hh], fill=(18, 22, 28))
        draw.text((14, 10), f"{label} | {s0:02d}-{s1:02d}s | {len(items)} QA frames @ {fps}fps", fill=(240, 244, 250), font=f_hdr)
        for k, (f, p) in enumerate(items):
            x0, y0 = (k % cols) * tw, hh + (k // cols) * th
            with Image.open(p) as im: canvas.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
            draw.rectangle([x0, y0, x0 + tw - 1, y0 + 26], fill=(0, 0, 0))
            draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(40, 44, 52), width=1)
            draw.text((x0 + 8, y0 + 4), f"f={f:04d} | t={f / fps:05.2f}s", fill=(255, 255, 255), font=f_lbl)
        out_jpg = ep_out / f"qa_sheet_{s0:02d}_{s1:02d}s.jpg"
        canvas.save(out_jpg, "JPEG", quality=92, optimize=True); sheets.append(out_jpg.name)
    return sheets


@app.local_entrypoint()
def main(
    slug: str = "", specs: str = "", frames: str = "", builder: str = "", contract: str = "",
    half_sec: bool = True, samples: int = 20, scale: int = 100, out_dir: str = "/tmp/wave4_qa",
    shards: int = 6, cache_scene: bool = False, use_cache: bool = False,
) -> None:
    entries = [x.strip() for x in specs.split(";") if x.strip()] if specs else ([slug.strip()] if slug.strip() else [])
    if not entries: raise SystemExit("Pass --slug <slug> or --specs 'slug1;slug2:2,30,60'")
    n_shards = max(1, min(10, int(shards)))
    resolved = [_resolve_spec(e, half_sec=half_sec, frames_ovr=(frames if len(entries) == 1 else ""),
                              b_arg=(builder if len(entries) == 1 else ""), c_arg=(contract if len(entries) == 1 else "")) for e in entries]
    jobs = _shard_specs(resolved, n_shards)
    print(f"=== Modal QA ({len(resolved)} ep -> {len(jobs)} L4 shards, {sum(len(s['frames']) for s in resolved)}f @ {samples}spp scale={scale}%, half_sec={half_sec}) ===")
    for s in resolved: print(f"  - {s['label']:40s} {len(s['frames'])}f ({s['frames'][0]}..{s['frames'][-1]}) sub={s['sub_frames']}")

    t0, out_root, ok, fail, touched = time.time(), Path(out_dir), 0, 0, set()
    fps_by_lbl = {s["label"]: s["fps"] for s in resolved}
    for res in render_episode_qa.starmap([(j, samples, scale, cache_scene, use_cache) for j in jobs], order_outputs=False):
        label, s_idx, s_tot = res["slug"], res.get("shard_idx", 0), res.get("shard_total", 1)
        tag = f"{label}[{s_idx + 1}/{s_tot}]" if s_tot > 1 else label
        if res["error"]: fail += 1; print(f"[ERR] {tag} ({res['elapsed']:.1f}s): {res['error']}"); continue
        ep_out = out_root / label; ep_out.mkdir(parents=True, exist_ok=True)
        for fn, data in res.get("files", {}).items(): (ep_out / fn).write_bytes(data)
        if res.get("vol_tar"):
            tp = ep_out / f"_shard_{s_idx}.tar"
            with open(tp, "wb") as fh: studio_volume.read_file_into_fileobj(res["vol_tar"], fh)
            with tarfile.open(tp, "r") as tf: tf.extractall(ep_out)
            tp.unlink(missing_ok=True)
            try: studio_volume.remove_file(res["vol_tar"])
            except Exception: pass
        ok += 1; touched.add(label)
        print(f"[SAVED] {tag} -> {ep_out} ({res['elapsed']:.1f}s)")

    for label in sorted(touched):
        ep_out = out_root / label
        sheets = _build_5s_contact_sheets(ep_out, label, fps_by_lbl.get(label, 60))
        print(f"[SHEETS] {label}: {len(list(ep_out.glob('frame_*.png')))}f, {len(list(ep_out.glob('sub_frame_*.png')))} sub, {len(sheets)} sheets -> {ep_out} ({', '.join(sheets)})")
    print(f"=== COMPLETE: {ok}/{len(jobs)} shards OK, {fail} FAIL | wall={time.time() - t0:.1f}s ===")
    if fail: raise SystemExit(1)
