"""hero_tank_basket.py — Tubular Dark-Steel Catcher Basket, Diamond-Grid Perforated Mesh & Chamfered Breech Rail Brackets (<= 150 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import tank_contract as C


def _add_tube(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, segs: int = 16) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-6:
        return
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d.length, matrix=xf)


def _add_diamond_panel_xz(bm: Any, x0: float, x1: float, y: float, z0: float, z1: float, pitch: float, bar_w: float, bar_t: float) -> None:
    """Crisp expanded-metal diamond-grid dark steel mesh panel spanning [x0..x1] x [z0..z1] at Y=y."""
    dx, dz = x1 - x0, z1 - z0
    n_steps = max(4, int((dx + dz) / pitch))
    for sign in (-1.0, 1.0):
        for k in range(-n_steps, n_steps + 1):
            c = k * pitch
            # Line z - z0 = sign * (x - x0) + c clipped to [0..dx] x [0..dz]
            pts: list[tuple[float, float]] = []
            for x in (0.0, dx):
                z = sign * x + c
                if -1e-5 <= z <= dz + 1e-5:
                    pts.append((x0 + x, z0 + C.clamp(z, 0.0, dz)))
            for z in (0.0, dz):
                x = (z - c) / sign
                if 1e-5 < x < dx - 1e-5:
                    pts.append((x0 + x, z0 + z))
            if len(pts) >= 2:
                pts.sort()
                p0, p1 = Vector((pts[0][0], y, pts[0][1])), Vector((pts[-1][0], y, pts[-1][1]))
                seg = p1 - p0
                if seg.length > 0.012:
                    ang = math.atan2(seg.z, seg.x)
                    xf = Matrix.Translation(0.5 * (p0 + p1)) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Diagonal((seg.length, bar_t, bar_w, 1.0))
                    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)


def _add_diamond_panel_xy(bm: Any, x0: float, x1: float, y0: float, y1: float, z: float, pitch: float, bar_w: float, bar_t: float) -> None:
    """Fine expanded-metal diamond-grid floor mesh spanning [x0..x1] x [y0..y1] at Z=z."""
    dx, dy = x1 - x0, y1 - y0
    n_steps = max(4, int((dx + dy) / pitch))
    for sign in (-1.0, 1.0):
        for k in range(-n_steps, n_steps + 1):
            c = k * pitch
            pts: list[tuple[float, float]] = []
            for x in (0.0, dx):
                y = sign * x + c
                if -1e-5 <= y <= dy + 1e-5:
                    pts.append((x0 + x, y0 + C.clamp(y, 0.0, dy)))
            for y in (0.0, dy):
                x = (y - c) / sign
                if 1e-5 < x < dx - 1e-5:
                    pts.append((x0 + x, y0 + y))
            if len(pts) >= 2:
                pts.sort()
                p0, p1 = Vector((pts[0][0], pts[0][1], z)), Vector((pts[-1][0], pts[-1][1], z))
                seg = p1 - p0
                if seg.length > 0.012:
                    ang = math.atan2(seg.y, seg.x)
                    xf = Matrix.Translation(0.5 * (p0 + p1)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((seg.length, bar_w, bar_t, 1.0))
                    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)


def _add_diamond_panel_yz(
    bm: Any, x: float, y0: float, y1: float, z0: float, z_top0: float, z_top1: float, pitch: float, bar_w: float, bar_t: float,
) -> None:
    """Expanded-metal diamond-grid side panel clipped strictly beneath sloped top rail z_top(y) (ZERO spikes!)."""
    dy = y1 - y0
    dz_max = max(z_top0, z_top1) - z0
    slope = (z_top1 - z_top0) / max(1e-6, dy)
    n_steps = max(4, int((dy + dz_max) / pitch))
    for sign in (-1.0, 1.0):
        for k in range(-n_steps, n_steps + 1):
            c = k * pitch
            # Clip 1D interval u = y - y0 in [0, dy] to z0 <= z0 + sign*u + c <= z_top0 + slope*u
            u_lo, u_hi = 0.0, dy
            if sign > 0.0:
                u_lo = max(u_lo, -c)
            else:
                u_hi = min(u_hi, c)
            a, rhs = sign - slope, (z_top0 - z0) - c
            if a > 1e-6:
                u_hi = min(u_hi, rhs / a)
            elif a < -1e-6:
                u_lo = max(u_lo, rhs / a)
            elif rhs < 0.0:
                continue
            if u_hi - u_lo > 1e-4:
                p0 = Vector((x, y0 + u_lo, z0 + sign * u_lo + c))
                p1 = Vector((x, y0 + u_hi, z0 + sign * u_hi + c))
                seg = p1 - p0
                if seg.length > 0.012:
                    ang = math.atan2(seg.z, seg.y)
                    xf = Matrix.Translation(0.5 * (p0 + p1)) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((bar_t, seg.length, bar_w, 1.0))
                    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)


def _mesh_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def build_stub_catcher_basket(col: Any, mats: dict[str, Any], cradle_root: Any) -> Any:
    """Build tubular dark-steel catcher basket with fine diamond-grid mesh & chamfered breech-rail brackets."""
    basket = bpy.data.objects.new("Turret_Stub_Catcher_Basket", None)
    basket.parent = cradle_root
    col.objects.link(basket)
    dark, fz = mats["gunmetal_dark"], C.TURRET_FLOOR_Z
    x0, x1, y0, y1, bh = -1.24, -0.34, -0.24, 0.30, 0.21
    zt = fz + bh

    # 1. Tubular dark-steel perimeter frame + rounded corner elbows + upper M256 breech recoil guard rail
    bm_t = bmesh.new()
    tr = 0.013
    corners_bot = ((x0, y0, fz + tr), (x1, y0, fz + tr), (x1, y1, fz + tr), (x0, y1, fz + tr))
    corners_top = ((x0, y0, fz + 0.095), (x1, y0, fz + 0.095), (x1, y1, zt), (x0, y1, zt))
    for i in range(4):
        _add_tube(bm_t, corners_bot[i], corners_bot[(i + 1) % 4], tr)
        _add_tube(bm_t, corners_top[i], corners_top[(i + 1) % 4], tr)
        _add_tube(bm_t, corners_bot[i], corners_top[i], tr)
    for sx in (x0, x1):
        _add_tube(bm_t, (sx, y0, fz + 0.095), (sx, y1, zt), tr)
    for mx in (-0.94, -0.64):
        _add_tube(bm_t, (mx, y0, fz + tr), (mx, y1, fz + tr), 0.009)
    for gz in (-0.18, 0.16):
        _add_tube(bm_t, (-0.82, 0.27, gz), (0.04, 0.27, gz), 0.012)
        _add_tube(bm_t, (-0.82, 0.27, gz), (-0.88, 0.36, gz), 0.011)
        _add_tube(bm_t, (0.04, 0.27, gz), (0.10, 0.18, gz), 0.011)
    for gx in (-0.82, -0.54, -0.26, 0.04):
        _add_tube(bm_t, (gx, 0.27, -0.18), (gx, 0.27, 0.16), 0.009)
    for sx in (-0.82, -0.36):
        _add_tube(bm_t, (sx, y1, zt), (sx, 0.27, -0.18), 0.011)
    _mesh_obj("Basket_Tubular_SteelFrame", bm_t, dark, col, basket, smooth=True)

    # 2. Chamfered CNC mounting brackets + hex flange bolts (dark gunmetal -> ZERO white square glare!)
    bm_b = bmesh.new()
    for sx in (x0 + 0.05, x1 - 0.05):
        for sy in (y0 + 0.03, y1 - 0.03):
            bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((sx, sy, fz + 0.008)) @ Matrix.Diagonal((0.068, 0.068, 0.016, 1.0)))
            bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.009, radius2=0.009, depth=0.014, matrix=Matrix.Translation((sx, sy, fz + 0.022)))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((sx, y1 + 0.22, fz + 0.09)) @ Matrix.Diagonal((0.028, 0.44, 0.030, 1.0)))
    for bx in (-0.82, -0.36):
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((bx, 0.24, -0.18)) @ Matrix.Diagonal((0.046, 0.075, 0.042, 1.0)))
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.0025, segments=2, affect="EDGES")
    _mesh_obj("Basket_Chamfered_Brackets", bm_b, mats["barrel_clamp_matte"], col, basket, smooth=False)

    # 3. Fine perforated diamond-grid dark gunmetal steel mesh (side panels clipped cleanly beneath sloped side rails!)
    bm_m = bmesh.new()
    _add_diamond_panel_xy(bm_m, x0 + 0.015, x1 - 0.015, y0 + 0.015, y1 - 0.015, fz + 0.014, 0.052, 0.0055, 0.004)
    _add_diamond_panel_xz(bm_m, x0 + 0.015, x1 - 0.015, y1 - 0.004, fz + 0.018, zt - 0.012, 0.048, 0.0050, 0.004)
    _add_diamond_panel_xz(bm_m, x0 + 0.015, x1 - 0.015, y0 + 0.004, fz + 0.018, fz + 0.082, 0.048, 0.0050, 0.004)
    sy0, sy1 = y0 + 0.015, y1 - 0.015
    z_top_sy0 = C.lerp(fz + 0.095, zt, (sy0 - y0) / (y1 - y0)) - 0.013
    z_top_sy1 = C.lerp(fz + 0.095, zt, (sy1 - y0) / (y1 - y0)) - 0.013
    _add_diamond_panel_yz(bm_m, x0 + 0.004, sy0, sy1, fz + 0.018, z_top_sy0, z_top_sy1, 0.050, 0.0050, 0.004)
    _add_diamond_panel_yz(bm_m, x1 - 0.004, sy0, sy1, fz + 0.018, z_top_sy0, z_top_sy1, 0.050, 0.0050, 0.004)
    _add_diamond_panel_xz(bm_m, -0.81, 0.03, 0.27, -0.17, 0.15, 0.068, 0.0050, 0.004)
    _mesh_obj("Basket_Perforated_DiamondMesh", bm_m, dark, col, basket, smooth=False)
    return basket
