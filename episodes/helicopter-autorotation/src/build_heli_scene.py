"""
build_heli_scene.py — Master Unified 1:1 Scene Assembler & CLI Renderer (V3 Pro, Blender 5.3.0)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

Exact Unified 1:1 Build Order (guarantees `0.000 mm` local-to-world alignment inside `Heli_Root`):
  1. `heli_env.build_environment`       -> Moody golden-hour sky, rectangular glass skyline, soft mist & 18 m helipad
  2. `helicopter_asset.build_helicopter_assets` -> World-Identity `Heli_Root`, hollow-cabin H145, clutch & maple seed
  3. `heli_cockpit.build_heli_cockpit`  -> Interior seats, glass MFDs, pulsing ENG OUT, levers & cabin lights inside `Heli_Root`
  4. `characters.build_characters`      -> 2 olive-tactical 4K MPFB2 pilots parented directly inside `Heli_Root`
  5. `heli_fx.build_fx`                 -> Turbine blast/embers/12 soot puffs, 64-seg airflow/maple ribbons & dust wave
  6. `helicopter_asset.animate_helicopter` -> Unified 1800-frame flight trajectory on `Heli_Root`
  7. `cinema_camera.build_camera`       -> Seamless 5-Act heli-local fly-through + bokeh cockpit + flare-to-touchdown
  8. `labels_3d.build_labels`           -> 6 razor-sharp V12 obsidian 3D engineering callouts

Supports `--frame-step`, `--preview-frames`, `--start-frame/--end-frame`, `--samples`, `--scale`, `--frames-dir`.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import bpy  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import characters  # noqa: E402
import cinema_camera  # noqa: E402
import heli_cockpit  # noqa: E402
import heli_contract as C  # noqa: E402
import heli_env  # noqa: E402
import heli_fx  # noqa: E402
import helicopter_asset  # noqa: E402
import labels_3d  # noqa: E402

DEFAULT_PREVIEW_FRAMES: list[int] = [26, 60, 108, 148, 195, 315, 420, 740, 1125, 1375, 1515, 1710]


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def _configure_render(samples: int, scale_pct: int, total_frames: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = int(scale_pct)
    scene.render.fps = C.FPS
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94

    # AgX - Punchy cinematic color management (V12 standard)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.05

    cycles = scene.cycles
    cycles.samples = int(samples)
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.025
    cycles.use_denoising = True
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.transmission_bounces = 6
    cycles.transparent_max_bounces = 18  # V12 rule: >= 16 for stacked mist/glass/X-ray!
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False
    cycles.sample_clamp_indirect = 8.0

    # Auto-select OPTIX / CUDA GPU on Modal workers, fallback cleanly to CPU locally
    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ready = False
    if prefs is not None:
        cprefs = prefs.preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == dev_type]
                if gpus:
                    for d in cprefs.devices:
                        d.use = d.type == dev_type
                    cycles.device = "GPU"
                    gpu_ready = True
                    break
            except Exception:
                continue
    if not gpu_ready:
        cycles.device = "CPU"


def build_scene(samples: int = 16, scale_pct: int = 100, total_frames: int = C.TOTAL_FRAMES) -> bpy.types.Scene:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _configure_render(samples=samples, scale_pct=scale_pct, total_frames=total_frames)

    col_env = _get_or_create_collection("01_Environment")
    col_heli = _get_or_create_collection("02_H145_Airframe")
    col_cockpit = _get_or_create_collection("03_H145_Cockpit")
    col_chars = _get_or_create_collection("04_Olive_Crew")
    col_fx = _get_or_create_collection("05_Cinema_FX")
    col_cam = _get_or_create_collection("06_Camera")
    col_labels = _get_or_create_collection("07_Labels3D")

    # Unified 1:1 Build Sequence (Heli_Root stays at World Identity until all interior/crew/FX children are parented!)
    heli_env.build_environment(col_env, total_frames=total_frames)
    heli_res = helicopter_asset.build_helicopter_assets(col_heli, total_frames=total_frames)
    heli_root = heli_res["heli_root"]
    maple_root = heli_res["maple"]

    heli_cockpit.build_heli_cockpit(heli_root, col_cockpit, total_frames=total_frames)
    characters.build_characters(heli_root, col_chars, total_frames=total_frames)
    heli_fx.build_fx(heli_root, maple_root, col_fx, total_frames=total_frames)

    # Now animate unified `Heli_Root` across all 1800 frames!
    helicopter_asset.animate_helicopter(heli_root, total_frames=total_frames)

    cam_res = cinema_camera.build_camera(col_cam, total_frames=total_frames)
    labels_3d.build_labels(col_labels, cam_res["cam"], total_frames=total_frames)

    bpy.context.scene.frame_set(1)
    print(f"[build_heli_scene] Built Unified 1:1 Airbus H145 V3 Pro scene in {time.time() - t0:.1f}s!", flush=True)
    return bpy.context.scene


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & render Episode #5 Helicopter Autorotation V3 Pro")
    ap.add_argument("--start-frame", type=int, default=1)
    ap.add_argument("--end-frame", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--frame-step", type=int, default=1)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", type=str, default="")
    ap.add_argument("--preview-frames", type=str, default="")
    ap.add_argument("--save-blend", type=str, default="")
    return ap.parse_args(argv)


def main() -> int:
    args = _parse_args()
    scene = build_scene(samples=args.samples, scale_pct=args.scale, total_frames=C.TOTAL_FRAMES)

    if args.save_blend:
        Path(args.save_blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)

    if not args.frames_dir:
        return 0

    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.preview_frames:
        if args.preview_frames.strip().lower() == "default":
            target_frames = DEFAULT_PREVIEW_FRAMES
        else:
            target_frames = [int(x.strip()) for x in args.preview_frames.split(",") if x.strip()]
    else:
        target_frames = list(range(args.start_frame, args.end_frame + 1, max(1, args.frame_step)))

    for f in target_frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(str(out_dir), f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
