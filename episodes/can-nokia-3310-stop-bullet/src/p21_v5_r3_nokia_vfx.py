"""p21_v5_r3_nokia_vfx.py — S3-21 QA-R3 Nokia LCDs OFF->f1268 Snake, Side-Oval Fix, AgX Flashes, Bore Sparks & Rewind Lift (<=330L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_v5_nokia_optics as P21OPT, studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402

_FIND_BSDF = lambda m: next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m and m.use_nodes and m.node_tree) else None
_OFF_LCD_RGBA = (0.026, 0.033, 0.022, 1.0)


def _new_light(col: Any, nm: str, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, kelvin: float, sz: float = 0.20, sy: float = 0.20, spread: float = 78.0, glossy: bool = False, diff: float = 1.0, spec: float = 0.0) -> bpy.types.Object:
    if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(nm, type=ltype); ld.energy = float(energy)
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, float(kelvin)
    if ltype == "AREA":
        ld.shape, ld.size, ld.size_y = ("SQUARE" if abs(sz - sy) < 1e-4 else "RECTANGLE"), float(sz), float(sy)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(sz), math.radians(spread), 0.55
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec)
    lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = False, bool(glossy), bool(diff > 1e-4)
    if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
    if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False  # S6 gate: only WindowMullionGobo scatters!
    col.objects.link(lo); return lo


def _link_light_only(lo: bpy.types.Object, col_nm: str, objs: list[Any]) -> None:
    ll = bpy.data.collections.get(col_nm) or bpy.data.collections.new(col_nm)
    for o in list(ll.objects): ll.objects.unlink(o)
    for o in objs:
        if o is not None and o.name not in ll.objects: ll.objects.link(o)
    if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll


def _fix_all_nokia_lcds_and_power_btn(col: Any, nokia: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, int]:
    """Force ALL Nokia LCDs 100% OFF f1..1267; animate Phone #4 dim wake f1268 -> NOKIA boot f1290 -> Snake-II f1305..1440."""
    tf, f_st0, st = int(C.TOTAL_FRAMES), int(C.BEATS["3B_FOUR_NOKIA_STACK"][0]), {"off_lcds": 0, "hero_lcd": 0, "pwr_btns": 0}
    # 1. Force Single & StackIdle (Phones #1..#3) LCDs to blank passive dark olive-grey OFF glass (Emission=0.0, unlinked!)
    for m in bpy.data.materials:
        ml = m.name.lower()
        if not (m.use_nodes and m.node_tree) or not ("nokia_lcd_single" in ml or "nokia_lcd_stackidle" in ml): continue
        nt, bs = m.node_tree, _FIND_BSDF(m)
        if bs is None: continue
        if nt.animation_data: nt.animation_data_clear()
        V5HS._unlink(nt, bs, ("Base Color", "Emission Color", "Emission Strength", "Metallic", "Roughness"))
        bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = _OFF_LCD_RGBA, 0.0, 0.34
        for k, v in (("Specular IOR Level", 0.32), ("Coat Weight", 0.16), ("Coat Roughness", 0.08), ("Diffuse Roughness", 0.45), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        st["off_lcds"] += 1
    # 2. Rebuild Phone #4 HeroBoot LCD with animated 84x48 STN atlas (100% dark olive-grey OFF f1..1267 -> ON f1268..1440)
    atlas = P21OPT._make_snake84x48_atlas()
    if (old_xc := bpy.data.materials.get("Mat_P21_Nokia_LCD_HeroBoot_P21XRayCut")) is not None:
        bpy.data.materials.remove(old_xc, do_unlink=True)
    m_hero = bpy.data.materials.get("Mat_P21_Nokia_LCD_HeroBoot") or bpy.data.materials.new("Mat_P21_Nokia_LCD_HeroBoot")
    P21OPT._build_transflective_stn_mat(m_hero, atlas)
    nt, bs = m_hero.node_tree, _FIND_BSDF(m_hero)
    if bs is not None:
        v_on = nt.nodes.get("V5_LCD_On")
        if v_on is not None and bs.inputs["Base Color"].is_linked:
            src_bc = bs.inputs["Base Color"].links[0].from_socket; nt.links.remove(bs.inputs["Base Color"].links[0])
            mx_off = nt.nodes.new("ShaderNodeMix"); mx_off.data_type, mx_off.clamp_factor = "RGBA", True
            mx_off.inputs[6].default_value = _OFF_LCD_RGBA
            nt.links.new(v_on.outputs[0], mx_off.inputs[0]); nt.links.new(src_bc, mx_off.inputs[7]); nt.links.new(mx_off.outputs[2], bs.inputs["Base Color"])
        V5HS._unlink(nt, bs, ("Metallic",))
        bs.inputs["Metallic"].default_value = 0.0
        if "Anisotropic" in bs.inputs: bs.inputs["Anisotropic"].default_value = 0.0
        if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.42
    p4_lcd = nokia["phone4"].get("lcd")
    if p4_lcd is not None and p4_lcd.data:
        p4_lcd.data.materials.clear(); p4_lcd.data.materials.append(m_hero)
        if callable(xray.get("apply_nokia_cutout")): xray["apply_nokia_cutout"]([p4_lcd])
        st["hero_lcd"] = 1
    for m_anim in {m_hero, *(p4_lcd.data.materials if (p4_lcd and p4_lcd.data) else ())}:
        if not (m_anim and m_anim.use_nodes and m_anim.node_tree): continue
        nta = m_anim.node_tree
        if (vo := nta.nodes.get("V5_LCD_On")) is not None:
            for fr, on in ((1, 0.0), (1267, 0.0), (1268, 1.0), (tf, 1.0)):
                vo.outputs[0].default_value = float(on); vo.outputs[0].keyframe_insert("default_value", frame=int(fr))
        if (vp := nta.nodes.get("V5_LCD_Power")) is not None:
            for fr, pw in ((1, 0.0), (1267, 0.0), (1268, 0.20), (1274, 0.45), (1305, 0.45), (1339, 0.45), (tf, 0.45)):
                vp.outputs[0].default_value = float(pw); vp.outputs[0].keyframe_insert("default_value", frame=int(fr))
        if (vt := nta.nodes.get("V5_SnakeTileIdx")) is not None:
            for fr, ti in ((1, 0.0), (1267, 0.0), (1268, 0.0), (1305, 1.0), (1320, 2.0), (1335, 3.0), (1350, 4.0), (1365, 5.0), (1380, 6.0), (1395, 7.0), (1410, 8.0), (1425, 9.0), (tf, 9.0)):
                vt.outputs[0].default_value = float(ti); vt.outputs[0].keyframe_insert("default_value", frame=int(fr))
        SA.set_fcurve_interp(nta, "CONSTANT", data_paths=('nodes["V5_LCD_On"].outputs[0].default_value', 'nodes["V5_LCD_Power"].outputs[0].default_value', 'nodes["V5_SnakeTileIdx"].outputs[0].default_value'))
    # 3. Add physical matte dark-rubber top-edge Nokia 3310 power button cap at local (0.0, -0.0010, +0.0568)
    m_btn = bpy.data.materials.get("Mat_P21_R3_PowerBtnRubber") or bpy.data.materials.new("Mat_P21_R3_PowerBtnRubber")
    m_btn.use_nodes = True; ntb = m_btn.node_tree; ntb.nodes.clear()
    ob_out, ob_bs = ntb.nodes.new("ShaderNodeOutputMaterial"), ntb.nodes.new("ShaderNodeBsdfPrincipled")
    ob_bs.inputs["Base Color"].default_value, ob_bs.inputs["Metallic"].default_value, ob_bs.inputs["Roughness"].default_value = (0.018, 0.020, 0.026, 1.0), 0.0, 0.72
    for k, v in (("Specular IOR Level", 0.18), ("Diffuse Roughness", 0.68), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
        if k in ob_bs.inputs: ob_bs.inputs[k].default_value = v
    ntb.links.new(ob_bs.outputs["BSDF"], ob_out.inputs["Surface"])
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.0092, 0.0044, 0.0022, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00055, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = True
    me_b = bpy.data.meshes.new("Mesh_P21_R3_TopPowerBtn"); me_b.materials.append(m_btn); bm.normal_update(); bm.to_mesh(me_b); bm.free()
    units = [(nokia["single_nokia"], "P21_Single_Nokia_TopPowerBtn", [(1, 542)])] + [(ph, f"P21_Stack_Nokia_{i}_TopPowerBtn", [(f_st0, tf)]) for i, ph in enumerate(nokia["stack_nokias"], start=1)]
    for u, nm, wins in units:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        bo = bpy.data.objects.new(nm, me_b); bo.parent, bo.location = u["root"], Vector((0.0, -0.0010, 0.0568))
        col.objects.link(bo); SA.keyframe_visibility(bo, wins, total_frames=tf); st["pwr_btns"] += 1
    return st


def _kill_white_nokia_side_ovals() -> int:
    """Replace glaring unshaded white side-rail oval latches on ALL Nokias with matte dark slate rubber (keeps front NOKIA logo!)."""
    fixed = 0
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree) or "nokia3310_bk" not in m.name.lower(): continue
        nt, bs = m.node_tree, _FIND_BSDF(m)
        if bs is None or nt.nodes.get("R3_SideOvalMask") is not None: continue
        bc = bs.inputs["Base Color"]
        if not bc.is_linked: continue
        src_bc = bc.links[0].from_socket; nt.links.remove(bc.links[0]); n = nt.nodes.new
        tc, sep, abx, mr_x, mr_y, mul_xy = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeMath"), n("ShaderNodeMapRange"), n("ShaderNodeMapRange"), n("ShaderNodeMath")
        tc.name = "R3_SideOvalMask"; abx.operation, mul_xy.operation, mul_xy.use_clamp = "ABSOLUTE", "MULTIPLY", True
        for mr, a, b in ((mr_x, 0.0168, 0.0185), (mr_y, -0.0056, -0.0038)):
            mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b, 0.0, 1.0
        hsv, mr_s, mr_v, m_sv, m_fin = n("ShaderNodeSeparateColor"), n("ShaderNodeMapRange"), n("ShaderNodeMapRange"), n("ShaderNodeMath"), n("ShaderNodeMath")
        hsv.mode = "HSV"; m_sv.operation = m_fin.operation = "MULTIPLY"; m_sv.use_clamp = m_fin.use_clamp = True
        for mr, a, b, c, d in ((mr_s, 0.06, 0.16, 1.0, 0.0), (mr_v, 0.22, 0.36, 0.0, 1.0)):
            mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b, c, d
        mx_c, mx_r, mx_ct = n("ShaderNodeMix"), n("ShaderNodeMix"), n("ShaderNodeMix")
        mx_c.data_type, mx_c.clamp_factor, mx_c.inputs[7].default_value = "RGBA", True, (0.068, 0.074, 0.084, 1.0)
        mx_r.data_type, mx_r.clamp_factor, mx_r.inputs[2].default_value, mx_r.inputs[3].default_value = "FLOAT", True, 0.34, 0.64
        mx_ct.data_type, mx_ct.clamp_factor, mx_ct.inputs[2].default_value, mx_ct.inputs[3].default_value = "FLOAT", True, 0.18, 0.0
        for a, b in (
            (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], abx.inputs[0]), (abx.outputs["Value"], mr_x.inputs["Value"]),
            (sep.outputs["Y"], mr_y.inputs["Value"]), (mr_x.outputs["Result"], mul_xy.inputs[0]), (mr_y.outputs["Result"], mul_xy.inputs[1]),
            (src_bc, hsv.inputs["Color"]), (hsv.outputs[1], mr_s.inputs["Value"]), (hsv.outputs[2], mr_v.inputs["Value"]),
            (mr_s.outputs["Result"], m_sv.inputs[0]), (mr_v.outputs["Result"], m_sv.inputs[1]),
            (mul_xy.outputs["Value"], m_fin.inputs[0]), (m_sv.outputs["Value"], m_fin.inputs[1]),
            (m_fin.outputs["Value"], mx_c.inputs[0]), (src_bc, mx_c.inputs[6]), (mx_c.outputs[2], bc),
            (m_fin.outputs["Value"], mx_r.inputs[0]), (mx_r.outputs[0], bs.inputs["Roughness"]),
            (m_fin.outputs["Value"], mx_ct.inputs[0]), (mx_ct.outputs[0], bs.inputs["Coat Weight"]),
        ): nt.links.new(a, b)
        fixed += 1
    return fixed


def _make_hot_amber_plasma(name: str, ref_obj: Any, e_lo: float, e_hi: float, alpha_max: float, pw_val: float = 2.2) -> bpy.types.Material:
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, ns, geo, dot, ab, pw, mr_n, mul1, mul2, cr, mr_e, em, tr, mx, lp, m_sh = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry",
                       "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath",
                       "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeMapRange", "ShaderNodeEmission",
                       "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader")
    )
    if ref_obj is not None: tc.object = ref_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 72.0, 5.5, 0.64
    dot.operation, ab.operation, pw.operation, pw.use_clamp, pw.inputs[1].default_value = "DOT_PRODUCT", "ABSOLUTE", "POWER", True, float(pw_val)
    mr_n.clamp, mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = True, 0.30, 0.76
    mul1.operation = mul2.operation = "MULTIPLY"; mul1.use_clamp = mul2.use_clamp = True; mul2.inputs[1].default_value = float(alpha_max)
    els = cr.color_ramp.elements; els[0].position, els[0].color = 0.30, (1.0, 0.08, 0.001, 1.0)
    els.new(0.54).color = (1.0, 0.32, 0.004, 1.0); els[-1].position, els[-1].color = 0.78, (1.0, 0.66, 0.022, 1.0)
    mr_e.clamp, mr_e.inputs["From Min"].default_value, mr_e.inputs["From Max"].default_value = True, 0.30, 0.78
    mr_e.inputs["To Min"].default_value, mr_e.inputs["To Max"].default_value = float(e_lo), float(e_hi)
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]),
        (dot.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], pw.inputs[0]), (ns.outputs["Fac"], mr_n.inputs["Value"]),
        (pw.outputs["Value"], mul1.inputs[0]), (mr_n.outputs["Result"], mul1.inputs[1]), (mul1.outputs["Value"], mul2.inputs[0]),
        (ns.outputs["Fac"], cr.inputs["Fac"]), (ns.outputs["Fac"], mr_e.inputs["Value"]), (cr.outputs["Color"], em.inputs["Color"]),
        (mr_e.outputs["Result"], em.inputs["Strength"]), (mul2.outputs["Value"], mx.inputs[0]), (tr.outputs["BSDF"], mx.inputs[1]),
        (em.outputs["Emission"], mx.inputs[2]), (lp.outputs["Is Shadow Ray"], m_sh.inputs[0]), (mx.outputs["Shader"], m_sh.inputs[1]),
        (tr.outputs["BSDF"], m_sh.inputs[2]), (m_sh.outputs["Shader"], out.inputs["Surface"]),
    ): nt.links.new(a, b)
    return m


def _upgrade_flashes_shards_and_xray_breach(col: Any, nokia: dict[str, Any], gun: dict[str, Any], C: Any) -> dict[str, int]:
    """Fix f0004/0648 opaque smoke over muzzle flash, f0216 wax blob, f0242 confetti, f0842 blue triangles & PCB-slicing sparks."""
    tf, z_ln, st = int(C.TOTAL_FRAMES), float(C.Z_LINE), {"smoke_delayed": 0, "shards_dark": 0, "sparks_clamped": 0, "triangles_killed": 0}
    # 1. Delay V4 & VFX muzzle smoke past f0004 & f0648 + cut volume density so AgX amber plasma shines crisp!
    for snm, wins in (("V4_P21_MuzzleSmoke1", [(7, 38)]), ("V4_P21_MuzzleSmoke2", [(651, 682)]),
                      ("VFX_P21_MuzzleSmokeMain", [(7, 20), (651, 664)]), ("VFX_P21_MuzzleSmokeWisp", [(7, 20), (651, 664)])):
        if (so := bpy.data.objects.get(snm)) is not None:
            SA.keyframe_visibility(so, wins, total_frames=tf); st["smoke_delayed"] += 1
            for m in (so.data.materials if (so.data and hasattr(so.data, "materials")) else ()):
                if m and m.use_nodes and m.node_tree:
                    for nd in m.node_tree.nodes:
                        if nd.type == "VOLUME_PRINCIPLED" and "Density" in nd.inputs:
                            nd.inputs["Density"].default_value = min(0.55, float(nd.inputs["Density"].default_value))
    for m_nm, lo, hi, al in (("Mat_P21_MuzzleCore", 10.0, 14.0, 0.88), ("Mat_P21_MuzzleJet", 8.2, 12.2, 0.78), ("Mat_P21_MuzzleOuter", 5.8, 9.2, 0.56)):
        if bpy.data.materials.get(m_nm) is not None: _make_hot_amber_plasma(m_nm, gun.get("muzzle_root"), lo, hi, al, pw_val=2.1)
    if (msp := bpy.data.materials.get("Mat_P21_MuzzleSparks")) is not None and msp.use_nodes and msp.node_tree:
        for nd in msp.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (1.0, 0.52, 0.018, 1.0), 11.5
    # 2. Replace f0216 tan wax blob with tight 3.8mm fiery core + 14 directional fiery contact sparks
    if (hf := bpy.data.objects.get("VFX_P21_Q2_HitFlash216")) is not None:
        _make_hot_amber_plasma("Mat_P21_Q2_HitFlash216", nokia["single_nokia"]["root"], 9.5, 13.5, 0.74, pw_val=2.6)
        hf.animation_data_clear()
        for fr, sc in ((215, 0.12), (216, 0.36), (218, 0.28), (221, 0.08)): hf.scale = (sc, sc * 0.75, sc); hf.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(hf, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(hf, [(216, 221)], total_frames=tf)
    if (old_sp := bpy.data.objects.get("VFX_P21_R3_HitSparks216")) is not None: bpy.data.objects.remove(old_sp, do_unlink=True)
    m_sp216 = bpy.data.materials.get("Mat_P21_R3_HitSparks216") or bpy.data.materials.new("Mat_P21_R3_HitSparks216")
    m_sp216.use_nodes = True; nts = m_sp216.node_tree; nts.nodes.clear()
    so_o, so_e, so_t, so_lp, so_mx = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    so_e.inputs["Color"].default_value, so_e.inputs["Strength"].default_value = (1.0, 0.44, 0.012, 1.0), 12.0
    for a, b in ((so_lp.outputs["Is Shadow Ray"], so_mx.inputs[0]), (so_e.outputs["Emission"], so_mx.inputs[1]), (so_t.outputs["BSDF"], so_mx.inputs[2]), (so_mx.outputs["Shader"], so_o.inputs["Surface"])): nts.links.new(a, b)
    bm_sp = bmesh.new()
    for k in range(14):
        ang = math.tau * k / 14.0 + 0.28 * math.sin(k * 2.1); rad_o = 0.005 + 0.014 * (0.4 + 0.6 * ((k * 7) % 10) / 10.0)
        d_vec = Vector((math.cos(ang) * rad_o, -0.008 - 0.012 * ((k % 3) * 0.4), math.sin(ang) * rad_o))
        p0, p1 = Vector((math.cos(ang) * 0.0025, -0.0122, math.sin(ang) * 0.0025)), Vector((0.0, -0.0122, 0.0)) + d_vec
        dv = p1 - p0; bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=6, radius1=0.00045, radius2=0.00010, depth=dv.length, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
    me_sp = bpy.data.meshes.new("Mesh_P21_R3_HitSparks216"); me_sp.materials.append(m_sp216); bm_sp.normal_update(); bm_sp.to_mesh(me_sp); bm_sp.free()
    sp216 = bpy.data.objects.new("VFX_P21_R3_HitSparks216", me_sp); sp216.parent = nokia["single_nokia"]["root"]
    sp216.visible_shadow = sp216.visible_diffuse = sp216.visible_glossy = False; col.objects.link(sp216)
    for fr, sc in ((215, 0.15), (216, 1.0), (219, 1.45), (223, 0.10)): sp216.scale = (sc, sc, sc); sp216.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sp216, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp216, [(216, 223)], total_frames=tf)
    # 3. Darken f0242..0420 debris/confetti materials to realistic dark fiberglass PCB & charcoal-navy polycarbonate
    for m_nm, rgba in (("Mat_P21_DebrisNavy", (0.012, 0.018, 0.038, 1.0)), ("Mat_P21_Nokia_Polycarb", (0.014, 0.020, 0.042, 1.0)),
                       ("Mat_P21_Nokia_PCB", (0.006, 0.036, 0.014, 1.0)), ("Mat_P21_V4_CrackedLCDChip", (0.024, 0.034, 0.022, 1.0)),
                       ("Mat_P21_Nokia_StressPolycarb", (0.024, 0.032, 0.052, 1.0))):
        for m in bpy.data.materials:
            if m.name.startswith(m_nm) and m.use_nodes and m.node_tree and (bs := _FIND_BSDF(m)) is not None:
                if not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = rgba; st["shards_dark"] += 1
    if (md_pcb := bpy.data.materials.get("Mat_P21_DebrisPCB")) is not None and md_pcb.use_nodes and md_pcb.node_tree:
        for nd in md_pcb.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked:
                nd.inputs[6].default_value = (0.005, 0.032, 0.012, 1.0); nd.inputs[7].default_value = (0.010, 0.050, 0.018, 1.0); st["shards_dark"] += 1
    # 4. Kill 3 protruding pale-blue triangular wedges during X-ray (f710..988): clear old keys on P1/P2_Damage!
    for dnm in ("P21_Stack_P1_Damage", "P21_Stack_P2_Damage"):
        if (do := bpy.data.objects.get(dnm)) is not None:
            do.animation_data_clear(); do.hide_render = do.hide_viewport = True; st["triangles_killed"] += 1
    # 5. Shrink f0842/f930 X-ray impact blob to crisp 2.6mm molten ember + clamp ALL X-ray sparks strictly inside breach bore!
    if (xp := bpy.data.objects.get("VFX_P21_Q2_XRayImpactPlasma")) is not None:
        _make_hot_amber_plasma("Mat_P21_Q2_XRayImpactPlasma", gun.get("bullet_tracker"), 9.0, 12.5, 0.62, pw_val=2.8)
        xp.animation_data_clear(); xp.location = Vector((0.0082, -0.0012, 0.0))
        for fr, sc in ((834, 0.12), (842, 0.52), (864, 0.12), (924, 0.12), (930, 0.48), (964, 0.12)): xp.scale = (sc, sc, sc); xp.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(xp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(xp, [(835, 864), (925, 964)], total_frames=tf)
    for o in bpy.data.objects:
        if not o.name.startswith(("VFX_P21_SteelSpark_", "VFX_P21_MoltenChip_")) or not (o.animation_data and o.animation_data.action): continue
        fcs = {fc.array_index: fc for fc in SA.iter_action_fcurves(o.animation_data.action, getattr(o.animation_data, "action_slot", None)) if fc.data_path == "location"}
        if 1 in fcs and 2 in fcs:
            for kp in fcs[2].keyframe_points:
                kp.co.y = max(z_ln - 0.0068, min(z_ln + 0.0068, float(kp.co.y))); kp.handle_left.y = max(z_ln - 0.0068, min(z_ln + 0.0068, float(kp.handle_left.y))); kp.handle_right.y = max(z_ln - 0.0068, min(z_ln + 0.0068, float(kp.handle_right.y)))
            for kp in fcs[1].keyframe_points:
                by_f = float(C.bullet_pos_at(float(kp.co.x))[1]); y_lim = by_f + 0.0015
                if float(kp.co.y) > y_lim: kp.co.y = by_f - 0.004 - 0.35 * (float(kp.co.y) - y_lim); kp.handle_left.y = kp.handle_right.y = kp.co.y
            fcs[1].update(); fcs[2].update(); st["sparks_clamped"] += 1
    return st


def _upgrade_rewind_ceiling_and_slug_lights(scene: Any, col: Any, nokia: dict[str, Any], gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Lift f0491 shelves + warm bullet rear rim, brighten stopped mushroomed copper slug, lift black ceiling void & clamp fireflies."""
    tf, f_rw0, f_rw1 = int(C.TOTAL_FRAMES), int(C.BEATS["3A_REWIND_TRACK"][0]), int(C.BEATS["3A_REWIND_TRACK"][1])
    # 1. Rewind f0491 workshop fill boost + dedicated warm copper rear rim on Hero_P21_Bullet
    if (rf := bpy.data.objects.get("L_P21_V4_RewindShelfFill")) is not None:
        P21OPT.rekey_energy(rf, ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0, 115.0), (f_rw1, 115.0), (f_rw1 + 1, 0.0), (tf, 0.0)))
    rw_amb = _new_light(col, "L_P21_R3_RewindRoomFill", "AREA", (0.72, -0.45, 2.20), (-0.80, 1.40, 1.25), 0.0, 4800.0, sz=1.80, sy=1.10, spread=105.0, glossy=False, diff=1.0, spec=0.0)
    P21OPT.rekey_energy(rw_amb, ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0, 68.0), (f_rw1, 68.0), (f_rw1 + 1, 0.0), (tf, 0.0)))
    SA.keyframe_visibility(rw_amb, [(f_rw0, f_rw1)], total_frames=tf)
    trk, bul = gun.get("bullet_tracker"), gun.get("bullet")
    rw_rim = _new_light(col, "L_P21_R3_RewindBulletRim", "SPOT", (0.14, 0.09, 0.09), (0.0, 0.0, 0.0), 0.0, 3200.0, sz=0.04, spread=48.0, glossy=True, diff=0.35, spec=1.60)
    if trk is not None: rw_rim.parent = trk; rw_rim.location = Vector((0.14, 0.09, 0.09)); rw_rim.rotation_euler = Vector((-0.14, -0.09, -0.09)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link_light_only(rw_rim, "LL_P21_R3_RewindBullet", [bul])
    P21OPT.rekey_energy(rw_rim, ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0, 18.0), (f_rw1, 18.0), (f_rw1 + 1, 0.0), (tf, 0.0)))
    SA.keyframe_visibility(rw_rim, [(f_rw0, f_rw1)], total_frames=tf)
    # 2. Gleaming copper rim on stopped mushroomed slug (f0984 & f1098)
    for m in bpy.data.materials:
        if m.name.startswith("Mat_P21_Nokia_CopperSlug") and m.use_nodes and m.node_tree and (bs := _FIND_BSDF(m)) is not None:
            V5HS._unlink(m.node_tree, bs, ("Base Color", "Metallic", "Roughness"))
            bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.96, 0.50, 0.16, 1.0), 0.98, 0.14
            if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = 0.12
    slug_rim = _new_light(col, "L_P21_R3_StoppedSlugRim", "SPOT", (0.28, 0.24, 1.30), (0.0, float(C.Y_BULLET_STOP), float(C.Z_LINE)), 0.0, 3300.0, sz=0.045, spread=36.0, glossy=True, diff=0.40, spec=1.80)
    _link_light_only(slug_rim, "LL_P21_R3_StoppedSlug", [nokia.get("phone3_wedged_slug"), bul])
    P21OPT.rekey_energy(slug_rim, ((1, 0.0), (959, 0.0), (960, 26.0), (1146, 26.0), (1147, 0.0), (tf, 0.0)))
    SA.keyframe_visibility(slug_rim, [(960, 1146)], total_frames=tf)
    # 3. Soft practical upward ceiling spill (kills pitch-black top-wall ceiling void above shelves) + Cycles indirect firefly clamp
    ceil_l = _new_light(col, "L_P21_R3_CeilingSpill", "AREA", (-0.12, 0.95, 1.98), (-0.12, 1.85, 2.86), 54.0, 3900.0, sz=2.40, sy=1.10, spread=128.0, glossy=False, diff=1.0, spec=0.0)
    P21OPT.rekey_energy(ceil_l, ((1, 54.0), (709, 54.0), (710, 0.0), (988, 0.0), (989, 54.0), (tf, 54.0)))
    for m_nm, fac in (("Mat_P21_WorkshopCeiling", 1.85), ("Mat_P21_WorkshopWallMasonry", 1.35)):
        if (m := bpy.data.materials.get(m_nm)) is not None and m.use_nodes and m.node_tree and (bs := _FIND_BSDF(m)) is not None:
            bc = bs.inputs["Base Color"]
            if not bc.is_linked:
                r, g, b, a = bc.default_value; bc.default_value = (min(0.28, r * fac), min(0.30, g * fac), min(0.34, b * fac), a)
            else:
                hs = m.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Value"].default_value = fac
                src = bc.links[0].from_socket; m.node_tree.links.remove(bc.links[0])
                m.node_tree.links.new(src, hs.inputs["Color"]); m.node_tree.links.new(hs.outputs["Color"], bc)
    if hasattr(scene, "cycles"):
        scene.cycles.sample_clamp_indirect = 8.0
        scene.cycles.sample_clamp_direct = 18.0
    return {"rewind_fill": 115.0, "slug_rim": slug_rim.name, "ceiling_spill": ceil_l.name, "clamp_indirect": 8.0}


def apply_p21_r3_nokia_vfx_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Master S3-21 QA-R3 Nokia LCD, Side-Oval, AgX Flash, X-Ray Bore Sparks, Rewind & Ceiling Polish Pass."""
    lcd_st = _fix_all_nokia_lcds_and_power_btn(col, ctx["nokia"], ctx["xray"], C)
    oval_n = _kill_white_nokia_side_ovals()
    vfx_st = _upgrade_flashes_shards_and_xray_breach(col, ctx["nokia"], ctx["gun"], C)
    lit_st = _upgrade_rewind_ceiling_and_slug_lights(scene, col, ctx["nokia"], ctx["gun"], C)
    print(f"[V5R3-NOKIA PASS] lcd={lcd_st} | ovals_fixed={oval_n} | vfx={vfx_st} | lights={lit_st}", flush=True)
    return {"lcd": lcd_st, "ovals_fixed": oval_n, "vfx": vfx_st, "lights": lit_st}
