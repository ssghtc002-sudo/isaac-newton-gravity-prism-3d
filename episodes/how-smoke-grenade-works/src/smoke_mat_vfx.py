"""smoke_mat_vfx.py — Blender 5.3 Node Helpers & AgX Smoke-Grenade VFX Shaders (Ep S2-29, <= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix`
(`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), AgX molten amber-gold `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`,
and 100% `LightPath.Is Shadow Ray -> Transparent BSDF` on surface FX. Delegates true Cycles
`Principled Volume` smoke/puff clouds to `smoke_mat_clouds.py`.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.30, 0.008, 1.0)
AMBER_MID: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_SPARK_CORE: RGBA = (1.0, 0.72, 0.12, 1.0)
AMBER_FLASH: RGBA = (1.0, 0.78, 0.22, 1.0)
EMBER_CHERRY: RGBA = (0.96, 0.24, 0.006, 1.0)
EMERALD_DUST_MOTE: RGBA = (0.025, 0.36, 0.10, 1.0)
EMERALD_MOTE_HI: RGBA = (0.065, 0.52, 0.16, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                if isinstance(value, tuple) and not hasattr(dv, "__len__"):
                    bsdf.inputs[nm].default_value = float(value[0])
                elif not isinstance(value, tuple) and hasattr(dv, "__len__"):
                    bsdf.inputs[nm].default_value = (float(value), float(value), float(value), 1.0)
                else:
                    bsdf.inputs[nm].default_value = value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None, loc_z_sock: Any = None) -> Any:
    """Local-space `TexCoord(object=local_root).Object` with optional scale & Z-scroll phase."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None and loc_z_sock is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None:
        mp.inputs["Scale"].default_value = scale
    if loc_z_sock is not None:
        cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(loc_z_sock, cmb.inputs["Z"])
        nt.links.new(cmb.outputs["Vector"], mp.inputs["Location"])
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if isinstance(s, (int, float)):
            m.inputs[idx].default_value = float(s)
        elif s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so VFX shells never cast opaque dark blobs."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 7.5, rough: float = 0.64, dist: float = 1.20) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO geometric Voronoi webs)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.65).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def facing_core(nt: Any, blend: float = 0.44, power: float = 1.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], clamp=True), power, clamp=True)


def val_node(nt: Any, name: str, default_val: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = name, float(default_val)
    return v.outputs[0]


def wire_fresnel_rim_glow(nt: Any, bsdf: Any) -> None:
    """Wire metallic amber-gold Fresnel/rim diegetic highlight (`0.0` outside Beat 1B -> crisp 3D metal core)."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    rim = math_n(nt, "POWER", lw.outputs["Facing"], 2.15, clamp=True)
    rim_w = map_range(nt, rim, 0.0, 1.0, 0.05, 1.0)
    nt.links.new(mix_n(nt, "RGBA", rim, (0.95, 0.42, 0.015, 1.0), (1.0, 0.68, 0.045, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", rim_w, val_node(nt, "Highlight_Glow", 0.0)), bsdf.inputs["Emission Strength"])


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _dot_ni(nt: Any) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    return math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)


def _build_delay_fuse_sparks() -> bpy.types.Material:
    """Beat 1C incandescent parabolic spark streaks: AgX `(1.0, 0.72, 0.12)` em `18-26` core -> molten amber-orange tips."""
    mat, nt, out = new_mat("Mat_Smoke_Delay_Fuse_Sparks")
    o_v = obj_vec(nt, None)
    r_dist = vmath(nt, "LENGTH", o_v)
    cool_t = map_range(nt, r_dist, 0.004, 0.036, 0.0, 1.0, "SMOOTHSTEP")
    flick = map_range(nt, noise(nt, o_v, 160.0, detail=4.0, rough=0.55).outputs["Fac"], 0.20, 0.82, 0.78, 1.15, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", cool_t, AMBER_SPARK_CORE, AMBER_DEEP)
    em_falloff = map_range(nt, cool_t, 0.0, 1.0, 1.0, 0.42, "SMOOTHSTEP")
    strength = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", em_falloff, flick), val_node(nt, "Fuse_Spark_Strength", 24.0))
    _add_em_bypass(nt, col, strength, out)
    return mat


def _build_primer_flash_bloom() -> bpy.types.Material:
    """Beat 1C tiny feathered incandescent primer-anvil flash bloom (`abs(dot(N,I))^2.8`, zero hard sphere edge)."""
    mat, nt, out = new_mat("Mat_Smoke_Primer_Flash_Bloom")
    core = math_n(nt, "POWER", _dot_ni(nt), 2.8, clamp=True)
    turb = map_range(nt, noise(nt, obj_vec(nt, None, (22.0, 22.0, 22.0)), 6.0, 4.0, 0.55).outputs["Fac"], 0.22, 0.80, 0.65, 1.12, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", core, turb, clamp=True)
    col = mix_n(nt, "RGBA", core, AMBER_MID, AMBER_FLASH)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Primer_Flash_Strength", 18.0)), out)
    return mat


def _build_delay_fuse_ember_column(can_root: Any) -> bpy.types.Material:
    """Beat 1C downward-burning slow pyrotechnic delay fuse column (`Z = 0.126 -> 0.098 m`, steady amber ember)."""
    mat, nt, out = new_mat("Mat_Smoke_Delay_Fuse_Column")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, can_root), sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, can_root, (42.0, 42.0, 42.0)), 6.0, 0.06, 16.0, 6.0, 0.62, 0.90)
    front_z = map_range(nt, val_node(nt, "Fuse_Progress", 0.35), 0.0, 1.0, 0.126, 0.098)
    dist_z = math_n(nt, "ABSOLUTE", math_n(nt, "SUBTRACT", sep.outputs["Z"], front_z))
    band = map_range(nt, math_n(nt, "SUBTRACT", dist_z, math_n(nt, "MULTIPLY", turb, 0.0028)), 0.0005, 0.0055, 1.0, 0.0, "SMOOTHSTEP")
    spent = map_range(nt, math_n(nt, "SUBTRACT", sep.outputs["Z"], front_z), 0.0, 0.004, 0.0, 1.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", spent, (0.28, 0.25, 0.21, 1.0), (0.05, 0.048, 0.044, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_MID, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", band, val_node(nt, "Fuse_Glow_Strength", 10.5)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.14)))
    add_bump(nt, turb, bsdf, 0.24, 0.0004)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_sublimating_dye_vapor() -> bpy.types.Material:
    """Beat 2B hot near-transparent shimmering dye vapor rising up the central flue (distinct from dense cool-air cloud)."""
    mat, nt, out = new_mat("Mat_Smoke_Sublimating_Vapor")
    o_vec = obj_vec(nt, None, (20.0, 20.0, 6.5), loc_z_sock=val_node(nt, "Subl_Vapor_Phase", 0.0))
    wisp = domain_warped_noise(nt, o_vec, 6.0, 0.12, 16.5, 6.5, 0.60, 1.35)
    soft = math_n(nt, "MULTIPLY", math_n(nt, "POWER", _dot_ni(nt), 2.15, clamp=True), map_range(nt, wisp, 0.34, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    refr, em = nt.nodes.new("ShaderNodeBsdfRefraction"), nt.nodes.new("ShaderNodeEmission")
    refr.inputs["Color"].default_value, refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = (0.86, 0.99, 0.90, 1.0), 0.06, 1.048
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.04, 0.36, 0.14, 1.0), (0.24, 0.78, 0.40, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", soft, val_node(nt, "Subl_Vapor_Glow", 0.65)), em.inputs["Strength"])
    tr, m_r, add_e = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(math_n(nt, "MULTIPLY", soft, val_node(nt, "Subl_Vapor_Opacity", 0.28), clamp=True), m_r.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_r.inputs[1])
    nt.links.new(refr.outputs["BSDF"], m_r.inputs[2])
    nt.links.new(m_r.outputs["Shader"], add_e.inputs[0])
    nt.links.new(em.outputs["Emission"], add_e.inputs[1])
    shadow_bypass(nt, add_e.outputs["Shader"], out)
    return mat


def _build_condensed_dye_specks() -> bpy.types.Material:
    """Beat 3B ultra-fine translucent matte emerald aerosol motes (ZERO emission, ZERO specular bokeh dots!)."""
    mat, nt, out = new_mat("Mat_Smoke_Condensed_Dye_Specks")
    bsdf, tr, m1 = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    wisp = noise(nt, obj_vec(nt, None, (42.0, 42.0, 42.0)), 14.0, 4.0, 0.60).outputs["Fac"]
    op_v = val_node(nt, "Dye_Speck_Glow", 0.48)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wisp, 0.22, 0.80, 0.0, 1.0), EMERALD_DUST_MOTE, EMERALD_MOTE_HI), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.96), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.15, 0.85, 0.45, 0.85), op_v, clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_cutaway_obsidian() -> bpy.types.Material:
    """Ultra-matte pitch-obsidian internal cutaway liner for high-contrast Beat 2/3 macro inspection."""
    mat, _, bsdf, _ = new_mat("Mat_Smoke_Cutaway_Obsidian", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.007, 0.008, 0.009, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% local-space surface & Cycles `Principled Volume` VFX shaders for Ep S2-29."""
    import smoke_mat_clouds as MC

    can_root = pick_root(local_roots, "canister", "hero")
    return {
        "delay_fuse_sparks": _build_delay_fuse_sparks(),
        "primer_flash_bloom": _build_primer_flash_bloom(),
        "primer_ignition_puff": MC.build_ignition_puff_volume_mat(can_root),
        "delay_fuse_ember_column": _build_delay_fuse_ember_column(can_root),
        "sublimating_dye_vapor": _build_sublimating_dye_vapor(),
        "beat3_vent_volume": MC.build_beat3_vent_volume_mat(can_root),
        "condensed_dye_specks": _build_condensed_dye_specks(),
        "beat4_smoke_wall_volume": MC.build_beat4_smoke_wall_volume_mat(can_root, part="wall"),
        "beat4_smoke_stem_volume": MC.build_beat4_smoke_wall_volume_mat(can_root, part="stem"),
        "cutaway_chamber_obsidian": _build_cutaway_obsidian(),
    }
