"""
build_tmw_scene.py — Master Blender 5.3.0 Cycles Scene Orchestrator for `tattoo-macrophage-war`.
Deterministic scene assembly with AgX compositor, START motion blur, high-bounce translucent tissue
tuning, and 8-flag CLI (`<= 150` lines).
"""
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
    for p in (ep_src, ep_src.parents[2] / "src", Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import hero_macrophages_laser  # noqa: E402
import hero_skin_needle  # noqa: E402
import studio_compositor  # noqa: E402
import tmw_contract as C  # noqa: E402
import tmw_env  # noqa: E402
import tmw_materials  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    return {
        "stage1_root": _make_empty("Root_Stage1", tuple(C.STAGE1_ORIGIN), col),
        "stage2_root": _make_empty("Root_Stage2", tuple(C.STAGE2_ORIGIN), col),
        "hero_ink_root": _make_empty("Root_HeroInk", tuple(C.HERO_INK_POS), col),
    }


# V3 "documentary macro" grade: cool shadows / warm highlights + -5% saturation (pre-AgX, linear light).
GRADE_LIFT = (0.99, 1.0, 1.02, 1.0)
GRADE_GAIN = (1.02, 1.0, 0.98, 1.0)
GRADE_SATURATION = 0.95


def _apply_saturation_trim(tree: Any, saturation: float) -> None:
    """Insert `CompositorNodeHueSat` before the 5.3 `NodeGroupOutput` (never `scene.node_tree`)."""
    out = next((n for n in getattr(tree, "nodes", []) if n.bl_idname == "NodeGroupOutput"), None)
    if out is None or not out.inputs or not out.inputs[0].is_linked:
        return
    try:
        hs = tree.nodes.new("CompositorNodeHueSat")
    except Exception as exc:  # noqa: BLE001
        print(f"[grade] HueSat unavailable ({exc}); saturation trim skipped", flush=True)
        return
    hs.location = (out.location.x - 160.0, out.location.y - 160.0)
    for name, val in (("Hue", 0.5), ("Saturation", float(saturation)), ("Value", 1.0), ("Factor", 1.0), ("Fac", 1.0)):
        if name in hs.inputs:
            hs.inputs[name].default_value = val
    src = out.inputs[0].links[0].from_socket
    tree.links.new(src, hs.inputs["Image"])
    tree.links.new(hs.outputs["Image"], out.inputs[0])


# V4.1 per-shot exposure (EV offsets vs base -0.38; atlas palette is deeper than V3): 2A -0.32 EV, 2B -0.12 EV; CONSTANT steps at cuts.
BASE_EXPOSURE = -0.38
SHOT_EV_OFFSETS = {"2A": -0.32, "2B": -0.12}


def _key_shot_exposure(scene: Any) -> None:
    vs = scene.view_settings
    keys = {1: BASE_EXPOSURE, C.TOTAL_FRAMES: BASE_EXPOSURE}
    for sub, ev in SHOT_EV_OFFSETS.items():
        f0, f1 = C.SUBSHOTS[sub]
        keys.setdefault(f0 - 1, BASE_EXPOSURE); keys.setdefault(f1 + 1, BASE_EXPOSURE)
        keys[f0] = keys[f1] = BASE_EXPOSURE + ev
    for fr, val in sorted(keys.items()):
        vs.exposure = float(val)
        vs.keyframe_insert(data_path="exposure", frame=fr)
    ad = scene.animation_data
    if ad is not None and ad.action is not None:
        import studio_animation  # noqa: PLC0415
        for fc in studio_animation.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if "exposure" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    vs.exposure = BASE_EXPOSURE


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.45, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=BASE_EXPOSURE,
    )
    _key_shot_exposure(scene)
    scene.render.motion_blur_position = "START"
    scene.render.use_persistent_data = True
    scene.render.image_settings.compression = 0 if os.environ.get("BLENDER_FAST_TMP_PNG") == "1" else 1
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 22
    scene.cycles.transmission_bounces = 12
    scene.cycles.adaptive_threshold = 0.03 if int(scale_pct) >= 200 else 0.025

    tree = studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.35, glare_size=0.58,
        glare_strength=0.42, dispersion=0.0005, vignette_factor=0.12,
        shadow_lift_rgba=GRADE_LIFT, highlight_gain_rgba=GRADE_GAIN,
    )
    _apply_saturation_trim(tree, GRADE_SATURATION)

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = tmw_materials.build_all_materials(local_roots)
    env_info = tmw_env.build_environment_and_lighting(col, mats, local_roots)
    skin_objs = hero_skin_needle.build_hero_skin_and_needle(col, mats, local_roots)
    macro_objs = hero_macrophages_laser.build_hero_macrophages_and_laser(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj
    scene.frame_set(1)
    bpy.context.view_layer.update()

    print(f"[Build DONE] tattoo-macrophage-war assembled in {time.time() - t0:.1f}s!", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "skin_objs": skin_objs, "macro_objs": macro_objs, "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str) -> list[int]:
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
    return sorted(set(f for f in out if 1 <= f <= C.TOTAL_FRAMES))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & render tattoo-macrophage-war Cycles scene.")
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/tmw_v17_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    scene = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))
    )

    t_r0 = time.time()
    for idx, f in enumerate(flist, start=1):
        tf = time.time()
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if idx == 1 or idx % 5 == 0 or idx == len(flist):
            print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - tf:.1f}s; total {time.time() - t_r0:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
