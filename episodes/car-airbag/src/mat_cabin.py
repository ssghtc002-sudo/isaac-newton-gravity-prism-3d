"""mat_cabin.py — Exterior/Interior PBR & BSDF Shaders + Blender 5.3 Node Helpers (`car-airbag`)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

for _p in (str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[3] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import car_airbag_contract as C  # noqa: E402

try:
    import cc0_assets  # type: ignore[import-not-found]
except Exception:  # noqa: BLE001
    cc0_assets = None  # type: ignore[assignment]


def _fallback_root() -> Any:
    obj = bpy.data.objects.get("Airbag_ShaderRoot_Fallback")
    if obj is None:
        obj = bpy.data.objects.new("Airbag_ShaderRoot_Fallback", None)
        obj.empty_display_type, obj.empty_display_size, obj.hide_render, obj.hide_viewport = "PLAIN_AXES", 0.02, True, True
        if bpy.context.scene is not None:
            bpy.context.scene.collection.objects.link(obj)
    return obj

def pick_root(roots: dict[str, Any] | None, *keys: str) -> Any:
    for k in (*keys, "stage1", "hero", "stage2"):
        if roots and roots.get(k) is not None:
            return roots[k]
    return _fallback_root()

def new_mat(name: str, with_bsdf: bool = True) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled") if with_bsdf else None
    if bsdf is not None:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def set_bsdf(bsdf: Any, names: tuple[str, ...], val: Any) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val; return

def key_val(sock: Any, frame: int, val: float) -> None:
    sock.default_value = float(val)
    sock.keyframe_insert("default_value", frame=max(1, min(C.TOTAL_FRAMES, int(frame))))

def texcoord(nt: Any, root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = root if root is not None else _fallback_root(); return tc

def mix_rgba(nt: Any, blend: str = "MIX", fac: float = 0.5, a: tuple[float, float, float, float] = (0, 0, 0, 1), b: tuple[float, float, float, float] = (1, 1, 1, 1), fac_s: Any = None, a_s: Any = None, b_s: Any = None) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.blend_type, m.clamp_factor, m.clamp_result = "RGBA", blend, True, True
    m.inputs[0].default_value, m.inputs[6].default_value, m.inputs[7].default_value = float(fac), a, b
    for src, idx in ((fac_s, 0), (a_s, 6), (b_s, 7)):
        if src is not None: nt.links.new(src, m.inputs[idx])
    return m.outputs[2]

def mix_float(nt: Any, fac: float = 0.5, a: float = 0.0, b: float = 1.0, fac_s: Any = None, a_s: Any = None, b_s: Any = None, clamp: bool = True) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor, m.clamp_result = "FLOAT", True, clamp
    m.inputs[0].default_value, m.inputs[2].default_value, m.inputs[3].default_value = float(fac), float(a), float(b)
    for src, idx in ((fac_s, 0), (a_s, 2), (b_s, 3)):
        if src is not None: nt.links.new(src, m.inputs[idx])
    return m.outputs[0]

def math_op(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    if v0 is not None: nd.inputs[0].default_value = float(v0)
    if v1 is not None and len(nd.inputs) > 1: nd.inputs[1].default_value = float(v1)
    if s0 is not None: nt.links.new(s0, nd.inputs[0])
    if s1 is not None and len(nd.inputs) > 1: nt.links.new(s1, nd.inputs[1])
    return nd.outputs["Value"]

def noise(nt: Any, vec: Any, scale: float, detail: float = 5.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value = float(scale), float(detail)
    nd.inputs["Roughness"].default_value, nd.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, nd.inputs["Vector"]); return nd.outputs["Fac"]

def add_bump(nt: Any, h_s: Any, bsdf: Any, strength: float, dist: float = 0.001, invert: bool = False) -> None:
    b = nt.nodes.new("ShaderNodeBump"); b.invert, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = invert, float(strength), float(dist)
    nt.links.new(h_s, b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])

def shadow_bypass(nt: Any, shader_out: Any, out_node: Any) -> None:
    for lk in list(out_node.inputs["Surface"].links): nt.links.remove(lk)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(shader_out, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out_node.inputs["Surface"])

def _mat_asphalt(root: Any) -> Any:
    if cc0_assets is not None:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_asphalt"], res="2k")
            return cc0_assets.build_pbr_material("asphalt_pit_lane", maps, scale=0.35, box_projection=True, box_blend=0.25, normal_strength=0.85, roughness_mult=0.95, coord_object=root)
        except Exception:  # noqa: BLE001
            pass
    mat, nt, bsdf, _ = new_mat("asphalt_pit_lane"); tc = texcoord(nt, root)
    n1, n2, sep = noise(nt, tc.outputs["Object"], 2.2, 6.0, 0.62), noise(nt, tc.outputs["Object"], 65.0, 8.0, 0.72), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    lane = math_op(nt, "GREATER_THAN", s0=math_op(nt, "ABSOLUTE", s0=sep.outputs["X"]), v1=1.45)
    nt.links.new(mix_rgba(nt, fac_s=n1, a=(0.045, 0.048, 0.052, 1.0), b=(0.095, 0.098, 0.104, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=lane, a=0.48, b=0.72), bsdf.inputs["Roughness"])
    add_bump(nt, mix_float(nt, fac=0.35, a_s=n2, b_s=n1), bsdf, 0.28, 0.0025); return mat

def _mat_concrete(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Concrete_Barrier"); tc = texcoord(nt, root)
    n1, n2 = noise(nt, tc.outputs["Object"], 3.8, 7.0, 0.65), noise(nt, tc.outputs["Object"], 42.0, 6.0, 0.70)
    nt.links.new(mix_rgba(nt, fac_s=n1, a=(0.24, 0.245, 0.24, 1.0), b=(0.44, 0.435, 0.42, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=n2, a=0.76, b=0.92), bsdf.inputs["Roughness"])
    add_bump(nt, mix_float(nt, fac=0.45, a_s=n1, b_s=n2), bsdf, 0.30, 0.003); return mat

def _mat_volvo_paint(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Volvo_Paint"); tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 1600.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(mix_rgba(nt, fac_s=vor.outputs["Distance"], a=(0.065, 0.105, 0.165, 1.0), b=(0.11, 0.155, 0.23, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=vor.outputs["Distance"], a=0.22, b=0.28), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ("Metallic",), 0.64); set_bsdf(bsdf, ("IOR",), 1.55)
    set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 1.0); set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04); return mat

def _mat_dash_plastic(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Dash_Plastic"); tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    peb = mix_float(nt, fac=0.5, a_s=noise(nt, tc.outputs["Object"], 580.0, 9.0, 0.62), b_s=vor.outputs["Distance"])
    set_bsdf(bsdf, ("Base Color",), (0.026, 0.028, 0.032, 1.0)); set_bsdf(bsdf, ("IOR",), 1.49); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.08)
    nt.links.new(mix_float(nt, fac_s=peb, a=0.34, b=0.48), bsdf.inputs["Roughness"]); add_bump(nt, peb, bsdf, 0.18, 0.0005); return mat

def _mat_wheel_leather(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Wheel_Leather"); tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    gr = mix_float(nt, fac=0.35, a_s=vor.outputs["Distance"], b_s=noise(nt, tc.outputs["Object"], 160.0, 5.0))
    set_bsdf(bsdf, ("Base Color",), (0.020, 0.019, 0.021, 1.0)); set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.18)
    nt.links.new(mix_float(nt, fac_s=gr, a=0.46, b=0.64), bsdf.inputs["Roughness"]); add_bump(nt, gr, bsdf, 0.16, 0.0006); return mat

def _mat_airbag_nylon(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Airbag_Nylon"); tc, wx, wy = texcoord(nt, root), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.bands_direction, wy.bands_direction = "X", "Y"
    for w in (wx, wy):
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 260.0, 0.35; nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    wv = mix_float(nt, fac=0.5, a_s=wx.outputs["Fac"], b_s=wy.outputs["Fac"])
    nt.links.new(mix_rgba(nt, fac_s=wv, a=(0.71, 0.69, 0.64, 1.0), b=(0.82, 0.80, 0.75, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ("Roughness",), 0.78); set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.40); set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.08)
    add_bump(nt, wv, bsdf, 0.14, 0.0004); return mat

def _mat_windshield_crack(root: Any) -> Any:
    mat, nt, bsdf, out = new_mat("Windshield_Crack")
    tc, v1, v2 = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
    v1.feature, v1.inputs["Scale"].default_value, v2.feature, v2.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 22.0, "DISTANCE_TO_EDGE", 78.0
    for v in (v1, v2): nt.links.new(tc.outputs["Object"], v.inputs["Vector"])
    mr1, mr2 = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    for mr, fm, tm, src in ((mr1, 0.032, 1.0, v1), (mr2, 0.022, 0.65, v2)):
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, fm
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = tm, 0.0; nt.links.new(src.outputs["Distance"], mr.inputs["Value"])
    web, anim, f_hit = math_op(nt, "MAXIMUM", s0=mr1.outputs["Result"], s1=mr2.outputs["Result"], clamp=True), nt.nodes.new("ShaderNodeValue"), C.EV["bumper_impact"]
    for fr, v in ((1, 0.0), (f_hit - 1, 0.0), (f_hit + 10, 1.0), (1735, 1.0), (1785, 0.0), (C.TOTAL_FRAMES, 0.0)):
        key_val(anim.outputs[0], fr, v)
    crack = math_op(nt, "MULTIPLY", s0=web, s1=anim.outputs[0], clamp=True)
    nt.links.new(mix_rgba(nt, fac_s=crack, a=(0.90, 0.96, 0.98, 1.0), b=(0.98, 0.99, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=crack, a=0.025, b=0.62), bsdf.inputs["Roughness"])
    nt.links.new(mix_float(nt, fac_s=crack, a=0.92, b=0.22), bsdf.inputs["Transmission Weight" if "Transmission Weight" in bsdf.inputs else "Transmission"])
    set_bsdf(bsdf, ("IOR",), 1.52); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.30)
    add_bump(nt, crack, bsdf, 0.45, 0.0015, invert=True); shadow_bypass(nt, bsdf.outputs["BSDF"], out); return mat

def _mat_crash_fiducial(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Crash_Fiducial"); tc, chk = texcoord(nt, root), nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value, chk.inputs["Color1"].default_value, chk.inputs["Color2"].default_value = 18.0, (0.012, 0.012, 0.014, 1.0), (0.94, 0.66, 0.015, 1.0)
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"]); nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ("Roughness",), 0.28); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35); return mat

def _mat_seatbelt_webbing(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Seatbelt_Webbing"); tc, wv = texcoord(nt, root), nt.nodes.new("ShaderNodeTexWave")
    wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "DIAGONAL", 145.0, 0.25
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(mix_rgba(nt, fac_s=wv.outputs["Fac"], a=(0.032, 0.036, 0.044, 1.0), b=(0.068, 0.072, 0.082, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ("Roughness",), 0.82); set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.38); add_bump(nt, wv.outputs["Fac"], bsdf, 0.18, 0.0005); return mat

def _mat_lab_metal(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Lab_Metal"); tc, mp = texcoord(nt, root), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 2.5, 18.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = noise(nt, mp.outputs["Vector"], 12.0, 6.0, 0.65)
    set_bsdf(bsdf, ("Base Color",), (0.085, 0.095, 0.11, 1.0)); set_bsdf(bsdf, ("Metallic",), 0.90)
    set_bsdf(bsdf, ("Anisotropic",), 0.50); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.15)
    nt.links.new(mix_float(nt, fac_s=br, a=0.22, b=0.36), bsdf.inputs["Roughness"]); add_bump(nt, br, bsdf, 0.10, 0.0006); return mat

def build_cabin_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build Stage 1 exterior crash-lab & interior cabin PBR/BSDF shaders."""
    r1, rh = pick_root(roots, "stage1"), pick_root(roots, "hero", "stage1")
    return {
        "asphalt_pit_lane": _mat_asphalt(r1), "Concrete_Barrier": _mat_concrete(r1), "Volvo_Paint": _mat_volvo_paint(r1),
        "Dash_Plastic": _mat_dash_plastic(r1), "Wheel_Leather": _mat_wheel_leather(rh), "Airbag_Nylon": _mat_airbag_nylon(rh),
        "Windshield_Crack": _mat_windshield_crack(r1), "Crash_Fiducial": _mat_crash_fiducial(r1),
        "Seatbelt_Webbing": _mat_seatbelt_webbing(r1), "Lab_Metal": _mat_lab_metal(r1),
    }
