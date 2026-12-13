"""hero_molotov_fire_vfx.py — Feathered Vapor Puffs, Organic Flash Tendrils, 20-Lobe Fireball & Razor Sparks (<= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_molotov_bottle as HMB
import molotov_contract as C
import studio_animation as SA

Vec3 = tuple[float, float, float]
_set_val = HMB.set_val_node


def _add_cauliflower_lobe(
    bm: Any, center: Vec3, scale_xyz: Vec3, subdiv: int, amp: float, freq: float, seed: float,
) -> None:
    """Append an organically 2-stage trig-displaced cauliflower lobe into `bm` (ZERO Voronoi)."""
    verts = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)["verts"]
    cx, cy, cz = center
    sx, sy, sz = scale_xyz
    for v in verts:
        p = v.co
        w1 = math.sin(p.x * freq + seed) * math.cos(p.y * freq * 1.13 - seed) + math.sin(p.z * freq * 0.91 + p.x * 1.7)
        w2 = math.cos((p.x + p.z) * freq * 2.15 + seed * 1.7) * math.sin((p.y - p.x) * freq * 1.95 - seed * 0.6)
        r = 1.0 + amp * (0.62 * w1 + 0.38 * w2)
        v.co = Vector((cx + p.x * r * sx, cy + p.y * r * sy, cz + p.z * r * sz))


def _finish_mesh(col: Any, name: str, bm: Any, mat: Any, parent: Any = None, smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    for fc in bm.faces:
        fc.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_vapor_cloud_puffs(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> Any:
    """14 overlapping soft-feathered multi-puff swirling hydrocarbon vapor wisps (ZERO soap-bubble rings!)."""
    vc_root = local_roots["vapor_cloud"]
    vc_root.location = Vector((C.WALL_X - 0.12 - 0.56 * 0.18, 0.0, C.WALL_IMPACT_POS[2]))
    rng, bm = random.Random(211157), bmesh.new()
    # Asymmetric swirling multi-puff cloud concentrated against wall & billowing outward
    puff_specs = (
        (0.05, 0.00, 0.00, (0.44, 0.62, 0.58)), (-0.18, -0.34, 0.14, (0.40, 0.52, 0.48)),
        (-0.16, 0.36, -0.10, (0.42, 0.50, 0.46)), (-0.38, -0.12, 0.30, (0.36, 0.46, 0.44)),
        (-0.42, 0.24, 0.22, (0.34, 0.44, 0.42)), (-0.26, -0.48, -0.22, (0.32, 0.44, 0.38)),
        (-0.22, 0.50, 0.18, (0.32, 0.44, 0.40)), (-0.56, 0.04, -0.14, (0.35, 0.42, 0.38)),
        (-0.08, -0.20, 0.44, (0.34, 0.44, 0.42)), (-0.06, 0.22, -0.40, (0.36, 0.46, 0.38)),
        (-0.48, -0.32, 0.06, (0.30, 0.38, 0.36)), (-0.46, 0.38, -0.20, (0.30, 0.38, 0.34)),
        (-0.62, -0.08, 0.16, (0.28, 0.36, 0.34)), (0.10, 0.04, -0.24, (0.38, 0.54, 0.44)),
    )
    for idx, (px, py, pz, s3) in enumerate(puff_specs):
        _add_cauliflower_lobe(bm, (px, py, pz), s3, subdiv=3, amp=0.18, freq=2.8 + 0.12 * idx, seed=rng.uniform(0.0, 6.28))
    cloud_obj = _finish_mesh(col, "VFX_Vapor_Cloud_Puffs", bm, mats["vapor_cloud"], parent=vc_root)
    SA.keyframe_visibility(cloud_obj, ((C.EV["mist_atomize"], C.EV["fireball_ignite"] + 24),), total_frames=C.TOTAL_FRAMES)

    kfs = sorted(set(list(range(C.EV["mist_atomize"], C.EV["fireball_ignite"] + 25, 8)) + [
        C.EV["vapor_cloud_bloom"], C.EV["bgm_silence_start"], C.EV["wick_vapor_touch"], C.EV["fireball_ignite"], C.EV["fireball_ignite"] + 24,
    ]))
    for f in kfs:
        st = C.shatter_and_vapor_cloud_state(float(f))
        vr = max(0.16, st["vapor_r_m"])
        vc_root.scale = (vr, vr, vr)
        vc_root.location = Vector((C.WALL_X - 0.08 - 0.58 * vr, 0.0, C.WALL_IMPACT_POS[2] + 0.04 * vr))
        vc_root.rotation_euler = Euler((0.0, 0.0, 0.08 * math.sin(f * 0.018)), "XYZ")
        for prop in ("scale", "location", "rotation_euler"): vc_root.keyframe_insert(prop, frame=f)
        _set_val(mats["vapor_cloud"], "Cloud_Opacity", 0.92 * st["vapor_op"], frame=f)
        _set_val(mats["vapor_cloud"], "Cloud_Phase", (f - C.EV["mist_atomize"]) * 0.026, frame=f)
    return cloud_obj


def _build_flash_ignition_front(col: Any, mats: dict[str, Any]) -> Any:
    """Unified cohesive expanding spherical-turbulent mid-air vapor-cloud flash (subdiv=4, ZERO needles, clear of barriers!)."""
    bm = bmesh.new()
    # Cohesive organic cloud bridging smoothly from tumbling rag (5.60, 0, 1.50) across to wet concrete wall (6.08, 0, 1.54)
    # Strictly stays above Z >= 1.18m and |Y| <= 0.68m at f=1368 so NEVER flat-sliced by far Jersey barriers (Z=1.112m)!
    cloud_lobes = (
        (0.02,  0.00,  0.00, (0.34, 0.34, 0.32), 4, 0.28, 3.1, 0.6),
        (0.22,  0.00,  0.04, (0.38, 0.38, 0.36), 4, 0.30, 3.3, 1.9),
        (0.42,  0.02,  0.06, (0.32, 0.44, 0.38), 4, 0.29, 3.5, 3.2),
        (0.16, -0.22,  0.12, (0.28, 0.28, 0.28), 4, 0.28, 3.7, 4.5),
        (0.18,  0.24,  0.10, (0.28, 0.28, 0.28), 4, 0.28, 3.9, 5.8),
        (0.36, -0.26,  0.08, (0.26, 0.28, 0.28), 4, 0.27, 4.1, 7.1),
        (0.36,  0.26,  0.12, (0.26, 0.28, 0.28), 4, 0.27, 4.3, 8.4),
        (0.24,  0.00,  0.28, (0.30, 0.32, 0.26), 4, 0.30, 3.6, 9.7),
        (0.08, -0.14, -0.12, (0.24, 0.24, 0.20), 4, 0.26, 4.0, 11.0),
        (0.32,  0.12, -0.10, (0.26, 0.28, 0.20), 4, 0.26, 4.2, 12.3),
    )
    for cx, cy, cz, s3, sub, amp, frq, sd in cloud_lobes:
        _add_cauliflower_lobe(bm, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=sd)
    front_obj = _finish_mesh(col, "VFX_Flash_Ignition_Front", bm, mats["flash_tendrils"])
    front_obj.location = Vector((5.58, 0.0, 1.52))
    f0, f1 = C.EV["wick_vapor_touch"] - 2, C.EV["fireball_ignite"] + 16
    SA.keyframe_visibility(front_obj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
    for f in range(f0, f1 + 1, 3):
        u = C.clamp((f - C.EV["wick_vapor_touch"]) / max(1.0, float(f1 - C.EV["wick_vapor_touch"])), 0.0, 1.0)
        sc_x, sc_yz = 0.22 + 0.88 * (u ** 0.72), 0.24 + 0.90 * (u ** 0.76)
        front_obj.scale = (sc_x, sc_yz, sc_yz); front_obj.keyframe_insert("scale", frame=f)
        _set_val(mats["flash_tendrils"], "Flash_Gain", 0.96 * (max(0.0, math.sin(math.pi * C.clamp(u, 0.0, 1.0))) ** 0.65), frame=f)
        _set_val(mats["flash_tendrils"], "Flash_Phase", (f - f0) * 0.088, frame=f)
    return front_obj


def _build_flaming_fuel_droplets(col: Any, mats: dict[str, Any]) -> list[Any]:
    """32 fine fiery 4.5:1 fuel streaks (r=2.2..4.8mm) fading scale->0 when z<=0.04 (ZERO white asphalt pills)."""
    rng, drops, f0 = random.Random(211340), [], C.EV["wick_vapor_touch"] + 2
    imp = Vector((5.65, 0.0, 1.48))
    kfs = sorted(set(list(range(f0, C.TOTAL_FRAMES + 1, 8)) + [f0, C.EV["fireball_ignite"], C.TOTAL_FRAMES]))
    for i in range(32):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0022, 0.0046), matrix=Matrix.Diagonal((4.5, 0.72, 0.72, 1.0)))
        ob = _finish_mesh(col, f"VFX_Flaming_Fuel_Drop_{i:02d}", bm, mats["flaming_fuel_drop"], smooth=True)
        SA.keyframe_visibility(ob, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        az, el, spd = rng.uniform(-1.30, 1.30), rng.uniform(-0.18, 0.88), rng.uniform(0.65, 2.25)
        vx, vy, vz0 = -abs(math.cos(el) * math.cos(az)) * spd - 0.14, math.cos(el) * math.sin(az) * spd, math.sin(el) * spd + 0.56
        p0 = Vector((imp.x + rng.uniform(-0.12, 0.25), rng.uniform(-0.32, 0.32), imp.z + rng.uniform(-0.22, 0.22)))
        for f in kfs:
            t_s = max(0.0, (f - f0) / float(C.FPS))
            z = max(0.020, p0.z + vz0 * t_s - 0.5 * 1.95 * t_s * t_s)
            ob.location = Vector((min(C.WALL_X - 0.04, p0.x + vx * t_s), p0.y + vy * t_s, z))
            vel = Vector((vx, vy, vz0 - 1.95 * t_s)) if z > 0.03 else Vector((vx, vy, 0.0))
            ob.rotation_euler = (vel.normalized() if vel.length > 1e-4 else Vector((-1.0, 0.0, 0.0))).to_track_quat("X", "Z").to_euler()
            sc = max(0.001, C.smoothstep(0.035, 0.095, z))
            ob.scale = (sc, sc, sc)
            for pr in ("location", "rotation_euler", "scale"): ob.keyframe_insert(pr, frame=f)
        drops.append(ob)
    return drops


def _build_fireball_cluster(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """18 high-subdiv 3D cauliflower fireball lobes + upper/lower volcanic soot billows + smooth ground lighting."""
    fb_root = local_roots["fireball"]
    bm_fb, bm_soot = bmesh.new(), bmesh.new()
    fire_lobes = (
        (-0.10, 0.00, 0.04, (0.46, 0.54, 0.50), 4, 0.28, 3.2), (0.20, 0.00, 0.24, (0.40, 0.58, 0.58), 4, 0.30, 3.4),
        (-0.42, -0.32, -0.10, (0.38, 0.42, 0.40), 4, 0.28, 3.6), (-0.38, 0.36, -0.08, (0.38, 0.44, 0.42), 4, 0.28, 3.5),
        (-0.12, -0.52, 0.06, (0.35, 0.40, 0.44), 4, 0.29, 3.7), (-0.10, 0.54, 0.08, (0.35, 0.40, 0.46), 4, 0.29, 3.8),
        (0.28, -0.40, 0.44, (0.33, 0.44, 0.48), 4, 0.30, 3.9), (0.28, 0.42, 0.46, (0.33, 0.46, 0.48), 4, 0.30, 4.0),
        (-0.22, 0.04, 0.58, (0.42, 0.50, 0.52), 4, 0.31, 3.3), (-0.54, -0.02, 0.24, (0.36, 0.42, 0.42), 4, 0.28, 4.1),
        (0.36, 0.00, 0.78, (0.34, 0.52, 0.46), 4, 0.30, 3.6), (-0.08, -0.26, 0.74, (0.33, 0.36, 0.40), 4, 0.31, 4.2),
        (-0.06, 0.28, 0.76, (0.33, 0.36, 0.40), 4, 0.31, 4.3), (-0.64, -0.22, -0.22, (0.30, 0.34, 0.26), 4, 0.28, 4.4),
        (-0.60, 0.26, -0.20, (0.30, 0.34, 0.26), 4, 0.28, 4.5), (0.24, -0.72, -0.04, (0.28, 0.34, 0.36), 4, 0.28, 4.6),
        (0.24, 0.74, -0.02, (0.28, 0.34, 0.36), 4, 0.28, 4.7), (-0.24, 0.00, -0.32, (0.46, 0.56, 0.24), 4, 0.26, 3.1),
    )
    for idx, (cx, cy, cz, s3, sub, amp, frq) in enumerate(fire_lobes):
        _add_cauliflower_lobe(bm_fb, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=idx * 1.41 + 0.5)
    fb_obj = _finish_mesh(col, "VFX_Molotov_Fireball_Cluster", bm_fb, mats["fireball"], parent=fb_root)
    SA.keyframe_visibility(fb_obj, ((C.EV["wick_vapor_touch"], C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    soot_root = bpy.data.objects.new("VFX_Fireball_Soot_Root", None)
    soot_root.empty_display_type, soot_root.empty_display_size = "PLAIN_AXES", 0.10
    soot_root.parent = fb_root; col.objects.link(soot_root)
    # Upper crown plumes + lower-flank volcanic soot lobes wrapping into lower fireball crevices (ZERO pale whiteout!)
    soot_lobes = (
        (-0.20, 0.00, 0.92, (0.46, 0.54, 0.48), 0.32, 3.1), (0.18, -0.34, 1.02, (0.40, 0.46, 0.44), 0.33, 3.4),
        (0.18, 0.38, 1.04, (0.40, 0.46, 0.44), 0.33, 3.6), (-0.46, -0.42, 0.64, (0.36, 0.40, 0.38), 0.30, 3.8),
        (-0.44, 0.46, 0.66, (0.36, 0.40, 0.38), 0.30, 4.0), (-0.08, 0.04, 1.30, (0.44, 0.52, 0.46), 0.34, 3.2),
        (-0.36, -0.16, 1.22, (0.36, 0.40, 0.40), 0.32, 3.7), (-0.32, 0.22, 1.26, (0.36, 0.40, 0.40), 0.32, 3.9),
        (0.24, 0.00, 1.38, (0.38, 0.48, 0.42), 0.34, 3.5), (-0.60, 0.00, 0.86, (0.34, 0.42, 0.38), 0.31, 4.2),
        (-0.56, -0.34, -0.12, (0.32, 0.36, 0.30), 0.32, 4.4), (-0.52, 0.38, -0.10, (0.32, 0.36, 0.30), 0.32, 4.6),
        (-0.28, -0.52, -0.18, (0.30, 0.34, 0.26), 0.30, 4.8), (-0.28, 0.54, -0.16, (0.30, 0.34, 0.26), 0.30, 5.0),
    )
    for idx, (cx, cy, cz, s3, amp, frq) in enumerate(soot_lobes):
        _add_cauliflower_lobe(bm_soot, (cx, cy, cz), s3, subdiv=4, amp=amp, freq=frq, seed=idx * 1.73 + 2.1)
    soot_obj = _finish_mesh(col, "VFX_Fireball_Soot_Plumes", bm_soot, mats["fireball_soot"], parent=soot_root)
    SA.keyframe_visibility(soot_obj, ((C.EV["wick_vapor_touch"] + 20, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    drops = _build_flaming_fuel_droplets(col, mats)

    fb_light = lights.get("fireball_practical")
    kfs = sorted(set([1, C.EV["glass_shatter"], 960, 1215, C.EV["wick_vapor_touch"], 1368] + list(range(C.EV["wick_vapor_touch"], C.TOTAL_FRAMES + 1, 6)) + [
        C.EV["fireball_ignite"], C.EV["wall_gel_burn"], C.TOTAL_FRAMES,
    ]))
    for f in kfs:
        fb = C.fireball_and_wall_burn_state(float(f))
        # Stay cleanly above Jersey barrier top (Z=1.112m) on f=1368, then drop smoothly onto wall & fuel puddle by f=1445
        u_drop = C.smoothstep(float(C.EV["wick_vapor_touch"] + 38), float(C.EV["fireball_ignite"] + 36), float(f))
        fb_x, fb_z = C.lerp(5.68, 5.26, u_drop), C.lerp(1.54, 0.78, u_drop)
        sc_xy, sc_z = C.clamp(0.30 + 0.76 * fb["fireball_r_m"], 0.24, 1.20), C.clamp(0.28 + 0.74 * fb["fireball_r_m"], 0.24, 1.16)
        fb_root.location, fb_root.scale = Vector((fb_x, 0.0, fb_z)), (sc_xy, sc_xy, sc_z)
        fb_root.rotation_euler = Euler((0.0, 0.0, 0.05 * math.sin(f * 0.032)), "XYZ")
        for prop in ("location", "scale", "rotation_euler"): fb_root.keyframe_insert(prop, frame=f)
        u_soot = C.smoothstep(float(C.EV["wick_vapor_touch"] + 22), float(C.TOTAL_FRAMES), float(f))
        soot_root.location, soot_root.scale = Vector((-0.18 * u_soot, 0.0, 0.26 * u_soot)), (0.64 + 0.52 * u_soot, 0.64 + 0.52 * u_soot, 0.62 + 0.54 * u_soot)
        soot_root.keyframe_insert("location", frame=f); soot_root.keyframe_insert("scale", frame=f)
        _set_val(mats["fireball"], "Fire_Phase", max(0.0, (f - C.EV["wick_vapor_touch"]) * 0.072), frame=f)
        _set_val(mats["fireball"], "Fire_Emission", max(0.0, fb["emission"]), frame=f)
        _set_val(mats["fireball_soot"], "Soot_Phase", max(0.0, (f - C.EV["wick_vapor_touch"]) * 0.058), frame=f)
        _set_val(mats["fireball_soot"], "Soot_Opacity", 0.90 * C.smoothstep(float(C.EV["wick_vapor_touch"] + 22), float(C.EV["fireball_ignite"] + 24), float(f)), frame=f)
        # Sharp dark glossy Wet_Mask (vivid on f=960 & f=1215) + seamless ground fuel puddle + strictly post-ignition Scorch_Mask
        wet_w = 1.0 * C.smoothstep(float(C.EV["glass_shatter"]), float(C.EV["glass_shatter"] + 12), float(f))
        puddle_w = C.smoothstep(float(C.EV["mist_atomize"] - 10), float(C.EV["mist_atomize"] + 36), float(f))
        _set_val(mats["concrete_target_wall"], "Wet_Mask", wet_w, frame=f)
        _set_val(mats["concrete_apron"], "Fuel_Puddle_Wet", puddle_w, frame=f)
        _set_val(mats["asphalt_pad"], "Fuel_Puddle_Wet", puddle_w, frame=f)
        _set_val(mats["concrete_target_wall"], "Scorch_Mask", C.smoothstep(float(C.EV["wick_vapor_touch"] + 10), float(C.EV["wall_gel_burn"] + 15), float(f)), frame=f)
        if fb_light is not None:
            fb_light.location = Vector((C.lerp(5.15, 4.68, u_drop), -0.32, C.lerp(1.52, 1.42, u_drop)))
            fb_light.keyframe_insert("location", frame=f)
            u_en = C.smoothstep(float(C.EV["wick_vapor_touch"]), float(C.EV["fireball_ignite"] + 14), float(f))
            decay = 1.0 - 0.14 * C.smoothstep(float(C.EV["fireball_ignite"] + 28), float(C.TOTAL_FRAMES), float(f))
            fb_light.data.energy = 680.0 * u_en * decay * (0.94 + 0.06 * math.sin(f * 0.7))
            fb_light.data.keyframe_insert("energy", frame=f)
    return {"fireball_cluster": fb_obj, "soot_plumes": soot_obj, "flaming_drops": drops}


def _build_wall_rivulets_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """14 high-subdiv (`subdiv=4`) billowing volumetric curling wall flame plumes (ZERO spiky cones!) + 42 sparks."""
    rng, bm = random.Random(211453), bmesh.new()
    # Rounded billowing 3D turbulent flame plumes clinging & curling organically up concrete wall (strictly f>=1354)
    plume_specs = (
        (C.WALL_X - 0.16, -0.82, 0.56, (0.22, 0.34, 0.38), 0.30, 3.2),
        (C.WALL_X - 0.14, -0.42, 0.48, (0.24, 0.38, 0.40), 0.32, 3.4),
        (C.WALL_X - 0.14,  0.04, 0.50, (0.25, 0.42, 0.42), 0.31, 3.1),
        (C.WALL_X - 0.14,  0.48, 0.52, (0.24, 0.38, 0.40), 0.32, 3.5),
        (C.WALL_X - 0.16,  0.86, 0.62, (0.22, 0.34, 0.36), 0.30, 3.6),
        (C.WALL_X - 0.22, -0.68, 1.08, (0.26, 0.38, 0.44), 0.33, 3.7),
        (C.WALL_X - 0.20, -0.24, 1.12, (0.28, 0.42, 0.46), 0.32, 3.3),
        (C.WALL_X - 0.20,  0.26, 1.14, (0.28, 0.42, 0.46), 0.32, 3.8),
        (C.WALL_X - 0.22,  0.70, 1.10, (0.26, 0.36, 0.42), 0.33, 3.9),
        (C.WALL_X - 0.26, -0.48, 1.62, (0.26, 0.36, 0.40), 0.34, 4.0),
        (C.WALL_X - 0.24,  0.00, 1.68, (0.28, 0.42, 0.44), 0.34, 3.5),
        (C.WALL_X - 0.26,  0.50, 1.64, (0.26, 0.36, 0.40), 0.34, 4.1),
        (C.WALL_X - 0.28, -0.22, 2.04, (0.24, 0.34, 0.32), 0.34, 4.2),
        (C.WALL_X - 0.28,  0.24, 2.06, (0.24, 0.34, 0.32), 0.34, 4.3),
    )
    for idx, (cx, cy, cz, s3, amp, frq) in enumerate(plume_specs):
        _add_cauliflower_lobe(bm, (cx, cy, cz), s3, subdiv=4, amp=amp, freq=frq, seed=idx * 1.57 + 0.9)
    for v in bm.verts:
        if v.co.x > C.WALL_X - 0.025:
            v.co.x = C.WALL_X - 0.025
    riv_obj = _finish_mesh(col, "VFX_Wall_Fire_Rivulets", bm, mats["wall_fire_rivulet"])
    f_fire0 = C.EV["wick_vapor_touch"] + 12  # Strictly f=1354: ZERO wall fire before ignition!
    SA.keyframe_visibility(riv_obj, ((f_fire0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set([1, 1215, C.EV["wick_vapor_touch"], f_fire0] + list(range(f_fire0, C.TOTAL_FRAMES + 1, 6)) + [C.EV["fireball_ignite"], C.TOTAL_FRAMES])):
        _set_val(mats["wall_fire_rivulet"], "Wall_Burn_Gain", 1.15 * C.fireball_and_wall_burn_state(float(f))["wall_gel_burn"], frame=f)
        _set_val(mats["wall_fire_rivulet"], "Fire_Phase", max(0.0, (f - f_fire0) * 0.065), frame=f)

    # 42 razor-sharp individual ballistic sparks (radius=2.0..3.6mm, 8:1 elongated needle, position-only animation)
    sparks, f_sp0, imp = [], C.EV["wick_vapor_touch"], Vector((5.65, 0.0, 1.48))
    kfs = list(range(f_sp0, C.TOTAL_FRAMES + 1, 10))
    if C.TOTAL_FRAMES not in kfs:
        kfs.append(C.TOTAL_FRAMES)
    for si in range(42):
        rad = rng.uniform(0.0020, 0.0036)
        bms = bmesh.new()
        bmesh.ops.create_icosphere(bms, subdivisions=1, radius=rad, matrix=Matrix.Diagonal((8.2, 1.0, 1.0, 1.0)))
        so = _finish_mesh(col, f"VFX_Ember_Spark_{si:02d}", bms, mats["ember_spark"], smooth=True)
        SA.keyframe_visibility(so, ((f_sp0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

        az, el, spd = rng.uniform(-1.25, 1.25), rng.uniform(-0.15, 0.92), rng.uniform(0.95, 2.85)
        vx, vy, vz0 = -abs(math.cos(el) * math.cos(az)) * spd - 0.25, math.cos(el) * math.sin(az) * spd, math.sin(el) * spd + 0.55
        p0 = Vector((imp.x + rng.uniform(-0.10, 0.25), imp.y + rng.uniform(-0.22, 0.22), imp.z + rng.uniform(-0.18, 0.24)))
        grav = 1.35
        for f in kfs:
            t_s = max(0.0, (f - f_sp0) / float(C.FPS))
            pos = Vector((min(C.WALL_X - 0.06, p0.x + vx * t_s), p0.y + vy * t_s, max(0.06, p0.z + vz0 * t_s - 0.5 * grav * t_s * t_s)))
            vel = Vector((vx, vy, vz0 - grav * t_s))
            so.location, so.rotation_euler = pos, vel.normalized().to_track_quat("X", "Z").to_euler()
            so.keyframe_insert("location", frame=f); so.keyframe_insert("rotation_euler", frame=f)
        sparks.append(so)
    return {"rivulets": riv_obj, "sparks": sparks}


def build_molotov_fire_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """Assemble soft vapor puffs, cohesive mid-air flash cloud, subdiv=4 fireball, billowing wall plumes & sparks."""
    return {
        "vapor_cloud": _build_vapor_cloud_puffs(col, mats, local_roots),
        "flash_front": _build_flash_ignition_front(col, mats),
        "fireball_vfx": _build_fireball_cluster(col, mats, local_roots, lights),
        "wall_vfx": _build_wall_rivulets_and_sparks(col, mats),
    }
