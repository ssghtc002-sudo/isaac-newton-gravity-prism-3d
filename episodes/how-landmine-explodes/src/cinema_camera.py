"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-landmine-explodes` (Blender 5.3.0, <= 160 lines)."""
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

import landmine_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Decaying 3-axis impact & detonation shake envelopes synced to SSOT `EV`
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("boot_step_crunch", C.EV["boot_step_crunch"], 14, 0.0022, 0.36),
    ("pin_snap", C.EV["pin_snap"], 10, 0.0014, 0.48),
    ("striker_slam", C.EV["striker_slam"], 12, 0.0016, 0.44),
    ("primer_pop", C.EV["primer_pop"], 12, 0.0018, 0.42),
    ("lifting_charge_fire", C.EV["lifting_charge_fire"], 24, 0.0048, 0.31),
    ("dirt_burst", C.EV["dirt_burst"], 20, 0.0042, 0.32),
    ("tether_yank", C.EV["tether_yank"], 16, 0.0036, 0.40),
    ("airburst_boom", C.EV["airburst_boom"], 34, 0.0115, 0.28),
    ("blast_torso_hit", C.EV["blast_torso_hit"], 20, 0.0085, 0.34),
    ("dummy_launch", C.EV["dummy_launch"], 10, 0.0065, 0.42),
    ("dummy_thud_1", C.EV["dummy_thud_1"], 16, 0.0115, 0.36),
    ("dummy_thud_2", C.EV["dummy_thud_2"], 9, 0.0055, 0.42),
    ("helmet_clatter", C.EV["helmet_clatter"], 8, 0.0038, 0.48),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["boot_step_crunch"] - 1, C.EV["boot_step_crunch"] + 15),
    (C.EV["pin_snap"] - 1, C.EV["pin_snap"] + 11),
    (C.EV["striker_slam"] - 1, C.EV["striker_slam"] + 12),
    (C.EV["primer_pop"] - 1, C.EV["primer_pop"] + 12),
    (C.EV["lifting_charge_fire"] - 1, C.EV["lifting_charge_fire"] + 25),
    (C.EV["dirt_burst"] - 1, C.EV["dirt_burst"] + 20),
    (C.EV["tether_yank"] - 1, C.EV["tether_yank"] + 17),
    (C.EV["airburst_boom"] - 2, C.EV["blast_torso_hit"] + 26),
    (C.EV["dummy_launch"] - 1, C.TOTAL_FRAMES),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis impact/blast camera shake offset (strictly zero on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.012,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f cut & impact windows)."""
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
    """Create and bake 9:16 `Cinema_Camera` driven by `landmine_contract.camera_pose_at`."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.80,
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
        scene.render.motion_blur_shutter = 0.45
        for fi_s, sh_v in ((1, 0.45), (1392, 0.45), (1393, 0.62), (C.TOTAL_FRAMES, 0.62)):
            scene.render.motion_blur_shutter = sh_v
            scene.render.keyframe_insert("motion_blur_shutter", frame=fi_s)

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
        f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
