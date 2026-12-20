"""collide_mat_cutaway.py — Beat 2 Cutaway Dissolve, Surging Pressure Contours & Cold-Weld Seam Vanish Shaders (<= 340 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import collide_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _mr(nt: Any, val_sock: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    if smooth:
        n.interpolation_type = "SMOOTHSTEP"
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = f0, f1
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = t0, t1
    nt.links.new(val_sock, n.inputs["Value"])
    return n.outputs["Result"]


def _mth(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _shadow_bypass(nt: Any, out: Any, surface_sock: Any) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mx


def _kf_val(val_node: Any, mat: Any, samples: list[tuple[int, float]]) -> None:
    sock = val_node.outputs[0]
    for f, v in samples:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _kf_socket(sock: Any, mat: Any, samples: list[tuple[int, float]]) -> None:
    for f, v in samples:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    node_name = getattr(getattr(sock, "node", None), "name", "")
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if node_name and f'"{node_name}"' in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def _build_cutaway_dissolve_mat(base_mat: Any, name: str, crush_root: Any, shear_glow: bool = False) -> Any:
    """Clone shell material with local Y < 0 front-half dissolve & razor-jagged f=385 molten-amber shear crack."""
    mat = base_mat.copy()
    mat.name = name
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    surf_sock = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    vec = _obj_coord(nt, crush_root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    # P0 #3: razor-jagged, domain-warped high-contrast glowing crack (|X| < 0.0012m, molten-amber, Str 10.5) at f=385!
    if shear_glow:
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            ns_w = nt.nodes.new("ShaderNodeTexNoise")
            ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value = 185.0, 8.0
            ns_w.inputs["Distortion"].default_value = 1.4
            nt.links.new(vec, ns_w.inputs["Vector"])
            xw = _mth(nt, "ADD", sep.outputs["X"], _mth(nt, "MULTIPLY", _mth(nt, "SUBTRACT", ns_w.outputs["Fac"], 0.5), 0.0011))
            sb = _mr(nt, _mth(nt, "ABSOLUTE", xw), 0.00008, 0.0012, 1.0, 0.0)

            ns_g = nt.nodes.new("ShaderNodeTexNoise")
            ns_g.inputs["Scale"].default_value, ns_g.inputs["Detail"].default_value = 145.0, 8.0
            ns_g.inputs["Distortion"].default_value = 1.2
            nt.links.new(vec, ns_g.inputs["Vector"])
            hot_spots = _mr(nt, ns_g.outputs["Fac"], 0.45, 0.78, 0.0, 1.0)

            v_sh = nt.nodes.new("ShaderNodeValue")
            v_sh.name = "MidCrushShearGlow"
            em_str = _mth(nt, "MULTIPLY", _mth(nt, "MULTIPLY", sb, hot_spots), v_sh.outputs[0])
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.20, 0.002, 1.0)
            nt.links.new(em_str, bsdf.inputs["Emission Strength"])
            _kf_val(v_sh, mat, [(1, 0.0), (222, 0.0), (260, 6.2), (385, 10.5), (470, 4.8), (555, 0.0), (C.TOTAL_FRAMES, 0.0)])

    front_mask = _mr(nt, sep.outputs["Y"], -0.0004, 0.0001, 1.0, 0.0)
    v_open = nt.nodes.new("ShaderNodeValue")
    v_open.name = "CutawayOpen"
    fac = _mth(nt, "MULTIPLY", front_mask, v_open.outputs[0], clamp=True)

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"])

    _kf_val(v_open, mat, [
        (1, 0.0), (C.EV["cutaway_open_start"], 0.0), (C.EV["cutaway_open_end"], 1.0),
        (C.EV["cutaway_close_start"], 1.0), (C.EV["cutaway_close_end"], 0.0), (C.TOTAL_FRAMES, 0.0),
    ])
    return mat


def _build_cutaway_pressure_and_weld_mats(crush_root: Any) -> dict[str, Any]:
    """Beat 2 CNC half-section: dark metallic gunmetal + directional CNC grain + fiery escalating waves + f=834 gold lattice."""
    mat = bpy.data.materials.new("Mat_BC_Cutaway_Lead_Pressure")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.88
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42

    vec = _obj_coord(nt, crush_root, (1.0, 1.0, 1.0))
    vec_grain = _obj_coord(nt, crush_root, (14.0, 12.0, 210.0))  # Directional CNC milling / sheared micro-grain
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    abs_x = _mth(nt, "ABSOLUTE", sep.outputs["X"])

    vor_m = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_m.inputs["Scale"].default_value = 240.0
    nt.links.new(vec, vor_m.inputs["Vector"])
    vor_edge = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature, vor_edge.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 440.0
    nt.links.new(vec, vor_edge.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 84.0, 8.0
    nt.links.new(vec, ns.inputs["Vector"])
    ns_grain = nt.nodes.new("ShaderNodeTexNoise")
    ns_grain.inputs["Scale"].default_value, ns_grain.inputs["Detail"].default_value = 18.0, 6.0
    ns_grain.inputs["Distortion"].default_value = 0.45
    nt.links.new(vec_grain, ns_grain.inputs["Vector"])

    # Physical pitch-black interface seam at |X| < 1.2mm vanishing cleanly at weld_lock (f=834)
    seam_band = _mr(nt, abs_x, 0.00050, 0.00120, 1.0, 0.0)
    v_vanish = nt.nodes.new("ShaderNodeValue")
    v_vanish.name = "SeamVanish"
    seam_vis = _mth(nt, "MULTIPLY", seam_band, _mth(nt, "SUBTRACT", 1.0, v_vanish.outputs[0], clamp=True), clamp=True)

    # Dark metallic gunmetal cutaway base (0.025..0.055) + metallic roughness 0.30..0.42
    col_base = nt.nodes.new("ShaderNodeMix")
    col_base.data_type = "RGBA"
    col_base.inputs[6].default_value = (0.025, 0.026, 0.029, 1.0)
    col_base.inputs[7].default_value = (0.055, 0.057, 0.061, 1.0)
    nt.links.new(ns.outputs["Fac"], col_base.inputs[0])

    col_seam = nt.nodes.new("ShaderNodeMix")
    col_seam.data_type = "RGBA"
    col_seam.inputs[7].default_value = (0.002, 0.002, 0.003, 1.0)
    nt.links.new(seam_vis, col_seam.inputs[0])
    nt.links.new(col_base.outputs[2], col_seam.inputs[6])
    nt.links.new(col_seam.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(_mr(nt, ns_grain.outputs["Fac"], 0.25, 0.78, 0.41, 0.30, smooth=False), bsdf.inputs["Roughness"])

    # Bowed compressive shock waves + turbulent stress-field breakup (fiery molten orange, ZERO pastel peach!)
    z_sq = _mth(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])
    x_bow = nt.nodes.new("ShaderNodeMath")
    x_bow.operation, x_bow.inputs[1].default_value = "MULTIPLY_ADD", 11.8
    nt.links.new(z_sq, x_bow.inputs[0])
    nt.links.new(abs_x, x_bow.inputs[2])
    sym_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(x_bow.outputs["Value"], sym_vec.inputs["X"])
    nt.links.new(sep.outputs["Y"], sym_vec.inputs["Y"])
    nt.links.new(sep.outputs["Z"], sym_vec.inputs["Z"])

    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.name = "PressureWaveTex"
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 105.0, 1.85
    wv.inputs["Detail"].default_value = 4.0
    nt.links.new(sym_vec.outputs["Vector"], wv.inputs["Vector"])

    # Thin razor-crisp wave crests broken up by turbulent stress-field noise
    wv_crisp = _mr(nt, wv.outputs["Fac"], 0.78, 0.97, 0.0, 1.0)
    turb_brk = _mr(nt, ns.outputs["Fac"], 0.28, 0.72, 0.32, 1.0)
    prox = _mr(nt, abs_x, 0.0008, 0.0125, 1.0, 0.28)
    seam_gate = _mth(nt, "MAXIMUM", _mr(nt, abs_x, 0.0010, 0.0016, 0.0, 1.0), v_vanish.outputs[0], clamp=True)

    v_pres, v_weld = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_pres.name, v_weld.name = "PressureContour", "WeldFlash"
    m_pres = _mth(nt, "MULTIPLY", _mth(nt, "MULTIPLY", _mth(nt, "MULTIPLY", wv_crisp, turb_brk), _mth(nt, "MULTIPLY", prox, seam_gate)), v_pres.outputs[0])

    # Explosive molten-gold Voronoi lattice web (|X| < 3.2mm, ragged noise breakup, Strength 18.0) over dark gunmetal at f=834!
    ns_rag = nt.nodes.new("ShaderNodeTexNoise")
    ns_rag.inputs["Scale"].default_value, ns_rag.inputs["Detail"].default_value = 110.0, 7.0
    ns_rag.inputs["Distortion"].default_value = 1.5
    nt.links.new(vec, ns_rag.inputs["Vector"])
    abs_x_rag = _mth(nt, "ADD", abs_x, _mth(nt, "MULTIPLY", _mth(nt, "SUBTRACT", ns_rag.outputs["Fac"], 0.5), 0.0018))
    weld_zone = _mr(nt, abs_x_rag, 0.0002, 0.0032, 1.0, 0.0)
    rag_mask = _mr(nt, ns_rag.outputs["Fac"], 0.30, 0.72, 0.25, 1.0)
    grain_web = _mr(nt, vor_edge.outputs["Distance"], 0.0, 0.090, 1.0, 0.0)
    m_weld = _mth(nt, "MULTIPLY", _mth(nt, "MULTIPLY", _mth(nt, "MULTIPLY", weld_zone, rag_mask), grain_web), v_weld.outputs[0])

    em_tot = _mth(nt, "ADD", m_pres, m_weld)
    em_mix = _mth(nt, "MULTIPLY", weld_zone, v_weld.outputs[0], clamp=True)

    em_col = nt.nodes.new("ShaderNodeMix")
    em_col.data_type = "RGBA"
    em_col.inputs[6].default_value = (1.0, 0.14, 0.001, 1.0)  # Deep fiery molten-orange pressure waves
    em_col.inputs[7].default_value = (1.0, 0.45, 0.015, 1.0)  # Explosive molten-gold crystal lattice web
    nt.links.new(em_mix, em_col.inputs[0])
    nt.links.new(em_col.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(em_tot, bsdf.inputs["Emission Strength"])

    # Physical recessed seam groove + directional CNC milling/sheared-metal micro-grain bump
    grain_h = nt.nodes.new("ShaderNodeMath")
    grain_h.operation, grain_h.inputs[1].default_value = "MULTIPLY_ADD", 0.58
    nt.links.new(ns_grain.outputs["Fac"], grain_h.inputs[0])
    nt.links.new(vor_m.outputs["Distance"], grain_h.inputs[2])
    bmp_h = _mth(nt, "SUBTRACT", grain_h.outputs["Value"], seam_vis)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.00042
    nt.links.new(bmp_h, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Nonstop escalation f=645 -> f=790, strict 0.0 by f=830..834, explosive 18.0 gold lattice at f=834!
    _kf_val(v_pres, mat, [(f, 10.8 * C.pressure_contour_factor(f)) for f in (1, 586, 620, 645, 696, 755, 790, 816, 824, 830, 834, C.TOTAL_FRAMES)])
    _kf_val(v_vanish, mat, [(f, C.seam_vanish_factor(f)) for f in (1, 824, 826, 830, 834, 836, C.TOTAL_FRAMES)])
    _kf_val(v_weld, mat, [(f, 18.0 * C.weld_flash_factor(f)) for f in (1, 828, 831, 834, 842, 868, C.TOTAL_FRAMES)])
    _kf_socket(wv.inputs["Scale"], mat, [(580, 86.0), (645, 92.0), (795, 162.0), (835, 168.0)])
    _kf_socket(wv.inputs["Phase Offset"], mat, [(580, 0.0), (645, 5.0), (795, 24.0), (860, 32.0)])

    m_cb = bpy.data.materials.new("Mat_BC_Cutaway_Copper_Bevel")
    m_cb.use_nodes = True
    b_cb = m_cb.node_tree.nodes.get("Principled BSDF")
    b_cb.inputs["Base Color"].default_value = (0.90, 0.46, 0.21, 1.0)
    b_cb.inputs["Metallic"].default_value, b_cb.inputs["Roughness"].default_value = 0.96, 0.22

    # Crisp molten-gold crystalline lattice ribbon strictly along X=0 at f=834 (ZERO washout haze!)
    m_wf = bpy.data.materials.new("Mat_BC_Weld_Seam_Flash")
    m_wf.use_nodes = True
    ntw = m_wf.node_tree
    ntw.nodes.clear()
    outw = ntw.nodes.new("ShaderNodeOutputMaterial")
    v_fl = ntw.nodes.new("ShaderNodeValue")
    v_fl.name = "SeamFlashOp"
    vw = ntw.nodes.new("ShaderNodeTexVoronoi")
    vw.feature, vw.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 420.0
    ntw.links.new(_obj_coord(ntw, crush_root, (1.0, 1.0, 1.0)), vw.inputs["Vector"])
    ml_f = _mth(ntw, "MULTIPLY", _mr(ntw, vw.outputs["Distance"], 0.0, 0.075, 1.0, 0.0), v_fl.outputs[0], clamp=True)
    emw = ntw.nodes.new("ShaderNodeEmission")
    emw.inputs["Color"].default_value, emw.inputs["Strength"].default_value = (1.0, 0.45, 0.015, 1.0), 14.0
    trw, mxw = ntw.nodes.new("ShaderNodeBsdfTransparent"), ntw.nodes.new("ShaderNodeMixShader")
    ntw.links.new(ml_f, mxw.inputs["Fac"])
    ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1])
    ntw.links.new(emw.outputs["Emission"], mxw.inputs[2])
    _shadow_bypass(ntw, outw, mxw.outputs["Shader"])
    _kf_val(v_fl, m_wf, [(f, 0.34 * C.weld_flash_factor(f)) for f in (1, 828, 831, 834, 842, 868, C.TOTAL_FRAMES)])

    return {"cutaway_lead": mat, "cutaway_copper": m_cb, "weld_seam_flash": m_wf}


def build_cutaway_materials(copper_fmj: Any, lead_core: Any, lead_base: Any, crush_root: Any) -> dict[str, Any]:
    mats = {
        "crush_copper": _build_cutaway_dissolve_mat(copper_fmj, "Mat_BC_Crush_Copper_Cut", crush_root),
        "crush_lead": _build_cutaway_dissolve_mat(lead_core, "Mat_BC_Crush_Lead_Cut", crush_root, shear_glow=True),
        "crush_lead_base": _build_cutaway_dissolve_mat(lead_base, "Mat_BC_Crush_Lead_Base_Cut", crush_root),
    }
    mats.update(_build_cutaway_pressure_and_weld_mats(crush_root))
    return mats
