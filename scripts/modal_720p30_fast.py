#!/usr/bin/env python3
"""modal_720p30_fast.py — Sharded Modal Native 720p30 @ 36spp Cycles 5.3 Renderer + CDN Deploy (<= 280L).

Usage:
  modal run scripts/modal_720p30_fast.py --slug <slug> --tag v7_cinema --shards 8 --samples 36
"""
from __future__ import annotations

import os, re, shutil, subprocess, sys, tarfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import modal

APP_NAME = "studio-v7-720p30-fast"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
STUDIO_VOLUME_NAME, STUDIO_MOUNT_PATH = "studio-cc0-volume", "/mnt/studio_cache"
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")
REGION = os.environ.get("STUDIO_AWS_REGION", "ap-southeast-2")
CF_DIST_ID, CDN_BASE = "EIW3WIOCAI1UN", "https://d3o5oj0m014z9c.cloudfront.net"
LOCAL_REPO, LARGE_BYTES = Path(__file__).resolve().parents[1], 20_000_000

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

BLENDER_720P_PY = r'''import importlib, sys, time
from pathlib import Path
import bpy

a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, fcsv, out_dir, samples = Path(a[0]), a[1], a[2], a[3], Path(a[4]), int(a[5])
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))

t0 = time.time()
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=100, use_8bit=True)
sc = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
import studio_v4_cinema as V4CIN
V4CIN.apply_cycles53_optix_lock(sc, spp=samples, native_720=True)
sc.render.image_settings.compression = 15
if hasattr(sc.render, "compositor_device"): sc.render.compositor_device = "CPU"
if (cg := getattr(sc, "compositing_node_group", None)) is not None:
    bpx = float(max(24, round(0.24 * sc.render.resolution_x * sc.render.resolution_percentage / 100.0)))  # 173px @ 720p
    for nd in cg.nodes:
        if nd.type == "BLUR" and "Size" in nd.inputs: nd.inputs["Size"].default_value = (bpx, bpx)

pr = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = bt; pr.get_devices()
        if devs := [d for d in pr.devices if d.type == bt]:
            for d in pr.devices: d.use = (d.type == bt)
            print(f"[GPU] {bt}: {[d.name for d in devs]} | build={time.time() - t0:.1f}s", flush=True); break
    except Exception: pass

out_dir.mkdir(parents=True, exist_ok=True)
frames, tr = [int(x) for x in fcsv.split(",") if x], time.time()
for i, f in enumerate(frames, 1):
    p = out_dir / f"src_{f:04d}.png"
    if not p.exists(): sc.frame_set(f); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
    if i == 1 or i % 15 == 0 or i == len(frames):
        el = time.time() - tr
        print(f"[720p30] {i}/{len(frames)} f={f} el={el:.0f}s eta={(el / i) * (len(frames) - i):.0f}s", flush=True)
'''


def _vol_sizes(prefix: str) -> dict[str, int]:
    try: return {e.path.lstrip("/"): int(e.size) for e in studio_volume.listdir(prefix)}
    except Exception: return {}


def _sync_and_pack(slug: str, tag: str) -> str:
    wanted: list[tuple[Path, str]] = []
    root_s, ra_s, hdri_s = _vol_sizes("/"), _vol_sizes("/root_assets"), _vol_sizes("/cc0/hdris")
    if (hero := LOCAL_REPO / "assets" / "goyal_hero_master.blend").is_file():
        hsz = hero.stat().st_size
        if root_s.get("goyal_hero_master.blend") != hsz: wanted.append((hero, "goyal_hero_master.blend"))
        if ra_s.get("root_assets/goyal_hero_master.blend") != hsz: wanted.append((hero, "root_assets/goyal_hero_master.blend"))
    if (lh := Path("/tmp/studio_cc0_cache/hdris")).is_dir():
        for p in sorted(lh.glob("*.exr")):
            if hdri_s.get(f"cc0/hdris/{p.name}") != p.stat().st_size: wanted.append((p, f"cc0/hdris/{p.name}"))
    if (ep_a := LOCAL_REPO / "episodes" / slug / "assets").is_dir():
        ep_s = _vol_sizes(f"/ep_assets/{slug}")
        for p in sorted(ep_a.rglob("*")):
            if not (p.exists() and p.is_file()) or "__pycache__" in p.parts or p.name.endswith(".blend1") or p.name in ("goyal_hero_master.blend", "shooter_mpfb.blend"):
                continue
            if p.stat().st_size >= LARGE_BYTES:
                dst = f"ep_assets/{slug}/{p.relative_to(ep_a).as_posix()}"
                if ep_s.get(dst) != p.stat().st_size: wanted.append((p, dst))

    tgz = Path(f"/tmp/modal_720p30_bundle_{slug}_{tag}.tar.gz")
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

    vol_dst = f"bundles/{slug}_720p30_{tag}.tar.gz"
    wanted.append((tgz, vol_dst))
    print(f"[SYNC+PACK] {slug}: uploading {len(wanted)} file(s) ({sum(p.stat().st_size for p, _ in wanted) / 1e6:.2f} MB) -> vol://{vol_dst}", flush=True)
    with studio_volume.batch_upload(force=True) as batch:
        for p, dst in wanted: batch.put_file(str(p), dst)
    return vol_dst


def _discover_episode(slug: str, builder_ovr: str = "", contract_ovr: str = "") -> tuple[str, int, int]:
    src_dir = LOCAL_REPO / "episodes" / slug / "src"
    if not src_dir.is_dir(): raise FileNotFoundError(f"Missing episode src dir: {src_dir}")
    bpath = (src_dir / f"{builder_ovr}.py") if builder_ovr else (sorted(src_dir.glob("build_*_scene.py")) or sorted(src_dir.glob("build_*.py")))[0]
    if contract_ovr: cpath = src_dir / f"{contract_ovr}.py"
    else:
        all_c = [p for p in sorted(src_dir.glob("*contract*.py")) if "_cam_" not in p.stem]
        imp = [p for p in all_c if re.search(rf"\b{re.escape(p.stem)}\b", bpath.read_text(encoding="utf-8", errors="ignore"))]
        cpath = ([p for p in (imp or all_c) if p.stem.endswith("_contract")] or imp or all_c)[0]
    for p_ in (LOCAL_REPO / "src", src_dir):
        if str(p_) not in sys.path: sys.path.insert(0, str(p_))
    ns: dict = {"__file__": str(cpath.resolve()), "__name__": cpath.stem}
    exec(cpath.read_text(encoding="utf-8"), ns)
    return bpath.stem, int(ns.get("TOTAL_FRAMES", 1440)), int(ns.get("FPS", 60))


@app.function(
    image=render_image, gpu=["L4", "L40S"], cpu=4.0, memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, scaledown_window=15, timeout=3600, max_containers=10,
)
def render_720p30_shard(slug: str, builder: str, tag: str, bundle_rel: str, frames: list[int], shard_idx: int, num_shards: int, samples: int) -> dict:
    t0, repo, vol = time.time(), Path("/opt/newton_repo"), Path(STUDIO_MOUNT_PATH)
    try: studio_volume.reload()
    except Exception: pass
    for rm in (repo / "src", repo / "episodes" / slug, repo / "assets" / "v4_decals"): shutil.rmtree(rm, ignore_errors=True)
    with tarfile.open(vol / bundle_rel, "r:gz") as tf: tf.extractall(path=repo)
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
    out_dir = Path(f"/tmp/m720_{slug}_s{shard_idx}"); shutil.rmtree(out_dir, ignore_errors=True); out_dir.mkdir(parents=True)
    wpy = Path("/tmp/m720_worker.py"); wpy.write_text(BLENDER_720P_PY, encoding="utf-8")
    env = {**os.environ, "STUDIO_CC0_CACHE": str(cc0)}
    cmd = ["/opt/blender/blender", "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(wpy), "--",
           str(repo), slug, builder, ",".join(map(str, frames)), str(out_dir), str(samples)]
    print(f"[SHARD {shard_idx + 1}/{num_shards}] {slug} {len(frames)}f @ {samples}spp native 720x1280", flush=True)
    if (proc := subprocess.run(cmd, env=env, text=True)).returncode != 0:
        return {"shard_idx": shard_idx, "vol_tar": "", "count": 0, "elapsed": time.time() - t0, "error": f"blender rc={proc.returncode}"}

    pngs = sorted(out_dir.glob("src_*.png"))
    rel_tar = f"renders_720p30_shards/{slug}/{tag}/shard_{shard_idx}.tar"
    abs_tar = vol / rel_tar; abs_tar.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(abs_tar, "w") as tf:
        for p in pngs: tf.add(p, arcname=p.name)
    studio_volume.commit()
    el = time.time() - t0
    print(f"[SHARD {shard_idx + 1}/{num_shards} DONE] {len(pngs)}f in {el:.1f}s -> vol://{rel_tar}", flush=True)
    return {"shard_idx": shard_idx, "vol_tar": rel_tar, "count": len(pngs), "elapsed": el, "error": ""}


def _stitch_and_deploy(slug: str, tag: str, fps_out: int, src_frames: list[int], shard_tars: list[str], audio_name: str, subs_name: str) -> None:
    import boto3

    work = Path(f"/tmp/modal_720p30_{slug}_{tag}"); shutil.rmtree(work, ignore_errors=True)
    fdir, seq_dir = work / "frames", work / "seq"; fdir.mkdir(parents=True); seq_dir.mkdir(parents=True)

    def _dl(item: tuple[int, str]) -> None:
        idx, rel = item; tp = work / f"shard_{idx}.tar"
        with open(tp, "wb") as fh: studio_volume.read_file_into_fileobj(rel, fh)
        with tarfile.open(tp, "r") as tf: tf.extractall(fdir)
        tp.unlink(missing_ok=True)

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(shard_tars)))) as ex: list(ex.map(_dl, enumerate(shard_tars)))
    by_num = {int(m.group(1)): p for p in fdir.glob("src_*.png") if (m := re.search(r"(\d+)", p.stem))}
    if missing := [f for f in sorted(set(src_frames)) if f not in by_num]:
        raise RuntimeError(f"Missing {len(missing)} rendered frames: {missing[:10]}")
    for idx, f in enumerate(src_frames, 1):
        dst = seq_dir / f"f_{idx:05d}.png"
        try: os.link(by_num[f], dst)
        except OSError: shutil.copy2(by_num[f], dst)

    ep = LOCAL_REPO / "episodes" / slug
    audio_p, ass_p, fonts_d = ep / "audio" / "output" / audio_name, ep / "subtitles" / subs_name, ep / "subtitles" / "fonts"
    vf_args = ["-vf", f"ass={ass_p}:fontsdir={fonts_d}" if fonts_d.is_dir() else f"ass={ass_p}"] if ass_p.is_file() else []
    out_mp4 = work / f"{slug}_{tag}_720p_{fps_out}fps.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps_out), "-i", str(seq_dir / "f_%05d.png"), "-i", str(audio_p),
                    *vf_args, "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out_mp4)], check=True)

    s3_key = f"renders/{slug}/{out_mp4.name}"
    boto3.client("s3", region_name=REGION).upload_file(
        str(out_mp4), BUCKET, s3_key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
    cf, cf_path = boto3.client("cloudfront"), f"/{slug}/{out_mp4.name}"
    inv_id = cf.create_invalidation(
        DistributionId=CF_DIST_ID,
        InvalidationBatch={"Paths": {"Quantity": 1, "Items": [cf_path]}, "CallerReference": f"{slug}-{tag}-{int(time.time())}"},
    )["Invalidation"]["Id"]
    print(f"[CF] Invalidation {inv_id} for {cf_path} — waiting for Completed...", flush=True)
    cf.get_waiter("invalidation_completed").wait(DistributionId=CF_DIST_ID, Id=inv_id, WaiterConfig={"Delay": 5, "MaxAttempts": 60})

    cdn_url, status = f"{CDN_BASE}{cf_path}", 0
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(cdn_url, headers={"Range": "bytes=0-1023"}), timeout=15) as r: status = r.status
            if status == 206: break
        except Exception: time.sleep(2)
    if status != 206: raise RuntimeError(f"Expected HTTP 206 from CloudFront, got {status} for {cdn_url}")
    for rel in shard_tars:
        try: studio_volume.remove_file(rel)
        except Exception: pass
    print(f"MP4_LOCAL={out_mp4}\nMP4_KEY=s3://{BUCKET}/{s3_key}\nSIZE_MB={out_mp4.stat().st_size / 1e6:.2f}\nHTTP_STATUS={status}\nCDN_URL={cdn_url}", flush=True)


@app.local_entrypoint()
def main(
    slug: str = "", tag: str = "v7_cinema", builder: str = "", contract: str = "",
    shards: int = 8, samples: int = 36, fps: int = 30, total_src: int = 0,
    audio: str = "master_audio.wav", subs: str = "subtitles.ass",
) -> None:
    if not slug.strip(): raise SystemExit("Pass --slug <episode-slug>")
    t0, n_shards = time.time(), max(1, min(10, int(shards)))
    if not (audio_p := LOCAL_REPO / "episodes" / slug / "audio" / "output" / audio).is_file():
        raise FileNotFoundError(f"Missing audio before launch: {audio_p}")
    bmod, auto_src, fps_src = _discover_episode(slug, builder, contract)
    tot_src = total_src if total_src > 0 else auto_src
    tot_out = max(2, int(round(tot_src * fps / fps_src)))
    src_frames = [min(tot_src, max(1, int(round(1 + i * ((tot_src - 1.0) / max(1, tot_out - 1)))))) for i in range(tot_out)]
    uniq = sorted(set(src_frames))
    shard_lists = [uniq[i::n_shards] for i in range(n_shards) if uniq[i::n_shards]]
    bundle_rel = _sync_and_pack(slug, tag)

    print(f"=== Modal Native 720p{fps}: {slug} ({bmod}) {tot_src}f@{fps_src} -> {tot_out}f@{fps}fps | {samples}spp | {len(shard_lists)} L4 shards ===", flush=True)
    args = [(slug, bmod, tag, bundle_rel, fl, i, len(shard_lists), samples) for i, fl in enumerate(shard_lists)]
    results, fail = [], 0
    for res in render_720p30_shard.starmap(args, order_outputs=False):
        if res["error"]: fail += 1; print(f"[ERR] shard {res['shard_idx']}: {res['error']}", flush=True)
        else: results.append(res)
    if fail or len(results) != len(shard_lists): raise SystemExit(f"Aborted: {fail} shard(s) failed ({len(results)}/{len(shard_lists)} OK)")
    _stitch_and_deploy(slug, tag, fps, src_frames, [r["vol_tar"] for r in sorted(results, key=lambda x: x["shard_idx"])], audio, subs)
    print(f"=== COMPLETE in {time.time() - t0:.1f}s ===", flush=True)
