"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-grenade-launcher-works` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_grenade_scene.py` share exact framing, hard-cut, and
thin-lens macro DoF sharpness guarantees.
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

import grenade_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Decaying 3-axis tactile trigger, 35k PSI ignition, THOOMP launch, massive 22m detonation & BONK shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("trigger_pull_click", C.EV["trigger_pull_click"], 8, 0.0011, 0.52),
    ("firing_pin_ignite", C.EV["firing_pin_ignite"], 10, 0.0016, 0.48),
    ("high_pressure_spike", C.EV["high_pressure_spike"], 18, 0.0020, 0.42),
    ("thoomp_launch", C.EV["thoomp_launch"], 28, 0.0085, 0.30),
    ("arming_click_15m", C.EV["arming_click_15m"], 10, 0.0016, 0.46),
    ("distant_sandbag_puff", C.EV["distant_sandbag_puff"], 26, 0.0240, 0.24),
    ("plywood_bonk_dud", C.EV["plywood_bonk_dud"], 18, 0.0082, 0.36),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 30),
    (C.EV["trigger_pull_click"] - 1, C.EV["firing_pin_ignite"] + 10),
    (C.EV["high_pressure_spike"] - 2, C.EV["high_pressure_spike"] + 18),
    (C.EV["thoomp_launch"] - 2, C.EV["thoomp_launch"] + 30),
    (C.EV["arming_click_15m"] - 2, C.EV["arming_click_15m"] + 12),
    (C.EV["distant_sandbag_puff"] - 2, C.EV["close_range_dud_cut"] - 1),
    (C.EV["plywood_bonk_dud"] - 2, C.EV["plywood_bonk_dud"] + 24),
)

# Piecewise knots (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg) — strictly -Y looking +Y
_SHOT_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Shot 1A (1..110): Closer dynamic 3/4 opening hero push minimizing stand tubing -> M203 trigger & "GOYAL S MO 40MM"
    (1.0,    (0.58, -0.96, 1.45), (0.05, 0.0, 1.41),  42.0, 2.8, -2.4),
    (54.0,   (0.34, -0.82, 1.42), (0.04, 0.0, 1.395), 50.0, 2.8, -1.0),
    (110.0,  (0.14, -0.72, 1.40), (0.04, 0.0, 1.385), 64.0, 3.2, -0.2),
    # Shot 1B–2B (111..868): LOCKED 111..540 (preserves f=324 bit-for-bit) -> Beat 2B bore acceleration tracking
    (111.0,  (0.048, -0.58, 1.412), (0.048, 0.0, 1.408), 54.0, 8.0,  0.3),
    (286.0,  (0.036, -0.54, 1.414), (0.036, 0.0, 1.410), 56.0, 8.0,  0.5),
    (420.0,  (0.042, -0.55, 1.414), (0.042, 0.0, 1.410), 55.0, 8.0,  0.2),
    (540.0,  (0.048, -0.56, 1.414), (0.048, 0.0, 1.410), 54.0, 8.0, -0.3),
    (792.0,  (0.072, -0.66, 1.414), (0.072, 0.0, 1.410), 49.0, 7.1, -0.3),
    (868.0,  (0.095, -0.72, 1.412), (0.095, 0.0, 1.408), 46.0, 5.6,  0.0),
    # Shot 2C (869..1050) -> Shot 3A (1051..1260): Punchy medium-close 3/4 muzzle shot -> LOCKED f=1152 rifled spin
    (869.0,  (1.16, -1.10, 1.34), (0.20, 0.0, 1.38), 37.5, 3.6, -0.5),
    (954.0,  (1.22, -1.06, 1.33), (0.22, 0.0, 1.38), 38.0, 3.8,  0.3),
    (1050.0, (1.14, -1.12, 1.34), (0.20, 0.0, 1.38), 38.0, 4.0,  0.0),
    (1152.0, (0.20, -1.00, 1.41), (0.20, 0.0, 1.40), 48.0, 5.6,  0.5),
    (1260.0, (0.27, -1.04, 1.41), (0.27, 0.0, 1.40), 48.0, 5.6,  0.7),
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
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `grenade_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 110.0:
        u = C.smoothstep(1.0, 110.0, ff)
        x0, x1 = C.lerp(-0.10, -0.040, u), C.lerp(0.24, 0.115, u)
        z0, z1 = C.lerp(1.31, 1.325, u), C.lerp(1.47, 1.445, u)
        return ((x0, -0.032, z0), (x1, 0.032, z1), (C.lerp(0.06, 0.04, u), 0.0, 1.385))
    if ff <= 868.0:
        gx = C.grenade_flight_spin_state(ff)["pos"][0]
        x1 = max(0.108, gx + 0.040)
        return ((-0.010, -0.024, 1.392), (x1, 0.024, 1.448), (0.5 * (-0.010 + x1), 0.0, 1.420))
    if ff <= 1050.0:
        rx = C.recoil_and_launch_state(ff)["recoil_x_m"]
        return ((-0.12 + rx, -0.055, 1.26), (0.52 + rx, 0.055, 1.56), (0.20 + rx, 0.0, 1.42))
    if ff <= 1260.0:
        gx = C.grenade_flight_spin_state(ff)["pos"][0]
        cx = C.clamp(gx, 0.09, 0.28)
        return ((cx - 0.125, -0.026, 1.392), (cx + 0.125, 0.026, 1.448), (cx, 0.0, 1.420))
    if ff <= 1494.0:
        gs = C.grenade_flight_spin_state(ff)["pos"]
        if ff <= 1445.0:
            return ((gs[0] - 0.062, -0.024, gs[2] - 0.026), (gs[0] + 0.062, 0.024, gs[2] + 0.026), gs)
        # Dramatic lower wide 22m sandbag detonation framing (fireball + ground dust skirt + blast debris)
        bx, bz = 22.05, 0.85
        return ((bx - 1.15, -0.90, 0.22), (bx + 1.15, 0.90, bz + 2.15), (bx - 0.05, 0.0, 1.55))
    # Beat 3C: Tighter macro-action framing on crushed plywood crater, splinters & rebounding 40mm dud
    dg = C.close_range_dud_and_sandbag_state(ff)["dud_grenade"]["pos"]
    if 1522.0 <= ff <= 1576.0:
        x0, x1 = min(dg[0] - 0.07, 4.63), max(dg[0] + 0.07, C.PLYWOOD_5M_POS[0] + 0.01)
        z0, z1 = max(0.02, min(dg[2] - 0.07, 1.06)), max(dg[2] + 0.07, 1.38)
        ctr = (0.5 * (x0 + x1), 0.0, 0.5 * (z0 + z1))
        return ((x0, -0.14, z0), (x1, 0.14, z1), ctr)
    return ((dg[0] - 0.12, -0.08, max(0.02, dg[2] - 0.10)), (dg[0] + 0.12, 0.08, dg[2] + 0.12), dg)


def _enforce_macro_fstop(focus_dist: float, lens_mm: float, base_fstop: float, aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    if dof["passed"]:
        return float(base_fstop)
    return float(max(base_fstop, dof["recommended_fstop"]))


def _pose_beat3b(f: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Beat 3B (1261..1494): 18deg subtle 3/4 spin-arming track past 15m -> dramatic lower pull-wide for 22m blast."""
    gs = C.grenade_flight_spin_state(f)["pos"]
    u_wide = C.smoothstep(1422.0, 1464.0, f)
    # Subtle 3/4 view (~17.6deg yaw, ~6.8deg pitch = 18.7deg off-orthogonal) so coaxial 3D spin orbit pops in depth
    u_arm = C.smoothstep(1261.0, 1398.0, f)
    tr_loc: Vec3 = (gs[0] + C.lerp(0.145, 0.160, u_arm), C.lerp(-0.56, -0.51, u_arm), gs[2] + C.lerp(0.050, 0.056, u_arm))
    tr_tgt: Vec3 = (gs[0] - 0.002, 0.0, gs[2] - 0.005)
    # Dramatic lower 22m sandbag berm detonation pose centered directly on blown-apart sandbag impact face
    u_det = C.smoothstep(1466.0, 1494.0, f)
    w_loc: Vec3 = (C.lerp(18.40, 18.10, u_det), C.lerp(-5.80, -6.50, u_det), C.lerp(1.25, 1.38, u_det))
    w_tgt: Vec3 = (22.00, 0.0, 1.55)
    loc = C.lerp3(tr_loc, w_loc, u_wide)
    tgt = C.lerp3(tr_tgt, w_tgt, u_wide)
    lens = C.lerp(C.lerp(58.0, 62.0, u_arm), 32.0, u_wide)
    fstop = C.lerp(7.1, 4.0, u_wide)
    roll = C.lerp(0.5, 0.0, u_wide)
    return loc, tgt, lens, fstop, roll


def _pose_beat3c(f: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Beat 3C (1495..1680): tight framing (`f/6.3`) keeping tumbling 40mm dud & crushed plywood crater razor-sharp."""
    dg = C.close_range_dud_and_sandbag_state(f)["dud_grenade"]["pos"]
    f_bonk = float(C.EV["plywood_bonk_dud"])
    if f <= f_bonk:
        u_in = C.smoothstep(1495.0, f_bonk, f)
        tgt_x = C.lerp(dg[0] + 0.05, 4.84, u_in)
        tgt_z = C.lerp(dg[2] - 0.04, 1.24, u_in)
        cam_x = tgt_x - 0.14
        cam_y = C.lerp(-2.10, -1.72, u_in)
        cam_z = tgt_z + 0.08
        lens = C.lerp(49.0, 54.0, u_in)
        roll = 0.0
    else:
        u_reb = C.smoothstep(f_bonk, 1560.0, f)
        u_gnd = C.smoothstep(1562.0, 1594.0, f)
        reb_x, reb_z = 0.56 * dg[0] + 0.44 * 4.96, 0.52 * dg[2] + 0.48 * 1.25
        tgt_x = C.lerp(C.lerp(4.84, reb_x, u_reb), dg[0] + 0.04, u_gnd)
        tgt_z = C.lerp(C.lerp(1.24, reb_z, u_reb), max(0.16, dg[2] - 0.04), u_gnd)
        cam_x = tgt_x - C.lerp(0.14, 0.16, u_gnd)
        cam_y = C.lerp(C.lerp(-1.72, -1.70, u_reb), -2.02, u_gnd)
        cam_z = tgt_z + C.lerp(0.08, 0.22, u_gnd)
        lens = C.lerp(C.lerp(54.0, 54.0, u_reb), 50.0, u_gnd)
        roll = -0.7 * math.sin(math.pi * C.smoothstep(f_bonk, 1680.0, f))
    return (cam_x, cam_y, cam_z), (tgt_x, 0.0, tgt_z), lens, 6.3, roll


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 1260.0:
        if ff <= 110.0:
            knots = tuple(k for k in _SHOT_KNOTS if k[0] <= 110.0)
        elif ff <= 868.0:
            knots = tuple(k for k in _SHOT_KNOTS if 111.0 <= k[0] <= 868.0)
        else:
            knots = tuple(k for k in _SHOT_KNOTS if 869.0 <= k[0] <= 1260.0)
        seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
        k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
        t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
        loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
        tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
        lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
        base_fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 11.0)
        roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
        # Beat-1A opening-only pullback + slight right shift (f<42) so M4 flash hider clears right border; locked f=54 100% untouched!
        if ff < 42.0:
            w1a = 1.0 - C.smoothstep(18.0, 42.0, ff)
            loc = (loc[0] + 0.055 * w1a, loc[1] - 0.095 * w1a, loc[2])
            tgt = (tgt[0] + 0.036 * w1a, tgt[1], tgt[2])
            lens -= 2.0 * w1a
    elif ff <= 1494.0:
        loc, tgt, lens, base_fstop, roll = _pose_beat3b(ff)
    else:
        loc, tgt, lens, base_fstop, roll = _pose_beat3c(ff)

    if ff >= 1533.0:
        dg = C.close_range_dud_and_sandbag_state(ff)["dud_grenade"]["pos"]
        focus_dist = max(0.12, math.dist(loc, dg))
    else:
        focus_dist = max(0.12, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_fstop, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis impact/tactile micro-shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.025, decay_k=2.5,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f cut & impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3, dense_windows=IMPACT_DENSE_WINDOWS,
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
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.38`, 6-blade bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.005, 500.0
    SC.configure_cinema_dof(cam_data, focus_distance=0.80, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.38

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
        cam_data.dof.focus_distance = max(0.10, float(pose["focus_dist"]))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
