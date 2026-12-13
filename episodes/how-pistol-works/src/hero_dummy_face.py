"""hero_dummy_face.py — Startled Wide-Eyed Lids, Conformed Shocked Brows, LipMask, Clean Mouth & 6-Panel Cap Seams (<= 160 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import pistol_contract as C


def clean_face_expression(body_obj: Any, brows_obj: Any, lashes_obj: Any, teeth_obj: Any) -> None:
    """Wide-eyed startled lids SK, conformed arched shock brows (0 stray dot), thinned lashes, LipMask & clean mouth corner."""
    if body_obj is None:
        return
    me_b = body_obj.data
    body_bvh = BVHTree.FromPolygons([v.co for v in me_b.vertices], [list(p.vertices) for p in me_b.polygons])

    # 1. Smooth LipMask point attribute on Dummy_Body (deforms 100% locked with jaw opening!)
    att = me_b.attributes.get("LipMask") or me_b.attributes.new("LipMask", "FLOAT", "POINT")
    for i, v in enumerate(me_b.vertices):
        p = v.co
        wx = 1.0 - C.smoothstep(0.014, 0.025, abs(p.x - 0.005))
        wy = C.smoothstep(-0.141, -0.149, p.y)
        wz = C.smoothstep(0.587, 0.593, p.z) * (1.0 - C.smoothstep(0.606, 0.613, p.z))
        att.data[i].value = float(wx * wy * wz)

    # 2. StartledWideEyes shape key on Dummy_Body (+2.8mm upper lid lift -> ~90% iris + crisp catchlight exposed!)
    if me_b.shape_keys is None:
        body_obj.shape_key_add(name="Basis", from_mix=False)
    sk_eye = body_obj.shape_key_add(name="StartledWideEyes", from_mix=False)
    for i, v in enumerate(me_b.vertices):
        co = v.co.copy()
        for cx, cy, cz in ((0.0350, -0.1197, 0.6634), (-0.0212, -0.1236, 0.6669)):
            dx, dz = co.x - cx, co.z - cz
            if abs(dx) < 0.018 and co.y < cy - 0.001:
                wx = math.exp(-((dx / 0.0095) ** 2))
                if 0.0005 <= dz <= 0.0155:
                    wz = max(0.0, math.sin(math.pi * C.clamp((dz - 0.0005) / 0.0150, 0.0, 1.0))) ** 0.75
                    co.z += 0.0028 * wx * wz
                    co.y += 0.0005 * wx * wz
                elif -0.0085 <= dz < 0.0005:
                    wz = math.sin(math.pi * C.clamp((dz + 0.0085) / 0.0090, 0.0, 1.0))
                    co.z -= 0.0005 * wx * wz
        sk_eye.data[i].co = co

    # 3. Clean Dummy_Brows: trim stray outer tail & tiny fragments + forehead-conformed ShockedArch SK (0 detached dot!)
    if brows_obj is not None:
        bm = bmesh.new(); bm.from_mesh(brows_obj.data); bm.faces.ensure_lookup_table()
        del_f = [f for f in bm.faces if f.calc_center_median().x > 0.0550 or f.calc_center_median().x < -0.0460]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
        bm.faces.ensure_lookup_table()
        vis, small_f = set(), []
        for f in bm.faces:
            if f.index in vis:
                continue
            st, isl = [f], []; vis.add(f.index)
            while st:
                cf = st.pop(); isl.append(cf)
                for e in cf.edges:
                    for nf in e.link_faces:
                        if nf.index not in vis:
                            vis.add(nf.index); st.append(nf)
            if len(isl) < 20:
                small_f.extend(isl)
        if small_f:
            bmesh.ops.delete(bm, geom=small_f, context="FACES")
        for v in bm.verts:
            loc, nrm, _, _ = body_bvh.find_nearest(v.co, 0.020)
            if loc is not None:
                v.co = loc + (nrm.normalized() if nrm.y < 0.2 else Vector((0.0, -1.0, 0.0))) * 0.00055
        bm.to_mesh(brows_obj.data); bm.free(); brows_obj.data.update()
        if brows_obj.data.shape_keys is None:
            brows_obj.shape_key_add(name="Basis", from_mix=False)
        sk_br = brows_obj.shape_key_add(name="ShockedArch", from_mix=False)
        for i, v in enumerate(brows_obj.data.vertices):
            p = v.co.copy()
            cx = 0.036 if p.x >= 0.0 else -0.023
            arch = math.exp(-(((p.x - cx) / 0.015) ** 2))
            p.z += 0.0030 + 0.0028 * arch
            loc, nrm, _, _ = body_bvh.find_nearest(p, 0.025)
            sk_br.data[i].co = (loc + (nrm.normalized() if nrm.y < 0.2 else Vector((0.0, -1.0, 0.0))) * 0.00055) if loc is not None else p

    # 4. Thin & soften Dummy_Lashes (45% slimmer upper lash line, remove thick lower clutter)
    if lashes_obj is not None:
        bm_l = bmesh.new(); bm_l.from_mesh(lashes_obj.data)
        del_l = [f for f in bm_l.faces if f.calc_center_median().z < (0.6625 if f.calc_center_median().x > 0 else 0.6660)]
        if del_l:
            bmesh.ops.delete(bm_l, geom=del_l, context="FACES")
        for v in bm_l.verts:
            z0 = 0.6682 if v.co.x > 0 else 0.6716
            v.co.z = z0 + (v.co.z - z0) * 0.52
            v.co.y += 0.0007
        bm_l.to_mesh(lashes_obj.data); bm_l.free(); lashes_obj.data.update()

    # 5. Remove stray side/back molar sliver inside open mouth corners on Dummy_Teeth
    if teeth_obj is not None:
        bm_t = bmesh.new(); bm_t.from_mesh(teeth_obj.data)
        del_t = [f for f in bm_t.faces if (c := f.calc_center_median()).x > 0.0155 or c.x < -0.0135 or c.y > -0.118]
        if del_t:
            bmesh.ops.delete(bm_t, geom=del_t, context="FACES")
        for v in bm_t.verts:
            v.co.y += 0.0014
        bm_t.to_mesh(teeth_obj.data); bm_t.free(); teeth_obj.data.update()


def build_cap_seams_and_stitching(crown_o: Any, mat_stitch: Any, col: Any, cap_rig: Any) -> Any:
    """Add 6-panel stitched crown seams, top squatchee button & 4 curved visor stitch rows conformed onto Cap_Crown."""
    bm = bmesh.new()

    def _add_cord(samples: list[tuple[Vector, Vector]], rad: float, lift: float) -> None:
        rings = []
        for idx, (cl, n) in enumerate(samples):
            c = cl + n * lift
            p_prev = samples[max(idx - 1, 0)][0]
            p_next = samples[min(idx + 1, len(samples) - 1)][0]
            t_vec = (p_next - p_prev).normalized() if (p_next - p_prev).length > 1e-6 else Vector((1.0, 0.0, 0.0))
            b = n.cross(t_vec)
            b = b.normalized() if b.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            rings.append([bm.verts.new(c + b * (rad * math.cos(a)) + n * (rad * 0.55 * math.sin(a))) for a in (0.0, 1.047, 2.094, 3.1416, 4.189, 5.236)])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(6):
                bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k])).smooth = True

    # 6 radial panel seams (0, 60, 120, 180, 240, 300 deg) from apex (0, 0.017, 0.134) down to sweatband
    for p_i in range(6):
        ang = math.radians(p_i * 60.0)
        ca, sa = math.sin(ang), -math.cos(ang)
        samples: list[tuple[Vector, Vector]] = []
        for k in range(1, 23):
            u = k / 22.0
            p = Vector((0.086 * math.sin(0.5 * math.pi * u) * ca, 0.017 + 0.095 * math.sin(0.5 * math.pi * u) * sa, 0.012 + 0.122 * math.cos(0.5 * math.pi * u)))
            ok, cl, cn, _ = crown_o.closest_point_on_mesh(p)
            if not ok or cl.y < -0.096:
                continue
            n = cn.normalized() if cn.length > 1e-5 else Vector((0.0, 0.0, 1.0))
            if n.dot(Vector((cl.x, cl.y - 0.017, cl.z))) < 0.0:
                n = -n
            samples.append((cl, n))
        if len(samples) >= 2:
            _add_cord(samples, 0.00060, 0.00030)

    # 4 concentric curved visor stitch rows raycast strictly onto TOP surface of brim
    for row_r in (0.114, 0.128, 0.142, 0.156):
        samples = []
        for k in range(21):
            th = -1.00 + 2.00 * k / 20.0
            rx, ry = 0.070 * math.sin(th), -row_r + 0.026 * (1.0 - math.cos(th))
            ok, hl, hn, _ = crown_o.ray_cast(Vector((rx, ry, 0.080)), Vector((0.0, 0.0, -1.0)))
            if not ok or hl.y > -0.096:
                continue
            n = hn.normalized() if hn.length > 1e-5 else Vector((0.0, 0.0, 1.0))
            if n.z < 0.0:
                n = -n
            samples.append((hl, n))
        if len(samples) >= 2:
            _add_cord(samples, 0.00045, 0.00024)

    # Fabric-covered top squatchee button at crown apex
    res = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.0062)
    for v in res["verts"]:
        v.co = Vector((v.co.x, v.co.y + 0.017, 0.1348 + v.co.z * 0.42))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new("Cap_PanelSeams_Mesh")
    if mat_stitch is not None:
        me.materials.append(mat_stitch)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("Cap_PanelSeams", me)
    ob.parent, ob.visible_shadow = cap_rig, False
    col.objects.link(ob)
    return ob
