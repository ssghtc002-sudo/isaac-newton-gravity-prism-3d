"""
build_ai3d_firing_5s_scene.py — AAA Rigged Photoreal Tactical Hero Firing AI-3D Glock 19 Gen 5 (5s @ 30fps)
Can run BOTH locally (CPU quick QA frames) and on Modal GPU (full 150-frame Cycles CUDA/OPTIX animation).

V2 AAA Upgrades:
  1. 20,000-Strand 2-Layer 3D Modern Tactical Haircut (hides old grey slick-back `short04.mhclo` cap completely!):
     - Layer 1: 8,000 dense tapered fade base strands covering scalp/temples/nape (zero bare scalp gaps!)
     - Layer 2: 12,000 clumped textured swept-up modern tactical quiff strands (`Principled Hair BSDF`)
     - Plus 4,800 crisp 3D designer beard stubble strands — ALL bone-parented cleanly to `head`!
  2. True Modern Thumbs-Forward Two-Handed Pistol Grip (ZERO floating, ZERO stray finger!):
     - Glock 19 seated deep into the palm web / beavertail tang
     - Right index finger curled cleanly inside trigger guard squeezing the trigger on every shot
     - Left support hand wrapped snugly over right knuckles with all 4 fingers tightly curled!
  3. AAA 3-Tone Realistic Tactical Wardrobe:
     - Matte Charcoal-Black Ripstop Combat Shirt + sculpted high tactical zip collar (hides old neckline!)
     - Ranger-Green Contoured 1000D Cordura Plate Carrier (ribcage-curved ballistic plate, 5 horizontal MOLLE
       webbing straps, velcro tactical chest patch, 3 contoured mag pouches with bungee cords & mag tips,
       PTT comms + coiled cord + tactical radio/antenna, padded shoulder straps with buckles!)
     - Coyote-Tan Ripstop Tactical Pants + Black Tactical Duty Belt with metallic Cobra quick-release buckle!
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
SHOT_FRAMES = (42, 76, 110)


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


# ── Self-Contained AgX Warm Skin Grading ──
def warm_grade_mpfb_skin(body_obj: Any, gamma: float = 1.24, saturation: float = 1.18, value: float = 0.58) -> None:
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
                    node.inputs["Roughness"].default_value = 0.43
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.38
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.25
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)

    for slot in body_obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


# ── Rig-Proof Photoreal EyeCoords Eyes ──
def _apply_attribute_photoreal_eyes(
    eye_obj: bpy.types.Object | None,
    iris_rgb=(0.07, 0.21, 0.30),
    inner_rgb=(0.30, 0.18, 0.06),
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
        bsdf.inputs["Coat Roughness"].default_value = 0.010
        bsdf.inputs["Coat IOR"].default_value = 1.40
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_name = "EyeCoords"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_node.outputs["Color"], sep.inputs["Color"])

    comb_ang = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Green"], comb_ang.inputs["X"])
    nt.links.new(sep.outputs["Blue"], comb_ang.inputs["Y"])
    nt.links.new(sep.outputs["Red"], comb_ang.inputs["Z"])

    noise_iris = nt.nodes.new("ShaderNodeTexNoise")
    noise_iris.inputs["Scale"].default_value = 30.0
    noise_iris.inputs["Detail"].default_value = 8.0
    noise_iris.inputs["Roughness"].default_value = 0.60
    nt.links.new(comb_ang.outputs["Vector"], noise_iris.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    cr.elements[0].position = 0.215
    cr.elements[0].color = (0.001, 0.001, 0.002, 1.0)
    cr.elements[1].position = 0.245
    cr.elements[1].color = (*inner_rgb, 1.0)
    e2 = cr.elements.new(0.355)
    e2.color = (*iris_rgb, 1.0)
    e3 = cr.elements.new(0.455)
    e3.color = (0.010, 0.018, 0.028, 1.0)
    e4 = cr.elements.new(0.505)
    e4.color = (0.62, 0.56, 0.52, 1.0)
    e5 = cr.elements.new(0.62)
    e5.color = (0.80, 0.76, 0.72, 1.0)
    nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])

    in_iris = nt.nodes.new("ShaderNodeMath")
    in_iris.operation = "LESS_THAN"
    nt.links.new(sep.outputs["Red"], in_iris.inputs[0])
    in_iris.inputs[1].default_value = 0.458

    fib_fac = nt.nodes.new("ShaderNodeMath")
    fib_fac.operation = "MULTIPLY"
    nt.links.new(in_iris.outputs["Value"], fib_fac.inputs[0])
    fib_fac.inputs[1].default_value = 0.40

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
                    hsv.inputs["Value"].default_value = 0.08
                    nt.links.new(src, hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], n.inputs["Base Color"])
                n.inputs["Roughness"].default_value = 0.72


def _build_principled_hair_material(name: str, melanin: float = 0.96, roughness: float = 0.48) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hair = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.parametrization = "MELANIN"
    hair.inputs["Melanin"].default_value = melanin
    hair.inputs["Melanin Redness"].default_value = 0.14
    hair.inputs["Roughness"].default_value = roughness
    hair.inputs["Radial Roughness"].default_value = 0.54
    hair.inputs["Coat"].default_value = 0.0
    hair.inputs["IOR"].default_value = 1.55
    nt.links.new(hair.outputs["BSDF"], out.inputs["Surface"])
    return mat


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


def _build_head_frame(l_eye_w: Vector, r_eye_w: Vector) -> tuple[Vector, Vector, Vector, Vector]:
    eye_mid = (l_eye_w + r_eye_w) * 0.5
    right_x = (l_eye_w - r_eye_w).normalized()
    up_hint = Vector((0.0, 0.0, 1.0))
    back_y = up_hint.cross(right_x).normalized()
    up_z = right_x.cross(back_y).normalized()
    head_c = eye_mid + back_y * 0.088 + up_z * 0.014
    return head_c, right_x, back_y, up_z


# ── AAA 20,000-Strand 2-Layer 3D Modern Tactical Haircut + Crisp Beard Stubble ──
def _build_rigged_3d_hair_and_stubble(
    rig: bpy.types.Object,
    body_obj: bpy.types.Object,
    l_eye_w: Vector,
    r_eye_w: Vector,
    col: bpy.types.Collection,
) -> None:
    """
    2-Layer Hollywood Tactical Haircut (100% real 3D Principled Hair strands, ZERO grey cap, ZERO back lump!):
      - Layer 1 (8,000 dense tapered fade base strands): hugs scalp cleanly across sides/temples/nape
        with soft baby-hair hairline feathering -> zero bright scalp peek-through!
      - Layer 2 (12,000 clumped swept modern quiff/crop strands): 35-65mm rich natural 3D volume on top
        sweeping up and slightly forward-to-side!
      - Layer 3 (4,800 designer beard stubble strands): sharp jawline, chin & mustache definition!
    """
    head_c, hx, hy, hz = _build_head_frame(l_eye_w, r_eye_w)

    def to_head(pt: Vector) -> Vector:
        d = pt - head_c
        return Vector((d.dot(hx), d.dot(hy), d.dot(hz)))

    def to_head_dir(vec: Vector) -> Vector:
        return Vector((vec.dot(hx), vec.dot(hy), vec.dot(hz)))

    def from_head_dir(lvec: Vector) -> Vector:
        return (hx * lvec.x + hy * lvec.y + hz * lvec.z).normalized()

    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = body_obj.evaluated_get(deps)
    eval_mesh = eval_obj.to_mesh()
    mw = body_obj.matrix_world
    nmat = mw.to_3x3().inverted().transposed()

    fade_polys = []
    top_polys = []
    beard_polys = []

    for p in eval_mesh.polygons:
        if p.area <= 1e-7:
            continue
        cw = mw @ p.center
        nw = (nmat @ p.normal).normalized()
        lc = to_head(cw)
        ln = to_head_dir(nw)

        # Strict symmetric ear exclusion (ONLY the protruding ear pinna, never the temple above it!)
        if abs(lc.x) > 0.072 and -0.025 < lc.y < 0.042 and -0.048 < lc.z < 0.010:
            continue

        pverts = [mw @ eval_mesh.vertices[vi].co for vi in p.vertices]
        ax = abs(lc.x)

        # Clean natural masculine hairline curve with full continuous temple coverage!
        hairline_z = 0.032 + 0.006 * min(1.0, (ax / 0.054) ** 2) - 0.018 * max(0.0, (ax - 0.046) / 0.024)
        is_crown_top = lc.z > hairline_z + 0.002 and lc.y > -0.092 and ax < 0.068
        is_front_edge = hairline_z - 0.004 < lc.z <= hairline_z + 0.020 and lc.y > -0.095 and ax < 0.070
        is_back_sides = lc.z > -0.032 and lc.y > -0.038
        is_sideburn = 0.050 < ax <= 0.072 and -0.052 < lc.y <= 0.020 and -0.038 < lc.z <= hairline_z + 0.018

        if is_crown_top or is_front_edge or is_back_sides or is_sideburn:
            dhl = lc.z - hairline_z
            fade_polys.append((cw, nw, lc, p.area, pverts, dhl))
        if is_crown_top or (lc.z > 0.026 and lc.y > -0.088 and ax < 0.066):
            dhl = lc.z - hairline_z
            top_polys.append((cw, nw, lc, p.area, pverts, dhl))

        # Crisp designer beard stubble
        in_mouth = ax < 0.035 and abs(lc.z - (-0.088)) < 0.014 and lc.y < -0.048
        in_jaw_chin = (
            -0.138 < lc.z < -0.062
            and lc.y < -0.006
            and ax < 0.066
            and not in_mouth
            and ln.y < 0.25
        )
        in_stache = ax < 0.031 and -0.077 < lc.z < -0.064 and lc.y < -0.068 and ln.y < -0.30
        if in_jaw_chin or in_stache:
            beard_polys.append((cw, nw, lc, p.area, pverts))

    eval_obj.to_mesh_clear()

    rng = random.Random(2027)

    def _sample_poly(verts):
        if len(verts) == 3:
            u, v = rng.random(), rng.random()
            if u + v > 1.0:
                u, v = 1.0 - u, 1.0 - v
            return verts[0] + (verts[1] - verts[0]) * u + (verts[2] - verts[0]) * v
        u, v = rng.random(), rng.random()
        return verts[0].lerp(verts[1], u).lerp(verts[3].lerp(verts[2], u), v)

    hair_mat = _build_principled_hair_material("Mat_HeroHair_3D", melanin=0.98, roughness=0.60)
    fade_mat = _build_principled_hair_material("Mat_HeroHair_Fade", melanin=0.98, roughness=0.64)

    # Layer 1: 12,000 Dense Tapered Fade Base Strands (100% continuous temples + nape, zero bald patches!)
    if fade_polys:
        fade_curve = bpy.data.curves.new("Hero_3DHair_FadeBase", type="CURVE")
        fade_curve.dimensions = "3D"
        fade_curve.bevel_depth = 0.00105
        fade_curve.bevel_resolution = 0
        fade_curve.resolution_u = 1
        fade_curve.materials.append(fade_mat)

        wf = [area * (2.5 if (abs(dhl) < 0.022 or abs(lc.x) > 0.048) else 1.0) for _cw, _nw, lc, area, _pv, dhl in fade_polys]
        for _cw, nw, _lc_p, _ar, pv, dhl in rng.choices(fade_polys, weights=wf, k=12000):
            root = _sample_poly(pv) - nw * 0.0005
            lc = to_head(root)
            feather = _clamp((dhl + 0.005) / 0.014, 0.30, 1.0) if lc.y < -0.015 else 1.0
            height_fade = _clamp((lc.z + 0.036) / 0.068, 0.35, 1.0)
            flen = (0.0065 + 0.0095 * height_fade) * feather * rng.uniform(0.80, 1.20)
            l_dir = Vector((
                (0.18 if lc.x > 0 else -0.18),
                0.52 if lc.z > 0.025 else 0.25,
                0.22 if lc.z > 0.035 else -0.82,
            )).normalized()
            w_dir = (nw * 0.22 + from_head_dir(l_dir) * 0.78).normalized()
            sp = fade_curve.splines.new("POLY")
            sp.points.add(2)
            p1 = root + w_dir * (flen * 0.5)
            p2 = root + w_dir * flen
            sp.points[0].co = (root.x, root.y, root.z, 1.0)
            sp.points[0].radius = 1.05 * feather
            sp.points[1].co = (p1.x, p1.y, p1.z, 1.0)
            sp.points[1].radius = 0.75 * feather
            sp.points[2].co = (p2.x, p2.y, p2.z, 1.0)
            sp.points[2].radius = 0.18

        fade_obj = bpy.data.objects.new("Hero_3DHair_FadeBase", fade_curve)
        col.objects.link(fade_obj)
        _parent_keep_world_to_bone(fade_obj, rig, "head")

    # Layer 2: 12,000 Lush Textured Modern Tactical Quiff Strands (handsome wavy clumped top!)
    if top_polys:
        top_curve = bpy.data.curves.new("Hero_3DHair_TopQuiff", type="CURVE")
        top_curve.dimensions = "3D"
        top_curve.bevel_depth = 0.00108
        top_curve.bevel_resolution = 1
        top_curve.resolution_u = 2
        top_curve.materials.append(hair_mat)

        wt = [area * (2.6 if lc.y < -0.015 else 1.2) for _cw, _nw, lc, area, _pv, _dhl in top_polys]
        clumps = [
            (
                rng.choice(top_polys)[2],
                Vector((rng.uniform(0.22, 0.52), rng.uniform(0.45, 0.80), rng.uniform(0.28, 0.58))).normalized(),
            )
            for _ in range(72)
        ]

        for _cw, nw, _lc_p, _ar, pv, dhl in rng.choices(top_polys, weights=wt, k=12000):
            root = _sample_poly(pv) - nw * 0.0008
            lc = to_head(root)
            feather = _clamp((dhl + 0.004) / 0.014, 0.40, 1.0) if lc.y < -0.015 else 1.0
            front_mask = _clamp((-lc.y - 0.005) / 0.085, 0.0, 1.0)
            length = (0.032 + 0.028 * front_mask) * (0.58 + 0.42 * feather) * rng.uniform(0.82, 1.18)

            # Natural modern sweep: front lifts up & sweeps cleanly to the side-back (zero flat plaster!)
            l_flow = Vector((
                0.42 + 0.14 * front_mask,
                0.62 - 0.12 * front_mask,
                0.35 + 0.48 * front_mask,
            )).normalized()
            best_cl = min(clumps, key=lambda cl: (cl[0] - lc).length_squared)
            l_flow = (l_flow * 0.65 + best_cl[1] * 0.35).normalized()
            w_flow = from_head_dir(l_flow)

            sp = top_curve.splines.new("POLY")
            n_pts = 5
            sp.points.add(n_pts - 1)
            pos = root.copy()
            d_cur = (nw * 0.42 + w_flow * 0.58).normalized()
            for k in range(n_pts):
                t = k / float(n_pts - 1)
                if k > 0:
                    # Slight natural gravity droop at the tips so strands arc gracefully!
                    d_cur = (
                        d_cur * 0.52
                        + w_flow * 0.48
                        + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), -0.34 * (t ** 1.4)))
                    ).normalized()
                    pos = pos + d_cur * (length / float(n_pts - 1))
                sp.points[k].co = (pos.x, pos.y, pos.z, 1.0)
                sp.points[k].radius = (1.15 - 0.90 * (t ** 1.35)) * (0.65 + 0.35 * feather)

        top_obj = bpy.data.objects.new("Hero_3DHair_TopQuiff", top_curve)
        col.objects.link(top_obj)
        _parent_keep_world_to_bone(top_obj, rig, "head")

    # Layer 3: 4,800 Crisp Designer Beard Stubble Strands
    if beard_polys:
        beard_data = bpy.data.curves.new("Hero_3DBeardStubble", type="CURVE")
        beard_data.dimensions = "3D"
        beard_data.bevel_depth = 0.00032
        beard_data.bevel_resolution = 0
        beard_data.resolution_u = 1
        beard_data.materials.append(fade_mat)
        weights_b = [x[3] for x in beard_polys]
        for _cw, nw, _lc, _ar, pv in rng.choices(beard_polys, weights=weights_b, k=4800):
            root = _sample_poly(pv) - nw * 0.0002
            b_len = rng.uniform(0.0020, 0.0033)
            d_b = (nw * 0.36 + from_head_dir(Vector((rng.uniform(-0.14, 0.14), -0.12, -0.90))) * 0.64).normalized()
            sp = beard_data.splines.new("POLY")
            sp.points.add(1)
            sp.points[0].co = (root.x, root.y, root.z, 1.0)
            sp.points[0].radius = 1.0
            tip = root + d_b * b_len
            sp.points[1].co = (tip.x, tip.y, tip.z, 1.0)
            sp.points[1].radius = 0.25
        beard_obj = bpy.data.objects.new("Hero_3DBeardStubble", beard_data)
        col.objects.link(beard_obj)
        _parent_keep_world_to_bone(beard_obj, rig, "head")


# ── AAA Multi-Scale Ripstop / Cordura Fabric Shader Builder ──
def _make_ripstop_fabric_mat(
    name: str,
    base_rgb: tuple[float, float, float],
    dark_rgb: tuple[float, float, float],
    roughness: float = 0.86,
    sheen: float = 0.38,
    grid_scale: float = 160.0,
    fold_strength: float = 0.26,
    weave_strength: float = 0.22,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # 1. Crosshatch Ripstop/Cordura weave (X + Z bands)
    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.inputs["Scale"].default_value = grid_scale
    wave_x.inputs["Distortion"].default_value = 0.6

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = grid_scale
    wave_z.inputs["Distortion"].default_value = 0.6

    weave_mix = nt.nodes.new("ShaderNodeMath")
    weave_mix.operation = "MULTIPLY"

    # 2. Macro cloth wrinkle / tactical fabric grain
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 14.0
    noise_macro.inputs["Detail"].default_value = 6.0
    noise_macro.inputs["Roughness"].default_value = 0.65

    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 480.0
    noise_micro.inputs["Detail"].default_value = 8.0

    # Color variation + Ambient Occlusion cavity depth (kills flat plastic look!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.14

    col_var = nt.nodes.new("ShaderNodeMix")
    col_var.data_type = "RGBA"
    col_var.inputs[6].default_value = (*dark_rgb, 1.0)
    col_var.inputs[7].default_value = (*base_rgb, 1.0)

    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.62

    # Roughness variation across folds & weave
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.75
    rough_map.inputs["To Min"].default_value = max(0.55, roughness - 0.12)
    rough_map.inputs["To Max"].default_value = min(0.98, roughness + 0.08)

    # Stacked Bump: fine weave -> macro fabric folds
    bump_weave = nt.nodes.new("ShaderNodeBump")
    bump_weave.inputs["Strength"].default_value = weave_strength
    bump_weave.inputs["Distance"].default_value = 0.0009

    bump_fold = nt.nodes.new("ShaderNodeBump")
    bump_fold.inputs["Strength"].default_value = fold_strength
    bump_fold.inputs["Distance"].default_value = 0.0045

    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_micro.inputs["Vector"])

    nt.links.new(wave_x.outputs["Fac"], weave_mix.inputs[0])
    nt.links.new(wave_z.outputs["Fac"], weave_mix.inputs[1])

    nt.links.new(noise_macro.outputs["Fac"], col_var.inputs[0])
    nt.links.new(col_var.outputs[2], col_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], col_ao.inputs[7])
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    nt.links.new(noise_micro.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(weave_mix.outputs["Value"], bump_weave.inputs["Height"])
    nt.links.new(noise_macro.outputs["Fac"], bump_fold.inputs["Height"])
    nt.links.new(bump_weave.outputs["Normal"], bump_fold.inputs["Normal"])
    nt.links.new(bump_fold.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ── AAA Contoured Ranger-Green 1000D Cordura Plate Carrier + High Combat Collar + Tactical Belt ──
def _build_tactical_gear_rigged(rig: bpy.types.Object, col: bpy.types.Collection) -> None:
    bpy.context.view_layer.update()
    pb_sp3 = rig.pose.bones["spine03"]
    pb_sp1 = rig.pose.bones.get("spine01") or rig.pose.bones["spine02"]
    pb_pelvis = rig.pose.bones.get("pelvis") or rig.pose.bones["spine05"]

    chest_w = rig.matrix_world @ pb_sp3.head
    neck_base_w = rig.matrix_world @ pb_sp1.tail
    waist_w = rig.matrix_world @ pb_pelvis.head

    # Materials: Ranger-Green Cordura + Darker Olive MOLLE Webbing + Matte Gunmetal + Subdued Velcro Patch + Bungee Cord
    cordura_mat = _make_ripstop_fabric_mat(
        "Mat_Cordura_RangerGreen",
        base_rgb=(0.048, 0.062, 0.036),
        dark_rgb=(0.024, 0.032, 0.018),
        roughness=0.84,
        sheen=0.34,
        grid_scale=210.0,
        fold_strength=0.14,
        weave_strength=0.30,
    )
    webbing_mat = _make_ripstop_fabric_mat(
        "Mat_MOLLE_Webbing",
        base_rgb=(0.028, 0.036, 0.022),
        dark_rgb=(0.016, 0.020, 0.012),
        roughness=0.78,
        sheen=0.25,
        grid_scale=320.0,
        fold_strength=0.06,
        weave_strength=0.34,
    )
    collar_mat = _make_ripstop_fabric_mat(
        "Mat_CombatCollar_Black",
        base_rgb=(0.007, 0.009, 0.012),
        dark_rgb=(0.003, 0.004, 0.006),
        roughness=0.88,
        sheen=0.10,
        grid_scale=72.0,
        fold_strength=0.22,
        weave_strength=0.28,
    )
    belt_mat = _make_ripstop_fabric_mat(
        "Mat_DutyBelt_Black",
        base_rgb=(0.010, 0.011, 0.014),
        dark_rgb=(0.005, 0.006, 0.008),
        roughness=0.74,
        sheen=0.10,
        grid_scale=120.0,
        fold_strength=0.05,
        weave_strength=0.32,
    )

    metal_mat = bpy.data.materials.new("Mat_TacticalGunmetal")
    mbsdf = metal_mat.node_tree.nodes["Principled BSDF"]
    mbsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.054, 1.0)
    mbsdf.inputs["Metallic"].default_value = 0.88
    mbsdf.inputs["Roughness"].default_value = 0.28

    cobra_mat = bpy.data.materials.new("Mat_CobraBuckleBrass")
    cbsdf = cobra_mat.node_tree.nodes["Principled BSDF"]
    cbsdf.inputs["Base Color"].default_value = (0.36, 0.28, 0.14, 1.0)
    cbsdf.inputs["Metallic"].default_value = 0.92
    cbsdf.inputs["Roughness"].default_value = 0.26

    patch_mat = bpy.data.materials.new("Mat_TacticalVelcroPatch")
    pbsdf = patch_mat.node_tree.nodes["Principled BSDF"]
    pbsdf.inputs["Base Color"].default_value = (0.014, 0.016, 0.018, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.90

    patch_stripe_mat = bpy.data.materials.new("Mat_TacticalPatchStripe")
    psbsdf = patch_stripe_mat.node_tree.nodes["Principled BSDF"]
    psbsdf.inputs["Base Color"].default_value = (0.18, 0.19, 0.16, 1.0)
    psbsdf.inputs["Roughness"].default_value = 0.80

    mag_mat = bpy.data.materials.new("Mat_PMAG_Polymer")
    mgbsdf = mag_mat.node_tree.nodes["Principled BSDF"]
    mgbsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.022, 1.0)
    mgbsdf.inputs["Roughness"].default_value = 0.42

    def _add_box(parent, name, loc, scale, rot_deg=(0.0, 0.0, 0.0), mat=cordura_mat, bevel=0.008, curve_y=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=3, use_grid_fill=True)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        if abs(curve_y) > 1e-5:
            # Wrap contour smoothly around chest/ribcage curvature!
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

    # ── A. High Tactical Zip Mock-Neck Collar (flared cleanly over shirt yoke -> ZERO bare neck gap!) ──
    collar_root = bpy.data.objects.new("Hero_CombatCollar", None)
    col.objects.link(collar_root)
    collar_root.location = neck_base_w + Vector((0.004, 0.0, -0.028))

    bm_col = bmesh.new()
    bmesh.ops.create_cone(bm_col, cap_ends=False, segments=32, radius1=0.128, radius2=0.072, depth=0.092)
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
    _add_box(collar_root, "CombatCollar_Zipper", (0.092, 0.0, -0.015), (0.012, 0.010, 0.098), rot_deg=(0.0, -24.0, 0.0), mat=metal_mat, bevel=0.002)
    _parent_keep_world_to_bone(collar_root, rig, "spine02")

    # ── A2. Crye G3 Right-Sleeve Bicep Tactical Pocket + Subdued Velcro Patch (parented to upperarm01.R!) ──
    pb_uar = rig.pose.bones.get("upperarm01.R")
    if pb_uar is not None:
        arm_mid_w = rig.matrix_world @ (pb_uar.head.lerp(pb_uar.tail, 0.42))
        sleeve_root = bpy.data.objects.new("Hero_SleevePocket_R", None)
        col.objects.link(sleeve_root)
        sleeve_root.location = arm_mid_w + Vector((0.0, -0.056, 0.0))
        _add_box(sleeve_root, "SleevePocket_R_Base", (0.0, 0.0, 0.0), (0.088, 0.018, 0.118), mat=cordura_mat, bevel=0.005)
        _add_box(sleeve_root, "SleevePocket_R_Velcro", (0.0, -0.010, 0.012), (0.068, 0.006, 0.052), mat=patch_mat, bevel=0.002)
        for si, sz in enumerate((-0.010, 0.0, 0.010)):
            _add_box(sleeve_root, f"SleevePocket_R_Stripe_{si}", (0.0, -0.013, 0.012 + sz), (0.052, 0.003, 0.004), mat=patch_stripe_mat, bevel=0.001)
        _parent_keep_world_to_bone(sleeve_root, rig, "upperarm01.R")

    # ── B. Contoured Crye JPC Ranger-Green Plate Carrier (parented to spine03) ──
    root = bpy.data.objects.new("Hero_PlateCarrierVest", None)
    col.objects.link(root)
    root.location = chest_w + Vector((0.022, 0.0, 0.060))

    # Ribcage-curved front ballistic plate (tapered chamfered SAPI look!)
    _add_box(root, "Vest_FrontPlate", (0.140, 0.0, 0.028), (0.040, 0.275, 0.340), rot_deg=(0.0, -6.0, 0.0), mat=cordura_mat, bevel=0.012, curve_y=1.15)
    # Upper velcro admin panel + subdued embroidered tactical flag patch!
    _add_box(root, "Vest_AdminPanel", (0.162, 0.0, 0.125), (0.014, 0.205, 0.082), rot_deg=(0.0, -6.0, 0.0), mat=webbing_mat, bevel=0.004, curve_y=1.10)
    _add_box(root, "Vest_PatchBase", (0.171, 0.0, 0.128), (0.006, 0.092, 0.052), rot_deg=(0.0, -6.0, 0.0), mat=patch_mat, bevel=0.002)
    for si, sz in enumerate((-0.015, -0.005, 0.005, 0.015)):
        _add_box(root, f"Vest_PatchStripe_{si}", (0.174, 0.0, 0.128 + sz), (0.003, 0.080, 0.0045), rot_deg=(0.0, -6.0, 0.0), mat=patch_stripe_mat, bevel=0.001)

    # 5 Crisp Horizontal MOLLE PALS Webbing Rows across chest!
    for mi, mz in enumerate((-0.11, -0.065, -0.020, 0.025, 0.070)):
        _add_box(root, f"Vest_MOLLE_{mi}", (0.160, 0.0, mz), (0.010, 0.258, 0.020), rot_deg=(0.0, -6.0, 0.0), mat=webbing_mat, bevel=0.002, curve_y=1.12)

    # Back ballistic plate (snug to back!)
    _add_box(root, "Vest_BackPlate", (-0.114, 0.0, 0.035), (0.036, 0.255, 0.335), rot_deg=(0.0, 4.0, 0.0), mat=cordura_mat, bevel=0.012, curve_y=-0.90)

    # Skeletonized 3-Band Tactical Cummerbund Sides (hug torso tightly!)
    for side_s, sy in (("L", +0.146), ("R", -0.146)):
        for bi, bz in enumerate((-0.095, -0.055, -0.015)):
            _add_box(root, f"Vest_CummBand_{side_s}_{bi}", (0.016, sy, bz), (0.215, 0.018, 0.026), mat=webbing_mat, bevel=0.003)

    # Padded Shoulder Straps + Quick-Release Metal Buckles
    for side_s, sy in (("L", +0.110), ("R", -0.110)):
        _add_box(root, f"Vest_Strap_{side_s}", (0.012, sy, 0.212), (0.225, 0.066, 0.026), rot_deg=(0.0, 4.0, 0.0), mat=cordura_mat, bevel=0.007)
        _add_box(root, f"Vest_StrapPad_{side_s}", (0.045, sy, 0.218), (0.130, 0.074, 0.014), rot_deg=(0.0, 4.0, 0.0), mat=webbing_mat, bevel=0.004)
        _add_box(root, f"Vest_ShoulderBuckle_{side_s}", (0.115, sy, 0.188), (0.018, 0.044, 0.036), rot_deg=(0.0, -24.0, 0.0), mat=metal_mat, bevel=0.003)

    # 3 Contoured Front Mag Pouches + MOLLE straps + PMAG Polymer Tips Peeking Out + Bungee Pull-Tabs!
    for i, py in enumerate((-0.084, 0.0, 0.084)):
        x_curve = 0.172 - 1.15 * (py * py)
        _add_box(root, f"Vest_MagPouch_{i}", (x_curve, py, -0.052), (0.044, 0.070, 0.138), rot_deg=(0.0, -6.0, 0.0), mat=cordura_mat, bevel=0.008)
        _add_box(root, f"Vest_MagStrapA_{i}", (x_curve + 0.022, py, -0.028), (0.008, 0.068, 0.020), rot_deg=(0.0, -6.0, 0.0), mat=webbing_mat, bevel=0.002)
        _add_box(root, f"Vest_MagStrapB_{i}", (x_curve + 0.022, py, -0.078), (0.008, 0.068, 0.020), rot_deg=(0.0, -6.0, 0.0), mat=webbing_mat, bevel=0.002)
        _add_box(root, f"Vest_PMAG_{i}", (x_curve - 0.002, py, 0.022), (0.026, 0.054, 0.044), rot_deg=(0.0, -6.0, 0.0), mat=mag_mat, bevel=0.004)
        _add_box(root, f"Vest_BungeeTab_{i}", (x_curve + 0.012, py, 0.045), (0.012, 0.028, 0.014), rot_deg=(0.0, -6.0, 0.0), mat=metal_mat, bevel=0.002)

    # Tactical Comms Radio + PTT Switch + Whip Antenna on Left Chest
    _add_box(root, "Vest_Radio", (0.148, +0.146, 0.012), (0.042, 0.050, 0.125), rot_deg=(0.0, -6.0, 14.0), mat=mag_mat, bevel=0.006)
    _add_box(root, "Vest_RadioPTT", (0.168, +0.105, 0.145), (0.022, 0.036, 0.048), rot_deg=(0.0, -6.0, 0.0), mat=mag_mat, bevel=0.004)
    _add_box(root, "Vest_RadioAntenna", (0.145, +0.156, 0.155), (0.007, 0.007, 0.185), mat=metal_mat, bevel=0.002)

    _parent_keep_world_to_bone(root, rig, "spine03")

    # ── C. Tactical Duty Belt + Metallic Cobra Quick-Release Buckle (parented to pelvis) ──
    belt_root = bpy.data.objects.new("Hero_DutyBelt", None)
    col.objects.link(belt_root)
    belt_root.location = waist_w + Vector((0.010, 0.0, 0.045))

    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=False, segments=32, radius1=0.175, radius2=0.175, depth=0.048)
    for v in bm_b.verts:
        v.co.x *= 0.78  # Elliptical human waist contour (narrower front-to-back than side-to-side!)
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
    # Right-hip tactical belt pouch
    _add_box(belt_root, "DutyBelt_SidePouch", (0.035, -0.180, -0.025), (0.085, 0.042, 0.115), mat=cordura_mat, bevel=0.008)
    _parent_keep_world_to_bone(belt_root, rig, pb_pelvis.name)


# ── Analytical 2-Bone Arm IK & Tactical Finger Helpers ──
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


def _apply_tactical_fingers(rig, hand: str, curl: float, index_curl: float, thumb_curl: float = 0.55, frame: int | None = None) -> None:
    hand_l = "left" if hand.lower().startswith("l") else "right"
    side_u = "L" if hand_l == "left" else "R"
    mc.apply_hand_gesture(rig, hand_l, "relaxed", frame=frame)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)
    for d_slot, f_idx in enumerate(digit_indices):
        c_here = _clamp(index_curl if d_slot == 0 else curl, 0.0, 1.0)
        base_deg = _lerp(10.0, 82.0, c_here) + (0.0 if d_slot == 0 else d_slot * 1.5)
        for seg, mult in ((1, 0.88), (2, 1.06), (3, 0.70)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    thm_deg = _lerp(6.0, 42.0, _clamp(thumb_curl, 0.0, 1.0))
    if has_f5:
        for seg, mult in ((1, 0.35), (2, 0.75), (3, 0.65)):
            bname = f"finger1-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)


def _make_glock_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_Glock19_Gen5")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.028, 0.032, 0.038, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.82
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18
        bsdf.inputs["Coat Roughness"].default_value = 0.10

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 340.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_area_light(name: str, col, loc, target, energy: float, size: float, size_y: float | None = None,
                    rgb=(1.0, 1.0, 1.0), spread_deg: float = 95.0, diff_fac: float = 1.0, spec_fac: float = 1.0):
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
    glock_glb: str,
    out_dir: str,
    device: str = "GPU",
    samples: int = 20,
    res_x: int = 720,
    res_y: int = 1280,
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
    scene.cycles.adaptive_threshold = 0.025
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
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.42

    # @zackdfilms Matte Teal Studio Backdrop (#227e92) + Soft Neutral Studio IBL
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    w_out = wn.new("ShaderNodeOutputWorld")
    w_mix = wn.new("ShaderNodeMixShader")
    w_lp = wn.new("ShaderNodeLightPath")
    w_bg_cam = wn.new("ShaderNodeBackground")
    w_bg_cam.inputs["Color"].default_value = (0.020, 0.240, 0.330, 1.0)
    w_bg_cam.inputs["Strength"].default_value = 1.0
    w_bg_ibl = wn.new("ShaderNodeBackground")
    w_bg_ibl.inputs["Color"].default_value = (0.76, 0.82, 0.88, 1.0)
    w_bg_ibl.inputs["Strength"].default_value = 0.14
    wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
    wl.new(w_bg_ibl.outputs["Background"], w_mix.inputs[1])
    wl.new(w_bg_cam.outputs["Background"], w_mix.inputs[2])
    wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

    col = scene.collection

    # Studio floor
    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    fbsdf = fmat.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (0.014, 0.058, 0.082, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.42
    floor.data.materials.append(fmat)

    # ── 1. Create Rigged MPFB2 Hero Tactical Character Facing +X (yaw_deg = 90.0!) ──
    cfg = {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.76,
        "weight": 0.46,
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
        name="Hero_Shooter",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=90.0,
        cfg=cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

    # Hide the old grey slick-back hair cap completely -> replaced by 20,000 real 3D Principled Hair strands!
    if equipped.get("Hair") is not None:
        equipped["Hair"].hide_render = True
        equipped["Hair"].hide_viewport = True

    # Upgrade Skin, Eyes & Eyebrows
    warm_grade_mpfb_skin(body, gamma=1.24, saturation=1.18, value=0.58)
    _apply_attribute_photoreal_eyes(equipped.get("Eyes"), iris_rgb=(0.07, 0.21, 0.30), inner_rgb=(0.30, 0.18, 0.06))
    _darken_eyebrows(equipped.get("Eyebrows"))

    # AAA 3-Tone Ripstop Tactical Wardrobe:
    #   - Matte Charcoal-Black Ripstop Combat Shirt (with multi-scale folds + AO depth)
    #   - Coyote-Tan Ripstop Tactical Cargo Pants (creates Hollywood contrast vs dark shirt & Ranger-Green vest!)
    #   - Matte Black Leather Combat Boots
    shirt_mat = _make_ripstop_fabric_mat(
        "Mat_CombatShirt_Charcoal",
        base_rgb=(0.008, 0.010, 0.013),
        dark_rgb=(0.003, 0.004, 0.006),
        roughness=0.90,
        sheen=0.10,
        grid_scale=68.0,
        fold_strength=0.38,
        weave_strength=0.32,
    )
    pants_mat = _make_ripstop_fabric_mat(
        "Mat_TacticalPants_CoyoteTan",
        base_rgb=(0.078, 0.062, 0.042),
        dark_rgb=(0.036, 0.028, 0.018),
        roughness=0.88,
        sheen=0.14,
        grid_scale=64.0,
        fold_strength=0.40,
        weave_strength=0.32,
    )
    boots_mat = _make_ripstop_fabric_mat(
        "Mat_CombatBoots_Leather",
        base_rgb=(0.014, 0.015, 0.018),
        dark_rgb=(0.006, 0.007, 0.009),
        roughness=0.46,
        sheen=0.06,
        grid_scale=120.0,
        fold_strength=0.12,
        weave_strength=0.14,
    )
    for k, m in (("Shirt", shirt_mat), ("Pants", pants_mat), ("Shoes", boots_mat)):
        if equipped.get(k) is not None and equipped[k].data is not None:
            equipped[k].data.materials.clear()
            equipped[k].data.materials.append(m)

    # Measure rest-pose eye landmarks BEFORE animating so 3D hair & tactical gear lock cleanly in rest pose!
    mc.apply_natural_stance(rig, frame=1)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    eye_obj = equipped.get("Eyes")
    eye_verts_w = [eye_obj.matrix_world @ v.co for v in eye_obj.data.vertices]
    l_eye_w = max((p for p in eye_verts_w if p.y > 0.0), key=lambda p: p.x)
    r_eye_w = max((p for p in eye_verts_w if p.y < 0.0), key=lambda p: p.x)
    eye_mid = (l_eye_w + r_eye_w) * 0.5
    print(f"[Hero] eye_mid={tuple(round(v, 3) for v in eye_mid)}", flush=True)

    _build_rigged_3d_hair_and_stubble(rig, body, l_eye_w, r_eye_w, col)
    _build_tactical_gear_rigged(rig, col)

    # ── 2. Import AI-3D Glock 19 Gen 5 Seated Deep Into the Palm Web / Beavertail Tang! ──
    gun_pivot = bpy.data.objects.new("Glock19_GripPivot", None)
    col.objects.link(gun_pivot)

    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glock_glb))
    glock_objs = [o for o in bpy.data.objects if o not in before_objs]
    glock_mat = _make_glock_material()
    glock_scale = 0.112
    for o in glock_objs:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(glock_mat)
        if o.parent is None:
            o.parent = gun_pivot
            # Seat Glock grip deep inside the hands so palm web locks high into beavertail & slide sits right over knuckles!
            o.scale = (glock_scale, glock_scale, glock_scale)
            o.location = (0.40 * glock_scale, 0.0, 0.03 * glock_scale)

    muzzle_local = Vector((1.42 * glock_scale, 0.0, 0.47 * glock_scale))
    eject_local = Vector((0.32 * glock_scale, -0.20 * glock_scale, 0.55 * glock_scale))

    flash_root = bpy.data.objects.new("MuzzleFlash_Root", None)
    col.objects.link(flash_root)
    flash_root.parent = gun_pivot
    flash_root.location = muzzle_local

    flash_mat = bpy.data.materials.new("Mat_MuzzleFlash")
    fnt = flash_mat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    fmix = fnt.nodes.new("ShaderNodeMixShader")
    ftrans = fnt.nodes.new("ShaderNodeBsdfTransparent")
    fem = fnt.nodes.new("ShaderNodeEmission")
    fem.inputs["Color"].default_value = (1.0, 0.36, 0.04, 1.0)
    fem.inputs["Strength"].default_value = 28.0
    flw = fnt.nodes.new("ShaderNodeLayerWeight")
    flw.inputs["Blend"].default_value = 0.45
    fnt.links.new(flw.outputs["Facing"], fmix.inputs["Fac"])
    fnt.links.new(fem.outputs["Emission"], fmix.inputs[1])
    fnt.links.new(ftrans.outputs["BSDF"], fmix.inputs[2])
    fnt.links.new(fmix.outputs["Shader"], fout.inputs["Surface"])

    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.022, radius2=0.002, depth=0.145, location=(0.072, 0.0, 0.0), rotation=(0.0, math.radians(90.0), 0.0))
    f_jet = bpy.context.active_object
    f_jet.name = "MuzzleFlash_Jet"
    f_jet.parent = flash_root
    f_jet.visible_shadow = False
    f_jet.data.materials.append(flash_mat)

    for k_ang in (0.0, 45.0, 90.0, 135.0):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.012, radius2=0.001, depth=0.085, location=(0.018, 0.0, 0.0), rotation=(math.radians(k_ang), 0.0, 0.0))
        pet = bpy.context.active_object
        pet.name = f"MuzzleFlash_Petal_{int(k_ang)}"
        pet.parent = flash_root
        pet.visible_shadow = False
        pet.data.materials.append(flash_mat)

    flash_light_data = bpy.data.lights.new("MuzzleFlash_Light", type="POINT")
    flash_light_data.energy = 0.0
    flash_light_data.color = (1.0, 0.50, 0.14)
    flash_light_data.shadow_soft_size = 0.09
    flash_light = bpy.data.objects.new("MuzzleFlash_Light", flash_light_data)
    col.objects.link(flash_light)
    flash_light.parent = gun_pivot
    flash_light.location = muzzle_local + Vector((0.08, -0.04, 0.01))

    brass_mat = bpy.data.materials.new("Mat_BrassCasing")
    bbsdf = brass_mat.node_tree.nodes["Principled BSDF"]
    bbsdf.inputs["Base Color"].default_value = (0.95, 0.74, 0.28, 1.0)
    bbsdf.inputs["Metallic"].default_value = 1.0
    bbsdf.inputs["Roughness"].default_value = 0.15

    bullet_mat = bpy.data.materials.new("Mat_BulletTracer")
    blnt = bullet_mat.node_tree
    blnt.nodes.clear()
    blout = blnt.nodes.new("ShaderNodeOutputMaterial")
    blem = blnt.nodes.new("ShaderNodeEmission")
    blem.inputs["Color"].default_value = (1.0, 0.78, 0.32, 1.0)
    blem.inputs["Strength"].default_value = 26.0
    blnt.links.new(blem.outputs["Emission"], blout.inputs["Surface"])

    smoke_mat = bpy.data.materials.new("Mat_GunSmoke")
    snt = smoke_mat.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    smix = snt.nodes.new("ShaderNodeMixShader")
    strans = snt.nodes.new("ShaderNodeBsdfTransparent")
    sbsdf = snt.nodes.new("ShaderNodeBsdfPrincipled")
    sbsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.78, 1.0)
    sbsdf.inputs["Roughness"].default_value = 0.95
    smix.inputs["Fac"].default_value = 0.22
    snt.links.new(strans.outputs["BSDF"], smix.inputs[1])
    snt.links.new(sbsdf.outputs["BSDF"], smix.inputs[2])
    snt.links.new(smix.outputs["Shader"], sout.inputs["Surface"])

    casings, bullets, smokes = [], [], []
    for idx in range(len(SHOT_FRAMES)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0052, depth=0.020, location=(0, 0, -5))
        c = bpy.context.active_object
        c.name = f"BrassCasing_{idx}"
        c.data.materials.append(brass_mat)
        casings.append(c)

        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0040, depth=0.14, location=(0, 0, -5), rotation=(0.0, math.radians(90.0), 0.0))
        b = bpy.context.active_object
        b.name = f"BulletTracer_{idx}"
        b.visible_shadow = False
        b.data.materials.append(bullet_mat)
        bullets.append(b)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.042, location=(0, 0, -5))
        sm = bpy.context.active_object
        sm.name = f"MuzzleSmoke_{idx}"
        sm.visible_shadow = False
        sm.data.materials.append(smoke_mat)
        smokes.append(sm)

    # ── 3. Keyframe All 150 Frames: True Two-Hand Tactical Grip + Recoil + Live Firing Expressions! ──
    gx0 = eye_mid.x + 0.48
    gy0 = eye_mid.y - 0.015
    gz0 = eye_mid.z - 0.140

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
            if -8 <= dt <= 6:
                sq_in = _smoothstep(-8.0, -0.5, float(dt))
                sq_out = 1.0 - _smoothstep(1.0, 6.0, float(dt))
                trig_squeeze = max(trig_squeeze, sq_in * sq_out)
            if 0 <= dt <= 1:
                flash_on = True
            if 0 <= dt <= 16:
                imp = math.exp(-0.26 * dt) * math.sin(min(1.0, (dt + 0.6) / 2.2) * math.pi * 0.5)
                recoil += imp
            if 1 <= dt <= 20:
                recoil_lag += math.exp(-0.20 * (dt - 1)) * math.sin(min(1.0, dt / 3.2) * math.pi * 0.5)
            if 0 <= dt <= 4:
                fire_blink = max(fire_blink, math.sin(math.pi * _clamp((dt + 0.4) / 4.4, 0.0, 1.0)))
            if -2 <= dt <= 14:
                g_in = _smoothstep(-2.0, 0.5, float(dt))
                g_out = 1.0 - _smoothstep(3.0, 14.0, float(dt))
                grimace = max(grimace, g_in * g_out)

        recoil = _clamp(recoil, 0.0, 1.25)
        recoil_lag = _clamp(recoil_lag, 0.0, 1.25)

        breath = math.sin(t * 2.2)
        torso_rx = 4.2 - 3.0 * recoil_lag + 0.6 * breath
        torso_ry = -1.2 + 0.8 * recoil_lag
        torso_rz = -7.0

        _set_char_rot_cont(rig, "spine05", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine04", torso_rx * 0.25, torso_ry * 0.25, torso_rz * 0.30, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine03", torso_rx * 0.30, torso_ry * 0.30, torso_rz * 0.25, prev_quats, frame=f)
        _set_char_rot_cont(rig, "spine02", torso_rx * 0.20, torso_ry * 0.20, torso_rz * 0.15, prev_quats, frame=f)

        head_pitch = 3.2 - 3.6 * recoil_lag + 1.2 * grimace
        head_yaw = 5.5 - 1.5 * recoil_lag
        head_roll = 4.2 + 1.8 * grimace
        _set_char_rot_cont(rig, "neck01", -torso_rx * 0.30 + head_pitch * 0.45, head_roll * 0.40, -torso_rz * 0.35 + head_yaw * 0.45, prev_quats, frame=f)
        _set_char_rot_cont(rig, "head", -torso_rx * 0.20 + head_pitch * 0.55, head_roll * 0.60, -torso_rz * 0.25 + head_yaw * 0.55, prev_quats, frame=f)
        bpy.context.view_layer.update()

        pitch_deg = 17.5 * recoil
        pitch_rad = math.radians(pitch_deg)
        gun_pos = Vector((
            gx0 - 0.032 * recoil,
            gy0 + 0.004 * math.sin(t * 2.2),
            gz0 + 0.026 * recoil + 0.005 * breath,
        ))
        gun_pivot.location = gun_pos
        gun_pivot.rotation_euler = (0.0, -pitch_rad, 0.0)
        gun_pivot.keyframe_insert("location", frame=f)
        gun_pivot.keyframe_insert("rotation_euler", frame=f)

        # True Modern Thumbs-Forward Two-Handed Pistol Grip (hands seated HIGH into tang & wrapped tightly!)
        fire_fwd = Vector((math.cos(pitch_rad), 0.0, math.sin(pitch_rad))).normalized()
        r_palm = Vector((0.0, +0.98, -0.18)).normalized()
        l_palm = Vector((0.0, -0.98, -0.18)).normalized()
        r_pole = Vector((-0.26, -0.78, -0.56)).normalized()
        l_pole = Vector((-0.26, +0.78, -0.56)).normalized()

        # Right palm directly on backstrap/grip; Left support palm wraps cleanly OVER right knuckles!
        r_tgt = gun_pos + Vector((0.006, -0.011, +0.005))
        l_tgt = gun_pos + Vector((0.016, +0.015, -0.008))

        clav_ua = -76.0 - 11.0 * recoil_lag
        _pose_clavicle_arm_to_world_target(
            rig, "right",
            grip_target_w=(r_tgt.x, r_tgt.y, r_tgt.z),
            hand_fwd_w=(fire_fwd.x, fire_fwd.y, fire_fwd.z),
            hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
            pole_w=(r_pole.x, r_pole.y, r_pole.z),
            clav_ua_hint_deg=(clav_ua, -18.0, +16.0),
            prev_quats=prev_quats,
            palm_offset_m=0.009,
            frame=f,
        )
        _pose_clavicle_arm_to_world_target(
            rig, "left",
            grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
            hand_fwd_w=(fire_fwd.x, fire_fwd.y, fire_fwd.z),
            hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
            pole_w=(l_pole.x, l_pole.y, l_pole.z),
            clav_ua_hint_deg=(clav_ua, +18.0, -16.0),
            prev_quats=prev_quats,
            palm_offset_m=0.009,
            frame=f,
        )

        # Clean finger discipline: right index curled neatly inside trigger guard (0.58->0.88),
        # ALL 4 left fingers tightly curled over right knuckles (0.96 -> ZERO stray protruding finger!)
        idx_r = _lerp(0.58, 0.88, trig_squeeze)
        _apply_tactical_fingers(rig, "right", curl=0.98, index_curl=idx_r, thumb_curl=0.38, frame=f)
        _apply_tactical_fingers(rig, "left", curl=0.98, index_curl=0.96, thumb_curl=0.30, frame=f)

        # Live Expressive Firing Facial Acting!
        jaw_deg = 0.5 + 4.5 * grimace
        brow_lift = -0.36 - 0.16 * trig_squeeze - 0.34 * grimace
        smile_val = -0.10 - 0.38 * grimace
        mc.apply_facial_acting(
            rig,
            t=t,
            frame=f,
            jaw_open_deg=jaw_deg,
            brow_lift=brow_lift,
            smile=smile_val,
            blink_period=4.2,
            blink_phase=2.4,
            eye_yaw_deg=-2.5,
            eye_pitch_deg=-1.0,
            lip_narrow=0.14 * grimace,
        )

        squint = 0.34 + 0.18 * trig_squeeze + 0.44 * grimace
        upper_lid_deg = _clamp(-3.0 + squint * 10.5 + fire_blink * 26.0, -5.0, 28.5)
        lower_lid_deg = _clamp(-squint * 6.5 - fire_blink * 5.0, -11.0, 0.0)
        for side in ("L", "R"):
            mc.set_bone_char_rot(rig, f"orbicularis03.{side}", rx_deg=upper_lid_deg, frame=f)
            mc.set_bone_char_rot(rig, f"orbicularis04.{side}", rx_deg=lower_lid_deg, frame=f)
            if f"levator05.{side}" in rig.pose.bones:
                sgn = 1.0 if side == "L" else -1.0
                mc.set_bone_char_loc(rig, f"levator05.{side}", -sgn * 0.0008 * grimace, -0.0014 * grimace, 0.0028 * grimace, frame=f)

        flash_root.scale = (1.15, 1.05, 1.05) if flash_on else (0.0001, 0.0001, 0.0001)
        flash_root.rotation_euler = (math.radians((f * 37) % 180), 0.0, 0.0)
        flash_root.keyframe_insert("scale", frame=f)
        flash_root.keyframe_insert("rotation_euler", frame=f)

        flash_light_data.energy = 95.0 if flash_on else 0.0
        flash_light_data.keyframe_insert("energy", frame=f)

        bpy.context.view_layer.update()
        ej_w = gun_pivot.matrix_world @ eject_local
        mz_w = gun_pivot.matrix_world @ muzzle_local
        for idx, sf in enumerate(SHOT_FRAMES):
            dt = f - sf
            c, b, sm = casings[idx], bullets[idx], smokes[idx]
            if 0 <= dt <= 26:
                tau = dt / float(FPS)
                c.hide_render = False
                c.location = (ej_w.x - tau * 0.55, ej_w.y - tau * 1.15, ej_w.z + tau * 1.45 - 0.5 * 9.8 * tau * tau)
                c.rotation_euler = (tau * 26.0, tau * 18.0, tau * 14.0)
            else:
                c.hide_render = True
                c.location = (ej_w.x, ej_w.y, ej_w.z)
                c.rotation_euler = (0.0, 0.0, 0.0)
            c.keyframe_insert("hide_render", frame=f)
            c.keyframe_insert("location", frame=f)
            c.keyframe_insert("rotation_euler", frame=f)

            if 0 <= dt <= 3:
                b.hide_render = False
                b.location = (mz_w.x + 0.14 + dt * 0.72, mz_w.y, mz_w.z + dt * 0.02)
            else:
                b.hide_render = True
                b.location = (mz_w.x + 0.02, mz_w.y, mz_w.z)
            b.keyframe_insert("hide_render", frame=f)
            b.keyframe_insert("location", frame=f)

            if 1 <= dt <= 22:
                tau = (dt - 1) / float(FPS)
                sm.hide_render = False
                sm.location = (mz_w.x + 0.12 + tau * 0.55, mz_w.y - tau * 0.08, mz_w.z + tau * 0.42)
                sc = 0.50 + tau * 2.2
                sm.scale = (sc, sc, sc)
            else:
                sm.hide_render = True
                sm.location = (mz_w.x + 0.08, mz_w.y, mz_w.z)
                sm.scale = (0.35, 0.35, 0.35)
            sm.keyframe_insert("hide_render", frame=f)
            sm.keyframe_insert("location", frame=f)
            sm.keyframe_insert("scale", frame=f)

    # ── 4. Calibrated Cinematic Studio Lighting ──
    chest_pt = eye_mid + Vector((0.12, 0.0, -0.22))
    _add_area_light("Key_Rembrandt", col, (1.45, -1.55, eye_mid.z + 0.55), eye_mid + Vector((0.15, 0.0, -0.05)),
                    energy=17.5, size=1.10, size_y=1.35, rgb=(1.0, 0.90, 0.78), spread_deg=92.0)
    _add_area_light("Fill_Cool", col, (1.10, +1.65, eye_mid.z + 0.10), chest_pt,
                    energy=5.2, size=1.60, rgb=(0.74, 0.89, 1.0), spread_deg=110.0)
    _add_area_light("Rim_BackCool", col, (-1.15, +0.95, eye_mid.z + 0.52), eye_mid,
                    energy=14.0, size=0.80, size_y=1.20, rgb=(0.78, 0.93, 1.0), spread_deg=85.0)
    _add_area_light("Gun_RimAccent", col, (0.85, +0.95, eye_mid.z + 0.35), Vector((gx0 + 0.10, gy0, gz0)),
                    energy=13.0, size=0.55, rgb=(0.86, 0.94, 1.0), spread_deg=75.0)
    _add_area_light("Eye_Catchlight", col, (1.15, -0.65, eye_mid.z + 0.18), eye_mid,
                    energy=10.0, size=0.24, rgb=(1.0, 0.98, 0.95), spread_deg=60.0,
                    diff_fac=0.0, spec_fac=2.40)

    # ── 5. Hero Front-3/4 Tactical Camera ──
    cam_data = bpy.data.cameras.new("Hero_Cam")
    cam_data.lens = 45.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.5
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
                rec += math.exp(-0.32 * dt)
        shake_x = math.sin(f * 3.1) * rec * 0.012
        shake_z = math.cos(f * 2.7) * rec * 0.016

        cam_loc = Vector((
            1.64 - 0.14 * p + shake_x,
            -1.52 + 0.14 * p,
            eye_mid.z - 0.06 + 0.03 * p + shake_z,
        ))
        cam_tgt = Vector((
            0.42 + 0.03 * p,
            -0.02,
            eye_mid.z - 0.16 + 0.02 * p,
        ))
        cam.location = cam_loc
        cam.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.dof.focus_distance = (eye_mid.lerp(Vector((gx0, gy0, gz0)), 0.45) - cam_loc).length
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    print(f"[Scene V2] Built AAA rigged hero + Glock 19 firing animation in {time.time() - t0:.1f}s!", flush=True)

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
        print("RENDER_5S_RIGGED_V2_COMPLETE", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--glock-glb", default="/mnt/studio_cache/ai_models/glock19_gen5.glb")
    ap.add_argument("--out-dir", default="/tmp/frames")
    ap.add_argument("--device", default="GPU")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--res-x", type=int, default=720)
    ap.add_argument("--res-y", type=int, default=1280)
    ap.add_argument("--frames", default="")
    args = ap.parse_args(argv)

    frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()] if args.frames else None
    build_and_render(
        glock_glb=args.glock_glb,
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
