"""cinema_camera.py — 9:16 Cinema Camera Baker (`how-heat-seeking-missile-works`, Blender 5.3.0, <= 160 lines)."""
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

import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("nose_cutaway_open", C.EV["nose_cutaway_open"], 16, 0.0018, 0.42),
    ("cryo_frost_chill", C.EV["cryo_frost_chill"], 18, 0.0014, 0.48),
    ("flare_pop_1", C.EV["flare_pop_1"], 22, 0.0120, 0.32),
    ("vanes_vector_surge", C.EV["vanes_vector_surge"], 40, 0.0095, 0.38),
    ("turn_50g_snap", C.EV["turn_50g_snap"], 72, 0.0240, 0.34),
    ("rocket_shriek_peak", C.EV["rocket_shriek_peak"], 44, 0.0180, 0.40),
    ("laser_fuse_ping", C.EV["laser_fuse_ping"], 24, 0.0140, 0.46),
    ("tail_blast", C.EV["tail_blast"], 56, 0.0650, 0.28),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["nose_cutaway_open"] - 2, C.EV["nose_cutaway_open"] + 16),
    (597, 604),
    (1426, 1438),
    (C.EV["turn_50g_snap"] - 4, C.EV["turn_50g_snap"] + 48),
    (C.EV["laser_fuse_ping"] - 4, C.EV["tail_blast"] + 42),
)


def effective_camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 vertical-sensor calibrated pose from `C.camera_pose_at(f)` with smooth 50-G anchor handoff."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    pose = dict(C.camera_pose_at(ff))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    if ff <= 599.0:
        mp = C.missile_pose(ff)["loc"]
        tgt = (mp[0] + C.lerp(1.29, 1.282, C.smoothstep(95.0, 340.0, ff)), mp[1], mp[2] - 0.012)
        vx, vy, vz = loc[0] - tgt[0], loc[1] - tgt[1], loc[2] - tgt[2]
        pull = C.lerp(1.56, 1.94, C.smoothstep(95.0, 340.0, ff))
        loc = (tgt[0] + vx * pull, tgt[1] + vy * pull, tgt[2] + vz * pull + 0.02)
        lens, fstop = C.clamp(lens * 0.72, 46.0, 54.0), max(fstop, 4.0)
    elif ff <= 1428.0:
        dp = C.drone_pose(ff)["loc"]
        fb = C.smoothstep(985.0, 1080.0, ff) * (1.0 - C.smoothstep(1340.0, 1415.0, ff))
        tgt = (dp[0] - 0.85 * fb, dp[1], dp[2] - 0.15 - 0.95 * fb)
        vx, vy, vz = loc[0] - dp[0], loc[1] - dp[1], loc[2] - dp[2]
        pull = 1.18 + 0.14 * fb
        loc = (dp[0] + vx * pull, dp[1] + vy * pull, dp[2] + vz * pull + 0.25)
        lens, fstop = C.clamp(lens * 0.82, 30.0, 44.0), max(fstop, 5.6)
    else:
        mp, dp = C.missile_pose(ff)["loc"], C.drone_pose(ff)["loc"]
        raw_anc = mp if pose["anchor"] == "missile" else dp
        rl = (loc[0] - raw_anc[0], loc[1] - raw_anc[1], loc[2] - raw_anc[2])
        rt = (tgt[0] - raw_anc[0], tgt[1] - raw_anc[1], tgt[2] - raw_anc[2])
        w = C.smoothstep(1790.0, 1892.0, ff)
        anc = C.lerp3(mp, dp, w)
        # Beat 4A exhaust-runway framing (peaks at f=1560; strictly 0.0 for f>=1695 so f=1892 & f=1944 stay 100% locked!)
        w4a = C.smoothstep(1429.0, 1485.0, ff) * (1.0 - C.smoothstep(1610.0, 1695.0, ff))
        loc = (anc[0] + rl[0] - 0.85 * w4a, anc[1] + rl[1] - 0.40 * w4a, anc[2] + rl[2] + 0.14 * w4a)
        tgt = (anc[0] + rt[0] - 0.25 * w4a, anc[1] + rt[1] - 0.02 * w4a, anc[2] + rt[2] - 0.02 * w4a)
        lens, fstop = C.clamp(lens * 0.92 - 0.96 * w4a, 32.0, 42.0), max(fstop, 4.5)

    pose.update({"loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll})
    return pose


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Decaying 3-axis aerodynamic/blast micro-shake (strictly zero at endpoints & hard cuts)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.068, decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Sorted adaptive camera keyframes (`base_step=4` + cut boundaries + 1f action windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions; `CONSTANT` strictly on hard cuts."""
    fc_cnt = bez_cnt = cut_cnt = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fc_cnt += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    cut_cnt += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    bez_cnt += 1
            if hasattr(fc, "update"):
                fc.update()
    return fc_cnt, bez_cnt, cut_cnt


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 AIM-9X `Cinema_Camera` with 6-blade bokeh, motion blur & cut hygiene."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit, cam_data.sensor_width = "AUTO", 36.0
    cam_data.clip_start, cam_data.clip_end = 0.01, 2500.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.20, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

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
        pose = effective_camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        sloc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)
        prev_euler = SA.orient_camera_look_at(cam_obj, sloc, tgt, roll_deg=float(pose["roll_deg"]), prev_euler=prev_euler)
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.08, math.dist(sloc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])
        for owner, prop in ((cam_obj, "location"), (cam_obj, "rotation_euler"), (cam_data, "lens"),
                            (cam_data.dof, "focus_distance"), (cam_data.dof, "aperture_fstop")):
            owner.keyframe_insert(prop, frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT cuts).", flush=True)
    return cam_obj
