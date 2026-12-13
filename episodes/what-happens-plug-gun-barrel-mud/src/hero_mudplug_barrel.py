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
PEEL_X0 = C.PEEL_ZONE_X[0] - PIVOT_X + 0.00008  # +0.33008 local (0.08mm seamless gap to main barrel)
PEEL_X1 = C.MUZZLE_X - PIVOT_X                  # +0.5000 local (world +0.4200)
PEEL_LEN = PEEL_X1 - PEEL_X0


def _link_obj(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any, bevel_w: float = 0.0) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh!
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    col.objects.link(obj)
    obj.parent = parent
    if bevel_w > 0.0:
        mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
        mod.width, mod.segments = float(bevel_w), 2
        mod.limit_method, mod.angle_limit, mod.use_clamp_overlap = "ANGLE", math.radians(34.0), True
    return obj


def _barrel_outer_r(xw: float) -> float:
    """Realistic heavy-to-sporter tapered .308 barrel outer radius (`30.0mm` breech -> `17.5mm` muzzle)."""
    if xw <= -0.068:
        return C.BARREL_BREECH_OD * 0.5  # 0.0150 m
    if xw <= -0.032:
        u = C.smoothstep(-0.068, -0.032, xw)
        return C.lerp(0.0150, 0.0124, u)
    u = C.clamp((xw - (-0.032)) / (C.MUZZLE_X - (-0.032)), 0.0, 1.0)
    return C.lerp(0.0124, C.BARREL_MUZZLE_OD * 0.5, u)  # tapers smoothly down to 0.00875 m


def _build_arc_shell(
    col: Any, name: str, outer_pts: list[tuple[float, float]], inner_pts: list[tuple[float, float]],
    phi0: float, phi1: float, segs: int, mats: list[Any], parent: Any,
    side_mat_idx: int = 2, bevel_w: float = 0.00045,
) -> Any:
    """Watertight revolved CNC shell spanning `[phi0, phi1]` (`phi=0:+Z, pi/2:+Y, pi:-Z, 3pi/2:-Y`)."""
    bm = bmesh.new()
    n_p = len(outer_pts)
    og: list[list[Any]] = []
    ig: list[list[Any]] = []
    for k in range(segs + 1):
        phi = C.lerp(phi0, phi1, k / float(segs))
        sp, cp = math.sin(phi), math.cos(phi)
        og.append([bm.verts.new((x, r * sp, r * cp)) for x, r in outer_pts])
        ig.append([bm.verts.new((x, r * sp, r * cp)) for x, r in inner_pts])

    def _f(vs: list[Any], midx: int, sm: bool) -> None:
        try:
            f = bm.faces.new(vs)
            f.material_index, f.smooth = midx, sm
        except ValueError:
            pass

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


def _build_main_barrel_and_door(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Chamber + tapered rifled barrel (`X=-0.140..+0.250`): permanent `+Y` shell + flush matched `-Y` door."""
    x_ws = (-0.140, -0.100, -0.068, -0.056, -0.032, 0.040, 0.145, 0.250)
    r_ins = (0.00630, 0.00630, 0.00615, 0.00440, 0.00418, 0.00418, 0.00418, 0.00418)
    outer_b = [(xw - PIVOT_X, _barrel_outer_r(xw)) for xw in x_ws]
    inner_b = [(xw - PIVOT_X, ri) for xw, ri in zip(x_ws, r_ins)]
    mat_set = [mats["gunmetal_barrel"], mats["rifled_bore_steel"], mats["cnc_cutaway_bevel"]]

    # Exact matched outer radii & 0.002 rad angular clearance (seamless intact barrel before cutaway, 0 BVH!)
    back = _build_arc_shell(col, "Hero_Barrel_Main_Back", outer_b, inner_b, 0.002, math.pi - 0.002, BARREL_SEGS, mat_set, parent)
    door = _build_arc_shell(col, "Hero_Barrel_Cutaway_Door", outer_b, inner_b, math.pi + 0.002, 2.0 * math.pi - 0.002, BARREL_SEGS, mat_set, parent)
    SA.keyframe_visibility(door, ((1, C.EV["cutaway_open"] - 1), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    # Dark matte chamber carbon liner (+Y side, strictly clear of chamber wall & brass case)
    bm_c = bmesh.new()
    segs_c = 28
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

    # Crisp 6-groove 1:10 RH helical rifling lands along +Y bore (strictly clear of bullet R=0.00385)
    bm_r = bmesh.new()
    x0_r, x1_r, steps = -0.052 - PIVOT_X, 0.246 - PIVOT_X, 36
    r_base, r_tip = 0.00414, 0.00398
    for li in range(6):
        base_ang = (2.0 * math.pi * li) / 6.0
        for s in range(steps):
            xa, xb = C.lerp(x0_r, x1_r, s / steps), C.lerp(x0_r, x1_r, (s + 1) / steps)
            aa = base_ang + (xa - x0_r) * (2.0 * math.pi / 0.254)
            ab = base_ang + (xb - x0_r) * (2.0 * math.pi / 0.254)
            if math.sin(0.5 * (aa + ab)) < 0.08:
                continue  # keep only +Y visible half-bore lands
            w = 0.14
            pts = (
                (xa, r_base * math.sin(aa - w), r_base * math.cos(aa - w)),
                (xa, r_tip * math.sin(aa), r_tip * math.cos(aa)),
                (xa, r_base * math.sin(aa + w), r_base * math.cos(aa + w)),
                (xb, r_base * math.sin(ab - w), r_base * math.cos(ab - w)),
                (xb, r_tip * math.sin(ab), r_tip * math.cos(ab)),
                (xb, r_base * math.sin(ab + w), r_base * math.cos(ab + w)),
            )
            vs = [bm_r.verts.new(p) for p in pts]
            for quad in ((vs[0], vs[3], vs[4], vs[1]), (vs[1], vs[4], vs[5], vs[2])):
                try:
                    bm_r.faces.new(quad).smooth = False
                except ValueError:
                    pass
    rifling = _link_obj(col, "Hero_Barrel_Rifling_Lands", bm_r, [mats["rifled_bore_steel"]], parent)
    return {"back": back, "door": door, "liner": liner, "rifling": rifling}


def _deform_petal_curl(co: Vector, bisector_phi: float, bulge_amt: float, peel_amt: float) -> Vector:
    """Analytical hoop-stress bulge + bold, meaty ragged 150-deg outward banana-peel steel curl."""
    s = max(0.0, co.x - PEEL_X0)
    u = C.clamp(s / max(1e-6, PEEL_LEN), 0.0, 1.0)
    ny, nz = math.sin(bisector_phi), math.cos(bisector_phi)
    ty, tz = math.cos(bisector_phi), -math.sin(bisector_phi)
    r_along = co.y * ny + co.z * nz
    t_along = co.y * ty + co.z * tz

    if bulge_amt > 1e-5:
        bell = math.exp(-(((u - 0.50) / 0.29) ** 2))
        dr = 0.0068 * bulge_amt * bell * C.smoothstep(0.03, 0.22, u)
        return Vector((co.x, co.y + ny * dr, co.z + nz * dr))

    if peel_amt > 1e-5:
        r_mid = 0.0068
        # Meaty forged steel wall thickness in peeled silhouette (1.28x wall swell along curled strips!)
        radial_off = (r_along - r_mid) * (1.0 + 0.28 * C.smoothstep(0.12, 0.70, u) * peel_amt)
        asym = 1.0 + 0.075 * math.sin(bisector_phi * 2.3 + 0.7)
        max_theta = math.radians(152.0 * asym) * peel_amt
        n_sub = 14
        ds = s / n_sub
        cx, cr = PEEL_X0, r_mid
        th = 0.0
        for j in range(n_sub):
            uj = ((j + 0.5) / n_sub) * u
            th = max_theta * (uj ** 1.26)
            cx += ds * math.cos(th)
            cr += ds * math.sin(th)
        nx_loc, nr_loc = -math.sin(th), math.cos(th)
        edge_w = C.smoothstep(0.0022, 0.0052, abs(t_along)) * C.smoothstep(0.20, 0.85, u) * peel_amt
        serr = (0.00145 * math.sin(u * 34.0 + bisector_phi * 3.1) + 0.00065 * math.cos(u * 61.0 - bisector_phi * 2.0)) * edge_w
        twist = 0.0044 * math.sin(bisector_phi * 3.0 + 0.4) * (u ** 1.8) * peel_amt
        fx = cx + nx_loc * radial_off + serr * math.cos(th)
        fr = cr + nr_loc * radial_off + 0.0115 * (u ** 1.35) * peel_amt + serr * 0.45 * math.sin(th)
        flared_t = t_along * (1.0 + 0.24 * (u ** 2.0) * peel_amt) + twist + serr * 0.35
        return Vector((fx, ny * fr + ty * flared_t, nz * fr + tz * flared_t))
    return co.copy()


def _build_banana_peel_petals(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build 4 meaty forged steel muzzle petals (`X=0.25008..0.4200`) with Bulge & Peel_Curl shape keys.

    Outer steel = charred `peel_steel_charred`, inner bore = `rifled_bore_steel`, torn bevels = `barrel_hot_fracture`!
    """
    n_ax = 26
    x_ws = [C.lerp(C.PEEL_ZONE_X[0] + 0.00008, C.MUZZLE_X, i / float(n_ax)) for i in range(n_ax + 1)]
    outer_p = [(xw - PIVOT_X, _barrel_outer_r(xw)) for xw in x_ws]
    inner_p = [(xw - PIVOT_X, 0.00418 + (0.00065 if i == n_ax else 0.0)) for i, xw in enumerate(x_ws)]
    mat_list = [mats["peel_steel_charred"], mats["rifled_bore_steel"], mats["cnc_cutaway_bevel"], mats["barrel_hot_fracture"]]

    # 4 symmetric quadrants with tight 0.35-deg fracture seam gaps (seamless intact pre-rupture, 0 BVH overlap!)
    quads = ((0.35, 89.65, False), (90.35, 179.65, False), (180.35, 269.65, True), (270.35, 359.65, True))
    petals: list[Any] = []
    kf_frames = sorted(set(
        [1, C.EV["steel_bulge_groan"] - 2, C.EV["banana_peel_rupture"] - 1, C.EV["banana_peel_rupture"], C.TOTAL_FRAMES]
        + list(range(C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"] + 74, 3))
    ))

    for idx, (d0, d1, is_front) in enumerate(quads, start=1):
        p0, p1 = math.radians(d0), math.radians(d1)
        bisector = 0.5 * (p0 + p1)
        obj = _build_arc_shell(
            col, f"Hero_Peel_Petal_{idx:02d}", outer_p, inner_p, p0, p1, 14, mat_list, parent,
            side_mat_idx=3, bevel_w=0.00042,
        )
        obj.shape_key_add(name="Basis", from_mix=False)
        sk_bulge = obj.shape_key_add(name="Bulge", from_mix=False)
        sk_peel = obj.shape_key_add(name="Peel_Curl", from_mix=False)
        for vi, v in enumerate(obj.data.vertices):
            sk_bulge.data[vi].co = _deform_petal_curl(v.co, bisector, bulge_amt=1.0, peel_amt=0.0)
            sk_peel.data[vi].co = _deform_petal_curl(v.co, bisector, bulge_amt=0.0, peel_amt=1.0)

        for fi in kf_frames:
            bs = C.ballistic_state(float(fi))
            b_val = bs["muzzle_bulge"] * (1.0 - C.smoothstep(float(C.EV["banana_peel_rupture"]), float(C.EV["banana_peel_rupture"]) + 10.0, float(fi)))
            sk_bulge.value = C.clamp(b_val, 0.0, 1.0)
            sk_peel.value = C.clamp(bs["peel_progress"], 0.0, 1.0)
            sk_bulge.keyframe_insert("value", frame=fi)
            sk_peel.keyframe_insert("value", frame=fi)
        SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER")

        if is_front:
            SA.keyframe_visibility(obj, ((1, C.EV["cutaway_open"] - 1), (1090, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
        petals.append(obj)
    return petals


def _build_cartridge_bullet_and_powder(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Sectioned .308 brass casing, primer, firing pin, smokeless powder grains & spinning copper bullet."""
    # 1. Sectioned .308 Winchester brass case (+Y half visible inside cutaway, X = -0.138..-0.087)
    x_c = (-0.138, -0.136, -0.102, -0.095, -0.087)
    ro_c = (0.00595, 0.00595, 0.00570, 0.00445, 0.00435)
    ri_c = (0.00200, 0.00490, 0.00485, 0.00395, 0.00392)
    case_o = [(xw - PIVOT_X, r) for xw, r in zip(x_c, ro_c)]
    case_i = [(xw - PIVOT_X, r) for xw, r in zip(x_c, ri_c)]
    brass_case = _build_arc_shell(
        col, "Hero_Cartridge308_CutawayCase", case_o, case_i, 0.04, math.pi - 0.04, 28,
        [mats["brass_cartridge_308"], mats["brass_cartridge_308"], mats["cnc_cutaway_bevel"]], parent, bevel_w=0.00018,
    )

    # 2. Firing pin (snaps forward +2.2mm into primer at EV["trigger_pull_fire"] = 243)
    bm_fp = bmesh.new()
    bmesh.ops.create_cone(bm_fp, cap_ends=True, cap_tris=False, segments=24, radius1=0.0014, radius2=0.0009, depth=0.022)
    for v in bm_fp.verts:
        v.co = Vector((v.co.z, v.co.x, v.co.y))
    pin = _link_obj(col, "Hero_Firing_Pin", bm_fp, [mats["cnc_cutaway_bevel"]], parent)
    f_tr = C.EV["trigger_pull_fire"]
    for fi, xw in ((1, -0.153), (f_tr - 2, -0.153), (f_tr + 2, -0.1495), (f_tr + 14, -0.151), (C.TOTAL_FRAMES, -0.151)):
        pin.location = Vector((xw - PIVOT_X, 0.0, 0.0))
        pin.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(pin, interp="BEZIER")

    # 3. Smokeless powder bed inside brass case (ignites amber on trigger pull, clears as 60k PSI gas expands)
    bm_pw = bmesh.new()
    bmesh.ops.create_icosphere(bm_pw, subdivisions=3, radius=1.0)
    for v in bm_pw.verts:
        rip = 1.0 + 0.08 * math.sin(v.co.x * 11.0 + v.co.z * 9.0)
        v.co = Vector((v.co.x * 0.0155, abs(v.co.y) * 0.0042 * rip + 0.0002, v.co.z * 0.0042 * rip))
    powder = _link_obj(col, "Hero_Smokeless_Powder_Bed", bm_pw, [mats["powder_grains"]], parent)
    powder.location = Vector((-0.118 - PIVOT_X, 0.0, 0.0))
    SA.keyframe_visibility(powder, ((1, C.EV["powder_blast_60k"] + 38),), total_frames=C.TOTAL_FRAMES)

    # 4. Sculpted copper-jacketed .308 spitzer bullet (flies off-screen +0.85m by f=1295 and hides after f=1300!)
    bm_b = bmesh.new()
    prof = (
        (-0.0150, 0.00315), (-0.0125, 0.00382), (-0.0030, 0.00384),
        ( 0.0040, 0.00335), ( 0.0095, 0.00225), ( 0.0135, 0.00095), (0.0152, 0.00018),
    )
    rings = []
    for px, pr in prof:
        rings.append([bm_b.verts.new((px, pr * math.sin(2.0 * math.pi * k / 32), pr * math.cos(2.0 * math.pi * k / 32))) for k in range(32)])
    for i in range(len(rings) - 1):
        for k in range(32):
            kn = (k + 1) % 32
            bm_b.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]]).smooth = True
    bm_b.faces.new(list(reversed(rings[0]))).smooth = False
    bm_b.faces.new(rings[-1]).smooth = False
    bullet = _link_obj(col, "Hero_Bullet_308", bm_b, [mats["copper_bullet_308"]], parent)

    f_pel = C.EV["banana_peel_rupture"]
    b_frames = sorted(set(
        [1, C.EV["powder_blast_60k"] - 1, C.EV["mud_plug_impact"], f_pel, 1258, 1278, 1295, 1300, C.TOTAL_FRAMES]
        + list(range(C.EV["powder_blast_60k"], C.EV["mud_plug_impact"] + 6, 4))
        + list(range(f_pel, 1296, 6))
    ))
    for fi in b_frames:
        bs = C.ballistic_state(float(fi))
        exit_u = C.smoothstep(float(f_pel), 1295.0, float(fi))
        xw = min(bs["bullet_x"], C.MUD_PLUG_X[0] - 0.0162) + 0.85 * exit_u
        bullet.location = Vector((xw - PIVOT_X, 0.0, 0.018 * exit_u))
        spin = max(0.0, (xw - (-0.088)) / 0.254) * 2.0 * math.pi
        bullet.rotation_euler = (spin, -0.35 * exit_u, 0.22 * exit_u)
        bullet.keyframe_insert("location", frame=fi)
        bullet.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(bullet, interp="BEZIER")
    SA.keyframe_visibility(bullet, ((1, 1300),), total_frames=C.TOTAL_FRAMES)
    return {"case": brass_case, "firing_pin": pin, "powder": powder, "bullet": bullet}


def build_barrel_and_ballistics(col: Any, mats: dict[str, Any], pivot_root: Any) -> dict[str, Any]:
    """Assemble CNC tapered rifled barrel, sealable cutaway cover, 4 banana-peel petals & .308 internals."""
    main = _build_main_barrel_and_door(col, mats, pivot_root)
    petals = _build_banana_peel_petals(col, mats, pivot_root)
    ballistics = _build_cartridge_bullet_and_powder(col, mats, pivot_root)
    return {"main": main, "petals": petals, "ballistics": ballistics}
