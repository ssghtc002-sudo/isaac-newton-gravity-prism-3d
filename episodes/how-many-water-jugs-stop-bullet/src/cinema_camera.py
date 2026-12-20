"""cinema_camera.py — 5-Shot 9:16 Continuous Sunlit Proving-Range Cinema Camera (`how-many-water-jugs-stop-bullet`, <= 165 lines)."""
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

import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import waterjugs_contract as C  # noqa: E402

# Crisp hydrodynamic micro-recoil impulses synced to bullet strikes, burst & shatter (zero at cuts/endpoints)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("rifle_jug1_hit", C.EV["rifle_jug1_hit"], 16, 0.0042, 0.34),
    ("pistol_jug1_hit", C.EV["pistol_jug1_hit"], 12, 0.0020, 0.28),
    ("rifle_jug2_hit", C.EV["rifle_jug2_hit"], 14, 0.0036, 0.32),
    ("rifle_jug12_burst", C.EV["rifle_jug12_burst"], 24, 0.0072, 0.38),
    ("rifle_shatter", C.EV["rifle_shatter"], 20, 0.0052, 0.34),
    ("pistol_jug5_hit", C.EV["pistol_jug5_hit"], 14, 0.0026, 0.28),
    ("pistol_jug6_hit", C.EV["pistol_jug6_hit"], 14, 0.0024, 0.26),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 24),
    (145, 158),
    (C.EV["rifle_jug1_hit"] - 2, C.EV["rifle_jug1_hit"] + 16),
    (C.EV["pistol_jug1_hit"] - 2, C.EV["pistol_jug1_hit"] + 12),
    (378, 392),
    (C.EV["rifle_jug12_burst"] - 4, C.EV["rifle_jug12_burst"] + 26),
    (612, 626),
    (C.EV["rifle_shatter"] - 3, C.EV["rifle_shatter"] + 22),
    (1152, 1166),
    (C.EV["pistol_jug5_hit"] - 2, C.EV["pistol_jug5_hit"] + 14),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis impact micro-shake at frame `f` (strictly zero at endpoints and hard cuts)."""
    if float(f) <= 1.0 or float(f) >= float(C.TOTAL_FRAMES):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0075,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=3` continuous non-stop motion + 1f impact & hard-cut windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions; `CONSTANT` on hard-cut pre-frames."""
    fcurve_count = 0
    bezier_keys = 0
    cut_keys = 0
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
    """Create & bake 9:16 Desert Proving-Range `Cinema_Camera` (6-blade bokeh, motion blur 0.55, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 200.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=2.20,
        fstop=3.6,
        blades=6,
        ratio=1.04,
        rotation_rad=0.20,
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
        focus_dist = max(0.08, math.dist(shaken_loc, tgt))
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = focus_dist
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys).",
        flush=True,
    )
    return cam_obj
