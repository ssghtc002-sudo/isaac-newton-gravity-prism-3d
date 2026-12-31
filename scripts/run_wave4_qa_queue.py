#!/usr/bin/env python3
"""Rolling 4-GPU AWS SageMaker Dense 0.25s QA Queue for Wave-4 (S3-22..S3-31) — KeepAlive=0 (<= 125L)."""
from __future__ import annotations
import argparse, json, re, sys, time
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_wave4_aws_qa as W4QA  # noqa: E402

REGION, BUCKET = "ap-southeast-2", W4QA.BUCKET
LOG_F, STATE_F = Path("/tmp/wave4_qa_queue.log"), Path("/tmp/wave4_qa_state.json")
OUT_ROOT = Path("/tmp/wave4_qa")
TAG, SAMPLES, MAX_JOBS = "qa2", 16, 4
POOL = ["ml.g6.16xlarge", "ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g5.16xlarge", "ml.g5.8xlarge", "ml.g5.4xlarge", "ml.g6.2xlarge", "ml.g5.2xlarge"]
SLUGS = [
    "how-much-ice-stops-bullet", "how-many-lego-bricks-stop-bullet", "how-many-coins-stop-bullet",
    "how-many-watermelons-stop-bullet", "can-diamond-stop-bullet", "can-rubber-band-ball-stop-bullet",
    "can-padlock-stop-bullet", "how-many-car-tires-stop-bullet", "can-oobleck-stop-bullet",
    "how-many-bricks-stop-bullet",
]


def log(msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG_F.open("a", encoding="utf-8") as f: f.write(line + "\n")


def save_state(st: dict) -> None:
    STATE_F.write_text(json.dumps(st, indent=2), encoding="utf-8")


def s3_qa_ready(s3, slug: str, tag: str, min_f: int) -> bool:
    cnt = sum(1 for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=f"qa/{slug}/{tag}/")
              for o in pg.get("Contents", []) if o["Key"].rsplit("/", 1)[-1].startswith("frame_") and o["Key"].endswith(".png"))
    return cnt >= min_f


def launch_one(sm, s3, spec: dict, used_types: set[str], tried: set[str], att: int) -> tuple[str | None, str | None]:
    code_uri, train_uri = W4QA.pack_qa_bundle(spec, TAG, s3)
    ch = lambda n, u: {"ChannelName": n, "DataSource": {"S3DataSource": {"S3DataType": "S3Prefix", "S3Uri": u, "S3DataDistributionType": "FullyReplicated"}}}
    order = [t for t in POOL if t not in used_types and t not in tried] + [t for t in POOL if t not in used_types]
    for idx, it in enumerate(order):
        jname = re.sub(r"-+", "-", re.sub(r"[^a-zA-Z0-9-]", "-", f"w4qa-{spec['slug'][:14]}-{TAG}-a{att}{idx}-{int(time.time())%100000}"))[:63].strip("-")
        try:
            sm.create_training_job(
                TrainingJobName=jname, RoleArn=W4QA.ROLE, AlgorithmSpecification={"TrainingImage": W4QA.IMAGE, "TrainingInputMode": "File"},
                InputDataConfig=[ch("assets", W4QA.STATIC_URI), ch("w4assets", W4QA.W4_URI), ch("code", code_uri)],
                OutputDataConfig={"S3OutputPath": f"s3://{BUCKET}/sm-out/w4qa/{jname}/"},
                ResourceConfig={"InstanceType": it, "InstanceCount": 1, "VolumeSizeInGB": 60}, StoppingCondition={"MaxRuntimeInSeconds": 3600},
                HyperParameters={"sagemaker_program": "train.py", "sagemaker_submit_directory": train_uri,
                                 "slug": spec["slug"], "builder": spec["builder"], "tag": TAG, "samples": str(SAMPLES), "bucket": BUCKET, "region": REGION})
            return jname, it
        except ClientError as e:
            if "ResourceLimitExceeded" in str(e) and "concurrent" in str(e).lower(): return None, None
            log(f"[WARN] {spec['slug']} {it}: {e.response['Error']['Code']}")
    return None, None


def main() -> int:
    global TAG, SLUGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default=TAG)
    ap.add_argument("--slugs", nargs="*", default=None)
    args = ap.parse_args()
    TAG = args.tag
    if args.slugs:
        SLUGS = args.slugs
    sm, s3 = boto3.client("sagemaker", region_name=REGION), boto3.client("s3", region_name=REGION)
    specs = {s: W4QA.discover_episode(s, "") for s in SLUGS}
    st = {s: {"status": "pending", "job": None, "itype": None, "t0": 0.0, "att": 0, "tried": []} for s in SLUGS}
    # Adopt active or recently completed w4qa jobs
    for status in ("InProgress", "Stopping"):
        for j in sm.list_training_jobs(StatusEquals=status, MaxResults=50)["TrainingJobSummaries"]:
            if not j["TrainingJobName"].startswith("w4qa-"): continue
            d = sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
            hp = d.get("HyperParameters", {})
            slug = hp.get("slug", "")
            if slug in st and hp.get("tag") == TAG:
                it = d["ResourceConfig"]["InstanceType"]
                st[slug].update({"status": "running", "job": j["TrainingJobName"], "itype": it, "t0": d["CreationTime"].timestamp()})
                st[slug]["tried"].append(it)
                log(f"[ADOPT] {slug} -> {j['TrainingJobName']} ({it}, {d.get('SecondaryStatus','')})")
    log(f"[W4 QA QUEUE START] {len(SLUGS)} episodes @ {SAMPLES}spp | tag={TAG} | max_jobs={MAX_JOBS}")
    save_state(st)

    while True:
        active = {}
        for status in ("InProgress", "Stopping"):
            for j in sm.list_training_jobs(StatusEquals=status, MaxResults=50)["TrainingJobSummaries"]:
                active[j["TrainingJobName"]] = sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
        for slug in SLUGS:
            e = st[slug]
            if e["status"] == "done": continue
            if (OUT_ROOT / slug / TAG / "telemetry.json").is_file():
                e["status"] = "done"; continue
            if e["status"] == "running" and e["job"]:
                d = active.get(e["job"]) or sm.describe_training_job(TrainingJobName=e["job"])
                js, sec = d["TrainingJobStatus"], d.get("SecondaryStatus", "")
                if js == "Completed":
                    log(f"[DONE] {slug} ({e['itype']}) -> downloading & building 5s sheets...")
                    W4QA.download_and_analyze(s3, specs[slug], TAG, OUT_ROOT)
                    e["status"] = "done"; log(f"[QA READY] {slug} -> {OUT_ROOT / slug / TAG}")
                elif js in ("Failed", "Stopped"):
                    log(f"[{js.upper()}] {slug} ({e['job']}): {d.get('FailureReason','')[:220]}")
                    e["att"] += 1; e["job"] = e["itype"] = None
                    e["status"] = "pending" if e["att"] <= 4 else "failed"
                elif js == "InProgress" and sec in ("Starting", "Pending", "") and (time.time() - e["t0"]) > 220.0:
                    log(f"[FAILOVER >220s] {slug} stuck {sec} on {e['itype']} -> stopping {e['job']}")
                    try: sm.stop_training_job(TrainingJobName=e["job"])
                    except Exception: pass
            elif e["status"] == "pending" and s3_qa_ready(s3, slug, TAG, len(specs[slug]["frames"])):
                log(f"[S3 HIT] {slug} already on S3 -> downloading & building 5s sheets...")
                W4QA.download_and_analyze(s3, specs[slug], TAG, OUT_ROOT); e["status"] = "done"

        save_state(st)
        if all(st[s]["status"] in ("done", "failed") for s in SLUGS):
            done_n = sum(1 for s in SLUGS if st[s]["status"] == "done")
            log(f"[W4 QA QUEUE COMPLETE] {done_n}/{len(SLUGS)} episodes ready!"); return 0 if done_n == len(SLUGS) else 1

        # Refresh active & launch into any free slots
        active = {j["TrainingJobName"]: sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
                  for status in ("InProgress", "Stopping") for j in sm.list_training_jobs(StatusEquals=status, MaxResults=50)["TrainingJobSummaries"]}
        free = max(0, MAX_JOBS - len(active))
        used_types = {d["ResourceConfig"]["InstanceType"] for d in active.values()}
        for slug in SLUGS:
            if free <= 0: break
            e = st[slug]
            if e["status"] != "pending": continue
            jname, it = launch_one(sm, s3, specs[slug], used_types, set(e["tried"]), e["att"])
            if jname and it:
                e.update({"status": "running", "job": jname, "itype": it, "t0": time.time()})
                e["tried"].append(it); used_types.add(it); free -= 1; save_state(st)
                log(f"[LAUNCH] {slug} -> {jname} ({it}, KeepAlive=0) | {len(specs[slug]['frames'])}f")
            else:
                break
        time.sleep(15)


if __name__ == "__main__": raise SystemExit(main())
