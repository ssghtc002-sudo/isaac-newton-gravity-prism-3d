"""
layers_and_physics_asset.py — V16 Hero 6-Layer Ballistic Jacket Cutaway, 256-Spline 3D Kevlar
Stress-Wave Net, SWAT MOLLE Vest & 6 Razor-Sharp 3D Obsidian Layer Plaques (v2.0) for
`how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(60 fps, 2100 frames, 35.0 s, 9:16 Portrait, Direct Native 4K).

Exports:
  - `build_armor_and_physics(col, mats, total_frames=C.TOTAL_FRAMES) -> dict[str, Any]`

Builds both non-overlapping spatial armor stages (`30.0 m` separation, ZERO light bleed):
  1. Stage 1 & 7 (`STAGE1_ORIGIN = (0.00, 0.00, 0.00)`, Beats 1, 2, 3 & 7):
     - Multi-part jet-black 6-layer SWAT MOLLE Plate Carrier (`Officer_Vest_Root`) anchored cleanly
       to `(C.OPERATOR_POS[0] + C.operator_recoil_m_at(f), 0.0, 1.35)` (`yaw = -90 deg`, ZERO torso
       clipping!): contoured front & rear panels, perimeter seam binding, padded `3D Spacer Mesh`
       collar & armhole comfort rims, 4 front + 3 rear MOLLE webbing rows + bar-tacks, closed
       cummerbund + side-plate trauma pockets, broad shoulder pads, subtle `"SWAT"` chest patch.
     - Multi-layer `f=600` (`EV["vest_hit_9mm"]`) chest bullet dent/crater (`cordura_1000d` torn
       lips + `ripstop_sleeve` tabs + strained golden `kevlar_gold` peeking cleanly inside — ZERO
       penetration!) + 3 soft rising translucent smoke wisps (`f=600..810` and `f=1861..2045`).
     - Cleanly hidden during Stage 2 (`f=811..1860`) via `CONSTANT` keyframes.
  2. Stage 2 (`STAGE2_ORIGIN = (30.00, 0.00, 1.35)`, Beats 4, 5, 6 `f=811..1860`):
     - CONTINUOUS STEP-BY-STEP 6-LAYER JACKET SIDE CUTAWAY mounted in a sleek anodized cutaway
       display frame (`0.22 m` wide in `Y`, `0.26 m` tall in `Z`, with the `-Y` front-facing
       cross-section plane at `Y = 0.000` 100% open & beveled toward the camera!):
         * Layer 1 (`X = 30.000`, `cordura_1000d`): Subdivided jet-black 1000D Cordura sheet +
           6 jagged tear petals + 16 frayed black threads driven by Shape Key `"CorduraTear"`
           (`C.stage2_layer1_tear_at(f)`).
         * Layer 2 (`X = 30.022`, `ripstop_sleeve`): Glossy waterproof Ripstop TPU membrane with
           Shape Key `"TpuPierce"` (`C.stage2_layer2_pierce_at(f)`).
         * Layer 3 (`X = 30.044`, `kevlar_gold` + `kevlar_laminate_edge` + `kevlar_stress_wave`):
           HERO 30-ply laminated golden cutaway frame + **`256` true 3D woven golden warp/weft
           splines** (`4 plies x (32 warp + 32 weft)`) with `StressWave_TexCoord.object` bound via
           `explainer_materials.bind_stress_wave_origin` to an impact-center Empty at
           `(30.044, 0.0, 1.35)`, stretching into a spiderweb catching cone via `"KevlarCone"`
           (`C.stage2_kevlar_cone_m_at(f)` `0.0 -> 0.056 m`).
         * Layer 4 (`X = 30.106`, `uhmwpe_backer` + `uhmwpe_laminate_edge`): Pearlescent white
           cross-plied `10 mm` UHMWPE backer plate with `"BackerBulge"` (`C.stage2_backer_bulge_m_at(f)`
           `0.0 -> 0.018 m`), visibly arresting the flattened bullet dead with ZERO penetration!
         * Layer 5 (`X = 30.128`, `trauma_foam`): Perforated closed-cell `10 mm` EVA Anti-Trauma
           Foam with physical vent cutouts & `"FoamCushion"` (`C.stage2_foam_compress_at(f)`).
         * Layer 6 (`X = 30.148`, `spacer_mesh_3d`): Breathable `7 mm` 3D Hex Spacer Mesh liner
           with true 3D honeycomb ribs & `"MeshDisperse"` (`C.stage2_mesh_disperse_at(f)`).
     - ALL 6 RAZOR-SHARP 3D OBSIDIAN LAYER LABELS (`C.LABELS` / `C.LAYER_PLAQUES`, `f=811..1860`,
       ZERO OVERLAP!): chamfered obsidian backing plate (`visible_shadow = False`), glowing gold
       active border rim, bold extruded `DejaVuSans-Bold.ttf` 3D text rotated `(+90 deg, 0, 0)`
       facing `-Y` (`|N.y| = 1.0`), and `0.9 mm` brushed-gold 3D leader pin + `2.2 mm` anchor dot
       connecting cleanly to each layer's top or bottom edge — strictly hidden outside each plaque's
       active window and strictly plaque-free on Beats 1, 2, 3, and 7!
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _EPISODE_DIR.parent.parent
for _p in (str(_SCRIPT_DIR), str(_REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import explainer_contract as C  # noqa: E402

try:
    import explainer_materials  # type: ignore[import-not-found]
except Exception:  # noqa: BLE001
    explainer_materials = None  # type: ignore[assignment]


# ─────────────────────────────────────────────────────────────────────────────
# 0. Font, Material, Blender 5.3 Slotted-Action & Pure-bmesh Utilities
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_bold_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf cleanly with multi-path fallback."""
    candidates = (
        _EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _REPO_ROOT / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for fp in candidates:
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:  # noqa: BLE001
                pass
    return None


def _get_mat(
    mats: dict[str, Any],
    keys: str | tuple[str, ...],
    fallback_name: str,
    rgba: tuple[float, float, float, float] = (0.5, 0.5, 0.5, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    subsurface: float = 0.0,
) -> bpy.types.Material:
    """Fetch material from shared `mats` dict (with safe procedural fallback if optional key absent)."""
    key_list = (keys,) if isinstance(keys, str) else keys
    for k in key_list:
        m = mats.get(k)
        if m is not None and isinstance(m, bpy.types.Material):
            return m

    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _resolve_layer_mat(
    mats: dict[str, Any],
    keys: str | tuple[str, ...],
    fallback_mat: bpy.types.Material,
) -> bpy.types.Material:
    """Safely look up an optional armor shader from `mats`, falling back cleanly."""
    key_list = (keys,) if isinstance(keys, str) else keys
    for k in key_list:
        m = mats.get(k)
        if m is not None and isinstance(m, bpy.types.Material):
            return m
    return fallback_mat


def _build_impact_smoke_material() -> bpy.types.Material:
    """Translucent shadow-bypassing soft pale impact smoke wisp shader for Stage 1 & 7 chest hit."""
    name = "Explainer_Mat_ImpactSmokeWisp"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.56, 0.58, 0.62, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.26

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.48
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    fade = nt.nodes.new("ShaderNodeMath")
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 0.28
    nt.links.new(inv.outputs["Value"], fade.inputs[0])

    mix_wisp = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fade.outputs["Value"], mix_wisp.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_wisp.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_wisp.inputs[2])

    # Shadow bypass so smoke wisps never darken Operator's face or vest!
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_wisp.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_fallback_stress_wave_material() -> bpy.types.Material:
    """
    Fallback local-space `TexCoord.Object` (`StressWave_TexCoord`) radial golden-cyan tension wave
    over rich golden Kevlar fibers (used only if `mats["kevlar_stress_wave"]` is absent).
    """
    name = "Explainer_Fallback_KevlarStressWave"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.56, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "StressWave_TexCoord"
    tc.label = "StressWave TexCoord (Object)"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Radial distance in YZ weave plane: sqrt(y^2 + z^2)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.inputs["X"].default_value = 0.0
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Z"])

    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(comb.outputs["Vector"], vlen.inputs[0])

    wave_rad = nt.nodes.new("ShaderNodeValue")
    wave_rad.name = "StressWave_RadiusM"
    wave_rad.label = "StressWave Radius (m)"
    wave_rad.outputs[0].default_value = 0.0

    # Distance from expanding tension wave front: |r - R_wave|
    diff = nt.nodes.new("ShaderNodeMath")
    diff.operation = "SUBTRACT"
    nt.links.new(vlen.outputs["Value"], diff.inputs[0])
    nt.links.new(wave_rad.outputs[0], diff.inputs[1])

    abs_d = nt.nodes.new("ShaderNodeMath")
    abs_d.operation = "ABSOLUTE"
    nt.links.new(diff.outputs["Value"], abs_d.inputs[0])

    ring_mr = nt.nodes.new("ShaderNodeMapRange")
    ring_mr.clamp = True
    ring_mr.interpolation_type = "SMOOTHSTEP"
    ring_mr.inputs["From Min"].default_value = 0.0
    ring_mr.inputs["From Max"].default_value = 0.020
    ring_mr.inputs["To Min"].default_value = 1.0
    ring_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_d.outputs["Value"], ring_mr.inputs["Value"])

    inside_mr = nt.nodes.new("ShaderNodeMapRange")
    inside_mr.clamp = True
    inside_mr.interpolation_type = "SMOOTHSTEP"
    inside_mr.inputs["From Min"].default_value = -0.012
    inside_mr.inputs["From Max"].default_value = 0.008
    inside_mr.inputs["To Min"].default_value = 0.38
    inside_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(diff.outputs["Value"], inside_mr.inputs["Value"])

    gate_mr = nt.nodes.new("ShaderNodeMapRange")
    gate_mr.clamp = True
    gate_mr.inputs["From Min"].default_value = 0.0005
    gate_mr.inputs["From Max"].default_value = 0.008
    gate_mr.inputs["To Min"].default_value = 0.0
    gate_mr.inputs["To Max"].default_value = 1.0
    nt.links.new(wave_rad.outputs[0], gate_mr.inputs["Value"])

    add_g = nt.nodes.new("ShaderNodeMath")
    add_g.operation = "ADD"
    nt.links.new(ring_mr.outputs["Result"], add_g.inputs[0])
    nt.links.new(inside_mr.outputs["Result"], add_g.inputs[1])

    mul_gate = nt.nodes.new("ShaderNodeMath")
    mul_gate.operation = "MULTIPLY"
    nt.links.new(add_g.outputs["Value"], mul_gate.inputs[0])
    nt.links.new(gate_mr.outputs["Result"], mul_gate.inputs[1])

    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 5.2
    nt.links.new(mul_gate.outputs["Value"], mul_em.inputs[0])

    # Blender 5.3 safe RGBA Mix: inputs[6], inputs[7] -> outputs[2]
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(ring_mr.outputs["Result"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (1.0, 0.72, 0.16, 1.0)
    mix_col.inputs[7].default_value = (0.48, 0.94, 1.0, 1.0)

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_local_accent_mats(mats: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build secondary accent shaders (stencil ink, singed entry, copper/lead, anodized frame, smoke)."""
    accent: dict[str, bpy.types.Material] = {}
    accent["stencil_ink"] = _get_mat(
        mats,
        ("tactical_stencil", "stencil_ink", "caliper_white"),
        "Explainer_Mat_TacticalStencil",
        rgba=(0.94, 0.95, 0.97, 1.0),
        metallic=0.0,
        roughness=0.78,
        emission_color=(0.96, 0.97, 0.98, 1.0),
        emission_strength=0.28,
    )
    accent["charred_entry"] = _get_mat(
        mats,
        ("charred_cordura", "gunpowder_scorch"),
        "Explainer_Mat_CharredEntry",
        rgba=(0.014, 0.013, 0.015, 1.0),
        metallic=0.04,
        roughness=0.92,
    )
    accent["copper_slug"] = _get_mat(
        mats,
        ("copper_jacket", "bullet_copper", "brass_casing"),
        "Explainer_Mat_CopperSlug",
        rgba=(0.82, 0.40, 0.18, 1.0),
        metallic=0.98,
        roughness=0.20,
        coat=0.10,
    )
    accent["lead_core"] = _get_mat(
        mats,
        ("lead_core", "bullet_lead"),
        "Explainer_Mat_LeadCore",
        rgba=(0.24, 0.25, 0.27, 1.0),
        metallic=0.88,
        roughness=0.44,
    )
    accent["anodized_frame"] = _get_mat(
        mats,
        ("anodized_frame", "glock_ndlc_steel", "anodized_black"),
        "Explainer_Mat_AnodizedCutawayFrame",
        rgba=(0.032, 0.038, 0.046, 1.0),
        metallic=0.88,
        roughness=0.28,
        coat=0.16,
    )
    accent["impact_smoke"] = _build_impact_smoke_material()
    return accent


def _set_fcurve_interpolation(
    id_block: Any,
    interp: str = "CONSTANT",
    data_path_substrs: tuple[str, ...] | None = None,
) -> None:
    """Apply interpolation cleanly across Blender 4.x & 5.3 Slotted Actions via `C.iter_action_fcurves`."""
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in C.iter_action_fcurves(ad.action):
        if data_path_substrs is not None:
            if not any(sub in fc.data_path for sub in data_path_substrs):
                continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _set_visibility_windows(
    obj: bpy.types.Object,
    windows: list[tuple[int, int]],
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """
    Show `obj` ONLY inside the inclusive disjoint intervals in `windows` via exact CONSTANT keyframes.
    Guarantees zero bleed outside active stage/shot ranges!
    """
    clean_wins = sorted(
        (max(1, int(s)), min(int(total_frames), int(e)))
        for s, e in windows
        if int(s) <= int(e)
    )
    if not clean_wins:
        for dp in ("hide_viewport", "hide_render"):
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=1)
        _set_fcurve_interpolation(obj, "CONSTANT", ("hide_viewport", "hide_render"))
        return

    for dp in ("hide_viewport", "hide_render"):
        first_s = clean_wins[0][0]
        if first_s > 1:
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=1)
            obj.keyframe_insert(data_path=dp, frame=first_s - 1)
        for idx, (s, e) in enumerate(clean_wins):
            setattr(obj, dp, False)
            obj.keyframe_insert(data_path=dp, frame=s)
            obj.keyframe_insert(data_path=dp, frame=e)
            if e < total_frames:
                next_s = clean_wins[idx + 1][0] if idx + 1 < len(clean_wins) else total_frames + 1
                if e + 1 < next_s:
                    setattr(obj, dp, True)
                    obj.keyframe_insert(data_path=dp, frame=e + 1)
                    if next_s <= total_frames:
                        obj.keyframe_insert(data_path=dp, frame=next_s - 1)
                    else:
                        obj.keyframe_insert(data_path=dp, frame=total_frames)
    _set_fcurve_interpolation(obj, "CONSTANT", ("hide_viewport", "hide_render"))


def _set_visibility_window(
    obj: bpy.types.Object,
    vis_start: int,
    vis_end: int,
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """Show `obj` ONLY inside inclusive `[vis_start, vis_end]` via exact CONSTANT keyframes."""
    _set_visibility_windows(obj, [(vis_start, vis_end)], total_frames=total_frames)


def _create_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = 0.04
    emp.location = location
    emp.rotation_euler = rotation
    col.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def _finalize_bmesh(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list[bpy.types.Material],
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
    shadow: bool = True,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    """
    Finalize a `bmesh` into a Blender 5.3 mesh object.
    STRICT BLENDER 5.3 RULE: Always append ALL materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)`!
    """
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces:
            f.smooth = True

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = bool(shadow)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_beveled_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segs: int = 2,
    mat_idx: int = 0,
    smooth: bool = False,
    rot_z: float = 0.0,
) -> list[bmesh.types.BMFace]:
    """Append a centered, beveled box into `bm` and return its created faces."""
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    mat_xf = Matrix.Translation(Vector(center))
    if abs(rot_z) > 1e-6:
        mat_xf = mat_xf @ Matrix.Rotation(float(rot_z), 4, "Z")
    mat_xf = mat_xf @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_xf)
    verts = res["verts"]
    vset = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    if bevel > 0.0 and edges:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=float(bevel),
            segments=int(segs),
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        faces = list(set(faces) | set(bev.get("faces", [])))
    valid_faces = [f for f in faces if f.is_valid]
    for f in valid_faces:
        f.material_index = int(mat_idx)
        f.smooth = bool(smooth)
    return valid_faces


def _add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radii: float | tuple[float, float] | list[float] | list[tuple[float, float]],
    sides: int = 6,
    mat_idx: int = 0,
    cap_ends: bool = True,
    smooth: bool = True,
    up_hint: Vector | None = None,
) -> list[bmesh.types.BMVert]:
    """
    Sweep a parallel-transport cylindrical/elliptical tube along `pts` inside `bm`.
    Zero gimbal-lock twists, safe tuple radii handling, ultra-fast bmesh batching for 256+ Kevlar splines!
    """
    n = len(pts)
    if n < 2:
        return []

    tangents: list[Vector] = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((1.0, 0.0, 0.0))
        else:
            t.normalize()
        tangents.append(t)

    ref = up_hint.normalized() if up_hint is not None else Vector((0.0, 0.0, 1.0))
    if abs(tangents[0].dot(ref)) > 0.94:
        ref = Vector((1.0, 0.0, 0.0))
    binorm = tangents[0].cross(ref).normalized()
    norm = binorm.cross(tangents[0]).normalized()

    rings: list[list[bmesh.types.BMVert]] = []
    all_verts: list[bmesh.types.BMVert] = []

    is_const_ellip = (
        isinstance(radii, tuple)
        and len(radii) == 2
        and isinstance(radii[0], (int, float))
        and isinstance(radii[1], (int, float))
    )

    for i in range(n):
        if i > 0:
            t_prev = tangents[i - 1]
            t_curr = tangents[i]
            axis = t_prev.cross(t_curr)
            if axis.length > 1e-7:
                ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_curr))))
                q_mat = Matrix.Rotation(ang, 3, axis.normalized())
                norm = (q_mat @ norm).normalized()
                binorm = t_curr.cross(norm).normalized()
                norm = binorm.cross(t_curr).normalized()

        if isinstance(radii, (int, float)):
            rx = ry = float(radii)
        elif is_const_ellip:
            rx, ry = float(radii[0]), float(radii[1])  # type: ignore[index]
        else:
            rv = radii[min(i, len(radii) - 1)]  # type: ignore[index]
            if isinstance(rv, (tuple, list)):
                rx, ry = float(rv[0]), float(rv[1])
            else:
                rx = ry = float(rv)

        ring: list[bmesh.types.BMVert] = []
        p = pts[i]
        for s in range(sides):
            ang = math.tau * s / float(sides)
            off = norm * (math.cos(ang) * rx) + binorm * (math.sin(ang) * ry)
            v = bm.verts.new(p + off)
            ring.append(v)
            all_verts.append(v)
        rings.append(ring)

    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(sides):
            s_next = (s + 1) % sides
            try:
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = int(mat_idx)
                f.smooth = bool(smooth)
            except ValueError:
                pass

    if cap_ends and sides >= 3:
        for cap_ring, rev in ((rings[0], True), (rings[-1], False)):
            verts_cap = list(reversed(cap_ring)) if rev else cap_ring
            try:
                fc = bm.faces.new(verts_cap)
                fc.material_index = int(mat_idx)
                fc.smooth = False
            except ValueError:
                pass

    return all_verts


def _add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos: tuple[float, float, float],
    axis: str = "Y",
    radius: float = 0.0038,
    height: float = 0.0034,
    mat_idx: int = 0,
) -> None:
    """Append a crisp chamfered hexagonal socket-head bolt at `pos` aligned along `axis`."""
    mat = Matrix.Translation(Vector(pos))
    if axis == "X":
        mat = mat @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Y":
        mat = mat @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=6,
        radius1=radius,
        radius2=radius * 0.92,
        depth=height,
        matrix=mat,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _add_subdivided_slab(
    bm: bmesh.types.BMesh,
    x_front: float,
    x_back: float,
    ys: list[float],
    zs: list[float],
    face_mat_idx: int = 0,
    edge_mat_idx: int = 0,
    cell_active: Callable[[float, float], bool] | None = None,
    smooth_faces: bool = True,
    smooth_edges: bool = False,
) -> list[bmesh.types.BMVert]:
    """Build a watertight subdivided slab spanning `[x_front, x_back]` over `ys x zs` with optional cutouts."""
    ny = len(ys) - 1
    nz = len(zs) - 1
    if ny <= 0 or nz <= 0:
        return []

    active: list[list[bool]] = []
    for j in range(nz):
        zm = 0.5 * (zs[j] + zs[j + 1])
        row: list[bool] = []
        for i in range(ny):
            ym = 0.5 * (ys[i] + ys[i + 1])
            row.append(True if cell_active is None else bool(cell_active(ym, zm)))
        active.append(row)

    v_front: dict[tuple[int, int], bmesh.types.BMVert] = {}
    v_back: dict[tuple[int, int], bmesh.types.BMVert] = {}
    created_verts: list[bmesh.types.BMVert] = []

    def _get_pair(j_idx: int, i_idx: int) -> tuple[bmesh.types.BMVert, bmesh.types.BMVert]:
        key = (j_idx, i_idx)
        if key not in v_front:
            vf = bm.verts.new((x_front, ys[i_idx], zs[j_idx]))
            vb = bm.verts.new((x_back, ys[i_idx], zs[j_idx]))
            v_front[key] = vf
            v_back[key] = vb
            created_verts.extend((vf, vb))
        return v_front[key], v_back[key]

    def _safe_face(verts: tuple[bmesh.types.BMVert, ...], mat_i: int, sm: bool) -> None:
        try:
            f = bm.faces.new(verts)
            f.material_index = int(mat_i)
            f.smooth = bool(sm)
        except ValueError:
            pass

    for j in range(nz):
        for i in range(ny):
            if not active[j][i]:
                continue
            f00, b00 = _get_pair(j, i)
            f01, b01 = _get_pair(j, i + 1)
            f11, b11 = _get_pair(j + 1, i + 1)
            f10, b10 = _get_pair(j + 1, i)

            # Front (-X) & Back (+X) faces
            _safe_face((f00, f10, f11, f01), face_mat_idx, smooth_faces)
            _safe_face((b00, b01, b11, b10), face_mat_idx, smooth_faces)

            # Perimeter / Cutaway / Perforation side walls
            if i == 0 or not active[j][i - 1]:
                _safe_face((f00, b00, b10, f10), edge_mat_idx, smooth_edges)
            if i + 1 == ny or not active[j][i + 1]:
                _safe_face((f01, f11, b11, b01), edge_mat_idx, smooth_edges)
            if j == 0 or not active[j - 1][i]:
                _safe_face((f00, f01, b01, b00), edge_mat_idx, smooth_edges)
            if j + 1 == nz or not active[j + 1][i]:
                _safe_face((f10, b10, b11, f11), edge_mat_idx, smooth_edges)

    return created_verts


def _keyframe_shapekey(
    sk: bpy.types.ShapeKey,
    frames: list[int],
    eval_fn: Callable[[int], float],
) -> None:
    """Keyframe a ShapeKey cleanly across `frames` using `eval_fn(f)`."""
    for f in frames:
        sk.value = float(eval_fn(f))
        sk.keyframe_insert(data_path="value", frame=int(f))


# ─────────────────────────────────────────────────────────────────────────────
# 1. Stage 1 & 7 (`X = 0.0 m`) — SWAT Operator Jet-Black 6-Layer MOLLE Vest
# ─────────────────────────────────────────────────────────────────────────────

def _add_contoured_carrier_panel(
    bm: bmesh.types.BMesh,
    y_outer: float,
    y_inner: float,
    width_x: float,
    height_z: float,
    curve_depth: float,
    facing_sign: float,
    mat_idx: int = 0,
    top_width_x: float | None = None,
    z_center: float = 0.0,
    neck_scoop_z: float = 0.0,
) -> None:
    """Build a contoured, ergonomic beveled ballistic vest front or rear panel wrapping around a torso."""
    hx = width_x * 0.5
    top_hx = (top_width_x * 0.5) if top_width_x is not None else (hx * 0.8333)
    hz = height_z * 0.5
    nx = 10
    nz = 10

    def _half_width_at_z(tz: float) -> float:
        if tz > 0.64:
            t_top = C.smoothstep((tz - 0.64) / 0.36)
            return hx + (top_hx - hx) * t_top
        return hx

    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []

    for j in range(nz + 1):
        tz = j / float(nz)
        z_base = z_center - hz + tz * height_z
        hw = _half_width_at_z(tz)
        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        for i in range(nx + 1):
            tx = (i / float(nx)) * 2.0 - 1.0
            x = tx * hw
            z = z_base
            if neck_scoop_z > 0.0 and tz > 0.78 and abs(x) < 0.056:
                u_n = 1.0 - (abs(x) / 0.056) ** 2
                u_z = C.smoothstep((tz - 0.78) / 0.22)
                z -= neck_scoop_z * u_n * u_z
            tx_curve = x / max(1e-4, hx)
            bend = -facing_sign * curve_depth * (tx_curve * tx_curve)
            row_o.append(bm.verts.new((x, y_outer + bend, z)))
            row_i.append(bm.verts.new((x, y_inner + bend, z)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    created_faces: list[bmesh.types.BMFace] = []
    surface_faces: list[bmesh.types.BMFace] = []
    for j in range(nz):
        for i in range(nx):
            f_o = bm.faces.new((outer_grid[j][i], outer_grid[j][i + 1], outer_grid[j + 1][i + 1], outer_grid[j + 1][i]))
            f_i = bm.faces.new((inner_grid[j][i + 1], inner_grid[j][i], inner_grid[j + 1][i], inner_grid[j + 1][i + 1]))
            created_faces.extend([f_o, f_i])
            surface_faces.extend([f_o, f_i])

    for i in range(nx):
        created_faces.append(bm.faces.new((outer_grid[0][i + 1], outer_grid[0][i], inner_grid[0][i], inner_grid[0][i + 1])))
        created_faces.append(bm.faces.new((outer_grid[nz][i], outer_grid[nz][i + 1], inner_grid[nz][i + 1], inner_grid[nz][i])))
    for j in range(nz):
        created_faces.append(bm.faces.new((outer_grid[j][0], outer_grid[j + 1][0], inner_grid[j + 1][0], inner_grid[j][0])))
        created_faces.append(bm.faces.new((outer_grid[j + 1][nx], outer_grid[j][nx], inner_grid[j][nx], inner_grid[j + 1][nx])))

    thick = abs(y_outer - y_inner)
    if thick >= 0.012:
        perim_v: set[bmesh.types.BMVert] = set()
        for i in range(nx + 1):
            perim_v.update((outer_grid[0][i], outer_grid[nz][i], inner_grid[0][i], inner_grid[nz][i]))
        for j in range(nz + 1):
            perim_v.update((outer_grid[j][0], outer_grid[j][nx], inner_grid[j][0], inner_grid[j][nx]))
        perim_edges = [
            e
            for e in bm.edges
            if e.verts[0] in perim_v
            and e.verts[1] in perim_v
            and abs(e.verts[0].co.y - e.verts[1].co.y) < thick * 0.55
        ]
        if perim_edges:
            bev = bmesh.ops.bevel(
                bm,
                geom=perim_edges,
                offset=min(0.0032, thick * 0.22),
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
            created_faces = list(set(created_faces) | set(bev.get("faces", [])))

    surf_set = set(surface_faces)
    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = f in surf_set


def _add_contoured_cummerbund_wrap(
    bm: bmesh.types.BMesh,
    side: float,
    y_front: float,
    y_back: float,
    x_edge_mid: float,
    x_rib_mid: float,
    thickness: float,
    z_bot: float,
    z_top_end: float,
    z_top_axilla: float,
    mat_idx: int = 0,
) -> None:
    """Build a watertight contoured side cummerbund wrap arching cleanly around lateral ribs."""
    ny = 12
    nz = 6
    ht = thickness * 0.5
    outer_grid: list[list[bmesh.types.BMVert]] = []
    inner_grid: list[list[bmesh.types.BMVert]] = []

    for j in range(nz + 1):
        tz = j / float(nz)
        row_o: list[bmesh.types.BMVert] = []
        row_i: list[bmesh.types.BMVert] = []
        for i in range(ny + 1):
            ty = i / float(ny)
            y = y_front + (y_back - y_front) * ty
            arch = math.sin(ty * math.pi) ** 0.72
            x_mid = x_edge_mid + (x_rib_mid - x_edge_mid) * arch
            x_out = side * (x_mid + ht)
            x_in = side * (x_mid - ht)
            z_top = z_top_end + (z_top_axilla - z_top_end) * (math.sin(ty * math.pi) ** 1.4)
            z = z_bot + (z_top - z_bot) * tz
            row_o.append(bm.verts.new((x_out, y, z)))
            row_i.append(bm.verts.new((x_in, y, z)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    created_faces: list[bmesh.types.BMFace] = []
    surface_faces: list[bmesh.types.BMFace] = []
    for j in range(nz):
        for i in range(ny):
            f_o = bm.faces.new((outer_grid[j][i], outer_grid[j][i + 1], outer_grid[j + 1][i + 1], outer_grid[j + 1][i]))
            f_i = bm.faces.new((inner_grid[j][i + 1], inner_grid[j][i], inner_grid[j + 1][i], inner_grid[j + 1][i + 1]))
            created_faces.extend([f_o, f_i])
            surface_faces.extend([f_o, f_i])

    for i in range(ny):
        created_faces.append(bm.faces.new((outer_grid[0][i + 1], outer_grid[0][i], inner_grid[0][i], inner_grid[0][i + 1])))
        created_faces.append(bm.faces.new((outer_grid[nz][i], outer_grid[nz][i + 1], inner_grid[nz][i + 1], inner_grid[nz][i])))
    for j in range(nz):
        created_faces.append(bm.faces.new((outer_grid[j][0], outer_grid[j + 1][0], inner_grid[j + 1][0], inner_grid[j][0])))
        created_faces.append(bm.faces.new((outer_grid[j + 1][ny], outer_grid[j][ny], inner_grid[j][ny], inner_grid[j + 1][ny])))

    surf_set = set(surface_faces)
    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = f in surf_set


def _add_contoured_shoulder_pad(
    bm: bmesh.types.BMesh,
    side: float,
    y_front: float,
    y_back: float,
    z_end_bot: float,
    z_apex_bot: float,
    thickness_z: float,
    x_neck_half: float,
    pad_width: float,
    mat_idx: int = 0,
) -> None:
    """Build a thick contoured tactical shoulder pad arching cleanly above shoulder tops."""
    n_seg = 14
    cham_x = min(0.008, pad_width * 0.14)
    cham_z = min(0.0055, thickness_z * 0.24)
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(n_seg + 1):
        t = i / float(n_seg)
        y = y_front + (y_back - y_front) * t
        arch = math.sin(t * math.pi) ** 0.78
        zb = z_end_bot + (z_apex_bot - z_end_bot) * arch
        zt = zb + thickness_z
        x_in = x_neck_half + 0.012 * math.sin(t * math.pi)
        x_out = x_in + pad_width

        prof_xz = [
            (x_in + cham_x, zb),
            (x_out - cham_x, zb),
            (x_out, zb + cham_z),
            (x_out, zt - cham_z),
            (x_out - cham_x, zt),
            (x_in + cham_x, zt),
            (x_in, zt - cham_z),
            (x_in, zb + cham_z),
        ]
        if side < 0.0:
            prof_xz = [(-px, pz) for px, pz in reversed(prof_xz)]
        rings.append([bm.verts.new((px, y, pz)) for px, pz in prof_xz])

    n_p = len(rings[0])
    created_faces: list[bmesh.types.BMFace] = []
    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(n_p):
            sn = (s + 1) % n_p
            created_faces.append(bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))

    try:
        created_faces.append(bm.faces.new(list(reversed(rings[0]))))
    except ValueError:
        pass
    try:
        created_faces.append(bm.faces.new(rings[-1]))
    except ValueError:
        pass

    for f in created_faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = True


def _add_panel_perimeter_binding(
    bm: bmesh.types.BMesh,
    y_outer: float,
    y_inner: float,
    width_x: float,
    top_width_x: float,
    height_z: float,
    curve_depth: float,
    facing_sign: float,
    neck_scoop_z: float = 0.015,
    radius: float = 0.0044,
    mat_idx: int = 3,
) -> None:
    """Sweep continuous rolled ballistic seam binding piping along a contoured carrier panel perimeter."""
    hx = width_x * 0.5
    top_hx = top_width_x * 0.5
    hz = height_z * 0.5
    y_bind = y_outer + (y_inner - y_outer) * 0.22

    def _hw(tz: float) -> float:
        if tz > 0.64:
            return hx + (top_hx - hx) * C.smoothstep((tz - 0.64) / 0.36)
        return hx

    def _pt(x: float, z: float, tz: float) -> Vector:
        z_adj = z
        if neck_scoop_z > 0.0 and tz > 0.78 and abs(x) < 0.056:
            u_n = 1.0 - (abs(x) / 0.056) ** 2
            u_z = C.smoothstep((tz - 0.78) / 0.22)
            z_adj -= neck_scoop_z * u_n * u_z
        tx_c = x / max(1e-4, hx)
        bend = -facing_sign * curve_depth * (tx_c * tx_c)
        return Vector((x, y_bind + bend, z_adj))

    pts: list[Vector] = []
    for i in range(9):
        t = i / 8.0
        pts.append(_pt(-hx + t * width_x, -hz, 0.0))
    for j in range(1, 11):
        tz = j / 10.0
        pts.append(_pt(+_hw(tz), -hz + tz * height_z, tz))
    for i in range(1, 13):
        t = i / 12.0
        pts.append(_pt(+top_hx - t * top_width_x, +hz, 1.0))
    for j in range(1, 11):
        tz = 1.0 - (j / 10.0)
        pts.append(_pt(-_hw(tz), -hz + tz * height_z, tz))

    _add_tube_along_points(
        bm,
        pts,
        radii=radius,
        sides=6,
        mat_idx=mat_idx,
        cap_ends=False,
        smooth=True,
        up_hint=Vector((0.0, facing_sign, 0.0)),
    )


def _build_stage1_swat_vest(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 1 & 7 SWAT Operator Jet-Black 6-Layer MOLLE Vest (`Officer_Vest_Root`)
    anchored cleanly to `(C.OPERATOR_POS[0] + C.operator_recoil_m_at(f), 0.0, 1.35)`
    (`yaw = -90 deg`, ZERO torso clipping!), with `f=600` multi-layer chest impact crater
    (`cordura_1000d` + `ripstop_sleeve` + golden `kevlar_gold` peeking cleanly inside — NO penetration!)
    + 3 soft rising smoke wisps (`f=600..810` & `f=1861..2045`), cleanly hidden during Stage 2 (`f=811..1860`).
    """
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.016, 0.018, 0.022, 1.0), 0.0, 0.84)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.018, 0.020, 0.024, 1.0), 0.05, 0.42)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_spacer = _resolve_layer_mat(mats, "spacer_mesh_3d", mat_polymer)
    mat_ripstop = _resolve_layer_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), mat_polymer)
    mat_trauma_foam = _resolve_layer_mat(mats, ("trauma_foam", "eva_trauma_foam"), mat_polymer)

    bx = float(C.OPERATOR_POS[0])
    by = float(C.OPERATOR_POS[1])
    bz = float(C.OPERATOR_CHEST_WORLD[2])  # 1.35 m
    vest_root = _create_empty(
        "Officer_Vest_Root",
        col,
        location=(bx, by, bz),
        rotation=(0.0, 0.0, math.radians(C.OPERATOR_YAW_DEG)),
        parent=root,
    )

    bm_vest = bmesh.new()
    # Material slots: 0=cordura_1000d, 1=glock_polymer, 2=spacer_mesh_3d, 3=ripstop_sleeve
    front_curve = 0.024
    rear_curve = 0.024
    panel_w = 0.36
    panel_top_w = 0.30
    panel_h = 0.44
    hx_ref = panel_w * 0.5

    # 1. Contoured Front & Rear Ballistic Carrier Panels (ZERO torso/shirt clipping!)
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=-0.188,
        y_inner=-0.160,
        width_x=panel_w,
        top_width_x=panel_top_w,
        height_z=panel_h,
        curve_depth=front_curve,
        facing_sign=-1.0,
        neck_scoop_z=0.018,
        mat_idx=0,
    )
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=+0.175,
        y_inner=+0.147,
        width_x=panel_w,
        top_width_x=panel_top_w,
        height_z=panel_h,
        curve_depth=rear_curve,
        facing_sign=+1.0,
        neck_scoop_z=0.012,
        mat_idx=0,
    )

    # 2. Heavy Perimeter Seam Binding Piping (`ripstop_sleeve`)
    _add_panel_perimeter_binding(
        bm_vest, -0.188, -0.160, panel_w, panel_top_w, panel_h, front_curve, -1.0, 0.018, 0.0044, mat_idx=3
    )
    _add_panel_perimeter_binding(
        bm_vest, +0.175, +0.147, panel_w, panel_top_w, panel_h, rear_curve, +1.0, 0.012, 0.0044, mat_idx=3
    )

    # 3. Padded 3D Spacer-Mesh Collar & Armhole Comfort Rims (`spacer_mesh_3d`)
    for y_col_mid, c_depth, f_sgn, n_scoop in ((-0.165, front_curve, -1.0, 0.018), (+0.152, rear_curve, +1.0, 0.012)):
        collar_pts: list[Vector] = []
        for ci in range(13):
            tx_c = -1.0 + 2.0 * (ci / 12.0)
            cx_l = tx_c * 0.082
            u_n = max(0.0, 1.0 - (abs(cx_l) / 0.056) ** 2) if abs(cx_l) < 0.056 else 0.0
            cz_l = (+0.220 - n_scoop * u_n) + 0.0042
            tx_ref = cx_l / hx_ref
            cy_l = y_col_mid - f_sgn * c_depth * (tx_ref * tx_ref)
            collar_pts.append(Vector((cx_l, cy_l, cz_l)))
        _add_tube_along_points(
            bm_vest,
            collar_pts,
            radii=[(0.0068, 0.0062)] * len(collar_pts),
            sides=8,
            mat_idx=2,
            cap_ends=True,
            smooth=True,
            up_hint=Vector((0.0, 0.0, 1.0)),
        )

    for side in (-1.0, 1.0):
        for y_arm_mid, c_depth, f_sgn in ((-0.166, front_curve, -1.0), (+0.153, rear_curve, +1.0)):
            arm_pts: list[Vector] = []
            for ai in range(9):
                tz_a = 0.56 + 0.43 * (ai / 8.0)
                z_a = -0.22 + tz_a * panel_h
                hw_a = (
                    hx_ref + ((panel_top_w * 0.5) - hx_ref) * C.smoothstep((tz_a - 0.64) / 0.36)
                    if tz_a > 0.64
                    else hx_ref
                )
                x_a = side * (hw_a - 0.0025)
                tx_ref = x_a / hx_ref
                y_a = y_arm_mid - f_sgn * c_depth * (tx_ref * tx_ref)
                arm_pts.append(Vector((x_a, y_a, z_a)))
            _add_tube_along_points(
                bm_vest,
                arm_pts,
                radii=[(0.0062, 0.0072)] * len(arm_pts),
                sides=8,
                mat_idx=2,
                cap_ends=True,
                smooth=True,
                up_hint=Vector((0.0, 1.0, 0.0)),
            )

    # 4. 4 Horizontal Front MOLLE Webbing Rows + Bar-Tack Stitch Dividers + 3 Rear Rows
    for mz in (-0.168, -0.118, -0.068, -0.018):
        n_cols = 8
        span_x = 0.304
        dx_col = span_x / float(n_cols)
        for c_i in range(n_cols):
            x_c = -span_x * 0.5 + (c_i + 0.5) * dx_col
            tx = x_c / hx_ref
            curve_y = front_curve * (tx * tx)
            slope_rad = math.atan2(2.0 * front_curve * x_c / (hx_ref * hx_ref), 1.0)
            _add_beveled_box(
                bm_vest,
                size=(dx_col - 0.0035, 0.0068, 0.025),
                center=(x_c, -0.1895 + curve_y, mz),
                bevel=0.0012,
                segs=1,
                mat_idx=1,
                smooth=False,
                rot_z=slope_rad,
            )
            if c_i < n_cols - 1:
                x_bt = x_c + dx_col * 0.5
                tx_bt = x_bt / hx_ref
                bt_curve = front_curve * (tx_bt * tx_bt)
                bt_slope = math.atan2(2.0 * front_curve * x_bt / (hx_ref * hx_ref), 1.0)
                _add_beveled_box(
                    bm_vest,
                    size=(0.0044, 0.0086, 0.027),
                    center=(x_bt, -0.1908 + bt_curve, mz),
                    bevel=0.0008,
                    segs=1,
                    mat_idx=1,
                    smooth=False,
                    rot_z=bt_slope,
                )

    for mz in (-0.155, -0.100, -0.045):
        n_cols_r = 6
        span_xr = 0.276
        dx_r = span_xr / float(n_cols_r)
        for c_i in range(n_cols_r):
            x_c = -span_xr * 0.5 + (c_i + 0.5) * dx_r
            tx = x_c / hx_ref
            curve_y = -rear_curve * (tx * tx)
            slope_rad = math.atan2(-2.0 * rear_curve * x_c / (hx_ref * hx_ref), 1.0)
            _add_beveled_box(
                bm_vest,
                size=(dx_r - 0.004, 0.0060, 0.024),
                center=(x_c, +0.1765 + curve_y, mz),
                bevel=0.0010,
                segs=1,
                mat_idx=1,
                smooth=False,
                rot_z=slope_rad,
            )

    # Upper Chest Velcro Loop Panel
    _add_contoured_carrier_panel(
        bm_vest,
        y_outer=-0.1945,
        y_inner=-0.1865,
        width_x=0.205,
        top_width_x=0.195,
        height_z=0.086,
        curve_depth=front_curve * ((0.1025 / hx_ref) ** 2),
        facing_sign=-1.0,
        z_center=+0.108,
        neck_scoop_z=0.0,
        mat_idx=1,
    )

    # 5. Closed Contoured Cummerbund + Side-Plate Trauma Pockets + Quick-Release Buckles + Broad Shoulder Pads
    for side in (-1.0, 1.0):
        _add_contoured_cummerbund_wrap(
            bm_vest, side, -0.166, +0.153, 0.168, 0.216, 0.024, -0.214, +0.068, +0.036, mat_idx=0
        )
        _add_contoured_cummerbund_wrap(
            bm_vest, side, -0.088, +0.072, 0.200, 0.226, 0.011, -0.194, -0.018, -0.018, mat_idx=0
        )
        _add_contoured_cummerbund_wrap(
            bm_vest, side, -0.086, +0.070, 0.204, 0.231, 0.0055, -0.044, -0.014, -0.014, mat_idx=1
        )
        for y_welt, x_welt in ((-0.088, 0.218), (+0.072, 0.218)):
            _add_tube_along_points(
                bm_vest,
                [Vector((side * x_welt, y_welt, -0.194)), Vector((side * x_welt, y_welt, -0.014))],
                radii=0.0036,
                sides=6,
                mat_idx=3,
                cap_ends=True,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
        ax_pts: list[Vector] = []
        for ai in range(11):
            ty = ai / 10.0
            ya = -0.162 + (0.149 - (-0.162)) * ty
            arch = math.sin(ty * math.pi) ** 0.72
            xa = side * (0.168 + (0.216 - 0.168) * arch + 0.0115)
            za = 0.068 + (0.036 - 0.068) * (math.sin(ty * math.pi) ** 1.4)
            ax_pts.append(Vector((xa, ya, za)))
        _add_tube_along_points(bm_vest, ax_pts, radii=0.0038, sides=6, mat_idx=3, cap_ends=True, smooth=True)

        for sz_row in (-0.158, -0.098, -0.038):
            _add_contoured_cummerbund_wrap(
                bm_vest,
                side,
                -0.132,
                +0.120,
                0.192,
                0.2335,
                0.0052,
                sz_row - 0.0125,
                sz_row + 0.0125,
                sz_row + 0.0125,
                mat_idx=1,
            )

        _add_beveled_box(
            bm_vest,
            (0.020, 0.052, 0.072),
            (side * 0.203, -0.128, -0.098),
            0.0035,
            2,
            1,
            False,
            side * math.radians(-22.0),
        )
        _add_beveled_box(
            bm_vest,
            (0.012, 0.022, 0.032),
            (side * 0.216, -0.136, -0.098),
            0.0022,
            2,
            1,
            False,
            side * math.radians(-22.0),
        )

        # Broad Shoulder Pads + 3D Spacer Mesh Cushion + Polymer Load Strap + Front D-Ring Buckle
        _add_contoured_shoulder_pad(bm_vest, side, -0.175, +0.162, +0.188, +0.230, 0.028, 0.050, 0.084, mat_idx=0)
        _add_contoured_shoulder_pad(bm_vest, side, -0.168, +0.155, +0.184, +0.2255, 0.0068, 0.048, 0.086, mat_idx=2)
        _add_contoured_shoulder_pad(bm_vest, side, -0.178, +0.165, +0.214, +0.256, 0.0055, 0.070, 0.044, mat_idx=1)

        sh_x = side * 0.095
        sh_curve = front_curve * ((sh_x / hx_ref) ** 2)
        sh_slope = math.atan2(2.0 * front_curve * sh_x / (hx_ref * hx_ref), 1.0)
        _add_beveled_box(
            bm_vest, (0.052, 0.016, 0.030), (sh_x, -0.191 + sh_curve, +0.186), 0.0028, 2, 1, False, sh_slope
        )
        _add_beveled_box(
            bm_vest, (0.036, 0.010, 0.012), (sh_x, -0.197 + sh_curve, +0.174), 0.0020, 2, 1, False, sh_slope
        )

    vest_mesh_obj = _finalize_bmesh(
        "Officer_Tactical_Carrier",
        bm_vest,
        [mat_cordura, mat_polymer, mat_spacer, mat_ripstop],
        col,
        parent=vest_root,
        smooth=False,
        shadow=True,
    )
    # Visible on Stage 1 (Beats 1–3 `f=1..810`) & Beat 7 (`f=1861..2100`); strictly hidden during Stage 2!
    _set_visibility_windows(vest_mesh_obj, [(1, 810), (1861, total_frames)], total_frames)

    # 6. Subtle `"SWAT"` Tactical Chest Velcro Patch Stencil
    stencil_curve = bpy.data.curves.new("Officer_Vest_SWAT_Stencil_Curve", type="FONT")
    stencil_curve.body = "SWAT"
    if bold_font is not None:
        stencil_curve.font = bold_font
    stencil_curve.size = 0.034
    stencil_curve.space_character = 1.12
    stencil_curve.align_x = "CENTER"
    stencil_curve.align_y = "CENTER"
    stencil_curve.extrude = 0.0010
    stencil_curve.bevel_depth = 0.00024
    stencil_curve.bevel_resolution = 1
    stencil_curve.materials.append(accent["stencil_ink"])

    stencil_obj = bpy.data.objects.new("Officer_Vest_SWAT_Stencil", stencil_curve)
    stencil_obj.location = (0.0, -0.1960, +0.108)
    stencil_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    stencil_obj.parent = vest_root
    if hasattr(stencil_obj, "visible_shadow"):
        stencil_obj.visible_shadow = False
    col.objects.link(stencil_obj)
    _set_visibility_windows(stencil_obj, [(1, 810), (1861, total_frames)], total_frames)

    # 7. Multi-Layer `f=600` Chest Bullet Dent/Crater
    # (`cordura_1000d` torn lips + `ripstop_sleeve` tabs + golden `kevlar_gold` peeking cleanly inside — NO penetration!)
    hit_9mm = C.EV["vest_hit_9mm"]  # 600
    crater_root = _create_empty(
        "Officer_Impact_Crater_Root",
        col,
        location=(0.0, -0.1888, 0.0),  # Dead center at World Z = 1.35!
        parent=vest_root,
    )
    bm_crater = bmesh.new()
    # Slots: 0=charred_entry, 1=cordura_1000d, 2=ripstop_sleeve, 3=kevlar_gold, 4=trauma_foam
    c_segs = 24
    c_rings = [
        (0.0024, +0.0066, 3),  # Intact golden Kevlar catch floor — ZERO penetration!
        (0.0086, +0.0056, 3),  # Golden Kevlar weave pocket clearly visible inside torn lips!
        (0.0130, +0.0034, 3),
        (0.0170, +0.0008, 2),  # Pierced waterproof Ripstop TPU rim
        (0.0220, -0.0034, 1),  # Torn 1000D Cordura entry lip
        (0.0320, +0.0007, 0),  # Singed gunpowder entry halo
    ]
    cr_ring_verts: list[list[bmesh.types.BMVert]] = []
    rng_cr = random.Random(600)
    for r_rad, y_off, _mi in c_rings:
        ring = []
        for s in range(c_segs):
            ang = math.tau * s / float(c_segs)
            jit = 1.0 + rng_cr.uniform(-0.10, 0.10) if r_rad > 0.004 else 1.0
            ring.append(bm_crater.verts.new((r_rad * jit * math.cos(ang), y_off, r_rad * jit * math.sin(ang))))
        cr_ring_verts.append(ring)
    for r_i in range(len(c_rings) - 1):
        mi = c_rings[r_i][2]
        for s in range(c_segs):
            sn = (s + 1) % c_segs
            f = bm_crater.faces.new(
                (cr_ring_verts[r_i][s], cr_ring_verts[r_i][sn], cr_ring_verts[r_i + 1][sn], cr_ring_verts[r_i + 1][s])
            )
            f.material_index = mi
            f.smooth = True
    try:
        fc = bm_crater.faces.new(cr_ring_verts[0])
        fc.material_index = 3  # Solid intact golden Kevlar floor (NO penetration!)
        fc.smooth = True
    except ValueError:
        pass

    # 8 Peeled-Back Torn Cordura Petals
    for p_i in range(8):
        a_mid = math.tau * p_i / 8.0 + rng_cr.uniform(-0.12, 0.12)
        da = 0.28 + rng_cr.uniform(-0.04, 0.05)
        r0, r1, r2 = 0.0172, 0.0235, 0.0295 + rng_cr.uniform(-0.002, 0.004)
        v_a0 = bm_crater.verts.new((r0 * math.cos(a_mid - da), -0.0024, r0 * math.sin(a_mid - da)))
        v_b0 = bm_crater.verts.new((r0 * math.cos(a_mid + da), -0.0024, r0 * math.sin(a_mid + da)))
        v_a1 = bm_crater.verts.new((r1 * math.cos(a_mid - da * 0.78), -0.0064, r1 * math.sin(a_mid - da * 0.78)))
        v_b1 = bm_crater.verts.new((r1 * math.cos(a_mid + da * 0.78), -0.0064, r1 * math.sin(a_mid + da * 0.78)))
        v_tip = bm_crater.verts.new(
            (r2 * math.cos(a_mid), -0.0086 - rng_cr.uniform(0.0, 0.0025), r2 * math.sin(a_mid))
        )
        for verts_p in ((v_a0, v_b0, v_b1, v_a1), (v_a1, v_b1, v_tip)):
            try:
                fp = bm_crater.faces.new(verts_p)
                fp.material_index = 1
                fp.smooth = True
            except ValueError:
                pass

    # 8 Torn Ripstop Sleeve Inner Tabs
    for p_i in range(8):
        a_mid = math.tau * (p_i + 0.5) / 8.0 + rng_cr.uniform(-0.10, 0.10)
        da = 0.22
        r0, r1 = 0.0132, 0.0196 + rng_cr.uniform(-0.0015, 0.0020)
        v0 = bm_crater.verts.new((r0 * math.cos(a_mid - da), +0.0010, r0 * math.sin(a_mid - da)))
        v1 = bm_crater.verts.new((r0 * math.cos(a_mid + da), +0.0010, r0 * math.sin(a_mid + da)))
        v2 = bm_crater.verts.new((r1 * math.cos(a_mid), -0.0042, r1 * math.sin(a_mid)))
        try:
            fr = bm_crater.faces.new((v0, v1, v2))
            fr.material_index = 2
            fr.smooth = True
        except ValueError:
            pass

    # 8 Strained Golden Kevlar Weave Bridges + 40 Curled Frayed Golden/Black Yarns
    for b_i in range(8):
        ang = math.pi * b_i / 8.0 + 0.14
        off = rng_cr.uniform(-0.0036, 0.0036)
        ca, sa = math.cos(ang), math.sin(ang)
        p_st = Vector((-0.0118 * ca - off * sa, +0.0040, -0.0118 * sa + off * ca))
        p_md = Vector((-off * sa, +0.0056, +off * ca))
        p_en = Vector((+0.0118 * ca - off * sa, +0.0040, +0.0118 * sa + off * ca))
        _add_tube_along_points(bm_crater, [p_st, p_md, p_en], radii=0.00075, sides=4, mat_idx=3, cap_ends=True, smooth=True)

    for idx in range(40):
        ang = math.tau * idx / 40.0 + rng_cr.uniform(-0.10, 0.10)
        is_kev = (idx % 7 < 4)
        base_r = 0.0092 if is_kev else 0.0145
        length = rng_cr.uniform(0.013, 0.024) if is_kev else rng_cr.uniform(0.012, 0.022)
        curl = rng_cr.uniform(0.004, 0.009)
        pts = []
        for s in range(6):
            t = s / 5.0
            rad_s = base_r + length * t * (0.64 if is_kev else 0.72)
            y_s = (
                (+0.0020 if is_kev else -0.0022)
                - (length * t * (0.56 if is_kev else 0.50))
                + curl * math.sin(t * math.pi * 1.45)
            )
            swirl = ang + 0.35 * t * (1.0 if idx % 2 == 0 else -1.0)
            pts.append(Vector((rad_s * math.cos(swirl), y_s, rad_s * math.sin(swirl))))
        rads = [(0.0010 if is_kev else 0.00088) * (1.0 - 0.52 * (s / 5.0)) for s in range(6)]
        _add_tube_along_points(bm_crater, pts, radii=rads, sides=5, mat_idx=3 if is_kev else 1, cap_ends=True, smooth=True)

    crater_obj = _finalize_bmesh(
        "Officer_Vest_ImpactCrater",
        bm_crater,
        [accent["charred_entry"], mat_cordura, mat_ripstop, mat_kevlar, mat_trauma_foam],
        col,
        parent=crater_root,
        smooth=True,
        shadow=False,
    )
    # Appears on f=600, hidden cleanly during Stage 2 (811..1860), visible through Beat 7A, hidden before f=2100 loop!
    _set_visibility_windows(crater_obj, [(hit_9mm, 810), (1861, total_frames - 4)], total_frames)

    # 8. 3 Soft Rising Translucent Smoke Wisps (`f=600..810` in Beat 3 & `f=1861..2045` in Beat 7A!)
    smoke_objs: list[bpy.types.Object] = []
    for w_i in range(3):
        bm_sm = bmesh.new()
        w_pts = []
        for s in range(10):
            t = s / 9.0
            ang = t * math.pi * 2.2 + w_i * 2.1
            w_pts.append(
                Vector(
                    (
                        0.009 * math.sin(ang) * t + (w_i - 1) * 0.0055,
                        -0.014 - 0.018 * t,
                        0.008 + 0.095 * t,
                    )
                )
            )
        w_rads = [0.0028 + 0.0115 * math.sin(math.pi * (s / 9.0)) for s in range(10)]
        _add_tube_along_points(bm_sm, w_pts, radii=w_rads, sides=7, mat_idx=0, cap_ends=True, smooth=True)
        sm_obj = _finalize_bmesh(
            f"Officer_ImpactSmoke_{w_i:02d}",
            bm_sm,
            [accent["impact_smoke"]],
            col,
            parent=crater_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_windows(sm_obj, [(hit_9mm, 810), (1861, C.EV["loop_whip_start"])], total_frames)

        # Beat 3 rising curl (`f=600..810`)
        for f in range(hit_9mm, 811, 10):
            dt = (f - hit_9mm) / float(810 - hit_9mm)
            sc = 0.25 + 1.15 * C.smoothstep(dt * 1.25)
            drift_x = 0.006 * math.sin(dt * math.pi * 2.0 + w_i * 1.4)
            sm_obj.location = (drift_x, -0.007 * dt, 0.074 * dt)
            sm_obj.scale = (sc, sc, sc)
            sm_obj.keyframe_insert(data_path="location", frame=f)
            sm_obj.keyframe_insert(data_path="scale", frame=f)

        # Beat 7A gentle lingering curl (`f=1861..2045`) as SWAT operator looks down & smirks!
        for f in range(1861, C.EV["loop_whip_start"] + 1, 12):
            dt = (f - 1861.0) / float(C.EV["loop_whip_start"] - 1861)
            sc = (0.65 + 0.55 * dt) * (1.0 - 0.35 * C.smoothstep((dt - 0.72) / 0.28))
            drift_x = 0.007 * math.sin(dt * math.pi * 2.4 + w_i * 1.9)
            sm_obj.location = (drift_x, -0.008 * dt, 0.025 + 0.068 * dt)
            sm_obj.scale = (sc, sc, sc)
            sm_obj.keyframe_insert(data_path="location", frame=f)
            sm_obj.keyframe_insert(data_path="scale", frame=f)

        smoke_objs.append(sm_obj)

    # Animate `Officer_Vest_Root` locked 100% to `C.operator_recoil_m_at(f)` across Stage 1 & 7
    sample_frames = sorted(
        set(
            [1, 270, 570, 598, 599, 600, 624, 695, 810, 1861, 1925, 1972, 2008, 2045, total_frames]
            + list(range(600, 710, 3))
            + list(range(710, 811, 10))
            + list(range(1861, total_frames + 1, 15))
        )
    )
    for f in sample_frames:
        rx = C.operator_recoil_m_at(f)
        recoil_norm = rx / 0.072 if 600 <= f <= 810 else 0.0
        pitch_deg = -3.0 * recoil_norm
        yaw_off_deg = 1.8 * recoil_norm
        vest_root.location = (bx + rx, by, bz)
        vest_root.rotation_euler = (math.radians(pitch_deg), 0.0, math.radians(C.OPERATOR_YAW_DEG + yaw_off_deg))
        vest_root.keyframe_insert(data_path="location", frame=f)
        vest_root.keyframe_insert(data_path="rotation_euler", frame=f)

    return {
        "officer_vest_root": vest_root,
        "officer_carrier_mesh": vest_mesh_obj,
        "officer_vest_stencil": stencil_obj,
        "officer_impact_crater": crater_obj,
        "officer_impact_smoke": smoke_objs,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Stage 2 (`X = 30.0 m`, Beats 4, 5, 6 `f = 811..1860`) — CONTINUOUS 6-LAYER CUTAWAY
# ─────────────────────────────────────────────────────────────────────────────

def _make_layer_highlight_rail_mat(
    layer_key: str,
    base_caliper_mat: bpy.types.Material,
) -> tuple[bpy.types.Material, Any]:
    """Create a per-layer diegetic LED clamping-slot highlight shader returning `(mat, strength_socket)`."""
    name = f"Stage2_LayerHighlightRail_{layer_key}"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        mat = existing
    else:
        mat = base_caliper_mat.copy()
        mat.name = name

    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Warm incandescent gold for Layer 3 Kevlar, crisp cool-champagne for the other 5 layers
    glow_rgba = (
        (1.0, 0.78, 0.22, 1.0)
        if layer_key == "kevlar_30ply"
        else (0.88, 0.95, 1.0, 1.0)
    )
    bsdf.inputs["Base Color"].default_value = glow_rgba
    bsdf.inputs["Roughness"].default_value = 0.22
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = glow_rgba
    strength_sock = bsdf.inputs.get("Emission Strength")
    if strength_sock is not None:
        strength_sock.default_value = 0.18
    return mat, strength_sock


def _build_3d_woven_kevlar_cutaway(
    name: str,
    col: bpy.types.Collection,
    mat_kevlar: bpy.types.Material,
    center_local: tuple[float, float, float],
    width_y: float = 0.216,
    height_z: float = 0.224,
    n_plies: int = 4,
    n_warp_per_ply: int = 32,
    n_weft_per_ply: int = 32,
    strand_radius: float = 0.00105,
    ply_spacing_x: float = 0.0032,
    longitudinal_segs: int = 24,
    parent: bpy.types.Object | None = None,
) -> tuple[bpy.types.Object, int, list[int]]:
    """
    Build **`256` true 3D woven interlocking golden warp/weft Kevlar splines** (`4 plies x (32 warp + 32 weft)`)
    spanning `Y ∈ [0.000, +width_y]` (open on the `-Y = 0.000` cutaway cross-section plane!) and
    `Z ∈ [-height_z/2, +height_z/2]` (ZERO alpha cards!).
    Returns `(obj, strand_count, vert_ply_index)` so `"KevlarCone"` packs rear plies cleanly without clipping Layer 4!
    """
    bm = bmesh.new()
    hz = height_z * 0.5
    crimp_amp = strand_radius * 0.68
    strand_count = 0
    vert_ply: list[int] = []

    for ply in range(n_plies):
        x_base = ply * ply_spacing_x
        phase_shift = ply * math.pi * 0.5

        # 1. Warp strands (running vertically along Z, spaced across Y ∈ [0.000, width_y])
        for i in range(n_warp_per_ply):
            ty = i / float(max(1, n_warp_per_ply - 1))
            y_pos = ty * width_y
            pts: list[Vector] = []
            for s in range(longitudinal_segs + 1):
                tz = s / float(longitudinal_segs)
                z_pos = -hz + tz * height_z
                undul = math.sin(tz * n_weft_per_ply * math.pi + i * math.pi + phase_shift) * crimp_amp
                pts.append(Vector((x_base + undul, y_pos, z_pos)))
            verts_w = _add_tube_along_points(
                bm,
                pts,
                radii=strand_radius,
                sides=6,
                mat_idx=0,
                cap_ends=False,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
            vert_ply.extend([ply] * len(verts_w))
            strand_count += 1

        # 2. Weft strands (running horizontally along Y ∈ [0.000, width_y], capped cleanly on the Y=0 cut face!)
        for j in range(n_weft_per_ply):
            tz = (j + 0.5) / float(n_weft_per_ply)
            z_pos = -hz + tz * height_z
            pts = []
            for s in range(longitudinal_segs + 1):
                ty = s / float(longitudinal_segs)
                y_pos = ty * width_y
                undul = -math.sin(ty * n_warp_per_ply * math.pi + j * math.pi + phase_shift) * crimp_amp
                pts.append(Vector((x_base + undul, y_pos, z_pos)))
            verts_f = _add_tube_along_points(
                bm,
                pts,
                radii=strand_radius,
                sides=6,
                mat_idx=0,
                cap_ends=True,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
            vert_ply.extend([ply] * len(verts_f))
            strand_count += 1

    obj = _finalize_bmesh(
        name,
        bm,
        [mat_kevlar],
        col,
        location=center_local,
        parent=parent,
        smooth=True,
        shadow=True,
    )
    return obj, strand_count, vert_ply


def _bind_and_sync_stress_wave(
    mat_stress_wave: bpy.types.Material,
    origin_obj: bpy.types.Object,
    total_frames: int,
) -> None:
    """
    Bind `StressWave_TexCoord.object` cleanly to the Stage 2 Layer 3 impact-center Empty at `(30.044, 0.0, 1.35)`
    via `explainer_materials.bind_stress_wave_origin` (with direct node fallback), and ensure
    `StressWave_RadiusM` is keyframed from `C.stage2_stress_wave_radius_m_at(f)` if not already animated.
    """
    bound = False
    if explainer_materials is not None and hasattr(explainer_materials, "bind_stress_wave_origin"):
        try:
            explainer_materials.bind_stress_wave_origin(mat_stress_wave, origin_obj)
            bound = True
        except Exception:  # noqa: BLE001
            bound = False

    nt = getattr(mat_stress_wave, "node_tree", None)
    if nt is None:
        return

    if not bound:
        tc = nt.nodes.get("StressWave_TexCoord")
        if tc is None:
            tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None)
        if tc is not None:
            tc.object = origin_obj

    # If `mat_stress_wave` is our fallback (no existing animation), keyframe `StressWave_RadiusM` cleanly!
    ad = getattr(nt, "animation_data", None)
    has_anim = ad is not None and ad.action is not None
    if not has_anim:
        val_rad = nt.nodes.get("StressWave_RadiusM") or nt.nodes.get("StressWaveRadius")
        if val_rad is not None and len(val_rad.outputs) > 0:
            f_hit = C.EV["layer3_kevlar_hit"]
            frames = sorted(
                set(
                    [1, 811, f_hit - 1, f_hit, C.EV["stress_wave_peak"], 1860, total_frames]
                    + list(range(f_hit, 1861, 4))
                )
            )
            for f in frames:
                val_rad.outputs[0].default_value = float(C.stage2_stress_wave_radius_m_at(f))
                val_rad.outputs[0].keyframe_insert(data_path="default_value", frame=f)
            _set_fcurve_interpolation(nt, "LINEAR")


def _build_stage2_six_layer_cutaway(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 2 (`STAGE2_ORIGIN = (30.00, 0.00, 1.35)`, Beats 4, 5, 6 `f=811..1860`):
    Continuous step-by-step 6-layer bulletproof jacket side cutaway (`0.22 m` wide in `Y ∈ [0.0, 0.22]`,
    `0.26 m` tall display frame in `Z ∈ [-0.13, +0.13]`, with `-Y = 0.000` cross-section plane 100%
    open & beveled toward the camera!).
    """
    sx, sy, sz = C.STAGE2_ORIGIN
    stage_root = _create_empty("Stage2_6LayerCutaway_Root", col, location=(sx, sy, sz), parent=root)

    mat_frame = accent["anodized_frame"]
    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.58, 0.60, 0.64, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.018, 0.020, 0.024, 1.0), 0.05, 0.42)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.016, 0.018, 0.022, 1.0), 0.0, 0.84)
    mat_ripstop = _get_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), "Fallback_RipstopTPU", (0.07, 0.09, 0.12, 1.0), 0.04, 0.22, coat=0.45)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_kevlar_edge = _resolve_layer_mat(mats, "kevlar_laminate_edge", mat_kevlar)
    mat_stress_wave = mats.get("kevlar_stress_wave")
    if mat_stress_wave is None or not isinstance(mat_stress_wave, bpy.types.Material):
        mat_stress_wave = _build_fallback_stress_wave_material()
    mat_uhmwpe = _get_mat(mats, ("uhmwpe_backer", "uhmwpe_dyneema"), "Fallback_UHMWPE", (0.86, 0.91, 0.94, 1.0), 0.0, 0.36, coat=0.18)
    mat_uhmwpe_edge = _resolve_layer_mat(mats, "uhmwpe_laminate_edge", mat_uhmwpe)
    mat_foam = _get_mat(mats, ("trauma_foam", "eva_trauma_foam"), "Fallback_TraumaFoam", (0.065, 0.072, 0.084, 1.0), 0.0, 0.86)
    mat_spacer = _get_mat(mats, "spacer_mesh_3d", "Fallback_SpacerMesh3D", (0.024, 0.028, 0.036, 1.0), 0.0, 0.78)
    mat_caliper = _get_mat(
        mats,
        "caliper_white",
        "Fallback_CaliperWhite",
        (0.95, 0.98, 1.0, 1.0),
        0.0,
        0.20,
        emission_color=(0.95, 0.98, 1.0, 1.0),
        emission_strength=1.8,
    )

    vis_s, vis_e = 811, 1860
    width_y = 0.220
    layer_hz = 0.115  # Layers span Z_local ∈ [-0.115, +0.115] (`0.230 m` tall inside `0.260 m` frame!)

    # ── A. Sleek Anodized Cutaway Display Frame (`0.22 m` wide in Y, `0.26 m` tall in Z, `-Y` 100% open!) ──
    bm_fr = bmesh.new()
    # Slots: 0=anodized_frame, 1=brushed_steel
    # Top (`Z=+0.123`) & bottom (`Z=-0.123`) machined clamping bars recessed +0.008 m behind Y=0 cutaway plane!
    frame_x0, frame_x1 = -0.018, 0.168
    frame_xc = 0.5 * (frame_x0 + frame_x1)
    frame_sx = frame_x1 - frame_x0
    for z_bar in (-0.123, +0.123):
        _add_beveled_box(
            bm_fr,
            size=(frame_sx, 0.224, 0.014),
            center=(frame_xc, +0.120, z_bar),
            bevel=0.0018,
            segs=2,
            mat_idx=0,
            smooth=False,
        )
        # Beveled brushed-steel accent trim strip along the `-Y` facing chamfered lip
        _add_beveled_box(
            bm_fr,
            size=(frame_sx - 0.006, 0.0032, 0.0042),
            center=(frame_xc, +0.0075, z_bar),
            bevel=0.0006,
            segs=1,
            mat_idx=1,
            smooth=False,
        )
        # Machined retention slot dividers & hex socket clamping bolts for each of the 6 layers
        for key in C.LAYER_ORDER:
            rx = float(C.SIX_LAYERS[key]["rel_x"])
            _add_hex_bolt(bm_fr, (rx, +0.0062, z_bar), axis="Y", radius=0.0028, height=0.0026, mat_idx=1)

    # Rear (`+Y = +0.226`) anodized structural spine + dual brushed-steel floor stanchions (zero -Y bars!)
    _add_beveled_box(
        bm_fr,
        size=(frame_sx, 0.016, 0.260),
        center=(frame_xc, +0.228, 0.0),
        bevel=0.0020,
        segs=2,
        mat_idx=0,
        smooth=False,
    )
    for px_post in (0.012, 0.138):
        _add_beveled_box(
            bm_fr,
            size=(0.022, 0.022, 1.24),
            center=(px_post, +0.228, -0.74),
            bevel=0.0022,
            segs=2,
            mat_idx=1,
            smooth=False,
        )

    frame_obj = _finalize_bmesh(
        "Stage2_Anodized_CutawayFrame",
        bm_fr,
        [mat_frame, mat_steel],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(frame_obj, vis_s, vis_e, total_frames)

    # Subtle diegetic in-world edge-highlight LED strips tucked in each layer's top & bottom slot
    highlight_socks: dict[str, Any] = {}
    for key in C.LAYER_ORDER:
        spec = C.SIX_LAYERS[key]
        rx = float(spec["rel_x"])
        thick_m = float(spec["thickness_mm"]) * 0.001
        bm_hl = bmesh.new()
        for s_z in (-1.0, 1.0):
            _add_beveled_box(
                bm_hl,
                size=(thick_m + 0.0024, 0.214, 0.0022),
                center=(rx, +0.114, s_z * 0.1155),
                bevel=0.0005,
                segs=1,
                mat_idx=0,
                smooth=False,
            )
        mat_hl, sock_hl = _make_layer_highlight_rail_mat(key, mat_caliper)
        hl_obj = _finalize_bmesh(
            f"Stage2_Layer{spec['index']}_{key}_HighlightRail",
            bm_hl,
            [mat_hl],
            col,
            parent=stage_root,
            smooth=False,
            shadow=False,
        )
        _set_visibility_window(hl_obj, vis_s, vis_e, total_frames)
        highlight_socks[key] = sock_hl

    # Keyframe subtle per-layer LED highlight rails via `C.stage2_layer_highlight_at(f)`
    for f in range(vis_s, vis_e + 1, 5):
        hl_map = C.stage2_layer_highlight_at(f)
        for key in C.LAYER_ORDER:
            sock = highlight_socks.get(key)
            if sock is not None:
                sock.default_value = 0.14 + 3.4 * float(hl_map.get(key, 0.0))
                sock.keyframe_insert(data_path="default_value", frame=f)

    # ── B. LAYER 1 (`X = 30.000`, `cordura_1000d`) — Subdivided Sheet + 6 Petals + 16 Frayed Threads ──
    x1 = float(C.SIX_LAYERS["cordura_1000d"]["rel_x"])  # 0.000
    t1 = float(C.SIX_LAYERS["cordura_1000d"]["thickness_mm"]) * 0.001  # 0.003
    bm_l1 = bmesh.new()
    # Slots: 0=cordura_1000d, 1=glock_polymer (MOLLE webbing), 2=charred_entry (tear edge)
    ny1, nz1 = 28, 30
    ys1 = [width_y * (i / float(ny1)) for i in range(ny1 + 1)]
    zs1 = [-layer_hz + (2.0 * layer_hz) * (j / float(nz1)) for j in range(nz1 + 1)]
    sheet_v1 = _add_subdivided_slab(
        bm_l1,
        x_front=x1 - t1 * 0.5,
        x_back=x1 + t1 * 0.5,
        ys=ys1,
        zs=zs1,
        face_mat_idx=0,
        edge_mat_idx=0,
        smooth_faces=True,
        smooth_edges=False,
    )
    sheet_v1_set = set(sheet_v1)

    # Tactile MOLLE webbing straps on the `-X` outer face (above & below impact zone so rip is unobstructed!)
    molle_v1: set[bmesh.types.BMVert] = set()
    for mz in (-0.082, -0.042, +0.042, +0.082):
        faces_m = _add_beveled_box(
            bm_l1,
            size=(0.0022, width_y - 0.004, 0.020),
            center=(x1 - t1 * 0.5 - 0.0011, width_y * 0.5, mz),
            bevel=0.0005,
            segs=1,
            mat_idx=1,
            smooth=False,
        )
        for fm in faces_m:
            for vm in fm.verts:
                molle_v1.add(vm)

    # 6 Jagged Cordura Fabric Tear Petals around `(Y=0, Z=0)` impact semicircle (angles -82..+82 deg into +Y!)
    petal_meta: list[tuple[bmesh.types.BMVert, float, float, float]] = []
    rng_l1 = random.Random(885)
    for p_i in range(6):
        ang_mid = math.radians(-78.0 + p_i * 31.2 + rng_l1.uniform(-3.0, 3.0))
        da = math.radians(13.5)
        r_base = 0.0065
        r_mid = 0.0135
        r_tip = 0.0205 + rng_l1.uniform(-0.0015, 0.0025)
        for r_cur, ang_cur, bend_u in (
            (r_base, ang_mid - da, 0.15),
            (r_base, ang_mid + da, 0.15),
            (r_mid, ang_mid - da * 0.72, 0.58),
            (r_mid, ang_mid + da * 0.72, 0.58),
            (r_tip, ang_mid, 1.00),
        ):
            py = max(0.0004, r_cur * math.cos(ang_cur))
            pz = r_cur * math.sin(ang_cur)
            v_p = bm_l1.verts.new((x1 + t1 * 0.35, py, pz))
            petal_meta.append((v_p, ang_mid, bend_u, r_cur))
        v0, v1, v2, v3, v4 = [m[0] for m in petal_meta[-5:]]
        for tri_or_q in ((v0, v1, v3, v2), (v2, v3, v4)):
            try:
                fp = bm_l1.faces.new(tri_or_q)
                fp.material_index = 0
                fp.smooth = True
            except ValueError:
                pass

    # 16 Frayed Black 1000D Threads radiating from the torn perimeter
    thread_meta: list[tuple[bmesh.types.BMVert, float, float, float]] = []
    for t_i in range(16):
        ang_t = math.radians(-84.0 + t_i * 11.2 + rng_l1.uniform(-2.5, 2.5))
        t_len = rng_l1.uniform(0.012, 0.022)
        curl_amp = rng_l1.uniform(0.002, 0.005)
        t_pts: list[Vector] = []
        for s in range(6):
            u = s / 5.0
            r_s = 0.0075 + t_len * 0.32 * u
            py = max(0.0003, r_s * math.cos(ang_t))
            pz = r_s * math.sin(ang_t)
            t_pts.append(Vector((x1 + t1 * 0.45, py, pz)))
        t_rads = [0.00062 * (1.0 - 0.55 * (s / 5.0)) for s in range(6)]
        t_verts = _add_tube_along_points(bm_l1, t_pts, radii=t_rads, sides=4, mat_idx=0, cap_ends=True, smooth=True)
        for vi, vt in enumerate(t_verts):
            u_seg = (vi // 4) / 5.0
            thread_meta.append((vt, ang_t, u_seg, t_len + curl_amp))

    bm_l1.verts.ensure_lookup_table()
    bm_l1.verts.index_update()
    # Map bmesh vertex indices before finalizing into mesh
    l1_sheet_idx = {v.index for v in sheet_v1_set}
    l1_petal_map = {v.index: (ang, bu, rc) for v, ang, bu, rc in petal_meta}
    l1_thread_map = {v.index: (ang, us, tl) for v, ang, us, tl in thread_meta}

    l1_obj = _finalize_bmesh(
        "Stage2_Layer1_Cordura1000D",
        bm_l1,
        [mat_cordura, mat_polymer, accent["charred_entry"]],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(l1_obj, vis_s, vis_e, total_frames)

    l1_obj.shape_key_add(name="Basis", from_mix=False)
    sk_l1 = l1_obj.shape_key_add(name="CorduraTear", from_mix=False)
    sk_l1.slider_min = 0.0
    sk_l1.slider_max = 1.2
    for idx, v in enumerate(l1_obj.data.vertices):
        p = v.co.copy()
        if idx in l1_petal_map:
            ang_p, bu, _rc = l1_petal_map[idx]
            # Peel forward (+X up to 16.5 mm) and flare radially outward cleanly around bullet!
            p.x += 0.0165 * (bu ** 1.15)
            flare = 0.0085 * bu
            p.y = max(0.0002, p.y + flare * math.cos(ang_p))
            p.z += flare * math.sin(ang_p)
        elif idx in l1_thread_map:
            ang_t, us, tl = l1_thread_map[idx]
            p.x += (0.004 + tl * 0.72) * (us ** 1.1)
            rad_out = 0.0068 * us
            p.y = max(0.0002, p.y + rad_out * math.cos(ang_t))
            p.z += rad_out * math.sin(ang_t) + 0.0022 * math.sin(us * math.pi * 1.8)
        elif idx in l1_sheet_idx:
            r = math.hypot(p.y, p.z)
            if r < 0.036:
                env = (1.0 - C.smoothstep(r / 0.036)) * math.exp(-((r / 0.022) ** 2))
                p.x += 0.0105 * env
                # Part open central bullet rip tunnel (`r < 0.018 m`)
                if r < 0.020:
                    open_u = 1.0 - C.smoothstep(r / 0.020)
                    push_r = 0.0095 * open_u
                    if r > 1e-4:
                        p.y = max(0.0, p.y + (p.y / r) * push_r)
                        p.z += (p.z / r) * push_r
                    else:
                        p.y += push_r * 0.85
        sk_l1.data[idx].co = p

    l1_frames = sorted(
        set([vis_s, 880, 884, 885, 935, 950, vis_e] + list(range(885, 945, 2)))
    )
    _keyframe_shapekey(sk_l1, l1_frames, lambda f: C.stage2_layer1_tear_at(f))

    # ── C. LAYER 2 (`X = 30.022`, `ripstop_sleeve`) — Glossy Waterproof TPU Membrane (`TpuPierce`) ──
    x2 = float(C.SIX_LAYERS["ripstop_tpu"]["rel_x"])  # 0.022
    t2 = float(C.SIX_LAYERS["ripstop_tpu"]["thickness_mm"]) * 0.001  # 0.002
    bm_l2 = bmesh.new()
    # Slots: 0=ripstop_sleeve, 1=glock_polymer (heat-sealed perimeter weld)
    ny2, nz2 = 28, 30
    ys2 = [width_y * (i / float(ny2)) for i in range(ny2 + 1)]
    zs2 = [-layer_hz + (2.0 * layer_hz) * (j / float(nz2)) for j in range(nz2 + 1)]
    sheet_v2 = _add_subdivided_slab(
        bm_l2,
        x_front=x2 - t2 * 0.5,
        x_back=x2 + t2 * 0.5,
        ys=ys2,
        zs=zs2,
        face_mat_idx=0,
        edge_mat_idx=1,
        smooth_faces=True,
        smooth_edges=False,
    )
    sheet_v2_set = set(sheet_v2)

    # Raised heat-sealed weld seams along top, bottom, and rear margins
    for z_w in (-layer_hz + 0.006, +layer_hz - 0.006):
        _add_beveled_box(
            bm_l2,
            size=(t2 + 0.0012, width_y - 0.004, 0.006),
            center=(x2, width_y * 0.5, z_w),
            bevel=0.0005,
            segs=1,
            mat_idx=1,
            smooth=False,
        )

    # Sculpted punctured TPU collar ring around `(Y=0, Z=0)` semicircle
    collar_v2: list[tuple[bmesh.types.BMVert, float, float]] = []
    n_cseg = 12
    for ring_i, (r_c, u_c) in enumerate(((0.0068, 0.20), (0.0096, 0.65), (0.0124, 1.00))):
        ring_v: list[bmesh.types.BMVert] = []
        for s in range(n_cseg + 1):
            ang = math.radians(-88.0 + 176.0 * (s / float(n_cseg)))
            py = max(0.0002, r_c * math.cos(ang))
            pz = r_c * math.sin(ang)
            vc = bm_l2.verts.new((x2 + t2 * 0.4, py, pz))
            ring_v.append(vc)
            collar_v2.append((vc, ang, u_c))
        if ring_i > 0:
            prev_ring = [m[0] for m in collar_v2[-(2 * (n_cseg + 1)) : -(n_cseg + 1)]]
            for s in range(n_cseg):
                try:
                    fc = bm_l2.faces.new((prev_ring[s], prev_ring[s + 1], ring_v[s + 1], ring_v[s]))
                    fc.material_index = 0
                    fc.smooth = True
                except ValueError:
                    pass

    bm_l2.verts.ensure_lookup_table()
    bm_l2.verts.index_update()
    l2_sheet_idx = {v.index for v in sheet_v2_set}
    l2_collar_map = {v.index: (ang, uc) for v, ang, uc in collar_v2}

    l2_obj = _finalize_bmesh(
        "Stage2_Layer2_WaterproofTPU",
        bm_l2,
        [mat_ripstop, mat_polymer],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )
    _set_visibility_window(l2_obj, vis_s, vis_e, total_frames)

    l2_obj.shape_key_add(name="Basis", from_mix=False)
    sk_l2 = l2_obj.shape_key_add(name="TpuPierce", from_mix=False)
    sk_l2.slider_min = 0.0
    sk_l2.slider_max = 1.2
    for idx, v in enumerate(l2_obj.data.vertices):
        p = v.co.copy()
        if idx in l2_collar_map:
            ang_c, uc = l2_collar_map[idx]
            p.x += 0.0135 * (uc ** 1.05)
            flare = 0.0042 * uc
            p.y = max(0.0002, p.y + flare * math.cos(ang_c))
            p.z += flare * math.sin(ang_c)
        elif idx in l2_sheet_idx:
            r = math.hypot(p.y, p.z)
            if r < 0.042:
                env = (1.0 - C.smoothstep(r / 0.042)) * math.exp(-((r / 0.026) ** 1.8))
                p.x += 0.0125 * env
                if r < 0.018:
                    open_u = 1.0 - C.smoothstep(r / 0.018)
                    push_r = 0.0098 * open_u
                    if r > 1e-4:
                        p.y = max(0.0, p.y + (p.y / r) * push_r)
                        p.z += (p.z / r) * push_r
                    else:
                        p.y += push_r * 0.85
        sk_l2.data[idx].co = p

    l2_frames = sorted(
        set([vis_s, 1005, 1009, 1010, 1055, 1070, vis_e] + list(range(1010, 1065, 2)))
    )
    _keyframe_shapekey(sk_l2, l2_frames, lambda f: C.stage2_layer2_pierce_at(f))

    # ── D. LAYER 3 (`X = 30.044`, `kevlar_gold` + `kevlar_laminate_edge` + `kevlar_stress_wave`) — HERO 256-SPLINE 30-PLY KEVLAR NET ──
    x3 = float(C.SIX_LAYERS["kevlar_30ply"]["rel_x"])  # 0.044
    t3 = float(C.SIX_LAYERS["kevlar_30ply"]["thickness_mm"]) * 0.001  # 0.012

    # Impact-center Empty at World `(30.044, 0.0, 1.35)` bound directly to `kevlar_stress_wave`!
    stress_origin_emp = _create_empty(
        "Stage2_KevlarStressWave_Origin",
        col,
        location=(x3, 0.0, 0.0),
        parent=stage_root,
    )
    _bind_and_sync_stress_wave(mat_stress_wave, stress_origin_emp, total_frames)

    # D1. 256 True 3D Woven Golden Warp/Weft Splines (`4 plies x (32 warp + 32 weft)`)!
    kevlar_weave_obj, kevlar_strand_count, kevlar_vert_ply = _build_3d_woven_kevlar_cutaway(
        name="Stage2_Layer3_Kevlar3DWeave_256",
        col=col,
        mat_kevlar=mat_stress_wave,
        center_local=(x3, 0.0, 0.0),
        width_y=0.216,
        height_z=0.224,
        n_plies=4,
        n_warp_per_ply=32,
        n_weft_per_ply=32,
        strand_radius=0.00105,
        ply_spacing_x=0.0032,
        longitudinal_segs=24,
        parent=stage_root,
    )
    _set_visibility_window(kevlar_weave_obj, vis_s, vis_e, total_frames)

    # D2. Sculpted 30-Ply Laminated Cutaway Frame (`kevlar_laminate_edge` visible strata on `-Y = 0.000` edge!)
    bm_kl = bmesh.new()
    # Slots: 0=kevlar_gold, 1=kevlar_laminate_edge
    # Clamped top (`Z ∈ [+0.098, +0.116]`) & bottom (`Z ∈ [-0.116, -0.098]`) 30-ply strata bars
    for z_mid in (-0.107, +0.107):
        _add_subdivided_slab(
            bm_kl,
            x_front=x3 - 0.0006,
            x_back=x3 + t3,
            ys=[0.0, 0.030, 0.090, 0.160, width_y],
            zs=[z_mid - 0.0085, z_mid + 0.0085],
            face_mat_idx=0,
            edge_mat_idx=1,
            smooth_faces=False,
            smooth_edges=False,
        )
    # Rear (`+Y = 0.212..0.220`) vertical laminated strata frame bar
    _add_subdivided_slab(
        bm_kl,
        x_front=x3 - 0.0006,
        x_back=x3 + t3,
        ys=[0.212, width_y],
        zs=[-0.0985, 0.0, +0.0985],
        face_mat_idx=0,
        edge_mat_idx=1,
        smooth_faces=False,
        smooth_edges=False,
    )
    kevlar_frame_obj = _finalize_bmesh(
        "Stage2_Layer3_KevlarLaminateFrame",
        bm_kl,
        [mat_kevlar, mat_kevlar_edge],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(kevlar_frame_obj, vis_s, vis_e, total_frames)

    # D3. Flexing `-Y = 0.000` 30-Ply Cutaway Side Strata Lip (`Y ∈ [-0.0008, +0.0028]`) so side-profile strata flex WITH the cone!
    bm_kl_lip = bmesh.new()
    zs_lip = [-0.106 + 0.212 * (j / 36.0) for j in range(37)]
    ys_lip = [-0.0008, +0.0028]
    # Build 4 micro-stepped sub-packs across 12 mm so raking light reads 30 distinct golden plies along `-Y`!
    lip_vert_ply: list[int] = []
    for p_i in range(4):
        xp0 = x3 + p_i * 0.0031
        xp1 = xp0 + 0.0027
        v_sub = _add_subdivided_slab(
            bm_kl_lip,
            x_front=xp0,
            x_back=xp1,
            ys=ys_lip,
            zs=zs_lip,
            face_mat_idx=0,
            edge_mat_idx=1,
            smooth_faces=True,
            smooth_edges=False,
        )
        lip_vert_ply.extend([p_i] * len(v_sub))

    kevlar_lip_obj = _finalize_bmesh(
        "Stage2_Layer3_KevlarLaminateFlexLip",
        bm_kl_lip,
        [mat_kevlar, mat_kevlar_edge],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(kevlar_lip_obj, vis_s, vis_e, total_frames)

    # Attach `"KevlarCone"` Shape Key (`0.0 -> 0.056 m`) to BOTH the 256-spline weave & flexing 30-ply strata lip!
    max_cone = float(C.STAGE2_KEVLAR_MAX_CONE_M)  # 0.056 m

    def _add_kevlar_cone_sk(
        obj_t: bpy.types.Object,
        ply_list: list[int],
        local_x_origin: float = 0.0,
    ) -> bpy.types.ShapeKey:
        obj_t.shape_key_add(name="Basis", from_mix=False)
        sk = obj_t.shape_key_add(name="KevlarCone", from_mix=False)
        sk.slider_min = 0.0
        sk.slider_max = 1.25
        r_cone = 0.106
        for idx, v in enumerate(obj_t.data.vertices):
            p = v.co.copy()
            r = math.hypot(max(0.0, p.y), p.z)
            if r < r_cone:
                # Tight catching spiderweb cone that packs the 4 plies cleanly against Layer 4 (`X=0.101..0.106`)
                ply_i = ply_list[idx] if idx < len(ply_list) else 0
                ply_stroke = max_cone - ply_i * 0.0021
                env = (1.0 - C.smoothstep(r / r_cone)) * math.exp(-((r / 0.056) ** 1.72))
                p.x += ply_stroke * env
                # Radial spiderweb inward pull along Y & Z as the threads stretch taut!
                if r > 1e-4:
                    pull = 0.0080 * env * math.sin(math.pi * C.clamp(r / r_cone))
                    p.y = max(0.0 if local_x_origin == 0.0 else -0.0008, p.y - (p.y / r) * pull)
                    p.z -= (p.z / r) * pull
            sk.data[idx].co = p
        return sk

    sk_l3_weave = _add_kevlar_cone_sk(kevlar_weave_obj, kevlar_vert_ply, local_x_origin=0.0)
    sk_l3_lip = _add_kevlar_cone_sk(kevlar_lip_obj, lip_vert_ply, local_x_origin=x3)

    l3_frames = sorted(
        set(
            [vis_s, 1135, 1139, 1140, 1350, 1470, 1575, 1650, 1750, vis_e]
            + list(range(1140, 1620, 3))
            + list(range(1620, vis_e + 1, 8))
        )
    )
    _keyframe_shapekey(sk_l3_weave, l3_frames, lambda f: C.stage2_kevlar_cone_m_at(f) / max_cone)
    _keyframe_shapekey(sk_l3_lip, l3_frames, lambda f: C.stage2_kevlar_cone_m_at(f) / max_cone)

    # ── E. LAYER 4 (`X = 30.106`, `uhmwpe_backer` + `uhmwpe_laminate_edge`) — `10 mm` Pearlescent Backer (`BackerBulge`) ──
    x4 = float(C.SIX_LAYERS["uhmwpe_backer"]["rel_x"])  # 0.106
    t4 = float(C.SIX_LAYERS["uhmwpe_backer"]["thickness_mm"]) * 0.001  # 0.010
    bm_l4 = bmesh.new()
    ny4, nz4 = 24, 28
    ys4 = [width_y * (i / float(ny4)) for i in range(ny4 + 1)]
    zs4 = [-layer_hz + (2.0 * layer_hz) * (j / float(nz4)) for j in range(nz4 + 1)]
    _add_subdivided_slab(
        bm_l4,
        x_front=x4 - t4 * 0.5,
        x_back=x4 + t4 * 0.5,
        ys=ys4,
        zs=zs4,
        face_mat_idx=0,
        edge_mat_idx=1,
        smooth_faces=True,
        smooth_edges=False,
    )
    l4_obj = _finalize_bmesh(
        "Stage2_Layer4_UHMWPEBacker",
        bm_l4,
        [mat_uhmwpe, mat_uhmwpe_edge],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(l4_obj, vis_s, vis_e, total_frames)

    max_bulge = float(C.STAGE2_UHMWPE_MAX_BULGE_M)  # 0.018 m
    l4_obj.shape_key_add(name="Basis", from_mix=False)
    sk_l4 = l4_obj.shape_key_add(name="BackerBulge", from_mix=False)
    sk_l4.slider_min = 0.0
    sk_l4.slider_max = 1.2
    for idx, v in enumerate(l4_obj.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < 0.108:
            env = (1.0 - C.smoothstep(r / 0.108)) * math.exp(-((r / 0.062) ** 2))
            p.x += max_bulge * env
        sk_l4.data[idx].co = p

    l4_frames = sorted(
        set(
            [vis_s, 1535, 1540, 1575, 1710, vis_e]
            + list(range(1540, 1720, 4))
            + list(range(1720, vis_e + 1, 8))
        )
    )
    _keyframe_shapekey(sk_l4, l4_frames, lambda f: C.stage2_backer_bulge_m_at(f) / max_bulge)

    # ── F. LAYER 5 (`X = 30.128`, `trauma_foam`) — Perforated `10 mm` EVA Anti-Trauma Foam (`FoamCushion`) ──
    x5 = float(C.SIX_LAYERS["trauma_foam"]["rel_x"])  # 0.128
    t5 = float(C.SIX_LAYERS["trauma_foam"]["thickness_mm"]) * 0.001  # 0.010
    bm_l5 = bmesh.new()
    # Physical shock-vent perforation grid: dense grid with clean vent cutouts + cutaway cross-section flutes!
    ny5, nz5 = 30, 32
    ys5 = [width_y * (i / float(ny5)) for i in range(ny5 + 1)]
    zs5 = [-layer_hz + (2.0 * layer_hz) * (j / float(nz5)) for j in range(nz5 + 1)]

    def _foam_cell_active(ym: float, zm: float) -> bool:
        # Preserve solid top/bottom clamping borders (|z| > 0.098) and rear border (y > 0.205)
        if abs(zm) > 0.098 or ym > 0.205:
            return True
        # Staggered physical circular/octagonal ventilation holes across the foam pad (`pitch = 22 mm`)
        row_idx = int(round((zm + 0.10) / 0.022))
        y_off = 0.011 if (row_idx % 2 == 1) else 0.0
        dy = ((ym + y_off) % 0.022) - 0.011
        dz = ((zm + 0.10) % 0.022) - 0.011
        if math.hypot(dy, dz) < 0.0044:
            return False
        return True

    _add_subdivided_slab(
        bm_l5,
        x_front=x5 - t5 * 0.5,
        x_back=x5 + t5 * 0.5,
        ys=ys5,
        zs=zs5,
        face_mat_idx=0,
        edge_mat_idx=0,
        cell_active=_foam_cell_active,
        smooth_faces=True,
        smooth_edges=False,
    )
    l5_obj = _finalize_bmesh(
        "Stage2_Layer5_TraumaFoam",
        bm_l5,
        [mat_foam],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(l5_obj, vis_s, vis_e, total_frames)

    l5_obj.shape_key_add(name="Basis", from_mix=False)
    sk_l5 = l5_obj.shape_key_add(name="FoamCushion", from_mix=False)
    sk_l5.slider_min = 0.0
    sk_l5.slider_max = 1.2
    for idx, v in enumerate(l5_obj.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < 0.112:
            is_front = p.x < x5
            env_center = (1.0 - C.smoothstep(r / 0.096)) * math.exp(-((r / 0.056) ** 2))
            env_wide = (1.0 - C.smoothstep(r / 0.112)) * math.exp(-((r / 0.076) ** 2))
            # Front face compresses inward (+11.2 mm) while rear face shifts only +6.4 mm over a wider dome ->
            # unmistakable physical EVA foam compression + shock footprint broadening!
            if is_front:
                p.x += 0.0112 * env_center
            else:
                p.x += 0.0064 * env_wide
            if r > 1e-4:
                spread = 0.0018 * env_center * math.sin(math.pi * C.clamp(r / 0.096))
                p.y = max(0.0, p.y + (p.y / r) * spread)
                p.z += (p.z / r) * spread
        sk_l5.data[idx].co = p

    l5_frames = sorted(
        set(
            [vis_s, 1570, 1575, 1710, vis_e]
            + list(range(1575, 1720, 4))
            + list(range(1720, vis_e + 1, 8))
        )
    )
    _keyframe_shapekey(sk_l5, l5_frames, lambda f: C.stage2_foam_compress_at(f))

    # ── G. LAYER 6 (`X = 30.148`, `spacer_mesh_3d`) — Breathable `7 mm` 3D Hex Spacer Mesh (`MeshDisperse`) ──
    x6 = float(C.SIX_LAYERS["spacer_mesh_3d"]["rel_x"])  # 0.148
    t6 = float(C.SIX_LAYERS["spacer_mesh_3d"]["thickness_mm"]) * 0.001  # 0.007
    bm_l6 = bmesh.new()
    # Slots: 0=spacer_mesh_3d, 1=glock_polymer (honeycomb rib highlight contrast)
    ny6, nz6 = 22, 26
    ys6 = [width_y * (i / float(ny6)) for i in range(ny6 + 1)]
    zs6 = [-layer_hz + (2.0 * layer_hz) * (j / float(nz6)) for j in range(nz6 + 1)]
    # Rear skin mesh (`2.2 mm` thick) + front open hex honeycomb lattice (`4.8 mm` spacer air depth!)
    _add_subdivided_slab(
        bm_l6,
        x_front=x6 + t6 * 0.18,
        x_back=x6 + t6 * 0.50,
        ys=ys6,
        zs=zs6,
        face_mat_idx=0,
        edge_mat_idx=0,
        smooth_faces=True,
        smooth_edges=False,
    )
    # 3D Hexagonal Honeycomb Ribs on the `-X` air-cushion face (`x = x6 - t6 * 0.45`)
    hex_r = 0.0085
    dx_y = 1.5 * hex_r
    dz_h = math.sqrt(3.0) * hex_r
    x_hex_f = x6 - t6 * 0.44
    x_hex_b = x6 + t6 * 0.18
    for col_i in range(int(width_y / dx_y) + 1):
        cy = 0.006 + col_i * dx_y
        if cy > width_y - 0.006:
            continue
        z_shift = 0.5 * dz_h if (col_i % 2 == 1) else 0.0
        for row_j in range(-8, 9):
            cz = row_j * dz_h + z_shift
            if abs(cz) > layer_hz - 0.010:
                continue
            ring_pts: list[Vector] = []
            for k in range(7):
                ang = math.radians(60.0 * (k % 6))
                py = max(0.0, min(width_y, cy + hex_r * 0.96 * math.cos(ang)))
                pz = max(-layer_hz + 0.004, min(layer_hz - 0.004, cz + hex_r * 0.96 * math.sin(ang)))
                ring_pts.append(Vector((x_hex_f, py, pz)))
            _add_tube_along_points(bm_l6, ring_pts, radii=0.00078, sides=4, mat_idx=1, cap_ends=False, smooth=False)

    # Visible 3D Monofilament Air-Gap Spacer Pillars right along the `-Y = 0.000` cutaway cross-section!
    for pz_i in range(-14, 15):
        pz_c = pz_i * 0.0076
        if abs(pz_c) > layer_hz - 0.006:
            continue
        tilt_z = 0.0032 if (pz_i % 2 == 0) else -0.0032
        _add_tube_along_points(
            bm_l6,
            [Vector((x_hex_f, 0.0012, pz_c)), Vector((x_hex_b, 0.0012, pz_c + tilt_z))],
            radii=0.00062,
            sides=4,
            mat_idx=1,
            cap_ends=True,
            smooth=False,
        )

    l6_obj = _finalize_bmesh(
        "Stage2_Layer6_3DSpacerMesh",
        bm_l6,
        [mat_spacer, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(l6_obj, vis_s, vis_e, total_frames)

    l6_obj.shape_key_add(name="Basis", from_mix=False)
    sk_l6 = l6_obj.shape_key_add(name="MeshDisperse", from_mix=False)
    sk_l6.slider_min = 0.0
    sk_l6.slider_max = 1.2
    for idx, v in enumerate(l6_obj.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        if r < 0.114:
            env = (1.0 - C.smoothstep(r / 0.114)) * math.exp(-((r / 0.086) ** 2))
            ripple = 0.0056 * env + 0.0011 * math.sin(r * 62.0) * env
            p.x += ripple
        sk_l6.data[idx].co = p

    l6_frames = sorted(
        set(
            [vis_s, 1638, 1640, 1790, vis_e]
            + list(range(1640, 1805, 5))
            + list(range(1805, vis_e + 1, 8))
        )
    )
    _keyframe_shapekey(sk_l6, l6_frames, lambda f: C.stage2_mesh_disperse_at(f))

    return {
        "stage2_root": stage_root,
        "stage2_frame": frame_obj,
        "stress_wave_origin": stress_origin_emp,
        "layer1_cordura": l1_obj,
        "layer2_tpu": l2_obj,
        "layer3_kevlar_weave": kevlar_weave_obj,
        "layer3_kevlar_frame": kevlar_frame_obj,
        "layer3_kevlar_lip": kevlar_lip_obj,
        "layer3_kevlar_strand_count": kevlar_strand_count,
        "layer4_uhmwpe": l4_obj,
        "layer5_foam": l5_obj,
        "layer6_spacer_mesh": l6_obj,
        "shapekeys": {
            "CorduraTear": sk_l1,
            "TpuPierce": sk_l2,
            "KevlarCone": sk_l3_weave,
            "KevlarLipCone": sk_l3_lip,
            "BackerBulge": sk_l4,
            "FoamCushion": sk_l5,
            "MeshDisperse": sk_l6,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Stage 2 — ALL 6 RAZOR-SHARP 3D OBSIDIAN LAYER LABELS (`f=811..1860`, ZERO OVERLAP!)
# ─────────────────────────────────────────────────────────────────────────────

def _make_plaque_alpha_copy(
    base_mat: bpy.types.Material,
    new_name: str,
) -> tuple[bpy.types.Material, Any]:
    """
    Copy `base_mat` and splice a `ShaderNodeMixShader(Transparent, Surface)` driven by a
    `PlaqueAlpha` `ShaderNodeValue` so each 3D plaque smoothly fades in & out cleanly via
    `C.stage2_plaque_alpha_at(key, f)` with zero pop!
    """
    mat = base_mat.copy()
    mat.name = new_name
    mat.use_nodes = True
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        out = nt.nodes.new("ShaderNodeOutputMaterial")
    surf_in = out.inputs.get("Surface")

    alpha_val = nt.nodes.new("ShaderNodeValue")
    alpha_val.name = "PlaqueAlpha"
    alpha_val.outputs[0].default_value = 0.0

    if surf_in is not None and surf_in.is_linked:
        src_sock = surf_in.links[0].from_socket
        nt.links.remove(surf_in.links[0])
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha_val.outputs[0], mix_sh.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(src_sock, mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], surf_in)

    return mat, alpha_val.outputs[0]


def _make_plaque_emissive_mat(
    name: str,
    standby_rgb: tuple[float, float, float],
    active_rgb: tuple[float, float, float],
    standby_strength: float,
    active_strength: float,
    metallic: float = 0.15,
    roughness: float = 0.24,
) -> tuple[bpy.types.Material, Any, Any]:
    """
    Build a razor-sharp metallic-emissive shader for 3D plaque text & active gold border rims:
      - `PlaqueAlpha` Value socket drives smooth `Transparent -> Surface` fade (`0.0..1.0`).
      - `PlaqueActive` Value socket smoothly switches standby metallic -> blazing active gold/white highlight!
    Strictly Blender 5.3 safe (`ShaderNodeMix` FLOAT `[2],[3]`, RGBA `[6],[7]`).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)

    alpha_val = nt.nodes.new("ShaderNodeValue")
    alpha_val.name = "PlaqueAlpha"
    alpha_val.outputs[0].default_value = 0.0

    active_val = nt.nodes.new("ShaderNodeValue")
    active_val.name = "PlaqueActive"
    active_val.outputs[0].default_value = 0.0

    # Blender 5.3 safe RGBA Mix: inputs[0]=Fac, inputs[6]=A, inputs[7]=B -> outputs[2]
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(active_val.outputs[0], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (*standby_rgb, 1.0)
    mix_col.inputs[7].default_value = (*active_rgb, 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Emission Color"])

    # Blender 5.3 safe FLOAT Mix: inputs[0]=Fac, inputs[2]=A, inputs[3]=B -> outputs[0]
    mix_str = nt.nodes.new("ShaderNodeMix")
    mix_str.data_type = "FLOAT"
    nt.links.new(active_val.outputs[0], mix_str.inputs[0])
    mix_str.inputs[2].default_value = float(standby_strength)
    mix_str.inputs[3].default_value = float(active_strength)
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(mix_str.outputs[0], bsdf.inputs["Emission Strength"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_val.outputs[0], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    return mat, alpha_val.outputs[0], active_val.outputs[0]


def _build_stage2_obsidian_layer_plaques(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build ALL 6 razor-sharp 3D obsidian layer labels (`C.LAYER_PLAQUES` / `C.LABELS`, `f=811..1860`,
    ZERO OVERLAP!):
      - Chamfered obsidian backing plate (`mats["plaque_obsidian"]`, `visible_shadow = False`)
      - Subtle glowing gold active border rim (`visible_shadow = False`)
      - Bold extruded 3D `DejaVuSans-Bold.ttf` text aligned CENTER/CENTER, rotated `(+90 deg, 0, 0)`
        so front normals face `-Y` (`|N.y| = 1.0`) directly toward the Stage 2 camera, `extrude = 0.0006 m`,
        `visible_shadow = False`, highlighting brightly in gold/white during `entry["window"]`
      - Crisp `0.9 mm` brushed-gold 3D leader pin (`mats["plaque_pin_gold"]`, `visible_shadow = False`)
        with a `2.2 mm` anchor dot connecting the plaque edge cleanly to each layer's exact `pin_world`!
      - Strictly hidden outside each plaque's window and 100% absent on Beats 1, 2, 3, and 7!
    """
    plaques_root = _create_empty("Stage2_LayerPlaques_Root", col, location=(0.0, 0.0, 0.0), parent=root)

    base_obsidian = _get_mat(
        mats,
        ("plaque_obsidian", "obsidian_plaque"),
        "Fallback_PlaqueObsidian",
        rgba=(0.008, 0.012, 0.020, 1.0),
        metallic=0.08,
        roughness=0.45,
        coat=0.14,
    )
    base_pin_gold = _get_mat(
        mats,
        ("plaque_pin_gold", "gold_leader_pin", "brass_casing"),
        "Fallback_PlaquePinGold",
        rgba=(0.95, 0.76, 0.34, 1.0),
        metallic=1.0,
        roughness=0.18,
        coat=0.12,
        emission_color=(1.0, 0.80, 0.30, 1.0),
        emission_strength=0.45,
    )

    built_plaques: dict[str, dict[str, Any]] = {}

    for entry in C.LAYER_PLAQUES:
        key = str(entry["key"])
        label_text = str(entry["text"])
        stagger = str(entry.get("stagger", "top"))
        px, py, pz = [float(v) for v in entry["plaque_world"]]
        pin_pt = entry.get("pin_world", entry.get("pin_target"))
        tx, ty, tz = [float(v) for v in pin_pt]
        f0, f1 = entry.get("window", entry.get("active_window"))
        f0_i, f1_i = max(811, int(f0)), min(1860, int(f1))
        pw, ph = C.stage2_plaque_dims_m(entry)
        char_h = float(entry["char_h_m"])

        p_root = _create_empty(
            f"Stage2_Plaque_{key}_Root",
            col,
            location=(px, py, pz),
            parent=plaques_root,
        )

        # Per-plaque fade & active-highlight materials
        mat_obs, sock_obs_alpha = _make_plaque_alpha_copy(base_obsidian, f"Plaque_{key}_Obsidian")
        mat_pin, sock_pin_alpha = _make_plaque_alpha_copy(base_pin_gold, f"Plaque_{key}_PinGold")

        is_kevlar = key == "layer3_kevlar"
        mat_rim, sock_rim_alpha, sock_rim_active = _make_plaque_emissive_mat(
            f"Plaque_{key}_GoldRim",
            standby_rgb=(0.76, 0.58, 0.22),
            active_rgb=(1.00, 0.80, 0.24),
            standby_strength=0.35,
            active_strength=2.60 if is_kevlar else 1.85,
            metallic=0.92,
            roughness=0.20,
        )
        mat_txt, sock_txt_alpha, sock_txt_active = _make_plaque_emissive_mat(
            f"Plaque_{key}_TextMat",
            standby_rgb=(0.82, 0.85, 0.90),
            active_rgb=(1.00, 0.90, 0.44) if is_kevlar else (1.00, 0.98, 0.92),
            standby_strength=0.90,
            active_strength=2.25 if is_kevlar else 1.95,
            metallic=0.18,
            roughness=0.22,
        )

        # 1. Chamfered Obsidian Backing Plate (`Y_local ∈ [+0.0006, +0.0046]`, `visible_shadow = False`)
        bm_plate = bmesh.new()
        _add_beveled_box(
            bm_plate,
            size=(pw, 0.0040, ph),
            center=(0.0, +0.0026, 0.0),
            bevel=0.0018,
            segs=2,
            mat_idx=0,
            smooth=False,
        )
        plate_obj = _finalize_bmesh(
            f"Stage2_Plaque_{key}_Plate",
            bm_plate,
            [mat_obs],
            col,
            parent=p_root,
            smooth=False,
            shadow=False,
        )
        _set_visibility_window(plate_obj, f0_i, f1_i, total_frames)

        # 2. Subtle Glowing Gold Active Border Rim framing front perimeter (`Y_local = +0.0003`, `visible_shadow = False`)
        bm_rim = bmesh.new()
        hw_r = pw * 0.5 - 0.0012
        hh_r = ph * 0.5 - 0.0012
        rim_pts = [
            Vector((-hw_r, +0.0003, -hh_r)),
            Vector((+hw_r, +0.0003, -hh_r)),
            Vector((+hw_r, +0.0003, +hh_r)),
            Vector((-hw_r, +0.0003, +hh_r)),
            Vector((-hw_r, +0.0003, -hh_r)),
        ]
        _add_tube_along_points(
            bm_rim,
            rim_pts,
            radii=0.00105,
            sides=6,
            mat_idx=0,
            cap_ends=False,
            smooth=True,
            up_hint=Vector((0.0, -1.0, 0.0)),
        )
        rim_obj = _finalize_bmesh(
            f"Stage2_Plaque_{key}_BorderRim",
            bm_rim,
            [mat_rim],
            col,
            parent=p_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(rim_obj, f0_i, f1_i, total_frames)

        # 3. Bold Extruded 3D Text Object (`DejaVuSans-Bold.ttf`, CENTER/CENTER, rot `(+90 deg, 0, 0)` -> faces `-Y`!)
        f_curve = bpy.data.curves.new(f"Stage2_Plaque_{key}_FontCurve", type="FONT")
        f_curve.body = label_text
        if bold_font is not None:
            f_curve.font = bold_font
        # DejaVuSans-Bold cap height ≈ 0.73 * size -> size = char_h * 1.18 gives crisp char_h_ndc >= 0.036 with clean padding!
        f_curve.size = char_h * 1.18
        f_curve.space_character = 1.02
        f_curve.align_x = "CENTER"
        f_curve.align_y = "CENTER"
        f_curve.extrude = 0.0006
        f_curve.bevel_depth = 0.00010
        f_curve.bevel_resolution = 1
        f_curve.materials.append(mat_txt)

        txt_obj = bpy.data.objects.new(f"Stage2_Plaque_{key}_Text", f_curve)
        txt_obj.location = (0.0, -0.0003, 0.0)
        txt_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)  # +90 deg X -> front normal points -Y (|N.y| = 1.0)!
        txt_obj.parent = p_root
        if hasattr(txt_obj, "visible_shadow"):
            txt_obj.visible_shadow = False
        col.objects.link(txt_obj)
        _set_visibility_window(txt_obj, f0_i, f1_i, total_frames)

        # 4. Crisp `0.9 mm` Brushed-Gold 3D Leader Pin + `2.2 mm` Anchor Dot connecting plaque edge -> exact `pin_world`!
        bm_pin = bmesh.new()
        rel_tx = tx - px
        rel_ty = ty - py
        rel_tz = tz - pz
        edge_z = -ph * 0.5 if stagger == "top" else +ph * 0.5
        elbow_z = edge_z + (-0.013 if stagger == "top" else +0.013)
        p_start = Vector((0.0, +0.0022, edge_z))
        p_elbow = Vector((0.0, +0.0022, elbow_z))
        p_end = Vector((rel_tx, rel_ty, rel_tz))

        _add_tube_along_points(
            bm_pin,
            [p_start, p_elbow, p_end],
            radii=0.0009,  # 0.9 mm crisp brushed-gold leader pin!
            sides=8,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
            up_hint=Vector((0.0, -1.0, 0.0)),
        )
        # Small `2.2 mm` gold anchor dot right on the target layer's top or bottom edge (`pin_world`)
        bmesh.ops.create_icosphere(
            bm_pin,
            subdivisions=2,
            radius=0.0022,
            matrix=Matrix.Translation(p_end),
        )
        # Small `1.4 mm` machined gold mounting collar where leader pin meets the plaque edge
        bmesh.ops.create_icosphere(
            bm_pin,
            subdivisions=2,
            radius=0.0014,
            matrix=Matrix.Translation(p_start),
        )
        for f_p in bm_pin.faces:
            f_p.material_index = 0
            f_p.smooth = True

        pin_obj = _finalize_bmesh(
            f"Stage2_Plaque_{key}_LeaderPin",
            bm_pin,
            [mat_pin],
            col,
            parent=p_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(pin_obj, f0_i, f1_i, total_frames)

        # Keyframe smooth alpha fade (`C.stage2_plaque_alpha_at`) & active gold/white highlight across `[f0_i, f1_i]`
        k_frames = sorted(
            set(
                [
                    1,
                    max(1, f0_i - 1),
                    f0_i,
                    min(f1_i, f0_i + 5),
                    min(f1_i, f0_i + 10),
                    min(f1_i, f0_i + 14),
                    (f0_i + f1_i) // 2,
                    max(f0_i, f1_i - 14),
                    max(f0_i, f1_i - 10),
                    max(f0_i, f1_i - 5),
                    f1_i,
                    min(total_frames, f1_i + 1),
                    total_frames,
                ]
            )
        )
        for f in k_frames:
            a = float(C.stage2_plaque_alpha_at(key, f))
            # Active gold/white surge ramps up right into full highlight plateau once visible
            act = C.smoothstep(C.clamp(a * 1.15))
            for sock_a in (sock_obs_alpha, sock_pin_alpha, sock_rim_alpha, sock_txt_alpha):
                sock_a.default_value = a
                sock_a.keyframe_insert(data_path="default_value", frame=f)
            for sock_act in (sock_rim_active, sock_txt_active):
                sock_act.default_value = act
                sock_act.keyframe_insert(data_path="default_value", frame=f)

        for m_anim in (mat_obs, mat_pin, mat_rim, mat_txt):
            if m_anim.node_tree is not None:
                _set_fcurve_interpolation(m_anim.node_tree, "LINEAR")

        built_plaques[key] = {
            "root": p_root,
            "plate": plate_obj,
            "rim": rim_obj,
            "text": txt_obj,
            "pin": pin_obj,
            "window": (f0_i, f1_i),
        }

    return {
        "stage2_plaques_root": plaques_root,
        "stage2_plaques": built_plaques,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Master Public Entrypoint
# ─────────────────────────────────────────────────────────────────────────────

def build_armor_and_physics(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build all armor, physics deformations, and 3D obsidian layer plaques for
    `how-bulletproof-jacket-works-explained` (v2.0, 2100 frames / 35.0 s):
      - Stage 1 & 7 (`X = 0.0 m`): SWAT Operator Jet-Black 6-Layer MOLLE Vest + `f=600` chest crater + smoke wisps
      - Stage 2 (`X = 30.0 m`, `f=811..1860`): Continuous 6-Layer Cutaway (`CorduraTear`, `TpuPierce`,
        `256`-spline 3D Kevlar `KevlarCone` + `StressWave_TexCoord` binding, `BackerBulge`,
        perforated `FoamCushion`, 3D hex `MeshDisperse`)
      - Stage 2 (`f=811..1860`): All 6 Razor-Sharp 3D Obsidian Layer Plaques (`C.LABELS` / `C.LAYER_PLAQUES`,
        ZERO overlap, strictly hidden on Beats 1, 2, 3, and 7!)
    """
    root = _create_empty("ArmorAndPhysics_Root", col, location=(0.0, 0.0, 0.0))
    bold_font = _resolve_bold_font()
    accent = _build_local_accent_mats(mats)

    res_stage1 = _build_stage1_swat_vest(root, col, mats, accent, bold_font, total_frames)
    res_stage2 = _build_stage2_six_layer_cutaway(root, col, mats, accent, total_frames)
    res_plaques = _build_stage2_obsidian_layer_plaques(root, col, mats, bold_font, total_frames)

    print(
        "[layers_and_physics_asset] Built v2.0 6-Layer Armor, Physics & 3D Labels: "
        f"SWAT vest + {res_stage2['layer3_kevlar_strand_count']} 3D Kevlar splines + "
        f"{len(res_plaques['stage2_plaques'])} obsidian 3D plaques (total_frames={total_frames}).",
        flush=True,
    )

    return {
        "root": root,
        **res_stage1,
        **res_stage2,
        **res_plaques,
    }
