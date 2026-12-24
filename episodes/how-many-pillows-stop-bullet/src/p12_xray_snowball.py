"""p12_xray_snowball.py — S3-12 Beat 4B Macro Circular Optical X-Ray Lens, 16 Taut Cotton Layers & Spinning 24-Strand Snowball Cocoon (<= 350 lines, Blender 5.3)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
VIS_WIN, GOLD_OUT, GOLD_CORE = (571, 860), (0.86, 0.18, 0.001, 1.0), (1.00, 0.60, 0.022, 1.0)
AP_FRS = (1, 570, 571, 574, 578, 584, 710, 848, 854, 858, 860, 861)
def _h01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF; x ^= x >> 13; x = (x * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _shadow_bypass(nt: Any, surf: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _ap_scale(C: Any, fr: float) -> float:
    return 0.42 + 0.58 * SA.clamp(float(C.xray_weight_at(fr)) if hasattr(C, "xray_weight_at") else SA.smoothstep(572.0, 578.0, fr) * (1.0 - SA.smoothstep(852.0, 858.0, fr)), 0.0, 1.0)
def _bul_y(C: Any, fr: float) -> float:
    return float(C.bullet_pos_at(float(fr))[1]) if hasattr(C, "bullet_pos_at") else (0.375 + 0.717 * (1.0 - (1.0 - SA.clamp((fr - 576.0) / 280.0, 0.0, 1.0)) ** 1.35))
def _snow_growth(fr: float) -> float: return SA.smoothstep(576.0, 852.0, float(fr))

def _radial_yz(nt: Any, lens_root: Any, C: Any, tf: int, scale_anim: bool = True) -> Any:
    """Local-space radial distance in lens Y-Z plane (facing +X Beat 4B macro camera), divided by animated aperture scale."""
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"
    cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"])
    nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    if not scale_anim: return dist.outputs["Value"]
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], [(fr, _ap_scale(C, float(fr))) for fr in AP_FRS] + [(tf, 0.42)], nt)
    return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])

def _wire_lens_clip(nt: Any, surf: Any, out: Any, lens_root: Any, C: Any, r_lim: float, tf: int) -> None:
    in_ap, tr, mx = _mr(nt, _radial_yz(nt, lens_root, C, tf, True), r_lim, r_lim + 0.0018, 1.0, 0.0), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(in_ap, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(surf, mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)

def _load_cotton_albedo_nor() -> tuple[Path | None, Path | None]:
    for d in (_EP_PBR / "cotton_jersey_2k", _EP_PBR / "Fabric003_2K-JPG",
              cc0_assets.DEFAULT_CACHE_DIR / "textures_ph" / "cotton_jersey_2k", cc0_assets.DEFAULT_CACHE_DIR / "textures_acg" / "Fabric003_2K-JPG"):
        if d.is_dir():
            al = next((fp for fp in sorted(d.iterdir()) if fp.suffix.lower() in (".jpg", ".png") and any(t in fp.name.lower() for t in ("_diff", "_color"))), None)
            nm = next((fp for fp in sorted(d.iterdir()) if fp.suffix.lower() in (".jpg", ".png") and any(t in fp.name.lower() for t in ("_nor_gl", "_normalgl"))), None)
            if al: return al, nm
    return None, None

def _build_lens_housing(col: Any, lens_root: Any, stack_root: Any, C: Any, lens_r: float, tf: int) -> dict[str, Any]:
    """Deep nocturnal optical chamber + cotton cutaway surround + 72-seg bronze bezel & molten-gold optical ring."""
    # 1) Deep warm indigo-umber optical cavity backdrop behind bullet & cotton layers (local X = -0.024m)
    m_bg, nt_b, out_b = _new_mat("Mat_P12_XRay_Backdrop"); bs_b = nt_b.nodes.new("ShaderNodeBsdfPrincipled")
    bg_g = _mix_c(nt_b, _mr(nt_b, _radial_yz(nt_b, lens_root, C, tf, False), 0.0, lens_r * 0.96, 0.0, 1.0), (0.018, 0.015, 0.024, 1.0), (0.004, 0.004, 0.007, 1.0))
    nt_b.links.new(bg_g, bs_b.inputs["Base Color"]); bs_b.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bs_b.inputs: bs_b.inputs["Specular IOR Level"].default_value = 0.02
    if "Emission Color" in bs_b.inputs: nt_b.links.new(bg_g, bs_b.inputs["Emission Color"]); bs_b.inputs["Emission Strength"].default_value = 0.16
    _wire_lens_clip(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, C, lens_r + 0.0004, tf)
    bm_b, d_b = bmesh.new(), lens_r * 1.18
    bm_b.faces.new((bm_b.verts.new((-0.026, -d_b, -d_b)), bm_b.verts.new((-0.026, d_b, -d_b)), bm_b.verts.new((-0.026, d_b, d_b)), bm_b.verts.new((-0.026, -d_b, d_b)))).smooth = True
    bg_o = _finish_mesh("Hero_P12_XRay_Backdrop", bm_b, [m_bg], col, lens_root, recalc=False)
    SA.keyframe_visibility(bg_o, [VIS_WIN], total_frames=tf)

    # 2) Outer pillow-stack cotton cutaway facade (local X = +0.023m) with stationary world-Y seams & circular portal cutout!
    m_ct, nt_c, out_c = _new_mat("Mat_P12_XRay_CottonFacade"); n = nt_c.nodes.new
    bs_c, tc_s, mp_s, sep_s, wav_sm = n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexWave")
    tc_s.object = stack_root; mp_s.inputs["Scale"].default_value = (7.0, 7.0, 7.0)
    nt_c.links.new(tc_s.outputs["Object"], mp_s.inputs["Vector"]); nt_c.links.new(tc_s.outputs["Object"], sep_s.inputs["Vector"])
    al_fp, nm_fp = _load_cotton_albedo_nor()
    base_c: Any = (0.88, 0.85, 0.79, 1.0)
    if al_fp:
        tx, im = n("ShaderNodeTexImage"), bpy.data.images.load(str(al_fp), check_existing=True)
        im.colorspace_settings.name = "sRGB"; tx.image, tx.projection, tx.projection_blend = im, "BOX", 0.25
        nt_c.links.new(mp_s.outputs["Vector"], tx.inputs["Vector"]); base_c = _mix_c(nt_c, 0.85, tx.outputs["Color"], base_c, "MULTIPLY")
    if nm_fp:
        txn, imn, nmn = n("ShaderNodeTexImage"), bpy.data.images.load(str(nm_fp), check_existing=True), n("ShaderNodeNormalMap")
        imn.colorspace_settings.name = "Non-Color"; txn.image, txn.projection, txn.projection_blend, nmn.inputs["Strength"].default_value = imn, "BOX", 0.25, 0.58
        nt_c.links.new(mp_s.outputs["Vector"], txn.inputs["Vector"]); nt_c.links.new(txn.outputs["Color"], nmn.inputs["Color"]); nt_c.links.new(nmn.outputs["Normal"], bs_c.inputs["Normal"])
    # Subtle stationary pillow seam shadow bands every 0.105m along stack Y so viewer feels bullet crossing Pillows 1..7!
    wav_sm.wave_type, wav_sm.bands_direction, wav_sm.inputs["Scale"].default_value = "BANDS", "Y", 1.0 / 0.105
    nt_c.links.new(tc_s.outputs["Object"], wav_sm.inputs["Vector"])
    r_ct = _radial_yz(nt_c, lens_root, C, tf, True)
    seam_c = _mix_c(nt_c, _mr(nt_c, wav_sm.outputs["Fac"], 0.0, 0.14, 0.36, 0.0), base_c, (0.28, 0.25, 0.22, 1.0))
    nt_c.links.new(_mix_c(nt_c, _mr(nt_c, r_ct, lens_r + 0.001, lens_r + 0.009, 0.35, 0.0), seam_c, (0.24, 0.20, 0.16, 1.0)), bs_c.inputs["Base Color"])
    bs_c.inputs["Roughness"].default_value = 0.85
    for k, v in (("Sheen Weight", 0.45), ("Specular IOR Level", 0.18)):
        if k in bs_c.inputs: bs_c.inputs[k].default_value = v
    tr_c, mx_c = n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader")
    nt_c.links.new(_mr(nt_c, r_ct, lens_r - 0.0005, lens_r + 0.0012, 0.0, 1.0), mx_c.inputs["Fac"])
    nt_c.links.new(tr_c.outputs["BSDF"], mx_c.inputs[1]); nt_c.links.new(bs_c.outputs["BSDF"], mx_c.inputs[2])
    _shadow_bypass(nt_c, mx_c.outputs["Shader"], out_c)
    bm_f, hw = bmesh.new(), 0.16
    bm_f.faces.new((bm_f.verts.new((0.023, -hw, -hw)), bm_f.verts.new((0.023, hw, -hw)), bm_f.verts.new((0.023, hw, hw)), bm_f.verts.new((0.023, -hw, hw)))).smooth = True
    fac_o = _finish_mesh("Hero_P12_XRay_CottonFacade", bm_f, [m_ct], col, lens_root, recalc=False)
    SA.keyframe_visibility(fac_o, [VIS_WIN], total_frames=tf)

    # 3) Sleek 72-seg machined dark-bronze outer bezel + luminous molten-gold/amber inner ring (ZERO milky veil!)
    m_bz, nt_bz, out_bz = _new_mat("Mat_P12_XRay_BronzeBezel"); b_bz = nt_bz.nodes.new("ShaderNodeBsdfPrincipled")
    b_bz.inputs["Base Color"].default_value, b_bz.inputs["Metallic"].default_value, b_bz.inputs["Roughness"].default_value = (0.065, 0.052, 0.038, 1.0), 0.92, 0.22
    if "Anisotropic" in b_bz.inputs: b_bz.inputs["Anisotropic"].default_value = 0.58
    _shadow_bypass(nt_bz, b_bz.outputs["BSDF"], out_bz)

    m_rg, nt_r, out_r = _new_mat("Mat_P12_XRay_GoldRing"); nr = nt_r.nodes.new
    em_r, lw_r, tr_r, mx_r, vis_r = (nr(t) for t in ("ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw_r.inputs["Blend"].default_value = 0.48; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, GOLD_OUT, GOLD_CORE), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 1.6, 5.8), vis_r.outputs[0]), em_r.inputs["Strength"])
    nt_r.links.new(vis_r.outputs[0], mx_r.inputs["Fac"]); nt_r.links.new(tr_r.outputs["BSDF"], mx_r.inputs[1]); nt_r.links.new(em_r.outputs["Emission"], mx_r.inputs[2])
    _shadow_bypass(nt_r, mx_r.outputs["Shader"], out_r)
    _kf_sock(vis_r.outputs[0], [(fr, float(C.xray_weight_at(fr)) if hasattr(C, "xray_weight_at") else SA.smoothstep(571.0, 578.0, float(fr)) * (1.0 - SA.smoothstep(852.0, 860.0, float(fr)))) for fr in AP_FRS] + [(tf, 0.0)], nt_r)

    def _torus_ring(name: str, mat: Any, prof: tuple[tuple[float, float], ...], n_s: int = 72) -> bpy.types.Object:
        bm = bmesh.new()
        rgs = [[bm.verts.new((0.024 + dx, (lens_r + dr) * math.cos(a), (lens_r + dr) * math.sin(a))) for dr, dx in prof] for i in range(n_s) for a in (2.0 * math.pi * i / n_s,)]
        for i in range(n_s):
            in_ = (i + 1) % n_s
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[in_][k], rgs[in_][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = _finish_mesh(name, bm, [mat], col, lens_root)
        for fr in AP_FRS:
            if 571 <= fr <= 860: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [VIS_WIN], total_frames=tf); return o

    bz_o = _torus_ring("Hero_P12_XRay_LensBezel", m_bz, ((0.0014, 0.0022), (0.0026, 0.0038), (0.0058, 0.0038), (0.0072, 0.0016), (0.0072, -0.0045), (0.0014, -0.0045)))
    rg_o = _torus_ring("Hero_P12_XRay_LensRing", m_rg, ((-0.0012, 0.0008), (-0.0005, 0.0020), (0.0013, 0.0020), (0.0018, 0.0006), (0.0018, -0.0012), (-0.0012, -0.0012)))
    rg_o.visible_glossy = False; rg_o.visible_diffuse = False
    return {"backdrop": bg_o, "cotton_facade": fac_o, "lens_bezel": bz_o, "lens_ring": rg_o}

def _build_16_cotton_layers(col: Any, lens_root: Any, stack_root: Any, C: Any, lens_r: float, tf: int) -> bpy.types.Object:
    """16 taut woven cotton case cross-section layers at Y=0.22+k*0.0525 (+ final Pillow #8 wall at 1.060) with local tenting/tearing."""
    y_front = float(getattr(C, "Y_STACK_FRONT", 0.22))
    ys = [y_front + k * 0.0525 for k in range(17)]  # 0..15 exact front/back layers + k=16 Pillow #8 catch wall (1.060)
    mats = []
    for tag, c1, c2 in (("A", (0.93, 0.89, 0.81, 1.0), (0.78, 0.72, 0.62, 1.0)), ("B", (0.82, 0.77, 0.68, 1.0), (0.68, 0.62, 0.52, 1.0))):
        m, nt, out = _new_mat(f"Mat_P12_XRayCottonWall_{tag}"); n = nt.nodes.new
        bs, tc, ns, bmp, lw = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight"))
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = stack_root, 320.0, 6.0, 0.35
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.00035
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        nt.links.new(_mix_c(nt, ns.outputs["Fac"], c1, c2), bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.86
        if "Sheen Weight" in bs.inputs: bs.inputs["Sheen Weight"].default_value = 0.55
        if "Emission Color" in bs.inputs:
            bs.inputs["Emission Color"].default_value = (1.0, 0.86, 0.58, 1.0)
            nt.links.new(_mn(nt, "MULTIPLY", lw.outputs["Facing"], 0.22), bs.inputs["Emission Strength"])
        _wire_lens_clip(nt, bs.outputs["BSDF"], out, lens_root, C, lens_r + 0.0005, tf); mats.append(m)

    nz, thk, x0, x1 = 22, 0.0017, -0.015, 0.016
    s_frs = tuple(sorted(set(list(range(571, 861, 10)) + [571, 576, 620, 710, 800, 848, 856, 860])))
    def _verts_at(fr: float) -> list[Vector]:
        by, sg = _bul_y(C, fr), _snow_growth(fr)
        y_nose, r_snow, out_v = by + 0.008 + 0.0075 * sg, 0.0062 + 0.0135 * (sg ** 0.85), []
        for k, yk in enumerate(ys):
            is_catch = (k == 16)
            torn = 0.0 if is_catch else SA.smoothstep(yk + 0.004, yk + 0.016, y_nose)
            tent = SA.smoothstep(yk - 0.036, yk + 0.006, y_nose) * (1.0 - 0.65 * torn)
            z_open = (r_snow + 0.0016) * torn
            for sgn in (1.0, -1.0):
                for iz in range(nz):
                    u = iz / float(nz - 1); z = sgn * SA.lerp(z_open, lens_r + 0.005, u)
                    bow = (0.022 if not is_catch else 0.032) * tent * math.exp(-((z / 0.024) ** 2.0))
                    sweep = 0.016 * torn * ((1.0 - u) ** 2.2) + 0.0006 * math.sin(14.0 * u + k * 1.7)
                    yc = yk + bow + sweep
                    for dy_t, xx in ((-0.5 * thk, x0), (0.5 * thk, x0), (0.5 * thk, x1), (-0.5 * thk, x1)): out_v.append(Vector((xx, yc + dy_t, z)))
        return out_v
    bm = bmesh.new(); bvs = [bm.verts.new(c) for c in _verts_at(float(s_frs[0]))]; stride = nz * 4
    for si in range(len(ys) * 2):
        base, mi = si * stride, (si // 2) % 2
        for iz in range(nz - 1):
            r0, r1 = base + iz * 4, base + (iz + 1) * 4
            for j in range(4): f = bm.faces.new((bvs[r0 + j], bvs[r0 + (j + 1) % 4], bvs[r1 + (j + 1) % 4], bvs[r1 + j])); f.smooth, f.material_index = True, mi
        for cap in ((bvs[base], bvs[base + 1], bvs[base + 2], bvs[base + 3]), (bvs[base + (nz - 1) * 4], bvs[base + (nz - 1) * 4 + 3], bvs[base + (nz - 1) * 4 + 2], bvs[base + (nz - 1) * 4 + 1])):
            fc = bm.faces.new(cap); fc.smooth, fc.material_index = False, mi
    o = _finish_mesh("Hero_P12_XRay_CottonLayers", bm, mats, col, stack_root)
    o.shape_key_add(name="Basis", from_mix=False)
    for ki, fr in enumerate(s_frs[1:]):
        sk = o.shape_key_add(name=f"Wall_{fr}", from_mix=False)
        for idx, c in enumerate(_verts_at(float(fr))): sk.data[idx].co = c
        for mi, fm in enumerate(s_frs): sk.value = 1.0 if (mi == ki + 1) else 0.0; sk.keyframe_insert("value", frame=fm)
    SA.set_fcurve_interp(o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(o, [VIS_WIN], total_frames=tf); return o

def _build_snowball_cocoon(col: Any, lens_root: Any, snow_root: Any, C: Any, lens_r: float, tf: int) -> dict[str, Any]:
    """HERO MECHANISM: Spinning 24-strand glowing ivory-gold fibrous snowball cocoon wrapping the blunt .45 ACP nose."""
    m_fb, nt, out = _new_mat("Mat_P12_SnowballFibers"); n = nt.nodes.new
    bs, tc, sep, ns, bmp, lw = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight"))
    tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = snow_root, 360.0, 7.0, 0.38
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.55, 0.0004
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.96, 0.91, 0.80, 1.0), (0.86, 0.75, 0.56, 1.0)), bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.62
    for k, v in (("Sheen Weight", 0.72), ("Subsurface Weight", 0.35)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    if "Emission Color" in bs.inputs:
        nose_hot = _mr(nt, sep.outputs["Y"], -0.002, 0.015, 0.35, 1.0)
        nt.links.new(_mix_c(nt, nose_hot, (0.98, 0.84, 0.52, 1.0), (1.00, 0.68, 0.16, 1.0)), bs.inputs["Emission Color"])
        nt.links.new(_mn(nt, "MULTIPLY", nose_hot, _mn(nt, "ADD", 0.45, _mn(nt, "MULTIPLY", lw.outputs["Facing"], 1.75))), bs.inputs["Emission Strength"])
    _wire_lens_clip(nt, bs.outputs["BSDF"], out, lens_root, C, lens_r + 0.0004, tf)

    # 1) Dense tangled core fibrous cotton wad cap right over the blunt .45 ACP nose (local_y = +0.002..+0.015m)
    bm_c = bmesh.new()
    for yo, ry_w, rad_w, ph in ((0.0035, 0.0050, 0.0115, 0.8), (0.0085, 0.0056, 0.0142, 2.4), (0.0130, 0.0045, 0.0108, 4.1)):
        for v in bmesh.ops.create_uvsphere(bm_c, u_segments=22, v_segments=12, radius=1.0)["verts"]:
            th = math.atan2(v.co.z, v.co.x); rag = 1.0 + 0.12 * math.sin(6.0 * th + ph) + 0.07 * math.cos(11.0 * th - ph)
            v.co = Vector((rad_w * v.co.x * rag, yo + ry_w * v.co.y, rad_w * v.co.z * rag))
    for f in bm_c.faces: f.smooth = True
    core_o = _finish_mesh("Hero_P12_SnowballCore", bm_c, [m_fb], col, snow_root, recalc=False)
    for fr in sorted(set(list(range(571, 861, 8)) + [571, 576, 630, 710, 790, 856, 860])):
        g = _snow_growth(float(fr)); s_xz = 0.18 + 0.92 * (g ** 0.78); s_y = 0.20 + 0.85 * (g ** 0.72)
        core_o.scale = Vector((s_xz, s_y, s_xz)); core_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(core_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(core_o, [VIS_WIN], total_frames=tf)

    # 2) 24 spiraled helical 3D fiber strands (`Basis -> MidCoil -> DensePlug`) progressively wrapping tighter around the nose!
    n_str, n_st, n_c = 24, 28, 5
    def _strand_verts(stage: float) -> list[Vector]:
        pts: list[Vector] = []
        for s in range(n_str):
            tier = s // 6; ph0 = (s % 6) * (math.pi / 3.0) + tier * 0.48 + 0.22 * _h01(s, 1)
            turns = 1.65 + 0.65 * tier + 0.95 * stage
            y_a = -0.0040 + 0.0020 * tier - 0.0018 * stage
            y_b = 0.0080 + 0.0022 * tier + 0.0040 * stage
            r_base = 0.0058 + 0.0010 * tier + (0.0034 + 0.0016 * tier) * stage
            tr = (0.00048 + 0.00020 * _h01(s, 2)) * (0.65 + 0.90 * stage)
            spine = []
            for j in range(n_st + 1):
                u = j / float(n_st); ang = ph0 + 2.0 * math.pi * turns * u
                dome = math.sqrt(max(0.06, 1.0 - (max(0.0, (u - 0.58) / 0.42) ** 2.0)))
                tail_flare = (0.0032 * stage * ((1.0 - u) ** 2.4)) if tier == 3 else 0.0
                rr = (r_base * (0.78 + 0.28 * math.sin(math.pi * u)) * dome + tail_flare) * (0.92 + 0.14 * math.sin(5.0 * u + s))
                spine.append(Vector((rr * math.cos(ang), SA.lerp(y_a, y_b, u), rr * math.sin(ang))))
            for j in range(n_st + 1):
                t_v = (spine[min(n_st, j + 1)] - spine[max(0, j - 1)]).normalized()
                up = Vector((0.0, 1.0, 0.0)) if abs(t_v.y) < 0.9 else Vector((1.0, 0.0, 0.0))
                b1 = t_v.cross(up).normalized(); b2 = t_v.cross(b1).normalized()
                rad_j = tr * (0.35 + 0.65 * math.sin(math.pi * (j / float(n_st))))
                for k in range(n_c):
                    a = 2.0 * math.pi * k / n_c; pts.append(spine[j] + (b1 * math.cos(a) + b2 * math.sin(a)) * rad_j)
        return pts

    bm_s = bmesh.new(); v0 = [bm_s.verts.new(p) for p in _strand_verts(0.0)]; str_v = (n_st + 1) * n_c
    for s in range(n_str):
        b0 = s * str_v
        for j in range(n_st):
            r0, r1 = b0 + j * n_c, b0 + (j + 1) * n_c
            for k in range(n_c):
                kn = (k + 1) % n_c; bm_s.faces.new((v0[r0 + k], v0[r0 + kn], v0[r1 + kn], v0[r1 + k])).smooth = True
    fib_o = _finish_mesh("Hero_P12_SnowballFibers", bm_s, [m_fb], col, snow_root, recalc=False)
    fib_o.shape_key_add(name="Basis", from_mix=False)
    sk_m = fib_o.shape_key_add(name="MidCoil", from_mix=False); sk_d = fib_o.shape_key_add(name="DensePlug", from_mix=False)
    for idx, (pm, pd) in enumerate(zip(_strand_verts(0.50), _strand_verts(1.00))): sk_m.data[idx].co, sk_d.data[idx].co = pm, pd
    for fr in sorted(set(list(range(571, 861, 8)) + [571, 576, 710, 856, 860])):
        g = _snow_growth(float(fr)); wm = (2.0 * g) if g <= 0.5 else (2.0 * (1.0 - g)); wd = max(0.0, 2.0 * g - 1.0)
        sk_m.value, sk_d.value = wm, wd; sk_m.keyframe_insert("value", frame=fr); sk_d.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(fib_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fib_o, [VIS_WIN], total_frames=tf)
    return {"core": core_o, "fibers": fib_o}

def _build_friction_sparks(col: Any, lens_root: Any, C: Any, lens_r: float, tf: int) -> list[bpy.types.Object]:
    """20 warm golden friction sparks peeling tangentially backward from the spinning snowball inside the lens."""
    m_sp, nt, out = _new_mat("Mat_P12_FrictionSpark"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.00, 0.54, 0.04, 1.0), 16.0
    _wire_lens_clip(nt, em.outputs["Emission"], out, lens_root, C, lens_r - 0.002, tf)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * 0.00055, v.co.y * 0.0032, v.co.z * 0.00055))
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new("P12_FrictionSpark_Mesh"); me.materials.append(m_sp); bm.to_mesh(me); bm.free()
    sparks, sp_frs = [], list(range(571, 861, 3))
    for k in range(20):
        o = bpy.data.objects.new(f"Hero_P12_FrictionSpark_{k + 1:02d}", me); o.parent, o.visible_shadow = lens_root, False; col.objects.link(o)
        dur = 22.0 + 14.0 * _h01(k, 1); off = _h01(k, 2) * dur; th0 = 2.0 * math.pi * _h01(k, 3)
        spd_y = 0.032 + 0.014 * _h01(k, 4); swirl = (3.2 + 2.4 * _h01(k, 5)) * (1.0 if k % 2 == 0 else -1.0)
        for fr in sp_frs:
            g = _snow_growth(float(fr)); u = ((float(fr) - 571.0 + off) % dur) / dur
            r_s = (0.007 + 0.013 * g) + 0.016 * u; ang = th0 + swirl * u
            o.location = Vector((r_s * 0.55 * math.cos(ang), 0.008 - spd_y * u, r_s * math.sin(ang)))
            o.rotation_euler = Euler((0.25 * math.sin(ang), 0.0, -0.35 * math.cos(ang)), "XYZ")
            s = math.sin(math.pi * u) * SA.smoothstep(574.0, 586.0, float(fr)) * (1.0 - SA.smoothstep(846.0, 858.0, float(fr)))
            o.scale = Vector((s, s * (0.8 + 0.9 * u), s))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "LINEAR"); SA.keyframe_visibility(o, [VIS_WIN], total_frames=tf); sparks.append(o)
    return sparks

def build_xray_snowball(scene: Any, col: Any, C: Any, bullet_obj: Any = None) -> dict[str, Any]:
    """Build Beat 4B circular optical X-ray lens, 16 taut cotton layers, 24-strand spinning snowball cocoon & 20 sparks (f571..860)."""
    if scene is not None and hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
    tf = int(getattr(C, "TOTAL_FRAMES", 1350)); z_line = float(getattr(C, "Z_LINE", 1.28)); lens_r = float(getattr(C, "XRAY_LENS_RAD", 0.048))

    stack_root = bpy.data.objects.new("Hero_P12_XRayStackRoot", None)
    stack_root.location, stack_root.hide_render, stack_root.hide_viewport = Vector((0.0, 0.0, z_line)), True, True; col.objects.link(stack_root)

    lens_root = bpy.data.objects.new("Hero_P12_XRayLensRoot", None)
    lens_root.empty_display_type, lens_root.empty_display_size, lens_root.hide_render, lens_root.hide_viewport = "PLAIN_AXES", 0.025, True, True
    col.objects.link(lens_root)
    for fr in sorted(set(list(range(571, 861, 2)) + [1, 570, 571, 860, 861, tf])):
        lens_root.location = Vector((0.0, _bul_y(C, float(fr)), z_line)); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED")

    snow_root = bpy.data.objects.new("Hero_P12_SnowballRoot", None)
    snow_root.hide_render = snow_root.hide_viewport = True; col.objects.link(snow_root)
    if bullet_obj is not None:
        snow_root.parent, snow_root.location = bullet_obj, Vector((0.0, 0.0, 0.0))
    else:
        for fr in sorted(set(list(range(571, 861, 2)) + [571, 860])):
            by = _bul_y(C, float(fr)); snow_root.location = Vector((0.0, by, z_line))
            snow_root.rotation_euler = Euler((0.0, (by - 0.375) * (2.0 * math.pi / 0.14), 0.0), "XYZ")
            snow_root.keyframe_insert("location", frame=fr); snow_root.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(snow_root, "BEZIER", handle_type="AUTO_CLAMPED")

    housing = _build_lens_housing(col, lens_root, stack_root, C, lens_r, tf)
    layers = _build_16_cotton_layers(col, lens_root, stack_root, C, lens_r, tf)
    snowball = _build_snowball_cocoon(col, lens_root, snow_root, C, lens_r, tf)
    sparks = _build_friction_sparks(col, lens_root, C, lens_r, tf)
    return {"lens_root": lens_root, "stack_root": stack_root, "snowball_root": snow_root,
            "cotton_layers": layers, "friction_sparks": sparks, **housing, **snowball}
