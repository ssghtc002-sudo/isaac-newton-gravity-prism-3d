"""hero_molotov_fire_vfx.py — Backlit Vapor Cloud, Multi-Shell Vapor Flash, Grounded Fireball & Wall/Pool Fire (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_molotov_bottle as HMB
import hero_molotov_flight_vfx as HMFV
import molotov_contract as C
import studio_animation as SA

Vec3 = tuple[float, float, float]
_set_val = HMB.set_val_node


def _add_cauliflower_lobe(
    bm: Any, center: Vec3, scale_xyz: Vec3, subdiv: int, amp: float, freq: float, seed: float,
) -> None:
    """Append an organically 2-stage trig-displaced billowing lobe into `bm` (ZERO Voronoi)."""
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


def _build_vapor_cloud_puffs(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> Any:
    """Localized swirling vapor volume + delicate curl-noise wisp tendrils 0.5-0.9m off impact wall ONLY (drums/worklights/1368 crisp!)."""
    vc_root = local_roots["vapor_cloud"]
    vc_root.location = Vector((C.WALL_X - 0.44, 0.0, C.WALL_IMPACT_POS[2] + 0.04))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.08)
    cloud_obj = _finish_mesh(col, "VFX_Vapor_Cloud_Puffs", bm, mats["vapor_cloud"], parent=vc_root)
    f_vap_end = C.EV["wick_vapor_touch"] + 18  # f=1360: consumed cleanly BEFORE f=1368 fireball!
    SA.keyframe_visibility(cloud_obj, ((C.EV["mist_atomize"], f_vap_end),), total_frames=C.TOTAL_FRAMES)

    # 6 delicate edge-feathered undulating curl-veil wisp shells curling 0.10-0.84m off wet concrete impact zone (f=1030..1358!)
    bm_w = bmesh.new()
    wisp_lobes = (
        ( 0.22, -0.06,  0.04, (0.28, 0.44, 0.42), 0.34, 3.2, 0.5),
        ( 0.04, -0.18,  0.14, (0.32, 0.40, 0.46), 0.38, 3.6, 1.9),
        (-0.16,  0.14,  0.22, (0.30, 0.38, 0.44), 0.38, 3.9, 3.3),
        (-0.30, -0.12,  0.02, (0.28, 0.34, 0.36), 0.36, 4.2, 4.7),
        ( 0.10,  0.24, -0.14, (0.26, 0.36, 0.34), 0.34, 3.8, 6.1),
        (-0.08, -0.02,  0.42, (0.26, 0.34, 0.38), 0.40, 4.4, 7.5),
    )
    for cx, cy, cz, s3, amp, frq, sd in wisp_lobes:
        _add_cauliflower_lobe(bm_w, (cx, cy, cz), s3, subdiv=3, amp=amp, freq=frq, seed=sd)
    wisp_obj = _finish_mesh(col, "VFX_Vapor_Wisp_Tendrils", bm_w, mats["vapor_wisp_tendril"], parent=vc_root)
    SA.keyframe_visibility(wisp_obj, ((1030, f_vap_end - 2),), total_frames=C.TOTAL_FRAMES)

    vap_l = lights.get("vapor_backlight")
    kfs = sorted(set(list(range(C.EV["glass_shatter"], f_vap_end + 1, 8)) + [
        C.EV["glass_shatter"], 960, 1040, C.EV["vapor_cloud_bloom"], 1215, C.EV["bgm_silence_start"], C.EV["wick_vapor_touch"], f_vap_end,
    ]))
    for f in kfs:
        st = C.shatter_and_vapor_cloud_state(float(f))
        vr = C.clamp(st["vapor_r_m"] * 0.72, 0.38, 0.92)
        vc_root.scale = (vr, vr, vr * 1.06)
        vc_root.location = Vector((C.WALL_X - 0.10 - 0.38 * vr, 0.0, C.WALL_IMPACT_POS[2] + 0.06 * vr))
        vc_root.rotation_euler = Euler((0.0, 0.0, 0.08 * math.sin(f * 0.020)), "XYZ")
        for prop in ("scale", "location", "rotation_euler"): vc_root.keyframe_insert(prop, frame=f)
        ign_burn = 1.0 - C.smoothstep(float(C.EV["wick_vapor_touch"] + 2), float(f_vap_end - 2), float(f))
        op_v = 0.92 * st["vapor_op"] * ign_burn
        ph_v = max(0.0, (f - C.EV["mist_atomize"]) * 0.032)
        _set_val(mats["vapor_cloud"], "Cloud_Opacity", op_v, frame=f)
        _set_val(mats["vapor_cloud"], "Cloud_Phase", ph_v, frame=f)
        _set_val(mats["vapor_wisp_tendril"], "Cloud_Opacity", op_v, frame=f)
        _set_val(mats["vapor_wisp_tendril"], "Cloud_Phase", ph_v * 1.15, frame=f)
        if vap_l is not None:
            pre_ign = 1.0 - C.smoothstep(float(C.EV["wick_vapor_touch"] - 14), float(C.EV["wick_vapor_touch"] + 4), float(f))
            shatter_rim = 148.0 * C.smoothstep(float(C.EV["glass_shatter"]), 905.0, float(f)) * (1.0 - C.smoothstep(1015.0, 1125.0, float(f)))
            vap_l.data.energy = max(shatter_rim, 92.0 * st["vapor_op"]) * pre_ign
            vap_l.data.keyframe_insert("energy", frame=f)
    return cloud_obj


def _build_flash_ignition_front(col: Any, mats: dict[str, Any]) -> Any:
    """Asymmetric volcanic high-contrast AgX molten fire slamming flat on concrete wall + dark soot wrap (f=1340..1433 ONLY!)."""
    bm_core, bm_outer, bm_soot = bmesh.new(), bmesh.new(), bmesh.new()
    # Tight recessed incandescent fissures nestled inside fiery clefts (~15-20% bright core cracks, ZERO peach globe!)
    core_lobes = (
        (-0.08,  0.02,  0.04, (0.15, 0.22, 0.24), 4, 0.34, 3.8, 0.5),
        (-0.26, -0.06,  0.14, (0.18, 0.24, 0.26), 4, 0.36, 4.1, 1.9),
        (-0.14,  0.08,  0.34, (0.14, 0.20, 0.22), 4, 0.35, 4.3, 3.3),
    )
    for cx, cy, cz, s3, sub, amp, frq, sd in core_lobes:
        _add_cauliflower_lobe(bm_core, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=sd)
    # Asymmetric volcanic fire lobes slamming flat against concrete wall & licking dynamically upward along wall face
    outer_lobes = (
        (-0.02,  0.00,  0.02, (0.28, 0.58, 0.52), 4, 0.42, 3.2, 0.8),   # Wall-slammed central blast pancake
        (-0.04,  0.04,  0.48, (0.26, 0.50, 0.56), 4, 0.44, 3.5, 2.1),   # Tall upward-licking wall tongue
        (-0.06, -0.24,  0.76, (0.22, 0.36, 0.46), 4, 0.44, 3.9, 3.4),   # Asymmetric upper-left wall flame lick
        (-0.04,  0.32,  0.62, (0.22, 0.38, 0.44), 4, 0.42, 4.0, 4.7),   # Asymmetric upper-right wall lick
        (-0.34, -0.08,  0.06, (0.42, 0.48, 0.46), 4, 0.44, 3.6, 5.9),   # Mid volcanic billow punching outward
        (-0.62, -0.18,  0.16, (0.36, 0.42, 0.38), 4, 0.44, 4.1, 7.2),   # Asymmetric left-front erupting lobe
        (-0.24, -0.44, -0.08, (0.32, 0.38, 0.36), 4, 0.40, 4.2, 8.5),   # Lower-left lateral blast fold
        (-0.20,  0.44,  0.14, (0.30, 0.38, 0.38), 4, 0.40, 4.3, 9.8),   # Right lateral fire fold
        (-0.18,  0.02, -0.34, (0.30, 0.44, 0.32), 4, 0.38, 3.8, 11.1),  # Lower blast rebound above barrier
    )
    for cx, cy, cz, s3, sub, amp, frq, sd in outer_lobes:
        _add_cauliflower_lobe(bm_outer, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=sd)
    # Dark curling hydrocarbon soot plumes wrapping organically around fiery molten folds
    soot_wrap_lobes = (
        (-0.48, -0.34,  0.42, (0.34, 0.38, 0.38), 4, 0.42, 3.5, 1.3),
        (-0.16,  0.08,  0.92, (0.32, 0.44, 0.42), 4, 0.44, 3.4, 2.7),
        (-0.56,  0.22,  0.54, (0.34, 0.40, 0.38), 4, 0.42, 3.8, 4.1),
        (-0.74, -0.08,  0.34, (0.30, 0.36, 0.34), 4, 0.40, 4.0, 5.5),
        (-0.44, -0.42, -0.20, (0.30, 0.34, 0.30), 4, 0.38, 4.2, 6.9),
        (-0.28,  0.48,  0.44, (0.28, 0.36, 0.36), 4, 0.40, 3.9, 8.3),
    )
    for cx, cy, cz, s3, sub, amp, frq, sd in soot_wrap_lobes:
        _add_cauliflower_lobe(bm_soot, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=sd)
    # Slam wall-side vertices flat against concrete wall face (X_local <= 0.06 -> world X <= 6.18!)
    for bm_cur in (bm_core, bm_outer, bm_soot):
        for v in bm_cur.verts:
            if v.co.x > 0.055:
                v.co.x = 0.055 - 0.12 * (v.co.x - 0.055)

    front_obj = _finish_mesh(col, "VFX_Flash_Ignition_Front", bm_outer, mats["flash_tendrils"])
    core_obj = _finish_mesh(col, "VFX_Flash_Ignition_Core", bm_core, mats["flash_core"], parent=front_obj)
    soot_wrap_obj = _finish_mesh(col, "VFX_Flash_Soot_Wrap", bm_soot, mats["flash_soot_wrap"], parent=front_obj)
    front_obj.location = Vector((C.WALL_X - 0.08, 0.0, 1.48))
    f0, f1 = C.EV["wick_vapor_touch"] - 2, C.EV["fireball_ignite"] + 24
    for ob in (front_obj, core_obj, soot_wrap_obj):
        SA.keyframe_visibility(ob, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
    for f in range(f0, f1 + 1, 3):
        u = C.clamp((f - C.EV["wick_vapor_touch"]) / max(1.0, float(f1 - C.EV["wick_vapor_touch"])), 0.0, 1.0)
        sc_x, sc_yz = 0.44 + 0.96 * (u ** 0.62), 0.48 + 1.06 * (u ** 0.64)
        front_obj.scale = (sc_x, sc_yz, sc_yz * 1.08); front_obj.keyframe_insert("scale", frame=f)
        env = max(0.0, math.sin(math.pi * C.clamp(u, 0.0, 1.0))) ** 0.55
        for mk, pr in (("flash_tendrils", 0.095), ("flash_core", 0.110), ("flash_soot_wrap", 0.085)):
            _set_val(mats[mk], "Flash_Gain", 1.00 * env, frame=f)
            _set_val(mats[mk], "Flash_Phase", (f - f0) * pr, frame=f)
    return front_obj


def _build_flaming_fuel_droplets(col: Any, mats: dict[str, Any]) -> list[Any]:
    """32 fine fiery 4.5:1 fuel streaks (r=2.2..4.6mm) fading scale->0 when z<=0.04 (ZERO white asphalt pills)."""
    rng, drops, f0 = random.Random(211340), [], C.EV["wick_vapor_touch"] + 2
    imp = Vector((5.65, 0.0, 1.48))
    kfs = sorted(set(list(range(f0, C.TOTAL_FRAMES + 1, 8)) + [f0, C.EV["fireball_ignite"], C.TOTAL_FRAMES]))
    for i in range(32):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0022, 0.0044), matrix=Matrix.Diagonal((4.8, 0.70, 0.70, 1.0)))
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
    """High-contrast soot-carved AgX molten fireball + billowing black petroleum smoke + restrained 2000K fire lights."""
    fb_root = local_roots["fireball"]
    bm_fb, bm_core, bm_soot = bmesh.new(), bmesh.new(), bmesh.new()
    # 14 high-relief soot-carved turbulent fire lobes reaching cleanly to asphalt (Z <= -0.02m) — ZERO vanilla cotton cloud!
    fire_lobes = (
        (-0.08,  0.00,  0.06, (0.46, 0.54, 0.52), 4, 0.36, 3.4), ( 0.24,  0.00,  0.30, (0.42, 0.58, 0.60), 4, 0.38, 3.6),
        (-0.44, -0.34, -0.14, (0.40, 0.44, 0.44), 4, 0.36, 3.8), (-0.40,  0.36, -0.12, (0.40, 0.44, 0.44), 4, 0.36, 3.7),
        (-0.12, -0.54,  0.08, (0.36, 0.42, 0.46), 4, 0.37, 3.9), (-0.10,  0.56,  0.10, (0.36, 0.42, 0.48), 4, 0.37, 4.0),
        ( 0.28, -0.40,  0.52, (0.34, 0.46, 0.50), 4, 0.38, 4.1), ( 0.28,  0.42,  0.54, (0.34, 0.48, 0.50), 4, 0.38, 4.2),
        (-0.24,  0.04,  0.70, (0.44, 0.52, 0.54), 4, 0.39, 3.5), (-0.60, -0.04,  0.22, (0.38, 0.44, 0.44), 4, 0.36, 4.3),
        ( 0.34,  0.00,  0.90, (0.34, 0.50, 0.50), 4, 0.38, 3.8), (-0.28, -0.36, -0.52, (0.40, 0.44, 0.34), 4, 0.34, 4.5),
        (-0.24,  0.38, -0.50, (0.40, 0.44, 0.34), 4, 0.34, 4.6), (-0.16,  0.00, -0.58, (0.50, 0.60, 0.34), 4, 0.34, 3.3),
    )
    for idx, (cx, cy, cz, s3, sub, amp, frq) in enumerate(fire_lobes):
        _add_cauliflower_lobe(bm_fb, (cx, cy, cz), s3, subdiv=sub, amp=amp, freq=frq, seed=idx * 1.41 + 0.5)
    fb_obj = _finish_mesh(col, "VFX_Molotov_Fireball_Cluster", bm_fb, mats["fireball"], parent=fb_root)
    f_fb_start = C.EV["fireball_ignite"] - 18  # f=1391
    SA.keyframe_visibility(fb_obj, ((f_fb_start, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    for idx, (cx, cy, cz, s3) in enumerate((
        (-0.04, 0.00, 0.02, (0.28, 0.34, 0.32)), (0.18, 0.00, 0.24, (0.24, 0.36, 0.34)),
        (-0.18, -0.14, -0.26, (0.24, 0.28, 0.24)), (0.04, 0.00, -0.42, (0.30, 0.36, 0.24)),
    )):
        _add_cauliflower_lobe(bm_core, (cx, cy, cz), s3, subdiv=3, amp=0.28, freq=3.5 + 0.2 * idx, seed=idx * 2.1 + 0.3)
    fb_core_obj = _finish_mesh(col, "VFX_Molotov_Fireball_Core", bm_core, mats["fireball_core"], parent=fb_root)
    SA.keyframe_visibility(fb_core_obj, ((f_fb_start, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    soot_root = bpy.data.objects.new("VFX_Fireball_Soot_Root", None)
    soot_root.empty_display_type, soot_root.empty_display_size = "PLAIN_AXES", 0.10
    soot_root.parent = fb_root; col.objects.link(soot_root)
    # Billowing optically dense black petroleum smoke rising ABOVE 1368 & 1485 fireballs (clear of wall stencil!)
    soot_lobes = (
        (-0.36,  0.04, 1.06, (0.54, 0.60, 0.52), 0.36, 3.1), ( 0.02,  0.34, 1.18, (0.46, 0.52, 0.48), 0.36, 3.4),
        (-0.26, -0.34, 1.12, (0.44, 0.50, 0.46), 0.35, 3.6), (-0.62, -0.26, 0.88, (0.42, 0.46, 0.42), 0.34, 3.8),
        (-0.56,  0.36, 0.90, (0.42, 0.46, 0.42), 0.34, 4.0), (-0.28,  0.10, 1.52, (0.54, 0.62, 0.54), 0.37, 3.2),
        (-0.60, -0.14, 1.44, (0.46, 0.50, 0.48), 0.35, 3.7), (-0.50,  0.28, 1.48, (0.46, 0.50, 0.48), 0.35, 3.9),
        (-0.18,  0.14, 1.90, (0.52, 0.58, 0.52), 0.38, 3.5), (-0.78,  0.02, 1.18, (0.44, 0.50, 0.46), 0.34, 4.2),
        (-0.46, -0.06, 1.98, (0.48, 0.54, 0.48), 0.37, 3.6), (-0.08, -0.24, 1.62, (0.44, 0.50, 0.46), 0.35, 3.8),
    )
    for idx, (cx, cy, cz, s3, amp, frq) in enumerate(soot_lobes):
        _add_cauliflower_lobe(bm_soot, (cx, cy, cz), s3, subdiv=4, amp=amp, freq=frq, seed=idx * 1.73 + 2.1)
    soot_obj = _finish_mesh(col, "VFX_Fireball_Soot_Plumes", bm_soot, mats["fireball_soot"], parent=soot_root)
    f_soot_start = C.EV["wick_vapor_touch"] + 8  # f=1350: visible rising black petroleum smoke already on f=1368!
    SA.keyframe_visibility(soot_obj, ((f_soot_start, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    drops = _build_flaming_fuel_droplets(col, mats)

    fb_light = lights.get("fireball_practical")
    fb_ground = lights.get("fireball_ground_fill")
    fb_yard = lights.get("fireball_yard_bounce")
    kfs = sorted(set([1, C.EV["glass_shatter"], 960, 1215, C.EV["wick_vapor_touch"], f_soot_start, 1368] + list(range(C.EV["wick_vapor_touch"], C.TOTAL_FRAMES + 1, 6)) + [
        C.EV["fireball_ignite"], C.EV["wall_gel_burn"], 1485, C.TOTAL_FRAMES,
    ]))
    for f in kfs:
        fb = C.fireball_and_wall_burn_state(float(f))
        u_drop = C.smoothstep(float(f_fb_start), float(C.EV["fireball_ignite"] + 34), float(f))
        fb_x, fb_z = C.lerp(5.58, 5.26, u_drop), C.lerp(1.36, 0.72, u_drop)
        sc_xy = C.clamp(0.42 + 0.72 * fb["fireball_r_m"], 0.36, 1.22)
        sc_z = C.clamp(0.40 + 0.72 * fb["fireball_r_m"], 0.36, 1.18)
        fb_root.location, fb_root.scale = Vector((fb_x, 0.0, fb_z)), (sc_xy, sc_xy, sc_z)
        fb_root.rotation_euler = Euler((0.0, 0.0, 0.05 * math.sin(f * 0.032)), "XYZ")
        for prop in ("location", "scale", "rotation_euler"): fb_root.keyframe_insert(prop, frame=f)
        u_soot = C.smoothstep(float(f_soot_start), float(C.TOTAL_FRAMES), float(f))
        soot_root.location = Vector((-0.26 * u_soot, 0.05 * u_soot, C.lerp(-0.12, 0.42, u_soot)))
        soot_root.scale = (0.58 + 0.66 * u_soot, 0.58 + 0.66 * u_soot, 0.62 + 0.68 * u_soot)
        soot_root.keyframe_insert("location", frame=f); soot_root.keyframe_insert("scale", frame=f)
        fb_ramp = C.smoothstep(float(f_fb_start), float(C.EV["fireball_ignite"] + 16), float(f))
        _set_val(mats["fireball"], "Fire_Phase", max(0.0, (f - C.EV["wick_vapor_touch"]) * 0.075), frame=f)
        _set_val(mats["fireball"], "Fire_Emission", max(0.0, fb["emission"] * fb_ramp), frame=f)
        _set_val(mats["fireball_core"], "Fire_Phase", max(0.0, (f - C.EV["wick_vapor_touch"]) * 0.090), frame=f)
        _set_val(mats["fireball_core"], "Fire_Emission", max(0.0, 0.92 * fb["emission"] * fb_ramp), frame=f)
        _set_val(mats["fireball_soot"], "Soot_Phase", max(0.0, (f - C.EV["wick_vapor_touch"]) * 0.062), frame=f)
        _set_val(mats["fireball_soot"], "Soot_Opacity", 0.96 * C.smoothstep(float(f_soot_start), float(C.EV["fireball_ignite"] + 24), float(f)), frame=f)
        wet_w = 1.0 * C.smoothstep(float(C.EV["glass_shatter"]), float(C.EV["glass_shatter"] + 12), float(f))
        puddle_w = C.smoothstep(float(C.EV["mist_atomize"] - 10), float(C.EV["mist_atomize"] + 36), float(f))
        _set_val(mats["concrete_target_wall"], "Wet_Mask", wet_w, frame=f)
        _set_val(mats["concrete_apron"], "Fuel_Puddle_Wet", puddle_w, frame=f)
        _set_val(mats["asphalt_pad"], "Fuel_Puddle_Wet", puddle_w, frame=f)
        _set_val(mats["concrete_target_wall"], "Scorch_Mask", C.smoothstep(float(C.EV["wick_vapor_touch"] + 14), float(C.EV["wall_gel_burn"] + 15), float(f)), frame=f)
        # 70-82% reduced deep fire-orange (2000K) practical lights so Jersey barriers cast crisp nocturnal shadows & asphalt stays dark!
        u_flash = C.smoothstep(float(C.EV["wick_vapor_touch"]), float(C.EV["wick_vapor_touch"] + 28), float(f))
        u_boom = C.smoothstep(float(C.EV["fireball_ignite"] - 12), float(C.EV["fireball_ignite"] + 36), float(f))
        p_env = 0.42 * u_flash + 0.58 * u_boom
        decay = 1.0 - 0.12 * C.smoothstep(float(C.EV["fireball_ignite"] + 42), float(C.TOTAL_FRAMES), float(f))
        flk = 0.94 + 0.06 * math.sin(f * 0.72)
        if fb_light is not None:
            fb_light.location = Vector((C.lerp(5.18, 4.78, u_drop), -0.30, C.lerp(1.52, 1.38, u_drop)))
            fb_light.keyframe_insert("location", frame=f)
            fb_light.data.energy = 340.0 * p_env * decay * flk
            fb_light.data.keyframe_insert("energy", frame=f)
        if fb_ground is not None:
            fb_ground.data.energy = 460.0 * p_env * decay * flk
            fb_ground.data.keyframe_insert("energy", frame=f)
        if fb_yard is not None:
            fb_yard.data.energy = 310.0 * p_env * decay * flk
            fb_yard.data.keyframe_insert("energy", frame=f)
    return {"fireball_cluster": fb_obj, "fireball_core": fb_core_obj, "soot_plumes": soot_obj, "flaming_drops": drops}


def _build_wall_rivulets_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Fierce orange-crimson liquid fire sheets streaking down concrete wall to Z=-0.02m + 42 ballistic sparks."""
    rng, bm = random.Random(211453), bmesh.new()
    plume_specs = (
        (C.WALL_X - 0.24, -0.88, 0.16, (0.22, 0.34, 0.34), 0.32, 3.2),
        (C.WALL_X - 0.22, -0.44, 0.14, (0.24, 0.38, 0.36), 0.34, 3.4),
        (C.WALL_X - 0.22,  0.04, 0.14, (0.25, 0.42, 0.38), 0.33, 3.1),
        (C.WALL_X - 0.22,  0.48, 0.16, (0.24, 0.38, 0.36), 0.34, 3.5),
        (C.WALL_X - 0.24,  0.88, 0.18, (0.22, 0.34, 0.34), 0.32, 3.6),
        (C.WALL_X - 0.26, -0.72, 0.68, (0.24, 0.38, 0.44), 0.35, 3.7),
        (C.WALL_X - 0.24, -0.24, 0.72, (0.26, 0.42, 0.46), 0.34, 3.3),
        (C.WALL_X - 0.24,  0.26, 0.74, (0.26, 0.42, 0.46), 0.34, 3.8),
        (C.WALL_X - 0.26,  0.72, 0.70, (0.24, 0.36, 0.42), 0.35, 3.9),
        (C.WALL_X - 0.28, -0.48, 1.32, (0.24, 0.36, 0.42), 0.36, 4.0),
        (C.WALL_X - 0.26,  0.00, 1.38, (0.26, 0.42, 0.46), 0.36, 3.5),
        (C.WALL_X - 0.28,  0.50, 1.34, (0.24, 0.36, 0.42), 0.36, 4.1),
        (C.WALL_X - 0.30, -0.22, 1.88, (0.22, 0.32, 0.34), 0.36, 4.2),
        (C.WALL_X - 0.30,  0.24, 1.90, (0.22, 0.32, 0.34), 0.36, 4.3),
    )
    for idx, (cx, cy, cz, s3, amp, frq) in enumerate(plume_specs):
        _add_cauliflower_lobe(bm, (cx, cy, cz), s3, subdiv=4, amp=amp, freq=frq, seed=idx * 1.57 + 0.9)
    riv_obj = _finish_mesh(col, "VFX_Wall_Fire_Rivulets", bm, mats["wall_fire_rivulet"])
    f_fire0 = C.EV["wick_vapor_touch"] + 12  # Strictly f=1354: ZERO wall fire before ignition!
    SA.keyframe_visibility(riv_obj, ((f_fire0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set([1, 1215, C.EV["wick_vapor_touch"], f_fire0] + list(range(f_fire0, C.TOTAL_FRAMES + 1, 6)) + [C.EV["fireball_ignite"], C.TOTAL_FRAMES])):
        _set_val(mats["wall_fire_rivulet"], "Wall_Burn_Gain", 0.96 * C.fireball_and_wall_burn_state(float(f))["wall_gel_burn"], frame=f)
        _set_val(mats["wall_fire_rivulet"], "Fire_Phase", max(0.0, (f - f_fire0) * 0.068), frame=f)

    pool_fire = HMFV.build_asphalt_pool_fire(col, mats)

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
    return {"rivulets": riv_obj, "pool_fire": pool_fire, "sparks": sparks}


def build_molotov_fire_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    """Assemble backlit vapor puffs, incandescent vapor flash, grounded multi-shell fireball, wall/pool fire & sparks."""
    return {
        "vapor_cloud": _build_vapor_cloud_puffs(col, mats, local_roots, lights),
        "flash_front": _build_flash_ignition_front(col, mats),
        "fireball_vfx": _build_fireball_cluster(col, mats, local_roots, lights),
        "wall_vfx": _build_wall_rivulets_and_sparks(col, mats),
    }
