"""hero_tracer.py — 64-Seg Cutaway M17 .50 BMG Tracer, Smokeless Powder, CNC Fluted Barrel & Seated Picatinny Rail (<= 345 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import studio_animation as SA
import tracer_contract as C

_CUT_MIN_DEG, _CUT_MAX_DEG = 110.0, 250.0  # 140-deg camera-facing (-Y = 180 deg) cutaway opening
_SEGS = 64  # High-precision radial resolution (zero faceted silhouettes)


def _mat(mats: dict[str, Any], key: str, fallback: str = "midnight_barrel_steel") -> Any:
    return mats.get(key) or mats.get(fallback)

def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat

def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.02, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp

def _finish_bm(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj

def _bullet_outer_r(u: float) -> float:
    """Authentic M17 .50 BMG spire-point boat-tail radius (m) over u in [0.0, 0.0587]."""
    u = C.clamp(u, 0.0, C.TRACER_BULLET_LEN)
    if u < 0.0065:
        return C.lerp(0.0054, C.TRACER_BULLET_R, C.smoothstep(0.0, 0.0065, u))
    if u <= 0.0295:
        return C.TRACER_BULLET_R - (0.00038 * math.sin(math.pi * (u - 0.0176) / 0.0022) if 0.0176 <= u <= 0.0198 else 0.0)
    t = (u - 0.0295) / (C.TRACER_BULLET_LEN - 0.0295)
    return max(0.00038, C.TRACER_BULLET_R * (1.0 - 0.942 * (t ** 1.62)))

def _revolve_arc(
    bm: Any, prof: list[tuple[float, float, float, int]], deg0: float, deg1: float, segs: int,
    full_360: bool = False, cut_mat_idx: int | None = None, in_mat_idx: int | None = None,
) -> None:
    """Watertight arc/360 revolution from `(x, r_in, r_out, mat_idx)` with optional separate bore/cut-face material slots."""
    a0, a1 = math.radians(deg0), math.radians(deg1)
    n_ang = segs if full_360 else max(4, int(round(segs * abs(deg1 - deg0) / 360.0)))
    angs = [a0 + (a1 - a0) * k / n_ang for k in range(n_ang if full_360 else n_ang + 1)]
    out_r = [[bm.verts.new((x, ro * math.cos(a), ro * math.sin(a))) for a in angs] for x, _, ro, _ in prof]
    in_r = [[bm.verts.new((x, ri * math.cos(a), ri * math.sin(a))) for a in angs] if ri > 1e-6 else None for x, ri, _, _ in prof]
    axes = [bm.verts.new((x, 0.0, 0.0)) if ri <= 1e-6 else None for x, ri, _, _ in prof]
    n_st, m_k, k_lim = len(prof), len(angs), (len(angs) if full_360 else len(angs) - 1)
    for i in range(n_st - 1):
        mi, mii = prof[i][3], (in_mat_idx if in_mat_idx is not None else prof[i][3])
        for k in range(k_lim):
            kn = (k + 1) % m_k
            f = bm.faces.new((out_r[i][k], out_r[i][kn], out_r[i + 1][kn], out_r[i + 1][k])); f.material_index, f.smooth = mi, True
            if in_r[i] is not None and in_r[i + 1] is not None:
                fi = bm.faces.new((in_r[i][kn], in_r[i][k], in_r[i + 1][k], in_r[i + 1][kn])); fi.material_index, fi.smooth = mii, True
            elif in_r[i] is not None and axes[i + 1] is not None:
                ft = bm.faces.new((in_r[i][kn], in_r[i][k], axes[i + 1])); ft.material_index, ft.smooth = mii, False
            elif axes[i] is not None and in_r[i + 1] is not None:
                ft = bm.faces.new((axes[i], in_r[i + 1][k], in_r[i + 1][kn])); ft.material_index, ft.smooth = mii, False
    for idx, rev in ((0, True), (n_st - 1, False)):
        mi = prof[idx][3]
        for k in range(k_lim):
            kn = (k + 1) % m_k
            q = ((out_r[idx][kn], out_r[idx][k], in_r[idx][k], in_r[idx][kn]) if rev else (out_r[idx][k], out_r[idx][kn], in_r[idx][kn], in_r[idx][k])) if in_r[idx] is not None else ((axes[idx], out_r[idx][kn], out_r[idx][k]) if rev else (axes[idx], out_r[idx][k], out_r[idx][kn]))
            fe = bm.faces.new(q); fe.material_index, fe.smooth = mi, False
    if not full_360:
        for side, k in ((False, 0), (True, m_k - 1)):
            for i in range(n_st - 1):
                cmi = cut_mat_idx if cut_mat_idx is not None else prof[i][3]
                v_i0, v_i1 = (in_r[i][k] if in_r[i] is not None else axes[i]), (in_r[i + 1][k] if in_r[i + 1] is not None else axes[i + 1])
                q = (out_r[i][k], out_r[i + 1][k], v_i1, v_i0) if side else (out_r[i + 1][k], out_r[i][k], v_i0, v_i1)
                fc = bm.faces.new(q); fc.material_index, fc.smooth = cmi, False

def _add_bevel_mod(obj: Any, width: float, segments: int = 2, angle_deg: float = 35.0) -> None:
    bev = obj.modifiers.new("CNC_Chamfer", "BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit = float(width), int(segments), "ANGLE", math.radians(angle_deg)

def _build_m17_tracer_bullet(col: Any, mats: dict[str, Any], bullet_root: Any, bullet_track: Any) -> dict[str, Any]:
    """64-seg smooth M17 .50 BMG Red Tracer: chamfered copper jacket, lead core, recessed hollow strontium + sub-igniter cavity."""
    m_cu, m_red = _mat(mats, "copper_jacket"), _mat(mats, "crimson_tip_paint")
    us_cut = [0.0000, 0.0012, 0.0038, 0.0065, 0.0092, 0.0135, 0.0176, 0.0187, 0.0198, 0.0248, 0.0295, 0.0320, 0.0348, 0.0376, 0.0405, 0.0432, 0.0445, 0.0468, 0.0492, 0.0512, 0.0525]
    tip_us = [0.0525, 0.0538, 0.0551, 0.0564, 0.0576, C.TRACER_BULLET_LEN]
    bm_j = bmesh.new()
    j_prof = [(u, 0.00535 if u < 0.0012 else (C.CAVITY_R if u <= 0.0320 else max(0.0005, _bullet_outer_r(u) - C.JACKET_WALL_M)), _bullet_outer_r(u), 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in us_cut]
    _revolve_arc(bm_j, j_prof, -110.0, 110.0, _SEGS)
    _revolve_arc(bm_j, [(u, 0.0, _bullet_outer_r(u), 1) for u in tip_us], 0.0, 360.0, _SEGS, full_360=True)
    _revolve_arc(bm_j, [(0.0315, 0.0, C.CAVITY_R + 0.00005, 0), (0.0322, 0.0, C.CAVITY_R + 0.00005, 0)], -112.0, 112.0, _SEGS)
    jacket = _finish_bm("Bullet_Jacket_Cutaway", bm_j, (m_cu, m_red), col, parent=bullet_track)
    _add_bevel_mod(jacket, 0.00016, segments=2, angle_deg=42.0)

    bm_core = bmesh.new()
    core_us = [0.0323, 0.0345, 0.0372, 0.0400, 0.0428, 0.0456, 0.0484, 0.0508, 0.0524]
    _revolve_arc(bm_core, [(u, 0.0, max(0.00035, min(C.CAVITY_R - 0.00006, _bullet_outer_r(u) - 0.00106)), 0) for u in core_us], -114.0, 114.0, _SEGS)
    lead_core = _finish_bm("Bullet_Lead_Core", bm_core, _mat(mats, "lead_steel_core"), col, parent=bullet_track)

    bm_str = bmesh.new()
    _revolve_arc(bm_str, [(0.0095, 0.0, 0.00440, 0), (0.0102, 0.0, 0.00472, 0), (0.0205, 0.0, 0.00472, 0), (0.0308, 0.0, 0.00472, 0), (0.0314, 0.0, 0.00440, 0)], -118.0, 118.0, _SEGS)
    strontium = _finish_bm("Bullet_Strontium_Charge", bm_str, _mat(mats, "strontium_charge"), col, parent=bullet_track)

    bm_ign = bmesh.new()
    _revolve_arc(bm_ign, [(0.0013, 0.0019, 0.00468, 0), (0.0025, 0.0007, 0.00472, 0), (0.0042, 0.0, 0.00472, 0), (0.0092, 0.0, 0.00472, 0)], -118.0, 118.0, _SEGS)
    sub_igniter = _finish_bm("Bullet_Sub_Igniter", bm_ign, _mat(mats, "sub_igniter_pellet"), col, parent=bullet_track)

    bm_disc = bmesh.new()
    _revolve_arc(bm_disc, [(0.0000, C.ORIFICE_R, 0.00534, 0), (0.0003, C.ORIFICE_R, 0.00534, 0), (0.0012, C.ORIFICE_R, 0.00534, 0)], -110.0, 110.0, _SEGS)
    base_disc = _finish_bm("Bullet_Base_Disc", bm_disc, m_cu, col, parent=bullet_track)

    bm_seal = bmesh.new()
    _revolve_arc(bm_seal, [(u, max(0.0004, _bullet_outer_r(u) - 0.00085), _bullet_outer_r(u) + 0.00003, 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in us_cut], _CUT_MIN_DEG, _CUT_MAX_DEG, _SEGS)
    seal = _finish_bm("Bullet_Cutaway_Seal", bm_seal, (m_cu, m_red), col, parent=bullet_track)

    bm_full = bmesh.new()
    _revolve_arc(bm_full, [(u, C.ORIFICE_R if u <= 0.0012 else 0.0, _bullet_outer_r(u), 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in (us_cut + tip_us[1:])], 0.0, 360.0, _SEGS, full_360=True)
    sealed_360 = _finish_bm("Bullet_Sealed_360", bm_full, (m_cu, m_red), col, parent=bullet_root)

    bm_knurl = bmesh.new()
    for k in range(C.RIFLING_LANDS):
        a = 2.0 * math.pi * k / C.RIFLING_LANDS
        m = Matrix.Translation((0.0187, (C.TRACER_BULLET_R - 0.00018) * math.cos(a), (C.TRACER_BULLET_R - 0.00018) * math.sin(a))) @ Matrix.Rotation(a, 4, "X")
        bmesh.ops.create_cube(bm_knurl, size=1.0, matrix=m @ Matrix.Diagonal((0.0020, 0.00045, 0.00075, 1.0)))
    spin_band = _finish_bm("Bullet_Spin_Rifling_Band", bm_knurl, m_cu, col, parent=bullet_root)
    return {"jacket": jacket, "lead_core": lead_core, "strontium": strontium, "sub_igniter": sub_igniter, "base_disc": base_disc, "seal": seal, "sealed_360": sealed_360, "spin_band": spin_band}


def _load_blendkit_casing_and_bolt(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Real Blendkit .50 BMG brass casing cutaway + granular smokeless gunpowder bed + primer pocket + breech bolt."""
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["cart50_blendkit_id"], root_name="Cart50_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = hero_root, "XYZ"
    bk_root.rotation_euler = Euler((0.0, math.pi * 0.5, 0.0), "XYZ")
    bpy.context.view_layer.update()

    casing = None
    for o in list(bk_root.children_recursive):
        if o.type == "MESH":
            if "casing" in o.name.lower():
                casing = o
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    if casing is not None:
        pts = [casing.matrix_world @ Vector(c) for c in casing.bound_box]
        bk_root.location += Vector((C.CASING_BASE_X - min(p.x for p in pts), -0.5 * (min(p.y for p in pts) + max(p.y for p in pts)), -0.5 * (min(p.z for p in pts) + max(p.z for p in pts))))
        bpy.context.view_layer.update()
        _set_mat(casing, _mat(mats, "brass_casing"))
        bm = bmesh.new(); bm.from_mesh(casing.data)
        mw = casing.matrix_world
        del_f = [f for f in bm.faces if (mw @ f.calc_center_median()).x > -0.184 and 115.0 <= (math.degrees(math.atan2((mw @ f.calc_center_median()).z, (mw @ f.calc_center_median()).y)) % 360.0) <= 245.0]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
        bm.to_mesh(casing.data); bm.free(); casing.data.update()
        sol = casing.modifiers.new("Casing_Cutaway_Wall", "SOLIDIFY")
        sol.thickness, sol.offset = 0.0012, -1.0

    # Granular smokeless gunpowder bed packed inside the brass casing cutaway (X = -0.182..-0.1165m) + 165 extruded granules
    bm_pw = bmesh.new()
    pw_prof = [(-0.182, 0.0, 0.0086, 0), (-0.145, 0.0, 0.0085, 0), (-0.132, 0.0, 0.0081, 0), (-0.123, 0.0, 0.0063, 0), (-0.1168, 0.0, 0.0053, 0)]
    _revolve_arc(bm_pw, pw_prof, -116.0, 116.0, 36)
    rng = random.Random(5099)
    for _ in range(165):
        px = rng.uniform(-0.181, -0.118)
        rmax = 0.0082 if px < -0.132 else C.lerp(0.0080, 0.0052, (px + 0.132) / 0.014)
        pz = rng.uniform(-rmax * 0.88, rmax * 0.88)
        py = -math.sqrt(max(0.0, rmax * rmax - pz * pz)) * 0.36 + rng.uniform(-0.0005, 0.0005)
        rot = Euler((rng.uniform(0, 3.14), rng.uniform(0, 3.14), rng.uniform(0, 3.14)), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_pw, cap_ends=True, cap_tris=False, segments=6, radius1=0.00058, radius2=0.00058, depth=0.0020, matrix=Matrix.Translation((px, py, pz)) @ rot)
    powder_bed = _finish_bm("Cartridge_Smokeless_Powder", bm_pw, _mat(mats, "smokeless_powder"), col, parent=hero_root)

    # Brass Boxer primer cup & flash-hole pocket at casing head (X = -0.1945..-0.183m)
    bm_pr = bmesh.new()
    _revolve_arc(bm_pr, [(-0.1945, 0.0, 0.0040, 0), (-0.1890, 0.0, 0.0040, 0), (-0.1890, 0.0012, 0.0040, 0), (-0.1835, 0.0012, 0.0040, 0)], -112.0, 112.0, 32)
    primer_cup = _finish_bm("Cartridge_Primer_Pocket", bm_pr, _mat(mats, "brass_casing"), col, parent=hero_root)

    bm_b = bmesh.new()
    _revolve_arc(bm_b, [(-0.032, 0.0, 0.0128, 0), (-0.004, 0.0, 0.0128, 0), (-0.004, 0.0108, 0.0136, 0), (0.0, 0.0108, 0.0136, 0)], 0.0, 360.0, 48, full_360=True)
    for k in range(3):
        a = math.radians(30.0 + 120.0 * k)
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((-0.008, 0.0148 * math.cos(a), 0.0148 * math.sin(a))) @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((0.012, 0.0045, 0.0072, 1.0)))
    bolt_head = _finish_bm("Breech_Bolt_Head", bm_b, _mat(mats, "midnight_barrel_steel"), col, parent=hero_root)
    bolt_head.location = (C.CASING_BASE_X - 0.001, 0.0, 0.0)
    return {"bk_root": bk_root, "casing": casing, "powder_bed": powder_bed, "primer_cup": primer_cup, "bolt_head": bolt_head}


def _build_picatinny_rail(col: Any, m_st: Any, hero_root: Any) -> Any:
    """Continuous seated MIL-STD-1913 Picatinny rail spine + 12 chamfered low-profile recoil lugs (ZERO floating cubes)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.146, 0.0, 0.0252)) @ Matrix.Diagonal((0.150, 0.0168, 0.0046, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.146, 0.0, 0.0272)) @ Matrix.Diagonal((0.150, 0.0212, 0.0020, 1.0)))
    for k in range(12):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.211 + k * 0.0118, 0.0, 0.0290)) @ Matrix.Diagonal((0.0054, 0.0212, 0.0032, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00045, segments=2, affect="EDGES")
    return _finish_bm("Rifle_Picatinny_Rail", bm, m_st, col, parent=hero_root)

def _add_engraving(col: Any, name: str, text: str, loc: tuple[float, float, float], size: float, font: Any, mat: Any, parent: Any) -> Any:
    curve = bpy.data.curves.new(f"{name}_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = text, float(size), 0.00042, 0.00005, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.05
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new(name, curve)
    obj.location, obj.rotation_euler, obj.parent = loc, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    _set_mat(obj, mat); col.objects.link(obj)
    return obj

def _build_fluted_barrel_and_muzzle(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """64-seg 8-flute gunmetal .50 BMG barrel + helical chrome rifling + machined receiver/Picatinny rail + muzzle brake + branding."""
    m_st, m_bore, m_cut, m_sap = _mat(mats, "midnight_barrel_steel"), _mat(mats, "bore_chrome_steel", "midnight_barrel_steel"), _mat(mats, "cutaway_section_steel", "midnight_barrel_steel"), _mat(mats, "sapphire_barrel_cutaway")
    bm_bar = bmesh.new()
    n_x, n_a = 64, 64
    angs = [math.radians(-110.0) + math.radians(220.0) * k / n_a for k in range(n_a + 1)]
    xs = [C.BARREL_START_X + (C.BARREL_END_X - C.BARREL_START_X) * i / n_x for i in range(n_x + 1)]
    out_r, in_r = [], []
    for x in xs:
        r_base = C.lerp(C.BARREL_OUTER_R, 0.0196, (x - C.BARREL_START_X) / (C.BARREL_END_X - C.BARREL_START_X))
        f_env = C.smoothstep(-0.042, -0.016, x) * (1.0 - C.smoothstep(0.475, 0.502, x))
        out_r.append([bm_bar.verts.new((x, (r_base - 0.0026 * f_env * max(0.0, math.cos(C.BARREL_FLUTES * a)) ** 2) * math.cos(a),
                                        (r_base - 0.0026 * f_env * max(0.0, math.cos(C.BARREL_FLUTES * a)) ** 2) * math.sin(a))) for a in angs])
        in_r.append([bm_bar.verts.new((x, (0.00682 - (0.00028 if math.sin(C.RIFLING_LANDS * (a - x * C.RIFLING_RAD_PER_M)) > 0.10 else 0.0)) * math.cos(a),
                                       (0.00682 - (0.00028 if math.sin(C.RIFLING_LANDS * (a - x * C.RIFLING_RAD_PER_M)) > 0.10 else 0.0)) * math.sin(a))) for a in angs])
    for i in range(n_x):
        for k in range(n_a):
            fo = bm_bar.faces.new((out_r[i][k], out_r[i][k + 1], out_r[i + 1][k + 1], out_r[i + 1][k])); fo.material_index, fo.smooth = 0, True
            fi = bm_bar.faces.new((in_r[i][k + 1], in_r[i][k], in_r[i + 1][k], in_r[i + 1][k + 1])); fi.material_index, fi.smooth = 1, True
        for side, k in ((False, 0), (True, n_a)):
            fc = bm_bar.faces.new((out_r[i][k], out_r[i + 1][k], in_r[i + 1][k], in_r[i][k]) if side else (out_r[i + 1][k], out_r[i][k], in_r[i][k], in_r[i + 1][k])); fc.material_index, fc.smooth = 2, False
    for idx, rev in ((0, True), (n_x, False)):
        for k in range(n_a):
            fe = bm_bar.faces.new((out_r[idx][k + 1], out_r[idx][k], in_r[idx][k], in_r[idx][k + 1]) if rev else (out_r[idx][k], out_r[idx][k + 1], in_r[idx][k + 1], in_r[idx][k])); fe.material_index, fe.smooth = 2, False
    _revolve_arc(bm_bar, [(C.BREECH_START_X, 0.0114, 0.0255, 0), (-0.218, 0.0114, 0.0260, 0), (-0.075, 0.0114, 0.0260, 0), (C.BREECH_END_X, 0.0114, 0.0255, 0)], -110.0, 110.0, 56, cut_mat_idx=2, in_mat_idx=1)
    _revolve_arc(bm_bar, [(-0.076, 0.0218, 0.0274, 0), (-0.073, 0.0218, 0.0280, 0), (-0.056, 0.0218, 0.0280, 0), (-0.052, 0.0218, 0.0268, 0)], -112.0, 112.0, 48, cut_mat_idx=2)
    barrel = _finish_bm("Rifle_Fluted_Barrel", bm_bar, (m_st, m_bore, m_cut), col, parent=hero_root)
    rail = _build_picatinny_rail(col, m_st, hero_root)
    bm_win = bmesh.new()
    _revolve_arc(bm_win, [(C.BREECH_START_X + 0.005, 0.0242, 0.0252, 0), (C.BREECH_END_X, 0.0242, 0.0252, 0), (C.BARREL_START_X + 0.002, 0.0206, 0.0218, 0), (C.BARREL_END_X - 0.004, 0.0185, 0.0195, 0)], _CUT_MIN_DEG, _CUT_MAX_DEG, 48)
    window = _finish_bm("Barrel_Sapphire_Window", bm_win, m_sap, col, parent=hero_root, cast_shadow=False)
    bm_mb = bmesh.new()
    _revolve_arc(bm_mb, [(C.MUZZLE_BRAKE_START_X, 0.0078, 0.0215, 0), (0.534, 0.0078, 0.0215, 0)], 0.0, 360.0, 48, full_360=True)
    _revolve_arc(bm_mb, [(0.606, 0.0080, 0.0225, 0), (C.MUZZLE_EXIT_X, 0.0080, 0.0225, 0)], 0.0, 360.0, 48, full_360=True)
    for loc, dims in (((0.574, 0.0, 0.0190), (0.088, 0.0476, 0.0062)), ((0.574, 0.0, -0.0190), (0.088, 0.0476, 0.0062)), ((0.570, -0.0220, 0.0), (0.084, 0.0036, 0.0138)), ((0.570, 0.0220, 0.0), (0.084, 0.0036, 0.0138))):
        bmesh.ops.create_cube(bm_mb, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
    for bx in (0.550, 0.586):
        for sy in (-0.0145, 0.0145):
            bmesh.ops.create_cube(bm_mb, size=1.0, matrix=Matrix.Translation((bx, sy, 0.0)) @ Matrix.Rotation(math.radians(-26.0 if sy < 0 else 26.0), 4, "Z") @ Matrix.Diagonal((0.0085, 0.0135, 0.036, 1.0)))
    muzzle_brake = _finish_bm("Rifle_Muzzle_Brake", bm_mb, m_st, col, parent=hero_root)
    _add_bevel_mod(muzzle_brake, 0.0005, segments=2, angle_deg=35.0)
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    m_br = _mat(mats, "brand_white")
    brand_rec = _add_engraving(col, "Engraving_GoyalSMo_Receiver", "GOYAL S MO TRACER", (-0.146, -0.0108, 0.0250), 0.0040, font, m_br, hero_root)
    brand_muz = _add_engraving(col, "Engraving_GoyalSMo_Muzzle", C.BRAND_MARK, C.MUZZLE_BRAND_POS, 0.0044, font, m_br, hero_root)
    return {"barrel": barrel, "rail": rail, "window": window, "muzzle_brake": muzzle_brake, "brand": brand_rec, "brand_muzzle": brand_muz}


def _find_val_node(mat: Any, name: str) -> Any:
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
        return None
    return mat.node_tree.nodes.get(name) or next((n for n in mat.node_tree.nodes if getattr(n, "label", "") == name), None)


def _animate_tracer_hero(bullet_root: Any, bullet_track: Any, bparts: dict[str, Any], breech: dict[str, Any], mats: dict[str, Any]) -> None:
    tf = C.TOTAL_FRAMES
    bolt_head = breech["bolt_head"]
    kfs = SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((1, 32), (252, 310), (465, 575), (730, 775)))
    ign_node = _find_val_node(mats.get("sub_igniter_pellet"), "IgniterGlow")
    str_node = _find_val_node(mats.get("strontium_charge"), "StrontiumGlow")

    for f in kfs:
        ff = float(f)
        bx, spin = C.bullet_x(ff), C.bullet_spin_rad(ff)
        bullet_root.location, bullet_root.rotation_euler = (bx, 0.0, 0.0), (spin, 0.0, 0.0)
        bullet_root.keyframe_insert("location", frame=f); bullet_root.keyframe_insert("rotation_euler", frame=f)
        bullet_track.location = (bx, 0.0, 0.0); bullet_track.keyframe_insert("location", frame=f)
        bparts["seal"].rotation_euler = (math.radians(140.0 * C.cutaway_open_factor(ff)), 0.0, 0.0)
        bparts["seal"].keyframe_insert("rotation_euler", frame=f)
        lock_t = C.smoothstep(1.0, float(C.EV["chamber_lock"]), ff)
        bolt_head.location, bolt_head.rotation_euler = (C.CASING_BASE_X - 0.004 + 0.003 * lock_t, 0.0, 0.0), (math.radians(30.0 * lock_t), 0.0, 0.0)
        bolt_head.keyframe_insert("location", frame=f); bolt_head.keyframe_insert("rotation_euler", frame=f)
        if ign_node is not None:
            ign_node.outputs[0].default_value = C.sub_igniter_glow(ff); ign_node.outputs[0].keyframe_insert("default_value", frame=f)
        if str_node is not None:
            str_node.outputs[0].default_value = C.clamp(C.strontium_flame_len(ff) / 0.235, 0.0, 1.0); str_node.outputs[0].keyframe_insert("default_value", frame=f)

    SA.set_fcurve_interp(bullet_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.set_fcurve_interp(bullet_track, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(bparts["seal"], interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp(bolt_head, interp="LINEAR", data_paths=("location", "rotation_euler"))
    for k in ("sub_igniter_pellet", "strontium_charge"):
        m = mats.get(k)
        if m is not None and getattr(m, "node_tree", None) is not None:
            SA.set_fcurve_interp(m.node_tree, interp="LINEAR")
    for k in ("jacket", "lead_core", "strontium", "sub_igniter", "base_disc", "spin_band"):
        SA.keyframe_visibility(bparts[k], [(1, 770)], total_frames=tf)
    SA.keyframe_visibility(bparts["seal"], [(732, 770)], total_frames=tf)
    SA.keyframe_visibility(bparts["sealed_360"], [(771, tf)], total_frames=tf)
    SA.keyframe_visibility(breech["powder_bed"], [(1, 272)], total_frames=tf)


def build_hero_tracer(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 64-seg cutaway M17 .50 BMG red tracer, smokeless powder casing, CNC fluted barrel & seated Picatinny rail."""
    hero_root = _make_empty("Hero_Tracer_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bullet_root = _make_empty("Bullet_Root", (C.BULLET_SEAT_X, 0.0, 0.0), col, parent=hero_root)
    bullet_track = _make_empty("Bullet_Cutaway_Track", (C.BULLET_SEAT_X, 0.0, 0.0), col, parent=hero_root)
    local_roots["bullet"], local_roots["bullet_track"] = bullet_root, bullet_track

    bparts = _build_m17_tracer_bullet(col, mats, bullet_root, bullet_track)
    breech = _load_blendkit_casing_and_bolt(col, mats, hero_root)
    rifle = _build_fluted_barrel_and_muzzle(col, mats, hero_root)
    _animate_tracer_hero(bullet_root, bullet_track, bparts, breech, mats)
    return {"root": hero_root, "bullet_root": bullet_root, "bullet_track": bullet_track, **bparts, **breech, **rifle}
