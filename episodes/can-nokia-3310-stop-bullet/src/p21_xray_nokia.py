"""p21_xray_nokia.py — Beats 4B–4C (f709..987) Anchored 5-Layer Nokia 3310 X-Ray: 3-Cell NiMH Packs, Emerald PCB+SMDs & Feathered Shock Arcs."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import p21_contract as _C_DEFAULT, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp; [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]; return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True; [(setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i])) for i, v in ((0, fac), (6, a), (7, b))]; return nd.outputs[2]
def _ao_mul(nt: Any, col: Any, dist: float, dark: tuple[float, float, float], p0: float, p1: float) -> Any:
    ao, cr = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, float(dist); cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = float(p0), (*dark, 1.0), float(p1), (1.0, 1.0, 1.0, 1.0); nt.links.new(ao.outputs["AO"], cr.inputs["Fac"]); return _mix_c(nt, 1.0, col, cr.outputs["Color"], blend="MULTIPLY")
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
    if cull_bf: geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None: tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, force_smooth: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh"); [me.materials.append(m) for m in mats]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    if force_smooth: [setattr(p, "use_smooth", True) for p in me.polygons]
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow; (setattr(o.cycles, "use_motion_blur", False) if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur") else None); col.objects.link(o); return o
def _ap_scale(C: Any, fr: float) -> float: return 0.35 + 0.65 * float(C.xray_weight_at(float(fr)))
def _radial_yz(nt: Any, lens_root: Any, ap_keys: list[tuple[int, float]]) -> tuple[Any, Any]:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath")); tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0]), sep.outputs["X"]
def _stack_y_clip(nt: Any, stack_root: Any, y0: float, y1: float, pad: float = 0.0004) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, stack_root), sep.inputs["Vector"]); return _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], y0 + pad, y0 + pad + 0.0010, 0.0, 1.0), _mr(nt, sep.outputs["Y"], y1 - pad - 0.0010, y1 - pad, 1.0, 0.0), True)
def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll_col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name); [ll_col.objects.link(o) for o in objs if o is not None and o.name not in ll_col.objects]; [setattr(lo.light_linking, "receiver_collection", ll_col) for lo in lights if lo is not None and hasattr(lo, "light_linking")]; return ll_col
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _walk(x: Any) -> None:
        if isinstance(x, bpy.types.Object):
            for o in (x, *getattr(x, "children_recursive", ())):
                if id(o) not in seen: seen.add(id(o)); found.append(o)
        elif isinstance(x, dict): [_walk(v) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [_walk(v) for v in x]
    _walk(item); return found
def _discover_nokia_stack_objs(nokia_info: Any, C: Any) -> list[bpy.types.Object]:
    """Find 4-Nokia stack meshes + stationary Beat-5 P21_Phone3_WedgedSlug (masks stray right-edge sliver during X-ray)."""
    bad = ("bullet", "vice", "jaw", "clamp", "glock", "hero_goyal", "bench", "lamp", "wall", "floor", "room", "debris", "shard", "single", "casing", "muzzle", "xray")
    out: list[bpy.types.Object] = []
    if isinstance(nokia_info, dict):
        keys = ("stack", "stack_phones", "stack_nokias", "phones", "nokias", "stack_roots", "nokia_stack", "phone_1", "phone_2", "phone_3", "phone_4", "shells", "bodies")
        out = [o for o in _extract_objs([nokia_info.get(k) for k in keys]) if o.type == "MESH" and not any(b in o.name.lower() for b in bad)]
    if not out:
        ctr = Vector((0.0, 0.5 * (float(C.Y_STACK_FRONT) + float(C.Y_STACK_BACK)), float(C.Z_NOKIA_CENTER)))
        for o in bpy.data.objects:
            if o.type != "MESH" or o.name.startswith("Hero_P21_XRay") or any(b in o.name.lower() for b in bad): continue
            if any(k in o.name.lower() for k in ("nokia", "phone", "3310", "stack", "shell", "case", "keypad", "lcd", "screen", "battery", "pcb")) and o.bound_box:
                if (sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8.0 - ctr).length < 0.18: out.append(o)
    if (ws := bpy.data.objects.get("P21_Phone3_WedgedSlug")) is not None and ws.type == "MESH" and ws not in out: out.append(ws)
    return out
def _upgrade_p1_polycarb_chips(objs: list[bpy.types.Object], stack_root: Any) -> None:
    """Replace flat-paper grey shards on Phone #1/#2 entry face with solid dark-navy beveled polycarbonate casing chips."""
    targets = [o for nm in ("P21_Stack_P1_Damage", "P21_Stack_P2_Damage") if (o := bpy.data.objects.get(nm)) is not None and o.type == "MESH"]
    if not targets: return
    m_nv, nt, out = _new_mat("Mat_P21_PolycarbChipNavy"); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 240.0, 6.0, 0.14, 0.0003
    nt.links.new(_tex_vec(nt, stack_root), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, **{"Base Color": (0.035, 0.052, 0.095, 1.0), "Metallic": 0.0, "Roughness": 0.45, "IOR": 1.49, "Specular IOR Level": 0.44}); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    m_ch, ntc, outc = _new_mat("Mat_P21_PolycarbChipChar"); bsc = ntc.nodes.new("ShaderNodeBsdfPrincipled"); _set_bsdf(bsc, **{"Base Color": (0.015, 0.020, 0.032, 1.0), "Metallic": 0.0, "Roughness": 0.62, "IOR": 1.49}); ntc.links.new(bsc.outputs["BSDF"], outc.inputs["Surface"])
    chips = ((0.0, -0.0102, 0.0, 0.0092, 0.0014, 0.0092, 0.0, 0.0, 0.0, 1), (0.0058, -0.0118, 0.0054, 0.0040, 0.0020, 0.0044, 0.34, -0.26, 0.42, 0), (-0.0054, -0.0116, 0.0062, 0.0038, 0.0019, 0.0040, -0.28, 0.32, -0.36, 0), (0.0064, -0.0122, -0.0048, 0.0042, 0.0021, 0.0038, -0.38, -0.22, 0.54, 0), (-0.0058, -0.0119, -0.0056, 0.0036, 0.0018, 0.0042, 0.30, 0.28, -0.48, 0), (0.0012, -0.0124, 0.0086, 0.0046, 0.0020, 0.0034, 0.46, 0.14, 0.24, 0), (-0.0016, -0.0126, -0.0084, 0.0044, 0.0022, 0.0036, -0.44, -0.18, -0.30, 0), (0.0076, -0.0120, 0.0006, 0.0034, 0.0019, 0.0046, 0.16, -0.42, 0.34, 0), (0.0036, -0.0136, 0.0098, 0.0032, 0.0018, 0.0030, 0.52, -0.38, 0.64, 0), (-0.0032, -0.0134, -0.0096, 0.0030, 0.0017, 0.0032, -0.50, 0.40, -0.58, 0))
    for o in targets:
        bm = bmesh.new()
        for cx, cy, cz, sx, sy, sz, rx, ry, rz, mi in chips:
            vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0)))["verts"])
            for f in list(bm.faces):
                if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, False
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00028, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"{o.name}_PolycarbChips"); me.materials.append(m_nv); me.materials.append(m_ch); bm.to_mesh(me); bm.free(); me.update(); old = o.data; o.data, o.visible_shadow = me, True
        if old is not None and old.users == 0: bpy.data.meshes.remove(old)
        if o not in objs: objs.append(o)
def _inject_nokia_cutout(objs: list[bpy.types.Object], lens_root: Any, ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], hole_r: float) -> int:
    """Cut circular optical window ONLY inside bezel on +X half while keeping real 4-Nokia stack & vice intact outside."""
    patched, cloned = 0, {}
    for o in objs:
        if o.type != "MESH": continue
        is_ws = "wedgedslug" in o.name.lower()
        for slot in o.material_slots:
            base = slot.material
            if base is None or not base.use_nodes or base.node_tree is None or base.name.endswith("_P21XRayCut"): continue
            key = f"{base.name}__WS" if is_ws else base.name
            if key in cloned: slot.material = cloned[key]; continue
            mc = base.copy(); mc.name = f"{base.name}_P21XRayCut"; nt = mc.node_tree
            out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out_n is None or not out_n.inputs["Surface"].is_linked: continue
            orig_sock = out_n.inputs["Surface"].links[0].from_socket; r_yz, x_loc = _radial_yz(nt, lens_root, ap_keys)
            xw_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(xw_v.outputs[0], xw_keys, nt); xw_m = _mr(nt, xw_v.outputs[0], 0.01, 0.06, 0.0, 1.0)
            cut = xw_m if is_ws else _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, r_yz, hole_r - 0.0005, hole_r + 0.0005, 1.0, 0.0), _mr(nt, x_loc, -0.017, -0.013, 0.0, 1.0), True), xw_m, True)
            tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(cut, mx.inputs["Fac"]); nt.links.new(orig_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out_n.inputs["Surface"])
            slot.material = cloned[key] = mc; patched += 1
    return patched
def _build_layer_materials(stack_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], pulse_keys: list[tuple[int, float]], clip_r: float, y0: float, y1: float) -> dict[str, bpy.types.Material]:
    """Build 5 Nokia 3310 cutaway materials: Polycarb, Steel, Emerald PCB+Fine Gold+SMDs, Metallic 3-Cell NiMH & Cu Terminals."""
    def _clip(nt: Any) -> Any:
        r_yz, _ = _radial_yz(nt, lens_root, ap_keys)
        return _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0004, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, y0, y1), True)
    m_pc, nt, out = _new_mat("Mat_P21_XRay_Polycarb")  # 1. Navy Polycarb (0..3mm & 19..22mm)
    bs, ns, bmp, lw = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, lw.inputs["Blend"].default_value = 280.0, 6.0, 0.14, 0.0002, 0.40
    nt.links.new(_tex_vec(nt, stack_root), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_ao_mul(nt, _mix_c(nt, ns.outputs["Fac"], (0.042, 0.088, 0.20, 1.0), (0.088, 0.175, 0.34, 1.0)), 0.010, (0.025, 0.055, 0.13), 0.15, 0.88), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.04, Roughness=0.36, **{"Specular IOR Level": 0.45, "Coat Weight": 0.16, "Coat Roughness": 0.18, "Emission Color": (0.12, 0.34, 0.72, 1.0)})
    nt.links.new(_mr(nt, lw.outputs["Facing"], 0.0, 1.0, 0.18, 0.42), bs.inputs["Emission Strength"]); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_st, nt, out = _new_mat("Mat_P21_XRay_SteelMidframe")  # 2. Brushed Stainless-Steel Mid-Frame (3.0..6.5mm)
    bs, ns, bmp, sep, pu = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeSeparateXYZ", "ShaderNodeValue"))
    _kf_sock(pu.outputs[0], pulse_keys, nt); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 210.0, 7.0, 0.16, 0.00018
    nt.links.new(_tex_vec(nt, stack_root, (8.0, 28.0, 4.0)), ns.inputs["Vector"]); nt.links.new(_tex_vec(nt, stack_root), sep.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_ao_mul(nt, _mix_c(nt, ns.outputs["Fac"], (0.64, 0.70, 0.77, 1.0), (0.86, 0.90, 0.96, 1.0)), 0.010, (0.28, 0.32, 0.38), 0.12, 0.85), bs.inputs["Base Color"])
    stress = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0, 0.012, 1.0, 0.0), pu.outputs[0], True)
    nt.links.new(_mix_c(nt, stress, (0.68, 0.80, 0.96, 1.0), (1.0, 0.36, 0.03, 1.0)), bs.inputs["Emission Color"]); nt.links.new(_mn(nt, "ADD", 0.14, _mn(nt, "MULTIPLY", stress, 0.72)), bs.inputs["Emission Strength"])
    _set_bsdf(bs, Metallic=0.95, Roughness=0.22, Anisotropic=0.52); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_pcb, nt, out = _new_mat("Mat_P21_XRay_GreenPCB")  # 3. Emerald Fiberglass (0.02,0.24,0.08) + Fine Gold Traces
    bs, wv1, wv2, vor, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexVoronoi", "ShaderNodeBump"))
    v_pcb = _tex_vec(nt, stack_root); wv1.wave_type, wv1.bands_direction, wv1.inputs["Scale"].default_value, wv1.inputs["Distortion"].default_value = "BANDS", "Z", 155.0, 0.55
    wv2.wave_type, wv2.bands_direction, wv2.inputs["Scale"].default_value, wv2.inputs["Distortion"].default_value = "BANDS", "Y", 210.0, 0.40; vor.feature, vor.distance, vor.inputs["Scale"].default_value = "F1", "CHEBYCHEV", 240.0
    [nt.links.new(v_pcb, nd.inputs["Vector"]) for nd in (wv1, wv2, vor)]
    trace = _mn(nt, "MAXIMUM", _mn(nt, "MAXIMUM", _mr(nt, wv1.outputs["Fac"], 0.86, 0.92, 0.0, 1.0), _mr(nt, wv2.outputs["Fac"], 0.88, 0.94, 0.0, 1.0), True), _mr(nt, vor.outputs["Distance"], 0.08, 0.15, 1.0, 0.0), True)
    nt.links.new(_ao_mul(nt, _mix_c(nt, trace, (0.02, 0.24, 0.08, 1.0), (0.96, 0.72, 0.16, 1.0)), 0.008, (0.01, 0.10, 0.035), 0.15, 0.88), bs.inputs["Base Color"])
    nt.links.new(_mr(nt, trace, 0.0, 1.0, 0.05, 0.95), bs.inputs["Metallic"]); nt.links.new(_mr(nt, trace, 0.0, 1.0, 0.34, 0.16), bs.inputs["Roughness"])
    nt.links.new(_mix_c(nt, trace, (0.02, 0.28, 0.09, 1.0), (1.0, 0.76, 0.20, 1.0)), bs.inputs["Emission Color"]); nt.links.new(_mr(nt, trace, 0.0, 1.0, 0.18, 0.48), bs.inputs["Emission Strength"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.00018; nt.links.new(trace, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, **{"Coat Weight": 0.22, "Coat Roughness": 0.16}); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_smd, nt, out = _new_mat("Mat_P21_XRay_SMDChip")  # 3b. Matte-Black Epoxy SMD IC Packages
    bs, ns = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 320.0, 5.0
    nt.links.new(_tex_vec(nt, stack_root), ns.inputs["Vector"]); nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.014, 0.016, 0.020, 1.0), (0.030, 0.034, 0.042, 1.0)), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.06, Roughness=0.52, **{"Specular IOR Level": 0.42, "Emission Color": (0.05, 0.06, 0.08, 1.0), "Emission Strength": 0.10}); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_bat, nt, out = _new_mat("Mat_P21_XRay_NiMHBattery")  # 4. Gleaming Silver-Blue Metallic BMC-3 NiMH Wrap + NiMH Band
    bs, ns, wv, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeBump"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 240.0, 6.0; wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Y", 48.0, 0.15
    nt.links.new(_tex_vec(nt, stack_root, (14.0, 26.0, 4.0)), ns.inputs["Vector"]); nt.links.new(_tex_vec(nt, stack_root), wv.inputs["Vector"]); band = _mr(nt, wv.outputs["Fac"], 0.72, 0.84, 0.0, 1.0)
    nt.links.new(_ao_mul(nt, _mix_c(nt, band, _mix_c(nt, ns.outputs["Fac"], (0.34, 0.48, 0.66, 1.0), (0.58, 0.72, 0.86, 1.0)), (0.78, 0.86, 0.94, 1.0)), 0.010, (0.18, 0.26, 0.38), 0.14, 0.86), bs.inputs["Base Color"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.00022; nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.65), _mn(nt, "MULTIPLY", band, 0.35)), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, band, (0.28, 0.46, 0.68, 1.0), (0.68, 0.82, 0.96, 1.0)), bs.inputs["Emission Color"]); nt.links.new(_mr(nt, band, 0.0, 1.0, 0.34, 0.56), bs.inputs["Emission Strength"])
    _set_bsdf(bs, Metallic=0.84, Roughness=0.26, Anisotropic=0.45); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_cu, nt, out = _new_mat("Mat_P21_XRay_BatteryCuTerm")  # 4b. Gleaming Copper NiMH Terminals & Busbars
    bs, ns = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 220.0
    nt.links.new(_tex_vec(nt, stack_root), ns.inputs["Vector"]); nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.86, 0.48, 0.14, 1.0), (0.98, 0.66, 0.24, 1.0)), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.96, Roughness=0.20, Anisotropic=0.50, **{"Emission Color": (0.96, 0.58, 0.18, 1.0), "Emission Strength": 0.32}); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    m_bk, nt, out = _new_mat("Mat_P21_XRay_BackPlate")  # 5. Matte Metallic-Slate Backing Plate (ZERO void, ZERO glare)
    bs, ns = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 5.0
    nt.links.new(_tex_vec(nt, stack_root), ns.inputs["Vector"]); nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.11, 0.16, 0.23, 1.0), (0.17, 0.23, 0.32, 1.0)), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.22, Roughness=0.70, **{"Specular IOR Level": 0.25, "Emission Color": (0.16, 0.24, 0.34, 1.0), "Emission Strength": 0.22}); _wire_fade(nt, bs.outputs["BSDF"], out, fac=_clip(nt), cull_bf=True)
    return {"polycarb": m_pc, "steel": m_st, "pcb": m_pcb, "smd": m_smd, "battery": m_bat, "cu_term": m_cu, "back": m_bk}
def _mat_steel_bezel(name: str, ref_obj: Any) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 210.0, 7.0, 0.58, 0.09, 0.00018
    nt.links.new(_tex_vec(nt, ref_obj, (26.0, 6.0, 26.0)), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.11, 0.13, 0.16, 1.0), (0.24, 0.27, 0.31, 1.0)), bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.95, Roughness=0.20, Anisotropic=0.55); _wire_fade(nt, bs.outputs["BSDF"], out); return m
def _mat_shock_arcs(name: str, stack_root: Any, lens_root: Any, shock_root: Any, ap_keys: list[tuple[int, float]], imp_keys: list[tuple[int, float]], phase_keys: list[tuple[int, float]], clip_r: float, y0: float, y1: float) -> bpy.types.Material:
    """Thin feathered Fresnel molten-amber bow-shock arcs (organic breakup, alpha<=0.46, ZERO cartoon Wi-Fi spokes)."""
    m, nt, out = _new_mat(name); em, lw, ns, dist = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeVectorMath"))
    v_sh = _tex_vec(nt, shock_root); dist.operation, dist.inputs[1].default_value = "DISTANCE", (0.013, 0.0, 0.0); nt.links.new(v_sh, dist.inputs[0])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 260.0, 6.0, 0.65; nt.links.new(v_sh, ns.inputs["Vector"])
    lw.inputs["Blend"].default_value = 0.44; core = _mn(nt, "POWER", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 2.4, True)
    im_v, ph_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"); _kf_sock(im_v.outputs[0], imp_keys, nt); _kf_sock(ph_v.outputs[0], phase_keys, nt)
    wave = _mr(nt, _mn(nt, "SINE", _mn(nt, "SUBTRACT", _mn(nt, "MULTIPLY", dist.outputs["Value"], 420.0), ph_v.outputs[0])), -1.0, 1.0, 0.35, 1.0)
    hot = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, _mr(nt, ns.outputs["Fac"], 0.34, 0.76, 0.0, 1.0), True), wave, True)
    nt.links.new(_mix_c(nt, hot, (1.0, 0.20, 0.002, 1.0), (1.0, 0.46, 0.010, 1.0)), em.inputs["Color"]); nt.links.new(_mn(nt, "MULTIPLY", _mr(nt, hot, 0.0, 1.0, 4.6, 7.2), _mr(nt, im_v.outputs[0], 0.0, 1.0, 0.45, 1.0)), em.inputs["Strength"])
    r_yz, _ = _radial_yz(nt, lens_root, ap_keys); clip = _mn(nt, "MULTIPLY", _mr(nt, r_yz, clip_r - 0.0007, clip_r + 0.0004, 1.0, 0.0), _stack_y_clip(nt, stack_root, y0, y1, pad=0.0006), True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", im_v.outputs[0], clip, True), _mn(nt, "MULTIPLY", hot, 0.46, True), True), cull_bf=True); return m
def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0, smooth: bool = False) -> None:
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): f = bm.faces.new(tuple(vs[i] for i in q)); f.material_index, f.smooth = mi, smooth
def _add_cutaway_slab(bm: Any, y0: float, y1: float, x_hi: float, pierce: bool, style: str, meta: list[tuple[int, int, int]], p_idx: int) -> None:
    hz, x_bk, ny, nz, v0, front, back = 0.0365, -0.0142, 4, 24, len(bm.verts), [], []
    for iz in range(nz + 1):
        vz = SA.lerp(-hz, hz, iz / float(nz)); bore = (1.0 - SA.smoothstep(0.0048, 0.0070, abs(vz))) if pierce else 0.0
        xf = SA.lerp(x_hi + ((0.00032 * math.cos(vz * 165.0)) if style == "steel" else 0.0), -0.0086, bore)
        front.append([bm.verts.new((xf, SA.lerp(y0, y1, iy / float(ny)), vz)) for iy in range(ny + 1)]); back.append([bm.verts.new((x_bk, SA.lerp(y0, y1, iy / float(ny)), vz)) for iy in range(ny + 1)])
    for iz in range(nz):
        for iy in range(ny):
            bm.faces.new((front[iz][iy], front[iz][iy + 1], front[iz + 1][iy + 1], front[iz + 1][iy])).smooth = False; bm.faces.new((back[iz][iy], back[iz + 1][iy], back[iz + 1][iy + 1], back[iz][iy + 1])).smooth = False
        bm.faces.new((back[iz][0], front[iz][0], front[iz + 1][0], back[iz + 1][0])).smooth = False; bm.faces.new((front[iz][ny], back[iz][ny], back[iz + 1][ny], front[iz + 1][ny])).smooth = False
    for iy in range(ny): bm.faces.new((back[0][iy], back[0][iy + 1], front[0][iy + 1], front[0][iy])).smooth = False; bm.faces.new((front[nz][iy], front[nz][iy + 1], back[nz][iy + 1], back[nz][iy])).smooth = False
    meta.append((v0, len(bm.verts), p_idx))
def _add_nimh_3cell_pack(bm: Any, y0: float, y1: float, x_hi: float, pierce: bool, meta: list[tuple[int, int, int]], p_idx: int) -> None:
    """Build 3 solid stacked cylindrical/prismatic BMC-3 NiMH cells (9.5..19.0mm) + gleaming copper terminals (ZERO empty void)."""
    x_bk, ny, nz_c, v0 = -0.0142, 6, 12, len(bm.verts)
    for za, zb in ((-0.0362, -0.0126), (-0.0112, 0.0112), (0.0126, 0.0362)):
        zc, zh, front, back = 0.5 * (za + zb), 0.5 * (zb - za), [], []
        for iz in range(nz_c + 1):
            vz = SA.lerp(za, zb, iz / float(nz_c)); bulge = 0.0022 * math.sqrt(max(0.0, 1.0 - (0.94 * (vz - zc) / max(1e-5, zh)) ** 2))
            xf = SA.lerp(x_hi + bulge, -0.0080, (1.0 - SA.smoothstep(0.0048, 0.0068, abs(vz))) if pierce else 0.0)
            front.append([bm.verts.new((xf, SA.lerp(y0, y1, iy / float(ny)), vz)) for iy in range(ny + 1)]); back.append([bm.verts.new((x_bk, SA.lerp(y0, y1, iy / float(ny)), vz)) for iy in range(ny + 1)])
        for iz in range(nz_c):
            for iy in range(ny):
                f = bm.faces.new((front[iz][iy], front[iz][iy + 1], front[iz + 1][iy + 1], front[iz + 1][iy])); f.material_index, f.smooth = 0, True
                fb = bm.faces.new((back[iz][iy], back[iz + 1][iy], back[iz + 1][iy + 1], back[iz][iy + 1])); fb.material_index, fb.smooth = 0, False
            for q in ((back[iz][0], front[iz][0], front[iz + 1][0], back[iz + 1][0]), (front[iz][ny], back[iz][ny], back[iz + 1][ny], front[iz + 1][ny])): fs = bm.faces.new(q); fs.material_index, fs.smooth = 0, False
        for iy in range(ny):
            for q in ((back[0][iy], back[0][iy + 1], front[0][iy + 1], front[0][iy]), (front[nz_c][iy], front[nz_c][iy + 1], back[nz_c][iy + 1], back[nz_c][iy])): fc = bm.faces.new(q); fc.material_index, fc.smooth = 1, False
    ym = 0.5 * (y0 + y1)
    for zt in (-0.0119, 0.0119, -0.0355, 0.0355): _add_box(bm, -0.006, x_hi + 0.0014, ym - 0.0026, ym + 0.0026, zt - 0.00075, zt + 0.00075, mi=1, smooth=False)
    meta.append((v0, len(bm.verts), p_idx))
def _add_pcb_smds(bm: Any, y0: float, y1: float, x_hi: float, pierce: bool, meta: list[tuple[int, int, int]], p_idx: int) -> None:
    """Mount matte-black epoxy SMD IC chips + fine copper solder pads along each phone's emerald PCB cutaway."""
    v0, ym = len(bm.verts), 0.5 * (y0 + y1)
    for zc, hz in ((-0.0285, 0.0044), (-0.0210, 0.0032), (-0.0138, 0.0038), (0.0138, 0.0038), (0.0210, 0.0032), (0.0285, 0.0044)) + (() if pierce else ((0.0, 0.0052),)):
        _add_box(bm, x_hi - 0.0006, x_hi + 0.0018, y0 + 0.0003, y1 - 0.0003, zc - 0.5 * hz, zc + 0.5 * hz, mi=0, smooth=False)
        for sd in (-1.0, 1.0): _add_box(bm, x_hi - 0.0002, x_hi + 0.0012, ym - 0.0008, ym + 0.0008, zc + sd * (0.5 * hz + 0.0001), zc + sd * (0.5 * hz + 0.0007), mi=1, smooth=False)
    meta.append((v0, len(bm.verts), p_idx))
def _attach_deform_keys(obj: bpy.types.Object, meta: list[tuple[int, int, int]], style: str, bow_y: float, flare_z: float, wins: tuple[tuple[int, int], ...], vis: tuple[int, int], tf: int) -> None:
    obj.shape_key_add(name="Basis", from_mix=False)
    for p_idx in range(3):
        sk, boost = obj.shape_key_add(name=f"Deform_P{p_idx + 1}", from_mix=False), (1.15 if (style == "steel" and p_idx == 1) else 1.0)
        for v0, v1, pi in meta:
            if pi != p_idx: continue
            for idx in range(v0, v1):
                co = obj.data.vertices[idx].co; wz = math.exp(-((co.z / 0.0155) ** 2))
                if wz > 0.015: sk.data[idx].co = co + Vector((0.0, bow_y * boost * wz, (1.0 if co.z >= 0.0 else -1.0) * flare_z * boost * wz * SA.smoothstep(0.0020, 0.0085, abs(co.z))))
        f_a, f_b = wins[p_idx]
        for fr, val in ((vis[0], 0.0), (max(vis[0], f_a - 2), 0.0), (f_a, 0.05), ((f_a + f_b) // 2, 0.62), (f_b, 1.0), (vis[1], 1.0)): sk.value = float(val); sk.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [vis], total_frames=tf)
def _build_nokia_internal_layers(col: Any, stack_root: Any, mats: dict[str, bpy.types.Material], C: Any, vis: tuple[int, int], tf: int) -> dict[str, bpy.types.Object]:
    """Build 5 distinct Nokia 3310 internal layer meshes + 3-cell NiMH battery packs + SMD IC chips across Phones #1–#4."""
    specs = (("front_shell_polycarb", "Hero_P21_XRay_FrontShell", [mats["polycarb"]], 0.0096, "shell", 0.0018, 0.0010, ((712, 732), (782, 806), (894, 920))), ("lcd_steel_midframe", "Hero_P21_XRay_SteelMidframe", [mats["steel"]], 0.0118, "steel", 0.0048, 0.0022, ((716, 746), (798, 846), (906, 960))), ("pcb_circuit_board", "Hero_P21_XRay_GreenPCB", [mats["pcb"]], 0.0106, "pcb", 0.0026, 0.0016, ((728, 758), (816, 858), (924, 972))), ("nimh_battery_pack", "Hero_P21_XRay_NiMHBattery", [mats["battery"], mats["cu_term"]], 0.0114, "battery", 0.0040, 0.0022, ((740, 784), (832, 892), (944, 986))), ("rear_shell_polycarb", "Hero_P21_XRay_RearShell", [mats["polycarb"]], 0.0096, "shell", 0.0020, 0.0011, ((768, 796), (874, 910), (968, 988))))
    layers_mm, out_objs = {nm: (a * 0.001, b * 0.001) for nm, a, b in C.NOKIA_LAYERS_MM}, {}
    for lkey, oname, mlst, x_hi, style, bow_y, flare_z, wins in specs:
        d0, d1 = layers_mm[lkey]; bm, meta = bmesh.new(), []
        for p_idx in range(int(C.N_NOKIAS)):
            yf = float(C.Y_STACK_FRONT) + float(p_idx) * float(C.NOKIA_THICK)
            (_add_nimh_3cell_pack(bm, yf + d0 + 0.00018, yf + d1 - 0.00018, x_hi, p_idx < 3, meta, p_idx) if style == "battery" else _add_cutaway_slab(bm, yf + d0 + 0.00012, yf + d1 - 0.00012, x_hi, p_idx < 3, style, meta, p_idx))
        obj = _finish_mesh(oname, bm, mlst, col, stack_root, shadow=False, force_smooth=False); _attach_deform_keys(obj, meta, style, bow_y, flare_z, wins, vis, tf); out_objs[lkey] = obj
    d0p, d1p = layers_mm["pcb_circuit_board"]; bm_smd, meta_smd = bmesh.new(), []
    for p_idx in range(int(C.N_NOKIAS)): _add_pcb_smds(bm_smd, float(C.Y_STACK_FRONT) + float(p_idx) * float(C.NOKIA_THICK) + d0p + 0.0002, float(C.Y_STACK_FRONT) + float(p_idx) * float(C.NOKIA_THICK) + d1p - 0.0002, 0.0106, p_idx < 3, meta_smd, p_idx)
    smd_o = _finish_mesh("Hero_P21_XRay_PCB_SMDs", bm_smd, [mats["smd"], mats["cu_term"]], col, stack_root, shadow=False, force_smooth=False)
    _attach_deform_keys(smd_o, meta_smd, "pcb", 0.0026, 0.0016, ((728, 758), (816, 858), (924, 972)), vis, tf); out_objs["pcb_smds"] = smd_o
    bm_b = bmesh.new(); _add_box(bm_b, -0.0158, -0.0145, float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK), -0.0365, 0.0365, mi=0, smooth=False)
    bk_o = _finish_mesh("Hero_P21_XRay_BackPlate", bm_b, [mats["back"]], col, stack_root, shadow=False, force_smooth=False); bk_o.visible_glossy = False; SA.keyframe_visibility(bk_o, [vis], total_frames=tf); out_objs["back_plate"] = bk_o; return out_objs
def _sweep_tube(bm: Any, pts: list[Vector], r0: float, r1: float, n_rg: int = 8) -> None:
    rings, n = [], len(pts) - 1
    if n < 1: return
    for i, p in enumerate(pts):
        tan = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized(); bn = tan.cross(Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.92 else Vector((0.0, 1.0, 0.0))).normalized()
        nm, t = bn.cross(tan).normalized(), i / float(max(1, n)); rr = SA.lerp(r0, r1, t) * (0.28 + 0.72 * math.sin(math.pi * t))
        rings.append([bm.verts.new(p + rr * (math.cos(a) * nm + math.sin(a) * bn)) for k in range(n_rg) for a in (math.tau * k / float(n_rg),)])
    for i in range(n):
        for k in range(n_rg): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % n_rg], rings[i][(k + 1) % n_rg])).smooth = True
def _build_shock_arcs(col: Any, shock_root: Any, m_shock: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """3 thin feathered Fresnel compression bow-shock arcs hugging 9mm nose (ZERO rigid cartoon Wi-Fi spokes!)."""
    bm = bmesh.new()
    for idx, (r_arc, y_off, span_deg, rad) in enumerate(((0.0056, 0.0012, 62.0, 0.00038), (0.0086, 0.0036, 56.0, 0.00032), (0.0118, 0.0062, 50.0, 0.00026))):
        _sweep_tube(bm, [Vector((0.0138 + 0.0005 * math.sin(a * 3.0 + idx), y_off + r_arc * (math.cos(a) - 0.68) + 0.0003 * math.cos(5.0 * a), r_arc * math.sin(a))) for k in range(21) for a in (math.radians(SA.lerp(-span_deg, span_deg, k / 20.0)),)], rad, rad, n_rg=8)
    o = _finish_mesh("Hero_P21_XRay_ShockArcs", bm, [m_shock], col, shock_root, shadow=False, force_smooth=True); o.visible_glossy = o.visible_diffuse = False; SA.keyframe_visibility(o, [vis], total_frames=tf); return o
def _build_xray_portal(col: Any, lens_root: Any, stack_root: Any, C: Any, ap_frs: list[int], ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], vis: tuple[int, int], tf: int) -> dict[str, Any]:
    """72-seg machined steel bezel + clean TIR-proof Transparent+Fresnel glass (Blend<=0.06, Rough=0.01, ZERO smear)."""
    cs, lr, x_bez, x_gl, ns_r = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), float(C.XRAY_LENS_RAD), float(C.NOKIA_HALF_X) + 0.002, float(C.NOKIA_HALF_X) + 0.0032, 72
    m_bz, (m_rm, nt_r, out_r) = _mat_steel_bezel("Mat_P21_XRay_SteelBezel", stack_root), _new_mat("Mat_P21_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.94, 0.44, 0.06, 1.0), (1.0, 0.72, 0.24, 1.0)), em_r.inputs["Color"]); nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.36, 0.78), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
    _wire_fade(nt_r, em_r.outputs["Emission"], out_r, _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.45, 1.0))
    def _anim(o: bpy.types.Object) -> bpy.types.Object:
        for fr in ap_frs:
            if vis[0] <= fr <= vis[1]: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((cs * x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (math.tau * i / float(ns_r),)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        return _anim(_finish_mesh(name, bm, [mat], col, lens_root, shadow=False, force_smooth=True))
    bz_o = _torus("Hero_P21_XRay_SteelBezel", m_bz, ((-0.0008, 0.0014), (0.0012, 0.0028), (0.0034, 0.0028), (0.0042, 0.0012), (0.0042, -0.0036), (-0.0008, -0.0036)))
    rm_o = _torus("Hero_P21_XRay_OpticRim", m_rm, ((-0.0012, 0.0004), (-0.0008, 0.0012), (-0.0002, 0.0012), (0.0001, 0.0002), (0.0001, -0.0010), (-0.0012, -0.0010))); rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P21_XRay_OpticalGlass")  # Clean TIR-proof Transparent+Fresnel (Blend<=0.06, Rough=0.01)
    tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.96, 0.98, 1.0, 1.0), 0.01, 0.045
    r_gl = lr - 0.0010; r_yz_g, _ = _radial_yz(nt_g, lens_root, ap_keys); edge_r = _mn(nt_g, "POWER", _mr(nt_g, r_yz_g, r_gl * 0.88, r_gl, 0.0, 1.0), 2.6, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.008, 0.042), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * x_gl + cs * 0.00012, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * x_gl + cs * 0.00012 * (1.0 - u * u), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 1.0)]
    for i in range(ns_r): bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])).smooth = True
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r): bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])).smooth = True
    gl_o = _anim(_finish_mesh("Hero_P21_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False, force_smooth=True)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, pwr, lsz, vis_g in (("L_P21_XRayMicroKey", (cs * 0.14, -0.14, 0.16), (1.0, 0.95, 0.88), 1.35, 0.044, False), ("L_P21_XRaySteelFill", (cs * 0.15, 0.10, 0.14), (0.86, 0.94, 1.0), 0.95, 0.040, False), ("L_P21_XRayBulletRim", (cs * 0.11, 0.14, -0.12), (1.0, 0.78, 0.44), 0.72, 0.032, True)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(110.0)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy, lo.visible_transmission = lens_root, Vector(lloc), False, vis_g, False
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in ap_frs: ld.energy = pwr * float(C.xray_weight_at(float(fr))); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"steel_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_key": lights[0], "steel_fill": lights[1], "bullet_rim": lights[2]}
def build_xray_nokia(col: Any, scene: Any = None, C: Any = None, nokia_info: Any = None, gun_info: Any = None) -> dict[str, Any]:
    """Build Beats 4B–4C (f709..987) anchored 5-layer Nokia 3310 X-ray portal, 3-cell NiMH packs, PCB+SMDs & shock arcs."""
    if isinstance(col, bpy.types.Scene) and scene is not None: scene, col = col, scene
    scene = bpy.context.scene if scene is None else scene; C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    f0, f1 = int(C.BEATS["4B_XRAY_SHELLS_BATT"][0]), int(C.BEATS["4C_XRAY_STEEL_FRAMES"][1])
    f_xs, f_se, f_p2, f_sf, f_xe = (int(C.EV[k]) for k in ("xray_start", "stack_entry", "phone2_entry", "steel_frame_hit", "xray_end"))
    vis = (f0, f1 - 1); stack_root, lens_root, shock_root = (bpy.data.objects.new(n, None) for n in ("Hero_P21_XRayStackRoot", "Hero_P21_XRayLensRoot", "Hero_P21_XRayShockRoot"))
    stack_root.location = Vector((0.0, 0.0, float(C.Z_LINE)))
    for rt in (stack_root, lens_root, shock_root): rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.022, True, True; col.objects.link(rt)
    y_min_l, y_max_l = float(C.Y_STACK_FRONT) + 0.011, float(C.Y_PHONE3_BACK) - 0.008
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1, 2)) + [f_xs, f_se, f_p2, f_sf, f_xe, f1, tf])):
        by = float(C.bullet_pos_at(float(fr))[1])
        lens_root.location = Vector((0.0, max(y_min_l, min(y_max_l, by)), float(C.Z_LINE))); lens_root.keyframe_insert("location", frame=fr)
        shock_root.location = Vector((0.0, max(float(C.Y_STACK_FRONT) + 0.001, min(float(C.Y_PHONE3_BACK) - 0.001, by)), float(C.Z_LINE))); shock_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(shock_root, "BEZIER", handle_type="AUTO_CLAMPED")
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [f_p2, f_sf] + list(range(f_xe - 3, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr)))) for fr in ap_frs]
    pulse_keys = [(fr, (math.exp(-(((float(fr) - float(f_sf)) / 24.0) ** 2)) + 0.65 * math.exp(-(((float(fr) - 932.0) / 22.0) ** 2))) * float(C.xray_weight_at(float(fr)))) for fr in sorted(set([1, f0, 740, f_p2, 818, f_sf, 868, 902, 932, 962, f_xe, f1, tf]))]
    imp_keys = [(1, 0.0), (f0, 0.0), (f_se, 0.72), (736, 0.90), (f_p2, 0.86), (824, 0.96), (f_sf, 1.0), (882, 0.88), (930, 0.96), (972, 0.84), (f_xe, 0.45), (f1, 0.0), (tf, 0.0)]
    phase_keys, lr, r_clip = [(f0, 0.0), (f_p2, 14.0), (f_sf, 28.0), (930, 44.0), (f1, 54.0)], float(C.XRAY_LENS_RAD), float(C.XRAY_LENS_RAD) - 0.0010
    bpy.context.view_layer.update(); stack_objs = _discover_nokia_stack_objs(nokia_info, C); _upgrade_p1_polycarb_chips(stack_objs, stack_root)
    patched = _inject_nokia_cutout(stack_objs, lens_root, ap_keys, xw_keys, hole_r=lr - 0.0005)
    mats = _build_layer_materials(stack_root, lens_root, ap_keys, pulse_keys, r_clip, float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK))
    m_shk = _mat_shock_arcs("Mat_P21_XRay_ShockArcs", stack_root, lens_root, shock_root, ap_keys, imp_keys, phase_keys, r_clip - 0.0002, float(C.Y_STACK_FRONT), float(C.Y_PHONE3_BACK))
    layers, shk_o, portal = _build_nokia_internal_layers(col, stack_root, mats, C, vis, tf), _build_shock_arcs(col, shock_root, m_shk, vis, tf), _build_xray_portal(col, lens_root, stack_root, C, ap_frs, ap_keys, xw_keys, vis, tf)
    b_src = gun_info.get("bullet") if isinstance(gun_info, dict) else (nokia_info.get("bullet") if isinstance(nokia_info, dict) else None)
    b_objs = _extract_objs(b_src) if b_src is not None else [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in ("p21_bullet", "hero_bullet"))]
    _link_receivers("LL_P21_XRayInterior", [*layers.values(), portal["steel_bezel"], *b_objs], [portal["micro_key"]])
    _link_receivers("LL_P21_XRaySteel", [layers["lcd_steel_midframe"], layers["pcb_circuit_board"], layers["pcb_smds"], layers["nimh_battery_pack"], portal["steel_bezel"]], [portal["steel_fill"]])
    ext_rims = _extract_objs(gun_info.get("bullet_rim_lights")) if isinstance(gun_info, dict) else [o for o in bpy.data.objects if o.type == "LIGHT" and "bulletrim" in o.name.lower().replace("_", "")]
    _link_receivers("LL_P21_BulletOnly", b_objs, [portal["bullet_rim"], *ext_rims])
    return {"patched_nokia_mats": patched, "stack_root": stack_root, "lens_root": lens_root, "shock_root": shock_root, "layers": layers, "shock_arcs": shk_o, "apply_nokia_cutout": lambda objs: _inject_nokia_cutout(_extract_objs(objs), lens_root, ap_keys, xw_keys, hole_r=lr - 0.0005), **portal}
