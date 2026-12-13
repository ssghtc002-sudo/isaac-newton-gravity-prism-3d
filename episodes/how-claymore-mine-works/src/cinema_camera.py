"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-claymore-mine-works` (Blender 5.3.0, <= 160 lines)."""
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

import claymore_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Decaying 3-axis tactile clacker, blasting-cap & C-4 detonation shake synced to SSOT `EV`
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("clacker_click_1", C.EV["clacker_click_1"], 8, 0.0008, 0.52),
    ("clacker_click_2", C.EV["clacker_click_2"], 10, 0.0013, 0.48),
    ("blasting_cap_snap", C.EV["blasting_cap_snap"], 12, 0.0016, 0.44),
    ("c4_shock_wave", C.EV["c4_shock_wave"], 14, 0.0014, 0.40),
    ("claymore_detonate", C.EV["claymore_detonate"], 38, 0.0135, 0.29),
    ("plywood_rip_start", C.EV["plywood_rip_start"], 22, 0.0052, 0.34),
    ("plywood_rip_peak", C.EV["plywood_rip_peak"], 18, 0.0044, 0.36),
    ("backblast_plume", C.EV["backblast_plume"], 20, 0.0038, 0.31),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["clacker_click_1"] - 1, C.EV["clacker_click_2"] + 12),
    (C.EV["blasting_cap_snap"] - 1, C.EV["blasting_cap_snap"] + 13),
    (C.EV["c4_shock_wave"] - 1, C.EV["c4_shock_wave"] + 14),
    (C.EV["claymore_detonate"] - 2, C.EV["claymore_detonate"] + 40),
    (C.EV["plywood_rip_start"] - 1, C.EV["plywood_rip_peak"] + 20),
    (C.EV["backblast_plume"] - 1, C.EV["backblast_plume"] + 22),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis blast/tactile shake (strictly zero on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.014,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f cut & blast windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions and `CONSTANT` on hard cuts."""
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
    """Create and bake 9:16 `Cinema_Camera` driven by `claymore_contract.camera_pose_at`."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.45,
        fstop=2.8,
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
        scene.render.motion_blur_shutter = 0.48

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
        if fi <= 84:
            focus_pt = (C.CLACKER_POS[0] + 0.007, C.CLACKER_POS[1] - 0.020, C.CLACKER_POS[2] - 0.015)
            focus_dist = max(0.08, math.dist(shaken_loc, focus_pt))
        elif fi >= 1340:
            # Hyperfocal balance at 43mm f/5.6 between foreground 3D crater wreckage (~1.7m) and soldier (~5.4m)
            focus_dist = 2.65
        else:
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
        f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
