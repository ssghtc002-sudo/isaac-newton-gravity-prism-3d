"""v21_deagle_and_bullet.py — S3-11 V21 Two-Tone .50 AE Desert Eagle, 6-Petal Mushroom JHP, Mach Cone & Molten FX (<= 340 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent; _ASSETS_DIR = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, v21_deagle_vfx as DVFX, v21_tp_contract as C  # noqa: E402

DE_MUZZLE_LOCAL, DE_EJECT_LOCAL = (0.0, 0.1366, 0.1332), (0.0140, -0.0284, 0.1360)
DE_HAMMER_COCKED_DEG, DE_TRIGGER_PULL_DEG, CASING_R, CASING_L = -52.0, 16.0, 0.00670, 0.0326
BRASS_VIS_WINDOWS, MACH_VIS_WINDOWS = ((3, 12), (611, 620)), ((14, 222), (611, 645))
FLASH_VIS_WINDOWS, LIGHT_VIS_WINDOWS, SPARK_VIS_WINDOWS = DVFX.FLASH_VIS_WINDOWS, DVFX.LIGHT_VIS_WINDOWS, DVFX.SPARK_VIS_WINDOWS

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=fr)
def _no_blur(obj: Any) -> None:
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
def _assign_mat(obj: Any, mat: bpy.types.Material) -> None:
    if obj is None or getattr(obj, "data", None) is None: return
    if not obj.data.materials: obj.data.materials.append(mat)
    for i in range(len(obj.data.materials)): obj.data.materials[i] = mat
def _loft_rings(bm: Any, rings: list[list[Any]], mat_ids: list[int], smooth: bool = True) -> None:
    n = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(n): f = bm.faces.new((rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i])); f.material_index, f.smooth = mat_ids[k], smooth
def _finish(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in (x for x in mats if x is not None): me.materials.append(m)  # Append BEFORE bm.to_mesh() (Blender 5.3)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = parent, shadow; _no_blur(obj)
    if not shadow:
        for attr in ("visible_diffuse", "visible_volume_scatter"): setattr(obj, attr, False) if hasattr(obj, attr) else None
    col.objects.link(obj); return obj

def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    if dtype == "RGBA": nd.blend_type = blend
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    idxs, oi = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[oi]
def _new_bsdf(name: str, **kw: Any) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items(): setattr(bsdf.inputs[k], "default_value", v) if k in bsdf.inputs else None
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat, nt, bsdf
def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, nd.inputs["Vector"]); return nd
def _ao_bump(nt: Any, col: Any, h: Any, bsdf: Any, dist: float, lo: float, b_str: float, b_dst: float) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, dist
    setattr(ao.inputs["Color"], "default_value", col) if isinstance(col, tuple) else nt.links.new(col, ao.inputs["Color"])
    nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, False), "MULTIPLY"), bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dst
    nt.links.new(h, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _metal_mat(name: str, c0: tuple[float, ...], c1: tuple[float, ...], met: float, r0: float, r1: float, scale: float, tc_list: list[Any], aniso: float = 0.50) -> bpy.types.Material:
    mat, nt, bsdf = _new_bsdf(name, Metallic=met, Anisotropic=aniso); tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 18.0, 18.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); ns = _noise(nt, mp.outputs["Vector"], scale, 7.0, 0.60)
    nt.links.new(_mix(nt, "RGBA", ns.outputs["Fac"], c0, c1), bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, ns.outputs["Fac"], 0.18, 0.82, r0, r1), bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); tc_list.append(tc); return mat

def _make_gun_materials(target: Any) -> dict[str, bpy.types.Material]:
    def _tc(nt: Any) -> Any: tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = target; return tc.outputs["Object"]
    m_ti, nt, bsdf = _new_bsdf("Mat_V21_Deagle_Titanium", Metallic=0.94, Anisotropic=0.65)
    vec, mp = _tc(nt), nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (14.0, 1.3, 14.0); nt.links.new(vec, mp.inputs["Vector"])
    ns_b, ns_o = _noise(nt, mp.outputs["Vector"], 220.0, 7.0, 0.56), _noise(nt, vec, 48.0, 5.0, 0.52)
    _ao_bump(nt, _mix(nt, "RGBA", ns_b.outputs["Fac"], (0.54, 0.56, 0.59, 1.0), (0.62, 0.64, 0.67, 1.0)), ns_b.outputs["Fac"], bsdf, 0.016, 0.42, 0.055, 0.00007)
    nt.links.new(_mr(nt, _mix(nt, "FLOAT", 0.42, ns_b.outputs["Fac"], ns_o.outputs["Fac"]), 0.18, 0.82, 0.14, 0.24, False), bsdf.inputs["Roughness"])
    m_dlc, nt, bsdf = _new_bsdf("Mat_V21_Deagle_DLCBlack", Metallic=0.58, Anisotropic=0.38, **{"Specular IOR Level": 0.18}); ns_d = _noise(nt, _tc(nt), 240.0, 6.0, 0.55)
    _ao_bump(nt, _mix(nt, "RGBA", ns_d.outputs["Fac"], (0.016, 0.019, 0.024, 1.0), (0.028, 0.032, 0.038, 1.0)), ns_d.outputs["Fac"], bsdf, 0.014, 0.38, 0.05, 0.00006)
    nt.links.new(_mr(nt, ns_d.outputs["Fac"], 0.20, 0.80, 0.42, 0.52, False), bsdf.inputs["Roughness"])
    m_grp, nt, bsdf = _new_bsdf("Mat_V21_Deagle_GripDLC", Metallic=0.0, IOR=1.49, **{"Specular IOR Level": 0.03, "Coat Weight": 0.0})
    vg = _tc(nt); ns_g, vor = _noise(nt, vg, 260.0, 6.0, 0.58), nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 780.0; nt.links.new(vg, vor.inputs["Vector"])
    _ao_bump(nt, _mix(nt, "RGBA", ns_g.outputs["Fac"], (0.011, 0.011, 0.012, 1.0), (0.014, 0.014, 0.015, 1.0)), _mix(nt, "FLOAT", 0.28, vor.outputs["Distance"], ns_g.outputs["Fac"]), bsdf, 0.016, 0.44, 0.42, 0.00035)
    nt.links.new(_mr(nt, ns_g.outputs["Fac"], 0.20, 0.80, 0.62, 0.74, False), bsdf.inputs["Roughness"])
    m_sgt, nt, bsdf = _new_bsdf("Mat_V21_Deagle_SightsMatte", Metallic=0.0, Roughness=0.88, **{"Specular IOR Level": 0.02, "Coat Weight": 0.0})
    _ao_bump(nt, (0.0015, 0.0018, 0.0022, 1.0), _noise(nt, _tc(nt), 340.0, 6.0, 0.60).outputs["Fac"], bsdf, 0.010, 0.50, 0.04, 0.00005)
    m_gld, nt, bsdf = _new_bsdf("Mat_V21_Deagle_GoldTiN", Metallic=0.92, Roughness=0.22, Anisotropic=0.52, **{"Emission Color": (0.94, 0.72, 0.24, 1.0), "Emission Strength": 0.04})
    mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (16.0, 2.0, 16.0); nt.links.new(_tc(nt), mp2.inputs["Vector"]); ns_au = _noise(nt, mp2.outputs["Vector"], 190.0, 6.0, 0.50)
    _ao_bump(nt, _mix(nt, "RGBA", ns_au.outputs["Fac"], (0.89, 0.67, 0.20, 1.0), (0.98, 0.77, 0.28, 1.0)), ns_au.outputs["Fac"], bsdf, 0.012, 0.48, 0.04, 0.00005)
    return {"titanium": m_ti, "dlc_black": m_dlc, "grip": m_grp, "sights": m_sgt, "gold_tin": m_gld}

def _deagle_mech_state(f: float) -> dict[str, float]:
    """Contract-driven .50 AE cycle: Shot 1 (f=1..49), Rewind return (f=405..445) & Shot 2 (f=604..648)."""
    if 405.0 <= f <= 445.0:
        w_rec, w_sl = 1.0 - SA.smoothstep(416.0, 428.0, f), 1.0 - SA.smoothstep(420.0, 434.0, f)
        return {"trigger_deg": DE_TRIGGER_PULL_DEG * (1.0 - SA.smoothstep(428.0, 437.0, f)), "hammer_deg": DE_HAMMER_COCKED_DEG * SA.smoothstep(429.0, 436.0, f), "slide_dy": -0.0440 * w_sl, "recoil_dx": -0.024 * w_rec, "flip_deg": 8.5 * w_rec}
    slide_dy = float(C.gun_slide_recoil(f)); recoil_dx, flip_deg = C.gun_free_recoil_pose(f)
    if 1.0 <= f <= 49.0:
        trig = (0.55 + 0.45 * SA.smoothstep(1.0, 2.0, f)) * (1.0 - SA.smoothstep(32.0, 46.0, f))
        ham = DE_HAMMER_COCKED_DEG * (0.52 * (1.0 - SA.smoothstep(1.0, 2.0, f)) if f <= 2.0 else SA.smoothstep(3.0, 9.0, f))
        return {"trigger_deg": DE_TRIGGER_PULL_DEG * trig, "hammer_deg": ham, "slide_dy": slide_dy, "recoil_dx": recoil_dx, "flip_deg": flip_deg}
    if 604.0 <= f <= 648.0:
        trig = SA.smoothstep(604.0, 609.5, f) * (1.0 - SA.smoothstep(632.0, 648.0, f))
        ham = DE_HAMMER_COCKED_DEG * (1.0 - SA.smoothstep(608.0, 610.0, f)) if f <= 610.0 else DE_HAMMER_COCKED_DEG * SA.smoothstep(611.0, 617.0, f)
        return {"trigger_deg": DE_TRIGGER_PULL_DEG * trig, "hammer_deg": ham, "slide_dy": slide_dy, "recoil_dx": recoil_dx, "flip_deg": flip_deg}
    return {"trigger_deg": 0.0, "hammer_deg": DE_HAMMER_COCKED_DEG, "slide_dy": 0.0, "recoil_dx": 0.0, "flip_deg": 0.0}

def _build_deagle_rig(col: Any, local_root: Any, tf: int) -> dict[str, Any]:
    blend_path = _ASSETS_DIR / str(C.ASSET_IDS.get("deagle_blend", "desert_eagle.blend"))
    if not blend_path.is_file(): raise FileNotFoundError(f"Missing hero Desert Eagle asset: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (src, dst): dst.objects = list(src.objects)
    loaded, by_base, rig = [], {}, {"meshes": []}
    piv_map = {"DE_Root": "root", "DE_Slide_Pivot": "slide", "DE_Hammer_Pivot": "hammer", "DE_Trigger_Pivot": "trigger"}
    for o in dst.objects:
        if o is None: continue
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o, do_unlink=True); continue
        col.objects.link(o); loaded.append(o); base = o.name.split(".")[0]; by_base[base] = o; o.name = f"Hero_V21_{base}"
        if base in piv_map: rig[piv_map[base]] = o
    for k in ("root", "slide", "hammer", "trigger"):
        if k not in rig: raise RuntimeError(f"Desert Eagle rig missing pivot '{k}'")
        rig[f"{k}_rest_loc"], rig[f"{k}_rest_rot"] = rig[k].location.copy(), rig[k].rotation_euler.copy()
    root, slide_piv, ham_piv, trig_piv = rig["root"], rig["slide"], rig["hammer"], rig["trigger"]
    if local_root is not None: root.parent = local_root
    mats = _make_gun_materials(root or local_root)
    for base, obj in by_base.items():
        if obj.type != "MESH": continue
        rig["meshes"].append(obj); _no_blur(obj)
        if base in ("DE_Slide", "DE_Frame", "DE_GasBlock", "DE_Safety_L_Pin", "DE_Safety_R_Pin"): _assign_mat(obj, mats["titanium"])
        elif base in ("DE_FrontSight", "DE_RearSight"): _assign_mat(obj, mats["sights"])
        elif base == "DE_Grip": _assign_mat(obj, mats["grip"])
        elif base == "DE_Trigger": _assign_mat(obj, mats["gold_tin"])
        elif base == "DE_Barrel":
            _assign_mat(obj, mats["dlc_black"])
            for poly in obj.data.polygons: poly.material_index = 0
        else: _assign_mat(obj, mats["dlc_black"])
    fc = bpy.data.curves.new("Brand_V21_GoyalSMo_Curve", type="FONT"); fc.body, fc.align_x, fc.align_y, fc.resolution_u = C.BRAND_TEXT, "CENTER", "CENTER", 10
    _fp = next((p for p in (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), _EP_SRC.parent / "subtitles/fonts/DejaVuSans-Bold.ttf") if p.is_file()), None)
    if _fp is not None:
        try: fc.font = bpy.data.fonts.load(str(_fp), check_existing=True)
        except Exception: pass
    fc.size, fc.extrude, fc.bevel_depth, fc.space_character, fc.space_word = 0.0095, 0.00020, 0.00003, 1.05, 1.18
    brand = bpy.data.objects.new("Brand_V21_GoyalSMo", fc); sl_mesh, bx_s = by_base.get("DE_Slide"), 0.0158
    if sl_mesh is not None:
        hit, h_loc, _hn, _fi = sl_mesh.ray_cast(Vector((0.05, 0.042, 0.1125)), Vector((-1.0, 0.0, 0.0)))
        if hit: bx_s = float(h_loc.x)
    brand.parent, brand.location, brand.rotation_euler, brand.visible_shadow = sl_mesh or slide_piv, Vector((bx_s + 0.00014, 0.0420, 0.1125)), Euler((0.5 * math.pi, 0.0, 0.5 * math.pi), "XYZ"), False
    _no_blur(brand); brand.data.materials.append(mats["sights"]); col.objects.link(brand); rig["brand"] = brand
    x_rest, z_rest = float(C.X_MUZZLE) - DE_MUZZLE_LOCAL[1], -DE_MUZZLE_LOCAL[2]; root.rotation_mode = "XYZ"
    kfs = sorted(set([1, 52, 404, 445, 599, 650, tf] + list(range(1, 53)) + list(range(405, 446)) + list(range(600, 651))))
    for fr in kfs:
        st = _deagle_mech_state(float(fr))
        _kf(root, fr, location=Vector((x_rest + st["recoil_dx"], 0.0, z_rest)), rotation_euler=Euler((math.radians(st["flip_deg"]), 0.0, -0.5 * math.pi), "XYZ"))
        sl = rig["slide_rest_loc"].copy(); sl.y += st["slide_dy"]; _kf(slide_piv, fr, location=sl)
        hm = rig["hammer_rest_rot"].copy(); hm.x += math.radians(st["hammer_deg"]); _kf(ham_piv, fr, rotation_euler=hm)
        tr = rig["trigger_rest_rot"].copy(); tr.x += math.radians(st["trigger_deg"]); _kf(trig_piv, fr, rotation_euler=tr)
    SA.set_fcurve_interp([root, slide_piv, ham_piv, trig_piv], interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([root, slide_piv, ham_piv, trig_piv], interp="CONSTANT", frames=[52, 404, 445, 599, 650])
    for o in rig["meshes"] + [brand]: SA.keyframe_visibility(o, [(int(a), int(b)) for a, b in C.GUN_VIS_WINDOWS], total_frames=tf)
    rig.update({"all": loaded, "gun_root": root, "materials": mats, "muzzle_world": (float(C.X_MUZZLE), 0.0, 0.0), "eject_world": (x_rest + DE_EJECT_LOCAL[1], -DE_EJECT_LOCAL[0], z_rest + DE_EJECT_LOCAL[2])})
    return rig
def _build_mach_cone(bullet: bpy.types.Object, col: Any, tf: int) -> bpy.types.Object:
    """Soft-edged additive optical Mach cone: Facing^1.8*(1-Facing)^1.6 -> AddShader(Transparent, Emission), 0 veil over bullet."""
    mat = bpy.data.materials.new("Mat_V21_BulletMachCone"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, sep, lw = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeLayerWeight")
    geo, mp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping"); lw.inputs["Blend"].default_value, mp.inputs["Scale"].default_value = 0.50, (7.0, 32.0, 32.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); ns = _noise(nt, mp.outputs["Vector"], 7.5, 6.5, 0.68).outputs["Fac"]
    fade = nt.nodes.new("ShaderNodeValue")
    for fr, fv in ((14, 1.0), (47, 1.0), (48, 2.4), (166, 2.4), (168, 0.0), (176, 0.0), (178, 2.4), (216, 2.4), (220, 0.65), (222, 0.0), (611, 0.0), (615, 0.42), (618, 1.0), (645, 1.0)):
        fade.outputs[0].default_value = fv; fade.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(nt, "CONSTANT", frames=[47, 222])
    fw = _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4); omf = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, fw, clamp=True), 1e-4)
    edge = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", fw, 1.8, clamp=True), _math(nt, "POWER", omf, 1.6, clamp=True), clamp=True), 10.5, clamp=True)
    ax_n, ax_t = _mr(nt, sep.outputs["X"], -0.024, -0.009, 1.0, 0.0), _mr(nt, sep.outputs["X"], -0.072, -0.022, 0.0, 1.0)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax_n, ax_t, clamp=True), _mr(nt, ns, 0.28, 0.78, 0.24, 1.0), clamp=True), clamp=True), 0.22, clamp=True), fade.outputs[0], clamp=True)
    em, tr, add_s, mx_bf = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value = (0.42, 0.84, 1.0, 1.0); nt.links.new(_math(nt, "MULTIPLY", alf, 1.15), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(add_s.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); _shadow_bypass(nt, out, mx_bf.outputs["Shader"])
    bm = bmesh.new()
    rings = [[bm.verts.new((-0.008 - u * 0.082, rad * math.cos(a), rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(18) for u in (iu / 17.0,) for rad in (0.0082 + 0.023 * (u ** 0.9),)]
    _loft_rings(bm, rings, [0] * (len(rings) - 1), True); bm.normal_update()
    for f in bm.faces: f.normal_flip() if (f.normal.y * f.calc_center_median().y + f.normal.z * f.calc_center_median().z < 0.0) else None
    mach = _finish("Hero_V21_BulletMachCone", bm, [mat], col, bullet, shadow=False, recalc=False); tc.object = mach
    if hasattr(mach, "cycles") and hasattr(mach.cycles, "use_motion_blur"): mach.cycles.use_motion_blur = True
    for fr, sc in ((14, (1.0, 1.0, 1.0)), (47, (1.0, 1.0, 1.0)), (48, (1.50, 1.28, 1.28)), (166, (1.50, 1.28, 1.28)), (168, (0.20, 0.45, 0.45)), (176, (0.24, 0.48, 0.48)), (178, (1.50, 1.28, 1.28)), (216, (1.50, 1.28, 1.28)), (220, (0.60, 0.75, 0.75)), (222, (0.20, 0.40, 0.40)), (611, (0.18, 0.48, 0.48)), (615, (0.62, 0.80, 0.80)), (618, (1.0, 1.0, 1.0)), (645, (1.0, 1.0, 1.0))): _kf(mach, fr, scale=Vector(sc))
    SA.set_fcurve_interp(mach, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(mach, "CONSTANT", frames=[47, 222]); SA.keyframe_visibility(mach, list(MACH_VIS_WINDOWS), total_frames=tf); return mach
def _build_50ae_jhp_bullet(col: Any, local_root: Any, tf: int) -> dict[str, Any]:
    """48-seg .50 AE JHP (R=C.BULLET_RADIUS, L=C.BULLET_LEN) + seamless Basis nose, 6-petal Mushroom50AE & gunmetal lead."""
    tcs: list[Any] = []
    m_cu = _metal_mat("Mat_V21_Bullet50AE_Copper", (0.94, 0.42, 0.14, 1.0), (0.72, 0.28, 0.08, 1.0), 0.97, 0.14, 0.22, 150.0, tcs, 0.56)
    m_gr = _metal_mat("Mat_V21_Bullet50AE_Groove", (0.48, 0.28, 0.09, 1.0), (0.64, 0.39, 0.14, 1.0), 0.94, 0.26, 0.34, 260.0, tcs, 0.50)
    m_ld = _metal_mat("Mat_V21_BulletLeadCore", (0.12, 0.12, 0.13, 1.0), (0.20, 0.21, 0.22, 1.0), 0.90, 0.24, 0.38, 180.0, tcs, 0.28)
    nt = m_ld.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); hv = nt.nodes.new("ShaderNodeValue")
    for fr, v in ((1, 0.0), (870, 0.0), (915, 0.45), (975, 0.85), (1042, 1.0), (tf, 1.0)): hv.outputs[0].default_value = v; hv.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    nt.links.new(_mix(nt, "RGBA", hv.outputs[0], bsdf.inputs["Base Color"].links[0].from_socket, (0.075, 0.078, 0.084, 1.0)), bsdf.inputs["Base Color"])
    R, L, n_seg, bm, mush_cos = float(C.BULLET_RADIUS), float(C.BULLET_LEN), 48, bmesh.new(), []
    def _av(cb: tuple[float, float, float], cm: tuple[float, float, float]) -> Any: mush_cos.append(Vector(cm)); return bm.verts.new(cb)
    # Single narrow recessed machined bronze cannelure on groove floor only (copper chamfer shoulders & gleaming JHP shank)
    shank = ((-L, R * 0.84), (-L * 0.96, R * 0.985), (-L * 0.655, R), (-L * 0.640, R * 0.960), (-L * 0.602, R * 0.960), (-L * 0.587, R), (-L * 0.40, R * 0.99))
    s_rings = [[_av((xv, rad * math.cos(a), rad * math.sin(a)), (-L * 0.74 + (xv + L) * 0.733333, rad * rm_s * math.cos(a), rad * rm_s * math.sin(a)))
                for i in range(n_seg) for a in (2.0 * math.pi * i / n_seg,)] for xv, rad in shank for rm_s in (1.01 if xv <= -L * 0.52 else 1.00,)]
    _loft_rings(bm, s_rings, [0, 0, 0, 1, 0, 0], True); c_base = _av((-L, 0.0, 0.0), (-L * 0.74, 0.0, 0.0))
    for i in range(n_seg): f0 = bm.faces.new((c_base, s_rings[0][(i + 1) % n_seg], s_rings[0][i])); f0.material_index, f0.smooth = 2, False
    def _pcurve(t: float) -> tuple[float, float]:
        ur = max(0.0, math.sin(min(math.pi * 0.76, t * 2.08)))
        return (-L * 0.30 + 0.0068 * math.sin(min(math.pi, t * 2.05)) - 0.0098 * (t * t), R * (0.99 + 0.75 * (ur ** 0.92)))
    n_arc, n_st, wall, d_th_basis, d_th_mush = 8, 9, R * 0.165, math.radians(29.85), math.radians(26.5)
    for p in range(6):
        th_c, og, ig = p * (math.pi / 3.0), [], []
        for j in range(n_st):
            t = j / float(n_st - 1); xb, rb = SA.lerp(-L * 0.40, 0.0, t), R * (0.99 - 0.44 * (max(0.0, t) ** 1.45))
            xm_c, rm_c = _pcurve(t); x0, r0 = _pcurve(max(0.0, t - 0.005)); x1, r1 = _pcurve(min(1.0, t + 0.005))
            dx, dr = x1 - x0, r1 - r0; mag = max(1e-9, math.hypot(dx, dr)); nx, nr, wt = -dr / mag, dx / mag, wall * (1.0 - 0.28 * t)
            r_ib, ro_row, ri_row = max(0.0014, rb - wall * (1.0 - 0.30 * t)), [], []
            for s in range(n_arc + 1):
                sv = (s / float(n_arc)) * 2.0 - 1.0; th_b, th_m = th_c + sv * d_th_basis, th_c + sv * d_th_mush * (1.0 - 0.15 * t)
                cb, sb, cm, sm = math.cos(th_b), math.sin(th_b), math.cos(th_m), math.sin(th_m)
                jag = (1.0 + 0.025 * math.cos(sv * math.pi * 2.5 + p)) if j == n_st - 1 else 1.0
                r_om, r_im = rm_c * jag + 0.50 * wt * nr, max(0.0020, rm_c * jag - 0.50 * wt * nr)
                x_om, x_im = xm_c + 0.50 * wt * nx - 0.0007 * sv * sv * t, xm_c - 0.50 * wt * nx - 0.0005 * sv * sv * t
                ro_row.append(_av((xb, rb * cb, rb * sb), (x_om, r_om * cm, r_om * sm)))
                ri_row.append(_av((xb, r_ib * cb, r_ib * sb), (x_im, r_im * cm, r_im * sm)))
            og.append(ro_row); ig.append(ri_row)
        for j in range(n_st - 1):
            for s in range(n_arc): bm.faces.new((og[j][s], og[j][s + 1], og[j + 1][s + 1], og[j + 1][s])).smooth = bm.faces.new((ig[j][s + 1], ig[j][s], ig[j + 1][s], ig[j + 1][s + 1])).smooth = True
            bm.faces.new((ig[j][0], og[j][0], og[j + 1][0], ig[j + 1][0])).smooth = bm.faces.new((og[j][n_arc], ig[j][n_arc], ig[j + 1][n_arc], og[j + 1][n_arc])).smooth = False
        for s in range(n_arc): bm.faces.new((og[-1][s], og[-1][s + 1], ig[-1][s + 1], ig[-1][s])).smooth = bm.faces.new((ig[0][s], ig[0][s + 1], og[0][s + 1], og[0][s])).smooth = False
    lc_prof = ((-L * 0.68, R * 0.70, -L * 0.52, R * 0.78, 0.0), (-L * 0.40, R * 0.72, -L * 0.38, R * 0.94, 0.040), (-L * 0.24, R * 0.56, -L * 0.32, R * 1.02, 0.055),
               (-L * 0.14, R * 0.42, -L * 0.27, R * 0.96, 0.055), (-L * 0.13, R * 0.30, -L * 0.25, R * 0.72, 0.040), (-L * 0.16, R * 0.16, -L * 0.24, R * 0.32, 0.02))
    lc_rings = [[_av((xb, rb * math.cos(a), rb * math.sin(a)), (xm, rm * (1.0 + rib * math.sin(12.0 * a + xm * 180.0)) * math.cos(a), rm * (1.0 + rib * math.sin(12.0 * a + xm * 180.0)) * math.sin(a)))
                 for i in range(n_seg) for a in (2.0 * math.pi * i / n_seg,)] for xb, rb, xm, rm, rib in lc_prof]
    _loft_rings(bm, lc_rings, [2] * (len(lc_rings) - 1), True); c_lc = _av((-L * 0.18, 0.0, 0.0), (-L * 0.25, 0.0, 0.0))
    for i in range(n_seg): f = bm.faces.new((c_lc, lc_rings[-1][i], lc_rings[-1][(i + 1) % n_seg])); f.material_index, f.smooth = 2, True
    bullet = _finish("Hero_V21_Bullet50AE", bm, [m_cu, m_gr, m_ld], col, local_root, shadow=True)
    if hasattr(bullet, "cycles") and hasattr(bullet.cycles, "use_motion_blur"): bullet.cycles.use_motion_blur = True
    for tc in tcs: tc.object = bullet
    bullet.shape_key_add(name="Basis", from_mix=False); sk_mush = bullet.shape_key_add(name="Mushroom50AE", from_mix=False)
    for idx, co_m in enumerate(mush_cos): sk_mush.data[idx].co = co_m
    kfs = sorted(set(list(range(1, tf + 1, 2)) + list(range(1, 50)) + list(range(164, 268)) + list(range(334, 438)) + list(range(608, 650)) + list(range(870, 1086)) + [tf]))
    for fr in kfs:
        ff = float(fr); tp, ty = C.bullet_tilt_rad(ff); ms = C.bullet_mushroom_scale(ff); ms_r = float(ms[1] if isinstance(ms, (tuple, list)) else ms)
        if hasattr(C, "bullet_yaw_rad") and abs(ty) < 1e-6: ty = float(C.bullet_yaw_rad(ff))
        elif abs(ty) < 1e-6 and 255.0 < ff < 350.0:
            ty = math.radians(48.0) * (SA.smoothstep(255.0, 265.0, ff) if ff < 265.0 else (1.0 if ff <= 336.0 else 1.0 - SA.smoothstep(336.0, 350.0, ff)))
        by = float(C.bullet_y(ff)) if hasattr(C, "bullet_y") else 0.0
        _kf(bullet, fr, location=Vector((C.bullet_x(ff), by, 0.0)), rotation_euler=Euler((C.bullet_spin_rad(ff), tp, ty), "XYZ"))
        sk_mush.value = SA.clamp((ms_r - 1.0) / 0.48, 0.0, 1.0); sk_mush.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp([bullet, bullet.data.shape_keys], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(bullet, "CONSTANT", frames=[1, 435, 609])
    f_rel = int(C.EV.get("relief_start", 1105)); b_vis = lambda fr: bool(C.bullet_visible(fr)) and fr < f_rel
    SA.keyframe_visibility(bullet, [(fr, b_vis(fr)) for fr in range(1, tf + 1) if fr == 1 or b_vis(fr) != b_vis(fr - 1)], total_frames=tf)
    return {"bullet": bullet, "mushroom_sk": sk_mush, "mach_cone": _build_mach_cone(bullet, col, tf)}
def _build_eject_brass50(col: Any, eject_world: tuple[float, float, float], local_root: Any, fps: int, tf: int) -> bpy.types.Object:
    tcs: list[Any] = []
    m_br = _metal_mat("Mat_V21_EjectBrass50", (0.88, 0.65, 0.18, 1.0), (0.98, 0.79, 0.28, 1.0), 0.96, 0.12, 0.18, 180.0, tcs, 0.48)
    m_pr = _metal_mat("Mat_V21_SpentPrimer50", (0.60, 0.58, 0.54, 1.0), (0.74, 0.72, 0.68, 1.0), 0.92, 0.22, 0.28, 220.0, tcs, 0.30)
    m_st = _metal_mat("Mat_V21_BrassSoot50", (0.018, 0.015, 0.012, 1.0), (0.042, 0.032, 0.020, 1.0), 0.22, 0.72, 0.82, 260.0, tcs, 0.10)
    L, R, segs, bm = CASING_L, CASING_R, 48, bmesh.new()
    prof = ((-0.50 * L, 0.0005, 1), (-0.50 * L, 0.36 * R, 1), (-0.49 * L, 0.42 * R, 1), (-0.50 * L, 0.45 * R, 0), (-0.50 * L, 0.94 * R, 0), (-0.48 * L, 0.97 * R, 0), (-0.42 * L, 0.97 * R, 0), (-0.40 * L, 0.82 * R, 0),
            (-0.34 * L, 0.82 * R, 0), (-0.31 * L, 1.00 * R, 0), (0.48 * L, 0.98 * R, 0), (0.50 * L, 0.95 * R, 0), (0.50 * L, 0.84 * R, 2), (0.46 * L, 0.82 * R, 2), (-0.26 * L, 0.78 * R, 2), (-0.27 * L, 0.0004, 2))
    rings = [[bm.verts.new((xp, rp * math.cos(2.0 * math.pi * s / segs), rp * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)] for xp, rp, _ in prof]
    _loft_rings(bm, rings, [prof[i][2] for i in range(len(rings) - 1)], True); brass = _finish("Hero_V21_EjectBrass50", bm, [m_br, m_pr, m_st], col, local_root, shadow=True)
    if hasattr(brass, "cycles") and hasattr(brass.cycles, "use_motion_blur"): brass.cycles.use_motion_blur = True
    for tc in tcs: tc.object = brass
    ej = Vector(eject_world) + Vector((-0.020, -0.026, 0.041))
    for si, (f0, f1) in enumerate(BRASS_VIS_WINDOWS):
        ej_i, vel, sp_r = (ej, Vector((0.18, -0.22, 0.56)), 10.5) if si == 0 else (ej + Vector((0.012, -0.024, 0.032)), Vector((0.16, -0.23, 0.58)), 11.0)
        for off in range(-1, f1 - f0 + 1):
            t = off / float(fps); ang = sp_r * 2.0 * math.pi * t
            _kf(brass, f0 + off, location=ej_i + vel * t + Vector((0.0, 0.0, -1.65 * t * t)), rotation_euler=Euler((0.35 + 0.48 * ang, -0.42 + 0.86 * ang, 0.85 - 0.58 * ang), "XYZ"))
    SA.set_fcurve_interp(brass, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(brass, "CONSTANT", frames=[12]); SA.keyframe_visibility(brass, list(BRASS_VIS_WINDOWS), total_frames=tf); return brass
def _apply_qa7_scene_overrides(tf: int) -> None:
    """QA7 surgical overrides: cut L_V21_GunSpecStrip 9.0->3.5W and disable open-doorway DoorSplinter_* objects."""
    l_gspec = bpy.data.objects.get("L_V21_GunSpecStrip")
    if l_gspec is not None and getattr(l_gspec, "data", None) is not None:
        if l_gspec.data.animation_data is not None:
            l_gspec.data.animation_data_clear()
        pts: dict[int, float] = {1: 0.0}
        for w0, w1 in C.GUN_VIS_WINDOWS:
            pts[int(w0)] = 3.5
            if int(w1) < tf: pts[int(w1) + 1] = 0.0
        if tf not in pts: pts[tf] = 3.5 if any(w0 <= tf <= w1 for w0, w1 in C.GUN_VIS_WINDOWS) else 0.0
        for fr, en in sorted(pts.items()):
            l_gspec.data.energy = en; l_gspec.data.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(l_gspec.data, interp="CONSTANT")
    for obj in list(bpy.data.objects):
        if "DoorSplinter" in obj.name:
            if obj.animation_data is not None: obj.animation_data_clear()
            obj.hide_render = obj.hide_viewport = True


def build_v21_deagle_and_bullet(scene: Any, col: Any, local_root: Any) -> dict[str, Any]:
    """Build Two-Tone .50 AE Desert Eagle, 6-Petal 1.80x Mushroom JHP, Additive Mach Cone, Crisp Brass & Feathered AgX Blast."""
    _ = scene; fps, tf = int(C.FPS), int(C.TOTAL_FRAMES)
    _apply_qa7_scene_overrides(tf)
    gun = _build_deagle_rig(col, local_root, tf)
    mvfx = DVFX.build_muzzle_vfx(col, local_root, gun["muzzle_world"], fps, tf)
    bul, brass = _build_50ae_jhp_bullet(col, local_root, tf), _build_eject_brass50(col, gun["eject_world"], local_root, fps, tf)
    return {"gun_root": gun["gun_root"], "bullet": bul["bullet"], "mach_cone": bul["mach_cone"], "brass": brass, "casing": brass,
            "muzzle_light": mvfx["muzzle_light"], "muzzle_root": mvfx["muzzle_root"], "muzzle_flashes": mvfx["muzzle_flashes"],
            "sparks": mvfx["sparks"], "brand": gun["brand"], "mushroom_sk": bul["mushroom_sk"], "gun_meshes": gun["meshes"],
            "gun_rig": gun, "muzzle_world": gun["muzzle_world"], "eject_world": gun["eject_world"]}
