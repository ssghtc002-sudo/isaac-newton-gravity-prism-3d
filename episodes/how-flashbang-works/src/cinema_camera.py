"""cinema_camera.py — 9:16 Cinema Camera Baker (`how-flashbang-works`, Blender 5.3.0, <= 160 lines)."""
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

import flashbang_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Tactile pin/lever snaps, 7M-cd flashbang blast kick, 175-dB ear/eardrum slam & comedic mat drop thud
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("pin_pull", C.EV["pin_pull"], 10, 0.0010, 0.32),
    ("lever_snap", C.EV["lever_snap"], 12, 0.0014, 0.36),
    ("striker_click", C.EV["striker_click"], 10, 0.0012, 0.42),
    ("flashbang_detonate", C.EV["flashbang_detonate"], 38, 0.0085, 0.38),
    ("char_ear_impact", 1322, 34, 0.0055, 0.42),
    ("ear_shockwave_hit", C.EV["ear_shockwave_hit"], 28, 0.0048, 0.44),
    ("dummy_mat_thud", C.EV["dummy_mat_thud"], 24, 0.0072, 0.28),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["pin_pull"] - 1, C.EV["pin_pull"] + 12),
    (C.EV["lever_snap"] - 1, C.EV["lever_snap"] + 14),
    (C.EV["flashbang_detonate"] - 1, C.EV["flashbang_detonate"] + 40),
    (1318, 1360),
    (C.EV["ear_shockwave_hit"] - 1, C.EV["ear_shockwave_hit"] + 30),
    (C.EV["dummy_mat_thud"] - 2, C.EV["dummy_mat_thud"] + 26),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis acoustic blast & drop camera micro-shake (strictly 0 on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0090,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return adaptive camera keyframes (`step=3`, cut brackets & 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Set `BEZIER` (`AUTO_CLAMPED`) on Slotted Action F-curves and `CONSTANT` strictly on hard cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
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
    """Create & bake 9:16 `Cinema_Camera` driven by `flashbang_contract.camera_pose_at` + 6-blade DoF."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.004
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.34,
        fstop=2.4,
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
        scene.render.motion_blur_shutter = 0.44

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in (C.HARD_CUT_PRE_FRAMES or ())}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if cut_set and (fi - 1) in cut_set:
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
        focus_dist = max(0.04, math.dist(shaken_loc, tgt))
        eff_fstop = float(pose["fstop"])
        if 1431 <= fi <= 1650:
            focus_dist += 0.0030
            eff_fstop = max(eff_fstop, 45.0)
        elif 1315 <= fi <= 1430:
            focus_dist = max(0.04, focus_dist - 0.032)
            eff_fstop = max(eff_fstop, 6.2)
        elif focus_dist < 0.25:
            eff_fstop = max(eff_fstop, 22.0)
        elif focus_dist < 0.42:
            eff_fstop = max(eff_fstop, 8.0)
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = focus_dist
        cam_data.dof.aperture_fstop = eff_fstop

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
