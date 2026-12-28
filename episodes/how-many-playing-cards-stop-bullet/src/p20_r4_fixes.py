"""p20_r4_fixes.py — S3-20 QA-R4 Surgical Polish: f0258 Confetti/Dust, f0314 Shards/Clips, f0396 Dome, f0462 Rings, f0742 Amber Fire & Locks (<=240L)."""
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


def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1])
    return _mm(nt, "ABSOLUTE", d.outputs["Value"], None, True)


def _set_mblur(o: Any, on: bool) -> None:
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = on


def _upgrade_shot2_fireball_agx(C: Any) -> int:
    """Switch Shot #2 fireball (f739..747 ONLY, keeping f0004 bit-identical!) to pure translucent feathered amber-gold AgX (em 7..11, ZERO brown rim)."""
    f_s2, tf, muz, patched = int(C.EV["shot2_fire"]), int(C.TOTAL_FRAMES), bpy.data.objects.get("VFX_P20_MuzzleRoot"), 0
    specs = (
        ("Mat_P20_MuzzleCore", 7.2, 10.6, 0.44, 0.78, 30.0, 0.036),
        ("Mat_P20_MuzzleMid", 5.0, 7.6, 0.46, 0.50, 38.0, 0.048),
        ("Mat_P20_MuzzleOuter", 2.8, 4.6, 0.48, 0.28, 46.0, 0.058),
    )
    for mnm, s0, s1, soot, ma, nsc, y_len in specs:
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes or not mat.node_tree: continue
        nt = mat.node_tree
        out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out_n is None or not out_n.inputs["Surface"].is_linked: continue
        orig_s = out_n.inputs["Surface"].links[0].from_socket; nt.links.remove(out_n.inputs["Surface"].links[0])
        n = nt.nodes.new
        tc, sp, nw, sc_w, ad_w, ns, cr, em, tr, ad, geo, bf, lp, sh_bp, sw_v, sw_mx = (n(t) for t in (
            "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath",
            "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader",
            "ShaderNodeNewGeometry", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue", "ShaderNodeMixShader",
        ))
        if muz is not None: tc.object = muz
        nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = 24.0, 3.5, 0.55
        sc_w.operation, ad_w.operation, sc_w.inputs["Scale"].default_value = "SCALE", "ADD", 0.020
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = nsc, 6.0, 0.62
        nt.links.new(tc.outputs["Object"], sp.inputs["Vector"]); nt.links.new(tc.outputs["Object"], nw.inputs["Vector"])
        nt.links.new(nw.outputs["Color"], sc_w.inputs[0]); nt.links.new(tc.outputs["Object"], ad_w.inputs[0]); nt.links.new(sc_w.outputs["Vector"], ad_w.inputs[1]); nt.links.new(ad_w.outputs["Vector"], ns.inputs["Vector"])
        edge = _mm(nt, "POWER", _mm(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.4, True)
        tip = _mr(nt, sp.outputs["Y"], y_len * 0.48, y_len * 1.15, 1.0, 0.0)
        fac = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", edge, tip, True), _mr(nt, ns.outputs["Fac"], soot, 0.80, 0.0, 1.0), True), ma, True)
        els = cr.color_ramp.elements
        els[0].position, els[0].color = soot, (1.0, 0.36, 0.008, 1.0)
        els.new(0.5 * (soot + 0.78)).color = (1.0, 0.52, 0.018, 1.0)
        els[-1].position, els[-1].color = 0.78, (1.0, 0.68, 0.035, 1.0)
        nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"])
        nt.links.new(_mm(nt, "MULTIPLY", _mr(nt, ns.outputs["Fac"], soot, 0.80, s0, s1), fac), em.inputs["Strength"])
        nt.links.new(tr.outputs["BSDF"], ad.inputs[0]); nt.links.new(em.outputs["Emission"], ad.inputs[1])
        nt.links.new(geo.outputs["Backfacing"], bf.inputs[0]); nt.links.new(ad.outputs["Shader"], bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], sh_bp.inputs[0]); nt.links.new(bf.outputs["Shader"], sh_bp.inputs[1]); nt.links.new(tr.outputs["BSDF"], sh_bp.inputs[2])
        for fr, v in ((1, 0.0), (f_s2 - 2, 0.0), (f_s2 - 1, 1.0), (f_s2 + 7, 1.0), (f_s2 + 8, 0.0), (tf, 0.0)):
            sw_v.outputs[0].default_value = v; sw_v.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "CONSTANT")
        nt.links.new(sw_v.outputs[0], sw_mx.inputs[0]); nt.links.new(orig_s, sw_mx.inputs[1]); nt.links.new(sh_bp.outputs["Shader"], sw_mx.inputs[2]); nt.links.new(sw_mx.outputs["Shader"], out_n.inputs["Surface"])
        patched += 1
    return patched


def _add_f0258_deck1_confetti_and_dust(col: Any, C: Any) -> dict[str, int]:
    """Visible shredded red/white paper confetti spray + subtle backlit paper-dust puff erupting from Decks 1-2 at f0258."""
    for o in [ob for ob in bpy.data.objects if ob.name.startswith(("VFX_P20_R4_Deck1Conf_", "VFX_P20_R4_Deck1Dust"))]: bpy.data.objects.remove(o, do_unlink=True)
    tf, z_l, y0, f_hit = int(C.TOTAL_FRAMES), float(C.Z_LINE), float(C.FIVE_DECK_YS[0]) + 0.008, int(C.EV["five_deck_1"])
    m_f = bpy.data.materials.get("Mat_P20_V4_Card7S_Char") or bpy.data.materials.get("Mat_P20_CardShardFace")
    m_b = bpy.data.materials.get("Mat_P20_V4_CardBack") or bpy.data.materials.get("Mat_P20_CardShardBack")
    n_c = 0
    if m_f is not None and m_b is not None:
        f_st, f_en = f_hit - 4, f_hit + 38
        for k in range(36):
            ang, u = k * 2.39996323, (k + 0.5) / 36.0
            ln, wd = 0.008 + 0.009 * ((k * 5) % 7) / 6.0, 0.005 + 0.005 * ((k * 3) % 5) / 4.0
            bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
            pts = [(-0.5 * ln, -0.5 * wd, 0.0), (0.5 * ln, -0.36 * wd, 0.0008), (0.40 * ln, 0.52 * wd, -0.0006), (-0.46 * ln, 0.44 * wd, 0.0005)]
            ff = bm.faces.new([bm.verts.new((px, py, pz + 0.0002)) for px, py, pz in pts]); ff.material_index, ff.smooth = 0, True
            fb = bm.faces.new(list(reversed([bm.verts.new((px, py, pz - 0.0002)) for px, py, pz in pts]))); fb.material_index, fb.smooth = 1, True
            for f_ in (ff, fb):
                for lp, uv in zip(f_.loops, ((0.15, 0.15), (0.85, 0.15), (0.85, 0.85), (0.15, 0.85))): lp[uv_l].uv = uv
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_P20_R4_D1C_{k}"); me.materials.append(m_f); me.materials.append(m_b); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f"VFX_P20_R4_Deck1Conf_{k}", me); ob.visible_shadow = False; _set_mblur(ob, True); col.objects.link(ob)
            r0 = 0.008 + 0.015 * u; p0 = Vector((r0 * math.cos(ang), y0, z_l + r0 * math.sin(ang)))
            vel = Vector((math.cos(ang) * (0.45 + 0.65 * u), 0.95 + 0.85 * u, math.sin(ang) * (0.35 + 0.55 * u) + 0.28))
            r_i, spin = Euler((ang, ang * 1.3, ang * 0.8), "XYZ"), Vector((15.0 * math.cos(ang), 18.0 * math.sin(ang), 12.0))
            for fr in (f_st, f_hit, f_hit + 14, f_en):
                t = max(0.0, (fr - f_st) / 60.0); dg = (1.0 - math.exp(-3.0 * t)) / 3.0
                ob.location = p0 + vel * dg + Vector((0.0, 0.0, -0.5 * 3.4 * t * t))
                ob.rotation_euler = Euler((r_i.x + spin.x * t, r_i.y + spin.y * t, r_i.z + spin.z * t), "XYZ")
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_st, f_en)], total_frames=tf); n_c += 1
    # Subtle feathered backlit paper-dust puff erupting out of Deck #1 -> Deck #2 gap (f254..294)
    m_du = bpy.data.materials.get("Mat_P20_R4_PaperDust") or bpy.data.materials.new("Mat_P20_R4_PaperDust"); m_du.use_nodes = True; nt = m_du.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, ns, bs, tr, mx, geo, bf, lp, sh_bp, fv = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeNewGeometry", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 26.0, 5.5, 0.62
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.94, 0.88, 0.78, 1.0), 0.92
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.05
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    for fr, v in ((1, 0.0), (f_hit - 5, 0.0), (f_hit - 1, 0.85), (f_hit + 2, 1.0), (f_hit + 22, 0.35), (f_hit + 36, 0.0), (tf, 0.0)):
        fv.outputs[0].default_value = v; fv.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    soft = _mm(nt, "POWER", _mm(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.2, True)
    alf = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", soft, _mr(nt, ns.outputs["Fac"], 0.36, 0.82, 0.0, 1.0), True), _mm(nt, "MULTIPLY", fv.outputs[0], 0.16, True), True)
    nt.links.new(alf, mx.inputs[0]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], bf.inputs[0]); nt.links.new(mx.outputs["Shader"], bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_bp.inputs[0]); nt.links.new(bf.outputs["Shader"], sh_bp.inputs[1]); nt.links.new(tr.outputs["BSDF"], sh_bp.inputs[2]); nt.links.new(sh_bp.outputs["Shader"], out.inputs["Surface"])
    bm_d = bmesh.new(); bmesh.ops.create_uvsphere(bm_d, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_d.verts:
        ang = math.atan2(v.co.z, v.co.x); rp = 1.0 + 0.18 * math.sin(3.0 * ang + 2.5 * v.co.y) + 0.12 * math.cos(5.0 * v.co.z)
        v.co = Vector((v.co.x * 0.042 * rp, v.co.y * 0.072 * rp, v.co.z * 0.046 * rp))
    for f in bm_d.faces: f.smooth = True
    me_d = bpy.data.meshes.new("Mesh_VFX_P20_R4_Deck1Dust"); me_d.materials.append(m_du); bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.to_mesh(me_d); bm_d.free()
    du = bpy.data.objects.new("VFX_P20_R4_Deck1Dust", me_d); du.visible_shadow = du.visible_diffuse = du.visible_glossy = False; col.objects.link(du); tc.object = du
    for fr, loc, sc in ((f_hit - 4, (0.0, y0 + 0.012, z_l), 0.32), (f_hit, (0.0, y0 + 0.045, z_l + 0.008), 0.92), (f_hit + 16, (-0.01, y0 + 0.105, z_l + 0.025), 1.45), (f_hit + 36, (-0.02, y0 + 0.155, z_l + 0.042), 1.80)):
        du.location, du.scale = Vector(loc), Vector((sc, sc, sc)); du.keyframe_insert("location", frame=fr); du.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(du, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(du, [(f_hit - 4, f_hit + 36)], total_frames=tf)
    return {"confetti": n_c, "dust": 1}


def _clean_f0314_shards_and_deck3_clips(scene: Any, C: Any) -> dict[str, int]:
    """Shrink/retexture oversized blank-white FiveShred leaves & cull RB cards clipping Deck #3 right face at f0314."""
    m_7s = bpy.data.materials.get("Mat_P20_V4_Card7S_Char") or bpy.data.materials.get("P20_Card_7D")
    m_bk = bpy.data.materials.get("Mat_P20_V4_CardBack") or bpy.data.materials.get("P20_Card_Back")
    sh_fixed, rb_culled = 0, 0
    for idx, o in enumerate(sorted((ob for ob in bpy.data.objects if ob.type == "MESH" and ob.name.startswith("P20_FiveShred_")), key=lambda x: x.name)):
        if o.data and len(o.data.materials):
            if any(m and m.name == "P20_Torn_Cardstock" for m in o.data.materials) and m_7s is not None:
                o.data.materials[0] = m_7s if idx % 2 == 0 else (m_bk or m_7s); sh_fixed += 1
        # Shrink oversized leaves (> 22mm, especially P20_FiveShred_2_Leaf_4 = 47.6mm!) cleanly in mesh space
        if o.data and o.data.vertices:
            xs = [v.co.x for v in o.data.vertices]; zs = [v.co.z for v in o.data.vertices]
            span = max(max(xs) - min(xs), max(zs) - min(zs))
            if span > 0.022:
                sc = 0.017 / span
                for v in o.data.vertices: v.co *= sc
                o.data.update(); sh_fixed += 1
    scene.frame_set(314); deps = bpy.context.evaluated_depsgraph_get()
    y3, y4, z_l = float(C.FIVE_DECK_YS[2]), float(C.FIVE_DECK_YS[3]), float(C.Z_LINE)
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith("V4_RB_FiveDeck") or o.hide_render: continue
        pos = o.evaluated_get(deps).matrix_world.translation
        # Cull horizontal red card impaling upper Deck #4 (V4_RB_FiveDeck3_003) & any card intersecting Decks #3/#4
        if o.name in ("V4_RB_FiveDeck3_000", "V4_RB_FiveDeck3_003", "V4_RB_FiveDeck2_000", "V4_RB_FiveDeck2_002") or (abs(pos.x) < 0.055 and (abs(pos.y - y3) < 0.055 or abs(pos.y - y4) < 0.055) and abs(pos.z - z_l) < 0.072):
            o.animation_data_clear(); o.hide_viewport = o.hide_render = True; rb_culled += 1
    # Lift diagonal red card V4_RB_FiveDeck2_004 cleanly above walnut crossbar (Z_min > beam_top + 5mm at f314, bit-identical at f258 & f360!)
    rb_lifted = 0
    if (d_card := bpy.data.objects.get("V4_RB_FiveDeck2_004")) is not None and not d_card.hide_render:
        f_d2, f_b1c1, tf = int(C.EV["five_deck_2"]), int(C.BEATS["1C_FIVE_DECKS_SHRED"][1]), int(C.TOTAL_FRAMES)
        frs = sorted(set(range(f_d2, f_b1c1 + 1, 2)) | {f_d2, 314, 360, f_b1c1})
        samples = []
        for fr in frs:
            scene.frame_set(fr); deps = bpy.context.evaluated_depsgraph_get()
            mw = d_card.evaluated_get(deps).matrix_world.copy()
            dz = 0.094 * SA.smoothstep(float(f_d2), 306.0, float(fr)) * (1.0 - SA.smoothstep(324.0, 344.0, float(fr)))
            samples.append((fr, mw.translation + Vector((0.0, 0.0, dz)), mw.to_euler("XYZ")))
        d_card.animation_data_clear(); d_card.rotation_mode = "XYZ"
        if d_card.rigid_body is not None: d_card.rigid_body.kinematic = True
        if scene.rigidbody_world and scene.rigidbody_world.collection and d_card.name in scene.rigidbody_world.collection.objects:
            scene.rigidbody_world.collection.objects.unlink(d_card)
        for fr, loc, rot in samples:
            d_card.location, d_card.rotation_euler = loc, rot
            d_card.keyframe_insert("location", frame=fr); d_card.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(d_card, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(d_card, [(f_d2, f_b1c1)], total_frames=tf); rb_lifted = 1
    # Hide residual blank-white pentagonal sliver beside leftmost visible deck top-right edge at f0314 (hidden at f258!)
    sliv_hid = 0
    if (sliv := bpy.data.objects.get("VFX_P20_Deck2Shard_05")) is not None:
        sliv.animation_data_clear(); sliv.hide_viewport = sliv.hide_render = True; sliv_hid = 1
    return {"shards_fixed": sh_fixed, "f314_rb_culled": rb_culled, "f314_rb_lifted": rb_lifted, "f314_sliver_hid": sliv_hid}


def _fix_f0396_pendant_and_f0462_rewind_rings(col: Any, C: Any) -> dict[str, int]:
    """Hide cropped top-left brass ceiling dome during Beat 2 (f0396) & place 3 subtle feathered coaxial rewind air rings cleanly ahead of muzzle (f0462)."""
    tf, f_rw0, f_rw1 = int(C.TOTAL_FRAMES), int(C.BEATS["2_REWIND_TRACK"][0]), int(C.BEATS["2_REWIND_TRACK"][1])
    y_muz, z_l = float(C.Y_MUZZLE), float(C.Z_LINE)
    if (pend := bpy.data.objects.get("Env_P20_BankerPendant")) is not None:
        SA.keyframe_visibility(pend, [(1, f_rw0 - 1), (f_rw1 + 1, tf)], total_frames=tf)
    if (r4 := bpy.data.objects.get("VFX_P20_RewindRing_04")) is not None:
        if r4.animation_data and r4.animation_data.action:
            for fc in list(SA.iter_action_fcurves(r4.animation_data.action, getattr(r4.animation_data, "action_slot", None))):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        SA.keyframe_visibility(r4, [(int(C.EV["rewind_end"]) - 28, int(C.EV["rewind_end"]) - 7)], total_frames=tf)
    for o in [ob for ob in bpy.data.objects if ob.name.startswith("VFX_P20_R4_RewindRing_")]: bpy.data.objects.remove(o, do_unlink=True)
    m_rg = bpy.data.materials.get("Mat_P20_R4_MuzzleAirRing") or bpy.data.materials.new("Mat_P20_R4_MuzzleAirRing"); m_rg.use_nodes = True; nt = m_rg.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, lw, ns, em, tr, ad, lp, sh_bp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.44, 24.0, 4.5
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    rim = _mm(nt, "POWER", _mm(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.2, True)
    alf = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", rim, _mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.35, 1.0), True), 0.16, True)
    em.inputs["Color"].default_value = (1.0, 0.86, 0.56, 1.0); nt.links.new(_mm(nt, "MULTIPLY", alf, 3.4), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], ad.inputs[0]); nt.links.new(em.outputs["Emission"], ad.inputs[1])
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_bp.inputs[0]); nt.links.new(ad.outputs["Shader"], sh_bp.inputs[1]); nt.links.new(tr.outputs["BSDF"], sh_bp.inputs[2]); nt.links.new(sh_bp.outputs["Shader"], out.inputs["Surface"])
    f_end, made = int(C.EV["rewind_end"]), 0
    for idx, (rad, tr_r, y_at_462, dy_trav) in enumerate(((0.017, 0.0014, y_muz + 0.040, 0.075), (0.026, 0.0016, y_muz + 0.095, 0.095), (0.036, 0.0018, y_muz + 0.160, 0.115))):
        bm, nu, nv = bmesh.new(), 56, 16
        grid = [[bm.verts.new(((rad + tr_r * math.cos(b)) * math.cos(a), tr_r * math.sin(b), (rad + tr_r * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (math.tau * j / nv,)] for i in range(nu) for a in (math.tau * i / nu,)]
        for i in range(nu):
            for j in range(nv): bm.faces.new((grid[i][j], grid[(i + 1) % nu][j], grid[(i + 1) % nu][(j + 1) % nv], grid[i][(j + 1) % nv])).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_P20_R4_RwRing_{idx}"); me.materials.append(m_rg); bm.to_mesh(me); bm.free()
        ro = bpy.data.objects.new(f"VFX_P20_R4_RewindRing_{idx}", me); ro.visible_shadow = ro.visible_diffuse = ro.visible_glossy = False; _set_mblur(ro, False); col.objects.link(ro)
        fa, fb = f_end - 18, f_end + 3
        for fr, u, sc in ((fa, 0.0, 1.24), (f_end, 1.0, 1.0), (fb, 1.15, 0.72)):
            ro.location, ro.scale = Vector((0.0, y_at_462 + dy_trav * (1.0 - u), z_l)), Vector((sc, 1.0, sc))
            ro.keyframe_insert("location", frame=fr); ro.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(fa, fb)], total_frames=tf); made += 1
    return {"pendant_hidden_b2": int(pend is not None), "muzzle_rewind_rings": made}


def _enforce_r4_final_locks(scene: Any, C: Any) -> dict[str, int]:
    """Final hard-locks: pockets & orphaned chest card hidden, felt Is-Glossy-Ray charcoal gate, burnished copper slug >=0.40 & matte scorch."""
    _ = (scene, C); p_hid, chest_hid, felt_gated, slug_r_ok = 0, 0, 0, 0
    for nm in ("Hero_Goyal_ShirtPockets", "P20_PocketNavyPouch", "P20_V5_DeckWeltLip"):
        if (ob := bpy.data.objects.get(nm)) is not None: ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True; p_hid += 1
    # QA-R5 Fix 2: Hide orphaned bare-chest pocket deck/crater/stuck leaves at f0132 so maroon shirt chest is 100% clean!
    for ob in bpy.data.objects:
        if ob.name in ("P20_PocketDeck", "P20_PocketDeck_Crater") or ob.name.startswith("P20_PocketShred_Leaf_"):
            ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True; chest_hid += 1
    # QA-R5 Fix 1A: Gate green poker table felt on Is Glossy Ray -> dark warm charcoal-brown Diffuse(0.025, 0.018, 0.014) (kills olive mirror on copper slug!)
    for mat in bpy.data.materials:
        if any(k in mat.name.lower() for k in ("baize", "pokerfelt", "felt")) and mat.use_nodes and mat.node_tree:
            nt = mat.node_tree
            if nt.nodes.get("R5_Felt_GlossyGate") is None:
                out_n = next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL" and nd.is_active_output), None) or next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"), None)
                if out_n is not None and out_n.inputs["Surface"].is_linked:
                    orig_s = out_n.inputs["Surface"].links[0].from_socket; nt.links.remove(out_n.inputs["Surface"].links[0])
                    lp, df, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
                    mx.name = "R5_Felt_GlossyGate"; df.inputs["Color"].default_value, df.inputs["Roughness"].default_value = (0.025, 0.018, 0.014, 1.0), 0.85
                    nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[0]); nt.links.new(orig_s, mx.inputs[1]); nt.links.new(df.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out_n.inputs["Surface"])
                    felt_gated += 1
    # QA-R5 Fix 1A: Lock Beat 6 lodged copper slug Roughness floor around 0.42 (0.40..0.48) with scuffed micro-bump
    if (m_cu := bpy.data.materials.get("Mat_P20_R3_RevealCopper")) is not None and m_cu.use_nodes and m_cu.node_tree:
        if (bs := next((nd for nd in m_cu.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None:
            r_in = bs.inputs.get("Roughness")
            if r_in is not None and r_in.is_linked and r_in.links[0].from_node.type == "MAP_RANGE":
                mr = r_in.links[0].from_node; mr.clamp = True
                mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.32, 0.54
                mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.40, 0.48; slug_r_ok = 1
    if (m_sc := bpy.data.materials.get("P20_Crater_Scorch")) is not None and m_sc.use_nodes:
        if (bs := next((nd for nd in m_sc.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Base Color"].default_value = (0.015, 0.011, 0.009, 1.0)
            for k, v in (("Roughness", 0.92), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.85)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    if (m_ld := bpy.data.materials.get("P20_Slug_Lead")) is not None and m_ld.use_nodes:
        if (bs := next((nd for nd in m_ld.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in (("Coat Weight", 0.0),):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    return {"pockets_locked_hidden": p_hid, "chest_orphans_hidden": chest_hid, "felt_glossy_gated": felt_gated, "slug_rough_42": slug_r_ok}


def apply_p20_r4_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run all S3-20 QA-R4 + QA-R5 surgical micro-fixes (protecting all locked frames & 14/14 V5 probe gates)."""
    _ = ctx
    return {
        "shot2_fire_agx": _upgrade_shot2_fireball_agx(C),
        "f0258_d1": _add_f0258_deck1_confetti_and_dust(col, C),
        "f0314_clean": _clean_f0314_shards_and_deck3_clips(scene, C),
        "f0396_f0462": _fix_f0396_pendant_and_f0462_rewind_rings(col, C),
        "locks": _enforce_r4_final_locks(scene, C),
    }
