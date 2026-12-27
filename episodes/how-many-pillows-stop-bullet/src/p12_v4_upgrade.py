"""p12_v4_upgrade.py — S3-12 V4.2 Real-Physics, 3:14 AM Clock, Bulge/Cuff/X-Ray Polish & Peaceful Ending (<= 348L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_ROOT = _EP_SRC.parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p12_hero_acting as ACT, p12_v3_lookdev as P12V3  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
_CLOCK_BLENDKIT_ID = "514be0ba-c076-4b07-8d2c-bfa4a809a2b4"
def _resolve_clock_decal() -> Path:
    return next((p for p in (_EP_ROOT / "assets" / "v4_clock_314am.png", Path("/opt/newton_repo/episodes/how-many-pillows-stop-bullet/assets/v4_clock_314am.png")) if p.is_file()), _EP_ROOT / "assets" / "v4_clock_314am.png")
def _upgrade_gun_hands(scene: Any, gun_info: dict[str, Any] | None, C: Any) -> dict[str, Any]:
    if not isinstance(gun_info, dict): return {"grounded": False}
    if (rest := gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P12_BallisticRest")) is not None: rest.animation_data_clear(); rest.hide_viewport = rest.hide_render = True
    glock_root = gun_info.get("glock_root") or gun_info.get("gun_root")
    if glock_root is None: return {"grounded": False}
    if any(o.name.startswith(("V4_ShooterHands", "V4_RansomRest")) for o in bpy.data.objects): return {"grounded": True, "reused": True}
    mount = V4GUN.auto_ground_episode_gun(scene, glock_root, fire_frames=(int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))), mode="hands", glove_style="bare_casual", table_z=0.0)
    gun_info["glove_hand"], gun_info["v4_hands"] = mount["root"], mount; return {"grounded": True, "mode": "ransom_rest", "meshes": len(mount.get("meshes", ()))}
def _build_clock_314_image(decal_path: Path) -> bpy.types.Image:
    """Synthesize crisp 1024x512 2:1 LED '3:14' (1.22x bold beveled segments, clean gaps) + right-shifted 0.30x AM/ALM."""
    W, H = 1024, 512; out = np.full((H, W, 4), [0.005, 0.004, 0.006, 1.0], dtype=np.float32)
    xx, yy = np.linspace(0.0, 2.0, W, dtype=np.float32)[None, :], np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    def _seg(x0: float, y0: float, x1: float, y1: float, th: float, col: tuple[float, float, float], gl: float = 0.0) -> None:
        dx, dy = x1 - x0, y1 - y0; L = float(math.hypot(dx, dy)); tx, ty = dx / L, dy / L
        ux, uy = xx - 0.5 * (x0 + x1), yy - 0.5 * (y0 + y1); p, q = np.abs(ux * tx + uy * ty), np.abs(-ux * ty + uy * tx)
        d = np.maximum(q - th, p + q - 0.5 * L); m = np.clip(0.5 - d / 0.0045, 0.0, 1.0)
        if gl > 0.0: m = np.maximum(m, np.exp(-np.maximum(d, 0.0) / 0.022) * gl)
        for c in range(3): out[:, :, c] = np.maximum(out[:, :, c], m * col[c])
    def _dig(xc: float, w: float, on: str) -> None:
        g, hw, hh, yc, th = 0.024, 0.5 * w, 0.36, 0.50, 0.052
        sm = {"a": (xc - hw + g, yc + hh, xc + hw - g, yc + hh), "g": (xc - hw + g, yc, xc + hw - g, yc), "d": (xc - hw + g, yc - hh, xc + hw - g, yc - hh),
              "f": (xc - hw, yc + g, xc - hw, yc + hh - g), "b": (xc + hw, yc + g, xc + hw, yc + hh - g), "e": (xc - hw, yc - hh + g, xc - hw, yc - g), "c": (xc + hw, yc - hh + g, xc + hw, yc - g)}
        for k, (x0, y0, x1, y1) in sm.items(): _seg(x0, y0, x1, y1, th if k in on else th * 0.90, (1.0, 0.34, 0.19) if k in on else (0.055, 0.014, 0.014), 0.14 if k in on else 0.0)
    _dig(0.255, 0.28, "abcdg"); _dig(0.760, 0.19, "bc"); _dig(1.250, 0.33, "bcfg")
    for dy_c in (-0.175, 0.175):
        rc = np.hypot(xx - 0.545, yy - (0.50 + dy_c)); mc = np.maximum(np.clip(0.5 - (rc - 0.052) / 0.0045, 0.0, 1.0), np.exp(-np.maximum(rc - 0.052, 0.0) / 0.022) * 0.14)
        for c, cv in enumerate((1.0, 0.34, 0.19)): out[:, :, c] = np.maximum(out[:, :, c], mc * cv)
    if decal_path.is_file():
        src_im = bpy.data.images.load(str(decal_path), check_existing=False); sw, sh = int(src_im.size[0]), int(src_im.size[1])
        buf = np.empty(sw * sh * 4, dtype=np.float32); src_im.pixels.foreach_get(buf); src_rgb = buf.reshape(sh, sw, 4)[:, :, :3]
        x0d, x1d, y0d, y1d = int(1.630 * 0.5 * W), int(1.945 * 0.5 * W), int(0.57 * H), int(0.90 * H)
        xs, ys = np.clip((np.linspace(0.782, 0.930, x1d - x0d) * sw).astype(int), 0, sw - 1), np.clip((np.linspace(0.550, 0.692, y1d - y0d) * sh).astype(int), 0, sh - 1)
        patch = np.clip((src_rgb[np.ix_(ys, xs)] - 0.04) / 0.96, 0.0, 1.0) * float(0.30 ** (1.0 / 2.2))
        out[y0d:y1d, x0d:x1d, :3] = np.maximum(out[y0d:y1d, x0d:x1d, :3], patch); bpy.data.images.remove(src_im)
    if (old_i := bpy.data.images.get("V4_Clock314_Crisp")) is not None: bpy.data.images.remove(old_i)
    img = bpy.data.images.new("V4_Clock314_Crisp", width=W, height=H, alpha=False); img.colorspace_settings.name = "sRGB"; img.pixels.foreach_set(out.ravel())
    try: img.pack()
    except Exception: pass
    return img
def _build_clock_display_mat(decal_path: Path, C: Any) -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_V4_P12_Clock314Display"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, em, add_s, lp, tr, mx_s = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeEmission", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.004, 0.004, 0.005, 1.0), 0.07
    [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.22), ("Coat Weight", 0.55), ("Coat Roughness", 0.03)) if k in bsdf.inputs]
    tc, tex = n("ShaderNodeTexCoord"), n("ShaderNodeTexImage"); tex.image, tex.extension = _build_clock_314_image(decal_path), "CLIP"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"]); nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    b6b0, b6b1 = C.BEATS.get("6B_CLOCK_555", (1213, 1284)); tf = int(C.TOTAL_FRAMES)
    for fr, val in ((1, 2.6), (max(1, b6b0 - 1), 2.6), (b6b0, 6.2), (b6b1, 6.2), (min(tf, b6b1 + 1), 2.6), (tf, 2.6)): em.inputs["Strength"].default_value = float(val); em.inputs["Strength"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT"); [nt.links.new(a, b) for a, b in ((bsdf.outputs["BSDF"], add_s.inputs[0]), (em.outputs["Emission"], add_s.inputs[1]), (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (add_s.outputs["Shader"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"]))]; return mat

def _upgrade_clock_314am(col: Any, props_info: dict[str, Any] | None, C: Any) -> dict[str, Any]:
    """Mount grounded CC0 Blendkit digital alarm clock with un-mirrored crisp 3:14 AM display on nightstand."""
    _ = props_info
    if (root := bpy.data.objects.get("Prop_P12_AlarmClockRoot")) is None: return {"upgraded": False}
    decal_path, loaded_cc0 = _resolve_clock_decal(), False
    try:
        clk = cc0_assets.load_blendkit_model(_CLOCK_BLENDKIT_ID, target_max_dim_m=0.16, ground_z0=True, collection=col, root_name="V4_P12_Clock314_Asset")
        bpy.context.view_layer.update(); clk.parent, clk.location, clk.rotation_euler = root, Vector((0.0, 0.0, 0.0)), Euler((0.0, 0.0, 0.0), "XYZ")
        [setattr(ch, "hide_viewport", True) or setattr(ch, "hide_render", True) for ch in list(clk.children_recursive) if ch.type == "MESH" and any(k in " ".join((m.name.lower() if m else "") for m in ch.data.materials) for k in ("screen", "logo"))]
        [setattr(ob, "hide_viewport", True) or setattr(ob, "hide_render", True) for nm in ("Prop_P12_ClockBody", "Prop_P12_ClockSnooze", "Prop_P12_ClockBtnL", "Prop_P12_ClockBtnR1", "Prop_P12_ClockBtnR2", "Prop_P12_Clock555LEDs", "Prop_P12_ClockAcrylic") if (ob := bpy.data.objects.get(nm)) is not None]; loaded_cc0 = True
    except Exception:
        if (old_led := bpy.data.objects.get("Prop_P12_Clock555LEDs")) is not None: old_led.hide_viewport = old_led.hide_render = True
    try: bpy.data.orphans_purge(do_recursive=True)
    except Exception: pass
    mat_disp, bm = _build_clock_display_mat(decal_path, C), bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    if loaded_cc0:
        xf, xc, hw, hh, ax, az, rc = Matrix.Translation((0.0, -0.0643, 0.0475)), -0.0010, 0.0480, 0.0240, 0.0558, 0.0368, 0.026
        iv = [bm.verts.new(xf @ Vector(c)) for c in ((xc - hw, 0.0, -hh), (xc + hw, 0.0, -hh), (xc + hw, 0.0, hh), (xc - hw, 0.0, hh))]
        ov = [bm.verts.new(xf @ Vector((sx * (ax - rc) + rc * math.cos(a), 0.0, sz * (az - rc) + rc * math.sin(a)))) for sx, sz, a0 in ((-1, -1, math.pi), (1, -1, 1.5 * math.pi), (1, 1, 0.0), (-1, 1, 0.5 * math.pi)) for k in range(7) for a in (a0 + 0.5 * math.pi * k / 6.0,)]
        f_in = bm.faces.new(iv); f_in.smooth = False; [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f_in.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))]
        for q in range(4):
            a0, a1, s0 = iv[q], iv[(q + 1) % 4], q * 7
            for f_vs in [(a0, ov[s0 + k], ov[s0 + k + 1]) for k in range(6)] + [(a0, ov[s0 + 6], ov[(s0 + 7) % 28], a1)]: f_r = bm.faces.new(f_vs); f_r.smooth = False; [setattr(lp[uv_l], "uv", (0.005, 0.005)) for lp in f_r.loops]
    else:
        xf, hw, hh = Matrix.Translation((0.0, -0.0285, 0.044)) @ Matrix.Rotation(math.radians(-9.8), 4, "X"), 0.072, 0.0315
        face = bm.faces.new([bm.verts.new(xf @ Vector(c)) for c in ((-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh))]); face.smooth = False; [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))]
    me = bpy.data.meshes.new("Mesh_V4_P12_Clock314Display"); me.materials.append(mat_disp); bm.normal_update(); bm.to_mesh(me); bm.free()
    disp = bpy.data.objects.new("V4_P12_Clock314Display", me); disp.parent, disp.visible_shadow = root, False; col.objects.link(disp); return {"upgraded": True, "cc0_clock": loaded_cc0, "decal": "V4_Clock314_Crisp"}

def _build_spent_bullet_mesh() -> bpy.types.Mesh:
    """Build mushroomed spent 9mm golden-copper bullet mesh (ZERO floating grey tray/slab mesh)."""
    mat_b = bpy.data.materials.new("Mat_V4_P12_SpentBulletCopper"); mat_b.use_nodes = True
    bsdf = next(n for n in mat_b.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.90, 0.48, 0.17, 1.0), 0.96, 0.17
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.45
    bm_b, ns, nr, rings = bmesh.new(), 24, 14, []
    for ir in range(nr + 1):
        u = ir / float(nr); y = (u - 0.5) * 0.024
        rb = 0.0072 * ((0.88 + 0.12 * math.sin(math.pi * min(1.0, u / 0.72))) if u < 0.72 else (1.0 + 0.30 * math.sin(math.pi * (u - 0.72) / 0.28))) * (0.42 + 0.58 * math.sin(math.pi * max(0.02, min(0.98, 1.0 - 0.5 * max(0.0, (u - 0.90) / 0.10)))))
        rings.append([bm_b.verts.new((rr * math.cos(a), y, rr * math.sin(a))) for k in range(ns) for a in (2.0 * math.pi * k / ns,) for rr in (rb * (0.94 if (0.18 < u < 0.68 and k % 4 == 0) else 1.0) * (1.0 + (0.15 * math.cos(3.0 * a + 0.4) if u > 0.74 else 0.0)),)])
    for ir in range(nr):
        for k in range(ns): bm_b.faces.new((rings[ir][k], rings[ir][(k + 1) % ns], rings[ir + 1][(k + 1) % ns], rings[ir + 1][k])).smooth = True
    bm_b.faces.new(list(reversed(rings[0]))).smooth = False; bm_b.faces.new(rings[-1]).smooth = True
    bmesh.ops.recalc_face_normals(bm_b, faces=list(bm_b.faces)); bm_b.normal_update()
    me_b = bpy.data.meshes.new("Mesh_V4_P12_SpentBullet"); me_b.materials.append(mat_b); bm_b.to_mesh(me_b); bm_b.free(); return me_b

def _place_spent_bullet_on_duvet(scene: Any, col: Any, C: Any, duvet: Any, spent_mesh: Any) -> bpy.types.Object:
    """Rest 1.5x spent 9mm copper bullet ON TOP of evaluated Prop_P12_Duvet at (-0.02, 1.04, z_top+0.0085) + 0.5W rim."""
    tf, b6c0 = int(C.TOTAL_FRAMES), int(C.BEATS.get("6C_DUVET_SLEEP", (1285, 1440))[0])
    sb = bpy.data.objects.new("V4_P12_SpentBullet_000", spent_mesh)
    sb.rotation_mode, sb.scale, sb.visible_shadow = "QUATERNION", Vector((1.5, 1.5, 1.5)), True; col.objects.link(sb)
    saved_ss = [(m, m.show_viewport) for m in (duvet.modifiers if duvet else ()) if m.type == "SUBSURF" and not m.show_viewport]
    for m, _ in saved_ss: m.show_viewport = True
    prev_q, p_ref = None, Vector((-0.02, 1.04, 0.992))
    try:
        for fr in sorted(set(range(b6c0, tf + 1, 4)) | {b6c0, 1296, 1320, 1336, 1356, 1362, 1380, 1410, tf}):
            scene.frame_set(fr); bpy.context.view_layer.update()
            u_roll = SA.smoothstep(1306.0, 1352.0, float(fr)); bx, by = SA.lerp(-0.014, -0.020, u_roll), SA.lerp(1.032, 1.040, u_roll)
            z_top, hit_n = 0.983, Vector((0.0, 0.0, 1.0))
            if duvet is not None:
                duv_e = duvet.evaluated_get(bpy.context.evaluated_depsgraph_get()); inv_m = duv_e.matrix_world.inverted()
                ok, loc_l, nrm_l, _ = duv_e.ray_cast(inv_m @ Vector((bx, by, 1.30)), inv_m.to_3x3() @ Vector((0.0, 0.0, -1.0)))
                if ok:
                    z_top = float((duv_e.matrix_world @ loc_l).z); hit_n = (duv_e.matrix_world.to_3x3() @ nrm_l).normalized()
                    if hit_n.z < 0.0: hit_n = -hit_n
            sb.location = Vector((bx, by, z_top + 0.0085))
            if fr == 1380: p_ref = sb.location.copy()
            q = (Vector((0.0, 0.0, 1.0)).rotation_difference(hit_n) @ Euler((math.radians(8.0), math.radians(150.0 * (1.0 - u_roll) + 18.0), math.radians(38.0 + 14.0 * u_roll)), "XYZ").to_quaternion()).normalized()
            if prev_q is not None and prev_q.dot(q) < 0.0: q = -q
            prev_q, sb.rotation_quaternion = q.copy(), q; sb.keyframe_insert("location", frame=fr); sb.keyframe_insert("rotation_quaternion", frame=fr)
    finally:
        for m, sv in saved_ss: m.show_viewport = sv
    SA.set_fcurve_interp(sb, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sb, [(b6c0, tf)], total_frames=tf)
    if (old_rl := bpy.data.objects.get("L_P12_SpentBulletRim")) is not None: bpy.data.objects.remove(old_rl, do_unlink=True)
    ll_sb = bpy.data.collections.get("LL_P12_SpentBulletOnly") or bpy.data.collections.new("LL_P12_SpentBulletOnly")
    if sb.name not in ll_sb.objects: ll_sb.objects.link(sb)
    ld = bpy.data.lights.new("L_P12_SpentBulletRim_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "SQUARE", 0.075, 0.075, 0.50
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 3000.0, (1.0, 1.0, 1.0)
    if hasattr(ld, "spread"): ld.spread = math.radians(46.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.25
    rl = bpy.data.objects.new("L_P12_SpentBulletRim", ld); rl.location = p_ref + Vector((-0.11, -0.14, 0.16)); rl.rotation_euler = (p_ref - rl.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); rl.visible_camera, rl.visible_diffuse, rl.visible_glossy = False, True, True
    if hasattr(rl, "visible_volume_scatter"): rl.visible_volume_scatter = False
    if hasattr(rl, "light_linking"): rl.light_linking.receiver_collection = ll_sb
    col.objects.link(rl); SA.keyframe_visibility(rl, [(b6c0, tf)], total_frames=tf); return sb
def _cinch_fitted_cuffs(rig: Any, shirt: Any) -> int:
    """Close flared shirt cuffs snugly onto wrists in bind space (ZERO flaring paper cuffs / black wrist gap)."""
    if rig is None or shirt is None or shirt.type != "MESH" or shirt.get("_v42_cuffs_cinched"): return 0
    moved = 0
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        if f"lowerarm01.{side}" not in rig.data.bones or f"wrist.{side}" not in rig.data.bones: continue
        el, wr = Vector(rig.data.bones[f"lowerarm01.{side}"].head_local), Vector(rig.data.bones[f"wrist.{side}"].head_local); ab = wr - el; ab2 = max(1e-8, ab.length_squared)
        for v in shirt.data.vertices:
            if v.co.x * sgn < 0.24: continue
            t = (v.co - el).dot(ab) / ab2
            if not (0.76 <= t <= 1.12): continue
            d = v.co - (el + t * ab); r = d.length
            if 1e-5 < r < 0.095: w_c = SA.smoothstep(0.76, 0.96, t); v.co = (el + SA.lerp(t, min(t, 1.004), w_c) * ab) + (d / r) * SA.lerp(r, min(r, 0.0398), w_c); moved += 1
    if moved: shirt.data.update(); shirt["_v42_cuffs_cinched"] = True
    return moved
def _fast_bake_v4_physics(scene: Any, tf: int) -> None:
    rb_col = scene.rigidbody_world.collection if scene.rigidbody_world else None
    keep = set(rb_col.objects) if rb_col else set()
    for o in list(keep):
        p = o.parent
        while p is not None: keep.add(p); p = p.parent
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and not o.hide_viewport]
    saved_ss = [(m, m.show_viewport) for o in keep for m in getattr(o, "modifiers", ()) if m.type == "SUBSURF" and m.show_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    for m, _ in saved_ss: m.show_viewport = False
    try: V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    finally:
        for m, sv in saved_ss: m.show_viewport = sv
        for o, hv in saved_hv: o.hide_viewport = hv
def _upgrade_physics_and_vfx(scene: Any, col: Any, C: Any, pillows_info: dict[str, Any], duvet: Any, spent_bullet_mesh: Any) -> dict[str, Any]:
    """Attach BOX colliders, sharpened Pillow 7 bulge, RB feathers (hidden before Beat 6C), duvet bullet & smoke."""
    tf, drop_f = int(C.TOTAL_FRAMES), int(getattr(C, "STACK_DROP_FRAME", 1260))
    f_s1, f_s2, f_p1, f_stp = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]), int(C.EV["pillow1_hit"]), int(C.EV["bullet_stop"])
    for nm, sh, fric, rest in (("Env_P12_Floor", "BOX", 0.72, 0.18), ("Prop_P12_Mattress", "BOX", 0.80, 0.12)):
        if (ob := bpy.data.objects.get(nm)) is not None: V4PHYS.ensure_passive_collider(ob, friction=fric, restitution=rest, shape=sh)
    p7, bulge_ok = pillows_info.get("pillow7") or bpy.data.objects.get("Hero_P12_StackPillow_07"), False
    if p7 is not None:
        scene.frame_set(f_stp); bpy.context.view_layer.update()
        mw, inv3 = p7.matrix_world.copy(), p7.matrix_world.inverted().to_3x3()
        ref_pts = p7.data.shape_keys.reference_key.data if p7.data.shape_keys else p7.data.vertices
        y_rear_w = max(((mw @ p.co).y for p in ref_pts if p.co.y > 0.005 and abs((mw @ p.co).x) < 0.025 and abs((mw @ p.co).z - float(C.Z_LINE)) < 0.025), default=float(C.Y_STACK_BACK) - 0.012)
        c_bulge, n_bulge = Vector((0.0, y_rear_w, float(C.Z_LINE))), Vector((0.02, 0.94, 0.34)).normalized()
        sk = V4PHYS.add_soft_impact_bulge(p7, tuple(c_bulge), tuple(n_bulge), 0.065, 0.042, 968, f_stp, 1138, 0.84)
        if sk is not None:
            ref_pts = p7.data.shape_keys.reference_key.data
            for i in range(len(ref_pts)):
                if ref_pts[i].co.y <= 0.002: sk.data[i].co = ref_pts[i].co.copy(); continue
                r_c = ((mw @ ref_pts[i].co) - c_bulge).length
                if r_c < 0.042: sk.data[i].co += inv3 @ (n_bulge * (0.009 * math.exp(-((r_c / 0.022) ** 2.0))))
            for fr, val in ((1, 0.0), (968, 0.0), (1055, 0.56), (f_stp, 1.0), (1103, 0.86), (1109, 0.96), (1116, 0.84), (1124, 0.90), (1132, 0.84), (1140, 0.84), (1212, 0.82), (drop_f, 0.50)): sk.value = float(val); sk.keyframe_insert("value", frame=int(fr))
            SA.set_fcurve_interp(p7.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); bulge_ok = True
    fth_src = (pillows_info.get("burst_feathers") or [None])[0]; fth_mesh = fth_src.data if fth_src is not None else None
    rb_f1 = V4PHYS.spawn_rigidbody_burst_items(fth_mesh, (-0.03, float(C.Y_SINGLE_PILLOW) + 0.08, float(C.Z_LINE) + 0.02), (-0.65, 0.35, 0.65), f_p1, count=10, speed=1.25, spread=0.75, mass=0.004, angular_vel=14.0, restitution=0.12, seed=121, col=col, name_prefix="V4_P12_RBFth1")
    rb_f2_l = V4PHYS.spawn_rigidbody_burst_items(fth_mesh, (-0.22, float(C.Y_STACK_BACK) - 0.01, float(C.Z_LINE) + 0.04), (-0.75, 0.15, 0.65), f_stp + 2, count=7, speed=0.92, spread=0.62, mass=0.004, angular_vel=11.0, restitution=0.10, seed=122, col=col, name_prefix="V4_P12_RBFth7L")
    rb_f2_r = V4PHYS.spawn_rigidbody_burst_items(fth_mesh, (0.22, float(C.Y_STACK_BACK) - 0.01, float(C.Z_LINE) + 0.04), (0.72, 0.10, 0.68), f_stp + 2, count=7, speed=0.92, spread=0.62, mass=0.004, angular_vel=11.0, restitution=0.10, seed=123, col=col, name_prefix="V4_P12_RBFth7R")
    for grp, win in ((rb_f1, [(f_p1, 378)]), (rb_f2_l + rb_f2_r, [(f_stp + 2, min(drop_f - 1, 1259))])):
        for o in grp:
            o.visible_shadow = False; SA.keyframe_visibility(o, win, total_frames=tf)
            if o.rigid_body: o.rigid_body.linear_damping, o.rigid_body.angular_damping = 0.66, 0.42
    spent_obj = _place_spent_bullet_on_duvet(scene, col, C, duvet, spent_bullet_mesh)
    plumes = [V4PHYS.spawn_volumetric_smoke_plume("V4_P12_SmokeShot1", (0.0, float(C.Y_MUZZLE) + 0.035, float(C.Z_LINE)), (0.0, 1.0, 0.28), f_s1, f_s1 + 8, f_s1 + 46, scale_end=0.14, color=(0.74, 0.78, 0.84), density=2.0, emission_hot=5.8, col=col), V4PHYS.spawn_volumetric_smoke_plume("V4_P12_SmokeShot2", (0.0, float(C.Y_MUZZLE) + 0.035, float(C.Z_LINE)), (0.0, 1.0, 0.28), f_s2, f_s2 + 7, f_s2 + 34, scale_end=0.14, color=(0.74, 0.78, 0.84), density=2.0, emission_hot=5.8, col=col), V4PHYS.spawn_volumetric_smoke_plume("V4_P12_SmokePillow1", (0.0, float(C.Y_SINGLE_PILLOW) + 0.075, float(C.Z_LINE)), (-0.35, 0.85, 0.35), f_p1, f_p1 + 12, f_p1 + 64, scale_end=0.15, color=(0.86, 0.84, 0.80), density=1.5, emission_hot=0.0, col=col), V4PHYS.spawn_volumetric_smoke_plume("V4_P12_SmokeCatch7", (0.0, float(C.Y_BULLET_STOP) - 0.01, float(C.Z_LINE) + 0.015), (0.0, 0.20, 1.0), f_stp, f_stp + 10, f_stp + 42, scale_end=0.14, color=(0.82, 0.84, 0.88), density=1.6, emission_hot=0.0, col=col)]
    _fast_bake_v4_physics(scene, tf); return {"bulge": bulge_ok, "rb_feathers": len(rb_f1) + len(rb_f2_l) + len(rb_f2_r), "spent_bullet": spent_obj, "plumes": len(plumes)}
def _clear_keys_from(id_data: Any, f_min: int) -> None:
    ad = getattr(id_data, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in reversed(list(fc.keyframe_points)):
            if kp.co.x >= float(f_min) - 0.1: fc.keyframe_points.remove(kp)
def _pose_gentle_p7_fingers(rig: Any, f: int) -> None:
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        for fi, curl, fan in ((2, 22.0, 2.0), (3, 24.0, 0.4), (4, 22.0, -0.8), (5, 14.0, -2.0)):
            for seg, mult in ((1, 0.42), (2, 0.50), (3, 0.40)):
                if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curl * mult), 0.0, math.radians(fan * sgn) if seg == 1 else 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
        for seg, (rx, rz) in ((1, (-10.0, sgn * 18.0)), (2, (-6.0, sgn * 8.0)), (3, (0.0, 0.0))):
            if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
def _upgrade_beat5_and_ending(scene: Any, hero_info: dict[str, Any], props_info: dict[str, Any] | None, C: Any) -> dict[str, Any]:
    """Fix Beat 5 finger clearance + f1098 nose proximity & Beat 6C peaceful deadpan sleep + unclipped tucked hands."""
    rig, body = hero_info["rig"], hero_info["body"]
    tf, px_h, y_p7_f, z_sc = int(C.TOTAL_FRAMES), float(C.PILLOW_HALF_X), float(C.Y_PILLOW7_FRONT), float(C.Z_STACK_CENTER)
    rig_pos, duvet = tuple(hero_info.get("pose_info", {}).get("rig_pos", ACT._DEFAULT_RIG_POS)), (props_info.get("duvet") if isinstance(props_info, dict) else None) or bpy.data.objects.get("Prop_P12_Duvet")
    if duvet is not None and duvet.data.shape_keys and "PulledUp" in duvet.data.shape_keys.key_blocks:
        kb = duvet.data.shape_keys.key_blocks["PulledUp"]; kb.slider_max = 1.10; _clear_keys_from(duvet.data.shape_keys, 1295)
        for fr, val in ((1296, 0.0), (1310, 0.18), (1328, 0.72), (1346, 1.03), (1362, 1.00), (tf, 1.00)): kb.value = float(val); kb.keyframe_insert("value", frame=int(fr))
        SA.set_fcurve_interp(duvet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    saved_vis = [(o, o.hide_viewport) for o in bpy.data.objects if o is not None and o != rig and not o.hide_viewport]
    for o, _ in saved_vis: o.hide_viewport = True
    try:
        a_p7_ok = ACT._arm_pair(px_h + 0.054, y_p7_f + 0.110, z_sc, 0.52, 1.24, 0.82, (5.2, 4.8, 4.6), (0.04, -0.996, 0.03), (-0.996, 0.04, 0.0), 0.054)
        a_p7_fl = ACT._arm_pair(px_h + 0.056, y_p7_f + 0.114, z_sc + 0.012, 0.53, 1.26, 0.85, (8.2, 6.8, 6.0), (0.04, -0.996, 0.04), (-0.996, 0.04, 0.0), 0.054)
        scene.frame_set(940); bpy.context.view_layer.update()
        pq5: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        for fr in (942, 945, 950, 974, 1008, 1032, 1035, 1040, 1068, 1088, 1098, 1106, 1118, 1134):
            scene.frame_set(fr); bpy.context.view_layer.update()
            if fr == 1098:
                for bn, rx, ry, rz in (("spine05", -0.9, 0.0, 0.0), ("spine04", -0.8, 0.0, 0.0), ("spine03", -0.7, 0.0, 0.0), ("spine02", -0.5, 0.0, 0.0), ("neck01", -0.2, 0.0, 1.4), ("head", -1.6, 0.4, 6.8), ("jaw", 6.6, 0.0, 0.0)):
                    ACT._set_q(rig, bn, rx, ry, rz, fr, pq5)
            ar = a_p7_fl if fr in (1098, 1106) else a_p7_ok; _pose_gentle_p7_fingers(rig, fr); bpy.context.view_layer.update()
            for side, (tgt, pole, clav, hf, poff) in (("L", ar[0]), ("R", ar[1])): ACT._solve_arm_ik_world(rig, side, tgt, pole, fr, pq5, clav_deg=clav, hand_frame=hf, palm_offset_fwd=poff)
        _clear_keys_from(rig, 1141)
        if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, 1141)
        scene.frame_set(1134); bpy.context.view_layer.update()
        pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        def _yank(u: float) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
            return (((0.156 - 0.012 * u, 1.074 + 0.008 * u, 0.772 + 0.194 * u), (0.25, 1.38, 0.65 + 0.04 * u), (-2.5 + 2.0 * u, -3.0, 2.0), ((-0.34, -0.90, 0.22), (0.04, 0.21, -0.97)), 0.0),
                    ((-0.098 + 0.008 * u, 1.080 + 0.008 * u, 0.774 + 0.194 * u), (-0.23, 1.38, 0.65 + 0.04 * u), (-2.5 + 2.0 * u, 3.0, -2.0), ((0.34, -0.90, 0.22), (-0.06, 0.21, -0.97)), 0.0))
        a_d0, a_dhi, a_dslp = _yank(0.0), _yank(1.0), _yank(0.98)
        f_shk = {"FACS_EyeWide_L": 1.08, "FACS_EyeWide_R": 1.08, "FACS_BrowUp_Inner": 0.94, "FACS_BrowUp_Outer": 0.74, "FACS_JawOpen_Gasp": 0.42, "FACS_NostrilFlare": 0.54, "FACS_NeckTension": 0.58}
        f_ex  = {"FACS_BrowFurrow": 0.24, "FACS_BrowUp_Outer": 0.26, "FACS_EyeWide_L": 0.32, "FACS_EyeWide_R": 0.14, "FACS_LipPress": 0.18}
        f_sig = {"FACS_BrowFurrow": 0.0, "FACS_BrowUp_Inner": 0.06, "FACS_BrowUp_Outer": 0.08, "FACS_Blink_Both": 0.52, "FACS_Smile_Big": 0.12, "FACS_LipPress": 0.0}
        f_ded = {"FACS_Blink_Both": 0.94, "FACS_BrowFurrow": 0.0, "FACS_BrowUp_Inner": 0.06, "FACS_BrowUp_Outer": 0.08, "FACS_Smile_Big": 0.18, "FACS_Smirk_Cheeky": 0.14, "FACS_CheekSquint_L": 0.04, "FACS_CheekSquint_R": 0.04, "FACS_LipPress": 0.0, "FACS_LipCornerDown": 0.0, "FACS_NoseScrunch": 0.0, "FACS_NostrilFlare": 0.0, "FACS_NeckTension": 0.0}
        p_shk = dict(spine=(-1.8, 0.0, 0.0), neck=(0.6, 0.0, 0.0), head=(1.2, 0.4, 2.0), jaw=4.6, eye_p=3.2, eye_conv=2.8, lid=(-9.2, 1.6), arm_l=a_p7_ok[0], arm_r=a_p7_ok[1], hand_l="pillow_grip", hand_r="pillow_grip", leg_tense=0.5)
        p_whp = dict(spine=(-2.8, 0.0, -5.2), neck=(1.8, 0.0, -10.2), head=(5.8, -3.2, -20.5), jaw=0.0, eye_yaw=-15.5, eye_p=7.2, eye_conv=1.0, lid=(-1.2, 0.8), arm_l=a_p7_ok[0], arm_r=a_p7_ok[1], hand_l="pillow_grip", hand_r="pillow_grip")
        p_clk = {**p_whp, "arm_l": a_d0[0], "arm_r": a_d0[1], "hand_l": "duvet_pull", "hand_r": "duvet_pull"}
        p_slp = dict(spine=(-10.5, 0.0, 0.0), neck=(-1.6, 1.8, 0.0), head=(3.8, 10.5, -4.5), jaw=0.0, eye_p=2.0, eye_yaw=0.0, lid=(5.5, 0.0), arm_l=a_dslp[0], arm_r=a_dslp[1], hand_l="duvet_sleep", hand_r="duvet_sleep", root_off=(0.0, 0.010, -0.012))
        beats6 = [
            (1148, f_shk, {**p_shk, "breath": 0.70}), *ACT._blink_triplet(1168, {**f_shk, "FACS_JawOpen_Gasp": 0.24}, {**p_shk, "jaw": 2.4, "breath": -0.50}, 14.5, 0.98),
            (1186, f_ex, {**p_shk, "spine": (-2.2, 0.0, -2.0), "head": (2.8, -1.2, -7.0), "jaw": 0.0, "eye_yaw": -14.0, "eye_p": 5.8, "lid": (-3.0, 0.4), "breath": -0.35}),
            (1198, f_ex, {**p_whp, "breath": 0.40}), (1212, {**f_ex, "FACS_Blink_Both": 0.32}, {**p_whp, "head": (6.2, -3.6, -22.0), "lid": (2.0, 1.2), "breath": -0.35}),
            (1248, f_ex, {**p_clk, "breath": 0.35}), (1286, f_ex, {**p_clk, "head": (5.8, -3.4, -20.0), "eye_yaw": -15.0, "eye_p": 7.0, "breath": -0.45}),
            *ACT._blink_triplet(1296, f_ex, {**p_clk, "head": (5.2, -2.8, -17.5), "eye_yaw": -12.0, "breath": -0.50}, 14.0, 0.98),
            (1312, f_sig, {**p_slp, "spine": (-6.0, 0.0, 0.0), "neck": (-0.6, 1.0, 0.0), "head": (2.6, 5.5, -2.0), "lid": (2.5, 0.0), "arm_l": _yank(0.45)[0], "arm_r": _yank(0.45)[1], "hand_l": "duvet_pull", "hand_r": "duvet_pull", "root_off": (0.0, 0.005, -0.006), "breath": 0.65}),
            (1336, {**f_ded, "FACS_Blink_Both": 0.80}, {**p_slp, "head": (3.4, 9.2, -4.0), "lid": (4.8, 0.0), "arm_l": a_dhi[0], "arm_r": a_dhi[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep", "breath": -0.60}),
            (1356, f_ded, {**p_slp, "breath": -0.40}), (1386, f_ded, {**p_slp, "head": (3.6, 10.0, -4.4), "breath": 0.55}),
            (1414, f_ded, {**p_slp, "head": (4.0, 10.8, -4.8), "breath": -0.50}), (tf, f_ded, {**p_slp, "head": (3.8, 10.5, -4.5), "breath": 0.30}),
        ]
        for fr, facs, kw in sorted(beats6, key=lambda x: x[0]): ACT._key_beat(rig, body, fr, pq, facs, base_pos=rig_pos, **kw)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    finally:
        for o, hv in saved_vis: o.hide_viewport = hv
    return {"ending_keyframes": len(beats6)}

def _adjust_beat6c_camera(cam_obj: Any, C: Any) -> dict[str, Any]:
    """Pull Beat 6C camera (f1285..1440 ONLY) back/up ~9% so BOTH hands stay cleanly unclipped; f1..1284 untouched."""
    if cam_obj is None: return {"adjusted": False}
    tf, b6c0 = int(C.TOTAL_FRAMES), int(C.BEATS.get("6C_DUVET_SLEEP", (1285, 1440))[0])
    _clear_keys_from(cam_obj, b6c0); _clear_keys_from(cam_obj.data, b6c0); cam_obj.rotation_mode, prev_q = "QUATERNION", None
    for fr in sorted(set(range(b6c0, tf + 1, 3)) | {b6c0, 1350, 1410, tf}):
        cp = C.camera_pose_at(float(fr)); loc0, tgt0 = Vector(cp["loc"]), Vector(cp["tgt"])
        tgt1 = tgt0 + Vector((0.0, 0.0, -0.040)); loc1 = tgt1 + (loc0 - tgt0) * 1.11 + Vector((0.0, 0.0, 0.024))
        q = (tgt1 - loc1).normalized().to_track_quat("-Z", "Y")
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q, cam_obj.location, cam_obj.rotation_quaternion = q.copy(), loc1, q
        cam_obj.keyframe_insert("location", frame=fr); cam_obj.keyframe_insert("rotation_quaternion", frame=fr)
        cam_obj.data.lens, cam_obj.data.dof.aperture_fstop, cam_obj.data.dof.focus_distance = float(cp["lens"]) * 0.90, float(cp["fstop"]) + 0.6, max(0.05, (loc1 - Vector(C.HERO_EYES_WORLD)).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam_obj.data.keyframe_insert(dp, frame=fr)
    SA.set_fcurve_interp([cam_obj, cam_obj.data], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([cam_obj, cam_obj.data], "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES]); return {"adjusted": True, "start_frame": b6c0}
def _upgrade_xray_cotton_density() -> dict[str, int]:
    """Legacy V4 Beat 4B X-ray chamber cotton fuzz pass (superseded in V5 by p12_v5_ballistics)."""
    st = {"chamber": 0, "batting": 0, "lights": 0}
    if (m_ch := bpy.data.materials.get("Mat_P12_XRay_CottonChamber")) is not None and m_ch.node_tree:
        for nd, (c6, c7) in zip([n for n in m_ch.node_tree.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA"], (((0.52, 0.48, 0.41, 1.0), (0.20, 0.18, 0.15, 1.0)), (None, (0.58, 0.54, 0.46, 1.0)), ((0.36, 0.33, 0.28, 1.0), (0.68, 0.64, 0.56, 1.0)))):
            if c6 is not None and not nd.inputs[6].is_linked: nd.inputs[6].default_value = c6
            if c7 is not None and not nd.inputs[7].is_linked: nd.inputs[7].default_value = c7
        if (bs := next((n for n in m_ch.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in (("Sheen Weight", 0.68), ("Subsurface Weight", 0.22), ("Specular IOR Level", 0.04), ("Emission Color", (0.60, 0.56, 0.48, 1.0)), ("Emission Strength", 0.18)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            st["chamber"] = 1
    for mnm in ("Mat_P12_XRay_CottonBattingBack", "Mat_P12_XRayCottonWall_A", "Mat_P12_XRayCottonWall_B"):
        if (mw := bpy.data.materials.get(mnm)) is None or not mw.node_tree: continue
        for nd in mw.node_tree.nodes:
            if nd.type != "MAP_RANGE": continue
            if mnm.endswith("Back") and abs(float(nd.inputs["To Max"].default_value) - 0.22) < 0.03: nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Max"].default_value = 0.30, 0.72, 0.64; st["batting"] += 1
            elif not mnm.endswith("Back") and abs(float(nd.inputs["To Max"].default_value) - 0.58) < 0.03: nd.inputs["To Max"].default_value = 0.82; st["batting"] += 1
            elif not mnm.endswith("Back") and abs(float(nd.inputs["From Min"].default_value) - 0.30) < 0.03: nd.inputs["From Min"].default_value = 0.20
    return st
def apply_p12_v4_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master V4.2 upgrade pass for S3-12: Ransom-Rest, 3:14 AM clock, real physics, X-ray fuzz & peaceful ending."""
    hero_info, props_info, gun_info, pillows_info = ctx["hero"], ctx["props"], ctx["gun"], ctx["pillows"]
    env_root, tf, (b4b0, b4b1) = ctx.get("env_root"), int(C.TOTAL_FRAMES), C.BEATS.get("4B_XRAY_SNOWBALL", (697, 936))
    hero_flat, duvet = {**(hero_info.get("parts") or {}), **hero_info}, (props_info.get("duvet") if isinstance(props_info, dict) else None) or bpy.data.objects.get("Prop_P12_Duvet")
    hands_st, clock_st = _upgrade_gun_hands(scene, gun_info, C), _upgrade_clock_314am(col, props_info, C)
    cuff_n, end_st, cam_st = _cinch_fitted_cuffs(hero_info.get("rig"), hero_flat.get("shirt")), _upgrade_beat5_and_ending(scene, hero_info, props_info, C), _adjust_beat6c_camera(scene.camera, C)
    phys_st, xray_st = _upgrade_physics_and_vfx(scene, col, C, pillows_info, duvet, _build_spent_bullet_mesh()), _upgrade_xray_cotton_density()
    skin_st, v4_cl = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=False), bpy.data.objects.get("V4_EyeCatchlight")
    if skin_st.get("catchlight") and v4_cl is not None:
        if (old_cl := bpy.data.objects.get("L_P12_EyeCatchlight")) is not None:
            old_cl.hide_viewport = old_cl.hide_render = True
            if getattr(old_cl, "data", None) is not None: old_cl.data.energy = 0.0
        v4_cl.location, v4_cl.rotation_euler = Vector((0.28, 0.58, 1.50)), (Vector(C.HERO_EYES_WORLD) - Vector((0.28, 0.58, 1.50))).to_track_quat("-Z", "Y").to_euler("XYZ")
    hair_st, ward_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=False), V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="sleep_henley", drenched=False)
    micro_st = V4CHAR.add_v4_living_micro_motion(hero_info["rig"], start_frame=79, end_frame=tf, breath_amp=0.80, intensity=0.45, seed=12)
    cin_st = V4CIN.apply_v4_cinema_polish(scene, preset="twilight_bedroom", samples=int(samples), hero_pos=P12V3.HERO_POS_V3, rim_offset=P12V3.RIM_OFFSET_V3, acc_offset=P12V3.ACC_OFFSET_V3, rim_scale=0.60, acc_scale=0.50, exposure_delta=-0.12, bokeh_points=P12V3.BOKEH_POINTS)
    cin_st["bedroom_v3"] = P12V3.finalize_v3_bedroom(scene, col, C, cin_st["v3"], props_info=props_info, env_root=env_root)
    if hasattr(scene, "cycles"): scene.cycles.volume_bounces = 1
    motes = V4CIN.add_atmospheric_dust_motes(scene, (-0.35, 0.85, 1.45), (2.4, 2.2, 1.3), count=85, seed=12, color=(0.88, 0.93, 1.0), emission=0.52, col=col)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P12_MoonlightShaft", (-1.48, 0.96, 1.56), (1.55, 1.15, 0.95), (0.0, math.radians(-24.0), math.radians(-12.0)), density=0.0065, color=(0.52, 0.72, 1.0), anisotropy=0.66, col=col)
    for ob in list(motes.get("layers", ())) + [shaft]: SA.keyframe_visibility(ob, [(1, b4b0 - 1), (max(int(b4b1), 960) + 1, tf)], total_frames=tf)
    return {"hands": hands_st, "clock": clock_st, "cuffs_cinched": cuff_n, "ending": end_st, "cam6c": cam_st, "physics": phys_st, "xray": xray_st, "skin": skin_st, "hair": hair_st, "wardrobe": ward_st, "micro": micro_st, "cinema": cin_st, "dust_motes": motes["count"], "moonlight_shaft": shaft.name}
