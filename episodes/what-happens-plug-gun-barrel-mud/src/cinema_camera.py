"""cinema_camera.py — 9:16 Continuous Proving-Range Cinema Camera Rig (S2-30, <= 350 lines).

Pure-Python `camera_pose_at(f)` and `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_mudplug_scene.py` share exact 9:16 framing, hard cuts,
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

import mudplug_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
MOTION_BLUR_SHUTTER = 0.42

# Tactile decaying 3-axis ballistic blast, mud-impact shockwave, head-on slam & banana-peel rupture shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("mud_dip_squelch", C.EV["mud_dip_squelch"], 16, 0.0025, 0.48),
    ("powder_blast_60k", C.EV["powder_blast_60k"], 32, 0.0075, 0.40),
    ("mud_plug_impact", C.EV["mud_plug_impact"], 26, 0.0095, 0.36),
    ("headon_gas_collision", C.EV["headon_gas_collision"], 34, 0.0110, 0.34),
    ("steel_bulge_groan", C.EV["steel_bulge_groan"], 28, 0.0065, 0.45),
    ("banana_peel_rupture", C.EV["banana_peel_rupture"], 48, 0.0165, 0.30),
    ("shooter_jump_startle", C.EV["shooter_jump_startle"], 26, 0.0085, 0.42),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 70),
    (C.EV["vise_lanyard_click"] - 6, C.EV["vise_lanyard_click"] + 22),
    (C.EV["cutaway_open"] - 2, C.EV["powder_blast_60k"] + 34),
    (C.EV["air_crush_squeeze"] - 10, C.EV["air_crush_squeeze"] + 24),
    (C.EV["mud_plug_impact"] - 4, C.EV["shockwave_rebound"] + 30),
    (C.EV["headon_gas_collision"] - 4, C.EV["headon_gas_collision"] + 34),
    (C.EV["steel_bulge_groan"] - 4, C.EV["banana_peel_rupture"] + 54),
    (C.EV["cutaway_close"] - 18, C.EV["cutaway_close"] + 4),
    (C.EV["shooter_jump_startle"] - 16, C.EV["shooter_jump_startle"] + 44),
)

# Piecewise 9:16 cinema camera knots: (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg)
# Strictly on -Y looking +Y (180-deg proving-range axis; zero corridor obstructions).
_SEG1_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 1A (1..109): High-angle tighter macro (~20% tighter) — sealed blued muzzle & wet mud collar dead-center
    (1.0,    ( 0.40, -0.58, 1.24), ( 0.37, 0.00, 1.03), 72.0, 2.2, -0.4),
    (54.0,   ( 0.38, -0.52, 1.21), ( 0.36, 0.00, 0.93), 76.0, 2.2, -0.3),
    (109.0,  ( 0.39, -0.58, 1.20), ( 0.37, 0.00, 1.00), 72.0, 2.2,  0.0),
    # Beat 1B (110..222): Tighter vise profile framing VDI-30 stock, crisp GOYAL S MO & protruding mud plug (|NDC X|<=0.82)
    (166.0,  ( 0.07, -1.46, 1.12), ( 0.07, 0.00, 1.04), 32.5, 2.8,  0.2),
    (222.0,  ( 0.07, -1.44, 1.12), ( 0.07, 0.00, 1.04), 32.5, 2.8,  0.0),
)

_SEG2_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 2A (223..470): Tight hero-centered CNC chamber cutaway (bolt face, .308 brass, burning powder & launch)
    (223.0,  (-0.085, -0.72, 1.075), (-0.085, 0.00, 1.048), 55.0, 2.4,  0.0),
    (330.0,  (-0.080, -0.70, 1.075), (-0.080, 0.00, 1.048), 56.0, 2.4, -0.2),
    (470.0,  ( 0.110, -0.76, 1.080), ( 0.110, 0.00, 1.045), 57.0, 2.4, -0.2),
    # Beat 2B (471..680): Speeding bullet crushes glowing cyan trapped air against jagged 1-inch wet mud plug
    (565.0,  ( 0.285, -0.78, 1.080), ( 0.285, 0.00, 1.045), 59.0, 2.4,  0.2),
    (680.0,  ( 0.315, -0.76, 1.080), ( 0.315, 0.00, 1.045), 60.0, 2.4,  0.0),
)

_SEG3_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 3A (681..900): Dead-stop mud plug impact -> razor Fresnel reflected shockwave arcs rebound down bore
    (681.0,  ( 0.35, -0.74, 1.08), ( 0.35, 0.00, 1.04), 64.0, 2.4, -0.3),
    (775.0,  ( 0.34, -0.74, 1.08), ( 0.34, 0.00, 1.04), 64.0, 2.4,  0.0),
    (900.0,  ( 0.32, -0.76, 1.08), ( 0.32, 0.00, 1.04), 62.0, 2.4,  0.2),
    # Beat 3B (901..1089): Head-on collision with roaring trailing 10,500 PSI propellant gas (~95,000 PSI spike)
    (960.0,  ( 0.32, -0.78, 1.08), ( 0.32, 0.00, 1.04), 60.0, 2.4,  0.1),
    (1089.0, ( 0.34, -0.82, 1.09), ( 0.33, 0.00, 1.04), 58.0, 2.4,  0.0),
)

_SEG4_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 3C (1090..1326): Centered (~X=0.50, ~18% tighter) volumetric molten blast & asymmetric banana-peel rupture!
    (1090.0, ( 0.36, -0.88, 1.10), ( 0.34, 0.00, 1.05), 52.0, 2.6, -0.5),
    (1222.0, ( 0.38, -0.92, 1.11), ( 0.36, 0.00, 1.05), 50.0, 2.6,  0.3),
    (1258.0, ( 0.39, -0.94, 1.11), ( 0.37, 0.00, 1.05), 49.0, 2.8,  0.2),
    (1326.0, ( 0.37, -1.00, 1.12), ( 0.34, 0.00, 1.05), 48.0, 2.8,  0.0),
)

_SEG5A_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 4A (1327..1433): Centered hero reveal of shredded, heat-blued, smoking banana-peeled muzzle (~58% frame width)
    (1327.0, ( 0.30, -0.98, 1.11), ( 0.33, 0.00, 1.05), 48.0, 3.2,  0.0),
    (1385.0, ( 0.31, -0.94, 1.11), ( 0.33, 0.00, 1.05), 49.0, 3.2,  0.0),
    (1433.0, ( 0.32, -0.92, 1.11), ( 0.33, 0.00, 1.05), 50.0, 3.2,  0.0),
)

_SEG5B_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 4B (1434..1590): Cinematic 3/4 knee/mid-thigh-up payoff with shallow f/2.8 bokeh + outer brass pulley fairlead!
    (1434.0, (-2.02, -2.54, 1.39), (-2.08, 0.16, 1.29), 44.5, 2.8, -0.15),
    (1500.0, (-2.04, -2.56, 1.40), (-2.09, 0.16, 1.29), 44.5, 2.8, -0.08),
    (1590.0, (-2.06, -2.60, 1.40), (-2.10, 0.16, 1.30), 44.0, 2.8,  0.0),
)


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


def _lerp3(a: Vec3, b: Vec3, u: float) -> Vec3:
    return (C.lerp(a[0], b[0], u), C.lerp(a[1], b[1], u), C.lerp(a[2], b[2], u))


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `mudplug_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 222.0:
        # Beat 1A: dipped muzzle + wet mud collar -> smoothly transitions to Beat 1B vise + receiver stencil + mud plug
        pitch = math.radians(C.muzzle_dip_pitch_deg(ff))
        mx = -0.080 + 0.460 * math.cos(pitch)
        mz = C.BORE_Z + 0.460 * math.sin(pitch)
        a_min_1a = (mx - 0.055, -0.032, mz - 0.038)
        a_max_1a = (mx + 0.045,  0.032, mz + 0.040)
        ctr_1a = (mx - 0.005, 0.000, mz)
        a_min_1b = (-0.285, -0.055, 0.905)
        a_max_1b = ( 0.425,  0.055, 1.125)
        ctr_1b = ( 0.055, 0.000, 1.048)
        u = C.smoothstep(110.0, 158.0, ff)
        return _lerp3(a_min_1a, a_min_1b, u), _lerp3(a_max_1a, a_max_1b, u), _lerp3(ctr_1a, ctr_1b, u)

    if ff <= 680.0:
        # Beat 2: Centered CNC chamber cutaway & 60k PSI blast -> speeding copper bullet crushing trapped air into mud
        u = C.smoothstep(330.0, 620.0, ff)
        cx = C.lerp(-0.082, 0.315, u)
        return ((cx - 0.082, -0.028, 1.015), (cx + 0.082, 0.028, 1.102), (cx, 0.000, C.BORE_Z))

    if ff <= 1089.0:
        # Beat 3A+3B: Mud impact, reflected pressure wave & head-on collision with roaring gas
        u = C.smoothstep(681.0, 960.0, ff)
        cx = C.lerp(0.350, 0.325, u)
        return ((cx - 0.088, -0.028, 1.018), (cx + 0.088, 0.028, 1.102), (cx, 0.000, C.BORE_Z))

    if ff <= 1326.0:
        # Beat 3C: Bulging muzzle -> centered 4-petal asymmetric banana-peel & volumetric molten blast
        peel = C.ballistic_state(ff)["peel_progress"]
        rad = C.lerp(0.032, 0.118, peel)
        return ((0.245, -rad * 0.72, C.BORE_Z - rad), (0.455, rad * 0.72, C.BORE_Z + rad), (0.360, 0.000, C.BORE_Z))

    if ff <= 1433.0:
        # Beat 4A: Centered ruined, heat-blued, smoking banana-peeled muzzle hero focal subject!
        return ((0.205, -0.095, 0.945), (0.445, 0.095, 1.185), (0.330, 0.000, C.BORE_Z))

    # Beat 4B: Crouched PPE operator pulled cleanly behind clear blast shield gripping T-handle (3/4 knee-up portrait)
    jmp = 0.06 * C.ballistic_state(ff)["shooter_jump"]
    a_min_4b = (-2.540, -0.060, 0.900)
    a_max_4b = (-1.650,  0.380, 1.760 + jmp)
    ctr_4b = (-2.095, 0.160, 1.310 + jmp * 0.5)
    return a_min_4b, a_max_4b, ctr_4b


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every cutaway frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.04, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    return float(base_fstop if dof["passed"] else max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 proving-range cinema camera pose respecting hard cuts & thin-lens DoF."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 222.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG1_KNOTS, ff)
    elif ff <= 680.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG2_KNOTS, ff)
    elif ff <= 1089.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG3_KNOTS, ff)
    elif ff <= 1326.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG4_KNOTS, ff)
    elif ff <= 1433.0:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG5A_KNOTS, ff)
    else:
        loc, tgt, lens, base_f, roll = _eval_knots(_SEG5B_KNOTS, ff)

    focus_dist = max(0.25, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_f, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis ballistic shake + physical -Y/+Z rupture recoil kickback (zero on hard cuts)."""
    sx, sy, sz = SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.038, decay_k=2.3,
    )
    dt = float(f) - float(C.EV["banana_peel_rupture"])
    if 0.0 <= dt <= 68.0 and int(round(f)) not in C.HARD_CUT_PRE_FRAMES:
        u = dt / 68.0
        kick = (1.0 - math.exp(-dt / 1.8)) * math.exp(-u * 4.2)
        sy -= 0.048 * kick
        sz += 0.014 * kick * math.cos(dt * 0.42)
    return (sx, sy, sz)


def roll_jolt_at(f: float) -> float:
    """Punchy damped rotational camera jolt on catastrophic barrel rupture (`f=1222`)."""
    dt = float(f) - float(C.EV["banana_peel_rupture"])
    if 0.0 <= dt <= 64.0 and int(round(f)) not in C.HARD_CUT_PRE_FRAMES:
        return 2.6 * math.sin(dt * 0.52 + 0.4) * math.exp(-dt / 14.0)
    return 0.0


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=4` + 1f hard-cut & ballistic event windows)."""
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
    """Create & bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.48`, 6-blade bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.04, 300.0
    SC.configure_cinema_dof(cam_data, focus_distance=0.90, fstop=2.8, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    cam_obj.rotation_mode = "XYZ"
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
        roll_eff = pose["roll_deg"] + roll_jolt_at(float(fi))
        prev_euler = SA.orient_camera_look_at(cam_obj, shaken, tgt, roll_deg=roll_eff, prev_euler=prev_euler)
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
