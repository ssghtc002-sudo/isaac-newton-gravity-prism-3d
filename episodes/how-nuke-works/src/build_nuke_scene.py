"""build_nuke_scene.py — Thin Blender 5.3 Scene Assembler for `how-nuke-works` (<= 200 lines)."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path
from typing import Any

EP_SRC = Path(__file__).resolve().parent
REPO_SRC = EP_SRC.parents[2] / "src"
for p in (str(EP_SRC), str(REPO_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

import nuke_contract as C  # noqa: E402
from cinema_camera import build_cinema_camera  # noqa: E402
from hero_atomic_vfx import build_atomic_and_vfx  # noqa: E402
from hero_nuke_shell import build_nuke_shell  # noqa: E402
from hero_nuke_stages import build_nuke_stages  # noqa: E402
from nuke_env import build_sky_environment  # noqa: E402
from nuke_materials import build_all_materials  # noqa: E402
from studio_compositor import (  # noqa: E402
    apply_native_4k_cycles_turbo,
    configure_16bit_agx_render,
    setup_agx_compositor,
)


def _new_collection(name: str) -> Any:
    import bpy  # type: ignore[import-not-found]

    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", type=str, default="")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", type=str, default="/tmp/nuke_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--save-blend", type=str, default="")
    return ap.parse_args(argv)


def build_scene(samples: int = 16, scale: int = 100, use_8bit: bool = False) -> Any:
    import bpy  # type: ignore[import-not-found]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.48,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.22,
    )
    apply_native_4k_cycles_turbo(scene, scale)
    setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.25,
        glare_size=0.62,
        glare_strength=0.42,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col_env = _new_collection("01_Sky_Environment")
    col_hero = _new_collection("02_Hero_Nuke_Assembly")
    col_vfx = _new_collection("03_Atomic_And_Blast_VFX")
    col_cam = _new_collection("04_Cinema_Camera")

    root = bpy.data.objects.new("Hero_Nuke_Root", None)
    root.location = C.BOMB_ORIGIN
    col_hero.objects.link(root)

    # Subtle aerodynamic vibration during high-speed free-fall (f=1..145), dead steady in freeze
    for f in range(1, 149, 6):
        spd = C.drop_speed_factor_at(f)
        root.rotation_euler = (
            math.radians(0.8 * spd * math.sin(f * 0.27)),
            math.radians(0.6 * spd * math.cos(f * 0.31)),
            0.0,
        )
        root.keyframe_insert("rotation_euler", frame=f)
    root.rotation_euler = (0.0, 0.0, 0.0)
    root.keyframe_insert("rotation_euler", frame=152)
    root.keyframe_insert("rotation_euler", frame=C.TOTAL_FRAMES)

    mats = build_all_materials(local_root=root)
    build_sky_environment(col_env, mats)
    build_nuke_shell(col_hero, root, mats)
    build_nuke_stages(col_hero, root, mats)
    build_atomic_and_vfx(col_vfx, root, mats)

    cam_obj = build_cinema_camera(col_cam)
    scene.camera = cam_obj
    return scene


def main() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parse_args()
    scene = build_scene(samples=args.samples, scale=args.scale, use_8bit=args.use_8bit)

    if args.save_blend:
        Path(args.save_blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)
        print(f"[Build] Saved .blend -> {args.save_blend}", flush=True)

    if args.preview_frames:
        out_dir = Path(args.frames_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        flist = [int(x.strip()) for x in args.preview_frames.split(",") if x.strip()]
        ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
        for f in flist:
            src_f = 1.0 + (f - 1) * ratio
            scene.frame_set(int(src_f), subframe=src_f - int(src_f))
            scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[Render] Wrote frame_{f:04d}.png (t={(src_f - 1.0) / C.FPS:.3f}s)", flush=True)


if __name__ == "__main__":
    main()
