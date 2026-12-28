"""p19_xray_density.py — Beats 4B & 5 (f793..1134) Anchored 24k Gold X-Ray Lens, 3D Steel Ref & Feathered Waves."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p19_contract as _C_DEFAULT  # noqa: E402
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _ao_mul(nt: Any, col: Any, dist: float, dark: tuple[float, float, float], p0: float, p1: float) -> Any:
    ao, cr = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, float(dist)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = float(p0), (*dark, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = float(p1), (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr.inputs["Fac"]); return _mix_c(nt, 1.0, col, cr.outputs["Color"], blend="MULTIPLY")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    [setattr(bs.inputs[k], "default_value", v) for k, v in kw.items() if k in bs.inputs]
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED")
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any = None, cull_bf: bool = False) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if cull_bf:
        geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); [setattr(f, "smooth", smooth) for f in bm.faces]
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); [setattr(p, "use_smooth", smooth) for p in me.polygons]
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _add_bevel_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, bev: float = 0.002, mi: int = 0) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    fs = list({f for v in res["verts"] for f in v.link_faces}); [setattr(f, "material_index", mi) for f in fs]
    if bev > 0.0: [setattr(f, "material_index", mi) for f in bmesh.ops.bevel(bm, geom=list({e for f in fs for e in f.edges}), offset=bev, segments=2, affect="EDGES", clamp_overlap=True).get("faces", ())]
def _ap_scale(C: Any, fr: float) -> float: return 1.0  # Physical steel lens stays 1.0 seated flush in crescent cradle (0mm gap at f798!)
def _radial_yz(nt: Any, lens_root: Any, ap_keys: list[tuple[int, float]]) -> tuple[Any, Any]:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0]), sep.outputs["X"]
def _bar_y_clip(nt: Any, bar_root: Any, hy: float, pad: float = 0.0004) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, bar_root), sep.inputs["Vector"])
    return _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -hy + pad, -hy + pad + 0.0010, 0.0, 1.0), _mr(nt, sep.outputs["Y"], hy - pad - 0.0010, hy - pad, 1.0, 0.0), True)
def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    [ll.objects.link(o) for o in objs if o is not None and o.name not in ll.objects]
    [setattr(lo.light_linking, "receiver_collection", ll) for lo in lights if lo is not None and hasattr(lo, "light_linking")]; return ll
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _w(x: Any) -> None:
        if isinstance(x, bpy.types.Object):
            for o in (x, *getattr(x, "children_recursive", ())):
                if id(o) not in seen: seen.add(id(o)); found.append(o)
        elif isinstance(x, dict): [_w(v) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [_w(v) for v in x]
    _w(item); return found
def _discover_bench_gold_objs(bar_info: Any, C: Any) -> list[bpy.types.Object]:
    if isinstance(bar_info, dict):
        objs = [o for o in _extract_objs([bar_info.get(k) for k in ("gold_bar", "petals", "stamps", "scratch_groove", "scratch_curl")]) if o.type == "MESH"]
        if objs: return objs
    ctr = Vector((0.0, float(C.Y_BAR_CENTER), float(C.Z_BAR_CENTER)))
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Hero_P19_XRay") and not any(k in o.name.lower() for k in ("bullet", "slug", "cradle", "steel", "glock", "hero_goyal", "vault", "rack", "bench", "chest")) and any(k in o.name.lower() for k in ("gold", "bar", "ingot", "crater", "petal", "bullion")) and o.bound_box and (sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8.0 - ctr).length < 0.14]

def _inject_gold_bar_cutout(objs: list[bpy.types.Object], lens_root: Any, ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], hole_r: float) -> int:
    """Cut circular optical window strictly inside bezel on +X half while keeping real 24k gold bar intact outside."""
    patched, cloned = 0, {}
    for o in objs:
        if o.type != "MESH": continue
        for slot in o.material_slots:
            base = slot.material
            if base is None or not base.use_nodes or base.node_tree is None or base.name.endswith("_P19XRayCut"): continue
            if base.name in cloned: slot.material = cloned[base.name]; continue
            mc = base.copy(); mc.name = f"{base.name}_P19XRayCut"; nt = mc.node_tree
            out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_n is None or not out_n.inputs["Surface"].is_linked: continue
            orig_sock, (r_yz, x_loc) = out_n.inputs["Surface"].links[0].from_socket, _radial_yz(nt, lens_root, ap_keys)
            xw_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(xw_v.outputs[0], xw_keys, nt)
            cut = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, r_yz, hole_r - 0.0005, hole_r + 0.0005, 1.0, 0.0), _mr(nt, x_loc, -0.022, -0.017, 0.0, 1.0), True), _mr(nt, xw_v.outputs[0], 0.01, 0.06, 0.0, 1.0), True)
            tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(cut, mx.inputs["Fac"]); nt.links.new(orig_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out_n.inputs["Surface"])
            slot.material = cloned[base.name] = mc; patched += 1
    return patched

def _mat_brushed_metal(name: str, ref_obj: Any, col_a: tuple[float, ...], col_b: tuple[float, ...], met: float = 0.95, rough: float = 0.22, aniso: float = 0.56, b_str: float = 0.08, sc: tuple[float, float, float] = (18.0, 5.0, 26.0)) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 160.0, 7.0, 0.55, b_str, 0.00022
    nt.links.new(_tex_vec(nt, ref_obj, sc), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], col_a, col_b), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=met, Roughness=rough, Anisotropic=aniso, **{"Specular IOR Level": 0.58}); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m

def _mat_gold_interior(name: str, bar_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], pulse_keys: list[tuple[int, float]], by_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Luminous solid 24k ductile gold interior with warm sheared cavity rim (ZERO pitch-black cavern!)."""
    m, nt, out = _new_mat(name); bs, vor, ns, sep = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
    v_loc = _tex_vec(nt, bar_root); vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "F1", 280.0, 140.0, 6.0
    nt.links.new(v_loc, vor.inputs["Vector"]); nt.links.new(v_loc, ns.inputs["Vector"]); nt.links.new(v_loc, sep.inputs["Vector"])
    cryst = _mr(nt, vor.outputs["Distance"], 0.08, 0.72, 1.0, 0.0)
    col_bulk = _mix_c(nt, cryst, (0.84, 0.52, 0.10, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.96, 0.68, 0.18, 1.0), (1.00, 0.82, 0.32, 1.0)))
    by_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(by_v.outputs[0], by_keys, nt)
    dy_tip, az = _mn(nt, "SUBTRACT", by_v.outputs[0], sep.outputs["Y"]), _mn(nt, "ABSOLUTE", sep.outputs["Z"])
    behind = _mr(nt, dy_tip, -0.0032, 0.0022, 0.0, 1.0)
    cav_in = _mn(nt, "MULTIPLY", behind, _mr(nt, az, 0.0056, 0.0076, 1.0, 0.0), True)
    rim_band = _mn(nt, "MULTIPLY", _mr(nt, az, 0.0058, 0.0074, 0.0, 1.0), _mr(nt, az, 0.0088, 0.0116, 1.0, 0.0), True)
    nose_rim = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SUBTRACT", dy_tip, -0.0008)), 0.0004, 0.0036, 1.0, 0.0), _mr(nt, az, 0.0045, 0.0108, 1.0, 0.0), True)
    cav_rim = _mn(nt, "MAXIMUM", _mn(nt, "MULTIPLY", behind, rim_band, True), nose_rim, True)
    nt.links.new(_ao_mul(nt, _mix_c(nt, cav_rim, _mix_c(nt, cav_in, col_bulk, (0.56, 0.30, 0.045, 1.0)), (1.0, 0.88, 0.42, 1.0)), 0.012, (0.58, 0.36, 0.09), 0.14, 0.86), bs.inputs["Base Color"])
    nt.links.new(_mr(nt, cav_rim, 0.0, 1.0, 0.28, 0.12), bs.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.28, 0.00038
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", cryst, 0.62), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.38)), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, Metallic=1.0, **{"Specular IOR Level": 0.50, "Coat Weight": 0.0, "Emission Strength": 0.0})
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _bar_y_clip(nt, bar_root, hy), True), cull_bf=True); return m

def _mat_amber_ductile_glow(name: str, bar_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], pulse_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Translucent glowing golden-amber ductile metal interior veil (zero pitch-black cavity behind bullet!)."""
    m, nt, out = _new_mat(name); em, vor, ns, pu_v = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeValue"))
    v_loc = _tex_vec(nt, bar_root); _kf_sock(pu_v.outputs[0], pulse_keys, nt)
    vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "F1", 210.0, 90.0, 5.0
    nt.links.new(v_loc, vor.inputs["Vector"]); nt.links.new(v_loc, ns.inputs["Vector"])
    grain = _mn(nt, "ADD", _mn(nt, "MULTIPLY", _mr(nt, vor.outputs["Distance"], 0.05, 0.72, 1.0, 0.25), 0.55), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.45), True)
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys)
    rad_g = _mr(nt, r_yz, 0.0, clip_r, 1.0, 0.42)
    nt.links.new(_mix_c(nt, grain, (0.96, 0.48, 0.04, 1.0), (1.00, 0.78, 0.24, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "ADD", 1.55, _mn(nt, "MULTIPLY", pu_v.outputs[0], 0.65)), em.inputs["Strength"])
    clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0008, clip_r + 0.0003, 1.0, 0.0), _bar_y_clip(nt, bar_root, hy), True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=_mn(nt, "MULTIPLY", clip, _mn(nt, "MULTIPLY", rad_g, _mr(nt, grain, 0.0, 1.0, 0.40, 0.62), True), True), cull_bf=True); return m

def _mat_atom_spheres(name: str, col_hi: tuple[float, ...], col_lo: tuple[float, ...], em_col: tuple[float, ...], em_base: float, em_pulse: float, pulse_keys: list[tuple[int, float]], clip_args: tuple[Any, Any, list[tuple[int, float]], float, float] | None = None) -> bpy.types.Material:
    """3D shaded 24k metallic atomic spheres (`Metallic=1.0, Rough=0.22`, bright crystalline gold)."""
    m, nt, out = _new_mat(name); bs, lw = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28; nt.links.new(_mix_c(nt, lw.outputs["Facing"], col_hi, col_lo), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=1.0, Roughness=0.22, **{"Specular IOR Level": 0.50, "Coat Weight": 0.0, "Emission Strength": 0.0})
    if clip_args is not None:
        bar_root, lens_root, ap_keys, clip_r, hy = clip_args; r_yz, _ = _radial_yz(nt, lens_root, ap_keys)
        _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _bar_y_clip(nt, bar_root, hy), True), cull_bf=True)
    else: nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m

def _mat_shock_waves(name: str, bar_root: Any, lens_root: Any, shock_root: Any, ap_keys: list[tuple[int, float]], drag_keys: list[tuple[int, float]], phase_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Crisp feathered translucent golden-amber compression wave arcs ahead of bullet nose (zero wire `))))` outlines!)."""
    m, nt, out = _new_mat(name); em, geo, vdot, ns, dist = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeVectorMath"))
    v_sh = _tex_vec(nt, shock_root); dist.operation, dist.inputs[1].default_value = "DISTANCE", (0.014, 0.0, 0.0); nt.links.new(v_sh, dist.inputs[0])
    vdot.operation = "DOT_PRODUCT"; nt.links.new(geo.outputs["Normal"], vdot.inputs[0]); nt.links.new(geo.outputs["Incoming"], vdot.inputs[1])
    soft_f = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "ABSOLUTE", vdot.outputs["Value"], clamp=True), 1e-4), 1.45, True)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 4.5, 0.56; nt.links.new(v_sh, ns.inputs["Vector"])
    dg_v, ph_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"); _kf_sock(dg_v.outputs[0], drag_keys, nt); _kf_sock(ph_v.outputs[0], phase_keys, nt)
    wave = _mr(nt, _mn(nt, "SINE", _mn(nt, "SUBTRACT", _mn(nt, "MULTIPLY", dist.outputs["Value"], 260.0), ph_v.outputs[0])), -1.0, 1.0, 0.58, 1.0)
    hot = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", soft_f, _mr(nt, ns.outputs["Fac"], 0.22, 0.78, 0.58, 1.0), True), _mn(nt, "MULTIPLY", wave, _mr(nt, dist.outputs["Value"], 0.002, 0.018, 1.0, 0.42), True), True)
    nt.links.new(_mix_c(nt, hot, (1.0, 0.54, 0.04, 1.0), (1.0, 0.88, 0.34, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "MULTIPLY", _mr(nt, hot, 0.0, 1.0, 4.2, 7.6), _mr(nt, dg_v.outputs[0], 0.0, 1.0, 0.58, 1.0)), em.inputs["Strength"])
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0012, clip_r + 0.0003, 1.0, 0.0), _bar_y_clip(nt, bar_root, hy, pad=0.0006), True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", dg_v.outputs[0], clip, True), _mn(nt, "MULTIPLY", hot, 0.52, True), True), cull_bf=True); return m

def _cavity_x(vy: float, vz: float, y_tip: float) -> float:
    r_eff = math.hypot(max(0.0, vy - (y_tip + 0.0038)), abs(vz))
    bore, rim = 1.0 - SA.smoothstep(0.0090, 0.0118, r_eff), math.exp(-(((r_eff - 0.0124) / 0.0022) ** 2)) * (1.0 - SA.smoothstep(y_tip + 0.0070, y_tip + 0.0115, vy))
    return SA.lerp(0.0082 + 0.00042 * math.sin(vy * 260.0 + vz * 220.0) * math.cos(vz * 290.0 - vy * 180.0), -0.0108 + 0.00032 * math.sin(vz * 1100.0), bore) + 0.0034 * rim

def _build_gold_interior_and_atoms(col: Any, bar_root: Any, m_int: Any, m_glow: Any, m_lat: Any, C: Any, vis: tuple[int, int], tf: int, r_clip: float, y_off: float) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    hy, hz, y_stop_l = float(C.BAR_THICK_Y) * 0.5 - 0.0004, r_clip + 0.0040, float(C.Y_BULLET_STOP) - float(C.Y_BAR_CENTER)
    ny, nz, bm_i, y_tip0 = 56, 56, bmesh.new(), float(C.bullet_pos_at(float(vis[0]))[1]) - float(C.Y_BAR_CENTER)
    grid = [[bm_i.verts.new((_cavity_x(vy, vz, y_tip0), vy, vz)) for iy in range(ny + 1) for vy in (SA.lerp(-hy, hy, iy / float(ny)),)] for iz in range(nz + 1) for vz in (SA.lerp(-hz, hz, iz / float(nz)),)]
    for iz in range(nz):
        for iy in range(ny): bm_i.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy])).smooth = True
    for side_idx, sgn in ((0, -1.0), (ny, 1.0)):
        w_f = [bm_i.verts.new((0.036, sgn * hy, SA.lerp(-hz, hz, iz / float(nz)))) for iz in range(nz + 1)]
        for iz in range(nz):
            a, b, c, d = grid[iz][side_idx], grid[iz + 1][side_idx], w_f[iz + 1], w_f[iz]
            bm_i.faces.new((a, b, c, d) if sgn < 0 else (b, a, d, c)).smooth = True
    int_o = _finish_mesh("Hero_P19_XRay_GoldInterior", bm_i, [m_int], col, bar_root, shadow=False, smooth=True)
    int_o.shape_key_add(name="Basis", from_mix=False); sk_i = int_o.shape_key_add(name="CavityAdvance", from_mix=False)
    for iz in range(nz + 1):
        vz = SA.lerp(-hz, hz, iz / float(nz))
        for iy in range(ny + 1): sk_i.data[iz * (ny + 1) + iy].co.x = _cavity_x(SA.lerp(-hy, hy, iy / float(ny)), vz, y_stop_l)
    for fr in sorted(set([vis[0], 830, int(C.EV["density_pulse"]), 920, int(C.EV["mushroom_peak"]), int(C.EV["bullet_stop"]), vis[1]])):
        sk_i.value = C.clamp01(((float(C.bullet_pos_at(float(fr))[1]) - float(C.Y_BAR_CENTER)) - y_tip0) / max(1e-4, y_stop_l - y_tip0)); sk_i.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(int_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(int_o, [vis], total_frames=tf)
    # Place AmberGlow cleanly BEHIND the bullet midplane & back wall (X=-0.0088 < bullet X_min=-0.0076) -> 0% bullet veiling!
    bm_gl = bmesh.new(); g_ring = [bm_gl.verts.new((-0.0088, y_off + (r_clip + 0.001) * math.cos(a), (r_clip + 0.001) * math.sin(a))) for k in range(48) for a in (math.tau * k / 48.0,)]
    c_gl = bm_gl.verts.new((-0.0088, y_off, 0.0))
    for k in range(48): bm_gl.faces.new((c_gl, g_ring[k], g_ring[(k + 1) % 48])).smooth = True
    glow_o = _finish_mesh("Hero_P19_XRay_AmberGlow", bm_gl, [m_glow], col, bar_root, shadow=False, smooth=True); glow_o.visible_glossy = glow_o.visible_diffuse = False; SA.keyframe_visibility(glow_o, [vis], total_frames=tf)
    # Tightly packed 3-plane FCC deforming gold crystal lattice with clean unobstructed bullet & mushroom channel!
    rng, bm_l, meta, py_p, pz_p = random.Random(193224), bmesh.new(), [], 0.00285, 0.00258
    for layer, x_base in enumerate((0.0092, 0.0116, 0.0140)):
        for iz in range(-10, 11):
            gz = iz * pz_p + (0.5 * pz_p if (layer % 2) else 0.0)
            for iy in range(-9, 10):
                gy = iy * py_p + (0.5 * py_p if ((iz + layer) % 2) else 0.0)
                if abs(gy) > hy - 0.0009 or math.hypot(gy - y_off, gz) > r_clip - 0.0004 or (gy <= y_tip0 + 0.0028 and abs(gz) < 0.0076): continue
                gx, v0 = x_base + rng.uniform(-0.0003, 0.0003), len(bm_l.verts)
                bmesh.ops.create_icosphere(bm_l, subdivisions=2, radius=rng.uniform(0.00122, 0.00138), matrix=Matrix.Translation((gx, gy, gz)))
                meta.append((v0, len(bm_l.verts), Vector((gx, gy, gz))))
    lat_o = _finish_mesh("Hero_P19_XRay_GoldLattice", bm_l, [m_lat], col, bar_root, shadow=False, smooth=True)
    lat_o.shape_key_add(name="Basis", from_mix=False); sk = lat_o.shape_key_add(name="HydrodynamicPileup", from_mix=False)
    for v0, v1, c in meta:
        w_y = SA.smoothstep(y_tip0 - 0.004, y_tip0 + 0.002, c.y) * (1.0 - SA.smoothstep(y_stop_l + 0.003, y_stop_l + 0.016, c.y))
        if w_y > 0.005:
            r_bul = 0.0094 + 0.0024 * SA.smoothstep(y_tip0, y_stop_l, c.y); sgn_z = 1.0 if c.z >= 0.0 else -1.0
            z_tgt = sgn_z * math.sqrt(c.z * c.z + (r_bul * w_y) ** 2)
            env_z = math.exp(-((c.z / 0.017) ** 2))
            off = Vector((0.0006 * w_y * env_z, 0.0034 * w_y * env_z, (z_tgt - c.z) * (0.55 + 0.45 * env_z)))
            for idx in range(v0, v1): sk.data[idx].co = lat_o.data.vertices[idx].co + off
    for fr in (vis[0], int(C.EV["density_pulse"]), int(C.EV["mushroom_peak"]), int(C.EV["bullet_stop"]), vis[1]):
        sk.value = SA.smoothstep(float(C.EV["xray_start"]), float(C.EV["bullet_stop"]), float(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(lat_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lat_o, [vis], total_frames=tf); return int_o, glow_o, lat_o

def _build_shock_waves(col: Any, shock_root: Any, m_shock: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """4 crisp feathered lenticular 3D golden compression wave crescents ahead of bullet nose (zero wire `))))` tubes!)."""
    bm, n_u, n_rg = bmesh.new(), 28, 14
    for idx, (r_arc, y_off, span_deg, wy, wx) in enumerate(((0.0074, 0.0022, 68.0, 0.0028, 0.0020), (0.0102, 0.0050, 62.0, 0.0032, 0.0022), (0.0130, 0.0080, 54.0, 0.0036, 0.0023), (0.0156, 0.0110, 46.0, 0.0038, 0.0022))):
        pts = [Vector((0.0156 + 0.0006 * math.cos(a) + 0.0003 * idx, y_off + r_arc * (math.cos(a) - 0.66), r_arc * math.sin(a))) for k in range(n_u + 1) for a in (math.radians(SA.lerp(-span_deg, span_deg, k / float(n_u))),)]
        rings = []
        for i, p in enumerate(pts):
            tan = (pts[min(n_u, i + 1)] - pts[max(0, i - 1)]).normalized()
            bn = tan.cross(Vector((1.0, 0.0, 0.0))).normalized(); nm, env = bn.cross(tan).normalized(), max(0.0, math.sin(math.pi * (i / float(n_u)))) ** 0.85
            rings.append([bm.verts.new(p + (wx * env * math.cos(phi)) * nm + (wy * env * math.sin(phi)) * bn) for k in range(n_rg) for phi in (math.tau * k / float(n_rg),)])
        for i in range(n_u):
            for k in range(n_rg): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % n_rg], rings[i][(k + 1) % n_rg])).smooth = True
    o = _finish_mesh("Hero_P19_XRay_ShockWaves", bm, [m_shock], col, shock_root, shadow=False, smooth=True); o.visible_glossy = o.visible_diffuse = False; SA.keyframe_visibility(o, [vis], total_frames=tf); return o

def _build_xray_portal(col: Any, lens_root: Any, bar_root: Any, C: Any, lr: float, r_in: float, ap_frs: list[int], ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], vis: tuple[int, int], vis_4b: tuple[int, int], tf: int) -> dict[str, Any]:
    """Anchored brushed-steel bezel (`lr=0.0218m`) + shallow warm-gold inner baffle + bright interior micro-key."""
    cs, x_bez, x_gl, ns_r, dr_in = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), float(C.BAR_HALF_X) + 0.0012, float(C.BAR_HALF_X) + 0.0026, 72, r_in - lr
    m_bz = _mat_brushed_metal("Mat_P19_XRay_SteelBezel", bar_root, (0.14, 0.16, 0.20, 1.0), (0.24, 0.27, 0.32, 1.0), 0.95, 0.24, 0.56, 0.07)
    m_arm = _mat_brushed_metal("Mat_P19_XRay_MountGunmetal", bar_root, (0.072, 0.084, 0.104, 1.0), (0.125, 0.142, 0.168, 1.0), 0.94, 0.25, 0.52, 0.07)
    m_dk = _mat_brushed_metal("Mat_P19_XRay_InnerBaffle", bar_root, (0.86, 0.58, 0.14, 1.0), (1.00, 0.78, 0.30, 1.0), 1.0, 0.24, 0.36, 0.04)
    m_rm, nt_r, out_r = _new_mat("Mat_P19_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.38; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.96, 0.58, 0.10, 1.0), (1.0, 0.80, 0.34, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.35, 0.80), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
    _wire_fade(nt_r, em_r.outputs["Emission"], out_r, _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.45, 1.0))
    def _anim(o: bpy.types.Object) -> bpy.types.Object:
        SA.keyframe_visibility(o, [vis], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((cs * x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (math.tau * i / float(ns_r),)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        return _anim(_finish_mesh(name, bm, [mat], col, lens_root, shadow=False))
    bz_o = _torus("Hero_P19_XRay_SteelBezel", m_bz, ((dr_in, 0.0014), (0.0004, 0.0024), (0.0019, 0.0024), (0.0026, 0.0009), (0.0026, -0.0108), (dr_in, -0.0108)))
    baf_o = _torus("Hero_P19_XRay_InnerBaffle", m_dk, ((dr_in - 0.0002, -0.0015), (dr_in + 0.0006, -0.0015), (dr_in + 0.0006, -0.0145), (dr_in - 0.0002, -0.0145)))
    rm_o = _torus("Hero_P19_XRay_OpticRim", m_rm, ((dr_in - 0.0003, 0.0004), (dr_in + 0.0002, 0.0012), (dr_in + 0.0007, 0.0010), (dr_in + 0.0007, -0.0008), (dr_in - 0.0003, -0.0008))); rm_o.visible_glossy = rm_o.visible_diffuse = False
    bm_m, r_out, z_jaw_l = bmesh.new(), lr + 0.0025, (float(C.Z_BAR_BASE) + 0.055) - float(C.Z_LINE)
    s_rgs = [[bm_m.verts.new((cs * (x_bez + dx), (r_out + dr) * math.cos(a), (r_out + dr) * math.sin(a))) for dr, dx in ((-0.0006, -0.0052), (-0.0006, 0.0024), (0.0034, 0.0024), (0.0034, -0.0052))] for k in range(17) for a in (math.radians(SA.lerp(-128.0, -52.0, k / 16.0)),)]
    [setattr(bm_m.faces.new((s_rgs[i][k], s_rgs[i + 1][k], s_rgs[i + 1][(k + 1) % 4], s_rgs[i][(k + 1) % 4])), "smooth", True) for i in range(16) for k in range(4)]
    bm_m.faces.new(tuple(reversed(s_rgs[0]))); bm_m.faces.new(tuple(s_rgs[-1]))
    _add_bevel_box(bm_m, cs * 0.0395, cs * 0.0520, -0.0115, 0.0115, z_jaw_l + 0.004, -r_out - 0.0005, 0.0016, 0); _add_bevel_box(bm_m, cs * 0.0390, cs * 0.0585, -0.0205, 0.0205, z_jaw_l - 0.004, z_jaw_l + 0.007, 0.0018, 0)
    for by in (-0.014, 0.014): bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=6, radius1=0.0034, radius2=0.0034, depth=0.005, matrix=Matrix.Translation((cs * 0.050, by, z_jaw_l + 0.0095)))
    mnt_o = _finish_mesh("Hero_P19_XRay_MountArm", bm_m, [m_arm], col, lens_root, shadow=False, smooth=False); SA.keyframe_visibility(mnt_o, [vis], total_frames=tf)
    m_gl, nt_g, out_g = _new_mat("Mat_P19_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.96, 0.98, 1.0, 1.0), 0.05, 0.05
    r_gl = r_in + 0.0002; r_yz_g, _ = _radial_yz(nt_g, lens_root, ap_keys)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", _mn(nt_g, "POWER", _mr(nt_g, r_yz_g, r_gl * 0.84, r_gl, 0.0, 1.0), 2.4, True), _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.014, 0.052), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * x_gl + cs * 0.00018, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * x_gl + cs * 0.00018 * (1.0 - u * u), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 1.0)]
    [setattr(bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])), "smooth", True) for i in range(ns_r)]
    [setattr(bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])), "smooth", True) for k in range(len(rgs_g) - 1) for i in range(ns_r)]
    gl_o = _anim(_finish_mesh("Hero_P19_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    def _mk_l(nm: str, par: Any, loc: tuple[float, float, float], aim: tuple[float, float, float], rgb: tuple[float, float, float], pwr: float, sz: float, vw: tuple[int, int], uxw: bool = True, sp_f: float = 1.0) -> bpy.types.Object:
        ld = bpy.data.lights.new(nm, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", sz, rgb, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(86.0 if sp_f < 0.9 else 108.0)
        if hasattr(ld, "specular_factor"): ld.specular_factor = float(sp_f)
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_transmission, lo.visible_volume_scatter = par, Vector(loc), False, True, False, False
        lo.rotation_euler = (Vector(aim) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in ap_frs: ld.energy = pwr * (float(C.xray_weight_at(float(fr))) if uxw else (1.0 if vw[0] <= fr <= vw[1] else 0.0)); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vw], total_frames=tf); return lo
    sx_t = float(C.STEEL_REF_POS[0]) + 0.04
    l_bar = [_mk_l("L_P19_XRayGoldBarKey", bar_root, (cs * 0.38, -0.28, 0.24), (cs * 0.036, 0.0, 0.02), (1.0, 0.78, 0.38), 8.8, 0.14, vis, True, 0.45), _mk_l("L_P19_XRayGoldBarLow", bar_root, (cs * 0.38, -0.18, -0.18), (cs * 0.036, 0.0, -0.06), (1.0, 0.76, 0.40), 3.8, 0.12, vis, True, 0.42)]
    l_st = [_mk_l("L_P19_XRaySteelKey", bar_root, (cs * 0.22, -0.20, 0.20), (sx_t, 0.0, 0.0), (0.86, 0.92, 1.0), 7.5, 0.16, vis, True, 0.75), _mk_l("L_P19_XRaySteelRim", bar_root, (cs * 0.18, 0.20, -0.14), (sx_t, 0.0, 0.0), (0.78, 0.88, 1.0), 4.0, 0.14, vis, True, 0.75)]
    l_vise = _mk_l("L_P19_XRayViseRim", bar_root, (cs * 0.34, -0.24, -0.02), (cs * 0.048, 0.0, -0.105), (0.74, 0.88, 1.0), 18.0, 0.16, vis, True, 1.25)
    return {"steel_bezel": bz_o, "inner_baffle": baf_o, "optic_rim": rm_o, "mount_arm": mnt_o, "optical_glass": gl_o, "micro_key": _mk_l("L_P19_XRayMicroKey", lens_root, (cs * 0.14, -0.08, 0.10), (0.0, 0.0, 0.0), (1.0, 0.86, 0.56), 18.0, 0.12, vis), "lattice_top": _mk_l("L_P19_XRayLatticeTop", lens_root, (cs * 0.15, 0.0, 0.16), (0.0, 0.0, 0.006), (1.0, 0.88, 0.56), 16.0, 0.22, vis), "bullet_rim": _mk_l("L_P19_XRayBulletRim", lens_root, (cs * 0.14, -0.055, 0.065), (0.0, 0.0, 0.0), (1.0, 0.78, 0.42), 14.0, 0.075, vis), "bar_lights": l_bar, "steel_lights": l_st, "vise_rim": l_vise}

def build_xray_density(col: Any, scene: Any = None, bar_info: Any = None, gun_info: Any = None, C: Any = None) -> dict[str, Any]:
    """Build Beats 4B & 5 (f793..1134) luminous 24k gold X-ray cutaway, dense crystal planes, feathered waves & real steel ref."""
    if isinstance(col, bpy.types.Scene) and scene is not None: scene, col = col, scene
    scene = bpy.context.scene if scene is None else scene; C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    f0, f_4b_end, f1 = int(C.BEATS["4B_DENSITY_XRAY"][0]), int(C.BEATS["4B_DENSITY_XRAY"][1]), int(C.BEATS["5_DEAD_STOP_XRAY"][1])
    vis, vis_4b, lens_y_off = (795, 1127), (f0, f_4b_end), 0.0014
    bar_root, steel_root, lens_root, shock_root = (bpy.data.objects.new(n, None) for n in ("Hero_P19_XRayBarRoot", "Hero_P19_XRaySteelRoot", "Hero_P19_XRayLensRoot", "Hero_P19_XRayShockRoot"))
    bar_root.location, lens_root.location = Vector((0.0, float(C.Y_BAR_CENTER), float(C.Z_LINE))), Vector((0.0, float(C.Y_BAR_CENTER) + lens_y_off, float(C.Z_LINE)))
    steel_root.location = Vector((float(C.STEEL_REF_POS[0]), float(C.Y_BAR_CENTER), float(C.Z_BAR_CENTER)))
    for rt in (bar_root, steel_root, lens_root, shock_root): rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.022, True, True; col.objects.link(rt)
    f_xs, f_dp, f_mp, f_stp, f_xe = (int(C.EV[k]) for k in ("xray_start", "density_pulse", "mushroom_peak", "bullet_stop", "xray_end"))
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1, 2)) + [f_dp, f_mp, f_stp, f1, tf])): shock_root.location = Vector(C.bullet_pos_at(float(fr))); shock_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(shock_root, "BEZIER", handle_type="AUTO_CLAMPED")
    ap_frs = sorted(set([1, f0 - 1] + list(range(793, 804)) + [f_dp, f_4b_end, f_4b_end + 1, f_mp, f_stp] + list(range(1117, 1130)) + [f1, tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr)))) for fr in ap_frs]
    by_keys = [(fr, float(C.bullet_pos_at(float(fr))[1]) - float(C.Y_BAR_CENTER)) for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f_dp, f_mp, f_stp, f1]))]
    pulse_keys = [(fr, math.exp(-(((float(fr) - float(f_dp)) / 26.0) ** 2)) * float(C.xray_weight_at(float(fr)))) for fr in sorted(set([1, f0, 816, 836, 852, f_dp, 876, 896, 920, f_4b_end, f_mp, f_stp, f1, tf]))]
    drag_keys = [(1, 0.0), (794, 0.0), (f_xs, 0.45), (824, 0.88), (f_dp, 0.98), (f_mp, 1.0), (1036, 0.86), (f_stp, 0.54), (1088, 0.24), (f_xe, 0.04), (1128, 0.0), (tf, 0.0)]
    phase_keys, hy = [(793, 0.0), (f_dp, 18.0), (f_mp, 42.0), (f_stp, 52.0), (f1, 54.0)], float(C.BAR_THICK_Y) * 0.5
    lr = 0.0218; r_in, r_clip = lr - 0.0016, lr - 0.0008; bpy.context.view_layer.update()
    gold_objs = _discover_bench_gold_objs(bar_info, C); patched = _inject_gold_bar_cutout(gold_objs, lens_root, ap_keys, xw_keys, hole_r=r_clip)
    m_int = _mat_gold_interior("Mat_P19_XRay_GoldInterior", bar_root, lens_root, ap_keys, pulse_keys, by_keys, r_clip, hy)
    m_glow = _mat_amber_ductile_glow("Mat_P19_XRay_AmberGlow_VFX", bar_root, lens_root, ap_keys, pulse_keys, r_clip, hy)
    m_glat = _mat_atom_spheres("Mat_P19_XRay_GoldLattice", (1.0, 0.86, 0.42, 1.0), (1.0, 0.76, 0.26, 1.0), (1.0, 0.62, 0.10, 1.0), 0.0, 0.0, pulse_keys, (bar_root, lens_root, ap_keys, r_clip - 0.0002, hy))
    m_shk = _mat_shock_waves("Mat_P19_XRay_ShockWaves", bar_root, lens_root, shock_root, ap_keys, drag_keys, phase_keys, r_clip - 0.0002, hy)
    int_o, glow_o, glat_o = _build_gold_interior_and_atoms(col, bar_root, m_int, m_glow, m_glat, C, vis, tf, r_clip, lens_y_off)
    sbar_o = (bar_info.get("steel_ref") if isinstance(bar_info, dict) else None) or bpy.data.objects.get("P19_Steel_Ref_Block")
    shk_o, portal = _build_shock_waves(col, shock_root, m_shk, vis, tf), _build_xray_portal(col, lens_root, bar_root, C, lr, r_in, ap_frs, ap_keys, xw_keys, vis, vis_4b, tf)
    b_src = gun_info.get("bullet") if isinstance(gun_info, dict) else None
    b_objs = _extract_objs(b_src) if b_src is not None else [o for o in bpy.data.objects if o.type == "MESH" and "chest" not in o.name.lower() and any(k in o.name.lower() for k in ("p19_bullet", "hero_bullet", "slug"))]
    cradle_o = (bar_info.get("cradle") if isinstance(bar_info, dict) else None) or bpy.data.objects.get("P19_Ballistic_Cradle")
    _link_receivers("LL_P19_XRayInterior", [int_o, glat_o, portal["steel_bezel"], portal["inner_baffle"], *b_objs], [portal["micro_key"], portal["lattice_top"]]); _link_receivers("LL_P19_XRayBarExterior", [*gold_objs, portal["steel_bezel"]], portal["bar_lights"]); _link_receivers("LL_P19_XRaySteelRef", [sbar_o], portal["steel_lights"])
    _link_receivers("LL_P19_XRayViseStalk", [cradle_o, portal["mount_arm"]], [portal["vise_rim"]])
    ext_rims = _extract_objs(gun_info.get("bullet_rim_lights")) if isinstance(gun_info, dict) else [o for o in bpy.data.objects if o.type == "LIGHT" and "bulletrim" in o.name.lower().replace("_", "")]
    _link_receivers("LL_P19_BulletOnly", [glat_o, int_o, *b_objs], [portal["bullet_rim"], *ext_rims])
    return {"patched_gold_mats": patched, "bar_root": bar_root, "steel_root": steel_root, "lens_root": lens_root, "shock_root": shock_root, "gold_interior": int_o, "amber_glow": glow_o, "gold_lattice": glat_o, "steel_ref_bar": sbar_o, "steel_ref_plate": sbar_o, "steel_atoms": None, "steel_bonds": None, "steel_lattice": None, "shock_waves": shk_o, "apply_gold_cutout": lambda objs: _inject_gold_bar_cutout(_extract_objs(objs), lens_root, ap_keys, xw_keys, hole_r=r_clip), **portal}
