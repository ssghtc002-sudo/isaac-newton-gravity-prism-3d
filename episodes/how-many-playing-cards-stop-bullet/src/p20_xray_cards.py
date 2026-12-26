"""p20_xray_cards.py — Beat 4B (f785..966) Anchored Playing-Card X-Ray Portal, Flexing Sheets & Friction Glow."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p20_contract as _C_DEFAULT  # noqa: E402
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

_EXCL_TOKS = ("c_clamp", "cclamp", "jaw", "screw", "bolt", "cradle", "steel", "metal", "frame", "bracket", "rack", "five", "5deck", "pocket", "reveal", "hand", "drop", "fold", "table", "felt", "bullet", "slug", "glock", "hero_goyal", "mpfb", "xray", "x_ray", "lens", "bezel", "shred", "debris", "confetti", "chip", "whiskey")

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
def _ao_mul(nt: Any, col: Any, dist: float, dark: tuple[float, float, float], p0: float, p1: float) -> Any:
    ao, cr = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, float(dist)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = float(p0), (*dark, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = float(p1), (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr.inputs["Fac"]); return _mix_c(nt, 1.0, col, cr.outputs["Color"], blend="MULTIPLY")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs: bs.inputs[k].default_value = v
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
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = smooth
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _ap_scale(C: Any, fr: float) -> float: return 0.35 + 0.65 * float(C.xray_weight_at(float(fr)))
def _radial_yz(nt: Any, lens_root: Any, ap_keys: list[tuple[int, float]]) -> tuple[Any, Any]:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt)
    return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0]), sep.outputs["X"]
def _stack_y_clip(nt: Any, stack_root: Any, hy: float, pad: float = 0.0005) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, stack_root), sep.inputs["Vector"])
    return _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -hy + pad, -hy + pad + 0.0012, 0.0, 1.0), _mr(nt, sep.outputs["Y"], hy - pad - 0.0012, hy - pad, 1.0, 0.0), True)
def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll_col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    for o in objs:
        if o is not None and o.name not in ll_col.objects: ll_col.objects.link(o)
    for lo in lights:
        if lo is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_col
    return ll_col
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _walk(x: Any) -> None:
        if isinstance(x, bpy.types.Object):
            for o in (x, *getattr(x, "children_recursive", ())):
                if id(o) not in seen: seen.add(id(o)); found.append(o)
        elif isinstance(x, dict): [_walk(v) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [_walk(v) for v in x]
    _walk(item); return found

def _discover_clamped_card_objs(cards_info: Any, C: Any) -> list[bpy.types.Object]:
    """Find ONLY the 8 clamped card-deck meshes (NEVER C-clamp, cradle, 5-deck rack, pocket or reveal cards)."""
    def _ok(o: bpy.types.Object) -> bool:
        nm = o.name.lower()
        is_card = any(k in nm for k in ("deck", "card", "brick", "pack"))
        return o.type == "MESH" and not o.name.startswith("Hero_P20_XRay") and not any(k in nm for k in _EXCL_TOKS) and (is_card or "clamp" not in nm)
    if isinstance(cards_info, dict):
        pref = ("clamp_decks", "clamped_decks", "stack_decks", "eight_decks", "deck_meshes", "clamped_stack", "decks", "brick", "stack", "cards")
        objs = [o for o in _extract_objs([cards_info.get(k) for k in pref]) if _ok(o)]
        if objs: return objs
    y0, y1, zc, out = float(C.Y_STACK_FRONT) - 0.03, float(C.Y_STACK_BACK) + 0.03, float(C.Z_LINE), []
    for o in bpy.data.objects:
        if not _ok(o) or not o.bound_box: continue
        if any(k in o.name.lower() for k in ("deck", "card", "stack", "brick", "pack")):
            ctr = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8.0
            if abs(ctr.x) < 0.22 and y0 <= ctr.y <= y1 and abs(ctr.z - zc) < 0.08: out.append(o)
    return out

def _inject_card_cutout(objs: list[bpy.types.Object], lens_root: Any, ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], hole_r: float) -> int:
    """Cut circular optical window on +X clamped card faces while keeping real 8-deck brick & C-clamp solid outside."""
    patched, cloned = 0, {}
    for o in objs:
        if o.type != "MESH": continue
        for slot in o.material_slots:
            base = slot.material
            if base is None or not base.use_nodes or base.node_tree is None or base.name.endswith("_P20XRayCut"): continue
            if base.name in cloned: slot.material = cloned[base.name]; continue
            mc = base.copy(); mc.name = f"{base.name}_P20XRayCut"; nt = mc.node_tree
            out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_n is None or not out_n.inputs["Surface"].is_linked: continue
            orig_sock = out_n.inputs["Surface"].links[0].from_socket
            r_yz, x_loc = _radial_yz(nt, lens_root, ap_keys)
            xw_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(xw_v.outputs[0], xw_keys, nt)
            cut = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, r_yz, hole_r - 0.0005, hole_r + 0.0005, 1.0, 0.0), _mr(nt, x_loc, -0.026, -0.022, 0.0, 1.0), True), _mr(nt, xw_v.outputs[0], 0.01, 0.06, 0.0, 1.0), True)
            tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(cut, mx.inputs["Fac"]); nt.links.new(orig_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out_n.inputs["Surface"])
            slot.material = cloned[base.name] = mc; patched += 1
    return patched

def _mat_steel_bezel(name: str, ref_obj: Any) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 210.0, 7.0, 0.58, 0.09, 0.00018
    nt.links.new(_tex_vec(nt, ref_obj, (26.0, 6.0, 26.0)), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.11, 0.13, 0.16, 1.0), (0.24, 0.27, 0.31, 1.0)), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.95, Roughness=0.20, Anisotropic=0.55); _wire_fade(nt, bs.outputs["BSDF"], out); return m

def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1]); return _mn(nt, "ABSOLUTE", d.outputs["Value"], clamp=True)

def _mat_card_sheet(name: str, is_red: bool, stack_root: Any, lens_root: Any, shock_root: Any, ap_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Polymer-coated translucent-edge ivory or crimson-red laminated card sheet with subtle local friction blush."""
    m, nt, out = _new_mat(name)
    bs, ns, wv, bmp, lw = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeBump", "ShaderNodeLayerWeight"))
    v_loc = _tex_vec(nt, stack_root); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 240.0, 7.0, 0.62
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Y", 145.0, 1.2
    nt.links.new(v_loc, ns.inputs["Vector"]); nt.links.new(v_loc, wv.inputs["Vector"])
    c0, c1 = ((0.46, 0.032, 0.030, 1.0), (0.72, 0.068, 0.056, 1.0)) if is_red else ((0.76, 0.71, 0.62, 1.0), (0.93, 0.89, 0.81, 1.0))
    col_c = _mix_c(nt, _mn(nt, "MULTIPLY", wv.outputs["Fac"], 0.45, True), _mix_c(nt, ns.outputs["Fac"], c0, c1), (0.92, 0.87, 0.78, 1.0) if is_red else (0.64, 0.58, 0.49, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); cr_a = nt.nodes.new("ShaderNodeValToRGB")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.0045
    cr_a.color_ramp.elements[0].position, cr_a.color_ramp.elements[0].color = 0.12, (0.48, 0.40, 0.34, 1.0)
    cr_a.color_ramp.elements[1].position, cr_a.color_ramp.elements[1].color = 0.88, (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr_a.inputs["Fac"]); nt.links.new(_mix_c(nt, 1.0, col_c, cr_a.outputs["Color"], blend="MULTIPLY"), bs.inputs["Base Color"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.00022
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.65), _mn(nt, "MULTIPLY", wv.outputs["Fac"], 0.35)), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    dist_b = nt.nodes.new("ShaderNodeVectorMath"); dist_b.operation, dist_b.inputs[1].default_value = "DISTANCE", (0.0, 0.0, 0.0); nt.links.new(_tex_vec(nt, shock_root), dist_b.inputs[0])
    heat = _mr(nt, dist_b.outputs["Value"], 0.005, 0.015, 1.0, 0.0)
    nt.links.new(_mix_c(nt, heat, (0.95, 0.16, 0.002, 1.0), (1.0, 0.26, 0.004, 1.0)), bs.inputs["Emission Color"]); nt.links.new(_mn(nt, "MULTIPLY", heat, 1.4), bs.inputs["Emission Strength"])
    _set_bsdf(bs, Metallic=0.0, Roughness=(0.30 if is_red else 0.38), **{"Specular IOR Level": 0.48, "Coat Weight": (0.68 if is_red else 0.52), "Coat Roughness": 0.13, "Subsurface Weight": (0.14 if is_red else 0.22), "Subsurface Scale": 0.0018})
    lw.inputs["Blend"].default_value = 0.28; edge_op = _mr(nt, lw.outputs["Facing"], 0.0, 1.0, 1.0, 0.80)
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, hy), True)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mn(nt, "MULTIPLY", clip, edge_op, True), cull_bf=True); return m

def _mat_card_backplate(name: str, stack_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], by_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Rich striated crimson-ivory layered card-pack backing inside torn channel (ZERO black void)."""
    m, nt, out = _new_mat(name); bs, wv, ns, sep = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ"))
    v_loc = _tex_vec(nt, stack_root); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Y", 125.0, 1.6
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 6.0
    nt.links.new(v_loc, wv.inputs["Vector"]); nt.links.new(v_loc, ns.inputs["Vector"]); nt.links.new(v_loc, sep.inputs["Vector"])
    by_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(by_v.outputs[0], by_keys, nt)
    wake = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "SUBTRACT", by_v.outputs[0], sep.outputs["Y"]), -0.002, 0.012, 0.0, 1.0), _mr(nt, _mn(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0, 0.012, 0.55, 0.0), True)
    base_c = _mix_c(nt, wv.outputs["Fac"], (0.30, 0.06, 0.05, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.58, 0.50, 0.41, 1.0), (0.74, 0.66, 0.56, 1.0)))
    nt.links.new(_ao_mul(nt, _mix_c(nt, wake, base_c, (0.24, 0.09, 0.04, 1.0)), 0.012, (0.18, 0.08, 0.05), 0.14, 0.86), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.0, Roughness=0.52, **{"Specular IOR Level": 0.35, "Emission Color": (0.52, 0.24, 0.14, 1.0), "Emission Strength": 0.22})
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); fac = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, hy), True)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, cull_bf=True); return m

def _mat_friction_heat(name: str, stack_root: Any, lens_root: Any, shock_root: Any, ap_keys: list[tuple[int, float]], drag_keys: list[tuple[int, float]], phase_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Soft feathered `|N·I|^2.2 * 3D_noise` molten amber friction heat (`(1.0,0.26,0.004)`, `em=4.5..6.8`, shadow_bypass)."""
    m, nt, out = _new_mat(name); em, nw, ns, sc_w, ad_w, sep = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ"))
    v_sh = _tex_vec(nt, shock_root); nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = 48.0, 3.5, 0.55
    sc_w.operation, ad_w.operation, sc_w.inputs["Scale"].default_value = "SCALE", "ADD", 0.0038
    nt.links.new(v_sh, nw.inputs["Vector"]); nt.links.new(nw.outputs["Color"], sc_w.inputs[0]); nt.links.new(v_sh, ad_w.inputs[0]); nt.links.new(sc_w.outputs["Vector"], ad_w.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 165.0, 6.0, 0.62
    nt.links.new(ad_w.outputs["Vector"], ns.inputs["Vector"]); nt.links.new(v_sh, sep.inputs["Vector"])
    core = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.2, True)
    dg_v, ph_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"); _kf_sock(dg_v.outputs[0], drag_keys, nt); _kf_sock(ph_v.outputs[0], phase_keys, nt)
    ax = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -0.014, -0.003, 0.0, 1.0), _mr(nt, sep.outputs["Y"], 0.002, 0.011, 1.0, 0.0), True)
    n_mask = _mr(nt, ns.outputs["Fac"], 0.28, 0.78, 0.0, 1.0)
    hot = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, n_mask, True), ax, True)
    nt.links.new(_mix_c(nt, n_mask, (0.96, 0.17, 0.002, 1.0), (1.0, 0.26, 0.004, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "MULTIPLY", _mr(nt, n_mask, 0.0, 1.0, 4.5, 6.8), _mr(nt, dg_v.outputs[0], 0.0, 1.0, 0.55, 1.0)), em.inputs["Strength"])
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0006, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, hy, pad=0.0007), True)
    fac = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", hot, _mn(nt, "MULTIPLY", dg_v.outputs[0], clip, True), True), 0.62, True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=fac, cull_bf=True); return m

def _sheet_deform(y0: float, y_rel: float, z_rest: float, u_z: float, sgn: float, by: float, r_sc: float, r_bul0: float) -> tuple[float, float, float]:
    """Exact non-interpenetrating card-sheet +Y bow-wave ahead of bullet & seamless radial parting behind nose (ZERO mid-lens seam)."""
    r_bul, dy = r_bul0 * r_sc, y0 - by
    env_a = math.exp(-((dy / 0.0125) ** 1.65)) if dy >= 0.0 else math.exp(-((dy / 0.0045) ** 2))
    bow_y = (0.0066 + 0.0036 * (r_sc - 1.0)) * env_a * math.exp(-((abs(z_rest) / (r_bul * 2.1 + 0.008)) ** 2))
    tear = SA.smoothstep(0.0025, -0.0032, dy)
    dz_part = tear * (r_bul + 0.0014) * ((1.0 - u_z) ** 1.35)
    curl_y = tear * (0.0042 + 0.0024 * (r_sc - 1.0)) * ((1.0 - u_z) ** 2.2) * math.exp(-((max(0.0, -dy) / 0.036) ** 2))
    xf = 0.0245 - tear * 0.0085 * ((1.0 - u_z) ** 2.0)
    return xf, y_rel + bow_y + curl_y, z_rest + sgn * dz_part

def _build_flexing_cards(col: Any, stack_root: Any, m_iv: Any, m_rd: Any, m_bk: Any, C: Any, vis: tuple[int, int], tf: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build 48 seamless laminated flexing playing-card sheets (ZERO z=0 seam) + watertight interior backing."""
    n_sh, nz, ht, xb = 48, 8, 0.00066, -0.0220
    y_st, y_len, hz, r_bul0 = float(C.Y_STACK_FRONT), float(C.CLAMP_STACK_LEN), float(C.CARD_HALF_Z), float(C.BULLET_RAD)
    y_ctr, u_zs, bm, meta = y_st + 0.5 * y_len, [(k / float(nz)) ** 1.45 for k in range(nz + 1)], bmesh.new(), []
    for i in range(n_sh):
        y0 = y_st + (float(i) + 0.5) * (y_len / float(n_sh)); y_rel, is_div = y0 - y_ctr, (i % 6 == 0)
        for sgn in (1.0, -1.0):
            rings = []
            for uz in u_zs:
                zr, xf, v0 = sgn * uz * hz, 0.0245, len(bm.verts)
                rings.append([bm.verts.new((xb, y_rel - ht, zr)), bm.verts.new((xf, y_rel - ht, zr)), bm.verts.new((xf, y_rel + ht, zr)), bm.verts.new((xb, y_rel + ht, zr))])
                meta.append((v0, y0, y_rel, zr, uz, sgn))
            for k in range(nz):
                a, b = rings[k], rings[k + 1]
                for quad, mi in (((a[1], a[2], b[2], b[1]), 1 if is_div else 0), ((a[0], a[1], b[1], b[0]), 0), ((a[2], a[3], b[3], b[2]), 1), ((a[3], a[0], b[0], b[3]), 1 if is_div else 0)):
                    fq = bm.faces.new(quad); fq.material_index = mi; fq.smooth = False
            fc = bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3])); fc.material_index, fc.smooth = (1 if is_div else 0), False
    sh_o = _finish_mesh("Hero_P20_XRay_CardSheets", bm, [m_iv, m_rd], col, stack_root, shadow=False, smooth=False)
    sh_o.shape_key_add(name="Basis", from_mix=False)
    sk_frs, sks = sorted(set(list(range(vis[0], vis[1], 8)) + [vis[1]])), []
    for fr in sk_frs:
        by, (r_sc, _) = float(C.bullet_pos_at(float(fr))[1]), C.bullet_pancake_at(float(fr))
        sk = sh_o.shape_key_add(name=f"Flex_{fr}", from_mix=False); sks.append((fr, sk))
        for v0, y0, y_rel, zr, uz, sgn in meta:
            xf, yf, zf = _sheet_deform(y0, y_rel, zr, uz, sgn, by, float(r_sc), r_bul0)
            sk.data[v0].co, sk.data[v0 + 1].co, sk.data[v0 + 2].co, sk.data[v0 + 3].co = Vector((xb, yf - ht, zf)), Vector((xf, yf - ht, zf)), Vector((xf, yf + ht, zf)), Vector((xb, yf + ht, zf))
    for idx, (fr, sk) in enumerate(sks):
        k_pts = [(1, 0.0), (fr, 1.0), (tf, 0.0)]
        if idx > 0: k_pts.append((sks[idx - 1][0], 0.0))
        if idx + 1 < len(sks): k_pts.append((sks[idx + 1][0], 0.0))
        for kf, val in dict(sorted(k_pts)).items(): sk.value = val; sk.keyframe_insert("value", frame=kf)
    SA.set_fcurve_interp(sh_o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(sh_o, [vis], total_frames=tf)
    bm_b = bmesh.new(); bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((-0.0245, 0.0, 0.0)) @ Matrix.Diagonal((0.0020, y_len - 0.0010, hz * 2.0, 1.0)))
    bk_o = _finish_mesh("Hero_P20_XRay_CardBackplate", bm_b, [m_bk], col, stack_root, shadow=False, smooth=False)
    SA.keyframe_visibility(bk_o, [vis], total_frames=tf); return sh_o, bk_o

def _build_friction_glow(col: Any, shock_root: Any, m_heat: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Two smooth nested feathered molten-amber friction heat sheaths hugging the widening slug tip (ZERO wireframe rails)."""
    bm = bmesh.new()
    for rx, ry0, ry1, rz, ph in ((0.0078, -0.010, 0.0065, 0.0078, 0.4), (0.0114, -0.013, 0.0088, 0.0114, 2.3)):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
        for v in ret["verts"]:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); u01, ang = max(0.0, 0.5 * (uy + 1.0)), math.atan2(uz, ux)
            env = math.sin(math.pi * (u01 ** 0.68)) * (1.0 - 0.18 * u01)
            rip = 1.0 + 0.06 * math.sin(2.0 * ang + 2.2 * uy + ph) + 0.04 * math.cos(3.0 * ang - 2.6 * uy + ph)
            v.co = Vector((rx * ux * env * rip + 0.0025, SA.lerp(ry0, ry1, u01), rz * uz * env * rip))
    o = _finish_mesh("Hero_P20_XRay_FrictionGlow", bm, [m_heat], col, shock_root, shadow=False, smooth=True)
    o.visible_glossy = o.visible_diffuse = False; SA.keyframe_visibility(o, [vis], total_frames=tf); return o

_LENS_AP_R = 0.0265  # Inner aperture 26.5mm -> outer steel bezel radius = 0.0290m (>=6mm clear of clamp posts!)

def _build_xray_portal(col: Any, lens_root: Any, stack_root: Any, C: Any, ap_frs: list[int], ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], vis: tuple[int, int], tf: int) -> dict[str, Any]:
    """72-seg machined steel/glass bezel (outer r=0.029m, +5mm camera-ward at CARD_HALF_X+0.007) + interior lights."""
    cs, lr, x_bez, x_gl, ns_r = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), _LENS_AP_R, float(C.CARD_HALF_X) + 0.007, float(C.CARD_HALF_X) + 0.0082, 72
    m_bz, (m_rm, nt_r, out_r) = _mat_steel_bezel("Mat_P20_XRay_SteelBezel", stack_root), _new_mat("Mat_P20_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.92, 0.44, 0.08, 1.0), (1.0, 0.64, 0.20, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.28, 0.58), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
    _wire_fade(nt_r, em_r.outputs["Emission"], out_r, _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.45, 1.0))
    def _anim(o: bpy.types.Object) -> bpy.types.Object:
        for fr in ap_frs:
            if vis[0] <= fr <= vis[1]: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((cs * x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (math.tau * i / float(ns_r),)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        return _anim(_finish_mesh(name, bm, [mat], col, lens_root, shadow=False))
    bz_o = _torus("Hero_P20_XRay_SteelBezel", m_bz, ((-0.0004, 0.0014), (0.0008, 0.0026), (0.0021, 0.0026), (0.0025, 0.0010), (0.0025, -0.0072), (-0.0004, -0.0072)))
    rm_o = _torus("Hero_P20_XRay_OpticRim", m_rm, ((-0.0008, 0.0004), (-0.0005, 0.0010), (-0.0001, 0.0010), (0.0001, 0.0002), (0.0001, -0.0010), (-0.0008, -0.0010)))
    rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P20_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.96, 0.98, 1.0, 1.0), 0.06, 0.05
    r_gl = lr - 0.0002; r_yz_g, _ = _radial_yz(nt_g, lens_root, ap_keys)
    edge_r = _mn(nt_g, "POWER", _mr(nt_g, r_yz_g, r_gl * 0.84, r_gl, 0.0, 1.0), 2.4, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.012, 0.052), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * x_gl + cs * 0.00018, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * x_gl + cs * 0.00018 * (1.0 - u * u), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 1.0)]
    for i in range(ns_r): bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])).smooth = True
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r): bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])).smooth = True
    gl_o = _anim(_finish_mesh("Hero_P20_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False, recalc=False)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, pwr, lsz, vis_g in (("L_P20_XRayMicroKey", (cs * 0.14, -0.14, 0.16), (1.0, 0.94, 0.84), 0.85, 0.042, False), ("L_P20_XRayBulletRim", (cs * 0.11, 0.13, -0.12), (1.0, 0.80, 0.46), 0.68, 0.032, True)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(110.0)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_transmission = lens_root, Vector(lloc), False, vis_g, False
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in ap_frs: ld.energy = pwr * (float(C.xray_weight_at(float(fr))) if vis[0] <= fr <= vis[1] else 0.0); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"steel_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_key": lights[0], "bullet_rim": lights[1]}

def build_xray_cards(col: Any, scene: Any = None, C: Any = None, cards_info: Any = None, gun_info: Any = None) -> dict[str, Any]:
    """Build Beat 4B (f785..966) anchored playing-card X-ray portal (strictly inside clamp bounds), seamless cards & feathered heat."""
    if isinstance(col, bpy.types.Scene) and scene is not None: scene, col = col, scene
    scene = bpy.context.scene if scene is None else scene; C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 32)
    f0, f1 = int(C.BEATS["4B_XRAY_PANCAKE"][0]), int(C.BEATS["4B_XRAY_PANCAKE"][1])
    vis, y_ctr, hy = (f0, f1), float(C.Y_STACK_FRONT) + 0.5 * float(C.CLAMP_STACK_LEN), 0.5 * float(C.CLAMP_STACK_LEN)
    y_lo, y_hi = float(C.Y_STACK_FRONT) + 0.035, float(C.Y_STACK_BACK) - 0.035
    stack_root, lens_root, shock_root = (bpy.data.objects.new(n, None) for n in ("Hero_P20_XRayStackRoot", "Hero_P20_XRayLensRoot", "Hero_P20_XRayShockRoot"))
    stack_root.location = Vector((0.0, y_ctr, float(C.Z_LINE)))
    for rt in (stack_root, lens_root, shock_root):
        rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.022, True, True; col.objects.link(rt)
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1, 2)) + [f1, min(tf, f1 + 1), tf])):
        bp = C.bullet_pos_at(float(fr)); r_sc, _ = C.bullet_pancake_at(float(fr))
        lens_root.location = Vector((0.0, max(y_lo, min(y_hi, float(bp[1]))), float(C.Z_LINE))); lens_root.keyframe_insert("location", frame=fr)
        shock_root.location, shock_root.scale = Vector(bp), Vector((0.88 + 0.32 * float(r_sc), 1.0, 0.85 + 0.42 * float(r_sc)))
        shock_root.keyframe_insert("location", frame=fr); shock_root.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp((lens_root, shock_root), "BEZIER", handle_type="AUTO_CLAMPED")
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 10)) + [840, 860, 900] + list(range(f1 - 10, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr))) if f0 <= fr <= f1 else 0.0) for fr in ap_frs]
    by_keys = [(fr, float(C.bullet_pos_at(float(fr))[1]) - y_ctr) for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f1]))]
    drag_keys = [(1, 0.0), (f0 - 1, 0.0), (f0, 0.45), (int(C.EV["xray_start"]), 0.78), (820, 0.96), (860, 1.0), (920, 0.94), (int(C.EV["xray_end"]), 0.72), (f1, 0.0), (tf, 0.0)]
    phase_keys, lr, r_clip = [(f0, 0.0), (840, 16.0), (900, 34.0), (f1, 48.0)], _LENS_AP_R, _LENS_AP_R - 0.0002
    bpy.context.view_layer.update()
    patched = _inject_card_cutout(_discover_clamped_card_objs(cards_info, C), lens_root, ap_keys, xw_keys, hole_r=lr + 0.0002)
    m_iv, m_rd = _mat_card_sheet("Mat_P20_XRay_CardIvory", False, stack_root, lens_root, shock_root, ap_keys, r_clip, hy), _mat_card_sheet("Mat_P20_XRay_CardRedLam", True, stack_root, lens_root, shock_root, ap_keys, r_clip, hy)
    m_bk, m_ht = _mat_card_backplate("Mat_P20_XRay_CardBackplate", stack_root, lens_root, ap_keys, by_keys, r_clip, hy), _mat_friction_heat("Mat_P20_XRay_FrictionHeat", stack_root, lens_root, shock_root, ap_keys, drag_keys, phase_keys, r_clip - 0.0002, hy)
    sh_o, bk_o = _build_flexing_cards(col, stack_root, m_iv, m_rd, m_bk, C, vis, tf)
    glow_o, portal = _build_friction_glow(col, shock_root, m_ht, vis, tf), _build_xray_portal(col, lens_root, stack_root, C, ap_frs, ap_keys, xw_keys, vis, tf)
    b_src = gun_info.get("bullet") if isinstance(gun_info, dict) else (cards_info.get("bullet") if isinstance(cards_info, dict) else None)
    b_objs = _extract_objs(b_src) if b_src is not None else [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in ("p20_bullet", "hero_bullet", "slug"))]
    _link_receivers("LL_P20_XRayInterior", [sh_o, bk_o, portal["steel_bezel"], *b_objs], [portal["micro_key"]])
    ext_rims = _extract_objs(gun_info.get("bullet_rim_lights")) if isinstance(gun_info, dict) else [o for o in bpy.data.objects if o.type == "LIGHT" and "bulletrim" in o.name.lower().replace("_", "")]
    _link_receivers("LL_P20_BulletOnly", b_objs, [portal["bullet_rim"], *ext_rims])
    return {"patched_card_mats": patched, "stack_root": stack_root, "lens_root": lens_root, "shock_root": shock_root, "card_sheets": sh_o, "card_backplate": bk_o, "friction_glow": glow_o, "apply_card_cutout": lambda objs: _inject_card_cutout(_extract_objs(objs), lens_root, ap_keys, xw_keys, hole_r=lr + 0.0002), "link_bullet_rim": lambda objs: (_link_receivers("LL_P20_BulletOnly", _extract_objs(objs), [portal["bullet_rim"]]), _link_receivers("LL_P20_XRayInterior", _extract_objs(objs), [portal["micro_key"]])), **portal}
