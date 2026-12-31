"""Native 4K (2160x3840 @ 60fps) sharded, resumable S3-incremental SageMaker renderer (<= 270 lines).
Usage:
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> [samples] [--shard-idx I --num-shards N]
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> 12 --frames 1-800 --shard a --no-pack
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> ml.g6.16xlarge --encode only --no-pack
"""
from __future__ import annotations
import argparse, glob, json, re, sys, tarfile, time
from pathlib import Path
import boto3
from sm_turbo_runner import BUCKET, IMAGE, REGION, REPO, ROLE, STATIC_ASSETS_URI, _upload_train_script

W4_ASSETS_URI = f"s3://{BUCKET}/bundles/wave4_assets_v1.tar.gz"
LEGACY_ASSETS = {
    "shooter_mpfb.blend", "v24_vault_assets.blend", "v25_noir_assets.blend",
    "studio_flood_light.glb", "high_speed_camera.glb", "optical_bench_tripod.glb", "v27_props.blend",
}

RENDER_4K_PY = r'''import json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3
BUCKET = "sagemaker-ap-southeast-2-444127970371"

def run(cmd, env=None): return subprocess.run(cmd, shell=True, env=env, check=True)

def parse_frames(spec, total):
    out = set()
    for tok in (spec or f"1-{total}").split(","):
        tok = tok.strip()
        if "-" in tok: a, b = tok.split("-", 1); out.update(range(int(a), int(b) + 1))
        elif tok: out.add(int(tok))
    return sorted(f for f in out if 1 <= f <= total)

def s3_frames(s3, prefix):
    have = set()
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        for o in pg.get("Contents", []):
            n = o["Key"].rsplit("/", 1)[-1]
            if n.startswith("f_") and n.endswith(".png") and o["Size"] > 1000: have.add(int(n[2:-4]))
    return have

def acquire_encode_lock(s3, lock_key, owner):
    body = f"{owner}:{time.time():.3f}".encode()
    try: s3.put_object(Bucket=BUCKET, Key=lock_key, Body=body, IfNoneMatch="*"); return True
    except Exception as e:
        if "PreconditionFailed" in str(e) or "412" in str(e): return False
        try: s3.head_object(Bucket=BUCKET, Key=lock_key); return False
        except Exception: s3.put_object(Bucket=BUCKET, Key=lock_key, Body=body); return True

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp.get("tag", "4k")
    samples, total = int(hp.get("samples", "12")), int(hp["total"])
    encode, shard = hp.get("encode", "auto"), hp.get("shard", "")
    sidx, nsh = int(hp.get("shard_idx", "-1")), max(1, int(hp.get("num_shards", "1")))
    s3, prefix = boto3.client("s3", region_name="ap-southeast-2"), f"renders_frames/{slug}/{tag}/"
    work = Path("/tmp/studio_r4k"); work.mkdir(parents=True, exist_ok=True)
    cc0_cache, repo, frames = work / "studio_cc0_cache", work / "repo", work / "frames"
    w4 = Path("/opt/ml/input/data/w4assets/wave4_assets_v1.tar.gz")
    if encode != "only" and not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r4k")
    if encode != "only" and w4.is_file() and not (cc0_cache / ".w4_ok").exists():
        run(f"tar -xzf {w4} -C /tmp/studio_r4k"); (cc0_cache / ".w4_ok").write_text("1")
    if repo.exists(): run("rm -rf /tmp/studio_r4k/repo")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_r4k")
    hdst, hc = repo / "assets" / "goyal_hero_master.blend", work / "goyal_hero_master.blend"
    if encode != "only" and not hdst.is_file():
        if not hc.is_file():
            try: s3.download_file(BUCKET, "bundles/goyal_hero_master.blend", str(hc))
            except Exception: pass
        if hc.is_file(): hdst.parent.mkdir(parents=True, exist_ok=True); hdst.symlink_to(hc)
    frames.mkdir(parents=True, exist_ok=True)
    req = parse_frames(hp.get("frames", ""), total)
    if 0 <= sidx < nsh: req = [f for f in req if (f - 1) % nsh == sidx]
    todo = [] if encode == "only" else sorted(set(req) - s3_frames(s3, prefix))
    try: gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    except Exception: gpus = []
    n = max(1, len(gpus))
    print(f"[4K60] {slug} shard={shard or '-'} ({sidx}/{nsh}) on {len(gpus)} GPU(s), {len(todo)}/{len(req)}f to render (total={total}), {samples}spp", flush=True)
    wrapper = work / "w4k.py"
    wrapper.write_text("""import importlib, sys, time
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, flist, out, samples = Path(a[0]), a[1], a[2], Path(a[3]), Path(a[4]), int(a[5])
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=200, use_8bit=True)
sc = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
import studio_v4_cinema as V4CIN
V4CIN.apply_cycles53_optix_lock(sc, spp=samples, native_720=False)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2160, 3840, 100
sc.cycles.adaptive_threshold, sc.cycles.adaptive_min_samples = 0.015, max(6, samples // 3)
sc.render.image_settings.compression = 1
if (cg := getattr(sc, "compositing_node_group", None)) is not None:
    bpx = float(max(24, round(0.24 * 2160)))
    for nd in cg.nodes:
        if nd.type == "BLUR" and "Size" in nd.inputs: nd.inputs["Size"].default_value = (bpx, bpx)
pr = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = bt; pr.get_devices()
        if any(d.type == bt for d in pr.devices):
            for d in pr.devices: d.use = (d.type == bt)
            break
    except Exception: pass
fl, t = [int(x) for x in flist.read_text().split(",") if x], time.time()
for i, f in enumerate(fl, 1):
    p, ok = out / f"f_{f:04d}.png", out / f"f_{f:04d}.ok"
    if ok.exists() and p.exists(): continue
    tf = time.time(); sc.frame_set(f); sc.render.filepath = str(p)
    bpy.ops.render.render(write_still=True); ok.write_text("1")
    print(f"[w] {i}/{len(fl)} f={f} {time.time()-tf:.1f}s (avg {(time.time()-t)/i:.1f}s/f)", flush=True)
""")
    sent, stop, slock = set(), threading.Event(), threading.Lock()
    def sync():
        with slock:
            for ok in sorted(frames.glob("f_*.ok")):
                png = ok.with_suffix(".png")
                if png.name not in sent and png.exists():
                    s3.upload_file(str(png), BUCKET, prefix + png.name); sent.add(png.name)
    def uploader():
        while not stop.wait(10.0):
            try: sync()
            except Exception as e: print(f"[upload warn] {e}", flush=True)
    threading.Thread(target=uploader, daemon=True).start()
    def run_w(g):
        shard_f = todo[g::n]
        if not shard_f: return
        fl = work / f"frames_g{g}.txt"; fl.write_text(",".join(map(str, shard_f)))
        env = os.environ.copy(); env["CUDA_VISIBLE_DEVICES"] = str(g); env["STUDIO_CC0_CACHE"] = str(cc0_cache)
        rc = 1
        for att in range(3):
            rc = subprocess.run(f"/opt/blender/blender --background --factory-startup --python-exit-code 1 --python {wrapper} -- {repo} {slug} {bmod} {fl} {frames} {samples}", shell=True, env=env).returncode
            if rc == 0: return
            print(f"[4K WARN] GPU{g} worker rc={rc} (attempt {att + 1}/3)", flush=True)
        raise RuntimeError(f"GPU{g} worker failed after 3 attempts (rc={rc})")
    try:
        if todo:
            with ThreadPoolExecutor(max_workers=n) as ex: list(ex.map(run_w, range(n)))
    finally:
        stop.set(); sync()
    print(f"[4K SHARD RENDERED] {slug} shard={shard or '-'} {len(sent)} PNGs uploaded in {time.time()-t0:.0f}s", flush=True)
    have = s3_frames(s3, prefix)
    missing = [f for f in range(1, total + 1) if f not in have]
    if encode == "0" or missing:
        print(f"[4K ENCODE SKIPPED] missing={len(missing)} (first {missing[:8]}) encode={encode}", flush=True); return
    lock_key = f"{prefix}.encode_lock"
    if not acquire_encode_lock(s3, lock_key, shard or f"s{sidx}"):
        print(f"[4K ENCODE LOCKED] {lock_key} held by another shard -> skip", flush=True); return
    try:
        def dl(f):
            p = frames / f"f_{f:04d}.png"
            if not (p.exists() and p.stat().st_size > 1000): s3.download_file(BUCKET, f"{prefix}f_{f:04d}.png", str(p))
        with ThreadPoolExecutor(max_workers=32) as ex: list(ex.map(dl, range(1, total + 1)))
        ep = repo / "episodes" / slug
        out_mp4 = Path(f"/opt/ml/model/{slug}_{tag}_4k_60fps.mp4"); out_mp4.parent.mkdir(parents=True, exist_ok=True)
        subs_name, audio_name = hp.get("subs", "subtitles.ass"), hp.get("audio", "master_audio.wav")
        ass_p = ep / "subtitles" / subs_name
        vf_arg = f'-vf "ass={ass_p}:fontsdir={ep}/subtitles/fonts"' if ass_p.exists() else ""
        run(f'ffmpeg -y -framerate 60 -i {frames}/f_%04d.png -i {ep}/audio/output/{audio_name} {vf_arg} -c:v libx264 -preset fast -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest {out_mp4}')
        key = f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4"
        s3.upload_file(str(out_mp4), BUCKET, key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
        print(f"[4K DONE {slug}] {time.time()-t0:.0f}s -> {key} ({out_mp4.stat().st_size/1e6:.1f} MB)", flush=True)
    except Exception:
        try: s3.delete_object(Bucket=BUCKET, Key=lock_key)
        except Exception: pass
        raise

if __name__ == "__main__": main()
'''


def pack_4k_code(slug: str, tag: str) -> str:
    """Pack slim 4K code bundle (incl. subtitles & master_audio.wav, excl. samples/legacy/stems)."""
    t0, ep = time.time(), REPO / "episodes" / slug
    active_txt = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in sorted((ep / "src").glob("*.py")))
    skip_legacy = {n for n in LEGACY_ASSETS if n not in active_txt}

    def filt(ti: tarfile.TarInfo) -> tarfile.TarInfo | None:
        parts, name = Path(ti.name).parts, Path(ti.name).name
        if any(x in parts for x in ("__pycache__", ".git", "frames")) or ("audio" in parts and "samples" in parts): return None
        if name.endswith(("_stem.wav", ".blend1")) or name == ".DS_Store": return None
        if name.endswith(".blend") and "episodes/" in ti.name and "/assets/" not in ti.name: return None
        return None if name in skip_legacy else ti

    tgz = Path(f"/tmp/code_4k_{slug}_{tag}.tar.gz")
    with tarfile.open(tgz, "w:gz", compresslevel=3, dereference=True) as tf:
        tf.add(REPO / "src", arcname="repo/src", filter=filt)
        for ab in sorted((REPO / "assets").glob("*.blend")) + sorted((REPO / "assets").glob("*.json")):
            if ab.stat().st_size < 20_000_000: tf.add(ab, arcname=f"repo/assets/{ab.name}")
        if (REPO / "assets" / "v4_decals").is_dir(): tf.add(REPO / "assets" / "v4_decals", arcname="repo/assets/v4_decals", filter=filt)
        for sub in ("src", "subtitles", "audio/output", "assets"):
            if (ep / sub).exists(): tf.add(ep / sub, arcname=f"repo/episodes/{slug}/{sub}", filter=filt)
        bundled = sorted(m.name for m in tf.getmembers() if m.name.startswith("repo/src/studio_") and m.name.endswith(".py"))
    expected = sorted(f"repo/src/{p.name}" for p in (REPO / "src").glob("studio_*.py"))
    if bundled != expected: raise RuntimeError(f"4K tarball missing studio_*.py: {sorted(set(expected) - set(bundled))}")
    ckey = f"bundles/code_{slug}_{tag}/code_bundle.tar.gz"
    boto3.client("s3", region_name=REGION).upload_file(str(tgz), BUCKET, ckey)
    sz = tgz.stat().st_size / 1e6; tgz.unlink(missing_ok=True)
    print(f"[4K SLIM PACK] {slug}/{tag}: {sz:.2f} MB in {time.time()-t0:.1f}s ({len(bundled)} studio_*.py, skipped {len(skip_legacy)} legacy)", flush=True)
    return f"s3://{BUCKET}/{ckey}"


def launch_4k(slug: str, builder: str, tag: str, itype: str, samples: int, total: int, code_tag: str = "",
              frames: str = "", shard: str = "", encode: str = "auto", max_sec: int = 86400,
              audio: str = "master_audio.wav", subs: str = "subtitles.ass",
              shard_idx: int = -1, num_shards: int = 1, code_uri: str = "") -> str:
    """Launch one (optionally sharded/interleaved) KeepAlive=0 4K60 job."""
    sm, st = boto3.client("sagemaker", region_name=REGION), shard or (f"s{shard_idx}" if shard_idx >= 0 else "")
    train_uri = _upload_train_script(RENDER_4K_PY, f"sm-code/r4k_{slug}_{tag}{('_' + st) if st else ''}.tar.gz")
    bundle_uri = code_uri or (code_tag if code_tag.startswith("s3://") else f"s3://{BUCKET}/bundles/code_{code_tag or f'{slug}_{tag}'}/code_bundle.tar.gz")
    jname = re.sub(r"-+", "-", re.sub(r"[^a-zA-Z0-9-]", "-", f"t4k-{slug[:18]}-{tag[:12]}{('-' + st) if st else ''}-{int(time.time()) % 1000000}"))[:63].strip("-")
    sm.create_training_job(
        TrainingJobName=jname, RoleArn=ROLE, AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        InputDataConfig=[
            {"ChannelName": "assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": STATIC_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "w4assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": W4_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "code", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": bundle_uri, "S3DataDistributionType": "FullyReplicated"}}},
        ],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/turbo_r4k/{jname}/"},
        ResourceConfig={"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 200},
        StoppingCondition={"MaxRuntimeInSeconds": int(max_sec)},
        HyperParameters={
            "sagemaker_program": "train.py", "sagemaker_submit_directory": train_uri,
            "slug": slug, "builder": builder, "tag": tag, "samples": str(samples), "total": str(total),
            "frames": frames, "shard": st, "shard_idx": str(shard_idx), "num_shards": str(num_shards),
            "encode": encode, "audio": audio, "subs": subs,
        },
    )
    print(f"[4K LAUNCHED] {jname} ({itype}, shard={st or '-'} {shard_idx}/{num_shards}, frames={frames or 'all'}, total={total}, encode={encode}) -> {slug}", flush=True)
    return jname


def _total_frames(slug: str) -> int:
    cf = [f for f in sorted(glob.glob(str(REPO / "episodes" / slug / "src" / "*_contract.py"))) if "_cam_" not in f][0]
    for p in (str(REPO / "src"), str(Path(cf).parent)):
        if p not in sys.path: sys.path.insert(0, p)
    ns: dict = {"__file__": str(Path(cf).resolve())}
    exec(Path(cf).read_text(encoding="utf-8"), ns)
    return int(ns["TOTAL_FRAMES"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("slug"); ap.add_argument("builder"); ap.add_argument("tag"); ap.add_argument("instance")
    ap.add_argument("samples", nargs="?", type=int, default=12)
    ap.add_argument("--frames", default=""); ap.add_argument("--shard", default="")
    ap.add_argument("--shard-idx", type=int, default=-1); ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--encode", default="auto", choices=("auto", "0", "only"))
    ap.add_argument("--no-pack", action="store_true"); ap.add_argument("--max-sec", type=int, default=86400)
    ap.add_argument("--total", type=int, default=0)
    ap.add_argument("--audio", default="master_audio.wav"); ap.add_argument("--subs", default="subtitles.ass")
    a = ap.parse_args()
    bundle_uri = pack_4k_code(a.slug, a.tag) if not a.no_pack else ""
    code_tag = f"{a.slug}_{a.tag}" if a.no_pack else ""
    if a.no_pack:
        try: boto3.client("s3", region_name=REGION).head_object(Bucket=BUCKET, Key=f"bundles/code_{code_tag}/code_bundle.tar.gz")
        except Exception: code_tag = a.tag
    tot = a.total if a.total > 0 else _total_frames(a.slug)
    print(json.dumps({"job": launch_4k(a.slug, a.builder, a.tag, a.instance, a.samples, tot, code_tag,
                                       a.frames, a.shard, a.encode, a.max_sec, a.audio, a.subs,
                                       a.shard_idx, a.num_shards, bundle_uri)}))
