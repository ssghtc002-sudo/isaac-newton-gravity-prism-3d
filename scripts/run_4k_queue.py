"""4-slot Native 4K60 SageMaker queue for remaining episodes.

Usage: python3 scripts/run_4k_queue.py   (logs -> /tmp/4k_queue.log, state -> /tmp/4k_queue_state.json)
"""
import glob, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import boto3  # noqa: E402
from sm_turbo_4k import launch_4k  # noqa: E402
from sm_turbo_runner import BUCKET, REGION, pack_code_only  # noqa: E402

QUEUE = [
    ("how-crossbow-launches-bolt", "build_crossbow_scene", "4k-s220v30"),
    ("how-molotov-cocktail-explodes", "build_molotov_scene", "4k-s221"),
    ("how-c4-explosive-works", "build_c4_scene", "4k-s222"),
    ("how-bunker-buster-bomb-works", "build_bunker_scene", "4k-s223"),
    ("how-tank-explosive-armor-works", "build_era_scene", "4k-s224"),
    ("how-navy-railgun-works", "build_railgun_scene", "4k-s225"),
    ("how-parachute-opens-works", "build_chute_scene", "4k-s226"),
    ("how-car-airbag-works", "build_airbag_scene", "4k-s227"),
    ("how-rocket-engine-works-space", "build_rocket_scene", "4k-s228"),
    ("how-smoke-grenade-works", "build_smoke_scene", "4k-s229"),
    ("what-happens-plug-gun-barrel-mud", "build_mudplug_scene", "4k-s230"),
]
POOL = ["ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g5.4xlarge", "ml.g6.2xlarge", "ml.g5.2xlarge", "ml.g5.8xlarge"]
MAX_SLOTS, SAMPLES = 4, 12
STATE_F = Path("/tmp/4k_queue_state.json")
sm = boto3.client("sagemaker", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open("/tmp/4k_queue.log", "a") as f:
        f.write(line + "\n")


def mp4_key(slug, tag):
    return f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4"


def exists(slug, tag):
    try:
        s3.head_object(Bucket=BUCKET, Key=mp4_key(slug, tag))
        return True
    except Exception:
        return False


def running():
    jobs = sm.list_training_jobs(StatusEquals="InProgress", MaxResults=50)["TrainingJobSummaries"]
    out = {}
    for j in jobs:
        d = sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
        out[j["TrainingJobName"]] = d["ResourceConfig"]["InstanceType"]
    return out


def total_frames(slug):
    cf = [f for f in sorted(glob.glob(str(ROOT / "episodes" / slug / "src" / "*_contract.py"))) if "_cam_" not in f][0]
    ns = {}
    exec(open(cf).read(), ns)
    return int(ns["TOTAL_FRAMES"])


def main():
    st = json.loads(STATE_F.read_text()) if STATE_F.exists() else {}
    while True:
        done = [s for s, _, t in QUEUE if exists(s, t)]
        if len(done) == len(QUEUE):
            log("ALL 11 4K60 MP4s READY")
            break
        run = running()
        # status updates for our jobs
        for slug, _, tag in QUEUE:
            e = st.get(slug)
            if not e or e.get("status") != "InProgress":
                continue
            if exists(slug, tag):
                e["status"] = "Done"; log(f"DONE {slug}"); continue
            if e["job"] in run:
                continue
            d = sm.describe_training_job(TrainingJobName=e["job"])
            s = d["TrainingJobStatus"]
            if s == "InProgress":
                continue
            if s == "Completed" and exists(slug, tag):
                e["status"] = "Done"; log(f"DONE {slug}")
            else:
                e["status"] = "Failed"; e["tries"] = e.get("tries", 1)
                log(f"FAILED {slug} {s}: {d.get('FailureReason', '')[:300]}")
        STATE_F.write_text(json.dumps(st, indent=1))
        free = MAX_SLOTS - len(run)
        used_types = set(run.values())
        for slug, builder, tag in QUEUE:
            if free <= 0:
                break
            e = st.get(slug, {})
            if exists(slug, tag) or e.get("status") in ("InProgress", "Done"):
                continue
            if e.get("status") == "Failed" and e.get("tries", 1) >= 2:
                continue
            launched = False
            for itype in [t for t in POOL if t not in used_types] + POOL:
                try:
                    if not e.get("packed"):
                        pack_code_only(tag, [slug]); e["packed"] = True
                    job = launch_4k(slug, builder, tag, itype, SAMPLES, total_frames(slug), tag)
                    st[slug] = {"job": job, "status": "InProgress", "itype": itype, "packed": True,
                                "tries": e.get("tries", 0) + 1}
                    used_types.add(itype); free -= 1; launched = True
                    log(f"LAUNCHED {slug} -> {job} ({itype})")
                    break
                except Exception as ex:
                    log(f"launch err {slug} {itype}: {str(ex)[:200]}")
                    if "ResourceLimitExceeded" in str(ex) and "concurrent" in str(ex).lower():
                        free = 0; break
            if not launched:
                st[slug] = e
            STATE_F.write_text(json.dumps(st, indent=1))
        if all(st.get(s, {}).get("status") in ("Done", "Failed") and (st[s]["status"] == "Done" or st[s].get("tries", 1) >= 2)
               for s, _, _ in QUEUE) and not running():
            log("Queue finished (some may have failed twice)")
            break
        time.sleep(90)


if __name__ == "__main__":
    main()
