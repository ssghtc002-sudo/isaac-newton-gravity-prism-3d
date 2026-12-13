"""missile_mat_vfx.py — Episode #06 AgX Supersonic Plume, Afterburner, Blast Smoke, Radial Shock & Reticles (<= 340 lines).

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
100% local-space `TexCoord(object=local_root).Object`, 2-stage domain-warped 3D organic `Noise`,
ZERO `ShaderNodeTexVoronoi`, ZERO `ShaderNodeVolumePrincipled`, 100% `Is Shadow Ray` bypass on all FX.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import missile_contract as C  # noqa: E402

RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
AGX_AMBER_LO: RGBA = (1.0, 0.36, 0.008, 1.0)
AGX_AMBER_HI: RGBA = (1.0, 0.68, 0.035, 1.0)
AGX_CORE_HOT: RGBA = (1.0, 0.90, 0.46, 1.0)
VOLCANIC_SOOT: RGBA = (0.012, 0.010, 0.009, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]

def noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"]); return ns

def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]

def map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type = dtype, blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    if a_sock is not None: nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None: nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def shadow_bypass(nt: Any, vis_shader: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray` -> `Transparent BSDF` on glass & every VFX shader."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(vis_shader, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.25) -> Any:
    """2-stage domain-warped 3D organic Noise (ZERO Voronoi giraffe/tile webs)."""
    n1 = noise(nt, vec, s1, detail=4.0, rough=0.55, dist=0.55).outputs["Color"]
    warped = vmath(nt, "ADD", vec, s1=vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _edge_soft(nt: Any, power: float, blend: float = 0.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def _mix_transp(nt: Any, opac: Any, shader_out: Any) -> Any:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    if isinstance(opac, (int, float)): mx.inputs["Fac"].default_value = float(opac)
    else: nt.links.new(opac, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader_out, mx.inputs[2]); return mx.outputs["Shader"]


def _build_supersonic_plume(name: str, root: Any, mach_freq: float, strength_hi: float, edge_pow: float) -> bpy.types.Material:
    """Incandescent supersonic Mach-diamond plasma plume (white-hot core + crisp standing shock diamonds)."""
    mat, nt, out = new_mat(name)
    tc_g = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
    ax = sep.outputs["X"]
    axial_fade = math_n(nt, "MULTIPLY", map_range(nt, ax, 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP"),
                        map_range(nt, ax, 0.97, 1.0, 1.0, 0.90, "SMOOTHSTEP"), clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.1, 8.5, 8.5)), 2.8, 0.20, 8.5, detail=6.0, rough=0.58)
    cs = math_n(nt, "COSINE", math_n(nt, "MULTIPLY", ax, v1=mach_freq))
    cell = math_n(nt, "POWER", math_n(nt, "ADD", math_n(nt, "MULTIPLY", cs, v1=0.5), v1=0.5, clamp=True), v1=4.2, clamp=True)
    soft = _edge_soft(nt, edge_pow)
    center = math_n(nt, "POWER", soft, v1=2.0, clamp=True)
    diamond = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cell, center, clamp=True),
                     map_range(nt, ax, 0.20, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)

    front = map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, map_range(nt, turb, 0.14, 0.86, 0.48, 1.0, "SMOOTHSTEP"), clamp=True),
                  math_n(nt, "MULTIPLY", axial_fade, front, clamp=True), clamp=True)
    c_amb = mix_n(nt, "RGBA", map_range(nt, ax, 0.08, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AGX_AMBER_LO, AGX_AMBER_HI)
    hot_m = math_n(nt, "ADD", math_n(nt, "MULTIPLY", center, map_range(nt, ax, 0.42, 0.98, 0.0, 0.92, "SMOOTHSTEP"), clamp=True),
                   math_n(nt, "MULTIPLY", diamond, v1=1.0), clamp=True)
    c_hot = mix_n(nt, "RGBA", map_range(nt, hot_m, 0.22, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AGX_AMBER_HI, (1.0, 0.96, 0.72, 1.0), a_sock=c_amb)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, diamond, 0.45, 0.95, 0.0, 0.34, "SMOOTHSTEP"), (1.0, 0.96, 0.72, 1.0), (0.62, 0.84, 1.0, 1.0), a_sock=c_hot), em.inputs["Color"])
    base_str = map_range(nt, ax, 0.0, 1.0, 3.6, strength_hi, "SMOOTHSTEP")
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "ADD", base_str, math_n(nt, "MULTIPLY", diamond, v1=strength_hi * 1.15)),
                        map_range(nt, turb, 0.18, 0.82, 0.82, 1.18)), em.inputs["Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]), out)
    return mat


def _build_decoy_flare(root: Any) -> bpy.types.Material:
    """Blinding MTV magnesium decoy flare: incandescent white-amber core -> AgX molten amber-gold corona."""
    mat, nt, out = new_mat("Mat_Missile_DecoyFlare")
    turb = domain_warped_noise(nt, obj_vec(nt, root, (4.0, 4.0, 4.0)), 3.6, 0.28, 11.0, detail=6.0, rough=0.64)
    soft = _edge_soft(nt, 1.65); core = math_n(nt, "POWER", soft, v1=2.2, clamp=True)
    c_out = mix_n(nt, "RGBA", map_range(nt, turb, 0.20, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AGX_AMBER_LO, AGX_AMBER_HI)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, core, 0.28, 0.86, 0.0, 1.0, "SMOOTHSTEP"), AGX_AMBER_HI, (1.0, 0.93, 0.58, 1.0), a_sock=c_out), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, core, 0.0, 1.0, 10.0, 28.0, "SMOOTHSTEP"),
                        map_range(nt, turb, 0.18, 0.84, 0.78, 1.22)), em.inputs["Strength"])
    opac = math_n(nt, "MULTIPLY", soft, map_range(nt, turb, 0.14, 0.80, 0.50, 1.0, "SMOOTHSTEP"), clamp=True)
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]), out)
    return mat


def _build_flare_smoke(root: Any) -> bpy.types.Material:
    """Feathered sunlit cream-grey MTV decoy flare smoke ribbon (f=943..1428, locked)."""
    mat, nt, out = new_mat("Mat_Missile_FlareSmoke")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.8, 3.2, 3.2)), 2.8, 0.34, 7.5, detail=7.0, rough=0.66)
    soft = _edge_soft(nt, 2.20)
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP"),
                map_range(nt, sep.outputs["X"], 0.28, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    front = map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    t_op = map_range(nt, turb, 0.24, 0.78, 0.0, 0.56, "SMOOTHSTEP")
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, t_op, clamp=True), math_n(nt, "MULTIPLY", ax, front, clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.48, 0.50, 0.55, 1.0), (0.86, 0.84, 0.80, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.96, 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.06
    bsdf.inputs["Emission Color"].default_value = AGX_AMBER_HI
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.22, 0.75, 0.0, "SMOOTHSTEP"), v1=0.55), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, bsdf.outputs["BSDF"]), out)
    return mat


def _build_charred_smoke() -> bpy.types.Material:
    """Bold volcanic charcoal smoke wake pouring out of ruptured F-16 tailpipe."""
    mat, nt, out = new_mat("Mat_Missile_CharredSmoke")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 0.95, 0.95)), 1.5, 0.42, 3.0, detail=9.0, rough=0.66, dist=1.30)
    soft = _edge_soft(nt, 1.75)
    t_op = map_range(nt, turb, 0.26, 0.70, 0.0, 0.78, "SMOOTHSTEP")
    ax = map_range(nt, sep.outputs["X"], 0.0, 0.22, 0.16, 1.0, "SMOOTHSTEP")
    front = map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, t_op, clamp=True), math_n(nt, "MULTIPLY", ax, front, clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.014, 0.014, 0.018, 1.0), (0.042, 0.044, 0.050, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.98, 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.006
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.38, 0.010, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.78, 1.0, 0.0, 1.0, "SMOOTHSTEP"),
                        map_range(nt, turb, 0.42, 0.78, 0.0, 4.5, "SMOOTHSTEP")), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, bsdf.outputs["BSDF"]), out)
    _add_bump(nt, mat, out, turb, 0.055)
    return mat


def _build_laser_fuse_fan(root: Any) -> bpy.types.Material:
    """Active 8-beam optical laser proximity fuse fan: translucent electric-cyan rays fading to 0.0 by X=0.85..1.0."""
    mat, nt, out = new_mat("Mat_Missile_LaserFuseFan")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.rings_direction = "RINGS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 6.5, 0.22
    nt.links.new(obj_vec(nt, root, (8.0, 8.0, 8.0)), wv.inputs["Vector"])
    uv = nt.nodes.new("ShaderNodeUVMap"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    taper = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.12, 0.45, 1.0, "SMOOTHSTEP"),
                   map_range(nt, sep.outputs["X"], 0.36, 0.85, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    beam_w = map_range(nt, sep.outputs["Y"], 0.0, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    scan = map_range(nt, wv.outputs["Fac"], 0.15, 0.90, 0.65, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.30
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.22, 0.07),
                                         math_n(nt, "MULTIPLY", taper, beam_w, clamp=True), clamp=True), scan, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", wv.outputs["Fac"], (0.04, 0.82, 1.0, 1.0), (0.58, 0.96, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", scan, v1=4.2), em.inputs["Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]), out)
    return mat


def _add_bump(nt: Any, mat: Any, out: Any, height: Any, scale: float) -> None:
    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value, disp.inputs["Scale"].default_value = 0.5, float(scale)
    nt.links.new(height, disp.inputs["Height"]); nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    if hasattr(mat, "displacement_method"): mat.displacement_method = "BUMP"


def _build_tail_blast() -> bpy.types.Material:
    """AgX molten amber-gold fireball core (Em 24-42) + deep volcanic soot pockets + billowing bump."""
    mat, nt, out = new_mat("Mat_Missile_TailBlast")
    vec = obj_vec(nt, None, (1.42, 1.42, 1.42))
    turb = domain_warped_noise(nt, vec, 1.75, 0.48, 3.8, detail=10.0, rough=0.68, dist=1.55)
    fine = noise(nt, vec, 8.2, detail=8.0, rough=0.70, dist=0.85).outputs["Fac"]
    t_hi = mix_n(nt, "FLOAT", 0.30, 0.0, 0.0, a_sock=turb, b_sock=fine)
    r = vmath(nt, "LENGTH", obj_vec(nt, None))
    r_bias = map_range(nt, r, 0.68, 0.14, 0.0, 1.0, "SMOOTHSTEP")
    heat_raw = mix_n(nt, "FLOAT", 0.52, 0.0, 0.0, a_sock=t_hi, b_sock=r_bias)
    heat = nt.nodes.new("ShaderNodeValue")
    heat.name, heat.label, heat.outputs[0].default_value = "BlastHeat", "BlastHeat", 0.98
    for f in (1, C.EV["tail_blast"] - 1, C.EV["tail_blast"], C.EV["tail_blast"] + 12,
              C.EV["tail_blast"] + 24, C.EV["tail_blast"] + 56, C.TOTAL_FRAMES):
        g = C.laser_and_blast_state(float(f))["blast_glow"]
        heat.outputs[0].default_value = 0.74 + 0.26 * g if f >= C.EV["tail_blast"] else 0.98
        heat.outputs[0].keyframe_insert("default_value", frame=f)

    fire_m = map_range(nt, heat_raw, 0.40, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, heat_raw, 0.60, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    c_fire = mix_n(nt, "RGBA", fire_m, AGX_AMBER_LO, AGX_AMBER_HI)
    c_peak = mix_n(nt, "RGBA", hot_m, AGX_AMBER_HI, (1.0, 0.94, 0.58, 1.0), a_sock=c_fire)
    soot_c = mix_n(nt, "RGBA", turb, (0.010, 0.009, 0.011, 1.0), (0.028, 0.026, 0.030, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", fire_m, VOLCANIC_SOOT, AGX_AMBER_LO, a_sock=soot_c), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.98, 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.005
    nt.links.new(c_peak, bsdf.inputs["Emission Color"])
    em_lvl = map_range(nt, hot_m, 0.0, 1.0, 24.0, 42.0, "SMOOTHSTEP")
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, heat.outputs[0]), em_lvl), bsdf.inputs["Emission Strength"])

    erode = math_n(nt, "MULTIPLY", map_range(nt, t_hi, 0.32, 0.72, 0.0, 1.0, "SMOOTHSTEP"), _edge_soft(nt, 1.9), clamp=True)
    core_op = math_n(nt, "MULTIPLY", fire_m, _edge_soft(nt, 1.45), clamp=True)
    front = map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MAXIMUM", erode, core_op, clamp=True), front, clamp=True)
    shadow_bypass(nt, _mix_transp(nt, opac, bsdf.outputs["BSDF"]), out)
    _add_bump(nt, mat, out, t_hi, 0.068)
    return mat


def _build_blast_smoke() -> bpy.types.Material:
    """Volcanic black blast smoke with intense inner molten amber under-lighting & deep soot billows."""
    mat, nt, out = new_mat("Mat_Missile_BlastSmoke")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.35, 1.35, 1.35)), 1.6, 0.48, 3.6, detail=10.0, rough=0.70, dist=1.50)
    r = vmath(nt, "LENGTH", obj_vec(nt, None))
    in_glow = math_n(nt, "MULTIPLY", map_range(nt, r, 0.72, 0.22, 0.0, 1.0, "SMOOTHSTEP"),
                     map_range(nt, turb, 0.42, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.012, 0.012, 0.015, 1.0), (0.032, 0.034, 0.040, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.99, 0.0
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.004
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.42, 0.012, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", in_glow, v1=8.5), bsdf.inputs["Emission Strength"])
    front = map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    erode = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.34, 0.74, 0.0, 1.0, "SMOOTHSTEP"), _edge_soft(nt, 2.1), clamp=True)
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", erode, v1=0.95, clamp=True), front, clamp=True)
    shadow_bypass(nt, _mix_transp(nt, opac, bsdf.outputs["BSDF"]), out)
    _add_bump(nt, mat, out, turb, 0.068)
    return mat


def _build_blast_sparks() -> bpy.types.Material:
    """Incandescent molten amber-gold to white-hot spark streaks (`Emission = 28..44`)."""
    mat, nt, out = new_mat("Mat_Missile_BlastSparks")
    n = noise(nt, obj_vec(nt, None, (6.0, 6.0, 6.0)), 3.2, detail=4.0, rough=0.50).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.62, 0.04, 1.0), (1.0, 0.96, 0.70, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, n, 0.20, 0.80, 28.0, 44.0, "SMOOTHSTEP"), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out); return mat

def _build_shock_ring(root: Any) -> bpy.types.Material:
    """Thin translucent outer Mach condensation ring (opac <= 0.16, Em <= 0.22, ZERO opaque Principled beige fill)."""
    mat, nt, out = new_mat("Mat_Missile_ShockRing")
    uv, sep = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"]); r = sep.outputs["Y"]
    bell = math_n(nt, "MULTIPLY", map_range(nt, r, 0.0, 0.35, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, r, 0.55, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.6, 2.6, 2.6)), 3.2, 0.22, 8.5, detail=6.0, rough=0.60)
    opac = math_n(nt, "MULTIPLY", bell, map_range(nt, turb, 0.25, 0.85, 0.02, 0.16, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.82, 0.92, 1.0, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", bell, v1=0.22), em.inputs["Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]), out); return mat

def _build_cryo_mist(root: Any) -> bpy.types.Material:
    """Visible curling 77K liquid-nitrogen cold mist wisps around the Stirling cold finger (opac 0.45-0.65)."""
    mat, nt, out = new_mat("Mat_Missile_CryoMist")
    turb = domain_warped_noise(nt, obj_vec(nt, root, (14.0, 14.0, 14.0)), 2.8, 0.28, 6.5, detail=6.0, rough=0.62)
    opac = math_n(nt, "MULTIPLY", _edge_soft(nt, 1.35), map_range(nt, turb, 0.22, 0.78, 0.0, 0.62, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.76, 0.94, 1.0, 1.0)
    nt.links.new(map_range(nt, turb, 0.20, 0.85, 0.65, 1.55), em.inputs["Strength"])
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]), out); return mat

def _build_simple_em(name: str, rgba: RGBA, strength: float, opac: float = 0.92) -> bpy.types.Material:
    mat, nt, out = new_mat(name); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    shadow_bypass(nt, _mix_transp(nt, opac, em.outputs["Emission"]) if opac < 0.99 else em.outputs["Emission"], out); return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 13 AgX-calibrated, 100% shadow-bypassed optical VFX materials for Episode #06."""
    m_root, d_root = pick_root(local_roots, "missile", "hero"), pick_root(local_roots, "drone", "target", "missile", "hero")
    return {
        "rocket_plume": _build_supersonic_plume("Mat_Missile_RocketPlume", m_root, mach_freq=30.0, strength_hi=34.0, edge_pow=1.70),
        "jet_afterburner": _build_supersonic_plume("Mat_Jet_Afterburner", d_root, mach_freq=28.0, strength_hi=32.0, edge_pow=1.95),
        "decoy_flare": _build_decoy_flare(d_root), "flare_smoke": _build_flare_smoke(d_root), "charred_smoke": _build_charred_smoke(),
        "laser_fuse_fan": _build_laser_fuse_fan(m_root), "tail_blast": _build_tail_blast(), "blast_smoke": _build_blast_smoke(),
        "blast_sparks": _build_blast_sparks(), "shock_ring": _build_shock_ring(d_root), "cryo_mist": _build_cryo_mist(m_root),
        "ir_lock_reticle": _build_simple_em("Mat_Missile_IRLockReticle", (0.10, 0.95, 0.78, 1.0), 3.6, 0.90),
        "decoy_reject_reticle": _build_simple_em("Mat_Missile_DecoyRejectReticle", (1.0, 0.08, 0.01, 1.0), 3.2, 0.94),
    }
