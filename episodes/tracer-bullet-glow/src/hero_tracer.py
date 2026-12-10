"""hero_tracer.py — Half-Cutaway M17 .50 BMG Red Tracer, Blendkit Brass Casing, 8-Flute Barrel & Muzzle Brake (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import studio_animation as SA
import tracer_contract as C

_CUT_MIN_DEG, _CUT_MAX_DEG = 110.0, 250.0  # 140-deg camera-facing (-Y = 180 deg) cutaway opening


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
    return max(0.00042, C.TRACER_BULLET_R * (1.0 - 0.935 * (t ** 1.62)))


def _revolve_arc(
    bm: Any, prof: list[tuple[float, float, float, int]], deg0: float, deg1: float, segs: int, full_360: bool = False,
) -> None:
    """Unified watertight arc/360 revolution from `(x, r_in, r_out, mat_idx)` stations (`r_in=0` => solid core)."""
    a0, a1 = math.radians(deg0), math.radians(deg1)
    n_ang = segs if full_360 else max(4, int(round(segs * abs(deg1 - deg0) / 360.0)))
    angs = [a0 + (a1 - a0) * k / n_ang for k in range(n_ang if full_360 else n_ang + 1)]
    out_r = [[bm.verts.new((x, ro * math.cos(a), ro * math.sin(a))) for a in angs] for x, _, ro, _ in prof]
    in_r = [[bm.verts.new((x, ri * math.cos(a), ri * math.sin(a))) for a in angs] if ri > 1e-6 else None for x, ri, _, _ in prof]
    axes = [bm.verts.new((x, 0.0, 0.0)) if ri <= 1e-6 else None for x, ri, _, _ in prof]

    n_st, m_k, k_lim = len(prof), len(angs), (len(angs) if full_360 else len(angs) - 1)
    for i in range(n_st - 1):
        mi = prof[i][3]
        for k in range(k_lim):
            kn = (k + 1) % m_k
            f = bm.faces.new((out_r[i][k], out_r[i][kn], out_r[i + 1][kn], out_r[i + 1][k]))
            f.material_index, f.smooth = mi, True
            if in_r[i] is not None and in_r[i + 1] is not None:
                fi = bm.faces.new((in_r[i][kn], in_r[i][k], in_r[i + 1][k], in_r[i + 1][kn]))
                fi.material_index, fi.smooth = mi, True
            elif in_r[i] is not None and axes[i + 1] is not None:
                ft = bm.faces.new((in_r[i][kn], in_r[i][k], axes[i + 1]))
                ft.material_index, ft.smooth = mi, False
            elif axes[i] is not None and in_r[i + 1] is not None:
                ft = bm.faces.new((axes[i], in_r[i + 1][k], in_r[i + 1][kn]))
                ft.material_index, ft.smooth = mi, False

    for idx, rev in ((0, True), (n_st - 1, False)):
        mi = prof[idx][3]
        for k in range(k_lim):
            kn = (k + 1) % m_k
            if in_r[idx] is not None:
                q = (out_r[idx][kn], out_r[idx][k], in_r[idx][k], in_r[idx][kn]) if rev else (out_r[idx][k], out_r[idx][kn], in_r[idx][kn], in_r[idx][k])
            else:
                q = (axes[idx], out_r[idx][kn], out_r[idx][k]) if rev else (axes[idx], out_r[idx][k], out_r[idx][kn])
            fe = bm.faces.new(q); fe.material_index, fe.smooth = mi, False

    if not full_360:
        for side, k in ((False, 0), (True, m_k - 1)):
            for i in range(n_st - 1):
                mi = prof[i][3]
                v_i0 = in_r[i][k] if in_r[i] is not None else axes[i]
                v_i1 = in_r[i + 1][k] if in_r[i + 1] is not None else axes[i + 1]
                q = (out_r[i][k], out_r[i + 1][k], v_i1, v_i0) if side else (out_r[i + 1][k], out_r[i][k], v_i0, v_i1)
                fc = bm.faces.new(q); fc.material_index, fc.smooth = mi, False


def _build_m17_tracer_bullet(col: Any, mats: dict[str, Any], bullet_root: Any, bullet_track: Any) -> dict[str, Any]:
    """48-seg M17 .50 BMG Red Tracer: 140-deg cutaway exposing all 5 layers + iris seal + 360 Beat-4 round."""
    m_cu, m_red, segs = _mat(mats, "copper_jacket"), _mat(mats, "crimson_tip_paint"), C.TRACER_SEGMENTS
    us_cut = [0.0000, 0.0012, 0.0040, 0.0065, 0.0092, 0.0140, 0.0176, 0.0187, 0.0198, 0.0250, 0.0295, 0.0320, 0.0365, 0.0410, 0.0445, 0.0485, 0.0525]
    tip_us = [0.0525, 0.0545, 0.0565, 0.0580, C.TRACER_BULLET_LEN]

    # 1. Copper jacket (0..44.5mm) + Crimson tip paint (44.5..58.7mm) + full 360 pointed spire tip (52.5..58.7mm)
    bm_j = bmesh.new()
    j_prof = [(u, 0.00535 if u < 0.0012 else (C.CAVITY_R if u <= 0.0320 else max(0.0005, _bullet_outer_r(u) - C.JACKET_WALL_M)),
               _bullet_outer_r(u), 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in us_cut]
    _revolve_arc(bm_j, j_prof, -110.0, 110.0, segs)
    _revolve_arc(bm_j, [(u, 0.0, _bullet_outer_r(u), 1) for u in tip_us], 0.0, 360.0, segs, full_360=True)
    jacket = _finish_bm("Bullet_Jacket_Cutaway", bm_j, (m_cu, m_red), col, parent=bullet_track)

    # 2. Solid front lead/steel penetrator core (32.0..52.5mm, 130-deg cutaway)
    bm_core = bmesh.new()
    core_us = [0.0320, 0.0345, 0.0385, 0.0425, 0.0465, 0.0500, 0.0524]
    _revolve_arc(bm_core, [(u, 0.0, max(0.00035, min(C.CAVITY_R - 0.00005, _bullet_outer_r(u) - 0.00106)), 0) for u in core_us], -115.0, 115.0, segs)
    lead_core = _finish_bm("Bullet_Lead_Core", bm_core, _mat(mats, "lead_steel_core"), col, parent=bullet_track)

    # 3. Main hollow tail Strontium Nitrate + Magnesium Flare Charge (9.2..32.0mm)
    bm_str = bmesh.new()
    _revolve_arc(bm_str, [(0.0093, 0.0, 0.00445, 0), (0.0100, 0.0, 0.00474, 0), (0.0205, 0.0, 0.00474, 0), (0.0312, 0.0, 0.00474, 0), (0.0319, 0.0, 0.00445, 0)], -115.0, 115.0, segs)
    strontium = _finish_bm("Bullet_Strontium_Charge", bm_str, _mat(mats, "strontium_charge"), col, parent=bullet_track)

    # 4. Rear Sub-Igniter / Delay Pellet (1.2..9.2mm) with concave rear ignition cup behind base orifice
    bm_ign = bmesh.new()
    _revolve_arc(bm_ign, [(0.0013, 0.0019, 0.00472, 0), (0.0024, 0.0008, 0.00474, 0), (0.0040, 0.0, 0.00474, 0), (0.0091, 0.0, 0.00474, 0)], -115.0, 115.0, segs)
    sub_igniter = _finish_bm("Bullet_Sub_Igniter", bm_ign, _mat(mats, "sub_igniter_pellet"), col, parent=bullet_track)

    # 5. Thin Perforated Copper Base Closure Disc (0.0..1.2mm) with central 2.0mm gas ignition orifice
    bm_disc = bmesh.new()
    _revolve_arc(bm_disc, [(0.0000, C.ORIFICE_R, 0.00534, 0), (0.0002, C.ORIFICE_R, 0.00534, 0), (0.0012, C.ORIFICE_R, 0.00534, 0)], -110.0, 110.0, segs)
    base_disc = _finish_bm("Bullet_Base_Disc", bm_disc, m_cu, col, parent=bullet_track)

    # 6. Circumferential Iris Cutaway Seal (f=732..770, ZERO floating detached doors)
    bm_seal = bmesh.new()
    _revolve_arc(bm_seal, [(u, max(0.0004, _bullet_outer_r(u) - 0.00085), _bullet_outer_r(u) + 0.00003, 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in us_cut], _CUT_MIN_DEG, _CUT_MAX_DEG, segs)
    seal = _finish_bm("Bullet_Cutaway_Seal", bm_seal, (m_cu, m_red), col, parent=bullet_track)

    # 7. Full 360-deg Solid Spinning M17 Round (Beat 4 f=770..960) + spinning rifling cannelure knurl (f=1..770) on `Bullet_Root`
    bm_full = bmesh.new()
    _revolve_arc(bm_full, [(u, C.ORIFICE_R if u <= 0.0012 else 0.0, _bullet_outer_r(u), 1 if u >= C.RED_TIP_U[0] - 1e-6 else 0) for u in (us_cut + tip_us[1:])], 0.0, 360.0, segs, full_360=True)
    sealed_360 = _finish_bm("Bullet_Sealed_360", bm_full, (m_cu, m_red), col, parent=bullet_root)

    bm_knurl = bmesh.new()
    for k in range(C.RIFLING_LANDS):
        a = 2.0 * math.pi * k / C.RIFLING_LANDS
        m = Matrix.Translation((0.0187, (C.TRACER_BULLET_R - 0.00018) * math.cos(a), (C.TRACER_BULLET_R - 0.00018) * math.sin(a))) @ Matrix.Rotation(a, 4, "X")
        bmesh.ops.create_cube(bm_knurl, size=1.0, matrix=m @ Matrix.Diagonal((0.0020, 0.00045, 0.00075, 1.0)))
    spin_band = _finish_bm("Bullet_Spin_Rifling_Band", bm_knurl, m_cu, col, parent=bullet_root)
    return {
        "jacket": jacket, "lead_core": lead_core, "strontium": strontium, "sub_igniter": sub_igniter,
        "base_disc": base_disc, "seal": seal, "sealed_360": sealed_360, "spin_band": spin_band,
    }


def _load_blendkit_casing_and_bolt(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Load real Blendkit .50 BMG Cartridge, align brass casing to breech, slice -Y neck cutaway, add breech bolt."""
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["cart50_blendkit_id"], root_name="Cart50_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = hero_root, "XYZ"
    bk_root.rotation_euler = Euler((0.0, math.pi * 0.5, 0.0), "XYZ")  # native +Z -> +X bore axis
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
        del_f = [f for f in bm.faces if (mw @ f.calc_center_median()).x > -0.172 and 115.0 <= (math.degrees(math.atan2((mw @ f.calc_center_median()).z, (mw @ f.calc_center_median()).y)) % 360.0) <= 245.0]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
        bm.to_mesh(casing.data); bm.free(); casing.data.update()
        sol = casing.modifiers.new("Casing_Cutaway_Wall", "SOLIDIFY")
        sol.thickness, sol.offset = 0.0011, -1.0

    bm_b = bmesh.new()
    _revolve_arc(bm_b, [(-0.032, 0.0, 0.0125, 0), (-0.004, 0.0, 0.0125, 0), (-0.004, 0.0108, 0.0132, 0), (0.0, 0.0108, 0.0132, 0)], 0.0, 360.0, 40, full_360=True)
    for k in range(3):
        a = math.radians(30.0 + 120.0 * k)
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((-0.008, 0.0145 * math.cos(a), 0.0145 * math.sin(a))) @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((0.012, 0.0045, 0.0072, 1.0)))
    bolt_head = _finish_bm("Breech_Bolt_Head", bm_b, _mat(mats, "midnight_barrel_steel"), col, parent=hero_root)
    bolt_head.location = (C.CASING_BASE_X - 0.001, 0.0, 0.0)
    return {"bk_root": bk_root, "casing": casing, "bolt_head": bolt_head}


def _build_fluted_barrel_and_muzzle(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """8-flute midnight-steel .50 BMG barrel (X=-0.070..+0.520) + breech + sapphire window + dual-baffle brake + branding."""
    m_st, m_sap = _mat(mats, "midnight_barrel_steel"), _mat(mats, "sapphire_barrel_cutaway")

    bm_bar = bmesh.new()
    n_x, n_a = 36, 48
    angs = [math.radians(-110.0) + math.radians(220.0) * k / n_a for k in range(n_a + 1)]
    xs = [C.BARREL_START_X + (C.BARREL_END_X - C.BARREL_START_X) * i / n_x for i in range(n_x + 1)]
    out_r, in_r = [], []
    for x in xs:
        r_base = C.lerp(C.BARREL_OUTER_R, 0.0196, (x - C.BARREL_START_X) / (C.BARREL_END_X - C.BARREL_START_X))
        f_env = C.smoothstep(-0.045, -0.020, x) * (1.0 - C.smoothstep(0.475, 0.502, x))
        out_r.append([bm_bar.verts.new((x, (r_base - 0.0024 * f_env * max(0.0, math.cos(C.BARREL_FLUTES * a)) ** 2) * math.cos(a),
                                        (r_base - 0.0024 * f_env * max(0.0, math.cos(C.BARREL_FLUTES * a)) ** 2) * math.sin(a))) for a in angs])
        in_r.append([bm_bar.verts.new((x, (0.00678 - (0.00018 if math.sin(C.RIFLING_LANDS * (a - x * C.RIFLING_RAD_PER_M)) > 0.15 else 0.0)) * math.cos(a),
                                       (0.00678 - (0.00018 if math.sin(C.RIFLING_LANDS * (a - x * C.RIFLING_RAD_PER_M)) > 0.15 else 0.0)) * math.sin(a))) for a in angs])
    for i in range(n_x):
        for k in range(n_a):
            bm_bar.faces.new((out_r[i][k], out_r[i][k + 1], out_r[i + 1][k + 1], out_r[i + 1][k])).smooth = True
            bm_bar.faces.new((in_r[i][k + 1], in_r[i][k], in_r[i + 1][k], in_r[i + 1][k + 1])).smooth = True
        for side, k in ((False, 0), (True, n_a)):
            bm_bar.faces.new((out_r[i][k], out_r[i + 1][k], in_r[i + 1][k], in_r[i][k]) if side else (out_r[i + 1][k], out_r[i][k], in_r[i][k], in_r[i + 1][k])).smooth = False
    for idx, rev in ((0, True), (n_x, False)):
        for k in range(n_a):
            bm_bar.faces.new((out_r[idx][k + 1], out_r[idx][k], in_r[idx][k], in_r[idx][k + 1]) if rev else (out_r[idx][k], out_r[idx][k + 1], in_r[idx][k + 1], in_r[idx][k])).smooth = False
    _revolve_arc(bm_bar, [(C.BREECH_START_X, 0.0114, 0.0255, 0), (C.BREECH_END_X, 0.0114, 0.0255, 0)], -110.0, 110.0, 40)
    _revolve_arc(bm_bar, [(-0.076, 0.0218, 0.0268, 0), (-0.054, 0.0218, 0.0268, 0)], -112.0, 112.0, 36)
    for k in range(11):
        bmesh.ops.create_cube(bm_bar, size=1.0, matrix=Matrix.Translation((-0.214 + k * 0.013, 0.0, 0.0295)) @ Matrix.Diagonal((0.0075, 0.019, 0.0068, 1.0)))
    barrel = _finish_bm("Rifle_Fluted_Barrel", bm_bar, m_st, col, parent=hero_root)

    bm_win = bmesh.new()
    _revolve_arc(bm_win, [(C.BREECH_START_X + 0.005, 0.0238, 0.0252, 0), (C.BREECH_END_X, 0.0238, 0.0252, 0),
                          (C.BARREL_START_X + 0.002, 0.0202, 0.0218, 0), (C.BARREL_END_X - 0.004, 0.0182, 0.0195, 0)], _CUT_MIN_DEG, _CUT_MAX_DEG, 40)
    window = _finish_bm("Barrel_Sapphire_Window", bm_win, m_sap, col, parent=hero_root, cast_shadow=False)

    bm_mb = bmesh.new()
    _revolve_arc(bm_mb, [(C.MUZZLE_BRAKE_START_X, 0.0078, 0.0215, 0), (0.534, 0.0078, 0.0215, 0)], 0.0, 360.0, 40, full_360=True)
    _revolve_arc(bm_mb, [(0.606, 0.0080, 0.0225, 0), (C.MUZZLE_EXIT_X, 0.0080, 0.0225, 0)], 0.0, 360.0, 40, full_360=True)
    for loc, dims in (((0.574, 0.0, 0.0190), (0.088, 0.0476, 0.0062)), ((0.574, 0.0, -0.0190), (0.088, 0.0476, 0.0062)),
                      ((0.570, -0.0220, 0.0), (0.084, 0.0036, 0.0138)), ((0.570, 0.0220, 0.0), (0.084, 0.0036, 0.0138))):
        bmesh.ops.create_cube(bm_mb, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
    for bx in (0.550, 0.586):
        for sy in (-0.0145, 0.0145):
            m = Matrix.Translation((bx, sy, 0.0)) @ Matrix.Rotation(math.radians(-26.0 if sy < 0 else 26.0), 4, "Z")
            bmesh.ops.create_cube(bm_mb, size=1.0, matrix=m @ Matrix.Diagonal((0.0085, 0.0135, 0.036, 1.0)))
    muzzle_brake = _finish_bm("Rifle_Muzzle_Brake", bm_mb, m_st, col, parent=hero_root)

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Tracer_Brand_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0044, 0.00055, 0.00006, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.04
    if font is not None:
        curve.font = font
    brand = bpy.data.objects.new("Engraving_GoyalSMo_Muzzle", curve)
    brand.location, brand.rotation_euler, brand.parent = C.MUZZLE_BRAND_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), hero_root
    _set_mat(brand, _mat(mats, "brand_white"))
    col.objects.link(brand)
    return {"barrel": barrel, "window": window, "muzzle_brake": muzzle_brake, "brand": brand}


def _find_val_node(mat: Any, name: str) -> Any:
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
        return None
    return mat.node_tree.nodes.get(name) or next((n for n in mat.node_tree.nodes if getattr(n, "label", "") == name), None)


def _animate_tracer_hero(bullet_root: Any, bullet_track: Any, bparts: dict[str, Any], bolt_head: Any, mats: dict[str, Any]) -> None:
    tf = C.TOTAL_FRAMES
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


def build_hero_tracer(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build half-cutaway M17 .50 BMG red tracer, Blendkit brass casing, 8-flute barrel & dual-baffle muzzle brake."""
    hero_root = _make_empty("Hero_Tracer_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bullet_root = _make_empty("Bullet_Root", (C.BULLET_SEAT_X, 0.0, 0.0), col, parent=hero_root)
    bullet_track = _make_empty("Bullet_Cutaway_Track", (C.BULLET_SEAT_X, 0.0, 0.0), col, parent=hero_root)
    local_roots["bullet"], local_roots["bullet_track"] = bullet_root, bullet_track

    bparts = _build_m17_tracer_bullet(col, mats, bullet_root, bullet_track)
    breech = _load_blendkit_casing_and_bolt(col, mats, hero_root)
    rifle = _build_fluted_barrel_and_muzzle(col, mats, hero_root)
    _animate_tracer_hero(bullet_root, bullet_track, bparts, breech["bolt_head"], mats)
    return {"root": hero_root, "bullet_root": bullet_root, "bullet_track": bullet_track, **bparts, **breech, **rifle}
