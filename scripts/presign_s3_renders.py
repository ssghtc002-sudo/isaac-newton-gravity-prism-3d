"""Verify S3 objects and generate fresh 7-day presigned download URLs on any machine.

Run after configuring fresh AWS credentials (ap-southeast-2):
  python3 scripts/presign_s3_renders.py
"""
import os
import urllib.request
import boto3
from botocore.exceptions import ClientError

REGION = os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2")
BUCKET = os.environ.get("STUDIO_S3_BUCKET", "sagemaker-ap-southeast-2-444127970371")

SEASON1_4K = [
    ("01 AK-47 Mud Piston", "ak47-mud-piston", "renders/ak47-mud-piston/ak47-mud-piston_4k-ak47b_4k_60fps.mp4", "build_ak47_scene", "4k-ak47b"),
    ("02 Minigun 6000 RPM", "minigun-6000-rpm", "renders/minigun-6000-rpm/minigun-6000-rpm_4k-minigunb_4k_60fps.mp4", "build_minigun_scene", "4k-minigunb"),
    ("03 Sniper Rifling Spin", "sniper-rifling-spin", "renders/sniper-rifling-spin/sniper-rifling-spin_4k-sniper_4k_60fps.mp4", "build_sniper_scene", "4k-sniper"),
    ("04 Shotgun Shell Wad", "shotgun-shell-wad", "renders/shotgun-shell-wad/shotgun-shell-wad_4k-shotgun_4k_60fps.mp4", "build_shotgun_scene", "4k-shotgun"),
    ("05 Revolver Timing", "revolver-cylinder-timing", "renders/revolver-cylinder-timing/revolver-cylinder-timing_4k-revolver_4k_60fps.mp4", "build_revolver_scene", "4k-revolver"),
    ("06 Hollow-Point Mushroom", "hollow-point-mushroom", "renders/hollow-point-mushroom/hollow-point-mushroom_4k-hollow_4k_60fps.mp4", "build_hollowpoint_scene", "4k-hollow"),
    ("07 CornerShot Hinge", "cornershot-hinge-gun", "renders/cornershot-hinge-gun/cornershot-hinge-gun_4k-corner_4k_60fps.mp4", "build_cornershot_scene", "4k-corner"),
    ("08 KRISS Vector Super V", "kriss-vector-recoil", "renders/kriss-vector-recoil/kriss-vector-recoil_4k-vector_4k_60fps.mp4", "build_vector_scene", "4k-vector"),
    ("09 Tracer Bullet Glow", "tracer-bullet-glow", "renders/tracer-bullet-glow/tracer-bullet-glow_4k-tracer_4k_60fps.mp4", "build_tracer_scene", "4k-tracer"),
    ("10 Glock Switch Auto", "glock-switch-auto", "renders/glock-switch-auto/glock-switch-auto_4k-glock_4k_60fps.mp4", "build_glockswitch_scene", "4k-glock"),
]

SEASON2_DELIVERED = [
    ("S2-02 V2.4 How a Bullet Works (9.6/10)", "renders/how-bullet-works/how-bullet-works_s2-02-v24-720p_720p_24fps.mp4"),
    ("S2-06 V2 How a Heat-Seeking Missile Works (9.3/10)", "renders/how-heat-seeking-missile-works/how-heat-seeking-missile-works_s2-06-v2-720p_720p_24fps.mp4"),
]


def presign_and_check(s3, key: str, fname: str) -> tuple[float, int, str]:
    head = s3.head_object(Bucket=BUCKET, Key=key)
    mb = head["ContentLength"] / (1024 * 1024)
    url = s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": BUCKET,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="{fname}"',
            "ResponseContentType": "video/mp4",
        },
        ExpiresIn=7 * 86400,
    )
    req = urllib.request.Request(url, headers={"Range": "bytes=0-1023"})
    with urllib.request.urlopen(req, timeout=20) as r:
        code = r.status
    return mb, code, url


def main() -> None:
    s3 = boto3.client("s3", region_name=REGION)
    print("=== SEASON 1 — NATIVE 4K (2160x3840 @ 60fps) ===")
    missing = []
    for title, slug, key, builder, tag in SEASON1_4K:
        try:
            mb, code, url = presign_and_check(s3, key, f"{slug}_4k_60fps.mp4")
            print(f"[OK {code}] {title:26s} | {mb:6.1f} MB | {url}")
        except ClientError:
            missing.append((title, slug, builder, tag))
            print(f"[MISSING] {title:26s} | s3://{BUCKET}/{key}")

    print("\n=== SEASON 2 — DELIVERED V2 (720p @ 24fps) ===")
    for title, key in SEASON2_DELIVERED:
        try:
            mb, code, url = presign_and_check(s3, key, key.split("/")[-1])
            print(f"[OK {code}] {title:50s} | {mb:5.1f} MB | {url}")
        except ClientError:
            print(f"[MISSING] {title:50s} | s3://{BUCKET}/{key}")

    if missing:
        print("\n=== RE-LAUNCH COMMANDS FOR MISSING 4K EPISODES ===")
        for title, slug, builder, tag in missing:
            print(f"python3 src/sm_turbo_4k.py {slug} {builder} {tag} ml.g6.4xlarge 12")


if __name__ == "__main__":
    main()
