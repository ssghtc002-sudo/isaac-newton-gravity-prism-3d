"""hero_vector.py — CNC-Machined KRISS Vector .45 ACP & Super-V Recoil Mechanism (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import vector_contract as C

_SLIDER_LOWER_LOCAL = (-0.018, 0.0, -0.008)


def _mat(mats: dict[str, Any], key: str, fallback: str = "vector_black_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.02, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _add_prism_y(bm: Any, pts_xz: tuple[tuple[float, float], ...], y0: float, y1: float, mi: int = 0, bev: float = 0.0014, segs: int = 2) -> None:
    vf = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    vb = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    for f in (bm.faces.new(vf), bm.faces.new(list(reversed(vb)))):
        f.material_index = mi
    for i in range(len(vf)):
        j = (i + 1) % len(vf)
        bm.faces.new((vf[i], vf[j], vb[j], vb[i])).material_index = mi
    if bev > 0.0:
        vset = set(vf) | set(vb)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset], offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)


def _add_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float = 0.0009, segs: int = 2, xform: Matrix | None = None) -> None:
    bverts: set[Any] = set()
    xf = xform if xform is not None else Matrix.Identity(4)
    for loc, dims, mi in specs:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=xf @ Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        for v in res["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts], offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None, arc: tuple[float, float] | None = None) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    a0, a1 = (0.0, 2.0 * math.pi) if arc is None else arc
    closed = arc is None
    angs = [a0 + (a1 - a0) * (k / float(segs)) for k in range(segs if closed else segs + 1)]
    rings = [
        [bm.verts.new(pt((x, 0.0, 0.0)))] if (r <= 1e-6 and closed) else [
            bm.verts.new(pt((x, r * math.cos(th), r * math.sin(th)))) for th in angs
        ] for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs if closed else k + 1
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm
    if not closed and len(rings) >= 3:
        for end_k, flip in ((0, True), (segs, False)):
            loop_v = [r[end_k] for r in rings[:-1]]
            bm.faces.new(list(reversed(loop_v)) if flip else loop_v).material_index = prof[0][2]


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, segs: int = 32, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-6:
        return
    q = Vector((1.0, 0.0, 0.0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    ch = min(0.0005, 0.25 * r)
    _revolve_x(bm, ((0.0, 0.0, mi), (0.0, r - ch, mi), (ch, r, mi), (d.length - ch, r, mi), (d.length, r - ch, mi), (d.length, 0.0, mi)), segs=segs, xform=Matrix.Translation(v0) @ q)


def _add_tube_x(bm: Any, x0: float, x1: float, r_in: float, r_out: float, segs: int = 44, mi: int = 0, cut_arc: tuple[float, float] | None = None) -> None:
    ch = min(0.00045, 0.22 * (r_out - r_in))
    prof = ((x0, r_in + ch, mi), (x0 + ch, r_in, mi), (x1 - ch, r_in, mi), (x1, r_in + ch, mi),
            (x1, r_out - ch, mi), (x1 - ch, r_out, mi), (x0 + ch, r_out, mi), (x0, r_out - ch, mi), (x0, r_in + ch, mi))
    _revolve_x(bm, prof, segs=segs, arc=cut_arc)


def _build_receiver_and_stock(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """CNC-machined KRISS Vector FDE polymer upper/lower housing, folding stock, grip & sapphire cutaway."""
    bm = bmesh.new()
    # Strictly convex CNC-beveled prisms: upper receiver, open -Y lower housing, grip & folding stock (STOCK_REAR_X=-0.340)
    prisms = (
        (((-0.145, 0.022), (0.108, 0.022), (0.115, 0.036), (0.106, 0.060), (-0.145, 0.060)), -0.022, 0.022, 0, 0.0020),
        (((-0.102, 0.024), (0.060, 0.024), (0.036, -0.142), (0.006, -0.158), (-0.092, -0.158), (-0.102, -0.144)), 0.014, 0.022, 0, 0.0018),
        (((0.048, 0.024), (0.115, 0.024), (0.115, -0.036), (0.060, -0.044), (0.048, -0.036)), -0.022, 0.022, 0, 0.0018),
        (((-0.096, 0.022), (0.050, 0.022), (0.030, -0.140), (0.004, -0.154), (-0.090, -0.154), (-0.096, -0.140)), 0.011, 0.015, 1, 0.0006),
        (((-0.102, 0.024), (-0.094, 0.024), (-0.094, -0.154), (-0.102, -0.144)), -0.022, 0.016, 0, 0.0012),
        (((-0.096, -0.156), (0.008, -0.156), (0.006, -0.161), (-0.092, -0.161)), -0.022, 0.016, 1, 0.0008),
        (((0.038, -0.022), (0.056, -0.022), (0.036, -0.142), (0.020, -0.142)), -0.022, 0.016, 0, 0.0014),
        (((-0.145, 0.028), (-0.104, 0.024), (-0.112, -0.016), (-0.144, -0.014)), -0.016, 0.016, 0, 0.0020),
        (((-0.144, -0.010), (-0.112, -0.010), (-0.128, -0.088), (-0.160, -0.084)), -0.0155, 0.0155, 0, 0.0022),
        (((-0.114, -0.014), (-0.088, -0.014), (-0.088, -0.019), (-0.116, -0.019)), -0.008, 0.008, 0, 0.0008),
        (((-0.154, 0.018), (-0.142, 0.018), (-0.142, 0.056), (-0.154, 0.056)), -0.017, 0.017, 1, 0.0014),
        (((-0.332, 0.034), (-0.152, 0.038), (-0.152, 0.054), (-0.332, 0.052)), -0.013, 0.013, 0, 0.0018),
        (((-0.332, -0.012), (-0.152, 0.018), (-0.152, 0.029), (-0.332, 0.002)), -0.011, 0.011, 0, 0.0015),
        (((-0.340, -0.022), (-0.324, -0.020), (-0.324, 0.054), (-0.340, 0.054)), -0.015, 0.015, 1, 0.0022),
        (((-0.244, 0.006), (-0.232, 0.008), (-0.232, 0.042), (-0.244, 0.042)), -0.010, 0.010, 0, 0.0012),
    )
    for poly, y0, y1, mi, bv in prisms:
        _add_prism_y(bm, poly, y0, y1, mi, bv)
    _add_blocks(bm, (
        ((-0.022, -0.020, 0.024), (0.158, 0.0045, 0.0055), 1), ((-0.044, -0.020, -0.156), (0.106, 0.0045, 0.0055), 1),
        ((-0.098, -0.020, -0.066), (0.006, 0.0045, 0.178), 1), ((0.084, -0.021, 0.042), (0.034, 0.003, 0.010), 1),
        ((0.066, -0.023, 0.029), (0.030, 0.004, 0.006), 1), ((-0.114, -0.023, 0.028), (0.016, 0.005, 0.006), 1),
        ((-0.095, 0.0, 0.004), (0.006, 0.005, 0.018), 1),
    ), bev=0.0006)
    for px, pz in ((-0.128, 0.038), (-0.096, 0.034), (0.042, 0.034), (-0.096, -0.144), (0.004, -0.146), (0.040, -0.030)):
        _add_cyl(bm, (px, -0.0235, pz), (px, 0.0235, pz), 0.0028, segs=24, mi=1)
    body = _finish_bmesh("Vector_Receiver_Body", bm, (_mat(mats, "vector_fde_polymer"), _mat(mats, "vector_black_steel")), col, parent=parent)

    # Crystal-clear sapphire cutaway side cover on camera-facing -Y flank (visible_shadow=False)
    bm_s = bmesh.new()
    _add_prism_y(bm_s, ((-0.094, 0.022), (0.048, 0.022), (0.042, -0.036), (0.024, -0.140), (0.004, -0.154), (-0.090, -0.154), (-0.094, -0.140)), -0.0222, -0.0192, 0, 0.0010)
    sapphire = _finish_bmesh("Vector_Sapphire_Side_Cover", bm_s, _mat(mats, "sapphire_side_cover"), col, parent=parent, cast_shadow=False)
    return body, sapphire


def _build_rail_optics_barrel_mag(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Full-length Picatinny rail, flip-up irons, reflex optic, fluted .45 barrel + square shroud & 14-deg mag."""
    bm = bmesh.new()
    _add_prism_y(bm, ((-0.142, 0.059), (0.112, 0.059), (0.112, 0.0645), (-0.142, 0.0645)), -0.0105, 0.0105, 0, 0.0007)
    _add_blocks(bm, tuple(((((-0.136 + i * 0.010), 0.0, 0.0663), (0.0052, 0.0212, 0.0034), 0) for i in range(25))), bev=0.0004, segs=1)
    _add_blocks(bm, (
        ((-0.130, 0.0, 0.075), (0.014, 0.020, 0.014), 0), ((0.102, 0.0, 0.076), (0.014, 0.018, 0.016), 0),
        ((-0.004, 0.0, 0.073), (0.058, 0.024, 0.010), 0), ((-0.004, -0.012, 0.088), (0.048, 0.004, 0.022), 0),
        ((-0.004, 0.012, 0.088), (0.048, 0.004, 0.022), 0), ((-0.004, 0.0, 0.098), (0.044, 0.026, 0.004), 0),
    ), bev=0.0009)
    _add_cyl(bm, (-0.004, -0.0155, 0.084), (-0.004, -0.0115, 0.084), 0.0042, segs=24, mi=1)
    # Low-bore-axis heavy fluted .45 ACP barrel (breech cutaway faces -Y camera; barrel ends at MUZZLE_X=+0.245m)
    _add_tube_x(bm, -0.002, C.BARREL_START_X + 0.006, C.BORE_RADIUS_M, 0.0098, segs=32, mi=0, cut_arc=(math.radians(-110.0), math.radians(110.0)))
    _add_tube_x(bm, C.BARREL_START_X, C.MUZZLE_X - 0.022, C.BORE_RADIUS_M, 0.0096, segs=44, mi=0)
    for k in range(6):
        th = k * (math.pi / 3.0)
        _add_cyl(bm, (0.052, 0.0096 * math.cos(th), 0.0096 * math.sin(th)), (0.214, 0.0096 * math.cos(th), 0.0096 * math.sin(th)), 0.0012, segs=12, mi=0)
    _add_tube_x(bm, C.MUZZLE_X - 0.024, C.MUZZLE_X, C.BORE_RADIUS_M + 0.0005, 0.0114, segs=40, mi=0)
    for bx in (C.MUZZLE_X - 0.016, C.MUZZLE_X - 0.007):
        _add_tube_x(bm, bx - 0.002, bx + 0.002, 0.0102, 0.0124, segs=36, mi=0)
    # Iconic KRISS chamfered square vented barrel shroud (X=+0.115..+0.222)
    _add_prism_y(bm, ((0.115, 0.018), (0.222, 0.018), (0.222, 0.012), (0.115, 0.012)), -0.0165, 0.0165, 0, 0.0012)
    _add_prism_y(bm, ((0.115, -0.012), (0.222, -0.012), (0.222, -0.018), (0.115, -0.018)), -0.0165, 0.0165, 0, 0.0012)
    for sx in (0.119, 0.144, 0.169, 0.194, 0.218):
        _add_blocks(bm, (((sx, -0.0145, 0.0), (0.008, 0.004, 0.032), 0), ((sx, 0.0145, 0.0), (0.008, 0.004, 0.032), 0)), bev=0.0006)
    _add_cyl(bm, (0.106, 0.0, 0.038), (0.122, 0.0, 0.038), 0.0105, segs=32, mi=0)
    steel_hw = _finish_bmesh("Vector_Rail_Barrel_Shroud", bm, (_mat(mats, "vector_black_steel"), _mat(mats, "superv_cam_gold")), col, parent=parent)

    # Iconic 14-deg forward-canted extended .45 ACP magazine (MAG_TOP_POS -> MAG_BOT_POS) + 3 stacked brass rounds
    bm_m, mt, mb = bmesh.new(), Vector(C.MAG_TOP_POS), Vector(C.MAG_BOT_POS)
    mag_len = (mb - mt).length
    mag_xf = Matrix.Translation(mt) @ Matrix.Rotation(math.radians(-C.MAG_CANT_DEG), 4, "Y")
    _add_blocks(bm_m, (
        ((0.0, 0.0, -0.5 * mag_len), (0.031, 0.023, mag_len), 0),
        ((0.0, 0.0, -0.016), (0.035, 0.026, 0.026), 0),
        ((0.0, 0.0, -mag_len + 0.012), (0.035, 0.026, 0.020), 1),
    ), bev=0.0014, xform=mag_xf)
    r45 = ((-0.011, 0.0, 2), (-0.011, 0.0059, 2), (0.011, 0.0059, 2), (0.011, 0.0057, 3), (0.017, 0.0054, 3), (0.021, 0.0036, 3), (0.023, 0.0, 3))
    for k in range(3):
        _revolve_x(bm_m, r45, segs=32, xform=Matrix.Translation(mt + Vector((0.004 * k, -0.006, -0.013 * (k + 1)))) @ Matrix.Rotation(math.radians(-6.0), 4, "Y"))
    mag_obj = _finish_bmesh("Vector_Extended_Mag45", bm_m, (
        _mat(mats, "vector_black_steel"), _mat(mats, "vector_fde_polymer"), _mat(mats, "brass_casing"), _mat(mats, "copper_bullet"),
    ), col, parent=parent)
    return steel_hw, mag_obj


def _build_superv_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """V-shaped gold cam guide rails, twin vertical rods, bolt, articulated slider, push-link, tungsten CW & 22-coil spring."""
    # 1. V-shaped curved steel cam guide rails + twin vertical linear guide rods + central spring guide rod
    bm_c = bmesh.new()
    _add_blocks(bm_c, (
        ((-0.044, 0.006, 0.0155), (0.102, 0.008, 0.004), 0), ((-0.044, 0.006, -0.0145), (0.098, 0.008, 0.004), 0),
        ((C.CW_X, 0.008, -0.088), (0.042, 0.005, 0.132), 1),
    ), bev=0.0005)
    for poly in (
        ((-0.010, -0.012), (-0.056, -0.012), (-0.062, -0.019), (-0.010, -0.019)),
        ((-0.056, -0.013), (-0.071, -0.026), (-0.064, -0.033), (-0.050, -0.020)),
        ((-0.071, -0.026), (-0.055, -0.052), (-0.048, -0.046), (-0.064, -0.024)),
        ((-0.055, -0.048), (-0.048, -0.048), (-0.048, -0.148), (-0.055, -0.148)),
        ((-0.020, -0.026), (-0.013, -0.026), (-0.013, -0.148), (-0.020, -0.148)),
    ):
        _add_prism_y(bm_c, poly, 0.004, 0.011, 0, 0.0006)
    _add_cyl(bm_c, (C.SLIDER_PIVOT_POS[0], -0.015, C.SLIDER_PIVOT_POS[2]), (C.SLIDER_PIVOT_POS[0], 0.012, C.SLIDER_PIVOT_POS[2]), 0.0046, segs=32, mi=0)
    for gx in (C.CW_X - 0.017, C.CW_X + 0.017):
        _add_cyl(bm_c, (gx, 0.002, C.SPRING_FLOOR_Z), (gx, 0.002, -0.016), 0.0024, segs=24, mi=1)
    _add_cyl(bm_c, (C.CW_X, 0.0, C.SPRING_FLOOR_Z), (C.CW_X, 0.0, -0.062), 0.0036, segs=28, mi=1)
    cam_rails = _finish_bmesh("Vector_SuperV_Cam_Rails", bm_c, (_mat(mats, "superv_cam_gold"), _mat(mats, "vector_black_steel")), col, parent=parent)

    # 2. Horizontal Delayed-Blowback Bolt (bolt_x: -0.018 -> -0.074)
    bm_b = bmesh.new()
    _add_prism_y(bm_b, ((-0.020, -0.011), (0.015, -0.011), (0.015, 0.012), (-0.014, 0.012), (-0.020, 0.006)), -0.012, 0.012, 0, 0.0010)
    _add_blocks(bm_b, (((0.006, -0.0115, 0.003), (0.014, 0.0035, 0.0045), 1), ((-0.008, -0.0115, -0.004), (0.018, 0.003, 0.005), 1)), bev=0.0004)
    _add_cyl(bm_b, (-0.010, -0.014, -0.007), (-0.010, 0.014, -0.007), 0.0032, segs=24, mi=1)
    bolt = _finish_bmesh("Vector_SuperV_Bolt", bm_b, (_mat(mats, "vector_black_steel"), _mat(mats, "superv_cam_gold")), col, parent=parent)

    # 3. Articulated Pivoting Steel Slider Arm hinged at SLIDER_PIVOT_POS (-0.046, 0, -0.022)
    bm_sl = bmesh.new()
    _add_prism_y(bm_sl, ((-0.0055, 0.025), (0.0055, 0.025), (0.0065, -0.004), (-0.0065, -0.004)), -0.011, 0.005, 0, 0.0008)
    _add_prism_y(bm_sl, ((0.004, 0.002), (0.002, -0.008), (-0.021, -0.012), (-0.022, -0.003)), -0.011, 0.005, 0, 0.0008)
    _add_cyl(bm_sl, (0.0, -0.013, 0.0), (0.0, 0.008, 0.0), 0.0068, segs=32, mi=0)
    _add_cyl(bm_sl, (0.0, -0.013, 0.022), (0.0, 0.008, 0.022), 0.0032, segs=24, mi=1)
    _add_cyl(bm_sl, (_SLIDER_LOWER_LOCAL[0], -0.013, _SLIDER_LOWER_LOCAL[2]), (_SLIDER_LOWER_LOCAL[0], 0.008, _SLIDER_LOWER_LOCAL[2]), 0.0030, segs=24, mi=1)
    slider = _finish_bmesh("Vector_SuperV_Slider_Arm", bm_sl, (_mat(mats, "superv_cam_gold"), _mat(mats, "vector_black_steel")), col, parent=parent)
    slider.location = C.SLIDER_PIVOT_POS

    # 4. Push-Link connecting slider lower lobe to counterweight top clevis
    bm_lk = bmesh.new()
    _add_prism_y(bm_lk, ((0.0, -0.0035), (1.0, -0.0035), (1.0, 0.0035), (0.0, 0.0035)), -0.006, 0.004, 0, 0.0006)
    push_link = _finish_bmesh("Vector_SuperV_Push_Link", bm_lk, _mat(mats, "superv_cam_gold"), col, parent=parent)

    # 5. Heavy Tungsten/Steel Counterweight Block (CW_X=-0.034, Z=-0.038 -> -0.110)
    bm_cw, w_x, h_z, w_y = bmesh.new(), 0.0165, C.CW_HALF_H, C.CW_HALF_W
    cw_poly = ((-w_x, -h_z + 0.003), (-w_x + 0.003, -h_z), (w_x - 0.003, -h_z), (w_x, -h_z + 0.003),
               (w_x, h_z - 0.003), (w_x - 0.003, h_z), (-w_x + 0.003, h_z), (-w_x, h_z - 0.003))
    _add_prism_y(bm_cw, cw_poly, -w_y, w_y, 0, 0.0014)
    _add_blocks(bm_cw, (
        ((-w_x - 0.001, 0.002, 0.0), (0.006, 0.009, 0.024), 1), ((w_x + 0.001, 0.002, 0.0), (0.006, 0.009, 0.024), 1),
        ((0.0, -w_y - 0.0008, 0.007), (0.022, 0.0024, 0.0045), 1), ((0.0, -w_y - 0.0008, -0.007), (0.022, 0.0024, 0.0045), 1),
    ), bev=0.0005)
    _add_cyl(bm_cw, (0.0, -w_y - 0.002, 0.011), (0.0, w_y + 0.001, 0.011), 0.0032, segs=24, mi=1)
    cw = _finish_bmesh("Vector_SuperV_Counterweight", bm_cw, (_mat(mats, "tungsten_counterweight"), _mat(mats, "superv_cam_gold")), col, parent=parent)

    # 6. 22-Coil 3D Helical Vertical Recoil Spring anchored at (CW_X, 0, SPRING_FLOOR_Z=-0.156m)
    coils, pts_per, segs, cr, wr, l0 = 22, 12, 10, 0.0080, 0.00125, C.SPRING_REST_LEN
    bm_sp, n_steps, rings = bmesh.new(), coils * pts_per, []
    for i in range(n_steps + 1):
        u, th = i / float(n_steps), 2.0 * math.pi * coils * (i / float(n_steps))
        rad = Vector((math.cos(th), math.sin(th), 0.0))
        tang = Vector((-2.0 * math.pi * coils * cr * math.sin(th), 2.0 * math.pi * coils * cr * math.cos(th), l0)).normalized()
        bn, c = tang.cross(rad).normalized(), Vector((cr * math.cos(th), cr * math.sin(th), l0 * u))
        rings.append([bm_sp.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm_sp.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    bm_sp.faces.new(list(reversed(rings[0]))); bm_sp.faces.new(rings[-1])
    spring = _finish_bmesh("Vector_SuperV_Recoil_Spring", bm_sp, _mat(mats, "spring_steel"), col, parent=parent)
    spring.location = (C.CW_X, 0.0, C.SPRING_FLOOR_Z)
    return {"cam_rails": cam_rails, "bolt": bolt, "slider": slider, "push_link": push_link, "counterweight": cw, "spring": spring}


def _build_brand_engraving(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Vector_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0056, 0.0007, 0.00008, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.05
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new("Engraving_GoyalSMo_SuperV", curve)
    obj.location, obj.rotation_euler, obj.parent = C.BRAND_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    obj.data.materials.append(_mat(mats, "brand_white"))
    col.objects.link(obj)
    return obj


def _animate_superv(recoil_rig: Any, mech: dict[str, Any]) -> None:
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=6, dense_windows=((38, 118), (488, 736), (760, 922)))
    bolt, slider, link, cw, spring = mech["bolt"], mech["slider"], mech["push_link"], mech["counterweight"], mech["spring"]
    px, _, pz = C.SLIDER_PIVOT_POS
    lx, _, lz = _SLIDER_LOWER_LOCAL
    for f in kfs:
        ff = float(f)
        recoil_rig.rotation_euler = (0.0, -math.radians(C.recoil_pitch_deg(ff)), 0.0); recoil_rig.keyframe_insert("rotation_euler", frame=f)
        bolt.location = (C.bolt_x(ff), 0.0, 0.0); bolt.keyframe_insert("location", frame=f)
        ang = math.radians(C.slider_angle_deg(ff))
        slider.rotation_euler = (0.0, ang, 0.0); slider.keyframe_insert("rotation_euler", frame=f)
        cw_z = C.counterweight_z(ff)
        cw.location = (C.CW_X, 0.0, cw_z); cw.keyframe_insert("location", frame=f)
        spring.scale = (1.0, 1.0, C.spring_scale_z(ff)); spring.keyframe_insert("scale", frame=f)
        ax, az = px + lx * math.cos(ang) + lz * math.sin(ang), pz - lx * math.sin(ang) + lz * math.cos(ang)
        dx, dz = C.CW_X - ax, (cw_z + 0.011) - az
        link.location, link.rotation_euler, link.scale = (ax, 0.0, az), (0.0, -math.atan2(dz, dx), 0.0), (max(0.008, math.hypot(dx, dz)), 1.0, 1.0)
        for dp in ("location", "rotation_euler", "scale"):
            link.keyframe_insert(dp, frame=f)
    SA.set_fcurve_interp((recoil_rig, slider, link), interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp((bolt, cw, link), interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp((spring, link), interp="LINEAR", data_paths=("scale",))


def build_hero_vector(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble CNC-machined KRISS Vector .45 ACP, sapphire side cover & animated Super-V mechanism."""
    vec_root = _make_empty("Hero_Vector_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    recoil_rig = _make_empty("Vector_Recoil_Rig", C.GRIP_PIVOT_POS, col, parent=vec_root)
    gx, gy, gz = C.GRIP_PIVOT_POS
    gun_frame = _make_empty("Vector_Gun_Frame", (-gx, -gy, -gz), col, parent=recoil_rig)
    body, sapphire = _build_receiver_and_stock(col, mats, gun_frame)
    steel_hw, mag_obj = _build_rail_optics_barrel_mag(col, mats, gun_frame)
    mech = _build_superv_internals(col, mats, gun_frame)
    engraving = _build_brand_engraving(col, mats, gun_frame)
    _animate_superv(recoil_rig, mech)
    return {
        "root": vec_root, "recoil_rig": recoil_rig, "gun_frame": gun_frame,
        "body": body, "sapphire_cover": sapphire, "steel_hardware": steel_hw,
        "magazine": mag_obj, "engraving": engraving, **mech,
    }
