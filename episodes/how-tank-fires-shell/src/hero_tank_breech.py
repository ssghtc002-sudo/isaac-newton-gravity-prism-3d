"""hero_tank_breech.py — Dark Parkerized M256 Breech, Wedge Lock Pulse, Cutaway Firing Pin, Seamless Recoil Jacket & CARC Barrel (<= 330 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_tank_recoil as HTR  # noqa: E402
import studio_animation as SA  # noqa: E402
import tank_contract as C  # noqa: E402


def _add_bevel(obj: Any, width: float = 0.0025, segments: int = 2, angle_deg: float = 32.0) -> None:
    mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = float(width), int(segments), "ANGLE"
    mod.angle_limit, mod.harden_normals = math.radians(float(angle_deg)), False


def _set_smooth(mesh: Any) -> None:
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _build_annular_tube(
    name: str, stations: list[tuple[float, float, float]], a_deg0: float, a_deg1: float,
    n_arc: int, mats_list: list[Any], col: Any, parent: Any, full_circle: bool = False,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        mesh.materials.append(m)
    bm = bmesh.new()
    n_pts = n_arc if full_circle else (n_arc + 1)
    rings_in, rings_out = [], []
    for x, r_in, r_out in stations:
        ri, ro = [], []
        for j in range(n_pts):
            ang = math.radians(a_deg0 + (a_deg1 - a_deg0) * (j / float(n_arc)))
            ca, sa = math.cos(ang), math.sin(ang)
            ri.append(bm.verts.new((x, r_in * ca, r_in * sa)))
            ro.append(bm.verts.new((x, r_out * ca, r_out * sa)))
        rings_in.append(ri)
        rings_out.append(ro)
    cut_idx = 1 if len(mats_list) > 1 else 0
    bore_idx = 2 if len(mats_list) > 2 else cut_idx
    for i in range(len(stations) - 1):
        for j in range(n_arc):
            jn = (j + 1) % n_arc if full_circle else (j + 1)
            bm.faces.new((rings_out[i][j], rings_out[i + 1][j], rings_out[i + 1][jn], rings_out[i][jn])).material_index = 0
            bm.faces.new((rings_in[i][jn], rings_in[i + 1][jn], rings_in[i + 1][j], rings_in[i][j])).material_index = bore_idx
        if not full_circle:
            bm.faces.new((rings_in[i][n_arc], rings_out[i][n_arc], rings_out[i + 1][n_arc], rings_in[i + 1][n_arc])).material_index = cut_idx
            bm.faces.new((rings_out[i][0], rings_in[i][0], rings_in[i + 1][0], rings_out[i + 1][0])).material_index = cut_idx
    for j in range(n_arc):
        jn = (j + 1) % n_arc if full_circle else (j + 1)
        bm.faces.new((rings_out[0][j], rings_out[0][jn], rings_in[0][jn], rings_in[0][j])).material_index = cut_idx
        bm.faces.new((rings_in[-1][j], rings_in[-1][jn], rings_out[-1][jn], rings_out[-1][j])).material_index = cut_idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    _add_bevel(obj, width=0.0020, segments=2)
    return obj


def _make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: Any, col: Any, parent: Any, bevel_w: float = 0.005) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    if bevel_w > 0.0:
        _add_bevel(obj, width=bevel_w, segments=2)
    return obj


def _make_cyl_x(name: str, x0: float, x1: float, y: float, z: float, r: float, mat: Any, col: Any, parent: Any, segs: int = 48) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (x0 + x1), y, z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=(x1 - x0), matrix=xf)
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_recessed_bolt_y(name: str, x: float, y: float, z: float, r: float, depth: float, mat_bolt: Any, mat_wash: Any, col: Any, parent: Any) -> Any:
    """Machined counterbore washer + chamfered recessed hex bolt along -Y."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_bolt)
    mesh.materials.append(mat_wash)
    bm = bmesh.new()
    xf_w = Matrix.Translation((x, y + 0.0025, z)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    res_w = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=r * 1.48, radius2=r * 1.40, depth=0.0055, matrix=xf_w)
    for v in res_w["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    xf_h = Matrix.Translation((x, y - 0.0020, z)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r, radius2=r * 0.94, depth=depth, matrix=xf_h)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_operating_cam_lever(col: Any, mats: dict[str, Any], recoil_root: Any) -> None:
    """Detailed M256 breech operating cam hub, forged crank arm & knurled handle on -Y face."""
    dark, steel, chrome = mats["gunmetal_dark"], mats["breech_steel"], mats["chrome_piston"]
    # Cam hub mounted at upper-front corner of breechblock (X=0.025, Y=-0.184, Z=0.118)
    me = bpy.data.meshes.new("Breech_Operating_CamHub")
    me.materials.append(dark)
    bm = bmesh.new()
    xf = Matrix.Translation((0.025, -0.192, 0.118)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.028, radius2=0.024, depth=0.026, matrix=xf)
    bm.to_mesh(me)
    bm.free()
    _set_smooth(me)
    hub = bpy.data.objects.new("Breech_Operating_CamHub", me)
    hub.parent = recoil_root
    col.objects.link(hub)
    _make_box("Breech_Op_CrankArm", 0.014, 0.036, -0.208, -0.194, 0.112, 0.232, steel, col, recoil_root, 0.003)
    _make_cyl_x("Breech_Op_CamPin", 0.002, 0.048, -0.202, 0.228, 0.011, chrome, col, recoil_root, 24)


def _build_breech_ring_and_brand(col: Any, mats: dict[str, Any], recoil_root: Any) -> dict[str, Any]:
    """Build dark parkerized M256 forged breechblock, chamfered ribs, washers, operating cam & wedge pulse."""
    steel, dark, wedge_m = mats["breech_steel"], mats["gunmetal_dark"], mats["breech_wedge"]
    chrome, gold = mats["chrome_piston"], mats["gold_highlight"]
    upper = _make_box("Breech_Upper_Block", C.BREECH_REAR_X, C.BREECH_FRONT_X, -0.180, 0.180, 0.086, 0.215, steel, col, recoil_root, 0.008)
    _make_box("Breech_Upper_ChamferRib", C.BREECH_REAR_X + 0.022, C.BREECH_FRONT_X - 0.018, -0.184, 0.184, 0.205, 0.228, dark, col, recoil_root, 0.005)
    _make_box("Breech_Back_Wall", C.BREECH_REAR_X, 0.020, 0.088, 0.180, -0.090, 0.085, steel, col, recoil_root, 0.006)
    _make_box("Breech_Lower_Yoke_Rear", C.BREECH_REAR_X, -0.075, -0.160, 0.180, -0.198, -0.092, steel, col, recoil_root, 0.007)
    _make_box("Breech_Lower_Yoke_Front", 0.065, C.BREECH_FRONT_X, -0.160, 0.180, -0.198, -0.092, steel, col, recoil_root, 0.006)
    _make_box("Breech_Front_Collar", 0.020, C.BREECH_FRONT_X, 0.086, 0.182, -0.090, 0.085, steel, col, recoil_root, 0.005)
    # Slimmer forged rear lip (-0.340..-0.308) so "120MM M829A1" stencil sits 100% unobstructed at f=90!
    _make_box("Breech_Rear_Lip", C.BREECH_REAR_X, -0.308, -0.175, -0.088, -0.092, 0.086, dark, col, recoil_root, 0.005)
    # Machined recoil-guide cheeks & trough liner along X=-0.308..-0.068 (seals breech cleanly at f=320, leaves Z=-0.044..+0.044 open at f=90!)
    _make_box("Breech_GuideCheek_Top", -0.308, -0.068, -0.168, -0.084, 0.044, 0.088, steel, col, recoil_root, 0.004)
    _make_box("Breech_GuideCheek_Bot", -0.308, -0.068, -0.168, -0.084, -0.092, -0.044, steel, col, recoil_root, 0.004)
    _make_box("Breech_Wedge_SeatCheek", -0.084, -0.056, -0.168, -0.082, -0.092, 0.088, dark, col, recoil_root, 0.004)
    _make_box("Breech_Trough_BackGuide", -0.308, -0.070, 0.072, 0.092, -0.088, 0.086, dark, col, recoil_root, 0.003)
    _make_box("Breech_Trough_FloorTray", -0.308, -0.070, -0.084, 0.086, -0.092, -0.076, dark, col, recoil_root, 0.003)
    for bx in (-0.30, -0.19, -0.08, 0.03):
        _make_recessed_bolt_y(f"Breech_Bolt_Top_{bx:.2f}", bx, -0.182, 0.188, 0.011, 0.010, dark, steel, col, recoil_root)
    for bx in (-0.30, -0.20, -0.10):
        _make_recessed_bolt_y(f"Breech_Bolt_Bot_{bx:.2f}", bx, -0.162, -0.168, 0.011, 0.010, dark, steel, col, recoil_root)
    _build_operating_cam_lever(col, mats, recoil_root)

    # Physical 3D military engraving "GOYAL S MO 120MM" centered cleanly at (-0.155, -0.183, 0.148)
    curve = bpy.data.curves.new("Breech_Brand_Font", "FONT")
    curve.body, curve.align_x, curve.align_y = C.BRAND_MARK, "CENTER", "CENTER"
    curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.space_word = 0.021, 0.0020, 0.0004, 2, 1.35
    curve.materials.append(mats["stencil_brand"])
    brand_obj = bpy.data.objects.new("Breech_Brand_Engraving", curve)
    brand_obj.location, brand_obj.rotation_euler, brand_obj.parent = C.BRAND_POS, (math.pi * 0.5, 0.0, 0.0), recoil_root
    col.objects.link(brand_obj)

    # Sliding forged steel breech wedge spanning full viewing window (X=-0.305..0.026) with machined ribs & firing-pin pocket
    wedge_root = bpy.data.objects.new("Breech_Wedge_Root", None)
    wedge_root.parent, wedge_root.location = recoil_root, (0.0, 0.0, C.BREECH_WEDGE_OPEN_Z)
    col.objects.link(wedge_root)
    _make_box("Breech_Wedge_Main", -0.305, 0.026, -0.082, 0.084, -0.086, 0.086, wedge_m, col, wedge_root, 0.006)
    for rx_i, rx_c in enumerate((-0.260, -0.195, -0.130)):
        _make_box(f"Breech_Wedge_SlideRib_{rx_i}", rx_c - 0.008, rx_c + 0.008, -0.087, -0.080, -0.078, 0.078, dark, col, wedge_root, 0.002)
    _make_recessed_bolt_y("Breech_Wedge_LockBolt", -0.228, -0.084, 0.000, 0.010, 0.008, dark, steel, col, wedge_root)
    # Upper/lower front pocket lips around electric firing pin (leaves open -Y cutaway pocket at X=0.026..0.056!)
    _make_box("Breech_Wedge_FrontTop", 0.024, 0.054, -0.078, 0.084, 0.032, 0.086, wedge_m, col, wedge_root, 0.004)
    _make_box("Breech_Wedge_FrontBot", 0.024, 0.054, -0.078, 0.084, -0.086, -0.032, wedge_m, col, wedge_root, 0.004)
    _make_box("Breech_Wedge_FrontBack", 0.024, 0.054, 0.024, 0.084, -0.034, 0.034, dark, col, wedge_root, 0.003)
    _make_box("Breech_Wedge_GuideRail", -0.088, 0.024, -0.088, 0.086, -0.082, 0.076, dark, col, wedge_root, 0.003)
    # Exposed electric firing pin electrode & ceramic insulator collar inside front cutaway pocket
    _make_cyl_x("Breech_FiringPin_Insulator", 0.024, 0.048, 0.0, 0.0, 0.024, dark, col, wedge_root, 32)
    _make_cyl_x("Breech_Electric_FiringPin", 0.040, 0.062, 0.0, 0.0, 0.013, gold, col, wedge_root, 32)

    extract_root = bpy.data.objects.new("Breech_Extractor_Root", None)
    extract_root.parent, extract_root.location = recoil_root, (C.CHAMBER_START_X - 0.01, 0.0, 0.0)
    col.objects.link(extract_root)
    for sign, tag in ((-1.0, "Bot"), (1.0, "Top")):
        _make_box(f"Extractor_Lever_{tag}", -0.045, 0.018, 0.052, 0.096, sign * 0.068 - 0.012, sign * 0.068 + 0.012, chrome, col, extract_root, 0.002)
    return {"upper": upper, "brand": brand_obj, "wedge_root": wedge_root, "extract_root": extract_root}


def _build_smoothbore_and_cutaway(col: Any, mats: dict[str, Any], recoil_root: Any) -> dict[str, Any]:
    """Build 64-seg chamber cutaway, seamless dark gunmetal interior recoil jacket & matte CARC exterior barrel."""
    steel, chrome, dark, bore = mats["breech_steel"], mats["chrome_piston"], mats["gunmetal_dark"], mats["bore_steel"]
    bore_dark, clamp_m = mats["barrel_bore_dark"], mats["barrel_clamp_matte"]
    chamber_st = [
        (0.080, 0.082, 0.148), (0.220, 0.080, 0.146), (0.250, 0.079, 0.130),
        (0.580, 0.075, 0.126), (0.660, 0.060, 0.120), (0.760, 0.060, 0.108),
    ]
    cutaway = _build_annular_tube(
        "Cannon_Chamber_Cutaway", chamber_st, -84.0, 84.0, 48, [steel, chrome, bore_dark], col, recoil_root, False
    )
    # Interior dark parkerized recoil sleeve (X=0.755..1.740) with 4 machined collar grooves & 4 axial guide ribs
    jacket_st = [
        (0.755, 0.060, 0.108), (0.830, 0.060, 0.108), (0.838, 0.060, 0.101), (0.856, 0.060, 0.101), (0.864, 0.060, 0.107),
        (1.090, 0.060, 0.107), (1.098, 0.060, 0.100), (1.116, 0.060, 0.100), (1.124, 0.060, 0.106),
        (1.350, 0.060, 0.106), (1.358, 0.060, 0.099), (1.376, 0.060, 0.099), (1.384, 0.060, 0.105),
        (1.610, 0.060, 0.105), (1.618, 0.060, 0.099), (1.636, 0.060, 0.099), (1.644, 0.060, 0.104), (1.740, 0.060, 0.104),
    ]
    _build_annular_tube("Cannon_Recoil_Jacket", jacket_st, 0.0, 360.0, 64, [mats["recoil_jacket"], dark, bore_dark], col, recoil_root, True)
    rib_me = bpy.data.meshes.new("Cannon_Recoil_GuideRibs")
    rib_me.materials.append(dark)
    bm_r = bmesh.new()
    for deg in (-50.0, -18.0, 18.0, 50.0):
        ang = math.radians(deg)
        xf = Matrix.Translation((1.24, -0.107 * math.cos(ang), 0.107 * math.sin(ang))) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Diagonal((0.94, 0.011, 0.014, 1.0))
        bmesh.ops.create_cube(bm_r, size=1.0, matrix=xf)
    for gx in (0.885, 1.145, 1.405, 1.665):
        xf_c = Matrix.Translation((gx, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=48, radius1=0.111, radius2=0.111, depth=0.022, matrix=xf_c)
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0016, segments=2, affect="EDGES")
    bm_r.to_mesh(rib_me); bm_r.free()
    rib_obj = bpy.data.objects.new("Cannon_Recoil_GuideRibs", rib_me)
    rib_obj.parent = recoil_root; col.objects.link(rib_obj)

    # Exterior matte CARC desert-tan painted steel L/44 barrel (X=1.720..5.280 -> ZERO bamboo wood grain!)
    barrel_st = [
        (1.720, 0.060, 0.104), (3.480, 0.060, 0.102), (3.580, 0.060, 0.152), (4.160, 0.060, 0.152),
        (4.260, 0.060, 0.100), (4.850, 0.060, 0.098), (5.140, 0.060, 0.098), (5.165, 0.060, 0.108), (C.MUZZLE_X, 0.060, 0.108),
    ]
    barrel = _build_annular_tube("Cannon_Smoothbore_L44", barrel_st, 0.0, 360.0, 64, [mats["armor_tan"], clamp_m, bore], col, recoil_root, True)
    # Matte dark gunmetal MRS mast & thermal shroud clamps (ZERO shiny chrome sky rings!)
    _make_box("Muzzle_MRS_Base", 5.14, 5.25, -0.024, 0.024, 0.104, 0.132, clamp_m, col, recoil_root, 0.002)
    _make_box("Muzzle_MRS_Mast", 5.17, 5.22, -0.015, 0.015, 0.128, 0.245, clamp_m, col, recoil_root, 0.002)
    _make_box("Muzzle_MRS_Head", 5.15, 5.24, -0.022, 0.022, 0.235, 0.275, clamp_m, col, recoil_root, 0.002)
    _make_cyl_x("Muzzle_Dark_Collar", 5.235, C.MUZZLE_X + 0.004, 0.0, 0.0, 0.111, clamp_m, col, recoil_root, 64)
    for cx, rad in ((2.55, 0.108), (3.56, 0.156), (3.87, 0.157), (4.18, 0.156), (4.65, 0.105), (5.05, 0.105)):
        _make_cyl_x(f"Shroud_Clamp_{cx:.2f}", cx - 0.020, cx + 0.020, 0.0, 0.0, rad, clamp_m, col, recoil_root, 48)
    return {"cutaway": cutaway, "barrel": barrel}


def _animate_breech_and_recoil(
    recoil_root: Any, wedge_root: Any, extract_root: Any, recoil_parts: dict[str, Any], local_roots: dict[str, Any], mats: dict[str, Any],
) -> None:
    dense = ((262, 355), (680, 922), (916, 970), (1184, 1345), (1424, 1586), (1610, 1690))
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=dense)
    breech_local = local_roots.get("breech")
    hyd_l, hyd_r = recoil_parts["hyd_fluid_l"], recoil_parts["hyd_fluid_r"]
    nitro_gas, gauge_pointer = recoil_parts["nitro_gas"], recoil_parts["gauge_pointer"]
    hyd_chevrons = recoil_parts.get("hyd_chevrons", [])

    for fi in kfs:
        f = float(fi)
        rx, wz = C.breech_recoil_x(f), C.breech_wedge_z(f)
        recoil_root.location = (rx, 0.0, 0.0)
        recoil_root.keyframe_insert("location", frame=fi)
        if breech_local is not None:
            breech_local.location = (rx, 0.0, 0.0)
            breech_local.keyframe_insert("location", frame=fi)
        wedge_root.location = (0.0, 0.0, wz)
        wedge_root.keyframe_insert("location", frame=fi)

        px = HTR.PISTON_REST_X + rx
        len_l = max(0.06, (px - 0.044) - (HTR.CYL_X0 + 0.024))
        len_r = max(0.06, (HTR.CYL_X1 - 0.024) - (px + 0.044))
        hyd_l.scale = (len_l, 1.0, 1.0)
        hyd_r.scale = (len_r, 1.0, 1.0)
        nitro_gas.scale = (max(0.06, (px - 0.038) - (HTR.CYL_X0 + 0.024)), 1.0, 1.0)
        for obj in (hyd_l, hyd_r, nitro_gas):
            obj.keyframe_insert("scale", frame=fi)
        # 3 rigid unscaled chevrons strictly inside [CYL_X0+0.06 .. px-0.08] (ZERO squashing or piston clipping!)
        cx_lo, cx_hi = HTR.CYL_X0 + 0.06, max(HTR.CYL_X0 + 0.14, px - 0.08)
        for k, chev in enumerate(hyd_chevrons):
            u_c = k / max(1.0, float(len(hyd_chevrons) - 1))
            chev.location = (C.lerp(cx_lo, cx_hi, u_c), HTR.NITRO_Y, HTR.NITRO_Z)
            chev.keyframe_insert("location", frame=fi)

        ext_kick = 0.0
        if 1656 <= fi <= 1690:
            u = C.clamp((f - 1656.0) / 14.0, 0.0, 1.0) if fi <= 1670 else C.clamp(1.0 - (f - 1670.0) / 20.0, 0.0, 1.0)
            ext_kick = -0.042 * u
        extract_root.location = (C.CHAMBER_START_X - 0.01 + ext_kick, 0.0, 0.0)
        extract_root.keyframe_insert("location", frame=fi)

        if gauge_pointer is not None:
            p_norm = max(C.chamber_pressure_psi(f) / 80000.0, C.hydraulic_compression(f))
            gauge_pointer.rotation_mode = "XYZ"
            # Positive +X rotation sweeps CLOCKWISE (0 bar @ 7 o'clock -> ~100 bar @ f=810 -> ~345 bar redline @ f=1265 -> 400 bar @ 5 o'clock)
            gauge_pointer.rotation_euler = (math.radians(300.0 * p_norm), 0.0, 0.0)
            gauge_pointer.keyframe_insert("rotation_euler", frame=fi)

    blocks = [recoil_root, wedge_root, extract_root, hyd_l, hyd_r, nitro_gas] + list(hyd_chevrons)
    if gauge_pointer is not None:
        blocks.append(gauge_pointer)
    if breech_local is not None:
        blocks.append(breech_local)
    SA.set_fcurve_interp(blocks, interp="BEZIER", handle_type="AUTO_CLAMPED")


def build_hero_tank_breech(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    cradle_root = bpy.data.objects.new("Tank_Cradle_Root", None)
    recoil_root = bpy.data.objects.new("Tank_Recoil_Root", None)
    col.objects.link(cradle_root)
    col.objects.link(recoil_root)
    breech = _build_breech_ring_and_brand(col, mats, recoil_root)
    barrel = _build_smoothbore_and_cutaway(col, mats, recoil_root)
    recoil = HTR.build_recoil_and_nitrogen(col, mats, cradle_root, recoil_root)
    basket = HTR.build_stub_catcher_basket(col, mats, cradle_root)
    _animate_breech_and_recoil(recoil_root, breech["wedge_root"], breech["extract_root"], recoil, local_roots, mats)

    int_wins = ((1, 918), (1176, C.TOTAL_FRAMES))
    for obj in [cradle_root] + list(cradle_root.children_recursive):
        SA.keyframe_visibility(obj, int_wins, total_frames=C.TOTAL_FRAMES)
    for obj in recoil_root.children_recursive:
        if not obj.name.startswith(("Cannon_Smoothbore", "Muzzle_", "Shroud_Clamp")):
            SA.keyframe_visibility(obj, int_wins, total_frames=C.TOTAL_FRAMES)

    print("[Hero_Tank_Breech] Built dark parkerized breech, wedge lock pulse, recoil jacket & CARC barrel.", flush=True)
    return {
        "cradle_root": cradle_root, "recoil_root": recoil_root, "wedge_root": breech["wedge_root"],
        "brand": breech["brand"], "cutaway": barrel["cutaway"], "barrel": barrel["barrel"],
        "basket": basket, "gauge_pointer": recoil["gauge_pointer"],
    }
