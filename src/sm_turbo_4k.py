"""Native 4K (2160x3840 @ 60fps) one-job renderer for finished episodes.

Reuses sm_turbo_runner.pack_code_only. 1 OPTIX worker per GPU (4K VRAM), frames
rendered at scale=200 from the 1080x1920 builders, encoded on-instance with
libx264 CRF15 High@L5.2 + master_audio.wav + burned ASS subs.
Usage: python3 src/sm_turbo_4k.py <slug> <builder> <tag> <instance> [samples]
"""
import json, sys, time
import boto3
from sm_turbo_runner import BUCKET, IMAGE, REGION, ROLE, STATIC_ASSETS_URI, _upload_train_script, pack_code_only

RENDER_4K_PY = r'''import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, env=env, check=True)

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp.get("tag", "4k")
    samples, total = int(hp.get("samples", "12")), int(hp["total"])
    work = Path("/tmp/studio_r4k"); work.mkdir(parents=True, exist_ok=True)
    cc0_cache = work / "studio_cc0_cache"
    if not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_r4k")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_r4k")
    repo = work / "repo"
    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    n = max(1, len(gpus))
    print(f"[4K60] {slug} on {n} GPU(s), {total} frames, {samples}spp", flush=True)
    frames = work / "frames"; frames.mkdir(parents=True, exist_ok=True)
    wrapper = work / "w4k.py"
    wrapper.write_text("""import importlib, sys
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, csv, out = Path(a[0]), a[1], a[2], a[3], Path(a[4])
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
fl = [int(x) for x in csv.split(",") if x]
import time; t = time.time()
for i, f in enumerate(fl, 1):
    p = out / f"f_{f:04d}.png"
    if p.exists(): continue
    sc.frame_set(f); sc.render.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    if i % 10 == 0: print(f"[w] {i}/{len(fl)} {(time.time()-t)/i:.1f}s/f", flush=True)
""")
    allf = list(range(1, total + 1))
    def run_w(g):
        shard = allf[g::n]
        env = os.environ.copy(); env["CUDA_VISIBLE_DEVICES"] = str(g); env["STUDIO_CC0_CACHE"] = str(cc0_cache)
        run(f"/opt/blender/blender --background --factory-startup --python {wrapper} -- {repo} {slug} {bmod} {','.join(map(str, shard))} {frames} {samples}", env=env)
    with ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(run_w, range(n)))
    ep = repo / "episodes" / slug
    out_mp4 = Path(f"/opt/ml/model/{slug}_{tag}_4k_60fps.mp4"); out_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,ass={ep}/subtitles/subtitles.ass:fontsdir={ep}/subtitles/fonts"
    run(f'ffmpeg -y -framerate 60 -i {frames}/f_%04d.png -i {ep}/audio/output/master_audio.wav -vf "{vf}" -c:v libx264 -preset fast -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest {out_mp4}')
    key = f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4"
    boto3.client("s3", region_name="ap-southeast-2").upload_file(str(out_mp4), "sagemaker-ap-southeast-2-444127970371", key)
    print(f"[4K DONE {slug}] {time.time()-t0:.0f}s -> {key}", flush=True)

if __name__ == "__main__":
    main()
'''


def launch_4k(slug: str, builder: str, tag: str, itype: str, samples: int, total: int, code_tag: str) -> str:
    sm = boto3.client("sagemaker", region_name=REGION)
    code_uri = _upload_train_script(RENDER_4K_PY, f"sm-code/r4k_{slug}_{tag}.tar.gz")
    jname = f"t4k-{slug[:20]}-{tag}-{int(time.time())}".replace("_", "-")[:63]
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
        StoppingCondition={"MaxRuntimeInSeconds": 86400},
        HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": code_uri,
                         "slug": slug, "builder": builder, "tag": tag, "samples": str(samples), "total": str(total)},
    )
    print(f"[4K LAUNCHED] {jname} ({itype}) -> {slug}", flush=True)
    return jname


if __name__ == "__main__":
    slug, builder, tag, inst = sys.argv[1:5]
    samples = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    ns: dict = {}
    import glob
    from pathlib import Path
    cf = [f for f in sorted(glob.glob(str(Path(__file__).resolve().parents[1] / "episodes" / slug / "src" / "*_contract.py"))) if "_cam_" not in f][0]
    exec(open(cf).read(), ns)
    pack_code_only(tag, [slug])
    print(json.dumps({"job": launch_4k(slug, builder, tag, inst, samples, int(ns["TOTAL_FRAMES"]), tag)}))
