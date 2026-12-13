"""cinema_camera.py — Continuous One-Take 9:16 Cinema Camera Baker (`how-flamethrower-works`, Blender 5.3.0)."""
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

import flamethrower_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("valve_clack", C.EV["valve_clack"], 10, 0.0014, 0.42),
    ("nitrogen_valve_open", C.EV["nitrogen_valve_open"], 12, 0.0012, 0.36),
    ("valve_open", C.EV["valve_open"], 12, 0.0018, 0.38),
    ("flare_pop", C.EV["flare_pop"], 16, 0.0036, 0.34),
    ("muzzle_ignite", C.EV["muzzle_ignite"], 32, 0.0062, 0.28),
    ("concrete_splash", C.EV["concrete_splash"], 26, 0.0052, 0.30),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["valve_clack"] - 1, C.EV["valve_clack"] + 11),
    (C.EV["nitrogen_valve_open"] - 1, C.EV["nitrogen_valve_open"] + 13),
    (C.EV["valve_open"] - 1, C.EV["valve_open"] + 13),
    (C.EV["flare_pop"] - 2, C.EV["muzzle_ignite"] + 34),
    (C.EV["concrete_splash"] - 2, C.EV["concrete_splash"] + 28),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis spring ignition/impact shake offset at frame `f` (zero on endpoints/cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0075,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=4` smooth one-take + 1f ignition/impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=4,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) on Slotted Action F-curves; `CONSTANT` on any cut frame."""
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
    """Create & bake continuous One-Take 9:16 `Cinema_Camera` (6-blade bokeh, ignition shake, motion blur)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=1.20,
        fstop=2.4,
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
        focus_dist = max(0.10, math.dist(shaken_loc, tgt))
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
    print(f"[Cinema_Camera] Baked {len(keyframes)} kfs across {n_fc} F-curves ({n_bez} BEZIER, {mode}).", flush=True)
    return cam_obj
