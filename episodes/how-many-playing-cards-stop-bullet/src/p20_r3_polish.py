"""p20_r3_polish.py — S3-20 Playing Cards QA-R3 Polish: 4 Tie-Rods, Brushed Steel, Shot 2 Fire/Sparks/Slipstream, X-Ray Fibers/Dust, Exit Rim, Beat 1C-b Confetti & RB Audit (<= 330L)."""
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


def _mm(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
    for i, v in enumerate((a, b)):
        if v is not None: (nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", float(v)))
    return nd.outputs["Value"]


def _mr(nt: Any, v: Any, f0: float, f1: float, t0: float, t1: float, sm: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if sm else "LINEAR")
    for k, val in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(val)
    nt.links.new(v, nd.inputs["Value"]); return nd.outputs["Result"]


def _mc(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor, nd.clamp_result = dt, True, True
    if dt == "RGBA": nd.blend_type = blend
    (nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac)))
    i0, i1, io = (6, 7, 2) if dt == "RGBA" else (2, 3, 0)
    for idx, val in ((i0, a), (i1, b)):
        (nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", val if dt == "RGBA" else float(val)))
    return nd.outputs[io]


def _set_mblur(o: Any, on: bool) -> None:
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = on


def _add_clamp_tie_rods(col: Any, C: Any) -> dict[str, Any]:
    """4 vertical threaded steel tie-rods with brass flange washers & top/bottom hex nuts visibly linking upper jaw to lower base."""
    if (old := bpy.data.objects.get("P20_R3_ClampTieRods")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    clamp_root, zl, hh, tf = bpy.data.objects.get("P20_ClampStack_Root"), float(C.Z_LINE), float(C.CARD_HALF_Z), int(C.TOTAL_FRAMES)
    z_bot_out, z_bot_in, z_top_in, z_top_out = zl - hh - 0.026, zl - hh, zl + hh + 0.002, zl + hh + 0.028
    rod_xys, bm = ((-0.042, 0.496), (0.034, 0.496), (-0.042, 0.704), (0.034, 0.704)), bmesh.new()
    for rx, ry in rod_xys:
        z_rod0, z_rod1 = z_bot_out - 0.014, z_top_out + 0.017
        for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0056, radius2=0.0056, depth=(z_rod1 - z_rod0), matrix=Matrix.Translation((rx, ry, 0.5 * (z_rod0 + z_rod1))))["verts"]:
            for f in v.link_faces: f.material_index, f.smooth = 0, (abs(f.normal.z) < 0.85)
        for zt_base in (z_top_in - 0.016, z_bot_in + 0.005):
            for k in range(5):
                for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.0063, radius2=0.0063, depth=0.0012, matrix=Matrix.Translation((rx, ry, zt_base + k * 0.0026)))["verts"]:
                    for f in v.link_faces: f.material_index, f.smooth = 0, True
        for zw in (z_top_out + 0.0016, z_bot_out - 0.0016):
            for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0108, radius2=0.0102, depth=0.0032, matrix=Matrix.Translation((rx, ry, zw)))["verts"]:
                for f in v.link_faces: f.material_index, f.smooth = 1, (abs(f.normal.z) < 0.85)
        for zn in (z_top_out + 0.0078, z_bot_out - 0.0078):
            for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0104, radius2=0.0098, depth=0.0092, matrix=Matrix.Translation((rx, ry, zn)) @ Matrix.Rotation(math.radians(15.0), 4, "Z"))["verts"]:
                for f in v.link_faces: f.material_index, f.smooth = 0, False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_P20_R3_ClampTieRods")
    me.materials.append(bpy.data.materials.get("P20_Clamp_Steel") or bpy.data.materials.new("P20_Clamp_Steel"))
    me.materials.append(bpy.data.materials.get("P20_Clamp_Brass") or bpy.data.materials.new("P20_Clamp_Brass"))
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("P20_R3_ClampTieRods", me); ob.parent = clamp_root; col.objects.link(ob); _set_mblur(ob, False)
    SA.keyframe_visibility(ob, [(int(C.BEATS["3_EIGHT_DECK_CLAMP"][0]), int(C.BEATS["6A_HERO_RELIEF"][1]))], total_frames=tf)
    return {"tie_rods_obj": ob.name, "rod_count": len(rod_xys)}


def _upgrade_brushed_steel_clean() -> int:
    """Replace blotchy Perlin clouds & green-felt oil-coat bevel slabs on clamp steel with crisp directional CNC brushed steel."""
    ref, n_up = bpy.data.objects.get("P20_ClampStack_Root"), 0
    for nm, c0, c1, r_rng, aniso in (("P20_Clamp_Steel", (0.34, 0.36, 0.39, 1.0), (0.52, 0.54, 0.58, 1.0), (0.23, 0.31), 0.56), ("P20_Clamp_DarkSteel", (0.14, 0.155, 0.175, 1.0), (0.25, 0.27, 0.30, 1.0), (0.27, 0.35), 0.48)):
        if (mat := bpy.data.materials.get(nm)) is None: continue
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, mp, ns, ns2, ao, tg, bmp, bev = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeTangent", "ShaderNodeBump", "ShaderNodeBevel"))
        if ref is not None: tc.object = ref
        mp.inputs["Scale"].default_value = (56.0, 2.2, 56.0)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 18.0, 9.0, 0.64
        ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value = 95.0, 6.0, 0.58
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, False, 0.028
        tg.direction_type, tg.axis = "RADIAL", "Y"; bev.samples, bev.inputs["Radius"].default_value = 4, 0.0007
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.065, 0.00014
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns2.inputs["Vector"])
        streak = _mm(nt, "ADD", _mm(nt, "MULTIPLY", ns.outputs["Fac"], 0.68), _mm(nt, "MULTIPLY", ns2.outputs["Fac"], 0.32), True)
        base_c = _mc(nt, "RGBA", 1.0, _mc(nt, "RGBA", streak, c0, c1), _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.62, 1.0), "MULTIPLY")
        nt.links.new(base_c, bs.inputs["Base Color"]); nt.links.new(_mr(nt, streak, 0.15, 0.85, r_rng[0], r_rng[1]), bs.inputs["Roughness"])
        nt.links.new(streak, bmp.inputs["Height"]); nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        bs.inputs["Metallic"].default_value = 1.0
        for k, val in (("Anisotropic", float(aniso)), ("Coat Weight", 0.0), ("Specular IOR Level", 0.50), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = val
        if "Tangent" in bs.inputs: nt.links.new(tg.outputs["Tangent"], bs.inputs["Tangent"])
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); n_up += 1
    return n_up


def _boost_shot2_fireball_sparks_and_slipstream(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """18 Shot-2 ember sparks, tamed barrel tip bounce & Shot-2 slipstream (Shot-2 fireball shader handled cleanly in p20_r4_fixes)."""
    _ = scene
    f_s2, f_ent, tf = int(C.EV["shot2_fire"]), int(C.EV["stack_entry"]), int(C.TOTAL_FRAMES)
    muz, trk = bpy.data.objects.get("VFX_P20_MuzzleRoot"), bpy.data.objects.get("VFX_P20_BulletTrackRoot")
    for fnm in ("VFX_P20_MuzzleCore", "VFX_P20_MuzzleJet", "VFX_P20_MuzzleSideFlare"):
        if (fo := bpy.data.objects.get(fnm)) is not None and fo.animation_data and fo.animation_data.action:
            for fc in SA.iter_action_fcurves(fo.animation_data.action, getattr(fo.animation_data, "action_slot", None)):
                if fc.data_path == "scale": [setattr(kp.co, "y", kp.co.y * (1.24 if fc.array_index == 1 else 1.18)) for kp in fc.keyframe_points if f_s2 <= kp.co.x <= f_s2 + 4]; fc.update()
    if (ml := bpy.data.objects.get("Light_P20_MuzzleFlash")) is not None and ml.data:
        ml.visible_glossy = False
        if hasattr(ml, "visible_volume_scatter"): ml.visible_volume_scatter = False
        if ml.data.animation_data and ml.data.animation_data.action:
            for fc in SA.iter_action_fcurves(ml.data.animation_data.action, getattr(ml.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy": [setattr(kp.co, "y", kp.co.y * 0.42) for kp in fc.keyframe_points if f_s2 <= kp.co.x <= f_s2 + 5]; fc.update()
    for nm in ("L_P20_R3_Shot2Bounce", "VFX_P20_R3_Shot2Sparks", "VFX_P20_R3_Shot2Slipstream"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    if muz is not None:
        ld_b = bpy.data.lights.new("L_P20_R3_Shot2Bounce_Data", type="POINT"); ld_b.color, ld_b.shadow_soft_size, ld_b.energy = (1.0, 1.0, 1.0), 0.085, 0.0
        if hasattr(ld_b, "use_temperature"): ld_b.use_temperature, ld_b.temperature = True, 2500.0
        lb = bpy.data.objects.new("L_P20_R3_Shot2Bounce", ld_b); lb.parent, lb.location, lb.visible_camera, lb.visible_glossy = muz, Vector((0.028, 0.105, -0.010)), False, False
        if hasattr(lb, "visible_volume_scatter"): lb.visible_volume_scatter = False
        col.objects.link(lb)
        for fr, en in ((1, 0.0), (f_s2 - 1, 0.0), (f_s2, 18.0), (f_s2 + 2, 22.0), (f_s2 + 4, 8.0), (f_s2 + 5, 0.0), (tf, 0.0)): ld_b.energy = en; ld_b.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld_b, "CONSTANT"); SA.keyframe_visibility(lb, [(f_s2, f_s2 + 5)], total_frames=tf)
        m_sp = bpy.data.materials.get("Mat_P20_R3_Shot2Sparks") or bpy.data.materials.new("Mat_P20_R3_Shot2Sparks"); m_sp.use_nodes = True; nts = m_sp.node_tree; nts.nodes.clear()
        os_, ems, trs, lps, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
        ems.inputs["Color"].default_value, ems.inputs["Strength"].default_value = (1.0, 0.50, 0.024, 1.0), 18.0
        nts.links.new(lps.outputs["Is Shadow Ray"], mxs.inputs[0]); nts.links.new(ems.outputs["Emission"], mxs.inputs[1]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[2]); nts.links.new(mxs.outputs["Shader"], os_.inputs["Surface"])
        bm_sp, sp_meta = bmesh.new(), []
        for k in range(18):
            ang = k * 2.39996323; r_spr, spd = 0.14 + 0.28 * ((k * 7) % 11) / 10.0, 0.055 + 0.048 * ((k * 5) % 9) / 8.0
            d_vec = Vector((math.cos(ang) * r_spr, 1.0, math.sin(ang) * r_spr * 0.85)).normalized()
            l_sp, w_sp = 0.011 + 0.010 * (k % 3) / 2.0, 0.00085 + 0.00035 * (k % 2)
            ret = bmesh.ops.create_cube(bm_sp, size=1.0, matrix=Matrix.Translation(d_vec * 0.014) @ d_vec.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w_sp, l_sp, w_sp, 1.0)))
            sp_meta.append(([v.index for v in ret["verts"]], d_vec, spd))
        bmesh.ops.recalc_face_normals(bm_sp, faces=list(bm_sp.faces)); me_sp = bpy.data.meshes.new("Mesh_VFX_P20_R3_Shot2Sparks"); me_sp.materials.append(m_sp); bm_sp.to_mesh(me_sp); bm_sp.free()
        sp_ob = bpy.data.objects.new("VFX_P20_R3_Shot2Sparks", me_sp); sp_ob.parent, sp_ob.visible_shadow = muz, False; _set_mblur(sp_ob, True); col.objects.link(sp_ob)
        sp_ob.shape_key_add(name="Basis", from_mix=False); sk_sp = sp_ob.shape_key_add(name="Burst", from_mix=False)
        for v_ids, d_vec, spd in sp_meta:
            shift = d_vec * (spd * 3.8)
            for vi in v_ids: sk_sp.data[vi].co = Vector(sp_ob.data.vertices[vi].co) + shift
        for fr, val in ((f_s2, 0.0), (f_s2 + 2, 0.36), (f_s2 + 5, 0.85), (f_s2 + 7, 1.0)): sk_sp.value = val; sk_sp.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(sp_ob.data.shape_keys, "LINEAR"); SA.keyframe_visibility(sp_ob, [(f_s2, f_s2 + 7)], total_frames=tf)
    if trk is not None:
        m_sl = bpy.data.materials.get("Mat_P20_R3_Shot2Slipstream") or bpy.data.materials.new("Mat_P20_R3_Shot2Slipstream"); m_sl.use_nodes = True; ntl = m_sl.node_tree; ntl.nodes.clear()
        ol, tcl, spl, lwl, mpl, nsl, eml, trl, lpl, mxl, mxs = (ntl.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
        lwl.inputs["Blend"].default_value, mpl.inputs["Scale"].default_value = 0.45, (32.0, 5.5, 32.0)
        nsl.inputs["Scale"].default_value, nsl.inputs["Detail"].default_value, nsl.inputs["Roughness"].default_value = 9.0, 5.0, 0.60
        ntl.links.new(tcl.outputs["UV"], spl.inputs["Vector"]); ntl.links.new(tcl.outputs["Object"], mpl.inputs["Vector"]); ntl.links.new(mpl.outputs["Vector"], nsl.inputs["Vector"])
        ax = _mm(ntl, "MULTIPLY", _mr(ntl, spl.outputs["X"], 0.0, 0.22, 0.0, 1.0), _mr(ntl, spl.outputs["X"], 0.35, 1.0, 1.0, 0.0), True)
        rim = _mm(ntl, "POWER", _mm(ntl, "MAXIMUM", lwl.outputs["Facing"], 1e-4), 3.8, True)
        alf = _mm(ntl, "MULTIPLY", _mm(ntl, "MULTIPLY", rim, ax, True), _mm(ntl, "MULTIPLY", _mr(ntl, nsl.outputs["Fac"], 0.28, 0.80, 0.25, 1.0), 0.14, True), True)
        eml.inputs["Color"].default_value, eml.inputs["Strength"].default_value = (0.94, 0.96, 1.0, 1.0), 2.5
        ntl.links.new(alf, mxl.inputs[0]); ntl.links.new(trl.outputs["BSDF"], mxl.inputs[1]); ntl.links.new(eml.outputs["Emission"], mxl.inputs[2])
        ntl.links.new(lpl.outputs["Is Shadow Ray"], mxs.inputs[0]); ntl.links.new(mxl.outputs["Shader"], mxs.inputs[1]); ntl.links.new(trl.outputs["BSDF"], mxs.inputs[2]); ntl.links.new(mxs.outputs["Shader"], ol.inputs["Surface"])
        bm_sl, nu, nv = bmesh.new(), 18, 40; uv_l = bm_sl.loops.layers.uv.verify()
        rgs = [[bm_sl.verts.new(((0.0064 + 0.0155 * (u ** 0.82)) * math.cos(a), -0.0145 - 0.130 * u, (0.0064 + 0.0155 * (u ** 0.82)) * math.sin(a))) for j in range(nv) for a in (math.tau * j / nv,)] for i in range(nu + 1) for u in (i / float(nu),)]
        for i in range(nu):
            u0, u1 = i / float(nu), (i + 1) / float(nu)
            for j in range(nv):
                j1 = (j + 1) % nv; f = bm_sl.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][j1], rgs[i][j1])); f.smooth = True
                [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f.loops, ((u0, j / nv), (u1, j / nv), (u1, (j + 1) / nv), (u0, (j + 1) / nv)))]
        bmesh.ops.recalc_face_normals(bm_sl, faces=list(bm_sl.faces)); bm_sl.normal_update()
        me_sl = bpy.data.meshes.new("Mesh_VFX_P20_R3_Shot2Slipstream"); me_sl.materials.append(m_sl); bm_sl.to_mesh(me_sl); bm_sl.free()
        sl_ob = bpy.data.objects.new("VFX_P20_R3_Shot2Slipstream", me_sl); sl_ob.parent, sl_ob.visible_shadow = trk, False; _set_mblur(sl_ob, True); col.objects.link(sl_ob)
        tcl.object = sl_ob; SA.keyframe_visibility(sl_ob, [(f_s2 + 12, f_ent - 1)], total_frames=tf)
    return {"fire_boosted": 0, "sparks": 18, "slipstream": trk is not None}


def _add_xray_fibers_dust_and_exit_rim(col: Any, C: Any) -> dict[str, Any]:
    """World-anchored torn curled paper fibers + charred flakes revealed strictly behind bullet (y < by) + Beat 5 exit slug rim."""
    tf, (f4b0, f4b1) = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_PANCAKE"]
    for old_nm in ("Hero_P20_XRay_PaperFibers", "Hero_P20_XRay_PaperDust", "L_P20_R3_XRayBulletFill", "L_P20_R3_ExitSlugRim"):
        if (old := bpy.data.objects.get(old_nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    stack_root, lens_root = bpy.data.objects.get("Hero_P20_XRayStackRoot"), bpy.data.objects.get("Hero_P20_XRayLensRoot")
    if stack_root is not None and lens_root is not None:
        y_ctr, hy = float(C.Y_STACK_FRONT) + 0.5 * float(C.CLAMP_STACK_LEN), 0.5 * float(C.CLAMP_STACK_LEN)
        m_fb = bpy.data.materials.get("Mat_P20_R3_XRayPaperFiber") or bpy.data.materials.new("Mat_P20_R3_XRayPaperFiber"); m_fb.use_nodes = True; nt = m_fb.node_tree; nt.nodes.clear()
        out, bs, tc, sep, cb, dist, tcs, seps, by_v, ns, tr, lp, mxa, mxs = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeTexNoise", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
        tc.object, tcs.object, dist.operation, cb.inputs["X"].default_value, dist.inputs[1].default_value = lens_root, stack_root, "DISTANCE", 0.0, (0.0, 0.0, 0.0)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 320.0, 5.0
        for fr in sorted(set(list(range(f4b0, f4b1 + 1, 4)) + [f4b1])):
            by_v.outputs[0].default_value = float(C.bullet_pos_at(float(fr))[1]) - y_ctr; by_v.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
        nt.links.new(tcs.outputs["Object"], seps.inputs["Vector"]); nt.links.new(tcs.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(_mc(nt, "RGBA", ns.outputs["Fac"], (0.055, 0.036, 0.022, 1.0), (0.38, 0.30, 0.22, 1.0)), bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = 0.90, 0.0
        for k, val in (("Diffuse Roughness", 0.88), ("Specular IOR Level", 0.05), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = val
        behind_m = _mr(nt, _mm(nt, "SUBTRACT", by_v.outputs[0], seps.outputs["Y"]), -0.0015, 0.0020, 0.0, 1.0)
        vis_m = _mm(nt, "MULTIPLY", _mr(nt, dist.outputs["Value"], 0.0235, 0.0252, 1.0, 0.0), behind_m, True)
        nt.links.new(vis_m, mxa.inputs[0]); nt.links.new(tr.outputs["BSDF"], mxa.inputs[1]); nt.links.new(bs.outputs["BSDF"], mxa.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs[0]); nt.links.new(mxa.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2]); nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
        bm_f, bm_d = bmesh.new(), bmesh.new()
        for k in range(120):
            u, sgn, ph = (k + 0.5) / 120.0, (1.0 if k % 2 == 0 else -1.0), k * 2.39996323
            yy, zz, xx = -hy + 0.003 + (2.0 * hy - 0.006) * u, sgn * (0.0052 + 0.0020 * abs(math.sin(ph))), -0.0018 + 0.0072 * ((k * 7) % 10) / 9.0
            ln, w0, curl = 0.0019 + 0.0017 * ((k * 3) % 5) / 4.0, 0.00038 + 0.00022 * (k % 3) / 2.0, (0.00065 + 0.00055 * abs(math.cos(ph * 1.7))) * (1.0 if (k // 2) % 2 == 0 else -0.65)
            prev_pair = None
            for s_i in range(5):
                t = s_i / 4.0; tw = max(0.00007, w0 * (1.0 - 0.82 * (t ** 1.15)))
                py = yy - ln * t * (0.85 + 0.25 * math.cos(ph))
                pz = zz + sgn * (0.00045 * t + curl * (t * t))
                px = xx + 0.00055 * math.sin(ph + t * 2.4) * t
                cur_pair = (bm_f.verts.new((px - 0.5 * tw, py, pz - 0.30 * tw)), bm_f.verts.new((px + 0.5 * tw, py, pz + 0.30 * tw)))
                if prev_pair is not None: bm_f.faces.new((prev_pair[0], prev_pair[1], cur_pair[1], cur_pair[0])).smooth = True
                prev_pair = cur_pair
        for k in range(48):
            ph = k * 2.39996323; yy = -hy + 0.005 + (2.0 * hy - 0.010) * (((k * 13) % 48) / 47.0)
            sgn = 1.0 if k % 2 == 0 else -1.0
            zz = sgn * (0.0049 + 0.0044 * abs(math.sin(ph)))
            xx, sz = -0.0050 + 0.0095 * ((k * 11) % 9) / 8.0, 0.00038 + 0.00030 * (k % 4) / 3.0
            bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=sz, matrix=Matrix.Translation((xx, yy, zz)) @ Matrix.Diagonal((0.45, 1.35, 0.82, 1.0)))
        for nm, bm_x in (("Hero_P20_XRay_PaperFibers", bm_f), ("Hero_P20_XRay_PaperDust", bm_d)):
            bmesh.ops.recalc_face_normals(bm_x, faces=list(bm_x.faces)); me_x = bpy.data.meshes.new(f"Mesh_{nm}"); me_x.materials.append(m_fb); bm_x.to_mesh(me_x); bm_x.free()
            ox = bpy.data.objects.new(nm, me_x); ox.parent, ox.visible_shadow = stack_root, False; _set_mblur(ox, False); col.objects.link(ox); SA.keyframe_visibility(ox, [(f4b0, f4b1)], total_frames=tf)
            if (ll_int := bpy.data.collections.get("LL_P20_XRayInterior")) is not None and ox.name not in ll_int.objects: ll_int.objects.link(ox)
        ld_xf = bpy.data.lights.new("L_P20_R3_XRayBulletFill_Data", type="AREA"); ld_xf.shape, ld_xf.size, ld_xf.energy = "SQUARE", 0.055, 3.2
        if hasattr(ld_xf, "use_temperature"): ld_xf.use_temperature, ld_xf.temperature = True, 3400.0
        l_xf = bpy.data.objects.new("L_P20_R3_XRayBulletFill", ld_xf); l_xf.parent, l_xf.location = lens_root, Vector((0.125, -0.022, 0.042))
        l_xf.rotation_euler = (-l_xf.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); l_xf.visible_camera = l_xf.visible_transmission = False
        if hasattr(l_xf, "visible_volume_scatter"): l_xf.visible_volume_scatter = False
        if (ll_b := bpy.data.collections.get("LL_P20_BulletOnly")) is not None and hasattr(l_xf, "light_linking"): l_xf.light_linking.receiver_collection = ll_b
        col.objects.link(l_xf); SA.keyframe_visibility(l_xf, [(f4b0, f4b1)], total_frames=tf)
    f5_end = int(C.BEATS["5_FRICTION_DEAD_STOP"][1])
    ld_ex = bpy.data.lights.new("L_P20_R3_ExitSlugRim_Data", type="AREA"); ld_ex.shape, ld_ex.size, ld_ex.energy = "SQUARE", 0.072, 16.0
    if hasattr(ld_ex, "use_temperature"): ld_ex.use_temperature, ld_ex.temperature = True, 3200.0
    if hasattr(ld_ex, "spread"): ld_ex.spread = math.radians(52.0)
    l_ex = bpy.data.objects.new("L_P20_R3_ExitSlugRim", ld_ex); l_ex.location = Vector((0.155, float(C.Y_STACK_BACK) + 0.088, float(C.Z_LINE) + 0.088))
    l_ex.rotation_euler = (Vector((0.0, float(C.Y_STACK_BACK) + 0.015, float(C.Z_LINE))) - l_ex.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_ex.visible_camera = l_ex.visible_transmission = False
    if hasattr(l_ex, "visible_volume_scatter"): l_ex.visible_volume_scatter = False
    ll_ex = bpy.data.collections.get("LL_P20_ExitSlug") or bpy.data.collections.new("LL_P20_ExitSlug")
    for nm in ("P20_Deck8_LodgedSlug", "P20_Deck8_SplayCards"):
        if (ob := bpy.data.objects.get(nm)) is not None and ob.name not in ll_ex.objects: ll_ex.objects.link(ob)
    if hasattr(l_ex, "light_linking"): l_ex.light_linking.receiver_collection = ll_ex
    col.objects.link(l_ex); SA.keyframe_visibility(l_ex, [(985, f5_end)], total_frames=tf)
    return {"xray_fibers": 144, "xray_dust": 60, "exit_rim": l_ex.name}


def _add_beat1cb_confetti_spray(col: Any, C: Any) -> int:
    """42 ragged torn laminated paper confetti shards erupting out of Decks #2/#3 during Beat 1C-b penetration close-up (f314)."""
    for o in [ob for ob in bpy.data.objects if ob.name.startswith("VFX_P20_R3_Confetti_")]: bpy.data.objects.remove(o, do_unlink=True)
    tf, z_l, n_mk = int(C.TOTAL_FRAMES), float(C.Z_LINE), 0
    m_f, m_b = (bpy.data.materials.get("Mat_P20_CardShardFace") or bpy.data.materials.get("P20_Card_7D")), (bpy.data.materials.get("Mat_P20_CardShardBack") or bpy.data.materials.get("P20_Card_Back"))
    if m_f is None or m_b is None: return 0
    for dk_idx, f_hit in ((1, int(C.EV["five_deck_2"])), (2, int(C.EV["five_deck_3"]))):
        y0 = float(C.FIVE_DECK_YS[dk_idx]) + 0.010
        for k in range(21):
            ang, u = (k + dk_idx * 7) * 2.39996323, (k + 0.5) / 21.0
            ln, wd = 0.0065 + 0.0075 * ((k * 5) % 7) / 6.0, 0.0040 + 0.0045 * ((k * 3) % 5) / 4.0
            bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
            pts = [(-0.5 * ln, -0.5 * wd, 0.0), (0.5 * ln, -0.38 * wd, 0.0006), (0.42 * ln, 0.52 * wd, -0.0005), (-0.48 * ln, 0.44 * wd, 0.0004)]
            ff = bm.faces.new([bm.verts.new((px, py, pz + 0.00018)) for px, py, pz in pts]); ff.material_index, ff.smooth = 0, True
            fb = bm.faces.new(list(reversed([bm.verts.new((px, py, pz - 0.00018)) for px, py, pz in pts]))); fb.material_index, fb.smooth = 1, True
            for f_ in (ff, fb):
                for lp, uv in zip(f_.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv_l].uv = uv
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_P20_R3_Conf_{dk_idx}_{k}"); me.materials.append(m_f); me.materials.append(m_b); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f"VFX_P20_R3_Confetti_{dk_idx}_{k}", me); ob.visible_shadow = False; _set_mblur(ob, True); col.objects.link(ob)
            r0 = 0.008 + 0.012 * u; p0 = Vector((r0 * math.cos(ang), y0, z_l + r0 * math.sin(ang)))
            vel, r_init, spin = Vector((math.cos(ang) * (0.28 + 0.45 * u), 0.72 + 0.55 * u, math.sin(ang) * (0.26 + 0.42 * u) + 0.14)), Euler((ang, ang * 1.4, ang * 0.7), "XYZ"), Vector((14.0 * math.cos(ang), 18.0 * math.sin(ang), 12.0))
            for fr in (f_hit, f_hit + 12, f_hit + 26, min(350, f_hit + 42)):
                t = (fr - f_hit) / 60.0; drag = (1.0 - math.exp(-3.2 * t)) / 3.2
                ob.location, ob.rotation_euler = p0 + vel * drag + Vector((0.0, 0.0, -0.5 * 3.8 * t * t)), Euler((r_init.x + spin.x * t, r_init.y + spin.y * t, r_init.z + spin.z * t), "XYZ")
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_hit, min(350, f_hit + 42))], total_frames=tf); n_mk += 1
    return n_mk


def _audit_and_fix_baked_rb_cards(scene: Any, C: Any) -> dict[str, int]:
    """Evaluated-depsgraph RB safety net: cull bad cards at f360, f1080..1160 above beam, and f1200 chest-clip."""
    _ = C; culled_360, culled_1094, culled_1200 = 0, 0, 0
    rb_cards = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("V4_RB_")]
    scene.frame_set(360); deps = bpy.context.evaluated_depsgraph_get(); settled_info: list[tuple[Any, Vector, float]] = []
    for o in rb_cards:
        if not o.name.startswith("V4_RB_FiveDeck") or o.hide_render: continue
        mw = o.evaluated_get(deps).matrix_world; pos, nz = mw.translation.copy(), abs(float((mw.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized().z))
        if (pos.z < 0.90 and nz < 0.56) or pos.z < 0.776: o.animation_data_clear(); o.hide_viewport = o.hide_render = True; culled_360 += 1
        elif pos.z < 0.86: settled_info.append((o, pos, nz))
    culled_set: set[str] = set()
    for i, (oa, pa, nza) in enumerate(settled_info):
        if oa.name in culled_set: continue
        for ob, pb, nzb in settled_info[i + 1 :]:
            if ob.name not in culled_set and (pa - pb).length < 0.022 and abs(nza - nzb) > 0.25:
                bad = oa if nza < nzb else ob; bad.animation_data_clear(); bad.hide_viewport = bad.hide_render = True; culled_set.add(bad.name); culled_360 += 1
    for fr_chk in sorted(set(range(1080, 1161, 8)) | {1094, 1098, 1104, 1146}):
        scene.frame_set(fr_chk); deps = bpy.context.evaluated_depsgraph_get()
        for o in rb_cards:
            if o.hide_render: continue
            if o.evaluated_get(deps).matrix_world.translation.z > 1.16:
                o.animation_data_clear(); o.hide_viewport = o.hide_render = True; culled_1094 += 1
    scene.frame_set(1200); deps = bpy.context.evaluated_depsgraph_get()
    for o in rb_cards:
        if not o.hide_render:
            pos = o.evaluated_get(deps).matrix_world.translation
            if pos.y > 0.84 and abs(pos.x) < 0.38: o.animation_data_clear(); o.hide_viewport = o.hide_render = True; culled_1200 += 1
    return {"culled_360": culled_360, "culled_1094": culled_1094, "culled_1200": culled_1200}


def _enforce_huang_hair_rule() -> int:
    """Enforce Blender 5.3 HUANG hair bounds (Reflection <= 0.48, Melanin 0.68..0.78, Roughness 0.32..0.38 -> zero silver-grey bleach)."""
    n_fix = 0
    for ob in bpy.data.objects:
        if not any(k in ob.name.lower() for k in ("hair", "stubble", "brow")) or not getattr(ob, "data", None) or not hasattr(ob.data, "materials"): continue
        for m in ob.data.materials:
            if not (m and m.use_nodes and m.node_tree): continue
            for nd in m.node_tree.nodes:
                if nd.type == "BSDF_HAIR_PRINCIPLED":
                    if "Reflection" in nd.inputs and not nd.inputs["Reflection"].is_linked: nd.inputs["Reflection"].default_value = 0.46
                    if "Coat" in nd.inputs and not nd.inputs["Coat"].is_linked: nd.inputs["Coat"].default_value = min(0.08, float(nd.inputs["Coat"].default_value))
                    if "Melanin" in nd.inputs and not nd.inputs["Melanin"].is_linked: nd.inputs["Melanin"].default_value = max(0.68, min(0.78, float(nd.inputs["Melanin"].default_value)))
                    n_fix += 1
                elif nd.name == "V5_Hair_Mel" and nd.type == "MAP_RANGE":
                    nd.inputs["To Min"].default_value = max(0.68, float(nd.inputs["To Min"].default_value))
                    nd.inputs["To Max"].default_value = max(0.74, min(0.80, float(nd.inputs["To Max"].default_value)))
                elif nd.name == "V5_Hair_RghMR" and nd.type == "MAP_RANGE":
                    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.32, 0.38
    return n_fix


def _add_fivedeck_intact_plugs_and_solidify_fix(col: Any, C: Any) -> int:
    """Seal FiveDeck_1..5 intact center discs before hit & after rewind (open physical hole on impact!) + outward shirt solidify."""
    if (sh := bpy.data.objects.get("Hero_MPFB_Driver_Body.elvs_male_shirt_untucked_bd1")) is not None:
        for mod in sh.modifiers:
            if mod.type == "SOLIDIFY": mod.offset = 1.0
    for o in [ob for ob in bpy.data.objects if ob.name.startswith("P20_R3_FivePlug_")]: bpy.data.objects.remove(o, do_unlink=True)
    hw, hh, hy, tf, n_p = float(C.CARD_HALF_X), float(C.CARD_HALF_Z), 0.5 * float(C.DECK_THICK_LOOSE), int(C.TOTAL_FRAMES), 0
    for i, dy in enumerate(C.FIVE_DECK_YS):
        if (dk := bpy.data.objects.get(f"P20_FiveDeck_{i + 1}")) is None or not dk.data or len(dk.data.materials) < 2: continue
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap"); ns = 20; r_p = 0.0082
        for yv, mi, fu, rev in ((-hy - 0.0001, 0, False, True), (hy + 0.0001, 1, True, False)):
            c = bm.verts.new((0.0, yv, 0.0)); rg = [bm.verts.new((r_p * math.cos(math.tau * k / ns), yv, r_p * 1.38 * math.sin(math.tau * k / ns))) for k in range(ns)]
            for k in range(ns):
                f = bm.faces.new((c, rg[(k + 1) % ns], rg[k]) if rev else (c, rg[k], rg[(k + 1) % ns])); f.material_index, f.smooth = mi, False
                [setattr(lp[uv_l], "uv", ((1.0 - (lp.vert.co.x + hw) / (2.0 * hw)) if fu else ((lp.vert.co.x + hw) / (2.0 * hw)), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f.loops]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_P20_R3_FivePlug_{i + 1}")
        me.materials.append(dk.data.materials[0]); me.materials.append(dk.data.materials[1]); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"P20_R3_FivePlug_{i + 1}", me); ob.parent = dk; col.objects.link(ob); _set_mblur(ob, False)
        fh, f_rw = int(C.EV[f"five_deck_{i + 1}"]), int(round(396.0 + 22.0 * (0.960 - float(dy)) / (0.960 - 0.180)))
        SA.keyframe_visibility(ob, [(167, fh - 2), (f_rw + 5, 468)], total_frames=tf); n_p += 1
    return n_p


def apply_p20_r3_polish(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run all S3-20 QA-R3 structural, shader, VFX, exit-rim, confetti, HUANG hair, intact plugs & RB safety upgrades."""
    _ = ctx
    return {"rods": _add_clamp_tie_rods(col, C), "steel_clean": _upgrade_brushed_steel_clean(), "shot2": _boost_shot2_fireball_sparks_and_slipstream(scene, col, C), "xray_exit": _add_xray_fibers_dust_and_exit_rim(col, C), "confetti": _add_beat1cb_confetti_spray(col, C), "huang_hair": _enforce_huang_hair_rule(), "five_plugs": _add_fivedeck_intact_plugs_and_solidify_fix(col, C), "rb_audit": _audit_and_fix_baked_rb_cards(scene, C)}
