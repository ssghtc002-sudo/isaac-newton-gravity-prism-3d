"""cinema_camera.py — 9:16 Carrier Deck to Below-Deck Mk 7 Cinema Camera Baker (Ep #17, <= 220 lines)."""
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

import arrestor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Decaying 3-axis impact camera shake on deck slam, strut peak, throttle surge, Wire #3 snag & hydraulic groan
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("tire_touchdown_slam", C.EV["tire_touchdown_slam"], 34, 0.160, 0.34),
    ("strut_compress_peak", C.EV["strut_compress_peak"], 22, 0.085, 0.28),
    ("hook_deck_scrape", C.EV["hook_deck_scrape"], 26, 0.060, 0.31),
    ("afterburner_surge", C.EV["afterburner_surge"], 48, 0.075, 0.26),
    ("wire3_snag", C.EV["wire3_snag"] + 1, 56, 0.145, 0.36),
    ("spark_shower_burst", C.EV["spark_shower_burst"], 40, 0.095, 0.30),
    ("sheave_spin_whir", C.EV["sheave_spin_whir"], 38, 0.050, 0.28),
    ("hydraulic_piston_groan", C.EV["hydraulic_piston_groan"], 52, 0.080, 0.24),
    ("jet_dead_stop", C.EV["jet_dead_stop"], 36, 0.110, 0.26),
    ("nose_dip_settle", C.EV["nose_dip_settle"], 24, 0.065, 0.22),
)

# 1-frame dense sampling windows around touchdown, afterburner surge, hard cuts, Wire #3 snag & dead stop
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["tire_touchdown_slam"] - 3, C.EV["tire_touchdown_slam"] + 34),
    (C.EV["strut_compress_peak"] - 2, C.EV["strut_compress_peak"] + 16),
    (C.EV["afterburner_surge"] - 3, C.EV["afterburner_surge"] + 32),
    (C.EV["wire1_pass"] - 2, C.EV["wire1_pass"] + 12),
    (C.EV["wire2_pass"] - 2, C.EV["wire2_pass"] + 12),
    (C.EV["wire3_snag"] - 2, C.EV["wire3_snag"] + 56),
    (C.EV["spark_shower_burst"] - 2, C.EV["spark_shower_burst"] + 30),
    (1408, 1468),
    (C.EV["hydraulic_piston_groan"] - 2, C.EV["hydraulic_piston_groan"] + 36),
    (1702, 1778),
    (C.EV["jet_dead_stop"] - 3, C.EV["nose_dip_settle"] + 24),
)


def _snag_macro_pose(ff: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float]:
    hx, _, _ = C.tailhook_world_tip(ff)
    loc_m = (hx + 1.45, -5.95, 0.70)
    tgt_m = (hx + 0.45, 0.0, 0.40)
    # High rear-3/4 (~35deg elevation) looking forward along deck centerline showing FULL 5.45m Wire #3 V-bow!
    u_v = C.smoothstep(1300.0, 1410.0, ff)
    loc_v = (C.lerp(-1.0, -0.5, u_v), C.lerp(-5.2, -5.0, u_v), C.lerp(20.4, 20.6, u_v))
    tgt_v = (C.lerp(28.5, 30.8, u_v), 0.0, 0.45)
    if ff <= 1228.0:
        return loc_m, tgt_m, 35.6, 3.9
    u_cr = C.smoothstep(1228.0, 1300.0, ff)
    # Sweep outside starboard (-Y) as camera cranes up behind Wire #3 to keep sightline 100% clear
    arc_y = -6.5 * math.sin(math.pi * u_cr)
    loc = (C.lerp(loc_m[0], loc_v[0], u_cr), C.lerp(loc_m[1], loc_v[1], u_cr) + arc_y, C.lerp(loc_m[2], loc_v[2], u_cr))
    tgt = C.lerp3(tgt_m, tgt_v, u_cr)
    return loc, tgt, C.lerp(35.6, 19.6 - 0.4 * u_v, u_cr), C.lerp(3.9, 5.6, u_cr)


def _xray_oblique_pose(ff: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float]:
    u = C.smoothstep(1465.0, 1705.0, ff)
    loc = (C.lerp(10.2, 8.8, u), C.lerp(-4.9, -4.5, u), C.lerp(8.55, 8.65, u))
    tgt = (C.lerp(26.2, 26.4, u), 0.0, C.lerp(-3.85, -3.80, u))
    return loc, tgt, C.lerp(24.8, 24.2, u), 5.8


def _dead_stop_pose(ff: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float]:
    u = C.smoothstep(1775.0, 2040.0, ff)
    loc = (C.lerp(107.6, 108.4, u), C.lerp(-19.8, -19.6, u), C.lerp(3.25, 3.15, u))
    tgt = (C.lerp(128.4, 128.8, u), 0.6, C.lerp(1.18, 1.15, u))
    return loc, tgt, C.lerp(29.2, 29.6, u), C.lerp(3.0, 2.9, u)


def effective_camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 cinema camera pose: grounded front-3/4 stern approach -> tight tire+hook macro (f=336) -> AB surge -> unbroken crane."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    base = C.camera_pose_at(ff)
    roll = float(base["roll_deg"])

    # Shot 1 & 2 (1..1188): Grounded front-3/4 stern approach -> tight crushing-tire+oleo+HOOK-3 macro -> AB surge & Wire #1 skip
    if ff <= 1188.0:
        a0, a1 = C.hero_aabb_at(ff)
        cx, cz = 0.5 * (a0[0] + a1[0]), 0.5 * (a0[2] + a1[2])
        u12 = C.smoothstep(196.0, 275.0, ff)
        u23 = C.smoothstep(465.0, 560.0, ff)
        u34 = C.smoothstep(820.0, 960.0, ff)
        cam_dx = C.lerp(C.lerp(C.lerp(27.2, 3.4, u12), -1.8, u23), 1.4, u34)
        cam_y = C.lerp(C.lerp(C.lerp(-10.4, -12.6, u12), -15.2, u23), -11.2, u34) - 3.8 * math.sin(math.pi * u12)
        cam_z = C.lerp(C.lerp(C.lerp(4.25, 0.84, u12), 1.15, u23), 0.88, u34)
        lens = C.lerp(C.lerp(C.lerp(37.5, 29.5, u12), 27.5, u23), 30.0, u34)
        fstop = C.lerp(C.lerp(C.lerp(4.8, 4.2, u12), 4.2, u23), 4.0, u34)
        tgt_dz = C.lerp(-0.62, -0.06, u12)
        tgt = (cx + C.lerp(1.0, 0.0, u12), 0.0, max(0.55, cz + tgt_dz))
        return {"subshot": base["subshot"], "loc": (cx + cam_dx, cam_y, cam_z), "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}

    # Shot 3->4->5 UNBROKEN CONTINUOUS TAKE (1189..2040): Wire #3 macro -> 35deg V-bow -> 36deg X-ray deck -> 320-ft stop
    if ff <= 1410.0:
        loc, tgt, lens, fstop = _snag_macro_pose(ff)
    elif ff < 1465.0:
        u = C.smoothstep(1410.0, 1465.0, ff)
        l0, t0, ln0, fs0 = _snag_macro_pose(1410.0)
        l1, t1, ln1, fs1 = _xray_oblique_pose(1465.0)
        arc_y = -2.2 * math.sin(math.pi * u)
        loc = (C.lerp(l0[0], l1[0], u), C.lerp(l0[1], l1[1], u) + arc_y, C.lerp(l0[2], l1[2], u))
        tgt = C.lerp3(t0, t1, u)
        lens, fstop = C.lerp(ln0, ln1, u), C.lerp(fs0, fs1, u)
    elif ff <= 1705.0:
        loc, tgt, lens, fstop = _xray_oblique_pose(ff)
    elif ff < 1775.0:
        u = C.smoothstep(1705.0, 1775.0, ff)
        l0, t0, ln0, fs0 = _xray_oblique_pose(1705.0)
        l1, t1, ln1, fs1 = _dead_stop_pose(1775.0)
        a0, a1 = C.hero_aabb_at(ff)
        hc = (0.5 * (a0[0] + a1[0]), 0.0, 0.5 * (a0[2] + a1[2]))
        s_arc = math.sin(math.pi * u)
        loc = (hc[0] + C.lerp(l0[0] - t0[0], l1[0] - t1[0], u), C.lerp(l0[1], l1[1], u) - 10.5 * s_arc, C.lerp(l0[2], l1[2], u) + 1.8 * s_arc)
        tgt = C.lerp3(C.lerp3(t0, t1, u), hc, s_arc)
        lens, fstop = C.lerp(ln0, ln1, u) - 2.6 * s_arc, C.lerp(fs0, fs1, u)
    else:
        loc, tgt, lens, fstop = _dead_stop_pose(ff)
    return {"subshot": base["subshot"], "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}



def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Decaying 3-axis carrier deck & hydraulic camera shake (strictly zero on endpoints and hard cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.22,
        decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    """Adaptive camera keyframes (`step=4` smooth + exact `CONSTANT` cut boundaries + 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted F-curves; `CONSTANT` on hard cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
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
    """Create & bake 9:16 `Cinema_Camera` (6-blade bokeh, motion blur 0.38, impact shake, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 2500.0
    SC.configure_cinema_dof(cam_data, focus_distance=10.0, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.38

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = effective_camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (loc[0] + sx, loc[1] + sy, loc[2] + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=pose["roll_deg"], prev_euler=prev_euler,
        )
        cam_data.lens = pose["lens"]
        cam_data.dof.focus_distance = max(1.0, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = pose["fstop"]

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
