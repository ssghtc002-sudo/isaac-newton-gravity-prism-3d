#!/usr/bin/env python3
"""sm_render_bench.py — SageMaker GPU render-settings A/B benchmark (per-frame timing + PNG upload).

Renders the same frames under several setting *variants* (one Blender worker per variant, pinned to a GPU),
logs per-frame wall time + Cycles status phases (`render_stats` handler), and uploads every PNG and a
`timings.json` incrementally to `s3://<bucket>/qa/<slug>/<tag>/` so nothing is lost on timeout.

Variant overrides are dotted attribute paths applied after `build_scene()`:
  "scene.cycles.volume_bounces": 2            -> scene.cycles.volume_bounces = 2
  "mat:Mat_Foo.cycles.volume_step_rate": 4.0  -> bpy.data.materials["Mat_Foo"].cycles.volume_step_rate = 4.0
  "obj:VFX_Bar.hide_render": true             -> bpy.data.objects["VFX_Bar"].hide_render = True
Usage:
  python3 src/sm_render_bench.py <slug> <builder> <tag> <instance> '<variants_json>'
  variants_json = [{"name": "base4k", "gpu": 0, "scale": 200, "samples": 12, "frames": [1300], "ov": {...}}]
"""
from __future__ import annotations

import json
import sys
import time

import boto3

from sm_turbo_runner import BUCKET, IMAGE, REGION, ROLE, STATIC_ASSETS_URI, _upload_train_script, pack_code_only

BENCH_PY = r'''import json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, env=env, check=False)

def main():
    t0 = time.time()
    hp = json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag = hp["slug"], hp["builder"], hp["tag"]
    variants = json.loads(hp["variants_json"])
    work = Path("/tmp/studio_bench"); work.mkdir(parents=True, exist_ok=True)
    cc0_cache = work / "studio_cc0_cache"
    if not (cc0_cache / "hdris").is_dir():
        run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_bench")
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_bench")
    repo = work / "repo"
    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    print(f"[BENCH] {slug} {len(variants)} variants on {len(gpus)} GPU(s): {gpus}", flush=True)
    wrapper = work / "bench_worker.py"
    wrapper.write_text("""import importlib, json, sys, time
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, tag, vjson = Path(a[0]), a[1], a[2], a[3], a[4]
v = json.loads(Path(vjson).read_text())
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))
tb = time.time()
if v.get("pre"): exec(v["pre"])  # e.g. "import smoke_contract as C; C.BEAT4_SPLIT = False"
built = importlib.import_module(bmod).build_scene(samples=int(v.get("samples", 12)), scale_pct=int(v.get("scale", 200)), use_8bit=True)
sc = built["scene"]
sc.render.engine, sc.cycles.device = "CYCLES", "GPU"
sc.cycles.use_denoising, sc.cycles.denoiser = True, "OPENIMAGEDENOISE"
if hasattr(sc.cycles, "denoising_use_gpu"): sc.cycles.denoising_use_gpu = True
sc.cycles.adaptive_threshold = float(v.get("adaptive", 0.032))
sc.render.image_settings.compression = 1
pr = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = bt; pr.get_devices()
        if [d for d in pr.devices if d.type == bt]:
            for d in pr.devices: d.use = (d.type == bt)
            break
    except Exception: pass
def _resolve(path):
    head, *rest = path.split(".")
    if head.startswith("mat:"): obj = bpy.data.materials[head[4:]]
    elif head.startswith("obj:"): obj = bpy.data.objects[head[4:]]
    elif head == "scene": obj = sc
    else: raise KeyError(path)
    for r in rest[:-1]: obj = getattr(obj, r)
    return obj, rest[-1]
def _mute_anim(o, attr):
    idd = getattr(o, "id_data", None); ad = getattr(idd, "animation_data", None)
    if not (ad and ad.action): return 0
    path = o.path_from_id(attr) if o != idd else attr
    import studio_animation as SA
    fcs = [fc for fc in SA.iter_action_fcurves(ad.action) if fc.data_path == path]
    for fc in fcs: fc.mute = True
    return len(fcs)
applied = {}
for k, val in v.get("ov", {}).items():
    try:
        o, attr = _resolve(k); muted = _mute_anim(o, attr); setattr(o, attr, val)
        applied[k] = f"{getattr(o, attr)}{' (muted %d fc)' % muted if muted else ''}"
    except Exception as e:
        applied[k] = f"ERR {e}"
print(f"[V {v['name']}] build {time.time()-tb:.1f}s overrides={applied}", flush=True)
phases = []
st = {"last": None, "t": time.time()}
def _stats(s):
    msg = str(s).split("|")[-1].strip()
    key = msg.split(" ")[0:3]
    if key != st["last"]:
        now = time.time(); phases.append((round(now - st["t"], 2), msg[:120])); st["last"] = key
bpy.app.handlers.render_stats.append(_stats)
out = Path("/tmp/studio_bench/out"); out.mkdir(parents=True, exist_ok=True)
res = {"name": v["name"], "applied": {k: str(x) for k, x in applied.items()}, "frames": {}}
for f in v["frames"]:
    p = out / f"{v['name']}_f_{f:04d}.png"
    phases.clear(); st["last"] = None; st["t"] = time.time()
    sc.frame_set(f); sc.render.filepath = str(p)
    t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
    res["frames"][str(f)] = {"sec": round(dt, 1), "phases": list(phases)[-40:]}
    print(f"[V {v['name']}] f={f} {dt:.1f}s", flush=True)
    for ph in phases[-25:]: print(f"   [ph {v['name']} f={f}] +{ph[0]}s {ph[1]}", flush=True)
    (out / f"timing_{v['name']}.json").write_text(json.dumps(res, indent=1))
""")
    out = work / "out"; out.mkdir(parents=True, exist_ok=True)
    s3 = boto3.client("s3", region_name="ap-southeast-2")
    sent, stop = {}, threading.Event()
    def sync():
        for p in sorted(out.glob("*")):
            m = p.stat().st_mtime
            if sent.get(p.name) != m and time.time() - m > 2.0:
                s3.upload_file(str(p), "sagemaker-ap-southeast-2-444127970371", f"qa/{slug}/{tag}/{p.name}"); sent[p.name] = m
    def uploader():
        while not stop.wait(15.0):
            try: sync()
            except Exception as e: print(f"[upload warn] {e}", flush=True)
    th = threading.Thread(target=uploader, daemon=True); th.start()
    groups = {}
    for i, v in enumerate(variants):
        groups.setdefault(int(v.get("gpu", i)) % max(1, len(gpus)), []).append((i, v))
    def run_g(g):
        for i, v in groups[g]:  # same-GPU variants run sequentially -> clean timings
            vj = work / f"v_{i}.json"; vj.write_text(json.dumps(v))
            env = os.environ.copy(); env["CUDA_VISIBLE_DEVICES"] = str(g); env["STUDIO_CC0_CACHE"] = str(cc0_cache)
            run(f"/opt/blender/blender --background --factory-startup --python {wrapper} -- {repo} {slug} {bmod} {tag} {vj}", env=env)
    with ThreadPoolExecutor(max_workers=len(groups)) as ex:
        list(ex.map(run_g, sorted(groups)))
    stop.set(); time.sleep(3.0); sync()
    print(f"[BENCH DONE] {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
'''


def launch_bench(slug: str, builder: str, tag: str, itype: str, variants: list[dict], max_sec: int = 14400) -> str:
    """Pack code (slug only), upload bench train.py and launch a KeepAlive=0 SageMaker benchmark job."""
    pack_code_only(tag, [slug])
    sm = boto3.client("sagemaker", region_name=REGION)
    code_uri = _upload_train_script(BENCH_PY, f"sm-code/bench_{slug}_{tag}.tar.gz")
    jname = f"tbn-{slug[:18]}-{tag}-{int(time.time())}".replace("_", "-")[:63]
    sm.create_training_job(
        TrainingJobName=jname,
        AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
        RoleArn=ROLE,
        InputDataConfig=[
            {"ChannelName": "assets", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": STATIC_ASSETS_URI, "S3DataDistributionType": "FullyReplicated"}}},
            {"ChannelName": "code", "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": f"s3://{BUCKET}/bundles/code_{tag}/code_bundle.tar.gz", "S3DataDistributionType": "FullyReplicated"}}},
        ],
        OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/bench/{jname}/"},
        ResourceConfig={"InstanceType": itype, "InstanceCount": 1, "VolumeSizeInGB": 60},
        StoppingCondition={"MaxRuntimeInSeconds": int(max_sec)},
        HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": code_uri,
                         "slug": slug, "builder": builder, "tag": tag, "variants_json": json.dumps(variants)},
    )
    print(f"[BENCH LAUNCHED] {jname} ({itype}, {len(variants)} variants)", flush=True)
    return jname


if __name__ == "__main__":
    a = sys.argv[1:]
    print(json.dumps({"job": launch_bench(a[0], a[1], a[2], a[3], json.loads(a[4]), int(a[5]) if len(a) > 5 else 14400)}))
