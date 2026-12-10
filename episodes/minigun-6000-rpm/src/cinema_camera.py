"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`minigun-6000-rpm`, Blender 5.3.0)."""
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

import minigun_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

MOTION_BLUR_SHUTTER = 0.45

# Crisp rotary recoil vibration specs keyed to `C.SHOT_FRAMES` & `C.EV` (zero on endpoints/cuts)
_SHOT_PULSE_SPEC: dict[int, tuple[str, int, float, float]] = {
    C.EV["shot_1"]: ("shot_1", 18, 0.0044, 0.38),
    C.EV["shot_2"]: ("shot_2", 14, 0.0028, 0.40),
    C.EV["shot_3"]: ("shot_3", 16, 0.0030, 0.42),
    C.EV["shot_4"]: ("shot_4", 16, 0.0038, 0.40),
    C.EV["shot_5"]: ("shot_5", 18, 0.0048, 0.38),
    C.EV["burst_finale"]: ("burst_finale", 20, 0.0056, 0.44),
}

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = tuple(
    (
        _SHOT_PULSE_SPEC[sf][0],
        int(sf),
        _SHOT_PULSE_SPEC[sf][1],
        _SHOT_PULSE_SPEC[sf][2],
        _SHOT_PULSE_SPEC[sf][3],
    )
    if sf in _SHOT_PULSE_SPEC
    else (f"burst_f{sf}", int(sf), min(18, max(6, C.TOTAL_FRAMES - int(sf) - 2)), 0.0052, 0.44)
    for sf in C.SHOT_FRAMES
) + (("cam_lock", C.EV["cam_lock"], 10, 0.0014, 0.45),)

# 1-frame dense sampling windows covering every rotary recoil pulse onset through settle
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = tuple(
    (max(1, f0 - 1), min(C.TOTAL_FRAMES, f0 + dur + 1)) for _, f0, dur, _, _ in SHAKE_WINDOWS
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis rotary recoil camera impulse at frame `f` (zero on endpoints/cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0065,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` smooth one-take + 1f recoil windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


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
    """Create & bake continuous one-take `Cinema_Camera` (6-blade bokeh, shutter=0.45, rotary recoil)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 150.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.60,
        fstop=6.0,
        blades=6,
        ratio=1.05,
        rotation_rad=0.26,
    )

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    if bpy.context.scene is not None:
        bpy.context.scene.camera = cam_obj
        bpy.context.scene.render.use_motion_blur = True
        bpy.context.scene.render.motion_blur_shutter = MOTION_BLUR_SHUTTER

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
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.05, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    mode = "one-take continuous BEZIER (0 cuts)" if not cut_set else f"{n_cuts} CONSTANT cut keys"
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER keys, shutter={MOTION_BLUR_SHUTTER}, {mode}).",
        flush=True,
    )
    return cam_obj
