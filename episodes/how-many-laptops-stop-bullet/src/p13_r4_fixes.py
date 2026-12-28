"""p13_r4_fixes.py — S3-13 QA-R4 Surgical Polish: Barrel, Beat 1C Glare/Sync/Sparks, Rewind Fire Kill, f0482 Smoke & X-Ray (<=220L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p13_r4_beat6b as R4B6, p13_v4_fixes as FIX  # noqa: E402
import studio_animation as SA, studio_v5_episode_kit as V5KIT  # noqa: E402


def _fix_f0004_barrel_and_muzzle(gun_info: dict[str, Any]) -> dict[str, Any]:
    """Force ALL Glock barrel meshes to dark brushed titanium (Base Color luma<=0.06) & tame muzzle flash blow-out."""
    barrel_objs = [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in ("glockbarrel", "goldbarrelmuzzle", "spiralflutedbarrel"))]
    mats: dict[str, Any] = {}
    for mnm in ("Mat_V37_GoldTiN_Barrel", "Mat_V37_GoldTiN_SpiralRidge", "Mat_V37_GoldTiN_SpiralValley"):
        if (m := bpy.data.materials.get(mnm)) is not None: mats[m.name] = m
    for ob in barrel_objs:
        for sl in ob.material_slots:
            if sl.material and "recess" not in sl.material.name.lower(): mats[sl.material.name] = sl.material
    for m in mats.values():
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, ns, bmp, tan = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeTangent"))
        tan.direction_type, tan.axis = "RADIAL", "X"
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 320.0, 6.0, 0.58
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.05, 0.00012
        bs.inputs["Base Color"].default_value = (0.055, 0.058, 0.065, 1.0)
        bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.94, 0.30
        for k, v in (("Specular IOR Level", 0.50), ("Specular Tint", (0.14, 0.15, 0.17, 1.0)), ("Anisotropic", 0.42), ("Coat Weight", 0.0), ("Thin Film Thickness", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (tan.outputs["Tangent"], bs.inputs["Tangent"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
            nt.links.new(a, b)
    for c in bpy.data.collections:
        if "glockspeconly" in c.name.lower():
            for ob in barrel_objs:
                if ob.name in c.objects: c.objects.unlink(ob)
    if (lmf := gun_info.get("muzzle_light") or bpy.data.objects.get("Light_P13_MuzzleFlash")) is not None and lmf.data:
        lmf.visible_glossy = False
        for k, v in (("diffuse_factor", 0.02), ("specular_factor", 0.02)):
            if hasattr(lmf.data, k): setattr(lmf.data, k, v)
        V5KIT._cap_energy(lmf, 5.0, SA)
    return {"barrel_mats": len(mats), "barrel_objs": len(barrel_objs)}


def _build_spark_burst_r4(name: str, pos: tuple[float, float, float], fa: int, fp: int, fb: int, n_rays: int, n_drops: int, len_sc: float, col: Any, tf: int) -> bpy.types.Object:
    """Create feathered warm amber-gold spark burst spraying forward (+Y) & radially around bullet puncture."""
    mat = bpy.data.materials.get("Mat_P13_R4_WarmSpark")
    if mat is None:
        mat = bpy.data.materials.new("Mat_P13_R4_WarmSpark"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tc, sp, mx_c, em, tr, mx_s, lp, mx_sh = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
        mx_c.data_type, mx_c.clamp_factor = "RGBA", True
        mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (1.0, 0.24, 0.004, 1.0), (1.0, 0.64, 0.026, 1.0)
        em.inputs["Strength"].default_value = 12.0
        nt.links.new(tc.outputs["UV"], sp.inputs["Vector"]); nt.links.new(sp.outputs["X"], mx_c.inputs[0]); nt.links.new(mx_c.outputs[2], em.inputs["Color"])
        alf = FIX._mul(nt, FIX._ni_pow_and_bypass(nt, 1.5, None, out), FIX._mul(nt, FIX._mr(nt, sp.outputs["X"], 0.0, 0.22, 0.0, 1.0), FIX._mr(nt, sp.outputs["X"], 0.62, 1.0, 1.0, 0.0)))
        nt.links.new(alf, mx_s.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_s.inputs[1]); nt.links.new(em.outputs["Emission"], mx_s.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]); nt.links.new(mx_s.outputs["Shader"], mx_sh.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[2]); nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    def _tube(pts: list[tuple[Vector, float]]) -> None:
        rings = []
        for i, (pt, rr) in enumerate(pts):
            t_v = (pts[min(len(pts) - 1, i + 1)][0] - pts[max(0, i - 1)][0]).normalized()
            ua = t_v.cross(Vector((0, 0, 1)) if abs(t_v.z) < 0.85 else Vector((1, 0, 0))).normalized(); va = t_v.cross(ua).normalized()
            rings.append([bm.verts.new(pt + rr * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)])
        for i in range(len(rings) - 1):
            u0, u1 = i / float(len(rings) - 1), (i + 1) / float(len(rings) - 1)
            for j in range(6):
                j1 = (j + 1) % 6; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth = True
                for lp_, uv in zip(f.loops, ((u0, j / 6.0), (u1, j / 6.0), (u1, (j + 1) / 6.0), (u0, (j + 1) / 6.0))): lp_[uv_l].uv = uv
    for r in range(n_rays):
        h1, h2 = ((r * 37 + 13) % 19) / 18.0, ((r * 53 + 7) % 17) / 16.0
        ang, elev = 2.0 * math.pi * (r / float(n_rays)) + 0.25 * math.sin(r * 2.3), (h2 - 0.45) * 1.15
        dv = Vector((math.cos(ang) * (0.65 + 0.35 * h1), 0.55 + 0.50 * h2, math.sin(ang) * 0.72 + 0.22 * math.sin(elev))).normalized()
        ln, rs = (0.018 + 0.032 * h1) * len_sc, 0.00054 + 0.00022 * (r % 3)
        p0 = Vector((0.004 * math.cos(ang), 0.002 + 0.005 * h2, 0.004 * math.sin(ang)))
        _tube([(p0 + dv * (ln * u) + Vector((0, 0, -0.006 * u * u)), rs * rr) for u, rr in ((0.0, 0.12), (0.22, 1.0), (0.55, 0.78), (0.82, 0.38), (1.0, 0.05))])
    for d in range(n_drops):
        h1, h2 = ((d * 29 + 5) % 17) / 16.0, ((d * 43 + 3) % 13) / 12.0
        ang = 2.0 * math.pi * (d / float(max(1, n_drops))) + 0.4 * h2
        dv = Vector((math.cos(ang) * 0.85, 0.48 + 0.55 * h1, math.sin(ang) * 0.80)).normalized()
        pc, dl, rd = dv * ((0.014 + 0.036 * h1) * len_sc), 0.0036 + 0.0022 * (d % 2), 0.00064 + 0.00020 * (d % 2)
        _tube([(pc + dv * (t * dl), rd * rr) for t, rr in ((-0.5, 0.12), (-0.18, 0.95), (0.0, 1.0), (0.20, 0.85), (0.5, 0.12))])
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location, ob.visible_shadow = Vector(pos), False
    for a in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(ob, a): setattr(ob, a, False)
    col.objects.link(ob)
    for fr, sc in ((fa, 0.55), (fp, 1.15), (min(fb - 1, fp + 8), 0.82), (fb, 0.16)): ob.scale = Vector((sc, sc, sc)); ob.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); FIX.set_vis_clean(ob, [(fa, fb)], tf)
    return ob


def _fix_beat1c_lipo_cutaway_and_sync(col: Any, gun_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Kill diagonal peach glare on Li-Po pouches, calm copper heatpipe, & sync f0264/0372/0420 horizontal bullet + sparks."""
    tf = int(C.TOTAL_FRAMES)
    if (l_lamp := bpy.data.objects.get("L_P13_DeskLampWarm")) is not None:
        l_lamp.visible_glossy = False
        if l_lamp.data and hasattr(l_lamp.data, "specular_factor"): l_lamp.data.specular_factor = 0.0
    if (m_blb := bpy.data.materials.get("Mat_P13_DeskLampBulb")) is not None and m_blb.node_tree:
        ntb = m_blb.node_tree; out_b = next((x for x in ntb.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if out_b and out_b.inputs["Surface"].is_linked:
            src_b = out_b.inputs["Surface"].links[0].from_socket; ntb.links.remove(out_b.inputs["Surface"].links[0])
            lp, tr, mx = ntb.nodes.new("ShaderNodeLightPath"), ntb.nodes.new("ShaderNodeBsdfTransparent"), ntb.nodes.new("ShaderNodeMixShader")
            ntb.links.new(lp.outputs["Is Glossy Ray"], mx.inputs["Fac"]); ntb.links.new(src_b, mx.inputs[1]); ntb.links.new(tr.outputs["BSDF"], mx.inputs[2]); ntb.links.new(mx.outputs["Shader"], out_b.inputs["Surface"])
    if (l_hr := bpy.data.objects.get("L_P13_HeroRim")) is not None and l_hr.data:
        R4B6._set_fc(l_hr.data, "energy", [(1, 22.0), (198, 22.0), (199, 0.0), (468, 0.0), (469, 22.0), (1236, 22.0), (1237, 5.5), (tf, 5.5)])
        if hasattr(l_hr.data, "specular_factor"): l_hr.data.specular_factor = 0.45
    if (ml := bpy.data.materials.get("Mat_P13_LiPo_Foil")) is not None and ml.node_tree:
        nt = ml.node_tree
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            for lk in list(bs.inputs["Roughness"].links) + list(bs.inputs["Base Color"].links): nt.links.remove(lk)
            bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.025, 0.027, 0.032, 1.0), 0.04, 0.65
            for k, v in (("Specular IOR Level", 0.16), ("Coat Weight", 0.0), ("Anisotropic", 0.0), ("Diffuse Roughness", 0.65)):
                if k in bs.inputs: bs.inputs[k].default_value = v
    if (mc := bpy.data.materials.get("Mat_P13_CopperPipe")) is not None and mc.node_tree:
        nt = mc.node_tree
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            for lk in list(bs.inputs["Roughness"].links): nt.links.remove(lk)
            bs.inputs["Roughness"].default_value = 0.36
            for k, v in (("Coat Weight", 0.0), ("Specular Tint", (0.74, 0.42, 0.22, 1.0))):
                if k in bs.inputs: bs.inputs[k].default_value = v
    y_lap2 = 0.785
    if (lap2 := bpy.data.objects.get("P13_Shot1_Laptop2")) is not None: lap2.location.y = y_lap2
    if (bul := gun_info.get("bullet")) is not None and bul.animation_data and bul.animation_data.action:
        for fr in (260, 264, 300, 372, 420, 468):
            bul.scale = Vector((1.14, 1.14, 1.14)); bul.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    if (sl := bpy.data.objects.get("P13_LiPo_SliceTear")) is not None and sl.type == "MESH":
        dz_l = float(C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z))
        bm, ns_e = bmesh.new(), 32; c_sl = bm.verts.new((0.0, 0.0066, dz_l))
        _jg = lambda a: 1.0 + 0.18 * math.sin(5 * a + 0.3) + 0.14 * math.cos(9 * a - 0.5)
        r_in = [bm.verts.new((0.0052 * _jg(a) * math.cos(a), 0.00755, dz_l + 0.0056 * _jg(a) * math.sin(a))) for k in range(ns_e) for a in (2.0 * math.pi * k / ns_e,)]
        r_out = [bm.verts.new((0.0094 * _jg(a + 0.2) * math.cos(a), 0.00775, dz_l + 0.0098 * _jg(a + 0.2) * math.sin(a))) for k in range(ns_e) for a in (2.0 * math.pi * k / ns_e,)]
        for k in range(ns_e):
            kn = (k + 1) % ns_e
            for f, mi in ((bm.faces.new((c_sl, r_in[k], r_in[kn])), 2), (bm.faces.new((r_in[k], r_in[kn], r_out[kn], r_out[k])), 1)): f.material_index, f.smooth = mi, True
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0 + 0.25
            rows = [(bm.verts.new((rr * math.cos(ang - da), yy, dz_l + rr * math.sin(ang - da))), bm.verts.new((rr * math.cos(ang + da), yy, dz_l + rr * math.sin(ang + da)))) for yy, rr, da in ((0.0076, 0.0054, 0.28), (0.0094, 0.0076, 0.22), (0.0108, 0.0094, 0.10))]
            for i in range(len(rows) - 1): f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0])); f.material_index, f.smooth = (1 if i == 0 else 0), True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(sl.data); bm.free(); sl.data.update()
        sl.animation_data_clear()
        for fr, sc in ((1, 0.001), (258, 0.001), (264, 0.90), (270, 1.0), (608, 1.0), (610, 0.001)): sl.scale = Vector((sc, sc, sc)); sl.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(sl, "BEZIER", handle_type="AUTO_CLAMPED"); FIX.set_vis_clean(sl, [(260, 609)], tf)
    for dead in ("V4_P13_LiPoMacro_Core", "P13_LiPo_EmberGlow", "L_P13_V4_LiPoMacroFlare", "VFX_P13_ImpactSparks_Lap2", "VFX_P13_ImpactSparks_Batt"):
        if (ob := bpy.data.objects.get(dead)) is not None: ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
    sp_y = y_lap2 + 0.009
    s264 = _build_spark_burst_r4("VFX_R4_Lap2HitSparks", (0.0, sp_y, float(C.Z_LINE)), 261, 264, 286, 18, 14, 1.05, col, tf)
    s372 = _build_spark_burst_r4("VFX_R4_BattSliceSparks", (0.0, sp_y + 0.002, float(C.Z_LINE)), 364, 372, 398, 24, 18, 1.35, col, tf)
    s420 = _build_spark_burst_r4("VFX_R4_ExitSparks", (0.0, sp_y + 0.003, float(C.Z_LINE)), 408, 420, 468, 12, 10, 0.90, col, tf)
    return {"lap2_y": y_lap2, "sparks": [s264.name, s372.name, s420.name]}


def _fix_rewind_f0482_smoke_and_xray(col: Any, C: Any) -> dict[str, Any]:
    """Hide ALL fire meshes in rewind f610..740, add f0482 early smoke wisps, & darken X-Ray PCB/LiPo/ScorchedBore."""
    tf, hidden_fire = int(C.TOTAL_FRAMES), 0
    for ob in bpy.data.objects:
        low = ob.name.lower()
        if any(k in low for k in ("lipoflame", "lipofire", "lipomacro", "emberglow")):
            if "lipoflame" in low or "lipofire" in low: FIX.set_vis_clean(ob, [(516, 609)], tf)
            else: ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
            hidden_fire += 1
        elif any(k in low for k in ("liposmoke", "liposparkarc", "shortspark", "lipo_ventsmoke")):
            FIX.set_vis_clean(ob, [(472, 642)] if ("spark" in low or "vent" in low) else [(510, 642)], tf)
    e_rt = bpy.data.objects.new("VFX_R4_EarlySmokeRoot", None); e_rt.location = Vector((0.0, 0.790, float(C.Z_LAPTOP_TOP) + 0.015))
    e_rt.hide_render = e_rt.hide_viewport = True; col.objects.link(e_rt)
    m_es = R4B6.make_radial_smoke_mat("Mat_P13_R4_EarlySmoke", e_rt, [(470, 0.0), (478, 0.85), (484, 1.0), (540, 0.70), (565, 0.0)], [(472, 0.0), (565, -0.75)], max_a=0.30, pow_ni=3.0)
    for nm, loc, oz, rx, ry, rz, ph in (("VFX_R4_EarlySmoke_A", (-0.012, 0.004, 0.0), 0.11, 0.060, 0.055, 0.13, 0.4), ("VFX_R4_EarlySmoke_B", (0.022, 0.010, 0.0), 0.17, 0.078, 0.070, 0.17, 2.2)):
        wo = FIX._make_plume_mesh(nm, oz, rx, ry, rz, 0.30, ph, m_es, col, e_rt); wo.location = Vector(loc)
        for fr, s in ((472, 0.30), (482, 0.92), (528, 1.18), (565, 1.30)): wo.scale = Vector((s, s, s)); wo.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(wo, "BEZIER", handle_type="AUTO_CLAMPED"); FIX.set_vis_clean(wo, [(472, 565)], tf)

    # Beat 4B X-Ray: Deep matte emerald-charcoal PCB, matte dark charcoal Li-Po foil, carbon-soot scorched bore + micro-embers
    if (mp := bpy.data.materials.get("Mat_P13_XRay_EmeraldPCB")) is not None and mp.node_tree:
        for nd in mp.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.0, 0.62
                for k, v in (("Specular IOR Level", 0.14), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.65)):
                    if k in nd.inputs: nd.inputs[k].default_value = v
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.008, 0.030, 0.014, 1.0), (0.18, 0.09, 0.03, 1.0)
    if (mb := bpy.data.materials.get("Mat_P13_XRay_LiPoFoil")) is not None and mb.node_tree:
        for nd in mb.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.0, 0.68
                for k, v in (("Specular IOR Level", 0.12), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.72)):
                    if k in nd.inputs: nd.inputs[k].default_value = v
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.014, 0.016, 0.020, 1.0), (0.005, 0.006, 0.008, 1.0)
    if (ms := bpy.data.materials.get("Mat_P13_XRay_ShearedBore")) is not None and ms.node_tree:
        for nd in ms.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Metallic"].default_value = 0.0
                for k, v in (("Specular IOR Level", 0.16), ("Diffuse Roughness", 0.78), ("Emission Color", (1.0, 0.26, 0.006, 1.0))):
                    if k in nd.inputs: nd.inputs[k].default_value = v
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                if not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                    nd.inputs[6].default_value, nd.inputs[7].default_value = (0.024, 0.026, 0.030, 1.0), (0.052, 0.056, 0.064, 1.0)
                elif nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = (0.009, 0.010, 0.012, 1.0)
            elif nd.type == "TEX_VORONOI": nd.inputs["Scale"].default_value = 235.0
            elif nd.type == "MAP_RANGE":
                t0, t1, f1 = float(nd.inputs["To Min"].default_value), float(nd.inputs["To Max"].default_value), float(nd.inputs["From Max"].default_value)
                if abs(t0 - 0.34) < 0.05 and abs(t1 - 0.64) < 0.05: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.78, 0.88
                elif abs(f1 - 0.016) < 0.003: nd.inputs["From Max"].default_value = 0.048
                elif abs(f1 - 0.15) < 0.02: nd.inputs["From Max"].default_value = 0.13
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and abs(float(nd.inputs[1].default_value) - 4.4) < 0.5:
                nd.inputs[1].default_value = 5.5
    return {"hidden_fire": hidden_fire}


def apply_p13_r4_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any], pack_fx: dict[str, Any]) -> dict[str, Any]:
    """Master S3-13 QA-R4 surgical fix pass (called after V5 lighting lock & before PBR hygiene sanitizer)."""
    return {
        "barrel": _fix_f0004_barrel_and_muzzle(ctx["gun"]),
        "beat1c": _fix_beat1c_lipo_cutaway_and_sync(col, ctx["gun"], C),
        "rewind_xray": _fix_rewind_f0482_smoke_and_xray(col, C),
        "beat6b": R4B6.fix_beat6b_and_skin(scene, col, C, ctx, pack_fx),
    }
