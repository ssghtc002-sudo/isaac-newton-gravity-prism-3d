"""p16_mattresses_ladder.py — S3-16 Plush Diamond-Quilted Mattresses, Aligned 3-Stack, Exit Tear & Ladder (<= 350L)."""
from __future__ import annotations
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p16_contract as _C_DEFAULT, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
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
def _finish_bm(name: str, bm: Any, mats: list[Any], col: Any, loc: Vector | None = None, shadow: bool = True, smooth_all: bool = False) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth_all: [setattr(f, "smooth", True) for f in bm.faces]
    me = bpy.data.meshes.new(f"{name}_Mesh"); [me.materials.append(m) for m in mats]; bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me); obj.visible_shadow = shadow
    if loc is not None: obj.location = loc
    col.objects.link(obj); return obj
def _load_pbr_maps(kind: str) -> dict[str, Path]:
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    roots = (_EP_SRC.parent / "assets" / "pbr", ec / "textures_ph", ec / "textures_acg", cc0_assets.DEFAULT_CACHE_DIR / "textures_ph", cc0_assets.DEFAULT_CACHE_DIR / "textures_acg", Path("/tmp/studio_cc0_cache/textures_ph"), Path("/tmp/studio_cc0_cache/textures_acg"), Path("/mnt/studio_cache/cc0/textures_ph"), Path("/mnt/studio_cache/cc0/textures_acg"))
    specs = {"ticking": (("cotton_jersey_2k", "Fabric030_2K-JPG", "Fabric061_2K-JPG", "rough_linen_2k", "Fabric087_2K-JPG"), ((cc0_assets.fetch_polyhaven_pbr, ("cotton_jersey", "2k")), (cc0_assets.fetch_ambientcg_pbr, ("Fabric030", "2K-JPG")), (cc0_assets.fetch_polyhaven_pbr, ("rough_linen", "2k")))), "duvet": (("rough_linen_2k", "cotton_jersey_2k", "Fabric030_2K-JPG"), ((cc0_assets.fetch_polyhaven_pbr, ("rough_linen", "2k")), (cc0_assets.fetch_polyhaven_pbr, ("cotton_jersey", "2k")))), "wood": (("wood_table_001_2k", "Wood051_2K-JPG", "Wood089_2K-JPG"), ((cc0_assets.fetch_polyhaven_pbr, ("wood_table_001", "2k")), (cc0_assets.fetch_ambientcg_pbr, ("Wood051", "2K-JPG"))))}
    toks_map = (("albedo", ("_color", "_diff", "_albedo", "_col_")), ("roughness", ("_rough",)), ("normal", ("_nor_gl", "_normalgl")), ("displacement", ("_disp", "_height")), ("ao", ("_ao",)))
    for name in specs[kind][0]:
        for r in roots:
            if not (d := r / name).is_dir(): continue
            maps: dict[str, Path] = {}
            for fp in sorted(d.iterdir()):
                if fp.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    for k, toks in toks_map:
                        if any(t in fp.name.lower() for t in toks): maps.setdefault(k, fp); break
            if "albedo" in maps: return maps
    for fn, args in specs[kind][1]:
        try:
            if (got := fn(*args)): return got
        except Exception: pass
    return {}
def _desat_weave(nt: Any, bsdf: Any, tint: tuple[float, float, float, float], lo: float = 0.78) -> Any:
    if not bsdf.inputs["Base Color"].is_linked: return tint
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, bw.inputs["Color"])
    return _mix_c(nt, _mr(nt, bw.outputs["Val"], 0.18, 0.86, 0.0, 1.0), (tint[0] * lo, tint[1] * (lo - 0.01), tint[2] * (lo - 0.03), 1.0), (min(1.0, tint[0] * 1.04), min(1.0, tint[1] * 1.04), min(1.0, tint[2] * 1.04), 1.0))
def _build_fabric_mat(name: str, maps: dict[str, Path], rgba: tuple[float, float, float, float], scale: float = 4.0, rough: float = 0.85, sheen: float = 0.48, norm: float = 0.65) -> bpy.types.Material:
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.30, normal_strength=norm, tint_rgba=None, coord_object=None)
    nt = mat.node_tree; bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED")
    nt.links.new(_desat_weave(nt, bsdf, rgba), bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = rough
    for k, v in (("Sheen Weight", sheen), ("Sheen Roughness", 0.52), ("Specular IOR Level", 0.12)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    return mat
def _build_ticking_mat(name: str, maps: dict[str, Path], tint: tuple[float, float, float, float], half_t: float = 0.140, dz_hit: float = 0.0, scorch_front: list[tuple[int, float]] | None = None, scorch_back: list[tuple[int, float]] | None = None, cutaway_keys: list[tuple[int, float]] | None = None, tower_boost: bool = False) -> tuple[bpy.types.Material, Any]:
    """V3 warm ivory-cream diamond-quilted ticking PBR (Rough=0.88, Sheen=0.45, deep tuft normal + crevice AO)."""
    mat = cc0_assets.build_pbr_material(name, maps, scale=(5.4 if tower_boost else 4.6), box_projection=True, box_blend=0.30, normal_strength=(1.35 if tower_boost else 0.95), tint_rgba=None, coord_object=None)
    nt = mat.node_tree; bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"); out = next(nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"); n = nt.nodes.new
    tc, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    u_d, v_d = _mn(nt, "ADD", _mn(nt, "MULTIPLY", sep.outputs["X"], 6.667), _mn(nt, "MULTIPLY", sep.outputs["Z"], 6.667)), _mn(nt, "SUBTRACT", _mn(nt, "MULTIPLY", sep.outputs["X"], 6.667), _mn(nt, "MULTIPLY", sep.outputs["Z"], 6.667))
    su, sv = _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", u_d, math.pi))), _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", v_d, math.pi)))
    quilt_h = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", su, sv, True), 1e-4), 0.50, True)
    stitch = _mn(nt, "SUBTRACT", 1.0, _mn(nt, "MULTIPLY", _mr(nt, su, 0.0, 0.17, 0.0, 1.0), _mr(nt, sv, 0.0, 0.17, 0.0, 1.0), True), True)
    dimple = _mn(nt, "MULTIPLY", _mr(nt, su, 0.0, 0.30, 1.0, 0.0), _mr(nt, sv, 0.0, 0.30, 1.0, 0.0), True)
    face_m = _mr(nt, _mn(nt, "ABSOLUTE", sep.outputs["Y"]), half_t - 0.036, half_t - 0.016, 0.0, 1.0); bord_m = _mn(nt, "SUBTRACT", 1.0, face_m, True)
    ba = _mn(nt, "ADD", sep.outputs["X"], sep.outputs["Z"])
    bord_q = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", _mn(nt, "ADD", ba, sep.outputs["Y"]), 9.5 * math.pi))), _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ba, sep.outputs["Y"]), 9.5 * math.pi))), True), 1e-4), 0.48, True) if tower_boost else _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", ba, 10.5 * math.pi))), 1e-4), 0.50, True)
    stripe = _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", sep.outputs["X"], 34.0 * math.pi))), 0.85, 0.98, 0.0, 1.0)
    col_b = _desat_weave(nt, bsdf, tint, lo=(0.60 if tower_boost else 0.72))
    col_f = _mix_c(nt, _mn(nt, "MULTIPLY", _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", stitch, 0.46), _mn(nt, "MULTIPLY", dimple, 0.62), True), face_m, True), _mix_c(nt, _mn(nt, "MULTIPLY", stripe, 0.14, True), col_b, (0.64, 0.60, 0.54, 1.0)), (0.36, 0.32, 0.27, 1.0))
    col_s = _mix_c(nt, bord_m, col_f, _mix_c(nt, _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", 1.0, bord_q, True), (0.50 if tower_boost else 0.34), True), _mix_c(nt, 0.24, col_b, (0.76, 0.71, 0.64, 1.0)), ((0.34, 0.30, 0.25, 1.0) if tower_boost else (0.42, 0.38, 0.33, 1.0))))
    ao = n("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 8, 0.18; col_s = _mix_c(nt, 0.42, col_s, ao.outputs["Color"], blend="MULTIPLY")
    if scorch_front is not None:
        ns = n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 64.0, 6.0; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        dz = _mn(nt, "SUBTRACT", sep.outputs["Z"], dz_hit); r_jit = _mn(nt, "ADD", _mn(nt, "SQRT", _mn(nt, "MAXIMUM", _mn(nt, "ADD", _mn(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), _mn(nt, "MULTIPLY", dz, dz)), 1e-8)), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.010))
        vf = n("ShaderNodeValue"); vf.name = "ScorchFront"; _kf_sock(vf.outputs[0], scorch_front, nt)
        sc_fac = _mn(nt, "MULTIPLY", vf.outputs[0], _mr(nt, sep.outputs["Y"], -half_t + 0.025, -half_t + 0.060, 1.0, 0.0), True)
        if scorch_back is not None:
            vb = n("ShaderNodeValue"); vb.name = "ScorchBack"; _kf_sock(vb.outputs[0], scorch_back, nt)
            sc_fac = _mn(nt, "MAXIMUM", sc_fac, _mn(nt, "MULTIPLY", vb.outputs[0], _mr(nt, sep.outputs["Y"], half_t - 0.060, half_t - 0.025, 0.0, 1.0), True), True)
        for r0, r1, fm, cv in ((0.026, 0.068, 0.70, (0.16, 0.12, 0.09, 1.0)), (0.010, 0.034, 0.96, (0.014, 0.011, 0.010, 1.0))): col_s = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, r_jit, r0, r1, fm, 0.0), sc_fac, True), col_s, cv)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked: nt.links.new(_mr(nt, bsdf.inputs["Roughness"].links[0].from_socket, 0.0, 1.0, 0.85, 0.92), bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.88
    for k, v in (("Sheen Weight", 0.45), ("Sheen Roughness", 0.56), ("Specular IOR Level", 0.10), ("Subsurface Weight", 0.06), ("Subsurface Scale", 0.006)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    bmp = n("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.98 if tower_boost else 0.92), (0.0135 if tower_boost else 0.0115)
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", quilt_h, _mn(nt, "MULTIPLY", dimple, 0.45), True), face_m, True), _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", bord_q, (0.95 if tower_boost else 0.58)), bord_m, True), True), bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); cut_node = None
    if cutaway_keys is not None:
        vc = n("ShaderNodeValue"); vc.name = "SingleCutaway"; _kf_sock(vc.outputs[0], cutaway_keys, nt); cut_node = vc
        ex, ez = _mn(nt, "DIVIDE", sep.outputs["X"], 0.42), _mn(nt, "DIVIDE", _mn(nt, "SUBTRACT", sep.outputs["Z"], 0.25), 0.26)
        win = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "ADD", _mn(nt, "MULTIPLY", ex, ex), _mn(nt, "MULTIPLY", ez, ez)), 0.88, 1.04, 1.0, 0.0), _mr(nt, sep.outputs["Y"], -0.055, -0.015, 1.0, 0.0), True)
        lp, tr, mx = n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader")
        nt.links.new(_mn(nt, "MULTIPLY", vc.outputs[0], _mn(nt, "MAXIMUM", win, lp.outputs["Is Shadow Ray"], True), True), mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat, cut_node

def _make_plush_mattress_mesh(name: str, half_x: float, half_h: float, thick: float, seed: int, col: Any, dz_hit: float = 0.0, add_craters: bool = False, compress_sides: tuple[int, ...] = ()) -> bpy.types.Object:
    """Plush pillow-top diamond-quilted mattress: 75mm rounded corners, organic top-edge sag/wrinkle & dark-slate piping."""
    r_pip, r_cor, nx, nz, ng, half_t, bm = 0.0062, 0.075, 52, 34, 9, thick * 0.5, bmesh.new()
    uv_l, ph, hx_in, hh_in = bm.loops.layers.uv.verify(), _h01(seed, 1) * 6.283, half_x - 0.015, half_h - 0.015
    def _face_pt(u: float, v: float, side: float) -> Vector:
        rx, rz = hx_in * u, hh_in * v; ex, ez = max(0.0, abs(rx) - (hx_in - r_cor)), max(0.0, abs(rz) - (hh_in - r_cor))
        if ex > 1e-6 and ez > 1e-6:
            d = math.hypot(ex, ez); k = min(1.0, (r_cor / max(1e-6, d)) * (1.0 - 0.14 * (1.0 - max(ex, ez) / max(1e-6, d))))
            rx, rz = math.copysign((hx_in - r_cor) + ex * k, rx), math.copysign((hh_in - r_cor) + ez * k, rz)
        sh = max(0.0, SA.smoothstep(0.0, 0.16, min(1.0 - abs(u), 1.0 - abs(v)))) ** 0.66
        puff = (max(0.0, abs(math.sin(math.pi * (rx + rz) / 0.15)) * abs(math.sin(math.pi * (rx - rz) / 0.15))) ** 0.52) - 0.30
        edge_sag = -0.0065 * SA.smoothstep(0.55, 1.0, v) * (0.55 + 0.45 * math.cos(2.6 * u + ph)) + 0.0028 * math.sin(7.2 * u + ph) * math.cos(5.4 * v - ph)
        crown = 0.013 * (1.0 - 0.40 * (u * u + v * v)) + 0.0148 * puff + 0.0026 * math.sin(4.6 * u + ph) * math.cos(3.8 * v - ph)
        return Vector((rx, side * min(half_t, max(half_t - 0.036, (half_t - 0.028) + (0.022 + crown) * sh)), max(-half_h, min(half_h, rz + edge_sag))))
    fg = [[bm.verts.new(_face_pt(-1.0 + 2.0 * ix / nx, -1.0 + 2.0 * iz / nz, -1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    bg = [[bm.verts.new(_face_pt(-1.0 + 2.0 * ix / nx, -1.0 + 2.0 * iz / nz, 1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ix in range(nx):
            for fc_vs in ((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix]), (bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1], bg[iz][ix + 1])):
                f = bm.faces.new(fc_vs); f.smooth, f.material_index = True, 0
                for lp in f.loops: lp[uv_l].uv = (lp.vert.co.x + half_x, lp.vert.co.z + half_h)
    p_idx = [(0, ix) for ix in range(nx)] + [(iz, nx) for iz in range(nz)] + [(nz, ix) for ix in range(nx, 0, -1)] + [(iz, 0) for iz in range(nz, 0, -1)]
    np_v, g_rings, arc_u = len(p_idx), [[fg[iz][ix] for iz, ix in p_idx]], [0.0]
    for k in range(1, np_v + 1): arc_u.append(arc_u[-1] + (g_rings[0][k % np_v].co - g_rings[0][k - 1].co).length)
    for j in range(1, ng):
        t = j / float(ng); bulge = 0.0185 * (max(0.0, math.sin(math.pi * t)) ** 0.70) + 0.0034 * math.sin(3.0 * math.pi * t); ring = []
        for k, (iz, ix) in enumerate(p_idx):
            base = fg[iz][ix].co.lerp(bg[iz][ix].co, t); on = Vector((base.x / max(0.06, hx_in), 0.0, base.z / max(0.06, hh_in))).normalized()
            pt = base + on * (bulge + 0.0030 * math.sin(k * 1.15 + ph) * math.sin(math.pi * t) + 0.0018 * math.cos(k * 2.7 - ph))
            ring.append(bm.verts.new(Vector((max(-half_x, min(half_x, pt.x)), pt.y, max(-half_h, min(half_h, pt.z))))))
        g_rings.append(ring)
    g_rings.append([bg[iz][ix] for iz, ix in p_idx])
    for j in range(ng):
        v0, v1 = j * thick / float(ng), (j + 1) * thick / float(ng)
        for k in range(np_v):
            k1 = (k + 1) % np_v; f = bm.faces.new((g_rings[j][k], g_rings[j + 1][k], g_rings[j + 1][k1], g_rings[j][k1])); f.smooth, f.material_index = True, 0
            for lp, uv in zip(f.loops, ((arc_u[k], v0), (arc_u[k], v1), (arc_u[k + 1], v1), (arc_u[k + 1], v0))): lp[uv_l].uv = uv
    n_tub, y_ax = 10, Vector((0.0, 1.0, 0.0))
    for sgn, sr in ((-1.0, g_rings[0]), (1.0, g_rings[-1])):
        pr = []
        for i, vp in enumerate(sr):
            tv = (sr[(i + 1) % np_v].co - sr[(i - 1) % np_v].co).normalized(); on = Vector((tv.z, 0.0, -tv.x)).normalized()
            if on.dot(Vector((vp.co.x, 0.0, vp.co.z))) < 0.0: on = -on
            ctr = vp.co + on * 0.0026 + y_ax * (sgn * 0.0020)
            pr.append([bm.verts.new(Vector((max(-half_x, min(half_x, p.x)), max(-half_t, min(half_t, p.y)), max(-half_h, min(half_h, p.z))))) for m in range(n_tub) for p in (ctr + on * (r_pip * math.cos(2.0 * math.pi * m / n_tub)) + y_ax * (r_pip * math.sin(2.0 * math.pi * m / n_tub)),)])
        for i in range(np_v):
            for m in range(n_tub): fp = bm.faces.new((pr[i][m], pr[(i + 1) % np_v][m], pr[(i + 1) % np_v][(m + 1) % n_tub], pr[i][(m + 1) % n_tub])); fp.smooth, fp.material_index = True, 1
    obj = _finish_bm(name, bm, [bpy.data.materials.get(f"_TmpMat_{k}") or bpy.data.materials.new(f"_TmpMat_{k}") for k in (0, 1)], col)
    if add_craters or compress_sides: obj.shape_key_add(name="Basis", from_mix=False)
    if add_craters:
        sk_in, sk_ex = obj.shape_key_add(name="EntryCrater", from_mix=False), obj.shape_key_add(name="ExitCrater", from_mix=False)
        for idx, v in enumerate(obj.data.vertices):
            dx, dz = v.co.x, v.co.z - dz_hit; r, ang = math.hypot(dx, dz), math.atan2(dz, dx); sk_in.data[idx].co = sk_ex.data[idx].co = v.co.copy()
            if v.co.y < -half_t * 0.65 and r < 0.14: sk_in.data[idx].co = Vector((v.co.x, v.co.y + 0.032 * math.exp(-((r / 0.048) ** 2.0)) - 0.006 * math.cos(6.0 * ang) * SA.smoothstep(0.015, 0.040, r) * (1.0 - SA.smoothstep(0.060, 0.125, r)), v.co.z))
            elif v.co.y > half_t * 0.65 and r < 0.24: sk_ex.data[idx].co = Vector((v.co.x, v.co.y + 0.036 * math.exp(-(((r - 0.056) / 0.068) ** 2.0)) - 0.016 * math.exp(-((r / 0.026) ** 2.0)) + 0.008 * math.cos(7.0 * ang + 0.4) * SA.smoothstep(0.024, 0.068, r) * (1.0 - SA.smoothstep(0.110, 0.220, r)), v.co.z))
    if compress_sides:
        sk_c = obj.shape_key_add(name="ContactCompress", from_mix=False)
        for idx, v in enumerate(obj.data.vertices):
            co = v.co.copy()
            for cs in compress_sides:
                if cs * co.y > half_t * 0.68: co.y -= cs * 0.0075 * SA.smoothstep(half_t * 0.68, half_t, cs * co.y)
            if abs(co.y) < half_t * 0.72: co.x *= 1.006; co.z = max(-half_h, min(half_h, co.z * 1.004))
            sk_c.data[idx].co = co
    return obj
def _feathered_vol_mat(name: str, f0: int, f1: int, col_rgba: tuple[float, float, float, float], em_str: float, n_scale: float, op_keys: list[tuple[int, float]], axial_len: float = 0.0) -> tuple[bpy.types.Material, Any]:
    """AgX-safe local-space feathered `|N·I|^2.2` * 4D noise dust/smoke shader (shadow & backfacing bypass)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tr, mx, mxb, lp, lw, geo, tc, n4 = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeNewGeometry", "ShaderNodeTexCoord", "ShaderNodeTexNoise"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col_rgba, 0.95
    if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = col_rgba, em_str
    lw.inputs["Blend"].default_value, n4.noise_dimensions, n4.inputs["Scale"].default_value, n4.inputs["Detail"].default_value = 0.48, "4D", n_scale, 6.0
    nt.links.new(tc.outputs["Object"], n4.inputs["Vector"]); _kf_sock(n4.inputs["W"], [(f0, 0.0), (f1, 2.6)], nt)
    v_op = n("ShaderNodeValue"); _kf_sock(v_op.outputs[0], op_keys, nt)
    core = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1e-4), 2.2, True)
    if axial_len > 0.0:
        sp = n("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs["Vector"])
        core = _mn(nt, "MULTIPLY", core, _mn(nt, "MULTIPLY", _mr(nt, sp.outputs["Y"], 0.0, axial_len * 0.12, 0.0, 1.0), _mr(nt, sp.outputs["Y"], axial_len * 0.62, axial_len, 1.0, 0.0), True), True)
    nt.links.new(_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, _mn(nt, "MULTIPLY", _mr(nt, n4.outputs["Fac"], 0.33, 0.77, 0.0, 1.0), v_op.outputs[0], True), True), _mn(nt, "SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"], True), True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mxb.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mxb.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxb.inputs[2]); nt.links.new(mxb.outputs["Shader"], out.inputs["Surface"])
    return mat, tc
def _build_puff_wisp(name: str, loc: Vector, col: Any, f0: int, f1: int, tf: int, d_y: float, rad: float = 0.048, length: float = 0.11, peak_op: float = 0.34, drift: float = 0.14) -> bpy.types.Object:
    bm, nr, fm = bmesh.new(), 18, int(f0 + 0.45 * (f1 - f0))
    rings = [[bm.verts.new(((0.008 + rad * math.sin(math.pi * max(0.05, min(0.95, i / 10.0)))) * (0.84 + 0.22 * math.sin(5.0 * a + 3.2 * i / 10.0)) * math.cos(a), d_y * (i / 10.0) * length, (0.008 + rad * math.sin(math.pi * max(0.05, min(0.95, i / 10.0)))) * (0.86 + 0.18 * math.cos(4.0 * a - 2.4 * i / 10.0)) * math.sin(a))) for k in range(nr) for a in (2.0 * math.pi * k / nr,)] for i in range(11)]
    for i in range(10): [bm.faces.new((rings[i][k], rings[i][(k + 1) % nr], rings[i + 1][(k + 1) % nr], rings[i + 1][k])) for k in range(nr)]
    mat, tc = _feathered_vol_mat(f"Mat_{name}", f0, f1, (0.94, 0.92, 0.87, 1.0), 0.06, 18.0, [(1, 0.0), (f0 - 1, 0.0), (f0 + 8, peak_op), (fm, peak_op * 0.92), (f1 - 12, peak_op * 0.35), (f1, 0.0)])
    obj = _finish_bm(name, bm, [mat], col, loc=loc, shadow=False, smooth_all=True); tc.object = obj
    for fr, sc, dy, dz in ((f0, 0.22, 0.0, 0.0), (f0 + 16, 1.05, drift * 0.42 * d_y, 0.012), (fm, 1.48, drift * 0.76 * d_y, 0.028), (f1, 1.95, drift * d_y, 0.055)):
        obj.location, obj.scale = loc + Vector((0.0, dy, dz)), Vector((sc, sc, sc)); obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf); return obj
def _build_exit_tear_and_cotton(col: Any, origin: Vector, tick_maps: dict[str, Path], f0: int, f1: int, tf: int) -> dict[str, Any]:
    """Beat 1D (`f392..504`) outward-blown ragged fabric exit tear, wispy feathered fibrous cotton tufts & soft smoke burst."""
    m_tear = _build_fabric_mat("Mat_P16_ExitTearTicking", tick_maps, (0.93, 0.90, 0.84, 1.0), scale=4.5, rough=0.88, sheen=0.45)
    ntt = m_tear.node_tree; bst = next(nd for nd in ntt.nodes if nd.type == "BSDF_PRINCIPLED"); tct, spt = ntt.nodes.new("ShaderNodeTexCoord"), ntt.nodes.new("ShaderNodeSeparateXYZ")
    ntt.links.new(tct.outputs["Object"], spt.inputs["Vector"]); rt = _mn(ntt, "SQRT", _mn(ntt, "MAXIMUM", _mn(ntt, "ADD", _mn(ntt, "MULTIPLY", spt.outputs["X"], spt.outputs["X"]), _mn(ntt, "MULTIPLY", spt.outputs["Z"], spt.outputs["Z"])), 1e-8))
    ntt.links.new(_mix_c(ntt, _mr(ntt, rt, 0.020, 0.058, 0.72, 0.0), bst.inputs["Base Color"].links[0].from_socket, (0.14, 0.11, 0.08, 1.0)), bst.inputs["Base Color"])
    m_void = bpy.data.materials.new("Mat_P16_ExitThroatDark"); m_void.use_nodes = True
    if (bv := m_void.node_tree.nodes.get("Principled BSDF")): bv.inputs["Base Color"].default_value, bv.inputs["Roughness"].default_value = (0.012, 0.010, 0.009, 1.0), 0.96
    m_cot = bpy.data.materials.new("Mat_P16_CottonBatting"); m_cot.use_nodes = True; ntc = m_cot.node_tree; ntc.nodes.clear(); nc = ntc.nodes.new
    outc, bsc, trc, mxc, mxb, lpc, geo, tcc, nsc, bmpc, dot = (nc(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeVectorMath"))
    dot.operation = "DOT_PRODUCT"; ntc.links.new(geo.outputs["Normal"], dot.inputs[0]); ntc.links.new(geo.outputs["Incoming"], dot.inputs[1])
    nsc.inputs["Scale"].default_value, nsc.inputs["Detail"].default_value, nsc.inputs["Roughness"].default_value = 26.0, 9.0, 0.78
    ntc.links.new(tcc.outputs["Object"], nsc.inputs["Vector"]); ntc.links.new(nsc.outputs["Fac"], bmpc.inputs["Height"]); bmpc.inputs["Strength"].default_value, bmpc.inputs["Distance"].default_value = 0.42, 0.0014
    ntc.links.new(bmpc.outputs["Normal"], bsc.inputs["Normal"]); ntc.links.new(_mix_c(ntc, nsc.outputs["Fac"], (0.88, 0.85, 0.80, 1.0), (0.98, 0.96, 0.93, 1.0)), bsc.inputs["Base Color"]); bsc.inputs["Roughness"].default_value = 0.96
    for k, v in (("Sheen Weight", 0.85), ("Sheen Roughness", 0.68), ("Specular IOR Level", 0.08), ("Subsurface Weight", 0.38), ("Subsurface Scale", 0.012)): (setattr(bsc.inputs[k], "default_value", v) if k in bsc.inputs else None)
    feath = _mn(ntc, "MULTIPLY", _mn(ntc, "POWER", _mn(ntc, "MAXIMUM", _mn(ntc, "ABSOLUTE", dot.outputs["Value"], True), 1e-4), 2.4, True), _mr(ntc, nsc.outputs["Fac"], 0.34, 0.74, 0.0, 1.0), True)
    ntc.links.new(_mn(ntc, "MULTIPLY", _mn(ntc, "MULTIPLY", feath, 0.50, True), _mn(ntc, "SUBTRACT", 1.0, lpc.outputs["Is Shadow Ray"], True), True), mxc.inputs["Fac"])
    ntc.links.new(trc.outputs["BSDF"], mxc.inputs[1]); ntc.links.new(bsc.outputs["BSDF"], mxc.inputs[2]); ntc.links.new(geo.outputs["Backfacing"], mxb.inputs["Fac"]); ntc.links.new(mxc.outputs["Shader"], mxb.inputs[1]); ntc.links.new(trc.outputs["BSDF"], mxb.inputs[2]); ntc.links.new(mxb.outputs["Shader"], outc.inputs["Surface"])
    bm_t, ns_r, nr_r = bmesh.new(), 32, 6
    rgs = [[bm_t.verts.new((rr * math.cos(a), yy, rr * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,) for jag in (1.0 + (0.28 if j <= 2 else 0.08) * math.sin(5.0 * a + 0.7) + 0.16 * math.cos(9.0 * a - 0.5),) for rr in ((0.004, 0.016, 0.028, 0.048, 0.082, 0.122)[j] * jag,) for yy in ((-0.028, -0.008, 0.044 + 0.010 * math.sin(7.0 * a), 0.032, 0.014, -0.006)[j],)] for j in range(nr_r)]
    for j in range(nr_r - 1):
        for i in range(ns_r): f = bm_t.faces.new((rgs[j][i], rgs[j][(i + 1) % ns_r], rgs[j + 1][(i + 1) % ns_r], rgs[j + 1][i])); f.smooth, f.material_index = True, (1 if j < 2 else 0)
    for p in range(10):
        a0, plen = 2.0 * math.pi * (p + 0.25 * _h01(p, 7)) / 10.0, 0.036 + 0.028 * _h01(p, 11); ca, sa = math.cos(a0), math.sin(a0)
        p_rows = [[bm_t.verts.new(((0.022 + (0.026 + 0.55 * plen) * (u ** 1.35)) * ca + k * ((0.016 - 0.013 * (u ** 1.2)) * (0.8 + 0.35 * _h01(p * 5 + s, 19))) * (-sa), 0.018 + plen * math.sin(min(math.pi * 0.72, u * 1.95)) + 0.003 * abs(k), (0.022 + (0.026 + 0.55 * plen) * (u ** 1.35)) * sa + k * ((0.016 - 0.013 * (u ** 1.2)) * (0.8 + 0.35 * _h01(p * 5 + s, 19))) * ca)) for k in (-1.0, 0.0, 1.0)] for s in range(5) for u in (s / 4.0,)]
        for s in range(4):
            for k in (0, 1): f = bm_t.faces.new((p_rows[s][k], p_rows[s][k + 1], p_rows[s + 1][k + 1], p_rows[s + 1][k])); f.smooth, f.material_index = True, 0
    tear_o = _finish_bm("P16_Single_ExitTear", bm_t, [m_tear, m_void], col, loc=origin)
    for fr, sc in ((f0, 0.12), (f0 + 4, 1.08), (f0 + 10, 1.0), (f1, 1.0)): tear_o.scale = Vector((sc, sc, sc)); tear_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(tear_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(tear_o, [(f0, f1)], total_frames=tf)
    def _add_tuft(bm: Any, ctr: Vector, rx: float, ry: float, rz: float, sd: int) -> None:
        r0, p1, p2 = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0), _h01(sd, 3) * 6.283, _h01(sd, 9) * 6.283
        for v in r0["verts"]: w = 0.52 + 0.48 * abs(math.sin(2.9 * v.co.x + 2.3 * v.co.y + p1) * math.cos(3.1 * v.co.z - 2.4 * v.co.x + p2)) + 0.14 * math.sin(5.2 * v.co.y - 4.1 * v.co.z + p1); v.co = ctr + Vector((rx * v.co.x * w, ry * v.co.y * w, rz * v.co.z * w))
    bm_pl = bmesh.new()
    for k in range(12): a, r_k = 2.0 * math.pi * k / 12.0 + _h01(k, 21) * 0.4, 0.008 + 0.028 * _h01(k, 23); _add_tuft(bm_pl, Vector((r_k * math.cos(a), 0.014 + 0.028 * _h01(k, 29), r_k * math.sin(a))), 0.009 + 0.006 * _h01(k, 31), 0.011 + 0.008 * _h01(k, 37), 0.009 + 0.006 * _h01(k, 41), 100 + k)
    plug_o = _finish_bm("P16_Exit_CottonPlug", bm_pl, [m_cot], col, loc=origin, shadow=False, smooth_all=True)
    for fr, sc in ((f0, 0.08), (f0 + 7, 1.05), (f0 + 22, 1.0), (f1, 1.04)): plug_o.scale = Vector((sc, sc, sc)); plug_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(plug_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(plug_o, [(f0, f1)], total_frames=tf); cotton_objs = [plug_o]
    for k in range(16):
        bm_s, r0 = bmesh.new(), 0.006 + 0.008 * _h01(k, 51)
        _add_tuft(bm_s, Vector((0.0, 0.0, 0.0)), r0, r0 * (1.05 + 0.28 * _h01(k, 53)), r0 * (0.85 + 0.28 * _h01(k, 59)), 200 + k)
        _add_tuft(bm_s, Vector((r0 * (0.9 * _h01(k, 61) - 0.45), r0 * (0.75 * _h01(k, 63) - 0.25), r0 * (0.9 * _h01(k, 67) - 0.45))), r0 * 0.72, r0 * 0.78, r0 * 0.70, 250 + k)
        so = _finish_bm(f"P16_Exit_CottonTuft_{k:02d}", bm_s, [m_cot], col, shadow=False, smooth_all=True)
        ang, spd_y, spd_r = 2.0 * math.pi * (k + 0.35 * _h01(k, 71)) / 16.0, 0.16 + 0.36 * _h01(k, 73), 0.06 + 0.15 * _h01(k, 79); vx, vz = spd_r * math.cos(ang), spd_r * math.sin(ang) + 0.04
        for fr in (f0, f0 + 12, f0 + 30, 442, f0 + 75, f1):
            t = max(0.0, (fr - f0) / 60.0); drag = (1.0 - math.exp(-2.4 * t)) / 2.4; sc = (0.22 + 0.76 * SA.smoothstep(f0, f0 + 12, fr)) * (0.75 + 0.35 * _h01(k, 83))
            so.location, so.rotation_euler, so.scale = origin + Vector((vx * drag, 0.018 + spd_y * drag, vz * drag - 0.028 * t * t)), Euler((t * (1.4 + k * 0.22), t * (1.8 - k * 0.18), t * 1.2), "XYZ"), Vector((sc, sc, sc))
            so.keyframe_insert("location", frame=fr); so.keyframe_insert("rotation_euler", frame=fr); so.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, [(f0, f1)], total_frames=tf); cotton_objs.append(so)
    bm_sm, na, nr, sm_len = bmesh.new(), 22, 18, 0.56
    sm_r = [[bm_sm.verts.new(((0.022 + 0.078 * ((i / float(na)) ** 0.72)) * (0.86 + 0.18 * math.sin(3.0 * a + 4.5 * i / na)) * math.cos(a), sm_len * (i / float(na)), (0.022 + 0.078 * ((i / float(na)) ** 0.72)) * (0.88 + 0.16 * math.cos(4.0 * a - 3.5 * i / na)) * math.sin(a) + 0.028 * ((i / float(na)) ** 1.4))) for k in range(nr) for a in (2.0 * math.pi * k / nr,)] for i in range(na + 1)]
    for i in range(na): [bm_sm.faces.new((sm_r[i][k], sm_r[i][(k + 1) % nr], sm_r[i + 1][(k + 1) % nr], sm_r[i + 1][k])) for k in range(nr)]
    m_sm, tc_sm = _feathered_vol_mat("Mat_P16_ExitSmokeTrail", f0, f1, (0.91, 0.89, 0.85, 1.0), 0.03, 16.0, [(1, 0.0), (f0 - 1, 0.0), (f0 + 12, 0.28), (442, 0.26), (f1 - 14, 0.12), (f1, 0.0)], axial_len=sm_len)
    sm_o = _finish_bm("P16_Exit_SmokeTrail", bm_sm, [m_sm], col, loc=origin, shadow=False, smooth_all=True); tc_sm.object = sm_o
    for fr, sx, sy in ((f0, 0.35, 0.10), (f0 + 20, 0.88, 0.72), (442, 1.12, 1.02), (f1, 1.42, 1.16)): sm_o.scale = Vector((sx, sy, sx)); sm_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sm_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sm_o, [(f0, f1)], total_frames=tf); return {"tear": tear_o, "cotton": cotton_objs, "smoke": sm_o}
def _make_tower_duvet_and_pillows(tower_root: Any, col: Any, z_top: float, cx: float, cy: float, duvet_maps: dict[str, Path], tick_maps: dict[str, Path], tf: int = 1440) -> tuple[bpy.types.Object, list[bpy.types.Object], bpy.types.Material, bpy.types.Material]:
    bm, nx, ny, hx, sx_s, sy_s, top_g, bot_g = bmesh.new(), 56, 44, 0.862, 0.26 - cx, 0.74 - cy, [], []
    _wrap = lambda s, e0, z0: ((e0 - 0.044 * math.sin((s / 0.36) * 1.5708), z0 - 0.030 * (1.0 - math.cos((s / 0.36) * 1.5708)), math.sin((s / 0.36) * 1.5708)) if s <= 0.36 else (e0 - 0.044 - 0.005 * ((s - 0.36) / 0.64), z0 - 0.030 - 0.088 * ((s - 0.36) / 0.64), 1.0))
    for iy in range(ny + 1):
        v, rt, rb = iy / float(ny), [], []; y_b, z_f, ny_f = (-0.568 + ((v - 0.20) / 0.80) * 0.788, 0.004, 0.0) if v >= 0.20 else _wrap((0.20 - v) / 0.20, -0.568, 0.004)
        for ix in range(nx + 1):
            u = -1.0 + 2.0 * ix / float(nx); x_b, z_l, nx_l = (hx * ((u + 0.84) / 1.84 * 2.0 - 1.0), 0.0, 0.0) if u >= -0.84 else _wrap((-0.84 - u) / 0.16, -hx, 0.0)
            dr, fold = max(ny_f, nx_l), 0.0045 * (math.sin(10.5 * x_b + 0.5) * ny_f + math.sin(10.5 * y_b - 0.4) * nx_l)
            zb = (min(z_f, z_l) if (ny_f > 0.0 and nx_l > 0.0) else (z_f + z_l)) + 0.006 * max(0.0, 1.0 - 0.35 * (x_b * x_b + (y_b + 0.18) ** 2)) * (1.0 - dr)
            cuff, th = 0.014 * math.exp(-(((v - 0.94) / 0.06) ** 2.0)) * (1.0 - dr), (0.020 - 0.008 * dr) + (0.004 * math.sin(5.2 * x_b) * math.cos(5.6 * y_b) + 0.003 * math.sin(9.5 * x_b - 8.2 * y_b)) * (1.0 - 0.65 * dr)
            px, py, nz_t = x_b - fold * nx_l, y_b - fold * ny_f, max(0.0, 1.0 - 0.85 * dr); rb.append(bm.verts.new((px, py, zb))); rt.append(bm.verts.new((px - th * nx_l, py - th * ny_f, zb + th * nz_t + cuff)))
        bot_g.append(rb); top_g.append(rt)
    for iy in range(ny): [bm.faces.new(q) for ix in range(nx) for q in ((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]), (bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))]
    for ix in range(nx): bm.faces.new((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix])); bm.faces.new((top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1], bot_g[ny][ix]))
    for iy in range(ny): bm.faces.new((top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0], bot_g[iy][0])); bm.faces.new((bot_g[iy][nx], bot_g[iy + 1][nx], top_g[iy + 1][nx], top_g[iy][nx]))
    m_duv = _build_fabric_mat("Mat_P16_TowerDuvet", duvet_maps, (0.14, 0.22, 0.34, 1.0), scale=3.6, rough=0.90, sheen=0.58, norm=0.92)
    duvet = _finish_bm("P16_Tower_Duvet", bm, [m_duv], col, loc=Vector((cx, cy, z_top)), smooth_all=True); duvet.parent = tower_root; duvet.modifiers.new("Subsurf", "SUBSURF").render_levels = 2; duvet.shape_key_add(name="Basis", from_mix=False); sk_w = duvet.shape_key_add(name="SeatedWeight", from_mix=False)
    for idx, vt in enumerate(duvet.data.vertices):
        co = vt.co.copy()
        if co.z > 0.008 and co.y > -0.575:
            dx, dy = co.x - sx_s, co.y - sy_s; re, ang = math.hypot(dx / 0.26, dy / 0.22), math.atan2(dy, dx)
            co.z = max(0.006, co.z - 0.015 * math.exp(-(re ** 2.2)) + 0.007 * math.exp(-(((re - 1.15) / 0.40) ** 2.0)) + 0.004 * math.cos(7.0 * ang + 0.4) * SA.smoothstep(0.45, 0.95, re) * math.exp(-(((re - 1.30) / 0.80) ** 2.0)))
        sk_w.data[idx].co = co
    for fr, val in ((1, 0.0), (1384, 0.0), (1396, 0.45), (1408, 1.0), (1410, 1.0), (tf, 1.0)): sk_w.value = val; sk_w.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(duvet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); m_pil, pillows = _build_fabric_mat("Mat_P16_TowerPillow", tick_maps, (0.94, 0.91, 0.86, 1.0), scale=4.0, rough=0.85, sheen=0.48, norm=0.65), []
    for suf, px, yaw in (("L", -0.36, 0.04), ("R", 0.36, -0.05)):
        bmp, pnx, pny, pg_t, pg_b = bmesh.new(), 24, 16, [], []
        for iy in range(pny + 1):
            v, rt, rb = -1.0 + 2.0 * iy / pny, [], []
            for ix in range(pnx + 1):
                u = -1.0 + 2.0 * ix / pnx; dm = (max(0.0, 1.0 - min(1.0, abs(u)) ** 2.6) * max(0.0, 1.0 - min(1.0, abs(v)) ** 2.6)) ** 0.46; wr = 0.004 * math.sin(3.0 * math.pi * u) * math.cos(2.5 * math.pi * v) * dm; vt = bmp.verts.new((0.28 * u, 0.175 * v, 0.072 * (1.0 + dm) + wr))
                rt.append(vt); rb.append(vt if (ix in (0, pnx) or iy in (0, pny)) else bmp.verts.new((0.28 * u, 0.175 * v, 0.072 * (1.0 - dm) - 0.5 * wr)))
            pg_t.append(rt); pg_b.append(rb)
        for iy in range(pny): [bmp.faces.new(q) for ix in range(pnx) for q in ((pg_t[iy][ix], pg_t[iy][ix + 1], pg_t[iy + 1][ix + 1], pg_t[iy + 1][ix]), (pg_b[iy][ix], pg_b[iy + 1][ix], pg_b[iy + 1][ix + 1], pg_b[iy][ix + 1]))]
        po = _finish_bm(f"P16_Tower_Pillow_{suf}", bmp, [m_pil], col, loc=Vector((cx + px, cy + 0.36, z_top)), smooth_all=True); po.parent, po.rotation_euler = tower_root, Euler((-0.10, 0.0, yaw), "XYZ"); po.modifiers.new("Subsurf", "SUBSURF").render_levels = 2; pillows.append(po)
    return duvet, pillows, m_duv, m_pil
def _build_wooden_ladder(col: Any, base_pos: Vector, top_pos: Vector, wood_maps: dict[str, Path]) -> tuple[bpy.types.Object, list[bpy.types.Object], bpy.types.Material]:
    diff = top_pos - base_pos; length, lean_y = diff.length, math.atan2(diff.x, diff.z)
    root = bpy.data.objects.new("P16_Wooden_Ladder", None); root.location, root.rotation_euler = base_pos, Euler((0.0, lean_y, 0.0), "XYZ"); col.objects.link(root)
    m_wood = cc0_assets.build_pbr_material("Mat_P16_LadderWalnut", wood_maps, scale=2.2, box_projection=True, normal_strength=0.95, roughness_mult=0.92, tint_rgba=(0.56, 0.36, 0.22, 1.0), coord_object=root)
    if not (bw := next(nd for nd in m_wood.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")).inputs["Roughness"].is_linked: bw.inputs["Roughness"].default_value = 0.44
    m_pad = bpy.data.materials.new("Mat_P16_LadderRubberFoot"); m_pad.use_nodes = True
    if (bp := m_pad.node_tree.nodes.get("Principled BSDF")): bp.inputs["Base Color"].default_value, bp.inputs["Roughness"].default_value = (0.04, 0.04, 0.045, 1.0), 0.78
    half_w, rail_d, rail_w, bm = 0.215, 0.056, 0.028, bmesh.new()
    for sgn in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, sgn * half_w, length * 0.5)) @ Matrix.Diagonal((rail_d, rail_w, length, 1.0)))
        for v in res["verts"]: v.co.z = v.co.x * math.tan(lean_y) if v.co.z < 0.05 else v.co.z
        bmesh.ops.bevel(bm, geom=list({e for v in res["verts"] for e in v.link_edges}), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth, f.material_index = True, 0
    for k in range(6): [setattr(f, "smooth", True) or setattr(f, "material_index", 0) for f in {f for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.0155, radius2=0.0155, depth=2.0 * half_w, matrix=Matrix.Translation((0.0, 0.0, 0.23 + k * ((length - 0.35) / 5.0))) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))["verts"] for f in v.link_faces}]
    for sgn in (-1.0, 1.0):
        rp = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, sgn * half_w, 0.009)) @ Matrix.Diagonal((rail_d + 0.004, rail_w + 0.004, 0.018, 1.0)))
        for v in rp["verts"]: v.co.z = v.co.x * math.tan(lean_y) if v.co.z < 0.005 else v.co.z
        for f in {f for v in rp["verts"] for f in v.link_faces}: f.smooth, f.material_index = True, 1
    geo = _finish_bm("P16_Wooden_Ladder_Geo", bm, [m_wood, m_pad], col); geo.parent = root; return root, [geo], m_wood
def build_mattresses_and_ladder(scene: Any, col: Any, C: Any = None) -> dict[str, Any]:
    """Build Single Plush Mattress + Exit Tear Burst, Aligned 3-Stack, Horizontal Bed Tower & Walnut Ladder."""
    _ = scene; C = C or _C_DEFAULT; tf = int(C.TOTAL_FRAMES)
    hx, hh, thk, dz_hit = float(C.MATTRESS_HALF_X), float(C.MATTRESS_HEIGHT) * 0.5, float(C.MATTRESS_THICK), float(C.Z_LINE) - float(C.Z_MATTRESS_CENTER)
    tick_maps, duvet_maps, wood_maps = _load_pbr_maps("ticking"), _load_pbr_maps("duvet"), _load_pbr_maps("wood")
    m_piping, single = _build_fabric_mat("Mat_P16_NavyPiping", tick_maps, (0.028, 0.036, 0.052, 1.0), scale=6.0, rough=0.82, sheen=0.45, norm=0.62), _make_plush_mattress_mesh("P16_Single_Mattress", hx, hh, thk, 17, col, dz_hit=dz_hit, add_craters=True)
    single.location, f_in, f_ex, b1d_end = Vector((0.0, float(C.Y_SINGLE_MATTRESS), float(C.Z_MATTRESS_CENTER))), int(C.EV["mattress1_entry"]), int(C.EV["mattress1_exit"]), int(C.BEATS["1D_CLEAN_EXIT"][1])
    m_single, cut_node = _build_ticking_mat("Mat_P16_SingleTicking", tick_maps, (0.86, 0.80, 0.71, 1.0), thk * 0.5, dz_hit, [(1, 0.0), (f_in - 1, 0.0), (f_in + 2, 1.0), (534, 1.0), (546, 0.0), (tf, 0.0)], [(1, 0.0), (f_ex - 1, 0.0), (f_ex + 2, 1.0), (514, 1.0), (518, 0.0), (tf, 0.0)], [(1, 0.0), (162, 0.0), (172, 1.0), (328, 1.0), (336, 0.0), (tf, 0.0)])
    single.data.materials[0], single.data.materials[1] = m_single, m_piping
    sk_in, sk_ex = single.data.shape_keys.key_blocks["EntryCrater"], single.data.shape_keys.key_blocks["ExitCrater"]
    for fr, vi, ve in ((1, 0.0, 0.0), (f_in - 1, 0.0, 0.0), (f_in + 2, 1.0, 0.0), (f_ex - 1, 1.0, 0.0), (f_ex + 3, 1.0, 1.0), (514, 1.0, 1.0), (518, 1.0, 0.0), (534, 1.0, 0.0), (546, 0.0, 0.0), (560, 0.0, 0.0)): sk_in.value, sk_ex.value = vi, ve; sk_in.keyframe_insert("value", frame=fr); sk_ex.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(single.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(single, [(1, 560)], total_frames=tf)
    exit_origin = Vector((0.0, float(C.Y_SINGLE_BACK) + 0.012, float(C.Z_LINE)))
    puffs = [_build_puff_wisp("P16_Single_EntryPuff", Vector((0.0, float(C.Y_SINGLE_FRONT) - 0.004, float(C.Z_LINE))), col, f_in, 412, tf, -1.0, 0.045, 0.09, 0.28, 0.08), _build_puff_wisp("P16_Single_ExitPuff_A", exit_origin + Vector((0.0, 0.010, 0.0)), col, f_ex, b1d_end, tf, 1.0, 0.072, 0.16, 0.26, 0.22), _build_puff_wisp("P16_Single_ExitPuff_B", exit_origin + Vector((0.0, 0.042, 0.014)), col, f_ex + 4, b1d_end, tf, 1.0, 0.090, 0.22, 0.22, 0.34)]
    exit_vfx = _build_exit_tear_and_cotton(col, exit_origin, tick_maps, f_ex, b1d_end, tf)
    stack_objs, stack_mats, tints, c_sides = [], [], ((0.86, 0.80, 0.71, 1.0), (0.82, 0.76, 0.67, 1.0), (0.88, 0.82, 0.73, 1.0)), ((1,), (-1, 1), (-1,))
    kf_frs = sorted(set(list(range(561, 622, 2)) + [561, 570, 590, 606, 612, 660, 672, 742, 1177, 1248]))
    for i in range(int(C.N_MATTRESSES)):
        obj = _make_plush_mattress_mesh(f"P16_Stack_M{i + 1}", hx, hh, thk, 40 + i * 17, col, dz_hit=dz_hit, compress_sides=c_sides[i])
        mat_i, _ = _build_ticking_mat(f"Mat_P16_StackTicking_M{i + 1}", tick_maps, tints[i % len(tints)], thk * 0.5); obj.data.materials[0], obj.data.materials[1] = mat_i, m_piping
        yb, x0, f_a, f_b, y_n = float(C.mattress_stack_y(i)), (0.0 if i == 0 else (-0.36 if i == 1 else 0.36)), (561.0 if i == 0 else (564.0 if i == 1 else 572.0)), (570.0 if i == 0 else (590.0 if i == 1 else 606.0)), (0.004 if i == 0 else (-0.004 if i == 2 else 0.0))
        sk_c = obj.data.shape_keys.key_blocks["ContactCompress"]
        for fr in kf_frs:
            pr, cp = SA.smoothstep(f_a, f_b, float(fr)), SA.smoothstep(592.0, 610.0, float(fr))
            obj.location = Vector((x0 * (1.0 - pr), yb + y_n * cp, float(C.Z_MATTRESS_CENTER))); obj.keyframe_insert("location", frame=fr); sk_c.value = cp; sk_c.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",)); SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(obj, [(561, 742), (1177, int(C.TOWER_SWAP_FRAME) - 1)], total_frames=tf); stack_objs.append(obj); stack_mats.append(mat_i)
    swap_f, cx, cy, tower_root, tower_objs = int(C.TOWER_SWAP_FRAME), float(C.TOWER_CENTER_XY[0]), float(C.TOWER_CENTER_XY[1]), bpy.data.objects.new("P16_Tower_Root", None), []
    col.objects.link(tower_root); m_tower, _ = _build_ticking_mat("Mat_P16_TowerTicking", tick_maps, (0.85, 0.79, 0.70, 1.0), thk * 0.515, tower_boost=True)
    for i in range(int(C.N_MATTRESSES)):
        tm = _make_plush_mattress_mesh(f"P16_Tower_M{i + 1}", 0.880, hh, thk * 1.03, 90 + i * 13, col); tm.data.materials[0], tm.data.materials[1] = m_tower, m_piping
        tm.parent, tm.location, tm.rotation_euler = tower_root, Vector((cx, cy, float(C.Z_BED_FRAME_TOP) + (i + 0.5) * thk)), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"); SA.keyframe_visibility(tm, [(swap_f, tf)], total_frames=tf); tower_objs.append(tm)
    duvet, pillows, m_duv, m_pil = _make_tower_duvet_and_pillows(tower_root, col, float(C.Z_TOWER_TOP), cx, cy, duvet_maps, tick_maps, tf=tf)
    ladder_root, ladder_parts, m_wood = _build_wooden_ladder(col, Vector(C.LADDER_BASE_POS), Vector(C.LADDER_TOP_POS), wood_maps)
    for o in [duvet, *pillows, ladder_root, *ladder_parts]: SA.keyframe_visibility(o, [(swap_f, tf)], total_frames=tf)
    return {"single_mattress": single, "single_cutaway_node": cut_node, "single_puffs": puffs, "exit_tear": exit_vfx["tear"], "exit_cotton": exit_vfx["cotton"], "exit_smoke": exit_vfx["smoke"], "stack_mattresses": stack_objs, "stack_m1": stack_objs[0], "stack_m2": stack_objs[1], "stack_m3": stack_objs[2], "tower_root": tower_root, "tower_mattresses": tower_objs, "tower_duvet": duvet, "tower_pillows": pillows, "ladder": ladder_root, "ladder_parts": ladder_parts, "materials": {"single_ticking": m_single, "stack_ticking": stack_mats, "tower_ticking": m_tower, "piping": m_piping, "duvet": m_duv, "pillow": m_pil, "ladder_wood": m_wood}}
