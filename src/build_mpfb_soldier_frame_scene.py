"""
build_mpfb_soldier_frame_scene.py — V2 Cinema-Grade Pure Blender 5.3 Cycles Photoreal Golden-Hour Military Basecamp
featuring Newton's Exact MPFB2 4K Rigged Human Engine transformed into an Expressive AAA Special-Forces Soldier!

V2 Forensic Upgrades (Cinema Portrait Standard):
  1. Sculptural Rembrandt Golden-Hour Lighting: Low-angle 108° grazing amber sunset key/rim light + deep cool
     shadow fill + properly exposed AgX High Contrast (-0.52 EV) so cheekbones, brow ridge, nose & jawline carve
     like a Hollywood still (ZERO flat frontal overexposure!).
  2. Masculine Battle-Hardened 4K MPFB2 Face: Deep warm-graded 4K skin with micro-pores + procedural 5-o'clock
     jaw/chin/upper-lip beard stubble + subtle dirt/sweat weathering + dark expressive eyebrows + rich warm-brown
     `EyeCoords` eyes + 0.8mm lower-lid tear meniscus + focused squinting gaze right down the lens.
  3. Snug Fitted Tactical Helmet & Shemagh: High-cut OPS-CORE FAST helmet seated tightly over brow + tucked
     OD-green Peltor ComTac earcups + curved jawline chinstrap + layered ribbed olive tactical neck gaiter/shemagh
     (ZERO floating collar cone or stick chinstraps!).
  4. Layered 3D Tactical Silhouette (Zero Spandex Look): Multi-scale cloth displacement folds + grittier high-contrast
     Multicam Ripstop uniform + 3D bicep cargo pockets & subdued Velcro patches + matte black tactical wristwatch +
     contoured Ranger-Green Crye JPC Plate Carrier (3 PMAGs, radio/PTT/antenna, buckled straps) + Cobra duty belt +
     3D drop-leg holster & thigh cargo pouch!
  5. Exact Two-Hand AR-15 Pistol-Grip & Foregrip IK + Dynamic 3/4 Cinema Portrait Camera (62mm f/2.0 bokeh) keeping
     the entire Suppressed M4A1 cleanly inside frame!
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
TOTAL_FRAMES = 1


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _ensure_src_on_path() -> None:
    for p in (
        Path(__file__).resolve().parent,
        Path("/opt/newton_repo/src"),
        Path("/home/antigravity/ssghtc002-sudo/isaac-newton-gravity-prism-3d/src"),
    ):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_src_on_path()
import cc0_assets as cc0  # noqa: E402
import mpfb_characters as mc  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# 1. Battle-Hardened AgX 4K Skin (with 5-o'clock Stubble & Micro-Pores) + Eyes
# ─────────────────────────────────────────────────────────────────────────────

def _paint_stubble_attribute(body_obj: bpy.types.Object, eye_mid_local: Vector) -> None:
    """Paint a smooth local-space vertex mask for rugged masculine 5-o'clock beard stubble on jaw/chin/upper lip."""
    if body_obj is None or body_obj.data is None:
        return
    mesh = body_obj.data
    attr = (
        mesh.color_attributes["BeardStubbleMask"]
        if "BeardStubbleMask" in mesh.color_attributes
        else mesh.color_attributes.new(name="BeardStubbleMask", type="FLOAT_COLOR", domain="POINT")
    )
    ez = eye_mid_local.z
    ey = eye_mid_local.y
    for i, v in enumerate(mesh.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        # Jaw/chin/cheek beard zone relative to eye height in MPFB2 rest space (-Y forward!)
        in_y = _smoothstep(ey + 0.095, ey + 0.032, y)
        # Upper lip mustache band (below nose, above mouth center)
        mustache = (
            _smoothstep(ez - 0.068, ez - 0.058, z)
            * (1.0 - _smoothstep(ez - 0.050, ez - 0.042, z))
            * (1.0 - _smoothstep(0.022, 0.036, abs(x)))
            * _smoothstep(ey + 0.025, ey - 0.005, y)
        )
        # Lower chin, jawline, sideburns & lower cheeks (leaving lips clean!)
        jaw_top = ez - 0.056 + 0.026 * _smoothstep(0.030, 0.072, abs(x))
        jaw_zone = (
            _smoothstep(ez - 0.138, ez - 0.118, z)
            * (1.0 - _smoothstep(jaw_top - 0.012, jaw_top + 0.012, z))
            * (1.0 - _smoothstep(0.068, 0.088, abs(x)))
            * in_y
        )
        # Keep lips clean (small oval cutout around mouth center z ~ ez - 0.066, |x| < 0.026)
        lip_dist = math.hypot(x / 0.028, (z - (ez - 0.065)) / 0.012)
        lip_clear = _smoothstep(0.75, 1.25, lip_dist)
        stubble = _clamp(max(mustache * 0.85, jaw_zone * lip_clear), 0.0, 1.0)
        attr.data[i].color = (stubble, stubble, stubble, 1.0)


def warm_grade_mpfb_skin(
    body_obj: Any,
    gamma: float = 1.32,
    saturation: float = 1.18,
    value: float = 0.54,
) -> None:
    """Grade MPFB2 4K skin for rich sunlit AgX contrast, realistic pores, sweat sheen & 5-o'clock beard stubble."""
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
                        hsv.inputs["Hue"].default_value = 0.494
                        hsv.inputs["Saturation"].default_value = float(saturation)
                        hsv.inputs["Value"].default_value = float(value)

                        # Blend rugged 5-o'clock beard stubble grain over jaw/chin/upper lip!
                        attr_st = nt.nodes.new("ShaderNodeAttribute")
                        attr_st.attribute_name = "BeardStubbleMask"
                        tc_st = nt.nodes.new("ShaderNodeTexCoord")
                        noise_st = nt.nodes.new("ShaderNodeTexNoise")
                        noise_st.inputs["Scale"].default_value = 820.0
                        noise_st.inputs["Detail"].default_value = 10.0
                        noise_st.inputs["Roughness"].default_value = 0.72
                        ramp_st = nt.nodes.new("ShaderNodeValToRGB")
                        ramp_st.color_ramp.elements[0].position = 0.36
                        ramp_st.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
                        ramp_st.color_ramp.elements[1].position = 0.64
                        ramp_st.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

                        mul_st = nt.nodes.new("ShaderNodeMath")
                        mul_st.operation = "MULTIPLY"
                        mul_st2 = nt.nodes.new("ShaderNodeMath")
                        mul_st2.operation = "MULTIPLY"
                        mul_st2.inputs[1].default_value = 0.52  # Subtle natural dark stubble shadow

                        mix_st = nt.nodes.new("ShaderNodeMix")
                        mix_st.name = "AgX_SkinWarm_StubbleMix"
                        mix_st.data_type = "RGBA"
                        mix_st.inputs[7].default_value = (0.045, 0.032, 0.024, 1.0)  # Dark brown-black stubble tone

                        # Subtle field dirt/dust grit modulation across cheeks & hands
                        noise_grit = nt.nodes.new("ShaderNodeTexNoise")
                        noise_grit.inputs["Scale"].default_value = 26.0
                        noise_grit.inputs["Detail"].default_value = 6.0
                        mix_grit = nt.nodes.new("ShaderNodeMix")
                        mix_grit.data_type = "RGBA"
                        mix_grit.blend_type = "MULTIPLY"
                        mix_grit.inputs[0].default_value = 0.14
                        mix_grit.inputs[7].default_value = (0.76, 0.66, 0.56, 1.0)

                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], mix_grit.inputs[6])
                        nt.links.new(tc_st.outputs["Object"], noise_st.inputs["Vector"])
                        nt.links.new(tc_st.outputs["Object"], noise_grit.inputs["Vector"])
                        nt.links.new(noise_st.outputs["Fac"], ramp_st.inputs["Fac"])
                        nt.links.new(attr_st.outputs["Fac"], mul_st.inputs[0])
                        nt.links.new(ramp_st.outputs["Color"], mul_st.inputs[1])
                        nt.links.new(mul_st.outputs["Value"], mul_st2.inputs[0])
                        nt.links.new(mul_st2.outputs["Value"], mix_st.inputs[0])
                        nt.links.new(mix_grit.outputs[2], mix_st.inputs[6])
                        nt.links.new(mix_st.outputs[2], bc)

                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.24
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                if "Coat Weight" in node.inputs:
                    node.inputs["Coat Weight"].default_value = 0.08
                    node.inputs["Coat Roughness"].default_value = 0.26

                norm_in = node.inputs.get("Normal")
                if norm_in is not None and not norm_in.is_linked:
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    pn = nt.nodes.new("ShaderNodeTexNoise")
                    pn.inputs["Scale"].default_value = 560.0
                    pn.inputs["Detail"].default_value = 8.0
                    pn.inputs["Roughness"].default_value = 0.65
                    pb = nt.nodes.new("ShaderNodeBump")
                    pb.inputs["Strength"].default_value = 0.18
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


def _apply_attribute_photoreal_eyes(
    eye_obj: bpy.types.Object | None,
    iris_rgb=(0.085, 0.050, 0.022),
    inner_rgb=(0.18, 0.105, 0.038),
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

    mat = bpy.data.materials.new("Mat_PhotorealEye_Soldier")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.009
        bsdf.inputs["Coat IOR"].default_value = 1.40
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72

    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_name = "EyeCoords"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_node.outputs["Color"], sep.inputs["Color"])

    comb_ang = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Green"], comb_ang.inputs["X"])
    nt.links.new(sep.outputs["Blue"], comb_ang.inputs["Y"])
    nt.links.new(sep.outputs["Red"], comb_ang.inputs["Z"])

    noise_iris = nt.nodes.new("ShaderNodeTexNoise")
    noise_iris.inputs["Scale"].default_value = 32.0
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
    e3 = cr.elements.new(0.455)
    e3.color = (0.008, 0.007, 0.006, 1.0)
    e4 = cr.elements.new(0.515)
    e4.color = (0.56, 0.51, 0.48, 1.0)
    e5 = cr.elements.new(0.64)
    e5.color = (0.74, 0.70, 0.67, 1.0)
    nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])

    in_iris = nt.nodes.new("ShaderNodeMath")
    in_iris.operation = "LESS_THAN"
    nt.links.new(sep.outputs["Red"], in_iris.inputs[0])
    in_iris.inputs[1].default_value = 0.458

    fib_fac = nt.nodes.new("ShaderNodeMath")
    fib_fac.operation = "MULTIPLY"
    nt.links.new(in_iris.outputs["Value"], fib_fac.inputs[0])
    fib_fac.inputs[1].default_value = 0.46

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


def _add_tear_meniscus(rig: bpy.types.Object, l_eye_w: Vector, r_eye_w: Vector, col: bpy.types.Collection) -> None:
    mat = bpy.data.materials.new("Mat_TearMeniscus")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.016
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.76
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    for sname, ec in (("L", l_eye_w), ("R", r_eye_w)):
        c_data = bpy.data.curves.new(f"TearMeniscus_{sname}", type="CURVE")
        c_data.dimensions = "3D"
        c_data.bevel_depth = 0.00042
        c_data.bevel_resolution = 2
        sp = c_data.splines.new("POLY")
        n_pts = 9
        sp.points.add(n_pts - 1)
        for i in range(n_pts):
            u = (i / float(n_pts - 1)) * 2.0 - 1.0
            dx = u * 0.0115
            dz = -0.0048 + 0.0018 * (u * u)
            dy = -0.0005 + 0.0022 * (u * u)
            sp.points[i].co = (ec.x + dx, ec.y + dy, ec.z + dz, 1.0)
        obj = bpy.data.objects.new(f"TearMeniscus_{sname}", c_data)
        obj.data.materials.append(mat)
        obj.visible_shadow = False
        col.objects.link(obj)
        _parent_keep_world_to_bone(obj, rig, "head")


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
                    hsv.inputs["Value"].default_value = 0.018
                    hsv.inputs["Saturation"].default_value = 0.72
                    nt.links.new(src, hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], n.inputs["Base Color"])
                n.inputs["Roughness"].default_value = 0.94
                if "Specular IOR Level" in n.inputs:
                    n.inputs["Specular IOR Level"].default_value = 0.02


def _make_weathered_fabric_mat(name: str, base_rgb, dark_rgb, roughness=0.88, weave_scale=160.0, fold_scale=6.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.25
        bsdf.inputs["Sheen Roughness"].default_value = 0.72

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = fold_scale
    n_mac.inputs["Detail"].default_value = 7.0
    n_mac.inputs["Roughness"].default_value = 0.62

    n_w = nt.nodes.new("ShaderNodeTexNoise")
    n_w.inputs["Scale"].default_value = weave_scale
    n_w.inputs["Detail"].default_value = 8.0

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35

    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs[6].default_value = (*dark_rgb, 1.0)
    cmix.inputs[7].default_value = (*base_rgb, 1.0)

    aomix = nt.nodes.new("ShaderNodeMix")
    aomix.data_type = "RGBA"
    aomix.blend_type = "MULTIPLY"
    aomix.inputs[0].default_value = 0.65

    bw = nt.nodes.new("ShaderNodeBump")
    bw.inputs["Strength"].default_value = 0.26
    bw.inputs["Distance"].default_value = 0.002
    bf = nt.nodes.new("ShaderNodeBump")
    bf.inputs["Strength"].default_value = 0.48
    bf.inputs["Distance"].default_value = 0.014

    nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])
    nt.links.new(n_mac.outputs["Fac"], cmix.inputs[0])
    nt.links.new(cmix.outputs[2], aomix.inputs[6])
    nt.links.new(ao.outputs["Color"], aomix.inputs[7])
    nt.links.new(aomix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(n_w.outputs["Fac"], bw.inputs["Height"])
    nt.links.new(n_mac.outputs["Fac"], bf.inputs["Height"])
    nt.links.new(bw.outputs["Normal"], bf.inputs["Normal"])
    nt.links.new(bf.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_metal_mat(name: str, rgb, metallic=0.88, roughness=0.30) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _make_multicam_ripstop_mat(name: str, scale: float = 16.0, roughness: float = 0.88) -> bpy.types.Material:
    """Gritty, high-contrast Battle-Worn Multicam Ripstop Combat Uniform shader with deep fabric folds & dust."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.28
        bsdf.inputs["Sheen Roughness"].default_value = 0.74

    tc = nt.nodes.new("ShaderNodeTexCoord")

    camo_noise = nt.nodes.new("ShaderNodeTexNoise")
    camo_noise.inputs["Scale"].default_value = scale
    camo_noise.inputs["Detail"].default_value = 6.0
    camo_noise.inputs["Roughness"].default_value = 0.62
    camo_noise.inputs["Distortion"].default_value = 0.95

    camo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = camo_ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.022, 0.019, 0.013, 1.0)  # Deep Tactical Bark Brown
    cr.elements[1].position = 0.34
    cr.elements[1].color = (0.044, 0.056, 0.028, 1.0)  # Rich Ranger Olive
    e2 = cr.elements.new(0.55)
    e2.color = (0.135, 0.112, 0.070, 1.0)              # Weathered Coyote Sand
    e3 = cr.elements.new(0.73)
    e3.color = (0.068, 0.074, 0.042, 1.0)              # Field Moss Khaki

    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.inputs["Scale"].default_value = 120.0
    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 120.0
    weave = nt.nodes.new("ShaderNodeMath")
    weave.operation = "MULTIPLY"

    fold_noise = nt.nodes.new("ShaderNodeTexNoise")
    fold_noise.inputs["Scale"].default_value = 14.0
    fold_noise.inputs["Detail"].default_value = 9.0
    fold_noise.inputs["Distortion"].default_value = 1.45

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.24

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.80

    bump_w = nt.nodes.new("ShaderNodeBump")
    bump_w.inputs["Strength"].default_value = 0.32
    bump_w.inputs["Distance"].default_value = 0.0008
    bump_f = nt.nodes.new("ShaderNodeBump")
    bump_f.inputs["Strength"].default_value = 0.72
    bump_f.inputs["Distance"].default_value = 0.0075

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


def _make_cordura_mat(name: str, base_rgb, dark_rgb, roughness=0.80, grid_scale=180.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grid_scale
    noise.inputs["Detail"].default_value = 8.0
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18

    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (*dark_rgb, 1.0)
    c_mix.inputs[7].default_value = (*base_rgb, 1.0)

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.74

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.0014

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], c_mix.inputs[0])
    nt.links.new(c_mix.outputs[2], ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_cloth_wrinkle_displace(cloth_obj: bpy.types.Object | None, strength: float = 0.0085, scale: float = 0.12) -> None:
    """Add real 3D fabric looseness/wrinkles so combat shirt & trousers break up form-fitting spandex lines!"""
    if cloth_obj is None or cloth_obj.type != "MESH":
        return
    tex = bpy.data.textures.new(f"TexWrinkle_{cloth_obj.name}", type="CLOUDS")
    tex.noise_scale = scale
    tex.noise_depth = 3
    disp = cloth_obj.modifiers.new("FabricFolds", "DISPLACE")
    disp.texture = tex
    disp.texture_coords = "LOCAL"
    disp.strength = strength
    disp.mid_level = 0.35  # Net slight outward looseness so fabric never clips inside skin!


def _enhance_textured_glb_materials(objs, roughness_floor=0.32, bump_strength=0.07):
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
                        n.inputs["Specular IOR Level"].default_value = 0.48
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


# ─────────────────────────────────────────────────────────────────────────────
# 2. Snug OPS-CORE FAST Helmet, Shemagh Gaiter, Crye JPC Vest, Bicep & Thigh Gear
# ─────────────────────────────────────────────────────────────────────────────

def _mount_fast_helmet(rig: bpy.types.Object, eye_mid: Vector, col: bpy.types.Collection) -> None:
    shell_mat = _make_cordura_mat("Mat_FAST_HelmetShell", (0.088, 0.082, 0.056), (0.042, 0.039, 0.026), roughness=0.44, grid_scale=175.0)
    velcro_mat = _make_cordura_mat("Mat_FAST_Velcro", (0.052, 0.048, 0.034), (0.024, 0.022, 0.015), roughness=0.90, grid_scale=340.0)
    rail_mat = _make_cordura_mat("Mat_ARC_RailTan", (0.125, 0.106, 0.072), (0.064, 0.052, 0.035), roughness=0.38, grid_scale=190.0)
    peltor_mat = _make_cordura_mat("Mat_PeltorOD", (0.044, 0.056, 0.032), (0.020, 0.026, 0.015), roughness=0.36, grid_scale=220.0)
    nvg_mat = _make_metal_mat("Mat_WilcoxNVG", (0.032, 0.034, 0.038), metallic=0.88, roughness=0.25)
    pad_mat = _make_cordura_mat("Mat_EarPadBlack", (0.014, 0.015, 0.018), (0.008, 0.009, 0.010), roughness=0.62, grid_scale=240.0)

    h_root = bpy.data.objects.new("Hero_OPS_CORE_FAST_Helmet", None)
    col.objects.link(h_root)
    # Snug, low-profile fit right above eyebrows!
    h_root.location = eye_mid + Vector((0.0, +0.088, +0.024))
    h_root.rotation_euler = (0.0, 0.0, -math.pi * 0.5)

    bm = bmesh.new()
    n_u, n_v = 48, 18
    rings = []
    top_v = bm.verts.new((0.0, 0.0, 0.106))
    for iv in range(1, n_v + 1):
        frac = iv / float(n_v)
        ring = []
        for iu in range(n_u):
            az = (2.0 * math.pi * iu) / float(n_u)
            ear_bump = math.exp(-((abs(abs(az) - 1.52)) / 0.55) ** 2)
            nape_drop = math.exp(-((math.pi - abs(az)) / 0.85) ** 2)
            rim_theta = math.radians(82.0 - 11.5 * ear_bump + 24.0 * nape_drop)
            theta = frac * rim_theta
            r_xy = math.sin(theta)
            z_u = math.cos(theta)
            flare = 1.0 + 0.026 * max(0.0, (frac - 0.82) / 0.18) ** 2
            x = r_xy * math.cos(az) * 0.120 * flare
            y = r_xy * math.sin(az) * 0.098 * flare
            z = z_u * 0.106
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for iu in range(n_u):
        iu_n = (iu + 1) % n_u
        bm.faces.new((top_v, rings[0][iu], rings[0][iu_n]))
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
    sol.thickness = 0.008
    sol.offset = 1.0
    bev = dome_obj.modifiers.new("HelmetRimBevel", "BEVEL")
    bev.width = 0.0020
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

    _add_hpart("FAST_NVG_Shroud", (0.115, 0.0, 0.048), (0.014, 0.046, 0.054), rot_deg=(0.0, -24.0, 0.0), mat=nvg_mat, bevel=0.004)
    _add_hpart("FAST_NVG_Core", (0.121, 0.0, 0.048), (0.012, 0.024, 0.030), rot_deg=(0.0, -24.0, 0.0), mat=pad_mat, bevel=0.002)
    _add_hpart("FAST_VelcroTop", (0.008, 0.0, 0.106), (0.084, 0.050, 0.005), mat=velcro_mat, bevel=0.002)
    _add_hpart("FAST_Counterweight", (-0.114, 0.0, 0.014), (0.026, 0.082, 0.058), rot_deg=(0.0, 12.0, 0.0), mat=velcro_mat, bevel=0.006)

    # Snugly tucked Peltor ComTac earcups + ARC rails (ZERO gap or sticking-out chinstrap sticks!)
    for sgn, sname in ((+1.0, "L"), (-1.0, "R")):
        _add_hpart(f"FAST_ARC_Rail_{sname}", (0.016, sgn * 0.092, 0.024), (0.106, 0.012, 0.022), rot_deg=(sgn * -12.0, -4.0, sgn * -8.0), mat=rail_mat, bevel=0.003)
        _add_hpart(f"FAST_PeltorArm_{sname}", (-0.006, sgn * 0.098, -0.006), (0.014, 0.010, 0.044), rot_deg=(sgn * 6.0, 0.0, 0.0), mat=nvg_mat, bevel=0.002)
        _add_hpart(f"FAST_PeltorCup_{sname}", (-0.006, sgn * 0.088, -0.040), (0.062, 0.030, 0.078), mat=peltor_mat, bevel=0.011)
        _add_hpart(f"FAST_PeltorCushion_{sname}", (-0.006, sgn * 0.076, -0.040), (0.056, 0.014, 0.072), mat=pad_mat, bevel=0.005)

    # Sculpted curved 3D chinstrap wrapping snugly under chin along jawline!
    c_strap = bpy.data.curves.new("FAST_Chinstrap_Curve", type="CURVE")
    c_strap.dimensions = "3D"
    c_strap.bevel_depth = 0.0055
    c_strap.bevel_resolution = 2
    sp = c_strap.splines.new("POLY")
    pts = [
        (0.004, +0.082, -0.035),
        (0.036, +0.064, -0.082),
        (0.064, +0.030, -0.116),
        (0.072,  0.000, -0.124),
        (0.064, -0.030, -0.116),
        (0.036, -0.064, -0.082),
        (0.004, -0.082, -0.035),
    ]
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    strap_obj = bpy.data.objects.new("FAST_Chinstrap", c_strap)
    strap_obj.data.materials.append(velcro_mat)
    strap_obj.parent = h_root
    col.objects.link(strap_obj)

    # Low-profile boom mic tucked neatly near left jaw corner
    _add_hpart("FAST_BoomMicArm", (0.048, +0.068, -0.090), (0.096, 0.005, 0.005), rot_deg=(0.0, 12.0, -34.0), mat=nvg_mat, bevel=0.001)
    _add_hpart("FAST_BoomMicFoam", (0.088, +0.038, -0.100), (0.020, 0.012, 0.012), mat=pad_mat, bevel=0.004)

    _parent_keep_world_to_bone(h_root, rig, "head")


def _build_tactical_gear_rigged(rig: bpy.types.Object, col: bpy.types.Collection) -> None:
    bpy.context.view_layer.update()
    pb_sp3 = rig.pose.bones["spine03"]
    pb_sp1 = rig.pose.bones.get("spine01") or rig.pose.bones["spine02"]
    pb_pelvis = rig.pose.bones.get("pelvis") or rig.pose.bones["spine05"]

    chest_w = rig.matrix_world @ pb_sp3.head
    neck_base_w = rig.matrix_world @ pb_sp1.tail
    waist_w = rig.matrix_world @ pb_pelvis.head

    cordura_mat = _make_cordura_mat("Mat_Cordura_RangerOlive", (0.068, 0.072, 0.046), (0.030, 0.033, 0.020), roughness=0.82)
    webbing_mat = _make_cordura_mat("Mat_MOLLE_Webbing", (0.046, 0.049, 0.030), (0.020, 0.022, 0.014), grid_scale=280.0, roughness=0.86)
    shemagh_mat = _make_weathered_fabric_mat("Mat_TacticalShemagh", (0.088, 0.082, 0.058), (0.036, 0.034, 0.024), roughness=0.92, weave_scale=240.0, fold_scale=24.0)
    belt_mat = _make_cordura_mat("Mat_DutyBelt_Coyote", (0.084, 0.072, 0.048), (0.038, 0.032, 0.022), roughness=0.72)

    metal_mat = _make_metal_mat("Mat_TacticalGunmetal", (0.038, 0.040, 0.046), metallic=0.88, roughness=0.25)
    cobra_mat = _make_metal_mat("Mat_CobraBuckleBrass", (0.42, 0.31, 0.14), metallic=0.92, roughness=0.22)
    patch_mat = _make_cordura_mat("Mat_TacticalPatchBase", (0.022, 0.026, 0.032), (0.010, 0.013, 0.016), roughness=0.88)
    patch_stripe_mat = _make_cordura_mat("Mat_TacticalPatchStripe", (0.28, 0.24, 0.17), (0.14, 0.12, 0.09), roughness=0.80)
    mag_mat = _make_cordura_mat("Mat_PMAG_Polymer", (0.022, 0.024, 0.026), (0.012, 0.013, 0.015), roughness=0.38, grid_scale=220.0)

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

    # Sculpted Folded Tactical Shemagh Scarf wrapping organically at neck base (ZERO pale plastic collar cone!)
    shem_root = bpy.data.objects.new("Hero_TacticalShemagh", None)
    col.objects.link(shem_root)
    shem_root.location = neck_base_w + Vector((0.0, -0.006, -0.026))
    shem_root.rotation_euler = (0.0, 0.0, -math.pi * 0.5)

    bm_sh = bmesh.new()
    for ring_i, (r_maj, r_min, dz, tilt_deg) in enumerate((
        (0.078, 0.019, +0.016, -6.0),
        (0.092, 0.024, -0.004, -12.0),
        (0.106, 0.026, -0.026, -15.0),
    )):
        n_u, n_v = 36, 14
        ring_vs = []
        for iu in range(n_u):
            u = (2.0 * math.pi * iu) / n_u
            sub = []
            for iv in range(n_v):
                v = (2.0 * math.pi * iv) / n_v
                wrinkle = 1.0 + 0.14 * math.sin(u * 5.0 + ring_i * 1.7) * math.cos(v * 2.0 + ring_i)
                rr = (r_maj + r_min * wrinkle * math.cos(v))
                x = rr * math.cos(u) * 1.06
                y = rr * math.sin(u) * 0.96
                z = dz + r_min * wrinkle * math.sin(v) + x * math.tan(math.radians(tilt_deg))
                sub.append(bm_sh.verts.new((x, y, z)))
            ring_vs.append(sub)
        for iu in range(n_u):
            iu_n = (iu + 1) % n_u
            for iv in range(n_v):
                iv_n = (iv + 1) % n_v
                f = bm_sh.faces.new((ring_vs[iu][iv], ring_vs[iu_n][iv], ring_vs[iu_n][iv_n], ring_vs[iu][iv_n]))
                f.smooth = True

    sh_mesh = bpy.data.meshes.new("TacticalShemagh_Mesh")
    sh_mesh.materials.append(shemagh_mat)
    bm_sh.to_mesh(sh_mesh)
    bm_sh.free()
    sh_obj = bpy.data.objects.new("TacticalShemagh_Folds", sh_mesh)
    col.objects.link(sh_obj)
    sh_obj.parent = shem_root
    _parent_keep_world_to_bone(shem_root, rig, "spine02")

    # Contoured Crye JPC Plate Carrier
    root = bpy.data.objects.new("Hero_PlateCarrierVest", None)
    col.objects.link(root)
    root.location = chest_w + Vector((0.0, -0.022, 0.140))
    root.rotation_euler = (0.0, 0.0, -math.pi * 0.5)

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

    # Tactical Duty Belt + Brass Cobra Buckle + Pouches
    belt_root = bpy.data.objects.new("Hero_DutyBelt", None)
    col.objects.link(belt_root)
    belt_root.location = waist_w + Vector((0.0, -0.010, 0.045))
    belt_root.rotation_euler = (0.0, 0.0, -math.pi * 0.5)
    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=False, segments=32, radius1=0.178, radius2=0.178, depth=0.050)
    for v in bm_b.verts:
        v.co.x *= 0.80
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
    sol_b.thickness = 0.011
    _add_box(belt_root, "DutyBelt_CobraBuckle", (0.148, 0.0, 0.0), (0.020, 0.072, 0.052), mat=metal_mat, bevel=0.004)
    _add_box(belt_root, "DutyBelt_CobraClipL", (0.152, +0.028, 0.0), (0.016, 0.018, 0.036), mat=cobra_mat, bevel=0.003)
    _add_box(belt_root, "DutyBelt_CobraClipR", (0.152, -0.028, 0.0), (0.016, 0.018, 0.036), mat=cobra_mat, bevel=0.003)
    _add_box(belt_root, "DutyBelt_DumpPouch", (-0.015, +0.188, -0.055), (0.118, 0.068, 0.158), mat=cordura_mat, bevel=0.012)
    _add_box(belt_root, "DutyBelt_SidePouch", (0.035, -0.184, -0.025), (0.088, 0.044, 0.118), mat=cordura_mat, bevel=0.008)
    _parent_keep_world_to_bone(belt_root, rig, pb_pelvis.name)

    # 3D Bicep Velcro Pocket Patches (breaks up smooth sleeve silhouette!)
    for side_u, sgn in (("L", +1.0), ("R", -1.0)):
        pb_ua = rig.pose.bones.get(f"upperarm01.{side_u}")
        if pb_ua is not None:
            mid_ua = rig.matrix_world @ ((pb_ua.head + pb_ua.tail) * 0.5)
            p_root = bpy.data.objects.new(f"Hero_BicepPocket_{side_u}", None)
            col.objects.link(p_root)
            p_root.location = mid_ua + Vector((sgn * 0.052, 0.005, 0.015))
            _add_box(p_root, f"BicepPocketBody_{side_u}", (0.0, 0.0, 0.0), (0.018, 0.084, 0.118), mat=cordura_mat, bevel=0.005)
            _add_box(p_root, f"BicepPatchVelcro_{side_u}", (sgn * 0.010, 0.0, 0.012), (0.005, 0.064, 0.044), mat=patch_mat, bevel=0.002)
            _parent_keep_world_to_bone(p_root, rig, f"upperarm01.{side_u}")

    # 3D Drop-Leg Holster Rig on Right Thigh & Cargo Pocket on Left Thigh (real AAA military pants silhouette!)
    pb_tr = rig.pose.bones.get("upperleg01.R") or rig.pose.bones.get("thigh01.R")
    pb_tl = rig.pose.bones.get("upperleg01.L") or rig.pose.bones.get("thigh01.L")
    if pb_tr is not None:
        tr_mid = rig.matrix_world @ (pb_tr.head.lerp(pb_tr.tail, 0.42))
        h_leg = bpy.data.objects.new("Hero_DropLegHolster_R", None)
        col.objects.link(h_leg)
        h_leg.location = tr_mid
        _add_box(h_leg, "DropLeg_Plate", (-0.104, -0.005, 0.0), (0.026, 0.115, 0.175), mat=cordura_mat, bevel=0.008)
        _add_box(h_leg, "DropLeg_HolsterShell", (-0.125, -0.010, -0.005), (0.044, 0.072, 0.145), mat=mag_mat, bevel=0.009)
        for sz in (-0.052, +0.052):
            bm_s = bmesh.new()
            bmesh.ops.create_cone(bm_s, cap_ends=False, segments=28, radius1=0.104, radius2=0.104, depth=0.026)
            for f in bm_s.faces:
                f.smooth = True
            sm = bpy.data.meshes.new(f"ThighStrap_{sz}_Mesh")
            sm.materials.append(webbing_mat)
            bm_s.to_mesh(sm)
            bm_s.free()
            so = bpy.data.objects.new(f"ThighStrap_{sz}", sm)
            so.parent = h_leg
            so.location = (0.0, 0.0, sz)
            col.objects.link(so)
            sol_s = so.modifiers.new("StrapThick", "SOLIDIFY")
            sol_s.thickness = 0.006
        _parent_keep_world_to_bone(h_leg, rig, pb_tr.name)

    if pb_tl is not None:
        tl_mid = rig.matrix_world @ (pb_tl.head.lerp(pb_tl.tail, 0.48))
        c_leg = bpy.data.objects.new("Hero_CargoPocket_L", None)
        col.objects.link(c_leg)
        c_leg.location = tl_mid
        _add_box(c_leg, "CargoPocket_L_Body", (+0.102, -0.005, 0.0), (0.028, 0.132, 0.185), mat=cordura_mat, bevel=0.010)
        _add_box(c_leg, "CargoPocket_L_Flap", (+0.108, -0.005, +0.072), (0.024, 0.134, 0.042), mat=webbing_mat, bevel=0.006)
        _parent_keep_world_to_bone(c_leg, rig, pb_tl.name)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Real 3D Golden-Hour Military Basecamp Set
# ─────────────────────────────────────────────────────────────────────────────

def _build_military_basecamp(col: bpy.types.Collection) -> None:
    rng = random.Random(108)

    dirt_maps = cc0.fetch_polyhaven_pbr("stony_dirt_path", res="2k")
    dirt_mat = cc0.build_pbr_material(
        "Mat_BasecampDirt",
        dirt_maps,
        scale=0.38,
        box_projection=True,
        box_blend=0.25,
        normal_strength=1.25,
        roughness_mult=1.08,
        tint_rgba=(0.95, 0.84, 0.68, 1.0),
    )

    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=96, y_segments=96, size=24.0)
    for v in bm_g.verts:
        d = math.hypot(v.co.x, v.co.y)
        flat_fac = _smoothstep(0.65, 2.8, d)
        und = (
            math.sin(v.co.x * 0.65 + 0.4) * math.cos(v.co.y * 0.55 - 0.2) * 0.045
            + math.sin(v.co.x * 2.1 + v.co.y * 1.7) * 0.015
        )
        hill = 0.0
        if v.co.y > 9.5:
            h_f = (v.co.y - 9.5) / 14.5
            hill = (h_f ** 1.7) * (2.6 + 1.4 * math.sin(v.co.x * 0.22 + 0.8) + 0.7 * math.cos(v.co.x * 0.52))
        v.co.z = und * flat_fac + hill
    for f in bm_g.faces:
        f.smooth = True
    g_mesh = bpy.data.meshes.new("BasecampTerrain_Mesh")
    g_mesh.materials.append(dirt_mat)
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    col.objects.link(bpy.data.objects.new("BasecampTerrain", g_mesh))

    pebble_mat = _make_weathered_fabric_mat("Mat_DesertPebble", (0.24, 0.20, 0.15), (0.12, 0.10, 0.08), roughness=0.92, weave_scale=80.0, fold_scale=18.0)
    grass_mat = _make_weathered_fabric_mat("Mat_DryDesertGrass", (0.14, 0.16, 0.06), (0.07, 0.08, 0.03), roughness=0.88, weave_scale=120.0, fold_scale=24.0)

    bm_peb = bmesh.new()
    for _ in range(95):
        px = rng.uniform(-3.6, 3.6)
        py = rng.uniform(-2.6, 5.5)
        if math.hypot(px, py) < 0.42:
            continue
        r = rng.uniform(0.014, 0.048)
        res = bmesh.ops.create_icosphere(bm_peb, subdivisions=1, radius=r)
        sx, sy, sz = rng.uniform(0.8, 1.4), rng.uniform(0.8, 1.4), rng.uniform(0.35, 0.65)
        for v in res["verts"]:
            v.co.x = v.co.x * sx + px
            v.co.y = v.co.y * sy + py
            v.co.z = v.co.z * sz + r * sz * 0.35
    for f in bm_peb.faces:
        f.smooth = True
    pm = bpy.data.meshes.new("BasecampPebbles_Mesh")
    pm.materials.append(pebble_mat)
    bm_peb.to_mesh(pm)
    bm_peb.free()
    col.objects.link(bpy.data.objects.new("BasecampPebbles", pm))

    bm_gr = bmesh.new()
    for _ in range(24):
        gx = rng.uniform(-3.2, 3.2)
        gy = rng.uniform(-1.6, 4.5)
        if math.hypot(gx, gy) < 0.65:
            continue
        for _b in range(9):
            ang = rng.uniform(0, 2 * math.pi)
            h = rng.uniform(0.05, 0.12)
            lean = rng.uniform(0.02, 0.06)
            w = 0.006
            v0 = bm_gr.verts.new((gx + math.cos(ang) * 0.02, gy + math.sin(ang) * 0.02, 0.0))
            v1 = bm_gr.verts.new((gx + math.cos(ang) * 0.02 - math.sin(ang) * w, gy + math.sin(ang) * 0.02 + math.cos(ang) * w, 0.0))
            v2 = bm_gr.verts.new((gx + math.cos(ang) * (0.02 + lean), gy + math.sin(ang) * (0.02 + lean), h))
            bm_gr.faces.new((v0, v1, v2))
    gm = bpy.data.meshes.new("BasecampDryGrass_Mesh")
    gm.materials.append(grass_mat)
    bm_gr.to_mesh(gm)
    bm_gr.free()
    col.objects.link(bpy.data.objects.new("BasecampDryGrass", gm))

    def _place_ph(asset_id, name, loc, rot_z_deg, target_dim):
        try:
            root = cc0.load_polyhaven_model(asset_id, res="2k", root_name=name, collection=col, target_max_dim_m=target_dim)
            root.location = loc
            root.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
            return root
        except Exception as exc:
            print(f"[Basecamp] Could not load {asset_id}: {exc}", flush=True)
            return None

    _place_ph("old_military_crate", "PH_MilCrate_Left", (-1.38, 2.55, 0.0), 14.0, 0.78)
    _place_ph("wooden_military_crate", "PH_MilCrate_Right", (1.60, 2.90, 0.0), -18.0, 0.86)
    _place_ph("ammo_box", "PH_AmmoBox_L", (-1.02, 2.15, 0.0), 34.0, 0.34)
    _place_ph("metal_jerrycan_green", "PH_Jerrycan_R", (1.26, 2.45, 0.0), -40.0, 0.44)

    burlap_mat = _make_weathered_fabric_mat("Mat_BurlapSandbag", (0.36, 0.29, 0.19), (0.17, 0.13, 0.09), roughness=0.95, weave_scale=240.0, fold_scale=16.0)
    wire_mat = _make_metal_mat("Mat_BarbedWire", (0.30, 0.29, 0.27), metallic=0.88, roughness=0.38)
    post_mat = _make_metal_mat("Mat_FencePost", (0.10, 0.11, 0.08), metallic=0.65, roughness=0.62)

    bm_all_sb = bmesh.new()
    for side_idx, (x0, x1, wy) in enumerate(((-4.2, -1.05, 3.65), (1.05, 4.3, 3.75))):
        for row in range(4):
            z_c = 0.072 + row * 0.128
            x_off = 0.21 if (row % 2 == 1) else 0.0
            bx = x0 + x_off
            while bx <= x1:
                by = wy + rng.uniform(-0.04, 0.04)
                rz = math.radians(rng.uniform(-6.0, 6.0))
                bm_one = bmesh.new()
                bmesh.ops.create_uvsphere(bm_one, u_segments=14, v_segments=10, radius=1.0)
                for v in bm_one.verts:
                    pinch = 1.0 - 0.22 * (v.co.x * v.co.x)
                    lump = 1.0 + 0.09 * math.sin(v.co.x * 7.0 + bx * 5.0) * math.cos(v.co.y * 6.0 + row * 2.0)
                    v.co.x *= 0.24 * lump
                    v.co.y *= 0.145 * pinch * lump
                    v.co.z *= 0.078 * pinch * lump
                    if v.co.z < -0.052:
                        v.co.z = -0.052 + (v.co.z + 0.052) * 0.22
                mat_t = Matrix.Translation((bx, by, z_c)) @ Matrix.Rotation(rz, 4, "Z")
                bmesh.ops.transform(bm_one, matrix=mat_t, verts=bm_one.verts)
                vmap = {v.index: bm_all_sb.verts.new(v.co) for v in bm_one.verts}
                for f in bm_one.faces:
                    try:
                        nf = bm_all_sb.faces.new([vmap[v.index] for v in f.verts])
                        nf.smooth = True
                    except ValueError:
                        pass
                bm_one.free()
                bx += 0.44

        curve_data = bpy.data.curves.new(f"BarbedWire_{side_idx}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = 0.0038
        curve_data.bevel_resolution = 2
        spline = curve_data.splines.new("POLY")
        n_pts = 200
        spline.points.add(n_pts - 1)
        for pi in range(n_pts):
            frac = pi / float(n_pts - 1)
            ang = frac * 12.0 * 2.0 * math.pi
            wx = x0 + frac * (x1 - x0) + 0.15 * math.cos(ang)
            wy_c = wy + 0.16 * math.sin(ang)
            wz = 0.70 + 0.19 * math.cos(ang)
            spline.points[pi].co = (wx, wy_c, wz, 1.0)
        wire_obj = bpy.data.objects.new(f"BarbedWire_{side_idx}", curve_data)
        wire_obj.data.materials.append(wire_mat)
        col.objects.link(wire_obj)

        for px in (x0 + 0.25, (x0 + x1) * 0.5, x1 - 0.15):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.016, depth=0.95, location=(px, wy, 0.47))
            pobj = bpy.context.active_object
            pobj.data.materials.append(post_mat)

    sb_mesh = bpy.data.meshes.new("Sandbags_Mesh")
    sb_mesh.materials.append(burlap_mat)
    bm_all_sb.to_mesh(sb_mesh)
    bm_all_sb.free()
    col.objects.link(bpy.data.objects.new("Sandbags_Walls", sb_mesh))

    tent_mat = _make_weathered_fabric_mat("Mat_MilitaryTentCanvas", (0.24, 0.21, 0.14), (0.11, 0.10, 0.06), roughness=0.90, weave_scale=150.0, fold_scale=5.0)

    def _build_tent(name, loc, rot_z_deg, w=3.8, l=5.4, h_wall=1.65, h_peak=2.85):
        bm_t = bmesh.new()
        nx, ny = 8, 10
        grid = []
        for iy in range(ny + 1):
            fy = (iy / float(ny) - 0.5) * l
            row = []
            for ix in range(nx + 1):
                fx = (ix / float(nx) - 0.5) * w
                u = abs(fx) / (w * 0.5)
                sag = -0.10 * math.sin(u * math.pi) * (0.7 + 0.3 * math.sin(iy * 1.4))
                fz = h_peak - (h_peak - h_wall) * u + sag
                row.append(bm_t.verts.new((fx, fy, fz)))
            grid.append(row)
        for iy in range(ny):
            for ix in range(nx):
                f = bm_t.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
                f.smooth = True
        for side_i in (0, nx):
            fx = -w * 0.5 if side_i == 0 else w * 0.5
            bot = [bm_t.verts.new((fx, (iy / float(ny) - 0.5) * l, 0.0)) for iy in range(ny + 1)]
            for iy in range(ny):
                f = bm_t.faces.new((grid[iy][side_i], grid[iy + 1][side_i], bot[iy + 1], bot[iy]))
                f.smooth = True
        for end_iy in (0, ny):
            fy = -l * 0.5 if end_iy == 0 else l * 0.5
            for ix in range(nx):
                if end_iy == 0 and (nx // 2 - 1 <= ix <= nx // 2):
                    continue
                v_b0 = bm_t.verts.new(((ix / float(nx) - 0.5) * w, fy, 0.0))
                v_b1 = bm_t.verts.new((((ix + 1) / float(nx) - 0.5) * w, fy, 0.0))
                f = bm_t.faces.new((grid[end_iy][ix], grid[end_iy][ix + 1], v_b1, v_b0))
                f.smooth = True
        tm = bpy.data.meshes.new(name + "_Mesh")
        tm.materials.append(tent_mat)
        bm_t.to_mesh(tm)
        bm_t.free()
        to = bpy.data.objects.new(name, tm)
        col.objects.link(to)
        to.location = loc
        to.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        sol = to.modifiers.new("TentThick", "SOLIDIFY")
        sol.thickness = 0.015
        return to

    _build_tent("MilitaryTent_Right", (4.8, 8.6, 0.0), -28.0, w=3.8, l=5.4, h_wall=1.65, h_peak=2.85)
    _build_tent("MilitaryTent_LeftBack", (-5.8, 12.0, 0.0), 22.0, w=4.2, l=6.0, h_wall=1.70, h_peak=2.95)

    truck_mat = _make_weathered_fabric_mat("Mat_MilitaryTruckPaint", (0.14, 0.16, 0.10), (0.06, 0.07, 0.04), roughness=0.58, weave_scale=90.0, fold_scale=5.0)
    tire_mat = _make_metal_mat("Mat_TruckTire", (0.022, 0.021, 0.020), metallic=0.05, roughness=0.88)
    wind_mat = _make_metal_mat("Mat_TruckWindshield", (0.05, 0.07, 0.08), metallic=0.25, roughness=0.08)

    def _build_mil_truck(name, loc, rot_z_deg):
        tr = bpy.data.objects.new(name, None)
        col.objects.link(tr)
        tr.location = loc
        tr.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))

        def _p(nm, l, s, m):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=l, scale=s)
            o = bpy.context.active_object
            o.name = f"{name}_{nm}"
            o.parent = tr
            o.data.materials.append(m)
            return o

        _p("Chassis", (0.0, 0.0, 0.78), (2.2, 5.6, 0.42), truck_mat)
        _p("Cab", (0.0, -1.75, 1.55), (2.15, 1.75, 1.35), truck_mat)
        _p("Windshield", (0.0, -2.63, 1.72), (1.85, 0.06, 0.62), wind_mat)
        _p("CargoBed", (0.0, 0.95, 1.35), (2.25, 3.65, 0.85), truck_mat)
        _p("CanvasCanopy", (0.0, 0.95, 2.25), (2.20, 3.60, 1.15), tent_mat)
        for sx in (-1.05, 1.05):
            for wy in (-1.75, 0.65, 1.95):
                bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.50, depth=0.34, location=(sx, wy, 0.50), rotation=(0.0, math.radians(90.0), 0.0))
                w = bpy.context.active_object
                w.name = f"{name}_Wheel_{sx}_{wy}"
                w.parent = tr
                w.data.materials.append(tire_mat)

    _build_mil_truck("MilitaryTruck_1", (-4.4, 10.6, 0.0), 28.0)
    _build_mil_truck("MilitaryTruck_2", (-1.8, 14.5, 0.0), 16.0)

    # Golden-Hour Floating Dust Motes in Air
    mote_mat = bpy.data.materials.new("Mat_GoldenDustMotes")
    mnt = mote_mat.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    mmix = mnt.nodes.new("ShaderNodeMixShader")
    mtrans = mnt.nodes.new("ShaderNodeBsdfTransparent")
    mem = mnt.nodes.new("ShaderNodeEmission")
    mem.inputs["Color"].default_value = (1.0, 0.72, 0.34, 1.0)
    mem.inputs["Strength"].default_value = 4.2
    mmix.inputs["Fac"].default_value = 0.50
    mnt.links.new(mtrans.outputs["BSDF"], mmix.inputs[1])
    mnt.links.new(mem.outputs["Emission"], mmix.inputs[2])
    mnt.links.new(mmix.outputs["Shader"], mout.inputs["Surface"])

    bm_m = bmesh.new()
    for _ in range(52):
        mx = rng.uniform(-1.5, 1.5)
        my = rng.uniform(-1.1, 3.0)
        mz = rng.uniform(0.7, 2.2)
        if math.hypot(mx, my) < 0.55:
            continue
        r = rng.uniform(0.0020, 0.0042)
        res = bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=r)
        for v in res["verts"]:
            v.co += Vector((mx, my, mz))
    mm = bpy.data.meshes.new("GoldenDustMotes_Mesh")
    mm.materials.append(mote_mat)
    bm_m.to_mesh(mm)
    bm_m.free()
    mobj = bpy.data.objects.new("GoldenDustMotes", mm)
    mobj.visible_shadow = False
    col.objects.link(mobj)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Analytical 2-Bone Arm IK & Articulated Finger Rigging Helpers
# ─────────────────────────────────────────────────────────────────────────────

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


# ─────────────────────────────────────────────────────────────────────────────
# 5. Main Scene Builder & Full HD Cycles Renderer
# ─────────────────────────────────────────────────────────────────────────────

def build_and_render(
    ar15_glb: str,
    out_png: str,
    samples: int = 48,
    res_x: int = 1080,
    res_y: int = 1920,
    device: str = "GPU",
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
    scene.cycles.adaptive_threshold = 0.014
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = False

    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    # Properly exposed AgX cinema headroom -> ZERO blown-out skin highlights!
    scene.view_settings.exposure = -0.52

    col = scene.collection

    # 1. Real 32-Bit Poly Haven Golden-Hour Sunset Sky EXR HDRI (warm amber horizon behind soldier!)
    cc0.apply_hdri_world("sunset_in_the_chalk_quarry", res="2k", strength=0.58, rot_z_deg=148.0)
    _build_military_basecamp(col)

    # Dramatic Low-Angle Golden-Hour Grazing Side-Back Sun (105 deg Rembrandt sculpting + warm rim edge!)
    sun_d = bpy.data.lights.new("GoldenHourSun", type="SUN")
    sun_d.energy = 3.4
    sun_d.color = (1.0, 0.70, 0.36)
    sun_d.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new("GoldenHourSun", sun_d)
    col.objects.link(sun_obj)
    # Raking low golden sunlight from screen-left-side/front-3/4 -> carves rich shadows across nose, cheek & vest!
    sun_obj.rotation_euler = (math.radians(74.0), math.radians(8.0), math.radians(-108.0))

    # Subtle Cool Sky Shadow-Side Fill (ZERO bright frontal wash!)
    sky_fill_d = bpy.data.lights.new("CoolSkyShadowFill", type="AREA")
    sky_fill_d.energy = 8.5
    sky_fill_d.color = (0.58, 0.76, 1.0)
    sky_fill_d.shape = "RECTANGLE"
    sky_fill_d.size = 2.2
    sky_fill_d.size_y = 2.0
    sky_fill_d.spread = math.radians(105.0)
    sky_fill = bpy.data.objects.new("CoolSkyShadowFill", sky_fill_d)
    col.objects.link(sky_fill)
    sky_fill.location = Vector((1.85, -1.25, 1.75))
    sky_fill.rotation_euler = (Vector((0.0, -0.08, 1.48)) - sky_fill.location).to_track_quat("-Z", "Y").to_euler()

    # Crisp Warm Golden Sunset Back-Rim on Helmet, Right Shoulder & AR-15 Barrel!
    rim_d = bpy.data.lights.new("SunsetBackRim", type="AREA")
    rim_d.energy = 68.0
    rim_d.color = (1.0, 0.64, 0.28)
    rim_d.shape = "RECTANGLE"
    rim_d.size = 0.90
    rim_d.size_y = 1.60
    rim_d.spread = math.radians(56.0)
    rim_obj = bpy.data.objects.new("SunsetBackRim", rim_d)
    col.objects.link(rim_obj)
    rim_obj.location = Vector((1.35, 1.45, 2.05))
    rim_obj.rotation_euler = (Vector((0.0, 0.0, 1.48)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()

    # 2. Spawn Newton's Exact MPFB2 4K Rigged Human Facing -Y (`yaw_deg=0.0`)!
    cfg = {
        "gender": 1.0,
        "age": 0.62,
        "muscle": 0.80,
        "weight": 0.48,
        "height": 0.64,
        "caucasian": 0.76,
        "african": 0.12,
        "asian": 0.12,
        "skin_assets": ["middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo"],
        "eyebrow_assets": ["eyebrow002.mhclo"],
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
    }
    actor = mc.create_realistic_scientist(
        name="Hero_MPFB_Soldier",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

    if equipped.get("Hair") is not None:
        equipped["Hair"].hide_render = True
        equipped["Hair"].hide_viewport = True

    mc.apply_natural_stance(rig, frame=1)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    # Locate exact eye center in rest/world space before painting beard stubble & mounting helmet!
    eye_obj = equipped.get("Eyes")
    eye_verts_w = [eye_obj.matrix_world @ v.co for v in eye_obj.data.vertices]
    l_eye_w = min((p for p in eye_verts_w if p.x > 0.0), key=lambda p: p.y)
    r_eye_w = min((p for p in eye_verts_w if p.x < 0.0), key=lambda p: p.y)
    eye_mid = (l_eye_w + r_eye_w) * 0.5
    eye_mid_local = body.matrix_world.inverted() @ eye_mid
    print(f"[MPFB Soldier V2] eye_mid={tuple(round(v, 3) for v in eye_mid)}", flush=True)

    _paint_stubble_attribute(body, eye_mid_local)
    warm_grade_mpfb_skin(body, gamma=1.32, saturation=1.18, value=0.54)
    _apply_attribute_photoreal_eyes(equipped.get("Eyes"), iris_rgb=(0.085, 0.050, 0.022), inner_rgb=(0.18, 0.105, 0.038))
    _darken_eyebrows(equipped.get("Eyebrows"))

    # Battle-Worn Multicam Ripstop Combat Uniform + Real 3D Cloth Wrinkle Displacement + Desert Boots
    multicam_shirt = _make_multicam_ripstop_mat("Mat_Multicam_Shirt", scale=18.0, roughness=0.88)
    multicam_pants = _make_multicam_ripstop_mat("Mat_Multicam_Pants", scale=16.0, roughness=0.88)
    boots_mat = _make_cordura_mat("Mat_DesertBoots", (0.14, 0.11, 0.070), (0.068, 0.052, 0.034), roughness=0.68)
    for k, m in (("Shirt", multicam_shirt), ("Pants", multicam_pants), ("Shoes", boots_mat)):
        if equipped.get(k) is not None and equipped[k].data is not None:
            equipped[k].data.materials.clear()
            equipped[k].data.materials.append(m)
    _add_cloth_wrinkle_displace(equipped.get("Shirt"), strength=0.0085, scale=0.11)
    _add_cloth_wrinkle_displace(equipped.get("Pants"), strength=0.0095, scale=0.13)

    _add_tear_meniscus(rig, l_eye_w, r_eye_w, col)
    _mount_fast_helmet(rig, eye_mid, col)
    _build_tactical_gear_rigged(rig, col)

    # Specular-only eye catchlight (gives sharp golden-hour glint inside dark hazel irises!)
    catch_d = bpy.data.lights.new("Eye_Catchlight", type="AREA")
    catch_d.energy = 14.0
    catch_d.color = (1.0, 0.94, 0.84)
    catch_d.shape = "DISK"
    catch_d.size = 0.22
    catch_d.spread = math.radians(48.0)
    catch_d.diffuse_factor = 0.0
    catch_d.specular_factor = 2.40
    catch_obj = bpy.data.objects.new("Eye_Catchlight", catch_d)
    col.objects.link(catch_obj)
    catch_obj.location = Vector((-0.65, -1.45, eye_mid.z + 0.14))
    catch_obj.rotation_euler = (eye_mid - catch_obj.location).to_track_quat("-Z", "Y").to_euler()

    # 3. Import AAA Textured Suppressed AR-15 / M4A1 Centered on Right-Hand Pistol Grip `(0,0,0)`!
    rifle_pivot = bpy.data.objects.new("AR15_PistolGripPivot", None)
    col.objects.link(rifle_pivot)
    ar_scale = 0.405  # Crisp realistic carbine proportion so ENTIRE rifle + suppressor fits cleanly in 9:16!
    ar_align = bpy.data.objects.new("AR15_Align", None)
    col.objects.link(ar_align)
    ar_align.parent = rifle_pivot
    ar_align.rotation_mode = "XYZ"
    ar_align.rotation_euler = (0.0, 0.0, math.radians(180.0))
    ar_align.scale = (ar_scale, ar_scale, ar_scale)
    ar_align.location = (0.44 * ar_scale, 0.0, 0.14 * ar_scale)

    before_ar = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ar15_glb))
    ar_objs = [o for o in bpy.data.objects if o not in before_ar]
    _enhance_textured_glb_materials(ar_objs, roughness_floor=0.32, bump_strength=0.07)
    for o in ar_objs:
        if o.parent is None:
            o.parent = ar_align

    foregrip_local = Vector((0.68 * ar_scale, +0.012, 0.095 * ar_scale))

    # 4. Dynamic Hero 3/4 Stance + Intense Commanding Face Gaze + Exact Pistol-Grip IK!
    prev_quats: dict[str, Quaternion] = {}
    # Stronger heroic 3/4 chest turn (22 deg) so silhouette is dynamic & cinematic, NEVER flat ID mugshot!
    torso_rx, torso_ry, torso_rz = 3.5, -1.5, 22.0
    _set_char_rot_cont(rig, "spine05", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=1)
    _set_char_rot_cont(rig, "spine04", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=1)
    _set_char_rot_cont(rig, "spine03", torso_rx * 0.30, torso_ry * 0.30, torso_rz * 0.25, prev_quats, frame=1)
    _set_char_rot_cont(rig, "spine02", torso_rx * 0.20, torso_ry * 0.20, torso_rz * 0.15, prev_quats, frame=1)

    # Head turns cleanly back toward the 3/4 camera (-X, -Y) with commanding chin-down intensity!
    head_pitch, head_yaw, head_roll = 3.2, -16.0, -2.0
    _set_char_rot_cont(rig, "neck01", -torso_rx * 0.25 + head_pitch * 0.45, head_roll * 0.40, -torso_rz * 0.35 + head_yaw * 0.45, prev_quats, frame=1)
    _set_char_rot_cont(rig, "head", -torso_rx * 0.20 + head_pitch * 0.55, head_roll * 0.60, -torso_rz * 0.25 + head_yaw * 0.55, prev_quats, frame=1)
    bpy.context.view_layer.update()

    # Position Suppressed AR-15 cleanly in tactical Patrol Low-Ready (aligned with his 3/4 chest turn!)
    rifle_pivot.location = Vector((-0.095, -0.275, eye_mid.z - 0.525))
    rifle_pivot.rotation_euler = (math.radians(8.0), math.radians(24.0), math.radians(-10.0))
    rifle_pivot.keyframe_insert("location", frame=1)
    rifle_pivot.keyframe_insert("rotation_euler", frame=1)
    bpy.context.view_layer.update()

    r_mat3 = rifle_pivot.matrix_world.to_3x3()
    rx_w = (r_mat3 @ Vector((1.0, 0.0, 0.0))).normalized()
    ry_w = (r_mat3 @ Vector((0.0, 1.0, 0.0))).normalized()
    rz_w = (r_mat3 @ Vector((0.0, 0.0, 1.0))).normalized()

    # Exact calibrated pistol-grip handle center (2.6cm lower than receiver tang so fingers wrap tightly on grip!)
    r_tgt = rifle_pivot.matrix_world @ Vector((-0.018, -0.008, -0.028))
    l_tgt = rifle_pivot.matrix_world @ foregrip_local

    r_fwd = (rx_w * 0.92 - rz_w * 0.38).normalized()
    r_palm = (ry_w * 0.96 - rz_w * 0.20).normalized()
    r_pole = Vector((-0.74, 0.38, -0.55)).normalized()

    l_fwd = (-ry_w * 0.72 + rz_w * 0.54 - rx_w * 0.40).normalized()
    l_palm = (rz_w * 0.80 + ry_w * 0.44 - rx_w * 0.34).normalized()
    l_pole = Vector((+0.74, 0.34, -0.58)).normalized()

    _pose_clavicle_arm_to_world_target(
        rig, "right",
        grip_target_w=(r_tgt.x, r_tgt.y, r_tgt.z),
        hand_fwd_w=(r_fwd.x, r_fwd.y, r_fwd.z),
        hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
        pole_w=(r_pole.x, r_pole.y, r_pole.z),
        clav_ua_hint_deg=(-24.0, -18.0, +16.0),
        prev_quats=prev_quats,
        palm_offset_m=0.008,
        frame=1,
    )
    _pose_clavicle_arm_to_world_target(
        rig, "left",
        grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
        hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
        hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
        pole_w=(l_pole.x, l_pole.y, l_pole.z),
        clav_ua_hint_deg=(-30.0, +20.0, -18.0),
        prev_quats=prev_quats,
        palm_offset_m=0.010,
        frame=1,
    )
    _apply_tactical_fingers(rig, "right", curl=0.98, index_curl=0.18, thumb_curl=0.62, frame=1)
    _apply_tactical_fingers(rig, "left", curl=0.82, index_curl=0.74, thumb_curl=0.40, frame=1)

    # Intense Determined Facial Acting (Newton-grade MPFB2 brow furrow + subtle sun-squint + piercing lens gaze!)
    mc.apply_facial_acting(
        rig,
        t=0.0,
        frame=1,
        jaw_open_deg=0.3,
        brow_lift=-0.52,
        smile=-0.10,
        blink_period=4.5,
        blink_phase=2.1,
        eye_yaw_deg=-2.5,
        eye_pitch_deg=-1.4,
        lip_narrow=0.05,
    )
    for side in ("L", "R"):
        mc.set_bone_char_rot(rig, f"orbicularis03.{side}", rx_deg=3.2, frame=1)
        mc.set_bone_char_rot(rig, f"orbicularis04.{side}", rx_deg=-4.2, frame=1)

    bpy.context.view_layer.update()

    # 5. Blender 5.3 Linear-Light Fog Glow Halation
    try:
        scene.use_nodes = True
        if hasattr(scene.render, "compositor_device"):
            scene.render.compositor_device = "CPU"
        cgrp = bpy.data.node_groups.new("MPFBSoldierComp", "CompositorNodeTree")
        scene.compositing_node_group = cgrp
        cgrp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = cgrp.nodes.new("CompositorNodeRLayers")
        glare = cgrp.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "inputs") and "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Fog Glow"
        if "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.25
        if "Strength" in glare.inputs:
            glare.inputs["Strength"].default_value = 0.28
        out_n = cgrp.nodes.new("NodeGroupOutput")
        cgrp.links.new(rl.outputs["Image"], glare.inputs["Image"])
        cgrp.links.new(glare.outputs["Image"], out_n.inputs["Image"])
    except Exception as exc:
        print(f"[Comp] Skipping Fog Glow ({exc})", flush=True)

    # 6. Hero 3/4 Cinema Portrait Camera (54mm f/2.0 creamy bokeh — dynamic hero angle, FULL rifle inside frame!)
    cam_data = bpy.data.cameras.new("HeroSoldier_Cam")
    cam_data.lens = 54.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 2.0
    cam_data.dof.aperture_blades = 6
    cam = bpy.data.objects.new("HeroSoldier_Cam", cam_data)
    col.objects.link(cam)
    scene.camera = cam

    # Subtle hero low-angle 3/4 camera (-0.52m left) -> cinematic depth, full rifle & golden sunset bokeh!
    cam_loc = Vector((-0.52, -2.42, 1.32))
    cam_tgt = Vector((0.03, -0.06, 1.34))
    cam.location = cam_loc
    cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
    cam_data.dof.focus_distance = (eye_mid - cam_loc).length

    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.frame_set(1)
    scene.render.filepath = str(out_path)
    print(f"[MPFB Soldier V2] Scene built in {time.time() - t0:.1f}s. Rendering {res_x}x{res_y} @ {samples}spp -> {out_path}", flush=True)
    t_r = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[MPFB Soldier V2] Render DONE in {time.time() - t_r:.1f}s -> {out_path}", flush=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--ar15-glb", default="/mnt/studio_cache/ai_models/aaa_suppressed_ar15_textured.glb")
    ap.add_argument("--out-png", default="/tmp/mpfb_soldier_fhd.png")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--res-x", type=int, default=1080)
    ap.add_argument("--res-y", type=int, default=1920)
    ap.add_argument("--device", default="GPU")
    args = ap.parse_args(argv)
    build_and_render(
        ar15_glb=args.ar15_glb,
        out_png=args.out_png,
        samples=args.samples,
        res_x=args.res_x,
        res_y=args.res_y,
        device=args.device,
    )


if __name__ == "__main__":
    main()
