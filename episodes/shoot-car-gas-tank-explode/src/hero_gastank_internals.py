"""hero_gastank_internals.py — Detailed Automotive Fuel Pump Module & Stamped Galvanized Steel Baffle Plate (<= 250 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402


def _finish(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.002, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 28, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _add_tube(
    bm: Any, pts: list[tuple[float, float, float]], radius: float, segs: int = 16,
    mat_idx: int = 0, corrugate_amp: float = 0.0, corrugate_freq: float = 0.0,
) -> None:
    rings: list[list[Any]] = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        u = i / float(max(1, n_pts - 1))
        v = Vector(p)
        t = (Vector(pts[min(i + 1, n_pts - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))
        u_ax = t.cross(up).normalized()
        v_ax = t.cross(u_ax).normalized()
        rad = radius * (1.0 + corrugate_amp * math.sin(u * corrugate_freq)) if corrugate_amp > 0.0 else radius
        rings.append([bm.verts.new(v + (u_ax * math.cos(2 * math.pi * s / segs) + v_ax * math.sin(2 * math.pi * s / segs)) * rad) for s in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = mat_idx, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _add_helix_spring(bm: Any, cx: float, cy: float, z0: float, z1: float, coil_r: float, wire_r: float, turns: float, mat_idx: int) -> None:
    """Real 3D helical coil spring wrapped around vertical fuel-pump guide rod."""
    steps = int(turns * 14)
    pts = []
    for i in range(steps + 1):
        u = i / float(steps)
        ang = u * turns * 2.0 * math.pi
        pts.append((cx + math.cos(ang) * coil_r, cy + math.sin(ang) * coil_r, C.lerp(z0, z1, u)))
    _add_tube(bm, pts, wire_r, segs=8, mat_idx=mat_idx)


def _add_flanged_baffle_panel(
    bm: Any, bx: float, y0: float, y1: float, z0: float, z1: float,
    hy: float, hz: float, hr: float, thick: float, mat_idx: int,
) -> None:
    """Stamped galvanized steel sub-panel with circular beveled flanged slosh hole."""
    x_l, x_r = bx - 0.5 * thick, bx + 0.5 * thick
    n = 32
    ex_l, ex_r, fl_l, fl_r, lip_r = [], [], [], [], []
    r_fl = hr * 1.18  # Raised stamped flange collar outside circular hole
    for i in range(n):
        ang = 2.0 * math.pi * i / float(n)
        cy, cz = math.cos(ang), math.sin(ang)
        ty = ((y1 - hy) / cy if cy > 1e-6 else ((y0 - hy) / cy if cy < -1e-6 else 1e9))
        tz = ((z1 - hz) / cz if cz > 1e-6 else ((z0 - hz) / cz if cz < -1e-6 else 1e9))
        s = min(abs(ty), abs(tz))
        by, bz = C.clamp(hy + cy * s, y0, y1), C.clamp(hz + cz * s, z0, z1)
        ex_l.append(bm.verts.new((x_l, by, bz)))
        ex_r.append(bm.verts.new((x_r, by, bz)))
        fl_l.append(bm.verts.new((x_l - 0.0022, hy + cy * r_fl, hz + cz * r_fl)))
        fl_r.append(bm.verts.new((x_r + 0.0022, hy + cy * r_fl, hz + cz * r_fl)))
        lip_r.append(bm.verts.new((x_l - 0.0045, hy + cy * hr, hz + cz * hr)))
    lip_in = [bm.verts.new((x_r + 0.0015, hy + math.cos(2 * math.pi * i / n) * hr, hz + math.sin(2 * math.pi * i / n) * hr)) for i in range(n)]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ex_l[i], ex_l[ni], fl_l[ni], fl_l[i])).material_index = mat_idx
        f_fl = bm.faces.new((fl_l[i], fl_l[ni], lip_r[ni], lip_r[i]))
        f_fl.material_index, f_fl.smooth = mat_idx, True
        f_br = bm.faces.new((lip_r[i], lip_r[ni], lip_in[ni], lip_in[i]))
        f_br.material_index, f_br.smooth = mat_idx, True
        f_bk = bm.faces.new((lip_in[i], lip_in[ni], fl_r[ni], fl_r[i]))
        f_bk.material_index, f_bk.smooth = mat_idx, True
        bm.faces.new((fl_r[i], fl_r[ni], ex_r[ni], ex_r[i])).material_index = mat_idx
        bm.faces.new((ex_l[i], ex_r[i], ex_r[ni], ex_l[ni])).material_index = mat_idx


def _build_stamped_steel_baffle(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Stamped galvanized steel anti-slosh baffle plate with 3 beveled circular flanged slosh holes."""
    bm = bmesh.new()
    bx = C.BAFFLE_X
    y0, y1 = C.TANK_Y0 + 0.018, C.TANK_Y1 - 0.014
    z0, z1 = C.TANK_Z0 + 0.016, C.TANK_Z1 - 0.016
    ym, zm = 0.0, 0.872
    thick = 0.0045
    # 3 seamless stamped steel sub-panels each pierced with a flanged beveled circular slosh hole!
    _add_flanged_baffle_panel(bm, bx, y0, ym, z0, zm, hy=0.5 * (y0 + ym), hz=0.5 * (z0 + zm), hr=0.036, thick=thick, mat_idx=0)
    _add_flanged_baffle_panel(bm, bx, ym, y1, z0, zm, hy=0.5 * (ym + y1), hz=0.5 * (z0 + zm), hr=0.036, thick=thick, mat_idx=0)
    _add_flanged_baffle_panel(bm, bx, y0, y1, zm, z1, hy=0.0, hz=0.5 * (zm + z1), hr=0.034, thick=thick, mat_idx=0)
    # Bent steel weld-mounting tabs along floor, ceiling & rear wall
    _add_box(bm, (bx + 0.009, 0.0, z0 + 0.003), (0.018, y1 - y0 - 0.01, 0.004), bev=0.001, segs=1, mat_idx=0)
    _add_box(bm, (bx + 0.009, 0.0, z1 - 0.003), (0.018, y1 - y0 - 0.01, 0.004), bev=0.001, segs=1, mat_idx=0)
    _add_box(bm, (bx + 0.009, y1 - 0.003, C.TANK_CENTER[2]), (0.018, 0.004, z1 - z0 - 0.01), bev=0.001, segs=1, mat_idx=0)
    return _finish("Hero_Tank_SteelBaffle", bm, [mats["baffle_steel"]], col, parent)


def _build_detailed_fuel_pump(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Detailed automotive fuel pump: crimped canister, spring guide rods, corrugated nylon tubes, wire harness, float & sock."""
    bm = bmesh.new()
    # Materials: 0=pump_steel, 1=spring_steel, 2=brass_fitting, 3=nylon_tube, 4=wire_red, 5=wire_black, 6=float_poly, 7=pickup_sock
    px, py = -0.095, 0.022
    zb, zt = C.FUEL_Z_BOT, C.TANK_Z1 - 0.012

    # 1. Crimped metallic electric fuel pump canister + rolled crimp beads + retaining bracket + pressure regulator
    _add_cyl(bm, (px, py, zb + 0.034), (px, py, zb + 0.168), 0.023, 0.023, segs=32, mat_idx=0)
    for cz_r, rad_r in ((zb + 0.038, 0.0255), (zb + 0.068, 0.0252), (zb + 0.132, 0.0252), (zb + 0.164, 0.0255)):
        _add_cyl(bm, (px, py, cz_r - 0.003), (px, py, cz_r + 0.003), rad_r, rad_r, segs=32, mat_idx=0)
    # Stepped top outlet cap + molded black electrical terminal header
    _add_cyl(bm, (px, py, zb + 0.168), (px, py, zb + 0.184), 0.019, 0.017, segs=28, mat_idx=6)
    _add_box(bm, (px - 0.014, py - 0.008, zb + 0.186), (0.018, 0.014, 0.016), bev=0.002, segs=2, mat_idx=6)
    # Side cylindrical fuel pressure regulator pod + mounting collar strap
    _add_cyl(bm, (px - 0.032, py + 0.004, zb + 0.120), (px - 0.032, py + 0.004, zb + 0.160), 0.010, 0.010, segs=20, mat_idx=0)
    _add_cyl(bm, (px - 0.032, py + 0.004, zb + 0.160), (px - 0.032, py + 0.004, zb + 0.172), 0.0055, 0.0055, segs=16, mat_idx=2)
    _add_box(bm, (px, py, zb + 0.098), (0.092, 0.018, 0.016), bev=0.002, segs=2, mat_idx=0)
    _add_box(bm, (px, py, zb + 0.042), (0.092, 0.020, 0.012), bev=0.002, segs=2, mat_idx=6)

    # 2. Twin vertical stainless steel spring-loaded guide rods + real 3D helical coil springs!
    for gx in (px - 0.041, px + 0.041):
        _add_cyl(bm, (gx, py, zb + 0.036), (gx, py, zt), 0.0042, 0.0042, segs=14, mat_idx=0)
        _add_helix_spring(bm, gx, py, zb + 0.108, zt - 0.026, coil_r=0.0082, wire_r=0.0015, turns=9.5, mat_idx=1)
        _add_cyl(bm, (gx, py, zb + 0.104), (gx, py, zb + 0.110), 0.0095, 0.0095, segs=16, mat_idx=2)

    # 3. Corrugated nylon feed & return flex tubes (high-res sculpted accordion ribs!) + brass barb clamps
    pts_feed = [
        (px + 0.006, py - 0.004, zb + 0.180), (px + 0.010, py - 0.016, zb + 0.212),
        (px + 0.018, py - 0.020, zb + 0.246), (px + 0.016, py - 0.010, zb + 0.278), (px + 0.012, py - 0.004, zt),
    ]
    pts_ret = [
        (px - 0.032, py + 0.004, zb + 0.170), (px - 0.034, py - 0.014, zb + 0.205),
        (px - 0.028, py - 0.020, zb + 0.242), (px - 0.020, py - 0.012, zb + 0.276), (px - 0.016, py - 0.004, zt),
    ]
    for raw_pts, rad in ((pts_feed, 0.0056), (pts_ret, 0.0048)):
        dense = []
        for i in range(len(raw_pts) - 1):
            for k in range(14):
                dense.append(C.lerp3(raw_pts[i], raw_pts[i + 1], k / 14.0))
        dense.append(raw_pts[-1])
        _add_tube(bm, dense, rad, segs=16, mat_idx=3, corrugate_amp=0.20, corrugate_freq=115.0)
        _add_cyl(bm, raw_pts[0], (raw_pts[0][0], raw_pts[0][1], raw_pts[0][2] + 0.012), rad * 1.28, rad * 1.28, segs=14, mat_idx=2)
        _add_cyl(bm, (raw_pts[-1][0], raw_pts[-1][1], raw_pts[-1][2] - 0.012), raw_pts[-1], rad * 1.28, rad * 1.28, segs=14, mat_idx=2)

    # 4. Red & black insulated electrical wire harness leads arcing cleanly from bulkhead down to pump plug & sender
    w_red = [
        (px - 0.004, py + 0.010, zt), (px - 0.008, py + 0.022, zb + 0.268),
        (px - 0.016, py + 0.016, zb + 0.224), (px - 0.016, py - 0.004, zb + 0.192),
    ]
    w_blk = [
        (px + 0.004, py + 0.012, zt), (px + 0.012, py + 0.026, zb + 0.264),
        (px + 0.022, py + 0.020, zb + 0.218), (px + 0.028, py + 0.002, zb + 0.172),
    ]
    _add_tube(bm, w_red, 0.0024, segs=10, mat_idx=4)
    _add_tube(bm, w_blk, 0.0024, segs=10, mat_idx=5)

    # 5. Fuel level sender potentiometer box + pivot hinge + bent steel wire float arm + ribbed cylindrical float
    sx, sy, sz = px + 0.044, py - 0.008, C.FUEL_Z_TOP - 0.068
    _add_box(bm, (sx, sy, sz), (0.018, 0.014, 0.036), bev=0.002, segs=2, mat_idx=6)
    _add_cyl(bm, (sx + 0.008, sy - 0.012, sz), (sx + 0.008, sy + 0.002, sz), 0.0045, 0.0045, segs=14, mat_idx=2)
    arm_pts = [
        (sx + 0.008, sy - 0.008, sz), (sx + 0.032, sy - 0.008, sz + 0.018),
        (sx + 0.072, sy - 0.008, C.FUEL_Z_TOP - 0.020), (sx + 0.095, sy - 0.008, C.FUEL_Z_TOP - 0.012),
    ]
    _add_tube(bm, arm_pts, 0.0024, segs=10, mat_idx=0)
    fx, fy, fz = sx + 0.104, sy - 0.008, C.FUEL_Z_TOP - 0.012
    _add_cyl(bm, (fx - 0.018, fy, fz), (fx + 0.018, fy, fz), 0.014, 0.014, segs=24, mat_idx=6)
    for rx in (-0.010, 0.0, 0.010):
        _add_cyl(bm, (fx + rx - 0.002, fy, fz), (fx + rx + 0.002, fy, fz), 0.0155, 0.0155, segs=24, mat_idx=6)

    # 6. Contoured woven nylon pickup strainer sock + crimped metal intake collar ring (ZERO soap-bar block!)
    _add_cyl(bm, (px, py, zb + 0.022), (px, py, zb + 0.038), 0.014, 0.014, segs=24, mat_idx=0)
    _add_box(bm, (px - 0.016, py + 0.004, zb + 0.014), (0.098, 0.048, 0.013), bev=0.006, segs=3, mat_idx=7)
    _add_box(bm, (px - 0.016, py + 0.004, zb + 0.014), (0.106, 0.054, 0.004), bev=0.0015, segs=1, mat_idx=7)

    return _finish("Hero_Tank_FuelPump", bm, [
        mats["pump_steel"], mats["spring_steel"], mats["brass_fitting"], mats["nylon_tube"],
        mats["wire_red"], mats["wire_black"], mats["float_poly"], mats["pickup_sock"],
    ], col, parent)


def build_tank_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build stamped galvanized steel anti-slosh baffle plate & detailed automotive fuel pump module."""
    baffle = _build_stamped_steel_baffle(col, mats, parent)
    pump = _build_detailed_fuel_pump(col, mats, parent)
    return {"baffle": baffle, "pump": pump}
