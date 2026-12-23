"""Native 4K (2160x3840 @ 60fps) renderer for finished episodes — sharded, resumable, S3-incremental.

Reuses sm_turbo_runner.pack_code_only. 1 OPTIX worker per GPU (4K VRAM), frames rendered at scale=200
from the 1080x1920 builders. Every finished PNG is uploaded immediately to
`s3://<bucket>/renders_frames/<slug>/<tag>/f_NNNN.png` (nothing lost on timeout/stop); frames already
in S3 are skipped (resume). When ALL frames exist in S3 the job (any shard, or an `--encode only` job)
downloads them and encodes libx264 CRF15 High@L5.2 + master_audio.wav + burned ASS subs ->
`renders/<slug>/<slug>_<tag>_4k_60fps.mp4`.
Usage (backward compatible):
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> [samples]
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> 12 --frames 1-800 --shard a
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> 12 --frames 801-1545 --shard b --no-pack
  python3 src/sm_turbo_4k.py <slug> <builder> <tag> ml.m5.4xlarge --encode only --no-pack
"""
import argparse, glob, json, time
from pathlib import Path
import boto3
from sm_turbo_runner import BUCKET, IMAGE, REGION, ROLE, STATIC_ASSETS_URI, _upload_train_script, pack_code_only

RENDER_4K_PY = r'''import json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3
BUCKET = "sagemaker-ap-southeast-2-444127970371"

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, env=env, check=True)

def parse_frames(spec, total):
    out = set()
    for tok in (spec or f"1-{total}").split(","):
        tok = tok.strip()
        if "-" in tok:
            a, b = tok.split("-", 1); out.update(range(int(a), int(b) + 1))
        elif tok:
            out.add(int(tok))
    return sorted(f for f in out if 1 <= f <= total)

def s3_frames(s3, prefix):
    have = set()
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        for o in pg.get("Contents", []):
            n = o["Key"].rsplit("/", 1)[-1]
            if n.startswith("f_") and n.endswith(".png") and o["Size"] > 1000:
                have.add(int(n[2:6]))
    return have

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp.get("tag", "4k")
    samples, total = int(hp.get("samples", "12")), int(hp["total"])
    encode, shard = hp.get("encode", "auto"), hp.get("shard", "")
    s3 = boto3.client("s3", region_name="ap-southeast-2")
    prefix = f"renders_frames/{slug}/{tag}/"
    work = Path("/tmp/studio_r4k"); work.mkdir(parents=True, exist_ok=True)
    cc0_cache = work / "studio_cc0_cache"
    if encode != "only" and not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r4k")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_r4k")
    repo = work / "repo"
    frames = work / "frames"; frames.mkdir(parents=True, exist_ok=True)
    todo = [] if encode == "only" else sorted(set(parse_frames(hp.get("frames", ""), total)) - s3_frames(s3, prefix))
    try:
        gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    except Exception:
        gpus = []
    n = max(1, len(gpus))
    print(f"[4K60] {slug} shard={shard or '-'} on {len(gpus)} GPU(s), {len(todo)} frames to render (of {total}), {samples}spp", flush=True)
    wrapper = work / "w4k.py"
    wrapper.write_text("""import importlib, sys, time
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, flist, out = Path(a[0]), a[1], a[2], Path(a[3]), Path(a[4])
samples = int(a[5])
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=200, use_8bit=True)
sc = built["scene"]
sc.render.engine, sc.cycles.device = "CYCLES", "GPU"
sc.cycles.use_denoising, sc.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(sc.cycles, "denoising_use_gpu"): sc.cycles.denoising_use_gpu = True
sc.cycles.adaptive_threshold = 0.032
sc.render.image_settings.compression = 1
pr = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = bt; pr.get_devices()
        dv = [d for d in pr.devices if d.type == bt]
        if dv:
            for d in pr.devices: d.use = (d.type == bt)
            break
    except Exception: pass
fl = [int(x) for x in flist.read_text().split(",") if x]
t = time.time()
for i, f in enumerate(fl, 1):
    p = out / f"f_{f:04d}.png"
    if p.exists(): continue
    tf = time.time(); sc.frame_set(f); sc.render.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    (out / f"f_{f:04d}.ok").write_text("1")
    print(f"[w] {i}/{len(fl)} f={f} {time.time()-tf:.1f}s (avg {(time.time()-t)/i:.1f}s/f)", flush=True)
""")
    sent, stop = set(), threading.Event()
    def sync():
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
        for att in range(3):  # crash-tolerant: the wrapper skips already-finished PNGs on retry
            rc = subprocess.run(f"/opt/blender/blender --background --factory-startup --python {wrapper} -- {repo} {slug} {bmod} {fl} {frames} {samples}", shell=True, env=env).returncode
            if rc == 0: break
            print(f"[4K WARN] GPU{g} worker rc={rc} (attempt {att + 1}/3)", flush=True)
    if todo:
        with ThreadPoolExecutor(max_workers=n) as ex:
            list(ex.map(run_w, range(n)))
    stop.set(); sync()
    print(f"[4K SHARD RENDERED] {slug} shard={shard or '-'} {len(sent)} PNGs uploaded in {time.time()-t0:.0f}s", flush=True)
    have = s3_frames(s3, prefix)
    missing = [f for f in range(1, total + 1) if f not in have]
    if encode == "0" or missing:
        print(f"[4K ENCODE SKIPPED] missing={len(missing)} (first {missing[:8]}) encode={encode}", flush=True)
        return
    def dl(f):
        p = frames / f"f_{f:04d}.png"
        if not p.exists(): s3.download_file(BUCKET, f"{prefix}f_{f:04d}.png", str(p))
    with ThreadPoolExecutor(max_workers=32) as ex:
        list(ex.map(dl, range(1, total + 1)))
    ep = repo / "episodes" / slug
    out_mp4 = Path(f"/opt/ml/model/{slug}_{tag}_4k_60fps.mp4"); out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subs_name = hp.get("subs", "subtitles.ass")
    audio_name = hp.get("audio", "master_audio.wav")
    vf = f"scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,ass={ep}/subtitles/{subs_name}:fontsdir={ep}/subtitles/fonts"
    run(f'ffmpeg -y -framerate 60 -i {frames}/f_%04d.png -i {ep}/audio/output/{audio_name} -vf "{vf}" -c:v libx264 -preset fast -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest {out_mp4}')
    key = f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4"
    s3.upload_file(str(out_mp4), BUCKET, key, ExtraArgs={"ContentType": "video/mp4", "ContentDisposition": "inline", "CacheControl": "public, max-age=604800"})
    print(f"[4K DONE {slug}] {time.time()-t0:.0f}s -> {key} ({out_mp4.stat().st_size/1e6:.1f} MB)", flush=True)

if __name__ == "__main__":
    main()
'''


def launch_4k(slug: str, builder: str, tag: str, itype: str, samples: int, total: int, code_tag: str,
              frames: str = "", shard: str = "", encode: str = "auto", max_sec: int = 86400,
              audio: str = "master_audio.wav", subs: str = "subtitles.ass") -> str:
    """Launch one (optionally sharded) KeepAlive=0 4K job; `frames` = '' (all) or '1-800,900'."""
    sm = boto3.client("sagemaker", region_name=REGION)
    code_uri = _upload_train_script(RENDER_4K_PY, f"sm-code/r4k_{slug}_{tag}{shard}.tar.gz")
    jname = f"t4k-{slug[:20]}-{tag}{('-' + shard) if shard else ''}-{int(time.time())}".replace("_", "-")[:63]
    sm.create_training_job(
        TrainingJobName=jname,
        AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        RoleArn=ROLE,
        InputDataConfig=[
            {"ChannelName": "assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": STATIC_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "code", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": f"s3://{BUCKET}/bundles/code_{code_tag}/code_bundle.tar.gz", "S3DataDistributionType": "FullyReplicated"}}},
        ],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/turbo_r4k/{jname}/"},
        ResourceConfig={"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 200},
        StoppingCondition={"MaxRuntimeInSeconds": int(max_sec)},
        HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": code_uri,
                         "slug": slug, "builder": builder, "tag": tag, "samples": str(samples), "total": str(total),
                         "frames": frames, "shard": shard, "encode": encode, "audio": audio, "subs": subs},
    )
    print(f"[4K LAUNCHED] {jname} ({itype}, frames={frames or 'all'}, total={total}, audio={audio}, subs={subs}, encode={encode}) -> {slug}", flush=True)
    return jname


def _total_frames(slug: str) -> int:
    import sys
    ns: dict = {}
    cf = [f for f in sorted(glob.glob(str(Path(__file__).resolve().parents[1] / "episodes" / slug / "src" / "*_contract.py"))) if "_cam_" not in f][0]
    if str(Path(cf).parent) not in sys.path:
        sys.path.insert(0, str(Path(cf).parent))
    exec(open(cf).read(), ns)
    return int(ns["TOTAL_FRAMES"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("slug"); ap.add_argument("builder"); ap.add_argument("tag"); ap.add_argument("instance")
    ap.add_argument("samples", nargs="?", type=int, default=12)
    ap.add_argument("--frames", default=""); ap.add_argument("--shard", default="")
    ap.add_argument("--encode", default="auto", choices=("auto", "0", "only"))
    ap.add_argument("--no-pack", action="store_true"); ap.add_argument("--max-sec", type=int, default=86400)
    ap.add_argument("--total", type=int, default=0)
    ap.add_argument("--audio", default="master_audio.wav")
    ap.add_argument("--subs", default="subtitles.ass")
    a = ap.parse_args()
    if not a.no_pack:
        pack_code_only(a.tag, [a.slug])
    tot = a.total if a.total > 0 else _total_frames(a.slug)
    print(json.dumps({"job": launch_4k(a.slug, a.builder, a.tag, a.instance, a.samples, tot, a.tag,
                                       a.frames, a.shard, a.encode, a.max_sec, a.audio, a.subs)}))
