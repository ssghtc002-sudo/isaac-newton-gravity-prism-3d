"""
layers_and_physics_asset.py — V16 Hero 7-Layer Armor Cutaways, Supersonic Stress-Wave Weave,
NIJ Roma Plastilina #1 Ballistic Clay & Real Baked Physics Engine for
`how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
(60 fps, 2700 frames, 45.0 s, 9:16 Portrait, Direct Native 4K).

Builds all 4 non-overlapping spatial armor & physics stages (`25 m` separation, ZERO light bleed):
  1. Stage 1 & 7 (`STAGE1_ORIGIN = (0.00, 0.00, 0.00)`, Beats 1 & 7):
     - Multi-part jet-black 7-layer SWAT MOLLE Plate Carrier (`Officer_Vest_Root`) fitted cleanly
       to `C.OPERATOR_POS` (`yaw = -90 deg`, ZERO torso/shirt clipping!) and synced to
       `C.operator_recoil_m_at(f)`: contoured front/rear panels, perimeter binding, padded
       `3D Spacer Mesh` collar & armhole comfort rims, 4 horizontal MOLLE rows + bar-tacks,
       closed cummerbund + side-plate trauma pockets, thick shoulder pads, `"SWAT"` chest Velcro
       stencil, torn multi-layer `f=204` chest impact crater (`cordura_1000d` -> `ripstop_sleeve`
       -> `kevlar_gold` -> `trauma_foam`) + 3 rising translucent smoke wisps.
     - Beat 7 Survivor Hero Prop (`Beat7_Cracked_Plate`): cracked Silicon-Carbide Level IV
       shooter-cut ceramic strike plate with spiderweb radial `sic_fracture_core` cracks and
       embedded flattened copper/steel rifle core held cleanly in SWAT Operator's hands
       (`f=2521..2640` tilt reveal, hidden cleanly before `f=2700` loop lock).
  2. Stage 2 (`STAGE2_ORIGIN = (25.00, 0.00, 1.35)`, Beat 2 `f=301..720`):
     - EXPLODED 7-LAYER FLOATING CUTAWAY: all 7 real shooter-cut ballistic layers (`0.22m x 0.26m`)
       with distinct beveled silhouettes, MOLLE straps, heat-sealed corner welds, 30-ply golden
       aramid side strata, pearlescent cross-plied Dyneema edges, beveled SiC ceramic strike face
       + polyurea bezel, physically perforated closed-cell EVA anti-trauma pad, and 3D honeycomb
       airflow spacer mesh liner.
     - Smoothly animated along `+X` via `C.stage2_layer_x_offsets_at(f)` with sleek diegetic
       corner rim brackets pulsing sequentially via `C.stage2_layer_highlight_at(f)`.
  3. Stage 3 (`STAGE3_ORIGIN = (50.00, 0.00, 1.35)`, Beats 3 & 4 `f=721..1680`):
     - SIGNATURE MONEY-SHOT (Beat 3): Full 7-layer stepped side cutaway with **`252` true 3D woven
       warp/weft golden Kevlar splines** (`3 plies x (42 warp + 42 weft)`) shaded with
       `kevlar_stress_wave` (driven by `C.stage3_stress_wave_radius_m_at(f)`) and flexing into
       a deep transverse cone (`C.stage3_kevlar_cone_depth_m_at(f)`).
     - NIJ BALLISTIC CLAY CUTAWAY (Beat 4): Clean Y=0 side-section cutaway exposing all layers
       pressing into a sculpted warm-tan **NIJ 0101.07 `Roma Plastilina #1` Ballistic Clay
       Witness Block** (`0.26m x 0.30m x 0.144m`, subdivided front face) with Shape Key
       `"ClayDent"` deforming permanently to exact `34 mm` (`C.stage3_clay_dent_m_at(f)`), framed
       above by a razor-minimal bare surgical-white **`44 mm` caliper** (`Z = 1.495`, live `34 mm`
       witness marker tick, ZERO floating dark plaque!).
  4. Stage 4 (`X = 75.0 m`, Beats 5 & 6 `f=1681..2520`) — 3 Isolated Rifle Sub-Benches:
     - **Sub-bench 4A (`Y = 0.00`, Beat 5A `f=1681..1875`)**: Clamped soft Kevlar panel (`Cordura`
       + `Ripstop` + `180` 3D Kevlar splines + `Trauma Foam` + `3D Spacer Mesh`) cleanly pierced
       at `EV["soft_kevlar_pierce"]=1764` with parted fibers + `30` curly severed exit tips.
     - **Sub-bench 4B (`Y = +0.90`, Beat 5B `f=1876..2070`)**: Cantilevered angled raw **AR500
       steel plate** (`ar500_steel` + `ar500_spall_scar` appearing at `EV["steel_spall_hit"]=1944`)
       with `36` fiery upward `+Z` metallic spall streaks (`C.stage4b_spall_progress_at(f)`)
       blasting directly past a sculpted **ballistic witness torso/neck/chin mannequin**
       (`witness_mannequin`, neck `(75.02, 0.90, 1.56)`, crown `1.74`).
     - **Sub-bench 4C (`Y = -0.95`, Beat 6 CLIMAX `f=2071..2520`)**: Full 6-layer Level IV ESAPI
       test rig (`EXACT` Boolean Cordura wrap -> `Anti-Spall Polyurea` bezel -> `10 mm` **36-shard
       baked `studio_physics.shatter_mesh_voronoi` SiC ceramic plate** triggering at
       `EV["ceramic_shatter_hit"]=2178` with passive RigidBody colliders -> dwell tip-erosion
       plasma ring driven by `C.stage4c_dwell_factor_at(f)` -> flexing amber `Epoxy Bond`
       delamination seam -> `16 mm` laminated `UHMWPE` -> `8 mm` `Trauma Foam` -> `5 mm` `3D
       Spacer Mesh`, all 4 rear layers flexing synchronously with `"CatcherBulge"` driven by
       `C.stage4c_uhmwpe_bulge_m_at(f)`) + `44` hot dwell/shatter sparks!
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _EPISODE_DIR.parent.parent
for _p in (str(_SCRIPT_DIR), str(_REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import explainer_contract as C  # noqa: E402
import studio_physics  # noqa: E402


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
            except Exception:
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
    """Translucent shadow-bypassing pale impact smoke wisp shader for Beat 1C chest hit."""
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
    bsdf.inputs["Base Color"].default_value = (0.50, 0.52, 0.56, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.28

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    fade = nt.nodes.new("ShaderNodeMath")
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 0.30
    nt.links.new(inv.outputs["Value"], fade.inputs[0])

    mix_wisp = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fade.outputs["Value"], mix_wisp.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_wisp.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_wisp.inputs[2])

    # Shadow bypass so wisps never darken Operator's face or vest!
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_wisp.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_fallback_stress_wave_material() -> bpy.types.Material:
    """
    Fallback local-space `TexCoord.Object` supersonic `7,500 m/s` radial stress-wave shader
    over rich metallic-sheen golden Kevlar fibers (used only if `mats['kevlar_stress_wave']` absent).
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
    wave_rad.name = "StressWaveRadius"
    wave_rad.label = "StressWaveRadius"
    wave_rad.outputs[0].default_value = 0.0

    # Distance from expanding supersonic wave front: |r - R_wave|
    diff = nt.nodes.new("ShaderNodeMath")
    diff.operation = "SUBTRACT"
    nt.links.new(vlen.outputs["Value"], diff.inputs[0])
    nt.links.new(wave_rad.outputs[0], diff.inputs[1])

    abs_d = nt.nodes.new("ShaderNodeMath")
    abs_d.operation = "ABSOLUTE"
    nt.links.new(diff.outputs["Value"], abs_d.inputs[0])

    # Crisp glowing leading wave front ring (band half-width ~18 mm)
    ring_mr = nt.nodes.new("ShaderNodeMapRange")
    ring_mr.clamp = True
    ring_mr.interpolation_type = "SMOOTHSTEP"
    ring_mr.inputs["From Min"].default_value = 0.0
    ring_mr.inputs["From Max"].default_value = 0.022
    ring_mr.inputs["To Min"].default_value = 1.0
    ring_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_d.outputs["Value"], ring_mr.inputs["Value"])

    # Trailing energized tension zone inside R_wave (r < R_wave)
    inside_mr = nt.nodes.new("ShaderNodeMapRange")
    inside_mr.clamp = True
    inside_mr.interpolation_type = "SMOOTHSTEP"
    inside_mr.inputs["From Min"].default_value = -0.012
    inside_mr.inputs["From Max"].default_value = 0.008
    inside_mr.inputs["To Min"].default_value = 0.35
    inside_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(diff.outputs["Value"], inside_mr.inputs["Value"])

    # Gate zero glow when wave_rad <= 0.001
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
    mul_em.inputs[1].default_value = 5.4
    nt.links.new(mul_gate.outputs["Value"], mul_em.inputs[0])

    # Blend hot golden-amber interior -> electric white-cyan leading front (Blender 5.3 RGBA sockets [6],[7]!)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(ring_mr.outputs["Result"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (1.0, 0.72, 0.18, 1.0)
    mix_col.inputs[7].default_value = (0.55, 0.94, 1.0, 1.0)

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_local_accent_mats(mats: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build secondary accent shaders (stencil ink, singed entry, copper/lead, spall, plasma dwell, smoke)."""
    accent: dict[str, bpy.types.Material] = {}
    accent["stencil_ink"] = _get_mat(
        mats,
        ("tactical_stencil", "stencil_ink", "caliper_white"),
        "Explainer_Mat_TacticalStencil",
        rgba=(0.98, 0.99, 1.0, 1.0),
        metallic=0.0,
        roughness=0.76,
        emission_color=(1.0, 1.0, 1.0, 1.0),
        emission_strength=0.45,
    )
    accent["charred_entry"] = _get_mat(
        mats,
        ("charred_cordura", "gunpowder_scorch"),
        "Explainer_Mat_CharredEntry",
        rgba=(0.015, 0.014, 0.016, 1.0),
        metallic=0.05,
        roughness=0.92,
    )
    accent["copper_slug"] = _get_mat(
        mats,
        ("bullet_copper", "copper_jacket", "copper", "brass_casing"),
        "Explainer_Mat_CopperSlug",
        rgba=(0.78, 0.38, 0.16, 1.0),
        metallic=0.96,
        roughness=0.22,
        coat=0.10,
    )
    accent["lead_core"] = _get_mat(
        mats,
        ("bullet_lead", "lead_core", "lead"),
        "Explainer_Mat_LeadCore",
        rgba=(0.24, 0.25, 0.27, 1.0),
        metallic=0.88,
        roughness=0.44,
    )
    accent["steel_core"] = _get_mat(
        mats,
        ("steel_penetrator", "brushed_steel", "steel"),
        "Explainer_Mat_SteelPenetrator",
        rgba=(0.68, 0.70, 0.74, 1.0),
        metallic=0.98,
        roughness=0.18,
    )
    accent["spall_streak"] = _get_mat(
        mats,
        ("spark_amber", "spall_ember", "ar500_spall_glow"),
        "Explainer_Mat_SpallStreak",
        rgba=(1.0, 0.56, 0.12, 1.0),
        metallic=0.2,
        roughness=0.15,
        emission_color=(1.0, 0.52, 0.08, 1.0),
        emission_strength=16.0,
    )
    accent["spall_nick"] = _get_mat(
        mats,
        ("spall_nick_hazard", "hazard_red"),
        "Explainer_Mat_SpallNick",
        rgba=(0.88, 0.12, 0.06, 1.0),
        metallic=0.0,
        roughness=0.42,
        emission_color=(1.0, 0.18, 0.06, 1.0),
        emission_strength=2.6,
    )
    accent["dwell_plasma"] = _get_mat(
        mats,
        ("dwell_plasma_glow", "ceramic_dwell_glow"),
        "Explainer_Mat_DwellPlasma",
        rgba=(1.0, 0.88, 0.58, 1.0),
        metallic=0.0,
        roughness=0.10,
        emission_color=(1.0, 0.78, 0.34, 1.0),
        emission_strength=18.0,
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


def _set_visibility_window(
    obj: bpy.types.Object,
    vis_start: int,
    vis_end: int,
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """Show `obj` ONLY inside inclusive `[vis_start, vis_end]` via exact CONSTANT keyframes."""
    s = max(1, int(vis_start))
    e = min(int(total_frames), int(vis_end))
    for dp in ("hide_viewport", "hide_render"):
        if s > 1:
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=1)
            obj.keyframe_insert(data_path=dp, frame=s - 1)
        setattr(obj, dp, False)
        obj.keyframe_insert(data_path=dp, frame=s)
        if e < total_frames:
            obj.keyframe_insert(data_path=dp, frame=e)
            setattr(obj, dp, True)
            obj.keyframe_insert(data_path=dp, frame=e + 1)
    _set_fcurve_interpolation(obj, "CONSTANT", ("hide_viewport", "hide_render"))


def _keyframe_shader_value(node_or_socket: Any, frame: int, val: float) -> bool:
    """Safely keyframe a shader Value node, Float socket, or Wave/MapRange input."""
    if node_or_socket is None:
        return False
    try:
        if hasattr(node_or_socket, "default_value") and hasattr(node_or_socket, "keyframe_insert"):
            node_or_socket.default_value = float(val)
            node_or_socket.keyframe_insert(data_path="default_value", frame=int(frame))
            return True
        if getattr(node_or_socket, "type", "") == "VALUE" and len(node_or_socket.outputs) > 0:
            sock = node_or_socket.outputs[0]
            sock.default_value = float(val)
            sock.keyframe_insert(data_path="default_value", frame=int(frame))
            return True
        inputs = getattr(node_or_socket, "inputs", None)
        if inputs is not None:
            for nm in ("Value", "Radius", "Phase Offset", "Phase", "Fac", "W"):
                if nm in inputs:
                    sock = inputs[nm]
                    sock.default_value = float(val)
                    sock.keyframe_insert(data_path="default_value", frame=int(frame))
                    return True
    except Exception:
        pass
    return False


def _find_stress_wave_nodes(
    mats: dict[str, Any],
    mat_stress_wave: bpy.types.Material,
) -> list[Any]:
    """Locate any shader Value node / socket driving the radial stress-wave radius in `kevlar_stress_wave`."""
    found: list[Any] = []
    seen_ids: set[int] = set()
    for key in (
        "stress_wave_radius_node",
        "kevlar_stress_wave_radius_node",
        "kevlar_wave_radius_node",
        "wave_radius_node",
        "stress_wave_node",
    ):
        nd = mats.get(key)
        if nd is not None and id(nd) not in seen_ids:
            found.append(nd)
            seen_ids.add(id(nd))

    nt = getattr(mat_stress_wave, "node_tree", None)
    if nt is not None:
        for nd in nt.nodes:
            if nd.type == "VALUE":
                tag = f"{nd.name} {nd.label}".lower()
                if any(bad in tag for bad in ("intensity", "strength", "gate", "alpha", "width")):
                    continue
                if any(tok in tag for tok in ("radius", "front", "expand")):
                    if id(nd) not in seen_ids:
                        found.append(nd)
                        seen_ids.add(id(nd))
    return found


def _create_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = 0.05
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
    for f in faces:
        if f.is_valid:
            f.material_index = int(mat_idx)
            f.smooth = bool(smooth)
    return faces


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
    Zero gimbal-lock twists, safe tuple radii handling, ultra-fast bmesh batching for 250+ Kevlar splines!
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


def _add_sapi_plate_bmesh(
    bm: bmesh.types.BMesh,
    width_y: float = 0.22,
    height_z: float = 0.26,
    thickness_x: float = 0.010,
    corner_cut: float = 0.044,
    bevel: float = 0.0015,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    face_mat_idx: int = 0,
    edge_mat_idx: int | None = None,
    smooth: bool = False,
) -> list[bmesh.types.BMFace]:
    """
    Build an authentic beveled NIJ/SAPI shooter-cut ballistic plate centered at `center`
    with face normal along X (thickness along X, width along Y, height along Z).
    Supports separate `face_mat_idx` and `edge_mat_idx` for laminated 30-ply / Dyneema edges!
    """
    cx, cy, cz = center
    hy = width_y * 0.5
    hz = height_z * 0.5
    hx = thickness_x * 0.5
    cc = min(corner_cut, hy * 0.6, hz * 0.4)
    e_mat = face_mat_idx if edge_mat_idx is None else int(edge_mat_idx)

    poly_yz = [
        (-hy, -hz),
        (+hy, -hz),
        (+hy, +hz - cc),
        (+hy - cc, +hz),
        (-hy + cc, +hz),
        (-hy, +hz - cc),
    ]

    front_v = [bm.verts.new((cx - hx, cy + py, cz + pz)) for py, pz in poly_yz]
    back_v = [bm.verts.new((cx + hx, cy + py, cz + pz)) for py, pz in poly_yz]

    f_front = bm.faces.new(list(reversed(front_v)))
    f_back = bm.faces.new(back_v)
    f_front.material_index = int(face_mat_idx)
    f_back.material_index = int(face_mat_idx)
    side_faces: list[bmesh.types.BMFace] = []

    nv = len(poly_yz)
    for i in range(nv):
        j = (i + 1) % nv
        fs = bm.faces.new((front_v[i], front_v[j], back_v[j], back_v[i]))
        fs.material_index = e_mat
        side_faces.append(fs)

    created_faces: list[bmesh.types.BMFace] = [f_front, f_back] + side_faces
    vset = set(front_v) | set(back_v)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bevel > 0.0 and edges:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=float(bevel),
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for bf in bev.get("faces", []):
            if bf.is_valid:
                bf.material_index = e_mat
                created_faces.append(bf)

    for f in created_faces:
        if f.is_valid:
            f.smooth = bool(smooth)
    return created_faces


def _add_mushroomed_9mm_bmesh(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    copper_mat_idx: int = 0,
    lead_mat_idx: int = 1,
    radius_m: float = 0.0098,
    thickness_m: float = 0.0054,
    seed: int = 77,
) -> None:
    """Build a detailed flattened mushroomed copper-jacket pancake with scalloped petals + exposed core."""
    rng = random.Random(seed)
    cx, cy, cz = center
    rings = 5
    segs = 24
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for r_i in range(rings + 1):
        t = r_i / float(rings)
        ring: list[bmesh.types.BMVert] = []
        for s_i in range(segs):
            ang = math.tau * s_i / float(segs)
            petal = 1.0 + 0.16 * math.sin(ang * 6.0 + 0.35) * (t ** 1.5) + rng.uniform(-0.025, 0.025) * t
            rad = max(0.0005, radius_m * t * petal)
            x_off = thickness_m * (0.45 * (1.0 - t * t) - 0.32 * (t ** 2.6) * (0.7 + 0.3 * math.cos(ang * 6.0)))
            ring.append(bm.verts.new((cx + x_off, cy + rad * math.cos(ang), cz + rad * math.sin(ang))))
        ring_verts.append(ring)

    rear_r = radius_m * 0.48
    rear_ring = [
        bm.verts.new(
            (
                cx - thickness_m * 0.72,
                cy + rear_r * math.cos(math.tau * s / segs),
                cz + rear_r * math.sin(math.tau * s / segs),
            )
        )
        for s in range(segs)
    ]

    for r_i in range(rings):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = lead_mat_idx if r_i < 2 else copper_mat_idx
            f.smooth = True

    outer = ring_verts[-1]
    for s in range(segs):
        sn = (s + 1) % segs
        f = bm.faces.new((outer[s], rear_ring[s], rear_ring[sn], outer[sn]))
        f.material_index = copper_mat_idx
        f.smooth = True

    try:
        fc_front = bm.faces.new(ring_verts[0])
        fc_front.material_index = lead_mat_idx
        fc_front.smooth = True
    except ValueError:
        pass
    try:
        fc_rear = bm.faces.new(list(reversed(rear_ring)))
        fc_rear.material_index = copper_mat_idx
        fc_rear.smooth = False
    except ValueError:
        pass


def _add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos: tuple[float, float, float],
    axis: str = "X",
    radius: float = 0.0045,
    height: float = 0.0040,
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
        radius2=radius * 0.94,
        depth=height,
        matrix=mat,
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _add_masked_slit_slab_bmesh(
    bm: bmesh.types.BMesh,
    x_front: float,
    x_back: float,
    ys: list[float],
    zs: list[float],
    face_mat_idx: int = 0,
    edge_mat_idx: int = 0,
    cell_active: Callable[[float, float], bool] | None = None,
    slit_i: int | None = None,
    slit_z_half: float = 0.0,
    slit_gap_half: float = 0.00018,
    smooth_faces: bool = True,
    smooth_edges: bool = False,
) -> list[bmesh.types.BMVert]:
    """Build a watertight subdivided slab spanning `[x_front, x_back]` over `ys x zs` with optional cutout/slit."""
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

    v_front: dict[tuple[int, int, int], bmesh.types.BMVert] = {}
    v_back: dict[tuple[int, int, int], bmesh.types.BMVert] = {}
    created_verts: list[bmesh.types.BMVert] = []

    def _side_for(j_idx: int, i_idx: int, is_right_cell: bool) -> int:
        if slit_i is not None and i_idx == slit_i and slit_z_half > 0.0 and abs(zs[j_idx]) < slit_z_half:
            return 1 if is_right_cell else 0
        return 0

    def _get_pair(j_idx: int, i_idx: int, side: int) -> tuple[bmesh.types.BMVert, bmesh.types.BMVert]:
        key = (j_idx, i_idx, side)
        if key not in v_front:
            yv = ys[i_idx]
            if slit_i is not None and i_idx == slit_i and slit_z_half > 0.0 and abs(zs[j_idx]) < slit_z_half:
                yv = ys[i_idx] + (slit_gap_half if side == 1 else -slit_gap_half)
            zv = zs[j_idx]
            vf = bm.verts.new((x_front, yv, zv))
            vb = bm.verts.new((x_back, yv, zv))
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
        in_slit_seg = (
            slit_i is not None
            and slit_z_half > 0.0
            and (abs(zs[j]) < slit_z_half or abs(zs[j + 1]) < slit_z_half)
        )
        for i in range(ny):
            if not active[j][i]:
                continue
            s_lo = _side_for(j, i, True)
            s_hi = _side_for(j + 1, i, True)
            f00, b00 = _get_pair(j, i, s_lo)
            f01, b01 = _get_pair(j, i + 1, 0)
            f11, b11 = _get_pair(j + 1, i + 1, 0)
            f10, b10 = _get_pair(j + 1, i, s_hi)

            _safe_face((f00, f10, f11, f01), face_mat_idx, smooth_faces)
            _safe_face((b00, b01, b11, b10), face_mat_idx, smooth_faces)

            if i == 0 or not active[j][i - 1] or (in_slit_seg and i == slit_i):
                _safe_face((f00, b00, b10, f10), edge_mat_idx, smooth_edges)
            if i + 1 == ny or not active[j][i + 1] or (in_slit_seg and i + 1 == slit_i):
                _safe_face((f01, f11, b11, b01), edge_mat_idx, smooth_edges)
            if j == 0 or not active[j - 1][i]:
                _safe_face((f00, f01, b01, b00), edge_mat_idx, smooth_edges)
            if j + 1 == nz or not active[j + 1][i]:
                _safe_face((f10, b10, b11, f11), edge_mat_idx, smooth_edges)

    return created_verts


def _create_3d_woven_kevlar_panel(
    name: str,
    col: bpy.types.Collection,
    mat_kevlar: bpy.types.Material,
    center_local: tuple[float, float, float],
    width_y: float,
    height_z: float,
    n_plies: int = 3,
    n_warp_per_ply: int = 42,
    n_weft_per_ply: int = 42,
    strand_radius: float = 0.00135,
    ply_spacing_x: float = 0.0058,
    longitudinal_segs: int = 20,
    parent: bpy.types.Object | None = None,
    y_min_clip: float | None = None,
) -> tuple[bpy.types.Object, int]:
    """
    Build a high-precision multi-ply interlocking 3D golden Kevlar woven aramid mesh (ZERO alpha cards!).
    Optional `y_min_clip` trims strands cleanly at `Y >= y_min_clip` for razor-sharp Beat 4 side cutaways!
    Returns `(obj, strand_count)`.
    """
    bm = bmesh.new()
    hy = width_y * 0.5
    hz = height_z * 0.5
    crimp_amp = strand_radius * 0.72
    strand_count = 0

    for ply in range(n_plies):
        x_base = ply * ply_spacing_x
        phase_shift = ply * math.pi * 0.5

        # 1. Warp strands (running vertically along Z, spaced across Y)
        for i in range(n_warp_per_ply):
            ty = (i + 0.5) / float(n_warp_per_ply)
            y_pos = -hy + ty * width_y
            if y_min_clip is not None and y_pos < y_min_clip:
                continue
            pts: list[Vector] = []
            for s in range(longitudinal_segs + 1):
                tz = s / float(longitudinal_segs)
                z_pos = -hz + tz * height_z
                undul = math.sin(tz * n_weft_per_ply * math.pi + i * math.pi + phase_shift) * crimp_amp
                pts.append(Vector((x_base + undul, y_pos, z_pos)))
            _add_tube_along_points(
                bm,
                pts,
                radii=strand_radius,
                sides=6,
                mat_idx=0,
                cap_ends=False,
                smooth=True,
                up_hint=Vector((1.0, 0.0, 0.0)),
            )
            strand_count += 1

        # 2. Weft strands (running horizontally along Y, spaced across Z)
        y_lo = max(-hy, y_min_clip) if y_min_clip is not None else -hy
        y_hi = +hy
        if y_hi > y_lo + 1e-4:
            for j in range(n_weft_per_ply):
                tz = (j + 0.5) / float(n_weft_per_ply)
                z_pos = -hz + tz * height_z
                pts = []
                for s in range(longitudinal_segs + 1):
                    u = s / float(longitudinal_segs)
                    y_pos = y_lo + u * (y_hi - y_lo)
                    ty_full = (y_pos + hy) / width_y
                    undul = -math.sin(ty_full * n_warp_per_ply * math.pi + j * math.pi + phase_shift) * crimp_amp
                    pts.append(Vector((x_base + undul, y_pos, z_pos)))
                _add_tube_along_points(
                    bm,
                    pts,
                    radii=strand_radius,
                    sides=6,
                    mat_idx=0,
                    cap_ends=bool(y_min_clip is not None),
                    smooth=True,
                    up_hint=Vector((1.0, 0.0, 0.0)),
                )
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
    return obj, strand_count


def _build_subdivided_sapi_slab(
    name: str,
    col: bpy.types.Collection,
    mat_face: bpy.types.Material,
    location: tuple[float, float, float],
    width_y: float = 0.22,
    height_z: float = 0.26,
    thickness_x: float = 0.016,
    corner_cut: float = 0.044,
    mat_edge: bpy.types.Material | None = None,
    parent: bpy.types.Object | None = None,
    ny: int = 20,
    nz: int = 24,
) -> bpy.types.Object:
    """
    Build a dense subdivided shooter-cut slab so `"CatcherBulge"` forms a silky-smooth
    spherical bulge with distinct laminated strata along its perimeter edges!
    """
    bm = bmesh.new()
    hy = width_y * 0.5
    hz = height_z * 0.5
    hx = thickness_x * 0.5
    edge_mat_idx = 1 if mat_edge is not None else 0

    def _y_limit(z_val: float) -> float:
        top_cut_z = hz - corner_cut
        if z_val > top_cut_z:
            return max(0.02, hy - (z_val - top_cut_z))
        return hy

    f_grid: list[list[bmesh.types.BMVert]] = []
    b_grid: list[list[bmesh.types.BMVert]] = []
    for j in range(nz + 1):
        tz = j / float(nz)
        z = -hz + tz * height_z
        yl = _y_limit(z)
        row_f: list[bmesh.types.BMVert] = []
        row_b: list[bmesh.types.BMVert] = []
        for i in range(ny + 1):
            ty = (i / float(ny)) * 2.0 - 1.0
            y = ty * yl
            row_f.append(bm.verts.new((-hx, y, z)))
            row_b.append(bm.verts.new((+hx, y, z)))
        f_grid.append(row_f)
        b_grid.append(row_b)

    for j in range(nz):
        for i in range(ny):
            ff = bm.faces.new((f_grid[j][i + 1], f_grid[j][i], f_grid[j + 1][i], f_grid[j + 1][i + 1]))
            ff.material_index = 0
            ff.smooth = True
            fb = bm.faces.new((b_grid[j][i], b_grid[j][i + 1], b_grid[j + 1][i + 1], b_grid[j + 1][i]))
            fb.material_index = 0
            fb.smooth = True

    for i in range(ny):
        bm.faces.new((f_grid[0][i], f_grid[0][i + 1], b_grid[0][i + 1], b_grid[0][i])).material_index = edge_mat_idx
        bm.faces.new((b_grid[nz][i], b_grid[nz][i + 1], f_grid[nz][i + 1], f_grid[nz][i])).material_index = edge_mat_idx
    for j in range(nz):
        bm.faces.new((b_grid[j][0], b_grid[j + 1][0], f_grid[j + 1][0], f_grid[j][0])).material_index = edge_mat_idx
        bm.faces.new((f_grid[j][ny], f_grid[j + 1][ny], b_grid[j + 1][ny], b_grid[j][ny])).material_index = edge_mat_idx

    mat_list = [mat_face, mat_edge] if mat_edge is not None else [mat_face]
    return _finalize_bmesh(
        name,
        bm,
        mat_list,
        col,
        location=location,
        parent=parent,
        smooth=True,
        shadow=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1. Stage 1 & 7 — SWAT 7-Layer Jet-Black MOLLE Plate Carrier + Beat 7 Cracked Plate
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


def _build_stage1_swat_vest_and_beat7_plate(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 1 & 7 SWAT Tactical 7-Layer Jet-Black MOLLE Plate Carrier (`Officer_Vest_Root`)
    anchored cleanly to `(C.OPERATOR_POS[0] + recoil, 0.0, 1.35)` with `yaw = C.OPERATOR_YAW_DEG (-90 deg)`
    + Beat 7 survivor cracked SiC Level IV plate (`Beat7_Cracked_Plate`) held in Operator's hands.
    """
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.025, 0.027, 0.032, 1.0), 0.0, 0.82)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.018, 0.020, 0.024, 1.0), 0.05, 0.42)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_sic = _get_mat(mats, "sic_ceramic", "Fallback_SiC", (0.055, 0.060, 0.068, 1.0), 0.14, 0.24, coat=0.25)
    mat_frac = _get_mat(mats, "sic_fracture_core", "Fallback_SiCFrac", (0.50, 0.54, 0.60, 1.0), 0.35, 0.16, coat=0.45)
    mat_spacer = _resolve_layer_mat(mats, "spacer_mesh_3d", mat_polymer)
    mat_ripstop = _resolve_layer_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), mat_polymer)
    mat_trauma_foam = _resolve_layer_mat(mats, ("trauma_foam", "eva_trauma_foam"), mat_polymer)

    bx = float(C.OPERATOR_POS[0])
    by = float(C.OPERATOR_POS[1])
    bz = float(C.OPERATOR_CHEST_WORLD[2])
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

    # 2. Heavy Ballistic Seam Binding Piping (`ripstop_sleeve`)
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
                hw_a = hx_ref + ((panel_top_w * 0.5) - hx_ref) * C.smoothstep((tz_a - 0.64) / 0.36) if tz_a > 0.64 else hx_ref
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

        for sz in (-0.158, -0.098, -0.038):
            _add_contoured_cummerbund_wrap(
                bm_vest, side, -0.132, +0.120, 0.192, 0.2335, 0.0052, sz - 0.0125, sz + 0.0125, sz + 0.0125, mat_idx=1
            )

        _add_beveled_box(
            bm_vest, (0.020, 0.052, 0.072), (side * 0.203, -0.128, -0.098), 0.0035, 2, 1, False, side * math.radians(-22.0)
        )
        _add_beveled_box(
            bm_vest, (0.012, 0.022, 0.032), (side * 0.216, -0.136, -0.098), 0.0022, 2, 1, False, side * math.radians(-22.0)
        )

        # Broad Shoulder Pads + 3D Spacer Mesh Cushion + Polymer Load Strap + Front D-Ring Buckle
        _add_contoured_shoulder_pad(bm_vest, side, -0.175, +0.162, +0.188, +0.230, 0.028, 0.050, 0.084, mat_idx=0)
        _add_contoured_shoulder_pad(bm_vest, side, -0.168, +0.155, +0.184, +0.2255, 0.0068, 0.048, 0.086, mat_idx=2)
        _add_contoured_shoulder_pad(bm_vest, side, -0.178, +0.165, +0.214, +0.256, 0.0055, 0.070, 0.044, mat_idx=1)

        sh_x = side * 0.095
        sh_curve = front_curve * ((sh_x / hx_ref) ** 2)
        sh_slope = math.atan2(2.0 * front_curve * sh_x / (hx_ref * hx_ref), 1.0)
        _add_beveled_box(bm_vest, (0.052, 0.016, 0.030), (sh_x, -0.191 + sh_curve, +0.186), 0.0028, 2, 1, False, sh_slope)
        _add_beveled_box(bm_vest, (0.036, 0.010, 0.012), (sh_x, -0.197 + sh_curve, +0.174), 0.0020, 2, 1, False, sh_slope)

    vest_mesh_obj = _finalize_bmesh(
        "Officer_Tactical_Carrier",
        bm_vest,
        [mat_cordura, mat_polymer, mat_spacer, mat_ripstop],
        col,
        parent=vest_root,
        smooth=False,
        shadow=True,
    )

    # 6. Bold Pure-White `"SWAT"` Tactical Chest Velcro Stencil
    stencil_curve = bpy.data.curves.new("Officer_Vest_SWAT_Stencil_Curve", type="FONT")
    stencil_curve.body = "SWAT"
    if bold_font is not None:
        stencil_curve.font = bold_font
    stencil_curve.size = 0.036
    stencil_curve.space_character = 1.12
    stencil_curve.align_x = "CENTER"
    stencil_curve.align_y = "CENTER"
    stencil_curve.extrude = 0.0012
    stencil_curve.bevel_depth = 0.00028
    stencil_curve.bevel_resolution = 1
    stencil_curve.materials.append(accent["stencil_ink"])

    stencil_obj = bpy.data.objects.new("Officer_Vest_SWAT_Stencil", stencil_curve)
    stencil_obj.location = (0.0, -0.1960, +0.108)
    stencil_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    stencil_obj.parent = vest_root
    if hasattr(stencil_obj, "visible_shadow"):
        stencil_obj.visible_shadow = False
    col.objects.link(stencil_obj)

    # 7. Torn Multi-Layer `f=204` Chest Impact Crater (`cordura_1000d` -> `ripstop_sleeve` -> `kevlar_gold` -> `trauma_foam`)
    hit_9mm = C.EV["vest_hit_9mm"]  # 204
    crater_root = _create_empty(
        "Officer_Impact_Crater_Root",
        col,
        location=(0.0, -0.1888, 0.0),  # Dead center at World Z = 1.35!
        parent=vest_root,
    )
    bm_crater = bmesh.new()
    # Slots: 0=charred_entry, 1=cordura_1000d, 2=ripstop_sleeve, 3=kevlar_gold, 4=trauma_foam, 5=lead_core
    c_segs = 24
    c_rings = [
        (0.0028, +0.0084, 5),
        (0.0074, +0.0072, 4),
        (0.0118, +0.0044, 3),
        (0.0162, +0.0012, 2),
        (0.0212, -0.0036, 1),
        (0.0315, +0.0007, 0),
    ]
    cr_ring_verts: list[list[bmesh.types.BMVert]] = []
    rng_cr = random.Random(204)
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
        fc.material_index = 5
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
        v_tip = bm_crater.verts.new((r2 * math.cos(a_mid), -0.0086 - rng_cr.uniform(0.0, 0.0025), r2 * math.sin(a_mid)))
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

    # 6 Strained Golden Kevlar Weave Bridges + 42 Curled Frayed Golden/Black Yarns
    for b_i in range(6):
        ang = math.pi * b_i / 6.0 + 0.18
        off = rng_cr.uniform(-0.0038, 0.0038)
        ca, sa = math.cos(ang), math.sin(ang)
        p_st = Vector((-0.0115 * ca - off * sa, +0.0046, -0.0115 * sa + off * ca))
        p_md = Vector((-off * sa, +0.0062, +off * ca))
        p_en = Vector((+0.0115 * ca - off * sa, +0.0046, +0.0115 * sa + off * ca))
        _add_tube_along_points(bm_crater, [p_st, p_md, p_en], radii=0.00075, sides=4, mat_idx=3, cap_ends=True, smooth=True)

    for idx in range(42):
        ang = math.tau * idx / 42.0 + rng_cr.uniform(-0.10, 0.10)
        is_kev = (idx % 7 < 4)
        base_r = 0.0092 if is_kev else 0.0145
        length = rng_cr.uniform(0.014, 0.025) if is_kev else rng_cr.uniform(0.012, 0.024)
        curl = rng_cr.uniform(0.004, 0.010)
        pts = []
        for s in range(6):
            t = s / 5.0
            rad_s = base_r + length * t * (0.64 if is_kev else 0.72)
            y_s = (+0.0022 if is_kev else -0.0022) - (length * t * (0.58 if is_kev else 0.52)) + curl * math.sin(t * math.pi * 1.45)
            swirl = ang + 0.35 * t * (1.0 if idx % 2 == 0 else -1.0)
            pts.append(Vector((rad_s * math.cos(swirl), y_s, rad_s * math.sin(swirl))))
        rads = [(0.00105 if is_kev else 0.00090) * (1.0 - 0.52 * (s / 5.0)) for s in range(6)]
        _add_tube_along_points(bm_crater, pts, radii=rads, sides=5, mat_idx=3 if is_kev else 1, cap_ends=True, smooth=True)

    crater_obj = _finalize_bmesh(
        "Officer_Vest_ImpactCrater",
        bm_crater,
        [accent["charred_entry"], mat_cordura, mat_ripstop, mat_kevlar, mat_trauma_foam, accent["lead_core"]],
        col,
        parent=crater_root,
        smooth=True,
        shadow=False,
    )
    # Visible from f=204 through Beat 7A (hidden cleanly at f=2698..2700 for exact Frame-1 loop parity!)
    _set_visibility_window(crater_obj, hit_9mm, total_frames - 2, total_frames)

    # 3 Rising Translucent Smoke Wisps (`f=204..300`)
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
                        0.009 * math.sin(ang) * t + (w_i - 1) * 0.005,
                        -0.014 - 0.018 * t,
                        0.008 + 0.095 * t,
                    )
                )
            )
        w_rads = [0.003 + 0.012 * math.sin(math.pi * (s / 9.0)) for s in range(10)]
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
        _set_visibility_window(sm_obj, hit_9mm, 300, total_frames)
        for f in range(hit_9mm, 301, 6):
            dt = (f - hit_9mm) / float(300 - hit_9mm)
            sc = 0.25 + 1.35 * C.smoothstep(dt * 1.4)
            sm_obj.location = (0.0, -0.006 * dt, 0.068 * dt)
            sm_obj.scale = (sc, sc, sc)
            sm_obj.keyframe_insert(data_path="location", frame=f)
            sm_obj.keyframe_insert(data_path="scale", frame=f)
        smoke_objs.append(sm_obj)

    # Animate `Officer_Vest_Root` locked 100% to `C.operator_recoil_m_at(f)` + Beat 1C chest pitch & Beat 7 survivor turn
    sample_frames = sorted(
        set(
            [1, 140, 200, 202, 203, 204, 299, 300, 301, 2520, 2521, 2560, 2640, total_frames]
            + list(range(204, 285, 2))
            + list(range(285, 301, 5))
            + list(range(2521, 2701, 12))
        )
    )
    for f in sample_frames:
        rx = C.operator_recoil_m_at(f)
        recoil_norm = rx / 0.068
        pitch_deg = -3.4 * recoil_norm
        yaw_off_deg = 2.0 * recoil_norm
        if f >= C.EV["finale_cut"]:
            u_turn = C.smootherstep((f - float(C.EV["plate_tilt"])) / 35.0) * (1.0 - C.smootherstep((f - 2645.0) / 45.0))
            yaw_off_deg = 1.5 + 2.2 * u_turn
        vest_root.location = (bx + rx, by, bz)
        vest_root.rotation_euler = (math.radians(pitch_deg), 0.0, math.radians(C.OPERATOR_YAW_DEG + yaw_off_deg))
        vest_root.keyframe_insert(data_path="location", frame=f)
        vest_root.keyframe_insert(data_path="rotation_euler", frame=f)

    # 8. Beat 7 Survivor Cracked Level IV SiC Ceramic Plate (`Beat7_Cracked_Plate`)
    bm_p7 = bmesh.new()
    # Slots: 0=sic_ceramic, 1=sic_fracture_core, 2=copper_slug, 3=steel_core
    _add_sapi_plate_bmesh(
        bm_p7,
        width_y=0.23,
        height_z=0.28,
        thickness_x=0.016,
        corner_cut=0.048,
        bevel=0.0022,
        center=(0.0, 0.0, 0.0),
        face_mat_idx=0,
        edge_mat_idx=0,
        smooth=False,
    )

    rng_p7 = random.Random(707)
    imp_y, imp_z = 0.005, 0.014
    front_x = -0.0082
    n_rays = 14
    for r_idx in range(n_rays):
        base_ang = math.tau * r_idx / float(n_rays) + rng_p7.uniform(-0.14, 0.14)
        ray_len = rng_p7.uniform(0.062, 0.112)
        pts = []
        rads = []
        for s in range(9):
            t = s / 8.0
            rad_s = 0.008 + ray_len * t
            ang_j = base_ang + rng_p7.uniform(-0.08, 0.08) * t
            py = max(-0.106, min(0.106, imp_y + rad_s * math.cos(ang_j)))
            pz = max(-0.128, min(0.122, imp_z + rad_s * math.sin(ang_j)))
            if abs(py) + max(0.0, pz - 0.082) > 0.116:
                break
            pts.append(Vector((front_x - 0.0005 * (1.0 - 0.4 * t), py, pz)))
            rads.append(0.0017 * (1.0 - 0.58 * t))
        if len(pts) >= 2:
            _add_tube_along_points(bm_p7, pts, radii=rads, sides=5, mat_idx=1, cap_ends=True, smooth=False)

    for ring_rad in (0.030, 0.058):
        ring_pts: list[Vector] = []
        n_seg = 18
        for s in range(n_seg + 1):
            ang = math.tau * (s % n_seg) / float(n_seg)
            rr = ring_rad * (1.0 + 0.10 * math.sin(ang * 5.0 + ring_rad * 42.0))
            ring_pts.append(Vector((front_x - 0.0004, imp_y + rr * math.cos(ang), imp_z + rr * math.sin(ang))))
        _add_tube_along_points(bm_p7, ring_pts, radii=0.0011, sides=4, mat_idx=1, cap_ends=False, smooth=False)

    crater_pts = [
        Vector((front_x - 0.0007, imp_y + 0.014 * math.cos(math.tau * s / 14), imp_z + 0.014 * math.sin(math.tau * s / 14)))
        for s in range(15)
    ]
    _add_tube_along_points(bm_p7, crater_pts, radii=0.0032, sides=5, mat_idx=1, cap_ends=False, smooth=False)

    # Embedded flattened copper jacket + crushed hardened steel penetrator core
    _add_mushroomed_9mm_bmesh(
        bm_p7,
        center=(front_x - 0.0018, imp_y, imp_z),
        copper_mat_idx=2,
        lead_mat_idx=3,
        radius_m=0.0102,
        thickness_m=0.0052,
        seed=717,
    )

    # Orient local strike face +38 deg toward Beat 7 camera while pinning lower rim cleanly in hands
    bmesh.ops.transform(
        bm_p7,
        matrix=Matrix.Translation(Vector((-0.042, 0.0, 0.0))) @ Matrix.Rotation(math.radians(38.0), 4, "Z"),
        verts=bm_p7.verts[:],
    )

    beat7_plate = _finalize_bmesh(
        "Beat7_Cracked_Plate",
        bm_p7,
        [mat_sic, mat_frac, accent["copper_slug"], accent["steel_core"]],
        col,
        location=C.OPERATOR_PLATE_HOLD_WORLD,
        rotation=(math.radians(5.0), math.radians(-8.0), math.radians(-22.0)),
        parent=root,
        smooth=False,
        shadow=True,
    )
    # Visible across Beat 7A hold & opening of whip pan (hidden at f=2698..2700 for exact Frame-1 loop!)
    _set_visibility_window(beat7_plate, C.EV["finale_cut"], total_frames - 2, total_frames)

    px0, py0, pz0 = C.OPERATOR_PLATE_HOLD_WORLD
    f_tilt = float(C.EV["plate_tilt"])  # 2560
    for f in sorted(set([2521, 2540, 2560, 2592, 2620, 2640, 2680] + list(range(2540, 2645, 4)))):
        ff = float(f)
        u_tilt = C.smootherstep((ff - 2540.0) / ((f_tilt + 32.0) - 2540.0))
        sway_p = math.sin((ff - f_tilt) * 0.045) * u_tilt
        beat7_plate.location = (
            px0 - 0.018 * u_tilt,
            py0 - 0.014 * u_tilt,
            pz0 + 0.034 * u_tilt + 0.005 * sway_p,
        )
        beat7_plate.rotation_euler = (
            math.radians(6.0 + 4.0 * sway_p),
            math.radians(-8.0 + 14.0 * u_tilt),
            math.radians(-22.0 + 18.0 * u_tilt + 3.0 * sway_p),
        )
        beat7_plate.keyframe_insert(data_path="location", frame=f)
        beat7_plate.keyframe_insert(data_path="rotation_euler", frame=f)

    return {
        "officer_vest_root": vest_root,
        "officer_carrier_mesh": vest_mesh_obj,
        "officer_impact_crater": crater_obj,
        "officer_impact_smoke": smoke_objs,
        "beat7_cracked_plate": beat7_plate,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Stage 2 (`X = 25.0 m`, Beat 2 `f = 301..720`) — EXPLODED 7-LAYER FLOATING CUTAWAY
# ─────────────────────────────────────────────────────────────────────────────

def _make_rim_bracket_mat(
    layer_key: str,
    base_caliper_mat: bpy.types.Material,
) -> tuple[bpy.types.Material, Any]:
    """Create a per-layer emissive diegetic rim bracket material returning `(mat, strength_socket)`."""
    name = f"Stage2_RimGlow_{layer_key}"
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

    # Warm amber-gold highlight for Kevlar/SiC, crisp surgical ice-white for outer/inner layers
    glow_rgba = (
        (1.0, 0.76, 0.24, 1.0)
        if layer_key in ("kevlar_30ply", "sic_ceramic")
        else (0.92, 0.97, 1.0, 1.0)
    )
    bsdf.inputs["Base Color"].default_value = glow_rgba
    bsdf.inputs["Roughness"].default_value = 0.22
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = glow_rgba
    strength_sock = bsdf.inputs.get("Emission Strength")
    if strength_sock is not None:
        strength_sock.default_value = 0.22
    return mat, strength_sock


def _add_layer_rim_brackets_bmesh(
    bm: bmesh.types.BMesh,
    width_y: float = 0.224,
    height_z: float = 0.264,
    corner_cut: float = 0.044,
    rad: float = 0.0014,
    mat_idx: int = 0,
) -> None:
    """Build sleek precision corner & top-bevel glowing rim brackets framing a floating shooter-cut layer."""
    hy = width_y * 0.5 + 0.0045
    hz = height_z * 0.5 + 0.0045
    cc = corner_cut
    leg = 0.028

    # Lower-left (-Y, -Z) & lower-right (+Y, -Z) L-brackets
    for sy in (-1.0, 1.0):
        pts_bot = [
            Vector((0.0, sy * (hy - leg), -hz)),
            Vector((0.0, sy * hy, -hz)),
            Vector((0.0, sy * hy, -hz + leg)),
        ]
        _add_tube_along_points(bm, pts_bot, radii=rad, sides=6, mat_idx=mat_idx, cap_ends=True, smooth=True)

        # Upper shooters-cut chevron corner bracket tracing the 45-deg shoulder chamfer!
        pts_top = [
            Vector((0.0, sy * hy, hz - cc - 0.018)),
            Vector((0.0, sy * hy, hz - cc)),
            Vector((0.0, sy * (hy - cc), hz)),
            Vector((0.0, sy * (hy - cc - 0.018), hz)),
        ]
        _add_tube_along_points(bm, pts_top, radii=rad, sides=6, mat_idx=mat_idx, cap_ends=True, smooth=True)


def _build_stage2_exploded_seven_layers(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 2 (`STAGE2_ORIGIN = (25.00, 0.00, 1.35)`, Beat 2 `f=301..720`):
    All **7 real shooter-cut ballistic layers** (`0.22m x 0.26m`) floating and gliding smoothly apart
    via `C.stage2_layer_x_offsets_at(f)` with sequential glowing edge-highlight brackets driven by
    `C.stage2_layer_highlight_at(f)`.
    """
    sx, sy, sz = C.STAGE2_ORIGIN
    stage_root = _create_empty("Stage2_Exploded7Layers_Root", col, location=(sx, sy, sz), parent=root)

    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.025, 0.028, 0.034, 1.0), 0.0, 0.82)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.018, 0.020, 0.024, 1.0), 0.05, 0.42)
    mat_ripstop = _get_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), "Fallback_RipstopTPU", (0.07, 0.09, 0.11, 1.0), 0.04, 0.26, coat=0.35)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_kevlar_edge = _resolve_layer_mat(mats, "kevlar_laminate_edge", mat_kevlar)
    mat_uhmwpe = _get_mat(mats, ("uhmwpe_backer", "uhmwpe_dyneema"), "Fallback_UHMWPE", (0.78, 0.88, 0.92, 1.0), 0.0, 0.40, coat=0.16)
    mat_uhmwpe_edge = _resolve_layer_mat(mats, "uhmwpe_laminate_edge", mat_uhmwpe)
    mat_sic = _get_mat(mats, "sic_ceramic", "Fallback_SiC", (0.052, 0.056, 0.064, 1.0), 0.16, 0.26, coat=0.22)
    mat_antispall = _get_mat(mats, "antispall_coat", "Fallback_AntiSpall", (0.026, 0.030, 0.030, 1.0), 0.0, 0.66)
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

    w_y = 0.220
    h_z = 0.260
    cc = 0.044

    layer_roots: dict[str, bpy.types.Object] = {}
    bracket_socks: dict[str, Any] = {}

    for key in C.LAYER_ORDER:
        spec = C.SEVEN_LAYERS[key]
        l_root = _create_empty(
            f"Stage2_Layer{spec['index']}_{key}_Root",
            col,
            location=(float(spec["assembled_x"]), 0.0, 0.0),
            parent=stage_root,
        )
        bm = bmesh.new()
        mat_slots: list[bpy.types.Material] = []

        if key == "cordura_1000d":
            # Layer 1: Outer MOLLE carrier shell with stitching & 3 sculpted PALS webbing rows
            mat_slots = [mat_cordura, mat_polymer, mat_ripstop]
            _add_sapi_plate_bmesh(bm, w_y, h_z, 0.0036, cc, bevel=0.0009, face_mat_idx=0, edge_mat_idx=2)
            # 3 horizontal MOLLE webbing straps + bar-tack ribs on `-X` outer strike face
            for mz in (-0.085, -0.035, +0.015):
                _add_beveled_box(bm, (0.0024, 0.186, 0.022), (-0.0028, 0.0, mz), bevel=0.0006, segs=1, mat_idx=1)
                for by in (-0.062, -0.021, +0.021, +0.062):
                    _add_beveled_box(bm, (0.0032, 0.0040, 0.024), (-0.0030, by, mz), bevel=0.0004, segs=1, mat_idx=2)
            # Upper chest Velcro loop patch
            _add_beveled_box(bm, (0.0020, 0.120, 0.044), (-0.0026, 0.0, +0.072), bevel=0.0006, segs=1, mat_idx=1)

        elif key == "ripstop_tpu":
            # Layer 2: Heat-sealed waterproof TPU envelope with raised welded seam flange + corner heat seals
            mat_slots = [mat_ripstop, mat_polymer]
            _add_sapi_plate_bmesh(bm, w_y * 0.99, h_z * 0.99, 0.0028, cc, bevel=0.0007, face_mat_idx=0, edge_mat_idx=1)
            # Raised heat-sealed weld border lip inset 10mm around perimeter
            for side_z in (-1.0, 1.0):
                span_y = 0.194 if side_z < 0.0 else 0.116
                _add_beveled_box(bm, (0.0038, span_y, 0.0065), (0.0, 0.0, side_z * (h_z * 0.5 - 0.009)), bevel=0.0005, segs=1, mat_idx=1)
            for side_y in (-1.0, 1.0):
                _add_beveled_box(bm, (0.0038, 0.0065, h_z - cc - 0.014), (0.0, side_y * (w_y * 0.5 - 0.009), -0.5 * cc), bevel=0.0005, segs=1, mat_idx=1)

        elif key == "kevlar_30ply":
            # Layer 3: 30-ply woven golden aramid pack with visible multi-strata laminated side plates!
            mat_slots = [mat_kevlar, mat_kevlar_edge]
            # Stack 4 sub-packs across 12mm thickness with crisp micro-chamfered seams so raking light reads 30 plies!
            sub_t = 0.0028
            for p_i in range(4):
                xc = -0.0045 + p_i * 0.0030
                _add_sapi_plate_bmesh(
                    bm,
                    w_y - 0.0006 * (p_i % 2),
                    h_z - 0.0006 * (p_i % 2),
                    sub_t,
                    cc,
                    bevel=0.00055,
                    center=(xc, 0.0, 0.0),
                    face_mat_idx=0,
                    edge_mat_idx=1,
                )
            # Fine woven cross-hatch micro-yarn ribs on the `-X` strike face for crisp macro weave glint
            for w_i in range(-6, 7):
                yw = w_i * 0.014
                z_max_w = h_z * 0.5 - max(0.0, abs(yw) - (w_y * 0.5 - cc)) - 0.008
                if z_max_w > 0.02:
                    _add_tube_along_points(
                        bm,
                        [Vector((-0.0061, yw, -h_z * 0.5 + 0.008)), Vector((-0.0061, yw, z_max_w))],
                        radii=0.00075,
                        sides=4,
                        mat_idx=0,
                        cap_ends=True,
                        smooth=True,
                    )

        elif key == "uhmwpe_dyneema":
            # Layer 4: Pearlescent cross-plied 0/90 Dyneema sheet stack with laminated edge striations
            mat_slots = [mat_uhmwpe, mat_uhmwpe_edge]
            for p_i in range(3):
                xc = -0.0034 + p_i * 0.0034
                _add_sapi_plate_bmesh(
                    bm,
                    w_y,
                    h_z,
                    0.0031,
                    cc,
                    bevel=0.00065,
                    center=(xc, 0.0, 0.0),
                    face_mat_idx=0,
                    edge_mat_idx=1,
                )

        elif key == "sic_ceramic":
            # Layer 5: Hard Level IV Silicon-Carbide beveled ceramic strike plate + Anti-Spall Polyurea rim collar
            mat_slots = [mat_sic, mat_antispall]
            _add_sapi_plate_bmesh(bm, w_y * 0.96, h_z * 0.96, 0.010, cc * 0.96, bevel=0.0018, face_mat_idx=0, edge_mat_idx=0)
            # Matte polyurea anti-spall edge bezel framing perimeter (top, bottom, flanks)
            _add_beveled_box(bm, (0.0112, 0.128, 0.008), (0.0, 0.0, +(h_z * 0.48) + 0.002), bevel=0.0008, segs=1, mat_idx=1)
            _add_beveled_box(bm, (0.0112, w_y * 0.96, 0.008), (0.0, 0.0, -(h_z * 0.48) - 0.002), bevel=0.0008, segs=1, mat_idx=1)
            for sy_s in (-1.0, 1.0):
                _add_beveled_box(
                    bm, (0.0112, 0.008, h_z * 0.96 - cc), (0.0, sy_s * (w_y * 0.48 + 0.002), -0.48 * cc), bevel=0.0008, segs=1, mat_idx=1
                )

        elif key == "eva_trauma_foam":
            # Layer 6: Perforated closed-cell EVA anti-trauma pad with physical shock-ventilation dimple array!
            mat_slots = [mat_foam, mat_polymer]
            _add_sapi_plate_bmesh(bm, w_y, h_z, 0.0080, cc, bevel=0.0014, face_mat_idx=0, edge_mat_idx=0)
            # Sculpted circular shock-absorption ventilation collars embossed across `-X` face
            for iy in range(-4, 5):
                for iz in range(-5, 6):
                    py = iy * 0.022
                    pz = iz * 0.022
                    if abs(py) + max(0.0, pz - (h_z * 0.5 - cc - 0.012)) > (w_y * 0.5 - 0.014):
                        continue
                    if abs(py) > w_y * 0.5 - 0.016 or abs(pz) > h_z * 0.5 - 0.016:
                        continue
                    res_c = bmesh.ops.create_cone(
                        bm,
                        cap_ends=True,
                        cap_tris=False,
                        segments=8,
                        radius1=0.0052,
                        radius2=0.0046,
                        depth=0.0018,
                        matrix=Matrix.Translation(Vector((-0.0041, py, pz))) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
                    )
                    vset_c = set(res_c["verts"])
                    for f in bm.faces:
                        if all(v in vset_c for v in f.verts):
                            f.material_index = 1
                            f.smooth = False

        else:  # "spacer_mesh_3d"
            # Layer 7: Breathable 3D honeycomb airflow comfort liner with diagonal cellular lattice ribs
            mat_slots = [mat_spacer, mat_polymer]
            _add_sapi_plate_bmesh(bm, w_y, h_z, 0.0052, cc, bevel=0.0011, face_mat_idx=0, edge_mat_idx=1)
            # Crisp 3D diagonal honeycomb lattice ribs standing proud on `-X` face so raking studio light pops mesh!
            for d_i in range(-7, 8):
                off = d_i * 0.024
                for sgn in (-1.0, 1.0):
                    p0 = Vector((-0.0031, max(-0.095, -0.095), max(-0.112, min(0.100, off - sgn * 0.095))))
                    p1 = Vector((-0.0031, min(+0.095, +0.095), max(-0.112, min(0.100, off + sgn * 0.095))))
                    if (p1 - p0).length > 0.02:
                        # Clip endpoints inside shooter-cut bevel
                        pts_rib: list[Vector] = []
                        for step in range(9):
                            u = step / 8.0
                            pt = p0.lerp(p1, u)
                            if abs(pt.y) + max(0.0, pt.z - (h_z * 0.5 - cc - 0.006)) <= (w_y * 0.5 - 0.006):
                                pts_rib.append(pt)
                        if len(pts_rib) >= 2:
                            _add_tube_along_points(bm, pts_rib, radii=0.0009, sides=4, mat_idx=1, cap_ends=True, smooth=False)

        layer_obj = _finalize_bmesh(
            f"Stage2_Layer{spec['index']}_{key}",
            bm,
            mat_slots,
            col,
            parent=l_root,
            smooth=False,
            shadow=True,
        )

        # Diegetic glowing corner rim brackets around each floating layer
        bm_br = bmesh.new()
        _add_layer_rim_brackets_bmesh(bm_br, w_y, h_z, cc, rad=0.0015, mat_idx=0)
        mat_br, sock_br = _make_rim_bracket_mat(key, mat_caliper)
        br_obj = _finalize_bmesh(
            f"Stage2_Layer{spec['index']}_{key}_RimBracket",
            bm_br,
            [mat_br],
            col,
            parent=l_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(br_obj, 301, 720, total_frames)
        _set_visibility_window(layer_obj, 301, 720, total_frames)

        layer_roots[key] = l_root
        bracket_socks[key] = sock_br

    # Animate all 7 layers gliding apart along `+X` (`C.stage2_layer_x_offsets_at(f)`) + sequential bracket highlight pulses!
    b2_frames = sorted(
        set(
            [301, 320, 324, 360, 420, 435, 468, 495, 525, 595, 615, 665, 715, 720]
            + list(range(324, 476, 3))
            + list(range(476, 721, 5))
        )
    )
    for f in b2_frames:
        x_offs = C.stage2_layer_x_offsets_at(f)
        hl_map = C.stage2_layer_highlight_at(f)
        for key in C.LAYER_ORDER:
            l_root = layer_roots[key]
            l_root.location = (float(x_offs[key]), 0.0, 0.0)
            l_root.keyframe_insert(data_path="location", frame=f)

            hl = float(hl_map.get(key, 0.0))
            sock = bracket_socks.get(key)
            if sock is not None:
                # Standby subtle architectural rim (0.20) pulsing vibrantly to 4.2 during active sweep!
                sock.default_value = 0.20 + 4.0 * hl
                sock.keyframe_insert(data_path="default_value", frame=f)

    return {
        "stage2_root": stage_root,
        "stage2_layer_roots": layer_roots,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Stage 3 (`X = 50.0 m`, Beats 3 & 4 `f = 721..1680`) — SIGNATURE MONEY-SHOT + NIJ CLAY
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage3_stress_wave_and_clay(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    bold_font: bpy.types.VectorFont | None,
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 3 (`STAGE3_ORIGIN = (50.00, 0.00, 1.35)`, Beats 3 & 4 `f=721..1680`):
      - Beat 3 (`f=721..1230`, SIGNATURE MONEY-SHOT): Full 7-layer stepped side cutaway with
        `252` true 3D woven golden Kevlar splines (`3 plies x (42 warp + 42 weft)`) using
        `kevlar_stress_wave` (radius driven by `C.stage3_stress_wave_radius_m_at(f)`), flexing into
        a deep catch cone (`C.stage3_kevlar_cone_depth_m_at(f)`).
      - Beat 4 (`f=1231..1680`, NIJ CLAY CUTAWAY): Clean Y=0 side-section cutaway exposing all
        flexing layers pressing into a sculpted warm-tan **NIJ 0101.07 `Roma Plastilina #1`
        Ballistic Clay Witness Block** (`0.26m x 0.30m x 0.144m`, subdivided front face) with
        Shape Key `"ClayDent"` deforming permanently to exact `34 mm` (`C.stage3_clay_dent_m_at(f)`),
        framed cleanly above by a bare surgical-white `44 mm` caliper (`Z = 1.495`, ZERO plaque!).
    """
    sx, sy, sz = C.STAGE3_ORIGIN
    stage_root = _create_empty("Stage3_StressWaveClay_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.58, 0.60, 0.64, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.020, 0.022, 0.026, 1.0), 0.05, 0.42)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.022, 0.025, 0.030, 1.0), 0.0, 0.82)
    mat_ripstop = _resolve_layer_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), mat_polymer)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_kevlar_edge = _resolve_layer_mat(mats, "kevlar_laminate_edge", mat_kevlar)
    mat_stress_wave = mats.get("kevlar_stress_wave")
    if mat_stress_wave is None or not isinstance(mat_stress_wave, bpy.types.Material):
        mat_stress_wave = _build_fallback_stress_wave_material()
    mat_uhmwpe = _get_mat(mats, ("uhmwpe_backer", "uhmwpe_dyneema"), "Fallback_UHMWPE", (0.76, 0.86, 0.90, 1.0), 0.0, 0.40, coat=0.15)
    mat_uhmwpe_edge = _resolve_layer_mat(mats, "uhmwpe_laminate_edge", mat_uhmwpe)
    mat_foam = _get_mat(mats, ("trauma_foam", "eva_trauma_foam"), "Fallback_TraumaFoam", (0.062, 0.068, 0.080, 1.0), 0.0, 0.86)
    mat_spacer = _get_mat(mats, "spacer_mesh_3d", "Fallback_SpacerMesh3D", (0.024, 0.028, 0.036, 1.0), 0.0, 0.78)
    mat_clay = _get_mat(
        mats,
        ("ballistic_clay", "roma_plastilina", "clay_witness"),
        "Fallback_RomaPlastilinaClay",
        (0.46, 0.34, 0.21, 1.0),
        0.0,
        0.64,
        coat=0.06,
        subsurface=0.14,
    )
    mat_caliper = _get_mat(
        mats,
        "caliper_white",
        "Fallback_CaliperWhite",
        (0.96, 0.98, 1.0, 1.0),
        0.0,
        0.18,
        emission_color=(0.96, 0.98, 1.0, 1.0),
        emission_strength=2.2,
    )

    # A. Brushed-Steel Ballistic Clamp Frame (open on `-Y` viewing side for 100% ray-clear Beats 3 & 4!)
    bm_fr = bmesh.new()
    for z_rail in (-0.136, +0.136):
        _add_beveled_box(bm_fr, (0.056, 0.270, 0.020), (0.014, +0.018, z_rail), bevel=0.0020, segs=2, mat_idx=0)
        for b_i in range(4):
            by = -0.08 + b_i * 0.06
            _add_hex_bolt(bm_fr, (-0.015, by, z_rail), axis="X", radius=0.0044, height=0.0042, mat_idx=0)
    # Rear (`+Y = +0.148`) vertical structural upright + floor pedestal
    _add_beveled_box(bm_fr, (0.060, 0.026, 0.292), (0.014, +0.148, 0.0), bevel=0.0022, segs=2, mat_idx=0)
    _add_beveled_box(bm_fr, (0.048, 0.048, 1.24), (0.018, +0.148, -0.75), bevel=0.003, segs=2, mat_idx=0)
    # NIJ steel clay witness box cradle framing top, bottom, rear (`+X = +0.184`), and far side (`+Y = +0.136`)
    _add_beveled_box(bm_fr, (0.156, 0.156, 0.014), (0.112, +0.068, -0.144), bevel=0.0020, segs=2, mat_idx=0)
    _add_beveled_box(bm_fr, (0.156, 0.156, 0.014), (0.112, +0.068, +0.144), bevel=0.0020, segs=2, mat_idx=0)
    _add_beveled_box(bm_fr, (0.016, 0.156, 0.302), (0.186, +0.068, 0.0), bevel=0.0020, segs=2, mat_idx=0)
    _add_beveled_box(bm_fr, (0.156, 0.016, 0.302), (0.112, +0.140, 0.0), bevel=0.0020, segs=2, mat_idx=0)
    _add_beveled_box(bm_fr, (0.052, 0.052, 1.24), (0.112, +0.140, -0.76), bevel=0.003, segs=2, mat_idx=0)

    frame_obj = _finalize_bmesh(
        "Stage3_BallisticClamp_And_ClayBox",
        bm_fr,
        [mat_steel, mat_polymer],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(frame_obj, 721, 1680, total_frames)

    # ── B. BEAT 3 FULL 7-LAYER STEPPED CUTAWAY + 252 TRUE 3D KEVLAR SPLINES (`f=721..1230`) ──
    # Layer 1: Cordura outer carrier frame (EXACT Boolean cutaway window)
    bm_c3 = bmesh.new()
    _add_beveled_box(bm_c3, (0.0032, 0.228, 0.252), (-0.0074, +0.012, 0.0), bevel=0.0008, segs=2, mat_idx=0)
    c3_obj = _finalize_bmesh(
        "Stage3_B3_Layer1_Cordura",
        bm_c3,
        [mat_cordura, mat_ripstop],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    bm_c3_cut = bmesh.new()
    _add_beveled_box(bm_c3_cut, (0.036, 0.214, 0.214), (-0.007, -0.008, 0.0), bevel=0.005, segs=2, mat_idx=0)
    c3_cut_obj = _finalize_bmesh(
        "Stage3_B3_CorduraCutter",
        bm_c3_cut,
        [mat_ripstop],
        col,
        parent=stage_root,
        smooth=False,
        shadow=False,
    )
    studio_physics.add_live_boolean_cutaway(c3_obj, c3_cut_obj, inner_cap_material=mat_ripstop, bevel_cut_m=0.0007)
    _set_visibility_window(c3_obj, 721, 1230, total_frames)

    # Layer 2: Stepped Waterproof Ripstop TPU Sleeve border
    bm_r3 = bmesh.new()
    _add_beveled_box(bm_r3, (0.0028, 0.222, 0.018), (-0.0044, +0.010, +0.115), bevel=0.0006, segs=2, mat_idx=0)
    _add_beveled_box(bm_r3, (0.0028, 0.222, 0.018), (-0.0044, +0.010, -0.115), bevel=0.0006, segs=2, mat_idx=0)
    _add_beveled_box(bm_r3, (0.0028, 0.018, 0.246), (-0.0044, +0.112, 0.0), bevel=0.0006, segs=2, mat_idx=0)
    _add_beveled_box(bm_r3, (0.0028, 0.007, 0.246), (-0.0044, -0.098, 0.0), bevel=0.0006, segs=2, mat_idx=0)
    r3_obj = _finalize_bmesh(
        "Stage3_B3_Layer2_Ripstop",
        bm_r3,
        [mat_ripstop],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(r3_obj, 721, 1230, total_frames)

    # Layer 3 (SIGNATURE HERO): 252 True 3D Woven Warp/Weft Golden Kevlar Splines with `kevlar_stress_wave`!
    kevlar_b3_obj, b3_strand_count = _create_3d_woven_kevlar_panel(
        name="Stage3_B3_Kevlar3DWeave_252",
        col=col,
        mat_kevlar=mat_stress_wave,
        center_local=(0.0, 0.0, 0.0),
        width_y=0.208,
        height_z=0.214,
        n_plies=3,
        n_warp_per_ply=42,
        n_weft_per_ply=42,
        strand_radius=0.00135,
        ply_spacing_x=0.0058,
        longitudinal_segs=20,
        parent=stage_root,
    )
    _set_visibility_window(kevlar_b3_obj, 721, 1230, total_frames)

    # Stepped 30-ply golden laminate side border framing Beat 3 weave
    bm_kl3 = bmesh.new()
    _add_beveled_box(bm_kl3, (0.016, 0.220, 0.018), (+0.006, +0.008, +0.113), bevel=0.0008, segs=1, mat_idx=0)
    _add_beveled_box(bm_kl3, (0.016, 0.220, 0.018), (+0.006, +0.008, -0.113), bevel=0.0008, segs=1, mat_idx=0)
    _add_beveled_box(bm_kl3, (0.016, 0.018, 0.244), (+0.006, +0.109, 0.0), bevel=0.0008, segs=1, mat_idx=0)
    kl3_obj = _finalize_bmesh(
        "Stage3_B3_Layer3_KevlarLaminateRim",
        bm_kl3,
        [mat_kevlar_edge],
        col,
        parent=stage_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(kl3_obj, 721, 1230, total_frames)

    # Helper to attach `"KevlarCone"` shape key to Stage 3 weave & flexing backing layers
    cone_ref_m = 0.036

    def _add_cone_shapekey(obj_t: bpy.types.Object, depth_scale: float = 1.0, r_cone: float = 0.095) -> bpy.types.ShapeKey:
        obj_t.shape_key_add(name="Basis", from_mix=False)
        sk = obj_t.shape_key_add(name="KevlarCone", from_mix=False)
        sk.slider_min = 0.0
        sk.slider_max = 1.5
        for idx, v in enumerate(obj_t.data.vertices):
            p = v.co.copy()
            r = math.hypot(p.y, p.z)
            if r < r_cone:
                env = math.exp(-((r / 0.048) ** 2)) * (1.0 - C.smoothstep(r / r_cone))
                p.x += cone_ref_m * depth_scale * env
                if r > 1e-5:
                    pull = 0.0075 * depth_scale * env * math.sin(math.pi * C.clamp(r / r_cone))
                    p.y -= (p.y / r) * pull
                    p.z -= (p.z / r) * pull
            sk.data[idx].co = p
        return sk

    sk_b3_kevlar = _add_cone_shapekey(kevlar_b3_obj, depth_scale=1.0)

    def _build_stage3_backing_slab(
        name: str,
        x0: float,
        x1: float,
        y_min: float,
        y_max: float,
        z_half: float,
        mat_f: bpy.types.Material,
        mat_e: bpy.types.Material,
        vis_s: int,
        vis_e: int,
        depth_scale: float,
    ) -> tuple[bpy.types.Object, bpy.types.ShapeKey]:
        bm_s = bmesh.new()
        ny_s, nz_s = 22, 24
        ys_s = [y_min + (y_max - y_min) * (i / float(ny_s)) for i in range(ny_s + 1)]
        zs_s = [-z_half + (2.0 * z_half) * (j / float(nz_s)) for j in range(nz_s + 1)]
        _add_masked_slit_slab_bmesh(
            bm_s, x0, x1, ys_s, zs_s, face_mat_idx=0, edge_mat_idx=1 if mat_e is not mat_f else 0
        )
        m_list = [mat_f, mat_e] if mat_e is not mat_f else [mat_f]
        obj_s = _finalize_bmesh(name, bm_s, m_list, col, parent=stage_root, smooth=False, shadow=True)
        _set_visibility_window(obj_s, vis_s, vis_e, total_frames)
        sk_s = _add_cone_shapekey(obj_s, depth_scale=depth_scale, r_cone=0.098)
        return obj_s, sk_s

    # Beat 3 full-width rear backing layers behind the 252-strand weave
    b3_uhmwpe, sk_b3_uh = _build_stage3_backing_slab(
        "Stage3_B3_Layer4_UHMWPE", 0.0155, 0.0220, -0.106, +0.120, 0.120, mat_uhmwpe, mat_uhmwpe_edge, 721, 1230, 0.92
    )
    b3_foam, sk_b3_fm = _build_stage3_backing_slab(
        "Stage3_B3_Layer6_TraumaFoam", 0.0225, 0.0298, -0.112, +0.120, 0.120, mat_foam, mat_foam, 721, 1230, 0.88
    )
    b3_spacer, sk_b3_sp = _build_stage3_backing_slab(
        "Stage3_B3_Layer7_SpacerMesh", 0.0303, 0.0352, -0.118, +0.120, 0.120, mat_spacer, mat_spacer, 721, 1230, 0.86
    )

    # ── C. BEAT 4 SIDE-SECTION CUTAWAY STACK (`Y >= -0.002`, `f=1231..1680`) ──
    # Cleanly reveals mushrooming 9mm + flexing Kevlar/UHMWPE/Trauma Foam/3D Mesh driving into NIJ Clay!
    b4_cordura, sk_b4_c = _build_stage3_backing_slab(
        "Stage3_B4_Sec_Cordura", -0.0075, -0.0048, -0.002, +0.122, 0.124, mat_cordura, mat_cordura, 1231, 1680, 0.96
    )
    b4_ripstop, sk_b4_r = _build_stage3_backing_slab(
        "Stage3_B4_Sec_Ripstop", -0.0044, -0.0022, -0.002, +0.122, 0.124, mat_ripstop, mat_ripstop, 1231, 1680, 0.96
    )
    kevlar_b4_obj, b4_strand_count = _create_3d_woven_kevlar_panel(
        name="Stage3_B4_Sec_Kevlar3DWeave",
        col=col,
        mat_kevlar=mat_stress_wave,
        center_local=(0.0, 0.0, 0.0),
        width_y=0.208,
        height_z=0.214,
        n_plies=3,
        n_warp_per_ply=42,
        n_weft_per_ply=42,
        strand_radius=0.00135,
        ply_spacing_x=0.0058,
        longitudinal_segs=20,
        parent=stage_root,
        y_min_clip=-0.002,
    )
    _set_visibility_window(kevlar_b4_obj, 1231, 1680, total_frames)
    sk_b4_kev = _add_cone_shapekey(kevlar_b4_obj, depth_scale=1.0, r_cone=0.095)

    b4_uhmwpe, sk_b4_uh = _build_stage3_backing_slab(
        "Stage3_B4_Sec_UHMWPE", 0.0155, 0.0220, -0.002, +0.122, 0.122, mat_uhmwpe, mat_uhmwpe_edge, 1231, 1680, 0.94
    )
    b4_foam, sk_b4_fm = _build_stage3_backing_slab(
        "Stage3_B4_Sec_TraumaFoam", 0.0225, 0.0298, -0.002, +0.122, 0.122, mat_foam, mat_foam, 1231, 1680, 0.92
    )
    b4_spacer, sk_b4_sp = _build_stage3_backing_slab(
        "Stage3_B4_Sec_SpacerMesh", 0.0303, 0.0352, -0.002, +0.122, 0.122, mat_spacer, mat_spacer, 1231, 1680, 0.90
    )

    # ── D. SCULPTED NIJ 0101.07 `Roma Plastilina #1` BALLISTIC CLAY WITNESS BLOCK (`X = 50.036..50.180`) ──
    # Half-sectioned cleanly at `Y = -0.002 .. +0.132` (total block depth 0.144 m, height 0.270 m)
    # with dense subdivided front face (`X = 50.036`) & `"ClayDent"` Shape Key deforming permanently to exact `34 mm`!
    clay_x0 = C.STAGE3_CLAY_FRONT_X - sx  # +0.036
    clay_x1 = C.STAGE3_CLAY_BACK_X - sx   # +0.180
    clay_y0 = -0.002
    clay_y1 = +0.132
    clay_hz = 0.134  # Z = 1.216..1.484 (leaves +11 mm clean open air beneath caliper at Z = 1.495!)

    bm_clay = bmesh.new()
    ny_c, nz_c, nx_c = 28, 36, 16
    ys_c = [clay_y0 + (clay_y1 - clay_y0) * (i / float(ny_c)) for i in range(ny_c + 1)]
    zs_c = [-clay_hz + (2.0 * clay_hz) * (j / float(nz_c)) for j in range(nz_c + 1)]
    xs_c = [clay_x0 + (clay_x1 - clay_x0) * (k / float(nx_c)) for k in range(nx_c + 1)]

    # Build dense subdivided 3D boundary shell (front face + sectioned `-Y` cutaway face + other 4 faces!)
    rng_cl = random.Random(344)

    def _clay_bump(x: float, y: float, z: float) -> float:
        # Subtle hand-troweled clay imperfection strictly away from front/cutaway measuring datum
        if abs(x - clay_x0) < 0.002 or abs(y - clay_y0) < 0.002:
            return 0.0
        return 0.0006 * math.sin(z * 38.0 + y * 24.0) + rng_cl.uniform(-0.00025, 0.00025)

    # Create boundary vertices indexed by (k, i, j) on the 6 faces of the grid
    v_map: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def _gv(k: int, i: int, j: int) -> bmesh.types.BMVert:
        key_v = (k, i, j)
        if key_v not in v_map:
            xv, yv, zv = xs_c[k], ys_c[i], zs_c[j]
            v_map[key_v] = bm_clay.verts.new((xv + _clay_bump(xv, yv, zv), yv, zv))
        return v_map[key_v]

    # Front (-X, k=0) and Back (+X, k=nx_c)
    for j in range(nz_c):
        for i in range(ny_c):
            f_fr = bm_clay.faces.new((_gv(0, i, j), _gv(0, i, j + 1), _gv(0, i + 1, j + 1), _gv(0, i + 1, j)))
            f_fr.material_index = 0
            f_fr.smooth = True
            f_bk = bm_clay.faces.new((_gv(nx_c, i, j), _gv(nx_c, i + 1, j), _gv(nx_c, i + 1, j + 1), _gv(nx_c, i, j + 1)))
            f_bk.material_index = 0
            f_bk.smooth = False

    # Sectioned camera-facing -Y wall (i=0) and far +Y wall (i=ny_c)
    for j in range(nz_c):
        for k in range(nx_c):
            f_ny = bm_clay.faces.new((_gv(k, 0, j), _gv(k + 1, 0, j), _gv(k + 1, 0, j + 1), _gv(k, 0, j + 1)))
            f_ny.material_index = 0
            f_ny.smooth = True
            f_py = bm_clay.faces.new((_gv(k, ny_c, j), _gv(k, ny_c, j + 1), _gv(k + 1, ny_c, j + 1), _gv(k + 1, ny_c, j)))
            f_py.material_index = 0
            f_py.smooth = False

    # Bottom (-Z, j=0) and Top (+Z, j=nz_c)
    for i in range(ny_c):
        for k in range(nx_c):
            f_bt = bm_clay.faces.new((_gv(k, i, 0), _gv(k, i + 1, 0), _gv(k + 1, i + 1, 0), _gv(k + 1, i, 0)))
            f_bt.material_index = 0
            f_bt.smooth = False
            f_tp = bm_clay.faces.new((_gv(k, i, nz_c), _gv(k + 1, i, nz_c), _gv(k + 1, i + 1, nz_c), _gv(k, i + 1, nz_c)))
            f_tp.material_index = 0
            f_tp.smooth = False

    clay_obj = _finalize_bmesh(
        "Stage3_NIJ_RomaPlastilina_ClayBlock",
        bm_clay,
        [mat_clay],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )
    _set_visibility_window(clay_obj, 721, 1680, total_frames)

    # Shape Key `"ClayDent"`: exact 34 mm (`0.034 m`) permanent parabolic NIJ backface signature crater!
    clay_obj.shape_key_add(name="Basis", from_mix=False)
    sk_clay = clay_obj.shape_key_add(name="ClayDent", from_mix=False)
    sk_clay.slider_min = 0.0
    sk_clay.slider_max = 1.4

    dent_peak = C.STAGE3_CLAY_PEAK_DENT_M  # 0.034 m
    r_crater = 0.072
    for idx, v in enumerate(clay_obj.data.vertices):
        p = v.co.copy()
        r = math.hypot(p.y, p.z)
        # Attenuate displacement smoothly from front face (`x = clay_x0`) back toward `x = clay_x1`
        x_depth_t = C.clamp((p.x - clay_x0) / (clay_x1 - clay_x0))
        x_fall = (1.0 - x_depth_t) ** 1.75
        if r < r_crater and x_fall > 1e-4:
            # Smooth hemispherical NIJ clay dent with subtle displaced clay lip ridge around r ~ 0.056m!
            env_in = math.exp(-((r / 0.036) ** 2)) * (1.0 - C.smoothstep(r / r_crater))
            rim_lip = -0.0028 * math.exp(-(((r - 0.056) / 0.011) ** 2))
            p.x += (dent_peak * env_in + rim_lip) * x_fall
        sk_clay.data[idx].co = p

    # ── E. BARE SURGICAL-WHITE `44 mm` NIJ LIMIT CALIPER (ZERO FLOATING PLAQUE!) ──
    # Exact span: `X = 50.036 .. 50.080` (`NIJ_BFD_LIMIT_M = 0.044`) at `Z = STAGE3_CALIPER_Z = 1.495`
    cal_z_local = C.STAGE3_CALIPER_Z - sz  # +0.145 m (11 mm clear above clay top +0.134!)
    caliper_root = _create_empty(
        "Stage3_Caliper_44mm_Root",
        col,
        location=(clay_x0, -0.004, cal_z_local),
        parent=stage_root,
    )
    bm_cal = bmesh.new()
    cal_r = 0.00125
    lim_x = C.NIJ_BFD_LIMIT_M  # 0.044
    # Left datum tick (`0 mm` = undeformed clay front face)
    _add_tube_along_points(bm_cal, [Vector((0.0, 0.0, -0.014)), Vector((0.0, 0.0, +0.010))], radii=cal_r, sides=6, mat_idx=0)
    # Right NIJ limit tick (`44 mm`)
    _add_tube_along_points(bm_cal, [Vector((lim_x, 0.0, -0.014)), Vector((lim_x, 0.0, +0.010))], radii=cal_r, sides=6, mat_idx=0)
    # Horizontal caliper measurement bar
    _add_tube_along_points(bm_cal, [Vector((0.0, 0.0, +0.002)), Vector((lim_x, 0.0, +0.002))], radii=cal_r, sides=6, mat_idx=0)
    # Minimal left/right arrowheads
    _add_tube_along_points(
        bm_cal, [Vector((0.007, 0.0, +0.007)), Vector((0.0, 0.0, +0.002)), Vector((0.007, 0.0, -0.003))], radii=cal_r, sides=6, mat_idx=0
    )
    _add_tube_along_points(
        bm_cal,
        [Vector((lim_x - 0.007, 0.0, +0.007)), Vector((lim_x, 0.0, +0.002)), Vector((lim_x - 0.007, 0.0, -0.003))],
        radii=cal_r,
        sides=6,
        mat_idx=0,
    )
    caliper_lines = _finalize_bmesh(
        "Stage3_Caliper_44mm_Lines",
        bm_cal,
        [mat_caliper],
        col,
        parent=caliper_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(caliper_lines, 1231, 1680, total_frames)

    # Live sliding golden-amber witness tick tracking actual `34 mm` dent safely INSIDE the `44 mm` limit!
    mat_tick_gold = _get_mat(
        mats,
        "caliper_measured_gold",
        "Explainer_Mat_CaliperMeasuredGold",
        (1.0, 0.78, 0.24, 1.0),
        0.0,
        0.18,
        emission_color=(1.0, 0.76, 0.20, 1.0),
        emission_strength=3.0,
    )
    bm_tick = bmesh.new()
    _add_tube_along_points(bm_tick, [Vector((0.0, -0.001, -0.016)), Vector((0.0, -0.001, +0.004))], radii=0.0014, sides=6, mat_idx=0)
    measured_tick = _finalize_bmesh(
        "Stage3_Caliper_34mm_LiveTick",
        bm_tick,
        [mat_tick_gold],
        col,
        parent=caliper_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(measured_tick, 1231, 1680, total_frames)

    # Bare white extruded `"44 mm"` font curve directly above the caliper (NO box, NO plaque!)
    cal_curve = bpy.data.curves.new("Stage3_Caliper_44mm_Text_Curve", type="FONT")
    cal_curve.body = "44 mm"
    if bold_font is not None:
        cal_curve.font = bold_font
    cal_curve.size = 0.020
    cal_curve.space_character = 1.04
    cal_curve.align_x = "CENTER"
    cal_curve.align_y = "BOTTOM"
    cal_curve.extrude = 0.0012
    cal_curve.bevel_depth = 0.00028
    cal_curve.bevel_resolution = 1
    cal_curve.materials.append(mat_caliper)

    cal_text_obj = bpy.data.objects.new("Stage3_Caliper_44mm_Text", cal_curve)
    cal_text_obj.location = (lim_x * 0.5, 0.0, +0.012)
    cal_text_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    cal_text_obj.parent = caliper_root
    if hasattr(cal_text_obj, "visible_shadow"):
        cal_text_obj.visible_shadow = False
    col.objects.link(cal_text_obj)
    _set_visibility_window(cal_text_obj, 1231, 1680, total_frames)

    # ── F. ANIMATE STAGE 3 CONE FLEX, STRESS-WAVE SHADER RADIUS & NIJ CLAY DENT ──
    wave_nodes = _find_stress_wave_nodes(mats, mat_stress_wave)
    s3_frames = sorted(
        set(
            [721, 779, 780, 786, 840, 960, 1050, 1170, 1230, 1231, 1320, 1350, 1500, 1680]
            + list(range(780, 1231, 4))
            + list(range(1231, 1525, 4))
            + list(range(1525, 1681, 12))
        )
    )
    b3_cone_keys = (sk_b3_kevlar, sk_b3_uh, sk_b3_fm, sk_b3_sp)
    b4_cone_keys = (sk_b4_c, sk_b4_r, sk_b4_kev, sk_b4_uh, sk_b4_fm, sk_b4_sp)

    for f in s3_frames:
        cone_m = C.stage3_kevlar_cone_depth_m_at(f)
        cone_val = cone_m / cone_ref_m
        for sk in b3_cone_keys:
            sk.value = cone_val
            sk.keyframe_insert(data_path="value", frame=f)
        for sk in b4_cone_keys:
            sk.value = cone_val
            sk.keyframe_insert(data_path="value", frame=f)

        wave_r = C.stage3_stress_wave_radius_m_at(f)
        for w_nd in wave_nodes:
            _keyframe_shader_value(w_nd, f, wave_r)

        dent_m = C.stage3_clay_dent_m_at(f)
        sk_clay.value = dent_m / dent_peak
        sk_clay.keyframe_insert(data_path="value", frame=f)

        measured_tick.location = (dent_m, 0.0, 0.0)
        measured_tick.keyframe_insert(data_path="location", frame=f)

    return {
        "stage3_root": stage_root,
        "stage3_kevlar_weave_b3": kevlar_b3_obj,
        "stage3_kevlar_strand_count": b3_strand_count,
        "stage3_kevlar_weave_b4": kevlar_b4_obj,
        "stage3_kevlar_b4_strand_count": b4_strand_count,
        "stage3_clay_block": clay_obj,
        "stage3_caliper_root": caliper_root,
        "stage3_caliper_text": cal_text_obj,
        "stage3_b3_backing": (b3_uhmwpe, b3_foam, b3_spacer),
        "stage3_b4_backing": (b4_cordura, b4_ripstop, b4_uhmwpe, b4_foam, b4_spacer),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Stage 4 (`X = 75.0 m`, Beats 5 & 6 `f = 1681..2520`) — 3 Rifle Sub-Benches
# ─────────────────────────────────────────────────────────────────────────────

def _build_stage4a_soft_kevlar_pierce(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 4A (`STAGE4_SOFT_ORIGIN = (75.00, 0.00, 1.35)`, Beat 5A `f=1681..1875`):
    Soft Kevlar panel (`Cordura` + `Ripstop` + `180` 3D golden Kevlar splines + `Trauma Foam` +
    `3D Spacer Mesh`) clamped in a brushed-steel vise, cleanly punctured with parted fibers + `30`
    curly severed exit tips as the sharp `5.56mm` M855 zips straight through at `f=1764`!
    """
    sx, sy, sz = C.STAGE4_SOFT_ORIGIN
    stage_root = _create_empty("Stage4A_SoftKevlarFail_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.58, 0.60, 0.64, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.020, 0.022, 0.026, 1.0), 0.05, 0.42)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.022, 0.025, 0.030, 1.0), 0.0, 0.82)
    mat_ripstop = _resolve_layer_mat(mats, ("ripstop_sleeve", "ripstop_tpu"), mat_polymer)
    mat_kevlar = _get_mat(mats, "kevlar_gold", "Fallback_KevlarGold", (0.76, 0.56, 0.14, 1.0), 0.15, 0.36)
    mat_kevlar_edge = _resolve_layer_mat(mats, "kevlar_laminate_edge", mat_kevlar)
    mat_foam = _get_mat(mats, ("trauma_foam", "eva_trauma_foam"), "Fallback_TraumaFoam", (0.062, 0.068, 0.080, 1.0), 0.0, 0.86)
    mat_spacer = _get_mat(mats, "spacer_mesh_3d", "Fallback_SpacerMesh3D", (0.024, 0.028, 0.036, 1.0), 0.0, 0.78)

    # A. Cantilevered Steel Rifle Test Clamp (open on `-Y` viewing side!)
    bm_cl = bmesh.new()
    for z_j in (-0.118, +0.118):
        _add_beveled_box(bm_cl, (0.052, 0.260, 0.020), (0.010, +0.012, z_j), bevel=0.0020, segs=2, mat_idx=0)
        for b_i in range(4):
            _add_hex_bolt(bm_cl, (-0.017, -0.075 + b_i * 0.055, z_j), axis="X", radius=0.0044, height=0.0040, mat_idx=0)
    _add_beveled_box(bm_cl, (0.056, 0.026, 0.256), (0.010, +0.138, 0.0), bevel=0.0022, segs=2, mat_idx=0)
    _add_beveled_box(bm_cl, (0.046, 0.046, 1.24), (0.012, +0.138, -0.74), bevel=0.003, segs=2, mat_idx=0)
    clamp_obj = _finalize_bmesh(
        "Stage4A_SteelClamp", bm_cl, [mat_steel, mat_polymer], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(clamp_obj, 1681, 1875, total_frames)

    # Pre-split puncture grid centered at (Y=0, Z=0)
    ys_4a = [
        -0.110, -0.090, -0.070, -0.052, -0.036, -0.024, -0.014, -0.007, 0.000,
        +0.007, +0.014, +0.024, +0.036, +0.052, +0.070, +0.090, +0.110,
    ]
    zs_4a = [
        -0.106, -0.088, -0.070, -0.052, -0.036, -0.024, -0.014, -0.007, 0.000,
        +0.007, +0.014, +0.024, +0.036, +0.052, +0.070, +0.088, +0.106,
    ]
    slit_i_4a = ys_4a.index(0.000)

    def _add_pierce_shapekey(obj_p: bpy.types.Object, rad_open: float, drag_x: float) -> bpy.types.ShapeKey:
        obj_p.shape_key_add(name="Basis", from_mix=False)
        sk = obj_p.shape_key_add(name="RiflePierce", from_mix=False)
        sk.slider_min = 0.0
        sk.slider_max = 1.4
        for idx, v in enumerate(obj_p.data.vertices):
            p = v.co.copy()
            r = math.hypot(p.y, p.z)
            if r < 0.044:
                fall = math.exp(-((r / 0.020) ** 2)) * (1.0 - C.smoothstep(r / 0.044))
                if r > 1e-5:
                    p.y += (p.y / r) * rad_open * fall
                    p.z += (p.z / r) * rad_open * fall
                else:
                    p.y += rad_open * fall
                p.x += drag_x * math.exp(-((r / 0.016) ** 2))
            sk.data[idx].co = p
        return sk

    # B. Front Cordura + Ripstop Sleeve (with crisp viewing step on `-Y` + pre-split puncture slit)
    bm_fr4a = bmesh.new()
    _add_masked_slit_slab_bmesh(
        bm_fr4a, -0.0062, -0.0040, ys_4a, zs_4a, face_mat_idx=0, edge_mat_idx=0,
        cell_active=lambda ym, zm: (abs(zm) > 0.042) or (ym > -0.038),
        slit_i=slit_i_4a, slit_z_half=0.018,
    )
    _add_masked_slit_slab_bmesh(
        bm_fr4a, -0.0038, -0.0018, ys_4a, zs_4a, face_mat_idx=1, edge_mat_idx=1,
        cell_active=lambda ym, zm: (abs(zm) > 0.034) or (ym > -0.038),
        slit_i=slit_i_4a, slit_z_half=0.018,
    )
    front_4a = _finalize_bmesh(
        "Stage4A_Front_CorduraRipstop", bm_fr4a, [mat_cordura, mat_ripstop], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(front_4a, 1681, 1875, total_frames)
    sk_fr4a = _add_pierce_shapekey(front_4a, rad_open=0.012, drag_x=0.012)

    # C. Core 180-Strand 3D Woven Golden Kevlar Panel (`3 plies x (30 warp + 30 weft) = 180`) + Laminate Rim
    kevlar_4a, s4a_strands = _create_3d_woven_kevlar_panel(
        name="Stage4A_Kevlar3DWeave_180",
        col=col,
        mat_kevlar=mat_kevlar,
        center_local=(0.0, 0.0, 0.0),
        width_y=0.206,
        height_z=0.204,
        n_plies=3,
        n_warp_per_ply=30,
        n_weft_per_ply=30,
        strand_radius=0.00135,
        ply_spacing_x=0.0060,
        longitudinal_segs=18,
        parent=stage_root,
    )
    _set_visibility_window(kevlar_4a, 1681, 1875, total_frames)
    sk_kev4a = _add_pierce_shapekey(kevlar_4a, rad_open=0.014, drag_x=0.016)

    bm_ke4a = bmesh.new()
    _add_beveled_box(bm_ke4a, (0.016, 0.214, 0.014), (0.006, 0.0, +0.100), bevel=0.0007, segs=1, mat_idx=0)
    _add_beveled_box(bm_ke4a, (0.016, 0.214, 0.014), (0.006, 0.0, -0.100), bevel=0.0007, segs=1, mat_idx=0)
    _add_beveled_box(bm_ke4a, (0.016, 0.014, 0.212), (0.006, +0.104, 0.0), bevel=0.0007, segs=1, mat_idx=0)
    ke4a_obj = _finalize_bmesh(
        "Stage4A_KevlarLaminateRim", bm_ke4a, [mat_kevlar_edge], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(ke4a_obj, 1681, 1875, total_frames)

    # D. Rear Trauma Foam + 3D Spacer Mesh (pre-split puncture aperture)
    bm_rr4a = bmesh.new()
    _add_masked_slit_slab_bmesh(
        bm_rr4a, +0.0165, +0.0225, ys_4a, zs_4a, face_mat_idx=0, edge_mat_idx=0,
        cell_active=lambda ym, zm: (abs(zm) > 0.036) or (ym > -0.028),
        slit_i=slit_i_4a, slit_z_half=0.018,
    )
    _add_masked_slit_slab_bmesh(
        bm_rr4a, +0.0228, +0.0265, ys_4a, zs_4a, face_mat_idx=1, edge_mat_idx=1,
        cell_active=lambda ym, zm: (abs(zm) > 0.036) or (ym > -0.028),
        slit_i=slit_i_4a, slit_z_half=0.018,
    )
    rear_4a = _finalize_bmesh(
        "Stage4A_Rear_FoamSpacer", bm_rr4a, [mat_foam, mat_spacer], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(rear_4a, 1681, 1875, total_frames)
    sk_rr4a = _add_pierce_shapekey(rear_4a, rad_open=0.015, drag_x=0.018)

    # E. `30` Severed Curly Golden Kevlar Exit Fibers bursting out rear (`X = 75.025..75.072`)!
    bm_sev = bmesh.new()
    rng_s = random.Random(1764)
    n_sev = 30
    sev_pairs: list[tuple[Vector, Vector]] = []
    for i_s in range(n_sev):
        ang = math.tau * i_s / float(n_sev) + rng_s.uniform(-0.12, 0.12)
        base_pt = Vector((0.024, 0.007 * math.cos(ang), 0.007 * math.sin(ang)))
        length = rng_s.uniform(0.026, 0.052)
        curl_amp = rng_s.uniform(0.004, 0.011)
        curl_dir = 1.0 if i_s % 2 == 0 else -1.0
        pts_f: list[Vector] = []
        rads_f: list[float] = []
        for st in range(7):
            t = st / 6.0
            px = base_pt.x + length * (t ** 0.85)
            rad_e = 0.020 * (t ** 1.15)
            py = base_pt.y + math.cos(ang) * rad_e + curl_amp * math.sin(t * math.pi * 1.7) * (-math.sin(ang) * curl_dir)
            pz = base_pt.z + math.sin(ang) * rad_e + curl_amp * math.sin(t * math.pi * 1.7) * (math.cos(ang) * curl_dir)
            pts_f.append(Vector((px, py, pz)))
            rads_f.append(0.0012 * (1.0 - 0.56 * t))
        verts_s = _add_tube_along_points(bm_sev, pts_f, radii=rads_f, sides=5, mat_idx=0, cap_ends=True, smooth=True)
        for v in verts_s:
            t_al = C.clamp((v.co.x - base_pt.x) / max(1e-4, length))
            tucked = base_pt.lerp(v.co, 0.10 * (1.0 - 0.5 * t_al))
            sev_pairs.append((tucked, v.co.copy()))

    sev_4a = _finalize_bmesh(
        "Stage4A_Severed_KevlarFibers_30", bm_sev, [mat_kevlar], col, parent=stage_root, smooth=True, shadow=True
    )
    sev_4a.shape_key_add(name="Basis", from_mix=False)
    sk_s_bas = sev_4a.data.shape_keys.key_blocks["Basis"]
    sk_s_out = sev_4a.shape_key_add(name="ExitBurst", from_mix=False)
    for idx, (tuck, out_p) in enumerate(sev_pairs):
        if idx < len(sk_s_bas.data):
            sk_s_bas.data[idx].co = tuck
            sk_s_out.data[idx].co = out_p
    _set_visibility_window(sev_4a, C.EV["soft_kevlar_pierce"] + 6, 1875, total_frames)

    # Animate progressive rifle puncture (`f=1760..1875`)
    p_f = float(C.EV["soft_kevlar_pierce"])  # 1764
    e_f = float(C.EV["soft_kevlar_exit"])    # 1818
    for f in sorted(set([1681, 1758, 1764, 1785, 1818, 1845, 1875] + list(range(1760, 1846, 3)))):
        t_fr = C.smootherstep((f - (p_f - 4.0)) / 24.0)
        t_kv = C.smootherstep((f - p_f) / 30.0)
        t_rr = C.smootherstep((f - (p_f + 12.0)) / 36.0)
        t_ex = C.smootherstep((f - (p_f + 16.0)) / max(12.0, e_f - p_f))
        sk_fr4a.value = t_fr
        sk_fr4a.keyframe_insert(data_path="value", frame=f)
        sk_kev4a.value = t_kv
        sk_kev4a.keyframe_insert(data_path="value", frame=f)
        sk_rr4a.value = t_rr
        sk_rr4a.keyframe_insert(data_path="value", frame=f)
        sk_s_out.value = t_ex
        sk_s_out.keyframe_insert(data_path="value", frame=f)

    return {
        "stage4a_root": stage_root,
        "stage4a_kevlar_weave": kevlar_4a,
        "stage4a_kevlar_strand_count": s4a_strands,
        "stage4a_severed_fibers": sev_4a,
    }


def _build_witness_mannequin_bmesh(bm: bmesh.types.BMesh, mat_idx: int = 0) -> None:
    """
    Sculpt an unmistakable anatomical ballistic witness torso / shoulders / neck / chin / jaw / head
    profile facing `-X`, positioned in Stage 4B local space (`STAGE4_STEEL_ORIGIN = (75.00, 0.90, 1.35)`):
      - Upper chest sits cleanly behind the angled AR500 steel plate (`x = +0.028 .. +0.165`, `z = -0.15 .. +0.13`)
      - Neck column centered at local `(0.02, 0.0, +0.21)` => World `(75.02, 0.90, 1.56)` (`STAGE4_MANNEQUIN_NECK_WORLD`!)
      - Defined chin overhang (`x = -0.022, z = +0.245`) & sculpted cranium rising to `z = +0.390` => World `1.740` (`STAGE4_MANNEQUIN_CROWN_Z`!)
    """
    # Loft smooth anatomical cross-section slices from lower chest (`z=-0.16`) to cranium crown (`z=+0.39`)
    # Each slice: `(z, x_center, rx_front, rx_back, ry_half, chin_protrude)`
    slices: list[tuple[float, float, float, float, float, float]] = [
        (-0.160, +0.095, 0.072, 0.088, 0.165, 0.0),   # Mid-chest
        (-0.070, +0.092, 0.074, 0.090, 0.175, 0.0),   # Upper chest
        (+0.030, +0.088, 0.070, 0.086, 0.185, 0.0),   # Pectoral shelf
        (+0.105, +0.082, 0.062, 0.080, 0.178, 0.0),   # Clavicle / shoulder ridge
        (+0.140, +0.068, 0.052, 0.066, 0.105, 0.0),   # Trapezius taper into neck base
        (+0.165, +0.058, 0.046, 0.054, 0.062, 0.0),   # Lower neck (throat front at x = +0.012)
        (+0.210, +0.056, 0.044, 0.052, 0.056, 0.0),   # Mid neck (`STAGE4_MANNEQUIN_NECK_WORLD`!)
        (+0.236, +0.052, 0.048, 0.056, 0.058, 0.012), # Sub-mental throat -> jaw underside
        (+0.254, +0.044, 0.066, 0.068, 0.066, 0.018), # Sculpted chin point (`x_front ~ -0.022`)!
        (+0.285, +0.048, 0.072, 0.078, 0.074, 0.008), # Lips / mid-jaw
        (+0.312, +0.052, 0.078, 0.086, 0.078, 0.012), # Nose bridge / cheek
        (+0.340, +0.058, 0.074, 0.090, 0.080, 0.004), # Brow / forehead
        (+0.368, +0.064, 0.060, 0.078, 0.070, 0.0),   # Upper cranium
        (+0.386, +0.068, 0.034, 0.044, 0.042, 0.0),   # Crown dome
        (+0.390, +0.069, 0.006, 0.008, 0.008, 0.0),   # Apex cap (`Z_world = 1.740`!)
    ]
    n_seg = 24
    rings: list[list[bmesh.types.BMVert]] = []
    for z_s, xc, rxf, rxb, ry, chin_p in slices:
        ring: list[bmesh.types.BMVert] = []
        for s in range(n_seg):
            ang = math.tau * s / float(n_seg)
            ca = math.cos(ang)  # -1 = front (-X), +1 = back (+X)
            sa = math.sin(ang)
            rx = rxf if ca < 0.0 else rxb
            # Sculpted front chin/nose prominence strictly on front arc (`ca < -0.5`)
            protrude = chin_p * max(0.0, (-ca - 0.5) * 2.0) ** 1.6 if ca < -0.5 else 0.0
            px = xc + ca * rx - protrude
            py = sa * ry
            ring.append(bm.verts.new((px, py, z_s)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        r0 = rings[r_i]
        r1 = rings[r_i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = int(mat_idx)
            f.smooth = True

    try:
        fb = bm.faces.new(list(reversed(rings[0])))
        fb.material_index = int(mat_idx)
        fb.smooth = False
    except ValueError:
        pass
    try:
        ft = bm.faces.new(rings[-1])
        ft.material_index = int(mat_idx)
        ft.smooth = True
    except ValueError:
        pass


def _build_stage4b_ar500_steel_spall(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 4B (`STAGE4_STEEL_ORIGIN = (75.00, +0.90, 1.35)`, Beat 5B `f=1876..2070`):
      - Angled raw **AR500 steel ballistic plate** (`ar500_steel` + radial impact gouge
        `ar500_spall_scar` popping visible at `EV["steel_spall_hit"] = 1944`) in a test clamp
      - Sculpted **ballistic witness torso/neck/chin mannequin** (`witness_mannequin`) directly
        behind/above so viewers immediately see the upward `+Z` spall threat!
      - `36` fiery upward metallic spall streaks driven by `C.stage4b_spall_progress_at(f)` +
        neck hazard nicks appearing at `EV["steel_spall_neck_pass"] = 1992`!
    """
    sx, sy, sz = C.STAGE4_STEEL_ORIGIN
    hit_f = C.EV["steel_spall_hit"]        # 1944
    neck_f = C.EV["steel_spall_neck_pass"] # 1992
    stage_root = _create_empty("Stage4B_AR500SteelSpall_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.58, 0.60, 0.64, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.020, 0.022, 0.026, 1.0), 0.05, 0.42)
    mat_ar500 = _get_mat(mats, "ar500_steel", "Fallback_AR500Steel", (0.14, 0.15, 0.17, 1.0), 0.92, 0.36, coat=0.08)
    mat_scar = _get_mat(
        mats,
        "ar500_spall_scar",
        "Fallback_AR500SpallScar",
        (0.84, 0.86, 0.90, 1.0),
        0.96,
        0.16,
        emission_color=(1.0, 0.44, 0.08, 1.0),
        emission_strength=3.2,
    )
    mat_mannequin = _get_mat(
        mats,
        "witness_mannequin",
        "Fallback_WitnessMannequin",
        (0.58, 0.56, 0.53, 1.0),
        0.0,
        0.48,
        coat=0.12,
        subsurface=0.10,
    )

    # A. Angled Raw AR500 Steel Plate (`8 mm` thick, tilted +9 deg back so top leans +X toward torso/neck)
    plate_tilt_rad = math.radians(9.0)
    plate_root = _create_empty(
        "Stage4B_AR500Plate_TiltRoot",
        col,
        location=(0.0, 0.0, 0.0),
        rotation=(0.0, plate_tilt_rad, 0.0),
        parent=stage_root,
    )
    bm_ar = bmesh.new()
    _add_sapi_plate_bmesh(
        bm_ar,
        width_y=0.220,
        height_z=0.256,
        thickness_x=0.0082,
        corner_cut=0.044,
        bevel=0.0014,
        center=(+0.0041, 0.0, 0.0),
        face_mat_idx=0,
        edge_mat_idx=0,
        smooth=False,
    )
    ar500_obj = _finalize_bmesh(
        "Stage4B_AR500_SteelPlate",
        bm_ar,
        [mat_ar500],
        col,
        parent=plate_root,
        smooth=False,
        shadow=True,
    )
    _set_visibility_window(ar500_obj, 1876, 2070, total_frames)

    # Impact Gouge / Radial Splash Scar (`ar500_spall_scar`) appearing cleanly at `f=1944`!
    bm_sc = bmesh.new()
    rng_sc = random.Random(1944)
    segs_sc = 20
    r_inner = [
        bm_sc.verts.new((-0.0008, 0.0042 * math.cos(math.tau * s / segs_sc), 0.0042 * math.sin(math.tau * s / segs_sc)))
        for s in range(segs_sc)
    ]
    r_mid = [
        bm_sc.verts.new(
            (
                -0.0014,
                (0.012 + rng_sc.uniform(-0.002, 0.003)) * math.cos(math.tau * s / segs_sc),
                (0.012 + rng_sc.uniform(-0.002, 0.003)) * math.sin(math.tau * s / segs_sc),
            )
        )
        for s in range(segs_sc)
    ]
    r_out = [
        bm_sc.verts.new(
            (
                -0.0002,
                (0.024 + rng_sc.uniform(-0.004, 0.006)) * math.cos(math.tau * s / segs_sc),
                (0.024 + rng_sc.uniform(-0.004, 0.006)) * math.sin(math.tau * s / segs_sc),
            )
        )
        for s in range(segs_sc)
    ]
    for s in range(segs_sc):
        sn = (s + 1) % segs_sc
        for f_pts in ((r_inner[s], r_inner[sn], r_mid[sn], r_mid[s]), (r_mid[s], r_mid[sn], r_out[sn], r_out[s])):
            f = bm_sc.faces.new(f_pts)
            f.material_index = 0
            f.smooth = True
    try:
        fc = bm_sc.faces.new(r_inner)
        fc.material_index = 0
        fc.smooth = True
    except ValueError:
        pass
    # Radial hot splash streaks etched upward along the steel strike face
    for k_i in range(10):
        ang = math.radians(30.0 + k_i * 13.5) + rng_sc.uniform(-0.08, 0.08)
        r_len = rng_sc.uniform(0.032, 0.072)
        p0 = Vector((-0.0010, 0.006 * math.cos(ang), 0.006 * math.sin(ang)))
        p1 = Vector((-0.0007, r_len * math.cos(ang), r_len * math.sin(ang)))
        _add_tube_along_points(bm_sc, [p0, p1], radii=[0.0015, 0.00035], sides=4, mat_idx=0, cap_ends=True, smooth=True)

    spall_scar_obj = _finalize_bmesh(
        "Stage4B_AR500_SpallScar",
        bm_sc,
        [mat_scar],
        col,
        parent=plate_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(spall_scar_obj, hit_f, 2070, total_frames)

    # B. Test Clamp & Pedestal Support (strictly below plate bottom `z <= -0.135`, zero obstruction!)
    bm_cl4b = bmesh.new()
    _add_beveled_box(bm_cl4b, (0.048, 0.236, 0.022), (0.004, 0.0, -0.140), bevel=0.0020, segs=2, mat_idx=0)
    for by in (-0.075, 0.0, +0.075):
        _add_hex_bolt(bm_cl4b, (-0.021, by, -0.140), axis="X", radius=0.0046, height=0.0045, mat_idx=0)
    # Rear steel spine column supporting witness mannequin & lower clamp
    _add_beveled_box(bm_cl4b, (0.054, 0.054, 1.24), (0.095, 0.0, -0.76), bevel=0.003, segs=2, mat_idx=0)
    _add_beveled_box(bm_cl4b, (0.120, 0.048, 0.022), (0.050, 0.0, -0.146), bevel=0.0020, segs=2, mat_idx=1)
    clamp_4b = _finalize_bmesh(
        "Stage4B_SteelClamp", bm_cl4b, [mat_steel, mat_polymer], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(clamp_4b, 1876, 2070, total_frames)

    # C. Sculpted Ballistic Witness Torso / Neck / Chin Mannequin (`witness_mannequin`)
    bm_man = bmesh.new()
    _build_witness_mannequin_bmesh(bm_man, mat_idx=0)
    mannequin_obj = _finalize_bmesh(
        "Stage4B_Witness_Mannequin",
        bm_man,
        [mat_mannequin],
        col,
        parent=stage_root,
        smooth=True,
        shadow=True,
    )
    _set_visibility_window(mannequin_obj, 1876, 2070, total_frames)

    # Diegetic Crimson-Orange Spall Hazard Nicks on witness neck/jaw appearing at `EV["steel_spall_neck_pass"]=1992`
    bm_nk = bmesh.new()
    for ny_o, nz_o, n_len in ((-0.014, +0.195, 0.018), (+0.004, +0.212, 0.024), (+0.016, +0.228, 0.016), (-0.008, +0.244, 0.014)):
        _add_tube_along_points(
            bm_nk,
            [Vector((+0.011, ny_o, nz_o - n_len * 0.5)), Vector((+0.008, ny_o * 1.15, nz_o + n_len * 0.5))],
            radii=[0.0014, 0.0006],
            sides=5,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
        )
    neck_nicks_obj = _finalize_bmesh(
        "Stage4B_WitnessNeck_SpallNicks",
        bm_nk,
        [accent["spall_nick"]],
        col,
        parent=stage_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(neck_nicks_obj, neck_f, 2070, total_frames)

    # D. `36` Fiery Upward (`+Z`) Metallic Spall Fragment Streaks blasting parallel to AR500 face past neck & chin!
    spall_objs: list[bpy.types.Object] = []
    rng_sp = random.Random(1992)
    # Tangent vector upward along tilted plate face (`+Z` tilted slightly `+X` by `plate_tilt_rad` right toward neck!)
    up_x = math.sin(plate_tilt_rad)
    up_z = math.cos(plate_tilt_rad)
    spall_frames = sorted(set([hit_f, hit_f + 8, hit_f + 22, neck_f, hit_f + 72, 2045, 2070] + list(range(hit_f, 2071, 6))))

    for i_sp in range(36):
        # 24 primary lethal streaks fire in a tight upward `+Z` fan aimed right across the neck/chin (`Z=+0.15..+0.42`)!
        # 12 secondary sparks spray sideways/downward along the flat plate face for authentic 360-deg steel splash!
        if i_sp < 24:
            fan_ang = rng_sp.uniform(-0.34, 0.34)  # Narrow upward cone past neck & chin!
            v_dir = Vector(
                (
                    up_x * math.cos(fan_ang) - rng_sp.uniform(0.02, 0.14),
                    math.sin(fan_ang) * rng_sp.uniform(0.35, 0.85),
                    up_z * math.cos(fan_ang),
                )
            ).normalized()
            max_dist = rng_sp.uniform(0.34, 0.54)
        else:
            az = math.tau * (i_sp - 24) / 12.0 + rng_sp.uniform(-0.2, 0.2)
            v_dir = Vector((-rng_sp.uniform(0.06, 0.22), math.cos(az), math.sin(az))).normalized()
            max_dist = rng_sp.uniform(0.18, 0.32)

        s_len = rng_sp.uniform(0.026, 0.056) if i_sp < 24 else rng_sp.uniform(0.016, 0.032)
        s_rad = rng_sp.uniform(0.0010, 0.0020)
        bm_s = bmesh.new()
        _add_tube_along_points(
            bm_s,
            [Vector((0.0, 0.0, 0.0)), v_dir * (s_len * 0.45), v_dir * s_len],
            radii=[s_rad * 0.22, s_rad, s_rad * 0.15],
            sides=5,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
        )
        sp_o = _finalize_bmesh(
            f"Stage4B_SpallStreak_{i_sp:02d}",
            bm_s,
            [accent["spall_streak"]],
            col,
            location=(-0.004, 0.0, 0.0),
            parent=stage_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(sp_o, hit_f, 2070, total_frames)

        stagger = rng_sp.uniform(0.0, 0.14)
        for f in spall_frames:
            prog = C.stage4b_spall_progress_at(f)
            u = C.clamp((prog - stagger) / max(0.05, 1.0 - stagger))
            dist = max_dist * (0.35 * u + 0.65 * (1.0 - (1.0 - u) ** 1.6))
            pos = Vector((-0.004, 0.0, 0.0)) + v_dir * dist
            sc = max(0.08, math.sin(min(1.0, u * 1.05) * math.pi) * 1.20) if prog > 0.0 else 0.08
            sp_o.location = pos
            sp_o.scale = (sc, sc, sc)
            sp_o.keyframe_insert(data_path="location", frame=f)
            sp_o.keyframe_insert(data_path="scale", frame=f)
        spall_objs.append(sp_o)

    return {
        "stage4b_root": stage_root,
        "stage4b_ar500_plate": ar500_obj,
        "stage4b_spall_scar": spall_scar_obj,
        "stage4b_mannequin": mannequin_obj,
        "stage4b_neck_nicks": neck_nicks_obj,
        "stage4b_spall_streaks": spall_objs,
    }


def _build_stage4c_ceramic_voronoi_climax(
    root: bpy.types.Object,
    col: bpy.types.Collection,
    mats: dict[str, Any],
    accent: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, Any]:
    """
    Build Stage 4C (`STAGE4_CERAMIC_ORIGIN = (75.00, -0.95, 1.35)`, Beat 6 CLIMAX `f=2071..2520`):
      - Full 6-layer Level IV ESAPI test rig:
        1. `EXACT` Boolean Cordura front wrap (`cordura_1000d`)
        2. `2 mm` Anti-Spall Polyurea Coat stepped bezel (`antispall_coat`)
        3. `10 mm` **36-shard baked `studio_physics.shatter_mesh_voronoi` SiC ceramic plate**
           triggering at `EV["ceramic_shatter_hit"] = 2178` with ACTIVE RigidBody shards +
           PASSIVE UHMWPE & gantry shelf colliders + `0.08x` slow-mo `rbw.time_scale = 0.14`
        4. Ceramic Dwell & Tip-Erosion plasma glow ring (`EV["ceramic_dwell_start"] = 2148`,
           driven smoothly by `C.stage4c_dwell_factor_at(f)`)
        5. Flexing `1.8 mm` amber `Epoxy Bond` delamination seam (`EXACT` Boolean central aperture)
        6. `16 mm` laminated `UHMWPE` backer + `8 mm` `Trauma Foam` + `5 mm` `3D Spacer Mesh`,
           all 4 rear layers flexing synchronously with `"CatcherBulge"` driven by
           `C.stage4c_uhmwpe_bulge_m_at(f)` (`0 -> 18 mm`)
      - `44` hot ceramic dwell (`12`) + Voronoi shatter (`32`) sparks (`spark_amber`)!
    """
    sx, sy, sz = C.STAGE4_CERAMIC_ORIGIN
    dwell_f = C.EV["ceramic_dwell_start"]  # 2148
    hit_f = C.EV["ceramic_shatter_hit"]    # 2178
    stage_root = _create_empty("Stage4C_LevelIV_CeramicClimax_Root", col, location=(sx, sy, sz), parent=root)

    mat_steel = _get_mat(mats, "brushed_steel", "Fallback_BrushedSteel", (0.58, 0.60, 0.64, 1.0), 0.94, 0.24)
    mat_polymer = _get_mat(mats, ("glock_polymer", "tactical_polymer"), "Fallback_Polymer", (0.016, 0.018, 0.022, 1.0), 0.05, 0.42)
    mat_cordura = _get_mat(mats, "cordura_1000d", "Fallback_Cordura1000D", (0.014, 0.016, 0.020, 1.0), 0.0, 0.84)
    mat_antispall = _get_mat(mats, "antispall_coat", "Fallback_AntiSpall", (0.024, 0.028, 0.026, 1.0), 0.0, 0.68)
    mat_sic = _get_mat(mats, "sic_ceramic", "Fallback_SiC", (0.038, 0.042, 0.050, 1.0), 0.18, 0.34, coat=0.08)
    mat_frac = _get_mat(mats, "sic_fracture_core", "Fallback_SiCFrac", (0.50, 0.54, 0.60, 1.0), 0.35, 0.16, coat=0.45)
    mat_epoxy = _get_mat(mats, "epoxy_bond", "Fallback_EpoxyBond", (0.48, 0.30, 0.08, 1.0), 0.0, 0.22, coat=0.65)
    mat_uhmwpe = _get_mat(mats, ("uhmwpe_backer", "uhmwpe_dyneema"), "Fallback_UHMWPE", (0.76, 0.86, 0.90, 1.0), 0.0, 0.42, coat=0.14)
    mat_uhmwpe_edge = _resolve_layer_mat(mats, "uhmwpe_laminate_edge", mat_uhmwpe)
    mat_foam = _get_mat(mats, ("trauma_foam", "eva_trauma_foam"), "Fallback_TraumaFoam", (0.055, 0.060, 0.072, 1.0), 0.0, 0.86)
    mat_mesh3d = _get_mat(mats, "spacer_mesh_3d", "Fallback_SpacerMesh3D", (0.020, 0.024, 0.032, 1.0), 0.0, 0.78)
    mat_spark = _get_mat(
        mats,
        "spark_amber",
        "Fallback_SparkAmber",
        (1.0, 0.64, 0.14, 1.0),
        0.0,
        0.15,
        emission_color=(1.0, 0.58, 0.10, 1.0),
        emission_strength=15.0,
    )

    # A. Heavy Steel Ballistic Test Gantry (100% open on `-Y` viewing side!)
    bm_gan = bmesh.new()
    _add_beveled_box(bm_gan, (0.124, 0.300, 0.024), (0.038, +0.008, -0.148), bevel=0.0025, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.088, 0.300, 0.024), (0.028, +0.008, +0.148), bevel=0.0025, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.076, 0.032, 0.320), (0.032, +0.140, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.056, 0.056, 1.22), (0.042, +0.140, -0.76), bevel=0.003, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.056, 0.056, 1.22), (0.042, -0.132, -0.76), bevel=0.003, segs=2, mat_idx=0)
    _add_beveled_box(bm_gan, (0.018, 0.250, 0.030), (0.068, +0.008, -0.115), bevel=0.002, segs=2, mat_idx=1)
    _add_beveled_box(bm_gan, (0.018, 0.250, 0.030), (0.068, +0.008, +0.115), bevel=0.002, segs=2, mat_idx=1)
    for zr in (-0.130, +0.130):
        _add_beveled_box(bm_gan, (0.062, 0.018, 0.030), (0.026, -0.130, zr), bevel=0.002, segs=2, mat_idx=0)
    for b_i in range(4):
        by = -0.095 + b_i * 0.068
        _add_hex_bolt(bm_gan, (-0.016, by, +0.148), axis="X", radius=0.0048, height=0.0045, mat_idx=0)
        _add_hex_bolt(bm_gan, (-0.024, by, -0.148), axis="X", radius=0.0048, height=0.0045, mat_idx=0)

    gantry_obj = _finalize_bmesh(
        "Stage4C_Steel_TestGantry", bm_gan, [mat_steel, mat_polymer], col, parent=stage_root, smooth=False, shadow=True
    )
    _set_visibility_window(gantry_obj, 2071, 2520, total_frames)

    # Invisible passive RigidBody catcher shelf at lower gantry top so falling ceramic shards bounce physically!
    bm_shelf = bmesh.new()
    _add_beveled_box(bm_shelf, (0.140, 0.340, 0.024), (0.0, 0.0, 0.0), bevel=0.0, segs=1, mat_idx=0)
    shelf_col_obj = _finalize_bmesh(
        "Stage4C_GantryShelf_Collider",
        bm_shelf,
        [mat_steel],
        col,
        location=(sx + 0.036, sy + 0.008, sz - 0.148),
        smooth=False,
        shadow=False,
    )
    shelf_col_obj.hide_render = True
    if hasattr(shelf_col_obj, "visible_camera"):
        shelf_col_obj.visible_camera = False

    # B1. Layer 1: `EXACT` Boolean Jet-Black `1000D Cordura` Front Wrap Cutaway
    bm_wrap = bmesh.new()
    _add_beveled_box(bm_wrap, (0.052, 0.240, 0.280), (0.020, 0.0, 0.0), bevel=0.0025, segs=2, mat_idx=0)
    wrap_obj = _finalize_bmesh(
        "Stage4C_Cordura_FrontWrap_Cutaway", bm_wrap, [mat_cordura, mat_polymer], col, parent=stage_root, smooth=False, shadow=True
    )
    bm_wcut = bmesh.new()
    _add_beveled_box(bm_wcut, (0.088, 0.238, 0.242), (0.008, -0.028, 0.0), bevel=0.004, segs=2, mat_idx=0)
    wcut_obj = _finalize_bmesh(
        "Stage4C_Cordura_WrapCutter", bm_wcut, [mat_polymer], col, parent=stage_root, smooth=False, shadow=False
    )
    studio_physics.add_live_boolean_cutaway(wrap_obj, wcut_obj, inner_cap_material=mat_polymer, bevel_cut_m=0.0010)
    _set_visibility_window(wrap_obj, 2071, 2520, total_frames)

    # B2. Layer 2: `2 mm` Anti-Spall Polyurea Coat Stepped Bezel (`EXACT` Boolean window!)
    bm_spall = bmesh.new()
    _add_beveled_box(bm_spall, (0.0024, 0.226, 0.266), (-0.0014, 0.0, 0.0), bevel=0.0007, segs=2, mat_idx=0)
    spall_obj = _finalize_bmesh(
        "Stage4C_Layer2_AntiSpall_PolyureaCoat", bm_spall, [mat_antispall], col, parent=stage_root, smooth=False, shadow=True
    )
    bm_scut = bmesh.new()
    _add_beveled_box(bm_scut, (0.020, 0.198, 0.224), (-0.002, -0.016, 0.0), bevel=0.003, segs=2, mat_idx=0)
    scut_obj = _finalize_bmesh(
        "Stage4C_AntiSpall_Cutter", bm_scut, [mat_antispall], col, parent=stage_root, smooth=False, shadow=False
    )
    studio_physics.add_live_boolean_cutaway(spall_obj, scut_obj, inner_cap_material=mat_antispall, bevel_cut_m=0.0005)
    _set_visibility_window(spall_obj, 2071, 2520, total_frames)

    # B3. Layer 4: Flexing Amber `Epoxy Bond` Delamination Seam (`X = 75.0100..75.0118`)
    epoxy_obj = _build_subdivided_sapi_slab(
        name="Stage4C_Layer4_EpoxyBond_Interface",
        col=col,
        mat_face=mat_epoxy,
        mat_edge=mat_epoxy,
        location=(sx + 0.0109, sy, sz),
        width_y=0.222,
        height_z=0.262,
        thickness_x=0.0018,
        corner_cut=0.044,
    )
    bm_ecut = bmesh.new()
    _add_beveled_box(bm_ecut, (0.040, 0.128, 0.144), (0.0109, 0.0, 0.0), bevel=0.012, segs=3, mat_idx=0)
    ecut_obj = _finalize_bmesh(
        "Stage4C_Epoxy_DelamCutter", bm_ecut, [mat_epoxy], col, parent=stage_root, smooth=False, shadow=False
    )
    studio_physics.add_live_boolean_cutaway(epoxy_obj, ecut_obj, inner_cap_material=mat_epoxy, bevel_cut_m=0.0)
    _set_visibility_window(epoxy_obj, 2071, 2520, total_frames)

    # C. Rear Catching Stack (`UHMWPE` `16 mm` + `Trauma Foam` `8 mm` + `3D Spacer Mesh` `5 mm`)
    uhmwpe_obj = _build_subdivided_sapi_slab(
        name="Stage4C_UHMWPE_Dyneema_Backer",
        col=col,
        mat_face=mat_uhmwpe,
        mat_edge=mat_uhmwpe_edge,
        location=(sx + 0.020, sy, sz),  # World X = 75.012..75.028
        width_y=0.220,
        height_z=0.260,
        thickness_x=0.016,
        corner_cut=0.044,
    )
    foam_obj = _build_subdivided_sapi_slab(
        name="Stage4C_Layer6A_TraumaFoam_Pad",
        col=col,
        mat_face=mat_foam,
        mat_edge=mat_foam,
        location=(sx + 0.032, sy, sz),  # World X = 75.028..75.036
        width_y=0.224,
        height_z=0.264,
        thickness_x=0.008,
        corner_cut=0.043,
    )
    mesh3d_obj = _build_subdivided_sapi_slab(
        name="Stage4C_Layer6B_3DSpacerMesh_Liner",
        col=col,
        mat_face=mat_mesh3d,
        mat_edge=mat_mesh3d,
        location=(sx + 0.0385, sy, sz),  # World X = 75.036..75.041
        width_y=0.228,
        height_z=0.268,
        thickness_x=0.005,
        corner_cut=0.042,
    )
    for rear_o in (uhmwpe_obj, foam_obj, mesh3d_obj):
        _set_visibility_window(rear_o, 2071, 2520, total_frames)

    # Synchronized Shape Key `"CatcherBulge"` driven by `C.stage4c_uhmwpe_bulge_m_at(f)` across ALL 4 rear layers!
    max_bulge = C.STAGE4C_UHMWPE_MAX_BULGE_M  # 0.018 m
    b6_frames = sorted(
        set(
            [2071, dwell_f, hit_f - 1, hit_f, C.EV["uhmwpe_catch_peak"], 2520]
            + list(range(hit_f, 2320, 4))
            + list(range(2320, 2521, 12))
        )
    )
    for layer_obj, bulge_fac in ((epoxy_obj, 1.0), (uhmwpe_obj, 1.0), (foam_obj, 0.90), (mesh3d_obj, 0.82)):
        layer_obj.shape_key_add(name="Basis", from_mix=False)
        sk_b = layer_obj.shape_key_add(name="CatcherBulge", from_mix=False)
        sk_b.slider_min = 0.0
        sk_b.slider_max = 1.4
        for idx, v in enumerate(layer_obj.data.vertices):
            p = v.co.copy()
            r = math.hypot(p.y, p.z)
            if r < 0.092:
                env = math.exp(-((r / 0.046) ** 2)) * (1.0 - C.smoothstep(r / 0.092))
                p.x += max_bulge * bulge_fac * env
            sk_b.data[idx].co = p
        for f in b6_frames:
            sk_b.value = C.stage4c_uhmwpe_bulge_m_at(f) / max_bulge
            sk_b.keyframe_insert(data_path="value", frame=f)

    # D. Ceramic Interface Dwell & Tip-Erosion Plasma Contact Flare (`f=2148..2215`, `C.stage4c_dwell_factor_at(f)`)
    bm_dw = bmesh.new()
    dw_pts = [
        Vector((-0.0012, 0.014 * math.cos(math.tau * s / 18), 0.014 * math.sin(math.tau * s / 18)))
        for s in range(19)
    ]
    _add_tube_along_points(bm_dw, dw_pts, radii=0.0030, sides=6, mat_idx=0, cap_ends=False, smooth=True)
    # Hot molten tip-erosion inner core disc
    bmesh.ops.create_icosphere(
        bm_dw,
        subdivisions=2,
        radius=0.0075,
        matrix=Matrix.Translation(Vector((-0.0014, 0.0, 0.0))) @ Matrix.Diagonal((0.35, 1.0, 1.0, 1.0)),
    )
    for f in bm_dw.faces:
        f.material_index = 0
        f.smooth = True
    dwell_glow_obj = _finalize_bmesh(
        "Stage4C_Dwell_TipErosionGlow",
        bm_dw,
        [accent["dwell_plasma"]],
        col,
        parent=stage_root,
        smooth=True,
        shadow=False,
    )
    _set_visibility_window(dwell_glow_obj, dwell_f, 2215, total_frames)
    for f in range(dwell_f, 2216, 2):
        dw = C.stage4c_dwell_factor_at(f)
        sc = 0.08 + 1.25 * dw
        dwell_glow_obj.scale = (sc, sc, sc)
        dwell_glow_obj.keyframe_insert(data_path="scale", frame=f)

    # E. `10 mm` Monolithic SiC Ceramic Strike Plate (`X = 75.000..75.010`) -> REAL 36-SHARD VORONOI SHATTER!
    bm_sic = bmesh.new()
    _add_sapi_plate_bmesh(
        bm_sic,
        width_y=0.220,
        height_z=0.260,
        thickness_x=C.STAGE4C_CERAMIC_THICK_M,
        corner_cut=0.044,
        bevel=0.0014,
        center=(0.0, 0.0, 0.0),
        face_mat_idx=0,
        edge_mat_idx=0,
        smooth=False,
    )
    sic_plate = _finalize_bmesh(
        "Stage4C_SiC_Ceramic_Plate",
        bm_sic,
        [mat_sic, mat_frac],
        col,
        location=(sx + 0.005, sy, sz),  # Exact World X = 75.000..75.010!
        smooth=False,
        shadow=True,
    )

    # CRITICAL: Update view layer so `sic_plate.matrix_world` is exact before `shatter_mesh_voronoi`!
    bpy.context.view_layer.update()

    # Deterministic Bullet RigidBody World with `0.08x` dramatic slow-mo `time_scale = 0.14` during Beat 6!
    rbw = studio_physics.setup_rigidbody_world(
        frame_start=1, frame_end=total_frames, substeps_per_frame=10, solver_iterations=20
    )
    scene = bpy.context.scene
    try:
        for f_ts, ts_val in ((1, 1.0), (2070, 1.0), (2071, 0.14), (2520, 0.14), (2521, 1.0)):
            rbw.time_scale = float(ts_val)
            scene.keyframe_insert(data_path="rigidbody_world.time_scale", frame=f_ts)
        _set_fcurve_interpolation(scene, "CONSTANT", ("rigidbody_world.time_scale",))
    except Exception:
        rbw.time_scale = 0.14

    # Passive RigidBody colliders for UHMWPE backer & lower gantry shelf!
    studio_physics.add_rigidbody(
        uhmwpe_obj, body_type="PASSIVE", mass=10.0, shape="BOX", friction=0.62, restitution=0.26, collision_margin=0.0005
    )
    studio_physics.add_rigidbody(
        shelf_col_obj, body_type="PASSIVE", mass=50.0, shape="BOX", friction=0.58, restitution=0.24, collision_margin=0.0005
    )

    # REAL BAKED `studio_physics.shatter_mesh_voronoi` (**36** beveled ceramic shards, triggering at f=2178!)
    shard_objs = studio_physics.shatter_mesh_voronoi(
        sic_plate,
        shard_count=36,
        bevel_width=0.0008,
        inner_material=mat_frac,
        seed=2178,
        collection=col,
        hide_original_at_frame=hit_f,
    )
    # Restrict intact plate strictly to Beat 6 pre-shatter `[2071, hit_f - 1]`
    _set_visibility_window(sic_plate, 2071, hit_f - 1, total_frames)

    impact_center = Vector((sx + 0.005, sy, sz))
    rng_sh = random.Random(2178)
    for idx, shard in enumerate(shard_objs):
        # Strictly visible during Beat 6 post-shatter `[hit_f, 2520]`
        _set_visibility_window(shard, hit_f, 2520, total_frames)

        rb = studio_physics.add_rigidbody(
            shard,
            body_type="ACTIVE",
            mass=0.055,
            shape="CONVEX_HULL",
            friction=0.52,
            restitution=0.32,
            collision_margin=0.0004,
            kinematic_until_frame=hit_f,
        )
        rb.linear_damping = 0.14
        rb.angular_damping = 0.10
        _set_fcurve_interpolation(shard, "CONSTANT", ("rigid_body.kinematic",))

        rest_loc = shard.location.copy()
        rel = rest_loc - impact_center
        r_yz = math.hypot(rel.y, rel.z)
        if r_yz > 1e-4:
            uy, uz = rel.y / r_yz, rel.z / r_yz
        else:
            ang_fb = math.tau * idx / max(1, len(shard_objs))
            uy, uz = math.cos(ang_fb), math.sin(ang_fb)

        proximity = math.exp(-((r_yz / 0.078) ** 2))
        radial_step = 0.0020 + 0.0031 * proximity + rng_sh.uniform(-0.0003, 0.0006)
        if idx % 3 == 0 and r_yz < 0.078:
            x_step = +0.0017 + 0.0015 * proximity  # Rear fracture cone slamming physically into UHMWPE passive collider!
        else:
            x_step = -(0.0018 + 0.0027 * proximity + rng_sh.uniform(0.0, 0.0009))  # Front ceramic ejecta bloom!

        kick_step = Vector((x_step, uy * radial_step, uz * radial_step + 0.0006 * proximity))
        rot_step = Euler(
            (rng_sh.uniform(-0.055, 0.055), rng_sh.uniform(-0.065, 0.065), rng_sh.uniform(-0.055, 0.055)),
            "XYZ",
        )

        # 2-frame pre-release kinematic velocity kick (`hit-2` -> `hit-1`, LINEAR interp => crisp exact velocity!)
        shard.location = rest_loc
        shard.rotation_euler = (0.0, 0.0, 0.0)
        shard.keyframe_insert(data_path="location", frame=1)
        shard.keyframe_insert(data_path="rotation_euler", frame=1)
        shard.keyframe_insert(data_path="location", frame=hit_f - 2)
        shard.keyframe_insert(data_path="rotation_euler", frame=hit_f - 2)

        shard.location = rest_loc + kick_step
        shard.rotation_euler = rot_step
        shard.keyframe_insert(data_path="location", frame=hit_f - 1)
        shard.keyframe_insert(data_path="rotation_euler", frame=hit_f - 1)
        _set_fcurve_interpolation(shard, "LINEAR", ("location", "rotation_euler"))

    # F. `44` Hot Ceramic Dwell & Voronoi Shatter Sparks (`12` dwell grazing sparks + `32` shatter bloom sparks!)
    spark_objs: list[bpy.types.Object] = []
    rng_sp = random.Random(44556)
    for sp_i in range(44):
        is_dwell = sp_i < 12
        if is_dwell:
            # Radial grazing tip-erosion sparks spraying across front strike face during Dwell (`f=2148..2240`)!
            az = math.tau * sp_i / 12.0 + rng_sp.uniform(-0.18, 0.18)
            v_dir = Vector((-rng_sp.uniform(0.18, 0.42), math.cos(az), math.sin(az))).normalized()
            f_start = dwell_f + (sp_i % 6)
            f_end = 2245
            speed_dist = rng_sp.uniform(0.10, 0.22)
        else:
            # Main Voronoi shatter explosion sparks (`f=2178..2420`)
            idx_sh = sp_i - 12
            az = math.tau * idx_sh / 32.0 + rng_sp.uniform(-0.15, 0.15)
            cone_pitch = rng_sp.uniform(0.18, 1.18)
            dir_x = -math.cos(cone_pitch) * (0.95 if idx_sh % 4 != 0 else -0.15)
            dir_y = math.sin(cone_pitch) * math.cos(az)
            dir_z = math.sin(cone_pitch) * math.sin(az)
            v_dir = Vector((dir_x, dir_y, dir_z)).normalized()
            f_start = hit_f + rng_sp.randint(0, 6)
            f_end = 2420
            speed_dist = rng_sp.uniform(0.15, 0.36)

        streak_len = rng_sp.uniform(0.016, 0.040)
        streak_rad = rng_sp.uniform(0.00075, 0.00145)
        bm_sp = bmesh.new()
        pts_sp = [
            Vector((0.0, 0.0, 0.0)),
            v_dir * (streak_len * 0.35),
            v_dir * (streak_len * 0.78),
            v_dir * streak_len,
        ]
        _add_tube_along_points(
            bm_sp,
            pts_sp,
            radii=[streak_rad * 0.24, streak_rad, streak_rad * 0.85, streak_rad * 0.12],
            sides=5,
            mat_idx=0,
            cap_ends=True,
            smooth=True,
        )
        sp_obj = _finalize_bmesh(
            f"Stage4C_CeramicSpark_{sp_i:02d}",
            bm_sp,
            [mat_spark],
            col,
            location=(0.002 if not is_dwell else -0.001, 0.0, 0.0),
            parent=stage_root,
            smooth=True,
            shadow=False,
        )
        _set_visibility_window(sp_obj, f_start, f_end, total_frames)

        span_f = float(max(1, f_end - f_start))
        key_fs = sorted(set([f_start, f_start + 12, f_start + 30, f_start + int(span_f * 0.55), f_end]))
        origin_sp = Vector((0.002 if not is_dwell else -0.001, 0.0, 0.0))
        for f in key_fs:
            dt_n = C.clamp((f - f_start) / span_f)
            dist = speed_dist * (1.0 - (1.0 - dt_n) ** 1.85)
            pos = origin_sp + v_dir * dist + Vector((0.0, 0.0, -0.052 * (dt_n ** 2)))
            if pos.x > 0.011:
                pos.x = 0.011
            sc = max(0.06, math.sin(min(1.0, dt_n * 1.15) * math.pi) * 1.18) if f > f_start else 0.16
            sp_obj.location = pos
            sp_obj.scale = (sc, sc, sc)
            sp_obj.keyframe_insert(data_path="location", frame=f)
            sp_obj.keyframe_insert(data_path="scale", frame=f)
        spark_objs.append(sp_obj)

    return {
        "stage4c_root": stage_root,
        "stage4c_gantry": gantry_obj,
        "stage4c_cordura_wrap": wrap_obj,
        "stage4c_dwell_glow": dwell_glow_obj,
        "stage4c_sic_plate": sic_plate,
        "stage4c_sic_shards": shard_objs,
        "stage4c_uhmwpe_backer": uhmwpe_obj,
        "stage4c_rear_layers": (epoxy_obj, uhmwpe_obj, foam_obj, mesh3d_obj),
        "stage4c_sparks": spark_objs,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Public Entrypoint
# ─────────────────────────────────────────────────────────────────────────────

def build_armor_and_physics(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build all 4 spatial armor & ballistic physics stages for `how-bulletproof-jacket-works-explained`:
      - Stage 1 & 7: SWAT Tactical 7-Layer Jet-Black MOLLE Carrier + f=204 Crater + Beat 7 Cracked SiC Plate
      - Stage 2: Exploded 7-Layer Floating Engineering Cutaway + Sequential Glowing Rim Brackets
      - Stage 3: 252-Spline 3D Woven Kevlar Supersonic Stress-Wave + NIJ Roma Plastilina #1 Clay (34mm / 44mm Caliper)
      - Stage 4: 4A Soft Kevlar Rifle Pierce + 4B AR500 Steel Upward Spall & Witness Mannequin +
        4C Level IV SiC Dwell & 36-Shard Baked Voronoi Shatter + 44 Sparks + 18mm UHMWPE Catch!
    """
    armor_root = _create_empty("Hero_Armor_And_Physics_Root", col)
    bold_font = _resolve_bold_font()
    accent = _build_local_accent_mats(mats)

    res: dict[str, Any] = {"armor_root": armor_root}
    res.update(_build_stage1_swat_vest_and_beat7_plate(armor_root, col, mats, accent, bold_font, total_frames))
    res.update(_build_stage2_exploded_seven_layers(armor_root, col, mats, total_frames))
    res.update(_build_stage3_stress_wave_and_clay(armor_root, col, mats, bold_font, total_frames))
    res.update(_build_stage4a_soft_kevlar_pierce(armor_root, col, mats, total_frames))
    res.update(_build_stage4b_ar500_steel_spall(armor_root, col, mats, accent, total_frames))
    res.update(_build_stage4c_ceramic_voronoi_climax(armor_root, col, mats, accent, total_frames))

    print(
        f"[layers_and_physics_asset] Built all 4 stages: "
        f"Stage1=SWAT 7-Layer MOLLE Vest + Beat7 Cracked Plate, "
        f"Stage2={len(res['stage2_layer_roots'])} Exploded Floating Layers, "
        f"Stage3={res['stage3_kevlar_strand_count']} 3D Kevlar Stress-Wave Splines + NIJ Clay (34mm/44mm), "
        f"Stage4A={res['stage4a_kevlar_strand_count']} Strands + 30 Severed Tips, "
        f"Stage4B=AR500 + {len(res['stage4b_spall_streaks'])} Upward Spall + Witness Mannequin, "
        f"Stage4C={len(res['stage4c_sic_shards'])} Baked Voronoi SiC Shards + {len(res['stage4c_sparks'])} Sparks.",
        flush=True,
    )
    return res
