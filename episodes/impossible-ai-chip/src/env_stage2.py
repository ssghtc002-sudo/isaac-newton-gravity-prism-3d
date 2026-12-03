"""
env_stage2.py — Light-Tight Stage 2 Brushed-Gunmetal EUV Vacuum Chamber, ConFlat
Titanium Viewport Rings & Calibrated Plasma Cinema Lighting (`<= 240` lines).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Vector

import chip_contract as C
from env_stage1 import (
    append_box,
    create_area_light,
    iter_action_fcurves,
    keyframe_light_windows,
    link_obj,
    make_solid_mat,
    set_action_interpolation,
)

STAGE2_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["beat3"],)  # 631..1050


def _set_frame_range_interp(id_block: Any, prefix: str, f0: float, f1: float, interp: str) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        if prefix and not fc.data_path.startswith(prefix):
            continue
        for kp in fc.keyframe_points:
            if f0 - 0.01 <= kp.co.x <= f1 + 0.01:
                kp.interpolation = interp


def _make_stage2_materials(mats: dict[str, bpy.types.Material]) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    chamber_mat = mats.get("anodized_gunmetal") or make_solid_mat(
        "Mat_Stage2_BrushedGunmetal", (0.032, 0.037, 0.045, 1.0), metallic=0.88, rough=0.32,
    )
    flange_mat = make_solid_mat("Mat_Stage2_ConFlatTitanium", (0.215, 0.235, 0.265, 1.0), metallic=0.95, rough=0.17)
    f_bsdf = next(n for n in flange_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Anisotropic" in f_bsdf.inputs:
        f_bsdf.inputs["Anisotropic"].default_value = 0.55
    if "Coat Weight" in f_bsdf.inputs:
        f_bsdf.inputs["Coat Weight"].default_value = 0.18
        f_bsdf.inputs["Coat Roughness"].default_value = 0.07

    port_mat = make_solid_mat("Mat_Stage2_DarkSapphireViewport", (0.006, 0.010, 0.022, 1.0), metallic=0.15, rough=0.06)
    p_bsdf = next(n for n in port_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Coat Weight" in p_bsdf.inputs:
        p_bsdf.inputs["Coat Weight"].default_value = 0.90
        p_bsdf.inputs["Coat Roughness"].default_value = 0.03
    return chamber_mat, flange_mat, port_mat


def _build_vacuum_chamber_and_ports(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    cx, cy, cz = C.STAGE2_ORIGIN  # (40.0, 0.0, 1.20)
    chamber_mat, flange_mat, port_mat = _make_stage2_materials(mats)

    # 1. Double-walled light-tight 2.4 x 2.4 x 2.0 m brushed-gunmetal EUV vacuum chamber
    bm_ch = bmesh.new()
    inner = bmesh.ops.create_cube(bm_ch, size=1.0)["verts"]
    for v in inner:
        v.co = Vector((v.co.x * 2.40, v.co.y * 2.40, v.co.z * 2.00))
    bmesh.ops.reverse_faces(bm_ch, faces=list(bm_ch.faces))
    outer = bmesh.ops.create_cube(bm_ch, size=1.0)["verts"]
    for v in outer:
        v.co = Vector((v.co.x * 2.56, v.co.y * 2.56, v.co.z * 2.16))

    ch_mesh = bpy.data.meshes.new("Stage2_EUV_VacuumChamber_Mesh")
    ch_mesh.materials.append(chamber_mat)
    bm_ch.to_mesh(ch_mesh)
    bm_ch.free()

    chamber_obj = bpy.data.objects.new("Stage2_EUV_VacuumChamber", ch_mesh)
    chamber_obj.location = Vector((cx, cy, cz))
    if hasattr(chamber_obj, "visible_shadow"):
        chamber_obj.visible_shadow = True
    link_obj(chamber_obj, col)

    # 2. Rear bulkhead + 3 machined ConFlat titanium viewport rings on Y = +0.55 m
    bm_p = bmesh.new()
    append_box(bm_p, (0.06, 0.022, 0.0), (1.92, 0.028, 1.72), mat_idx=0)
    for rz in (-0.25, 0.25):
        append_box(bm_p, (0.06, 0.004, rz), (1.60, 0.012, 0.022), bev=0.002, mat_idx=0)

    port_specs = (
        (0.105, -0.035, 0.155, 0.112, 16),
        (-0.085, 0.115, 0.076, 0.052, 10),
        (0.255, -0.165, 0.084, 0.058, 12),
    )
    segs = 40
    for px, pz, out_r, in_r, n_bolts in port_specs:
        disc = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=segs, radius1=in_r, radius2=in_r, depth=0.006)["verts"]
        dset = set(disc)
        for v in disc:
            v.co = Vector((px + v.co.x, 0.006 + v.co.z, pz + v.co.y))
        for f in bm_p.faces:
            if all(v in dset for v in f.verts):
                f.material_index = 2
                f.smooth = True

        prof = ((in_r, 0.008), (in_r, -0.006), (in_r + 0.004, -0.010), (out_r - 0.004, -0.010), (out_r, -0.006), (out_r, 0.008))
        rings = [
            [bm_p.verts.new((px + pr * math.cos(2.0 * math.pi * s / segs), py, pz + pr * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)]
            for pr, py in prof
        ]
        for r0, r1 in zip(rings, rings[1:]):
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm_p.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = 1
                f.smooth = True

        bolt_r = 0.5 * (in_r + out_r)
        head_r = max(0.0035, (out_r - in_r) * 0.16)
        for bi in range(n_bolts):
            ang = 2.0 * math.pi * bi / n_bolts + 0.18
            bx_l, bz_l = px + bolt_r * math.cos(ang), pz + bolt_r * math.sin(ang)
            bv = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=8, radius1=head_r, radius2=head_r * 0.92, depth=0.0055)["verts"]
            bset = set(bv)
            for v in bv:
                v.co = Vector((bx_l + v.co.x, -0.012 + v.co.z, bz_l + v.co.y))
            for f in bm_p.faces:
                if all(v in bset for v in f.verts):
                    f.material_index = 1
                    f.smooth = True

    bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))
    ports_mesh = bpy.data.meshes.new("Stage2_EUV_VacuumPorts_Mesh")
    ports_mesh.materials.append(chamber_mat)
    ports_mesh.materials.append(flange_mat)
    ports_mesh.materials.append(port_mat)
    bm_p.to_mesh(ports_mesh)
    bm_p.free()

    ports_obj = bpy.data.objects.new("Stage2_EUV_VacuumPorts", ports_mesh)
    ports_obj.location = Vector((cx, cy + 0.550, cz))
    link_obj(ports_obj, col)
    return chamber_obj, ports_obj


def _plasma_flash_energy_and_color_at(frame: int) -> tuple[float, tuple[float, float, float]]:
    violet_euv = (0.48, 0.36, 1.00)
    orange_pulse1 = (1.00, 0.40, 0.10)
    if frame < 631 or frame > 1050 or frame <= 743:
        return 0.0, violet_euv
    if frame <= 760:
        if frame == 744:
            return 3.0, orange_pulse1
        if frame <= 747:
            return 6.0, orange_pulse1
        t = min(1.0, max(0.0, (frame - 747.0) / 13.0))
        return 6.0 * (1.0 - t * t * (3.0 - 2.0 * t)), orange_pulse1
    if frame < 874:
        return 0.0, violet_euv
    strength = C.plasma_explosion_strength_at(frame)
    if 876 <= frame <= 920:
        strength = max(strength, min(1.0, (frame - 874.0) / 6.0))
    return 18.0 * strength, violet_euv


def build_stage2(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    chamber_obj, ports_obj = _build_vacuum_chamber_and_ports(col, mats)

    # Calibrated Stage 2 Cinema Lighting (ON f=631..1050, OFF otherwise with CONSTANT keys)
    s2_overhead = create_area_light(
        col, "Stage2_OverheadSpecularGrazing_6200K", (40.00, -0.20, 1.58), C.DROPLET_IMPACT_WORLD,
        energy=16.0, color=(0.955, 0.980, 1.000), size=0.38, spread_deg=82.0,
    )
    s2_rim = create_area_light(
        col, "Stage2_CoolRim_7500K", (40.28, 0.22, 1.34), (40.02, 0.02, 1.21),
        energy=14.0, color=(0.835, 0.915, 1.000), size=0.32, spread_deg=78.0,
    )
    keyframe_light_windows(s2_overhead, 16.0, STAGE2_WINDOWS)
    keyframe_light_windows(s2_rim, 14.0, STAGE2_WINDOWS)

    # Dynamic 220,000 C Plasma Flash POINT Light at C.DROPLET_IMPACT_WORLD (radius=0.020 m)
    pt_data = bpy.data.lights.new("Stage2_EUV_PlasmaFlash_Point", type="POINT")
    pt_data.color, pt_data.energy = (0.48, 0.36, 1.00), 0.0
    if hasattr(pt_data, "shadow_soft_size"):
        pt_data.shadow_soft_size = 0.020
    pt_obj = link_obj(bpy.data.objects.new("Stage2_EUV_PlasmaFlash_Point", pt_data), col)
    pt_obj.location = Vector(C.DROPLET_IMPACT_WORLD)

    for f in (1, 630, 631, 1050, 1051, C.TOTAL_FRAMES):
        vis = 631 <= f <= 1050
        pt_obj.hide_render = pt_obj.hide_viewport = not vis
        pt_obj.keyframe_insert("hide_render", frame=f)
        pt_obj.keyframe_insert("hide_viewport", frame=f)
    set_action_interpolation(pt_obj, "CONSTANT", "hide_")

    key_frames: set[int] = {1, 630, 631, 743, 761, 873, 1050, 1051, C.TOTAL_FRAMES}
    key_frames.update(range(744, 761))
    key_frames.update(range(874, 926))
    key_frames.update(range(930, 1051, 5))

    for f in sorted(key_frames):
        e_val, col_rgb = _plasma_flash_energy_and_color_at(f)
        pt_data.energy = float(e_val)
        pt_data.color = col_rgb
        pt_data.keyframe_insert("energy", frame=f)
        pt_data.keyframe_insert("color", frame=f)

    set_action_interpolation(pt_data, "CONSTANT", "energy")
    set_action_interpolation(pt_data, "CONSTANT", "color")
    _set_frame_range_interp(pt_data, "energy", 743, 760, "LINEAR")
    _set_frame_range_interp(pt_data, "energy", 874, 1049, "LINEAR")

    return {
        "chamber": chamber_obj,
        "vacuum_ports": ports_obj,
        "lights": {"overhead_grazing": s2_overhead, "cool_rim": s2_rim, "plasma_flash": pt_obj},
    }
