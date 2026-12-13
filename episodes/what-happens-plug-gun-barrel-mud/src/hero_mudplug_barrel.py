"""hero_mudplug_barrel.py — Precision CNC Rifled Barrel, 4-Petal Banana-Peel Muzzle & .308 Internals (S2-30, <= 350 lines).

All parts live in `Root_Rifle_Pivot` local space (`x_local = x_world + 0.080`, `z_local = z_world - 1.060`).
Smooth >= 24x48 machined shells, 100% Cutaway Closure Law, glowing `barrel_hot_fracture` ONLY on sheared
longitudinal peel bevels (outer steel stays weathered `gunmetal_barrel`), and zero BVH overlaps.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import mudplug_contract as C
import studio_animation as SA

PIVOT_X = C.VISE_POS[0]  # -0.080
BARREL_SEGS = 48
PEEL_X0 = C.PEEL_ZONE_X[0] - PIVOT_X + 0.00003  # +0.36003 local (0.03mm flush micro-gap to main barrel)
PEEL_X1 = C.MUZZLE_X - PIVOT_X                  # +0.5000 local (world +0.4200)
PEEL_LEN = PEEL_X1 - PEEL_X0


def _link_obj(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any, bevel_w: float = 0.0) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list: me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh!
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"; col.objects.link(obj); obj.parent = parent
    if bevel_w > 0.0:
        mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method, mod.angle_limit, mod.use_clamp_overlap = float(bevel_w), 2, "ANGLE", math.radians(34.0), True
    return obj


def _barrel_outer_r(xw: float) -> float:
    """Heavy-to-tactical tapered .308 barrel outer radius (`30.0mm` breech -> `20.6mm` muzzle)."""
    if xw <= -0.068: return C.BARREL_BREECH_OD * 0.5
    if xw <= -0.032: return C.lerp(0.0150, 0.0128, C.smoothstep(-0.068, -0.032, xw))
    return C.lerp(0.0128, C.BARREL_MUZZLE_OD * 0.5, C.clamp((xw + 0.032) / (C.MUZZLE_X + 0.032), 0.0, 1.0))


def _build_arc_shell(
    col: Any, name: str, outer_pts: list[tuple[float, float]], inner_pts: list[tuple[float, float]],
    phi0: float, phi1: float, segs: int, mats: list[Any], parent: Any,
    side_mat_idx: int = 2, bevel_w: float = 0.00045,
) -> Any:
    """Watertight revolved CNC shell spanning `[phi0, phi1]` (`phi=0:+Z, pi/2:+Y, pi:-Z, 3pi/2:-Y`)."""
    bm, n_p, og, ig = bmesh.new(), len(outer_pts), [], []
    for k in range(segs + 1):
        phi = C.lerp(phi0, phi1, k / float(segs))
        sp, cp = math.sin(phi), math.cos(phi)
        og.append([bm.verts.new((x, r * sp, r * cp)) for x, r in outer_pts])
        ig.append([bm.verts.new((x, r * sp, r * cp)) for x, r in inner_pts])

    def _f(vs: list[Any], midx: int, sm: bool) -> None:
        try: f = bm.faces.new(vs); f.material_index, f.smooth = midx, sm
        except ValueError: pass

    for k in range(segs):
        for i in range(n_p - 1):
            _f([og[k][i], og[k][i + 1], og[k + 1][i + 1], og[k + 1][i]], 0, True)
            _f([ig[k][i + 1], ig[k][i], ig[k + 1][i], ig[k + 1][i + 1]], 1, True)
        _f([og[k][0], og[k + 1][0], ig[k + 1][0], ig[k][0]], 2, False)
        _f([og[k + 1][-1], og[k][-1], ig[k][-1], ig[k + 1][-1]], 2, False)
    for i in range(n_p - 1):
        _f([og[0][i + 1], og[0][i], ig[0][i], ig[0][i + 1]], side_mat_idx, False)
        _f([og[segs][i], og[segs][i + 1], ig[segs][i + 1], ig[segs][i]], side_mat_idx, False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return _link_obj(col, name, bm, mats, parent, bevel_w=bevel_w)


def _build_sealed_beat1_barrel(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """100% solid, seamless one-piece chamfered cylindrical barrel & target muzzle crown for Beat 1 (`1..222`)."""
    bm = bmesh.new()
    x_ws = (-0.140, -0.068, -0.032, 0.080, 0.250, 0.4178, 0.4200)
    r_out = [_barrel_outer_r(x) for x in x_ws[:-1]] + [_barrel_outer_r(0.420) - 0.0011]
    r_in = [0.00418, 0.00418, 0.00418, 0.00418, 0.00418, 0.00418, 0.00485]
    og, ig = [], []
    for k in range(BARREL_SEGS):
        phi = 2.0 * math.pi * k / float(BARREL_SEGS)
        sp, cp = math.sin(phi), math.cos(phi)
        og.append([bm.verts.new((xw - PIVOT_X, ro * sp, ro * cp)) for xw, ro in zip(x_ws, r_out)])
        ig.append([bm.verts.new((xw - PIVOT_X, ri * sp, ri * cp)) for xw, ri in zip(x_ws, r_in)])
    n_p = len(x_ws)
    for k in range(BARREL_SEGS):
        kn = (k + 1) % BARREL_SEGS
        for i in range(n_p - 1):
            f_o = bm.faces.new([og[k][i], og[k][i + 1], og[kn][i + 1], og[kn][i]]); f_o.material_index, f_o.smooth = 0, True
            f_i = bm.faces.new([ig[k][i + 1], ig[k][i], ig[kn][i], ig[kn][i + 1]]); f_i.material_index, f_i.smooth = 1, True
        f_r = bm.faces.new([og[k][0], og[kn][0], ig[kn][0], ig[k][0]]); f_r.material_index, f_r.smooth = 0, False
        f_c = bm.faces.new([og[kn][-1], og[k][-1], ig[k][-1], ig[kn][-1]]); f_c.material_index, f_c.smooth = 0, True
    ob = _link_obj(col, "Hero_Barrel_Sealed_Beat1_Tube", bm, [mats["gunmetal_barrel"], mats["rifled_bore_steel"]], parent, bevel_w=0.0)
    SA.keyframe_visibility(ob, ((1, C.EV["cutaway_open"] - 1),), total_frames=C.TOTAL_FRAMES)
    return ob


def _build_main_barrel_and_door(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Dark machined gunmetal receiver/chamber + seamless Beat 2/3A cutaway (zero vertical seam!) & split bulge/peel barrel."""
    sealed_b1 = _build_sealed_beat1_barrel(col, mats, parent)
    mat_set = [mats["gunmetal_barrel"], mats["rifled_bore_steel"], mats["cnc_cutaway_bevel"]]

    # 100% SEAMLESS full-length cutaway back for Beat 2 & 3A (f=223..895 -> ZERO vertical seam in 0330/0565/0775!)
    x_full = (-0.140, -0.100, -0.068, -0.056, -0.032, 0.060, 0.180, 0.300, 0.418, 0.420)
    r_full_in = (0.00630, 0.00630, 0.00615, 0.00440, 0.00418, 0.00418, 0.00418, 0.00418, 0.00418, 0.00485)
    seamless = _build_arc_shell(
        col, "Hero_Barrel_Cutaway_Seamless", [(xw - PIVOT_X, _barrel_outer_r(xw)) for xw in x_full],
        [(xw - PIVOT_X, ri) for xw, ri in zip(x_full, r_full_in)], 0.002, math.pi - 0.002, BARREL_SEGS, mat_set, parent, bevel_w=0.0,
    )
    SA.keyframe_visibility(seamless, ((C.EV["cutaway_open"], 895),), total_frames=C.TOTAL_FRAMES)

    # Split main barrel (X=-0.140..PEEL_ZONE_X[0]) active during bulge/peel/payoff (f=896..1590), flush seam (bevel_w=0.0)
    x_ws = (-0.140, -0.100, -0.068, -0.056, -0.032, 0.060, 0.175, C.PEEL_ZONE_X[0])
    r_ins = (0.00630, 0.00630, 0.00615, 0.00440, 0.00418, 0.00418, 0.00418, 0.00418)
    outer_b = [(xw - PIVOT_X, _barrel_outer_r(xw)) for xw in x_ws]
    inner_b = [(xw - PIVOT_X, ri) for xw, ri in zip(x_ws, r_ins)]
    back = _build_arc_shell(col, "Hero_Barrel_Main_Back", outer_b, inner_b, 0.002, math.pi - 0.002, BARREL_SEGS, mat_set, parent, bevel_w=0.0)
    door = _build_arc_shell(col, "Hero_Barrel_Cutaway_Door", outer_b, inner_b, math.pi + 0.002, 2.0 * math.pi - 0.002, BARREL_SEGS, mat_set, parent, bevel_w=0.0)
    SA.keyframe_visibility(back, ((896, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(door, ((1090, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    rx_ws = (-0.215, -0.180, -0.1405)
    recv_back = _build_arc_shell(col, "Hero_Receiver_Cutaway_Back", [(x - PIVOT_X, 0.0172) for x in rx_ws], [(x - PIVOT_X, 0.0086) for x in rx_ws], 0.002, math.pi - 0.002, 32, mat_set, parent, bevel_w=0.00025)
    bx_ws = (-0.195, -0.168, -0.158, -0.146, -0.1415, -0.1394)
    bo_rs = (0.0076, 0.0076, 0.0084, 0.0084, 0.0075, 0.0074)
    bi_rs = (0.0022, 0.0022, 0.0022, 0.0020, 0.0014, 0.0059)
    bolt_cut = _build_arc_shell(
        col, "Hero_Receiver_Bolt_Cutaway", [(x - PIVOT_X, r) for x, r in zip(bx_ws, bo_rs)], [(x - PIVOT_X, r) for x, r in zip(bx_ws, bi_rs)],
        0.03, math.pi - 0.03, 28, [mats["cnc_cutaway_bevel"], mats["gunmetal_barrel"], mats["cnc_cutaway_bevel"]], parent, bevel_w=0.00018,
    )
    SA.keyframe_visibility(recv_back, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(bolt_cut, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    bm_c, segs_c = bmesh.new(), 28
    cx0, cx1, r_lo, r_hi = -0.138 - PIVOT_X, -0.070 - PIVOT_X, 0.00612, 0.00622
    g_lo, g_hi = [], []
    for k in range(segs_c + 1):
        phi = C.lerp(0.06, math.pi - 0.06, k / float(segs_c))
        sp, cp = math.sin(phi), math.cos(phi)
        g_lo.append((bm_c.verts.new((cx0, r_lo * sp, r_lo * cp)), bm_c.verts.new((cx1, r_lo * sp, r_lo * cp))))
        g_hi.append((bm_c.verts.new((cx0, r_hi * sp, r_hi * cp)), bm_c.verts.new((cx1, r_hi * sp, r_hi * cp))))
    for k in range(segs_c):
        bm_c.faces.new([g_lo[k][1], g_lo[k][0], g_lo[k + 1][0], g_lo[k + 1][1]]).smooth = True
        bm_c.faces.new([g_hi[k][0], g_hi[k][1], g_hi[k + 1][1], g_hi[k + 1][0]]).smooth = True
    liner = _link_obj(col, "Hero_Chamber_Carbon_Liner", bm_c, [mats["blackened_chamber"]], parent)
    SA.keyframe_visibility(liner, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    bm_r, x0_r, x1_r, steps = bmesh.new(), -0.052 - PIVOT_X, 0.276 - PIVOT_X, 36
    r_base, r_tip, w = 0.00414, 0.00398, 0.14
    for li in range(6):
        base_ang = (2.0 * math.pi * li) / 6.0
        for s in range(steps):
            xa, xb = C.lerp(x0_r, x1_r, s / steps), C.lerp(x0_r, x1_r, (s + 1) / steps)
            aa, ab = base_ang + (xa - x0_r) * (2.0 * math.pi / 0.254), base_ang + (xb - x0_r) * (2.0 * math.pi / 0.254)
            if math.sin(0.5 * (aa + ab)) < 0.08: continue
            pts = ((xa, r_base * math.sin(aa - w), r_base * math.cos(aa - w)), (xa, r_tip * math.sin(aa), r_tip * math.cos(aa)),
                   (xa, r_base * math.sin(aa + w), r_base * math.cos(aa + w)), (xb, r_base * math.sin(ab - w), r_base * math.cos(ab - w)),
                   (xb, r_tip * math.sin(ab), r_tip * math.cos(ab)), (xb, r_base * math.sin(ab + w), r_base * math.cos(ab + w)))
            vs = [bm_r.verts.new(p) for p in pts]
            for quad in ((vs[0], vs[3], vs[4], vs[1]), (vs[1], vs[4], vs[5], vs[2])):
                try: bm_r.faces.new(quad).smooth = False
                except ValueError: pass
    rifling = _link_obj(col, "Hero_Barrel_Rifling_Lands", bm_r, [mats["rifled_bore_steel"]], parent)
    SA.keyframe_visibility(rifling, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)
    return {"sealed_b1": sealed_b1, "seamless": seamless, "back": back, "door": door, "recv_back": recv_back, "bolt_cut": bolt_cut, "liner": liner, "rifling": rifling}


def _deform_petal_curl(co: Vector, bisector_phi: float, petal_idx: int, bulge_amt: float, peel_amt: float) -> Vector:
    """Radial hoop-stress bulge (`f=960`) + genuine thick (~6mm) curved C-channel torn banana-peel steel petals (`1258/1385`)."""
    s = max(0.0, co.x - PEEL_X0)
    u = C.clamp(s / max(1e-6, PEEL_LEN), 0.0, 1.0)
    ny, nz = math.sin(bisector_phi), math.cos(bisector_phi)
    ty, tz = math.cos(bisector_phi), -math.sin(bisector_phi)
    r_polar = math.hypot(co.y, co.z)
    t_along = co.y * ty + co.z * tz

    if bulge_amt > 1e-5:
        bell = math.exp(-(((u - 0.48) / 0.25) ** 2))
        dr = 0.0088 * bulge_amt * bell * C.smoothstep(0.04, 0.24, u) * (1.0 - 0.55 * C.smoothstep(0.84, 1.0, u))
        ur_y, ur_z = (co.y / max(1e-6, r_polar)), (co.z / max(1e-6, r_polar))
        return Vector((co.x, co.y + ur_y * dr, co.z + ur_z * dr))

    if peel_amt > 1e-5:
        # Preserve FULL 6mm polar wall thickness across entire curved C-channel strip (32-step smooth curl!)
        r_mid = 0.00725
        curl_table = (116.0, 146.0, 128.0, 152.0)
        pow_table = (1.20, 1.34, 1.25, 1.18)
        twist_table = (0.0062, -0.0052, 0.0048, -0.0066)
        radial_off = (r_polar - r_mid) * (1.0 + 0.14 * C.smoothstep(0.15, 0.85, u) * peel_amt)
        arc_sag = -0.0016 * ((t_along / 0.0075) ** 2) * (1.0 - 0.35 * u)
        max_theta = math.radians(curl_table[petal_idx % 4]) * peel_amt
        cpow, n_sub, ds = pow_table[petal_idx % 4], 48, s / 48.0
        cx, cr, th = PEEL_X0, r_mid, 0.0
        for j in range(n_sub):
            uj = ((j + 0.5) / n_sub) * u
            th = max_theta * (uj ** cpow)
            cx += ds * math.cos(th); cr += ds * math.sin(th)
        nx_loc, nr_loc = -math.sin(th), math.cos(th)
        edge_w = C.smoothstep(0.0026, 0.0058, abs(t_along)) * C.smoothstep(0.30, 0.88, u) * peel_amt
        tip_u = C.smoothstep(0.74, 1.0, u) * peel_amt
        tip_jag = (0.0046 * math.sin(t_along * 460.0 + petal_idx * 2.3) + 0.0024 * math.cos(t_along * 910.0 - petal_idx * 1.4) + 0.0014 * math.sin(t_along * 1580.0 + petal_idx * 3.7)) * tip_u
        serr = (0.00055 * math.sin(u * 22.0 + bisector_phi * 3.1) + 0.00032 * math.cos(u * 46.0 - bisector_phi * 2.0)) * edge_w
        twist = twist_table[petal_idx % 4] * (u ** 1.65) * peel_amt
        r_eff = radial_off + arc_sag + 0.0014 * math.sin(t_along * 340.0 + petal_idx) * tip_u
        fx = cx + nx_loc * r_eff + (serr + tip_jag) * math.cos(th)
        fr = cr + nr_loc * r_eff + 0.0110 * (u ** 1.25) * peel_amt + (serr + tip_jag) * math.sin(th)
        flared_t = t_along * (1.0 + 0.26 * (u ** 1.45) * peel_amt) + twist + serr * 0.40
        return Vector((fx, ny * fr + ty * flared_t, nz * fr + tz * flared_t))
    return co.copy()


def _build_banana_peel_petals(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build 4 high-res (72-ring) smoothly curved asymmetric torn ordnance steel petals (`X=0.28003..0.4200`)."""
    n_ax = 72
    x_ws = [C.lerp(C.PEEL_ZONE_X[0] + 0.00003, C.MUZZLE_X, i / float(n_ax)) for i in range(n_ax + 1)]
    outer_p = [(xw - PIVOT_X, _barrel_outer_r(xw)) for xw in x_ws]
    inner_p = [(xw - PIVOT_X, 0.00418 + (0.00065 if i == n_ax else 0.0)) for i, xw in enumerate(x_ws)]
    mat_back = [mats["peel_steel_charred"], mats["rifled_bore_steel"], mats["barrel_heat_stress"], mats["barrel_hot_fracture"]]
    mat_front = [mats["peel_steel_charred"], mats["rifled_bore_steel"], mats["cnc_cutaway_bevel"], mats["barrel_hot_fracture"]]

    quads = ((0.50, 89.50, False), (90.50, 179.50, False), (180.50, 269.50, True), (270.50, 359.50, True))
    petals: list[Any] = []
    f_col, f_pel = C.EV["headon_gas_collision"], C.EV["banana_peel_rupture"]
    kf_frames = sorted(set([1, 896, f_col, 960, 1089, 1090, C.EV["steel_bulge_groan"], f_pel - 1, f_pel, 1258, C.TOTAL_FRAMES] + list(range(f_col - 10, f_pel + 74, 4))))

    for idx, (d0, d1, is_front) in enumerate(quads, start=1):
        p0, p1 = math.radians(d0), math.radians(d1)
        bisector = 0.5 * (p0 + p1)
        obj = _build_arc_shell(
            col, f"Hero_Peel_Petal_{idx:02d}", outer_p, inner_p, p0, p1, 24,
            mat_front if is_front else mat_back, parent,
            side_mat_idx=2 if (not is_front) else 3, bevel_w=0.0,
        )
        # Smooth longitudinal curvature across ALL outer/inner/side faces; EdgeSplit(48deg) preserves crisp sheared rims!
        for poly in obj.data.polygons:
            c = poly.center
            is_end_cap = (c.x < PEEL_X0 + 0.0012) or (c.x > PEEL_X1 - 0.0012)
            poly.use_smooth = not is_end_cap
            if (not is_front) and poly.material_index == 2 and (c.y > 0.0022 and abs(c.z) < 0.0028):
                poly.material_index = 3
            elif c.x > PEEL_X1 - 0.0022 and poly.material_index == 2:
                poly.material_index = 3
        es = obj.modifiers.new("Crisp_Sheared_Rims", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle, es.use_edge_sharp = True, math.radians(48.0), False
        obj.shape_key_add(name="Basis", from_mix=False)
        sk_bulge, sk_peel = obj.shape_key_add(name="Bulge", from_mix=False), obj.shape_key_add(name="Peel_Curl", from_mix=False)
        for vi, v in enumerate(obj.data.vertices):
            sk_bulge.data[vi].co = _deform_petal_curl(v.co, bisector, idx - 1, bulge_amt=1.0, peel_amt=0.0)
            sk_peel.data[vi].co = _deform_petal_curl(v.co, bisector, idx - 1, bulge_amt=0.0, peel_amt=1.0)
        for fi in kf_frames:
            bs = C.ballistic_state(float(fi))
            sk_bulge.value = C.clamp(bs["muzzle_bulge"] * (1.0 - C.smoothstep(float(f_pel), float(f_pel) + 10.0, float(fi))), 0.0, 1.0)
            sk_peel.value = C.clamp(bs["peel_progress"], 0.0, 1.0)
            sk_bulge.keyframe_insert("value", frame=fi); sk_peel.keyframe_insert("value", frame=fi)
        SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER")
        vis_spans = ((1090, C.TOTAL_FRAMES),) if is_front else ((896, C.TOTAL_FRAMES),)
        SA.keyframe_visibility(obj, vis_spans, total_frames=C.TOTAL_FRAMES)
        petals.append(obj)
    return petals


def _build_cartridge_bullet_and_powder(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Sectioned gleaming .308 brass casing, primer cup, firing pin + spring, extruded charcoal powder pellets & bullet."""
    x_c = (-0.1385, -0.1370, -0.1352, -0.1335, -0.1310, -0.1025, -0.0950, -0.0865)
    ro_c = (0.00595, 0.00595, 0.00515, 0.00592, 0.00590, 0.00568, 0.00445, 0.00435)
    ri_c = (0.00240, 0.00240, 0.00140, 0.00140, 0.00475, 0.00472, 0.00395, 0.00392)
    brass_case = _build_arc_shell(
        col, "Hero_Cartridge308_CutawayCase", [(xw - PIVOT_X, r) for xw, r in zip(x_c, ro_c)],
        [(xw - PIVOT_X, r) for xw, r in zip(x_c, ri_c)], 0.02, math.pi - 0.02, 32,
        [mats["brass_cartridge_308"]] * 3, parent, bevel_w=0.00018,
    )
    SA.keyframe_visibility(brass_case, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    bm_pr = bmesh.new()
    bmesh.ops.create_cone(bm_pr, cap_ends=True, cap_tris=False, segments=24, radius1=0.00235, radius2=0.00235, depth=0.0036)
    for v in bm_pr.verts: v.co = Vector((v.co.z, v.co.x, v.co.y))
    primer = _link_obj(col, "Hero_Cartridge308_Primer", bm_pr, [mats["copper_bullet_308"]], parent)
    primer.location = Vector((-0.1368 - PIVOT_X, 0.0, 0.0))
    SA.keyframe_visibility(primer, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    bm_fp = bmesh.new()
    bmesh.ops.create_cone(bm_fp, cap_ends=True, cap_tris=False, segments=24, radius1=0.00155, radius2=0.00075, depth=0.038)
    for v in bm_fp.verts: v.co = Vector((v.co.z, v.co.x, v.co.y))
    for k in range(6):
        xc = -0.017 + k * 0.0044
        r_ring = bmesh.ops.create_cone(bm_fp, cap_ends=True, cap_tris=False, segments=18, radius1=0.0027, radius2=0.0027, depth=0.0014)["verts"]
        for v in r_ring: v.co = Vector((v.co.z + xc, v.co.x, v.co.y))
    pin = _link_obj(col, "Hero_Firing_Pin", bm_fp, [mats["cnc_cutaway_bevel"]], parent)
    f_tr = C.EV["trigger_pull_fire"]
    for fi, xw in ((1, -0.162), (f_tr - 2, -0.162), (f_tr + 2, -0.1572), (f_tr + 14, -0.1585), (C.TOTAL_FRAMES, -0.1585)):
        pin.location = Vector((xw - PIVOT_X, 0.0, 0.0)); pin.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(pin, interp="BEZIER")
    SA.keyframe_visibility(pin, ((C.EV["cutaway_open"], 1089),), total_frames=C.TOTAL_FRAMES)

    # 84 crisp dark charcoal extruded cylindrical gunpowder pellets strictly inside sectioned brass casing (`0330`)
    bm_pw = bmesh.new()
    for gi in range(84):
        u = gi / 83.0
        gx = C.lerp(-0.0165, 0.0160, u)
        ang = gi * 2.39996
        gr = 0.0006 + 0.0027 * (((gi * 7) % 11) / 10.0)
        py, pz = abs(math.sin(ang)) * gr, math.cos(ang) * gr * 0.92
        pr, pl = 0.00058 + 0.00014 * (gi % 3), 0.00175 + 0.00050 * ((gi * 3) % 4) / 3.0
        ret = bmesh.ops.create_cone(bm_pw, cap_ends=True, cap_tris=False, segments=8, radius1=pr, radius2=pr, depth=pl)
        ca, sa = math.cos(gi * 1.7), math.sin(gi * 1.7)
        for v in ret["verts"]:
            rx, rz = v.co.x * ca - v.co.z * sa, v.co.x * sa + v.co.z * ca
            v.co = Vector((rx + gx, v.co.y + py, rz + pz))
    powder = _link_obj(col, "Hero_Smokeless_Powder_Bed", bm_pw, [mats["powder_grains"]], parent)
    powder.location = Vector((-0.114 - PIVOT_X, 0.0, 0.0))
    SA.keyframe_visibility(powder, ((C.EV["cutaway_open"], C.EV["powder_blast_60k"] + 110),), total_frames=C.TOTAL_FRAMES)

    # Sculpted copper-jacketed .308 spitzer bullet (flies off-screen +0.85m by f=1295 and hides after f=1300!)
    bm_b, rings = bmesh.new(), []
    for px, pr in ((-0.0150, 0.00315), (-0.0125, 0.00382), (-0.0030, 0.00384), (0.0040, 0.00335), (0.0095, 0.00225), (0.0135, 0.00095), (0.0152, 0.00018)):
        rings.append([bm_b.verts.new((px, pr * math.sin(2.0 * math.pi * k / 32), pr * math.cos(2.0 * math.pi * k / 32))) for k in range(32)])
    for i in range(len(rings) - 1):
        for k in range(32):
            kn = (k + 1) % 32
            bm_b.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]]).smooth = True
    bm_b.faces.new(list(reversed(rings[0]))).smooth = False
    bm_b.faces.new(rings[-1]).smooth = False
    bullet = _link_obj(col, "Hero_Bullet_308", bm_b, [mats["copper_bullet_308"]], parent)

    f_pel = C.EV["banana_peel_rupture"]
    b_frames = sorted(set([1, C.EV["powder_blast_60k"] - 1, C.EV["mud_plug_impact"], f_pel, 1258, 1278, 1295, 1300, C.TOTAL_FRAMES]
                          + list(range(C.EV["powder_blast_60k"], C.EV["mud_plug_impact"] + 6, 4)) + list(range(f_pel, 1296, 6))))
    for fi in b_frames:
        bs = C.ballistic_state(float(fi))
        exit_u = C.smoothstep(float(f_pel), 1295.0, float(fi))
        xw = min(bs["bullet_x"], C.MUD_PLUG_X[0] - 0.0162) + 0.85 * exit_u
        bullet.location = Vector((xw - PIVOT_X, 0.0, 0.018 * exit_u))
        bullet.rotation_euler = (max(0.0, (xw - (-0.088)) / 0.254) * 2.0 * math.pi, -0.35 * exit_u, 0.22 * exit_u)
        bullet.keyframe_insert("location", frame=fi); bullet.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(bullet, interp="BEZIER")
    SA.keyframe_visibility(bullet, ((C.EV["cutaway_open"], 1300),), total_frames=C.TOTAL_FRAMES)
    return {"case": brass_case, "primer": primer, "firing_pin": pin, "powder": powder, "bullet": bullet}


def build_barrel_and_ballistics(col: Any, mats: dict[str, Any], pivot_root: Any) -> dict[str, Any]:
    """Assemble seamless Beat 1 tube, CNC rifled barrel, 4 asymmetric banana-peel petals & .308 internals."""
    return {
        "main": _build_main_barrel_and_door(col, mats, pivot_root),
        "petals": _build_banana_peel_petals(col, mats, pivot_root),
        "ballistics": _build_cartridge_bullet_and_powder(col, mats, pivot_root),
    }
