"""p12_v5_upgrade.py — S3-12 V5 Master Look-Dev, Character, Hard-Surface, Ballistics, Env & Cycles 5.3 Orchestrator (<= 240L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p12_v3_lookdev as P12V3, p12_v4_upgrade as V4UP, p12_xray_snowball as XRAY  # noqa: E402
import p12_v5_ballistics as P12V5BAL, p12_v5_env_lighting as P12V5ENV  # noqa: E402
import studio_animation as SA, studio_bullet_cinema as SBC, studio_compositor as SCOMP  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_hard_surface as V5HS  # noqa: E402


def _smootherstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (float(x) - float(e0)) / max(1e-9, float(e1) - float(e0))))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def _adjust_beat6c_camera_v5(cam_obj: Any, C: Any) -> dict[str, Any]:
    """Pull Beat 6C camera back/up 9% for unclipped hands while preserving V5 diopter 1/d rack, handheld & f/2.8->2.2."""
    if cam_obj is None: return {"adjusted": False}
    cam_obj.data.sensor_fit = "VERTICAL"
    tf, b6c0 = int(C.TOTAL_FRAMES), int(C.BEATS.get("6C_DUVET_SLEEP", (1285, 1440))[0])
    V4UP._clear_keys_from(cam_obj, b6c0); V4UP._clear_keys_from(cam_obj.data, b6c0)
    cam_obj.rotation_mode, prev_q = "QUATERNION", None
    spent_p, eyes_p = Vector((-0.020, 1.040, 0.992)), Vector(C.HERO_EYES_WORLD)
    for fr in sorted(set(range(b6c0, tf + 1, 2)) | {b6c0, 1300, 1336, 1350, 1410, tf}):
        cp = C.camera_pose_at(float(fr)); loc0, tgt0 = Vector(cp["loc"]), Vector(cp["tgt"])
        tgt1 = tgt0 + Vector((0.0, 0.0, -0.040)); loc1 = tgt1 + (loc0 - tgt0) * 1.11 + Vector((0.0, 0.0, 0.024))
        fwd = (tgt1 - loc1).normalized(); q = fwd.to_track_quat("-Z", "Y")
        roll = float(cp.get("roll_deg", 0.0))
        if abs(roll) > 1e-4: q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ q
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q, cam_obj.location, cam_obj.rotation_quaternion = q.copy(), loc1, q
        cam_obj.keyframe_insert("location", frame=fr); cam_obj.keyframe_insert("rotation_quaternion", frame=fr)
        d_foc = float(SBC.diopter_focus_lerp((loc1 - spent_p).length, (loc1 - eyes_p).length, _smootherstep(1300.0, 1336.0, float(fr))))
        cam_obj.data.lens, cam_obj.data.dof.aperture_fstop, cam_obj.data.dof.focus_distance = float(cp["lens"]) * 0.90, float(cp["fstop"]), max(0.05, d_foc)
        cam_obj.data.keyframe_insert("lens", frame=fr); cam_obj.data.keyframe_insert("dof.aperture_fstop", frame=fr); cam_obj.data.keyframe_insert("dof.focus_distance", frame=fr)
    SA.set_fcurve_interp([cam_obj, cam_obj.data], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([cam_obj, cam_obj.data], "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    return {"adjusted": True, "start_frame": b6c0, "sensor_fit": cam_obj.data.sensor_fit}


def _upgrade_hard_surface_v5(gun_info: dict[str, Any] | None) -> dict[str, Any]:
    """Upgrade GOYAL S MO ZEV/TTI Glock 9mm, brass casing, spent bullet & X-ray bronze bezel to V5 Tangent PBR."""
    glock_objs = gun_info.get("gun_meshes") if isinstance(gun_info, dict) else None
    st = V5HS.upgrade_glock_v5_materials(glock_objs)
    st.update(V5HS.upgrade_glock_v5_materials())  # Catch brass casing & any unlinked Glock sub-materials
    for mnm, preset, ax, rng, aniso, oil in (
        ("Mat_V4_P12_SpentBulletCopper", "copper", "Y", (0.10, 0.20), 0.52, 0.10),
        ("Mat_Goyal_Antique_Brass", "brass", "Y", (0.16, 0.30), 0.38, 0.06),
        ("Mat_P12_XRay_BronzeBezel", "bronze", "Y", (0.14, 0.26), 0.55, 0.06),
        ("Mat_P12_RestStainlessSteel", "steel", "Y", (0.14, 0.26), 0.48, 0.06),
    ):
        if (m_x := bpy.data.materials.get(mnm)) is not None:
            V5HS.upgrade_metal_pbr_v5(m_x, preset, "RADIAL", ax, bevel_r=0.0005, oil_coat=oil, r_range=rng, aniso=aniso)
            st[m_x.name] = preset
    return st


def _rekey_vis(ob: Any, windows: list[tuple[int, int]], tf: int) -> None:
    P12V5BAL._clear_fcurves(ob, ("hide_render", "hide_viewport"))
    if windows: SA.keyframe_visibility(ob, windows, total_frames=tf)
    else: ob.hide_render = ob.hide_viewport = True


def _upgrade_xray_facade_and_snowball(C: Any) -> dict[str, int]:
    """Fine 2K cream-ivory cotton pillowcase facade + shredded fibrous cotton snowball (DISPLACE + SSS + feathered wisps)."""
    _m, _mr, _mc, _cl, _ao, _ryz = P12V5BAL._math, P12V5BAL._mr, P12V5BAL._mix_c, P12V5BAL._clear_links, P12V5BAL._splice_ao, P12V5BAL._rad_yz
    lens_root, facade_root, snow_root = (bpy.data.objects.get(n) for n in ("Hero_P12_XRayLensRoot", "Hero_P12_XRayFacadeRoot", "Hero_P12_SnowballRoot"))
    st, lr, y_front = {"facade": 0, "snowball": 0, "displace": 0, "scale_boost": 0}, float(getattr(C, "XRAY_LENS_RAD", 0.036)), float(getattr(C, "Y_STACK_FRONT", 0.255))
    if (m_fac := bpy.data.materials.get("Mat_P12_XRay_CottonFacade")) is not None and m_fac.node_tree:
        nt = m_fac.node_tree
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            for sock in (bs.inputs["Base Color"], bs.inputs["Normal"], bs.inputs["Roughness"]): _cl(nt, sock)
            tc_f, mp_pbr, mp_wv, mp_fld, sep_f = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeMapping", "ShaderNodeMapping", "ShaderNodeSeparateXYZ"))
            tc_f.object, mp_pbr.inputs["Scale"].default_value, mp_wv.inputs["Rotation"].default_value = facade_root, (26.0, 26.0, 26.0), (0.0, 0.5 * math.pi, 0.0)
            mp_fld.vector_type, mp_fld.inputs["Rotation"].default_value, mp_fld.inputs["Scale"].default_value = "TEXTURE", (0.58, 0.0, 0.0), (1.0, 0.52, 1.85)
            for dst in (mp_pbr, mp_wv, mp_fld, sep_f): nt.links.new(tc_f.outputs["Object"], dst.inputs["Vector"])
            al_fp, nm_fp, ao_fp = XRAY._load_cotton_pbr()
            def _box_tex(fp: Path, cs_name: str) -> Any:
                tx, im = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True); im.colorspace_settings.name = cs_name
                tx.image, tx.projection, tx.projection_blend = im, "BOX", 0.25; nt.links.new(mp_pbr.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
            base_c: Any = (0.92, 0.89, 0.83, 1.0)
            if al_fp:
                bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(_box_tex(al_fp, "sRGB"), bw.inputs["Color"])
                base_c = _mc(nt, 1.0, _mr(nt, bw.outputs["Val"], 0.25, 0.90, 0.92, 1.04), base_c, "MULTIPLY")
            if ao_fp: base_c = _mc(nt, 0.16, base_c, _box_tex(ao_fp, "Non-Color"), "MULTIPLY")
            nm_pbr: Any = None
            if nm_fp:
                nmn = nt.nodes.new("ShaderNodeNormalMap"); nmn.inputs["Strength"].default_value = 0.22
                nt.links.new(_box_tex(nm_fp, "Non-Color"), nmn.inputs["Color"]); nm_pbr = nmn.outputs["Normal"]
            wx, wy, ns_sl, wz, ns_fld = (nt.nodes.new(t) for t in ("ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeTexNoise"))
            for wv, dr, sc in ((wx, "X", 185.0), (wy, "Y", 198.0)):
                wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = "BANDS", dr, sc, 0.45, 2.0
                nt.links.new(mp_wv.outputs["Vector"], wv.inputs["Vector"])
            ns_sl.inputs["Scale"].default_value, ns_sl.inputs["Detail"].default_value, ns_sl.inputs["Roughness"].default_value = 72.0, 5.0, 0.58
            ns_fld.inputs["Scale"].default_value, ns_fld.inputs["Detail"].default_value, ns_fld.inputs["Roughness"].default_value, ns_fld.inputs["Distortion"].default_value = 2.8, 3.0, 0.48, 0.55
            wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", 360.0
            for src, dst in ((tc_f.outputs["Object"], ns_sl), (tc_f.outputs["Object"], wz), (mp_fld.outputs["Vector"], ns_fld)): nt.links.new(src, dst.inputs["Vector"])
            wv_h = _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "ADD", wx.outputs["Fac"], wy.outputs["Fac"]), 0.36), _m(nt, "MULTIPLY", ns_sl.outputs["Fac"], 0.28), True)
            pp = _m(nt, "PINGPONG", _m(nt, "SUBTRACT", sep_f.outputs["Y"], y_front), 0.055)
            seam_m = _mr(nt, pp, 0.0, 0.0068, 1.0, 0.0)
            seam_h = _m(nt, "SUBTRACT", 1.0, _m(nt, "ADD", _m(nt, "MULTIPLY", seam_m, 0.72), _m(nt, "MULTIPLY", _mr(nt, pp, 0.0, 0.0018, 0.30, 0.0), wz.outputs["Fac"]), True), True)
            bmp_f, bmp_s, bmp_w = (nt.nodes.new("ShaderNodeBump") for _ in range(3))
            bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = 0.52, 0.0068
            bmp_s.inputs["Strength"].default_value, bmp_s.inputs["Distance"].default_value = 0.58, 0.0028
            bmp_w.inputs["Strength"].default_value, bmp_w.inputs["Distance"].default_value = 0.24, 0.00045
            nt.links.new(ns_fld.outputs["Fac"], bmp_f.inputs["Height"]); nt.links.new(seam_h, bmp_s.inputs["Height"]); nt.links.new(wv_h, bmp_w.inputs["Height"])
            if nm_pbr is not None: nt.links.new(nm_pbr, bmp_f.inputs["Normal"])
            nt.links.new(bmp_f.outputs["Normal"], bmp_s.inputs["Normal"]); nt.links.new(bmp_s.outputs["Normal"], bmp_w.inputs["Normal"]); nt.links.new(bmp_w.outputs["Normal"], bs.inputs["Normal"])
            col_w = _mc(nt, 1.0, _mc(nt, 1.0, base_c, _mr(nt, wv_h, 0.0, 1.0, 0.94, 1.03, False), "MULTIPLY"), _mr(nt, ns_fld.outputs["Fac"], 0.22, 0.78, 0.87, 1.05, True), "MULTIPLY")
            col_s = _mc(nt, _m(nt, "MULTIPLY", seam_m, 0.62, True), col_w, (0.52, 0.48, 0.43, 1.0))
            nt.links.new(_mc(nt, _mr(nt, _ryz(nt, lens_root), lr + 0.001, lr + 0.010, 0.26, 0.0), col_s, (0.60, 0.57, 0.52, 1.0)), bs.inputs["Base Color"])
            for k, v in (("Roughness", 0.88), ("Diffuse Roughness", 0.82), ("Sheen Weight", 0.62), ("Sheen Roughness", 0.52), ("Specular IOR Level", 0.05), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            st["facade"] = 1
    for mnm, is_core in (("Mat_P12_SnowballCore", True), ("Mat_P12_SnowballFibers", False)):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.node_tree: continue
        nt = mat.node_tree
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            for sock in (bs.inputs["Base Color"], bs.inputs["Normal"]): _cl(nt, sock)
            tc_s, ns_b, wv_f, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
            tc_s.object = snow_root
            ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, ns_b.inputs["Roughness"].default_value, ns_b.inputs["Distortion"].default_value = 85.0, 10.0, 0.74, 0.65
            wv_f.wave_type, wv_f.bands_direction, wv_f.inputs["Scale"].default_value, wv_f.inputs["Distortion"].default_value, wv_f.inputs["Detail"].default_value = "BANDS", "DIAGONAL", 180.0, 5.2, 6.0
            for k_w, v_w in (("Detail Scale", 2.2), ("Detail Roughness", 0.68)):
                if k_w in wv_f.inputs: wv_f.inputs[k_w].default_value = v_w
            nt.links.new(tc_s.outputs["Object"], ns_b.inputs["Vector"]); nt.links.new(tc_s.outputs["Object"], wv_f.inputs["Vector"])
            fib_h = _m(nt, "ADD", _m(nt, "MULTIPLY", ns_b.outputs["Fac"], 0.55), _m(nt, "MULTIPLY", wv_f.outputs["Fac"], 0.45), True)
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.65, 0.00055) if is_core else (0.48, 0.00032)
            nt.links.new(fib_h, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
            c_lo, c_hi = ((0.80, 0.77, 0.72, 1.0), (0.92, 0.89, 0.84, 1.0)) if is_core else ((0.84, 0.81, 0.76, 1.0), (0.95, 0.93, 0.89, 1.0))
            nt.links.new(_mc(nt, fib_h, c_lo, c_hi), bs.inputs["Base Color"])
            _ao(nt, bs, f"V5_SnowAO_{'C' if is_core else 'F'}", 0.007, 0.74 if is_core else 0.78, only_local=True)
            if hasattr(bs, "subsurface_method"): bs.subsurface_method = "RANDOM_WALK"
            for k, v in (("Roughness", 0.92), ("Diffuse Roughness", 0.88), ("Sheen Weight", 0.90 if is_core else 0.92), ("Sheen Roughness", 0.68), ("Sheen Tint", (0.96, 0.94, 0.90, 1.0)), ("Subsurface Weight", 0.65 if is_core else 0.55), ("Subsurface Scale", 0.008 if is_core else 0.006), ("Subsurface Radius", P12V5BAL._IVORY_SSS), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            if is_core:
                mx_a = next((n for n in nt.nodes if n.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSPARENT" for lk in n.inputs[1].links) and any(lk.from_node.type == "MIX_SHADER" for lk in n.inputs[2].links)), None)
                if mx_a is not None and mx_a.inputs["Fac"].is_linked:
                    m_clip = mx_a.inputs["Fac"].links[0].from_node
                    if m_clip.type == "MATH" and m_clip.inputs[1].is_linked:
                        m_ext = m_clip.inputs[1].links[0].from_node
                        if m_ext.type == "MATH" and m_ext.inputs[0].is_linked:
                            lw, ns_a, sep_r = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
                            lw.inputs["Blend"].default_value = 0.46
                            ns_a.inputs["Scale"].default_value, ns_a.inputs["Detail"].default_value, ns_a.inputs["Roughness"].default_value, ns_a.inputs["Distortion"].default_value = 120.0, 10.0, 0.75, 0.80
                            nt.links.new(tc_s.outputs["Object"], ns_a.inputs["Vector"]); nt.links.new(tc_s.outputs["Object"], sep_r.inputs["Vector"])
                            ang_f = _m(nt, "POWER", _m(nt, "MAXIMUM", _m(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1e-4), 2.2, True)
                            erode = _mr(nt, ns_a.outputs["Fac"], 0.30, 0.72, 0.0, 0.78)
                            rear_f = _m(nt, "MAXIMUM", _mr(nt, sep_r.outputs["Y"], -0.0038, 0.0014, 0.0, 1.0), _mr(nt, ns_a.outputs["Fac"], 0.36, 0.70, 0.0, 1.0), True)
                            _cl(nt, m_ext.inputs[0]); nt.links.new(_m(nt, "MULTIPLY", _m(nt, "MULTIPLY", ang_f, erode, True), rear_f, True), m_ext.inputs[0])
        for nd in nt.nodes:
            if nd.type == "BSDF_TRANSLUCENT": nd.inputs["Color"].default_value = (0.95, 0.92, 0.86, 1.0)
            elif nd.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSLUCENT" for lk in nd.inputs[2].links): nd.inputs["Fac"].default_value = 0.30
            elif (not is_core) and nd.type == "MATH" and nd.operation == "POWER" and abs(float(nd.inputs[1].default_value) - 1.65) < 0.15: nd.inputs[1].default_value = 1.20
            elif (not is_core) and nd.type == "MAP_RANGE":
                f0, f1, t1 = float(nd.inputs["From Min"].default_value), float(nd.inputs["From Max"].default_value), float(nd.inputs["To Max"].default_value)
                if abs(f0 - 0.26) < 0.03 and abs(t1 - 0.20) < 0.05: nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.16, 0.58, 0.36, 0.86
                elif abs(f0 - 0.0120) < 0.0015 and abs(f1 - 0.0165) < 0.0015: nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.028, 0.036
        st["snowball"] += 1
    for onm in ("Hero_P12_XRay_Snowball", "Hero_P12_SnowballFibers"):
        if (ob := bpy.data.objects.get(onm)) is None: continue
        if onm == "Hero_P12_XRay_Snowball":
            ob.visible_shadow = False
            if (sub := ob.modifiers.get("Snowball_Subsurf")) is not None: sub.levels, sub.render_levels = 1, 2
            for mnm_d, tnm, nsc, ndep, dstr in (("V5_CottonTearDisp", "Tex_V5_CottonTear", 0.0020, 4, 0.0020), ("V5_CottonFiberDisp", "Tex_V5_CottonFiber", 0.00062, 5, 0.0011)):
                if mnm_d not in ob.modifiers:
                    tex = bpy.data.textures.get(tnm) or bpy.data.textures.new(tnm, type="CLOUDS")
                    tex.noise_type, tex.noise_scale, tex.noise_depth = "HARD_NOISE", float(nsc), int(ndep)
                    md = ob.modifiers.new(mnm_d, "DISPLACE"); md.texture, md.texture_coords, md.direction, md.mid_level, md.strength = tex, "LOCAL", "NORMAL", 0.5, float(dstr)
                    st["displace"] += 1
        if ob.animation_data and ob.animation_data.action and not ob.get("_v5_r2_snow_boost"):
            for fc in SA.iter_action_fcurves(ob.animation_data.action, getattr(ob.animation_data, "action_slot", None)):
                if fc.data_path == "scale":
                    for kp in fc.keyframe_points:
                        mult = 1.0 + 0.35 * SA.smoothstep(730.0, 870.0, float(kp.co.x))
                        kp.co.y *= mult; kp.handle_left.y *= mult; kp.handle_right.y *= mult
                    fc.update()
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); ob["_v5_r2_snow_boost"] = True; st["scale_boost"] += 1
    return st


def _finalize_r2_ballistics_cleanup(col: Any, C: Any) -> dict[str, Any]:
    """Slash X-ray/4B bullet lights (0.035/0.22/0.045W), upgrade facade/snowball, hide B5 bullet, trim tags & feathers."""
    tf, st = int(C.TOTAL_FRAMES), {"bullet_hidden_b5": 0, "tags_trimmed": 0, "feathers_cleaned": 0, "lights_tuned": 0, "xray_r2": _upgrade_xray_facade_and_snowball(C)}
    (b4b0, b4b1) = (int(x) for x in C.BEATS.get("4B_XRAY_SNOWBALL", (697, 936)))
    (b6a0, b6a1) = (int(x) for x in C.BEATS.get("6A_STARE_BULGE", (1141, 1212)))
    b6b0 = int(C.BEATS.get("6B_CLOCK_555", (1213, 1284))[0])
    cs = -1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0
    # 1. Slash nuclear-white X-Ray lights & dim Beat 4B bullet rims AFTER Step 5 env lighting (authoritative Kelvin/Watts!)
    if (lens_root := bpy.data.objects.get("Hero_P12_XRayLensRoot")) is not None:
        lo_bl = bpy.data.objects.get("L_P12_XRayBacklight")
        if lo_bl is None:
            ld = bpy.data.lights.new("L_P12_XRayBacklight_Data", type="AREA"); lo_bl = bpy.data.objects.new("L_P12_XRayBacklight", ld); col.objects.link(lo_bl)
        ld = lo_bl.data; P12V5BAL._clear_fcurves(ld, ("energy",))
        ld.shape, ld.size, ld.size_y, ld.energy = "SQUARE", 0.105, 0.105, 0.035
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 3200.0, (1.0, 1.0, 1.0)
        if hasattr(ld, "spread"): ld.spread = math.radians(78.0)
        lo_bl.parent, lo_bl.location = lens_root, Vector((-cs * 0.095, 0.0, 0.0))
        lo_bl.rotation_euler = Vector((cs, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_bl.visible_camera = lo_bl.visible_glossy = False
        if hasattr(lo_bl, "visible_volume_scatter"): lo_bl.visible_volume_scatter = False
        _rekey_vis(lo_bl, [(b4b0, b4b1)], tf); st["lights_tuned"] += 1
    for lnm, e_pk, temp_k, loc_v, spr_d in (
        ("L_P12_XRayChamberKey", 0.22, 3800.0, (cs * 0.16, -0.22, 0.28), 68.0),
        ("L_P12_XRayChamberFill", 0.045, 6600.0, (cs * 0.22, 0.22, -0.20), 86.0),
    ):
        if (lo := bpy.data.objects.get(lnm)) is None or lo.data is None: continue
        ld = lo.data; P12V5BAL._clear_fcurves(ld, ("energy",))
        lo.location, lo.rotation_euler = Vector(loc_v), (-Vector(loc_v)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(ld, "spread"): ld.spread = math.radians(spr_d)
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, temp_k, (1.0, 1.0, 1.0)
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        for fr, mult in ((1, 0.0), (b4b0 - 1, 0.0), (b4b0, 0.45), (b4b0 + 4, 1.0), (b4b1 - 6, 1.0), (b4b1, 0.40), (min(tf, b4b1 + 1), 0.0), (tf, 0.0)):
            ld.energy = e_pk * mult; ld.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); st["lights_tuned"] += 1
    if lens_root is not None and (fac_ob := bpy.data.objects.get("Hero_P12_XRay_CottonFacade")) is not None:
        if (old_fk := bpy.data.objects.get("L_P12_XRayFacadeKey")) is not None: bpy.data.objects.remove(old_fk, do_unlink=True)
        ll_fac = bpy.data.collections.get("LL_P12_FacadeOnly") or bpy.data.collections.new("LL_P12_FacadeOnly")
        for ob_ll in list(ll_fac.objects): ll_fac.objects.unlink(ob_ll)
        ll_fac.objects.link(fac_ob)
        ld_fk = bpy.data.lights.new("L_P12_XRayFacadeKey_Data", type="AREA")
        ld_fk.shape, ld_fk.size, ld_fk.size_y, ld_fk.energy = "RECTANGLE", 0.65, 0.65, 0.0
        if hasattr(ld_fk, "use_temperature"): ld_fk.use_temperature, ld_fk.temperature, ld_fk.color = True, 3800.0, (1.0, 1.0, 1.0)
        if hasattr(ld_fk, "spread"): ld_fk.spread = math.radians(118.0)
        lo_fk = bpy.data.objects.new("L_P12_XRayFacadeKey", ld_fk); col.objects.link(lo_fk)
        loc_fk = Vector((cs * 0.56, -0.22, 0.16))
        lo_fk.parent, lo_fk.location = lens_root, loc_fk
        lo_fk.rotation_euler = (Vector((cs * 0.028, 0.0, 0.0)) - loc_fk).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_fk.visible_camera, lo_fk.visible_glossy, lo_fk.visible_diffuse = False, False, True
        for attr in ("visible_transmission", "visible_volume_scatter"):
            if hasattr(lo_fk, attr): setattr(lo_fk, attr, False)
        if hasattr(lo_fk, "light_linking"): lo_fk.light_linking.receiver_collection = ll_fac
        for fr, val in ((1, 0.0), (b4b0 - 1, 0.0), (b4b0, 2.2), (b4b1, 2.2), (min(tf, b4b1 + 1), 0.0), (tf, 0.0)):
            ld_fk.energy = float(val); ld_fk.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(ld_fk, "CONSTANT", data_paths=("energy",)); _rekey_vis(lo_fk, [(b4b0, b4b1)], tf); st["lights_tuned"] += 1
    for lnm, e_full, e_4b in (("L_P12_BulletGoldKey", 1.60, 0.28), ("L_P12_BulletTopStrip", 1.30, 0.22), ("L_P12_BulletCoolRim", 0.90, 0.18), ("L_P12_BulletRearGraze", 0.22, 0.05)):
        if (lo := bpy.data.objects.get(lnm)) is None or lo.data is None: continue
        ld = lo.data; P12V5BAL._clear_fcurves(ld, ("energy",))
        for fr, val in ((1, e_full), (b4b0 - 1, e_full), (b4b0, e_4b), (b4b1, e_4b), (min(tf, b4b1 + 1), e_full), (tf, e_full)):
            ld.energy = float(val); ld.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); st["lights_tuned"] += 1
    if (sb_rl := bpy.data.objects.get("L_P12_SpentBulletRim")) is not None and sb_rl.data is not None:
        if hasattr(sb_rl.data, "use_temperature"): sb_rl.data.use_temperature, sb_rl.data.temperature, sb_rl.data.color = True, 3000.0, (1.0, 1.0, 1.0)
        if hasattr(sb_rl, "visible_volume_scatter"): sb_rl.visible_volume_scatter = False
        st["lights_tuned"] += 1
    # 2. Hide Hero_V27_Bullet during Beat 5..6C (f937..1440) since it is embedded INSIDE Pillow #7's cotton bulge!
    if (bul := bpy.data.objects.get("Hero_V27_Bullet")) is not None:
        _rekey_vis(bul, [(2, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), b4b1)], tf)
        st["bullet_hidden_b5"] = 1
    # 3. Clean 0664 pillow flanks (hide -X tabs always & hide +X tabs during Beat 4A/4B) while keeping Beat 3/5/6A 1..7 tags & 4..7 trim
    b3_0, b4a0, drop_f = int(C.BEATS.get("3_SEVEN_PILLOW_STACK", (469, 618))[0]), int(C.BEATS.get("4A_SHOT2_BULLET_CAM", (619, 696))[0]), int(getattr(C, "STACK_DROP_FRAME", 1260))
    tag_vis_r = [(b3_0, b4a0 - 1), (b4b1 + 1, drop_f - 1)]
    for idx in range(1, 8):
        for suf, wins in (("R", tag_vis_r), ("L", [])):
            for pfx in ("Hero_P12_CornerTag_", "Hero_P12_TagNum_"):
                if (ob := bpy.data.objects.get(f"{pfx}{idx}_{suf}")) is not None: _rekey_vis(ob, wins, tf)
            if idx >= 4 and suf == "R" and (tab := bpy.data.objects.get(f"Hero_P12_CornerTag_{idx}_R")) is not None and not tab.get("_r2_tag_trim"):
                tab.scale = Vector((tab.scale.x * 0.65, tab.scale.y * 0.65, tab.scale.z * 0.65))
                if idx == 7: tab.location, tab.rotation_euler = Vector((tab.location.x + 0.003, tab.location.y - 0.016, tab.location.z - 0.054)), Vector((tab.rotation_euler.x, tab.rotation_euler.y, -0.18))
                tab["_r2_tag_trim"] = True; st["tags_trimmed"] += 1
    # 4. Clear ALL feathers by f1292 (zero wrist-clipping or floating feathers during Beat 6C peaceful sleep!)
    f_p1, f_stp = int(C.EV["pillow1_hit"]), int(C.EV["bullet_stop"])
    for ob in bpy.data.objects:
        if ob.name.startswith("Hero_P12_FinaleFeather_"): _rekey_vis(ob, [(b6a0, b6a1)], tf); st["feathers_cleaned"] += 1
        elif ob.name.startswith("Prop_P12_SettledFeather_"): _rekey_vis(ob, [(b6b0, 1291)], tf); st["feathers_cleaned"] += 1
        elif ob.name == "V4_P12_NoseDriftFeather": _rekey_vis(ob, [], tf); st["feathers_cleaned"] += 1
        elif ob.name.startswith("V4_P12_RBFth1"): _rekey_vis(ob, [(f_p1, 378)], tf); st["feathers_cleaned"] += 1
        elif ob.name.startswith("V4_P12_RBFth7"): _rekey_vis(ob, [(f_stp + 2, 1259)], tf); st["feathers_cleaned"] += 1
    return st


def apply_p12_v5_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master S3-12 V5 pipeline: V4 geometry/physics -> V5 hard-surface/character/ballistics/env -> single AgX + OptiX lock."""
    hero_info, props_info, gun_info, pillows_info = ctx["hero"], ctx["props"], ctx["gun"], ctx["pillows"]
    env_root, tf, (b4b0, b4b1) = ctx.get("env_root"), int(C.TOTAL_FRAMES), C.BEATS.get("4B_XRAY_SNOWBALL", (697, 936))
    hero_flat = {**(hero_info.get("parts") or {}), **hero_info}
    props_root = (props_info.get("props_root") if isinstance(props_info, dict) else None) or env_root
    duvet = (props_info.get("duvet") if isinstance(props_info, dict) else None) or bpy.data.objects.get("Prop_P12_Duvet")

    # 1. Existing V4 geometry, hands, 3:14 AM clock, cuffs, RB feathers/smoke & bedroom weave
    #    (STRICTLY preserves Agent #5 V5 Beat 5/6C acting cascades, skips V4 skin/hair/cloth/Emission=0.18 & double RB bake!)
    hands_st = V4UP._upgrade_gun_hands(scene, gun_info, C)
    clock_st = V4UP._upgrade_clock_314am(col, props_info, C)
    cuff_n = V4UP._cinch_fitted_cuffs(hero_info.get("rig"), hero_flat.get("shirt"))
    cam6c_st = _adjust_beat6c_camera_v5(scene.camera, C)
    _orig_rb_bake = V4UP._fast_bake_v4_physics
    V4UP._fast_bake_v4_physics = lambda *a, **kw: None  # Single authoritative V5 split-impulse/Bullet-Time bake runs in Step 4
    try: phys_st = V4UP._upgrade_physics_and_vfx(scene, col, C, pillows_info, duvet, V4UP._build_spent_bullet_mesh())
    finally: V4UP._fast_bake_v4_physics = _orig_rb_bake
    micro_st = V4CHAR.add_v4_living_micro_motion(hero_info["rig"], start_frame=79, end_frame=tf, breath_amp=0.80, intensity=0.45, seed=12)
    books_n = len(P12V3._add_nightstand_hardcover_books(col, props_root))
    fab_st = P12V3._enrich_duvet_and_pillows(env_root)
    shimmer_st = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene)
    motes = V4CIN.add_atmospheric_dust_motes(scene, (-0.35, 0.85, 1.45), (2.4, 2.2, 1.3), count=85, seed=12, color=(0.88, 0.93, 1.0), emission=0.52, col=col, total_frames=tf)
    for ob in list(motes.get("layers", ())):
        SA.keyframe_visibility(ob, [(1, b4b0 - 1), (max(int(b4b1), 960) + 1, tf)], total_frames=tf)

    # 2. V5 Hard-Surface Glock & Brass Materials (F0/F82, Gabor, Tangent, VDI-30, Thin Film)
    glock_st = _upgrade_hard_surface_v5(gun_info)

    # 3. V5 Photoreal Character Master (Random-Walk Skin, True Eyes + 10:30 DISK Catchlight aimed at Camera_P12, HUANG Hair, Loose Henley)
    char_st = V5CHAR.apply_v5_character_master(
        hero_flat, archetype="rugged_espresso_3day", wardrobe_style="sleep_henley", wet_tzone=0.22, eye_target_obj=scene.camera,
    )

    # 4. V5 Ballistics, Backlit Cotton X-Ray, Oren-Nayar Pillows/Feathers, 3-Stage Morphs, Bullet-Time & Ghost-Slice
    bal_st = P12V5BAL.apply_p12_v5_ballistics(scene, col, C)

    # 5. V5 Architectural Kit, Shell Bevels, Mug, 2K Art, FG Bokeh, Kelvin/Gobo/Portal Lighting & Shaft Isolation
    env_st = P12V5ENV.apply_p12_v5_env_lighting(scene, col, C, env_root=env_root)

    # 5B. R2 Ballistics Cleanup: Slash X-Ray/4B bullet lights, hide B5 bullet, trim tags 4..7 & clear Beat 6C feathers
    r2_st = _finalize_r2_ballistics_cleanup(col, C)

    # 6. Camera Portrait Gate Lock + ONE Single V5 AgX Optical Compositor (Halation + 3D Film Grain) + OptiX 5.3 Lock
    if scene.camera and scene.camera.data:
        scene.camera.data.sensor_fit = "VERTICAL"
    comp_tree = SCOMP.setup_agx_compositor(
        scene, mode="cinema", look="AgX - Medium High Contrast",
        glare_threshold=1.48, glare_maximum=8.0, halation=True, halation_fac=0.09,
        vignette_factor=0.18, grain_fac=0.012, dispersion=0.0,
    )
    scene.view_settings.exposure = 0.0
    V4CIN.apply_cycles53_optix_lock(scene, spp=int(samples), native_720=False)

    return {
        "v4_base": {"hands": hands_st, "clock": clock_st, "cuffs": cuff_n, "cam6c": cam6c_st, "physics": phys_st, "micro": micro_st, "books": books_n, "fabric": fab_st, "shimmer": shimmer_st, "dust_motes": motes["count"]},
        "glock_v5": glock_st,
        "character_v5": char_st,
        "ballistics_v5": bal_st,
        "env_lighting_v5": env_st,
        "r2_cleanup": r2_st,
        "compositor": comp_tree.name if comp_tree else None,
        "samples": int(scene.cycles.samples),
        "sensor_fit": scene.camera.data.sensor_fit if (scene.camera and scene.camera.data) else None,
    }
