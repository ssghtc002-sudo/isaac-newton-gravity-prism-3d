"""Portable SageMaker 720p @ 24fps renderer + HTTP 206 presigned link verifier.

Usage:
  python3 scripts/run_720p_generic.py <slug> <builder> <tag> <instance>
Example:
  python3 scripts/run_720p_generic.py how-pistol-works build_pistol_scene s2-01-v23-720p ml.g5.4xlarge
"""
import glob
import importlib.util
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
import boto3

REPO = Path(__file__).resolve().parents[1]
REGION = os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2")
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")


def main() -> None:
    if len(sys.argv) < 5:
        print("Usage: python3 scripts/run_720p_generic.py <slug> <builder> <tag> <instance>")
        raise SystemExit(1)

    slug, builder, tag, inst = sys.argv[1:5]
    src_dir = REPO / "episodes" / slug / "src"
    sys.path.insert(0, str(src_dir))
    cfiles = [f for f in sorted(glob.glob(str(src_dir / "*_contract.py"))) if "_cam_" not in Path(f).name]
    spec = importlib.util.spec_from_file_location("cmod", cfiles[0])
    cmod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(cmod)
    total_src = int(getattr(cmod, "TOTAL_FRAMES", 1440))
    fps_src = int(getattr(cmod, "FPS", 60))
    fps_out = int(os.environ.get("FPS_OUT", "24"))
    total_out = int(round(total_src * fps_out / fps_src))
    print(f"CONTRACT {slug}: total_src={total_src} ({fps_src}fps) -> total_out={total_out} ({fps_out}fps)", flush=True)

    subprocess.check_call(["python3", "src/sm_turbo_runner.py", "--pack-code", tag, "--slugs", slug], cwd=str(REPO))
    out_txt = subprocess.check_output(
        [
            "python3", "src/sm_turbo_runner.py",
            "--launch-720p", tag, "--slugs", slug,
            "--builder", builder, "--tag", tag,
            "--instance", inst, "--samples", os.environ.get("SAMPLES", "16"), "--keep-alive", "0",
            "--total-src", str(total_src), "--total-out", str(total_out), "--fps-out", str(fps_out),
        ],
        cwd=str(REPO),
        text=True,
    )
    print(out_txt, flush=True)
    job = next(
        tok.strip()
        for line in out_txt.splitlines() if "t720-" in line
        for tok in line.replace(":", " ").replace(",", " ").split() if tok.startswith("t720-")
    )
    print(f"WATCHING {job}", flush=True)

    sm = boto3.client("sagemaker", region_name=REGION)
    s3 = boto3.client("s3", region_name=REGION)
    t0 = time.time()
    while True:
        d = sm.describe_training_job(TrainingJobName=job)
        st = d["TrainingJobStatus"]
        if st in ("Completed", "Failed", "Stopped"):
            print(f"DONE {job}: {st} in {time.time() - t0:.1f}s", flush=True)
            if st != "Completed":
                print("FAILURE:", d.get("FailureReason"), flush=True)
                raise SystemExit(1)
            break
        time.sleep(10)

    key = f"renders/{slug}/{slug}_{tag}_720p_{fps_out}fps.mp4"
    head = s3.head_object(Bucket=BUCKET, Key=key)
    size_mb = head["ContentLength"] / (1024 * 1024)
    url = s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": BUCKET,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="{slug}_{tag}_720p_{fps_out}fps.mp4"',
            "ResponseContentType": "video/mp4",
        },
        ExpiresIn=7 * 86400,
    )
    req = urllib.request.Request(url, headers={"Range": "bytes=0-1023"})
    with urllib.request.urlopen(req, timeout=15) as r:
        status = r.status
    print(f"MP4_KEY={key}\nSIZE_MB={size_mb:.2f}\nHTTP_STATUS={status}\nPRESIGNED_URL={url}", flush=True)


if __name__ == "__main__":
    main()
