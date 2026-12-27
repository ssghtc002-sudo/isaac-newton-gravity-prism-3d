"""Portable SageMaker FHD QA launcher & S3 PNG downloader.

Usage:
  INST=ml.g5.4xlarge python3 scripts/run_qa_generic.py <tag> <slug>:<round> [<slug>:<round> ...]
Example:
  INST=ml.g5.8xlarge python3 scripts/run_qa_generic.py qa-15v22-23v21 how-submarine-dives-surfaces:v22 how-bunker-buster-bomb-works:v21
"""
import glob
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import boto3

REPO = Path(__file__).resolve().parents[1]
REGION = os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2")
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: INST=ml.g5.4xlarge python3 scripts/run_qa_generic.py <tag> <slug>:<round> [...]")
        raise SystemExit(1)

    tag = sys.argv[1]
    items = [tuple(a.split(":")) for a in sys.argv[2:]]
    inst = os.environ.get("INST", "ml.g5.4xlarge")
    qa_root = Path(os.environ.get("QA_OUT_ROOT", "/tmp"))

    specs = []
    for slug, rnd in items:
        src_dir = REPO / "episodes" / slug / "src"
        for p_ in (REPO / "src", src_dir):
            if str(p_) not in sys.path: sys.path.insert(0, str(p_))
        cfile = [c for c in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in c][0]
        bfile = sorted(glob.glob(str(src_dir / "build_*_scene.py")))[0]
        builder = Path(bfile).stem
        ns: dict = {"__file__": str(cfile), "__name__": Path(cfile).stem}
        exec(Path(cfile).read_text(encoding="utf-8"), ns)
        qa_frames = [int(x) for x in ns["QA_HERO_FRAMES"]]
        if os.environ.get("QA_FRAMES") and len(items) == 1:
            qa_frames = [int(x.strip()) for x in os.environ["QA_FRAMES"].split(",") if x.strip()]
        n_q = len(qa_frames)
        sub_frames = [qa_frames[n_q // 4], qa_frames[n_q // 2], qa_frames[int(n_q * 0.82)]] if n_q >= 8 else qa_frames[:2]
        if os.environ.get("QA_SKIP_SUBS", "0") == "1":
            sub_frames = []
        specs.append({"slug": slug, "builder": builder, "frames": qa_frames, "sub_frames": sub_frames})
        print(f"SPEC {slug} ({builder}, {rnd}): frames={qa_frames} sub={sub_frames}", flush=True)

    subprocess.check_call(
        ["python3", "src/sm_turbo_runner.py", "--pack-code", tag, "--slugs", ",".join(s for s, _ in items)],
        cwd=str(REPO),
    )
    out_txt = subprocess.check_output(
        [
            "python3", "src/sm_turbo_runner.py",
            "--launch-qa", tag,
            "--specs-json", json.dumps(specs),
            "--tag", tag,
            "--instance", inst,
            "--samples", os.environ.get("QA_SAMPLES", "20"),
            "--scale", os.environ.get("QA_SCALE", "100"),
            "--keep-alive", os.environ.get("KEEP_ALIVE", "0"),
        ],
        cwd=str(REPO),
        text=True,
    )
    print(out_txt, flush=True)

    job = next(
        tok.strip()
        for line in out_txt.splitlines() if "tqa-" in line
        for tok in line.replace(":", " ").replace(",", " ").split() if tok.startswith("tqa-")
    )
    print(f"WATCHING JOB: {job}", flush=True)

    sm = boto3.client("sagemaker", region_name=REGION)
    s3 = boto3.client("s3", region_name=REGION)
    t0 = time.time()
    while True:
        d = sm.describe_training_job(TrainingJobName=job)
        st = d["TrainingJobStatus"]
        if st in ("Completed", "Failed", "Stopped"):
            print(f"DONE {job}: {st} in {time.time() - t0:.1f}s", flush=True)
            if st != "Completed":
                print("REASON:", d.get("FailureReason"), flush=True)
                raise SystemExit(1)
            break
        time.sleep(8)

    for slug, rnd in items:
        out_dir = qa_root / f"qa_s2_{rnd}" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        r = s3.list_objects_v2(Bucket=BUCKET, Prefix=f"qa/{slug}/{tag}/")
        cnt = 0
        for o in r.get("Contents", []):
            fn = Path(o["Key"]).name
            if fn.endswith(".png"):
                s3.download_file(BUCKET, o["Key"], str(out_dir / fn))
                cnt += 1
        print(f"DOWNLOADED {slug} {rnd.upper()}: {cnt} PNGs -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
