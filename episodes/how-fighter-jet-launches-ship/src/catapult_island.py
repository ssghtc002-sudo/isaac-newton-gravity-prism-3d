"""catapult_island.py — Weathered Battleship-Grey CVN-73 Carrier Island, High-Contrast '73' & Open 3D Lattice Mast (Ep #16, <= 310 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

VEC3 = tuple[float, float, float]
FONT_CANDIDATES = (
    Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
)


def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0), 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def _add_cyl(bm: Any, r0: float, r1: float, length: float, segs: int, loc: VEC3, rot_deg: VEC3 = (0.0, 0.0, 0.0)) -> None:
    m = Matrix.Translation(loc) @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=m)


def _add_strut(bm: Any, p0: VEC3, p1: VEC3, rad: float, segs: int = 8) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return
    m = Matrix.Translation(0.5 * (v0 + v1)) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=d.length, matrix=m)


def _finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _load_bold_font() -> Any:
    for fp in FONT_CANDIDATES:
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:  # noqa: BLE001
                continue
    return None


def _add_window_strip_pos_y(bm_f: Any, bm_g: Any, bm_r: Any, y_wall: float, x0: float, x1: float, z0: float, z1: float, n_panes: int) -> None:
    _add_box(bm_r, x0 - 0.12, x1 + 0.12, y_wall - 0.65, y_wall - 0.02, z0 - 0.08, z1 + 0.08)
    _add_box(bm_f, x0 - 0.16, x1 + 0.16, y_wall - 0.10, y_wall + 0.34, z0 - 0.14, z0)
    _add_box(bm_f, x0 - 0.16, x1 + 0.16, y_wall - 0.10, y_wall + 0.44, z1, z1 + 0.16)
    _add_box(bm_g, x0, x1, y_wall + 0.08, y_wall + 0.14, z0, z1)
    for i in range(n_panes + 1):
        mx = x0 + (x1 - x0) * (i / n_panes)
        _add_box(bm_f, mx - 0.065, mx + 0.065, y_wall - 0.08, y_wall + 0.34, z0 - 0.08, z1 + 0.08)


def _add_window_strip_neg_x(bm_f: Any, bm_g: Any, bm_r: Any, x_wall: float, y0: float, y1: float, z0: float, z1: float, n_panes: int) -> None:
    _add_box(bm_r, x_wall + 0.02, x_wall + 0.65, y0 - 0.12, y1 + 0.12, z0 - 0.08, z1 + 0.08)
    _add_box(bm_f, x_wall - 0.34, x_wall + 0.10, y0 - 0.16, y1 + 0.16, z0 - 0.14, z0)
    _add_box(bm_f, x_wall - 0.42, x_wall + 0.10, y0 - 0.16, y1 + 0.16, z1, z1 + 0.16)
    _add_box(bm_g, x_wall - 0.14, x_wall - 0.08, y0, y1, z0, z1)
    for i in range(n_panes + 1):
        my = y0 + (y1 - y0) * (i / n_panes)
        _add_box(bm_f, x_wall - 0.34, x_wall + 0.08, my - 0.065, my + 0.065, z0 - 0.08, z1 + 0.08)


def _add_catwalk_pos_y(bm: Any, x0: float, x1: float, y_wall: float, z_deck: float, width: float = 0.95) -> None:
    y_out = y_wall + width
    _add_box(bm, x0, x1, y_wall - 0.12, y_out, z_deck - 0.15, z_deck)
    _add_box(bm, x0, x1, y_out - 0.03, y_out + 0.03, z_deck, z_deck + 0.14)
    for rz in (z_deck + 0.40, z_deck + 0.74, z_deck + 1.06):
        _add_box(bm, x0, x1, y_out - 0.03, y_out + 0.03, rz - 0.024, rz + 0.024)
    n_st = max(5, int((x1 - x0) / 1.5))
    for i in range(n_st + 1):
        sx = x0 + (x1 - x0) * (i / n_st)
        _add_box(bm, sx - 0.028, sx + 0.028, y_out - 0.028, y_out + 0.028, z_deck, z_deck + 1.08)


def _add_watertight_door(bm_d: Any, bm_g: Any, xc: float, y_wall: float, z_bot: float) -> None:
    _add_box(bm_d, xc - 0.56, xc + 0.56, y_wall - 0.04, y_wall + 0.14, z_bot, z_bot + 2.02)
    _add_box(bm_d, xc - 0.45, xc + 0.45, y_wall + 0.06, y_wall + 0.19, z_bot + 0.12, z_bot + 1.90)
    for dz in (0.48, 1.00, 1.52):
        _add_box(bm_d, xc - 0.52, xc - 0.36, y_wall + 0.18, y_wall + 0.25, z_bot + dz - 0.03, z_bot + dz + 0.03)
        _add_box(bm_d, xc + 0.36, xc + 0.52, y_wall + 0.18, y_wall + 0.25, z_bot + dz - 0.03, z_bot + dz + 0.03)
    _add_cyl(bm_d, 0.16, 0.16, 0.06, 16, (xc, y_wall + 0.20, z_bot + 1.48), (90.0, 0.0, 0.0))
    _add_cyl(bm_g, 0.11, 0.11, 0.04, 16, (xc, y_wall + 0.22, z_bot + 1.48), (90.0, 0.0, 0.0))


def _add_spy_octagon_pos_y(bm_f: Any, bm_face: Any, cx: float, y_wall: float, cz: float, radius: float = 1.65) -> None:
    """Octagonal riveted phased-array radar panel flush on +Y flight-deck wall."""
    vb, vf = [], []
    for i in range(8):
        th = math.radians(22.5 + 45.0 * i)
        u, v = radius * math.cos(th), radius * math.sin(th)
        vb.append(bm_f.verts.new((cx + u, y_wall - 0.02, cz + v)))
        vf.append(bm_f.verts.new((cx + u * 0.91, y_wall + 0.26, cz + v * 0.91)))
    bm_f.faces.new(list(reversed(vb)))
    bm_f.faces.new(vf)
    for i in range(8):
        j = (i + 1) % 8
        bm_f.faces.new((vb[i], vb[j], vf[j], vf[i]))
    face_vs = [bm_face.verts.new((cx + radius * 0.85 * math.cos(math.radians(22.5 + 45.0 * i)), y_wall + 0.28, cz + radius * 0.85 * math.sin(math.radians(22.5 + 45.0 * i)))) for i in range(8)]
    bm_face.faces.new(face_vs)


def _add_lattice_mast_and_radars(bm_dark: Any, bm_steel: Any, bm_white: Any) -> None:
    """Open 3D 4-leg lattice radar mast truss, yardarms, curved slatted SPS-49 parabolic dish, SPS-48E array & radomes."""
    levels = ((25.0, 2.15, 1.85), (28.5, 1.80, 1.55), (32.0, 1.45, 1.25), (35.5, 1.12, 0.96), (39.0, 0.82, 0.72), (42.5, 0.56, 0.50))
    mx, my = -1.2, 0.2
    for idx in range(len(levels) - 1):
        z0, hx0, hy0 = levels[idx]
        z1, hx1, hy1 = levels[idx + 1]
        c0 = [(mx - hx0, my - hy0, z0), (mx + hx0, my - hy0, z0), (mx + hx0, my + hy0, z0), (mx - hx0, my + hy0, z0)]
        c1 = [(mx - hx1, my - hy1, z1), (mx + hx1, my - hy1, z1), (mx + hx1, my + hy1, z1), (mx - hx1, my + hy1, z1)]
        for k in range(4):
            kn = (k + 1) % 4
            _add_strut(bm_dark, c0[k], c1[k], 0.105, 10)
            _add_strut(bm_dark, c1[k], c1[kn], 0.072, 8)
            _add_strut(bm_dark, c0[k], c1[kn], 0.048, 6)
            _add_strut(bm_dark, c0[kn], c1[k], 0.048, 6)
    for yz, span_y, rad_y in ((32.0, 9.6, 0.085), (36.2, 7.2, 0.070), (39.8, 4.6, 0.055)):
        _add_strut(bm_dark, (mx, my - span_y * 0.5, yz), (mx, my + span_y * 0.5, yz), rad_y, 8)
        _add_strut(bm_dark, (mx, my - span_y * 0.35, yz), (mx, my, yz - 1.35), 0.048, 6)
        _add_strut(bm_dark, (mx, my + span_y * 0.35, yz), (mx, my, yz - 1.35), 0.048, 6)
        _add_box(bm_steel, mx - 1.4, mx + 1.4, my - 1.3, my + 1.3, yz - 0.14, yz)
    # Curved slatted SPS-49 parabolic radar dish
    dx, dy, dz = -5.6, 0.4, 28.4
    _add_cyl(bm_dark, 0.52, 0.42, 3.0, 14, (dx, dy, dz + 1.5))
    dish_m = Matrix.Translation((dx, dy, dz + 3.8)) @ Euler((0.0, math.radians(-10.0), math.radians(28.0)), "XYZ").to_matrix().to_4x4()
    for ir in range(9):
        u = -1.0 + 2.0 * ir / 8.0
        for ib in range(5):
            v0, v1 = -1.0 + 2.0 * ib / 5.0, -1.0 + 2.0 * (ib + 1) / 5.0
            _add_strut(bm_steel, tuple(dish_m @ Vector((-0.58 * (1 - u * u) - 0.22 * (1 - v0 * v0), 2.65 * u, 1.35 * v0))), tuple(dish_m @ Vector((-0.58 * (1 - u * u) - 0.22 * (1 - v1 * v1), 2.65 * u, 1.35 * v1))), 0.044, 6)
    for ib in range(6):
        v = -1.0 + 2.0 * ib / 5.0
        for ir in range(8):
            u0, u1 = -1.0 + 2.0 * ir / 8.0, -1.0 + 2.0 * (ir + 1) / 8.0
            _add_strut(bm_steel, tuple(dish_m @ Vector((-0.58 * (1 - u0 * u0) - 0.22 * (1 - v * v), 2.65 * u0, 1.35 * v))), tuple(dish_m @ Vector((-0.58 * (1 - u1 * u1) - 0.22 * (1 - v * v), 2.65 * u1, 1.35 * v))), 0.036, 6)
    # SPS-48E 3D planar array + SATCOM domes + whip antennas
    _add_cyl(bm_dark, 0.36, 0.32, 1.8, 14, (mx, my, 43.0))
    arr_m = Matrix.Translation((mx, my, 44.3)) @ Euler((0.0, math.radians(-16.0), math.radians(32.0)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cube(bm_steel, size=1.0, matrix=arr_m @ Matrix.Diagonal((0.28, 4.1, 3.2, 1.0)))
    for rx, ry, rz, rad in ((11.2, 3.8, 25.4, 1.25), (-8.8, 2.2, 26.2, 1.15), (4.2, 3.2, 29.8, 1.05)):
        _add_cyl(bm_dark, rad * 0.56, rad * 0.68, 1.65, 16, (rx, ry, rz - 1.25))
        bmesh.ops.create_uvsphere(bm_white, u_segments=24, v_segments=16, radius=rad, matrix=Matrix.Translation((rx, ry, rz)))
    for wx, wy, wz0, wh in ((13.5, 8.8, 24.0, 9.2), (8.2, 8.8, 24.0, 8.6), (-12.5, 5.2, 19.5, 9.8), (mx, my - 4.6, 32.0, 6.2), (mx, my + 4.6, 32.0, 6.2), (mx, my, 45.8, 5.4)):
        _add_cyl(bm_dark, 0.042, 0.014, wh, 8, (wx, wy, wz0 + 0.5 * wh))


def _x_aft_slope(z: float) -> float:
    return -16.91 + 0.43816 * max(0.0, z - 6.47)


def _add_sloped_aft_details(bm_dark: Any, bm_steel: Any, bm_glass: Any, bm_room: Any, bm_white: Any) -> None:
    x_pf = _x_aft_slope(11.0) - 0.55
    _add_box(bm_steel, x_pf, _x_aft_slope(13.0) + 1.4, -4.9, 4.6, 10.4, 13.25)
    _add_box(bm_steel, x_pf + 0.20, _x_aft_slope(10.4) + 1.0, -4.8, 4.5, 9.6, 10.45)
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, x_pf, -4.6, 4.3, 11.15, 12.75, 7)
    x_up = _x_aft_slope(16.5) - 0.32
    _add_box(bm_steel, x_up, _x_aft_slope(18.2) + 1.4, -4.4, 4.2, 16.05, 18.25)
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, x_up, -4.1, 3.9, 16.55, 17.95, 6)
    x_sp = _x_aft_slope(19.4) - 1.35
    _add_box(bm_steel, x_sp, _x_aft_slope(20.6) + 1.2, -5.4, -0.8, 19.35, 20.15)
    bmesh.ops.create_uvsphere(bm_white, u_segments=20, v_segments=14, radius=0.68, matrix=Matrix.Translation((x_sp + 0.85, -3.3, 21.62)))
    for ry in (-4.8, -1.8, 1.4, 4.3):
        _add_strut(bm_steel, (_x_aft_slope(6.5) - 0.06, ry, 6.5), (_x_aft_slope(23.4) - 0.06, ry, 23.4), 0.13, 8)
    for vy, vz in ((-3.2, 8.2), (2.4, 8.2), (-2.8, 14.5), (2.2, 14.5)):
        xv = _x_aft_slope(vz)
        _add_box(bm_dark, xv - 0.24, xv + 0.45, vy - 1.05, vy + 1.05, vz - 0.68, vz + 0.68)


def build_cvn73_island(col: Any, mats: dict[str, Any], root: Any, import_glb: Callable[..., Any]) -> Any:
    """Weathered battleship-grey Nimitz CVN-73 island facing -Y toward flight deck with high-contrast '73' & open lattice mast."""
    isl_root = bpy.data.objects.new("Env_Carrier_Island_Root", None)
    isl_root.empty_display_type, isl_root.empty_display_size = "PLAIN_AXES", 0.5
    # Positioned across deck (+Y=38.0) rotated 176deg so detailed flight-deck wall, bridge glass, catwalks & '73' face camera!
    isl_root.location = Vector((-19.5, 38.0, -0.45))
    isl_root.rotation_euler = Euler((0.0, 0.0, math.radians(176.0)), "XYZ")
    isl_root.scale = (0.92, 0.92, 0.92)
    col.objects.link(isl_root)
    isl_root.parent = root

    glb_root, glb_meshes = import_glb(col, "carrier_island_cvn68.glb", "Env_Carrier_Island_CVN73_Base", isl_root)
    glb_root.rotation_euler = Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")
    for m_obj in glb_meshes:
        if any(k in m_obj.name.lower() for k in ("mast", "top")):
            m_obj.hide_render = m_obj.hide_viewport = True
            continue
        for i in range(len(m_obj.material_slots)):
            m_obj.data.materials[i] = mats["carrier_hull_grey"]
        for p in m_obj.data.polygons:
            p.use_smooth = True
        m_obj.data.update()
        es = m_obj.modifiers.new("Island_EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(35.0)

    bm_dark, bm_steel, bm_glass, bm_room, bm_white, bm_spy = (bmesh.new() for _ in range(6))
    # Armored base, coaming plinth, watertight doors & vertical structural stiffeners
    _add_box(bm_steel, 6.8, 16.0, -5.95, 8.62, 0.0, 10.18)
    _add_box(bm_steel, 6.4, 16.3, -6.10, 8.90, 0.0, 0.95)
    _add_box(bm_steel, -17.05, 16.3, -6.15, 5.42, 0.0, 0.95)
    for bx in (8.2, 11.4, 14.6):
        _add_box(bm_steel, bx - 0.18, bx + 0.18, 8.48, 8.84, 0.95, 10.15)
    for dx, yw, dz in ((9.8, 8.58, 0.95), (13.0, 8.58, 0.95), (-11.2, 5.32, 0.95), (-6.8, 5.32, 0.95), (4.2, 5.32, 0.95), (-9.2, 5.32, 4.32), (4.4, 5.32, 4.32)):
        _add_watertight_door(bm_dark, bm_glass, dx, yw, dz)
    # 5 tiers of recessed dark reflective bridge glass + mullions + sun brow visors
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 8.64, 8.2, 16.0, 10.6, 12.25, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 8.64, 8.2, 16.0, 13.6, 15.10, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 9.13, 8.2, 16.2, 17.0, 18.65, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 9.13, 8.2, 16.2, 20.8, 22.65, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 5.34, -12.6, 5.8, 11.4, 12.95, 10)
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, 7.46, 5.4, 8.8, 20.8, 22.65, 3)
    # 5 tiers of steel catwalk galleries + safety rails
    for cx0, cx1, yw, zd in ((-14.2, 6.8, 5.32, 4.25), (-13.0, 7.6, 5.32, 10.65), (7.6, 16.4, 8.63, 10.10), (7.6, 16.6, 9.12, 16.35), (7.6, 16.6, 9.12, 20.20)):
        _add_catwalk_pos_y(bm_dark, cx0, cx1, yw, zd, width=0.94)
    # Stiffener ribs, intake louvers, conduits & phased-array octagonal radar panels
    for rx in range(-14, 14, 3):
        if -4.6 <= rx <= 3.8:
            continue  # Keep '73' hull number zone 100% unobstructed!
        yw, z_lo, z_hi = (5.32, 0.95, 10.4) if rx < 7 else (8.63, 10.15, 16.0)
        _add_box(bm_steel, rx - 0.14, rx + 0.14, yw - 0.06, yw + 0.24, z_lo, z_hi)
    for vx, vz in ((-8.2, 7.2), (4.6, 7.2), (-10.4, 14.5), (-3.5, 16.2), (11.4, 6.2)):
        yw = 5.28 if vx < 7.0 else 8.54
        _add_box(bm_dark, vx - 1.15, vx + 1.15, yw, yw + 0.22, vz - 0.75, vz + 0.75)
        for k in range(6):
            lz = vz - 0.58 + k * 0.23
            _add_box(bm_steel, vx - 1.05, vx + 1.05, yw + 0.16, yw + 0.28, lz - 0.04, lz + 0.04)
    for px in (-12.0, -5.8, 5.2):
        _add_cyl(bm_dark, 0.14, 0.14, 18.0, 10, (px, 5.46, 10.0))
    _add_spy_octagon_pos_y(bm_dark, bm_spy, -0.8, 5.34, 18.2, radius=1.75)
    _add_spy_octagon_pos_y(bm_dark, bm_spy, 3.8, 5.34, 18.2, radius=1.55)
    _add_sloped_aft_details(bm_dark, bm_steel, bm_glass, bm_room, bm_white)
    _add_lattice_mast_and_radars(bm_dark, bm_steel, bm_white)

    _finish_bm(col, "Env_Island_Details_DarkSteel", bm_dark, mats["island_window_frame"], isl_root, smooth=False)
    _finish_bm(col, "Env_Island_Details_NavalPlate", bm_steel, mats["carrier_hull_grey"], isl_root, smooth=False)
    _finish_bm(col, "Env_Island_BridgeGlass_Main", bm_glass, mats["island_bridge_glass"], isl_root, smooth=False)
    _finish_bm(col, "Env_Island_Details_ControlRoom", bm_room, mats["wheel_well_dark"], isl_root, smooth=False)
    _finish_bm(col, "Env_Island_Details_Radomes", bm_white, mats["satcom_radome_white"], isl_root, smooth=True)
    _finish_bm(col, "Env_Island_Details_SPYFace", bm_spy, mats["island_spy1_face"], isl_root, smooth=False)

    # High-contrast US Navy hull number "73" with crisp dark outline/shadow backing on flight-deck-facing wall!
    bfont = _load_bold_font()
    for nm, y_off, z_off, extr, bev, mat in (
        ("Env_Island_HullNum_73_Outline", 5.38, 7.42, 0.04, 0.10, mats["island_num_outline"]),
        ("Env_Island_HullNum_73",         5.45, 7.55, 0.05, 0.015, mats["stencil_brand"]),
    ):
        fc = bpy.data.curves.new(f"{nm}_Curve", type="FONT")
        fc.body, fc.align_x, fc.align_y, fc.size, fc.extrude, fc.bevel_depth = "73", "CENTER", "CENTER", 6.2, extr, bev
        if bfont is not None:
            fc.font = bfont
        fc.materials.append(mat)
        t_obj = bpy.data.objects.new(nm, fc)
        t_obj.parent, t_obj.location = isl_root, Vector((-0.8, y_off, z_off))
        t_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, math.pi), "XYZ")
        col.objects.link(t_obj)
    return isl_root
