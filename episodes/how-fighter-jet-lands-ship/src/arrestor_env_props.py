"""arrestor_env_props.py — Carrier Freeboard, Bolted Port Catwalk, Tapered Bow, Padeyes & Mk 7 Coaming (Ep #17, <= 295 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0

VEC3 = tuple[float, float, float]
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0), 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def _add_cyl(bm: Any, r0: float, r1: float, length: float, segs: int, loc: VEC3, rot_deg: VEC3 = (0.0, 0.0, 0.0)) -> None:
    m = Matrix.Translation(loc) @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=m)


def _finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); col.objects.link(obj); obj.parent = parent
    return obj


def add_parked_f14_gear_and_chocks(col: Any, f14_list: list[Any], mats: dict[str, Any], f14_z_lift: float) -> tuple[list[Any], list[Any]]:
    """Add grounded 3-point landing gear under each parked F-14 (`Z=DECK_Z`) & flush yellow wheel chocks."""
    bpy.context.view_layer.update()
    gear_objs: list[Any] = []
    chock_specs: list[tuple[str, VEC3, float]] = []
    z_deck_l = -f14_z_lift
    for idx, f14 in enumerate(f14_list, start=1):
        bm_st, bm_ch, bm_tr, bm_hb = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
        r_m, z_am = 0.44, z_deck_l + 0.44
        for sx in (-2.42, 2.42):
            _add_cyl(bm_st, 0.095, 0.11, 1.05, 16, (sx, -1.55, z_am + 0.92))
            _add_cyl(bm_ch, 0.068, 0.068, 0.62, 16, (sx, -1.55, z_am + 0.30))
            _add_cyl(bm_st, 0.055, 0.055, 1.15, 12, (sx * 0.88, -1.00, z_am + 0.65), (42.0, 0.0, 0.0))
            _add_cyl(bm_tr, r_m, r_m, 0.36, 24, (sx, -1.55, z_am), (0.0, 90.0, 0.0))
            _add_cyl(bm_hb, r_m * 0.52, r_m * 0.52, 0.38, 18, (sx, -1.55, z_am), (0.0, 90.0, 0.0))
        r_n, z_an = 0.28, z_deck_l + 0.28
        _add_cyl(bm_st, 0.085, 0.095, 1.05, 16, (0.0, 5.25, z_an + 0.88))
        _add_cyl(bm_ch, 0.060, 0.060, 0.54, 16, (0.0, 5.25, z_an + 0.26))
        _add_cyl(bm_st, 0.048, 0.048, 0.96, 12, (0.0, 5.65, z_an + 0.62), (-36.0, 0.0, 0.0))
        _add_cyl(bm_st, 0.045, 0.045, 0.56, 12, (0.0, 5.25, z_an), (0.0, 90.0, 0.0))
        for nx in (-0.22, 0.22):
            _add_cyl(bm_tr, r_n, r_n, 0.20, 20, (nx, 5.25, z_an), (0.0, 90.0, 0.0))
            _add_cyl(bm_hb, r_n * 0.52, r_n * 0.52, 0.22, 16, (nx, 5.25, z_an), (0.0, 90.0, 0.0))
        gear_objs.extend([
            _finish_bm(col, f"Env_F14_{idx:02d}_GearStruts", bm_st, mats["jet_airframe_dark"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearChrome", bm_ch, mats["oleo_chrome"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearTires", bm_tr, mats["jet_tire_rubber"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearHubs", bm_hb, mats["jet_wheel_hub"], f14, smooth=True),
        ])
        mw, rot_z = f14.matrix_world, math.degrees(f14.rotation_euler.z)
        for tag, lx, ly in (("MainL_F", 2.42, -1.55 + r_m + 0.16), ("MainR_F", -2.42, -1.55 + r_m + 0.16), ("Nose_F", 0.0, 5.25 + r_n + 0.16)):
            wp = mw @ Vector((lx, ly, z_deck_l))
            chock_specs.append((f"Env_WheelChock_F14_{idx:02d}_{tag}", (wp.x, wp.y, 0.0), rot_z))
    chock_objs: list[Any] = []
    cpath = ASSETS_DIR / "aircraft_wheel_chock.glb"
    if cpath.is_file() and chock_specs:
        nm0, loc0, rz0 = chock_specs[0]
        base = cc0.import_3d_asset(cpath, root_name=nm0, collection=col, ground_z0=True)
        base.location, base.scale, base.rotation_euler = Vector(loc0), (1.05, 1.05, 1.05), Euler((0.0, 0.0, math.radians(rz0)), "XYZ")
        stack = [base]
        while stack:
            cur = stack.pop(); stack.extend(cur.children)
            if cur.type == "MESH" and cur.data is not None:
                if cur.data.materials:
                    for i in range(len(cur.data.materials)): cur.data.materials[i] = mats["wheel_chock_yellow"]
                else:
                    cur.data.materials.append(mats["wheel_chock_yellow"])
        chock_objs.append(base)
        for nm, loc, rz in chock_specs[1:]:
            dup = bpy.data.objects.new(nm, None)
            dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.12
            dup.location, dup.scale, dup.rotation_euler = Vector(loc), (1.05, 1.05, 1.05), Euler((0.0, 0.0, math.radians(rz)), "XYZ")
            col.objects.link(dup)
            for ch in base.children:
                cp = ch.copy(); cp.name, cp.parent = f"{nm}_{ch.name}", dup; col.objects.link(cp)
            chock_objs.append(dup)
    return gear_objs, chock_objs


def build_carrier_freeboard_and_catwalk(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build solid Port (+14.8m) & Starboard (-54.5m) freeboard, starboard island sponson, tapered bow & bolted port catwalk beam."""
    bm_hull, bm_cat, bm_ribs, bm_boot = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    x0, x_mid, x_bow, y_port, y_stbd, z_top, z_sea = -32.0, 232.0, 335.0, 14.8, -54.5, -0.36, -18.5
    # 1. PORT (+Y = +14.8m) armored freeboard wall, sloped flare, buttress ribs & waterline boot
    _add_box(bm_hull, x0, x_mid, y_port - 0.60, y_port + 0.18, -4.00, z_top)
    _add_box(bm_hull, x0 + 3.2, x_mid, y_port - 2.45, y_port - 0.60, -7.40, -3.60)
    _add_box(bm_hull, x0 + 3.6, x_mid, y_port - 3.20, y_port - 1.80, z_sea, -7.00)
    _add_box(bm_boot, x0 + 3.4, x_mid, y_port - 3.25, y_port - 1.68, z_sea - 0.20, z_sea + 2.60)
    for bx in range(-28, 232, 10):
        _add_box(bm_hull, float(bx) - 0.38, float(bx) + 0.38, y_port - 2.60, y_port + 0.14, -7.40, z_top)
    # 2. STARBOARD (-Y = -54.5m) armored freeboard wall + MASSIVE solid steel Island Sponson beneath CVN-68 island!
    _add_box(bm_hull, x0, x_mid, y_stbd - 0.25, y_stbd + 1.40, z_sea, z_top)
    _add_box(bm_hull, 145.0, 196.0, y_stbd - 0.25, -26.5, z_sea, z_top)  # Solid armored island foundation sponson!
    _add_box(bm_boot, x0, x_mid, y_stbd - 0.30, y_stbd + 1.45, z_sea - 0.20, z_sea + 2.60)
    for bx in range(-20, 232, 12):
        _add_box(bm_hull, float(bx) - 0.42, float(bx) + 0.42, y_stbd - 0.32, y_stbd + 1.60, -8.50, z_top)
    # 3. Tapered Nimitz bow hull section (X=232..335) & stern overhang transom
    _add_box(bm_hull, x_mid, x_bow, -44.0, -4.0, z_sea, z_top)
    _add_box(bm_boot, x_mid, x_bow, -44.1, -3.9, z_sea - 0.20, z_sea + 2.60)
    _add_box(bm_hull, x0, x0 + 3.80, y_stbd, y_port, -4.40, z_top)
    _add_box(bm_hull, x0 + 3.60, x0 + 5.20, y_stbd, y_port - 1.80, z_sea, -4.20)
    _add_box(bm_boot, x0 + 3.45, x0 + 5.25, y_stbd, y_port - 1.68, z_sea - 0.20, z_sea + 2.60)
    _add_box(bm_cat, x0 + 1.20, x0 + 3.70, y_stbd + 1.5, y_port - 1.80, -5.65, -5.20)
    for gy in range(-52, 14, 5):
        _add_box(bm_hull, x0 + 0.25, x0 + 3.90, float(gy) - 0.24, float(gy) + 0.24, -6.20, z_top)
    # 4. Detailed PORT (+Y = +14.8..+16.25) foreground catwalk beam (visible in f=1872!) with I-beam coaming, bolted ribs & safety netting!
    _add_box(bm_cat, x0 - 1.30, x_mid, y_port, y_port + 1.42, -1.12, -0.92)  # Catwalk floor plate
    _add_box(bm_cat, x0 - 1.30, x_mid, y_port + 1.34, y_port + 1.52, -0.46, -0.02)  # Outer I-beam web
    _add_box(bm_cat, x0 - 1.30, x_mid, y_port + 1.24, y_port + 1.62, -0.08, 0.01)   # Top machined flange lip
    _add_box(bm_cat, x0 - 1.30, x_mid, y_port + 1.24, y_port + 1.62, -0.52, -0.44)  # Bottom machined flange lip
    _add_box(bm_cat, x0 - 1.30, x0, y_stbd, y_port + 1.42, -1.12, -0.92)  # Stern catwalk
    for rz in (-0.58, -0.22):
        _add_box(bm_cat, x0 - 1.35, x0 - 1.25, y_stbd, y_port + 1.42, rz - 0.03, rz + 0.03)
    # Dense bolted gusset ribs + hex bolts along port catwalk beam (especially crisp in f=1872 X=96..136!)
    for rx in range(-30, 232, 3):
        fx = float(rx)
        _add_box(bm_ribs, fx - 0.055, fx + 0.055, y_port + 1.26, y_port + 1.60, -0.46, -0.06)
        _add_box(bm_cat, fx - 0.045, fx + 0.045, y_port + 1.38, y_port + 1.48, -1.12, -0.08)
        m_arm = Matrix.Translation((fx, y_port + 2.15, -0.48)) @ Euler((math.radians(22.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_cat, size=1.0, matrix=m_arm @ Matrix.Diagonal((0.055, 1.42, 0.048, 1.0)))
    for rx in range(96, 144, 1):
        fx = float(rx)
        _add_box(bm_ribs, fx - 0.038, fx + 0.038, y_port + 1.28, y_port + 1.62, -0.46, -0.06)
        for bz in (-0.14, -0.26, -0.38):
            _add_cyl(bm_ribs, 0.022, 0.022, 0.06, 6, (fx + 0.35, y_port + 1.54, bz), (90.0, 0.0, 0.0))
    for dy_n, dz_n in ((1.82, -0.36), (2.22, -0.20), (2.62, -0.04)):
        _add_box(bm_cat, x0 - 1.30, x_mid, y_port + dy_n - 0.022, y_port + dy_n + 0.022, dz_n - 0.022, dz_n + 0.022)
    for ny in range(-52, 14, 5):
        _add_box(bm_cat, x0 - 1.36, x0 - 1.26, float(ny) - 0.05, float(ny) + 0.05, -1.12, -0.14)
    return [
        _finish_bm(col, "Env_Carrier_FreeboardHull", bm_hull, mats.get("carrier_hull_grey"), None, smooth=False),
        _finish_bm(col, "Env_Carrier_DeckEdgeCatwalk", bm_cat, mats.get("catwalk_treadplate"), None, smooth=False),
        _finish_bm(col, "Env_Carrier_CatwalkBoltedRibs", bm_ribs, mats.get("mk7_sheave_castiron"), None, smooth=False),
        _finish_bm(col, "Env_Carrier_WaterlineBoot", bm_boot, mats.get("jet_tire_rubber"), None, smooth=False),
    ]


def build_deck_padeyes(col: Any, mats: dict[str, Any]) -> Any:
    """Build recessed circular US Navy flight-deck tie-down padeyes extending forward across bow (`X=-24..288`)."""
    bm = bmesh.new()
    for px in range(-24, 290, 6):
        fx = float(px)
        ys = (-9.6, -6.0, -2.4, 2.4, 6.0, 9.6) if px < 228 else (-34.0, -26.0, -18.0, -10.0)
        for py in ys:
            _add_cyl(bm, 0.115, 0.115, 0.0022, 12, (fx, py, 0.0012))
            _add_box(bm, fx - 0.095, fx + 0.095, py - 0.018, py + 0.018, 0.0018, 0.0032)
    return _finish_bm(col, "Env_Deck_TieDown_Padeyes", bm, mats.get("padeye_steel", mats["jet_airframe_dark"]), None, smooth=False)


def build_mk7_connected_piping(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build floor-cradled accumulators & flanged manifold pipes routed cleanly into aft end-cap X=17.58/+Y (ZERO cutaway crossing)."""
    bm_p, bm_f, bm_b = bmesh.new(), bmesh.new(), bmesh.new()
    for tz in (-4.95, -3.85):
        _add_cyl(bm_p, 0.36, 0.36, 5.6, 28, (21.5, 2.65, tz), (0.0, 90.0, 0.0))
        for ex in (18.7, 24.3):
            _add_cyl(bm_f, 0.40, 0.40, 0.14, 24, (ex, 2.65, tz), (0.0, 90.0, 0.0))
    for cx in (19.6, 23.4):
        _add_box(bm_f, cx - 0.16, cx + 0.16, 2.15, 3.15, -6.20, -3.85)
    for px, py0, py1, pz in ((17.58, 0.36, 5.05, -3.85), (24.65, 0.40, 5.05, -4.95)):
        _add_cyl(bm_p, 0.095, 0.095, py1 - py0, 20, (px, 0.5 * (py0 + py1), pz), (90.0, 0.0, 0.0))
        for fy in (0.75, 1.45, 2.10, 3.25, 4.65):
            _add_cyl(bm_f, 0.145, 0.145, 0.08, 18, (px, fy, pz), (90.0, 0.0, 0.0))
    _add_cyl(bm_p, 0.095, 0.095, 0.44, 18, (17.58, 0.18, -4.12), (90.0, 0.0, 0.0))
    _add_cyl(bm_p, 0.095, 0.095, 0.36, 18, (17.58, 0.36, -3.98))
    _add_cyl(bm_p, 0.090, 0.090, 1.18, 18, (18.14, 2.65, -3.85), (0.0, 90.0, 0.0))
    _add_cyl(bm_p, 0.095, 0.095, 0.48, 18, (24.65, 0.20, -4.95), (90.0, 0.0, 0.0))
    _add_cyl(bm_p, 0.095, 0.095, 0.46, 18, (24.65, 0.0, -4.74))
    for rx in (18.75, 24.30):
        _add_cyl(bm_p, 0.085, 0.085, 1.18, 18, (rx, 2.65, -4.40))
    _add_cyl(bm_p, 0.075, 0.075, 6.40, 18, (21.5, 1.95, -3.85), (0.0, 90.0, 0.0))
    for gx in (19.4, 23.6):
        _add_cyl(bm_b, 0.042, 0.042, 0.42, 14, (gx, 1.95, -3.64))
    return [
        _finish_bm(col, "Env_Mk7_ConnectedManifoldPipes", bm_p, mats["mk7_navy_machinery"], None, smooth=True),
        _finish_bm(col, "Env_Mk7_PipeFlangesAndCradles", bm_f, mats["mk7_sheave_castiron"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_GaugeRiserStalks", bm_b, mats["mk7_brass_valve"], None, smooth=True),
    ]


def make_tapered_flight_deck(col: Any, mat: Any, stern_x: float, deck_z: float) -> Any:
    """Build authentic 367m USS Nimitz flight deck (`X=-32..335, Y=-54.5..+14.8`) with tapered bow (ZERO flat cutoff!)."""
    bm = bmesh.new()
    poly_xy = (
        (stern_x, -54.5), (232.0, -54.5), (278.0, -49.0), (335.0, -37.5),
        (335.0, -7.5), (275.0, 2.5), (232.0, 14.8), (stern_x, 14.8),
    )
    z_bot, z_top = -0.40, deck_z
    v_bot = [bm.verts.new((x, y, z_bot)) for x, y in poly_xy]
    v_top = [bm.verts.new((x, y, z_top)) for x, y in poly_xy]
    bm.faces.new(list(reversed(v_bot))); bm.faces.new(v_top)
    n = len(poly_xy)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        nf = face.normal
        for loop in face.loops:
            co = loop.vert.co
            u, v = (co.x, co.y) if abs(nf.z) > 0.6 else ((co.y, co.z) if abs(nf.x) > 0.6 else (co.x, co.z))
            loop[uv_l].uv = (u * 0.42, v * 0.42)
    me = bpy.data.meshes.new("Env_Carrier_FlightDeck_Slab")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Env_Carrier_FlightDeck_Slab", me); col.objects.link(obj)
    return obj


def build_mk7_floor_and_girders(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Machined steel I-beam deck thickness coaming framing X=12.4..38.2, Y=-5.4..+5.0 cutaway + right-floor catwalk/conduits."""
    bm_st, bm_bev, bm_gr, bm_yl, bm_bk = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    def _coam_x(xa: float, xb: float, yc: float) -> None:
        _add_box(bm_bev, xa, xb, yc - 0.22, yc + 0.22, -0.09, -0.008)
        _add_box(bm_st, xa, xb, yc - 0.10, yc + 0.10, -0.44, -0.09)
        _add_box(bm_st, xa, xb, yc - 0.22, yc + 0.22, -0.52, -0.44)
        _add_box(bm_st, xa, xb, yc - 0.06, yc + 0.06, -0.82, -0.52)
        _add_box(bm_st, xa, xb, yc - 0.20, yc + 0.20, -0.88, -0.82)
    def _coam_y(xc: float, ya: float, yb: float) -> None:
        _add_box(bm_bev, xc - 0.22, xc + 0.22, ya, yb, -0.09, -0.008)
        _add_box(bm_st, xc - 0.10, xc + 0.10, ya, yb, -0.44, -0.09)
        _add_box(bm_st, xc - 0.22, xc + 0.22, ya, yb, -0.52, -0.44)
        _add_box(bm_st, xc - 0.06, xc + 0.06, ya, yb, -0.82, -0.52)
        _add_box(bm_st, xc - 0.20, xc + 0.20, ya, yb, -0.88, -0.82)
    for yc in (-5.42, 5.02): _coam_x(12.22, 38.42, yc)
    for xc in (12.42, 38.22): _coam_y(xc, -5.42, 5.02)
    z_f = -6.20
    for sy in (-3.84, -1.66): _add_box(bm_gr, 12.8, 37.4, sy - 0.05, sy + 0.05, z_f, z_f + 0.15)
    for gx in range(13, 38):
        fx = float(gx)
        _add_box(bm_gr, fx - 0.04, fx + 0.04, -3.82, -1.68, z_f + 0.06, z_f + 0.13)
        _add_box(bm_gr, fx + 0.46, fx + 0.54, -3.82, -1.68, z_f + 0.06, z_f + 0.13)
    for cy in (-3.45, -2.75, -2.05): _add_box(bm_gr, 12.8, 37.4, cy - 0.025, cy + 0.025, z_f + 0.03, z_f + 0.11)
    for idx, hx in enumerate(range(13, 37)):
        bm_tgt = bm_yl if (idx % 2 == 0) else bm_bk
        _add_box(bm_tgt, float(hx), float(hx) + 0.96, -1.32, -1.08, z_f, z_f + 0.045)
        _add_box(bm_tgt, float(hx), float(hx) + 0.96, -4.12, -3.88, z_f, z_f + 0.045)
    for cy, rad in ((-4.52, 0.065), (-4.78, 0.055), (-5.02, 0.060)):
        _add_cyl(bm_st, rad, rad, 25.6, 14, (25.2, cy, z_f + rad + 0.02), (0.0, 90.0, 0.0))
    for rx in range(13, 38, 3):
        fx = float(rx)
        _add_box(bm_st, fx - 0.09, fx + 0.09, -5.80, -1.15, z_f, z_f + 0.085)
        _add_box(bm_gr, fx - 0.08, fx + 0.08, -5.16, -4.38, z_f, z_f + 0.165)
    return [
        _finish_bm(col, "Env_Mk7_CutawayIBeamsAndConduits", bm_st, mats["bulkhead_steel"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_CutawayDeckLipBevel", bm_bev, mats["mk7_cutaway_bevel"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_RightFloor_CatwalkGrating", bm_gr, mats["catwalk_treadplate"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_FloorHazard_Yellow", bm_yl, mats["wheel_chock_yellow"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_FloorHazard_Black", bm_bk, mats["jet_tire_rubber"], None, smooth=False),
    ]
