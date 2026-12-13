"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`how-rpg-destroys-tank`, Blender 5.3.0)."""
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

import rpg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Decaying launch, 10m sustainer ignition, nose impact, RDX detonation & armor breach micro-shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("booster_fire", C.EV["booster_fire"], 24, 0.0055, 0.30),
    ("fin_lock", C.EV["fin_lock"], 10, 0.0014, 0.45),
    ("sustainer_ignite", C.EV["sustainer_ignite"], 34, 0.0075, 0.28),
    ("nose_impact", C.EV["nose_impact"], 18, 0.0040, 0.36),
    ("he_detonation", C.EV["he_detonation"], 28, 0.0048, 0.34),
    ("spear_strike_armor", C.EV["spear_strike_armor"], 26, 0.0046, 0.32),
    ("armor_breach_exit", C.EV["armor_breach_exit"], 22, 0.0052, 0.28),
)

# 1-frame dense windows across kinetic impacts and thrust transitions
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["booster_fire"] - 2, C.EV["booster_fire"] + 26),
    (C.EV["fin_snap"] - 2, C.EV["fin_lock"] + 12),
    (C.EV["sustainer_ignite"] - 2, C.EV["sustainer_ignite"] + 36),
    (C.EV["nose_impact"] - 2, C.EV["nose_impact"] + 20),
    (C.EV["he_detonation"] - 2, C.EV["he_detonation"] + 30),
    (C.EV["spear_strike_armor"] - 2, C.EV["spear_strike_armor"] + 28),
    (C.EV["armor_breach_exit"] - 2, C.EV["armor_breach_exit"] + 24),
)


def effective_camera_pose_at(f: float) -> dict[str, Any]:
    """Contract camera pose with C1-continuous full-rocket flight lock (keeps entire PG-7V inside |NDC X|<=0.82)."""
    pose = dict(C.camera_pose_at(f))
    loc = pose["loc"]
    tgt = pose["tgt"]
    lens = float(pose["lens"])
    nx = C.rocket_nose_x(f)
    mid_x = nx - 0.4625

    # Smooth full-rocket tracking lock during B1 fin-snap & B2 flight (keeps entire PG-7V inside |NDC X|<=0.82)
    w_trk = C.smoothstep(224.0, 264.0, f) * (1.0 - C.smoothstep(708.0, 748.0, f))
    if w_trk > 1e-5:
        u_dist = C.smoothstep(430.0, 660.0, f)
        cam_y = C.lerp(-2.18, -1.82, u_dist)
        cam_z = C.lerp(0.14, 0.12, u_dist)
        trk_lens = C.lerp(30.0, 34.0, u_dist)
        loc = C.lerp3(loc, (mid_x - 0.02, cam_y, cam_z), w_trk)
        tgt = C.lerp3(tgt, (mid_x - 0.02, 0.0, 0.0), w_trk)
        lens = C.lerp(lens, trk_lens, w_trk)

    pose["loc"], pose["tgt"], pose["lens"] = loc, tgt, lens
    return pose


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis recoil/impact camera offset at frame `f` (zero at endpoints/cuts)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.0085, decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=3, dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Action F-curves; `CONSTANT` only on cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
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
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 100% continuous One-Take RPG-7 `Cinema_Camera` (6-blade bokeh, motion blur)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.008
    cam_data.clip_end = 800.0
    SC.configure_cinema_dof(cam_data, focus_distance=0.82, fstop=4.5, blades=6, ratio=1.05, rotation_rad=0.26)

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
        pose = effective_camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=float(pose["roll_deg"]), prev_euler=prev_euler,
        )
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.06, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    mode = "one-take BEZIER (0 cuts)" if not cut_set else f"{n_cuts} CONSTANT cut keys"
    print(f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves ({n_bez} BEZIER, {mode}).", flush=True)
    return cam_obj
