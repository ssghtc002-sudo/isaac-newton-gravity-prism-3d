"""studio_zdf_styles.py — High-Contrast Cinema Environments: Style A (Dark Ballistic Lab) & Style B (Sunlit Outdoor Range)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_REPO_SRC = Path(__file__).resolve().parent
if str(_REPO_SRC) not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

import cc0_assets as cc0  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_zdf_blueprint as ZBP  # noqa: E402


def _area(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
          energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float,
          vis_glossy: bool = False, vis_diffuse: bool = True) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y = "RECTANGLE", sx, sy
    ld.energy, ld.color = energy, color
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera = obj.visible_transmission = False
    obj.visible_glossy, obj.visible_diffuse = vis_glossy, vis_diffuse
    col.objects.link(obj)
    return obj


def _kf_energy(obj: bpy.types.Object, keys: list[tuple[int, float]]) -> None:
    ld = obj.data
    for fr, val in keys:
        ld.energy = float(val)
        ld.keyframe_insert("energy", frame=int(fr))
    ad = getattr(ld, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"


def _make_dark_lab_mat(z_floor: float) -> bpy.types.Material:
    """Deep velvety obsidian-navy backdrop + subtle micro-rough dark slate floor catching molten fire reflections."""
    mat = bpy.data.materials.new("Mat_DarkBallisticLab")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    is_wall = nt.nodes.new("ShaderNodeMapRange")
    is_wall.clamp, is_wall.interpolation_type = True, "SMOOTHSTEP"
    is_wall.inputs["From Min"].default_value, is_wall.inputs["From Max"].default_value = z_floor + 0.04, z_floor + 0.35
    nt.links.new(sep.outputs["Z"], is_wall.inputs["Value"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 9.0, 6.0, 0.58
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Dark matte slate floor (reflects muzzle blast & green bills!) -> near-black deep navy infinity wall
    col_mx = nt.nodes.new("ShaderNodeMix")
    col_mx.data_type, col_mx.clamp_factor = "RGBA", True
    col_mx.inputs[6].default_value = (0.011, 0.015, 0.022, 1.0)
    col_mx.inputs[7].default_value = (0.0025, 0.0040, 0.0075, 1.0)
    nt.links.new(is_wall.outputs["Result"], col_mx.inputs[0])
    nt.links.new(col_mx.outputs[2], bsdf.inputs["Base Color"])

    r_ns = nt.nodes.new("ShaderNodeMapRange")
    r_ns.clamp, r_ns.inputs["To Min"].default_value, r_ns.inputs["To Max"].default_value = True, 0.22, 0.40
    nt.links.new(ns.outputs["Fac"], r_ns.inputs["Value"])
    r_mx = nt.nodes.new("ShaderNodeMix")
    r_mx.data_type, r_mx.clamp_factor = "FLOAT", True
    nt.links.new(is_wall.outputs["Result"], r_mx.inputs[0])
    nt.links.new(r_ns.outputs["Result"], r_mx.inputs[2])
    r_mx.inputs[3].default_value = 0.96
    nt.links.new(r_mx.outputs[0], bsdf.inputs["Roughness"])

    m_mx = nt.nodes.new("ShaderNodeMix")
    m_mx.data_type, m_mx.clamp_factor = "FLOAT", True
    nt.links.new(is_wall.outputs["Result"], m_mx.inputs[0])
    m_mx.inputs[2].default_value, m_mx.inputs[3].default_value = 0.16, 0.0
    nt.links.new(m_mx.outputs[0], bsdf.inputs["Metallic"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.002
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_outdoor_ground_mat() -> bpy.types.Material:
    """Rich multi-scale sunlit desert-range gravel/soil ground with warm dust variance and pebble micro-bump."""
    mat = bpy.data.materials.new("Mat_OutdoorRange_Ground")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 6.5, 10.0, 0.72
    n2.feature, n2.inputs["Scale"].default_value = "F1", 48.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value = (0.125, 0.092, 0.058, 1.0)
    cm.inputs[7].default_value = (0.295, 0.228, 0.148, 1.0)
    nt.links.new(n1.outputs["Fac"], cm.inputs[0])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.18

    b1, b2 = nt.nodes.new("ShaderNodeBump"), nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = 0.45, 0.015
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.35, 0.005
    nt.links.new(n1.outputs["Fac"], b1.inputs["Height"])
    nt.links.new(n2.outputs["Distance"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _spawn_muzzle_sparks(col: Any, muzzle_x: float, total_frames: int) -> None:
    """28 glowing molten amber-gold muzzle sparks & streaking ember trails during gun blast & rear-chase Bullet-Cam."""
    mat = bpy.data.materials.new("Mat_Cinema_HotSparks")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.56, 0.08, 1.0), 18.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(909)
    for k in range(28):
        bm = bmesh.new()
        ln = rng.uniform(0.018, 0.052)
        rd = rng.uniform(0.00055, 0.00125)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rd, radius2=rd * 0.25, depth=ln)
        mesh = bpy.data.meshes.new(f"VFX_HotSpark_{k:02d}_M")
        mesh.materials.append(mat)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"VFX_HotSpark_{k:02d}", mesh)
        obj.visible_shadow = False
        col.objects.link(obj)
        vx = rng.uniform(1.8, 5.2)
        vy = rng.uniform(-0.85, 0.85)
        vz = rng.uniform(-0.48, 0.65)
        rot = Vector((vx, vy, vz)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        obj.rotation_euler = rot
        for fr in (5, 7, 14, 26, 42, 74, 96):
            dt = (fr - 5) / 60.0
            drag = (1.0 - math.exp(-3.0 * dt)) / 3.0
            obj.location = Vector((muzzle_x + 0.012 + vx * drag * 0.28, vy * drag * 0.16, vz * drag * 0.16 - 0.15 * dt * dt))
            obj.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(obj, "LINEAR")
        SA.keyframe_visibility(obj, [(5, 96 if k < 12 else 40)], total_frames=total_frames)


def build_dark_ballistic_lab(col: Any, z_floor: float, muzzle_x: float, stack_cx: float, total_frames: int) -> dict[str, Any]:
    """Style A: Deep obsidian-navy infinity ballistic lab + warm molten amber flash + cool blue rim + hot sparks."""
    world = bpy.context.scene.world or bpy.data.worlds.new("DarkBallisticLab")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.002, 0.004, 0.008, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    floor = ZBP.build_blueprint_cyclorama(
        "Env_DarkLabCyclorama", col, _make_dark_lab_mat(z_floor), None,
        z_floor=z_floor, x_span=(-8.0, 10.0), y_back=2.10, r_cove=1.80, z_top=9.0,
    )
    # Dramatic cinema lighting: strong cool rim + molten muzzle flash + tight warm spot key on open $1 brick
    flash_ld = bpy.data.lights.new("Env_MuzzleFlash_Amber", type="POINT")
    flash_ld.color, flash_ld.shadow_soft_size = (1.00, 0.44, 0.05), 0.045
    flash = bpy.data.objects.new("Env_MuzzleFlash_Amber", flash_ld)
    flash.location = Vector((muzzle_x + 0.045, -0.055, 0.025))
    col.objects.link(flash)
    _kf_energy(flash, [(1, 0.0), (4, 0.0), (7, 165.0), (14, 95.0), (26, 22.0), (44, 0.0), (total_frames, 0.0)])

    rim_cool = _area(col, "Env_Lab_CoolRim", (stack_cx - 0.15, 0.92, 0.62), (stack_cx - 0.12, 0.0, 0.0),
                     96.0, (0.42, 0.72, 1.00), 1.55, 0.34, 52.0, vis_glossy=True)
    key_warm = _area(col, "Env_Lab_WarmKey", (stack_cx - 0.68, -0.92, 0.56), (stack_cx, 0.0, -0.01),
                     48.0, (1.00, 0.91, 0.78), 0.72, 0.42, 46.0, vis_glossy=True)
    fill_low = _area(col, "Env_Lab_SubtleFill", (stack_cx + 0.58, -1.10, 0.16), (stack_cx, 0.0, -0.02),
                     10.0, (0.62, 0.80, 1.00), 0.95, 0.48, 72.0, vis_glossy=False)
    gun_rim = _area(col, "Env_Lab_GunRim", (-0.42, 0.30, 0.38), (-0.42, 0.0, 0.0),
                    28.0, (0.86, 0.94, 1.00), 0.54, 0.16, 48.0, vis_glossy=True, vis_diffuse=False)
    _kf_energy(gun_rim, [(1, 28.0), (36, 28.0), (37, 0.0), (total_frames, 0.0)])
    _kf_energy(key_warm, [(1, 14.0), (36, 14.0), (37, 48.0), (total_frames, 48.0)])
    _spawn_muzzle_sparks(col, muzzle_x, total_frames)
    return {"world": world, "floor": floor, "bench": None, "props": {}, "lights": {"rim": rim_cool, "key": key_warm, "fill": fill_low, "flash": flash}}


def build_outdoor_range(col: Any, z_floor: float, muzzle_x: float, stack_cx: float, total_frames: int) -> dict[str, Any]:
    """Style B: Real sunlit outdoor firing range with 4K sky HDRI, golden afternoon sun, gravel ground & glowing sparks."""
    try:
        world = cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res="4k", strength=1.10, rot_z_deg=38.0)
    except Exception:  # noqa: BLE001
        world = bpy.context.scene.world or bpy.data.worlds.new("OutdoorSky")
        bpy.context.scene.world, world.use_nodes = world, True
        nt = world.node_tree
        nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.28, 0.52, 0.92, 1.0), 1.35
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Gentle rolling 24m x 24m sunlit gravel/soil shooting range ground plane right under the open cash brick
    bm = bmesh.new()
    n_g = 48
    grid = []
    for iy in range(n_g + 1):
        row = []
        yv = -6.0 + 22.0 * (iy / n_g)
        for ix in range(n_g + 1):
            xv = -11.0 + 22.0 * (ix / n_g)
            flat = max(0.0, min(1.0, (math.hypot(xv - stack_cx, yv) - 0.85) / 3.5))
            zv = z_floor + flat * (0.04 * math.sin(xv * 0.7) * math.cos(yv * 0.5) + 0.08 * (max(0.0, yv - 4.0) / 12.0))
            row.append(bm.verts.new((xv, yv, zv)))
        grid.append(row)
    for iy in range(n_g):
        for ix in range(n_g):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])).smooth = True
    mesh = bpy.data.meshes.new("Env_OutdoorGround_M")
    mesh.materials.append(_make_outdoor_ground_mat())
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    ground = bpy.data.objects.new("Env_OutdoorGround", mesh)
    col.objects.link(ground)

    # Crisp golden afternoon Sun lamp (0.9 deg angular diameter -> sharp ground shadows!)
    sun_ld = bpy.data.lights.new("Env_RangeSun_Gold", type="SUN")
    sun_ld.energy, sun_ld.color, sun_ld.angle = 5.4, (1.00, 0.90, 0.72), math.radians(0.9)
    sun = bpy.data.objects.new("Env_RangeSun_Gold", sun_ld)
    sun.rotation_euler = Euler((math.radians(64.0), math.radians(12.0), math.radians(-132.0)), "XYZ")
    col.objects.link(sun)

    flash_ld = bpy.data.lights.new("Env_MuzzleFlash_Amber", type="POINT")
    flash_ld.color, flash_ld.shadow_soft_size = (1.00, 0.44, 0.05), 0.045
    flash = bpy.data.objects.new("Env_MuzzleFlash_Amber", flash_ld)
    flash.location = Vector((muzzle_x + 0.045, -0.055, 0.025))
    col.objects.link(flash)
    _kf_energy(flash, [(1, 0.0), (4, 0.0), (7, 150.0), (14, 80.0), (26, 16.0), (44, 0.0), (total_frames, 0.0)])

    _spawn_muzzle_sparks(col, muzzle_x, total_frames)
    return {"world": world, "floor": ground, "bench": None, "props": {}, "lights": {"sun": sun, "flash": flash}}
