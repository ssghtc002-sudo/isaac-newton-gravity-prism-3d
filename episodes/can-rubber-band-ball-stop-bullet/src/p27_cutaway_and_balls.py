"""p27_cutaway_and_balls.py — S3-27 Dense Layered Rubber Balls, Gravity Detonation & Dynamic 3D Cutaway (<= 340L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p27_env_props_teardown as P27E  # noqa: E402
import studio_animation as SA, studio_wave4_sets as W4SET  # noqa: E402


def _add_half_core(bm: Any, rad: float, x_sign: int, mi: int, u_seg: int = 32, v_seg: int = 16) -> None:
    vs = set(bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=rad)["verts"])
    for v in vs:
        if (x_sign < 0 and v.co.x > 0.0) or (x_sign > 0 and v.co.x < 0.0):
            v.co.x = 0.0
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mi


def _gravity_bounce_z(z0: float, vz0: float, t: float, z_floor: float, e: float = 0.42, g: float = 9.81) -> tuple[float, float]:
    """Exact 1D parabolic free-fall + damped elastic floor bounce (returns `(z, bounce_factor)`)."""
    z = z0 + vz0 * t - 0.5 * g * t * t
    if z >= z_floor:
        return z, 0.0
    disc = vz0 * vz0 + 2.0 * g * max(0.0, z0 - z_floor)
    t_hit = (vz0 + math.sqrt(max(0.0, disc))) / g
    v_in = abs(vz0 - g * t_hit)
    dt = max(0.0, t - t_hit)
    v_b = e * v_in
    t_b1 = 2.0 * v_b / g
    if dt <= t_b1 and t_b1 > 1e-4:
        return z_floor + max(0.0, v_b * dt - 0.5 * g * dt * dt), 1.0
    dt2 = dt - t_b1
    v_b2 = e * v_b
    t_b2 = 2.0 * v_b2 / g
    if dt2 <= t_b2 and t_b2 > 1e-4:
        return z_floor + max(0.0, v_b2 * dt2 - 0.5 * g * dt2 * dt2), 1.0
    return z_floor, 1.0


def build_small_ball_and_detonation(col_props: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Dense 90mm ball (140 overlapping flat latex bands + ragged torn strata) exploding with gravity/bench bounces."""
    tf, rng, nb = C.STACK_DROP_FRAME, random.Random(2709), len(mats["bands"])
    end_f, all_mats = C.BEATS["3A_REWIND_BANK"][1], [*mats["bands"], mats["inner_core"], mats["core_char"]]
    halves: list[Any] = []

    for sgn, tag in ((-1, "L"), (1, "R")):
        bm = bmesh.new()
        _add_half_core(bm, C.R_SMALL * 0.89, sgn, nb, u_seg=32, v_seg=16)
        # Torn layered 3D rubber strata on the split face (KILLS smooth tan Easter-egg core!)
        for ri in range(10):
            r_in = 0.004 + (C.R_SMALL * 0.86 - 0.004) * (ri / 10.0)
            r_out = r_in + 0.0033
            x_pl = -sgn * (0.0008 + 0.0014 * ((ri % 3) * 0.5))
            mi = (ri * 2 + (0 if sgn < 0 else 1)) % nb
            for s in range(28):
                a0, a1 = math.tau * s / 28.0, math.tau * (s + 1) / 28.0
                w0, w1 = 0.0015 * math.sin(4.0 * a0 + ri), 0.0015 * math.sin(4.0 * a1 + ri)
                pts = [
                    bm.verts.new((x_pl, (r_in + w0) * math.cos(a0), (r_in + w0) * math.sin(a0))),
                    bm.verts.new((x_pl, (r_out + w0) * math.cos(a0), (r_out + w0) * math.sin(a0))),
                    bm.verts.new((x_pl, (r_out + w1) * math.cos(a1), (r_out + w1) * math.sin(a1))),
                    bm.verts.new((x_pl, (r_in + w1) * math.cos(a1), (r_in + w1) * math.sin(a1))),
                ]
                bm.faces.new(pts if sgn < 0 else list(reversed(pts))).material_index = mi
        # 140 densely interwoven overlapping flat matte latex bands
        for i in range(140):
            rm = Euler((rng.uniform(0, math.pi), rng.uniform(0, math.pi), rng.uniform(0, math.pi)), "XYZ").to_matrix().to_4x4()
            P27E.add_sphere_band(bm, C.R_SMALL * rng.uniform(0.915, 1.022), rng.uniform(0.0054, 0.0078), 0.0015, rm, 36, i % nb, x_clip=sgn)
        ob = P27E.finish_mesh(col_props, f"P27_SmallBall_Half{tag}", bm, all_mats, loc=C.P_SMALL, smooth=True)
        ob.rotation_mode = "XYZ"
        if hasattr(ob, "cycles"):
            ob.cycles.use_motion_blur = True
        kfs = SA.collect_adaptive_keyframes(end_f, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=[(110, 175), (348, 400)])
        for fr in kfs:
            tau = C.small_ball_time_at(float(fr))
            t_p = 0.56 * tau  # Phantom Flex slow-mo real gravity kinematics!
            if tau <= 1e-5:
                ob.location, ob.rotation_euler = Vector(C.P_SMALL), Euler((0.0, 0.0, 0.0), "XYZ")
            else:
                z_cur, _ = _gravity_bounce_z(C.Z_LINE, 0.58 + 0.06 * sgn, t_p, C.Z_BENCH + C.R_SMALL * 0.78, e=0.40)
                drag = (1.0 - math.exp(-1.8 * t_p)) / 1.8
                ob.location = Vector((sgn * 0.36 * drag, 0.28 * drag, z_cur))
                ob.rotation_euler = Euler((2.4 * t_p, -sgn * 3.1 * t_p, sgn * 3.8 * t_p), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(1, end_f)], total_frames=tf)
        halves.append(ob)

    # 36 varied frayed/snapped flat latex band bursts arcing under gravity & clamped strictly outside black cradle jaws!
    def _clear_riser(px: float, py: float, pz: float, slen: float, fr: int) -> tuple[float, float, float]:
        if fr <= C.EV["small_ball_hit"]:
            return px, py, pz
        pad = 0.52 * slen
        jx, jy, jz = 0.052 + pad, 0.028 + pad, 1.112 + 0.44 * slen
        if pz < jz and abs(px) < jx and abs(py) < jy:
            if fr <= 165 or pz > 1.055:
                pz = max(pz, jz + 0.008)
            else:
                if (jy - abs(py)) <= (jx - abs(px)):
                    py = (1.0 if py >= 0.0 else -1.0) * (jy + 0.008)
                else:
                    px = (1.0 if px >= 0.0 else -1.0) * (jx + 0.008)
        cr = 0.028 + pad
        if pz < 1.065 and math.hypot(px, py) < cr:
            ang_c = math.atan2(py, px) if math.hypot(px, py) > 1e-4 else 0.7
            px, py = math.cos(ang_c) * (cr + 0.008), math.sin(ang_c) * (cr + 0.008)
        return px, py, pz

    strips: list[Any] = []
    for i in range(36):
        bm_s, ang = bmesh.new(), math.tau * i / 36.0 + rng.uniform(-0.18, 0.18)
        kind, slen = i % 3, rng.uniform(0.038, 0.072)
        if kind == 0:  # Snapped bent C-ribbon
            pts = [Vector((0.008 * math.sin(math.pi * u), slen * (u - 0.5), 0.014 * math.sin(math.pi * u) + 0.003 * math.sin(3.0 * math.pi * u))) for k in range(14) for u in (k / 13.0,)]
        elif kind == 1:  # Whip-kinked flat strap
            pts = [Vector((0.011 * math.sin(2.0 * math.pi * u) * u, slen * (u - 0.5), 0.009 * math.cos(1.5 * math.pi * u))) for k in range(14) for u in (k / 13.0,)]
        else:  # Torn open loop half
            pts = [Vector((0.016 * math.cos(1.35 * math.pi * u), 0.024 * math.sin(1.35 * math.pi * u), 0.005 * math.sin(2.0 * math.pi * u))) for k in range(14) for u in (k / 13.0,)]
        P27E.add_flat_ribbon_pts(bm_s, pts, rng.uniform(0.0044, 0.0068), 0.0012, 0, closed=False)
        sb = P27E.finish_mesh(col_props, f"P27_SmallSnapStrip_{i:02d}", bm_s, [mats["bands"][i % nb]], loc=C.P_SMALL, smooth=True)
        sb.rotation_mode = "XYZ"
        if hasattr(sb, "cycles"):
            sb.cycles.use_motion_blur = True
        vx = math.cos(ang) * rng.uniform(0.38, 0.98)
        vy = rng.uniform(-0.18, 0.85) + 0.25 * math.sin(ang)
        if abs(vy) < 0.24:
            vy = (0.30 if vy >= 0.0 else -0.30)
        vz0 = max(0.58, rng.uniform(0.45, 1.10) * (0.70 + 0.30 * abs(math.sin(ang))))
        r0 = Vector((rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 2.0)))
        wr = Vector((rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0)))
        kfs_s = (114, 120, 130, 138, 145, 155, 165, 178, 195, 228, 270, 315, 348, 354, 375, 396)
        for fr in kfs_s:
            tau = C.small_ball_time_at(float(fr))
            t_p = 0.62 * tau
            z_cur, hit = _gravity_bounce_z(C.Z_LINE + rng.uniform(-0.01, 0.025), vz0, t_p, C.Z_BENCH + 0.004, e=0.35)
            drag = (1.0 - math.exp(-2.2 * t_p)) / 2.2
            sc = 0.30 + 0.70 * SA.smoothstep(0.0, 0.08, tau)
            px, py, pz = _clear_riser(vx * drag, vy * drag, z_cur, slen * sc, fr)
            sb.location = Vector((px, py, pz))
            sb.rotation_euler = Euler(r0 + wr * (t_p * (0.35 if hit > 0.5 else 1.0)), "XYZ")
            sb.scale = Vector((sc, sc, sc))
            for dp in ("location", "rotation_euler", "scale"):
                sb.keyframe_insert(dp, frame=fr)
        SA.set_fcurve_interp(sb, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(sb, [(C.EV["small_ball_hit"], C.EV["rewind_end"])], total_frames=tf)
        strips.append(sb)

    shards = W4SET.build_shatter_debris_burst(
        col_props, "P27_SmallBandDebris", (0.0, 0.012, C.Z_LINE + 0.018), 14, mat=mats["bands"][0],
        f_impact=C.EV["small_ball_hit"], f_end=C.BEATS["2_SNAP_WHIP_MACRO"][1],
        vel_dir=(0.0, 1.0, 0.25), spread=0.80, size_range=(0.003, 0.008), seed=27,
    )
    return {"halves": halves, "whips": strips, "shards": shards}


def build_giant_intact_ball(col_props: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Massive 300mm 18lb rubber ball: 13 strictly stratified 1.85mm-separated wrap layers (ZERO triangular z-fighting!)."""
    tf, rng, nb, bm = C.STACK_DROP_FRAME, random.Random(2727), len(mats["bands"]), bmesh.new()
    vs_c = set(bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=22, radius=0.1255)["verts"])
    for f in bm.faces:
        if all(v in vs_c for v in f.verts):
            f.material_index = nb
    # Inner dark base-seal wrap strictly beneath outer layers (r <= 0.1280)
    for i in range(48):
        rm = Euler((rng.uniform(0, math.pi), rng.uniform(0, math.pi), rng.uniform(0, math.pi)), "XYZ").to_matrix().to_4x4()
        P27E.add_sphere_band(bm, 0.1264 + 0.0012 * (i % 2), rng.uniform(0.009, 0.012), 0.0011, rm, 36, i % nb, x_clip=0)
    # 13 discrete concentric layers with >= 1.85mm radial separation (band thickness 1.38mm -> +0.47mm clean gap!)
    z_offsets = (-0.078, -0.052, -0.026, 0.0, 0.026, 0.052, 0.078)
    for lay in range(13):
        r_l = 0.1296 + lay * 0.00185  # 0.1296 .. 0.1518m (outer surface = 0.1525m, flush with V-cradle & palm!)
        rm = Euler((lay * 1.13 + rng.uniform(-0.22, 0.22), lay * 1.87 + rng.uniform(-0.22, 0.22), lay * 0.71 + rng.uniform(-0.22, 0.22)), "XYZ").to_matrix().to_4x4()
        for zi, z_off in enumerate(z_offsets):
            ph = rng.uniform(0.0, math.tau)
            pts = []
            for s in range(72):
                a = math.tau * s / 72.0
                zw = z_off + 0.0018 * math.sin(2.0 * a + ph)
                rxy = math.sqrt(max(1e-6, r_l * r_l - zw * zw))
                pts.append(rm @ Vector((rxy * math.cos(a), rxy * math.sin(a), zw)))
            P27E.add_flat_ribbon_pts(bm, pts, rng.uniform(0.0092, 0.0114), 0.00138, (lay * 3 + zi) % nb, closed=True)
    giant = P27E.finish_mesh(col_props, "P27_GiantBall_Intact", bm, [*mats["bands"], mats["inner_core"]], loc=C.P_GIANT, smooth=True)
    if hasattr(giant, "cycles"):
        giant.cycles.use_motion_blur = True
    f_b0, f_b1 = C.BEATS["3B_GIANT_BALL_DROP"]
    kfs_g = sorted(
        set(range(f_b0, f_b1 + 1, 2)) | set(range(1076, 1194, 2))
        | {f_b0, C.DROP_IMPACT_FRAME, C.EV["big_ball_lock"], f_b1, C.BEATS["6A_SMUG_REVEAL"][0], 1095, 1126, 1194, tf}
    )
    for fr in kfs_g:
        pos, sc = C.giant_ball_drop_pos_at(float(fr))
        giant.location, giant.scale = Vector(pos), Vector(sc)
        giant.keyframe_insert("location", frame=fr); giant.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(giant, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(giant, [(f_b0, C.BEATS["4A_SHOT2_BULLET_CAM"][1]), (C.BEATS["6A_SMUG_REVEAL"][0], tf)], total_frames=tf)

    bm_e = bmesh.new()
    bmesh.ops.create_cone(
        bm_e, cap_ends=True, segments=28, radius1=0.0098, radius2=0.0058, depth=0.007,
        matrix=Matrix.Translation((0.0, -C.R_GIANT - 0.0005, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    for k in range(12):
        a = math.tau * k / 12.0; ca, sa = math.cos(a), math.sin(a)
        pts = [Vector((ca * (0.007 + 0.020 * u), -C.R_GIANT - 0.002 - 0.013 * math.sin(math.pi * u), sa * (0.007 + 0.020 * u))) for j in range(10) for u in (j / 9.0,)]
        P27E.add_flat_ribbon_pts(bm_e, pts, 0.0046, 0.0012, (k % nb) + 1, closed=False)
    scar = P27E.finish_mesh(col_props, "P27_Giant_EntryScar", bm_e, [mats["core_char"], *mats["bands"]], loc=C.P_GIANT, smooth=True)
    SA.keyframe_visibility(scar, [(C.BEATS["6A_SMUG_REVEAL"][0], tf)], total_frames=tf)
    return {"giant_intact": giant, "entry_scar": scar}


from p27_cutaway_mesh import build_giant_solid_cutaway  # noqa: E402, F401
