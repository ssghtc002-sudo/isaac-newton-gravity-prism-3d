"""torpedo_mat_sea.py — Real Ocean Surface, Shock Foam Ring, Spray Droplets & Geyser Plume shaders (Episode #08 R7, <= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C
import torpedo_mat_vfx as MV


def _sea_height(nt: Any, root: Any, t_sock: Any) -> tuple[Any, Any, Any]:
    """3-octave animated wave height field in env-local space (swell / chop / ripples). Returns (h, crest_mask, chop)."""
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.55), comb.inputs["X"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.32), comb.inputs["Y"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.22), comb.inputs["Z"])
    base = MV.obj_vec(nt, root)
    vec = MV.vmath(nt, "ADD", base, comb.outputs["Vector"])
    swell = MV.noise(nt, vec, 0.085, detail=4.0, rough=0.52, dist=0.18).outputs["Fac"]
    chop = MV.noise(nt, vec, 0.42, detail=6.0, rough=0.58, dist=0.20).outputs["Fac"]
    ripple = MV.noise(nt, vec, 2.6, detail=7.0, rough=0.62).outputs["Fac"]
    h = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", swell, v1=0.55), MV.math_n(nt, "MULTIPLY", chop, v1=0.30)), MV.math_n(nt, "MULTIPLY", ripple, v1=0.15))
    crest = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", chop, v1=0.7), MV.math_n(nt, "MULTIPLY", ripple, v1=0.3)), 0.60, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    return h, crest, chop


def _build_ocean_surface(root: Any) -> bpy.types.Material:
    """Backlit undulating subsea ceiling underside: Snell's window turquoise refraction, wave ripples, foam & smooth distance fade (zero hard cutoff wall)."""
    mat, nt, out = MV.new_mat("Mat_Subsea_OceanSurface")
    t = nt.nodes.new("ShaderNodeValue"); t.name = "SeaTime"; t.outputs[0].default_value = 0.0
    shock = nt.nodes.new("ShaderNodeValue"); shock.name = "ShockFoam"; shock.outputs[0].default_value = 0.0
    h, crest, chop = _sea_height(nt, root, t.outputs[0])
    bump_n = MV.add_bump(nt, h, None, 0.68, 0.45)

    # Snell's window refraction from underwater looking up + smooth distance dissolution (ZERO horizon cutoff wall!)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    nt.links.new(bump_n, lw.inputs["Normal"])
    snell = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), 0.14, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    dist_fade = MV.map_range(nt, cam_d.outputs["View Z Depth"], 160.0, 740.0, 1.0, 0.0, "SMOOTHSTEP")

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 6, False, 3.4
    pos = MV.obj_vec(nt, root, (1.0, 1.0, 0.0))
    dist_xy = nt.nodes.new("ShaderNodeVectorMath"); dist_xy.operation = "LENGTH"; nt.links.new(pos, dist_xy.inputs[0])
    fine_r = MV.noise(nt, MV.obj_vec(nt, root, (1.0, 1.0, 1.0)), 5.8, detail=8.0, rough=0.68, dist=0.25).outputs["Fac"]
    hull_foam = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ao.outputs["AO"], 0.30, 0.88, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, fine_r, 0.36, 0.68, 0.30, 1.0), clamp=True)
    rad_ring = MV.map_range(nt, dist_xy.outputs["Value"], 24.0, 4.0, 0.0, 1.0, "SMOOTHSTEP")
    shock_f = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", shock.outputs[0], rad_ring), MV.map_range(nt, fine_r, 0.40, 0.72, 0.0, 0.88), clamp=True)
    foam = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", hull_foam, MV.math_n(nt, "MULTIPLY", crest, v1=0.14)), shock_f, clamp=True)

    # Dark subsea TIR underside outside Snell's window vs backlit translucent turquoise refraction inside Snell's window
    body = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(MV.mix_n(nt, "RGBA", snell, (0.006, 0.036, 0.056, 1.0), (0.055, 0.280, 0.360, 1.0)), body.inputs["Color"])
    nt.links.new(bump_n, body.inputs["Normal"])
    glint = nt.nodes.new("ShaderNodeBsdfGlossy"); glint.inputs["Color"].default_value = (0.48, 0.84, 0.92, 1.0)
    nt.links.new(MV.map_range(nt, snell, 0.0, 1.0, 0.14, 0.05), glint.inputs["Roughness"]); nt.links.new(bump_n, glint.inputs["Normal"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", snell, MV.map_range(nt, chop, 0.25, 0.80, 0.4, 1.0)),
                          (0.018, 0.105, 0.145, 1.0), (0.24, 0.66, 0.76, 1.0)), em.inputs["Color"])
    snell_str = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, snell, 0.0, 1.0, 0.10, 0.82), MV.map_range(nt, crest, 0.0, 1.0, 0.75, 1.35))
    nt.links.new(MV.math_n(nt, "MULTIPLY", snell_str, dist_fade), em.inputs["Strength"])

    teal = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(body.outputs["BSDF"], teal.inputs[0]); nt.links.new(em.outputs["Emission"], teal.inputs[1])
    mix_fr = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, lw.outputs["Fresnel"], 0.15, 0.88, 0.18, 0.56, "SMOOTHSTEP"), mix_fr.inputs["Fac"])
    nt.links.new(teal.outputs["Shader"], mix_fr.inputs[1]); nt.links.new(glint.outputs["BSDF"], mix_fr.inputs[2])

    foam_sh = nt.nodes.new("ShaderNodeBsdfDiffuse"); foam_sh.inputs["Color"].default_value = (0.76, 0.88, 0.92, 1.0)
    foam_em = nt.nodes.new("ShaderNodeEmission"); foam_em.inputs["Color"].default_value, foam_em.inputs["Strength"].default_value = (0.58, 0.82, 0.88, 1.0), 0.30
    foam_add = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(foam_sh.outputs["BSDF"], foam_add.inputs[0]); nt.links.new(foam_em.outputs["Emission"], foam_add.inputs[1])
    mix_f = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, foam, 0.14, 0.64, 0.0, 1.0, "SMOOTHSTEP"), mix_f.inputs["Fac"])
    nt.links.new(mix_fr.outputs["Shader"], mix_f.inputs[1]); nt.links.new(foam_add.outputs["Shader"], mix_f.inputs[2])

    raw_a = MV.math_n(nt, "ADD", MV.map_range(nt, snell, 0.0, 1.0, 0.34, 0.78), MV.math_n(nt, "MULTIPLY", foam, v1=0.42), clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", raw_a, dist_fade, clamp=True)
    MV._mix_transparent(nt, alpha, mix_f.outputs["Shader"], out)
    return mat


def _build_shock_ring(root: Any) -> bpy.types.Material:
    """Surface shock-foam annulus (UV v = radial): bright churned white-teal band with ragged noisy edges, fades as it expands."""
    mat, nt, out = MV.new_mat("Mat_VFX_SeaShockRing")
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "RingFade"; fade.outputs[0].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    band = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.55, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Y"], 0.62, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    n = MV.domain_warp_noise(nt, tc.outputs["UV"], 6.0, 0.35, 22.0, detail=6.0, rough=0.64)
    rag = MV.map_range(nt, n, 0.34, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", band, rag), fade.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.78, 0.92, 0.96, 1.0), 1.25
    MV._mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_spray_drop(root: Any) -> bpy.types.Material:
    """Backlit sea-spray droplets: soft white diffuse + low emission, 0.55 alpha, shadow-ray bypass."""
    mat, nt, out = MV.new_mat("Mat_VFX_SprayDroplet")
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (0.86, 0.93, 0.96, 1.0)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.74, 0.90, 0.96, 1.0), 0.55
    add = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(dif.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
    MV._mix_transparent(nt, MV.map_range(nt, lw.outputs["Facing"], 0.0, 0.9, 0.78, 0.40), add.outputs["Shader"], out)
    return mat


def _build_geyser_spray(root: Any) -> bpy.types.Material:
    """Turbulent backlit white-water plume (3D domain-warped noise holes + mist falloff toward the crown; animated via GeyserPhase)."""
    mat, nt, out = MV.new_mat("Mat_VFX_GeyserSpray")
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "GeyserPhase"; ph.outputs[0].default_value = 0.0
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "GeyserFade"; fade.outputs[0].default_value = 1.0
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(ph.outputs[0], comb.inputs["Z"])
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, root, (1.0, 1.0, 0.45)), comb.outputs["Vector"])
    turb = MV.domain_warp_noise(nt, vec, 0.55, 0.9, 1.5, detail=8.0, rough=0.64)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.12, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Y"], 0.70, 1.0, 1.0, 0.25, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.2, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (0.82, 0.90, 0.93, 1.0)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.80, 0.92, 0.97, 1.0)
    nt.links.new(MV.map_range(nt, turb, 0.28, 0.80, 0.25, 0.9), em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(dif.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    holes = MV.map_range(nt, turb, 0.36, 0.64, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core, v_mask), holes), MV.math_n(nt, "MULTIPLY", fade.outputs[0], v1=0.92), clamp=True)
    MV._mix_transparent(nt, alpha, add.outputs["Shader"], out)
    return mat


def key_sea_time() -> None:
    """Linear SeaTime keys (0 -> 32 s) + ShockFoam pulse on the ocean material (called after materials exist)."""
    mat = bpy.data.materials.get("Mat_Subsea_OceanSurface")
    if mat is None or mat.node_tree is None:
        return
    t_n, s_n = mat.node_tree.nodes.get("SeaTime"), mat.node_tree.nodes.get("ShockFoam")
    for f in (1, C.TOTAL_FRAMES):
        t_n.outputs[0].default_value = (f - 1) / float(C.FPS)
        t_n.outputs[0].keyframe_insert("default_value", frame=f)
    det = int(C.EV["warhead_detonate"])
    for f, v in ((1, 0.0), (det - 1, 0.0), (det + 12, 1.0), (det + 150, 0.55), (det + 420, 0.18), (C.TOTAL_FRAMES, 0.12)):
        s_n.outputs[0].default_value = v
        s_n.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(mat.node_tree, "LINEAR")


def build_sea_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    r_env = MV.pick_root(local_roots, "env", "ocean", "hero")
    return {
        "ocean_surface": _build_ocean_surface(r_env), "sea_shock_ring": _build_shock_ring(r_env),
        "spray_drop": _build_spray_drop(r_env), "geyser_spray": _build_geyser_spray(r_env),
    }
