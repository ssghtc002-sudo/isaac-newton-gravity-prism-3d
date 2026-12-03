"""
studio_modal.py — Persistent Modal Volume (`studio-cc0-volume`) & Shared 16-Bit Native-4K / QA-Strip Helpers

Provides zero-download-latency shared storage (`/mnt/studio_cache`) across all 10 parallel Modal GPU workers:
  - `/mnt/studio_cache/cc0/`       -> Poly Haven 32-bit `.exr` HDRIs, 2K/4K PBR maps, CC0 `.gltf` 3D models
  - `/mnt/studio_cache/ai_models/` -> Custom AI-generated `.glb` hero props (`src/ai_3d_gen_modal.py`)
  - `/mnt/studio_cache/renders/`   -> Zero-gRPC-overhead 16-bit PNG Native-4K (`2160x3840`) worker frame output!

CLI Usage (Pre-warm common studio HDRIs, PBR materials, and 3D props once into the persistent Volume):
  modal run src/studio_modal.py --warm-defaults
  modal run src/studio_modal.py --list-cache
"""
from __future__ import annotations

import os
from pathlib import Path
import modal

STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"

TURBO_GPU_POOL: list[str] = ["RTX-PRO-6000", "L40S"]
QA_GPU_POOL: list[str] = ["L40S", "L4"]
BATCH_SCALEDOWN_S: int = 15
SHARED_STUDIO_MODULES: tuple[str, ...] = (
    "cc0_assets.py",
    "cc0_clean_cache.py",
    "mpfb_characters.py",
    "studio_compositor.py",
    "studio_render_core.py",
    "studio_physics.py",
    "studio_animation.py",
    "studio_camera_presets.py",
    "studio_mocap_lipsync.py",
    "studio_rig_ik.py",
    "studio_vfx.py",
    "studio_framing_qa.py",
    "studio_audio_dsp.py",
    "qa_strip.py",
)

studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

DEFAULT_HDRIS: tuple[str, ...] = (
    "studio_small_09",
    "hospital_room_2",
    "kloppenheim_06_puresky",
    "industrial_sunset_puresky",
    "aircraft_workshop_01",
)

DEFAULT_PH_TEXTURES: tuple[str, ...] = (
    "asphalt_02",
    "concrete_floor_worn_001",
    "leather_red_02",
    "wood_table_worn_001",
    "brushed_concrete",
)

cache_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ca-certificates", "curl", "git")
    .run_commands(f"git clone --depth 1 {REPO_URL} /opt/newton_repo")
)

app = modal.App("studio-cc0-volume-manager")


def get_volume_mounts() -> dict[str, modal.Volume]:
    """Return `{ '/mnt/studio_cache': studio_volume }` for any episode's `@app.function(volumes=...)`."""
    return {STUDIO_MOUNT_PATH: studio_volume}


def interleave_frames(frames: list[int], n_workers: int) -> list[list[int]]:
    """Round-robin stripe `frames[i::n_workers]` across workers to eliminate heavy-frame stragglers."""
    if not frames:
        return []
    n = max(1, int(n_workers))
    return [chunk for i in range(n) if (chunk := list(frames[i::n]))]


def get_optix_worker_env(cache_dir: str = "/mnt/studio_cache/cc0") -> dict[str, str]:
    """Return worker subprocess env with OPTIX Cycles backend, GPU OIDN, and shared CC0 cache."""
    env = os.environ.copy()
    env["CYCLES_BACKEND"] = "OPTIX"
    env["OIDN_GPU"] = "1"
    env["STUDIO_CC0_CACHE"] = str(cache_dir)
    return env


@app.function(
    image=cache_image,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    cpu=4.0,
    memory=4096,
    timeout=1800,
)
def warm_volume_assets(
    hdris: list[str],
    textures: list[str],
    models: list[str],
    res: str = "2k",
) -> dict[str, int]:
    import subprocess
    import sys

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    if f"{repo_root}/src" not in sys.path:
        sys.path.insert(0, f"{repo_root}/src")

    import cc0_assets  # noqa: E402

    cc0_root = Path(STUDIO_MOUNT_PATH) / "cc0"
    (Path(STUDIO_MOUNT_PATH) / "ai_models").mkdir(parents=True, exist_ok=True)
    (Path(STUDIO_MOUNT_PATH) / "renders").mkdir(parents=True, exist_ok=True)

    counts = {"hdris": 0, "textures": 0, "models": 0}
    for h_id in hdris:
        p = cc0_assets.fetch_polyhaven_hdri(h_id, res=res, cache_dir=cc0_root)
        print(f"[Volume Warm] HDRI {h_id} -> {p.name} ({p.stat().st_size / 1e6:.2f} MB)", flush=True)
        counts["hdris"] += 1
    for t_id in textures:
        maps = cc0_assets.fetch_polyhaven_pbr(t_id, res=res, cache_dir=cc0_root)
        print(f"[Volume Warm] PBR {t_id} -> {list(maps.keys())}", flush=True)
        counts["textures"] += 1
    for m_id in models:
        p = cc0_assets.fetch_polyhaven_model(m_id, res=res, cache_dir=cc0_root)
        print(f"[Volume Warm] Model {m_id} -> {p}", flush=True)
        counts["models"] += 1

    studio_volume.commit()
    return counts


@app.function(
    image=cache_image,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    cpu=2.0,
    memory=2048,
    timeout=300,
)
def inspect_volume_cache() -> dict[str, list[str]]:
    studio_volume.reload()
    root = Path(STUDIO_MOUNT_PATH)
    summary: dict[str, list[str]] = {}
    for sub in (
        "cc0/hdris",
        "cc0/hdris_hdrmaps",
        "cc0/textures_ph",
        "cc0/textures_acg",
        "cc0/models_ph",
        "cc0/blendkit",
        "cc0/hra_organs",
        "cc0/zanatomy",
        "cc0/nasa_models",
        "cc0/printables",
        "cc0/icosa",
        "cc0/cmu_mocap",
        "mpfb_tactical_packs",
        "ai_models",
    ):
        d = root / sub
        summary[sub] = sorted(p.name for p in d.iterdir()) if d.is_dir() else []
    return summary


@app.local_entrypoint()
def main(
    warm_defaults: bool = False,
    list_cache: bool = False,
    models: str = "",
    hdris: str = "",
    textures: str = "",
    res: str = "2k",
) -> None:
    if list_cache:
        info = inspect_volume_cache.remote()
        for k, v in info.items():
            print(f"/{k}: {len(v)} items -> {v[:12]}")
        return

    h_list = [x.strip() for x in hdris.split(",") if x.strip()] or (list(DEFAULT_HDRIS) if warm_defaults else [])
    t_list = [x.strip() for x in textures.split(",") if x.strip()] or (list(DEFAULT_PH_TEXTURES) if warm_defaults else [])
    m_list = [x.strip() for x in models.split(",") if x.strip()]
    if not (h_list or t_list or m_list):
        print("Pass --warm-defaults, --list-cache, or --models/--hdris/--textures <csv>.")
        return
    res_counts = warm_volume_assets.remote(h_list, t_list, m_list, res=res)
    print(f"Committed to '{STUDIO_VOLUME_NAME}': {res_counts}")
