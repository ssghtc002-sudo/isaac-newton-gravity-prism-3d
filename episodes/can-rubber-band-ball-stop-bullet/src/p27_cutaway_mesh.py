"""p27_cutaway_mesh.py — S3-27 Seamless 32-Ring Concentric Rubber Cutaway & Deep Ribbed Trough (<= 240L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p27_env_props_teardown as P27E  # noqa: E402
import studio_animation as SA  # noqa: E402

# Non-repeating 32-ring rubber color cycle (1 uniform color per continuous ring — ZERO radial pizza-slice seams!)
_RING_SEQ: tuple[int, ...] = (
    0, 2, 4, 3, 1, 5, 0, 6, 4, 2, 1, 3, 0, 5, 4, 6,
    1, 2, 0, 3, 5, 4, 1, 6, 0, 2, 4, 5, 1, 3, 0, 4,
)


def _layer_r(ri: int, n_rings: int, ang: float, r_max: float) -> tuple[float, float]:
    """Smooth wavy concentric radius bounds for ring `ri` (identical across static body & uncut channel bridge!)."""
    dr = (r_max - 0.0092) / float(n_rings)
    w = 0.0017 * math.sin(3.0 * ang + 1.1 * ri) + 0.0008 * math.cos(7.0 * ang - 0.8 * ri)
    r0 = max(0.003, 0.0092 + ri * dr + w)
    return r0, r0 + dr * 0.86  # 14% dark recessed rubber crevice between concentric rings


def _add_ring_strip(
    bm: Any, ri: int, n_rings: int, a0: float, a1: float, n_steps: int,
    x_bk: float, x_fr: float, mi: int, r_max: float, cap_ends: bool = False,
    r_fixed: tuple[float, float] | None = None,
) -> None:
    """Extrude continuous beveled 3D concentric rubber ring strip (shared arc verts -> ZERO radial seams!)."""
    b = 0.00038
    prof: list[tuple[Any, Any, Any, Any]] = []
    for k in range(n_steps + 1):
        ang = a0 + (a1 - a0) * (k / float(n_steps))
        c, s = math.cos(ang), math.sin(ang)
        r0, r1 = r_fixed if r_fixed is not None else _layer_r(ri, n_rings, ang, r_max)
        rb0, rb1 = r0 + b, max(r0 + b + 0.00025, r1 - b)
        prof.append((
            bm.verts.new((x_bk, r0 * c, r0 * s)), bm.verts.new((x_fr, rb0 * c, rb0 * s)),
            bm.verts.new((x_fr, rb1 * c, rb1 * s)), bm.verts.new((x_bk, r1 * c, r1 * s)),
        ))
    for k in range(n_steps):
        p0, p1 = prof[k], prof[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((p0[j], p0[jn], p1[jn], p1[j])).material_index = mi
    if cap_ends and len(prof) >= 2:
        p0, pe = prof[0], prof[-1]
        bm.faces.new((p0[0], p0[3], p0[2], p0[1])).material_index = mi
        bm.faces.new((pe[0], pe[1], pe[2], pe[3])).material_index = mi


def _add_open_back_shell(bm: Any, rad: float, mi: int, ch_hw: float, y_max_cav: float) -> None:
    """Back outer hemisphere strictly at X <= -0.0025 & open behind trough (KILLS flat X=0 beige backing plate!)."""
    ret = bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=22, radius=rad)
    vset = set(ret["verts"])
    del_f = []
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            fc = f.calc_center_median()
            if fc.x > -0.0025 or (abs(fc.z) < ch_hw + 0.005 and fc.y <= y_max_cav + 0.005 and fc.x > -0.015):
                del_f.append(f)
            else:
                f.material_index = mi
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context="FACES")


def _spawn_ring_bridge(
    col_props: Any, name: str, ri: int, n_rings: int, a0: float, a1: float, n_steps: int,
    x_fr: float, mi: int, mats: dict[str, Any], C: Any, y_arc: float, ch_hw: float,
    f_c0: int, f_c1: int, f_stop: int, r_fixed: tuple[float, float] | None = None,
) -> tuple[Any, int]:
    """Seamless uncut concentric ring bridge ahead of Y_bullet -> bows elastically at nose -> snaps at f_pierce!"""
    tf = C.STACK_DROP_FRAME
    f_pierce = next((fr for fr in range(f_c0, f_stop + 1) if C.bullet_pos_at(float(fr))[1] + 0.5 * C.BULLET_LEN >= y_arc + 0.0018), f_stop + 1)
    f_touch = next((fr for fr in range(f_c0, f_stop + 1) if C.bullet_pos_at(float(fr))[1] + 0.5 * C.BULLET_LEN >= y_arc - 0.0055), f_pierce)
    eps = 0.00008 if (a1 - a0) < 6.0 else 0.0
    bm_b = bmesh.new()
    _add_ring_strip(bm_b, ri, n_rings, a0 + eps, a1 - eps, n_steps, -0.0014, x_fr, 0, C.R_GIANT - 0.002, cap_ends=(eps > 0.0), r_fixed=r_fixed)
    ob = P27E.finish_mesh(col_props, name, bm_b, [mats["bands"][mi]], loc=C.P_GIANT, smooth=False)
    ob.shape_key_add(name="Basis", from_mix=False)
    sk_bow = ob.shape_key_add(name="Bow", from_mix=False)
    for idx, v in enumerate(ob.data.vertices):
        w_z = max(0.0, math.cos(0.5 * math.pi * min(1.0, abs(float(v.co.z)) / max(0.004, ch_hw))))
        sk_bow.data[idx].co = Vector((v.co.x, v.co.y + 0.0038 * w_z, v.co.z))
    if f_pierce > f_c0:
        sk_bow.value = 0.0; sk_bow.keyframe_insert("value", frame=f_c0)
        if f_touch > f_c0 and f_touch < f_pierce:
            sk_bow.value = 0.0; sk_bow.keyframe_insert("value", frame=max(f_c0, f_touch - 1))
            sk_bow.value = 1.0; sk_bow.keyframe_insert("value", frame=max(f_touch, f_pierce - 1))
        SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f_c0, min(f_c1, f_pierce - 1))], total_frames=tf)
    else:
        SA.keyframe_visibility(ob, [], total_frames=tf)
    return ob, f_pierce


def build_giant_solid_cutaway(col_props: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """32 seamless uniform-color concentric rubber rings + deep ribbed shadowed trough + progressive elastic snap."""
    tf, rng, nb = C.STACK_DROP_FRAME, random.Random(2777), len(mats["bands"])
    f_c0, f_c1, f_stop = C.BEATS["4B_SOLID_CUTAWAY_SNAP"][0], C.BEATS["5_CORE_DEAD_STOP"][1], C.EV["bullet_stop"]
    all_mats = [*mats["bands"], mats["inner_core"], mats["core_char"], mats["trough_rubber"]]
    mi_trough = nb + 2
    ch_hw, y_max_cav, r_max = 0.0086, C.Y_BULLET_STOP + 0.5 * C.BULLET_LEN + 0.0012, C.R_GIANT - 0.002

    # 1. Open back hemisphere (ZERO X=0 flat beige plate!) + dark crevice backing strictly outside channel
    bm = bmesh.new()
    _add_open_back_shell(bm, C.R_GIANT * 0.945, nb, ch_hw, y_max_cav)
    for i in range(200):
        rm = Euler((rng.uniform(0, math.pi), rng.uniform(0, math.pi), rng.uniform(0, math.pi)), "XYZ").to_matrix().to_4x4()
        P27E.add_sphere_band(bm, C.R_GIANT * rng.uniform(0.955, 1.020), rng.uniform(0.0076, 0.0112), 0.0022, rm, 44, i % nb, x_clip=-1)
    n_bk_r, n_bk_a = 10, 80
    for ir in range(n_bk_r):
        rb0, rb1 = 0.001 + (r_max - 0.001) * (ir / float(n_bk_r)), 0.001 + (r_max - 0.001) * ((ir + 1) / float(n_bk_r))
        rm_b = 0.5 * (rb0 + rb1)
        for s in range(n_bk_a):
            a0, a1 = math.tau * s / n_bk_a, math.tau * (s + 1) / n_bk_a
            am = 0.5 * (a0 + a1)
            if abs(rm_b * math.sin(am)) < ch_hw + 0.0015 and rm_b * math.cos(am) <= y_max_cav + 0.002:
                continue
            bm.faces.new([
                bm.verts.new((-0.0017, rb0 * math.cos(a0), rb0 * math.sin(a0))),
                bm.verts.new((-0.0017, rb1 * math.cos(a0), rb1 * math.sin(a0))),
                bm.verts.new((-0.0017, rb1 * math.cos(a1), rb1 * math.sin(a1))),
                bm.verts.new((-0.0017, rb0 * math.cos(a1), rb0 * math.sin(a1))),
            ]).material_index = mi_trough

    # 2. 32 continuous concentric rings (1 uniform color/ring!) split cleanly at exact +-ch_hw -> seamless bridges!
    n_rings, bridges, frays = 32, [], []
    dr = (r_max - 0.0092) / float(n_rings)
    for ri in range(n_rings):
        mi = _RING_SEQ[ri % len(_RING_SEQ)] % nb
        x_fr = 0.0006 + 0.0011 * ((ri * 7) % 5) / 4.0
        r_mid = 0.0092 + (ri + 0.5) * dr
        d_neg = math.asin(min(0.92, ch_hw / max(0.0095, r_mid)))
        cut_pos = r_mid <= (y_max_cav + 0.002)
        d_pos = d_neg if cut_pos else 0.0
        if cut_pos:
            n_st_s = max(24, int(52 * (1.0 - (d_pos + d_neg) / math.pi)))
            _add_ring_strip(bm, ri, n_rings, d_pos, math.pi - d_neg, n_st_s, -0.0014, x_fr, mi, r_max, cap_ends=True)
            _add_ring_strip(bm, ri, n_rings, math.pi + d_neg, math.tau - d_pos, n_st_s, -0.0014, x_fr, mi, r_max, cap_ends=True)
        else:
            _add_ring_strip(bm, ri, n_rings, math.pi + d_neg, 3.0 * math.pi - d_neg, 108, -0.0014, x_fr, mi, r_max, cap_ends=True)
        br_specs = [(f"P27_RingArc_N_{ri:02d}", math.pi - d_neg, math.pi + d_neg, -r_mid)]
        if cut_pos:
            br_specs.append((f"P27_RingArc_P_{ri:02d}", -d_pos, d_pos, +r_mid))
        for bnm, ba0, ba1, y_arc in br_specs:
            n_st = max(8, int(round((ba1 - ba0) * r_mid / 0.0018)))
            br_ob, f_p = _spawn_ring_bridge(col_props, bnm, ri, n_rings, ba0, ba1, n_st, x_fr, mi, mats, C, y_arc, ch_hw, f_c0, f_c1, f_stop)
            bridges.append(br_ob)
            if ri % 2 == 0 and f_p <= f_stop:
                for sz_i, sz in enumerate((-1.0, 1.0)):
                    bm_f, flen = bmesh.new(), rng.uniform(0.014, 0.028)
                    pts = [
                        Vector((0.0012 + 0.0038 * u * (1.0 - 0.4 * u), -flen * u,
                                sz * (ch_hw - 0.0006 + 0.0085 * u + 0.0038 * math.sin(2.4 * math.pi * u) * u)))
                        for k in range(12) for u in (k / 11.0,)
                    ]
                    P27E.add_flat_ribbon_pts(bm_f, pts, rng.uniform(0.0024, 0.0034), 0.0008, 0, closed=False)
                    fb = P27E.finish_mesh(col_props, f"P27_CutFray_{ri:02d}_{'P' if y_arc > 0 else 'N'}_{sz_i}", bm_f, [mats["bands"][mi]], loc=(0.0, y_arc, C.Z_LINE), smooth=True)
                    fb.rotation_mode = "XYZ"
                    for fr, sc_v, rx in ((f_p, 0.15, 0.0), (min(f_c1, f_p + 5), 1.10, sz * 0.40), (min(f_c1, f_p + 14), 0.96, sz * 0.24), (f_c1, 1.0, sz * 0.28)):
                        fb.scale, fb.rotation_euler = Vector((sc_v, sc_v, sc_v)), Euler((rx, 0.0, -0.18 * sz * sc_v), "XYZ")
                        fb.keyframe_insert("scale", frame=fr); fb.keyframe_insert("rotation_euler", frame=fr)
                    SA.set_fcurve_interp(fb, "BEZIER", handle_type="AUTO_CLAMPED")
                    SA.keyframe_visibility(fb, [(f_p, f_c1)], total_frames=tf)
                    frays.append(fb)
    for c_nm, a0c, a1c, rf, yc, cmi in (
        ("P27_RingArc_CoreN", 0.5 * math.pi, 1.5 * math.pi, (0.0046, 0.0086), -0.0062, 4),
        ("P27_RingArc_Core0", 0.0, math.tau, (0.0006, 0.0042), 0.0, 1),
        ("P27_RingArc_CoreP", -0.5 * math.pi, 0.5 * math.pi, (0.0046, 0.0086), +0.0062, 4),
    ):
        br_c, _ = _spawn_ring_bridge(col_props, c_nm, 0, n_rings, a0c, a1c, 16, 0.0011, cmi, mats, C, yc, ch_hw, f_c0, f_c1, f_stop, r_fixed=rf)
        bridges.append(br_c)

    # 3. 36 subtle severed band accents outside the channel + DEEP SHADOWED 3D RIBBED CONCAVE TROUGH
    for oi in range(36):
        rr, aa = rng.uniform(0.020, r_max - 0.010), rng.uniform(0.0, math.tau)
        yo, zo = rr * math.cos(aa), rr * math.sin(aa)
        if abs(zo) < ch_hw + 0.008 and yo <= y_max_cav + 0.008:
            continue
        ri_m = min(n_rings - 1, max(0, int((rr - 0.0092) / dr)))
        ta = aa + math.pi * 0.5 + rng.uniform(-0.30, 0.30)
        dy, dz = math.cos(ta) * 0.0055, math.sin(ta) * 0.0055
        pts = [Vector((-0.0006, yo - dy, zo - dz)), Vector((0.0018, yo, zo)), Vector((0.0007, yo + dy, zo + dz))]
        P27E.add_flat_ribbon_pts(bm, pts, rng.uniform(0.0028, 0.0042), 0.0012, _RING_SEQ[ri_m % len(_RING_SEQ)] % nb, closed=False)

    y_cav0, n_cy, n_ca = -C.R_GIANT + 0.001, 52, 16
    t_rings = []
    for iy in range(n_cy + 1):
        yc = y_cav0 + (y_max_cav - y_cav0) * (iy / float(n_cy))
        end_taper = 1.0 - 0.72 * SA.smoothstep(y_max_cav - 0.012, y_max_cav, yc)
        depth_x = 0.0112 * end_taper + 0.00055 * math.sin(yc * 430.0)
        rad_z = ch_hw * (1.0 - 0.20 * SA.smoothstep(y_max_cav - 0.010, y_max_cav, yc))
        ring = []
        for ia in range(n_ca + 1):
            ang = -math.pi * 0.5 + math.pi * (ia / float(n_ca))
            jag = 0.00055 * math.sin(iy * 2.3 + ia * 1.7)
            ring.append(bm.verts.new((-0.0006 - (depth_x + jag) * math.cos(ang), yc, (rad_z + 0.4 * jag) * math.sin(ang))))
        t_rings.append(ring)
    for iy in range(n_cy):
        for ia in range(n_ca):
            bm.faces.new((t_rings[iy][ia], t_rings[iy + 1][ia], t_rings[iy + 1][ia + 1], t_rings[iy][ia + 1])).material_index = mi_trough
    vc_end = bm.verts.new((-0.0025, y_max_cav + 0.001, 0.0))
    for ia in range(n_ca):
        bm.faces.new((t_rings[-1][ia], vc_end, t_rings[-1][ia + 1])).material_index = mi_trough
    cut_body = P27E.finish_mesh(col_props, "P27_GiantCutaway_Body", bm, all_mats, loc=C.P_GIANT, smooth=False)
    SA.keyframe_visibility(cut_body, [(f_c0, f_c1)], total_frames=tf)

    # 4. 3 Wall-Anchored Flush Nose Compression Bands (ZERO floating > arcs!) + 12 Rear-Trough Choke Strands (100% bullet visible!)
    bows, chokes = [], []
    for bi in range(3):
        bm_bw = bmesh.new()
        x_b, y_st = -0.0018 - 0.0003 * bi, 0.0014 * bi
        pts = [
            Vector((x_b - 0.0006 * abs(2.0 * u - 1.0), 0.0003 + y_st - 0.0076 * (1.0 - max(0.0, math.cos(math.pi * (u - 0.5))) ** 1.35), 0.0270 * (u - 0.5)))
            for k in range(19) for u in (k / 18.0,)
        ]
        P27E.add_flat_ribbon_pts(bm_bw, pts, 0.0024, 0.00085, 0, closed=False)
        bw = P27E.finish_mesh(col_props, f"P27_NoseBow_{bi:02d}", bm_bw, [mats["bands"][(bi * 2) % nb]], loc=C.P_GIANT, smooth=True)
        for fr in sorted(set(range(f_c0, f_c1 + 1, 4)) | {f_c0, f_stop, f_c1}):
            bp = C.bullet_pos_at(float(fr))
            bw.location = Vector((0.0, bp[1] + 0.5 * C.BULLET_LEN, C.Z_LINE))
            bw.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(bw, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(bw, [(f_c0, f_c1)], total_frames=tf); bows.append(bw)

    for ci in range(12):
        bm_c, sz = bmesh.new(), (-1.0 if ci % 2 == 0 else 1.0)
        y_off, x_bk = -0.0068 + 0.00090 * ci, -0.0049 - 0.00025 * (ci % 4)
        # Strictly recessed at X <= -0.0020 (behind bullet's +X camera-facing half!) wrapping top/bottom shoulders & trough rear
        pts = [
            Vector((-0.0024, y_off - 0.0135, sz * 0.0128)), Vector((-0.0022, y_off - 0.0065, sz * 0.0078)),
            Vector((-0.0021, y_off - 0.0012, sz * 0.0050)), Vector((x_bk, y_off + 0.0004, sz * 0.0012)),
            Vector((x_bk, y_off - 0.0024, -sz * 0.0044)), Vector((-0.0024, y_off - 0.0110, -sz * 0.0125)),
        ]
        P27E.add_flat_ribbon_pts(bm_c, pts, rng.uniform(0.0016, 0.0022), 0.00058, 0, closed=False)
        ck = P27E.finish_mesh(col_props, f"P27_ChokeStrand_{ci:02d}", bm_c, [mats["bands"][ci % nb]], loc=C.bullet_pos_at(700.0), smooth=True)
        f_on = 672 + ci * 22
        for fr in sorted(set(range(f_on, f_c1 + 1, 4)) | {f_on, f_stop, f_c1}):
            bp = C.bullet_pos_at(float(fr))
            sc = 0.25 + 0.75 * SA.smoothstep(float(f_on), float(min(f_stop, f_on + 24)), float(fr))
            ck.location, ck.scale = Vector((0.0, bp[1], C.Z_LINE)), Vector((sc, sc, sc))
            ck.keyframe_insert("location", frame=fr); ck.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ck, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ck, [(f_on, f_c1)], total_frames=tf); chokes.append(ck)
    return {"cut_body": cut_body, "plugs": bridges, "frays": frays, "bows": bows, "chokes": chokes}
