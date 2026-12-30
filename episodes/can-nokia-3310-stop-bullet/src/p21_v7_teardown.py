"""p21_v7_teardown.py — S3-21 V7 Solid CNC Half-Section Nokia 3310 Cutaway & Slow-Mo Ballistic Teardown (f709..988; <= 325L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402

_X_CUT = 0.0020  # Crisp binary local-space CNC half-section clip (+X > +0.002m removed ONLY during f709..988)
_OLD_VFX_HIDE = ("Hero_P21_XRay_ShockArcs", "VFX_P21_Q2_XRayImpactPlasma")
_OLD_XRAY_LIGHTS = ("L_P21_XRayMicroKey", "L_P21_XRaySteelFill", "L_P21_XRayBulletRim")


def _clear_kfs(id_block: Any, f_min: int, f_max: int, paths: tuple[str, ...] | None = None, array_idx: int | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if not (ad and ad.action): return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if (paths is not None and fc.data_path not in paths) or (array_idx is not None and int(fc.array_index) != array_idx): continue
        for kp in reversed(list(fc.keyframe_points)):
            if float(f_min) - 0.1 <= float(kp.co.x) <= float(f_max) + 0.1: fc.keyframe_points.remove(kp)
        fc.update()

def _rekey_vis(obj: Any, wins: list[tuple[int, int]], tf: int) -> None:
    if obj is None: return
    _clear_kfs(obj, 0, max(tf, 1500), paths=("hide_render", "hide_viewport")); SA.keyframe_visibility(obj, wins, total_frames=tf)

def _hide_perm(obj: Any) -> None:
    if obj is not None: obj.animation_data_clear(); obj.hide_render = obj.hide_viewport = True

def _set(nd: Any, kvs: dict[str, Any]) -> Any:
    for k, v in kvs.items():
        if k in nd.inputs: nd.inputs[k].default_value = v
    return nd

def _wire(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None:
    for a, b in pairs: nt.links.new(a, b)

def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.animation_data_clear(); nt.nodes.clear()
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _finish_bm(name: str, bm: Any, mats: list[Any], col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True) -> bpy.types.Object:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); o.parent, o.location, o.visible_shadow = parent, Vector(loc), bool(shadow)
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o


def _unwrap_xray_socket(mat: bpy.types.Material) -> tuple[Any, Any] | None:
    """Recover original opaque surface socket underneath any `_P21XRayCut` or `V6_FullShellXRay` mix shader."""
    if not (mat and mat.use_nodes and mat.node_tree): return None
    nt = mat.node_tree
    out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_n is None or not out_n.inputs["Surface"].is_linked: return None
    sock = out_n.inputs["Surface"].links[0].from_socket
    for _ in range(4):
        nd = sock.node
        if nd.type == "MIX_SHADER" and nd.inputs[1].is_linked and nd.inputs[2].is_linked:
            if nd.inputs[2].links[0].from_node.type == "BSDF_TRANSPARENT" or "_P21XRayCut" in mat.name or nt.nodes.get("V6_FullShellXRay_Weight") is not None:
                sock = nd.inputs[1].links[0].from_socket; continue
        break
    return out_n, sock


def _apply_solid_half_plane_clip(nokia: dict[str, Any], C: Any, f0: int, f1: int, tf: int) -> dict[str, int]:
    """Strip ALL translucent X-ray & circular cutouts; apply crisp binary local +X>+0.002m CNC cut ONLY on f709..988."""
    unwrapped, half_clipped, cloned = 0, 0, {}
    for m in list(bpy.data.materials):
        if m.name == "Mat_P21_V6_FullShellXRay": bpy.data.materials.remove(m, do_unlink=True); continue
        if m.use_nodes and m.node_tree and ("_P21XRayCut" in m.name or m.node_tree.nodes.get("V6_FullShellXRay_Weight") is not None):
            if (res := _unwrap_xray_socket(m)) is not None: m.node_tree.links.new(res[1], res[0].inputs["Surface"]); unwrapped += 1

    f_st0 = int(C.BEATS["3B_FOUR_NOKIA_STACK"][0]); non_td = [(f_st0, f0 - 1), (f1 + 1, tf)]; cut_targets: list[bpy.types.Object] = []
    for i, ph in enumerate(nokia.get("stack_nokias") or (), start=1):
        if (sh := ph.get("shell")) is not None and sh.type == "MESH": cut_targets.append(sh)
        for k in ("steel", "pcb", "battery", "lcd", "lens"): _rekey_vis(ph.get(k), non_td, tf)
        for suf in ("V4_Keypad2K", "V4_BezelEarpiece", "V5_AcrylicLens"): _rekey_vis(bpy.data.objects.get(f"P21_Stack_Nokia_{i}_{suf}"), non_td, tf)
        if (pb := bpy.data.objects.get(f"P21_Stack_Nokia_{i}_TopPowerBtn")) is not None: cut_targets.append(pb)

    for ob in cut_targets:
        for slot in ob.material_slots:
            base = slot.material
            if not (base and base.use_nodes and base.node_tree): continue
            if base.name in cloned: slot.material = cloned[base.name]; continue
            mc = base.copy(); mc.name = f"{base.name}_V7SolidCut"; nt = mc.node_tree
            if (res := _unwrap_xray_socket(mc)) is None: continue
            out_n, orig_sock = res; n = nt.nodes.new
            tc, sep, gt, act, mul, geo, bs_in, mx_in, tr, mx_c = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeNewGeometry", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            act.name, gt.operation, gt.inputs[1].default_value, mul.operation, mul.use_clamp = "V7_HalfCut_Active", "GREATER_THAN", _X_CUT, "MULTIPLY", True
            for fr, vl in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0), (tf, 0.0)):
                act.outputs[0].default_value = float(vl); act.outputs[0].keyframe_insert("default_value", frame=int(fr))
            SA.set_fcurve_interp(nt, "CONSTANT", data_paths=('nodes["V7_HalfCut_Active"].outputs[0].default_value',))
            _set(bs_in, {"Base Color": (0.015, 0.024, 0.052, 1.0), "Metallic": 0.0, "Roughness": 0.50, "Diffuse Roughness": 0.45, "Specular IOR Level": 0.30, "Coat Weight": 0.0})
            _wire(nt, ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], gt.inputs[0]), (gt.outputs["Value"], mul.inputs[0]), (act.outputs[0], mul.inputs[1]), (geo.outputs["Backfacing"], mx_in.inputs["Fac"]), (orig_sock, mx_in.inputs[1]), (bs_in.outputs["BSDF"], mx_in.inputs[2]), (mul.outputs["Value"], mx_c.inputs["Fac"]), (mx_in.outputs["Shader"], mx_c.inputs[1]), (tr.outputs["BSDF"], mx_c.inputs[2]), (mx_c.outputs["Shader"], out_n.inputs["Surface"])))
            slot.material = cloned[base.name] = mc; half_clipped += 1
    return {"unwrapped_old_xray": unwrapped, "solid_halfcut_mats": half_clipped}


def _build_cnc_cut_walls(col: Any, nokia: dict[str, Any], f0: int, f1: int, tf: int) -> list[bpy.types.Object]:
    """Mount solid matte dark-navy beveled CNC cross-section wall edges (`P21_V7_CutWall_1..4`) on all 4 Nokias."""
    m_cw, nt, out = _new_mat("Mat_P21_V7_CutWallNavy"); n = nt.nodes.new
    bs, tc, ns, bev, bmp, ao, mx_c = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBevel", "ShaderNodeBump", "ShaderNodeAmbientOcclusion", "ShaderNodeMix"))
    _set(ns, {"Scale": 340.0, "Detail": 6.0}); _set(bmp, {"Strength": 0.14, "Distance": 0.00018}); bev.samples, bev.inputs["Radius"].default_value = 4, 0.00055
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.012
    mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor, mx_c.inputs[0].default_value, mx_c.inputs[6].default_value = "RGBA", "MULTIPLY", True, 0.55, (0.016, 0.026, 0.062, 1.0)
    _set(bs, {"Base Color": (0.016, 0.026, 0.062, 1.0), "Metallic": 0.0, "Roughness": 0.42, "Diffuse Roughness": 0.44, "IOR": 1.49, "Specular IOR Level": 0.36, "Coat Weight": 0.0, "Emission Strength": 0.0})
    _wire(nt, ((tc.outputs["Object"], ns.inputs["Vector"]), (ao.outputs["AO"], mx_c.inputs[7]), (mx_c.outputs[2], bs.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bev.outputs["Normal"], bmp.inputs["Normal"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))

    m_in, nti, outi = _new_mat("Mat_P21_V7_CavityBacking"); bsi = _set(nti.nodes.new("ShaderNodeBsdfPrincipled"), {"Base Color": (0.012, 0.018, 0.038, 1.0), "Metallic": 0.0, "Roughness": 0.62, "Diffuse Roughness": 0.58})
    nti.links.new(bsi.outputs["BSDF"], outi.inputs["Surface"])

    walls: list[bpy.types.Object] = []
    for idx, ph in enumerate(nokia.get("stack_nokias") or (), start=1):
        bm, xa, xb = bmesh.new(), -0.0020, 0.0024
        def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0) -> None:
            vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))["verts"])
            for f in list(bm.faces):
                if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, False
        if idx <= 3: _box(xa, xb, -0.0110, -0.0080, 0.0078, 0.0556); _box(xa, xb, -0.0110, -0.0080, -0.0556, -0.0078)
        else: _box(xa, xb, -0.0110, -0.0080, -0.0556, 0.0556)
        if idx <= 2: _box(xa, xb, 0.0080, 0.0110, 0.0078, 0.0556); _box(xa, xb, 0.0080, 0.0110, -0.0556, -0.0078)
        else: _box(xa, xb, 0.0080, 0.0110, -0.0556, 0.0556)
        _box(xa, xb, -0.0108, 0.0108, 0.0522, 0.0564); _box(xa, xb, -0.0108, 0.0108, -0.0564, -0.0522)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00042, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
        for f in list(bm.faces): f.material_index, f.smooth = 0, False
        _box(-0.0204, -0.0190, -0.0100, 0.0100, -0.0525, 0.0525, mi=1)  # Solid recessed dark-navy inner chassis backing
        wo = _finish_bm(f"P21_V7_CutWall_{idx}", bm, [m_cw, m_in], col, parent=ph["root"], shadow=True)
        _rekey_vis(wo, [(f0, f1)], tf); walls.append(wo)
    return walls


def _build_opaque_internal_mats(stack_root: Any) -> dict[str, bpy.types.Material]:
    """Rebuild all 5 Nokia internal hardware shaders as 100% solid opaque high-contrast PBR (0 transparent, 0 blue)."""
    def _vec(nt: Any, obj: Any = None, sc: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = obj
        if sc == (1.0, 1.0, 1.0): return tc.outputs["Object"]
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
    def _mr(nt: Any, sock: Any, a: float, b: float, c: float, d: float) -> Any:
        r = _set(nt.nodes.new("ShaderNodeMapRange"), {"From Min": a, "From Max": b, "To Min": c, "To Max": d}); r.clamp, r.interpolation_type = True, "SMOOTHSTEP"
        nt.links.new(sock, r.inputs["Value"]); return r.outputs["Result"]
    def _mc(nt: Any, fac: Any, ca: Any, cb: Any, bl: str = "MIX") -> Any:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", bl, True
        (setattr(mx.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, mx.inputs[0]))
        for i, v in ((6, ca), (7, cb)): (setattr(mx.inputs[i], "default_value", v) if isinstance(v, tuple) else nt.links.new(v, mx.inputs[i]))
        return mx.outputs[2]

    # 1. Brushed Stainless-Steel LCD Mid-Frame (Base ~0.58/0.62/0.68, Metallic 0.96, Rough 0.20, Radial Tangent Aniso 0.55)
    m_st, nt, out = _new_mat("Mat_P21_XRay_SteelMidframe"); n = nt.nodes.new
    bs, ns, bmp, ao, tan = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeAmbientOcclusion", "ShaderNodeTangent"))
    tan.direction_type, tan.axis, ao.samples, ao.inputs["Distance"].default_value = "RADIAL", "Z", 8, 0.012
    _set(ns, {"Scale": 260.0, "Detail": 7.0}); _set(bmp, {"Strength": 0.14, "Distance": 0.00018}); _set(bs, {"Base Color": (0.58, 0.62, 0.68, 1.0), "Metallic": 0.96, "Roughness": 0.20, "Anisotropic": 0.55, "Coat Weight": 0.06, "Emission Strength": 0.0})
    _wire(nt, ((_vec(nt, stack_root, (6.0, 32.0, 4.0)), ns.inputs["Vector"]), (_mc(nt, 0.50, _mc(nt, ns.outputs["Fac"], (0.52, 0.56, 0.62, 1.0), (0.64, 0.68, 0.74, 1.0)), ao.outputs["AO"], "MULTIPLY"), bs.inputs["Base Color"]), (_mr(nt, ns.outputs["Fac"], 0.22, 0.78, 0.17, 0.23), bs.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (tan.outputs["Tangent"], bs.inputs["Tangent"]), (bs.outputs["BSDF"], out.inputs["Surface"])))

    # 2. Deep Emerald-Green FR-4 PCB (0.012, 0.26, 0.065) + Gleaming Gold Copper Traces & Solder-Mask Coat (local space)
    m_pcb, nt, out = _new_mat("Mat_P21_XRay_GreenPCB"); n = nt.nodes.new
    bs, w1, w2, vor, mx1, mx2, bmp, ao = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexVoronoi", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeBump", "ShaderNodeAmbientOcclusion"))
    vp, w1.bands_direction, w2.bands_direction, vor.feature, vor.distance = _vec(nt, None), "Z", "Y", "F1", "CHEBYCHEV"
    mx1.operation = mx2.operation = "MAXIMUM"; mx1.use_clamp = mx2.use_clamp = True; ao.samples, ao.inputs["Distance"].default_value = 8, 0.010
    _set(w1, {"Scale": 210.0, "Distortion": 0.45}); _set(w2, {"Scale": 250.0, "Distortion": 0.35}); _set(vor, {"Scale": 260.0}); _set(bmp, {"Strength": 0.22, "Distance": 0.00016})
    _set(bs, {"Coat Weight": 0.55, "Coat Roughness": 0.08, "Specular IOR Level": 0.50, "Emission Strength": 0.0})
    _wire(nt, ((vp, w1.inputs["Vector"]), (vp, w2.inputs["Vector"]), (vp, vor.inputs["Vector"]), (_mr(nt, w1.outputs["Fac"], 0.86, 0.92, 0.0, 1.0), mx1.inputs[0]), (_mr(nt, w2.outputs["Fac"], 0.88, 0.94, 0.0, 1.0), mx1.inputs[1]), (mx1.outputs["Value"], mx2.inputs[0]), (_mr(nt, vor.outputs["Distance"], 0.07, 0.14, 1.0, 0.0), mx2.inputs[1])))
    trc = mx2.outputs["Value"]
    _wire(nt, ((_mc(nt, 0.42, _mc(nt, trc, (0.012, 0.26, 0.065, 1.0), (0.96, 0.70, 0.16, 1.0)), ao.outputs["AO"], "MULTIPLY"), bs.inputs["Base Color"]), (_mr(nt, trc, 0.35, 0.65, 0.0, 1.0), bs.inputs["Metallic"]), (_mr(nt, trc, 0.0, 1.0, 0.30, 0.15), bs.inputs["Roughness"]), (trc, bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))

    # 3. Matte-Black Epoxy SMD IC Chips + 4. Matte-Graphite 3-Cell NiMH Battery + 5. Warm Brushed Copper Tabs
    m_smd, nt, out = _new_mat("Mat_P21_XRay_SMDChip"); n = nt.nodes.new
    bs, ns, bmp = _set(n("ShaderNodeBsdfPrincipled"), {"Metallic": 0.0, "Roughness": 0.44, "Diffuse Roughness": 0.42, "Specular IOR Level": 0.44, "Emission Strength": 0.0}), _set(n("ShaderNodeTexNoise"), {"Scale": 360.0, "Detail": 5.0}), _set(n("ShaderNodeBump"), {"Strength": 0.08, "Distance": 0.00014})
    _wire(nt, ((_vec(nt, None), ns.inputs["Vector"]), (_mc(nt, ns.outputs["Fac"], (0.014, 0.016, 0.020, 1.0), (0.028, 0.032, 0.038, 1.0)), bs.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))

    m_bat, nt, out = _new_mat("Mat_P21_XRay_NiMHBattery"); n = nt.nodes.new
    bs, ns, wv, bmp, ao = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeBump", "ShaderNodeAmbientOcclusion"))
    wv.bands_direction, ao.samples, ao.inputs["Distance"].default_value = "Z", 8, 0.012
    _set(ns, {"Scale": 220.0, "Detail": 6.0}); _set(wv, {"Scale": 18.0, "Distortion": 0.18}); _set(bmp, {"Strength": 0.16, "Distance": 0.00022})
    _set(bs, {"Base Color": (0.062, 0.068, 0.078, 1.0), "Metallic": 0.32, "Roughness": 0.42, "Diffuse Roughness": 0.48, "Specular IOR Level": 0.38, "Coat Weight": 0.0, "Emission Strength": 0.0})
    _wire(nt, ((_vec(nt, stack_root, (12.0, 22.0, 4.0)), ns.inputs["Vector"]), (_vec(nt, stack_root), wv.inputs["Vector"])))
    band = _mr(nt, wv.outputs["Fac"], 0.76, 0.88, 0.0, 1.0); col_b = _mc(nt, band, _mc(nt, ns.outputs["Fac"], (0.045, 0.050, 0.060, 1.0), (0.072, 0.078, 0.090, 1.0)), (0.095, 0.102, 0.115, 1.0))
    _wire(nt, ((_mc(nt, 0.65, col_b, ao.outputs["AO"], "MULTIPLY"), bs.inputs["Base Color"]), (_mr(nt, ns.outputs["Fac"], 0.22, 0.78, 0.38, 0.46), bs.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))

    m_cu, nt, out = _new_mat("Mat_P21_XRay_BatteryCuTerm"); n = nt.nodes.new
    bs, ns, tan = _set(n("ShaderNodeBsdfPrincipled"), {"Metallic": 1.0, "Roughness": 0.18, "Anisotropic": 0.50, "Emission Strength": 0.0}), _set(n("ShaderNodeTexNoise"), {"Scale": 240.0}), n("ShaderNodeTangent")
    tan.direction_type, tan.axis = "RADIAL", "Z"
    _wire(nt, ((_vec(nt, stack_root), ns.inputs["Vector"]), (_mc(nt, ns.outputs["Fac"], (0.86, 0.44, 0.14, 1.0), (0.98, 0.62, 0.22, 1.0)), bs.inputs["Base Color"]), (tan.outputs["Tangent"], bs.inputs["Tangent"]), (bs.outputs["BSDF"], out.inputs["Surface"])))
    return {"steel": m_st, "pcb": m_pcb, "smd": m_smd, "battery": m_bat, "cu": m_cu}


def _upgrade_opaque_internals_and_steel_peel(col: Any, C: Any, f0: int, f1: int, tf: int) -> dict[str, Any]:
    """Seat internal hardware flush inside +0.002m CNC plane, boost mid-frame deformation & add 6 hinged steel peel strips."""
    stack_root, remapped = bpy.data.objects.get("Hero_P21_XRayStackRoot"), 0
    mats = _build_opaque_internal_mats(stack_root)
    for onm, sz, x_hi_tgt, boost_def in (("Hero_P21_XRay_SteelMidframe", 1.30, 0.0014, True), ("Hero_P21_XRay_GreenPCB", 1.30, 0.0005, False), ("Hero_P21_XRay_PCB_SMDs", 1.30, 0.0018, False), ("Hero_P21_XRay_NiMHBattery", 1.22, 0.0016, False)):
        if (xo := bpy.data.objects.get(onm)) is None or xo.type != "MESH" or not xo.data: continue
        xs = [float(v.co.x) for v in xo.data.vertices]; x0_o, x1_o = min(xs), max(xs); span = max(1e-5, x1_o - x0_o); x0_n = -0.0004 if onm.endswith("SMDs") else -0.0185
        _mx = lambda xv: x0_n + (x_hi_tgt - x0_n) * ((xv - x0_o) / span)
        for v in xo.data.vertices: v.co.x = _mx(float(v.co.x))
        if xo.data.shape_keys:
            ref = xo.data.shape_keys.key_blocks[0]
            for i in range(len(ref.data)): ref.data[i].co.x = _mx(float(ref.data[i].co.x))
            for kb in xo.data.shape_keys.key_blocks[1:]:
                for i in range(len(kb.data)):
                    kb.data[i].co.x = _mx(float(kb.data[i].co.x))
                    if boost_def and (dv := kb.data[i].co - ref.data[i].co).length > 1e-5:
                        kb.data[i].co = ref.data[i].co + Vector((0.0014 * min(1.0, abs(dv.y) / 0.004), dv.y * 1.75, dv.z * 1.45))
        xo.data.update(); xo.scale = Vector((1.0, 1.0, sz)); xo.visible_shadow = True; _rekey_vis(xo, [(f0, f1)], tf); remapped += 1

    peels: list[bpy.types.Object] = []
    for p_idx, (fa, fb) in enumerate(((720, 746), (804, 838), (914, 958))):
        y_st = float(C.Y_STACK_FRONT) + p_idx * float(C.NOKIA_THICK) + 0.0048
        for sgn, tag in ((1.0, "Top"), (-1.0, "Bot")):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, -sgn * 0.0040)) @ Matrix.Diagonal((0.0140, 0.0022, 0.0082, 1.0)))
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00032, segments=2, affect="EDGES", clamp_overlap=True)
            po = _finish_bm(f"P21_V7_SteelPeel_P{p_idx + 1}_{tag}", bm, [mats["steel"]], col, parent=stack_root, loc=(-0.0056, y_st, sgn * 0.0094), shadow=True)
            for fr, ang_d, flare_x in ((f0, 0.0, 0.0), (fa, 0.0, 0.0), ((fa + fb) // 2, 48.0, 0.0028), (fb, 82.0, 0.0048), (f1, 86.0, 0.0052)):
                po.rotation_euler, po.location = Euler((sgn * math.radians(ang_d), math.radians(14.0 * (ang_d / 86.0)), math.radians(8.0 * sgn * (ang_d / 86.0))), "XYZ"), Vector((-0.0056 + flare_x, y_st + 0.0022 * (ang_d / 86.0), sgn * 0.0094))
                po.keyframe_insert("rotation_euler", frame=fr); po.keyframe_insert("location", frame=fr)
            SA.set_fcurve_interp(po, "BEZIER", handle_type="AUTO_CLAMPED"); _rekey_vis(po, [(f0, f1)], tf); peels.append(po)
    return {"remapped_internals": remapped, "steel_peels": len(peels), "mats": mats}


def _build_teardown_debris_and_sparks(col: Any, C: Any, mats: dict[str, Any], f0: int, f1: int, tf: int) -> dict[str, int]:
    """Build 36 solid slow-mo teardown debris shards + 32 incandescent amber-gold steel impact sparks (f712..988)."""
    for nm in _OLD_VFX_HIDE: _hide_perm(bpy.data.objects.get(nm))
    for o in list(bpy.data.objects):
        if o.name.startswith(("P21_V7_Debris_", "P21_V7_SteelSpark_")): bpy.data.objects.remove(o, do_unlink=True)
        elif o.name.startswith(("VFX_P21_SteelSpark_", "VFX_P21_MoltenChip_", "VFX_P21_R4_Frac782_")): _hide_perm(o)
    def _flat_m(nm: str, rgba: tuple[float, ...], rgh: float) -> Any:
        m, nt, out = _new_mat(nm); bs = _set(nt.nodes.new("ShaderNodeBsdfPrincipled"), {"Base Color": rgba, "Metallic": 0.0, "Roughness": rgh})
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m
    m_nv, m_ky = _flat_m("Mat_P21_V7_DebrisNavy", (0.016, 0.028, 0.066, 1.0), 0.42), _flat_m("Mat_P21_V7_DebrisKeyGrey", (0.34, 0.36, 0.40, 1.0), 0.46)

    rng, z_ln, debris_objs, d_idx = random.Random(21707), float(C.Z_LINE), [], 0
    for w_i, cnt, fs, fe, ya, yb in ((0, 12, 714, 818, -0.041, -0.024), (1, 12, 780, 912, -0.020, -0.002), (2, 12, 878, f1, 0.002, 0.018)):
        for j in range(cnt):
            kind, bm = (d_idx % 4), bmesh.new()
            if kind in (2, 3):
                dims, bev, segs, dmat = ((0.0066, 0.0044, 0.0032), 0.0010, 2, [m_ky]) if kind == 2 else ((0.0052, 0.0024, 0.0060), 0.00025, 1, [mats["smd"]])
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dims, 1.0))); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)
            else:
                sx, sy, sz = rng.uniform(0.0034, 0.0074), rng.uniform(0.0016, 0.0034), rng.uniform(0.0038, 0.0082)
                bm.faces.new([bm.verts.new((sx * (0.55 + 0.45 * math.cos(k * 2.1 + j)) * math.cos(math.tau * k / 6.0), -0.5 * sy, sz * (0.55 + 0.45 * math.sin(k * 1.9 + j)) * math.sin(math.tau * k / 6.0))) for k in range(6)])
                bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=sy); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00022, segments=1, affect="EDGES", clamp_overlap=True)
                dmat = [m_nv if kind == 0 else mats["pcb"]]
            ob = _finish_bm(f"P21_V7_Debris_{d_idx:02d}", bm, dmat, col, shadow=True)
            f_on, y0_d = fs + int((j * (30 if w_i == 2 else 22)) / max(1, cnt - 1)), ya + (yb - ya) * (j / float(max(1, cnt - 1)))
            f_off, ang_z = min(f1, max(fe, f_on + 56)), math.radians(rng.uniform(-68.0, 68.0))
            if abs(ang_z) < 0.24: ang_z = math.copysign(0.32, (1 if j % 2 == 0 else -1))
            vx, vy, vz, rx, ry, rz = rng.uniform(0.018, 0.056), rng.uniform(-0.014, 0.024), rng.uniform(0.016, 0.048) * math.sin(ang_z), rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0)
            for fr in sorted({f_on, min(f_off, f_on + 8), (f_on + f_off) // 2, f_off}):
                u = max(0.0, min(1.0, (fr - f_on) / float(max(1, f_off - f_on)))); d_e = 1.0 - (1.0 - u) ** 1.65; sc = SA.smoothstep(float(f_on), float(f_on + 3), float(fr)) * (1.0 - 0.15 * u)
                ob.location, ob.rotation_euler, ob.scale = Vector((0.0042 + vx * d_e, y0_d + vy * d_e, max(1.092, z_ln + vz * d_e - 0.010 * u * u))), Euler((rx * u, ry * u, rz * u), "XYZ"), Vector((sc, sc, sc))
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); _rekey_vis(ob, [(f_on, f_off)], tf); debris_objs.append(ob); d_idx += 1

    sp_mats = []
    for si, (rgb, stg) in enumerate((((1.0, 0.36, 0.012, 1.0), 17.5), ((1.0, 0.42, 0.020, 1.0), 22.0), ((1.0, 0.50, 0.032, 1.0), 27.5))):
        ms, nts, outs = _new_mat(f"Mat_P21_V7_SteelSpark_{si}"); em, tr, lp, mx = (nts.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
        _set(em, {"Color": rgb, "Strength": stg}); _wire(nts, ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], outs.inputs["Surface"])))
        sp_mats.append(ms)

    sparks, s_idx = [], 0
    for cnt, f_pk, y_st in ((11, 740, -0.0392), (11, 820, -0.0172), (10, 910, 0.0048)):
        for j in range(cnt):
            f_s0, f_s1 = max(f0, f_pk - 8 + (j % 5) * 3), min(f1, f_pk + 46 + (j % 4) * 5)
            ln, rd, bm = rng.uniform(0.0055, 0.0145), rng.uniform(0.00028, 0.00052), bmesh.new()
            rgs = [[bm.verts.new((rr * math.cos(a), (u - 0.5) * ln, rr * math.sin(a))) for k in range(6) for a in (math.tau * k / 6.0,)] for iu in range(5) for u in (iu / 4.0,) for rr in (max(0.00004, rd * (0.20 + 0.80 * (u ** 0.65)) * (1.0 - 0.65 * max(0.0, (u - 0.72) / 0.28))),)]
            for iu in range(4):
                for k in range(6): bm.faces.new((rgs[iu][k], rgs[iu + 1][k], rgs[iu + 1][(k + 1) % 6], rgs[iu][(k + 1) % 6])).smooth = True
            so = _finish_bm(f"P21_V7_SteelSpark_{s_idx:02d}", bm, [sp_mats[s_idx % 3]], col, shadow=False); so.visible_diffuse = so.visible_glossy = False
            ang = math.radians(rng.uniform(-74.0, 74.0)); spd_x, spd_y, spd_z = rng.uniform(0.012, 0.044), rng.uniform(-0.028, 0.016), rng.uniform(0.014, 0.048) * math.sin(ang)
            q_rot = Vector((spd_x, spd_y, spd_z)).normalized().to_track_quat("Y", "Z").to_euler("XYZ")
            for fr in sorted({f_s0, min(f_s1, f_s0 + 6), (f_s0 + f_s1) // 2, f_s1}):
                u = max(0.0, min(1.0, (fr - f_s0) / float(max(1, f_s1 - f_s0)))); d_e = 1.0 - (1.0 - u) ** 1.45; sc = SA.smoothstep(float(f_s0), float(f_s0 + 2), float(fr)) * (1.0 - SA.smoothstep(0.68, 1.0, u))
                so.location, so.rotation_euler, so.scale = Vector((0.0025 + spd_x * d_e, y_st + spd_y * d_e, z_ln + spd_z * d_e - 0.008 * u * u)), q_rot, Vector((sc, max(0.25, sc), sc))
                so.keyframe_insert("location", frame=fr); so.keyframe_insert("rotation_euler", frame=fr); so.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); _rekey_vis(so, [(f_s0, f_s1)], tf); sparks.append(so); s_idx += 1
    return {"debris": len(debris_objs), "sparks": len(sparks)}


def _setup_teardown_bullet_cam_and_lights(col: Any, C: Any, gun: dict[str, Any], cam: Any, f0: int, f1: int, tf: int) -> dict[str, Any]:
    """Set 1.70x golden-copper Hero Bullet, crisp f/16 macro optics & warm high-contrast 3-point teardown lighting."""
    if (bul := gun.get("bullet") or bpy.data.objects.get("Hero_P21_Bullet")) is not None:
        _clear_kfs(bul, f0, f1, paths=("scale",)); _clear_kfs(bul, f0, f1, paths=("location",), array_idx=0)
        for fr, sc, bx in ((f0 - 1, 1.38, 0.0), (f0, 1.70, 0.0012), (f1, 1.70, 0.0012), (f1 + 1, 1.0, 0.0)):
            bul.scale = Vector((sc, sc, sc)); bul.keyframe_insert("scale", frame=fr); bul.location.x = bx; bul.keyframe_insert("location", index=0, frame=fr)
        SA.set_fcurve_interp(bul, "CONSTANT", frames=[f0 - 1, f1], data_paths=("scale",))
        if (ad := getattr(bul, "animation_data", None)) and ad.action:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                if fc.data_path == "location" and int(fc.array_index) == 0:
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) in (f0 - 1, f1): kp.interpolation = "CONSTANT"
    if cam is not None and cam.data:
        _clear_kfs(cam.data, f0, f1, paths=("dof.aperture_fstop",))
        for fr in (f0, (f0 + f1) // 2, f1): cam.data.dof.aperture_fstop = 16.0; cam.data.dof.keyframe_insert("aperture_fstop", frame=fr)
        SA.set_fcurve_interp(cam.data, "CONSTANT", frames=[f0 - 1, f1], data_paths=("dof.aperture_fstop",))
    for old_l in (*_OLD_XRAY_LIGHTS, "L_P21_V7_TeardownKey", "L_P21_V7_TeardownSteelRim", "L_P21_V7_TeardownBulletRim"):
        if (lo := bpy.data.objects.get(old_l)) is not None:
            if old_l.startswith("L_P21_V7_"): bpy.data.objects.remove(lo, do_unlink=True)
            else: (lo.data.animation_data_clear(), setattr(lo.data, "energy", 0.0)) if lo.data else None; _hide_perm(lo)
    z_ln, trk, lights = float(C.Z_LINE), (gun.get("bullet_tracker") or bpy.data.objects.get("VFX_P21_BulletTrackRoot")), []
    for lnm, loc, tgt, energy, kelvin, sx, sy, spr, gloss, diff, spec, parent, ll_nm in (
        ("L_P21_V7_TeardownKey", (0.34, -0.22, z_ln + 0.22), (0.0, -0.005, z_ln), 1.8, 3400.0, 0.22, 0.16, 76.0, False, 0.55, 0.65, None, None),
        ("L_P21_V7_TeardownSteelRim", (0.26, 0.20, z_ln + 0.12), (0.0, 0.0, z_ln), 1.6, 4600.0, 0.06, 0.26, 64.0, True, 0.05, 1.60, None, None),
        ("L_P21_V7_TeardownBulletRim", (0.11, -0.06, 0.08), (0.0, 0.0, 0.0), 2.4, 3100.0, 0.055, 0.055, 56.0, True, 0.30, 1.65, trk, "LL_P21_BulletOnly"),
    ):
        ld = bpy.data.lights.new(lnm, type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = ("SQUARE" if abs(sx - sy) < 1e-4 else "RECTANGLE"), sx, sy, 0.0
        [setattr(ld, k, v) for k, v in (("use_temperature", True), ("temperature", kelvin), ("spread", math.radians(spr)), ("diffuse_factor", diff), ("specular_factor", spec)) if hasattr(ld, k)]
        lo = bpy.data.objects.new(lnm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy = parent, Vector(loc), False, bool(gloss)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        [setattr(lo, a, False) for a in ("visible_transmission", "visible_volume_scatter") if hasattr(lo, a)]
        if ll_nm and (ll_c := bpy.data.collections.get(ll_nm)) is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_c
        col.objects.link(lo)
        for fr, en in ((1, 0.0), (f0 - 1, 0.0), (f0, energy), (f1, energy), (f1 + 1, 0.0), (tf, 0.0)): ld.energy = en; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); _rekey_vis(lo, [(f0, f1)], tf); lights.append(lo.name)
    return {"bullet_scale": 1.70, "fstop": 16.0, "lights": lights}

def apply_p21_v7_solid_teardown(scene: Any, col: Any, C: Any, nokia: dict[str, Any], gun: dict[str, Any], cam: Any = None) -> dict[str, Any]:
    """Master S3-21 V7 Solid CNC Half-Section Cutaway & Slow-Mo Mechanical Teardown (100% Opaque, ZERO X-Ray!)."""
    tf, cam, f0, f1 = int(C.TOTAL_FRAMES), (cam or scene.camera), int(C.BEATS["4B_XRAY_SHELLS_BATT"][0]), int(C.BEATS["4C_XRAY_STEEL_FRAMES"][1])
    cut_st, walls = _apply_solid_half_plane_clip(nokia, C, f0, f1, tf), _build_cnc_cut_walls(col, nokia, f0, f1, tf)
    int_st = _upgrade_opaque_internals_and_steel_peel(col, C, f0, f1, tf)
    vfx_st, lit_st = _build_teardown_debris_and_sparks(col, C, int_st["mats"], f0, f1, tf), _setup_teardown_bullet_cam_and_lights(col, C, gun, cam, f0, f1, tf)
    return {**cut_st, "cut_walls": len(walls), "remapped_internals": int_st["remapped_internals"], "steel_peels": int_st["steel_peels"], **vfx_st, **lit_st}
