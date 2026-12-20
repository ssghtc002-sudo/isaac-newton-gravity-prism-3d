"""hero_gastank.py — Authentic Stamped Automotive Steel Fuel Tank, Pinch-Seam Flange, Straps, Pump & `GOYAL S MO` Cradle (<= 310 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402
import hero_gastank_internals as HI  # noqa: E402
import studio_animation as SA  # noqa: E402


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


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.004, segs: int = 2, mat_idx: int = 0) -> None:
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


def _add_tube_curve(bm: Any, pts: list[tuple[float, float, float]], radius: float, segs: int = 24, mat_idx: int = 0) -> None:
    rings: list[list[Any]] = []
    for i, p in enumerate(pts):
        v = Vector(p)
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))
        u_ax = t.cross(up).normalized()
        v_ax = t.cross(u_ax).normalized()
        rings.append([bm.verts.new(v + (u_ax * math.cos(2 * math.pi * s / segs) + v_ax * math.sin(2 * math.pi * s / segs)) * radius) for s in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = mat_idx, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _add_left_wall_with_hole(bm: Any, t: float, mat_ext: int, mat_int: int, mat_rim: int) -> None:
    """Stamped left steel wall at X = TANK_X0 with true 32-segment circular 9mm bullet bore."""
    x_out, x_in = C.TANK_X0, C.TANK_X0 + t
    hy, hz, hr = C.HOLE_Y, C.HOLE_Z, C.HOLE_RADIUS
    y0, y1, z0, z1 = C.TANK_Y0 + t, C.TANK_Y1 - t, C.TANK_Z0 + 0.018, C.TANK_Z1 - 0.018
    n = 32
    in_out, in_in, ex_out, ex_in = [], [], [], []
    for i in range(n):
        ang = 2.0 * math.pi * i / float(n)
        cy, cz = math.cos(ang), math.sin(ang)
        in_out.append(bm.verts.new((x_out, hy + cy * hr, hz + cz * hr)))
        in_in.append(bm.verts.new((x_in, hy + cy * hr, hz + cz * hr)))
        ty = ((y1 - hy) / cy if cy > 1e-6 else ((y0 - hy) / cy if cy < -1e-6 else 1e9))
        tz = ((z1 - hz) / cz if cz > 1e-6 else ((z0 - hz) / cz if cz < -1e-6 else 1e9))
        s = min(abs(ty), abs(tz))
        by, bz = C.clamp(hy + cy * s, y0, y1), C.clamp(hz + cz * s, z0, z1)
        ex_out.append(bm.verts.new((x_out, by, bz)))
        ex_in.append(bm.verts.new((x_in, by, bz)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ex_out[i], ex_out[ni], in_out[ni], in_out[i])).material_index = mat_ext
        bm.faces.new((in_in[i], in_in[ni], ex_in[ni], ex_in[i])).material_index = mat_int
        f_bore = bm.faces.new((in_out[i], in_out[ni], in_in[ni], in_in[i]))
        f_bore.material_index, f_bore.smooth = mat_rim, True


def _add_chamfered_shell_cap(bm: Any, z_base: float, z_outer: float, w: float, d: float, mat_idx: int) -> None:
    """Stamped drawn automotive top/bottom tank crown with generous 24mm chamfered shoulders (ZERO toaster-box corners!)."""
    mid_z = 0.5 * (z_base + z_outer)
    h = abs(z_outer - z_base)
    _add_box(bm, (0.0, 0.0, mid_z), (w - 0.008, d - 0.008, h), bev=0.014, segs=4, mat_idx=mat_idx)
    # Recessed strap channel pads flanking X = +/-0.195
    for cx, cw in ((-0.265, 0.092), (0.0, 0.305), (0.265, 0.092)):
        sign = 1.0 if z_outer > z_base else -1.0
        _add_box(bm, (cx, 0.0, z_outer + sign * 0.004), (cw, d - 0.048, 0.012), bev=0.006, segs=3, mat_idx=mat_idx)


def _build_tank_body_and_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Authentic stamped galvanized automotive steel tank shell, pinched weld seam, stamped inner wall & lock-ring."""
    bm = bmesh.new()
    t = C.TANK_WALL_T
    w, d, h = 2.0 * C.TANK_HALF_X, 2.0 * C.TANK_HALF_Y, 2.0 * C.TANK_HALF_Z
    cz = C.TANK_CENTER[2]

    # Chamfered stamped automotive shell (back, right, beveled top crown, beveled lower sump, drilled left wall)
    _add_box(bm, (0.0, C.TANK_Y1 - 0.5 * t, cz), (w - 0.006, t + 0.004, h - 0.024), bev=0.006, segs=3, mat_idx=0)
    _add_box(bm, (C.TANK_X1 - 0.5 * t, 0.0, cz), (t + 0.004, d - 0.012, h - 0.024), bev=0.006, segs=3, mat_idx=0)
    _add_chamfered_shell_cap(bm, C.TANK_Z1 - 0.022, C.TANK_Z1, w, d, mat_idx=0)
    _add_chamfered_shell_cap(bm, C.TANK_Z0 + 0.022, C.TANK_Z0, w, d, mat_idx=0)
    _add_left_wall_with_hole(bm, t, mat_ext=0, mat_int=2, mat_rim=1)

    # Authentic welded horizontal pinch-seam flange around left, back, right perimeter + spot-weld dimples
    _add_box(bm, (0.0, C.TANK_Y1 + 0.010, cz), (w + 0.044, 0.024, 0.011), bev=0.0025, segs=2, mat_idx=0)
    _add_box(bm, (C.TANK_X1 + 0.010, 0.008, cz), (0.024, d + 0.020, 0.011), bev=0.0025, segs=2, mat_idx=0)
    _add_box(bm, (C.TANK_X0 - 0.010, 0.068, cz), (0.024, d - 0.115, 0.011), bev=0.0025, segs=2, mat_idx=0)
    for wx in (-0.28, -0.18, -0.08, 0.02, 0.12, 0.22, 0.30):
        _add_cyl(bm, (wx, C.TANK_Y1 + 0.014, cz - 0.007), (wx, C.TANK_Y1 + 0.014, cz + 0.007), 0.0045, 0.0045, segs=12, mat_idx=1)

    # Stamped exterior stiffening embossments on back & right walls
    for rz in (cz - 0.082, cz + 0.082):
        _add_box(bm, (0.0, C.TANK_Y1 + 0.003, rz), (w - 0.11, 0.009, 0.032), bev=0.004, segs=2, mat_idx=0)

    # Stamped dark-silver galvanized interior back/floor/side liners WITH 3D horizontal ribs & vertical weld seams!
    y_in = C.TANK_Y1 - t - 0.003
    _add_box(bm, (0.0, y_in, cz), (w - 2 * t - 0.004, 0.004, h - 0.036), bev=0.0, mat_idx=2)
    _add_box(bm, (0.0, 0.0, C.TANK_Z0 + 0.013), (w - 2 * t - 0.004, d - 2 * t - 0.004, 0.004), bev=0.0, mat_idx=2)
    _add_box(bm, (C.TANK_X1 - t - 0.003, 0.0, cz), (0.004, d - 2 * t - 0.004, h - 0.036), bev=0.0, mat_idx=2)
    # 3D horizontal stamped stiffening ribs + midline inner pinch-seam groove on inner back wall
    for rz in (cz - 0.095, cz - 0.032, cz + 0.032, cz + 0.095):
        _add_box(bm, (0.0, y_in - 0.005, rz), (w - 0.070, 0.008, 0.022), bev=0.0035, segs=2, mat_idx=2)
    # Vertical stamped weld seams + recessed channels on inner back wall & inner floor sump ribs
    for wx in (-0.210, 0.030, 0.255):
        _add_box(bm, (wx, y_in - 0.0035, cz), (0.007, 0.005, h - 0.044), bev=0.002, segs=2, mat_idx=2)
    for fx in (-0.220, -0.020, 0.120):
        _add_box(bm, (fx, 0.0, C.TANK_Z0 + 0.017), (0.026, d - 0.070, 0.006), bev=0.0025, segs=2, mat_idx=2)

    # Automotive angled steel filler neck tube + rubber coupling collar + vented knurled cap on top-right
    _add_tube_curve(bm, [
        (0.245, 0.025, C.TANK_Z1 - 0.008), (0.285, 0.035, C.TANK_Z1 + 0.048),
        (0.355, 0.052, C.TANK_Z1 + 0.095), (0.415, 0.064, C.TANK_Z1 + 0.125),
    ], 0.022, segs=24, mat_idx=0)
    _add_cyl(bm, (0.270, 0.032, C.TANK_Z1 + 0.030), (0.312, 0.042, C.TANK_Z1 + 0.064), 0.026, 0.026, segs=24, mat_idx=4)
    _add_cyl(bm, (0.402, 0.062, C.TANK_Z1 + 0.118), (0.436, 0.068, C.TANK_Z1 + 0.136), 0.030, 0.028, segs=28, mat_idx=4)

    # Top fuel-pump sending unit lock-ring flange aligned with detailed internal pump module (px=-0.095, py=0.022)
    px, py = -0.095, 0.022
    _add_cyl(bm, (px, py, C.TANK_Z1 + 0.006), (px, py, C.TANK_Z1 + 0.020), 0.076, 0.074, segs=36, mat_idx=5)
    _add_cyl(bm, (px, py, C.TANK_Z1 + 0.018), (px, py, C.TANK_Z1 + 0.026), 0.060, 0.058, segs=32, mat_idx=1)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        tx, ty = px + math.cos(ang) * 0.076, py + math.sin(ang) * 0.076
        _add_box(bm, (tx, ty, C.TANK_Z1 + 0.018), (0.016, 0.016, 0.008), bev=0.002, segs=1, mat_idx=5)
    for k in range(8):
        ang = k * (math.pi / 4.0) + 0.2
        bx, by = px + math.cos(ang) * 0.052, py + math.sin(ang) * 0.052
        _add_cyl(bm, (bx, by, C.TANK_Z1 + 0.024), (bx, by, C.TANK_Z1 + 0.033), 0.0065, 0.0065, segs=6, mat_idx=3)

    # Smooth curved supply & return braided fuel hoses with brass ferrule elbows on top bulkhead
    for ox, hz_top, rad in ((-0.022, 0.066, 0.0082), (0.022, 0.054, 0.0072)):
        pts = [
            (px + ox, py, C.TANK_Z1 + 0.024), (px + ox, py + 0.005, C.TANK_Z1 + hz_top * 0.72),
            (px + ox * 1.2, py + 0.032, C.TANK_Z1 + hz_top), (px + ox * 1.6, py + 0.095, C.TANK_Z1 + hz_top - 0.004),
            (px + ox * 1.9, py + 0.165, C.TANK_Z1 + hz_top - 0.028), (px + ox * 2.0, py + 0.215, C.TANK_Z0 + 0.075),
        ]
        _add_tube_curve(bm, pts, rad, segs=18, mat_idx=4)
        _add_cyl(bm, (px + ox, py, C.TANK_Z1 + 0.022), (px + ox, py, C.TANK_Z1 + 0.042), rad * 1.38, rad * 1.38, segs=16, mat_idx=3)

    body = _finish("Hero_Tank_MainBody", bm, [
        mats["tank_steel"], mats["tank_cut_edge"], mats["tank_interior"],
        mats["brass_fitting"], mats["rubber_hose"], mats["pump_steel"],
    ], col, parent)

    # Subtle dark-steel cutaway section rim visible ONLY during Beat 2 open cutaway (ZERO silver picture frame when closed!)
    bm_r = bmesh.new()
    _add_box(bm_r, (0.0, C.TANK_Y0 + 0.004, C.TANK_Z1 - 0.011), (w - 0.018, 0.009, 0.009), bev=0.002, segs=2, mat_idx=0)
    _add_box(bm_r, (0.0, C.TANK_Y0 + 0.004, C.TANK_Z0 + 0.011), (w - 0.018, 0.009, 0.009), bev=0.002, segs=2, mat_idx=0)
    _add_box(bm_r, (C.TANK_X0 + 0.006, C.TANK_Y0 + 0.004, cz), (0.009, 0.009, h - 0.024), bev=0.002, segs=2, mat_idx=0)
    _add_box(bm_r, (C.TANK_X1 - 0.006, C.TANK_Y0 + 0.004, cz), (0.009, 0.009, h - 0.024), bev=0.002, segs=2, mat_idx=0)
    cut_rim = _finish("Hero_Tank_CutRim", bm_r, [mats["tank_cut_edge"]], col, parent)
    SA.keyframe_visibility(cut_rim, [(1, False), (C.EV["cutaway_open_start"] + 8, True), (C.EV["cutaway_close_end"] - 6, False)])

    # Seamless stamped Front Panel + Front Pinch-Seam + Front Strap Segments (100% HIDDEN strictly BEFORE frame 408!)
    bm_f = bmesh.new()
    _add_box(bm_f, (0.0, C.TANK_Y0 + 0.5 * t, cz), (w - 0.006, t + 0.003, h - 0.022), bev=0.009, segs=3, mat_idx=0)
    _add_box(bm_f, (0.0, C.TANK_Y0 - 0.010, cz), (w + 0.032, 0.022, 0.011), bev=0.0025, segs=2, mat_idx=0)
    for rz in (cz - 0.082, cz + 0.082):
        _add_box(bm_f, (0.0, C.TANK_Y0 - 0.005, rz), (w - 0.12, 0.011, 0.036), bev=0.005, segs=3, mat_idx=0)
    for sx in (-0.195, 0.195):
        _add_box(bm_f, (sx, C.TANK_Y0 - 0.011, cz), (0.034, 0.007, h - 0.016), bev=0.002, segs=2, mat_idx=1)
    front_panel = _finish("Hero_Tank_FrontPanel", bm_f, [mats["tank_front"], mats["tank_strap_front"]], col, parent)
    SA.keyframe_visibility(front_panel, [(1, True), (C.EV["cutaway_open_end"] + 1, False), (C.EV["cutaway_close_start"], True)])

    # Invisible shadow-ray-only attenuator across cutaway opening (tames harsh direct sun rectangle in Beat 2 ONLY!)
    bm_sc = bmesh.new()
    y_sc = C.TANK_Y0 - 0.001
    v_sc = [
        bm_sc.verts.new((C.TANK_X0 + 0.004, y_sc, C.TANK_Z0 + 0.010)),
        bm_sc.verts.new((C.TANK_X1 - 0.004, y_sc, C.TANK_Z0 + 0.010)),
        bm_sc.verts.new((C.TANK_X1 - 0.004, y_sc, C.TANK_Z1 - 0.010)),
        bm_sc.verts.new((C.TANK_X0 + 0.004, y_sc, C.TANK_Z1 - 0.010)),
    ]
    bm_sc.faces.new(v_sc)
    sun_ctl = _finish("Hero_Cutaway_SunControl", bm_sc, [mats["cutaway_sun_control"]], col, parent)
    sun_ctl.visible_camera = sun_ctl.visible_diffuse = sun_ctl.visible_glossy = sun_ctl.visible_transmission = False
    sun_ctl.visible_shadow = True
    SA.keyframe_visibility(sun_ctl, [(1, False), (C.EV["cutaway_open_start"] + 6, True), (C.EV["cutaway_close_end"] - 4, False)])

    # Pre-impact seamless hole plug (hides at f=128) + crisp inward-peeled shiny steel entry burr collar (appears f=128)
    bm_pl = bmesh.new()
    _add_cyl(bm_pl, (C.TANK_X0 - 0.0005, C.HOLE_Y, C.HOLE_Z), (C.TANK_X0 + t, C.HOLE_Y, C.HOLE_Z), C.HOLE_RADIUS + 0.001, C.HOLE_RADIUS + 0.001, segs=32, mat_idx=0)
    plug = _finish("Hero_Hole_Plug", bm_pl, [mats["tank_steel"]], col, parent)
    SA.keyframe_visibility(plug, [(1, True), (C.EV["bullet_impact"], False)])

    bm_br = bmesh.new()
    n_b, r_b = 32, C.HOLE_RADIUS
    r_out = [bm_br.verts.new((C.TANK_X0 - 0.003, C.HOLE_Y + math.cos(2 * math.pi * i / n_b) * (r_b * 1.48), C.HOLE_Z + math.sin(2 * math.pi * i / n_b) * (r_b * 1.48))) for i in range(n_b)]
    r_lip = [bm_br.verts.new((C.TANK_X0 + 0.010, C.HOLE_Y + math.cos(2 * math.pi * i / n_b) * (r_b * 0.94), C.HOLE_Z + math.sin(2 * math.pi * i / n_b) * (r_b * 0.94))) for i in range(n_b)]
    for i in range(n_b):
        ni = (i + 1) % n_b
        f = bm_br.faces.new((r_out[i], r_out[ni], r_lip[ni], r_lip[i]))
        f.material_index, f.smooth = 0, True
    _add_cyl(bm_br, (C.TANK_X0 + 0.010, C.HOLE_Y, C.HOLE_Z), (C.TANK_X0 + 0.014, C.HOLE_Y, C.HOLE_Z), r_b * 0.92, r_b * 0.92, segs=24, mat_idx=1)
    burr = _finish("Hero_Hole_Burr", bm_br, [mats["pump_steel"], mats["hole_dark"]], col, parent)
    SA.keyframe_visibility(burr, [(1, False), (C.EV["bullet_impact"], True)])
    return {"body": body, "cut_rim": cut_rim, "front_panel": front_panel, "sun_ctl": sun_ctl, "plug": plug, "burr": burr}


def _build_welded_cradle_and_straps(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Heavy welded proving-ground steel test cradle flush on Z=0 + recessed galvanized straps + `GOYAL S MO` stencil."""
    bm = bmesh.new()
    z_rail = C.TANK_Z0 - 0.018
    _add_box(bm, (0.0, -0.172, z_rail), (0.70, 0.042, 0.040), bev=0.004, segs=2, mat_idx=0)
    _add_box(bm, (0.0,  0.172, z_rail), (0.70, 0.042, 0.040), bev=0.004, segs=2, mat_idx=0)
    _add_box(bm, (0.0, -0.200, C.BRAND_POS[2]), (0.64, 0.036, 0.068), bev=0.004, segs=2, mat_idx=0)
    for sx in (-0.26, 0.26):
        _add_box(bm, (sx, 0.0, z_rail), (0.042, 0.38, 0.040), bev=0.004, segs=2, mat_idx=0)

    for lx in (-0.30, 0.30):
        for ly in (-0.172, 0.172):
            fx, fy = lx * 1.14, ly * 1.24
            _add_cyl(bm, (fx, fy, 0.016), (lx, ly, z_rail), 0.023, 0.021, segs=18, mat_idx=0)
            _add_box(bm, (fx, fy, 0.009), (0.105, 0.105, 0.018), bev=0.003, segs=2, mat_idx=0)
            for bx in (-0.033, 0.033):
                for by in (-0.033, 0.033):
                    _add_cyl(bm, (fx + bx, fy + by, 0.018), (fx + bx, fy + by, 0.031), 0.0075, 0.0075, segs=6, mat_idx=2)
    _add_box(bm, (0.0, -0.206, 0.21), (0.66, 0.030, 0.030), bev=0.003, segs=2, mat_idx=0)
    _add_box(bm, (0.0,  0.206, 0.21), (0.66, 0.030, 0.030), bev=0.003, segs=2, mat_idx=0)
    for lx in (-0.33, 0.33):
        _add_box(bm, (lx, 0.0, 0.21), (0.030, 0.42, 0.030), bev=0.003, segs=2, mat_idx=0)

    # Twin dark galvanized mounting straps seated cleanly in recessed tank channels over EPDM rubber pads
    for sx in (-0.195, 0.195):
        _add_box(bm, (sx, 0.0, C.TANK_Z1 + 0.011), (0.034, 0.402, 0.007), bev=0.002, segs=2, mat_idx=3)
        _add_box(bm, (sx, 0.0, C.TANK_Z1 + 0.005), (0.042, 0.394, 0.005), bev=0.001, segs=1, mat_idx=1)
        _add_box(bm, (sx, C.TANK_Y1 + 0.014, C.TANK_CENTER[2]), (0.034, 0.007, 0.345), bev=0.002, segs=2, mat_idx=3)
        _add_cyl(bm, (sx, C.TANK_Y1 + 0.022, C.TANK_Z0 - 0.035), (sx, C.TANK_Y1 + 0.022, C.TANK_Z0 + 0.030), 0.0065, 0.0065, segs=12, mat_idx=2)

    cradle = _finish("Hero_Steel_Cradle", bm, [mats["cradle_steel"], mats["rubber_hose"], mats["brass_fitting"], mats["tank_strap"]], col, parent)

    fc = bpy.data.curves.new("Brand_GoyalSMo_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fc.size, fc.space_character, fc.extrude, fc.bevel_depth, fc.bevel_resolution = 0.035, 1.15, 0.0015, 0.0004, 2
    brand_obj = bpy.data.objects.new("Hero_Brand_GoyalSMo", fc)
    brand_obj.location = C.BRAND_POS
    brand_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    brand_obj.data.materials.append(mats["brand_stencil"])
    brand_obj.parent = parent
    col.objects.link(brand_obj)
    return {"cradle": cradle, "brand": brand_obj}


def build_hero_gastank(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble satin galvanized automotive fuel tank, detailed internals, CNC cutaway front panel & welded cradle."""
    parent = local_roots["tank"]
    tank = _build_tank_body_and_internals(col, mats, parent)
    internals = HI.build_tank_internals(col, mats, parent)
    cradle = _build_welded_cradle_and_straps(col, mats, parent)
    return {**tank, **internals, **cradle}
