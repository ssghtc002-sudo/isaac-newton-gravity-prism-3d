"""studio_v5_episode_kit.py — Universal V5 Glock/Bullet, Kelvin/Optics & PBR Hygiene Kit for S3-13..S3-21 (Blender 5.3; <= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any, Iterable, Sequence

if str(_SRC_DIR := Path(__file__).resolve().parent) not in sys.path: sys.path.insert(0, str(_SRC_DIR))

_EMIT_EXEMPT = ("led", "screen", "display", "lcd", "oled", "monitor", "digit", "neon", "laser", "vfx", "muzzle", "fire", "flame", "spark", "ember", "plasma", "bulb", "lampshade", "lamp_shade", "sky", "moon", "sun", "star", "dustmote", "mote", "machcone", "mach_cone", "shimmer", "rewind", "shockring", "shock_ring", "holo", "glow")
_ENV_SKIP = ("glass", "water", "mirror", "sky", "moon", "curtain", "chrome", "brass", "bronze", "steel", "gold")
_HERO_PFX = ("hero_driver_body", "hero_mpfb", "hero_goyal", "goyalhero")
_HERO_INC = ("driver_body", "hair", "scalp", "shirt", "brow", "stubble", "hoodie", "vest", "jacket", "tee")
_HERO_EXC = ("eye", "high-poly", "tear", "lash", "teeth", "tongue", "jeans", "boot", "glock", "bullet")
_FIRE_TOKS = ("muzzlecore", "muzzleouter", "muzzleflash", "muzzle_core", "muzzle_outer", "muzzle_flash")

def _mods() -> tuple[Any, Any, Any, Any, Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    import studio_animation as SA, studio_arch_kit as ARCH, studio_compositor as SCOMP  # type: ignore[import-not-found]
    import studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # type: ignore[import-not-found]
    return bpy, Vector, SA, ARCH, SCOMP, V4CIN, V5HS

def _set_attrs(obj: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if hasattr(obj, k): setattr(obj, k, v)
def _iter_fc(blk: Any, SA: Any) -> list[Any]:
    ad = getattr(blk, "animation_data", None)
    return list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))) if (ad and ad.action) else []
def _clear_fc(blk: Any, paths: Iterable[str], SA: Any) -> None:
    pset = set(paths)
    for fc in _iter_fc(blk, SA):
        if getattr(fc, "data_path", "") in pset:
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
def _norm_wins(windows: Sequence[Any] | None, tf: int) -> list[tuple[int, int]]:
    out = []
    for w in windows or ():
        a, b = (int(w[0]), int(w[1])) if isinstance(w, (tuple, list)) and len(w) >= 2 else (int(w), int(w) + 4)
        if (a := max(1, a)) <= (b := min(tf, b)): out.append((a, b))
    return sorted(out)
def _key_const_energy(ld: Any, wins: list[tuple[int, int]], on_val: float, tf: int, SA: Any, invert: bool = False) -> None:
    for fr in sorted({1, tf} | {min(tf, max(1, x)) for a, b in wins for x in (a - 1, a, b, b + 1)}):
        inside = any(a <= fr <= b for a, b in wins)
        ld.energy = (0.0 if inside else float(on_val)) if invert else (float(on_val) if inside else 0.0)
        ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
def _set_vis(ob: Any, wins: list[tuple[int, int]], tf: int, SA: Any) -> None:
    _clear_fc(ob, ("hide_render", "hide_viewport"), SA)
    if wins: SA.keyframe_visibility(ob, wins, total_frames=tf)
    else: ob.hide_render = ob.hide_viewport = True
def _reset_ll_col(bpy: Any, name: str, objs: Iterable[Any], exclude: bool = False) -> Any:
    ll = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in list(ll.objects): ll.objects.unlink(o)
    for o in objs:
        if o is not None and o.name not in ll.objects: ll.objects.link(o)
    if exclude:
        for co in ll.collection_objects: co.light_linking.link_state = "EXCLUDE"
    return ll
def _cap_energy(lo: Any, max_w: float, SA: Any, trigger_gt: float | None = None) -> bool:
    """Proportionally scale static + animated energy fcurves on `lo` so peak <= `max_w` (idempotent)."""
    if (ld := getattr(lo, "data", None)) is None: return False
    fcs = [fc for fc in _iter_fc(ld, SA) if fc.data_path == "energy"]
    peak = max([float(ld.energy)] + [float(kp.co.y) for fc in fcs for kp in fc.keyframe_points])
    if peak <= (float(max_w) if trigger_gt is None else float(trigger_gt)) + 1e-6 or peak <= 1e-6: return False
    fac = float(max_w) / peak; ld.energy = float(ld.energy) * fac
    for fc in fcs:
        for kp in fc.keyframe_points: kp.co.y *= fac; kp.handle_left.y *= fac; kp.handle_right.y *= fac
        fc.update()
    return True
def _widen_spread(lo: Any, min_deg: float, tgt_deg: float, SA: Any) -> bool:
    """Raise AREA light spread (and animated spread fcurves) below `min_deg` up to `tgt_deg`."""
    if (ld := getattr(lo, "data", None)) is None or ld.type != "AREA" or not hasattr(ld, "spread"): return False
    min_r, tgt_r, hit_any = math.radians(float(min_deg)), math.radians(float(tgt_deg)), False
    if float(ld.spread) < min_r - 1e-6: ld.spread, hit_any = tgt_r, True
    for fc in _iter_fc(ld, SA):
        if fc.data_path != "spread": continue
        hit = False
        for kp in fc.keyframe_points:
            if kp.co.y < min_r - 1e-6:
                kp.co.y, kp.handle_left.y, kp.handle_right.y = tgt_r, max(kp.handle_left.y, tgt_r), max(kp.handle_right.y, tgt_r); hit = hit_any = True
        if hit: fc.update()
    return hit_any
def _is_eye_cl(lo: Any) -> bool:
    nl, ll = lo.name.lower(), getattr(lo, "light_linking", None)
    return any(t in nl for t in ("catchlight", "eyecatch", "eye_catch")) or ("eye" in nl and "xray" not in nl) or bool(ll and ll.receiver_collection and "eye" in ll.receiver_collection.name.lower())
def _is_portal(lo: Any) -> bool:
    return bool(getattr(getattr(getattr(lo, "data", None), "cycles", None), "is_portal", False) or "portal" in lo.name.lower())
def _disable_light(lo: Any) -> None:
    lo.animation_data_clear()
    if lo.data: lo.data.animation_data_clear(); lo.data.energy = 0.0
    lo.hide_viewport = lo.hide_render = True
def _remove_light(bpy: Any, name: str) -> None:
    if (old := bpy.data.objects.get(name)) is not None:
        old_d = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if old_d is not None and old_d.users == 0: bpy.data.lights.remove(old_d)

def _upgrade_muzzle_fire_mat(mat: Any, ref_obj: Any, is_outer: bool, SA: Any) -> None:
    """Rebuild fireball material to saturated AgX 3-stop molten orange-amber at Emission 5.5..8.2."""
    mat.use_nodes = True; nt = mat.node_tree; n = nt.nodes.new
    prev_ref = next((x.object for x in nt.nodes if x.type == "TEX_COORD" and x.object is not None), None) or ref_obj
    f_paths = [getattr(fc, "data_path", "") for fc in _iter_fc(nt, SA)]
    f_nm = next((x.name for x in nt.nodes if x.bl_idname == "ShaderNodeValue" and any(f'nodes["{x.name}"]' in dp for dp in f_paths)), "")
    for x in list(nt.nodes):
        if x.name != f_nm: nt.nodes.remove(x)
    f_nd, (sc_cut, n_hi, max_a, n_sc) = (nt.nodes.get(f_nm) if f_nm else None), ((0.44, 0.74, 0.68, 34.0) if is_outer else (0.40, 0.72, 0.88, 26.0))
    out, tc = n("ShaderNodeOutputMaterial"), n("ShaderNodeTexCoord"); tc.object = prev_ref
    nw, n1, n2 = (n("ShaderNodeTexNoise") for _ in range(3))
    for nd, sc, dt, rg in ((nw, 26.0, 3.5, 0.55), (n1, n_sc, 6.0, 0.60), (n2, n_sc * 2.1, 6.0, 0.65)):
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg
    vsc, vadd, mx_n = n("ShaderNodeVectorMath"), n("ShaderNodeVectorMath"), n("ShaderNodeMix")
    vsc.operation, vsc.inputs["Scale"].default_value, vadd.operation = "SCALE", 0.018, "ADD"
    mx_n.data_type, mx_n.clamp_factor, mx_n.inputs[0].default_value = "FLOAT", True, 0.32
    geo, vdot = n("ShaderNodeNewGeometry"), n("ShaderNodeVectorMath"); vdot.operation = "DOT_PRODUCT"
    m_abs, m_max, m_pow, m_f1, m_f2 = (n("ShaderNodeMath") for _ in range(5))
    m_abs.operation, m_abs.use_clamp, m_max.operation, m_max.inputs[1].default_value = "ABSOLUTE", True, "MAXIMUM", 1e-4
    m_pow.operation, m_pow.use_clamp, m_pow.inputs[1].default_value = "POWER", True, 1.8
    m_f1.operation = m_f2.operation = "MULTIPLY"; m_f1.use_clamp = m_f2.use_clamp = True; m_f2.inputs[1].default_value = max_a
    mr_a, mr_s = n("ShaderNodeMapRange"), n("ShaderNodeMapRange")
    for mr, t0, t1 in ((mr_a, 0.0, 1.0), (mr_s, 5.5, 8.2)):
        mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = sc_cut, n_hi, t0, t1
        nt.links.new(mx_n.outputs[0], mr.inputs["Value"])
    cr, em, tr, lp = (n(t) for t in ("ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath"))
    els = cr.color_ramp.elements; els[0].position, els[0].color = sc_cut, (1.0, 0.12, 0.002, 1.0)
    els.new(0.5 * (sc_cut + n_hi)).color = (1.0, 0.34, 0.006, 1.0); els[-1].position, els[-1].color = n_hi, (1.0, 0.58, 0.018, 1.0)
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0); mx, mx_bf, mx_sh = (n("ShaderNodeMixShader") for _ in range(3))
    fac_s = m_f2.outputs["Value"]
    if f_nd is not None:
        m_fd = n("ShaderNodeMath"); m_fd.operation, m_fd.use_clamp = "MULTIPLY", True
        nt.links.new(fac_s, m_fd.inputs[0]); nt.links.new(f_nd.outputs[0], m_fd.inputs[1]); fac_s = m_fd.outputs["Value"]
    for s, d in ((tc.outputs["Object"], nw.inputs["Vector"]), (nw.outputs["Color"], vsc.inputs[0]), (tc.outputs["Object"], vadd.inputs[0]), (vsc.outputs["Vector"], vadd.inputs[1]), (vadd.outputs["Vector"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n1.outputs["Fac"], mx_n.inputs[2]), (n2.outputs["Fac"], mx_n.inputs[3]), (geo.outputs["Normal"], vdot.inputs[0]), (geo.outputs["Incoming"], vdot.inputs[1]), (vdot.outputs["Value"], m_abs.inputs[0]), (m_abs.outputs["Value"], m_max.inputs[0]), (m_max.outputs["Value"], m_pow.inputs[0]), (m_pow.outputs["Value"], m_f1.inputs[0]), (mr_a.outputs["Result"], m_f1.inputs[1]), (m_f1.outputs["Value"], m_f2.inputs[0]), (mx_n.outputs[0], cr.inputs["Fac"]), (cr.outputs["Color"], em.inputs["Color"]), (mr_s.outputs["Result"], em.inputs["Strength"]), (fac_s, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]), (geo.outputs["Backfacing"], mx_bf.inputs["Fac"]), (mx.outputs["Shader"], mx_bf.inputs[1]), (tr.outputs["BSDF"], mx_bf.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_bf.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(s, d)

def _bullet_rear_offset(target_ob: Any, wins: list[tuple[int, int]], SA: Any) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    for cand in (target_ob, getattr(target_ob, "parent", None)):
        if cand is None or not wins: continue
        fcs = {fc.array_index: fc for fc in _iter_fc(cand, SA) if fc.data_path == "location"}
        if len(fcs) >= 2:
            w0, w1 = next(((a, b) for a, b in wins if b > a), wins[0])
            dx, dy = fcs[0].evaluate(float(w1)) - fcs[0].evaluate(float(w0)), fcs[1].evaluate(float(w1)) - fcs[1].evaluate(float(w0))
            if abs(dx) > 1e-4 or abs(dy) > 1e-4:
                if abs(dx) > abs(dy) * 1.5: return ((-0.155, 0.065, -0.055), (-0.008, 0.0, 0.0)) if dx >= 0.0 else ((0.155, -0.065, -0.055), (0.008, 0.0, 0.0))
                return ((-0.065, -0.155, -0.055), (0.0, -0.008, 0.0)) if dy >= 0.0 else ((0.065, 0.155, -0.055), (0.0, 0.008, 0.0))
    return (-0.065, -0.155, -0.055), (0.0, -0.008, 0.0)

def apply_v5_glock_and_bullet_kit(
    scene: Any, col: Any, gun_info: dict[str, Any] | None, bullet_cam_windows: Sequence[tuple[int, int]] = (),
    muzzle_flash_frames: Sequence[Any] = (), total_frames: int = 1440, prefix: str = "V5",
) -> dict[str, Any]:
    """V5 Glock/brass PBR, polymer SpecStrip protection, gun-light/muzzle caps, MachCone & BulletRearBase lock."""
    bpy, Vector, SA, _, _, _, V5HS = _mods()
    tcol, tf = col or scene.collection, max(1, int(total_frames))
    bcam_wins, mf_wins = _norm_wins(bullet_cam_windows, tf), _norm_wins(muzzle_flash_frames, tf)

    # 1. Glock & brass casing V5 PBR + unlink Hero_V27_GlockFrame* from ANY *GlockSpecOnly* collection
    g_objs: list[Any] = []
    if isinstance(gun_info, dict):
        for k in ("gun_meshes", "objects"): g_objs.extend(o for o in (gun_info.get(k) or ()) if o is not None)
        g_objs.extend(gun_info[k] for k in ("root", "casing", "bullet") if gun_info.get(k) is not None)
    elif isinstance(gun_info, (list, tuple, set)): g_objs.extend(o for o in gun_info if o is not None)
    mats_up = V5HS.upgrade_glock_v5_materials(g_objs) if g_objs else {}; mats_up.update(V5HS.upgrade_glock_v5_materials())
    unlinked_frame, ll_cols = 0, [c for c in bpy.data.collections if "glockspeconly" in c.name.lower()]
    for lo in bpy.data.objects:
        if lo.type == "LIGHT" and any(t in lo.name.lower() for t in ("glockspec", "glock_spec")):
            if (rc := getattr(getattr(lo, "light_linking", None), "receiver_collection", None)) is not None and rc not in ll_cols: ll_cols.append(rc)
    for c in ll_cols:
        for ob in list(c.objects):
            if ob.name.startswith("Hero_V27_GlockFrame") or "glockframe" in ob.name.lower(): c.objects.unlink(ob); unlinked_frame += 1
    # 2. Cap & widen gun lights (proportional fcurve scaling) + muzzle flash light polish
    lights_tuned: list[str] = []
    for lo in bpy.data.objects:
        if lo.type != "LIGHT" or lo.data is None: continue
        nl = lo.name.lower()
        if ("gunkey" in nl or "gun_key" in nl) and (_widen_spread(lo, 82.0, 82.0, SA) | _cap_energy(lo, 7.5, SA)): lights_tuned.append(lo.name)
        elif ("gunmoon" in nl or "gun_rim" in nl or "gunrim" in nl) and (_widen_spread(lo, 82.0, 82.0, SA) | _cap_energy(lo, 18.0, SA)): lights_tuned.append(lo.name)
        elif ("glockspec" in nl or "glock_spec" in nl) and _cap_energy(lo, 4.5, SA): lights_tuned.append(lo.name)
        elif "muzzleflash" in nl or "muzzle_flash" in nl:
            _set_attrs(lo.data, diffuse_factor=0.14); lo.visible_glossy = True
            _key_const_energy(lo.data, mf_wins, 18.0, tf, SA) if (not any(fc.data_path == "energy" for fc in _iter_fc(lo.data, SA)) and mf_wins) else _cap_energy(lo, 18.0, SA)
            lights_tuned.append(lo.name)
    # 3. AgX 3-stop molten orange-amber fireball shader (5.5..8.2) + TIR-proof MachCone/WakeShimmer visibility lock
    fire_mats: dict[str, tuple[Any, Any]] = {}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data and any(t in (nl := ob.name.lower()) for t in _FIRE_TOKS) and not any(x in nl for x in ("smoke", "spark")):
            _set_attrs(ob, visible_shadow=False, visible_diffuse=False, visible_glossy=False, visible_volume_scatter=False)
            for m in ob.data.materials:
                if m is not None: fire_mats.setdefault(m.name, (m, ob.parent or ob))
    for m in bpy.data.materials:
        if any(t in (ml := m.name.lower()) for t in _FIRE_TOKS) and not any(x in ml for x in ("smoke", "spark", "light")): fire_mats.setdefault(m.name, (m, None))
    for mnm, (mat, ref_o) in fire_mats.items(): _upgrade_muzzle_fire_mat(mat, ref_o, "outer" in mnm.lower(), SA)
    mach_mat, mach_objs = V5HS.make_camera_ray_mach_cone_mat(name=f"Mat_{prefix}_MachCone_V5", ior=1.03, roughness=0.015), []
    if (mp := mach_mat.node_tree.nodes.get("V5_MachScroll")) is not None and bcam_wins:
        _clear_fc(mach_mat.node_tree, (f'nodes["{mp.name}"].inputs[1].default_value',), SA)
        for a, b in bcam_wins:
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=a)
            mp.inputs["Location"].default_value = (0.0, -5.2, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=b)
        SA.set_fcurve_interp(mach_mat.node_tree, "LINEAR")
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.data: continue
        if any(t in ob.name.lower() for t in ("machcone", "mach_cone", "wakeshimmer", "wake_shimmer")) or any(m and any(t in m.name.lower() for t in ("machcone", "mach_cone")) for m in ob.data.materials):
            if len(ob.data.materials): ob.data.materials[0] = mach_mat
            else: ob.data.materials.append(mach_mat)
            _set_attrs(ob, visible_shadow=False, visible_diffuse=False, visible_glossy=False, visible_camera=True, visible_volume_scatter=False)
            _set_vis(ob, bcam_wins, tf, SA); mach_objs.append(ob.name)
    # 4. L_{prefix}_BulletRearBase (AREA 0.16W, 3400K, warm copper, 0.22m, spread=80°, bullet-linked, non-spinning)
    rb_name, rb_created = f"L_{prefix}_BulletRearBase", None
    for lo in list(bpy.data.objects):
        if lo.type == "LIGHT" and "bulletrearbase" in lo.name.lower(): _remove_light(bpy, rb_name) if lo.name == rb_name else _disable_light(lo)
    bul_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Hero_V27_Bullet") or "herobullet" in o.name.lower() or "hero_bullet" in o.name.lower()) and not any(x in o.name.lower() for x in ("spent", "casing", "mach", "wake"))]
    if isinstance(gun_info, dict) and (gb := gun_info.get("bullet")) is not None and gb not in bul_objs: bul_objs.insert(0, gb)
    trk = (gun_info.get("bullet_tracker") if isinstance(gun_info, dict) else None) or next((o for o in bpy.data.objects if "bullettrack" in o.name.lower()), None)
    if (follow_tgt := trk or (bul_objs[0] if bul_objs else None)) is not None:
        ll_b = _reset_ll_col(bpy, f"LL_{prefix}_BulletOnly", bul_objs)
        rb_ld = bpy.data.lights.new(f"{rb_name}_Data", type="AREA")
        _set_attrs(rb_ld, shape="SQUARE", size=0.22, energy=(0.16 if bcam_wins else 0.0), use_temperature=True, temperature=3400.0, color=(1.0, 0.62, 0.30), spread=math.radians(80.0), diffuse_factor=0.20)
        off_v, tgt_v = _bullet_rear_offset(follow_tgt, bcam_wins, SA)
        rb_lo = bpy.data.objects.new(rb_name, rb_ld)
        rb_lo.location, rb_lo.rotation_euler = Vector(off_v), (Vector(tgt_v) - Vector(off_v)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        c_loc = rb_lo.constraints.new("COPY_LOCATION"); c_loc.target, c_loc.use_offset, c_loc.target_space, c_loc.owner_space = follow_tgt, True, "WORLD", "WORLD"
        _set_attrs(rb_lo, visible_camera=False, visible_diffuse=True, visible_glossy=True, visible_transmission=False, visible_volume_scatter=False)
        if hasattr(rb_lo, "light_linking"): rb_lo.light_linking.receiver_collection = ll_b
        tcol.objects.link(rb_lo)
        if bcam_wins: _key_const_energy(rb_ld, bcam_wins, 0.16, tf, SA); SA.keyframe_visibility(rb_lo, bcam_wins, total_frames=tf)
        else: rb_lo.hide_render = rb_lo.hide_viewport = True
        rb_created = rb_lo.name
    return {"glock_mats": len(mats_up), "unlinked_frame": unlinked_frame, "lights_tuned": lights_tuned, "fire_mats": list(fire_mats), "mach_objs": mach_objs, "bullet_rear_base": rb_created}

def apply_v5_lighting_and_optics_lock(
    scene: Any, col: Any, hero_head_xyz: Sequence[float] | None, cool_rim_pos: Sequence[float] | None,
    beam_light_names: Iterable[str] = (), kelvin_map: dict[str, float] | None = None,
    gobo_exclude_hero_names: Iterable[Any] = (), xray_window: tuple[int, int] | None = None,
    total_frames: int = 1440, mode: str = "cinema", look: str = "AgX - Medium High Contrast",
    samples: int = 36, cool_rim_energy: float = 18.0, cool_rim_kelvin: float = 7600.0,
) -> dict[str, Any]:
    """V5 spread/HairRim/HeroCoolRim/Gobo-exclude/Kelvin/eye-catchlight/scatter/VERTICAL/f>=1.8/AgX/OptiX lock."""
    bpy, Vector, SA, ARCH, SCOMP, V4CIN, _ = _mods()
    tcol, tf, beam_set = col or scene.collection, max(1, int(total_frames)), set(beam_light_names or ())
    widened = [lo.name for lo in bpy.data.objects if lo.type == "LIGHT" and not _is_portal(lo) and not _is_eye_cl(lo) and _widen_spread(lo, 78.0, 85.0, SA)]
    hair_capped = [lo.name for lo in bpy.data.objects if lo.type == "LIGHT" and lo.data and lo.data.type in ("SPOT", "AREA") and any(t in lo.name.lower() for t in ("hairrim", "hair_rim")) and not getattr(getattr(lo, "light_linking", None), "receiver_collection", None) and _cap_energy(lo, 8.0, SA, trigger_gt=12.0)]

    hrim_name = None
    if hero_head_xyz is not None and cool_rim_pos is not None:
        _remove_light(bpy, "L_V5_HeroCoolRim")
        ld = bpy.data.lights.new("L_V5_HeroCoolRim_Data", type="AREA")
        _set_attrs(ld, shape="RECTANGLE", size=0.55, size_y=0.85, energy=float(cool_rim_energy), use_temperature=True, temperature=float(cool_rim_kelvin), color=(1.0, 1.0, 1.0), spread=math.radians(82.0), specular_factor=0.85)
        ob, v_pos, v_tgt = bpy.data.objects.new("L_V5_HeroCoolRim", ld), Vector(cool_rim_pos), Vector(hero_head_xyz); ob.location = v_pos
        if (v_tgt - v_pos).length > 1e-6: ob.rotation_euler = (v_tgt - v_pos).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        _set_attrs(ob, visible_camera=False, visible_glossy=True, visible_transmission=False, visible_volume_scatter=False); tcol.objects.link(ob)
        if xray_window is not None and len(xray_window) >= 2 and int(xray_window[0]) <= int(xray_window[1]):
            _key_const_energy(ld, [(max(1, int(xray_window[0])), min(tf, int(xray_window[1])))], float(cool_rim_energy), tf, SA, invert=True)
        rim_objs = [o for o in bpy.data.objects if o.type in ("MESH", "CURVES") and not o.hide_render and any(k in (low := o.name.lower()) for k in _HERO_PFX) and any(t in low for t in _HERO_INC) and not any(x in low for x in _HERO_EXC)]
        if hasattr(ob, "light_linking"): ob.light_linking.receiver_collection = _reset_ll_col(bpy, "LL_V5_HeroCoolRim", rim_objs)
        hrim_name = ob.name
    gobo_excluded: list[str] = []
    hb = bpy.data.objects.get("Hero_Driver_Body") or next((o for o in bpy.data.objects if o.type == "MESH" and "driver_body" in o.name.lower()), None)
    if hb is not None and gobo_exclude_hero_names:
        if g_objs := [g for g in (x if hasattr(x, "type") else bpy.data.objects.get(str(x)) for x in gobo_exclude_hero_names) if g and g.type == "LIGHT" and hasattr(g, "light_linking")]:
            ll_vg = _reset_ll_col(bpy, "LL_V5_GoboExclHero", (hb,), exclude=True)
            for g in g_objs: g.light_linking.receiver_collection = ll_vg; gobo_excluded.append(g.name)
    user_kmap = dict(kelvin_map or {})
    applied_k = ARCH.apply_kelvin_to_lights(kelvin_map={"L_V5_HeroCoolRim": float(cool_rim_kelvin), **user_kmap})
    for lnm in applied_k:
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data is not None: _clear_fc(lo.data, ("color",), SA)
    for lo in bpy.data.objects:
        if lo.type == "LIGHT" and lo.data and "bulletrearbase" in lo.name.lower() and lo.name not in user_kmap:
            _set_attrs(lo.data, use_temperature=True, temperature=3400.0, color=(1.0, 0.62, 0.30))
    has_v5_cl = bpy.data.objects.get("V5_EyeCatchlight") is not None
    eye_disabled = [lo.name for lo in bpy.data.objects if has_v5_cl and lo.type == "LIGHT" and lo.name != "V5_EyeCatchlight" and _is_eye_cl(lo) and (_disable_light(lo) or True)]
    for lo in bpy.data.objects:
        if lo.type == "LIGHT" and hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = lo.name in beam_set
    fstop_clamped, cam = 0, getattr(scene, "camera", None)
    if cam is not None and cam.data is not None:
        cam.data.sensor_fit = "VERTICAL"
        if float(cam.data.dof.aperture_fstop) < 1.8: cam.data.dof.aperture_fstop = 1.8; fstop_clamped += 1
        for blk, dp in ((cam.data, "dof.aperture_fstop"), (cam.data.dof, "aperture_fstop")):
            for fc in _iter_fc(blk, SA):
                if fc.data_path != dp: continue
                hit = False
                for kp in fc.keyframe_points:
                    if kp.co.y < 1.8 or kp.handle_left.y < 1.8 or kp.handle_right.y < 1.8:
                        kp.co.y, kp.handle_left.y, kp.handle_right.y = max(1.8, kp.co.y), max(1.8, kp.handle_left.y), max(1.8, kp.handle_right.y); hit = True; fstop_clamped += 1
                if hit: fc.update()
    comp_tree = SCOMP.setup_agx_compositor(scene, mode=mode, look=look, glare_threshold=1.48, glare_maximum=8.0, halation=True, halation_fac=0.09, vignette_factor=0.18, grain_fac=0.012, dispersion=0.0)
    V4CIN.apply_cycles53_optix_lock(scene, spp=int(samples), native_720=False)
    return {"widened_lights": widened, "hair_rim_capped": hair_capped, "hero_cool_rim": hrim_name, "gobo_excluded": gobo_excluded, "kelvin_lights": len(applied_k), "eye_catchlights_disabled": eye_disabled, "fstop_clamped": fstop_clamped, "compositor": comp_tree.name if comp_tree else None, "samples": int(scene.cycles.samples)}

def _walk_trees(nt: Any, seen: set[int] | None = None) -> list[tuple[Any, Any]]:
    if nt is None or (ptr := int(nt.as_pointer())) in (seen := set() if seen is None else seen): return []
    seen.add(ptr); pairs = [(nt, nd) for nd in list(nt.nodes)]
    for nd in list(nt.nodes):
        if nd.type == "GROUP" and getattr(nd, "node_tree", None) is not None: pairs.extend(_walk_trees(nd.node_tree, seen))
    return pairs

def sanitize_v5_pbr_hygiene(scene: Any) -> dict[str, Any]:
    """Enforce binary metals, Tangent on anisotropic metals, Env_* Oren-Nayar >=0.35, zero fake emission & CURVES r>=1.2e-5."""
    bpy, _, _, _, _, _, _ = _mods()
    import numpy as np  # type: ignore[import-not-found]
    mat_owners: dict[str, tuple[Any, list[Any]]] = {}
    for ob in (list(scene.objects) if scene is not None else list(bpy.data.objects)):
        if ob.type in ("MESH", "CURVES", "CURVE", "FONT"):
            for sl in getattr(ob, "material_slots", ()):
                if sl.material and sl.material.use_nodes and sl.material.node_tree: mat_owners.setdefault(sl.material.name, (sl.material, []))[1].append(ob)
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree and m.name not in mat_owners: mat_owners[m.name] = (m, [])
    st, seen_bsdf = {"mid_metals_fixed": 0, "tangents_linked": 0, "env_diff_rough_fixed": 0, "fake_emission_fixed": 0, "curves_clamped": 0, "curve_pts_clamped": 0}, set()
    for mnm, (mat, owners) in mat_owners.items():
        if "animatic" in (ml := mnm.lower()): continue
        owner_names = [o.name for o in owners]
        is_env = (any(n.startswith("Env_") for n in owner_names) or ml.startswith("mat_env_")) and not any(t in ml for t in _ENV_SKIP)
        is_emit_exempt = any(t in ml for t in _EMIT_EXEMPT) or any(any(t in n.lower() for t in _EMIT_EXEMPT) for n in owner_names)
        has_uv = any(o.type == "MESH" and o.data and len(o.data.uv_layers) > 0 for o in owners)
        for owner_nt, nd in _walk_trees(mat.node_tree):
            if nd.type != "BSDF_PRINCIPLED" or (b_ptr := int(nd.as_pointer())) in seen_bsdf: continue
            seen_bsdf.add(b_ptr); mt, an, tg = nd.inputs.get("Metallic"), nd.inputs.get("Anisotropic"), nd.inputs.get("Tangent")
            if mt is not None and not mt.is_linked and 0.08 < (mv := float(mt.default_value)) < 0.84:
                mt.default_value = 0.0 if mv < 0.45 else 1.0; st["mid_metals_fixed"] += 1
            is_metal = mt is not None and (mt.is_linked or float(mt.default_value) >= 0.85)
            an_val = float(an.default_value) if (an is not None and not an.is_linked) else (1.0 if an is not None else 0.0)
            if tg is not None and not tg.is_linked and ((is_metal and an_val > 0.05) or an_val > 0.10):
                tan = owner_nt.nodes.new("ShaderNodeTangent"); tan.name, tan.direction_type = "V5_AutoTangent", ("UV_MAP" if has_uv else "RADIAL")
                if tan.direction_type == "RADIAL": tan.axis = "Z"
                owner_nt.links.new(tan.outputs["Tangent"], tg); st["tangents_linked"] += 1
            tr, al = nd.inputs.get("Transmission Weight"), nd.inputs.get("Alpha")
            is_dielectric = mt is None or (not mt.is_linked and float(mt.default_value) <= 0.15)
            is_opaque = (tr is None or (not tr.is_linked and float(tr.default_value) <= 0.20)) and (al is None or al.is_linked or float(al.default_value) >= 0.99)
            if is_env and is_dielectric and is_opaque and owner_nt == mat.node_tree:
                dr, rgh = nd.inputs.get("Diffuse Roughness"), nd.inputs.get("Roughness")
                if (rgh is None or rgh.is_linked or float(rgh.default_value) >= 0.12) and dr is not None and not dr.is_linked and float(dr.default_value) < 0.35:
                    dr.default_value = 0.55; st["env_diff_rough_fixed"] += 1
            if not is_emit_exempt and is_opaque and (es := nd.inputs.get("Emission Strength")) is not None and not es.is_linked and 0.0 < float(es.default_value) < 0.25:
                es.default_value = 0.0; st["fake_emission_fixed"] += 1
    for ob in bpy.data.objects:
        if ob.type == "CURVES" and ob.data and (ra := ob.data.attributes.get("radius")) is not None and len(ra.data):
            arr = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", arr)
            if (bad := int(np.sum(arr < 1.2e-5))) > 0:
                ra.data.foreach_set("value", np.maximum(arr, np.float32(1.2e-5))); ob.data.update_tag()
                st["curves_clamped"] += 1; st["curve_pts_clamped"] += bad
    return st
