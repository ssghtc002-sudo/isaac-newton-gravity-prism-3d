"""
build_airplane_scene.py — Master Blender 5.3.0 V14 Scene Assembler & CLI Renderer
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames, 30.0 s).

V14 Master Cinema Render Configuration:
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

import airplane_contract as C  # noqa: E402
import cabin_env  # noqa: E402
import cinema_camera  # noqa: E402
import labels_3d  # noqa: E402
import passenger_character  # noqa: E402
import plug_door_asset  # noqa: E402

DEFAULT_PREVIEW_FRAMES: list[int] = [1, 30, 72, 144, 235, 390, 520, 760, 840, 995, 1130, 1275, 1340, 1460, 1640]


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

    # V14 Real Cycles Motion Blur for silky 60fps handle yanks, 5-SUV lock & 170-mph hurricane ribbons!
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.40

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
    cycles.transmission_bounces = 10
    cycles.transparent_max_bounces = 18
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False
    cycles.sample_clamp_direct = 14.0
    cycles.sample_clamp_indirect = 7.0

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
    if gpu_ready:
        if hasattr(cycles, "denoising_use_gpu"):
            try:
                cycles.denoising_use_gpu = True
            except Exception:
                pass
    else:
        cycles.device = "CPU"


def build_scene(samples: int = 16, scale_pct: int = 100, total_frames: int = C.TOTAL_FRAMES) -> bpy.types.Scene:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _configure_render(samples=samples, scale_pct=scale_pct, total_frames=total_frames)

    col_env = _get_or_create_collection("01_Cabin_Sky_Environment")
    col_door = _get_or_create_collection("02_Hero_PlugDoor_SUVs_WindFX")
    col_char = _get_or_create_collection("03_Passenger_Actor")
    col_cam = _get_or_create_collection("04_Cinema_Camera")
    col_labels = _get_or_create_collection("05_Labels3D")

    print("[Scene 1/5] Building Commercial Airliner Cabin, Storm Clouds & 700ft Approach Sky...", flush=True)
    cabin_env.build_environment(col_env, total_frames=total_frames)

    print("[Scene 2/5] Building Multi-Part Wedge Plug Door, 12 Stops, 5 Wireframe SUVs & 170-mph Wind FX...", flush=True)
    plug_door_asset.build_plug_door_and_fx(col_door, total_frames=total_frames)

    print("[Scene 3/5] Building 4K MPFB2 Passenger Actor & 6-Beat Handle-Yank/Stagger Acting...", flush=True)
    passenger_character.build_passenger(col_char, total_frames=total_frames)

    print("[Scene 4/5] Building 6-Beat Cinema Camera & Shallow-DOF Rig...", flush=True)
    cinema_camera.build_camera(col_cam, total_frames=total_frames)

    print("[Scene 5/5] Building 3 AgX-Safe Obsidian Engineering Plaques...", flush=True)
    labels_3d.build_labels(col_labels, total_frames=total_frames)

    scene = bpy.context.scene
    scene.cycles.transparent_max_bounces = max(18, int(scene.cycles.transparent_max_bounces))
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[build_airplane_scene] Built Episode #17 V14 Master Cinema scene in {time.time() - t0:.1f}s!", flush=True)
    return scene


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & render Episode #17 Airplane Exit Door (V14)")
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
