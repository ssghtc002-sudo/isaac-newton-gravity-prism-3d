"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-smoke-grenade-works` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_smoke_scene.py` share exact framing, `-Y` clear-corridor
guarantees (`Y in [-5.20, -0.15]`), hard cuts, and thin-lens macro DoF sharpness.
"""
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

import smoke_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Tactile decaying micro-shake windows (pin yank, spoon ping, striker snap, 4-port eruption & smoke surge)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("pin_pull", C.EV["pin_pull"], 16, 0.0018, 0.36),
    ("spoon_ping", C.EV["spoon_ping"], 18, 0.0024, 0.42),
    ("canister_clunk", C.EV["canister_clunk"], 14, 0.0016, 0.34),
    ("striker_snap", C.EV["striker_snap"], 16, 0.0022, 0.46),
    ("vent_eruption", C.EV["vent_eruption"], 30, 0.0042, 0.38),
    ("smoke_wall_surge", C.EV["smoke_wall_surge"], 36, 0.0085, 0.26),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["pin_pull"], C.EV["pin_pull"] + 20),
    (C.EV["spoon_ping"] - 2, C.EV["spoon_ping"] + 22),
    (C.EV["striker_snap"] - 3, C.EV["fuse_sizzle"] + 18),
    (C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 26),
    (C.EV["bgm_silence_start"] - 2, C.EV["vent_eruption"] + 28),
    (C.EV["dust_condense_burst"] - 4, C.EV["dust_condense_burst"] + 24),
    (C.EV["cutaway_close"] - 4, C.EV["smoke_wall_surge"] + 34),
)

# Authoritative 9:16 camera knots strictly along the -Y clear corridor (Y in [-5.20, -0.15])
_SHOT_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 1A+1B (1..200): Sunlit proving-yard macro — gloved pin yank off "M18 // GOYAL S MO" -> spoon ping zero blast
    (1.0,    (-0.036, -0.660, 0.112), ( 0.000, 0.0, 0.062), 62.0, 5.6, -0.5),
    (96.0,   ( 0.042, -0.680, 0.104), ( 0.012, 0.0, 0.060), 60.0, 5.6,  0.3),
    (200.0,  ( 0.072, -0.710, 0.108), ( 0.018, 0.0, 0.060), 58.0, 5.6,  0.0),
    # Beat 1C (201..395): M201A1 top fuze macro — raised so stencil & fuze sit cleanly above Y~1500px subtitles
    (201.0,  (-0.022, -0.495, 0.124), ( 0.000, 0.0, 0.098), 72.0, 6.3, -0.4),
    (295.0,  ( 0.014, -0.475, 0.114), ( 0.000, 0.0, 0.094), 74.0, 6.3,  0.3),
    (395.0,  ( 0.000, -0.495, 0.106), ( 0.000, 0.0, 0.092), 70.0, 6.3,  0.0),
    # Beat 2 (396..855): Solid CNC canister cutaway — raised above subtitle zone
    (396.0,  ( 0.026, -0.590, 0.064), ( 0.000, 0.0, 0.044), 64.0, 5.6,  0.0),
    (625.0,  (-0.020, -0.560, 0.060), ( 0.000, 0.0, 0.042), 66.0, 6.3, -0.3),
    (855.0,  ( 0.016, -0.555, 0.068), ( 0.000, 0.0, 0.046), 66.0, 6.3,  0.2),
    # Beat 3 (856..1265): 3A elevated 4-port jet macro -> 3B condensation macro (vents cleanly ABOVE Y~1500px subs!) -> pullback
    (856.0,  ( 0.024, -0.470, 0.305), ( 0.000, 0.0, 0.125), 64.0, 5.6, -0.4),
    (1034.0, (-0.014, -0.475, 0.310), ( 0.000, 0.0, 0.128), 64.0, 5.6,  0.2),
    (1080.0, (-0.006, -0.445, 0.235), ( 0.000, 0.0, 0.146), 68.0, 5.6,  0.1),
    (1146.0, ( 0.012, -0.455, 0.218), ( 0.000, 0.0, 0.148), 66.0, 6.3, -0.2),
    (1228.0, ( 0.016, -0.465, 0.220), ( 0.000, 0.0, 0.146), 66.0, 6.3, -0.1),
    (1265.0, ( 0.036, -0.600, 0.225), ( 0.000, 0.0, 0.130), 56.0, 5.6,  0.0),
    # Beat 4 (1266..1545): Heroic low-angle wide — smoking M18 foreground anchor (tack-sharp f/5.2 on stencil) + rolling emerald wall
    (1266.0, ( 0.045, -0.740, 0.145), ( 0.000, 0.22, 0.155), 34.0, 5.2, -0.3),
    (1380.0, ( 0.075, -0.800, 0.140), ( 0.000, 0.36, 0.195), 31.0, 5.2,  0.2),
    (1545.0, ( 0.095, -0.850, 0.138), ( 0.000, 0.48, 0.225), 30.0, 5.2,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `smoke_contract` beats."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 200.0:
        return ((-0.044, -0.036, 0.000), (0.046, 0.036, 0.146), (0.000, 0.0, 0.072))
    if ff <= 395.0:
        return ((-0.032, -0.032, 0.092), (0.032, 0.032, 0.146), (0.000, 0.0, 0.120))
    if ff <= 855.0:
        return ((-0.034, -0.034, 0.004), (0.034, 0.034, 0.116), (0.000, 0.0, 0.060))
    if ff <= 1235.0:
        u = C.smoothstep(1025.0, 1080.0, ff)
        r = C.lerp(0.034, 0.034, u)
        return ((-r, -r, C.lerp(0.098, 0.105, u)), (r, r, C.lerp(0.195, 0.228, u)), (0.000, 0.0, C.lerp(0.138, 0.154, u)))
    if ff <= 1265.0:
        return ((-0.040, -0.040, 0.095), (0.040, 0.040, 0.205), (0.000, 0.0, 0.146))
    # Beat 4: foreground smoking M18 canister + vent-plume neck anchor
    return ((-0.08, -0.04, 0.000), (0.08, 0.12, 0.34), (0.000, 0.02, 0.12))


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee thin-lens DoF sharpness (`coverage >= 0.80`) on every macro shot without soft focus."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    if dof["passed"]:
        return float(base_fstop)
    return float(max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    ranges = ((1.0, 200.0), (201.0, 395.0), (396.0, 855.0), (856.0, 1265.0), (1266.0, float(C.TOTAL_FRAMES)))
    lo, hi = next((r for r in ranges if r[0] <= ff <= r[1]), ranges[-1])
    knots = tuple(k for k in _SHOT_KNOTS if lo <= k[0] <= hi)

    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    base_fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 11.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    focus_pt = C.BRAND_LOCAL_OFFSET if ff >= 1266.0 else tgt
    focus_dist = max(0.12, math.dist(loc, focus_pt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_fstop, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis tactile micro-shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.010, decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=4` + 1f cut & impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions and `CONSTANT` on hard cuts."""
    n_fc = n_bez = n_cuts = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        n_fc += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    n_cuts += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    n_bez += 1
            if hasattr(fc, "update"):
                fc.update()
    return n_fc, n_bez, n_cuts


def build_cinema_camera(col: Any) -> Any:
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.40`, 6-blade cinema bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.005, 450.0
    SC.configure_cinema_dof(cam_data, focus_distance=0.65, fstop=5.6, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    cam_obj.rotation_mode = "XYZ"
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.50

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: Vec3 | None = None
    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken = (loc[0] + sx, loc[1] + sy, loc[2] + sz)
        prev_euler = SA.orient_camera_look_at(cam_obj, shaken, tgt, roll_deg=pose["roll_deg"], prev_euler=prev_euler)
        cam_data.lens = pose["lens"]
        focus_pt = C.BRAND_LOCAL_OFFSET if fi >= 1266 else tgt
        cam_data.dof.focus_distance = max(0.10, math.dist(shaken, focus_pt))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
