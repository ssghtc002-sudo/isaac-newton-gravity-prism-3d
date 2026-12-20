"""armor_shader_ops.py — V4 Blender 5.3 Shader Node Primitives, Soft Fresnel X-Ray, Surface Shockwave & Bone Glow (<= 210 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]


def set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def obj_vec(nt: Any, obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj is not None:
        tc.object = obj
    if scale == (1.0, 1.0, 1.0):
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def math_node(nt: Any, op: str, a: Any, b: Any | None = None, clamp_out: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp_out
    if hasattr(a, "is_output"):
        nt.links.new(a, n.inputs[0])
    else:
        n.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "is_output"):
            nt.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = float(b)
    return n.outputs["Value"]


def map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, clamp_out: bool = True, smooth: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp_out
    if smooth:
        n.interpolation_type = "SMOOTHSTEP"
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = f0, f1
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = t0, t1
    if hasattr(val, "is_output"):
        nt.links.new(val, n.inputs["Value"])
    else:
        n.inputs["Value"].default_value = float(val)
    return n.outputs["Result"]


def mix_node(nt: Any, data_type: str, fac: Any, a: Any, b: Any, blend_type: str = "MIX") -> Any:
    """Blender 5.3 ShaderNodeMix (`inputs[2],[3]` FLOAT, `inputs[6],[7]` -> `outputs[2]` RGBA)."""
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type, n.clamp_factor = data_type, True
    if data_type == "RGBA":
        n.blend_type = blend_type
    if hasattr(fac, "is_output"):
        nt.links.new(fac, n.inputs[0])
    else:
        n.inputs[0].default_value = float(fac)
    i0, i1, out_i = (6, 7, 2) if data_type == "RGBA" else (2, 3, 0)
    if hasattr(a, "is_output"):
        nt.links.new(a, n.inputs[i0])
    else:
        n.inputs[i0].default_value = a
    if hasattr(b, "is_output"):
        nt.links.new(b, n.inputs[i1])
    else:
        n.inputs[i1].default_value = b
    return n.outputs[out_i]


def mul_rgba(nt: Any, a: Any, b: Any, fac: float = 1.0, name: str = "") -> Any:
    """Explicit Blender 5.3 `ShaderNodeMix(RGBA, MULTIPLY, fac=1.0)` for verified dark PBR albedo grading."""
    n = nt.nodes.new("ShaderNodeMix")
    if name:
        n.name = name
    n.data_type, n.blend_type, n.clamp_factor = "RGBA", "MULTIPLY", True
    n.inputs[0].default_value = float(fac)
    if hasattr(a, "is_output"):
        nt.links.new(a, n.inputs[6])
    else:
        n.inputs[6].default_value = a
    if hasattr(b, "is_output"):
        nt.links.new(b, n.inputs[7])
    else:
        n.inputs[7].default_value = b
    return n.outputs[2]


def shadow_bypass(nt: Any, surf_sock: Any, trans_col: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = trans_col
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    return mx.outputs["Shader"]


def radial_yz_dist(nt: Any, vec_sock: Any) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_sock, sep.inputs["Vector"])
    y2 = math_node(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])
    z2 = math_node(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])
    return math_node(nt, "SQRT", math_node(nt, "ADD", y2, z2))


def radial_yz_offset(nt: Any, vec_sock: Any, cy: float = 0.0, cz: float = 0.0) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_sock, sep.inputs["Vector"])
    dy = math_node(nt, "SUBTRACT", sep.outputs["Y"], cy) if abs(cy) > 1e-6 else sep.outputs["Y"]
    dz = math_node(nt, "SUBTRACT", sep.outputs["Z"], cz) if abs(cz) > 1e-6 else sep.outputs["Z"]
    return math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "MULTIPLY", dy, dy), math_node(nt, "MULTIPLY", dz, dz)))


def wire_xray_window(
    nt: Any, bsdf_sock: Any, out: Any, vec: Any, ryz: Any, v_xr: Any,
    r0: float, r1: float, max_tr: float, keep_dent_ring: bool = False,
    front_x0: float = 0.062, front_x1: float = 0.112,
    cy: float = 0.0, cz: float = 0.0, darken_border: bool = False,
) -> None:
    """Soft-feathered radial Fresnel X-ray portal (single-sided Backfacing->Transparent, brushed-steel dent lip, dark gambeson border)."""
    c_tag = nt.nodes.new("ShaderNodeCombineXYZ")
    c_tag.name = "XRayPortalCenter"
    c_tag.inputs["X"].default_value, c_tag.inputs["Y"].default_value, c_tag.inputs["Z"].default_value = 0.0, cy, cz
    r_tag = nt.nodes.new("ShaderNodeCombineXYZ")
    r_tag.name = "XRayPortalRadii"
    r_tag.inputs["X"].default_value, r_tag.inputs["Y"].default_value, r_tag.inputs["Z"].default_value = r0, r1, max_tr

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    front_m = map_range(nt, sep.outputs["X"], front_x0, front_x1, 1.0, 0.0, smooth=True)
    ryz_p = radial_yz_offset(nt, vec, cy, cz) if (abs(cy) > 1e-6 or abs(cz) > 1e-6) else ryz
    rad_m = map_range(nt, ryz_p, r0, r1, 1.0, 0.0, smooth=True)
    mask = math_node(nt, "MULTIPLY", front_m, rad_m, True)

    surf_in = bsdf_sock
    if darken_border:
        # Darken gambeson inner transition border during Beat 3 -> deep obsidian thoracic cavity, ZERO murky tan halo!
        b_rad = map_range(nt, ryz_p, r0, r1 + 0.024, 1.0, 0.0, smooth=True)
        b_fr = map_range(nt, sep.outputs["X"], front_x0, front_x1 + 0.008, 1.0, 0.0, smooth=True)
        dk_fac = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", b_rad, b_fr, True), v_xr.outputs[0], True)
        cav_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        set_bsdf(cav_bsdf, (("Base Color", (0.003, 0.003, 0.004, 1.0)), ("Roughness", 0.98), ("Specular IOR Level", 0.02)))
        dk_mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(math_node(nt, "MULTIPLY", dk_fac, 0.90, True), dk_mx.inputs["Fac"])
        nt.links.new(bsdf_sock, dk_mx.inputs[1])
        nt.links.new(cav_bsdf.outputs["BSDF"], dk_mx.inputs[2])
        surf_in = dk_mx.outputs["Shader"]

    dent_lip_fac: Any = None
    bsdf_lip: Any = None
    if keep_dent_ring:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        fres_keep = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", lw.outputs["Fresnel"], 0.14, True), True)
        mask = math_node(nt, "MULTIPLY", mask, fres_keep, True)
        # V9 Sharp narrow brushed-steel bevel annulus (0.019..0.022 inner, 0.027..0.030 razor-sharp outer cutoff, ZERO fog halo!)
        in_edge = map_range(nt, ryz, 0.019, 0.022, 0.0, 1.0, smooth=True)
        ann = nt.nodes.new("ShaderNodeMapRange")
        ann.name, ann.clamp, ann.interpolation_type = "DentLipAnnulus", True, "SMOOTHSTEP"
        ann.inputs["From Min"].default_value, ann.inputs["From Max"].default_value = 0.027, 0.030
        ann.inputs["To Min"].default_value, ann.inputs["To Max"].default_value = 1.0, 0.0
        nt.links.new(ryz, ann.inputs["Value"])
        ring_m = math_node(nt, "MULTIPLY", in_edge, ann.outputs["Result"], True)
        v_lip_op = nt.nodes.new("ShaderNodeValue")
        v_lip_op.name, v_lip_op.outputs[0].default_value = "DentLipBaseOp", 0.80
        lip_op = math_node(nt, "MULTIPLY", ring_m, v_lip_op.outputs[0], True)

        # Directional stretched scrape/smear noise inside bowl (ryz < 0.021) with crisp transparent micro-gaps
        mp_cu = nt.nodes.new("ShaderNodeMapping")
        mp_cu.inputs["Scale"].default_value, mp_cu.inputs["Rotation"].default_value = (1.0, 2.2, 6.8), (0.28, 0.0, 0.0)
        nt.links.new(vec, mp_cu.inputs["Vector"])
        ns_cu = nt.nodes.new("ShaderNodeTexNoise")
        ns_cu.inputs["Scale"].default_value, ns_cu.inputs["Detail"].default_value, ns_cu.inputs["Roughness"].default_value = 95.0, 8.0, 0.72
        nt.links.new(mp_cu.outputs["Vector"], ns_cu.inputs["Vector"])
        scrape = map_range(nt, ns_cu.outputs["Fac"], 0.44, 0.68, 0.0, 1.0, smooth=True)
        scuff_m = math_node(nt, "MULTIPLY", map_range(nt, ryz, 0.015, 0.021, 1.0, 0.0, smooth=True), scrape, True)
        v_cu_op = nt.nodes.new("ShaderNodeValue")
        v_cu_op.name, v_cu_op.outputs[0].default_value = "DentCopperScuffOp", 0.72
        cu_op = math_node(nt, "MULTIPLY", scuff_m, v_cu_op.outputs[0], True)
        dent_op = math_node(nt, "MAXIMUM", lip_op, cu_op, True)
        dent_lip_fac = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", dent_op, front_m, True), v_xr.outputs[0], True)

        c_br = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(math_node(nt, "MULTIPLY", ryz, 36.0), c_br.inputs["X"])
        nt.links.new(math_node(nt, "MULTIPLY", sep.outputs["Y"], 1.8), c_br.inputs["Y"])
        nt.links.new(math_node(nt, "MULTIPLY", sep.outputs["Z"], 1.8), c_br.inputs["Z"])
        ns_br = nt.nodes.new("ShaderNodeTexNoise")
        ns_br.inputs["Scale"].default_value, ns_br.inputs["Detail"].default_value = 72.0, 6.0
        nt.links.new(c_br.outputs["Vector"], ns_br.inputs["Vector"])
        cu_w = map_range(nt, ryz, 0.019, 0.0215, 1.0, 0.0, smooth=True)
        c_st, c_cu = nt.nodes.new("ShaderNodeRGB"), nt.nodes.new("ShaderNodeRGB")
        c_st.name, c_st.outputs[0].default_value = "DentSteelCol", (0.28, 0.31, 0.36, 1.0)
        c_cu.name, c_cu.outputs[0].default_value = "DentCopperCol", (0.38, 0.12, 0.035, 1.0)
        bsdf_lip = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(mix_node(nt, "RGBA", cu_w, c_st.outputs[0], c_cu.outputs[0]), bsdf_lip.inputs["Base Color"])
        nt.links.new(mix_node(nt, "FLOAT", cu_w, 0.95, 0.92), bsdf_lip.inputs["Metallic"])
        nt.links.new(mix_node(nt, "FLOAT", cu_w, 0.20, 0.28), bsdf_lip.inputs["Roughness"])
        bmp_lip = nt.nodes.new("ShaderNodeBump")
        bmp_lip.inputs["Strength"].default_value, bmp_lip.inputs["Distance"].default_value = 0.24, 0.00035
        nt.links.new(mix_node(nt, "FLOAT", cu_w, ns_br.outputs["Fac"], ns_cu.outputs["Fac"]), bmp_lip.inputs["Height"])
        nt.links.new(bmp_lip.outputs["Normal"], bsdf_lip.inputs["Normal"])
        set_bsdf(bsdf_lip, (("Anisotropic", 0.65), ("Coat Weight", 0.25), ("Coat Roughness", 0.06), ("Emission Strength", 0.0)))

    tr_fac = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", mask, max_tr, True), v_xr.outputs[0], True)
    tr, geom = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeNewGeometry")
    bf_tr = math_node(nt, "MAXIMUM", tr_fac, math_node(nt, "MULTIPLY", geom.outputs["Backfacing"], v_xr.outputs[0], True), True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bf_tr, mx.inputs["Fac"])
    nt.links.new(surf_in, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    surf_out = mx.outputs["Shader"]
    if keep_dent_ring and dent_lip_fac is not None and bsdf_lip is not None:
        lip_mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(math_node(nt, "MULTIPLY", dent_lip_fac, math_node(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True), True), lip_mx.inputs["Fac"])
        nt.links.new(surf_out, lip_mx.inputs[1])
        nt.links.new(bsdf_lip.outputs["BSDF"], lip_mx.inputs[2])
        surf_out = lip_mx.outputs["Shader"]

    lp, sh_mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_node(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], tr_fac, True), sh_mx.inputs["Fac"])
    nt.links.new(surf_out, sh_mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], sh_mx.inputs[2])
    nt.links.new(sh_mx.outputs["Shader"], out.inputs["Surface"])


def _asym_wave_ring(nt: Any, ryz: Any, r_crest: Any, wake_w: float, amp: float) -> Any:
    """Asymmetric kinetic wavefront: sharp 2mm leading crest + soft 10-14mm exponentially decaying inner wake."""
    delta = math_node(nt, "SUBTRACT", r_crest, ryz)
    lead = map_range(nt, delta, -0.0020, 0.0, 0.0, 1.0, smooth=True)
    wake = math_node(nt, "POWER", map_range(nt, delta, 0.0, wake_w, 1.0, 0.0, clamp_out=True), 2.15, True)
    return math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", lead, wake, True), amp, True)


def wire_steel_shockwave(nt: Any, bsdf: Any, vec: Any, ryz: Any) -> tuple[Any, Any]:
    """Hue-safe ice-cyan -> white-gold -> amber-gold -> molten-orange asymmetric kinetic shockwaves (`outer_fade 0.095..0.125`)."""
    v_prog, v_int = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_prog.name, v_prog.outputs[0].default_value = "RippleProg", 0.0
    v_int.name, v_int.outputs[0].default_value = "RippleInt", 0.0

    r_front = math_node(nt, "MULTIPLY", v_prog.outputs[0], 0.148)
    ring1 = _asym_wave_ring(nt, ryz, r_front, 0.0135, 1.00)
    ring2 = _asym_wave_ring(nt, ryz, math_node(nt, "SUBTRACT", r_front, 0.026), 0.0115, 0.72)
    ring3 = _asym_wave_ring(nt, ryz, math_node(nt, "SUBTRACT", r_front, 0.052), 0.0100, 0.44)
    rings = math_node(nt, "MAXIMUM", ring1, math_node(nt, "MAXIMUM", ring2, ring3, True), True)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    ang_fan = math_node(nt, "ARCTAN2", math_node(nt, "ABSOLUTE", sep.outputs["Y"]), math_node(nt, "MAXIMUM", math_node(nt, "ADD", sep.outputs["Z"], 0.265), 0.06))
    flute_mod = map_range(nt, math_node(nt, "SINE", math_node(nt, "MULTIPLY", ang_fan, 26.0)), -1.0, 1.0, 0.74, 1.08)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 2.4, 0.70)
    nt.links.new(vec, mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 72.0, 6.0, 0.72
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    shimmer = math_node(nt, "MULTIPLY", map_range(nt, ns.outputs["Fac"], 0.30, 0.74, 0.24, 1.0), flute_mod, True)
    center_clear = map_range(nt, ryz, 0.014, 0.021, 0.0, 1.0, smooth=True)
    outer_fade = map_range(nt, ryz, 0.095, 0.125, 1.0, 0.0, smooth=True)
    env_mask = math_node(nt, "MULTIPLY", center_clear, outer_fade, True)
    wave_mask = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", rings, env_mask, True), shimmer, True)

    lag = map_range(nt, math_node(nt, "SUBTRACT", r_front, ryz), -0.002, 0.048, 0.0, 1.0, smooth=True)
    t1 = map_range(nt, lag, 0.0, 0.35, 0.0, 1.0, smooth=True)
    t2 = map_range(nt, lag, 0.35, 1.0, 0.0, 1.0, smooth=True)
    c_stage1 = mix_node(nt, "RGBA", t1, (0.04, 0.58, 1.0, 1.0), (1.0, 0.82, 0.32, 1.0))
    c_stage2 = mix_node(nt, "RGBA", t2, (1.0, 0.58, 0.06, 1.0), (1.0, 0.16, 0.002, 1.0))
    col = mix_node(nt, "RGBA", map_range(nt, lag, 0.28, 0.42, 0.0, 1.0, smooth=True), c_stage1, c_stage2)
    nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", wave_mask, v_int.outputs[0], True), 4.4), bsdf.inputs["Emission Strength"])
    return v_prog, v_int


BEAT3_SHAFT_LOCI: tuple[tuple[tuple[float, float, float], float, float], ...] = (
    ((0.073, -0.058, 0.032), 0.0175, 1.00), ((0.092, -0.073, 0.034), 0.0175, 1.00),
    ((0.107, -0.086, 0.041), 0.0175, 1.00), ((0.122, -0.096, 0.052), 0.0170, 0.96),
    ((0.070, -0.067, 0.002), 0.0185, 1.00), ((0.091, -0.083, 0.009), 0.0185, 1.00),
    ((0.107, -0.094, 0.015), 0.0185, 1.00), ((0.122, -0.107, 0.020), 0.0180, 0.96),
    ((0.073, -0.074, -0.027), 0.0185, 1.00), ((0.092, -0.089, -0.025), 0.0185, 1.00),
    ((0.108, -0.102, -0.012), 0.0185, 1.00), ((0.123, -0.110, -0.002), 0.0180, 0.96),
)


def wire_bone_fracture_glow(nt: Any, bsdf: Any, vec: Any, v_prog: Any, v_b3: Any, strength: float = 1.8) -> None:
    """Beat 2B: tight 3-5mm fracture-rim glow; Beat 3 (`v_b3=1`): cohesive arterial crimson on BOTH anterior stubs & posterior ends."""
    rim_loci = (
        ((0.097, -0.080, 0.040), 0.014, 1.00),
        ((0.097, -0.092, 0.014), 0.015, 1.00),
        ((0.098, -0.098, -0.017), 0.015, 1.00),
    )

    def _loci_mask(pts: tuple[tuple[tuple[float, float, float], float, float], ...], pw: float, plateau: float = 0.0) -> Any:
        acc: Any = None
        for pt, rad, wt in pts:
            vm = nt.nodes.new("ShaderNodeVectorMath")
            vm.operation, vm.inputs[1].default_value = "DISTANCE", pt
            nt.links.new(vec, vm.inputs[0])
            r_m = map_range(nt, vm.outputs["Value"], rad * plateau, rad, 1.0, 0.0, smooth=True)
            m = math_node(nt, "MULTIPLY", r_m if pw == 1.0 else math_node(nt, "POWER", r_m, pw, True), wt, True)
            acc = m if acc is None else math_node(nt, "MAXIMUM", acc, m, True)
        return acc

    prox_rim = _loci_mask(rim_loci, 2.2)
    prox_shaft = _loci_mask(BEAT3_SHAFT_LOCI, 1.0, plateau=0.68)

    # V9 Beat 3 ONLY (`v_b3 > 0`, 0.0 at f<=1035): dark crimson base + low spec + matte rough 0.58 + zero SSS -> ZERO anterior pastel shift!
    bruise_m = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", prox_shaft, v_b3.outputs[0], True), v_prog.outputs[0], True)
    c_bc = nt.nodes.new("ShaderNodeRGB")
    c_bc.name, c_bc.outputs[0].default_value = "Beat3BaseCol", (0.040, 0.0012, 0.0012, 1.0)
    bc_in = bsdf.inputs["Base Color"]
    if bc_in.is_linked:
        orig_bc = bc_in.links[0].from_socket
        nt.links.remove(bc_in.links[0])
        nt.links.new(mix_node(nt, "RGBA", bruise_m, orig_bc, c_bc.outputs[0]), bc_in)
    orig_r = float(bsdf.inputs["Roughness"].default_value)
    nt.links.new(mix_node(nt, "FLOAT", bruise_m, orig_r, 0.58), bsdf.inputs["Roughness"])
    nt.links.new(mix_node(nt, "FLOAT", bruise_m, 0.24, 0.08), bsdf.inputs["Specular IOR Level"])
    nt.links.new(mix_node(nt, "FLOAT", bruise_m, 0.07, 0.0), bsdf.inputs["Subsurface Weight"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 110.0, 6.0, 0.72
    nt.links.new(vec, ns.inputs["Vector"])
    vein = math_node(nt, "POWER", math_node(nt, "SUBTRACT", 1.0, math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", math_node(nt, "MULTIPLY", ns.outputs["Fac"], 2.0), 1.0)), True), 2.3, True)

    # Beat 2B tight rim glow vs Beat 3 uniform 1.40..1.55 AgX arterial crimson across BOTH anterior stubs & posterior ends!
    b2_em = math_node(nt, "MULTIPLY", math_node(nt, "MAXIMUM", math_node(nt, "POWER", prox_rim, 2.1, True), math_node(nt, "MULTIPLY", prox_rim, vein, True), True), strength)
    v_b3_pk = nt.nodes.new("ShaderNodeValue")
    v_b3_pk.name, v_b3_pk.outputs[0].default_value = "Beat3PeakStr", 1.55
    b3_em = math_node(nt, "MULTIPLY", prox_shaft, math_node(nt, "ADD", 1.40, math_node(nt, "MULTIPLY", vein, math_node(nt, "SUBTRACT", v_b3_pk.outputs[0], 1.40))))
    final_str = math_node(nt, "MULTIPLY", mix_node(nt, "FLOAT", v_b3.outputs[0], b2_em, b3_em), v_prog.outputs[0])

    c_b3 = nt.nodes.new("ShaderNodeRGB")
    c_b3.name, c_b3.outputs[0].default_value = "Beat3EmCol", (0.88, 0.004, 0.006, 1.0)
    nt.links.new(mix_node(nt, "RGBA", v_b3.outputs[0], (0.85, 0.010, 0.004, 1.0), c_b3.outputs[0]), bsdf.inputs["Emission Color"])
    nt.links.new(final_str, bsdf.inputs["Emission Strength"])
