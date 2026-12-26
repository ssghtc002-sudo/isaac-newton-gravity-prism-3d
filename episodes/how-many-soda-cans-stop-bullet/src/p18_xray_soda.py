"""p18_xray_soda.py — Beats 4A-4B 72mm Optical X-Ray Portal, Translucent Cola & Beat 5 Can #11 64-seg Cutaway (<=350L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p18_contract as _C_DEFAULT  # noqa: E402
import p18_xray_vfx as _XVFX  # noqa: E402
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
_X_BEZ = 0.0450  # CAN_RAD (0.0330) + 0.0120m (+8.5mm toward +X camera -> zero petal clipping!)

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
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None: [setattr(bs.inputs[k], "default_value", v) for k, v in kw.items() if k in bs.inputs]
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in sorted(dict(keys).items()): sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None)
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any = None, cull_bf: bool = False) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if cull_bf:
        geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True, face_plus_x: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if face_plus_x: bm.normal_update(); [f.normal_flip() for f in bm.faces if f.normal.x < -0.05]
    else: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = smooth
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _ap_scale(C: Any, fr: float) -> float: return 0.42 + 0.58 * float(C.xray_weight_at(float(fr)))
def _lens_y_offset(fr: float) -> float:
    _ = fr; return 0.0
def _radial_cone(nt: Any, lens_root: Any, ap_keys: Any, xc_keys: Any, cs: float = 1.0) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    xc = nt.nodes.new("ShaderNodeValue"); _kf_sock(xc.outputs[0], xc_keys, nt)
    dx_cam = _mn(nt, "MAXIMUM", _mn(nt, "SUBTRACT", xc.outputs[0], _mn(nt, "MULTIPLY", sep.outputs["X"], cs)), 0.12)
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt)
    return _mn(nt, "DIVIDE", _mn(nt, "MULTIPLY", dist.outputs["Value"], _mn(nt, "DIVIDE", _mn(nt, "SUBTRACT", xc.outputs[0], _X_BEZ), dx_cam)), ap.outputs[0])
def _clip_fac(nt: Any, lr: Any, ap_keys: Any, xc_keys: Any, clip_r: float, cs: float) -> Any:
    return _mr(nt, _radial_cone(nt, lr, ap_keys, xc_keys, cs), clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0) if (lr and ap_keys and xc_keys and clip_r > 0.0) else None
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _walk(x: Any) -> None:
        if isinstance(x, bpy.types.Object):
            for o in (x, *getattr(x, "children_recursive", ())):
                if id(o) not in seen: seen.add(id(o)); found.append(o)
        elif isinstance(x, dict): [(_walk(v)) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [(_walk(v)) for v in x]
    _walk(item); return found
def _clear_vis_fcurves(obj: Any) -> None:
    ad = getattr(obj, "animation_data", None)
    if not ad or not ad.action: return
    for bag in [getattr(ad.action, "fcurves", None)] + [cb.fcurves for ly in getattr(ad.action, "layers", ()) for st in getattr(ly, "strips", ()) for cb in getattr(st, "channelbags", ())]:
        if bag is None: continue
        for fc in [f for f in list(bag) if f.data_path in ("hide_render", "hide_viewport")]: bag.remove(fc)
def _resolve_cans(cans: Any, C: Any) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object]]:
    seq = list(cans) if isinstance(cans, (list, tuple)) else next((list(cans[k]) for k in ("cans", "can_list", "can_roots", "can_objs", "objects", "items") if isinstance(cans, dict) and isinstance(cans.get(k), (list, tuple))), [])
    c1_10, c11 = [], []
    if len(seq) >= 11:
        for idx in range(10): c1_10.extend(_extract_objs(seq[idx]))
        c11 = _extract_objs(seq[10])
    else:
        for o in bpy.data.objects:
            if "can" not in o.name.lower() or "xray" in o.name.lower() or "cutaway" in o.name.lower(): continue
            wy = float(o.matrix_world.translation.y) if hasattr(o, "matrix_world") else float(o.location.y)
            if abs(wy - float(C.Y_CAN11_CENTER)) < 0.018: c11.extend(_extract_objs(o))
            elif wy < float(C.Y_CAN11_FRONT) - 0.004: c1_10.extend(_extract_objs(o))
    def _dd(xs: list[Any]) -> list[Any]:
        s = set(); return [o for o in xs if not (id(o) in s or s.add(id(o)))]
    return _dd(c1_10), _dd(c11), _dd([o for o in (c1_10 + c11) if o.type == "MESH"])
def _inject_portal_punch(objs: list[bpy.types.Object], lr: Any, ap_keys: Any, xc_keys: Any, hole_r: float, f0: int, f1: int, tf: int, cs: float) -> int:
    cloned: dict[int, Any] = {}
    for o in objs:
        for slot in o.material_slots:
            orig_m = slot.material
            if not orig_m or not orig_m.use_nodes: continue
            if id(orig_m) in cloned: slot.material = cloned[id(orig_m)]; continue
            mat = orig_m.copy(); mat.name = f"{orig_m.name}_XRayPunch"; cloned[id(orig_m)] = slot.material = mat; nt = mat.node_tree
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
            if out is None: continue
            orig = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
            en = nt.nodes.new("ShaderNodeValue")
            _kf_sock(en.outputs[0], [(1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (min(tf, f1 + 1), 0.0), (tf, 0.0)], nt, interp="CONSTANT")
            in_h = _mn(nt, "MULTIPLY", _mr(nt, _radial_cone(nt, lr, ap_keys, xc_keys, cs), hole_r - 0.0004, hole_r + 0.0004, 1.0, 0.0), en.outputs[0], True)
            tr, mx, lp, tr_s, mx_s = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            nt.links.new(in_h, mx.inputs["Fac"]); nt.links.new(orig, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
            nt.links.new(_mn(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], in_h, True), mx_s.inputs["Fac"])
            nt.links.new(mx.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return len(cloned)
def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll_col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    [ll_col.objects.link(o) for o in objs if o is not None and o.name not in ll_col.objects]
    [setattr(lo.light_linking, "receiver_collection", ll_col) for lo in lights if lo is not None and hasattr(lo, "light_linking")]
    return ll_col
def _area_light(name: str, parent: Any, col: Any, loc: tuple[float, float, float], aim: tuple[float, float, float], lcol: tuple[float, float, float], pwr: float, sz: float, vis: tuple[int, int], tf: int, shadow: bool = True) -> tuple[bpy.types.Object, Any]:
    ld = bpy.data.lights.new(name, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", sz, lcol, pwr
    if hasattr(ld, "spread"): ld.spread = math.radians(108.0)
    if not shadow and hasattr(ld, "use_shadow"): ld.use_shadow = False
    lo = bpy.data.objects.new(name, ld); lo.parent, lo.location = parent, Vector(loc)
    lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = True  # Light-linked tiny micro light -> backlit brushed metal!
    lo.rotation_euler = Vector(aim).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo); SA.keyframe_visibility(lo, [vis], total_frames=tf); return lo, ld

def _mat_metal(name: str, ref_obj: Any, kind: str, lr: Any = None, ap_keys: Any = None, xc_keys: Any = None, clip_r: float = 0.0, cs: float = 1.0) -> bpy.types.Material:
    cfg = {"red": ((0.44, 0.010, 0.009, 1.0), (0.64, 0.022, 0.018, 1.0), 0.86, 0.20, 0.55, 140.0, (8.0, 22.0, 6.0), 0.06),
           "silver": ((0.72, 0.64, 0.54, 1.0), (0.90, 0.84, 0.74, 1.0), 0.52, 0.42, 0.06, 200.0, (8.0, 22.0, 6.0), 0.06),
           "can11_in": ((0.14, 0.095, 0.062, 1.0), (0.24, 0.165, 0.105, 1.0), 0.70, 0.36, 0.06, 200.0, (8.0, 22.0, 6.0), 0.06),
           "xray_in": ((0.14, 0.095, 0.062, 1.0), (0.24, 0.165, 0.105, 1.0), 0.70, 0.42, 0.0, 200.0, (8.0, 22.0, 6.0), 0.06),
           "seam": ((0.032, 0.018, 0.010, 1.0), (0.055, 0.032, 0.018, 1.0), 0.20, 0.85, 0.0, 120.0, (8.0, 14.0, 8.0), 0.04),
           "titanium": ((0.14, 0.16, 0.19, 1.0), (0.30, 0.33, 0.37, 1.0), 0.94, 0.22, 0.05, 180.0, (24.0, 6.0, 24.0), 0.10)}[kind]
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = cfg[5], 6.5, cfg[7], 0.0002
    nt.links.new(_tex_vec(nt, ref_obj, cfg[6]), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], cfg[0], cfg[1]), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=cfg[2], Roughness=cfg[3], Anisotropic=0.55, **{"Coat Weight": cfg[4], "Coat Roughness": 0.06})
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip_fac(nt, lr, ap_keys, xc_keys, clip_r, cs)); return m
def _mat_dark_cola(name: str, ref_obj: Any, density: float = 18.0, lr: Any = None, ap_keys: Any = None, xc_keys: Any = None, clip_r: float = 0.0, cs: float = 1.0, vol_col: tuple[float, ...] = (0.38, 0.12, 0.02, 1.0), trans: float = 0.92, ior: float = 1.06, base_col: tuple[float, ...] = (0.76, 0.44, 0.16, 1.0)) -> bpy.types.Material:
    """TIR-proof translucent dark-caramel cola (`Backfacing->Transparent`, `IOR=1.06`, `VolumeAbsorption`, ZERO black TIR void)."""
    _ = ref_obj
    m, nt, out = _new_mat(name); bs, va = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeVolumeAbsorption")
    _set_bsdf(bs, Metallic=0.0, Roughness=0.03, IOR=ior, **{"Base Color": base_col, "Transmission Weight": trans, "Subsurface Weight": 0.0, "Specular IOR Level": 0.50, "Coat Weight": 0.38, "Coat Roughness": 0.02})
    cf = _clip_fac(nt, lr, ap_keys, xc_keys, clip_r, cs); _wire_fade(nt, bs.outputs["BSDF"], out, fac=cf, cull_bf=True)
    va.inputs["Color"].default_value = vol_col
    if cf is not None: nt.links.new(_mn(nt, "MULTIPLY", cf, density), va.inputs["Density"])
    else: va.inputs["Density"].default_value = float(density)
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"]); return m
def _mat_co2_bubbles(name: str, lr: Any = None, ap_keys: Any = None, xc_keys: Any = None, clip_r: float = 0.0, cs: float = 1.0) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs, **{"Base Color": (1.0, 0.94, 0.80, 1.0), "Metallic": 0.0, "Roughness": 0.02, "IOR": 1.05, "Transmission Weight": 0.94, "Specular IOR Level": 0.65, "Coat Weight": 0.78, "Coat Roughness": 0.015})
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip_fac(nt, lr, ap_keys, xc_keys, clip_r, cs)); return m

def _add_half_can_shell(bm: Any, yc: float, z0: float, r_out: float, h: float, wt: float, n_seg: int = 28, bevel_cut: bool = False, contoured: bool = False, ang_pad: float = 0.0, in_mat: int = 1, bev_off: float = 0.00042) -> None:
    if contoured:
        prof = [(0.0072, 0.0165), (0.0016, 0.0242), (0.0000, 0.0258), (0.0015, 0.0282), (0.0064, 0.0316), (0.0112, r_out)] + [(SA.lerp(0.015, h - 0.020, j / 28.0), r_out) for j in range(29)] + [(h - 0.016, r_out), (h - 0.0125, r_out * 0.965), (h - 0.0082, r_out * 0.900), (h - 0.0044, r_out * 0.822), (h - 0.0020, r_out * 0.818), (h - 0.0004, r_out * 0.842), (h, r_out * 0.815), (h - 0.0025, r_out * 0.775), (h - 0.0048, r_out * 0.760)]
    else:
        prof = [(0.0, r_out * 0.84), (0.007, r_out)] + [(SA.lerp(0.014, h - 0.016, j / 16.0), r_out) for j in range(17)] + [(h - 0.006, r_out * 0.88), (h, r_out * 0.82)]
    a0, a_span = 0.5 * math.pi - ang_pad, math.pi + 2.0 * ang_pad
    out_r = [[bm.verts.new((rr * math.cos(a), yc + rr * math.sin(a), z0 + dz)) for s in range(n_seg + 1) for a in (a0 + a_span * s / float(n_seg),)] for dz, rr in prof]
    in_r = [[bm.verts.new((max(0.003, rr - wt) * math.cos(a), yc + max(0.003, rr - wt) * math.sin(a), z0 + max(0.0035, dz))) for s in range(n_seg + 1) for a in (a0 + a_span * s / float(n_seg),)] for dz, rr in prof]
    for k in range(len(prof) - 1):
        for s in range(n_seg):
            bm.faces.new((out_r[k][s], out_r[k][s + 1], out_r[k + 1][s + 1], out_r[k + 1][s])).material_index = 0
            bm.faces.new((in_r[k][s + 1], in_r[k][s], in_r[k + 1][s], in_r[k + 1][s + 1])).material_index = in_mat
        for end_s, rev in ((0, False), (n_seg, True)):
            q = (out_r[k][end_s], out_r[k + 1][end_s], in_r[k + 1][end_s], in_r[k][end_s]); bm.faces.new(q if rev else q[::-1]).material_index = 1
    vc_b = bm.verts.new((r_out * math.sin(ang_pad) - 0.0005, yc, z0 + 0.0082))
    for s in range(n_seg):
        for q in ((out_r[-1][s], out_r[-1][s + 1], in_r[-1][s + 1], in_r[-1][s]), (out_r[0][s + 1], out_r[0][s], in_r[0][s], in_r[0][s + 1]), (vc_b, in_r[0][s], in_r[0][s + 1])): bm.faces.new(q).material_index = 1
    if bevel_cut:
        cut_v = {out_r[k][e] for k in range(len(prof)) for e in (0, n_seg)} | {in_r[k][e] for k in range(len(prof)) for e in (0, n_seg)}
        cut_e = [e for e in bm.edges if e.verts[0] in cut_v and e.verts[1] in cut_v]
        if cut_e: bmesh.ops.bevel(bm, geom=cut_e, offset=bev_off, segments=2, affect="EDGES", clamp_overlap=True)
def _add_soda_volume(bm_s: Any, yc: float, z_lo: float, z_hi: float, rs: float, ny: int, nz: int, x_cut: float, meniscus: bool = False) -> None:
    """Optically smooth closed cutaway dark-caramel liquid volume (`rs` cleanly >=0.6mm inside `r_in`, ZERO coplanar overlap)."""
    ns_arc = max(24, ny)
    front = [[bm_s.verts.new((x_cut, vy, vz)) for iy in range(ny + 1) for vy in (yc + SA.lerp(-rs, rs, iy / float(ny)),)] for iz in range(nz + 1) for vz in (SA.lerp(z_lo, z_hi, iz / float(nz)),)]
    back = [[bm_s.verts.new((rs * math.cos(a), yc + rs * math.sin(a), vz)) for k in range(ns_arc + 1) for a in (1.5 * math.pi - math.pi * k / float(ns_arc),)] for iz in range(nz + 1) for vz in (SA.lerp(z_lo, z_hi, iz / float(nz)),)]
    for iz in range(nz):
        for iy in range(ny): bm_s.faces.new((front[iz][iy], front[iz][iy + 1], front[iz + 1][iy + 1], front[iz + 1][iy]))
        for k in range(ns_arc): bm_s.faces.new((back[iz][k + 1], back[iz][k], back[iz + 1][k], back[iz + 1][k + 1]))
        bm_s.faces.new((back[iz][0], front[iz][0], front[iz + 1][0], back[iz + 1][0]))
        bm_s.faces.new((front[iz][ny], back[iz][ns_arc], back[iz + 1][ns_arc], front[iz + 1][ny]))
    for iy in range(min(ny, ns_arc)):
        if meniscus:
            z_w = 0.0012 * math.sin(iy * 0.85); front[nz][iy].co.z += z_w; back[nz][iy].co.z += z_w * 0.6
        bm_s.faces.new((front[nz][iy], front[nz][iy + 1], back[nz][iy + 1], back[nz][iy]))
        bm_s.faces.new((back[0][iy], back[0][iy + 1], front[0][iy + 1], front[0][iy]))
def _build_bubbles(name: str, col: Any, parent: Any, m_bub: Any, ycs: list[float], n_per: int, z_lo: float, z_hi: float, zl: float, r: float, x_max: float, seed: int, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    rng, bm, meta = random.Random(seed), bmesh.new(), []
    for yc in ycs:
        for _ in range(n_per):
            dy, dz = rng.uniform(-r * 0.86, r * 0.86), rng.uniform(z_lo, z_hi); mx = math.sqrt(max(1e-6, r * r - dy * dy))
            bx, rad, v0 = rng.uniform(-mx * 0.65, x_max), rng.uniform(0.00034, 0.00095), len(bm.verts)
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation((bx, yc + dy, dz))); meta.append((v0, len(bm.verts), yc + dy, dz))
    o = _finish_mesh(name, bm, [m_bub], col, parent, shadow=False); o.shape_key_add(name="Basis", from_mix=False); sk_r = o.shape_key_add(name="Fizz_Rise", from_mix=False)
    for v0, v1, cy, cz in meta:
        off = Vector((0.0, 0.0014 * math.sin(cy * 85.0), min(0.015, max(0.004, (z_hi + 0.003) - cz))))
        for idx in range(v0, v1): sk_r.data[idx].co = o.data.vertices[idx].co + off
    for fr, val in ((vis[0], 0.0), (vis[1], 1.0)): sk_r.value = val; sk_r.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
def _build_xray_can_row(col: Any, row_root: Any, mats: tuple[Any, ...], C: Any, vis: tuple[int, int], tf: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    m_red, m_sil, m_seam, m_in, m_soda = mats; z0, r, h, zl = float(C.Z_TABLE_TOP), float(C.CAN_RAD), float(C.CAN_HEIGHT), float(C.Z_LINE)
    bm_w, bm_s = bmesh.new(), bmesh.new()
    for i in range(11):
        yc = float(C.can_center_y(i)); _add_half_can_shell(bm_w, yc, z0, r, h, 0.0012, n_seg=64, in_mat=3)
        _add_soda_volume(bm_s, yc, z0 + 0.006, z0 + h - 0.010, r - 0.0020, 48, 20, 0.0010)
        if i < 10:
            # Recessed matte dark inter-can shadow baffle behind 2mm junction (blocks tan fence bleed, zero bright seam strip!)
            yg = yc + r + 0.0010
            bv = [bm_w.verts.new(p) for p in ((-0.028, yg - 0.0018, z0 + 0.005), (-0.028, yg + 0.0018, z0 + 0.005), (-0.028, yg + 0.0018, z0 + h - 0.006), (-0.028, yg - 0.0018, z0 + h - 0.006))]
            bm_w.faces.new(bv).material_index = 2
    walls_o = _finish_mesh("Hero_P18_XRay_CanWalls", bm_w, [m_red, m_sil, m_seam, m_in], col, row_root, shadow=False)
    soda_o = _finish_mesh("Hero_P18_XRay_SodaLiquid", bm_s, [m_soda], col, row_root, shadow=False)
    walls_o.shape_key_add(name="Basis", from_mix=False)
    for zi in range(10):
        yw = float(C.can_center_y(zi)) + r; f_hit = next((fr for fr in range(vis[0], vis[1] + 1) if float(C.bullet_pos_at(float(fr))[1]) >= yw - 0.008), vis[1])
        sk = walls_o.shape_key_add(name=f"WallBreach_{zi:02d}", from_mix=False)
        for idx, v in enumerate(walls_o.data.vertices):
            wy = float(v.co.y); dyw = abs(wy - (yw + 0.001))
            if dyw < 0.008 and float(v.co.x) > -0.024:
                dz = float(v.co.z) - zl; w = math.exp(-((dz / 0.0135) ** 2)) * (1.0 - SA.smoothstep(0.002, 0.008, dyw))
                sgn_z = (1.0 if dz >= 0.0 else -1.0) * (1.0 - math.exp(-abs(dz) / 0.0025))
                sk.data[idx].co = Vector((v.co.x - 0.0025 * w, wy + 0.0072 * w, v.co.z + sgn_z * 0.0068 * w))
        for fr in (vis[0], max(vis[0], f_hit - 6), min(vis[1], f_hit + 2), min(vis[1], f_hit + 14), vis[1]):
            sk.value = SA.smoothstep(float(f_hit - 6), float(f_hit + 12), float(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(walls_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    for o in (walls_o, soda_o): SA.keyframe_visibility(o, [vis], total_frames=tf)
    return walls_o, soda_o
def _build_xray_lens(col: Any, lens_root: Any, row_root: Any, C: Any, ap_frs: list[int], ap_keys: Any, xc_keys: Any, xw_keys: Any, vis: tuple[int, int], tf: int) -> dict[str, Any]:
    cs, lr, ns_r = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), float(C.XRAY_LENS_RAD), 72
    m_bz, (m_rm, nt_r, out_r) = _mat_metal("Mat_P18_XRay_TitaniumBezel", row_root, "titanium"), _new_mat("Mat_P18_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.96, 0.50, 0.08, 1.0), (1.0, 0.80, 0.34, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.40, 0.95), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
    _wire_fade(nt_r, em_r.outputs["Emission"], out_r, _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.45, 1.0))
    def _anim(o: bpy.types.Object) -> bpy.types.Object:
        for fr in ap_frs:
            if vis[0] <= fr <= vis[1]: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((cs * (_X_BEZ + dx), (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (math.tau * i / float(ns_r),)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)]))
        return _anim(_finish_mesh(name, bm, [mat], col, lens_root, shadow=False))
    bz_o = _torus("Hero_P18_XRay_TitaniumBezel", m_bz, ((-0.0005, 0.0014), (0.0012, 0.0030), (0.0034, 0.0030), (0.0042, 0.0012), (0.0042, -0.0032), (-0.0005, -0.0032)))
    rm_o = _torus("Hero_P18_XRay_OpticRim", m_rm, ((-0.0009, 0.0004), (-0.0005, 0.0012), (0.0, 0.0012), (0.0002, 0.0002), (0.0002, -0.0009), (-0.0009, -0.0009)))
    rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P18_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.96, 0.98, 1.0, 1.0), 0.04, 0.05
    r_gl = 0.0355; edge_r = _mn(nt_g, "POWER", _mr(nt_g, _radial_cone(nt_g, lens_root, ap_keys, xc_keys, cs), r_gl * 0.84, r_gl, 0.0, 1.0), 2.6, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.01, 0.045), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * (_X_BEZ + 0.0012), 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * (_X_BEZ + 0.0010 + 0.0002 * (1.0 - u * u)), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.28, 0.60, 0.85, 1.0)]
    for i in range(ns_r): bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r]))
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r): bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r]))
    gl_o = _anim(_finish_mesh("Hero_P18_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False, face_plus_x=True)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    lights = []
    for lname, lloc, laim, lcol, pwr, lsz, shd in (("L_P18_XRayMicroKey", (cs * 0.14, -0.14, 0.16), (-cs * 0.14, 0.14, -0.16), (1.0, 0.88, 0.68), 1.4, 0.055, True), ("L_P18_XRayMicroRim", (cs * 0.12, 0.15, -0.10), (-cs * 0.12, -0.15, 0.10), (1.0, 0.66, 0.24), 0.9, 0.055, True), ("L_P18_XRayColaPrevFill", (cs * 0.14, -0.025, 0.065), (-cs * 0.14, 0.025, -0.025), (1.0, 0.65, 0.22), 0.68, 0.110, False)):
        lo, ld = _area_light(lname, lens_root, col, lloc, laim, lcol, 0.0, lsz, vis, tf, shadow=shd)
        if not shd: ld.shape = "DISK"
        for fr in ap_frs:
            ld.energy = pwr * (0.35 + 0.65 * float(C.xray_weight_at(float(fr)))); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_lights": lights}

def _build_can11_cutaway(col: Any, C: Any, vis: tuple[int, int], tf: int, h_fx: dict[str, Any]) -> dict[str, Any]:
    rt = bpy.data.objects.new("Hero_P18_Can11CutawayRoot", None); rt.location = Vector((0.0, float(C.Y_CAN11_CENTER), float(C.Z_TABLE_TOP)))
    rt.hide_render = rt.hide_viewport = True; col.objects.link(rt)
    r, h, zl_l, z_top = float(C.CAN_RAD), float(C.CAN_HEIGHT), float(C.Z_LINE) - float(C.Z_TABLE_TOP), float(C.CAN_HEIGHT) - 0.011
    m_red, m_sil, m_in = _mat_metal("Mat_P18_Can11_RedAlum", rt, "red"), _mat_metal("Mat_P18_Can11_SilverAlum", rt, "silver"), _mat_metal("Mat_P18_Can11_InnerDarkAlum", rt, "can11_in")
    m_soda = _mat_dark_cola("Mat_P18_Can11_DarkCola", rt, density=42.0, vol_col=(0.28, 0.065, 0.008, 1.0), trans=0.98, ior=1.06, base_col=(0.82, 0.48, 0.16, 1.0))
    m_bub = _mat_co2_bubbles("Mat_P18_Can11_CO2Bubbles")
    bm_c, bm_s = bmesh.new(), bmesh.new()
    _add_half_can_shell(bm_c, 0.0, 0.0, r, h, 0.00095, n_seg=64, bevel_cut=True, contoured=True, ang_pad=0.14, in_mat=2, bev_off=0.00022)
    _add_soda_volume(bm_s, 0.0, 0.008, z_top, r - 0.0012, 28, 28, 0.0028, meniscus=True)
    shell_o = _finish_mesh("Hero_P18_Can11_CutawayShell", bm_c, [m_red, m_sil, m_in], col, rt, shadow=True); shell_o.shape_key_add(name="Basis", from_mix=False)
    sk_dent, sk_ent = shell_o.shape_key_add(name="Rear_Dent", from_mix=False), shell_o.shape_key_add(name="Front_Entry", from_mix=False)
    for idx, v in enumerate(shell_o.data.vertices):
        if v.co.y > r * 0.45:
            y_w = SA.smoothstep(r * 0.45, r * 0.85, float(v.co.y)); dm = math.exp(-((math.hypot(v.co.x, v.co.z - zl_l) / 0.0148) ** 2)) * y_w
            sk_dent.data[idx].co = Vector((v.co.x, v.co.y + 0.0088 * dm, v.co.z + (v.co.z - zl_l) * 0.06 * dm))
        if v.co.y < -r * 0.50:
            y_w = SA.smoothstep(-r * 0.50, -r * 0.85, float(v.co.y)); dz, ang_e = float(v.co.z) - zl_l, math.atan2(float(v.co.z) - zl_l, float(v.co.x) - 0.0001)
            w = math.exp(-((math.hypot(v.co.x, dz) / 0.0125) ** 2)) * y_w; jag = 1.0 + 0.24 * math.sin(6.0 * ang_e + 0.5)
            sk_ent.data[idx].co = Vector((v.co.x - 0.0018 * w, v.co.y + 0.0105 * w * jag, v.co.z + (1.0 if dz >= 0.0 else -1.0) * 0.0056 * w * jag))
    f_ent, f_stp, f_drp = int(C.EV["can11_entry"]), int(C.EV["bullet_stop"]), int(C.EV["bullet_drop_floor"])
    for sk, keys in ((sk_ent, ((vis[0], 0.0), (f_ent - 5, 0.0), (f_ent, 0.88), (f_ent + 6, 1.0), (vis[1], 1.0))), (sk_dent, ((vis[0], 0.0), (f_stp - 18, 0.0), (f_stp - 6, 0.45), (f_stp, 1.0), (vis[1], 1.0)))):
        for fr, val in keys: sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(shell_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    soda_o = _finish_mesh("Hero_P18_Can11_SodaInterior", bm_s, [m_soda], col, rt, shadow=False)
    soda_o.shape_key_add(name="Basis", from_mix=False); sk_sl = soda_o.shape_key_add(name="Impact_Slosh", from_mix=False)
    for idx, v in enumerate(soda_o.data.vertices):
        sk_sl.data[idx].co = Vector((v.co.x, v.co.y, v.co.z + 0.0034 * SA.smoothstep(z_top - 0.016, z_top, v.co.z) * math.sin(v.co.y * 85.0)))
    for fr, val in ((vis[0], 0.0), (f_stp, 1.0), (f_drp, 0.55), (vis[1], 0.25)): sk_sl.value = val; sk_sl.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(soda_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    bub_o = _build_bubbles("Hero_P18_Can11_CO2Bubbles", col, rt, m_bub, [0.0], 170, 0.012, z_top - 0.006, zl_l, r - 0.0022, 0.0014, 181105, vis, tf)
    wk_d = _XVFX.build_can11_wake_and_entry_petals(col, rt, m_red, m_sil, m_bub, C, vis, tf, h_fx)
    lo, _ = _area_light("L_P18_Can11BackGlow", rt, col, (0.14, -0.04, 0.08), (-0.14, 0.04, -0.02), (1.0, 0.65, 0.22), 0.60, 0.08, vis, tf, shadow=False)
    for o in (shell_o, soda_o): SA.keyframe_visibility(o, [vis], total_frames=tf)
    return {"can11_root": rt, "can11_shell": shell_o, "can11_soda": soda_o, "can11_bubbles": bub_o, "can11_light": lo, **wk_d}

def build_xray_soda(scene: Any, col: Any, cans: Any = None, can12_hero: Any = None, bullet_obj: Any = None, C: Any = None) -> dict[str, Any]:
    """Build anchored 72mm Optical X-Ray Portal (f637..1014), 64-seg Can #11 Cutaway (f1015..1182) & unified caramel VFX."""
    C = _C_DEFAULT if C is None else C; tf, cs = int(C.TOTAL_FRAMES), (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 32)
    f4_0, f4_1, f5_0, f5_1 = int(C.BEATS["4A_XRAY_SHOCKWAVE"][0]), int(C.BEATS["4B_XRAY_MUSHROOM_DRAG"][1]), int(C.BEATS["5_CAN11_DEAD_STOP"][0]), int(C.BEATS["5_CAN11_DEAD_STOP"][1])
    vis4, vis5 = (f4_0, f4_1), (f5_0, f5_1)
    row_root, lens_root, cav_root = (bpy.data.objects.new(n, None) for n in ("Hero_P18_XRayRowRoot", "Hero_P18_XRayLensRoot", "Hero_P18_XRayCavRoot"))
    for rt in (row_root, lens_root, cav_root): rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.022, True, True; col.objects.link(rt)
    for fr in sorted(set([1, f4_0 - 1] + list(range(f4_0, f4_1 + 1)) + [min(tf, f4_1 + 1), tf])):
        by = float(C.bullet_pos_at(float(fr))[1]); lens_root.location, cav_root.location = Vector((0.0, by + _lens_y_offset(float(fr)), float(C.Z_LINE))), Vector((0.0, by, float(C.Z_LINE)))
        lens_root.keyframe_insert("location", frame=fr); cav_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp([lens_root, cav_root], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([lens_root, cav_root], "CONSTANT", frames=[f4_0 - 1, f4_1])
    f_xs, f_xm, f_xe = int(C.EV["xray_start"]), int(C.EV["xray_mid"]), int(C.EV["xray_end"])
    ap_frs = sorted(set([1, f4_0 - 1] + list(range(f4_0, f_xs + 6)) + [f_xm] + list(range(f_xe - 2, f4_1 + 1)) + [min(tf, f4_1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr)))) for fr in ap_frs]
    xc_keys = [(1, 0.640), (f4_0, float(C.camera_pose_tuple(float(f4_0))[0][0])), (f_xm, float(C.camera_pose_tuple(float(f_xm))[0][0])), (f4_1, float(C.camera_pose_tuple(float(f4_1))[0][0])), (tf, 0.520)]
    lr, r_clip = float(C.XRAY_LENS_RAD), float(C.XRAY_LENS_RAD) - 0.0006; c1_10, c11_objs, c1_11_meshes = _resolve_cans(cans, C)
    for o in c1_10: _clear_vis_fcurves(o); SA.keyframe_visibility(o, [(1, tf)], total_frames=tf)
    for o in c11_objs: _clear_vis_fcurves(o); SA.keyframe_visibility(o, [(1, f5_0 - 1), (f5_1 + 1, tf)], total_frames=tf)
    punched = _inject_portal_punch(c1_11_meshes, lens_root, ap_keys, xc_keys, lr - 0.0004, f4_0, f4_1, tf, cs)
    m_red, m_sil, m_seam, m_in = (_mat_metal(f"Mat_P18_XRay_{k}", row_root, tk, lens_root, ap_keys, xc_keys, r_clip, cs) for k, tk in (("Red", "red"), ("Silver", "silver"), ("Seam", "seam"), ("InnerDarkAlum", "xray_in")))
    m_soda, m_bub = _mat_dark_cola("Mat_P18_XRay_DarkCola", row_root, 40.0, lens_root, ap_keys, xc_keys, r_clip, cs, vol_col=(0.28, 0.065, 0.008, 1.0), trans=0.98, ior=1.06, base_col=(0.82, 0.48, 0.16, 1.0)), _mat_co2_bubbles("Mat_P18_XRay_CO2Bubbles", lens_root, ap_keys, xc_keys, r_clip, cs)
    walls_o, soda_o = _build_xray_can_row(col, row_root, (m_red, m_sil, m_seam, m_in, m_soda), C, vis4, tf)
    bub_o = _build_bubbles("Hero_P18_XRay_CO2Bubbles", col, row_root, m_bub, [float(C.can_center_y(i)) for i in range(11)], 46, float(C.Z_LINE) - 0.044, float(C.Z_LINE) + 0.044, float(C.Z_LINE), float(C.CAN_RAD) - 0.003, 0.0008, 180418, vis4, tf)
    h = {"new_mat": _new_mat, "mn": _mn, "mr": _mr, "mix_c": _mix_c, "kf_sock": _kf_sock, "wire_fade": _wire_fade, "radial_cone": _radial_cone, "finish_mesh": _finish_mesh, "mat_co2_bubbles": _mat_co2_bubbles, "mat_dark_cola": _mat_dark_cola, "clear_vis": _clear_vis_fcurves, "set_bsdf": _set_bsdf}
    cav_objs, lens_d, c11_d = _XVFX.build_cavitation_wake(col, cav_root, lens_root, C, ap_keys, xc_keys, xw_keys, r_clip, cs, vis4, tf, h), _build_xray_lens(col, lens_root, row_root, C, ap_frs, ap_keys, xc_keys, xw_keys, vis4, tf), _build_can11_cutaway(col, C, vis5, tf, h)
    sprays, sp_c11 = _XVFX.upgrade_origami_sprays(col, row_root, C, tf, h), _XVFX.build_can11_entry_splash_vfx(col, row_root, C, tf, h)
    b_obj, c12 = (bullet_obj if isinstance(bullet_obj, bpy.types.Object) else bpy.data.objects.get("Hero_P18_Bullet")), (can12_hero if isinstance(can12_hero, bpy.types.Object) else bpy.data.objects.get("P18_SodaCan_12"))
    _XVFX.seat_can11_deadstop(b_obj, c12, C, tf)
    _link_receivers("LL_P18_XRayHero", [bub_o, *cav_objs[-1:], lens_d["titanium_bezel"], b_obj], list(lens_d["micro_lights"][:2]))
    _link_receivers("LL_P18_XRayCola", [walls_o, bub_o, *cav_objs[-1:]], list(lens_d["micro_lights"][2:]))
    _link_receivers("LL_P18_Can11Cutaway", [c11_d["can11_shell"], c11_d["can11_bubbles"], c11_d["can11_wake_bubbles"], c11_d["can11_entry_petals"], b_obj], [c11_d["can11_light"]])
    return {"punched_materials": punched, "swapped_can11_objs": len(c11_objs), "anchored_cans": len(c1_10), "upgraded_sprays": len(sprays), "can11_entry_splash": sp_c11, "row_root": row_root, "lens_root": lens_root, "cav_root": cav_root, "xray_walls": walls_o, "xray_soda": soda_o, "xray_bubbles": bub_o, "xray_cavitation": cav_objs, **lens_d, **c11_d}
