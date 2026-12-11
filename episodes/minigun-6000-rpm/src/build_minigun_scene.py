"""build_minigun_scene.py — Blender 5.3.0 Master Scene Assembler for `minigun-6000-rpm` (<= 220 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import hero_minigun  # noqa: E402
import hero_minigun_mount  # noqa: E402
import hero_minigun_vfx  # noqa: E402
import minigun_contract as C  # noqa: E402
import minigun_env  # noqa: E402
import minigun_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    hero_root = _make_empty("Root_Hero", (0.0, 0.0, 0.0), col)
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": hero_root,
        "housing": _make_empty("Root_Housing", (C.HOUSING_START_X, 0.0, 0.0), col),
        "barrels": _make_empty("Root_Barrels", (C.BARREL_START_X, 0.0, 0.0), col),
        "rotor": hero_root,
    }


def _call_builder(mod: Any, names: tuple[str, ...], *args: Any) -> Any:
    for fn_name in names:
        fn = getattr(mod, fn_name, None)
        if callable(fn):
            return fn(*args)
    raise AttributeError(f"{mod.__name__} missing builder entrypoint (tried {names})")


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # Step 1

    scene = studio_compositor.configure_16bit_agx_render(  # Step 2
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=cinema_camera.MOTION_BLUR_SHUTTER,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.05,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.15
    scene.cycles.volume_max_steps = 64

    studio_compositor.setup_agx_compositor(  # Step 3
        mode="cinema",
        glare_threshold=1.30,
        glare_size=0.50,
        glare_strength=0.28,
        dispersion=0.0,
        vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)                                            # Step 4
    mats = _call_builder(minigun_materials, ("build_all_materials", "build_materials"), local_roots)
    env_info = _call_builder(
        minigun_env, ("build_environment_and_lighting", "build_minigun_env", "build_environment"),
        col, mats, local_roots,
    )
    hero_info = _call_builder(hero_minigun, ("build_hero_minigun", "build_minigun"), col, mats, local_roots)
    mount_info = hero_minigun_mount.build_minigun_mount_and_target(col, mats, local_roots, hero_info)
    vfx_info = _call_builder(
        hero_minigun_vfx, ("build_hero_minigun_vfx", "build_minigun_vfx", "build_hero_vfx"),
        col, mats, local_roots,
    )
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "minigun": hero_info,
        "mount": mount_info,
        "vfx": vfx_info,
        "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in csv_str.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if "-" in tok:
            a, b = tok.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/minigun_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_frame = (
        max(1, int(round(C.DURATION_S * args.render_fps)))
        if (args.render_fps and args.render_fps != C.FPS)
        else C.TOTAL_FRAMES
    )
    if args.qa_frames:
        flist = list(C.QA_HERO_FRAMES)
        ratio = 1.0
    elif args.preview_frames:
        flist = _parse_frames_csv(args.preview_frames, max_out_frame)
    else:
        flist = list(range(max(1, args.frame_start), min(max_out_frame, args.frame_end) + 1))

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
        fi = int(src_f)
        scene.frame_set(fi, subframe=max(0.0, src_f - fi))
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(
            f"[Render {idx}/{len(flist)}] frame_{f:04d}.png "
            f"(src_f={src_f:.2f}, {time.time() - t_f:.1f}s)",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
