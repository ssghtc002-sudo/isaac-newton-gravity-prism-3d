"""
render_basecamp_soldier_modal.py — 5-Second (150f @ 30fps, 1080x1920 Full HD) Pure Blender 5.3 Cycles GPU
Render on Modal.com of the Photoreal Golden-Hour Military Basecamp + Rigged 261k-Face AAA Soldier +
Front-Projected 2K Face + AAA Textured Suppressed AR-15 + Synced Outdoor Rifle SFX!
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-basecamp-soldier-blender-5s"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Byte-for-byte warm-cached Blender 5.3.0 studio_image (0s build time!)
studio_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ca-certificates",
        "curl",
        "ffmpeg",
        "fontconfig",
        "git",
        "libass9",
        "libegl1",
        "libgl1",
        "libgomp1",
        "libsm6",
        "libxfixes3",
        "libxi6",
        "libxkbcommon0",
        "libxrender1",
        "libxxf86vm1",
        "unzip",
        "xorg",
        "xz-utils",
        "zip",
    )
    .env(
        {
            "HOME": "/root",
            "CYCLES_BACKEND": "CUDA",
            "OIDN_GPU": "0",
            "BLENDER_THREADS": "4",
            "OMP_NUM_THREADS": "4",
        }
    )
    .run_commands(
        "curl -fSL --retry 3 https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz -o /tmp/blender.tar.xz "
        "&& mkdir -p /opt/blender "
        "&& tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 "
        "&& rm -f /tmp/blender.tar.xz",
        "git clone --depth 1 -q https://github.com/makehumancommunity/mpfb2.git /tmp/mpfb2 "
        "&& (cd /tmp/mpfb2/src && zip -qr /tmp/mpfb.zip mpfb) "
        "&& /opt/blender/blender -b --command extension install-file -r user_default -e /tmp/mpfb.zip "
        "&& rm -rf /tmp/mpfb2 /tmp/mpfb.zip",
    )
    .run_commands(
        f"git clone --depth 1 {REPO_URL} /opt/newton_repo "
        f"&& mkdir -p /tmp/mpfb_packs "
        f"&& curl -fSL --retry 3 '{ASSET_URL}' -o /tmp/mpfb_packs/mpfb_newton_v8_4k_assets.zip "
        "&& MPFB_PACKS_DIR=/tmp/mpfb_packs /opt/blender/blender --background --python-exit-code 1 "
        "--python /opt/newton_repo/src/install_mpfb_packs.py "
        "&& rm -rf /tmp/mpfb_packs",
    )
)


@app.function(
    image=studio_image,
    gpu=["L40S", "A100-40GB", "L4", "A10G"],
    cpu=4.0,
    memory=12288,
    timeout=1800,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
)
def render_basecamp_5s_remote(
    scene_script_text: str,
    cc0_assets_text: str,
    ref_img_bytes: bytes,
    samples: int = 28,
    res_x: int = 1080,
    res_y: int = 1920,
    frames_csv: str = "",
) -> tuple[bytes, bytes, bytes]:
    import math
    import random
    import struct
    import subprocess
    import wave

    Path("/tmp/frames").mkdir(parents=True, exist_ok=True)
    Path("/tmp/cc0_assets.py").write_text(cc0_assets_text, encoding="utf-8")
    script_path = Path("/tmp/build_basecamp_soldier_blender_scene.py")
    script_path.write_text(scene_script_text, encoding="utf-8")
    ref_path = Path("/tmp/basecamp_soldier_apose_ref.jpg")
    ref_path.write_bytes(ref_img_bytes)

    cmd = [
        "/opt/blender/blender",
        "--background",
        "--python-exit-code", "1",
        "--python", str(script_path),
        "--",
        "--soldier-glb", "/mnt/studio_cache/ai_models/aaa_basecamp_soldier_apose.glb",
        "--ar15-glb", "/mnt/studio_cache/ai_models/aaa_suppressed_ar15_textured.glb",
        "--ref-img", str(ref_path),
        "--out-dir", "/tmp/frames",
        "--device", "GPU",
        "--samples", str(samples),
        "--res-x", str(res_x),
        "--res-y", str(res_y),
    ]
    if frames_csv.strip():
        cmd.extend(["--frames", frames_csv.strip()])

    subprocess.run(cmd, check=True)
    studio_volume.commit()

    kf1 = Path("/tmp/frames/frame_0001.png").read_bytes() if Path("/tmp/frames/frame_0001.png").exists() else b""
    kf78 = Path("/tmp/frames/frame_0078.png").read_bytes() if Path("/tmp/frames/frame_0078.png").exists() else b""

    if frames_csv.strip():
        return b"", kf1, kf78

    # Synthesize outdoor golden-hour desert wind + subtle weapon raise rustle + 3 crisp suppressed 5.56mm shots!
    sr = 48000
    dur = 5.0
    n_samples = int(sr * dur)
    shot_times = [77 / 30.0, 105 / 30.0, 129 / 30.0]
    rng = random.Random(108)

    buf_l = [0.0] * n_samples
    buf_r = [0.0] * n_samples
    lp = 0.0
    for i in range(n_samples):
        w = (rng.random() * 2.0 - 1.0) * 0.035
        lp = lp * 0.985 + w * 0.015
        buf_l[i] = lp * (0.9 + 0.1 * math.sin(i / sr * 0.9))
        buf_r[i] = lp * (0.9 + 0.1 * math.cos(i / sr * 0.7))

    for st in shot_times:
        start_i = int(st * sr)
        for k in range(int(0.45 * sr)):
            idx = start_i + k
            if idx >= n_samples:
                break
            t = k / sr
            thump = math.sin(2.0 * math.pi * (68.0 * math.exp(-t * 14.0)) * t) * math.exp(-t * 20.0) * 0.80
            crack = (rng.random() * 2.0 - 1.0) * math.exp(-t * 34.0) * 0.78
            bolt = 0.0
            if 0.012 <= t <= 0.055:
                tb = t - 0.012
                bolt = (math.sin(2 * math.pi * 2450 * tb) + 0.5 * math.sin(2 * math.pi * 4120 * tb)) * math.exp(-tb * 75.0) * 0.28
            echo = (rng.random() * 2.0 - 1.0) * math.exp(-t * 6.5) * 0.16
            sig = thump + crack + bolt + echo
            buf_l[idx] += sig * 0.95
            buf_r[idx] += sig * 1.00

        clink_i = int((st + 0.58) * sr)
        for k in range(int(0.14 * sr)):
            idx = clink_i + k
            if idx >= n_samples:
                break
            t = k / sr
            clink = (math.sin(2 * math.pi * 4920 * t) + 0.65 * math.sin(2 * math.pi * 7340 * t)) * math.exp(-t * 38.0) * 0.11
            buf_l[idx] += clink * 0.45
            buf_r[idx] += clink * 1.0

    wav_path = "/tmp/basecamp_ar15_5s.wav"
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for l_val, r_val in zip(buf_l, buf_r):
            lv = max(-1.0, min(1.0, l_val))
            rv = max(-1.0, min(1.0, r_val))
            frames.extend(struct.pack("<hh", int(lv * 31000), int(rv * 31000)))
        wf.writeframes(bytes(frames))

    mp4_path = "/tmp/basecamp_soldier_blender_5s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", "30",
            "-i", "/tmp/frames/frame_%04d.png",
            "-i", wav_path,
            "-c:v", "libx264",
            "-profile:v", "high",
            "-crf", "15",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "320k",
            "-ar", "48000",
            "-shortest",
            "-movflags", "+faststart",
            mp4_path,
        ],
        check=True,
    )
    return Path(mp4_path).read_bytes(), kf1, kf78


@app.local_entrypoint()
def main(
    out: str = "basecamp_soldier_blender_5s.mp4",
    kf1_out: str = "basecamp_soldier_frame01.png",
    kf78_out: str = "basecamp_soldier_frame78.png",
    samples: int = 28,
    res_x: int = 1080,
    res_y: int = 1920,
    frames: str = "",
) -> None:
    repo = Path(__file__).resolve().parent.parent
    scene_script = (repo / "src" / "build_basecamp_soldier_blender_scene.py").read_text(encoding="utf-8")
    cc0_script = (repo / "src" / "cc0_assets.py").read_text(encoding="utf-8")
    ref_bytes = (repo / "assets_refs" / "basecamp_soldier_apose_ref.jpg").read_bytes()
    mp4_bytes, f1_bytes, f78_bytes = render_basecamp_5s_remote.remote(
        scene_script,
        cc0_script,
        ref_bytes,
        samples=samples,
        res_x=res_x,
        res_y=res_y,
        frames_csv=frames,
    )
    if mp4_bytes:
        Path(out).resolve().write_bytes(mp4_bytes)
        print(f"Saved Pure Blender Basecamp 5s Full HD MP4 -> {out} ({len(mp4_bytes) / 1e6:.2f} MB)")
    if f1_bytes:
        Path(kf1_out).resolve().write_bytes(f1_bytes)
        print(f"Saved Frame 1 -> {kf1_out} ({len(f1_bytes) / 1e6:.2f} MB)")
    if f78_bytes:
        Path(kf78_out).resolve().write_bytes(f78_bytes)
        print(f"Saved Frame 78 -> {kf78_out} ({len(f78_bytes) / 1e6:.2f} MB)")
