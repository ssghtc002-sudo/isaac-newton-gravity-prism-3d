"""shotgun_mat_vfx.py — Blender 5.3 Safe Node Helpers & AgX Molten Amber-Gold Fire/VFX Shaders (<= 260 lines).

100% local-space (`TexCoord.Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
2-stage domain-warped organic 3D `Noise` on all fire/plasma/smoke (ZERO Voronoi on fire), mandatory shadow bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def pick_root(local_roots: dict[str, Any] | None, key: str = "hero") -> Any:
    if not local_roots:
        return None
    return local_roots.get(key) or local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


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
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(
    nt: Any, op: str, s0: Any = None, s1: Any = None,
    v0: float | None = None, v1: float | None = None, clamp: bool = False,
) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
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
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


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


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = (
        nt.nodes.new("ShaderNodeLightPath"),
        nt.nodes.new("ShaderNodeBsdfTransparent"),
        nt.nodes.new("ShaderNodeMixShader"),
    )
    tr_sh.inputs["Color"].default_value = tint
    for src, dst in (
        (lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"]),
        (shader_sock, mix_sh.inputs[1]),
        (tr_sh.outputs["BSDF"], mix_sh.inputs[2]),
        (mix_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(src, dst)


def domain_warped_noise(
    nt: Any, o_vec: Any, s1: float, amp: float, s2: float,
    detail: float = 8.0, rough: float = 0.65, dist: float = 1.6,
) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.75).outputs["Color"]
    warped = vmath(nt, "ADD", o_vec, s1=vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


def build_blast_fire_vol(vfx_root: Any) -> bpy.types.Material:
    """Turbulent AgX molten white-gold `(1.0, 0.72, 0.045)` -> amber-gold `(1.0, 0.36, 0.008)` + dark volcanic soot."""
    mat, nt, out = new_mat("Mat_Shotgun_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    o_vec = obj_vec(nt, vfx_root)
    turb = domain_warped_noise(nt, o_vec, 96.0, 0.007, 210.0, detail=9.0, rough=0.68, dist=1.45)
    fine = noise(nt, o_vec, 420.0, detail=6.0, rough=0.64, dist=0.80).outputs["Fac"]
    t_mix = mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = map_range(nt, t_mix, 0.36, 0.74, 0.0, 1.0, "SMOOTHSTEP")

    dist = _generated_radial_dist(nt, 0.78)
    outer = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, dist, 0.12, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, dist, 0.04, 0.38, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.78)
    mask = map_range(nt, math_n(nt, "SUBTRACT", outer, erode, clamp=True), 0.0, 0.48, 0.0, 1.0, "SMOOTHSTEP")

    nt.links.new(math_n(nt, "MULTIPLY", mask, mix_n(nt, "FLOAT", turb_s, 12.0, 34.0)), vol.inputs["Density"])
    nt.links.new(
        mix_n(nt, "RGBA", map_range(nt, core, 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"),
              (0.010, 0.009, 0.009, 1.0), (0.085, 0.040, 0.006, 1.0)),
        vol.inputs["Color"],
    )
    vol.inputs["Anisotropy"].default_value = 0.52
    flame = math_n(
        nt, "MULTIPLY",
        math_n(nt, "POWER", core, v1=1.28, clamp=True),
        map_range(nt, t_mix, 0.41, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True,
    )
    nt.links.new(math_n(nt, "MULTIPLY", flame, v1=18.0), vol.inputs["Emission Strength"])
    em_mid = mix_n(
        nt, "RGBA", map_range(nt, core, 0.18, 0.74, 0.0, 1.0, "SMOOTHSTEP"),
        (1.0, 0.36, 0.008, 1.0), (1.0, 0.56, 0.022, 1.0),
    )
    em_hot = mix_n(
        nt, "RGBA", map_range(nt, math_n(nt, "MULTIPLY", core, turb_s, clamp=True), 0.42, 0.84, 0.0, 1.0, "SMOOTHSTEP"),
        (1.0, 0.56, 0.022, 1.0), (1.0, 0.72, 0.045, 1.0), a_sock=em_mid,
    )
    nt.links.new(em_hot, vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_muzzle_blast_vol(vfx_root: Any) -> bpy.types.Material:
    """Semi-translucent turbulent molten amber-gold muzzle blast volume (ZERO opaque white origami flower)."""
    mat, nt, out = new_mat("Mat_Shotgun_Muzzle_Starburst")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    o_vec = obj_vec(nt, vfx_root)
    turb = domain_warped_noise(nt, o_vec, 52.0, 0.012, 135.0, detail=9.0, rough=0.68, dist=1.55)
    fine = noise(nt, o_vec, 280.0, detail=6.0, rough=0.64, dist=0.85).outputs["Fac"]
    t_mix = mix_n(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = map_range(nt, t_mix, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_n(
        nt, "MULTIPLY",
        map_range(nt, sep.outputs["X"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"),
        math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, sep.outputs["X"], 0.38, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True),
        clamp=True,
    )
    dist = _generated_radial_dist(nt, 0.55)
    rad_env = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, dist, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    env = math_n(nt, "MULTIPLY", ax_fade, rad_env, clamp=True)
    erode = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.72)
    mask = map_range(nt, math_n(nt, "SUBTRACT", env, erode, clamp=True), 0.0, 0.46, 0.0, 1.0, "SMOOTHSTEP")

    nt.links.new(math_n(nt, "MULTIPLY", mask, mix_n(nt, "FLOAT", turb_s, 3.2, 13.5)), vol.inputs["Density"])
    nt.links.new(
        mix_n(nt, "RGBA", turb_s, (0.032, 0.030, 0.030, 1.0), (0.18, 0.095, 0.016, 1.0)),
        vol.inputs["Color"],
    )
    vol.inputs["Anisotropy"].default_value = 0.58
    flame = math_n(nt, "MULTIPLY", mask, map_range(nt, t_mix, 0.40, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", flame, v1=15.5), vol.inputs["Emission Strength"])
    em_col = mix_n(
        nt, "RGBA", map_range(nt, math_n(nt, "MULTIPLY", env, turb_s, clamp=True), 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
        (1.0, 0.45, 0.015, 1.0), (1.0, 0.84, 0.24, 1.0),
    )
    nt.links.new(em_col, vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_muzzle_starburst(
    vfx_root: Any, name: str = "Mat_Shotgun_Bore_Fire_Core",
    c_outer: RGBA = (1.0, 0.45, 0.015, 1.0), c_core: RGBA = (1.0, 0.88, 0.34, 1.0),
    peak_em: float = 16.0, x_fade_start: float = 0.24,
) -> bpy.types.Material:
    """Turbulent AgX white-gold -> molten amber-gold inner plasma filaments (high-freq 3D `Noise`, shadow bypass)."""
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root), 110.0, 0.006, 240.0, detail=8.0, rough=0.66, dist=1.45)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    fade_l = map_range(nt, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    fade_r = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, sep.outputs["X"], x_fade_start, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    tip_fade = math_n(nt, "MULTIPLY", fade_l, fade_r, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    core_w = math_n(
        nt, "MULTIPLY",
        math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True),
        tip_fade, clamp=True,
    )
    glow = math_n(nt, "MULTIPLY", core_w, map_range(nt, turb, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "POWER", glow, v1=0.90, clamp=True), c_outer, c_core), em.inputs["Color"])
    nt.links.new(map_range(nt, glow, 0.0, 1.0, 0.0, peak_em), em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def build_ember_spark(
    name: str = "Mat_Shotgun_Ember_Spark", rgba: RGBA = (1.0, 0.64, 0.045, 1.0), strength: float = 28.0,
) -> bpy.types.Material:
    """Crisp incandescent AgX golden-amber ballistic spark emission (shadow-bypassed, ZERO white blobs)."""
    mat, nt, out = new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_blast_smoke_vol(vfx_root: Any) -> bpy.types.Material:
    """Wispy semi-translucent dark charcoal gunsmoke (`Density 3.5..10.5`, eroded by 3D `Noise`, ZERO cream mud)."""
    mat, nt, out = new_mat("Mat_Shotgun_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root), 46.0, 0.014, 118.0, detail=8.0, rough=0.66, dist=1.70)
    turb_s = map_range(nt, turb, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.60)
    radial = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, dist, 0.14, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = map_range(
        nt, math_n(nt, "SUBTRACT", radial, math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.76), clamp=True),
        0.0, 0.50, 0.0, 1.0, "SMOOTHSTEP",
    )
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.048, 0.047, 0.052, 1.0), 0.56
    nt.links.new(math_n(nt, "MULTIPLY", billow, map_range(nt, turb_s, 0.0, 1.0, 2.8, 10.2)), vol.inputs["Density"])
    vol.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_wispy_wake_shader(
    local_root: Any, name: str = "Mat_Shotgun_Pellet_Wake",
    rgba: RGBA = (0.88, 0.91, 0.96, 1.0), peak_op: float = 0.14, emit_str: float = 0.18,
) -> bpy.types.Material:
    """Gossamer-thin translucent supersonic vapor wake (`abs(dot(N,I))^3.2`, axial fade, soft wispy noise, shadow bypass)."""
    del local_root
    mat, nt, out = new_mat(name)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 2.2, 2.2)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    w_ns = noise(nt, mp.outputs["Vector"], 3.2, detail=3.0, rough=0.45, dist=0.22).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    fade_tail = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], 0.0, 0.80, 0.0, 1.0, "SMOOTHSTEP"), v1=1.5, clamp=True)
    fade_head = map_range(nt, sep.outputs["X"], 0.84, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge_f = math_n(nt, "POWER", dot_ni, v1=3.2, clamp=True)
    wisp_n = map_range(nt, w_ns, 0.28, 0.78, 0.32, 1.0, "SMOOTHSTEP")
    m_op = math_n(
        nt, "MULTIPLY",
        math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fade_tail, fade_head), edge_f),
        math_n(nt, "MULTIPLY", wisp_n, v1=float(peak_op)), clamp=True,
    )
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), rgba), (("Roughness",), 1.0), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Emission Color", "Emission"), rgba), (("Emission Strength",), float(emit_str))))
    tr, mix1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_op, mix1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    shadow_bypass(nt, mix1.outputs["Shader"], out)
    return mat


def build_vfx_materials(vfx_root: Any, hero_root: Any = None) -> dict[str, Any]:
    """Build AgX molten amber-gold propellant, volumetric muzzle blast, charcoal smoke, golden sparks & wakes."""
    root_w = hero_root or vfx_root
    return {
        "blast_fire_vol": build_blast_fire_vol(vfx_root),
        "muzzle_starburst": build_muzzle_blast_vol(vfx_root),
        "bore_fire_core": build_muzzle_starburst(
            vfx_root, "Mat_Shotgun_Bore_Fire_Core",
            (1.0, 0.36, 0.008, 1.0), (1.0, 0.72, 0.045, 1.0), peak_em=11.0, x_fade_start=0.80,
        ),
        "primer_spark_core": build_muzzle_starburst(
            vfx_root, "Mat_Shotgun_Primer_Spark_Core",
            (1.0, 0.45, 0.015, 1.0), (1.0, 0.86, 0.28, 1.0), peak_em=38.0, x_fade_start=0.35,
        ),
        "primer_spark_streak": build_ember_spark("Mat_Shotgun_Primer_Streak", (1.0, 0.68, 0.055, 1.0), 34.0),
        "ember_spark": build_ember_spark("Mat_Shotgun_Ember_Spark", (1.0, 0.56, 0.025, 1.0), 20.0),
        "blast_smoke_vol": build_blast_smoke_vol(vfx_root),
        "pellet_wake": build_wispy_wake_shader(root_w, "Mat_Shotgun_Pellet_Wake", (0.88, 0.91, 0.96, 1.0), 0.14, 0.18),
        "wad_wake": build_wispy_wake_shader(root_w, "Mat_Shotgun_Wad_Wake", (0.82, 0.85, 0.90, 1.0), 0.16, 0.14),
    }
