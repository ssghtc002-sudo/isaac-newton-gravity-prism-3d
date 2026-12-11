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

# Crisp rotary recoil pulses for slow-mo shots & cam lock (zero on endpoints/cuts)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("shot_2", C.EV["shot_2"], 14, 0.0028, 0.40),
    ("cam_lock", C.EV["cam_lock"], 10, 0.0014, 0.45),
    ("shot_3", C.EV["shot_3"], 15, 0.0030, 0.42),
    ("shot_4", C.EV["shot_4"], 16, 0.0036, 0.40),
    ("shot_5", C.EV["shot_5"], 16, 0.0038, 0.40),
    ("burst_finale", C.EV["burst_finale"], 22, 0.0052, 0.44),
)

# Dense sampling covering rapid-fire vibration (Beat 1 & Beat 4) + slow-mo recoil windows
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (10, 204),
    (738, C.TOTAL_FRAMES - 1),
) + tuple((max(1, f0 - 1), min(C.TOTAL_FRAMES, f0 + dur + 1)) for _, f0, dur, _, _ in SHAKE_WINDOWS)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return rotary firing micro-vibration (Beat 1 & 4) + decaying slow-mo recoil pulses (zero at endpoints)."""
    ff = float(f)
    if ff <= 2.0 or ff >= float(C.TOTAL_FRAMES - 1):
        return (0.0, 0.0, 0.0)
    sx, sy, sz = SA.impact_shake_offset(
        ff,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0062,
        decay_k=2.8,
    )
    # Subtle, energetic high-frequency 6,000 RPM chassis vibration during rapid-fire bursts (Beat 1 & Beat 4)
    b1_env = SA.smoothstep(10.0, 22.0, ff) * (1.0 - SA.smoothstep(186.0, 202.0, ff))
    b4_env = SA.smoothstep(742.0, 775.0, ff) * (1.0 - SA.smoothstep(948.0, 959.0, ff))
    vib = max(b1_env * 0.0034, b4_env * 0.0040)
    if vib > 1e-6:
        sx += vib * (0.65 * math.sin(ff * 2.15) + 0.35 * math.cos(ff * 3.70))
        sy += vib * 0.45 * math.sin(ff * 2.85 + 0.9)
        sz += vib * (0.75 * math.cos(ff * 2.45 + 0.4) + 0.25 * math.sin(ff * 4.10))
    return (sx, sy, sz)


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` smooth one-take + 1f rapid/recoil windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Action F-curves; `CONSTANT` only on cuts."""
    fcurve_count, bezier_keys_set, cut_keys_set = 0, 0, 0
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
    """Create & bake continuous one-take `Cinema_Camera` (6-blade bokeh, shutter=0.45, rapid-fire vibration)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 150.0
    SC.configure_cinema_dof(
        cam_data, focus_distance=0.60, fstop=6.0, blades=6, ratio=1.05, rotation_rad=0.26,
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
            cam_obj, shaken_loc, tgt, roll_deg=float(pose["roll_deg"]), prev_euler=prev_euler,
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
