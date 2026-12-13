"""arrestor_island.py — Architectural Starboard USS Nimitz CVN-68 Island Superstructure & Lattice Mast (Ep #17, <= 290 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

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
    length = d.length
    if length < 1e-4: return
    q = d.normalized().to_track_quat("Z", "Y")
    m = Matrix.Translation(0.5 * (v0 + v1)) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=length, matrix=m)


def _finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); col.objects.link(obj); obj.parent = parent
    return obj


def _load_bold_font() -> Any:
    for fp in FONT_CANDIDATES:
        if fp.is_file():
            try: return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception: continue  # noqa: BLE001
    return None


def _add_window_strip_pos_y(bm_f: Any, bm_g: Any, bm_r: Any, y_wall: float, x0: float, x1: float, z0: float, z1: float, n_panes: int) -> None:
    """Recessed dark reflective bridge glass + beveled gunmetal mullions + brow visor on +Y (flight-deck-facing) wall."""
    _add_box(bm_r, x0 - 0.12, x1 + 0.12, y_wall - 0.65, y_wall - 0.02, z0 - 0.08, z1 + 0.08)
    _add_box(bm_f, x0 - 0.16, x1 + 0.16, y_wall - 0.10, y_wall + 0.34, z0 - 0.14, z0)
    _add_box(bm_f, x0 - 0.16, x1 + 0.16, y_wall - 0.10, y_wall + 0.44, z1, z1 + 0.16)  # Overhead sun brow visor
    _add_box(bm_g, x0, x1, y_wall + 0.08, y_wall + 0.14, z0, z1)
    for i in range(n_panes + 1):
        mx = x0 + (x1 - x0) * (i / n_panes)
        _add_box(bm_f, mx - 0.065, mx + 0.065, y_wall - 0.08, y_wall + 0.34, z0 - 0.08, z1 + 0.08)


def _add_window_strip_neg_x(bm_f: Any, bm_g: Any, bm_r: Any, x_wall: float, y0: float, y1: float, z0: float, z1: float, n_panes: int) -> None:
    """Recessed dark reflective bridge glass + mullions on -X (aft-facing) island face."""
    _add_box(bm_r, x_wall + 0.02, x_wall + 0.65, y0 - 0.12, y1 + 0.12, z0 - 0.08, z1 + 0.08)
    _add_box(bm_f, x_wall - 0.34, x_wall + 0.10, y0 - 0.16, y1 + 0.16, z0 - 0.14, z0)
    _add_box(bm_f, x_wall - 0.42, x_wall + 0.10, y0 - 0.16, y1 + 0.16, z1, z1 + 0.16)
    _add_box(bm_g, x_wall - 0.14, x_wall - 0.08, y0, y1, z0, z1)
    for i in range(n_panes + 1):
        my = y0 + (y1 - y0) * (i / n_panes)
        _add_box(bm_f, x_wall - 0.34, x_wall + 0.08, my - 0.065, my + 0.065, z0 - 0.08, z1 + 0.08)


def _add_catwalk_pos_y(bm: Any, x0: float, x1: float, y_wall: float, z_deck: float, width: float = 0.95) -> None:
    """Steel gallery catwalk ledge + toe kick-plate + dense stanchions + triple safety rails along +Y deck face."""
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
    """Raised steel US Navy watertight bulkhead door with coaming frame, dogging levers & circular porthole."""
    _add_box(bm_d, xc - 0.56, xc + 0.56, y_wall - 0.04, y_wall + 0.14, z_bot, z_bot + 2.02)
    _add_box(bm_d, xc - 0.45, xc + 0.45, y_wall + 0.06, y_wall + 0.19, z_bot + 0.12, z_bot + 1.90)
    for dz in (0.48, 1.00, 1.52):
        _add_box(bm_d, xc - 0.52, xc - 0.36, y_wall + 0.18, y_wall + 0.25, z_bot + dz - 0.03, z_bot + dz + 0.03)
        _add_box(bm_d, xc + 0.36, xc + 0.52, y_wall + 0.18, y_wall + 0.25, z_bot + dz - 0.03, z_bot + dz + 0.03)
    _add_cyl(bm_d, 0.16, 0.16, 0.06, 16, (xc, y_wall + 0.20, z_bot + 1.48), (90.0, 0.0, 0.0))
    _add_cyl(bm_g, 0.11, 0.11, 0.04, 16, (xc, y_wall + 0.22, z_bot + 1.48), (90.0, 0.0, 0.0))


def _add_exterior_ladder(bm: Any, xc: float, y_wall: float, z0: float, z1: float) -> None:
    """Vertical steel naval exterior ladder with side rails, evenly spaced rungs & safety hoops."""
    y_r = y_wall + 0.24
    for dx in (-0.22, 0.22):
        _add_cyl(bm, 0.026, 0.026, z1 - z0, 8, (xc + dx, y_r, 0.5 * (z0 + z1)))
    z = z0 + 0.32
    while z < z1 - 0.15:
        _add_cyl(bm, 0.016, 0.016, 0.46, 8, (xc, y_r, z), (0.0, 90.0, 0.0))
        z += 0.32
    zh = z0 + 2.2
    while zh < z1 - 0.4:
        for k in range(6):
            a0, a1 = math.pi * k / 6.0, math.pi * (k + 1) / 6.0
            _add_strut(bm, (xc + 0.36 * math.cos(a0), y_r + 0.36 * math.sin(a0), zh), (xc + 0.36 * math.cos(a1), y_r + 0.36 * math.sin(a1), zh), 0.020, 6)
        zh += 1.4


def _add_lattice_mast_and_radars(bm_dark: Any, bm_steel: Any, bm_white: Any) -> None:
    """Build true open 3D lattice radar mast truss, curved slatted SPS-49 parabolic dish, SPS-48E array & SATCOM radomes."""
    # 1. Main 4-leg tapering open lattice radar mast (Z=25.0..42.5, centered around X=-1.2, Y=0.2)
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
    # 2. Lattice yardarms + signal platforms at Z=32.0, 36.2, 39.8
    for yz, span_y, rad_y in ((32.0, 9.6, 0.085), (36.2, 7.2, 0.070), (39.8, 4.6, 0.055)):
        _add_strut(bm_dark, (mx, my - span_y * 0.5, yz), (mx, my + span_y * 0.5, yz), rad_y, 8)
        _add_strut(bm_dark, (mx, my - span_y * 0.35, yz), (mx, my, yz - 1.35), 0.048, 6)
        _add_strut(bm_dark, (mx, my + span_y * 0.35, yz), (mx, my, yz - 1.35), 0.048, 6)
        _add_box(bm_steel, mx - 1.4, mx + 1.4, my - 1.3, my + 1.3, yz - 0.14, yz)
    # 3. Curved slatted SPS-49 parabolic air-search radar dish on aft lattice tower (X=-5.6, Y=0.4, Z=31.2)
    dx, dy, dz = -5.6, 0.4, 28.4
    _add_cyl(bm_dark, 0.52, 0.42, 3.0, 14, (dx, dy, dz + 1.5))
    dish_rot = Euler((0.0, math.radians(-10.0), math.radians(28.0)), "XYZ").to_matrix().to_4x4()
    dish_m = Matrix.Translation((dx, dy, dz + 3.8)) @ dish_rot
    n_ribs, n_bars = 9, 6
    for ir in range(n_ribs):
        u = -1.0 + 2.0 * ir / (n_ribs - 1)
        y_l, x_l = 2.65 * u, -0.58 * (1.0 - u * u)
        for ib in range(n_bars - 1):
            v0, v1 = -1.0 + 2.0 * ib / (n_bars - 1), -1.0 + 2.0 * (ib + 1) / (n_bars - 1)
            p0 = dish_m @ Vector((x_l - 0.22 * (1.0 - v0 * v0), y_l, 1.35 * v0))
            p1 = dish_m @ Vector((x_l - 0.22 * (1.0 - v1 * v1), y_l, 1.35 * v1))
            _add_strut(bm_steel, tuple(p0), tuple(p1), 0.045, 6)
    for ib in range(n_bars):
        v = -1.0 + 2.0 * ib / (n_bars - 1)
        for ir in range(n_ribs - 1):
            u0, u1 = -1.0 + 2.0 * ir / (n_ribs - 1), -1.0 + 2.0 * (ir + 1) / (n_ribs - 1)
            p0 = dish_m @ Vector((-0.58 * (1.0 - u0 * u0) - 0.22 * (1.0 - v * v), 2.65 * u0, 1.35 * v))
            p1 = dish_m @ Vector((-0.58 * (1.0 - u1 * u1) - 0.22 * (1.0 - v * v), 2.65 * u1, 1.35 * v))
            _add_strut(bm_steel, tuple(p0), tuple(p1), 0.036, 6)
    feed = tuple(dish_m @ Vector((1.65, 0.0, 0.0)))
    for sgn_y, sgn_z in ((-1.4, -0.8), (1.4, -0.8), (0.0, 1.0)):
        _add_strut(bm_dark, tuple(dish_m @ Vector((-0.3, sgn_y, sgn_z))), feed, 0.032, 6)
    _add_cyl(bm_dark, 0.14, 0.10, 0.35, 10, feed, (0.0, 80.0, 28.0))
    # 4. Tilted SPS-48E 3D planar array + ribbed backing truss at mast crown (X=-1.2, Y=0.2, Z=43.8)
    _add_cyl(bm_dark, 0.36, 0.32, 1.8, 14, (mx, my, 43.0))
    arr_m = Matrix.Translation((mx, my, 44.3)) @ Euler((0.0, math.radians(-16.0), math.radians(32.0)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cube(bm_steel, size=1.0, matrix=arr_m @ Matrix.Diagonal((0.28, 4.1, 3.2, 1.0)))
    for rz in (-1.1, 0.0, 1.1):
        bmesh.ops.create_cube(bm_dark, size=1.0, matrix=arr_m @ Matrix.Translation((-0.22, 0.0, rz)) @ Matrix.Diagonal((0.24, 3.8, 0.14, 1.0)))
    # 5. Twin white SATCOM radomes on flanged steel pedestals + forward SPN-43 dish + slender whip antennas
    for rx, ry, rz, rad in ((11.2, 3.8, 25.4, 1.25), (-8.8, 2.2, 26.2, 1.15), (4.2, 3.2, 29.8, 1.05)):
        _add_cyl(bm_dark, rad * 0.56, rad * 0.68, 1.65, 16, (rx, ry, rz - 1.25))
        bmesh.ops.create_uvsphere(bm_white, u_segments=24, v_segments=16, radius=rad, matrix=Matrix.Translation((rx, ry, rz)))
    for wx, wy, wz0, wh in ((13.5, 8.8, 24.0, 9.2), (8.2, 8.8, 24.0, 8.6), (-12.5, 5.2, 19.5, 9.8), (mx, my - 4.6, 32.0, 6.2), (mx, my + 4.6, 32.0, 6.2), (mx, my, 45.8, 5.4)):
        _add_cyl(bm_dark, 0.042, 0.014, wh, 8, (wx, wy, wz0 + 0.5 * wh))


def _x_aft_slope(z: float) -> float:
    """Exact plane equation of CVN-68 sloped aft trapezoid face (`Z=6.47..23.61`, slope 23.66 deg)."""
    return -16.91 + 0.43816 * max(0.0, z - 6.47)


def _add_aft_watertight_door(bm_d: Any, bm_g: Any, x_wall: float, yc: float, z_bot: float) -> None:
    """Raised steel US Navy watertight bulkhead door flush on -X (aft-facing) vertical island wall."""
    _add_box(bm_d, x_wall - 0.14, x_wall + 0.04, yc - 0.56, yc + 0.56, z_bot, z_bot + 2.02)
    _add_box(bm_d, x_wall - 0.19, x_wall - 0.06, yc - 0.45, yc + 0.45, z_bot + 0.12, z_bot + 1.90)
    for dz in (0.48, 1.00, 1.52):
        _add_box(bm_d, x_wall - 0.25, x_wall - 0.18, yc - 0.52, yc - 0.36, z_bot + dz - 0.03, z_bot + dz + 0.03)
        _add_box(bm_d, x_wall - 0.25, x_wall - 0.18, yc + 0.36, yc + 0.52, z_bot + dz - 0.03, z_bot + dz + 0.03)
    _add_cyl(bm_d, 0.16, 0.16, 0.06, 16, (x_wall - 0.20, yc, z_bot + 1.48), (0.0, 90.0, 0.0))
    _add_cyl(bm_g, 0.11, 0.11, 0.04, 16, (x_wall - 0.22, yc, z_bot + 1.48), (0.0, 90.0, 0.0))


def _add_sloped_aft_details(bm_dark: Any, bm_steel: Any, bm_glass: Any, bm_room: Any, bm_white: Any) -> None:
    """Dress the blank sloped aft (-X) trapezoid face with flush Pri-Fly/bridge windows, conduits, ribs, doors & radar sponson."""
    # 1. Flush Aft Pri-Fly Observation Gallery seated cleanly into sloped face (Z=11.0..12.9) with solid steel apron beneath
    x_pf = _x_aft_slope(11.0) - 0.55
    _add_box(bm_steel, x_pf, _x_aft_slope(13.0) + 1.4, -4.9, 4.6, 10.4, 13.25)
    _add_box(bm_steel, x_pf + 0.20, _x_aft_slope(10.4) + 1.0, -4.8, 4.5, 9.6, 10.45)  # Solid tapered under-sponson base
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, x_pf, -4.6, 4.3, 11.15, 12.75, 7)
    # Catwalk handrail ledge along aft Pri-Fly gallery
    _add_box(bm_dark, x_pf - 0.72, x_pf + 0.1, -5.0, 4.7, 10.45, 10.60)
    for rz in (11.00, 11.36, 11.68):
        _add_box(bm_dark, x_pf - 0.72, x_pf - 0.66, -5.0, 4.7, rz - 0.025, rz + 0.025)
    for sy in (-4.9, -3.3, -1.7, -0.1, 1.5, 3.1, 4.6):
        _add_box(bm_dark, x_pf - 0.72, x_pf - 0.66, sy - 0.03, sy + 0.03, 10.60, 11.70)

    # 2. Upper Air-Ops / Radar Bridge Window Strip recessed cleanly into sloped face (Z=16.5..18.0)
    x_up = _x_aft_slope(16.5) - 0.32
    _add_box(bm_steel, x_up, _x_aft_slope(18.2) + 1.4, -4.4, 4.2, 16.05, 18.25)
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, x_up, -4.1, 3.9, 16.55, 17.95, 6)

    # 3. Armored Radar / ECM Sponson Platform on upper-right sloped face (Z=19.4..21.4, Y=-5.4..-0.8)
    x_sp = _x_aft_slope(19.4) - 1.35
    _add_box(bm_steel, x_sp, _x_aft_slope(20.6) + 1.2, -5.4, -0.8, 19.35, 20.15)
    for gy in (-5.1, -3.1, -1.1):
        _add_strut(bm_steel, (x_sp + 0.18, gy, 19.40), (_x_aft_slope(17.6) + 0.15, gy, 17.60), 0.14, 8)
    for rz in (20.52, 20.88, 21.22):
        _add_box(bm_dark, x_sp - 0.04, x_sp + 0.04, -5.4, -0.8, rz - 0.025, rz + 0.025)
    _add_box(bm_steel, x_sp + 0.35, x_sp + 1.55, -4.6, -2.0, 20.15, 21.55)
    _add_cyl(bm_dark, 0.32, 0.38, 0.75, 14, (x_sp + 0.85, -3.3, 21.92))
    bmesh.ops.create_uvsphere(bm_white, u_segments=20, v_segments=14, radius=0.68, matrix=Matrix.Translation((x_sp + 0.85, -3.3, 22.62)))

    # 4. Sloped armored vertical stiffener ribs & steel conduit trunks hugging the 23.66 deg trapezoid slope (Z=6.5..23.4)
    for ry in (-4.8, -1.8, 1.4, 4.3):
        _add_strut(bm_steel, (_x_aft_slope(6.5) - 0.06, ry, 6.5), (_x_aft_slope(23.4) - 0.06, ry, 23.4), 0.13, 8)
    for cy in (-3.4, 0.1, 3.0):
        _add_strut(bm_dark, (_x_aft_slope(6.5) - 0.14, cy, 6.5), (_x_aft_slope(23.2) - 0.14, cy, 23.2), 0.095, 10)
    # Flush intake vent louvers on lower & mid sloped face + watertight door on lower vertical aft wall
    for vy, vz in ((-3.2, 8.2), (2.4, 8.2), (-2.8, 14.5), (2.2, 14.5)):
        xv = _x_aft_slope(vz)
        _add_box(bm_dark, xv - 0.24, xv + 0.45, vy - 1.05, vy + 1.05, vz - 0.68, vz + 0.68)
        for k in range(5):
            lz = vz - 0.48 + k * 0.24
            _add_box(bm_steel, _x_aft_slope(lz) - 0.26, _x_aft_slope(lz) - 0.12, vy - 0.96, vy + 0.96, lz - 0.04, lz + 0.04)
    _add_aft_watertight_door(bm_dark, bm_glass, -16.91, -2.4, 0.72)
    _add_aft_watertight_door(bm_dark, bm_glass, -16.91, 2.2, 0.72)


def dress_nimitz_island(col: Any, island_loc: VEC3, mats: dict[str, Any], scale_fac: float = 1.05) -> list[Any]:
    """Attach architectural Nimitz CVN-68 details: solid armored base, flush sloped-aft bridge/sponsons, clean '68' & lattice mast."""
    root = bpy.data.objects.new("Env_Island_NavalDetails", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.5
    root.location, root.scale = Vector(island_loc), (scale_fac, scale_fac, scale_fac)
    col.objects.link(root)

    bm_dark, bm_steel, bm_glass, bm_room, bm_white = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 0. SOLID ARMORED STEEL SUPERSTRUCTURE BASE under forward (+X) overhanging gallery (replaces spindly stilt poles!)
    _add_box(bm_steel, 6.8, 16.0, -5.95, 8.62, 0.0, 10.18)
    _add_box(bm_steel, 6.4, 16.3, -6.10, 8.90, 0.0, 0.95)  # Armored flight-deck anchor coaming plinth
    _add_box(bm_steel, -17.05, 16.3, -6.15, 5.42, 0.0, 0.95)
    for bx in (8.2, 11.4, 14.6):
        _add_box(bm_steel, bx - 0.18, bx + 0.18, 8.48, 8.84, 0.95, 10.15)
    _add_watertight_door(bm_dark, bm_glass, 9.8, 8.58, 0.95)
    _add_watertight_door(bm_dark, bm_glass, 13.0, 8.58, 0.95)

    # 1. Recessed dark reflective Bridge, Flag Bridge & Pri-Fly glass + mullions on +Y (port/deck) & forward-aft brow
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 8.64, 8.2, 16.0, 10.6, 12.25, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 8.64, 8.2, 16.0, 13.6, 15.10, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 9.13, 8.2, 16.2, 17.0, 18.65, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 9.13, 8.2, 16.2, 20.8, 22.65, 8)
    _add_window_strip_pos_y(bm_dark, bm_glass, bm_room, 5.34, -12.6, 5.8, 11.4, 12.95, 10)
    _add_window_strip_neg_x(bm_dark, bm_glass, bm_room, 7.46, 5.4, 8.8, 20.8, 22.65, 3)

    # 2. Multi-tier steel catwalk galleries + handrails wrapping +Y flight-deck wall
    _add_catwalk_pos_y(bm_dark, -14.2, 6.8, 5.32, 4.25, width=0.92)
    _add_catwalk_pos_y(bm_dark, -13.0, 7.6, 5.32, 10.65, width=0.92)
    _add_catwalk_pos_y(bm_dark, 7.6, 16.4, 8.63, 10.10, width=0.95)
    _add_catwalk_pos_y(bm_dark, 7.6, 16.6, 9.12, 16.35, width=0.92)
    _add_catwalk_pos_y(bm_dark, 7.6, 16.6, 9.12, 20.20, width=0.92)

    # 3. Watertight bulkhead doors, exterior caged ladders, vertical structural stiffeners (100% clear of '68'!) & louvers
    for dx, dz in ((-11.2, 0.95), (-6.8, 0.95), (4.2, 0.95), (-9.2, 4.32), (4.4, 4.32)):
        _add_watertight_door(bm_dark, bm_glass, dx, 5.32, dz)
    for lx, z0, z1 in ((-13.0, 0.95, 10.6), (-5.4, 0.95, 10.6), (6.2, 0.95, 16.3), (15.4, 10.1, 20.2)):
        _add_exterior_ladder(bm_dark, lx, 5.32 if lx < 7.0 else 9.12, z0, z1)
    for rx in range(-14, 14, 3):
        if -4.2 <= rx <= 3.5: continue  # Keep '68' hull number panel 100% unobstructed!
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

    # 4. Flush sloped-aft (-X) naval superstructure details + open 3D lattice radar mast & radars
    _add_sloped_aft_details(bm_dark, bm_steel, bm_glass, bm_room, bm_white)
    _add_lattice_mast_and_radars(bm_dark, bm_steel, bm_white)

    parts = [
        root,
        _finish_bm(col, "Env_Island_Details_DarkSteel", bm_dark, mats["jet_airframe_dark"], root, smooth=False),
        _finish_bm(col, "Env_Island_Details_NavalPlate", bm_steel, mats["carrier_island_grey"], root, smooth=False),
        _finish_bm(col, "Env_Island_Details_BridgeGlass", bm_glass, mats.get("carrier_bridge_glass", mats["jet_canopy_glass"]), root, smooth=False),
        _finish_bm(col, "Env_Island_Details_ControlRoom", bm_room, mats.get("jet_nozzle_soot", mats["jet_tire_rubber"]), root, smooth=False),
        _finish_bm(col, "Env_Island_Details_Radomes", bm_white, mats["deck_paint_white"], root, smooth=True),
    ]
    # 5. Single clean unobstructed weathered white US Navy "68" hull stencil on +Y (flight-deck-facing) wall (zero duplicate aft '68'!)
    bfont = _load_bold_font()
    stencil_mat = mats.get("island_stencil_68", mats["deck_paint_white"])
    fc = bpy.data.curves.new("Env_Island_HullNumber_68_Deck", type="FONT")
    fc.body, fc.align_x, fc.align_y = "68", "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 5.8, 0.012, 0.004
    if bfont is not None: fc.font = bfont
    fc.materials.append(stencil_mat)
    t_obj = bpy.data.objects.new("Env_Island_HullNumber_68_Deck", fc)
    t_obj.parent, t_obj.location = root, Vector((-1.0, 5.39, 7.55))
    t_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, math.pi), "XYZ")
    col.objects.link(t_obj); parts.append(t_obj)
    return parts
