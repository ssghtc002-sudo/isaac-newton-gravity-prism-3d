"""p12_xray_snowball.py — S3-12 QA7 Beat 4B +X Warm-Ivory Cotton X-Ray Chamber, Silky Splines, Smooth Snowball & Parallax (<= 350L)."""
from __future__ import annotations
import math, os, sys; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
GOLD_OUT, GOLD_CORE, X_BACK_D, SNOW_BASE_R = (0.86, 0.28, 0.012, 1.0), (1.00, 0.70, 0.065, 1.0), 0.0172, 0.0056
DRIFT_Y_MAX, IVORY_SSS_RAD = -0.52, (1.0, 0.96, 0.88)
def _h01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF; x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _fbm_soft(x: float, y: float, z: float, s: float) -> float: return 0.65 * math.sin(2.5 * x + 2.1 * y - 2.7 * z + s) * math.cos(1.8 * y + 2.3 * z - 1.6 * x + 0.7 * s) + 0.35 * math.sin(4.8 * x - 4.1 * y + 4.5 * z + 1.9 * s)
def _smooth_spine(pts: list[Vector], passes: int = 4) -> list[Vector]:
    cur, n = [p.copy() for p in pts], len(pts)
    for _ in range(passes if n >= 3 else 0): cur = [cur[0].copy()] + [cur[i - 1] * 0.25 + cur[i] * 0.50 + cur[i + 1] * 0.25 for i in range(1, n - 1)] + [cur[-1].copy()]
    return cur
def _append_tube_pts(dst: list[Vector], sp: list[Vector], rad: float, n_sd: int, t_min: float = 0.04, t_pow: float = 1.15, j_sd: float = -1.0) -> None:
    n_pts, n_seg = len(sp), max(1, len(sp) - 1); t0 = (sp[1] - sp[0]).normalized() if n_pts > 1 else Vector((0.0, 1.0, 0.0))
    ref = Vector((0.0, 1.0, 0.0)) if abs(t0.y) < 0.85 else Vector((1.0, 0.0, 0.0)); b1 = (ref - t0 * ref.dot(t0)).normalized()
    for j in range(n_pts):
        tv = (sp[min(n_seg, j + 1)] - sp[max(0, j - 1)]).normalized(); cand = b1 - tv * b1.dot(tv)
        if cand.length < 1e-6: alt = Vector((0.0, 0.0, 1.0)) if abs(tv.z) < 0.85 else Vector((1.0, 0.0, 0.0)); cand = alt - tv * alt.dot(tv)
        b1, b2 = cand.normalized(), tv.cross(cand.normalized()).normalized(); u = j / float(n_seg)
        fray = (0.58 + 0.64 * abs(math.sin(u * 11.3 + j_sd) * math.cos(u * 6.7 - 1.9 * j_sd))) if j_sd >= 0.0 else 1.0
        rj = rad * fray * (t_min + (1.0 - t_min) * (max(0.0, math.sin(math.pi * u)) ** t_pow))
        for k in range(n_sd): a = 2.0 * math.pi * k / float(n_sd); dst.append(sp[j] + (b1 * math.cos(a) + b2 * math.sin(a)) * rj)
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]: m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs: bs.inputs[k].default_value = v
    if "Subsurface Weight" in kw and hasattr(bs, "subsurface_method"): bs.subsurface_method = "BURLEY"
def _noise_bump(nt: Any, bs: Any, vec: Any, sc: float, det: float, dst: float, bs_v: float, bd_v: float) -> Any:
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = sc, det, dst, bs_v, bd_v
    nt.links.new(vec, ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); return ns.outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    g, dt = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
    nt.links.new(g.outputs["Normal"], dt.inputs[0]); nt.links.new(g.outputs["Incoming"], dt.inputs[1]); return _mn(nt, "ABSOLUTE", dt.outputs["Value"], clamp=True)
def _mix_trl(nt: Any, surf: Any, col: tuple[float, ...], fac: float) -> Any:
    trl, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"); trl.inputs["Color"].default_value, mx.inputs["Fac"].default_value = col, fac
    nt.links.new(surf, mx.inputs[1]); nt.links.new(trl.outputs["BSDF"], mx.inputs[2]); return mx.outputs["Shader"]
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any | None) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _puff_pts(ctr: tuple[float, float, float], rx: float, ry: float, rz: float, seed: float, nu: int = 6, nv: int = 10) -> list[Vector]:
    cx, cy, cz = ctr
    return [Vector((cx + rx * sp * math.cos(th) * lm, cy + ry * sp * math.sin(th) * lm, cz + rz * cp * lm))
            for iu in range(nu + 1) for ph in (math.pi * (0.06 + 0.88 * (iu / float(nu))),) for sp, cp in ((math.sin(ph), math.cos(ph)),)
            for iv in range(nv) for th in (2.0 * math.pi * iv / float(nv),) for lm in (0.84 + 0.22 * _fbm_soft(sp * math.cos(th) * 1.45, sp * math.sin(th) * 1.45, cp * 1.45, seed),)]
def _add_puff_faces(bm: Any, vs: list[Any], base: int, nu: int, nv: int, mi: int = 0) -> None:
    for iu in range(nu):
        for iv in range(nv):
            r0, r1, jn = base + iu * nv, base + (iu + 1) * nv, (iv + 1) % nv; f = bm.faces.new((vs[r0 + iv], vs[r1 + iv], vs[r1 + jn], vs[r0 + jn])); f.smooth, f.material_index = True, mi
    for ring in ([vs[base + iv] for iv in range(nv)], [vs[base + nu * nv + iv] for iv in reversed(range(nv))]): fc = bm.faces.new(ring); fc.smooth, fc.material_index = True, mi
def _add_puff_capped(bm: Any, ctr: tuple[float, float, float], rx: float, ry: float, rz: float, seed: float, nu: int = 10, nv: int = 16, mi: int = 0) -> None:
    cx, cy, cz = ctr; v_t, v_b = bm.verts.new((cx, cy, cz + rz * (0.86 + 0.16 * _fbm_soft(0.0, 0.0, 1.4, seed)))), bm.verts.new((cx, cy, cz - rz * (0.86 + 0.16 * _fbm_soft(0.0, 0.0, -1.4, seed))))
    rgs = [[bm.verts.new((cx + rx * sp * math.cos(th) * lm, cy + ry * sp * math.sin(th) * lm, cz + rz * cp * lm)) for iv in range(nv) for th in (2.0 * math.pi * iv / float(nv),) for lm in (0.86 + 0.18 * _fbm_soft(sp * math.cos(th) * 1.4, sp * math.sin(th) * 1.4, cp * 1.4, seed),)] for iu in range(1, nu) for sp, cp in ((math.sin(math.pi * iu / float(nu)), math.cos(math.pi * iu / float(nu))),)]
    for iv in range(nv): jn = (iv + 1) % nv; ft = bm.faces.new((v_t, rgs[0][iv], rgs[0][jn])); fb = bm.faces.new((rgs[-1][iv], v_b, rgs[-1][jn])); ft.smooth = fb.smooth = True; ft.material_index = fb.material_index = mi
    for k in range(len(rgs) - 1):
        for iv in range(nv): jn = (iv + 1) % nv; f = bm.faces.new((rgs[k][iv], rgs[k + 1][iv], rgs[k + 1][jn], rgs[k][jn])); f.smooth, f.material_index = True, mi

def _cfg(C: Any) -> dict[str, Any]:
    tf = int(getattr(C, "TOTAL_FRAMES", 1440)); f0, f1 = tuple(getattr(C, "BEATS", {}).get("4B_XRAY_SNOWBALL", (697, 936)))
    ev = getattr(C, "EV", {}); fx0, fx1, lr = int(ev.get("stack_entry", 704)), 924, float(getattr(C, "XRAY_LENS_RAD", 0.036))
    ap_frs = tuple(sorted(set([1, max(1, f0 - 1)] + list(range(f0, min(f1, f0 + 8) + 1)) + [(f0 + f1) // 2] + list(range(max(f0, f1 - 12), f1 + 1)) + [min(tf, f1 + 1), tf])))
    return {"tf": tf, "vis": (int(f0), int(f1)), "f0": int(f0), "f1": int(f1), "fx0": fx0, "fx1": fx1, "ap_frs": ap_frs,
            "z_line": float(getattr(C, "Z_LINE", 1.175)), "lens_r": lr, "chamber_r": max(0.056, lr + 0.020), "r_bat": lr + 0.0045, "r_puff": lr + 0.0038,
            "cam_side": -1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0, "n_pil": int(getattr(C, "N_PILLOWS", 7)),
            "p_thk": float(getattr(C, "PILLOW_THICK", 0.115)), "y_front": float(getattr(C, "Y_STACK_FRONT", 0.255)), "y_p7": float(getattr(C, "Y_PILLOW7_FRONT", 0.945))}
def _bezel_w(fr: float, g: dict[str, Any]) -> float: return SA.clamp(SA.smoothstep(float(g["f0"]), float(g["f0"] + 4), float(fr)) * (1.0 - SA.smoothstep(float(g["f1"] - 6), float(g["f1"]), float(fr))), 0.0, 1.0)
def _ap_scale(fr: float, g: dict[str, Any]) -> float: return (0.50 + 0.50 * SA.smoothstep(float(g["f0"]), float(g["f0"] + 4), float(fr))) if float(fr) <= float(g["f1"] - 6) else (0.02 + 0.98 * (1.0 - SA.smoothstep(float(g["f1"] - 6), float(g["f1"]), float(fr))))
def _bul_y(C: Any, fr: float, g: dict[str, Any]) -> float: return float(C.bullet_pos_at(float(fr))[1]) if hasattr(C, "bullet_pos_at") else (g["y_front"] + (g["y_p7"] - 0.035 - g["y_front"]) * (1.0 - (1.0 - SA.clamp((fr - g["fx0"]) / max(1.0, float(g["fx1"] - g["fx0"])), 0.0, 1.0)) ** 1.65))
def _drift_y(fr: float, g: dict[str, Any]) -> float: return DRIFT_Y_MAX * SA.clamp((float(fr) - float(g["f0"])) / max(1.0, float(g["f1"] - g["f0"])), 0.0, 1.0)
def _lens_pos(C: Any, fr: float, g: dict[str, Any]) -> Vector: return Vector((0.0, _bul_y(C, fr, g), g["z_line"]))  # Exact 0.000mm lock to bullet Y across f697..936!
def _snow_growth(fr: float, g: dict[str, Any]) -> float: return SA.smoothstep(float(g["fx0"]), float(g["fx1"]), float(fr))
def _snow_scale(fr: float, g: dict[str, Any]) -> float: return 0.80 + 1.55 * (max(0.0, _snow_growth(fr, g)) ** 0.88)  # 0.80x@f704 -> 2.35x@f924

def _radial_yz(nt: Any, lens_root: Any, g: dict[str, Any], scale_anim: bool = True) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    if not scale_anim: return dist.outputs["Value"]
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], [(fr, _ap_scale(float(fr), g)) for fr in g["ap_frs"]], nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def _bw_node(nt: Any, g: dict[str, Any]) -> Any: v = nt.nodes.new("ShaderNodeValue"); _kf_sock(v.outputs[0], [(fr, _bezel_w(float(fr), g)) for fr in g["ap_frs"]], nt); return v.outputs[0]
def _bullet_window_keep(nt: Any, lens_root: Any, cs: float, y_cut: float = 0.0006) -> Any:
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); tc.object = lens_root; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mx = _mr(nt, _mn(nt, "MULTIPLY", sep.outputs["X"], cs), -0.0018, 0.0003, 0.0, 1.0)
    my = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -0.0185, -0.0160, 0.0, 1.0), _mr(nt, sep.outputs["Y"], y_cut - 0.0012, y_cut + 0.0032, 1.0, 0.0), True)
    return _mn(nt, "SUBTRACT", 1.0, _mn(nt, "MULTIPLY", mx, _mn(nt, "MULTIPLY", my, _mr(nt, _mn(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0046, 0.0070, 1.0, 0.0), True), True), True)
def _wire_clip(nt: Any, surf: Any, out: Any, lens_root: Any, r0: float, r1: float, g: dict[str, Any], extra_a: Any = None) -> None:
    fac = _mr(nt, _radial_yz(nt, lens_root, g, True), r0, r1, 1.0, 0.0); _wire_fade(nt, surf, out, _mn(nt, "MULTIPLY", fac, extra_a, True) if extra_a is not None else fac)
def _anim_ap(o: Any, g: dict[str, Any]) -> None:
    for fr in g["ap_frs"]:
        if g["vis"][0] <= fr <= g["vis"][1]: s = _ap_scale(float(fr), g); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [g["vis"]], total_frames=g["tf"])
def _load_cotton_pbr() -> tuple[Path | None, Path | None, Path | None]:
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    roots = (_EP_PBR, ec / "textures_ph", ec / "textures_acg", Path("/tmp/studio_cc0_cache/textures_ph"), Path("/mnt/studio_cache/cc0/textures_ph"), Path("/tmp/studio_cc0_cache/textures_acg"), Path("/mnt/studio_cache/cc0/textures_acg"))
    for sub in ("cotton_jersey_2k", "rough_linen_2k", "Fabric003_2K-JPG"):
        for r in roots:
            if not (d := r / sub).is_dir(): continue
            fs = [fp for fp in sorted(d.iterdir()) if fp.suffix.lower() in (".jpg", ".png")]
            if (al := next((f for f in fs if any(t in f.name.lower() for t in ("_diff", "_color"))), None)): return al, next((f for f in fs if any(t in f.name.lower() for t in ("_nor_gl", "_normalgl"))), None), next((f for f in fs if "_ao" in f.name.lower()), None)
    try:
        if (got := cc0_assets.fetch_polyhaven_pbr("cotton_jersey", "2k")): return got.get("albedo"), got.get("normal"), got.get("ao")
    except Exception: pass
    return None, None, None
def _apply_cotton_pbr(nt: Any, bs: Any, vec: Any, maps: tuple[Path | None, Path | None, Path | None], base_c: Any, al_mix: float = 0.85, nm_str: float = 0.90) -> tuple[Any, Any]:
    al_fp, nm_fp, ao_fp = maps; nm_out: Any = None
    def _tex(fp: Path, cs_name: str) -> Any:
        tx, im = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True); im.colorspace_settings.name = cs_name
        tx.image, tx.projection, tx.projection_blend = im, "BOX", 0.25; nt.links.new(vec, tx.inputs["Vector"]); return tx.outputs["Color"]
    if al_fp: base_c = _mix_c(nt, al_mix, _tex(al_fp, "sRGB"), base_c, "MULTIPLY")
    if ao_fp: base_c = _mix_c(nt, 0.35, base_c, _tex(ao_fp, "Non-Color"), "MULTIPLY")
    if nm_fp: nmn = nt.nodes.new("ShaderNodeNormalMap"); nmn.inputs["Strength"].default_value = nm_str; nt.links.new(_tex(nm_fp, "Non-Color"), nmn.inputs["Color"]); nt.links.new(nmn.outputs["Normal"], bs.inputs["Normal"]); nm_out = nmn.outputs["Normal"]
    return base_c, nm_out

def _build_lens_housing_and_lights(col: Any, lens_root: Any, facade_root: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Warm creamy-ivory fibrous cotton chamber, world-locked fine percale facade, centered bezel & warm 1.75W/0.85W lights."""
    cs, lr, cr, tf, vis, ns_r, x_fac, x_bez, x_back = g["cam_side"], g["lens_r"], g["chamber_r"], g["tf"], g["vis"], 72, g["cam_side"] * 0.028, g["cam_side"] * 0.029, -g["cam_side"] * X_BACK_D
    m_ch, nt_b, out_b = _new_mat("Mat_P12_XRay_CottonChamber"); bs_b, tc_s, ns_p = (nt_b.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise"))
    tc_s.object, ns_p.inputs["Scale"].default_value, ns_p.inputs["Detail"].default_value, ns_p.inputs["Roughness"].default_value, ns_p.inputs["Distortion"].default_value = facade_root, 54.0, 6.0, 0.65, 0.12
    nt_b.links.new(tc_s.outputs["Object"], ns_p.inputs["Vector"]); _noise_bump(nt_b, bs_b, tc_s.outputs["Object"], 480.0, 10.0, 0.0, 0.56, 0.00035); r_ch = _radial_yz(nt_b, lens_root, g, True)
    c_vig = _mix_c(nt_b, _mr(nt_b, r_ch, lr * 0.42, lr * 1.10, 0.0, 1.0), (0.028, 0.042, 0.060, 1.0), (0.012, 0.019, 0.030, 1.0))
    c_ctr = _mix_c(nt_b, _mr(nt_b, r_ch, 0.0, 0.017, 0.42, 0.0), c_vig, (0.025, 0.038, 0.055, 1.0))
    nt_b.links.new(_mix_c(nt_b, 0.28, c_ctr, _mix_c(nt_b, ns_p.outputs["Fac"], (0.017, 0.026, 0.039, 1.0), (0.033, 0.049, 0.070, 1.0))), bs_b.inputs["Base Color"])
    _set_bsdf(bs_b, Roughness=0.92, **{"Sheen Weight": 0.06, "Sheen Roughness": 0.55, "Subsurface Weight": 0.0, "Specular IOR Level": 0.03, "Emission Strength": 0.0}); _wire_fade(nt_b, bs_b.outputs["BSDF"], out_b, None)
    bm_b = bmesh.new(); rgs_b = [[bm_b.verts.new((xx, rr * math.cos(a), rr * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)] for xx, rr in ((x_fac, lr + 0.0004), (x_fac - cs * 0.014, lr + 0.0065), (x_back, cr), (x_back, lr), (x_back, 0.016))]
    c_ctr_v = bm_b.verts.new((x_back, 0.0, 0.0))
    for k in range(len(rgs_b) - 1):
        for i in range(ns_r): q = (rgs_b[k][i], rgs_b[k][(i + 1) % ns_r], rgs_b[k + 1][(i + 1) % ns_r], rgs_b[k + 1][i]); bm_b.faces.new(tuple(reversed(q)) if cs < 0 else q).smooth = True
    for i in range(ns_r): t = (rgs_b[-1][i], rgs_b[-1][(i + 1) % ns_r], c_ctr_v); bm_b.faces.new(tuple(reversed(t)) if cs < 0 else t).smooth = True
    ch_o = _finish_mesh("Hero_P12_XRay_Backdrop", bm_b, [m_ch], col, lens_root, recalc=False); _anim_ap(ch_o, g)
    m_ct, nt_c, out_c = _new_mat("Mat_P12_XRay_CottonFacade")
    bs_c, tc_cs, mp_cs, mp_wv, sep_cs = (nt_c.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeMapping", "ShaderNodeSeparateXYZ"))
    tc_cs.object, mp_cs.inputs["Scale"].default_value, mp_wv.inputs["Rotation"].default_value = facade_root, (28.0, 28.0, 28.0), (0.0, 0.5 * math.pi, 0.0)
    for dst in (mp_cs, mp_wv, sep_cs): nt_c.links.new(tc_cs.outputs["Object"], dst.inputs["Vector"])
    base_c, nm_pbr = _apply_cotton_pbr(nt_c, bs_c, mp_cs.outputs["Vector"], _load_cotton_pbr(), (0.76, 0.73, 0.67, 1.0), 0.20, 0.16)
    wv_x, wv_y, wv_cr, ns_dr = nt_c.nodes.new("ShaderNodeTexWave"), nt_c.nodes.new("ShaderNodeTexWave"), nt_c.nodes.new("ShaderNodeTexWave"), nt_c.nodes.new("ShaderNodeTexNoise")
    for wv, bdir, sc, ds in ((wv_x, "X", 780.0, 0.65), (wv_y, "Y", 820.0, 0.65), (wv_cr, "DIAGONAL", 2.8, 3.2)):
        wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = "BANDS", bdir, sc, ds, 2.5; nt_c.links.new(mp_wv.outputs["Vector"], wv.inputs["Vector"])
    ns_dr.inputs["Scale"].default_value, ns_dr.inputs["Detail"].default_value, ns_dr.inputs["Roughness"].default_value, ns_dr.inputs["Distortion"].default_value = 3.8, 3.5, 0.54, 0.28; nt_c.links.new(tc_cs.outputs["Object"], ns_dr.inputs["Vector"])
    weave_h = _mn(nt_c, "ADD", _mn(nt_c, "MULTIPLY", wv_x.outputs["Fac"], 0.48), _mn(nt_c, "MULTIPLY", wv_y.outputs["Fac"], 0.48), True)
    crease_h = _mn(nt_c, "ADD", _mn(nt_c, "MULTIPLY", wv_cr.outputs["Fac"], 0.58), _mn(nt_c, "MULTIPLY", ns_dr.outputs["Fac"], 0.42), True)
    bmp_dr, bmp_wv = nt_c.nodes.new("ShaderNodeBump"), nt_c.nodes.new("ShaderNodeBump")
    bmp_dr.inputs["Strength"].default_value, bmp_dr.inputs["Distance"].default_value, bmp_wv.inputs["Strength"].default_value, bmp_wv.inputs["Distance"].default_value = 0.24, 0.0026, 0.14, 0.00018
    nt_c.links.new(crease_h, bmp_dr.inputs["Height"]); nt_c.links.new(weave_h, bmp_wv.inputs["Height"])
    if nm_pbr is not None: nt_c.links.new(nm_pbr, bmp_dr.inputs["Normal"])
    nt_c.links.new(bmp_dr.outputs["Normal"], bmp_wv.inputs["Normal"]); nt_c.links.new(bmp_wv.outputs["Normal"], bs_c.inputs["Normal"])
    base_w = _mix_c(nt_c, 1.0, _mix_c(nt_c, 1.0, base_c, _mr(nt_c, weave_h, 0.0, 1.0, 0.94, 1.03, False), "MULTIPLY"), _mr(nt_c, crease_h, 0.14, 0.86, 0.91, 1.04, True), "MULTIPLY")
    pp, r_ct = _mn(nt_c, "PINGPONG", _mn(nt_c, "SUBTRACT", sep_cs.outputs["Y"], g["y_front"]), 0.5 * g["p_thk"]), _radial_yz(nt_c, lens_root, g, True)
    nt_c.links.new(_mix_c(nt_c, _mr(nt_c, r_ct, lr + 0.001, lr + 0.011, 0.36, 0.0), _mix_c(nt_c, _mr(nt_c, pp, 0.0, 0.011, 0.22, 0.0), base_w, (0.38, 0.35, 0.31, 1.0)), (0.26, 0.23, 0.20, 1.0)), bs_c.inputs["Base Color"])
    _set_bsdf(bs_c, Roughness=0.92, **{"Sheen Weight": 0.68, "Specular IOR Level": 0.07, "Emission Strength": 0.0}); _wire_fade(nt_c, bs_c.outputs["BSDF"], out_c, _mr(nt_c, r_ct, lr - 0.0005, lr + 0.0012, 0.0, 1.0))
    bm_f, hw = bmesh.new(), 0.19; qv = (bm_f.verts.new((x_fac, -hw, -hw)), bm_f.verts.new((x_fac, hw, -hw)), bm_f.verts.new((x_fac, hw, hw)), bm_f.verts.new((x_fac, -hw, hw)))
    bm_f.faces.new(tuple(reversed(qv)) if cs < 0 else qv).smooth = True; fac_o = _finish_mesh("Hero_P12_XRay_CottonFacade", bm_f, [m_ct], col, lens_root, recalc=False); SA.keyframe_visibility(fac_o, [vis], total_frames=tf)
    m_bz, nt_bz, out_bz = _new_mat("Mat_P12_XRay_BronzeBezel"); b_bz = nt_bz.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(b_bz, **{"Base Color": (0.11, 0.082, 0.048, 1.0), "Metallic": 0.94, "Roughness": 0.21, "Anisotropic": 0.58}); _wire_fade(nt_bz, b_bz.outputs["BSDF"], out_bz, _bw_node(nt_bz, g))
    m_rg, nt_r, out_r = _new_mat("Mat_P12_XRay_GoldRing"); em_r, lw_r, vis_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), _bw_node(nt_r, g)
    lw_r.inputs["Blend"].default_value = 0.48; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, GOLD_OUT, GOLD_CORE), em_r.inputs["Color"]); nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 1.4, 4.4), vis_r), em_r.inputs["Strength"]); _wire_fade(nt_r, em_r.outputs["Emission"], out_r, vis_r)
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = _finish_mesh(name, bm, [mat], col, lens_root); _anim_ap(o, g); return o
    bz_o = _torus("Hero_P12_XRay_LensBezel", m_bz, ((0.0012, 0.0022), (0.0024, 0.0036), (0.0054, 0.0036), (0.0064, 0.0016), (0.0064, -0.0046), (0.0012, -0.0046)))
    rg_o = _torus("Hero_P12_XRay_LensRing", m_rg, ((-0.0010, 0.0008), (-0.0004, 0.0020), (0.0012, 0.0020), (0.0018, 0.0006), (0.0018, -0.0012), (-0.0010, -0.0012))); rg_o.visible_glossy = rg_o.visible_diffuse = False
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, lpow, lsz, lspr in (("L_P12_XRayChamberKey", (cs * 0.20, -0.18, 0.24), (1.00, 0.88, 0.72), 1.20, 0.095, 92.0), ("L_P12_XRayChamberFill", (cs * 0.22, 0.20, -0.22), (0.80, 0.88, 1.00), 0.45, 0.120, 102.0)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(lspr)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = lens_root, Vector(lloc), False, True, True
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in g["ap_frs"]: ld.energy = lpow * ((0.40 + 0.60 * _bezel_w(float(fr), g)) if (vis[0] <= fr <= vis[1]) else 0.0); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"backdrop": ch_o, "cotton_facade": fac_o, "lens_bezel": bz_o, "lens_ring": rg_o, "chamber_lights": lights}

def _build_cotton_batting_and_webs(col: Any, lens_root: Any, stack_root: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Fluffy warm ivory batting (R->L parallax + pillow seam bands) + 210 40-seg C2 Bishop-frame silky cotton fibers."""
    cs, lr, r_bat, r_pf, tf, vis, y0, y1 = g["cam_side"], g["lens_r"], g["r_bat"], g["r_puff"], g["tf"], g["vis"], g["y_front"] - 0.055, g["y_p7"] + 0.620
    def _bat_mat(name: str, fg_rim: bool) -> bpy.types.Material:
        m, nt, out = _new_mat(name); bs, tc_s, ns1, sep = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ"))
        tc_s.object, ns1.inputs["Scale"].default_value, ns1.inputs["Detail"].default_value, ns1.inputs["Roughness"].default_value, ns1.inputs["Distortion"].default_value = stack_root, 68.0, 8.0, 0.68, 0.35; nt.links.new(tc_s.outputs["Object"], ns1.inputs["Vector"]); nt.links.new(tc_s.outputs["Object"], sep.inputs["Vector"])
        base_b, pp = _mix_c(nt, _noise_bump(nt, bs, tc_s.outputs["Object"], 360.0, 9.0, 0.15, 0.65, 0.00045), (0.78, 0.75, 0.70, 1.0), (0.95, 0.92, 0.86, 1.0)), _mn(nt, "PINGPONG", _mn(nt, "SUBTRACT", sep.outputs["Y"], g["y_front"]), 0.5 * g["p_thk"])
        nt.links.new(_mix_c(nt, _mr(nt, pp, 0.0, 0.014, 0.24, 0.0), base_b, (0.64, 0.59, 0.52, 1.0)), bs.inputs["Base Color"]); _set_bsdf(bs, Roughness=0.92, **{"Sheen Weight": 0.85, "Sheen Roughness": 0.50, "Subsurface Weight": 0.38, "Subsurface Scale": 0.006, "Subsurface Radius": IVORY_SSS_RAD, "Specular IOR Level": 0.08, "Emission Strength": 0.0})
        r_yz = _radial_yz(nt, lens_root, g, True); alpha = _mn(nt, "MULTIPLY", _mr(nt, ns1.outputs["Fac"], 0.50 if fg_rim else 0.48, 0.82 if fg_rim else 0.82, 0.0, 0.20 if fg_rim else 0.22), _mr(nt, r_yz, lr * 0.70, lr * 0.96, 0.0, 1.0) if fg_rim else _mr(nt, r_yz, 0.010, 0.024, 0.35, 1.0), True)
        _wire_clip(nt, _mix_trl(nt, bs.outputs["BSDF"], (0.94, 0.91, 0.85, 1.0), 0.28), out, lens_root, r_bat - 0.0025, r_bat, g, extra_a=alpha); return m
    m_bg, m_fg, bm_c, ny, nz = _bat_mat("Mat_P12_XRay_CottonBattingBack", False), _bat_mat("Mat_P12_XRay_CottonBattingEdge", True), bmesh.new(), 96, 20
    for li, (x_off, amp, mi) in enumerate(((-cs * 0.0156, 0.0012, 0), (-cs * 0.0128, 0.0015, 0), (-cs * 0.0098, 0.0014, 0), (cs * 0.0195, 0.0010, 1))):
        grid = [[bm_c.verts.new((x_off + amp * _fbm_soft(iy * 0.22, iz * 0.44, li * 1.9, li * 3.1), SA.lerp(y0, y1, iy / float(ny)), SA.lerp(-r_bat, r_bat, iz / float(nz)))) for iz in range(nz + 1)] for iy in range(ny + 1)]
        for iy in range(ny):
            for iz in range(nz): q = (grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1]); f = bm_c.faces.new(tuple(reversed(q)) if cs < 0 else q); f.smooth, f.material_index = True, mi
    bat_o = _finish_mesh("Hero_P12_XRay_BattingClouds", bm_c, [m_bg, m_fg], col, stack_root, recalc=False); SA.keyframe_visibility(bat_o, [vis], total_frames=tf)
    m_wb, nt_w, out_w = _new_mat("Mat_P12_XRay_FiberWeb"); bs_w = nt_w.nodes.new("ShaderNodeBsdfPrincipled"); _set_bsdf(bs_w, **{"Base Color": (0.94, 0.93, 0.90, 1.0), "Roughness": 0.96, "Sheen Weight": 0.90, "Subsurface Weight": 0.25, "Subsurface Scale": 0.002, "Subsurface Radius": IVORY_SSS_RAD, "Specular IOR Level": 0.02, "Emission Strength": 0.0})
    w_core = _mr(nt_w, _radial_yz(nt_w, lens_root, g, True), 0.0110, 0.0162, 1.0, 0.0)
    _wire_clip(nt_w, _mix_trl(nt_w, bs_w.outputs["BSDF"], (0.96, 0.95, 0.92, 1.0), 0.52), out_w, lens_root, r_pf - 0.0022, r_pf, g, extra_a=_mn(nt_w, "MULTIPLY", _mn(nt_w, "MULTIPLY", _mr(nt_w, _mn(nt_w, "POWER", _mn(nt_w, "MAXIMUM", _abs_ni(nt_w), 1e-4), 1.45, True), 0.06, 0.88, 0.02, 0.16), w_core, True), _bullet_window_keep(nt_w, lens_root, cs, 0.0006), True))
    bm_w, n_seg, n_sd, w_pts = bmesh.new(), 32, 6, []
    for k in range(135):
        yc, ang = SA.lerp(y0 + 0.012, y1 - 0.012, _h01(k, 1)), (0.28 + 1.35 * _h01(k, 4)) * (1.0 if _h01(k, 11) > 0.5 else -1.0)
        zc, xc, dy, dz = SA.lerp(-0.0155, 0.0155, _h01(k, 2)), -cs * (0.0065 + 0.0060 * _h01(k, 3)), math.cos(ang), math.sin(ang)
        ln, rad, f1, f2, f3 = 0.009 + 0.013 * _h01(k, 5), 0.45 * 0.45 * (0.000075 + 0.000075 * _h01(k, 6)), 3.1 + 4.7 * _h01(k, 8), 7.9 + 6.3 * _h01(k, 12), 14.3 + 9.1 * _h01(k, 13)
        p1, p2, p3, bw = 6.283 * _h01(k, 9), 6.283 * _h01(k, 10), 6.283 * _h01(k, 14), (0.0009 + 0.0016 * _h01(k, 7)) * (1.0 if _h01(k, 15) > 0.5 else -1.0)
        sp_raw = [Vector((xc + 0.0007 * (math.sin(f1 * u + p2) + 0.5 * math.cos(f2 * u - p3)), yc + dy * (ln * (u - 0.5)) - dz * wp, zc + dz * (ln * (u - 0.5)) + dy * wp)) for s in range(n_seg + 1) for u in (s / float(n_seg),) for wp in (bw * (0.55 * math.sin(f1 * u + p1) + 0.32 * math.cos(f2 * u + p2) + 0.18 * math.sin(f3 * u + p3) + 0.35 * (u - 0.5) * (u - 0.5)),)]
        w_pts.clear(); _append_tube_pts(w_pts, _smooth_spine(sp_raw, passes=1), rad, n_sd, t_min=0.01, t_pow=1.45, j_sd=k * 1.73); vs = [bm_w.verts.new(p) for p in w_pts]
        for s in range(n_seg):
            r0, r1 = s * n_sd, (s + 1) * n_sd
            for j in range(n_sd): bm_w.faces.new((vs[r0 + j], vs[r0 + (j + 1) % n_sd], vs[r1 + (j + 1) % n_sd], vs[r1 + j])).smooth = True
    web_o = _finish_mesh("Hero_P12_XRay_FiberWeb", bm_w, [m_wb], col, stack_root, recalc=False); SA.keyframe_visibility(web_o, [vis], total_frames=tf); return {"batting_clouds": bat_o, "fiber_web": web_o}
def _build_chamber_cotton_puffs(col: Any, lens_root: Any, stack_root: Any, C: Any, g: dict[str, Any]) -> bpy.types.Object:
    """Organic soft rounded billowing cotton batting puffs (Subsurf=2 + LayerWeight(Facing)^2.2 * 3D Noise edge feather)."""
    cs, r_pf, tf, vis, y0, y1, mats = g["cam_side"], g["r_puff"], g["tf"], g["vis"], g["y_front"] - 0.025, g["y_p7"] + 0.600, []
    for tag, c1, c2 in (("A", (0.78, 0.75, 0.70, 1.0), (0.95, 0.92, 0.86, 1.0)), ("B", (0.72, 0.68, 0.63, 1.0), (0.89, 0.86, 0.80, 1.0))):
        m, nt, out = _new_mat(f"Mat_P12_XRayCottonWall_{tag}"); bs, tc, ns_c, lw_c, geo_c = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeLayerWeight", "ShaderNodeNewGeometry")); tc.object, lw_c.inputs["Blend"].default_value, ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, ns_c.inputs["Roughness"].default_value, ns_c.inputs["Distortion"].default_value = stack_root, 0.50, 88.0, 8.0, 0.68, 0.45; nt.links.new(tc.outputs["Object"], ns_c.inputs["Vector"])
        nt.links.new(_mix_c(nt, _noise_bump(nt, bs, tc.outputs["Object"], 340.0, 8.0, 0.12, 0.58, 0.00042), c1, c2), bs.inputs["Base Color"]); _set_bsdf(bs, Roughness=0.92, **{"Sheen Weight": 0.85, "Subsurface Weight": 0.35, "Subsurface Scale": 0.005, "Subsurface Radius": IVORY_SSS_RAD, "Specular IOR Level": 0.08, "Emission Strength": 0.0})
        lw_fth = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "SUBTRACT", 1.0, lw_c.outputs["Facing"], True), 1e-4), 2.2, True); _wire_clip(nt, _mix_trl(nt, bs.outputs["BSDF"], (0.94, 0.91, 0.85, 1.0), 0.30), out, lens_root, r_pf - 0.0025, r_pf, g, extra_a=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, lw_fth, 0.05, 0.88, 0.0, 0.58), _mr(nt, ns_c.outputs["Fac"], 0.30, 0.76, 0.0, 1.0), True), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", 1.0, geo_c.outputs["Backfacing"], True), _bullet_window_keep(nt, lens_root, cs, 0.0006), True), True)); mats.append(m)
    n_tot, n_fg, nu, nv, stride = 128, 78, 6, 10, 70; s_frs = tuple(sorted({vis[0], vis[1], g["fx0"], g["fx1"]} | set(range(vis[0], vis[1] + 1, 10))))
    puffs = [((-cs * (0.0112 + 0.0046 * _h01(k, 2)), SA.lerp(y0, y1, (k - n_fg + 0.3 + 0.5 * _h01(k, 1)) / float(n_tot - n_fg)), (1.0 if k % 2 == 0 else -1.0) * (0.014 + 0.018 * _h01(k, 3)), 0.0036 + 0.0018 * _h01(k, 4), 0.011 + 0.010 * _h01(k, 5), 0.0068 + 0.0055 * _h01(k, 6), k * 2.13, k % 2, True) if k >= n_fg else (-cs * (0.0025 + 0.0095 * _h01(k, 2)) + cs * (0.0065 if _h01(k, 8) > 0.65 else 0.0), SA.lerp(y0, y1, (k + 0.3 + 0.5 * _h01(k, 1)) / float(n_fg)), (1.0 if k % 2 == 0 else -1.0) * (0.0205 + 0.0165 * _h01(k, 3)), 0.0048 + 0.0028 * _h01(k, 4), 0.011 + 0.012 * _h01(k, 5), 0.0058 + 0.0036 * _h01(k, 6), k * 2.13, k % 2, False)) for k in range(n_tot)]
    def _verts_at(fr: float) -> list[Vector]:
        by_loc, r_sn, out_v = _bul_y(C, fr, g) - _drift_y(fr, g), SNOW_BASE_R * _snow_scale(fr, g), []
        for xp, yp, zp, rx, ry, rz, sd, _mi, rear in puffs:
            w = SA.smoothstep(yp - 0.022, yp + 0.014, by_loc) * (1.0 - 0.25 * SA.smoothstep(yp + 0.014, yp + 0.060, by_loc)); dz_p = 0.0 if rear else (1.0 if zp >= 0.0 else -1.0) * (0.0030 + 0.32 * r_sn) * w * math.exp(-((abs(zp) - 0.019) / 0.016) ** 2.0)
            out_v.extend(_puff_pts((xp, yp + (0.0045 if rear else 0.0085) * w, zp + dz_p), rx, ry * (1.0 + 0.14 * w), rz, sd, nu, nv))
        return out_v
    bm = bmesh.new(); bvs = [bm.verts.new(c) for c in _verts_at(float(s_frs[0]))]
    for pi, p in enumerate(puffs): _add_puff_faces(bm, bvs, pi * stride, nu, nv, p[7])
    o = _finish_mesh("Hero_P12_XRay_CottonLayers", bm, mats, col, stack_root, recalc=True); sub_c = o.modifiers.new("CottonLayers_Subsurf", "SUBSURF"); sub_c.levels, sub_c.render_levels = 1, 1; o.shape_key_add(name="Basis", from_mix=False)
    for ki, fr in enumerate(s_frs[1:], start=1):
        sk = o.shape_key_add(name=f"Puff_{fr}", from_mix=False)
        for idx, c in enumerate(_verts_at(float(fr))): sk.data[idx].co = c
        for fm in sorted({s_frs[0], s_frs[ki - 1], fr, s_frs[ki + 1] if ki + 1 < len(s_frs) else fr, s_frs[-1]}): sk.value = 1.0 if fm == fr else 0.0; sk.keyframe_insert("value", frame=fm)
    SA.set_fcurve_interp(o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
def _build_snowball_and_wisps(col: Any, lens_root: Any, snow_root: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Soft feathered translucent cotton-cloud snowball (fth_pow=2.0, Noise 420/9/0.85, trl=0.34) + tucked gossamer fibers."""
    cs, back_s, r_pf, tf, vis = g["cam_side"], -g["cam_side"], g["r_puff"], g["tf"], g["vis"]
    def _tuft_mat(name: str, trl_f: float, ao_lo: float, fth_pow: float, n_lo: float, a_min: float, max_a: float, b_str: float, b_dist: float, sss_w: float, rear_fray: bool = False) -> bpy.types.Material:
        m, nt, out = _new_mat(name); bs, tc, ao, ns_a, ns_lo, ns_hi, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeAmbientOcclusion", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump"))
        tc.object, ao.only_local, ao.inputs["Distance"].default_value = snow_root, True, 0.008
        for nd, sc, det, rg, dst in ((ns_a, 420.0, 9.0, 0.68, 0.85), (ns_lo, 385.0, 10.0, 0.72, 0.95), (ns_hi, 840.0, 12.0, 0.78, 1.45)): nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value, nd.inputs["Distortion"].default_value = sc, det, rg, dst; nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
        fuzz_h = _mn(nt, "ADD", _mn(nt, "MULTIPLY", ns_lo.outputs["Fac"], 0.52), _mn(nt, "MULTIPLY", ns_hi.outputs["Fac"], 0.48), True); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist; nt.links.new(fuzz_h, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        nt.links.new(_mix_c(nt, fuzz_h, (0.85, 0.82, 0.77, 1.0), (0.99, 0.98, 0.94, 1.0)), ao.inputs["Color"]); nt.links.new(_mix_c(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, ao_lo, 1.0, False), "MULTIPLY"), bs.inputs["Base Color"]); _set_bsdf(bs, Roughness=0.98, **{"Sheen Weight": 0.98, "Sheen Roughness": 0.84, "Subsurface Weight": sss_w, "Subsurface Scale": 0.0028, "Subsurface Radius": IVORY_SSS_RAD, "Specular IOR Level": 0.015, "Emission Strength": 0.0})
        ang_f = _mr(nt, _mn(nt, "POWER", _mn(nt, "MAXIMUM", _abs_ni(nt), 1e-4), fth_pow, True), 0.05, 0.88, 0.0, 1.0)
        erode = _mr(nt, ns_a.outputs["Fac"], n_lo, 0.68, 0.0 if rear_fray else a_min, max_a)
        fth_a = _mn(nt, "MULTIPLY", ang_f, _mn(nt, "MAXIMUM", erode, _mr(nt, ang_f, 0.52, 0.96, 0.0, a_min)) if rear_fray else _mn(nt, "MULTIPLY", erode, _mr(nt, _radial_yz(nt, lens_root, g, True), 0.0120, 0.0165, 1.0, 0.0), True), True)
        if rear_fray: sep_r = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep_r.inputs["Vector"]); fth_a = _mn(nt, "MULTIPLY", fth_a, _mn(nt, "MAXIMUM", _mr(nt, sep_r.outputs["Y"], -0.0038, 0.0014, 0.0, 1.0), _mr(nt, ns_a.outputs["Fac"], 0.34, 0.68, 0.0, 1.0), True), True)
        _wire_clip(nt, _mix_trl(nt, bs.outputs["BSDF"], (0.98, 0.96, 0.92, 1.0), trl_f), out, lens_root, r_pf - 0.0020, r_pf, g, extra_a=_mn(nt, "MULTIPLY", fth_a, _bullet_window_keep(nt, lens_root, cs, 0.0006), True)); return m
    m_core, m_fib, bm_c = _tuft_mat("Mat_P12_SnowballCore", 0.34, 0.88, 2.00, 0.28, 0.08, 0.72, 0.54, 0.00032, 0.34, True), _tuft_mat("Mat_P12_SnowballFibers", 0.44, 0.90, 1.65, 0.26, 0.02, 0.20, 0.24, 0.00014, 0.22), bmesh.new()
    for sh, r_m, y_lo, y_hi in ((0, 1.00, -0.0004, 0.0062), (1, 1.12, -0.0002, 0.0067)):
        nu, nv = 22, 34; rgs_n = [[bm_c.verts.new((back_s * rr * math.cos(a), SA.lerp(y_lo, y_hi, u) + 0.00085 * u * _fbm_soft(math.cos(a) * 2.3, u * 2.6, math.sin(a) * 2.3, sh * 4.1), rr * math.sin(a))) for iv in range(nv) for a in (2.0 * math.pi * iv / nv,) for rr in (max(0.0003, 0.0049 * r_m * ((1.0 - u) ** 0.48) * (0.82 + 0.28 * math.sin(math.pi * min(1.0, u * 1.12))) * (0.72 + 0.34 * _fbm_soft(math.cos(a) * 1.8, u * 2.3, math.sin(a) * 1.8, sh * 2.7 + 1.3) + 0.16 * _fbm_soft(math.cos(a) * 4.2, u * 4.8, math.sin(a) * 4.2, sh * 5.9))),)] for iu in range(nu) for u in (iu / float(nu - 1),)]
        for iu in range(nu - 1):
            for iv in range(nv): qn = (rgs_n[iu][iv], rgs_n[iu + 1][iv], rgs_n[iu + 1][(iv + 1) % nv], rgs_n[iu][(iv + 1) % nv]); bm_c.faces.new(tuple(reversed(qn)) if back_s < 0 else qn).smooth = True
    for lp in range(30):
        rear_t, frac = (lp >= 16), _h01(lp, 2); ang = math.radians(SA.lerp(-78.0, 78.0, (lp - 16 + 0.4 * _h01(lp, 1)) / 14.0)) if rear_t else (2.0 * math.pi * (lp + 0.42 * _h01(lp, 1)) / 16.0)
        cy, cr_l, pr = (SA.lerp(-0.0034, 0.0014, frac), SA.lerp(0.0038, 0.0052, _h01(lp, 3)), 0.00105 + 0.00062 * _h01(lp, 4)) if rear_t else (SA.lerp(0.0008, 0.0055, frac), SA.lerp(0.0035, 0.0012, frac) * (0.86 + 0.22 * _h01(lp, 3)), 0.00125 + 0.00058 * _h01(lp, 4))
        _add_puff_capped(bm_c, (back_s * cr_l * math.cos(ang), cy, cr_l * math.sin(ang)), pr * (0.82 + 0.28 * _h01(lp, 5)), pr * (1.38 if rear_t else 1.28), pr * (0.84 + 0.28 * _h01(lp, 6)), lp * 3.7 + 1.1, nu=8, nv=14, mi=0)
    nu, nv = 16, 28; rgs_c = [[bm_c.verts.new((back_s * rr * math.cos(th), SA.lerp(0.0012, -0.0028 - 0.0016 * abs(_fbm_soft(v * 3.8, 0.7, 1.1, 4.3)), u) - 0.0009 * u * _fbm_soft(v * 4.4, u * 2.5, 0.5, 2.2), rr * math.sin(th))) for iv in range(nv) for v in (iv / float(nv - 1),) for th in (math.radians(SA.lerp(-70.0, 70.0, v)),) for rr in (SA.lerp(0.0048, 0.0059, math.sin(math.pi * min(1.0, u * 0.80 + 0.15))) * (0.68 + 0.38 * _fbm_soft(math.cos(th) * 2.4, u * 3.1, math.sin(th) * 2.4, 6.4) + 0.18 * _fbm_soft(math.cos(th) * 5.2, u * 5.6, math.sin(th) * 5.2, 2.1)),)] for iu in range(nu) for u in (iu / float(nu - 1),)]
    for iu in range(nu - 1):
        for iv in range(nv - 1): qc = (rgs_c[iu][iv], rgs_c[iu][iv + 1], rgs_c[iu + 1][iv + 1], rgs_c[iu + 1][iv]); bm_c.faces.new(tuple(reversed(qc)) if cs < 0 else qc).smooth = True
    snow_o = _finish_mesh("Hero_P12_XRay_Snowball", bm_c, [m_core], col, lens_root, recalc=False); sub = snow_o.modifiers.new("Snowball_Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 1; n_str, n_st, n_c = 52, 34, 6
    def _tangle_verts(stage: float) -> list[Vector]:
        pts: list[Vector] = []
        for s in range(n_str):
            on_n, th0 = (s < 26), (2.0 * math.pi * _h01(s, 1)) if (s < 26) else math.radians(SA.lerp(-72.0, 72.0, _h01(s, 1)))
            y_a, y_b, rb, tr = *((0.0050 + 0.0010 * stage, -0.0018 - 0.0010 * _h01(s, 11)) if on_n else (0.0018 + 0.0006 * stage, -0.0030 - 0.0020 * _h01(s, 12) - 0.0008 * stage)), (0.0040 if on_n else (0.0044 + 0.0011 * _h01(s, 2))) * (0.94 + 0.10 * stage), 0.45 * 0.45 * (0.000058 + 0.000062 * _h01(s, 3)) * (0.94 + 0.14 * stage)
            f1, f2, f3, p1, p2, p3 = 2.7 + 3.9 * _h01(s, 4), 6.9 + 5.7 * _h01(s, 5), 13.1 + 7.4 * _h01(s, 6), 6.283 * _h01(s, 7), 6.283 * _h01(s, 8), 6.283 * _h01(s, 9)
            sp_raw = [Vector((back_s * rr * math.cos(ang), SA.lerp(y_a, y_b, u) + 0.00045 * (math.sin(f1 * u + p1) + 0.45 * math.cos(f2 * u + p3)), rr * math.sin(ang))) for j in range(n_st + 1) for u in (j / float(n_st),) for ang in ((th0 + (0.42 if on_n else 0.28) * (0.58 * math.sin(f1 * u + p1) + 0.28 * math.cos(f2 * u + p2) + 0.18 * math.sin(f3 * u + p3))),) for rr in ((rb * (0.38 + 0.62 * math.sin(math.pi * min(1.0, u * 0.92 + 0.08))) * (0.92 + 0.14 * math.cos(f2 * u + p2) + 0.08 * math.sin(f3 * u + p3))) if on_n else (rb * (0.82 + (0.12 + 0.16 * _h01(s, 10)) * (u ** 1.35) + 0.12 * math.sin(f1 * u + p2) + 0.08 * math.cos(f3 * u + p3))),)]
            _append_tube_pts(pts, _smooth_spine(sp_raw, passes=1), tr, n_c, t_min=0.01, t_pow=1.45, j_sd=s * 2.31)
        return pts
    bm_s = bmesh.new(); v0 = [bm_s.verts.new(p) for p in _tangle_verts(0.0)]; str_v = (n_st + 1) * n_c
    for s in range(n_str):
        for j in range(n_st):
            r0, r1 = s * str_v + j * n_c, s * str_v + (j + 1) * n_c
            for k in range(n_c): bm_s.faces.new((v0[r0 + k], v0[r0 + (k + 1) % n_c], v0[r1 + (k + 1) % n_c], v0[r1 + k])).smooth = True
    fib_o = _finish_mesh("Hero_P12_SnowballFibers", bm_s, [m_fib], col, lens_root, recalc=False); fib_o.shape_key_add(name="Basis", from_mix=False); sk_m, sk_d = fib_o.shape_key_add(name="MidTangle", from_mix=False), fib_o.shape_key_add(name="HeavyWad", from_mix=False)
    for idx, (pm, pd) in enumerate(zip(_tangle_verts(0.50), _tangle_verts(1.00))): sk_m.data[idx].co, sk_d.data[idx].co = pm, pd
    for fr in sorted(set(list(range(vis[0], vis[1] + 1, 4)) + [vis[0], g["fx0"], g["fx1"], vis[1]])):
        sc, gr = _snow_scale(float(fr), g), _snow_growth(float(fr), g); [setattr(o, "scale", Vector((sc, sc, sc))) or o.keyframe_insert("scale", frame=fr) for o in (snow_o, fib_o)]
        sk_m.value, sk_d.value = (2.0 * gr if gr <= 0.5 else 2.0 * (1.0 - gr)), max(0.0, 2.0 * gr - 1.0); sk_m.keyframe_insert("value", frame=fr); sk_d.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp((snow_o, fib_o, fib_o.data.shape_keys), "BEZIER", handle_type="AUTO_CLAMPED"); [SA.keyframe_visibility(o, [vis], total_frames=tf) for o in (snow_o, fib_o)]
    m_wp, nt_p, out_p = _new_mat("Mat_P12_TornCottonWisp"); bs_p, lw_p = nt_p.nodes.new("ShaderNodeBsdfPrincipled"), nt_p.nodes.new("ShaderNodeLayerWeight"); lw_p.inputs["Blend"].default_value = 0.45
    _set_bsdf(bs_p, **{"Base Color": (0.92, 0.89, 0.84, 1.0), "Roughness": 0.98, "Sheen Weight": 0.95, "Subsurface Weight": 0.18, "Subsurface Scale": 0.0020, "Subsurface Radius": IVORY_SSS_RAD, "Specular IOR Level": 0.02, "Emission Strength": 0.0})
    _wire_clip(nt_p, _mix_trl(nt_p, bs_p.outputs["BSDF"], (0.97, 0.95, 0.90, 1.0), 0.46), out_p, lens_root, r_pf - 0.0025, r_pf - 0.0005, g, extra_a=_mn(nt_p, "MULTIPLY", _mr(nt_p, lw_p.outputs["Facing"], 0.0, 1.0, 0.20, 0.04), _bullet_window_keep(nt_p, lens_root, cs, 0.0006), True)); w_meshes: list[bpy.types.Mesh] = []
    for var in range(12):
        bm_p, n_br = bmesh.new(), (2 if var % 3 == 0 else 1)
        for br in range(n_br):
            ln, wd = (0.0040 + 0.0055 * _h01(var, 1 + br * 7)) * (1.0 if br == 0 else 0.48), 0.28 * (0.00010 + 0.00016 * _h01(var, 2 + br * 7)) * (1.0 if br == 0 else 0.65)
            f1, f2, f3, p1, p2, p3 = 2.3 + 4.9 * _h01(var, 3 + br * 7), 6.7 + 6.1 * _h01(var, 4 + br * 7), 12.9 + 8.3 * _h01(var, 5 + br * 7), 6.283 * _h01(var, 6 + br * 7), 6.283 * _h01(var, 8 + br * 7), 6.283 * _h01(var, 9 + br * 7)
            ax, az, curve_z, prev = 0.0006 + 0.0012 * _h01(var, 10 + br * 7), 0.0005 + 0.0016 * _h01(var, 11 + br * 7), (0.0014 if _h01(var, 12 + br) > 0.5 else -0.0014) * (0.4 + 0.8 * _h01(var, 13)), None
            for j, cp in enumerate(_smooth_spine([Vector((ax * (0.55 * math.sin(f1 * u + p1) + 0.35 * math.cos(f2 * u + p2)) + (0.0007 * u if br else 0.0), (u - 0.5) * ln, az * (0.50 * math.cos(f1 * u + p2) + 0.32 * math.sin(f2 * u + p3) + 0.18 * math.cos(f3 * u + p1)) + curve_z * (u - 0.45) ** 2 + (0.0011 * u * (1.0 if var % 2 else -1.0) if br else 0.0))) for j in range(21) for u in (j / 20.0,)], passes=1)):
                u = j / 20.0; tap = (max(0.0, math.sin(math.pi * u)) ** 1.35) * (0.50 + 0.72 * abs(math.sin(u * 9.7 + var * 1.9 + br))); va, vb = bm_p.verts.new((cp.x, cp.y, cp.z - wd * tap)), bm_p.verts.new((cp.x + wd * 0.45 * tap, cp.y, cp.z + wd * tap))
                if prev is not None: bm_p.faces.new((prev[0], prev[1], vb, va)).smooth = True
                prev = (va, vb)
        me_p = bpy.data.meshes.new(f"P12_TornCottonWisp_{var}_Mesh"); me_p.materials.append(m_wp); bm_p.normal_update(); bm_p.to_mesh(me_p); bm_p.free(); w_meshes.append(me_p)
    wisps, w_frs = [], list(range(vis[0], vis[1] + 1, 3))
    for k in range(24):
        o = bpy.data.objects.new(f"Hero_P12_CottonWisp_{k + 1:02d}", w_meshes[k % 12]); o.parent, o.visible_shadow = lens_root, False; col.objects.link(o)
        dur, sgn_z, spd_y, swirl, off = 19.0 + 17.0 * _h01(k, 1), (1.0 if _h01(k, 11) > 0.5 else -1.0), 0.036 + 0.034 * _h01(k, 4), (0.9 + 1.8 * _h01(k, 5)) * (1.0 if _h01(k, 12) > 0.5 else -1.0), _h01(k, 2)
        z_base, z_drift, rot0 = 0.0045 + 0.0110 * (_h01(k, 7) ** 1.25), (0.006 * (_h01(k, 8) - 0.42)), (0.95 * (_h01(k, 9) - 0.5), 6.283 * _h01(k, 10), 1.35 * (_h01(k, 13) - 0.5))
        for fr in w_frs:
            u = ((float(fr) - vis[0] + off * dur) % dur) / dur; s = math.sin(math.pi * u) * _bezel_w(float(fr), g) * (0.58 + 0.58 * _h01(k, 6))
            o.location, o.rotation_euler, o.scale = Vector((back_s * (0.0018 + 0.0085 * _h01(k, 3) + 0.004 * u), 0.0065 - spd_y * u, sgn_z * z_base + z_drift * u)), Euler((rot0[0] + 0.45 * swirl * u, rot0[1] + 0.9 * u, rot0[2] - 0.30 * sgn_z * u), "XYZ"), Vector((s, s * (0.85 + 0.65 * u), s)); o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "LINEAR"); SA.keyframe_visibility(o, [vis], total_frames=tf); wisps.append(o)
    return {"core": snow_o, "snowball": snow_o, "fibers": fib_o, "cotton_wisps": wisps, "friction_sparks": wisps}

def build_xray_snowball(scene: Any, col: Any, C: Any, gun_info: Any = None, bullet_obj: Any = None) -> dict[str, Any]:
    """Build Beat 4B +X cotton X-ray chamber, percale facade, opaque fibrous snowball & organic torn cotton wisps."""
    _ = (gun_info, bullet_obj); g = _cfg(C); tf, vis = g["tf"], g["vis"]
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    facade_root, stack_root, lens_root, snow_root = (bpy.data.objects.new(n, None) for n in ("Hero_P12_XRayFacadeRoot", "Hero_P12_XRayStackRoot", "Hero_P12_XRayLensRoot", "Hero_P12_SnowballRoot"))
    facade_root.location, stack_root.location, lens_root.empty_display_type, lens_root.empty_display_size = Vector((0.0, 0.0, g["z_line"])), Vector((0.0, 0.0, g["z_line"])), "PLAIN_AXES", 0.025
    [setattr(rt, "hide_render", True) or setattr(rt, "hide_viewport", True) or col.objects.link(rt) for rt in (facade_root, stack_root, lens_root, snow_root)]
    for fr in sorted(set([1, max(1, vis[0] - 1)] + list(range(vis[0], vis[1] + 1)) + [min(tf, vis[1] + 1), tf])):
        lens_root.location = _lens_pos(C, float(fr), g); lens_root.keyframe_insert("location", frame=fr)
        if vis[0] <= fr <= vis[1]: stack_root.location = Vector((0.0, _drift_y(float(fr), g), g["z_line"])); stack_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lens_root, "CONSTANT", frames=[max(1, vis[0] - 1), vis[1]]); SA.set_fcurve_interp(stack_root, "LINEAR")
    spin_rad, prev_y = 0.0, _bul_y(C, float(vis[0]), g)
    for fr in range(vis[0], vis[1] + 1):
        by = _bul_y(C, float(fr), g); dy = by - prev_y; prev_y = by; spin_rad += (dy * (2.0 * math.pi / 0.14)) if (fr > vis[0] and abs(dy) < 0.5) else 0.0
        snow_root.location, snow_root.rotation_euler = _lens_pos(C, float(fr), g), Euler((0.0, spin_rad, 0.0), "XYZ"); snow_root.keyframe_insert("location", frame=fr); snow_root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(snow_root, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"lens_root": lens_root, "stack_root": stack_root, "snowball_root": snow_root, "cotton_layers": _build_chamber_cotton_puffs(col, lens_root, stack_root, C, g), **_build_lens_housing_and_lights(col, lens_root, facade_root, g), **_build_cotton_batting_and_webs(col, lens_root, stack_root, g), **_build_snowball_and_wisps(col, lens_root, snow_root, g)}
