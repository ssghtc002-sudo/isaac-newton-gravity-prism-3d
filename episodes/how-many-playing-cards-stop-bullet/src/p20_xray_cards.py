"""p20_xray_cards.py — Beat 4B (f785..966) World-Anchored Flush Playing-Card X-Ray Cutaway, Charred Bore & Satin Bezel (<= 340L)."""
from __future__ import annotations
import math, sys; from pathlib import Path; from typing import Any
import bmesh, bpy; from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p20_contract as _C_DEFAULT, studio_animation as SA  # noqa: E402

_EXCL_TOKS = ("c_clamp", "cclamp", "jaw", "screw", "bolt", "cradle", "steel", "metal", "frame", "bracket", "rack", "five", "5deck", "pocket", "reveal", "hand", "drop", "fold", "table", "felt", "bullet", "slug", "glock", "hero_goyal", "mpfb", "xray", "x_ray", "lens", "bezel", "shred", "debris", "confetti", "chip", "whiskey")
_LENS_AP_R = 0.0258  # Inner aperture 25.8mm -> outer steel bezel 28.3mm

def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]
    return nd.outputs["Value"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    [setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]) for i, v in ((0, fac), (6, a), (7, b))]
    return nd.outputs[2]

def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _set_bsdf(bs: Any, **kw: Any) -> None:
    [setattr(bs.inputs[k], "default_value", v) for k, v in kw.items() if k in bs.inputs]

def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]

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
    for m in mats: me.materials.append(m)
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

def _stack_y_clip(nt: Any, stack_root: Any, hy: float, pad: float = 0.0004) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, stack_root), sep.inputs["Vector"])
    return _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -hy + pad, -hy + pad + 0.0010, 0.0, 1.0), _mr(nt, sep.outputs["Y"], hy - pad - 0.0010, hy - pad, 1.0, 0.0), True)

def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll_col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    [ll_col.objects.link(o) for o in objs if o is not None and o.name not in ll_col.objects]
    [setattr(lo.light_linking, "receiver_collection", ll_col) for lo in lights if lo is not None and hasattr(lo, "light_linking")]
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
    def _ok(o: bpy.types.Object) -> bool:
        nm = o.name.lower(); is_card = any(k in nm for k in ("deck", "card", "brick", "pack"))
        return o.type == "MESH" and not o.name.startswith("Hero_P20_XRay") and not any(k in nm for k in _EXCL_TOKS) and (is_card or "clamp" not in nm)
    if isinstance(cards_info, dict):
        pref = ("clamp_decks", "clamped_decks", "stack_decks", "eight_decks", "deck_meshes", "clamped_stack", "decks", "brick", "stack", "cards")
        if (objs := [o for o in _extract_objs([cards_info.get(k) for k in pref]) if _ok(o)]): return objs
    y0, y1, zc, out = float(C.Y_STACK_FRONT) - 0.03, float(C.Y_STACK_BACK) + 0.03, float(C.Z_LINE), []
    for o in bpy.data.objects:
        if not _ok(o) or not o.bound_box: continue
        if any(k in o.name.lower() for k in ("deck", "card", "stack", "brick", "pack")):
            ctr = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8.0
            if abs(ctr.x) < 0.22 and y0 <= ctr.y <= y1 and abs(ctr.z - zc) < 0.08: out.append(o)
    return out

def _inject_card_cutout(objs: list[bpy.types.Object], lens_root: Any, ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], hole_r: float) -> int:
    """Cut clean circular portal on +X clamped card faces while exterior 8 decks & clamp stay solid."""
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
    """Neutral satin brushed gunmetal bezel (Rough 0.36..0.44, Coat=0, Tangent linked — ZERO green room reflection!)."""
    m, nt, out = _new_mat(name)
    bs, ns, tg, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTangent", "ShaderNodeBump"))
    tg.direction_type, tg.axis = "RADIAL", "X"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 210.0, 7.0, 0.58
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00016
    nt.links.new(_tex_vec(nt, ref_obj, (24.0, 6.0, 24.0)), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); nt.links.new(tg.outputs["Tangent"], bs.inputs["Tangent"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.18, 0.19, 0.21, 1.0), (0.30, 0.31, 0.33, 1.0)), bs.inputs["Base Color"])
    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.15, 0.85, 0.36, 0.44), bs.inputs["Roughness"])
    _set_bsdf(bs, Metallic=0.90, Anisotropic=0.45, **{"Coat Weight": 0.0, "Specular IOR Level": 0.42, "Emission Strength": 0.0})
    _wire_fade(nt, bs.outputs["BSDF"], out); return m

def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1])
    return _mn(nt, "ABSOLUTE", d.outputs["Value"], clamp=True)

def _mat_world_card_block(name: str, stack_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], by_keys: list[tuple[int, float]], clip_r: float, hy: float, deck_thick: float) -> bpy.types.Material:
    """100% world-anchored flush 416-card-edge cross-section (1:1 exterior alignment!) + deep charred bore cavity behind slug."""
    m, nt, out = _new_mat(name)
    bs, sep, wv_c, ns, ns_f, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    v_loc = _tex_vec(nt, stack_root)
    wv_c.wave_type, wv_c.bands_direction, wv_c.inputs["Scale"].default_value, wv_c.inputs["Distortion"].default_value = "BANDS", "Y", 1020.0, 0.25
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 180.0, 7.0, 0.65
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 480.0, 6.0, 0.68
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 14, False, 0.012
    for nd in (sep, wv_c, ns, ns_f): nt.links.new(v_loc, nd.inputs["Vector"])
    # Exact world-space 416-card edge striations (0.2885mm pitch) & exact 15.0mm deck-divider grooves aligned to outer decks
    y_from_front = _mn(nt, "ADD", sep.outputs["Y"], hy)
    fine = _mr(nt, _mn(nt, "SINE", _mn(nt, "ADD", _mn(nt, "MULTIPLY", y_from_front, math.tau / 0.0002885), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.45))), -0.78, 0.78, 0.0, 1.0)
    seam = _mr(nt, _mn(nt, "PINGPONG", y_from_front, 0.5 * float(deck_thick)), 0.00020, 0.00115, 0.0, 1.0)
    ply = _mix_c(nt, fine, (0.36, 0.31, 0.25, 1.0), (0.86, 0.81, 0.72, 1.0))
    ply_blue = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, wv_c.outputs["Fac"], 0.72, 0.94, 0.0, 1.0), 0.68, True), ply, (0.16, 0.22, 0.32, 1.0))
    cards_col = _mix_c(nt, seam, (0.075, 0.058, 0.044, 1.0), ply_blue)
    # Deep charred cylindrical bore cavity + scorched umber rim strictly behind bullet nose (y < by + 0.0080)
    by_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(by_v.outputs[0], by_keys, nt)
    behind = _mr(nt, _mn(nt, "SUBTRACT", by_v.outputs[0], sep.outputs["Y"]), -0.0080, -0.0010, 0.0, 1.0)
    az_j = _mn(nt, "ADD", _mn(nt, "ABSOLUTE", sep.outputs["Z"]), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.0022))
    scorch_rim = _mn(nt, "MULTIPLY", behind, _mr(nt, az_j, 0.0054, 0.0092, 0.84, 0.0), True)
    bore_char = _mn(nt, "MULTIPLY", behind, _mr(nt, az_j, 0.0044, 0.0064, 1.0, 0.0), True)
    col_sc = _mix_c(nt, scorch_rim, cards_col, (0.14, 0.068, 0.028, 1.0))
    col_ch = _mix_c(nt, bore_char, col_sc, _mix_c(nt, ns_f.outputs["Fac"], (0.012, 0.009, 0.007, 1.0), (0.048, 0.032, 0.022, 1.0)))
    nt.links.new(_mix_c(nt, 1.0, col_ch, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.32, 1.0), blend="MULTIPLY"), bs.inputs["Base Color"])
    nt.links.new(_mr(nt, bore_char, 0.0, 1.0, 0.62, 0.94), bs.inputs["Roughness"])
    h_cards = _mn(nt, "ADD", _mn(nt, "MULTIPLY", fine, 0.52), _mn(nt, "MULTIPLY", seam, 0.48))
    h_tot = _mn(nt, "ADD", _mn(nt, "MULTIPLY", h_cards, _mn(nt, "SUBTRACT", 1.0, _mn(nt, "MULTIPLY", bore_char, 0.65), True)), _mn(nt, "MULTIPLY", ns_f.outputs["Fac"], _mn(nt, "ADD", 0.20, _mn(nt, "MULTIPLY", bore_char, 0.55))))
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.56, 0.00042
    nt.links.new(h_tot, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, Metallic=0.0, **{"Diffuse Roughness": 0.82, "Specular IOR Level": 0.16, "Subsurface Weight": 0.02, "Subsurface Scale": 0.0010, "Emission Strength": 0.0})
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys)
    fac = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, hy), True)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, cull_bf=True); return m

def _mat_friction_heat(name: str, stack_root: Any, lens_root: Any, shock_root: Any, ap_keys: list[tuple[int, float]], drag_keys: list[tuple[int, float]], clip_r: float, hy: float) -> bpy.types.Material:
    """Subtle contact-rim friction glow tucked behind nose (`|N·I|^2.6`, alpha<=0.14, zero haze veil over copper slug)."""
    m, nt, out = _new_mat(name)
    em, nw, ns, sc_w, ad_w, sep = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ"))
    v_sh = _tex_vec(nt, shock_root); nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = 52.0, 3.5, 0.55
    sc_w.operation, ad_w.operation, sc_w.inputs["Scale"].default_value = "SCALE", "ADD", 0.0032
    nt.links.new(v_sh, nw.inputs["Vector"]); nt.links.new(nw.outputs["Color"], sc_w.inputs[0]); nt.links.new(v_sh, ad_w.inputs[0]); nt.links.new(sc_w.outputs["Vector"], ad_w.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 180.0, 6.0, 0.62
    nt.links.new(ad_w.outputs["Vector"], ns.inputs["Vector"]); nt.links.new(v_sh, sep.inputs["Vector"])
    core = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.6, True)
    dg_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(dg_v.outputs[0], drag_keys, nt)
    ax = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -0.009, -0.002, 0.0, 1.0), _mr(nt, sep.outputs["Y"], 0.002, 0.007, 1.0, 0.0), True)
    n_mask = _mr(nt, ns.outputs["Fac"], 0.36, 0.82, 0.0, 1.0)
    hot = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, n_mask, True), ax, True)
    nt.links.new(_mix_c(nt, n_mask, (0.98, 0.24, 0.004, 1.0), (1.0, 0.44, 0.012, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "MULTIPLY", _mr(nt, n_mask, 0.0, 1.0, 2.4, 4.0), _mr(nt, dg_v.outputs[0], 0.0, 1.0, 0.55, 1.0)), em.inputs["Strength"])
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0006, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, hy, pad=0.0006), True)
    fac = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", hot, _mn(nt, "MULTIPLY", dg_v.outputs[0], clip, True), True), 0.14, True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=fac, cull_bf=True); return m

def _build_world_card_block(col: Any, stack_root: Any, m_blk: Any, C: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Single continuous 100% world-anchored flush card-stack cross-section with carved charred bore (ZERO slats/gaps/cusp!)."""
    y_st, y_len, hz, r_b = float(C.Y_STACK_FRONT), float(C.CLAMP_STACK_LEN), float(C.CARD_HALF_Z), float(C.BULLET_RAD)
    y_ctr, ny, nz, x_face = y_st + 0.5 * y_len, 112, 42, 0.0054
    bm, grid, meta = bmesh.new(), [], []
    for iz in range(nz + 1):
        u_z = 2.0 * (iz / float(nz)) - 1.0; zv = hz * math.copysign(abs(u_z) ** 1.45, u_z); row = []
        for iy in range(ny + 1):
            yr = -0.5 * y_len + 0.0003 + (y_len - 0.0006) * (iy / float(ny))
            row.append(bm.verts.new((x_face, yr, zv))); meta.append((len(meta), y_ctr + yr, yr, zv))
        grid.append(row)
    for iz in range(nz):
        for iy in range(ny): bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy])).smooth = True
    blk_o = _finish_mesh("Hero_P20_XRay_CardBackplate", bm, [m_blk], col, stack_root, shadow=False, smooth=True, recalc=False)
    for p in blk_o.data.polygons:
        if p.normal.x < 0.0: p.flip()
    blk_o.shape_key_add(name="Basis", from_mix=False)
    sk_frs, sks, r_bore = sorted(set(list(range(vis[0], vis[1], 6)) + [vis[1]])), [], r_b + 0.0017
    for fr in sk_frs:
        by = float(C.bullet_pos_at(float(fr))[1]); sk = blk_o.shape_key_add(name=f"Bore_{fr}", from_mix=False); sks.append((fr, sk))
        for vi, y0, yr, zv in meta:
            dy, az = y0 - by, abs(zv)
            # Ogive-matched smooth passage front starting right at bullet tip (+7.75mm) -> full copper nose unobstructed!
            t_pass = SA.smoothstep(0.0084, 0.0018, dy); u_r = min(1.0, az / r_bore); cav = math.sqrt(max(0.0, 1.0 - u_r * u_r))
            jag = 0.00065 * math.sin(yr * 520.0 + zv * 240.0) * t_pass * (1.0 - SA.smoothstep(r_bore * 0.7, r_bore * 1.35, az))
            lip = 0.0015 * t_pass * math.exp(-(((az - r_bore * 1.12) / 0.0022) ** 2))
            x_new = x_face - (x_face + 0.0112) * t_pass * cav + lip + jag
            bow_y = 0.0013 * math.exp(-(((dy - 0.0088) / 0.0046) ** 2)) * math.exp(-((az / 0.012) ** 2))
            z_flare = math.copysign(0.0012 * t_pass * math.exp(-(((az - r_bore * 1.08) / 0.0028) ** 2)), zv) if az > 1e-4 else 0.0
            sk.data[vi].co = Vector((x_new, yr + bow_y, zv + z_flare))
    for idx, (fr, sk) in enumerate(sks):
        k_pts = [(1, 0.0), (fr, 1.0), (tf, 0.0)] + ([(sks[idx - 1][0], 0.0)] if idx > 0 else []) + ([(sks[idx + 1][0], 0.0)] if idx + 1 < len(sks) else [])
        for kf, val in dict(sorted(k_pts)).items(): sk.value = val; sk.keyframe_insert("value", frame=kf)
    SA.set_fcurve_interp(blk_o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(blk_o, [vis], total_frames=tf)
    return blk_o

def _build_friction_glow(col: Any, shock_root: Any, m_heat: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    bm = bmesh.new()
    for rx, ry0, ry1, rz, ph in ((0.0055, -0.008, 0.0050, 0.0064, 0.4), (0.0074, -0.010, 0.0062, 0.0086, 2.3)):
        for v in bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)["verts"]:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); u01, ang = max(0.0, 0.5 * (uy + 1.0)), math.atan2(uz, ux)
            env = math.sin(math.pi * (u01 ** 0.68)) * (1.0 - 0.18 * u01)
            rip = 1.0 + 0.06 * math.sin(2.0 * ang + 2.2 * uy + ph) + 0.04 * math.cos(3.0 * ang - 2.6 * uy + ph)
            v.co = Vector((min(-0.0005, rx * ux * env * rip - 0.0032), SA.lerp(ry0, ry1, u01), rz * uz * env * rip))
    o = _finish_mesh("Hero_P20_XRay_FrictionGlow", bm, [m_heat], col, shock_root, shadow=False, smooth=True)
    o.visible_glossy = o.visible_diffuse = False; SA.keyframe_visibility(o, [vis], total_frames=tf); return o

def _build_xray_portal(col: Any, lens_root: Any, stack_root: Any, C: Any, ap_frs: list[int], ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], vis: tuple[int, int], tf: int) -> dict[str, Any]:
    """72-seg neutral satin gunmetal bezel + raking interior key/fill & light-linked copper bullet rim."""
    cs, lr, x_bez, x_gl, ns_r = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), _LENS_AP_R, float(C.CARD_HALF_X) + 0.007, float(C.CARD_HALF_X) + 0.0082, 72
    m_bz, (m_rm, nt_r, out_r) = _mat_steel_bezel("Mat_P20_XRay_SteelBezel", stack_root), _new_mat("Mat_P20_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.86, 0.72, 0.48, 1.0), (0.96, 0.84, 0.62, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.18, 0.36), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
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
    edge_r = _mn(nt_g, "POWER", _mr(nt_g, r_yz_g, r_gl * 0.86, r_gl, 0.0, 1.0), 2.6, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.010, 0.042), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * x_gl + cs * 0.00018, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * x_gl + cs * 0.00018 * (1.0 - u * u), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 1.0)]
    for i in range(ns_r): bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])).smooth = True
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r): bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])).smooth = True
    gl_o = _anim(_finish_mesh("Hero_P20_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False, recalc=False)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, pwr, lsz, vis_g in (("L_P20_XRayMicroKey", (cs * 0.14, -0.09, 0.11), (1.0, 0.94, 0.84), 2.5, 0.058, False), ("L_P20_XRayInteriorFill", (cs * 0.15, 0.07, -0.07), (0.96, 0.94, 0.90), 1.0, 0.078, False), ("L_P20_XRayBulletRim", (cs * 0.11, 0.07, 0.09), (1.0, 0.84, 0.52), 3.0, 0.036, True)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(96.0)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_transmission = lens_root, Vector(lloc), False, vis_g, False
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in ap_frs: ld.energy = pwr * (float(C.xray_weight_at(float(fr))) if vis[0] <= fr <= vis[1] else 0.0); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"steel_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_key": lights[0], "interior_fill": lights[1], "bullet_rim": lights[2]}

def build_xray_cards(col: Any, scene: Any = None, C: Any = None, cards_info: Any = None, gun_info: Any = None) -> dict[str, Any]:
    """Build Beat 4B (f785..966) world-anchored flush playing-card X-ray cutaway with charred bore & intact 9mm FMJ."""
    if isinstance(col, bpy.types.Scene) and scene is not None: scene, col = col, scene
    scene = bpy.context.scene if scene is None else scene; C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 32)
    f0, f1 = int(C.BEATS["4B_XRAY_PANCAKE"][0]), int(C.BEATS["4B_XRAY_PANCAKE"][1])
    vis, y_ctr, hy = (f0, f1), float(C.Y_STACK_FRONT) + 0.5 * float(C.CLAMP_STACK_LEN), 0.5 * float(C.CLAMP_STACK_LEN)
    y_lo, y_hi = float(C.Y_STACK_FRONT) + 0.020, float(C.Y_STACK_BACK) - 0.028
    stack_root, lens_root, shock_root = (bpy.data.objects.new(n, None) for n in ("Hero_P20_XRayStackRoot", "Hero_P20_XRayLensRoot", "Hero_P20_XRayShockRoot"))
    stack_root.location = Vector((0.0, y_ctr, float(C.Z_LINE)))
    for rt in (stack_root, lens_root, shock_root):
        rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.022, True, True; col.objects.link(rt)
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1, 2)) + [f1, min(tf, f1 + 1), tf])):
        bp = C.bullet_pos_at(float(fr))
        lens_root.location = Vector((0.0, max(y_lo, min(y_hi, float(bp[1]))), float(C.Z_LINE))); lens_root.keyframe_insert("location", frame=fr)
        shock_root.location, shock_root.scale = Vector(bp), Vector((1.0, 1.0, 1.0)); shock_root.keyframe_insert("location", frame=fr); shock_root.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp((lens_root, shock_root), "BEZIER", handle_type="AUTO_CLAMPED")
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 10)) + [840, 860, 900] + list(range(f1 - 10, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr))) if f0 <= fr <= f1 else 0.0) for fr in ap_frs]
    by_keys = [(fr, float(C.bullet_pos_at(float(fr))[1]) - y_ctr) for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f1]))]
    drag_keys = [(1, 0.0), (f0 - 1, 0.0), (f0, 0.45), (int(C.EV["xray_start"]), 0.78), (820, 0.96), (860, 1.0), (920, 0.94), (int(C.EV["xray_end"]), 0.72), (f1, 0.0), (tf, 0.0)]
    lr = _LENS_AP_R; bpy.context.view_layer.update()
    patched = _inject_card_cutout(_discover_clamped_card_objs(cards_info, C), lens_root, ap_keys, xw_keys, hole_r=lr + 0.0002)
    # Parallax-safe clip_r (lr + 4.5mm) fills 100% of aperture from camera angle while exterior clamped cards mask outside hole_r
    m_bk = _mat_world_card_block("Mat_P20_XRay_CardBackplate", stack_root, lens_root, ap_keys, by_keys, lr + 0.0045, hy, float(C.DECK_THICK_CLAMP))
    m_ht = _mat_friction_heat("Mat_P20_XRay_FrictionHeat", stack_root, lens_root, shock_root, ap_keys, drag_keys, lr - 0.0004, hy)
    bk_o = _build_world_card_block(col, stack_root, m_bk, C, vis, tf)
    glow_o, portal = _build_friction_glow(col, shock_root, m_ht, vis, tf), _build_xray_portal(col, lens_root, stack_root, C, ap_frs, ap_keys, xw_keys, vis, tf)
    b_src = gun_info.get("bullet") if isinstance(gun_info, dict) else (cards_info.get("bullet") if isinstance(cards_info, dict) else None)
    b_objs = _extract_objs(b_src) if b_src is not None else [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in ("p20_bullet", "hero_bullet", "slug"))]
    _link_receivers("LL_P20_XRayInterior", [bk_o, portal["steel_bezel"], *b_objs], [portal["micro_key"], portal["interior_fill"]])
    ext_rims = _extract_objs(gun_info.get("bullet_rim_lights")) if isinstance(gun_info, dict) else [o for o in bpy.data.objects if o.type == "LIGHT" and "bulletrim" in o.name.lower().replace("_", "")]
    _link_receivers("LL_P20_BulletOnly", b_objs, [portal["bullet_rim"], *ext_rims])
    return {"patched_card_mats": patched, "stack_root": stack_root, "lens_root": lens_root, "shock_root": shock_root, "card_sheets": bk_o, "card_backplate": bk_o, "friction_glow": glow_o, "apply_card_cutout": lambda objs: _inject_card_cutout(_extract_objs(objs), lens_root, ap_keys, xw_keys, hole_r=lr + 0.0002), "link_bullet_rim": lambda objs: (_link_receivers("LL_P20_BulletOnly", _extract_objs(objs), [portal["bullet_rim"]]), _link_receivers("LL_P20_XRayInterior", _extract_objs(objs), [portal["micro_key"], portal["interior_fill"]])), **portal}
