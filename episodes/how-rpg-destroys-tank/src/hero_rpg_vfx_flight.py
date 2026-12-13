"""hero_rpg_vfx_flight.py — Beat 1-2 Flight VFX: High-Subdiv Muzzle Collar Blast, Venturi Backblast & Displaced Sustainer Jets."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import rpg_contract as C
import studio_animation as SA


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_smooth_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if mesh.polygons:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    return link_obj(col, bpy.data.objects.new(name, mesh), parent)


def build_displaced_plume_x(
    name: str, profile: list[tuple[float, float]], mat: Any, col: Any, parent: Any,
    segs: int = 28, disp_amp: float = 0.0, seed: float = 0.0,
) -> Any:
    """Open lathe along X with organic multi-frequency radial/lateral flame displacement."""
    bm = bmesh.new()
    n_p = max(1, len(profile) - 1)
    rings = []
    for i, (x, r) in enumerate(profile):
        u = i / n_p
        row = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            wob = lat_y = lat_z = 0.0
            if disp_amp > 0.0:
                env = math.sin(math.pi * min(1.0, u * 1.05))
                wob = disp_amp * env * (0.55 * math.sin(u * 14.0 + ang * 3.0 + seed) + 0.35 * math.cos(u * 23.0 - ang * 5.0 + seed * 1.7) + 0.25 * math.sin(u * 37.0 + ang * 7.0))
                lat_y = disp_amp * 0.65 * (u ** 1.4) * math.sin(u * 9.0 + seed)
                lat_z = disp_amp * 0.65 * (u ** 1.4) * math.cos(u * 11.0 - seed)
            rr = max(0.0005, r + wob)
            row.append(bm.verts.new((x, rr * math.cos(ang) + lat_y, rr * math.sin(ang) + lat_z)))
        rings.append(row)
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    return make_smooth_obj(name, bm, mat, col, parent)


def add_point_light(col: Any, name: str, loc: tuple[float, float, float], color: tuple[float, float, float], radius: float, parent: Any = None) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    return link_obj(col, obj, parent)


def build_spark_needle(name: str, mat: Any, col: Any, parent: Any, length: float = 0.022, rad: float = 0.00075) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=0.00014, depth=length, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    return make_smooth_obj(name, bm, mat, col, parent)


def build_booster_vfx(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Dynamic forward-swept booster flame tongues + dark gunsmoke collar (ZERO cauliflower torus!) + 36 sparks + Venturi backblast."""
    f0, f_exit = int(C.EV["booster_fire"]), int(C.EV["tube_exit"])
    win = [(f0 - 1, f_exit + 36)]

    # 8 asymmetric forward-swept jagged flame tongues erupting outward around narrow warhead waist (keeps olive bulb crisp!)
    bm_tongues = bmesh.new()
    n_tongues, n_len, n_ring = 8, 12, 10
    for i in range(n_tongues):
        base_th = 2.0 * math.pi * (i / n_tongues) + 0.18 * math.sin(i * 2.7)
        t_len = 0.072 + 0.044 * ((i * 5 + 1) % 4) / 3.0
        flare_ang = math.radians(38.0 + 18.0 * ((i * 3) % 4) / 3.0)
        r_max = 0.015 + 0.007 * ((i * 7) % 3) / 2.0
        dir_x, dir_r = math.cos(flare_ang), math.sin(flare_ang)
        rings = []
        for k in range(n_len):
            u = k / (n_len - 1)
            cx = -0.004 + t_len * dir_x * (u ** 0.92)
            cr = 0.025 + t_len * dir_r * (u ** 0.85) + 0.008 * math.sin(u * 9.0 + i * 1.9) * u
            rad = r_max * (0.45 + 0.85 * math.sin(math.pi * (u ** 0.72))) * (1.0 - 0.72 * u)
            row = []
            for s in range(n_ring):
                phi = 2.0 * math.pi * s / n_ring
                w = 1.0 + 0.24 * math.sin(phi * 3.0 + u * 11.0 + i)
                dr = rad * w * math.cos(phi)
                dt = rad * w * 0.78 * math.sin(phi)
                th = base_th + dt / max(0.018, cr)
                rr = max(0.022, cr + dr)
                row.append(bm_tongues.verts.new((cx + 0.004 * math.sin(phi * 2.0 + i), rr * math.cos(th), rr * math.sin(th))))
            rings.append(row)
        for k in range(n_len - 1):
            for s in range(n_ring):
                sn = (s + 1) % n_ring
                bm_tongues.faces.new((rings[k][s], rings[k][sn], rings[k + 1][sn], rings[k + 1][s]))
    muzzle_flash = make_smooth_obj("VFX_Booster_MuzzleFlash", bm_tongues, mats["booster_flame"], col, root)
    muzzle_flash.location = Vector((C.LAUNCHER_MUZZLE_X, 0.0, 0.0))

    rear_prof = [(C.lerp(0.0, -0.88, k / 15.0), 0.036 + 0.105 * math.sin(math.pi * (k / 15.0) ** 0.72)) for k in range(16)]
    rear_flame = build_displaced_plume_x("VFX_Booster_Backblast", rear_prof, mats["booster_flame"], col, root, segs=32, disp_amp=0.024, seed=1.3)
    rear_flame.location = Vector((C.LAUNCHER_REAR_X, 0.0, 0.0))

    # Dark volcanic gunsmoke collar hugging muzzle behind the forward flame tongues
    smoke_prof = [(C.lerp(-0.035, 0.095, k / 11.0), 0.032 + 0.068 * math.sin(math.pi * (k / 11.0) ** 0.75)) for k in range(12)]
    muzzle_dust = build_displaced_plume_x("VFX_Booster_MuzzleDust", smoke_prof, mats.get("gunsmoke_collar", mats["dust_wisp"]), col, root, segs=28, disp_amp=0.016, seed=2.7)
    muzzle_dust.location = Vector((C.LAUNCHER_MUZZLE_X, 0.0, 0.0))

    light = add_point_light(col, "Light_Booster_Flash", (C.LAUNCHER_MUZZLE_X + 0.04, -0.10, 0.04), (1.0, 0.44, 0.06), 0.08, root)
    for o in (muzzle_flash, rear_flame, muzzle_dust):
        SA.keyframe_visibility(o, win, total_frames=C.TOTAL_FRAMES)

    m_sparks: list[Any] = []
    for i in range(36):
        h1 = math.sin(i * 12.9898 + 4.1) * 43758.5453
        h2 = math.sin(i * 78.233 + 1.7) * 24634.6345
        r1, r2 = h1 - math.floor(h1), h2 - math.floor(h2)
        ang, elev = (r1 - 0.5) * 2.4, (r2 - 0.5) * 2.1
        spk = build_spark_needle(f"VFX_Booster_Spark_{i:02d}", mats["spark_amber"], col, root, length=0.014 + 0.024 * r1, rad=0.0005 + 0.0006 * r2)
        SA.keyframe_visibility(spk, [(f0, f0 + 34)], total_frames=C.TOTAL_FRAMES)
        vx, vy, vz = 0.14 + 0.28 * r1, -0.05 + 0.14 * math.sin(ang), 0.24 * math.sin(elev)
        spk.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for f in range(f0, f0 + 36, 2):
            u = C.clamp((f - f0) / 24.0, 0.0, 1.0)
            spk.location = Vector((C.LAUNCHER_MUZZLE_X + 0.01 + vx * (0.20 + 0.80 * u), vy * u, 0.025 * math.sin(elev) + vz * (0.20 + 0.80 * u) - 0.035 * u * u))
            spk.keyframe_insert("location", frame=f)
        m_sparks.append(spk)

    for f in range(f0 - 2, f_exit + 38, 2):
        amp = C.booster_plume_intensity(float(f))
        s = max(0.05, amp)
        mb = amp * (1.0 - 0.72 * C.smoothstep(f0 + 10.0, f0 + 54.0, float(f)))
        muzzle_flash.scale = Vector((0.35 + 0.78 * mb, 0.40 + 0.72 * mb, 0.40 + 0.72 * mb))
        rear_flame.scale = Vector((0.35 + 0.85 * s, 0.45 + 0.65 * s, 0.45 + 0.65 * s))
        muzzle_dust.scale = Vector((0.40 + 0.85 * s, 0.45 + 0.85 * s, 0.45 + 0.85 * s))
        for o in (muzzle_flash, rear_flame, muzzle_dust):
            o.keyframe_insert("scale", frame=f)
        light.data.energy = 38.0 * mb
        light.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((muzzle_flash, rear_flame, muzzle_dust, light.data, *m_sparks), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"muzzle_flash": muzzle_flash, "rear_flame": rear_flame, "muzzle_dust": muzzle_dust, "light": light, "sparks": m_sparks}


def build_sustainer_vfx(col: Any, mats: dict[str, Any], spin_pivot: Any) -> dict[str, Any]:
    """6 canted sustainer jets: 3-4 crisp throat Mach diamonds -> organically displaced curling amber flames + smoke + 26 sparks."""
    f0, f_hit = int(C.EV["sustainer_ignite"]), int(C.EV["nose_impact"])
    win = [(f0 - 1, f_hit + 10)]
    sus_root = link_obj(col, bpy.data.objects.new("VFX_Sustainer_Root", None), spin_pivot)
    sus_root.location = Vector((C.SUSTAINER_NOZZLE_LOCAL_X, 0.0, 0.0))

    plumes: list[Any] = []
    core_prof = [(C.lerp(0.0, -0.42, k / 13.0), 0.0052 + 0.0068 * math.sin(math.pi * (k / 13.0) ** 0.65) * math.exp(-1.4 * k / 13.0)) for k in range(14)]
    env_prof = [(C.lerp(0.0, -0.64, k / 15.0), 0.0072 + 0.0175 * math.sin(math.pi * (k / 15.0) ** 0.72)) for k in range(16)]
    for i in range(6):
        piv = link_obj(col, bpy.data.objects.new(f"VFX_SusJet_Pivot_{i}", None), sus_root)
        piv.matrix_basis = Matrix.Rotation(math.radians(i * 60.0 + 30.0), 4, "X") @ Matrix.Translation((0.0, 0.0, 0.022)) @ Matrix.Rotation(math.radians(22.0), 4, "Y")
        for o in (
            build_displaced_plume_x(f"VFX_Sustainer_Core_{i}", core_prof, mats["sustainer_core"], col, piv, 24, disp_amp=0.0024, seed=i * 1.9),
            build_displaced_plume_x(f"VFX_Sustainer_Jet_{i}", env_prof, mats["sustainer_jet"], col, piv, 24, disp_amp=0.0085, seed=i * 2.7 + 0.5),
        ):
            SA.keyframe_visibility(o, win, total_frames=C.TOTAL_FRAMES)
            plumes.append(o)

    trail_in = build_displaced_plume_x("VFX_Sustainer_SmokeInner", [(-0.06, 0.032), (-0.38, 0.082), (-0.95, 0.135), (-1.55, 0.105)], mats["dust_wisp"], col, sus_root, 24, disp_amp=0.014, seed=4.1)
    trail_out = build_displaced_plume_x("VFX_Sustainer_SmokeOuter", [(-0.18, 0.052), (-0.62, 0.125), (-1.28, 0.180), (-1.95, 0.135)], mats["dust_wisp"], col, sus_root, 24, disp_amp=0.020, seed=6.3)
    for o in (trail_in, trail_out):
        SA.keyframe_visibility(o, win, total_frames=C.TOTAL_FRAMES)

    s_sparks: list[Any] = []
    for i in range(26):
        ang, r_s = math.radians(i * 13.8), 0.028 + 0.064 * ((i * 5) % 5) / 4.0
        spk = build_spark_needle(f"VFX_Sustainer_Spark_{i:02d}", mats["spark_amber"], col, sus_root, length=0.026 + 0.022 * (i % 3) / 2.0, rad=0.00085)
        spk.location = Vector((-0.12 - 0.62 * ((i * 7) % 11) / 10.0, r_s * math.cos(ang), r_s * math.sin(ang)))
        spk.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
        SA.keyframe_visibility(spk, win, total_frames=C.TOTAL_FRAMES)
        s_sparks.append(spk)

    light = add_point_light(col, "Light_Sustainer_Flame", (-0.18, -0.08, -0.02), (1.0, 0.50, 0.10), 0.12, sus_root)
    for f in range(f0 - 2, f_hit + 12, 2):
        amp, flk = C.sustainer_plume_intensity(float(f)), 1.0 + 0.08 * math.sin(f * 1.9)
        s = max(0.04, amp)
        for jet in plumes:
            jet.scale = Vector((s * flk, 0.45 + 0.58 * s, 0.45 + 0.58 * s))
            jet.keyframe_insert("scale", frame=f)
        for tr in (trail_in, trail_out):
            tr.scale = Vector((0.35 + 0.85 * s, 0.55 + 0.50 * s, 0.55 + 0.50 * s))
            tr.keyframe_insert("scale", frame=f)
        light.data.energy = 75.0 * amp * flk
        light.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((*plumes, trail_in, trail_out, light.data), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"sus_root": sus_root, "plumes": plumes, "light": light, "sparks": s_sparks}
