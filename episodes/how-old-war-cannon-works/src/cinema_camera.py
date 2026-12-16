"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-old-war-cannon-works` (Blender 5.3.0, <= 165 lines)."""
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

import cannon_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Decaying 3-axis tactile loading, touchhole ignition, cannon blast & rope-snap micro-shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("powder_ram_thud", C.EV["powder_ram_thud"], 10, 0.0022, 0.42),
    ("ball_seat_clank", C.EV["ball_seat_clank"], 12, 0.0032, 0.40),
    ("touchhole_spark", C.EV["touchhole_spark"], 14, 0.0016, 0.46),
    ("powder_flash", C.EV["powder_flash"], 20, 0.0028, 0.36),
    ("pressure_surge", C.EV["pressure_surge"], 26, 0.0038, 0.34),
    ("cannon_blast", C.EV["cannon_blast"] + 1, 40, 0.0155, 0.28),
    ("muzzle_exit", C.EV["muzzle_exit"], 26, 0.0110, 0.31),
    ("sonic_crack", C.EV["sonic_crack"], 20, 0.0068, 0.36),
    ("target_face_impact", C.TARGET_IMPACT_F, 34, 0.0160, 0.30),
    ("recoil_start", C.EV["recoil_start"], 22, 0.0055, 0.30),
    ("rope_taut_snap", C.EV["rope_taut_snap"], 28, 0.0140, 0.32),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["powder_ram_thud"] - 1, C.EV["powder_ram_thud"] + 11),
    (C.EV["ball_seat_clank"] - 1, C.EV["ball_seat_clank"] + 13),
    (C.EV["touchhole_spark"] - 1, C.EV["touchhole_spark"] + 15),
    (C.EV["powder_flash"] - 1, C.EV["powder_flash"] + 20),
    (C.EV["cannon_blast"], C.EV["cannon_blast"] + 46),
    (C.EV["muzzle_exit"] - 2, C.EV["muzzle_exit"] + 28),
    (C.EV["sonic_crack"] - 1, C.EV["sonic_crack"] + 20),
    (C.TARGET_IMPACT_F - 3, C.TARGET_IMPACT_F + 38),
    (C.EV["rope_taut_snap"] - 2, C.EV["rope_taut_snap"] + 30),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis blast/recoil shake (strictly zero on cuts & timeline endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.016,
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
    """Create and bake 9:16 `Cinema_Camera` driven by `cannon_contract.camera_pose_at`."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=2.20,
        fstop=4.8,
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
        try:
            for sf, sv in ((1, 0.48), (1042, 0.48), (1044, 0.55), (1225, 0.55), (1232, 0.42), (1240, 0.42), (1245, 0.50), (1560, 0.48)):
                scene.render.motion_blur_shutter = sv
                scene.render.keyframe_insert("motion_blur_shutter", frame=sf)
        except Exception:  # noqa: BLE001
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
        focus_dist = max(0.20, math.dist(shaken_loc, tgt))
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
