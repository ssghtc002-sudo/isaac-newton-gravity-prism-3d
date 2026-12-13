"""cannon_env_arch.py — Planked Weathered-Oak Warship Bulwark, Ringbolts & Tapered Banded Mast (<= 175 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C

VEC3 = tuple[float, float, float]


def finish_mesh(col: Any, name: str, bm: Any, mats: Any, loc: VEC3 = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    mat_list = mats if isinstance(mats, (list, tuple)) else ([mats] if mats is not None else [])
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    col.objects.link(obj)
    return obj


def _uv_box_faces(faces: Any, uv_layer: Any, uv_scale: float, horiz_along: str = "Y") -> None:
    """90deg-rotated box UVs (`V` along horizontal plank axis so `brown_planks_03` seams run strictly horizontal)."""
    for face in faces:
        ax, ay, az = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
        for lp in face.loops:
            c = lp.vert.co
            if ax >= ay and ax >= az:
                u, v = (c.z, c.y) if horiz_along == "Y" else (c.y, c.z)
            elif ay >= az:
                u, v = (c.z, c.x)
            else:
                u, v = (c.x, c.y) if horiz_along == "Y" else (c.y, c.x)
            lp[uv_layer].uv = (u * uv_scale, v * uv_scale)


def _make_box(col: Any, name: str, center: VEC3, size: VEC3, mat: Any, uv_scale: float = 0.55) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(0.012, min(size) * 0.12), segments=2, affect="EDGES")
    _uv_box_faces(bm.faces, bm.loops.layers.uv.new("UVMap"), uv_scale)
    return finish_mesh(col, name, bm, mat, loc=center)


def _make_planked_bulwark(col: Any, name: str, center: VEC3, size: VEC3, n_planks: int, oak: Any, iron: Any, bolt_ys: tuple[float, ...]) -> Any:
    """Stacked horizontal weathered-oak bulwark strakes with recessed seams, bevels & forged iron bolt heads."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    sx, sy, sz = size
    gap = 0.0045
    ph = (sz - gap * max(0, n_planks - 1)) / float(n_planks)
    for ip in range(n_planks):
        pz = -0.5 * sz + 0.5 * ph + ip * (ph + gap)
        jit = 0.003 * math.sin(ip * 2.1 + center[1])
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((jit, 0.0, pz)) @ Matrix.Diagonal((sx + 2.0 * abs(jit), sy, ph, 1.0)))
        vs = set(res["verts"])
        es = [e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs]
        bmesh.ops.bevel(bm, geom=es, offset=min(0.008, ph * 0.10), segments=2, affect="EDGES")
    _uv_box_faces(bm.faces, uv_layer, 0.52, horiz_along="Y")
    for f in bm.faces:
        f.material_index = 0
    for by in bolt_ys:
        ly = by - center[1]
        if abs(ly) > 0.5 * sy - 0.04:
            continue
        for ip in range(n_planks):
            pz = -0.5 * sz + 0.5 * ph + ip * (ph + gap)
            for sgn in (-1.0, 1.0):
                res_b = bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.015, radius2=0.012, depth=0.018,
                    matrix=Matrix.Translation((sgn * (0.5 * sx + 0.006), ly, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
                )
                bvs = set(res_b["verts"])
                for f in bm.faces:
                    if all(v in bvs for v in f.verts):
                        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish_mesh(col, name, bm, [oak, iron], loc=center)


def _make_ringbolt(col: Any, name: str, loc: VEC3, iron_mat: Any) -> Any:
    """Protruding forged iron bulwark ringbolt (backplate seated at local_x=+0.045 on bulwark, heavy torus ring at local_x=-0.025)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.058, radius2=0.052, depth=0.028,
                          matrix=Matrix.Translation((0.045, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.020, radius2=0.018, depth=0.068,
                          matrix=Matrix.Translation((0.015, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    segs, ring_r, tube_r = 24, 0.068, 0.016
    loops = [
        [bm.verts.new((-0.025 + tube_r * math.sin(2.0 * math.pi * j / 10), (ring_r + tube_r * math.cos(2.0 * math.pi * j / 10)) * math.cos(2.0 * math.pi * i / segs), (ring_r + tube_r * math.cos(2.0 * math.pi * j / 10)) * math.sin(2.0 * math.pi * i / segs) - 0.025)) for j in range(10)]
        for i in range(segs)
    ]
    for i in range(segs):
        a, b = loops[i], loops[(i + 1) % segs]
        for j in range(10):
            bm.faces.new((a[j], b[j], b[(j + 1) % 10], a[(j + 1) % 10]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish_mesh(col, name, bm, iron_mat, loc=loc, smooth=True)


def _make_weathered_mast(col: Any, base_loc: VEC3, oak: Any, iron: Any, rope: Any) -> list[Any]:
    """Tall tapered 13.5m smooth weathered timber mast with forged iron bands & soaring rigging shrouds."""
    bm, segs, h, r0, r1, nz = bmesh.new(), 32, 13.50, 0.26, 0.14, 18
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings = [
        [bm.verts.new(((r0 + (r1 - r0) * (iz / nz)) * math.cos(2.0 * math.pi * ia / segs),
                       (r0 + (r1 - r0) * (iz / nz)) * math.sin(2.0 * math.pi * ia / segs), h * (iz / nz))) for ia in range(segs)]
        for iz in range(nz + 1)
    ]
    for iz in range(nz):
        for ia in range(segs):
            ia2 = (ia + 1) % segs
            f = bm.faces.new((rings[iz][ia], rings[iz][ia2], rings[iz + 1][ia2], rings[iz + 1][ia]))
            f.material_index = 0
            u0, u1 = ia / float(segs) * 1.6, (ia + 1) / float(segs) * 1.6
            v0, v1 = iz / float(nz) * 5.8, (iz + 1) / float(nz) * 5.8
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    for zb in (0.75, 2.05, 3.35, 4.65, 5.95, 7.25, 8.55, 9.85, 11.15):
        rb = r0 + (r1 - r0) * (zb / h) + 0.008
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=rb, radius2=rb, depth=0.068, matrix=Matrix.Translation((0.0, 0.0, zb)))
        bvs = set(res["verts"])
        for f in bm.faces:
            if all(v in bvs for v in f.verts):
                f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = [finish_mesh(col, "Env_Rigging_Mast_Port", bm, [oak, iron], loc=base_loc, smooth=True)]

    top_p = Vector((base_loc[0], base_loc[1], 11.20))
    for idx, ry in enumerate((3.10, 4.35, 5.60)):
        p0, p1 = Vector((C.BULWARK_X + 0.06, ry, 1.84)), top_p + Vector((0.0, (idx - 1) * 0.08, 0.0))
        d = p1 - p0
        bm_s = bmesh.new()
        uv_s = bm_s.loops.layers.uv.new("UVMap")
        t = d.normalized()
        n1 = t.cross(Vector((0.0, 0.0, 1.0))).normalized()
        n2 = t.cross(n1).normalized()
        r_sh, nr = 0.018, 10
        r_a = [bm_s.verts.new(p0 + (n1 * math.cos(2.0 * math.pi * j / nr) + n2 * math.sin(2.0 * math.pi * j / nr)) * r_sh) for j in range(nr)]
        r_b = [bm_s.verts.new(p1 + (n1 * math.cos(2.0 * math.pi * j / nr) + n2 * math.sin(2.0 * math.pi * j / nr)) * r_sh) for j in range(nr)]
        for j in range(nr):
            j2 = (j + 1) % nr
            f = bm_s.faces.new((r_a[j], r_b[j], r_b[j2], r_a[j2]))
            for lp, uv in zip(f.loops, ((0.0, j / nr), (d.length * 4.0, j / nr), (d.length * 4.0, (j + 1) / nr), (0.0, (j + 1) / nr))):
                lp[uv_s].uv = uv
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        out.append(finish_mesh(col, f"Env_PortShroud_{idx + 1}", bm_s, rope, smooth=True))
    return out


def build_warship_architecture(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Open weather gun deck: horizontal-planked oak bulwark, protruding X=2.42 ringbolts, clean left deck & 13.5m mast."""
    oak = mats.get("oak_bulwark") or mats.get("oak_carriage")
    iron = mats.get("iron_ball")
    rope = mats.get("hemp_rope_uv") or mats.get("hemp_rope")
    bx = C.BULWARK_X
    objs = [
        _make_planked_bulwark(col, "Env_Bulwark_PortWall", (bx + 0.06, 4.24, 0.88), (0.28, 7.56, 1.76), 8, oak, iron, (0.62, 1.24, 2.05, 2.85, 3.80, 4.95)),
        _make_planked_bulwark(col, "Env_Gunport_Sill", (bx + 0.06, -0.32, 0.29), (0.30, 1.62, 0.58), 3, oak, iron, (-0.88, -0.32, 0.24)),
        _make_planked_bulwark(col, "Env_Bulwark_StbdRingPost", (bx + 0.05, -1.04, 0.44), (0.26, 0.46, 0.88), 4, oak, iron, (-1.12, -0.94)),
    ]
    specs = (
        ("Env_Bulwark_PortCapRail", (bx + 0.06, 4.24, 1.81), (0.38, 7.64, 0.11)),
        ("Env_Bulwark_PortKnee_01", (bx - 0.16, 1.24, 0.56), (0.24, 0.18, 1.12)),
        ("Env_Bulwark_PortKnee_02", (bx - 0.16, 2.85, 0.56), (0.24, 0.18, 1.12)),
        ("Env_Bulwark_Waterway", (bx - 0.16, 2.20, 0.07), (0.22, 10.8, 0.14)),
        ("Env_Hull_ExteriorDrop", (bx + 0.12, 1.10, -1.16), (0.26, 13.0, 2.48)),
        ("Env_Quarterdeck_Step", (-4.95, 3.80, 0.22), (3.10, 6.80, 0.44)),
        ("Env_Quarterdeck_Coaming", (-3.44, 3.80, 0.48), (0.12, 6.76, 0.08)),
    )
    objs.extend(_make_box(col, nm, ctr, sz, oak) for nm, ctr, sz in specs)
    objs.append(_make_ringbolt(col, "Env_Ringbolt_Port", (2.42, C.RINGBOLT_PORT[1], C.RINGBOLT_PORT[2]), iron))
    objs.append(_make_ringbolt(col, "Env_Ringbolt_Stbd", (2.42, C.RINGBOLT_STBD[1], C.RINGBOLT_STBD[2]), iron))
    objs.extend(_make_weathered_mast(col, (-0.80, 4.95, 0.0), oak, iron, rope))
    return objs
