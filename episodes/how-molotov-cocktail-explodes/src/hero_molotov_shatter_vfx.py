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
    mesh.materials.append(mats["bottle_glass"]); mesh.materials.append(mats["glass_shard_edge"])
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
    mesh.materials.append(mats["bottle_glass"])      # slot 0: curved outer/inner emerald glass face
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


def _build_liquid_sheets_and_ligaments(col: Any, mats: dict[str, Any], rng: random.Random) -> list[Any]:
    """Thin undulating translucent gasoline splash sheets + beaded droplet spray arcs (ZERO opaque spaghetti!)."""
    f_hit, f_ign, imp = C.EV["glass_shatter"], C.EV["fireball_ignite"], Vector(C.WALL_IMPACT_POS)
    kfs = sorted(set(list(range(f_hit, f_ign + 1, 12)) + [f_hit, 900, 960, C.EV["vapor_cloud_bloom"], f_ign]))
    bm_sheets, bm_spray = bmesh.new(), bmesh.new()

    # 16 separate broken thin undulating translucent liquid fan sheets peeling off concrete wall
    for si in range(16):
        a_ctr = (2.0 * math.pi * si / 16.0) + rng.uniform(-0.10, 0.10)
        a_span = rng.uniform(0.16, 0.30)
        r_max, x_curl = rng.uniform(0.24, 0.48), rng.uniform(0.11, 0.24)
        ph, n_u, n_v = rng.uniform(0.0, 6.28), 8, 6
        grid = []
        for ui in range(n_u):
            u = ui / (n_u - 1)
            row = []
            for vi in range(n_v):
                v = vi / (n_v - 1)
                a = a_ctr + (v - 0.5) * a_span * (0.75 + 0.55 * u)
                edge_j = 0.72 + 0.28 * math.sin(v * math.pi) + 0.14 * math.sin(v * 9.0 + ph) * u
                rad = C.lerp(0.045, r_max, u ** 0.85) * edge_j
                px = -0.016 - x_curl * (u ** 1.38) + 0.012 * math.sin(u * 6.5 + v * 4.0 + ph) * u
                row.append(bm_sheets.verts.new((px, rad * math.cos(a), rad * math.sin(a))))
            grid.append(row)
        for ui in range(n_u - 1):
            for vi in range(n_v - 1):
                bm_sheets.faces.new((grid[ui][vi], grid[ui][vi + 1], grid[ui + 1][vi + 1], grid[ui + 1][vi]))

    # 28 fine beaded radial droplet spray streaks (detached glistening beads, ZERO thick spaghetti ribbons!)
    for li in range(28):
        az = (2.0 * math.pi * li / 28.0) + rng.uniform(-0.12, 0.12)
        reach, x_pull, ph = rng.uniform(0.26, 0.64), rng.uniform(0.12, 0.34), rng.uniform(0.0, 6.28)
        for k in range(9):
            u = (k + 0.5) / 9.0
            r_cur = 0.10 + reach * u + rng.uniform(-0.018, 0.018)
            ang = az + 0.12 * math.sin(u * 4.5 + ph) * u
            px = -0.024 - x_pull * (u ** 1.35) + rng.uniform(-0.012, 0.012)
            rad = rng.uniform(0.0014, 0.0034) * (1.25 - 0.55 * u)
            bmesh.ops.create_icosphere(
                bm_spray, subdivisions=1, radius=rad,
                matrix=Matrix.Translation((px, r_cur * math.cos(ang), r_cur * math.sin(ang))) @ Matrix.Diagonal((1.6, 0.85, 0.85, 1.0)),
            )

    objs = []
    for nm, bm, s_peak in (("VFX_Fuel_Splash_Core", bm_sheets, 1.02), ("VFX_Fuel_Ligaments", bm_spray, 1.15)):
        ob = HMF._finish_mesh(col, nm, bm, mats["fuel_mist_droplet"])
        ob.location = imp
        if nm == "VFX_Fuel_Splash_Core":
            sol = ob.modifiers.new("Sheet_Thin_Film", "SOLIDIFY"); sol.thickness = 0.0014
        SA.keyframe_visibility(ob, ((f_hit, C.EV["vapor_cloud_bloom"] + 45),), total_frames=C.TOTAL_FRAMES)
        for f in kfs:
            if f > C.EV["vapor_cloud_bloom"] + 45: continue
            mr = C.shatter_and_vapor_cloud_state(float(f))["mist_r_m"]
            evap = 1.0 - 0.76 * C.smoothstep(float(C.EV["mist_atomize"] + 24), float(C.EV["vapor_cloud_bloom"] + 40), float(f))
            sc = max(0.10, (0.34 + mr * s_peak) * evap)
            ob.scale = (sc, sc, sc); ob.keyframe_insert("scale", frame=f)
        objs.append(ob)
    return objs


def _build_fuel_mist_droplets(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Thin undulating translucent liquid sheets + 672 fine glistening 0.9-2.6mm micro-droplets + backlit mist veil."""
    rng = random.Random(210953)
    out_objs = _build_liquid_sheets_and_ligaments(col, mats, rng)
    f_hit, f_ign, imp = C.EV["glass_shatter"], C.EV["fireball_ignite"], Vector(C.WALL_IMPACT_POS)
    kfs = sorted(set(list(range(f_hit, f_ign + 11, 12)) + [f_hit, 960, C.EV["vapor_cloud_bloom"], C.EV["wick_vapor_touch"], f_ign + 10]))

    # 48 radial mini-clusters * 14 droplets = 672 fine glistening translucent micro-droplets (location-only!)
    for ci in range(48):
        bm = bmesh.new()
        for _ in range(14):
            off = Vector((rng.uniform(-0.048, 0.048), rng.uniform(-0.056, 0.056), rng.uniform(-0.056, 0.056)))
            rad = rng.uniform(0.0009, 0.0026)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Translation(off) @ Matrix.Diagonal((1.38, 0.92, 0.92, 1.0)))
        ob = HMF._finish_mesh(col, f"VFX_Fuel_Droplets_{ci:02d}", bm, mats["fuel_mist_droplet"])
        SA.keyframe_visibility(ob, ((f_hit, f_ign + 10),), total_frames=C.TOTAL_FRAMES)

        az, el, spd = rng.uniform(-1.38, 1.38), rng.uniform(-0.68, 0.72), rng.uniform(0.30, 1.32)
        vx, vy, vz = -abs(math.cos(el) * math.cos(az)) * spd - 0.10, math.cos(el) * math.sin(az) * spd * 0.95, math.sin(el) * spd * 0.92
        for f in kfs:
            mr = C.shatter_and_vapor_cloud_state(float(f))["mist_r_m"]
            ob.location = Vector((
                min(C.WALL_X - 0.055, imp.x + vx * (0.06 + mr * 1.26)),
                imp.y + vy * (0.06 + mr * 1.26),
                max(0.055, imp.z + vz * (0.06 + mr * 1.26)),
            ))
            ob.keyframe_insert("location", frame=f)
        out_objs.append(ob)

    # Shimmering fine backlit aerosol mist spray veil cone (f=874..1280)
    bm_v = bmesh.new()
    for vi in range(6):
        HMF._add_cauliflower_lobe(bm_v, (-0.16 - 0.08 * vi, rng.uniform(-0.18, 0.18), rng.uniform(-0.16, 0.16)),
                                  (0.20, 0.34, 0.32), subdiv=2, amp=0.16, freq=3.2 + 0.3 * vi, seed=vi * 1.7)
    veil = HMF._finish_mesh(col, "VFX_Aerosol_Mist_Veil", bm_v, mats["vapor_cloud"])
    veil.location = imp
    SA.keyframe_visibility(veil, ((f_hit, C.EV["bgm_silence_start"]),), total_frames=C.TOTAL_FRAMES)
    for f in [k for k in kfs if k <= C.EV["bgm_silence_start"]]:
        mr = C.shatter_and_vapor_cloud_state(float(f))["mist_r_m"]
        sc = 0.25 + mr * 1.15
        veil.scale = (sc, sc, sc); veil.keyframe_insert("scale", frame=f)
    out_objs.append(veil)
    return out_objs


def _build_tumbling_wick(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """Curved fluttering tumbling rag with buoyant velocity-aligned flame & ember wake (|NDC X|<=0.78 on f=1215)."""
    f_hit, f_ign = C.EV["glass_shatter"], C.EV["fireball_ignite"]
    t_root = bpy.data.objects.new("VFX_Tumbling_Wick_Root", None)
    t_root.empty_display_type, t_root.empty_display_size = "PLAIN_AXES", 0.05
    col.objects.link(t_root)

    t_mat = mats["cotton_wick"].copy()
    t_mat.name = "Mat_Cotton_Wick_Tumbling"
    MM.bind_material_coord_object(t_mat, t_root, "Wick_Coord")
    t_wick = HMB.build_cotton_wick_mesh(col, "VFX_Tumbling_Wick", t_mat, parent=t_root, curved_tumble=True)
    SA.keyframe_visibility(t_wick, ((f_hit, f_ign + 14),), total_frames=C.TOTAL_FRAMES)

    flame_root = local_roots["wick"]
    t_flame = HMB.build_wick_flame_mesh(col, "VFX_Wick_Flame_Tumbling", mats["wick_flame"], parent=flame_root)
    t_soot = HMB._build_wick_soot_curl(col, "VFX_Wick_Soot_Tumbling", mats["wick_soot_curl"], parent=flame_root)
    SA.keyframe_visibility(t_flame, ((f_hit, f_ign + 12),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(t_soot, ((f_hit, f_ign + 12),), total_frames=C.TOTAL_FRAMES)

    wick_light = lights.get("wick_practical")
    kfs = sorted(set(list(range(f_hit, f_ign + 15, 4)) + [f_hit, 1215, 1250, C.EV["bgm_silence_start"], C.EV["bgm_resume"], C.EV["wick_vapor_touch"], f_ign, f_ign + 14]))
    for f in kfs:
        tw = C.tumbling_wick_state(float(f))
        tw_n = C.tumbling_wick_state(float(min(f_ign + 14, f + 2)))
        t_s = f / float(C.FPS)
        pos, rot, g = Vector(tw["pos"]), math.radians(tw["rot_deg"]), tw["flame_gain"]
        vel = Vector(tw_n["pos"]) - pos
        t_root.location = pos
        t_root.rotation_euler = Euler((0.18 * math.sin(t_s * 5.0), rot, 0.22 * math.cos(t_s * 4.2)), "XYZ")
        t_root.keyframe_insert("location", frame=f)
        t_root.keyframe_insert("rotation_euler", frame=f)

        # Anchor flame to burning rag tip & stream upward along blended buoyancy (+Z) + opposite flight drag (-vel)
        tip_off = t_root.rotation_euler.to_matrix() @ Vector((-0.014, 0.0, 0.072))
        tip_pos = pos + tip_off
        drag_dir = (-vel.normalized() * 0.42) if vel.length > 1e-4 else Vector((-0.25, 0.0, 0.0))
        stream_dir = (Vector((0.0, 0.0, 1.0)) + drag_dir).normalized()
        flame_root.location = tip_pos
        flame_root.rotation_euler = stream_dir.to_track_quat("Z", "Y").to_euler()
        flame_root.scale = (1.08 * g, 1.08 * g, 1.28 * g)
        for prop in ("location", "rotation_euler", "scale"):
            flame_root.keyframe_insert(prop, frame=f)
        _set_val(mats["wick_flame"], "Flame_Phase", t_s * 2.2, frame=f)
        _set_val(mats["wick_soot_curl"], "Flame_Phase", t_s * 1.9, frame=f)
        _set_val(mats["wick_flame"], "Flame_Gain", 1.12 * g, frame=f)
        if wick_light is not None:
            fade = 1.0 - C.smoothstep(float(f_ign), float(f_ign + 14), float(f))
            wick_light.location = Vector((tip_pos.x, -0.04, tip_pos.z + 0.05))
            wick_light.keyframe_insert("location", frame=f)
            wick_light.data.energy = (44.0 * g + 38.0 * C.smoothstep(float(C.EV["wick_vapor_touch"] - 8), float(f_ign), float(f))) * fade
            wick_light.data.keyframe_insert("energy", frame=f)
    return {"root": t_root, "wick": t_wick, "flame": t_flame, "soot": t_soot}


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
