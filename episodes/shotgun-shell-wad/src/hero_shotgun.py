"""hero_shotgun.py — SPAS-12 Cutaway, Solid Dark-Steel CNC Barrel, Ribbed Fore-End & Hero Animation (<= 210 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_shotgun_shell as SH
import hero_shotgun_trigger
import shotgun_contract as C
import studio_animation as SA

_POLYMER_PARTS: frozenset[str] = frozenset({"Part_8_low", "Part_16_low"})
_MAG_PARTS: frozenset[str] = frozenset({"Part_12_low", "Part_1_low", "Part_11_low", "Part_3_low"})
_HIDE_PARTS: frozenset[str] = frozenset({
    "Part_9_low", "Part_5_low", "Part_17_low", "Part_6_low", "Part_13_low",
    "Part_14_low", "Part_4_low", "Part_15_low", "Part_7_low", "Part_10_low",
})
_CUT_ARC = (math.radians(-102.0), math.radians(104.0))


def _mat(mats: dict[str, Any], key: str, fallback: str = "receiver_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _carve_cutaway_world(obj: Any, planes: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...], pred: Callable[[Vector], bool]) -> None:
    mw = obj.matrix_world
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.transform(mw)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, dist=1e-5)
    del_faces = [f for f in bm.faces if pred(f.calc_center_median())]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    bm.transform(mw.inverted()); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(obj.data); bm.free(); obj.data.update()


def _world_bbox(objs: list[Any]) -> tuple[float, float, float, float, float, float]:
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))


def _load_and_align_spas12(col: Any, mats: dict[str, Any], sg_root: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["spas12_blendkit_id"], root_name="SPAS12_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = sg_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.SPAS12_ALIGN_EULER_DEG), "XYZ")
    bk_root.location = Vector(C.SPAS12_WORLD_OFFSET); bpy.context.view_layer.update()
    meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    parts = {o.name.split(".")[0]: o for o in meshes}
    for base, o in parts.items():
        mkey = "polymer_forend" if base in _POLYMER_PARTS else ("blued_steel_dark" if base in _MAG_PARTS else "receiver_steel")
        _set_mat(o, _mat(mats, mkey))
    if "Part_9_low" in parts:
        p9 = parts["Part_9_low"]
        all9 = [p9.matrix_world @ v.co for v in p9.data.vertices]
        mid9 = [p for p in all9 if -0.12 <= p.x <= 0.30] or all9
        bk_root.location.x += C.MUZZLE_X - max(p.x for p in all9)
        bk_root.location.y -= 0.5 * (min(p.y for p in mid9) + max(p.y for p in mid9)) - C.BORE_Y
        bk_root.location.z -= 0.5 * (min(p.z for p in mid9) + max(p.z for p in mid9)) - C.BORE_Z
        bpy.context.view_layer.update()
    for name in _HIDE_PARTS:
        if name in parts:
            parts[name].hide_viewport = parts[name].hide_render = True
    if "Part_18_low" in parts:
        _carve_cutaway_world(
            parts["Part_18_low"],
            (((-0.178, 0.0, 0.0), (1, 0, 0)), ((-0.080, 0.0, 0.0), (1, 0, 0)),
             ((0.0, 0.010, 0.0), (0, 1, 0)), ((0.0, 0.014, 0.0), (0, 1, 0)),
             ((0.0, 0.0, -0.050), (0, 0, 1)), ((0.0, 0.0, -0.0135), (0, 0, 1)), ((0.0, 0.0, 0.014), (0, 0, 1))),
            lambda c: (c.y < 0.014 and c.x > -0.080 and c.z > -0.0135) or (c.y < 0.010 and -0.178 < c.x <= -0.080 and -0.050 < c.z < 0.014),
        )
    for m_name in ("Part_12_low", "Part_1_low"):
        if m_name in parts:
            _carve_cutaway_world(parts[m_name], (((-0.080, 0.0, 0.0), (1, 0, 0)),), lambda c: c.x < -0.080)
    if "Part_8_low" in parts:
        p8 = parts["Part_8_low"]
        bm_g = bmesh.new()
        for k in range(14):
            gx = 0.024 + k * 0.0124
            bmesh.ops.create_cube(
                bm_g, size=1.0,
                matrix=Matrix.Translation((gx, -0.0338, -0.0395)) @ Matrix.Diagonal((0.0032, 0.0056, 0.0360, 1.0)),
            )
        bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.00055, segments=2, affect="EDGES", clamp_overlap=True)
        cutter = SH.finish_bmesh("SG_Forend_Groove_Cutter", bm_g, None, col, parent=sg_root, cast_shadow=False)
        mod = p8.modifiers.new("Carve_Forend_Grooves", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        eval_mesh = bpy.data.meshes.new_from_object(p8.evaluated_get(deps))
        p8.modifiers.remove(mod)
        old_mesh = p8.data
        p8.data = eval_mesh
        _set_mat(p8, _mat(mats, "polymer_forend"))
        bpy.data.objects.remove(cutter, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        _carve_cutaway_world(p8, (((0.0, 0.014, 0.0), (0, 1, 0)), ((0.0, 0.0, -0.0135), (0, 0, 1))),
                             lambda c: c.y < 0.014 and c.z > -0.0135)
    bpy.context.view_layer.update()
    return {"bk_root": bk_root, "parts": parts, "forend_ribs": parts.get("Part_8_low"), "bbox": _world_bbox(meshes)}


def _build_cutaway_steel_barrel_and_sight(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, Any]:
    """100% solid dark parkerized steel CNC half-cutaway barrel all the way to muzzle + dark blued clamps & sight."""
    x0, xm = C.CHAMBER_START_X, C.MUZZLE_X
    r_ch_in, r_ch_out, r_in, r_out, r_ck = 0.01045, 0.0144, C.BORE_RADIUS, 0.0132, C.CHOKE_RADIUS

    bm_b = bmesh.new()
    SH.revolve_profile_x(
        bm_b, [
            (x0, r_ch_out), (-0.008, r_ch_out), (0.006, r_out), (xm - 0.0007, r_out),
            (xm, r_out - 0.0007), (xm, r_ck + 0.00045), (xm - 0.0008, r_ck),
            (C.CHOKE_START_X, r_in), (0.006, r_in), (C.CHAMBER_END_X, r_ch_in), (x0, r_ch_in),
        ], segs=48, arc=_CUT_ARC, seg_mats=(0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 1), cap_mat=1,
    )
    b_mats = (_mat(mats, "barrel_steel"), _mat(mats, "cutaway_silver"), _mat(mats, "bore_steel"))
    barrel = SH.finish_bmesh("SG_Cutaway_Steel_Barrel", bm_b, b_mats, col, parent=parent, cast_shadow=True, bevel=0.00032, split_deg=34.0)

    bm_c = bmesh.new()
    SH.revolve_profile_x(bm_c, [(-0.094, 0.0148), (-0.080, 0.0148), (-0.080, 0.0106), (-0.094, 0.0106)],
                         segs=36, arc=_CUT_ARC, seg_mats=(0, 1, 2, 0), cap_mat=1)
    for cx, r_add in ((0.252, 0.0022), (0.358, 0.0022), (0.439, 0.0020)):
        SH.revolve_profile_x(bm_c, [(cx - 0.0060, r_out + r_add), (cx + 0.0060, r_out + r_add), (cx + 0.0060, r_out - 0.0001), (cx - 0.0060, r_out - 0.0001)],
                             segs=36, arc=_CUT_ARC, seg_mats=(0, 0, 0, 0), cap_mat=1)
        SH.revolve_profile_x(bm_c, [(cx - 0.0060, 0.0166), (cx + 0.0060, 0.0166), (cx + 0.0060, 0.0144), (cx - 0.0060, 0.0144)],
                             segs=32, arc=None, seg_mats=(0, 0, 0, 0), z0=-0.0289)
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((cx, 0.004, -0.0144)) @ Matrix.Diagonal((0.011, 0.008, 0.006, 1.0)))
    clamps = SH.finish_bmesh("SG_Barrel_Clamps", bm_c, (_mat(mats, "blued_steel_dark"), _mat(mats, "cutaway_silver"), _mat(mats, "bore_steel")),
                             col, parent=parent, bevel=0.00024, split_deg=36.0)

    bm_sg = bmesh.new()
    ramp = ((0.424, 0.0126), (0.436, 0.0164), (0.446, 0.0164), (0.448, 0.0128))
    vb = [bm_sg.verts.new((rx, 0.0028, rz)) for rx, rz in ramp]
    vf = [bm_sg.verts.new((rx, -0.0028, rz)) for rx, rz in ramp]
    bm_sg.faces.new(vb); bm_sg.faces.new(list(reversed(vf)))
    for i in range(4):
        j = (i + 1) % 4
        bm_sg.faces.new((vf[i], vf[j], vb[j], vb[i]))
    SH.revolve_profile_x(bm_sg, [(0.4375, 0.0046), (0.4445, 0.0046), (0.4445, 0.0036), (0.4375, 0.0036)], segs=32, seg_mats=(0, 0, 0, 0), z0=0.0204)
    bmesh.ops.create_cone(bm_sg, cap_ends=True, cap_tris=False, segments=16, radius1=0.00095, radius2=0.00065, depth=0.0042,
                          matrix=Matrix.Translation((0.441, 0.0, 0.0182)))
    res_b = bmesh.ops.create_uvsphere(bm_sg, u_segments=20, v_segments=14, radius=0.00135, matrix=Matrix.Translation((0.441, 0.0, 0.0206)))
    for v in res_b["verts"]:
        for f in v.link_faces:
            f.material_index, f.smooth = 0, True
    sight = SH.finish_bmesh("SG_Front_Sight", bm_sg, _mat(mats, "blued_steel_dark"), col, parent=parent, bevel=0.00022, split_deg=38.0)
    return barrel, clamps, sight


def _animate_hero(shell: dict[str, Any], wad: dict[str, Any], pellets: list[Any]) -> None:
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    pw = shell["powder_bed"]
    for f in sorted({1, 188, 198, 212, 224, 238, 246, tf}):
        s = max(0.08, 1.0 - SA.smoothstep(192.0, 244.0, float(f)))
        pw.scale = (1.0, s, s); pw.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(pw, interp="LINEAR", data_paths=("scale",)); SA.keyframe_visibility(pw, [(1, 245)], total_frames=tf)

    wad_root, cushion, cup_base, petals = wad["wad_root"], wad["cushion"], wad["cup_base"], wad["petals"]
    prev_e: tuple[float, float, float] | None = None
    for f in SA.collect_adaptive_keyframes(tf, base_step=5, dense_windows=((196, 265), (508, 620), (698, 760))):
        ff = float(f)
        loc, rot = C.wad_tumble_pose(ff)
        prev_e = SA.unwrap_euler_xyz(rot, prev_e)
        wad_root.location, wad_root.rotation_euler = loc, prev_e
        wad_root.keyframe_insert("location", frame=f); wad_root.keyframe_insert("rotation_euler", frame=f)
        cs = C.wad_cushion_scale(ff)
        cushion.scale = (cs, 1.0, 1.0); cushion.keyframe_insert("scale", frame=f)
        cup_base.location = (C.WAD_SEAL_LEN + C.WAD_CUSHION_LEN * cs, 0.0, 0.0); cup_base.keyframe_insert("location", frame=f)
        peel = math.radians(C.petal_open_angle(ff))
        for p in petals:
            p.rotation_euler = (0.0, 0.0, peel); p.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(wad_root, interp="LINEAR", data_paths=lr)
    SA.set_fcurve_interp(cushion, interp="LINEAR", data_paths=("scale",))
    SA.set_fcurve_interp(cup_base, interp="LINEAR", data_paths=("location",))
    for p in petals:
        SA.set_fcurve_interp(p, interp="LINEAR", data_paths=("rotation_euler",))

    pel_kfs = SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((198, 262), (508, 620), (700, 845), (910, 960)))
    for idx, pel in enumerate(pellets):
        for f in pel_kfs:
            ff = float(f); pel.location = C.pellet_pos(ff, idx); sp = max(0.0, min(ff, C.pellet_impact_frame(idx)) - 515.0) * 0.055
            pel.rotation_euler = (sp * (1.0 + 0.15 * idx), sp * (0.6 - 0.12 * (idx % 3)), sp * 0.4)
            ps = 1.0 + 0.45 * SA.smoothstep(715.0, 760.0, ff)
            pel.scale = (ps, ps, ps)
            pel.keyframe_insert("location", frame=f); pel.keyframe_insert("rotation_euler", frame=f); pel.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(pel, interp="LINEAR", data_paths=(*lr, "scale"))


def build_hero_shotgun(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble SPAS-12 cutaway, solid dark-steel CNC barrel, ribbed fore-end, FCG, shell, wad & pellets."""
    sg_root = SH.make_empty("Hero_Shotgun_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk = _load_and_align_spas12(col, mats, sg_root)
    barrel, clamps, sight = _build_cutaway_steel_barrel_and_sight(col, mats, sg_root)
    shell = SH.build_shell_and_powder(col, mats, sg_root)
    fcg = hero_shotgun_trigger.build_trigger_and_fcg(col, mats, sg_root)
    wad = SH.build_articulated_wad(col, mats, sg_root)
    pellets, brand = SH.build_pellets_and_brand(col, mats, sg_root)
    _animate_hero(shell, wad, pellets)
    return {
        "root": sg_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "cutaway_barrel": barrel, "barrel_clamps": clamps, "front_sight": sight,
        "pellets": pellets, "engraving": brand, **shell, **fcg, **wad,
    }
