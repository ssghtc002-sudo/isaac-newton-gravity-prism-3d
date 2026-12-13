"""hero_c4_beat4a_fx.py — Beat-4A-Only Grounded Stem, Asymmetric Dust Walls, Varied Sparks & FG Shockwave Grit (<= 350 lines).

ALL objects created in this module are strictly hidden by `f=1538..1544` so Beats 1-3 & Beat 4B (`1548`/`1650`) stay 100% locked.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _make_volume_sphere(col: Any, name: str, mat: Any, parent: Any, loc: VEC3, proto_me: Any = None) -> tuple[Any, Any]:
    """Create a closed `subdiv=3` billowing unit cloud shell (reuses `proto_me` for fast Cycles sync)."""
    if proto_me is None:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            d = v.co.normalized()
            b1 = 0.095 * math.sin(d.x * 4.2 + d.z * 3.6) * math.cos(d.y * 4.0 - d.z * 2.9)
            b2 = 0.045 * math.sin(d.x * 8.4 - d.y * 7.8 + d.z * 6.2)
            v.co = d * (1.0 + b1 + b2)
        me = bpy.data.meshes.new(f"{name}_Proto")
        if mat is not None:
            me.materials.append(mat)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    else:
        me = proto_me
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.parent = Vector(loc), parent
    col.objects.link(obj)
    return obj, me


def build_detonation_burst_sparks(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """52 Beat-4A varied-thickness molten sparks with hotter amber-orange tails (hidden by f<=1538 -> ZERO impact on 1548/1650)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0046, radius2=0.0007, depth=0.096)
    me = bpy.data.meshes.new("VFX_Detonation_Spark_Proto")
    sp_mat = mats.get("detonation_burst_sparks") or mats.get("ibeam_shear_sparks")
    if sp_mat is not None:
        me.materials.append(sp_mat)
    bm.to_mesh(me)
    bm.free()

    # Wide organic thickness spectrum: ultra-fine hairline needles -> medium ribbons -> hot thick molten slag streaks
    thick_table = (0.48, 0.74, 1.15, 1.62, 2.25, 0.60, 1.38, 1.92, 0.54, 0.96, 1.80)
    sparks: list[Any] = []
    for idx in range(52):
        sp = bpy.data.objects.new(f"VFX_Detonation_Spark_{idx:02d}", me)
        sp.parent = root
        col.objects.link(sp)
        is_low = idx >= 30
        if not is_low:
            f0 = 1380 + (idx % 9) * 2
            f1 = min(1536, f0 + 96 + (idx % 5) * 10)
            ang = -0.18 + (idx / 29.0) * (math.pi + 0.36) + 0.09 * math.sin(idx * 2.7)
            spd = 3.6 + (idx % 6) * 0.74
            vx, vz = spd * math.cos(ang), spd * math.sin(ang) + 0.90
            vy = -(2.4 + (idx % 5) * 0.58)
            o_pt = Vector((0.40 * math.cos(ang), -0.42 - 0.14 * (idx % 3), 1.16 + 0.34 * math.sin(ang)))
        else:
            j = idx - 30
            f0 = 1378 + (j % 9) * 2
            f1 = min(1538, f0 + 102 + (j % 4) * 10)
            side = -1.0 if (j % 2 == 0) else 1.0
            vx = side * (1.7 + (j % 6) * 0.64)
            vy = -(2.7 + (j % 5) * 0.68)
            vz = -0.55 + (j % 5) * 0.62
            o_pt = Vector((side * (0.24 + 0.10 * (j % 4)), -0.44 - 0.12 * (j % 3), 0.72 + 0.14 * (j % 3)))
        xy_mul = thick_table[idx % len(thick_table)]
        len_mul = 0.62 + 1.18 * (((idx * 3) % 7) / 6.0)
        key_fs = sorted(set(list(range(f0, f1 + 1, 6)) + [f for f in range(1392, 1405, 2) if f0 <= f <= f1] + [f1]))
        for f in key_fs:
            t = (f - f0) / float(C.FPS)
            z_raw = o_pt.z + vz * t - 4.85 * t * t
            z_p = z_raw if z_raw >= 0.035 else (0.035 + abs(z_raw - 0.035) * 0.24)
            sp.location = Vector((o_pt.x + vx * t, o_pt.y + vy * t, max(0.032, z_p)))
            vel = Vector((vx, vy, (vz - 9.70 * t) if z_raw >= 0.035 else abs(vz - 9.70 * t) * 0.24))
            if vel.length > 1e-4:
                sp.rotation_euler = vel.normalized().to_track_quat("Z", "X").to_euler("XYZ")
            sc = 1.0 - 0.36 * C.clamp((f - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            sp.scale = (sc * xy_mul, sc * xy_mul, sc * len_mul)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("rotation_euler", frame=f)
            sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(f0, f1)], C.TOTAL_FRAMES)
        sparks.append(sp)
    return sparks


def build_beat4a_dust_and_collar(col: Any, mats: dict[str, Any], root: Any, f_det: int, key_fs: list[int]) -> tuple[list[Any], list[Any]]:
    """Asymmetric turbulent billowing concrete-dust collar (tall left-center surge + low right skirt) + grounded charred stem (hidden f=1545)."""
    # Asymmetric billowing lobes extending flush below Z=0 (-0.12..-0.20m) -> ZERO curved bottom floating gap, ZERO left/right mirror symmetry!
    dust_specs = (
        (-1.38, -0.34, 0.36, (0.66, 0.54, 0.56)),  # Far-left rolling shoulder
        (-1.02, -0.62, 0.62, (0.76, 0.58, 0.80)),  # Left-center TALL violent billowing surge
        (-0.62, -0.34, 0.58, (0.64, 0.54, 0.74)),  # Left-inner flank surge bridging into dark smoke
        (-0.54, -1.16, 0.22, (0.56, 0.48, 0.38)),  # Front-left low skimming lip (keeps center charred stem open)
        ( 0.48, -1.20, 0.20, (0.56, 0.48, 0.36)),  # Front-right low skimming lip
        ( 0.90, -0.78, 0.30, (0.68, 0.54, 0.42)),  # Right-mid lower fast-rolling ragged ground skirt
        ( 1.42, -0.44, 0.26, (0.64, 0.52, 0.36)),  # Right-outer lower skirt (leaves Drum_E1 upper half clear, blocks base solidly)
    )
    # 4-lobe grounded dark charred soot blast stem anchored flush at Z=-0.24..0.0 across x=35%..65%, bridging fireball belly -> pad!
    collar_specs = (
        (-0.46, -0.38, 0.36, (0.62, 0.56, 0.60)),
        ( 0.00, -0.50, 0.40, (0.72, 0.58, 0.64)),
        ( 0.46, -0.36, 0.34, (0.60, 0.54, 0.56)),
        (-0.08, -0.22, 0.62, (0.68, 0.56, 0.52)),
    )
    dust_lobes, collar_lobes, me_d, me_c = [], [], None, None
    for i, (cx, cy, cz, _) in enumerate(dust_specs):
        ob, me_d = _make_volume_sphere(col, f"VFX_Beat4A_Dust_Lobe_{i:02d}", mats.get("beat4a_ground_dust"), root, (cx, cy, cz), me_d)
        ob.rotation_euler = Euler((0.18 * (i % 3 - 1), 0.14 * ((i + 1) % 3 - 1), i * 1.15), "XYZ")
        SA.keyframe_visibility(ob, [(f_det, 1544)], C.TOTAL_FRAMES)
        dust_lobes.append(ob)
    for i, (cx, cy, cz, _) in enumerate(collar_specs):
        ob, me_c = _make_volume_sphere(col, f"VFX_Beat4A_Base_Soot_Collar_{i:02d}", mats.get("beat4a_base_collar"), root, (cx, cy, cz), me_c)
        ob.rotation_euler = Euler((0.12 * (i % 2), -0.10 * i, i * 1.45), "XYZ")
        SA.keyframe_visibility(ob, [(f_det, 1544)], C.TOTAL_FRAMES)
        collar_lobes.append(ob)
    for f in key_fs:
        g_rad = 0.34 + 0.66 * C.smoothstep(float(f_det), 1398.0, float(f)) + 0.16 * C.smoothstep(1398.0, 1525.0, float(f))
        g_sc = 0.46 + 0.54 * C.smoothstep(float(f_det), 1396.0, float(f)) + 0.14 * C.smoothstep(1396.0, 1525.0, float(f))
        for ob, (cx, cy, cz, sc) in zip(dust_lobes, dust_specs):
            ob.location = Vector((cx * g_rad, cy * g_rad, cz * g_sc))
            ob.scale = (sc[0] * g_sc, sc[1] * g_sc, sc[2] * g_sc)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
        c_sc = 0.52 + 0.48 * C.smoothstep(float(f_det), 1394.0, float(f)) + 0.08 * C.smoothstep(1394.0, 1520.0, float(f))
        for ob, (cx, cy, cz, sc) in zip(collar_lobes, collar_specs):
            ob.location = Vector((cx * (0.68 + 0.32 * c_sc), cy, cz * c_sc))
            ob.scale = (sc[0] * c_sc, sc[1] * c_sc, sc[2] * c_sc)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
    return dust_lobes, collar_lobes


def build_beat4a_fg_grit_and_wisps(col: Any, mats: dict[str, Any], root: Any, f_det: int, protos: list[Any]) -> list[Any]:
    """36 dark radial gravel chips + 6 ground-hugging warm-grey concrete-dust tongues across lower foreground pad (Y~70-80%, hidden f=1538)."""
    out: list[Any] = []
    # 36 dark backlit angular gravel chips skimming violently outward across Y=-1.45..-2.95m (screenY=72%..82%)
    for i in range(36):
        ch = bpy.data.objects.new(f"VFX_Beat4A_FG_Gravel_{i:02d}", protos[i % len(protos)])
        ch.parent = root
        col.objects.link(ch)
        u_row = (i % 9) / 8.0
        u_col = (i // 9) / 3.0
        y_98 = -1.45 - 1.48 * u_row - 0.12 * math.sin(i * 3.7)
        x_98 = (-1.08 + 2.16 * ((u_col + 0.14 * ((i % 3) - 1)) % 1.0)) * (0.74 + 0.26 * (1.0 - u_row)) + 0.18 * math.cos(i * 2.3)
        z_98 = 0.016 + 0.085 * ((i % 5) / 4.0)
        rad_v = Vector((x_98, y_98, 0.0)).normalized()
        spd = 2.4 + (i % 6) * 0.45
        vx, vy, vz = rad_v.x * spd, rad_v.y * spd, 0.18 + 0.14 * (i % 3)
        sc = 0.14 + 0.18 * ((i % 5) / 4.0)
        ch.scale = (sc, sc * (0.62 + 0.22 * (i % 2)), sc * (0.44 + 0.22 * ((i + 1) % 2)))
        f0 = f_det + 4 + (i % 6)
        dt98 = (1398.0 - float(f0)) / float(C.FPS)
        ox, oy = x_98 - vx * dt98, y_98 - vy * dt98
        for f in sorted(set(list(range(f0, 1539, 10)) + [1394, 1396, 1398, 1400, 1402, 1538])):
            t = max(0.0, (float(f) - float(f0)) / float(C.FPS))
            z_p = max(0.012, z_98 + vz * (t - dt98) - 2.4 * ((t - dt98) ** 2))
            ch.location = Vector((ox + vx * t, oy + vy * t, z_p))
            ch.rotation_euler = Euler((t * (6.5 + i % 5), t * (5.2 - i % 4), t * (7.1 + i % 3)), "XYZ")
            ch.keyframe_insert("location", frame=f)
            ch.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ch, [(f0, 1538)], C.TOTAL_FRAMES)
        out.append(ch)

    # 6 elongated radial ground-hugging concrete-dust tongues skimming forward across y=70%..79.5% (clear of subtitles, hidden f=1538)
    wisp_mat = mats.get("beat4a_fg_wisp")
    bm_w = bmesh.new()
    bmesh.ops.create_icosphere(bm_w, subdivisions=3, radius=1.0)
    for v in bm_w.verts:
        v.co = Vector((v.co.x, v.co.y, max(-0.24, v.co.z) * 0.62))
    me_w = bpy.data.meshes.new("VFX_Beat4A_FG_Dust_Wisp_Proto")
    if wisp_mat is not None:
        me_w.materials.append(wisp_mat)
    bm_w.to_mesh(me_w)
    bm_w.free()
    for p in me_w.polygons:
        p.use_smooth = True

    wisp_specs = (
        (-0.82, -1.68, 0.05, (0.34, 0.68, 0.16),  22.0), (-0.22, -2.06, 0.04, (0.38, 0.78, 0.14),   6.0),
        ( 0.44, -1.92, 0.05, (0.36, 0.74, 0.15), -16.0), ( 0.94, -1.62, 0.06, (0.32, 0.64, 0.16), -26.0),
        (-0.48, -2.32, 0.04, (0.32, 0.58, 0.12),  14.0), ( 0.22, -2.38, 0.04, (0.34, 0.60, 0.12),  -8.0),
    )
    for j, (wx, wy, wz, sc, yaw) in enumerate(wisp_specs):
        ob = bpy.data.objects.new(f"VFX_Beat4A_FG_Dust_Wisp_{j:02d}", me_w)
        ob.parent = root
        col.objects.link(ob)
        for f in (f_det, 1380, 1398, 1435, 1485, 1538):
            u = C.smoothstep(float(f_det), 1398.0, float(f))
            u2 = C.smoothstep(1398.0, 1538.0, float(f))
            rad_k = 0.55 + 0.45 * u + 0.22 * u2
            sc_k = 0.50 + 0.50 * u + 0.18 * u2
            ob.location = Vector((wx * rad_k, wy * rad_k, wz))
            ob.scale = (sc[0] * sc_k, sc[1] * sc_k, sc[2] * sc_k)
            ob.rotation_euler = Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f_det, 1538)], C.TOTAL_FRAMES)
        out.append(ob)
    return out
