"""missile_mat_vfx.py — Episode #06 Cinema V2.5 AgX Plume, Multi-Shell Fireball, Flares & Laser FX (<= 295 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import missile_contract as C  # noqa: E402
from missile_mat_nodes import (  # noqa: E402, F401
    AGX_AMBER_HI,
    AGX_AMBER_LO,
    AGX_CORE_HOT,
    RGBA,
    VEC3,
    VOLCANIC_SOOT,
    add_bump,
    add_transp,
    domain_warped_noise,
    fresnel_feather,
    front_mask,
    map_range,
    math_n,
    mix_n,
    mix_transp,
    new_mat,
    noise,
    obj_vec,
    pick_root,
    shadow_bypass,
    vmath,
)


import studio_animation as SA  # noqa: E402


def _build_supersonic_plume(
    name: str, root: Any, mach_freq: float, strength_hi: float, edge_pow: float, ir_ironbow: bool = False, additive: bool = False
) -> Any:
    """AgX molten amber-gold supersonic plume with smooth nozzle-lip fade & optional LWIR ironbow / additive sheath."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = sep.outputs["X"]
    # Flush 0mm coupling at nozzle exit: additive sheath stays full strength right to x=0.0, tapering ONLY inside throat (ax>0.985)
    lip_lo, lip_end = (0.985, 0.0) if additive else (0.93, 0.14)
    axial = math_n(nt, "MULTIPLY", map_range(nt, ax, 0.0, 0.46 if additive else 0.52, 0.0, 1.0, "SMOOTHSTEP"),
                   map_range(nt, ax, lip_lo, 1.0, 1.0, lip_end, "SMOOTHSTEP"), clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.2, 8.8, 8.8)), 2.8, 0.22, 9.0, detail=6.0, rough=0.60)
    cs = math_n(nt, "COSINE", math_n(nt, "MULTIPLY", ax, v1=mach_freq))
    cell = math_n(nt, "POWER", math_n(nt, "ADD", math_n(nt, "MULTIPLY", cs, v1=0.5), v1=0.5, clamp=True), v1=4.8, clamp=True)
    soft = fresnel_feather(nt, edge_pow)
    center = math_n(nt, "POWER", soft, v1=1.8, clamp=True)
    diamond = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cell, center, clamp=True),
                     map_range(nt, ax, 0.20, 0.92, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)

    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, map_range(nt, turb, 0.16, 0.86, 0.46, 0.96, "SMOOTHSTEP"), clamp=True),
                  math_n(nt, "MULTIPLY", axial, front_mask(nt), clamp=True), clamp=True)
    c_amb = mix_n(nt, "RGBA", map_range(nt, ax, 0.08, 0.84, 0.0, 1.0, "SMOOTHSTEP"),
                  (1.0, 0.34, 0.006, 1.0), (1.0, 0.62, 0.025, 1.0) if additive else (1.0, 0.72, 0.04, 1.0))
    hot_m = math_n(nt, "ADD", math_n(nt, "MULTIPLY", center, map_range(nt, ax, 0.48, 0.96, 0.0, 0.78, "SMOOTHSTEP"), clamp=True),
                   diamond, clamp=True)
    c_day = mix_n(nt, "RGBA", map_range(nt, hot_m, 0.28, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
                  (1.0, 0.72, 0.04, 1.0), AGX_CORE_HOT, a_sock=c_amb)
    base_s = map_range(nt, ax, 0.0, 1.0, 4.2 if additive else 3.0, strength_hi, "SMOOTHSTEP")
    str_s = math_n(nt, "MULTIPLY", math_n(nt, "ADD", base_s, math_n(nt, "MULTIPLY", diamond, v1=strength_hi * (0.20 if additive else 0.68))),
                   map_range(nt, turb, 0.18, 0.84, 0.86, 1.15))

    em = nt.nodes.new("ShaderNodeEmission")
    if additive:
        # Pure additive Transparent + Emission: unchoked molten amber-gold sheath near nozzle, smooth downstream fade
        c_sheath = mix_n(nt, "RGBA", map_range(nt, ax, 0.10, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
                         (1.0, 0.34, 0.010, 1.0), (1.0, 0.66, 0.04, 1.0))
        nt.links.new(c_sheath, em.inputs["Color"])
        down_fade = map_range(nt, ax, 0.0, 0.75, 0.56, 1.0, "SMOOTHSTEP")
        nt.links.new(math_n(nt, "MULTIPLY", str_s, math_n(nt, "MULTIPLY", opac, down_fade, clamp=True)), em.inputs["Strength"])
        shadow_bypass(nt, add_transp(nt, em.outputs["Emission"]), out)
        return mat
    if ir_ironbow:
        # In LWIR (f=600..1428), shift afterburner to crisp white-gold -> orange-crimson ironbow (zero olive-khaki!)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.05, (0.58, 0.04, 0.18, 1.0)
        cr.elements.new(0.36).color = (1.0, 0.22, 0.010, 1.0)
        cr.elements.new(0.72).color = (1.0, 0.68, 0.040, 1.0)
        cr.elements[-1].position, cr.elements[-1].color = 0.94, (1.0, 0.96, 0.78, 1.0)
        nt.links.new(math_n(nt, "ADD", map_range(nt, ax, 0.05, 0.96, 0.0, 0.92, "SMOOTHSTEP"),
                            math_n(nt, "MULTIPLY", center, v1=0.28), clamp=True), ramp.inputs["Fac"])
        ir_v = nt.nodes.new("ShaderNodeValue")
        ir_v.name, ir_v.label, ir_v.outputs[0].default_value = "IRPlumeMode", "IRPlumeMode", 0.0
        for f, val in ((1, 0.0), (599, 0.0), (600, 1.0), (1428, 1.0), (1429, 0.0), (C.TOTAL_FRAMES, 0.0)):
            ir_v.outputs[0].default_value = float(val)
            ir_v.outputs[0].keyframe_insert("default_value", frame=f)
        SA.set_fcurve_interp(nt, interp="CONSTANT")
        nt.links.new(mix_n(nt, "RGBA", ir_v.outputs[0], AGX_CORE_HOT, AGX_CORE_HOT, a_sock=c_day, b_sock=ramp.outputs["Color"]), em.inputs["Color"])
        nt.links.new(math_n(nt, "MULTIPLY", str_s, mix_n(nt, "FLOAT", ir_v.outputs[0], 1.0, 1.38)), em.inputs["Strength"])
        opac = mix_n(nt, "FLOAT", ir_v.outputs[0], 0.0, 0.0, a_sock=opac, b_sock=math_n(nt, "MULTIPLY", opac, v1=1.28, clamp=True))
    else:
        nt.links.new(c_day, em.inputs["Color"])
        nt.links.new(str_s, em.inputs["Strength"])
    shadow_bypass(nt, mix_transp(nt, opac, em.outputs["Emission"]), out)
    return mat


def _build_mach_diamonds(root: Any) -> Any:
    """Dedicated additive Mach-diamond shock-node shader (warm amber rim -> incandescent white-gold waist, 10-18)."""
    mat, nt, out = new_mat("Mat_Missile_MachDiamonds")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeUVMap").outputs["UV"], sep.inputs["Vector"])
    # Sharp supersonic tip preservation (UV.X: 0.02..0.48 / 0.52..0.98) so slender diamond silhouette reads crisply
    bell = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.02, 0.48, 0.0, 1.0, "SMOOTHSTEP"),
                  map_range(nt, sep.outputs["X"], 0.52, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    soft = fresnel_feather(nt, 1.35)
    core = math_n(nt, "MULTIPLY", math_n(nt, "POWER", soft, v1=1.10, clamp=True), bell, clamp=True)
    core_heat = math_n(nt, "MULTIPLY", core, sep.outputs["Y"], clamp=True)
    turb = noise(nt, obj_vec(nt, root, (2.5, 14.0, 14.0)), 4.5, detail=4.0, rough=0.55).outputs["Fac"]
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, bell, clamp=True),
                  math_n(nt, "MULTIPLY", sep.outputs["Y"], front_mask(nt), clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, core_heat, 0.10, 0.68, 0.0, 1.0, "SMOOTHSTEP"),
                       (1.0, 0.48, 0.03, 1.0), (1.0, 0.90, 0.58, 1.0)), em.inputs["Color"])
    base_str = map_range(nt, core, 0.0, 1.0, 10.0, 18.0, "SMOOTHSTEP")
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", base_str, mask),
                        map_range(nt, turb, 0.2, 0.8, 0.90, 1.10)), em.inputs["Strength"])
    shadow_bypass(nt, add_transp(nt, em.outputs["Emission"]), out)
    return mat


def _build_decoy_flare_pair(root: Any) -> tuple[Any, Any]:
    """Smooth blinding magnesium-white MTV flare core (Em 24-40) + smooth wispy radial halo (ZERO popcorn blobs)."""
    mat_c, nt, out = new_mat("Mat_Missile_DecoyFlare")
    soft = fresnel_feather(nt, 2.15)
    core = math_n(nt, "POWER", soft, v1=1.55, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, core, 0.16, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                       (1.0, 0.74, 0.16, 1.0), (1.0, 0.99, 0.92, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, core, 0.0, 1.0, 24.0, 40.0, "SMOOTHSTEP"), em.inputs["Strength"])
    shadow_bypass(nt, mix_transp(nt, soft, em.outputs["Emission"]), out)

    mat_o, nto, outo = new_mat("Mat_Missile_DecoyFlareCorona")
    f2 = fresnel_feather(nto, 2.85)
    wisp = noise(nto, obj_vec(nto, root, (9.5, 9.5, 9.5)), 3.2, detail=8.0, rough=0.62, dist=0.45).outputs["Fac"]
    em2 = nto.nodes.new("ShaderNodeEmission")
    nto.links.new(mix_n(nto, "RGBA", map_range(nto, f2, 0.12, 0.85, 0.0, 1.0, "SMOOTHSTEP"),
                        (1.0, 0.42, 0.02, 1.0), (1.0, 0.96, 0.76, 1.0)), em2.inputs["Color"])
    nto.links.new(map_range(nto, f2, 0.0, 1.0, 5.5, 18.0, "SMOOTHSTEP"), em2.inputs["Strength"])
    op2 = math_n(nto, "MULTIPLY", math_n(nto, "MULTIPLY", f2, map_range(nto, wisp, 0.18, 0.86, 0.48, 0.72, "SMOOTHSTEP"), clamp=True),
                 front_mask(nto), clamp=True)
    shadow_bypass(nto, mix_transp(nto, op2, em2.outputs["Emission"]), outo)
    return mat_c, mat_o


def _build_smoke_ribbon(
    name: str, root: Any, c_lo: RGBA, c_hi: RGBA, max_op: float, warm_head: float, scale_xyz: VEC3, use_uv_x: bool = False
) -> Any:
    """Feathered organic trailing contrail ribbon (`abs(dot(N,I))^2.15 * domain_warped_noise`, shadow-bypassed)."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    coord = nt.nodes.new("ShaderNodeUVMap").outputs["UV"] if use_uv_x else nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    nt.links.new(coord, sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, root, scale_xyz), 2.4, 0.38, 6.8, detail=8.0, rough=0.66, dist=1.35)
    soft = fresnel_feather(nt, 2.25)
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"),
                map_range(nt, sep.outputs["X"], 0.34, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, map_range(nt, turb, 0.26, 0.78, 0.0, max_op, "SMOOTHSTEP"), clamp=True),
                  math_n(nt, "MULTIPLY", ax, front_mask(nt), clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, c_lo, c_hi), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.96, 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.03
    bsdf.inputs["Emission Color"].default_value = AGX_AMBER_HI
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.22, warm_head, 0.0, "SMOOTHSTEP"),
                        map_range(nt, turb, 0.30, 0.80, 0.4, 1.0)), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, mix_transp(nt, opac, bsdf.outputs["BSDF"]), out)
    return mat


def _build_lwir_flare_smoke(root: Any) -> Any:
    """Emissive LWIR thermal cooling trail: bright amber-orange core -> crimson -> deep violet-indigo fade (ZERO brown grain)."""
    mat, nt, out = new_mat("Mat_Missile_FlareSmoke")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.4, 2.4, 2.4)), 1.8, 0.36, 4.2, detail=6.0, rough=0.56, dist=0.95)
    soft = fresnel_feather(nt, 2.25)
    ax = math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, 0.08, 0.25, 1.0, "SMOOTHSTEP"),
                map_range(nt, u, 0.32, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, map_range(nt, turb, 0.22, 0.80, 0.06, 0.56, "SMOOTHSTEP"), clamp=True),
                  math_n(nt, "MULTIPLY", ax, front_mask(nt), clamp=True), clamp=True)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.00, (1.0, 0.56, 0.03, 1.0)
    cr.elements.new(0.24).color = (0.94, 0.16, 0.025, 1.0)
    cr.elements.new(0.52).color = (0.42, 0.035, 0.24, 1.0)
    cr.elements.new(0.78).color = (0.075, 0.018, 0.16, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 1.00, (0.012, 0.018, 0.065, 1.0)
    cool_u = math_n(nt, "ADD", u, map_range(nt, turb, 0.0, 1.0, -0.10, 0.10), clamp=True)
    nt.links.new(cool_u, ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, 0.92, 6.2, 0.38, "SMOOTHSTEP"),
                        map_range(nt, turb, 0.18, 0.84, 0.72, 1.25)), em.inputs["Strength"])
    shadow_bypass(nt, mix_transp(nt, opac, em.outputs["Emission"]), out)
    return mat


def _build_laser_pair(root: Any) -> tuple[Any, Any]:
    """Sleek electric-cyan optical laser proximity fan + crisp QF-16 laser-return contact glint."""
    mat, nt, out = new_mat("Mat_Missile_LaserFuseFan")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.rings_direction = "RINGS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 9.5, 0.14
    nt.links.new(obj_vec(nt, root, (8.0, 8.0, 8.0)), wv.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeUVMap").outputs["UV"], sep.inputs["Vector"])
    taper = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.08, 0.60, 1.0, "SMOOTHSTEP"),
                   map_range(nt, sep.outputs["X"], 0.36, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    beam_core = math_n(nt, "POWER", map_range(nt, sep.outputs["Y"], 0.0, 1.0, 1.0, 0.0, "SMOOTHSTEP"), v1=2.8, clamp=True)
    scan = map_range(nt, wv.outputs["Fac"], 0.12, 0.90, 0.66, 1.0, "SMOOTHSTEP")
    pulse = nt.nodes.new("ShaderNodeValue")
    pulse.name, pulse.label, pulse.outputs[0].default_value = "LaserPulse", "LaserPulse", 1.0
    for f, v in ((1872, 0.3), (1876, 1.25), (1884, 0.80), (1892, 1.45), (1902, 0.85), (1910, 1.50), (1920, 1.55), (1926, 0.0)):
        pulse.outputs[0].default_value = float(v)
        pulse.outputs[0].keyframe_insert("default_value", frame=f)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", taper, beam_core, clamp=True),
                  math_n(nt, "MULTIPLY", scan, v1=0.72, clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", beam_core, (0.02, 0.72, 1.0, 1.0), (0.55, 0.96, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", scan, pulse.outputs[0]), v1=11.5), em.inputs["Strength"])
    shadow_bypass(nt, mix_transp(nt, opac, em.outputs["Emission"]), out)

    mg, ntg, outg = new_mat("Mat_Missile_LaserGlint")
    sg = ntg.nodes.new("ShaderNodeSeparateXYZ")
    ntg.links.new(ntg.nodes.new("ShaderNodeUVMap").outputs["UV"], sg.inputs["Vector"])
    rad_f = math_n(ntg, "POWER", map_range(ntg, sg.outputs["X"], 0.0, 1.0, 1.0, 0.0, "SMOOTHSTEP"), v1=2.4, clamp=True)
    emg = ntg.nodes.new("ShaderNodeEmission")
    ntg.links.new(mix_n(ntg, "RGBA", rad_f, (0.02, 0.72, 1.0, 1.0), (0.72, 0.98, 1.0, 1.0)), emg.inputs["Color"])
    ntg.links.new(map_range(ntg, rad_f, 0.0, 1.0, 4.0, 22.0, "SMOOTHSTEP"), emg.inputs["Strength"])
    shadow_bypass(ntg, mix_transp(ntg, math_n(ntg, "MULTIPLY", rad_f, v1=0.92, clamp=True), emg.outputs["Emission"]), outg)
    return mat, mg


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% shadow-bypassed optical VFX materials for Episode #06."""
    import missile_mat_blast as MB  # noqa: E402

    m_root, d_root = pick_root(local_roots, "missile", "hero"), pick_root(local_roots, "drone", "target", "missile", "hero")
    flare_core, flare_corona = _build_decoy_flare_pair(d_root)
    laser_fan, laser_glint = _build_laser_pair(m_root)
    tb_core, tb_corona, tb_smoke = MB.build_tail_blast_shells()
    mats: dict[str, Any] = {
        "rocket_plume": _build_supersonic_plume("Mat_Missile_RocketPlume", m_root, mach_freq=32.0, strength_hi=15.0, edge_pow=1.85, additive=True),
        "mach_diamonds": _build_mach_diamonds(m_root),
        "rocket_contrail": _build_smoke_ribbon("Mat_Missile_RocketContrail", m_root, (0.64, 0.68, 0.74, 1.0), (0.90, 0.92, 0.96, 1.0), 0.24, 0.28, (0.85, 2.8, 2.8), use_uv_x=True),
        "jet_afterburner": _build_supersonic_plume("Mat_Jet_Afterburner", d_root, mach_freq=28.0, strength_hi=13.5, edge_pow=2.10, ir_ironbow=True),
        "decoy_flare": flare_core, "decoy_flare_corona": flare_corona,
        "flare_smoke": _build_lwir_flare_smoke(d_root),
        "charred_smoke": MB.build_charred_smoke(), "laser_fuse_fan": laser_fan, "laser_glint": laser_glint,
        "tail_blast": tb_core, "tail_blast_corona": tb_corona, "blast_smoke": tb_smoke,
    }
    mats.update(MB.build_sparks_shock_mist_reticles(m_root, d_root))
    return mats
