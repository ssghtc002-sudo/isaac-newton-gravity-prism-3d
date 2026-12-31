#!/usr/bin/env python3
"""Rolling 4-GPU (KeepAlive=0) Native 4K60 AWS SageMaker Queue for V7 Episodes S3-12..S3-31 (Wave-3 + Wave-4, <= 300L)."""
from __future__ import annotations
import argparse, ast, json, os, re, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sm_turbo_4k as SM4K  # noqa: E402
from sm_turbo_runner import BUCKET, REGION  # noqa: E402

CDN_BASE = "https://d3o5oj0m014z9c.cloudfront.net"
LOG_F, STATE_F = Path("/tmp/v7_4k60_queue.log"), Path("/tmp/v7_4k60_state.json")
MAX_RETRIES, STUCK_SEC = 5, 240.0
POOL = ["ml.g6.16xlarge", "ml.g6.8xlarge", "ml.g6.4xlarge", "ml.g6.2xlarge", "ml.g5.8xlarge", "ml.g5.4xlarge", "ml.g5.2xlarge", "ml.g6.xlarge"]
EPISODES: list[tuple[str, str, int]] = [
    ("how-many-pillows-stop-bullet", "build_pillows_scene", 1260),
    ("how-many-laptops-stop-bullet", "build_laptops_scene", 1308),
    ("how-many-phone-books-stop-bullet", "build_phonebooks_scene", 1344),
    ("can-bowling-ball-stop-bullet", "build_bowling_scene", 1296),
    ("how-many-mattresses-stop-bullet", "build_mattresses_scene", 1320),
    ("how-many-sandbags-stop-bullet", "build_sandbags_scene", 1308),
    ("how-many-soda-cans-stop-bullet", "build_sodacans_scene", 1344),
    ("can-gold-bar-stop-bullet", "build_goldbar_scene", 1212),
    ("how-many-playing-cards-stop-bullet", "build_cards_scene", 1296),
    ("can-nokia-3310-stop-bullet", "build_nokia_scene", 1416),
    ("how-much-ice-stops-bullet", "build_ice_scene", 1284),
    ("how-many-lego-bricks-stop-bullet", "build_lego_scene", 1296),
    ("how-many-coins-stop-bullet", "build_coins_scene", 1236),
    ("how-many-watermelons-stop-bullet", "build_watermelons_scene", 1320),
    ("can-diamond-stop-bullet", "build_diamond_scene", 1260),
    ("can-rubber-band-ball-stop-bullet", "build_rubberband_scene", 1266),
    ("can-padlock-stop-bullet", "build_padlock_scene", 1314),
    ("how-many-car-tires-stop-bullet", "build_cartires_scene", 1332),
    ("can-oobleck-stop-bullet", "build_oobleck_scene", 1344),
    ("how-many-bricks-stop-bullet", "build_bricks_scene", 1254),
]


def log(msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG_F.open("a", encoding="utf-8") as f: f.write(line + "\n")


def save_state(st: dict) -> None:
    tmp = STATE_F.with_suffix(".tmp"); tmp.write_text(json.dumps(st, indent=2), encoding="utf-8"); os.replace(tmp, STATE_F)


def gpu_count(itype: str) -> int:
    if any(k in itype for k in (".12xlarge", ".24xlarge")): return 4
    return 8 if ".48xlarge" in itype else (1 if itype.startswith(("ml.g", "ml.p")) else 0)


def s3_head(s3, key: str) -> dict | None:
    try: return s3.head_object(Bucket=BUCKET, Key=key)
    except Exception: return None


def s3_frames_set(s3, slug: str, tag: str) -> set[int]:
    have, pfx = set(), f"renders_frames/{slug}/{tag}/"
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=pfx):
        for o in pg.get("Contents", []):
            n = o["Key"].rsplit("/", 1)[-1]
            if n.startswith("f_") and n.endswith(".png") and o.get("Size", 0) > 1000: have.add(int(n[2:-4]))
    return have


def verify_cdn(slug: str, tag: str) -> tuple[str, int]:
    url, code = f"{CDN_BASE}/{slug}/{slug}_{tag}_4k_60fps.mp4", 0
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-1023"}), timeout=15) as r: code = r.status
            if code in (200, 206): return url, code
        except Exception: time.sleep(2)
    return url, code


def dry_run(n_shards: int, samples: int, tag: str, max_gpus: int) -> int:
    errs: list[str] = []
    compile(SM4K.RENDER_4K_PY, "<RENDER_4K_PY>", "exec")
    m = re.search(r'wrapper\.write_text\("""(.*?)"""\)', SM4K.RENDER_4K_PY, re.S)
    if not m: errs.append("w4k.py block missing in RENDER_4K_PY")
    else: compile(m.group(1), "<w4k.py>", "exec")
    studio_pys = sorted((ROOT / "src").glob("studio_*.py"))
    if not studio_pys: errs.append("No src/studio_*.py found")
    for sp in studio_pys: ast.parse(sp.read_text(encoding="utf-8"), filename=str(sp))
    print(f"[DRY-RUN] V7 4K60 Queue: {len(EPISODES)} eps, tag={tag}, samples={samples}, shards={n_shards}, max_gpus={max_gpus}, studio={len(studio_pys)}")
    for idx, (slug, builder, exp_tf) in enumerate(EPISODES, 12):
        ep, ep_errs = ROOT / "episodes" / slug, []
        bpath = ep / "src" / f"{builder}.py"
        if not bpath.exists(): ep_errs.append(f"missing {bpath.name}")
        else:
            tree = ast.parse(bpath.read_text(encoding="utf-8"), filename=str(bpath))
            if not any(isinstance(n, ast.FunctionDef) and n.name == "build_scene" for n in tree.body): ep_errs.append("missing build_scene")
        for pyf in sorted((ep / "src").glob("*.py")): ast.parse(pyf.read_text(encoding="utf-8"), filename=str(pyf))
        got_tf = SM4K._total_frames(slug)
        if got_tf != exp_tf: ep_errs.append(f"TOTAL_FRAMES={got_tf}!={exp_tf}")
        aud, ass = ep / "audio" / "output" / "master_audio.wav", ep / "subtitles" / "subtitles.ass"
        if not (aud.exists() and aud.stat().st_size > 100_000): ep_errs.append("missing/tiny master_audio.wav")
        if not (ass.exists() and ass.stat().st_size > 0): ep_errs.append("missing/empty subtitles.ass")
        if not list((ep / "subtitles" / "fonts").glob("*.ttf")): ep_errs.append("missing subtitles/fonts/*.ttf")
        parts = [[f for f in range(1, exp_tf + 1) if (f - 1) % n_shards == s] for s in range(n_shards)]
        if sorted(f for p in parts for f in p) != list(range(1, exp_tf + 1)) or (max(map(len, parts)) - min(map(len, parts))) > 1:
            ep_errs.append("bad interleaved shard partition")
        print(f"  S3-{idx:02d} {slug:36s} tf={got_tf} shards={[len(p) for p in parts]} aud={aud.stat().st_size/1e6:.1f}MB {'OK' if not ep_errs else 'FAIL: ' + '; '.join(ep_errs)}")
        errs.extend(f"{slug}: {e}" for e in ep_errs)
    print(f"[DRY-RUN {'PASS' if not errs else 'FAIL'}] {len(EPISODES) - len({e.split(':')[0] for e in errs})}/{len(EPISODES)} episodes valid, {len(errs)} error(s)")
    return 1 if errs else 0


def new_task(status: str = "pending") -> dict:
    return {"status": status, "job": None, "itype": None, "t0": 0.0, "attempts": 0, "tried": [], "stopping": False}


def init_state(n_shards: int, tag: str) -> dict:
    st = json.loads(STATE_F.read_text(encoding="utf-8")) if STATE_F.exists() else {}
    if st.get("tag") != tag or st.get("shards") != n_shards: st = {"tag": tag, "shards": n_shards, "episodes": {}}
    eps = st.setdefault("episodes", {})
    for slug, builder, total in EPISODES:
        e = eps.setdefault(slug, {"builder": builder, "total": total, "code_uri": "", "mp4_done": False, "size_mb": 0.0, "cdn_url": "", "cdn_status": 0, "shards": {}, "encode_job": new_task("idle")})
        for s in range(n_shards): e["shards"].setdefault(str(s), new_task("pending"))
        e.setdefault("encode_job", new_task("idle"))
    return st


def list_active_jobs(sm) -> dict[str, dict]:
    active: dict[str, dict] = {}
    for status in ("InProgress", "Stopping"):
        for j in sm.list_training_jobs(StatusEquals=status, MaxResults=100, SortBy="CreationTime", SortOrder="Descending")["TrainingJobSummaries"]:
            active[j["TrainingJobName"]] = sm.describe_training_job(TrainingJobName=j["TrainingJobName"])
    return active


def adopt_running(sm, st: dict, tag: str, n_shards: int) -> None:
    for jname, d in list_active_jobs(sm).items():
        if not jname.startswith("t4k-"): continue
        hp = d.get("HyperParameters", {})
        slug = hp.get("slug", "")
        if slug not in st["episodes"] or hp.get("tag") != tag: continue
        e, it = st["episodes"][slug], d["ResourceConfig"]["InstanceType"]
        if not e.get("code_uri"):
            for ch in d.get("InputDataConfig", []):
                if ch.get("ChannelName") == "code": e["code_uri"] = ch["DataSource"]["S3DataSource"]["S3Uri"]
        t0 = d["CreationTime"].timestamp() if d.get("CreationTime") else time.time()
        stopping = d["TrainingJobStatus"] == "Stopping"
        if hp.get("encode") == "only":
            t, lbl = e["encode_job"], "ENC"
        else:
            sidx = int(hp.get("shard_idx", "-1"))
            if sidx < 0 and (m := re.search(r"s(\d+)", hp.get("shard", ""))): sidx = int(m.group(1))
            if not (0 <= sidx < n_shards): continue
            t, lbl = e["shards"][str(sidx)], f"S{sidx}"
        t.update({"status": "running", "job": jname, "itype": it, "t0": t0, "stopping": stopping})
        if it not in t["tried"]: t["tried"].append(it)
        log(f"[ADOPT {lbl}] {slug} -> {jname} ({it}, {d['TrainingJobStatus']}/{d.get('SecondaryStatus','')})")


def pick_pool(proven: list[str], used: set[str], tried: list[str], prefer_top: bool = False) -> list[str]:
    base = POOL if prefer_top else (proven + [t for t in POOL if t not in proven])
    return list(dict.fromkeys([t for t in base if t not in used and t not in tried] + [t for t in base if t not in used] + list(POOL)))


def poll_task(sm, label: str, t: dict, active: dict[str, dict], proven: list[str]) -> None:
    if t["status"] != "running" or not t["job"]: return
    d = active.get(t["job"]) or sm.describe_training_job(TrainingJobName=t["job"])
    st, sec = d["TrainingJobStatus"], d.get("SecondaryStatus", "")
    if st == "Completed":
        t["status"], t["stopping"] = "done", False
        if t["itype"] and t["itype"] not in proven: proven.insert(0, t["itype"])
        log(f"[DONE] {label} ({t['itype']}) in {time.time() - t['t0']:.0f}s")
    elif st in ("Failed", "Stopped"):
        log(f"[{st.upper()}] {label} ({t['job']}): {d.get('FailureReason', '')[:200]}")
        t["attempts"] += 1; t["job"], t["itype"], t["stopping"] = None, None, False
        t["status"] = "pending" if t["attempts"] <= MAX_RETRIES else "failed"
        if t["status"] == "failed": log(f"[GIVEUP] {label} exceeded {MAX_RETRIES} retries")
    elif st == "InProgress" and not t["stopping"] and sec in ("Starting", "Pending", "") and (time.time() - t["t0"]) > STUCK_SEC:
        log(f"[FAILOVER >{int(STUCK_SEC)}s] {label} stuck {sec or 'Starting'} on {t['itype']} -> stopping {t['job']}")
        try: sm.stop_training_job(TrainingJobName=t["job"]); t["stopping"] = True
        except Exception as ex: log(f"[STOP ERR] {t['job']}: {ex}")


def check_mp4_and_encode(s3, slug: str, e: dict, tag: str, n_shards: int) -> None:
    if e["mp4_done"]: return
    if (hd := s3_head(s3, f"renders/{slug}/{slug}_{tag}_4k_60fps.mp4")) is not None:
        sz_mb = hd["ContentLength"] / 1e6; cdn_url, code = verify_cdn(slug, tag)
        e.update({"mp4_done": True, "size_mb": round(sz_mb, 2), "cdn_url": cdn_url, "cdn_status": code})
        for s in e["shards"].values():
            if s["status"] == "pending": s["status"] = "done"
        if e["encode_job"]["status"] in ("idle", "pending"): e["encode_job"]["status"] = "done"
        log(f"[MP4 READY] {slug}: {sz_mb:.2f} MB | HTTP {code} | {cdn_url}"); return
    ej = e["encode_job"]
    if all(s["status"] == "done" for s in e["shards"].values()) and ej["status"] in ("idle", "done"):
        if ej["status"] == "done":
            ej["attempts"] += 1
            if ej["attempts"] > MAX_RETRIES: ej["status"] = "failed"; log(f"[GIVEUP ENC] {slug}"); return
        have = s3_frames_set(s3, slug, tag)
        missing = [f for f in range(1, e["total"] + 1) if f not in have]
        if not missing:
            try: s3.delete_object(Bucket=BUCKET, Key=f"renders_frames/{slug}/{tag}/.encode_lock")
            except Exception: pass
            ej["status"] = "pending"; log(f"[ENCODE FALLBACK] {slug}: {len(have)}/{e['total']} PNGs in S3, MP4 missing -> queued --encode only")
        else:
            for sid in sorted({(f - 1) % n_shards for f in missing}):
                if e["shards"][str(sid)]["attempts"] < MAX_RETRIES: e["shards"][str(sid)]["status"] = "pending"
            log(f"[REQUEUE MISSING] {slug}: {len(missing)} missing PNGs -> requeued shards")


def try_launch(s3, st: dict, slug: str, e: dict, tag: str, samples: int, n_shards: int, itypes: list[str],
               encode: str, sidx: int, task: dict) -> tuple[bool, bool]:
    if not e.get("code_uri"): e["code_uri"] = SM4K.pack_4k_code(slug, tag); save_state(st)
    if encode == "only":
        try: s3.delete_object(Bucket=BUCKET, Key=f"renders_frames/{slug}/{tag}/.encode_lock")
        except Exception: pass
    lbl = f"enc{task['attempts']}" if encode == "only" else f"s{sidx}a{task['attempts']}"
    for it in itypes:
        try:
            job = SM4K.launch_4k(slug, e["builder"], tag, it, samples, e["total"], shard=lbl, encode=encode,
                                 shard_idx=(-1 if encode == "only" else sidx), num_shards=n_shards, code_uri=e["code_uri"])
            task.update({"status": "running", "job": job, "itype": it, "t0": time.time(), "stopping": False})
            if it not in task["tried"]: task["tried"].append(it)
            log(f"[LAUNCH] {slug} {lbl} -> {job} ({it}, KeepAlive=0)"); return True, False
        except Exception as ex:
            msg = str(ex); log(f"[LAUNCH WARN] {slug} {lbl} on {it}: {msg[:180]}")
            if "ResourceLimitExceeded" in msg and "concurrent" in msg.lower(): return False, True
    return False, False


def run_queue(args: argparse.Namespace) -> int:
    import boto3
    sm, s3 = boto3.client("sagemaker", region_name=REGION), boto3.client("s3", region_name=REGION)
    st, proven = init_state(args.shards, args.tag), []
    adopt_running(sm, st, args.tag, args.shards); save_state(st)
    log(f"[QUEUE START] {len(EPISODES)} eps (S3-12..S3-31) | tag={args.tag} | {args.samples}spp | {args.shards} shards | max_gpus={args.max_gpus}")
    while True:
        try:
            active = list_active_jobs(sm)
            for slug, _, _ in EPISODES:
                e = st["episodes"][slug]
                for sid, sh in e["shards"].items(): poll_task(sm, f"{slug} s{sid}", sh, active, proven)
                poll_task(sm, f"{slug} enc", e["encode_job"], active, proven)
                check_mp4_and_encode(s3, slug, e, args.tag, args.shards)
            save_state(st)
            if all(st["episodes"][s]["mp4_done"] for s, _, _ in EPISODES):
                log(f"[ALL DONE] All {len(EPISODES)} V7 4K60 MP4s verified on CloudFront!"); return 0
            active = list_active_jobs(sm)
            used_gpus = sum(gpu_count(d["ResourceConfig"]["InstanceType"]) for d in active.values())
            free, used_types = max(0, args.max_gpus - max(used_gpus, len(active))), {d["ResourceConfig"]["InstanceType"] for d in active.values()}
            for slug, _, _ in EPISODES:
                if free <= 0: break
                e = st["episodes"][slug]
                if not e["mp4_done"] and e["encode_job"]["status"] == "pending":
                    ok, full = try_launch(s3, st, slug, e, args.tag, args.samples, args.shards, pick_pool(proven, used_types, e["encode_job"]["tried"], True), "only", -1, e["encode_job"])
                    if ok: used_types.add(e["encode_job"]["itype"]); free -= 1; save_state(st)
                    if full: free = 0
            for slug, _, _ in EPISODES:
                if free <= 0: break
                e = st["episodes"][slug]
                if e["mp4_done"]: continue
                for sid in range(args.shards):
                    if free <= 0: break
                    sh = e["shards"][str(sid)]
                    if sh["status"] != "pending": continue
                    ok, full = try_launch(s3, st, slug, e, args.tag, args.samples, args.shards, pick_pool(proven, used_types, sh["tried"]), "auto", sid, sh)
                    if ok: used_types.add(sh["itype"]); free -= 1; save_state(st)
                    if full: free = 0; break
            if not any(not e["mp4_done"] and (any(s["status"] in ("pending", "running") for s in e["shards"].values()) or e["encode_job"]["status"] in ("pending", "running")) for e in st["episodes"].values()):
                done_n = sum(1 for e in st["episodes"].values() if e["mp4_done"])
                log(f"[QUEUE FINISHED] {done_n}/{len(EPISODES)} MP4s complete"); return 0 if done_n == len(EPISODES) else 1
        except Exception as ex:
            log(f"[POLL RECOVER] {type(ex).__name__}: {str(ex)[:220]} -> refreshing AWS clients in 10s")
            time.sleep(10)
            sm, s3 = boto3.client("sagemaker", region_name=REGION), boto3.client("s3", region_name=REGION)
            continue
        time.sleep(15)


def main() -> int:
    ap = argparse.ArgumentParser(description="Rolling 4-GPU Native 4K60 AWS SageMaker Queue (V7 S3-12..S3-31)")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--max-gpus", type=int, default=4)
    ap.add_argument("--samples", type=int, default=14); ap.add_argument("--tag", default="v7_cinema"); ap.add_argument("--shards", type=int, default=4)
    a = ap.parse_args()
    return dry_run(a.shards, a.samples, a.tag, a.max_gpus) if a.dry_run else run_queue(a)


if __name__ == "__main__": raise SystemExit(main())
