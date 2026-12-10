"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`kriss-vector-recoil`, Blender 5.3.0)."""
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
import vector_contract as C  # noqa: E402

# Ultra-crisp minimal downward-damped vibration windows: (tag, f0, dur, amp_z_m, freq_cpf)
# Keeps muzzle visually dead-level while conveying tungsten counterweight vertical thud.
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("shot1_fire", C.EV["shot1_fire"], 16, 0.0020, 0.34),
    ("counterweight_bottom", C.EV["counterweight_bottom"], 22, 0.0026, 0.28),
    ("burst_shot_1", C.EV["burst_shot_1"], 14, 0.0017, 0.38),
    ("burst_shot_2", C.EV["burst_shot_2"], 14, 0.0017, 0.38),
    ("burst_shot_3", C.EV["burst_shot_3"], 16, 0.0019, 0.36),
)

# 1-frame dense sampling windows around each Super-V impulse for crisp vibration capture
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["shot1_fire"] - 1, C.EV["shot1_fire"] + 17),
    (C.EV["counterweight_bottom"] - 1, C.EV["counterweight_bottom"] + 23),
    (C.EV["burst_shot_1"] - 1, C.EV["burst_shot_1"] + 15),
    (C.EV["burst_shot_2"] - 1, C.EV["burst_shot_2"] + 15),
    (C.EV["burst_shot_3"] - 1, C.EV["burst_shot_3"] + 17),
)

MAX_VIB_AMP_M = 0.0032


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return ultra-crisp minimal downward-damped impulse at frame `f` (strictly zero on endpoints/cuts)."""
    fi = int(round(f))
    cuts = set(C.HARD_CUT_PRE_FRAMES or ())
    if f <= 1.0 or f >= float(C.TOTAL_FRAMES) or fi in cuts:
        return (0.0, 0.0, 0.0)

    sx = sy = sz = 0.0
    for _, f0, dur, amp_z, freq_cpf in SHAKE_WINDOWS:
        if dur > 0 and float(f0) <= f <= float(f0 + dur):
            dt = float(f) - float(f0)
            u = dt / float(dur)
            onset = math.sin(min(1.0, dt / 1.5) * 0.5 * math.pi)
            env = onset * math.exp(-3.4 * u) * (1.0 - u)
            # Downward-biased Super-V vertical thud (zero upward muzzle flip) + micro lateral buzz
            sz -= amp_z * env * (0.62 + 0.38 * math.cos(2.0 * math.pi * freq_cpf * dt))
            sx += (0.18 * amp_z) * env * math.sin(2.0 * math.pi * (freq_cpf * 1.31) * dt + 0.5)
            sy += (0.12 * amp_z) * env * math.sin(2.0 * math.pi * (freq_cpf * 0.93) * dt + 1.9)

    return (
        SA.clamp(sx, -MAX_VIB_AMP_M, MAX_VIB_AMP_M),
        SA.clamp(sy, -MAX_VIB_AMP_M, MAX_VIB_AMP_M),
        SA.clamp(sz, -MAX_VIB_AMP_M, MAX_VIB_AMP_M),
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=3` smooth one-take + 1f impulse windows)."""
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
    """Create & bake 100% continuous KRISS Vector One-Take `Cinema_Camera` (6-blade bokeh, BEZIER)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.95,
        fstop=8.0,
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
        scene.render.motion_blur_shutter = 0.40

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in (C.HARD_CUT_PRE_FRAMES or ())}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if cut_set and (fi - 1) in cut_set:
            prev_euler = None
        pose = C.camera_pose_at(float(fi))
        loc = pose["loc"]
        tgt = pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj,
            shaken_loc,
            tgt,
            roll_deg=float(pose["roll_deg"]),
            prev_euler=prev_euler,
        )
        focus_dist = max(0.05, math.dist(shaken_loc, tgt))
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = focus_dist
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    mode = "one-take continuous BEZIER (0 cuts)" if not cut_set else f"{n_cuts} CONSTANT cut keys on {sorted(cut_set)}"
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER keys, {mode}).",
        flush=True,
    )
    return cam_obj
