"""katana_mat_vfx.py — V2 Local-Space Bullet Metallurgy (Copper FMJ, Dark Oxidized & Sheared Lead) & AgX VFX Shaders (<= 315 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import katana_contract as C  # noqa: E402


def _new_mat(name: str, principled: bool = True) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, None, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _obj_vec(nt: Any, root: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    if scale == (1.0, 1.0, 1.0):
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, True
    nt.links.new(fac, mx.inputs[0]) if hasattr(fac, "bl_idname") else setattr(mx.inputs[0], "default_value", float(fac))
    i_a, i_b, o_idx = (6, 7, 2) if dtype == "RGBA" else (2, 3, 0)
    for idx, val in ((i_a, a), (i_b, b)):
        nt.links.new(val, mx.inputs[idx]) if hasattr(val, "bl_idname") else setattr(mx.inputs[idx], "default_value", val)
    return mx.outputs[o_idx]


def _math(nt: Any, op: str, a: Any, b: Any | None = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    nt.links.new(a, n.inputs[0]) if hasattr(a, "bl_idname") else setattr(n.inputs[0], "default_value", float(a))
    if b is not None:
        nt.links.new(b, n.inputs[1]) if hasattr(b, "bl_idname") else setattr(n.inputs[1], "default_value", float(b))
    return n.outputs["Value"]


def _map_range(nt: Any, src: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(src, mr.inputs["Value"])
    return mr.outputs["Result"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 7.0, rough: float = 0.65, dist: float = 0.0) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    if "Distortion" in n.inputs:
        n.inputs["Distortion"].default_value = dist
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _add_bump(nt: Any, h: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, dist
    nt.links.new(h, bp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _keyframe_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    nd = mat.node_tree.nodes.get(node_name)
    if nd is not None:
        for fr, val in keys:
            nd.outputs[0].default_value = float(val)
            nd.outputs[0].keyframe_insert("default_value", frame=int(fr))


def _fetch_pbr(sources: tuple[tuple[str, str, str], ...]) -> dict[str, Path] | None:
    for kind, asset_id, res in sources:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if kind == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
            if maps:
                return maps
        except Exception:  # noqa: BLE001
            continue
    return None


def _build_copper_jacket() -> Any:
    """Gleaming rifled 9mm FMJ copper jacket (2K Metal048B PBR, stays crisp & un-washed during Beat 2 lead highlight)."""
    maps = _fetch_pbr((("acg", "Metal048B", "2K-JPG"), ("acg", "Metal032", "2K-JPG")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_Bullet_CopperFMJ", maps, scale=14.0, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=0.68, tint_rgba=(0.88, 0.44, 0.20, 1.0), coord_object=None,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_Bullet_CopperFMJ")
        bsdf.inputs["Base Color"].default_value = (0.86, 0.42, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    if not bsdf.inputs["Roughness"].is_linked:
        bsdf.inputs["Roughness"].default_value = 0.19
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.48
    rifle_n = _noise(nt, _obj_vec(nt, None, (12.0, 260.0, 260.0)), 1.6, detail=5.0, rough=0.60)
    _add_bump(nt, rifle_n, bsdf, 0.24, 0.00018)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _build_lead_materials() -> dict[str, Any]:
    """V5 Matte charcoal oxidized lead base + contour-weighted molten amber-gold / pewter sheared lead + silver flecks."""
    out: dict[str, Any] = {}
    # 1. Matte charcoal-lead rear base (V5 P1-1: Metallic=0.0, IOR=1.10, Spec=0.03, Rough=0.94..0.99, hi-freq Voronoi 680/1550 + Noise 950)
    m_ox, nt, bsdf, _ = _new_mat("Mat_Lead_BaseOxidized")
    vec = _obj_vec(nt, None)
    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.feature, vor1.inputs["Scale"].default_value = "F1", 680.0
    nt.links.new(vec, vor1.inputs["Vector"])
    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.feature, vor2.inputs["Scale"].default_value = "F1", 1550.0
    nt.links.new(vec, vor2.inputs["Vector"])
    n_ox = _noise(nt, vec, 950.0, detail=10.0, rough=0.85)
    pits = _math(nt, "ADD", _math(nt, "MULTIPLY", vor1.outputs["Distance"], 0.58), _math(nt, "MULTIPLY", vor2.outputs["Distance"], 0.42), True)
    ox_h = _math(nt, "ADD", _math(nt, "MULTIPLY", pits, 0.68), _math(nt, "MULTIPLY", n_ox, 0.32), True)
    nt.links.new(_mix(nt, "RGBA", ox_h, (0.0025, 0.003, 0.004, 1.0), (0.012, 0.014, 0.017, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.10
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.03
    nt.links.new(_map_range(nt, ox_h, 0.15, 0.85, 0.94, 0.99), bsdf.inputs["Roughness"])
    _add_bump(nt, ox_h, bsdf, 1.0, 0.0024)
    out["lead_base_oxidized"] = m_ox

    # 2. Freshly-sheared pewter-lead (f=725 locked 10/10) + V7 f=605 non-emissive pewter center + molten amber-orange perimeter contour glow
    m_cut, nt, bsdf, _ = _new_mat("Mat_Lead_FreshCut")
    vec_s = _obj_vec(nt, None, (4.5, 340.0, 340.0))
    n_sh = _noise(nt, vec_s, 2.8, detail=9.0, rough=0.66)
    n_mc = _noise(nt, _obj_vec(nt, None), 320.0, detail=7.0, rough=0.72)
    mix_sh = _math(nt, "ADD", _math(nt, "MULTIPLY", n_sh, 0.74), _math(nt, "MULTIPLY", n_mc, 0.26), True)
    v_ld = nt.nodes.new("ShaderNodeValue")
    v_ld.name = v_ld.label = "LeadRimStrength"
    v_ld.outputs[0].default_value = 0.0

    # Exact local-space inward distance from copper-jacket interface (outer ~14-18% perimeter band ONLY, center 82% == 0.0!)
    sep_c = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_vec(nt, None), sep_c.inputs["Vector"])
    u_og = _map_range(nt, sep_c.outputs["X"], -0.540 * C.BULLET_LEN, 0.0, 0.0, 1.0)
    r_out = _math(nt, "MULTIPLY", C.BULLET_RADIUS, _math(nt, "SQRT", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", u_og, u_og), True)))
    d_wall = _math(nt, "SUBTRACT", _math(nt, "SUBTRACT", r_out, 0.00112), _math(nt, "ABSOLUTE", sep_c.outputs["Z"]))
    d_end = _math(nt, "MINIMUM", _math(nt, "SUBTRACT", sep_c.outputs["X"], -C.BULLET_LEN), _math(nt, "SUBTRACT", -0.00286, sep_c.outputs["X"]))
    peri_rim = _map_range(nt, _math(nt, "MINIMUM", d_wall, d_end), 0.00035, 0.00175, 1.0, 0.0, "SMOOTHSTEP")
    v_ld_peri = _math(nt, "MULTIPLY", peri_rim, v_ld.outputs[0], True)

    lead_base = _mix(nt, "RGBA", mix_sh, (0.075, 0.088, 0.11, 1.0), (0.18, 0.20, 0.24, 1.0))
    lead_pewter = _mix(nt, "RGBA", mix_sh, (0.070, 0.074, 0.084, 1.0), (0.175, 0.182, 0.202, 1.0))
    lead_col_b2 = _mix(nt, "RGBA", v_ld.outputs[0], lead_base, lead_pewter)
    nt.links.new(_mix(nt, "RGBA", v_ld_peri, lead_col_b2, (0.045, 0.012, 0.002, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", v_ld.outputs[0], 0.92, 0.90), bsdf.inputs["Metallic"])
    r_base = _map_range(nt, mix_sh, 0.15, 0.85, 0.36, 0.52)
    r_hi = _map_range(nt, mix_sh, 0.15, 0.85, 0.28, 0.34)
    nt.links.new(_mix(nt, "FLOAT", v_ld.outputs[0], r_base, r_hi), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.72
    _add_bump(nt, mix_sh, bsdf, 0.95, 0.00050)

    rim_pat = _map_range(nt, mix_sh, 0.15, 0.85, 0.90, 1.00)
    em_gain = nt.nodes.new("ShaderNodeMath")
    em_gain.name = em_gain.label = "LeadPeakEmissionGain"
    em_gain.operation = "MULTIPLY"
    nt.links.new(rim_pat, em_gain.inputs[0])
    em_gain.inputs[1].default_value = 4.60
    core_em = _math(nt, "MULTIPLY", peri_rim, em_gain.outputs["Value"])
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.22, 0.004, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", core_em, v_ld.outputs[0]), bsdf.inputs["Emission Strength"])

    lead_kf = tuple((fr, C.lead_rim_intensity(fr)) for fr in (1, 548, 562, 585, 605, 635, 668, C.TOTAL_FRAMES))
    _keyframe_val(m_cut, "LeadRimStrength", lead_kf)
    out["lead_fresh_cut"] = m_cut

    # 3. Glinting metallic silver micro-spall flecks (0.64/0.68/0.74, Metallic=0.88, Roughness=0.28)
    m_fl, nt, bsdf, _ = _new_mat("Mat_Lead_SpallFleck")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.68, 0.74, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.28
    out["lead_spall_fleck"] = m_fl
    return out


def _build_spark_mat(name: str, s_lo: float, s_hi: float) -> Any:
    m_sp, nt, _, o_sp = _new_mat(name, principled=False)
    uv, sep = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    tail_a = _map_range(nt, sep.outputs["X"], 0.0, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    tip_a = _map_range(nt, sep.outputs["X"], 0.90, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    edge_y = _map_range(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 0.0, 0.5, 1.0, 0.0, "SMOOTHSTEP")
    alpha_sp = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", tail_a, tip_a, True), edge_y, True)
    em_sp, tr_sp, mx_sp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", sep.outputs["X"], 1.65, True), (1.00, 0.22, 0.002, 1.0), (1.00, 0.72, 0.16, 1.0)), em_sp.inputs["Color"])
    nt.links.new(_map_range(nt, sep.outputs["X"], 0.0, 1.0, s_lo, s_hi), em_sp.inputs["Strength"])
    nt.links.new(alpha_sp, mx_sp.inputs["Fac"])
    nt.links.new(tr_sp.outputs["BSDF"], mx_sp.inputs[1])
    nt.links.new(em_sp.outputs["Emission"], mx_sp.inputs[2])
    _shadow_bypass(nt, mx_sp.outputs["Shader"], o_sp)
    return m_sp


def _build_vfx_shaders(bullet_root: Any, vfx_root: Any) -> dict[str, Any]:
    """V5 molten sparks (standard + Wave C hot 6.5..15.0), tight 4.8-power micro edge glint & grazing Fresnel Mach shell."""
    out: dict[str, Any] = {
        "spark_molten": _build_spark_mat("Mat_Sparks_AmberGold", 4.5, 11.5),
        "spark_molten_hot": _build_spark_mat("Mat_Sparks_AmberGold_WaveC", 6.5, 15.0),
    }
    # 2. V5 P0-1 Razor-tight Normal/Incoming micro-glint (`abs(dot(N,I))^4.8`, deep molten amber->gold 4.5..7.5, capped 0.62/0.42!)
    m_gl, nt, _, o_gl = _new_mat("Mat_Edge_KissGlint", principled=False)
    vec_g = _obj_vec(nt, vfx_root)
    geom_g = nt.nodes.new("ShaderNodeNewGeometry")
    vdot_g = nt.nodes.new("ShaderNodeVectorMath")
    vdot_g.name = vdot_g.label = "GlintNormalIncomingDot"
    vdot_g.operation = "DOT_PRODUCT"
    nt.links.new(geom_g.outputs["Normal"], vdot_g.inputs[0])
    nt.links.new(geom_g.outputs["Incoming"], vdot_g.inputs[1])
    rad_pow = _math(nt, "POWER", _math(nt, "ABSOLUTE", vdot_g.outputs["Value"], clamp=True), 4.8, True)
    n_gl = _map_range(nt, _noise(nt, vec_g, 220.0, detail=5.0, rough=0.62, dist=0.40), 0.14, 0.80, 0.55, 1.0, "SMOOTHSTEP")
    v_gl = nt.nodes.new("ShaderNodeValue")
    v_gl.name = v_gl.label = "GlintAlpha"
    v_gl.outputs[0].default_value = 0.0
    a_gl = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad_pow, n_gl, True), v_gl.outputs[0], True)
    em_gl = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", rad_pow, (1.00, 0.24, 0.004, 1.0), (1.00, 0.62, 0.06, 1.0)), em_gl.inputs["Color"])
    nt.links.new(_map_range(nt, rad_pow, 0.0, 1.0, 4.5, 7.5), em_gl.inputs["Strength"])
    tr_gl, mx_gl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_gl, mx_gl.inputs["Fac"])
    nt.links.new(tr_gl.outputs["BSDF"], mx_gl.inputs[1])
    nt.links.new(em_gl.outputs["Emission"], mx_gl.inputs[2])
    _shadow_bypass(nt, mx_gl.outputs["Shader"], o_gl)
    _keyframe_val(
        m_gl, "GlintAlpha",
        ((1, 0.0), (470, 0.0), (476, 0.56), (488, 0.62), (508, 0.36), (536, 0.0), (796, 0.0), (802, 0.50), (835, 0.42), (865, 0.0)),
    )
    out["edge_kiss_flash"] = m_gl

    def _slate_glass(nt_s: Any, col_e: tuple[float, float, float, float], str_e: float, col_g: tuple[float, float, float, float], g_fac: float) -> Any:
        em, gl, mx = nt_s.nodes.new("ShaderNodeEmission"), nt_s.nodes.new("ShaderNodeBsdfGlass"), nt_s.nodes.new("ShaderNodeMixShader")
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = col_e, str_e
        gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = col_g, 0.06, 1.04
        mx.inputs["Fac"].default_value = g_fac
        nt_s.links.new(em.outputs["Emission"], mx.inputs[1])
        nt_s.links.new(gl.outputs["BSDF"], mx.inputs[2])
        return mx.outputs["Shader"]

    # 3. V7 P2 Grazing Mach wake: Shot 1A (f=1..84) cool steel-slate + IOR 1.04 glass rim (alpha 0.24..0.28); f>=85 unchanged V6!
    m_sl, nt, _, o_sl = _new_mat("Mat_Supersonic_MachWake", principled=False)
    sep_b = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_vec(nt, bullet_root), sep_b.inputs["Vector"])
    f_in = _map_range(nt, sep_b.outputs["X"], -0.016, -0.008, 1.0, 0.0, "SMOOTHSTEP")
    f_out = _map_range(nt, sep_b.outputs["X"], -0.102, -0.028, 0.0, 1.0, "SMOOTHSTEP")
    geom, vdot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    vdot.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], vdot.inputs[0])
    nt.links.new(geom.outputs["Incoming"], vdot.inputs[1])
    one_m = _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", vdot.outputs["Value"], clamp=True), True)
    v_1a = nt.nodes.new("ShaderNodeValue")
    v_1a.name = v_1a.label = "Shot1ASlateFac"
    v_1a.outputs[0].default_value = 1.0
    rad_feather = _math(nt, "POWER", one_m, _mix(nt, "FLOAT", v_1a.outputs[0], 4.5, 3.0), True)
    strk_n = _noise(nt, _obj_vec(nt, bullet_root, (3.6, 64.0, 64.0)), 2.4, detail=6.0, rough=0.58, dist=0.35)
    strk_lo = _mix(nt, "FLOAT", v_1a.outputs[0], _map_range(nt, strk_n, 0.34, 0.76, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, strk_n, 0.22, 0.78, 0.65, 1.0, "SMOOTHSTEP"))
    v_sl = nt.nodes.new("ShaderNodeValue")
    v_sl.name = v_sl.label = "WakeAlpha"
    v_sl.outputs[0].default_value = 0.26
    a_sl = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad_feather, _math(nt, "MULTIPLY", f_in, f_out, True), True), strk_lo, True), v_sl.outputs[0], True)
    em_v6 = nt.nodes.new("ShaderNodeEmission")
    em_v6.inputs["Color"].default_value, em_v6.inputs["Strength"].default_value = (0.85, 0.92, 1.00, 1.0), 2.20
    sh_1a = _slate_glass(nt, (0.28, 0.42, 0.58, 1.0), 0.45, (0.46, 0.62, 0.78, 1.0), 0.32)
    mx_sh, tr_sl, mx_sl = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(v_1a.outputs[0], mx_sh.inputs["Fac"])
    nt.links.new(em_v6.outputs["Emission"], mx_sh.inputs[1])
    nt.links.new(sh_1a, mx_sh.inputs[2])
    nt.links.new(a_sl, mx_sl.inputs["Fac"])
    nt.links.new(tr_sl.outputs["BSDF"], mx_sl.inputs[1])
    nt.links.new(mx_sh.outputs["Shader"], mx_sl.inputs[2])
    tr_bf, mx_bf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mx_bf.name = mx_bf.label = "WakeBackfacingBypass"
    nt.links.new(geom.outputs["Backfacing"], mx_bf.inputs["Fac"])
    nt.links.new(mx_sl.outputs["Shader"], mx_bf.inputs[1])
    nt.links.new(tr_bf.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, mx_bf.outputs["Shader"], o_sl)
    _keyframe_val(m_sl, "Shot1ASlateFac", ((1, 1.0), (84, 1.0), (85, 0.0), (472, 0.0)))
    _keyframe_val(m_sl, "WakeAlpha", ((1, 0.26), (84, 0.26), (85, 0.12), (464, 0.10), (472, 0.0)))
    out["supersonic_slipstream"] = m_sl

    # 4. V7 Shot 1A razor-thin supersonic airflow wake ribbons (tapered UV alpha 0.28..0.34, cool steel-slate + IOR 1.04 glass)
    m_ws, nt, _, o_ws = _new_mat("Mat_Supersonic_WakeStreaks", principled=False)
    uv_w, sep_w = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_w.outputs["UV"], sep_w.inputs["Vector"])
    h_f = _map_range(nt, sep_w.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    t_f = _map_range(nt, sep_w.outputs["X"], 0.36, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    e_v = _map_range(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep_w.outputs["Y"], 0.5)), 0.0, 0.5, 1.0, 0.0, "SMOOTHSTEP")
    a_ws = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", h_f, t_f, True), e_v, True), 0.32, True)
    sh_ws = _slate_glass(nt, (0.22, 0.36, 0.54, 1.0), 0.48, (0.44, 0.60, 0.78, 1.0), 0.28)
    tr_w, mx_wf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_ws, mx_wf.inputs["Fac"])
    nt.links.new(tr_w.outputs["BSDF"], mx_wf.inputs[1])
    nt.links.new(sh_ws, mx_wf.inputs[2])
    _shadow_bypass(nt, mx_wf.outputs["Shader"], o_ws)
    out["supersonic_wake_streaks"] = m_ws
    return out


def build_vfx_and_bullet_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all V2 local-space bullet metallurgy and AgX VFX shaders."""
    mats: dict[str, Any] = {"copper_jacket": _build_copper_jacket()}
    mats.update(_build_lead_materials())
    mats.update(_build_vfx_shaders(local_roots["bullet"], local_roots["vfx"]))
    return mats
