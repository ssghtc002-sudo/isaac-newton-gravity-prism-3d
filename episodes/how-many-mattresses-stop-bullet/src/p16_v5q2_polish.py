"""p16_v5q2_polish.py — S3-16 V5Q2 Beat 1C Cutaway Bullet, X-Ray Depth/Coils/Debris, Bedroom Set, Mach Cone & Lighting (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_bedroom_env as BENV, p16_v4_upgrade as V4UP, p16_xray_coils as XRAY  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402

_GLOSSY_KEEP = (
    "v5_eyecatchlight", "l_v5_herocoolrim", "l_p16_gun", "l_v5_p16_glock", "l_v5_p16_bullet",
    "light_p16_muzzle", "light_p16_s2muzzle", "light_p16_coilspark", "l_p16_xraymicro",
    "l_p16_cutawaybullet", "l_p16_lamppractical", "l_p16_sidelamppractical", "l_p16_v3_desklampglow",
)


def _scale_light(name: str, mul: float, cap: float | None = None) -> bool:
    lo = bpy.data.objects.get(name)
    if lo is None or lo.type != "LIGHT" or lo.data is None: return False
    ld, ad = lo.data, getattr(lo.data, "animation_data", None)
    hit = False
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path != "energy": continue
            for kp in fc.keyframe_points:
                nv = kp.co.y * mul
                if cap is not None: nv = min(nv, cap)
                kp.co.y = nv; kp.handle_left.y = min(kp.handle_left.y * mul, cap) if cap is not None else kp.handle_left.y * mul
                kp.handle_right.y = min(kp.handle_right.y * mul, cap) if cap is not None else kp.handle_right.y * mul
            fc.update(); hit = True
    if not hit:
        nv = float(ld.energy) * mul
        ld.energy = min(nv, cap) if cap is not None else nv
    return True


def _hide_tree(obj: Any) -> None:
    if obj is None: return
    for o in [obj, *getattr(obj, "children_recursive", ())]: V4UP._hide_perm(o)


def _patch_mix_colors(mat_name: str, c0: tuple[float, float, float, float], c1: tuple[float, float, float, float], ao_min: float | None = None) -> bool:
    m = bpy.data.materials.get(mat_name)
    if m is None or not m.use_nodes or not m.node_tree: return False
    hit = False
    for nd in m.node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
            nd.inputs[6].default_value, nd.inputs[7].default_value = c0, c1; hit = True
        elif ao_min is not None and nd.type == "MAP_RANGE" and 0.10 <= float(nd.inputs["To Min"].default_value) <= 0.55 and abs(float(nd.inputs["To Max"].default_value) - 1.0) < 0.05:
            nd.inputs["To Min"].default_value = float(ao_min)
    return hit


def _upgrade_beat1c_cutaway(col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beat 1C (f163..336): Kill corner nub & empty void, add plush foam/batting/pocket sleeves & live penetrating 9mm bullet."""
    root = xray.get("single_cutaway_root") or bpy.data.objects.get("Hero_P16_SingleCutawayRoot")
    if root is None: return {"cutaway_ok": False}
    hx, ht, f0, f1 = float(C.MATTRESS_HALF_X), 0.5 * float(C.MATTRESS_THICK), int(C.BEATS["1C_HOLLOW_SPRINGS"][0]), int(C.BEATS["1C_HOLLOW_SPRINGS"][1])
    # 1. Tuck protruding white corner rivet nub & soften rigid MDF slab edges into hand-cut fibrous batting/foam
    if (bat := bpy.data.objects.get("Hero_P16_SingleCutaway_Batting")) is not None and bat.type == "MESH":
        for v in bat.data.vertices:
            if v.co.x > hx - 0.024: v.co.x = hx - 0.024
            if v.co.y < -ht + 0.024:
                v.co.y += 0.004 * math.sin(24.0 * v.co.x + 19.0 * v.co.z)
                v.co.z += 0.0035 * math.cos(21.0 * v.co.x - 17.0 * v.co.y)
        bat.data.update()
    if (shl := bpy.data.objects.get("Hero_P16_SingleCutaway_Shell")) is not None and shl.type == "MESH":
        for v in shl.data.vertices:
            if v.co.x < -0.45 and abs(v.co.y) > ht - 0.020:
                q = abs(math.sin(math.pi * (v.co.x + v.co.z) / 0.15) * math.sin(math.pi * (v.co.x - v.co.z) / 0.15)) ** 0.55
                v.co.y += math.copysign(0.0085 * q, v.co.y)
        shl.data.update()
    _patch_mix_colors("Mat_P16_SingleCutaway_ComfortFoam", (0.20, 0.10, 0.020, 1.0), (0.38, 0.20, 0.044, 1.0))
    _patch_mix_colors("Mat_P16_SingleCutaway_DarkFelt", (0.075, 0.060, 0.044, 1.0), (0.165, 0.135, 0.102, 1.0))

    # 2. Fill empty air cavity behind coils with sculpted layered honey-foam + fibrous cotton wall
    m_cot = bpy.data.materials.get("Mat_P16_SingleCutaway_Cotton")
    m_cfm = bpy.data.materials.get("Mat_P16_SingleCutaway_ComfortFoam")
    bm_f, nx, nz = bmesh.new(), 28, 18
    x_a, x_b, z_a, z_b = -0.375, hx - 0.030, 0.385, 1.092
    fg = [[bm_f.verts.new((SA.lerp(x_a, x_b, ix / nx), 0.056 + 0.011 * math.sin(13.0 * SA.lerp(x_a, x_b, ix / nx) + 9.0 * SA.lerp(z_a, z_b, iz / nz)) + 0.005 * math.cos(27.0 * SA.lerp(z_a, z_b, iz / nz)), SA.lerp(z_a, z_b, iz / nz))) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ix in range(nx):
            fc = bm_f.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix]))
            fc.smooth, fc.material_index = True, (0 if (iz < 3 or iz > nz - 4) else 1)
    bf_o = XRAY._finish_mesh("Hero_P16_Cutaway_BackFill", bm_f, [m_cot, m_cfm], col, root, shadow=True, smooth=True)
    SA.keyframe_visibility(bf_o, [(f0, f1)], total_frames=tf)

    # 3. Wrap Beat 1C steel coils in semi-sheer stitched cylindrical pocket fabric sleeves
    m_slv, nt_s, out_s = XRAY._new_mat("Mat_P16_Cutaway_PocketSleeve")
    bs_s, tr_s, lw_s, ns_s, mx_s = (nt_s.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeMixShader"))
    ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, lw_s.inputs["Blend"].default_value = 48.0, 5.0, 0.42
    nt_s.links.new(XRAY._tex_vec(nt_s, root, (4.0, 4.0, 4.0)), ns_s.inputs["Vector"])
    nt_s.links.new(XRAY._mix_c(nt_s, ns_s.outputs["Fac"], (0.64, 0.60, 0.54, 1.0), (0.80, 0.76, 0.70, 1.0)), bs_s.inputs["Base Color"])
    XRAY._set_bsdf(bs_s, Metallic=0.0, Roughness=0.90, **{"Diffuse Roughness": 0.84, "Sheen Weight": 0.52, "Emission Strength": 0.0})
    nt_s.links.new(XRAY._mn(nt_s, "ADD", 0.16, XRAY._mn(nt_s, "MULTIPLY", XRAY._mn(nt_s, "POWER", lw_s.outputs["Facing"], 1.7, True), 0.50, True), True), mx_s.inputs["Fac"])
    nt_s.links.new(tr_s.outputs["BSDF"], mx_s.inputs[1]); nt_s.links.new(bs_s.outputs["BSDF"], mx_s.inputs[2])
    XRAY._wire_fade(nt_s, mx_s.outputs["Shader"], out_s, cull_bf=True, shadow_bypass=True)
    bm_s, xs, zs = bmesh.new(), [-0.28, -0.09, 0.10, 0.29, 0.48, 0.67, 0.84], [0.47, 0.65, 0.83, 1.00]
    for cx in xs:
        for cz in zs:
            rgs = [[bm_s.verts.new((cx + r * math.cos(a), SA.lerp(-ht + 0.028, 0.072, i / 10.0), cz + r * math.sin(a))) for k in range(18) for a in (2.0 * math.pi * k / 18.0,) for r in (0.045 * (0.94 + 0.06 * math.sin(4.0 * math.pi * i / 10.0)),)] for i in range(11)]
            for i in range(10): [setattr(bm_s.faces.new((rgs[i][k], rgs[i + 1][k], rgs[i + 1][(k + 1) % 18], rgs[i][(k + 1) % 18])), "smooth", True) for k in range(18)]
    slv_o = XRAY._finish_mesh("Hero_P16_Cutaway_CoilSleeves", bm_s, [m_slv], col, root, shadow=False, smooth=True)
    SA.keyframe_visibility(slv_o, [(f0, f1)], total_frames=tf)

    # 4. Live 9mm bullet visibly penetrating through Beat 1C cutaway (f163..335) + trailing cotton/foam shreds & glint light
    src_b = gun.get("bullet") or bpy.data.objects.get("Hero_P16_Bullet")
    if src_b is not None and src_b.type == "MESH":
        trk = bpy.data.objects.new("Hero_P16_CutawayBulletTrk", None); trk.parent = root; trk.hide_render = trk.hide_viewport = True; col.objects.link(trk)
        p0, p1 = Vector((-0.24, -0.094, 0.805)), Vector((0.58, 0.032, 0.755))
        dir_v = (p1 - p0).normalized(); q_al = dir_v.to_track_quat("Y", "Z")
        b_c = bpy.data.objects.new("Hero_P16_CutawayBullet", src_b.data.copy()); b_c.parent = trk; b_c.scale = Vector((2.3, 2.3, 2.3)); col.objects.link(b_c)
        b_c.rotation_mode = "XYZ"
        for fr in range(f0, f1, 4):
            u = (fr - f0) / float(max(1, f1 - 1 - f0))
            trk.location, trk.rotation_mode, trk.rotation_quaternion = p0.lerp(p1, u), "QUATERNION", q_al
            trk.keyframe_insert("location", frame=fr); trk.keyframe_insert("rotation_quaternion", frame=fr)
            b_c.rotation_euler = Euler((0.0, u * 16.0 * math.pi, 0.0), "XYZ"); b_c.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(trk, "LINEAR"); SA.set_fcurve_interp(b_c, "LINEAR"); SA.keyframe_visibility(b_c, [(f0, f1 - 1)], total_frames=tf)
        # Trailing wispy cotton/foam shreds behind Beat 1C bullet
        bm_w = bmesh.new()
        for k in range(16):
            ang, d_bk, rr = 2.0 * math.pi * k / 16.0 + 0.3 * math.sin(k * 2.1), 0.018 + 0.095 * ((k * 7) % 11) / 10.0, 0.008 + 0.022 * ((k * 5) % 7) / 6.0
            rad = 0.006 + 0.007 * ((k * 3) % 5) / 4.0; res = bmesh.ops.create_icosphere(bm_w, subdivisions=2, radius=1.0)
            for v in res["verts"]:
                w = 0.55 + 0.45 * abs(math.sin(3.0 * v.co.x + k) * math.cos(2.8 * v.co.z - k))
                v.co = Vector((rr * math.cos(ang) + v.co.x * rad * w, -d_bk + v.co.y * rad * 1.9 * w, rr * math.sin(ang) + v.co.z * rad * w))
            for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, (0 if k % 3 else 1)
        wk_o = XRAY._finish_mesh("Hero_P16_CutawayBulletWake", bm_w, [m_cot, m_cfm], col, trk, shadow=False, smooth=True)
        SA.keyframe_visibility(wk_o, [(f0, f1 - 1)], total_frames=tf)
        ld_b = bpy.data.lights.new("L_P16_CutawayBulletRim_Data", type="POINT"); ld_b.energy, ld_b.shadow_soft_size = 4.5, 0.04
        for k, v in (("use_temperature", True), ("temperature", 3300.0), ("color", (1.0, 0.85, 0.60))): (setattr(ld_b, k, v) if hasattr(ld_b, k) else None)
        lo_b = bpy.data.objects.new("L_P16_CutawayBulletRim", ld_b); lo_b.parent, lo_b.location = trk, Vector((0.06, -0.04, 0.07))
        lo_b.visible_camera = False; lo_b.visible_glossy = True; (setattr(lo_b, "visible_volume_scatter", False) if hasattr(lo_b, "visible_volume_scatter") else None)
        col.objects.link(lo_b); SA.keyframe_visibility(lo_b, [(f0, f1 - 1)], total_frames=tf)
        # Keep main Hero_P16_Bullet hidden until f336 so never two bullets overlap at f332..335!
        SA.keyframe_visibility(src_b, [(int(C.EV["shot1_fire"]), f0 - 1), (f1, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]))], total_frames=tf)
    return {"cutaway_ok": True}


def _replace_mesh_from_bm(obj: Any, bm: Any, mats: list[Any] | None = None) -> None:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = obj.data; sk_old = bool(me.shape_keys)
    if sk_old: obj.shape_key_clear()
    if mats is not None:
        me.materials.clear()
        for m in mats: me.materials.append(m)
    bm.to_mesh(me); bm.free(); me.update()


def _upgrade_xray_coils_foam_debris(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Fix chopped coil ends, foam-slice wire stubs, milky cavity washout & flat white hex confetti chips."""
    _ = col; f0, f1, zl = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]), float(C.Z_LINE)
    yf, yb = float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK)
    # 1. Extend all 3 HeroClipCoils past +/-0.042m lens (+/-0.072m, 7.5 turns) & hide before foam zone (f908)!
    clip_specs = (("Hero_P16_XRay_HeroClipCoil_F786", float(C.bullet_pos_at(float(C.EV["coil_clip"]))[1]), int(C.EV["coil_clip"]) - 2, 0.0145),
                  ("Hero_P16_XRay_HeroClipCoil_Y455", float(C.Y_COIL_CLIP), int(C.EV["coil_clip"]) + 19, 0.0140),
                  ("Hero_P16_XRay_HeroClipCoil_F864", float(C.bullet_pos_at(float(C.EV["tumble_90"]))[1]) - 0.005, int(C.EV["tumble_90"]) - 4, 0.0135))
    for nm, y_ctr, f_hit, z_off in clip_specs:
        if (co := bpy.data.objects.get(nm)) is None or co.type != "MESH": continue
        bm_h = bmesh.new(); XRAY._sweep_helix(bm_h, -0.0045, zl + z_off, y_ctr - 0.072, y_ctr + 0.072, lambda u: 0.0106, 0.00165, 7.5, n_st=192, n_rg=12, ph0=0.4)
        _replace_mesh_from_bm(co, bm_h)
        co.shape_key_add(name="Basis", from_mix=False); sk = co.shape_key_add(name="ImpactFlex", from_mix=False)
        for idx, v in enumerate(co.data.vertices):
            w = math.exp(-((v.co.y - y_ctr) / 0.018) ** 2) * SA.smoothstep(zl + z_off + 0.014, zl + z_off - 0.012, v.co.z)
            sk.data[idx].co = Vector((v.co.x - 0.0026 * w, v.co.y + 0.0090 * w, v.co.z + 0.0068 * w))
        for fr in sorted(set([f0, f_hit - 2, f_hit - 1] + list(range(f_hit, min(908, f_hit + 72) + 1, 2)) + [908])):
            dt = float(fr - f_hit); sk.value = 0.0 if dt < 0.0 else max(-0.20, min(1.0, 0.72 * math.exp(-dt * 0.055) * math.sin(dt * 0.55) + 0.78 * SA.smoothstep(0.0, 3.0, dt))); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(co.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(co, [(f0, 908)], total_frames=tf)

    # 2. Rebuild PocketCoilArray continuously across M1/M2 & recess M3 coils behind FoamWrap (0 severed wire stubs!)
    if (pa := bpy.data.objects.get("Hero_P16_XRay_PocketCoilArray")) is not None and pa.type == "MESH":
        bm_pa = bmesh.new()
        for row_y0, row_y1, x_sh, turns in ((yf + 0.006, 0.728, -0.0065, 11.5), (0.728, yb - 0.008, -0.0175, 8.5)):
            for cz_off in (-0.046, -0.023, 0.023, 0.046): XRAY._sweep_helix(bm_pa, x_sh, zl + cz_off, row_y0, row_y1, lambda u: 0.0098, 0.00142, turns, n_st=200, n_rg=10, ph0=cz_off * 32.0)
            for cz_off in (-0.034, 0.001, 0.035): XRAY._sweep_helix(bm_pa, x_sh - 0.0072, zl + cz_off, row_y0, row_y1, lambda u: 0.0082, 0.00120, turns, n_st=176, n_rg=10, ph0=1.4 + cz_off * 24.0)
        _replace_mesh_from_bm(pa, bm_pa)

    # 3. Recess V4_P16_M3CatchCoil cleanly behind foam cradle & extend past lens (+/-0.068m -> zero severed arcs!)
    if (m3c := bpy.data.objects.get("V4_P16_M3CatchCoil")) is not None and m3c.type == "MESH":
        y_c, f_stp, bm_c = float(C.Y_BULLET_STOP) + 0.012, int(C.EV["bullet_stop"]), bmesh.new()
        XRAY._sweep_helix(bm_c, -0.0155, zl + 0.001, y_c - 0.068, y_c + 0.068, lambda u: 0.0096, 0.00135, 8.5, n_st=180, n_rg=10, ph0=0.4)
        _replace_mesh_from_bm(m3c, bm_c)
        m3c.shape_key_add(name="Basis", from_mix=False); sk_t = m3c.shape_key_add(name="CoilTwang", from_mix=False)
        for idx, v in enumerate(m3c.data.vertices):
            w = math.exp(-((v.co.y - y_c) / 0.016) ** 2); sk_t.data[idx].co = Vector((v.co.x - 0.0015 * w, v.co.y + 0.0055 * w, v.co.z + 0.0032 * w))
        for fr in sorted(set([918, f_stp - 2] + list(range(f_stp, 1175, 2)) + [1175])):
            dt = float(fr - f_stp); sk_t.value = 0.0 if dt < 0.0 else max(-0.45, min(1.0, 0.85 * math.exp(-dt * 0.09) * math.sin(dt * 0.95) + 0.35 * SA.smoothstep(0.0, 3.0, dt))); sk_t.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(m3c.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    # 4. Deepen cavity batting, honey memory foam & raking X-ray lighting (kills milky-white washout!)
    _patch_mix_colors("Mat_P16_XRay_DarkQuiltBacking", (0.052, 0.040, 0.028, 1.0), (0.148, 0.118, 0.086, 1.0))
    _patch_mix_colors("Mat_P16_XRay_TornFibers", (0.64, 0.57, 0.46, 1.0), (0.84, 0.78, 0.68, 1.0))
    _patch_mix_colors("Mat_V4_P16_CottonTuft", (0.64, 0.59, 0.52, 1.0), (0.82, 0.77, 0.69, 1.0))
    if (mf := bpy.data.materials.get("Mat_P16_XRay_MemoryFoam")) is not None and mf.use_nodes:
        for nd in mf.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.20, 0.092, 0.015, 1.0), (0.31, 0.155, 0.032, 1.0)
            elif nd.type == "BUMP": nd.inputs["Strength"].default_value = min(0.88, float(nd.inputs["Strength"].default_value) * 1.15)
    _scale_light("L_V4_P16_XRayCavityFill", 0.24, cap=0.26); _scale_light("L_P16_XRayMicroKey", 0.56); _scale_light("L_P16_XRayMicroRim", 0.68)

    # 5. Replace flat subdivisions=1 hex chips in XRayShredBatting & Exit/Catch debris with wispy fibers & craggy sub-2 crumbs!
    if (sh := bpy.data.objects.get("V4_P16_XRayShredBatting")) is not None and sh.type == "MESH":
        bm_s = bmesh.new()
        for k in range(18):
            y_b, z_b = -0.007 - 0.026 * ((k * 7) % 11) / 10.0, -0.012 + 0.024 * ((k * 5) % 9) / 8.0
            x_b = 0.0018 + 0.0016 * math.cos(k * 2.1)
            if k % 3 == 0:
                sz = 0.0015 + 0.0010 * ((k * 3) % 4) / 3.0; res = bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=1.0)
                for v in res["verts"]:
                    w = 0.48 + 0.52 * abs(math.sin(3.9 * v.co.x + 2.8 * v.co.y + k) * math.cos(3.5 * v.co.z - 2.6 * v.co.x + k))
                    v.co = Vector((x_b + v.co.x * sz * 0.55 * w, y_b + v.co.y * sz * 1.35 * w, z_b + v.co.z * sz * 0.90 * w))
                for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, 0
            else:
                ln, ang = 0.008 + 0.010 * ((k * 11) % 7) / 6.0, -0.55 + 1.10 * ((k * 13) % 9) / 8.0
                pts = [Vector((x_b - 0.0008 * u, y_b - ln * u * math.cos(ang), z_b + ln * u * math.sin(ang) + 0.0012 * math.sin(7.0 * u + k))) for i in range(9) for u in (i / 8.0,)]
                rgs = [[bm_s.verts.new(p + (0.00042 * (1.0 - 0.72 * (i / 8.0))) * (math.cos(2.0 * math.pi * j / 6.0) * nm + math.sin(2.0 * math.pi * j / 6.0) * bn)) for j in range(6)]
                       for i, p in enumerate(pts) for tan in ((pts[min(8, i + 1)] - pts[max(0, i - 1)]).normalized(),) for bn in (tan.cross(Vector((1.0, 0.0, 0.0))).normalized(),) for nm in (bn.cross(tan).normalized(),)]
                for i in range(8):
                    for j in range(6):
                        fc = bm_s.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][(j + 1) % 6], rgs[i][(j + 1) % 6]))
                        fc.smooth, fc.material_index = True, 1
        _replace_mesh_from_bm(sh, bm_s)
    for is_f, pfx in ((True, "Mesh_V4_P16_FoamChunk_"), (False, "Mesh_V4_P16_CottonChunk_")):
        for i in range(4):
            if (me := bpy.data.meshes.get(f"{pfx}{i}")) is None: continue
            bm_d, rad, ph = bmesh.new(), (0.0072 + 0.0038 * (i / 3.0)) if is_f else (0.0080 + 0.0045 * (i / 3.0)), (17 if is_f else 43) + i * 2.1
            for lob, off in ((1.0, Vector((0, 0, 0))), (0.62, Vector((rad * 0.55, rad * 0.40, -rad * 0.25)))):
                res = bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=1.0)
                for v in res["verts"]:
                    w = 0.44 + 0.56 * abs(math.sin(3.8 * v.co.x + 2.9 * v.co.y + ph) * math.cos(3.4 * v.co.z - 2.7 * v.co.x - ph))
                    v.co = off + Vector((v.co.x * rad * lob * w * (1.2 if is_f else 1.5), v.co.y * rad * lob * w * (0.95 if is_f else 1.8), v.co.z * rad * lob * w * (0.65 if is_f else 0.72)))
            for f in bm_d.faces: f.smooth = True
            bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.normal_update(); bm_d.to_mesh(me); bm_d.free(); me.update()
    if (m_sm := bpy.data.materials.get("Mat_P16_ExitSmokeTrail")) is not None and m_sm.use_nodes and m_sm.node_tree.animation_data and m_sm.node_tree.animation_data.action:
        for fc in SA.iter_action_fcurves(m_sm.node_tree.animation_data.action, getattr(m_sm.node_tree.animation_data, "action_slot", None)):
            if "outputs[0].default_value" in fc.data_path:
                for kp in fc.keyframe_points: kp.co.y *= 0.56; kp.handle_left.y *= 0.56; kp.handle_right.y *= 0.56
    if (ed := bpy.data.objects.get("V4_P16_ExitCottonDust")) is not None and ed.data and ed.data.materials:
        m_ed = ed.data.materials[0]
        if m_ed and m_ed.use_nodes:
            for nd in m_ed.node_tree.nodes:
                if nd.type == "VOLUME_PRINCIPLED" and "Density" in nd.inputs and not nd.inputs["Density"].is_linked: nd.inputs["Density"].default_value *= 0.50
    return {"xray_polished": True}


def _add_dresser_details_and_books(col: Any, env_root: Any) -> int:
    """Add beveled walnut drawer fronts, dual brass bar pulls & varied-height colorful hardcover book rows."""
    walnut, brass = bpy.data.materials.get("Mat_P16_WalnutWood"), bpy.data.materials.get("Mat_P16_BrushedBrass")
    for kz in (34, 62, 88): _hide_tree(bpy.data.objects.get(f"V3_DresserPull_{kz}"))
    for nm in ("Prop_P16_V3_BooksDresser", "Prop_P16_V3_BooksShelf"): _hide_tree(bpy.data.objects.get(nm))
    added = 0
    if walnut is not None:
        for idx, (z0, z1) in enumerate(((0.145, 0.415), (0.435, 0.705), (0.725, 1.015))):
            BENV.box_mesh(f"Prop_P16_Q2_DrawerFront_{idx}", -2.14, -1.44, 1.824, 1.842, z0, z1, [walnut], col, env_root, bevel=0.004, plank_uv=True, bevel_segs=3, smooth_bevel=True); added += 1
            if brass is not None:
                zm = 0.5 * (z0 + z1)
                for px in (-1.94, -1.64):
                    BENV.box_mesh(f"Prop_P16_Q2_DrawerPull_{idx}_{int(-px*100)}", px - 0.055, px + 0.055, 1.806, 1.816, zm - 0.006, zm + 0.006, [brass], col, env_root, bevel=0.002)
                    for sx in (px - 0.042, px + 0.042): BENV.box_mesh(f"Prop_P16_Q2_PullPost_{idx}_{int(-sx*100)}", sx - 0.004, sx + 0.004, 1.815, 1.828, zm - 0.004, zm + 0.004, [brass], col, env_root, bevel=0.001)
                    added += 1
    pal = ((0.16, 0.052, 0.042, 1.0), (0.042, 0.088, 0.068, 1.0), (0.045, 0.068, 0.125, 1.0), (0.28, 0.19, 0.065, 1.0), (0.14, 0.13, 0.12, 1.0), (0.46, 0.40, 0.32, 1.0))
    bmats = [ARCH._new_pbr(f"Mat_P16_Q2_BookCloth_{i}", c, rough=0.78, diff_r=0.80) for i, c in enumerate(pal)]
    pmat = bpy.data.materials.get("Mat_V5_P16_BookPages") or ARCH._new_pbr("Mat_P16_Q2_BookPages", (0.85, 0.81, 0.73, 1.0), rough=0.90, diff_r=0.86)
    rows = (("Dresser", -2.08, 2.08, 1.080, ((0.032, 0.16, 0.245, 0, 0.0), (0.026, 0.15, 0.210, 1, 0.0), (0.036, 0.17, 0.258, 2, 0.0), (0.024, 0.14, 0.186, 3, 0.0), (0.030, 0.16, 0.228, 4, 0.0), (0.028, 0.15, 0.202, 5, -14.0))),
            ("Shelf", -1.32, 2.24, 1.656, ((0.028, 0.15, 0.225, 2, 0.0), (0.034, 0.16, 0.250, 0, 0.0), (0.024, 0.14, 0.178, 5, 0.0), (0.030, 0.15, 0.212, 1, 0.0), (0.036, 0.16, 0.242, 4, 0.0), (0.026, 0.14, 0.196, 3, 0.0), (0.028, 0.15, 0.220, 0, -16.0))))
    for tag, x_cur, yc, z0, specs in rows:
        for i, (bw, bd, bh, ci, tilt_y) in enumerate(specs):
            bm = bmesh.new(); ARCH._add_box(bm, (0.0, 0.0, bh * 0.5), (bw, bd, bh)); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES")
            for f in bm.faces: f.material_index = 1 if f.normal.y < -0.85 else 0
            me = bpy.data.meshes.new(f"Mesh_Prop_P16_Q2_Book_{tag}_{i}"); me.materials.append(bmats[ci]); me.materials.append(pmat)
            bm.normal_update(); bm.to_mesh(me); bm.free()
            bo = bpy.data.objects.new(f"Prop_P16_Q2_Book_{tag}_{i}", me); bo.parent = env_root
            tilt_r = math.radians(tilt_y); x_sh = (0.035 if tilt_y != 0.0 else 0.0)
            bo.location = Vector((x_cur + bw * 0.5 + x_sh, yc + (0.008 * ((i % 3) - 1)), z0))
            bo.rotation_euler = Euler((0.0, tilt_r, math.radians(3.0 * ((i % 3) - 1))), "XYZ"); col.objects.link(bo)
            x_cur += bw + 0.003; added += 1
    return added


def _upgrade_mach_cone_v5q2() -> bool:
    """Blend crisp subtle grazing-edge supersonic compression vapor shimmer onto Mat_P16_MachCone_V5 (visible at f030/f720!)."""
    mat = bpy.data.materials.get("Mat_P16_MachCone_V5")
    if mat is None or not mat.use_nodes or not mat.node_tree: return False
    nt = mat.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked or nt.nodes.get("Q2_MachVaporMix") is not None: return False
    prev = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0]); n = nt.nodes.new
    lw, geo, tc, sep, ns = (n(t) for t in ("ShaderNodeLayerWeight", "ShaderNodeNewGeometry", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise"))
    lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.36, 42.0, 5.0
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    edge = XRAY._mn(nt, "POWER", lw.outputs["Facing"], 2.4, True)
    axial = XRAY._mn(nt, "MULTIPLY", XRAY._mr(nt, sep.outputs["Y"], -0.14, -0.008, 0.0, 1.0), XRAY._mr(nt, sep.outputs["Y"], -0.006, 0.006, 1.0, 0.0), True)
    fac = XRAY._mn(nt, "MULTIPLY", XRAY._mn(nt, "MULTIPLY", edge, axial, True), XRAY._mn(nt, "MULTIPLY", XRAY._mr(nt, ns.outputs["Fac"], 0.25, 0.78, 0.35, 1.0), 0.22, True), True)
    em, lp, tr, mx1, mx2, mx3 = (n(t) for t in ("ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    mx1.name, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = "Q2_MachVaporMix", (0.86, 0.93, 1.0, 1.0), 1.45
    nt.links.new(fac, mx1.inputs["Fac"]); nt.links.new(prev, mx1.inputs[1]); nt.links.new(em.outputs["Emission"], mx1.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(prev, mx2.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx3.inputs["Fac"]); nt.links.new(mx2.outputs["Shader"], mx3.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx3.inputs[2])
    nt.links.new(mx3.outputs["Shader"], out.inputs["Surface"]); return True


def _upgrade_bedroom_lean_and_lighting(scene: Any, col: Any, env: dict[str, Any], props: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Delete duplicate center curtain, brighten ceiling, add dresser/books, stack lean, kill floor glares & trim face keys."""
    _ = (scene, props, C); env_root = env.get("env_root"); _hide_tree(bpy.data.objects.get("Env_P16_Curtain_S"))
    _patch_mix_colors("Mat_P16_NightCeiling", (0.64, 0.61, 0.57, 1.0), (0.76, 0.73, 0.69, 1.0), ao_min=0.60)
    if (mc := bpy.data.materials.get("Mat_P16_NightCeiling")) is not None and mc.use_nodes and (bs := next((n for n in mc.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Diffuse Roughness", 0.86), ("Roughness", 0.88)) if k in bs.inputs and not bs.inputs[k].is_linked]
    cb = BENV._add_light("L_P16_CeilingSoftBounce", col, "AREA", (0.0, 0.40, 1.25), (0.0, 0.50, 2.90), 28.0, (1.0, 0.92, 0.82), 2.20, 1.80, 118.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0)
    if hasattr(cb, "visible_volume_scatter"): cb.visible_volume_scatter = False
    BENV._kf_energy(cb, ((1, 28.0), (742, 28.0), (743, 0.0), (1176, 0.0), (1177, 30.0), (tf, 30.0)))
    dresser_added, glossy_off = _add_dresser_details_and_books(col, env_root), 0
    for idx, (rx_d, rz_d) in enumerate(((0.45, -0.55), (-0.35, 0.50), (-0.65, -0.45))):
        if (ob := bpy.data.objects.get(f"P16_Stack_M{idx + 1}")) is not None: ob.rotation_mode, ob.rotation_euler = "XYZ", Euler((math.radians(rx_d), 0.0, math.radians(rz_d)), "XYZ")
    for lo in bpy.data.objects:
        if lo.type == "LIGHT" and lo.data is not None and not any(lo.name.lower().startswith(p) for p in _GLOSSY_KEEP) and lo.visible_glossy:
            lo.visible_glossy = False; glossy_off += 1
    for lnm, mul in (("L_P16_WarmKey", 0.58), ("L_V4_P16_HeroWarmBounce", 0.55), ("L_V4_P16_HeroMoonFill", 0.62), ("L_V4_P16_TwilightWallBounce", 0.65), ("V4_Rembrandt_Key", 0.58), ("V4_Rembrandt_Fill", 0.65), ("V3_CinemaWarmAccent", 0.62), ("L_P16_LadderPracticalFill", 0.62), ("L_P16_TowerBackRim", 0.52), ("L_P16_TowerCrownKicker", 0.52)): _scale_light(lnm, mul)
    for mnm, rgba in (("Mat_Goyal_Slate_Shirt", (0.028, 0.046, 0.078, 1.0)), ("Mat_Goyal_Charcoal_Jeans", (0.042, 0.046, 0.056, 1.0))):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[7].is_linked and nd.blend_type in ("MULTIPLY", "MIX"): nd.inputs[7].default_value = rgba
        if (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None and not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = rgba
    return {"dresser_books": dresser_added, "glossy_off": glossy_off, "mach_cone": _upgrade_mach_cone_v5q2()}

def apply_p16_v5q2_polish(scene: Any, col: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Master S3-16 QA Round-2 polish: Beat 1C cutaway bullet, X-ray coils/foam/debris, bedroom set, Mach cone & floor-safe lighting."""
    _ = hero; tf = int(C.TOTAL_FRAMES)
    return {**_upgrade_beat1c_cutaway(col, gun, xray, C, tf), **_upgrade_xray_coils_foam_debris(col, xray, C, tf), **_upgrade_bedroom_lean_and_lighting(scene, col, env, props, C, tf)}
