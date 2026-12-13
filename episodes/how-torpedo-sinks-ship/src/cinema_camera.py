"""cinema_camera.py — 9:16 Subsea Cinema Camera Baker with Hydrodynamic Blast Shake (`how-torpedo-sinks-ship`)."""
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
import torpedo_cam_contract as CC  # noqa: E402
import torpedo_contract as C  # noqa: E402

# Subsea sonar pulses, PBXN-103 shockwave, hydrostatic collapse jet slam & keel-snap fracture shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("sonar_ping_1", C.EV["sonar_ping_1"], 14, 0.009, 0.36),
    ("torpedo_dive", C.EV["torpedo_dive"], 22, 0.012, 0.24),
    ("magnetic_flux_lock", C.EV["magnetic_flux_lock"], 18, 0.008, 0.42),
    ("warhead_detonate", C.EV["warhead_detonate"], 54, 0.380, 0.26),
    ("bubble_heave_peak", C.EV["bubble_heave_peak"], 34, 0.140, 0.18),
    ("hydrostatic_crush", C.EV["hydrostatic_crush"], 32, 0.110, 0.22),
    ("water_hammer_jet", C.EV["water_hammer_jet"], 48, 0.340, 0.30),
    ("hull_whip_impact", C.EV["hull_whip_impact"], 44, 0.320, 0.24),
    ("keel_snap", C.EV["keel_snap"], 58, 0.400, 0.22),
)

# 1-frame dense sampling windows around subsea detonations, water-hammer slam, keel snap & hard cut
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["nose_cutaway_open"] - 2, C.EV["nose_cutaway_open"] + 8),
    (C.EV["nose_cutaway_close"] - 2, C.EV["nose_cutaway_close"] + 12),
    (C.EV["warhead_detonate"] - 2, C.EV["warhead_detonate"] + 56),
    (C.EV["bubble_heave_peak"] - 2, C.EV["bubble_heave_peak"] + 20),
    (C.EV["water_hammer_jet"] - 4, C.EV["water_hammer_jet"] + 50),
    (C.EV["hull_whip_impact"] - 2, C.EV["hull_whip_impact"] + 46),
    (C.EV["keel_snap"] - 2, C.EV["keel_snap"] + 60),
)


def effective_camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 camera pose: torpedo-locked low-3/4 macro in B1, split-level sea-surface wide shots in B2-B4 (`torpedo_cam_contract`)."""
    return CC.camera_pose_at(float(f))


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis subsea shockwave shake offset at frame `f` (zero on cuts/endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.45, decay_k=2.4,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=4` smooth + exact hard-cut brackets + 1f shock windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted F-curves; `CONSTANT` on hard cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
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
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 Subsea `Cinema_Camera` (6-blade bokeh, motion blur, shock shake, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 2500.0
    SC.configure_cinema_dof(cam_data, focus_distance=10.5, fstop=3.6, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.45

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = effective_camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=float(pose["roll_deg"]), prev_euler=prev_euler,
        )
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.30, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])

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
