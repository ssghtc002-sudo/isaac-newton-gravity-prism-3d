"""build_dollars_v35.py — Master Blender 5.3.0 Assembler for S3-01 V35 'Forehead Hole + Chase Rewind + Macro Fiber Jungle + Photoreal Hero' (<= 220 lines)."""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_compositor  # noqa: E402
import v35_contract as C  # noqa: E402

DENSE_CAMERA_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 36),
    (138, 225),
    (212, 352),
    (464, 535),
    (618, 668),
    (800, 840),
    (900, 965),
    (int(C.EV.get("loop_whip_start", max(1, C.TOTAL_FRAMES - 18))), C.TOTAL_FRAMES),
)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.025
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _v35_shake_offset(f: float) -> tuple[float, float, float]:
    """Damped recoil/impact shake on Shot 1, Head Pierce, Shot 2, Stack Impact & Catch Snap; exact 0 at f=1 & loop end."""
    ff = float(f)
    sx, sy, sz = 0.0, 0.0, 0.0
    for f0, dur, amp in (
        (2.0, 12.0, 1.00),
        (148.0, 10.0, 0.75),
        (472.0, 12.0, 0.90),
        (636.0, 10.0, 1.05),
        (924.0, 12.0, 1.25),
    ):
        if f0 <= ff <= f0 + dur:
            dt = ff - f0
            u = dt / dur
            env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0020 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0008 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0025 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _v35_camera_pose_with_focus(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    loc, tgt, lens, fstop, _foc, roll = C.v35_camera_pose_at(f)
    focus = C.focus_distance_at(f, loc, tgt)
    return (loc, tgt, lens, fstop, focus, roll)


def _build_v35_cinema_camera(scene: Any, col: Any) -> Any:
    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.003
    cam_data.clip_end = 150.0
    studio_compositor.configure_cinema_dof(
        cam_data, focus_distance=0.60, fstop=4.5, blades=6, ratio=1.04, rotation_rad=0.22,
    )
    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.48

    kfs = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_CAMERA_WINDOWS,
    )
    SA.bake_camera_track(
        cam_obj,
        _v35_camera_pose_with_focus,
        kfs,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        shake_fn=_v35_shake_offset,
    )
    SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return cam_obj


def build_scene(samples: int = 16, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble S3-01 V37 Blender 5.3 Cycles AgX scene (1188f / 19.80s)."""
    import v27_studio_mats
    import v35_hero_character
    import v35_rewind_vfx
    import v35_scene_props
    import v35_studio_env
    import v36_funeral_payoff
    import v36_onbill_fibers
    import v36_stack_and_stop
    import v37_gun_and_rewind
    import v38_tactile_vfx

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.48,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.resolution_x = C.RES_X
    scene.render.resolution_y = C.RES_Y
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.48
    scene.render.use_persistent_data = False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    scene.cycles.transparent_max_bounces = 24
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 12
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.8,
        glare_size=0.42,
        glare_strength=0.14,
        dispersion=0.0,
        vignette_factor=0.08,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    env_info = v35_studio_env.build_v35_studio_env(scene, col)
    local_root = (
        env_info["local_root"]
        if isinstance(env_info, dict) and env_info.get("local_root") is not None
        else _make_empty("Root_V35_Studio", (0.0, 0.0, 0.0), col)
    )
    mats = v27_studio_mats.build_v27_materials(local_root)
    props = v35_scene_props.build_v35_scene_props(scene, col, mats, local_root)
    gun_fx = v37_gun_and_rewind.upgrade_v37_tactical_gun(col, props["gun_bullet"], local_root)
    onbill = v36_onbill_fibers.build_v36_onbill_fiber_highlight(
        scene, col, props["single_macro"], mats, props["fiber_backdrop"], local_root,
    )
    stop_fx = v36_stack_and_stop.apply_v36_stack_and_stop_upgrades(
        scene, col, props["gun_bullet"], props["stack_xray"], mats, local_root,
    )
    funeral = v36_funeral_payoff.build_v36_funeral_payoff(scene, col, local_root)
    actor = v35_hero_character.build_v35_casual_character(scene, col, local_root)
    if actor.get("is_goyal_master"):
        parts = actor.get("parts") or {}
        hair = {
            "hair": parts.get("hair"),
            "brows": parts.get("brows"),
            "stubble": parts.get("stubble"),
            "lashes": parts.get("lashes"),
        }
        wardrobe = {
            "shirt": parts.get("shirt"),
            "pockets": parts.get("pockets"),
            "jeans": parts.get("jeans"),
        }
    else:
        import v35_char_hair_groom
        import v35_char_wardrobe

        hair = v35_char_hair_groom.build_v35_hair_and_brows(scene, col, actor, local_root)
        wardrobe = v35_char_wardrobe.build_v35_casual_wardrobe(scene, col, actor, local_root)
    hole_objs = actor.get("hole_objs") if isinstance(actor, dict) else None
    fh_skin_x = (
        float(C.CHAR_POS[0]) + float(hole_objs["y_front"])
        if isinstance(hole_objs, dict) and "y_front" in hole_objs
        else None
    )
    vfx = v35_rewind_vfx.build_v35_rewind_vfx(scene, col, mats, local_root, forehead_world_x=fh_skin_x)
    tactile_vfx = v38_tactile_vfx.build_v38_tactile_vfx(scene, col, props, local_root)
    cam_obj = _build_v35_cinema_camera(scene, col)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(
        f"[Build DONE] V38 Master `{C.EPISODE_SLUG}` ({C.TOTAL_FRAMES}f / {C.DURATION_S:.2f}s) "
        f"assembled in {time.time() - t0:.1f}s",
        flush=True,
    )
    return {
        "scene": scene,
        "local_root": local_root,
        "env": env_info,
        "materials": mats,
        "props": props,
        "gun_fx": gun_fx,
        "onbill_fibers": onbill,
        "stop_fx": stop_fx,
        "funeral_payoff": funeral,
        "actor": actor,
        "hair": hair,
        "wardrobe": wardrobe,
        "vfx": vfx,
        "tactile_vfx": tactile_vfx,
        "camera": cam_obj,
    }
