"""hero_minigun_mesh.py — Reusable CNC BMesh Primitives (Lathe, Spur Gears, Hex Bolts, Carved Inner Cam Cutaway
& Machined Multi-Lug Bolts) for `minigun-6000-rpm` (Blender 5.3.0, <= 185 lines).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import minigun_contract as C
import studio_animation as sa

CAM_OFFSET_X = -0.014


def _bm_mesh(name: str, bm: Any, mats_list: list[Any], smooth: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None: mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces: f.smooth = True
    bm.to_mesh(mesh); bm.free(); return mesh


def _bm_obj(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None, smooth: bool = True, shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, _bm_mesh(f"{name}_Mesh", bm, mats_list, smooth=smooth))
    obj.visible_shadow = shadow; col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _add_bevel(obj: Any, width: float = 0.0010, segs: int = 2) -> None:
    bv = obj.modifiers.new("CNC_Bevel", "BEVEL"); bv.width, bv.segments, bv.limit_method = width, segs, "ANGLE"


def _set_box_mat(bm: Any, mat_xf: Matrix, mat_idx: int, smooth: bool = False) -> None:
    vset = set(bmesh.ops.create_cube(bm, size=1.0, matrix=mat_xf)["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts): f.material_index, f.smooth = mat_idx, smooth


def _lathe_x(
    bm: Any, prof: list[tuple[float, float]], segs: int = 48, mat_idx: int = 0, cap0: bool = True, cap1: bool = True,
    y0: float = 0.0, z0: float = 0.0, flute_n: int = 0, flute_amp: float = 0.0, flute_x: tuple[float, float] = (0.0, 0.0),
    smooth_side: bool = True,
) -> None:
    """Revolve `(x, r)` around `+X` axis at `(y0, z0)` with optional CNC cooling flutes."""
    rings = []
    for x, r in prof:
        in_f = flute_n > 0 and flute_x[0] <= x <= flute_x[1]
        rings.append([bm.verts.new((x, y0 + (r - flute_amp * max(0.0, math.cos(flute_n * math.tau * k / segs)) if in_f else r) * math.cos(math.tau * k / segs), z0 + (r - flute_amp * max(0.0, math.cos(flute_n * math.tau * k / segs)) if in_f else r) * math.sin(math.tau * k / segs))) for k in range(segs)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k])); f.material_index, f.smooth = mat_idx, smooth_side
    if cap0 and rings: f = bm.faces.new(list(reversed(rings[0]))); f.material_index, f.smooth = mat_idx, False
    if cap1 and rings: f = bm.faces.new(rings[-1]); f.material_index, f.smooth = mat_idx, False


def _add_hex_bolt(bm: Any, pos: Vector, rot_m: Matrix, r: float = 0.0034, h: float = 0.0032, mat_idx: int = 1) -> None:
    prof = ((0.0, r * 1.15), (h * 0.25, r * 1.15), (h * 0.28, r), (h * 0.88, r), (h, r * 0.78))
    rings = [[bm.verts.new(pos + rot_m @ Vector((rad * math.cos(math.tau * k / 6), rad * math.sin(math.tau * k / 6), z))) for k in range(6)] for z, rad in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(6):
            f = bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k])); f.material_index, f.smooth = mat_idx, False
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx; bm.faces.new(rings[-1]).material_index = mat_idx


def _add_spur_gear_x(bm: Any, x0: float, x1: float, r_root: float, r_tip: float, teeth: int, mat_idx: int = 0) -> None:
    n, r0_v, r1_v = teeth * 4, [], []
    for k in range(n):
        ang, r = math.tau * k / n, (r_tip if (k % 4) in (1, 2) else r_root)
        cy, cz = r * math.cos(ang), r * math.sin(ang)
        r0_v.append(bm.verts.new((x0, cy, cz))); r1_v.append(bm.verts.new((x1, cy, cz)))
    c0, c1 = bm.verts.new((x0, 0.0, 0.0)), bm.verts.new((x1, 0.0, 0.0))
    for k in range(n):
        kn = (k + 1) % n
        f = bm.faces.new((r0_v[k], r0_v[kn], r1_v[kn], r1_v[k])); f.material_index, f.smooth = mat_idx, False
        bm.faces.new((c0, r0_v[kn], r0_v[k])).material_index = mat_idx; bm.faces.new((c1, r1_v[k], r1_v[kn])).material_index = mat_idx


def _sweep_tube(bm: Any, pts: list[Vector], radius: float, segs: int = 16, mat_idx: int = 0, closed: bool = False) -> None:
    n, rings = len(pts), []
    for i, p in enumerate(pts):
        p0, p1 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)], pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        t = (p1 - p0).normalized()
        u = t.cross(Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(math.tau * k / segs) + v * math.sin(math.tau * k / segs)) * radius) for k in range(segs)])
    for r0, r1 in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k])); f.material_index, f.smooth = mat_idx, True
    if not closed:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx; bm.faces.new(rings[-1]).material_index = mat_idx


def _add_arc_collar(bm: Any, x0: float, x1: float, r_in: float, r_out: float, angs: list[float]) -> None:
    """Watertight exterior CNC rib arc spanning `angs` (outer gunmetal 0, cut end faces 2)."""
    n = len(angs) - 1
    vi0 = [bm.verts.new((x0, r_in * math.cos(a), r_in * math.sin(a))) for a in angs]
    vi1 = [bm.verts.new((x1, r_in * math.cos(a), r_in * math.sin(a))) for a in angs]
    vo0 = [bm.verts.new((x0, r_out * math.cos(a), r_out * math.sin(a))) for a in angs]
    vo1 = [bm.verts.new((x1, r_out * math.cos(a), r_out * math.sin(a))) for a in angs]
    for k in range(n):
        for verts, mi, sm in (((vo0[k], vo0[k + 1], vo1[k + 1], vo1[k]), 0, True), ((vi0[k + 1], vi0[k], vi1[k], vi1[k + 1]), 0, True),
                              ((vo0[k + 1], vo0[k], vi0[k], vi0[k + 1]), 0, False), ((vo1[k], vo1[k + 1], vi1[k + 1], vi1[k]), 0, False)):
            f = bm.faces.new(verts); f.material_index, f.smooth = mi, sm
    for verts in ((vo0[0], vi0[0], vi1[0], vo1[0]), (vi0[-1], vo0[-1], vo1[-1], vi1[-1])):
        f = bm.faces.new(verts); f.material_index, f.smooth = 2, False


def add_cnc_cutaway_shell(bm: Any, a0_deg: float = -96.0, a1_deg: float = 96.0, segs: int = 64) -> None:
    """Solid 192-deg CNC housing with BOLD RECESSED HELICAL S-CURVE CAM TRACK carved into inner dark wall.
    Materials: 0=gunmetal outer, 1=dark bore, 2=milled cut faces, 3=warm amber-gold cam rails/center trace, 4=bronze groove bed.
    """
    angs = [math.radians(sa.lerp(a0_deg, a1_deg, k / float(segs))) for k in range(segs + 1)]
    r_ins = (0.0592, 0.0592, 0.0656, 0.0656, 0.0656, 0.0656, 0.0592, 0.0592)
    r_out = 0.0705
    in_rings: list[list[Any]] = [[] for _ in range(8)]
    out_rings: list[list[Any]] = [[] for _ in range(8)]
    for a in angs:
        xc = C.bolt_cam_x(a) + CAM_OFFSET_X
        xs = (-0.126, xc - 0.0094, xc - 0.0064, xc - 0.0022, xc + 0.0022, xc + 0.0064, xc + 0.0094, 0.070)
        ca, sa_v = math.cos(a), math.sin(a)
        for s in range(8):
            in_rings[s].append(bm.verts.new((xs[s], r_ins[s] * ca, r_ins[s] * sa_v)))
            out_rings[s].append(bm.verts.new((xs[s], r_out * ca, r_out * sa_v)))
    # Segs: 0=dark aft wall, 1=amber chamfer, 2=recessed bed, 3=central amber S-trace, 4=recessed bed, 5=amber chamfer, 6=dark fwd wall
    in_mats = (1, 3, 4, 3, 4, 3, 1)
    for s in range(7):
        i0, i1, o0, o1 = in_rings[s], in_rings[s + 1], out_rings[s], out_rings[s + 1]
        for k in range(segs):
            fo = bm.faces.new((o0[k], o0[k + 1], o1[k + 1], o1[k])); fo.material_index, fo.smooth = 0, True
            fi = bm.faces.new((i0[k + 1], i0[k], i1[k], i1[k + 1])); fi.material_index, fi.smooth = in_mats[s], (s not in (1, 5))
        fb = bm.faces.new((o0[0], i0[0], i1[0], o1[0])); fb.material_index, fb.smooth = 2, False
        ft = bm.faces.new((i0[-1], o0[-1], o1[-1], i1[-1])); ft.material_index, ft.smooth = 2, False
    for k in range(segs):
        f0 = bm.faces.new((out_rings[0][k + 1], out_rings[0][k], in_rings[0][k], in_rings[0][k + 1])); f0.material_index, f0.smooth = 2, False
        f1 = bm.faces.new((out_rings[-1][k], out_rings[-1][k + 1], in_rings[-1][k + 1], in_rings[-1][k])); f1.material_index, f1.smooth = 2, False
    for rx0, rx1 in ((-0.096, -0.088), (-0.032, -0.024), (0.032, 0.040)):
        _add_arc_collar(bm, rx0, rx1, 0.0702, 0.0728, angs)


def build_machined_bolt_bmesh() -> Any:
    """CNC M134 bolt: faceted gunmetal carrier (0), recessed firing-pin channel (2), beveled locking lugs,
    extractor claw, and bright selective gold cam-follower roller bearing (1). ZERO glassy mercury capsule!
    """
    bm = bmesh.new()
    _lathe_x(bm, [(-0.028, 0.0052), (-0.025, 0.0080), (-0.017, 0.0080), (-0.015, 0.0072), (-0.003, 0.0072),
                  (-0.001, 0.0084), (0.005, 0.0084), (0.007, 0.0092), (0.014, 0.0090), (0.016, 0.0068)],
             segs=12, mat_idx=0, smooth_side=False)
    for dz in (-0.0046, 0.0046):
        _set_box_mat(bm, Matrix.Translation((-0.009, 0.0065, dz)) @ Matrix.Diagonal((0.034, 0.0042, 0.0026, 1.0)), 0)
    _set_box_mat(bm, Matrix.Translation((-0.009, 0.0062, 0.0)) @ Matrix.Diagonal((0.032, 0.0024, 0.0044, 1.0)), 2)
    _set_box_mat(bm, Matrix.Translation((0.010, 0.0, 0.0)) @ Matrix.Diagonal((0.0075, 0.0218, 0.0048, 1.0)), 0)
    _set_box_mat(bm, Matrix.Translation((0.010, 0.0, 0.0)) @ Matrix.Diagonal((0.0075, 0.0048, 0.0204, 1.0)), 0)
    _set_box_mat(bm, Matrix.Translation((0.0175, 0.0064, 0.0)) @ Matrix.Diagonal((0.0085, 0.0026, 0.0042, 1.0)), 0)
    _set_box_mat(bm, Matrix.Translation((0.0212, 0.0048, 0.0)) @ Matrix.Diagonal((0.0024, 0.0042, 0.0040, 1.0)), 0)
    rx90 = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for rad, depth, y_pos, mi in ((0.0028, 0.0085, 0.0124, 0), (0.0048, 0.0072, 0.0206, 1), (0.0036, 0.0022, 0.0246, 1)):
        vset = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=rad, radius2=rad * (0.92 if y_pos > 0.022 else 1.0), depth=depth, matrix=Matrix.Translation((CAM_OFFSET_X, y_pos, 0.0)) @ rx90)["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts): f.material_index, f.smooth = mi, True
    return bm
