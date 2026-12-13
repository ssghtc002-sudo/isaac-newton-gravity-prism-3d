"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`revolver-cylinder-timing`, Blender 5.3.0)."""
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

import revolver_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp bolt-lockup micro-click vibration + heavy .357 Magnum spring recoil + Beat 5 forehead bonk micro-jolt
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("bolt_snap_lock", C.EV["bolt_snap_lock"], 10, 0.0014, 0.48),
    ("primer_strike", C.EV["primer_strike"], 22, 0.0058, 0.30),
    ("muzzle_exit", C.EV["muzzle_exit"], 26, 0.0078, 0.27),
    ("head_impact", C.EV["head_impact"], 10, 0.0045, 0.36),
)

# 1-frame dense sampling windows covering latch click, recoil impulse & Beat 5 bullet-chase/bonk
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["bolt_snap_lock"] - 1, C.EV["bolt_snap_lock"] + 11),
    (C.EV["primer_strike"] - 1, C.EV["primer_strike"] + 23),
    (C.EV["muzzle_exit"] - 1, C.EV["muzzle_exit"] + 27),
    (869, C.TOTAL_FRAMES),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis micro-click / spring recoil offset at frame `f` (zero on endpoints/cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0085,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` smooth one-take + 1f impact windows)."""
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


def build_cinema_camera(col: Any, face_track: dict[int, tuple[float, float, float]] | None = None) -> Any:
    """Create & bake 100% continuous One-Take Revolver `Cinema_Camera` (6-blade bokeh, BEZIER, exact Beat-5 face DoF)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=0.45,
        fstop=5.8,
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
        base_dist = max(0.05, math.dist(shaken_loc, tgt))
        if face_track and fi > 870:
            f_key = fi if fi in face_track else min(face_track.keys(), key=lambda k: abs(k - fi))
            face_dist = max(0.05, math.dist(shaken_loc, face_track[f_key]))
            focus_dist = face_dist if fi >= 875 else C.lerp(base_dist, face_dist, C.smoothstep(870.0, 875.0, float(fi)))
        else:
            focus_dist = base_dist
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
