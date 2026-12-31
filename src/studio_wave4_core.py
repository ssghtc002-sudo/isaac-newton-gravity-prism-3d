"""studio_wave4_core.py — Day-1 V7 Shared Gun/Bullet, Camera, Macro Cavity Lights & Render Core (Blender 5.3; <= 350L)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any, Callable, Sequence

if str(_SRC := Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(_SRC))

_HINGE_XYZ, _BARREL_PIVOT_XYZ, _BARREL_CROWN_XYZ, _CROWN_REST_XYZ = (-0.080, 0.0, -0.104), (-0.020, 0.0, 0.048), (0.1017, 0.0, 0.0), (0.0817, 0.0, 0.048)
_WAVE4_GUN_CTX: dict[int, dict[str, Any]] = {}


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))

def _set_mb(obj: Any, on: bool) -> None:
    if obj is not None and hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = bool(on)

def _norm_wins(wins: Sequence[tuple[int, int]] | None, tf: int) -> list[tuple[int, int]]:
    out = [(max(1, int(a)), min(tf, int(b))) for a, b in (wins or ()) if int(a) <= int(b)]
    return sorted(out) if out else [(1, tf)]

def _calibrate_glock_and_trigger_wire(glock_objs: Sequence[Any], rest: dict[str, Any], gun_root: Any, m_pitch: Any, shots: tuple[int, ...], tf: int, prefix: str, fx_col: Any) -> list[Any]:
    """Deepen DLC slide (lin~0.012), pop GOYAL S MO 24K gold, darken wire/sheath & weld braided wire to ferrule/hook."""
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    mats = {sl.material.name: sl.material for ob in list(glock_objs) + list(rest.get("meshes", ())) if ob is not None for sl in getattr(ob, "material_slots", ()) if sl.material is not None}
    for nm, mat in mats.items():
        k, nt = nm.lower(), getattr(mat, "node_tree", None)
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None) if (nt and mat.use_nodes) else None
        if bs is None: continue
        if "slide_dlc" in k or "glockslide" in k:
            mixs = [n for n in nt.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and n.blend_type == "MIX"]
            if mixs: mixs[0].inputs[6].default_value, mixs[0].inputs[7].default_value = (0.010, 0.012, 0.015, 1.0), (0.014, 0.017, 0.021, 1.0)
            if len(mixs) > 1: mixs[1].inputs[7].default_value = (0.20, 0.22, 0.26, 1.0)
            if "Specular Tint" in bs.inputs: bs.inputs["Specular Tint"].default_value = (0.16, 0.18, 0.22, 1.0)
            if "Coat Weight" in bs.inputs: [nt.links.remove(lk) for lk in list(bs.inputs["Coat Weight"].links)]; bs.inputs["Coat Weight"].default_value = 0.0
        elif "satingold" in k:
            if "Emission Color" in bs.inputs: bs.inputs["Emission Color"].default_value = (0.98, 0.74, 0.24, 1.0)
            if "Emission Strength" in bs.inputs: bs.inputs["Emission Strength"].default_value = 0.16
        elif "glockframe" in k or "pistol_frame" in k:
            [setattr(bs.inputs[a], "default_value", v) for a, v in (("Specular IOR Level", 0.15), ("Diffuse Roughness", 0.62), ("Coat Weight", 0.0)) if a in bs.inputs]
        elif "ransomrest_neoprene" in k:
            for n in nt.nodes:
                if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and n.blend_type == "MIX": n.inputs[6].default_value, n.inputs[7].default_value = (0.004, 0.0045, 0.0055, 1.0), (0.008, 0.009, 0.0105, 1.0)
            [setattr(bs.inputs[a], "default_value", v) for a, v in (("Specular IOR Level", 0.10), ("Sheen Weight", 0.0), ("Diffuse Roughness", 0.70)) if a in bs.inputs]
    wm = bpy.data.materials.get(f"Mat_{prefix}_TrigWireGunmetal") or bpy.data.materials.new(f"Mat_{prefix}_TrigWireGunmetal")
    wm.use_nodes = True; wnt = wm.node_tree; wnt.nodes.clear(); wn = wnt.nodes.new
    wo, wb, wtc, wv, wmx, wbm = (wn(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeBump"))
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 220.0, 2.2
    wmx.data_type, wmx.clamp_factor, wmx.inputs[6].default_value, wmx.inputs[7].default_value = "RGBA", True, (0.012, 0.014, 0.017, 1.0), (0.022, 0.025, 0.030, 1.0)
    wbm.inputs["Strength"].default_value, wbm.inputs["Distance"].default_value, wb.inputs["Metallic"].default_value, wb.inputs["Roughness"].default_value = 0.24, 0.00022, 1.0, 0.50
    if "Specular Tint" in wb.inputs: wb.inputs["Specular Tint"].default_value = (0.20, 0.22, 0.26, 1.0)
    for a, b in ((wtc.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], wmx.inputs[0]), (wmx.outputs[2], wb.inputs["Base Color"]), (wv.outputs["Fac"], wbm.inputs["Height"]), (wbm.outputs["Normal"], wb.inputs["Normal"]), (wb.outputs["BSDF"], wo.inputs["Surface"])): wnt.links.new(a, b)
    extra: list[Any] = []; th, anc = rest.get("trigger_hook"), rest.get("root")
    if th is not None and anc is not None:
        from studio_v4_gun_mount import _bm_loft, _sync_visibility  # type: ignore[import-not-found]
        bm_h = bmesh.new(); _bm_loft(bm_h, [(Vector(p), 0.00115, 0.00115) for p in ((-0.0135, -0.0170, 0.0110), (-0.0102, -0.0110, 0.0110), (-0.0102, 0.0020, 0.0110))], 12, 0); bmesh.ops.recalc_face_normals(bm_h, faces=list(bm_h.faces)); bm_h.normal_update()
        me_h = bpy.data.meshes.new(f"Mesh_{prefix}_TrigHookCompact"); me_h.materials.append(wm); bm_h.to_mesh(me_h); bm_h.free()
        old_m = th.data; th.data = me_h; th.animation_data_clear(); th.location = Vector((0.0, 0.0, 0.0))
        if old_m and old_m.users == 0: bpy.data.meshes.remove(old_m)
        [_kf(th, fr, location=Vector((-0.0036 * max(((1.0 if (fs <= 2 and fr <= 3) else SA.smoothstep(fs - 2.0, float(fs), float(fr))) * (1.0 - SA.smoothstep(fs + 4.0, fs + 13.0, float(fr))) for fs in shots), default=0.0), 0.0, 0.0))) for fr in sorted({1, tf} | {f for fs in shots for f in range(max(1, fs - 3), min(tf, fs + 16) + 1)})]
        SA.set_fcurve_interp(th, "BEZIER", handle_type="AUTO_CLAMPED")
        p_bot, p_top_l = Vector((-0.0200, -0.0170, -0.0135)), Vector((-0.0128, -0.0165, 0.0110)); p_top = m_pitch @ p_top_l; p_mid = 0.5 * (p_bot + p_top) + Vector((-0.0018, -0.0008, 0.001))
        bm_w = bmesh.new(); _bm_loft(bm_w, [(((1 - t) ** 2) * p_bot + 2 * (1 - t) * t * p_mid + (t ** 2) * p_top, 0.00115, 0.00115) for i in range(12) for t in (i / 11.0,)], 12, 0); bmesh.ops.recalc_face_normals(bm_w, faces=list(bm_w.faces)); bm_w.normal_update()
        me_w = bpy.data.meshes.new(f"Mesh_{prefix}_BraidedTrigWire"); me_w.materials.append(wm); bm_w.to_mesh(me_w); bm_w.free()
        wire = bpy.data.objects.new(f"{prefix}_RansomRest_BraidedWire", me_w); wire.parent, wire.visible_shadow = anc, True; _set_mb(wire, False); fx_col.objects.link(wire)
        vg = wire.vertex_groups.new(name="TopBlend"); [vg.add([vi], SA.smoothstep(p_bot.z + 0.002, p_top.z - 0.0015, float(v.co.z)), "REPLACE") for vi, v in enumerate(me_w.vertices)]
        top_e = bpy.data.objects.new(f"{prefix}_TrigWireTop", None); top_e.parent, top_e.location = th, p_top_l; fx_col.objects.link(top_e)
        gun_root.location, gun_root.rotation_euler, th.location = m_pitch.to_translation(), m_pitch.to_euler("XYZ"), Vector((0.0, 0.0, 0.0)); bpy.context.view_layer.update()
        hm = wire.modifiers.new("HookTop", "HOOK"); hm.object, hm.vertex_group, hm.matrix_inverse = top_e, "TopBlend", top_e.matrix_world.inverted() @ wire.matrix_world
        _sync_visibility([wire], gun_root, next((c for c in gun_root.children if "GlockFrame" in c.name), None)); extra.append(wire)
    return extra

def _boost_v38_bullet_copper_and_rims(bullet: Any, rims: list[Any], axis: str = "+Y") -> None:
    """Warm bullet copper F0 to gleaming S3-01 V38 golden-copper & boost 3 forward + rear-heel glossy rim lights."""
    from mathutils import Vector  # type: ignore[import-not-found]
    for sl in getattr(bullet, "material_slots", ()):
        if (m := sl.material) and m.use_nodes and "bulletcopper" in m.name.lower():
            for n in m.node_tree.nodes:
                if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and n.blend_type == "MIX": n.inputs[6].default_value, n.inputs[7].default_value = (0.985, 0.660, 0.260, 1.0), (0.580, 0.320, 0.110, 1.0)
    _rl = lambda sd, fw, up: Vector((fw, -sd, up) if axis == "+X" else (sd, fw, up))
    for lo in rims:
        for tok, loc, rgb, en, sz, spr in (("goldkey", _rl(0.18, 0.09, 0.13), (1.00, 0.78, 0.34), 5.8, (0.18, 0.08), 54.0), ("topstrip", _rl(0.02, 0.11, 0.21), (1.00, 0.88, 0.56), 4.2, (0.06, 0.22), 52.0), ("coolrim", _rl(-0.18, 0.10, 0.11), (0.76, 0.90, 1.00), 2.2, (0.12, 0.07), 50.0), ("reargraze", _rl(0.12, -0.09, 0.11), (1.00, 0.70, 0.28), 1.35, (0.14, 0.12), 52.0)):
            if tok in lo.name.lower():
                lo.location, lo.rotation_euler = loc, (-loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
                lo.data.color, lo.data.energy, lo.data.size, lo.data.size_y = rgb, en, sz[0], sz[1]
                if hasattr(lo.data, "spread"): lo.data.spread = math.radians(spr)

def _build_trailing_slipstream(col: Any, tracker: Any, C: Any, vis_wins: list[tuple[int, int]], tf: int, prefix: str) -> Any:
    """LayerWeight(Facing)^3.8 subtle trailing slipstream strictly BEHIND 1.38x bullet base (0.0 veil over bullet)."""
    import bmesh, bpy, studio_animation as SA, studio_wave4_muzzle as W4M  # type: ignore[import-not-found]
    L, R = float(getattr(C, "BULLET_LEN", 0.0158)), float(getattr(C, "BULLET_RAD", getattr(C, "BULLET_RADIUS", 0.00451)))
    y_fr, y_bk = -0.5 * 1.38 * L - 0.0028, -0.5 * 1.38 * L - 0.098
    mat = bpy.data.materials.get(f"Mat_{prefix}_Slipstream") or bpy.data.materials.new(f"Mat_{prefix}_Slipstream"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, mp, sp, lw, ns, em, tr, lp, geo, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMixShader"))
    lw.inputs["Blend"].default_value, mp.name, mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = 0.42, "W4_SlipScroll", (2.4, 1.0, 2.4), 18.0, 5.0, 0.55, (1.0, 0.96, 0.90, 1.0), 0.85
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (tc.outputs["Object"], sp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"])): nt.links.new(a, b)
    ax = W4M._mm(nt, "MULTIPLY", W4M._mr(nt, sp.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), W4M._mr(nt, sp.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    fac = W4M._mm(nt, "MULTIPLY", W4M._mm(nt, "MULTIPLY", W4M._mm(nt, "MULTIPLY", W4M._mm(nt, "POWER", W4M._mm(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 3.8, cl=True), ns.outputs["Fac"], cl=True), ax, cl=True), W4M._mm(nt, "MULTIPLY", W4M._mm(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], W4M._mm(nt, "SUBTRACT", 1.0, geo.outputs["Backfacing"], cl=True), cl=True), 0.08, cl=True), cl=True)
    for a, b in ((fac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    bm = bmesh.new(); rings = [[bm.verts.new(((R * 1.15 + (y_fr - yv) * 0.31) * math.cos(math.tau * i / 48.0), yv, (R * 1.15 + (y_fr - yv) * 0.31) * math.sin(math.tau * i / 48.0))) for i in range(48)] for iu in range(16) for yv in (y_fr + (y_bk - y_fr) * (iu / 15.0),)]
    for i in range(15):
        for j in range(48): bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % 48], rings[i][(j + 1) % 48])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{prefix}_Slipstream"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"VFX_{prefix}_Slipstream", me); ob.parent = tracker; ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; _set_mb(ob, True); col.objects.link(ob); tc.object = ob
    for wa, wb in vis_wins: mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=wa); mp.inputs["Location"].default_value = (0.0, -4.8, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=wb)
    SA.set_fcurve_interp(nt, "LINEAR"); SA.keyframe_visibility(ob, vis_wins, total_frames=tf); return ob

def build_wave4_gun_and_bullet(
    scene: Any, col: Any, C: Any, *, muzzle_pos: Sequence[float], target_pos: Sequence[float], shot_frames: Sequence[int],
    rewind_range: tuple[int, int] | None, bullet_pos_fn: Callable[[float], Sequence[float]],
    bullet_scale_fn: Callable[[float], float] | None = None, bullet_vis_ranges: Sequence[tuple[int, int]] | None = None,
    table_z: float | None = None, prefix: str = "W4", add_mushroom_sk: str | None = "Mushroom",
) -> dict[str, Any]:
    """V7 Collinear Glock (0.0mm bore exit f1..6), DLC/Gold/Flex Wire, Blazing Flash+24 Sparks, 144-Seg Bullet & Rewind Trails."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
    import asset_bank, studio_animation as SA, studio_bullet_cinema as SBC, studio_v4_gun_mount as V4GM, studio_v5_hard_surface as V5HS, studio_wave4_muzzle as W4M  # type: ignore[import-not-found]

    fx_col, tf, fps = col or scene.collection, int(getattr(C, "TOTAL_FRAMES", scene.frame_end)), int(getattr(C, "FPS", scene.render.fps or 60))
    shots = tuple(sorted({int(f) for f in (shot_frames if isinstance(shot_frames, (list, tuple, set)) else (shot_frames,))})) or (2,)
    p_muz, p_tgt = Vector(muzzle_pos), Vector(target_pos); d_dir = (p_tgt - p_muz).normalized()
    yaw_xy, pitch = math.atan2(d_dir.y, d_dir.x), math.atan2(d_dir.z, math.hypot(d_dir.x, d_dir.y))
    hinge, piv, cr_in, cr_rest = Vector(_HINGE_XYZ), Vector(_BARREL_PIVOT_XYZ), Vector(_BARREL_CROWN_XYZ), Vector(_CROWN_REST_XYZ)
    m_pitch = Matrix.Translation(hinge) @ Euler((0.0, -pitch, 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-hinge)
    r_yaw = Euler((0.0, 0.0, yaw_xy), "XYZ").to_matrix(); glock_loc = p_muz - (r_yaw @ (m_pitch @ cr_rest))
    m_gl, z_tbl = Matrix.Translation(glock_loc) @ r_yaw.to_4x4(), float(table_z) if table_z is not None else float(getattr(C, "Z_TABLE", getattr(C, "Z_BENCH", float(p_muz.z) - 0.37)))

    glock = asset_bank.load_goyal_glock(scene, location=tuple(glock_loc), rotation=(0.0, 0.0, yaw_xy))
    g_root, by_nm, g_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, bullet, casing = by_nm.get("Hero_V27_GunRoot", g_root), by_nm.get("Hero_V27_GlockSlide"), by_nm.get("Hero_V27_GlockBarrel"), by_nm.get("Hero_V27_GlockTrigger"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new(f"Hero_{prefix}_Bullet", bpy.data.meshes.new(f"Mesh_{prefix}_BulletInit")); fx_col.objects.link(bullet)
    else: bullet.name = f"Hero_{prefix}_Bullet"
    [bpy.data.actions.remove(a, do_unlink=True) for a in list(bpy.data.actions) if "V27_" in a.name or "V37_" in a.name]; gun_meshes = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)): sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_mb(o, False); gun_meshes.append(o)

    V5HS.upgrade_glock_v5_materials(glock["objects"])
    rest = V4GM.attach_ransom_rest_mount(g_root, shots, table_z=z_tbl, col=g_col, name_prefix=f"{prefix}_RansomRest"); gun_meshes.extend(rest["meshes"])
    gun_meshes.extend(_calibrate_glock_and_trigger_wire(glock["objects"], rest, gun_root, m_pitch, shots, tf, prefix, fx_col))
    ll_g = bpy.data.collections.get("LL_GlockSpecOnly") or bpy.data.collections.new("LL_GlockSpecOnly")
    [ll_g.objects.link(o) for o in gun_meshes if not any(t in o.name.lower() for t in ("glockframe", "ransomrest_base")) and o.name not in ll_g.objects]
    sp_d = bpy.data.lights.new(f"L_{prefix}_GlockSpecStrip_Data", type="AREA"); sp_d.shape, sp_d.size, sp_d.size_y, sp_d.color, sp_d.energy = "RECTANGLE", 0.38, 0.10, (1.0, 0.94, 0.84), 4.5
    [setattr(sp_d, k, v) for k, v in (("spread", math.radians(44.0)), ("diffuse_factor", 0.0)) if hasattr(sp_d, k)]
    spec_strip = bpy.data.objects.new(f"L_{prefix}_GlockSpecStrip", sp_d); spec_strip.location = p_muz + (r_yaw @ Vector((-0.06, -0.26, 0.56)))
    spec_strip.rotation_euler = (p_muz + (r_yaw @ Vector((-0.05, 0.0, 0.04))) - spec_strip.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    spec_strip.visible_camera, spec_strip.visible_diffuse, spec_strip.visible_glossy = False, False, True
    if hasattr(spec_strip, "light_linking"): spec_strip.light_linking.receiver_collection = ll_g
    fx_col.objects.link(spec_strip); glock_lights: dict[str, Any] = {}
    for k, nm, loc_l, tgt_l, sx, sy, spr, en, kelv, dfac, sfac, vg in (("glock_key", "L_W4_GlockKey", Vector((0.52, -0.78, 0.36)), Vector((-0.08, -0.01, -0.02)), 0.34, 0.22, 38.0, 10.0, 3400.0, 0.35, 0.0, False), ("glock_rim", "L_W4_GlockRim", Vector((-0.24, 0.28, 0.42)), Vector((-0.06, 0.0, 0.03)), 0.14, 0.04, 44.0, 14.0, 5800.0, 0.15, 1.15, True)):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", sx, sy, en
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, kelv, (1.0, 1.0, 1.0)
        [setattr(ld, a, v) for a, v in (("spread", math.radians(spr)), ("diffuse_factor", dfac), ("specular_factor", sfac)) if hasattr(ld, a)]
        lo = bpy.data.objects.new(nm, ld); lo.location = p_muz + (r_yaw @ loc_l); lo.rotation_euler = ((p_muz + (r_yaw @ tgt_l)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = bool(vg)
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        fx_col.objects.link(lo); glock_lights[k] = lo

    def _slide_rec(fr: float) -> float:
        if shots[0] <= 2 and fr < 2.0: return -0.0045
        if callable(getattr(C, "gun_slide_recoil", None)): return float(C.gun_slide_recoil(fr))
        for f0 in shots:
            if f0 <= fr < f0 + 24.0: return -0.036 * (1.0 - (1.0 - SA.clamp((fr - f0) / 3.0, 0.0, 1.0)) ** 3.5) if fr <= f0 + 3.0 else -0.036 * (1.0 - SA.smoothstep(f0 + 3.0, f0 + 24.0, fr))
        return 0.0
    def _rec_m(fr: float) -> tuple[Matrix, float, float]:
        sl = _slide_rec(fr); w = min(1.0, abs(sl) / 0.036)
        u_fl = max((SA.smoothstep(fs + 6.5, fs + 10.0, fr) * (1.0 - SA.smoothstep(fs + 20.0, fs + 26.0, fr)) for fs in shots if fs <= fr <= fs + 26.0), default=0.0)
        k1 = sum(math.exp(-max(0.0, fr - (fs + 6.5)) * 0.42) * math.sin(max(0.0, fr - (fs + 6.5)) * 2.1) for fs in shots if fs + 6.5 <= fr <= fs + 20.0)
        p_rec = (1.6 * w + 0.55 * k1) * u_fl
        m_flip = Matrix.Translation(hinge) @ Euler((0.0, -math.radians(p_rec), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-hinge) if abs(p_rec) > 1e-5 else Matrix.Identity(4)
        return Matrix.Translation((-0.0045 * w, 0.0, 0.0)) @ m_flip, sl, 0.8 * w * u_fl
    def _crown_pose(fr: float) -> tuple[Any, Any]:
        mr, _, td = _rec_m(fr); mb = m_gl @ m_pitch @ mr @ Matrix.Translation(piv) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4()
        return mb @ cr_in, (mb.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()

    sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    gun_kfs = sorted({1, tf} | {fr for fs in shots for fr in range(max(1, fs - 3), min(tf, fs + 28) + 1)}); gun_root.rotation_mode = "XYZ"
    for fr in gun_kfs:
        mr, sl, td = _rec_m(float(fr)); mt = m_pitch @ mr; _kf(gun_root, fr, location=mt.to_translation(), rotation_euler=mt.to_euler("XYZ"))
        if slide: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(((1.0 if (fs <= 2 and fr <= 3) else SA.smoothstep(fs - 2.0, float(fs), float(fr))) * (1.0 - SA.smoothstep(fs + 5.0, fs + 15.0, float(fr))) for fs in shots), default=0.0)), 0.0), "XYZ"))
    SA.set_fcurve_interp([o for o in (gun_root, slide, barrel, trigger) if o], "BEZIER", handle_type="AUTO_CLAMPED")

    casings: list[Any] = []
    if casing is not None:
        r_ej, z_rest, ej_orig = (m_gl.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized(), z_tbl + 0.0048, m_gl @ (m_pitch @ Vector((-0.006, -0.011, 0.056)))
        for idx, fs in enumerate(shots):
            cs = casing if idx == 0 else casing.copy(); cs.name = f"Hero_{prefix}_BrassCasing_{idx + 1}"
            if cs.name not in fx_col.objects: fx_col.objects.link(cs)
            cs.parent = None; cs.matrix_parent_inverse.identity(); cs.scale, cs.rotation_mode, cs.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_mb(cs, True)
            f_ej, f_hit, f_end = min(tf, fs + 2), min(tf, fs + 15), min(tf, fs + 68); th_t = max(0.05, (f_hit - f_ej) / float(fps)); vz0 = (z_rest - ej_orig.z + 13.0 * th_t * th_t) / th_t
            for fr in range(f_ej, f_end + 1):
                t = (fr - f_ej) / float(fps)
                if fr <= f_hit: ang = 11.0 * math.tau * t; pos = ej_orig + r_ej * (0.44 * t) - d_dir * (0.12 * t); pos.z = max(z_rest, ej_orig.z + vz0 * t - 13.0 * t * t); rot = Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ")
                else: tb = (fr - f_hit) / float(fps); dr = (1.0 - math.exp(-4.5 * tb)) / 4.5; bz = max(0.0, 0.52 * tb - 4.905 * tb * tb) if tb < 0.106 else max(0.0, 0.22 * (tb - 0.106) - 4.905 * ((tb - 0.106) ** 2)); pos = ej_orig + r_ej * (0.44 * th_t + 0.22 * dr) - d_dir * (0.12 * th_t + 0.08 * dr); pos.z = z_rest + bz; rot = Euler((math.pi * 0.5, 1.5 * dr, 0.65 + 0.8 * dr), "XYZ")
                _kf(cs, fr, location=pos, rotation_euler=rot)
            SA.set_fcurve_interp(cs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cs, [(f_ej, f_end)], total_frames=tf); casings.append(cs)

    muz = bpy.data.objects.new(f"VFX_{prefix}_MuzzleRoot", None); muz.rotation_mode = "QUATERNION"; fx_col.objects.link(muz)
    [_kf(muz, fr, location=cp, rotation_quaternion=Vector((0.0, 1.0, 0.0)).rotation_difference(cd)) for fr in gun_kfs for cp, cd in (_crown_pose(float(fr)),)]
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); mfx = W4M.build_muzzle_fireball_and_sparks(fx_col, muz, shots, tf, prefix)

    vis_wins = _norm_wins(bullet_vis_ranges, tf); trk = bpy.data.objects.new(f"VFX_{prefix}_BulletTrackRoot", None); trk.rotation_mode = "QUATERNION"; fx_col.objects.link(trk)
    v38 = SBC.upgrade_to_v38_hero_bullet(bullet, trk, fx_col, C, axis="+Y", prefix=prefix, rim_windows=vis_wins, add_mushroom_sk=add_mushroom_sk, centered_y=True)
    _boost_v38_bullet_copper_and_rims(bullet, v38["rim_lights"], axis="+Y")
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_mb(bullet, True)
    q_aim, cuts = Vector((0.0, 1.0, 0.0)).rotation_difference(d_dir), list(getattr(C, "HARD_CUT_PRE_FRAMES", ()))
    kfs = SA.collect_adaptive_keyframes(tf, cuts, base_step=3, dense_windows=[(max(1, fs - 1), min(tf, fs + 30)) for fs in shots]); spin, prev_p, prev_q = 0.0, Vector(bullet_pos_fn(1.0)), None
    for fr in kfs:
        pos = Vector(bullet_pos_fn(float(fr))); dv = pos - prev_p
        if fr > 1 and dv.length < 0.75: spin += dv.dot(d_dir) * (math.tau / 0.14)
        prev_p, qb = pos, (q_aim @ Matrix.Rotation(spin, 3, "Y").to_quaternion()).normalized()
        if prev_q is not None and qb.dot(prev_q) < 0.0: qb = -qb
        prev_q, sc = qb.copy(), (float(bullet_scale_fn(float(fr))) if callable(bullet_scale_fn) else 1.0)
        _kf(bullet, fr, location=pos, rotation_quaternion=qb, scale=Vector((sc, sc, sc))); _kf(trk, fr, location=pos, rotation_quaternion=q_aim)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED")
    if cuts: SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=cuts)
    SA.keyframe_visibility(bullet, vis_wins, total_frames=tf)
    slip, rw_rings = _build_trailing_slipstream(fx_col, trk, C, vis_wins, tf, prefix), W4M.build_coaxial_rewind_trails(fx_col, bullet_pos_fn, d_dir, rewind_range, tf, prefix)
    cr_w, br_w = _crown_pose(1.0); ray_err_mm = ((p_tgt - cr_w) - br_w * (p_tgt - cr_w).dot(br_w)).length * 1000.0
    _WAVE4_GUN_CTX[id(scene)] = {"muzzle_pos": tuple(p_muz), "target_pos": tuple(p_tgt), "d_dir": tuple(d_dir), "shots": shots, "rewind_range": rewind_range, "bullet_pos_fn": bullet_pos_fn, "table_z": z_tbl}
    return {"glock_root": g_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "ransom_rest": rest, "gun_meshes": gun_meshes, "spec_strip": spec_strip, **glock_lights, "bullet": bullet, "bullet_tracker": trk, "bullet_rim_lights": v38["rim_lights"], "mushroom_sk": v38["mushroom_sk"], "casings": casings, "muzzle_root": muz, "muzzle_flashes": mfx["flashes"], "muzzle_sparks": mfx["sparks"], "muzzle_light": mfx["muzzle_light"], "slipstream": slip, "rewind_rings": rw_rings, "ray_err_mm": round(ray_err_mm, 5), "crown_pos_fn": _crown_pose}

def _wrap_wave4_camera_pose(scene: Any, C: Any, orig_fn: Callable[[float], Any]) -> tuple[Callable[[float], Any], list[tuple[int, int]]]:
    """Global Wave-4 camera upgrade: unclipped Glock+Rest macro, 7f bullet-locked whip, collinear Bullet-Cam & -4.5 deg rewind."""
    from mathutils import Vector  # type: ignore[import-not-found]
    import studio_bullet_cinema as SBC  # type: ignore[import-not-found]
    ctx = _WAVE4_GUN_CTX.get(id(scene), {})
    p_muz, p_tgt = Vector(ctx.get("muzzle_pos", getattr(C, "ACT1_MUZZLE_POS", (0.0, -1.0, 1.12)))), Vector(ctx.get("target_pos", getattr(C, "ACT1_TARGET_POS", (0.0, 0.0, 1.12))))
    fwd = Vector(ctx.get("d_dir", (p_tgt - p_muz).normalized())).normalized(); right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized(); up_c = right.cross(fwd).normalized()
    z_tbl, bpos = float(ctx.get("table_z", getattr(C, "Z_TABLE", getattr(C, "Z_BENCH", p_muz.z - 0.25)))), ctx.get("bullet_pos_fn") or getattr(C, "bullet_pos_at", None) or getattr(C, "act1_bullet_pos_at")
    ev, beats, tf, x_lim = getattr(C, "EV", {}), getattr(C, "BEATS", {}), int(getattr(C, "TOTAL_FRAMES", scene.frame_end)), float(getattr(C, "CAM_X_LIMIT", 2.15))
    shots = ctx.get("shots") or tuple(int(ev[k]) for k in ("shot1_fire", "shot2_fire") if k in ev) or (2,)
    rw = ctx.get("rewind_range") or ((int(ev["rewind_start"]), int(ev["rewind_end"])) if "rewind_start" in ev and "rewind_end" in ev else None)
    def _unpack(fr: float) -> tuple[Vector, Vector, float, float, float, float]:
        p = orig_fn(fr); return (Vector(p["loc"]), Vector(p["tgt"]), float(p["lens"]), float(p["fstop"]), float(p.get("focus", 1.0)), float(p.get("roll_deg", 0.0))) if isinstance(p, dict) else (Vector(p[0]), Vector(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5] if len(p) > 5 else 0.0))
    shot_cfgs, extra_dense = [], []
    for idx, fs in enumerate(shots):
        bw = next(((int(a), int(b)) for a, b in beats.values() if int(a) <= fs <= int(b)), None)
        if bw is None or (bw[1] - fs) < 16: continue
        sd = -1.0 if (_unpack(float(fs))[0] - p_muz).dot(right) < -0.05 else 1.0
        s_tgt, s_end = max(0.45, (Vector(getattr(C, "DIAMOND1_POS" if idx == 0 else "DIAMOND2_POS", p_tgt)) - p_muz).dot(fwd)), max(0.10, (Vector(bpos(float(bw[1]))) - p_muz).dot(fwd))
        d_front, fw0, fw1 = (min(s_tgt, max(s_end, 0.55)) if s_end >= 0.68 * s_tgt else s_tgt), fs + 6, min(bw[1] - 2, fs + 13)
        shot_cfgs.append({"b0": bw[0], "b1": bw[1], "fs": fs, "fw0": fw0, "fw1": fw1, "sd": sd, "d_front": d_front, "s_tgt": s_tgt}); extra_dense.append((max(1, bw[0]), min(tf, fw1 + 10)))
    if rw and rw[1] > rw[0]: extra_dense.append((max(1, rw[0] - 2), min(tf, rw[1] + 2)))
    glock_h, lens_g = max(0.18, float(p_muz.z) - z_tbl), 40.0
    dist_g = min(max(0.75, x_lim - 0.16), max(0.95, 0.24 * (lens_g / 10.125), ((glock_h + 0.068) / 0.98) * (lens_g / 18.0)))
    g_tgt_base, _smin = p_muz + fwd * (-0.092) + Vector((0.0, 0.0, -0.44 * glock_h)), lambda a, b, k=0.14: min(a, b) - 0.25 * (max(0.0, k - abs(a - b)) / k) ** 2 * k
    def _bc_pose(bp: Vector, cfg: dict[str, Any]) -> tuple[Vector, Vector, float, float, float]:
        sd, ln, s_b = cfg["sd"], 29.0, (bp - p_muz).dot(fwd); s_cam = _smin(s_b - 0.130, max(-0.06, cfg["d_front"] - 0.44), 0.14)
        db_f, dt_f = max(0.08, s_b - s_cam), max(0.28, cfg["s_tgt"] - s_cam)
        so = max(0.018, min(0.036, math.atan(0.40 * 10.125 / ln) / max(0.55, (1.0 / db_f) - (1.0 / dt_f))))
        loc = p_muz + fwd * s_cam + right * (sd * so) + up_c * 0.015; th = math.atan2(so, db_f) - math.atan(0.18 * 10.125 / ln)
        return loc, loc + (fwd * math.cos(th) - right * (sd * math.sin(th))).normalized() * max(0.24, db_f + 0.14) - up_c * 0.012, ln, (5.6 if db_f < 0.17 else 7.1), (bp - loc).length
    def wrapped(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
        ff = float(f)
        for cfg in shot_cfgs:
            if float(cfg["b0"]) <= ff <= float(cfg["b1"]):
                fs, fw0, fw1, sd = float(cfg["fs"]), float(cfg["fw0"]), float(cfg["fw1"]), cfg["sd"]
                f_on = 1.0 if fs <= 2.0 else fs; dt_k = max(0.0, ff - f_on); k1 = math.exp(-dt_k * 0.48) * math.sin(dt_k * 2.4) if f_on <= ff <= fw0 + 2.0 else 0.0
                ug = SBC._clamp((ff - float(cfg["b0"])) / max(1.0, fw0 - float(cfg["b0"])), 0.0, 1.0)
                gl = g_tgt_base + right * (sd * (dist_g - 0.016 * ug)) - fwd * (0.17 - 0.012 * ug) + Vector((0.0, 0.0, 0.016 + 0.004 * k1))
                gt = g_tgt_base + Vector((0.0, 0.0, 0.0025 * k1)); gf = (gt - gl).length
                if ff <= fw0: return (tuple(gl), tuple(gt), lens_g, 8.0, max(0.05, gf), -1.6 * k1)
                bl, bt, bln, bfs, bfoc = _bc_pose(Vector(bpos(ff)), cfg)
                if ff >= fw1: return (tuple(bl), tuple(bt), bln, bfs, max(0.03, bfoc), 0.0)
                w, wt = SBC._ss(fw0, fw1, ff), SBC._ss(fw0, fw0 + 0.54 * (fw1 - fw0), ff)
                return (tuple(gl.lerp(bl, w)), tuple(gt.lerp(bt, wt)), SBC._lerp(lens_g, bln, w), SBC._lerp(8.0, bfs, w), max(0.03, SBC._lerp(gf, bfoc, wt)), -2.6 * math.sin(math.pi * w) * sd - 0.8 * k1)
        loc, tgt, ln, fs_, foc, roll = _unpack(ff)
        if rw and float(rw[0]) <= ff <= float(rw[1]) and abs(roll) < 0.8: roll = SBC.v38_rewind_bank_deg(ff, rw[0], rw[1], peak_deg=-4.5)
        return (tuple(loc), tuple(tgt), ln, fs_, max(0.03, foc), roll)
    return wrapped, extra_dense

def build_wave4_camera(scene: Any, col: Any, C: Any, *, dense_windows: list[tuple[int, int]] | None = None, name: str = "Wave4_Cinema_Camera") -> Any:
    """Create 6-blade VERTICAL 9:16 camera (36x36mm, clip_start=0.004), wrap Wave-4 Gun/Bullet-Cam/Rewind & bake."""
    import bpy, studio_bullet_cinema as SBC, studio_compositor as SCOMP  # type: ignore[import-not-found]
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.new(f"{name}_Data"); cd.sensor_fit, cd.sensor_width, cd.sensor_height, cd.clip_start, cd.clip_end = "VERTICAL", 36.0, 36.0, 0.004, 250.0
    SCOMP.configure_cinema_dof(cd, focus_distance=1.2, fstop=2.8, blades=6); cam = bpy.data.objects.new(name, cd); (col or scene.collection).objects.link(cam); scene.camera = cam
    wrapped_fn, extra_dw = _wrap_wave4_camera_pose(scene, C, getattr(C, "camera_pose_at", None) or getattr(C, "camera_pose_tuple"))
    tf, cuts = int(getattr(C, "TOTAL_FRAMES", scene.frame_end)), tuple(int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ()))
    SBC.bake_camera_with_roll(cam, wrapped_fn, tf, hard_cuts=cuts, dense_windows=list(dense_windows or [(1, 86)]) + extra_dw)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
    return cam

def build_wave4_macro_cavity_lights(
    scene: Any, col: Any, center: Sequence[float], *, key_w: float = 1.8, rim_w: float = 1.6, bullet_rim_w: float = 2.4,
    active_range: tuple[int, int], prefix: str = "W4", bullet_tracker: Any = None, bullet_ll_name: str | None = None,
) -> dict[str, Any]:
    """V7-calibrated 1.6-2.4W macro CNC cavity lights (prevents +4 EV white blowout), CONSTANT-keyed strictly to active_range."""
    import bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    tcol, ctr, tf, f0, f1 = col or scene.collection, Vector(center), int(getattr(scene, "frame_end", 1440)), max(1, int(active_range[0])), min(int(getattr(scene, "frame_end", 1440)), int(active_range[1]))
    ll_b = bpy.data.collections.get(bullet_ll_name) if bullet_ll_name else next((c for c in bpy.data.collections if "bulletonly" in c.name.lower()), None)
    out: dict[str, Any] = {}
    for k, nm, loc, tgt, en, kelv, sx, sy, spr, gloss, diff, spec, par, llc in (("key", f"L_{prefix}_MacroKey", ctr + Vector((0.34, -0.22, 0.22)), ctr, min(3.0, max(0.2, float(key_w))), 3400.0, 0.22, 0.16, 74.0, False, 0.55, 0.65, None, None), ("rim", f"L_{prefix}_MacroRim", ctr + Vector((0.26, 0.20, 0.12)), ctr, min(3.0, max(0.2, float(rim_w))), 4600.0, 0.06, 0.26, 64.0, True, 0.05, 1.60, None, None), ("bullet_rim", f"L_{prefix}_MacroBulletRim", Vector((0.11, -0.06, 0.08)) if bullet_tracker else ctr + Vector((0.14, -0.08, 0.10)), Vector((0, 0, 0)) if bullet_tracker else ctr, min(3.0, max(0.2, float(bullet_rim_w))), 3100.0, 0.06, 0.06, 64.0, True, 0.30, 1.65, bullet_tracker, ll_b)):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = ("SQUARE" if abs(sx - sy) < 1e-4 else "RECTANGLE"), sx, sy, 0.0
        [setattr(ld, a, v) for a, v in (("use_temperature", True), ("temperature", kelv), ("spread", math.radians(spr)), ("diffuse_factor", diff), ("specular_factor", spec)) if hasattr(ld, a)]
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy = par, loc, False, bool(gloss); lo.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        [setattr(lo, a, False) for a in ("visible_transmission", "visible_volume_scatter") if hasattr(lo, a)]
        if llc is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = llc
        tcol.objects.link(lo); [_kf(ld, fr, energy=ev) for fr, ev in ((1, 0.0), (max(1, f0 - 1), 0.0), (f0, en), (f1, en), (min(tf, f1 + 1), 0.0), (tf, 0.0))]
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf); out[k] = lo
    return out

def finalize_wave4_render(
    scene: Any, *, samples: int = 36, scale_pct: int = 100, look: str = "AgX - Punchy", vignette: float = 0.16,
    lift: tuple[float, float, float, float] = (0.985, 0.992, 1.012, 1.0), gain: tuple[float, float, float, float] = (1.025, 1.010, 0.988, 1.0),
) -> dict[str, Any]:
    """Single-pass AgX compositor (Halation + 3D grain + proportional Vignette BLUR) + Blender 5.3 Cycles OptiX lock."""
    import bpy, studio_compositor as SCOMP, studio_v4_cinema as V4CIN  # type: ignore[import-not-found]
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, int(scale_pct)
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    SCOMP.setup_agx_compositor(scene=scene, mode="cinema", look=look, vignette_factor=float(vignette), shadow_lift_rgba=lift, highlight_gain_rgba=gain, halation=True, grain_fac=0.012, lock_v5=True)
    c = V4CIN.apply_cycles53_optix_lock(scene, spp=int(samples), native_720=False); SCOMP.apply_native_4k_cycles_turbo(scene, int(scale_pct))
    prefs, gpu_ready = bpy.context.preferences.addons.get("cycles"), False
    for dt in (("CUDA", "OPTIX") if os.environ.get("STUDIO_FORCE_BACKEND", "").upper() == "CUDA" else ("OPTIX", "CUDA")) if prefs else ():
        try:
            cp = prefs.preferences; cp.compute_device_type = dt; cp.get_devices()
            if any(d.type == dt for d in cp.devices): [setattr(d, "use", d.type == dt) for d in cp.devices]; c.device, gpu_ready = "GPU", True; break
        except Exception: continue
    if not gpu_ready: c.device = "CPU"
    return {"samples": int(c.samples), "scale_pct": int(scale_pct), "look": look, "vignette_blur_px": int(max(24, round(0.24 * scene.render.resolution_x * scene.render.resolution_percentage / 100.0))), "device": c.device}
