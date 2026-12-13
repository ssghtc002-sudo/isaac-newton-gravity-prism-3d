"""hero_claymore_vfx.py — Grounded 3D Multi-Shell AgX Detonation, 60-Deg Mach Shock Cone & Blast Kickup (<= 220 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import hero_claymore_vfx_detail as VD
import studio_animation as SA


def _build_forward_blast_sparks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """140 crisp directional molten amber-gold blast sparks & embers strictly inside 60-deg wedge (`1005`)."""
    bm, rng, ranges, org = bmesh.new(), random.Random(3088), [], Vector((0.08, 0.0, C.MINE_POS[2] + 0.05))
    for _ in range(140):
        az, el = math.radians(rng.uniform(-29.0, 29.0)), math.radians(rng.uniform(0.5, 24.0))
        dv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        v0 = len(bm.verts)
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=5, radius1=0.00028, radius2=rng.uniform(0.0013, 0.0028),
            depth=rng.uniform(0.060, 0.175),
            matrix=Matrix.Translation(org + dv * rng.uniform(0.06, 0.36)) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )
        bm.verts.ensure_lookup_table()
        ranges.append((v0, len(bm.verts), dv * rng.uniform(1.05, 2.55)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = VD._mesh_obj("VFX_ForwardBlast_Sparks", bm, col, mats.get("cap_flash"), parent=parent)
    sk0, sk1 = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Spark_Burst", from_mix=False)
    for v0, v1, shift in ranges:
        for vi in range(v0, v1):
            sk1.data[vi].co = sk0.data[vi].co + shift
    for f in sorted(set(range(985, 1056, 3)) | {985, 995, 1005, 1025, 1055}):
        sk1.value = C.clamp((float(f) - 985.0) / 70.0, 0.0, 1.0) ** 0.68
        sk1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    SA.keyframe_visibility(obj, [(985, 1055)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_mach_shock_cone(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Crisp expanding 60-deg open-ended Mach dust/vapor shock cone framing the supersonic steel-ball swarm."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n_ax, n_seg, x_len, tan_h = 12, 36, 0.90, math.tan(math.radians(30.0))
    rings = []
    for i in range(n_ax + 1):
        x = 0.05 + x_len * (i / float(n_ax))
        ry = 0.08 + x * tan_h
        rz = max(0.06, ry * 0.62)
        rings.append([bm.verts.new((x, ry * math.cos(2.0 * math.pi * j / n_seg), rz * math.sin(2.0 * math.pi * j / n_seg))) for j in range(n_seg)])
    for i in range(n_ax):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            fc = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            u0, u1, v0, v1 = j / float(n_seg), (j + 1) / float(n_seg), i / float(n_ax), (i + 1) / float(n_ax)
            for lp, uv in zip(fc.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cone = VD._mesh_obj("VFX_MachShockCone", bm, col, mats.get("optical_ring"), parent=parent, loc=(0.02, 0.0, C.MINE_POS[2] + 0.04))
    cone.rotation_euler = Euler((0.0, math.radians(-C.FAN_VERT_CENTER_DEG), 0.0), "XYZ")
    for f in sorted(set(range(984, 1114, 3)) | {984, 986, 994, 1005, 1025, 1065, 1098, 1112}):
        u = C.clamp((float(f) - 984.0) / 114.0, 0.0, 1.15)
        sc = 0.25 + 4.35 * (u ** 0.72)
        cone.scale, cone.location = (sc, sc * 0.96, sc * 0.92), (0.04 + 0.34 * u, 0.0, C.MINE_POS[2] + 0.04 + 0.14 * u)
        cone.keyframe_insert("scale", frame=f); cone.keyframe_insert("location", frame=f)
    m_ring = mats.get("optical_ring")
    if m_ring and m_ring.node_tree and "Optical_Ring_Strength" in m_ring.node_tree.nodes:
        nd = m_ring.node_tree.nodes["Optical_Ring_Strength"].outputs[0]
        for f, val in ((983, 0.0), (986, 3.6), (1005, 3.2), (1045, 1.8), (1098, 0.6), (1112, 0.0)):
            nd.default_value = float(val); nd.keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(cone, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(cone, [(985, 1112)], total_frames=C.TOTAL_FRAMES)
    return cone


def _directional_jet_lobe(
    name: str, subdiv: int, radii: tuple[float, float, float], amp: float, seed: float,
    col: Any, mat: Any, parent: Any, loc: tuple[float, float, float], ground_clip_z: float = -0.02,
) -> Any:
    """Ragged forward-jetting (+X) flame/smoke tongue anchored flush into soil (ZERO spherical lava potato!)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    for v in bm.verts:
        p = v.co
        # Stretch sharply forward along +X with ragged supersonic flame tongues & flatten bottom onto ground
        fwd = 1.0 + 0.55 * max(0.0, p.x) - 0.32 * max(0.0, -p.x)
        taper = 1.0 - 0.34 * max(0.0, p.x)
        spike = 1.0 + amp * (
            math.sin(p.y * 6.5 + p.z * 7.2 + seed) * math.cos(p.x * 5.2 - seed * 0.8)
            + 0.55 * math.sin(p.y * 13.5 - p.z * 11.8 + p.x * 9.4 + seed * 1.9)
        )
        vx = p.x * rx * fwd * spike
        vy = p.y * ry * taper * spike
        vz = p.z * rz * taper * spike
        if loc[2] + vz < ground_clip_z:
            vz = ground_clip_z - loc[2] + 0.015 * abs(math.sin(vx * 12.0 + vy * 12.0 + seed))
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return VD._mesh_obj(name, bm, col, mat, parent=parent, loc=loc, shadow=False)


def _build_ground_blast_kickup(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """150 blasted soil clods + low ground-hugging radial dirt/dust shock skirt sweeping outward along soil."""
    bm, rng, shards = bmesh.new(), random.Random(7177), []
    for i in range(150):
        az, r0 = math.radians(rng.uniform(-38.0, 38.0)), rng.uniform(0.05, 1.35)
        start = Vector((r0 * math.cos(az), r0 * math.sin(az), 0.012))
        rot_m = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), az), "XYZ").to_matrix().to_4x4()
        sc = (rng.uniform(0.007, 0.026), rng.uniform(0.006, 0.020), rng.uniform(0.004, 0.016), 1.0)
        v0 = len(bm.verts)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5, matrix=Matrix.Translation(start) @ rot_m @ Matrix.Diagonal(sc))
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}:
            fc.material_index = 1 if (i % 3 != 0) else 0
        bm.verts.ensure_lookup_table()
        shards.append((v0, len(bm.verts), Vector((math.cos(az), math.sin(az), 0.0)) * rng.uniform(0.55, 1.95) + Vector((0.0, 0.0, rng.uniform(0.60, 2.10)))))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dirt = VD._mesh_obj("VFX_GroundDirt_Kickup", bm, col, [mats.get("forest_floor"), mats.get("charred_wood", mats.get("forest_floor"))], parent=parent, shadow=True)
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

    # Low ground-hugging radial dirt/dust shock skirt anchoring explosion seamlessly into forest floor
    m_gd, plumes = mats.get("ground_dust", mats.get("wood_splinter_dust")), []
    for idx, (x0, y0, z0, x1, y1, z1, rad, sd) in enumerate((
        (0.04,  0.00, 0.04, 0.22,  0.00, 0.11, (0.68, 0.62, 0.14), 29.7),
        (0.28,  0.00, 0.05, 1.38,  0.00, 0.18, (0.65, 0.36, 0.15), 31.1),
        (0.32, -0.22, 0.05, 1.65, -0.44, 0.20, (0.58, 0.32, 0.15), 37.3),
        (0.32,  0.22, 0.05, 1.65,  0.42, 0.20, (0.58, 0.32, 0.15), 41.9),
    )):
        pl = _directional_jet_lobe(f"VFX_GroundDust_{idx}", 3, rad, 0.28, sd, col, m_gd, parent, (x0, y0, z0), ground_clip_z=-0.03)
        for f in sorted(set(range(985, 1156, 5)) | {985, 1005, 1045, 1098, 1155}):
            u, fade = C.smoothstep(985.0, 1068.0, float(f)), 1.0 - 0.55 * C.smoothstep(1080.0, 1155.0, float(f))
            sc = max(0.02, (0.24 + 0.96 * u) * fade)
            pl.location, pl.scale = C.lerp3((x0, y0, z0), (x1, y1, z1), u), (sc * 1.24, sc * 1.08, sc * 0.78)
            pl.keyframe_insert("location", frame=f); pl.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(pl, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(pl, [(985, 1155)], total_frames=C.TOTAL_FRAMES)
        plumes.append(pl)
    return {"dirt": dirt, "plumes": plumes}


def _build_forward_blast_and_shockwave(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """True directional forward-blasting (+X) C4 explosion: amber-gold supersonic core + flame tongues + HE carbon smoke."""
    m_det, m_soot = mats.get("c4_detonation"), mats.get("c4_soot", mats.get("c4_detonation"))
    # Ground-anchored blinding amber-gold core + 5 directional +X ragged supersonic flame tongues (ZERO round bottom!)
    fire_lobes = [(_directional_jet_lobe(nm, sd_n, rad, 0.34, sd, col, m_det, parent, p0, ground_clip_z=-0.02), p0, p1) for nm, sd_n, p0, p1, rad, sd in (
        ("VFX_ForwardBlast_Core",   5, (0.10,  0.00, 0.11), (0.48,  0.00, 0.22), (0.46, 0.28, 0.24),  4.2),
        ("VFX_ForwardBlast_Lobe_0", 4, (0.24,  0.00, 0.13), (0.98,  0.02, 0.26), (0.58, 0.24, 0.22),  9.4),
        ("VFX_ForwardBlast_Lobe_1", 4, (0.22, -0.14, 0.10), (0.92, -0.36, 0.22), (0.52, 0.22, 0.18), 14.8),
        ("VFX_ForwardBlast_Lobe_2", 4, (0.22,  0.14, 0.10), (0.92,  0.36, 0.22), (0.52, 0.22, 0.18), 19.6),
        ("VFX_ForwardBlast_Lobe_3", 4, (0.18, -0.04, 0.20), (0.76, -0.12, 0.42), (0.44, 0.24, 0.24), 25.1),
        ("VFX_ForwardBlast_Lobe_4", 4, (0.32,  0.06, 0.16), (1.28,  0.14, 0.30), (0.54, 0.20, 0.18), 31.7),
    )]
    # Dense layered dark-charcoal/grey HE carbon smoke billowing behind & above ground zero (ZERO muddy-brown upper puff!)
    soot_lobes = [(_directional_jet_lobe(f"VFX_BlastSoot_{i}", 4, rad, 0.34, sd, col, m_soot, parent, p0, ground_clip_z=-0.02), p0, p1) for i, (p0, p1, rad, sd) in enumerate((
        ((-0.12,  0.00, 0.18), (-0.28,  0.00, 0.58), (0.44, 0.36, 0.36),  7.1),
        (( 0.08,  0.04, 0.36), ( 0.24,  0.06, 0.98), (0.54, 0.42, 0.46), 11.3),
        ((-0.24, -0.14, 0.16), (-0.44, -0.22, 0.52), (0.40, 0.32, 0.32), 15.7),
        (( 0.18,  0.18, 0.28), ( 0.46,  0.30, 0.78), (0.46, 0.36, 0.36), 21.9),
        (( 0.28, -0.18, 0.26), ( 0.62, -0.32, 0.66), (0.44, 0.34, 0.34), 27.4),
        ((-0.04,  0.08, 0.46), ( 0.10,  0.16, 1.18), (0.52, 0.40, 0.44), 33.2),
        ((-0.18,  0.12, 0.34), (-0.32,  0.22, 0.88), (0.46, 0.38, 0.40), 39.5),
        (( 0.34,  0.04, 0.42), ( 0.78,  0.08, 0.96), (0.48, 0.36, 0.38), 44.8),
    ))]
    sparks_fwd, ground_fx = _build_forward_blast_sparks(col, mats, parent), _build_ground_blast_kickup(col, mats, parent)
    dlight = VD._point_light("VFX_Detonation_Light", (0.36, 0.0, 0.72), (1.0, 0.44, 0.05), 0.55, col, parent)
    sw_d = bpy.data.lights.new("VFX_BlastSweep_Light", type="AREA")
    sw_d.color, sw_d.shape, sw_d.size, sw_d.energy = (1.0, 0.48, 0.07), "DISK", 1.20, 0.0
    if hasattr(sw_d, "spread"):
        sw_d.spread = math.radians(82.0)
    sw_l = bpy.data.objects.new("VFX_BlastSweep_Light", sw_d)
    sw_l.location, sw_l.parent = (0.55, 0.0, 0.88), parent
    sw_l.rotation_euler = (Vector((4.45, 0.0, 0.72)) - Vector((0.55, 0.0, 0.88))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(sw_l, "visible_camera"):
        sw_l.visible_camera = False
    col.objects.link(sw_l)
    for f in sorted(set(range(983, 1142, 3)) | {983, 984, 986, 990, 994, 1005, 1035, 1085, 1135}):
        f_grow, f_fade = C.smoothstep(984.0, 1018.0, float(f)), 1.0 - C.smoothstep(1034.0, 1112.0, float(f))
        for fi, (fl, p0, p1) in enumerate(fire_lobes):
            u_l = C.smoothstep(984.0 + fi * 1.2, 1018.0 + fi * 2.0, float(f))
            fs = max(0.01, (0.20 + (1.12 if fi == 0 else 1.02) * u_l) * (0.24 + 0.76 * f_fade))
            fl.location, fl.scale = C.lerp3(p0, p1, u_l), (fs * 1.32, fs * 0.94, fs * 0.92)
            fl.rotation_euler = Euler((0.0, math.radians(-5.0), 0.18 * u_l * (1 if fi % 2 == 0 else -1)), "XYZ")
            fl.keyframe_insert("location", frame=f); fl.keyframe_insert("scale", frame=f); fl.keyframe_insert("rotation_euler", frame=f)
        s_grow, s_fade = C.smoothstep(984.0, 1034.0, float(f)), 1.0 - 0.50 * C.smoothstep(1066.0, 1138.0, float(f))
        for si, (lb, p0, p1) in enumerate(soot_lobes):
            ss = max(0.01, (0.24 + 1.14 * s_grow) * s_fade)
            lb.location, lb.scale = C.lerp3(p0, p1, s_grow), (ss * 1.08, ss * (0.96 + 0.08 * (si % 2)), ss * 1.08)
            lb.rotation_euler = Euler((0.0, 0.0, 0.35 * s_grow * (1 if si % 2 == 0 else -1)), "XYZ")
            lb.keyframe_insert("location", frame=f); lb.keyframe_insert("scale", frame=f); lb.keyframe_insert("rotation_euler", frame=f)
        en = 0.0 if f < 984 else (850.0 * C.smoothstep(983.5, 988.0, float(f)) if f <= 994 else 850.0 * math.exp(-0.048 * (float(f) - 994.0)) * (1.0 - C.smoothstep(1070.0, 1116.0, float(f))))
        dlight.data.energy, sw_l.data.energy = max(0.0, en), max(0.0, en * 0.90)
        sw_l.location = (0.55 + 2.30 * f_grow, 0.0, 0.88 + 0.22 * f_grow)
        dlight.data.keyframe_insert("energy", frame=f); sw_l.keyframe_insert("location", frame=f); sw_l.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((dlight.data, sw_l, sw_l.data, *[lb for lb, _, _ in fire_lobes + soot_lobes]), interp="BEZIER", handle_type="AUTO_CLAMPED")
    for fl, _, _ in fire_lobes:
        SA.keyframe_visibility(fl, [(984, 1112)], total_frames=C.TOTAL_FRAMES)
    for lb, _, _ in soot_lobes:
        SA.keyframe_visibility(lb, [(984, 1140)], total_frames=C.TOTAL_FRAMES)
    return {"fireball": fire_lobes[0][0], "fire_lobes": [lb for lb, _, _ in fire_lobes], "soot_lobes": [lb for lb, _, _ in soot_lobes], "sparks": sparks_fwd, "ground_kickup": ground_fx, "light": dlight, "sweep_light": sw_l}


def build_claymore_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all diegetic & explosive Claymore VFX synced to claymore_contract.EV."""
    stage_root = local_roots.get("stage")
    return {
        "wire_pulse": VD.build_wire_pulse(col, mats, stage_root),
        "cap_flash": VD.build_cap_flash(col, mats, stage_root),
        "forward_blast": _build_forward_blast_and_shockwave(col, mats, stage_root),
        "backblast_plumes": VD.build_rear_backblast_plumes(col, mats, stage_root),
        "wood_dust": VD.build_wood_dust_bursts(col, mats, stage_root),
    }
