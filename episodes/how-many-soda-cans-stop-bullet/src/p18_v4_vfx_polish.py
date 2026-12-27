"""p18_v4_vfx_polish.py — S3-18 V4.2 Surgical X-Ray, Can 11 Cutaway/CO2/Petals, Glossy Cola, Rewind Shimmer & Tab Fizz (<= 315L)."""
from __future__ import annotations

import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA, studio_v4_cinema as V4CIN  # type: ignore[import-not-found]


def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def _mix_sh(nt: Any, fac: Any, s1: Any, s2: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMixShader")
    if isinstance(fac, (int, float)): nd.inputs["Fac"].default_value = float(fac)
    else: nt.links.new(fac, nd.inputs["Fac"])
    nt.links.new(s1, nd.inputs[1]); nt.links.new(s2, nd.inputs[2]); return nd.outputs["Shader"]


def _build_glossy_caramel_mat(mat: Any) -> Any:
    """Glossy translucent liquid caramel `(0.14, 0.045, 0.012)`, `Transmission=0.88, Roughness=0.03, Coat=0.6`, shadow-bypass."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs, tr, lp, va = (nt.nodes.new(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent",
        "ShaderNodeLightPath", "ShaderNodeVolumeAbsorption",
    ))
    bs.inputs["Base Color"].default_value = (0.14, 0.045, 0.012, 1.0)
    bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["IOR"].default_value = 0.0, 0.03, 1.34
    for k, v in (("Transmission Weight", 0.88), ("Specular IOR Level", 0.58), ("Coat Weight", 0.60), ("Coat Roughness", 0.018)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    tr.inputs["Color"].default_value = (0.94, 0.86, 0.76, 1.0)
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], bs.outputs["BSDF"], tr.outputs["BSDF"]), out.inputs["Surface"])
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.30, 0.08, 0.012, 1.0), 14.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"]); return mat


def _build_clear_bubble_shader(mat: Any) -> bool:
    """Replace opaque beige polka-dot CO2 bubble BSDF with clear refractive glass (`Trans=0.95, Rough=0.04, Shadow Bypass`)."""
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None: return False
    bs.inputs["Base Color"].default_value = (0.98, 0.96, 0.92, 1.0)
    bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["IOR"].default_value = 0.0, 0.04, 1.333
    for k, v in (("Transmission Weight", 0.95), ("Specular IOR Level", 0.50), ("Coat Weight", 0.0), ("Coat Roughness", 0.02)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    dsts = [lk.to_socket for lk in list(bs.outputs["BSDF"].links)]
    if not dsts: return True
    [nt.links.remove(lk) for lk in list(bs.outputs["BSDF"].links)]
    lw, tr = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeBsdfTransparent")
    lw.inputs["Blend"].default_value = 0.24
    sh = _mix_sh(nt, _mr(nt, lw.outputs["Fresnel"], 0.02, 0.85, 0.08, 0.92), tr.outputs["BSDF"], bs.outputs["BSDF"])
    for d in dsts: nt.links.new(sh, d)
    return True


def _rebuild_refractive_bow_wave(mat: Any) -> bool:
    """Convert milky grey-tan `Mat_P18_BowWave` sphere into thin feathered refractive Fresnel wave (`alpha<=0.13`, shadow bypass)."""
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    em, lw = next((n for n in nt.nodes if n.type == "EMISSION"), None), next((n for n in nt.nodes if n.type == "LAYER_WEIGHT"), None)
    if em is None or lw is None: return False
    lw.inputs["Blend"].default_value = 0.34
    for lk in list(em.inputs["Color"].links) + list(em.inputs["Strength"].links): nt.links.remove(lk)
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.94, 0.82, 1.0), 0.72
    for nd in nt.nodes:
        if nd.type == "MATH" and nd.operation == "POWER" and abs(float(nd.inputs[1].default_value) - 2.1) < 0.25: nd.inputs[1].default_value = 3.6
        elif nd.type == "MATH" and nd.operation == "MULTIPLY" and abs(float(nd.inputs[1].default_value) - 0.22) < 0.04: nd.inputs[1].default_value = 0.125
    dsts = [lk.to_socket for lk in list(em.outputs["Emission"].links)]
    if not dsts: return True
    [nt.links.remove(lk) for lk in list(em.outputs["Emission"].links)]
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (1.0, 0.96, 0.88, 1.0), 0.02, 1.045
    sh = _mix_sh(nt, 0.16, gl.outputs["BSDF"], em.outputs["Emission"])
    for d in dsts: nt.links.new(sh, d)
    return True


def _rebuild_can11_curled_petals(xray: dict[str, Any], C: Any, tf: int) -> Any:
    """Replace small tucked Can 11 entry petals with 10 dynamic smooth curled aluminum petals splaying cleanly around entry."""
    rt = xray.get("can11_root") or bpy.data.objects.get("Hero_P18_Can11CutawayRoot")
    old = xray.get("can11_entry_petals") or bpy.data.objects.get("Hero_P18_Can11_EntryPetals")
    if rt is None or old is None or old.type != "MESH": return old
    r, zl = float(C.CAN_RAD), float(C.Z_LINE) - float(C.Z_TABLE_TOP)
    bm, rng = bmesh.new(), random.Random(181131)
    for k in range(10):
        az = -0.82 * math.pi + 1.64 * math.pi * (k / 9.0) + rng.uniform(-0.05, 0.05)
        ca, sa, ln, w0, curl_in, rgs = math.cos(az), math.sin(az), rng.uniform(0.011, 0.017), rng.uniform(0.0026, 0.0040), (k % 2 == 0), []
        for iu in range(8):
            u = iu / 7.0; w = w0 * (1.0 - 0.68 * (u ** 1.35)); splay = 0.0048 + ln * (u ** 0.92)
            cx = -0.0015 + 0.0058 * (u ** 1.15) * (0.45 + 0.55 * abs(ca))
            cy = -r + 0.0012 + (0.0115 * (u ** 1.05) - 0.0032 * (u ** 2.2) if curl_in else 0.0052 * (u ** 0.95) - 0.0042 * (u ** 2.1))
            cz = zl + sa * splay + (0.0024 * (u ** 1.7) * (1.0 if sa >= 0.0 else -1.0)) + 0.0012 * math.sin(5.0 * u + k)
            rgs.append([bm.verts.new((cx + s * 0.00055, cy - s * 0.00025, cz + s * w * ca)) for s in (-1.0, -0.5, 0.0, 0.5, 1.0)])
        for iu in range(7):
            for s in range(4):
                f = bm.faces.new((rgs[iu][s], rgs[iu][s + 1], rgs[iu + 1][s + 1], rgs[iu + 1][s]))
                f.smooth, f.material_index = True, (1 if (iu >= 2 or not curl_in) else 0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = old.data; bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    if "SmoothPetals" not in old.modifiers: sub = old.modifiers.new("SmoothPetals", "SUBSURF"); sub.levels, sub.render_levels = 1, 1
    if "PetalThick" not in old.modifiers: sol = old.modifiers.new("PetalThick", "SOLIDIFY"); sol.thickness, sol.offset, sol.material_offset = 0.00045, 0.0, 1
    f_ent, f_end = int(C.EV["can11_entry"]), int(C.BEATS["5_CAN11_DEAD_STOP"][1])
    old.animation_data_clear()
    for fr, sc in ((f_ent - 2, 0.14), (f_ent, 0.88), (f_ent + 5, 1.04), (f_ent + 12, 1.0), (f_end, 1.0)):
        old.scale = Vector((sc, sc, sc)); old.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(old, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(old, [(f_ent - 2, f_end)], total_frames=tf); return old


def upgrade_xray_and_can11(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Fix f0882 white cut-wall slivers & milky bow wave + f1131 faceted Can 11 bulge, opaque CO2 dots & entry petals."""
    _ = col
    if (m_xs := bpy.data.materials.get("Mat_P18_XRay_Silver")) is not None and m_xs.node_tree:
        for nd in m_xs.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.10, 0.075, 0.052, 1.0), (0.17, 0.135, 0.095, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.76, 0.48
                for k, v in (("Coat Weight", 0.0), ("Specular IOR Level", 0.22)):
                    if k in nd.inputs: nd.inputs[k].default_value = v
    if (l_xf := bpy.data.objects.get("L_P18_XRayColaPrevFill")) is not None:
        l_xf.visible_glossy = False
        if l_xf.data and hasattr(l_xf.data, "specular_factor"): l_xf.data.specular_factor = 0.0
    bow_ok = _rebuild_refractive_bow_wave(bpy.data.materials.get("Mat_P18_BowWave"))
    if (bow_o := bpy.data.objects.get("Hero_P18_XRay_BowWave")) is not None: bow_o.scale = Vector((0.86, 0.84, 0.86))
    sub_done = 0
    for nm, lv, rlv in (("Hero_P18_Can11_CutawayShell", 1, 2), ("Hero_P18_Can11_SodaInterior", 1, 1)):
        if (ob := bpy.data.objects.get(nm)) is not None and ob.type == "MESH":
            for p in ob.data.polygons: p.use_smooth = True
            if "V42_SmoothBulge" not in ob.modifiers:
                sub = ob.modifiers.new("V42_SmoothBulge", "SUBSURF"); sub.levels, sub.render_levels = lv, rlv
                if hasattr(sub, "boundary_smooth"): sub.boundary_smooth = "PRESERVE_CORNERS"
                sub_done += 1
    if (m_c11s := bpy.data.materials.get("Mat_P18_Can11_SilverAlum")) is not None and m_c11s.node_tree:
        for nd in m_c11s.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.46, 0.42, 0.37, 1.0), (0.62, 0.57, 0.51, 1.0)
            elif nd.type == "BSDF_PRINCIPLED": nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.82, 0.32
    if (l_c11 := bpy.data.objects.get("L_P18_Can11BackGlow")) is not None and l_c11.data and hasattr(l_c11.data, "specular_factor"):
        l_c11.data.specular_factor = 0.25
    bub_cnt = sum(1 for nm in ("Mat_P18_Can11_CO2Bubbles", "Mat_P18_XRay_CO2Bubbles", "Mat_P18_WakeBubbles")
                  if _build_clear_bubble_shader(bpy.data.materials.get(nm)))
    _rebuild_can11_curled_petals(xray, C, tf)
    return {"bow_refractive": bow_ok, "can11_subsurf": sub_done, "bubbles_glass": bub_cnt}


def _upgrade_rewind_shimmer_mat(mat: Any, ref_obj: Any, peak_a: float = 0.22, ior: float = 1.12) -> None:
    """Visible Phantom-Flex refractive heat-shimmer & warm-pearl Fresnel shock trail (zero cyan, shadow bypass)."""
    if not (mat and mat.use_nodes and mat.node_tree): return
    nt = mat.node_tree; fade_nd = V4CIN._find_animated_value_node(nt); fade_nm = fade_nd.name if fade_nd is not None else ""
    for nd in list(nt.nodes):
        if nd.name != fade_nm: nt.nodes.remove(nd)
    fade_nd = nt.nodes.get(fade_nm) if fade_nm else None
    out, tr, gl, em, tc, ns, bmp, lw, lp = (nt.nodes.new(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlass", "ShaderNodeEmission",
        "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight", "ShaderNodeLightPath",
    ))
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (1.0, 0.985, 0.955, 1.0), 0.015, ior
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.95, 0.84, 1.0), 1.65
    if ref_obj is not None: tc.object = ref_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 22.0, 4.5, 0.55
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.0022
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], gl.inputs["Normal"])
    lw.name, lw.inputs["Blend"].default_value = "V4_OpticalShimmer", 0.36
    body = _mix_sh(nt, _mn(nt, "MULTIPLY", _mn(nt, "POWER", _mn(nt, "MAXIMUM", lw.outputs["Fresnel"], 1e-4), 2.2, True), 0.34, True), gl.outputs["BSDF"], em.outputs["Emission"])
    alpha = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mn(nt, "POWER", _mn(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.0, True), _mr(nt, ns.outputs["Fac"], 0.18, 0.82, 0.55, 1.0), True), peak_a, True)
    if fade_nd is not None: alpha = _mn(nt, "MULTIPLY", alpha, fade_nd.outputs[0], True)
    lp.name = "V3_RewindFresnel"
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], _mix_sh(nt, alpha, tr.outputs["BSDF"], body), tr.outputs["BSDF"]), out.inputs["Surface"])


def upgrade_cola_spray_and_rewind(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Kill blurry smoke-like orange cola blobs -> glossy liquid caramel arcs + crisp f0484 refractive rewind shimmer."""
    mist_hidden = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith("VFX_P18_ColaMist_"): ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True; mist_hidden += 1
    m_cola = bpy.data.materials.get("Mat_P18_ColaDroplets") or bpy.data.materials.new("Mat_P18_ColaDroplets")
    _build_glossy_caramel_mat(m_cola); mats_upgraded = 1
    for mat in list(bpy.data.materials):
        if mat.name.startswith("V4_P18_ColaSpray") and (mat.name.endswith("_LiquidMat") or mat.name.endswith("_MistMat")):
            _build_glossy_caramel_mat(mat); mats_upgraded += 1
    arcs_made = 0
    for idx in range(9):
        par = bpy.data.objects.get(f"VFX_P18_ColaSpray_{idx + 1:02d}")
        if par is None: continue
        bm, rng = bmesh.new(), random.Random(4200 + idx)
        for k in range(10):
            az, elev, spd, w0 = math.tau * (k + rng.uniform(-0.22, 0.22)) / 10.0 + 0.3 * idx, rng.uniform(0.32, 1.24), rng.uniform(0.14, 0.27), rng.uniform(0.0028, 0.0056)
            ca, sa, ce, se, rgs = math.cos(az), math.sin(az), math.cos(elev), math.sin(elev), []
            for iu in range(9):
                u = iu / 8.0; t = 0.14 + 0.86 * u
                cx, cy, cz = ca * ce * spd * t, sa * ce * spd * t + 0.022 * t, se * spd * t - 0.064 * t * t + 0.012
                w = w0 * math.sin(math.pi * (0.12 + 0.84 * u)) * (1.0 - 0.35 * u)
                rgs.append([bm.verts.new((cx - sa * s * w, cy + ca * s * w, cz + (0.45 * w if abs(s) < 0.1 else 0.0))) for s in (-1.0, 0.0, 1.0)])
            for iu in range(8):
                for s in range(2): bm.faces.new((rgs[iu][s], rgs[iu][s + 1], rgs[iu + 1][s + 1], rgs[iu + 1][s])).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_V42_ColaArcs_{idx + 1:02d}"); me.materials.append(m_cola); bm.to_mesh(me); bm.free(); me.update()
        ob = bpy.data.objects.new(f"V42_P18_ColaArcs_{idx + 1:02d}", me); ob.parent, ob.visible_shadow = par, False; col.objects.link(ob)
        act, in_s, ss, emax = [], False, 1, (636 if idx == 0 else 530)
        for fr in range(200, emax + 1):
            vis = float(C.can_burst_weight(idx, fr)) > 0.005 and (fr <= 528 or (idx == 0 and 624 <= fr <= 636))
            if vis and not in_s: in_s, ss = True, fr
            elif (not vis) and in_s: act.append((ss, fr - 1)); in_s = False
        if in_s: act.append((ss, emax))
        SA.keyframe_visibility(ob, act, total_frames=tf); arcs_made += 1
    _upgrade_rewind_shimmer_mat(bpy.data.materials.get("Mat_P18_RewindCyanRing"), bpy.data.objects.get("VFX_P18_RewindRing_0"), 0.22, 1.12)
    _upgrade_rewind_shimmer_mat(bpy.data.materials.get("Mat_P18_RewindTrail"), bpy.data.objects.get("VFX_P18_RewindTrails"), 0.20, 1.10)
    trk, warp_nm = bpy.data.objects.get("VFX_P18_BulletTrackRoot"), ""
    if trk is not None:
        bm_w, nu, nv = bmesh.new(), 18, 48
        rgs = [[bm_w.verts.new((rad * math.cos(a), 0.008 + 0.24 * (iu / 17.0), rad * math.sin(a))) for j in range(nv) for a in (math.tau * j / float(nv),)] for iu in range(nu) for rad in (0.010 + 0.038 * ((iu / 17.0) ** 0.78),)]
        for iu in range(nu - 1):
            for j in range(nv): bm_w.faces.new((rgs[iu][j], rgs[iu + 1][j], rgs[iu + 1][(j + 1) % nv], rgs[iu][(j + 1) % nv])).smooth = True
        bmesh.ops.recalc_face_normals(bm_w, faces=list(bm_w.faces)); bm_w.normal_update()
        me_w = bpy.data.meshes.new("Mesh_V42_RewindOpticalWarp"); me_w.materials.append(bpy.data.materials.get("Mat_P18_RewindCyanRing")); bm_w.to_mesh(me_w); bm_w.free()
        wo = bpy.data.objects.new("V42_P18_RewindOpticalWarp", me_w); wo.parent, wo.visible_shadow, wo.visible_diffuse = trk, False, False; col.objects.link(wo)
        SA.keyframe_visibility(wo, [(int(C.EV["rewind_start"]), int(C.EV["rewind_end"]) - 1)], total_frames=tf); warp_nm = wo.name
    return {"mist_hidden": mist_hidden, "cola_mats": mats_upgraded, "cola_arcs": arcs_made, "rewind_warp": warp_nm}


def build_hinged_ring_pulltab_and_fizz(col: Any, held_can: Any, C: Any, f_6b: int, f_pop: int, tf: int) -> dict[str, Any]:
    """Attach sculpted hinged aluminum ring pull-tab strictly to held Can 12 lid + fine refractive vent mist (f1278..1315, hidden <=1325)."""
    for nm in ("V4_P18_PullTab", "V4_P18_Can12_PullTab", "V4_P18_Can12_FizzPuff"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    for ob in [o for o in list(bpy.data.objects) if o.name.startswith("V4_P18_Can12_TabSpritz")]: bpy.data.objects.remove(ob, do_unlink=True)
    if held_can is None or held_can.type != "MESH": return {"tab": "", "fizz_drops": 0}
    bm_c = bmesh.new(); bm_c.from_mesh(held_can.data)
    del_f = [f for f in bm_c.faces if all(v.co.z >= 0.1180 and math.hypot(v.co.x, v.co.y) < 0.0195 for v in f.verts) and any(math.hypot(v.co.x, v.co.y) > 0.0024 for v in f.verts)]
    if del_f: bmesh.ops.delete(bm_c, geom=del_f, context="FACES")
    bm_c.normal_update(); bm_c.to_mesh(held_can.data); bm_c.free(); held_can.data.update()
    bm, nt_seg, rob, rot, rib, rit = bmesh.new(), 24, [], [], [], []
    for k in range(nt_seg):
        ca, sa = math.cos(math.tau * k / nt_seg), math.sin(math.tau * k / nt_seg)
        xo, yo, xi, yi = 0.0062 + 0.0112 * ca, 0.0066 * sa, 0.0080 + 0.0062 * ca, 0.0036 * sa
        rob.append(bm.verts.new((xo, yo, 0.0))); rot.append(bm.verts.new((xo * 0.985, yo * 0.96, 0.0014)))
        rib.append(bm.verts.new((xi, yi, 0.0))); rit.append(bm.verts.new((xi * 1.01, yi * 1.03, 0.0014)))
    for k in range(nt_seg):
        nk = (k + 1) % nt_seg
        for q in ((rob[k], rob[nk], rot[nk], rot[k]), (rot[k], rot[nk], rit[nk], rit[k]), (rit[k], rit[nk], rib[nk], rib[k]), (rib[k], rib[nk], rob[nk], rob[k])): bm.faces.new(q).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me_t = bpy.data.meshes.new("Mesh_V42_P18_Can12RingTab"); me_t.materials.append(bpy.data.materials.get("P18_Can_Raw_Aluminum") or bpy.data.materials.new("Mat_V42_TabAlu")); bm.to_mesh(me_t); bm.free(); me_t.update()
    tab = bpy.data.objects.new("V4_P18_Can12_PullTab", me_t)
    tab.parent, tab.matrix_parent_inverse, tab.location, tab.rotation_mode = held_can, Matrix.Identity(4), Vector((0.0, 0.0, 0.1180)), "XYZ"; col.objects.link(tab)
    for fr, ang in ((f_6b, 0.0), (f_pop - 3, 0.0), (f_pop, 46.0), (f_pop + 4, 66.0), (f_pop + 10, 62.0), (tf, 62.0)):
        tab.rotation_euler = Euler((0.0, math.radians(-ang), 0.0), "XYZ"); tab.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(tab, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(tab, [(f_6b, tf)], total_frames=tf)

    sc = bpy.context.scene; sc.frame_set(f_pop); bpy.context.view_layer.update(); mw = held_can.matrix_world.copy()
    vent_w, up_w, fwd_w = mw @ Vector((-0.004, 0.0, 0.121)), (mw.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized(), (mw.to_3x3() @ Vector((0.45, -0.89, 0.0))).normalized()
    side_w = up_w.cross(fwd_w).normalized()
    m_fizz = bpy.data.materials.new("Mat_V42_Can12_FizzMist"); m_fizz.use_nodes = True; nt = m_fizz.node_tree; nt.nodes.clear()
    out, bs, tr, lp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath"))
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["IOR"].default_value = (0.94, 0.86, 0.72, 1.0), 0.0, 0.02, 1.333
    for k, v in (("Transmission Weight", 0.96), ("Specular IOR Level", 0.58), ("Coat Weight", 0.60), ("Coat Roughness", 0.015)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], bs.outputs["BSDF"], tr.outputs["BSDF"]), out.inputs["Surface"])
    bm_d = bmesh.new(); bmesh.ops.create_uvsphere(bm_d, u_segments=10, v_segments=8, radius=0.0012)
    for v in bm_d.verts: v.co.z *= 1.55
    for f in bm_d.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.normal_update()
    me_d = bpy.data.meshes.new("Mesh_V42_FizzDroplet"); me_d.materials.append(m_fizz); bm_d.to_mesh(me_d); bm_d.free()
    rng, drops, fps = random.Random(181278), [], float(getattr(C, "FPS", 60))
    for i in range(28):
        ob = bpy.data.objects.new(f"V42_P18_Can12_FizzMist_{i:02d}", me_d); ob.visible_shadow, ob.rotation_mode = False, "QUATERNION"; col.objects.link(ob)
        f_em, f_end = f_pop + rng.randint(0, 5), min(1322, f_pop + rng.randint(20, 35))
        ang, spr = rng.uniform(0.0, math.tau), rng.uniform(0.10, 0.55)
        vdir = (up_w * rng.uniform(0.75, 1.05) + (side_w * math.cos(ang) + fwd_w * math.sin(ang)) * spr + fwd_w * 0.25).normalized()
        v0, rad_sc, p0 = vdir * rng.uniform(0.28, 0.72), rng.uniform(0.55, 1.35), vent_w + (side_w * math.cos(ang) + fwd_w * math.sin(ang)) * rng.uniform(0.0, 0.004)
        for fr in sorted(set(range(f_em, f_end + 1, 3)) | {f_em, f_end}):
            t = (fr - f_em) / fps; ed = math.exp(-3.2 * t); p = p0 + v0 * ((1.0 - ed) / 3.2) + Vector((0.0, 0.0, -3.8 * t * t)); vt = v0 * ed + Vector((0.0, 0.0, -7.6 * t))
            fade = max(0.05, 1.0 - max(0.0, (fr - (f_end - 6)) / 6.0))
            ob.location, ob.rotation_quaternion, ob.scale = p, (vt.normalized().to_track_quat("Z", "Y") if vt.length > 1e-4 else up_w.to_track_quat("Z", "Y")), Vector((rad_sc * fade, rad_sc * fade, rad_sc * fade * (1.0 + 0.35 * min(1.5, vt.length))))
            for dp in ("location", "rotation_quaternion", "scale"): ob.keyframe_insert(dp, frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_em, f_end)], total_frames=tf); drops.append(ob)
    return {"tab": tab.name, "fizz_drops": len(drops), "max_fizz_frame": 1322}
