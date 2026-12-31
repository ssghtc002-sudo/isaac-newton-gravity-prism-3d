#!/usr/bin/env python3
"""Cloud-Autonomous 4-Shard Native 4K60 AWS SageMaker Batch Launcher (<= 230L).
Runs ALL pending episodes (S3-12..S3-31) nonstop INSIDE AWS Cloud with ZERO VM dependency!
Even when the devbox VM sleeps, all 4 L4 shards render, upload PNGs, encode 4K60 MP4s,
publish to S3/CloudFront, clean /tmp between episodes, and exit at $0 idle when done.
"""
from __future__ import annotations
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import sm_turbo_4k as SM4K  # noqa: E402
from sm_turbo_runner import BUCKET, IMAGE, REGION, ROLE, STATIC_ASSETS_URI, _upload_train_script  # noqa: E402
from run_v7_4k60_queue import EPISODES  # noqa: E402

INSTANCE_POOL = ["ml.g6.16xlarge", "ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g6.2xlarge", "ml.g5.8xlarge", "ml.g5.4xlarge", "ml.g5.2xlarge", "ml.g6.xlarge"]

CLOUD_BATCH_PY = r'''import json, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

BUCKET, REGION = "sagemaker-ap-southeast-2-444127970371", "ap-southeast-2"
def run(cmd, env=None): return subprocess.run(cmd, shell=True, env=env, check=True)

def s3_exists(s3, key):
    try: s3.head_object(Bucket=BUCKET, Key=key); return True
    except Exception: return False

def s3_frames(s3, prefix):
    have = set()
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        for o in pg.get("Contents", []):
            n = o["Key"].rsplit("/", 1)[-1]
            if n.startswith("f_") and n.endswith(".png") and o.get("Size", 0) > 1000: have.add(int(n[2:-4]))
    return have

def acquire_lock(s3, key, owner):
    body = f"{owner}:{time.time():.3f}".encode()
    try: s3.put_object(Bucket=BUCKET, Key=key, Body=body, IfNoneMatch="*"); return True
    except Exception as e:
        if "PreconditionFailed" in str(e) or "412" in str(e): return False
        return False if s3_exists(s3, key) else (s3.put_object(Bucket=BUCKET, Key=key, Body=body) or True)

W4K_SRC = """import importlib, sys, time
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
    if i == 1 or i % 15 == 0 or i == len(fl):
        print(f"[w] {slug} {i}/{len(fl)} f={f} {time.time()-tf:.1f}s (avg {(time.time()-t)/i:.1f}s/f)", flush=True)
"""

def process_episode(s3, work, cc0, hc, wrapper, n_gpus, sidx, nsh, tag, samples, ep_rec):
    slug, bmod, total = ep_rec["slug"], ep_rec["builder"], int(ep_rec["total"])
    mp4_key = f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4"
    if s3_exists(s3, mp4_key):
        print(f"[SKIP DONE] {slug} -> {mp4_key}", flush=True); return
    t0, prefix = time.time(), f"renders_frames/{slug}/{tag}/"
    req = [f for f in range(1, total + 1) if (f - 1) % nsh == sidx]
    todo = sorted(set(req) - s3_frames(s3, prefix))
    repo, frames, tgz = work / "repo", work / "frames", work / "code_bundle.tar.gz"
    if repo.exists(): shutil.rmtree(repo, ignore_errors=True)
    if frames.exists(): shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True, exist_ok=True)
    s3.download_file(BUCKET, f"bundles/code_{slug}_{tag}/code_bundle.tar.gz", str(tgz))
    run(f"tar -xzf {tgz} -C {work}"); tgz.unlink(missing_ok=True)
    hdst = repo / "assets" / "goyal_hero_master.blend"
    if not hdst.is_file() and hc.is_file():
        hdst.parent.mkdir(parents=True, exist_ok=True); hdst.symlink_to(hc)
    print(f"\n[EP START] {slug} shard={sidx}/{nsh} todo={len(todo)}/{len(req)} (total={total}) @ {samples}spp", flush=True)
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
            except Exception as e: print(f"[upload warn] {slug}: {e}", flush=True)
    ut = threading.Thread(target=uploader, daemon=True); ut.start()
    def run_w(g):
        part = todo[g::n_gpus]
        if not part: return
        fl = work / f"frames_g{g}.txt"; fl.write_text(",".join(map(str, part)))
        env = os.environ.copy(); env["CUDA_VISIBLE_DEVICES"] = str(g); env["STUDIO_CC0_CACHE"] = str(cc0)
        rc = 1
        for att in range(3):
            rc = subprocess.run(f"/opt/blender/blender --background --factory-startup --python-exit-code 1 --python {wrapper} -- {repo} {slug} {bmod} {fl} {frames} {samples}", shell=True, env=env).returncode
            if rc == 0: return
            print(f"[4K WARN] {slug} GPU{g} rc={rc} (att {att+1}/3)", flush=True)
        raise RuntimeError(f"{slug} GPU{g} failed (rc={rc})")
    try:
        if todo:
            with ThreadPoolExecutor(max_workers=n_gpus) as ex: list(ex.map(run_w, range(n_gpus)))
    finally:
        stop.set(); ut.join(timeout=30); sync()
    print(f"[SHARD DONE] {slug} s{sidx}: uploaded {len(sent)} PNGs in {time.time()-t0:.0f}s", flush=True)
    if s3_exists(s3, mp4_key): shutil.rmtree(frames, ignore_errors=True); return
    have = s3_frames(s3, prefix)
    missing = [f for f in range(1, total + 1) if f not in have]
    if missing:
        print(f"[ENCODE WAIT] {slug}: {len(missing)}f still pending on peer shards -> moving on", flush=True)
        shutil.rmtree(frames, ignore_errors=True); return
    lock_key = f"{prefix}.encode_lock"
    if not acquire_lock(s3, lock_key, f"s{sidx}"):
        print(f"[ENCODE LOCKED] {slug}: peer shard encoding -> moving on", flush=True)
        shutil.rmtree(frames, ignore_errors=True); return
    try:
        def dl(f):
            p = frames / f"f_{f:04d}.png"
            if not (p.exists() and p.stat().st_size > 1000): s3.download_file(BUCKET, f"{prefix}f_{f:04d}.png", str(p))
        with ThreadPoolExecutor(max_workers=32) as ex: list(ex.map(dl, range(1, total + 1)))
        ep = repo / "episodes" / slug
        out_mp4 = work / f"{slug}_{tag}_4k_60fps.mp4"
        ass_p = ep / "subtitles" / "subtitles.ass"
        vf = f'-vf "ass={ass_p}:fontsdir={ep}/subtitles/fonts"' if ass_p.exists() else ""
        run(f'ffmpeg -y -framerate 60 -i {frames}/f_%04d.png -i {ep}/audio/output/master_audio.wav {vf} -c:v libx264 -preset fast -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest {out_mp4}')
        s3.upload_file(str(out_mp4), BUCKET, mp4_key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
        print(f"[4K MP4 LIVE] {slug} ({out_mp4.stat().st_size/1e6:.2f} MB) in {time.time()-t0:.0f}s -> s3://{BUCKET}/{mp4_key}", flush=True)
        out_mp4.unlink(missing_ok=True)
    except Exception:
        try: s3.delete_object(Bucket=BUCKET, Key=lock_key)
        except Exception: pass
        raise
    finally:
        shutil.rmtree(frames, ignore_errors=True)

def main():
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    tag, samples = hp["tag"], int(hp["samples"])
    sidx, nsh = int(hp["shard_idx"]), int(hp["num_shards"])
    manifest_key = hp["manifest_key"]
    s3 = boto3.client("s3", region_name=REGION)
    work = Path("/tmp/studio_r4k"); work.mkdir(parents=True, exist_ok=True)
    cc0, hc, wrapper = work / "studio_cc0_cache", work / "goyal_hero_master.blend", work / "w4k.py"
    wrapper.write_text(W4K_SRC)
    if not (cc0 / "hdris").is_dir(): run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r4k")
    w4 = Path("/opt/ml/input/data/w4assets/wave4_assets_v1.tar.gz")
    if w4.is_file() and not (cc0 / ".w4_ok").exists(): run(f"tar -xzf {w4} -C /tmp/studio_r4k"); (cc0 / ".w4_ok").write_text("1")
    if not hc.is_file(): s3.download_file(BUCKET, "bundles/goyal_hero_master.blend", str(hc))
    try: gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    except Exception: gpus = []
    n_gpus = max(1, len(gpus))
    eps = json.loads(s3.get_object(Bucket=BUCKET, Key=manifest_key)["Body"].read().decode())
    print(f"[CLOUD BATCH START] shard={sidx}/{nsh} GPUs={n_gpus} eps={len(eps)} tag={tag} {samples}spp", flush=True)
    for pass_i in range(2):
        for rec in eps:
            try: process_episode(s3, work, cc0, hc, wrapper, n_gpus, sidx, nsh, tag, samples, rec)
            except Exception as ex: print(f"[EP ERROR] {rec['slug']} pass={pass_i}: {ex}", flush=True)
        if pass_i == 0 and any(not s3_exists(s3, f"renders/{r['slug']}/{r['slug']}_{tag}_4k_60fps.mp4") for r in eps):
            time.sleep(20)
    print(f"[CLOUD BATCH COMPLETE] shard={sidx}/{nsh} exiting ($0 idle).", flush=True)

if __name__ == "__main__": main()
'''


def main() -> int:
    ap = argparse.ArgumentParser(description="Launch 4 Cloud-Autonomous AWS 4K60 Shards for all pending S3-12..S3-31 episodes")
    ap.add_argument("--tag", default="v7_cinema"); ap.add_argument("--samples", type=int, default=14)
    ap.add_argument("--shards", type=int, default=4); ap.add_argument("--max-sec", type=int, default=172800)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--stop-existing", action="store_true")
    ap.add_argument("--skip-pack", action="store_true")
    a = ap.parse_args()
    compile(CLOUD_BATCH_PY, "<CLOUD_BATCH_PY>", "exec")
    m = re.search(r'W4K_SRC = """(.*?)"""', CLOUD_BATCH_PY, re.S)
    assert m, "W4K_SRC missing"; compile(m.group(1), "<W4K_SRC>", "exec")
    s3, sm = boto3.client("s3", region_name=REGION), boto3.client("sagemaker", region_name=REGION)
    pending = []
    for slug, builder, total in EPISODES:
        try: s3.head_object(Bucket=BUCKET, Key=f"renders/{slug}/{slug}_{a.tag}_4k_60fps.mp4")
        except Exception: pending.append({"slug": slug, "builder": builder, "total": total})
    print(f"[CLOUD BATCH] {len(pending)}/{len(EPISODES)} pending episodes for {a.tag} @ {a.samples}spp ({a.shards} shards, max_sec={a.max_sec})")
    for i, r in enumerate(pending, 1): print(f"  {i:02d}. {r['slug']:36s} ({r['builder']}, {r['total']}f)")
    if a.dry_run or not pending: return 0
    if a.stop_existing:
        for st in ("InProgress",):
            for j in sm.list_training_jobs(StatusEquals=st, MaxResults=20)["TrainingJobSummaries"]:
                if j["TrainingJobName"].startswith(("t4k-", "b4k-")):
                    print(f"[STOP OLD] {j['TrainingJobName']}", flush=True)
                    try: sm.stop_training_job(TrainingJobName=j["TrainingJobName"])
                    except Exception: pass
        for _ in range(30):
            rem = [j["TrainingJobName"] for st in ("InProgress", "Stopping") for j in sm.list_training_jobs(StatusEquals=st, MaxResults=20)["TrainingJobSummaries"]]
            if not rem: break
            time.sleep(5)
    if not a.skip_pack:
        print(f"[PACK] Packing {len(pending)} episode bundles to S3 in parallel...", flush=True)
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(lambda r: SM4K.pack_4k_code(r["slug"], a.tag), pending))
    mkey = f"bundles/cloud_batch_4k_{a.tag}_{int(time.time())}.json"
    s3.put_object(Bucket=BUCKET, Key=mkey, Body=json.dumps(pending, indent=2).encode())
    train_uri = _upload_train_script(CLOUD_BATCH_PY, f"sm-code/b4k_cloud_batch_{a.tag}.tar.gz")
    ch = lambda n, u: {"ChannelName": n, "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": u, "S3DataDistributionType": "FullyReplicated"}}}
    safe_tag = re.sub(r"[^a-zA-Z0-9-]", "-", a.tag)[:8].strip("-")
    used, launched = set(), 0
    for sid in range(a.shards):
        for it in [t for t in INSTANCE_POOL if t not in used] + INSTANCE_POOL:
            jname = re.sub(r"-+", "-", f"b4k-all-{safe_tag}-s{sid}-{int(time.time()) % 1000000}")[:63].strip("-")
            try:
                sm.create_training_job(
                    TrainingJobName=jname, RoleArn=ROLE, AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
                    InputDataConfig=[ch("assets", STATIC_ASSETS_URI), ch("w4assets", SM4K.W4_ASSETS_URI)],
                    OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/cloud_batch_4k/{jname}/"},
                    ResourceConfig={"InstanceType": it, "InstanceCount": 1, "VolumeSizeInGB": 200},
                    StoppingCondition={"MaxRuntimeInSeconds": int(a.max_sec)},
                    HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": train_uri,
                                     "tag": a.tag, "samples": str(a.samples), "shard_idx": str(sid),
                                     "num_shards": str(a.shards), "manifest_key": mkey},
                )
                used.add(it); launched += 1
                print(f"[CLOUD BATCH LAUNCHED] shard {sid}/{a.shards} -> {jname} ({it}, KeepAlive=0, 48h autonomous)", flush=True); break
            except Exception as ex: print(f"[WARN] shard {sid} {it}: {str(ex)[:160]}", flush=True)
    if launched < a.shards: raise SystemExit(f"Only {launched}/{a.shards} cloud shards launched!")
    return 0


if __name__ == "__main__": raise SystemExit(main())
