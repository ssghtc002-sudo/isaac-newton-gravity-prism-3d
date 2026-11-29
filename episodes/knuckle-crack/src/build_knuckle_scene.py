"""
build_knuckle_scene.py — Master Blender 5.3.0 V14 Scene Assembler & CLI Renderer
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames, 30.0 s).

V14 Render Configuration:
  - Cycles OPTIX/CUDA + GPU OIDN, AgX - Punchy, transparent_max_bounces = 18
  - Real Cycles Motion Blur ENABLED (`use_motion_blur = True`, `motion_blur_shutter = 0.40`)
  - Supports `--start-frame`, `--end-frame`, `--frame-step`, `--samples`, `--scale`, `--frames-dir`, `--preview-frames`.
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
import hero_joint_asset  # noqa: E402
import knuckle_contract as C  # noqa: E402
import knuckle_env  # noqa: E402
import knuckle_fx  # noqa: E402
import labels_3d  # noqa: E402

DEFAULT_PREVIEW_FRAMES: list[int] = [1, 48, 120, 195, 260, 440, 760, 865, 1050, 1068, 1380, 1680]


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

    # V14 Real Cycles Motion Blur for silky 60fps finger flex & cavitation collapse!
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.40

    # AgX - Punchy color management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.00

    cycles = scene.cycles
    cycles.samples = int(samples)
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.025
    cycles.use_denoising = True
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.transmission_bounces = 8
    cycles.transparent_max_bounces = 18  # >= 16 for stacked capsule + fluid + refractive bubble + X-ray!
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False
    cycles.sample_clamp_indirect = 8.0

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

    col_env = _get_or_create_collection("01_BiomechStudio_Env")
    col_hero = _get_or_create_collection("02_Hero_MCP_Joints")
    col_chars = _get_or_create_collection("03_Protagonist_Actor")
    col_fx = _get_or_create_collection("04_Acoustic_Optical_FX")
    col_cam = _get_or_create_collection("05_Cinema_Camera")
    col_labels = _get_or_create_collection("06_Labels3D")

    knuckle_env.build_environment(col_env, total_frames=total_frames)
    hero_joint_asset.build_hero_joint_assets(col_hero, total_frames=total_frames)
    characters.build_characters(col_chars, total_frames=total_frames)
    knuckle_fx.build_fx(col_fx, total_frames=total_frames)
    cinema_camera.build_camera(col_cam, total_frames=total_frames)
    labels_3d.build_labels(col_labels, total_frames=total_frames)

    bpy.context.scene.frame_set(1)
    print(f"[build_knuckle_scene] Built Episode #6 V14 Master Cinema scene in {time.time() - t0:.1f}s!", flush=True)
    return bpy.context.scene


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & render Episode #6 Knuckle Cracking (V14)")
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
