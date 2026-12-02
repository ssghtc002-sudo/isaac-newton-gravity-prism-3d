"""
render_ai3d_firing_5s_modal.py — 5-Second (150f @ 30fps, 720x1280) Cycles GPU Video on Modal
rendering the Rigged Photoreal Hero Character gripping & firing the AI-3D Glock 19 Gen 5
with live facial expressions, 3D hair/beard, photoreal eyes, tactical plate carrier vest,
muzzle flashes, brass casing ejection, and synced 9mm gunshot SFX.
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-ai-3d-firing-5s"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Exact byte-for-byte match with cached studio image (instant warm boot on Modal + all 4K MPFB2 packs installed!)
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
    memory=8192,
    timeout=900,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
)
def render_5s_video_remote(scene_script_text: str) -> bytes:
    import math
    import random
    import struct
    import subprocess
    import wave

    Path("/tmp/frames").mkdir(parents=True, exist_ok=True)
    script_path = Path("/tmp/build_ai3d_firing_5s_scene.py")
    script_path.write_text(scene_script_text, encoding="utf-8")

    subprocess.run(
        [
            "/opt/blender/blender",
            "--background",
            "--python-exit-code", "1",
            "--python", str(script_path),
            "--",
            "--glock-glb", "/mnt/studio_cache/ai_models/glock19_gen5.glb",
            "--out-dir", "/tmp/frames",
            "--device", "GPU",
            "--samples", "20",
            "--res-x", "720",
            "--res-y", "1280",
        ],
        check=True,
    )

    # Synthesize punchy 5.0s stereo 9mm gunshots + metallic slide rack + brass clinks synced to SHOT_FRAMES = (42, 76, 110)
    sr = 48000
    dur = 5.0
    n_samples = int(sr * dur)
    shot_times = [41 / 30.0, 75 / 30.0, 109 / 30.0]
    rng = random.Random(42)

    buf_l = [0.0] * n_samples
    buf_r = [0.0] * n_samples

    # Subtle continuous room tone
    for i in range(n_samples):
        rt = (rng.random() * 2.0 - 1.0) * 0.004
        buf_l[i] = rt
        buf_r[i] = rt

    # 3 booming 9mm gunshots + shell casing clinks
    for st in shot_times:
        start_i = int(st * sr)
        shot_len = int(0.48 * sr)
        for k in range(shot_len):
            idx = start_i + k
            if idx >= n_samples:
                break
            t = k / sr
            sub = math.sin(2.0 * math.pi * (56.0 * math.exp(-t * 10.0)) * t) * math.exp(-t * 14.0) * 0.74
            crack = (rng.random() * 2.0 - 1.0) * math.exp(-t * 28.0) * 0.92
            tail = (rng.random() * 2.0 - 1.0) * math.exp(-t * 7.2) * 0.24
            sig = sub + crack + tail
            buf_l[idx] += sig * 0.92
            buf_r[idx] += sig * 1.00

        # Brass shell casing metallic clink ~0.58s after shot
        clink_i = int((st + 0.58) * sr)
        for k in range(int(0.14 * sr)):
            idx = clink_i + k
            if idx >= n_samples:
                break
            t = k / sr
            clink = (
                math.sin(2 * math.pi * 4480 * t) + 0.65 * math.sin(2 * math.pi * 6920 * t)
            ) * math.exp(-t * 36.0) * 0.15
            buf_l[idx] += clink * 0.45
            buf_r[idx] += clink * 1.0

    wav_path = "/tmp/gunshots_5s.wav"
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

    mp4_path = "/tmp/ai3d_character_firing_5s.mp4"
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
    return Path(mp4_path).read_bytes()


@app.local_entrypoint()
def main(out: str = "ai3d_character_firing_5s.mp4") -> None:
    scene_script = (Path(__file__).resolve().parent / "build_ai3d_firing_5s_scene.py").read_text(encoding="utf-8")
    mp4_bytes = render_5s_video_remote.remote(scene_script)
    out_path = Path(out).resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"Saved rigged 5s video -> {out_path} ({len(mp4_bytes) / 1e6:.2f} MB)")
