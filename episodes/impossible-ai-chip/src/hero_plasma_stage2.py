"""
hero_plasma_stage2.py — Stage 2 (`X = 40.0 m`, Beat 3 `f=631..1050`) Molten-Tin
Nozzle & `50 kHz` Stream, `r=0.009 m` Flattening Tin Pancake, Dual CO2 Laser
Pulses, Compact `r=0.016 m` `220,000°C` EUV Plasma Star & `0.095 m` Concave
Carl Zeiss Collector Mirror (`<= 240` lines).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chip_contract as C  # noqa: E402
from diorama_utils import (  # noqa: E402
    _get_or_make_mat,
    _make_beveled_cylinder,
    _make_curved_pipe,
    _make_empty,
    _make_uv_sphere,
    _set_hierarchy_vis_windows,
    _set_vis_windows,
)


def build_stage2_plasma(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    ix, iy, iz = C.DROPLET_IMPACT_WORLD  # (40.000, 0.000, 1.200)

    mat_tin = _get_or_make_mat(mats, ("molten_tin",), "Chip_Molten_Tin_LiquidMirror", (0.93, 0.95, 0.97), 1.0, 0.018, 0.40)
    mat_laser_red = _get_or_make_mat(
        mats, ("laser_beam_red",), "Chip_CO2_Laser_Pulse_Red", (1.0, 0.14, 0.08),
        emission_srgb=(1.0, 0.16, 0.08), emission_strength=14.0, transmission=0.55, alpha=0.80,
    )
    mat_plasma = _get_or_make_mat(
        mats, ("euv_plasma",), "Chip_220000C_EUV_Plasma_Star", (0.82, 0.90, 1.0),
        emission_srgb=(0.58, 0.78, 1.0), emission_strength=24.0,
    )
    mat_plasma_halo = _get_or_make_mat(
        mats, ("euv_plasma_halo",), "Chip_EUV_Plasma_Violet_Halo", (0.56, 0.28, 1.0),
        emission_srgb=(0.56, 0.28, 1.0), emission_strength=7.2, transmission=0.82, alpha=0.26,
    )
    mat_euv_cone = _get_or_make_mat(
        mats, ("euv_beam_violet",), "Chip_EUV_13_5nm_CollectorCone", (0.58, 0.30, 1.0),
        emission_srgb=(0.58, 0.32, 1.0), emission_strength=4.2, transmission=0.82, alpha=0.22,
    )
    mat_zeiss = _get_or_make_mat(mats, ("zeiss_mirror",), "Chip_Zeiss_Multilayer_Mirror", (0.76, 0.93, 0.99), 1.0, 0.012, 1.0)
    mat_ti = _get_or_make_mat(mats, ("anodized_gunmetal", "brushed_steel"), "Chip_Vacuum_Titanium_Nozzle", (0.38, 0.41, 0.46), 0.95, 0.22)
    mat_copper = _get_or_make_mat(mats, ("copper_heatpipe",), "Chip_Stage2_Copper", (0.88, 0.48, 0.30), 1.0, 0.18)

    out["stage2_root"] = local_roots.get("stage2") or _make_empty("Root_Stage2_LPP", col, (ix, iy, iz))

    # 1. Molten-Tin Capillary Generator Nozzle & `50 kHz` Micro-Droplet Stream Above/Below Impact Zone
    nozzle_z = 1.266
    nozzle_root = _make_empty("Stage2_TinNozzle_Assembly", col, (ix, iy, nozzle_z))
    _make_beveled_cylinder("Stage2_Nozzle_UpperBody", col, 0.013, 0.036, mat_ti, 36, (0.0, 0.0, 0.015), bevel_w=0.0010, parent=nozzle_root, origin_bottom=True)
    _make_beveled_cylinder("Stage2_Nozzle_PiezoRing", col, 0.015, 0.008, mat_copper, 36, (0.0, 0.0, 0.020), bevel_w=0.0007, parent=nozzle_root, origin_bottom=True)
    _make_beveled_cylinder("Stage2_Nozzle_TipCone", col, 0.0030, 0.015, mat_ti, 32, (0.0, 0.0, 0.0), bevel_w=0.0004, parent=nozzle_root, origin_bottom=True, r_top_scale=3.4)
    out["tin_nozzle"] = nozzle_root

    stream_root = _make_empty("Stage2_TinMicroStream_Root", col, (ix, iy, nozzle_z - 0.003))
    pitch_z = 0.0105
    for di in range(14):
        dz_off = -di * pitch_z
        w_z = (nozzle_z - 0.003) + dz_off
        if iz - 0.026 <= w_z <= iz + 0.024:
            continue
        _make_uv_sphere(f"Stage2_TinMicroDrop_{di:02d}", col, 0.0019, mat_tin, 20, 14, (0.0, 0.0, dz_off), parent=stream_root)

    for fr in range(631, 1051, 2):
        phase = ((fr - 631) % 6) / 6.0
        stream_root.location = (ix, iy, (nozzle_z - 0.003) - phase * pitch_z)
        stream_root.keyframe_insert("location", frame=fr)

    # 2. Center Hero Molten Tin Droplet (`r = 0.009 m`) Flattening into Mirror-Silver Pancake (`f=631..877`)
    hero_drop = _make_uv_sphere("Stage2_Hero_TinDroplet", col, 0.009, mat_tin, 48, 32, (ix, iy, iz + 0.048))
    out["hero_tin_droplet"] = hero_drop
    for fr in sorted(set([631, 742, 762, 877] + list(range(631, 878, 2)))):
        z_cur = C._lerp(iz + 0.048, iz, C._smoothstep(631.0, 736.0, float(fr)))
        pf = C.tin_droplet_pancake_factor_at(fr)
        hero_drop.location = (ix + 0.0018 * pf, iy, z_cur)
        hero_drop.scale = (C._lerp(1.0, 0.22, pf), C._lerp(1.0, 1.88, pf), C._lerp(1.0, 1.88, pf))
        hero_drop.rotation_euler = (math.radians(8.0 * pf), math.radians(10.0 * pf), math.radians(-22.0 * pf))
        hero_drop.keyframe_insert("location", frame=fr)
        hero_drop.keyframe_insert("scale", frame=fr)
        hero_drop.keyframe_insert("rotation_euler", frame=fr)
    _set_vis_windows(hero_drop, [(631, 877)])

    # 3. Dual CO2 Laser Pulses (`Pulse 1: 744..758`, `Pulse 2: 874..892`)
    laser_p1 = _make_beveled_cylinder("Stage2_LaserPulse1_Beam", col, 0.0022, 0.22, mat_laser_red, 24, (ix - 0.11, iy, iz), rot_deg=(0.0, 90.0, 0.0), bevel_w=0.0, cap_ends=False)
    laser_p1.visible_shadow = False
    _set_vis_windows(laser_p1, [(744, 758)])
    out["laser_pulse_1"] = laser_p1

    laser_p2 = _make_beveled_cylinder("Stage2_LaserPulse2_MainBeam", col, 0.0042, 0.24, mat_laser_red, 28, (ix - 0.12, iy, iz), rot_deg=(0.0, 90.0, 0.0), bevel_w=0.0, cap_ends=False)
    laser_p2.visible_shadow = False
    _set_vis_windows(laser_p2, [(874, 892)])
    out["laser_pulse_2"] = laser_p2

    # 4. Compact `220,000°C` EUV Plasma Star (`core r=0.016 m`, `halo r=0.025 m`, `14` Filaments to `0.036 m`, `cone r=0.055 m`)
    plasma_root = local_roots.get("plasma") or _make_empty("Stage2_EUV_PlasmaStar_Root", col, (ix, iy, iz))
    out["euv_plasma_star"] = plasma_root

    plasma_core = _make_uv_sphere("Stage2_Plasma_DisplacedCore", col, 0.016, mat_plasma, 48, 32, (0.0, 0.0, 0.0), parent=plasma_root, displace_amp=0.0016, seed=42)
    plasma_core.visible_shadow = False

    plasma_halo = _make_uv_sphere("Stage2_Plasma_OuterHalo", col, 0.025, mat_plasma_halo, 36, 24, (0.0, 0.0, 0.0), parent=plasma_root, displace_amp=0.0010, seed=99)
    plasma_halo.visible_shadow = False

    rng_fil = random.Random(2026)
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for fi_idx in range(14):
        z_u = 1.0 - (2.0 * (fi_idx + 0.5) / 14.0)
        r_xy = math.sqrt(max(0.0, 1.0 - z_u * z_u))
        theta = fi_idx * golden_angle
        dir_v = Vector((r_xy * math.cos(theta), r_xy * math.sin(theta), z_u)).normalized()
        ortho = Vector((-dir_v.y, dir_v.x, 0.25)).normalized()
        pts_fil = [
            tuple(dir_v * 0.009),
            tuple(dir_v * 0.018 + ortho * rng_fil.uniform(-0.0035, 0.0035)),
            tuple(dir_v * 0.027 + ortho * rng_fil.uniform(-0.0050, 0.0050)),
            tuple(dir_v * rng_fil.uniform(0.031, 0.036)),
        ]
        fil_obj = _make_curved_pipe(
            f"Stage2_Plasma_Filament_{fi_idx:02d}", col, pts_fil, 0.00065,
            mat_plasma if fi_idx % 2 == 0 else mat_plasma_halo, parent=plasma_root,
        )
        fil_obj.visible_shadow = False

    collector_pos = Vector((40.042, 0.058, 1.212))
    cone_vec = collector_pos - Vector((ix, iy, iz))
    euv_cone = _make_beveled_cylinder(
        "Stage2_EUV_13_5nm_LightCone", col, radius=0.055, depth=cone_vec.length, mat=mat_euv_cone,
        verts=40, loc=tuple(0.5 * (Vector((ix, iy, iz)) + collector_pos)), bevel_w=0.0, cap_ends=False, r_top_scale=0.22,
    )
    euv_cone.rotation_euler = (-cone_vec).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    euv_cone.visible_shadow = False
    out["euv_light_cone"] = euv_cone

    for fr in sorted(set([873, 874, 886, 1050] + list(range(874, 1051, 2)))):
        sc = max(0.02, C.plasma_explosion_strength_at(fr)) * (1.0 + 0.045 * math.sin((fr - 874) * 0.55))
        plasma_root.scale = (sc, sc, sc)
        plasma_root.rotation_euler = (0.0, math.radians((fr - 874) * 0.6), math.radians((fr - 874) * 1.1))
        plasma_root.keyframe_insert("scale", frame=fr)
        plasma_root.keyframe_insert("rotation_euler", frame=fr)
    _set_hierarchy_vis_windows(plasma_root, [(874, 1050)])
    _set_vis_windows(euv_cone, [(876, 1050)])

    # 5. Concave `0.095 m` Carl Zeiss Multilayer Collector Mirror (`f=631..1050`)
    bm_dish = bmesh.new()
    n_rings, n_seg, dish_r, r_inner, focal_sag = 14, 56, 0.095, 0.013, 0.023
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for ri in range(n_rings + 1):
        u_r = ri / float(n_rings)
        rr, zz = C._lerp(r_inner, dish_r, u_r), focal_sag * (u_r * u_r)
        ring_verts.append([bm_dish.verts.new((rr * math.cos(si * 2.0 * math.pi / n_seg), rr * math.sin(si * 2.0 * math.pi / n_seg), zz)) for si in range(n_seg)])
    for ri in range(n_rings):
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            bm_dish.faces.new((ring_verts[ri][si], ring_verts[ri][sn], ring_verts[ri + 1][sn], ring_verts[ri + 1][si]))
    bmesh.ops.solidify(bm_dish, geom=bm_dish.faces[:], thickness=0.0072)
    for f in bm_dish.faces:
        f.smooth = True

    m_dish = bpy.data.meshes.new("Stage2_Zeiss_CollectorDish_Mesh")
    m_dish.materials.append(mat_zeiss)
    bm_dish.to_mesh(m_dish)
    bm_dish.free()

    collector_obj = bpy.data.objects.new("Stage2_Zeiss_CollectorMirror", m_dish)
    collector_obj.location = tuple(collector_pos)
    collector_obj.rotation_euler = (Vector((39.975, -0.095, 1.205)) - collector_pos).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    col.objects.link(collector_obj)

    _make_beveled_cylinder("Stage2_Zeiss_CollectorFrameRing", col, 0.100, 0.010, mat_ti, 56, (0.0, 0.0, -0.005), bevel_w=0.0012, parent=collector_obj)
    out["zeiss_collector_stage2"] = collector_obj

    _set_hierarchy_vis_windows(nozzle_root, [(631, 1050)])
    _set_hierarchy_vis_windows(stream_root, [(631, 1050)])
    _set_hierarchy_vis_windows(collector_obj, [(631, 1050)])
    return out
