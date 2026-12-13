"""hero_revolver.py — Blendkit .357 Revolver Alignment, CNC Barrel+Frame Cutaways, Branding & DA Animation (<= 225 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_revolver_parts as RP
import revolver_contract as C
import studio_animation as SA

_RIFLING_TWIST_M = 0.476  # Authentic .357 Magnum 1:18.75" right-hand rifling twist


def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _world_bbox(objs: list[Any]) -> tuple[float, float, float, float, float, float]:
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))


def _carve_gun_cutaway(gun: Any, cav_mat: Any = None, cut_mat: Any = None) -> None:
    """Excise -Y lockwork sideplate, static hammer & clean CNC barrel viewing window (preserves vented rib & underlug)."""
    mw, mw_inv = gun.matrix_world.copy(), gun.matrix_world.inverted()
    bm, cav_mi, cut_mi = bmesh.new(), -1, -1
    if cav_mat is not None:
        gun.data.materials.append(cav_mat)
        cav_mi = len(gun.data.materials) - 1
    if cut_mat is not None:
        gun.data.materials.append(cut_mat)
        cut_mi = len(gun.data.materials) - 1
    bm.from_mesh(gun.data)
    bm.transform(mw)

    # Clean surgical CNC bisect planes framing the -Y barrel cutaway window (Z in [-0.0068, +0.0068], X in [0.0160, 0.1605])
    # Strictly below top vented rib (Z >= 0.0080, holds `GOYAL S MO .357`) and above underlug (Z <= -0.0100)!
    planes = (
        ((0.0160, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.1605, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.0, -0.0005, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, 0.0, -0.0068), (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 0.0068), (0.0, 0.0, 1.0)),
    )
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, dist=1e-5)

    bm.faces.ensure_lookup_table()
    to_del = []
    for f in bm.faces:
        wc = f.calc_center_median()
        in_lock = -0.084 <= wc.x <= -0.014 and -0.052 <= wc.z <= -0.006 and wc.y < -0.0010
        in_ham = -0.095 <= wc.x <= -0.058 and wc.z > -0.012
        in_bar = 0.0160 < wc.x < 0.1605 and -0.0068 < wc.z < 0.0068 and wc.y < -0.0005
        if in_lock or in_ham or in_bar:
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")

    for f in bm.faces:
        wc = f.calc_center_median()
        if cav_mi >= 0 and -0.088 <= wc.x <= -0.012 and -0.056 <= wc.z <= -0.004 and wc.y <= 0.0040:
            f.material_index = cav_mi
        elif cut_mi >= 0 and 0.0155 <= wc.x <= 0.1610 and -0.0074 <= wc.z <= 0.0074 and -0.0012 <= wc.y <= 0.0035:
            f.material_index = cut_mi

    bm.transform(mw_inv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(gun.data)
    bm.free()
    gun.data.update()


def _build_cutaway_rifled_barrel(col: Any, mats: dict[str, Any], rev_root: Any) -> Any:
    """Solid CNC half-cutaway stainless barrel liner with open forcing cone & real 3D 6-groove helical rifling."""
    x0, x1, n_x, n_t, rk = C.FORCING_CONE_X, C.MUZZLE_X, 52, 26, (2.0 * math.pi / _RIFLING_TWIST_M)
    a0, a1, r_out = math.radians(-92.0), math.radians(92.0), 0.0080
    bm, in_r, ou_r = bmesh.new(), [], []
    for ix in range(n_x + 1):
        x = x0 + (x1 - x0) * (ix / float(n_x))
        r_base = 0.00528 - 0.00066 * min(1.0, max(0.0, (x - x0) / 0.0085))
        ri_row, ro_row = [], []
        for it in range(n_t + 1):
            th = a0 + (a1 - a0) * (it / float(n_t))
            rif = 0.00024 * (0.5 + 0.5 * math.tanh(3.5 * math.sin(6.0 * (th - max(0.0, x - 0.0195) * rk)))) if x > 0.0195 else 0.0
            ri, ro = r_base + rif, (0.0072 if x < 0.0160 else r_out)
            ri_row.append(bm.verts.new((x, ri * math.cos(th), ri * math.sin(th))))
            ro_row.append(bm.verts.new((x, ro * math.cos(th), ro * math.sin(th))))
        in_r.append(ri_row)
        ou_r.append(ro_row)
    for ix in range(n_x):
        for it in range(n_t):
            fi = bm.faces.new((in_r[ix][it + 1], in_r[ix][it], in_r[ix + 1][it], in_r[ix + 1][it + 1]))
            fo = bm.faces.new((ou_r[ix][it], ou_r[ix][it + 1], ou_r[ix + 1][it + 1], ou_r[ix + 1][it]))
            fi.material_index, fi.smooth = 2, True
            fo.material_index, fo.smooth = 0, True
        for it_e, flip in ((0, False), (n_t, True)):
            fc = bm.faces.new((in_r[ix][it_e], ou_r[ix][it_e], ou_r[ix + 1][it_e], in_r[ix + 1][it_e]) if not flip else (ou_r[ix][it_e], in_r[ix][it_e], in_r[ix + 1][it_e], ou_r[ix + 1][it_e]))
            fc.material_index = 1
    for ix_e, flip in ((0, False), (n_x, True)):
        for it in range(n_t):
            fe = bm.faces.new((in_r[ix_e][it], in_r[ix_e][it + 1], ou_r[ix_e][it + 1], ou_r[ix_e][it]) if not flip else (ou_r[ix_e][it], ou_r[ix_e][it + 1], in_r[ix_e][it + 1], in_r[ix_e][it]))
            fe.material_index = 1
    return RP.finish_bmesh(
        "Hero_Cutaway_Rifled_Barrel", bm,
        (RP.mat_lookup(mats, "stainless_frame"), RP.mat_lookup(mats, "cutaway_steel", "stainless_frame"), RP.mat_lookup(mats, "bore_steel", "dark_blued_steel")),
        col, parent=rev_root, cast_shadow=True,
    )


def _load_and_align_revolver(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["revolver_blendkit_id"], root_name="Revolver_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = rev_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.REVOLVER_ALIGN_EULER_DEG), "XYZ")
    bk_root.location = Vector((0.0, 0.0, C.REVOLVER_BORE_Z_SHIFT))
    bpy.context.view_layer.update()
    meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    parts = {o.name: o for o in meshes}
    gun = parts.get("Gun")
    if gun is not None:
        gpts = [gun.matrix_world @ v.co for v in gun.data.vertices]
        bpts = [p for p in gpts if p.x > 0.04 and p.z > -0.025]
        if bpts:
            bk_root.location.y -= 0.5 * (min(p.y for p in bpts) + max(p.y for p in bpts))
        max_x = max(p.x for p in gpts)
        if abs(max_x - C.MUZZLE_X) > 0.0008:
            bk_root.location.x += C.MUZZLE_X - max_x
        bpy.context.view_layer.update()
    m_ss, m_dk = RP.mat_lookup(mats, "stainless_frame"), RP.mat_lookup(mats, "dark_blued_steel")
    m_wd, m_cav = RP.mat_lookup(mats, "walnut_grip"), RP.mat_lookup(mats, "cavity_obsidian", "dark_blued_steel")
    m_cut = RP.mat_lookup(mats, "cutaway_steel", "stainless_frame")
    for o in meshes:
        if o.name in ("Revolver", "Trigger") or any(k in o.name.lower() for k in ("projected", "proje", "example")):
            o.hide_render, o.hide_viewport = True, True
        elif o.name == "Gun":
            for i, sm in enumerate(o.data.materials):
                o.data.materials[i] = m_dk if (sm and "Aiming" in sm.name) else m_ss
            _carve_gun_cutaway(o, m_cav, m_cut)
        elif o.name == "Gun Handle":
            metal_mis = {i for i, sm in enumerate(o.data.materials) if sm and "Metal" in sm.name}
            for i in range(len(o.data.materials)):
                o.data.materials[i] = m_ss if i in metal_mis else m_wd
            wood_mi = next((i for i in range(len(o.data.materials)) if i not in metal_mis), -1)
            if wood_mi < 0:
                o.data.materials.append(m_wd)
                wood_mi = len(o.data.materials) - 1
            mw, m3 = o.matrix_world, o.matrix_world.to_3x3()
            for p in o.data.polygons:
                wc, wn = mw @ p.center, (m3 @ p.normal).normalized()
                if p.material_index not in metal_mis or not (abs(wc.y) < 0.006 and abs(wn.y) < 0.35):
                    p.material_index = wood_mi
        else:
            _set_mat(o, m_dk)
    cav_pts = ((-0.086, -0.011), (-0.052, -0.005), (-0.013, -0.032), (-0.014, -0.052), (-0.072, -0.054), (-0.088, -0.035))
    bm_cav = bmesh.new()
    RP.extrude_xz(bm_cav, cav_pts, 0.0028, 0.0056, mi=0, bev=0.00025)
    cavity_obj = RP.finish_bmesh("Revolver_Clockwork_Cavity", bm_cav, m_cav, col, parent=rev_root)
    rifled_barrel = _build_cutaway_rifled_barrel(col, mats, rev_root)
    return {
        "bk_root": bk_root, "parts": parts, "gun": gun, "cavity": cavity_obj,
        "rifled_barrel": rifled_barrel, "sideplate": None, "bbox": _world_bbox(meshes),
    }


def _build_brand_engraving(col: Any, mats: dict[str, Any], rev_root: Any, gun: Any) -> Any:
    """Crisp, bold deep laser-etched 3D in-world `GOYAL S MO .357` flush on -Y solid continuous barrel underlug."""
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Revolver_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0046, 0.00038, 0.00004, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.06
    if font is not None:
        curve.font = font
    bx, _, bz = C.BRAND_POS
    pos = Vector((bx, -0.00905, bz))
    if gun is not None:
        mw_inv = gun.matrix_world.inverted()
        for z_try in (bz, bz + 0.0003, bz - 0.0003):
            o_l, d_l = mw_inv @ Vector((bx, -0.05, z_try)), mw_inv @ Vector((bx, 0.05, z_try))
            hit, loc, _, _ = gun.ray_cast(o_l, (d_l - o_l).normalized())
            if hit:
                w = gun.matrix_world @ loc
                if w.y < -0.0075:
                    pos = Vector((w.x, w.y - 0.00018, w.z))
                    break
    obj = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    obj.location, obj.rotation_euler, obj.parent = tuple(pos), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), rev_root
    _set_mat(obj, RP.mat_lookup(mats, "brand_white"))
    col.objects.link(obj)
    return obj


def _bell_pulse(f: float, f0: float, f_peak: float, f1: float) -> float:
    if f < f0 or f > f1:
        return 0.0
    return SA.smoothstep(f0, f_peak, f) if f <= f_peak else max(0.0, 1.0 - SA.smoothstep(f_peak, f1, f))


def _animate_revolver(cyl: dict[str, Any], clk: dict[str, Any], mats: dict[str, Any]) -> None:
    tf = C.TOTAL_FRAMES
    kfs = SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((175, 315), (465, 580), (665, 795), (835, 875)))
    pulse_specs = (
        ("trigger_steel", "TriggerPulse", lambda ff: _bell_pulse(ff, 175.0, 225.0, 305.0)),
        ("hand_gold_tin", "HandPulse", lambda ff: _bell_pulse(ff, 270.0, 360.0, 488.0)),
        ("ratchet_bronze", "RatchetPulse", lambda ff: _bell_pulse(ff, 285.0, 385.0, 488.0)),
        ("lockup_steel", "LockupPulse", C.lockup_pulse),
        ("hammer_tool_steel", "HammerPulse", lambda ff: _bell_pulse(ff, 650.0, 725.0, 772.0)),
    )
    pulse_nodes = [
        (m.node_tree.nodes.get(pname), fn)
        for mkey, pname, fn in pulse_specs
        if (m := mats.get(mkey)) is not None and m.use_nodes and m.node_tree.nodes.get(pname) is not None
    ]
    for f in kfs:
        ff = float(f)
        t_deg, h_deg = C.trigger_angle(ff), C.hammer_angle(ff)
        cyl["cyl_root"].rotation_euler = (-math.radians(C.cylinder_angle_deg(ff)), 0.0, 0.0)
        cyl["cyl_root"].keyframe_insert("rotation_euler", frame=f)
        clk["trigger_pivot"].rotation_euler = (0.0, math.radians(t_deg), 0.0)
        clk["trigger_pivot"].keyframe_insert("rotation_euler", frame=f)
        kiss_x = 0.0018 * SA.smoothstep(260.0, 310.0, ff) * (1.0 - 0.45 * SA.smoothstep(465.0, 485.0, ff))
        clk["hand_rig"].location = (C.HAND_PIVOT_BASE[0] + kiss_x, C.HAND_PIVOT_BASE[1], C.HAND_PIVOT_BASE[2] + C.hand_lift(ff))
        clk["hand_rig"].keyframe_insert("location", frame=f)
        clk["stop_bolt_rig"].location = (C.STOP_BOLT_X, -0.0014, C.stop_bolt_z(ff))
        clk["stop_bolt_rig"].keyframe_insert("location", frame=f)
        clk["hammer_pivot"].rotation_euler = (0.0, -math.radians(h_deg), 0.0)
        clk["hammer_pivot"].keyframe_insert("rotation_euler", frame=f)
        clk["transfer_bar_rig"].location = (C.TRANSFER_BAR_X, -0.0024, -0.0410 + 0.0068 * (t_deg / 30.0))
        clk["transfer_bar_rig"].keyframe_insert("location", frame=f)
        clk["mainspring"].scale = (1.0, 1.0, max(0.68, 1.0 - 0.24 * (h_deg / 42.0)))
        clk["mainspring"].keyframe_insert("scale", frame=f)
        for pnode, pfn in pulse_nodes:
            pnode.outputs[0].default_value = float(pfn(ff))
            pnode.outputs[0].keyframe_insert("default_value", frame=f)
    for obj, paths in (
        (cyl["cyl_root"], ("rotation_euler",)), (clk["trigger_pivot"], ("rotation_euler",)),
        (clk["hand_rig"], ("location",)), (clk["stop_bolt_rig"], ("location",)),
        (clk["hammer_pivot"], ("rotation_euler",)), (clk["transfer_bar_rig"], ("location",)),
        (clk["mainspring"], ("scale",)),
    ):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
    bul = cyl["active_bullet"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((298, 480), (752, 960))):
        ff = float(f)
        if ff <= 870.0:
            th, bx = math.radians(RP.FIRE_CHAMBER_START_DEG - C.cylinder_angle_deg(ff)), C.bullet_x(ff)
            by, bz = (C.CYL_PITCH_R * math.cos(th), C.CYL_AXIS_Z + C.CYL_PITCH_R * math.sin(th)) if ff <= 756.0 else (0.0, 0.0)
            bul.location = (bx, by, bz)
            bul.rotation_euler = (max(0.0, bx - C.FORCING_CONE_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0)
        else:
            bpos, brot = C.bullet_pos_rot_at(ff)
            bul.location = bpos
            bul.rotation_euler = brot
        bul.keyframe_insert("location", frame=f)
        bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bul, [(1, tf)], total_frames=tf)


def build_hero_revolver(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Blendkit .357 Revolver, solid CNC cutaway cylinder & rifled barrel, 6 rounds, DA clockwork & branding."""
    rev_root = RP.make_empty("Hero_Revolver_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk = _load_and_align_revolver(col, mats, rev_root)
    cyl = RP.build_cylinder_and_ammo(col, mats, rev_root)
    clk = RP.build_clockwork(col, mats, rev_root)
    engraving = _build_brand_engraving(col, mats, rev_root, bk.get("gun"))
    _animate_revolver(cyl, clk, mats)
    return {
        "root": rev_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "cavity": bk["cavity"], "rifled_barrel": bk["rifled_barrel"], "sideplate": bk["sideplate"],
        "engraving": engraving, **cyl, **clk,
    }
