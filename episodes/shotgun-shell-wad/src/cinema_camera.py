"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`shotgun-shell-wad`, Blender 5.3.0)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import shotgun_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp 12-gauge recoil impulses at ignition, muzzle uncork, chest slam & comedic floor-flop
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("powder_ignite", C.EV["powder_ignite"], 22, 0.0062, 0.30),
    ("muzzle_exit", C.EV["muzzle_exit"], 20, 0.0056, 0.34),
    ("target_impact", C.EV["target_impact_start"] + 4, 18, 0.015, 0.36),
    ("ragdoll_flop", C.EV["ragdoll_flop"], 18, 0.019, 0.28),
)

# 1-frame dense sampling windows covering impact onset through spring settle
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["powder_ignite"] - 1, C.EV["powder_ignite"] + 23),
    (C.EV["muzzle_exit"] - 1, C.EV["muzzle_exit"] + 21),
    (C.EV["target_impact_start"] + 3, C.EV["target_impact_start"] + 23),
    (C.EV["ragdoll_flop"] - 1, C.EV["ragdoll_flop"] + 19),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis spring recoil impulse at frame `f` (strictly zero on endpoints/cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.022,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` smooth one-take + 1f recoil windows + Beat-4 QA locks)."""
    base = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )
    return sorted(set(base) | {745, 795, 822, 875, 935})


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Action F-curves; `CONSTANT` only on cuts."""
    fcurve_count = 0
    bezier_keys_set = 0
    cut_keys_set = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if cut_frames and int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    cut_keys_set += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys_set += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys_set, cut_keys_set


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 100% continuous Autumn SPAS-12 One-Take `Cinema_Camera` (6-blade bokeh, BEZIER)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.52,
        fstop=5.8,
        blades=6,
        ratio=1.05,
        rotation_rad=0.26,
    )

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.55

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in (C.HARD_CUT_PRE_FRAMES or ())}
    target_root = bpy.data.objects.get("Shotgun_Target_Root")
    target_arm = (
        next((o for o in target_root.children_recursive if o.type == "ARMATURE"), None)
        if target_root is not None else None
    )
    chest_by_frame: dict[int, tuple[float, float, float]] = {}
    if target_arm is not None and scene is not None:
        for fi in keyframes:
            if fi > 700:
                scene.frame_set(fi)
                bpy.context.view_layer.update()
                pb_ch = target_arm.pose.bones.get("spine_fk.003") or target_arm.pose.bones.get("chest")
                cw = target_arm.matrix_world @ pb_ch.tail
                chest_by_frame[fi] = (float(cw.x), float(cw.y), float(cw.z))
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if cut_set and (fi - 1) in cut_set:
            prev_euler = None
        pose = C.camera_pose_at(float(fi))
        loc = pose["loc"]
        tgt = pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj,
            shaken_loc,
            tgt,
            roll_deg=float(pose["roll_deg"]),
            prev_euler=prev_euler,
        )
        if fi <= 700:
            focus_pt = tgt
        else:
            w_f = C.smoothstep(700.0, 745.0, float(fi))
            hero_pt = chest_by_frame.get(fi) or C.target_local_to_world(float(fi), (0.0, -0.04, 0.36))
            focus_pt = tuple(C.lerp(tgt[j], hero_pt[j], w_f) for j in range(3))
        focus_dist = max(0.05, math.dist(shaken_loc, focus_pt))
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = focus_dist
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    mode = "one-take continuous BEZIER (0 cuts)" if not cut_set else f"{n_cuts} CONSTANT cut keys on {sorted(cut_set)}"
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER keys, {mode}).",
        flush=True,
    )
    return cam_obj
