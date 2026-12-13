"""hero_target_deck.py — Wide Enemy Warship Gun-Deck, Bulwark Wall, Gunport, Railing & Rigging (<= 130 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _uv_box_oak(bm: Any, uv_scale: float = 0.52) -> None:
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            c = lp.vert.co
            u, v = (c.z, c.y) if ax >= ay and ax >= az else ((c.z, c.x) if ay >= az else (c.y, c.x))
            lp[uv_l].uv = (u * uv_scale, v * uv_scale)


def build_enemy_warship_deck(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Wide enemy warship gun-deck extending past frame edges: oak deck, bulwark wall, gunport, railing & rigging."""
    oak = mats.get("oak_deck") or mats.get("target_wood")
    bul = mats.get("oak_bulwark") or mats.get("oak_carriage") or oak
    iron = mats.get("iron_ball")
    rope = mats.get("hemp_rope_uv") or mats.get("hemp_rope")
    tx, tz = C.TARGET_X, C.TARGET_DECK_Z

    # 1. Wide planked enemy warship gun-deck (X: 7.06..14.86m world; Y: -4.4..+3.5m) + deep dark timber hull
    bm_d = bmesh.new()
    for ip in range(28):
        py = -4.20 + ip * 0.28
        res = bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((1.50, py, -0.055)) @ Matrix.Diagonal((7.80, 0.265, 0.11, 1.0)))
        vs = set(res["verts"])
        es = [e for e in bm_d.edges if e.verts[0] in vs and e.verts[1] in vs]
        bmesh.ops.bevel(bm_d, geom=es, offset=0.008, segments=2, affect="EDGES")
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((1.50, -0.45, -1.22)) @ Matrix.Diagonal((7.70, 7.80, 2.22, 1.0)))
    _uv_box_oak(bm_d, 0.52)
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    deck_obj = _mesh_obj("Env_Target_Deck_Platform", bm_d, col, [oak], parent=env_root, loc=(tx, 0.0, tz))

    # 2. Far-side weathered oak bulwark wall (Y=+2.35m) with open gunport cutout, knees, cap rail & stout railing
    bm_b = bmesh.new()
    bul_parts = (
        ((-1.25, 2.35, 0.84), (2.35, 0.28, 1.68)),
        (( 3.35, 2.35, 0.84), (4.15, 0.28, 1.68)),
        (( 0.60, 2.35, 0.30), (1.38, 0.28, 0.60)),
        (( 1.50, 2.35, 1.72), (7.84, 0.38, 0.10)),
        (( 1.50, 2.18, 0.08), (7.80, 0.22, 0.16)),
        (( 1.50, 2.35, 2.18), (7.80, 0.09, 0.09)),
    )
    for ctr, sz in bul_parts:
        res = bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
        vs = set(res["verts"])
        bmesh.ops.bevel(bm_b, geom=[e for e in bm_b.edges if e.verts[0] in vs and e.verts[1] in vs], offset=0.008, segments=2, affect="EDGES")
    for kx in (-1.85, -0.35, 1.55, 2.95, 4.45):
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((kx, 2.14, 0.56)) @ Matrix.Diagonal((0.18, 0.22, 1.12, 1.0)))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((kx, 2.35, 1.95)) @ Matrix.Diagonal((0.10, 0.10, 0.44, 1.0)))
    _uv_box_oak(bm_b, 0.50)
    for f in bm_b.faces:
        f.material_index = 0
    for bx_p in (-1.85, -0.35, 1.55, 2.95, 4.45):
        for bz_p in (0.42, 0.92, 1.42):
            rb = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=8, radius1=0.016, radius2=0.013, depth=0.022,
                                       matrix=Matrix.Translation((bx_p, 2.20, bz_p)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
            bvs = set(rb["verts"])
            for f in bm_b.faces:
                if all(v in bvs for v in f.verts):
                    f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bulwark_obj = _mesh_obj("Env_Target_Warship_Bulwark", bm_b, col, [bul, iron], parent=env_root, loc=(tx, 0.0, tz))

    # 3. Distant enemy warship mast, yardarm & diagonal hemp rigging shrouds silhouette behind the bulwark
    bm_m = bmesh.new()
    bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=24, radius1=0.24, radius2=0.13, depth=12.0,
                          matrix=Matrix.Translation((2.20, 4.10, 6.0)))
    bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=16, radius1=0.09, radius2=0.06, depth=6.2,
                          matrix=Matrix.Translation((2.20, 4.10, 5.2)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for f in bm_m.faces:
        f.material_index = 0
    top_p = Vector((2.20, 4.10, 10.6))
    for sx in (-0.80, 0.40, 1.60, 3.20, 4.40):
        p0 = Vector((sx, 2.40, 1.72))
        d = top_p - p0
        rot_q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        rs = bmesh.ops.create_cone(bm_m, cap_ends=False, segments=8, radius1=0.018, radius2=0.016, depth=d.length,
                                   matrix=Matrix.Translation(0.5 * (p0 + top_p)) @ rot_q)
        svs = set(rs["verts"])
        for f in bm_m.faces:
            if all(v in svs for v in f.verts):
                f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    rigging_obj = _mesh_obj("Env_Target_Warship_Rigging", bm_m, col, [bul, rope], parent=env_root, loc=(tx, 0.0, tz), smooth=True)

    for obj in (deck_obj, bulwark_obj, rigging_obj):
        SA.keyframe_visibility(obj, [(1095, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"target_deck": deck_obj, "target_bulwark": bulwark_obj, "target_rigging": rigging_obj}
