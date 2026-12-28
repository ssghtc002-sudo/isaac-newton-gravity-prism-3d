#!/usr/bin/env python3
"""modal_eevee_preview.py — Modal GPU EEVEE/Cycles-Fallback FHD 30fps Preview & Animatic Runner (<= 350 lines).

Usage:
  modal run scripts/modal_eevee_preview.py --slug how-many-pillows-stop-bullet --builder build_pillows_scene --single-frame 3
  modal run scripts/modal_eevee_preview.py --slug how-many-pillows-stop-bullet --builder build_pillows_scene --tag prev_v1 --shards 6
  modal run scripts/modal_eevee_preview.py --slug how-many-pillows-stop-bullet --builder build_pillows_scene --tag anim_v1 --animatic
"""
from __future__ import annotations

import glob, io, json, os, re, shutil, subprocess, tarfile, time, urllib.request
from pathlib import Path
import modal

APP_NAME = "studio-eevee-preview"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
STUDIO_VOLUME_NAME, STUDIO_MOUNT_PATH = "studio-cc0-volume", "/mnt/studio_cache"
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")
REGION = os.environ.get("STUDIO_AWS_REGION", "ap-southeast-2")
CDN_BASE, LOCAL_REPO = "https://d3o5oj0m014z9c.cloudfront.net", Path(__file__).resolve().parents[1]

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Identical base layers to modal_qa_runner.py (100% cache hit on Blender 5.3.0) + EEVEE headless deps
eevee_image = (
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
    .apt_install("xvfb", "libvulkan1", "libglx0")
    .env({"NVIDIA_DRIVER_CAPABILITIES": "all"})
)

EEVEE_PROBE_PY = r'''import bpy, gpu
sc = bpy.context.scene
engs = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
eng = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engs else ("BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engs else "")
if not eng: raise RuntimeError(f"No EEVEE in {engs}")
sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = eng, 64, 64, 100
if hasattr(sc, "eevee"): sc.eevee.taa_render_samples = 4
info = {"b": "", "r": ""}
def _cap(_s, _d=None):
    try: info.update(b=str(gpu.platform.backend_type_get()), r=str(gpu.platform.renderer_get()))
    except Exception: pass
bpy.app.handlers.render_write.append(_cap); sc.render.filepath = "/tmp/eevee_probe.png"
bpy.ops.render.render(write_still=True)
if not info["r"]: _cap(sc)
print(f"PROBE_OK engine={eng} backend={info['b']} renderer={info['r']}", flush=True)
'''

BLENDER_WORKER_PY = r'''import importlib, sys, time
from pathlib import Path
import bpy, gpu

a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, fcsv, out_dir, mode, samples, animatic = Path(a[0]), a[1], a[2], a[3], Path(a[4]), a[5], int(a[6]), (a[7] == "1")
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))

def _keep_mat(m):
    if not m: return False
    if any(k in m.name.lower() for k in ("xray", "glass", "lens", "cornea", "lash", "flash", "smoke", "cone", "flame", "muzzle")): return True
    if not (m.use_nodes and m.node_tree): return False
    for n in m.node_tree.nodes:
        if n.type in ("BSDF_TRANSPARENT", "BSDF_GLASS", "EMISSION"): return True
        if n.type == "BSDF_PRINCIPLED":
            tr, al = n.inputs.get("Transmission Weight") or n.inputs.get("Transmission"), n.inputs.get("Alpha")
            if (tr and tr.default_value > 0.2) or (al and al.default_value < 0.95): return True
    return False

def _apply_animatic_clay(scene):
    clay = bpy.data.materials.new("Animatic_Neutral_Clay"); clay.use_nodes = True
    bsdf = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.50, 0.49, 0.47, 1.0), 0.68
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        if not o.material_slots: o.data.materials.append(clay)
        else:
            for s in o.material_slots:
                if not _keep_mat(s.material): s.material = clay
    for nm, col, pw, loc, rot in (("Animatic_WarmKey", (1.0, 0.90, 0.76), 320.0, (2.2, -2.4, 2.7), (1.05, 0.0, 0.72)),
                                  ("Animatic_CoolRim", (0.64, 0.80, 1.0), 180.0, (-2.3, 1.8, 2.3), (1.15, 0.0, -2.35))):
        ld = bpy.data.lights.new(nm, type="AREA"); ld.color, ld.energy, ld.size = col, pw, 2.2
        lo = bpy.data.objects.new(nm, ld); lo.location, lo.rotation_euler = loc, rot; scene.collection.objects.link(lo)

t0 = time.time()
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=100, use_8bit=True)
scene = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
build_s = time.time() - t0
if animatic: _apply_animatic_clay(scene)

engs, gpu_ren = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items], [""]
if mode == "EEVEE":
    eng = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engs else "BLENDER_EEVEE_NEXT"
    scene.render.engine, scene.eevee.use_shadows = eng, True
    scene.eevee.taa_render_samples = min(samples, 8) if animatic else samples
    for k, v in (("use_raytracing", not animatic), ("shadow_ray_count", 1), ("shadow_step_count", 4), ("motion_blur_steps", 1)):
        if hasattr(scene.eevee, k): setattr(scene.eevee, k, v)
    if animatic: scene.render.use_motion_blur = False
else:
    eng = "CYCLES"; scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
    scene.cycles.samples, scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = (4 if animatic else 6), True, 0.05
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = (2 if animatic else 4), 2, 2
    scene.cycles.transmission_bounces, scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = 6, 14, 0
    scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"): scene.cycles.denoising_use_gpu = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for bt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = bt; prefs.get_devices()
            if devs := [d for d in prefs.devices if d.type == bt]:
                for d in prefs.devices: d.use = (d.type == bt)
                gpu_ren[0] = f"{bt}/{devs[0].name}"; break
        except Exception: pass
if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
scene.render.image_settings.compression = 15
bpy.app.handlers.render_write.append(lambda _s, _d=None: gpu_ren.__setitem__(0, gpu_ren[0] or f"{gpu.platform.backend_type_get()}/{gpu.platform.renderer_get()}"))
out_dir.mkdir(parents=True, exist_ok=True)
frames, tr = [int(x) for x in fcsv.split(",") if x], time.time()
for i, f in enumerate(frames, 1):
    scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png"); bpy.ops.render.render(write_still=True)
    if i == 1 or i % 30 == 0 or i == len(frames):
        el = time.time() - tr; print(f"[{eng}] {i}/{len(frames)} f={f} el={el:.1f}s ({el/i:.2f}s/f)", flush=True)
print(f"WORKER_SUMMARY engine={eng} renderer={gpu_ren[0] or 'gpu'} build_s={build_s:.2f} render_s={time.time()-tr:.2f} n={len(frames)}", flush=True)
'''


def _sync_assets(slug: str) -> None:
    ep_assets, stamp = LOCAL_REPO / "episodes" / slug / "assets", Path(f"/tmp/modal_ep_assets_{slug}.json")
    prev, has_m, wanted = (json.loads(stamp.read_text("utf-8")) if stamp.is_file() else {}), (ep_assets / "goyal_hero_master.blend").is_file(), []
    for p in sorted(ep_assets.rglob("*")) if ep_assets.is_dir() else ():
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".blend1") and not (has_m and p.name == "shooter_mpfb.blend"):
            st = p.stat(); wanted.append((p, f"ep_assets/{slug}/{p.relative_to(ep_assets).as_posix()}", [st.st_size, int(st.st_mtime)]))
    for p in sorted(Path("/tmp/studio_cc0_cache/hdris").glob("*.exr")) if Path("/tmp/studio_cc0_cache/hdris").is_dir() else ():
        st = p.stat(); wanted.append((p, f"cc0/hdris/{p.name}", [st.st_size, int(st.st_mtime)]))
    ep_code = "\n".join(p.read_text("utf-8", errors="ignore") for p in (LOCAL_REPO / "episodes" / slug / "src").glob("*.py"))
    if any(k in ep_code for k in ("asset_bank", "goyal_zev_glock_master", "dollar_bill_studio_setup")):
        for p in sorted((LOCAL_REPO / "assets").glob("*.blend")):
            if p.name == "goyal_hero_master.blend": continue
            st = p.stat(); wanted.append((p, f"root_assets/{p.name}", [st.st_size, int(st.st_mtime)]))
    if to_up := [(p, dst, sig) for p, dst, sig in wanted if prev.get(dst) != sig]:
        print(f"[VOL SYNC] uploading {len(to_up)}/{len(wanted)} changed assets ({sum(s[0] for _, _, s in to_up)/1e6:.1f} MB)...", flush=True)
        with studio_volume.batch_upload(force=True) as batch:
            for p, dst, _ in to_up: batch.put_file(str(p), dst)
        for _, dst, sig in to_up: prev[dst] = sig
        stamp.write_text(json.dumps(prev), encoding="utf-8")


def _resolve_episode(slug: str, builder: str, total_frames: int) -> dict:
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    cfile = [c for c in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in c][0]
    bfile = str(src_dir / f"{builder}.py") if builder else sorted(glob.glob(str(src_dir / "build_*_scene.py")))[0]
    ns: dict = {}; exec(Path(cfile).read_text("utf-8"), ns)
    beats = dict(ns.get("BEATS", {}))
    cuts = {int(x) for x in ns.get("HARD_CUT_PRE_FRAMES", ())} | {int(x) for pair in beats.values() for x in pair}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for p in sorted((LOCAL_REPO / "src").glob("*.py")): tf.add(p, arcname=f"src/{p.name}")
        for sub in ("src", "subtitles"):
            for p in sorted((LOCAL_REPO / "episodes" / slug / sub).rglob("*")) if (LOCAL_REPO / "episodes" / slug / sub).is_dir() else ():
                if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".blend1"): tf.add(p, arcname=p.relative_to(LOCAL_REPO).as_posix())
    return {"slug": slug, "builder": Path(bfile).stem, "fps_src": int(ns.get("FPS", 60)), "beats": beats, "ev": dict(ns.get("EV", {})),
            "total_frames": total_frames if total_frames > 0 else int(ns.get("TOTAL_FRAMES", 1350)), "cuts": sorted(cuts), "patch": buf.getvalue()}


@app.function(
    image=eevee_image, gpu=["L40S", "L4"], cpu=4.0, memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, scaledown_window=15, timeout=1800, max_containers=6,
)
def render_eevee_shard(spec: dict, frames: list[int], tag: str, shard_idx: int, samples: int, animatic: bool) -> dict:
    t0, slug, repo = time.time(), spec["slug"], Path("/opt/newton_repo")
    try: studio_volume.reload()
    except Exception: pass
    with tarfile.open(fileobj=io.BytesIO(spec["patch"]), mode="r:gz") as tf: tf.extractall(path=repo)
    if (vol_ep := Path(STUDIO_MOUNT_PATH) / "ep_assets" / slug).is_dir():
        dst = repo / "episodes" / slug / "assets"
        if dst.is_symlink(): dst.unlink()
        elif dst.exists(): shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True); dst.symlink_to(vol_ep)
    if (vol_root := Path(STUDIO_MOUNT_PATH) / "root_assets").is_dir():
        (repo / "assets").mkdir(parents=True, exist_ok=True)
        for p in vol_root.glob("*.blend"):
            d = repo / "assets" / p.name; (d.unlink() if (d.is_symlink() or d.exists()) else None); d.symlink_to(p)

    cc0, out_dir = Path(STUDIO_MOUNT_PATH) / "cc0", Path(f"/tmp/eevee_s{shard_idx}")
    cc0.mkdir(parents=True, exist_ok=True); shutil.rmtree(out_dir, ignore_errors=True); out_dir.mkdir(parents=True)
    probe_py, worker_py = Path("/tmp/eevee_probe.py"), Path("/tmp/eevee_worker.py")
    probe_py.write_text(EEVEE_PROBE_PY, "utf-8"); worker_py.write_text(BLENDER_WORKER_PY, "utf-8")
    env, bl = {**os.environ, "STUDIO_CC0_CACHE": str(cc0), "NVIDIA_DRIVER_CAPABILITIES": "all"}, "/opt/blender/blender"

    has_nv_gl = any(any(Path("/usr/lib/x86_64-linux-gnu").glob(p)) for p in ("libEGL_nvidia.so*", "libGLX_nvidia.so*"))
    chosen, probe_log = None, ([] if has_nv_gl else ["no libEGL_nvidia/libGLX_nvidia mounted"])
    for meth, base_cmd in ((("egl", [bl, "--background", "--factory-startup", "--gpu-backend", "opengl", "--python-exit-code", "1"]),
                            ("vulkan", [bl, "--background", "--factory-startup", "--gpu-backend", "vulkan", "--python-exit-code", "1"]),
                            ("xvfb_gl", ["xvfb-run", "-a", "-s", "-screen 0 1280x720x24", bl, "--background", "--factory-startup", "--gpu-backend", "opengl", "--python-exit-code", "1"])) if has_nv_gl else ()):
        pr = subprocess.run(base_cmd + ["--python", str(probe_py)], env=env, text=True, capture_output=True)
        m = re.search(r"PROBE_OK engine=(\S+) backend=(\S*) renderer=(.*)", pr.stdout); ren = m.group(3).strip() if m else ""
        if pr.returncode == 0 and m and not any(k in ren.lower() for k in ("llvmpipe", "softpipe", "swrast")):
            chosen = (meth, base_cmd, m.group(1), ren); print(f"[PROBE PASS] s{shard_idx} {meth} {m.group(1)} {ren}", flush=True); break
        probe_log.append(f"{meth}:rc={pr.returncode},ren={ren or 'err'}")

    fcsv, used_engine, used_method, gpu_ren, build_s, render_s, rc = ",".join(map(str, frames)), "CYCLES", "cycles_6spp_fallback", "", 0.0, 0.0, 1
    w_tail = [str(repo), slug, spec["builder"], fcsv, str(out_dir)]
    if chosen:
        meth, base_cmd, eng_nm, ren = chosen
        run = subprocess.run(base_cmd + ["--python", str(worker_py), "--"] + w_tail + ["EEVEE", str(samples), "1" if animatic else "0"], env=env, text=True, capture_output=True)
        print(run.stdout[-1000:], flush=True)
        if run.returncode == 0 and len(list(out_dir.glob("frame_*.png"))) == len(frames):
            rc, used_engine, used_method, gpu_ren = 0, eng_nm, meth, ren
            if sm := re.search(r"WORKER_SUMMARY engine=(\S+) renderer=(.*?) build_s=([\d.]+) render_s=([\d.]+)", run.stdout):
                used_engine, gpu_ren, build_s, render_s = sm.group(1), sm.group(2).strip(), float(sm.group(3)), float(sm.group(4))
        else: print(f"[EEVEE FAIL -> CYCLES 6spp FALLBACK] s{shard_idx} rc={run.returncode}", flush=True)
    else: print(f"[EEVEE HW GPU UNAVAILABLE -> CYCLES 6spp FALLBACK] s{shard_idx} ({'; '.join(probe_log)})", flush=True)

    if rc != 0:
        run = subprocess.run([bl, "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(worker_py), "--"] + w_tail + ["CYCLES", "6", "1" if animatic else "0"], env=env, text=True, capture_output=True)
        print(run.stdout[-1000:], flush=True); rc = run.returncode
        if sm := re.search(r"WORKER_SUMMARY engine=(\S+) renderer=(.*?) build_s=([\d.]+) render_s=([\d.]+)", run.stdout):
            used_engine, gpu_ren, build_s, render_s = sm.group(1), sm.group(2).strip(), float(sm.group(3)), float(sm.group(4))
        if rc != 0: return {"shard_idx": shard_idx, "error": f"cycles rc={rc}: {run.stderr[-300:]}", "elapsed": time.time() - t0}

    pngs, files, vol_tar = sorted(out_dir.glob("frame_*.png")), {}, ""
    if sum(p.stat().st_size for p in pngs) < 20_000_000: files = {p.name: p.read_bytes() for p in pngs}
    else:
        rel_tar = f"eevee_shards/{slug}/{tag}/shard_{shard_idx}.tar"; abs_tar = Path(STUDIO_MOUNT_PATH) / rel_tar; abs_tar.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(abs_tar, "w") as tf:
            for p in pngs: tf.add(p, arcname=p.name)
        studio_volume.commit(); vol_tar = rel_tar
    print(f"[SHARD {shard_idx} DONE] {used_engine} ({used_method} | {gpu_ren}) {len(pngs)}f build={build_s:.1f}s render={render_s:.1f}s", flush=True)
    return {"shard_idx": shard_idx, "engine": used_engine, "method": used_method, "gpu": gpu_ren, "build_s": build_s, "render_s": render_s, "elapsed": time.time() - t0, "files": files, "vol_tar": vol_tar, "error": ""}


def _audit_and_make_strips(pngs: list[Path], out_dir: Path, spec: dict, step: int, fps_out: int, eng_meta: dict) -> dict:
    import numpy as np
    from PIL import Image, ImageDraw
    fnums = [int(re.search(r"(\d+)", p.stem).group(1)) for p in pngs]
    thumbs = [np.asarray(Image.open(p).convert("L").resize((135, 240), Image.BILINEAR), dtype=np.float32) for p in pngs]
    means, stds = [float(a.mean()) for a in thumbs], [float(a.std()) for a in thumbs]
    c1_bad = [fnums[i] for i in range(len(fnums)) if means[i] < 5.0 or stds[i] < 2.0]
    crop_d = [float(np.abs(thumbs[i][60:180, 30:105] - thumbs[i - 1][60:180, 30:105]).mean()) for i in range(1, len(thumbs))]
    full_d = [float(np.abs(thumbs[i] - thumbs[i - 1]).mean()) for i in range(1, len(thumbs))]
    win, e2_runs, rs = max(2, int(round(2.0 * fps_out))), [], None
    for i, dv in enumerate(crop_d):
        if dv < 1.2: rs = i if rs is None else rs
        else:
            if rs is not None and (i - rs) >= win: e2_runs.append([fnums[rs], fnums[i]])
            rs = None
    if rs is not None and (len(crop_d) - rs) >= win: e2_runs.append([fnums[rs], fnums[-1]])
    a7_pops = []
    if full_d:
        med = float(np.median(full_d)); thr = max(22.0, med + 4.5 * max(float(np.median(np.abs(np.array(full_d) - med))), 1.5))
        a7_pops = [{"frame": fnums[i + 1], "mae": round(dv, 2), "thr": round(thr, 2)} for i, dv in enumerate(full_d)
                   if dv > thr and not any(abs(fnums[i] - c) <= step + 1 or abs(fnums[i + 1] - c) <= step + 1 for c in spec["cuts"])]
    spikes = [fnums[i] for i in range(1, len(means)) if (means[i] - means[i - 1]) > 8.0]
    s3 = [{"event": k, "expected_f": ef, "detected_spike_f": (near := min(spikes, key=lambda s: abs(s - ef)) if spikes else None),
           "delta_f": (d := (near - ef) if near is not None else None), "synced": d is not None and abs(d) <= max(4, step * 2)}
          for k, ef in sorted(((k, int(v)) for k, v in spec["ev"].items() if any(t in k.lower() for t in ("shot", "fire", "gun", "flash", "muzzle", "blast"))), key=lambda kv: kv[1])]

    by_f, strips = dict(zip(fnums, pngs)), []
    beats = [(k, int(v[0]), int(v[1])) for k, v in spec["beats"].items()] or [(f"seg{i}", fnums[i * len(fnums) // 6], fnums[min(len(fnums) - 1, (i + 1) * len(fnums) // 6 - 1)]) for i in range(6)]
    for idx, (bname, fa, fb) in enumerate(beats, 1):
        if not (in_b := [f for f in fnums if fa <= f <= fb]): continue
        canvas = Image.new("RGB", (1440, 1280), (12, 12, 14)); draw = ImageDraw.Draw(canvas)
        for ti, pf in enumerate(in_b[int(round(k * (len(in_b) - 1) / 7))] for k in range(8)):
            ox, oy = (ti % 4) * 360, (ti // 4) * 640
            canvas.paste(Image.open(by_f[pf]).convert("RGB").resize((360, 640), Image.BILINEAR), (ox, oy))
            draw.rectangle([ox + 6, oy + 6, ox + 96, oy + 32], fill=(0, 0, 0)); draw.text((ox + 12, oy + 12), f"f{pf:04d}", fill=(255, 255, 0))
        sp = out_dir / f"strip_beat_{idx:02d}_{re.sub(r'[^a-zA-Z0-9_-]', '_', bname)}.jpg"; canvas.save(sp, quality=88); strips.append(sp.name)
    audit = {"frames_checked": len(fnums), "fps_out": fps_out, "engine": eng_meta, "strips": strips,
             "C1_black_blank": {"pass": not c1_bad, "bad_frames": c1_bad}, "E2_frozen_gt2s": {"pass": not e2_runs, "frozen_ranges": e2_runs},
             "A7_sudden_pops": {"pass": not a7_pops, "unexpected_pops": a7_pops[:20]}, "S3_flash_sync": {"detected_spikes": spikes, "shots": s3}}
    (out_dir / "motion_auto_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


def _encode_and_deploy(pngs: list[Path], out_dir: Path, slug: str, tag: str, fps_out: int, audio: str, subs: str) -> str:
    import boto3
    seq_dir = out_dir / "seq"; shutil.rmtree(seq_dir, ignore_errors=True); seq_dir.mkdir(parents=True)
    for idx, src in enumerate(pngs, 1):
        try: os.link(src, seq_dir / f"f_{idx:05d}.png")
        except OSError: shutil.copy2(src, seq_dir / f"f_{idx:05d}.png")
    ep = LOCAL_REPO / "episodes" / slug
    aud_p = Path(audio) if (audio and Path(audio).is_file()) else (ep / "audio" / "output" / (audio or "master_audio.wav"))
    sub_p = Path(subs) if (subs and Path(subs).is_file()) else (ep / "subtitles" / (subs or "subtitles.ass"))
    mp4_p = out_dir / "motion_preview_1080p.mp4"
    vf = "scale=1080:1920:flags=lanczos" + (f",ass={sub_p}:fontsdir={ep / 'subtitles' / 'fonts'}" if sub_p.is_file() else "")
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps_out), "-i", str(seq_dir / "f_%05d.png")] + (["-i", str(aud_p)] if aud_p.is_file() else [])
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if aud_p.is_file(): cmd += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest"]
    subprocess.run(cmd + [str(mp4_p)], check=True)
    s3_key = f"renders/{slug}/{tag}_1080p30.mp4"
    boto3.client("s3", region_name=REGION).upload_file(str(mp4_p), BUCKET, s3_key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
    cdn_url, status = f"{CDN_BASE}/{slug}/{tag}_1080p30.mp4", 0
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(cdn_url, headers={"Range": "bytes=0-1023"}), timeout=15) as r: status = r.status
            if status in (200, 206): break
        except Exception: time.sleep(2)
    print(f"MP4_LOCAL={mp4_p}\nS3_KEY=s3://{BUCKET}/{s3_key}\nHTTP_STATUS={status}\nCDN_URL={cdn_url}", flush=True)
    return cdn_url


@app.local_entrypoint()
def main(slug: str = "", builder: str = "", tag: str = "eevee_v1", shards: int = 6, step: int = 2,
         total_frames: int = 0, audio: str = "", subs: str = "", animatic: bool = False,
         single_frame: int = 0, samples: int = 16, out_dir: str = "") -> None:
    if not slug: raise SystemExit("Pass --slug <episode-slug>")
    n_shards = 1 if single_frame > 0 else max(1, min(6, shards))
    _sync_assets(slug); spec = _resolve_episode(slug, builder, total_frames)
    fps_out = max(1, int(round(spec["fps_src"] / max(1, step))))
    frames = [single_frame] if single_frame > 0 else list(range(1, spec["total_frames"] + 1, max(1, step)))
    out_root = Path(out_dir) if out_dir else Path(f"/tmp/eevee_preview/{slug}_{tag}")
    fdir = out_root / "frames"; fdir.mkdir(parents=True, exist_ok=True)
    shard_lists = [frames[i::n_shards] for i in range(n_shards) if frames[i::n_shards]]
    print(f"=== Modal EEVEE Preview: {slug} ({spec['builder']}) | {len(frames)}f @ {fps_out}fps | {len(shard_lists)} GPU(s) | animatic={animatic} ===", flush=True)
    t0, eng_meta, fail = time.time(), {}, 0
    for res in render_eevee_shard.starmap([(spec, fl, tag, i, samples, animatic) for i, fl in enumerate(shard_lists)], order_outputs=False):
        if res.get("error"): fail += 1; print(f"[ERR] s{res['shard_idx']}: {res['error']}", flush=True); continue
        eng_meta = {k: res[k] for k in ("engine", "method", "gpu", "build_s", "render_s")}
        for fn, data in res.get("files", {}).items(): (fdir / fn).write_bytes(data)
        if res.get("vol_tar"):
            tp = out_root / f"shard_{res['shard_idx']}.tar"
            with open(tp, "wb") as fh: studio_volume.read_file_into_fileobj(res["vol_tar"], fh)
            with tarfile.open(tp, "r") as tf: tf.extractall(fdir)
            tp.unlink(missing_ok=True)
            try: studio_volume.remove_file(res["vol_tar"])
            except Exception: pass
    if fail: raise SystemExit(f"Aborted: {fail} shard(s) failed")
    pngs = sorted(fdir.glob("frame_*.png"), key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    wall = time.time() - t0
    if single_frame > 0:
        pf = eng_meta.get("render_s", 0.0); eta6 = (eng_meta.get("build_s", 0.0) + 120.0 * pf) / 60.0
        print(f"[SINGLE-FRAME OK] {pngs[0]} | engine={eng_meta['engine']} method={eng_meta['method']} gpu={eng_meta['gpu']} "
              f"build={eng_meta['build_s']:.2f}s render={pf:.2f}s wall={wall:.1f}s | 720f/6-GPU ETA~{eta6:.1f}m", flush=True)
        return
    audit = _audit_and_make_strips(pngs, out_root, spec, step, fps_out, eng_meta)
    print(f"[AUDIT] C1={audit['C1_black_blank']['pass']} E2={audit['E2_frozen_gt2s']['pass']} A7={audit['A7_sudden_pops']['pass']} strips={len(audit['strips'])}", flush=True)
    _encode_and_deploy(pngs, out_root, slug, tag, fps_out, audio, subs)
    print(f"=== COMPLETE in {wall:.1f}s ({len(pngs)}f, {eng_meta.get('engine')}/{eng_meta.get('method')}) ===", flush=True)
