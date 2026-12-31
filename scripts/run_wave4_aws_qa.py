#!/usr/bin/env python3
"""Wave-4 Dense 0.25s AWS SageMaker QA Runner + 5s Contact Sheets + Pixel Telemetry (<= 220 lines).
Usage: python3 scripts/run_wave4_aws_qa.py <slug> [--tag qa1] [--samples 18] [--itype ml.g5.8xlarge] [--frames "1,30,..."]
"""
from __future__ import annotations
import argparse, json, math, os, re, shutil, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3, numpy as np
from botocore.exceptions import ClientError
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")
ROLE = "arn:aws:iam::444127970371:role/service-role/AmazonSageMaker-ExecutionRole-20261209T184857"
IMAGE = "444127970371.dkr.ecr.ap-southeast-2.amazonaws.com/studio-blender53-gpu:latest"
STATIC_URI, W4_URI = f"s3://{BUCKET}/bundles/static_assets_v1.tar.gz", f"s3://{BUCKET}/bundles/wave4_assets_v1.tar.gz"
HERO_KEY, FONT_BOLD = "bundles/goyal_hero_master.blend", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
POOL = ["ml.g5.16xlarge", "ml.g5.8xlarge", "ml.g5.4xlarge", "ml.g5.2xlarge", "ml.g6.16xlarge", "ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g6.2xlarge"]

QA_TRAIN_PY = r'''import json, os, shutil, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import boto3
run = lambda cmd, env=None: subprocess.run(cmd, shell=True, env=env, check=True)
def main():
    t0, hp = time.time(), json.loads(Path("/opt/ml/input/config/hyperparameters.json").read_text())
    slug, bmod, tag, samples, bucket, region = hp["slug"], hp["builder"], hp["tag"], int(hp["samples"]), hp["bucket"], hp["region"]
    work = Path("/tmp/studio_qa"); work.mkdir(parents=True, exist_ok=True)
    cc0, repo, out, w4 = work / "studio_cc0_cache", work / "repo", work / "out", Path("/opt/ml/input/data/w4assets/wave4_assets_v1.tar.gz")
    if not (cc0 / "hdris").is_dir(): run("tar -xzf /opt/ml/input/data/assets/static_assets_v1.tar.gz -C /tmp/studio_qa")
    if w4.is_file() and not (cc0 / ".w4_ok").exists(): run(f"tar -xzf {w4} -C /tmp/studio_qa"); (cc0 / ".w4_ok").write_text("1")
    if repo.exists(): shutil.rmtree(repo)
    run("tar -xzf /opt/ml/input/data/code/code_bundle.tar.gz -C /tmp/studio_qa")
    s3, hdst, hc = boto3.client("s3", region_name=region), repo / "assets" / "goyal_hero_master.blend", work / "goyal_hero_master.blend"
    if not hdst.is_file():
        if not hc.is_file():
            try: s3.download_file(bucket, "bundles/goyal_hero_master.blend", str(hc))
            except Exception as e: print(f"[HERO SKIP] {e}", flush=True)
        if hc.is_file(): hdst.parent.mkdir(parents=True, exist_ok=True); hdst.symlink_to(hc)
    man = json.loads((repo / "_qa_manifest.json").read_text())
    frames, sub_f, fps = [int(f) for f in man["frames"]], [int(f) for f in man["sub_frames"]], float(man["fps"])
    gpus = subprocess.check_output("nvidia-smi --query-gpu=index,name --format=csv,noheader", shell=True, text=True).strip().splitlines()
    n_gpus = max(1, len(gpus)); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    print(f"[W4 QA] {slug}/{tag}: {len(frames)}f + {len(sub_f)} sub @ {samples}spp 1080x1920 on {n_gpus} GPU(s)", flush=True)
    wpy = work / "w4_qa_worker.py"
    wpy.write_text("""import importlib, sys
from pathlib import Path
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
repo, slug, bmod, ffile, out, samples = Path(a[0]), a[1], a[2], Path(a[3]), Path(a[4]), int(a[5])
sys.path.insert(0, str(repo / "src")); sys.path.insert(0, str(repo / "episodes" / slug / "src"))
built = importlib.import_module(bmod).build_scene(samples=samples, scale_pct=100, use_8bit=True)
sc = built["scene"] if isinstance(built, dict) and "scene" in built else bpy.context.scene
import studio_v4_cinema as V4CIN
V4CIN.apply_cycles53_optix_lock(sc, spp=samples, native_720=False)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.image_settings.compression = 1080, 1920, 100, 1
if hasattr(sc.render, "compositor_device"): sc.render.compositor_device = "CPU"
if (cg := getattr(sc, "compositing_node_group", None)) is not None:
    for nd in cg.nodes:
        if nd.type == "BLUR" and "Size" in nd.inputs: nd.inputs["Size"].default_value = (259.0, 259.0)
pr = bpy.context.preferences.addons["cycles"].preferences
for bt in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = bt; pr.get_devices()
        if any(d.type == bt for d in pr.devices):
            for d in pr.devices: d.use = (d.type == bt)
            break
    except Exception: pass
fl = [int(x) for x in ffile.read_text().split(",") if x]
for i, f in enumerate(fl, 1):
    sc.frame_set(f); sc.render.filepath = str(out / f"frame_{f:04d}.png"); bpy.ops.render.render(write_still=True)
    if i % 15 == 0 or i == len(fl): print(f"[QA] {i}/{len(fl)} f={f}", flush=True)
""")
    def run_w(wi):
        if not (part := frames[wi::n_gpus]): return
        ff = work / f"frames_g{wi}.txt"; ff.write_text(",".join(map(str, part)))
        run(f"/opt/blender/blender --background --factory-startup --python-exit-code 1 --python {wpy} -- {repo} {slug} {bmod} {ff} {out} {samples}",
            env={**os.environ, "CUDA_VISIBLE_DEVICES": str(wi), "STUDIO_CC0_CACHE": str(cc0)})
    with ThreadPoolExecutor(max_workers=n_gpus) as ex: list(ex.map(run_w, range(n_gpus)))
    ep = repo / "episodes" / slug; ass, fonts = ep / "subtitles" / "subtitles.ass", ep / "subtitles" / "fonts"
    if ass.is_file():
        vf = f"ass={ass}:fontsdir={fonts}" if fonts.is_dir() else f"ass={ass}"
        for f in sub_f:
            if (src := out / f"frame_{f:04d}.png").is_file():
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", f"setpts={f/fps:.3f}/TB,{vf}", "-frames:v", "1", str(out / f"sub_frame_{f:04d}.png")], check=True)
    pngs = sorted(out.glob("*.png"))
    with ThreadPoolExecutor(max_workers=16) as ex: list(ex.map(lambda p: s3.upload_file(str(p), bucket, f"qa/{slug}/{tag}/{p.name}"), pngs))
    print(f"[W4 QA DONE] {len(pngs)} PNGs in {time.time()-t0:.1f}s -> s3://{bucket}/qa/{slug}/{tag}/", flush=True)
if __name__ == "__main__": main()
'''

def discover_episode(slug: str, frames_arg: str) -> dict:
    ep_src = REPO / "episodes" / slug / "src"
    if not ep_src.is_dir(): raise FileNotFoundError(f"Missing episode src dir: {ep_src}")
    bpath = (sorted(ep_src.glob("build_*_scene.py")) or sorted(ep_src.glob("build_*.py")))[0]
    all_c = [p for p in sorted(ep_src.glob("*contract*.py")) if "_cam_" not in p.stem]
    imp = [p for p in all_c if re.search(rf"\b{re.escape(p.stem)}\b", bpath.read_text(encoding="utf-8", errors="ignore"))]
    cpath = ([p for p in (imp or all_c) if p.stem.endswith("_contract")] or imp or all_c)[0]
    for p_ in (REPO / "src", ep_src):
        if str(p_) not in sys.path: sys.path.insert(0, str(p_))
    ns: dict = {"__file__": str(cpath.resolve()), "__name__": cpath.stem}; exec(cpath.read_text(encoding="utf-8"), ns)
    fps, total_f = int(ns.get("FPS", 60)), int(ns.get("TOTAL_FRAMES", 1440))
    qa_hero, cfg_sub = sorted({int(x) for x in ns.get("QA_HERO_FRAMES", ()) if 1 <= int(x) <= total_f}), [int(x) for x in ns.get("SUBTITLE_QA_FRAMES", ())]
    if frames_arg.strip():
        frames = sorted(f for tok in frames_arg.split(",") if (t := tok.strip()) for f in (range(int(t.split("-")[0]), int(t.split("-")[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= total_f)
    else:
        frames = qa_hero or sorted(set(range(15, total_f + 1, 15)) | {1, total_f})
    sub_f = [f for f in cfg_sub if f in set(frames)] or ([frames[len(frames)//6], frames[len(frames)//2], frames[(len(frames)*5)//6]] if len(frames) >= 6 else frames[:3])
    return {"slug": slug, "builder": bpath.stem, "contract": cpath.stem, "fps": fps, "total_frames": total_f, "frames": sorted(set(frames)), "sub_frames": sub_f[:3]}

def pack_qa_bundle(spec: dict, tag: str, s3) -> tuple[str, str]:
    t0, slug, ep = time.time(), spec["slug"], REPO / "episodes" / spec["slug"]
    if (hero := REPO / "assets" / "goyal_hero_master.blend").is_file():
        try: need = s3.head_object(Bucket=BUCKET, Key=HERO_KEY)["ContentLength"] != hero.stat().st_size
        except ClientError: need = True
        if need: s3.upload_file(str(hero), BUCKET, HERO_KEY); print(f"[HERO SYNC] {hero.stat().st_size/1e6:.1f} MB -> s3://{BUCKET}/{HERO_KEY}", flush=True)
    def filt(ti: tarfile.TarInfo) -> tarfile.TarInfo | None:
        parts, name = Path(ti.name).parts, Path(ti.name).name
        if any(x in parts for x in ("__pycache__", ".git", "frames")) or name.endswith(("_stem.wav", ".blend1")) or name in (".DS_Store", "goyal_hero_master.blend"): return None
        return None if (name.endswith(".blend") and "episodes/" in ti.name and "/assets/" not in ti.name) else ti
    tgz, man = Path(f"/tmp/code_qa_{slug}_{tag}.tar.gz"), Path(f"/tmp/qa_man_{os.getpid()}.json")
    man.write_text(json.dumps({"frames": spec["frames"], "sub_frames": spec["sub_frames"], "fps": spec["fps"]}), encoding="utf-8")
    with tarfile.open(tgz, "w:gz", compresslevel=3, dereference=True) as tf:
        tf.add(REPO / "src", arcname="repo/src", filter=filt); tf.add(man, arcname="repo/_qa_manifest.json")
        for ab in sorted((REPO / "assets").glob("*.blend")) + sorted((REPO / "assets").glob("*.json")):
            if ab.stat().st_size < 20_000_000: tf.add(ab, arcname=f"repo/assets/{ab.name}")
        if (REPO / "assets" / "v4_decals").is_dir(): tf.add(REPO / "assets" / "v4_decals", arcname="repo/assets/v4_decals", filter=filt)
        for sub in ("src", "subtitles", "assets"):
            if (ep / sub).exists(): tf.add(ep / sub, arcname=f"repo/episodes/{slug}/{sub}", filter=filt)
        got = sorted(m.name for m in tf.getmembers() if m.name.startswith("repo/src/studio_") and m.name.endswith(".py"))
    if got != (exp := sorted(f"repo/src/{p.name}" for p in (REPO / "src").glob("studio_*.py"))): raise RuntimeError(f"Missing studio_*.py: {sorted(set(exp) - set(got))}")
    ckey, skey = f"bundles/code_qa_{slug}_{tag}/code_bundle.tar.gz", f"sm-code/w4qa_{slug}_{tag}.tar.gz"
    s3.upload_file(str(tgz), BUCKET, ckey); sz = tgz.stat().st_size / 1e6; tgz.unlink(missing_ok=True); man.unlink(missing_ok=True)
    tp, tpy = Path(f"/tmp/train_w4qa_{os.getpid()}.tar.gz"), Path(f"/tmp/train_w4qa_{os.getpid()}.py")
    tpy.write_text(QA_TRAIN_PY, encoding="utf-8")
    with tarfile.open(tp, "w:gz") as tf: tf.add(tpy, arcname="train.py")
    s3.upload_file(str(tp), BUCKET, skey); tp.unlink(missing_ok=True); tpy.unlink(missing_ok=True)
    print(f"[QA PACK] {sz:.2f} MB ({len(got)} studio_*.py) in {time.time()-t0:.1f}s -> s3://{BUCKET}/{ckey}", flush=True)
    return f"s3://{BUCKET}/{ckey}", f"s3://{BUCKET}/{skey}"

def launch_and_wait(sm, spec: dict, tag: str, samples: int, itype: str, region: str, code_uri: str, train_uri: str) -> str:
    order = ([itype] if itype else []) + [x for x in POOL if x != itype]
    ch = lambda n, u: {"ChannelName": n, "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": u, "S3DataDistributionType": "FullyReplicated"}}}
    for idx, it in enumerate(order):
        jname = re.sub(r"-+", "-", re.sub(r"[^a-zA-Z0-9-]", "-", f"w4qa-{spec['slug'][:14]}-{tag[:10]}-{idx}-{int(time.time())%100000}"))[:63].strip("-")
        try:
            sm.create_training_job(
                TrainingJobName=jname, RoleArn=ROLE, AlgorithmSpecification={"TrainingImage": IMAGE, "TrainingInputMode": "File"},
                InputDataConfig=[ch("assets", STATIC_URI), ch("w4assets", W4_URI), ch("code", code_uri)],
                OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/w4qa/{jname}/"}, ResourceConfig={"InstanceType": it, "InstanceCount": 1, "VolumeSizeInGB": 60},
                StoppingCondition={"MaxRuntimeInSeconds": 3600}, HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": train_uri,
                "slug": spec["slug"], "builder": spec["builder"], "tag": tag, "samples": str(samples), "bucket": BUCKET, "region": region})
        except ClientError as e: print(f"[WARN] {it} rejected: {e.response['Error']['Code']} -> failover", flush=True); continue
        t0, last_sec = time.time(), ""; print(f"[LAUNCH] {jname} ({it}, KeepAlive=0) | {len(spec['frames'])}f @ {samples}spp", flush=True)
        while True:
            time.sleep(8); d = sm.describe_training_job(TrainingJobName=jname); st, sec = d["TrainingJobStatus"], d.get("SecondaryStatus", "")
            if sec != last_sec: print(f"[STATUS] {jname}: {st}/{sec} ({time.time()-t0:.0f}s)", flush=True); last_sec = sec
            if st == "Completed": print(f"[JOB DONE] {jname} ({it}) in {time.time()-t0:.1f}s", flush=True); return jname
            if st == "InProgress" and sec in ("Starting", "Pending", "") and (time.time() - t0) > 210.0:
                print(f"[FAILOVER >210s] {jname} stuck {sec} on {it}", flush=True)
                try: sm.stop_training_job(TrainingJobName=jname)
                except ClientError: pass
                break
            if st in ("Failed", "Stopped"):
                reason = d.get("FailureReason", "")
                if "AlgorithmError" in reason: raise SystemExit(f"QA job failed ({jname}): {reason}")
                print(f"[FAILOVER] {jname} {st} on {it}: {reason[:120]}", flush=True); break
    raise SystemExit("All AWS GPU instance types failed for Wave-4 QA.")

def download_and_analyze(s3, spec: dict, tag: str, out_root: Path) -> Path:
    slug, fps, out_dir = spec["slug"], spec["fps"], out_root / spec["slug"] / tag; out_dir.mkdir(parents=True, exist_ok=True)
    for stale in list(out_dir.glob("frame_*.png")) + list(out_dir.glob("sub_frame_*.png")) + list(out_dir.glob("sheet_*.jpg")): stale.unlink(missing_ok=True)
    keys = [o["Key"] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=f"qa/{slug}/{tag}/") for o in pg.get("Contents", []) if o["Key"].endswith(".png")]
    with ThreadPoolExecutor(max_workers=16) as ex: list(ex.map(lambda k: s3.download_file(BUCKET, k, str(out_dir / Path(k).name)), keys))
    frames = sorted(((int(m.group(1)), p) for p in out_dir.glob("frame_*.png") if (m := re.match(r"frame_(\d+)\.png$", p.name))), key=lambda x: x[0])
    if not frames: raise RuntimeError(f"No PNGs downloaded from s3://{BUCKET}/qa/{slug}/{tag}/")
    font = lambda sz: ImageFont.truetype(FONT_BOLD, sz) if Path(FONT_BOLD).is_file() else ImageFont.load_default()
    f_hdr, f_lbl, buckets, sheets, cols, tw, th, hh = font(22), font(16), {}, [], 5, 360, 640, 44
    for f, p in frames: buckets.setdefault(max(0, f - 1) // max(1, 5 * fps), []).append((f, p))
    for bi in sorted(buckets):
        items, s0, s1 = buckets[bi], bi * 5, (bi + 1) * 5
        canvas = Image.new("RGB", (cols * tw, hh + max(1, math.ceil(len(items) / cols)) * th), (14, 16, 20))
        dr = ImageDraw.Draw(canvas); dr.rectangle([0, 0, canvas.width, hh], fill=(18, 22, 28))
        dr.text((14, 10), f"{slug} [{tag}] | {s0:02d}-{s1:02d}s | {len(items)}f @ {fps}fps", fill=(240, 244, 250), font=f_hdr)
        for k, (f, p) in enumerate(items):
            x0, y0 = (k % cols) * tw, hh + (k // cols) * th
            with Image.open(p) as im: canvas.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
            dr.rectangle([x0, y0, x0 + tw - 1, y0 + 26], fill=(0, 0, 0)); dr.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(40, 44, 52), width=1)
            dr.text((x0 + 8, y0 + 4), f"f={f:04d} | t={f/fps:05.2f}s", fill=(255, 255, 255), font=f_lbl)
        sp = out_dir / f"sheet_{s0:02d}_{s1:02d}s.jpg"; canvas.save(sp, "JPEG", quality=90, optimize=True); sheets.append(sp.name)
    rows, flagged = [], []
    for f, p in frames:
        with Image.open(p) as im: g = np.asarray(im.convert("L"), dtype=np.uint8)
        ml, sl, c248 = round(float(g.mean()), 2), round(float(g.std()), 2), round(float((g > 248).mean()), 4)
        flgs = (["BLACK_OR_BLANK"] if (ml < 6.0 or sl < 2.0) else []) + (["WHITE_BLOWOUT"] if c248 > 0.15 else [])
        rec = {"frame": f, "t_s": round(f / fps, 3), "mean_luma": ml, "std_luma": sl, "clip248_frac": c248, "flags": flgs}
        rows.append(rec); flagged.extend([rec] if flgs else [])
    lumas = [r["mean_luma"] for r in rows]
    tel = {"slug": slug, "tag": tag, "fps": fps, "frame_count": len(rows), "sub_pngs": sorted(p.name for p in out_dir.glob("sub_frame_*.png")),
           "sheets": sheets, "luma_min": min(lumas), "luma_max": max(lumas), "luma_mean": round(float(np.mean(lumas)), 2),
           "max_clip248": max(r["clip248_frac"] for r in rows), "flagged_count": len(flagged), "flagged": flagged, "frames": rows}
    (out_dir / "telemetry.json").write_text(json.dumps(tel, indent=2), encoding="utf-8")
    print(f"[TELEMETRY {'PASS' if not flagged else f'FLAGGED({len(flagged)})'}] {len(rows)}f, {len(tel['sub_pngs'])} sub, {len(sheets)} sheets -> {out_dir}\n"
          f"  luma min/mean/max={tel['luma_min']}/{tel['luma_mean']}/{tel['luma_max']} | max_clip248={tel['max_clip248']:.4f} | sheets={sheets}", flush=True)
    for r in flagged: print(f"  [FLAG] f={r['frame']:04d} (t={r['t_s']:.2f}s) {r['flags']} luma={r['mean_luma']} std={r['std_luma']} clip248={r['clip248_frac']:.4f}", flush=True)
    return out_dir

def main() -> None:
    t0, ap = time.time(), argparse.ArgumentParser(description="Wave-4 Dense 0.25s AWS SageMaker QA Runner")
    ap.add_argument("slug"); ap.add_argument("--tag", default="qa1"); ap.add_argument("--samples", type=int, default=18)
    ap.add_argument("--itype", default=""); ap.add_argument("--frames", default=""); ap.add_argument("--region", default="ap-southeast-2"); ap.add_argument("--out-dir", default="/tmp/wave4_qa")
    args = ap.parse_args(); spec = discover_episode(args.slug, args.frames)
    print(f"[W4 QA SPEC] {spec['slug']} ({spec['builder']} / {spec['contract']}) | {len(spec['frames'])}f ({spec['frames'][0]}..{spec['frames'][-1]}) sub={spec['sub_frames']} @ {args.samples}spp", flush=True)
    s3, sm = boto3.client("s3", region_name=args.region), boto3.client("sagemaker", region_name=args.region)
    code_uri, train_uri = pack_qa_bundle(spec, args.tag, s3)
    launch_and_wait(sm, spec, args.tag, args.samples, args.itype, args.region, code_uri, train_uri)
    download_and_analyze(s3, spec, args.tag, Path(args.out_dir)); print(f"[W4 QA COMPLETE] wall={time.time()-t0:.1f}s", flush=True)

if __name__ == "__main__": main()
