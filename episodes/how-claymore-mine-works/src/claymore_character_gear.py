"""claymore_character_gear.py — Tactical .mhclo Uniform, Micro-Ribbed Gloves, Forward Helmet & Skin (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import cc0_assets as cc0
import studio_rig_ik as RIK

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
MHCLO_DIR = ASSETS_DIR / "mhclo"
_DARK_SHEEN = (0.04, 0.05, 0.04, 1.0)


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def _load_img(nt: Any, path: Path, vec: Any, nc: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if nc else "sRGB"; tex.image = img
    nt.links.new(vec, tex.inputs["Vector"]); return tex

def _fetch_fabric_pbr() -> dict[str, Path]:
    for src, aid in (("ambientcg", "Fabric031"), ("polyhaven", "rough_linen"), ("polyhaven", "denim_fabric_06")):
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}

def _fetch_leather_pbr() -> dict[str, Path]:
    for src, aid in (("ambientcg", "Leather027"), ("ambientcg", "Leather034"), ("ambientcg", "Fabric031")):
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}

def make_fabric_mat(name: str, base_rgb: tuple[float, float, float, float], dark_rgb: tuple[float, float, float, float], rough: float, sheen_w: float = 0.40) -> Any:
    """Real 2K OD green ripstop BDU PBR (`Fabric031` desaturated + crisp ripstop weave grid, Rough 0.80-0.90, Sheen 0.40)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    mp.inputs["Scale"].default_value = (13.5, 13.5, 13.5); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    cm, mr, mx_c, ao, mx_ao = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix"))
    cm.inputs["Scale"].default_value, cm.inputs["Detail"].default_value, cm.inputs["Roughness"].default_value = 7.5, 7.0, 0.68
    mr.interpolation_type, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "SMOOTHSTEP", 0.25, 0.75
    mx_c.data_type, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", dark_rgb, base_rgb
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.095
    mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", 0.74
    nt.links.new(tc.outputs["Object"], cm.inputs["Vector"]); nt.links.new(cm.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], mx_c.inputs[0])
    maps, base_in, norm_in = _fetch_fabric_pbr(), mx_c.outputs[2], None
    if "albedo" in maps:
        ta = _load_img(nt, maps["albedo"], mp.outputs["Vector"], False); ta.projection, ta.projection_blend = "BOX", 0.25
        hsv, bc_c, mx_p = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeBrightContrast"), nt.nodes.new("ShaderNodeMix")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.0, 1.55
        bc_c.inputs["Contrast"].default_value = 0.34
        mx_p.data_type, mx_p.blend_type, mx_p.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc_c.inputs["Color"])
        nt.links.new(bc_c.outputs["Color"], mx_p.inputs[6]); nt.links.new(mx_c.outputs[2], mx_p.inputs[7]); base_in = mx_p.outputs[2]
    nt.links.new(base_in, mx_ao.inputs[6]); nt.links.new(ao.outputs["Color"], mx_ao.inputs[7]); nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    if "roughness" in maps:
        tr = _load_img(nt, maps["roughness"], mp.outputs["Vector"], True); tr.projection, tr.projection_blend = "BOX", 0.25
        rmr = nt.nodes.new("ShaderNodeMapRange"); rmr.clamp = True
        rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value = 0.12, 0.88
        rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = max(0.80, rough - 0.08), min(0.91, rough + 0.04)
        nt.links.new(tr.outputs["Color"], rmr.inputs["Value"]); nt.links.new(rmr.outputs["Result"], bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = max(0.82, rough)
    if "normal" in maps:
        tn = _load_img(nt, maps["normal"], mp.outputs["Vector"], True); tn.projection, tn.projection_blend = "BOX", 0.25
        sep, bp0 = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeBump")
        bp0.inputs["Strength"].default_value, bp0.inputs["Distance"].default_value = 0.85, 0.0014
        nt.links.new(tn.outputs["Color"], sep.inputs["Color"]); nt.links.new(sep.outputs["Red"], bp0.inputs["Height"]); norm_in = bp0.outputs["Normal"]
    wx, wy, mx_w, bp = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 88.0
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Z", 88.0
    mx_w.data_type, mx_w.inputs[0].default_value = "FLOAT", 0.50
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.36, 0.00055
    nt.links.new(tc.outputs["Object"], wx.inputs["Vector"]); nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])
    nt.links.new(wx.outputs["Fac"], mx_w.inputs[2]); nt.links.new(wy.outputs["Fac"], mx_w.inputs[3]); nt.links.new(mx_w.outputs[0], bp.inputs["Height"])
    if norm_in is not None: nt.links.new(norm_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.10), ("Specular Tint", (0.12, 0.14, 0.10, 1.0)), ("Sheen Weight", sheen_w), ("Sheen Roughness", 0.80), ("Sheen Tint", (0.10, 0.12, 0.08, 1.0)), ("Coat Weight", 0.0)))
    return mat

def make_helmet_kevlar_mat(name: str = "Mat_Soldier_KevlarHelmet") -> Any:
    """Authentic matte military OD/ranger-green Kevlar MICH helmet (desaturated 2K + Voronoi stipple, Rough 0.65-0.78)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp, geom = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeNewGeometry"))
    mp.inputs["Scale"].default_value = (9.5, 9.5, 9.5); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_gr, n_sc, n_sm, v_st, mr_p, mr_m, mul_e = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath"))
    for nd, sc, dt, rg in ((n_gr, 480.0, 8.0, 0.76), (n_sc, 24.0, 6.0, 0.68), (n_sm, 120.0, 6.0, 0.66)):
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg
    v_st.feature, v_st.inputs["Scale"].default_value = "SMOOTH_F1", 920.0
    mr_p.interpolation_type, mr_p.clamp, mr_p.inputs["From Min"].default_value, mr_p.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.535, 0.595
    mr_m.interpolation_type, mr_m.clamp, mr_m.inputs["From Min"].default_value, mr_m.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.44, 0.78
    mul_e.operation, mul_e.use_clamp = "MULTIPLY", True
    mx_b, mx_e, mx_r, mx_h, bp = (nt.nodes.new(t) for t in ("ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump"))
    mx_b.data_type, mx_b.inputs[6].default_value, mx_b.inputs[7].default_value = "RGBA", (0.024, 0.035, 0.016, 1.0), (0.042, 0.056, 0.027, 1.0)
    mx_e.data_type, mx_e.inputs[7].default_value = "RGBA", (0.058, 0.064, 0.046, 1.0)
    mx_r.clamp, mx_r.inputs["From Min"].default_value, mx_r.inputs["From Max"].default_value, mx_r.inputs["To Min"].default_value, mx_r.inputs["To Max"].default_value = True, 0.22, 0.80, 0.65, 0.78
    mx_h.data_type, mx_h.inputs[0].default_value = "FLOAT", 0.52
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.62, 0.00078
    maps, col_in, norm_in = {}, mx_b.outputs[2], None
    for aid in ("Plastic017A", "Fabric031"):
        try: maps = cc0.fetch_ambientcg_pbr(aid, res="2K-JPG"); break
        except Exception: continue  # noqa: BLE001
    if "albedo" in maps:
        ta = _load_img(nt, maps["albedo"], mp.outputs["Vector"], False); ta.projection, ta.projection_blend = "BOX", 0.25
        hsv, mx_p = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.0, 1.65
        mx_p.data_type, mx_p.blend_type, mx_p.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], mx_p.inputs[6]); nt.links.new(mx_b.outputs[2], mx_p.inputs[7]); col_in = mx_p.outputs[2]
    if "normal" in maps:
        tn = _load_img(nt, maps["normal"], mp.outputs["Vector"], True); tn.projection, tn.projection_blend = "BOX", 0.25
        sep, bp0 = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeBump"); bp0.inputs["Strength"].default_value, bp0.inputs["Distance"].default_value = 0.54, 0.00075
        nt.links.new(tn.outputs["Color"], sep.inputs["Color"]); nt.links.new(sep.outputs["Red"], bp0.inputs["Height"]); norm_in = bp0.outputs["Normal"]
    for a, b in ((tc.outputs["Object"], n_gr.inputs["Vector"]), (tc.outputs["Object"], n_sc.inputs["Vector"]), (tc.outputs["Object"], n_sm.inputs["Vector"]), (tc.outputs["Object"], v_st.inputs["Vector"]), (n_sc.outputs["Fac"], mx_b.inputs[0]), (geom.outputs["Pointiness"], mr_p.inputs["Value"]), (n_sm.outputs["Fac"], mr_m.inputs["Value"]), (mr_p.outputs["Result"], mul_e.inputs[0]), (mr_m.outputs["Result"], mul_e.inputs[1]), (mul_e.outputs["Value"], mx_e.inputs[0]), (col_in, mx_e.inputs[6]), (mx_e.outputs[2], bsdf.inputs["Base Color"]), (n_sc.outputs["Fac"], mx_r.inputs["Value"]), (mx_r.outputs["Result"], bsdf.inputs["Roughness"]), (n_gr.outputs["Fac"], mx_h.inputs[2]), (v_st.outputs["Distance"], mx_h.inputs[3]), (mx_h.outputs[0], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    if norm_in is not None: nt.links.new(norm_in, bp.inputs["Normal"])
    _set_bsdf(bsdf, (("Metallic", 0.02), ("Specular IOR Level", 0.16), ("Specular Tint", (0.12, 0.14, 0.10, 1.0)), ("Sheen Weight", 0.03), ("Sheen Tint", _DARK_SHEEN), ("Coat Weight", 0.0)))
    return mat

def make_ballistic_glove_mats() -> tuple[Any, Any]:
    """Unified matte dark charcoal ballistic leather/neoprene glove PBR (ZERO jagged grey knuckle patch!)."""
    mat = bpy.data.materials.new("Mat_Soldier_BallisticGlove_Palm"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    mp.inputs["Scale"].default_value = (14.0, 14.0, 14.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns, ao, mx_c, mx_ao = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMix"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 6.0
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.025
    mx_c.data_type, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", (0.008, 0.009, 0.010, 1.0), (0.017, 0.018, 0.020, 1.0)
    mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", 0.72
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mx_c.inputs[0])
    maps, base_in, norm_in = _fetch_leather_pbr(), mx_c.outputs[2], None
    if "albedo" in maps:
        ta = _load_img(nt, maps["albedo"], mp.outputs["Vector"], False); ta.projection, ta.projection_blend = "BOX", 0.25
        hsv, mx_p = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.05, 1.10
        mx_p.data_type, mx_p.blend_type, mx_p.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], mx_p.inputs[6]); nt.links.new(mx_c.outputs[2], mx_p.inputs[7]); base_in = mx_p.outputs[2]
    nt.links.new(base_in, mx_ao.inputs[6]); nt.links.new(ao.outputs["Color"], mx_ao.inputs[7]); nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    if "roughness" in maps:
        tr = _load_img(nt, maps["roughness"], mp.outputs["Vector"], True); tr.projection, tr.projection_blend = "BOX", 0.25
        rmr = nt.nodes.new("ShaderNodeMapRange"); rmr.clamp = True; rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.15, 0.85, 0.48, 0.64
        nt.links.new(tr.outputs["Color"], rmr.inputs["Value"]); nt.links.new(rmr.outputs["Result"], bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.56
    if "normal" in maps:
        tn = _load_img(nt, maps["normal"], mp.outputs["Vector"], True); tn.projection, tn.projection_blend = "BOX", 0.25
        sep, bp0 = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeBump"); bp0.inputs["Strength"].default_value, bp0.inputs["Distance"].default_value = 0.42, 0.00055
        nt.links.new(tn.outputs["Color"], sep.inputs["Color"]); nt.links.new(sep.outputs["Red"], bp0.inputs["Height"]); norm_in = bp0.outputs["Normal"]
    fn, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    fn.inputs["Scale"].default_value, fn.inputs["Detail"].default_value = 380.0, 6.0; bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.22, 0.00035
    nt.links.new(tc.outputs["Object"], fn.inputs["Vector"]); nt.links.new(fn.outputs["Fac"], bp.inputs["Height"])
    if norm_in is not None: nt.links.new(norm_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.20), ("Specular Tint", (0.12, 0.13, 0.14, 1.0)), ("Sheen Weight", 0.10), ("Sheen Tint", _DARK_SHEEN), ("Coat Weight", 0.0)))
    return mat, mat

def make_leather_mat(name: str, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float], rough: float, vor_sc: float = 420.0, ribbed: bool = False) -> Any:
    """Matte tactical leather or ribbed nylon webbing shader (`ribbed=True` adds crisp woven strap bump)."""
    _ = vor_sc
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    n1, n2, mx, mx_h, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 420.0, 6.0; n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 140.0, 6.0
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", col_a, col_b
    mx_h.data_type, mx_h.inputs[0].default_value = "FLOAT", 0.55 if ribbed else 0.45
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = (0.48, 0.00055) if ribbed else (0.20, 0.00038)
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n2.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    if ribbed:
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "Y", 140.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], mx_h.inputs[2])
    else: nt.links.new(n1.outputs["Fac"], mx_h.inputs[2])
    nt.links.new(n2.outputs["Fac"], mx_h.inputs[3]); nt.links.new(mx_h.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_bsdf(bsdf, (("Roughness", rough), ("Metallic", 0.0), ("Specular IOR Level", 0.08 if ribbed else 0.18), ("Specular Tint", (0.12, 0.13, 0.11, 1.0)), ("Sheen Weight", 0.16 if ribbed else 0.10), ("Sheen Tint", _DARK_SHEEN), ("Coat Weight", 0.0)))
    return mat

def load_mhclo_garment(mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any, normal_inflate_m: float = 0.0) -> Any:
    """Pure-Python zero-addon `.mhclo` fitter with exact Rigify vertex-weight transfer."""
    obj_file, scales, mappings, in_v = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"): continue
        toks = s.split()
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4: scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): break
        elif len(toks) == 1: mappings.append((int(toks[0]),))
        elif len(toks) >= 9: mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), float(toks[3]), float(toks[4]), float(toks[5]), float(toks[6]), float(toks[7]), float(toks[8])))
    raw_verts, uvs, faces = [], [], []
    for raw in (mhclo_path.parent / obj_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s.startswith("v "): p = s.split(); raw_verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif s.startswith("vt "): p = s.split(); uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            face = [(int(t[0]) - 1, int(t[1]) - 1 if (len(t) > 1 and t[1]) else -1) for t in (tok.split("/") for tok in s.split()[1:])]
            if len(face) >= 3: faces.append(face)
    base_vs, n_base = body_obj.data.vertices, len(body_obj.data.vertices)
    _sc = lambda k, ax: (abs(base_vs[scales[k][1]].co[ax] - base_vs[scales[k][0]].co[ax]) / abs(scales[k][2])) if (k in scales and scales[k][0] < n_base and scales[k][1] < n_base and abs(scales[k][2]) > 1e-6) else 0.104
    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: fitted.append(base_vs[m[0]].co.copy())
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base: fitted.append(base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy)))
        else: fitted.append(Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy)))
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_l, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_l.data) and 0 <= ti < len(uvs): uv_l.data[li].uv = uvs[ti]
                li += 1
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    if normal_inflate_m != 0.0:
        for v in me.vertices: v.co = v.co + v.normal * normal_inflate_m
        me.update()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(); col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum, acc = sum(w for _, w in refs) or 1.0, {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "UnderGloves", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def cinch_and_retract_jacket_cuffs(jacket_obj: Any, arm: Any) -> None:
    """Retract right BDU cuff cleanly 46mm behind wrist (40mm left) overlapping glove gauntlet with ZERO wrist skin gap."""
    if jacket_obj is None or jacket_obj.type != "MESH": return
    me, vgs = jacket_obj.data, {vg.index: vg.name.lower() for vg in jacket_obj.vertex_groups}
    for side in ("r", "l"):
        fa = arm.data.bones.get(f"DEF-forearm.{side.upper()}.001") or arm.data.bones.get(f"forearm_fk.{side.upper()}")
        if fa is None or (fa.tail_local - fa.head_local).length < 1e-4: continue
        p0, ax = fa.head_local.copy(), (fa.tail_local - fa.head_local)
        blen, u_dir = ax.length, ax.normalized()
        cuff_max = blen - (0.046 if side == "r" else 0.040)
        fa_vg = jacket_obj.vertex_groups.get(f"DEF-forearm.{side.upper()}.001")
        hand_vgs = [vg for vg in jacket_obj.vertex_groups if (f"hand.{side}" in vg.name.lower() or "palm" in vg.name.lower())]
        arm_vs = [v for v in me.vertices if sum(g.weight for g in v.groups if (f"hand.{side}" in vgs.get(g.group, "") or f"forearm.{side}.001" in vgs.get(g.group, ""))) >= 0.12]
        max_proj = max(((v.co - p0).dot(u_dir) for v in arm_vs), default=blen)
        span_in, span_out = max(0.025, max_proj - blen * 0.18), max(0.020, cuff_max - blen * 0.18)
        for v in arm_vs:
            proj = (v.co - p0).dot(u_dir)
            if proj > blen * 0.18:
                t = min(1.0, (proj - blen * 0.18) / span_in)
                rad = v.co - (p0 + u_dir * proj)
                r_len = rad.length
                scale_r = (0.038 / r_len) if (0.001 < r_len < 0.038) else (min(1.0, 0.044 / r_len) if r_len > 0.044 else 1.0)
                v.co = p0 + u_dir * (blen * 0.18 + t * span_out) + rad * scale_r
            hw = sum(g.weight for g in v.groups if any(h.index == g.group for h in hand_vgs))
            if hw > 0.001 and fa_vg is not None:
                for hv in hand_vgs: hv.remove([v.index])
                fa_vg.add([v.index], hw, "ADD")
    me.update()


def build_fitted_tactical_gloves(body_obj: Any, arm: Any, col: Any, glove_mat: Any, knuckle_mat: Any = None) -> Any:
    """Seamless charcoal ballistic gloves tucked deep inside BDU cuff + full wrist-skin MASK before ARMATURE."""
    _ = knuckle_mat
    hand_toks = ("hand", "palm", "thumb", "finger", "f_index", "f_middle", "f_ring", "f_pinky", "wrist")
    vg_map = {vg.index: vg.name for vg in body_obj.vertex_groups}
    hand_g = {vg.index for vg in body_obj.vertex_groups if any(t in vg.name.lower() for t in hand_toks)}
    fa_info: dict[str, tuple[Vector, Vector, float, set[int]]] = {}
    for side in ("L", "R"):
        fa = arm.data.bones.get(f"DEF-forearm.{side}.001")
        if fa is not None and (fa.tail_local - fa.head_local).length > 1e-4:
            ax = fa.tail_local - fa.head_local
            fa_info[side] = (fa.head_local.copy(), ax.normalized(), ax.length, {vg.index for vg in body_obj.vertex_groups if f"forearm.{side.lower()}" in vg.name.lower()})
    me_src, hand_vs, mask_vs = body_obj.data, set(), set()
    for v in me_src.vertices:
        hw = sum(g.weight for g in v.groups if g.group in hand_g)
        if hw >= 0.01: hand_vs.add(v.index); mask_vs.add(v.index); continue
        for p0, u_dir, blen, gset in fa_info.values():
            if sum(g.weight for g in v.groups if g.group in gset) >= 0.12:
                pr = (v.co - p0).dot(u_dir)
                if pr >= blen - 0.082: hand_vs.add(v.index)
                if pr >= blen - 0.090: mask_vs.add(v.index)
                break
    # Expand wrist mask cleanly inside sleeve so ZERO orange skin sliver ever peeks at wrist cuff
    adj = set(mask_vs)
    for p in me_src.polygons:
        if any(vi in mask_vs for vi in p.vertices):
            adj.update(p.vertices)
    vg_mask = body_obj.vertex_groups.get("UnderGloves_Mask") or body_obj.vertex_groups.new(name="UnderGloves_Mask")
    vg_mask.add(sorted(adj), 1.0, "REPLACE")
    mod_m = body_obj.modifiers.get("UnderGloves_Mask") or body_obj.modifiers.new(name="UnderGloves_Mask", type="MASK")
    mod_m.vertex_group, mod_m.invert_vertex_group = vg_mask.name, True
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod_m), None)
    if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx:
        body_obj.modifiers.move(cur_idx, arm_idx)
    old_to_new, new_verts, new_faces = {}, [], []
    for p in me_src.polygons:
        if not all(vi in hand_vs for vi in p.vertices): continue
        f_idx = []
        for vi in p.vertices:
            if vi not in old_to_new:
                v = me_src.vertices[vi]; old_to_new[vi] = len(new_verts)
                new_verts.append(tuple(v.co + v.normal * 0.0026))
            f_idx.append(old_to_new[vi])
        new_faces.append(f_idx)
    me = bpy.data.meshes.new("Soldier_TacticalGloves_Mesh"); me.materials.append(glove_mat)
    me.from_pydata(new_verts, [], new_faces)
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        side = "L" if v.co.x > 0.0 else "R"
        if side not in fa_info: continue
        p0, u_dir, blen, _ = fa_info[side]; proj = (v.co - p0).dot(u_dir)
        if proj < blen - 0.024 and v.is_boundary:
            v.co = p0 + u_dir * (blen - 0.082) + (v.co - (p0 + u_dir * proj)) * 0.96
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Soldier_TacticalGloves", me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(obj); dst_vgs: dict[str, Any] = {}
    for old_vi, new_vi in old_to_new.items():
        for ge in me_src.vertices[old_vi].groups:
            gn = vg_map.get(ge.group)
            if gn and not gn.startswith(("UnderClothes", "UnderGloves", "Delete")) and ge.weight > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([new_vi], min(1.0, ge.weight), "REPLACE")
    sub = obj.modifiers.new("GloveSmooth", "SUBSURF"); sub.levels = sub.render_levels = 1
    obj.modifiers.new("Armature", "ARMATURE").object = arm; return obj


def grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
    import claymore_soldier_skin as SS
    return SS.grade_skin_eyes_and_shrink(meshes, body_obj)


def equip_tactical_helmet(arm: Any, col: Any, kevlar_mat: Any, hw_mat: Any, strap_mat: Any = None) -> list[Any]:
    import claymore_soldier_skin as SS
    return SS.equip_tactical_helmet(arm, col, kevlar_mat, hw_mat, strap_mat)
