"""p18_v5q2_hero.py — S3-18 V5Q3 Beat 6B Sternum Fix, Soft Translucent Mist, Symmetrical Open Eyes/Smirk & Tab-Pop (<=275L)."""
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

import p18_v5_soda_vfx as V5SD, p18_v5q3_tab_pop as Q3TP, studio_animation as SA  # noqa: E402


def _hide_perm(name: str) -> bool:
    ob = bpy.data.objects.get(name)
    if ob is None: return False
    ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True
    return True


def _fix_beat6b_sternum_and_wet_skin(hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Push shirt sternum +5.5mm forward (zero slit/clip), hide static nose/face drops & add subtle damp skin beads."""
    parts, body = dict(hero.get("parts") or {}), hero.get("body")
    shirt, f_6b = parts.get("shirt"), int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0])
    pushed = 0
    if shirt is not None and shirt.type == "MESH" and shirt.data:
        def _push_coords(verts: Any) -> int:
            cnt = 0
            for v in verts:
                x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
                if abs(x) < 0.072 and y < -0.085 and 1.13 < z < 1.44:
                    wx = SA.smoothstep(0.072, 0.012, abs(x))
                    wz = SA.smoothstep(1.13, 1.24, z) * SA.smoothstep(1.44, 1.35, z)
                    wc = SA.smoothstep(0.026, 0.0, abs(x))
                    v.co.y = y - (0.0056 * wx + 0.0032 * wc) * wz; cnt += 1
            return cnt
        if shirt.data.shape_keys and shirt.data.shape_keys.key_blocks:
            for kb in shirt.data.shape_keys.key_blocks: pushed = max(pushed, _push_coords(kb.data))
        else: pushed = _push_coords(shirt.data.vertices)
        shirt.data.update()
    hidden = sum(1 for nm in ("P18_Hero_NoseDrip", "P18_Hero_SodaDrops_Head", "V4_Drenched_FaceDrops", "P18_Hero_SodaDrops_Shirt", "V4_Drenched_CollarDrops") if _hide_perm(nm))
    skin_mats = 0
    if body is not None and body.data:
        for mat in {m for m in body.data.materials if m and m.use_nodes and m.node_tree}:
            low = mat.name.lower()
            if not any(t in low for t in (".body", "skin")): continue
            nt = mat.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bs is None or nt.nodes.get("V5Q2_WetBeadGate") is not None: continue
            n = nt.nodes.new; tc = nt.nodes.get("V5_Skin_TC") or n("ShaderNodeTexCoord")
            vor, mr = n("ShaderNodeTexVoronoi"), n("ShaderNodeMapRange")
            vor.feature, vor.inputs["Scale"].default_value = "F1", 230.0
            mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.03, 0.22, 1.0, 0.0
            nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], mr.inputs["Value"])
            gate = n("ShaderNodeValue"); gate.name = "V5Q2_WetBeadGate"
            for fr, val in ((1, 0.0), (f_6b - 1, 0.0), (f_6b, 1.0), (tf, 1.0)):
                gate.outputs[0].default_value = float(val); gate.outputs[0].keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(nt, "CONSTANT")
            beads = V5SD._mm(nt, "MULTIPLY", mr.outputs["Result"], gate.outputs[0], True)
            if (cw := bs.inputs.get("Coat Weight")) is not None:
                prev_c = cw.links[0].from_socket if cw.is_linked else float(cw.default_value)
                V5SD._cl(nt, cw); nt.links.new(V5SD._mm(nt, "MAXIMUM", prev_c, V5SD._mm(nt, "MULTIPLY", beads, 0.42, True), True), cw)
            if (cn := bs.inputs.get("Coat Normal")) is not None and not cn.is_linked:
                cb = n("ShaderNodeBump"); cb.inputs["Strength"].default_value, cb.inputs["Distance"].default_value = 0.10, 0.00018
                nt.links.new(beads, cb.inputs["Height"]); nt.links.new(cb.outputs["Normal"], cn)
            skin_mats += 1
    return {"sternum_verts": pushed, "drops_hidden": hidden, "wet_skin_mats": skin_mats}


def _build_beat6b_tab_spritz(scene: Any, col: Any, held_can: Any, C: Any, tf: int) -> dict[str, Any]:
    """Soft feathered translucent backlit carbonated mist + fine crisp micro-droplets at f1278..1304 (kills white cotton cone & dark specks!)."""
    if held_can is None: return {"spritz": False}
    # Hide ALL legacy V42_P18_Can12_FizzMist_* droplets (eliminates the 3 stray dark floating specks near Can #12 left rim!)
    hid_legacy = sum(1 for ob in list(bpy.data.objects) if ob.name.startswith("V42_P18_Can12_FizzMist") and _hide_perm(ob.name))
    for nm in ("VFX_P18_V5Q2_TabSpritzMist", "VFX_P18_V5Q2_TabSpritzDrops"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    f_pop = 1278; scene.frame_set(f_pop); bpy.context.view_layer.update(); mw = held_can.matrix_world.copy()
    vent_w = mw @ Vector((-0.004, 0.0, 0.1215))
    up_w = (mw.to_3x3() @ Vector((-0.14, -0.30, 0.94))).normalized()
    side_w = up_w.cross(Vector((0.0, -1.0, 0.0))).normalized(); fwd_w = side_w.cross(up_w).normalized()
    rot_m = Matrix(((side_w.x, fwd_w.x, up_w.x, 0.0), (side_w.y, fwd_w.y, up_w.y, 0.0), (side_w.z, fwd_w.z, up_w.z, 0.0), (0.0, 0.0, 0.0, 1.0)))
    # 1) Ultra-soft feathered translucent backlit carbonated aerosol mist (peak alpha <= 0.22, |N.I|^2.6 -> ZERO solid cotton cone!)
    m_mist = bpy.data.materials.new("Mat_VFX_P18_V5Q2_TabSpritzMist"); m_mist.use_nodes = True; nt = m_mist.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tr, lp, geo, dot, tc, sep, n1, n2, trl, em, mx1, mxa, mxs = (n(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeVectorMath",
        "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBsdfTranslucent",
        "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader",
    ))
    dot.operation = "DOT_PRODUCT"; n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Distortion"].default_value = 30.0, 6.0, 0.85
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 74.0, 4.0
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    abs_ni = V5SD._mm(nt, "POWER", V5SD._mm(nt, "MAXIMUM", V5SD._mm(nt, "ABSOLUTE", dot.outputs["Value"], True), 1e-4), 2.65, True)
    turb = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, n1.outputs["Fac"], 0.36, 0.78, 0.0, 1.0), V5SD._mr(nt, n2.outputs["Fac"], 0.24, 0.80, 0.35, 1.0), True)
    z_fade = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, sep.outputs["Z"], 0.004, 0.028, 0.0, 1.0), V5SD._mr(nt, sep.outputs["Z"], 0.072, 0.155, 1.0, 0.0), True)
    gate = n("ShaderNodeValue"); gate.name = "V5Q2_SpritzGate"
    for fr, gv in ((1, 0.0), (f_pop - 1, 0.0), (f_pop, 0.58), (f_pop + 5, 0.92), (1290, 1.0), (1295, 0.65), (1304, 0.0), (tf, 0.0)):
        gate.outputs[0].default_value = float(gv); gate.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    alpha = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "MULTIPLY", abs_ni, turb, True), V5SD._mm(nt, "MULTIPLY", z_fade, V5SD._mm(nt, "MULTIPLY", gate.outputs[0], 0.22, True), True), True)
    trl.inputs["Color"].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.96, 0.88, 1.0), (1.0, 0.94, 0.82, 1.0), 0.58
    mx1.inputs["Fac"].default_value = 0.28; nt.links.new(trl.outputs["BSDF"], mx1.inputs[1]); nt.links.new(em.outputs["Emission"], mx1.inputs[2])
    nt.links.new(alpha, mxa.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mxa.inputs[1]); nt.links.new(mx1.outputs["Shader"], mxa.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]); nt.links.new(mxa.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2])
    nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
    bm_m, rng = bmesh.new(), random.Random(181290)
    for k, (cx, cy, cz, rx, ry, rz) in enumerate(((0.0, 0.0, 0.060, 0.018, 0.016, 0.056), (-0.014, -0.004, 0.094, 0.024, 0.019, 0.042), (0.012, 0.004, 0.086, 0.020, 0.017, 0.040), (-0.006, -0.006, 0.116, 0.026, 0.021, 0.036))):
        vs = bmesh.ops.create_uvsphere(bm_m, u_segments=20, v_segments=14, radius=1.0)["verts"]
        for v in vs:
            a, z01 = math.atan2(v.co.y, v.co.x), 0.5 * (v.co.z + 1.0)
            w = 1.0 + 0.26 * math.sin(3.0 * a + 4.0 * z01 + k) + 0.15 * math.cos(5.0 * a - 3.5 * z01)
            cone = 0.45 + 0.72 * z01
            v.co = Vector((cx + v.co.x * rx * w * cone, cy + v.co.y * ry * w * cone, cz + v.co.z * rz))
    for f in bm_m.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm_m, faces=list(bm_m.faces)); bm_m.normal_update()
    me_m = bpy.data.meshes.new("Mesh_VFX_TabSpritzMist"); me_m.materials.append(m_mist); bm_m.to_mesh(me_m); bm_m.free()
    ob_m = bpy.data.objects.new("VFX_P18_V5Q2_TabSpritzMist", me_m); ob_m.location, ob_m.rotation_euler = vent_w, rot_m.to_euler("XYZ")
    ob_m.visible_shadow = ob_m.visible_diffuse = ob_m.visible_glossy = False; col.objects.link(ob_m); tc.object = ob_m
    for fr, sx, sz in ((f_pop, 0.34, 0.28), (f_pop + 4, 0.74, 0.72), (1290, 1.00, 1.02), (1295, 1.15, 1.12), (1304, 1.30, 1.18)):
        ob_m.scale = Vector((sx, sx, sz)); ob_m.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ob_m, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob_m, [(f_pop, 1304)], total_frames=tf)
    # 2) 85 crisp fine sunlit refractive micro-droplets (0.45..1.10mm — ZERO hollow soap-bubble emission O-rings!)
    m_dr = bpy.data.materials.new("Mat_VFX_P18_V5Q2_TabSpritzDrops"); m_dr.use_nodes = True; ntd = m_dr.node_tree; ntd.nodes.clear(); nd = ntd.nodes.new
    od, bsd, trd, lpd, mxsd = (nd(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    bsd.inputs["Base Color"].default_value, bsd.inputs["Metallic"].default_value, bsd.inputs["Roughness"].default_value, bsd.inputs["IOR"].default_value = (1.0, 0.98, 0.94, 1.0), 0.0, 0.015, 1.333
    for k, v in (("Transmission Weight", 0.96), ("Specular IOR Level", 0.62), ("Coat Weight", 0.40), ("Coat Roughness", 0.015)):
        if k in bsd.inputs: bsd.inputs[k].default_value = v
    ntd.links.new(lpd.outputs["Is Shadow Ray"], mxsd.inputs["Fac"]); ntd.links.new(bsd.outputs["BSDF"], mxsd.inputs[1]); ntd.links.new(trd.outputs["BSDF"], mxsd.inputs[2])
    ntd.links.new(mxsd.outputs["Shader"], od.inputs["Surface"])
    bm_d = bmesh.new(); nu_d, nv_d = 8, 5
    for _ in range(85):
        az, u = rng.uniform(0.0, math.tau), rng.uniform(0.06, 1.0)
        r_lat = (0.004 + 0.042 * (u ** 0.85)) * math.sqrt(rng.uniform(0.08, 1.0))
        rad, elong = rng.uniform(0.00045, 0.00108), rng.uniform(1.15, 1.95)
        ctr = Vector((r_lat * math.cos(az), r_lat * math.sin(az), 0.010 + 0.145 * u))
        rm_d = Vector((ctr.x, ctr.y, max(0.04, ctr.z))).normalized().to_track_quat("Z", "Y").to_matrix()
        rgs = [[bm_d.verts.new(ctr + (rm_d @ Vector((math.sin(th) * math.cos(a) * rad, math.sin(th) * math.sin(a) * rad, math.cos(th) * rad * elong)))) for iu in range(nu_d) for a in (math.tau * iu / nu_d,)] for iv in range(1, nv_d) for th in (math.pi * iv / nv_d,)]
        pt, pb = bm_d.verts.new(ctr + (rm_d @ Vector((0.0, 0.0, rad * elong)))), bm_d.verts.new(ctr + (rm_d @ Vector((0.0, 0.0, -rad * elong))))
        for iu in range(nu_d):
            i1 = (iu + 1) % nu_d
            bm_d.faces.new((pt, rgs[0][iu], rgs[0][i1])).smooth = True; bm_d.faces.new((rgs[-1][i1], rgs[-1][iu], pb)).smooth = True
        for iv in range(len(rgs) - 1):
            for iu in range(nu_d): i1 = (iu + 1) % nu_d; bm_d.faces.new((rgs[iv][iu], rgs[iv + 1][iu], rgs[iv + 1][i1], rgs[iv][i1])).smooth = True
    bm_d.normal_update()
    me_d = bpy.data.meshes.new("Mesh_VFX_TabSpritzDrops"); me_d.materials.append(m_dr); bm_d.to_mesh(me_d); bm_d.free()
    ob_d = bpy.data.objects.new("VFX_P18_V5Q2_TabSpritzDrops", me_d); ob_d.location, ob_d.rotation_euler = vent_w, rot_m.to_euler("XYZ")
    ob_d.visible_shadow = False; col.objects.link(ob_d)
    for fr, sxy, sz, dz in ((f_pop, 0.25, 0.18, 0.0), (f_pop + 4, 0.72, 0.68, 0.004), (1290, 1.00, 1.02, 0.012), (1296, 1.15, 1.12, 0.020), (1304, 1.28, 1.16, 0.026)):
        ob_d.scale, ob_d.location = Vector((sxy, sxy, sz)), vent_w + up_w * dz
        ob_d.keyframe_insert("scale", frame=fr); ob_d.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(ob_d, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob_d, [(f_pop, 1304)], total_frames=tf)
    return {"spritz_mist": ob_m.name, "spritz_drops": ob_d.name, "legacy_specks_hidden": hid_legacy}


def _polish_beat6b_eyes_and_smirk(rig: Any, body: Any, C: Any, tf: int) -> dict[str, int]:
    """Kill f1260/1290 Popeye wink & sour frown; symmetrical open eyes across 6B + earlier f1380 smirk (0.000mm sip/hand delta!)."""
    f_6b, sk_cnt, bone_cnt = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), 0, 0
    if body is not None and body.data and body.data.shape_keys:
        sk = body.data.shape_keys; kbs = sk.key_blocks; ad = sk.animation_data
        def _clear_sk_range(kn: str, f0: int, f1: int) -> None:
            if not (ad and ad.action): return
            dp = f'key_blocks["{kn}"].value'
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                if fc.data_path == dp:
                    for i in range(len(fc.keyframe_points) - 1, -1, -1):
                        if f0 <= float(fc.keyframe_points[i].co.x) <= f1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                    fc.update()
        # Symmetrical open eyes at 1260/1290/1320 (|blink_L-blink_R|=0), ZERO frown, sip mouth (1340..1370) untouched, earlier f1380 smirk!
        for kn, (r0, r1), kvs in (
            ("FACS_Wink_R", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1278, 0.0), (1290, 0.0), (1320, 0.0), (1350, 0.0), (tf, 0.0))),
            ("FACS_Wink_L", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1278, 0.0), (1290, 0.0), (1320, 0.0), (1350, 0.0), (tf, 0.0))),
            ("FACS_Blink_Both", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1265, 0.0), (1268, 0.90), (1273, 0.0), (1290, 0.0), (1320, 0.0), (1324, 0.0), (1327, 0.92), (1332, 0.0), (1350, 0.0), (1380, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_BrowFurrow", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1278, 0.06), (1290, 0.0), (1320, 0.0), (1350, 0.0), (1380, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_BrowUp_Outer", (f_6b, tf), ((f_6b, 0.16), (1260, 0.18), (1278, 0.22), (1290, 0.30), (1312, 0.20), (1320, 0.18), (1350, 0.20), (1380, 0.26), (1410, 0.30), (tf, 0.26))),
            ("FACS_BrowUp_Inner", (f_6b, tf), ((f_6b, 0.04), (1260, 0.04), (1278, 0.06), (1290, 0.12), (1312, 0.04), (1320, 0.02), (1350, 0.0), (1380, 0.04), (1410, 0.06), (tf, 0.04))),
            ("FACS_NoseScrunch", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1278, 0.0), (1290, 0.04), (1312, 0.0), (1320, 0.0), (1350, 0.0), (tf, 0.0))),
            ("FACS_NeckTension", (f_6b, tf), ((f_6b, 0.0), (1260, 0.0), (1290, 0.04), (1320, 0.0), (tf, 0.0))),
            ("FACS_CheekSquint_L", (f_6b, tf), ((f_6b, 0.0), (1290, 0.0), (1350, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_CheekSquint_R", (f_6b, tf), ((f_6b, 0.0), (1290, 0.0), (1350, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_EyeWide_L", (f_6b, tf), ((f_6b, 0.14), (1260, 0.14), (1278, 0.16), (1290, 0.20), (1320, 0.16), (1344, 0.08), (1350, 0.10), (1366, 0.10), (1380, 0.16), (1410, 0.16), (tf, 0.16))),
            ("FACS_EyeWide_R", (f_6b, tf), ((f_6b, 0.14), (1260, 0.14), (1278, 0.16), (1290, 0.20), (1320, 0.16), (1344, 0.08), (1350, 0.10), (1366, 0.10), (1380, 0.16), (1410, 0.16), (tf, 0.16))),
            ("FACS_LipCornerDown", (f_6b, 1338), ((f_6b, 0.0), (1260, 0.0), (1278, 0.0), (1290, 0.0), (1320, 0.0), (1336, 0.0))),
            ("FACS_LipCornerDown", (1372, tf), ((1372, 0.0), (1380, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_LipPress", (f_6b, 1338), ((f_6b, 0.0), (1260, 0.0), (1278, 0.04), (1290, 0.0), (1320, 0.0), (1336, 0.0))),
            ("FACS_LipPress", (1372, tf), ((1372, 0.0), (1380, 0.0), (1410, 0.0), (tf, 0.0))),
            ("FACS_Smirk_Cheeky", (f_6b, 1338), ((f_6b, 0.14), (1260, 0.16), (1278, 0.18), (1290, 0.22), (1312, 0.14), (1320, 0.12), (1336, 0.04))),
            ("FACS_Smirk_Cheeky", (1370, tf), ((1372, 0.24), (1380, 0.58), (1396, 0.64), (1412, 0.68), (tf, 0.62))),
            ("FACS_Smile_Big", (f_6b, 1338), ((f_6b, 0.02), (1260, 0.04), (1290, 0.08), (1320, 0.04), (1336, 0.0))),
            ("FACS_Smile_Big", (1370, tf), ((1372, 0.04), (1380, 0.24), (1396, 0.34), (1412, 0.40), (tf, 0.36))),
        ):
            if (kb := kbs.get(kn)) is None: continue
            _clear_sk_range(kn, r0, r1)
            for fr, val in kvs: kb.value = float(val); kb.keyframe_insert("value", frame=fr)
            sk_cnt += 1
        SA.set_fcurve_interp(sk, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(sk, "CONSTANT", frames=(288, 432, f_6b - 1))
    if rig is not None and rig.animation_data and rig.animation_data.action:
        act, slot = rig.animation_data.action, getattr(rig.animation_data, "action_slot", None)
        cuts = tuple(int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", (84, 288, 432, 1254)))
        def _rekey_bone_6b(bn: str, kvs: tuple[tuple[int, float, float], ...], f_min: int) -> None:
            pb, b = rig.pose.bones.get(bn), rig.data.bones.get(bn)
            if pb is None or b is None: return
            dp = f'pose.bones["{bn}"].rotation_quaternion'
            fcs = [fc for fc in SA.iter_action_fcurves(act, slot) if fc.data_path == dp]
            for fc in fcs:
                for i in range(len(fc.keyframe_points) - 1, -1, -1):
                    if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                fc.update()
            mr = b.matrix_local.to_3x3(); pb.rotation_mode = "QUATERNION"
            for fr, rx, rz in kvs:
                qn = (mr.inverted() @ Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
                pb.rotation_quaternion = qn; pb.keyframe_insert("rotation_quaternion", frame=fr)
            Q3TP._fix_quat_continuity(rig, (bn,), cuts)
        # Symmetrical open upper eyelids (1260/1290/1320) & live gaze tracking Can #12 -> lens
        lid_kvs = ((f_6b, -1.2, 0.0), (1260, -1.2, 0.0), (1265, -1.0, 0.0), (1268, 13.0, 0.0), (1273, -1.2, 0.0), (1278, -1.2, 0.0), (1290, -1.5, 0.0), (1312, -1.2, 0.0), (1320, -1.2, 0.0), (1324, -1.0, 0.0), (1327, 13.2, 0.0), (1332, -1.0, 0.0), (1344, 0.8, 0.0), (1350, 1.4, 0.0), (1366, 0.8, 0.0), (1380, -1.4, 0.0), (1412, -1.5, 0.0), (tf, -1.3, 0.0))
        for bn, kvs in (
            ("orbicularis03.L", lid_kvs), ("orbicularis03.R", lid_kvs),
            ("eye.L", ((f_6b, 5.2, -7.2), (1260, 5.4, -7.4), (1278, 5.8, -7.8), (1290, 2.4, -5.8), (1312, 4.6, -6.4), (1320, 5.2, -6.8), (1334, 3.6, -5.4), (1344, 3.2, -5.8), (1350, 2.6, -4.6), (1366, 3.0, -5.4), (1380, -1.0, -5.8), (1412, 1.8, -8.8), (tf, 1.0, -7.2))),
            ("eye.R", ((f_6b, 5.2,  1.2), (1260, 5.4,  1.0), (1278, 5.8,  0.6), (1290, 2.4,  2.6), (1312, 4.6,  2.0), (1320, 5.2,  1.6), (1334, 3.6,  3.0), (1344, 3.2,  2.6), (1350, 2.6,  3.8), (1366, 3.0,  3.0), (1380, -1.0,  2.6), (1412, 1.8, -0.4), (tf, 1.0,  1.2))),
        ):
            _rekey_bone_6b(bn, kvs, f_6b); bone_cnt += 1
    return {"sk_updated": sk_cnt, "eye_lid_bones": bone_cnt}


def apply_p18_v5q2_hero(scene: Any, col: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Apply V5Q3 Beat 6B sternum push, soft mist, symmetrical eyes/smirk, left-hand tab-pop, head tilt & micro-polish."""
    st_skin = _fix_beat6b_sternum_and_wet_skin(hero, C, tf)
    st_spritz = _build_beat6b_tab_spritz(scene, col, hero.get("held_can12"), C, tf)
    st_face = _polish_beat6b_eyes_and_smirk(hero.get("rig"), hero.get("body"), C, tf)
    st_q3 = Q3TP.apply_p18_v5q3_tab_pop_and_polish(scene, col, hero, C, tf)
    return {"sternum_wet": st_skin, "spritz": st_spritz, "face": st_face, "v5q3": st_q3}
