"""v21_tp_xray_lens.py — S3-11 V21 X-Ray Optical Lens: Seamless .50 AE JHP, Rolled 6-Petal Mushroom, Quilt->Crepe Roll & Navy Chamber (<= 350 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, v21_tp_contract as C, v21_xray_sheets as XS  # type: ignore[import-not-found]  # noqa: E402
BASIS_PETAL_HALF_DEG, bullet_tip_x_at, bullet_flare_at, _clamp, _lerp = 29.9, XS.bullet_tip_x_at, XS.bullet_flare_at, C.clamp, C.lerp

def _resolve_root(lr: Any) -> Any:
    if not isinstance(lr, dict): return lr
    return next((lr[k] for k in ("rolls", "stack", "stage", "hero", "env") if lr.get(k) is not None), next((v for v in lr.values() if v is not None), None))
def _pbr_file(folder: str, tokens: tuple[str, ...]) -> Path | None:
    d = _EP_PBR / folder
    return next((fp for fp in sorted(d.iterdir()) if fp.is_file() and fp.suffix.lower() in (".jpg", ".png") and any(t in fp.name.lower() for t in tokens)), None) if d.is_dir() else None
def _box_tex(nt: Any, vec: Any, fp: Path, nc: bool = False) -> Any:
    tx, img = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if nc else "sRGB"
    tx.image, tx.projection, tx.projection_blend = img, "BOX", 0.25
    nt.links.new(vec, tx.inputs["Vector"]); return tx.outputs["Color"]

def _build_outer_surface_and_bezel(col: Any, plane_root: Any, root_obj: Any, center: Vector) -> dict[str, Any]:
    """Deep navy vignette chamber + 3D cylindrical quilt->crepe TP roll + Ti bezel + spatial X-wipe Cyan->Gold lens ring."""
    # 1) Optical lens chamber backdrop: navy on 2-ply left (0666/0696 untouched) -> deep warm wood-pulp shadow on 1-ply right
    m_bg, nt_b, out_b = XS.new_mat("Mat_V21_XRay_Backdrop"); bsdf_b = nt_b.nodes.new("ShaderNodeBsdfPrincipled")
    bg_r, wipe_b = XS.mr(nt_b, XS.radial_dist(nt_b, root_obj, center, False), 0.0, XS.LENS_R_MID * 0.96, 0.0, 1.0), XS.x_wipe_mask(nt_b, plane_root, True)
    bg_navy = XS.mix_rgba(nt_b, bg_r, (0.012, 0.026, 0.046, 1.0), (0.003, 0.006, 0.012, 1.0))
    bg_pulp = XS.mix_rgba(nt_b, bg_r, (0.032, 0.022, 0.012, 1.0), (0.014, 0.009, 0.005, 1.0))
    bg_grad = XS.mix_rgba(nt_b, wipe_b, bg_navy, bg_pulp)
    nt_b.links.new(bg_grad, bsdf_b.inputs["Base Color"]); bsdf_b.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bsdf_b.inputs: bsdf_b.inputs["Specular IOR Level"].default_value = 0.03
    if "Emission Color" in bsdf_b.inputs:
        XS.links(nt_b, (bg_grad, bsdf_b.inputs["Emission Color"]), (XS.mix_float(nt_b, wipe_b, 0.34, 0.04), bsdf_b.inputs["Emission Strength"]))
    XS.shadow_bypass(nt_b, bsdf_b.outputs["BSDF"], out_b)

    # 2) Outer cylindrical TP roll surround: untouched 2-ply quilting -> crisp 1-ply crepe (wav=380, mp_1p=48) + deep 3D rolloff
    m_tp, nt, out = XS.new_mat("Mat_V21_XRay_QuiltedSurface"); n = nt.nodes.new
    bsdf, tc, sep_x, mp_o, mp_1p, mp_q, vor, ns, wav, ns_cr = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapping", "ShaderNodeMapping", "ShaderNodeMapping", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeTexNoise"))
    tc.object = plane_root
    p1_c = _pbr_file("Paper001_2K-JPG", ("_color",)) or _pbr_file("Paper003_2K-JPG", ("_color",))
    p1_d = _pbr_file("Paper001_2K-JPG", ("_disp", "_roughness")) or _pbr_file("Paper003_2K-JPG", ("_disp", "_roughness"))
    mp_o.inputs["Scale"].default_value, mp_1p.inputs["Scale"].default_value = (16.0, 16.0, 16.0), (48.0, 48.0, 48.0)
    mp_q.inputs["Rotation"].default_value, mp_q.inputs["Scale"].default_value = (0.0, 0.0, 0.785398), (1.0, 1.0, 1.0)
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "DISTANCE_TO_EDGE", 155.0, 0.018
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 160.0, 8.0
    wav.wave_type, wav.bands_direction = "BANDS", "X"
    wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value, wav.inputs["Detail"].default_value = 380.0, 3.8, 6.0
    ns_cr.inputs["Scale"].default_value, ns_cr.inputs["Detail"].default_value, ns_cr.inputs["Roughness"].default_value = 360.0, 8.0, 0.65
    XS.links(nt, (tc.outputs["Object"], mp_o.inputs["Vector"]), (tc.outputs["Object"], mp_1p.inputs["Vector"]), (tc.outputs["Object"], sep_x.inputs["Vector"]), (tc.outputs["UV"], mp_q.inputs["Vector"]), (mp_q.outputs["Vector"], vor.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (tc.outputs["UV"], wav.inputs["Vector"]), (tc.outputs["Object"], ns_cr.inputs["Vector"]))

    wipe_1p = XS.x_wipe_mask(nt, plane_root, True)
    r_dist = XS.radial_dist(nt, root_obj, center, True)
    pbr_2p = _box_tex(nt, mp_o.outputs["Vector"], p1_c, False) if p1_c else (0.94, 0.92, 0.88, 1.0)
    pbr_1p = _box_tex(nt, mp_1p.outputs["Vector"], p1_c, False) if p1_c else (0.94, 0.92, 0.88, 1.0)
    tp_2p_base = XS.mix_rgba(nt, 1.0, pbr_2p, (0.95, 0.93, 0.89, 1.0), "MULTIPLY") if p1_c else (0.95, 0.93, 0.89, 1.0)
    tp_2p_col = XS.mix_rgba(nt, XS.mr(nt, vor.outputs["Distance"], 0.0, 0.12, 0.34, 0.0), tp_2p_base, (0.76, 0.72, 0.65, 1.0))
    crepe_h = XS.mix_float(nt, 0.42, wav.outputs["Fac"], ns_cr.outputs["Fac"])
    tp_1p_base = XS.mix_rgba(nt, 1.0, pbr_1p, (0.87, 0.82, 0.73, 1.0), "MULTIPLY") if p1_c else (0.87, 0.82, 0.73, 1.0)
    tp_1p_col = XS.mix_rgba(nt, XS.mr(nt, crepe_h, 0.18, 0.82, 0.28, 0.0), tp_1p_base, (0.72, 0.66, 0.56, 1.0))
    # Cylindrical X-curvature rolloff: 2-ply untouched; 1-ply deepened (0.004..0.016 -> 0.0..0.68 into warm shaded paper)
    abs_x = XS.mnode(nt, "ABSOLUTE", sep_x.outputs["X"])
    tp_2p_cyl = XS.mix_rgba(nt, XS.mr(nt, abs_x, 0.006, 0.017, 0.0, 0.42), tp_2p_col, (0.28, 0.26, 0.24, 1.0))
    tp_1p_cyl = XS.mix_rgba(nt, XS.mr(nt, abs_x, 0.004, 0.016, 0.0, 0.68), tp_1p_col, (0.14, 0.13, 0.12, 1.0))
    tp_cyl = XS.mix_rgba(nt, wipe_1p, tp_2p_cyl, tp_1p_cyl)
    tp_col = XS.mix_rgba(nt, XS.mr(nt, r_dist, XS.LENS_R_MID + 0.0008, XS.LENS_R_MID + 0.0032, 0.38, 0.0), tp_cyl, (0.30, 0.28, 0.26, 1.0))
    nt.links.new(tp_col, bsdf.inputs["Base Color"])
    nt.links.new(XS.mix_float(nt, wipe_1p, 0.85, 0.92), bsdf.inputs["Roughness"])
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = 0.22
    if "Sheen Weight" in bsdf.inputs: nt.links.new(XS.mix_float(nt, wipe_1p, 0.54, 0.32), bsdf.inputs["Sheen Weight"])

    b1, b2, b3 = n("ShaderNodeBump"), n("ShaderNodeBump"), n("ShaderNodeBump")
    b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = 0.18, 0.00055
    b2.inputs["Distance"].default_value, b3.inputs["Distance"].default_value = 0.00045, 0.00045
    nt.links.new(XS.mnode(nt, "MULTIPLY", XS.mnode(nt, "SUBTRACT", 1.0, wipe_1p, clamp=True), 0.48), b2.inputs["Strength"])
    nt.links.new(XS.mnode(nt, "MULTIPLY", wipe_1p, 0.48), b3.inputs["Strength"])
    h_b1 = XS.mix_float(nt, wipe_1p, _box_tex(nt, mp_o.outputs["Vector"], p1_d, True), _box_tex(nt, mp_1p.outputs["Vector"], p1_d, True)) if p1_d else ns.outputs["Fac"]
    XS.links(nt, (h_b1, b1.inputs["Height"]),
             (XS.mr(nt, vor.outputs["Distance"], 0.0, 0.14, 0.0, 1.0), b2.inputs["Height"]), (crepe_h, b3.inputs["Height"]),
             (b1.outputs["Normal"], b2.inputs["Normal"]), (b2.outputs["Normal"], b3.inputs["Normal"]), (b3.outputs["Normal"], bsdf.inputs["Normal"]))

    v_in = n("ShaderNodeValue")
    a_mix = XS.mix_float(nt, XS.mr(nt, r_dist, XS.LENS_R_IN, XS.LENS_R_OUT, 0.0, 1.0), v_in.outputs[0], 1.0)
    rim_b = XS.mr(nt, XS.mnode(nt, "ABSOLUTE", XS.mnode(nt, "SUBTRACT", r_dist, XS.LENS_R_MID)), 0.0, 0.0012, 1.0, 0.0)
    rim_col, rim_str, lp_cam, tr, mx = XS.mix_rgba(nt, wipe_1p, XS.CYAN, XS.GOLD), n("ShaderNodeValue"), n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader")
    rim_cam = XS.mnode(nt, "MULTIPLY", rim_b, lp_cam.outputs["Is Camera Ray"], clamp=True)
    if "Emission Color" in bsdf.inputs:
        XS.links(nt, (XS.mix_rgba(nt, rim_cam, tp_col, rim_col), bsdf.inputs["Emission Color"]), (XS.mnode(nt, "MULTIPLY", rim_cam, rim_str.outputs[0]), bsdf.inputs["Emission Strength"]))
    XS.links(nt, (a_mix, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2]))
    XS.shadow_bypass(nt, mx.outputs["Shader"], out)
    XS.kf_sock(v_in.outputs[0], [(fr, 1.0 - C.xray_macro_weight(fr)) if 646 <= fr <= 875 else (fr, 0.0) for fr in XS.AP_FR])
    XS.kf_sock(rim_str.outputs[0], [(fr, 1.35 * C.xray_macro_weight(fr)) for fr in XS.AP_FR])
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")

    # Backdrop & cylindrical roll meshes
    bm_b = bmesh.new(); b_g = [[bm_b.verts.new((-0.020 + 0.040 * ix / 6.0, 0.0072, -0.020 + 0.040 * iz / 6.0)) for ix in range(7)] for iz in range(7)]
    for iz in range(6):
        for ix in range(6): bm_b.faces.new((b_g[iz][ix], b_g[iz][ix + 1], b_g[iz + 1][ix + 1], b_g[iz + 1][ix])).smooth = True
    bg_o = XS.finish_mesh("Hero_V21_XRay_BackBackdrop", bm_b, [m_bg], col, plane_root, recalc=False)
    SA.keyframe_visibility(bg_o, [XS.VIS_WIN], total_frames=XS.TF)

    bm_t, nu, nz, hh = bmesh.new(), 40, 24, 0.5 * XS.ROLL_H + 0.003; uv_t = bm_t.loops.layers.uv.verify()
    cg = [[bm_t.verts.new((XS.ROLL_RAD * math.sin(a), XS.FRONT_Y0 + (XS.ROLL_RAD - XS.ROLL_RAD * math.cos(a)), -hh + 2.0 * hh * iz / nz)) for ia in range(nu + 1) for a in (-0.92 + 1.84 * ia / nu,)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ia in range(nu):
            f = bm_t.faces.new((cg[iz][ia], cg[iz][ia + 1], cg[iz + 1][ia + 1], cg[iz + 1][ia])); f.smooth = True
            for lp, (da, dz) in zip(f.loops, ((ia, iz), (ia + 1, iz), (ia + 1, iz + 1), (ia, iz + 1))):
                lp[uv_t].uv = (XS.ROLL_RAD * (-0.92 + 1.84 * da / nu), -hh + 2.0 * hh * (dz / float(nz)))
    tp_o = XS.finish_mesh("Hero_V21_XRay_FrontSurface", bm_t, [m_tp], col, plane_root, recalc=False)
    SA.keyframe_visibility(tp_o, [XS.VIS_WIN], total_frames=XS.TF)

    # 3) Brushed titanium bezel + glowing Cyan->Gold inner lens ring
    m_ti, nt_t, out_t = XS.new_mat("Mat_V21_XRay_TiBezel")
    bt, tct, mpt, nst, bmt = (nt_t.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mpt.inputs["Scale"].default_value, nst.inputs["Scale"].default_value, nst.inputs["Detail"].default_value = (18.0, 2.0, 18.0), 190.0, 6.0
    bmt.inputs["Strength"].default_value, bmt.inputs["Distance"].default_value = 0.08, 0.00008
    XS.links(nt_t, (tct.outputs["Object"], mpt.inputs["Vector"]), (mpt.outputs["Vector"], nst.inputs["Vector"]), (nst.outputs["Fac"], bmt.inputs["Height"]), (bmt.outputs["Normal"], bt.inputs["Normal"]))
    nt_t.links.new(XS.mix_rgba(nt_t, nst.outputs["Fac"], (0.036, 0.042, 0.052, 1.0), (0.072, 0.082, 0.096, 1.0)), bt.inputs["Base Color"])
    bt.inputs["Metallic"].default_value, bt.inputs["Roughness"].default_value = 0.94, 0.24
    if "Anisotropic" in bt.inputs: bt.inputs["Anisotropic"].default_value = 0.62
    XS.shadow_bypass(nt_t, bt.outputs["BSDF"], out_t)

    m_rg, nt_r, out_r = XS.new_mat("Mat_V21_XRay_LensRing")
    tr_r, em_r, mx_r, lw_r, lw_a, vis_r = (nt_r.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeLayerWeight", "ShaderNodeLayerWeight", "ShaderNodeValue"))
    lw_r.inputs["Blend"].default_value, lw_a.inputs["Blend"].default_value, wipe_r = 0.34, 0.50, XS.x_wipe_mask(nt_r, plane_root, True)
    core_a = XS.mnode(nt_r, "SUBTRACT", 1.0, lw_a.outputs["Facing"], clamp=True)
    col_a = XS.mix_rgba(nt_r, core_a, (0.85, 0.16, 0.0005, 1.0), (1.0, 0.56, 0.008, 1.0))
    str_a = XS.mr(nt_r, core_a, 0.0, 1.0, 1.1, 5.8)
    XS.links(nt_r, (XS.mix_rgba(nt_r, wipe_r, XS.CYAN, col_a), em_r.inputs["Color"]), (XS.mnode(nt_r, "MULTIPLY", XS.mix_float(nt_r, wipe_r, 4.4, str_a), vis_r.outputs[0]), em_r.inputs["Strength"]))
    op_r = XS.mix_float(nt_r, wipe_r, XS.mr(nt_r, lw_r.outputs["Facing"], 0.0, 0.90, 0.96, 0.68), 1.0)
    XS.links(nt_r, (XS.mnode(nt_r, "MULTIPLY", op_r, vis_r.outputs[0], clamp=True), mx_r.inputs["Fac"]), (tr_r.outputs["BSDF"], mx_r.inputs[1]), (em_r.outputs["Emission"], mx_r.inputs[2]))
    XS.shadow_bypass(nt_r, mx_r.outputs["Shader"], out_r)
    XS.kf_sock(vis_r.outputs[0], [(fr, C.xray_macro_weight(fr)) for fr in XS.AP_FR])
    SA.set_fcurve_interp(nt_r, "BEZIER", handle_type="AUTO_CLAMPED")

    def _curved_ring(name: str, mat: Any, prof: tuple[tuple[float, float], ...], n_s: int = 96) -> bpy.types.Object:
        bm = bmesh.new()
        rgs = [[bm.verts.new((xx, XS.FRONT_Y0 + XS.cyl_dy(xx) + dy, (XS.LENS_R_MID + dr) * math.sin(a))) for dr, dy in prof for xx in ((XS.LENS_R_MID + dr) * math.cos(a),)] for i in range(n_s) for a in (2.0 * math.pi * i / n_s,)]
        for i in range(n_s):
            in_ = (i + 1) % n_s
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[in_][k], rgs[in_][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = XS.finish_mesh(name, bm, [mat], col, plane_root)
        for fr in (646, 654, 666, 672, 746, 866, 875): sc = XS.ap_scale(fr); o.scale = Vector((sc, 1.0, sc)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [XS.VIS_WIN], total_frames=XS.TF); return o

    bezel_o = _curved_ring("Hero_V21_XRay_LensBezel", m_ti, ((0.00032, -0.00060), (0.00072, -0.00105), (0.00185, -0.00105), (0.00235, -0.00050), (0.00235, 0.00260), (0.00032, 0.00260)))
    ring_o = _curved_ring("Hero_V21_XRay_LensRing", m_rg, ((-0.00032, -0.00020), (-0.00018, -0.00048), (0.00028, -0.00048), (0.00038, -0.00018), (0.00038, 0.00035), (-0.00032, 0.00035)))
    ring_o.visible_glossy = False; ring_o.visible_diffuse = False
    return {"backdrop": bg_o, "front_surface": tp_o, "lens_bezel": bezel_o, "lens_ring": ring_o}

def _build_macro_bullet50(col: Any, plane_root: Any, root_obj: Any, center: Vector) -> bpy.types.Object:
    """Seamless closed .50 AE JHP Basis (d_th_b=29.9deg) + organic swept 6-petal NoseFlare (n_st=14, 0.13R->0.045R, Rough=0.20)."""
    m_cu, nt, out = XS.new_mat("Mat_V21_MacroBullet50_Copper")
    bsdf, tc, ns, bmp, lw = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight"))
    tc.name, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = "Bul50TC", 165.0, 6.0, 0.28
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.00009
    XS.links(nt, (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]))
    nt.links.new(XS.mix_rgba(nt, ns.outputs["Fac"], (0.96, 0.54, 0.14, 1.0), (0.60, 0.27, 0.055, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.96, 0.20  # Satin copper kills greenish HDRI blotch
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.56
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.00, 0.64, 0.20, 1.0)
        nt.links.new(XS.mnode(nt, "MULTIPLY", XS.mnode(nt, "POWER", XS.mnode(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.8, clamp=True), 0.22), bsdf.inputs["Emission Strength"])
    r_b_in, r_b_out = XS.LENS_R_MID + 0.00065, XS.LENS_R_MID + 0.00085
    XS.wire_lens_aperture_clip(nt, bsdf.outputs["BSDF"], out, root_obj, center, r_in=r_b_in, r_out=r_b_out)

    m_gr, nt_g, out_g = XS.new_mat("Mat_V21_MacroBullet50_Groove"); bg = nt_g.nodes.new("ShaderNodeBsdfPrincipled")
    bg.inputs["Base Color"].default_value, bg.inputs["Metallic"].default_value, bg.inputs["Roughness"].default_value = (0.09, 0.05, 0.02, 1.0), 0.88, 0.38
    XS.wire_lens_aperture_clip(nt_g, bg.outputs["BSDF"], out_g, root_obj, center, r_in=r_b_in, r_out=r_b_out)

    m_ld, nt_l, out_l = XS.new_mat("Mat_V21_MacroBullet50_Lead")
    bl, tcl, nsl, bml = (nt_l.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    tcl.name = "Bul50LeadTC"; nsl.inputs["Scale"].default_value, nsl.inputs["Detail"].default_value = 220.0, 6.0
    bml.inputs["Strength"].default_value, bml.inputs["Distance"].default_value = 0.24, 0.00011
    XS.links(nt_l, (tcl.outputs["Object"], nsl.inputs["Vector"]), (nsl.outputs["Fac"], bml.inputs["Height"]), (bml.outputs["Normal"], bl.inputs["Normal"]))
    nt_l.links.new(XS.mix_rgba(nt_l, nsl.outputs["Fac"], (0.045, 0.054, 0.072, 1.0), (0.070, 0.082, 0.105, 1.0)), bl.inputs["Base Color"])
    bl.inputs["Metallic"].default_value, bl.inputs["Roughness"].default_value = 0.86, 0.42
    XS.wire_lens_aperture_clip(nt_l, bl.outputs["BSDF"], out_l, root_obj, center, r_in=r_b_in, r_out=r_b_out)

    R, L, n_seg, bm, mid_cos, flare_cos = XS.BUL_RAD, XS.BUL_LEN, 48, bmesh.new(), [], []
    def _av(cb: tuple[float, float, float], cf: tuple[float, float, float], cm: tuple[float, float, float] | None = None) -> Any:
        vb, vf = Vector(cb), Vector(cf); mid_cos.append(0.5 * (vb + vf) if cm is None else Vector(cm)); flare_cos.append(vf); return bm.verts.new(cb)

    # Shank expands cleanly to 1.015*R (Mid) -> 1.04*R (Full) matching sp_m[0]/sp_f[0] with zero step!
    shank = ((-L, R * 0.85, 0), (-L * 0.96, R * 0.985, 0), (-L * 0.80, R, 0), (-L * 0.76, R * 0.94, 1), (-L * 0.72, R * 0.94, 1),
             (-L * 0.69, R, 0), (-L * 0.61, R, 0), (-L * 0.58, R * 0.945, 1), (-L * 0.54, R * 0.945, 1), (-L * 0.51, R, 0), (-L * 0.40, R * 0.99, 0))
    s_r = [[_av((xv, rad * math.cos(a), rad * math.sin(a)), (-L * 0.74 + (xv + L) * 0.78, rad * rm_s * math.cos(a), rad * rm_s * math.sin(a)))
            for i in range(n_seg) for a in (2.0 * math.pi * i / n_seg,)] for xv, rad, _ in shank for rm_s in (1.0505 if xv > -L * 0.55 else 1.01,)]
    for k in range(len(s_r) - 1):
        for i in range(n_seg): f = bm.faces.new((s_r[k][i], s_r[k][(i + 1) % n_seg], s_r[k + 1][(i + 1) % n_seg], s_r[k + 1][i])); f.smooth, f.material_index = True, shank[k + 1][2]
    c_b = _av((-L, 0.0, 0.0), (-L * 0.74, 0.0, 0.0))
    for i in range(n_seg): bm.faces.new((c_b, s_r[0][(i + 1) % n_seg], s_r[0][i])).material_index = 2

    # Seamless closed Basis (0666/0696 untouched!) -> organic rolled copper petals (NoseFlareMid & NoseFlare, ZERO 90deg corners!)
    n_arc, d_th_b, d_th_md, d_th_f = 8, math.radians(BASIS_PETAL_HALF_DEG), math.radians(27.5), math.radians(26.0)
    ts, ws, sp_m, nm_m, sp_f, nm_f = XS.petal_spine_data()
    n_st = len(ts)
    for p in range(6):
        th_c, og, ig = p * (math.pi / 3.0), [], []
        for j, t in enumerate(ts):
            xb, rb_o, wj = _lerp(-L * 0.40, 0.0, t), R * (0.99 - 0.44 * (t ** 1.45)), ws[j]
            rb_i = max(0.0005, rb_o - wj)
            lobe_m = math.sqrt(max(0.07, 1.0 - (max(0.0, (t - 0.52) / 0.48) ** 2.3)))
            lobe_f = math.sqrt(max(0.06, 1.0 - (max(0.0, (t - 0.46) / 0.54) ** 2.2)))
            (xm, rm), (nxm, nrm), (xf, rf), (nxf, nrf), ro_r, ri_r = sp_m[j], nm_m[j], sp_f[j], nm_f[j], [], []
            for s in range(n_arc + 1):
                sv = (s / float(n_arc)) * 2.0 - 1.0; th_b = th_c + sv * d_th_b
                th_md, th_fl = th_c + sv * d_th_md * (1.0 - 0.08 * t) * lobe_m, th_c + sv * d_th_f * (1.0 - 0.10 * t) * lobe_f
                cb, sb, cmd, smd, cfl, sfl = math.cos(th_b), math.sin(th_b), math.cos(th_md), math.sin(th_md), math.cos(th_fl), math.sin(th_fl)
                rip = 0.00009 * math.sin(sv * math.pi * 2.0 + p * 1.7) * (t * t)
                pm, sm = -0.00042 * sv * sv * (t ** 1.7) + rip, -0.00018 * sv * sv * t
                pf, sf = -0.00058 * sv * sv * (t ** 1.6) + rip, -0.00024 * sv * sv * t
                xm_c, rm_c = xm + pm * nrm + sm * nxm, rm - pm * nxm + sm * nrm
                xf_c, rf_c = xf + pf * nrf + sf * nxf, rf - pf * nxf + sf * nrf
                rmo_m, rmi_m = max(0.0009, rm_c + 0.5 * wj * nrm), max(0.0006, rm_c - 0.5 * wj * nrm)
                xmo_m, xmi_m = xm_c + 0.5 * wj * nxm, xm_c - 0.5 * wj * nxm
                rmo_f, rmi_f = max(0.0009, rf_c + 0.5 * wj * nrf), max(0.0006, rf_c - 0.5 * wj * nrf)
                xmo_f, xmi_f = xf_c + 0.5 * wj * nxf, xf_c - 0.5 * wj * nxf
                ro_r.append(_av((xb, rb_o * cb, rb_o * sb), (xmo_f, rmo_f * cfl, rmo_f * sfl), (xmo_m, rmo_m * cmd, rmo_m * smd)))
                ri_r.append(_av((xb, rb_i * cb, rb_i * sb), (xmi_f, rmi_f * cfl, rmi_f * sfl), (xmi_m, rmi_m * cmd, rmi_m * smd)))
            og.append(ro_r); ig.append(ri_r)
        for j in range(n_st - 1):
            for s in range(n_arc): bm.faces.new((og[j][s], og[j][s + 1], og[j + 1][s + 1], og[j + 1][s])).smooth = bm.faces.new((ig[j][s + 1], ig[j][s], ig[j + 1][s], ig[j + 1][s + 1])).smooth = True
            bm.faces.new((ig[j][0], og[j][0], og[j + 1][0], ig[j + 1][0])).smooth = bm.faces.new((og[j][n_arc], ig[j][n_arc], ig[j + 1][n_arc], og[j + 1][n_arc])).smooth = False
        for s in range(n_arc): bm.faces.new((og[-1][s], og[-1][s + 1], ig[-1][s + 1], ig[-1][s])).smooth = bm.faces.new((ig[0][s], ig[0][s + 1], og[0][s + 1], og[0][s])).smooth = False

    # Recessed dark lead core tucked cleanly behind the petal fold across all flare values (0.0..0.84)
    lc_p = ((-L * 0.65, R * 0.70, -L * 0.52, R * 0.80), (-L * 0.38, R * 0.72, -L * 0.40, R * 0.96),
            (-L * 0.22, R * 0.56, -L * 0.36, R * 0.98), (-L * 0.14, R * 0.40, -L * 0.33, R * 0.80), (-L * 0.19, R * 0.16, -L * 0.325, R * 0.34))
    lc_r = [[_av((xb, rb * math.cos(a), rb * math.sin(a)), (xm, rm * (1.0 + 0.04 * math.cos(12.0 * a)) * math.cos(a), rm * (1.0 + 0.04 * math.cos(12.0 * a)) * math.sin(a))) for i in range(n_seg) for a in (2.0 * math.pi * i / n_seg,)] for xb, rb, xm, rm in lc_p]
    for k in range(len(lc_r) - 1):
        for i in range(n_seg): f = bm.faces.new((lc_r[k][i], lc_r[k][(i + 1) % n_seg], lc_r[k + 1][(i + 1) % n_seg], lc_r[k + 1][i])); f.smooth, f.material_index = True, 2
    c_lc = _av((-L * 0.21, 0.0, 0.0), (-L * 0.322, 0.0, 0.0))
    for i in range(n_seg): f = bm.faces.new((c_lc, lc_r[-1][i], lc_r[-1][(i + 1) % n_seg])); f.smooth, f.material_index = True, 2

    obj = XS.finish_mesh("Hero_V21_MacroBullet50", bm, [m_cu, m_gr, m_ld], col, plane_root, shadow=True)
    for mat_i, nm_tc in ((m_cu, "Bul50TC"), (m_ld, "Bul50LeadTC")):
        if (tc_n := mat_i.node_tree.nodes.get(nm_tc)) is not None: tc_n.object = obj
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_m = obj.shape_key_add(name="NoseFlareMid", from_mix=False)
    sk_f = obj.shape_key_add(name="NoseFlare", from_mix=False)
    for idx, (cm, cf) in enumerate(zip(mid_cos, flare_cos)): sk_m.data[idx].co, sk_f.data[idx].co = cm, cf
    bul_frs = sorted(set(list(range(646, 876, 3)) + [646, 666, 696, 730, 738, 748, 752, 765, 798, 812, 855, 875]))
    for fr in bul_frs:
        wm, wf = XS.flare_weights(bullet_flare_at(float(fr)))
        sk_m.value, sk_f.value = wm, wf; sk_m.keyframe_insert("value", frame=fr); sk_f.keyframe_insert("value", frame=fr)
        spin = 2.0 * math.pi * 3.2 * (1.0 - (1.0 - _clamp((fr - 646.0) / 229.0, 0.0, 1.0)) ** 1.85)
        obj.location, obj.rotation_euler = Vector((bullet_tip_x_at(float(fr)), XS.BUL_Y, 0.0)), Euler((spin, 0.0, 0.0), "XYZ")
        obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [XS.VIS_WIN], total_frames=XS.TF)
    return obj

def _build_scanline_wipe(col: Any, plane_root: Any, root_obj: Any, center: Vector) -> bpy.types.Object:
    """Sleek 0.22mm optical scanline at y=+0.0015 (behind bullet foreground, in front of sheets; f=718..748)."""
    mat, nt, out = XS.new_mat("Mat_V21_XRay_Scanline")
    tc, sep, em, tr, mx, vis = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    du = XS.mnode(nt, "ABSOLUTE", XS.mnode(nt, "SUBTRACT", sep.outputs["X"], 0.5))
    prof = XS.mnode(nt, "MAXIMUM", XS.mr(nt, du, 0.0, 0.22, 0.80, 0.0), XS.mr(nt, du, 0.0, 0.50, 0.34, 0.0), clamp=True)
    side_col = XS.mix_rgba(nt, XS.mr(nt, sep.outputs["X"], 0.30, 0.70, 0.0, 1.0), XS.CYAN, XS.GOLD)
    nt.links.new(XS.mix_rgba(nt, XS.mr(nt, du, 0.0, 0.14, 0.78, 0.0), side_col, (0.98, 0.98, 1.00, 1.0)), em.inputs["Color"])
    em.inputs["Strength"].default_value = 5.8
    XS.links(nt, (XS.mnode(nt, "MULTIPLY", prof, vis.outputs[0], clamp=True), mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]))
    XS.wire_lens_aperture_clip(nt, mx.outputs["Shader"], out, root_obj, center, shadow_free=True, r_in=XS.LENS_R_MID + 0.00025, r_out=XS.LENS_R_MID + 0.00045)
    XS.kf_sock(vis.outputs[0], ((1, 0.0), (716, 0.0), (719, 1.0), (746, 1.0), (749, 0.0), (XS.TF, 0.0)))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    bm, hw, hh = bmesh.new(), 0.00022, XS.LENS_R_MID + 0.0008; uv = bm.loops.layers.uv.verify()
    f = bm.faces.new((bm.verts.new((-hw, 0.0015, -hh)), bm.verts.new((hw, 0.0015, -hh)), bm.verts.new((hw, 0.0015, hh)), bm.verts.new((-hw, 0.0015, hh))))
    for lp, uvc in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv].uv = uvc
    scan_o = XS.finish_mesh("Hero_V21_XRay_Scanline", bm, [mat], col, plane_root, shadow=False, recalc=False)
    scan_o.visible_glossy = False; scan_o.visible_diffuse = False
    for fr, xv in XS.X_WIPE_KEYS: scan_o.location = Vector((float(xv), 0.0, 0.0)); scan_o.keyframe_insert("location", frame=int(fr))
    SA.set_fcurve_interp(scan_o, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(scan_o, [(717, 749)], total_frames=XS.TF); return scan_o

def _build_wake_shreds(col: Any, plane_root: Any, mats: list[Any]) -> bpy.types.Object:
    """22 irregular shadowed wood-pulp fringe tufts & cavity lint shreds behind bullet tail (ZERO sine-wave ribbons, f=746..875)."""
    n_tufts, n_seg = 22, 6
    wake_frs = tuple(sorted(set(list(range(746, 876, 8)) + [746, 756, 765, 812, 855, 875])))
    def _verts_at(fr: float) -> list[Vector]:
        xt, fl, out_v = bullet_tip_x_at(fr), bullet_flare_at(fr), []
        x_tail = xt - XS.BUL_LEN * (1.0 - 0.26 * fl)
        x_hi, x_lo = x_tail - 0.00028, max(-XS.LENS_R_MID + 0.0005, x_tail - 0.0092)
        vis_ok, z_cap, dr_f = (x_hi > x_lo + 0.0006), 0.94 * XS.BUL_RAD, (fr - 746.0) / 129.0
        for k in range(n_tufts):
            h = [XS._hash01(k + 47, t) for t in range(8)]; is_lip = (k < 14)
            yc = _lerp(0.0028, 0.0049, h[2])
            if is_lip:
                sgn = 1.0 if (k % 2 == 0) else -1.0
                z0 = sgn * _lerp(0.68, 0.92, h[1]) * XS.BUL_RAD
                tlen = min((x_hi - x_lo) * 0.45, _lerp(0.00055, 0.00145, h[3])) if vis_ok else 0.00035
                x0 = _lerp(x_lo + 0.0002, x_hi - 0.0003, ((k // 2) + 0.12 + 0.76 * h[0]) / 7.0) if vis_ok else (x_tail - 0.0012 - 0.00018 * k)
                ang = _lerp(0.32, 1.18, h[4]) + 0.08 * dr_f * (h[5] - 0.5)
                dx_t, dz_t, hw_m = tlen * math.cos(ang), -sgn * tlen * math.sin(ang), _lerp(0.00018, 0.00040, h[7])
            else:
                z0 = (h[1] * 2.0 - 1.0) * 0.52 * XS.BUL_RAD
                tlen = min((x_hi - x_lo) * 0.24, _lerp(0.00035, 0.00088, h[3])) if vis_ok else 0.00028
                x0 = _lerp(x_lo + 0.0004, x_hi - 0.0004, ((k - 14) + 0.15 + 0.70 * h[0]) / 8.0) if vis_ok else (x_tail - 0.0018 - 0.00015 * k)
                ang = (h[4] * 2.0 - 1.0) * 2.6 + 0.12 * dr_f * (h[5] - 0.5)
                dx_t, dz_t, hw_m = tlen * math.cos(ang), tlen * math.sin(ang), _lerp(0.00012, 0.00028, h[7])
            lm = max(1e-6, math.hypot(dx_t, dz_t)); px_n, pz_n = -dz_t / lm, dx_t / lm
            for i in range(n_seg + 1):
                s = i / float(n_seg); jag = (XS._hash01(k * 17 + i, 5) - 0.5) * 0.00018 * s
                env = ((max(0.0, 1.0 - s) ** 1.10) if is_lip else (max(0.04, 1.0 - abs(2.0 * s - 1.0)) ** 0.75)) * (0.45 + 0.85 * XS._hash01(k * 13 + i, 3))
                dy_j = (XS._hash01(k * 19 + i, 6) - 0.5) * 0.00022 * s
                for side in (-1.0, 1.0):
                    vx = x0 + dx_t * s + px_n * (jag + side * hw_m * env)
                    if vis_ok: vx = min(x_tail - 0.00018, max(x_lo, vx))
                    vy = _clamp(yc + dy_j + side * hw_m * env * 0.25, 0.00250, 0.00510)
                    vz = _clamp(z0 + dz_t * s + pz_n * (jag + side * hw_m * env), -z_cap, z_cap)
                    out_v.append(Vector((vx, vy, vz)))
        return out_v
    bm = bmesh.new(); bvs = [bm.verts.new(c) for c in _verts_at(float(wake_frs[0]))]; stride = (n_seg + 1) * 2
    for k in range(n_tufts):
        base = k * stride
        for i in range(n_seg):
            r0, r1 = base + i * 2, base + (i + 1) * 2
            f = bm.faces.new((bvs[r0], bvs[r1], bvs[r1 + 1], bvs[r0 + 1])); f.smooth, f.material_index = True, 0
    o = XS.finish_mesh("Hero_V21_MacroWakeShreds", bm, mats, col, plane_root, shadow=False, recalc=False)
    o.shape_key_add(name="Basis", from_mix=False)
    for ki, fr in enumerate(wake_frs[1:]):
        sk = o.shape_key_add(name=f"SK_{fr}", from_mix=False)
        for idx, c in enumerate(_verts_at(float(fr))): sk.data[idx].co = c
        for mi, fm in enumerate(wake_frs): sk.value = 1.0 if (mi == ki + 1) else 0.0; sk.keyframe_insert("value", frame=fm)
    SA.set_fcurve_interp(o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(o, [(746, 875)], total_frames=XS.TF); return o

def build_v21_xray_lens(scene: Any, col: Any, local_root: Any) -> dict[str, Any]:
    """Build crystal-clear circular on-roll X-ray lens at XRAY_MACRO_CENTER=(0.042, 0, 0) facing -Y (f=646..875)."""
    if scene is not None and hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
    root_obj = _resolve_root(local_root)
    plane_root = bpy.data.objects.new("Hero_V21_OnRollXRay_Root", None)
    plane_root.empty_display_type, plane_root.empty_display_size, plane_root.parent, plane_root.location = "PLAIN_AXES", 0.025, root_obj, XS.CENTER.copy()
    plane_root.hide_render = plane_root.hide_viewport = True; col.objects.link(plane_root)
    outer, bul = _build_outer_surface_and_bezel(col, plane_root, root_obj, XS.CENTER), _build_macro_bullet50(col, plane_root, root_obj, XS.CENTER)
    scan, pulp = _build_scanline_wipe(col, plane_root, root_obj, XS.CENTER), XS.build_phase_air_and_pulp(col, plane_root, root_obj, XS.CENTER)
    wake = _build_wake_shreds(col, plane_root, [pulp["wake_mat"]])
    return {"plane_root": plane_root, "macro_bullet50": bul, "scanline": scan, "wake_shreds": wake, **outer, **pulp}

build_v21_onroll_xray_lens = build_v21_xray_lens
