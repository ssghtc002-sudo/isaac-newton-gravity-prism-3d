"""p19_v6_upgrade.py — S3-19 Gold Bar V6 Cinema Overhaul (Single Gold Bar, Zero Blue, Full-Bar X-Ray & Headshot Twist; <= 340L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p19_gold_bar as GBAR, p19_hero_acting as ACT, p19_hero_shaders as HSH  # noqa: E402
import studio_animation as SA, studio_v6_cinema as V6CIN  # noqa: E402

_STEEL_HIDE_TOKS = ("steel_ref", "steelbar", "steel_bar", "steelclamp", "steelslot", "p19_steel")
_CHEST_HIDE_PREFS = ("P19_ChestArmor_", "V4_P19_DroppedGoldBar", "V5_P19_DroppedCradle", "V5_P19_SnappedStrapTail_", "V5_P19_FloorImpactCracks", "V4_P19_FloorSlamDust")
_KILL_LIGHTS = ("Light_P19_RewindCyanRim", "L_P19_XRaySteelKey", "L_P19_XRaySteelRim", "L_P19_XRayViseRim")

def _fcurves(id_block: Any) -> list[Any]:
    ad = getattr(id_block, "animation_data", None)
    return list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))) if (ad and ad.action) else []

def _hide_perm(obj: Any) -> None:
    if obj is None: return
    for o in [obj, *getattr(obj, "children_recursive", ())]:
        for fc in _fcurves(o):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points: kp.co.y, kp.interpolation = 1.0, "CONSTANT"
        o.hide_render = o.hide_viewport = True

def _clear_keys_from(id_block: Any, f_min: int, keep_vis: bool = True, dp_prefix: str = "") -> None:
    for fc in _fcurves(id_block):
        if (keep_vis and fc.data_path.startswith("hide_")) or (dp_prefix and not fc.data_path.startswith(dp_prefix)): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()

def _rekey_vis(obj: Any, wins: list[tuple[int, int]], tf: int) -> None:
    if obj is None: return
    for fc in _fcurves(obj):
        if fc.data_path in ("hide_render", "hide_viewport"):
            for i in range(len(fc.keyframe_points) - 1, -1, -1): fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
            fc.update()
    SA.keyframe_visibility(obj, wins, total_frames=tf)

def _remove_second_side_bar(bar: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Permanently hide left steel comparison bar & trim ballistic cradle into clean symmetrical single-bar mount."""
    hidden: list[str] = []
    if (sref := bar.get("steel_ref")) is not None: _hide_perm(sref); hidden.append(sref.name)
    for o in list(bpy.data.objects):
        nl = o.name.lower()
        if any(t in nl for t in _STEEL_HIDE_TOKS) and not any(k in nl for k in ("vault", "bench", "cradle", "door", "bezel", "bullet")):
            _hide_perm(o)
            if o.name not in hidden: hidden.append(o.name)
    cradle, trimmed = bar.get("cradle") or bpy.data.objects.get("P19_Ballistic_Cradle"), False
    if cradle is not None and cradle.type == "MESH" and cradle.data is not None:
        bm, zt, zb, yc = bmesh.new(), float(C.Z_TABLE_TOP), float(C.Z_BAR_BASE), float(C.Y_BAR_CENTER)
        GBAR._add_chamfer_box(bm, 0.0, yc, zt + 0.009, 0.084, 0.072, 0.009, 0.0025, 0)
        for bx in (-0.068, 0.068):
            for by in (yc - 0.054, yc + 0.054):
                GBAR._add_cyl(bm, (bx, by, zt + 0.018), "Z", 0.008, 0.0075, 12, 0); GBAR._add_cyl(bm, (bx, by, zt + 0.026), "Z", 0.006, 0.0052, 6, 0)
        GBAR._add_chamfer_box(bm, 0.0, yc, zt + 0.0365, 0.056, 0.038, 0.0185, 0.002, 0)
        for sx in (-1.0, 1.0):
            GBAR._add_chamfer_box(bm, sx * 0.0505, yc, zb + 0.0275, 0.0105, 0.036, 0.0275, 0.0022, 0); GBAR._add_cyl(bm, (sx * 0.061, yc, zb + 0.028), "X", sx * 0.011, 0.0065, 6, 0)
        GBAR._add_chamfer_box(bm, 0.0, float(C.Y_BAR_BACK) + 0.011, zt + 0.064, 0.054, 0.011, 0.046, 0.0022, 0)
        GBAR._add_chamfer_box(bm, 0.0, float(C.Y_BAR_FRONT) - 0.0085, zt + 0.047, 0.046, 0.0085, 0.029, 0.0020, 0)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(cradle.data); bm.free(); cradle.data.update()
        _rekey_vis(cradle, [(1, tf)], tf); trimmed = True
    return {"hidden_steel": hidden, "single_bar_cradle": trimmed}

def _purge_all_blue_and_cool_washes(scene: Any) -> dict[str, Any]:
    """Call shared V6 blue purge + eliminate ALL cool-Kelvin/blue vault rim lights, rewind rings & cyan trails."""
    st, warmed_l = V6CIN.purge_all_blue_effects(scene), 0
    for o in list(bpy.data.objects):
        nl = o.name.lower()
        if any(k in nl for k in ("rewindring", "rewind_ring", "rewindroot", "rewind_root", "cyan")): _hide_perm(o)
        if o.type != "LIGHT" or not o.data: continue
        ld = o.data
        if o.name in _KILL_LIGHTS or any(k in nl for k in ("rewind", "cyan", "steelkey", "steelrim")):
            ld.animation_data_clear(); ld.energy = 0.0; _hide_perm(o); warmed_l += 1; continue
        if "eyecatchlight" in nl:
            if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, 5000.0
            ld.color = (1.0, 0.98, 0.95); continue
        is_cool = any(k in nl for k in ("cool", "teal", "blue", "steelwash", "softfill", "depositbank", "gobo", "specstrip", "topstrip"))
        if is_cool or (getattr(ld, "use_temperature", False) and float(getattr(ld, "temperature", 4000.0)) > 4800.0) or (ld.color[2] > ld.color[0] * 1.04):
            if hasattr(ld, "use_temperature"):
                ld.use_temperature, ld.temperature = True, (3200.0 if "teal" in nl else (3800.0 if ("rim" in nl or "gobo" in nl) else 4200.0))
            ld.color = (1.0, 0.96, 0.88) if getattr(ld, "use_temperature", False) else (1.0, 0.92, 0.78)
            if "teal" in nl:
                for fc in _fcurves(ld):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points: kp.co.y *= 0.45
                ld.energy *= 0.45
            warmed_l += 1
    for mat in list(bpy.data.materials):
        if not (mat and mat.use_nodes and mat.node_tree): continue
        ml = mat.name.lower()
        for nd in mat.node_tree.nodes:
            if nd.type == "EMISSION" and (nd.inputs["Color"].default_value[2] > nd.inputs["Color"].default_value[0] * 1.05 or any(k in ml for k in ("mach", "wake", "rewind", "cyan"))):
                nd.inputs["Color"].default_value = (1.0, 0.92, 0.78, 1.0)
                if "rewind" in ml or "cyan" in ml: nd.inputs["Strength"].default_value = 0.0
            elif nd.type == "BSDF_PRINCIPLED":
                if "navyvelvet" in ml:
                    nd.inputs["Base Color"].default_value = (0.022, 0.020, 0.018, 1.0)
                    if "Sheen Tint" in nd.inputs: nd.inputs["Sheen Tint"].default_value = (0.38, 0.34, 0.28, 1.0)
                elif "vaultarmorsteel" in ml and not nd.inputs["Base Color"].is_linked:
                    nd.inputs["Base Color"].default_value = (0.18, 0.175, 0.170, 1.0)
    if scene.world and scene.world.use_nodes and scene.world.node_tree:
        for nd in scene.world.node_tree.nodes:
            if nd.type == "BACKGROUND" and not nd.inputs["Color"].is_linked and nd.inputs["Color"].default_value[2] > nd.inputs["Color"].default_value[0] * 1.05:
                nd.inputs["Color"].default_value = (0.095, 0.088, 0.078, 1.0)
    return {**st, "warmed_lights": warmed_l}

def _dim_light_win(lo: Any, f0: int, f1: int, scale: float, tf: int) -> bool:
    if lo is None or lo.type != "LIGHT" or not lo.data: return False
    ld, fc = lo.data, next((c for c in _fcurves(lo.data) if c.data_path == "energy"), None)
    if fc is not None:
        e_pre, e_in, e_post = float(fc.evaluate(float(f0 - 1))), float(fc.evaluate(float((f0 + f1) // 2))), float(fc.evaluate(float(f1 + 1)))
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            if float(f0) - 0.1 <= float(fc.keyframe_points[i].co.x) <= float(f1) + 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update(); pts = ((f0 - 1, e_pre), (f0, e_in * scale), (f1, e_in * scale), (f1 + 1, e_post))
    else:
        e0 = float(ld.energy); pts = ((1, e0), (f0 - 1, e0), (f0, e0 * scale), (f1, e0 * scale), (f1 + 1, e0), (tf, e0))
    for fr, en in pts: ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT", frames=tuple(fr for fr, _ in pts), data_paths=("energy",))
    return True

def _enforce_bulletcam_goldbar_visibility(col: Any, cam: Any, bar: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Prune f22..210 DoF F-curves, lock f/36.0 + 0.28..0.38m hyperfocal split so bullet AND gold bar read sharp."""
    b1b_end, b6_0 = int(C.BEATS["1B_BULLET_FLIGHT_BAR"][1]), int(C.BEATS["6B_SHOCK_HEADSHOT"][0])
    if cam and cam.data:
        for fc in _fcurves(cam.data):
            if fc.data_path in ("dof.aperture_fstop", "dof.focus_distance"):
                for i in range(len(fc.keyframe_points) - 1, -1, -1):
                    if 22.0 - 0.1 <= float(fc.keyframe_points[i].co.x) <= float(b1b_end) + 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                fc.update()
    n_win = V6CIN.enforce_bulletcam_target_visibility(cam, [(22, b1b_end)], fstop=36.0, restore_fstop=float(C.dof_fstop_at(float(b1b_end + 2))))
    if cam and cam.data:
        for fr, fd in ((22, 0.28), (80, 0.31), (150, 0.35), (b1b_end, 0.38)):
            cam.data.dof.focus_distance = fd; cam.data.dof.keyframe_insert("focus_distance", frame=fr)
        SA.set_fcurve_interp(cam.data, "BEZIER", frames=(20, 22, 80, 116, 150), handle_type="AUTO_CLAMPED", data_paths=("dof.aperture_fstop", "dof.focus_distance"))
        SA.set_fcurve_interp(cam.data, "CONSTANT", frames=(b1b_end,), data_paths=("dof.aperture_fstop", "dof.focus_distance"))
    if (old := bpy.data.objects.get("L_P19_V6_GoldBarBulletCamAccent")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new("L_P19_V6_GoldBarBulletCamAccent_Data", type="SPOT")
    ld.energy, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = 130.0, math.radians(46.0), 0.55, 0.16
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 3100.0, (1.0, 0.94, 0.78)
    else: ld.color = (1.0, 0.80, 0.36)
    lo = bpy.data.objects.new("L_P19_V6_GoldBarBulletCamAccent", ld); lo.location = Vector((0.26, -0.38, 1.38))
    lo.rotation_euler = (Vector((0.0, float(C.Y_BAR_FRONT), float(C.Z_LINE))) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_transmission = False; col.objects.link(lo)
    for fr, en in ((1, 130.0), (275, 130.0), (276, 0.0), (b6_0 - 1, 0.0), (b6_0, 145.0), (tf, 145.0)): ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    ll = bpy.data.collections.get("LL_P19_V6_GoldBarAccent") or bpy.data.collections.new("LL_P19_V6_GoldBarAccent")
    for o in list(ll.objects): ll.objects.unlink(o)
    for o in (bar.get("gold_bar"), bar.get("petals")):
        if o is not None: ll.objects.link(o)
    if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll
    return {"bulletcam_windows": n_win, "accent_light": lo.name}

def _patch_full_shell_gold_xray_mat(mat: Any, xw_keys: list[tuple[int, float]]) -> bool:
    """Replace circular cutout on outer gold bar with rich deep-gold translucent X-ray shell (zero milky haze)."""
    if mat is None or not (mat.use_nodes and mat.node_tree): return False
    nt = mat.node_tree
    out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if out_n is None or not out_n.inputs["Surface"].is_linked: return False
    top_n = out_n.inputs["Surface"].links[0].from_node
    orig_sock = top_n.inputs[1].links[0].from_socket if (top_n.type == "MIX_SHADER" and top_n.inputs[1].is_linked) else out_n.inputs["Surface"].links[0].from_socket
    for lk in list(out_n.inputs["Surface"].links): nt.links.remove(lk)
    tr_x, lp, lw, mp, geo = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeNewGeometry"))
    bs_x, mx_v, mx_b, mx_s, mx_f, xw_v = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value, mp.clamp, mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = 0.28, True, 0.015, 0.16
    bs_x.inputs["Base Color"].default_value, bs_x.inputs["Metallic"].default_value, bs_x.inputs["Roughness"].default_value = (0.55, 0.36, 0.06, 1.0), 0.90, 0.28
    if "Specular IOR Level" in bs_x.inputs: bs_x.inputs["Specular IOR Level"].default_value = 0.28
    if "Coat Weight" in bs_x.inputs: bs_x.inputs["Coat Weight"].default_value = 0.0
    for fr, v in xw_keys: xw_v.outputs[0].default_value = float(v); xw_v.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    for a, b in (
        (lw.outputs["Facing"], mp.inputs["Value"]), (mp.outputs["Result"], mx_v.inputs["Fac"]), (tr_x.outputs["BSDF"], mx_v.inputs[1]), (bs_x.outputs["BSDF"], mx_v.inputs[2]),
        (geo.outputs["Backfacing"], mx_b.inputs["Fac"]), (mx_v.outputs["Shader"], mx_b.inputs[1]), (tr_x.outputs["BSDF"], mx_b.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (mx_b.outputs["Shader"], mx_s.inputs[1]), (tr_x.outputs["BSDF"], mx_s.inputs[2]),
        (xw_v.outputs[0], mx_f.inputs["Fac"]), (orig_sock, mx_f.inputs[1]), (mx_s.outputs["Shader"], mx_f.inputs[2]), (mx_f.outputs["Shader"], out_n.inputs["Surface"]),
    ): nt.links.new(a, b)
    return True

def _upgrade_full_frame_gold_xray(scene: Any, bar: dict[str, Any], gun: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Kill circular lens & milky cavity cone; deep translucent gold shell, real metallic 24K FCC atoms, 0.45x vault dim & copper bullet."""
    killed = V6CIN.kill_circular_xray_lens(scene, extra_keys=("steelbezel", "innerbaffle", "opticrim", "opticalglass", "mountarm", "xray_bezel", "xray_baffle", "xray_optic", "xray_mount"), keep_names=("goldinterior", "goldlattice", "shockwaves"))
    for nm in ("Hero_P19_XRay_AmberGlow", "Hero_P19_XRay_GoldInterior", "Hero_P19_XRay_ShockWaves", "L_P19_V5_ClimaxSlugRim"): _hide_perm(bpy.data.objects.get(nm))
    if (l_sl := bpy.data.objects.get("L_P19_V5_ClimaxSlugRim")) is not None and l_sl.data: l_sl.data.animation_data_clear(); l_sl.data.energy = 0.0
    V6CIN.make_full_shell_xray_material("Mat_P19_V6_FullGoldXRay", tint_rgb=(0.55, 0.36, 0.06), edge_alpha=0.16, core_alpha=0.015)
    xw_keys = [(fr, float(C.xray_weight_at(float(fr)))) for fr in (1, 792, 794, 798, 804, 1116, 1122, 1128, 1134, tf)]
    patched = sum(1 for k in ("gold_bar", "petals") if (ob := bar.get(k)) and getattr(ob, "data", None) for sl in ob.material_slots if sl.material and _patch_full_shell_gold_xray_mat(sl.material, xw_keys))
    mlat = bpy.data.materials.get("Mat_P19_XRay_GoldLattice") or bpy.data.materials.new("Mat_P19_XRay_GoldLattice")
    mlat.use_nodes = True; nt = mlat.node_tree; nt.animation_data_clear(); nt.nodes.clear()
    out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.88, 0.60, 0.10, 1.0), 0.98, 0.18
    for k, v in (("Specular Tint", (1.0, 0.84, 0.40, 1.0)), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if (mcu := bpy.data.materials.get("Mat_P19_BulletCopperHero")) and mcu.use_nodes and mcu.node_tree:
        ntc = mcu.node_tree
        for nd in ntc.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX":
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.95, 0.32, 0.08, 1.0), (0.58, 0.16, 0.035, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                for inp in ("Roughness", "Coat Weight", "Specular Tint"):
                    if inp in nd.inputs: [ntc.links.remove(lk) for lk in list(nd.inputs[inp].links)]
                nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.98, 0.14
                if not nd.inputs["Base Color"].is_linked: nd.inputs["Base Color"].default_value = (0.95, 0.32, 0.08, 1.0)
                for k, v in (("Coat Weight", 0.0), ("Specular Tint", (1.0, 0.48, 0.22, 1.0))):
                    if k in nd.inputs: nd.inputs[k].default_value = v
    lat_o, atoms_n = (xray or {}).get("gold_lattice") or bpy.data.objects.get("Hero_P19_XRay_GoldLattice"), 0
    if lat_o is not None and lat_o.type == "MESH" and lat_o.data is not None:
        if not lat_o.data.materials: lat_o.data.materials.append(mlat)
        else: lat_o.data.materials[0] = mlat
        hy, y_stop_l = float(C.BAR_THICK_Y) * 0.5 - 0.0022, float(C.Y_BULLET_STOP) - float(C.Y_BAR_CENTER)
        y_tip0, rng, bm, meta = float(C.bullet_pos_at(795.0)[1]) - float(C.Y_BAR_CENTER), random.Random(193206), bmesh.new(), []
        for layer, xb in enumerate((-0.014, 0.0, 0.014)):
            for iz in range(-18, 19):
                gz = iz * 0.0056 + (0.0028 if (layer % 2) else 0.0)
                if abs(gz) > 0.104: continue
                for iy in range(-5, 6):
                    gy = iy * 0.0052 + (0.0026 if ((iz + layer) % 2) else 0.0)
                    if abs(gy) > hy or (layer >= 1 and gy <= y_tip0 + 0.004 and abs(gz) < (0.011 if layer == 1 else 0.0145)): continue
                    gx, v0 = xb + rng.uniform(-0.0004, 0.0004), len(bm.verts)
                    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.00145, 0.00168), matrix=Matrix.Translation((gx, gy, gz)))
                    meta.append((v0, len(bm.verts), Vector((gx, gy, gz))))
        for f in bm.faces: f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        if lat_o.data.shape_keys:
            lat_o.data.shape_keys.animation_data_clear()
            for kb in list(lat_o.data.shape_keys.key_blocks)[::-1]: lat_o.shape_key_remove(kb)
        bm.to_mesh(lat_o.data); bm.free(); lat_o.data.update()
        lat_o.shape_key_add(name="Basis", from_mix=False); sk = lat_o.shape_key_add(name="HydrodynamicPileup", from_mix=False)
        for v0, v1, c in meta:
            wy = SA.smoothstep(y_tip0 - 0.005, y_tip0 + 0.003, c.y) * (1.0 - SA.smoothstep(y_stop_l + 0.004, y_stop_l + 0.020, c.y))
            if wy > 0.005:
                r_b, sgn_z, ez = 0.0105 + 0.0032 * SA.smoothstep(y_tip0, y_stop_l, c.y), (1.0 if c.z >= 0.0 else -1.0), math.exp(-((c.z / 0.020) ** 2))
                off = Vector((0.0005 * wy * ez, 0.0042 * wy * ez, (sgn_z * math.sqrt(c.z * c.z + (r_b * wy) ** 2) - c.z) * (0.55 + 0.45 * ez)))
                for idx in range(v0, v1): sk.data[idx].co = lat_o.data.vertices[idx].co + off
        for fr in (795, int(C.EV["density_pulse"]), int(C.EV["mushroom_peak"]), int(C.EV["bullet_stop"]), 1127):
            sk.value = SA.smoothstep(float(C.EV["xray_start"]), float(C.EV["bullet_stop"]), float(fr)); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(lat_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        _rekey_vis(lat_o, [(795, 1127)], tf); atoms_n = len(meta)
    f_xs, f_xe = int(C.EV["xray_start"]), int(C.EV["xray_end"])
    dimmed = sum(_dim_light_win(lo, f_xs, f_xe, 0.45, tf) for lo in bpy.data.objects if lo.type == "LIGHT" and not lo.hide_render and not any(k in lo.name.lower() for k in ("xray", "bullet", "eyecatch", "muzzle", "rewind", "headshot", "headbullet")))
    for lnm, sz, pwr in (("L_P19_XRayMicroKey", 0.20, 4.5), ("L_P19_XRayLatticeTop", 0.26, 4.0), ("L_P19_XRayBulletRim", 0.09, 9.5), ("L_P19_XRayGoldBarKey", 0.14, 2.5), ("L_P19_XRayGoldBarLow", 0.12, 1.2)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            lo.data.size = sz
            for fc in _fcurves(lo.data):
                if fc.data_path == "energy" and (pk := max((float(kp.co.y) for kp in fc.keyframe_points), default=0.0)) > 0.1:
                    for kp in fc.keyframe_points: kp.co.y = float(kp.co.y) * (pwr / pk)
                    fc.update()
    for cname, keep in (("LL_P19_XRayInterior", lat_o), ("LL_P19_BulletOnly", gun.get("bullet"))):
        if (llc := bpy.data.collections.get(cname)) is not None and keep is not None:
            for o in list(llc.objects): llc.objects.unlink(o)
            llc.objects.link(keep)
    return {"killed_lens": killed, "patched_gold_shells": patched, "fcc_atoms": atoms_n, "dimmed_vault_lights": dimmed}



def _build_v6_beat6_headshot_finale(
    scene: Any, col: Any, env: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any], hero: dict[str, Any], cam: Any, C: Any, tf: int,
) -> dict[str, Any]:
    """Hide old chest-harness/cracks, keep single gleaming gold bar on bench, smug->shock acting & aar-paar headshot twist."""
    b6_0, f_shot, hid_chest = int(C.BEATS["6B_SHOCK_HEADSHOT"][0]), int(C.EV["headshot_fire"]), 0
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in _CHEST_HIDE_PREFS): _hide_perm(o); hid_chest += 1
    for bo in (env.get("bench_objs") or ()): _rekey_vis(bo, [(1, tf)], tf)
    _rekey_vis(bar.get("gold_bar"), [(1, tf)], tf); _rekey_vis(bar.get("petals"), [(276, 434), (636, tf)], tf); _rekey_vis(gun.get("bullet"), [(2, 450), (625, tf)], tf)
    for o in (gun.get("gun_meshes") or ()):
        if o is not None and o != gun.get("ballistic_rest"): _rekey_vis(o, [(1, b6_0 - 1)], tf)

    rig, body = hero.get("rig"), hero.get("body")
    if rig is not None and body is not None:
        h_wins = [(int(C.BEATS["3_FINGERNAIL_SCRATCH"][0]), int(C.BEATS["3_FINGERNAIL_SCRATCH"][1])), (b6_0, tf)]
        for o in {rig, *rig.children_recursive, bpy.data.objects.get("Prop_P19_HeroBelt")}:
            if o is None or o.type == "LIGHT": continue
            if o.type != "CURVES" and (any(t in o.name.lower() for t in HSH.PERM_HIDE_TOKENS) or "pocket" in o.name.lower()): _hide_perm(o)
            else: _rekey_vis(o, h_wins, tf)
        _clear_keys_from(rig, b6_0); _clear_keys_from(rig, 1, dp_prefix='pose.bones["head"].rotation_quaternion')
        if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, b6_0)
        bx, by, zg = float(C.HERO_BASE_POS[0]), float(C.HERO_BASE_POS[1]), float((hero.get("pose_info") or {}).get("z_ground", 0.0156))
        arig, pq, lg = ACT._AnalyticalRig(rig), {}, ((-7.5, 0.0, 2.8, 15.0, -7.5), (-7.5, 0.0, -2.8, 15.0, -7.5))
        arm_c = {
            "arm_l": ((bx + 0.285, by - 0.055, zg + 0.960), (bx + 0.39, by + 0.07, zg + 1.24), (-1.5, 4.5, -1.5), ((0.06, -0.34, -0.94), (-0.96, 0.16, -0.22))),
            "arm_r": ((bx - 0.285, by - 0.055, zg + 0.960), (bx - 0.39, by + 0.07, zg + 1.24), (-1.5, -4.5, 1.5), ((-0.06, -0.34, -0.94), (0.96, 0.16, -0.22))),
            "hand_l": "relaxed", "hand_r": "relaxed",
        }
        arm_j = {
            "arm_l": ((bx + 0.345, by - 0.125, zg + 1.065), (bx + 0.44, by + 0.06, zg + 1.18), (2.0, 1.5, -2.5), ((0.22, -0.78, 0.58), (-0.52, -0.52, -0.68))),
            "arm_r": ((bx - 0.345, by - 0.125, zg + 1.065), (bx - 0.44, by + 0.06, zg + 1.18), (2.0, -1.5, 2.5), ((-0.22, -0.78, 0.58), (0.52, -0.52, -0.68))),
            "hand_l": "shrug_open", "hand_r": "shrug_open",
        }
        f_smug = {"FACS_Smirk_Cheeky": 0.56, "FACS_BrowUp_Outer": 0.26, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
        f_shk = {"FACS_EyeWide_L": 0.46, "FACS_EyeWide_R": 0.46, "FACS_BrowUp_Inner": 0.86, "FACS_BrowUp_Outer": 0.72, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.40}
        for fr, facs, kw in (
            (b6_0, f_smug, dict(rig_loc=(bx, by, zg), rig_yaw_deg=0.0, leg_l=lg[0], leg_r=lg[1], spine=(-1.5, 0.0, 3.0), neck=(0.0, 0.0, 4.0), head=(0.0, 0.0, 0.0), jaw=0.0, eye_p=0.5, eye_yaw=6.0, **arm_c)),
            (f_shot + 3, f_smug, dict(rig_loc=(bx, by, zg), rig_yaw_deg=0.0, leg_l=lg[0], leg_r=lg[1], spine=(-1.0, 0.4, 3.5), neck=(0.0, 0.0, 4.2), head=(0.0, 0.0, 0.0), jaw=0.0, eye_p=0.5, eye_yaw=6.2, breath=0.25, **arm_c)),
            (f_shot + 7, f_shk, dict(rig_loc=(bx, by + 0.025, zg - 0.008), rig_yaw_deg=1.5, leg_l=lg[0], leg_r=lg[1], spine=(-4.2, 2.2, 5.2), neck=(-2.0, 1.5, 4.5), head=(0.0, 0.0, 0.0), jaw=6.8, eye_p=-1.5, eye_yaw=3.5, **arm_j)),
            (f_shot + 22, f_shk, dict(rig_loc=(bx, by + 0.032, zg - 0.006), rig_yaw_deg=2.2, leg_l=lg[0], leg_r=lg[1], spine=(-2.6, 1.4, 4.6), neck=(-1.0, 1.0, 4.0), head=(0.0, 0.0, 0.0), jaw=5.2, eye_p=-1.0, eye_yaw=4.2, breath=-0.35, **arm_j)),
            (min(tf, f_shot + 52), {**f_shk, "FACS_JawOpen_Gasp": 0.36}, dict(rig_loc=(bx, by + 0.028, zg - 0.004), rig_yaw_deg=1.8, leg_l=lg[0], leg_r=lg[1], spine=(-1.8, 0.8, 4.2), neck=(-0.5, 0.5, 3.8), head=(0.0, 0.0, 0.0), jaw=4.0, eye_p=-0.6, eye_yaw=4.6, breath=0.30, **arm_j)),
            (tf, {**f_shk, "FACS_JawOpen_Gasp": 0.38}, dict(rig_loc=(bx, by + 0.030, zg - 0.005), rig_yaw_deg=2.0, leg_l=lg[0], leg_r=lg[1], spine=(-2.2, 1.0, 4.4), neck=(-0.8, 0.6, 4.0), head=(0.0, 0.0, 0.0), jaw=4.4, eye_p=-0.8, eye_yaw=4.4, breath=-0.20, **arm_j)),
        ): ACT._key_beat(arig, body, fr, pq, facs, kw)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(624,))
        if (pb_h := rig.pose.bones.get("head")) is not None:
            _clear_keys_from(rig, 1, dp_prefix='pose.bones["head"].rotation_')
            pb_h.rotation_mode = "XYZ"
            for fr, eul in ((451, (0.0, 0.0, 0.0)), (624, (0.0, 0.0, 0.0)), (b6_0, (math.radians(-1.5), math.radians(-1.0), math.radians(7.0)))):
                pb_h.rotation_euler = Euler(eul, "XYZ"); pb_h.keyframe_insert("rotation_euler", frame=fr)

    hs_info = V6CIN.build_shocking_headshot_twist(scene, col, rig, C.HERO_EYES_STAND, f_shot=f_shot, f_end=tf, cam=cam)
    return {"hidden_chest_objs": hid_chest, "headshot": hs_info}


def apply_p19_v6_upgrade(
    scene: Any, env: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any,
) -> dict[str, Any]:
    """Master S3-19 V6 Wave-2 Cinema Overhaul: Single Gold Bar, Zero Blue, Bullet-Cam Clarity, Full-Bar X-Ray & Headshot Twist."""
    tf = int(C.TOTAL_FRAMES)
    col = bpy.data.collections.get("P19_V6_Upgrade") or bpy.data.collections.new("P19_V6_Upgrade")
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    st_bar = _remove_second_side_bar(bar, C, tf)
    st_blue = _purge_all_blue_and_cool_washes(scene)
    st_bc = _enforce_bulletcam_goldbar_visibility(col, camera, bar, C, tf)
    st_xr = _upgrade_full_frame_gold_xray(scene, bar, gun, xray, C, tf)
    st_hs = _build_v6_beat6_headshot_finale(scene, col, env, bar, gun, hero, camera, C, tf)
    scene.frame_start, scene.frame_end = 1, tf
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    audit = V6CIN.audit_v6_scene(scene, f_bulletcam=80, f_xray=864, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"side_bar": st_bar, "blue_purge": st_blue, "bulletcam": st_bc, "xray": st_xr, "finale": st_hs, "audit": audit}
