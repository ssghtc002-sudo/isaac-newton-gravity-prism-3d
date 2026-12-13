"""cornershot_mat_xray.py — Animated Crystal-Clear Optical X-Ray Shells & Sequential Gold Highlight Shaders
for Episode #7 `cornershot-hinge-gun` (Blender 5.3.0 Cycles, STRICT <= 240 lines).

Zero Voronoi; 100% Blender 5.3 `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA); shadow-ray bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import cornershot_contract as C
import studio_animation as SA

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _key_value_envelope(
    val_node: Any,
    f_in_s: int,
    f_in_e: int,
    f_out_s: int,
    f_out_e: int,
    peak: float = 1.0,
) -> None:
    """Smoothly animate a `ShaderNodeValue` (`0 -> peak -> 0`) across Beat 3 X-ray window."""
    sock = val_node.outputs[0]
    pts = (
        (1, 0.0),
        (f_in_s, 0.0),
        (f_in_e, float(peak)),
        (f_out_s, float(peak)),
        (f_out_e, 0.0),
        (C.TOTAL_FRAMES, 0.0),
    )
    for frame, val in pts:
        sock.default_value = val
        sock.keyframe_insert("default_value", frame=int(frame))


def wrap_material_with_xray(
    src_mat: Any,
    new_name: str,
    rim_rgba: RGBA = (0.28, 0.62, 1.0, 1.0),
    tint_rgba: RGBA = (0.88, 0.94, 1.0, 1.0),
    max_xray: float = 0.96,
    rim_emit: float = 0.24,
    f_in_s: int = 474,
    f_in_e: int = 496,
    f_out_s: int = 724,
    f_out_e: int = 746,
) -> Any:
    """Clone `src_mat` and splice an animated crystal-clear optical Fresnel X-ray shader + shadow bypass."""
    old = bpy.data.materials.get(new_name)
    if old is not None:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = src_mat.copy()
    mat.name = new_name
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return mat
    solid_sock = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    # Animated X-ray drive [0.0 in Beats 1/2/4 -> max_xray across Beat 3]
    x_val = nt.nodes.new("ShaderNodeValue")
    x_val.name = "XRay_Amount"
    x_val.outputs[0].default_value = 0.0
    _key_value_envelope(x_val, f_in_s, f_in_e, f_out_s, f_out_e, peak=max_xray)

    # Crystal-clear ghost glass: 95% transparent core + crisp cool-ice Fresnel silhouette rim
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation, pw.use_clamp = "POWER", True
    pw.inputs[1].default_value = 2.85
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])

    rim_mr = nt.nodes.new("ShaderNodeMapRange")
    rim_mr.clamp = True
    rim_mr.inputs["From Min"].default_value, rim_mr.inputs["From Max"].default_value = 0.0, 1.0
    rim_mr.inputs["To Min"].default_value, rim_mr.inputs["To Max"].default_value = 0.022, 0.42
    nt.links.new(pw.outputs["Value"], rim_mr.inputs["Value"])

    # Attenuate backfacing internal walls so overlapping shells stay razor-clear
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    bf_mr = nt.nodes.new("ShaderNodeMapRange")
    bf_mr.clamp = True
    bf_mr.inputs["To Min"].default_value, bf_mr.inputs["To Max"].default_value = 1.0, 0.14
    nt.links.new(geom.outputs["Backfacing"], bf_mr.inputs["Value"])

    rim_fac = nt.nodes.new("ShaderNodeMath")
    rim_fac.operation, rim_fac.use_clamp = "MULTIPLY", True
    nt.links.new(rim_mr.outputs["Result"], rim_fac.inputs[0])
    nt.links.new(bf_mr.outputs["Result"], rim_fac.inputs[1])

    rim_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rim_bsdf.inputs["Base Color"].default_value = rim_rgba
    rim_bsdf.inputs["Roughness"].default_value = 0.04
    rim_bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in rim_bsdf.inputs:
        rim_bsdf.inputs["Specular IOR Level"].default_value = 0.90
    if "Coat Weight" in rim_bsdf.inputs:
        rim_bsdf.inputs["Coat Weight"].default_value = 1.0
        rim_bsdf.inputs["Coat Roughness"].default_value = 0.02
    if "Emission Color" in rim_bsdf.inputs:
        rim_bsdf.inputs["Emission Color"].default_value = rim_rgba
        rim_bsdf.inputs["Emission Strength"].default_value = float(rim_emit)

    tr_tint = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_tint.inputs["Color"].default_value = tint_rgba

    ghost_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rim_fac.outputs["Value"], ghost_mix.inputs["Fac"])
    nt.links.new(tr_tint.outputs["BSDF"], ghost_mix.inputs[1])
    nt.links.new(rim_bsdf.outputs["BSDF"], ghost_mix.inputs[2])

    # Blend Solid PBR -> Crystal-Clear Ghost X-Ray via XRay_Amount
    vis_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(x_val.outputs[0], vis_mix.inputs["Fac"])
    nt.links.new(solid_sock, vis_mix.inputs[1])
    nt.links.new(ghost_mix.outputs["Shader"], vis_mix.inputs[2])

    # Animated Shadow-Ray Bypass: casts full shadows when solid, zero dark shadow during Beat 3 X-ray
    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_fac = nt.nodes.new("ShaderNodeMath")
    sh_fac.operation, sh_fac.use_clamp = "MULTIPLY", True
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_fac.inputs[0])
    nt.links.new(x_val.outputs[0], sh_fac.inputs[1])

    tr_sh = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    sh_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sh_fac.outputs["Value"], sh_mix.inputs["Fac"])
    nt.links.new(vis_mix.outputs["Shader"], sh_mix.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], sh_mix.inputs[2])
    nt.links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_highlight_metal(
    name: str,
    base_rgba: RGBA,
    rough_lo: float,
    rough_hi: float,
    brush_scale: VEC3,
    f_start: int,
    f_peak: int,
    f_end: int,
    peak_emit: float,
    emit_rgba: RGBA = (1.0, 0.56, 0.045, 1.0),
    local_root: Any = None,
) -> Any:
    """Machined metal with vivid AgX warm-gold sequential diegetic highlight pulse (`SA.animate_highlight_pulse`)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = brush_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.8
    ns.inputs["Detail"].default_value = 7.0
    ns.inputs["Roughness"].default_value = 0.54
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.clamp = True
    r_mr.inputs["From Min"].default_value, r_mr.inputs["From Max"].default_value = 0.20, 0.80
    r_mr.inputs["To Min"].default_value, r_mr.inputs["To Max"].default_value = rough_lo, rough_hi
    nt.links.new(ns.outputs["Fac"], r_mr.inputs["Value"])

    # Drive sequential golden highlight wave with studio_animation.animate_highlight_pulse
    hl_val = nt.nodes.new("ShaderNodeValue")
    hl_val.name = f"HL_Pulse_{name}"
    hl_val.outputs[0].default_value = 0.0
    SA.animate_highlight_pulse(hl_val, f_start, f_peak, f_end, peak_val=peak_emit, base_val=0.0)
    # Clamp baseline outside pulse window so Cycles never extrapolates negative values
    for f_pin in (1, max(1, f_start - 1), min(C.TOTAL_FRAMES, f_end + 1), C.TOTAL_FRAMES):
        hl_val.outputs[0].default_value = 0.0
        hl_val.outputs[0].keyframe_insert("default_value", frame=int(f_pin))

    # Subtle Fresnel modulation keeps 3D bevels & metallic relief crisp even at peak golden glow
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    fres_mr = nt.nodes.new("ShaderNodeMapRange")
    fres_mr.clamp = True
    fres_mr.inputs["To Min"].default_value, fres_mr.inputs["To Max"].default_value = 0.72, 1.38
    nt.links.new(lw.outputs["Facing"], fres_mr.inputs["Value"])

    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    nt.links.new(hl_val.outputs[0], em_mul.inputs[0])
    nt.links.new(fres_mr.outputs["Result"], em_mul.inputs[1])

    # Shift Base Color slightly warmer gold when pulse is active (Blender 5.3 Mix RGBA: [6]/[7]->[2])
    pulse_norm = nt.nodes.new("ShaderNodeMapRange")
    pulse_norm.clamp = True
    pulse_norm.inputs["From Min"].default_value, pulse_norm.inputs["From Max"].default_value = 0.0, max(1.0, peak_emit)
    nt.links.new(hl_val.outputs[0], pulse_norm.inputs["Value"])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = base_rgba
    col_mix.inputs[7].default_value = (1.0, 0.76, 0.24, 1.0)
    nt.links.new(pulse_norm.outputs["Result"], col_mix.inputs[0])

    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.96
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.32
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.024, 0.00010
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_xray_and_highlight_materials(
    base_mats: dict[str, Any],
    local_roots: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build Beat-3 crystal-clear X-ray housing shells + 4 sequential glowing trigger-chain metals."""
    hero = (local_roots or {}).get("hero")
    front = (local_roots or {}).get("front") or hero
    return {
        "xray_receiver_polymer": wrap_material_with_xray(
            base_mats["chassis_polymer"], "Mat_CornerShot_XRay_Receiver_Poly",
            rim_rgba=(0.30, 0.64, 1.0, 1.0), tint_rgba=(0.92, 0.96, 1.0, 1.0), max_xray=0.97, rim_emit=0.22,
        ),
        "xray_receiver_anodized": wrap_material_with_xray(
            base_mats["chassis_anodized"], "Mat_CornerShot_XRay_Receiver_CNC",
            rim_rgba=(0.34, 0.68, 1.0, 1.0), tint_rgba=(0.90, 0.95, 1.0, 1.0), max_xray=0.96, rim_emit=0.26,
        ),
        "xray_hinge_steel": wrap_material_with_xray(
            base_mats["hinge_cnc_steel"], "Mat_CornerShot_XRay_Hinge_Steel",
            rim_rgba=(0.42, 0.76, 1.0, 1.0), tint_rgba=(0.92, 0.97, 1.0, 1.0), max_xray=0.96, rim_emit=0.30,
        ),
        "xray_glock_frame_poly": wrap_material_with_xray(
            base_mats["chassis_polymer"], "Mat_CornerShot_XRay_Glock_Frame",
            rim_rgba=(0.32, 0.66, 1.0, 1.0), tint_rgba=(0.92, 0.96, 1.0, 1.0), max_xray=0.97, rim_emit=0.24,
        ),
        "xray_glock_slide": wrap_material_with_xray(
            base_mats["glock_slide_steel"], "Mat_CornerShot_XRay_Glock_Slide",
            rim_rgba=(0.38, 0.72, 1.0, 1.0), tint_rgba=(0.91, 0.96, 1.0, 1.0), max_xray=0.96, rim_emit=0.28,
        ),
        "xray_glock_barrel": wrap_material_with_xray(
            base_mats["hinge_cnc_steel"], "Mat_CornerShot_XRay_Glock_Barrel",
            rim_rgba=(0.56, 0.68, 0.84, 1.0), tint_rgba=(0.86, 0.91, 0.98, 1.0), max_xray=0.72, rim_emit=0.14,
        ),
        # 4 Sequential Zack D. Films Warm-Gold Highlight Stages (exact mechanical firing order!)
        "hl_rear_trigger": _build_highlight_metal(
            "Mat_CornerShot_HL_Rear_Trigger", (0.82, 0.84, 0.88, 1.0), 0.11, 0.18, (18.0, 260.0, 260.0),
            f_start=500, f_peak=536, f_end=572, peak_emit=7.8, emit_rgba=(1.0, 0.56, 0.04, 1.0), local_root=hero,
        ),
        "hl_rear_rod": _build_highlight_metal(
            "Mat_CornerShot_HL_Rear_Rod_Brass", (0.96, 0.73, 0.22, 1.0), 0.09, 0.15, (14.0, 320.0, 320.0),
            f_start=538, f_peak=582, f_end=622, peak_emit=7.8, emit_rgba=(1.0, 0.58, 0.04, 1.0), local_root=hero,
        ),
        "hl_hinge_chain": _build_highlight_metal(
            "Mat_CornerShot_HL_Hinge_Chain", (0.90, 0.92, 0.96, 1.0), 0.08, 0.14, (22.0, 280.0, 280.0),
            f_start=590, f_peak=634, f_end=672, peak_emit=8.4, emit_rgba=(1.0, 0.60, 0.05, 1.0), local_root=hero,
        ),
        "hl_front_trig": _build_highlight_metal(
            "Mat_CornerShot_HL_Front_Trigger_Sear", (0.92, 0.80, 0.36, 1.0), 0.09, 0.15, (16.0, 280.0, 280.0),
            f_start=642, f_peak=685, f_end=722, peak_emit=9.2, emit_rgba=(1.0, 0.54, 0.035, 1.0), local_root=front,
        ),
    }
