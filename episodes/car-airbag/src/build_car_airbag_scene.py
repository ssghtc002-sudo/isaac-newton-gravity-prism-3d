"""build_car_airbag_scene.py — Deterministic 9-Step Blender 5.3 Cycles Assembler for `car-airbag` (`<= 125` lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

EP_SRC = Path(__file__).resolve().parent
REPO_SRC = EP_SRC.parents[2] / "src"
for _p in (str(EP_SRC), str(REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import airbag_materials  # noqa: E402
import car_airbag_contract as C  # noqa: E402
import cinema_camera  # noqa: E402
import crash_env  # noqa: E402
import driver_character  # noqa: E402
import hero_inflator  # noqa: E402
import hero_wheel  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _configure_cycles_device(scene: bpy.types.Scene, samples: int) -> None:
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03 if scene.render.resolution_percentage >= 200 else 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.transparent_max_bounces = 20
    scene.render.use_persistent_data = True
    scene.render.image_settings.compression = 1 if os.environ.get("BLENDER_FAST_TMP_PNG") == "1" else 15

    backend = (os.environ.get("STUDIO_FORCE_BACKEND") or os.environ.get("CYCLES_BACKEND") or "OPTIX").upper()
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for cand in (backend, "OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = cand
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                if gpus:
                    for d in prefs.devices:
                        d.use = d.type != "CPU"
                    scene.cycles.device = "GPU"
                    print(f"[Cycles] Active GPU backend: {cand} ({len(gpus)} device(s))", flush=True)
                    return
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        pass
    scene.cycles.device = "CPU"


def build_scene(
    samples: int = 16,
    scale_pct: int = 200,
    use_8bit: bool = False,
    target_frames: list[int] | None = None,
) -> dict[str, Any]:
    """Deterministic 9-step V17/V18 scene assembly with Stage-skip optimization for fast QA."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.25,
    )
    _configure_cycles_device(scene, samples)
    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.35,
        glare_size=0.50,
        glare_strength=0.25,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    car_root = _make_empty("Car_Motion_Root", (0.0, C.car_offset_y_at(1), 0.0), col)
    for f in range(1, C.TOTAL_FRAMES + 1, 2):
        car_root.location = (0.0, C.car_offset_y_at(f), 0.0)
        car_root.rotation_euler = (C.car_pitch_rad_at(f), 0.0, 0.0)
        car_root.keyframe_insert("location", frame=f)
        car_root.keyframe_insert("rotation_euler", frame=f)
    roots = {
        "stage1": _make_empty("Root_Stage1", C.STAGE1_ORIGIN, col),
        "car": car_root,
        "hero": _make_empty("Root_Hero", C.HERO_ORIGIN, col),
        "stage2": car_root,  # Unified single-scene continuous world (inflator lives INSIDE steering wheel!)
    }
    mats = airbag_materials.build_all_materials(roots)
    env = crash_env.build_environment(col, mats, roots, total_frames=C.TOTAL_FRAMES)

    wheel = hero_wheel.build_hero_wheel_and_airbag(col, mats, roots, total_frames=C.TOTAL_FRAMES)
    inflator = hero_inflator.build_hero_inflator(col, mats, roots, total_frames=C.TOTAL_FRAMES)
    chars = driver_character.build_driver_character(col, mats, roots, total_frames=C.TOTAL_FRAMES)
    cam_obj = cinema_camera.build_cinema_camera(col)

    scene.camera = cam_obj
    scene.frame_set(target_frames[0] if target_frames else 1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `car-airbag` single-scene continuous crash assembled in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "local_roots": roots, "materials": mats, "env": env, "wheel": wheel, "inflator": inflator, "chars": chars, "camera": cam_obj}


def _parse_frames(csv_str: str) -> list[int]:
    out = [
        f
        for tok in (x.strip() for x in csv_str.split(",") if x.strip())
        for f in (range(int(tok.split("-")[0]), int(tok.split("-")[1]) + 1) if "-" in tok else [int(tok)])
    ]
    return sorted({f for f in out if 1 <= f <= C.TOTAL_FRAMES})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", "--frames", dest="preview_frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/car_airbag_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    flist = _parse_frames(args.preview_frames) if args.preview_frames else list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))
    scene = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, target_frames=flist)["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in flist:
        scene.render.motion_blur_shutter = 0.60 if (f <= 125 or C.BEATS["B4"][0] <= f <= C.BEATS["B4"][1]) else 0.45
        scene.view_settings.exposure = -0.35
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
