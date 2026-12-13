"""hero_crossbow_bolt_mesh.py — Precision CNC Sleek Woven Carbon Bolt, Helical Vanes & 3-Blade Broadhead (<= 160 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]


def _set_faces_mat(verts: list[Any], mat_idx: int) -> None:
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx


def _add_helical_vane(bm: Any, base_ang: float, mat_idx: int) -> None:
    """Build a smooth beveled 2.5-deg helical-twisted aerodynamic crossbow vane (`X=0.044..0.106m`, height `11.0mm`)."""
    prof = (
        (0.00, 0.0005), (0.06, 0.0038), (0.14, 0.0068), (0.24, 0.0090), (0.36, 0.0103),
        (0.50, 0.0110), (0.64, 0.0111), (0.76, 0.0108), (0.86, 0.0100), (0.92, 0.0086),
        (0.96, 0.0064), (0.985, 0.0034), (1.00, 0.0010),
    )
    x0, x1, r_shaft, half_t, twist_rad = 0.044, 0.106, 0.00425, 0.00048, math.radians(14.0)
    st_rings: list[tuple[Any, ...]] = []
    for u, h in prof:
        x = x0 + (x1 - x0) * u
        a = base_ang + (u - 0.5) * twist_rad
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        r_mid, r_top = r_shaft + h * 0.84, r_shaft + h
        v0 = bm.verts.new((x, r_shaft * ca - half_t * tx, r_shaft * sa - half_t * ty))
        v1 = bm.verts.new((x, r_shaft * ca + half_t * tx, r_shaft * sa + half_t * ty))
        v2 = bm.verts.new((x, r_mid * ca + half_t * 0.72 * tx, r_mid * sa + half_t * 0.72 * ty))
        v3 = bm.verts.new((x, r_top * ca + half_t * 0.28 * tx, r_top * sa + half_t * 0.28 * ty))
        v4 = bm.verts.new((x, r_top * ca - half_t * 0.28 * tx, r_top * sa - half_t * 0.28 * ty))
        v5 = bm.verts.new((x, r_mid * ca - half_t * 0.72 * tx, r_mid * sa - half_t * 0.72 * ty))
        st_rings.append((v0, v1, v2, v3, v4, v5))
    for i in range(len(st_rings) - 1):
        ra, rb = st_rings[i], st_rings[i + 1]
        for k in range(6):
            k2 = (k + 1) % 6
            f = bm.faces.new((ra[k], ra[k2], rb[k2], rb[k]))
            f.material_index = mat_idx
    for end_f in (bm.faces.new(tuple(reversed(st_rings[0]))), bm.faces.new(st_rings[-1])):
        end_f.material_index = mat_idx


def _add_cnc_broadhead_blade(bm: Any, ang: float, mat_idx: int) -> None:
    """Build one razor-sharp swept CNC stainless broadhead blade with beveled cutting edge (`X=0.508..0.558m`)."""
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca
    # (x, r_inner, r_outer, half_thick_inner, half_thick_edge)
    stations = (
        (0.508, 0.0040, 0.0156, 0.00058, 0.00010),
        (0.516, 0.0038, 0.0148, 0.00054, 0.00010),
        (0.530, 0.0030, 0.0112, 0.00046, 0.00009),
        (0.544, 0.0021, 0.0068, 0.00038, 0.00008),
        (0.557, 0.0010, 0.0014, 0.00024, 0.00006),
    )
    rings: list[tuple[Any, Any, Any, Any]] = []
    for x, ri, ro, ti, te in stations:
        v0 = bm.verts.new((x, ri * ca - ti * tx, ri * sa - ti * ty))
        v1 = bm.verts.new((x, ri * ca + ti * tx, ri * sa + ti * ty))
        v2 = bm.verts.new((x, ro * ca + te * tx, ro * sa + te * ty))
        v3 = bm.verts.new((x, ro * ca - te * tx, ro * sa - te * ty))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        for quad in ((a0, b0, b3, a3), (a1, a2, b2, b1), (a3, b3, b2, a2), (a0, a1, b1, b0)):
            f = bm.faces.new(quad)
            f.material_index = mat_idx
    for end_f in (bm.faces.new(rings[0]), bm.faces.new(tuple(reversed(rings[-1])))):
        end_f.material_index = mat_idx


def build_sleek_hero_bolt(col: Any, mats: dict[str, Any], parent: Any, name: str = "Hero_Bolt_CNC") -> Any:
    """Build exact 0.560m (22 in) tactical crossbow bolt: woven carbon shaft, slim half-moon nock, 3 smooth beveled vanes & 3-blade broadhead."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    rot_y = Matrix.Rotation(math.radians(90.0), 4, "Y")

    # Material indices: 0=bolt_carbon_shaft, 1=bolt_stainless_broadhead, 2=bolt_fletching_crimson, 3=bolt_nock_hivis, 4=anodized_gunmetal
    # 1. Woven carbon-fiber shaft (X = +0.014 .. +0.500, r = 0.0044m)
    res_s = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=28, radius1=0.0044, radius2=0.0044, depth=0.486,
        matrix=Matrix.Translation((0.257, 0.0, 0.0)) @ rot_y,
    )
    _set_faces_mat(res_s["verts"], 0)

    # 2. Slim precision hi-vis half-moon nock collar + clean crescent bowstring cradle (X = -0.0012 .. +0.0155)
    res_nc = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=24, radius1=0.0045, radius2=0.0043, depth=0.0135,
        matrix=Matrix.Translation((0.0088, 0.0, 0.0)) @ rot_y,
    )
    _set_faces_mat(res_nc["verts"], 3)
    for sz in (-0.0033, +0.0033):
        res_p = bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation((0.0010, 0.0, sz)) @ Matrix.Diagonal((0.0044, 0.0052, 0.0019, 1.0)),
        )
        _set_faces_mat(res_p["verts"], 3)

    # 3. Three curved smooth beveled helical tactical fletching vanes (cock vane straight down -Z at -90 deg)
    for ang_deg in (-90.0, 30.0, 150.0):
        _add_helical_vane(bm, math.radians(ang_deg), mat_idx=2)

    # 4. Anodized aluminum insert collar (X = 0.498..0.508) + tapered stainless CNC broadhead ferrule & chisel tip (X = 0.508..0.560)
    res_col = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=24, radius1=0.0047, radius2=0.0044, depth=0.010,
        matrix=Matrix.Translation((0.503, 0.0, 0.0)) @ rot_y,
    )
    _set_faces_mat(res_col["verts"], 4)
    for cx, r1, r2, dep in ((0.524, 0.0043, 0.0024, 0.032), (0.550, 0.0024, 0.0003, 0.020)):
        res_f = bmesh.ops.create_cone(
            bm, cap_ends=True, segments=24, radius1=r1, radius2=r2, depth=dep,
            matrix=Matrix.Translation((cx, 0.0, 0.0)) @ rot_y,
        )
        _set_faces_mat(res_f["verts"], 1)

    # 5. Three razor-sharp swept CNC stainless broadhead blades (120 deg apart)
    for k in range(3):
        _add_cnc_broadhead_blade(bm, math.radians(k * 120.0 + 30.0), mat_idx=1)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_l].uv = (co.x * 16.0, math.atan2(co.z, co.y) / (2.0 * math.pi))

    me = bpy.data.meshes.new(f"{name}_Mesh")
    for mk in ("bolt_carbon_shaft", "bolt_stainless_broadhead", "bolt_fletching_crimson", "bolt_nock_hivis", "anodized_gunmetal"):
        me.materials.append(mats[mk])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = (p.material_index in (0, 2, 3, 4))
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj
