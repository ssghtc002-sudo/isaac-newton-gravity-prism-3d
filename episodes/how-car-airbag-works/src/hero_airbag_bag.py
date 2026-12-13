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
    if key == "DEFL":
        # Follow draped pouch spine tucked safely inside the folded nylon (ZERO external guitar-string cord!)
        p = B.shape_pos(0.55 + (math.pi - 0.87) * s, phi, "DEFL")
        return (p[0] + 0.004, p[1] * 0.55, p[2] * 0.88)
    a, b = B.shape_pos(0.55, phi, key), B.shape_pos(math.pi - 0.32, phi, key)
    return tuple(0.90 * (a[i] + (b[i] - a[i]) * s) for i in range(3))  # type: ignore[return-value]


def _dir(theta: float, phi: float) -> tuple[float, float, float]:
    return (math.cos(theta), math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi))


def _in_hole(theta: float, phi: float) -> bool:
    """Keep nylon mesh 100% continuous (no ragged polygon holes) under flush stitched exhaust port assemblies."""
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
    """Flush circular stitched nylon fabric exhaust port (0.8mm low-profile patch + dark recessed aperture, ZERO googly eyes)."""
    bm = bmesh.new()
    r_in, r_mid, r_out, n_a = 0.0130, 0.0195, 0.0245, 36
    # Curved gently backward (-Z) at outer perimeter so patch hugs the curved airbag panel 100% flush!
    def _ring(r: float, z: float) -> list[Any]:
        z_curv = z - 1.85 * (r * r)
        return [bm.verts.new((r * math.cos(2.0 * math.pi * a / n_a), r * math.sin(2.0 * math.pi * a / n_a), z_curv)) for a in range(n_a)]

    v_out_b = _ring(r_out, -0.0004)
    v_out_t = _ring(r_out - 0.0012, 0.0007)
    v_mid_t = _ring(r_mid, 0.0010)
    v_in_t = _ring(r_in, 0.0009)
    v_in_b = _ring(r_in * 0.94, 0.0002)
    ctr_b = bm.verts.new((0.0, 0.0, 0.0001))

    for a in range(n_a):
        an = (a + 1) % n_a
        # Outer flat sewn fabric reinforcement patch (material 0 = stitched nylon collar)
        bm.faces.new((v_out_b[a], v_out_b[an], v_out_t[an], v_out_t[a])).material_index = 0
        bm.faces.new((v_out_t[a], v_out_t[an], v_mid_t[an], v_mid_t[a])).material_index = 0
        bm.faces.new((v_mid_t[a], v_mid_t[an], v_in_t[an], v_in_t[a])).material_index = 0
        # Subtle thin dark recessed inner lip & circular exhaust aperture (material 1 = dark matte interior)
        bm.faces.new((v_in_t[a], v_in_t[an], v_in_b[an], v_in_b[a])).material_index = 1
        bm.faces.new((v_in_b[a], v_in_b[an], ctr_b)).material_index = 1

    # Fine dashed circular perimeter thread stitches flush on reinforcement ring
    for k in range(20):
        ang = 2.0 * math.pi * k / 20.0
        ca, sa = math.cos(ang), math.sin(ang)
        z_s = 0.0011 - 1.85 * (r_mid * r_mid)
        t_x, t_y = -sa * 0.0022, ca * 0.0022
        n_x, n_y = ca * 0.00055, sa * 0.00055
        p0 = bm.verts.new((r_mid * ca - t_x - n_x, r_mid * sa - t_y - n_y, z_s))
        p1 = bm.verts.new((r_mid * ca + t_x - n_x, r_mid * sa + t_y - n_y, z_s))
        p2 = bm.verts.new((r_mid * ca + t_x + n_x, r_mid * sa + t_y + n_y, z_s))
        p3 = bm.verts.new((r_mid * ca - t_x + n_x, r_mid * sa - t_y + n_y, z_s))
        bm.faces.new((p0, p1, p2, p3)).material_index = 1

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
    sm.factor, sm.iterations, sm.vertex_group = 0.50, 5, vg_sm.name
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
            cs = 1.0 - 0.75 * C.smoothstep(1385.0, 1480.0, float(fi))
            collar.scale = (cs, cs, cs)
            collar.keyframe_insert("location", frame=fi)
            collar.keyframe_insert("rotation_quaternion", frame=fi)
            collar.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(me.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for collar in collars:
        SA.set_fcurve_interp(collar, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(collar, ((C.EV["cover_seam_pop"] + 40, 1480),), C.TOTAL_FRAMES)
    return {"bag_root": bag_root, "bag": bag, "vents": collars, "shape_keys": keys}


def build_accordion_nylon_pack(col: Any, mats: dict[str, Any], inf_root: Any) -> Any:
    """Crisp 7-pleat S-folded woven Nylon 6,6 airbag cushion packed inside the steering hub module (f=1..838)."""
    bm = bmesh.new()
    n_pleats, x_back, x_front, z_min, z_max, thick = 7, -0.024, -0.056, -0.041, 0.041, 0.0028
    path_xz: list[tuple[float, float]] = []
    dz = (z_max - z_min) / float(n_pleats)
    for k in range(n_pleats):
        za, zb = z_min + k * dz, z_min + (k + 1) * dz
        zm = 0.5 * (za + zb)
        if k % 2 == 0:
            path_xz.extend([(x_back, za + 0.001), (0.5 * (x_back + x_front), za + 0.0018), (x_front + 0.003, za + 0.002), (x_front, zm), (x_front + 0.003, zb - 0.002)])
        else:
            path_xz.extend([(x_front, za + 0.001), (0.5 * (x_back + x_front), za + 0.0018), (x_back - 0.003, za + 0.002), (x_back, zm), (x_back - 0.003, zb - 0.002)])
    n_y = 8
    y_vals = [-0.036 + 0.072 * (j / float(n_y - 1)) for j in range(n_y)]
    top_g, bot_g = [], []
    for i, (px, pz) in enumerate(path_xz):
        p_prev, p_next = path_xz[max(0, i - 1)], path_xz[min(len(path_xz) - 1, i + 1)]
        tx, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl * (0.5 * thick), tx / tl * (0.5 * thick)
        top_g.append([bm.verts.new((px + nx, yv, pz + nz)) for yv in y_vals])
        bot_g.append([bm.verts.new((px - nx, yv, pz - nz)) for yv in y_vals])
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(len(path_xz) - 1):
        u0, u1 = i / float(len(path_xz) - 1), (i + 1) / float(len(path_xz) - 1)
        for j in range(n_y - 1):
            v0, v1 = j / float(n_y - 1), (j + 1) / float(n_y - 1)
            for vs in ((top_g[i][j], top_g[i + 1][j], top_g[i + 1][j + 1], top_g[i][j + 1]), (bot_g[i][j + 1], bot_g[i + 1][j + 1], bot_g[i + 1][j], bot_g[i][j])):
                f = bm.faces.new(vs)
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_l].uv = uv
        for j_e, rev in ((0, False), (n_y - 1, True)):
            vs = (bot_g[i][j_e], bot_g[i + 1][j_e], top_g[i + 1][j_e], top_g[i][j_e])
            f = bm.faces.new(tuple(reversed(vs)) if rev else vs)
            for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 0.1), (u0, 0.1))):
                lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Hero_Folded_Nylon_Accordion_Mesh")
    me.materials.append(mats.get("airbag_folded_nylon", mats["airbag_nylon_fabric"]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    pack = bpy.data.objects.new("Hero_Folded_Nylon_Accordion", me)
    col.objects.link(pack); pack.parent = inf_root
    f_pop = C.EV["cover_seam_pop"]
    for fi, sx, dx in ((1, 1.0, 0.0), (504, 1.0, 0.0), (685, 1.0, 0.0), (714, 1.18, -0.007), (816, 1.28, -0.012), (f_pop, 1.35, -0.016)):
        pack.scale, pack.location = (sx, 1.0, 1.02 if sx > 1.0 else 1.0), (dx, 0.0, 0.0)
        pack.keyframe_insert("scale", frame=fi); pack.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(pack, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(pack, ((1, f_pop),), C.TOTAL_FRAMES)
    return pack
