"""p12_pillows_stack.py — S3-12 QA5 Tactile Woven Pillows, High Tags, Feather Corridor & 9mm Climax Bulge (<= 350L)."""
from __future__ import annotations
import math, os, sys; from pathlib import Path; from typing import Any
import bmesh, bpy; from mathutils import Euler, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
_PALETTE = (((0.86, 0.85, 0.82, 1.0), (0.14, 0.18, 0.28, 1.0), False), ((0.88, 0.87, 0.84, 1.0), (0.24, 0.30, 0.28, 1.0), True), ((0.85, 0.84, 0.81, 1.0), (0.34, 0.30, 0.26, 1.0), False), ((0.87, 0.86, 0.84, 1.0), (0.16, 0.20, 0.30, 1.0), True), ((0.85, 0.84, 0.82, 1.0), (0.28, 0.26, 0.23, 1.0), False), ((0.88, 0.87, 0.85, 1.0), (0.18, 0.20, 0.24, 1.0), True), ((0.86, 0.85, 0.82, 1.0), (0.30, 0.18, 0.18, 1.0), False))
_REST_JITTER = ((0.008, -0.007, 0.002, -0.002, 0.0015), (-0.004, 0.001, -0.011, 0.009, 0.0075), (-0.009, 0.008, 0.012, -0.010, -0.008), (-0.014, 0.015, -0.009, -0.011, 0.007), (-0.019, 0.022, 0.010, 0.0095, -0.0075), (-0.024, 0.028, -0.008, 0.007, 0.006), (0.0, 0.0, 0.0, 0.0, 0.0))
def _h01(a: int, b: int) -> float: x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF; x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any: nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, const_f: tuple[int, ...] = ()) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    if const_f: SA.set_fcurve_interp(nt, "CONSTANT", frames=const_f)
def _kf_xform(obj: Any, fr: int, loc: Vector, rot: Euler, sc: Vector) -> None: obj.location, obj.rotation_euler, obj.scale = loc, rot, sc; [obj.keyframe_insert(p, frame=fr) for p in ("location", "rotation_euler", "scale")]
def _load_cotton_pbr() -> dict[str, Path]:
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))); roots = (_EP_PBR, ec / "textures_ph", cc0_assets.DEFAULT_CACHE_DIR / "textures_ph", Path("/tmp/studio_cc0_cache/textures_ph"), Path("/mnt/studio_cache/cc0/textures_ph"), ec / "textures_acg", cc0_assets.DEFAULT_CACHE_DIR / "textures_acg", Path("/tmp/studio_cc0_cache/textures_acg"))
    for name in ("rough_linen_2k", "cotton_jersey_2k", "Fabric003_2K-JPG"):
        for r in roots:
            if not (d := r / name).is_dir(): continue
            maps = {k: fp for fp in sorted(d.iterdir()) if fp.suffix.lower() in (".jpg", ".jpeg", ".png") for k in (("albedo",) if any(t in fp.name.lower() for t in ("_diff", "_color", "_albedo")) else ("roughness",) if "_rough" in fp.name.lower() else ("normal",) if ("_nor_gl" in fp.name.lower() or "_normalgl" in fp.name.lower()) else ("ao",) if "_ao" in fp.name.lower() else ())}
            if "albedo" in maps and "normal" in maps: return maps
    for fn, args in ((cc0_assets.fetch_polyhaven_pbr, ("rough_linen", "2k")), (cc0_assets.fetch_polyhaven_pbr, ("cotton_jersey", "2k")), (cc0_assets.fetch_ambientcg_pbr, ("Fabric003", "2K-JPG"))):
        try:
            if (got := fn(*args)): return got
        except Exception: pass
    return {}
def _wire_xray_cut(nt: Any, surf: Any, out: Any, sep_x: Any, x_cfg: tuple[list[tuple[int, float]], tuple[int, ...], int]) -> None:
    v_x = nt.nodes.new("ShaderNodeValue"); v_x.name = "XRayCut"; _kf_sock(v_x.outputs[0], x_cfg[0], nt, x_cfg[1])
    geom, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    side_m = _mr(nt, sep_x, 0.018, 0.032, 1.0, 0.0) if x_cfg[2] < 0 else _mr(nt, sep_x, -0.032, -0.018, 0.0, 1.0)
    nt.links.new(_mn(nt, "MULTIPLY", v_x.outputs[0], _mn(nt, "MAXIMUM", side_m, _mn(nt, "MAXIMUM", geom.outputs["Backfacing"], lp.outputs["Is Shadow Ray"], True), True), True), mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _build_cotton_mat(name: str, tint: tuple[float, ...], maps: dict[str, Path], striped: bool, local_obj: Any, dz_hit: float, sc_keys: list[tuple[int, float]], climax_back: bool, xray_cfg: Any, single_tear: bool = False, sc_back_keys: list[tuple[int, float]] | None = None, warm_scorch: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping"); tc.object = local_obj; mp.inputs["Scale"].default_value = (8.5, 7.2, 1.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(fp: Path, nc: bool) -> Any:
        tx, im = n("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True); im.colorspace_settings.name = "Non-Color" if nc else "sRGB"; tx.image = im; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    if "albedo" in maps: bw = n("ShaderNodeRGBToBW"); nt.links.new(_img(maps["albedo"], False), bw.inputs["Color"]); col_s: Any = _mix_c(nt, 1.0, _mr(nt, bw.outputs["Val"], 0.25, 0.90, 0.89, 1.04), tint, "MULTIPLY")
    else: col_s = tint
    if "ao" in maps: col_s = _mix_c(nt, 0.18, col_s, _img(maps["ao"], True), "MULTIPLY")
    wx, wy = n("ShaderNodeTexWave"), n("ShaderNodeTexWave")
    for wv, dr in ((wx, "X"), (wy, "Y")): wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", dr, 230.0, 0.4; nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
    weave_h = _mn(nt, "ADD", _mn(nt, "MULTIPLY", wx.outputs["Fac"], 0.5), _mn(nt, "MULTIPLY", wy.outputs["Fac"], 0.5), True); col_s = _mix_c(nt, 1.0, col_s, _mr(nt, weave_h, 0.0, 1.0, 0.90, 1.04), "MULTIPLY")
    if striped: wav = n("ShaderNodeTexWave"); wav.wave_type, wav.bands_direction, wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value = "BANDS", "X", 22.0, 0.28; nt.links.new(tc.outputs["UV"], wav.inputs["Vector"]); col_s = _mix_c(nt, _mr(nt, wav.outputs["Fac"], 0.44, 0.68, 0.0, 0.065), col_s, (0.76, 0.75, 0.72, 1.0))
    sep, ns = n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexNoise"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 72.0, 6.0; dz = _mn(nt, "SUBTRACT", sep.outputs["Z"], dz_hit)
    r_jit = _mn(nt, "ADD", _mn(nt, "SQRT", _mn(nt, "MAXIMUM", _mn(nt, "ADD", _mn(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), _mn(nt, "MULTIPLY", dz, dz)), 1e-8)), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.0055))
    v_sc = n("ShaderNodeValue"); v_sc.name = "ScorchMask"; _kf_sock(v_sc.outputs[0], sc_keys, nt)
    if sc_back_keys is not None:
        v_sb = n("ShaderNodeValue"); v_sb.name = "ScorchMaskBack"; _kf_sock(v_sb.outputs[0], sc_back_keys, nt)
        sc_fac = _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", v_sc.outputs[0], _mr(nt, sep.outputs["Y"], -0.022, -0.004, 1.0, 0.0), True), _mn(nt, "MULTIPLY", v_sb.outputs[0], _mr(nt, sep.outputs["Y"], 0.004, 0.022, 0.0, 1.0), True), True)
    else: sc_fac = _mn(nt, "MULTIPLY", v_sc.outputs[0], _mr(nt, sep.outputs["Y"], 0.012, 0.032, 0.0, 1.0) if climax_back else _mr(nt, _mn(nt, "ABSOLUTE", sep.outputs["Y"]), 0.008, 0.020, 0.0, 1.0), True)
    rings = ((0.012, 0.050, 0.34, (0.30, 0.22, 0.16, 1.0)), (0.006, 0.024, 0.68, (0.14, 0.095, 0.065, 1.0)), (0.003, 0.011, 0.88, (0.042, 0.032, 0.026, 1.0))) if climax_back else (((0.011, 0.024, 0.52, (0.28, 0.22, 0.18, 1.0)), (0.0055, 0.012, 0.86, (0.14, 0.11, 0.09, 1.0))) if warm_scorch else ((0.0095, 0.014, 0.88, (0.042, 0.030, 0.022, 1.0)), (0.0055, 0.0098, 0.99, (0.005, 0.005, 0.006, 1.0))))
    for r0, r1, f_m, c_v in rings: col_s = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, r_jit, r0, r1, f_m, 0.0), sc_fac, True), col_s, c_v)
    nt.links.new(col_s, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, _img(maps["roughness"], True), 0.0, 1.0, 0.88, 0.96) if "roughness" in maps else _mr(nt, weave_h, 0.0, 1.0, 0.96, 0.88), bsdf.inputs["Roughness"])
    bm_wv, bm_cr, n_cr = n("ShaderNodeBump"), n("ShaderNodeBump"), n("ShaderNodeTexNoise"); bm_wv.inputs["Strength"].default_value, bm_wv.inputs["Distance"].default_value = 0.36, 0.00055; nt.links.new(weave_h, bm_wv.inputs["Height"])
    bm_cr.inputs["Strength"].default_value, bm_cr.inputs["Distance"].default_value = 0.16, 0.0018; n_cr.inputs["Scale"].default_value, n_cr.inputs["Detail"].default_value = 11.0, 5.0; nt.links.new(tc.outputs["Object"], n_cr.inputs["Vector"]); nt.links.new(n_cr.outputs["Fac"], bm_cr.inputs["Height"])
    if "normal" in maps: nm = n("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.95; nt.links.new(_img(maps["normal"], True), nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bm_wv.inputs["Normal"])
    nt.links.new(bm_wv.outputs["Normal"], bm_cr.inputs["Normal"]); nt.links.new(bm_cr.outputs["Normal"], bsdf.inputs["Normal"])
    for k, val in (("Specular IOR Level", 0.06), ("Sheen Weight", 0.56), ("Sheen Roughness", 0.56), ("Subsurface Weight", 0.05), ("Subsurface Scale", 0.008)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = val
    if not climax_back and not warm_scorch:
        hm = _mn(nt, "SUBTRACT", 1.0, _mn(nt, "MULTIPLY", _mr(nt, r_jit, 0.008, 0.014, 1.0, 0.0), sc_fac, True), True)
        for k, sc0 in (("Sheen Weight", 0.56), ("Specular IOR Level", 0.06)):
            if k in bsdf.inputs: nt.links.new(_mn(nt, "MULTIPLY", sc0, hm, True), bsdf.inputs[k])
    if xray_cfg is None: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    _wire_xray_cut(nt, bsdf.outputs["BSDF"], out, sep.outputs["X"], xray_cfg); return mat
def _build_piping_mat(name: str, rgba: tuple[float, ...], local_obj: Any, xray_cfg: Any) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new; out, bsdf = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"); bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = rgba, 0.86
    for k, v in (("Sheen Weight", 0.46), ("Specular IOR Level", 0.16)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if xray_cfg is None: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    tc, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"); tc.object = local_obj; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); _wire_xray_cut(nt, bsdf.outputs["BSDF"], out, sep.outputs["X"], xray_cfg); return mat
def _make_plush_pillow_mesh(name: str, half_x: float, half_z: float, thk: float, seed: int, compressed: bool, col: Any, dz_hit: float = 0.0, add_pierce: bool = False, add_front_dimple: bool = False, bulge_target_local_y: float | None = None, puff_front: bool = False, puff_back: bool = False, hand_grip: bool = False) -> bpy.types.Object:
    """Subsurf(2/3) plush hotel pillow: organic gusset folds, inter-pillow squish, hand-grip pinch & 9mm climax bulge."""
    is_bg = bulge_target_local_y is not None; hi = add_pierce or add_front_dimple or is_bg; nx, nz, bm = (64 if is_bg else (44 if hi else 32)), (56 if is_bg else (38 if hi else 26)), bmesh.new()
    uv_l, ph1, ph2, ph3, r_pip = bm.loops.layers.uv.verify(), _h01(seed, 1) * 6.283, _h01(seed, 2) * 6.283, _h01(seed, 3) * 6.283, 0.0036
    pw_s, pw_d, hz_b = (3.2 if compressed else 2.20), (0.38 if compressed else 0.48), half_z - r_pip - 0.001
    hx_in, hz_in = (half_x - r_pip - 0.001) * (0.985 + 0.03 * _h01(seed, 7) if compressed and not is_bg else 1.0), hz_b; vc = SA.clamp(dz_hit / max(0.05, hz_in), -0.85, 0.85)
    us_g = [(u0 - 0.22 * math.sin(math.pi * u0)) if is_bg else u0 for ix in range(nx + 1) for u0 in (-1.0 + 2.0 * ix / nx,)]
    vs_g = [(v0 - 0.36 * (v0 - vc) * math.exp(-(((v0 - vc) / 0.20) ** 2.0)) * SA.smoothstep(1.0, 0.96, abs(v0))) if is_bg else v0 for iz in range(nz + 1) for v0 in (-1.0 + 2.0 * iz / nz,)]
    def _pt(u: float, v: float, side: float) -> Vector:
        au, av, em = abs(u), abs(v), max(abs(u), abs(v)); sp_p, rc_k = (3.8, 0.80) if compressed else (3.6, 0.72); sp = (au ** sp_p + av ** sp_p) ** (1.0 / sp_p); rc = 1.0 - rc_k * (1.0 - (em / sp if sp > 1e-6 else 1.0))
        belly = 1.0 + (0.036 if compressed else 0.022) * max(0.0, -v) * (1.0 - 0.35 * av) - 0.020 * max(0.0, v) * (1.0 - 0.25 * av)
        x = hx_in * u * rc * belly * (1.0 + (0.022 * math.sin(2.1 * u + ph1) * (au * av) if compressed else 0.0))
        z_raw = hz_in * v * rc * (1.0 + (0.016 * math.cos(2.3 * u + ph2) * (au * av) if compressed else 0.0)); z = (z_raw * (1.0 - 0.045 * SA.smoothstep(-0.76, -1.0, v))) if (compressed and v < -0.76) else z_raw
        dome = ((max(0.0, 1.0 - min(1.0, au) ** pw_s) * max(0.0, 1.0 - min(1.0, av) ** pw_s)) ** pw_d * (1.0 - 0.14 * ((au * av) ** 2.2))) if compressed else ((max(0.0, 1.0 - min(1.0, au) ** 2.8) * max(0.0, 1.0 - min(1.0, av) ** 2.8)) ** 0.44); thk_s = thk * (1.07 if ((side < 0.0 and puff_front) or (side > 0.0 and puff_back)) else 1.0)
        wr = ((0.0032 * math.sin(1.9 * math.pi * u + ph1) * math.cos(1.7 * math.pi * v + ph2) + 0.0020 * math.cos(3.1 * u - 2.3 * v + ph3) + 0.0026 * math.sin(11.0 * u + 8.0 * v + ph1) * math.cos(6.5 * u - 9.5 * v + ph2) * SA.smoothstep(0.62, 0.90, em) * (1.0 - SA.smoothstep(0.95, 1.0, em)) + 0.0034 * math.sin(2.2 * math.pi * v + ph3 + 0.9 * side) * SA.smoothstep(0.35, 0.82, au) * (1.0 - SA.smoothstep(0.88, 1.0, au)) + 0.0024 * math.cos(2.6 * math.pi * u + ph2 - 0.7 * side) * (1.0 - av * av)) if compressed else (0.0040 * math.sin(1.8 * math.pi * u + ph1) * math.cos(1.5 * math.pi * v + ph2) + 0.0028 * math.cos(3.4 * u - 2.6 * v + ph3) + 0.0032 * math.sin(9.5 * u + 7.5 * v + ph1) * math.cos(6.0 * u - 8.5 * v + ph2) * SA.smoothstep(0.55, 0.88, em) * (1.0 - SA.smoothstep(0.95, 1.0, em)) + 0.0024 * math.cos(2.4 * math.pi * v + ph3) * (1.0 - au * au))) * (0.28 + 0.72 * dome)
        if hi and ((is_bg and side > 0.0) or (add_front_dimple and side < 0.0) or add_pierce): wr *= SA.smoothstep(0.024, 0.088, math.hypot(x, z - dz_hit))
        pinch = 0.0
        if hand_grip:
            az_e = math.exp(-((z / 0.052) ** 2.0)) * (1.0 - SA.smoothstep(0.072, 0.096, abs(z)))
            rad_w = 0.0046 * math.sin(5.8 * math.atan2(z, max(0.015, half_x - abs(x))) + 0.5 * side) * math.exp(-(((half_x - abs(x)) / 0.135) ** 1.6)) * SA.smoothstep(0.028, 0.085, math.hypot(x, z - dz_hit)) * (0.35 + 0.65 * dome)
            pinch = (-0.013 * math.exp(-(((abs(x) - (half_x - 0.030)) / 0.028) ** 2.0)) * (1.0 + 0.20 * math.cos(z * 165.0)) + 0.0044 * math.exp(-(((abs(x) - (half_x - 0.074)) / 0.034) ** 2.0))) * az_e + rad_w
            x -= (0.0045 if u > 0.0 else (-0.0045 if u < 0.0 else 0.0)) * az_e * SA.smoothstep(0.75, 1.0, au)
        y_sm = 0.0018 * (math.sin(3.4 * math.pi * u + ph2) * (1.0 - au * au) + math.cos(3.0 * math.pi * v + ph3) * (1.0 - av * av)); crn = SA.smoothstep(0.54, 0.92, au * av) * (1.0 - SA.smoothstep(0.96, 1.0, em)); tuck = (-(0.0022 * SA.smoothstep(0.86, 0.985, em) * (1.0 - SA.smoothstep(0.985, 1.0, em))) - 0.0044 * crn * (0.58 + 0.42 * math.cos(5.5 * (au - av) + ph3))) if compressed else (-(0.0018 * SA.smoothstep(0.84, 0.985, em) * (1.0 - SA.smoothstep(0.985, 1.0, em))) - 0.0038 * crn * (0.60 + 0.40 * math.cos(5.0 * (au - av) + ph3)))
        return Vector((x, y_sm * (1.0 - dome) + side * max(0.0, min(0.5 * thk_s + (0.0045 if hand_grip else 0.0006), 0.5 * thk_s * dome + wr + tuck + pinch)), z))
    fg = [[bm.verts.new(_pt(us_g[ix], vs_g[iz], -1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    bg = [[fg[iz][ix] if (ix in (0, nx) or iz in (0, nz)) else bm.verts.new(_pt(us_g[ix], vs_g[iz], 1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        v0, v1 = 0.5 * (vs_g[iz] + 1.0), 0.5 * (vs_g[iz + 1] + 1.0)
        for ix in range(nx):
            u0, u1 = 0.5 * (us_g[ix] + 1.0), 0.5 * (us_g[ix + 1] + 1.0); uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            ff = bm.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix])); fb = bm.faces.new((bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1], bg[iz][ix + 1])); ff.smooth = fb.smooth = True; ff.material_index = fb.material_index = 0
            for lp, uv in zip(ff.loops, uvs): lp[uv_l].uv = uv
            for lp, uv in zip(fb.loops, (uvs[0], uvs[3], uvs[2], uvs[1])): lp[uv_l].uv = uv
    perim = [fg[0][ix] for ix in range(nx)] + [fg[iz][nx] for iz in range(nz)] + [fg[nz][ix] for ix in range(nx, 0, -1)] + [fg[iz][0] for iz in range(nz, 0, -1)]; np_v, n_tub, rings, y_ax = len(perim), 8, [], Vector((0.0, 1.0, 0.0))
    for i, vp in enumerate(perim):
        tv = (perim[(i + 1) % np_v].co - perim[(i - 1) % np_v].co).normalized(); on = Vector((tv.z, 0.0, -tv.x)).normalized(); on = -on if on.dot(Vector((vp.co.x, 0.0, vp.co.z))) < 0.0 else on; rp = r_pip * (1.0 + 0.06 * math.sin(0.85 * i + ph1))
        rings.append([bm.verts.new(vp.co + on * (rp * math.cos(a)) + y_ax * (rp * math.sin(a))) for k in range(n_tub) for a in (2.0 * math.pi * k / n_tub,)])
    for i in range(np_v):
        jn = (i + 1) % np_v
        for k in range(n_tub): fp = bm.faces.new((rings[i][k], rings[jn][k], rings[jn][(k + 1) % n_tub], rings[i][(k + 1) % n_tub])); fp.smooth, fp.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"{name}_Mesh")
    for k in (0, 1): me.materials.append(bpy.data.materials.get(f"_TmpPil{k}") or bpy.data.materials.new(f"_TmpPil{k}"))
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); obj = bpy.data.objects.new(name, me); col.objects.link(obj)
    if hi: obj.shape_key_add(name="Basis", from_mix=False)
    if add_pierce:
        sk_in, sk_ex = obj.shape_key_add(name="PierceEntry", from_mix=False), obj.shape_key_add(name="PierceExit", from_mix=False)
        for idx, v in enumerate(me.vertices):
            dx, dz = v.co.x, v.co.z - dz_hit; r, ang = math.hypot(dx, dz), math.atan2(dz, dx)
            if v.co.y < -0.003: g_in = math.exp(-((r / 0.036) ** 2.0)); rad = -0.0055 * g_in if r > 1e-4 else 0.0; dy = 0.030 * g_in + 0.0026 * math.cos(6.0 * ang) * SA.smoothstep(0.011, 0.026, r) * (1.0 - SA.smoothstep(0.038, 0.062, r)); sk_in.data[idx].co = Vector((v.co.x + (dx / max(1e-4, r)) * rad, v.co.y + dy, v.co.z + (dz / max(1e-4, r)) * rad)); sk_ex.data[idx].co = v.co.copy()
            elif v.co.y > 0.003: g_out = math.exp(-((r / 0.045) ** 2.0)); rad = 0.011 * g_out if r > 1e-4 else 0.0; dy = 0.042 * g_out * (1.0 + 0.16 * math.cos(5.0 * ang + 0.3)) - 0.015 * math.exp(-((r / 0.010) ** 2.0)); sk_ex.data[idx].co = Vector((v.co.x + (dx / max(1e-4, r)) * rad, v.co.y + dy, v.co.z + (dz / max(1e-4, r)) * rad)); sk_in.data[idx].co = v.co.copy()
            else: sk_in.data[idx].co = sk_ex.data[idx].co = v.co.copy()
    if add_front_dimple:
        sk = obj.shape_key_add(name="FrontEntryDimple", from_mix=False)
        for idx, v in enumerate(me.vertices):
            if v.co.y >= -0.002: sk.data[idx].co = v.co.copy(); continue
            dx, dz = v.co.x, v.co.z - dz_hit; r, ang = math.hypot(dx, dz), math.atan2(dz, dx); env = SA.smoothstep(0.002, 0.014, -v.co.y)
            dy = (0.024 * math.exp(-((r / 0.032) ** 2.0)) - 0.0038 * math.exp(-(((r - 0.038) / 0.014) ** 2.0)) + 0.0018 * math.cos(6.0 * ang + 0.2) * SA.smoothstep(0.014, 0.030, r) * (1.0 - SA.smoothstep(0.044, 0.068, r))) * env; pull = -0.0032 * SA.smoothstep(0.008, 0.024, r) * math.exp(-((r / 0.056) ** 2.0)) * env
            sk.data[idx].co = Vector((v.co.x + (dx / max(1e-4, r)) * pull, v.co.y + dy, v.co.z + (dz / max(1e-4, r)) * pull))
    if is_bg:
        sk = obj.shape_key_add(name="Bulge_Stop", from_mix=False); sk.slider_max = 1.25; sk_r = obj.shape_key_add(name="Bulge_Ripple", from_mix=False); sk_r.slider_min, sk_r.slider_max = -1.0, 1.0; dz_c = dz_hit + 0.0035
        vn = min((v for v in me.vertices if v.co.y > 0.012), key=lambda v: math.hypot(v.co.x, v.co.z - dz_c)); r0 = math.hypot(vn.co.x, vn.co.z - dz_c)
        _gt = lambda rr: math.exp(-((rr / 0.062) ** 2.05)) * (1.0 - SA.smoothstep(0.068, 0.125, rr))
        _nh = lambda rr: 0.0072 * math.exp(-((rr / 0.046) ** 2.0)) + 0.0044 * math.exp(-((rr / 0.022) ** 2.4))
        push = min(0.044, max(0.030, ((bulge_target_local_y - 0.010 - float(vn.co.y)) - _nh(r0)) / max(0.82, _gt(r0))))
        for idx, v in enumerate(me.vertices):
            if v.co.y <= 0.002: sk.data[idx].co = sk_r.data[idx].co = v.co.copy(); continue
            dx, dz = v.co.x, v.co.z - dz_c; r, ang = math.hypot(dx, dz), math.atan2(dz, dx); env = SA.smoothstep(0.002, 0.016, v.co.y)
            star = (0.0020 * (0.72 * math.cos(8.0 * ang + 0.28) + 0.28 * math.cos(12.0 * ang + 0.56))) * SA.smoothstep(0.014, 0.030, r) * (1.0 - SA.smoothstep(0.068, 0.118, r)); pull = -0.0042 * SA.smoothstep(0.014, 0.032, r) * math.exp(-((r / 0.082) ** 2.0)) * env
            sk.data[idx].co = Vector((v.co.x + (dx / max(1e-4, r)) * pull, v.co.y + (push * _gt(r) + _nh(r) + star) * env, v.co.z + (dz / max(1e-4, r)) * pull)); sk_r.data[idx].co = Vector((v.co.x, v.co.y + 0.0038 * math.sin(2.0 * math.pi * (r - 0.022) / 0.046) * SA.smoothstep(0.018, 0.034, r) * (1.0 - SA.smoothstep(0.072, 0.120, r)) * env, v.co.z))
    sub = obj.modifiers.new("Subsurf_Plush", "SUBSURF"); sub.levels, sub.render_levels = 1, 1; return obj
def _make_barbed_feather_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Physically V-notched down feather (9-10 deep barb splits/side + 0.5mm translucent base quill + curved down fluff)."""
    bm, ns, i_v0 = bmesh.new(), 36, 6; uv_l = bm.loops.layers.uv.verify(); length, max_w, bend = 0.048 + 0.022 * _h01(seed, 1), 0.012 + 0.006 * _h01(seed, 2), 0.010 + 0.008 * _h01(seed, 3); ql, qr, vl, vr, us, cl, cr = [], [], [], [], [], [], []
    for i in range(ns + 1):
        u = i / float(ns); us.append(u); y, za, xs, qw, tw = (u - 0.44) * length, bend * math.sin(math.pi * u), 0.0032 * math.sin(2.0 * math.pi * u + seed), 0.00025 * (1.0 - 0.68 * u), 0.28 * math.sin(math.pi * u + 0.7 * seed); ct, st = math.cos(tw), math.sin(tw)
        ql.append(bm.verts.new((xs - qw * ct, y, za + 0.0002 - qw * st))); qr.append(bm.verts.new((xs + qw * ct, y, za + 0.0002 + qw * st)))
        if i < i_v0: vl.append(None); vr.append(None); cl.append(0.0); cr.append(0.0); continue
        un = (i - i_v0) / float(ns - i_v0); ve = (max(0.0, math.sin(math.pi * un)) ** 0.65) * (0.85 + 0.25 * SA.smoothstep(0.0, 0.35, un)); nl, nr = (7 <= i <= 33 and i % 3 == 1), (8 <= i <= 34 and i % 3 == 2)
        c_l, c_r = ((0.16 + 0.16 * _h01(seed + i, 4)) if nl else (0.86 + 0.28 * _h01(seed + i, 5))), ((0.16 + 0.16 * _h01(seed + i, 6)) if nr else (0.86 + 0.28 * _h01(seed + i, 7))); wl, wr, cup = max_w * ve * c_l, max_w * ve * c_r, 0.0022 * ve
        vl.append(bm.verts.new((xs - (qw + wl) * ct, y - (0.0032 if nl else 0.0014) * ve, za - cup - wl * st + 0.0016 * ve * math.sin(1.7 * i + seed)))); vr.append(bm.verts.new((xs + (qw + wr) * ct, y - (0.0032 if nr else 0.0014) * ve, za - cup * 0.9 + wr * st + 0.0016 * ve * math.cos(1.6 * i + seed)))); cl.append(max(0.18, min(1.0, c_l))); cr.append(max(0.18, min(1.0, c_r)))
    for i in range(ns):
        u0, u1 = us[i], us[i + 1]; f = bm.faces.new((ql[i], qr[i], qr[i + 1], ql[i + 1])); f.smooth = True
        for lp, uv in zip(f.loops, ((-0.035, u0), (0.035, u0), (0.035, u1), (-0.035, u1))): lp[uv_l].uv = uv
        if i >= i_v0:
            for verts, uvs in (((vl[i], ql[i], ql[i + 1], vl[i + 1]), ((-cl[i], u0), (-0.035, u0), (-0.035, u1), (-cl[i + 1], u1))), ((qr[i], vr[i], vr[i + 1], qr[i + 1]), ((0.035, u0), (cr[i], u0), (cr[i + 1], u1), (0.035, u1)))):
                fv = bm.faces.new(verts); fv.smooth = True
                for lp, uv in zip(fv.loops, uvs): lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(name); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me
def _build_feather_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_P12_DownFeather"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, trl, mix_f, tr, mix_a, lp, tc, sep, ns, nsp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeTexNoise"))
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"]); nt.links.new(tc.outputs["UV"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], nsp.inputs["Vector"]); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, nsp.inputs["Scale"].default_value, nsp.inputs["Detail"].default_value = 12.0, 5.0, 6.0, 3.0
    ax = _mn(nt, "ABSOLUTE", sep.outputs["X"]); bsdf.inputs["Roughness"].default_value = 0.78; nt.links.new(_mix_c(nt, _mr(nt, ax, 0.06, 0.85, 0.0, 1.0), (0.88, 0.86, 0.82, 1.0), (0.84, 0.82, 0.78, 1.0)), bsdf.inputs["Base Color"])
    for k, v in (("Subsurface Weight", 0.0), ("Sheen Weight", 0.48), ("Specular IOR Level", 0.10), ("Emission Strength", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    trl.inputs["Color"].default_value, mix_f.inputs["Fac"].default_value = (0.88, 0.86, 0.82, 1.0), 0.34; nt.links.new(bsdf.outputs["BSDF"], mix_f.inputs[1]); nt.links.new(trl.outputs["BSDF"], mix_f.inputs[2])
    comb = _mr(nt, _mn(nt, "SINE", _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", _mn(nt, "MULTIPLY", sep.outputs["Y"], 16.0), _mn(nt, "MULTIPLY", ax, 5.2)), 6.283)), -0.25, 0.45, 0.0, 1.0); fray = _mr(nt, _mn(nt, "ADD", ax, _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.34)), 0.34, 0.92, 1.0, 0.0); tip = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], 0.14, 0.24, 0.0, 1.0), _mr(nt, sep.outputs["Y"], 0.78, 0.99, 1.0, 0.0), True)
    al = _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", _mr(nt, ax, 0.022, 0.055, 0.86, 0.0), _mr(nt, sep.outputs["Y"], 0.80, 0.98, 1.0, 0.0), True), _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", comb, _mr(nt, nsp.outputs["Fac"], 0.25, 0.50, 0.30, 1.0), True), fray, True), tip, True), True)
    nt.links.new(_mn(nt, "MULTIPLY", al, _mn(nt, "SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"], True), True), mix_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(mix_f.outputs["Shader"], mix_a.inputs[2]); nt.links.new(mix_a.outputs["Shader"], out.inputs["Surface"]); return mat
def _build_frayed_tuft(name: str, parent: Any, loc: Vector, d: float, col: Any, f_hit: int, f_h0: int, f_h1: int, tf: int, scale_mul: float = 1.0, pop_in: bool = True, dense_plug: bool = False) -> bpy.types.Object:
    bm, n_str = bmesh.new(), (24 if dense_plug else 14); uv_l = bm.loops.layers.uv.verify()
    for k in range(n_str):
        ang = 2.0 * math.pi * k / n_str + 0.28 * (_h01(k + 70, 1) - 0.5); r0 = ((0.0020 if k % 2 == 0 else 0.0055) + 0.0045 * _h01(k + 70, 2)) if dense_plug else (0.0055 + 0.003 * _h01(k + 70, 2)); ln = (0.015 if dense_plug else (0.018 if d > 0 else 0.011)) + 0.014 * _h01(k + 70, 3); w0, fl, ca, sa = (0.0044 if dense_plug else 0.0030) + (0.0026 if dense_plug else 0.0020) * _h01(k + 70, 4), (0.005 if (dense_plug and math.sin(ang) > 0.15) else 0.009) + (0.004 if (dense_plug and math.sin(ang) > 0.15) else 0.012) * _h01(k + 70, 5), math.cos(ang), math.sin(ang); tx, tz, prev = -sa, ca, None
        for j in range(5):
            u = j / 4.0; rr, ww = r0 + fl * (u ** 0.85), w0 * math.sin(math.pi * max(0.06, min(0.95, 0.15 + 0.85 * u)))
            cx, cy, cz = rr * ca + 0.0024 * math.sin(4.0 * u + k) * tx, d * ln * (u ** 0.9), rr * sa + 0.0024 * math.sin(4.0 * u + k) * tz
            if dense_plug and cz > 0.0105: cz = 0.0105
            vl, vr = bm.verts.new((cx - ww * tx, cy, min(0.0105, cz - ww * tz) if dense_plug else (cz - ww * tz))), bm.verts.new((cx + ww * tx, cy, min(0.0105, cz + ww * tz) if dense_plug else (cz + ww * tz)))
            if prev is not None:
                f = bm.faces.new((prev[0], prev[1], vr, vl)); f.smooth, f.material_index = True, 0
                for lp, uv in zip(f.loops, ((0.0, (j - 1) / 4.0), (1.0, (j - 1) / 4.0), (1.0, u), (0.0, u))): lp[uv_l].uv = uv
            prev = (vl, vr)
    if dense_plug:
        for c, (ctr, rad) in enumerate([(Vector((0.0, d * 0.0055, 0.0)), 0.0122)] + [(Vector((0.0072 * math.cos(a), d * (0.0036 + 0.0048 * _h01(c + 90, 1)), 0.0072 * math.sin(a))), 0.0076 + 0.0024 * _h01(c + 90, 2)) for c in range(6) for a in (2.0 * math.pi * c / 6.0 + 0.35,)]):
            vs = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)["verts"]
            for v in vs: dp = 1.0 + 0.24 * math.sin(175.0 * v.co.x + 1.3 * c) * math.cos(165.0 * v.co.z - 1.1 * c); v.co = ctr + Vector((v.co.x * dp, v.co.y * 0.82 * dp, v.co.z * dp)); v.co.z = min(v.co.z, 0.0110)
            for f in {f for v in vs for f in v.link_faces}: f.smooth, f.material_index = True, 1
    mat = bpy.data.materials.new(f"Mat_{name}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, trl, mf, tr, ma, lp, tc, sep, ns = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, trl.inputs["Color"].default_value, mf.inputs["Fac"].default_value = (0.90, 0.89, 0.86, 1.0) if dense_plug else (0.86, 0.85, 0.82, 1.0), 0.94 if dense_plug else 0.92, (0.86, 0.84, 0.80, 1.0), 0.24
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.56 if dense_plug else 0.50
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"]); nt.links.new(tc.outputs["UV"], ns.inputs["Vector"]); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 22.0, 5.0; nt.links.new(bsdf.outputs["BSDF"], mf.inputs[1]); nt.links.new(trl.outputs["BSDF"], mf.inputs[2])
    edge = _mr(nt, _mn(nt, "ADD", _mn(nt, "ABSOLUTE", _mn(nt, "SUBTRACT", sep.outputs["X"], 0.5)), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.30)), 0.22, 0.50, 1.0, 0.0)
    nt.links.new(_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", edge, _mr(nt, sep.outputs["Y"], 0.55, 1.0, 1.0, 0.0), True), _mn(nt, "SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"], True), True), ma.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ma.inputs[1]); nt.links.new(mf.outputs["Shader"], ma.inputs[2]); nt.links.new(ma.outputs["Shader"], out.inputs["Surface"])
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    if dense_plug:
        mc = bpy.data.materials.new(f"Mat_{name}_Core"); mc.use_nodes = True; nc = mc.node_tree; nc.nodes.clear(); nn = nc.nodes.new; oc, bc, tc2, mfc, tcc, nsc, bmc = (nn(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        bc.inputs["Base Color"].default_value, bc.inputs["Roughness"].default_value, tc2.inputs["Color"].default_value, mfc.inputs["Fac"].default_value = (0.91, 0.90, 0.87, 1.0), 0.94, (0.88, 0.86, 0.82, 1.0), 0.20; nsc.inputs["Scale"].default_value, nsc.inputs["Detail"].default_value, bmc.inputs["Strength"].default_value, bmc.inputs["Distance"].default_value = 85.0, 6.0, 0.28, 0.0012; [setattr(bc.inputs[k], "default_value", v) for k, v in (("Sheen Weight", 0.58), ("Specular IOR Level", 0.05), ("Subsurface Weight", 0.08)) if k in bc.inputs]
        nc.links.new(tcc.outputs["Object"], nsc.inputs["Vector"]); nc.links.new(nsc.outputs["Fac"], bmc.inputs["Height"]); nc.links.new(bmc.outputs["Normal"], bc.inputs["Normal"]); nc.links.new(bc.outputs["BSDF"], mfc.inputs[1]); nc.links.new(tc2.outputs["BSDF"], mfc.inputs[2]); nc.links.new(mfc.outputs["Shader"], oc.inputs["Surface"]); me.materials.append(mc)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent, obj.location, obj.visible_shadow = parent, loc, False; col.objects.link(obj)
    if pop_in:
        for fr, sc in ((f_hit - 1, 0.04), (f_hit, 0.38), (f_hit + 3, 1.05), (f_hit + 9, 1.0), (f_h0, 1.0), (f_h1, 0.04)): obj.scale = Vector((sc * scale_mul,) * 3); obj.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED")
    else: obj.scale = Vector((scale_mul,) * 3)
    SA.keyframe_visibility(obj, [(f_hit, f_h1)], total_frames=tf); return obj
def _wire_cloud(mat: Any, obj: Any, rgba: tuple[float, ...], pw: float, n_sc: float, w_k: list[tuple[int, float]], op_k: list[tuple[int, float]], zf: tuple[float, float, float] | None = None) -> None:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tr, mx, mx_bf, lp, lw, geo, tc, sep, n4 = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeNewGeometry", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = rgba, 0.94, 0.45; n4.noise_dimensions, n4.inputs["Scale"].default_value, n4.inputs["Detail"].default_value, tc.object = "4D", n_sc, 6.0, obj
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n4.inputs["Vector"]); _kf_sock(n4.inputs["W"], w_k, nt); v_op = n("ShaderNodeValue"); _kf_sock(v_op.outputs[0], op_k, nt)
    core = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1e-4), pw, True)
    if zf: core = _mn(nt, "MULTIPLY", core, _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Z"], 0.0, zf[0], 0.0, 1.0), _mr(nt, sep.outputs["Z"], zf[1], zf[2], 1.0, 0.0), True), True)
    nt.links.new(_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, _mn(nt, "MULTIPLY", _mr(nt, n4.outputs["Fac"], 0.36, 0.76, 0.0, 1.0), v_op.outputs[0], True), True), _mn(nt, "SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"], True), True), mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2]); nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); nt.links.new(mx_bf.outputs["Shader"], out.inputs["Surface"])
def _loft_cloud(name: str, mat: Any, rings: list[list[Any]], loc: Vector, col: Any) -> bpy.types.Object:
    bm = bmesh.new(); r_v = [[bm.verts.new(p) for p in rg] for rg in rings]; nr = len(r_v[0]); [setattr(bm.faces.new((r_v[i][k], r_v[i][(k + 1) % nr], r_v[i + 1][(k + 1) % nr], r_v[i + 1][k])), "smooth", True) for i in range(len(r_v) - 1) for k in range(nr)]
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, False; col.objects.link(obj); return obj
def _build_wispy_puff(name: str, loc: Vector, col: Any, f_h: int, f_r: int, tf: int, d: float) -> bpy.types.Object:
    mat, nr = bpy.data.materials.new(f"Mat_{name}"), 16; rings = [[(r * math.cos(a), d * (u * 0.090), r * math.sin(a)) for k in range(nr) for a in (2.0 * math.pi * k / nr,) for r in ((0.008 + 0.052 * math.sin(math.pi * max(0.04, min(0.96, u))) * (0.85 + 0.22 * math.sin(5.0 * a + 4.0 * u))),)] for i in range(11) for u in (i / 10.0,)]
    obj = _loft_cloud(name, mat, rings, loc, col); _wire_cloud(mat, obj, (0.86, 0.85, 0.82, 1.0), 2.5, 22.0, [(f_h, 0.0), (f_h + 72, 2.8), (f_r + 12, 0.0)], [(1, 0.0), (f_h - 1, 0.0), (f_h + 5, 0.26), (f_h + 38, 0.14), (f_h + 74, 0.0), (f_r - 12, 0.0), (f_r, 0.16), (f_r + 12, 0.0)])
    for fr, sc, dy in ((f_h, 0.20, 0.0), (f_h + 12, 1.05, 0.025 * d), (f_h + 52, 1.75, 0.072 * d), (f_h + 76, 2.00, 0.090 * d), (f_r - 10, 1.40, 0.042 * d), (f_r + 10, 0.20, 0.0)): obj.location, obj.scale = loc + Vector((0.0, dy, 0.0)), Vector((sc, sc, sc)); obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(f_h, f_h + 76), (f_r - 12, f_r + 12)], total_frames=tf); return obj
def _build_entry_crease_puff(col: Any, y_front: float, z_line: float, f0: int, f1: int, tf: int) -> bpy.types.Object:
    mat, nr = bpy.data.materials.new("Mat_P12_Stack1EntryPuff"), 18; rings = [[(r * math.cos(a), -0.018 * u, r * math.sin(a)) for k in range(nr) for a in (2.0 * math.pi * k / nr,) for r in ((0.009 + 0.034 * math.sin(math.pi * max(0.05, min(0.95, u))) * (0.88 + 0.16 * math.sin(6.0 * a + 3.0 * u))),)] for i in range(9) for u in (i / 8.0,)]
    obj = _loft_cloud("Hero_P12_Stack1_EntryPuff", mat, rings, Vector((0.0, y_front - 0.004, z_line)), col); _wire_cloud(mat, obj, (0.86, 0.85, 0.82, 1.0), 2.5, 34.0, [(f0, 0.0), (f1, 1.2)], [(1, 0.0), (f0 - 1, 0.0), (f0 + 4, 0.18), (f1, 0.24), (f1 + 1, 0.0)])
    for fr, sc in ((f0, 0.35), (f0 + 4, 0.78), (f1, 1.15)): obj.scale = Vector((sc, sc, sc)); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf); return obj
def _build_smoke_curl(col: Any, y_stop: float, z_line: float, f0: int, f1: int, tf: int) -> bpy.types.Object:
    mat, nr = bpy.data.materials.new("Mat_P12_StopSmokeCurl"), 16; rings = [[(-0.022 * u + 0.011 * math.sin(5.2 * u) * (u ** 0.8) + (0.0035 + 0.0095 * (u ** 0.85)) * math.cos(a), -0.005 * u + 0.006 * math.cos(4.0 * u) * u + (0.0035 + 0.0095 * (u ** 0.85)) * math.sin(a), u * 0.155) for k in range(nr) for a in (2.0 * math.pi * k / nr,)] for i in range(29) for u in (i / 28.0,)]
    obj = _loft_cloud("Hero_P12_StopSmokeCurl", mat, rings, Vector((0.0, y_stop - 0.001, z_line + 0.002)), col); _wire_cloud(mat, obj, (0.82, 0.83, 0.85, 1.0), 2.4, 46.0, [(f0, 0.0), (f1, 4.2)], [(1, 0.0), (f0 - 1, 0.0), (f0 + 10, 0.26), (f1 - 10, 0.22), (f1, 0.0)], (0.020, 0.095, 0.155)); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf); return obj
def _add_corner_tags(idx: int, parent: Any, col: Any, m_tag: Any, m_num: Any, vis_w: list[tuple[int, int]], z_tag: float, tf: int) -> list[Any]:
    out: list[Any] = []; is_t7 = (idx == 6); z_t = z_tag + (0.024 if is_t7 else 0.0); x_pip = max((abs(v.co.x) for v in parent.data.vertices if abs(v.co.z - z_t) < 0.018), default=0.245)
    w_t, h_t, y_off, f_sz, dx_o, rz_m = (0.052, 0.044, 0.018, 0.030, 0.0060, -0.56) if is_t7 else (0.030, 0.036, 0.0, 0.024, 0.0020, 0.0)
    for sgn, suf in ((1.0, "R"), (-1.0, "L")):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); [setattr(v, "co", Vector((v.co.x * 0.0042, v.co.y * w_t + y_off, v.co.z * h_t))) for v in bm.verts]
        me = bpy.data.meshes.new(f"TagTab_{idx + 1}_{suf}_Mesh"); me.materials.append(m_tag); bm.to_mesh(me); bm.free(); tab = bpy.data.objects.new(f"Hero_P12_CornerTag_{idx + 1}_{suf}", me); tab.parent, tab.location, tab.rotation_euler = parent, Vector((sgn * (x_pip + dx_o), 0.0, z_t)), Euler((0.0, 0.0, sgn * rz_m), "XYZ"); col.objects.link(tab)
        fc = bpy.data.curves.new(f"TagNum_{idx + 1}_{suf}_Curve", type="FONT"); fc.materials.append(m_num); fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.align_x, fc.align_y = str(idx + 1), f_sz, 0.0005, 0.00018, "CENTER", "CENTER"; num = bpy.data.objects.new(f"Hero_P12_TagNum_{idx + 1}_{suf}", fc); num.parent, num.location, num.rotation_euler = tab, Vector((sgn * 0.0025, y_off, 0.0)), Euler((0.5 * math.pi, 0.0, sgn * 0.5 * math.pi), "XYZ"); col.objects.link(num)
        for o in (tab, num): SA.keyframe_visibility(o, vis_w, total_frames=tf); out.append(o)
    return out
def build_pillows_and_feathers(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build QA5 Tactile Woven Pillows, High Tags, Face-Safe Feather Corridor, Collinear 7-Stack & 9mm Climax Bulge."""
    _ = scene; tf, fps, n_pil = int(getattr(C, "TOTAL_FRAMES", 1440)), float(getattr(C, "FPS", 60.0)), int(getattr(C, "N_PILLOWS", 7))
    half_x, half_z, thk = float(getattr(C, "PILLOW_HALF_X", 0.255)), float(getattr(C, "PILLOW_HALF_Z", 0.250)), float(getattr(C, "PILLOW_THICK", 0.115))
    z_line, y_single, z_single, z_stk_ctr, y_front, y_stop = float(getattr(C, "Z_LINE", 1.175)), float(getattr(C, "Y_SINGLE_PILLOW", 0.780)), 1.080, float(getattr(C, "Z_STACK_CENTER", 0.970)), float(getattr(C, "Y_STACK_FRONT", 0.255)), float(getattr(C, "Y_BULLET_STOP", 1.123))
    xray_side, drop_f, drop_pos, ev, beats, maps = int(getattr(C, "XRAY_CAM_SIDE", -1)), int(getattr(C, "STACK_DROP_FRAME", 1260)), Vector(getattr(C, "STACK_FLOOR_DROP_POS", (0.88, 0.32, 0.14))), dict(getattr(C, "EV", {})), dict(getattr(C, "BEATS", {})), _load_cotton_pbr()
    f_p1_in, f_p1, f_rw0, f_rw1, f_ent, f_stp = 262, int(ev.get("pillow1_hit", 296)), int(ev.get("rewind_start", 382)), int(ev.get("rewind_end", 460)), int(ev.get("stack_entry", 704)), int(ev.get("bullet_stop", 1098))
    b1b_0, b1c_1, b2_1 = int(beats.get("1B_BED_PANIC_SINGLE", (79, 204))[0]), int(beats.get("1C_PILLOW_EXIT_HEAD", (205, 378))[1]), int(beats.get("2_REWIND_TRACK", (379, 468))[1])
    b3_0, (b4a_0, b4a_1), (b4b_0, b4b_1), (b6a_0, b6a_1), (b6c_0, b6c_1) = int(beats.get("3_SEVEN_PILLOW_STACK", (469, 618))[0]), map(int, beats.get("4A_SHOT2_BULLET_CAM", (619, 696))), map(int, beats.get("4B_XRAY_SNOWBALL", (697, 936))), map(int, beats.get("6A_STARE_BULGE", (1141, 1212))), map(int, beats.get("6C_DUVET_SLEEP", (1285, tf)))
    # 1) Single Pillow (Beat 1B-2): Front entry dimple+hole+tuft+puff @ f262, rear exit bulge+hole+jet @ f296
    dz_s = z_line - z_single; single = _make_plush_pillow_mesh("Hero_P12_SinglePillow", half_x, min(half_z, 0.225), 0.155, 11, False, col, dz_hit=dz_s, add_pierce=True, hand_grip=True)
    single.data.materials[0] = _build_cotton_mat("Mat_P12_SingleCotton", (0.76, 0.74, 0.70, 1.0), maps, False, single, dz_s, [(1, 0.0), (f_p1_in - 1, 0.0), (f_p1_in + 1, 1.0), (418, 1.0), (426, 0.0), (tf, 0.0)], False, None, single_tear=True, sc_back_keys=[(1, 0.0), (f_p1 - 1, 0.0), (f_p1 + 1, 1.0), (410, 1.0), (420, 0.0), (tf, 0.0)])
    single.data.materials[1] = _build_piping_mat("Mat_P12_SinglePiping", (0.18, 0.22, 0.30, 1.0), single, None)
    p_hold, sk_in, sk_ex = Vector((0.0, y_single, z_single)), single.data.shape_keys.key_blocks["PierceEntry"], single.data.shape_keys.key_blocks["PierceExit"]
    for fr in sorted(set(list(range(b1b_0, b2_1 + 1, 4)) + list(range(f_p1_in - 2, f_p1_in + 8)) + list(range(f_p1 - 2, f_p1 + 16)) + [b1b_0, b1c_1, f_rw0, 410, 418, 420, 426, b2_1])):
        ff = float(fr)
        if fr < f_p1_in: t_h = (ff - b1b_0) / fps; loc, rot, sc, d_in, d_ex = p_hold + Vector((0.0, 0.0, 0.0018 * math.sin(6.5 * t_h))), Euler((0.010 * math.sin(4.2 * t_h), 0.0, 0.008 * math.cos(3.8 * t_h)), "XYZ"), Vector((1.0, 1.0, 1.0)), 0.0, 0.0
        elif fr < f_p1: k_in = SA.smoothstep(float(f_p1_in), float(f_p1_in + 8), ff); loc, rot, sc, d_in, d_ex = p_hold + Vector((0.0, 0.008 * k_in, -0.002 * k_in)), Euler((0.024 * k_in, 0.0, 0.0), "XYZ"), Vector((1.0 + 0.008 * k_in, 1.0 - 0.032 * k_in, 1.0)), SA.smoothstep(float(f_p1_in) - 1.5, float(f_p1_in) + 1.5, ff), 0.0
        elif fr <= b1c_1: k = SA.recoil_impulse(ff - f_p1, peak_frame=4.0, settle_frames=16.0, back_overshoot=0.18); loc, rot, sc, d_in, d_ex = p_hold + Vector((0.0, 0.036 * k, -0.008 * k)), Euler((0.105 * k, 0.0, 0.0), "XYZ"), Vector((1.0 + 0.02 * max(0.0, k), 1.0 - 0.08 * max(0.0, k), 1.0)), 1.0, SA.smoothstep(float(f_p1) - 1.5, float(f_p1) + 1.5, ff)
        else: loc, rot, sc, d_in, d_ex = p_hold, Euler((0.0, 0.0, 0.0), "XYZ"), Vector((1.0, 1.0, 1.0)), 1.0 - SA.smootherstep(418.0, 426.0, ff), 1.0 - SA.smootherstep(410.0, 420.0, ff)
        _kf_xform(single, fr, loc, rot, sc); sk_in.value, sk_ex.value = d_in, d_ex; sk_in.keyframe_insert("value", frame=fr); sk_ex.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp((single, single.data.shape_keys), "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler", "scale", 'key_blocks["PierceEntry"].value', 'key_blocks["PierceExit"].value')); SA.keyframe_visibility(single, [(b1b_0, b2_1)], total_frames=tf)
    y_sf = min((v.co.y for v in single.data.vertices if math.hypot(v.co.x, v.co.z - dz_s) < 0.025), default=-0.072); y_sb = max((v.co.y for v in single.data.vertices if math.hypot(v.co.x, v.co.z - dz_s) < 0.025), default=0.072)
    tufts = [_build_frayed_tuft("Hero_P12_SingleTuft_Entry", single, Vector((0.0, y_sf, dz_s)), -1.0, col, f_p1_in, 418, 426, tf), _build_frayed_tuft("Hero_P12_SingleTuft_Exit", single, Vector((0.0, y_sb, dz_s)), 1.0, col, f_p1, 410, 420, tf)]
    # 2) Entry/Exit Puffs + 48 Barbed Down Feathers (Strict Beat 1C Cam-to-Face 3D Exclusion Corridor f296..378!)
    puffs = [_build_wispy_puff("Hero_P12_HitPuff_Entry", Vector((0.0, y_single + y_sf, z_line)), col, f_p1_in, 422, tf, -1.0), _build_wispy_puff("Hero_P12_HitPuff_Exit", Vector((0.0, y_single + y_sb, z_line)), col, f_p1, 416, tf, 1.0)]
    m_fth = _build_feather_mat(); f_meshes = [_make_barbed_feather_mesh(f"P12_FeatherVar_{k}", 40 + k * 11, m_fth) for k in range(4)]
    b_root = bpy.data.objects.new("Root_P12_FeatherBurst", None); b_root.hide_render = b_root.hide_viewport = True; col.objects.link(b_root)
    cam1, cam2, face_pt = Vector((1.34, 0.20, 1.28)), (Vector(C.camera_pose_tuple(342.0)[0]) if hasattr(C, "camera_pose_tuple") else Vector((1.41, 0.44, 1.26))), Vector((0.0, 1.18, 1.24))
    _cseg = lambda p, a, b: a + (b - a) * SA.clamp((p - a).dot(b - a) / max(1e-9, (b - a).length_squared), 0.0, 1.0)
    b_frs = sorted(set(list(range(f_p1, b1c_1 + 1, 4)) + [f_p1, f_p1 + 1, f_p1 + 2, 330, 342, 358, 360, b1c_1, f_rw0] + list(range(f_rw0 + 6, f_rw1 + 1, 6)) + [f_rw1 - 4, f_rw1]))
    t_pk = (b1c_1 - f_p1) / fps; bt_fn = lambda fr: ((fr - f_p1) / fps) if fr <= b1c_1 else (t_pk * (1.0 - SA.smootherstep(float(f_rw0), float(f_rw1 - 2), float(fr)))); b_fths = []
    for k in range(48):
        o = bpy.data.objects.new(f"Hero_P12_BurstFeather_{k + 1:02d}", f_meshes[k % 4]); o.parent, o.visible_shadow = b_root, False; col.objects.link(o)
        is_bk, az = (k % 10 == 0), 2.0 * math.pi * _h01(k + 100, 1); rad = 0.035 + 0.125 * (_h01(k + 100, 2) ** 0.72)
        vx, vy, vz, y0 = math.cos(az) * rad * 3.8, (-1.0 if is_bk else 1.0) * (0.28 + 0.42 * _h01(k + 100, 3)), math.sin(az) * rad * 2.9, y_single + (-0.070 if is_bk else 0.070)
        ph, rx0, ry0, rz0, s0 = _h01(k, 5) * 6.283, _h01(k, 6) * 3.14, _h01(k, 7) * 3.14, _h01(k, 8) * 3.14, 0.74 + 0.44 * _h01(k, 9); hd_c, hd_c2, r_hd, r_hd2 = Vector((-0.033, 1.045, 1.034)), Vector((-0.015, 1.200, 1.110)), 0.235, 0.220
        for fr in b_frs:
            tt = bt_fn(fr); dr, fl, sv = (1.0 - math.exp(-3.4 * tt)) / 3.4, 0.018 * math.sin(4.8 * tt + ph) * min(1.0, tt * 2.0), s0 * SA.smoothstep(0.0, 0.045, tt)
            px, py, pz = max(-0.18, min(0.14, vx * dr + fl)), max(0.62, min(1.03, y0 + vy * dr)), z_line + max(-0.135, min(0.185, vz * dr - 0.045 * tt * tt + 0.012 * math.cos(4.0 * tt + ph)))
            pv = Vector((px, py, pz)); d_s = min((pv - _cseg(pv, cam1, face_pt)).length, (pv - _cseg(pv, cam2, face_pt)).length); px = min(px, max(-0.26, px - (0.24 - d_s) * 1.15)) if d_s < 0.24 else px
            if (Vector((px, py, pz)) - hd_c).length < r_hd or (Vector((px, py, pz)) - hd_c2).length < r_hd2:
                if vz >= -0.04: pz = max(pz, hd_c.z + math.sqrt(max(0.0, r_hd * r_hd - (px - hd_c.x) ** 2 - (py - hd_c.y) ** 2)), hd_c2.z + math.sqrt(max(0.0, r_hd2 * r_hd2 - (px - hd_c2.x) ** 2 - (py - hd_c2.y) ** 2)), 1.245); py = 0.895 if (pz < 1.325 and py > 0.895) else py
                else: py = min(py, hd_c.y - math.sqrt(max(0.0, r_hd * r_hd - (px - hd_c.x) ** 2 - (pz - hd_c.z) ** 2)), 0.850)
            _kf_xform(o, fr, Vector((px, py, pz)), Euler((rx0 + 4.4 * tt, ry0 + 3.4 * tt, rz0 + 4.8 * tt), "XYZ"), Vector((sv, sv, sv)))
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(f_p1, f_rw1)], total_frames=tf); b_fths.append(o)
    # 3) 7 Grounded Woven Hotel Pillows (Collinear Beat 3, High Tags 0.74*half_z, Dense P6 Plug & Progressive P7 Bulge)
    m_tag, m_num = bpy.data.materials.new("Mat_P12_WovenTag"), bpy.data.materials.new("Mat_P12_TagThread")
    for mm, c_v, r_v in ((m_tag, (0.86, 0.85, 0.82, 1.0), 0.88), (m_num, (0.07, 0.08, 0.10, 1.0), 0.86)): mm.use_nodes = True; (b0 := mm.node_tree.nodes.get("Principled BSDF")) and (setattr(b0.inputs["Base Color"], "default_value", c_v), setattr(b0.inputs["Roughness"], "default_value", r_v))
    stk_vis, tag_vis, dz_stk, y_mid = [(b3_0, drop_f - 1)], [(b3_0, b4b_0 - 1), (b4b_1 + 1, drop_f - 1)], z_line - z_stk_ctr, y_front + 0.5 * n_pil * thk
    xray_cfg = ([(1, 0.0), (b4b_0 - 1, 0.0), (b4b_0, 1.0), (b4b_1, 1.0), (b4b_1 + 1, 0.0), (tf, 0.0)], (1, b4b_0 - 1, b4b_0, b4b_1, b4b_1 + 1), xray_side)
    _hit_f = lambda yt: next((fr for fr in range(f_ent, f_stp + 1) if float(C.bullet_pos_at(float(fr))[1]) >= yt), f_stp) if hasattr(C, "bullet_pos_at") else int(round(f_ent + (f_stp - f_ent) * SA.clamp((yt - y_front) / max(0.1, n_pil * thk), 0.0, 1.0)))
    _pr = lambda j, f: float(C.stack_pillow_progress(j, f)) if hasattr(C, "stack_pillow_progress") else (SA.smoothstep(469.0, 474.0, f) if j < 3 else SA.smoothstep(476.0 + (j - 3) * 18.0, 518.0 + (j - 3) * 18.0, f))
    def _bulge_at(fr: float) -> float:
        if fr <= 950.0: return 0.0
        if fr < 960.0: return 0.08 * SA.smoothstep(950.0, 960.0, fr)
        base = (0.08 + 0.92 * (0.72 * u + 1.56 * u * u - 1.28 * u * u * u)) if (fr <= float(f_stp) and (u := (fr - 960.0) / max(1.0, float(f_stp) - 960.0)) >= 0.0) else (1.0 if fr <= float(b6a_1) else 1.0 - 0.25 * SA.smoothstep(float(b6a_1), float(drop_f), fr))
        if 1094.0 <= fr <= 1118.0: return max(0.96, base + 0.032 * math.exp(-3.2 * ((fr - 1094.0) / 24.0)) * math.sin(2.0 * math.pi * 1.65 * ((fr - 1094.0) / 24.0)))
        return max(0.992, base + 0.004 * math.sin(0.14 * (fr - 1118.0))) if 1118.0 < fr <= float(b6a_1) else base
    _ripple_at = lambda fr: (math.exp(-3.0 * ((fr - 1094.0) / 24.0)) * math.sin(2.0 * math.pi * 2.2 * ((fr - 1094.0) / 24.0))) if 1094.0 <= fr <= 1118.0 else 0.0
    stack_objs, tag_objs, slam_frs = [], [], sorted(set(list(range(b3_0, 619, 2)) + [b3_0, 474, 480, 565, 570, 578, 586, 594, 618, b4a_0, 688, 694, b4a_1, b4b_0, b4b_1, f_stp, b6a_1, drop_f - 1]))
    for i in range(n_pil):
        tint, pip_c, striped = _PALETTE[i % len(_PALETTE)]; is_first, is_last = (i == 0), (i == n_pil - 1); dx_r, dz_r, rx_r, ry_r, rz_r = _REST_JITTER[i % len(_REST_JITTER)]
        y_tgt = float(C.pillow_stack_y(i)) if hasattr(C, "pillow_stack_y") else (y_front + (i + 0.5) * thk); f_hit = _hit_f(y_tgt)
        sc_k = [(1, 0.0), (f_stp - 10, 0.0), (f_stp + 4, 1.0), (drop_f, 1.0)] if is_last else ([(1, 0.0), (691, 0.0), (696, 0.38), (f_ent + 4, 1.0), (drop_f, 1.0)] if is_first else [(1, 0.0), (f_hit - 1, 0.0), (f_hit + 4, 1.0), (drop_f, 1.0)])
        p_obj = _make_plush_pillow_mesh(f"Hero_P12_StackPillow_{i + 1:02d}", half_x, half_z, thk, 200 + i * 19, True, col, dz_hit=dz_stk, add_front_dimple=is_first, bulge_target_local_y=((y_stop + 0.0114) - y_tgt) if is_last else None, puff_front=(not is_first), puff_back=(not is_last), hand_grip=is_last)
        p_obj.data.materials[0], p_obj.data.materials[1] = _build_cotton_mat(f"Mat_P12_StackCotton_{i + 1:02d}", tint, maps, striped, p_obj, dz_stk, sc_k, is_last, xray_cfg, warm_scorch=(i == 5)), _build_piping_mat(f"Mat_P12_StackPiping_{i + 1:02d}", pip_c, p_obj, xray_cfg)
        for fr in slam_frs:
            ff = float(fr); pr = _pr(i, ff); sq = math.sin(math.pi * SA.clamp((pr - 0.84) / 0.16, 0.0, 1.0)) if (0.84 < pr < 1.0) else 0.0
            y_arr = y_tgt + (sum(0.010 * (1.0 - _pr(j, ff)) for j in range(3, i + 1)) if i >= 3 else 0.0)
            c_lk = SA.smoothstep(565.0, 594.0, ff); c_sq = math.sin(math.pi * c_lk); y_c = y_arr - 0.040 * c_sq * (y_arr - y_mid)
            sx, sy, sz = (1.0 - 0.03 * sq) * (1.0 + 0.022 * c_sq), (1.0 + 0.04 * sq) * (1.0 - 0.040 * c_sq + (0.028 * c_lk if (not is_first and not is_last) else 0.0)), (1.0 - 0.015 * sq) * (1.0 + 0.016 * c_sq)
            _kf_xform(p_obj, fr, Vector((dx_r * pr, y_c, z_stk_ctr + 0.008 * math.sin(math.pi * pr) + dz_r * pr)), Euler((0.035 * (1.0 - pr) + rx_r * pr, 0.012 * (1.0 - pr) + ry_r * pr, rz_r * pr), "XYZ"), Vector((sx, sy, sz)))
        for fr in (drop_f, tf): _kf_xform(p_obj, fr, drop_pos + Vector((0.0, 0.03 * i, 0.0)), Euler((0.0, 0.0, 0.0), "XYZ"), Vector((1.0, 1.0, 1.0)))
        SA.set_fcurve_interp(p_obj, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler", "scale")); SA.set_fcurve_interp(p_obj, "CONSTANT", frames=(drop_f - 1,), data_paths=("location", "rotation_euler", "scale")); SA.keyframe_visibility(p_obj, stk_vis, total_frames=tf)
        if is_first:
            sk_fd = p_obj.data.shape_keys.key_blocks["FrontEntryDimple"]
            for fr, val in ((1, 0.0), (687, 0.0), (688, 0.10), (690, 0.34), (692, 0.60), (694, 0.84), (696, 1.0), (f_ent, 1.0), (drop_f, 1.0)): sk_fd.value = val; sk_fd.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(p_obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        if is_last:
            sk_b, sk_r = p_obj.data.shape_keys.key_blocks["Bulge_Stop"], p_obj.data.shape_keys.key_blocks["Bulge_Ripple"]
            for fr in sorted(set([1, 948, 950, 954, 958] + list(range(960, 1094, 2)) + list(range(1094, 1122)) + list(range(1124, drop_f + 1, 8)) + [b6a_0, 1150, 1175, 1200, b6a_1, drop_f, tf])):
                sk_b.value = _bulge_at(float(fr)); sk_b.keyframe_insert("value", frame=fr); sk_r.value = _ripple_at(float(fr)); sk_r.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(p_obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        tag_objs.extend(_add_corner_tags(i, p_obj, col, m_tag, m_num, tag_vis, 0.74 * half_z, tf)); stack_objs.append(p_obj)
    p6 = stack_objs[5]; y_p6_b = max((v.co.y for v in p6.data.vertices if math.hypot(v.co.x, v.co.z - dz_stk) < 0.025), default=0.044)
    p6_tuft = _build_frayed_tuft("Hero_P12_Pillow6Tuft", p6, Vector((0.0, y_p6_b, dz_stk + 0.014)), 1.0, col, b4b_1 + 1, b4b_1 + 1, drop_f - 1, tf, scale_mul=1.60, pop_in=False, dense_plug=True); tufts.append(p6_tuft)
    entry_puff, smoke = _build_entry_crease_puff(col, y_front, z_line, 688, b4a_1, tf), _build_smoke_curl(col, y_stop, z_line, b6a_0 - 6, b6a_1, tf)
    # 4) 16 Gentle Finale Down Feathers (Beat 6A & 6C ONLY, strictly outside hero face/eyes & camera ray!)
    f_root = bpy.data.objects.new("Root_P12_FinaleFeathers", None); f_root.hide_render = f_root.hide_viewport = True; col.objects.link(f_root)
    fin_fths, fin_frs = [], sorted(set(list(range(b6a_0, tf + 1, 16)) + [b6a_0, b6a_1, b6c_0, tf]))
    for k in range(16):
        o = bpy.data.objects.new(f"Hero_P12_FinaleFeather_{k + 1:02d}", f_meshes[k % 4]); o.parent, o.visible_shadow = f_root, False; col.objects.link(o)
        x0, y0 = (-(0.26 + 0.24 * _h01(k + 300, 1)), 0.94 + 0.52 * _h01(k + 300, 2)) if (k % 2 == 0) else (0.30 + 0.24 * _h01(k + 300, 1), 1.26 + 0.34 * _h01(k + 300, 2))
        z0, vz, ph, sf = 1.32 + 0.28 * _h01(k + 300, 3), 0.045 + 0.032 * _h01(k + 300, 4), _h01(k + 300, 5) * 6.283, 0.70 + 0.36 * _h01(k + 300, 6)
        for fr in fin_frs:
            tt = (fr - b6a_0) / fps; _kf_xform(o, fr, Vector((x0 + 0.022 * math.sin(1.4 * tt + ph), y0 + 0.018 * math.cos(1.1 * tt + ph), z0 - vz * tt)), Euler((0.42 * math.sin(1.7 * tt + ph), 0.55 * math.cos(1.3 * tt + ph), ph + 0.65 * tt), "XYZ"), Vector((sf, sf, sf)))
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(b6a_0, b6a_1), (b6c_0, b6c_1)], total_frames=tf); fin_fths.append(o)
    return {"single_pillow": single, "hit_puffs": puffs, "cotton_tufts": tufts, "pillow6_tuft": p6_tuft, "burst_feathers": b_fths, "stack_pillows": stack_objs, "stack1_entry_puff": entry_puff, "pillow7": stack_objs[-1], "pillow8": stack_objs[-1], "corner_tags": tag_objs, "smoke_curl": smoke, "finale_feathers": fin_fths}
