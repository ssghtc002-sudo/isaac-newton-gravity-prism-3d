"""p13_v4_fixes.py — S3-13 V4.2 Surgical Helpers: Open Bag, Beat 1C Lithium Flare, Fitted Canvas Straps & Smoke (<= 310L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402
import studio_v4_physics as V4PHYS  # noqa: E402


def _se(a: float, p: float) -> tuple[float, float]:
    ca, sa = math.cos(a), math.sin(a); return (math.copysign(abs(ca) ** p, ca), math.copysign(abs(sa) ** p, sa))

def _catmull(ctrl: list[Vector], steps: int = 4) -> list[Vector]:
    n = len(ctrl)
    return [ctrl[0]] + [0.5 * ((2 * ctrl[i]) + (-ctrl[max(0, i - 1)] + ctrl[i + 1]) * t + (2 * ctrl[max(0, i - 1)] - 5 * ctrl[i] + 4 * ctrl[i + 1] - ctrl[min(n - 1, i + 2)]) * t * t + (-ctrl[max(0, i - 1)] + 3 * ctrl[i] - 3 * ctrl[i + 1] + ctrl[min(n - 1, i + 2)]) * t * t * t) for i in range(n - 1) for k in range(1, steps + 1) for t in (k / float(steps),)]

def set_vis_clean(obj: Any, windows: list[tuple[int, int]], total_frames: int) -> None:
    """Clear stale hide_render/hide_viewport keyframes before applying exact visibility windows (Blender 5.3)."""
    if obj is None: return
    ad = getattr(obj, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
    obj.hide_render = obj.hide_viewport = False; SA.keyframe_visibility(obj, windows, total_frames=total_frames)

def eval_mesh_world_pts(obj: Any) -> list[Vector]:
    subs = [(m, m.show_viewport) for m in obj.modifiers if m.type == "SUBSURF" and m.show_viewport]
    for m, _ in subs: m.show_viewport = False
    try:
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); mw = ev.matrix_world.copy()
        pts = [mw @ v.co for v in me.vertices]; ev.to_mesh_clear(); return pts
    finally:
        for m, sv in subs: m.show_viewport = sv

def _ni_pow_and_bypass(nt: Any, pow_v: float, surf: Any, out: Any) -> Any:
    """Wire `max(|dot(N,I)|, 1e-4)^pow_v` and return its socket; if `surf` is given, add Backfacing+Shadow bypass."""
    n = nt.nodes.new
    if surf is not None:
        geo, tr, bf, lp, sh = (n(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
        for a, b in ((geo.outputs["Backfacing"], bf.inputs["Fac"]), (surf, bf.inputs[1]), (tr.outputs["BSDF"], bf.inputs[2]), (lp.outputs["Is Shadow Ray"], sh.inputs["Fac"]), (bf.outputs["Shader"], sh.inputs[1]), (tr.outputs["BSDF"], sh.inputs[2]), (sh.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        return None
    geo, dot, ab, mxe, pw = (n(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath"))
    dot.operation, ab.operation, ab.use_clamp, mxe.operation, mxe.inputs[1].default_value, pw.operation, pw.use_clamp, pw.inputs[1].default_value = "DOT_PRODUCT", "ABSOLUTE", True, "MAXIMUM", 1e-4, "POWER", True, pow_v
    for a, b in ((geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]), (dot.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], mxe.inputs[0]), (mxe.outputs["Value"], pw.inputs[0])): nt.links.new(a, b)
    return pw.outputs["Value"]

def _mr(nt: Any, src: Any, a: float, b: float, c: float = 0.0, d: float = 1.0) -> Any:
    m = nt.nodes.new("ShaderNodeMapRange"); m.interpolation_type, m.clamp = "SMOOTHSTEP", True
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value, m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = a, b, c, d
    nt.links.new(src, m.inputs["Value"]); return m.outputs["Result"]

def _mul(nt: Any, a: Any, b: Any) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = "MULTIPLY", True; nt.links.new(a, m.inputs[0]); nt.links.new(b, m.inputs[1]); return m.outputs["Value"]


def expose_shot1_laptops_and_open_bag(lap_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Lower Shot-1 unzipped backpack lip (+8..10cm exposed aluminum lids) & stagger Laptops 1-2 with crisp 2K edge."""
    if (pack := bpy.data.objects.get("P13_Shot1_PackShell")) is not None and pack.type == "MESH":
        for v in pack.data.vertices:
            if v.co.z > 0.085:
                u = min(1.0, (v.co.z - 0.085) / 0.155)
                dip = 0.026 if v.co.y < -0.02 else (0.044 if v.co.y > 0.02 else 0.0)
                v.co.z = 0.085 + (0.064 - dip) * u
        pack.data.update()
    if (zips := bpy.data.objects.get("P13_Shot1_ZipperPulls")) is not None and zips.type == "MESH":
        for v in zips.data.vertices:
            if v.co.z > 0.145: v.co.z -= 0.090
        zips.data.update()
    if (eh := bpy.data.objects.get("P13_Shot1_PackEntryHole")) is not None:
        eh.animation_data_clear(); eh.hide_render = eh.hide_viewport = True

    laps = list(lap_info.get("shot1_laptops") or ())
    if len(laps) >= 2:
        l1, l2, z_c = laps[0], laps[1], float(C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z)
        l1.location = Vector((0.0, float(C.Y_LAP1_SHOT1), z_c))
        l2.location = Vector((0.0, float(C.Y_LAP2_SHOT1), z_c))
        if (t1 := bpy.data.objects.get("P13_Lap1_Tear")) is not None: t1.location.x = 0.0
    return {"bag_lip_world_z": round(float(C.Z_DESK) + 0.137, 3), "staggered": len(laps) >= 2}


def _make_agx_flare_mat(name: str, root: Any, pow_ni: float, s0: float, s1: float, max_a: float, n_sc: float, f0: int, f1: int) -> bpy.types.Material:
    """AgX molten amber-gold feathered fire shader: abs(dot(N,I))^pow * domain-warped noise + IsShadowRay bypass."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, mp, nw, sc, add, nm, wn, cr, em, tr, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeValue", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object, sc.operation, add.operation, sc.inputs["Scale"].default_value = root, "SCALE", "ADD", 0.022
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 18.0, 3.5
    nm.inputs["Scale"].default_value, nm.inputs["Detail"].default_value, nm.inputs["Roughness"].default_value = n_sc, 5.5, 0.60
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.46, (1.0, 0.22, 0.004, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.78, (1.0, 0.56, 0.018, 1.0)
    for fr, zv in ((f0, 0.0), (f1, -0.65)): mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    for fr, wv in ((f0 - 1, 0.0), (f0 + 3, 0.85), (f0 + 14, 1.0), (f1 - 6, 0.65), (f1 + 1, 0.0)):
        wn.outputs[0].default_value = wv * max_a; wn.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], nw.inputs["Vector"]), (nw.outputs["Color"], sc.inputs[0]), (mp.outputs["Vector"], add.inputs[0]), (sc.outputs["Vector"], add.inputs[1]), (add.outputs["Vector"], nm.inputs["Vector"]), (nm.outputs["Fac"], cr.inputs["Fac"]), (cr.outputs["Color"], em.inputs["Color"])):
        nt.links.new(a, b)
    alf = _mul(nt, _mul(nt, _ni_pow_and_bypass(nt, pow_ni, None, out), _mr(nt, nm.outputs["Fac"], 0.46, 0.78)), wn.outputs[0])
    nt.links.new(_mr(nt, nm.outputs["Fac"], 0.46, 0.78, s0, s1), em.inputs["Strength"])
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _ni_pow_and_bypass(nt, pow_ni, mx.outputs["Shader"], out); return mat


def _make_plume_mesh(name: str, oz: float, rx: float, ry: float, rz: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=26, v_segments=18, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uy, ux), max(0.0, 0.5 * (uz + 1.0))
        tr = 1.0 + turb * (0.44 * math.sin(3.0 * ang + 3.0 * uz + ph) + 0.28 * math.cos(5.0 * ang - 4.0 * uz + ph))
        env = 0.38 + 0.66 * math.sin(math.pi * (u01 ** 0.65)) - 0.26 * (u01 ** 1.7)
        v.co = Vector((rx * ux * env * tr, ry * uy * env * tr, oz + rz * uz))
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, False
    for a in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(o, a): setattr(o, a, False)
    col.objects.link(o); return o


def build_beat1c_lithium_flare_and_smoke(col: Any, lap_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Slice Li-Po pouch AT f372 impact + soft wispy grey lithium vapor & compact clamped molten ember (zero premature wash/cone)."""
    tf, f_sl, f_rw0 = int(C.TOTAL_FRAMES), int(C.EV["battery_slice"]), int(C.EV["rewind_start"])
    if (sl := lap_info.get("lipo_slice") or bpy.data.objects.get("P13_LiPo_SliceTear")) is not None:
        sl.animation_data_clear()
        for fr, sc in ((1, 0.001), (f_sl - 3, 0.001), (f_sl, 0.90), (f_sl + 6, 1.0), (f_rw0, 1.0), (f_rw0 + 18, 0.001)):
            sl.scale = (sc, sc, sc); sl.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(sl, "BEZIER", handle_type="AUTO_CLAMPED")
        set_vis_clean(sl, [(f_sl - 2, int(C.BEATS["2B_REWIND_TRACK"][1]))], tf)
    if (em_o := bpy.data.objects.get("P13_LiPo_EmberGlow")) is not None: set_vis_clean(em_o, [(f_sl, f_rw0 + 22)], tf)
    if (em_fac := (lap_info.get("materials") or {}).get("ember_fac")) is not None:
        em_m = (lap_info.get("materials") or {}).get("ember")
        if em_m and em_m.node_tree: em_m.node_tree.animation_data_clear()
        for fr, val in ((1, 0.0), (f_sl - 2, 0.0), (f_sl + 4, 0.85), (int(C.EV["fire_jet"]) + 16, 0.90), (f_rw0, 0.45), (f_rw0 + 20, 0.0)):
            em_fac.default_value = val; em_fac.keyframe_insert("default_value", frame=fr)
        if em_m and em_m.node_tree: SA.set_fcurve_interp(em_m.node_tree, "BEZIER", handle_type="AUTO_CLAMPED")
    orig = Vector((0.0, float(C.Y_BATT2_SHOT1) + 0.009, float(C.Z_LINE)))
    f_root = bpy.data.objects.new("V4_P13_LiPoMacro_FlareRoot", None); f_root.location = orig
    f_root.rotation_euler = Vector((0.06, 0.48, 0.88)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    f_root.hide_render = f_root.hide_viewport = True; col.objects.link(f_root)
    f0, f1 = f_sl - 1, 468
    mc = _make_agx_flare_mat("Mat_P13_V4_LiPoFlareCore", f_root, 3.0, 4.2, 6.8, 0.78, 28.0, f0, f1)
    shells = [_make_plume_mesh("V4_P13_LiPoMacro_Core", 0.020, 0.012, 0.011, 0.026, 0.28, 0.5, mc, col, f_root)]
    for i, sh in enumerate(shells):
        for fr in sorted({f0, f_sl + 2, f_sl + 12, 410, 440, f1}):
            u = SA.smoothstep(float(f0), float(f_sl + 6), float(fr)) * (1.0 - SA.smoothstep(454.0, float(f1), float(fr)))
            s = max(0.05, u * (0.96 + 0.10 * math.sin(fr * 0.45 + i * 1.4))); sh.scale = Vector((s, s, s)); sh.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(f0, f1)], total_frames=tf)
    v_smk = V4PHYS.spawn_volumetric_smoke_plume("V4_P13_LithiumSmoke", (orig.x + 0.004, orig.y + 0.012, orig.z + 0.022), (0.04, 0.22, 0.97), f0, 420, 472, scale_end=0.17, color=(0.76, 0.79, 0.84), density=2.0, emission_hot=0.0, col=col)
    ld = bpy.data.lights.new("L_P13_V4_LiPoMacroFlare", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.36, 0.03), 0.065, 0.0
    for k, v in (("diffuse_factor", 0.35), ("specular_factor", 0.25)):
        if hasattr(ld, k): setattr(ld, k, v)
    lo = bpy.data.objects.new("L_P13_V4_LiPoMacroFlare", ld); lo.location, lo.visible_glossy = orig + Vector((0.02, 0.055, 0.020)), False; col.objects.link(lo)
    for fr, en in ((1, 0.0), (f0 - 1, 0.0), (f_sl + 2, 1.6), (420, 1.4), (f1, 0.8), (f1 + 1, 0.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf)
    return {"flare_shells": len(shells), "vol_plumes": [v_smk.name], "light": lo.name}


def _make_canvas_and_ribbon_mats(ref_obj: Any, tf: int) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    _ = tf
    m_cv = bpy.data.materials.get("Mat_P13_V4_CanvasStrap") or bpy.data.materials.new("Mat_P13_V4_CanvasStrap")
    m_cv.use_nodes = True; nt = m_cv.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, w1, w2, mx, ao, aom, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeBump"))
    tc.object, w1.bands_direction, w2.bands_direction, w1.inputs["Scale"].default_value, w2.inputs["Scale"].default_value = ref_obj, "X", "Z", 210.0, 195.0
    mx.data_type, mx.inputs[0].default_value, ao.samples, ao.inputs["Distance"].default_value = "FLOAT", 0.50, 8, 0.08
    aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value, aom.inputs[6].default_value = "RGBA", "MULTIPLY", True, 0.52, (0.185, 0.135, 0.068, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.86, 0.0
    for k, v in (("Sheen Weight", 0.22), ("Sheen Roughness", 0.72), ("Sheen Tint", (0.28, 0.21, 0.12, 1.0)), ("Specular IOR Level", 0.12)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.40, 0.0014
    for a, b in ((tc.outputs["Object"], w1.inputs["Vector"]), (tc.outputs["Object"], w2.inputs["Vector"]), (w1.outputs["Fac"], mx.inputs[2]), (w2.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (ao.outputs["Color"], aom.inputs[7]), (aom.outputs[2], bsdf.inputs["Base Color"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    m_bk = bpy.data.materials.get("Mat_P13_V4_StrapBuckle") or bpy.data.materials.new("Mat_P13_V4_StrapBuckle")
    m_bk.use_nodes = True; ntb = m_bk.node_tree; ntb.nodes.clear()
    ob, bb = ntb.nodes.new("ShaderNodeOutputMaterial"), ntb.nodes.new("ShaderNodeBsdfPrincipled")
    bb.inputs["Base Color"].default_value, bb.inputs["Metallic"].default_value, bb.inputs["Roughness"].default_value = (0.34, 0.37, 0.42, 1.0), 1.0, 0.26
    ntb.links.new(bb.outputs["BSDF"], ob.inputs["Surface"])
    return m_cv, m_bk, m_cv

def _shirt_bvh(shirt: Any) -> tuple[Any, list[Vector]]:
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    subs = [(m, m.show_viewport) for m in shirt.modifiers if m.type in ("SUBSURF", "SOLIDIFY") and m.show_viewport]
    for m, _ in subs: m.show_viewport = False
    if subs: bpy.context.view_layer.update()
    try:
        ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); mw_s = ev.matrix_world.copy()
        bm_s = bmesh.new(); bm_s.from_mesh(me); bmesh.ops.transform(bm_s, matrix=mw_s, verts=bm_s.verts); bm_s.normal_update()
        bvh = BVHTree.FromBMesh(bm_s); pts_w = [v.co.copy() for v in bm_s.verts]; bm_s.free(); ev.to_mesh_clear()
        return bvh, pts_w
    finally:
        for m, sv in subs: m.show_viewport = sv

def _sample_strap_rings(shirt: Any, hoist_inv: Matrix, rig_mw: Matrix, sgn: float, cached: tuple[Any, list[Vector]] | None = None) -> tuple[list[Vector], Vector]:
    """Conform continuous 10-pt coyote-tan strap centered on hunched/leaning upper-torso x_c over shoulder -> chest -> under armpit -> pack."""
    bvh, pts_w = cached if cached is not None else _shirt_bvh(shirt)
    rig_inv, h_mw = rig_mw.inverted(), hoist_inv.inverted()
    pts_r = [rig_inv @ p for p in pts_w if abs((rig_inv @ p).x) <= 0.25]
    ut = [p for p in pts_r if p.z > 1.26 and abs(p.x) < 0.16]
    x_c = (sum(p.x for p in ut) / len(ut)) if ut else 0.0
    _sh_z = lambda x0, yl, yh, fb: (max(zs) + 0.011) if (zs := [p.z for p in pts_r if abs(p.x - x0) < 0.022 and yl <= p.y <= yh]) else fb
    _ch_y = lambda x0, z0, fb: (min(ys) - 0.011) if (ys := [p.y for p in pts_r if abs(p.x - x0) < 0.028 and abs(p.z - z0) < 0.034]) else fb
    _sd_x = lambda z0, y0, fb: x_c + sgn * (max(xs) + 0.012) if (xs := [(p.x - x_c) * sgn for p in pts_r if abs(p.z - z0) < 0.044 and abs(p.y - y0) < 0.055 and (p.x - x_c) * sgn < 0.20]) else fb
    hs = [p for p in pts_r if abs(p.x - (x_c + sgn * 0.114)) < 0.024 and p.z > 1.24]
    y_mid = (sum(p.y for p in hs) / len(hs)) if hs else -0.02
    z_top = _sh_z(x_c + sgn * 0.114, y_mid - 0.05, y_mid + 0.05, 1.45); z_bk = _sh_z(x_c + sgn * 0.106, y_mid + 0.01, y_mid + 0.10, z_top - 0.020)
    z_hi, z_mid, z_lo, z_un = z_top - 0.095, z_top - 0.195, z_top - 0.290, z_top - 0.315
    x_side = _sd_x(z_un, y_mid + 0.015, x_c + sgn * 0.184)
    ctrl_w = [
        h_mw @ Vector((sgn * 0.088, -0.012, 0.142)),
        rig_mw @ Vector((x_c + sgn * 0.106, y_mid + 0.052, max(z_bk + 0.009, z_top - 0.008))),
        rig_mw @ Vector((x_c + sgn * 0.114, y_mid - 0.004, z_top + 0.011)),
        rig_mw @ Vector((x_c + sgn * 0.116, _ch_y(x_c + sgn * 0.116, z_hi, y_mid - 0.102), z_hi)),
        rig_mw @ Vector((x_c + sgn * 0.118, _ch_y(x_c + sgn * 0.118, z_mid, y_mid - 0.110), z_mid)),
        rig_mw @ Vector((x_c + sgn * 0.134, _ch_y(x_c + sgn * 0.134, z_lo, y_mid - 0.094), z_lo)),
        rig_mw @ Vector((x_side, y_mid - 0.032, z_un)), rig_mw @ Vector((x_side + sgn * 0.004, y_mid + 0.028, z_un - 0.006)),
        rig_mw @ Vector((x_c + sgn * 0.164, y_mid + 0.072, z_un - 0.010)), h_mw @ Vector((sgn * 0.164, 0.006, -0.122)),
    ]
    pts_w_cl, ctr_w = _catmull(ctrl_w, steps=4), rig_mw @ Vector((x_c + sgn * 0.045, y_mid + 0.02, z_mid))
    for _pass in range(3):
        for idx in range(1, len(pts_w_cl) - 1):
            p_w = pts_w_cl[idx]; loc, nrm, _, _ = bvh.find_nearest(p_w)
            if loc is not None and nrm is not None and nrm.length > 1e-5:
                out_d = nrm if nrm.dot(p_w - ctr_w) >= 0.0 else (p_w - ctr_w).normalized()
                if (p_w - loc).dot(out_d) < 0.0105: pts_w_cl[idx] = loc + out_d * 0.0115
        if _pass < 2:
            pts_w_cl = [pts_w_cl[0]] + [0.18 * pts_w_cl[i - 1] + 0.64 * pts_w_cl[i] + 0.18 * pts_w_cl[i + 1] for i in range(1, len(pts_w_cl) - 1)] + [pts_w_cl[-1]]
    pts_l, ctr_l, verts = [hoist_inv @ p for p in pts_w_cl], hoist_inv @ ctr_w, []
    for idx, pt in enumerate(pts_l):
        u = idx / float(len(pts_l) - 1); tan = (pts_l[min(len(pts_l) - 1, idx + 1)] - pts_l[max(0, idx - 1)]).normalized()
        rad = pt - ctr_l; nrm = rad - tan * rad.dot(tan); nrm = nrm.normalized() if nrm.length > 1e-4 else Vector((0.0, -1.0, 0.0))
        lat = tan.cross(nrm); lat = lat.normalized() if lat.length > 1e-4 else Vector((1.0, 0.0, 0.0)); nrm = lat.cross(tan).normalized()
        w_h, t_h = (0.023 if u < 0.72 else SA.lerp(0.023, 0.015, (u - 0.72) / 0.28)), (0.0052 if u < 0.72 else SA.lerp(0.0052, 0.0036, (u - 0.72) / 0.28))
        for k in range(16):
            sx, sy = _se(2.0 * math.pi * k / 16.0, 0.45); verts.append(pt + lat * (w_h * sx) + nrm * (t_h * sy))
    return verts, pts_w_cl[min(len(pts_w_cl) - 1, 16)]


def build_fitted_straps_zipper_and_smoke(scene: Any, col: Any, rig: Any, shirt: Any, hoist_root: Any, lap_info: dict[str, Any], C: Any, pose_frames: tuple[tuple[int, float], ...]) -> dict[str, Any]:
    """Fit bulky coyote-tan backpack, continuous full-loop BVH straps, open zipper & backlit volumetric smoke."""
    tf = int(C.TOTAL_FRAMES)
    for old_nm in ("P13_ShoulderStrap_L", "P13_ShoulderStrap_R"):
        if (oo := bpy.data.objects.get(old_nm)) is not None: oo.animation_data_clear(); oo.hide_render = oo.hide_viewport = True
    keep_v = {rig, shirt, hoist_root}
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep_v and o.type in ("MESH", "CURVES") and not o.hide_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    try:
        hoist_root.animation_data_clear()
        for fr, sp_deg in pose_frames:
            scene.frame_set(fr); bpy.context.view_layer.update(); pts_w = eval_mesh_world_pts(shirt)
            rig_mw, rig_inv = rig.matrix_world.copy(), rig.matrix_world.inverted()
            sp2, sp1 = rig_inv @ (rig_mw @ rig.pose.bones["spine02"].head), rig_inv @ (rig_mw @ rig.pose.bones["spine01"].head)
            bk_pts = [rig_inv @ p for p in pts_w if abs((rig_inv @ p).x) < 0.085 and (sp2.z - 0.04) <= (rig_inv @ p).z <= (sp1.z + 0.08)]
            y_bk, pitch = (max(p.y for p in bk_pts) if bk_pts else (sp2.y + 0.08)), math.radians(sp_deg * 0.86)
            hoist_root.location = rig_mw @ Vector((-0.004, y_bk + 0.056 + 0.092 * math.sin(pitch), 0.5 * (sp2.z + sp1.z) + 0.046))
            hoist_root.rotation_euler = Euler((pitch, math.radians(-1.0 if sp_deg > 10 else 0.0), float(rig.rotation_euler.z) + math.radians(1.2 if sp_deg > 10 else 0.0)), "XYZ")
            hoist_root.keyframe_insert("location", frame=fr); hoist_root.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(hoist_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(hoist_root, "CONSTANT", frames=(1236,))
        s_frs, by_side, grip_targets = (1260, 1288, 1326, 1350, 1380, tf), {"L": [], "R": []}, {"L": {}, "R": {}}
        for fr in s_frs:
            scene.frame_set(fr); bpy.context.view_layer.update(); bvh_c = _shirt_bvh(shirt)
            h_inv, r_mw = hoist_root.matrix_world.inverted(), rig.matrix_world.copy()
            for side, sgn in (("L", 1.0), ("R", -1.0)):
                vs, g_w = _sample_strap_rings(shirt, h_inv, r_mw, sgn, cached=bvh_c)
                by_side[side].append(vs); grip_targets[side][fr] = g_w
    finally:
        for o, hv in saved_hv: o.hide_viewport = hv
    for o in [hoist_root, *hoist_root.children_recursive]:
        if o.name not in ("P13_ShoulderStrap_L", "P13_ShoulderStrap_R"): set_vis_clean(o, [(1237, tf)], tf)
    m_cv, m_bk, _ = _make_canvas_and_ribbon_mats(hoist_root, tf); strap_objs = []
    for side in ("L", "R"):
        p_vs = by_side[side]; n_r, bm = len(p_vs[0]) // 16, bmesh.new()
        rings = [[bm.verts.new(p_vs[0][ri * 16 + k]) for k in range(16)] for ri in range(n_r)]
        for i in range(n_r - 1):
            for k in range(16):
                kn = (k + 1) % 16; f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = (1 if i == int(n_r * 0.52) else 0), True
        for er, fl in ((rings[0], True), (rings[-1], False)): bm.faces.new(list(reversed(er)) if fl else er).smooth = True
        me = bpy.data.meshes.new(f"Mesh_V4_P13_CanvasStrap_{side}"); me.materials.append(m_cv); me.materials.append(m_bk)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
        st = bpy.data.objects.new(f"V4_P13_CanvasStrap_{side}", me); st.parent = hoist_root; col.objects.link(st)
        st.shape_key_add(name="Basis", from_mix=False)
        sks = [st.shape_key_add(name=f"Fit_{fr}", from_mix=False) for fr in s_frs[1:]]
        for si, sk in enumerate(sks):
            for idx in range(len(p_vs[0])): sk.data[idx].co = p_vs[si + 1][idx]
        for fr_k, ws in ((1237, (0, 0, 0, 0, 0)), (1260, (0, 0, 0, 0, 0)), (1288, (1, 0, 0, 0, 0)), (1326, (0, 1, 0, 0, 0)), (1350, (0, 0, 1, 0, 0)), (1380, (0, 0, 0, 1, 0)), (tf, (0, 0, 0, 0, 1))):
            for sk, wv in zip(sks, ws): sk.value = float(wv); sk.keyframe_insert("value", frame=fr_k)
        SA.set_fcurve_interp(st.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(st, [(1237, tf)], total_frames=tf); strap_objs.append(st)
    bp, mats, bm_z = (lap_info.get("hoist_backpack") or bpy.data.objects.get("P13_Hoist_Backpack")), (lap_info.get("materials") or {}), bmesh.new()
    for sx, sy, sz, cx, cy, cz, mi in ((0.096, 0.020, 0.015, 0.068, 0.024, 0.398, 0), (0.102, 0.004, 0.007, 0.068, 0.014, 0.404, 1), (0.102, 0.004, 0.007, 0.068, 0.034, 0.404, 1), (0.012, 0.010, 0.024, 0.118, 0.024, 0.392, 1), (0.012, 0.010, 0.024, 0.018, 0.024, 0.408, 1)):
        prev_fs = set(bm_z.faces); ret = bmesh.ops.create_cube(bm_z, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        bmesh.ops.bevel(bm_z, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.001, segments=2, affect="EDGES", clamp_overlap=True)
        for f in bm_z.faces:
            if f not in prev_fs: f.material_index, f.smooth = mi, True
    me_z = bpy.data.meshes.new("Mesh_V4_P13_OpenZipperSlot"); me_z.materials.append(mats.get("void_pit") or m_cv); me_z.materials.append(mats.get("zipper") or m_bk)
    bmesh.ops.recalc_face_normals(bm_z, faces=list(bm_z.faces)); bm_z.to_mesh(me_z); bm_z.free()
    zip_o = bpy.data.objects.new("V4_P13_OpenZipperSlot", me_z); zip_o.parent = bp or hoist_root; col.objects.link(zip_o); SA.keyframe_visibility(zip_o, [(1237, tf)], total_frames=tf)
    scene.frame_set(1350); bpy.context.view_layer.update(); zip_w = (bp or hoist_root).matrix_world @ Vector((0.068, 0.024, 0.408))
    sm_a = V4PHYS.spawn_volumetric_smoke_plume("V4_P13_PackSmoke_CurlA", (zip_w.x, zip_w.y, zip_w.z), (0.14, -0.02, 0.99), 1258, 1335, 1435, scale_end=0.28, color=(0.84, 0.88, 0.94), density=4.8, emission_hot=0.0, col=col)
    sm_b = V4PHYS.spawn_volumetric_smoke_plume("V4_P13_PackSmoke_CurlB", (zip_w.x + 0.025, zip_w.y, zip_w.z + 0.06), (0.18, -0.02, 0.98), 1300, 1375, tf + 25, scale_end=0.32, color=(0.82, 0.86, 0.92), density=5.0, emission_hot=0.0, col=col)
    sm_c = V4PHYS.spawn_volumetric_smoke_plume("V4_P13_PackSmoke_CurlC", (zip_w.x + 0.040, zip_w.y + 0.01, zip_w.z + 0.13), (0.12, -0.04, 0.99), 1335, 1410, tf + 35, scale_end=0.34, color=(0.80, 0.84, 0.90), density=4.4, emission_hot=0.0, col=col)
    return {"straps": [s.name for s in strap_objs], "zipper": zip_o.name, "ribbon": None, "zip_world": (float(zip_w.x), float(zip_w.y), float(zip_w.z)), "grip_targets": grip_targets, "plumes": [sm_a.name, sm_b.name, sm_c.name]}


def hide_desk_for_beat6b(C: Any) -> int:
    """Recursively hide workbench, ALL desk props (incl. sticky-note/book children) in Beat 6B, and lock Lap3 shatter to f1096..1236!"""
    tf, hidden = int(C.TOTAL_FRAMES), 0
    toks = ("WorkbenchTop", "BenchApron", "BenchLeg", "BenchFoot", "BenchCrossbar", "BenchModesty", "BenchPlinth", "BenchSide", "DeskLamp", "Notepads", "BooksLeft", "DeskBiasBar", "MachinedBenchCradle", "CeramicMug", "Calipers", "office_notepads", "book_encyclopedia")
    for ob in list(bpy.data.objects):
        if any(t in ob.name for t in toks):
            for ch in [ob, *ob.children_recursive]:
                set_vis_clean(ch, [(1, 1236)], tf); hidden += 1
        elif ob.name in ("V4_P13_Lap1_FracPlate", "V4_P13_Lap2_FracPlate", "V4_P13_Lap3_FracPlate"):
            ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
        elif ob.name.startswith(("V4_P13_Lap3KeyChip", "V4_P13_Lap3_FracPlate_Shard")):
            set_vis_clean(ob, [(1096, 1236)], tf); hidden += 1
    if (st := bpy.data.objects.get("P13_Stack_Root")) is not None:
        f_st0, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
        for o in [st, *st.children_recursive]:
            if o.name not in ("P13_Shell3_StarCrackPlate", "P13_Shell3_TrappedPancakeSlug"):
                set_vis_clean(o, [(f_st0, f_xr0 - 1), (f_xr1 + 1, 1236)], tf)
    return hidden


def reaim_beat6b_lights_and_catchlight(scene: Any, rig: Any, C: Any, zip_world: tuple[float, float, float]) -> None:
    """Re-aim Beat 6B 10:30 EyeCatchlight & PackRim to stepped-back hero eyes, blue backpack & rising zipper smoke."""
    tf, l_eye = int(C.TOTAL_FRAMES), bpy.data.objects.get("L_P13_EyeCatchlight")
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    if l_eye is not None and el is not None and er is not None:
        ad = getattr(l_eye, "animation_data", None)
        if ad and ad.action:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                for kp in reversed(list(fc.keyframe_points)):
                    if kp.co.x >= 1236.9: fc.keyframe_points.remove(kp)
        for fr in (1237, 1260, 1288, 1326, 1350, 1380, 1410, tf):
            scene.frame_set(fr); bpy.context.view_layer.update(); em = ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5
            cloc, ctgt = Vector(C.camera_pose_tuple(fr)[0]), Vector(C.camera_pose_tuple(fr)[1])
            v_cam, cf = (cloc - em).normalized(), (ctgt - cloc).normalized()
            cr = cf.cross(Vector((0.0, 0.0, 1.0))).normalized(); cu = cr.cross(cf).normalized()
            n10 = (v_cam - 0.22 * cr + 0.26 * cu).normalized(); ldir = (2.0 * n10.dot(v_cam) * n10 - v_cam).normalized()
            l_eye.location = em + ldir * 0.65; l_eye.rotation_euler = (em - l_eye.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(1236,))
    if (l_rim := bpy.data.objects.get("L_P13_Beat6BPackRim")) is not None:
        zw = Vector(zip_world); l_rim.location = Vector((0.88, min(2.26, zw.y + 0.52), zw.z + 0.24))
        l_rim.rotation_euler = (zw - l_rim.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); l_rim.data.energy = 24.0
