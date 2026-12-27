#!/usr/bin/env python3
"""sm_turbo_runner.py — Split-Channel Multi-GPU AWS SageMaker QA & 720p24/4K Runner (<= 280 lines).

Speed Architecture:
1. Static CC0/HRA assets live ONCE on S3 (`bundles/static_assets_v1.tar.gz`) — zero 440 MB re-uploads!
2. Per-run code bundle (`code_<tag>.tar.gz`) is ~300 KB -> packs & uploads in < 1.0 second!
3. Multi-GPU OPTIX sharding (`ml.g6.12xlarge` 4x L4 = 8 workers, `ml.g5.12xlarge` 4x A10G = 8 workers).
4. Optional Warm Pool (`--keep-alive 900`) on QA loops -> ~15s boot on re-QA (0 on final renders = $0 idle).
"""
from __future__ import annotations

import argparse
import json
import shutil
import tarfile
import time
from pathlib import Path

import boto3

REGION = "ap-southeast-2"
BUCKET = "sagemaker-ap-southeast-2-444127970371"
ROLE = "arn:aws:iam::444127970371:role/service-role/AmazonSageMaker-ExecutionRole-20261209T184857"
IMAGE = "444127970371.dkr.ecr.ap-southeast-2.amazonaws.com/studio-blender53-gpu:latest"
STATIC_ASSETS_URI = f"s3://{BUCKET}/bundles/static_assets_v1.tar.gz"
REPO = Path(__file__).resolve().parents[1]
FAST_GPU_POOL = ("ml.g6.12xlarge", "ml.g5.12xlarge", "ml.g6.8xlarge", "ml.g5.8xlarge")

QA_TRAIN_PY = r'''import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, env=env, check=True)

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    specs = json.loads(hp["specs_json"])
    tag, samples, scale = hp.get("tag", "v4"), int(hp.get("samples", "20")), int(hp.get("scale", "100"))

    work = Path("/tmp/studio_qa")
    work.mkdir(parents=True, exist_ok=True)
    # Reuse unpacked static assets across Warm Pool invocations!
    cc0_cache = work / "studio_cc0_cache"
    if not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_qa")
    repo = work / "repo"
    if repo.exists():
        run("rm -rf /tmp/studio_qa/repo")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_qa")

    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    n_gpus = max(1, len(gpus))
    print(f"[TURBO QA] {n_gpus} GPU(s): {gpus}", flush=True)

    wrapper = work / "qa_worker.py"
    wrapper.write_text("""import importlib, os, sys, time
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, frames_csv, out_dir = Path(args[0]), args[1], args[2], args[3], Path(args[4])
samples, scale = int(args[5]), int(args[6])
sys.path.insert(0, str(repo / "src"))
sys.path.insert(0, str(repo / "episodes" / slug / "src"))
mod = importlib.import_module(bmod)
built = mod.build_scene(samples=samples, scale_pct=scale, use_8bit=True)
scene = built["scene"]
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
            for d in prefs.devices: d.use = (d.type == bt)
            break
    except Exception:
        pass
out_dir.mkdir(parents=True, exist_ok=True)
for f in [int(x) for x in frames_csv.split(",") if x]:
    scene.frame_set(f)
    scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
""")

    tasks = []
    # Split each episode into 2 halves across multi-GPU workers for maximum 4x L4 utilization!
    for sp in specs:
        fs = sp["frames"]
        mid = max(1, len(fs) // 2)
        for chunk in (fs[:mid], fs[mid:]):
            if chunk:
                tasks.append((sp["slug"], sp["builder"], chunk))

    def run_task(item):
        idx, (slug, bmod, fs) = item
        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = str(idx % n_gpus)
        env["STUDIO_CC0_CACHE"] = str(cc0_cache)
        out_dir = work / "out" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        run(f"/opt/blender/blender --background --factory-startup --python {wrapper} -- {repo} {slug} {bmod} {','.join(map(str, fs))} {out_dir} {samples} {scale}", env=env)

    with ThreadPoolExecutor(max_workers=min(len(tasks), n_gpus * 2)) as ex:
        list(ex.map(run_task, enumerate(tasks)))

    s3 = boto3.client("s3", region_name="ap-southeast-2")
    bucket = "sagemaker-ap-southeast-2-444127970371"
    for sp in specs:
        slug, out_dir, ep = sp["slug"], work / "out" / sp["slug"], repo / "episodes" / sp["slug"]
        for f in sp.get("sub_frames", sp["frames"][1:2] + sp["frames"][5:6]):
            run(f'ffmpeg -y -v error -loop 1 -i {out_dir}/frame_{f:04d}.png -t 15.0 -vf "ass={ep}/subtitles/subtitles.ass:fontsdir={ep}/subtitles/fonts" -ss {f/60.0:.3f} -frames:v 1 {out_dir}/sub_frame_{f:04d}.png')
        for p in sorted(out_dir.glob("*.png")):
            s3.upload_file(str(p), bucket, f"qa/{slug}/{tag}/{p.name}")
        print(f"[QA UPLOADED] {slug}/{tag}: {len(list(out_dir.glob('*.png')))} PNGs", flush=True)
    print(f"[TURBO QA DONE] {time.time()-t0:.1f}s", flush=True)

if __name__ == "__main__":
    main()
'''

RENDER_720P_PY = r'''import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, env=env, check=True)

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp.get("tag", "v4")
    samples, scale, total_out = int(hp.get("samples", "14")), int(hp.get("scale", "67")), int(hp.get("total_out", "384"))
    total_src, fps_out = int(hp.get("total_src", "960")), int(hp.get("fps_out", "24"))

    work = Path("/tmp/studio_r720")
    work.mkdir(parents=True, exist_ok=True)
    cc0_cache = work / "studio_cc0_cache"
    if not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r720")
    repo = work / "repo"
    if repo.exists():
        run("rm -rf /tmp/studio_r720/repo")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_r720")

    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    n_gpus = max(1, len(gpus))
    n_workers = n_gpus * 2
    print(f"[TURBO 720p{fps_out}] {slug} on {n_gpus} GPU(s) ({n_workers} OPTIX workers, {total_src}f -> {total_out}f)", flush=True)

    src_frames = [min(total_src, max(1, int(round(1 + i * ((total_src - 1.0) / (total_out - 1)))))) for i in range(total_out)]
    frames_dir = work / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    wrapper = work / "r_worker.py"
    wrapper.write_text("""import importlib, sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, frames_csv, out_dir = Path(args[0]), args[1], args[2], args[3], Path(args[4])
samples, scale = int(args[5]), int(args[6])
sys.path.insert(0, str(repo / "src"))
sys.path.insert(0, str(repo / "episodes" / slug / "src"))
mod = importlib.import_module(bmod)
built = mod.build_scene(samples=samples, scale_pct=scale, use_8bit=True)
scene = built["scene"]
scene.render.engine, scene.cycles.device = "CYCLES", "GPU"
scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(scene.cycles, "denoising_use_gpu"):
    scene.cycles.denoising_use_gpu = True
scene.cycles.adaptive_threshold = 0.030
scene.render.image_settings.compression = 1
prefs = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = bt
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == bt]
        if devs:
            for d in prefs.devices: d.use = (d.type == bt)
            break
    except Exception:
        pass
for f in [int(x) for x in frames_csv.split(",") if x]:
    p = out_dir / f"src_{f:04d}.png"
    if not p.exists():
        scene.frame_set(f)
        scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
""")

    unique_fs = sorted(set(src_frames))
    def run_w(wi):
        shard = unique_fs[wi::n_workers]
        if not shard: return
        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = str(wi % n_gpus)
        env["STUDIO_CC0_CACHE"] = str(cc0_cache)
        run(f"/opt/blender/blender --background --factory-startup --python {wrapper} -- {repo} {slug} {bmod} {','.join(map(str, shard))} {frames_dir} {samples} {scale}", env=env)

    with ThreadPoolExecutor(max_workers=n_workers) as ex:
        list(ex.map(run_w, range(n_workers)))

    seq_dir = work / "seq"
    seq_dir.mkdir(parents=True, exist_ok=True)
    for idx, f in enumerate(src_frames, 1):
        os.link(frames_dir / f"src_{f:04d}.png", seq_dir / f"f_{idx:04d}.png")

    ep = repo / "episodes" / slug
    out_mp4 = Path(f"/opt/ml/model/{slug}_{tag}_720p_{fps_out}fps.mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale=720:1280:flags=lanczos,unsharp=5:5:0.35:5:5:0.0,ass={ep}/subtitles/subtitles.ass:fontsdir={ep}/subtitles/fonts"
    run(f'ffmpeg -y -framerate {fps_out} -i {seq_dir}/f_%04d.png -i {ep}/audio/output/master_audio.wav -vf "{vf}" -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest {out_mp4}')
    s3 = boto3.client("s3", region_name="ap-southeast-2")
    s3_key = f"renders/{slug}/{slug}_{tag}_720p_{fps_out}fps.mp4"
    s3.upload_file(str(out_mp4), "sagemaker-ap-southeast-2-444127970371", s3_key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
    print(f"[TURBO DONE 720p{fps_out} {slug}] {time.time()-t0:.1f}s -> https://d3o5oj0m014z9c.cloudfront.net/{slug}/{slug}_{tag}_720p_{fps_out}fps.mp4", flush=True)

if __name__ == "__main__":
    main()
'''


def _code_filter(ti: tarfile.TarInfo) -> tarfile.TarInfo | None:
    parts = Path(ti.name).parts
    if "__pycache__" in parts or ".git" in parts or "frames" in parts:
        return None
    if ti.name.endswith("_stem.wav") or (ti.name.endswith(".blend") and "episodes/" in ti.name and "/assets/" not in ti.name):
        return None
    return ti


def pack_code_only(code_tag: str, slugs: list[str]) -> str:
    t0 = time.time()
    tar_path = Path(f"/tmp/code_{code_tag}.tar.gz")
    with tarfile.open(tar_path, "w:gz", compresslevel=3, dereference=True) as tf:
        tf.add(REPO / "src", arcname="repo/src", filter=_code_filter)
        for ab in sorted((REPO / "assets").glob("*.blend")) + sorted((REPO / "assets").glob("*.json")):
            if ab.stat().st_size < 20_000_000: tf.add(ab, arcname=f"repo/assets/{ab.name}")
        for slug in slugs:
            ep = REPO / "episodes" / slug
            for sub in ("src", "subtitles", "audio/output", "audio/samples", "assets"):
                p = ep / sub
                if p.exists():
                    tf.add(p, arcname=f"repo/episodes/{slug}/{sub}", filter=_code_filter)
    s3 = boto3.client("s3", region_name=REGION)
    s3_key = f"bundles/code_{code_tag}/code_bundle.tar.gz"
    s3.upload_file(str(tar_path), BUCKET, s3_key)
    print(f"[CODE PACK] {tar_path.stat().st_size/1e6:.2f} MB in {time.time()-t0:.1f}s -> s3://{BUCKET}/{s3_key}", flush=True)
    return f"s3://{BUCKET}/{s3_key}"


def _upload_train_script(code_str: str, s3_key: str) -> str:
    import os as _os
    pid = _os.getpid()
    tmp = Path(f"/tmp/sm_turbo_code_{pid}")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    (tmp / "train.py").write_text(code_str, encoding="utf-8")
    tgz = Path(f"/tmp/sm_turbo_sourcedir_{pid}.tar.gz")
    with tarfile.open(tgz, "w:gz") as tf:
        tf.add(tmp / "train.py", arcname="train.py")
    boto3.client("s3", region_name=REGION).upload_file(str(tgz), BUCKET, s3_key)
    return f"s3://{BUCKET}/{s3_key}"


def launch_qa(code_tag: str, specs: list[dict], tag: str, itype: str, samples: int, scale: int, keep_alive: int) -> str:
    sm = boto3.client("sagemaker", region_name=REGION)
    code_uri = _upload_train_script(QA_TRAIN_PY, f"sm-code/qa_turbo_{code_tag}_{tag}.tar.gz")
    jname = f"tqa-{code_tag[:12]}-{tag}-{int(time.time())}".replace("_", "-")[:63]
    res_cfg = {"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 60}
    if keep_alive > 0:
        res_cfg["KeepAlivePeriodInSeconds"] = keep_alive
    sm.create_training_job(
        TrainingJobName=jname,
        AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        RoleArn=ROLE,
        InputDataConfig=[
            {"ChannelName": "assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": STATIC_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "code", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": f"s3://{BUCKET}/bundles/code_{code_tag}/code_bundle.tar.gz", "S3DataDistributionType": "FullyReplicated"}}},
        ],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/turbo_qa/{jname}/"},
        ResourceConfig=res_cfg,
        StoppingCondition={"MaxRuntimeInSeconds": 3600},
        HyperParameters={
            "sagemaker_program": "train.py", "sagemaker_submit_directory": code_uri,
            "specs_json": json.dumps(specs), "tag": tag, "samples": str(samples), "scale": str(scale),
        },
    )
    print(f"[TURBO QA LAUNCHED] {jname} ({itype}, KeepAlive={keep_alive}s)", flush=True)
    return jname


def launch_720p(code_tag: str, slug: str, builder: str, tag: str, itype: str, samples: int, total_src: int = 960, total_out: int = 384, fps_out: int = 24) -> str:
    sm = boto3.client("sagemaker", region_name=REGION)
    code_uri = _upload_train_script(RENDER_720P_PY, f"sm-code/r720_turbo_{slug}_{tag}.tar.gz")
    jname = f"t720-{slug[:16]}-{tag}-{int(time.time())}".replace("_", "-")[:63]
    sm.create_training_job(
        TrainingJobName=jname,
        AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        RoleArn=ROLE,
        InputDataConfig=[
            {"ChannelName": "assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": STATIC_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "code", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": f"s3://{BUCKET}/bundles/code_{code_tag}/code_bundle.tar.gz", "S3DataDistributionType": "FullyReplicated"}}},
        ],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/turbo_r720/{jname}/"},
        ResourceConfig={"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 60},
        StoppingCondition={"MaxRuntimeInSeconds": 5400},
        HyperParameters={
            "sagemaker_program": "train.py", "sagemaker_submit_directory": code_uri,
            "slug": slug, "builder": builder, "tag": tag, "samples": str(samples), "scale": "67",
            "total_src": str(total_src), "total_out": str(total_out), "fps_out": str(fps_out),
        },
    )
    print(f"[TURBO 720p{fps_out} LAUNCHED] {jname} ({itype}, KeepAlive=0, {total_src}f->{total_out}f) -> {slug}", flush=True)
    return jname


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack-code", default=""); ap.add_argument("--slugs", default="")
    ap.add_argument("--launch-qa", default=""); ap.add_argument("--specs-json", default="")
    ap.add_argument("--launch-720p", default=""); ap.add_argument("--builder", default="")
    ap.add_argument("--tag", default="v4"); ap.add_argument("--instance", default="ml.g6.12xlarge")
    ap.add_argument("--samples", type=int, default=20); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--keep-alive", type=int, default=0)
    ap.add_argument("--total-src", type=int, default=960); ap.add_argument("--total-out", type=int, default=384)
    ap.add_argument("--fps-out", type=int, default=24)
    args = ap.parse_args()
    if args.pack_code:
        pack_code_only(args.pack_code, [x for x in args.slugs.split(",") if x])
    if args.launch_qa:
        launch_qa(args.launch_qa, json.loads(args.specs_json), args.tag, args.instance, args.samples, args.scale, args.keep_alive)
    if args.launch_720p:
        launch_720p(args.launch_720p, args.slugs, args.builder, args.tag, args.instance, args.samples, args.total_src, args.total_out, args.fps_out)


if __name__ == "__main__":
    main()
