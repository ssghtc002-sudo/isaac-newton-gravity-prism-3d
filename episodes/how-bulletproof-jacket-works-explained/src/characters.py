"""
characters.py — V16 Photoreal 4K MakeHuman MPFB2 Brand-New Hero Characters & Comedy Survivor Acting
for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(v2.0 — 60 fps, 2100 frames, 35.0 s, 9:16 Portrait).

100% FRESH, ZERO-CLONE HERO CHARACTERS (replaces old SWAT helmet character completely!):

  1. `Hero_Bodyguard` (returned under `"operator"` / `"officer"` / `"bodyguard"` keys)
     at `C.OPERATOR_POS = (1.35, 0.00, 0.00)`, `yaw_deg = -90.0` (MPFB2 rest `-Y` rotated `-90°` -> faces `-X`):
       - **Elite Secret-Service / John-Wick Style Tactical Bodyguard** — ZERO bulky helmet!
         100% uncovered expressive face so Beat 3 chest-impact shock & Beat 7 viral comedy smirk/eyebrow
         raise read 10/10 in Native 4K!
       - Charismatic athletic early-30s male MPFB2 4K skin (`warm_grade_mpfb_skin`), sculpted chiseled
         jawline & cheekbones, subtle light `1.4–2.1 mm` designer stubble (`Bodyguard_LightStubble`),
         **styled sculpted 3D dark swept-back hair with clean faded sides** (`Bodyguard_SweptHair`,
         crown strictly `<= 1.81 m < C.OPERATOR_HELMET_CROWN_Z = 1.835 m`), bold 3D arched eyebrows
         (`Bodyguard_EyebrowCards`), crystal-clear catchlit hazel-amber eyes (`visible_shadow=False`,
         copied `EnhancedEye` tree, Fresnel Glossy cornea) + `0.8 mm` wet lower-lid tear meniscus
         (`Bodyguard_TearMeniscus`).
       - **Signature Accessories**: Sleek coiled translucent **Secret-Service acoustic earpiece**
         behind his camera-facing left ear (`Bodyguard_AcousticEarpiece`), **matte brushed titanium
         tactical wristwatch** on his left wrist (`Bodyguard_TitaniumWatch`), and **sleek satin-matte
         black leather tactical gloves** (`Bodyguard_LeatherGloveTrim_L/R`).
       - **High-Contrast Wardrobe**: Crisp **midnight-navy / deep slate-blue long-sleeve fitted tactical
         shirt** `(0.045, 0.085, 0.145)` so the jet-black MOLLE bulletproof vest pops sharply off his
         torso, dark charcoal tailored tactical trousers, polished black leather boots, and bind-space
         `UnderClothes_Shrink` (`-0.024 m` torso / `-0.011 m` arms) + `Torso_UnderVest_Shrink` (`-0.018 m`)
         strictly BEFORE `ARMATURE` for ZERO vest clipping!
       - **Acting Arc (`f=1..2100`, hidden cleanly during Stage 2 `f=811..1860`)**:
         * Beats 1–2 (`f=1..570`): Poised tactical stance facing `-X`, low unobstructed arms (`Z <= 1.15 m`),
           eyes locking onto muzzle & tracking incoming slow-mo bullet.
         * Beat 3 (`f=571..810`): Visceral chest impact recoil at `EV["vest_hit_9mm"]=600` synced to
           `C.operator_recoil_m_at(f)` (`spine -> chest -> shoulders -> head` kinetic chain, gasp
           `jaw <= 12.6°`, `-5.0° orbicularis03`, shock blink -> wide disbelief).
         * Beat 7A (`f=1861..2045`) — **HILARIOUS VIRAL SURVIVOR PAYOFF**:
           1. `f=1861..1905` (`EV["funny_look_down"]=1880`): Head & eyes drop sharply to smoking chest vest
              (`pitch +24.5°`), stunned eyebrow lift & exhale.
           2. `f=1905..1955` (`EV["funny_pluck_bullet"]=1925`): Right gloved hand pinches the flattened
              mushroomed bullet out of the vest and lifts it cleanly along `C.beat7_plucked_bullet_world_at(f)`!
           3. `f=1955..1995` (`EV["funny_flick_away"]=1972`): Direct eye contact into `-Y` camera lens +
              **cocky asymmetric one-eyebrow raise + smug half-grin + subtle chin nod** as he casually
              **FLICKS** the flattened bullet away!
           4. `f=1995..2045` (`EV["funny_shoulder_brush"]=2008` & `2026`): Open right hand sweeps across
              his camera-facing left shoulder (`C.OPERATOR_LEFT_SHOULDER_WORLD`) **TWICE** brushing dust off
              like *"No big deal!"*, holding his cool smirk to `loop_whip_start=2045`!
           5. `f=2045..2100`: Smooth reset to EXACT Frame-1 tactical stance (`0.000 mm` loop lock!).

  2. `Ballistic_Marksman` (returned under `"shooter"` / `"marksman"` keys)
     at `C.SHOOTER_POS = (-1.65, 0.00, 0.00)`, `yaw_deg = +90.0` (MPFB2 rest `-Y` rotated `+90°` -> faces `+X`):
       - **Modern Ballistics Test Marksman** — completely fresh face, athletic build, short crisp dark
         hair, warm olive-tan AgX skin, dark brown catchlit eyes, wraparound clear safety glasses
         (`mats["ballistic_glass"]` + Shadow-Ray bypass), sleek low-profile electronic range ear-pro
         with burnt-rust accent trim, **two-tone crisp dark-graphite & warm-burnt-rust `(0.28, 0.10, 0.06)`
         ballistic test jacket**, dark slate range trousers, matte range boots, and sleek dark tactical
         gloves locked onto `C.GUN_GRIP_WORLD = (-1.15, 0.00, 1.33)` with trigger squeeze (`f=46..68`),
         recoil (`C.glock_recoil_offset_at(f)`), hidden during `f=811..1860`, exact Frame-1 match at `f=2100`!
"""
from __future__ import annotations

import inspect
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

import explainer_contract as C  # noqa: E402
import mpfb_characters as mc  # noqa: E402

try:
    from explainer_materials import warm_grade_mpfb_skin as _ext_warm_grade_mpfb_skin  # type: ignore[import-not-found]
except Exception:
    _ext_warm_grade_mpfb_skin = None


# ── Pure-Python Math Helpers ──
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


def _pulse_bell(edge0: float, peak: float, edge1: float, x: float) -> float:
    """Smooth 0 -> 1 -> 0 asymmetric bell peaking cleanly at `peak`."""
    if x <= edge0 or x >= edge1:
        return 0.0
    if x <= peak:
        return _smoother_range(edge0, peak, x)
    return 1.0 - _smoother_range(peak, edge1, x)


# ── V16 AgX Non-Destructive MPFB2 4K Skin Grading Wrapper + Safe Fallback ──
def _set_bsdf_input(bsdf: bpy.types.Node, name: str, value: Any) -> None:
    sock = bsdf.inputs.get(name)
    if sock is not None and not sock.is_linked:
        try:
            sock.default_value = value
        except Exception:
            pass


def _warm_grade_mpfb_skin_local(
    body_obj: bpy.types.Object,
    gamma: float = 1.18,
    saturation: float = 1.18,
    value: float = 0.82,
) -> None:
    """
    Blender 5.3 AgX warm 4K skin grading:
      - Copies shared materials & nested `GROUP` node trees per actor.
      - Inserts `ShaderNodeGamma(gamma) -> ShaderNodeHueSaturation(Hue=0.495, Sat=saturation, Val=value)`
        directly on linked `Principled BSDF.Base Color`, preserving 4K pores/lips/brows.
      - Tunes `Roughness = 0.44`, `Specular IOR Level = 0.42`, `Subsurface Weight = 0.26`,
        `Subsurface Radius = (1.0, 0.35, 0.20)` (`RANDOM_WALK_SKIN`).
    """
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    visited: set[int] = set()

    def _walk(nt: bpy.types.NodeTree | None) -> None:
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

                _set_bsdf_input(node, "Roughness", 0.44)
                _set_bsdf_input(node, "Specular IOR Level", 0.42)
                if "Specular" in node.inputs and "Specular IOR Level" not in node.inputs:
                    _set_bsdf_input(node, "Specular", 0.42)
                _set_bsdf_input(node, "Subsurface Weight", 0.26)
                _set_bsdf_input(node, "Subsurface Radius", (1.0, 0.35, 0.20))
                if hasattr(node, "subsurface_method"):
                    try:
                        node.subsurface_method = "RANDOM_WALK_SKIN"
                    except TypeError:
                        try:
                            node.subsurface_method = "RANDOM_WALK"
                        except Exception:
                            pass

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _walk(mat.node_tree)


def _apply_warm_skin_grade(
    body_obj: bpy.types.Object,
    gamma: float = 1.18,
    saturation: float = 1.18,
    value: float = 0.82,
) -> None:
    """Delegate to `explainer_materials.warm_grade_mpfb_skin` when available, else local V16 fallback."""
    if _ext_warm_grade_mpfb_skin is not None:
        try:
            params = inspect.signature(_ext_warm_grade_mpfb_skin).parameters
            if {"gamma", "saturation", "value"}.issubset(params.keys()):
                _ext_warm_grade_mpfb_skin(body_obj, gamma=gamma, saturation=saturation, value=value)
                return
            _ext_warm_grade_mpfb_skin(body_obj)
            return
        except Exception:
            pass
    _warm_grade_mpfb_skin_local(body_obj, gamma=gamma, saturation=saturation, value=value)


# ── Collection, Mesh, Parenting, Edit-Mode & Visibility Helpers (Blender 5.3 Safe!) ──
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
    """Disable `use_connect` strictly in EDIT mode (`edit_bones`) for Blender 5.3 safety."""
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
    if cyc is not None:
        if hasattr(cyc, "cast_shadow"):
            try:
                cyc.cast_shadow = False
            except Exception:
                pass
        if hasattr(cyc, "is_caustics_caster"):
            try:
                cyc.is_caustics_caster = False
            except Exception:
                pass


def _animate_stage1_visibility(
    objs: list[bpy.types.Object],
    hide_start: int = 811,
    show_return: int = 1861,
) -> None:
    """
    Cleanly hide Stage-1 actors & accessories during Stage 2 Cutaway (`f=811..1860`) using
    `CONSTANT` interpolation on `hide_render` and `hide_viewport` (Blender 5.3 Slotted-Action safe).
    """
    seen: set[int] = set()
    for obj in objs:
        if obj is None:
            continue
        ptr = obj.as_pointer() if hasattr(obj, "as_pointer") else id(obj)
        if ptr in seen:
            continue
        seen.add(ptr)

        for frame_i, hidden in ((1, False), (hide_start, True), (show_return, False)):
            obj.hide_render = hidden
            obj.hide_viewport = hidden
            obj.keyframe_insert("hide_render", frame=frame_i)
            obj.keyframe_insert("hide_viewport", frame=frame_i)

        ad = getattr(obj, "animation_data", None)
        act = ad.action if ad is not None else None
        if act is not None:
            for fc in C.iter_action_fcurves(act):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


# ── Self-Contained Blender 5.3 Safe Accessory Material Builders ──
def _make_textured_solid_mat(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    roughness: float = 0.44,
    metallic: float = 0.0,
    coat: float = 0.0,
    sheen: float = 0.0,
    anisotropic: float = 0.0,
    spec_ior: float | None = None,
    noise_scale: float = 420.0,
    bump_strength: float = 0.14,
    bump_dist: float = 0.0006,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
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
    if "Anisotropic" in bsdf.inputs and anisotropic > 0.0:
        bsdf.inputs["Anisotropic"].default_value = anisotropic
    if spec_ior is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if emission_rgb is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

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
    """Crystal-clear polycarbonate safety glasses lens with Shadow-Ray bypass (zero eye darkening)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.985, 0.992, 1.0, 1.0)

    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.022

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


def _make_acoustic_silicone_mat(name: str = "Mat_Bodyguard_AcousticTube") -> bpy.types.Material:
    """Translucent frosted Secret-Service acoustic coil silicone (`IOR 1.44`, Shadow-Ray bypass)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["IOR"].default_value = 1.44
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.78
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], sh_mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], sh_mix.inputs[2])

    nt.links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_tear_meniscus_mat(name: str = "Mat_Bodyguard_TearMeniscus") -> bpy.types.Material:
    """V16 `0.8 mm` lower-lid wet tear meniscus (`IOR = 1.333`, `Roughness = 0.02`) + Shadow-Ray bypass."""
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


# ── Per-Actor Material Isolation, Photoreal Eyes, Matte Hair & Garment Grading ──
def _make_body_materials_unique(body_obj: bpy.types.Object) -> None:
    """Copy shared skin materials & nested ShaderNodeGroups per actor before AgX skin grading."""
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
    Ensure V16 photoreal cornea inside an independent copied `EnhancedEye` node group:
      - Shadow-floor emission `0.025` gated by `InnerOuterLayerColorSwitch` (pupil `0.0`)
      - Outer cornea: Camera-ray front-facing `LayerWeight(Fresnel, Blend=0.34)` mixing
        `Transparent` + `Glossy(Roughness=0.014)` (`Backfacing`/non-camera -> `Transparent`).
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


def _polish_matte_hair_bsdf(
    hair_obj: bpy.types.Object | None,
    roughness: float = 0.56,
    spec_ior: float = 0.20,
) -> None:
    """Eliminate plastic hair glare while keeping MPFB2 2K alpha hairline & normal maps."""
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
                    n.inputs["Sheen Weight"].default_value = 0.05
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
    sheen: float = 0.26,
    weave_scale: float = 190.0,
    spec_ior: float = 0.22,
    coat: float = 0.0,
) -> None:
    """Object-space tactical fabric grading preserving 100% of MPFB2 2K fabric normals (Blender 5.3 safe)."""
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
            noise.inputs["Scale"].default_value = 34.0
            noise.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            mix_f = nt.nodes.new("ShaderNodeMath")
            mix_f.operation = "MULTIPLY_ADD"
            mix_f.use_clamp = True
            nt.links.new(wave.outputs["Fac"], mix_f.inputs[0])
            mix_f.inputs[1].default_value = 0.36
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
                node.inputs["Coat Weight"].default_value = coat
            if "Sheen Weight" in node.inputs:
                node.inputs["Sheen Weight"].default_value = sheen
            if "Specular IOR Level" in node.inputs:
                node.inputs["Specular IOR Level"].default_value = spec_ior


def _grade_marksman_two_tone_jacket(
    shirt_obj: bpy.types.Object | None,
    body_rgb_a: tuple[float, float, float] = (0.044, 0.048, 0.055),
    body_rgb_b: tuple[float, float, float] = (0.026, 0.029, 0.034),
    rust_rgb_a: tuple[float, float, float] = (0.28, 0.10, 0.06),
    rust_rgb_b: tuple[float, float, float] = (0.18, 0.062, 0.036),
) -> None:
    """
    Modern Ballistics Test Marksman two-tone jacket shader (Object-space, preserving 2K MPFB2 normals!):
      - Main torso & forearms: crisp dark graphite `(0.044, 0.048, 0.055)`.
      - Upper shoulder & upper-sleeve yoke panels (top 27% of jacket Z): warm burnt-rust
        ballistic test accent `(0.28, 0.10, 0.06)` with crisp woven panel transition!
    """
    if shirt_obj is None or not shirt_obj.data.vertices:
        return
    zs = [v.co.z for v in shirt_obj.data.vertices]
    z_min, z_max = min(zs), max(zs)
    z_span = max(0.25, z_max - z_min)
    z_yoke_lo = z_max - z_span * 0.285
    z_yoke_hi = z_max - z_span * 0.255

    for slot in shirt_obj.material_slots:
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
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

            # Crisp shoulder/yoke Z mask (slightly scalloped down outer sleeves via |X|)
            abs_x = nt.nodes.new("ShaderNodeMath")
            abs_x.operation = "ABSOLUTE"
            nt.links.new(sep.outputs["X"], abs_x.inputs[0])

            arm_drop = nt.nodes.new("ShaderNodeMath")
            arm_drop.operation = "MULTIPLY_ADD"
            nt.links.new(abs_x.outputs["Value"], arm_drop.inputs[0])
            arm_drop.inputs[1].default_value = 0.26
            nt.links.new(sep.outputs["Z"], arm_drop.inputs[2])

            yoke_mr = nt.nodes.new("ShaderNodeMapRange")
            yoke_mr.interpolation_type = "SMOOTHSTEP"
            yoke_mr.clamp = True
            yoke_mr.inputs["From Min"].default_value = z_yoke_lo
            yoke_mr.inputs["From Max"].default_value = z_yoke_hi
            yoke_mr.inputs["To Min"].default_value = 0.0
            yoke_mr.inputs["To Max"].default_value = 1.0
            nt.links.new(arm_drop.outputs["Value"], yoke_mr.inputs["Value"])

            # Technical ripstop weave & subtle tonal variation
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 210.0
            wave.inputs["Distortion"].default_value = 1.2
            nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 38.0
            noise.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            tex_f = nt.nodes.new("ShaderNodeMath")
            tex_f.operation = "MULTIPLY_ADD"
            tex_f.use_clamp = True
            nt.links.new(wave.outputs["Fac"], tex_f.inputs[0])
            tex_f.inputs[1].default_value = 0.34
            nt.links.new(noise.outputs["Fac"], tex_f.inputs[2])

            # Graphite base color mix (Blender 5.3 RGBA sockets: inputs[6], inputs[7], outputs[2])
            mix_gr = nt.nodes.new("ShaderNodeMix")
            mix_gr.data_type = "RGBA"
            nt.links.new(tex_f.outputs["Value"], mix_gr.inputs[0])
            mix_gr.inputs[6].default_value = (*body_rgb_a, 1.0)
            mix_gr.inputs[7].default_value = (*body_rgb_b, 1.0)

            # Warm burnt-rust yoke color mix
            mix_ru = nt.nodes.new("ShaderNodeMix")
            mix_ru.data_type = "RGBA"
            nt.links.new(tex_f.outputs["Value"], mix_ru.inputs[0])
            mix_ru.inputs[6].default_value = (*rust_rgb_a, 1.0)
            mix_ru.inputs[7].default_value = (*rust_rgb_b, 1.0)

            # Final two-tone panel blend
            mix_final = nt.nodes.new("ShaderNodeMix")
            mix_final.data_type = "RGBA"
            nt.links.new(yoke_mr.outputs["Result"], mix_final.inputs[0])
            nt.links.new(mix_gr.outputs[2], mix_final.inputs[6])
            nt.links.new(mix_ru.outputs[2], mix_final.inputs[7])
            nt.links.new(mix_final.outputs[2], bc)

            r_in = node.inputs.get("Roughness")
            if r_in is not None:
                for lk in list(r_in.links):
                    nt.links.remove(lk)
                mr_r = nt.nodes.new("ShaderNodeMapRange")
                mr_r.clamp = True
                mr_r.inputs["To Min"].default_value = 0.70
                mr_r.inputs["To Max"].default_value = 0.84
                nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
                nt.links.new(mr_r.outputs["Result"], r_in)

            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.0
            if "Sheen Weight" in node.inputs:
                node.inputs["Sheen Weight"].default_value = 0.24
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
    shirt_rough_range: tuple[float, float] = (0.72, 0.86),
    pants_rough_range: tuple[float, float] = (0.74, 0.88),
    shoe_rough_range: tuple[float, float] = (0.30, 0.46),
    shirt_sheen: float = 0.24,
    pants_sheen: float = 0.14,
    garment_spec_ior: float = 0.20,
    grade_shirt: bool = True,
) -> None:
    """Apply V16 copied photoreal eye trees, matte hair, and distinct high-contrast garment finishes."""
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
                    # Copy per actor so Marksman and Bodyguard NEVER share eye node trees!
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
                        n.inputs["Roughness"].default_value = 0.68
                    if "Coat Weight" in n.inputs:
                        n.inputs["Coat Weight"].default_value = 0.0
                    if "Sheen Weight" in n.inputs:
                        n.inputs["Sheen Weight"].default_value = 0.0
                    if "Specular IOR Level" in n.inputs:
                        n.inputs["Specular IOR Level"].default_value = 0.16

    _polish_matte_hair_bsdf(equipped.get("Hair"), roughness=0.56, spec_ior=0.20)

    if grade_shirt:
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
        rough_lo=shoe_rough_range[0],
        rough_hi=shoe_rough_range[1],
        sheen=0.05,
        weave_scale=64.0,
        spec_ior=0.28,
        coat=0.18,
    )


# ── V16 UnderClothes_Shrink (Includes upperarm/lowerarm; stops cleanly before wrist/hand/neck/foot) ──
def _apply_underclothes_shrink(
    body: bpy.types.Object,
    torso_strength: float = 0.0135,
    limb_strength: float = 0.0110,
) -> None:
    """
    Apply bind-space `UnderClothes_Shrink` (`DISPLACE` strictly BEFORE `ARMATURE`):
      - Covers `spine/chest/pelvis/breast` (`-torso_strength`) and `upperarm/lowerarm/shoulder/
        clavicle/upperleg/lowerleg` (`-limb_strength`, `-0.011 m`).
      - Strictly excludes & tapers cleanly to 0 before `wrist/hand/finger/thumb/neck/head/foot/toe`.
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

    arm_idx = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(body.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(body.modifiers, "move"):
            body.modifiers.move(cur_idx, arm_idx)


def _apply_shirt_under_vest_shrink(
    shirt_obj: bpy.types.Object | None,
    strength: float = 0.018,
) -> None:
    """
    Bind-space `Torso_UnderVest_Shrink` (`DISPLACE` strictly BEFORE `ARMATURE`) on Bodyguard's
    midnight-navy tactical shirt so ZERO shirt fabric pokes through the black MOLLE bulletproof vest
    while keeping the navy collar, shoulders, and sleeves full, sharp, and high-contrast!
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
    z_top_fade0 = 1.49
    z_top_fade1 = 1.55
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

    arm_idx = next((i for i, m in enumerate(shirt_obj.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(shirt_obj.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(shirt_obj.modifiers, "move"):
            shirt_obj.modifiers.move(cur_idx, arm_idx)


# ── Exact Rig/Quaternion Kinematics & Analytical 2-Bone Arm Solver ──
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
    hand: str,
    base_pose: str,
    curl: float,
    index_curl: float | None = None,
    splay: float = 0.0,
    thumb_curl: float = 0.55,
    frame: int | None = None,
) -> None:
    """
    Call `mc.apply_hand_gesture(rig, hand.lower(), base_pose.lower(), frame=frame)` with strictly
    lowercase hand keys (`"left"`, `"right"`) and refine exact 5-digit curl/pinch/flick/brush angles.
    """
    hand_l = "left" if hand.lower().startswith("l") else "right"
    side_u = "L" if hand_l == "left" else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    mc.apply_hand_gesture(rig, hand_l, base_pose.lower(), frame=frame)

    c_main = C.clamp(float(curl), 0.0, 1.0)
    c_idx = C.clamp(float(index_curl if index_curl is not None else curl), 0.0, 1.0)
    sp = C.clamp(float(splay), 0.0, 1.2)
    c_thm = C.clamp(float(thumb_curl), 0.0, 1.0)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)

    for d_slot, f_idx in enumerate(digit_indices):
        c_here = c_idx if d_slot == 0 else c_main
        base_deg = _lerp(5.0, 74.0, c_here) + (0.0 if d_slot == 0 else d_slot * 2.0)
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

    thm_deg = _lerp(6.0, 46.0, c_thm)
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
    hand: str,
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
    Drive biomechanical clavicle coupling via `mc.apply_arm_with_clavicle(rig, hand.lower(), ...)`
    and solve `upperarm01`, `lowerarm01`, and `wrist` analytically onto exact world targets
    (`< 2 mm` error on `C.GUN_GRIP_WORLD`, `C.beat7_plucked_bullet_world_at`, and shoulder brush!).
    """
    hand_l = "left" if hand.lower().startswith("l") else "right"
    side_u = "L" if hand_l == "left" else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    # 1. Biomechanical clavicle coupling via canonical `mc.apply_arm_with_clavicle`
    mc.apply_arm_with_clavicle(rig, hand_l, clav_ua_hint_deg, (-18.0, 0.0, 0.0), frame=frame)
    pb_clav = rig.pose.bones.get(f"clavicle.{side_u}")
    if pb_clav is not None:
        _set_quat_continuous(pb_clav, pb_clav.rotation_quaternion.copy(), prev_quats, frame=frame)
    for tw in (f"upperarm02.{side_u}", f"lowerarm02.{side_u}"):
        if tw in rig.pose.bones:
            _set_quat_continuous(rig.pose.bones[tw], Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame=frame)
    bpy.context.view_layer.update()

    # 2. Analytical 2-bone arm IK in rig space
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


# ── Head Landmark Measurement & Bespoke Sculpted Gear / Styling ──
def _measure_head_landmarks_char(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """Measure exact eye centers, corneal front, cranium radii, mouth/chin, and crown in rig-local space."""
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

    ear_band = [
        p for p in head_pts
        if abs(p.z - (eye_mid.z - 0.008 * m_to_r)) < 0.045 * m_to_r and p.y > eye_mid.y + 0.015 * m_to_r
    ]
    half_skull_x = C.clamp(
        max((abs(p.x) for p in ear_band), default=0.078 * m_to_r),
        0.074 * m_to_r,
        0.095 * m_to_r,
    )

    nose_band = [
        p for p in head_pts
        if abs(p.x) < 0.014 * m_to_r and abs(p.z - (eye_mid.z - 0.010 * m_to_r)) < 0.024 * m_to_r
    ]
    nose_front_y = min((p.y for p in nose_band), default=cornea_front_y - 0.016 * m_to_r)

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


def _build_wrist_cuffs(
    rig: bpy.types.Object,
    col: bpy.types.Collection,
    prefix: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
) -> list[bpy.types.Object]:
    """Matching tailored ribbed sleeve wrist cuffs (L/R) closing sleeve-to-glove seam cleanly."""
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()
    mat_cuff = _make_textured_solid_mat(
        f"Mat_{prefix}_WristCuff",
        rgb_a,
        rgb_b,
        roughness=0.78,
        sheen=0.22,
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
        c_mid = p0 + ax * 0.875
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=28, radius1=0.036, radius2=0.033, depth=0.042)
        for v in bm_c.verts:
            ang = math.atan2(v.co.y, v.co.x)
            if math.hypot(v.co.x, v.co.y) > 1e-5:
                rib = 1.0 + 0.016 * math.cos(16.0 * ang)
                v.co.x *= rib
                v.co.y *= rib
        rot_q = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm_c, matrix=Matrix.Translation(c_mid) @ rot_q, verts=bm_c.verts)
        cuff_obj = _make_mesh_obj(f"{prefix}_WristCuff_{side}", bm_c, [mat_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0028
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)
    return parts


def _apply_sleek_leather_gloves(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    col: bpy.types.Collection,
    prefix: str,
    glove_rgb_a: tuple[float, float, float] = (0.018, 0.019, 0.022),
    glove_rgb_b: tuple[float, float, float] = (0.009, 0.010, 0.012),
    trim_rgb_a: tuple[float, float, float] = (0.026, 0.028, 0.033),
    trim_rgb_b: tuple[float, float, float] = (0.014, 0.015, 0.018),
    sleek_leather: bool = True,
) -> list[bpy.types.Object]:
    """
    Equip actor with form-fitting sleek satin-matte black leather tactical gloves (for Bodyguard)
    or low-profile matte range shooting gloves (for Marksman), with slim dorsal reinforcement
    and wrist closure tab (100% deformation-proof across trigger pull, bullet pinch, flick & brush).
    """
    parts: list[bpy.types.Object] = []
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    mat_glove = _make_textured_solid_mat(
        f"Mat_{prefix}_LeatherGlove",
        glove_rgb_a,
        glove_rgb_b,
        roughness=0.45 if sleek_leather else 0.56,
        coat=0.14 if sleek_leather else 0.04,
        sheen=0.06,
        noise_scale=620.0,
        bump_strength=0.18,
        bump_dist=0.00045,
    )
    mat_trim = _make_textured_solid_mat(
        f"Mat_{prefix}_GloveTrim",
        trim_rgb_a,
        trim_rgb_b,
        roughness=0.34,
        metallic=0.22,
        coat=0.24,
        noise_scale=480.0,
        bump_strength=0.10,
        bump_dist=0.0004,
    )
    mat_snap = _make_textured_solid_mat(
        f"Mat_{prefix}_GloveSnapMetal",
        (0.18, 0.20, 0.22),
        (0.10, 0.11, 0.13),
        roughness=0.26,
        metallic=0.92,
        noise_scale=220.0,
        bump_strength=0.04,
        bump_dist=0.0003,
    )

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

        palm_dir = (v_pnk.cross(v_idx) if side == "L" else v_idx.cross(v_pnk)).normalized()
        if palm_dir.dot(Vector((-side_sgn, 0.0, 0.0))) < 0.0:
            palm_dir = -palm_dir
        dorsal_dir = (-palm_dir).normalized()
        across_dir = (b_f2.head_local - b_f5.head_local).normalized()
        across_dir = (across_dir - hand_fwd * across_dir.dot(hand_fwd)).normalized()
        dorsal_dir = (dorsal_dir - hand_fwd * dorsal_dir.dot(hand_fwd)).normalized()
        hand_rot = Matrix((across_dir, hand_fwd, dorsal_dir)).transposed().to_4x4()

        bm_g = bmesh.new()
        # Sleek contoured dorsal leather reinforcement strip (slim & refined, NOT chunky armor!)
        kn_span = (b_f2.head_local - b_f5.head_local).length + 0.008 * m_to_r
        strip_thick = (0.0040 if sleek_leather else 0.0062) * m_to_r
        kn_ctr = p_kn_mid - hand_fwd * (0.012 * m_to_r) + dorsal_dir * (0.0105 * m_to_r)
        prev_f = len(bm_g.faces)
        res_bar = bmesh.ops.create_cube(bm_g, size=1.0)
        bmesh.ops.scale(bm_g, vec=(kn_span, 0.016 * m_to_r, strip_thick), verts=res_bar["verts"])
        bmesh.ops.transform(bm_g, matrix=Matrix.Translation(kn_ctr) @ hand_rot, verts=res_bar["verts"])
        for fc in list(bm_g.faces)[prev_f:]:
            fc.material_index = 0

        # Slim tailored glove wrist collar + metallic snap button
        wr_ctr = p_wr + hand_fwd * (0.005 * m_to_r)
        q_wr = hand_fwd.to_track_quat("Z", "Y").to_matrix().to_4x4()
        prev_fw = len(bm_g.faces)
        bmesh.ops.create_cone(
            bm_g,
            cap_ends=False,
            segments=24,
            radius1=0.0315 * m_to_r,
            radius2=0.0332 * m_to_r,
            depth=0.022 * m_to_r,
            matrix=Matrix.Translation(wr_ctr) @ q_wr,
        )
        for fc in list(bm_g.faces)[prev_fw:]:
            fc.material_index = 0

        # Small gunmetal snap stud on dorsal wrist strap
        snap_c = wr_ctr + dorsal_dir * (0.0335 * m_to_r)
        q_sn = dorsal_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        prev_fs = len(bm_g.faces)
        bmesh.ops.create_cone(
            bm_g,
            cap_ends=True,
            segments=12,
            radius1=0.0036 * m_to_r,
            radius2=0.0034 * m_to_r,
            depth=0.0022 * m_to_r,
            matrix=Matrix.Translation(snap_c) @ q_sn,
        )
        for fc in list(bm_g.faces)[prev_fs:]:
            fc.material_index = 1

        bm_g.normal_update()
        bmesh.ops.transform(bm_g, matrix=rig.matrix_world, verts=bm_g.verts)
        g_obj = _make_mesh_obj(f"{prefix}_LeatherGloveTrim_{side}", bm_g, [mat_trim, mat_snap], col)
        ms_g = g_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms_g.thickness = 0.0016
        ms_g.offset = 1.0
        _parent_to_bone_preserve_world(g_obj, rig, f"wrist.{side}")
        parts.append(g_obj)

    return parts


# ── Hero #1 Bespoke Sculpting, Styled Swept-Back Hair, Acoustic Earpiece & Titanium Watch ──
def _sculpt_bodyguard_face(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
) -> None:
    """
    Sculpt charismatic leading-man facial structure for Hero #1 (`Hero_Bodyguard`):
      - Crisp athletic mandibular jawline (+2.6 mm) & clean square chin (+1.8 mm)
      - Subtle high zygomatic cheekbone definition (+1.4 mm) for strong Studio/AgX side-light modeling
      - Keeps eye aperture, eyebrows, lips, and smile topology 100% untouched!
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
        if p.z > eye_mid.z - 0.012 * m_to_r or p.z < chin_z - 0.015 * m_to_r:
            continue
        if p.y > eye_mid.y + 0.085 * m_to_r:
            continue
        lip_r2 = (p.x / (0.038 * m_to_r)) ** 2 + ((p.z - mouth_z) / (0.023 * m_to_r)) ** 2
        if lip_r2 < 1.0:
            continue

        ax = abs(p.x)
        sgn = 1.0 if p.x >= 0.0 else -1.0

        # 1. Crisp athletic mandibular jawline
        w_jaw_z = _smooth_range(chin_z - 0.004 * m_to_r, chin_z + 0.014 * m_to_r, p.z) * (
            1.0 - _smooth_range(mouth_z - 0.004 * m_to_r, eye_mid.z - 0.036 * m_to_r, p.z)
        )
        w_jaw_x = _smooth_range(0.028 * m_to_r, 0.052 * m_to_r, ax)
        w_jaw_y = _smooth_range(mouth_front_y + 0.006 * m_to_r, mouth_front_y + 0.034 * m_to_r, p.y) * (
            1.0 - _smooth_range(eye_mid.y + 0.046 * m_to_r, eye_mid.y + 0.080 * m_to_r, p.y)
        )
        w_jaw = w_jaw_z * w_jaw_x * w_jaw_y
        if w_jaw > 0.001:
            p.x += sgn * (0.0026 * m_to_r) * w_jaw
            p.z -= (0.0010 * m_to_r) * w_jaw

        # 2. Clean chiseled chin
        if p.z < mouth_z - 0.020 * m_to_r and p.y < mouth_front_y + 0.034 * m_to_r:
            w_chin_x = 1.0 - _smooth_range(0.015 * m_to_r, 0.034 * m_to_r, ax)
            w_chin_z = _smooth_range(chin_z - 0.005 * m_to_r, chin_z + 0.012 * m_to_r, p.z) * (
                1.0 - _smooth_range(mouth_z - 0.028 * m_to_r, mouth_z - 0.020 * m_to_r, p.z)
            )
            w_chin = w_chin_x * w_chin_z
            if w_chin > 0.001:
                p.y -= (0.0018 * m_to_r) * w_chin
                p.x += sgn * (0.0012 * m_to_r) * w_chin * _smooth_range(0.004 * m_to_r, 0.018 * m_to_r, ax)

        # 3. Subtle high zygomatic cheekbone ridge
        w_chk_z = _pulse_bell(mouth_z + 0.018 * m_to_r, eye_mid.z - 0.024 * m_to_r, eye_mid.z - 0.012 * m_to_r, p.z)
        w_chk_x = _pulse_bell(0.030 * m_to_r, 0.052 * m_to_r, 0.072 * m_to_r, ax)
        w_chk_y = 1.0 - _smooth_range(eye_mid.y + 0.010 * m_to_r, eye_mid.y + 0.044 * m_to_r, p.y)
        w_chk = w_chk_z * w_chk_x * w_chk_y
        if w_chk > 0.001:
            p.x += sgn * (0.0014 * m_to_r) * w_chk
            p.y -= (0.0010 * m_to_r) * w_chk

        v.co = inv_xf_b @ p

    body.data.update()


def _build_bodyguard_swept_hair(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build Hero #1's signature **styled sculpted 3D dark swept-back hair with clean faded sides**
    (`Bodyguard_SweptHair`, crown strictly `<= 1.808 m < 1.835 m`):
      - Trims/tucks underlying MPFB2 base hair tightly into a clean short-fade scalp base.
      - Builds 128 sculpted 3D volumetric swept-back hair locks with natural off-center side-part
        sweep, arched tapered cross-sections, organic flow ripples, and matte espresso-black
        anisotropic hair shading (zero plastic sheen, zero helmet!).
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    skull_cx: float = lm["skull_cx"]
    skull_cy: float = lm["skull_cy"]
    skull_rx: float = lm["skull_rx"]
    skull_ry: float = lm["skull_ry"]
    skull_z_max: float = lm["skull_z_max"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    # Gently pull any stray top spikes of MPFB2 base hair close to the scalp so it acts as a clean faded under-base!
    base_hair = equipped.get("Hair")
    if base_hair is not None and base_hair.type == "MESH":
        bpy.context.view_layer.update()
        rig_from_h = rig.matrix_world.inverted() @ base_hair.matrix_world
        h_from_rig = rig_from_h.inverted()
        center_r = Vector((skull_cx, skull_cy, eye_mid.z + 0.025 * m_to_r))
        for v in base_hair.data.vertices:
            pr = rig_from_h @ v.co
            dv = pr - center_r
            if pr.z > eye_mid.z + 0.015 * m_to_r and dv.length > 0.055 * m_to_r:
                # Tighter fade on the sides, soft scalp base on top
                scale_in = 0.90 if abs(pr.x) > skull_rx * 0.72 else 0.94
                pr = center_r + dv * scale_in
                v.co = h_from_rig @ pr
        base_hair.data.update()

    # Rich matte espresso-black anisotropic hair shader
    mat_hair = _make_textured_solid_mat(
        "Mat_Bodyguard_SweptHair3D",
        (0.022, 0.017, 0.014),
        (0.009, 0.007, 0.006),
        roughness=0.50,
        metallic=0.0,
        coat=0.0,
        sheen=0.08,
        anisotropic=0.62,
        spec_ior=0.24,
        noise_scale=680.0,
        bump_strength=0.14,
        bump_dist=0.0004,
    )

    # Strict world crown ceiling `<= 1.808 m` (leaves plenty of headroom below 1.835 m!)
    max_crown_rig_z = (min(1.808, C.OPERATOR_HELMET_CROWN_Z - 0.027) - float(rig.location.z)) / sc
    cap_cz = eye_mid.z + 0.026 * m_to_r
    cap_rz = max(0.075 * m_to_r, min(skull_z_max + 0.004 * m_to_r, max_crown_rig_z - 0.018 * m_to_r) - cap_cz)
    cap_rx = skull_rx + 0.003 * m_to_r
    cap_ry = skull_ry + 0.004 * m_to_r

    bm = bmesh.new()

    # ── 1. Clean Faded-Sides Tapered Scalp Cap (covers sides/nape smoothly with subtle barbered fade) ──
    segs_u, segs_v = 34, 12
    cap_rings: list[list[bmesh.types.BMVert]] = []
    for j in range(segs_v + 1):
        vf = j / float(segs_v)
        phi = vf * (math.pi * 0.5)
        cp, sp = math.cos(phi), math.sin(phi)
        row: list[bmesh.types.BMVert] = []
        for i in range(segs_u):
            th = (i / float(segs_u)) * math.tau
            ct, st = math.cos(th), math.sin(th)
            # Front hairline sits high above brow; sides taper cleanly above ears; back drops to nape
            front_cut = 0.026 * m_to_r * (max(0.0, -st) ** 1.35)
            temple_recess = 0.012 * m_to_r * (max(0.0, -st) * (ct * ct))
            nape_drop = -0.044 * m_to_r * (max(0.0, st) ** 1.40)
            ear_arch = 0.014 * m_to_r * (ct ** 4)
            z_mod = (front_cut + temple_recess + nape_drop + ear_arch) * ((1.0 - vf) ** 1.35)
            # Subtle crown fullness on top, sleek close fade on lower sides
            vol = 1.0 + 0.055 * (vf ** 1.4) * (0.45 + 0.55 * max(0.0, -st))
            px = skull_cx + ct * cp * cap_rx * vol
            py = skull_cy + st * cp * cap_ry * vol
            pz = min(max_crown_rig_z - 0.010 * m_to_r, cap_cz + sp * cap_rz * vol + z_mod)
            row.append(bm.verts.new((px, py, pz)))
        cap_rings.append(row)

    for j in range(segs_v):
        for i in range(segs_u):
            ni = (i + 1) % segs_u
            bm.faces.new((cap_rings[j][i], cap_rings[j][ni], cap_rings[j + 1][ni], cap_rings[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004 * m_to_r)

    # ── 2. 128 Sculpted Volumetric 3D Swept-Back Hair Locks (Natural Side-Part Executive/John-Wick Flow!) ──
    def _surface_pt(u_lat: float, v_fb: float, loft_m: float) -> Vector:
        """Map normalized `(u_lat in [-1, 1] left-right, v_fb in [0, 1] front-to-back)` onto cranium + loft."""
        ang_fb = _lerp(math.radians(-62.0), math.radians(+112.0), C.clamp(v_fb, 0.0, 1.0))
        ang_lr = u_lat * math.radians(66.0)
        # Ellipsoidal cranium coordinate
        cx_n = math.sin(ang_lr) * math.cos(ang_fb * 0.52)
        cy_n = math.sin(ang_fb) * math.cos(ang_lr * 0.45)
        cz_n = math.cos(ang_fb) * math.cos(ang_lr)
        # Swept front quiff lift near hairline, sleek taper at back/sides
        quiff = 0.014 * math.exp(-((v_fb - 0.16) / 0.24) ** 2) * (1.0 - 0.65 * (u_lat ** 2))
        r_extra = (loft_m + quiff) * m_to_r
        px = skull_cx + cx_n * (cap_rx + r_extra)
        py = skull_cy + cy_n * (cap_ry + r_extra)
        pz = cap_cz + cz_n * (cap_rz + r_extra)
        pz = min(max_crown_rig_z, pz)
        return Vector((px, py, pz))

    # Build 4 overlapping tiers of swept-back 3D locks (front quiff, crown sweep, side-sweep, back taper)
    part_u = +0.42  # Subtle natural side part on camera-facing left side!
    lock_specs: list[tuple[float, float, float, float, float, float]] = []
    # Tier A: Front hairline swept-back hero locks (38 locks)
    for k in range(38):
        hf = ((k * 73 + 19) % 97) / 97.0
        u0 = _lerp(-0.82, +0.84, k / 37.0) + (hf - 0.5) * 0.03
        # Locks right of part sweep slightly toward -X; left of part tuck neatly back-left
        u_shift = -0.14 if u0 < part_u else +0.08
        v0 = 0.01 + 0.04 * abs(u0) + 0.02 * hf
        v1 = 0.56 + 0.18 * hf - 0.10 * abs(u0)
        loft = _lerp(0.010, 0.017, 1.0 - abs(u0)) * (0.85 + 0.28 * hf)
        hw = _lerp(0.0085, 0.0055, abs(u0))
        lock_specs.append((u0, u0 + u_shift, v0, v1, loft, hw))

    # Tier B: Mid-crown layered locks sweeping cleanly over back of head (44 locks)
    for k in range(44):
        hf = ((k * 131 + 41) % 99) / 99.0
        u0 = _lerp(-0.90, +0.90, k / 43.0) + (hf - 0.5) * 0.03
        u_shift = -0.08 if u0 < part_u else +0.05
        v0 = 0.24 + 0.14 * hf
        v1 = 0.86 + 0.12 * hf
        loft = _lerp(0.007, 0.013, 1.0 - abs(u0)) * (0.85 + 0.28 * hf)
        hw = 0.0072
        lock_specs.append((u0, u0 + u_shift, v0, v1, loft, hw))

    # Tier C: Sleek tapered side/temple sweep locks blending fade into top volume (28 locks)
    for sgn in (-1.0, +1.0):
        for k in range(14):
            hf = ((k * 59 + 11) % 89) / 89.0
            u0 = sgn * _lerp(0.68, 0.96, k / 13.0)
            v0 = 0.06 + 0.28 * (k / 13.0)
            v1 = min(0.95, v0 + 0.36 + 0.10 * hf)
            loft = _lerp(0.0065, 0.0022, (abs(u0) - 0.68) / 0.28)
            hw = 0.0052
            lock_specs.append((u0, u0 * 0.94, v0, v1, loft, hw))

    # Tier D: Crown ridge highlight detail locks (18 crisp top definition strands)
    for k in range(18):
        hf = ((k * 83 + 29) % 97) / 97.0
        u0 = _lerp(-0.62, +0.62, k / 17.0)
        v0 = 0.04 + 0.08 * hf
        v1 = 0.68 + 0.14 * hf
        loft = 0.0155 * (0.90 + 0.18 * hf)
        hw = 0.0046
        lock_specs.append((u0, u0 - 0.10, v0, v1, loft, hw))

    head_ctr = Vector((skull_cx, skull_cy, cap_cz))
    n_seg = 7
    for idx_l, (u0, u1, v0, v1, loft, hw) in enumerate(lock_specs):
        wave_ph = idx_l * 1.37
        pts: list[Vector] = []
        for s in range(n_seg + 1):
            t = s / float(n_seg)
            # Subtle organic S-wave along the swept lock
            u_cur = _lerp(u0, u1, t) + 0.035 * math.sin(t * math.pi * 1.4 + wave_ph) * math.sin(t * math.pi)
            v_cur = _lerp(v0, v1, t)
            # Arch loft: rises cleanly from root, peaks in middle, tucks neatly at tip
            l_cur = loft * (0.28 + 0.72 * math.sin(math.pi * (0.12 + 0.82 * t)))
            pts.append(_surface_pt(C.clamp(u_cur, -1.02, 1.02), v_cur, l_cur))

        # Extrude 4-sided diamond/arched ribbon cross-section along spine `pts`
        rib_rings: list[list[bmesh.types.BMVert]] = []
        for s in range(n_seg + 1):
            t = s / float(n_seg)
            taper = math.sin(math.pi * C.clamp(0.10 + 0.88 * t, 0.02, 0.98)) ** 0.65
            w_loc = hw * taper * m_to_r
            h_loc = (hw * 0.42) * taper * m_to_r

            p_cur = pts[s]
            tan = (pts[min(n_seg, s + 1)] - pts[max(0, s - 1)]).normalized()
            out_n = (p_cur - head_ctr)
            out_n = (out_n - tan * out_n.dot(tan))
            out_n = Vector((0.0, 0.0, 1.0)) if out_n.length < 1e-6 else out_n.normalized()
            side_v = tan.cross(out_n).normalized()

            v_l = bm.verts.new(p_cur - side_v * w_loc - out_n * (h_loc * 0.35))
            v_t = bm.verts.new(p_cur + out_n * h_loc)
            v_r = bm.verts.new(p_cur + side_v * w_loc - out_n * (h_loc * 0.35))
            v_b = bm.verts.new(p_cur - out_n * (h_loc * 0.85))
            rib_rings.append([v_l, v_t, v_r, v_b])

        for s in range(n_seg):
            r0, r1 = rib_rings[s], rib_rings[s + 1]
            for c in range(4):
                cn = (c + 1) % 4
                bm.faces.new((r0[c], r1[c], r1[cn], r0[cn]))
        bm.faces.new(list(reversed(rib_rings[0])))
        bm.faces.new(rib_rings[-1])

    bm.normal_update()
    bmesh.ops.transform(bm, matrix=rig.matrix_world, verts=bm.verts)
    hair3d_obj = _make_mesh_obj("Bodyguard_SweptHair", bm, [mat_hair], col)
    _parent_to_bone_preserve_world(hair3d_obj, rig, "head")
    return hair3d_obj


def _build_bodyguard_light_stubble(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build sleek, subtle **light designer stubble** (`1.4–2.1 mm` 3-day stubble, NOT a thick SWAT beard!)
    weighted directly to `body` facial/jaw bones so his Beat 7 smirk and jawline read razor-sharp in 4K!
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

    mat_stubble = _make_textured_solid_mat(
        "Mat_Bodyguard_LightStubble",
        (0.024, 0.018, 0.014),
        (0.013, 0.010, 0.008),
        roughness=0.64,
        coat=0.0,
        sheen=0.02,
        noise_scale=760.0,
        bump_strength=0.10,
        bump_dist=0.00025,
    )

    bpy.context.view_layer.update()
    inv_rig = rig.matrix_world.inverted()
    xf_b = inv_rig @ body.matrix_world
    xf_b3 = xf_b.to_3x3()
    vg_names = {vg.index: vg.name for vg in body.vertex_groups}

    ear_y = eye_mid.y + 0.078 * m_to_r
    head_ctr = Vector((0.0, eye_mid.y + 0.060 * m_to_r, eye_mid.z - 0.055 * m_to_r))

    bm_st = bmesh.new()
    vert_weights_per_bmv: list[list[tuple[str, float]]] = []

    for v in body.data.vertices:
        p = xf_b @ v.co
        if p.z > eye_mid.z - 0.024 * m_to_r or p.z < chin_z - 0.005 * m_to_r:
            continue
        if p.y > ear_y - 0.008 * m_to_r:
            continue

        ax = abs(p.x)
        # Keep generous clean zone around lips so his Beat 7 smug smirk reads 100% crisp!
        lip_r2 = (p.x / (0.032 * m_to_r)) ** 2 + ((p.z - mouth_z) / (0.0145 * m_to_r)) ** 2
        if lip_r2 < 1.0:
            continue
        if p.z > mouth_z + 0.0175 * m_to_r and ax < 0.025 * m_to_r:
            continue

        n_rig = (xf_b3 @ v.normal).normalized()
        if (p - head_ctr).dot(n_rig) < 0.0 or n_rig.y > 0.36:
            continue

        in_mustache = (
            (mouth_z + 0.0105 * m_to_r) <= p.z <= (mouth_z + 0.0175 * m_to_r)
            and ax <= 0.031 * m_to_r
            and p.y < mouth_front_y + 0.025 * m_to_r
            and not (ax < 0.004 * m_to_r and p.z > mouth_z + 0.0150 * m_to_r)
        )
        in_chin = (
            (chin_z - 0.003 * m_to_r) <= p.z <= (mouth_z - 0.012 * m_to_r)
            and ax <= 0.035 * m_to_r
            and p.y < chin_y + 0.048 * m_to_r
        )
        u_cheek = C.clamp((ax - 0.024 * m_to_r) / max(1e-5, half_skull_x - 0.024 * m_to_r), 0.0, 1.0)
        z_cheek_top = _lerp(mouth_z - 0.008 * m_to_r, eye_mid.z - 0.028 * m_to_r, u_cheek ** 0.90)
        z_jaw_bot = chin_z - 0.002 * m_to_r + 0.25 * max(0.0, p.y - chin_y)
        in_jaw = (
            ax >= 0.024 * m_to_r
            and z_jaw_bot <= p.z <= z_cheek_top
            and p.y <= ear_y - 0.012 * m_to_r
        )
        if not (in_mustache or in_chin or in_jaw):
            continue

        v_weights = [(vg_names[g.group], g.weight) for g in v.groups if g.group in vg_names and g.weight > 0.01]
        if not v_weights:
            v_weights = [("head", 1.0)]

        down_pref = Vector((0.10 * (1.0 if p.x >= 0.0 else -1.0), 0.24, -1.0)).normalized()
        t_flow = down_pref - n_rig * down_pref.dot(n_rig)
        t_flow = Vector((0.0, 0.0, -1.0)) if t_flow.length < 1e-5 else t_flow.normalized()
        w_side = t_flow.cross(n_rig)
        w_side = Vector((1.0, 0.0, 0.0)) if w_side.length < 1e-5 else w_side.normalized()

        # Subtle single short designer-stubble hair per qualifying vertex (1.4–2.1 mm!)
        h_f = ((v.index * 73 + 17) % 997) / 997.0
        h_f2 = ((v.index * 131 + 29) % 991) / 991.0
        if h_f < 0.22:  # airy designer 3-day stubble spacing
            continue

        jit_s = (h_f - 0.5) * 0.0018 * m_to_r
        jit_t = (h_f2 - 0.5) * 0.0016 * m_to_r
        root_p = p + w_side * jit_s + t_flow * jit_t - n_rig * (0.0002 * m_to_r)

        b_len = (0.0015 + 0.0006 * h_f) * m_to_r
        b_loft = (0.00055 + 0.00035 * h_f2) * m_to_r
        half_w = (0.00028 + 0.00008 * h_f) * m_to_r

        p0 = root_p
        p1 = root_p + t_flow * (b_len * 0.55) + n_rig * b_loft
        p2 = root_p + t_flow * b_len + n_rig * (b_loft * 0.50)

        v0l = bm_st.verts.new(p0 - w_side * half_w)
        v0r = bm_st.verts.new(p0 + w_side * half_w)
        v1l = bm_st.verts.new(p1 - w_side * (half_w * 0.62))
        v1r = bm_st.verts.new(p1 + w_side * (half_w * 0.62))
        v2 = bm_st.verts.new(p2)
        bm_st.faces.new((v0l, v0r, v1r, v1l))
        bm_st.faces.new((v1l, v1r, v2))
        for _ in range(5):
            vert_weights_per_bmv.append(v_weights)

    stubble_obj = _make_mesh_obj("Bodyguard_LightStubble", bm_st, [mat_stubble], col)
    stubble_obj.parent = rig
    stubble_obj.matrix_parent_inverse = Matrix.Identity(4)
    stubble_obj.location = (0.0, 0.0, 0.0)
    stubble_obj.rotation_euler = (0.0, 0.0, 0.0)
    stubble_obj.scale = (1.0, 1.0, 1.0)
    _disable_shadow_and_caustics(stubble_obj)

    vg_cache: dict[str, bpy.types.VertexGroup] = {}
    for vid, w_list in enumerate(vert_weights_per_bmv):
        for gname, gw in w_list:
            vg = vg_cache.get(gname)
            if vg is None:
                vg = stubble_obj.vertex_groups.new(name=gname)
                vg_cache[gname] = vg
            vg.add([vid], gw, "REPLACE")

    arm_mod = stubble_obj.modifiers.new("Armature", type="ARMATURE")
    arm_mod.object = rig
    return stubble_obj


def _build_bodyguard_facial_microdetails(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build Hero #1 (`Hero_Bodyguard`) ECU facial micro-details:
      1. `Bodyguard_TearMeniscus`: `0.8 mm` wet lower-lid tear meniscus (`IOR 1.333`, `Rough 0.02`).
      2. `Bodyguard_EyebrowCards`: 76 bold curved 3D eyebrow hair cards per brow weighted directly
         to MPFB2 `Eyebrows` facial bones so the Beat 7 asymmetric eyebrow raise pops unmistakably!
      3. `Bodyguard_LightStubble`: Subtle `1.4–2.1 mm` designer stubble rigged to jaw/face.
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_l: Vector = lm["eye_l"]
    eye_r: Vector = lm["eye_r"]
    eye_radius: float = lm["eye_radius"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc
    parts: list[bpy.types.Object] = []

    # ── 1. `0.8 mm` Wet Tear Meniscus ──
    mat_tear = _make_tear_meniscus_mat("Mat_Bodyguard_TearMeniscus")
    bm_tear = bmesh.new()
    tube_r = 0.00040 * m_to_r  # 0.8 mm diameter
    r_arc = eye_radius + 0.00055 * m_to_r
    n_seg, n_prof = 22, 8

    for eye_c, sgn in ((eye_l, +1.0), (eye_r, -1.0)):
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_seg + 1):
            u = i / float(n_seg)
            az = math.radians(_lerp(-28.0, +34.0, u)) * sgn
            el = math.radians(-17.0 + 8.0 * ((2.0 * u - 1.0) ** 2))
            dir_v = Vector((
                math.cos(el) * math.sin(az),
                -math.cos(el) * math.cos(az),
                math.sin(el),
            )).normalized()
            c_pt = eye_c + dir_v * r_arc
            r_loc = tube_r * (0.42 + 0.58 * math.sin(math.pi * u))
            side_t = Vector((0.0, 0.0, 1.0)).cross(dir_v).normalized()
            up_loc = dir_v.cross(side_t).normalized()
            ring_v: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = math.tau * j / n_prof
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
    tear_obj = _make_mesh_obj("Bodyguard_TearMeniscus", bm_tear, [mat_tear], col)
    _disable_shadow_and_caustics(tear_obj)
    _parent_to_bone_preserve_world(tear_obj, rig, "head")
    parts.append(tear_obj)

    # ── 2. Bold 3D Masculine Eyebrow Hair Cards (medial upward fan, expressive arch!) ──
    mat_brow3d = _make_textured_solid_mat(
        "Mat_Bodyguard_BrowHair3D",
        (0.020, 0.015, 0.011),
        (0.010, 0.007, 0.005),
        roughness=0.58,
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
    n_hairs = 76

    for sgn, eye_c in ((+1.0, eye_l), (-1.0, eye_r)):
        side_pts = [p for p, _w in src_pts_rig if p.x * sgn > 0.004]
        x_lo = max(0.010 * m_to_r, min((abs(p.x) for p in side_pts), default=0.012 * m_to_r))
        x_hi = max(x_lo + 0.036 * m_to_r, max((abs(p.x) for p in side_pts), default=0.056 * m_to_r))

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
            base.z += ((hi % 5) - 2.0) * 0.00125 * m_to_r * (1.0 - 0.34 * u)

            if u < 0.28:
                ang_deg = _lerp(70.0, 34.0, u / 0.28)
            elif u < 0.72:
                ang_deg = _lerp(34.0, 10.0, (u - 0.28) / 0.44)
            else:
                ang_deg = _lerp(10.0, -14.0, (u - 0.72) / 0.28)
            ang = math.radians(ang_deg)

            hair_len = _lerp(0.0078, 0.0096, math.sin(math.pi * u)) * (1.0 - 0.26 * (u ** 2)) * m_to_r
            half_w = _lerp(0.00062, 0.00040, u) * m_to_r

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
        brow_cards_obj = _make_mesh_obj("Bodyguard_EyebrowCards", bm_bc, [mat_brow3d], col)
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
        brow_cards_obj = _make_mesh_obj("Bodyguard_EyebrowCards", bm_bc, [mat_brow3d], col)
        _disable_shadow_and_caustics(brow_cards_obj)
        _parent_to_bone_preserve_world(brow_cards_obj, rig, "head")

    parts.append(brow_cards_obj)

    # ── 3. Subtle Light Designer Stubble ──
    parts.append(_build_bodyguard_light_stubble(rig, body, equipped, col))

    return parts


def _build_bodyguard_secret_service_accessories(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build Hero #1's iconic Secret-Service / John-Wick signature accessories (ZERO helmet, ZERO sunglasses!):
      1. `Bodyguard_AcousticEarpiece`: Sleek coiled translucent Secret-Service acoustic tube curving
         neatly from his camera-facing LEFT ear (`+X_char` = `-Y` world!) down along the neck toward collar.
      2. `Bodyguard_TitaniumWatch`: Matte brushed titanium tactical wristwatch + sapphire dial +
         FKM rubber strap mounted cleanly on his camera-facing LEFT wrist (`lowerarm01.L`).
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    half_skull_x: float = lm["half_skull_x"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    parts: list[bpy.types.Object] = []

    mat_silicone = _make_acoustic_silicone_mat("Mat_Bodyguard_AcousticTube")
    mat_dark_ti = _make_textured_solid_mat(
        "Mat_Bodyguard_BrushedTitanium",
        (0.16, 0.17, 0.19),
        (0.10, 0.11, 0.13),
        roughness=0.28,
        metallic=0.92,
        anisotropic=0.55,
        noise_scale=320.0,
        bump_strength=0.05,
        bump_dist=0.0003,
    )
    mat_dial = _make_textured_solid_mat(
        "Mat_Bodyguard_WatchDial",
        (0.012, 0.018, 0.032),
        (0.008, 0.012, 0.022),
        roughness=0.14,
        metallic=0.25,
        coat=0.90,
        noise_scale=200.0,
        bump_strength=0.0,
    )
    mat_lume = _make_textured_solid_mat(
        "Mat_Bodyguard_WatchLume",
        (0.75, 0.94, 0.98),
        (0.65, 0.88, 0.94),
        roughness=0.22,
        emission_rgb=(0.55, 0.90, 1.0),
        emission_strength=1.4,
        bump_strength=0.0,
    )
    mat_strap = _make_textured_solid_mat(
        "Mat_Bodyguard_WatchStrap",
        (0.014, 0.015, 0.018),
        (0.008, 0.009, 0.011),
        roughness=0.66,
        noise_scale=540.0,
        bump_strength=0.18,
        bump_dist=0.0005,
    )

    # ── 1. Coiled Secret-Service Acoustic Earpiece (Camera-Facing LEFT Ear: +X_char = -Y world!) ──
    ear_y = eye_mid.y + 0.086 * m_to_r
    ear_z = eye_mid.z - 0.013 * m_to_r
    ear_x = +(half_skull_x + 0.005 * m_to_r)

    bm_ep = bmesh.new()

    def _sweep_tube(pts: list[Vector], r_tube: float, mat_idx: int, n_prof: int = 8) -> None:
        rings: list[list[bmesh.types.BMVert]] = []
        for idx_p, pt in enumerate(pts):
            tan = (pts[min(len(pts) - 1, idx_p + 1)] - pts[max(0, idx_p - 1)]).normalized()
            ref = Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.85 else Vector((0.0, 1.0, 0.0))
            u_ax = tan.cross(ref).normalized()
            v_ax = tan.cross(u_ax).normalized()
            rv: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = math.tau * j / n_prof
                rv.append(bm_ep.verts.new(pt + (u_ax * math.cos(ph) + v_ax * math.sin(ph)) * r_tube))
            rings.append(rv)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_prof):
                jn = (j + 1) % n_prof
                fc = bm_ep.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                fc.material_index = mat_idx
        bm_ep.faces.new(list(reversed(rings[0]))).material_index = mat_idx
        bm_ep.faces.new(rings[-1]).material_index = mat_idx

    # A. Translucent silicone earbud tip nestled cleanly in left ear concha
    prev_fb = len(bm_ep.faces)
    ret_bud = bmesh.ops.create_uvsphere(bm_ep, u_segments=14, v_segments=10, radius=1.0)
    for v in ret_bud["verts"]:
        v.co = Vector((
            ear_x + 0.0015 * m_to_r + v.co.x * (0.0046 * m_to_r),
            ear_y - 0.002 * m_to_r + v.co.y * (0.0052 * m_to_r),
            ear_z - 0.001 * m_to_r + v.co.z * (0.0052 * m_to_r),
        ))
    for fc in list(bm_ep.faces)[prev_fb:]:
        fc.material_index = 0

    # B. Smooth arch looping over & behind the ear pinna
    arch_pts = [
        Vector((ear_x + 0.004 * m_to_r, ear_y - 0.002 * m_to_r, ear_z)),
        Vector((ear_x + 0.008 * m_to_r, ear_y - 0.001 * m_to_r, ear_z + 0.015 * m_to_r)),
        Vector((ear_x + 0.007 * m_to_r, ear_y + 0.010 * m_to_r, ear_z + 0.024 * m_to_r)),
        Vector((ear_x + 0.005 * m_to_r, ear_y + 0.022 * m_to_r, ear_z + 0.017 * m_to_r)),
        Vector((ear_x + 0.004 * m_to_r, ear_y + 0.025 * m_to_r, ear_z - 0.002 * m_to_r)),
        Vector((ear_x - 0.002 * m_to_r, ear_y + 0.022 * m_to_r, ear_z - 0.024 * m_to_r)),
    ]
    _sweep_tube(arch_pts, r_tube=0.00115 * m_to_r, mat_idx=0, n_prof=8)

    # C. Iconic 11-turn helical translucent coil curving cleanly down side of neck toward collar!
    coil_start = arch_pts[-1]
    coil_end = Vector((half_skull_x * 0.78, ear_y + 0.004 * m_to_r, eye_mid.z - 0.132 * m_to_r))
    n_coil_steps = 110
    n_turns = 11.0
    r_helix = 0.0028 * m_to_r
    coil_pts: list[Vector] = []
    axis_v = (coil_end - coil_start).normalized()
    u_h = axis_v.cross(Vector((0.0, 1.0, 0.0))).normalized()
    v_h = axis_v.cross(u_h).normalized()
    for i in range(n_coil_steps + 1):
        t = i / float(n_coil_steps)
        base_p = coil_start.lerp(coil_end, t)
        # Gentle outward curve clearing jaw/neck side cleanly
        base_p.x += 0.006 * m_to_r * math.sin(math.pi * t)
        ang = t * n_turns * math.tau
        env = math.sin(math.pi * C.clamp(t, 0.04, 0.96)) ** 0.35
        coil_pts.append(base_p + (u_h * math.cos(ang) + v_h * math.sin(ang)) * (r_helix * env))
    _sweep_tube(coil_pts, r_tube=0.00090 * m_to_r, mat_idx=0, n_prof=7)

    # D. Micro dark-titanium acoustic coupler & collar clip at bottom of coil
    prev_fc = len(bm_ep.faces)
    q_cp = axis_v.to_track_quat("Z", "X").to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm_ep,
        cap_ends=True,
        segments=14,
        radius1=0.0032 * m_to_r,
        radius2=0.0028 * m_to_r,
        depth=0.016 * m_to_r,
        matrix=Matrix.Translation(coil_end - axis_v * (0.005 * m_to_r)) @ q_cp,
    )
    for fc in list(bm_ep.faces)[prev_fc:]:
        fc.material_index = 1

    bm_ep.normal_update()
    bmesh.ops.transform(bm_ep, matrix=rig.matrix_world, verts=bm_ep.verts)
    earpiece_obj = _make_mesh_obj("Bodyguard_AcousticEarpiece", bm_ep, [mat_silicone, mat_dark_ti], col)
    _disable_shadow_and_caustics(earpiece_obj)
    _parent_to_bone_preserve_world(earpiece_obj, rig, "head")
    parts.append(earpiece_obj)

    # ── 2. Matte Brushed Titanium Tactical Wristwatch (Camera-Facing LEFT Wrist: `lowerarm01.L`) ──
    bpy.context.view_layer.update()
    pb_la = rig.pose.bones.get("lowerarm01.L")
    pb_wr = rig.pose.bones.get("wrist.L")
    b_f2 = rig.data.bones.get("finger2-1.L")
    b_f5 = rig.data.bones.get("finger5-1.L")
    if pb_la is not None and pb_wr is not None:
        p0 = rig.matrix_world @ pb_la.head
        p1 = rig.matrix_world @ pb_wr.head
        arm_ax = (p1 - p0).normalized()
        watch_c = p0 + (p1 - p0) * 0.945

        # Dorsal wrist normal in world space
        dorsal_w = Vector((0.0, -1.0, 0.0))
        if b_f2 is not None and b_f5 is not None:
            pw_r = rig.data.bones["wrist.L"].head_local
            vi = b_f2.head_local - pw_r
            vp = b_f5.head_local - pw_r
            palm_r = vp.cross(vi).normalized()
            if palm_r.dot(Vector((-1.0, 0.0, 0.0))) < 0.0:
                palm_r = -palm_r
            dorsal_w = (rig.matrix_world.to_3x3() @ (-palm_r)).normalized()
        dorsal_w = (dorsal_w - arm_ax * dorsal_w.dot(arm_ax)).normalized()
        side_w = arm_ax.cross(dorsal_w).normalized()
        w_rot = Matrix((side_w, arm_ax, dorsal_w)).transposed().to_4x4()

        bm_w = bmesh.new()
        # Strap ring hugging wrist cleanly
        r_wrist_x = 0.0325
        r_wrist_z = 0.0255
        n_ring = 28
        strap_hw = 0.011
        strap_th = 0.0036
        s_rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_ring):
            th = math.tau * i / n_ring
            px = r_wrist_x * math.cos(th)
            pz = r_wrist_z * math.sin(th)
            nx = math.cos(th)
            nz = math.sin(th)
            p_in = Vector((px, 0.0, pz))
            p_out = Vector((px + nx * strap_th, 0.0, pz + nz * strap_th))
            s_rings.append([
                bm_w.verts.new(p_in + Vector((0.0, -strap_hw, 0.0))),
                bm_w.verts.new(p_in + Vector((0.0, +strap_hw, 0.0))),
                bm_w.verts.new(p_out + Vector((0.0, +strap_hw, 0.0))),
                bm_w.verts.new(p_out + Vector((0.0, -strap_hw, 0.0))),
            ])
        for i in range(n_ring):
            r0, r1 = s_rings[i], s_rings[(i + 1) % n_ring]
            for j in range(4):
                jn = (j + 1) % 4
                fc = bm_w.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                fc.material_index = 3

        # Matte titanium watch case + bezel sitting cleanly on dorsal face (+Z local)
        case_z = r_wrist_z + 0.0055
        prev_fc = len(bm_w.faces)
        bmesh.ops.create_cone(
            bm_w,
            cap_ends=True,
            segments=32,
            radius1=0.0205,
            radius2=0.0195,
            depth=0.0095,
            matrix=Matrix.Translation((0.0, 0.0, case_z)),
        )
        for fc in list(bm_w.faces)[prev_fc:]:
            fc.material_index = 0

        # Bezel ring
        prev_fbz = len(bm_w.faces)
        bmesh.ops.create_cone(
            bm_w,
            cap_ends=True,
            segments=32,
            radius1=0.0185,
            radius2=0.0175,
            depth=0.0024,
            matrix=Matrix.Translation((0.0, 0.0, case_z + 0.0055)),
        )
        for fc in list(bm_w.faces)[prev_fbz:]:
            fc.material_index = 0

        # Crown knob facing hand (+Y local)
        prev_fcr = len(bm_w.faces)
        bmesh.ops.create_cone(
            bm_w,
            cap_ends=True,
            segments=12,
            radius1=0.0030,
            radius2=0.0030,
            depth=0.0042,
            matrix=Matrix.Translation((0.0, +0.0215, case_z)) @ Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
        )
        for fc in list(bm_w.faces)[prev_fcr:]:
            fc.material_index = 0

        # Deep sapphire dial face
        prev_fd = len(bm_w.faces)
        bmesh.ops.create_cone(
            bm_w,
            cap_ends=True,
            segments=28,
            radius1=0.0160,
            radius2=0.0160,
            depth=0.0012,
            matrix=Matrix.Translation((0.0, 0.0, case_z + 0.0063)),
        )
        for fc in list(bm_w.faces)[prev_fd:]:
            fc.material_index = 1

        # Crisp luminous hour markers (12, 3, 6, 9) + watch hands
        for k_hr in range(4):
            ang = k_hr * (math.pi * 0.5)
            prev_fl = len(bm_w.faces)
            res_mk = bmesh.ops.create_cube(bm_w, size=1.0)
            bmesh.ops.scale(bm_w, vec=(0.0014, 0.0034, 0.0006), verts=res_mk["verts"])
            bmesh.ops.rotate(
                bm_w, cent=(0.0, 0.0, 0.0),
                matrix=Euler((0.0, 0.0, ang), "XYZ").to_matrix(),
                verts=res_mk["verts"],
            )
            bmesh.ops.translate(
                bm_w,
                vec=(0.0125 * math.sin(ang), 0.0125 * math.cos(ang), case_z + 0.0072),
                verts=res_mk["verts"],
            )
            for fc in list(bm_w.faces)[prev_fl:]:
                fc.material_index = 2

        for h_len, h_ang in ((0.0085, 0.9), (0.0115, -0.55)):
            prev_fh = len(bm_w.faces)
            res_hd = bmesh.ops.create_cube(bm_w, size=1.0)
            bmesh.ops.scale(bm_w, vec=(0.0011, h_len, 0.0005), verts=res_hd["verts"])
            bmesh.ops.translate(bm_w, vec=(0.0, h_len * 0.42, 0.0), verts=res_hd["verts"])
            bmesh.ops.rotate(
                bm_w, cent=(0.0, 0.0, 0.0),
                matrix=Euler((0.0, 0.0, h_ang), "XYZ").to_matrix(),
                verts=res_hd["verts"],
            )
            bmesh.ops.translate(bm_w, vec=(0.0, 0.0, case_z + 0.0076), verts=res_hd["verts"])
            for fc in list(bm_w.faces)[prev_fh:]:
                fc.material_index = 2

        bm_w.normal_update()
        bmesh.ops.transform(bm_w, matrix=Matrix.Translation(watch_c) @ w_rot, verts=bm_w.verts)
        watch_obj = _make_mesh_obj(
            "Bodyguard_TitaniumWatch",
            bm_w,
            [mat_dark_ti, mat_dial, mat_lume, mat_strap],
            col,
        )
        _parent_to_bone_preserve_world(watch_obj, rig, "lowerarm01.L")
        parts.append(watch_obj)

    return parts


# ── Hero #2 (Modern Ballistics Test Marksman) Sleek Range PPE ──
def _build_marksman_range_gear(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    equipped: dict[str, bpy.types.Object],
    mats: dict[str, Any],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build Modern Ballistics Test Marksman sleek range PPE parented cleanly to `head`:
      1. `Marksman_SlimEarPro`: Sleek low-profile matte-graphite electronic range ear-pro muffs
         with warm burnt-rust `(0.28, 0.10, 0.06)` accent trim matching his ballistic test jacket.
      2. `Marksman_BallisticGlasses_Lens` (`mats["ballistic_glass"]` + Shadow-Ray bypass) &
         `Marksman_BallisticGlasses_Frame`: Modern wraparound clear safety glasses clearing cornea.
    """
    lm = _measure_head_landmarks_char(rig, body, equipped)
    eye_mid: Vector = lm["eye_mid"]
    half_skull_x: float = lm["half_skull_x"]
    crown_z: float = lm["crown_z"]
    cornea_front_y: float = lm["cornea_front_y"]
    nose_front_y: float = lm["nose_front_y"]
    sc = max(0.5, float(rig.scale.z))
    m_to_r = 1.0 / sc

    mat_muff_shell = _make_textured_solid_mat(
        "Mat_Marksman_EarProGraphite",
        (0.032, 0.035, 0.040),
        (0.018, 0.020, 0.024),
        roughness=0.38,
        coat=0.06,
        noise_scale=520.0,
        bump_strength=0.14,
        bump_dist=0.00045,
    )
    mat_muff_pad = _make_textured_solid_mat(
        "Mat_Marksman_EarProPad",
        (0.014, 0.015, 0.017),
        (0.008, 0.009, 0.011),
        roughness=0.58,
        sheen=0.12,
        noise_scale=380.0,
        bump_strength=0.12,
        bump_dist=0.0004,
    )
    mat_muff_rust = _make_textured_solid_mat(
        "Mat_Marksman_EarProRustAccent",
        (0.28, 0.10, 0.06),
        (0.20, 0.070, 0.042),
        roughness=0.34,
        metallic=0.15,
        coat=0.16,
        noise_scale=360.0,
        bump_strength=0.08,
        bump_dist=0.0003,
    )
    mat_muff_metal = _make_textured_solid_mat(
        "Mat_Marksman_EarProYoke",
        (0.26, 0.28, 0.30),
        (0.15, 0.16, 0.18),
        roughness=0.26,
        metallic=0.92,
        noise_scale=180.0,
        bump_strength=0.04,
        bump_dist=0.0003,
    )
    mat_glass_lens = mats.get("ballistic_glass") or _make_shadow_bypass_polycarbonate_mat()

    parts: list[bpy.types.Object] = []

    # ── 1. Sleek Low-Profile Electronic Range Ear-Pro ──
    bm_muff = bmesh.new()
    ear_y = eye_mid.y + 0.088 * m_to_r
    ear_z = eye_mid.z - 0.012 * m_to_r
    cup_inner_x = half_skull_x + 0.004 * m_to_r

    for sgn in (-1.0, +1.0):
        n_ring, n_prof = 28, 10
        r_maj_z = 0.041 * m_to_r
        r_maj_y = 0.029 * m_to_r
        r_tube = 0.0075 * m_to_r
        cush_rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_ring):
            th = math.tau * i / n_ring
            cy = ear_y + r_maj_y * math.cos(th)
            cz = ear_z + r_maj_z * math.sin(th)
            ny, nz = math.cos(th), math.sin(th)
            ring_v: list[bmesh.types.BMVert] = []
            for j in range(n_prof):
                ph = math.tau * j / n_prof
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

        # Slim sculpted electronic cup shell
        prev_f = len(bm_muff.faces)
        ret = bmesh.ops.create_uvsphere(bm_muff, u_segments=24, v_segments=14, radius=1.0)
        for v in ret["verts"]:
            vx = v.co.x
            if vx * sgn < 0.0:
                vx *= 0.22
            # Subtle bottom taper (classic Walker's Razor slim profile!)
            slim = 0.84 if v.co.z < -0.15 else 1.0
            v.co = Vector((
                sgn * (cup_inner_x + 0.011 * m_to_r) + vx * (0.018 * m_to_r * slim),
                ear_y + v.co.y * (0.032 * m_to_r * slim),
                ear_z + v.co.z * (0.044 * m_to_r),
            ))
        for f in list(bm_muff.faces)[prev_f:]:
            f.material_index = 0

        # Burnt-rust ballistic test accent bezel plate on outer ear cup
        prev_fr = len(bm_muff.faces)
        ret_r = bmesh.ops.create_uvsphere(bm_muff, u_segments=18, v_segments=10, radius=1.0)
        for v in ret_r["verts"]:
            v.co = Vector((
                sgn * (cup_inner_x + 0.0255 * m_to_r) + v.co.x * (0.0042 * m_to_r),
                ear_y + v.co.y * (0.014 * m_to_r),
                ear_z + 0.005 * m_to_r + v.co.z * (0.021 * m_to_r),
            ))
        for f in list(bm_muff.faces)[prev_fr:]:
            f.material_index = 2

        # Sleek twin wire yokes
        for y_off in (-0.013 * m_to_r, +0.013 * m_to_r):
            p_bot = Vector((sgn * (cup_inner_x + 0.025 * m_to_r), ear_y + y_off, ear_z + 0.016 * m_to_r))
            p_top = Vector((sgn * (cup_inner_x + 0.015 * m_to_r), ear_y + y_off * 0.5, ear_z + 0.086 * m_to_r))
            seg_v = p_top - p_bot
            q_m = seg_v.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
            prev_f2 = len(bm_muff.faces)
            bmesh.ops.create_cone(
                bm_muff,
                cap_ends=True,
                segments=10,
                radius1=0.0018 * m_to_r,
                radius2=0.0018 * m_to_r,
                depth=seg_v.length,
                matrix=Matrix.Translation(0.5 * (p_bot + p_top)) @ q_m,
            )
            for f in list(bm_muff.faces)[prev_f2:]:
                f.material_index = 3

    # Slim padded headband
    n_arc = 28
    band_hw = 0.012 * m_to_r
    band_ht = 0.0048 * m_to_r
    arch_x = cup_inner_x + 0.015 * m_to_r
    arch_z_base = ear_z + 0.080 * m_to_r
    arch_z_top = max(crown_z + 0.014 * m_to_r, arch_z_base + 0.052 * m_to_r)
    arch_rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n_arc + 1):
        u = i / float(n_arc)
        ang = math.pi * (1.0 - u)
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
        r0, r1 = arch_rings[i], arch_rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            f = bm_muff.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = 1 if 0.22 <= (i / float(n_arc)) <= 0.78 else 0
    bm_muff.faces.new(list(reversed(arch_rings[0]))).material_index = 0
    bm_muff.faces.new(arch_rings[-1]).material_index = 0

    bmesh.ops.transform(bm_muff, matrix=rig.matrix_world, verts=bm_muff.verts)
    muff_obj = _make_mesh_obj(
        "Marksman_SlimEarPro",
        bm_muff,
        [mat_muff_shell, mat_muff_pad, mat_muff_rust, mat_muff_metal],
        col,
    )
    _parent_to_bone_preserve_world(muff_obj, rig, "head")
    parts.append(muff_obj)

    # ── 2. Modern Wraparound Clear Ballistic Range Safety Glasses ──
    lens_front_y = min(cornea_front_y - 0.020 * m_to_r, nose_front_y - 0.008 * m_to_r)
    lens_arc_r = 0.092 * m_to_r
    lens_ctr_y = lens_front_y + lens_arc_r
    lens_z_top = eye_mid.z + 0.021 * m_to_r
    lens_z_bot = eye_mid.z - 0.019 * m_to_r

    bm_lens = bmesh.new()
    n_u, n_v = 30, 6
    max_ang = math.radians(47.0)
    lens_grid: list[list[bmesh.types.BMVert]] = []
    for iu in range(n_u + 1):
        u = -1.0 + 2.0 * (iu / float(n_u))
        ang = u * max_ang
        px = lens_arc_r * math.sin(ang)
        py = lens_ctr_y - lens_arc_r * math.cos(ang)
        nose_cut = 0.014 * m_to_r * math.exp(-((u / 0.14) ** 2))
        z_b = lens_z_bot + nose_cut + 0.005 * m_to_r * (abs(u) ** 2.2)
        z_t = lens_z_top - 0.003 * m_to_r * (abs(u) ** 1.8)
        col_v: list[bmesh.types.BMVert] = []
        for iv in range(n_v + 1):
            pz = _lerp(z_b, z_t, iv / float(n_v))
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
    lens_obj = _make_mesh_obj("Marksman_BallisticGlasses_Lens", bm_lens, [mat_glass_lens], col)
    ms_l = lens_obj.modifiers.new("Solidify", type="SOLIDIFY")
    ms_l.thickness = 0.0016
    ms_l.offset = 0.0
    _disable_shadow_and_caustics(lens_obj)
    _parent_to_bone_preserve_world(lens_obj, rig, "head")
    parts.append(lens_obj)

    bm_frm = bmesh.new()
    bar_r = 0.0021 * m_to_r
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
            bm_frm.verts.new(
                Vector((px, py, pz))
                + out_v * (bar_r * math.cos(k * math.pi * 0.5))
                + up_v * (bar_r * math.sin(k * math.pi * 0.5))
            )
            for k in range(4)
        ]
        brow_rings.append(ring_v)
    for iu in range(n_u):
        r0, r1 = brow_rings[iu], brow_rings[iu + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_frm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))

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
                radius1=0.0020 * m_to_r,
                radius2=0.0016 * m_to_r,
                depth=seg.length,
                matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q_seg,
            )

    bmesh.ops.transform(bm_frm, matrix=rig.matrix_world, verts=bm_frm.verts)
    frm_obj = _make_mesh_obj("Marksman_BallisticGlasses_Frame", bm_frm, [mat_muff_shell], col)
    _parent_to_bone_preserve_world(frm_obj, rig, "head")
    parts.append(frm_obj)

    return parts


# ── Brand-New Zero-Clone Character Configurations ──
def _marksman_cfg() -> dict[str, Any]:
    """Modern Ballistics Test Marksman: distinct athletic build, short dark hair, graphite/burnt-rust test jacket."""
    return {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.66,
        "weight": 0.45,
        "height": 0.60,
        "caucasian": 0.55,
        "african": 0.20,
        "asian": 0.25,
        "target_height_m": 1.79,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short01.mhclo", "short04.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.016, 0.015, 0.015),
        "hair_tint_fac": 0.90,
        "hair_value_boost": 0.45,
        "hair_roughness": 0.56,
        "brow_tint_fac": 0.85,
        "iris_major_rgb": (0.16, 0.11, 0.07),
        "iris_minor_rgb": (0.07, 0.045, 0.025),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.044, 0.048, 0.055),
        "shirt_tint_fac": 0.88,
        "shirt_sat_override": 0.18,
        "shirt_value_boost": 0.60,
        "shirt_roughness": 0.78,
        "shirt_sheen": 0.24,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.028, 0.031, 0.036),
        "pants_tint_fac": 0.88,
        "pants_sat_override": 0.14,
        "pants_value_boost": 0.56,
        "pants_roughness": 0.80,
        "pants_sheen": 0.14,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.022, 0.022, 0.024),
        "shoe_tint_fac": 0.90,
    }


def _bodyguard_cfg() -> dict[str, Any]:
    """
    Elite Secret-Service / John-Wick Style Tactical Bodyguard:
      - Charismatic athletic early-30s male (uncovered face — ZERO helmet!)
      - Crisp midnight-navy / deep slate-blue long-sleeve fitted tactical shirt `(0.045, 0.085, 0.145)`
        providing razor-sharp silhouette contrast against the jet-black MOLLE bulletproof vest!
    """
    return {
        "gender": 1.0,
        "age": 0.50,
        "allow_youth": True,
        "muscle": 0.72,
        "weight": 0.42,
        "height": 0.63,
        "caucasian": 0.82,
        "african": 0.0,
        "asian": 0.18,
        "target_height_m": 1.79,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short01.mhclo", "short02.mhclo", "short04.mhclo"],
        "hair_tint_rgb": (0.015, 0.012, 0.010),
        "hair_tint_fac": 0.92,
        "hair_value_boost": 0.42,
        "hair_roughness": 0.54,
        "brow_tint_fac": 0.90,
        "iris_major_rgb": (0.24, 0.18, 0.10),
        "iris_minor_rgb": (0.10, 0.075, 0.042),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.045, 0.085, 0.145),
        "shirt_tint_fac": 0.92,
        "shirt_sat_override": 0.20,
        "shirt_value_boost": 0.70,
        "shirt_roughness": 0.76,
        "shirt_sheen": 0.22,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.032, 0.036, 0.044),
        "pants_tint_fac": 0.90,
        "pants_sat_override": 0.14,
        "pants_value_boost": 0.56,
        "pants_roughness": 0.80,
        "pants_sheen": 0.14,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.016, 0.017, 0.020),
        "shoe_tint_fac": 0.92,
    }


# ── Custom Eyelid/Blink Layering & Comedy Asymmetric Smirk / Cocky One-Eyebrow Raise ──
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
    smirk_squint: float = 0.0,
) -> None:
    """Enforce `-5.0°` `orbicularis03.L/R` open baseline, asymmetric natural blinks, squint & shock wide-eyes."""
    suppress = 1.0 - 0.85 * C.clamp(wide_amt, 0.0, 1.0)
    auto_l = mc._blink_envelope(t_s, blink_period, blink_phase) * suppress
    auto_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase) * suppress
    bl_l = max(auto_l, C.clamp(forced_blink, 0.0, 1.0))
    bl_r = max(auto_r, C.clamp(forced_blink * 0.96, 0.0, 1.0))

    gaze_lid = C.clamp(eye_pitch_deg * 0.22, -3.0, 3.5)
    # Subtle charismatic confidence half-squint on smirk without ever hiding iris/catchlights
    open_lid_l = C.clamp(-5.0 + gaze_lid + 5.2 * squint_amt - 4.2 * wide_amt - 1.4 * smirk_squint, -9.8, 4.0)
    open_lid_r = C.clamp(-5.0 + gaze_lid + 5.2 * squint_amt - 4.2 * wide_amt + 1.8 * smirk_squint, -9.8, 4.0)
    lid_l = min(28.5, bl_l * 27.5 + (1.0 - bl_l) * open_lid_l)
    lid_r = min(28.5, bl_r * 27.5 + (1.0 - bl_r) * open_lid_r)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)

    lower_dz_l = 0.00048 * squint_amt + 0.00055 * smirk_squint - 0.00055 * wide_amt
    lower_dz_r = 0.00048 * squint_amt + 0.00032 * smirk_squint - 0.00055 * wide_amt
    if "orbicularis04.L" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.L", 0.0, 0.0, lower_dz_l, frame=frame)
    if "orbicularis04.R" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.R", 0.0, 0.0, lower_dz_r, frame=frame)


def _apply_cocky_smirk_and_brow(
    rig: bpy.types.Object,
    frame: int,
    brow_asym: float,
    smirk_amt: float,
    base_brow_lift: float = 0.0,
) -> None:
    """
    Layer unmistakable Beat 7 viral comedy acting directly on MPFB2 facial bones:
      - `brow_asym` (`0..1`): Camera-facing LEFT eyebrow (`oculi01.L` + `oculi02.L`) arches high in a
        charismatic cocky eyebrow raise (`+8.8 mm`), while RIGHT brow (`oculi01.R` + `oculi02.R`)
        drops slightly (`-2.4 mm`) for an iconic one-eyebrow smirk!
      - `smirk_amt` (`0..1`): Asymmetric confident half-grin lifting camera-facing LEFT mouth corner
        (`risorius03.L` + `levator05.L`) strongly up & back while keeping jaw sleek & composed!
    """
    ba = C.clamp(float(brow_asym), 0.0, 1.0)
    sm = C.clamp(float(smirk_amt), 0.0, 1.0)
    if ba <= 1e-4 and sm <= 1e-4:
        return

    if ba > 1e-4:
        dz_l = base_brow_lift * 0.0062 + ba * 0.0086
        dz_r = base_brow_lift * 0.0060 - ba * 0.0024
        mc.set_bone_char_loc(rig, "oculi01.L", -0.0008 * ba, -0.0006 * ba, dz_l, frame=frame)
        mc.set_bone_char_loc(rig, "oculi01.R", +0.0014 * ba, 0.0, dz_r, frame=frame)
        if "oculi02.L" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "oculi02.L", 0.0, -0.0004 * ba, ba * 0.0058, frame=frame)
        if "oculi02.R" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "oculi02.R", 0.0, 0.0, -ba * 0.0014, frame=frame)

    if sm > 1e-4:
        # Strong charismatic asymmetric left-corner smirk (camera-facing side!) + gentle right counter-lift
        mc.set_bone_char_loc(
            rig, "risorius03.L",
            +0.0038 * sm,
            +0.0032 * sm,
            +0.0068 * sm,
            frame=frame,
        )
        mc.set_bone_char_loc(
            rig, "risorius03.R",
            -0.0014 * sm,
            +0.0010 * sm,
            +0.0020 * sm,
            frame=frame,
        )
        if "levator05.L" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "levator05.L", +0.0015 * sm, -0.0016 * sm, +0.0034 * sm, frame=frame)
        if "levator05.R" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "levator05.R", -0.0005 * sm, -0.0006 * sm, +0.0010 * sm, frame=frame)


# ── Hero #2 Choreography: Modern Ballistics Test Marksman ──
def _animate_marksman(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Ballistic_Marksman` (active Beats 1–3 & Beat 7; hidden during Stage 2 `f=811..1860`):
      - Beat 1 (`f=1..270`): Solid two-handed Glock 19 Gen 5 grip locked onto `C.GUN_GRIP_WORLD = (-1.15, 0, 1.33)`,
        press-check stabilization (`f=20..38`), crisp trigger squeeze (`f=46..68`), punchy wrist/arm/torso
        recoil kick synced to `C.glock_recoil_offset_at(f)` (`f=68..98`), firing reflex blink (`f=69..75`).
      - Beats 2–3 (`f=271..810`): Steady poised follow-through firing stance.
      - Beat 7A (`f=1861..2045`): Safe lowered low-ready stance watching the Bodyguard's hilarious reaction.
      - Beat 7B (`f=2045..2100`): Smooth return to EXACT Frame-1 firing grip (`f=2100 == f=1` loop!).
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    kf_set: set[int] = set(range(1, 271, 5))
    kf_set.update(range(44, 102, 2))    # Dense 2f trigger squeeze & Glock recoil window
    kf_set.update(range(65, 82, 1))     # 1f peak gunfire snap & reflex blink
    kf_set.update(range(275, 811, 15))  # Smooth follow-through across Beats 2–3
    kf_set.update({815, 1855})          # Minimal hidden hold during Stage 2 Cutaway
    kf_set.update(range(1861, 2046, 8)) # Relaxed low-ready during Beat 7A
    kf_set.update(range(2045, total_frames + 1, 3))  # Crisp whip-pan return to Frame-1 pose
    kf_set.update({
        1, 20, 38, 46, 68, 72, 80, 98, 270, 570, 600, 810,
        1861, 1925, 1972, 2008, 2045, 2088, 2095, total_frames,
    })
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    sx0, sy0 = C.SHOOTER_POS[0], C.SHOOTER_POS[1]
    gx0, gy0, gz0 = C.GUN_GRIP_WORLD

    for f in all_kfs:
        ff = float(f)
        # Lock exact phase at f=2100 -> f=1 for seamless 0.000 mm YouTube Shorts loop
        t_s = 0.0 if f == total_frames else (ff - 1.0) / float(C.FPS)

        if ff <= 810.0:
            low_ready = 0.0
        elif ff < float(C.EV["finale_cut"]):
            low_ready = 1.0
        else:
            # Safe low-ready through Beat 7A, then smoothly return to exact Frame-1 grip across Beat 7B!
            low_ready = 1.0 - _smoother_range(float(C.EV["loop_whip_start"]), 2092.0, ff)

        rx_gun, _ry_gun, pitch_gun = C.glock_recoil_offset_at(ff)
        recoil_n = C.clamp(pitch_gun / 15.5, 0.0, 1.0)
        _, _, pitch_lag = C.glock_recoil_offset_at(ff - 3.0)
        recoil_lag = C.clamp(pitch_lag / 15.5, 0.0, 1.0)

        # Press-check stabilization impulse at f=20..38
        pc_dt = ff - float(C.EV["slide_press_check"])
        press_chk = math.sin(math.pi * C.clamp(pc_dt / 18.0, 0.0, 1.0)) if 0.0 < pc_dt < 18.0 else 0.0

        kb = _lerp(0.24, 0.10, low_ready) + 0.04 * recoil_lag
        ws = _lerp(0.20, 0.08, low_ready)
        breath_ph = t_s * 1.90
        mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

        drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
        rig.location = Vector((sx0 - 0.009 * recoil_lag, sy0, base_z - drop_z))
        rig.keyframe_insert("location", frame=f)

        breath_rx = -math.sin(breath_ph) * 0.78
        torso_rx = _lerp(5.2, 1.0, low_ready) - 2.8 * recoil_lag + breath_rx
        torso_ry = _lerp(-1.0, 0.0, low_ready)
        torso_rz = _lerp(-3.2, 1.8, low_ready)
        for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
            _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)

        head_pitch = _lerp(3.0, 2.0, low_ready) - 2.0 * recoil_lag + 1.4 * math.sin(t_s * 1.5) * low_ready
        head_yaw = _lerp(+3.2, -1.5, low_ready)
        head_roll = _lerp(+3.4, 0.4, low_ready)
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

        # Marksman faces +X -> Right is -Y, Left is +Y
        # +0.018 m +X alignment seats right index finger cleanly on Glock Safe-Action trigger blade
        pitch_rad = math.radians(pitch_gun)
        r_fire_pos = Vector((gx0 + 0.018 + rx_gun, gy0 - 0.015, gz0 - 0.005 + 0.012 * recoil_n))
        l_fire_pos = Vector((
            gx0 + 0.032 + rx_gun - 0.008 * press_chk,
            gy0 + 0.019,
            gz0 - 0.010 + 0.014 * recoil_n + 0.012 * press_chk,
        ))
        fire_fwd = Vector((math.cos(pitch_rad), 0.0, math.sin(pitch_rad))).normalized()
        r_fire_palm = Vector((0.0, +0.96, -0.26)).normalized()
        l_fire_palm = Vector((0.0, -0.96, -0.26)).normalized()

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

        clav_elev_ua = _lerp(-78.0 - 10.0 * recoil_lag, -26.0, low_ready)
        _pose_clavicle_arm_to_world_target(
            rig, "right",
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
            rig, "left",
            grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
            hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
            hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
            pole_w=(l_pole.x, l_pole.y, l_pole.z),
            clav_ua_hint_deg=(clav_elev_ua, +18.0, -16.0),
            prev_quats=prev_quats,
            palm_offset_m=0.011,
            frame=f,
        )

        # Lowercase hand keys ("right", "left") + crisp trigger-finger squeeze across f=46..68!
        trig_sq = _smoother_range(float(C.EV["trigger_squeeze"]), float(C.EV["gun_fire"]), ff) * (
            1.0 - _smoother_range(float(C.EV["gun_fire"]) + 10.0, float(C.EV["gun_fire"]) + 28.0, ff)
        )
        idx_r = _lerp(0.28, 0.84, trig_sq) * (1.0 - 0.55 * low_ready)
        grip_c = _lerp(0.92, 0.58, low_ready)
        _apply_tactical_fingers(rig, "right", "relaxed", curl=grip_c, index_curl=idx_r, thumb_curl=0.72, frame=f)
        _apply_tactical_fingers(rig, "left", "relaxed", curl=grip_c * 0.94, index_curl=grip_c * 0.88, thumb_curl=0.55, frame=f)

        fire_blink = 0.0
        if 69.0 <= ff <= 75.0:
            fire_blink = math.sin(math.pi * C.clamp((ff - 69.0) / 6.0, 0.0, 1.0))
        squint_amt = _lerp(0.42 + 0.24 * recoil_n, 0.08, low_ready)
        brow_lift = _lerp(-0.34 - 0.14 * recoil_n, +0.06, low_ready)
        eye_pitch = _lerp(-1.5, 3.0, low_ready)
        eye_yaw = _lerp(-2.0, +2.0, low_ready)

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


# ── Hero #1 Choreography: Elite Secret-Service Bodyguard + Hilarious Beat 7 Survivor Payoff! ──
def _animate_bodyguard(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Hero_Bodyguard` (active Beats 1–3 & Beat 7; hidden during Stage 2 `f=811..1860`):
      - Beats 1–2 (`f=1..570`): Poised braced tactical stance facing `-X`, low unobstructed arms
        (`Z <= 1.15 m`), eyes tracking muzzle flash & incoming slow-mo bullet.
      - Beat 3 (`f=571..810`): Visceral chest impact recoil at `EV["vest_hit_9mm"]=600` locked to
        `C.operator_recoil_m_at(f)` (`spine -> chest -> shoulders -> head` kinetic chain, gasp
        `jaw <= 12.6°`, `-5.0° orbicularis03`, quick shock blink -> wide disbelief).
      - Beat 7A (`f=1861..2045`) — UNFORGETTABLE FUNNY SURVIVOR COMEDY PERFORMANCE:
        1. `f=1861..1905` (`funny_look_down=1880`): Head & eyes drop sharply toward smoking chest vest
           (`pitch +24.5°`), stunned eyebrow lift & exhale!
        2. `f=1905..1955` (`funny_pluck_bullet=1925`): Gloved right hand pinches flattened bullet cleanly
           out of vest (`C.beat7_plucked_bullet_world_at(f)`) and holds it up in front of his face!
        3. `f=1955..1995` (`funny_flick_away=1972`): Turns head & eyes **STRAIGHT INTO `-Y` CAMERA LENS**
           with a **cocky asymmetric one-eyebrow raise + smug half-grin + subtle chin nod**, and
           casually **FLICKS** the flattened bullet away with a crisp index-finger snap!
        4. `f=1995..2045` (`funny_shoulder_brush=2008` & `2026`): Open right hand sweeps across his
           camera-facing left shoulder (`C.OPERATOR_LEFT_SHOULDER_WORLD`) **TWICE** brushing dust off
           like *"No big deal!"*, holding his cool smug smirk until `loop_whip_start=2045`!
        5. `f=2045..2100`: Clean blend back to EXACT Frame-1 tactical stance (`0.000 mm` loop lock!).
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    kf_set: set[int] = set(range(1, 271, 10))
    kf_set.update(range(58, 86, 2))       # Muzzle eye saccade -> head brace
    kf_set.update(range(271, 571, 15))    # Beat 2 incoming slow-mo bullet lock-on
    kf_set.update(range(571, 811, 5))     # Beat 3 chest impact & recovery
    kf_set.update(range(596, 646, 1))     # 1f dense chest slam, shock blink, recoil peak (`f=600..624`)
    kf_set.update(range(646, 710, 3))     # Smooth post-impact settle
    kf_set.update({815, 1855})            # Minimal hidden hold during Stage 2 Cutaway
    # Dense Beat 7A hilarious comedy acting (`f=1861..2045`)!
    kf_set.update(range(1861, 2046, 3))
    kf_set.update(range(1874, 1890, 1))   # Look down snap at `funny_look_down=1880`
    kf_set.update(range(1918, 1934, 1))   # Precision bullet pinch at `funny_pluck_bullet=1925`
    kf_set.update(range(1950, 1984, 1))   # Hold up, direct camera lock, cocky smirk & crisp flick (`1972`)
    kf_set.update(range(1998, 2038, 1))   # Double left-shoulder brush sweeps (`2008` & `2026`)
    kf_set.update(range(2045, total_frames + 1, 4))  # Smooth Beat 7B reset to Frame-1 stance
    kf_set.update({
        1, 60, 68, 80, 270, 570, 599, 600, 604, 608, 624, 660, 720, 810,
        1861, 1880, 1905, 1925, 1950, 1968, 1971, 1972, 1976, 1985,
        2001, 2008, 2015, 2021, 2026, 2035, 2045, 2096, total_frames,
    })
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    ox0, oy0 = C.OPERATOR_POS[0], C.OPERATOR_POS[1]
    sh_l = Vector(C.OPERATOR_LEFT_SHOULDER_WORLD)  # (1.31, -0.17, 1.48) camera-facing shoulder!
    has_unlocked_spine3 = "spine03" in rig.pose.bones and not rig.data.bones["spine03"].use_connect

    # Bodyguard world-space basis (`yaw = -90°`: f_w = (-1, 0, 0) toward Marksman, l_w = (0, -1, 0) toward -Y cam!)
    yaw_rad = math.radians(C.OPERATOR_YAW_DEG)
    f_w = Vector((math.sin(yaw_rad), -math.cos(yaw_rad), 0.0)).normalized()
    l_w = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0)).normalized()
    u_w = Vector((0.0, 0.0, 1.0))

    def _off_w(rx_off: float, fwd: float, lat: float, z: float) -> Vector:
        return Vector((ox0 + rx_off, oy0, 0.0)) + f_w * fwd + l_w * lat + u_w * z

    # Exact Frame-1 ready pose constants (shared identically at f=1 and f=2100 for 0.000 mm loop lock!)
    f1_l_pos = _off_w(0.0, fwd=0.15, lat=+0.30, z=1.07 + 0.004 * math.sin(0.35))
    f1_r_pos = _off_w(0.0, fwd=0.17, lat=-0.29, z=1.08 + 0.004 * math.sin(0.35))
    f1_l_fwd = (f_w * 0.80 - l_w * 0.12 - u_w * 0.58).normalized()
    f1_r_fwd = (f_w * 0.80 + l_w * 0.12 - u_w * 0.58).normalized()
    f1_l_palm = (-l_w * 0.88 - f_w * 0.22 - u_w * 0.42).normalized()
    f1_r_palm = (+l_w * 0.88 - f_w * 0.22 - u_w * 0.42).normalized()
    f1_l_pole = (-f_w * 0.55 + l_w * 0.68 - u_w * 0.48).normalized()
    f1_r_pole = (-f_w * 0.55 - l_w * 0.68 - u_w * 0.48).normalized()

    def _eval_beat7_right_hand(ff: float, breath_ph: float) -> tuple[Vector, Vector, Vector, Vector, tuple[float, float, float], str, float, float, float, float]:
        """
        Piecewise-smooth Beat 7A right-hand comedy trajectory:
          1861..1925: Lift from waist cleanly onto lodged bullet `C.beat7_plucked_bullet_world_at(1925)`
          1925..1972: Pinch & lift flattened bullet locked 1:1 to `C.beat7_plucked_bullet_world_at(ff)`
          1972..1986: Crisp index-finger FLICK snapping bullet playfully away!
          1986..2045: Double open-palm sweep brushing dust off left shoulder (`2008` & `2026`)!
        Returns `(pos, fwd, palm, pole, clav_hint, base_pose, curl, idx_curl, splay, thumb_curl)`.
        """
        r_idle = _off_w(0.0, fwd=0.17, lat=-0.28, z=1.09 + 0.005 * math.sin(breath_ph))
        b_pluck = Vector(C.beat7_plucked_bullet_world_at(float(C.EV["funny_pluck_bullet"])))  # (1.222, 0.0, 1.350)
        b_flick = Vector(C.beat7_plucked_bullet_world_at(float(C.EV["funny_flick_away"])))    # (1.060, -0.150, 1.445)

        # Anchor orientations
        fwd_idle = f1_r_fwd
        palm_idle = f1_r_palm
        pole_idle = f1_r_pole

        fwd_pluck = Vector((-0.18, -0.86, +0.47)).normalized()
        palm_pluck = Vector((+0.84, -0.22, -0.49)).normalized()
        pole_pluck = Vector((-0.38, +0.72, -0.58)).normalized()

        fwd_hold = Vector((-0.36, -0.74, +0.56)).normalized()
        palm_hold = Vector((+0.64, -0.48, -0.60)).normalized()
        pole_hold = Vector((-0.46, +0.60, -0.65)).normalized()

        fwd_flick = Vector((-0.56, -0.74, +0.37)).normalized()
        palm_flick = Vector((+0.48, -0.52, -0.70)).normalized()

        # Open flat-palm shoulder brush orientation (forearm strictly in front of vest: zero clip!)
        fwd_brush = Vector((-0.26, -0.92, -0.28)).normalized()
        palm_brush = Vector((+0.50, +0.16, -0.85)).normalized()
        pole_brush = Vector((-0.72, +0.26, -0.64)).normalized()

        # Target points for pinch, flick, and double left-shoulder brush
        p_pluck = b_pluck + Vector((-0.015, +0.010, -0.008))
        p_flick_end = b_flick + Vector((-0.045, -0.068, +0.028))

        # Double shoulder brush waypoints relative to `C.OPERATOR_LEFT_SHOULDER_WORLD = (1.31, -0.17, 1.48)`
        p_sh_inner = Vector((sh_l.x - 0.055, sh_l.y + 0.052, sh_l.z + 0.044))   # (1.255, -0.118, 1.524)
        p_sh_crest = Vector((sh_l.x - 0.072, sh_l.y - 0.025, sh_l.z + 0.026))   # (1.238, -0.195, 1.506)
        p_sh_flick = Vector((sh_l.x - 0.155, sh_l.y - 0.105, sh_l.z - 0.028))   # (1.155, -0.275, 1.452)
        p_sh_settle = Vector((sh_l.x - 0.160, sh_l.y - 0.065, sh_l.z - 0.145))  # (1.150, -0.235, 1.335)

        if ff <= 1925.0:
            # Phase 1->2: Smooth outward-forward reach up to lodged chest bullet (arc keeps hand clear of vest!)
            u = _smoother_range(1892.0, 1925.0, ff)
            pos = r_idle.lerp(p_pluck, u) + Vector((-0.055 * math.sin(math.pi * u), +0.020 * math.sin(math.pi * u), 0.0))
            fwd = fwd_idle.lerp(fwd_pluck, u).normalized()
            palm = palm_idle.lerp(palm_pluck, u).normalized()
            pole = pole_idle.lerp(pole_pluck, u).normalized()
            clav = (_lerp(-10.0, -42.0, u), _lerp(-24.0, -8.0, u), _lerp(+4.0, +24.0, u))
            # Fingers open slightly approaching bullet, then close cleanly into pinch at f=1925!
            pinch_close = _smoother_range(1914.0, 1925.0, ff)
            curl = _lerp(0.42, 0.78, pinch_close)
            idx_c = _lerp(0.24, 0.62, pinch_close)
            thm_c = _lerp(0.36, 0.72, pinch_close)
            return (pos, fwd, palm, pole, clav, "relaxed", curl, idx_c, 0.12 * (1.0 - pinch_close), thm_c)

        if ff <= 1972.0:
            # Phase 2->3: Extract bullet & lift straight along `C.beat7_plucked_bullet_world_at(ff)`!
            u = _smoother_range(1925.0, 1972.0, ff)
            b_now = Vector(C.beat7_plucked_bullet_world_at(ff))
            # Tiny 3-frame flick anticipation coil right before f=1972
            u_coil = _smoother_range(1967.0, 1971.5, ff)
            off_start = Vector((-0.015, +0.010, -0.008))
            off_hold = Vector((+0.010, +0.012, -0.012))
            pos = b_now + off_start.lerp(off_hold, u) + Vector((+0.012, +0.010, -0.006)) * u_coil
            fwd = fwd_pluck.lerp(fwd_hold, u).normalized()
            palm = palm_pluck.lerp(palm_hold, u).normalized()
            pole = pole_pluck.lerp(pole_hold, u).normalized()
            clav = (_lerp(-42.0, -56.0, u), _lerp(-8.0, -4.0, u), _lerp(+24.0, +32.0, u))
            # Crisp thumb-index pinch tightening into flick load at f=1971
            idx_c = _lerp(0.62, 0.86, u_coil)
            thm_c = _lerp(0.72, 0.84, u_coil)
            return (pos, fwd, palm, pole, clav, "relaxed", 0.80, idx_c, 0.04, thm_c)

        if ff <= 1986.0:
            # Phase 3: CRISP BULLET FLICK! Index finger rockets straight open in 4 frames (`1972..1976`)!
            u_snap = _smoother_range(1972.0, 1977.0, ff)
            u_rel = _smoother_range(1977.0, 1986.0, ff)
            p_start = b_flick + Vector((+0.010, +0.012, -0.012))
            p_mid = p_flick_end
            p_next = Vector((sh_l.x - 0.16, sh_l.y + 0.01, sh_l.z + 0.015))
            pos = p_start.lerp(p_mid, u_snap) if ff <= 1977.0 else p_mid.lerp(p_next, u_rel)
            fwd = fwd_hold.lerp(fwd_flick, u_snap).normalized()
            palm = palm_hold.lerp(palm_flick, u_snap).normalized()
            pole = pole_hold.lerp(pole_brush, u_rel * 0.5).normalized()
            clav = (-58.0, -4.0, +34.0)
            # Explosive index-finger flick release (`0.86 -> 0.04`)!
            idx_c = _lerp(0.86, 0.04, _smoother_range(1972.0, 1976.0, ff))
            curl = _lerp(0.80, 0.42, u_rel)
            thm_c = _lerp(0.84, 0.22, u_snap)
            return (pos, fwd, palm, pole, clav, "point" if ff <= 1980.0 else "present", curl, idx_c, 0.18 * u_snap, thm_c)

        # Phase 4 (`f=1986..2045`): DOUBLE LEFT-SHOULDER DUST BRUSH (`f=2008` & `f=2026`)!
        p_entry = Vector((sh_l.x - 0.16, sh_l.y + 0.01, sh_l.z + 0.015))
        if ff <= 2001.0:
            u = _smoother_range(1986.0, 2001.0, ff)
            pos = p_entry.lerp(p_sh_inner, u) + Vector((-0.032 * math.sin(math.pi * u), 0.0, 0.016 * math.sin(math.pi * u)))
            fwd = fwd_flick.lerp(fwd_brush, u).normalized()
            palm = palm_flick.lerp(palm_brush, u).normalized()
            pole = pole_hold.lerp(pole_brush, 0.5 + 0.5 * u).normalized()
        elif ff <= 2008.0:
            # Brush #1 contact sweep across `OPERATOR_LEFT_SHOULDER_WORLD`!
            u = _smoother_range(2001.0, 2008.0, ff)
            pos = p_sh_inner.lerp(p_sh_crest, u)
            fwd, palm, pole = fwd_brush, palm_brush, pole_brush
        elif ff <= 2015.0:
            # Brush #1 flick-off flourish outward
            u = _smoother_range(2008.0, 2015.0, ff)
            pos = p_sh_crest.lerp(p_sh_flick, u)
            fwd = fwd_brush.lerp(Vector((-0.42, -0.88, -0.22)).normalized(), u).normalized()
            palm = palm_brush.lerp(Vector((+0.36, +0.28, -0.89)).normalized(), u).normalized()
            pole = pole_brush
        elif ff <= 2021.0:
            # Quick re-cock back to inner shoulder top for Brush #2!
            u = _smoother_range(2015.0, 2021.0, ff)
            pos = p_sh_flick.lerp(p_sh_inner, u) + Vector((-0.025 * math.sin(math.pi * u), 0.0, 0.034 * math.sin(math.pi * u)))
            fwd = Vector((-0.42, -0.88, -0.22)).lerp(fwd_brush, u).normalized()
            palm = Vector((+0.36, +0.28, -0.89)).lerp(palm_brush, u).normalized()
            pole = pole_brush
        elif ff <= 2026.0:
            # Brush #2 crisp second sweep across `OPERATOR_LEFT_SHOULDER_WORLD`!
            u = _smoother_range(2021.0, 2026.0, ff)
            pos = p_sh_inner.lerp(p_sh_crest + Vector((-0.005, -0.010, -0.004)), u)
            fwd, palm, pole = fwd_brush, palm_brush, pole_brush
        elif ff <= 2035.0:
            # Brush #2 stylish flick-off
            u = _smoother_range(2026.0, 2035.0, ff)
            pos = (p_sh_crest + Vector((-0.005, -0.010, -0.004))).lerp(p_sh_flick + Vector((-0.01, -0.01, -0.02)), u)
            fwd = fwd_brush.lerp(Vector((-0.46, -0.85, -0.26)).normalized(), u).normalized()
            palm = palm_brush.lerp(Vector((+0.32, +0.30, -0.90)).normalized(), u).normalized()
            pole = pole_brush
        else:
            # Cool relaxed post-brush drop holding smug smirk through f=2045
            u = _smoother_range(2035.0, 2045.0, ff)
            pos = (p_sh_flick + Vector((-0.01, -0.01, -0.02))).lerp(p_sh_settle, u)
            fwd = Vector((-0.46, -0.85, -0.26)).lerp(fwd_idle, u * 0.45).normalized()
            palm = Vector((+0.32, +0.30, -0.90)).lerp(palm_idle, u * 0.45).normalized()
            pole = pole_brush.lerp(pole_idle, u * 0.45).normalized()

        clav = (-52.0, -2.0, +34.0)
        return (pos, fwd, palm, pole, clav, "present", 0.14, 0.10, 0.05, 0.22)

    for f in all_kfs:
        ff = float(f)
        # Lock exact phase at f=2100 -> f=1 for 0.000 mm loop lock!
        t_s = 0.0 if f == total_frames else (ff - 1.0) / float(C.FPS)
        recoil_x = C.operator_recoil_m_at(ff)

        # ── BEATS 1–2 (`f=1..599`): Poised Secret-Service Stance + Incoming Bullet Tracking ──
        if ff < float(C.EV["vest_hit_9mm"]):
            u_eye_muzzle = _smoother_range(60.0, 66.0, ff)   # Eye saccade 5f ahead of head brace!
            u_head_brace = _smoother_range(65.0, 78.0, ff)
            u_track_9mm = _smoother_range(80.0, 595.0, ff)   # Tense incoming slow-mo bullet lock-on!

            kb = _lerp(0.08, 0.12, u_head_brace) + 0.03 * u_track_9mm
            ws = -0.14 - 0.06 * u_head_brace
            breath_ph = t_s * 2.10 + 0.35
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0 + recoil_x, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            breath_rx = -math.sin(breath_ph) * 0.65
            torso_rx = _lerp(0.3, 1.1, u_head_brace) + 0.6 * u_track_9mm + breath_rx
            torso_ry = _lerp(0.2, 0.6, u_head_brace)
            torso_rz = _lerp(+1.2, +0.2, u_head_brace)
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            head_pitch = _lerp(0.8, 3.2, u_head_brace) + 1.2 * u_track_9mm
            head_yaw = _lerp(+2.0, -0.8, u_head_brace)
            head_roll = _lerp(0.0, -1.6, u_head_brace)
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

            # Arms strictly LOW (`Z = 1.07..1.12 m <= 1.15 m`) -> chest vest & face 100% clear!
            tense_arm = 0.55 * u_head_brace + 0.45 * u_track_9mm
            l_ready_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.15, 0.18, tense_arm),
                lat=_lerp(+0.30, +0.32, tense_arm),
                z=_lerp(1.07, 1.11, tense_arm) + 0.004 * math.sin(breath_ph),
            )
            r_ready_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.17, 0.20, tense_arm),
                lat=_lerp(-0.29, -0.31, tense_arm),
                z=_lerp(1.08, 1.12, tense_arm) + 0.004 * math.sin(breath_ph),
            )

            _pose_clavicle_arm_to_world_target(
                rig, "left",
                grip_target_w=(l_ready_pos.x, l_ready_pos.y, l_ready_pos.z),
                hand_fwd_w=(f1_l_fwd.x, f1_l_fwd.y, f1_l_fwd.z),
                hand_palm_w=(f1_l_palm.x, f1_l_palm.y, f1_l_palm.z),
                pole_w=(f1_l_pole.x, f1_l_pole.y, f1_l_pole.z),
                clav_ua_hint_deg=(-8.0 - 4.0 * tense_arm, +24.0, -4.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _pose_clavicle_arm_to_world_target(
                rig, "right",
                grip_target_w=(r_ready_pos.x, r_ready_pos.y, r_ready_pos.z),
                hand_fwd_w=(f1_r_fwd.x, f1_r_fwd.y, f1_r_fwd.z),
                hand_palm_w=(f1_r_palm.x, f1_r_palm.y, f1_r_palm.z),
                pole_w=(f1_r_pole.x, f1_r_pole.y, f1_r_pole.z),
                clav_ua_hint_deg=(-8.0 - 4.0 * tense_arm, -24.0, +4.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )

            hand_curl = _lerp(0.46, 0.78, tense_arm)
            _apply_tactical_fingers(rig, "left", "relaxed", curl=hand_curl, thumb_curl=0.58, frame=f)
            _apply_tactical_fingers(rig, "right", "relaxed", curl=hand_curl, thumb_curl=0.58, frame=f)

            eye_yaw = _lerp(+3.0, -2.5, u_eye_muzzle) + 1.2 * u_head_brace
            eye_pitch = _lerp(0.5, 2.2, u_eye_muzzle) + 2.8 * u_track_9mm
            brow_lift = _lerp(-0.20, -0.48, u_head_brace) - 0.10 * u_track_9mm
            jaw_deg = C.clamp(_lerp(1.0, 3.8, u_head_brace) + 0.8 * u_track_9mm, 0.0, 5.2)
            wide_flash = _smoother_range(62.0, 68.0, ff) * (1.0 - _smoother_range(76.0, 92.0, ff)) * 0.42

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=jaw_deg, brow_lift=brow_lift, smile=-0.16 * u_head_brace,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch, lip_narrow=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.26 * u_track_9mm, wide_amt=wide_flash, forced_blink=0.0,
                blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 3 IMPACT (`f=600..810`): Visceral Chest Impact Recoil Kinetic Chain + Shock Gasp! ──
        elif ff <= 810.0:
            dt = ff - float(C.EV["vest_hit_9mm"])  # 0 at f=600, 24 at f=624 peak!

            # Kinetic chain: spine/chest snap (dt=0..16) -> shoulders/arms stagger (dt=3..20)
            # -> head forward lag (dt=0..7) -> head backward whiplash (dt=6..24) -> stunned chest glance!
            u_chest = _smoother_range(0.0, 14.0, dt) * (1.0 - 0.68 * _smoother_range(24.0, 96.0, dt))
            u_arm_flinch = _smoother_range(3.0, 18.0, dt) * (1.0 - 0.62 * _smoother_range(28.0, 104.0, dt))
            u_head_fwd_lag = math.sin(math.pi * C.clamp(dt / 7.0, 0.0, 1.0)) if dt <= 7.0 else 0.0
            u_head_snap = _smoother_range(6.0, 24.0, dt) * (1.0 - _smoother_range(30.0, 76.0, dt))
            u_chest_check = _smoother_range(58.0, 118.0, dt)

            kb = 0.14 + 0.06 * u_chest - 0.04 * u_chest_check
            ws = -0.20 - 0.08 * u_chest
            breath_ph = t_s * 3.2 + 0.35
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0 + recoil_x, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            torso_rx = 1.6 - 4.8 * u_chest + 1.8 * u_chest_check - math.sin(breath_ph) * 0.72
            torso_ry = 0.6 - 1.9 * u_chest
            torso_rz = +0.2 + 3.4 * u_chest + 2.2 * u_chest_check
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, +0.0055 * u_chest, -0.0022 * u_chest, frame=f)

            head_pitch = 4.4 + 5.8 * u_head_fwd_lag - 18.0 * u_head_snap + 14.5 * u_chest_check
            head_yaw = -0.8 + 15.5 * u_head_snap + 8.5 * u_chest_check
            head_roll = -1.6 + 7.2 * u_head_snap - 2.2 * u_chest_check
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

            # Low-outward balance stagger: hands stay strictly `< Z = 1.20 m`, NEVER blocking chest impact or face!
            l_stg_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.18, 0.03, u_arm_flinch),
                lat=_lerp(+0.32, +0.46, u_arm_flinch),
                z=_lerp(1.11, 1.14, u_arm_flinch) - 0.02 * u_chest_check,
            )
            r_stg_pos = _off_w(
                recoil_x,
                fwd=_lerp(0.20, 0.07, u_arm_flinch),
                lat=_lerp(-0.31, -0.46, u_arm_flinch),
                z=_lerp(1.12, 1.16, u_arm_flinch) - 0.02 * u_chest_check,
            )
            l_stg_fwd = (f_w * _lerp(0.80, 0.35, u_arm_flinch) + l_w * _lerp(-0.12, +0.72, u_arm_flinch) - u_w * 0.58).normalized()
            r_stg_fwd = (f_w * _lerp(0.80, 0.35, u_arm_flinch) + l_w * _lerp(+0.12, -0.72, u_arm_flinch) - u_w * 0.58).normalized()
            l_stg_palm = (-l_w * _lerp(0.88, 0.48, u_arm_flinch) + f_w * _lerp(-0.22, +0.62, u_arm_flinch) - u_w * 0.55).normalized()
            r_stg_palm = (+l_w * _lerp(0.88, 0.48, u_arm_flinch) + f_w * _lerp(-0.22, +0.62, u_arm_flinch) - u_w * 0.55).normalized()
            l_stg_pole = (-f_w * 0.62 + l_w * 0.60 - u_w * 0.50).normalized()
            r_stg_pole = (-f_w * 0.62 - l_w * 0.60 - u_w * 0.50).normalized()

            _pose_clavicle_arm_to_world_target(
                rig, "left",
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
                rig, "right",
                grip_target_w=(r_stg_pos.x, r_stg_pos.y, r_stg_pos.z),
                hand_fwd_w=(r_stg_fwd.x, r_stg_fwd.y, r_stg_fwd.z),
                hand_palm_w=(r_stg_palm.x, r_stg_palm.y, r_stg_palm.z),
                pole_w=(r_stg_pole.x, r_stg_pole.y, r_stg_pole.z),
                clav_ua_hint_deg=(-6.0 + 10.0 * u_arm_flinch, -16.0, -10.0 * u_arm_flinch),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )

            splay_shock = 0.78 * u_arm_flinch
            curl_shock = _lerp(0.72, 0.16, u_arm_flinch)
            h_pose = "shock" if u_arm_flinch > 0.35 else "relaxed"
            _apply_tactical_fingers(rig, "left", h_pose, curl=curl_shock, splay=splay_shock, thumb_curl=0.32, frame=f)
            _apply_tactical_fingers(rig, "right", h_pose, curl=curl_shock, splay=splay_shock, thumb_curl=0.32, frame=f)

            # Quick shock blink at f=601..607 -> snaps wide open in disbelief (`f=608..655`)!
            shock_blink = 0.0
            if 1.0 <= dt <= 7.0:
                shock_blink = math.sin(math.pi * C.clamp((dt - 1.0) / 6.0, 0.0, 1.0))
            wide_stun = _smoother_range(7.0, 14.0, dt) * (1.0 - _smoother_range(46.0, 100.0, dt))

            # Visceral shock gasp strictly `<= 12.6°` (peaks at `12.3°`)
            u_gasp = _smoother_range(2.0, 18.0, dt) * (1.0 - 0.72 * _smoother_range(30.0, 96.0, dt))
            jaw_deg = C.clamp(4.4 + 7.9 * u_gasp, 0.0, 12.6)
            brow_lift = _lerp(-0.48, +0.62, _smoother_range(6.0, 15.0, dt)) - 0.32 * u_chest_check
            eye_yaw = _lerp(-2.5, +7.0, u_head_snap) + 4.5 * u_chest_check
            eye_pitch = _lerp(3.0, -3.5, u_head_snap) + 12.5 * u_chest_check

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

        # ── STAGE 2 OFF-STAGE HIDDEN HOLD (`f=811..1860`) ──
        elif ff < float(C.EV["finale_cut"]):
            kb = 0.06
            breath_ph = t_s * 1.80
            mc.apply_natural_stance(rig, frame=f, weight_shift=0.10, breath_phase=breath_ph, knee_bend=kb)
            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)
            for bname in ("spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "head"):
                _set_char_rot_cont(rig, bname, 0.0, 0.0, 0.0, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)
            mc.apply_arm_with_clavicle(rig, "left", (-10.0, +28.0, -4.0), (-26.0, 0.0, -8.0), frame=f)
            mc.apply_arm_with_clavicle(rig, "right", (-10.0, -28.0, +4.0), (-26.0, 0.0, +8.0), frame=f)
            for bn in (
                "clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L",
                "clavicle.R", "upperarm01.R", "lowerarm01.R", "wrist.R",
            ):
                pb_b = rig.pose.bones.get(bn)
                if pb_b is not None:
                    _set_quat_continuous(pb_b, pb_b.rotation_quaternion.copy(), prev_quats, frame=f)
            _apply_tactical_fingers(rig, "left", "relaxed", curl=0.45, frame=f)
            _apply_tactical_fingers(rig, "right", "relaxed", curl=0.45, frame=f)
            mc.apply_facial_acting(
                rig, t=t_s, frame=f, jaw_open_deg=0.6, brow_lift=0.0, smile=0.05,
                blink_period=3.10, blink_phase=1.45, eye_yaw_deg=0.0, eye_pitch_deg=0.0,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=0.0, squint_amt=0.0, wide_amt=0.0,
                forced_blink=0.0, blink_period=3.10, blink_phase=1.45,
            )

        # ── BEAT 7 (`f=1861..2100`): HILARIOUS VIRAL SURVIVOR ACTING + EXACT FRAME-1 LOOP RESET! ──
        else:
            # Beat 7B smooth loop reset back to EXACT Frame-1 pose across `f=2045..2096`
            u_reset = _smoother_range(float(C.EV["loop_whip_start"]), 2096.0, ff)
            act = 1.0 - u_reset

            # Comedy timing envelopes across Beat 7A (`f=1861..2045`):
            # 1. Look down at smoking chest vest (`1861..1905`, peak at `funny_look_down=1880`)
            u_look_down = _smoother_range(1866.0, 1882.0, ff) * (1.0 - _smoother_range(1924.0, 1954.0, ff))
            u_eye_down = _smoother_range(1862.0, 1874.0, ff) * (1.0 - _smoother_range(1920.0, 1948.0, ff))
            # 2. Direct-to-camera lock (`-Y`, 5f eye saccade lead `1952..1960` -> head turn `1957..1972`)
            u_eye_cam = _smoother_range(1952.0, 1960.0, ff) * act
            u_head_cam = _smoother_range(1956.0, 1972.0, ff) * act
            # 3. Cocky one-eyebrow raise + smug half-grin (`1954..2045`)
            u_smirk = _smoother_range(1952.0, 1970.0, ff) * act
            u_brow_cocky = _smoother_range(1956.0, 1972.0, ff) * act
            # 4. Subtle cheeky shoulder-brush bounce & head tilt during brushes (`2008` & `2026`)
            u_brush_phase = _smoother_range(1994.0, 2004.0, ff) * (1.0 - _smoother_range(2034.0, 2046.0, ff))
            b1_pop = _pulse_bell(2002.0, 2008.0, 2015.0, ff)
            b2_pop = _pulse_bell(2020.0, 2026.0, 2034.0, ff)
            # 5. Subtle smug chin nod right after flick (`1975..1992`) & after 2nd brush (`2028..2044`)
            nod_1 = _pulse_bell(1974.0, 1982.0, 1992.0, ff) * 4.2
            nod_2 = _pulse_bell(2028.0, 2036.0, 2045.0, ff) * 4.8
            # 6. Stunned exhale right at `funny_look_down=1880`
            u_exhale = _pulse_bell(1874.0, 1884.0, 1906.0, ff)

            kb = _lerp(0.08, 0.06, act)
            ws = _lerp(-0.14, +0.16, act)
            breath_ph = (t_s * 2.10 + 0.35) if f == total_frames else (t_s * 1.85 + 0.35)
            mc.apply_natural_stance(rig, frame=f, weight_shift=ws, breath_phase=breath_ph, knee_bend=kb)

            drop_z = (l_thigh + l_shin) * (1.0 - math.cos(math.radians(20.0 * kb)))
            rig.location = Vector((ox0, oy0, base_z - drop_z))
            rig.keyframe_insert("location", frame=f)

            # Torso turns slightly toward `-Y` camera (+rz up to +14°) so face + chest + left shoulder read cleanly!
            breath_rx = -math.sin(breath_ph) * 0.65
            torso_rx = _lerp(0.3, 1.4 * u_look_down - 0.6 * u_head_cam, act) + breath_rx
            torso_ry = _lerp(0.2, -1.6 * u_brush_phase - 1.2 * (b1_pop + b2_pop), act)
            torso_rz = _lerp(+1.2, +8.5 + 6.0 * u_head_cam - 2.0 * (b1_pop + b2_pop), act)
            for bname, wf in (("spine05", 0.22), ("spine04", 0.22), ("spine03", 0.24), ("spine02", 0.18), ("spine01", 0.14)):
                _set_char_rot_cont(rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f)
            if has_unlocked_spine3:
                mc.set_bone_char_loc(rig, "spine03", 0.0, 0.0, 0.0, frame=f)

            # Head acting:
            #  - Look down +24.5° at smoking vest (`1880..1925`)
            #  - Lift & swivel directly toward `-Y` camera (`torso +14.5° + head +40° + eyes +11° = 65.5°` dead-center lens lock!)
            #  - Playful smug roll tilt `-5.5°` during double shoulder brush ("No big deal!") + subtle chin nods!
            head_pitch_b7 = (
                24.5 * u_look_down
                + 2.8 * u_head_cam
                + nod_1
                + nod_2
                - 1.8 * (b1_pop + b2_pop)
            )
            head_yaw_b7 = 11.0 + 29.0 * u_head_cam
            head_roll_b7 = -2.2 * u_look_down - 2.6 * u_head_cam - 4.8 * u_brush_phase - 2.2 * (b1_pop + b2_pop)

            head_pitch = _lerp(0.8, head_pitch_b7, act)
            head_yaw = _lerp(+2.0, head_yaw_b7, act)
            head_roll = _lerp(0.0, head_roll_b7, act)

            _set_char_rot_cont(
                rig, "neck01",
                -torso_rx * 0.26 + head_pitch * 0.44,
                -torso_ry * 0.20 + head_roll * 0.40,
                -torso_rz * 0.25 + head_yaw * 0.42,
                prev_quats, frame=f,
            )
            _set_char_rot_cont(
                rig, "head",
                -torso_rx * 0.22 + head_pitch * 0.56,
                -torso_ry * 0.20 + head_roll * 0.60,
                -torso_rz * 0.20 + head_yaw * 0.58,
                prev_quats, frame=f,
            )
            bpy.context.view_layer.update()

            # RIGHT ARM: Hilarious pluck -> inspect -> crisp flick -> double left-shoulder brush -> Frame-1 reset!
            r_b7_pos, r_b7_fwd, r_b7_palm, r_b7_pole, r_b7_clav, r_b7_pose, r_b7_curl, r_b7_idx, r_b7_splay, r_b7_thm = (
                _eval_beat7_right_hand(ff, breath_ph)
            )
            r_pos = r_b7_pos.lerp(f1_r_pos, u_reset)
            # Clear chest vest gently during Beat 7B reset arc
            if 0.02 < u_reset < 0.98:
                r_pos = r_pos + Vector((-0.06 * math.sin(math.pi * u_reset), 0.0, 0.0))
            r_fwd = r_b7_fwd.lerp(f1_r_fwd, u_reset).normalized()
            r_palm = r_b7_palm.lerp(f1_r_palm, u_reset).normalized()
            r_pole = r_b7_pole.lerp(f1_r_pole, u_reset).normalized()
            r_clav = (
                _lerp(r_b7_clav[0], -8.0, u_reset),
                _lerp(r_b7_clav[1], -24.0, u_reset),
                _lerp(r_b7_clav[2], +4.0, u_reset),
            )
            _pose_clavicle_arm_to_world_target(
                rig, "right",
                grip_target_w=(r_pos.x, r_pos.y, r_pos.z),
                hand_fwd_w=(r_fwd.x, r_fwd.y, r_fwd.z),
                hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
                pole_w=(r_pole.x, r_pole.y, r_pole.z),
                clav_ua_hint_deg=r_clav,
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _apply_tactical_fingers(
                rig, "right",
                r_b7_pose if u_reset < 0.5 else "relaxed",
                curl=_lerp(r_b7_curl, 0.46, u_reset),
                index_curl=_lerp(r_b7_idx, 0.46, u_reset),
                splay=_lerp(r_b7_splay, 0.0, u_reset),
                thumb_curl=_lerp(r_b7_thm, 0.58, u_reset),
                frame=f,
            )

            # LEFT ARM: Relaxed confident low-hip poise (leaves left shoulder & vest 100% open for brushing!)
            l_b7_pos = _off_w(
                0.0,
                fwd=0.11,
                lat=+0.29 + 0.015 * u_brush_phase,
                z=1.06 + 0.005 * math.sin(breath_ph) - 0.012 * (b1_pop + b2_pop),
            )
            l_b7_fwd = (f_w * 0.64 - l_w * 0.22 - u_w * 0.74).normalized()
            l_b7_palm = (-l_w * 0.88 - f_w * 0.16 - u_w * 0.44).normalized()
            l_b7_pole = (-f_w * 0.52 + l_w * 0.72 - u_w * 0.46).normalized()
            l_pos = l_b7_pos.lerp(f1_l_pos, u_reset)
            l_fwd = l_b7_fwd.lerp(f1_l_fwd, u_reset).normalized()
            l_palm = l_b7_palm.lerp(f1_l_palm, u_reset).normalized()
            l_pole = l_b7_pole.lerp(f1_l_pole, u_reset).normalized()
            # Subtle proud left-shoulder lift/pop synced to each brush sweep!
            l_clav_elev = _lerp(-8.0, -10.0 - 5.5 * (b1_pop + b2_pop), act)
            _pose_clavicle_arm_to_world_target(
                rig, "left",
                grip_target_w=(l_pos.x, l_pos.y, l_pos.z),
                hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
                hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
                pole_w=(l_pole.x, l_pole.y, l_pole.z),
                clav_ua_hint_deg=(l_clav_elev, +24.0, -4.0),
                prev_quats=prev_quats,
                palm_offset_m=0.011,
                frame=f,
            )
            _apply_tactical_fingers(
                rig, "left", "relaxed",
                curl=_lerp(0.38, 0.46, u_reset),
                splay=_lerp(0.06, 0.0, u_reset),
                thumb_curl=_lerp(0.42, 0.58, u_reset),
                frame=f,
            )

            # Direct eye gaze & comedic expression!
            # Eye saccade snaps to `-Y` camera 5 frames ahead (`1952..1960`) and holds dead-center lens lock!
            eye_yaw_b7 = _lerp(+3.5, +17.5, u_eye_cam) - 6.0 * u_head_cam
            eye_pitch_b7 = 12.5 * u_eye_down + 2.2 * u_eye_cam - 0.35 * (nod_1 + nod_2)
            eye_yaw = _lerp(+3.0, eye_yaw_b7, act)
            eye_pitch = _lerp(0.5, eye_pitch_b7, act)

            # Base brow lift: stunned disbelief during look-down (`+0.55`), then switches to cocky 1-brow arch!
            brow_base_b7 = 0.56 * u_look_down * (1.0 - u_brow_cocky) + 0.08 * u_brow_cocky
            brow_lift = _lerp(-0.20, brow_base_b7, act)
            jaw_deg = _lerp(1.0, 0.8 + 3.0 * u_exhale + 0.5 * u_smirk, act)
            smile_base = _lerp(0.0, 0.36 * u_smirk, act)

            # Subtle confident blink right as he looks from bullet to camera (`f=1953..1958`)!
            cam_blink = 0.0
            if 1953.0 <= ff <= 1958.0:
                cam_blink = math.sin(math.pi * C.clamp((ff - 1953.0) / 5.0, 0.0, 1.0)) * 0.85

            mc.apply_facial_acting(
                rig, t=t_s, frame=f,
                jaw_open_deg=jaw_deg, brow_lift=brow_lift, smile=smile_base,
                blink_period=3.10, blink_phase=1.45,
                eye_yaw_deg=eye_yaw, eye_pitch_deg=eye_pitch,
                lip_narrow=0.14 * u_exhale,
            )
            # Layer unmistakable cocky one-eyebrow raise + asymmetric smug half-grin!
            _apply_cocky_smirk_and_brow(
                rig, frame=f,
                brow_asym=u_brow_cocky,
                smirk_amt=u_smirk,
                base_brow_lift=brow_lift,
            )
            _apply_custom_eyelids(
                rig, t_s=t_s, frame=f, eye_pitch_deg=eye_pitch,
                squint_amt=0.0, wide_amt=0.32 * u_exhale, forced_blink=cam_blink,
                blink_period=3.10, blink_phase=1.45,
                smirk_squint=0.45 * u_smirk,
            )


# ── Public Factory Entrypoint ──
def build_characters(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build, warm-grade, equip, animate, and stage-visibility-gate BOTH brand-new V16 4K MPFB2 heroes:
      1. `Ballistic_Marksman` at `C.SHOOTER_POS = (-1.65, 0.00, 0.00)`, `yaw_deg = +90.0` (faces `+X`)
      2. `Hero_Bodyguard`     at `C.OPERATOR_POS = (1.35, 0.00, 0.00)`, `yaw_deg = -90.0` (faces `-X`)

    Both characters & ALL accessories are cleanly hidden via `CONSTANT` `hide_render`/`hide_viewport`
    during Stage 2 Cutaway (`f=811..1860`) for zero stray shadows and fast Native-4K rendering.
    """
    hide_start = int(C.EV["cutaway_enter"])   # 811
    show_return = int(C.EV["finale_cut"])     # 1861

    # ── 1. Hero #2 — Modern Ballistics Test Marksman (`yaw = +90°` -> faces `+X`) ──
    s_res = mc.create_realistic_scientist(
        name="Ballistic_Marksman",
        floor_z=C.RANGE_FLOOR_Z,
        start_xy=(C.SHOOTER_POS[0], C.SHOOTER_POS[1]),
        yaw_deg=C.SHOOTER_YAW_DEG,
        cfg=_marksman_cfg(),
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
        iris_major=(0.16, 0.11, 0.07),
        iris_minor=(0.07, 0.045, 0.025),
        iris_s4=(0.028, 0.018, 0.010),
        shirt_rgb_a=(0.044, 0.048, 0.055),
        shirt_rgb_b=(0.026, 0.029, 0.034),
        pants_rgb_a=(0.028, 0.031, 0.036),
        pants_rgb_b=(0.016, 0.018, 0.022),
        shoe_rgb_a=(0.022, 0.022, 0.024),
        shoe_rgb_b=(0.012, 0.012, 0.014),
        grade_shirt=False,  # Graded below with custom two-tone dark-graphite + warm-burnt-rust yoke!
    )
    _grade_marksman_two_tone_jacket(
        s_eq.get("Shirt"),
        body_rgb_a=(0.044, 0.048, 0.055),
        body_rgb_b=(0.026, 0.029, 0.034),
        rust_rgb_a=(0.28, 0.10, 0.06),
        rust_rgb_b=(0.18, 0.062, 0.036),
    )
    _make_body_materials_unique(s_body)
    _apply_warm_skin_grade(s_body, gamma=1.24, saturation=1.18, value=0.75)
    _apply_underclothes_shrink(s_body, torso_strength=0.0135, limb_strength=0.0110)

    s_accessories = _build_wrist_cuffs(
        s_rig, col, prefix="Marksman_Range",
        rgb_a=(0.042, 0.046, 0.052), rgb_b=(0.024, 0.027, 0.032),
    )
    s_accessories.extend(
        _apply_sleek_leather_gloves(
            s_rig, s_body, col, prefix="Marksman",
            glove_rgb_a=(0.024, 0.025, 0.028), glove_rgb_b=(0.014, 0.015, 0.017),
            trim_rgb_a=(0.034, 0.036, 0.040), trim_rgb_b=(0.018, 0.020, 0.023),
            sleek_leather=False,
        )
    )
    s_accessories.extend(_build_marksman_range_gear(s_rig, s_body, s_eq, mats, col))
    _animate_marksman(s_rig, base_z=s_base_z, total_frames=total_frames)

    s_all_objs = [s_rig, s_body] + [o for o in s_eq.values() if o is not None] + s_accessories
    _animate_stage1_visibility(s_all_objs, hide_start=hide_start, show_return=show_return)

    # ── 2. Hero #1 — Elite Secret-Service / John-Wick Style Bodyguard (`yaw = -90°` -> faces `-X`) ──
    o_res = mc.create_realistic_scientist(
        name="Hero_Bodyguard",
        floor_z=C.RANGE_FLOOR_Z,
        start_xy=(C.OPERATOR_POS[0], C.OPERATOR_POS[1]),
        yaw_deg=C.OPERATOR_YAW_DEG,
        cfg=_bodyguard_cfg(),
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

    _sculpt_bodyguard_face(o_rig, o_body, o_eq)

    # Crisp midnight-navy / deep slate-blue shirt `(0.045, 0.085, 0.145)` pops sharply against jet-black vest!
    _polish_actor_eyes_hair_wardrobe(
        o_eq,
        iris_major=(0.24, 0.18, 0.10),
        iris_minor=(0.10, 0.075, 0.042),
        iris_s4=(0.038, 0.028, 0.015),
        shirt_rgb_a=(0.045, 0.085, 0.145),
        shirt_rgb_b=(0.028, 0.055, 0.098),
        pants_rgb_a=(0.032, 0.036, 0.044),
        pants_rgb_b=(0.019, 0.022, 0.028),
        shoe_rgb_a=(0.016, 0.017, 0.020),
        shoe_rgb_b=(0.008, 0.009, 0.011),
        shirt_rough_range=(0.72, 0.84),
        pants_rough_range=(0.74, 0.86),
        shoe_rough_range=(0.26, 0.40),
        shirt_sheen=0.22,
        pants_sheen=0.14,
        garment_spec_ior=0.20,
    )
    _make_body_materials_unique(o_body)
    _apply_warm_skin_grade(o_body, gamma=1.18, saturation=1.18, value=0.82)

    # ZERO vest clipping: `-0.024 m` body torso / `-0.011 m` arms + `-0.018 m` shirt torso BEFORE ARMATURE!
    _apply_underclothes_shrink(o_body, torso_strength=0.024, limb_strength=0.0110)
    _apply_shirt_under_vest_shrink(o_eq.get("Shirt"), strength=0.018)

    # Blender 5.3 Safety: disable `use_connect` strictly in EDIT mode (`edit_bones`)!
    _unlock_bones_edit_mode(o_rig, ("spine03",))

    o_accessories = _build_wrist_cuffs(
        o_rig, col, prefix="Bodyguard_Navy",
        rgb_a=(0.042, 0.080, 0.138), rgb_b=(0.026, 0.052, 0.092),
    )
    o_accessories.extend(
        _apply_sleek_leather_gloves(
            o_rig, o_body, col, prefix="Bodyguard",
            glove_rgb_a=(0.018, 0.019, 0.022), glove_rgb_b=(0.009, 0.010, 0.012),
            trim_rgb_a=(0.026, 0.028, 0.033), trim_rgb_b=(0.014, 0.015, 0.018),
            sleek_leather=True,
        )
    )
    o_accessories.append(_build_bodyguard_swept_hair(o_rig, o_body, o_eq, col))
    o_accessories.extend(_build_bodyguard_facial_microdetails(o_rig, o_body, o_eq, col))
    o_accessories.extend(_build_bodyguard_secret_service_accessories(o_rig, o_body, o_eq, col))
    _animate_bodyguard(o_rig, base_z=o_base_z, total_frames=total_frames)

    o_all_objs = [o_rig, o_body] + [o for o in o_eq.values() if o is not None] + o_accessories
    _animate_stage1_visibility(o_all_objs, hide_start=hide_start, show_return=show_return)

    operator_bundle = {
        "rig": o_rig,
        "body": o_body,
        "equipped": o_eq,
        "accessories": o_accessories,
        "all_objects": o_all_objs,
        "height": float(o_res.get("height", 1.79)),
        "base_z": o_base_z,
    }
    shooter_bundle = {
        "rig": s_rig,
        "body": s_body,
        "equipped": s_eq,
        "accessories": s_accessories,
        "all_objects": s_all_objs,
        "height": float(s_res.get("height", 1.79)),
        "base_z": s_base_z,
    }

    return {
        "operator": operator_bundle,
        "officer": operator_bundle,
        "bodyguard": operator_bundle,
        "shooter": shooter_bundle,
        "marksman": shooter_bundle,
        "operator_rig": o_rig,
        "officer_rig": o_rig,
        "shooter_rig": s_rig,
        "operator_body": o_body,
        "officer_body": o_body,
        "shooter_body": s_body,
        "all_objects": o_all_objs + s_all_objs,
    }
