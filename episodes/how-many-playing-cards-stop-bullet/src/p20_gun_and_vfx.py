"""p20_gun_and_vfx.py — S3-20 GOYAL S MO Glock 9mm, Pancaking 9mm FMJ, Muzzle/Mach/Rewind & Card-Confetti (<= 345L)."""
from __future__ import annotations
import math, random, sys; from pathlib import Path; from typing import Any
import bmesh, bpy; from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, studio_animation as SA, studio_bullet_cinema as SBC  # noqa: E402
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
_SHARD_SPECS = (
    (14.0, 0.022, 0.014, 0.62, 0.42, 0.24, 0.28, 0.3), (44.0, 0.018, 0.012, 0.74, 0.54, 0.34, 0.34, 1.1), (74.0, 0.024, 0.015, 0.58, 0.36, 0.40, 0.24, 1.9), (106.0, 0.017, 0.011, 0.70, 0.48, 0.36, 0.38, 2.7),
    (138.0, 0.021, 0.013, 0.64, 0.39, 0.28, 0.30, 3.5), (168.0, 0.025, 0.016, 0.78, 0.58, 0.18, 0.22, 4.3), (196.0, 0.019, 0.012, 0.60, 0.44, 0.12, 0.35, 5.1), (226.0, 0.023, 0.014, 0.72, 0.52, 0.08, 0.26, 0.8),
    (256.0, 0.016, 0.011, 0.66, 0.35, 0.06, 0.40, 1.7), (288.0, 0.020, 0.013, 0.56, 0.46, 0.10, 0.29, 2.6), (318.0, 0.024, 0.015, 0.76, 0.56, 0.16, 0.25, 3.8), (346.0, 0.018, 0.012, 0.68, 0.40, 0.20, 0.32, 4.9),
)

def _kf(o: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(o, a, v); o.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in sorted(dict(keys).items()): nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None)
def _set_blur(o: Any, on: bool) -> None:
    if o is not None and hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = bool(on)
def _new_mat(nm: str) -> tuple[bpy.types.Material, Any]:
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def _math(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
    [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]; return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dt: str, fac: Any, a: Any, b: Any, bl: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True
    if dt == "RGBA": nd.blend_type = bl
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    [setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]) for i, v in zip(((2, 3) if dt == "FLOAT" else (6, 7)), (a, b))]; return nd.outputs[0 if dt == "FLOAT" else 2]
def _noise(nt: Any, vec: Any, sc: float, det: float = 5.5, rgh: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, det, rgh; nt.links.new(vec, nd.inputs["Vector"]); return nd
def _wn(nt: Any, vec: Any, ws: float, wa: float, ms: float, det: float = 5.5) -> Any:
    nw, sc, ad = _noise(nt, vec, ws, 3.5, 0.55), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, ad.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", wa
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, ad.inputs[0]); nt.links.new(sc.outputs["Vector"], ad.inputs[1]); return _noise(nt, ad.outputs["Vector"], ms, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1]); return _math(nt, "ABSOLUTE", d.outputs["Value"], cl=True)
def _out_bp(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf: g, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _empty(nm: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    o = bpy.data.objects.new(nm, None); o.empty_display_type, o.empty_display_size, o.parent, o.location, o.hide_render, o.hide_viewport = "PLAIN_AXES", 0.015, parent, Vector(loc), True, True; col.objects.link(o); return o
def _finish_fx(nm: str, bm: Any, mats: Any, col: Any, parent: Any, blur: bool = False, recalc: bool = True, shadow: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{nm}"); [me.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else (mats,))]
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); o.parent, o.visible_shadow = parent, shadow
    if not shadow: [setattr(o, a, False) for a in ("visible_diffuse", "visible_glossy", "visible_volume_scatter") if hasattr(o, a)]
    _set_blur(o, blur); col.objects.link(o); return o
def _loft_uv(bm: Any, rings: list[list[Any]], uv_l: Any) -> None:
    nu, nv = len(rings) - 1, len(rings[0])
    for i in range(nu):
        u0, u1 = i / float(max(1, nu)), (i + 1) / float(max(1, nu))
        for j in range(nv): j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth = True; [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f.loops, ((u0, j / float(nv)), (u1, j / float(nv)), (u1, (j + 1) / float(nv)), (u0, (j + 1) / float(nv))))]
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh; [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Coat Weight", 0.0), ("Anisotropic", aniso)) if k in bsdf.inputs]
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float, z_table: float) -> bpy.types.Object:
    """Satin DLC slide, dark-charcoal VDI-30 polymer frame & machined-steel ballistic test rest bolted flush to Z_TABLE."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    if (m_frm := bpy.data.materials.get("Mat_V37_GlockFrame_FDE")) is not None and m_frm.use_nodes and m_frm.node_tree:
        nt_f = m_frm.node_tree
        for nm, ca, cb in (("Mix", (0.0105, 0.0110, 0.0122, 1.0), (0.0138, 0.0142, 0.0152, 1.0)), ("Mix.001", (0.0078, 0.0082, 0.0090, 1.0), (0.0142, 0.0146, 0.0154, 1.0)), ("Mix.003", None, (0.0058, 0.0062, 0.0068, 1.0))):
            if (nd := nt_f.nodes.get(nm)) is not None and nd.type == "MIX" and nd.data_type == "RGBA":
                if ca is not None and not nd.inputs[6].is_linked: nd.inputs[6].default_value = ca
                if cb is not None and not nd.inputs[7].is_linked: nd.inputs[7].default_value = cb
        if (bf := next((n for n in nt_f.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            bf.inputs["Base Color"].default_value = (0.012, 0.0125, 0.0135, 1.0); [setattr(bf.inputs[k], "default_value", v) for k, v in (("IOR", 1.49), ("Specular IOR Level", 0.42)) if k in bf.inputs]
    z_top, z_mag, z_mid, bm = z_line - 0.1055, z_line - 0.1195, 0.5 * (z_table + z_line - 0.1195), bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    [bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))) for c, s in (((0.0, 0.0, z_table + 0.008), (0.120, 0.146, 0.016)), ((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020)), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh)), ((0.0165, 0.0, jcz), (0.010, 0.052, jh)))]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        for f in list(bm.faces):
            if all(v in vp for v in f.verts): f.material_index, f.smooth = 2, False
    for p0, p1, r0, r1, sg, mi in (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_table + 0.014), (0.0, 0.0, z_table + 0.030), 0.028, 0.022, 32, 0), ((0.0, 0.0, z_mid - 0.008), (0.0, 0.0, z_mid + 0.008), 0.022, 0.022, 28, 0), ((0.0, 0.0, z_table + 0.024), (0.0, 0.0, z_mag - 0.016), 0.0175, 0.0175, 28, 1), *[((bx, by, z_table + 0.015), (bx, by, z_table + 0.021), 0.0052, 0.0048, 6, 1) for bx in (-0.046, 0.046) for by in (-0.058, 0.058)]):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P20_BallisticRest"); obj = bpy.data.objects.new("Prop_P20_BallisticRest", me)
    [me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an)) for nm, rgb, mt, rg, ns, bs, an in (("Mat_P20_RestSteel", (0.022, 0.025, 0.030, 1.0), 0.88, 0.26, 380.0, 0.04, 0.36), ("Mat_P20_RestSS", (0.60, 0.63, 0.68, 1.0), 0.96, 0.18, 260.0, 0.04, 0.36), ("Mat_P20_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0))]
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _upgrade_bullet_v38_y(bullet: Any, trk: Any, col: Any, C: Any, tf: int) -> tuple[Any, list[Any]]:
    """Upgrade bullet to S3-01 V38 144-seg 3-groove ribbed golden-copper hero (6912v) + 3 light-linked rims + Pancake SK."""
    rim_wins = [(2, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), int(C.BEATS["5_FRICTION_DEAD_STOP"][1]))]
    v38 = SBC.upgrade_to_v38_hero_bullet(bullet, trk, col, C, axis="+Y", prefix="P20", rim_windows=rim_wins, add_mushroom_sk="Pancake", centered_y=True)
    L, R_nom, sk_pan = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), v38["mushroom_sk"]
    for kb_pt, v in zip(sk_pan.data, bullet.data.vertices):
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z); u, ang, r0 = max(0.0, min(1.0, (y + 0.5 * L) / L)), math.atan2(z, x), math.hypot(x, z)
        y_new = 0.13 * L + ((-0.58 * L * (1.0 - 0.90 * (u / 0.76))) if u <= 0.76 else (-0.058 * L * (max(0.0, 1.0 - (u - 0.76) / 0.24) ** 1.7)))
        flare = SA.smoothstep(0.12, 0.68, u); petal = 1.0 + 0.048 * flare * math.sin(6.0 * ang + 0.4) + 0.022 * flare * math.cos(11.0 * ang - 0.8)
        r_use = (r0 + (R_nom - r0) * 0.86 * SA.smoothstep(0.05, 0.26, u)) if (0.04 <= u <= 0.68 and 1e-5 < r0 < R_nom) else r0
        rm = ((1.06 + 0.79 * flare) if u <= 0.70 else (1.85 + 0.26 * SA.smoothstep(0.70, 0.95, u))) * petal * (r_use / r0 if r0 > 1e-6 else 1.0); kb_pt.co = Vector((x * rm, y_new, z * rm))
    sk_pan.value = 0.0; rims = list(v38["rim_lights"])
    if trk is not None and (ll_b := bpy.data.collections.get("LL_P20_BulletOnly")) is not None:
        ld_rc = bpy.data.lights.new("L_P20_BulletRearCapFill_Data", type="AREA"); ld_rc.shape, ld_rc.size, ld_rc.size_y, ld_rc.color, ld_rc.energy = "RECTANGLE", 0.15, 0.15, (0.86, 0.82, 0.76), 0.16
        if hasattr(ld_rc, "spread"): ld_rc.spread = math.radians(68.0)
        if hasattr(ld_rc, "diffuse_factor"): ld_rc.diffuse_factor, ld_rc.specular_factor = 0.35, 1.0
        lo_rc = bpy.data.objects.new("L_P20_BulletRearCapFill", ld_rc); lo_rc.parent, lo_rc.location, lo_rc.visible_camera, lo_rc.visible_diffuse, lo_rc.visible_glossy = trk, Vector((-0.075, -0.175, -0.015)), False, True, True; lo_rc.rotation_euler = (-lo_rc.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); (setattr(lo_rc.light_linking, "receiver_collection", ll_b) if hasattr(lo_rc, "light_linking") else None); col.objects.link(lo_rc); SA.keyframe_visibility(lo_rc, [(22, 74), (750, 784)], total_frames=tf); rims.append(lo_rc)
    return sk_pan, rims

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, col: Any, C: Any, fps: int, tf: int) -> tuple[Any, list[Any]]:
    """Slide blowback via C.gun_slide_recoil(f) on Shot 1 (f2) & Shot 2 (f740) + dual spent brass casings."""
    f_s1, f_s2, f_br1, f_br2 = (int(C.EV[k]) for k in ("shot1_fire", "shot2_fire", "brass_casing_1", "brass_casing_2"))
    f_b1a, f_b4a, z_tbl = int(C.BEATS["1A_GLOCK_MACRO"][1]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]), float(getattr(C, "Z_TABLE", 0.780))
    sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 30) + 1)) | set(range(max(1, f_s2 - 2), min(tf, f_s2 + 30) + 1))):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(fs - 1, fs, fr) * (1.0 - SA.smoothstep(fs + 6, fs + 16, fr)) for fs in (f_s1, f_s2))), 0.0), "XYZ"))
    SA.set_fcurve_interp([o for o in (gun_root, slide, barrel, trigger) if o is not None], "BEZIER", handle_type="AUTO_CLAMPED"); casings: list[Any] = []
    if casing is not None:
        casing.name = "Hero_P20_BrassCasing_1"; c2 = casing.copy(); c2.name = "Hero_P20_BrassCasing_2"; col.objects.link(c2); z_rest, ej = z_tbl + 0.0048, Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008))
        for cs, f_s, f_br, f_end, vx, vy in ((casing, f_s1, f_br1, f_b1a, 0.36, -0.12), (c2, f_s2, f_br2, f_b4a, 0.56, -0.11)):
            cs.parent = None; cs.matrix_parent_inverse.identity(); cs.scale, cs.rotation_mode, cs.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(cs, True)
            f_ej = f_s + (1 if cs == c2 else 3); t_hit, g_ej = max(0.05, (f_br - f_ej) / float(fps)), 26.0; vz0 = (z_rest - ej.z + 0.5 * g_ej * t_hit * t_hit) / t_hit
            for fr in range(f_ej, f_end + 1):
                t = (fr - f_ej) / float(fps)
                if fr <= f_br: ang = 11.0 * 2.0 * math.pi * t; pos, rot = Vector((ej.x + vx * t, ej.y + vy * t, max(z_rest, ej.z + vz0 * t - 0.5 * g_ej * t * t))), Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ")
                else: tb = (fr - f_br) / float(fps); d_r = (1.0 - math.exp(-4.5 * tb)) / 4.5; bz = max(0.0, 0.54 * tb - 4.905 * tb * tb) if tb < 0.110 else (max(0.0, 0.24 * (tb - 0.110) - 4.905 * ((tb - 0.110) ** 2)) if tb < 0.159 else 0.0); pos, rot = Vector((ej.x + vx * t_hit + 0.24 * d_r, ej.y + vy * t_hit - 0.08 * d_r, z_rest + bz)), Euler((math.pi * 0.5, 1.6 * d_r, 0.65 + 0.8 * d_r), "XYZ")
                _kf(cs, fr, location=pos, rotation_euler=rot)
            SA.set_fcurve_interp(cs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cs, [(f_ej, f_end)], total_frames=tf); casings.append(cs)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown, casings

def _animate_bullet_v38(bullet: Any, trk: Any, sk_pan: Any, C: Any, tf: int) -> None:
    """Animate V38 9mm FMJ (+Y spin stopping dead at bullet_stop=1098, 1.38x open-air hero scale, 1.00x X-ray/stop & Pancake)."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_d1, f_rw0, f_rw1, f_s2, f_ent, f_stp = (int(C.EV[k]) for k in ("deck1_hit", "rewind_start", "rewind_end", "shot2_fire", "stack_entry", "bullet_stop"))
    spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.14) * ((max(0.0, 1.0 - SA.smoothstep(float(f_ent), float(f_stp), float(fr))) ** 1.5) if f_ent <= fr < f_stp else (1.0 if fr < f_ent else 0.0))
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    breaks = sorted({1, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]), int(C.BEATS["2_REWIND_TRACK"][1]), f_s2 - 1})
    kfs = sorted(set(SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=[(1, 78), (f_d1 - 6, f_d1 + 14), (252, 378), (392, 469), (f_s2 - 2, f_ent + 16), (f_stp - 14, f_stp + 8)])) | set(breaks))
    prev_q = None
    for fr in kfs:
        pos, q, sc_b = Vector(C.bullet_pos_at(float(fr))), Matrix.Rotation(smap[fr], 3, "Y").to_quaternion(), float(C.bullet_hero_scale_at(float(fr)))
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); _kf(bullet, fr, location=pos, rotation_quaternion=q, scale=Vector((sc_b, sc_b, sc_b))); _kf(trk, fr, location=pos)
        sk_pan.value = 0.0; sk_pan.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp([bullet, trk, bullet.data.shape_keys], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=breaks)
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)

def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float, y_len: float = 0.045, f_s2: int = 740, boost_s2: float = 1.25) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, sp, lw, cr, em, tr, ad, bv = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeValue"))
    tc.object, lw.inputs["Blend"].default_value = root, 0.48; nt.links.new(tc.outputs["Object"], sp.inputs["Vector"])
    ns = _wn(nt, tc.outputs["Object"], 24.0, 0.022, nsc, 5.5); _kf_val(bv, [(1, 1.0), (f_s2 - 2, 1.0), (f_s2 - 1, boost_s2), (f_s2 + 8, boost_s2), (f_s2 + 9, 1.0)], nt, "CONSTANT")
    edge = _math(nt, "POWER", _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], cl=True), 1e-4), 2.2, cl=True)
    tip = _mr(nt, sp.outputs["Y"], y_len * 0.52, y_len * 1.18, 1.0, 0.0)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, tip, cl=True), _mr(nt, ns, soot, 0.80, 0.0, 1.0), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.36, 0.008, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.78, (1.0, 0.68, 0.035, 1.0); cr.color_ramp.elements.new(0.62).color = (1.0, 0.50, 0.016, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _mr(nt, ns, soot, 0.80, s0, s1), bv.outputs[0]), fac), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], ad.inputs[0]); nt.links.new(em.outputs["Emission"], ad.inputs[1]); _out_bp(nt, out, ad.outputs["Shader"]); return mat

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """3 feathered translucent molten amber-gold muzzle shells + Shot-2 core lift & rear slide rim + trailing smoke + Mach cone."""
    f_s1, f_s2, f_ent = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]), int(C.EV["stack_entry"])
    muz = _empty("VFX_P20_MuzzleRoot", crown_fn(1.0), col)
    [_kf(muz, fr, location=Vector(crown_fn(float(fr)))) for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 26) + 1)) | set(range(max(1, f_s2 - 2), min(tf, f_s2 + 26) + 1)))]
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED")
    mc, mm_, mo = _make_fire_mat("Mat_P20_MuzzleCore", muz, 2.4, 5.0, 0.44, 0.88, 32.0, 0.032, f_s2, 1.25), _make_fire_mat("Mat_P20_MuzzleMid", muz, 1.5, 3.2, 0.46, 0.64, 40.0, 0.044, f_s2, 1.20), _make_fire_mat("Mat_P20_MuzzleOuter", muz, 0.8, 1.9, 0.48, 0.40, 48.0, 0.056, f_s2, 1.15)
    flashes, fl_wins = [], [(f_s1, f_s1 + 5), (f_s2, f_s2 + 5)]
    for i, (nm, y_len, rad, tb, ph, mt) in enumerate((("VFX_P20_MuzzleCore", 0.030, 0.0096, 0.14, 0.4, mc), ("VFX_P20_MuzzleJet", 0.042, 0.0138, 0.18, 2.1, mm_), ("VFX_P20_MuzzleSideFlare", 0.052, 0.0172, 0.22, 4.2, mo))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr_n = 1.0 + tb * (0.58 * math.sin(3.0 * ang + 2.6 * uy + ph) + 0.42 * math.cos(5.0 * ang - 3.2 * uy + ph))
            env = (max(0.0, math.sin(math.pi * (u01 ** 0.52))) ** 0.92) * (1.0 - 0.34 * u01)
            v.co = Vector((rad * ux * env * tr_n, -0.001 + y_len * u01, rad * uz * env * tr_n))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz); m_i = 1.0 + 0.02 * i
        [_kf(fl, f_s1 + o_, scale=Vector((sc * m_i, sc * m_i, sc * m_i))) for o_, sc in ((0, 1.24), (1, 1.38), (2, 1.15), (3, 0.70), (4, 0.35), (5, 0.16))]
        [_kf(fl, f_s2 + o_, scale=Vector((scx * m_i, scy * m_i, scz * m_i))) for o_, scx, scy, scz in ((0, 0.94, 1.16, 0.92), (1, 1.04, 1.38, 0.98), (2, 0.96, 1.42, 0.92), (3, 0.58, 0.88, 0.56), (4, 0.28, 0.42, 0.28), (5, 0.12, 0.18, 0.12))]
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, fl_wins, total_frames=tf); flashes.append(fl)
    ld = bpy.data.lights.new("Light_P20_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.42, 0.024), 0.045, 0.0
    ml = bpy.data.objects.new("Light_P20_MuzzleFlash", ld); ml.parent, ml.location, ml.visible_glossy = muz, Vector((0.0, 0.032, 0.002)), False; col.objects.link(ml)
    fl_en = [(1, 0.0), (tf, 0.0)] + [(f_s1 + o_, en) for o_, en in ((-1, 0.0), (0, 22.0), (1, 25.0), (2, 16.0), (3, 8.0), (4, 3.0), (5, 0.0))] + [(f_s2 + o_, en) for o_, en in ((-1, 0.0), (0, 15.0), (1, 16.0), (2, 14.0), (3, 6.5), (4, 2.5), (5, 0.0), (6, 0.0))]
    [_kf(ld, max(1, min(tf, fr)), energy=en) for fr, en in sorted(dict(fl_en).items())]; SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(ml, fl_wins, total_frames=tf)
    ldr = bpy.data.lights.new("Light_P20_Shot2SlideRearRim_Data", type="SPOT"); ldr.color, ldr.spot_size, ldr.spot_blend, ldr.shadow_soft_size, ldr.energy = (0.78, 0.90, 1.00), math.radians(26.0), 0.45, 0.055, 0.0
    if hasattr(ldr, "diffuse_factor"): ldr.diffuse_factor, ldr.specular_factor = 0.25, 1.90
    s2r = bpy.data.objects.new("Light_P20_Shot2SlideRearRim", ldr); s2r.location = Vector((-0.28, -1.36, 1.48)); s2r.rotation_euler = (Vector((0.0, -1.275, 1.158)) - s2r.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); s2r.visible_camera, s2r.visible_glossy, s2r.visible_diffuse = False, True, True; col.objects.link(s2r)
    [_kf(ldr, fr, energy=en) for fr, en in ((1, 0.0), (734, 0.0), (735, 58.0), (755, 58.0), (756, 0.0), (tf, 0.0))]; SA.set_fcurve_interp(ldr, "CONSTANT"); SA.keyframe_visibility(s2r, [(735, 755)], total_frames=tf)
    m_sm, nts = _new_mat("Mat_P20_MuzzleSmoke"); os_, tcs, mps, sps, wvs, bss, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tcs.object = muz; nts.links.new(tcs.outputs["Object"], mps.inputs["Vector"]); nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"])
    for fr, lc in ((f_s1, (0.0, 0.0, 0.0)), (18, (0.0, -0.14, -0.02)), (f_s2, (0.0, 0.0, 0.0)), (f_s2 + 15, (0.0, -0.13, -0.02))): mps.inputs["Location"].default_value = lc; mps.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nts, "LINEAR"); _kf_val(wvs, [(1, 0.0), (f_s1, 0.0), (f_s1 + 1, 0.0), (f_s1 + 2, 0.36), (f_s1 + 4, 0.84), (12, 0.58), (18, 0.0), (f_s2 - 1, 0.0), (f_s2 + 2, 0.0), (f_s2 + 4, 0.45), (f_s2 + 6, 0.72), (f_s2 + 11, 0.44), (f_s2 + 15, 0.0), (tf, 0.0)], nts)
    wisp = _mr(nts, _wn(nts, mps.outputs["Vector"], 18.0, 0.018, 28.0, 5.5), 0.36, 0.80, 0.0, 1.0); u_ev = _math(nts, "MULTIPLY", _mr(nts, sps.outputs["X"], 0.0, 0.16, 0.0, 1.0), _mr(nts, sps.outputs["X"], 0.40, 1.0, 1.0, 0.0), cl=True)
    alf_s = _math(nts, "MULTIPLY", _math(nts, "MULTIPLY", _math(nts, "POWER", _math(nts, "MAXIMUM", _abs_ni(nts), 1e-4), 2.2, cl=True), _math(nts, "MULTIPLY", wisp, u_ev, cl=True), cl=True), _math(nts, "MULTIPLY", wvs.outputs[0], 0.22, cl=True), cl=True)
    bss.inputs["Roughness"].default_value = 0.94; nts.links.new(_mix(nts, "RGBA", wisp, (0.48, 0.52, 0.58, 1.0), (0.76, 0.78, 0.82, 1.0)), bss.inputs["Base Color"]); nts.links.new(alf_s, mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(bss.outputs["BSDF"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"])
    smokes, sm_wins = [], [(f_s1 + 2, 18), (f_s2 + 3, f_s2 + 15)]
    for nm, ln, r0, r1, dx, dz, ph in (("VFX_P20_MuzzleSmokeMain", 0.088, 0.0055, 0.019, 0.002, 0.0015, 0.6), ("VFX_P20_MuzzleSmokeWisp", 0.068, 0.0045, 0.014, -0.002, 0.0025, 2.8)):
        bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((dx * u + ru * lb * math.cos(a), 0.004 + ln * u, dz * (u ** 1.2) + ru * lb * math.sin(a))) for j in range(18) for a in (2.0 * math.pi * j / 18.0,) for lb in (1.0 + 0.16 * math.sin(3.0 * a + 4.2 * u + ph),)] for i in range(20) for u in (i / 19.0,) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], bm.loops.layers.uv.verify())
        so = _finish_fx(nm, bm, m_sm, col, muz); [_kf(so, fr, scale=Vector((sc, sc, sc))) for fs, fe in sm_wins for fr, sc in ((fs, 0.42), (fs + 5, 0.95), (fe - 4, 1.22), (fe, 1.36))]
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, sm_wins, total_frames=tf); smokes.append(so)
    mach_wins = [(10, 164), (167, 390), (f_s2 + 6, f_ent - 1)]; fd_keys = [(1, 0.0), (tf, 0.0)] + [p for wa, wb in mach_wins for p in ((max(1, wa - 1), 0.0), (wa + 3, 1.0), (wb - 3, 1.0), (wb, 0.0))]
    mc_mat, ntm = _new_mat("Mat_P20_MachCone"); om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]; _kf_val(fdm, fd_keys, ntm); L, R = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)); y_fr, y_bk = -0.5 * 1.38 * L - 0.0028, -0.5 * 1.38 * L - 0.099  # Strictly behind 1.38x bullet base: 0.0 veil!
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf_m = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 2.6, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.24, 0.78, 0.26, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.21, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.84, 0.95, 1.0, 1.0), 3.2; ntm.links.new(alf_m, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in (R * 1.15 + (y_fr - yv) * 0.325,)], bm.loops.layers.uv.verify()); bm.normal_update()
    [f.normal_flip() for f in bm.faces if f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z < 0.0]
    mach = _finish_fx("VFX_P20_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, mach_wins, total_frames=tf)
    wk_mat, ntw = _new_mat("Mat_P20_RiflingWake"); ow, tcw, spw, emw, trw, mxw, fdw = (ntw.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    ntw.links.new(tcw.outputs["UV"], spw.inputs["Vector"]); _kf_val(fdw, fd_keys, ntw); wn_w = _mr(ntw, _wn(ntw, tcw.outputs["Object"], 26.0, 0.012, 42.0, 4.5), 0.34, 0.80, 0.0, 1.0)
    w_ax = _math(ntw, "MULTIPLY", _mr(ntw, spw.outputs["X"], 0.0, 0.18, 0.0, 1.0), _mr(ntw, spw.outputs["X"], 0.22, 1.0, 1.0, 0.0), cl=True)
    w_alf = _math(ntw, "MULTIPLY", _math(ntw, "POWER", _math(ntw, "MAXIMUM", _abs_ni(ntw), 1e-4), 2.8, cl=True), _math(ntw, "MULTIPLY", _math(ntw, "MULTIPLY", w_ax, wn_w, cl=True), _math(ntw, "MULTIPLY", fdw.outputs[0], 0.055, cl=True), cl=True), cl=True)
    emw.inputs["Color"].default_value, emw.inputs["Strength"].default_value = (0.86, 0.93, 1.0, 1.0), 1.10; ntw.links.new(w_alf, mxw.inputs["Fac"]); ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1]); ntw.links.new(emw.outputs["Emission"], mxw.inputs[2]); _out_bp(ntw, ow, mxw.outputs["Shader"], True)
    bm_w = bmesh.new(); _loft_uv(bm_w, [[bm_w.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for j in range(32) for a in (2.0 * math.pi * j / 32.0,)] for iu in range(20) for u in (iu / 19.0,) for yv, rad in ((y_fr - 0.0025 - 0.104 * u, R * (1.05 + 1.45 * (u ** 0.85))),)], bm_w.loops.layers.uv.verify())
    wake = _finish_fx("VFX_P20_RiflingWake", bm_w, wk_mat, col, trk, blur=True, recalc=True); tcw.object = wake
    [_kf(wake, fr, rotation_euler=Euler((0.0, 2.0 * math.pi * 4.0 * ((fr - wa) / float(max(1, wb - wa))), 0.0), "XYZ")) for wa, wb in mach_wins for fr in (wa, (wa + wb) // 2, wb)]
    SA.set_fcurve_interp(wake, "LINEAR"); SA.keyframe_visibility(wake, mach_wins, total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_smoke": smokes, "mach_cone": mach, "rifling_wake": wake}

def _make_card_shard_mats(ref: Any) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Laminated Bicycle-style red-back / ivory-face / compressed-paper-core cardstock materials."""
    m_f, ntf = _new_mat("Mat_P20_CardShardFace"); of_, bsf, tcf, spf, bmpf = (ntf.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeBump"))
    ntf.links.new(tcf.outputs["UV"], spf.inputs["Vector"]); ink = _mr(ntf, _noise(ntf, tcf.outputs["UV"], 9.0, 3.0, 0.45).outputs["Fac"], 0.64, 0.72, 0.0, 1.0)
    ntf.links.new(_mix(ntf, "RGBA", ink, (0.93, 0.90, 0.84, 1.0), _mix(ntf, "RGBA", _mr(ntf, spf.outputs["X"], 0.45, 0.55, 0.0, 1.0), (0.62, 0.025, 0.028, 1.0), (0.04, 0.04, 0.05, 1.0))), bsf.inputs["Base Color"]); bsf.inputs["Roughness"].default_value = 0.36
    if "Coat Weight" in bsf.inputs: bsf.inputs["Coat Weight"].default_value, bsf.inputs["Coat Roughness"].default_value = 0.22, 0.16
    bmpf.inputs["Strength"].default_value, bmpf.inputs["Distance"].default_value = 0.05, 0.0001; ntf.links.new(_noise(ntf, tcf.outputs["UV"], 85.0, 4.0, 0.6).outputs["Fac"], bmpf.inputs["Height"]); ntf.links.new(bmpf.outputs["Normal"], bsf.inputs["Normal"]); ntf.links.new(bsf.outputs["BSDF"], of_.inputs["Surface"])
    m_b, ntb = _new_mat("Mat_P20_CardShardBack"); ob, bsb, tcb, spb, w1, w2 = (ntb.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexWave", "ShaderNodeTexWave"))
    ntb.links.new(tcb.outputs["UV"], spb.inputs["Vector"]); w1.wave_type, w1.bands_direction, w1.inputs["Scale"].default_value = "BANDS", "DIAGONAL", 11.0; w2.wave_type, w2.bands_direction, w2.inputs["Scale"].default_value = "BANDS", "X", 14.0
    ntb.links.new(tcb.outputs["UV"], w1.inputs["Vector"]); ntb.links.new(tcb.outputs["UV"], w2.inputs["Vector"]); lat = _mr(ntb, _math(ntb, "MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"], cl=True), 0.36, 0.64, 0.0, 1.0); bdr = _math(ntb, "MULTIPLY", _mr(ntb, spb.outputs["X"], 0.04, 0.14, 0.0, 1.0), _mr(ntb, spb.outputs["X"], 0.86, 0.96, 1.0, 0.0), cl=True)
    ntb.links.new(_mix(ntb, "RGBA", bdr, (0.91, 0.88, 0.82, 1.0), _mix(ntb, "RGBA", lat, (0.58, 0.018, 0.024, 1.0), (0.86, 0.78, 0.72, 1.0))), bsb.inputs["Base Color"]); bsb.inputs["Roughness"].default_value = 0.30
    if "Coat Weight" in bsb.inputs: bsb.inputs["Coat Weight"].default_value, bsb.inputs["Coat Roughness"].default_value = 0.28, 0.14
    ntb.links.new(bsb.outputs["BSDF"], ob.inputs["Surface"]); return m_f, m_b, _simple_mat(bpy.data.materials.new("Mat_P20_CardShardCore"), ref, (0.86, 0.83, 0.76, 1.0), 0.0, 0.76, 220.0, 0.08, 0.0)

def _make_card_shard_obj(nm: str, ln: float, wd: float, crl: float, ph: float, mats: tuple[Any, ...], col: Any, asym: float = 0.22) -> bpy.types.Object:
    """Thin asymmetric torn laminated playing-card scrap (0.34mm, ragged silhouette, white face / red back / core)."""
    bm, nx, ny, th = bmesh.new(), 4, 3, 0.00034; uv_l = bm.loops.layers.uv.verify()
    pts = [[((u - 0.5) * ln * t + 0.16 * asym * ln * math.sin(4.1 * v + ph) * (u - 0.5), (v - 0.5) * wd * t * (1.0 - 0.30 * asym * (1.0 if (i == nx and j == 0) else 0.0)), crl * ln * ((u - 0.5) ** 2 - 0.42 * ((v - 0.5) ** 2)) + 0.0012 * math.sin(math.pi * u + ph) * (v - 0.5)) for j in range(ny + 1) for v in (j / float(ny),) for t in (1.0 + asym * (1.0 if (i in (0, nx) or j in (0, ny)) else 0.0) * math.sin(6.3 * (i / float(nx)) + 4.5 * v + ph) - (0.28 * asym if (i == nx and j == ny) else 0.0),)] for i in range(nx + 1) for u in (i / float(nx),)]
    fg = [[bm.verts.new((px, py, pz + 0.5 * th)) for px, py, pz in row] for row in pts]; bg = [[bm.verts.new((px, py, pz - 0.5 * th)) for px, py, pz in row] for row in pts]
    for i in range(nx):
        for j in range(ny):
            u0, u1, v0, v1 = i / float(nx), (i + 1) / float(nx), j / float(ny), (j + 1) / float(ny)
            ff = bm.faces.new((fg[i][j], fg[i + 1][j], fg[i + 1][j + 1], fg[i][j + 1])); ff.smooth, ff.material_index = True, 0
            fb = bm.faces.new((bg[i][j], bg[i][j + 1], bg[i + 1][j + 1], bg[i + 1][j])); fb.smooth, fb.material_index = True, 1
            for f_ in (ff, fb):
                for lp, uv in zip(f_.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_l].uv = uv
    for quad in [(fg[i][0], fg[i + 1][0], bg[i + 1][0], bg[i][0]) for i in range(nx)] + [(fg[nx][j], fg[nx][j + 1], bg[nx][j + 1], bg[nx][j]) for j in range(ny)] + [(fg[i + 1][ny], fg[i][ny], bg[i][ny], bg[i + 1][ny]) for i in range(nx)] + [(fg[0][j + 1], fg[0][j], bg[0][j], bg[0][j + 1]) for j in range(ny)]: fr_ = bm.faces.new(quad); fr_.smooth, fr_.material_index = False, 2
    return _finish_fx(nm, bm, mats, col, None, blur=True, recalc=True, shadow=True)

def relock_rewind_rings_after_v3(C: Any, rw_root: Any = None) -> bpy.types.Material:
    """Re-lock razor-thin translucent cyan Fresnel rewind halos after V3LOOK (Facing^2.8*0.24, a<=0.17, em=1.9)."""
    f_rw0, f_rw1, tf = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.TOTAL_FRAMES)
    rw_root = rw_root or bpy.data.objects.get("VFX_P20_RewindRoot"); m_rw = bpy.data.materials.get("Mat_P20_RewindCyanRing") or bpy.data.materials.new("Mat_P20_RewindCyanRing"); m_rw.use_nodes = True; nt = m_rw.node_tree; nt.nodes.clear()
    out, tc, lw, em, tr, mx, fd, cl = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue", "ShaderNodeClamp"))
    tc.object, lw.name, lw.inputs["Blend"].default_value, cl.inputs["Max"].default_value = rw_root, "V3_RewindFresnel", 0.46, 0.17; _kf_val(fd, [(1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 1.0), (f_rw1 - 4, 1.0), (f_rw1 + 1, 0.0), (tf, 0.0)], nt)
    fres = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.8, cl=True), 0.24, cl=True), _mr(nt, _noise(nt, tc.outputs["Object"], 18.0, 4.0, 0.55).outputs["Fac"], 0.24, 0.78, 0.58, 0.76), cl=True)
    em.inputs["Color"].default_value = (0.14, 0.88, 1.0, 1.0); nt.links.new(_math(nt, "MULTIPLY", 1.9, fd.outputs[0]), em.inputs["Strength"]); nt.links.new(_math(nt, "MULTIPLY", fres, fd.outputs[0], cl=True), cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"], True); return m_rw

def _build_rewind_and_card_confetti(col: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """5 razor-thin cyan Fresnel rewind halos (tr=1.0mm, Facing^2.8*0.24, a<=0.17, em=1.9) + cyan wake + card confetti."""
    f_rw0, f_rw1, f_d1, f_b1b, f_b1c = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.EV["deck1_hit"]), int(C.BEATS["1B_POCKET_DECK_SHRED"][1]), int(C.BEATS["1C_FIVE_DECKS_SHRED"][1])
    z_ln, z_tbl = float(C.Z_LINE), float(getattr(C, "Z_TABLE", 0.780)); z_rail_min = max(z_tbl + 0.06, z_ln - float(getattr(C, "CARD_HALF_Z", 0.04445)) + 0.012)
    rw_root, rings_out = _empty("VFX_P20_RewindRoot", (0.0, 0.0, z_ln), col), []
    fd_rw_keys, m_rw = [(1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 1.0), (f_rw1 - 4, 1.0), (f_rw1 + 1, 0.0), (tf, 0.0)], relock_rewind_rings_after_v3(C)
    if (tc0 := m_rw.node_tree.nodes.get("Texture Coordinate")) is not None: tc0.object = rw_root
    for i, (fa, fb) in enumerate(((f_rw0, f_rw0 + 28), (f_rw0 + 10, f_rw0 + 38), (f_rw0 + 20, f_rw0 + 48), (f_rw0 + 30, f_rw0 + 58), (f_rw1 - 28, f_rw1))):
        bm, nu, nv, rm, tr_m = bmesh.new(), 64, 16, 0.052, 0.0010
        grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (2.0 * math.pi * j / float(nv),)] for s in range(nu) for a in (2.0 * math.pi * s / float(nu),)]
        for s in range(nu):
            for j in range(nv): bm.faces.new((grid[s][j], grid[(s + 1) % nu][j], grid[(s + 1) % nu][(j + 1) % nv], grid[s][(j + 1) % nv])).smooth = True
        ro = _finish_fx(f"VFX_P20_RewindRing_{i:02d}", bm, m_rw, col, rw_root, blur=False, recalc=True)
        for fr in sorted(set(range(fa, fb + 1, 2)) | {fb}):
            u, by = (fr - fa) / float(max(1, fb - fa)), float(C.bullet_pos_at(float(fr))[1]); r_sc = (0.48 + 0.98 * u) * (1.0 - 0.34 * SA.smoothstep(0.80, 1.0, u))
            _kf(ro, fr, location=Vector((0.0, (by + 0.085) - 0.225 * u, 0.0)), scale=Vector((r_sc, 1.0, r_sc)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(fa, fb)], total_frames=tf); rings_out.append(ro)
    m_wk, ntw = _new_mat("Mat_P20_RewindCyanWake"); ow, tcw, spw, mpw, emw, trw, mxw, fdw = (ntw.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    mpw.inputs["Scale"].default_value = (16.0, 3.5, 16.0); ntw.links.new(tcw.outputs["UV"], spw.inputs["Vector"]); ntw.links.new(tcw.outputs["Object"], mpw.inputs["Vector"]); _kf_val(fdw, fd_rw_keys, ntw)
    ax_w = _math(ntw, "MULTIPLY", _mr(ntw, spw.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(ntw, spw.outputs["X"], 0.18, 1.0, 1.0, 0.0), cl=True)
    ns_w = _mr(ntw, _noise(ntw, mpw.outputs["Vector"], 6.0, 4.5, 0.58).outputs["Fac"], 0.26, 0.80, 0.35, 1.0)
    alf_w = _math(ntw, "MULTIPLY", _math(ntw, "POWER", _math(ntw, "MAXIMUM", _abs_ni(ntw), 1e-4), 1.8, cl=True), _math(ntw, "MULTIPLY", _math(ntw, "MULTIPLY", ax_w, ns_w, cl=True), _math(ntw, "MULTIPLY", fdw.outputs[0], 0.22, cl=True), cl=True), cl=True)
    emw.inputs["Color"].default_value = (1.0, 0.80, 0.34, 1.0); ntw.links.new(_math(ntw, "MULTIPLY", 4.6, fdw.outputs[0]), emw.inputs["Strength"])
    ntw.links.new(alf_w, mxw.inputs["Fac"]); ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1]); ntw.links.new(emw.outputs["Emission"], mxw.inputs[2]); _out_bp(ntw, ow, mxw.outputs["Shader"], True)
    bm_rwk = bmesh.new(); _loft_uv(bm_rwk, [[bm_rwk.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for j in range(32) for a in (2.0 * math.pi * j / 32.0,)] for iu in range(20) for u in (iu / 19.0,) for yv, rad in ((0.012 + 0.54 * u, 0.0085 + 0.032 * (u ** 0.72)),)], bm_rwk.loops.layers.uv.verify())
    rw_wake = _finish_fx("VFX_P20_RewindWake", bm_rwk, m_wk, col, trk, blur=False, recalc=True); tcw.object = rw_wake; SA.keyframe_visibility(rw_wake, [(f_rw0, f_rw1)], total_frames=tf)
    ld_rw = bpy.data.lights.new("Light_P20_RewindCyanRim_Data", type="POINT"); ld_rw.color, ld_rw.shadow_soft_size, ld_rw.energy = (1.0, 0.80, 0.38), 0.05, 0.0
    rl = bpy.data.objects.new("Light_P20_RewindCyanRim", ld_rw); rl.parent, rl.location, rl.visible_glossy = trk, Vector((0.06, 0.035, 0.045)), True; col.objects.link(rl)
    [_kf(ld_rw, fr, energy=en) for fr, en in ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 6.5), (f_rw1 - 4, 6.5), (f_rw1 + 1, 0.0), (tf, 0.0))]; SA.set_fcurve_interp(ld_rw, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rl, [(f_rw0, f_rw1)], total_frames=tf)
    cf_root = _empty("VFX_P20_CardConfettiRoot", (0.0, float(C.FIVE_DECK_YS[2]), z_ln), col); card_mats, shards = _make_card_shard_mats(cf_root), []
    def _eval_shard(t: float, y0: float, ca: float, sa: float, rv: float, yv: float, zb: float, ph: float, z_floor: float, grav: float, f_freq: float, s_x: float) -> tuple[Vector, Euler]:
        d = (1.0 - math.exp(-5.0 * t)) / 5.0; flt = 0.015 * math.sin(f_freq * t + ph) * min(1.0, t * 3.5); r_off = 0.010 + rv * d
        return Vector((r_off * ca + flt * s_x, y0 + 0.005 + yv * d + 0.006 * math.cos(f_freq * 0.7 * t + ph), max(z_floor, z_ln + r_off * sa + zb * d - grav * t * t + 0.6 * flt))), Euler((ph + (7.5 + 3.0 * s_x) * t + 0.7 * math.sin(f_freq * t), -ph * 0.8 + 5.8 * t, ph * 0.6 + 8.4 * t), "XYZ")
    for k, (adeg, ln, wd, rv, yv, zb, crl, ph) in enumerate(_SHARD_SPECS):
        ang = math.radians(adeg); ca, sa = abs(math.cos(ang)) * 0.85 + 0.15, abs(math.sin(ang)) * 0.85; sh = _make_card_shard_obj(f"VFX_P20_PocketShard_{k:02d}", ln, wd, crl, ph, card_mats, col, 0.24)
        for fr in sorted(set(range(f_d1, f_b1b + 1, 2)) | {f_b1b}): sc = SA.smoothstep(float(f_d1), float(f_d1 + 4), float(fr)); pos, rot = _eval_shard(max(0.0, (fr - f_d1) / float(fps)), float(C.Y_POCKET_DECK) - 0.025, ca, sa, rv * 0.82, -abs(yv) * 1.15, zb + 0.12, ph, z_tbl + 0.14, 1.35, 14.0, 0.6 if k % 2 == 0 else -0.6); pos.x -= 0.055; _kf(sh, fr, location=pos, rotation_euler=rot, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(f_d1, f_b1b)], total_frames=tf); shards.append(sh)
    for d_idx, (y_dk, n_sh) in enumerate(zip(C.FIVE_DECK_YS, (4, 6, 5, 7, 5))):
        rng = random.Random(20260 + d_idx * 131); f_hit, f_back = int(C.EV[f"five_deck_{d_idx + 1}"]), int(f_rw0 + 12 + (4 - d_idx) * 4); t_max = max(0.04, (f_b1c - f_hit) / float(fps))
        for j in range(n_sh):
            ang = math.radians(rng.uniform(22.0, 158.0)); ca, sa = math.cos(ang), math.sin(ang)
            ln, wd, rv, yv, zb = rng.uniform(0.011, 0.026), rng.uniform(0.008, 0.017), rng.uniform(0.32, 0.78), rng.uniform(0.18, 0.52), rng.uniform(0.18, 0.42)
            crl, ph, ffq, sx_s, zfl, y_off = rng.uniform(0.18, 0.44), rng.uniform(0.0, 6.28), rng.uniform(9.5, 17.5), rng.choice((-1.0, 1.0)), z_rail_min + rng.uniform(0.004, 0.048), rng.uniform(-0.004, 0.004)
            sh = _make_card_shard_obj(f"VFX_P20_Deck{d_idx + 1}Shard_{j:02d}", ln, wd, crl, ph, card_mats, col, rng.uniform(0.18, 0.34))
            for fr in sorted(set(range(f_hit, f_b1c + 1, 3)) | set(range(f_rw0, f_back + 1, 2)) | {f_b1c, f_rw0, f_back}):
                t = ((fr - f_hit) / float(fps)) if fr <= f_b1c else (t_max if fr <= f_rw0 else t_max * (1.0 - SA.smoothstep(float(f_rw0), float(f_back), float(fr))))
                sc = SA.smoothstep(float(f_hit), float(f_hit + 4), float(fr)) * (1.0 - SA.smoothstep(float(f_back - 5), float(f_back), float(fr)))
                pos, rot = _eval_shard(max(0.0, t), float(y_dk) + y_off, ca, sa, rv, yv, zb, ph, zfl, 0.24, ffq, sx_s); _kf(sh, fr, location=pos, rotation_euler=rot, scale=Vector((sc, sc, sc)))
            SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(f_hit, f_back)], total_frames=tf); shards.append(sh)
    return {"rewind_root": rw_root, "rewind_rings": rings_out, "rewind_wake": rw_wake, "rewind_light": rl, "confetti_root": cf_root, "card_shards": shards}

def build_gun_and_vfx(col: Any = None, scene: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO Glock 9mm, grounded rest, pancaking 9mm FMJ, muzzle/Mach/rewind & red/white card confetti."""
    _ = env_root
    if col is not None and hasattr(col, "render") and hasattr(col, "collection"): scene, col = col, scene
    scene = scene or bpy.context.scene
    if C is None: import p20_contract as C  # noqa: PLC0415
    fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z)); glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P20_Bullet", bpy.data.meshes.new("Mesh_Hero_P20_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P20_Bullet"
    [bpy.data.actions.remove(a, do_unlink=True) for a in list(bpy.data.actions) if "V27_" in a.name or "V37_" in a.name]; gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None: sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE), float(getattr(C, "Z_TABLE", 0.780))); gun_meshes.append(rest_obj)
    spec_strip = SBC.add_v38_gun_spec_strip(fx_col, gun_meshes, glock_pos, float(C.Z_LINE), [(1, 74), (393, 468), (735, 784)], tf, prefix="P20")
    crown_fn, casings = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, fx_col, C, fps, tf)
    trk = _empty("VFX_P20_BulletTrackRoot", C.bullet_pos_at(1.0), fx_col)
    sk_pan, rim_lights = _upgrade_bullet_v38_y(bullet, trk, fx_col, C, tf); _animate_bullet_v38(bullet, trk, sk_pan, C, tf)
    mm, rw_cf = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, tf), _build_rewind_and_card_confetti(fx_col, trk, C, fps, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "gun_spec_strip": spec_strip, "bullet": bullet, "pancake_key": sk_pan, "mushroom_key": sk_pan, "brass": casing, "brass_casings": casings, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw_cf}
