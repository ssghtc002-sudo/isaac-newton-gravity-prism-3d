"""hero_rocket_cutaway.py — High-Res CNC Cutaway Fairing, Cryo Tanks, Copper Chamber & Stencil (S2-28, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import rocket_contract as C

CUT_HALF_DEG = 58.0  # Front -Y cutaway window spans [-58 deg .. +58 deg] around -Y (-90 deg)


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any, bevel_w: float = 0.0) -> Any:
    me = bpy.data.meshes.new(name + "_Mesh")
    for m in mats_list:
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh()!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    _link(col, obj, parent)
    if bevel_w > 0.0:
        bv = obj.modifiers.new("CNC_Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_w, 2, "ANGLE", math.radians(32.0)
    return obj


def _build_arc_shell(
    name: str, profile_rz: list[tuple[float, float, float]], ang0: float, ang1: float, segs: int,
    mat_outer: Any, mat_cut: Any, col: Any, parent: Any, *, mat_inner: Any | None = None, bevel_w: float = 0.004,
) -> Any:
    """Build a solid thick-walled revolved arc shell (`profile_rz` = `(z, r_in, r_out)`), closed on CNC cut ends."""
    bm = bmesh.new()
    full_360 = abs(ang1 - ang0) >= 359.5
    n_ang = segs if full_360 else segs + 1
    in_rings, out_rings = [], []
    for z, r_in, r_out in profile_rz:
        ri, ro = [], []
        for i in range(n_ang):
            a = math.radians(ang0 + (ang1 - ang0) * (i / float(segs)))
            ca, sa = math.cos(a), math.sin(a)
            ri.append(bm.verts.new((r_in * ca, r_in * sa, z)))
            ro.append(bm.verts.new((r_out * ca, r_out * sa, z)))
        in_rings.append(ri)
        out_rings.append(ro)

    inner_slot = 2 if mat_inner is not None else 0
    for k in range(len(profile_rz) - 1):
        for i in range(segs):
            i2 = (i + 1) % n_ang
            bm.faces.new((out_rings[k][i], out_rings[k][i2], out_rings[k + 1][i2], out_rings[k + 1][i])).material_index = 0
            bm.faces.new((in_rings[k][i2], in_rings[k][i], in_rings[k + 1][i], in_rings[k + 1][i2])).material_index = inner_slot
    for i in range(segs):
        i2 = (i + 1) % n_ang
        bm.faces.new((in_rings[0][i], in_rings[0][i2], out_rings[0][i2], out_rings[0][i])).material_index = 1
        bm.faces.new((out_rings[-1][i], out_rings[-1][i2], in_rings[-1][i2], in_rings[-1][i])).material_index = 1
    if not full_360:
        for k in range(len(profile_rz) - 1):
            bm.faces.new((in_rings[k][0], out_rings[k][0], out_rings[k + 1][0], in_rings[k + 1][0])).material_index = 1
            bm.faces.new((out_rings[k][-1], in_rings[k][-1], in_rings[k + 1][-1], out_rings[k + 1][-1])).material_index = 1
    mats_list = [mat_outer, mat_cut] + ([mat_inner] if mat_inner is not None else [])
    return _finish_mesh(name, bm, mats_list, col, parent, bevel_w=bevel_w)


def _build_curved_stencil(
    name: str, text: str, z_center: float, radius_m: float, char_size: float, mat: Any, col: Any, parent: Any,
    *, radius_fn: Any | None = None,
) -> Any:
    """Build flush curved physical 3D stencil lettering hugging the `-Y` rocket fairing (`Emission = 0.0`)."""
    fc = bpy.data.curves.new(name + "_Font", type="FONT")
    fc.body, fc.size, fc.align_x, fc.align_y = text, char_size, "CENTER", "CENTER"
    fc.extrude, fc.bevel_depth, fc.resolution_u = 0.0018, 0.0004, 4
    tmp = bpy.data.objects.new(name + "_Tmp", fc)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(fc, do_unlink=True)
    me.materials.append(mat)
    r_ref = float(radius_fn(z_center)) if radius_fn is not None else radius_m
    for v in me.vertices:
        z_v = z_center + v.co.y
        r_surf = float(radius_fn(z_v)) if radius_fn is not None else radius_m
        theta = -0.5 * math.pi + (v.co.x / max(0.2, r_ref))
        r = r_surf + v.co.z
        v.co = Vector((r * math.cos(theta), r * math.sin(theta), z_v))
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    return _link(col, obj, parent)


def _build_fairing_and_doors(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build solid CNC white fairing, seamless 360-deg aft skirt, roll bands, cable raceway, bolt flanges & stencils."""
    r_out, r_in, d_ang = C.R_HULL, C.R_HULL - 0.055, CUT_HALF_DEG - 0.8
    main_shell = _build_arc_shell(
        "Hero_Fairing_Main_Shell", [(-0.48, r_in, r_out), (0.45, r_in, r_out), (2.68, r_in, r_out), (4.46, r_in, r_out)],
        -90.0 + CUT_HALF_DEG, 270.0 - CUT_HALF_DEG, 56,
        mats["fairing_white"], mats["cnc_cutaway_bevel"], col, rkt_root, mat_inner=mats["hull_plates_structural"], bevel_w=0.005,
    )
    nose_prof = []
    for k in range(13):
        u = k / 12.0
        z = 4.466 + (C.FAIRING_TOP_Z - 4.466) * u
        ro = max(0.06, r_out * math.sqrt(max(0.0, 1.0 - (u * 0.96) ** 2.2)))
        nose_prof.append((z, max(0.02, ro - 0.048), ro))
    nose_cap = _build_arc_shell("Hero_Fairing_Nose_Cap", nose_prof, 0.0, 360.0, 56, mats["fairing_nose_coat"], mats["cnc_cutaway_bevel"], col, rkt_root, bevel_w=0.003)
    roll_top = _build_arc_shell("Hero_Fairing_RollStripe_Top", [(4.472, r_out + 0.002, r_out + 0.007), (4.545, r_out - 0.005, r_out + 0.002)], 0.0, 360.0, 56, mats["fairing_roll_stripe"], mats["fairing_roll_stripe"], col, rkt_root, bevel_w=0.0)
    roll_mid_m = _build_arc_shell("Hero_Fairing_RollBand_Main", [(2.66, r_out + 0.002, r_out + 0.007), (2.82, r_out + 0.002, r_out + 0.007)], -90.0 + CUT_HALF_DEG, 270.0 - CUT_HALF_DEG, 48, mats["fairing_roll_stripe"], mats["fairing_roll_stripe"], col, rkt_root, bevel_w=0.0)
    aft_skirt = _build_arc_shell("Hero_Aft_Skirt_Collar", [(-0.62, r_in + 0.01, r_out), (-0.486, r_in + 0.01, r_out)], -90.0 + CUT_HALF_DEG, 270.0 - CUT_HALF_DEG, 48, mats["hull_plates_structural"], mats["cnc_cutaway_bevel"], col, rkt_root, bevel_w=0.003)

    # External aluminum cable raceway spine (+X azimuth -20 deg) & machined titanium bolt flanges
    bm_ex = bmesh.new()
    az_r = math.radians(-20.0)
    ca, sa = math.cos(az_r), math.sin(az_r)
    ret_sp = bmesh.ops.create_cube(bm_ex, size=1.0)
    for v in ret_sp["verts"]:
        lx, ly, lz = v.co.x * 0.036 + (r_out + 0.014), v.co.y * 0.072, v.co.z * 4.86 + 1.98
        v.co = Vector((lx * ca - ly * sa, lx * sa + ly * ca, lz))
    for zf in (-0.46, 0.45, 2.64, 4.44):
        for j in range(28):
            a_deg = -90.0 + CUT_HALF_DEG + (360.0 - 2.0 * CUT_HALF_DEG) * (j / 27.0)
            ar = math.radians(a_deg)
            ret_b = bmesh.ops.create_cone(bm_ex, cap_ends=True, cap_tris=False, segments=6, radius1=0.014, radius2=0.014, depth=0.016)
            rm = Vector((math.cos(ar), math.sin(ar), 0.0)).to_track_quat("Z", "Y").to_matrix()
            for v in ret_b["verts"]:
                v.co = Vector(((r_out + 0.008) * math.cos(ar), (r_out + 0.008) * math.sin(ar), zf)) + (rm @ v.co)
    aero_ext = _finish_mesh("Hero_Fairing_Aero_Detail", bm_ex, [mats["titanium_alloy"]], col, rkt_root, bevel_w=0.002)

    door_root = bpy.data.objects.new("Hero_CutawayDoor_Root", None)
    _link(col, door_root, rkt_root)
    fairing_door = _build_arc_shell("Hero_Fairing_Cutaway_Door", [(-0.472, r_in + 0.004, r_out), (0.45, r_in + 0.004, r_out), (2.68, r_in + 0.004, r_out), (4.452, r_in + 0.004, r_out)], -90.0 - d_ang, -90.0 + d_ang, 32, mats["fairing_white"], mats["cnc_cutaway_bevel"], col, door_root, mat_inner=mats["hull_plates_structural"], bevel_w=0.004)
    aft_skirt_door = _build_arc_shell("Hero_Aft_Skirt_Door", [(-0.62, r_in + 0.014, r_out), (-0.486, r_in + 0.014, r_out)], -90.0 - d_ang, -90.0 + d_ang, 28, mats["hull_plates_structural"], mats["cnc_cutaway_bevel"], col, door_root, bevel_w=0.003)
    roll_mid_d = _build_arc_shell("Hero_Fairing_RollBand_Door", [(2.66, r_out + 0.002, r_out + 0.007), (2.82, r_out + 0.002, r_out + 0.007)], -90.0 - d_ang, -90.0 + d_ang, 28, mats["fairing_roll_stripe"], mats["fairing_roll_stripe"], col, door_root, bevel_w=0.0)
    flange_d = _build_arc_shell("Hero_Door_BoltFlange_Band", [(0.42, r_out + 0.002, r_out + 0.014), (0.48, r_out + 0.002, r_out + 0.014)], -90.0 - d_ang, -90.0 + d_ang, 28, mats["titanium_alloy"], mats["cnc_cutaway_bevel"], col, door_root, bevel_w=0.002)
    ch_door_prof = [(-1.632, 0.214, 0.276), (-1.56, 0.252, 0.315), (-1.45, 0.362, 0.425), (-1.32, 0.462, 0.520), (-0.82, 0.482, 0.540), (-0.72, 0.442, 0.505), (-0.652, 0.302, 0.380)]
    chamber_door = _build_arc_shell("Hero_Chamber_Cutaway_Door", ch_door_prof, -90.0 - 61.0, -90.0 + 61.0, 28, mats["titanium_alloy"], mats["cnc_cutaway_bevel"], col, door_root, bevel_w=0.003)
    stencil_main = _build_curved_stencil("Hero_Brand_Stencil_Main", C.BRAND_MARK, C.BRAND_LOCAL_OFFSET[2], r_out + 0.003, 0.165, mats["stencil_brand"], col, door_root)

    def _ogive_stencil_r(z_val: float) -> float:
        u = max(0.0, min(1.0, (z_val - 4.466) / (C.FAIRING_TOP_Z - 4.466)))
        return max(0.06, r_out * math.sqrt(max(0.0, 1.0 - (u * 0.96) ** 2.2))) + 0.003

    stencil_upper = _build_curved_stencil("Hero_Brand_Stencil_Upper", "GOYAL S MO // ORB-28", 4.65, r_out, 0.095, mats["stencil_brand"], col, rkt_root, radius_fn=_ogive_stencil_r)
    return {
        "main_shell": main_shell, "nose_cap": nose_cap, "roll_top": roll_top, "roll_mid_m": roll_mid_m,
        "aft_skirt": aft_skirt, "aero_ext": aero_ext, "door_root": door_root, "fairing_door": fairing_door,
        "chamber_door": chamber_door, "stencil_main": stencil_main, "stencil_upper": stencil_upper,
        "door_extras": [aft_skirt_door, roll_mid_d, flange_d],
    }


def _tank_profile(z0: float, z1: float, r_out: float, wall: float) -> list[tuple[float, float, float]]:
    dome, prof = 0.28, []
    for k in range(7):
        ang = -0.5 * math.pi + (0.5 * math.pi) * (k / 6.0)
        ro = max(0.18, r_out * math.cos(ang))
        prof.append(((z0 + dome) + dome * math.sin(ang), max(0.08, ro - wall), ro))
    prof.append((z1 - dome, r_out - wall, r_out))
    for k in range(1, 7):
        ang = (0.5 * math.pi) * (k / 6.0)
        ro = max(0.18, r_out * math.cos(ang))
        prof.append(((z1 - dome) + dome * math.sin(ang), max(0.08, ro - wall), ro))
    return prof


def _build_cryo_tanks(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build CNC-cutaway RP-1/LOX tanks with dark upper ullage, aluminum anti-slosh baffles & crisp white rime frost."""
    fuel_tank = _build_arc_shell(
        "Hero_Fuel_Tank_Cutaway", _tank_profile(C.FUEL_TANK_Z[0], C.FUEL_TANK_Z[1], 0.94, 0.032),
        -90.0 + 54.0, 270.0 - 54.0, 48, mats["cryo_tank_aluminum"], mats["cnc_cutaway_bevel"], col, rkt_root,
        mat_inner=mats["tank_ullage_dark"], bevel_w=0.004,
    )
    mli_band = _build_arc_shell(
        "Hero_Intertank_MLI_Band", [(2.58, 0.91, 0.96), (2.82, 0.91, 0.96)], -90.0 + 58.0, 270.0 - 58.0, 44,
        mats["mli_gold_foil"], mats["cnc_cutaway_bevel"], col, rkt_root, bevel_w=0.002,
    )
    lox_tank = _build_arc_shell(
        "Hero_LOX_Tank_Cutaway", _tank_profile(C.LOX_TANK_Z[0], C.LOX_TANK_Z[1], 0.94, 0.032),
        -90.0 + 54.0, 270.0 - 54.0, 48, mats["cryo_tank_aluminum"], mats["cnc_cutaway_bevel"], col, rkt_root,
        mat_inner=mats["tank_ullage_dark"], bevel_w=0.004,
    )

    # Internal machined aluminum anti-slosh ring baffles (visible in exposed upper ullage & through 0.90 translucent fluid!)
    bm_baf = bmesh.new()
    for zb in (1.32, 1.78, 2.22, 3.42, 3.82, 4.14):
        segs = 40
        r_in, r_out, dz = 0.802, 0.900, 0.014
        ang0, ang1 = -90.0 + 55.0, 270.0 - 55.0
        bi, bo, ti, to = [], [], [], []
        for i in range(segs + 1):
            a = math.radians(ang0 + (ang1 - ang0) * (i / float(segs)))
            ca, sa = math.cos(a), math.sin(a)
            bi.append(bm_baf.verts.new((r_in * ca, r_in * sa, zb - dz)))
            bo.append(bm_baf.verts.new((r_out * ca, r_out * sa, zb - dz)))
            ti.append(bm_baf.verts.new((r_in * ca, r_in * sa, zb + dz)))
            to.append(bm_baf.verts.new((r_out * ca, r_out * sa, zb + dz)))
        for i in range(segs):
            for q in ((bo[i], bo[i + 1], to[i + 1], to[i]), (bi[i + 1], bi[i], ti[i], ti[i + 1]), (ti[i], to[i], to[i + 1], ti[i + 1]), (bo[i], bi[i], bi[i + 1], bo[i + 1])):
                bm_baf.faces.new(q).material_index = 0
        bm_baf.faces.new((bi[0], bo[0], to[0], ti[0])).material_index = 1
        bm_baf.faces.new((bo[-1], bi[-1], ti[-1], to[-1])).material_index = 1
    baffles = _finish_mesh("Hero_Tank_AntiSlosh_Baffles", bm_baf, [mats["cryo_tank_aluminum"], mats["cnc_cutaway_bevel"]], col, rkt_root, bevel_w=0.0015)

    # Crisp white crystalline rime frost shell + sculpted rime crust ridges along BOTH LOX cutaway edges (clear of tank!)
    lox_frost = _build_arc_shell(
        "Hero_LOX_Frost_Crust", [(0.92, 0.948, 0.978), (1.35, 0.948, 0.986), (2.28, 0.948, 0.976)],
        -90.0 + 56.0, 270.0 - 56.0, 44, mats["cryo_lox_frost"], mats["cryo_ice_glaze"], col, rkt_root, bevel_w=0.003,
    )
    bm_fr = bmesh.new()
    for side_ang in (-90.0 + 56.8, 270.0 - 56.8):
        ar = math.radians(side_ang)
        ca, sa = math.cos(ar), math.sin(ar)
        for k in range(18):
            u = k / 17.0
            zf = 0.95 + 1.32 * u
            rad_blob = 0.017 + 0.009 * math.sin(k * 2.1 + side_ang)
            r_pos = 0.968 + 0.008 * math.cos(k * 1.7)
            ret = bmesh.ops.create_icosphere(bm_fr, subdivisions=2, radius=rad_blob)
            for v in ret["verts"]:
                v.co = Vector((r_pos * ca + v.co.x * 0.95, r_pos * sa + v.co.y * 0.95, zf + v.co.z * 2.1))
    frost_edges = _finish_mesh("Hero_LOX_Frost_Edge_Rime", bm_fr, [mats["cryo_lox_frost"]], col, rkt_root, bevel_w=0.0)

    intertank_ring = _build_arc_shell(
        "Hero_Intertank_Rib_Ring", [(0.65, 0.92, 1.03), (0.73, 0.92, 1.03)], -90.0 + 58.0, 270.0 - 58.0, 44,
        mats["intertank_rib_corrugated"], mats["cnc_cutaway_bevel"], col, rkt_root, bevel_w=0.002,
    )
    return {
        "fuel_tank": fuel_tank, "lox_tank": lox_tank, "lox_frost": lox_frost, "frost_edges": frost_edges,
        "baffles": baffles, "mli_band": mli_band, "intertank_ring": intertank_ring,
    }


def _build_copper_chamber_and_injector(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build copper chamber, 42 3D vertical brazed cooling ribs, hourglass throat, obsidian liner & injector."""
    ch_pts = [(-1.640, 0.212, 0.276), (-1.56, 0.25, 0.315), (-1.45, 0.36, 0.425), (-1.32, 0.46, 0.520), (-0.82, 0.48, 0.540), (-0.72, 0.44, 0.505), (-0.65, 0.30, 0.380)]
    chamber = _build_arc_shell("Hero_Copper_Chamber_Cutaway", ch_pts, -90.0 + 62.0, 270.0 - 62.0, 56, mats["titanium_alloy"], mats["cnc_cutaway_bevel"], col, rkt_root, mat_inner=mats["copper_cooling_channels"], bevel_w=0.004)
    # Warm oxidized copper backing liner tucked behind the 42 curved copper ribs (4mm clear of chamber inner wall -> 0 BVH overlap!)
    obs_pts = [(-1.54, 0.242, 0.246), (-1.45, 0.351, 0.355), (-1.32, 0.451, 0.455), (-0.84, 0.471, 0.475)]
    obsidian = _build_arc_shell("Hero_Chamber_Obsidian_Liner", obs_pts, -90.0 + 64.0, 270.0 - 64.0, 48, mats["chamber_copper_liner"], mats["chamber_copper_liner"], col, rkt_root, bevel_w=0.0)

    # 42 sleek 3D vertical machined brazed copper regenerative cooling ribs exposed cleanly IN FRONT of the backing liner
    bm_rib = bmesh.new()
    rib_prof = [(-1.640, 0.204), (-1.56, 0.233), (-1.45, 0.342), (-1.32, 0.442), (-0.82, 0.462), (-0.72, 0.425), (-0.66, 0.305)]
    n_ribs, tube_r = 42, 0.0056
    for j in range(n_ribs):
        a = math.radians(-90.0 + 64.5 + (231.0 * j / float(n_ribs - 1)))
        ca, sa, tx, ty = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        rings = []
        for z, r_c in rib_prof:
            ring = []
            for s in range(6):
                th = 2.0 * math.pi * s / 6.0
                dr, dt = tube_r * math.cos(th), tube_r * math.sin(th)
                ring.append(bm_rib.verts.new(((r_c + dr) * ca + dt * tx, (r_c + dr) * sa + dt * ty, z)))
            rings.append(ring)
        for k in range(len(rings) - 1):
            for s in range(6):
                s2 = (s + 1) % 6
                bm_rib.faces.new((rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]))
    cooling_ribs = _finish_mesh("Hero_Chamber_Copper_Cooling_Ribs", bm_rib, [mats["copper_cooling_channels"]], col, rkt_root, bevel_w=0.0)

    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.42, radius2=0.42, depth=0.065)
    for v in bm.verts:
        v.co.z += C.INJECTOR_Z
    for ring_r, n_noz in ((0.14, 8), (0.28, 16)):
        for j in range(n_noz):
            a = 2.0 * math.pi * j / n_noz
            ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.018, radius2=0.014, depth=0.04)
            for v in ret["verts"]:
                v.co += Vector((ring_r * math.cos(a), ring_r * math.sin(a), C.INJECTOR_Z - 0.045))
    injector = _finish_mesh("Hero_Injector_Plate", bm, [mats["copper_manifold"]], col, rkt_root, bevel_w=0.002)
    manifold_hoop = _build_arc_shell("Hero_Chamber_Copper_Manifold", [(-1.38, 0.546, 0.578), (-1.30, 0.546, 0.578)], -90.0 + 62.0, 270.0 - 62.0, 48, mats["copper_manifold"], mats["cnc_cutaway_bevel"], col, rkt_root, bevel_w=0.002)
    throat_collar = _build_arc_shell("Hero_Throat_Flange_Collar", [(-1.79, 0.258, 0.312), (-1.71, 0.236, 0.312), (-1.636, 0.214, 0.296)], -90.0 + 62.0, 270.0 - 62.0, 56, mats["titanium_alloy"], mats["cnc_cutaway_bevel"], col, rkt_root, mat_inner=mats["copper_cooling_channels"], bevel_w=0.002)
    return {"chamber": chamber, "obsidian_liner": obsidian, "cooling_ribs": cooling_ribs, "injector": injector, "manifold_hoop": manifold_hoop, "throat_collar": throat_collar}


def _build_spline_pipe(name: str, pts: list[tuple[float, float, float]], radius: float, mat: Any, col: Any, parent: Any) -> Any:
    cd = bpy.data.curves.new(name + "_Curve", type="CURVE")
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.resolution_u = "3D", radius, 6, 12
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        sp.points[i].co = (x, y, z, 1.0)
    sp.use_smooth = True
    cd.materials.append(mat)
    return _link(col, bpy.data.objects.new(name, cd), parent)


def _build_cryo_feedlines(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build continuous valve-to-volute cryogenic feedlines, LOX downcomer rime frost & regulator jumpers."""
    fuel_down = _build_spline_pipe(
        "Hero_Feedline_Fuel_Downcomer",
        [(-0.82, 0.30, 2.86), (-0.98, 0.34, 2.55), (-1.00, 0.31, 1.65), (-1.02, 0.26, 0.72), (-1.02, 0.22, 0.44), (-0.92, 0.14, 0.30), (-0.78, 0.06, 0.22), (-0.76, 0.04, 0.12), (-0.74, 0.03, 0.06)],
        0.036, mats["mli_gold_foil"], col, rkt_root,
    )
    fuel_disch = _build_spline_pipe("Hero_Feedline_Fuel_Discharge", [(-0.60, 0.03, -0.37), (-0.52, 0.04, -0.58), (-0.34, 0.04, -0.68), (-0.22, 0.02, -0.71)], 0.036, mats["copper_manifold"], col, rkt_root)
    lox_down = _build_spline_pipe(
        "Hero_Feedline_LOX_Downcomer",
        [(0.64, 0.22, 0.76), (0.86, 0.20, 0.44), (0.84, 0.12, 0.30), (0.78, 0.06, 0.22), (0.76, 0.04, 0.12), (0.74, 0.03, 0.06)],
        0.046, mats["turbopump_stainless"], col, rkt_root,
    )
    # Crisp white crystalline rime frost crust clinging to LOX downcomer (separate from cut["lox_frost"] BVH pair!)
    lox_down_frost = _build_spline_pipe(
        "Hero_LOX_Downcomer_Frost",
        [(0.67, 0.21, 0.72), (0.86, 0.20, 0.44), (0.84, 0.12, 0.30), (0.79, 0.07, 0.24)],
        0.054, mats["cryo_lox_frost"], col, rkt_root,
    )
    lox_disch = _build_spline_pipe("Hero_Feedline_LOX_Discharge", [(0.60, 0.03, -0.37), (0.52, 0.04, -0.58), (0.34, 0.04, -0.68), (0.22, 0.02, -0.71)], 0.038, mats["turbopump_stainless"], col, rkt_root)
    jump_f = _build_spline_pipe("Hero_Regulator_Jumper_Fuel", [(-0.08, -0.18, 0.12), (-0.36, -0.12, 0.11), (-0.68, 0.02, 0.08), (-0.75, 0.04, 0.08)], 0.017, mats["copper_manifold"], col, rkt_root)
    jump_l = _build_spline_pipe("Hero_Regulator_Jumper_LOX", [(0.08, -0.18, 0.12), (0.36, -0.12, 0.11), (0.68, 0.02, 0.08), (0.75, 0.04, 0.08)], 0.017, mats["turbopump_stainless"], col, rkt_root)
    gauge_line = _build_spline_pipe("Hero_Regulator_Gauge_Line", [(0.0, -0.18, 0.06), (0.0, -0.32, -0.04), (0.0, -0.40, -0.19)], 0.014, mats["gold_anodized_fittings"], col, rkt_root)
    return {
        "fuel_down": fuel_down, "fuel_disch": fuel_disch, "lox_down": lox_down, "lox_down_frost": lox_down_frost,
        "lox_disch": lox_disch, "reg_jumpers": [jump_f, jump_l, gauge_line], "impeller_wheels": [],
    }


def build_rocket_cutaway_structures(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Assemble all precision CNC cutaway shells, tanks, copper chamber, stencils & cryogenic feedlines."""
    out: dict[str, Any] = {}
    out.update(_build_fairing_and_doors(col, mats, rkt_root))
    out.update(_build_cryo_tanks(col, mats, rkt_root))
    out.update(_build_copper_chamber_and_injector(col, mats, rkt_root))
    out.update(_build_cryo_feedlines(col, mats, rkt_root))
    return out
