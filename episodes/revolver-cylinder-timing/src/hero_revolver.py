"""hero_revolver.py — Blendkit .357 Revolver Alignment, Cutaway, Branding & Precision DA Animation (<= 200 lines)."""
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


def _carve_gun_cutaway(gun: Any, cav_mat: Any = None) -> None:
    """Excise -Y clockwork sideplate & static hammer spur; darken interior pocket faces with `cavity_obsidian`."""
    mw, bm, cav_mi = gun.matrix_world.copy(), bmesh.new(), -1
    if cav_mat is not None:
        gun.data.materials.append(cav_mat)
        cav_mi = len(gun.data.materials) - 1
    bm.from_mesh(gun.data)
    bm.faces.ensure_lookup_table()
    to_del = [
        f for f in bm.faces
        if (lambda wc: (-0.084 <= wc.x <= -0.014 and -0.052 <= wc.z <= -0.006 and wc.y < -0.0010) or (-0.095 <= wc.x <= -0.058 and wc.z > -0.012))(mw @ f.calc_center_median())
    ]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    if cav_mi >= 0:
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            if -0.088 <= wc.x <= -0.012 and -0.056 <= wc.z <= -0.004 and wc.y <= 0.0040:
                f.material_index = cav_mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(gun.data)
    bm.free()
    gun.data.update()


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
    for o in meshes:
        if o.name in ("Revolver", "Trigger") or any(k in o.name.lower() for k in ("projected", "proje", "example")):
            o.hide_render, o.hide_viewport = True, True
        elif o.name == "Gun":
            for i, sm in enumerate(o.data.materials):
                o.data.materials[i] = m_dk if (sm and "Aiming" in sm.name) else m_ss
            _carve_gun_cutaway(o, m_cav)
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
    # Recessed brushed-stainless forcing cone cleanly seated inside barrel breech (r=0.0072 -> ZERO poke-through)
    RP.revolve_x(bm_cav, (
        (C.FORCING_CONE_X, 0.0046, 1), (C.FORCING_CONE_X + 0.0014, 0.00454, 1), (C.FORCING_CONE_X + 0.011, 0.00454, 1),
        (C.FORCING_CONE_X + 0.011, 0.0072, 1), (C.FORCING_CONE_X + 0.0008, 0.0072, 1), (C.FORCING_CONE_X, 0.0066, 1), (C.FORCING_CONE_X, 0.0046, 1),
    ), segs=44)
    cavity_obj = RP.finish_bmesh("Revolver_Clockwork_Cavity", bm_cav, (m_cav, m_ss), col, parent=rev_root)
    bm_sp = bmesh.new()
    RP.extrude_xz(bm_sp, cav_pts, -0.0086, -0.0074, mi=0, bev=0.0003)
    sideplate = RP.finish_bmesh("Revolver_Sapphire_Sideplate", bm_sp, RP.mat_lookup(mats, "sapphire_sideplate"), col, parent=rev_root, cast_shadow=False)
    return {"bk_root": bk_root, "parts": parts, "gun": gun, "cavity": cavity_obj, "sideplate": sideplate, "bbox": _world_bbox(meshes)}


def _build_brand_engraving(col: Any, mats: dict[str, Any], rev_root: Any, gun: Any) -> Any:
    """Crisp, bold deep-etched 3D in-world `GOYAL S MO .357` flush on -Y satin stainless barrel rib."""
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Revolver_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0056, 0.00055, 0.00009, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.08
    if font is not None:
        curve.font = font
    pos = Vector(C.BRAND_POS)
    if gun is not None:
        mw_inv = gun.matrix_world.inverted()
        for z_try in (0.0108, C.BRAND_POS[2], 0.0086, 0.0045):
            o_l, d_l = mw_inv @ Vector((C.BRAND_POS[0], -0.05, z_try)), mw_inv @ Vector((C.BRAND_POS[0], 0.05, z_try))
            hit, loc, _, _ = gun.ray_cast(o_l, (d_l - o_l).normalized())
            if hit:
                w = gun.matrix_world @ loc
                pos = Vector((w.x, w.y - 0.00032, w.z))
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
    kfs = SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((175, 315), (465, 580), (665, 795), (835, 870)))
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
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((298, 480), (752, 875))):
        ff = float(f)
        th, bx = math.radians(RP.FIRE_CHAMBER_START_DEG - C.cylinder_angle_deg(ff)), C.bullet_x(ff)
        by, bz = (C.CYL_PITCH_R * math.cos(th), C.CYL_AXIS_Z + C.CYL_PITCH_R * math.sin(th)) if ff <= 756.0 else (0.0, 0.0)
        bul.location = (bx, by, bz)
        bul.rotation_euler = (max(0.0, bx - C.FORCING_CONE_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0)
        bul.keyframe_insert("location", frame=f)
        bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bul, [(1, tf)], total_frames=tf)


def build_hero_revolver(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Blendkit .357 Revolver, crystal X-ray fluted cylinder, 6 vivid rounds, DA clockwork & branding."""
    rev_root = RP.make_empty("Hero_Revolver_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk = _load_and_align_revolver(col, mats, rev_root)
    cyl = RP.build_cylinder_and_ammo(col, mats, rev_root)
    clk = RP.build_clockwork(col, mats, rev_root)
    engraving = _build_brand_engraving(col, mats, rev_root, bk.get("gun"))
    _animate_revolver(cyl, clk, mats)
    return {
        "root": rev_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "cavity": bk["cavity"], "sideplate": bk["sideplate"], "engraving": engraving, **cyl, **clk,
    }
