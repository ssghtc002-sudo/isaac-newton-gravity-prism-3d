"""hero_eod_blast_vfx.py — Wired IED, Multi-Shell Feathered AgX Fireball, 3D Ragged Shrapnel Chunks & Embers (<= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def set_mat(obj: Any, mat: Any) -> None:
    if obj.type != "MESH" or obj.data is None or mat is None:
        return
    if obj.data.materials:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)


def mesh_from_bm(
    col: Any, name: str, bm: Any, mats_list: list[Any], parent: Any = None,
    loc: VEC3 = (0.0, 0.0, 0.0), rot_deg: VEC3 = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True,
) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.visible_shadow = shadow
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def import_glb_meshes(
    col: Any, filename: str, root_name: str, parent: Any, loc: VEC3, rot_deg: VEC3,
    scale: VEC3 | float = 1.0, ground_z0: bool = True,
) -> tuple[Any, list[Any]]:
    root = cc0.import_3d_asset(ASSETS_DIR / filename, root_name=root_name, collection=col, ground_z0=ground_z0)
    root.parent = parent
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    root.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    meshes, stack = [], [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH":
            meshes.append(cur)
    return root, meshes


def make_jagged_shrapnel(col: Any, name: str, scale_xyz: VEC3, mats: dict[str, Any], seed: int) -> Any:
    """Razor-sharp thin jagged dark gunmetal steel splinter with sheared molten-amber bevel edges only."""
    bm = bmesh.new()
    sx, sy, sz = scale_xyz
    n_pts = 12
    front_v, back_v = [], []
    thick = max(sy * 0.92, 0.0028)
    for k in range(n_pts):
        a = 2.0 * math.pi * k / float(n_pts)
        # Sharp acute needle-like sawtooth fracture spikes along torn ordnance splinter
        spike = 1.38 if (k % 3 == 0) else (0.52 + 0.34 * abs(math.sin(a * 2.5 + seed * 1.3)))
        if math.cos(a) < -0.55:
            spike += 0.42
        rx = 0.54 * sx * math.cos(a) * spike
        rz = 0.46 * sz * math.sin(a) * (0.62 + 0.44 * abs(math.cos(a * 3.0 - seed)))
        camber = 0.22 * thick * ((rz / max(1e-4, sz * 0.5)) ** 2)
        t_loc = thick * (0.28 if rx < -0.22 * sx else (0.64 + 0.28 * math.sin(k * 2.1 + seed)))
        front_v.append(bm.verts.new((rx, camber + 0.5 * t_loc, rz)))
        back_v.append(bm.verts.new((rx * 0.96, camber - 0.5 * t_loc, rz * 0.96)))
    cf = bm.verts.new((0.05 * sx, 0.50 * thick, 0.0))
    cb = bm.verts.new((0.05 * sx, -0.46 * thick, 0.0))
    for k in range(n_pts):
        nk = (k + 1) % n_pts
        f1 = bm.faces.new((cf, front_v[k], front_v[nk])); f1.material_index = 0
        f2 = bm.faces.new((cb, back_v[nk], back_v[k])); f2.material_index = 0
        fe = bm.faces.new((front_v[k], back_v[k], back_v[nk], front_v[nk]))
        fe.material_index = 1 if (front_v[k].co.x < 0.08 * sx or (k + seed) % 4 == 0) else 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return mesh_from_bm(col, name, bm, [mats["shrapnel_steel"], mats["shrapnel_hot"]], smooth=False)


def build_spark_burst(
    col: Any, prefix: str, origin: VEC3, f_hit: int, mats: dict[str, Any],
    el_range: tuple[float, float], az_range: tuple[float, float], dur_boost: int = 0, flash_hold: int = 8, flash_scale: float = 1.0,
) -> list[Any]:
    """Tight directional needle-thin blazing ricochet sparks originating strictly at exact ceramic/visor impact point."""
    sparks, (el_lo, el_hi), (az_lo, az_hi) = [], el_range, az_range
    for i in range(52):
        bm, is_micro = bmesh.new(), i >= 34
        length = (0.016 + ((i * 5) % 6) * 0.005) if is_micro else (0.038 + ((i * 7) % 11) * 0.016)
        rad1 = (0.00055 + ((i * 3) % 4) * 0.00020) if is_micro else (0.00068 + ((i * 5) % 5) * 0.00022)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad1, radius2=rad1 * 0.10, depth=length, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        sp = mesh_from_bm(col, f"{prefix}_{i:02d}", bm, [mats["spark_amber"]], shadow=False)
        az, el = math.radians(C.lerp(az_lo, az_hi, ((i * 17) % 37) / 36.0)), math.radians(C.lerp(el_lo, el_hi, ((i * 11) % 23) / 22.0))
        vdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        rot, spd = vdir.to_track_quat("X", "Z").to_euler("XYZ"), (0.06 + (i % 5) * 0.028) if is_micro else (0.38 + (i % 6) * 0.15)
        dur = (14 + dur_boost + (i % 4) * 3) if is_micro else (22 + dur_boost + (i % 5) * 5)
        for dt in (0, 2, 7, 15, dur):
            f, u = f_hit + dt, min(1.0, dt / float(dur))
            sp.location = Vector(origin) + vdir * (spd * (u ** 0.72)) + Vector((0.0, 0.0, (-0.07 if is_micro else -0.24) * u * u))
            sp.rotation_euler = rot
            sc = max(0.04, 1.0 - 0.84 * u)
            sp.scale = (sc * (1.40 if is_micro else 1.85), sc, sc)
            for prop in ("location", "rotation_euler", "scale"):
                sp.keyframe_insert(prop, frame=f)
        SA.keyframe_visibility(sp, [(f_hit, f_hit + dur)], total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)

    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(bm_fl, subdivisions=2, radius=0.011 * flash_scale)
    fl = mesh_from_bm(col, f"{prefix}_MicroFlash", bm_fl, [mats["spark_microflash"]], loc=origin, rot_deg=(0.0, -20.0, -28.0), shadow=False)
    for dt, sc in ((0, 0.50), (2, 1.15), (max(4, flash_hold - 4), 0.78), (flash_hold, 0.10)):
        fl.scale = (sc * 1.45, sc * 0.76, sc * 0.76)
        fl.keyframe_insert("scale", frame=f_hit + dt)
    SA.keyframe_visibility(fl, [(f_hit, f_hit + flash_hold)], total_frames=C.TOTAL_FRAMES)
    sparks.append(fl)
    return sparks


def _build_billowing_cloud_bm(
    lobes: tuple[tuple[float, float, float, float], ...], subdiv: int = 4,
    hero_subdiv: int | None = None, sink_floor_z: float | None = None,
) -> Any:
    """Multi-lobe organic billowing combustion/smoke cloud (`subdiv=5` hero lobes, smoothly grounded below Z=0)."""
    bm = bmesh.new()
    for idx, (lx, ly, lz, rad) in enumerate(lobes):
        sd = hero_subdiv if (hero_subdiv is not None and idx < 3) else subdiv
        ret = bmesh.ops.create_icosphere(bm, subdivisions=sd, radius=rad)
        for v in ret["verts"]:
            p = v.co
            wx = p.x + 0.24 * math.sin(p.y * 2.4 + lz * 2.8 + idx) + 0.11 * math.cos(p.z * 3.8 - lx * 2.2)
            wy = p.y + 0.24 * math.cos(p.z * 2.6 - lx * 3.1 - idx) + 0.11 * math.sin(p.x * 3.6 + ly * 2.5)
            wz = p.z + 0.24 * math.sin(p.x * 2.2 + ly * 2.9 + idx * 0.7)
            disp = 1.0 + 0.24 * math.sin(wx * 3.1 + wy * 2.6) * math.cos(wz * 3.2 - wx * 1.5) + 0.13 * math.cos(wy * 5.8 - wz * 4.8 + wx * 2.8) + 0.06 * math.sin(wx * 10.5 - wy * 9.4 + wz * 8.6)
            z_val = lz + p.z * disp
            if sink_floor_z is not None and z_val < sink_floor_z:
                z_val = sink_floor_z - 0.12 * math.tanh((sink_floor_z - z_val) / 0.25)
            v.co = Vector((lx + p.x * disp, ly + p.y * disp, z_val))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_ground_rollout_bm(u_segs: int = 72, v_rings: int = 14) -> Any:
    """Billowing ground-hugging soot & ember roll-out skirt curving softly into concrete pad Z=0."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for iv in range(v_rings):
        t = iv / float(v_rings - 1)
        r_base = 2.02 - 1.24 * (t ** 0.76) + 0.30 * math.sin(math.pi * t)
        z_base = -0.05 + 0.94 * (t ** 1.18)
        row: list[Any] = []
        for iu in range(u_segs):
            a = 2.0 * math.pi * iu / u_segs
            ruffle = 1.0 + 0.14 * math.sin(a * 5.0 + t * 4.4) + 0.08 * math.cos(a * 11.0 - t * 6.8)
            z_jit = 0.11 * math.sin(a * 7.0 + t * 5.5) * math.sin(math.pi * t)
            r = r_base * ruffle
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z_base + z_jit)))
        rings.append(row)
    for iv in range(v_rings - 1):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((rings[iv][iu], rings[iv][niu], rings[iv + 1][niu], rings[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_blast_ember_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """68 high-speed burning embers & glowing sparks whipping past the crouching EOD specialist (f=295..510)."""
    f0, embers, origin = C.EV["blast_detonation"], [], Vector((C.BOMB_POS[0], C.BOMB_POS[1], 0.96))
    for i in range(68):
        bm, is_chunk = bmesh.new(), (i % 5 == 0)
        if is_chunk:
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.015 + (i % 5) * 0.0045, matrix=Matrix.Diagonal((1.65, 0.80, 0.60, 1.0)))
            mat_use = mats["shrapnel_hot"]
        else:
            rad = 0.0042 + (i % 4) * 0.0016
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.12, depth=0.13 + ((i * 7) % 11) * 0.022, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
            mat_use = mats["spark_amber"]
        em = mesh_from_bm(col, f"VFX_Blast_Ember_{i:02d}", bm, [mat_use], shadow=False)
        az = math.radians((180.0 + ((i * 19) % 56) - 28.0) if i < 42 else (125.0 + ((i * 37) % 130) - 65.0))
        el = math.radians((-4.0 + ((i * 13) % 30)) if i < 42 else (10.0 + ((i * 23) % 48)))
        spd = (5.2 + (i % 7) * 0.72) if i < 42 else (3.2 + (i % 6) * 0.65)
        vdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        rot, dur, stagger = vdir.to_track_quat("X", "Z").to_euler("XYZ"), 112 + (i % 6) * 18, (i % 6) * 2
        for dt in (0, 14, 42, 78, dur):
            f, u = min(510, f0 + stagger + dt), min(1.0, dt / float(dur))
            pos = origin + vdir * (spd * (u ** 0.78)) + Vector((0.0, 0.0, -1.08 * u * u))
            pos.z = max(0.06, pos.z)
            # Clear tech calf/torso silhouette in 0372 so NO spark bisects legs or torso!
            if -0.55 < pos.x < 0.65 and abs(pos.y) < 0.44 and pos.z < 1.72:
                pos.y = 0.56 if pos.y >= 0.0 else -0.58
                pos.z = max(pos.z, 0.42 if pos.z < 0.60 else pos.z + 0.18)
            em.location, em.rotation_euler = pos, Euler((rot.x + u * 2.8 * is_chunk, rot.y + u * 2.0 * is_chunk, rot.z), "XYZ")
            sc = max(0.16, 1.0 - 0.65 * u)
            em.scale = (sc * (1.70 if not is_chunk else 1.0), sc, sc)
            for prop in ("location", "rotation_euler", "scale"):
                em.keyframe_insert(prop, frame=f)
        SA.keyframe_visibility(em, [(f0 + stagger, min(510, f0 + stagger + dur))], total_frames=C.TOTAL_FRAMES)
        embers.append(em)
    return embers


def build_explosive_and_blast_vfx(col: Any, suit_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Authentic M112 C4 IED + LOCKED multi-shell feathered AgX fireball + calf-safe sparks + jagged hot shrapnel."""
    import hero_eod_gear_parts as GP

    _ = suit_root
    bomb_objs, led_obj = GP.build_m112_c4_ied_assembly(col, mats)

    # LOCKED multi-shell feathered AgX detonation (PRESERVE frame_0372 fireball & spark win!)
    core_lobes = ((0.00, 0.00, 0.24, 0.86), (-0.42, -0.18, 0.30, 0.62), (0.38, 0.18, 0.28, 0.58), (0.04, -0.06, 0.72, 0.62))
    firecore = mesh_from_bm(col, "VFX_Blast_FireCore", _build_billowing_cloud_bm(core_lobes, subdiv=4, sink_floor_z=-0.22), [mats["blast_firecore"]], loc=(C.BOMB_POS[0], 0.0, 0.54), shadow=False)

    fb_lobes = (
        (0.00,  0.00, 0.28, 0.98), (-0.52, -0.22, 0.34, 0.72), (0.46,  0.24, 0.30, 0.68),
        (-0.28, 0.38, 0.62, 0.64), (0.32, -0.36, 0.54, 0.62), (0.02, -0.06, 0.88, 0.74),
        (-0.74, -0.10, -0.14, 0.66), (0.58, -0.26, -0.18, 0.62), (-0.36, -0.52, -0.16, 0.60),
        (0.10,  0.54, -0.16, 0.58), (-0.54, -0.32, 0.68, 0.54), (0.48,  0.12, 0.76, 0.56),
    )
    fireball = mesh_from_bm(col, "VFX_Blast_Fireball", _build_billowing_cloud_bm(fb_lobes, subdiv=4, hero_subdiv=5, sink_floor_z=-0.28), [mats["blast_fireball"]], loc=(C.BOMB_POS[0], 0.0, 0.58), shadow=False)
    rollout = mesh_from_bm(col, "VFX_Blast_Ground_Rollout", _build_ground_rollout_bm(72, 14), [mats["blast_rollout"]], loc=(C.BOMB_POS[0], 0.0, 0.0), shadow=False)

    sm_lobes = (
        (0.00,  0.00, 0.98, 0.90), (-0.56,  0.24, 0.84, 0.72), (0.52, -0.22, 0.90, 0.70),
        (-0.24, -0.40, 1.34, 0.80), (0.28,  0.36, 1.42, 0.76), (0.00,  0.04, 1.80, 0.86),
        (-0.44, -0.14, 1.64, 0.66), (0.40,  0.20, 1.68, 0.64),
    )
    smoke = mesh_from_bm(col, "VFX_Blast_Smoke_Plume", _build_billowing_cloud_bm(sm_lobes, subdiv=4, sink_floor_z=0.04), [mats["blast_smoke_plume"]], loc=(C.BOMB_POS[0], 0.0, 0.95), shadow=False)
    dust = mesh_from_bm(col, "VFX_Blast_Dust_Plume", _build_ground_rollout_bm(68, 12), [mats["blast_dust_plume"]], loc=(C.BOMB_POS[0], 0.0, 0.0), shadow=False)
    dust_outer = mesh_from_bm(col, "VFX_Blast_Dust_Outer", _build_ground_rollout_bm(64, 10), [mats["blast_dust_plume"]], loc=(C.BOMB_POS[0], 0.0, 0.0), shadow=False)
    bm_ps = bmesh.new()
    bmesh.ops.create_circle(bm_ps, cap_ends=True, segments=48, radius=4.3)
    pad_scorch = mesh_from_bm(col, "VFX_Pad_Blast_Scorch", bm_ps, [mats["pad_scorch"]], loc=(C.BOMB_POS[0], 0.0, 0.005), shadow=False)
    SA.keyframe_visibility(pad_scorch, [(C.EV["blast_detonation"] + 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    blast_embers = _build_blast_ember_debris(col, mats)

    ld = bpy.data.lights.new("Light_EOD_Blast_Flash", type="AREA")
    ld.shape, ld.size, ld.color, ld.energy = "RECTANGLE", 2.8, (1.0, 0.36, 0.03), 0.0
    for attr, val in (("size_y", 1.6), ("spread", math.radians(118.0)), ("specular_factor", 1.05)):
        if hasattr(ld, attr):
            setattr(ld, attr, val)
    blast_light = bpy.data.objects.new("Light_EOD_Blast_Flash", ld)
    blast_light.location = Vector((2.55, -1.05, 1.48))
    blast_light.rotation_euler = (Vector((-0.10, 0.0, 1.38)) - blast_light.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(blast_light, "visible_camera"):
        blast_light.visible_camera = False
    col.objects.link(blast_light)

    for obj, f_s in ((firecore, C.EV["blast_detonation"]), (fireball, C.EV["blast_detonation"]), (rollout, C.EV["blast_detonation"]), (smoke, C.EV["blast_detonation"] + 3), (dust, C.EV["blast_detonation"] + 1), (dust_outer, C.EV["blast_detonation"] + 2)):
        SA.keyframe_visibility(obj, [(f_s, 510)], total_frames=C.TOTAL_FRAMES)

    shard_dims = (
        (0.056, 0.0072, 0.030), (0.036, 0.0056, 0.020), (0.034, 0.0054, 0.019),
        (0.030, 0.0050, 0.017), (0.028, 0.0048, 0.016),
    )
    kev_shards = [make_jagged_shrapnel(col, f"Shard_Kevlar_{i}", dim, mats, i + 1) for i, dim in enumerate(shard_dims)]
    vis_shard = make_jagged_shrapnel(col, "Shard_Visor_Ricochet", (0.068, 0.0055, 0.028), mats, 11)
    ch_shard = make_jagged_shrapnel(col, "Shard_Chest_Ricochet", (0.076, 0.0060, 0.032), mats, 17)
    sparks_v = build_spark_burst(col, "Spark_Visor", C.TECH_VISOR_POS, C.EV["visor_shard_ricochet"], mats, el_range=(8.0, 48.0), az_range=(-72.0, 12.0))
    sparks_c = build_spark_burst(col, "Spark_Chest", C.TECH_CHEST_HIT_POS, C.EV["chest_plate_deflect"], mats, el_range=(-28.0, 18.0), az_range=(-78.0, -6.0), dur_boost=12, flash_hold=6, flash_scale=0.65)
    for sh in kev_shards:
        SA.keyframe_visibility(sh, [(515, 734)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(vis_shard, [(C.EV["visor_shard_ricochet"] - 36, C.EV["visor_shard_ricochet"] + 58)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(ch_shard, [(C.EV["chest_plate_deflect"] - 44, C.EV["chest_plate_deflect"] + 64)], total_frames=C.TOTAL_FRAMES)
    return {
        "bomb_objs": bomb_objs, "armed_led": led_obj, "firecore": firecore, "fireball": fireball, "rollout": rollout,
        "smoke": smoke, "dust": dust, "dust_outer": dust_outer, "pad_scorch": pad_scorch, "blast_embers": blast_embers,
        "blast_light": blast_light, "kev_shards": kev_shards, "vis_shard": vis_shard, "ch_shard": ch_shard, "sparks": sparks_v + sparks_c,
    }
