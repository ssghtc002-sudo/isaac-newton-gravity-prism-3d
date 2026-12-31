#!/usr/bin/env python3
"""Sequential 4-Shard Native 720p30 (36 spp) AWS Queue + CloudFront Invalidation + 5s Live-MP4 QA for Wave-4 (S3-22..S3-31)."""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
import boto3

REPO = Path(__file__).resolve().parents[1]
CDN_BASE = "https://d3o5oj0m014z9c.cloudfront.net"
CF_DIST = "EIW3WIOCAI1UN"
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")
STATE_F = Path("/tmp/wave4_720p_queue_state.json")

EPISODES: list[tuple[str, str, str, int]] = [
    ("S3-22", "how-much-ice-stops-bullet", "build_ice_scene", 1284),
    ("S3-23", "how-many-lego-bricks-stop-bullet", "build_lego_scene", 1296),
    ("S3-24", "how-many-coins-stop-bullet", "build_coins_scene", 1236),
    ("S3-25", "how-many-watermelons-stop-bullet", "build_watermelons_scene", 1320),
    ("S3-26", "can-diamond-stop-bullet", "build_diamond_scene", 1260),
    ("S3-27", "can-rubber-band-ball-stop-bullet", "build_rubberband_scene", 1266),
    ("S3-28", "can-padlock-stop-bullet", "build_padlock_scene", 1314),
    ("S3-29", "how-many-car-tires-stop-bullet", "build_cartires_scene", 1332),
    ("S3-30", "can-oobleck-stop-bullet", "build_oobleck_scene", 1344),
    ("S3-31", "how-many-bricks-stop-bullet", "build_bricks_scene", 1254),
]


def invalidate_cf(path: str) -> None:
    cf = boto3.client("cloudfront")
    ref = f"w4-720p-{int(time.time() * 1000)}"
    inv = cf.create_invalidation(
        DistributionId=CF_DIST,
        InvalidationBatch={"Paths": {"Quantity": 1, "Items": [path]}, "CallerReference": ref},
    )["Invalidation"]["Id"]
    print(f"[CF INVALIDATE] {inv} -> {path}", flush=True)
    for _ in range(60):
        st = cf.get_invalidation(DistributionId=CF_DIST, Id=inv)["Invalidation"]["Status"]
        if st == "Completed":
            print(f"[CF COMPLETED] {inv}", flush=True)
            return
        time.sleep(5)


def s3_exists(s3, key: str) -> bool:
    try:
        s3.head_object(Bucket=BUCKET, Key=key)
        return True
    except Exception:
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v7_cinema")
    ap.add_argument("--shards", type=int, default=4)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--only", default="", help="Comma-separated slugs to render")
    ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--skip-qa5s", action="store_true")
    args = ap.parse_args()

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    s3 = boto3.client("s3", region_name="ap-southeast-2")
    state = json.loads(STATE_F.read_text()) if STATE_F.exists() else {}

    queue = [e for e in EPISODES if not only or e[1] in only or e[0] in only]
    print(f"[W4 720p QUEUE] {len(queue)} episode(s), tag={args.tag}, shards={args.shards}, {args.fps}fps @ {args.samples}spp", flush=True)
    for code, slug, builder, tf in queue:
        mp4_name = f"{slug}_{args.tag}_720p_{args.fps}fps.mp4"
        s3_key = f"renders/{slug}/{mp4_name}"
        cf_path = f"/{slug}/{mp4_name}"
        cdn_url = f"{CDN_BASE}{cf_path}"
        existed = s3_exists(s3, s3_key)
        if args.skip_done and existed and state.get(slug, {}).get("status") == "DONE":
            print(f"[SKIP DONE] {code} {slug} -> {cdn_url}", flush=True)
            continue

        t0 = time.time()
        print(f"\n=== [{code}] RENDERING {slug} ({builder}, tf={tf}) ===", flush=True)
        cmd = [
            sys.executable, "-u", str(REPO / "scripts" / "run_720p_aws_fast.py"),
            slug, builder, args.tag,
            "--shards", str(args.shards), "--fps", str(args.fps),
            "--samples", str(args.samples), "--total-src", str(tf),
        ]
        subprocess.run(cmd, cwd=str(REPO), check=True)
        if existed:
            invalidate_cf(cf_path)

        qa_summary = {}
        if not args.skip_qa5s:
            qdir = Path(f"/tmp/wave4_720p_qa/{slug}")
            qdir.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [sys.executable, "-u", str(REPO / "scripts" / "qa_full_video_5s.py"),
                 cdn_url, "--slug", slug, "--out-dir", str(qdir)],
                cwd=str(REPO), check=True,
            )
            rep_f = qdir / "report.json"
            if rep_f.exists():
                qa_summary = json.loads(rep_f.read_text())

        # Verify HTTP 206
        code_http = 0
        with urllib.request.urlopen(urllib.request.Request(cdn_url, headers={"Range": "bytes=0-1023"}), timeout=15) as r:
            code_http = r.status
        state[slug] = {
            "code": code, "status": "DONE", "cdn_url": cdn_url, "http": code_http,
            "elapsed_s": round(time.time() - t0, 1),
            "qa_black": qa_summary.get("video", {}).get("black_count"),
            "qa_white": qa_summary.get("video", {}).get("whiteout_count"),
            "qa_glitches": qa_summary.get("video", {}).get("glitch_pop_count"),
            "qa_lufs": qa_summary.get("audio", {}).get("integrated_lufs"),
        }
        STATE_F.write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(f"[DONE {code}] {slug} in {time.time()-t0:.1f}s -> {cdn_url} (HTTP {code_http})", flush=True)


if __name__ == "__main__":
    main()
