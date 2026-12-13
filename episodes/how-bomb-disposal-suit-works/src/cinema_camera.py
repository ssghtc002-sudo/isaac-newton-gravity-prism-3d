"""cinema_camera.py — 9:16 Cinema Camera Baker (`how-bomb-disposal-suit-works`, Blender 5.3.0, <= 190 lines)."""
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

import eod_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Tactile buckle snap, visceral blast shock, ballistic Kevlar catch, shard ricochets & supersonic barotrauma slam
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("strap_buckle_clink", C.EV["strap_buckle_clink"], 10, 0.0018, 0.34),
    ("visor_latch_lock", C.EV["visor_latch_lock"] - 8, 8, 0.0016, 0.38),
    ("blast_detonation", C.EV["blast_detonation"], 58, 0.0360, 0.42),
    ("kevlar_shrapnel_catch", C.EV["kevlar_shrapnel_catch"], 22, 0.0062, 0.44),
    ("visor_shard_ricochet", C.EV["visor_shard_ricochet"], 20, 0.0084, 0.46),
    ("chest_plate_deflect", C.EV["chest_plate_deflect"], 22, 0.0102, 0.42),
    ("pressure_wave_hit", C.EV["pressure_wave_hit"], 44, 0.0260, 0.44),
    ("lung_squeeze_peak", C.EV["lung_squeeze_peak"], 26, 0.0062, 0.34),
    ("eardrum_rupture_ring", C.EV["eardrum_rupture_ring"], 24, 0.0052, 0.50),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["blast_detonation"] - 1, C.EV["blast_detonation"] + 60),
    (C.EV["kevlar_shrapnel_catch"] - 1, C.EV["kevlar_shrapnel_catch"] + 24),
    (C.EV["visor_shard_ricochet"] - 1, C.EV["visor_shard_ricochet"] + 22),
    (C.EV["chest_plate_deflect"] - 1, C.EV["chest_plate_deflect"] + 24),
    (C.EV["pressure_wave_hit"] - 1, C.EV["pressure_wave_hit"] + 46),
    (C.EV["lung_squeeze_peak"] - 1, C.EV["lung_squeeze_peak"] + 28),
    (C.EV["eardrum_rupture_ring"] - 1, C.EV["eardrum_rupture_ring"] + 26),
)


def camera_pose_at(f: float) -> dict[str, Any]:
    """Pure-Python 9:16 Cinema Camera pose from SSOT `eod_contract.camera_pose_at`."""
    return C.camera_pose_at(float(f))


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis blast & ballistic camera shake (strictly 0 on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0420,
        decay_k=2.8,
    )


def _spring_recoil_kick_and_roll(f: float) -> tuple[float, float, float]:
    """Punchy damped-spring camera kickback (dx, dy) & roll jolt (deg) on detonation (f=295) & pressure hit (f=1239)."""
    dx = dy = roll = 0.0
    for f0, dur, kick_m, roll_deg, freq in (
        (C.EV["blast_detonation"], 52.0, 0.075, 1.85, 0.34),
        (C.EV["pressure_wave_hit"], 40.0, 0.052, 1.35, 0.38),
    ):
        if f0 <= f <= f0 + dur:
            dt = f - f0
            env = math.sin(min(1.0, dt / 4.0) * math.pi * 0.5) * math.exp(-dt / (dur * 0.30))
            osc = math.cos(dt * freq)
            dx -= kick_m * env * (0.65 + 0.35 * osc)
            dy -= kick_m * 0.72 * env * (0.65 + 0.35 * osc)
            roll += roll_deg * env * math.sin(dt * freq * 1.35)
    return dx, dy, roll


def collect_camera_keyframes() -> list[int]:
    """Return adaptive camera keyframes (`step=3`, cut brackets & 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Set `BEZIER` (`AUTO_CLAMPED`) on Slotted Action F-curves and `CONSTANT` strictly on hard cuts."""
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
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 `Cinema_Camera` driven by `camera_pose_at` + 6-blade DoF + `shutter=0.40`."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.02
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(cam_data, focus_distance=2.0, fstop=16.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.40

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        kx, ky, r_jolt = _spring_recoil_kick_and_roll(float(fi))
        shaken_loc = (float(loc[0]) + sx + kx, float(loc[1]) + sy + ky, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=float(pose["roll_deg"]) + r_jolt, prev_euler=prev_euler,
        )
        focus_dist = max(0.15, math.dist(shaken_loc, tgt))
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
