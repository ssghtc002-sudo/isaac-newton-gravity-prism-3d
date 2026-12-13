"""hero_eod_blast_vfx.py — Ordnance + Red LED, Grounded Subdiv=5 AgX Fireball Rollout, Sharp Blued Splinters & Tight Sparks (<= 348 lines)."""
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
    """Razor-sharp torn dark blued-steel splinter (2.2-3.5mm jagged blade, molten bevel strictly on <8% leading tip)."""
    bm = bmesh.new()
    sx, sy, sz = scale_xyz
    profile = (
        (-0.68, -0.04), (-0.34, -0.26), (-0.08, -0.44), (0.28, -0.18),
        (0.62, -0.06), (0.36, 0.24), (0.04, 0.36), (-0.28, 0.16), (-0.58, 0.08),
    )
    half_t = max(0.0011, min(0.0018, sy * 0.45))
    front_v, back_v = [], []
    for idx, (px, pz) in enumerate(profile):
        jx = 1.0 + 0.18 * math.sin((idx + 1) * 2.5 + seed * 1.9)
        jz = 1.0 + 0.24 * math.cos((idx + 2) * 1.9 + seed * 2.3)
        taper = 0.42 if px < -0.45 else 1.0
        twist = 0.0022 * math.sin(px * 5.0 + seed) * (1.0 if idx % 2 == 0 else -1.0)
        front_v.append(bm.verts.new((px * sx * jx, half_t * taper + twist, pz * sz * jz)))
        back_v.append(bm.verts.new((px * sx * jx, -half_t * taper + twist, pz * sz * jz)))
    bm.faces.new(front_v)
    bm.faces.new(list(reversed(back_v)))
    n = len(profile)
    for k in range(n):
        nk = (k + 1) % n
        bm.faces.new((front_v[k], back_v[k], back_v[nk], front_v[nk]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=half_t * 0.24, segments=1, affect="EDGES", clamp_overlap=True)
    scored = sorted(((f.calc_center_median().x, f.calc_area(), f) for f in bm.faces if f.calc_area() < sx * sz * 0.18), key=lambda t: (t[0], t[1]))
    hot_set = {t[2] for t in scored[:max(1, min(3, int(len(bm.faces) * 0.08)))]}
    for f in bm.faces:
        f.material_index = 1 if f in hot_set else 0
    return mesh_from_bm(col, name, bm, [mats["shrapnel_steel"], mats["shrapnel_hot"]], smooth=False)


def build_spark_burst(
    col: Any, prefix: str, origin: VEC3, f_hit: int, mats: dict[str, Any],
    el_range: tuple[float, float], az_range: tuple[float, float], dur_boost: int = 0, flash_hold: int = 8,
) -> list[Any]:
    """Tight directional needle-thin ricochet sparks originating strictly at exact contact point (ZERO stray chin sparks!)."""
    sparks: list[Any] = []
    el_lo, el_hi = el_range
    az_lo, az_hi = az_range
    for i in range(40):
        bm = bmesh.new()
        is_micro = i >= 26
        length = (0.014 + ((i * 5) % 6) * 0.004) if is_micro else (0.032 + ((i * 7) % 11) * 0.014)
        rad1 = (0.00048 + ((i * 3) % 4) * 0.00018) if is_micro else (0.00055 + ((i * 5) % 5) * 0.00020)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad1, radius2=rad1 * 0.10, depth=length, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        sp = mesh_from_bm(col, f"{prefix}_{i:02d}", bm, [mats["spark_amber"]], shadow=False)
        u_a = ((i * 17) % 29) / 28.0
        u_e = ((i * 11) % 19) / 18.0
        az = math.radians(C.lerp(az_lo, az_hi, u_a))
        el = math.radians(C.lerp(el_lo, el_hi, u_e))
        vdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        rot = vdir.to_track_quat("X", "Z").to_euler("XYZ")
        spd = (0.05 + (i % 5) * 0.025) if is_micro else (0.34 + (i % 6) * 0.14)
        dur = (12 + dur_boost + (i % 4) * 3) if is_micro else (20 + dur_boost + (i % 5) * 5)
        for dt in (0, 2, 7, 15, dur):
            f = f_hit + dt
            u = min(1.0, dt / float(dur))
            pos = Vector(origin) + vdir * (spd * (u ** 0.72)) + Vector((0.0, 0.0, (-0.07 if is_micro else -0.24) * u * u))
            sp.location, sp.rotation_euler = pos, rot
            sc = max(0.04, 1.0 - 0.86 * u)
            sp.scale = (sc * (1.35 if is_micro else 1.75), sc, sc)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("rotation_euler", frame=f)
            sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(f_hit, f_hit + dur)], total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)

    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(bm_fl, subdivisions=2, radius=0.011)
    fl = mesh_from_bm(col, f"{prefix}_MicroFlash", bm_fl, [mats["spark_microflash"]], loc=origin, rot_deg=(0.0, -20.0, -28.0), shadow=False)
    for dt, sc in ((0, 0.50), (2, 1.05), (max(4, flash_hold - 4), 0.70), (flash_hold, 0.10)):
        fl.scale = (sc * 1.45, sc * 0.72, sc * 0.72)
        fl.keyframe_insert("scale", frame=f_hit + dt)
    SA.keyframe_visibility(fl, [(f_hit, f_hit + flash_hold)], total_frames=C.TOTAL_FRAMES)
    sparks.append(fl)
    return sparks


def _build_billowing_cloud_bm(
    lobes: tuple[tuple[float, float, float, float], ...], subdiv: int = 4,
    hero_subdiv: int | None = None, sink_floor_z: float | None = None,
) -> Any:
    """Multi-lobe 4-octave domain-warped volcanic cauliflower cloud (`subdiv=5` hero lobes, sinks naturally below Z=0)."""
    bm = bmesh.new()
    for idx, (lx, ly, lz, rad) in enumerate(lobes):
        sd = hero_subdiv if (hero_subdiv is not None and idx < 3) else subdiv
        ret = bmesh.ops.create_icosphere(bm, subdivisions=sd, radius=rad)
        for v in ret["verts"]:
            p = v.co
            wx = p.x + 0.25 * math.sin(p.y * 2.7 + lz * 3.1 + idx) + 0.13 * math.cos(p.z * 4.3 - lx * 2.5)
            wy = p.y + 0.25 * math.cos(p.z * 2.9 - lx * 3.4 - idx) + 0.13 * math.sin(p.x * 4.1 + ly * 2.8)
            wz = p.z + 0.25 * math.sin(p.x * 2.5 + ly * 3.2 + idx * 0.7)
            o1 = 0.25 * math.sin(wx * 3.4 + wy * 2.8) * math.cos(wz * 3.5 - wx * 1.6)
            o2 = 0.15 * math.cos(wy * 6.4 - wz * 5.2 + wx * 3.1) * math.sin(wx * 5.6 + wz * 4.8)
            o3 = 0.08 * math.sin(wx * 11.8 - wy * 10.4 + wz * 9.6)
            o4 = 0.04 * math.cos(wy * 19.2 + wz * 17.5 - wx * 16.0)
            disp = 1.0 + o1 + o2 + o3 + o4
            z_val = lz + p.z * disp
            if sink_floor_z is not None and z_val < sink_floor_z:
                # Gently flatten deep submerged bottom well below Z=0 without forming a sharp surface crease!
                z_val = sink_floor_z - 0.12 * math.tanh((sink_floor_z - z_val) / 0.25)
            v.co = Vector((lx + p.x * disp, ly + p.y * disp, z_val))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _build_ground_rollout_bm(u_segs: int = 72, v_rings: int = 14) -> Any:
    """Thick billowing ground-hugging fire & Mach dust roll-out skirt smoothly curving below Z=0 -> feathered edge."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for iv in range(v_rings):
        t = iv / float(v_rings - 1)
        # Curled turbulent roll-out lobe: hugs Z=-0.04 at rim, billows up to Z=0.88 around fireball waist
        r_base = 2.02 - 1.24 * (t ** 0.76) + 0.30 * math.sin(math.pi * t)
        z_base = -0.05 + 0.94 * (t ** 1.18)
        row: list[Any] = []
        for iu in range(u_segs):
            a = 2.0 * math.pi * iu / u_segs
            ruffle = 1.0 + 0.14 * math.sin(a * 5.0 + t * 4.4) + 0.09 * math.cos(a * 11.0 - t * 6.8) + 0.05 * math.sin(a * 19.0 + t * 9.5)
            z_jit = 0.11 * math.sin(a * 7.0 + t * 5.5) * math.sin(math.pi * t) + 0.045 * math.cos(a * 13.0 - t * 8.0)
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
    """56 high-speed burning embers & glowing dust streaks whipping past the EOD suit (f=295..510)."""
    f0 = C.EV["blast_detonation"]
    embers: list[Any] = []
    origin = Vector((C.BOMB_POS[0], C.BOMB_POS[1], 0.96))
    for i in range(56):
        bm = bmesh.new()
        is_chunk = (i % 5 == 0)
        if is_chunk:
            rad = 0.016 + (i % 5) * 0.005
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Diagonal((1.7, 0.80, 0.60, 1.0)))
            mat_use = mats["shrapnel_hot"]
        else:
            length = 0.12 + ((i * 7) % 11) * 0.022
            rad = 0.0040 + (i % 4) * 0.0016
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.12, depth=length, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
            mat_use = mats["spark_amber"]
        em = mesh_from_bm(col, f"VFX_Blast_Ember_{i:02d}", bm, [mat_use], shadow=False)
        # Send 60% of high-speed embers directly past the EOD suit along -X (az ~ 155..205 deg) for visceral f=372 motion!
        if i < 34:
            az = math.radians(180.0 + ((i * 19) % 52) - 26.0)
            el = math.radians(-4.0 + ((i * 13) % 28))
            spd = 5.4 + (i % 7) * 0.72
        else:
            az = math.radians(125.0 + ((i * 37) % 130) - 65.0)
            el = math.radians(10.0 + ((i * 23) % 48))
            spd = 3.2 + (i % 6) * 0.65
        vdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        rot = vdir.to_track_quat("X", "Z").to_euler("XYZ")
        dur = 110 + (i % 6) * 18
        stagger = (i % 6) * 2
        for dt in (0, 14, 42, 78, dur):
            f = min(510, f0 + stagger + dt)
            u = min(1.0, dt / float(dur))
            pos = origin + vdir * (spd * (u ** 0.78)) + Vector((0.0, 0.0, -1.10 * u * u))
            pos.z = max(0.06, pos.z)
            em.location = pos
            em.rotation_euler = Euler((rot.x + u * 2.8 * is_chunk, rot.y + u * 2.0 * is_chunk, rot.z), "XYZ")
            sc = max(0.16, 1.0 - 0.68 * u)
            em.scale = (sc * (1.65 if not is_chunk else 1.0), sc, sc)
            em.keyframe_insert("location", frame=f)
            em.keyframe_insert("rotation_euler", frame=f)
            em.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(em, [(f0 + stagger, min(510, f0 + stagger + dur))], total_frames=C.TOTAL_FRAMES)
        embers.append(em)
    return embers


def _build_ordnance_assembly(col: Any, mats: dict[str, Any]) -> tuple[list[Any], Any]:
    """Unmistakable Beat 1B dark parkerized ordnance shell + bundled C4 blocks + pulsing crimson armed LED on pedestal."""
    bomb_root = bpy.data.objects.new("Hero_Explosive_Charge_Root", None)
    bomb_root.location = Vector((C.BOMB_POS[0], C.BOMB_POS[1], C.PEDESTAL_TOP_Z))
    col.objects.link(bomb_root)
    _, c4_m = import_glb_meshes(col, "controlled_explosive_charge.glb", "Hero_C4_Charge", bomb_root, (-0.11, 0.08, 0.002), (0.0, 0.0, 24.0), 1.15, True)
    _, pipe_m = import_glb_meshes(col, "steel_pipe_bomb_casing.glb", "Hero_PipeBomb_Casing", bomb_root, (0.08, -0.09, 0.002), (0.0, 0.0, 14.0), 1.15, True)
    for o in c4_m:
        set_mat(o, mats["explosive_charge"])
    for o in pipe_m:
        set_mat(o, mats["parkerized_steel"])

    # Heavy dark blued-steel artillery ordnance casing standing unmistakably upright on pedestal + pulsing red armed LED
    bm_sh = bmesh.new()
    bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=28, radius1=0.072, radius2=0.068, depth=0.28, matrix=Matrix.Translation((0.02, 0.01, 0.142)))
    bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=28, radius1=0.068, radius2=0.026, depth=0.11, matrix=Matrix.Translation((0.02, 0.01, 0.337)))
    bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=24, radius1=0.026, radius2=0.018, depth=0.042, matrix=Matrix.Translation((0.02, 0.01, 0.413)))
    bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces))
    shell_obj = mesh_from_bm(col, "Hero_Ordnance_Artillery_Shell", bm_sh, [mats["shrapnel_steel"]], bomb_root)

    bm_band = bmesh.new()
    bmesh.ops.create_cone(bm_band, cap_ends=False, segments=28, radius1=0.073, radius2=0.072, depth=0.032, matrix=Matrix.Translation((0.02, 0.01, 0.235)))
    bmesh.ops.solidify(bm_band, geom=list(bm_band.faces), thickness=0.003)
    band_obj = mesh_from_bm(col, "Hero_Ordnance_Hazard_Band", bm_band, [mats["hazard_yellow"]], bomb_root)

    bm_led = bmesh.new()
    bmesh.ops.create_uvsphere(bm_led, u_segments=14, v_segments=10, radius=0.014, matrix=Matrix.Translation((0.02, -0.022, 0.418)))
    led_obj = mesh_from_bm(col, "VFX_Ordnance_Armed_LED", bm_led, [mats["armed_led"]], bomb_root, shadow=False)
    led_val = mats["armed_led"].node_tree.nodes.get("Armed_LED_Strength")
    if led_val is not None:
        for f in range(1, C.EV["blast_detonation"] + 2, 3):
            pulse = 0.5 + 0.5 * math.cos((f - 210) * 0.34)
            led_val.outputs[0].default_value = float(2.0 + 26.0 * (pulse ** 2))
            led_val.outputs[0].keyframe_insert("default_value", frame=f)

    bomb_objs = c4_m + pipe_m + [shell_obj, band_obj, led_obj]
    for o in bomb_objs:
        SA.keyframe_visibility(o, [(1, C.EV["blast_detonation"])], total_frames=C.TOTAL_FRAMES)
    return bomb_objs, led_obj


def build_explosive_and_blast_vfx(col: Any, suit_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Ordnance + armed LED, grounded subdiv=5 AgX fireball & rollout skirt (ZERO white-cyan core!), embers & tight sparks."""
    _ = suit_root
    bomb_objs, led_obj = _build_ordnance_assembly(col, mats)

    # Grounded multi-lobe subdiv=5 volcanic-soot & molten amber-gold fireball sunk cleanly slightly below Z=0!
    fb_lobes = (
        (0.00,  0.00, 0.28, 0.98), (-0.52, -0.22, 0.34, 0.72), (0.46,  0.24, 0.30, 0.68),
        (-0.28, 0.38, 0.62, 0.64), (0.32, -0.36, 0.54, 0.62), (0.02, -0.06, 0.88, 0.74),
        (-0.74, -0.10, -0.14, 0.66), (0.58, -0.26, -0.18, 0.62), (-0.36, -0.52, -0.16, 0.60),
        (0.10,  0.54, -0.16, 0.58), (-0.54, -0.32, 0.68, 0.54), (0.48,  0.12, 0.76, 0.56),
    )
    fireball = mesh_from_bm(col, "VFX_Blast_Fireball", _build_billowing_cloud_bm(fb_lobes, subdiv=4, hero_subdiv=5, sink_floor_z=-0.28), [mats["blast_fireball"]], loc=(C.BOMB_POS[0], 0.0, 0.58), shadow=False)

    # Thick turbulent ground-hugging Mach dust & glowing fire roll-out skirt (ZERO razor-flat bottom line!)
    rollout = mesh_from_bm(col, "VFX_Blast_Ground_Rollout", _build_ground_rollout_bm(72, 14), [mats["blast_rollout"]], loc=(C.BOMB_POS[0], 0.0, 0.0), shadow=False)

    # Towering opaque volcanic-black soot crown rising above the fireball
    sm_lobes = (
        (0.00,  0.00, 0.96, 0.88), (-0.56,  0.24, 0.82, 0.70), (0.52, -0.22, 0.88, 0.68),
        (-0.24, -0.40, 1.32, 0.78), (0.28,  0.36, 1.40, 0.74), (0.00,  0.04, 1.78, 0.84),
        (-0.44, -0.14, 1.62, 0.64), (0.40,  0.20, 1.66, 0.62),
    )
    smoke = mesh_from_bm(col, "VFX_Blast_Smoke_Plume", _build_billowing_cloud_bm(sm_lobes, subdiv=4, sink_floor_z=0.04), [mats["blast_smoke_plume"]], loc=(C.BOMB_POS[0], 0.0, 0.92), shadow=False)
    dust = mesh_from_bm(col, "VFX_Blast_Dust_Plume", _build_ground_rollout_bm(64, 10), [mats["blast_dust_plume"]], loc=(C.BOMB_POS[0], 0.0, 0.0), shadow=False)
    blast_embers = _build_blast_ember_debris(col, mats)

    # Broad horizontal grazing amber blast light sweeping across Nomex torso & visor (ZERO circular orange boot spotlight!)
    ld = bpy.data.lights.new("Light_EOD_Blast_Flash", type="AREA")
    ld.shape, ld.size, ld.color, ld.energy = "RECTANGLE", 2.8, (1.0, 0.44, 0.05), 0.0
    for attr, val in (("size_y", 1.6), ("spread", math.radians(118.0)), ("specular_factor", 1.15)):
        if hasattr(ld, attr):
            setattr(ld, attr, val)
    blast_light = bpy.data.objects.new("Light_EOD_Blast_Flash", ld)
    blast_light.location = Vector((2.55, -1.05, 1.48))
    blast_light.rotation_euler = (Vector((-0.10, 0.0, 1.38)) - blast_light.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(blast_light, "visible_camera"):
        blast_light.visible_camera = False
    col.objects.link(blast_light)

    for obj, f_s in ((fireball, C.EV["blast_detonation"]), (rollout, C.EV["blast_detonation"]), (smoke, C.EV["blast_detonation"] + 3), (dust, C.EV["blast_detonation"] + 2)):
        SA.keyframe_visibility(obj, [(f_s, 510)], total_frames=C.TOTAL_FRAMES)

    # Razor-sharp dark blued-steel splinters & tight directional contact sparks (ZERO stray chin sparks!)
    kev_shards = [make_jagged_shrapnel(col, f"Shard_Kevlar_{i}", (0.064, 0.0034, 0.022) if i == 0 else (0.032, 0.0030, 0.014), mats, i + 1) for i in range(4)]
    vis_shard = make_jagged_shrapnel(col, "Shard_Visor_Ricochet", (0.082, 0.0038, 0.030), mats, 11)
    ch_shard = make_jagged_shrapnel(col, "Shard_Chest_Ricochet", (0.094, 0.0040, 0.036), mats, 17)
    sparks_v = build_spark_burst(col, "Spark_Visor", C.TECH_VISOR_POS, C.EV["visor_shard_ricochet"], mats, el_range=(8.0, 48.0), az_range=(-72.0, 12.0))
    sparks_c = build_spark_burst(col, "Spark_Chest", C.TECH_CHEST_HIT_POS, C.EV["chest_plate_deflect"], mats, el_range=(-28.0, 12.0), az_range=(-78.0, -8.0), dur_boost=10, flash_hold=18)

    for sh in kev_shards:
        SA.keyframe_visibility(sh, [(515, 734)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(vis_shard, [(C.EV["visor_shard_ricochet"] - 36, C.EV["visor_shard_ricochet"] + 58)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(ch_shard, [(C.EV["chest_plate_deflect"] - 44, C.EV["chest_plate_deflect"] + 64)], total_frames=C.TOTAL_FRAMES)
    return {
        "bomb_objs": bomb_objs, "armed_led": led_obj, "fireball": fireball, "rollout": rollout,
        "smoke": smoke, "dust": dust, "blast_embers": blast_embers, "blast_light": blast_light,
        "kev_shards": kev_shards, "vis_shard": vis_shard, "ch_shard": ch_shard, "sparks": sparks_v + sparks_c,
    }
