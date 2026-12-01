"""
characters.py — V16 Photoreal 4K MakeHuman MPFB2 Characters & Living Acting Choreography
for `bulletproof-jacket-truth`: "How a Bulletproof Jacket Actually Works (The Controversial Truth)" (60 fps, 1800 frames).

Builds, dresses, shades, equips, and animates BOTH distinct 4K MPFB2 human actors on Stage 1 (`STAGE_LAB`):
  1. `Ballistic_Shooter` at `C.SHOOTER_POS = (-1.35, 0.00, 0.00)`, `yaw_deg = +90.0` (MPFB2 `-Y` rest facing -> `+X`
     straight toward Officer!):
       - Mature athletic range technician in closed-neck charcoal-slate tactical top (`mindfront_lusekofta.mhclo`),
         dark khaki-grey tactical trousers (`mindfront_male_trousers_2.mhclo`), matte black patrol boots
         (`toigo_ankle_boots_male.mhclo`), and matching ribbed wrist cuffs (NEVER `elvs_male_boho_top1.mhclo`!).
       - AgX warm-graded 4K skin (`warm_grade_mpfb_skin`), photoreal catchlit eyes (`visible_shadow = False`,
         independent `EnhancedEye` node group, warm ivory sclera, front-facing Fresnel Glossy cornea), matte
         non-plastic short dark hair, sculpted matte-black hearing-protection earmuffs, and wraparound clear
         ballistic range glasses (`mats["ballistic_glass"]` + Shadow-Ray bypass, zero eye occlusion).
       - Zero A-pose two-hand firing stance (`Beats 1 & 6`): clavicle-coupled arms (`mc.apply_arm_with_clavicle`)
         wrapping cleanly onto `C.GUN_GRIP_WORLD` (+0.018m `+X` alignment placing right index finger cleanly ON
         the Glock Safe-Action trigger blade!) with dynamic trigger squeeze (`f=46..58`), synchronized upward
         recoil kick matching `C.glock_recoil_offset_at(f)` (`f=58..94`), focus squint, and safe low-ready in Beat 6.
  2. `Armored_Officer` at `C.OFFICER_POS = (+1.10, 0.00, 0.00)`, `yaw_deg = -80.0` (faces `-X` tilted `10°` toward
     `-Y` camera for expressive front-3/4 face & eyes!):
       - Rugged Special-Ops / SWAT tactical operator (`age=0.52, muscle=0.78`, chiseled jawline/shoulders), rich
         tanned/warm AgX skin (`warm_grade_mpfb_skin(body, gamma=1.28, saturation=1.24, value=0.74)`), deep matte
         SWAT obsidian-charcoal tactical shirt `(0.014, 0.017, 0.022)`, dark slate-olive cargo trousers
         `(0.022, 0.026, 0.024)`, matte black patrol boots, and tightened torso shrink (`-0.024m` body + `-0.018m`
         shirt torso `DISPLACE` before `ARMATURE`) for ZERO vest clipping!
       - Matte-black high-cut tactical FAST ballistic helmet (`Officer_TacHelmet`, front brow rim strictly ABOVE
         eyebrows, NVG shroud + side ARC rails, crown strictly `Z <= 1.825m < 1.83m` -> `NDC Y <= 0.84`),
         helmet-mounted Peltor Comtac comms ear-pro + mouth-corner boom mic (`strictly below eye level!`),
         rigged rugged dark boxed tactical beard/stubble (`Officer_TacBeard`), thicker dark 3D eyebrow hair cards,
         `0.8mm` wet tear meniscus, and matte-black tactical combat gloves + molded knuckle armor (`Officer_TacGloveArmor`).
       - Living micro-acting & unobstructed kinetic recoil (`step=5` + dense `1-2f` windows `f=54..72`, `f=194..232`):
         * Beat 1A-1B (`f=1..197`): Confident braced tactical ready stance (elbows bent downward beside ribs, hands
           low at waist/lower-rib height `Z ~ 1.12..1.15m`, 100% clear of chest vest & face!), eye saccades darting
           toward Glock muzzle `5 frames` ahead of head brace (`f=52..58`).
         * Beat 1C Impact (`f=198..300`): Root X driven strictly by `C.OFFICER_POS[0] + C.officer_recoil_x_at(f)`
           (`0.065m` back-step/torso snap in exact lockstep with fitted tactical vest), realistic low-outward balance
           stagger (hands strictly `< 1.24m`, NEVER blocking smoking chest hit or gasping face!), quick shock blink
           (`f=199..205`) snapping wide open, stunned gasp (`jaw = 11.5° <= 14.0°`).
         * Beat 6 Survivor Showcase (`f=1531..1800`): Confident rugged tactical operator presenting the cracked dark
           ceramic plate at `C.OFFICER_PLATE_HOLD_WORLD` while glancing powerfully at the camera!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parents[2]
_ROOT_SRC = _REPO_ROOT / "src"
for _p in (str(_SCRIPT_DIR), str(_ROOT_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import jacket_contract as C  # noqa: E402
from jacket_materials import warm_grade_mpfb_skin  # noqa: E402
import mpfb_characters as mc  # noqa: E402


# ── Pure-Python Interpolation Helpers (wrapping `jacket_contract.py` 1-arg curves) ──
def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smooth_range(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-9:
        return 1.0 if x >= edge1 else 0.0
    return C.smoothstep((x - edge0) / (edge1 - edge0))


def _smoother_range(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-9:
        return 1.0 if x >= edge1 else 0.0
    return C.smootherstep((x - edge0) / (edge1 - edge0))


# ── Collection, Mesh & Parenting Helpers (Blender 5.3 Safe!) ──
def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    if obj.name not in col.objects:
        col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)


def _make_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    # Blender 5.3 Rule: ALWAYS append materials BEFORE bm.to_mesh(mesh)!
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _parent_to_bone_preserve_world(obj: bpy.types.Object, rig: bpy.types.Object, bone_name: str) -> None:
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone_name]
    tail_off = 0.0 if pb.bone.use_relative_parent else pb.length
    bone_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, tail_off, 0.0))
    orig_world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = bone_world.inverted()
    obj.matrix_world = orig_world
    bpy.context.view_layer.update()


def _unlock_bones_edit_mode(rig: bpy.types.Object, bone_names: tuple[str, ...]) -> None:
    """Safely disable `use_connect` strictly in EDIT mode (`edit_bones`) for selected bones."""
    targets = [b for b in bone_names if b in rig.data.bones and rig.data.bones[b].use_connect]
    if not targets:
        return
    prev_active = bpy.context.view_layer.objects.active
    if prev_active is not None and prev_active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bname in targets:
        eb = rig.data.edit_bones.get(bname)
        if eb is not None:
            eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    if prev_active is not None and prev_active.name in bpy.context.view_layer.objects:
        bpy.context.view_layer.objects.active = prev_active


def _disable_shadow_and_caustics(obj: bpy.types.Object | None) -> None:
    if obj is None:
        return
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    if hasattr(obj, "is_caustics_caster"):
        try:
            obj.is_caustics_caster = False
        except Exception:
            pass
    cyc = getattr(obj, "cycles", None)
    if cyc is not None and hasattr(cyc, "cast_shadow"):
        try:
            cyc.cast_shadow = False
        except Exception:
            pass


# ── Self-Contained Blender 5.3 Safe Accessory Material Builders ──
def _make_textured_solid_mat(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    roughness: float = 0.44,
    metallic: float = 0.0,
    coat: float = 0.0,
    sheen: float = 0.0,
    noise_scale: float = 420.0,
    bump_strength: float = 0.14,
    bump_dist: float = 0.0006,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Blender 5.3 safe RGBA Mix sockets: inputs[6], inputs[7], outputs[2]
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(noise.outputs["Fac"], mix_c.inputs[0])
    mix_c.inputs[6].default_value = (*rgb_a, 1.0)
    mix_c.inputs[7].default_value = (*rgb_b, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_shadow_bypass_polycarbonate_mat(name: str = "Mat_Char_BallisticGlassFallback") -> bpy.types.Material:
    """Fallback crystal-clear polycarbonate range glasses lens with Shadow-Ray bypass (zero eye darkening!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.985, 0.992, 1.0, 1.0)

    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.025

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14

    lens_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], lens_mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], lens_mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], lens_mix.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs["Fac"])
    nt.links.new(lens_mix.outputs["Shader"], sh_mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], sh_mix.inputs[2])

    nt.links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_tear_meniscus_mat(name: str = "Mat_Officer_TearMeniscus") -> bpy.types.Material:
    """
    V16 `0.8mm` glossy lower-lid wet tear-line meniscus (`IOR = 1.333`, `Roughness = 0.02`)
    with Shadow-Ray bypass so it catches crisp studio/LED specular glints with zero sclera shadow!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.96
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.012
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.333

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], sh_mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], sh_mix.inputs[2])

    nt.links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


# ── Per-Actor Material Isolation, Eyes, Matte Hair & Tactical Garment Polish ──
def _make_body_materials_unique(body_obj: bpy.types.Object) -> None:
    """Copy shared skin materials & nested ShaderNodeGroups before `warm_grade_mpfb_skin` so actors stay independent."""
    visited: set[int] = set()

    def _copy_groups(nt: bpy.types.NodeTree) -> None:
        ptr = nt.as_pointer()
        if ptr in visited:
            return
        visited.add(ptr)
        for n in nt.nodes:
            if n.type == "GROUP" and n.node_tree is not None:
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                _copy_groups(n.node_tree)

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _copy_groups(mat.node_tree)


def _ensure_v16_cornea_patch(grp_nt: bpy.types.NodeTree) -> None:
    """
    Guarantee V16 photoreal cornea shader inside an independent `EnhancedEye` node group:
      - Shadow-floor emission `0.025` gated by `InnerOuterLayerColorSwitch` (pupil stays `0.0` black)
      - Outer cornea: Camera-ray front-facing `LayerWeight(Fresnel, Blend=0.34)` mixing
        `Transparent BSDF` + `Glossy BSDF(Roughness=0.014)` (`Backfacing`/non-camera -> `Transparent BSDF`).
    """
    inner_bsdf = grp_nt.nodes.get("Principled BSDF")
    color_sw = grp_nt.nodes.get("InnerOuterLayerColorSwitch")
    if inner_bsdf is not None and "Emission Strength" in inner_bsdf.inputs:
        if color_sw is not None and "Emission Color" in inner_bsdf.inputs:
            if not inner_bsdf.inputs["Emission Color"].is_linked:
                grp_nt.links.new(color_sw.outputs["Color"], inner_bsdf.inputs["Emission Color"])
        inner_bsdf.inputs["Emission Strength"].default_value = 0.025

    has_glossy = False
    for n in grp_nt.nodes:
        if n.type == "BSDF_GLOSSY":
            n.inputs["Roughness"].default_value = 0.014
            has_glossy = True
        elif n.type == "LAYER_WEIGHT":
            n.inputs["Blend"].default_value = 0.34
    if has_glossy:
        return

    eye_info = grp_nt.nodes.get("EyeCoordinateInfo")
    grp_out = grp_nt.nodes.get("Group Output")
    if eye_info is None or inner_bsdf is None or grp_out is None:
        return

    tr_bsdf = grp_nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_bsdf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gl_bsdf = grp_nt.nodes.new("ShaderNodeBsdfGlossy")
    gl_bsdf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gl_bsdf.inputs["Roughness"].default_value = 0.014

    lw = grp_nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    lp = grp_nt.nodes.new("ShaderNodeLightPath")
    geom = grp_nt.nodes.new("ShaderNodeNewGeometry")

    front_inv = grp_nt.nodes.new("ShaderNodeMath")
    front_inv.operation = "SUBTRACT"
    front_inv.inputs[0].default_value = 1.0
    front_inv.use_clamp = True

    cam_front = grp_nt.nodes.new("ShaderNodeMath")
    cam_front.operation = "MULTIPLY"
    cam_front.use_clamp = True

    cornea_fac = grp_nt.nodes.new("ShaderNodeMath")
    cornea_fac.operation = "MULTIPLY"
    cornea_fac.use_clamp = True

    outer_mix = grp_nt.nodes.new("ShaderNodeMixShader")
    layer_mix = grp_nt.nodes.new("ShaderNodeMixShader")

    grp_nt.links.new(geom.outputs["Backfacing"], front_inv.inputs[1])
    grp_nt.links.new(lp.outputs["Is Camera Ray"], cam_front.inputs[0])
    grp_nt.links.new(front_inv.outputs["Value"], cam_front.inputs[1])
    grp_nt.links.new(lw.outputs["Fresnel"], cornea_fac.inputs[0])
    grp_nt.links.new(cam_front.outputs["Value"], cornea_fac.inputs[1])

    grp_nt.links.new(cornea_fac.outputs["Value"], outer_mix.inputs["Fac"])
    grp_nt.links.new(tr_bsdf.outputs["BSDF"], outer_mix.inputs[1])
    grp_nt.links.new(gl_bsdf.outputs["BSDF"], outer_mix.inputs[2])

    grp_nt.links.new(eye_info.outputs["IsInRange"], layer_mix.inputs["Fac"])
    grp_nt.links.new(outer_mix.outputs["Shader"], layer_mix.inputs[1])
    grp_nt.links.new(inner_bsdf.outputs["BSDF"], layer_mix.inputs[2])

    bsdf_out_in = grp_out.inputs.get("BSDF")
    if bsdf_out_in is not None:
        for lk in list(bsdf_out_in.links):
            grp_nt.links.remove(lk)
        grp_nt.links.new(layer_mix.outputs["Shader"], bsdf_out_in)


def _polish_matte_hair_bsdf(hair_obj: bpy.types.Object | None, roughness: float = 0.62, spec_ior: float = 0.18) -> None:
    """Eliminate glossy plastic hair shine while preserving 100% of MPFB2's 2K alpha hairline & normal maps."""
    if hair_obj is None:
        return

    def _walk(nt: bpy.types.NodeTree) -> None:
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                r_in = n.inputs.get("Roughness")
                if r_in is not None:
                    for lk in list(r_in.links):
                        nt.links.remove(lk)
                    r_in.default_value = roughness
                if "Specular IOR Level" in n.inputs:
                    sp_in = n.inputs["Specular IOR Level"]
                    for lk in list(sp_in.links):
                        nt.links.remove(lk)
                    sp_in.default_value = spec_ior
                if "Coat Weight" in n.inputs:
                    n.inputs["Coat Weight"].default_value = 0.0
                if "Sheen Weight" in n.inputs:
                    n.inputs["Sheen Weight"].default_value = 0.04
            elif n.type == "GROUP" and n.node_tree is not None:
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                _walk(n.node_tree)

    for slot in hair_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _walk(mat.node_tree)


def _grade_garment_preserve_normals(
    obj: bpy.types.Object | None,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float,
    rough_hi: float,
    sheen: float = 0.30,
    weave_scale: float = 190.0,
    spec_ior: float = 0.22,
) -> None:
    """Grade tactical garments in Object space while preserving 100% of MPFB2 2K fabric normals (Blender 5.3 safe!)."""
    if obj is None:
        return
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        for node in nt.nodes:
            if node.type != "BSDF_PRINCIPLED":
                continue
            bc = node.inputs.get("Base Color")
            if bc is None:
                continue
            for lk in list(bc.links):
                nt.links.remove(lk)

            tc = nt.nodes.new("ShaderNodeTexCoord")
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = weave_scale
            wave.inputs["Distortion"].default_value = 1.4
            nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 32.0
            noise.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            mix_f = nt.nodes.new("ShaderNodeMath")
            mix_f.operation = "MULTIPLY_ADD"
            mix_f.use_clamp = True
            nt.links.new(wave.outputs["Fac"], mix_f.inputs[0])
            mix_f.inputs[1].default_value = 0.38
            nt.links.new(noise.outputs["Fac"], mix_f.inputs[2])

            mix_c = nt.nodes.new("ShaderNodeMix")
            mix_c.data_type = "RGBA"
            nt.links.new(mix_f.outputs["Value"], mix_c.inputs[0])
            mix_c.inputs[6].default_value = (*rgb_a, 1.0)
            mix_c.inputs[7].default_value = (*rgb_b, 1.0)
            nt.links.new(mix_c.outputs[2], bc)

            r_in = node.inputs.get("Roughness")
            if r_in is not None:
                for lk in list(r_in.links):
                    nt.links.remove(lk)
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.clamp = True
                mr.inputs["To Min"].default_value = rough_lo
                mr.inputs["To Max"].default_value = rough_hi
                nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], r_in)
            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.0
            if "Sheen Weight" in node.inputs:
                node.inputs["Sheen Weight"].default_value = sheen
            if "Specular IOR Level" in node.inputs:
                node.inputs["Specular IOR Level"].default_value = spec_ior


def _polish_actor_eyes_hair_wardrobe(
    equipped: dict[str, bpy.types.Object],
    iris_major: tuple[float, float, float],
    iris_minor: tuple[float, float, float],
    iris_s4: tuple[float, float, float],
    shirt_rgb_a: tuple[float, float, float],
    shirt_rgb_b: tuple[float, float, float],
    pants_rgb_a: tuple[float, float, float],
    pants_rgb_b: tuple[float, float, float],
    shoe_rgb_a: tuple[float, float, float],
    shoe_rgb_b: tuple[float, float, float],
    shirt_rough_range: tuple[float, float] = (0.76, 0.90),
    pants_rough_range: tuple[float, float] = (0.76, 0.90),
    shirt_sheen: float = 0.30,
    pants_sheen: float = 0.16,
    garment_spec_ior: float = 0.22,
) -> None:
    """Apply V16 independent photoreal eyes, matte non-plastic hair, and tactical garment finishes."""
    for key in ("Eyes", "Eyelashes", "Eyebrows"):
        _disable_shadow_and_caustics(equipped.get(key))

    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and eye_obj.data:
        for slot in eye_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if mat.users > 1:
                mat = mat.copy()
                slot.material = mat
            for node in mat.node_tree.nodes:
                if node.type == "GROUP" and node.node_tree is not None:
                    node.node_tree = node.node_tree.copy()
                    if "EyeWhiteColor" in node.inputs:
                        node.inputs["EyeWhiteColor"].default_value = (0.95, 0.92, 0.89, 1.0)
                    if "IrisMajorColor" in node.inputs:
                        node.inputs["IrisMajorColor"].default_value = (*iris_major, 1.0)
                    if "IrisMinorColor" in node.inputs:
                        node.inputs["IrisMinorColor"].default_value = (*iris_minor, 1.0)
                    if "IrisSection4Color" in node.inputs:
                        node.inputs["IrisSection4Color"].default_value = (*iris_s4, 1.0)
                    if "IrisToEyeWhiteRelation" in node.inputs:
                        node.inputs["IrisToEyeWhiteRelation"].default_value = 0.37
                    if "PupilSize" in node.inputs:
                        node.inputs["PupilSize"].default_value = 0.24
                    if "InnerLayerRoughness" in node.inputs:
                        node.inputs["InnerLayerRoughness"].default_value = 0.22
                    if "IrisBumpStrength" in node.inputs:
                        node.inputs["IrisBumpStrength"].default_value = 0.30
                    _ensure_v16_cornea_patch(node.node_tree)

    brow_obj = equipped.get("Eyebrows")
    if brow_obj is not None:
        for slot in brow_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if mat.users > 1:
                mat = mat.copy()
                slot.material = mat
            for n in mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    if "Roughness" in n.inputs and not n.inputs["Roughness"].is_linked:
                        n.inputs["Roughness"].default_value = 0.72
                    if "Coat Weight" in n.inputs:
                        n.inputs["Coat Weight"].default_value = 0.0
                    if "Sheen Weight" in n.inputs:
                        n.inputs["Sheen Weight"].default_value = 0.0
                    if "Specular IOR Level" in n.inputs:
                        n.inputs["Specular IOR Level"].default_value = 0.16

    _polish_matte_hair_bsdf(equipped.get("Hair"), roughness=0.62, spec_ior=0.18)

    _grade_garment_preserve_normals(
        equipped.get("Shirt"),
        rgb_a=shirt_rgb_a,
        rgb_b=shirt_rgb_b,
        rough_lo=shirt_rough_range[0],
        rough_hi=shirt_rough_range[1],
        sheen=shirt_sheen,
        weave_scale=185.0,
        spec_ior=garment_spec_ior,
    )
    _grade_garment_preserve_normals(
        equipped.get("Pants"),
        rgb_a=pants_rgb_a,
        rgb_b=pants_rgb_b,
        rough_lo=pants_rough_range[0],
        rough_hi=pants_rough_range[1],
        sheen=pants_sheen,
        weave_scale=120.0,
        spec_ior=garment_spec_ior,
    )
    _grade_garment_preserve_normals(
        equipped.get("Shoes"),
        rgb_a=shoe_rgb_a,
        rgb_b=shoe_rgb_b,
        rough_lo=0.36,
        rough_hi=0.54,
        sheen=0.06,
        weave_scale=64.0,
        spec_ior=0.22,
    )


# ── V16 UnderClothes_Shrink (Includes upperarm/lowerarm; strictly stops before wrist/hand/neck/head/foot!) ──
def _apply_underclothes_shrink(
    body: bpy.types.Object,
    rig: bpy.types.Object,
    torso_strength: float = 0.0135,
    limb_strength: float = 0.0110,
) -> None:
    """
    V16 Bone-Group + Zoned `UnderClothes_Shrink` (`DISPLACE` strictly BEFORE `ARMATURE`):
      - Explicitly includes `upperarm`, `lowerarm`, `shoulder`, `clavicle`, `spine`, `chest`, `pelvis`,
        `breast`, `upperleg`, `lowerleg`.
      - Strictly excludes & tapers to 0.0 before `wrist`, `hand`, `finger`, `thumb`, `metacarpal`,
        `neck`, `head`, `jaw`, `eye`, `foot`, `toe`.
      - Applies `-limb_strength` on arms/legs (`-0.011m`) and `-torso_strength` on torso/pelvis
        (`-0.0135m` standard; `-0.024m` on armored SWAT Officer under tactical plate carrier!).
    """
    excl_prefixes = (
        "head", "neck", "jaw", "eye", "orbicularis", "oculi", "risorius", "oris", "levator",
        "tongue", "wrist", "hand", "finger", "thumb", "metacarpal", "foot", "toe",
    )
    torso_prefixes = ("spine", "chest", "pelvis", "breast", "hip")
    limb_prefixes = ("upperarm", "lowerarm", "shoulder", "clavicle", "upperleg", "lowerleg")

    excl_w: dict[int, float] = {}
    torso_w: dict[int, float] = {}
    limb_w: dict[int, float] = {}

    for vg in body.vertex_groups:
        vname = vg.name.lower()
        idx = vg.index
        if any(vname.startswith(p) for p in excl_prefixes):
            bucket = excl_w
        elif any(vname.startswith(p) for p in torso_prefixes):
            bucket = torso_w
        elif any(vname.startswith(p) for p in limb_prefixes):
            bucket = limb_w
        else:
            continue
        for v in body.data.vertices:
            for g in v.groups:
                if g.group == idx and g.weight > 0.0:
                    bucket[v.index] = bucket.get(v.index, 0.0) + g.weight
                    break

    vg_shrink = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink")
    base_strength = max(float(torso_strength), float(limb_strength))
    limb_ratio = float(limb_strength) / max(1e-6, base_strength)
    torso_ratio = float(torso_strength) / max(1e-6, base_strength)

    for v in body.data.vertices:
        ew = excl_w.get(v.index, 0.0)
        if ew >= 0.04:
            continue
        tw = torso_w.get(v.index, 0.0)
        lw = limb_w.get(v.index, 0.0)
        cov = C.clamp(tw + lw, 0.0, 1.0)
        if cov <= 0.01:
            continue
        w_clear = 1.0 - _smooth_range(0.0, 0.04, ew)
        torso_frac = C.clamp(tw / max(1e-5, tw + lw), 0.0, 1.0)
        zone_mult = _lerp(limb_ratio, torso_ratio, torso_frac)
        w = cov * w_clear * zone_mult
        if w > 0.002:
            vg_shrink.add([v.index], w, "REPLACE")

    mod = body.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.direction = "NORMAL"
    mod.mid_level = 0.0
    mod.strength = -base_strength
    mod.vertex_group = vg_shrink.name

    # Strictly move DISPLACE ahead of ARMATURE so shrink happens in bind space!
    arm_idx = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(body.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(body.modifiers, "move"):
            body.modifiers.move(cur_idx, arm_idx)


def _apply_shirt_under_vest_shrink(
    shirt_obj: bpy.types.Object | None,
    rig: bpy.types.Object,
    strength: float = 0.018,
) -> None:
    """
    Apply a clean bind-space `Torso_UnderVest_Shrink` (`DISPLACE` strictly BEFORE `ARMATURE`) on
    Officer's tactical shirt across `spine01..spine04`, `chest`, and `breast` vertices so the shirt hugs
    sleekly underneath the jet-black MOLLE plate carrier with ZERO chest/rib clipping in `f=135, 210, 1620`,
    while leaving crew-neck collar & muscular sleeves 100% full and natural!
    """
    if shirt_obj is None or shirt_obj.type != "MESH" or not shirt_obj.data.vertices:
        return
    bpy.context.view_layer.update()

    vest_torso_prefixes = ("spine01", "spine02", "spine03", "spine04", "spine", "chest", "breast")
    excl_prefixes = ("neck", "head", "upperarm", "lowerarm", "wrist", "hand", "finger", "thumb")

    torso_w: dict[int, float] = {}
    excl_w: dict[int, float] = {}
    for vg in shirt_obj.vertex_groups:
        vname = vg.name.lower()
        idx = vg.index
        if any(vname.startswith(p) for p in excl_prefixes):
            bucket = excl_w
        elif any(vname.startswith(p) for p in vest_torso_prefixes):
            bucket = torso_w
        else:
            continue
        for v in shirt_obj.data.vertices:
            for g in v.groups:
                if g.group == idx and g.weight > 0.0:
                    bucket[v.index] = bucket.get(v.index, 0.0) + g.weight
                    break

    vg_vest = shirt_obj.vertex_groups.get("Torso_UnderVest_Shrink") or shirt_obj.vertex_groups.new(
        name="Torso_UnderVest_Shrink"
    )
    mw = shirt_obj.matrix_world
    # Vest vertical coverage in world meters: front/rear carrier covers Z = 1.15..1.55m
    z_top_fade0 = 1.50
    z_top_fade1 = 1.56
    z_bot_fade0 = 1.08
    z_bot_fade1 = 1.15

    for v in shirt_obj.data.vertices:
        tw = torso_w.get(v.index, 0.0)
        if tw <= 0.02:
            continue
        ew = excl_w.get(v.index, 0.0)
        if ew >= 0.35:
            continue
        w_clear = 1.0 - _smooth_range(0.02, 0.35, ew)
        wz = (mw @ v.co).z
        # Keep collar near neck clean and taper smoothly below waist hem
        w_top = 1.0 - _smooth_range(z_top_fade0, z_top_fade1, wz)
        w_bot = 0.55 + 0.45 * _smooth_range(z_bot_fade0, z_bot_fade1, wz)
        w = C.clamp(tw, 0.0, 1.0) * w_clear * w_top * w_bot
        if w > 0.005:
            vg_vest.add([v.index], w, "REPLACE")

    mod = shirt_obj.modifiers.new(name="Torso_UnderVest_Shrink", type="DISPLACE")
    mod.direction = "NORMAL"
    mod.mid_level = 0.0
    mod.strength = -float(strength)
    mod.vertex_group = vg_vest.name

    # Strictly move DISPLACE ahead of ARMATURE so shirt tuck happens cleanly in bind space!
    arm_idx = next((i for i, m in enumerate(shirt_obj.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(shirt_obj.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(shirt_obj.modifiers, "move"):
            shirt_obj.modifiers.move(cur_idx, arm_idx)


# ── Exact Rig/Quaternion Kinematics & 2-Bone Analytical Arm Solver ──
def _set_quat_continuous(
    pb: bpy.types.PoseBone,
    q_new: Quaternion,
    prev_quats: dict[str, Quaternion],
    frame: int | None,
) -> None:
    prev = prev_quats.get(pb.name)
    if prev is not None and prev.dot(q_new) < 0.0:
        q_new = -q_new
    prev_quats[pb.name] = q_new.copy()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = q_new
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _set_char_rot_cont(
    rig: bpy.types.Object,
    bone_name: str,
    rx_deg: float,
    ry_deg: float,
    rz_deg: float,
    prev_quats: dict[str, Quaternion],
    frame: int | None = None,
) -> None:
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    r_char = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    q_local = (m_rest.inverted() @ r_char @ m_rest).to_quaternion()
    _set_quat_continuous(pb, q_local, prev_quats, frame=frame)


def _pose_bone_abs_rig(
    rig: bpy.types.Object,
    bone_name: str,
    r_target_rig: Matrix,
    prev_quats: dict[str, Quaternion],
    frame: int | None,
) -> None:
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


def _apply_tactical_fingers(
    rig: bpy.types.Object,
    side: str,
    base_pose: str,
    curl: float,
    index_curl: float | None = None,
    splay: float = 0.0,
    thumb_curl: float = 0.55,
    frame: int | None = None,
) -> None:
    """
    Call lowercase `mc.apply_hand_gesture(rig, side, base_pose.lower(), frame=frame)` and refine exact
    5-digit curl/trigger-finger squeeze/plate-cradle angles on MakeHuman's 163-bone rig.
    """
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    mc.apply_hand_gesture(rig, side_u, base_pose.lower(), frame=frame)

    c_main = C.clamp(float(curl), 0.0, 1.0)
    c_idx = C.clamp(float(index_curl if index_curl is not None else curl), 0.0, 1.0)
    sp = C.clamp(float(splay), 0.0, 1.2)
    c_thm = C.clamp(float(thumb_curl), 0.0, 1.0)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)

    for d_slot, f_idx in enumerate(digit_indices):
        c_here = c_idx if d_slot == 0 else c_main
        base_deg = _lerp(6.0, 74.0, c_here) + (0.0 if d_slot == 0 else d_slot * 2.2)
        splay_deg = (1.5 - d_slot * 1.0) * (sp * 6.0) * side_sgn
        for seg, mult in ((1, 0.86), (2, 1.04), (3, 0.64)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler(
                    (math.radians(base_deg * mult), 0.0, math.radians(splay_deg) if seg == 1 else 0.0),
                    "XYZ",
                )
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    thm_deg = _lerp(6.0, 44.0, c_thm)
    if has_f5:
        for seg, mult in ((1, 0.45), (2, 0.90), (3, 0.80)):
            bname = f"finger1-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)
    for tseg, mult in (("thumb02", 0.90), ("thumb03", 1.05)):
        bname = f"{tseg}.{side_u}"
        if bname in rig.pose.bones:
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
            if frame is not None:
                pb.keyframe_insert("rotation_euler", frame=frame)


def _pose_clavicle_arm_to_world_target(
    rig: bpy.types.Object,
    side: str,
    grip_target_w: tuple[float, float, float],
    hand_fwd_w: tuple[float, float, float],
    hand_palm_w: tuple[float, float, float],
    pole_w: tuple[float, float, float],
    clav_ua_hint_deg: tuple[float, float, float],
    prev_quats: dict[str, Quaternion],
    palm_offset_m: float = 0.012,
    frame: int | None = None,
) -> None:
    """
    Drive biomechanical clavicle shrug/protraction via `mc.apply_arm_with_clavicle(...)` and then
    analytically solve `upperarm01`, `lowerarm01`, and `wrist` onto an exact world-space target
    (`< 2mm` precision on `C.GUN_GRIP_WORLD` and `C.OFFICER_PLATE_HOLD_WORLD`, zero A-pose!).
    """
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    # 1. Biomechanical clavicle coupling via canonical `mc.apply_arm_with_clavicle`
    mc.apply_arm_with_clavicle(rig, side_u, clav_ua_hint_deg, (-18.0, 0.0, 0.0), frame=frame)
    pb_clav = rig.pose.bones.get(f"clavicle.{side_u}")
    if pb_clav is not None:
        _set_quat_continuous(pb_clav, pb_clav.rotation_quaternion.copy(), prev_quats, frame=frame)
    for tw in (f"upperarm02.{side_u}", f"lowerarm02.{side_u}"):
        if tw in rig.pose.bones:
            _set_quat_continuous(rig.pose.bones[tw], Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame=frame)
    bpy.context.view_layer.update()

    # 2. Exact 2-bone analytical IK in rig space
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
            rig,
            f"upperarm01.{side_u}",
            _basis_from_dir_hinge((e_pos - s_pos).normalized(), hinge_x) @ f_rest1.inverted(),
            prev_quats,
            frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(
            rig,
            f"lowerarm01.{side_u}",
            _basis_from_dir_hinge((w_pos - e_pos).normalized(), hinge_x) @ f_rest2.inverted(),
            prev_quats,
            frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"wrist.{side_u}", r_wrist_tgt, prev_quats, frame=frame)
        bpy.context.view_layer.update()
        if pb_kn is not None:
            err = grip_tgt_r - (pb_kn.head + tgt_palm_r * (palm_offset_m * 0.85))
            if err.length < 0.002:
                break
            wrist_tgt_r = wrist_tgt_r + err * 0.85


def _measure_leg_lengths(rig: bpy.types.Object) -> tuple[float, float]:
    sc = float(rig.scale.z)
    b_th = rig.data.bones.get("upperleg01.L")
    b_sh = rig.data.bones.get("lowerleg01.L")
    b_ft = rig.data.bones.get("foot.L")
    if b_th is None or b_sh is None or b_ft is None:
        return (0.43 * sc, 0.42 * sc)
    l_th = (b_sh.head_local - b_th.head_local).length * sc
    l_sh = (b_ft.head_local - b_sh.head_local).length * sc
    return (l_th, l_sh)


# ── Bespoke Sculpted Character Accessories (Measured Directly From Rig/Mesh — Zero Clipping!) ──
def _build_wrist_cuffs(
    rig: bpy.types.Object,
    col: bpy.types.Collection,
    prefix: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
) -> list[bpy.types.Object]:
    """Matching ribbed tactical sleeve wrist cuffs (L/R) preventing any wrist-gap seam during arm raises."""
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()
    mat_cuff = _make_textured_solid_mat(
        f"Mat_{prefix}_WristCuff",
        rgb_a,
        rgb_b,
        roughness=0.82,
        sheen=0.28,
        noise_scale=280.0,
        bump_strength=0.14,
        bump_dist=0.0010,
    )
    for side in ("L", "R"):
        pb_la = rig.pose.bones.get(f"lowerarm01.{side}")
        pb_wr = rig.pose.bones.get(f"wrist.{side}")
        if pb_la is None or pb_wr is None:
            continue
        p0 = rig.matrix_world @ pb_la.head
        p1 = rig.matrix_world @ pb_wr.head
        ax = p1 - p0
        if ax.length < 1e-4:
            continue
        c_mid = p0 + ax * 0.89
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=28, radius1=0.036, radius2=0.033, depth=0.044)
        for v in bm_c.verts:
            ang = math.atan2(v.co.y, v.co.x)
            if math.hypot(v.co.x, v.co.y) > 1e-5:
                rib = 1.0 + 0.018 * math.cos(16.0 * ang)
                v.co.x *= rib
                v.co.y *= rib
        rot_q = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm_c, matrix=Matrix.Translation(c_mid) @ rot_q, verts=bm_c.verts)
        cuff_obj = _make_mesh_obj(f"{prefix}_WristCuff_{side}", bm_c, [mat_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0030
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)
    return parts


def _measure_head_landmarks_char(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """Measure exact eye centers, corneal front, cranium radii, mouth/chin, and crown in character-rig space."""
    bpy.context.view_layer.update()
    inv_rig = rig.matrix_world.inverted()
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    b_el = rig.data.bones.get("eye.L")
    b_er = rig.data.bones.get("eye.R")
    eye_l = b_el.head_local.copy() if b_el else Vector((+0.032, -0.075, 1.62))
    eye_r = b_er.head_local.copy() if b_er else Vector((-0.032, -0.075, 1.62))
    eye_radius = 0.012 * m_to_r

    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and len(eye_obj.data.vertices) > 8:
        xf_e = inv_rig @ eye_obj.matrix_world
        e_pts = [xf_e @ v.co for v in eye_obj.data.vertices]
        l_pts = [p for p in e_pts if p.x > 0.0]
        r_pts = [p for p in e_pts if p.x < 0.0]
        if l_pts and r_pts:
            eye_l = Vector((
                0.5 * (min(p.x for p in l_pts) + max(p.x for p in l_pts)),
                0.5 * (min(p.y for p in l_pts) + max(p.y for p in l_pts)),
                0.5 * (min(p.z for p in l_pts) + max(p.z for p in l_pts)),
            ))
            eye_r = Vector((
                0.5 * (min(p.x for p in r_pts) + max(p.x for p in r_pts)),
                0.5 * (min(p.y for p in r_pts) + max(p.y for p in r_pts)),
                0.5 * (min(p.z for p in r_pts) + max(p.z for p in r_pts)),
            ))
            eye_radius = 0.5 * (max(p.z for p in l_pts) - min(p.z for p in l_pts))

    eye_mid = 0.5 * (eye_l + eye_r)
    cornea_front_y = min(eye_l.y, eye_r.y) - eye_radius

    xf_b = inv_rig @ body.matrix_world
    head_pts = [xf_b @ v.co for v in body.data.vertices if (xf_b @ v.co).z > eye_mid.z - 0.16 * m_to_r]
    skull_z_max = max((p.z for p in head_pts), default=eye_mid.z + 0.13 * m_to_r)
    crown_z = skull_z_max
    hair_obj = equipped.get("Hair")
    if hair_obj is not None and len(hair_obj.data.vertices) > 0:
        xf_h = inv_rig @ hair_obj.matrix_world
        crown_z = max(crown_z, max((xf_h @ v.co).z for v in hair_obj.data.vertices))

    # Cranium ellipsoid above brow line (for sleek zero-clipping Ops-Core FAST helmet fit!)
    cranium_pts = [p for p in head_pts if p.z >= eye_mid.z + 0.015 * m_to_r]
    if cranium_pts:
        sx_min = min(p.x for p in cranium_pts)
        sx_max = max(p.x for p in cranium_pts)
        sy_min = min(p.y for p in cranium_pts)
        sy_max = max(p.y for p in cranium_pts)
        skull_cx = 0.5 * (sx_min + sx_max)
        skull_cy = 0.5 * (sy_min + sy_max)
        skull_rx = C.clamp(0.5 * (sx_max - sx_min), 0.072 * m_to_r, 0.098 * m_to_r)
        skull_ry = C.clamp(0.5 * (sy_max - sy_min), 0.088 * m_to_r, 0.118 * m_to_r)
    else:
        skull_cx = 0.0
        skull_cy = eye_mid.y + 0.090 * m_to_r
        skull_rx = 0.080 * m_to_r
        skull_ry = 0.100 * m_to_r

    # Measure skull width near ear band (excluding hair spikes)
    ear_band = [
        p for p in head_pts
        if abs(p.z - (eye_mid.z - 0.008 * m_to_r)) < 0.045 * m_to_r and p.y > eye_mid.y + 0.015 * m_to_r
    ]
    half_skull_x = max((abs(p.x) for p in ear_band), default=0.078 * m_to_r)
    half_skull_x = C.clamp(half_skull_x, 0.074 * m_to_r, 0.095 * m_to_r)

    # Measure nose bridge front Y around eye level
    nose_band = [
        p for p in head_pts
        if abs(p.x) < 0.014 * m_to_r and abs(p.z - (eye_mid.z - 0.010 * m_to_r)) < 0.024 * m_to_r
    ]
    nose_front_y = min((p.y for p in nose_band), default=cornea_front_y - 0.016 * m_to_r)

    # Measure mouth center Z / front Y (preferring Teeth asset when present) and chin bottom Z/Y
    mouth_z = eye_mid.z - 0.068 * m_to_r
    mouth_front_y = cornea_front_y - 0.010 * m_to_r
    teeth_obj = equipped.get("Teeth")
    if teeth_obj is not None and len(teeth_obj.data.vertices) > 8:
        xf_t = inv_rig @ teeth_obj.matrix_world
        t_pts = [xf_t @ v.co for v in teeth_obj.data.vertices]
        mouth_z = 0.5 * (min(p.z for p in t_pts) + max(p.z for p in t_pts))
        mouth_front_y = min(p.y for p in t_pts) - 0.010 * m_to_r

    chin_band = [
        p for p in head_pts
        if abs(p.x) < 0.025 * m_to_r
        and p.y < eye_mid.y + 0.018 * m_to_r
        and (mouth_z - 0.068 * m_to_r) <= p.z <= (mouth_z - 0.020 * m_to_r)
    ]
    chin_z = min((p.z for p in chin_band), default=mouth_z - 0.048 * m_to_r)
    chin_y = min((p.y for p in chin_band), default=mouth_front_y + 0.008 * m_to_r)

    return {
        "eye_l": eye_l,
        "eye_r": eye_r,
        "eye_mid": eye_mid,
        "eye_radius": eye_radius,
        "cornea_front_y": cornea_front_y,
        "nose_front_y": nose_front_y,
        "half_skull_x": half_skull_x,
        "skull_cx": skull_cx,
        "skull_cy": skull_cy,
        "skull_rx": skull_rx,
        "skull_ry": skull_ry,
        "skull_z_max": skull_z_max,
        "crown_z": crown_z,
        "mouth_z": mouth_z,
        "mouth_front_y": mouth_front_y,
        "chin_z": chin_z,
        "chin_y": chin_y,
    }


def _build_shooter_range_gear(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    mats: dict[str, Any],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build sculpted shooting-range PPE parented cleanly to Shooter's `head` bone with ZERO clipping:
      1. Matte-black electronic hearing-protection earmuffs (`Shooter_Earmuffs`):
         elliptical VDI-30 acoustic ear-cups + soft leatherette ear cushions + gunmetal wire yokes
         + padded arch headband clearing the measured skull & hair crown cleanly.
      2. Wraparound clear ballistic range glasses (`Shooter_BallisticGlasses_Frame` &
         `Shooter_BallisticGlasses_Lens`): sleek matte-black brow bar + nose pads + slender temple arms
         + curved polycarbonate shield using `mats["ballistic_glass"]` (`visible_shadow = False`,
         cleanly offset `20mm` forward of cornea with nasal cutout and zero eye occlusion!).
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    half_skull_x: float = lm["half_skull_x"]
    crown_z: float = lm["crown_z"]
    cornea_front_y: float = lm["cornea_front_y"]
    nose_front_y: float = lm["nose_front_y"]
    sc = max(0.5, float(rig.scale.z))

    # All dimensions authored in rig-local space (divide world meters by rig.scale so exact physical size!)
    m_to_r = 1.0 / sc

    mat_muff_shell = _make_textured_solid_mat(
        "Mat_Shooter_EarmuffShell",
        (0.022, 0.024, 0.028),
        (0.012, 0.013, 0.016),
        roughness=0.40,
        coat=0.06,
        noise_scale=520.0,
        bump_strength=0.18,
        bump_dist=0.0005,
    )
    mat_muff_pad = _make_textured_solid_mat(
        "Mat_Shooter_EarmuffCushion",
        (0.015, 0.016, 0.018),
        (0.009, 0.010, 0.012),
        roughness=0.58,
        sheen=0.14,
        noise_scale=380.0,
        bump_strength=0.12,
        bump_dist=0.0004,
    )
    mat_muff_metal = _make_textured_solid_mat(
        "Mat_Shooter_EarmuffYoke",
        (0.24, 0.25, 0.27),
        (0.14, 0.15, 0.17),
        roughness=0.28,
        metallic=0.92,
        noise_scale=180.0,
        bump_strength=0.04,
        bump_dist=0.0003,
    )
    mat_glass_lens = mats.get("ballistic_glass") or _make_shadow_bypass_polycarbonate_mat()

    parts: list[bpy.types.Object] = []

    # ── 1. Hearing-Protection Earmuffs (`Shooter_Earmuffs`) ──
    bm_muff = bmesh.new()
    ear_y = eye_mid.y + 0.088 * m_to_r
    ear_z = eye_mid.z - 0.012 * m_to_r
    cup_inner_x = half_skull_x + 0.004 * m_to_r

    for sgn in (-1.0, +1.0):
        # Soft contoured foam ear-cushion ring hugging outside of ear
        n_ring = 28
        n_prof = 10
        r_maj_z = 0.044 * m_to_r
        r_maj_y = 0.032 * m_to_r
        r_tube = 0.009 * m_to_r
        cush_rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_ring):
            th = 2.0 * math.pi * i / n_ring
            cy = ear_y + r_maj_y * math.cos(th)
            cz = ear_z + r_maj_z * math.sin(th)
            ny = math.cos(th)
            nz = math.sin(th)
            ring_v: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = 2.0 * math.pi * j / n_prof
                px = sgn * (cup_inner_x + r_tube * (1.0 + math.sin(ph)))
                py = cy + r_tube * math.cos(ph) * ny
                pz = cz + r_tube * math.cos(ph) * nz
                ring_v.append(bm_muff.verts.new((px, py, pz)))
            cush_rings.append(ring_v)
        for i in range(n_ring):
            r0 = cush_rings[i]
            r1 = cush_rings[(i + 1) % n_ring]
            for j in range(n_prof):
                jn = (j + 1) % n_prof
                f = bm_muff.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.material_index = 1

        # Sculpted tapered elliptical matte-black outer acoustic shell
        prev_f = len(bm_muff.faces)
        ret = bmesh.ops.create_uvsphere(bm_muff, u_segments=24, v_segments=14, radius=1.0)
        for v in ret["verts"]:
            vx = v.co.x
            if vx * sgn < 0.0:
                vx *= 0.25  # Flatten inner baffle face cleanly against cushion!
            v.co = Vector((
                sgn * (cup_inner_x + 0.014 * m_to_r) + vx * (0.024 * m_to_r),
                ear_y + v.co.y * (0.035 * m_to_r),
                ear_z + v.co.z * (0.048 * m_to_r),
            ))
        for f in list(bm_muff.faces)[prev_f:]:
            f.material_index = 0

        # Twin metallic wire adjustment yokes connecting shell to headband
        for y_off in (-0.015 * m_to_r, +0.015 * m_to_r):
            p_bot = Vector((sgn * (cup_inner_x + 0.032 * m_to_r), ear_y + y_off, ear_z + 0.016 * m_to_r))
            p_top = Vector((sgn * (cup_inner_x + 0.018 * m_to_r), ear_y + y_off * 0.5, ear_z + 0.088 * m_to_r))
            seg_v = p_top - p_bot
            mid = 0.5 * (p_bot + p_top)
            q_m = seg_v.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
            prev_f2 = len(bm_muff.faces)
            bmesh.ops.create_cone(
                bm_muff,
                cap_ends=True,
                segments=10,
                radius1=0.0020 * m_to_r,
                radius2=0.0020 * m_to_r,
                depth=seg_v.length,
                matrix=Matrix.Translation(mid) @ q_m,
            )
            for f in list(bm_muff.faces)[prev_f2:]:
                f.material_index = 2

    # Padded curved spring headband arching cleanly over measured skull & hair crown
    n_arc = 28
    band_hw = 0.014 * m_to_r
    band_ht = 0.0055 * m_to_r
    arch_x = cup_inner_x + 0.018 * m_to_r
    arch_z_base = ear_z + 0.082 * m_to_r
    arch_z_top = max(crown_z + 0.016 * m_to_r, arch_z_base + 0.055 * m_to_r)
    arch_rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n_arc + 1):
        u = i / float(n_arc)
        ang = math.pi * (1.0 - u)  # pi (-X) -> pi/2 (top) -> 0 (+X)
        cx = arch_x * math.cos(ang)
        cz = arch_z_base + (arch_z_top - arch_z_base) * (math.sin(ang) ** 0.85)
        tx = -arch_x * math.sin(ang)
        tz = (arch_z_top - arch_z_base) * 0.85 * (max(1e-4, math.sin(ang)) ** -0.15) * math.cos(ang)
        t_vec = Vector((tx, 0.0, tz)).normalized()
        n_out = Vector((-t_vec.z, 0.0, t_vec.x)).normalized()
        if n_out.z < 0.0 and abs(ang - math.pi * 0.5) < 0.5:
            n_out = -n_out
        prof_pts = [
            Vector((cx, ear_y - band_hw, cz)) - n_out * band_ht,
            Vector((cx, ear_y + band_hw, cz)) - n_out * band_ht,
            Vector((cx, ear_y + band_hw * 0.88, cz)) + n_out * band_ht,
            Vector((cx, ear_y - band_hw * 0.88, cz)) + n_out * band_ht,
        ]
        arch_rings.append([bm_muff.verts.new(p) for p in prof_pts])

    for i in range(n_arc):
        r0 = arch_rings[i]
        r1 = arch_rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            f = bm_muff.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = 1 if 0.20 <= (i / float(n_arc)) <= 0.80 else 0
    bm_muff.faces.new(list(reversed(arch_rings[0]))).material_index = 0
    bm_muff.faces.new(arch_rings[-1]).material_index = 0

    bmesh.ops.transform(bm_muff, matrix=rig.matrix_world, verts=bm_muff.verts)
    muff_obj = _make_mesh_obj(
        "Shooter_Earmuffs",
        bm_muff,
        [mat_muff_shell, mat_muff_pad, mat_muff_metal],
        col,
    )
    _parent_to_bone_preserve_world(muff_obj, rig, "head")
    parts.append(muff_obj)

    # ── 2. Clear Wraparound Ballistic Range Glasses (Frame + Shadow-Bypass Shield Lens) ──
    lens_front_y = min(cornea_front_y - 0.020 * m_to_r, nose_front_y - 0.008 * m_to_r)
    lens_arc_r = 0.092 * m_to_r
    lens_ctr_y = lens_front_y + lens_arc_r
    lens_z_top = eye_mid.z + 0.022 * m_to_r
    lens_z_bot = eye_mid.z - 0.020 * m_to_r

    # Curved single-piece polycarbonate shield with clean nasal bridge cutout
    bm_lens = bmesh.new()
    n_u = 30
    n_v = 6
    max_ang = math.radians(46.0)
    lens_grid: list[list[bmesh.types.BMVert]] = []
    for iu in range(n_u + 1):
        u = -1.0 + 2.0 * (iu / float(n_u))  # -1..+1
        ang = u * max_ang
        px = lens_arc_r * math.sin(ang)
        py = lens_ctr_y - lens_arc_r * math.cos(ang)
        # Nasal bridge cutout raises bottom edge cleanly over nose bridge (`|u| < 0.24`)
        nose_cut = 0.015 * m_to_r * math.exp(-((u / 0.14) ** 2))
        z_b = lens_z_bot + nose_cut + 0.005 * m_to_r * (abs(u) ** 2.2)
        z_t = lens_z_top - 0.003 * m_to_r * (abs(u) ** 1.8)
        col_v: list[bmesh.types.BMVert] = []
        for iv in range(n_v + 1):
            v = iv / float(n_v)
            pz = _lerp(z_b, z_t, v)
            col_v.append(bm_lens.verts.new((px, py, pz)))
        lens_grid.append(col_v)

    for iu in range(n_u):
        for iv in range(n_v):
            bm_lens.faces.new((
                lens_grid[iu][iv],
                lens_grid[iu + 1][iv],
                lens_grid[iu + 1][iv + 1],
                lens_grid[iu][iv + 1],
            ))

    bmesh.ops.transform(bm_lens, matrix=rig.matrix_world, verts=bm_lens.verts)
    lens_obj = _make_mesh_obj("Shooter_BallisticGlasses_Lens", bm_lens, [mat_glass_lens], col)
    ms_l = lens_obj.modifiers.new("Solidify", type="SOLIDIFY")
    ms_l.thickness = 0.0018
    ms_l.offset = 0.0
    _disable_shadow_and_caustics(lens_obj)
    _parent_to_bone_preserve_world(lens_obj, rig, "head")
    parts.append(lens_obj)

    # Matte-black sleek top brow-bar + nose pads + slender temple arms
    bm_frm = bmesh.new()
    bar_r = 0.0024 * m_to_r
    brow_rings: list[list[bmesh.types.BMVert]] = []
    for iu in range(n_u + 1):
        u = -1.0 + 2.0 * (iu / float(n_u))
        ang = u * max_ang
        px = lens_arc_r * math.sin(ang)
        py = lens_ctr_y - lens_arc_r * math.cos(ang)
        pz = lens_z_top - 0.003 * m_to_r * (abs(u) ** 1.8) + 0.001 * m_to_r
        out_v = Vector((math.sin(ang), -math.cos(ang), 0.0))
        up_v = Vector((0.0, 0.0, 1.0))
        ring_v = [
            bm_frm.verts.new(Vector((px, py, pz)) + out_v * (bar_r * math.cos(k * math.pi * 0.5)) + up_v * (bar_r * math.sin(k * math.pi * 0.5)))
            for k in range(4)
        ]
        brow_rings.append(ring_v)
    for iu in range(n_u):
        r0, r1 = brow_rings[iu], brow_rings[iu + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_frm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))

    # Slender matte-black temple arms curving back cleanly outside temples toward ear tops
    for sgn in (-1.0, +1.0):
        p_hinge = Vector((
            sgn * lens_arc_r * math.sin(max_ang),
            lens_ctr_y - lens_arc_r * math.cos(max_ang),
            lens_z_top - 0.004 * m_to_r,
        ))
        p_mid = Vector((sgn * (half_skull_x + 0.005 * m_to_r), ear_y - 0.042 * m_to_r, eye_mid.z + 0.015 * m_to_r))
        p_end = Vector((sgn * (half_skull_x + 0.002 * m_to_r), ear_y - 0.006 * m_to_r, eye_mid.z + 0.010 * m_to_r))
        for p0, p1 in ((p_hinge, p_mid), (p_mid, p_end)):
            seg = p1 - p0
            if seg.length < 1e-5:
                continue
            q_seg = seg.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm_frm,
                cap_ends=True,
                segments=8,
                radius1=0.0022 * m_to_r,
                radius2=0.0018 * m_to_r,
                depth=seg.length,
                matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q_seg,
            )

    bmesh.ops.transform(bm_frm, matrix=rig.matrix_world, verts=bm_frm.verts)
    frm_obj = _make_mesh_obj("Shooter_BallisticGlasses_Frame", bm_frm, [mat_muff_shell], col)
    _parent_to_bone_preserve_world(frm_obj, rig, "head")
    parts.append(frm_obj)

    return parts


def _sculpt_rugged_operator_features(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
) -> None:
    """
    Subtly masculinize Officer's jawline & chin in bind space (`+3.5mm` broader square mandibular angle
    & `+2.0mm` firmer square chin projection) while strictly leaving lips, teeth, eyes, and nose untouched!
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    mouth_z: float = lm["mouth_z"]
    mouth_front_y: float = lm["mouth_front_y"]
    chin_z: float = lm["chin_z"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    inv_rig = rig.matrix_world.inverted()
    xf_b = inv_rig @ body.matrix_world
    inv_xf_b = xf_b.inverted()

    for v in body.data.vertices:
        p = xf_b @ v.co
        # Strictly lower-face jaw & chin region (never touches neck, eyes, nose, or lips!)
        if p.z > eye_mid.z - 0.030 * m_to_r or p.z < chin_z - 0.015 * m_to_r:
            continue
        if p.y > eye_mid.y + 0.085 * m_to_r:
            continue
        # Preserve lip & mouth aperture 100% intact for clean speech/gasp deformation
        lip_r2 = (p.x / (0.036 * m_to_r)) ** 2 + ((p.z - mouth_z) / (0.022 * m_to_r)) ** 2
        if lip_r2 < 1.0:
            continue

        # 1. Broader square mandibular angle (lateral jawline `|x| > 0.028m` below cheeks)
        ax = abs(p.x)
        w_jaw_z = _smooth_range(chin_z - 0.005 * m_to_r, chin_z + 0.016 * m_to_r, p.z) * (
            1.0 - _smooth_range(mouth_z - 0.002 * m_to_r, eye_mid.z - 0.032 * m_to_r, p.z)
        )
        w_jaw_x = _smooth_range(0.026 * m_to_r, 0.052 * m_to_r, ax)
        w_jaw_y = _smooth_range(mouth_front_y + 0.005 * m_to_r, mouth_front_y + 0.032 * m_to_r, p.y) * (
            1.0 - _smooth_range(eye_mid.y + 0.048 * m_to_r, eye_mid.y + 0.082 * m_to_r, p.y)
        )
        w_jaw = w_jaw_z * w_jaw_x * w_jaw_y
        if w_jaw > 0.001:
            sgn = 1.0 if p.x >= 0.0 else -1.0
            p.x += sgn * (0.0036 * m_to_r) * w_jaw
            p.z -= (0.0014 * m_to_r) * w_jaw

        # 2. Firmer square operator chin projection (strictly below lower lip!)
        if p.z < mouth_z - 0.018 * m_to_r and p.y < mouth_front_y + 0.035 * m_to_r:
            w_chin_x = 1.0 - _smooth_range(0.016 * m_to_r, 0.038 * m_to_r, ax)
            w_chin_z = _smooth_range(chin_z - 0.006 * m_to_r, chin_z + 0.012 * m_to_r, p.z) * (
                1.0 - _smooth_range(mouth_z - 0.028 * m_to_r, mouth_z - 0.018 * m_to_r, p.z)
            )
            w_chin = w_chin_x * w_chin_z
            if w_chin > 0.001:
                p.y -= (0.0022 * m_to_r) * w_chin
                p.x += (1.0 if p.x >= 0.0 else -1.0) * (0.0014 * m_to_r) * w_chin * _smooth_range(0.004 * m_to_r, 0.020 * m_to_r, ax)

        v.co = inv_xf_b @ p

    body.data.update()


def _tuck_hair_under_helmet(
    rig: bpy.types.Object,
    hair_obj: bpy.types.Object | None,
    eye_z_rig: float,
) -> None:
    """Pull crown/parietal/occipital hair cards inward cleanly so ZERO hair pokes through the FAST helmet."""
    if hair_obj is None or hair_obj.type != "MESH":
        return
    bpy.context.view_layer.update()
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc
    rig_from_hair = rig.matrix_world.inverted() @ hair_obj.matrix_world
    hair_from_rig = rig_from_hair.inverted()
    head_pb = rig.pose.bones.get("head")
    center_rig = (
        Vector((0.0, 0.010 * m_to_r, eye_z_rig + 0.022 * m_to_r))
        if head_pb is None
        else Vector((0.0, 0.010 * m_to_r, head_pb.head.z + 0.070 * m_to_r))
    )

    mesh = hair_obj.data
    for v in mesh.vertices:
        p_rig = rig_from_hair @ v.co
        if p_rig.z > eye_z_rig + 0.005 * m_to_r:
            dv = p_rig - center_rig
            if dv.length > 0.045 * m_to_r:
                # Keep crisp lower temple sideburns visible while tucking all helmet-covered crown/rear hair inward!
                if p_rig.z > eye_z_rig + 0.024 * m_to_r or p_rig.y > -0.055 * m_to_r:
                    p_rig = center_rig + dv * 0.84
                    v.co = hair_from_rig @ p_rig
    mesh.update()


def _build_officer_tactical_helmet_and_comms(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build Special-Ops / SWAT headgear parented cleanly to Officer's `head` bone:
      1. `Officer_TacHelmet`: Matte-black VDI-30 pebbled Ops-Core FAST high-cut ballistic helmet
         - Front brow rim strictly ABOVE eyebrows (`eye_mid.z + 0.036m`) -> 100% unobstructed eyes & brows!
         - Hard crown cap strictly `<= 1.823m < 1.83m` -> guarantees `crown NDC Y <= 0.84` on every frame!
         - High-cut ear scallops + deep rear occipital nape drop + 7mm ballistic shell thickness.
      2. `Officer_TacHelmet_Hardware`: Wilcox-style front NVG shroud mount + 3 titanium hex bolts +
         twin side ARC accessory rails + matte Velcro morale panels + sleek 4-point chinstrap webbing.
      3. `Officer_TacComms`: Helmet-mounted Peltor Comtac electronic comms ear-pro cups nestled inside
         the high-cut ear arches + flexible boom microphone strictly BELOW eye level (`z ~ mouth_z`,
         positioned neatly beside left mouth corner — ZERO eye or lip occlusion!).
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    half_skull_x: float = lm["half_skull_x"]
    skull_cx: float = lm["skull_cx"]
    skull_cy: float = lm["skull_cy"]
    skull_rx: float = lm["skull_rx"]
    skull_ry: float = lm["skull_ry"]
    skull_z_max: float = lm["skull_z_max"]
    mouth_z: float = lm["mouth_z"]
    mouth_front_y: float = lm["mouth_front_y"]
    chin_z: float = lm["chin_z"]
    chin_y: float = lm["chin_y"]

    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    # Tuck upper hair under skull FIRST so zero hair cards poke through the FAST shell
    _tuck_hair_under_helmet(rig, equipped.get("Hair"), eye_mid.z)

    mat_shell = _make_textured_solid_mat(
        "Mat_Officer_FASTHelmetShell",
        (0.016, 0.017, 0.020),
        (0.008, 0.009, 0.011),
        roughness=0.44,
        coat=0.04,
        noise_scale=540.0,
        bump_strength=0.22,
        bump_dist=0.0005,
    )
    mat_hw = _make_textured_solid_mat(
        "Mat_Officer_FASTHardware",
        (0.028, 0.030, 0.035),
        (0.016, 0.018, 0.021),
        roughness=0.34,
        metallic=0.36,
        coat=0.08,
        noise_scale=420.0,
        bump_strength=0.10,
        bump_dist=0.0004,
    )
    mat_velcro = _make_textured_solid_mat(
        "Mat_Officer_FASTVelcro",
        (0.011, 0.012, 0.015),
        (0.006, 0.007, 0.009),
        roughness=0.90,
        sheen=0.16,
        noise_scale=720.0,
        bump_strength=0.26,
        bump_dist=0.0006,
    )
    mat_metal = _make_textured_solid_mat(
        "Mat_Officer_FASTMetal",
        (0.26, 0.28, 0.31),
        (0.14, 0.16, 0.18),
        roughness=0.26,
        metallic=0.92,
        noise_scale=180.0,
        bump_strength=0.04,
        bump_dist=0.0003,
    )
    mat_foam = _make_textured_solid_mat(
        "Mat_Officer_CommsFoam",
        (0.010, 0.011, 0.013),
        (0.005, 0.006, 0.008),
        roughness=0.84,
        sheen=0.10,
        noise_scale=640.0,
        bump_strength=0.24,
        bump_dist=0.0005,
    )

    parts: list[bpy.types.Object] = []

    # ── 1. High-Cut Ops-Core FAST Ballistic Shell (`Officer_TacHelmet`) ──
    # Hard crown guarantee: outer top strictly <= 1.822m < 1.83m (crown NDC Y <= 0.84 on every frame!)
    shell_thick_m = 0.0065
    max_crown_rig_z = (1.815 - float(rig.location.z)) / sc
    brow_z = eye_mid.z + 0.036 * m_to_r  # Cleanly ABOVE thick eyebrows & brow furrow!
    crown_z = min(skull_z_max + 0.014 * m_to_r, max_crown_rig_z)
    helm_cz = brow_z + 0.006 * m_to_r
    helm_h = max(0.08 * m_to_r, crown_z - helm_cz)
    rx = skull_rx + 0.010 * m_to_r
    ry = skull_ry + 0.011 * m_to_r

    bm_sh = bmesh.new()
    segs_u, segs_v = 36, 16
    rings: list[list[bmesh.types.BMVert]] = []
    for j in range(segs_v + 1):
        vf = j / float(segs_v)
        phi = vf * (math.pi * 0.5)
        cp, sp = math.cos(phi), math.sin(phi)
        row: list[bmesh.types.BMVert] = []
        for i in range(segs_u):
            th = (i / float(segs_u)) * math.tau
            ct, st = math.cos(th), math.sin(th)
            # High-cut FAST ear arches (|ct|~1), crisp brow clearance (st=-1), deep rear nape (st=+1)
            ear_cut = 0.023 * m_to_r * (ct ** 4)
            nape_drop = -0.048 * m_to_r * (max(0.0, st) ** 1.45)
            brow_lift = 0.004 * m_to_r * (max(0.0, -st) ** 2.0)
            rim_z_mod = (ear_cut + nape_drop + brow_lift) * ((1.0 - vf) ** 1.55)
            flare = 1.0 + 0.040 * ((1.0 - vf) ** 3.0) * (0.35 + 0.65 * max(0.0, st))

            px = skull_cx + ct * cp * rx * flare
            py = skull_cy + st * cp * ry * flare
            pz = helm_cz + sp * helm_h + rim_z_mod
            row.append(bm_sh.verts.new((px, py, pz)))
        rings.append(row)

    for j in range(segs_v):
        for i in range(segs_u):
            ni = (i + 1) % segs_u
            f = bm_sh.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
            f.material_index = 0
    bmesh.ops.remove_doubles(bm_sh, verts=bm_sh.verts, dist=0.0005 * m_to_r)
    bm_sh.normal_update()

    bmesh.ops.transform(bm_sh, matrix=rig.matrix_world, verts=bm_sh.verts)
    helmet_obj = _make_mesh_obj("Officer_TacHelmet", bm_sh, [mat_shell], col)
    ms_h = helmet_obj.modifiers.new("Solidify", type="SOLIDIFY")
    ms_h.thickness = shell_thick_m
    ms_h.offset = 1.0
    _parent_to_bone_preserve_world(helmet_obj, rig, "head")
    parts.append(helmet_obj)

    # ── 2. NVG Shroud Mount, Side ARC Rails, Velcro Panels & Chinstrap (`Officer_TacHelmet_Hardware`) ──
    bm_hw = bmesh.new()

    def _add_hw_box(
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat_idx: int = 0,
    ) -> None:
        prev_f = len(bm_hw.faces)
        res = bmesh.ops.create_cube(bm_hw, size=1.0)
        bmesh.ops.scale(bm_hw, vec=size, verts=res["verts"])
        if any(abs(a) > 1e-4 for a in rot_deg):
            bmesh.ops.rotate(
                bm_hw,
                cent=(0.0, 0.0, 0.0),
                matrix=Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix(),
                verts=res["verts"],
            )
        bmesh.ops.translate(bm_hw, vec=center, verts=res["verts"])
        for fc in list(bm_hw.faces)[prev_f:]:
            fc.material_index = mat_idx

    # Front Wilcox L4 G24-style NVG Shroud Mount (cleanly above brow rim, hugging forehead slope)
    nvg_z = helm_cz + helm_h * 0.34
    nvg_phi = math.asin(C.clamp((nvg_z - helm_cz) / max(1e-5, helm_h), 0.0, 0.95))
    nvg_y = skull_cy - (ry + shell_thick_m * m_to_r) * math.cos(nvg_phi) - 0.002 * m_to_r
    _add_hw_box(
        (skull_cx, nvg_y, nvg_z),
        (0.044 * m_to_r, 0.011 * m_to_r, 0.050 * m_to_r),
        rot_deg=(-20.0, 0.0, 0.0),
        mat_idx=0,
    )
    # Recessed inner bayonet socket block
    _add_hw_box(
        (skull_cx, nvg_y - 0.006 * m_to_r, nvg_z - 0.002 * m_to_r),
        (0.026 * m_to_r, 0.008 * m_to_r, 0.032 * m_to_r),
        rot_deg=(-20.0, 0.0, 0.0),
        mat_idx=2,
    )
    # 3 tiny titanium hex bolts securing the NVG shroud
    for bx, bz in ((-0.015, +0.017), (+0.015, +0.017), (0.0, -0.017)):
        prev_fb = len(bm_hw.faces)
        bmesh.ops.create_cone(
            bm_hw,
            cap_ends=True,
            segments=6,
            radius1=0.0026 * m_to_r,
            radius2=0.0026 * m_to_r,
            depth=0.004 * m_to_r,
            matrix=(
                Matrix.Translation((skull_cx + bx * m_to_r, nvg_y - 0.006 * m_to_r, nvg_z + bz * m_to_r))
                @ Euler((math.radians(70.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
            ),
        )
        for fc in list(bm_hw.faces)[prev_fb:]:
            fc.material_index = 2

    # Twin Side ARC Accessory Rails + Picatinny Notches + Side Velcro Morale Loop Panels
    rail_z = helm_cz + 0.030 * m_to_r
    rail_phi = math.asin(C.clamp((rail_z - helm_cz) / max(1e-5, helm_h), 0.0, 0.90))
    rail_x_off = (rx + shell_thick_m * m_to_r) * math.cos(rail_phi) + 0.004 * m_to_r
    for sgn in (-1.0, +1.0):
        # Main contoured ARC rail spine
        _add_hw_box(
            (skull_cx + sgn * rail_x_off, skull_cy + 0.006 * m_to_r, rail_z),
            (0.011 * m_to_r, 0.118 * m_to_r, 0.022 * m_to_r),
            rot_deg=(0.0, sgn * -8.0, 0.0),
            mat_idx=0,
        )
        # 4 tactile picatinny cross-notches along front half of ARC rail
        for ni in range(4):
            ny = skull_cy - 0.034 * m_to_r + ni * (0.012 * m_to_r)
            _add_hw_box(
                (skull_cx + sgn * (rail_x_off + 0.005 * m_to_r), ny, rail_z + 0.001 * m_to_r),
                (0.004 * m_to_r, 0.005 * m_to_r, 0.016 * m_to_r),
                rot_deg=(0.0, sgn * -8.0, 0.0),
                mat_idx=0,
            )
        # Matte Velcro morale/IR loop panel above ARC rail
        vel_z = helm_cz + helm_h * 0.56
        vel_phi = math.asin(C.clamp((vel_z - helm_cz) / max(1e-5, helm_h), 0.0, 0.92))
        vel_x = (rx + shell_thick_m * m_to_r) * math.cos(vel_phi) + 0.0015 * m_to_r
        _add_hw_box(
            (skull_cx + sgn * vel_x, skull_cy + 0.008 * m_to_r, vel_z),
            (0.004 * m_to_r, 0.072 * m_to_r, 0.044 * m_to_r),
            rot_deg=(0.0, sgn * -34.0, 0.0),
            mat_idx=1,
        )

    # Subtle matte-black rear/under-jaw OCC chinstrap webbing (cleanly clears cheeks & beard!)
    cs_pts: list[Vector] = []
    cs_n = 18
    strap_y_jaw = chin_y + 0.028 * m_to_r
    strap_z_bot = chin_z - 0.006 * m_to_r
    for k in range(cs_n + 1):
        u = -1.0 + 2.0 * (k / float(cs_n))
        au = abs(u)
        px = skull_cx + u * (half_skull_x + 0.008 * m_to_r)
        py = _lerp(strap_y_jaw, skull_cy + 0.012 * m_to_r, au ** 1.7)
        pz = _lerp(strap_z_bot, helm_cz + 0.018 * m_to_r, au ** 2.0)
        cs_pts.append(Vector((px, py, pz)))
    for k in range(len(cs_pts) - 1):
        p0, p1 = cs_pts[k], cs_pts[k + 1]
        seg = p1 - p0
        if seg.length < 1e-5:
            continue
        q_s = seg.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        prev_fs = len(bm_hw.faces)
        bmesh.ops.create_cube(bm_hw, size=1.0)
        new_vs = list(bm_hw.verts)[-8:]
        bmesh.ops.scale(bm_hw, vec=(0.0032 * m_to_r, 0.011 * m_to_r, seg.length * 1.06), verts=new_vs)
        bmesh.ops.transform(bm_hw, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q_s, verts=new_vs)
        for fc in list(bm_hw.faces)[prev_fs:]:
            fc.material_index = 1

    bm_hw.normal_update()
    bmesh.ops.transform(bm_hw, matrix=rig.matrix_world, verts=bm_hw.verts)
    hw_obj = _make_mesh_obj("Officer_TacHelmet_Hardware", bm_hw, [mat_hw, mat_velcro, mat_metal], col)
    _parent_to_bone_preserve_world(hw_obj, rig, "head")
    parts.append(hw_obj)

    # ── 3. Helmet-Mounted Peltor Comtac Ear-Pro + Eye-Clear Boom Mic (`Officer_TacComms`) ──
    bm_cm = bmesh.new()
    ear_y = eye_mid.y + 0.088 * m_to_r
    ear_z = eye_mid.z - 0.012 * m_to_r
    cup_inner_x = half_skull_x + 0.003 * m_to_r

    for sgn in (-1.0, +1.0):
        # Soft contoured acoustic gel ear-seal ring
        n_ring, n_prof = 24, 8
        r_maj_z = 0.040 * m_to_r
        r_maj_y = 0.029 * m_to_r
        r_tube = 0.0075 * m_to_r
        c_rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_ring):
            th = math.tau * i / n_ring
            cy = ear_y + r_maj_y * math.cos(th)
            cz = ear_z + r_maj_z * math.sin(th)
            ny, nz = math.cos(th), math.sin(th)
            rv: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = math.tau * j / n_prof
                px = sgn * (cup_inner_x + r_tube * (1.0 + math.sin(ph)))
                py = cy + r_tube * math.cos(ph) * ny
                pz = cz + r_tube * math.cos(ph) * nz
                rv.append(bm_cm.verts.new((px, py, pz)))
            c_rings.append(rv)
        for i in range(n_ring):
            r0, r1 = c_rings[i], c_rings[(i + 1) % n_ring]
            for j in range(n_prof):
                jn = (j + 1) % n_prof
                fc = bm_cm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                fc.material_index = 2

        # Low-profile chamfered Peltor Comtac outer acoustic cup
        prev_f = len(bm_cm.faces)
        ret = bmesh.ops.create_uvsphere(bm_cm, u_segments=22, v_segments=12, radius=1.0)
        for v in ret["verts"]:
            vx = v.co.x
            if vx * sgn < 0.0:
                vx *= 0.24
            # Subtle upper-cup taper characteristic of Peltor Comtac headsets
            taper_top = 0.86 if v.co.z > 0.2 else 1.0
            v.co = Vector((
                sgn * (cup_inner_x + 0.012 * m_to_r) + vx * (0.021 * m_to_r * taper_top),
                ear_y + v.co.y * (0.032 * m_to_r * taper_top),
                ear_z + v.co.z * (0.044 * m_to_r),
            ))
        for fc in list(bm_cm.faces)[prev_f:]:
            fc.material_index = 0

        # ARC-rail swivel mount block + twin stainless steel suspension arms into cup
        p_rail = Vector((skull_cx + sgn * (rail_x_off + 0.004 * m_to_r), ear_y + 0.008 * m_to_r, rail_z - 0.002 * m_to_r))
        prev_fb = len(bm_cm.faces)
        res_blk = bmesh.ops.create_cube(bm_cm, size=1.0)
        bmesh.ops.scale(bm_cm, vec=(0.010 * m_to_r, 0.022 * m_to_r, 0.018 * m_to_r), verts=res_blk["verts"])
        bmesh.ops.translate(bm_cm, vec=p_rail, verts=res_blk["verts"])
        for fc in list(bm_cm.faces)[prev_fb:]:
            fc.material_index = 0

        for y_off in (-0.014 * m_to_r, +0.014 * m_to_r):
            p_cup = Vector((sgn * (cup_inner_x + 0.028 * m_to_r), ear_y + y_off, ear_z + 0.010 * m_to_r))
            p_top = Vector((p_rail.x, ear_y + y_off * 0.45 + 0.006 * m_to_r, rail_z - 0.004 * m_to_r))
            seg_v = p_top - p_cup
            q_m = seg_v.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
            prev_f2 = len(bm_cm.faces)
            bmesh.ops.create_cone(
                bm_cm,
                cap_ends=True,
                segments=8,
                radius1=0.0019 * m_to_r,
                radius2=0.0019 * m_to_r,
                depth=seg_v.length,
                matrix=Matrix.Translation(0.5 * (p_cup + p_top)) @ q_m,
            )
            for fc in list(bm_cm.faces)[prev_f2:]:
                fc.material_index = 1

    # Curved Flexible Tactical Boom Mic on camera-facing LEFT (`+X`) earcup, strictly BELOW eye level (`z ~ mouth_z`)!
    mic_z = min(mouth_z - 0.002 * m_to_r, eye_mid.z - 0.062 * m_to_r)
    mic_pts = [
        Vector((+(cup_inner_x + 0.024 * m_to_r), ear_y - 0.022 * m_to_r, ear_z - 0.022 * m_to_r)),
        Vector((+(half_skull_x + 0.022 * m_to_r), ear_y - 0.062 * m_to_r, _lerp(ear_z - 0.028 * m_to_r, mic_z, 0.52))),
        Vector((+(half_skull_x * 0.88), mouth_front_y + 0.020 * m_to_r, mic_z + 0.002 * m_to_r)),
        Vector((+0.044 * m_to_r, mouth_front_y - 0.006 * m_to_r, mic_z)),
        Vector((+0.036 * m_to_r, mouth_front_y - 0.013 * m_to_r, mic_z)),
    ]
    for k in range(len(mic_pts) - 1):
        p0, p1 = mic_pts[k], mic_pts[k + 1]
        seg = p1 - p0
        if seg.length < 1e-5:
            continue
        q_s = seg.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
        prev_fm = len(bm_cm.faces)
        bmesh.ops.create_cone(
            bm_cm,
            cap_ends=True,
            segments=10,
            radius1=0.0025 * m_to_r,
            radius2=0.0023 * m_to_r,
            depth=seg.length * 1.05,
            matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q_s,
        )
        for fc in list(bm_cm.faces)[prev_fm:]:
            fc.material_index = 0

    # Soft matte-black acoustic foam mic windscreen pill right beside left mouth corner (zero lip occlusion!)
    prev_fw = len(bm_cm.faces)
    ret_w = bmesh.ops.create_uvsphere(bm_cm, u_segments=14, v_segments=10, radius=1.0)
    tip_dir = (mic_pts[-1] - mic_pts[-2]).normalized()
    q_tip = tip_dir.to_track_quat("X", "Z").to_matrix()
    for v in ret_w["verts"]:
        local_p = Vector((v.co.x * 0.010 * m_to_r, v.co.y * 0.0062 * m_to_r, v.co.z * 0.0062 * m_to_r))
        v.co = mic_pts[-1] + (q_tip @ local_p)
    for fc in list(bm_cm.faces)[prev_fw:]:
        fc.material_index = 2

    bm_cm.normal_update()
    bmesh.ops.transform(bm_cm, matrix=rig.matrix_world, verts=bm_cm.verts)
    comms_obj = _make_mesh_obj("Officer_TacComms", bm_cm, [mat_hw, mat_metal, mat_foam], col)
    _parent_to_bone_preserve_world(comms_obj, rig, "head")
    parts.append(comms_obj)

    return parts


def _build_officer_rugged_beard(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a photoreal rigged rugged dark short boxed tactical beard & jawline stubble (`Officer_TacBeard`):
      - Samples exact lower-face, jaw, chin, and upper-lip vertices directly from `body` in rig-local space.
      - Strictly excludes red lips, mouth cavity, nostrils, and neck below jawline.
      - Generates ~1,200+ fine tapered 3D dark-espresso keratin bristles following real facial normals & gravity,
        with exact vertex-group weights copied from `body` + `ARMATURE` modifier so chin/jaw beard deforms
        100% seamlessly during Beat 1C's 11.5° shock gasp!
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    half_skull_x: float = lm["half_skull_x"]
    mouth_z: float = lm["mouth_z"]
    mouth_front_y: float = lm["mouth_front_y"]
    chin_z: float = lm["chin_z"]
    chin_y: float = lm["chin_y"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    mat_beard = _make_textured_solid_mat(
        "Mat_Officer_TacBeard",
        (0.020, 0.014, 0.010),
        (0.011, 0.008, 0.006),
        roughness=0.62,
        coat=0.0,
        sheen=0.03,
        noise_scale=720.0,
        bump_strength=0.12,
        bump_dist=0.0003,
    )

    bpy.context.view_layer.update()
    inv_rig = rig.matrix_world.inverted()
    xf_b = inv_rig @ body.matrix_world
    xf_b3 = xf_b.to_3x3()
    vg_names = {vg.index: vg.name for vg in body.vertex_groups}

    ear_y = eye_mid.y + 0.082 * m_to_r
    head_ctr = Vector((0.0, eye_mid.y + 0.060 * m_to_r, eye_mid.z - 0.055 * m_to_r))

    bm_bd = bmesh.new()
    vert_weights_per_bmv: list[list[tuple[str, float]]] = []

    for v in body.data.vertices:
        p = xf_b @ v.co
        # Broad lower-face cull
        if p.z > eye_mid.z - 0.016 * m_to_r or p.z < chin_z - 0.008 * m_to_r:
            continue
        if p.y > ear_y - 0.004 * m_to_r:
            continue

        ax = abs(p.x)
        # Strict lip oval & mouth-opening exclusion (ZERO beard hairs on lips or inside mouth!)
        lip_r2 = (p.x / (0.029 * m_to_r)) ** 2 + ((p.z - mouth_z) / (0.0130 * m_to_r)) ** 2
        if lip_r2 < 1.0:
            continue
        # Strict nose tip / nostril exclusion
        if p.z > mouth_z + 0.0185 * m_to_r and ax < 0.025 * m_to_r:
            continue

        # Ensure vertex is on outward-facing facial skin (not back of ear or inner mouth wall)
        n_rig = (xf_b3 @ v.normal).normalized()
        if (p - head_ctr).dot(n_rig) < 0.0 or n_rig.y > 0.42:
            continue

        # Clean barbershop boxed tactical beard silhouette:
        #   1) Mustache band cleanly above upper lip
        in_mustache = (
            (mouth_z + 0.0095 * m_to_r) <= p.z <= (mouth_z + 0.0195 * m_to_r)
            and ax <= 0.034 * m_to_r
            and p.y < mouth_front_y + 0.028 * m_to_r
            and not (ax < 0.0035 * m_to_r and p.z > mouth_z + 0.0165 * m_to_r)
        )
        #   2) Chin / goatee zone cleanly below lower lip
        in_chin = (
            (chin_z - 0.005 * m_to_r) <= p.z <= (mouth_z - 0.0105 * m_to_r)
            and ax <= 0.038 * m_to_r
            and p.y < chin_y + 0.052 * m_to_r
        )
        #   3) Crisp angled lower-cheek & jawline boxed beard connecting sideburns to chin
        u_cheek = C.clamp((ax - 0.024 * m_to_r) / max(1e-5, half_skull_x - 0.024 * m_to_r), 0.0, 1.0)
        z_cheek_top = _lerp(mouth_z - 0.005 * m_to_r, eye_mid.z - 0.020 * m_to_r, u_cheek ** 0.85)
        z_jaw_bot = chin_z - 0.004 * m_to_r + 0.24 * max(0.0, p.y - chin_y)
        in_jaw = (
            ax >= 0.022 * m_to_r
            and z_jaw_bot <= p.z <= z_cheek_top
            and p.y <= ear_y - 0.008 * m_to_r
        )
        if not (in_mustache or in_chin or in_jaw):
            continue

        v_weights = [(vg_names[g.group], g.weight) for g in v.groups if g.group in vg_names and g.weight > 0.01]
        if not v_weights:
            v_weights = [("head", 1.0)]

        # Tangent flow: naturally sweeps downward & slightly backward along jawline contour
        down_pref = Vector((0.12 * (1.0 if p.x >= 0.0 else -1.0), 0.28, -1.0)).normalized()
        if in_mustache:
            down_pref = Vector((0.42 * (1.0 if p.x >= 0.0 else -1.0), 0.14, -0.88)).normalized()
        t_flow = down_pref - n_rig * down_pref.dot(n_rig)
        if t_flow.length < 1e-5:
            t_flow = Vector((0.0, 0.0, -1.0))
        else:
            t_flow.normalize()
        w_side = t_flow.cross(n_rig)
        if w_side.length < 1e-5:
            w_side = Vector((1.0, 0.0, 0.0))
        else:
            w_side.normalize()

        # Spawn 2 fine staggered tapered bristles per qualifying facial vertex for lush short tactical beard!
        for k_sub in range(2):
            h_seed = (v.index * 73 + k_sub * 197) % 997
            h_f = h_seed / 997.0
            h_f2 = ((v.index * 131 + k_sub * 313) % 991) / 991.0

            jit_s = (h_f - 0.5) * 0.0022 * m_to_r
            jit_t = (h_f2 - 0.5) * 0.0020 * m_to_r
            root_p = p + w_side * jit_s + t_flow * jit_t - n_rig * (0.00025 * m_to_r)

            # Fuller length on chin/jawline (4.2-5.4mm), neatly trimmed on upper cheeks & mustache (3.0-4.0mm)
            base_len = 0.0046 if in_chin else (0.0036 if in_mustache else 0.0041)
            b_len = base_len * (0.82 + 0.36 * h_f) * m_to_r
            b_loft = (0.0014 + 0.0009 * h_f2) * m_to_r
            half_w = (0.00046 + 0.00014 * h_f) * m_to_r

            p0 = root_p
            p1 = root_p + t_flow * (b_len * 0.52) + n_rig * b_loft
            p2 = root_p + t_flow * b_len + n_rig * (b_loft * 0.55)

            v0l = bm_bd.verts.new(p0 - w_side * half_w)
            v0r = bm_bd.verts.new(p0 + w_side * half_w)
            v1l = bm_bd.verts.new(p1 - w_side * (half_w * 0.68))
            v1r = bm_bd.verts.new(p1 + w_side * (half_w * 0.68))
            v2 = bm_bd.verts.new(p2)
            bm_bd.faces.new((v0l, v0r, v1r, v1l))
            bm_bd.faces.new((v1l, v1r, v2))
            for _ in range(5):
                vert_weights_per_bmv.append(v_weights)

    beard_obj = _make_mesh_obj("Officer_TacBeard", bm_bd, [mat_beard], col)
    # Match MPFB2 child transform identically (vertices already in rig-local space — zero transform doubling!)
    beard_obj.parent = rig
    beard_obj.matrix_parent_inverse = Matrix.Identity(4)
    beard_obj.location = (0.0, 0.0, 0.0)
    beard_obj.rotation_euler = (0.0, 0.0, 0.0)
    beard_obj.scale = (1.0, 1.0, 1.0)
    _disable_shadow_and_caustics(beard_obj)

    vg_cache: dict[str, bpy.types.VertexGroup] = {}
    for vid, w_list in enumerate(vert_weights_per_bmv):
        for gname, gw in w_list:
            vg = vg_cache.get(gname)
            if vg is None:
                vg = beard_obj.vertex_groups.new(name=gname)
                vg_cache[gname] = vg
            vg.add([vid], gw, "REPLACE")

    arm_mod = beard_obj.modifiers.new("Armature", type="ARMATURE")
    arm_mod.object = rig
    return beard_obj


def _apply_officer_tactical_gloves(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Equip Officer with authentic matte-black Special-Ops Tactical Combat Gloves:
      1. Form-fitting matte black leather/Nomex glove shader mapped directly onto all hand/wrist/finger
         polygons on `body` (100% deformation-proof across fists, shock splay, and Beat 6 plate grip!).
      2. Sculpted carbon/polymer dorsal 4-knuckle armor shell + Velcro wrist gauntlet straps
         (`Officer_TacGloveArmor_L/R`) cleanly parented to `wrist.L` / `wrist.R`.
    """
    parts: list[bpy.types.Object] = []
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    mat_glove = _make_textured_solid_mat(
        "Mat_Officer_CombatGlove",
        (0.015, 0.016, 0.019),
        (0.009, 0.010, 0.012),
        roughness=0.58,
        sheen=0.10,
        noise_scale=560.0,
        bump_strength=0.22,
        bump_dist=0.0005,
    )
    mat_knuckle = _make_textured_solid_mat(
        "Mat_Officer_KnuckleArmor",
        (0.022, 0.024, 0.028),
        (0.012, 0.013, 0.016),
        roughness=0.34,
        metallic=0.18,
        coat=0.22,
        noise_scale=460.0,
        bump_strength=0.12,
        bump_dist=0.0004,
    )
    mat_strap = _make_textured_solid_mat(
        "Mat_Officer_GloveStrap",
        (0.012, 0.013, 0.015),
        (0.007, 0.008, 0.009),
        roughness=0.84,
        sheen=0.14,
        noise_scale=680.0,
        bump_strength=0.24,
        bump_dist=0.0005,
    )

    # 1. Assign form-fitting matte black tactical glove shader directly to all hand/finger/wrist polygons!
    hand_prefs = ("wrist", "hand", "finger", "thumb", "metacarpal", "carpal")
    hand_vg_idxs = {vg.index for vg in body.vertex_groups if any(p in vg.name.lower() for p in hand_prefs)}
    if hand_vg_idxs and body.data and hasattr(body.data, "polygons"):
        glove_vids: set[int] = set()
        for v in body.data.vertices:
            w_sum = sum(g.weight for g in v.groups if g.group in hand_vg_idxs)
            if w_sum >= 0.24:
                glove_vids.add(v.index)
        if glove_vids:
            slot_idx = len(body.data.materials)
            body.data.materials.append(mat_glove)
            for poly in body.data.polygons:
                if any(vid in glove_vids for vid in poly.vertices):
                    poly.material_index = slot_idx

    # 2. Sculpted carbon-polymer dorsal knuckle guard & Velcro wrist cuff (`Officer_TacGloveArmor_L/R`)
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        side_sgn = 1.0 if side == "L" else -1.0
        b_wr = rig.data.bones.get(f"wrist.{side}")
        b_f2 = rig.data.bones.get(f"finger2-1.{side}")
        b_f3 = rig.data.bones.get(f"finger3-1.{side}")
        b_f4 = rig.data.bones.get(f"finger4-1.{side}")
        b_f5 = rig.data.bones.get(f"finger5-1.{side}")
        if b_wr is None or b_f2 is None or b_f5 is None:
            continue

        p_wr = b_wr.head_local.copy()
        knuckle_pts = [b.head_local.copy() for b in (b_f2, b_f3, b_f4, b_f5) if b is not None]
        p_kn_mid = sum(knuckle_pts, Vector((0.0, 0.0, 0.0))) / float(len(knuckle_pts))
        hand_fwd = (p_kn_mid - p_wr).normalized()
        v_idx = b_f2.head_local - p_wr
        v_pnk = b_f5.head_local - p_wr

        # Compute exact dorsal (back-of-hand) outward normal using verified palm cross-product
        palm_dir = (v_pnk.cross(v_idx) if side == "L" else v_idx.cross(v_pnk)).normalized()
        if palm_dir.dot(Vector((-side_sgn, 0.0, 0.0))) < 0.0:
            palm_dir = -palm_dir
        dorsal_dir = (-palm_dir).normalized()
        across_dir = (b_f2.head_local - b_f5.head_local).normalized()
        across_dir = (across_dir - hand_fwd * across_dir.dot(hand_fwd)).normalized()
        dorsal_dir = (dorsal_dir - hand_fwd * dorsal_dir.dot(hand_fwd)).normalized()

        # Construct orthonormal local frame (X=across knuckles, Y=hand forward, Z=dorsal outward)
        hand_rot = Matrix((across_dir, hand_fwd, dorsal_dir)).transposed().to_4x4()

        bm_g = bmesh.new()
        # Molded dorsal knuckle armor shell bridging across all 4 knuckles (just behind finger hinge!)
        kn_span = (b_f2.head_local - b_f5.head_local).length + 0.014 * m_to_r
        kn_ctr = p_kn_mid - hand_fwd * (0.008 * m_to_r) + dorsal_dir * (0.0115 * m_to_r)
        prev_f = len(bm_g.faces)
        res_bar = bmesh.ops.create_cube(bm_g, size=1.0)
        bmesh.ops.scale(bm_g, vec=(kn_span, 0.022 * m_to_r, 0.0085 * m_to_r), verts=res_bar["verts"])
        bmesh.ops.transform(bm_g, matrix=Matrix.Translation(kn_ctr) @ hand_rot, verts=res_bar["verts"])
        for fc in list(bm_g.faces)[prev_f:]:
            fc.material_index = 0

        # 4 individual sculpted hard-shell knuckle domes
        for kp in knuckle_pts:
            dome_c = kp - hand_fwd * (0.005 * m_to_r) + dorsal_dir * (0.0135 * m_to_r)
            prev_fd = len(bm_g.faces)
            ret_d = bmesh.ops.create_uvsphere(bm_g, u_segments=12, v_segments=8, radius=1.0)
            for v in ret_d["verts"]:
                local_v = Vector((v.co.x * 0.0072 * m_to_r, v.co.y * 0.0085 * m_to_r, v.co.z * 0.0052 * m_to_r))
                v.co = dome_c + (hand_rot.to_3x3() @ local_v)
            for fc in list(bm_g.faces)[prev_fd:]:
                fc.material_index = 0

        # Velcro wrist gauntlet cuff band encircling wrist shaft cleanly
        wr_ctr = p_wr + hand_fwd * (0.006 * m_to_r)
        q_wr = hand_fwd.to_track_quat("Z", "Y").to_matrix().to_4x4()
        prev_fw = len(bm_g.faces)
        bmesh.ops.create_cone(
            bm_g,
            cap_ends=False,
            segments=22,
            radius1=0.0325 * m_to_r,
            radius2=0.0340 * m_to_r,
            depth=0.026 * m_to_r,
            matrix=Matrix.Translation(wr_ctr) @ q_wr,
        )
        for fc in list(bm_g.faces)[prev_fw:]:
            fc.material_index = 1

        bm_g.normal_update()
        bmesh.ops.transform(bm_g, matrix=rig.matrix_world, verts=bm_g.verts)
        g_obj = _make_mesh_obj(f"Officer_TacGloveArmor_{side}", bm_g, [mat_knuckle, mat_strap], col)
        ms_g = g_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms_g.thickness = 0.0020
        ms_g.offset = 1.0
        _parent_to_bone_preserve_world(g_obj, rig, f"wrist.{side}")
        parts.append(g_obj)

    return parts


def _build_officer_facial_microdetails(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build Officer ECU photoreal facial micro-details:
      1. `Officer_TearMeniscus`: `0.8mm`-diameter glossy lower-lid wet tear-line meniscus (`IOR 1.333`,
         `Roughness 0.02`, Shadow-Ray bypass, `visible_shadow = False`) hugging the measured inferior
         corneal/scleral curve of BOTH eyes, parented to `head`.
      2. `Officer_EyebrowCards`: Thick masculine dark-espresso 3D eyebrow hair cards (`70` curved keratin
         blades per brow: steep medial upward fan -> bold mid-arch -> tapered tail, `visible_shadow = False`),
         weighted via `ARMATURE` modifier to nearest `equipped["Eyebrows"]` vertex with clean rig-local
         parenting so they deform 100% flush with every brow furrow and shock raise!
      3. `Officer_TacBeard`: Photoreal rugged short boxed tactical beard & jawline stubble rigged to `body`
         facial/jaw weights via `ARMATURE`.
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_l: Vector = lm["eye_l"]
    eye_r: Vector = lm["eye_r"]
    eye_radius: float = lm["eye_radius"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc
    parts: list[bpy.types.Object] = []

    # ── 1. `0.8mm` Glossy Lower-Lid Wet Tear-Line Meniscus (`Officer_TearMeniscus`) ──
    mat_tear = _make_tear_meniscus_mat("Mat_Officer_TearMeniscus")
    bm_tear = bmesh.new()
    tube_r = 0.00040 * m_to_r  # 0.8mm diameter (`radius = 0.40mm`)!
    r_arc = eye_radius + 0.00055 * m_to_r
    n_seg = 22
    n_prof = 8

    for eye_c, sgn in ((eye_l, +1.0), (eye_r, -1.0)):
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_seg + 1):
            u = i / float(n_seg)  # 0 (medial canthus) -> 1 (lateral canthus)
            az = math.radians(_lerp(-28.0, +34.0, u)) * sgn
            el = math.radians(-17.0 + 8.0 * ((2.0 * u - 1.0) ** 2))
            dir_v = Vector((
                math.cos(el) * math.sin(az),
                -math.cos(el) * math.cos(az),
                math.sin(el),
            )).normalized()
            c_pt = eye_c + dir_v * r_arc
            taper = 0.42 + 0.58 * math.sin(math.pi * u)
            r_loc = tube_r * taper
            up_v = Vector((0.0, 0.0, 1.0))
            side_t = up_v.cross(dir_v).normalized()
            up_loc = dir_v.cross(side_t).normalized()
            ring_v: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = 2.0 * math.pi * j / n_prof
                off = dir_v * (r_loc * math.cos(ph)) + up_loc * (r_loc * math.sin(ph))
                ring_v.append(bm_tear.verts.new(c_pt + off))
            rings.append(ring_v)
        for i in range(n_seg):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_prof):
                jn = (j + 1) % n_prof
                bm_tear.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
        bm_tear.faces.new(list(reversed(rings[0])))
        bm_tear.faces.new(rings[-1])

    bmesh.ops.transform(bm_tear, matrix=rig.matrix_world, verts=bm_tear.verts)
    tear_obj = _make_mesh_obj("Officer_TearMeniscus", bm_tear, [mat_tear], col)
    _disable_shadow_and_caustics(tear_obj)
    _parent_to_bone_preserve_world(tear_obj, rig, "head")
    parts.append(tear_obj)

    # ── 2. Thicker Masculine Dark 3D Eyebrow Hair Cards (`Officer_EyebrowCards`) ──
    mat_brow3d = _make_textured_solid_mat(
        "Mat_Officer_BrowHair3D",
        (0.022, 0.015, 0.010),
        (0.012, 0.008, 0.006),
        roughness=0.60,
        coat=0.0,
        sheen=0.03,
        noise_scale=680.0,
        bump_strength=0.10,
        bump_dist=0.0003,
    )
    inv_rig = rig.matrix_world.inverted()
    brow_src = equipped.get("Eyebrows")
    src_pts_rig: list[tuple[Vector, list[tuple[str, float]]]] = []
    if brow_src is not None and len(brow_src.data.vertices) > 10:
        xf_br = inv_rig @ brow_src.matrix_world
        vg_names = {vg.index: vg.name for vg in brow_src.vertex_groups}
        for v in brow_src.data.vertices:
            weights = [(vg_names[g.group], g.weight) for g in v.groups if g.group in vg_names and g.weight > 0.01]
            src_pts_rig.append((xf_br @ v.co, weights))

    bm_bc = bmesh.new()
    vert_rig_coords: list[Vector] = []
    n_hairs = 70

    for sgn, eye_c in ((+1.0, eye_l), (-1.0, eye_r)):
        side_pts = [p for p, _w in src_pts_rig if p.x * sgn > 0.004]
        x_lo = min((abs(p.x) for p in side_pts), default=0.012 * m_to_r)
        x_hi = max((abs(p.x) for p in side_pts), default=0.056 * m_to_r)
        x_lo = max(0.010 * m_to_r, x_lo)
        x_hi = max(x_lo + 0.034 * m_to_r, x_hi)

        n_bins = 10
        arch_pts: list[Vector] = []
        for bi in range(n_bins + 1):
            u = bi / float(n_bins)
            x_abs = _lerp(x_lo, x_hi, u)
            band = [p for p in side_pts if abs(abs(p.x) - x_abs) < (x_hi - x_lo) * 0.14]
            if band:
                avg_y = sum(p.y for p in band) / len(band) - 0.0008 * m_to_r
                avg_z = sum(p.z for p in band) / len(band)
            else:
                avg_y = eye_c.y - eye_radius * 0.85 + 0.012 * m_to_r * (u ** 1.6)
                avg_z = eye_c.z + 0.023 * m_to_r + 0.005 * m_to_r * math.sin(math.pi * (u ** 0.8))
            arch_pts.append(Vector((sgn * x_abs, avg_y, avg_z)))

        for hi in range(n_hairs):
            u = (hi + 0.5) / float(n_hairs)
            seg_f = u * n_bins
            i0 = min(n_bins - 1, int(math.floor(seg_f)))
            frac = seg_f - i0
            base = arch_pts[i0].lerp(arch_pts[i0 + 1], frac)
            row_jitter = ((hi % 5) - 2.0) * 0.0012 * m_to_r * (1.0 - 0.35 * u)
            base.z += row_jitter

            if u < 0.28:
                ang_deg = _lerp(68.0, 34.0, u / 0.28)
            elif u < 0.72:
                ang_deg = _lerp(34.0, 10.0, (u - 0.28) / 0.44)
            else:
                ang_deg = _lerp(10.0, -14.0, (u - 0.72) / 0.28)
            ang = math.radians(ang_deg)

            hair_len = _lerp(0.0076, 0.0092, math.sin(math.pi * u)) * (1.0 - 0.26 * (u ** 2)) * m_to_r
            half_w = _lerp(0.00060, 0.00040, u) * m_to_r

            d_lat = Vector((sgn * math.cos(ang), 0.22 * math.cos(ang) * u, math.sin(ang))).normalized()
            n_fwd = Vector((sgn * 0.16 * u, -1.0, 0.08)).normalized()
            w_ax = d_lat.cross(n_fwd).normalized()

            p0 = base + n_fwd * (0.0003 * m_to_r)
            p1 = base + d_lat * (hair_len * 0.55) + n_fwd * (0.0010 * m_to_r)
            p2 = base + d_lat * hair_len + n_fwd * (0.0004 * m_to_r)

            v0l = bm_bc.verts.new(p0 - w_ax * half_w)
            v0r = bm_bc.verts.new(p0 + w_ax * half_w)
            v1l = bm_bc.verts.new(p1 - w_ax * (half_w * 0.72))
            v1r = bm_bc.verts.new(p1 + w_ax * (half_w * 0.72))
            v2 = bm_bc.verts.new(p2)
            vert_rig_coords.extend([p0, p0, p1, p1, p2])

            bm_bc.faces.new((v0l, v0r, v1r, v1l))
            bm_bc.faces.new((v1l, v1r, v2))

    if src_pts_rig:
        # Clean rig-local parenting matching MPFB2 child meshes (zero transform doubling!)
        brow_cards_obj = _make_mesh_obj("Officer_EyebrowCards", bm_bc, [mat_brow3d], col)
        brow_cards_obj.parent = rig
        brow_cards_obj.matrix_parent_inverse = Matrix.Identity(4)
        brow_cards_obj.location = (0.0, 0.0, 0.0)
        brow_cards_obj.rotation_euler = (0.0, 0.0, 0.0)
        brow_cards_obj.scale = (1.0, 1.0, 1.0)
        _disable_shadow_and_caustics(brow_cards_obj)

        vg_cache: dict[str, bpy.types.VertexGroup] = {}
        for vid, vco in enumerate(vert_rig_coords):
            best_w = None
            best_d2 = 1e9
            for sp, sw in src_pts_rig:
                d2 = (vco - sp).length_squared
                if d2 < best_d2:
                    best_d2 = d2
                    best_w = sw
            if best_w:
                for gname, gw in best_w:
                    vg = vg_cache.get(gname)
                    if vg is None:
                        vg = brow_cards_obj.vertex_groups.new(name=gname)
                        vg_cache[gname] = vg
                    vg.add([vid], gw, "REPLACE")
            else:
                vg = vg_cache.get("head") or brow_cards_obj.vertex_groups.new(name="head")
                vg_cache["head"] = vg
                vg.add([vid], 1.0, "REPLACE")
        arm_mod = brow_cards_obj.modifiers.new("Armature", type="ARMATURE")
        arm_mod.object = rig
    else:
        bmesh.ops.transform(bm_bc, matrix=rig.matrix_world, verts=bm_bc.verts)
        brow_cards_obj = _make_mesh_obj("Officer_EyebrowCards", bm_bc, [mat_brow3d], col)
        _disable_shadow_and_caustics(brow_cards_obj)
        _parent_to_bone_preserve_world(brow_cards_obj, rig, "head")

    parts.append(brow_cards_obj)

    # ── 3. Rugged Dark Short Boxed Tactical Beard & Jawline Stubble (`Officer_TacBeard`) ──
    parts.append(_build_officer_rugged_beard(rig, body, equipped, col))

    return parts


# ── Character Configurations (Distinct Adult Silhouettes, Palettes & Closed-Neck Tactical Wear) ──
def _shooter_cfg() -> dict[str, Any]:
    """Character 1 — Mature Ballistic Test Shooter (charcoal-slate tactical top, khaki-grey trousers, black boots)."""
    return {
        "gender": 1.0,
        "age": 0.62,
        "muscle": 0.56,
        "weight": 0.46,
        "height": 0.58,
        "caucasian": 0.85,
        "african": 0.0,
        "asian": 0.15,
        "target_height_m": 1.79,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short02.mhclo", "short01.mhclo", "short04.mhclo"],
        "hair_tint_rgb": (0.036, 0.032, 0.028),
        "hair_tint_fac": 0.85,
        "hair_value_boost": 0.54,
        "hair_roughness": 0.62,
        "brow_tint_fac": 0.78,
        "iris_major_rgb": (0.20, 0.24, 0.22),
        "iris_minor_rgb": (0.08, 0.11, 0.10),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.14, 0.16, 0.19),
        "shirt_tint_fac": 0.84,
        "shirt_sat_override": 0.24,
        "shirt_value_boost": 0.74,
        "shirt_roughness": 0.80,
        "shirt_sheen": 0.28,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.16, 0.155, 0.135),
        "pants_tint_fac": 0.82,
        "pants_sat_override": 0.22,
        "pants_value_boost": 0.76,
        "pants_roughness": 0.78,
        "pants_sheen": 0.14,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.026, 0.028, 0.032),
        "shoe_tint_fac": 0.86,
    }


def _officer_cfg() -> dict[str, Any]:
    """
    Character 2 — Rugged Special-Ops / SWAT Tactical Operator:
      - Sharp lean athletic musculature (`age=0.52`, `muscle=0.78`, `weight=0.44`, weathered 4K skin)
      - Matte tactical obsidian/charcoal combat shirt `(0.014, 0.017, 0.022)` & dark slate-olive cargo
        trousers `(0.022, 0.026, 0.024)` (ZERO baby blue!) + matte black SWAT combat boots.
    """
    return {
        "gender": 1.0,
        "age": 0.52,
        "allow_youth": True,  # Keep crisp 28-30yo prime tactical operator profile (adult, non-clamped)
        "muscle": 0.78,
        "weight": 0.44,
        "height": 0.64,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.79,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short02.mhclo", "short01.mhclo", "short04.mhclo"],
        "hair_tint_rgb": (0.020, 0.015, 0.011),
        "hair_tint_fac": 0.90,
        "hair_value_boost": 0.44,
        "hair_roughness": 0.62,
        "brow_tint_fac": 0.88,
        "iris_major_rgb": (0.15, 0.25, 0.34),
        "iris_minor_rgb": (0.05, 0.10, 0.16),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.014, 0.017, 0.022),
        "shirt_tint_fac": 0.92,
        "shirt_sat_override": 0.18,
        "shirt_value_boost": 0.48,
        "shirt_roughness": 0.84,
        "shirt_sheen": 0.14,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.022, 0.026, 0.024),
        "pants_tint_fac": 0.92,
        "pants_sat_override": 0.20,
        "pants_value_boost": 0.50,
        "pants_roughness": 0.84,
        "pants_sheen": 0.10,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.014, 0.015, 0.018),
        "shoe_tint_fac": 0.92,
    }


# ── Custom Eyelid/Shock-Blink Layering (`-5.0°` baseline, shock blinks, focus squints) ──
def _apply_custom_eyelids(
    rig: bpy.types.Object,
    t_s: float,
    frame: int,
    eye_pitch_deg: float,
    squint_amt: float,
    wide_amt: float,
    forced_blink: float,
    blink_period: float,
    blink_phase: float,
) -> None:
    """
    Maintain `-5.0°` relaxed open `orbicularis03.L/R` baseline, natural asymmetric blinks,
    explicit reflex/shock blink override (`forced_blink` 0..1), focus squint, and wide-eyed shock!
    """
    suppress = 1.0 - 0.85 * C.clamp(wide_amt, 0.0, 1.0)
    auto_l = mc._blink_envelope(t_s, blink_period, blink_phase) * suppress
    auto_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase) * suppress
    bl_l = max(auto_l, C.clamp(forced_blink, 0.0, 1.0))
    bl_r = max(auto_r, C.clamp(forced_blink * 0.96, 0.0, 1.0))

    gaze_lid = C.clamp(eye_pitch_deg * 0.22, -3.0, 3.5)
    open_lid = C.clamp(-5.0 + gaze_lid + 5.5 * squint_amt - 4.2 * wide_amt, -9.8, 4.0)
    lid_l = min(28.5, bl_l * 27.5 + (1.0 - bl_l) * open_lid)
    lid_r = min(28.5, bl_r * 27.5 + (1.0 - bl_r) * open_lid)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)

    lower_dz = 0.00048 * squint_amt - 0.00055 * wide_amt
    if "orbicularis04.L" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.L", 0.0, 0.0, lower_dz, frame=frame)
    if "orbicularis04.R" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.R", 0.0, 0.0, lower_dz, frame=frame)


# ── Character 1 Choreography: Ballistic Test Shooter ──
def _animate_shooter(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Ballistic_Shooter` (Stage 1: Beats 1 & 6):
      - Beats 1 (`f=1..300`): Zero A-pose two-hand isosceles firing stance locking both hands around
        `C.GUN_GRIP_WORLD = (-0.78, 0.0, 1.33)` via `mc.apply_arm_with_clavicle` + analytical hand wrap,
        index-finger trigger squeeze (`f=46..58`), synchronized wrist/shoulder/torso recoil kick matching
        `C.glock_recoil_offset_at(f)` (`f=58..94`), focus squint & firing blink (`f=60..66`).
      - Beat 6 (`f=1531..1800`): Safe lowered low-ready stance (`f=1531..1745`), then smooth loop raise
        back to firing grip (`f=1755..1800`).
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    kf_set: set[int] = set(range(1, 301, 5))
    kf_set.update(range(44, 95, 2))      # Dense 2f trigger squeeze & Glock recoil window
    kf_set.update(range(56, 70, 1))      # 1f peak gunfire snap & reflex blink
    kf_set.update(range(301, 1531, 25))  # Sparse off-stage hold (Stages 2-5)
    kf_set.update(range(1531, total_frames + 1, 5))
    kf_set.update({1, 16, 46, 58, 59, 62, 74, 82, 94, 135, 198, 210, 300, 1531, 1565, 1620, 1745, 1755, total_frames})
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    sx0, sy0 = C.SHOOTER_POS[0], C.SHOOTER_POS[1]
    gx0, gy0, gz0 = C.GUN_GRIP_WORLD

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)

        # Blend: 0.0 = Firing Stance (Beat 1 + end loop), 1.0 = Safe Low-Ready (Beat 6)
        if ff <= 300.0:
            low_ready = 0.0
        elif ff < 1531.0:
            low_ready = _smoother_range(360.0, 520.0, ff)
        else:
            # Stay safely in low-ready through f=1748, smoothly raise back onto Glock grip f=1750..1776 before loop whip!
            low_ready = 1.0 - _smoother_range(1750.0, 1776.0, ff)

        # Synchronized Glock 19 recoil kick (`dx`, `dy`, `pitch_deg`) at f=58..94
        rx_gun, ry_gun, pitch_gun = C.glock_recoil_offset_at(ff)
        recoil_n = C.clamp(pitch_gun / 14.5, 0.0, 1.0)
        # Slightly delayed torso/shoulder recoil follow-through (`+3f`)
        _, _, pitch_lag = C.glock_recoil_offset_at(ff - 3.0)
        recoil_lag = C.clamp(pitch_lag / 14.5, 0.0, 1.0)

        # Grounded athletic shooting stance via `mc.apply_natural_stance` + exact floor drop_z
        kb = _lerp(0.26, 0.10, low_ready) + 0.04 * recoil_lag
        ws = _lerp(0.22, 0.10, low_ready)
        breath_ph = t_s * 1.95
        mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

        drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
        rig.location = Vector((sx0 - 0.008 * recoil_lag, sy0, base_z - drop_z))
        rig.keyframe_insert("location", frame=f)

        # Forward athletic shooting lean (+5.5°) vs relaxed upright low-ready (+1.0°)
        breath_rx = -math.sin(breath_ph) * 0.85
        torso_rx = _lerp(5.5, 1.0, low_ready) - 2.6 * recoil_lag + breath_rx
        torso_ry = _lerp(-1.2, 0.0, low_ready)
        torso_rz = _lerp(-3.5, 2.0, low_ready)
        for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
            _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)

        # Head aiming down iron sights -> relaxed approving gaze in Beat 6
        head_pitch = _lerp(3.2, 2.5, low_ready) - 1.8 * recoil_lag + 1.8 * math.sin(t_s * 1.6) * low_ready
        head_yaw = _lerp(+3.5, -2.0, low_ready)
        head_roll = _lerp(+3.8, 0.5, low_ready)  # Natural subtle dominant-eye cheek weld!
        _set_char_rot_cont(
            rig, "neck01",
            -torso_rx * 0.28 + head_pitch * 0.45,
            -torso_ry * 0.20 + head_roll * 0.40,
            -torso_rz * 0.25 + head_yaw * 0.40,
            prev_quats, frame=f,
        )
        _set_char_rot_cont(
            rig, "head",
            -torso_rx * 0.22 + head_pitch * 0.55,
            -torso_ry * 0.20 + head_roll * 0.60,
            -torso_rz * 0.20 + head_yaw * 0.60,
            prev_quats, frame=f,
        )
        bpy.context.view_layer.update()

        # Exact world-space two-hand Glock firing grip vs safe low-ready stance!
        # Remember: Shooter faces +X -> Right is -Y, Left is +Y!
        # +0.018m +X shift places Shooter's right index finger cleanly ON the Glock Safe-Action trigger blade!
        pitch_rad = math.radians(pitch_gun)
        r_fire_pos = Vector((gx0 + 0.018 + rx_gun, gy0 - 0.015, gz0 - 0.005 + 0.012 * recoil_n))
        l_fire_pos = Vector((gx0 + 0.032 + rx_gun, gy0 + 0.019, gz0 - 0.010 + 0.014 * recoil_n))
        fire_fwd = Vector((math.cos(pitch_rad), 0.0, math.sin(pitch_rad))).normalized()
        r_fire_palm = Vector((0.0, +0.96, -0.26)).normalized()
        l_fire_palm = Vector((0.0, -0.96, -0.26)).normalized()

        # Safe low-ready stance in Beat 6 (arms comfortably lowered ~35° down, barrel safe toward lab floor)
        r_low_pos = Vector((sx0 + 0.42, sy0 - 0.04, 1.03 + 0.008 * math.sin(breath_ph)))
        l_low_pos = Vector((sx0 + 0.43, sy0 + 0.04, 1.02 + 0.008 * math.sin(breath_ph)))
        low_fwd = Vector((0.78, 0.0, -0.62)).normalized()
        r_low_palm = Vector((0.18, +0.94, -0.28)).normalized()
        l_low_palm = Vector((0.18, -0.94, -0.28)).normalized()

        r_tgt = r_fire_pos.lerp(r_low_pos, low_ready)
        l_tgt = l_fire_pos.lerp(l_low_pos, low_ready)
        r_fwd = fire_fwd.lerp(low_fwd, low_ready).normalized()
        l_fwd = fire_fwd.lerp(low_fwd, low_ready).normalized()
        r_palm = r_fire_palm.lerp(r_low_palm, low_ready).normalized()
        l_palm = l_fire_palm.lerp(l_low_palm, low_ready).normalized()

        r_pole = Vector((-0.24, -0.78, -0.58)).normalized()
        l_pole = Vector((-0.24, +0.78, -0.58)).normalized()

        # Clavicle coupling hints via `mc.apply_arm_with_clavicle`
        clav_elev_ua = _lerp(-78.0 - 10.0 * recoil_lag, -26.0, low_ready)
        _pose_clavicle_arm_to_world_target(
            rig, "R",
            grip_target_w=(r_tgt.x, r_tgt.y, r_tgt.z),
            hand_fwd_w=(r_fwd.x, r_fwd.y, r_fwd.z),
            hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
            pole_w=(r_pole.x, r_pole.y, r_pole.z),
            clav_ua_hint_deg=(clav_elev_ua, -18.0, +16.0),
            prev_quats=prev_quats,
            palm_offset_m=0.011,
            frame=f,
        )
        _pose_clavicle_arm_to_world_target(
            rig, "L",
            grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
            hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
            hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
            pole_w=(l_pole.x, l_pole.y, l_pole.z),
            clav_ua_hint_deg=(clav_elev_ua, +18.0, -16.0),
            prev_quats=prev_quats,
            palm_offset_m=0.011,
            frame=f,
        )

        # Lowercase hand gestures (`"fist"` in firing stance + animated index-finger trigger pull at f=46..58!)
        trig_sq = _smoother_range(float(C.EV["trigger_squeeze"]), float(C.EV["gun_fire"]), ff) * (
            1.0 - _smoother_range(76.0, 96.0, ff)
        )
        idx_r = _lerp(0.28, 0.80, trig_sq) * (1.0 - 0.55 * low_ready)
        grip_c = _lerp(0.92, 0.58, low_ready)
        hand_pose = "fist" if low_ready < 0.5 else "relaxed"
        _apply_tactical_fingers(rig, "R", hand_pose, curl=grip_c, index_curl=idx_r, thumb_curl=0.72, frame=f)
        _apply_tactical_fingers(rig, "L", hand_pose, curl=grip_c * 0.94, index_curl=grip_c * 0.88, thumb_curl=0.55, frame=f)

        # Focused range facial acting + crisp gunfire reflex blink at f=60..66 (open on f=59 muzzle preview!)
        fire_blink = 0.0
        if 60.0 <= ff <= 66.0:
            fire_blink = math.sin(math.pi * C.clamp((ff - 60.0) / 6.0, 0.0, 1.0))
        squint_amt = _lerp(0.42 + 0.25 * recoil_n, 0.08, low_ready)
        brow_lift = _lerp(-0.34 - 0.14 * recoil_n, +0.06, low_ready)
        eye_pitch = _lerp(-1.5, 3.0, low_ready)
        eye_yaw = _lerp(-2.5, +2.0, low_ready)

        mc.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=_lerp(0.8 + 1.0 * recoil_n, 0.5, low_ready),
            brow_lift=brow_lift,
            smile=_lerp(-0.08, 0.12, low_ready),
            blink_period=3.40,
            blink_phase=1.15,
            eye_yaw_deg=eye_yaw,
            eye_pitch_deg=eye_pitch,
            lip_narrow=0.0,
        )
        _apply_custom_eyelids(
            rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
            squint_amt=squint_amt, wide_amt=0.0, forced_blink=fire_blink,
            blink_period=3.40, blink_phase=1.15,
        )


# ── Character 2 Choreography: Rugged Special-Ops / SWAT Tactical Operator ──
def _animate_officer(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Armored_Officer` (Stage 1: Beats 1 & 6):
      - Sampled at `step=5` in active Beats 1 & 6 + dense `1-2f` windows `f=54..72` (muzzle saccade/brace)
        and `f=194..232` (point-blank 9mm chest slam & kinetic recoil cascade!).
      - Beat 1A-1B (`f=1..197`): Confident braced tactical ready stance — elbows bent downward beside ribs,
        forearms angled slightly down/forward (`hands at waist/lower-rib height Z ~ 1.08..1.14m`), 100% clear
        of jet-black chest vest & operator face! Eye saccades dart sharply toward Glock muzzle `5 frames`
        ahead of head brace (`f=52..58`).
      - Beat 1C Impact (`f=198..300`): Root X strictly `C.OFFICER_POS[0] + C.officer_recoil_x_at(f)` in exact
        lockstep with fitted vest (`0.065m` back-step/torso snap synced to `-3.2°` vest pitch), realistic
        low-outward balance stagger (shoulders hunch slightly back `+X`, hands kick outward/down strictly
        below `Z = 1.24m` — NEVER blocking chest impact crater or gasping face!), quick shock blink (`f=199..205`)
        snapping wide open (`-8.8°` on `f=210`), stunned gasp peaking at `jaw = 11.5°` (strictly `<= 14.0°`!).
      - Beat 6 Survivor Showcase (`f=1531..1800`): Confident Special-Ops survivor upright at `C.OFFICER_POS`,
        gloved left hand cleanly holding the cracked dark ceramic plate at `C.OFFICER_PLATE_HOLD_WORLD`,
        gloved right hand resting low at belt/lower-vest edge (unobstructed front plate!), commanding lens glance
        (`eye saccades` leading head turn by `5 frames`)!
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    kf_set: set[int] = set(range(1, 301, 5))
    kf_set.update(range(50, 73, 1))      # Dense 1f muzzle saccade (f=52..58) -> head brace window!
    kf_set.update(range(194, 233, 1))    # Dense 1f point-blank 9mm chest slam, shock blink & recoil peak!
    kf_set.update(range(233, 276, 3))    # Smooth post-impact recovery
    kf_set.update(range(301, 1531, 25))  # Sparse off-stage hold (Stages 2-5)
    kf_set.update(range(1531, total_frames + 1, 5))
    kf_set.update(range(1594, 1630, 2))  # Crisp 5-frame-ahead eye saccade -> commanding lens glance!
    kf_set.update({1, 52, 57, 58, 59, 62, 135, 197, 198, 201, 205, 210, 216, 240, 300, 1531, 1565, 1620, 1755, total_frames})
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    ox0, oy0 = C.OFFICER_POS[0], C.OFFICER_POS[1]
    px0, py0, pz0 = C.OFFICER_PLATE_HOLD_WORLD
    has_unlocked_spine3 = "spine03" in rig.pose.bones and not rig.data.bones["spine03"].use_connect

    # Officer world-space basis (`yaw = -80°`: forward F_w points -X slightly toward -Y cam, L_w points toward -Y cam!)
    yaw_rad = math.radians(C.OFFICER_YAW_DEG)
    f_w = Vector((math.sin(yaw_rad), -math.cos(yaw_rad), 0.0)).normalized()
    l_w = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0)).normalized()
    u_w = Vector((0.0, 0.0, 1.0))

    def _off_w(rx_off: float, fwd: float, lat: float, z: float) -> Vector:
        return Vector((ox0 + rx_off, oy0, 0.0)) + f_w * fwd + l_w * lat + u_w * z

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)

        # ── STRICT LOCKSTEP ROOT X WITH `C.officer_recoil_x_at(f)` ──
        recoil_x = C.officer_recoil_x_at(ff)  # 0.0 outside Beat 1C; peaks +0.065m at f=216!

        # ── BEAT 1A–1B (`f=1..197`): Confident Braced Tactical Ready Stance (Low Unobstructed Arms!) ──
        if ff < float(C.EV["vest_hit_9mm"]):
            # Eye saccade darts sharply to Glock muzzle at f=52..57 (5 frames AHEAD of head brace f=57..68!)
            u_eye_muzzle = _smoother_range(52.0, 57.0, ff)
            u_head_brace = _smoother_range(57.0, 68.0, ff)
            u_flight_tense = _smoother_range(60.0, 175.0, ff)

            kb = _lerp(0.08, 0.12, u_head_brace) + 0.02 * u_flight_tense
            ws = -0.14 - 0.06 * u_head_brace
            breath_ph = t_s * 2.15 + 0.4
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0 + recoil_x, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            # Upright braced tactical posture locked cleanly inside `Officer_Vest_Root` (ZERO chest clipping!)
            breath_rx = -math.sin(breath_ph) * 0.65
            torso_rx = _lerp(0.2, 0.9, u_head_brace) + breath_rx
            torso_ry = _lerp(0.2, 0.6, u_head_brace)
            torso_rz = _lerp(+0.8, -1.4, u_head_brace)

            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            # Remember Officer yaw=-80°: negative rz looks straight -X at Glock muzzle; positive rz turns toward -Y cam!
            head_pitch = _lerp(0.8, 3.6, u_head_brace) + 0.8 * u_flight_tense
            head_yaw = _lerp(-2.5, -7.5, u_head_brace)
            head_roll = _lerp(0.0, -1.8, u_head_brace)
            _set_char_rot_cont(
                rig, "neck01",
                -torso_rx * 0.26 + head_pitch * 0.45,
                -torso_ry * 0.20 + head_roll * 0.40,
                -torso_rz * 0.25 + head_yaw * 0.40,
                prev_quats, frame=f,
            )
            _set_char_rot_cont(
                rig, "head",
                -torso_rx * 0.22 + head_pitch * 0.55,
                -torso_ry * 0.20 + head_roll * 0.60,
                -torso_rz * 0.20 + head_yaw * 0.60,
                prev_quats, frame=f,
            )
            bpy.context.view_layer.update()

            # Confident Braced Tactical Ready Stance via exact world-space clavicle IK:
            # Elbows bent naturally downward beside ribs, forearms angled slightly down/forward, hands strictly
            # at waist/lower-rib height (`Z ~ 1.08..1.12m`), 100% clear of jet-black vest & face!
            tense_arm = 0.6 * u_head_brace + 0.4 * u_flight_tense
            l_ready_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.15, 0.18, tense_arm),
                lat=_lerp(+0.30, +0.32, tense_arm),
                z=_lerp(1.07, 1.10, tense_arm) + 0.004 * math.sin(breath_ph),
            )
            r_ready_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.17, 0.20, tense_arm),
                lat=_lerp(-0.29, -0.31, tense_arm),
                z=_lerp(1.08, 1.11, tense_arm) + 0.004 * math.sin(breath_ph),
            )
            l_ready_fwd = (f_w * 0.80 - l_w * 0.12 - u_w * 0.58).normalized()
            r_ready_fwd = (f_w * 0.80 + l_w * 0.12 - u_w * 0.58).normalized()
            l_ready_palm = (-l_w * 0.88 - f_w * 0.22 - u_w * 0.42).normalized()
            r_ready_palm = (+l_w * 0.88 - f_w * 0.22 - u_w * 0.42).normalized()
            l_ready_pole = (-f_w * 0.55 + l_w * 0.68 - u_w * 0.48).normalized()
            r_ready_pole = (-f_w * 0.55 - l_w * 0.68 - u_w * 0.48).normalized()

            _pose_clavicle_arm_to_world_target(
                rig, "L",
                grip_target_w=(l_ready_pos.x, l_ready_pos.y, l_ready_pos.z),
                hand_fwd_w=(l_ready_fwd.x, l_ready_fwd.y, l_ready_fwd.z),
                hand_palm_w=(l_ready_palm.x, l_ready_palm.y, l_ready_palm.z),
                pole_w=(l_ready_pole.x, l_ready_pole.y, l_ready_pole.z),
                clav_ua_hint_deg=(-8.0 - 4.0 * tense_arm, +24.0, -4.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _pose_clavicle_arm_to_world_target(
                rig, "R",
                grip_target_w=(r_ready_pos.x, r_ready_pos.y, r_ready_pos.z),
                hand_fwd_w=(r_ready_fwd.x, r_ready_fwd.y, r_ready_fwd.z),
                hand_palm_w=(r_ready_palm.x, r_ready_palm.y, r_ready_palm.z),
                pole_w=(r_ready_pole.x, r_ready_pole.y, r_ready_pole.z),
                clav_ua_hint_deg=(-8.0 - 4.0 * tense_arm, -24.0, +4.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )

            hand_curl = _lerp(0.46, 0.76, tense_arm)
            _apply_tactical_fingers(rig, "L", "relaxed", curl=hand_curl, thumb_curl=0.58, frame=f)
            _apply_tactical_fingers(rig, "R", "relaxed", curl=hand_curl, thumb_curl=0.58, frame=f)

            # Eye saccades dart sharply `-12.5°` toward Glock muzzle at f=52..57 (5f AHEAD of head brace!)
            eye_yaw = _lerp(-5.0, -12.5, u_eye_muzzle) + 1.5 * u_head_brace
            eye_pitch = _lerp(0.5, 2.5, u_eye_muzzle)
            brow_lift = _lerp(-0.22, -0.50, u_head_brace)
            jaw_deg = C.clamp(_lerp(1.0, 4.4, u_head_brace) + 0.6 * u_flight_tense, 0.0, 5.5)  # Strictly <= 6.0°!
            wide_flash = _smoother_range(52.0, 58.0, ff) * (1.0 - _smoother_range(64.0, 74.0, ff)) * 0.42

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=jaw_deg, brow_lift=brow_lift, smile=-0.18 * u_head_brace,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch, lip_narrow=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.26 * u_flight_tense, wide_amt=wide_flash, forced_blink=0.0,
                blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 1C IMPACT (`f=198..300`): Exact `C.officer_recoil_x_at(f)` + Low-Outward Balance Stagger! ──
        elif ff <= 300.0:
            dt = ff - float(C.EV["vest_hit_9mm"])  # 0 at f=198, 12 at f=210, 18 at f=216!

            # Staggered kinetic recoil chain:
            #   1) Chest snap: peaks fast at dt=10..14 (f=208..212), synced to `Officer_Vest_Root` (-3.2° tilt!)
            #   2) Low-outward balance stagger: lags +2.5f, peaks dt=14..18 (f=212..216), hands stay < Z=1.20m!
            #   3) Head whiplash: brief forward lag dt=0..5 -> sharp backward snap dt=16..22 (f=214..220) -> down-check
            u_chest = _smoother_range(0.0, 11.0, dt) * (1.0 - 0.72 * _smoother_range(18.0, 74.0, dt))
            u_arm_flinch = _smoother_range(2.5, 14.0, dt) * (1.0 - 0.65 * _smoother_range(22.0, 82.0, dt))
            u_head_fwd_lag = math.sin(math.pi * C.clamp(dt / 7.0, 0.0, 1.0)) if dt <= 7.0 else 0.0
            u_head_snap = _smoother_range(5.0, 18.0, dt) * (1.0 - _smoother_range(24.0, 62.0, dt))
            u_chest_check = _smoother_range(44.0, 84.0, dt)

            kb = 0.13 + 0.06 * u_chest - 0.04 * u_chest_check
            ws = -0.20 - 0.08 * u_chest
            breath_ph = t_s * 3.4 + 0.4
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0 + recoil_x, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            # Chest snaps back cleanly (`-3.2°` exact lockstep with `Officer_Vest_Root` pitch so ZERO shirt clips!)
            torso_rx = 0.9 - 4.1 * u_chest + 1.4 * u_chest_check - math.sin(breath_ph) * 0.75
            torso_ry = 0.6 - 1.8 * u_chest
            torso_rz = -1.4 + 2.8 * u_chest  # Subtle turn staying inside vest while revealing stunned face to -Y cam!
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, +0.004 * u_chest, -0.002 * u_chest, frame=f)

            # Head whips back dramatically at peak impact (`-12.5°`), then looks down in disbelief toward chest dent!
            head_pitch = 4.4 + 5.5 * u_head_fwd_lag - 17.0 * u_head_snap + 13.0 * u_chest_check
            head_yaw = -7.5 + 15.0 * u_head_snap + 8.0 * u_chest_check
            head_roll = -1.8 + 7.0 * u_head_snap - 2.2 * u_chest_check
            _set_char_rot_cont(
                rig, "neck01",
                -torso_rx * 0.24 + head_pitch * 0.45,
                -torso_ry * 0.20 + head_roll * 0.40,
                -torso_rz * 0.20 + head_yaw * 0.40,
                prev_quats, frame=f,
            )
            _set_char_rot_cont(
                rig, "head",
                -torso_rx * 0.18 + head_pitch * 0.55,
                -torso_ry * 0.18 + head_roll * 0.60,
                -torso_rz * 0.18 + head_yaw * 0.60,
                prev_quats, frame=f,
            )
            bpy.context.view_layer.update()

            # Low-Outward Balance Stagger via exact world-space clavicle IK:
            # Shoulders hunch slightly back (+X) while BOTH arms flare OUTWARD & DOWNWARD (hands strictly
            # `Z = 1.10..1.16m << 1.24m`, NEVER crossing in front of the smoking vest crater or gasping face!)
            l_stg_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.18, 0.03, u_arm_flinch),
                lat=_lerp(+0.32, +0.46, u_arm_flinch),
                z=_lerp(1.10, 1.13, u_arm_flinch) - 0.02 * u_chest_check,
            )
            r_stg_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.20, 0.07, u_arm_flinch),
                lat=_lerp(-0.31, -0.46, u_arm_flinch),
                z=_lerp(1.11, 1.15, u_arm_flinch) - 0.02 * u_chest_check,
            )
            l_stg_fwd = (f_w * _lerp(0.80, 0.35, u_arm_flinch) + l_w * _lerp(-0.12, +0.72, u_arm_flinch) - u_w * 0.58).normalized()
            r_stg_fwd = (f_w * _lerp(0.80, 0.35, u_arm_flinch) + l_w * _lerp(+0.12, -0.72, u_arm_flinch) - u_w * 0.58).normalized()
            l_stg_palm = (-l_w * _lerp(0.88, 0.48, u_arm_flinch) + f_w * _lerp(-0.22, +0.62, u_arm_flinch) - u_w * 0.55).normalized()
            r_stg_palm = (+l_w * _lerp(0.88, 0.48, u_arm_flinch) + f_w * _lerp(-0.22, +0.62, u_arm_flinch) - u_w * 0.55).normalized()
            l_stg_pole = (-f_w * 0.62 + l_w * 0.60 - u_w * 0.50).normalized()
            r_stg_pole = (-f_w * 0.62 - l_w * 0.60 - u_w * 0.50).normalized()

            _pose_clavicle_arm_to_world_target(
                rig, "L",
                grip_target_w=(l_stg_pos.x, l_stg_pos.y, l_stg_pos.z),
                hand_fwd_w=(l_stg_fwd.x, l_stg_fwd.y, l_stg_fwd.z),
                hand_palm_w=(l_stg_palm.x, l_stg_palm.y, l_stg_palm.z),
                pole_w=(l_stg_pole.x, l_stg_pole.y, l_stg_pole.z),
                clav_ua_hint_deg=(-6.0 + 10.0 * u_arm_flinch, +16.0, +10.0 * u_arm_flinch),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _pose_clavicle_arm_to_world_target(
                rig, "R",
                grip_target_w=(r_stg_pos.x, r_stg_pos.y, r_stg_pos.z),
                hand_fwd_w=(r_stg_fwd.x, r_stg_fwd.y, r_stg_fwd.z),
                hand_palm_w=(r_stg_palm.x, r_stg_palm.y, r_stg_palm.z),
                pole_w=(r_stg_pole.x, r_stg_pole.y, r_stg_pole.z),
                clav_ua_hint_deg=(-6.0 + 10.0 * u_arm_flinch, -16.0, -10.0 * u_arm_flinch),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )

            # Startled `"shock"` splayed gloved fingers at impact -> tense recovery grip
            splay_shock = 0.78 * u_arm_flinch
            curl_shock = _lerp(0.72, 0.16, u_arm_flinch)
            h_pose = "shock" if u_arm_flinch > 0.35 else "relaxed"
            _apply_tactical_fingers(rig, "L", h_pose, curl=curl_shock, splay=splay_shock, thumb_curl=0.32, frame=f)
            _apply_tactical_fingers(rig, "R", h_pose, curl=curl_shock, splay=splay_shock, thumb_curl=0.32, frame=f)

            # Quick shock blink at `f=199..205` -> snaps WIDE OPEN (`-8.8°`) by `f=210` -> `-5.0°` baseline!
            shock_blink = 0.0
            if 1.0 <= dt <= 7.0:
                shock_blink = math.sin(math.pi * C.clamp((dt - 1.0) / 6.0, 0.0, 1.0))
            wide_stun = _smoother_range(7.0, 12.0, dt) * (1.0 - _smoother_range(38.0, 78.0, dt))

            # Stunned breath gasp: peaks strictly at `11.5°` (<= 14.0°!) around f=214..220
            u_gasp = _smoother_range(2.0, 16.0, dt) * (1.0 - 0.72 * _smoother_range(24.0, 78.0, dt))
            jaw_deg = C.clamp(4.4 + 7.1 * u_gasp, 0.0, 11.5)
            brow_lift = _lerp(-0.50, +0.58, _smoother_range(6.0, 14.0, dt)) - 0.36 * u_chest_check
            eye_yaw = _lerp(-11.0, +2.0, u_head_snap) + 4.0 * u_chest_check
            eye_pitch = _lerp(2.5, -3.5, u_head_snap) + 12.0 * u_chest_check

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=jaw_deg, brow_lift=brow_lift, smile=-0.26 * u_gasp,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch,
                lip_narrow=0.26 * u_gasp,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.0, wide_amt=wide_stun, forced_blink=shock_blink,
                blink_period=3.10, blink_phase=1.45,
            )

        # ── OFF-STAGE BEATS 2–5 (`f=301..1530`): Clean Transition to Beat 6 Hero Showcase ──
        elif ff < float(C.EV["lab_finale_cut"]):
            u_reset = _smoother_range(360.0, 560.0, ff)
            kb = _lerp(0.18, 0.06, u_reset)
            breath_ph = t_s * 1.85
            mc.apply_natural_stance(rig, frame=f, weight_shift=0.12, breath_phase=breath_ph, knee_bend=kb)
            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)
            for bname in ("spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "head"):
                _set_char_rot_cont(rig, bname, 0.0, 0.0, 0.0, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)
            mc.apply_arm_with_clavicle(rig, "L", (-10.0, +28.0, -4.0), (-26.0, 0.0, -8.0), frame=f)
            mc.apply_arm_with_clavicle(rig, "R", (-10.0, -28.0, +4.0), (-26.0, 0.0, +8.0), frame=f)
            for bn in ("clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "clavicle.R", "upperarm01.R", "lowerarm01.R", "wrist.R"):
                pb_b = rig.pose.bones.get(bn)
                if pb_b is not None:
                    _set_quat_continuous(pb_b, pb_b.rotation_quaternion.copy(), prev_quats, frame=f)
            _apply_tactical_fingers(rig, "L", "relaxed", curl=0.45, frame=f)
            _apply_tactical_fingers(rig, "R", "relaxed", curl=0.45, frame=f)
            mc.apply_facial_acting(
                rig, t=t_s, frame=f, jaw_open_deg=0.8, brow_lift=0.0, smile=0.08,
                blink_period=3.10, blink_phase=1.45, eye_yaw_deg=0.0, eye_pitch_deg=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=0.0, squint_amt=0.0, wide_amt=0.0,
                forced_blink=0.0, blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 6 SURVIVOR SHOWCASE (`f=1531..1800`): Confident Tactical Operator + Cracked Plate! ──
        else:
            u_reveal = _smoother_range(1535.0, float(C.EV["plate_reveal"]) + 15.0, ff)
            # Eye saccades dart into the `-Y` camera lens at f=1596..1602 (5 frames AHEAD of head turn f=1601..1624!)
            u_eye_lens = _smoother_range(1596.0, 1602.0, ff)
            u_head_lens = _smoother_range(1601.0, 1624.0, ff)
            u_loop_end = _smoother_range(float(C.EV["loop_whip_start"]), float(total_frames), ff)

            kb = 0.06
            ws = 0.14
            breath_ph = t_s * 1.75
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            # Reset strictly upright at `C.OFFICER_POS`!
            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            # Keep torso tightly aligned inside static-yaw `Officer_Vest_Root` (ZERO shirt/vest edge clip in f=1620!)
            breath_rx = -math.sin(breath_ph) * 0.70
            torso_rx = -0.4 + breath_rx
            torso_ry = -0.4
            torso_rz = _lerp(+1.0, +2.6, u_head_lens) * (1.0 - 0.4 * u_loop_end)
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            # Calm glance briefly at cracked SiC plate -> powerful operator turn straight into `-Y` lens!
            head_pitch = _lerp(+4.0, -1.5, u_head_lens) + 0.5 * math.sin(breath_ph)
            head_yaw = _lerp(+6.5, +21.5, u_head_lens) * (1.0 - 0.55 * u_loop_end)
            head_roll = _lerp(+0.8, -2.0, u_head_lens)
            _set_char_rot_cont(
                rig, "neck01",
                -torso_rx * 0.25 + head_pitch * 0.45,
                -torso_ry * 0.20 + head_roll * 0.40,
                -torso_rz * 0.25 + head_yaw * 0.40,
                prev_quats, frame=f,
            )
            _set_char_rot_cont(
                rig, "head",
                -torso_rx * 0.20 + head_pitch * 0.55,
                -torso_ry * 0.20 + head_roll * 0.60,
                -torso_rz * 0.20 + head_yaw * 0.60,
                prev_quats, frame=f,
            )
            bpy.context.view_layer.update()

            # LEFT ARM: Gloved hand cleanly cradles the lower-outer edge of `Beat6_Cracked_Plate`
            # (`armor_cutaway_asset.py` trajectory: t_rev + sway!) leaving the cracked SiC impact center 100% clear!
            t_rev = C.smoothstep((ff - 1565.0) / 55.0)
            sway_p = math.sin((ff - 1565.0) * 0.045) * t_rev
            plate_c = Vector((px0 - 0.020 * t_rev, py0 - 0.015 * t_rev, pz0 + 0.036 * t_rev + 0.005 * sway_p))
            plate_rot = Euler((
                math.radians(6.0 + 4.0 * sway_p),
                math.radians(-8.0 + 13.0 * t_rev),
                math.radians(-24.0 + 16.0 * t_rev + 3.0 * sway_p),
            ), "XYZ").to_matrix()
            l_plate_tgt = plate_c + plate_rot @ Vector((+0.010, -0.058, -0.108))
            l_plate_fwd = (plate_rot @ Vector((-0.25, +0.42, +0.87)).normalized()).normalized()
            l_plate_palm = (plate_rot @ Vector((-0.88, +0.34, -0.32)).normalized()).normalized()
            l_plate_pole = Vector((+0.28, -0.78, -0.56)).normalized()
            _pose_clavicle_arm_to_world_target(
                rig, "L",
                grip_target_w=(l_plate_tgt.x, l_plate_tgt.y, l_plate_tgt.z),
                hand_fwd_w=(l_plate_fwd.x, l_plate_fwd.y, l_plate_fwd.z),
                hand_palm_w=(l_plate_palm.x, l_plate_palm.y, l_plate_palm.z),
                pole_w=(l_plate_pole.x, l_plate_pole.y, l_plate_pole.z),
                clav_ua_hint_deg=(-46.0 - 12.0 * u_reveal, +18.0, -14.0),
                prev_quats=prev_quats,
                palm_offset_m=0.012,
                frame=f,
            )
            _apply_tactical_fingers(rig, "L", "present", curl=0.62, index_curl=0.52, splay=0.10, thumb_curl=0.64, frame=f)

            # RIGHT ARM: Confident grounded tactical belt/lower-side rest (leaves jet-black vest front 100% clear!)
            r_belt_tgt = _off_w(0.0, fwd=0.14, lat=-0.26, z=1.13 + 0.005 * math.sin(breath_ph))
            r_belt_fwd = (f_w * 0.72 + l_w * 0.25 - u_w * 0.65).normalized()
            r_belt_palm = (+l_w * 0.88 - f_w * 0.22 - u_w * 0.42).normalized()
            r_belt_pole = (-f_w * 0.52 - l_w * 0.68 - u_w * 0.52).normalized()
            _pose_clavicle_arm_to_world_target(
                rig, "R",
                grip_target_w=(r_belt_tgt.x, r_belt_tgt.y, r_belt_tgt.z),
                hand_fwd_w=(r_belt_fwd.x, r_belt_fwd.y, r_belt_fwd.z),
                hand_palm_w=(r_belt_palm.x, r_belt_palm.y, r_belt_palm.z),
                pole_w=(r_belt_pole.x, r_belt_pole.y, r_belt_pole.z),
                clav_ua_hint_deg=(-12.0, -24.0, +6.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _apply_tactical_fingers(rig, "R", "relaxed", curl=0.52, splay=0.06, thumb_curl=0.45, frame=f)

            # Confident, knowing tactical operator lens glance (`eye saccades` lead head turn by 5 frames!)
            eye_yaw = _lerp(+3.5, +15.0, u_eye_lens) - 3.5 * u_head_lens
            eye_pitch = _lerp(+7.5, -0.6, u_eye_lens)
            brow_lift = _lerp(-0.08, +0.06, u_head_lens)
            smile_val = _lerp(0.06, 0.22, u_head_lens)

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=0.6, brow_lift=brow_lift, smile=smile_val,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch, lip_narrow=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.14 * u_head_lens, wide_amt=0.0, forced_blink=0.0,
                blink_period=3.10, blink_phase=1.45,
            )


# ── Public Factory Entrypoint ──
def build_characters(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build, warm-grade, equip, and animate BOTH V16 4K MakeHuman MPFB2 actors on Stage 1 (`STAGE_LAB`):
      1. `Ballistic_Shooter` at `C.SHOOTER_POS = (-1.35, 0.0, 0.0)`, `yaw_deg = +90.0` (faces `+X`)
      2. `Armored_Officer` at `C.OFFICER_POS = (+1.10, 0.0, 0.0)`, `yaw_deg = -80.0` (faces `-X` / `10°` toward `-Y` cam)
    Returns `{"shooter": {...}, "officer": {...}, "shooter_rig", "officer_rig", "shooter_body", "officer_body"}`.
    """
    # ── 1. Character 1 — Ballistic Test Shooter ──
    s_res = mc.create_realistic_scientist(
        name="Ballistic_Shooter",
        floor_z=C.LAB_FLOOR_Z,
        start_xy=(C.SHOOTER_POS[0], C.SHOOTER_POS[1]),
        yaw_deg=C.SHOOTER_YAW_DEG,
        cfg=_shooter_cfg(),
    )
    s_rig: bpy.types.Object = s_res["rig"]
    s_body: bpy.types.Object = s_res["body"]
    s_eq: dict[str, bpy.types.Object] = s_res["equipped"]
    s_base_z: float = float(s_res.get("base_z", s_rig.location.z))

    _link_obj(s_rig, col)
    _link_obj(s_body, col)
    for obj in s_eq.values():
        if obj is not None:
            _link_obj(obj, col)
    bpy.context.view_layer.update()

    _polish_actor_eyes_hair_wardrobe(
        s_eq,
        iris_major=(0.20, 0.24, 0.22),
        iris_minor=(0.08, 0.11, 0.10),
        iris_s4=(0.032, 0.044, 0.040),
        shirt_rgb_a=(0.14, 0.16, 0.19),
        shirt_rgb_b=(0.085, 0.098, 0.120),
        pants_rgb_a=(0.16, 0.155, 0.135),
        pants_rgb_b=(0.105, 0.100, 0.086),
        shoe_rgb_a=(0.028, 0.030, 0.034),
        shoe_rgb_b=(0.015, 0.016, 0.019),
    )
    _make_body_materials_unique(s_body)
    warm_grade_mpfb_skin(s_body)
    _apply_underclothes_shrink(s_body, s_rig, torso_strength=0.0135, limb_strength=0.0110)

    s_accessories = _build_wrist_cuffs(
        s_rig, col, prefix="Shooter_Slate",
        rgb_a=(0.135, 0.155, 0.185), rgb_b=(0.082, 0.095, 0.116),
    )
    s_accessories.extend(_build_shooter_range_gear(s_rig, s_body, s_eq, mats, col))
    _animate_shooter(s_rig, base_z=s_base_z, total_frames=total_frames)

    # ── 2. Character 2 — Hero Rugged Special-Ops / SWAT Tactical Operator ──
    o_res = mc.create_realistic_scientist(
        name="Armored_Officer",
        floor_z=C.LAB_FLOOR_Z,
        start_xy=(C.OFFICER_POS[0], C.OFFICER_POS[1]),
        yaw_deg=C.OFFICER_YAW_DEG,
        cfg=_officer_cfg(),
    )
    o_rig: bpy.types.Object = o_res["rig"]
    o_body: bpy.types.Object = o_res["body"]
    o_eq: dict[str, bpy.types.Object] = o_res["equipped"]
    o_base_z: float = float(o_res.get("base_z", o_rig.location.z))

    _link_obj(o_rig, col)
    _link_obj(o_body, col)
    for obj in o_eq.values():
        if obj is not None:
            _link_obj(obj, col)
    bpy.context.view_layer.update()

    # Chiseled square masculine jawline & chin before measuring beard/helmet landmarks
    _sculpt_rugged_operator_features(o_rig, o_body, o_eq)

    # Deep Matte SWAT Obsidian Shirt `(0.014, 0.017, 0.022)` + Dark Slate-Olive Cargo Trousers `(0.022, 0.026, 0.024)`
    _polish_actor_eyes_hair_wardrobe(
        o_eq,
        iris_major=(0.15, 0.25, 0.34),
        iris_minor=(0.05, 0.10, 0.16),
        iris_s4=(0.018, 0.032, 0.055),
        shirt_rgb_a=(0.014, 0.017, 0.022),
        shirt_rgb_b=(0.008, 0.010, 0.014),
        pants_rgb_a=(0.022, 0.026, 0.024),
        pants_rgb_b=(0.013, 0.016, 0.014),
        shoe_rgb_a=(0.014, 0.015, 0.018),
        shoe_rgb_b=(0.008, 0.009, 0.011),
        shirt_rough_range=(0.80, 0.90),
        pants_rough_range=(0.80, 0.90),
        shirt_sheen=0.14,
        pants_sheen=0.10,
        garment_spec_ior=0.12,
    )
    _make_body_materials_unique(o_body)
    # Rich tanned/warm rugged AgX skin tone — ZERO chalky/pale skin!
    warm_grade_mpfb_skin(o_body, gamma=1.28, saturation=1.24, value=0.74)

    # Tightened torso shrink (`-0.024m` body + `-0.018m` shirt torso DISPLACE before ARMATURE) -> ZERO vest clipping!
    _apply_underclothes_shrink(o_body, o_rig, torso_strength=0.024, limb_strength=0.0110)
    _apply_shirt_under_vest_shrink(o_eq.get("Shirt"), o_rig, strength=0.018)

    # Unlock `spine03` strictly in EDIT mode so Beat 1C sternum impact compresses thorax cleanly by 6mm
    _unlock_bones_edit_mode(o_rig, ("spine03",))

    # Build Special-Ops tactical gear & facial micro-details in clean rest pose BEFORE animating!
    o_accessories = _build_wrist_cuffs(
        o_rig, col, prefix="Officer_Obsidian",
        rgb_a=(0.014, 0.017, 0.022), rgb_b=(0.008, 0.010, 0.014),
    )
    o_accessories.extend(_apply_officer_tactical_gloves(o_rig, o_body, col))
    o_accessories.extend(_build_officer_facial_microdetails(o_rig, o_body, o_eq, col))
    o_accessories.extend(_build_officer_tactical_helmet_and_comms(o_rig, o_body, o_eq, col))
    _animate_officer(o_rig, base_z=o_base_z, total_frames=total_frames)

    return {
        "shooter": {
            "rig": s_rig,
            "body": s_body,
            "equipped": s_eq,
            "accessories": s_accessories,
            "height": float(s_res.get("height", 1.79)),
            "base_z": s_base_z,
        },
        "officer": {
            "rig": o_rig,
            "body": o_body,
            "equipped": o_eq,
            "accessories": o_accessories,
            "height": float(o_res.get("height", 1.79)),
            "base_z": o_base_z,
        },
        "shooter_rig": s_rig,
        "officer_rig": o_rig,
        "shooter_body": s_body,
        "officer_body": o_body,
    }
