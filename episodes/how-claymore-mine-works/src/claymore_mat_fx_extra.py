"""claymore_mat_fx_extra.py — Extra AgX VFX & Tactical Shaders (60° Fan, Wire Arcs, Epoxy, Splinters, <= 240 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import claymore_mat_vfx as MV


def _build_fan_arc_mat() -> bpy.types.Material:
    """Sleek semi-transparent Fresnel-feathered amber-gold 60-deg sector rails (`alpha <= 0.24`) + faint ground arc."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Fan_Arc")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_rad, v_az = sep.outputs["X"], sep.outputs["Y"]
    az_d = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", s0=v_az, v1=0.5)), v1=2.0, clamp=True)
    # Razor-thin sleek 60-deg boundary rails (`0.972..0.996`) + subtle concentric range arc ticks (ZERO thick chopstick rods!)
    edge_rail = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, az_d, 0.968, 0.986, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, az_d, 0.986, 0.998, 1.0, 0.0, "SMOOTHSTEP"), clamp=True,
    )
    az_body = MV.map_range(nt, az_d, 0.94, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    # Faint concentric ground-projection range arc at u_rad ~ 0.68 & 0.88
    arc1 = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", s0=u_rad, v1=0.64)), 0.0, 0.012, 1.0, 0.0, "SMOOTHSTEP")
    arc2 = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", s0=u_rad, v1=0.86)), 0.0, 0.014, 1.0, 0.0, "SMOOTHSTEP")
    arcs = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", arc1, arc2, clamp=True), az_body, clamp=True)
    rad_in = MV.map_range(nt, u_rad, 0.0, 0.05, 0.15, 1.0, "SMOOTHSTEP")
    rad_out = MV.map_range(nt, u_rad, 0.74, 0.97, 1.0, 0.0, "SMOOTHSTEP")  # Feathers cleanly before right edge (zero harsh clip!)
    rad_env = MV.math_n(nt, "MULTIPLY", rad_in, rad_out, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    fres = MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.55, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(
        nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", rad_env, fres, clamp=True),
        MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", az_body, v1=0.045), MV.math_n(nt, "MULTIPLY", arcs, v1=0.14), clamp=True), MV.math_n(nt, "MULTIPLY", edge_rail, v1=0.24), clamp=True),
        clamp=True,
    )
    col = MV.mix_n(nt, "RGBA", edge_rail, (1.0, 0.42, 0.015, 1.0), (1.0, 0.68, 0.045, 1.0))
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 3.2
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_preview_gold_tracer() -> bpy.types.Material:
    """Sleek glowing amber-gold kinetic blast-fan tracers for Beat-2 curved 60-deg diagram (`0820`)."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Preview_GoldTracer")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_y = sep.outputs["Y"]
    tail = MV.math_n(nt, "POWER", MV.map_range(nt, uv_y, 0.04, 0.94, 0.0, 1.0, "SMOOTHSTEP"), v1=1.6, clamp=True)
    head = MV.map_range(nt, uv_y, 0.76, 0.995, 0.0, 1.0, "SMOOTHSTEP")
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", tail, v1=0.68), head, clamp=True), MV._facing_core(nt, 0.44, 1.25), clamp=True)
    col = MV.mix_n(nt, "RGBA", head, (1.0, 0.38, 0.012, 1.0), (1.0, 0.78, 0.14, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, v1=8.2), out)
    return mat


def _build_wire_plasma_core() -> bpy.types.Material:
    """Brilliant electric cyan-blue + white plasma core, concentric rings & branching lightning arcs."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Wire_PlasmaCore")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    ax_f = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u, 0.0, 0.12, 0.25, 1.0, "SMOOTHSTEP"), MV.map_range(nt, u, 0.84, 1.0, 1.0, 0.25, "SMOOTHSTEP"), clamp=True)
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (12.0, 24.0, 24.0)), 9.0, 0.05, 30.0, detail=5.5, rough=0.62, dist=0.60)
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ax_f, MV._facing_core(nt, 0.42, 1.35), clamp=True), MV.map_range(nt, turb, 0.14, 0.82, 0.72, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Wire_Core_Strength", 30.0
    col = MV.mix_n(nt, "RGBA", sig, (0.04, 0.74, 1.0, 1.0), (0.88, 0.98, 1.0, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_wire_plasma_halo() -> bpy.types.Material:
    """Electric cyan-blue outer plasma aura hugging raised twin firing cable (vivid in golden daylight)."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Wire_PlasmaHalo")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    ax_f = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, u, 0.76, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (6.0, 16.0, 16.0)), 6.5, 0.10, 20.0, detail=5.5, rough=0.60, dist=0.80)
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ax_f, MV._facing_core(nt, 0.46, 2.80), clamp=True), MV.map_range(nt, turb, 0.24, 0.82, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Wire_Halo_Strength", 10.5
    col = MV.mix_n(nt, "RGBA", turb, (0.01, 0.46, 1.0, 1.0), (0.20, 0.88, 1.0, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_wire_gold_arc() -> bpy.types.Material:
    """Crackling white-gold lightning arcs & concentric current ring highlights racing down copper cable."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Wire_GoldArc")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (14.0, 22.0, 22.0)), 8.0, 0.06, 24.0, detail=5.0, rough=0.60, dist=0.60)
    sig = MV.math_n(nt, "MULTIPLY", MV._facing_core(nt, 0.44, 1.28), MV.map_range(nt, turb, 0.14, 0.84, 0.68, 1.0, "SMOOTHSTEP"), clamp=True)
    col = MV.mix_n(nt, "RGBA", sig, (1.0, 0.56, 0.06, 1.0), (1.0, 0.90, 0.42, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, v1=24.0), out)
    return mat


def _build_cap_smoke_wisp(stage_root: Any = None) -> bpy.types.Material:
    """Feathered crater aftermath smoke wisp (abs(dot(N,I))^2.25 + strict radial & bottom/top Z-fade to 0 inside bounds)."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Cap_SmokeWisp")
    o_vec, s_vec = MV.obj_vec(nt, None, (4.0, 4.0, 3.0)), MV.obj_vec(nt, stage_root)
    wisp = MV.domain_warped_noise(nt, o_vec, 5.2, 0.18, 13.5, detail=6.5, rough=0.64, dist=1.05)
    edge_n = MV.domain_warped_noise(nt, s_vec, 4.5, 0.16, 11.0, detail=6.0, rough=0.68, dist=0.95)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    sep_s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(s_vec, sep_s.inputs["Vector"])
    z_er = MV.math_n(nt, "ADD", sep_s.outputs["Z"], MV.map_range(nt, edge_n, 0.0, 1.0, -0.055, 0.055))
    z_fade = MV.math_n(nt, "POWER", MV.map_range(nt, z_er, -0.02, 0.18, 0.0, 1.0, "LINEAR"), v1=1.45, clamp=True)
    tc_g, sep_g = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_g.outputs["Generated"], sep_g.inputs["Vector"])
    loc_z = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep_g.outputs["Z"], 0.08, 0.28, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep_g.outputs["Z"], 0.72, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    gx, gy = MV.math_n(nt, "SUBTRACT", sep_g.outputs["X"], v1=0.5), MV.math_n(nt, "SUBTRACT", sep_g.outputs["Y"], v1=0.5)
    r_xy = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", gx, gx), MV.math_n(nt, "MULTIPLY", gy, gy)))
    rad_fade = MV.map_range(nt, r_xy, 0.20, 0.46, 1.0, 0.0, "SMOOTHSTEP")
    bounds_f = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", z_fade, loc_z, clamp=True), rad_fade, clamp=True)
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = "Cap_Smoke_Opacity", 0.28
    eroded = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", wisp, MV.map_range(nt, edge_n, 0.22, 0.80, 0.35, 1.0, "SMOOTHSTEP"), clamp=True), 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    raw_a = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", dot_ni, v1=2.25, clamp=True), eroded, clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", raw_a, bounds_f, clamp=True), op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.14, 0.14, 0.15, 1.0), (0.38, 0.37, 0.36, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.95), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.03), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_epoxy_matrix() -> bpy.types.Material:
    """Deep dark charcoal-black cast epoxy resin embedding the 700 gleaming steel balls (LOCKED!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Epoxy_Matrix", principled=True)
    vec = MV.obj_vec(nt, None, (9.0, 9.0, 9.0))
    n1, n2 = MV.noise(nt, vec, 42.0, detail=6.0, rough=0.62).outputs["Fac"], MV.noise(nt, vec, 280.0, detail=5.0, rough=0.65).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.015
    col_b = MV.mix_n(nt, "RGBA", n1, (0.010, 0.012, 0.015, 1.0), (0.024, 0.027, 0.032, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.004, 0.005, 1.0), (0.02, 0.02, 0.024, 1.0), b_sock=col_b), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.30, 0.44), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n2, bsdf, 0.18, 0.00028)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.04), (("IOR",), 1.54), (("Specular IOR Level",), 0.34), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness",), 0.18), (("Transmission Weight",), 0.0)))
    return mat


def _build_blasting_cap_brass() -> bpy.types.Material:
    """Gleaming machined warm gold-brass M4 blasting cap cylinder (`Metallic 0.96, Roughness ~0.18`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_BlastingCap_Brass", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (16.0, 16.0, 56.0)), 36.0, detail=6.0, rough=0.56).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.76, 0.52, 0.16, 1.0), (0.95, 0.72, 0.25, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n, 0.2, 0.8, 0.15, 0.21), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n, bsdf, 0.10, 0.00014)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.58), (("Specular IOR Level",), 0.74)))
    return mat


def _build_fresh_wood() -> bpy.types.Material:
    """Warm raw splintered birch/plywood tan (`sRGB~(0.76,0.58,0.36)` = linear `0.34-0.54`, ZERO pale-white donuts!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Fresh_Wood", principled=True)
    vec = MV.obj_vec(nt, None, (6.0, 46.0, 14.0))
    n1, n2 = MV.noise(nt, vec, 20.0, detail=7.0, rough=0.70).outputs["Fac"], MV.noise(nt, vec, 110.0, detail=6.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.34, 0.18, 0.065, 1.0), (0.54, 0.30, 0.11, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.72, 0.88), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=n1, b_sock=n2), bsdf, 0.62, 0.0016)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level",), 0.16), (("Sheen Weight",), 0.04)))
    return mat


def _build_hole_core() -> bpy.types.Material:
    """Recessed pitch-black perforated through-hole cavity core (`1135`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Hole_Core", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.002, 0.002, 0.002, 1.0)), (("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level",), 0.01), (("Sheen Weight",), 0.0)))
    return mat


def _build_fiberglass_edge() -> bpy.types.Material:
    """Heavily charred carbonized olive-black fracture rim on blown-out M18A1 shards (`1460`, ZERO white/cream rims!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Fiberglass_Edge", principled=True)
    vec = MV.obj_vec(nt, None, (26.0, 26.0, 26.0))
    n1, n2 = MV.noise(nt, vec, 46.0, detail=8.0, rough=0.78).outputs["Fac"], MV.noise(nt, vec, 280.0, detail=7.0, rough=0.76).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.010, 0.012, 0.008, 1.0), (0.036, 0.042, 0.024, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.86, 0.96), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n2, bsdf, 0.85, 0.0014)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level",), 0.08), (("Sheen Weight",), 0.02)))
    return mat


def _build_scorched_shard() -> bpy.types.Material:
    """Blast-scorched dark OD fiberglass + heavy carbon soot mottling ONLY for blown-out crater shards (`1460`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Scorched_Shard", principled=True)
    vec = MV.obj_vec(nt, None, (12.0, 12.0, 12.0))
    soot = MV.domain_warped_noise(nt, vec, 18.0, 0.14, 48.0, detail=7.5, rough=0.74, dist=0.85)
    grit = MV.noise(nt, vec, 320.0, detail=8.0, rough=0.78).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.04
    base_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, soot, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.005, 0.006, 0.004, 1.0), (0.046, 0.056, 0.030, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.12, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.004, 0.003, 1.0), (0.04, 0.05, 0.03, 1.0), b_sock=base_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grit, 0.2, 0.8, 0.80, 0.92), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=soot, b_sock=grit), bsdf, 0.74, 0.0012)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level",), 0.12), (("Sheen Weight",), 0.0)))
    return mat


def _build_clacker_lever() -> bpy.types.Material:
    """Glowing molten amber-gold diegetic M57 squeeze lever (`Em 5.8` + Fresnel rim boost -> dark OD when off)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Clacker_Lever", principled=True)
    vec = MV.obj_vec(nt, None, (8.0, 8.0, 8.0))
    n = MV.noise(nt, vec, 240.0, detail=6.0, rough=0.66).outputs["Fac"]
    od_c = MV.mix_n(nt, "RGBA", n, (0.028, 0.036, 0.018, 1.0), (0.048, 0.060, 0.030, 1.0))
    hl = nt.nodes.new("ShaderNodeValue"); hl.name, hl.outputs[0].default_value = "Lever_Highlight", 0.0
    hl_on = MV.map_range(nt, hl.outputs[0], 0.0, 1.0, 0.0, 1.0)
    nt.links.new(MV.mix_n(nt, "RGBA", hl_on, (0.035, 0.045, 0.022, 1.0), (0.88, 0.50, 0.05, 1.0), a_sock=od_c), bsdf.inputs["Base Color"])
    MV.add_bump(nt, n, bsdf, 0.30, 0.00042)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim_boost = MV.math_n(nt, "ADD", v0=1.0, s1=MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.8, clamp=True), v1=0.72))
    nt.links.new(MV.math_n(nt, "MULTIPLY", hl.outputs[0], rim_boost), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.36), (("Metallic",), 0.14), (("Specular IOR Level",), 0.42), (("Emission Color", "Emission"), (1.0, 0.48, 0.04, 1.0))))
    return mat


def _build_pine_duff() -> bpy.types.Material:
    """Dark reddish-brown/russet organic pine needles (`linear ~(0.08, 0.035, 0.014)`, `Roughness 0.72`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_PineDuff", principled=True)
    vec = MV.obj_vec(nt, None, (14.0, 14.0, 14.0))
    n = MV.noise(nt, vec, 32.0, detail=6.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.055, 0.024, 0.009, 1.0), (0.105, 0.046, 0.018, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n, 0.2, 0.8, 0.68, 0.76), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n, bsdf, 0.28, 0.0006)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level",), 0.14), (("Sheen Weight",), 0.03)))
    return mat


def build_extra_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return additional AgX VFX, tactical epoxy, splinter, shattered-edge, pine-duff & clacker-highlight shaders."""
    stage_root = MV.pick_root(local_roots, "stage", "env", "mine")
    return {
        "fan_arc": _build_fan_arc_mat(), "preview_gold_tracer": _build_preview_gold_tracer(),
        "wire_plasma_core": _build_wire_plasma_core(), "wire_plasma_halo": _build_wire_plasma_halo(),
        "wire_gold_arc": _build_wire_gold_arc(), "cap_smoke_wisp": _build_cap_smoke_wisp(stage_root),
        "epoxy_matrix": _build_epoxy_matrix(), "blasting_cap_brass": _build_blasting_cap_brass(),
        "fresh_wood": _build_fresh_wood(), "hole_core": _build_hole_core(),
        "fiberglass_edge": _build_fiberglass_edge(), "scorched_shard": _build_scorched_shard(),
        "clacker_lever": _build_clacker_lever(), "pine_duff": _build_pine_duff(),
    }
