"""p18_v5q2_env_gun.py — S3-18 V5Q2 Beat 1B Key/Muzzle/Cable, Longitudinal Wood UVs, Foliage & Mach Cone (<=265L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_patio_env as PENV, p18_v5_soda_vfx as V5SD, studio_animation as SA  # noqa: E402

def _rekey_const(id_blk: Any, prop: str, keys: tuple[tuple[int, float], ...]) -> None:
    ad = getattr(id_blk, "animation_data", None)
    if ad and ad.action:
        for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
            if fc.data_path == prop:
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
    for fr, val in keys: setattr(id_blk, prop, float(val)); id_blk.keyframe_insert(prop, frame=int(fr))
    SA.set_fcurve_interp(id_blk, "CONSTANT", data_paths=(prop,))



def _trim_beat1b_face_key_and_polish_gun(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Trim Beat 1B frontal face key ~30%, enrich f004 amber-gold muzzle core & seat RansomRest trigger cable cleanly."""
    f1b0, f1b1, f6b = int(C.BEATS["1B_TWELVE_CANS_LINEUP"][0]), int(C.BEATS["1B_TWELVE_CANS_LINEUP"][1]), int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0])
    for lnm, keys in (
        ("L_P18_WarmPatioFill", ((1, 13.0), (f1b0 - 1, 13.0), (f1b0, 3.8), (f1b1, 3.8), (f1b1 + 1, 13.0), (f6b - 1, 13.0), (f6b, 2.2), (tf, 2.2))),
        ("L_P18_SkyFill", ((1, 30.0), (f1b0 - 1, 30.0), (f1b0, 19.5), (f1b1, 19.5), (f1b1 + 1, 30.0), (f6b - 1, 30.0), (f6b, 8.5), (tf, 8.5))),
        ("L_P18_SunKey", ((1, 2.85), (f1b0 - 1, 2.85), (f1b0, 2.02), (f1b1, 2.02), (f1b1 + 1, 2.85), (tf, 2.85))),
        ("L_P18_HeroRim", ((1, 36.0), (f1b0 - 1, 36.0), (f1b0, 22.0), (f1b1, 22.0), (f1b1 + 1, 36.0), (tf, 36.0))),
    ):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data: _rekey_const(lo.data, "energy", keys)
    # Enrich f004 molten amber-gold muzzle core & jet (soot_cut ~0.44, zero pale cream washout, soft organic tip!)
    muz_upd = 0
    for mnm, s0, s1, c0, c1, soot in (
        ("Mat_P18_MuzzleCore", 7.8, 11.8, (1.0, 0.24, 0.004, 1.0), (1.0, 0.58, 0.022, 1.0), 0.44),
        ("Mat_P18_MuzzleJet", 6.2, 9.6, (1.0, 0.20, 0.003, 1.0), (1.0, 0.52, 0.018, 1.0), 0.45),
    ):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes or not m.node_tree: continue
        for nd in m.node_tree.nodes:
            if nd.type == "VALTORGB":
                els = nd.color_ramp.elements
                els[0].position, els[0].color = soot, c0
                if len(els) >= 3:
                    els[1].position, els[1].color = 0.5 * (soot + 0.74), (1.0, 0.38, 0.008, 1.0)
                els[-1].position, els[-1].color = 0.74, c1
            elif nd.type == "MAP_RANGE" and float(nd.inputs["To Max"].default_value) >= 7.0:
                nd.inputs["From Min"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = soot, s0, s1
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 1.0) < 0.05 and float(nd.inputs["From Min"].default_value) >= 0.30:
                nd.inputs["From Min"].default_value = soot
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Min"].default_value) - 1.0) < 0.05 and float(nd.inputs["To Max"].default_value) <= 0.30:
                nd.inputs["From Min"].default_value = min(float(nd.inputs["From Min"].default_value), 0.032)
                nd.inputs["From Max"].default_value = min(float(nd.inputs["From Max"].default_value), 0.058)
        muz_upd += 1
    if (mj := bpy.data.objects.get("VFX_P18_MuzzleJet")) is not None and mj.type == "MESH" and mj.data:
        for v in mj.data.vertices:
            y = float(v.co.y)
            if y > 0.042:
                u = min(1.0, (y - 0.042) / 0.036)
                ang = math.atan2(float(v.co.z), float(v.co.x))
                blunt = 1.0 + 0.38 * u * (1.0 + 0.25 * math.sin(3.0 * ang + 1.1))
                v.co.x *= blunt; v.co.z *= blunt
                v.co.y = 0.042 + (y - 0.042) * (0.76 - 0.14 * u) + 0.0028 * math.cos(4.0 * ang) * u
        mj.data.update()
    # Seat RansomRest trigger cable cleanly into base ferrule (zero recoil gap)
    cable_fixed = False
    if (th := bpy.data.objects.get("V4_RansomRest_TrigHook")) is not None and th.type == "MESH" and th.data:
        min_z = min((float(v.co.z) for v in th.data.vertices), default=0.0)
        for v in th.data.vertices:
            if float(v.co.z) <= min_z + 0.003: v.co.z -= 0.014
        th.data.update(); cable_fixed = True
    if (rb := bpy.data.objects.get("V4_RansomRest_Base")) is not None:
        if (old := bpy.data.objects.get("P18_V5Q2_RestCableCollar")) is not None: bpy.data.objects.remove(old, do_unlink=True)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.0044, radius2=0.0034, depth=0.024, matrix=Matrix.Translation((-0.020, -0.017, -0.005)))
        for f in bm.faces: f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new("Mesh_V5Q2_RestCableCollar")
        me.materials.append(bpy.data.materials.get("Mat_P18_BenchHardware") or (rb.data.materials[0] if rb.data and rb.data.materials else bpy.data.materials.new("Mat_V5Q2_Collar")))
        bm.to_mesh(me); bm.free(); co = bpy.data.objects.new("P18_V5Q2_RestCableCollar", me)
        co.parent, co.matrix_parent_inverse = rb, Matrix.Identity(4); col.objects.link(co)
        SA.keyframe_visibility(co, [(1, int(C.BEATS["3_BULLET_CAM_ENTRY"][1]))], total_frames=tf)
        if (ll_g := bpy.data.collections.get("LL_P18_GunOnly")) is not None and co.name not in ll_g.objects: ll_g.objects.link(co)
    return {"muzzle_mats": muz_upd, "cable_seated": cable_fixed}


def _assign_longitudinal_wood_uvs(ob: Any, u_sc: float = 1.65, v_sc: float = 0.56) -> bool:
    """Assign per-island longitudinal box UVs (longest timber axis -> V grain direction, zero rotated fence-slat stripes!)."""
    if ob is None or ob.type != "MESH" or not ob.data or not len(ob.data.vertices): return False
    bm = bmesh.new(); bm.from_mesh(ob.data); uv_lay = bm.loops.layers.uv.verify()
    vis_v: set[int] = set(); bm.verts.index_update()
    for v0 in bm.verts:
        if v0.index in vis_v: continue
        stack, isl_v, isl_f = [v0], [], set()
        vis_v.add(v0.index)
        while stack:
            cv = stack.pop(); isl_v.append(cv)
            for f in cv.link_faces: isl_f.add(f)
            for e in cv.link_edges:
                ov = e.other_vert(cv)
                if ov.index not in vis_v: vis_v.add(ov.index); stack.append(ov)
        if not isl_f: continue
        xs, ys, zs = [v.co.x for v in isl_v], [v.co.y for v in isl_v], [v.co.z for v in isl_v]
        spans = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        ax_v = max(range(3), key=lambda i: spans[i])
        oth = [i for i in range(3) if i != ax_v]
        rng = random.Random(int(round((min(xs) + min(ys) * 3.1 + min(zs) * 7.3) * 1000.0)) & 0xFFFF)
        ou, ov = rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)
        for f in isl_f:
            fn = f.normal; ax_u = oth[0] if abs(fn[oth[0]]) < abs(fn[oth[1]]) else oth[1]
            for lp in f.loops:
                c = lp.vert.co; lp[uv_lay].uv = (float(c[ax_u]) * u_sc + ou, float(c[ax_v]) * v_sc + ov)
    bm.to_mesh(ob.data); bm.free(); ob.data.update(); return True


def _build_uv_timber_mat(name: str, aids: tuple[str, ...], tint: tuple[float, float, float, float], r_rng: tuple[float, float], diff_r: float, norm_s: float, env_root: Any, C: Any, add_puddles: bool = False) -> Any:
    """Continuous-grain UV timber PBR (zero cross-cut planks) + optional glossy spilled-cola tabletop puddles."""
    maps = PENV.resolve_pbr_maps(aids, fallback_ids=("wood_table_001", "oak_veneer_01"), source="ph", res="2k", drop_metallic=True)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, ao, mx_ao = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMix")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.085
    mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.48
    def _im(k: str, nc: bool) -> Any | None:
        if k not in maps: return None
        im = bpy.data.images.load(str(maps[k]), check_existing=True); im.colorspace_settings.name = "Non-Color" if nc else "sRGB"
        try: im.pack()
        except Exception: pass
        t = n("ShaderNodeTexImage"); t.image, t.interpolation = im, "Cubic"; nt.links.new(tc.outputs["UV"], t.inputs["Vector"]); return t.outputs["Color"]
    if (alb := _im("albedo", False)) is not None:
        mt = n("ShaderNodeMix"); mt.data_type, mt.blend_type, mt.clamp_factor, mt.inputs[0].default_value, mt.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, tint
        nt.links.new(alb, mt.inputs[6]); nt.links.new(mt.outputs[2], mx_ao.inputs[6])
    else: mx_ao.inputs[6].default_value = (tint[0] * 0.42, tint[1] * 0.34, tint[2] * 0.24, 1.0)
    nt.links.new(ao.outputs["Color"], mx_ao.inputs[7]); base_c = mx_ao.outputs[2]
    r_src: Any = 0.5 * (r_rng[0] + r_rng[1])
    if (rg := _im("roughness", True)) is not None:
        bw = n("ShaderNodeRGBToBW"); nt.links.new(rg, bw.inputs["Color"]); r_src = V5SD._mr(nt, bw.outputs["Val"], 0.12, 0.88, r_rng[0], r_rng[1])
    if (nm := _im("normal", True)) is not None:
        nmap = n("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = norm_s; nt.links.new(nm, nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bs.inputs["Normal"])
    for k, v in (("Metallic", 0.0), ("Specular IOR Level", 0.40), ("Diffuse Roughness", diff_r)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    if add_puddles:
        tco, sep, ax, pn, pn2, wv = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeValue"))
        tco.object, ax.operation = env_root, "ABSOLUTE"
        pn.inputs["Scale"].default_value, pn.inputs["Detail"].default_value, pn.inputs["Distortion"].default_value = 6.2, 6.0, 0.65
        pn2.inputs["Scale"].default_value, pn2.inputs["Detail"].default_value = 18.0, 4.0
        nt.links.new(tco.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["X"], ax.inputs[0])
        nt.links.new(tco.outputs["Object"], pn.inputs["Vector"]); nt.links.new(tco.outputs["Object"], pn2.inputs["Vector"])
        zt, ev, tf = float(C.Z_TABLE_TOP), C.EV, int(C.TOTAL_FRAMES)
        m_box = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, ax.outputs["Value"], 0.14, 0.38, 1.0, 0.0), V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, sep.outputs["Y"], -0.18, -0.04, 0.0, 1.0), V5SD._mr(nt, sep.outputs["Y"], 0.72, 0.90, 1.0, 0.0), True), True)
        m_top = V5SD._mr(nt, sep.outputs["Z"], zt - 0.008, zt - 0.001, 0.0, 1.0)
        p_raw = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, pn.outputs["Fac"], 0.32, 0.56, 0.0, 1.0), V5SD._mr(nt, pn2.outputs["Fac"], 0.18, 0.72, 0.55, 1.0), True)
        for fr, val in ((1, 0.0), (int(ev["can1_hit"]), 0.0), (int(ev["can1_hit"]) + 42, 0.65), (int(ev["can_burst_start"]) + 45, 1.0), (int(ev["rewind_start"]), 1.0), (int(ev["rewind_end"]), 0.0), (int(ev["can1_reentry"]), 0.08), (int(ev["can1_reentry"]) + 42, 0.85), (tf, 0.85)):
            wv.outputs[0].default_value = float(val); wv.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        w_m = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "MULTIPLY", m_box, m_top, True), V5SD._mm(nt, "MULTIPLY", p_raw, wv.outputs[0], True), True)
        wcol = n("ShaderNodeMix"); wcol.data_type, wcol.blend_type, wcol.clamp_factor, wcol.inputs[7].default_value = "RGBA", "MULTIPLY", True, (0.20, 0.085, 0.028, 1.0)
        nt.links.new(w_m, wcol.inputs[0]); nt.links.new(base_c, wcol.inputs[6]); nt.links.new(wcol.outputs[2], bs.inputs["Base Color"])
        nt.links.new(V5SD._mix_f(nt, w_m, r_src, 0.024), bs.inputs["Roughness"])
        if "Coat Weight" in bs.inputs: nt.links.new(V5SD._mm(nt, "MULTIPLY", w_m, 1.0, True), bs.inputs["Coat Weight"])
        if "Coat Roughness" in bs.inputs: bs.inputs["Coat Roughness"].default_value = 0.014
        if "Coat IOR" in bs.inputs: bs.inputs["Coat IOR"].default_value = 1.333
    else:
        nt.links.new(base_c, bs.inputs["Base Color"])
        if hasattr(r_src, "node"): nt.links.new(r_src, bs.inputs["Roughness"])
        else: bs.inputs["Roughness"].default_value = r_src
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return mat


def _rebuild_botanical_fg_foliage(scene: Any, col: Any, C: Any, tf: int) -> int:
    """Remove intruding upper-left Beat 1B foliage slab completely & pull Beat 6B edge sprig far back into subtle dark corner."""
    cam = getattr(scene, "camera", None)
    if cam is None: return 0
    for nm in ("V5_P18_FG_Foliage1B", "V5_P18_FG_Foliage6B"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    m_lf = bpy.data.materials.get("Mat_V5Q2_BotanicalFGLeaf") or bpy.data.materials.new("Mat_V5Q2_BotanicalFGLeaf")
    m_lf.use_nodes = True; nt = m_lf.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, trl, mx, tc, ns = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeTexCoord", "ShaderNodeTexNoise"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 34.0, 5.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mc = n("ShaderNodeMix"); mc.data_type, mc.clamp_factor = "RGBA", True
    mc.inputs[6].default_value, mc.inputs[7].default_value = (0.018, 0.056, 0.012, 1.0), (0.036, 0.092, 0.020, 1.0)
    nt.links.new(ns.outputs["Fac"], mc.inputs[0]); nt.links.new(mc.outputs[2], bs.inputs["Base Color"])
    for k, v in (("Metallic", 0.0), ("Roughness", 0.52), ("Diffuse Roughness", 0.68), ("Specular IOR Level", 0.30)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    trl.inputs["Color"].default_value, mx.inputs["Fac"].default_value = (0.05, 0.12, 0.02, 1.0), 0.14
    nt.links.new(bs.outputs["BSDF"], mx.inputs[1]); nt.links.new(trl.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    # Beat 1B foliage intentionally omitted (clean architectural cedar pergola framing, ZERO lime-green upper-left slab!)
    bm, rng = bmesh.new(), random.Random(1851)
    sc_g, x0, y0 = 0.28, -0.118, 0.125
    for k in range(10):
        u = k / 9.0; ang = (0.55 if k % 2 == 0 else -0.65) + rng.uniform(-0.20, 0.20)
        base = Vector((x0 + 0.012 * sc_g * math.sin(u * 2.4), y0 + (0.065 - 0.115 * u) * sc_g, -0.455 + 0.010 * sc_g * math.cos(u * 3.1)))
        ln, wid = rng.uniform(0.026, 0.042) * sc_g, rng.uniform(0.009, 0.014) * sc_g
        rm = Euler((rng.uniform(-0.24, 0.24), rng.uniform(-0.20, 0.20), ang), "XYZ").to_matrix().to_4x4()
        rows = [[bm.verts.new(base + (rm @ Vector(((iu / 5.0) * ln, s * wid * math.sin(math.pi * ((iu / 5.0) ** 0.78)), -0.005 * sc_g * ((iu / 5.0) ** 2.0) + 0.0018 * sc_g * (s * s))))) for s in (-1.0, 0.0, 1.0)] for iu in range(6)]
        for iu in range(5):
            for j in range(2): bm.faces.new((rows[iu][j], rows[iu][j + 1], rows[iu + 1][j + 1], rows[iu + 1][j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_V5_P18_FG_Foliage6B_V5Q3"); me.materials.append(m_lf); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("V5_P18_FG_Foliage6B", me); ob.parent, ob.matrix_parent_inverse = cam, Matrix.Identity(4)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; col.objects.link(ob)
    SA.keyframe_visibility(ob, [C.BEATS["6B_DRENCHED_HERO_PAYOFF"]], total_frames=tf)
    return 1


def _upgrade_mach_cone(C: Any, tf: int) -> bool:
    """Ultra-feathered Mach heat-shimmer cone (alpha<=0.10, abs(N.I)^2.3 edge fade -> ZERO frosted-grey hard lower line at f030!)."""
    mach = bpy.data.objects.get("VFX_P18_MachCone")
    if mach is None or mach.type != "MESH" or not mach.data: return False
    y_fr, y_bk, r0, r1 = -0.013, -0.068, 0.0054, 0.0195
    bm, nu, nv = bmesh.new(), 20, 64
    rgs = [[bm.verts.new((SA.lerp(r0, r1, (iu / float(nu - 1)) ** 0.88) * math.cos(math.tau * j / nv), SA.lerp(y_fr, y_bk, iu / float(nu - 1)), SA.lerp(r0, r1, (iu / float(nu - 1)) ** 0.88) * math.sin(math.tau * j / nv))) for j in range(nv)] for iu in range(nu)]
    for iu in range(nu - 1):
        for j in range(nv): bm.faces.new((rgs[iu][j], rgs[iu][(j + 1) % nv], rgs[iu + 1][(j + 1) % nv], rgs[iu + 1][j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    bm.to_mesh(mach.data); bm.free(); mach.data.update()
    m = mach.data.materials[0] if len(mach.data.materials) else bpy.data.materials.new("Mat_P18_MachCone_V5Q2")
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tr, gl, em, lp, geo, dot, tc, sep, ns, gate = (n(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlass", "ShaderNodeEmission",
        "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexCoord",
        "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeValue",
    ))
    tc.object, dot.operation = mach, "DOT_PRODUCT"; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 38.0, 4.0
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    # Grazing-vanishing edge feather: |N.I|^2.4 vanishes smoothly to 0.0 at silhouette rim (kills frosted-grey lower line!)
    abs_ni = V5SD._mm(nt, "MAXIMUM", V5SD._mm(nt, "ABSOLUTE", dot.outputs["Value"], True), 1e-4)
    rim = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "POWER", abs_ni, 2.4, True), V5SD._mm(nt, "SUBTRACT", 1.0, V5SD._mm(nt, "MULTIPLY", abs_ni, 0.45, True), True), True)
    ax = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, sep.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), V5SD._mr(nt, sep.outputs["Y"], y_bk, y_fr - 0.018, 0.0, 1.0), True)
    f_s1, f_s2, f_re = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]), int(C.EV["can1_reentry"])
    for fr, gv in ((1, 0.0), (f_s1 + 5, 0.0), (f_s1 + 9, 1.0), (84, 1.0), (85, 0.0), (f_s2 + 8, 0.0), (f_s2 + 12, 0.55), (f_re - 4, 0.55), (f_re, 0.0), (tf, 0.0)):
        gate.outputs[0].default_value = float(gv); gate.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    alpha = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "MULTIPLY", rim, ax, True), V5SD._mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.45, 1.0), True), V5SD._mm(nt, "MULTIPLY", gate.outputs[0], 0.115, True), True)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.98, 0.99, 1.0, 1.0), 0.012, 1.028
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.96, 0.98, 1.0, 1.0), 0.65
    sh_body = V5SD._mix_sh(nt, 0.20, gl.outputs["BSDF"], em.outputs["Emission"])
    cam_only = V5SD._mm(nt, "MULTIPLY", alpha, lp.outputs["Is Camera Ray"], True)
    nt.links.new(V5SD._mix_sh(nt, lp.outputs["Is Shadow Ray"], V5SD._mix_sh(nt, cam_only, tr.outputs["BSDF"], sh_body), tr.outputs["BSDF"]), out.inputs["Surface"])
    return True



def apply_p18_v5q2_env_and_gun(scene: Any, col: Any, env_root: Any, C: Any, tf: int) -> dict[str, Any]:
    """Apply V5Q2 Beat 1B face-key trim, muzzle/cable polish, longitudinal wood UVs, wet tabletop, foliage & Mach cone."""
    st_gun = _trim_beat1b_face_key_and_polish_gun(col, C, tf)
    m_perg = _build_uv_timber_mat("Mat_V5Q2_PergolaTimber", ("wood_cabinet_worn_long", "oak_veneer_01", "wood_table_001"), (0.76, 0.56, 0.38, 1.0), (0.60, 0.82), 0.72, 0.65, env_root, C, add_puddles=False)
    m_bench = _build_uv_timber_mat("Mat_V5Q2_BenchTimber", ("wood_table_001", "oak_veneer_01", "wood_cabinet_worn_long"), (0.78, 0.58, 0.38, 1.0), (0.48, 0.76), 0.62, 0.80, env_root, C, add_puddles=True)
    uv_fixed = 0
    if (pg := bpy.data.objects.get("Env_V5_CedarPergola")) is not None and _assign_longitudinal_wood_uvs(pg, 1.85, 0.48):
        if len(pg.data.materials): pg.data.materials[0] = m_perg
        else: pg.data.materials.append(m_perg)
        uv_fixed += 1
    for ob in list(bpy.data.objects):
        if ob.type != "MESH" or not ob.data: continue
        if ob.name.startswith(("Env_P18_BenchPlank", "Env_P18_BenchApron", "Env_P18_BenchRailStretch", "Env_P18_BenchLowerShelf", "Env_P18_BenchLeg", "Env_P18_BenchCleatMid")) or ob.name == "Env_P18_PlanterCap":
            if _assign_longitudinal_wood_uvs(ob, 2.20, 0.75):
                if len(ob.data.materials): ob.data.materials[0] = m_bench
                else: ob.data.materials.append(m_bench)
                uv_fixed += 1
    fol_n = _rebuild_botanical_fg_foliage(scene, col, C, tf)
    mach_ok = _upgrade_mach_cone(C, tf)
    return {"gun_lit": st_gun, "wood_uvs": uv_fixed, "fg_foliage": fol_n, "mach_upgraded": mach_ok}
