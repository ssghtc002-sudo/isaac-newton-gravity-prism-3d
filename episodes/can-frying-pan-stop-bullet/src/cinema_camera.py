"""cinema_camera.py — 9:16 3-Shot Hook + Cutaway + Rear Spall Cinema Camera (`can-frying-pan-stop-bullet`, <= 155 lines)."""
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

import pan_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp micro-recoil impulses synced to pistol fire, front impact kiss, punch-through & rear spall blast
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("pistol_fire", C.EV["pistol_fire"], 14, 0.0024, 0.34),
    ("front_impact", C.EV["front_impact"], 18, 0.0038, 0.32),
    ("punch_through", C.EV["punch_through"], 24, 0.0046, 0.34),
    ("spall_blast", C.EV["spall_blast"], 18, 0.0026, 0.28),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 20),
    (C.EV["front_impact"] - 4, C.EV["front_impact"] + 22),
    (C.EV["punch_through"] - 4, C.EV["punch_through"] + 26),
    (C.EV["spall_blast"] - 2, C.EV["spall_blast"] + 20),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis impact micro-shake at frame `f` (strictly zero at endpoints & hard cuts)."""
    if float(f) <= 1.0 or float(f) >= float(C.TOTAL_FRAMES):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0048,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` + 1f impact windows + cut boundary pairs)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions; `CONSTANT` on hard-cut frames."""
    fcurve_count, bezier_keys, cut_keys = 0, 0, 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    cut_keys += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 Ballistics `Cinema_Camera` (6-blade bokeh, motion blur, `CONSTANT` hard cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 150.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.80,
        fstop=3.6,
        blades=6,
        ratio=1.05,
        rotation_rad=0.24,
    )

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.55

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = C.camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj,
            shaken_loc,
            tgt,
            roll_deg=float(pose["roll_deg"]),
            prev_euler=prev_euler,
        )
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.05, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER keys, {n_cuts} CONSTANT cut keys).",
        flush=True,
    )
    return cam_obj
