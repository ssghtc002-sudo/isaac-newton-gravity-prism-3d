"""hero_airbag_bag.py — folded-to-full Nylon 6,6 cushion with real shape-key inflation, tethers, vent holes & grommets (<= 350 lines).

One parametric (theta, phi) grid (poles on the bag X axis, UV mapped pole-to-pole for the woven Fabric004 normal map) carries
6 shape keys: Basis = accordion FOLD pack -> BURST plume -> FULL sewn two-panel cushion -> DIMP_A / DIMP_B head-contact pockets
-> DEFL vent-bled bag.  Two real holes are cut in the driver-side panel (stitched collars track them), four internal tether
webbings ride the same keys, and every key weight comes from `airbag_bag_shapes.shape_weights` (gas-driven, ease-out).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import airbag_bag_shapes as B
import airbag_contract as C
import studio_animation as SA

NR, NS = 44, 60
TETHER_PHIS = tuple(math.pi * 0.25 + k * math.pi * 0.5 for k in range(4))


def _tether_pos(s: float, phi: float, key: str) -> tuple[float, float, float]:
    a, b = B.shape_pos(0.55, phi, key), B.shape_pos(math.pi - 0.32, phi, key)
    return tuple(0.90 * (a[i] + (b[i] - a[i]) * s) for i in range(3))  # type: ignore[return-value]


def _dir(theta: float, phi: float) -> tuple[float, float, float]:
    return (math.cos(theta), math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi))


def _in_hole(theta: float, phi: float) -> bool:
    d = _dir(theta, phi)
    for vt, vp in B.vent_angles():
        e = _dir(vt, vp)
        if d[0] * e[0] + d[1] * e[1] + d[2] * e[2] > math.cos(B.VENT_HOLE_RAD):
            return True
    return False


def _build_bag_mesh(mats: dict[str, Any]) -> tuple[Any, list[tuple[str, float, float]]]:
    bm = bmesh.new()
    params: list[tuple[str, float, float]] = []

    def add(kind: str, a: float, b: float) -> Any:
        params.append((kind, a, b))
        return bm.verts.new((0.0, 0.0, 0.0))

    pole0, pole1 = add("S", 0.0, 0.0), add("S", math.pi, 0.0)
    ring = [[add("S", math.pi * i / NR, 2.0 * math.pi * j / NS) for j in range(NS)] for i in range(1, NR)]
    uvs: list[tuple[Any, list[tuple[Any, float, float]]]] = []

    def corner(vert: Any, ju: int, iv: int) -> tuple[Any, float, float]:
        return (vert, ju / NS, 1.0 - iv / NR)

    for j in range(NS):
        jn = (j + 1) % NS
        phim = 2.0 * math.pi * (j + 0.5) / NS
        if not _in_hole(math.pi * 0.5 / NR, phim):
            uvs.append((None, [corner(pole0, j, 0), corner(ring[0][j], j, 1), corner(ring[0][jn], j + 1, 1)]))
        if not _in_hole(math.pi * (NR - 0.5) / NR, phim):
            uvs.append((None, [corner(pole1, j, NR), corner(ring[-1][jn], j + 1, NR - 1), corner(ring[-1][j], j, NR - 1)]))
        for i in range(NR - 2):
            if _in_hole(math.pi * (i + 1.5) / NR, phim):
                continue
            uvs.append((None, [corner(ring[i][j], j, i + 1), corner(ring[i + 1][j], j, i + 2), corner(ring[i + 1][jn], j + 1, i + 2), corner(ring[i][jn], j + 1, i + 1)]))
    # internal tether webbings (material slot 1): 4 ribbons from the hub neck ring to the driver panel
    for pk in TETHER_PHIS:
        sv = [(add("T", i / 8.0, pk - 0.065), add("T", i / 8.0, pk + 0.065)) for i in range(9)]
        for i in range(8):
            uvs.append((1, [(sv[i][0], 0.0, i / 8.0 * 5.0), (sv[i][1], 1.0, i / 8.0 * 5.0), (sv[i + 1][1], 1.0, (i + 1) / 8.0 * 5.0), (sv[i + 1][0], 0.0, (i + 1) / 8.0 * 5.0)]))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for tag, cs in uvs:
        try:
            face = bm.faces.new([c[0] for c in cs])
        except ValueError:
            continue
        face.material_index = 1 if tag == 1 else 0
        for lp, c in zip(face.loops, cs):
            lp[uv_layer].uv = (c[1], c[2])
    bm.verts.index_update()
    me = bpy.data.meshes.new("Hero_Airbag_Cushion_Mesh")
    for m in (mats["airbag_nylon_fabric"], mats["airbag_seam_tether"]):
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me, params


def _build_collar(name: str, mat: Any, mat_hole: Any, parent: Any, col: Any) -> Any:
    bm = bmesh.new()
    big_r, small_r, n_a, n_b = 0.0145, 0.0014, 28, 8
    rings = []
    for a in range(n_a):
        ang = 2.0 * math.pi * a / n_a
        rings.append([bm.verts.new(((big_r + small_r * math.cos(2.0 * math.pi * b / n_b)) * math.cos(ang), (big_r + small_r * math.cos(2.0 * math.pi * b / n_b)) * math.sin(ang), small_r * math.sin(2.0 * math.pi * b / n_b) * 0.28 - 0.001)) for b in range(n_b)])
    for a in range(n_a):
        for b in range(n_b):
            bm.faces.new((rings[a][b], rings[(a + 1) % n_a][b], rings[(a + 1) % n_a][(b + 1) % n_b], rings[a][(b + 1) % n_b])).material_index = 0
    # Subtle dark recessed circular vent port interior
    r_in = big_r - small_r * 0.50
    c_top = [bm.verts.new((r_in * math.cos(2.0 * math.pi * a / n_a), r_in * math.sin(2.0 * math.pi * a / n_a), -0.0015)) for a in range(n_a)]
    c_bot = [bm.verts.new((r_in * 0.90 * math.cos(2.0 * math.pi * a / n_a), r_in * 0.90 * math.sin(2.0 * math.pi * a / n_a), -0.014)) for a in range(n_a)]
    for a in range(n_a):
        bm.faces.new((c_top[a], c_top[(a + 1) % n_a], c_bot[(a + 1) % n_a], c_bot[a])).material_index = 1
    bm.faces.new(list(reversed(c_bot))).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    me.materials.append(mat_hole)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.parent = parent
    obj.rotation_mode = "QUATERNION"
    return obj


def key_frames() -> list[int]:
    f_pop = int(C.EV["cover_seam_pop"])
    fr = {f_pop - 2, f_pop}
    fr.update(range(f_pop + 2, 1000, 4))
    fr.update(range(1000, 1216, 5))
    fr.update(range(1216, 1568, 8))
    fr.update(range(1568, C.TOTAL_FRAMES, 16))
    fr.add(C.TOTAL_FRAMES)
    return sorted(fr)


def build_airbag_cushion(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Create the shape-keyed cushion + vent grommets; returns {bag_root, bag, vents, collars}."""
    bag_root = bpy.data.objects.new("Hero_Airbag_Root", None)
    col.objects.link(bag_root)
    bag_root.parent, bag_root.location = sled_root, Vector(C.BAG_CENTER_POS)
    me, params = _build_bag_mesh(mats)
    bag = bpy.data.objects.new("Hero_Airbag_Cushion", me)
    col.objects.link(bag)
    bag.parent = bag_root
    for i, (kind, a, b) in enumerate(params):        # rest coordinates = folded pack (Basis)
        me.vertices[i].co = Vector(B.shape_pos(a, b, "FOLD") if kind == "S" else _tether_pos(a, b, "FOLD"))
    sk_basis = bag.shape_key_add(name="Basis", from_mix=False)
    keys = {}
    for kname in B.CHAIN[1:]:
        keys[kname] = bag.shape_key_add(name=kname, from_mix=False)
    for kname in B.CHAIN:
        blk = sk_basis if kname == "FOLD" else keys[kname]
        for i, (kind, a, b) in enumerate(params):
            blk.data[i].co = Vector(B.shape_pos(a, b, kname) if kind == "S" else _tether_pos(a, b, kname))
    sk_basis.name = "Basis"
    vg_sm = bag.vertex_groups.new(name="Smooth_Body")
    for idx_v, (kind, a, _b) in enumerate(params):
        w_sm = C.smoothstep(0.28, 0.56, a) if kind == "S" else 0.0
        if w_sm > 0.0:
            vg_sm.add([idx_v], w_sm, "REPLACE")
    sm = bag.modifiers.new("Cushion_Smooth", "SMOOTH")
    sm.factor, sm.iterations, sm.vertex_group = 0.45, 3, vg_sm.name
    sub = bag.modifiers.new("Cushion_Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    SA.keyframe_visibility(bag, ((C.EV["cover_seam_pop"] - 2, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    collars = [_build_collar(f"Hero_Vent_Collar_{t}", mats["airbag_vent_collar"], mats["obsidian_chamber_liner"], bag_root, col) for t in ("Upper", "Lower")]
    for fi in key_frames():
        w = B.shape_weights(float(fi))
        for kname, blk in keys.items():
            blk.value = w.get(kname, 0.0)
            blk.keyframe_insert("value", frame=fi)
        for idx, collar in enumerate(collars):
            vf = B.vent_frame(float(fi), idx)
            collar.location = Vector(vf["local"])
            collar.rotation_quaternion = Vector(vf["normal"]).to_track_quat("Z", "Y")
            collar.keyframe_insert("location", frame=fi)
            collar.keyframe_insert("rotation_quaternion", frame=fi)
    SA.set_fcurve_interp(me.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for collar in collars:
        SA.set_fcurve_interp(collar, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(collar, ((C.EV["cover_seam_pop"] + 40, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    return {"bag_root": bag_root, "bag": bag, "vents": collars, "shape_keys": keys}
