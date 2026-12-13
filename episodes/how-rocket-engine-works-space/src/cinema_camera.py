"""cinema_camera.py — 9:16 Orbital Cinema Camera Rig for `how-rocket-engine-works-space` (S2-28, <= 350 lines).

Pure-Python `camera_pose_at(f)` and `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_rocket_scene.py` share exact 9:16 framing, hard cuts,
and optical thin-lens macro DoF sharpness guarantees.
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

import rocket_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
MOTION_BLUR_SHUTTER = 0.42

# Tactile decaying 3-axis orbital rumble, turbopump spool, 3,300C ignition & supersonic bell thrust shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("jet_choke_flameout", C.EV["jet_choke_flameout"], 24, 0.008, 0.38),
    ("turbopump_spool", C.EV["turbopump_spool"], 34, 0.005, 0.52),
    ("chamber_ignite_3300c", C.EV["chamber_ignite_3300c"], 36, 0.011, 0.44),
    ("throat_choke_squeeze", C.EV["throat_choke_squeeze"], 26, 0.009, 0.40),
    ("bell_supersonic_kick", C.EV["bell_supersonic_kick"], 42, 0.018, 0.36),
    ("newton_recoil_surge", C.EV["newton_recoil_surge"], 48, 0.022, 0.30),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["jet_choke_flameout"] - 4, C.EV["jet_choke_flameout"] + 28),
    (C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 32),
    (C.EV["turbopump_spool"] - 4, C.EV["turbopump_spool"] + 36),
    (C.EV["chamber_ignite_3300c"] - 4, C.EV["chamber_ignite_3300c"] + 36),
    (C.EV["bell_supersonic_kick"] - 4, C.EV["bell_supersonic_kick"] + 44),
    (C.EV["cutaway_close"] - 28, C.EV["cutaway_close"] + 4),
    (C.EV["newton_recoil_surge"] - 4, C.EV["newton_recoil_surge"] + 48),
)

# Piecewise 9:16 cinema camera knots: (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg)
# Strictly on -Y looking +Y (180-deg orbital axis); Beat 4 knots are offsets added to rocket_orbital_offset(f).
_SEG1_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 1A (1..109): Air-breathing jet turbofan choking in deep orbital space above Earth's glowing blue limb
    (1.0,    (-2.35, -3.70,  0.22), (-2.05, 0.90,  0.04), 48.0, 2.4, -0.6),
    (48.0,   (-2.22, -3.60,  0.18), (-2.05, 0.90,  0.04), 49.0, 2.4, -0.3),
    (109.0,  (-2.05, -4.15,  0.18), (-2.00, 0.85,  0.05), 46.0, 2.8,  0.0),
    # Beat 1B (110..212): Wide exterior orbital reveal stopped down to f/6.3 for crisp Earth clouds & limb!
    (156.0,  ( 0.55, -16.20, 0.35), (-0.15, 0.00,  0.15), 35.0, 6.3, -0.4),
    (212.0,  ( 0.42, -16.10, 0.42), ( 0.00, 0.00,  0.20), 35.0, 6.3,  0.0),
)

_SEG2_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 2A (213..461): Shifted slightly lower/wider so entire twin-tank cutaway clears Y=1470-1540px subtitles!
    (213.0,  ( 0.45, -12.80, 1.56), ( 0.00, 0.00,  1.44), 40.0, 3.6,  0.0),
    (360.0,  ( 0.16, -12.60, 1.52), ( 0.00, 0.00,  1.40), 40.0, 3.6,  0.3),
    (461.0,  (-0.24,  -8.40, 1.66), ( 0.00, 0.00,  1.52), 48.0, 3.0,  0.2),
    # Beat 2B (462..718): -183C frost-rimmed icy-blue LOX tank macro
    (560.0,  (-0.18,  -8.10, 1.62), ( 0.00, 0.00,  1.48), 48.0, 3.0,  0.2),
    (718.0,  ( 0.22,  -7.95, 1.54), ( 0.00, 0.00,  1.42), 48.0, 3.0, -0.2),
)

_SEG3_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 2C (719..964): Screaming 36,000 RPM spiral-scroll turbopumps blasting propellants through injector plate
    (719.0,  (-0.34,  -6.30, -0.18), ( 0.00, 0.00, -0.28), 48.0, 2.8,  0.4),
    (816.0,  ( 0.14,  -6.00, -0.22), ( 0.00, 0.00, -0.32), 49.0, 2.8, -0.2),
    (964.0,  ( 0.02,  -5.85, -0.30), ( 0.00, 0.00, -0.38), 50.0, 2.8,  0.0),
)

_SEG4_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 3A (965..1223): 3,300C copper combustion chamber cutaway, isotropic pressure arrows & hourglass throat
    (965.0,  ( 0.26,  -4.85, -1.16), ( 0.00, 0.00, -1.30), 50.0, 2.8, -0.4),
    (1116.0, (-0.16,  -4.75, -1.24), ( 0.00, 0.00, -1.36), 50.0, 2.8,  0.3),
    (1223.0, ( 0.12,  -5.30, -1.48), ( 0.00, 0.00, -1.58), 48.0, 3.0, -0.2),
    # Beat 3B (1224..1450): 300ms silence -> 7,000+ mph flared NASA RS-25 vacuum bell expansion -> fairing seals 100%
    (1308.0, ( 0.34,  -7.90, -2.18), ( 0.00, 0.00, -2.32), 46.0, 3.2, -0.4),
    (1450.0, ( 0.56,  -8.40, -2.15), ( 0.00, 0.00, -2.28), 45.0, 3.2,  0.0),
)

_SEG5_REL_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 4A (1451..1674): Low-left Newton recoil wide exterior (f/6.3); Beat 4B (1675..1950): Sweeping 3/4 banking chase!
    (1451.0, (-4.40, -16.40, -2.05), ( 0.00, 0.00,  0.45), 32.0, 6.3, -1.4),
    (1560.0, (-3.40, -16.80, -1.50), ( 0.00, 0.00,  0.50), 32.5, 6.3, -0.9),
    (1675.0, ( 2.20, -17.60,  0.45), ( 0.15, 0.00,  0.65), 31.5, 7.1, -1.6),
    (1830.0, ( 7.20, -18.40,  2.40), ( 0.40, 0.00,  0.80), 30.0, 7.6, -4.2),
    (1950.0, ( 8.80, -19.00,  3.10), ( 0.50, 0.00,  0.90), 29.5, 8.0, -4.6),
)


def _rot_xyz(pt: Vec3, rx_d: float, ry_d: float, rz_d: float) -> Vec3:
    x, y, z = pt
    rx, ry, rz = math.radians(rx_d), math.radians(ry_d), math.radians(rz_d)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    cx, sx = math.cos(rx), math.sin(rx)
    y, z = y * cx - z * sx, y * sx + z * cx
    x, z = x * cy + z * sy, -x * sy + z * cy
    x, y = x * cz - y * sz, x * sz + y * cz
    return (x, y, z)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _eval_knots(
    knots: tuple[tuple[float, Vec3, Vec3, float, float, float], ...],
    ff: float,
) -> tuple[Vec3, Vec3, float, float, float]:
    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 1.8, 22.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    return loc, tgt, lens, fstop, roll


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `rocket_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 212.0:
        jx, jy, jz = C.JET_REF_POS
        jet_min, jet_max = (jx - 0.30, jy - 0.30, jz - 0.84), (jx + 0.30, jy + 0.30, jz + 0.84)
        rkt_min, rkt_max = (-1.18, -1.18, -3.42), (1.18, 1.18, 4.98)
        u = C.smoothstep(112.0, 148.0, ff)
        return C.lerp3(jet_min, rkt_min, u), C.lerp3(jet_max, rkt_max, u), C.lerp3((jx, jy, jz), (0.0, 0.0, 0.65), u)
    if ff <= 718.0:
        # Smooth push-in from twin cryogenic tanks (2A) into frost-rimmed -183C LOX tank macro (2B)
        u = C.smoothstep(380.0, 456.0, ff)
        a0 = C.lerp3((-1.15, -1.15, 0.72), (-1.14, -1.14, 0.72), u)
        a1 = C.lerp3((1.15, 1.15, 4.50), (1.14, 1.14, 2.58), u)
        return a0, a1, C.lerp3((0.0, 0.0, 2.45), (0.0, 0.0, 1.65), u)
    if ff <= 964.0:
        # Twin 36,000 RPM turbopumps + cryogenic feedlines + injector manifold
        return ((-0.88, -0.48, -0.82), (0.88, 0.48, 0.48), (0.0, 0.0, -0.22))
    if ff <= 1450.0:
        # Smooth pull-down from 3,300C copper chamber & throat (3A) onto full RS-25 flared vacuum bell (3B)
        u = C.smoothstep(1224.0, 1296.0, ff)
        a0 = C.lerp3((-0.62, -0.52, -1.85), (-0.94, -0.94, -3.42), u)
        a1 = C.lerp3((0.62, 0.52, -0.55), (0.94, 0.94, -0.60), u)
        return a0, a1, C.lerp3((0.0, 0.0, -1.20), (0.0, 0.0, -2.05), u)
    ox, oy, oz = C.rocket_orbital_offset(ff)
    rx, ry, rz = C.rocket_orbital_bank_deg(ff)
    pts = [
        _rot_xyz((x, y, z), rx, ry, rz)
        for x in (-1.18, 1.18) for y in (-1.18, 1.18) for z in (-3.42, 4.98)
    ]
    a0 = (min(p[0] for p in pts) + ox, min(p[1] for p in pts) + oy, min(p[2] for p in pts) + oz)
    a1 = (max(p[0] for p in pts) + ox, max(p[1] for p in pts) + oy, max(p[2] for p in pts) + oz)
    c_rot = _rot_xyz((0.0, 0.0, 0.65), rx, ry, rz)
    return a0, a1, (c_rot[0] + ox, c_rot[1] + oy, c_rot[2] + oz)


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every cutaway frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.05, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    return float(base_fstop if dof["passed"] else max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 orbital cinema camera pose respecting hard cuts & thin-lens DoF sharpness."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 212.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG1_KNOTS, ff)
    elif ff <= 718.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG2_KNOTS, ff)
    elif ff <= 964.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG3_KNOTS, ff)
    elif ff <= 1450.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG4_KNOTS, ff)
    else:
        rloc, rtgt, lens, base_f, roll = _eval_knots(_SEG5_REL_KNOTS, ff)
        ox, oy, oz = C.rocket_orbital_offset(ff)
        loc = (rloc[0] + ox, rloc[1] + oy, rloc[2] + oz)
        tgt = (rtgt[0] + ox, rtgt[1] + oy, rtgt[2] + oz)

    focus_dist = max(0.25, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_f, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis propulsion/recoil camera shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.024, decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=4` + 1f cut & propulsion event windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted Actions and `CONSTANT` on hard cuts."""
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
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.42`, 6-blade bokeh, clip_end=2500m)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.05, 2500.0  # Sees full Earth globe at Y=+260m, R=529.36m!
    SC.configure_cinema_dof(cam_data, focus_distance=8.0, fstop=3.2, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = MOTION_BLUR_SHUTTER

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
        cam_data.dof.focus_distance = max(0.25, math.dist(shaken, tgt))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
