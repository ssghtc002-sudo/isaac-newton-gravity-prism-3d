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
         wrapping cleanly onto `C.GUN_GRIP_WORLD = (-0.78, 0.00, 1.33)` with dynamic index-finger trigger squeeze
         (`f=46..58`), synchronized upward wrist/shoulder recoil kick matching `C.glock_recoil_offset_at(f)`
         (`f=58..94`), focus squint, and safe lowered low-ready stance in Beat 6 (`f=1531..1745`) looping back
         smoothly during `loop_whip_start` (`f=1755..1800`).
  2. `Armored_Officer` at `C.OFFICER_POS = (+1.10, 0.00, 0.00)`, `yaw_deg = -80.0` (faces `-X` tilted `10°` toward
     `-Y` camera for expressive front-3/4 face & eyes!):
       - Broader athletic hero build, neat matte dark-brown hair (`short04.mhclo`), deep tactical navy uniform
         (`mindfront_lusekofta.mhclo`), dark navy tactical trousers, black patrol boots, and matching navy cuffs.
       - AgX warm-graded 4K skin (`warm_grade_mpfb_skin`), photoreal catchlit eyes (`visible_shadow = False`),
         anatomical `0.8mm` glossy lower-lid wet tear-line meniscus (`IOR 1.333, Roughness 0.02`, Shadow-Ray bypass),
         and subtle rigged 3D eyebrow hair cards (medial upward fan -> lateral taper, `visible_shadow = False`).
       - Living micro-acting & kinetic recoil (`step=5` + dense `1-2f` windows `f=54..72`, `f=194..232`):
         * Beat 1A-1B (`f=1..197`): Braced athletic stance (`mc.apply_natural_stance`, bent forward-ready arms —
           ZERO A-pose!), chest breathing, eye saccades darting sharply toward Glock muzzle `5 frames` ahead of
           head brace (`f=52..58`), tense brow furrow & braced jaw (`<= 6.0°`).
         * Beat 1C Impact (`f=198..300`): Root X driven strictly by `C.OFFICER_POS[0] + C.officer_recoil_x_at(f)`
           (`0.065m` back-step/torso snap in exact lockstep with fitted tactical vest), staggered kinetic recoil
           chain (`chest -> shoulders/arms flinch -> head whiplash`), quick shock blink (`f=199..205`) snapping
           wide open before returning to `-5.0°` relaxed `orbicularis03` baseline, stunned gasp (`jaw = 11.5°`,
           strictly `<= 14.0°`!).
         * Beat 6 Survivor Showcase (`f=1531..1800`): Reset upright at `C.OFFICER_POS`, left arm raised via
           `mc.apply_arm_with_clavicle` presenting the cracked ceramic plate at `C.OFFICER_PLATE_HOLD_WORLD`,
           right hand resting gently beside the dented Kevlar chest patch, calm relieved breathing + subtle
           knowing lens glance (`eye saccades` leading slight head turn by `5 frames`)!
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
                node.inputs["Specular IOR Level"].default_value = 0.22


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
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.30,
        weave_scale=185.0,
    )
    _grade_garment_preserve_normals(
        equipped.get("Pants"),
        rgb_a=pants_rgb_a,
        rgb_b=pants_rgb_b,
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.16,
        weave_scale=120.0,
    )
    _grade_garment_preserve_normals(
        equipped.get("Shoes"),
        rgb_a=shoe_rgb_a,
        rgb_b=shoe_rgb_b,
        rough_lo=0.36,
        rough_hi=0.54,
        sheen=0.06,
        weave_scale=64.0,
    )


# ── V16 UnderClothes_Shrink (Includes upperarm/lowerarm; strictly stops before wrist/hand/neck/head/foot!) ──
def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """
    V16 Bone-Group + Zoned `UnderClothes_Shrink` (`DISPLACE` strictly BEFORE `ARMATURE`):
      - Explicitly includes `upperarm`, `lowerarm`, `shoulder`, `clavicle`, `spine`, `pelvis`,
        `breast`, `upperleg`, `lowerleg`.
      - Strictly excludes & tapers to 0.0 before `wrist`, `hand`, `finger`, `thumb`, `metacarpal`,
        `neck`, `head`, `jaw`, `eye`, `foot`, `toe`.
      - Applies `-0.011m` on arms/legs and `-0.0135m` on torso/pelvis to guarantee ZERO skin poke-through!
    """
    excl_prefixes = (
        "head", "neck", "jaw", "eye", "orbicularis", "oculi", "risorius", "oris", "levator",
        "tongue", "wrist", "hand", "finger", "thumb", "metacarpal", "foot", "toe",
    )
    torso_prefixes = ("spine", "pelvis", "breast", "hip")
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
    base_strength = 0.0135
    limb_ratio = 0.0110 / base_strength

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
        zone_mult = _lerp(limb_ratio, 1.0, torso_frac)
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
    """Measure exact eye centers, corneal front, skull ear width, and hair crown in character-rig space."""
    bpy.context.view_layer.update()
    inv_rig = rig.matrix_world.inverted()

    b_el = rig.data.bones.get("eye.L")
    b_er = rig.data.bones.get("eye.R")
    eye_l = b_el.head_local.copy() if b_el else Vector((+0.032, -0.075, 1.62))
    eye_r = b_er.head_local.copy() if b_er else Vector((-0.032, -0.075, 1.62))
    eye_radius = 0.012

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
    head_pts = [xf_b @ v.co for v in body.data.vertices if (xf_b @ v.co).z > eye_mid.z - 0.12]
    crown_z = max((p.z for p in head_pts), default=eye_mid.z + 0.13)
    hair_obj = equipped.get("Hair")
    if hair_obj is not None and len(hair_obj.data.vertices) > 0:
        xf_h = inv_rig @ hair_obj.matrix_world
        crown_z = max(crown_z, max((xf_h @ v.co).z for v in hair_obj.data.vertices))

    # Measure skull width near ear band (excluding hair spikes)
    ear_band = [p for p in head_pts if abs(p.z - (eye_mid.z - 0.008)) < 0.045 and p.y > eye_mid.y + 0.015]
    half_skull_x = max((abs(p.x) for p in ear_band), default=0.078)
    half_skull_x = C.clamp(half_skull_x, 0.074, 0.095)

    # Measure nose bridge front Y around eye level
    nose_band = [p for p in head_pts if abs(p.x) < 0.014 and abs(p.z - (eye_mid.z - 0.010)) < 0.024]
    nose_front_y = min((p.y for p in nose_band), default=cornea_front_y - 0.016)

    return {
        "eye_l": eye_l,
        "eye_r": eye_r,
        "eye_mid": eye_mid,
        "eye_radius": eye_radius,
        "cornea_front_y": cornea_front_y,
        "nose_front_y": nose_front_y,
        "half_skull_x": half_skull_x,
        "crown_z": crown_z,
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
      2. `Officer_EyebrowCards`: Subtle sculpted 3D eyebrow hair cards (`44` curved keratin blades per brow:
         steep medial upward fan -> smooth mid-arch -> tapered lateral tail, `visible_shadow = False`),
         weighted via `ARMATURE` modifier to nearest `equipped["Eyebrows"]` vertex so they deform cleanly
         with every brow furrow and shock raise!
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
            # Horizontal azimuth across front (-Y) of eyeball
            az = math.radians(_lerp(-28.0, +34.0, u)) * sgn
            # Lower lid natural crescent smile (`-17°` center -> `-9°` corners)
            el = math.radians(-17.0 + 8.0 * ((2.0 * u - 1.0) ** 2))
            dir_v = Vector((
                math.cos(el) * math.sin(az),
                -math.cos(el) * math.cos(az),
                math.sin(el),
            )).normalized()
            c_pt = eye_c + dir_v * r_arc
            # Taper softly to 40% radius at medial & lateral canthi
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

    # ── 2. Subtle 3D Eyebrow Hair Cards (`Officer_EyebrowCards`) ──
    mat_brow3d = _make_textured_solid_mat(
        "Mat_Officer_BrowHair3D",
        (0.044, 0.029, 0.019),
        (0.026, 0.017, 0.011),
        roughness=0.58,
        coat=0.0,
        sheen=0.04,
        noise_scale=650.0,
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
    n_hairs = 44

    for sgn, eye_c in ((+1.0, eye_l), (-1.0, eye_r)):
        side_pts = [p for p, _w in src_pts_rig if p.x * sgn > 0.004]
        x_lo = min((abs(p.x) for p in side_pts), default=0.013 * m_to_r)
        x_hi = max((abs(p.x) for p in side_pts), default=0.056 * m_to_r)
        x_lo = max(0.010 * m_to_r, x_lo)
        x_hi = max(x_lo + 0.032 * m_to_r, x_hi)

        # Build smoothed arch spine from actual brow vertices (or anatomical eye fallback)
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
            # Interpolate base point along brow arch + natural alternating upper/lower row scatter
            seg_f = u * n_bins
            i0 = min(n_bins - 1, int(math.floor(seg_f)))
            frac = seg_f - i0
            base = arch_pts[i0].lerp(arch_pts[i0 + 1], frac)
            row_jitter = ((hi % 3) - 1.0) * 0.0018 * m_to_r * (1.0 - 0.45 * u)
            base.z += row_jitter

            # Hair growth direction: steep medial upward fan -> mid-arch sweep -> sleek lateral taper!
            if u < 0.28:
                ang_deg = _lerp(72.0, 38.0, u / 0.28)
            elif u < 0.72:
                ang_deg = _lerp(38.0, 12.0, (u - 0.28) / 0.44)
            else:
                ang_deg = _lerp(12.0, -14.0, (u - 0.72) / 0.28)
            ang = math.radians(ang_deg)

            hair_len = _lerp(0.0068, 0.0080, math.sin(math.pi * u)) * (1.0 - 0.30 * (u ** 2)) * m_to_r
            half_w = _lerp(0.00046, 0.00032, u) * m_to_r

            # Direction along brow surface + slight outward lift (`-Y` forward from forehead)
            d_lat = Vector((sgn * math.cos(ang), 0.22 * math.cos(ang) * u, math.sin(ang))).normalized()
            n_fwd = Vector((sgn * 0.16 * u, -1.0, 0.08)).normalized()
            w_ax = d_lat.cross(n_fwd).normalized()

            p0 = base + n_fwd * (0.0003 * m_to_r)
            p1 = base + d_lat * (hair_len * 0.55) + n_fwd * (0.0009 * m_to_r)
            p2 = base + d_lat * hair_len + n_fwd * (0.0004 * m_to_r)

            v0l = bm_bc.verts.new(p0 - w_ax * half_w)
            v0r = bm_bc.verts.new(p0 + w_ax * half_w)
            v1l = bm_bc.verts.new(p1 - w_ax * (half_w * 0.72))
            v1r = bm_bc.verts.new(p1 + w_ax * (half_w * 0.72))
            v2 = bm_bc.verts.new(p2)
            vert_rig_coords.extend([p0, p0, p1, p1, p2])

            bm_bc.faces.new((v0l, v0r, v1r, v1l))
            bm_bc.faces.new((v1l, v1r, v2))

    # Build in rig-local space matching MPFB2 child objects so ARMATURE modifier deforms in exact lockstep!
    brow_cards_obj = _make_mesh_obj("Officer_EyebrowCards", bm_bc, [mat_brow3d], col)
    brow_cards_obj.matrix_world = rig.matrix_world.copy()
    brow_cards_obj.parent = rig
    _disable_shadow_and_caustics(brow_cards_obj)

    # Copy exact nearest-vertex weights from `equipped["Eyebrows"]` so 3D hairs move with `oculi01/02` furrows!
    vg_cache: dict[str, bpy.types.VertexGroup] = {}
    if src_pts_rig:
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
        _parent_to_bone_preserve_world(brow_cards_obj, rig, "head")

    parts.append(brow_cards_obj)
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
    """Character 2 — Hero Armored Officer (broader athletic build, dark-brown hair, deep tactical navy uniform)."""
    return {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.68,
        "weight": 0.50,
        "height": 0.62,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.79,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short01.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.055, 0.036, 0.022),
        "hair_tint_fac": 0.82,
        "hair_value_boost": 0.58,
        "hair_roughness": 0.62,
        "brow_tint_fac": 0.74,
        "iris_major_rgb": (0.18, 0.30, 0.42),
        "iris_minor_rgb": (0.07, 0.13, 0.20),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.04, 0.07, 0.14),
        "shirt_tint_fac": 0.86,
        "shirt_sat_override": 0.48,
        "shirt_value_boost": 0.68,
        "shirt_roughness": 0.78,
        "shirt_sheen": 0.28,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.032, 0.050, 0.095),
        "pants_tint_fac": 0.86,
        "pants_sat_override": 0.44,
        "pants_value_boost": 0.66,
        "pants_roughness": 0.78,
        "pants_sheen": 0.16,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.024, 0.026, 0.030),
        "shoe_tint_fac": 0.88,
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
        pitch_rad = math.radians(pitch_gun)
        r_fire_pos = Vector((gx0 + rx_gun, gy0 - 0.015, gz0 - 0.005 + 0.012 * recoil_n))
        l_fire_pos = Vector((gx0 + 0.014 + rx_gun, gy0 + 0.019, gz0 - 0.010 + 0.014 * recoil_n))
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


# ── Character 2 Choreography: Hero Armored Officer ──
def _animate_officer(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Armored_Officer` (Stage 1: Beats 1 & 6):
      - Sampled at `step=5` in active Beats 1 & 6 + dense `1-2f` windows `f=54..72` (muzzle saccade/brace)
        and `f=194..232` (point-blank 9mm chest slam & kinetic recoil cascade!).
      - Beat 1A-1B (`f=1..197`): Braced athletic stance (`mc.apply_natural_stance`, arms slightly bent
        forward-ready via `mc.apply_arm_with_clavicle` — ZERO A-pose!), chest breathing, eye saccades darting
        sharply toward Glock muzzle `5 frames` ahead of head brace (`f=52..58`), tense brow furrow & braced jaw (`<= 6°`).
      - Beat 1C Impact (`f=198..300`): Root X strictly `C.OFFICER_POS[0] + C.officer_recoil_x_at(f)` in exact
        lockstep with fitted vest (`0.065m` back-step/torso snap), staggered kinetic recoil (`chest -> shoulders/arms
        flinch -> head snap`), quick shock blink (`f=199..205`) snapping wide open (`-8.8°` on `f=210`), stunned
        gasp peaking at `jaw = 11.5°` (strictly `<= 14.0°`!), returning cleanly to `-5.0°` `orbicularis03` baseline.
      - Beat 6 Survivor Showcase (`f=1531..1800`): Reset upright at `C.OFFICER_POS`, left arm raised via
        `mc.apply_arm_with_clavicle` presenting the cracked ceramic plate at `C.OFFICER_PLATE_HOLD_WORLD`,
        right hand gently touching dented Kevlar chest patch, calm relieved breathing + knowing lens glance
        (`eye saccades` leading slight head turn by `5 frames`)!
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    kf_set: set[int] = set(range(1, 301, 5))
    kf_set.update(range(50, 73, 1))      # Dense 1f muzzle saccade (f=52..58) -> head brace window!
    kf_set.update(range(194, 233, 1))    # Dense 1f point-blank 9mm chest slam, shock blink & recoil peak!
    kf_set.update(range(233, 276, 3))    # Smooth post-impact recovery
    kf_set.update(range(301, 1531, 25))  # Sparse off-stage hold (Stages 2-5)
    kf_set.update(range(1531, total_frames + 1, 5))
    kf_set.update(range(1594, 1630, 2))  # Crisp 5-frame-ahead eye saccade -> knowing lens glance!
    kf_set.update({1, 52, 57, 58, 59, 62, 135, 197, 198, 201, 205, 210, 216, 240, 300, 1531, 1565, 1620, 1755, total_frames})
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    ox0, oy0 = C.OFFICER_POS[0], C.OFFICER_POS[1]
    px0, py0, pz0 = C.OFFICER_PLATE_HOLD_WORLD
    has_unlocked_spine3 = "spine03" in rig.pose.bones and not rig.data.bones["spine03"].use_connect

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)

        # ── STRICT LOCKSTEP ROOT X WITH `C.officer_recoil_x_at(f)` ──
        recoil_x = C.officer_recoil_x_at(ff)  # 0.0 outside Beat 1C; peaks +0.065m at f=216!

        # ── BEAT 1A–1B (`f=1..197`): Braced Athletic Stance & Muzzle-Lock Anticipation ──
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

            breath_rx = -math.sin(breath_ph) * 0.95
            torso_rx = _lerp(0.8, 2.2, u_head_brace) + breath_rx
            torso_ry = _lerp(0.4, 1.0, u_head_brace)
            torso_rz = _lerp(+1.5, -2.0, u_head_brace)  # Subtle brace while keeping vest & 3/4 face clean!

            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            # Remember Officer yaw=-80°: negative rz looks straight -X at Glock muzzle; positive rz turns toward -Y cam!
            head_pitch = _lerp(1.0, 4.0, u_head_brace) + 1.0 * u_flight_tense
            head_yaw = _lerp(-2.5, -7.5, u_head_brace)
            head_roll = _lerp(0.0, -2.0, u_head_brace)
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

            # Zero A-Pose: Braced athletic forward-ready arms via `mc.apply_arm_with_clavicle`!
            # (`ry = +30°/-30°` tucks MPFB2 A-pose cleanly to torso; `la_rx = -44°..-54°` bends elbows naturally forward!)
            tense_arm = 0.6 * u_head_brace + 0.4 * u_flight_tense
            ua_l = (-14.0 - 8.0 * tense_arm, +29.0 - 2.0 * tense_arm, -8.0 - 3.0 * tense_arm)
            la_l = (-44.0 - 10.0 * tense_arm, 0.0, -24.0 - 4.0 * tense_arm)
            ua_r = (-13.0 - 8.0 * tense_arm, -29.0 + 2.0 * tense_arm, +8.0 + 3.0 * tense_arm)
            la_r = (-42.0 - 10.0 * tense_arm, 0.0, +24.0 + 4.0 * tense_arm)
            mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
            mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
            for bn in ("clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "clavicle.R", "upperarm01.R", "lowerarm01.R", "wrist.R"):
                pb_b = rig.pose.bones.get(bn)
                if pb_b is not None:
                    _set_quat_continuous(pb_b, pb_b.rotation_quaternion.copy(), prev_quats, frame=f)

            hand_curl = _lerp(0.38, 0.72, tense_arm)
            _apply_tactical_fingers(rig, "L", "relaxed", curl=hand_curl, thumb_curl=0.55, frame=f)
            _apply_tactical_fingers(rig, "R", "relaxed", curl=hand_curl, thumb_curl=0.55, frame=f)

            # Eye saccades dart sharply `-12.5°` toward Glock muzzle at f=52..57 (5f AHEAD of head brace!)
            eye_yaw = _lerp(-5.0, -12.5, u_eye_muzzle) + 1.5 * u_head_brace
            eye_pitch = _lerp(0.5, 2.5, u_eye_muzzle)
            brow_lift = _lerp(-0.18, -0.46, u_head_brace)
            jaw_deg = C.clamp(_lerp(1.2, 4.8, u_head_brace) + 0.6 * u_flight_tense, 0.0, 5.8)  # Strictly <= 6.0°!
            wide_flash = _smoother_range(52.0, 58.0, ff) * (1.0 - _smoother_range(64.0, 74.0, ff)) * 0.45

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=jaw_deg, brow_lift=brow_lift, smile=-0.16 * u_head_brace,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch, lip_narrow=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.22 * u_flight_tense, wide_amt=wide_flash, forced_blink=0.0,
                blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 1C IMPACT (`f=198..300`): Exact `C.officer_recoil_x_at(f)` + Kinetic Recoil Chain ──
        elif ff <= 300.0:
            dt = ff - float(C.EV["vest_hit_9mm"])  # 0 at f=198, 12 at f=210, 18 at f=216!

            # Staggered kinetic recoil chain:
            #   1) Chest snap: peaks fast at dt=10..14 (f=208..212), synced to `Officer_Vest_Root` (-3.2° tilt!)
            #   2) Shoulder/arm inward guard flinch: lags +3f, peaks dt=14..18 (f=212..216)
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

            # Chest snaps back cleanly (`-4.8°` synced inside `Officer_Vest_Root` `-3.2°` pitch so zero shirt clipping!)
            torso_rx = 2.2 - 7.0 * u_chest + 1.8 * u_chest_check - math.sin(breath_ph) * 1.1
            torso_ry = 1.0 - 2.4 * u_chest
            torso_rz = -2.0 + 4.5 * u_chest  # Subtle turn revealing stunned expression cleanly to -Y cam!
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, +0.004 * u_chest, -0.002 * u_chest, frame=f)

            # Head whips back dramatically at peak impact (`-13.5°`), then looks down in disbelief toward chest dent!
            head_pitch = 5.0 + 5.8 * u_head_fwd_lag - 18.5 * u_head_snap + 13.5 * u_chest_check
            head_yaw = -7.5 + 14.0 * u_head_snap + 7.5 * u_chest_check
            head_roll = -2.0 + 7.5 * u_head_snap - 2.5 * u_chest_check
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

            # Arms flinch sharply upward/inward guarding chest without blocking face or impact center!
            ua_l = (-22.0 - 28.0 * u_arm_flinch, +27.0 - 6.0 * u_arm_flinch, -11.0 - 10.0 * u_arm_flinch)
            la_l = (-54.0 - 22.0 * u_arm_flinch, 0.0, -28.0 - 10.0 * u_arm_flinch)
            ua_r = (-21.0 - 28.0 * u_arm_flinch, -27.0 + 6.0 * u_arm_flinch, +11.0 + 10.0 * u_arm_flinch)
            la_r = (-52.0 - 22.0 * u_arm_flinch, 0.0, +28.0 + 10.0 * u_arm_flinch)
            mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
            mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
            for bn in ("clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "clavicle.R", "upperarm01.R", "lowerarm01.R", "wrist.R"):
                pb_b = rig.pose.bones.get(bn)
                if pb_b is not None:
                    _set_quat_continuous(pb_b, pb_b.rotation_quaternion.copy(), prev_quats, frame=f)

            # Startled `"shock"` splayed fingers at impact -> tense recovery grip
            splay_shock = 0.78 * u_arm_flinch
            curl_shock = _lerp(0.68, 0.18, u_arm_flinch)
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
            jaw_deg = C.clamp(4.5 + 7.0 * u_gasp, 0.0, 11.5)
            brow_lift = _lerp(-0.46, +0.58, _smoother_range(6.0, 14.0, dt)) - 0.36 * u_chest_check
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
            kb = _lerp(0.22, 0.06, u_reset)
            breath_ph = t_s * 1.85
            mc.apply_natural_stance(rig, frame=f, weight_shift=0.12, breath_phase=breath_ph, knee_bend=kb)
            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)
            for bname in ("spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "head"):
                _set_char_rot_cont(rig, bname, 0.0, 0.0, 0.0, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)
            mc.apply_arm_with_clavicle(rig, "L", (-14.0, +28.0, -8.0), (-42.0, 0.0, -20.0), frame=f)
            mc.apply_arm_with_clavicle(rig, "R", (-14.0, -28.0, +8.0), (-42.0, 0.0, +20.0), frame=f)
            _apply_tactical_fingers(rig, "L", "relaxed", curl=0.45, frame=f)
            _apply_tactical_fingers(rig, "R", "relaxed", curl=0.45, frame=f)
            mc.apply_facial_acting(
                rig, t=t_s, frame=f, jaw_open_deg=0.8, brow_lift=0.0, smile=0.10,
                blink_period=3.10, blink_phase=1.45, eye_yaw_deg=0.0, eye_pitch_deg=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=0.0, squint_amt=0.0, wide_amt=0.0,
                forced_blink=0.0, blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 6 SURVIVOR SHOWCASE (`f=1531..1800`): Cracked Plate Presentation & Knowing Lens Glance! ──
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

            breath_rx = -math.sin(breath_ph) * 0.95
            torso_rx = -0.8 + breath_rx
            torso_ry = -0.6
            torso_rz = _lerp(+3.5, +7.0, u_head_lens) * (1.0 - 0.4 * u_loop_end)
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            # Calm glance briefly at cracked plate -> knowing turn directly into `-Y` lens!
            head_pitch = _lerp(+4.5, -1.2, u_head_lens) + 0.6 * math.sin(breath_ph)
            head_yaw = _lerp(+5.5, +17.5, u_head_lens) * (1.0 - 0.55 * u_loop_end)
            head_roll = _lerp(+1.0, -2.2, u_head_lens)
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

            # LEFT ARM: Raised via `mc.apply_arm_with_clavicle` + exact wrap cradling the lower-outer edge
            # of `Beat6_Cracked_Plate` (`armor_cutaway_asset.py` trajectory: t_rev + sway!) so fingers stay
            # glued to the cracked ceramic plate rim while leaving the spiderweb impact center 100% clear!
            t_rev = C.smoothstep((ff - 1565.0) / 55.0)
            sway_p = math.sin((ff - 1565.0) * 0.045) * t_rev
            plate_c = Vector((px0 - 0.020 * t_rev, py0 - 0.015 * t_rev, pz0 + 0.036 * t_rev + 0.005 * sway_p))
            plate_rot = Euler((
                math.radians(6.0 + 4.0 * sway_p),
                math.radians(-8.0 + 13.0 * t_rev),
                math.radians(-24.0 + 16.0 * t_rev + 3.0 * sway_p),
            ), "XYZ").to_matrix()
            # Lower-outer corner rim in plate-local coords (`0.25m Y x 0.30m Z x 0.018m X`) -> zero crack cover!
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

            # RIGHT ARM: Gently touches dented Kevlar chest patch right beside `C.OFFICER_VEST_HIT`
            # (leaving center bullet dent cleanly visible to the lens!)
            r_chest_tgt = Vector((0.91, +0.045, 1.325 + 0.006 * math.sin(breath_ph)))
            r_chest_fwd = Vector((-0.34, -0.90, +0.26)).normalized()
            r_chest_palm = Vector((+0.92, -0.34, -0.18)).normalized()
            r_chest_pole = Vector((+0.26, +0.78, -0.56)).normalized()
            _pose_clavicle_arm_to_world_target(
                rig, "R",
                grip_target_w=(r_chest_tgt.x, r_chest_tgt.y, r_chest_tgt.z),
                hand_fwd_w=(r_chest_fwd.x, r_chest_fwd.y, r_chest_fwd.z),
                hand_palm_w=(r_chest_palm.x, r_chest_palm.y, r_chest_palm.z),
                pole_w=(r_chest_pole.x, r_chest_pole.y, r_chest_pole.z),
                clav_ua_hint_deg=(-36.0, -22.0, +16.0),
                prev_quats=prev_quats,
                palm_offset_m=0.012,
                frame=f,
            )
            _apply_tactical_fingers(rig, "R", "present", curl=0.22, splay=0.12, thumb_curl=0.26, frame=f)

            # Calm relieved knowing glance right into the lens (`eye saccades` lead head by 5 frames!)
            eye_yaw = _lerp(+3.0, +14.5, u_eye_lens) - 4.0 * u_head_lens
            eye_pitch = _lerp(+8.0, -0.8, u_eye_lens)
            brow_lift = _lerp(+0.04, +0.14, u_head_lens)
            smile_val = _lerp(0.10, 0.28, u_head_lens)

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=0.7, brow_lift=brow_lift, smile=smile_val,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch, lip_narrow=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.0, wide_amt=0.0, forced_blink=0.0,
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
    _apply_underclothes_shrink(s_body, s_rig)

    s_accessories = _build_wrist_cuffs(
        s_rig, col, prefix="Shooter_Slate",
        rgb_a=(0.135, 0.155, 0.185), rgb_b=(0.082, 0.095, 0.116),
    )
    s_accessories.extend(_build_shooter_range_gear(s_rig, s_body, s_eq, mats, col))
    _animate_shooter(s_rig, base_z=s_base_z, total_frames=total_frames)

    # ── 2. Character 2 — Hero Armored Officer ──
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

    _polish_actor_eyes_hair_wardrobe(
        o_eq,
        iris_major=(0.18, 0.30, 0.42),
        iris_minor=(0.07, 0.13, 0.20),
        iris_s4=(0.025, 0.048, 0.080),
        shirt_rgb_a=(0.04, 0.07, 0.14),
        shirt_rgb_b=(0.022, 0.040, 0.088),
        pants_rgb_a=(0.032, 0.050, 0.095),
        pants_rgb_b=(0.018, 0.030, 0.058),
        shoe_rgb_a=(0.024, 0.026, 0.030),
        shoe_rgb_b=(0.013, 0.014, 0.017),
    )
    _make_body_materials_unique(o_body)
    warm_grade_mpfb_skin(o_body)
    _apply_underclothes_shrink(o_body, o_rig)

    # Unlock `spine03` strictly in EDIT mode so Beat 1C sternum impact compresses thorax cleanly by 6mm
    _unlock_bones_edit_mode(o_rig, ("spine03",))

    o_accessories = _build_wrist_cuffs(
        o_rig, col, prefix="Officer_Navy",
        rgb_a=(0.038, 0.066, 0.134), rgb_b=(0.020, 0.036, 0.082),
    )
    o_accessories.extend(_build_officer_facial_microdetails(o_rig, o_body, o_eq, col))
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
