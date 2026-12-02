"""
build_aaa_hybrid_ar15_5s_scene.py — Ultimate AAA Hybrid Rigged 4K-Face Operator + Hunyuan3D-2-Paint
Textured OPS-CORE FAST Helmet + Hunyuan3D-2-Paint Textured Suppressed AR-15 Firing 5s Video (150f @ 30fps)

Combines the best of BOTH worlds:
  1. Razor-sharp 4K clean-shaven MPFB2 face, warm hazel-brown `EyeCoords` eyes, clear ballistic glasses,
     and live firing facial expressions (aiming squint -> brow furrow -> recoil blink & grimace!).
  2. AAA sculpted & textured `aaa_fast_helmet_textured.glb` (OPS-CORE FAST + NVG + Peltor headset)
     bone-parented cleanly to `head`.
  3. AAA sculpted & textured `aaa_suppressed_ar15_textured.glb` (Suppressed M4A1 + EOTech + quad rail + PMAG)
     gripped cleanly in BOTH hands (stock in shoulder pocket, right hand on pistol grip/trigger, left hand
     cradling the angled foregrip!) via analytical 2-bone IK.
  4. Multicam ripstop combat uniform + contoured Ranger-Green MOLLE Plate Carrier + Cobra duty belt.
  5. Dark dramatic rim-lit tactical armory environment + 3 suppressed AR-15 shots (muzzle blast, gas smoke,
     ejecting 5.56mm brass casings, shoulder recoil & camera shake!).
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

FPS = 30
TOTAL_FRAMES = 150
SHOT_FRAMES = (40, 72, 104)


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _ensure_src_on_path() -> None:
    candidates = [
        Path(__file__).resolve().parent,
        Path("/opt/newton_repo/src"),
        Path("/home/antigravity/ssghtc002-sudo/isaac-newton-gravity-prism-3d/src"),
    ]
    for p in candidates:
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_src_on_path()
import mpfb_characters as mc  # noqa: E402


# ── AgX Warm 4K Skin Grading ──
def warm_grade_mpfb_skin(body_obj: Any, gamma: float = 1.24, saturation: float = 1.15, value: float = 0.60) -> None:
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    visited: set[int] = set()

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if ptr in visited:
            return
        visited.add(ptr)
        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src_link = bc.links[0]
                    src_sock = src_link.from_socket
                    if not getattr(src_sock.node, "name", "").startswith("AgX_SkinWarm_"):
                        nt.links.remove(src_link)
                        gam = nt.nodes.new("ShaderNodeGamma")
                        gam.name = "AgX_SkinWarm_Gamma"
                        gam.inputs["Gamma"].default_value = float(gamma)
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = 0.495
                        hsv.inputs["Saturation"].default_value = float(saturation)
                        hsv.inputs["Value"].default_value = float(value)
                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.42
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.28
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                # Add crisp subtle skin micro-pores if Normal isn't already bumped
                norm_in = node.inputs.get("Normal")
                if norm_in is not None and not norm_in.is_linked:
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    pn = nt.nodes.new("ShaderNodeTexNoise")
                    pn.inputs["Scale"].default_value = 520.0
                    pn.inputs["Detail"].default_value = 8.0
                    pn.inputs["Roughness"].default_value = 0.65
                    pb = nt.nodes.new("ShaderNodeBump")
                    pb.inputs["Strength"].default_value = 0.14
                    pb.inputs["Distance"].default_value = 0.0005
                    nt.links.new(tc.outputs["Object"], pn.inputs["Vector"])
                    nt.links.new(pn.outputs["Fac"], pb.inputs["Height"])
                    nt.links.new(pb.outputs["Normal"], norm_in)

    for slot in body_obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


# ── Rig-Proof Warm Hazel-Brown Photoreal Eyes ──
def _apply_attribute_photoreal_eyes(
    eye_obj: bpy.types.Object | None,
    iris_rgb=(0.14, 0.085, 0.038),
    inner_rgb=(0.24, 0.145, 0.055),
) -> None:
    if eye_obj is None or eye_obj.data is None:
        return
    eye_obj.visible_shadow = False
    mesh = eye_obj.data
    lverts = [v.co for v in mesh.vertices if v.co.x > 0.0]
    rverts = [v.co for v in mesh.vertices if v.co.x < 0.0]
    if not lverts or not rverts:
        return
    front_L = min(lverts, key=lambda p: p.y)
    front_R = min(rverts, key=lambda p: p.y)
    rad = 0.0124

    attr = (
        mesh.color_attributes["EyeCoords"]
        if "EyeCoords" in mesh.color_attributes
        else mesh.color_attributes.new(name="EyeCoords", type="FLOAT_COLOR", domain="POINT")
    )
    for i, v in enumerate(mesh.vertices):
        fp = front_L if v.co.x >= 0.0 else front_R
        dx = v.co.x - fp.x
        dz = v.co.z - fp.z
        dy = v.co.y - fp.y
        r_norm = 1.0 if dy > rad * 0.95 else min(1.0, math.hypot(dx, dz) / rad)
        th = math.atan2(dz, dx)
        attr.data[i].color = (r_norm, 0.5 + 0.5 * math.cos(th), 0.5 + 0.5 * math.sin(th), 1.0)

    mat = bpy.data.materials.new("Mat_PhotorealEye_Hero")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.012
        bsdf.inputs["Coat IOR"].default_value = 1.40
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62

    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_name = "EyeCoords"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_node.outputs["Color"], sep.inputs["Color"])

    comb_ang = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Green"], comb_ang.inputs["X"])
    nt.links.new(sep.outputs["Blue"], comb_ang.inputs["Y"])
    nt.links.new(sep.outputs["Red"], comb_ang.inputs["Z"])

    noise_iris = nt.nodes.new("ShaderNodeTexNoise")
    noise_iris.inputs["Scale"].default_value = 28.0
    noise_iris.inputs["Detail"].default_value = 8.0
    noise_iris.inputs["Roughness"].default_value = 0.62
    nt.links.new(comb_ang.outputs["Vector"], noise_iris.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    cr.elements[0].position = 0.215
    cr.elements[0].color = (0.001, 0.001, 0.002, 1.0)
    cr.elements[1].position = 0.250
    cr.elements[1].color = (*inner_rgb, 1.0)
    e2 = cr.elements.new(0.365)
    e2.color = (*iris_rgb, 1.0)
    e3 = cr.elements.new(0.460)
    e3.color = (0.012, 0.010, 0.009, 1.0)
    e4 = cr.elements.new(0.515)
    e4.color = (0.58, 0.53, 0.50, 1.0)
    e5 = cr.elements.new(0.64)
    e5.color = (0.76, 0.72, 0.69, 1.0)
    nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])

    in_iris = nt.nodes.new("ShaderNodeMath")
    in_iris.operation = "LESS_THAN"
    nt.links.new(sep.outputs["Red"], in_iris.inputs[0])
    in_iris.inputs[1].default_value = 0.462

    fib_fac = nt.nodes.new("ShaderNodeMath")
    fib_fac.operation = "MULTIPLY"
    nt.links.new(in_iris.outputs["Value"], fib_fac.inputs[0])
    fib_fac.inputs[1].default_value = 0.42

    mix_fib = nt.nodes.new("ShaderNodeMix")
    mix_fib.data_type = "RGBA"
    mix_fib.blend_type = "MULTIPLY"
    nt.links.new(fib_fac.outputs["Value"], mix_fib.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_fib.inputs[6])
    nt.links.new(noise_iris.outputs["Color"], mix_fib.inputs[7])

    nt.links.new(mix_fib.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if len(mesh.materials) == 0:
        mesh.materials.append(mat)
    else:
        for i in range(len(mesh.materials)):
            mesh.materials[i] = mat


def _darken_eyebrows(brow_obj: bpy.types.Object | None) -> None:
    if brow_obj is None or brow_obj.data is None:
        return
    brow_obj.visible_shadow = False
    for mat in brow_obj.data.materials:
        if mat is None or mat.node_tree is None:
            continue
        nt = mat.node_tree
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if n.inputs["Base Color"].is_linked:
                    src = n.inputs["Base Color"].links[0].from_socket
                    nt.links.remove(n.inputs["Base Color"].links[0])
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Value"].default_value = 0.02
                    hsv.inputs["Saturation"].default_value = 0.70
                    nt.links.new(src, hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], n.inputs["Base Color"])
                n.inputs["Roughness"].default_value = 0.94
                if "Specular IOR Level" in n.inputs:
                    n.inputs["Specular IOR Level"].default_value = 0.02


def _parent_keep_world_to_bone(obj: bpy.types.Object, rig: bpy.types.Object, bone_name: str) -> None:
    bpy.context.view_layer.update()
    mw_orig = obj.matrix_world.copy()
    pb = rig.pose.bones[bone_name]
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    bone_tail_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
    obj.matrix_parent_inverse = bone_tail_world.inverted()
    obj.matrix_world = mw_orig


def _enhance_textured_glb_materials(objs, roughness_floor=0.45, bump_strength=0.10):
    """Preserve 100% of Hunyuan3D-2 Paint Albedo texture while adding realistic micro-bump & roughness."""
    for o in objs:
        if o.type != "MESH" or o.data is None:
            continue
        for mat in o.data.materials:
            if mat is None or mat.node_tree is None:
                continue
            nt = mat.node_tree
            for n in nt.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    if not n.inputs["Roughness"].is_linked:
                        n.inputs["Roughness"].default_value = roughness_floor
                    if "Specular IOR Level" in n.inputs:
                        n.inputs["Specular IOR Level"].default_value = 0.40
                    if not n.inputs["Normal"].is_linked:
                        tc = nt.nodes.new("ShaderNodeTexCoord")
                        noise = nt.nodes.new("ShaderNodeTexNoise")
                        noise.inputs["Scale"].default_value = 240.0
                        noise.inputs["Detail"].default_value = 8.0
                        bump = nt.nodes.new("ShaderNodeBump")
                        bump.inputs["Strength"].default_value = bump_strength
                        bump.inputs["Distance"].default_value = 0.0010
                        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
                        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
                        nt.links.new(bump.outputs["Normal"], n.inputs["Normal"])


# ── AAA Dark Multicam Ripstop Camo & Cordura Shader Builder ──
def _make_multicam_ripstop_mat(name: str, scale: float = 7.5, roughness: float = 0.88) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22
        bsdf.inputs["Sheen Roughness"].default_value = 0.70

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Deep tactical dark Multicam pattern (crisp multi-scale military blotches across sleeves & pants!)
    camo_noise = nt.nodes.new("ShaderNodeTexNoise")
    camo_noise.inputs["Scale"].default_value = scale
    camo_noise.inputs["Detail"].default_value = 6.0
    camo_noise.inputs["Roughness"].default_value = 0.62
    camo_noise.inputs["Distortion"].default_value = 0.85

    camo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = camo_ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.014, 0.012, 0.009, 1.0)  # Deep Tactical Dark Brown
    cr.elements[1].position = 0.38
    cr.elements[1].color = (0.026, 0.036, 0.020, 1.0)  # Dark Ranger Olive
    e2 = cr.elements.new(0.56)
    e2.color = (0.078, 0.068, 0.044, 1.0)              # Arid Coyote Tan
    e3 = cr.elements.new(0.72)
    e3.color = (0.040, 0.046, 0.028, 1.0)              # Tactical Moss Green

    # Fine ripstop crosshatch weave + realistic tactical cloth creases + strong crevice AO
    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.inputs["Scale"].default_value = 95.0
    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 95.0
    weave = nt.nodes.new("ShaderNodeMath")
    weave.operation = "MULTIPLY"

    fold_noise = nt.nodes.new("ShaderNodeTexNoise")
    fold_noise.inputs["Scale"].default_value = 18.0
    fold_noise.inputs["Detail"].default_value = 8.0
    fold_noise.inputs["Distortion"].default_value = 1.1

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.78

    bump_w = nt.nodes.new("ShaderNodeBump")
    bump_w.inputs["Strength"].default_value = 0.24
    bump_w.inputs["Distance"].default_value = 0.0007
    bump_f = nt.nodes.new("ShaderNodeBump")
    bump_f.inputs["Strength"].default_value = 0.52
    bump_f.inputs["Distance"].default_value = 0.0055

    nt.links.new(tc.outputs["Object"], camo_noise.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], fold_noise.inputs["Vector"])

    nt.links.new(camo_noise.outputs["Fac"], camo_ramp.inputs["Fac"])
    nt.links.new(camo_ramp.outputs["Color"], ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    nt.links.new(wave_x.outputs["Fac"], weave.inputs[0])
    nt.links.new(wave_z.outputs["Fac"], weave.inputs[1])
    nt.links.new(weave.outputs["Value"], bump_w.inputs["Height"])
    nt.links.new(fold_noise.outputs["Fac"], bump_f.inputs["Height"])
    nt.links.new(bump_w.outputs["Normal"], bump_f.inputs["Normal"])
    nt.links.new(bump_f.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_cordura_mat(name: str, base_rgb, dark_rgb, roughness=0.84, grid_scale=180.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grid_scale
    noise.inputs["Detail"].default_value = 8.0
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.15

    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (*dark_rgb, 1.0)
    c_mix.inputs[7].default_value = (*base_rgb, 1.0)

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.72

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.0012

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], c_mix.inputs[0])
    nt.links.new(c_mix.outputs[2], ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ── Precision-Fitted Parametric OPS-CORE FAST Tactical Helmet + NVG + Peltor ComTac + Clear Ballistic Glasses ──
def _mount_fast_helmet_and_glasses(
    rig: bpy.types.Object,
    eye_mid: Vector,
    col: bpy.types.Collection,
) -> None:
    shell_mat = _make_cordura_mat("Mat_FAST_HelmetShell", (0.032, 0.038, 0.026), (0.016, 0.020, 0.014), roughness=0.46, grid_scale=160.0)
    velcro_mat = _make_cordura_mat("Mat_FAST_Velcro", (0.022, 0.025, 0.018), (0.011, 0.013, 0.009), roughness=0.90, grid_scale=340.0)
    rail_mat = _make_cordura_mat("Mat_ARC_RailTan", (0.068, 0.056, 0.038), (0.036, 0.030, 0.020), roughness=0.40, grid_scale=190.0)
    peltor_mat = _make_cordura_mat("Mat_PeltorOD", (0.028, 0.036, 0.022), (0.014, 0.018, 0.011), roughness=0.38, grid_scale=220.0)
    nvg_mat = bpy.data.materials.new("Mat_WilcoxNVG")
    nbsdf = nvg_mat.node_tree.nodes["Principled BSDF"]
    nbsdf.inputs["Base Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    nbsdf.inputs["Metallic"].default_value = 0.88
    nbsdf.inputs["Roughness"].default_value = 0.28

    pad_mat = bpy.data.materials.new("Mat_EarPadBlack")
    pbsdf = pad_mat.node_tree.nodes["Principled BSDF"]
    pbsdf.inputs["Base Color"].default_value = (0.012, 0.013, 0.015, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.60

    h_root = bpy.data.objects.new("Hero_OPS_CORE_FAST_Helmet", None)
    col.objects.link(h_root)
    # Seat brow rim right above eyebrows so zero awkward bare forehead shows while keeping both eyes 100% clear!
    h_root.location = eye_mid + Vector((-0.090, 0.0, +0.025))

    # 1. Silky-Smooth Parametric High-Cut OPS-CORE FAST Shell (Continuous contour rings — ZERO jagged vertices!)
    bm = bmesh.new()
    n_u = 48
    n_v = 18
    rings = []
    # Top cap vertex
    top_v = bm.verts.new((0.0, 0.0, 0.114))
    for iv in range(1, n_v + 1):
        frac = iv / float(n_v)  # 0 (pole) -> 1 (smooth sculpted bottom rim!)
        ring = []
        for iu in range(n_u):
            az = (2.0 * math.pi * iu) / float(n_u)  # 0 = +X (brow), +/-pi/2 = ears, pi = -X (nape)
            # Smooth polar angle at bottom rim:
            # Front brow (az=0): ~84 deg; High-cut ear arch (|az|~95 deg): ~74 deg; Rear nape (|az|=pi): ~108 deg!
            ear_bump = math.exp(-((abs(abs(az) - 1.52)) / 0.55) ** 2)
            nape_drop = math.exp(-((math.pi - abs(az)) / 0.85) ** 2)
            rim_theta = math.radians(84.0 - 11.5 * ear_bump + 24.0 * nape_drop)
            theta = frac * rim_theta
            r_xy = math.sin(theta)
            z_u = math.cos(theta)
            # Slight tactical ballistic flare on lowest 18% of shell
            flare = 1.0 + 0.032 * max(0.0, (frac - 0.82) / 0.18) ** 2
            x = r_xy * math.cos(az) * 0.128 * flare
            y = r_xy * math.sin(az) * 0.106 * flare
            z = z_u * 0.114
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    # Connect top cap fan
    for iu in range(n_u):
        iu_n = (iu + 1) % n_u
        bm.faces.new((top_v, rings[0][iu], rings[0][iu_n]))
    # Connect smooth quad strips
    for iv in range(len(rings) - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(n_u):
            iu_n = (iu + 1) % n_u
            bm.faces.new((r0[iu], r1[iu], r1[iu_n], r0[iu_n]))

    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    dome_mesh = bpy.data.meshes.new("FAST_Dome_Mesh")
    dome_mesh.materials.append(shell_mat)
    bm.to_mesh(dome_mesh)
    bm.free()
    dome_obj = bpy.data.objects.new("FAST_HelmetDome", dome_mesh)
    col.objects.link(dome_obj)
    dome_obj.parent = h_root
    sol = dome_obj.modifiers.new("HelmetThickness", "SOLIDIFY")
    sol.thickness = 0.009
    sol.offset = 1.0
    bev = dome_obj.modifiers.new("HelmetRimBevel", "BEVEL")
    bev.width = 0.0022
    bev.segments = 2

    def _add_hpart(name, loc, scale, rot_deg=(0.0, 0.0, 0.0), mat=nvg_mat, bevel=0.003):
        bm_p = bmesh.new()
        bmesh.ops.create_cube(bm_p, size=1.0)
        bmesh.ops.scale(bm_p, vec=scale, verts=bm_p.verts)
        bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=bevel, segments=2, affect="EDGES")
        for f in bm_p.faces:
            f.smooth = True
        pm = bpy.data.meshes.new(name + "_Mesh")
        pm.materials.append(mat)
        bm_p.to_mesh(pm)
        bm_p.free()
        po = bpy.data.objects.new(name, pm)
        col.objects.link(po)
        po.parent = h_root
        po.location = loc
        po.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return po

    # 2. Wilcox L4G24 Front NVG Shroud Mount + Rear Counterweight Pouch (clean sleek profile, ZERO sticking-out blocks!)
    _add_hpart("FAST_NVG_Shroud", (0.123, 0.0, 0.048), (0.015, 0.050, 0.058), rot_deg=(0.0, -24.0, 0.0), mat=nvg_mat, bevel=0.004)
    _add_hpart("FAST_NVG_Core", (0.129, 0.0, 0.048), (0.013, 0.026, 0.032), rot_deg=(0.0, -24.0, 0.0), mat=pad_mat, bevel=0.002)
    _add_hpart("FAST_Counterweight", (-0.122, 0.0, 0.014), (0.028, 0.088, 0.064), rot_deg=(0.0, 12.0, 0.0), mat=velcro_mat, bevel=0.006)

    # 3. Flush Matte FDE ARC Rails + Mounted OD-Green Peltor ComTac Earmuffs + Boom Mic!
    for sgn, sname in ((+1.0, "L"), (-1.0, "R")):
        _add_hpart(f"FAST_ARC_Rail_{sname}", (0.018, sgn * 0.100, 0.026), (0.112, 0.013, 0.024), rot_deg=(sgn * -12.0, -4.0, sgn * -8.0), mat=rail_mat, bevel=0.003)
        _add_hpart(f"FAST_PeltorArm_{sname}", (-0.006, sgn * 0.108, -0.006), (0.016, 0.011, 0.048), rot_deg=(sgn * 6.0, 0.0, 0.0), mat=nvg_mat, bevel=0.002)
        _add_hpart(f"FAST_PeltorCup_{sname}", (-0.006, sgn * 0.098, -0.042), (0.066, 0.034, 0.084), mat=peltor_mat, bevel=0.012)
        _add_hpart(f"FAST_PeltorCushion_{sname}", (-0.006, sgn * 0.084, -0.042), (0.060, 0.016, 0.078), mat=pad_mat, bevel=0.006)
        _add_hpart(f"FAST_Chinstrap_{sname}", (0.024, sgn * 0.078, -0.095), (0.013, 0.005, 0.102), rot_deg=(sgn * 22.0, -24.0, 0.0), mat=velcro_mat, bevel=0.002)

    # Boom microphone extending from left Peltor cup cleanly below mouth line
    _add_hpart("FAST_BoomMicArm", (0.055, +0.076, -0.092), (0.112, 0.006, 0.006), rot_deg=(0.0, 12.0, -34.0), mat=nvg_mat, bevel=0.001)
    _add_hpart("FAST_BoomMicFoam", (0.102, +0.040, -0.104), (0.024, 0.014, 0.014), mat=pad_mat, bevel=0.004)

    _parent_keep_world_to_bone(h_root, rig, "head")


# ── Contoured Dark Ranger-Green Crye JPC Plate Carrier + Collar Yoke + Cobra Belt ──
def _build_tactical_gear_rigged(rig: bpy.types.Object, col: bpy.types.Collection) -> None:
    bpy.context.view_layer.update()
    pb_sp3 = rig.pose.bones["spine03"]
    pb_sp1 = rig.pose.bones.get("spine01") or rig.pose.bones["spine02"]
    pb_pelvis = rig.pose.bones.get("pelvis") or rig.pose.bones["spine05"]

    chest_w = rig.matrix_world @ pb_sp3.head
    neck_base_w = rig.matrix_world @ pb_sp1.tail
    waist_w = rig.matrix_world @ pb_pelvis.head

    cordura_mat = _make_cordura_mat("Mat_Cordura_RangerGreen", (0.036, 0.042, 0.026), (0.018, 0.022, 0.013), roughness=0.82)
    webbing_mat = _make_cordura_mat("Mat_MOLLE_Webbing", (0.022, 0.026, 0.016), (0.011, 0.013, 0.008), grid_scale=280.0, roughness=0.86)
    collar_mat = _make_cordura_mat("Mat_CombatCollar_Dark", (0.024, 0.028, 0.019), (0.012, 0.014, 0.010), grid_scale=110.0)
    belt_mat = _make_cordura_mat("Mat_DutyBelt_Tan", (0.034, 0.030, 0.022), (0.016, 0.014, 0.010), roughness=0.72)

    metal_mat = bpy.data.materials.new("Mat_TacticalGunmetal")
    mbsdf = metal_mat.node_tree.nodes["Principled BSDF"]
    mbsdf.inputs["Base Color"].default_value = (0.036, 0.038, 0.044, 1.0)
    mbsdf.inputs["Metallic"].default_value = 0.88
    mbsdf.inputs["Roughness"].default_value = 0.26

    cobra_mat = bpy.data.materials.new("Mat_CobraBuckleBrass")
    cbsdf = cobra_mat.node_tree.nodes["Principled BSDF"]
    cbsdf.inputs["Base Color"].default_value = (0.34, 0.26, 0.13, 1.0)
    cbsdf.inputs["Metallic"].default_value = 0.92
    cbsdf.inputs["Roughness"].default_value = 0.25

    patch_mat = bpy.data.materials.new("Mat_TacticalVelcroPatch")
    pbsdf = patch_mat.node_tree.nodes["Principled BSDF"]
    pbsdf.inputs["Base Color"].default_value = (0.014, 0.018, 0.028, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.90

    patch_stripe_mat = bpy.data.materials.new("Mat_TacticalPatchStripe")
    psbsdf = patch_stripe_mat.node_tree.nodes["Principled BSDF"]
    psbsdf.inputs["Base Color"].default_value = (0.24, 0.22, 0.18, 1.0)
    psbsdf.inputs["Roughness"].default_value = 0.82

    mag_mat = bpy.data.materials.new("Mat_PMAG_Polymer")
    mgbsdf = mag_mat.node_tree.nodes["Principled BSDF"]
    mgbsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.022, 1.0)
    mgbsdf.inputs["Roughness"].default_value = 0.40

    def _add_box(parent, name, loc, scale, rot_deg=(0.0, 0.0, 0.0), mat=cordura_mat, bevel=0.008, curve_y=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=3, use_grid_fill=True)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        if abs(curve_y) > 1e-5:
            for v in bm.verts:
                v.co.x -= curve_y * (v.co.y * v.co.y)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0.0) > 0.6], offset=bevel, segments=2, affect="EDGES")
        for f in bm.faces:
            f.smooth = True
        mesh = bpy.data.meshes.new(name + "_Mesh")
        mesh.materials.append(mat)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.parent = parent
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return obj

    # Seamless High Tactical Zip Collar Yoke
    collar_root = bpy.data.objects.new("Hero_CombatCollar", None)
    col.objects.link(collar_root)
    collar_root.location = neck_base_w + Vector((0.002, 0.0, -0.036))

    bm_col = bmesh.new()
    bmesh.ops.create_cone(bm_col, cap_ends=False, segments=36, radius1=0.168, radius2=0.068, depth=0.106)
    for v in bm_col.verts:
        if v.co.z < 0.0:
            v.co.x *= 0.80
            v.co.y *= 1.12
    for f in bm_col.faces:
        f.smooth = True
    col_mesh = bpy.data.meshes.new("CombatCollar_Mesh")
    col_mesh.materials.append(collar_mat)
    bm_col.to_mesh(col_mesh)
    bm_col.free()
    col_obj = bpy.data.objects.new("CombatCollar_Ring", col_mesh)
    col.objects.link(col_obj)
    col_obj.parent = collar_root
    sol_c = col_obj.modifiers.new("CollarSolidify", "SOLIDIFY")
    sol_c.thickness = 0.004
    _add_box(collar_root, "CombatCollar_Zipper", (0.092, 0.0, -0.008), (0.010, 0.009, 0.092), rot_deg=(0.0, -26.0, 0.0), mat=metal_mat, bevel=0.002)
    _parent_keep_world_to_bone(collar_root, rig, "spine02")

    # Contoured Crye JPC Plate Carrier positioned HIGH on upper chest/sternum (+0.140m above spine03!)
    root = bpy.data.objects.new("Hero_PlateCarrierVest", None)
    col.objects.link(root)
    root.location = chest_w + Vector((0.022, 0.0, 0.140))

    _add_box(root, "Vest_FrontPlate", (0.142, 0.0, 0.028), (0.044, 0.285, 0.355), rot_deg=(0.0, -7.0, 0.0), mat=cordura_mat, bevel=0.013, curve_y=1.12)
    _add_box(root, "Vest_AdminPanel", (0.164, 0.0, 0.132), (0.015, 0.215, 0.086), rot_deg=(0.0, -7.0, 0.0), mat=webbing_mat, bevel=0.004, curve_y=1.08)
    _add_box(root, "Vest_PatchBase", (0.174, 0.0, 0.135), (0.006, 0.095, 0.054), rot_deg=(0.0, -7.0, 0.0), mat=patch_mat, bevel=0.002)
    for si, sz in enumerate((-0.015, -0.005, 0.005, 0.015)):
        _add_box(root, f"Vest_PatchStripe_{si}", (0.177, 0.0, 0.135 + sz), (0.003, 0.082, 0.0045), rot_deg=(0.0, -7.0, 0.0), mat=patch_stripe_mat, bevel=0.001)
    for mi, mz in enumerate((-0.115, -0.068, -0.020, 0.028, 0.075)):
        _add_box(root, f"Vest_MOLLE_{mi}", (0.162, 0.0, mz), (0.011, 0.268, 0.021), rot_deg=(0.0, -7.0, 0.0), mat=webbing_mat, bevel=0.002, curve_y=1.10)
    _add_box(root, "Vest_BackPlate", (-0.114, 0.0, 0.035), (0.038, 0.260, 0.345), rot_deg=(0.0, 4.0, 0.0), mat=cordura_mat, bevel=0.012, curve_y=-0.90)
    for side_s, sy in (("L", +0.150), ("R", -0.150)):
        for bi, bz in enumerate((-0.095, -0.055, -0.015)):
            _add_box(root, f"Vest_CummBand_{side_s}_{bi}", (0.016, sy, bz), (0.220, 0.018, 0.028), mat=webbing_mat, bevel=0.003)
    for side_s, sy in (("L", +0.114), ("R", -0.114)):
        _add_box(root, f"Vest_Strap_{side_s}", (0.012, sy, 0.220), (0.240, 0.074, 0.028), rot_deg=(0.0, 4.0, 0.0), mat=cordura_mat, bevel=0.007)
        _add_box(root, f"Vest_StrapPad_{side_s}", (0.045, sy, 0.226), (0.140, 0.080, 0.015), rot_deg=(0.0, 4.0, 0.0), mat=webbing_mat, bevel=0.004)
        _add_box(root, f"Vest_ShoulderBuckle_{side_s}", (0.118, sy, 0.194), (0.018, 0.046, 0.038), rot_deg=(0.0, -24.0, 0.0), mat=metal_mat, bevel=0.003)
    for i, py in enumerate((-0.086, 0.0, 0.086)):
        x_curve = 0.175 - 1.12 * (py * py)
        _add_box(root, f"Vest_MagPouch_{i}", (x_curve, py, -0.055), (0.046, 0.072, 0.142), rot_deg=(0.0, -7.0, 0.0), mat=cordura_mat, bevel=0.008)
        _add_box(root, f"Vest_MagStrapA_{i}", (x_curve + 0.023, py, -0.030), (0.008, 0.070, 0.020), rot_deg=(0.0, -7.0, 0.0), mat=webbing_mat, bevel=0.002)
        _add_box(root, f"Vest_MagStrapB_{i}", (x_curve + 0.023, py, -0.080), (0.008, 0.070, 0.020), rot_deg=(0.0, -7.0, 0.0), mat=webbing_mat, bevel=0.002)
        _add_box(root, f"Vest_PMAG_{i}", (x_curve - 0.002, py, 0.022), (0.026, 0.056, 0.046), rot_deg=(0.0, -7.0, 0.0), mat=mag_mat, bevel=0.004)
        _add_box(root, f"Vest_BungeeTab_{i}", (x_curve + 0.012, py, 0.046), (0.012, 0.028, 0.014), rot_deg=(0.0, -7.0, 0.0), mat=metal_mat, bevel=0.002)
    _add_box(root, "Vest_Radio", (0.150, +0.148, 0.010), (0.042, 0.050, 0.125), rot_deg=(0.0, -7.0, 14.0), mat=mag_mat, bevel=0.006)
    _add_box(root, "Vest_RadioPTT", (0.170, +0.106, 0.148), (0.022, 0.036, 0.048), rot_deg=(0.0, -7.0, 0.0), mat=mag_mat, bevel=0.004)
    _add_box(root, "Vest_RadioAntenna", (0.148, +0.158, 0.158), (0.007, 0.007, 0.185), mat=metal_mat, bevel=0.002)
    _parent_keep_world_to_bone(root, rig, "spine03")

    # Tactical Duty Belt + Cobra Buckle
    belt_root = bpy.data.objects.new("Hero_DutyBelt", None)
    col.objects.link(belt_root)
    belt_root.location = waist_w + Vector((0.010, 0.0, 0.045))
    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=False, segments=32, radius1=0.175, radius2=0.175, depth=0.048)
    for v in bm_b.verts:
        v.co.x *= 0.78
    for f in bm_b.faces:
        f.smooth = True
    belt_mesh = bpy.data.meshes.new("DutyBelt_Mesh")
    belt_mesh.materials.append(belt_mat)
    bm_b.to_mesh(belt_mesh)
    bm_b.free()
    belt_obj = bpy.data.objects.new("DutyBelt_Band", belt_mesh)
    col.objects.link(belt_obj)
    belt_obj.parent = belt_root
    sol_b = belt_obj.modifiers.new("BeltSolidify", "SOLIDIFY")
    sol_b.thickness = 0.010
    _add_box(belt_root, "DutyBelt_CobraBuckle", (0.144, 0.0, 0.0), (0.020, 0.072, 0.052), mat=metal_mat, bevel=0.004)
    _add_box(belt_root, "DutyBelt_CobraClipL", (0.148, +0.028, 0.0), (0.016, 0.018, 0.036), mat=cobra_mat, bevel=0.003)
    _add_box(belt_root, "DutyBelt_CobraClipR", (0.148, -0.028, 0.0), (0.016, 0.018, 0.036), mat=cobra_mat, bevel=0.003)
    _add_box(belt_root, "DutyBelt_DumpPouch", (-0.015, +0.185, -0.055), (0.115, 0.065, 0.155), mat=cordura_mat, bevel=0.012)
    _add_box(belt_root, "DutyBelt_SidePouch", (0.035, -0.180, -0.025), (0.085, 0.042, 0.115), mat=cordura_mat, bevel=0.008)
    _parent_keep_world_to_bone(belt_root, rig, pb_pelvis.name)


# ── Analytical 2-Bone Arm IK & Finger Rigging Helpers ──
def _set_quat_continuous(pb: bpy.types.PoseBone, q_new: Quaternion, prev_quats: dict[str, Quaternion], frame: int | None) -> None:
    prev = prev_quats.get(pb.name)
    if prev is not None and prev.dot(q_new) < 0.0:
        q_new = -q_new
    prev_quats[pb.name] = q_new.copy()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = q_new
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _set_char_rot_cont(rig, bone_name, rx_deg, ry_deg, rz_deg, prev_quats, frame=None):
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    r_char = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    q_local = (m_rest.inverted() @ r_char @ m_rest).to_quaternion()
    _set_quat_continuous(pb, q_local, prev_quats, frame=frame)


def _pose_bone_abs_rig(rig, bone_name, r_target_rig: Matrix, prev_quats, frame=None):
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = pb.bone.matrix_local.to_3x3()
    if pb.parent is not None:
        r_parent_rig = pb.parent.matrix.to_3x3() @ pb.parent.bone.matrix_local.to_3x3().inverted()
        r_rel = r_parent_rig.inverted() @ r_target_rig
    else:
        r_rel = r_target_rig
    q_local = (m_rest.inverted() @ r_rel @ m_rest).to_quaternion()
    _set_quat_continuous(pb, q_local, prev_quats, frame=frame)


def _basis_from_dir_hinge(y_dir: Vector, hinge_x: Vector) -> Matrix:
    y_ax = y_dir.normalized()
    x_ax = hinge_x - y_ax * hinge_x.dot(y_ax)
    if x_ax.length < 1e-6:
        ref = Vector((1.0, 0.0, 0.0)) if abs(y_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = y_ax.cross(ref)
    x_ax.normalize()
    z_ax = x_ax.cross(y_ax).normalized()
    return Matrix((x_ax, y_ax, z_ax)).transposed()


def _basis_from_dir_pole(y_dir: Vector, pole_z: Vector) -> Matrix:
    y_ax = y_dir.normalized()
    z_ax = pole_z - y_ax * pole_z.dot(y_ax)
    if z_ax.length < 1e-6:
        ref = Vector((0.0, 0.0, 1.0)) if abs(y_ax.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        z_ax = ref - y_ax * ref.dot(y_ax)
    z_ax.normalize()
    x_ax = y_ax.cross(z_ax).normalized()
    return Matrix((x_ax, y_ax, z_ax)).transposed()


def _pose_clavicle_arm_to_world_target(
    rig, hand: str, grip_target_w, hand_fwd_w, hand_palm_w, pole_w, clav_ua_hint_deg, prev_quats, palm_offset_m=0.010, frame=None
) -> None:
    hand_l = "left" if hand.lower().startswith("l") else "right"
    side_u = "L" if hand_l == "left" else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    mc.apply_arm_with_clavicle(rig, hand_l, clav_ua_hint_deg, (-18.0, 0.0, 0.0), frame=frame)
    pb_clav = rig.pose.bones.get(f"clavicle.{side_u}")
    if pb_clav is not None:
        _set_quat_continuous(pb_clav, pb_clav.rotation_quaternion.copy(), prev_quats, frame=frame)
    for tw in (f"upperarm02.{side_u}", f"lowerarm02.{side_u}"):
        if tw in rig.pose.bones:
            _set_quat_continuous(rig.pose.bones[tw], Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame=frame)
    bpy.context.view_layer.update()

    inv_rig = rig.matrix_world.inverted()
    inv_rig3 = inv_rig.to_3x3()

    b_ua = rig.data.bones[f"upperarm01.{side_u}"]
    b_la = rig.data.bones[f"lowerarm01.{side_u}"]
    b_wr = rig.data.bones[f"wrist.{side_u}"]
    b_kn = rig.data.bones.get(f"finger2-1.{side_u}") or rig.data.bones.get(f"finger3-1.{side_u}")
    b_f2 = rig.data.bones.get(f"finger2-1.{side_u}")
    b_f5 = rig.data.bones.get(f"finger5-1.{side_u}")

    rest_v1 = (b_la.head_local - b_ua.head_local).normalized()
    rest_v2 = (b_wr.head_local - b_la.head_local).normalized()
    rest_hinge1 = rest_v1.cross(Vector((0.0, 1.0, 0.0))).normalized()
    f_rest1 = _basis_from_dir_hinge(rest_v1, rest_hinge1)
    f_rest2 = _basis_from_dir_hinge(rest_v2, rest_hinge1)

    hand_fwd_rest = ((b_kn.head_local - b_wr.head_local) if b_kn else (b_wr.tail_local - b_wr.head_local)).normalized()
    palm_guess = Vector((-side_sgn, 0.0, 0.0))
    if b_f2 is not None and b_f5 is not None:
        v_idx = b_f2.head_local - b_wr.head_local
        v_pnk = b_f5.head_local - b_wr.head_local
        cand_palm = v_pnk.cross(v_idx) if side_u == "L" else v_idx.cross(v_pnk)
        if cand_palm.length > 1e-6:
            cand_palm.normalize()
            if cand_palm.dot(palm_guess) > 0.0:
                palm_guess = cand_palm
    f_rest_hand = _basis_from_dir_pole(hand_fwd_rest, palm_guess)
    grip_dist = ((b_kn.head_local - b_wr.head_local).length + 0.015) if b_kn else 0.072

    tgt_fwd_r = (inv_rig3 @ Vector(hand_fwd_w)).normalized()
    tgt_palm_r = (inv_rig3 @ Vector(hand_palm_w)).normalized()
    f_tgt_hand = _basis_from_dir_pole(tgt_fwd_r, tgt_palm_r)
    r_wrist_tgt = f_tgt_hand @ f_rest_hand.inverted()

    grip_tgt_r = inv_rig @ Vector(grip_target_w)
    pole_r = (inv_rig3 @ Vector(pole_w)).normalized()
    wrist_tgt_r = grip_tgt_r - tgt_fwd_r * grip_dist - tgt_palm_r * palm_offset_m

    pb_ua = rig.pose.bones[f"upperarm01.{side_u}"]
    pb_kn = rig.pose.bones.get(f"finger3-1.{side_u}") or rig.pose.bones.get(f"finger2-2.{side_u}")
    l1 = (b_la.head_local - b_ua.head_local).length
    l2 = (b_wr.head_local - b_la.head_local).length

    for _it in range(2):
        s_pos = pb_ua.head.copy()
        d_vec = wrist_tgt_r - s_pos
        d = min(max(d_vec.length, abs(l1 - l2) + 0.008), l1 + l2 - 0.004)
        u_dir = d_vec.normalized() if d_vec.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        p_perp = pole_r - u_dir * pole_r.dot(u_dir)
        if p_perp.length < 1e-6:
            p_perp = Vector((side_sgn * 0.5, 0.4, -0.75)).normalized()
            p_perp = (p_perp - u_dir * p_perp.dot(u_dir)).normalized()
        else:
            p_perp.normalize()
        cos_a = max(-0.998, min(0.998, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        e_pos = s_pos + u_dir * (l1 * cos_a) + p_perp * (l1 * sin_a)
        w_pos = s_pos + u_dir * d
        hinge_x = u_dir.cross(p_perp).normalized()

        _pose_bone_abs_rig(
            rig, f"upperarm01.{side_u}",
            _basis_from_dir_hinge((e_pos - s_pos).normalized(), hinge_x) @ f_rest1.inverted(),
            prev_quats, frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(
            rig, f"lowerarm01.{side_u}",
            _basis_from_dir_hinge((w_pos - e_pos).normalized(), hinge_x) @ f_rest2.inverted(),
            prev_quats, frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"wrist.{side_u}", r_wrist_tgt, prev_quats, frame=frame)
        bpy.context.view_layer.update()
        if pb_kn is not None:
            err = grip_tgt_r - (pb_kn.head + tgt_palm_r * (palm_offset_m * 0.85))
            if err.length < 0.002:
                break
            wrist_tgt_r = wrist_tgt_r + err * 0.85


def _apply_tactical_fingers(rig, hand: str, curl: float, index_curl: float, thumb_curl: float = 0.50, frame: int | None = None) -> None:
    hand_l = "left" if hand.lower().startswith("l") else "right"
    side_u = "L" if hand_l == "left" else "R"
    mc.apply_hand_gesture(rig, hand_l, "relaxed", frame=frame)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)
    for d_slot, f_idx in enumerate(digit_indices):
        c_here = _clamp(index_curl if d_slot == 0 else curl, 0.0, 1.0)
        base_deg = _lerp(18.0, 86.0, c_here) + (0.0 if d_slot == 0 else d_slot * 1.5)
        for seg, mult in ((1, 0.90), (2, 1.08), (3, 0.72)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    thm_deg = _lerp(12.0, 50.0, _clamp(thumb_curl, 0.0, 1.0))
    if has_f5:
        for seg, mult in ((1, 0.40), (2, 0.80), (3, 0.70)):
            bname = f"finger1-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)


def _add_area_light(name: str, col, loc, target, energy: float, size: float, size_y: float | None = None,
                    rgb=(1.0, 1.0, 1.0), spread_deg: float = 85.0, diff_fac: float = 1.0, spec_fac: float = 1.0):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = float(energy)
    ld.color = tuple(rgb)
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = float(size)
        ld.size_y = float(size_y)
    else:
        ld.shape = "DISK"
        ld.size = float(size)
    ld.spread = math.radians(spread_deg)
    ld.diffuse_factor = float(diff_fac)
    ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return obj


def build_and_render(
    ar15_glb: str,
    helmet_glb: str,
    helmet_rot_z_deg: float,
    out_dir: str,
    device: str = "GPU",
    samples: int = 24,
    res_x: int = 1080,
    res_y: int = 1920,
    frames: list[int] | None = None,
) -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.fps = FPS
    scene.render.engine = "CYCLES"

    if device.upper() == "GPU":
        scene.cycles.device = "GPU"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type != "CPU")
    else:
        scene.cycles.device = "CPU"

    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.024
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 16
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42

    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    scene.view_settings.exposure = -0.38

    # Dark Dramatic Rim-Lit Tactical Armory World
    world = bpy.data.worlds.new("DarkArmoryWorld")
    scene.world = world
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    w_out = wn.new("ShaderNodeOutputWorld")
    w_bg = wn.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.006, 0.009, 0.014, 1.0)
    w_bg.inputs["Strength"].default_value = 0.16
    wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    col = scene.collection

    # Dark Architectural Tactical Armory Backdrop (Ribbed Steel/Concrete Wall, I-Beams, Subtle Off-Axis Accent Strips!)
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("ArmoryConcrete")
    fbsdf = fmat.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.018, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.36
    floor.data.materials.append(fmat)

    wall_mat = bpy.data.materials.new("ArmoryRibWall")
    wbsdf = wall_mat.node_tree.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.014, 0.017, 0.022, 1.0)
    wbsdf.inputs["Metallic"].default_value = 0.58
    wbsdf.inputs["Roughness"].default_value = 0.44

    beam_mat = bpy.data.materials.new("ArmorySteelBeam")
    bmbsdf = beam_mat.node_tree.nodes["Principled BSDF"]
    bmbsdf.inputs["Base Color"].default_value = (0.010, 0.012, 0.016, 1.0)
    bmbsdf.inputs["Metallic"].default_value = 0.84
    bmbsdf.inputs["Roughness"].default_value = 0.32

    sconce_mat = bpy.data.materials.new("ArmoryAmberStrip")
    scnt = sconce_mat.node_tree
    scnt.nodes.clear()
    scout = scnt.nodes.new("ShaderNodeOutputMaterial")
    scem = scnt.nodes.new("ShaderNodeEmission")
    scem.inputs["Color"].default_value = (1.0, 0.44, 0.12, 1.0)
    scem.inputs["Strength"].default_value = 5.5
    scnt.links.new(scem.outputs["Emission"], scout.inputs["Surface"])

    cool_strip_mat = bpy.data.materials.new("ArmoryCoolStrip")
    csnt = cool_strip_mat.node_tree
    csnt.nodes.clear()
    csout = csnt.nodes.new("ShaderNodeOutputMaterial")
    csem = csnt.nodes.new("ShaderNodeEmission")
    csem.inputs["Color"].default_value = (0.30, 0.68, 1.0, 1.0)
    csem.inputs["Strength"].default_value = 4.5
    csnt.links.new(csem.outputs["Emission"], csout.inputs["Surface"])

    # Back wall & diagonal angled concrete bunker wall behind operator (-X / +Y behind camera axis)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.4, 1.8, 1.8), scale=(0.2, 8.0, 4.2), rotation=(0.0, 0.0, math.radians(-30.0)))
    bpy.context.active_object.data.materials.append(wall_mat)
    # Structural vertical I-beam pillars + subtle off-axis backlit strips (never behind operator's head!)
    for idx_p, (px, py) in enumerate(((-2.5, 0.4), (-1.9, 1.7), (-1.1, 2.9), (-2.9, -0.8))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 1.8), scale=(0.24, 0.22, 4.2), rotation=(0.0, 0.0, math.radians(-30.0)))
        bpy.context.active_object.data.materials.append(beam_mat)
        if idx_p == 0:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px + 0.12, py - 0.08, 1.85), scale=(0.03, 0.04, 0.70), rotation=(0.0, 0.0, math.radians(-30.0)))
            bpy.context.active_object.data.materials.append(cool_strip_mat)
        elif idx_p == 2:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px + 0.12, py - 0.10, 1.35), scale=(0.04, 0.30, 0.06), rotation=(0.0, 0.0, math.radians(-30.0)))
            bpy.context.active_object.data.materials.append(sconce_mat)
    # Horizontal architectural steel gantry rail overhead in background
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.8, 1.5, 2.45), scale=(0.18, 7.0, 0.16), rotation=(0.0, 0.0, math.radians(-30.0)))
    bpy.context.active_object.data.materials.append(beam_mat)

    # ── 1. Create Rigged Clean-Shaven 4K-Face Tactical Soldier Facing +X ──
    cfg = {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.76,
        "weight": 0.45,
        "height": 0.62,
        "caucasian": 0.80,
        "african": 0.10,
        "asian": 0.10,
        "skin_assets": ["middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo"],
        "eyebrow_assets": ["eyebrow002.mhclo"],
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
    }
    actor = mc.create_realistic_scientist(
        name="Hero_Operator",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=90.0,
        cfg=cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

    # Hide default hair (wearing smooth precision-fitted OPS-CORE FAST Helmet!)
    if equipped.get("Hair") is not None:
        equipped["Hair"].hide_render = True
        equipped["Hair"].hide_viewport = True

    warm_grade_mpfb_skin(body, gamma=1.28, saturation=1.18, value=0.46)
    _apply_attribute_photoreal_eyes(equipped.get("Eyes"), iris_rgb=(0.16, 0.095, 0.042), inner_rgb=(0.28, 0.165, 0.062))
    _darken_eyebrows(equipped.get("Eyebrows"))

    # AAA Dark Multicam Ripstop Combat Shirt & Cargo Pants + Tan Tactical Boots
    multicam_shirt = _make_multicam_ripstop_mat("Mat_Multicam_Shirt", scale=22.0, roughness=0.88)
    multicam_pants = _make_multicam_ripstop_mat("Mat_Multicam_Pants", scale=20.0, roughness=0.88)
    boots_mat = _make_cordura_mat("Mat_DesertBoots", (0.10, 0.078, 0.050), (0.045, 0.036, 0.022), roughness=0.65)
    for k, m in (("Shirt", multicam_shirt), ("Pants", multicam_pants), ("Shoes", boots_mat)):
        if equipped.get(k) is not None and equipped[k].data is not None:
            equipped[k].data.materials.clear()
            equipped[k].data.materials.append(m)

    mc.apply_natural_stance(rig, frame=1)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    eye_obj = equipped.get("Eyes")
    eye_verts_w = [eye_obj.matrix_world @ v.co for v in eye_obj.data.vertices]
    l_eye_w = max((p for p in eye_verts_w if p.y > 0.0), key=lambda p: p.x)
    r_eye_w = max((p for p in eye_verts_w if p.y < 0.0), key=lambda p: p.x)
    eye_mid = (l_eye_w + r_eye_w) * 0.5
    print(f"[Hybrid AAA] eye_mid={tuple(round(v, 3) for v in eye_mid)}", flush=True)

    _mount_fast_helmet_and_glasses(rig, eye_mid, col)
    _build_tactical_gear_rigged(rig, col)

    # ── 2. Import AAA Textured Suppressed AR-15 / M4A1 Centered Strictly on Right-Hand Pistol Grip `(0,0,0)`! ──
    rifle_pivot = bpy.data.objects.new("AR15_PistolGripPivot", None)
    col.objects.link(rifle_pivot)

    ar_scale = 0.43  # Realistic 85.6 cm Suppressed M4A1 CQB Carbine!
    ar_align = bpy.data.objects.new("AR15_Align", None)
    col.objects.link(ar_align)
    ar_align.parent = rifle_pivot
    ar_align.rotation_mode = "XYZ"
    ar_align.rotation_euler = (0.0, 0.0, math.radians(180.0))
    ar_align.scale = (ar_scale, ar_scale, ar_scale)
    ar_align.location = (0.44 * ar_scale, 0.0, 0.14 * ar_scale)

    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ar15_glb))
    ar_objs = [o for o in bpy.data.objects if o not in before_objs]
    _enhance_textured_glb_materials(ar_objs, roughness_floor=0.34, bump_strength=0.07)

    for o in ar_objs:
        if o.parent is None:
            o.parent = ar_align

    # Exact measured rifle attachment points in rifle_pivot space (with suppressor pointing +X!):
    foregrip_local = Vector((0.68 * ar_scale, +0.014, 0.10 * ar_scale))   # Left support hand on angled foregrip!
    muzzle_local = Vector((1.44 * ar_scale, 0.0, 0.25 * ar_scale))        # Suppressor tip (+62cm forward)!
    eject_local = Vector((0.30 * ar_scale, -0.06 * ar_scale, 0.25 * ar_scale))  # Ejection port (-Y right side)!

    # Organic Turbulent Suppressed AR-15 Fireball & Spark Plume (Noise-Displaced + Wispy Flame Falloff!)
    flash_root = bpy.data.objects.new("MuzzleFlash_Root", None)
    col.objects.link(flash_root)
    flash_root.parent = rifle_pivot
    flash_root.location = muzzle_local

    flash_mat = bpy.data.materials.new("Mat_SuppressorFlash")
    fnt = flash_mat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    fmix = fnt.nodes.new("ShaderNodeMixShader")
    ftrans = fnt.nodes.new("ShaderNodeBsdfTransparent")
    fem = fnt.nodes.new("ShaderNodeEmission")
    fem.inputs["Strength"].default_value = 34.0

    ftc = fnt.nodes.new("ShaderNodeTexCoord")
    fnoise = fnt.nodes.new("ShaderNodeTexNoise")
    fnoise.inputs["Scale"].default_value = 28.0
    fnoise.inputs["Detail"].default_value = 8.0
    fnoise.inputs["Distortion"].default_value = 1.6
    flw = fnt.nodes.new("ShaderNodeLayerWeight")
    flw.inputs["Blend"].default_value = 0.52

    # Flame color gradient: white-gold plasma core -> fiery orange -> deep crimson tip!
    framp = fnt.nodes.new("ShaderNodeValToRGB")
    fcr = framp.color_ramp
    fcr.elements[0].position = 0.20
    fcr.elements[0].color = (1.0, 0.16, 0.01, 1.0)
    fcr.elements[1].position = 0.85
    fcr.elements[1].color = (1.0, 0.90, 0.55, 1.0)
    fmid = fcr.elements.new(0.55)
    fmid.color = (1.0, 0.44, 0.05, 1.0)

    # Wispy alpha erosion so edges dissolve like real fiery gas, NEVER hard solid cone edges!
    fpow = fnt.nodes.new("ShaderNodeMath")
    fpow.operation = "MULTIPLY"
    fop_ramp = fnt.nodes.new("ShaderNodeValToRGB")
    fop_ramp.color_ramp.elements[0].position = 0.18
    fop_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    fop_ramp.color_ramp.elements[1].position = 0.62
    fop_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    fnt.links.new(ftc.outputs["Object"], fnoise.inputs["Vector"])
    fnt.links.new(fnoise.outputs["Fac"], framp.inputs["Fac"])
    fnt.links.new(framp.outputs["Color"], fem.inputs["Color"])
    fnt.links.new(fnoise.outputs["Fac"], fpow.inputs[0])
    fnt.links.new(flw.outputs["Facing"], fpow.inputs[1])
    fnt.links.new(fpow.outputs["Value"], fop_ramp.inputs["Fac"])
    # Facing=0 at grazing edge -> Transparent; core -> Emission!
    fnt.links.new(fop_ramp.outputs["Color"], fmix.inputs["Fac"])
    fnt.links.new(ftrans.outputs["BSDF"], fmix.inputs[1])
    fnt.links.new(fem.outputs["Emission"], fmix.inputs[2])
    fnt.links.new(fmix.outputs["Shader"], fout.inputs["Surface"])

    # Sculpted organic flame core + turbulent outer flame wisps (compact realistic suppressed muzzle blast!)
    rng_f = random.Random(42)
    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(bm_fl, subdivisions=3, radius=1.0)
    for v in bm_fl.verts:
        # Elongate forward along +X like a turbulent fiery jet puff (10.5cm long, 3.6cm wide)
        taper = max(0.25, 1.0 - max(0.0, v.co.x) * 0.65)
        jitter = 0.78 + 0.44 * rng_f.random()
        v.co.x = (v.co.x + 0.85) * 0.062 * jitter
        v.co.y *= 0.028 * taper * jitter
        v.co.z *= 0.028 * taper * jitter
    for f_face in bm_fl.faces:
        f_face.smooth = True
    fl_mesh = bpy.data.meshes.new("SuppressorFlashCore_Mesh")
    fl_mesh.materials.append(flash_mat)
    bm_fl.to_mesh(fl_mesh)
    bm_fl.free()
    f_jet = bpy.data.objects.new("SuppressorFlash_Jet", fl_mesh)
    col.objects.link(f_jet)
    f_jet.parent = flash_root
    f_jet.visible_shadow = False

    # Add 5 fast flying orange-white hot powder spark streaks shooting out of suppressor tip!
    for si in range(5):
        ang = si * 1.25 + 0.3
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=6,
            radius=0.0018,
            depth=0.065 + (si % 3) * 0.025,
            location=(0.08 + si * 0.022, math.cos(ang) * 0.026, math.sin(ang) * 0.026),
            rotation=(0.0, math.radians(90.0 + math.sin(ang) * 14.0), math.radians(math.cos(ang) * 14.0)),
        )
        sp = bpy.context.active_object
        sp.name = f"SuppressorSpark_{si}"
        sp.parent = flash_root
        sp.visible_shadow = False
        sp.data.materials.append(flash_mat)

    flash_light_data = bpy.data.lights.new("MuzzleFlash_Light", type="POINT")
    flash_light_data.energy = 0.0
    flash_light_data.color = (1.0, 0.46, 0.12)
    flash_light_data.shadow_soft_size = 0.10
    flash_light = bpy.data.objects.new("MuzzleFlash_Light", flash_light_data)
    col.objects.link(flash_light)
    flash_light.parent = rifle_pivot
    flash_light.location = muzzle_local + Vector((0.06, -0.08, 0.02))

    # 5.56mm Brass Casings, Glowing Tracer & Suppressor Gas Smoke
    brass_mat = bpy.data.materials.new("Mat_Brass556")
    bbsdf = brass_mat.node_tree.nodes["Principled BSDF"]
    bbsdf.inputs["Base Color"].default_value = (0.95, 0.74, 0.28, 1.0)
    bbsdf.inputs["Metallic"].default_value = 1.0
    bbsdf.inputs["Roughness"].default_value = 0.15

    bullet_mat = bpy.data.materials.new("Mat_Tracer556")
    blnt = bullet_mat.node_tree
    blnt.nodes.clear()
    blout = blnt.nodes.new("ShaderNodeOutputMaterial")
    blem = blnt.nodes.new("ShaderNodeEmission")
    blem.inputs["Color"].default_value = (1.0, 0.75, 0.28, 1.0)
    blem.inputs["Strength"].default_value = 34.0
    blnt.links.new(blem.outputs["Emission"], blout.inputs["Surface"])

    smoke_mat = bpy.data.materials.new("Mat_SuppressorGas")
    snt = smoke_mat.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    smix = snt.nodes.new("ShaderNodeMixShader")
    strans = snt.nodes.new("ShaderNodeBsdfTransparent")
    sbsdf = snt.nodes.new("ShaderNodeBsdfPrincipled")
    sbsdf.inputs["Base Color"].default_value = (0.70, 0.72, 0.76, 1.0)
    sbsdf.inputs["Roughness"].default_value = 0.95
    smix.inputs["Fac"].default_value = 0.20
    snt.links.new(strans.outputs["BSDF"], smix.inputs[1])
    snt.links.new(sbsdf.outputs["BSDF"], smix.inputs[2])
    snt.links.new(smix.outputs["Shader"], sout.inputs["Surface"])

    casings, bullets, smokes = [], [], []
    for idx in range(len(SHOT_FRAMES)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0046, depth=0.038, location=(0, 0, -5))
        c = bpy.context.active_object
        c.name = f"Brass556_{idx}"
        c.data.materials.append(brass_mat)
        casings.append(c)

        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0036, depth=0.18, location=(0, 0, -5), rotation=(0.0, math.radians(90.0), 0.0))
        b = bpy.context.active_object
        b.name = f"Tracer556_{idx}"
        b.visible_shadow = False
        b.data.materials.append(bullet_mat)
        bullets.append(b)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.048, location=(0, 0, -5))
        sm = bpy.context.active_object
        sm.name = f"SuppressorSmoke_{idx}"
        sm.visible_shadow = False
        sm.data.materials.append(smoke_mat)
        smokes.append(sm)

    # ── 3. Keyframe All 150 Frames: Unobstructed Shoulder-Fired Suppressed AR-15 Stance + Live Facial Expressions! ──
    gx0 = eye_mid.x + 0.14
    gy0 = eye_mid.y - 0.155
    gz0 = eye_mid.z - 0.305

    prev_quats: dict[str, Quaternion] = {}

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / float(FPS)

        recoil = 0.0
        recoil_lag = 0.0
        trig_squeeze = 0.0
        flash_on = False
        fire_blink = 0.0
        grimace = 0.0

        for sf in SHOT_FRAMES:
            dt = f - sf
            if -7 <= dt <= 6:
                trig_squeeze = max(trig_squeeze, _smoothstep(-7.0, -0.5, float(dt)) * (1.0 - _smoothstep(1.0, 6.0, float(dt))))
            if 0 <= dt <= 1:
                flash_on = True
            if 0 <= dt <= 14:
                recoil += math.exp(-0.28 * dt) * math.sin(min(1.0, (dt + 0.6) / 2.0) * math.pi * 0.5)
            if 1 <= dt <= 18:
                recoil_lag += math.exp(-0.22 * (dt - 1)) * math.sin(min(1.0, dt / 3.0) * math.pi * 0.5)
            if 0 <= dt <= 4:
                fire_blink = max(fire_blink, math.sin(math.pi * _clamp((dt + 0.4) / 4.4, 0.0, 1.0)))
            if -2 <= dt <= 14:
                grimace = max(grimace, _smoothstep(-2.0, 0.5, float(dt)) * (1.0 - _smoothstep(3.0, 14.0, float(dt))))

        recoil = _clamp(recoil, 0.0, 1.2)
        recoil_lag = _clamp(recoil_lag, 0.0, 1.2)

        breath = math.sin(t * 2.2)
        torso_rx = 4.0 - 2.4 * recoil_lag + 0.4 * breath
        torso_ry = -1.2 + 0.8 * recoil_lag
        torso_rz = -14.0

        _set_char_rot_cont(rig, "spine05", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine04", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine03", torso_rx * 0.30, torso_ry * 0.30, torso_rz * 0.25, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine02", torso_rx * 0.20, torso_ry * 0.20, torso_rz * 0.15, prev_quats, frame=f)

        head_pitch = 2.0 - 2.4 * recoil_lag + 1.2 * grimace
        head_yaw = 10.0 - 1.2 * recoil_lag
        head_roll = 2.5 + 1.4 * grimace
        _set_char_rot_cont(rig, "neck01", -torso_rx * 0.28 + head_pitch * 0.45, head_roll * 0.40, -torso_rz * 0.35 + head_yaw * 0.45, prev_quats, frame=f)
        _set_char_rot_cont(rig, "head", -torso_rx * 0.20 + head_pitch * 0.55, head_roll * 0.60, -torso_rz * 0.25 + head_yaw * 0.55, prev_quats, frame=f)
        bpy.context.view_layer.update()

        pitch_deg = 6.5 * recoil
        pitch_rad = math.radians(pitch_deg)
        rifle_pos = Vector((
            gx0 - 0.020 * recoil,
            gy0 + 0.003 * breath,
            gz0 + 0.012 * recoil + 0.004 * breath,
        ))
        rifle_pivot.location = rifle_pos
        rifle_pivot.rotation_euler = (0.0, -pitch_rad, math.radians(-10.0))
        rifle_pivot.keyframe_insert("location", frame=f)
        rifle_pivot.keyframe_insert("rotation_euler", frame=f)
        bpy.context.view_layer.update()

        r_tgt = rifle_pivot.matrix_world @ Vector((0.006, -0.012, 0.002))
        l_tgt = rifle_pivot.matrix_world @ foregrip_local

        r_fwd = Vector((math.cos(pitch_rad - 0.24), 0.0, math.sin(pitch_rad - 0.24))).normalized()
        r_palm = Vector((0.0, +0.98, -0.18)).normalized()
        r_pole = Vector((-0.25, -0.75, -0.60)).normalized()

        l_fwd = Vector((0.72, -0.58, 0.38)).normalized()
        l_palm = Vector((-0.18, -0.55, +0.82)).normalized()
        l_pole = Vector((-0.15, +0.58, -0.80)).normalized()

        _pose_clavicle_arm_to_world_target(
            rig, "right",
            grip_target_w=(r_tgt.x, r_tgt.y, r_tgt.z),
            hand_fwd_w=(r_fwd.x, r_fwd.y, r_fwd.z),
            hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
            pole_w=(r_pole.x, r_pole.y, r_pole.z),
            clav_ua_hint_deg=(-40.0 - 7.0 * recoil_lag, -20.0, +14.0),
            prev_quats=prev_quats,
            palm_offset_m=0.008,
            frame=f,
        )
        _pose_clavicle_arm_to_world_target(
            rig, "left",
            grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
            hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
            hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
            pole_w=(l_pole.x, l_pole.y, l_pole.z),
            clav_ua_hint_deg=(-48.0 - 7.0 * recoil_lag, +22.0, -22.0),
            prev_quats=prev_quats,
            palm_offset_m=0.010,
            frame=f,
        )

        idx_r = _lerp(0.50, 0.88, trig_squeeze)
        _apply_tactical_fingers(rig, "right", curl=0.98, index_curl=idx_r, thumb_curl=0.55, frame=f)
        _apply_tactical_fingers(rig, "left", curl=0.78, index_curl=0.72, thumb_curl=0.35, frame=f)

        # Live Firing Facial Acting!
        jaw_deg = 0.5 + 4.8 * grimace
        brow_lift = -0.34 - 0.16 * trig_squeeze - 0.36 * grimace
        smile_val = -0.08 - 0.38 * grimace
        mc.apply_facial_acting(
            rig,
            t=t,
            frame=f,
            jaw_open_deg=jaw_deg,
            brow_lift=brow_lift,
            smile=smile_val,
            blink_period=4.2,
            blink_phase=2.4,
            eye_yaw_deg=-5.0,
            eye_pitch_deg=-2.0,
            lip_narrow=0.14 * grimace,
        )

        squint = 0.28 + 0.18 * trig_squeeze + 0.44 * grimace
        upper_lid_deg = _clamp(-3.0 + squint * 10.5 + fire_blink * 26.0, -5.0, 28.5)
        lower_lid_deg = _clamp(-squint * 6.5 - fire_blink * 5.0, -11.0, 0.0)
        for side in ("L", "R"):
            mc.set_bone_char_rot(rig, f"orbicularis03.{side}", rx_deg=upper_lid_deg, frame=f)
            mc.set_bone_char_rot(rig, f"orbicularis04.{side}", rx_deg=lower_lid_deg, frame=f)
            if f"levator05.{side}" in rig.pose.bones:
                sgn = 1.0 if side == "L" else -1.0
                mc.set_bone_char_loc(rig, f"levator05.{side}", -sgn * 0.0008 * grimace, -0.0014 * grimace, 0.0028 * grimace, frame=f)

        flash_root.scale = (1.15, 1.15, 1.15) if flash_on else (0.0001, 0.0001, 0.0001)
        flash_root.rotation_euler = (math.radians((f * 41) % 180), 0.0, 0.0)
        flash_root.keyframe_insert("scale", frame=f)
        flash_root.keyframe_insert("rotation_euler", frame=f)

        flash_light_data.energy = 85.0 if flash_on else 0.0
        flash_light_data.keyframe_insert("energy", frame=f)

        bpy.context.view_layer.update()
        ej_w = rifle_pivot.matrix_world @ eject_local
        mz_w = rifle_pivot.matrix_world @ muzzle_local
        for idx, sf in enumerate(SHOT_FRAMES):
            dt = f - sf
            c, b, sm = casings[idx], bullets[idx], smokes[idx]
            if 0 <= dt <= 24:
                tau = dt / float(FPS)
                c.hide_render = False
                c.location = (ej_w.x - tau * 0.35, ej_w.y - tau * 1.25, ej_w.z + tau * 1.20 - 0.5 * 9.8 * tau * tau)
                c.rotation_euler = (tau * 28.0, tau * 20.0, tau * 16.0)
            else:
                c.hide_render = True
                c.location = (ej_w.x, ej_w.y, ej_w.z)
                c.rotation_euler = (0.0, 0.0, 0.0)
            c.keyframe_insert("hide_render", frame=f)
            c.keyframe_insert("location", frame=f)
            c.keyframe_insert("rotation_euler", frame=f)

            if 0 <= dt <= 3:
                b.hide_render = False
                b.location = (mz_w.x + 0.16 + dt * 0.78, mz_w.y - dt * 0.14, mz_w.z + dt * 0.01)
            else:
                b.hide_render = True
                b.location = (mz_w.x + 0.02, mz_w.y, mz_w.z)
            b.keyframe_insert("hide_render", frame=f)
            b.keyframe_insert("location", frame=f)

            if 1 <= dt <= 22:
                tau = (dt - 1) / float(FPS)
                sm.hide_render = False
                sm.location = (mz_w.x + 0.14 + tau * 0.60, mz_w.y - tau * 0.12, mz_w.z + tau * 0.45)
                sc = 0.55 + tau * 2.4
                sm.scale = (sc, sc, sc)
            else:
                sm.hide_render = True
                sm.location = (mz_w.x + 0.08, mz_w.y, mz_w.z)
                sm.scale = (0.35, 0.35, 0.35)
            sm.keyframe_insert("hide_render", frame=f)
            sm.keyframe_insert("location", frame=f)
            sm.keyframe_insert("scale", frame=f)

    # ── 4. Sculpted Rembrandt Dramatic Lighting (Deep Cheekbone Modeling — ZERO Blown-Out Skin or Wall Blob!) ──
    chest_pt = eye_mid + Vector((0.12, 0.0, -0.22))
    _add_area_light("Key_RembrandtFace", col, (1.02, -1.58, eye_mid.z + 0.88), eye_mid + Vector((0.02, 0.0, -0.05)),
                    energy=18.5, size=0.68, size_y=0.90, rgb=(1.0, 0.90, 0.80), spread_deg=58.0)
    _add_area_light("Fill_CoolShadow", col, (1.10, +1.70, eye_mid.z + 0.05), chest_pt,
                    energy=3.2, size=1.40, rgb=(0.55, 0.78, 1.0), spread_deg=95.0)
    _add_area_light("Rim_CoolBackLeft", col, (-1.15, +1.25, eye_mid.z + 0.58), eye_mid,
                    energy=52.0, size=0.72, size_y=1.35, rgb=(0.62, 0.84, 1.0), spread_deg=60.0)
    _add_area_light("Rim_RifleSteel", col, (0.75, +0.98, eye_mid.z - 0.10), Vector((gx0 + 0.38, gy0, gz0 + 0.06)),
                    energy=24.0, size=0.55, rgb=(0.86, 0.94, 1.0), spread_deg=48.0)
    _add_area_light("Eye_Catchlight", col, (1.25, -0.55, eye_mid.z + 0.12), eye_mid,
                    energy=11.0, size=0.16, rgb=(1.0, 0.98, 0.95), spread_deg=46.0,
                    diff_fac=0.0, spec_fac=2.40)

    # Blender 5.3 Linear-Light Fog Glow Halation for Suppressed Muzzle Blast (CPU-safe in headless containers!)
    try:
        scene.use_nodes = True
        if hasattr(scene.render, "compositor_device"):
            scene.render.compositor_device = "CPU"
        cgrp = bpy.data.node_groups.new("AAAHybridComp", "CompositorNodeTree")
        scene.compositing_node_group = cgrp
        cgrp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = cgrp.nodes.new("CompositorNodeRLayers")
        glare = cgrp.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "inputs") and "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Fog Glow"
        if "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.4
        if "Strength" in glare.inputs:
            glare.inputs["Strength"].default_value = 0.38
        out_n = cgrp.nodes.new("NodeGroupOutput")
        cgrp.links.new(rl.outputs["Image"], glare.inputs["Image"])
        cgrp.links.new(glare.outputs["Image"], out_n.inputs["Image"])
    except Exception as exc:
        print(f"[Comp] Skipping Fog Glow ({exc})", flush=True)

    # ── 5. Hero Front-3/4 Cinematic Camera (42mm Shows Full 4K Face + ENTIRE Suppressor + Muzzle Blast!) ──
    cam_data = bpy.data.cameras.new("Hero_Cam")
    cam_data.lens = 42.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 3.2
    cam_data.dof.aperture_blades = 6
    cam = bpy.data.objects.new("Hero_Cam", cam_data)
    col.objects.link(cam)
    scene.camera = cam

    for f in range(1, TOTAL_FRAMES + 1):
        p = (f - 1) / float(TOTAL_FRAMES - 1)
        rec = 0.0
        for sf in SHOT_FRAMES:
            dt = f - sf
            if 0 <= dt <= 10:
                rec += math.exp(-0.34 * dt)
        shake_x = math.sin(f * 3.1) * rec * 0.011
        shake_z = math.cos(f * 2.7) * rec * 0.014

        cam_loc = Vector((
            1.86 - 0.14 * p + shake_x,
            -1.26 + 0.10 * p,
            eye_mid.z + 0.09 + 0.02 * p + shake_z,
        ))
        cam_tgt = Vector((
            0.34 + 0.03 * p,
            -0.06,
            eye_mid.z - 0.17 + 0.02 * p,
        ))
        cam.location = cam_loc
        cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.dof.focus_distance = (eye_mid.lerp(Vector((gx0 + 0.18, gy0, gz0)), 0.30) - cam_loc).length
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    print(f"[Hybrid AAA] Built 4K-face + FAST Helmet + Suppressed AR-15 scene in {time.time() - t0:.1f}s!", flush=True)

    if frames:
        for fr in frames:
            scene.frame_set(fr)
            scene.render.filepath = str(out_path / f"frame_{fr:04d}.png")
            tr = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[Render] Frame {fr} saved -> {scene.render.filepath} ({time.time() - tr:.1f}s)", flush=True)
    else:
        scene.render.filepath = str(out_path / "frame_")
        bpy.ops.render.render(animation=True)
        print("RENDER_AAA_HYBRID_5S_COMPLETE", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--ar15-glb", default="/mnt/studio_cache/ai_models/aaa_suppressed_ar15_textured.glb")
    ap.add_argument("--helmet-glb", default="")
    ap.add_argument("--helmet-rot-z", type=float, default=90.0)
    ap.add_argument("--out-dir", default="/tmp/frames")
    ap.add_argument("--device", default="GPU")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--res-x", type=int, default=1080)
    ap.add_argument("--res-y", type=int, default=1920)
    ap.add_argument("--frames", default="")
    args = ap.parse_args(argv)

    frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()] if args.frames else None
    build_and_render(
        ar15_glb=args.ar15_glb,
        helmet_glb=args.helmet_glb,
        helmet_rot_z_deg=args.helmet_rot_z,
        out_dir=args.out_dir,
        device=args.device,
        samples=args.samples,
        res_x=args.res_x,
        res_y=args.res_y,
        frames=frame_list,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
