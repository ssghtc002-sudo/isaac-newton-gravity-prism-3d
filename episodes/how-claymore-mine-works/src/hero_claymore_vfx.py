"""hero_claymore_vfx.py — Wire Surge, Cap Flash, Multi-Lobe 4500W Blast, 60-Deg Mach Cone & Ground Kickup (<= 340 lines)."""
from __future__ import annotations

import math, random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA


def _set_smooth(obj: Any) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons)); obj.data.update()

def _mesh_obj(name: str, bm: Any, col: Any, mat: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, shadow
    if parent is not None: obj.parent = parent
    col.objects.link(obj); _set_smooth(obj)
    return obj

def _organic_lobe(name: str, subdiv: int, radii: tuple[float, float, float], amp: float, seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0); rx, ry, rz = radii
    for v in bm.verts:
        p = v.co
        d = 1.0 + amp * (math.sin(p.x * 4.3 + seed) * math.cos(p.y * 5.1 - seed * 0.7) * math.sin(p.z * 4.7 + seed * 1.3) + 0.45 * math.sin(p.x * 9.7 - p.y * 8.3 + p.z * 7.9 + seed * 2.1))
        v.co = Vector((p.x * rx * d, p.y * ry * d, p.z * rz * d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, col, mat, parent=parent, loc=loc, shadow=False)

def _point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float], radius: float, col: Any, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = color, radius, 0.0
    lo = bpy.data.objects.new(name, ld); lo.location, lo.parent = loc, parent; col.objects.link(lo)
    return lo

def _add_seg(bm: Any, a: Vector, b: Vector, r1: float, r2: float, segs: int = 6) -> None:
    dv = b - a
    if dv.length > 1e-5:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dv.length,
                              matrix=Matrix.Translation((a + b) * 0.5) @ dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4())


def _build_wire_pulse(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Jagged multi-segment branching electric plasma arcs along BOTH twin conductors + low-smear micro light."""
    bm, rng = bmesh.new(), random.Random(303)
    # 4 jagged zig-zag plasma bolts hugging both twin conductors (y = -0.0029 and +0.0029) + cross-wire forks
    for bolt_i, base_y in enumerate((-0.0029, 0.0029, -0.0029, 0.0029)):
        n_pts = 11
        pts = []
        for k in range(n_pts):
            u = -1.0 + 2.0 * k / (n_pts - 1)
            env = math.sin(math.pi * (k / (n_pts - 1)))
            px = u * (0.095 if bolt_i < 2 else 0.068)
            py = base_y + rng.uniform(-0.0045, 0.0045) * env
            pz = rng.uniform(0.0005, 0.0065) * env
            pts.append(Vector((px, py, pz)))
        for k in range(n_pts - 1):
            r = (0.00075 if bolt_i < 2 else 0.00048) * (0.45 + 0.55 * math.sin(math.pi * (k + 0.5) / (n_pts - 1)))
            _add_seg(bm, pts[k], pts[k + 1], r, r * 0.85, segs=5)
            if k in (2, 4, 6, 8) and rng.random() < 0.72:
                br1 = pts[k] + Vector((rng.uniform(-0.008, 0.012), rng.uniform(-0.012, 0.012), rng.uniform(0.004, 0.014)))
                br2 = br1 + Vector((rng.uniform(-0.006, 0.010), rng.uniform(-0.010, 0.010), rng.uniform(0.002, 0.010)))
                _add_seg(bm, pts[k], br1, 0.00042, 0.00024, segs=5); _add_seg(bm, br1, br2, 0.00024, 0.00009, segs=4)
    # Cross-conductor spark bridges arcing between the twin wires
    for cx in (-0.045, -0.015, 0.012, 0.038):
        m_pt = Vector((cx + rng.uniform(-0.004, 0.004), 0.0, rng.uniform(0.003, 0.007)))
        _add_seg(bm, Vector((cx, -0.0029, 0.001)), m_pt, 0.00038, 0.00028, segs=5)
        _add_seg(bm, m_pt, Vector((cx + 0.003, 0.0029, 0.001)), 0.00028, 0.00038, segs=5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pulse = _mesh_obj("VFX_WirePulse", bm, col, mats.get("wire_pulse"), parent=parent)
    plight = _point_light("VFX_WirePulse_Light", C.CLACKER_POS, (0.22, 0.84, 1.0), 0.014, col, parent)
    prev_e = None
    for f in sorted(set(range(100, 286, 2)) | {102, 165, 210, 255, 276}):
        vis, pos = C.wire_pulse_pos(float(f))
        _, pos_n = C.wire_pulse_pos(min(285.0, float(f) + 1.5))
        tan = Vector(pos_n) - Vector(pos)
        if tan.length > 1e-5:
            e = tan.normalized().to_track_quat("X", "Z").to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((e.x, e.y, e.z), prev_e)
            pulse.rotation_euler = Euler(prev_e, "XYZ")
        pulse.location, plight.location = (pos[0], pos[1], pos[2] + 0.001), (pos[0], pos[1], pos[2] + 0.012)
        plight.data.energy = 3.0 if (vis and 102 <= f <= 278) else 0.0
        pulse.keyframe_insert("location", frame=f); pulse.keyframe_insert("rotation_euler", frame=f)
        plight.keyframe_insert("location", frame=f); plight.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((pulse, plight, plight.data), interp="LINEAR")
    SA.keyframe_visibility(pulse, [(102, 280)], total_frames=C.TOTAL_FRAMES)
    return {"mesh": pulse, "light": plight}


def _build_cap_flash(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Recessed M4 crimp-collar plasma flash ring (NO candle wick) + 26 velocity-streaked ballistic micro-sparks."""
    cap_seam = (C.CAP_POS[0] - 0.0008, C.CAP_POS[1], C.CAP_POS[2] + 0.0022)
    flash = _organic_lobe("VFX_CapFlash", 4, (0.0044, 0.0044, 0.0018), 0.14, 1.7, col, mats.get("cap_flash"), parent, cap_seam)
    bm_sp, rng, sp_ranges = bmesh.new(), random.Random(512), []
    for _ in range(26):
        az, el = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.18, 1.15)
        dv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        v0 = len(bm_sp.verts)
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=5, radius1=0.00007, radius2=rng.uniform(0.00014, 0.00024),
                              depth=rng.uniform(0.007, 0.020),
                              matrix=Matrix.Translation(dv * rng.uniform(0.003, 0.009)) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4())
        bm_sp.verts.ensure_lookup_table()
        sp_ranges.append((v0, len(bm_sp.verts), dv * rng.uniform(0.018, 0.048) + Vector((0.0, 0.0, -0.006))))
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sparks = _mesh_obj("VFX_CapSparks", bm_sp, col, mats.get("cap_flash"), parent=parent, loc=cap_seam)
    sk0, sk1 = sparks.shape_key_add(name="Basis", from_mix=False), sparks.shape_key_add(name="Spark_Jet", from_mix=False)
    for v0, v1, shift in sp_ranges:
        for vi in range(v0, v1): sk1.data[vi].co = sk0.data[vi].co + shift
    clight = _point_light("VFX_CapFlash_Light", (cap_seam[0] + 0.005, cap_seam[1], cap_seam[2] + 0.008), (1.0, 0.78, 0.36), 0.010, col, parent)
    for f in sorted(set(range(318, 398, 2)) | {320, 324, 330, 355, 395}):
        g = C.blasting_cap_flash(float(f))
        s = max(0.01, 0.16 + 0.84 * g)
        flash.scale, clight.data.energy = (s, s, s * 0.90), 14.0 * g
        sk1.value = C.clamp((float(f) - 321.0) / 34.0, 0.0, 1.0) ** 0.75
        flash.keyframe_insert("scale", frame=f); sk1.keyframe_insert("value", frame=f); clight.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((flash, sparks.data.shape_keys, clight.data), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(flash, [(320, 392)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sparks, [(321, 356)], total_frames=C.TOTAL_FRAMES)
    return {"mesh": flash, "sparks": sparks, "light": clight}


def _build_forward_blast_sparks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """65 tight directional amber-gold blast embers strictly inside 60-deg wedge (zero stray sky spikes)."""
    bm, rng, ranges, org = bmesh.new(), random.Random(3088), [], Vector((0.06, 0.0, C.MINE_POS[2] + 0.03))
    for _ in range(65):
        az, el = math.radians(rng.uniform(-29.0, 29.0)), math.radians(rng.uniform(0.0, 18.0))
        dv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        v0 = len(bm.verts)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=0.0002, radius2=rng.uniform(0.0009, 0.0022),
                              depth=rng.uniform(0.035, 0.105),
                              matrix=Matrix.Translation(org + dv * rng.uniform(0.04, 0.22)) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4())
        bm.verts.ensure_lookup_table()
        ranges.append((v0, len(bm.verts), dv * rng.uniform(0.75, 1.85)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj("VFX_ForwardBlast_Sparks", bm, col, mats.get("cap_flash"), parent=parent)
    sk0, sk1 = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Spark_Burst", from_mix=False)
    for v0, v1, shift in ranges:
        for vi in range(v0, v1): sk1.data[vi].co = sk0.data[vi].co + shift
    for f in sorted(set(range(985, 1056, 3)) | {985, 995, 1005, 1025, 1055}):
        sk1.value = C.clamp((float(f) - 985.0) / 70.0, 0.0, 1.0) ** 0.68; sk1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(obj, [(985, 1055)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_mach_shock_cone(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Crisp expanding 60-deg open-ended Mach shockwave cone (`UV.y` leading shock lip, zero solid dome)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n_ax, n_seg, x_len, tan_h = 10, 32, 0.85, math.tan(math.radians(30.0))
    rings = []
    for i in range(n_ax + 1):
        x = 0.04 + x_len * (i / float(n_ax))
        ry = 0.08 + x * tan_h; rz = max(0.05, ry * 0.62)
        rings.append([bm.verts.new((x, ry * math.cos(2.0 * math.pi * j / n_seg), rz * math.sin(2.0 * math.pi * j / n_seg))) for j in range(n_seg)])
    for i in range(n_ax):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            fc = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            u0, u1, v0, v1 = j / float(n_seg), (j + 1) / float(n_seg), i / float(n_ax), (i + 1) / float(n_ax)
            for lp, uv in zip(fc.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cone = _mesh_obj("VFX_MachShockCone", bm, col, mats.get("optical_ring"), parent=parent, loc=(0.02, 0.0, C.MINE_POS[2] + 0.02))
    cone.rotation_euler = Euler((0.0, math.radians(-C.FAN_VERT_CENTER_DEG), 0.0), "XYZ")
    for f in sorted(set(range(984, 1114, 3)) | {984, 986, 994, 1005, 1025, 1065, 1098, 1112}):
        u = C.clamp((float(f) - 984.0) / 114.0, 0.0, 1.15)
        sc = 0.22 + 4.45 * (u ** 0.72)
        cone.scale, cone.location = (sc, sc * 0.96, sc * 0.92), (0.02 + 0.35 * u, 0.0, C.MINE_POS[2] + 0.02 + 0.14 * u)
        cone.keyframe_insert("scale", frame=f); cone.keyframe_insert("location", frame=f)
    m_ring = mats.get("optical_ring")
    if m_ring and m_ring.node_tree and "Optical_Ring_Strength" in m_ring.node_tree.nodes:
        nd = m_ring.node_tree.nodes["Optical_Ring_Strength"].outputs[0]
        for f, val in ((983, 0.0), (986, 1.8), (1005, 1.5), (1045, 0.9), (1098, 0.35), (1112, 0.0)):
            nd.default_value = float(val); nd.keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(cone, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(cone, [(985, 1112)], total_frames=C.TOTAL_FRAMES)
    return cone


def _build_ground_blast_kickup(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """128 smaller irregular dark soil/pine clods arcing steeply upward with motion blur + 4 scour dust plumes."""
    bm, rng, shards = bmesh.new(), random.Random(7177), []
    for i in range(128):
        az, r0 = math.radians(rng.uniform(-34.0, 34.0)), rng.uniform(0.06, 1.45)
        start = Vector((r0 * math.cos(az), r0 * math.sin(az), 0.012))
        rot_m = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), az), "XYZ").to_matrix().to_4x4()
        sc = (rng.uniform(0.006, 0.022), rng.uniform(0.005, 0.018), rng.uniform(0.004, 0.014), 1.0)
        v0 = len(bm.verts)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5, matrix=Matrix.Translation(start) @ rot_m @ Matrix.Diagonal(sc))
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}:
            fc.material_index = 1 if (i % 3 != 0) else 0
        bm.verts.ensure_lookup_table()
        shards.append((v0, len(bm.verts), Vector((math.cos(az), math.sin(az), 0.0)) * rng.uniform(0.45, 1.85) + Vector((0.0, 0.0, rng.uniform(0.65, 2.15)))))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dirt = _mesh_obj("VFX_GroundDirt_Kickup", bm, col, [mats.get("forest_floor"), mats.get("charred_wood", mats.get("forest_floor"))], parent=parent, shadow=True)
    sk0, skm, ske = dirt.shape_key_add(name="Basis", from_mix=False), dirt.shape_key_add(name="Kick_Mid", from_mix=False), dirt.shape_key_add(name="Kick_End", from_mix=False)
    for v0, v1, vel in shards:
        dm, de = vel * 0.48 + Vector((0.0, 0.0, -0.22)), vel * 1.12 + Vector((0.0, 0.0, -1.55))
        for vi in range(v0, v1):
            p0 = sk0.data[vi].co
            skm.data[vi].co = Vector((p0.x + dm.x, p0.y + dm.y, max(0.015, p0.z + dm.z)))
            ske.data[vi].co = Vector((p0.x + de.x, p0.y + de.y, max(0.010, p0.z + de.z)))
    for f in sorted(set(range(985, 1146, 4)) | {985, 1005, 1035, 1098, 1145}):
        u = C.clamp((float(f) - 985.0) / 160.0, 0.0, 1.0)
        skm.value, ske.value = C.clamp(4.0 * u * (1.0 - u), 0.0, 1.0), C.clamp(u * u, 0.0, 1.0)
        skm.keyframe_insert("value", frame=f); ske.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(dirt.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(dirt, [(985, 1145)], total_frames=C.TOTAL_FRAMES)
    m_gd, plumes = mats.get("ground_dust", mats.get("wood_splinter_dust")), []
    for idx, (x0, y0, z0, x1, y1, z1, rad, sd) in enumerate((
        (0.22,  0.00, 0.08, 1.35,  0.00, 0.34, (0.48, 0.34, 0.20), 31.1),
        (0.32, -0.22, 0.08, 1.85, -0.58, 0.36, (0.46, 0.32, 0.20), 37.3),
        (0.32,  0.22, 0.08, 1.85,  0.58, 0.36, (0.46, 0.32, 0.20), 41.9),
        (0.55,  0.04, 0.10, 2.45,  0.08, 0.44, (0.56, 0.44, 0.24), 47.7),
    )):
        pl = _organic_lobe(f"VFX_GroundDust_{idx}", 3, rad, 0.22, sd, col, m_gd, parent, (x0, y0, z0))
        for f in sorted(set(range(985, 1156, 5)) | {985, 1005, 1045, 1098, 1155}):
            u, fade = C.smoothstep(985.0, 1075.0, float(f)), 1.0 - 0.55 * C.smoothstep(1080.0, 1155.0, float(f))
            sc = max(0.02, (0.18 + 1.05 * u) * fade)
            pl.location, pl.scale = C.lerp3((x0, y0, z0), (x1, y1, z1), u), (sc * 1.18, sc, sc * 0.85)
            pl.keyframe_insert("location", frame=f); pl.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(pl, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(pl, [(985, 1155)], total_frames=C.TOTAL_FRAMES)
        plumes.append(pl)
    return {"dirt": dirt, "plumes": plumes}


def _build_forward_blast_and_shockwave(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Multi-lobe smooth AgX white-gold/amber + black soot fireball, feathered shock lip & elevated blast flash."""
    m_det, m_soot = mats.get("c4_detonation"), mats.get("c4_soot", mats.get("c4_detonation"))
    fire_lobes = [(_organic_lobe(nm, sd_n, rad, 0.16, sd, col, m_det, parent, p0), p0, p1) for nm, sd_n, p0, p1, rad, sd in (
        ("VFX_ForwardBlast_Core",   5, (0.06,  0.00, 0.19), (0.52,  0.00, 0.34), (0.44, 0.35, 0.30),  4.2),
        ("VFX_ForwardBlast_Lobe_0", 4, (0.12, -0.10, 0.17), (0.86, -0.34, 0.30), (0.38, 0.28, 0.25),  9.4),
        ("VFX_ForwardBlast_Lobe_1", 4, (0.12,  0.10, 0.17), (0.86,  0.34, 0.30), (0.38, 0.28, 0.25), 14.8),
        ("VFX_ForwardBlast_Lobe_2", 4, (0.18,  0.00, 0.24), (1.06,  0.02, 0.44), (0.42, 0.30, 0.26), 19.6),
        ("VFX_ForwardBlast_Lobe_3", 4, (0.08,  0.02, 0.28), (0.64,  0.06, 0.56), (0.36, 0.32, 0.28), 25.1),
    )]
    soot_lobes = [(_organic_lobe(f"VFX_BlastSoot_{i}", 4, rad, 0.20, sd, col, m_soot, parent, p0), p0, p1) for i, (p0, p1, rad, sd) in enumerate((
        ((-0.08,  0.00, 0.24), (-0.28,  0.02, 0.62), (0.38, 0.34, 0.34),  7.1),
        (( 0.08,  0.24, 0.22), ( 0.34,  0.54, 0.54), (0.36, 0.32, 0.30), 11.3),
        ((-0.14,  0.28, 0.36), (-0.40,  0.60, 0.78), (0.34, 0.30, 0.28), 15.7),
        (( 0.16,  0.04, 0.38), ( 0.46,  0.08, 0.84), (0.42, 0.36, 0.38), 21.9),
        ((-0.18, -0.10, 0.18), (-0.50, -0.24, 0.46), (0.32, 0.30, 0.28), 27.4),
        (( 0.24,  0.28, 0.32), ( 0.76,  0.68, 0.74), (0.36, 0.32, 0.32), 33.2),
        (( 0.30,  0.16, 0.36), ( 0.88,  0.44, 0.82), (0.36, 0.32, 0.32), 39.8),
    ))]
    sparks_fwd, mach_cone, ground_fx = _build_forward_blast_sparks(col, mats, parent), _build_mach_shock_cone(col, mats, parent), _build_ground_blast_kickup(col, mats, parent)
    dlight = _point_light("VFX_Detonation_Light", (0.38, 0.0, 0.85), (1.0, 0.54, 0.10), 0.65, col, parent)
    sw_d = bpy.data.lights.new("VFX_BlastSweep_Light", type="AREA")
    sw_d.color, sw_d.shape, sw_d.size, sw_d.energy = (1.0, 0.58, 0.14), "DISK", 1.20, 0.0
    if hasattr(sw_d, "spread"): sw_d.spread = math.radians(82.0)
    sw_l = bpy.data.objects.new("VFX_BlastSweep_Light", sw_d)
    sw_l.location, sw_l.parent = (0.55, 0.0, 0.88), parent
    sw_l.rotation_euler = (Vector((4.45, 0.0, 0.72)) - Vector((0.55, 0.0, 0.88))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(sw_l, "visible_camera"): sw_l.visible_camera = False
    col.objects.link(sw_l)
    for f in sorted(set(range(983, 1142, 3)) | {983, 984, 986, 990, 994, 1005, 1035, 1085, 1135}):
        f_grow, f_fade = C.smoothstep(984.0, 1020.0, float(f)), 1.0 - C.smoothstep(1034.0, 1112.0, float(f))
        for fi, (fl, p0, p1) in enumerate(fire_lobes):
            u_l = C.smoothstep(984.0 + fi * 1.5, 1020.0 + fi * 2.5, float(f))
            fs = max(0.01, (0.16 + (1.08 if fi == 0 else 0.96) * u_l) * (0.24 + 0.76 * f_fade))
            fl.location, fl.scale = C.lerp3(p0, p1, u_l), (fs * (1.20 if fi else 1.14), fs * 0.96, fs * 0.90)
            fl.rotation_euler = Euler((0.0, 0.0, 0.28 * u_l * (1 if fi % 2 == 0 else -1)), "XYZ")
            fl.keyframe_insert("location", frame=f); fl.keyframe_insert("scale", frame=f); fl.keyframe_insert("rotation_euler", frame=f)
        s_grow, s_fade = C.smoothstep(984.0, 1036.0, float(f)), 1.0 - 0.50 * C.smoothstep(1066.0, 1138.0, float(f))
        for si, (lb, p0, p1) in enumerate(soot_lobes):
            ss = max(0.01, (0.20 + 1.18 * s_grow) * s_fade)
            lb.location, lb.scale = C.lerp3(p0, p1, s_grow), (ss, ss * (0.94 + 0.08 * (si % 2)), ss * 1.06)
            lb.rotation_euler = Euler((0.0, 0.0, 0.35 * s_grow * (1 if si % 2 == 0 else -1)), "XYZ")
            lb.keyframe_insert("location", frame=f); lb.keyframe_insert("scale", frame=f); lb.keyframe_insert("rotation_euler", frame=f)
        en = 0.0 if f < 984 else (1650.0 * C.smoothstep(983.5, 988.0, float(f)) if f <= 994 else 1650.0 * math.exp(-0.048 * (float(f) - 994.0)) * (1.0 - C.smoothstep(1070.0, 1116.0, float(f))))
        dlight.data.energy, sw_l.data.energy = max(0.0, en), max(0.0, en * 1.12)
        sw_l.location = (0.55 + 2.30 * f_grow, 0.0, 0.88 + 0.22 * f_grow)
        dlight.data.keyframe_insert("energy", frame=f); sw_l.keyframe_insert("location", frame=f); sw_l.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((dlight.data, sw_l, sw_l.data, *[lb for lb, _, _ in fire_lobes + soot_lobes]), interp="BEZIER", handle_type="AUTO_CLAMPED")
    for fl, _, _ in fire_lobes: SA.keyframe_visibility(fl, [(984, 1112)], total_frames=C.TOTAL_FRAMES)
    for lb, _, _ in soot_lobes: SA.keyframe_visibility(lb, [(984, 1140)], total_frames=C.TOTAL_FRAMES)
    return {"fireball": fire_lobes[0][0], "fire_lobes": [lb for lb, _, _ in fire_lobes], "soot_lobes": [lb for lb, _, _ in soot_lobes], "sparks": sparks_fwd, "mach_cone": mach_cone, "ground_kickup": ground_fx, "light": dlight, "sweep_light": sw_l}


def _build_rear_backblast_plumes(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Low ground-hugging dissipating rear gas plumes strictly X > -2.35, Z < 0.78 (ZERO fog smear on soldier/berm!)."""
    m_gas, plumes = mats.get("backblast_gas"), []
    if m_gas and m_gas.node_tree and "Backblast_Opacity" in m_gas.node_tree.nodes:
        nd = m_gas.node_tree.nodes["Backblast_Opacity"].outputs[0]
        for f, op in ((984, 0.56), (1248, 0.54), (1368, 0.34), (1460, 0.22), (1560, 0.14)):
            nd.default_value = op; nd.keyframe_insert("default_value", frame=f)
    kfs = sorted(set(range(984, C.TOTAL_FRAMES + 1, 12)) | {984, 1245, 1248, 1368, 1446, 1460, C.TOTAL_FRAMES})
    for idx, (p0, p1, rad, seed) in enumerate((
        ((-0.24,  0.02, 0.18), (-1.15,  0.04, 0.34), (0.36, 0.30, 0.22),  2.1),
        ((-0.34, -0.14, 0.18), (-1.58, -0.24, 0.38), (0.38, 0.32, 0.22),  5.3),
        ((-0.32,  0.18, 0.20), (-1.52,  0.30, 0.38), (0.38, 0.32, 0.22),  8.7),
        ((-0.40,  0.02, 0.22), (-1.82, -0.04, 0.42), (0.40, 0.34, 0.24), 11.4),
        ((-0.02,  0.00, 0.12), (-0.12,  0.02, 0.32), (0.24, 0.22, 0.24), 14.9),
        ((-0.08,  0.04, 0.16), (-0.42, -0.06, 0.40), (0.28, 0.26, 0.24), 19.3),
    )):
        p = _organic_lobe(f"VFX_BackblastPlume_{idx}", 3, rad, 0.22, seed, col, m_gas, parent, p0)
        for f in kfs:
            prog, u_m = C.backblast_gas_progress(float(f)), C.smoothstep(984.0, 1450.0, float(f))
            fade = 1.0 - (0.34 if idx >= 4 else 0.48) * C.smoothstep(1340.0, 1560.0, float(f))
            sc = max(0.02, (0.24 + 0.76 * prog) * fade)
            p.location, p.scale = C.lerp3(p0, p1, u_m), (sc, sc * (0.98 + 0.14 * u_m), sc * 0.90)
            p.rotation_euler = Euler((0.0, 0.0, 0.45 * u_m * (1 if idx % 2 == 0 else -1)), "XYZ")
            p.keyframe_insert("location", frame=f); p.keyframe_insert("scale", frame=f); p.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(p, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(p, [(984, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        plumes.append(p)
    return plumes


def _build_wood_dust_bursts(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Warm tan sawdust plumes erupting around all 5 tactical birch targets on f=1098..1244."""
    m_dust, bursts = mats.get("wood_splinter_dust", mats.get("backblast_gas")), []
    for idx, (tx, ty, tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg); dx, dy = math.cos(az), math.sin(az); tx_t, ty_t = -dy, dx
        for s_idx, (dr, dt, dz, rad) in enumerate(((0.08, 0.0, 0.00, (0.36, 0.30, 0.44)), (0.14, -0.14, 0.18, (0.28, 0.24, 0.34)), (0.16, 0.14, -0.10, (0.30, 0.26, 0.36)))):
            puff = _organic_lobe(f"VFX_WoodDust_{idx}_{s_idx}", 3, rad, 0.26, 21.0 + idx * 7.1 + s_idx * 3.7, col, m_dust, parent, (tx + dx * dr + tx_t * dt, ty + dy * dr + ty_t * dt, tz + dz))
            for f in sorted(set(range(1096, 1245, 5)) | {1098, 1135, 1158, 1215, 1244}):
                u = C.plywood_shred_progress(float(f) - idx * 1.5 - s_idx * 2.0)
                fade, push = 1.0 - 0.42 * C.smoothstep(1168.0, 1244.0, float(f)), dr + (0.64 + 0.14 * s_idx) * u
                sc = max(0.01, (0.14 + 1.02 * u) * fade)
                puff.location, puff.scale = (tx + dx * push + tx_t * dt * (1.0 + 0.48 * u), ty + dy * push + ty_t * dt * (1.0 + 0.48 * u), tz + dz + 0.20 * u), (sc, sc, sc * 1.12)
                puff.keyframe_insert("location", frame=f); puff.keyframe_insert("scale", frame=f)
            SA.set_fcurve_interp(puff, interp="BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(puff, [(1098, 1244)], total_frames=C.TOTAL_FRAMES)
            bursts.append(puff)
    return bursts


def build_claymore_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all diegetic & explosive Claymore VFX synced to claymore_contract.EV."""
    stage_root = local_roots.get("stage")
    return {
        "wire_pulse": _build_wire_pulse(col, mats, stage_root),
        "cap_flash": _build_cap_flash(col, mats, stage_root),
        "forward_blast": _build_forward_blast_and_shockwave(col, mats, stage_root),
        "backblast_plumes": _build_rear_backblast_plumes(col, mats, stage_root),
        "wood_dust": _build_wood_dust_bursts(col, mats, stage_root),
    }
