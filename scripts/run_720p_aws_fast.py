#!/usr/bin/env python3
"""Fast N-Shard Multi-GPU AWS SageMaker 720p Renderer + CloudFront Deploy (<= 350 lines).
Usage: python3 scripts/run_720p_aws_fast.py <slug> <builder> <tag> [--shards 4] [--resume-stitch] [--fps 30] [--samples 36] [--total-src 1230] [--region ap-southeast-2]
"""
from __future__ import annotations
import argparse, importlib.util, os, re, shutil, subprocess, sys, tarfile, time, urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

REPO = Path(__file__).resolve().parents[1]
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")
ROLE = "arn:aws:iam::444127970371:role/service-role/AmazonSageMaker-ExecutionRole-20261209T184857"
IMAGE = "444127970371.dkr.ecr.ap-southeast-2.amazonaws.com/studio-blender53-gpu:latest"
STATIC_ASSETS_URI, W4_ASSETS_URI = f"s3://{BUCKET}/bundles/static_assets_v1.tar.gz", f"s3://{BUCKET}/bundles/wave4_assets_v1.tar.gz"
CDN_BASE = "https://d3o5oj0m014z9c.cloudfront.net"
FAST_POOL = [x.strip() for x in os.environ.get("FAST_POOL_CSV", "").split(",") if x.strip()] or ["ml.g6.16xlarge", "ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g6.2xlarge", "ml.g6.12xlarge", "ml.g5.4xlarge", "ml.g5.8xlarge", "ml.g5.16xlarge", "ml.g5.2xlarge"]
LEGACY_ASSETS = {"shooter_mpfb.blend", "v24_vault_assets.blend", "v25_noir_assets.blend", "studio_flood_light.glb", "high_speed_camera.glb", "optical_bench_tripod.glb", "v27_props.blend"}

SHARD_TRAIN_PY = r'''import json, os, subprocess, tarfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

def run(cmd, env=None): return subprocess.run(cmd, shell=True, env=env, check=True)

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp["tag"]
    sid, n_shards = int(hp["shard_id"]), int(hp["num_shards"])
    samples, scale = int(hp["samples"]), int(hp["scale"])
    total_src, total_out = int(hp["total_src"]), int(hp["total_out"])
    bucket, region = hp["bucket"], hp["region"]
    work = Path("/tmp/studio_r720_fast"); work.mkdir(parents=True, exist_ok=True)
    cc0, repo, w4 = work / "studio_cc0_cache", work / "repo", Path("/opt/ml/input/data/w4assets/wave4_assets_v1.tar.gz")
    if not (cc0 / "hdris").is_dir(): run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r720_fast")
    if w4.is_file() and not (cc0 / ".w4_ok").exists(): run(f"tar -xzf {w4} -C /tmp/studio_r720_fast"); (cc0 / ".w4_ok").write_text("1")
    if repo.exists(): run("rm -rf /tmp/studio_r720_fast/repo")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_r720_fast")
    hdst, hc = repo / "assets" / "goyal_hero_master.blend", work / "goyal_hero_master.blend"
    if not hdst.is_file():
        if not hc.is_file():
            try: boto3.client("s3", region_name=region).download_file(bucket, "bundles/goyal_hero_master.blend", str(hc))
            except Exception: pass
        if hc.is_file(): hdst.parent.mkdir(parents=True, exist_ok=True); hdst.symlink_to(hc)
    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    n_gpus = max(1, len(gpus)); n_workers = n_gpus  # 1 worker/GPU prevents 24GB L4 VRAM OOM on V5 hair/volume
    src_frames = [min(total_src, max(1, int(round(1 + i * ((total_src - 1.0) / max(1, total_out - 1)))))) for i in range(total_out)]
    fs = sorted(set(src_frames))[sid::n_shards]
    print(f"[SHARD {sid}/{n_shards}] {slug} {len(fs)}f @ {samples}spp native720 on {n_gpus} GPU(s) ({n_workers} OPTIX)", flush=True)
    fdir = work / "frames"; fdir.mkdir(parents=True, exist_ok=True)
    wpy = work / "w720.py"
    wpy.write_text("""import importlib, sys
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, fcsv, out, samples, scale = Path(a[0]), a[1], a[2], a[3], Path(a[4]), int(a[5]), int(a[6])
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=scale, use_8bit=True)
sc = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
import studio_v4_cinema as V4CIN
V4CIN.apply_cycles53_optix_lock(sc, spp=samples, native_720=True)
sc.render.image_settings.compression = 1
if (cg := getattr(sc, "compositing_node_group", None)) is not None:
    bpx = float(max(24, round(0.24 * sc.render.resolution_x * sc.render.resolution_percentage / 100.0)))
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
for f in [int(x) for x in fcsv.split(",") if x]:
    p = out / f"src_{f:04d}.png"
    if not p.exists(): sc.frame_set(f); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
""")
    def run_w(wi):
        part = fs[wi::n_workers]
        if not part: return
        env = os.environ.copy(); env["CUDA_VISIBLE_DEVICES"] = str(wi % n_gpus); env["STUDIO_CC0_CACHE"] = str(cc0)
        cmd = f"/opt/blender/blender --background --factory-startup --python-exit-code 1 --python {wpy} -- {repo} {slug} {bmod} {','.join(map(str, part))} {fdir} {samples} {scale}"
        for att in range(2):
            if subprocess.run(cmd, shell=True, env=env).returncode == 0: return
            print(f"[SHARD {sid} W{wi}] retry {att + 1}", flush=True)
        run(cmd, env=env)
    with ThreadPoolExecutor(max_workers=n_workers) as ex: list(ex.map(run_w, range(n_workers)))
    tar_p = work / f"shard_{sid}.tar"
    with tarfile.open(tar_p, "w") as tf:
        for p in sorted(fdir.glob("src_*.png")): tf.add(p, arcname=p.name)
    key = f"renders_shards/{slug}/{tag}/shard_{sid}.tar"
    boto3.client("s3", region_name=region).upload_file(str(tar_p), bucket, key)
    print(f"[SHARD {sid} DONE] {len(fs)}f in {time.time() - t0:.1f}s -> s3://{bucket}/{key}", flush=True)

if __name__ == "__main__": main()
'''


def inspect_episode(slug: str, builder: str) -> tuple[int, int, str]:
    ep_src = REPO / "episodes" / slug / "src"
    seen: set[Path] = set()
    q: deque[Path] = deque([ep_src / f"{builder}.py"] if (ep_src / f"{builder}.py").exists() else [])
    while q:
        cur = q.popleft()
        if cur in seen or not cur.exists(): continue
        seen.add(cur)
        for m in re.findall(r"(?:from|import)\s+([A-Za-z_][A-Za-z0-9_]*)", cur.read_text(encoding="utf-8", errors="ignore")):
            cand = ep_src / f"{m}.py"
            if cand.exists() and cand not in seen: q.append(cand)
    contracts = [p for p in sorted(seen) if "contract" in p.stem and "_cam_" not in p.stem]
    if not contracts:
        all_c = [p for p in sorted(ep_src.glob("*contract*.py")) if "_cam_" not in p.stem]
        ver = re.search(r"v\d+", builder)
        contracts = [p for p in all_c if ver and ver.group(0) in p.stem] or all_c
    if not contracts: raise FileNotFoundError(f"No *contract*.py found in {ep_src}")
    cpath = contracts[0]; seen.add(cpath)
    if str(REPO / "src") not in sys.path: sys.path.insert(0, str(REPO / "src"))
    if str(ep_src) not in sys.path: sys.path.insert(0, str(ep_src))
    spec = importlib.util.spec_from_file_location("ep_contract", cpath)
    assert spec and spec.loader
    cmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(cmod)
    active_txt = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in seen)
    return int(getattr(cmod, "TOTAL_FRAMES", 1230)), int(getattr(cmod, "FPS", 60)), active_txt


def pack_slim_code(slug: str, tag: str, active_txt: str, s3) -> tuple[str, str]:
    t0, skip_legacy = time.time(), {n for n in LEGACY_ASSETS if n not in active_txt}
    if (hero := REPO / "assets" / "goyal_hero_master.blend").is_file():
        try: need = s3.head_object(Bucket=BUCKET, Key="bundles/goyal_hero_master.blend")["ContentLength"] != hero.stat().st_size
        except ClientError: need = True
        if need: s3.upload_file(str(hero), BUCKET, "bundles/goyal_hero_master.blend")
    def filt(ti: tarfile.TarInfo) -> tarfile.TarInfo | None:
        parts, name = Path(ti.name).parts, Path(ti.name).name
        if any(x in parts for x in ("__pycache__", ".git", "frames")) or name.endswith(("_stem.wav", ".blend1")) or name == ".DS_Store": return None
        if "audio" in parts and name.endswith((".wav", ".ogg", ".mp3")): return None
        if name.endswith(".blend") and "episodes/" in ti.name and "/assets/" not in ti.name: return None
        return None if name in skip_legacy else ti
    tgz = Path(f"/tmp/code_fast_{slug}_{tag}.tar.gz")
    with tarfile.open(tgz, "w:gz", compresslevel=3, dereference=True) as tf:
        tf.add(REPO / "src", arcname="repo/src", filter=filt)
        for ab in sorted((REPO / "assets").glob("*.blend")) + sorted((REPO / "assets").glob("*.json")):
            if ab.stat().st_size < 20_000_000: tf.add(ab, arcname=f"repo/assets/{ab.name}")
        if (REPO / "assets" / "v4_decals").is_dir(): tf.add(REPO / "assets" / "v4_decals", arcname="repo/assets/v4_decals", filter=filt)
        ep = REPO / "episodes" / slug
        for sub in ("src", "audio/output", "assets"):
            if (ep / sub).exists(): tf.add(ep / sub, arcname=f"repo/episodes/{slug}/{sub}", filter=filt)
        bundled_studio = sorted(m.name for m in tf.getmembers() if m.name.startswith("repo/src/studio_") and m.name.endswith(".py"))
    expected_studio = sorted(f"repo/src/{p.name}" for p in (REPO / "src").glob("studio_*.py"))
    if bundled_studio != expected_studio: raise RuntimeError(f"Tarball missing studio_*.py modules: {set(expected_studio) - set(bundled_studio)}")
    ckey, skey = f"bundles/code_{slug}_{tag}/code_bundle.tar.gz", f"sm-code/r720_fast_{slug}_{tag}.tar.gz"
    s3.upload_file(str(tgz), BUCKET, ckey)
    print(f"[SLIM PACK] {tgz.stat().st_size/1e6:.2f} MB in {time.time()-t0:.1f}s ({len(bundled_studio)} studio_*.py, skipped {len(skip_legacy)} legacy)", flush=True)
    train_tgz, tmp_py = Path(f"/tmp/train_fast_{os.getpid()}.tar.gz"), Path(f"/tmp/train_fast_{os.getpid()}.py")
    tmp_py.write_text(SHARD_TRAIN_PY, encoding="utf-8")
    with tarfile.open(train_tgz, "w:gz") as tf: tf.add(tmp_py, arcname="train.py")
    s3.upload_file(str(train_tgz), BUCKET, skey)
    return f"s3://{BUCKET}/{ckey}", f"s3://{BUCKET}/{skey}"


def launch_shard(sm, sid: int, n_shards: int, itype: str, attempt: int, cfg: dict) -> str:
    jname = re.sub(r"[^a-zA-Z0-9-]", "-", f"f720-{cfg['slug'][:14]}-s{sid}a{attempt}-{int(time.time()) % 100000}")[:63].strip("-")
    ch = lambda n, u: {"ChannelName": n, "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": u, "S3DataDistributionType": "FullyReplicated"}}}
    sm.create_training_job(
        TrainingJobName=jname, RoleArn=ROLE, AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        InputDataConfig=[ch("assets", STATIC_ASSETS_URI), ch("w4assets", W4_ASSETS_URI), ch("code", cfg["code_uri"])],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/fast_r720/{jname}/"},
        ResourceConfig={"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 60}, StoppingCondition={"MaxRuntimeInSeconds": 3600},
        HyperParameters={
            "sagemaker_program": "train.py", "sagemaker_submit_directory": cfg["train_uri"],
            "slug": cfg["slug"], "builder": cfg["builder"], "tag": cfg["tag"], "shard_id": str(sid), "num_shards": str(n_shards),
            "samples": str(cfg["samples"]), "scale": "100", "total_src": str(cfg["total_src"]), "total_out": str(cfg["total_out"]),
            "bucket": BUCKET, "region": cfg["region"],
        },
    )
    print(f"[LAUNCH] shard {sid}/{n_shards} -> {jname} ({itype}, KeepAlive=0)", flush=True)
    return jname


def run_sharded_jobs(sm, n_shards: int, cfg: dict) -> None:
    shards: dict[int, dict] = {}
    proven_free: list[str] = []

    def pick_type(exclude: set[str], active: set[str]) -> str | None:
        return next((t for t in proven_free if t not in active), None) or next((t for t in FAST_POOL if t not in active and t not in exclude), None) or next((t for t in FAST_POOL if t not in active), None)

    def try_launch(sid: int, preferred: list[str], attempt: int) -> tuple[str | None, str | None]:
        for it in dict.fromkeys(preferred):
            try: return launch_shard(sm, sid, n_shards, it, attempt, cfg), it
            except ClientError as e:
                print(f"[WARN] shard {sid} {it} rejected: {e.response['Error']['Code']}", flush=True)
        return None, None

    for j in sm.list_training_jobs(MaxResults=min(100, max(20, n_shards * 4)), SortBy="CreationTime", SortOrder="Descending")["TrainingJobSummaries"]:
        if j["TrainingJobStatus"] not in ("InProgress", "Stopping"): continue
        d = sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
        hp = d.get("HyperParameters", {})
        if hp.get("slug") == cfg["slug"] and hp.get("tag") == cfg["tag"] and int(hp.get("num_shards", n_shards)) == n_shards:
            sid = int(hp.get("shard_id", -1))
            if 0 <= sid < n_shards and sid not in shards:
                it = d["ResourceConfig"]["InstanceType"]
                shards[sid] = {"job": j["TrainingJobName"], "itype": it, "t0": time.time(), "done": False, "att": 0, "tried": {it}, "stopping": j["TrainingJobStatus"] == "Stopping"}
                print(f"[ADOPT] shard {sid}/{n_shards} -> {j['TrainingJobName']} ({it}, {j['TrainingJobStatus']}/{d.get('SecondaryStatus','')})", flush=True)

    for sid in range(n_shards):
        if sid in shards: continue
        active = {s["itype"] for s in shards.values() if s.get("itype")}
        off = sid % len(FAST_POOL)
        order = [t for t in FAST_POOL[off:] + FAST_POOL[:off] if t not in active] + FAST_POOL
        job, it = try_launch(sid, order, 0)
        shards[sid] = {"job": job, "itype": it, "t0": time.time(), "done": False, "att": 0, "tried": ({it} if it else set()), "stopping": False}

    while not all(s["done"] for s in shards.values()):
        time.sleep(8)
        for sid, s in shards.items():
            if s["done"]: continue
            if s["job"] is None:
                active = {v["itype"] for k, v in shards.items() if k != sid and not v["done"] and v.get("itype")}
                nxt = pick_type(s["tried"], active) or FAST_POOL[0]
                job, it = try_launch(sid, [nxt] + [t for t in FAST_POOL if t != nxt], s["att"])
                if job: s["job"], s["itype"], s["t0"], s["stopping"] = job, it, time.time(), False; s["tried"].add(it)
                continue
            d = sm.describe_training_job(TrainingJobName=s["job"])
            st, sec = d["TrainingJobStatus"], d.get("SecondaryStatus", "")
            if st == "Completed":
                s["done"] = True
                if s["itype"] not in proven_free: proven_free.insert(0, s["itype"])
                print(f"[DONE] shard {sid} ({s['itype']}) in {time.time() - s['t0']:.1f}s", flush=True)
            elif st in ("Failed", "Stopped"):
                if st == "Failed" and s["att"] >= 5: raise SystemExit(f"Shard {sid} failed ({s['job']}): {d.get('FailureReason')}")
                s["att"] += 1; s["job"], s["itype"], s["stopping"] = None, None, False
                active = {v["itype"] for k, v in shards.items() if k != sid and not v["done"] and v.get("itype")}
                nxt = pick_type(s["tried"], active) or FAST_POOL[0]
                job, it = try_launch(sid, [nxt] + [t for t in FAST_POOL if t != nxt], s["att"])
                if job: s["job"], s["itype"], s["t0"] = job, it, time.time(); s["tried"].add(it)
            elif st == "InProgress" and not s["stopping"] and sec in ("Starting", "Pending", "") and (time.time() - s["t0"]) > 210.0:
                if s["att"] < 6:
                    print(f"[FAILOVER >210s] shard {sid} stuck {sec} on {s['itype']} -> stopping to free slot", flush=True)
                    try: sm.stop_training_job(TrainingJobName=s["job"]); s["stopping"] = True
                    except ClientError: pass


def wait_for_s3_shards(s3, sm, slug: str, tag: str, req_shards: int | None, timeout_s: int = 1800) -> list[str]:
    prefix = f"renders_shards/{slug}/{tag}/"
    pat, job_pfx, t0 = re.compile(rf"^{re.escape(prefix)}shard_(\d+)\.tar$"), re.sub(r"[^a-zA-Z0-9-]", "-", f"f720-{slug[:14]}-"), time.time()
    while True:
        found = {int(m.group(1)): o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix).get("Contents", []) if o.get("Size", 0) > 0 and (m := pat.match(o["Key"]))}
        if req_shards is not None and all(i in found for i in range(req_shards)):
            print(f"[RESUME S3] Verified {req_shards}/{req_shards} shards in s3://{BUCKET}/{prefix}", flush=True)
            return [found[i] for i in range(req_shards)]
        active, sm_n = [], None
        for j in sm.list_training_jobs(MaxResults=40, SortBy="CreationTime", SortOrder="Descending")["TrainingJobSummaries"]:
            st = j["TrainingJobStatus"]
            if st not in ("InProgress", "Stopping") and not j["TrainingJobName"].startswith(job_pfx): continue
            hp = sm.describe_training_job(TrainingJobName=j["TrainingJobName"]).get("HyperParameters", {})
            if hp.get("slug") == slug and hp.get("tag") == tag:
                if sm_n is None and hp.get("num_shards"): sm_n = int(hp["num_shards"])
                if st in ("InProgress", "Stopping"): active.append(j["TrainingJobName"])
        target = req_shards or sm_n or (len(found) if found and set(found) == set(range(len(found))) else 6)
        if target > 0 and all(i in found for i in range(target)):
            print(f"[RESUME S3] Verified {target}/{target} shards in s3://{BUCKET}/{prefix}", flush=True)
            return [found[i] for i in range(target)]
        if not active:
            missing = [i for i in range(target) if i not in found]
            raise RuntimeError(f"Resume-stitch aborted: missing S3 shards {missing} (found {sorted(found)}) and no active AWS jobs for {slug}/{tag}")
        if (time.time() - t0) > timeout_s: raise RuntimeError(f"Resume-stitch timeout after {timeout_s}s: found {sorted(found)}/{target}")
        print(f"[RESUME WAIT] {len(found)}/{target} shards on S3, {len(active)} AWS job(s) active ({int(time.time() - t0)}s)", flush=True)
        time.sleep(10)


def stitch_and_deploy(s3, slug: str, tag: str, total_src: int, total_out: int, fps_out: int, shard_keys: list[str], audio_name: str = "master_audio.wav", subs_name: str = "subtitles.ass") -> None:
    work = Path(f"/tmp/r720_fast_{slug}_{tag}"); shutil.rmtree(work, ignore_errors=True)
    fdir, seq_dir = work / "frames", work / "seq"; fdir.mkdir(parents=True); seq_dir.mkdir(parents=True)

    def dl_extract(item: tuple[int, str]) -> None:
        idx, key = item
        tp, sdir = work / f"shard_{idx}.tar", fdir / f"s{idx}"; sdir.mkdir(parents=True, exist_ok=True)
        s3.download_file(BUCKET, key, str(tp))
        with tarfile.open(tp, "r") as tf: tf.extractall(sdir)
        tp.unlink(missing_ok=True)

    with ThreadPoolExecutor(max_workers=max(1, min(16, len(shard_keys)))) as ex: list(ex.map(dl_extract, enumerate(shard_keys)))
    pngs = sorted([p for p in fdir.rglob("*.png") if re.search(r"(\d+)", p.stem)], key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    if not pngs: raise RuntimeError(f"No PNG frames extracted from {len(shard_keys)} shard(s)")
    by_num = {int(re.search(r"(\d+)", p.stem).group(1)): p for p in pngs}
    src_frames = [min(total_src, max(1, int(round(1 + i * ((total_src - 1.0) / max(1, total_out - 1)))))) for i in range(total_out)]
    missing = [f for f in sorted(set(src_frames)) if f not in by_num]
    if missing and len(pngs) != total_out: raise RuntimeError(f"Missing {len(missing)} rendered frames: {missing[:10]} (extracted {len(pngs)} PNGs)")
    ordered = pngs if missing else [by_num[f] for f in src_frames]
    for idx, src_p in enumerate(ordered, 1):
        dst_p = seq_dir / f"f_{idx:05d}.png"
        try: os.link(src_p, dst_p)
        except OSError: shutil.copy2(src_p, dst_p)
    ep = REPO / "episodes" / slug
    audio, ass = ep / "audio" / "output" / audio_name, ep / "subtitles" / subs_name
    if not audio.exists(): raise FileNotFoundError(f"Missing audio: {audio}")
    vf_args = ["-vf", f"ass={ass}:fontsdir={ep / 'subtitles' / 'fonts'}"] if ass.exists() else []
    out_mp4 = work / f"{slug}_{tag}_720p_{fps_out}fps.mp4"
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps_out), "-i", str(seq_dir / "f_%05d.png"), "-i", str(audio), *vf_args,
                    "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out_mp4)], check=True)
    s3_key = f"renders/{slug}/{out_mp4.name}"
    s3.upload_file(str(out_mp4), BUCKET, s3_key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
    cdn_url, status = f"{CDN_BASE}/{slug}/{out_mp4.name}", 0
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(cdn_url, headers={"Range": "bytes=0-1023"}), timeout=15) as r: status = r.status
            if status in (200, 206): break
        except Exception: time.sleep(2)
    if status not in (200, 206): raise RuntimeError(f"CloudFront HTTP {status} for {cdn_url}")
    size_mb = out_mp4.stat().st_size / 1e6
    shutil.rmtree(work, ignore_errors=True)
    print(f"MP4_KEY={s3_key}\nSIZE_MB={size_mb:.2f}\nHTTP_STATUS={status}\nCDN_URL={cdn_url}", flush=True)


def main() -> None:
    t0 = time.time()
    ap = argparse.ArgumentParser(description="Fast N-Shard Multi-GPU AWS 720p Renderer")
    ap.add_argument("slug"); ap.add_argument("builder"); ap.add_argument("tag")
    ap.add_argument("--shards", type=int, default=4, help="Parallel AWS GPU shards (default: 6)")
    ap.add_argument("--resume-stitch", action="store_true", help="Skip AWS launch; wait/verify S3 shards and stitch+deploy")
    ap.add_argument("--fps", type=int, default=30); ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--total-src", type=int, default=0); ap.add_argument("--region", default="ap-southeast-2")
    ap.add_argument("--audio", default="master_audio.wav"); ap.add_argument("--subs", default="subtitles.ass")
    args = ap.parse_args()
    n_shards, user_set_shards = max(1, args.shards), any(a == "--shards" or a.startswith("--shards=") for a in sys.argv[1:])
    auto_src, fps_src, active_txt = inspect_episode(args.slug, args.builder)
    total_src = args.total_src if args.total_src > 0 else auto_src
    total_out = max(2, int(round(total_src * args.fps / fps_src)))
    print(f"[FAST 720p] {args.slug} ({args.builder}) {total_src}f@{fps_src} -> {total_out}f@{args.fps}fps ({args.samples}spp, {'RESUME-STITCH' if args.resume_stitch else f'{n_shards} shards'})", flush=True)
    s3, sm = boto3.client("s3", region_name=args.region), boto3.client("sagemaker", region_name=args.region)
    if args.resume_stitch:
        shard_keys = wait_for_s3_shards(s3, sm, args.slug, args.tag, n_shards if user_set_shards else None)
    else:
        code_uri, train_uri = pack_slim_code(args.slug, args.tag, active_txt, s3)
        cfg = {"slug": args.slug, "builder": args.builder, "tag": args.tag, "samples": args.samples,
               "total_src": total_src, "total_out": total_out, "region": args.region, "code_uri": code_uri, "train_uri": train_uri}
        run_sharded_jobs(sm, n_shards, cfg)
        shard_keys = [f"renders_shards/{args.slug}/{args.tag}/shard_{sid}.tar" for sid in range(n_shards)]
    stitch_and_deploy(s3, args.slug, args.tag, total_src, total_out, args.fps, shard_keys, args.audio, args.subs)
    print(f"[FAST 720p COMPLETE] total={time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__": main()
