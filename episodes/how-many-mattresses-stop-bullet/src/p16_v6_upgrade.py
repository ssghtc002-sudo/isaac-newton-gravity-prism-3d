"""p16_v6_upgrade.py — S3-16 Mattresses V6R2 Cinema Overhaul (<= 345L): full-frame translucent teardown, 0 blue VFX, f/7.1 Bullet-Cam & Beat 6 headshot."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_hero_acting as ACT, p16_v4_upgrade as V4UP, p16_v5q4_cutaway_xray as Q4C, p16_xray_coils as XRAY  # noqa: E402
import studio_animation as SA, studio_v6_cinema as V6  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_LENS_EXTRA_KEYS = ("titaniumbezel", "opticrim", "opticalglass", "outerfacade", "filledinterior", "pocketsleeves", "foamwrap", "xrayshredbatting", "stepladder", "wooden_ladder", "p16_tower_")
_LEGACY_HIDE_EXACT = ("Hero_P16_XRay_PocketCoilArray", "Hero_P16_XRay_HeroClipCoil_F786", "Hero_P16_XRay_HeroClipCoil_Y455", "Hero_P16_XRay_HeroClipCoil_F864", "V4_P16_M3CatchCoil", "Hero_P16_XRay_TornFibers", "L_V5_P16_XRayFacadeKey", "L_V4_P16_XRayCavityFill", "L_V5_P16_XRayBacklight")

def _hide_tree_perm(obj: Any) -> int:
    if obj is None: return 0
    cnt = 0
    for ob in (obj, *getattr(obj, "children_recursive", ())):
        V6._hide_permanently(ob); cnt += 1
        if ob.type == "LIGHT" and ob.data is not None: ob.data.animation_data_clear(); ob.data.energy = 0.0
    return cnt

def _kf_const_win(nt: Any, val_nd: Any, f0: int, f1: int, tf: int) -> None:
    for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (min(tf, f1 + 1), 0.0), (tf, 0.0)):
        val_nd.outputs[0].default_value = float(val); val_nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT")

def _kill_lens_and_legacy_clutter(scene: Any, props: dict[str, Any], C: Any, tf: int) -> dict[str, int]:
    """Kill circular X-ray lens, opaque interior slabs, old circular-clipped coils, stepladder & bed tower."""
    killed_lens = V6.kill_circular_xray_lens(scene, extra_keys=_LENS_EXTRA_KEYS)
    hidden = len(killed_lens) + sum(_hide_tree_perm(bpy.data.objects.get(nm)) for nm in _LEGACY_HIDE_EXACT)
    for ob in list(bpy.data.objects):
        if any(k in ob.name.lower() for k in ("stepladder", "wooden_ladder", "p16_tower_", "prop_p16_bed", "prop_p16_headboard", "foldingladder")): hidden += _hide_tree_perm(ob)
    for k in ("ladder", "tower_root", "tower_duvet"): hidden += _hide_tree_perm(props.get(k))
    if (fg := bpy.data.objects.get("V5_P16_FG_DoorJambBokeh")) is not None: SA.keyframe_visibility(fg, [C.BEATS["1B_FLIPPED_MATTRESS"], C.BEATS["3_THREE_MATTRESS_STACK"]], total_frames=tf)
    for ob in bpy.data.objects:
        if ob.name.startswith("V4_P16_CatchDebris_") or ob.name == "V4_P16_CatchFoamDust":
            V4UP._clear_keys_from(ob, 1, paths={"hide_render", "hide_viewport"}); SA.keyframe_visibility(ob, [(1177, 1228)], total_frames=tf)
    return {"killed_lens": len(killed_lens), "hidden_legacy": hidden}

def _splice_full_shell_xray(mat: Any, tint_rgb: tuple[float, float, float], edge_a: float, core_a: float, f0: int, f1: int, tf: int) -> bool:
    """Switch outer mattress shell to low-opacity warm architectural X-ray during `f0..f1` (backface-culled, zero milky veil!)."""
    if mat is None or not mat.use_nodes or not mat.node_tree: return False
    nt = mat.node_tree
    if nt.nodes.get("V6_FullXRaySwitch") is not None: return True
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked: return False
    orig_sock = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0]); n = nt.nodes.new
    tr_x, lp, geo, m_bp, lw, mp, bs_x, mx_v, mx_s, mx_sw, sw = (n(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMath", "ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue"))
    sw.name, m_bp.operation, m_bp.use_clamp, lw.inputs["Blend"].default_value, mp.clamp = "V6_FullXRaySwitch", "MAXIMUM", True, 0.28, True
    mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = float(core_a), float(edge_a)
    bs_x.inputs["Base Color"].default_value, bs_x.inputs["Roughness"].default_value, bs_x.inputs["Specular IOR Level"].default_value = (*tint_rgb, 1.0), 0.55, 0.14
    _kf_const_win(nt, sw, f0, f1, tf)
    for s, d in ((lw.outputs["Facing"], mp.inputs["Value"]), (mp.outputs["Result"], mx_v.inputs["Fac"]), (tr_x.outputs["BSDF"], mx_v.inputs[1]), (bs_x.outputs["BSDF"], mx_v.inputs[2]), (lp.outputs["Is Shadow Ray"], m_bp.inputs[0]), (geo.outputs["Backfacing"], m_bp.inputs[1]), (m_bp.outputs["Value"], mx_s.inputs["Fac"]), (mx_v.outputs["Shader"], mx_s.inputs[1]), (tr_x.outputs["BSDF"], mx_s.inputs[2]), (sw.outputs[0], mx_sw.inputs["Fac"]), (orig_sock, mx_sw.inputs[1]), (mx_s.outputs["Shader"], mx_sw.inputs[2]), (mx_sw.outputs["Shader"], out.inputs["Surface"])): nt.links.new(s, d)
    return True

def _splice_burnished_copper_xray(bul: Any, f0: int, f1: int, tf: int) -> bool:
    """Switch bullet jacket to rich dark burnished copper ONLY during `f0..f1` (protects locked 10/10 Bullet-Cam frames!)."""
    mat = next((m for m in (getattr(bul.data, "materials", ()) if (bul and bul.data) else ()) if m and "copper" in m.name.lower()), None)
    if mat is None or not mat.use_nodes or not mat.node_tree: return False
    nt = mat.node_tree
    if nt.nodes.get("V6_XRayCopperSwitch") is not None: return True
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked: return False
    orig_bs, orig_sock = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None), out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])
    bs_c, mx_c, sw_c = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeValue")
    sw_c.name = "V6_XRayCopperSwitch"; XRAY._set_bsdf(bs_c, **{"Base Color": (0.95, 0.42, 0.12, 1.0), "Metallic": 0.98, "Roughness": 0.14, "Anisotropic": 0.52})
    if orig_bs is not None and orig_bs.inputs["Normal"].is_linked: nt.links.new(orig_bs.inputs["Normal"].links[0].from_socket, bs_c.inputs["Normal"])
    _kf_const_win(nt, sw_c, f0, f1, tf)
    for s, d in ((sw_c.outputs[0], mx_c.inputs["Fac"]), (orig_sock, mx_c.inputs[1]), (bs_c.outputs["BSDF"], mx_c.inputs[2]), (mx_c.outputs["Shader"], out.inputs["Surface"])): nt.links.new(s, d)
    return True

def _dim_bedroom_lights_xray(f0: int, f1: int, tf: int, mult: float = 0.40) -> int:
    """Dim bedroom key/fill/practical lights to `mult` ONLY during `f0..f1` (100% untouched outside `f0..f1`)."""
    skip, dimmed = ("bullet", "spark", "teardown", "xray", "eye", "muzzle", "rewind", "rembrandt", "headshot", "catchlight"), 0
    for ob in bpy.data.objects:
        if ob.type != "LIGHT" or (ld := ob.data) is None or any(k in ob.name.lower() for k in skip) or getattr(getattr(ld, "cycles", None), "is_portal", False): continue
        ad = ld.animation_data
        fc = next((c for c in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if c.data_path == "energy"), None) if (ad and ad.action) else None
        if fc is not None:
            e_pre, e0, e1, e_post = float(fc.evaluate(f0 - 1)), float(fc.evaluate(f0)), float(fc.evaluate(f1)), float(fc.evaluate(min(tf, f1 + 1)))
            if max(e0, e1) <= 1e-4: continue
            for kp in fc.keyframe_points:
                if f0 < float(kp.co.x) < f1: kp.co.y *= mult; kp.handle_left.y *= mult; kp.handle_right.y *= mult
            for fr, val in ((f0 - 1, e_pre), (f0, e0 * mult), (f1, e1 * mult), (min(tf, f1 + 1), e_post)): ld.energy = val; ld.keyframe_insert("energy", frame=int(fr))
            for kp in fc.keyframe_points:
                if abs(float(kp.co.x) - float(f0 - 1)) < 0.25 or abs(float(kp.co.x) - float(f1)) < 0.25: kp.interpolation = "CONSTANT"
            fc.update(); dimmed += 1
        elif float(ld.energy) > 1e-4:
            e0 = float(ld.energy)
            for fr, val in ((1, e0), (f0 - 1, e0), (f0, e0 * mult), (f1, e0 * mult), (min(tf, f1 + 1), e0), (tf, e0)): ld.energy = val; ld.keyframe_insert("energy", frame=int(fr))
            SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); dimmed += 1
    return dimmed


def _build_full_frame_teardown(col: Any, gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Full-frame translucent 3-mattress slow-mo teardown: warm low-alpha shells, dark gunmetal coils, 1.85x copper bullet & tan wisps."""
    f0, f1, zl = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]), float(C.Z_LINE)
    f_cc, f_tumb, f_wrap, f_stp = int(C.EV["coil_clip"]), int(C.EV["tumble_90"]), int(C.EV["foam_wrap_start"]), int(C.EV["bullet_stop"])
    stack_root, lens_root = xray.get("stack_root"), xray.get("lens_root")

    # 1. Low-opacity warm architectural X-ray shells (no milky 3-mattress veil!) + keep M1..M3 visible 561..tf
    V6.make_full_shell_xray_material("Mat_V6_P16_MattressShellXRay", tint_rgb=(0.45, 0.39, 0.32), edge_alpha=0.14, core_alpha=0.015)
    stack_ms = list(props.get("stack_mattresses") or ()) or [bpy.data.objects.get(f"P16_Stack_M{i}") for i in (1, 2, 3)]
    m_pip_src = bpy.data.materials.get("Mat_P16_NavyPiping")
    m_pip_stk = bpy.data.materials.get("Mat_V6_P16_StackPiping") or (m_pip_src.copy() if m_pip_src else None)
    if m_pip_stk is not None: m_pip_stk.name = "Mat_V6_P16_StackPiping"; _splice_full_shell_xray(m_pip_stk, (0.36, 0.31, 0.25), 0.18, 0.025, f0, f1, tf)
    spliced = 0
    for ob in (o for o in stack_ms if o is not None):
        V4UP._clear_keys_from(ob, 1, paths={"hide_render", "hide_viewport"}); SA.keyframe_visibility(ob, [(561, tf)], total_frames=tf)
        if ob.data and len(ob.data.materials) >= 1 and _splice_full_shell_xray(ob.data.materials[0], (0.45, 0.39, 0.32), 0.14, 0.015, f0, f1, tf): spliced += 1
        if m_pip_stk is not None and ob.data and len(ob.data.materials) >= 2: ob.data.materials[1] = m_pip_stk

    # 2. Dark tempered gunmetal steel PBR helical coils filling all 3 translucent mattresses (M1, M2, M3)
    m_st = bpy.data.materials.get("Mat_V6_P16_HelicalSteel") or bpy.data.materials.new("Mat_V6_P16_HelicalSteel")
    m_st.use_nodes = True; nt_s = m_st.node_tree; nt_s.nodes.clear()
    out_s, bs_s, tc_s, ns_s, bmp_s = (nt_s.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    if stack_root is not None: tc_s.object = stack_root
    ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, bmp_s.inputs["Strength"].default_value, bmp_s.inputs["Distance"].default_value = 240.0, 5.0, 0.08, 0.00018
    for s, d in ((tc_s.outputs["Object"], ns_s.inputs["Vector"]), (ns_s.outputs["Fac"], bmp_s.inputs["Height"]), (bmp_s.outputs["Normal"], bs_s.inputs["Normal"]), (XRAY._mix_c(nt_s, ns_s.outputs["Fac"], (0.18, 0.20, 0.24, 1.0), (0.22, 0.24, 0.28, 1.0)), bs_s.inputs["Base Color"]), (bs_s.outputs["BSDF"], out_s.inputs["Surface"])): nt_s.links.new(s, d)
    XRAY._set_bsdf(bs_s, **{"Base Color": (0.20, 0.22, 0.26, 1.0), "Metallic": 0.95, "Roughness": 0.22, "Anisotropic": 0.55})

    m_spans = ((float(C.Y_STACK_FRONT) + 0.018, float(C.Y_M2_FRONT) - 0.018), (float(C.Y_M2_FRONT) + 0.018, float(C.Y_M3_FRONT) - 0.018), (float(C.Y_M3_FRONT) + 0.018, float(C.Y_STACK_BACK) - 0.018))
    bm_bg = bmesh.new()
    for mi, (ya, yb) in enumerate(m_spans):
        for cz in (0.54, 0.68, 0.82, 1.08):
            for cx in (-0.16, -0.05, 0.06): XRAY._sweep_helix(bm_bg, cx, cz, ya, yb, lambda u: 0.036 - 0.011 * math.sin(math.pi * u), 0.0022, 5.5, n_st=64, n_rg=8, ph0=mi * 1.1 + cz * 7.0 + cx * 9.0, flat_ends=True)
        for cx in (-0.16, -0.095): XRAY._sweep_helix(bm_bg, cx, zl, ya, yb, lambda u: 0.034 - 0.010 * math.sin(math.pi * u), 0.0022, 5.5, n_st=64, n_rg=8, ph0=mi * 1.7 + cx * 11.0, flat_ends=True)
        for yy in (ya, yb):
            for cx in (-0.16, -0.05, 0.06): XRAY._add_cyl_bar(bm_bg, Vector((cx, yy, 0.50)), Vector((cx, yy, 1.12)), 0.0018, 6, 0)
    bg_coils = XRAY._finish_mesh("V6_P16_FullMattressCoils", bm_bg, [m_st], col, stack_root, shadow=False, smooth=True)
    SA.keyframe_visibility(bg_coils, [(f0, f1)], total_frames=tf)

    hero_coil_objs: list[Any] = []
    for idx, (tag, (ya, yb), f_hit, y_hit) in enumerate((("M1", m_spans[0], f_cc, float(C.bullet_pos_at(float(f_cc))[1])), ("M2", m_spans[1], f_tumb, float(C.bullet_pos_at(float(f_tumb))[1])), ("M3", m_spans[2], f_stp, float(C.Y_BULLET_STOP)))):
        bm_h = bmesh.new(); XRAY._sweep_helix(bm_h, -0.020, zl + 0.015, ya, yb, lambda u: 0.036 - 0.010 * math.sin(math.pi * u), 0.0025, 6.0, n_st=96, n_rg=10, ph0=0.5 + idx * 0.9, flat_ends=True)
        co = XRAY._finish_mesh(f"V6_P16_HeroCoil_{tag}", bm_h, [m_st], col, stack_root, shadow=False, smooth=True)
        co.shape_key_add(name="Basis", from_mix=False); sk = co.shape_key_add(name="ImpactFlex", from_mix=False)
        for vi, v in enumerate(co.data.vertices):
            w = math.exp(-((v.co.y - y_hit) / 0.042) ** 2) * SA.smoothstep(zl + 0.048, zl - 0.018, v.co.z)
            sk.data[vi].co = Vector((v.co.x - 0.006 * w, v.co.y + 0.022 * w, v.co.z + 0.014 * w))
        for fr in sorted(set([f0, f_hit - 2, f_hit - 1] + list(range(f_hit, min(f1, f_hit + 72) + 1, 2)) + [f1])):
            dt = float(fr - f_hit); sk.value = 0.0 if dt < 0.0 else max(-0.25, min(1.0, 0.78 * math.exp(-dt * 0.055) * math.sin(dt * 0.62) + 0.72 * SA.smoothstep(0.0, 4.0, dt))); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(co.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(co, [(f0, f1)], total_frames=tf); hero_coil_objs.append(co)

    # 3. Prominent 1.85x Rich Dark Burnished Copper Hero Bullet + dramatic broadside tumble (`pitch_x -> -84 deg`, `yaw_z -> -24 deg`)
    bul = gun.get("bullet") or bpy.data.objects.get("Hero_P16_Bullet")
    if bul is not None:
        _splice_burnished_copper_xray(bul, f0, f1, tf); V4UP._clear_keys_from(bul, f0, paths={"scale", "rotation_quaternion"})
        bul.rotation_mode = "QUATERNION"; prev_q, spin, py0 = None, 0.0, float(C.bullet_pos_at(float(f0))[1])
        for fr in range(f0, f1 + 1, 2):
            py = float(C.bullet_pos_at(float(fr))[1]); spin += (py - py0) * (2.0 * math.pi / 0.14) * (1.0 - 0.90 * SA.smoothstep(float(f_wrap), float(f_stp), float(fr))); py0 = py
            ut, us = SA.smoothstep(float(f_cc), float(f_tumb), float(fr)), SA.smoothstep(float(f_wrap), float(f_stp), float(fr))
            q = (Matrix.Rotation(math.radians(-24.0 * ut + 5.0 * math.cos((fr - f_tumb) * 0.042) * (1.0 - us)), 3, "Z") @ Matrix.Rotation(math.radians(-84.0 * ut - 6.0 * math.sin((fr - f_tumb) * 0.048) * (1.0 - us)), 3, "X") @ Matrix.Rotation(spin, 3, "Y")).to_quaternion()
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q, bul.rotation_quaternion, bul.scale = q.copy(), q, Vector((1.85, 1.85, 1.85))
            bul.keyframe_insert("rotation_quaternion", frame=fr); bul.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rotation_quaternion", "scale")); V4UP._set_cut_const(bul, f0 - 1)
    for sp_nm in ("VFX_P16_CoilSparkRoot", "VFX_P16_CoilSparkRoot870"):
        if (sr := bpy.data.objects.get(sp_nm)) is not None: sr.scale = Vector((2.2, 2.2, 2.2))

    # 4. Compact warm matte tan batting/foam wisps cradling behind/around bullet (`x <= -0.008`, alpha <= 0.45 -> NEVER hides bullet!)
    wsp_o = None
    if lens_root is not None:
        m_wsp = Q4C._make_feathered_cotton_tuft_mat("Mat_V6_P16_BattingWisps", lens_root, (0.58, 0.52, 0.44, 1.0), (0.70, 0.64, 0.56, 1.0), max_alpha=0.18)
        m_fmr = Q4C._make_feathered_cotton_tuft_mat("Mat_V6_P16_FoamRibbons", lens_root, (0.54, 0.46, 0.36, 1.0), (0.70, 0.64, 0.56, 1.0), max_alpha=0.18)
        for mf in (m_wsp, m_fmr):
            for nd in mf.node_tree.nodes:
                if nd.type == "MIX_SHADER" and not nd.inputs["Fac"].is_linked: nd.inputs["Fac"].default_value = 0.12
                elif nd.type == "BSDF_PRINCIPLED": XRAY._set_bsdf(nd, **{"Sheen Weight": 0.18, "Subsurface Weight": 0.04, "Roughness": 0.96})
        bm_w, billow = bmesh.new(), []
        for k in range(12):
            u, sgn = (k % 6) / 5.0, (1.0 if k < 6 else -1.0)
            y0, z0, x0 = -0.010 - 0.032 * u, sgn * (0.012 + 0.012 * u), -0.011 - 0.005 * (k % 3)
            rx, ry, rz = 0.0042 + 0.0018 * (k % 2), 0.0085 + 0.0055 * u, 0.0055 + 0.0032 * u
            res = bmesh.ops.create_icosphere(bm_w, subdivisions=2, radius=1.0)
            for v in res["verts"]:
                vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
                w = 0.74 + 0.20 * math.sin(2.6 * vx + 2.1 * vy + k) * math.cos(2.4 * vz - 1.9 * vx - k)
                v.co = Vector((x0 + rx * vx * w, y0 + ry * vy * w, z0 + rz * vz * w))
                billow.append(Vector((x0 - 0.002 + rx * 1.12 * vx * w, 0.004 + y0 * 0.62 + ry * 1.04 * vy * w, z0 * 1.14 + rz * 1.18 * vz * w)))
            for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, (1 if k % 3 == 0 else 0)
        wsp_o = XRAY._finish_mesh("V6_P16_TornBattingWrap", bm_w, [m_wsp, m_fmr], col, lens_root, shadow=False, smooth=True)
        wsp_o.shape_key_add(name="Basis", from_mix=False); sk_b = wsp_o.shape_key_add(name="StopWrap", from_mix=False)
        for idx, co in enumerate(billow[: len(wsp_o.data.vertices)]): sk_b.data[idx].co = co
        for fr, vl, sc in ((755, 0.0, 0.30), (840, 0.15, 0.55), (f_wrap, 0.35, 0.75), (1050, 0.70, 0.88), (f_stp, 1.0, 0.96), (f1, 1.0, 0.94)):
            sk_b.value, wsp_o.scale = vl, Vector((sc, sc, sc)); sk_b.keyframe_insert("value", frame=fr); wsp_o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(wsp_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(wsp_o, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(wsp_o, [(755, f1)], total_frames=tf)

        ll_td = bpy.data.collections.get("LL_V6_P16_TeardownHero") or bpy.data.collections.new("LL_V6_P16_TeardownHero")
        for ob_ll in (o for o in (bul, bg_coils, *hero_coil_objs, wsp_o) if o is not None and ll_td not in o.users_collection): ll_td.objects.link(ob_ll)
        for lname, loc_v, rgb, energy, sz in (("L_V6_P16_TeardownKey", Vector((1.36, -0.42, 0.54)), (1.0, 0.94, 0.86), 28.0, (0.50, 0.38)), ("L_V6_P16_TeardownRim", Vector((0.46, 0.46, -0.30)), (1.0, 0.80, 0.48), 18.0, (0.40, 0.32))):
            ld = bpy.data.lights.new(f"{lname}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sz[0], sz[1], rgb, energy
            if hasattr(ld, "spread"): ld.spread = math.radians(56.0)
            lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera = lens_root, loc_v, False
            lo.rotation_euler = (-loc_v).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
            if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_td
            col.objects.link(lo); SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf)
    return {"shells_xrayed": spliced, "hero_coils": [c.name for c in hero_coil_objs], "dimmed_lights": _dim_bedroom_lights_xray(f0, f1, tf, mult=0.40)}

def _purge_all_blue_complete(scene: Any) -> dict[str, int]:
    """Run `purge_all_blue_effects` + neutralize blue Mach vapor, volumetric shaft, curtain & >5200K blue rims."""
    res, warmed = V6.purge_all_blue_effects(scene), 0
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and (ld := ob.data) is not None:
            if getattr(ld, "use_temperature", False) and float(getattr(ld, "temperature", 5000.0)) > 5250.0: ld.temperature = 5100.0; warmed += 1
            if ld.color[2] > ld.color[0] * 1.04 and "sky" not in ob.name.lower(): ld.color = (1.0, 0.95, 0.88); warmed += 1
    for mnm in ("Mat_P16_MachCone", "Mat_P16_MachCone_V5"):
        if (m := bpy.data.materials.get(mnm)) is not None and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "EMISSION": nd.inputs["Color"].default_value = (0.98, 0.96, 0.92, 1.0)
    if (mc := bpy.data.materials.get("Mat_P16_SheerCurtain")) is not None and mc.use_nodes:
        for nd in mc.node_tree.nodes:
            if nd.type == "BSDF_TRANSLUCENT" and "Color" in nd.inputs: nd.inputs["Color"].default_value = (0.86, 0.84, 0.80, 1.0)
            elif nd.type == "BSDF_PRINCIPLED": nd.inputs["Base Color"].default_value = (0.72, 0.70, 0.66, 1.0)
    for vnm in ("V5_P16_MoonlightShaft", "V4_P16_MoonlightShaftVol"):
        if (vo := bpy.data.objects.get(vnm)) is not None and vo.data and vo.data.materials and (vm := vo.data.materials[0]) and vm.use_nodes:
            for nd in vm.node_tree.nodes:
                if nd.type in ("VOLUME_SCATTER", "VOLUME_PRINCIPLED") and "Color" in nd.inputs: nd.inputs["Color"].default_value = (0.92, 0.90, 0.86, 1.0)
    res["warmed_lights"] = warmed; return res

def _lock_bulletcam_fstop(cam_obj: Any, C: Any) -> int:
    """Lock `f_stop = 7.1` across both Bullet-Cam flight windows while preserving adjacent beat apertures."""
    wins = [(22, 78), (int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    n = V6.enforce_bulletcam_target_visibility(cam_obj, wins, fstop=7.1, restore_fstop=4.5)
    ad = getattr(cam_obj.data, "animation_data", None) if (cam_obj and cam_obj.data) else None
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path != "dof.aperture_fstop": continue
            for kp in fc.keyframe_points:
                if any(a <= int(round(kp.co.x)) <= b for a, b in wins): kp.co.y = kp.handle_left.y = kp.handle_right.y = 7.1
            fc.update()
    for fr_r, fs_r in ((80, 4.5), (696, 7.8), (743, 20.0), (744, 20.0)): cam_obj.data.dof.aperture_fstop = fs_r; cam_obj.data.dof.keyframe_insert("aperture_fstop", frame=fr_r)
    return n

def _build_beat6_headshot_finale(scene: Any, col: Any, hero: dict[str, Any], cam_obj: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beat 6A (`1177..1253` relieved smile behind 3 mattresses) + Beat 6B (`1254..1320` non-gore headshot twist)."""
    rig, body, f_shot = hero["rig"], hero["body"], int(C.EV["headshot_fire"])
    V4UP._clear_keys_from(rig, 1177)
    if body.data.shape_keys: V4UP._clear_keys_from(body.data.shape_keys, 1177)
    for k in ("shirt", "pockets"):
        ob_h = (hero.get("parts") or {}).get(k) or hero.get(k)
        if ob_h and getattr(ob_h, "data", None) and ob_h.data.shape_keys:
            ob_h.data.shape_keys.animation_data_clear()
            for kb_nm in ("SeatedHemLift", "ClimbBackTuck"):
                if (kb := ob_h.data.shape_keys.key_blocks.get(kb_nm)) is not None: kb.value = 0.0
    rt_b = rig.data.bones.get("root"); root_local = Vector(rt_b.head_local[:]) if rt_b else Vector((0.0, 0.0607, 0.9304))
    crouch_pos, z_low = Vector(hero.get("pose_info", {}).get("crouch_pos", (0.0, 0.0, 0.0))), float(C.Z_MATTRESS_TOP) - 0.40
    # Lower both arms & hands cleanly behind Mattress #3 (`Z=0.78m < mattress_top-0.15m`, `Y=1.34m > M3_back+0.21m` -> ZERO clip!)
    a_m3_r = (((0.26, 1.34, z_low), (0.44, 1.54, 0.90), (-3.5, 1.5, 1.0), ((0.0, -0.26, -0.965), (-0.965, 0.0, 0.26))),
              ((-0.26, 1.34, z_low), (-0.44, 1.54, 0.90), (-3.5, -1.5, -1.0), ((0.0, -0.26, -0.965), (0.965, 0.0, 0.26))))
    f_stun = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowUp_Inner": 0.62, "FACS_BrowUp_Outer": 0.38, "FACS_JawOpen_Gasp": 0.26, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_rel = {"FACS_Smile_Big": 0.38, "FACS_Smirk_Cheeky": 0.28, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_grin = {"FACS_Smile_Big": 0.48, "FACS_Smirk_Cheeky": 0.34, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.18, "FACS_BrowUp_Outer": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.96, "FACS_BrowUp_Outer": 0.78, "FACS_JawOpen_Gasp": 0.84, "FACS_NostrilFlare": 0.64, "FACS_NeckTension": 0.88, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    p_b = dict(spine=(0.0, 0.0, 0.0), neck=(-0.8, 0.0, 1.0), head=(0.0, 0.5, 6.0), jaw=0.6, eye_p=1.2, eye_yaw=-1.5, lid=(-2.0, 0.0), arm_l=a_m3_r[0], arm_r=a_m3_r[1], hand_l="soft", hand_r="soft")
    beats6 = sorted([
        (1177, f_stun, {**p_b, "spine": (2.0, 0.0, 0.0), "head": (1.5, 0.0, 5.0), "jaw": 3.0, "eye_p": 4.0, "lid": (-4.5, 0.0), "breath": 0.75}),
        (1194, f_rel, {**p_b, "spine": (-1.5, 0.0, 0.0), "head": (-0.8, 0.4, 5.5), "jaw": 1.6, "eye_p": 2.0, "breath": -0.90}),
        *ACT._blink(1210, f_grin, {**p_b, "spine": (-1.0, 0.0, 0.0), "head": (-0.4, 0.6, 6.5), "jaw": 0.8, "breath": 0.45}),
        (1232, f_grin, {**p_b, "spine": (-0.6, 0.0, 0.0), "head": (-0.2, 0.8, 7.2), "jaw": 0.8, "breath": -0.35}),
        (1252, f_grin, {**p_b, "spine": (-0.4, 0.0, 0.0), "head": (0.0, 0.8, 7.0), "jaw": 0.6, "breath": 0.30}),
        (f_shot + 2, f_grin, {**p_b, "spine": (-0.4, 0.0, 0.0), "head": (0.0, 0.8, 7.0), "jaw": 0.6, "breath": 0.30}),
        (f_shot + 7, f_shk, {**p_b, "spine": (-7.5, -3.5, 4.0), "neck": (-6.0, 4.0, -5.0), "head": (-19.5, 13.5, -10.5), "jaw": 9.8, "eye_p": -4.0, "eye_yaw": 4.0, "lid": (-5.8, 0.0), "breath": -1.10}),
        (f_shot + 18, f_shk, {**p_b, "spine": (-5.5, -2.2, 2.5), "neck": (-4.0, 2.5, -3.0), "head": (-13.0, 10.0, -7.0), "jaw": 8.6, "eye_p": -2.5, "eye_yaw": 2.5, "lid": (-5.2, 0.0), "breath": -0.80}),
        (tf, f_shk, {**p_b, "spine": (-6.2, -2.6, 3.0), "neck": (-4.5, 3.0, -3.5), "head": (-14.5, 11.0, -8.0), "jaw": 8.8, "eye_p": -3.0, "eye_yaw": 3.0, "lid": (-5.4, 0.0), "breath": -0.85}),
    ], key=lambda x: x[0])
    ad = rig.animation_data; saved_act, saved_slot = (ad.action, getattr(ad, "action_slot", None)) if ad else (None, None); solved, tmp_acts = [], []
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Bedroom_Env"}, rig=rig):
        if ad: ad.action = None
        try:
            for pb in rig.pose.bones: pb.rotation_mode, pb.rotation_quaternion, pb.rotation_euler, pb.location = "QUATERNION", _Q_ID.copy(), Euler((0.0, 0.0, 0.0), "XYZ"), Vector()
            bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}
            for fr, facs, kw in beats6:
                ACT._key_beat(rig, body, fr, pq, crouch_pos, root_local, facs, kw)
                solved.append((fr, rig.location.copy(), rig.rotation_euler.copy(), {pb.name: (pb.rotation_mode, pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.copy()) for pb in rig.pose.bones}))
                if rig.animation_data and rig.animation_data.action not in (None, saved_act): tmp_acts.append(rig.animation_data.action); rig.animation_data.action = None
        finally:
            if ad:
                ad.action = saved_act
                if saved_slot is not None and hasattr(ad, "action_slot"): ad.action_slot = saved_slot
            for ta in set(tmp_acts): bpy.data.actions.remove(ta, do_unlink=True)
        for fr, loc, rot, bpose in solved:
            rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", rot; rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
            for bn, (rm, val) in bpose.items():
                pb = rig.pose.bones[bn]; pb.rotation_mode = rm
                if rm == "QUATERNION": pb.rotation_quaternion = val; pb.keyframe_insert("rotation_quaternion", frame=fr)
                else: pb.rotation_euler = val; pb.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(rig, 1176)
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(body.data.shape_keys, 1176)
    el, er, l_eye, hrim = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), bpy.data.objects.get("V5_EyeCatchlight"), bpy.data.objects.get("L_V5_HeroCoolRim")
    remb = {k: bpy.data.objects.get(nm) for k, nm in (("key", "V4_Rembrandt_Key"), ("fill", "V4_Rembrandt_Fill"), ("rim", "V4_Rembrandt_Rim"))}
    for lo in (l_eye, *remb.values(), hrim):
        if lo is not None: V4UP._clear_keys_from(lo, 1177)
    pq_e = None
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Camera"}, rig=rig):
        for fr in (1177, 1210, 1232, 1252, f_shot + 7, tf):
            scene.frame_set(fr); bpy.context.view_layer.update()
            em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.HERO_EYES_WORLD)
            if l_eye is not None and cam_obj is not None:
                v_cam, c_up, c_rt = (cam_obj.matrix_world.translation - em).normalized(), (cam_obj.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized(), (cam_obj.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
                lp = em + v_cam * 0.48 - c_rt * 0.16 + c_up * 0.22; q = (em - lp).normalized().to_track_quat("-Z", "Y")
                if pq_e is not None and pq_e.dot(q) < 0.0: q = -q
                pq_e, l_eye.location, l_eye.rotation_mode, l_eye.rotation_quaternion = q.copy(), lp, "QUATERNION", q
                l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_quaternion", frame=fr)
            for k, off in (("key", Vector((0.76, -0.82, 0.62))), ("fill", Vector((-1.05, -0.74, 0.24))), ("rim", Vector((-0.78, 0.92, 0.54)))):
                if (lo := remb.get(k)) is not None: lo.location, lo.rotation_euler = em + off, (em - (em + off)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
            if hrim is not None and fr in (1177, tf): hl = Vector((1.22, 1.82, 1.88)); hrim.location, hrim.rotation_euler = hl, (em - hl).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); hrim.keyframe_insert("location", frame=fr); hrim.keyframe_insert("rotation_euler", frame=fr)
    for lo in (l_eye, *remb.values(), hrim):
        if lo is not None: SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(lo, 1176)
    hs_info = V6.build_shocking_headshot_twist(scene, col, rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=tf, cam=cam_obj)
    if "head" in rig.pose.bones:  # Restore QUATERNION mode so Beats 1B..6B quaternion keys stay 100% intact!
        rig.pose.bones["head"].rotation_mode = "QUATERNION"
        if rig.animation_data and (act := rig.animation_data.action):
            for fc in list(SA.iter_action_fcurves(act, getattr(rig.animation_data, "action_slot", None))):
                if fc.data_path == 'pose.bones["head"].rotation_euler':
                    try: act.fcurves.remove(fc)
                    except Exception: [fc.keyframe_points.remove(kp, fast=True) for kp in reversed(list(fc.keyframe_points))]
    for fr, sh in ((1177, 0.36), (1253, 0.36), (f_shot, 0.22), (tf, 0.22)): scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))
    return hs_info

def apply_p16_v6_upgrade(scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any) -> dict[str, Any]:
    """Master V6R2 Cinema Overhaul for S3-16 Mattresses (`TOTAL_FRAMES = 1320`)."""
    _ = env; tf = int(C.TOTAL_FRAMES); scene.frame_start, scene.frame_end = 1, tf; col_v6 = V4UP._ensure_col(scene, "P16_V6_Overhaul")
    clutter, teardown, blue, bcam_n = _kill_lens_and_legacy_clutter(scene, props, C, tf), _build_full_frame_teardown(col_v6, gun, props, xray, C, tf), _purge_all_blue_complete(scene), _lock_bulletcam_fstop(cam_obj, C)
    headshot = _build_beat6_headshot_finale(scene, col_v6, hero, cam_obj, C, tf)
    audit = V6.audit_v6_scene(scene, f_bulletcam=720, f_xray=864, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_start, scene.frame_end = 1, tf; scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[P16 V6] audit={audit} | clutter={clutter} | blue={blue} | bcam={bcam_n}", flush=True)
    return {"clutter": clutter, "teardown": teardown, "blue": blue, "bcam_windows": bcam_n, "headshot": headshot, "audit": audit}
