"""
render_mpfb_soldier_modal.py — Full HD (1080x1920) Pure Blender 5.3 Cycles GPU Single-Frame Render on Modal.com
of our Newton-Engine MPFB2 4K Rigged Special-Forces Soldier in a Photoreal Golden-Hour Military Basecamp!
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "studio-mpfb-soldier-fhd"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Byte-for-byte warm-cached Blender 5.3.0 + MPFB2 4K studio_image (0s build time!)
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
    timeout=900,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
)
def render_mpfb_soldier_fhd_remote(
    scene_script_text: str,
    cc0_assets_text: str,
    samples: int = 48,
    res_x: int = 1080,
    res_y: int = 1920,
) -> bytes:
    import subprocess

    Path("/tmp/cc0_assets.py").write_text(cc0_assets_text, encoding="utf-8")
    script_path = Path("/tmp/build_mpfb_soldier_frame_scene.py")
    script_path.write_text(scene_script_text, encoding="utf-8")
    out_png = Path("/tmp/mpfb_soldier_fhd.png")

    subprocess.run(
        [
            "/opt/blender/blender",
            "--background",
            "--python-exit-code", "1",
            "--python", str(script_path),
            "--",
            "--ar15-glb", "/mnt/studio_cache/ai_models/aaa_suppressed_ar15_textured.glb",
            "--out-png", str(out_png),
            "--device", "GPU",
            "--samples", str(samples),
            "--res-x", str(res_x),
            "--res-y", str(res_y),
        ],
        check=True,
    )
    studio_volume.commit()
    return out_png.read_bytes()


@app.local_entrypoint()
def main(
    out: str = "mpfb_soldier_fhd.png",
    samples: int = 48,
    res_x: int = 1080,
    res_y: int = 1920,
) -> None:
    repo = Path(__file__).resolve().parent.parent
    scene_script = (repo / "src" / "build_mpfb_soldier_frame_scene.py").read_text(encoding="utf-8")
    cc0_script = (repo / "src" / "cc0_assets.py").read_text(encoding="utf-8")
    png_bytes = render_mpfb_soldier_fhd_remote.remote(
        scene_script,
        cc0_script,
        samples=samples,
        res_x=res_x,
        res_y=res_y,
    )
    out_path = Path(out).resolve()
    out_path.write_bytes(png_bytes)
    print(f"Saved MPFB2 Golden-Hour Soldier Full HD Frame -> {out_path} ({len(png_bytes) / 1e6:.2f} MB)")
