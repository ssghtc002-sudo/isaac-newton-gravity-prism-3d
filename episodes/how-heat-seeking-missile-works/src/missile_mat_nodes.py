"""missile_mat_nodes.py — Shared Blender 5.3 Local-Space Shader Node Primitives & Feathered Helpers (<= 150 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
AGX_AMBER_LO: RGBA = (1.0, 0.36, 0.008, 1.0)
AGX_AMBER_HI: RGBA = (1.0, 0.68, 0.035, 1.0)
AGX_CORE_HOT: RGBA = (1.0, 0.88, 0.34, 1.0)
VOLCANIC_SOOT: RGBA = (0.012, 0.011, 0.013, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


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


def noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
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


def map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = dtype, blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def shadow_bypass(nt: Any, vis_shader: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray` -> `Transparent BSDF` on glass & every VFX shader."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(vis_shader, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(
    nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.25
) -> Any:
    """2-stage domain-warped 3D organic Noise (ZERO Voronoi giraffe/tile webs)."""
    n1 = noise(nt, vec, s1, detail=4.0, rough=0.55, dist=0.55).outputs["Color"]
    warped = vmath(nt, "ADD", vec, s1=vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def fresnel_feather(nt: Any, power: float = 2.1) -> Any:
    """True view-normal feathering `abs(dot(N, I))^power` (kills hard plastic/lava-potato silhouettes)."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ndoti = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]), clamp=True)
    return math_n(nt, "POWER", ndoti, v1=float(power), clamp=True)


def front_mask(nt: Any) -> Any:
    return map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)


def mix_transp(nt: Any, opac: Any, shader_out: Any) -> Any:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    if isinstance(opac, (int, float)):
        mx.inputs["Fac"].default_value = float(opac)
    else:
        nt.links.new(opac, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(shader_out, mx.inputs[2])
    return mx.outputs["Shader"]


def add_transp(nt: Any, shader_out: Any) -> Any:
    """Pure additive Transparent + Emission shader (never occludes dark backdrops or interior shock diamonds)."""
    tr, ad = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(tr.outputs["BSDF"], ad.inputs[0])
    nt.links.new(shader_out, ad.inputs[1])
    return ad.outputs["Shader"]


def add_bump(nt: Any, mat: Any, out: Any, height: Any, scale: float) -> None:
    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value, disp.inputs["Scale"].default_value = 0.5, float(scale)
    nt.links.new(height, disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    if hasattr(mat, "displacement_method"):
        mat.displacement_method = "BUMP"
