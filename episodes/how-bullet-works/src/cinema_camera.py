"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`how-bullet-works`, Blender 5.3.0)."""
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

import bullet_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp micro-recoil impulses on firing pin strike, anvil spark, 35k PSI swell/seal/shove & muzzle exit.
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("pin_strike", C.EV["pin_strike"], 16, 0.0022, 0.34),
    ("primer_spark", C.EV["primer_spark"], 14, 0.0018, 0.36),
    ("powder_ignite", C.EV["powder_ignite"], 22, 0.0032, 0.30),
    ("brass_swell", C.EV["brass_swell"], 24, 0.0020, 0.28),
    ("seal_lock", C.EV["seal_lock"], 24, 0.0026, 0.32),
    ("pressure_peak", C.EV["pressure_peak"], 34, 0.0030, 0.26),
    ("bullet_shove", C.EV["bullet_shove"], 24, 0.0036, 0.34),
    ("muzzle_exit", C.EV["muzzle_exit"], 22, 0.0054, 0.34),
)

# 1-frame dense sampling across mechanical strikes, 35k PSI pressure surge & supersonic muzzle exit.
DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["pin_strike"] - 2, C.EV["primer_crush"] + 4),
    (C.EV["primer_spark"] - 2, C.EV["primer_spark"] + 16),
    (C.EV["powder_ignite"] - 2, C.EV["powder_ignite"] + 24),
    (C.EV["brass_swell"] - 2, C.EV["brass_swell"] + 26),
    (C.EV["seal_lock"] - 2, C.EV["seal_lock"] + 26),
    (C.EV["pressure_peak"] - 2, C.EV["pressure_peak"] + 36),
    (C.EV["bullet_shove"] - 2, C.EV["bullet_shove"] + 26),
    (C.EV["muzzle_exit"] - 4, C.TOTAL_FRAMES),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis firing recoil impulse at frame `f` (strictly zero at endpoints/cuts)."""
    if float(f) <= 1.0 or float(f) >= float(C.TOTAL_FRAMES):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0060,
        decay_k=2.9,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` smooth one-take + 1f recoil/muzzle windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions; `CONSTANT` on any cut frame."""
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
    """Create & bake 100% continuous 9:16 Gunsmith Macro `Cinema_Camera` (6-blade bokeh, motion blur)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 200.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.45,
        fstop=5.6,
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
        scene.render.motion_blur_shutter = 0.42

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
    mode = "one-take BEZIER (0 cuts)" if not cut_set else f"{n_cuts} CONSTANT cut keys"
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER keys, {mode}).",
        flush=True,
    )
    return cam_obj
