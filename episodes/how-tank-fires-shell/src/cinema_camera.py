"""cinema_camera.py — 9:16 Cinema Camera Baker with 120mm Recoil Shake (`how-tank-fires-shell`, Blender 5.3.0)."""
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
import tank_contract as C  # noqa: E402

# Heavy 120mm turret mechanical clanks, seismic cannon blast & 50-ton hydraulic recoil shake windows
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("shell_ram_thud", C.EV["shell_ram_thud"], 14, 0.0045, 0.34),
    ("breech_clank", C.EV["breech_clank"], 16, 0.0068, 0.38),
    ("electric_snap", C.EV["electric_snap"], 10, 0.0022, 0.52),
    ("cannon_fire", C.EV["cannon_fire"] + 1, 34, 0.0165, 0.24),
    ("muzzle_exit", C.EV["muzzle_exit"], 28, 0.0145, 0.26),
    ("recoil_kick", C.EV["recoil_kick"], 52, 0.0155, 0.22),
    ("breech_drop", C.EV["breech_drop"], 14, 0.0052, 0.36),
    ("stub_clang", C.EV["stub_clang"], 12, 0.0044, 0.42),
)

# 1-frame dense sampling windows around mechanical locks, hard cuts & recoil kick
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["shell_ram_thud"] - 2, C.EV["shell_ram_thud"] + 15),
    (C.EV["breech_clank"] - 2, C.EV["breech_clank"] + 17),
    (C.EV["electric_snap"] - 2, C.EV["electric_snap"] + 12),
    (C.EV["cannon_fire"] - 1, C.EV["cannon_fire"] + 36),
    (C.EV["muzzle_exit"] - 2, C.EV["muzzle_exit"] + 30),
    (C.EV["recoil_kick"] - 2, C.EV["recoil_kick"] + 54),
    (C.EV["breech_drop"] - 2, C.EV["breech_drop"] + 16),
    (1724, C.EV["stub_clang"] + 14),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis 120mm recoil / clank shake offset at frame `f` (zero on cuts/endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0180,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=4` smooth + exact hard-cut brackets + 1f recoil windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted F-curves; `CONSTANT` on hard cuts."""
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
    """Create & bake 9:16 Tank `Cinema_Camera` (6-blade bokeh, motion blur, recoil shake, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=1.50,
        fstop=4.6,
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
        focus_tgt = tgt
        if 1700 <= fi <= 1780:
            w_stub = C.smoothstep(1700.0, 1720.0, float(fi)) * (1.0 - C.smoothstep(1760.0, 1780.0, float(fi)))
            focus_tgt = C.lerp3(tgt, C.stub_eject_pose(float(fi))[1], w_stub)
        focus_dist = max(0.10, math.dist(shaken_loc, focus_tgt))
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
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
