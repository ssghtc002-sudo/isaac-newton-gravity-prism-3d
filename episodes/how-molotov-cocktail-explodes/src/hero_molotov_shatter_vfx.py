"""hero_molotov_shatter_vfx.py — 96 Curved Glass Shards, Splash Sheets/Ligaments, Constant-Radius Droplets & Tumbling Rag (<= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_molotov_bottle as HMB
import hero_molotov_fire_vfx as HMF
import molotov_contract as C
import molotov_materials as MM
import studio_animation as SA

Vec3 = tuple[float, float, float]
_set_val = HMB.set_val_node


def _make_neck_ring_mesh(name: str, mats: dict[str, Any], rng: random.Random) -> Any:
    """Recognizable broken emerald bottle neck collar & beaded mouth lip (`220-310deg` arc, jagged lower break)."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mats["glass_shard_body"]); mesh.materials.append(mats["glass_shard_edge"])
    bm, segs, rings = bmesh.new(), 20, 7
    arc = rng.uniform(math.radians(220.0), math.radians(310.0))
    go, gi = [], []
    for ri in range(rings):
        u = ri / (rings - 1)
        r_out = 0.0135 + (0.0018 if u > 0.78 else 0.0) + 0.0032 * ((1.0 - u) ** 2.2)
        r_in = r_out - 0.0030
        ro, ri_r = [], []
        for si in range(segs):
            v = si / (segs - 1)
            a = -0.5 * arc + v * arc
            jag = -0.012 * (1.0 - u) * (0.5 + 0.5 * math.sin(3.5 * a + 0.7) + 0.3 * math.cos(7.0 * a))
            z = -0.022 + 0.044 * u + jag
            ro.append(bm.verts.new((r_out * math.cos(a), r_out * math.sin(a), z)))
            ri_r.append(bm.verts.new((r_in * math.cos(a), r_in * math.sin(a), z)))
        go.append(ro); gi.append(ri_r)
    for ri in range(rings - 1):
        for si in range(segs - 1):
            bm.faces.new((go[ri][si], go[ri][si + 1], go[ri + 1][si + 1], go[ri + 1][si])).material_index = 0
            bm.faces.new((gi[ri][si], gi[ri + 1][si], gi[ri + 1][si + 1], gi[ri][si + 1])).material_index = 0
        bm.faces.new((go[ri][0], gi[ri][0], gi[ri + 1][0], go[ri + 1][0])).material_index = 1
        bm.faces.new((go[ri][-1], go[ri + 1][-1], gi[ri + 1][-1], gi[ri][-1])).material_index = 1
    for si in range(segs - 1):
        bm.faces.new((go[0][si], gi[0][si], gi[0][si + 1], go[0][si + 1])).material_index = 1
        bm.faces.new((go[-1][si], go[-1][si + 1], gi[-1][si + 1], gi[-1][si])).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces: fc.smooth = (fc.material_index == 0)
    bm.to_mesh(mesh); bm.free()
    return mesh


def _make_curved_shard_mesh(name: str, mats: dict[str, Any], rng: random.Random, kind: str) -> Any:
    """Irregular 3-5 sided curved emerald bottle chunks (shoulder, thick base punt, large body & sharp slivers)."""
    if kind == "neck_ring":
        return _make_neck_ring_mesh(name, mats, rng)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mats["glass_shard_body"])  # slot 0: glossy dark-emerald glass face (ZERO black clump/confetti)
    mesh.materials.append(mats["glass_shard_edge"])  # slot 1: crisp glinting fractured emerald edge
    bm = bmesh.new()
    taper = 0.0
    if kind == "shoulder":
        r_cyl, thick, s_ang, s_z, n_sides, taper = 0.032, 0.0034, rng.uniform(0.60, 1.08), rng.uniform(0.064, 0.092), rng.choice((4, 5)), 0.42
    elif kind == "base_punt":
        r_cyl, thick, s_ang, s_z, n_sides = 0.0355, 0.0076, rng.uniform(0.62, 1.15), rng.uniform(0.042, 0.062), rng.choice((4, 5))
    elif kind == "body_large":
        r_cyl, thick, s_ang, s_z, n_sides = 0.0373, 0.0034, rng.uniform(0.55, 0.96), rng.uniform(0.056, 0.088), rng.choice((4, 4, 5))
    elif kind == "body":
        r_cyl, thick, s_ang, s_z, n_sides = 0.0373, 0.0032, rng.uniform(0.32, 0.68), rng.uniform(0.024, 0.052), rng.choice((3, 4, 4, 5))
    elif kind == "neck":
        r_cyl, thick, s_ang, s_z, n_sides = rng.uniform(0.0135, 0.022), 0.0032, rng.uniform(0.40, 0.85), rng.uniform(0.020, 0.046), rng.choice((3, 4, 5))
    else:  # acute needle splinter
        r_cyl, thick, s_ang, s_z, n_sides = 0.0373, 0.0030, rng.uniform(0.14, 0.32), rng.uniform(0.014, 0.034), 3

    rot0 = rng.uniform(0.0, 2.0 * math.pi)
    angs = sorted((rot0 + (2.0 * math.pi * k / n_sides) + rng.uniform(-0.34, 0.34)) for k in range(n_sides))
    spike_idx = rng.randrange(n_sides)
    pts2 = [
        (math.cos(th) * (rng.uniform(1.16, 1.56) if k == spike_idx else rng.uniform(0.52, 0.98)) * s_ang * 0.52,
         math.sin(th) * (rng.uniform(1.16, 1.56) if k == spike_idx else rng.uniform(0.52, 0.98)) * s_z * 0.56)
        for k, th in enumerate(angs)
    ]
    poly2: list[tuple[float, float]] = []
    for k in range(n_sides):
        a0, z0 = pts2[k]; a1, z1 = pts2[(k + 1) % n_sides]
        poly2.append((a0, z0))
        poly2.append((0.5 * (a0 + a1) + rng.uniform(-0.04, 0.04) * s_ang, 0.5 * (z0 + z1) + rng.uniform(-0.04, 0.04) * s_z))

    def _cyl_pt(ang: float, zz: float, is_inner: bool) -> tuple[float, float, float]:
        r_local = max(0.012, r_cyl * (1.0 - taper * C.clamp(zz / max(0.02, s_z) + 0.5, 0.0, 1.0)))
        rad = r_local - (thick if is_inner else 0.0)
        return (rad * math.cos(ang) - r_cyl, rad * math.sin(ang), zz)

    vo_c, vi_c = bm.verts.new(_cyl_pt(0.0, 0.0, False)), bm.verts.new(_cyl_pt(0.0, 0.0, True))
    vo_p = [bm.verts.new(_cyl_pt(a, z, False)) for a, z in poly2]
    vi_p = [bm.verts.new(_cyl_pt(a, z, True)) for a, z in poly2]
    m = len(poly2)
    for k in range(m):
        kn = (k + 1) % m
        bm.faces.new((vo_c, vo_p[k], vo_p[kn])).material_index = 0
        bm.faces.new((vi_c, vi_p[kn], vi_p[k])).material_index = 0
        bm.faces.new((vo_p[k], vi_p[k], vi_p[kn], vo_p[kn])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces: fc.smooth = (fc.material_index == 0)
    bm.to_mesh(mesh); bm.free()
    return mesh


def _build_glass_shards(col: Any, mats: dict[str, Any]) -> list[Any]:
    """96 emerald bottle chunks: neck collars, curved shoulders, thick base punts, large body walls & sharp slivers."""
    rng, shards = random.Random(210874), []
    f_hit, f_res, imp = C.EV["glass_shatter"], C.EV["bgm_resume"], Vector(C.WALL_IMPACT_POS)
    kfs = sorted(set([f_hit, f_hit + 2, f_hit + 6, 960] + list(range(f_hit, C.TOTAL_FRAMES + 1, 16)) + [f_res, C.TOTAL_FRAMES]))
    kinds = (["neck_ring"] * 2) + (["shoulder"] * 6) + (["base_punt"] * 4) + (["body_large"] * 16) + (["body"] * 34) + (["neck"] * 14) + (["splinter"] * 20)
    large_kinds = {"neck_ring", "shoulder", "base_punt", "body_large"}

    for i, kind in enumerate(kinds):
        mesh = _make_curved_shard_mesh(f"VFX_Glass_Shard_{i:02d}", mats, rng, kind)
        obj = bpy.data.objects.new(f"VFX_Glass_Shard_{i:02d}", mesh)
        col.objects.link(obj)
        SA.keyframe_visibility(obj, ((f_hit, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

        az, el = rng.uniform(-math.pi * 0.44, math.pi * 0.44), rng.uniform(-0.42, 0.56)
        spd = rng.uniform(0.36, 0.96) if kind in large_kinds else (rng.uniform(0.45, 1.32) if kind != "splinter" else rng.uniform(0.68, 1.54))
        vx, vy, vz = -abs(math.cos(el) * math.cos(az)) * spd - 0.16, math.cos(el) * math.sin(az) * spd * 0.88, math.sin(el) * spd + 0.14
        r0 = (rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28))
        sp = (rng.uniform(-5.4, 5.4), rng.uniform(-5.4, 5.4), rng.uniform(-5.4, 5.4))
        pad = 0.115 if kind in large_kinds else 0.068
        for f in kfs:
            sr, pt = C.shatter_and_vapor_cloud_state(float(f))["shard_r_m"], max(0.0, (f - f_res) / float(C.FPS))
            obj.location = Vector((
                min(C.WALL_X - pad, imp.x + vx * (sr + pt * 1.42)),
                imp.y + vy * (sr + pt * 1.32),
                max(pad, imp.z + vz * (sr + pt * 1.05) - 2.4 * pt * pt),
            ))
            at = sr * 1.35 + pt * 2.2
            obj.rotation_euler = Euler((r0[0] + sp[0] * at, r0[1] + sp[1] * at, r0[2] + sp[2] * at), "XYZ")
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
        shards.append(obj)
    return shards


import hero_molotov_flight_vfx as HMFV


def _build_fuel_mist_droplets(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Subdivided organic splash crown + curling ligaments + 864 velocity-streaked varied-scale amber fuel droplets."""
    rng = random.Random(210953)
    out_objs = HMFV.build_liquid_sheets_and_ligaments(col, mats, rng)
    f_hit, f_ign, imp = C.EV["glass_shatter"], C.EV["fireball_ignite"], Vector(C.WALL_IMPACT_POS)
    kfs = sorted(set(
        list(range(f_hit, f_ign + 11, 10))
        + list(range(948, 974, 2))
        + [f_hit, 960, C.EV["vapor_cloud_bloom"], C.EV["wick_vapor_touch"], f_ign + 10]
    ))

    # 48 velocity-aligned radial clusters * 14 smooth spherical droplets (fade smoothly on ground contact & evaporation — ZERO cornmeal puddle dots!)
    for ci in range(48):
        az, el, spd = rng.uniform(-1.38, 1.38), rng.uniform(-0.68, 0.72), rng.uniform(0.32, 1.48)
        vx, vy, vz = -abs(math.cos(el) * math.cos(az)) * spd - 0.12, math.cos(el) * math.sin(az) * spd * 0.95, math.sin(el) * spd * 0.92
        rot_q = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler()
        bm = bmesh.new()
        for di in range(14):
            off = Vector((rng.uniform(-0.058, 0.058), rng.uniform(-0.054, 0.054), rng.uniform(-0.054, 0.054)))
            rad = rng.uniform(0.0028, 0.0052) if di < 3 else rng.uniform(0.0011, 0.0028)
            elong = rng.uniform(1.15, 1.55) if di < 5 else rng.uniform(1.02, 1.28)
            bmesh.ops.create_icosphere(
                bm, subdivisions=2, radius=rad,
                matrix=Matrix.Translation(off) @ Matrix.Diagonal((elong, 0.94, 0.94, 1.0)),
            )
        ob = HMF._finish_mesh(col, f"VFX_Fuel_Droplets_{ci:02d}", bm, mats["fuel_mist_droplet"], smooth=True)
        ob.rotation_euler = rot_q
        SA.keyframe_visibility(ob, ((f_hit, 1205),), total_frames=C.TOTAL_FRAMES)

        for f in kfs:
            if f > 1205: continue
            mr = C.shatter_and_vapor_cloud_state(float(f))["mist_r_m"]
            burst_u = (f - f_hit) / float(C.FPS)
            reach = 0.06 + mr * 1.32 + 0.08 * burst_u
            z_cur = imp.z + vz * reach - 0.14 * burst_u * burst_u
            ob.location = Vector((min(C.WALL_X - 0.055, imp.x + vx * reach), imp.y + vy * reach, max(0.06, z_cur)))
            gnd_fade = C.smoothstep(0.14, 0.34, z_cur)
            evap_fade = 1.0 - C.smoothstep(1060.0, 1200.0, float(f))
            sc = max(0.001, gnd_fade * evap_fade)
            ob.scale = (sc, sc, sc)
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("scale", frame=f)
        out_objs.append(ob)

    # Shimmering suspended gasoline micro-droplets localized 0.05..0.88m off wet impact wall (hides cleanly at f=1358!)
    bm_aero = bmesh.new()
    for ai in range(300):
        ax, ay, az = rng.uniform(-0.88, -0.05), rng.uniform(-0.68, 0.68), rng.uniform(-0.46, 0.58)
        if math.hypot(ax + 0.44, ay * 0.92, az * 0.95) > 0.68: continue
        r_a = rng.uniform(0.0014, 0.0029)
        bmesh.ops.create_icosphere(bm_aero, subdivisions=1, radius=r_a, matrix=Matrix.Translation((ax, ay, az)))
    aero = HMF._finish_mesh(col, "VFX_Aerosol_Suspended_Spray", bm_aero, mats["fuel_mist_droplet"], smooth=True)
    aero.location = imp
    f_aero0, f_aero1 = 980, C.EV["wick_vapor_touch"] + 14  # f=1356: fully consumed BEFORE f=1368!
    SA.keyframe_visibility(aero, ((f_aero0, f_aero1),), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set(list(range(f_aero0, f_aero1 + 1, 16)) + [1215, C.EV["wick_vapor_touch"], f_aero1])):
        vr = max(0.32, C.shatter_and_vapor_cloud_state(float(f))["vapor_r_m"])
        sc = 0.52 + 0.44 * vr
        aero.scale = (sc, sc, sc)
        aero.location = Vector((C.WALL_X - 0.04, 0.0, imp.z + 0.04 * vr))
        aero.keyframe_insert("scale", frame=f); aero.keyframe_insert("location", frame=f)
    out_objs.append(aero)
    return out_objs


def _build_tumbling_wick(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """Limp matte damp burlap rag + billowing curved AgX amber-orange flame tail + 24 crisp sparks (hides f=1356!)."""
    f_hit, f_ign = C.EV["glass_shatter"], C.EV["fireball_ignite"]
    f_rag_end = C.EV["wick_vapor_touch"] + 14  # f=1356: fully engulfed & hidden BEFORE frame 1368!
    t_root = bpy.data.objects.new("VFX_Tumbling_Wick_Root", None)
    t_root.empty_display_type, t_root.empty_display_size = "PLAIN_AXES", 0.05
    col.objects.link(t_root)

    t_mat = mats["tumbling_burlap_rag"]
    MM.bind_material_coord_object(t_mat, t_root, "Wick_Coord")
    t_wick = HMB.build_cotton_wick_mesh(col, "VFX_Tumbling_Wick", t_mat, parent=t_root, curved_tumble=True)
    SA.keyframe_visibility(t_wick, ((f_hit, f_rag_end),), total_frames=C.TOTAL_FRAMES)

    flame_root = local_roots["wick"]
    tf_mat = mats["tumbling_wick_flame"]
    t_flame = HMB.build_wick_flame_mesh(col, "VFX_Wick_Flame_Tumbling", tf_mat, parent=flame_root, tumbling=True)
    t_soot = HMB._build_wick_soot_curl(col, "VFX_Wick_Soot_Tumbling", mats["wick_soot_curl"], parent=flame_root)
    SA.keyframe_visibility(t_flame, ((f_hit, f_rag_end),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(t_soot, ((f_hit, f_rag_end),), total_frames=C.TOTAL_FRAMES)

    wick_light = lights.get("wick_practical")
    kb_tw = t_wick.data.shape_keys.key_blocks if (t_wick.data.shape_keys is not None) else {}
    kb_tf = t_flame.data.shape_keys.key_blocks if (t_flame.data.shape_keys is not None) else {}
    kfs = sorted(set(list(range(f_hit, f_rag_end + 1, 4)) + [f_hit, 960, 1080, 1180, 1215, 1250, C.EV["bgm_silence_start"], C.EV["bgm_resume"], C.EV["wick_vapor_touch"], f_rag_end, f_rag_end + 2]))
    for f in kfs:
        tw = C.tumbling_wick_state(float(f))
        tw_n = C.tumbling_wick_state(float(min(f_rag_end, f + 2)))
        t_s = f / float(C.FPS)
        pos, rot, g = Vector(tw["pos"]), math.radians(tw["rot_deg"]), tw["flame_gain"]
        vel = Vector(tw_n["pos"]) - pos
        b2c = C.smoothstep(1080.0, 1180.0, float(f))
        t_root.location = pos
        t_root.rotation_euler = Euler((0.20 * math.sin(t_s * 5.0) + 0.34 * b2c, rot + math.radians(66.0) * b2c, 0.24 * math.cos(t_s * 4.2) - 0.32 * b2c), "XYZ")
        t_root.keyframe_insert("location", frame=f)
        t_root.keyframe_insert("rotation_euler", frame=f)
        if "B2C_Drape" in kb_tw:
            kb_tw["B2C_Drape"].value = b2c
            kb_tw["B2C_Drape"].keyframe_insert("value", frame=f)

        tip_off = t_root.rotation_euler.to_matrix() @ Vector((-0.014, 0.0, 0.086))
        tip_pos = pos + tip_off
        boost = C.smoothstep(1060.0, 1215.0, float(f))
        drag_dir = (-vel.normalized() * 0.45) if vel.length > 1e-4 else Vector((-0.36, 0.0, 0.16))
        # Keep f<=1080 (0960) 100% bit-identical; on Beat-2C lift flame into splayed buoyant upward-left tongues clear of tripod light!
        s_orig = (Vector((C.lerp(-0.24, -0.56, boost), -0.06 * boost, C.lerp(0.95, 0.80, boost))) + 0.35 * drag_dir).normalized()
        stream_dir = s_orig.lerp(Vector((-0.36, -0.04, 0.93)).normalized(), b2c).normalized()
        flame_root.location = tip_pos
        flame_root.rotation_euler = stream_dir.to_track_quat("Z", "Y").to_euler()
        sc_xy = C.lerp(C.lerp(0.84, 1.18, boost), 0.94, b2c)
        sc_z = C.lerp(C.lerp(0.88, 1.32, boost), 1.08, b2c)
        flame_root.scale = (sc_xy, sc_xy, sc_z)
        for prop in ("location", "rotation_euler", "scale"):
            flame_root.keyframe_insert(prop, frame=f)
        if "Flicker_A" in kb_tf:
            kb_tf["Flicker_A"].value = 0.85 * math.sin(t_s * 6.8 + 0.5)
            kb_tf["Flicker_B"].value = 0.78 * math.cos(t_s * 9.4 + 1.1)
            kb_tf["Flicker_C"].value = 0.65 * math.sin(t_s * 12.2)
            kb_tf["Wind_Sweep"].value = C.lerp(C.lerp(0.28, 0.68, boost), 0.16, b2c)
            if "B2C_Fork" in kb_tf:
                kb_tf["B2C_Fork"].value = b2c
            for sk_nm in ("Flicker_A", "Flicker_B", "Flicker_C", "Wind_Sweep", "B2C_Fork"):
                if sk_nm in kb_tf:
                    kb_tf[sk_nm].keyframe_insert("value", frame=f)
        _set_val(tf_mat, "Flame_Phase", t_s * 3.1, frame=f)
        _set_val(mats["wick_soot_curl"], "Flame_Phase", t_s * 2.1, frame=f)
        _set_val(tf_mat, "Flame_Gain", C.lerp(C.lerp(0.92, 1.08, boost), 0.88, b2c), frame=f)
        _set_val(tf_mat, "B2C_Blend", b2c, frame=f)
        _set_val(t_mat, "B2C_Char_Boost", b2c, frame=f)
        if wick_light is not None:
            fade = 1.0 - C.smoothstep(float(C.EV["wick_vapor_touch"] + 2), float(f_rag_end), float(f))
            wick_light.location = Vector((tip_pos.x - 0.05 * b2c, tip_pos.y - 0.16, tip_pos.z + 0.08 + 0.06 * b2c))
            wick_light.keyframe_insert("location", frame=f)
            wick_light.data.energy = (C.lerp(16.5, 9.5, b2c) * g) * fade
            wick_light.data.keyframe_insert("energy", frame=f)

    # 38 crisp glowing amber-orange embers/sparks (Em 34) in a rich curved wake trailing behind the tumbling flame tail!
    rng_s = random.Random(211215)
    sp_mesh = bpy.data.meshes.new("Mesh_Tumble_Wick_Spark")
    sp_mesh.materials.append(mats["tumble_ember_spark"])
    bms = bmesh.new()
    bmesh.ops.create_icosphere(bms, subdivisions=1, radius=0.0028, matrix=Matrix.Diagonal((4.0, 0.85, 0.85, 1.0)))
    for fc in bms.faces: fc.smooth = True
    bms.to_mesh(sp_mesh); bms.free()
    f_sp0, f_sp1 = 910, C.EV["wick_vapor_touch"] + 16  # f=1358: hides cleanly 10 frames BEFORE locked 1368!
    kfs_sp = sorted(set(list(range(f_sp0, f_sp1 + 1, 8)) + [960, 1215, C.EV["wick_vapor_touch"], f_sp1]))
    t_sparks = []
    for si in range(38):
        so = bpy.data.objects.new(f"VFX_Wick_Tumble_Spark_{si:02d}", sp_mesh)
        col.objects.link(so)
        SA.keyframe_visibility(so, ((f_sp0, f_sp1),), total_frames=C.TOTAL_FRAMES)
        # 30 embers stream backward-upward in a curved swirling wake behind the flame tail (-X/+Z); 8 flick toward vapor (+X)
        is_wake = (si < 30)
        dx = rng_s.uniform(-0.74, -0.05) if is_wake else rng_s.uniform(0.06, 0.44)
        dy = rng_s.uniform(-0.18, 0.22)
        dz = rng_s.uniform(0.08, 0.62) if is_wake else rng_s.uniform(-0.12, 0.34)
        swirl = rng_s.uniform(-0.12, 0.12)
        ph, per = rng_s.uniform(0.0, 1.0), rng_s.uniform(34.0, 62.0)
        sc0 = rng_s.uniform(0.85, 1.55)
        for f in kfs_sp:
            u = ((float(f - f_sp0) / per) + ph) % 1.0
            wp = Vector(C.tumbling_wick_state(float(f))["pos"])
            arc_x = dx * (u ** 0.88) + swirl * math.sin(u * 5.2 + si)
            arc_y = dy * u + 0.04 * math.cos(u * 4.6 - si)
            arc_z = 0.06 + dz * (u ** 0.92) - 0.14 * u * u
            pos = Vector((min(C.WALL_X - 0.10, wp.x + arc_x), wp.y + arc_y, max(0.24, wp.z + arc_z)))
            vel = Vector((dx * 0.9, dy, dz * 0.9 - 0.28 * u))
            so.location = pos
            so.rotation_euler = (vel.normalized() if vel.length > 1e-4 else Vector((-1.0, 0.0, 0.3))).to_track_quat("X", "Z").to_euler()
            sc = max(0.02, sc0 * (max(0.0, math.sin(math.pi * C.clamp(u, 0.04, 0.96))) ** 0.65))
            so.scale = (sc, sc, sc)
            for pr in ("location", "rotation_euler", "scale"): so.keyframe_insert(pr, frame=f)
        t_sparks.append(so)
    return {"root": t_root, "wick": t_wick, "flame": t_flame, "soot": t_soot, "sparks": t_sparks}


def build_molotov_shatter_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """Assemble 96 curved glass shards, splash sheets/ligaments + 288 constant-radius droplets, tumbling rag & fire VFX."""
    fire = HMF.build_molotov_fire_vfx(col, mats, local_roots, lights)
    return {
        "shards": _build_glass_shards(col, mats),
        "mist_clusters": _build_fuel_mist_droplets(col, mats),
        "tumbling_wick": _build_tumbling_wick(col, mats, local_roots, lights),
        "fireball_vfx": fire["fireball_vfx"],
        "wall_vfx": fire["wall_vfx"],
        "flash_front": fire["flash_front"],
        "vapor_cloud": fire["vapor_cloud"],
    }
