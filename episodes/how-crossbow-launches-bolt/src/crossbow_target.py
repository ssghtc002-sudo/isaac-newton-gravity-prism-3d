"""crossbow_target.py — Photoreal Coiled-Straw Boss, Taut FITA Paper Face & Animated Impact Dimple (<= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import studio_animation as SA


def _make_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_compressed_straw_boss(col: Any, mats: dict[str, Any], parent: Any, radius: float = 0.452, depth: float = 0.198) -> Any:
    """Build thick cylindrical coiled-straw archery boss seated cleanly BEHIND paper face (`y >= +0.004`) with radial UVs."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    # Local orientation matches target_root (rot_z=-90 deg -> local -Y faces world -X toward shooter!)
    n_rad = 64
    prof = [
        (0.000, +0.004), (0.360, +0.004), (0.415, +0.006), (0.440, +0.018),
        (0.452, +0.042), (0.454, +0.086), (0.453, +0.136), (0.446, +0.174),
        (0.428, +0.192), (0.392, +0.198), (0.280, +0.198), (0.140, +0.198), (0.000, +0.198),
    ]
    rings: list[list[Any]] = []
    for ip, (r, y_d) in enumerate(prof):
        if r <= 1e-4:
            rings.append([bm.verts.new((0.0, y_d, 0.0))])
            continue
        row = []
        for k in range(n_rad):
            a = 2.0 * math.pi * k / float(n_rad)
            # Organic coiled-straw circumferential rib & weave undulation on visible rim & flank (r >= 0.37)
            coil = 0.0028 * math.sin(r * 135.0) + 0.0018 * math.sin(a * 13.0 + ip * 0.8) + 0.0022 * math.cos(y_d * 145.0) if r > 0.37 else 0.0
            row.append(bm.verts.new(((r + coil) * math.cos(a), y_d + (0.0020 * math.sin(r * 130.0) if r > 0.37 and y_d < 0.025 else 0.0), (r + coil) * math.sin(a))))
        rings.append(row)
    for ip in range(len(rings) - 1):
        r0, r1 = rings[ip], rings[ip + 1]
        if len(r0) == 1 and len(r1) > 1:
            for k in range(n_rad):
                bm.faces.new((r0[0], r1[(k + 1) % n_rad], r1[k]))
        elif len(r1) == 1 and len(r0) > 1:
            for k in range(n_rad):
                bm.faces.new((r0[k], r0[(k + 1) % n_rad], r1[0]))
        else:
            for k in range(n_rad):
                k2 = (k + 1) % n_rad
                bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            rad = math.hypot(co.x, co.z)
            ang = math.atan2(co.z, co.x) / (2.0 * math.pi)
            lp[uv_l].uv = (ang * 6.0, (rad + co.y) * 2.6)
    return _make_mesh(col, "Env_Target_StrawBoss", bm, [mats["straw_target_coiled"]], parent, smooth=True)


def _build_taut_paper_target_face(col: Any, mats: dict[str, Any], parent: Any, radius: float = 0.378) -> Any:
    """Crisp taut 5-color FITA bullseye face proud IN FRONT of straw boss (`y=-0.006..-0.0015`) with `Impact_Dimple`."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    n_seg, n_rings = 64, 28
    v_ctr = bm.verts.new((0.0, -0.006, 0.0))
    rings: list[list[Any]] = []
    for ir in range(1, n_rings + 1):
        u = ir / float(n_rings)
        r = radius * (u ** 1.45)
        y_crown = -0.006 + 0.0045 * (r / radius) ** 2
        row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / float(n_seg)
            w = 0.00035 * math.sin(a * 5.0 + u * 9.0) * u
            row.append(bm.verts.new((r * math.cos(a), y_crown + w, r * math.sin(a))))
        rings.append(row)
    for k in range(n_seg):
        bm.faces.new((v_ctr, rings[0][(k + 1) % n_seg], rings[0][k]))
    for ir in range(n_rings - 1):
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((rings[ir][k], rings[ir][k2], rings[ir + 1][k2], rings[ir + 1][k]))
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_l].uv = (0.5 + lp.vert.co.x / (2.0 * radius), 0.5 + lp.vert.co.z / (2.0 * radius))

    # 4 brass target-face corner pins securing heavy paper squarely onto coiled straw boss
    rot_x = Matrix.Rotation(math.radians(90.0), 4, "X")
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, segments=16, radius1=0.0085, radius2=0.0085, depth=0.005,
            matrix=Matrix.Translation((0.352 * math.cos(a), -0.0045, 0.352 * math.sin(a))) @ rot_x,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1

    face_obj = _make_mesh(col, "Env_Target_TautBullseyeFace", bm, [mats["target_bullseye_face"], mats["spring_steel"]], parent, smooth=True)
    face_obj.shape_key_add(name="Basis", from_mix=False)
    sk_imp = face_obj.shape_key_add(name="Impact_Dimple", from_mix=False)
    for idx, v in enumerate(face_obj.data.vertices):
        r = math.hypot(v.co.x, v.co.z)
        if r < 0.052:
            t = max(0.0, 1.0 - r / 0.052)
            punch = 0.0165 * (t ** 2.0)
            sk_imp.data[idx].co = Vector((v.co.x, v.co.y + punch, v.co.z))
        else:
            sk_imp.data[idx].co = v.co.copy()
    f_hit = C.EV["target_bullseye_hit"]
    for fr, val in ((1, 0.0), (f_hit - 1, 0.0), (f_hit + 2, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sk_imp.value = val
        sk_imp.keyframe_insert("value", frame=fr)
    return face_obj


def _build_torn_entry_burst(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Curled torn bullseye-paper petals & ultra-fine matte golden straw wisps around entry wound (f >= f_hit)."""
    bm = bmesh.new()
    # 10 curled torn yellow bullseye-paper flaps pushed slightly outward around bolt entry (r=0.005..0.017)
    for i in range(10):
        a = (2.0 * math.pi * i) / 10.0 + 0.14 * (i % 3)
        ca, sa = math.cos(a), math.sin(a)
        tx, tz = -sa, ca
        w = 0.0036 + 0.0010 * (i % 2)
        ln = 0.011 + 0.004 * (i % 3)
        r0 = 0.0050
        p0 = Vector((r0 * ca - w * tx, -0.003, r0 * sa - w * tz))
        p1 = Vector((r0 * ca + w * tx, -0.003, r0 * sa + w * tz))
        p2 = Vector(((r0 + ln) * ca + 0.45 * w * tx, -0.011 - 0.003 * (i % 2), (r0 + ln) * sa + 0.45 * w * tz))
        p3 = Vector(((r0 + ln) * ca - 0.45 * w * tx, -0.011 - 0.003 * (i % 2), (r0 + ln) * sa - 0.45 * w * tz))
        f = bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2), bm.verts.new(p3)))
        f.material_index = 0
    # 24 delicate splayed golden straw whiskers erupting cleanly from inside the pierced straw boss
    for i in range(24):
        a = (2.0 * math.pi * i) / 24.0 + 0.11 * (i % 4)
        ln = 0.018 + 0.026 * ((i * 7 % 5) / 4.0)
        rad = 0.00050 + 0.00025 * (i % 2)
        tip = Vector((math.cos(a) * (0.009 + ln * 0.70), -0.009 - ln * 0.65, math.sin(a) * (0.009 + ln * 0.70)))
        base = Vector((math.cos(a) * 0.005, 0.006, math.sin(a) * 0.005))
        d = tip - base
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.2, depth=d.length, matrix=Matrix.Translation(0.5 * (base + tip)) @ rot)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1
    rosette = _make_mesh(col, "Env_Target_ImpactTearBurst", bm, [mats["target_bullseye_face"], mats["straw_target_coiled"]], parent, smooth=False)
    SA.keyframe_visibility(rosette, ((C.EV["target_bullseye_hit"], C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return rosette


def replace_inflatable_target_with_photoreal(col: Any, target_root: Any, mats: dict[str, Any]) -> Any:
    """Hide puffy donut GLB rings, keep real wooden tripod stand, mount photoreal coiled-straw boss + taut FITA face."""
    # Hide puffy torus bullseye & floating ropes; preserve wooden A-frame tripod stand with oiled pine PBR
    for obj in list(target_root.children_recursive):
        if obj.type != "MESH" or obj.data is None:
            continue
        low = obj.name.lower()
        if "bullseye" in low or "rope" in low:
            obj.hide_render = obj.hide_viewport = True
        elif "stand" in low:
            m_pine = mats.get("oiled_pine_bench")
            if m_pine is not None:
                if len(obj.data.materials) == 0:
                    obj.data.materials.append(m_pine)
                else:
                    for idx in range(len(obj.data.materials)):
                        obj.data.materials[idx] = m_pine
                for p in obj.data.polygons:
                    p.material_index = 0

    # Mount photoreal target assembly centered at exact world TARGET_POS (8.400, 0.0, 1.360) parented to target_root
    bpy.context.view_layer.update()
    inv_m = target_root.matrix_world.inverted()
    local_ctr = inv_m @ Vector(C.TARGET_POS)
    # Build pivot empty at exact local bullseye center (compensating target_root uniform scale so meters stay 1:1!)
    sc = float(target_root.scale.x) if abs(target_root.scale.x) > 1e-4 else 1.0
    t_mount = bpy.data.objects.new("Env_Target_PhotorealMount", None)
    t_mount.empty_display_type, t_mount.empty_display_size = "PLAIN_AXES", 0.08
    t_mount.parent = target_root
    t_mount.location = local_ctr
    t_mount.scale = Vector((1.0 / sc, 1.0 / sc, 1.0 / sc))
    col.objects.link(t_mount)

    boss = _build_compressed_straw_boss(col, mats, t_mount)
    face = _build_taut_paper_target_face(col, mats, t_mount)
    rosette = _build_torn_entry_burst(col, mats, t_mount)
    # Shift target_root slightly along X so front taut paper surface sits at exact C.TARGET_POS[0] = 8.4000m
    bpy.context.view_layer.update()
    ev = face.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        me.transform(ev.matrix_world)
        xs = [v.co.x for v in me.vertices if math.hypot(v.co.y - C.TARGET_POS[1], v.co.z - C.TARGET_POS[2]) <= 0.06]
        face_x = min(xs) if xs else min(v.co.x for v in me.vertices)
    finally:
        ev.to_mesh_clear()
    target_root.location.x += C.TARGET_POS[0] - face_x
    bpy.context.view_layer.update()
    print(f"[Target] Replaced donut rings with photoreal straw boss + taut FITA paper face + impact dimple & tear burst (face_x={C.TARGET_POS[0]:.4f}m)", flush=True)
    return face
