"""cardoor_mat_vfx.py — Pure Transparent-Emission Sparks & Contact Glow, Tempered Glass Hairlines & Dust (<= 300 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

import cardoor_contract as C  # noqa: E402


def new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (720, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _new_pure_mat(name: str) -> tuple[Any, Any, Any]:
    """Create a shader material with ZERO Principled/Diffuse BSDF (pure Emission + Transparent VFX)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    return mat, nt, out


def s_math(nt: Any, op: str, a: Any, b: Any) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if isinstance(b, (int, float)):
        n.inputs[1].default_value = float(b)
    else:
        nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def bypass_shadow(nt: Any, shader_out: Any, transp_out: Any, out_node: Any) -> None:
    lp, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_out, mix_sh.inputs[1])
    nt.links.new(transp_out, mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])


def _abs_dot_ni(nt: Any, power_exp: float) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_n = nt.nodes.new("ShaderNodeVectorMath")
    dot_n.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot_n.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot_n.inputs[1])
    abs_n = nt.nodes.new("ShaderNodeMath")
    abs_n.operation = "ABSOLUTE"
    nt.links.new(dot_n.outputs["Value"], abs_n.inputs[0])
    return s_math(nt, "POWER", abs_n.outputs["Value"], power_exp)


def _build_tempered_glass(
    name: str, transp_rgb: tuple[float, float, float], gloss_rgb: tuple[float, float, float],
    rough: float, min_refl: float, fres_scale: float,
    highlight_key: str | None = None, hl_strength: float = 0.0,
) -> Any:
    """TIR-proof crystal-clear tempered automotive glass (`Transparent + Fresnel Glossy`) + optional tight rim glint."""
    mat, nt, out = _new_pure_mat(name)
    transp, gloss, fres = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeFresnel")
    transp.inputs["Color"].default_value = (*transp_rgb, 1.0)
    gloss.inputs["Color"].default_value = (*gloss_rgb, 1.0)
    gloss.inputs["Roughness"].default_value = float(rough)
    fres.inputs["IOR"].default_value = 1.52
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(min_refl), float(fres_scale)
    nt.links.new(fres.outputs["Fac"], mr.inputs["Value"])
    mix_g = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix_g.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_g.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_g.inputs[2])
    sh_out = mix_g.outputs["Shader"]
    if highlight_key and hl_strength > 0.0:
        lw, val, em, add_s = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
        lw.inputs["Blend"].default_value = 0.42
        em.inputs["Color"].default_value = (0.18, 0.96, 0.84, 1.0)
        rim = s_math(nt, "POWER", lw.outputs["Facing"], 7.2)
        nt.links.new(s_math(nt, "MULTIPLY", rim, val.outputs[0]), em.inputs["Strength"])
        nt.links.new(sh_out, add_s.inputs[0])
        nt.links.new(em.outputs["Emission"], add_s.inputs[1])
        sh_out = add_s.outputs["Shader"]
        v_out = val.outputs[0]
        for fi in range(1, C.TOTAL_FRAMES + 1, 4):
            v_out.default_value = float(C.highlight_weights(float(fi)).get(highlight_key, 0.0) * hl_strength)
            v_out.keyframe_insert("default_value", frame=fi)
        v_out.default_value = 0.0
        v_out.keyframe_insert("default_value", frame=C.TOTAL_FRAMES)
    bypass_shadow(nt, sh_out, transp.outputs["BSDF"], out)
    return mat


def _build_glass_crack_mat(name: str) -> Any:
    """Razor-thin internal stress hairline Fresnel glint (`Emission=0.05`, specular only — ZERO frosted saw-blade!)."""
    mat, nt, out = _new_pure_mat(name)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    em = nt.nodes.new("ShaderNodeEmission")
    fres = nt.nodes.new("ShaderNodeFresnel")
    transp.inputs["Color"].default_value = (0.96, 0.99, 0.98, 1.0)
    gloss.inputs["Color"].default_value = (0.86, 0.96, 0.93, 1.0)
    gloss.inputs["Roughness"].default_value = 0.06
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.88, 0.97, 0.95, 1.0), 0.05
    fres.inputs["IOR"].default_value = 1.54
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.14, 0.62
    nt.links.new(fres.outputs["Fac"], mr.inputs["Value"])
    add_s, mix_s = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gloss.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    nt.links.new(mr.outputs["Result"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(add_s.outputs["Shader"], mix_s.inputs[2])
    bypass_shadow(nt, mix_s.outputs["Shader"], transp.outputs["BSDF"], out)
    return mat


def _build_molten_fire_mat(
    name: str, core_rgb: tuple[float, float, float], edge_rgb: tuple[float, float, float],
    strength: float, opacity: float, power_exp: float = 2.2, noise_scale: float = 7.5,
) -> Any:
    """Pure Transparent+Emission wispy AgX fire (`abs(dot(N,I))^exp * local 3D Noise`, ZERO diffuse marshmallow!)."""
    mat, nt, out = _new_pure_mat(name)
    em, transp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    edge_fade = _abs_dot_ni(nt, power_exp)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz_w, nz_f = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nz_w.inputs["Scale"].default_value, nz_w.inputs["Detail"].default_value, nz_w.inputs["Roughness"].default_value = noise_scale * 0.55, 5.0, 0.65
    nz_f.inputs["Scale"].default_value, nz_f.inputs["Detail"].default_value, nz_f.inputs["Roughness"].default_value = noise_scale, 8.0, 0.72
    nt.links.new(tc.outputs["Generated"], nz_w.inputs["Vector"])
    v_sub, v_scl, v_add = (nt.nodes.new("ShaderNodeVectorMath") for _ in range(3))
    v_sub.operation, v_scl.operation, v_add.operation = "SUBTRACT", "SCALE", "ADD"
    v_sub.inputs[1].default_value, v_scl.inputs["Scale"].default_value = (0.5, 0.5, 0.5), 0.24
    nt.links.new(nz_w.outputs["Color"], v_sub.inputs[0])
    nt.links.new(v_sub.outputs["Vector"], v_scl.inputs[0])
    nt.links.new(tc.outputs["Generated"], v_add.inputs[0])
    nt.links.new(v_scl.outputs["Vector"], v_add.inputs[1])
    nt.links.new(v_add.outputs["Vector"], nz_f.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.34, 0.78
    nt.links.new(nz_f.outputs["Fac"], mr.inputs["Value"])
    alpha = s_math(nt, "MULTIPLY", edge_fade, mr.outputs["Result"])
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value, c_mix.inputs[7].default_value = (*edge_rgb, 1.0), (*core_rgb, 1.0)
    nt.links.new(alpha, c_mix.inputs[0])
    nt.links.new(c_mix.outputs[2], em.inputs["Color"])
    nt.links.new(s_math(nt, "MULTIPLY", s_math(nt, "ADD", 0.35, s_math(nt, "MULTIPLY", alpha, 0.65)), strength), em.inputs["Strength"])

    mix_feath = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(s_math(nt, "MULTIPLY", alpha, opacity), mix_feath.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_feath.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_feath.inputs[2])
    bypass_shadow(nt, mix_feath.outputs["Shader"], transp.outputs["BSDF"], out)
    return mat


def _build_incandescent_spark_mat(name: str, peak_strength: float = 46.0) -> Any:
    """Pure Emission+Transparent spark streak: white-hot head (1.0,0.85,0.45) fading to amber-orange tail (1.0,0.30,0.01)."""
    mat, nt, out = _new_pure_mat(name)
    em, transp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_hot = s_math(nt, "POWER", sep.outputs["X"], 1.35)
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (1.0, 0.30, 0.01, 1.0)
    c_mix.inputs[7].default_value = (1.0, 0.85, 0.45, 1.0)
    nt.links.new(ax_hot, c_mix.inputs[0])
    nt.links.new(c_mix.outputs[2], em.inputs["Color"])

    str_mix = nt.nodes.new("ShaderNodeMix")
    str_mix.data_type = "FLOAT"
    str_mix.inputs[2].default_value = peak_strength * 0.48
    str_mix.inputs[3].default_value = peak_strength
    nt.links.new(ax_hot, str_mix.inputs[0])
    nt.links.new(str_mix.outputs[0], em.inputs["Strength"])

    edge_f = _abs_dot_ni(nt, 0.55)
    mr_tail = nt.nodes.new("ShaderNodeMapRange")
    mr_tail.clamp, mr_tail.inputs["From Min"].default_value, mr_tail.inputs["From Max"].default_value = True, 0.02, 0.42
    nt.links.new(sep.outputs["X"], mr_tail.inputs["Value"])
    alpha = s_math(nt, "MULTIPLY", s_math(nt, "MULTIPLY", mr_tail.outputs["Result"], edge_f), 0.96)
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_s.inputs[2])
    bypass_shadow(nt, mix_s.outputs["Shader"], transp.outputs["BSDF"], out)
    return mat


def _build_soft_dust_mat(name: str, rgb: tuple[float, float, float], max_alpha: float, noise_scale: float = 8.0) -> Any:
    """Subtle translucent feathered gunsmoke / grey upholstery dust puff (`shadow_bypass`, ZERO opaque blobs)."""
    mat, nt, bsdf, out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.96, 0.0
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    edge_fade = _abs_dot_ni(nt, 2.2)
    tc, nz, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = noise_scale, 6.0, 0.68
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.36, 0.80
    nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    fac = s_math(nt, "MULTIPLY", s_math(nt, "MULTIPLY", edge_fade, mr.outputs["Result"]), max_alpha)
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])
    bypass_shadow(nt, mix_s.outputs["Shader"], transp.outputs["BSDF"], out)
    return mat


def _build_wake_cone_mat(name: str, coord_obj: Any) -> Any:
    """Razor-thin feathered Fresnel supersonic Mach shock cone (`alpha <= 0.14`, axially faded, shadow_bypass)."""
    mat, nt, out = _new_pure_mat(name)
    transp, em = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.92, 0.97, 1.0, 1.0), 1.65
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    tc.object = coord_obj
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mr_tail, mr_nose = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    mr_tail.clamp, mr_tail.inputs["From Min"].default_value, mr_tail.inputs["From Max"].default_value = True, -0.072, -0.022
    mr_nose.clamp, mr_nose.inputs["From Min"].default_value, mr_nose.inputs["From Max"].default_value = True, -0.001, -0.015
    nt.links.new(sep.outputs["X"], mr_tail.inputs["Value"])
    nt.links.new(sep.outputs["X"], mr_nose.inputs["Value"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    ax_fade = s_math(nt, "MULTIPLY", mr_tail.outputs["Result"], mr_nose.outputs["Result"])
    fac = s_math(nt, "MULTIPLY", s_math(nt, "MULTIPLY", s_math(nt, "POWER", lw.outputs["Facing"], 2.4), ax_fade), 0.14)
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_s.inputs[2])
    bypass_shadow(nt, mix_s.outputs["Shader"], transp.outputs["BSDF"], out)
    return mat


def _build_mirror_led_mat(name: str) -> Any:
    """Subtle smoked clear-amber recessed automotive turn-signal lens (ZERO bright yellow mid-stripe!)."""
    mat, _nt, bsdf, _out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.36, 0.16, 0.025, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.08, 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.90, 0.04
    return mat


def wire_ao_darken(nt: Any, base_out: Any, dark_rgba: tuple[float, float, float, float], dist: float, power: float, dst_in: Any) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 16, dist
    ao_pow = s_math(nt, "POWER", ao.outputs["AO"], power)
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.inputs[6].default_value = dark_rgba
    nt.links.new(ao_pow, m.inputs[0])
    nt.links.new(base_out, m.inputs[7])
    nt.links.new(m.outputs[2], dst_in)


def build_corrugated_loom(name: str, coord_obj: Any) -> Any:
    """Pure matte-black convoluted nylon tubing (`Base 0.015, Metallic 0.0, Rough 0.78, Spec 0.22, Emission 0.0`)."""
    mat, nt, bsdf, _out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.018, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    tc, nz, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = coord_obj
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 220.0, 5.0, 0.65
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.14, 0.00025
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_matte_brand(name: str, rgba: tuple[float, float, float, float], rough: float, metallic: float = 0.0) -> Any:
    mat, _nt, bsdf, _out = new_mat(name)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rough, metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    return mat


def build_vfx_and_glass_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build V7 pure transparent-emission sparks & soft contact glow, hairline glass cracks, Mach cone & low-alpha dust."""
    r_bul = roots["bullet_door"]
    return {
        "door_glass": _build_tempered_glass("Mat_Door_Glass", (0.95, 0.99, 0.97), (0.90, 1.0, 0.95), 0.015, 0.03, 0.85, None, 0.0),
        "door_glass_edge": _build_tempered_glass("Mat_Door_Glass_Edge", (0.36, 0.76, 0.60), (0.55, 0.96, 0.78), 0.032, 0.20, 0.94, "glass_pane", 0.45),
        "door_glass_crack": _build_glass_crack_mat("Mat_Door_Glass_Crack"),
        "glass_cube": _build_tempered_glass("Mat_Glass_Cube", (0.88, 0.98, 0.94), (0.96, 1.0, 0.98), 0.016, 0.14, 0.95),
        "spark_amber": _build_incandescent_spark_mat("Mat_Spark_Amber", 46.0),
        "muzzle_flash": _build_molten_fire_mat("Mat_Muzzle_Flash", (1.0, 0.42, 0.012), (1.0, 0.24, 0.004), 10.5, 0.50, 2.2, 7.5),
        "muzzle_flash_core": _build_molten_fire_mat("Mat_Muzzle_Flash_Core", (1.0, 0.82, 0.25), (1.0, 0.44, 0.012), 23.5, 0.72, 2.3, 9.5),
        "muzzle_smoke": _build_soft_dust_mat("Mat_Muzzle_Smoke", (0.55, 0.53, 0.50), 0.11, 7.0),
        "upholstery_dust": _build_soft_dust_mat("Mat_Upholstery_Dust", (0.42, 0.43, 0.46), 0.08, 9.5),
        "impact_flash": _build_molten_fire_mat("Mat_Impact_Flash", (1.0, 0.38, 0.010), (1.0, 0.22, 0.003), 10.5, 0.46, 2.3, 8.5),
        "impact_flash_core": _build_molten_fire_mat("Mat_Impact_Flash_Core", (1.0, 0.82, 0.25), (1.0, 0.46, 0.014), 21.0, 0.66, 2.4, 10.5),
        "v8_contact_glow": _build_molten_fire_mat("Mat_V8_Contact_Glow", (1.0, 0.72, 0.22), (1.0, 0.34, 0.008), 10.5, 0.56, 2.8, 11.0),
        "wake_cone": _build_wake_cone_mat("Mat_Wake_Cone", r_bul),
        "mirror_led": _build_mirror_led_mat("Mat_Mirror_LED"),
    }
