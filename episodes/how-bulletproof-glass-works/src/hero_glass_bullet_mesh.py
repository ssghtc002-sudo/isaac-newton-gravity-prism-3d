"""hero_glass_bullet_mesh.py — Real 9x19mm FMJ bullet mesh (staged GLB / CNC lathe) with visible helical rifling (<= 200 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _engrave_bullet_rifling_and_crimp(bm: Any) -> None:
    """Engrave subtle 6-groove helical rifling on bearing band, rolled copper heel & recessed lead base."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        u = C.clamp((x + L) / max(1e-6, L), 0.0, 1.0)
        r, ang = math.hypot(y, z), math.atan2(z, y)
        if r > 1e-5:
            bearing = C.smoothstep(0.09, 0.15, u) * (1.0 - C.smoothstep(0.50, 0.58, u))
            g_raw = max(0.0, (math.sin(6.0 * ang + x * 540.0) - 0.26) / 0.74)
            crimp = math.exp(-(((u - 0.14) / 0.015) ** 2))
            r_new = r - 0.022 * R * bearing * (g_raw ** 0.75) - 0.016 * R * crimp
            if u < 0.055:
                r_new -= 0.055 * R * (1.0 - u / 0.055)
            s = max(1e-4, r_new) / r
            y, z = y * s, z * s
        # Deeply recess inner lead core (`r < 0.78*R`) inside rolled copper heel cup (zero bright base rim)
        if u < 0.030 and r < 0.78 * R:
            x = -L + 0.032 * L * max(0.0, 1.0 - (r / (0.78 * R)) ** 2)
        v.co = Vector((x, y, z))


def _assign_bullet_face_mats(bm: Any) -> None:
    """Assign `lead_core` (slot 1) ONLY to recessed interior base faces (`r < 0.78*R`); outer heel stays copper."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    for f in bm.faces:
        c = f.calc_center_median()
        u_f = (c.x + L) / max(1e-6, L)
        r_f = math.hypot(c.y, c.z)
        is_lead_base = (u_f < 0.035) and (r_f < 0.78 * R)
        f.material_index = 1 if is_lead_base else 0
        f.smooth = not is_lead_base


def build_bullet_cnc_lathe(copper_mat: Any, lead_mat: Any) -> Any:
    """Build a glass-smooth 360 deg 28x96 CNC lathe 9x19mm FMJ bullet (recessed bruised lead core inside copper heel)."""
    bm = bmesh.new()
    n_seg, L, R = 96, C.BULLET_LEN, C.BULLET_RADIUS
    profile = (
        (-L, 0.0005), (-L, R * 0.74), (-L, R * 0.88), (-L * 0.96, R * 0.975), (-L * 0.90, R),
        (-L * 0.82, R), (-L * 0.72, R), (-L * 0.62, R), (-L * 0.56, R * 0.985), (-L * 0.50, R),
        (-L * 0.44, R * 0.992), (-L * 0.39, R * 0.974), (-L * 0.34, R * 0.946), (-L * 0.29, R * 0.906),
        (-L * 0.24, R * 0.852), (-L * 0.20, R * 0.796), (-L * 0.16, R * 0.724), (-L * 0.125, R * 0.640),
        (-L * 0.095, R * 0.552), (-L * 0.070, R * 0.464), (-L * 0.050, R * 0.382), (-L * 0.034, R * 0.302),
        (-L * 0.022, R * 0.228), (-L * 0.013, R * 0.162), (-L * 0.006, R * 0.102), (-L * 0.002, R * 0.048), (0.0, 0.0005),
    )
    rings = [[bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)] for xv, rad in profile]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    _engrave_bullet_rifling_and_crimp(bm)
    _assign_bullet_face_mats(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new("Hero_9mm_FMJ_Bullet_Mesh")
    for m in (copper_mat, lead_mat):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def try_import_real_bullet_mesh(copper_mat: Any, lead_mat: Any) -> Any | None:
    """Import staged `bullet_9mm_parabellum.glb`, scale to bore (`BULLET_RADIUS`), engrave rifling & recessed lead base."""
    glb = _EP_ASSETS / "bullet_9mm_parabellum.glb"
    if not glb.is_file():
        return None
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=str(glb))
    except Exception:
        return None
    added = [o for o in bpy.data.objects if o not in before]
    bullet_obj = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
    if bullet_obj is None:
        for o in added:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    bm = bmesh.new()
    bm.from_mesh(bullet_obj.data)
    bmesh.ops.transform(bm, matrix=bullet_obj.matrix_world, verts=list(bm.verts))
    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)

    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((0.0, math.pi * 0.5, 0.0), "XYZ").to_matrix(), verts=list(bm.verts))
    xs, ys, zs = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts], [v.co.z for v in bm.verts]
    if not xs or (max(xs) - min(xs)) < 1e-6:
        bm.free()
        return None
    x_max, x_min = max(xs), min(xs)
    cy, cz, span_x = 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs)), x_max - x_min
    r_hi = [math.hypot(v.co.y - cy, v.co.z - cz) for v in bm.verts if v.co.x > x_max - 0.12 * span_x]
    r_lo = [math.hypot(v.co.y - cy, v.co.z - cz) for v in bm.verts if v.co.x < x_min + 0.12 * span_x]
    if r_hi and r_lo and (sum(r_hi) / len(r_hi)) > (sum(r_lo) / len(r_lo)):
        bmesh.ops.rotate(bm, cent=(0.5 * (x_min + x_max), cy, cz), matrix=Euler((0.0, 0.0, math.pi), "XYZ").to_matrix(), verts=list(bm.verts))
        xs = [v.co.x for v in bm.verts]
        x_max, x_min = max(xs), min(xs)
    rad_cur = max(0.5 * (max(ys) - min(ys)), 0.5 * (max(zs) - min(zs)), 1e-6)
    sx, sr = C.BULLET_LEN / (x_max - x_min), C.BULLET_RADIUS / rad_cur
    for v in bm.verts:
        v.co = Vector(((v.co.x - x_max) * sx, (v.co.y - cy) * sr, (v.co.z - cz) * sr))

    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, smooth=0.25, use_grid_fill=True)
    _engrave_bullet_rifling_and_crimp(bm)
    _assign_bullet_face_mats(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new("Hero_9mm_FMJ_Real_Mesh")
    for m in (copper_mat, lead_mat):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    return mesh
