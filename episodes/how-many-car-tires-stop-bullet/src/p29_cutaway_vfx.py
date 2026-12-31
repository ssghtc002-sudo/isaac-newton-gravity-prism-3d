"""p29_cutaway_vfx.py — S3-29 Solid Cutaway Steel Belts, Bores, Curling Wires, Continuous Macro Rig & Climax Polish (<= 235L)."""
from __future__ import annotations

import math, random
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import p29_shaders_and_tires as P29T  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402


def build_cutaway_steel_and_bores(col: Any, C: Any, M: dict[str, Any]) -> dict[str, list[Any]]:
    """Build multi-layer braided steel belts, exposed cut wire ends, torn penetration bores, 28 curling wires & needle sparks."""
    belts, peels, bores, sparks = [], [], [], []
    r1, r2 = float(C.TIRE_RAD) - 0.0155, float(C.TIRE_RAD) - 0.0115
    for ti, ctr in enumerate(C.STACK_TIRE_CENTERS):
        bm = bmesh.new()
        for rb, sgn in ((r1, 1.0), (r2, -1.0)):
            for wi in range(14):
                xw = -0.080 + wi * (0.084 / 13.0)
                pts = [Vector((xw + 0.0014 * math.sin(22.0 * (math.tau * k / 80.0) * sgn), rb * math.cos(math.tau * k / 80.0), rb * math.sin(math.tau * k / 80.0))) for k in range(80)]
                for k in range(80):
                    p0, p1 = pts[k], pts[(k + 1) % 80]; tv = (p1 - p0).normalized(); uv = Vector((1.0, 0.0, 0.0)); vv = tv.cross(uv).normalized()
                    c0 = [bm.verts.new(p0 + (uv * math.cos(a) + vv * math.sin(a)) * 0.0013) for a in (0.0, 2.094, 4.188)]
                    c1 = [bm.verts.new(p1 + (uv * math.cos(a) + vv * math.sin(a)) * 0.0013) for a in (0.0, 2.094, 4.188)]
                    for j in range(3): bm.faces.new((c0[j], c0[(j + 1) % 3], c1[(j + 1) % 3], c1[j]))
            # Bright CNC-machined cross-section steel wire end nubs glittering right along the X=+0.0032 cut face!
            for k in range(96):
                th = math.tau * k / 96.0
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0015, radius2=0.0013, depth=0.0042, matrix=Matrix.Translation((0.0028, rb * math.cos(th), rb * math.sin(th))) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
        ob = P29T.bm_obj(col, f"Prop_P29_SteelBelts_T{ti + 1}", bm, [M["wire"]], smooth=True, loc=ctr, mb=False)
        SA.keyframe_visibility(ob, [(564, 1122)], total_frames=C.STACK_DROP_FRAME); belts.append(ob)

    # Recessed 180deg Half-U Cutaway Bore Troughs STRICTLY in X<=+0.0012m (OPEN toward +X camera -> ZERO bullet occlusion!)
    for tag, yc, zc, ln, f_on in (("T1Front", C.Y_T1_FRONT + 0.012, C.Z_LINE, 0.024, 565), ("Seam12", C.Y_SEAM_12, C.Z_LINE, 0.040, 742),
                                  ("T2Rear", C.Y_SEAM_23 - 0.012, C.Z_LINE - 0.006, 0.024, 922), ("T3Pocket", C.Y_STOP - 0.010, C.Z_LINE - 0.009, 0.030, 956)):
        bm_b = bmesh.new(); n_u = 14; prev_in: list[Any] = []; prev_out: list[Any] = []
        for s_i in range(7):
            u = s_i / 6.0; yv = -0.5 * ln + ln * u
            rad = 0.0078 + 0.0034 * (1.0 - math.sin(math.pi * u)); r_out = rad + 0.0022
            ri, ro = [], []
            for k in range(n_u + 1):
                th = 0.5 * math.pi + math.pi * (k / float(n_u))  # pi/2 .. 3*pi/2 => cos(th) <= 0 strictly!
                jag = 0.0012 * math.sin(5 * k + s_i) if 0 < k < n_u else 0.0
                ri.append(bm_b.verts.new((0.0012 + rad * math.cos(th), yv, (rad + jag) * math.sin(th))))
                ro.append(bm_b.verts.new((0.0012 + r_out * math.cos(th), yv, (r_out + jag) * math.sin(th))))
            if s_i > 0:
                mi_in = 0 if 1 <= s_i <= 5 else 1
                for k in range(n_u):
                    bm_b.faces.new((prev_in[k], prev_in[k + 1], ri[k + 1], ri[k])).material_index = mi_in
                    bm_b.faces.new((prev_out[k + 1], prev_out[k], ro[k], ro[k + 1])).material_index = 1
                bm_b.faces.new((prev_in[0], ri[0], ro[0], prev_out[0])).material_index = 1
                bm_b.faces.new((prev_out[-1], ro[-1], ri[-1], prev_in[-1])).material_index = 1
            prev_in, prev_out = ri, ro
        bo = P29T.bm_obj(col, f"Hero_P29_CutBore_{tag}", bm_b, [M["hole"], M["cut"]], smooth=True, loc=(0.0, yc, zc), mb=False)
        SA.keyframe_visibility(bo, [(f_on, 1122)], total_frames=C.STACK_DROP_FRAME); bores.append(bo)

    # 32 Thick (1.25..1.50mm) Bright Brushed-Silver Curling Steel Belt Strands (16 at T1/T2 peaking by f750; 16 at T2/T3 f936..1122)
    rng = random.Random(2907)
    for wi in range(32):
        is23 = wi >= 16; idx_loc = (wi - 16) if is23 else wi
        y0 = (float(C.Y_SEAM_23) + (0.014 if idx_loc >= 8 else 0.001)) if is23 else (float(C.Y_SEAM_12) + (0.007 if idx_loc >= 8 else -0.005))
        z0 = float(C.Z_LINE) - (0.009 if is23 else 0.0) + rng.uniform(-0.022, 0.022)
        x0 = rng.uniform(0.0025, 0.0085)  # Strictly proud of X=+0.002 cut plane -> catches bright silver light, never buried!
        bm_w, n_s, ca, ln, rings_w = bmesh.new(), 20, (math.tau * idx_loc / 16.0) + rng.uniform(-0.22, 0.22), rng.uniform(0.042, 0.078), []
        curl_dir = 1.0 if wi % 2 == 0 else -1.0
        r_base = rng.uniform(0.00125, 0.00150)  # Thicker 1.25..1.50mm metallic silver steel strands!
        for si in range(n_s):
            u = si / float(n_s - 1); ang = ca + (3.8 if is23 else 3.1) * u * curl_dir
            px = x0 + 0.016 * (u ** 0.80) + 0.008 * math.sin(ang) * u
            py = ln * u * (0.62 if is23 else 0.88) - (0.016 * (u ** 2.3) if is23 else 0.010 * (u ** 2.1))
            pz = 0.026 * math.cos(ang) * (u ** 0.92) + 0.010 * math.sin(2.0 * ang) * u
            rw = r_base * (1.0 - 0.30 * u)
            rings_w.append([bm_w.verts.new((px + rw * math.cos(a), py, pz + rw * math.sin(a))) for a in (0.0, 1.047, 2.094, 3.142, 4.189, 5.236)])
        for si in range(n_s - 1):
            for j in range(6): bm_w.faces.new((rings_w[si][j], rings_w[si][(j + 1) % 6], rings_w[si + 1][(j + 1) % 6], rings_w[si + 1][j]))
        ob_w = P29T.bm_obj(col, f"VFX_P29_PeelWire_{wi:02d}", bm_w, [M["wire"]], smooth=True, loc=(0.0, y0, z0), mb=True)
        # T1/T2 wires start right at f736..739 and reach FULL visible splayed curl by f747..751 (dramatic at f750!)
        f_on = (936 + idx_loc * 2) if is23 else (736 + (idx_loc % 4))
        f_pk = min(1070, f_on + 16) if is23 else (747 + (idx_loc % 5))
        f_off = 1122 if is23 else 930
        for fr, sc, rx, ry in ((f_on, 0.14, 0.0, 0.0), (f_pk, 1.08, rng.uniform(-0.32, 0.32), rng.uniform(-0.48, 0.48)), (f_off, 1.02, rng.uniform(-0.42, 0.42), rng.uniform(-0.62, 0.62))):
            ob_w.scale, ob_w.rotation_euler = Vector((sc, sc, sc)), Euler((rx, ry, 0.0), "XYZ")
            ob_w.keyframe_insert("scale", frame=fr); ob_w.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob_w, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob_w, [(f_on, f_off)], total_frames=C.STACK_DROP_FRAME); peels.append(ob_w)

    # Needle-thin fiery amber steel-wire sparks (ZERO chunky glowing white blobs!)
    for grp, orig, f0, cnt, sd in (("S12", Vector((0.008, C.Y_SEAM_12 + 0.010, C.Z_LINE)), 740, 14, 295),
                                   ("S23", Vector((0.008, C.Y_SEAM_23 + 0.012, C.Z_LINE - 0.008)), 950, 14, 296)):
        rs = random.Random(sd)
        for si in range(cnt):
            bm_sp = bmesh.new(); lh, rm = rs.uniform(0.0045, 0.0095), 0.00038
            vt, vb = bm_sp.verts.new((0, 0, lh)), bm_sp.verts.new((0, 0, -lh))
            rg = [bm_sp.verts.new((rm * math.cos(math.tau * k / 6), rm * math.sin(math.tau * k / 6), 0.0)) for k in range(6)]
            for k in range(6): bm_sp.faces.new((rg[k], rg[(k + 1) % 6], vt)); bm_sp.faces.new((rg[(k + 1) % 6], rg[k], vb))
            ob_s = P29T.bm_obj(col, f"VFX_P29_WireSpark_{grp}_{si:02d}", bm_sp, [M["spark"]], smooth=False, loc=orig, mb=False)
            ob_s.visible_shadow = ob_s.visible_glossy = False; ob_s.rotation_mode = "QUATERNION"
            fa = f0 + rs.randint(0, 8); life = rs.randint(6, 14); fb = min(1050 if grp == "S23" else 790, fa + life)
            vel = Vector((rs.uniform(0.35, 1.4), rs.uniform(0.55, 2.2), rs.uniform(-0.4, 1.1)))
            for fr in range(fa, fb + 1, 2):
                dt = (fr - fa) / 60.0; p = orig + vel * dt + Vector((0, 0, -4.9 * dt * dt))
                vc = vel + Vector((0, 0, -9.8 * dt))
                ob_s.location = p; ob_s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vc.normalized())
                sc = max(0.15, 1.0 - (fr - fa) / float(max(1, life))); ob_s.scale = Vector((sc, sc, sc))
                ob_s.keyframe_insert("location", frame=fr); ob_s.keyframe_insert("rotation_quaternion", frame=fr); ob_s.keyframe_insert("scale", frame=fr)
            SA.keyframe_visibility(ob_s, [(fa, fb)], total_frames=C.STACK_DROP_FRAME); sparks.append(ob_s)
    return {"steel_belts": belts, "peel_wires": peels, "cut_bores": bores, "wire_sparks": sparks}


def upgrade_bullet_mushroom_and_tumble(bullet: Any, tracker: Any, C_mod: Any) -> None:
    """Kill f917..919 strobe (continuous BEZIER across cutaway cuts), amplify copper-nose mushrooming & wire-snag tumble."""
    tf = int(C_mod.TOTAL_FRAMES)
    SA.set_fcurve_interp([bullet, tracker], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([bullet, tracker], "CONSTANT", frames=list(C_mod.BULLET_TELEPORT_PRE_FRAMES))
    V7HH.clear_fcurves_from(bullet, 734, ("rotation_quaternion",))
    kfs = sorted(set(range(734, 1124, 2)) | {735, 736, 744, 828, 917, 918, 919, 930, 931, 952, 1056, 1074, 1122})
    spin, prev_p, prev_q = 0.0, Vector(C_mod.bullet_pos_at(734.0)), None
    for fr in kfs:
        if fr > tf: continue
        pos = Vector(C_mod.bullet_pos_at(float(fr)))
        spin += max(0.0, (pos - prev_p).y) * (math.tau / 0.14); prev_p = pos
        pitch_d, yaw_d = C_mod.bullet_tumble_deg_at(float(fr))
        q_tumb = Euler((math.radians(pitch_d), spin, math.radians(yaw_d)), "YXZ").to_quaternion().normalized()
        if prev_q is not None and q_tumb.dot(prev_q) < 0.0: q_tumb = -q_tumb
        prev_q = q_tumb.copy(); bullet.rotation_mode = "QUATERNION"; bullet.rotation_quaternion = q_tumb
        bullet.keyframe_insert("rotation_quaternion", frame=fr)
    SA.set_fcurve_interp(bullet, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(bullet, "CONSTANT", frames=list(C_mod.BULLET_TELEPORT_PRE_FRAMES))
    if bullet.data and getattr(bullet.data, "shape_keys", None) and "Mushroom" in bullet.data.shape_keys.key_blocks:
        kb = bullet.data.shape_keys.key_blocks["Mushroom"]
        L, R, y_off = float(C_mod.BULLET_LEN), float(C_mod.BULLET_RAD), 0.5 * float(C_mod.BULLET_LEN)
        for idx, v in enumerate(bullet.data.vertices):
            av, uc, wc = float(v.co.y - y_off), float(v.co.x), float(v.co.z)
            ang, rn = math.atan2(wc, uc), min(1.0, math.hypot(uc, wc) / max(1e-5, R))
            da = -0.0054 * (SA.smoothstep(-0.48 * L, 0.0, av) ** 1.15) * (1.0 + rn * 0.14 * math.sin(5.0 * ang + 1.0))
            rsc = 1.0 + 0.72 * SA.smoothstep(-0.52 * L, -0.14 * L, av) * (1.0 + 0.16 * math.sin(5.0 * ang + 0.6) + 0.10 * math.cos(7.0 * ang - 1.2))
            kb.data[idx].co = Vector((uc * rsc, av + y_off + da, wc * rsc))
        for fr, vl in ((1, 0.0), (736, 0.0), (820, 0.34), (960, 0.72), (1056, 0.94), (1074, 1.00), (1122, 1.00), (1123, 0.0)):
            kb.value = vl; kb.keyframe_insert("value", frame=min(tf, fr))
        SA.set_fcurve_interp(bullet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")


def build_continuous_cutaway_lights(
    scene: Any, col: Any, tracker: Any, steel_objs: list[Any], tf: int, cut_tires: list[Any] | None = None,
) -> dict[str, Any]:
    """Continuous light-linked cutaway rig (dual bright silver wire rims + hub rim) + constant Glock key/rim (f390..395, 522..525)."""
    del scene
    ll_st = bpy.data.collections.get("LL_P29_SteelWiresOnly") or bpy.data.collections.new("LL_P29_SteelWiresOnly")
    for ob in steel_objs:
        if ob is not None and ob.name not in ll_st.objects: ll_st.objects.link(ob)
    ll_ct = bpy.data.collections.get("LL_P29_CutTiresOnly") or bpy.data.collections.new("LL_P29_CutTiresOnly")
    for ob in (cut_tires or ()):
        if ob is not None and ob.name not in ll_ct.objects: ll_ct.objects.link(ob)
    ll_b = next((c for c in bpy.data.collections if "bulletonly" in c.name.lower()), None)
    out: dict[str, Any] = {}
    for k, nm, loc, en, kelv, sx, sy, spr, gloss, diff, spec, llc in (
        ("cut_key", "L_P29_Cut_Key", Vector((0.36, -0.14, 0.18)), 1.9, 4400.0, 0.26, 0.20, 82.0, False, 0.78, 0.0, None),
        ("steel_rim", "L_P29_Cut_SteelRim", Vector((0.26, -0.14, 0.16)), 4.8, 5800.0, 0.14, 0.34, 72.0, True, 0.28, 2.20, ll_st),
        ("steel_rim2", "L_P29_Cut_SteelRim2", Vector((0.24, 0.18, 0.14)), 4.2, 5400.0, 0.12, 0.32, 70.0, True, 0.22, 2.00, ll_st),
        ("bullet_rim", "L_P29_Cut_BulletRim", Vector((0.11, -0.06, 0.08)), 2.4, 3200.0, 0.06, 0.06, 60.0, True, 0.25, 1.60, ll_b),
        ("alloy_rim", "L_P29_Cut_AlloyRim", Vector((0.38, 0.02, 0.10)), 5.0, 5400.0, 0.28, 0.28, 78.0, True, 0.42, 1.50, ll_ct),
    ):
        P29T.rm_obj(nm)
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape = "SQUARE" if abs(sx - sy) < 1e-4 else "RECTANGLE"
        ld.size, ld.size_y, ld.energy = sx, sy, 0.0
        for a, v in (("use_temperature", True), ("temperature", kelv), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(spr)), ("diffuse_factor", diff), ("specular_factor", spec)):
            if hasattr(ld, a): setattr(ld, a, v)
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy = tracker, loc, False, gloss
        lo.rotation_euler = (-loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        for a in ("visible_transmission", "visible_volume_scatter"):
            if hasattr(lo, a): setattr(lo, a, False)
        if llc is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = llc
        col.objects.link(lo)
        for fr, ev in ((1, 0.0), (563, 0.0), (564, en), (1122, en), (1123, 0.0), (tf, 0.0)):
            ld.energy = ev; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
        SA.keyframe_visibility(lo, [(564, 1122)], total_frames=tf); out[k] = lo
    # Keep constant rich key/rim lighting on Glock during rewind (f390..395) & Shot-2 pre-fire (f522..525) while protecting f1..12!
    for l_nm, boost_en, post_en in (("L_W4_GlockKey", 26.0, 22.0), ("L_W4_GlockRim", 24.0, 20.0)):
        if (gl := bpy.data.objects.get(l_nm)) is not None and gl.data:
            en0 = float(gl.data.energy)
            for fr, ev in ((1, en0), (12, en0), (378, boost_en), (395, boost_en), (520, boost_en), (525, boost_en),
                           (526, en0), (528, post_en), (563, post_en), (564, 0.0), (1122, 0.0), (1123, en0), (tf, en0)):
                gl.data.energy = ev; gl.data.keyframe_insert("energy", frame=fr)
            SA.set_fcurve_interp(gl.data, "CONSTANT", data_paths=("energy",))
    return out


def polish_headshot_climax(scene: Any, rig: Any, cam: Any, f_shot: int, tf: int) -> dict[str, Any]:
    """Clamp f1264 flash <=2.0W (spec OFF!), align recoil+cam coaxially on V7_HeadHole_Axis (tan wall shines through!), raise smoke."""
    import studio_wave4_hero as W4HERO  # type: ignore[import-not-found]
    f_imp = min(tf, int(f_shot) + 3)

    # 1. Clamp L_V6_HeadshotFlash <= 2.0W warm pinpoint, glossy/specular OFF -> ZERO forehead washout & 100% jet-black pupils at f1264!
    if (fl := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and fl.data:
        fl.location = fl.location + Vector((0.0, -0.14, 0.05))
        fl.data.color, fl.data.shadow_soft_size = (1.0, 0.65, 0.25), 0.025
        fl.visible_glossy = False
        if hasattr(fl.data, "specular_factor"): fl.data.specular_factor = 0.0
        V7HH.clear_fcurves_from(fl.data, 1, ("energy",))
        for fr_l, e_l in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 2.0), (f_imp + 1, 1.2), (f_imp + 3, 0.35), (f_imp + 5, 0.0)):
            fl.data.energy = e_l; fl.data.keyframe_insert("energy", frame=max(1, min(tf, fr_l)))
        V7HH.set_const_fcurves(fl.data, ("energy",), {1})
    if (br := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and br.data:
        br.data.energy = 2.2
        if hasattr(br.data, "diffuse_factor"): br.data.diffuse_factor = 0.0
        if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and hasattr(br, "light_linking"):
            ll_hb = bpy.data.collections.get("LL_P29_HeadBulletOnly") or bpy.data.collections.new("LL_P29_HeadBulletOnly")
            if hb.name not in ll_hb.objects: ll_hb.objects.link(hb)
            br.light_linking.receiver_collection = ll_hb
    if (ms := bpy.data.materials.get("Mat_V6_HeadShockRing")) is not None and ms.node_tree:
        nt = ms.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tr, em, lw, pw, tc, ns, mr, m1, m2, lp, mx1, mx2 = (
            n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeEmission",
                           "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeTexCoord", "ShaderNodeTexNoise",
                           "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeLightPath",
                           "ShaderNodeMixShader", "ShaderNodeMixShader")
        )
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.95, 0.86, 1.0), 0.55
        lw.inputs["Blend"].default_value, pw.operation, pw.inputs[1].default_value = 0.28, "POWER", 3.2
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 4.0
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.25, 0.80
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.20, 1.0
        m1.operation = m2.operation = "MULTIPLY"; m2.inputs[1].default_value = 0.105
        for a, b in ((lw.outputs["Fresnel"], pw.inputs[0]), (tc.outputs["Object"], ns.inputs["Vector"]),
                     (ns.outputs["Fac"], mr.inputs["Value"]), (pw.outputs["Value"], m1.inputs[0]),
                     (mr.outputs["Result"], m1.inputs[1]), (m1.outputs["Value"], m2.inputs[0]),
                     (m2.outputs["Value"], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]),
                     (em.outputs["Emission"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]),
                     (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]),
                     (mx2.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)
    for ob in list(bpy.data.objects):
        if ob.name.startswith("V6_HeadShock_") and ob.type == "MESH":
            bm = bmesh.new(); nu, nv, rm, tr_r = 64, 12, 0.017, 0.00085
            grid = [[bm.verts.new(((rm + tr_r * math.cos(b)) * math.cos(a), (rm + tr_r * math.cos(b)) * math.sin(a), tr_r * math.sin(b))) for j in range(nv) for b in (math.tau * j / nv,)] for s in range(nu) for a in (math.tau * s / nu,)]
            for s in range(nu):
                for j in range(nv): bm.faces.new((grid[s][j], grid[(s + 1) % nu][j], grid[(s + 1) % nu][(j + 1) % nv], grid[s][(j + 1) % nv])).smooth = True
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
            me = ob.data; bm.to_mesh(me); bm.free(); me.update()
            ob.visible_glossy = ob.visible_diffuse = ob.visible_shadow = False

    # 2. Reduce head/neck/spine settle recoil tilt-back by ~8deg (keeps sharp impact snap, settles upright for clear coaxial see-through!)
    if rig is not None and rig.pose:
        rec_b = ("head", "neck01", "neck02", "spine02", "spine03", "spine04")
        scene.frame_set(max(1, f_imp - 1)); bpy.context.view_layer.update()
        pq = {bn: rig.pose.bones[bn].rotation_quaternion.copy().normalized() for bn in rec_b if bn in rig.pose.bones}
        V7HH.clear_fcurves_from(rig, f_imp, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in rec_b))
        for bn, q0 in pq.items():
            pb = rig.pose.bones[bn]; pb.rotation_quaternion = q0.copy(); pb.keyframe_insert("rotation_quaternion", frame=max(1, f_imp - 1))
        pts = [(min(tf, f_imp + 2), -8.5, -3.2, -1.8, 0.0, 0.0), (min(tf, f_imp + 5), -13.0, -4.8, -3.2, 0.0, 0.0),
               (min(tf, f_imp + 11), -5.4, -2.0, -1.5, 0.0, 0.0), (min(tf, f_imp + 18), -5.0, -1.8, -1.3, 0.0, 0.0)]
        f_s0 = min(tf, f_imp + 22); span = max(1, tf - f_s0)
        for fr in sorted(set(range(f_s0, tf + 1, 6)) | {tf}):
            u, dt = (fr - f_s0) / float(span), (fr - f_imp) / 60.0; env = math.exp(-1.15 * u)
            pts.append((fr, -4.8 + 1.0 * u + (0.65 * math.sin(dt * 14.5) + 0.35 * math.cos(dt * 8.8)) * (0.4 + 0.6 * env),
                        -1.8 + 0.4 * u + 0.25 * math.sin(dt * 11.5), -1.3 + 0.4 * u + 0.2 * math.sin(dt * 4.5),
                        0.45 * math.sin(dt * 10.5) * (0.4 + 0.6 * env), 0.40 * math.cos(dt * 7.5) * (0.45 + 0.55 * env)))
        seen = set()
        for fr, hr, nr, sr, hy, hz in pts:
            if fr in seen: continue
            seen.add(fr)
            for bn, rx, ry, rz in (("head", hr, hy, hz), ("neck01", nr * 0.6, hy * 0.3, hz * 0.3), ("neck02", nr * 0.4, 0.0, 0.0),
                                   ("spine04", sr * 0.25, 0.0, 0.0), ("spine03", sr * 0.42, 0.0, 0.0), ("spine02", sr * 0.33, 0.0, 0.0)):
                W4HERO._set_bone_q(rig, bn, rx, ry, rz, fr, pq)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")

    # 3. Coaxial Camera Alignment on V7_HeadHole_Axis across f1266..1332 -> lit tan concrete wall shines straight through center of hole!
    ax = bpy.data.objects.get("V7_HeadHole_Axis"); max_ang = 99.0
    if ax is not None and cam is not None and cam.data:
        scene.frame_set(f_shot); bpy.context.view_layer.update()
        dist_cu = max(0.85, (cam.matrix_world.translation - ax.matrix_world.translation).length)
        lens_cu = float(cam.data.lens)
        use_q = (cam.rotation_mode == "QUATERNION")
        # Record pre-alignment poses at f1260..1265 so shot-entry & bullet-in-flight stay untouched!
        orig_p = {}
        for fr in range(f_shot, min(tf, f_imp + 3) + 1):
            scene.frame_set(fr); bpy.context.view_layer.update()
            orig_p[fr] = (cam.location.copy(), cam.rotation_quaternion.copy() if use_q else cam.rotation_euler.copy())
        V7HH.clear_fcurves_from(cam, f_imp + 2, ("location", "rotation_euler", "rotation_quaternion"))
        V7HH.clear_fcurves_from(cam.data, f_imp + 2, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
        prev_q, angs = None, []
        for fr in sorted(set(range(f_imp + 2, tf + 1, 2)) | {f_imp + 3, f_imp + 5, f_imp + 12, tf}):
            scene.frame_set(fr); bpy.context.view_layer.update()
            ap = ax.matrix_world.translation.copy()
            az = (ax.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
            u_co = SA.smoothstep(float(f_imp + 1), float(f_imp + 6), float(fr))
            # Place camera strictly on the -az tunnel ray at dist_cu (0.0deg coaxial -> straight through hole to lit tan wall!)
            coax_loc = ap - az * (dist_cu * (1.0 - 0.025 * SA.smoothstep(float(f_imp + 6), float(tf), float(fr))))
            loc = orig_p[min(orig_p, key=lambda k: abs(k - fr))][0].lerp(coax_loc, u_co) if u_co < 0.999 else coax_loc
            look_pt = ap - Vector((0.0, 0.0, 0.145))  # Centered head+shoulders portrait framing (crown <= 0.84 NDC!)
            q = (look_pt - loc).normalized().to_track_quat("-Z", "Y")
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q, cam.location = q.copy(), loc; cam.keyframe_insert("location", frame=fr)
            if use_q: cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
            else: cam.rotation_euler = q.to_euler(cam.rotation_mode); cam.keyframe_insert("rotation_euler", frame=fr)
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens_cu, 5.6, max(0.25, (loc - ap).length)
            for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
            if fr >= f_imp + 5: angs.append(math.degrees(math.acos(max(-1.0, min(1.0, abs(az.dot((ap - loc).normalized())))))))
        SA.set_fcurve_interp([cam, cam.data], "BEZIER", handle_type="AUTO_CLAMPED")
        V7HH.set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), {max(1, f_shot - 1)})
        V7HH.set_const_fcurves(cam.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), {max(1, f_shot - 1)})
        max_ang = round(max(angs), 2) if angs else 99.0

        # 4. Raise smoke emitter slightly to TOP rim of forehead hole so tan garage wall shines clearly through hole center!
        up_loc = (ax.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
        for i in range(3):
            if (sm := bpy.data.objects.get(f"V7_HoleSmoke_{i}")) is not None:
                ad = getattr(sm, "animation_data", None)
                if ad and ad.action:
                    for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
                        if fc.data_path == "location" and 0 <= fc.array_index < 3:
                            d_off = float(up_loc[fc.array_index] * 0.0085)
                            for kp in fc.keyframe_points: kp.co.y += d_off; kp.handle_left.y += d_off; kp.handle_right.y += d_off
                            fc.update()
                else: sm.location = sm.location + up_loc * 0.0085
    return {"coax_max_deg": max_ang}
