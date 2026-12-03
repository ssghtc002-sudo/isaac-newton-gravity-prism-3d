"""
hg_gun_build.py — Procedural fallback and `build_hero_glock` orchestrator
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import cc0_assets as cc0
import vest_contract as C
from hg_gun_align import _align_glock_to_plus_x
from hg_gun_slide import _split_and_style_glock_slide
from hg_gun_vfx import (
    _build_brass_casing,
    _build_muzzle_flame_vfx,
    _build_muzzle_flash_light,
)
from hg_gunmetal import _enrich_gunmetal_contrast
from hg_gunsmoke import _build_gunsmoke_plume
from hg_utils import (
    _is_renderable_mesh,
    _link_tree_to_col,
    _set_visibility_window,
    _world_bbox_exact,
)


def _build_procedural_glock_fallback(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Safety fallback only if all Blendkit downloads are unreachable."""
    root = bpy.data.objects.new("Hero_Glock_Root", None)
    col.objects.link(root)
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    col.objects.link(slide_mover)
    slide_mover.parent = root

    bm = bmesh.new()
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Diagonal((0.186, 0.026, 0.028, 1.0)) @ Matrix.Translation((0.0, 0.0, 0.022)),
    )
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    sm = bpy.data.meshes.new("Glock_Slide_Fallback")
    sm.materials.append(mats["glock_slide"])
    bm.to_mesh(sm)
    bm.free()
    so = bpy.data.objects.new("Glock_Slide_Fallback", sm)
    col.objects.link(so)
    so.parent = slide_mover

    bm2 = bmesh.new()
    bmesh.ops.create_cube(
        bm2,
        size=1.0,
        matrix=Matrix.Diagonal((0.180, 0.025, 0.022, 1.0)) @ Matrix.Translation((-0.002, 0.0, -0.002)),
    )
    bmesh.ops.create_cube(
        bm2,
        size=1.0,
        matrix=Matrix.Translation((-0.058, 0.0, -0.056))
        @ Matrix.Rotation(math.radians(-18.0), 4, "Y")
        @ Matrix.Diagonal((0.044, 0.026, 0.098, 1.0)),
    )
    bmesh.ops.bevel(bm2, geom=list(bm2.edges), offset=0.002, segments=2, affect="EDGES")
    fm = bpy.data.meshes.new("Glock_Frame_Fallback")
    fm.materials.append(mats["glock_polymer"])
    bm2.to_mesh(fm)
    bm2.free()
    fo = bpy.data.objects.new("Glock_Frame_Fallback", fm)
    col.objects.link(fo)
    fo.parent = root
    return root, slide_mover


def build_hero_glock(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Load photoreal 4K Tactical P320 Handgun (`p320_tactical_blendkit` primary -> `glock_4k_blendkit` ->
    `glock_clean_blendkit`), preserve 100% of real 4K PBR worn dark slide, stippled olive-charcoal grip,
    picatinny rail, trigger & sights, align +X, seat protruding magazine flush against magwell, rig
    `-0.034 m` slide blowback, report exact vertex-level Frame-1 `grip_center_world` / `trigger_world`,
    and build V5 explosive multi-layer gunfire VFX keyed cleanly off `C.EV["gunshot"]`.
    """
    glock_outer = bpy.data.objects.new("Hero_Glock_Anchor", None)
    glock_outer.empty_display_type = "PLAIN_AXES"
    glock_outer.empty_display_size = 0.06
    col.objects.link(glock_outer)

    loaded_root = None
    slide_mover = None
    loaded_key = "procedural_fallback"
    for aid_key in ("p320_tactical_blendkit", "glock_4k_blendkit", "glock_clean_blendkit"):
        aid = C.ASSET_IDS.get(aid_key)
        if not aid:
            continue
        try:
            res = cc0.load_blendkit_model(
                aid,
                root_name=f"Blendkit_{aid_key}",
                collection=col,
            )
            if res is not None:
                loaded_root = res if isinstance(res, bpy.types.Object) else res.get("root")
                if loaded_root is not None:
                    loaded_key = aid_key
                    print(f"[Hero Handgun] Loaded real Blendkit tactical handgun ({aid_key}: {aid[:8]})")
                    break
        except Exception as exc:  # noqa: BLE001
            print(f"[Hero Handgun Notice] {aid_key} skipped: {exc}")

    if loaded_root is not None:
        all_objs = _link_tree_to_col(loaded_root, col)
        meshes = [o for o in all_objs if _is_renderable_mesh(o)]
        _align_glock_to_plus_x(loaded_root, meshes)
        loaded_root.parent = glock_outer
        slide_mover = _split_and_style_glock_slide(glock_outer, meshes, col, mats)
    else:
        loaded_root, slide_mover = _build_procedural_glock_fallback(col, mats)
        loaded_root.parent = glock_outer

    glock_outer.rotation_mode = "XYZ"
    glock_outer.location = Vector(C.GUN_REST_POS)
    glock_outer.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    if slide_mover is not None:
        slide_mover.location = Vector((0.0, 0.0, 0.0))
    bpy.context.view_layer.update()

    all_glock_objs = _link_tree_to_col(glock_outer, col)
    render_glock_meshes = [o for o in all_glock_objs if _is_renderable_mesh(o)]
    bmin_w, bmax_w = _world_bbox_exact(render_glock_meshes)

    grip_center_world = Vector((
        bmin_w.x + 0.24 * (bmax_w.x - bmin_w.x),
        0.5 * (bmin_w.y + bmax_w.y),
        bmin_w.z + 0.34 * (bmax_w.z - bmin_w.z),
    ))
    trigger_world = Vector((
        bmin_w.x + 0.48 * (bmax_w.x - bmin_w.x),
        0.5 * (bmin_w.y + bmax_w.y),
        bmin_w.z + 0.55 * (bmax_w.z - bmin_w.z),
    ))
    muzzle_tip_world = Vector((
        bmax_w.x + 0.002,
        0.5 * (bmin_w.y + bmax_w.y),
        max(C.GUN_MUZZLE_POS[2], bmin_w.z + 0.78 * (bmax_w.z - bmin_w.z)),
    ))
    muzzle_local = glock_outer.matrix_world.inverted() @ muzzle_tip_world
    print(
        f"[Hero Handgun Frame-1 Bounds ({loaded_key})] bmin={tuple(round(v, 4) for v in bmin_w)} "
        f"bmax={tuple(round(v, 4) for v in bmax_w)} "
        f"grip={tuple(round(v, 4) for v in grip_center_world)} "
        f"trigger={tuple(round(v, 4) for v in trigger_world)} "
        f"muzzle={tuple(round(v, 4) for v in muzzle_tip_world)}"
    )

    f_shot = int(C.EV["gunshot"])                       # 33
    f_slide_ret = int(C.EV["slide_return"])             # 46
    f_1a_end = int(C.SUB_SHOTS["1A_gun_aim_fire"][1])   # 54
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])      # 144
    qa_b1 = {qf for qf in C.QA_KEY_FRAMES if 1 <= qf <= f_b1_end}

    peak_slide_abs = abs(float(C.glock_recoil_at(float(C.EV["slide_max_back"]))["slide_dx"])) or 0.032
    slide_scale = max(1.0, 0.034 / peak_slide_abs)
    rx_base, rz_base = 0.0, 0.0
    sample_frames = sorted(
        set(range(1, f_slide_ret + 24, 2))
        | set(range(max(1, f_shot - 1), f_slide_ret + 18))
        | {1, int(C.EV["trigger_pull"]), f_1a_end, f_b1_end}
        | qa_b1
    )
    for f in sample_frames:
        rec = C.glock_recoil_at(float(f))
        pitch_deg = float(rec["pitch_deg"])
        glock_outer.location = Vector((
            C.GUN_REST_POS[0] + float(rec["kick_dx"]),
            C.GUN_REST_POS[1],
            C.GUN_REST_POS[2] + 0.004 * (pitch_deg / 9.5),
        ))
        glock_outer.rotation_euler = Euler((rx_base, math.radians(-pitch_deg), rz_base), "XYZ")
        glock_outer.keyframe_insert("location", frame=f)
        glock_outer.keyframe_insert("rotation_euler", frame=f)

        if slide_mover is not None:
            slide_mover.location = Vector((float(rec["slide_dx"]) * slide_scale, 0.0, 0.0))
            slide_mover.keyframe_insert("location", frame=f)

    for obj in all_glock_objs:
        if obj.type == "MESH" and not _is_renderable_mesh(obj):
            continue
        _set_visibility_window(obj, 1, f_1a_end)

    f_ej_0 = int(C.EV["shell_eject_start"])
    f_ej_1 = min(int(C.EV["shell_eject_end"]), f_1a_end + 38)
    casing_obj = _build_brass_casing(col, mats)
    casing_obj.rotation_mode = "XYZ"
    casing_frames = sorted(
        set(range(f_ej_0, f_ej_1 + 1, 2))
        | {f_ej_0, f_shot + 3, f_slide_ret, f_1a_end, f_ej_1}
        | {qf for qf in qa_b1 if f_ej_0 <= qf <= f_ej_1}
    )
    for f in casing_frames:
        cx, cy, cz, rx, ry, rz = C.shell_casing_world_at(float(f))
        casing_obj.location = Vector((cx, cy, cz))
        casing_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        casing_obj.keyframe_insert("location", frame=f)
        casing_obj.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(casing_obj, f_ej_0, f_ej_1)

    flame_vfx = _build_muzzle_flame_vfx(col, mats, glock_outer, muzzle_local)
    flash_light = _build_muzzle_flash_light(col)
    gunsmoke_vfx = _build_gunsmoke_plume(col, mats)

    return {
        "anchor": glock_outer,
        "slide": slide_mover,
        "casing": casing_obj,
        "flash": flame_vfx["outer"],
        "flash_core": flame_vfx["core"],
        "flash_root": flame_vfx["root"],
        "flash_light": flash_light,
        "gunsmoke": gunsmoke_vfx,
        "grip_center_world": grip_center_world,
        "trigger_world": trigger_world,
        "muzzle_world": muzzle_tip_world,
        "bmin_world": bmin_w,
        "bmax_world": bmax_w,
    }
