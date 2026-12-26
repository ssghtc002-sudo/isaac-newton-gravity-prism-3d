"""p12_bedroom_props.py — S3-12 V2 Queen Bed, Closed Plush Navy Duvet, Indented Sleep Pillow, Lamp, 5:55 Clock (<= 350L)."""
from __future__ import annotations
import math, sys; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import p12_bedroom_env as ENV, studio_animation as SA  # noqa: E402
_SEG_ON_5 = ("a", "f", "g", "c", "d")
def _smoothstep(a: float, b: float, x: float) -> float: t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a))); return t * t * (3.0 - 2.0 * t)
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1; nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _make_lampshade_mat(name: str, local_root: Any, bulb_z: float = 0.955) -> bpy.types.Material:
    """Woven 2K linen shade + cross-thread warp/weft modulating a rich 3-stop warm internal bulb vertical gradient."""
    mat = ENV.make_pbr_mat(name, "rough_linen", local_root, scale=4.2, box_proj=False, normal_str=0.45, rough_mult=1.08, min_rough=0.78, tint=(0.98, 0.80, 0.56, 1.0), sat=0.52, val=1.12, sheen=0.44, drop_metallic=True, fallback_rgba=(0.82, 0.74, 0.62, 1.0))
    nt = mat.node_tree; n = nt.nodes.new
    bsdf, out = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None), next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return mat
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = 0.55
    tc_uv, w_x, w_y, n_sl = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise"))
    for w, d, sc in ((w_x, "X", 95.0), (w_y, "Y", 115.0)): w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, sc, 0.8; nt.links.new(tc_uv.outputs["UV"], w.inputs["Vector"])
    n_sl.inputs["Scale"].default_value, n_sl.inputs["Detail"].default_value = 42.0, 5.0; nt.links.new(tc_uv.outputs["UV"], n_sl.inputs["Vector"])
    weave = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "ADD", w_x.outputs["Fac"], w_y.outputs["Fac"]), 0.14), _math(nt, "ADD", 0.70, _math(nt, "MULTIPLY", n_sl.outputs["Fac"], 0.12)), True)
    tc_l, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"); tc_l.object = local_root; nt.links.new(tc_l.outputs["Object"], sep.inputs["Vector"])
    dz = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["Z"], bulb_z)); cr = n("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.00, (1.00, 0.72, 0.30, 1.0)
    cr.color_ramp.elements.new(0.45).color = (1.00, 0.48, 0.14, 1.0); cr.color_ramp.elements[-1].position, cr.color_ramp.elements[-1].color = 1.00, (0.82, 0.30, 0.08, 1.0)
    nt.links.new(_mr(nt, dz, 0.0, 0.135), cr.inputs["Fac"])
    em, add_s, lp, tr, mx = (n(t) for t in ("ShaderNodeEmission", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_math(nt, "MULTIPLY", _mr(nt, dz, 0.0, 0.135, 3.15, 0.72), weave), em.inputs["Strength"])
    nt.links.new(bsdf.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1]); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(add_s.outputs["Shader"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat
def _make_emissive_bypass_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> tuple[bpy.types.Material, Any]:
    mat, nt, out = ENV._new_nt(name); em, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, strength
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat, em
def _make_clock_acrylic_mat(name: str) -> bpy.types.Material:
    mat, nt, out = ENV._new_nt(name); lp, tr, gl, lw, mx1, mx2 = (nt.nodes.new(t) for t in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (0.80, 0.80, 0.82, 1.0), (0.90, 0.92, 0.95, 1.0), 0.025, 0.14
    nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat
def _make_vdi_plastic_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat, nt, out = ENV._new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.014, 0.014, 0.016, 1.0), 0.38, 1.49
    tc, ns, vor, mix_f, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeMix", "ShaderNodeBump"))
    tc.object, vor.feature, mix_f.data_type, mix_f.inputs[0].default_value = local_root, "SMOOTH_F1", "FLOAT", 0.45
    ns.inputs["Scale"].default_value, vor.inputs["Scale"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 180.0, 260.0, 0.10, 0.0004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mix_f.inputs[2]); nt.links.new(vor.outputs["Distance"], mix_f.inputs[3])
    nt.links.new(mix_f.outputs[0], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _add_cotton_weave_bump(mat: bpy.types.Material, local_root: Any) -> bpy.types.Material:
    """Splice 2-axis woven cotton warp+weft micro-bump (TexWave X+Y, Scale=90, Bump=0.38) atop 2K Fabric030 normal map."""
    nt = mat.node_tree; n = nt.nodes.new; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    tc, wx, wy, mx, bmp = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeBump")); tc.object = local_root
    for w, d in ((wx, "X"), (wy, "Y")): w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, 90.0, 0.6; nt.links.new(tc.outputs["UV"], w.inputs["Vector"])
    mx.data_type, mx.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "FLOAT", 0.5, 0.38, 0.0006
    nt.links.new(wx.outputs["Fac"], mx.inputs[2]); nt.links.new(wy.outputs["Fac"], mx.inputs[3]); nt.links.new(mx.outputs[0], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: prv = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(prv, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); return mat
def _make_settled_feather_mat(name: str) -> bpy.types.Material:
    """Coarse bold 14-vane translucent barbed down feather shader + fluffy down base + tapered quill (zero paper strips)."""
    mat, nt, out = ENV._new_nt(name); n = nt.nodes.new; tc, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_abs, v = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["X"], 0.5)), sep.outputs["Y"]
    ns, ns_d = n("ShaderNodeTexNoise"), n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns_d.inputs["Scale"].default_value, ns_d.inputs["Detail"].default_value = 14.0, 5.0, 28.0, 5.0
    nt.links.new(tc.outputs["UV"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], ns_d.inputs["Vector"])
    barbs = _mr(nt, _math(nt, "ADD", _math(nt, "SINE", _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", v, 102.3), _math(nt, "MULTIPLY", u_abs, 38.0))), _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.35)), -0.26, 0.34)
    down_w = _math(nt, "MULTIPLY", _mr(nt, v, 0.12, 0.42, 0.42, 1.0), _mr(nt, ns_d.outputs["Fac"], 0.18, 0.72, 0.48, 1.0), True)
    vane = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _mr(nt, v, 0.12, 0.18), _mr(nt, u_abs, 0.42, 0.50, 1.0, 0.0), True), _math(nt, "MULTIPLY", barbs, down_w, True), True)
    alpha = _math(nt, "MAXIMUM", _mr(nt, _math(nt, "SUBTRACT", _math(nt, "SUBTRACT", 0.056, _math(nt, "MULTIPLY", v, 0.036), True), u_abs), 0.0, 0.022), vane, True)
    bsdf, tl, tr, lp, bmp = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeBump"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, tl.inputs["Color"].default_value = (0.95, 0.92, 0.86, 1.0), 0.86, (0.98, 0.94, 0.88, 1.0)
    for k, val in (("Specular IOR Level", 0.14), ("Sheen Weight", 0.62)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = val
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.0004; nt.links.new(barbs, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], tl.inputs["Normal"])
    mx1, mx2, mx3 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader"), n("ShaderNodeMixShader"); mx1.inputs["Fac"].default_value = 0.42
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx1.inputs[2]); nt.links.new(alpha, mx2.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[1]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx3.inputs["Fac"]); nt.links.new(mx2.outputs["Shader"], mx3.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx3.inputs[2]); nt.links.new(mx3.outputs["Shader"], out.inputs["Surface"]); return mat
def _build_prop_materials(local_root: Any, C: Any) -> dict[str, bpy.types.Material]:
    duv_ok = bool(ENV.resolve_pbr_maps("Fabric030", source="acg", res="2K-JPG", drop_metallic=True))
    duv_id, duv_src, duv_res, duv_tint = ("Fabric030", "acg", "2K-JPG", (0.10, 0.17, 0.36, 1.0)) if duv_ok else ("fabric_pattern_05", "ph", "2k", (0.07, 0.12, 0.25, 1.0))
    lp = tuple(getattr(C, "LAMP_POS", (-1.04, 1.55, 0.58))) if C is not None else (-1.04, 1.55, 0.58)
    m_bulb, _ = _make_emissive_bypass_mat("Mat_P12_LampBulb", (1.00, 0.64, 0.24, 1.0), 12.0); m_led, em_led = _make_emissive_bypass_mat("Mat_P12_ClockRedLED", (1.00, 0.035, 0.012, 1.0), 5.5)
    b6b0, b6b1 = (getattr(C, "BEATS", {}) if C is not None else {}).get("6B_CLOCK_555", (1213, 1284)); tf = int(getattr(C, "TOTAL_FRAMES", 1440)) if C is not None else 1440
    for fr, val in ((1, 5.5), (max(1, b6b0 - 1), 5.5), (b6b0, 10.5), (b6b1, 10.5), (min(tf, b6b1 + 1), 5.5), (tf, 5.5)): em_led.inputs["Strength"].default_value = float(val); em_led.inputs["Strength"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(m_led.node_tree, "CONSTANT")
    m_duv = _add_cotton_weave_bump(ENV.make_pbr_mat("Mat_P12_NavyCharcoalDuvet", duv_id, local_root, source=duv_src, res=duv_res, scale=2.4, box_proj=False, normal_str=0.62, rough_mult=1.0, min_rough=0.85, max_rough=0.95, spec_ior=0.08, tint=duv_tint, sat=1.14, val=0.84, sheen=0.52, drop_metallic=True, fallback_rgba=(0.030, 0.050, 0.105, 1.0), fallback_rough=0.90), local_root)
    m_cuff = _add_cotton_weave_bump(ENV.make_pbr_mat("Mat_P12_DuvetCuffSlate", duv_id, local_root, source=duv_src, res=duv_res, scale=2.4, box_proj=False, normal_str=0.52, rough_mult=1.0, min_rough=0.85, max_rough=0.95, spec_ior=0.08, tint=(0.15, 0.24, 0.48, 1.0), sat=1.10, val=0.86, sheen=0.52, drop_metallic=True, fallback_rgba=(0.048, 0.075, 0.145, 1.0), fallback_rough=0.90), local_root)
    m_slp = _add_cotton_weave_bump(ENV.make_pbr_mat("Mat_P12_SleepPillowCotton", "cotton_jersey", local_root, scale=3.4, box_proj=False, normal_str=0.46, rough_mult=1.08, min_rough=0.88, max_rough=0.96, spec_ior=0.05, tint=(0.82, 0.80, 0.76, 1.0), sat=0.16, val=0.84, sheen=0.58, drop_metallic=True, fallback_rgba=(0.56, 0.55, 0.52, 1.0)), local_root)
    if (bs := next((nd for nd in m_slp.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None and bs.inputs["Base Color"].is_linked:
        nt_s, c_in = m_slp.node_tree, bs.inputs["Base Color"].links[0].from_socket; nt_s.links.remove(bs.inputs["Base Color"].links[0]); ao_s, mx_s = nt_s.nodes.new("ShaderNodeAmbientOcclusion"), nt_s.nodes.new("ShaderNodeMix")
        ao_s.samples, ao_s.only_local, ao_s.inputs["Distance"].default_value, mx_s.data_type, mx_s.blend_type, mx_s.clamp_factor, mx_s.inputs[0].default_value = 8, False, 0.14, "RGBA", "MULTIPLY", True, 1.0
        nt_s.links.new(c_in, mx_s.inputs[6]); nt_s.links.new(_mr(nt_s, ao_s.outputs["AO"], 0.0, 1.0, 0.50, 1.0), mx_s.inputs[7]); nt_s.links.new(mx_s.outputs[2], bs.inputs["Base Color"])
    return {"walnut": ENV.make_pbr_mat("Mat_P12_FurnitureWalnut", "oak_veneer_01", local_root, scale=1.35, box_proj=False, normal_str=0.20, rough_mult=1.08, min_rough=0.36, spec_ior=0.36, tint=(0.38, 0.28, 0.21, 1.0), coat=0.0, fallback_rgba=(0.12, 0.068, 0.036, 1.0), fallback_rough=0.44),
            "sheet": ENV.make_pbr_mat("Mat_P12_CreamFittedSheet", "cotton_jersey", local_root, scale=2.6, box_proj=False, normal_str=0.38, rough_mult=1.05, min_rough=0.78, tint=(0.98, 0.96, 0.90, 1.0), sat=0.30, val=1.18, sheen=0.48, drop_metallic=True, fallback_rgba=(0.56, 0.52, 0.45, 1.0)),
            "pillow_spare": ENV.make_pbr_mat("Mat_P12_SparePillowCotton", "cotton_jersey", local_root, scale=2.8, box_proj=True, normal_str=0.34, rough_mult=1.08, min_rough=0.80, tint=(1.00, 0.99, 0.96, 1.0), sat=0.16, val=1.28, sheen=0.48, drop_metallic=True, fallback_rgba=(0.68, 0.66, 0.62, 1.0)),
            "pillow_sleep": m_slp, "pillow_piping": ENV.make_bsdf_mat("Mat_P12_SleepPillowPiping", local_root, (0.44, 0.43, 0.41, 1.0), rough=0.88, met=0.0, n_scale=120.0, b_str=0.08, b_dist=0.0005),
            "duvet": m_duv, "duvet_cuff": m_cuff, "brass": ENV.make_bsdf_mat("Mat_P12_PropBrass", local_root, (0.78, 0.58, 0.28, 1.0), rough=0.20, met=0.95, n_scale=110.0, b_str=0.02, b_dist=0.0002),
            "shade": _make_lampshade_mat("Mat_P12_LinenLampShade", local_root, bulb_z=float(lp[2]) + 0.375), "bulb": m_bulb, "clock_body": _make_vdi_plastic_mat("Mat_P12_ClockBlackPolymer", local_root),
            "clock_trim": ENV.make_bsdf_mat("Mat_P12_ClockGunmetalTrim", local_root, (0.09, 0.095, 0.105, 1.0), rough=0.26, met=0.88, n_scale=80.0, b_str=0.015, b_dist=0.0002),
            "clock_face": ENV.make_bsdf_mat("Mat_P12_ClockCavityBack", local_root, (0.005, 0.005, 0.006, 1.0), rough=0.88), "led_on": m_led,
            "led_off": ENV.make_bsdf_mat("Mat_P12_ClockGhostLED", local_root, (0.022, 0.004, 0.004, 1.0), rough=0.45), "acrylic": _make_clock_acrylic_mat("Mat_P12_ClockAcrylicCover"), "feather": _make_settled_feather_mat("Mat_P12_SettledDownFeather")}
def _build_queen_bed(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Non-overlapping walnut headboard (ZERO Z-fighting black notch / specular bar!) + Subsurf fitted-sheet mattress."""
    bed_specs = (("BedRailL", -0.78, -0.73, -0.20, 1.725, 0.16, 0.30, 0.003, 2, False), ("BedRailR", 0.73, 0.78, -0.20, 1.725, 0.16, 0.30, 0.003, 2, False), ("BedFootboard", -0.78, 0.78, -0.25, -0.20, 0.16, 0.36, 0.004, 2, False),
                 ("BedDeck", -0.73, 0.73, -0.20, 1.725, 0.23, 0.26, 0.0, 2, False), ("HeadboardPostL", -0.785, -0.725, 1.725, 1.795, 0.00, 1.310, 0.0035, 3, True), ("HeadboardPostR", 0.725, 0.785, 1.725, 1.795, 0.00, 1.310, 0.0035, 3, True),
                 ("HeadboardTop", -0.794, 0.794, 1.718, 1.802, 1.310, 1.384, 0.007, 4, True), ("HeadboardMid", -0.725, 0.725, 1.734, 1.786, 0.555, 0.620, 0.003, 3, True), ("BedLegFL", -0.76, -0.70, -0.24, -0.18, 0.00, 0.16, 0.003, 2, False), ("BedLegFR", 0.70, 0.76, -0.24, -0.18, 0.00, 0.16, 0.003, 2, False))
    objs = [ENV.box_mesh(f"Prop_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats["walnut"]], col, parent, bevel=bv, plank_uv=True, bevel_segs=bs, smooth_bevel=sb) for tg, x0, x1, y0, y1, z0, z1, bv, bs, sb in bed_specs]
    objs.extend(ENV.box_mesh(f"Prop_P12_HeadboardSlat_{i:02d}", -0.66 + i * 0.11 - 0.036, -0.66 + i * 0.11 + 0.036, 1.744, 1.776, 0.620, 1.310, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True, bevel_segs=3, smooth_bevel=True) for i in range(13))
    me_m = bpy.data.meshes.new("Mesh_Prop_P12_Mattress"); me_m.materials.append(mats["sheet"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.755, 0.410)) @ Matrix.Diagonal((1.49, 1.92, 0.296, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.072, segments=8, affect="EDGES", clamp_overlap=True); bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > 0.45: nx, ny = max(-1.0, min(1.0, v.co.x / 0.745)), max(-1.0, min(1.0, (v.co.y - 0.755) / 0.96)); v.co.z = min(0.560, v.co.z + 0.015 * max(0.0, 1.0 - nx * nx) * max(0.0, 1.0 - ny * ny) + 0.0020 * math.sin(v.co.x * 20.0) * math.sin(v.co.y * 18.0))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); uv_m = bm.loops.layers.uv.verify()
    for f in bm.faces: f.smooth = True; [setattr(lp[uv_m], "uv", (lp.vert.co.x * 0.9 + (0.28 if abs(f.normal.x) > 0.6 else 0.0) * lp.vert.co.z, lp.vert.co.y * 0.9 + (0.28 if abs(f.normal.y) > 0.6 else 0.0) * lp.vert.co.z)) for lp in f.loops]
    bm.to_mesh(me_m); bm.free(); o_mat = bpy.data.objects.new("Prop_P12_Mattress", me_m); o_mat.parent = parent; col.objects.link(o_mat)
    ss = o_mat.modifiers.new("MattressSmooth", "SUBSURF"); ss.levels, ss.render_levels = 2, 2; objs.append(o_mat); return objs
def _duvet_surface_point(u: float, v: float, pulled: float, z_sb: float = 0.780, px_h: float = 0.255, y_sf: float = 0.255, y_sb: float = 1.060) -> tuple[float, float, float]:
    """Cozy navy quilt: indented 7-pillow cradle + seamless waist wrap + plush Beat 6C drape (crest <= 0.985m)."""
    au, su = abs(u), (1.0 if u >= 0.0 else -1.0)
    if au <= 0.72: x, side_drop = (u / 0.72) * 0.755, 0.0
    else:
        st = (au - 0.72) / 0.28; x = su * (0.755 + 0.046 * math.sin(0.5 * math.pi * st) + 0.010 * math.sin(v * 14.0 + su * 1.4) * st)
        side_drop = 0.295 * (max(0.0, st) ** 1.22) * (1.0 - 0.32 * pulled * _smoothstep(0.42, 0.95, v))
    if v < 0.14:
        ft = (0.14 - v) / 0.14
        return (x, -0.23 - 0.044 * math.sin(0.5 * math.pi * ft), max(0.25, 0.566 - 0.26 * (max(0.0, ft) ** 1.2) - side_drop * 0.65))
    ax, t, tuck, flank = abs(x), min(1.0, (v - 0.14) / 0.78), _smoothstep(0.92, 1.0, v), _smoothstep(0.34, 0.70, abs(x))
    z_cradle_mid = max(0.715, z_sb + 0.017) - 0.018; z_rim_mid = z_cradle_mid + 0.018
    lap_x, lap_y, y_main = 1.0 - _smoothstep(0.34, 0.72, ax), _smoothstep(0.04, 0.28, t), -0.23 + 1.315 * t
    cradle = (1.0 - _smoothstep(px_h - 0.015, px_h + 0.075, ax)) * _smoothstep(y_sf - 0.08, y_sf - 0.01, y_main) * (1.0 - _smoothstep(y_sb + 0.005, y_sb + 0.055, y_main))
    rim_puff = 0.008 * (1.0 - cradle) * _smoothstep(y_sf - 0.16, y_sf, y_main) * lap_x * (1.0 - tuck)
    waves_r = (0.0046 * math.sin(x * 11.0 + t * 5.0) + 0.0026 * math.cos(x * 19.0 - t * 12.0)) * (1.0 - 0.75 * cradle) * (1.0 - _smoothstep(0.68, 0.96, au))
    cuff_lift = min(0.012, max(0.0, 0.731 - z_cradle_mid)) * _smoothstep(0.86, 0.96, v) * (1.0 - _smoothstep(0.58, 0.76, ax))
    y_rest = y_main + tuck * (0.085 * (1.0 - flank) + 0.345 * flank)
    z_rest_raw = 0.562 + (z_rim_mid - 0.562) * lap_x * lap_y - 0.018 * cradle + rim_puff + waves_r + cuff_lift - side_drop
    z_flank = 0.566 + 0.115 * (1.0 - _smoothstep(0.34, 0.70, ax)) - side_drop
    z_rest = z_rest_raw * (1.0 - tuck * flank) + z_flank * (tuck * flank) - 0.022 * tuck * (1.0 - flank)
    if pulled <= 1e-6: return (x, y_rest, max(0.25, z_rest))
    wide_x, tp = 1.0 - _smoothstep(0.34, 0.68, ax), min(1.0, (v - 0.14) / 0.745)
    s_up = 0.40 * max(0.0, min(1.0, (tp - 0.32) / 0.68)) + 0.60 * _smoothstep(0.32, 1.0, tp)
    crest_w = _smoothstep(0.66, 0.84, v) * (1.0 - 0.35 * _smoothstep(0.96, 1.0, v))
    wave_x = (0.011 * math.exp(-(((x + 0.008) / 0.052) ** 2)) - 0.004 * math.exp(-(((x - 0.052) / 0.045) ** 2)) + 0.016 * math.exp(-(((x + 0.275) / 0.088) ** 2)) + 0.015 * math.exp(-(((x - 0.280) / 0.090) ** 2)) + 0.0045 * math.sin(x * 13.0 + 0.85) + 0.0030 * math.cos(x * 21.0 - 0.55)) * (0.45 + 0.55 * crest_w)
    rl2, rr2 = ((x - 0.132) / 0.094) ** 2 + ((v - 0.845) / 0.100) ** 2, ((x + 0.136) / 0.094) ** 2 + ((v - 0.850) / 0.100) ** 2
    rl, rr = math.sqrt(rl2), math.sqrt(rr2)
    hand_dip = -0.019 * (math.exp(-rl2) + math.exp(-rr2)) + 0.0040 * (math.exp(-(((rl - 1.48) / 0.48) ** 2)) + math.exp(-(((rr - 1.48) / 0.48) ** 2))) * _smoothstep(0.72, 0.84, v)
    z_hem_mid = 0.925 + wave_x + hand_dip + 0.0045 * math.cos(x * 9.2 + 0.5) * crest_w
    z_drape = 0.562 + (z_cradle_mid - 0.562) * lap_x * lap_y; z_quilt = z_drape + (z_hem_mid - z_drape) * s_up * wide_x - side_drop * (1.0 - 0.30 * s_up)
    w_top = _smoothstep(0.46, 0.70, v) * (1.0 - 0.42 * _smoothstep(0.95, 1.0, v)) * (0.28 + 0.72 * wide_x) * (1.0 - 0.78 * min(1.0, math.exp(-rl2) + math.exp(-rr2)))
    drape_6c = (0.0145 * math.sin(x * 7.2 + v * 15.0 + 0.65) * (0.65 + 0.35 * math.cos(x * 4.3 - v * 9.0)) + 0.0090 * math.sin(v * 32.0 - x * 5.8 + 1.35 * math.sin(x * 3.6 + 0.4)) + 0.0060 * math.cos(x * 13.5 + v * 22.0 - 0.8)) * w_top
    h_folds = (0.014 * math.sin(v * 26.0 + 0.55 * math.cos(x * 3.8)) + 0.007 * math.sin(v * 44.0 - 0.75 * math.sin(x * 5.0) + 1.2)) * _smoothstep(0.28, 0.54, v) * (1.0 - _smoothstep(0.74, 0.84, v)) * (0.30 + 0.70 * wide_x)
    z_pull = z_quilt + h_folds + drape_6c + 0.0045 * math.sin(math.pi * _smoothstep(0.84, 0.96, v)) * wide_x * (0.75 + 0.45 * math.sin(x * 10.5 + 0.7)) - tuck * (0.024 * (1.0 - flank) + 0.185 * flank * wide_x)
    y_wave = (0.024 * math.exp(-(((x + 0.018) / 0.085) ** 2)) - 0.020 * math.exp(-(((x - 0.140) / 0.085) ** 2)) - 0.022 * math.exp(-(((x + 0.145) / 0.085) ** 2)) + 0.014 * math.sin(x * 9.8 + 0.65) + 0.007 * math.cos(x * 16.2 - 0.6)) * _smoothstep(0.62, 0.92, v)
    y_pull = y_main + (-0.028 * wide_x + y_wave) * _smoothstep(0.55, 0.93, v) * (1.0 - tuck) + tuck * (0.095 * (1.0 - flank) + 0.285 * flank)
    return (x, y_rest + (y_pull - y_rest) * pulled, max(0.25, z_rest + (z_pull - z_rest) * pulled))
def _duvet_closed_verts(nu: int, nv: int, pulled: float, z_sb: float = 0.780, px_h: float = 0.255, y_sf: float = 0.255, y_sb: float = 1.060) -> list[Vector]:
    us, vs = [-1.0 + 2.0 * iu / (nu - 1) for iu in range(nu)], [iv / (nv - 1) for iv in range(nv)]
    mid = [[Vector(_duvet_surface_point(u, v, pulled, z_sb, px_h, y_sf, y_sb)) for v in vs] for u in us]
    top_v: list[Vector] = []; bot_v: list[Vector] = []
    for iu in range(nu):
        u, edge_u = us[iu], _smoothstep(0.84, 1.0, abs(us[iu]))
        for iv in range(nv):
            v, p = vs[iv], mid[iu][iv]
            du, dv = mid[min(nu - 1, iu + 1)][iv] - mid[max(0, iu - 1)][iv], mid[iu][min(nv - 1, iv + 1)] - mid[iu][max(0, iv - 1)]
            nrm = du.cross(dv); nrm = nrm.normalized() if nrm.length > 1e-7 else Vector((0.0, 0.0, 1.0))
            if nrm.z < -0.5 and abs(u) < 0.72 and v > 0.14: nrm = -nrm
            baffle = (0.0050 + 0.0026 * pulled) * math.sin(u * 10.0 * math.pi + 0.3 * pulled) * math.sin(v * 10.0 * math.pi) * (1.0 - edge_u) * (1.0 - _smoothstep(0.80 + 0.12 * pulled, 0.94 + 0.05 * pulled, v))
            th = (0.026 + 0.002 * _smoothstep(0.84, 0.94, v) * (1.0 - _smoothstep(0.95, 1.0, v)) + 0.0204 * pulled * _smoothstep(0.84, 0.885, v) * (1.0 - _smoothstep(0.925, 0.97, v))) * (1.0 - 0.35 * edge_u) * (1.0 - 0.42 * _smoothstep(0.95, 1.0, v))
            top_v.append(p + nrm * (0.55 * th + baffle)); bp = p - nrm * (0.45 * th); bp.z = max(0.245, bp.z); bot_v.append(bp)
    return top_v + bot_v
def _build_animated_duvet(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> bpy.types.Object:
    """Closed watertight plush quilted navy duvet + indented cradle + organic folded Beat 6C pull-up."""
    nu, nv, n_lay = 62, 56, 62 * 56
    z_sb, px_h = (float(getattr(C, "Z_STACK_BASE", 0.780)), float(getattr(C, "PILLOW_HALF_X", 0.255))) if C is not None else (0.780, 0.255)
    y_sf, y_sb = (float(getattr(C, "Y_STACK_FRONT", 0.255)), float(getattr(C, "Y_STACK_BACK", 1.060))) if C is not None else (0.255, 1.060)
    me = bpy.data.meshes.new("Mesh_Prop_P12_Duvet"); me.materials.append(mats["duvet"]); me.materials.append(mats["duvet_cuff"])
    bm = bmesh.new(); bvs = [bm.verts.new(co) for co in _duvet_closed_verts(nu, nv, 0.0, z_sb, px_h, y_sf, y_sb)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            mi, a, b, c, d = (1 if j >= nv - 8 else 0), i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1
            for q in ((a, b, c, d), (n_lay + a, n_lay + d, n_lay + c, n_lay + b)): fq = bm.faces.new([bvs[k] for k in q]); fq.smooth, fq.material_index = True, mi
        bm.faces.new((bvs[i * nv], bvs[n_lay + i * nv], bvs[n_lay + (i + 1) * nv], bvs[(i + 1) * nv])).smooth = True
        ft = bm.faces.new((bvs[i * nv + nv - 1], bvs[(i + 1) * nv + nv - 1], bvs[n_lay + (i + 1) * nv + nv - 1], bvs[n_lay + i * nv + nv - 1])); ft.smooth, ft.material_index = True, 1
    for j in range(nv - 1):
        mi, r0 = (1 if j >= nv - 8 else 0), (nu - 1) * nv + j
        for q in ((j, j + 1, n_lay + j + 1, n_lay + j), (r0, n_lay + r0, n_lay + r0 + 1, r0 + 1)): fs = bm.faces.new([bvs[k] for k in q]); fs.smooth, fs.material_index = True, mi
    bm.verts.index_update(); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops: iu, iv = divmod(lp.vert.index % n_lay, nv); lp[uv_l].uv = ((iu / (nu - 1)) * 2.1, (iv / (nv - 1)) * 1.9)
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new("Prop_P12_Duvet", me); obj.parent = parent; col.objects.link(obj)
    obj.shape_key_add(name="Basis", from_mix=False); kb = obj.shape_key_add(name="PulledUp", from_mix=False)
    for k, co in enumerate(_duvet_closed_verts(nu, nv, 1.0, z_sb, px_h, y_sf, y_sb)): kb.data[k].co = co
    ss = obj.modifiers.new("DuvetSmooth", "SUBSURF"); ss.levels, ss.render_levels = 1, 1
    f0 = int((getattr(C, "EV", {}) if C is not None else {}).get("blanket_pull", 1296)); f1 = f0 + 66
    tf, pull_fn = (int(getattr(C, "TOTAL_FRAMES", 1440)) if C is not None else 1440), (getattr(C, "blanket_pull_at", None) if C is not None else None)
    for fr in sorted({1, max(1, f0 - 1), *range(f0, min(tf, f1) + 1, 2), min(tf, f1), min(tf, f1 + 1), tf}): kb.value = max(0.0, min(1.0, float(pull_fn(fr)) if callable(pull_fn) else _smoothstep(float(f0), float(f1), float(fr)))); kb.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return obj
def _build_settled_feather(name: str, loc: tuple[float, float, float], length: float, width: float, yaw_deg: float, mat: bpy.types.Material, col: Any, parent: Any, b6b0: int, tf: int) -> bpy.types.Object:
    """Physically notched V-barb down feather silhouette + slender tapered 3D central quill (zero smooth paper strips)."""
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm, nu, nv, nq = bmesh.new(), 7, 29, 15; uv_l = bm.loops.layers.uv.verify()
    def _sp(t: float) -> tuple[float, float, float]: return (0.085 * width * math.sin(math.pi * t), (t - 0.52) * length, 0.0004 + 0.0024 * math.sin(math.pi * t))
    q_rings = [([bm.verts.new((_sp(0.95 * iq / (nq - 1))[0] + (0.00058 - 0.00042 * (0.95 * iq / (nq - 1))) * math.cos(0.5 * math.pi * k), _sp(0.95 * iq / (nq - 1))[1], _sp(0.95 * iq / (nq - 1))[2] + (0.00058 - 0.00042 * (0.95 * iq / (nq - 1))) * math.sin(0.5 * math.pi * k))) for k in range(4)], 0.95 * iq / (nq - 1)) for iq in range(nq)]
    for iq in range(nq - 1):
        (r0, t0), (r1, t1) = q_rings[iq], q_rings[iq + 1]
        for k in range(4): fq = bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k])); fq.smooth = True; [setattr(lp[uv_l], "uv", (0.5, tv)) for lp, tv in zip(fq.loops, (t0, t0, t1, t1))]
    rn, ln, grid = (0.30, 0.48, 0.67, 0.84), (0.25, 0.43, 0.62, 0.79), []
    for iu in range(nu):
        u, row = iu / (nu - 1), []; s = 2.0 * u - 1.0
        for iv in range(nv):
            t, ut = 0.14 + 0.86 * iv / (nv - 1), 0.02 + 0.96 * iv / (nv - 1); x0, y0, z0 = _sp(t)
            env = max(0.0004, 0.52 * width * (math.sin(math.pi * (ut ** 0.72)) ** 0.76))
            ntc = min(1.0 - 0.66 * math.exp(-(((t - nc) / 0.026) ** 2)) for nc in (rn if s >= 0.0 else ln)) * (0.88 + 0.12 * (iv % 2))
            dx = s * env * (1.0 - (1.0 - ntc) * (abs(s) ** 1.25)); row.append((bm.verts.new((x0 + dx, y0 + 0.34 * abs(dx), z0 + 0.0014 * s * s + 0.0004 * math.sin(iv * 2.1 + s))), u, t))
        grid.append(row)
    for iu in range(nu - 1):
        for iv in range(nv - 1): cs = (grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]); fv = bm.faces.new([c[0] for c in cs]); fv.smooth = True; [setattr(lp[uv_l], "uv", (c[1], c[2])) for lp, c in zip(fv.loops, cs)]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.rotation_euler, obj.parent = Vector(loc), (0.0, 0.0, math.radians(yaw_deg)), parent
    obj.visible_shadow = False; col.objects.link(obj); SA.keyframe_visibility(obj, [(b6b0, tf)], total_frames=tf); return obj
def _build_nightstand_and_lamp(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> list[bpy.types.Object]:
    ns_specs = (("NightstandTop", -1.205, -0.795, 1.255, 1.685, 0.556, 0.580, 0.003, 3, True), ("NightstandBody", -1.19, -0.81, 1.275, 1.67, 0.16, 0.556, 0.0025, 2, False),
                ("NightstandDrawerTop", -1.175, -0.825, 1.260, 1.276, 0.368, 0.542, 0.0025, 2, False), ("NightstandDrawerBot", -1.175, -0.825, 1.260, 1.276, 0.178, 0.354, 0.0025, 2, False))
    objs = [ENV.box_mesh(f"Prop_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats["walnut"]], col, parent, bevel=bv, plank_uv=True, bevel_segs=bs, smooth_bevel=sb) for tg, x0, x1, y0, y1, z0, z1, bv, bs, sb in ns_specs]
    me_hw = bpy.data.meshes.new("Mesh_Prop_P12_NightstandHW"); me_hw.materials.append(mats["walnut"]); me_hw.materials.append(mats["brass"]); bm = bmesh.new()
    for lx, ly in ((-1.15, 1.31), (-0.85, 1.31), (-1.15, 1.63), (-0.85, 1.63)): ENV.add_lathe(bm, ((0.011, 0.0), (0.012, 0.025)), 18, lx, ly, 0.0, 1); ENV.add_lathe(bm, ((0.012, 0.025), (0.018, 0.160)), 18, lx, ly, 0.0, 0)
    for kz in (0.455, 0.266):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=22, radius1=0.0055, radius2=0.0055, depth=0.016, matrix=Matrix.Translation((-1.00, 1.252, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=26, radius1=0.012, radius2=0.013, depth=0.009, matrix=Matrix.Translation((-1.00, 1.242, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True; (setattr(f, "material_index", 1) if f.calc_center_median().y < 1.26 else None)
    bm.to_mesh(me_hw); bm.free(); o_hw = bpy.data.objects.new("Prop_P12_NightstandHW", me_hw); o_hw.parent = parent; col.objects.link(o_hw); objs.append(o_hw)
    lx, ly, lz = tuple(getattr(C, "LAMP_POS", (-1.04, 1.55, 0.580))) if C is not None else (-1.04, 1.55, 0.580)
    me_lb = bpy.data.meshes.new("Mesh_Prop_P12_LampBase"); me_lb.materials.append(mats["brass"]); me_lb.materials.append(mats["bulb"]); bm = bmesh.new()
    ENV.add_lathe(bm, ((0.072, 0.0), (0.074, 0.010), (0.068, 0.022), (0.042, 0.036), (0.024, 0.060), (0.028, 0.145), (0.014, 0.220), (0.011, 0.295), (0.018, 0.305), (0.018, 0.330)), 44, lx, ly, lz, 0)
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.028, matrix=Matrix.Translation((lx, ly, lz + 0.375)))
    for f in bm.faces: f.smooth = True; (setattr(f, "material_index", 1) if f.calc_center_median().z > lz + 0.340 else None)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_lb); bm.free(); o_lb = bpy.data.objects.new("Prop_P12_LampBase", me_lb); o_lb.parent = parent; col.objects.link(o_lb); objs.append(o_lb)
    me_sh = bpy.data.meshes.new("Mesh_Prop_P12_LampShade"); me_sh.materials.append(mats["shade"]); me_sh.materials.append(mats["brass"]); bm = bmesh.new()
    ENV.add_lathe(bm, ((0.132, 0.240), (0.128, 0.305), (0.123, 0.370), (0.118, 0.435), (0.115, 0.500)), 64, lx, ly, lz, 0, cap_bot=False, cap_top=False)
    bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028)
    for prof in (((0.134, 0.238), (0.134, 0.244), (0.130, 0.244), (0.130, 0.238)), ((0.117, 0.496), (0.117, 0.502), (0.113, 0.502), (0.113, 0.496))): ENV.add_lathe(bm, prof, 64, lx, ly, lz, 1, cap_bot=False, cap_top=False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); uv_s = bm.loops.layers.uv.verify()
    for f in bm.faces: f.smooth = True; [setattr(lp[uv_s], "uv", ((math.atan2(lp.vert.co.y - ly, lp.vert.co.x - lx) / (2.0 * math.pi) + 0.5) * 3.0, (lp.vert.co.z - (lz + 0.240)) / 0.260)) for lp in f.loops]
    bm.to_mesh(me_sh); bm.free(); o_sh = bpy.data.objects.new("Prop_P12_LampShade", me_sh); o_sh.parent = parent; col.objects.link(o_sh); objs.append(o_sh)
    b6b0, tf = (getattr(C, "BEATS", {}) if C is not None else {}).get("6B_CLOCK_555", (1213, 1284))[0], (int(getattr(C, "TOTAL_FRAMES", 1440)) if C is not None else 1440)
    objs.extend((_build_settled_feather("Prop_P12_SettledFeather_01", (-0.845, 1.315, 0.5812), 0.040, 0.018, 38.0, mats["feather"], col, parent, b6b0, tf), _build_settled_feather("Prop_P12_SettledFeather_02", (-1.055, 1.320, 0.5812), 0.033, 0.015, -42.0, mats["feather"], col, parent, b6b0, tf))); return objs
def _add_hex_seg(bm: Any, cx: float, cz: float, length: float, thick: float, horiz: bool, y_tilt: Matrix, mat_idx: int) -> None:
    hl, ht, pt = 0.5 * length, 0.5 * thick, 0.48 * thick
    pts2 = ((-hl, 0.0), (-hl + pt, -ht), (hl - pt, -ht), (hl, 0.0), (hl - pt, ht), (-hl + pt, ht))
    if not horiz: pts2 = [(q, p) for p, q in pts2]
    vb, vf = [bm.verts.new(y_tilt @ Vector((cx + px, 0.0, cz + pz))) for px, pz in pts2], [bm.verts.new(y_tilt @ Vector((cx + px, -0.0018, cz + pz))) for px, pz in pts2]
    for fvs in (list(reversed(vb)), vf): bm.faces.new(fvs).material_index = mat_idx
    for i in range(6): bm.faces.new((vb[i], vb[(i + 1) % 6], vf[(i + 1) % 6], vf[i])).material_index = mat_idx
def _build_alarm_clock_555(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> list[bpy.types.Object]:
    """Crisp un-mirrored 5:55 red 3D LED clock (stray pm_dot dropped) + subtle animated warm red LED bounce on nightstand."""
    cpos = tuple(getattr(C, "CLOCK_POS", (-0.92, 1.40, 0.58))) if C is not None else (-0.92, 1.40, 0.58)
    root = bpy.data.objects.new("Prop_P12_AlarmClockRoot", None); root.location, root.rotation_euler, root.parent = Vector(cpos), (0.0, 0.0, math.atan2(0.45, 0.89)), parent; col.objects.link(root)
    me_b = bpy.data.meshes.new("Mesh_Prop_P12_ClockBody"); me_b.materials.append(mats["clock_body"]); me_b.materials.append(mats["clock_trim"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.043)) @ Matrix.Diagonal((0.158, 0.066, 0.080, 1.0)))
    for v in bm.verts:
        if v.co.y < 0.0 and v.co.z > 0.02: v.co.y += 0.0138
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0044, segments=3, affect="EDGES", clamp_overlap=True); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = (abs(f.normal.x) < 0.92 and abs(f.normal.y) < 0.92 and abs(f.normal.z) < 0.92)
    bm.to_mesh(me_b); bm.free(); o_body = bpy.data.objects.new("Prop_P12_ClockBody", me_b); o_body.parent = root; col.objects.link(o_body)
    objs = [root, o_body] + [ENV.box_mesh(f"Prop_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats["clock_trim"]], col, root, bevel=bv) for tg, x0, x1, y0, y1, z0, z1, bv in (
        ("ClockSnooze", -0.029, 0.029, -0.008, 0.015, 0.081, 0.087, 0.0015), ("ClockBtnL", -0.054, -0.039, -0.004, 0.010, 0.081, 0.0855, 0.001),
        ("ClockBtnR1", 0.039, 0.050, -0.004, 0.010, 0.081, 0.0855, 0.001), ("ClockBtnR2", 0.056, 0.066, -0.004, 0.010, 0.081, 0.0855, 0.001))]
    tilt_m = Matrix.Translation((0.0, -0.0272, 0.044)) @ Matrix.Rotation(math.radians(-9.8), 4, "X")
    me_led = bpy.data.meshes.new("Mesh_Prop_P12_Clock555LEDs"); [me_led.materials.append(mats[k]) for k in ("clock_face", "led_on", "led_off")]; bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=tilt_m @ Matrix.Translation((0.0, 0.0012, 0.0)) @ Matrix.Diagonal((0.146, 0.002, 0.064, 1.0)))
    for f in bm.faces: f.material_index = 0
    sw, sh, st = 0.0215, 0.0205, 0.0042
    sdef = {"a": (0.0, sh, sw, True), "g": (0.0, 0.0, sw, True), "d": (0.0, -sh, sw, True), "f": (-0.5 * sw, 0.5 * sh, sh - 0.001, False), "b": (0.5 * sw, 0.5 * sh, sh - 0.001, False), "e": (-0.5 * sw, -0.5 * sh, sh - 0.001, False), "c": (0.5 * sw, -0.5 * sh, sh - 0.001, False)}
    for dx in (-0.042, 0.010, 0.046):
        for sk, (ox, oz, sl, hz) in sdef.items(): _add_hex_seg(bm, dx + ox, oz, sl, st, hz, tilt_m, 1 if sk in _SEG_ON_5 else 2)
    for dot_x, dot_z, rad in ((-0.016, 0.0085, 0.0026), (-0.016, -0.0085, 0.0026)):
        dv = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad, radius2=rad * 0.85, depth=0.0020, matrix=tilt_m @ Matrix.Translation((dot_x, -0.0010, dot_z)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))["verts"])
        for f in bm.faces:
            if any(v in dv for v in f.verts): f.material_index = 1; f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_led); bm.free(); o_led = bpy.data.objects.new("Prop_P12_Clock555LEDs", me_led); o_led.parent = root; col.objects.link(o_led); objs.append(o_led)
    me_ac = bpy.data.meshes.new("Mesh_Prop_P12_ClockAcrylic"); me_ac.materials.append(mats["acrylic"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=tilt_m @ Matrix.Translation((0.0, -0.0034, 0.0)) @ Matrix.Diagonal((0.148, 0.0018, 0.066, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0006, segments=2, affect="EDGES", clamp_overlap=True); bm.normal_update(); bm.to_mesh(me_ac); bm.free(); o_ac = bpy.data.objects.new("Prop_P12_ClockAcrylic", me_ac); o_ac.parent = root; col.objects.link(o_ac); objs.append(o_ac)
    ld = bpy.data.lights.new("L_P12_ClockRedBounce", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", 0.11, 0.042, (1.00, 0.06, 0.02), 0.18
    if hasattr(ld, "spread"): ld.spread = math.radians(105.0)
    o_rb = bpy.data.objects.new("L_P12_ClockRedBounce", ld); o_rb.parent = root; o_rb.location = Vector((0.0, -0.046, 0.040))
    o_rb.rotation_euler = Vector((0.0, -0.11, -0.05)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); o_rb.visible_camera, o_rb.visible_glossy, o_rb.visible_diffuse = False, True, True; col.objects.link(o_rb)
    b6b0, b6b1 = (getattr(C, "BEATS", {}) if C is not None else {}).get("6B_CLOCK_555", (1213, 1284)); tf = int(getattr(C, "TOTAL_FRAMES", 1440)) if C is not None else 1440
    for fr, en in ((1, 0.18), (max(1, b6b0 - 1), 0.18), (b6b0, 0.55), (b6b1, 0.55), (min(tf, b6b1 + 1), 0.18), (tf, 0.18)): ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT"); objs.append(o_rb); return objs
def _build_spare_pillow(name: str, loc: tuple[float, float, float], yaw_deg: float, mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts: px, py, pz = v.co.x, v.co.y, v.co.z; sq = 1.0 + 0.24 * (1.0 - pz * pz); v.co = Vector((px * 0.145 * sq, py * 0.195 * sq, pz * (0.042 + 0.028 * max(0.0, 1.0 - 0.65 * (px * px + py * py))) + 0.004 * math.sin(px * 7.0) * math.cos(py * 5.0)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); [setattr(f, "smooth", True) for f in bm.faces]
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.location, obj.rotation_euler, obj.parent = Vector(loc), (0.0, 0.0, math.radians(yaw_deg)), parent; col.objects.link(obj); return obj
def _build_sleep_pillow(mat: bpy.types.Material, pip_mat: bpy.types.Material, col: Any, parent: Any, C: Any) -> bpy.types.Object:
    """Plush 0.62x0.42x0.172m down hotel pillow: soft rounded edges, top sag, deep 3.4cm head cavity & radial creases."""
    nx, nz, hx, hz, thk, rp = 60, 42, 0.308, 0.208, 0.172, 0.0040
    me = bpy.data.meshes.new("Mesh_Prop_P12_SleepPillow"); me.materials.append(mat); me.materials.append(pip_mat); bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    def _pt(u: float, v: float, side: float) -> Vector:
        au, av, em = abs(u), abs(v), max(abs(u), abs(v)); sp = (au ** 3.6 + av ** 3.6) ** (1.0 / 3.6); rc = 1.0 - 0.56 * (1.0 - (em / sp if sp > 1e-6 else 1.0)); ear = 1.0 + 0.036 * _smoothstep(0.64, 1.0, au * av)
        z_sag = -0.017 * math.exp(-(((u - 0.06) / 0.48) ** 2.0)) * _smoothstep(0.28, 1.0, v) + 0.005 * math.sin(2.5 * math.pi * u + 0.3) * av
        x, z = hx * u * rc * ear * (1.0 + 0.030 * max(0.0, -v) * (1.0 - 0.28 * av)), hz * v * rc * ear + z_sag
        dome = (max(0.0, 1.0 - min(1.0, au) ** 2.2) * max(0.0, 1.0 - min(1.0, av) ** 2.2)) ** 0.54
        tuck = -0.0050 * _smoothstep(0.84, 0.985, em) * (1.0 - _smoothstep(0.985, 1.0, em)) - 0.0065 * _smoothstep(0.55, 0.92, au * av) * (1.0 - _smoothstep(0.96, 1.0, em))
        y = side * max(0.0, 0.5 * thk * dome + tuck + (0.0052 * math.sin(2.6 * math.pi * u + 0.4) * math.cos(2.1 * math.pi * v - 0.3) + 0.0036 * math.sin(4.4 * math.pi * u - 1.5 * math.pi * v)) * dome)
        if side < 0.0 and dome > 1e-4:
            dx, dz = x - 0.018, z - 0.068; rd, rm, ang = math.hypot(dx / 0.135, dz / 0.118), math.hypot(dx, dz), math.atan2(dz, dx)
            dent = 0.044 * math.exp(-(rd ** 2.05)) - 0.024 * math.exp(-(((rd - 1.46) / 0.54) ** 2.0)) * (1.0 - _smoothstep(0.84, 1.0, em))
            r_cr = (0.50 * math.cos(5.0 * ang + 0.5) + 0.34 * math.sin(8.0 * ang - 0.7) + 0.24 * math.cos(13.0 * ang + 1.1)) * _smoothstep(0.050, 0.108, rm) * (1.0 - _smoothstep(0.255, 0.365, rm))
            l_cr = (0.0068 * math.sin(6.5 * ang + 7.5 * rm + 0.4) + 0.0044 * math.cos(11.0 * ang - 1.1) + 0.0042 * math.sin(x * 22.0 + z * 18.0) * math.cos(x * 13.0 - z * 21.0)) * (1.0 - _smoothstep(-0.02, 0.10, x)) * _smoothstep(0.055, 0.145, rm) * (1.0 - _smoothstep(0.84, 0.98, em))
            y = min(-0.002, y + (dent - 0.0105 * r_cr - l_cr) * (0.28 + 0.72 * dome))
        return Vector((x, y, z))
    us, vs = [-1.0 + 2.0 * i / nx for i in range(nx + 1)], [-1.0 + 2.0 * j / nz for j in range(nz + 1)]
    fg = [[bm.verts.new(_pt(us[i], vs[j], -1.0)) for i in range(nx + 1)] for j in range(nz + 1)]; bg = [[fg[j][i] if (i in (0, nx) or j in (0, nz)) else bm.verts.new(_pt(us[i], vs[j], 1.0)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        v0, v1 = 0.5 * (vs[j] + 1.0), 0.5 * (vs[j + 1] + 1.0)
        for i in range(nx):
            u0, u1 = 0.5 * (us[i] + 1.0), 0.5 * (us[i + 1] + 1.0); uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            ff, fb = bm.faces.new((fg[j][i], fg[j][i + 1], fg[j + 1][i + 1], fg[j + 1][i])), bm.faces.new((bg[j][i], bg[j + 1][i], bg[j + 1][i + 1], bg[j][i + 1]))
            ff.smooth = fb.smooth = True; [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(ff.loops, uvs)]; [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(fb.loops, (uvs[0], uvs[3], uvs[2], uvs[1]))]
    perim = [fg[0][i] for i in range(nx)] + [fg[j][nx] for j in range(nz)] + [fg[nz][i] for i in range(nx, 0, -1)] + [fg[j][0] for j in range(nz, 0, -1)]; np_v, y_ax = len(perim), Vector((0.0, 1.0, 0.0))
    rings = [[bm.verts.new(vp.co + (on if on.dot(Vector((vp.co.x, 0.0, vp.co.z))) >= 0.0 else -on) * (rp * math.cos(0.25 * math.pi * k)) + y_ax * (rp * math.sin(0.25 * math.pi * k))) for k in range(8)] for i, vp in enumerate(perim) for tv in ((perim[(i + 1) % np_v].co - perim[(i - 1) % np_v].co).normalized(),) for on in (Vector((tv.z, 0.0, -tv.x)).normalized(),)]
    for i in range(np_v):
        jn = (i + 1) % np_v
        for k in range(8): fp = bm.faces.new((rings[i][k], rings[jn][k], rings[jn][(k + 1) % 8], rings[i][(k + 1) % 8])); fp.smooth, fp.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Prop_P12_SleepPillow", me); obj.location, obj.rotation_euler, obj.parent = Vector((0.0, 1.490, 1.198)), (math.radians(-14.0), 0.0, 0.0), parent; col.objects.link(obj)
    ss = obj.modifiers.new("SleepPillowSmooth", "SUBSURF"); ss.levels, ss.render_levels = 1, 2; drop_f, tf = int(getattr(C, "STACK_DROP_FRAME", 1260)) if C else 1260, int(getattr(C, "TOTAL_FRAMES", 1440)) if C else 1440
    SA.keyframe_visibility(obj, [(1, 78), (drop_f, tf)], total_frames=tf); return obj
def _build_pillow_closet(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    x0, x1, y0, y1, z1 = 1.18, 1.86, 1.82, 2.36, 1.85; xc, hw = 0.5 * (x0 + x1), 0.5 * (x1 - x0)
    c_specs = (("ClosetPlinth", x0, x1, y0 + 0.015, y1, 0.00, 0.09, "walnut", 0.002, True), ("ClosetCrown", x0 - 0.018, x1 + 0.018, y0 - 0.018, y1 + 0.010, z1 - 0.05, z1, "walnut", 0.0035, True), ("ClosetSideL", x0, x0 + 0.026, y0, y1, 0.09, z1 - 0.05, "walnut", 0.002, True), ("ClosetSideR", x1 - 0.026, x1, y0, y1, 0.09, z1 - 0.05, "walnut", 0.002, True), ("ClosetBack", x0, x1, y1 - 0.022, y1, 0.09, z1 - 0.05, "walnut", 0.0, True), ("ClosetDoorL", x0 + 0.012, xc - 0.003, y0 - 0.022, y0, 0.095, z1 - 0.055, "walnut", 0.0025, True), ("ClosetPullL", xc - 0.032, xc - 0.020, y0 - 0.044, y0 - 0.020, 0.88, 1.04, "brass", 0.002, False))
    objs = [ENV.box_mesh(f"Prop_P12_{tg}", a0, a1, b0, b1, c0, c1, [mats[mk]], col, parent, bevel=bv, plank_uv=pu) for tg, a0, a1, b0, b1, c0, c1, mk, bv, pu in c_specs]
    for si, sz in enumerate((0.46, 0.90, 1.34)):
        objs.append(ENV.box_mesh(f"Prop_P12_ClosetShelf_{si}", x0 + 0.024, x1 - 0.024, y0 + 0.015, y1 - 0.020, sz - 0.022, sz, [mats["walnut"]], col, parent, bevel=0.0015, plank_uv=True))
        objs.extend(_build_spare_pillow(f"Prop_P12_SparePillow_S{si}_{pi}", (px, 0.5 * (y0 + y1), sz + dz), yaw, mats["pillow_spare"], col, parent) for pi, (px, dz, yaw) in enumerate(((xc + 0.10, 0.064, -7.0), (xc + 0.08, 0.175, 5.0))))
    piv = bpy.data.objects.new("Prop_P12_ClosetDoorRHinge", None); piv.location, piv.rotation_euler, piv.parent = Vector((x1 - 0.012, y0, 0.0)), (0.0, 0.0, math.radians(44.0)), parent; col.objects.link(piv)
    objs.extend((ENV.box_mesh("Prop_P12_ClosetDoorR", -(hw - 0.015), 0.0, -0.022, 0.0, 0.095, z1 - 0.055, [mats["walnut"]], col, piv, bevel=0.0025, plank_uv=True), ENV.box_mesh("Prop_P12_ClosetPullR", -(hw - 0.034), -(hw - 0.022), -0.044, -0.020, 0.88, 1.04, [mats["brass"]], col, piv, bevel=0.002))); return objs
def build_bedroom_props(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble Queen Bed, Plush Navy Duvet, Rectangular Indented Sleep Pillow, Linen Lamp, 5:55 Clock, Feathers & Closet."""
    root = bpy.data.objects.new("Prop_P12_BedroomPropsRoot", None); root.empty_display_type, root.empty_display_size, root.hide_render, root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(root); mats = _build_prop_materials(root, C)
    return {"props_root": root, "materials": mats, "bed": _build_queen_bed(mats, col, root), "duvet": _build_animated_duvet(mats, col, root, C), "sleep_pillow": _build_sleep_pillow(mats["pillow_sleep"], mats["pillow_piping"], col, root, C), "nightstand_and_lamp": _build_nightstand_and_lamp(mats, col, root, C), "alarm_clock": _build_alarm_clock_555(mats, col, root, C), "pillow_closet": _build_pillow_closet(mats, col, root)}
