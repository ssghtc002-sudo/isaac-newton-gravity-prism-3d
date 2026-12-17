"""hero_bunker_gbu28.py — Mk-82 Surface Bomb, B-2 Silhouette, Forged GBU-28 & Smart HTVSF Cutaway (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import cc0_assets as cc0
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
CUT_OPEN_F = int(C.EV["casing_cutaway_open"])        # 290
CUT_DOOR_HIDE_F = CUT_OPEN_F + 21                    # 311 (QA f=318 clean open cutaway)
CUT_DOOR_CLOSE_START_F = 1612                        # QA f=1605 wide-open blazing amber LED
CUT_SEALED_F = 1629                                  # 100% sealed before bgm_silence_start=1632
DETONATE_HIDE_F = int(C.EV["vault_detonation"]) + 4  # 1654


def _link_bm(
    name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool | None = True,
    flat_mat_idx: int | None = None, bevel_m: float = 0.0, edge_split_deg: float | None = None,
) -> Any:
    """Finalize bmesh -> Blender mesh (`materials.append` BEFORE `bm.to_mesh`, Blender 5.3 rule)."""
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth is not None:
        for p in me.polygons:
            p.use_smooth = bool(smooth) and (flat_mat_idx is None or p.material_index != flat_mat_idx)
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if bevel_m > 1e-5:
        bv = obj.modifiers.new("CNC_Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel_m, 3, "ANGLE"
        bv.angle_limit, bv.use_clamp_overlap = math.radians(38.0), True
    if edge_split_deg is not None:
        es = obj.modifiers.new("CNC_EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle, es.use_edge_sharp = True, math.radians(edge_split_deg), True
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _iter_tree(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop(); out.append(cur); stack.extend(cur.children)
    return out


def _key_vis_tree(root: Any, windows: tuple[tuple[int, int], ...]) -> None:
    for obj in _iter_tree(root):
        SA.keyframe_visibility(obj, windows, total_frames=C.TOTAL_FRAMES)


def _assign_mat(obj: Any, mat: Any) -> None:
    """Override all material slots on an imported GLB mesh in-place (Blender 5.3 safe, zero clear())."""
    if obj.type != "MESH" or obj.data is None or mat is None: return
    me = obj.data
    if len(me.materials) == 0: me.materials.append(mat)
    else:
        for i in range(len(me.materials)): me.materials[i] = mat


def _set_mat_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...], interp: str = "BEZIER") -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None: return
    node = mat.node_tree.nodes.get(node_name)
    if node is None: return
    sock = node.outputs[0]
    for f, val in keys:
        sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(f))
    SA.set_fcurve_interp(mat.node_tree, interp=interp)


def _add_lathe_arc(
    bm: Any, profile_zr: list[tuple[float, float]], segs: int, a0: float, a1: float,
    *, outer_idx: int = 0, cut_idx: int = 1, closed_loop: bool = False,
) -> None:
    """Revolve a closed 2D `(z, r)` cross-section around Z from `a0` to `a1` with CNC-milled end caps."""
    n_p, n_steps = len(profile_zr), segs if closed_loop else segs + 1
    rings = [
        [bm.verts.new((r * math.cos(a0 + (a1 - a0) * (si / float(segs))), r * math.sin(a0 + (a1 - a0) * (si / float(segs))), z)) for z, r in profile_zr]
        for si in range(n_steps)
    ]
    for si in range(segs):
        r0, r1 = rings[si], rings[(si + 1) % n_steps]
        for pi in range(n_p):
            pj = (pi + 1) % n_p
            try:
                f = bm.faces.new((r0[pi], r1[pi], r1[pj], r0[pj]))
                f.material_index, f.smooth = outer_idx, True
            except ValueError:
                pass
    if not closed_loop:
        cap_faces = []
        for cap_verts in (rings[0], list(reversed(rings[-1]))):
            try:
                cf = bm.faces.new(cap_verts)
                cf.material_index, cf.smooth = cut_idx, False
                cap_faces.append(cf)
            except ValueError:
                pass
        if cap_faces:
            tri = bmesh.ops.triangulate(bm, faces=cap_faces)
            for tf in tri["faces"]:
                tf.material_index, tf.smooth = cut_idx, False


def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, bevel: float = 0.0012) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=res["verts"])
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        bmesh.ops.bevel(bm, geom=list({e for v in res["verts"] for e in v.link_edges}), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)


def _build_mk82_bomb(col: Any, mats: dict[str, Any]) -> Any:
    """Beat 1A thin-skin Mk-82 500-lb bomb striking (-2.20, 0.0, 0.15) with surface detonation leaving roof unscathed."""
    glb = ASSETS_DIR / "normal_mk82_bomb.glb"
    if glb.is_file():
        root = cc0.import_3d_asset(glb, root_name="Hero_MK82_Bomb", collection=col, ground_z0=True)
        for o in _iter_tree(root):
            if o.type == "MESH" and o.data is not None:
                nm = o.name.lower()
                _assign_mat(o, mats["mk82_tail_steel"] if ("tail" in nm or "fuze" in nm or "fin" in nm) else mats["mk82_olive_paint"])
    else:
        bm = bmesh.new()
        _add_lathe_arc(bm, [(0.0, 0.008), (0.55, 0.14), (1.30, 0.14), (2.20, 0.08), (2.20, 0.01)], 32, 0.0, 2.0 * math.pi, closed_loop=True)
        root = _link_bm("Hero_MK82_Bomb", bm, [mats["mk82_olive_paint"]], col)

    f_imp = int(C.EV["normal_roof_explode"])
    for fi in sorted(set(list(range(1, f_imp + 1, 3)) + [1, f_imp - 2, f_imp - 1, f_imp])):
        root.location = Vector(C.normal_bomb_state(float(fi))["pos"])
        root.rotation_euler = Euler((0.0, math.radians(-3.5), 0.0), "XYZ")
        root.keyframe_insert("location", frame=fi); root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(root, interp="BEZIER", data_paths=("location", "rotation_euler"))
    _key_vis_tree(root, ((1, f_imp),))
    return root


def _build_b2_bomber(col: Any, mats: dict[str, Any]) -> Any | None:
    """Beat 1B B-2 Spirit stealth bomber overhead drop silhouette (clears frame by f=282, ZERO f=318 top-edge clip)."""
    glb = ASSETS_DIR / "b2_stealth_bomber.glb"
    if not glb.is_file(): return None
    root = cc0.import_3d_asset(glb, root_name="Hero_B2_Stealth_Bomber", collection=col, ground_z0=True)
    for o in _iter_tree(root): _assign_mat(o, mats["b2_ram_composite"])
    root.scale = (0.34, 0.34, 0.34)
    for fi, x, z, bank in ((211, -7.5, 42.5, -6.0), (248, 5.5, 44.8, -2.5), (282, 22.0, 48.0, 2.0)):
        root.location = Vector((x, 26.5, z))
        root.rotation_euler = Euler((math.radians(bank), math.radians(4.5), math.radians(90.0)), "XYZ")
        root.keyframe_insert("location", frame=fi); root.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(root, interp="BEZIER", data_paths=("location", "rotation_euler"))
    _key_vis_tree(root, ((211, 282),))
    return root


def _build_curved_stencil(col: Any, parent: Any, mat: Any) -> Any:
    """Physical NON-EMISSIVE upright `'GBU-28 // GOYAL S MO'` stencil cylindrically wrapped onto R=0.1866m."""
    cu = bpy.data.curves.new("Hero_GBU28_Stencil_Curve", type="FONT")
    cu.body, cu.size, cu.space_line = "GBU-28 //\nGOYAL S MO", 0.044, 1.15
    cu.align_x, cu.align_y, cu.extrude, cu.bevel_depth, cu.resolution_u = "CENTER", "CENTER", 0.0011, 0.00018, 6
    tmp = bpy.data.objects.new("Hero_GBU28_Stencil_Tmp", cu); col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = "Hero_GBU28_Stencil"; me.materials.append(mat)
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(cu, do_unlink=True)

    r_wrap, z_ctr = C.BOMB_RADIUS_M + 0.0026, C.BRAND_LOCAL_OFFSET[2]
    yaw_bias = math.radians(-4.5)
    for v in me.vertices:
        ang, rad = (v.co.x / r_wrap) + yaw_bias, r_wrap + v.co.z
        v.co = Vector((rad * math.sin(ang), -rad * math.cos(ang), z_ctr + v.co.y))
    me.update()
    obj = bpy.data.objects.new("Hero_GBU28_Stencil", me); obj.parent = parent; col.objects.link(obj)
    SA.keyframe_visibility(obj, ((211, DETONATE_HIDE_F - 1),), total_frames=C.TOTAL_FRAMES)
    return obj


import hero_bunker_htvsf as HT


def _build_glb_exterior(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import real sculpted 54K-tri `gbu28_bunker_buster.glb` exterior; hide seeker bobble at cutaway open, keep dark anodized fins."""
    glb = ASSETS_DIR / "gbu28_bunker_buster.glb"
    closed_parts, persist_parts = [], []
    if not glb.is_file():
        return {"root": None, "closed": closed_parts, "persist": persist_parts}
    ext = cc0.import_3d_asset(glb, root_name="Hero_GBU28_GLB_Exterior", collection=col, ground_z0=True)
    ext.parent, ext.scale = parent, (0.84, 0.84, 1.0)
    seeker_names = {"GBU_Seeker_Lens", "GBU_Seeker_Head", "GBU_Seeker_Collar", "GBU_Seeker_Vanes"}
    tail_persist = {"GBU_Cruciform_Tail_Fins", "GBU_Tail_Ring"}
    for o in _iter_tree(ext):
        if o.type != "MESH" or o.data is None: continue
        nm = o.name
        if "Lens" in nm or "Window" in nm: _assign_mat(o, mats["gbu_seeker_optics"])
        elif "Tail_Ring" in nm or "Guidance_Collar" in nm: _assign_mat(o, mats.get("gbu_bulkhead_collar") or mats["gbu_nose_steel"])
        elif "Nose" in nm or "Seeker_Head" in nm or "Seeker_Collar" in nm: _assign_mat(o, mats["gbu_nose_steel"])
        elif "Tail" in nm or "Fin" in nm or "Vanes" in nm or "Lug" in nm: _assign_mat(o, mats["gbu_tail_steel"])
        else: _assign_mat(o, mats["gbu_forged_steel"])
        if "Cruciform_Tail_Fins" in nm:
            o.scale = (0.74, 0.74, 1.0)
            bv = o.modifiers.new("Fin_RimBevel", "BEVEL")
            bv.width, bv.segments, bv.limit_method = 0.0065, 3, "ANGLE"
            bv.angle_limit, bv.use_clamp_overlap = math.radians(34.0), True
        if any(p in nm for p in seeker_names):
            # Hide tiny protruding seeker bobble once cutaway opens (f=290) so sharp ogive penetrator nose reads cleanly in 0318!
            closed_parts.append(o)
            SA.keyframe_visibility(o, ((211, CUT_OPEN_F - 1),), total_frames=C.TOTAL_FRAMES)
        elif any(p in nm for p in tail_persist):
            persist_parts.append(o)
            SA.keyframe_visibility(o, ((211, DETONATE_HIDE_F - 1),), total_frames=C.TOTAL_FRAMES)
        else:
            closed_parts.append(o)
            SA.keyframe_visibility(o, ((211, CUT_OPEN_F - 1), (CUT_SEALED_F, DETONATE_HIDE_F - 1)), total_frames=C.TOTAL_FRAMES)
    return {"root": ext, "closed": closed_parts, "persist": persist_parts}


def _build_cutaway_shell_and_fill(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """48-seg 242-deg forged steel penetrator with razor-sharp tangent-ogive nose tip, brushed CNC cut face & brass booster."""
    ro, ri = C.BOMB_RADIUS_M, C.BOMB_RADIUS_M - C.SIDE_WALL_THICK_M
    a0, a1 = -0.54, math.pi + 0.54
    cnc_kw = {"flat_mat_idx": 1, "bevel_m": 0.0030, "edge_split_deg": 38.0}

    bm_n = bmesh.new()
    # True sharp forged 4340 artillery-steel tangent-ogive penetrator tip starting at z=0.000, r=0.0022 (ZERO blunt rectangle chop!)
    nose_prof = [
        (0.000, 0.0022), (0.024, 0.0125), (0.060, 0.0295), (0.112, 0.0525), (0.178, 0.0785),
        (0.256, 0.1055), (0.348, 0.1310), (0.448, 0.1515), (0.540, 0.1650), (0.640, 0.1745),
        (0.760, 0.1810), (0.922, ro), (0.926, 0.197), (0.976, 0.197), (0.980, ro),
    ]
    HT.add_solid_nose_half(bm_n, nose_prof, 0.540, ri, 48, a0=a0, a1=a1)
    cut_nose = _link_bm("Hero_GBU28_CutNose", bm_n, [mats["gbu_nose_steel"], mats["gbu_cnc_nose_cut"]], col, parent=parent, **cnc_kw)

    bm_c = bmesh.new()
    up_prof = [(0.9808, ro), (0.988, 0.197), (1.030, 0.197), (1.036, ro), (1.168, ro), (1.174, 0.192), (1.214, 0.192), (1.220, ro), (1.320, ro), (1.320, ri), (0.9808, ri)]
    _add_lathe_arc(bm_c, up_prof, 48, a0, a1)
    band_prof = [(1.3208, ro), (1.328, 0.193), (1.356, 0.193), (1.362, ro), (1.738, ro), (1.744, 0.193), (1.772, 0.193), (1.776, ro), (1.776, ri), (1.3208, ri)]
    _add_lathe_arc(bm_c, band_prof, 48, 0.0, 2.0 * math.pi, outer_idx=2, closed_loop=True)
    lo_prof = [
        (1.7768, ro), (1.958, ro), (1.964, 0.193), (2.002, 0.193), (2.008, ro),
        (2.318, ro), (2.324, 0.193), (2.362, 0.193), (2.368, ro),
        (2.678, ro), (2.684, 0.193), (2.722, 0.193), (2.728, ro),
        (2.974, ro), (2.978, 0.197), (3.028, 0.197), (3.032, ro), (3.032, ri), (1.7768, ri),
    ]
    _add_lathe_arc(bm_c, lo_prof, 48, a0, a1)
    cut_casing = _link_bm("Hero_GBU28_CutCasing", bm_c, [mats["gbu_forged_steel"], mats["gbu_cnc_cutaway"], mats["gbu_stencil_band"]], col, parent=parent, **cnc_kw)

    bm_t = bmesh.new()
    tail_prof = [
        (3.033, 0.156), (3.044, 0.168), (3.084, 0.168), (3.090, 0.156),
        (3.375, 0.152), (3.382, 0.160), (3.418, 0.160), (3.425, 0.151),
        (3.710, 0.148), (3.716, 0.158), (3.756, 0.158), (3.760, 0.146), (3.760, 0.112), (3.033, 0.112),
    ]
    _add_lathe_arc(bm_t, tail_prof, 48, -0.40, math.pi + 0.40)
    cut_tail = _link_bm("Hero_GBU28_CutTailBay", bm_t, [mats["gbu_tail_steel"], mats["gbu_cnc_cutaway"]], col, parent=parent, **cnc_kw)

    bm_e = bmesh.new()
    HT.add_solid_half_cyl(bm_e, 0.5415, 2.978, 0.1165, y_off=0.002, segs=48)
    pbxn = _link_bm("Hero_GBU28_PBXN109", bm_e, [mats["pbxn109_explosive"], mats["apron_expansion_joint"], mats["gbu_brass_ring"]], col, parent=parent, smooth=None, edge_split_deg=38.0)

    bm_d = bmesh.new()
    da0, da1 = math.pi + 0.58, 2.0 * math.pi - 0.58
    _add_lathe_arc(bm_d, [(0.160, 0.046), (0.440, 0.138), (0.640, 0.172), (0.926, 0.197), (1.030, 0.197), (1.036, ro), (1.318, ro), (1.318, ri + 0.002), (0.540, ri + 0.002), (0.160, 0.012)], 32, da0, da1)
    _add_lathe_arc(bm_d, [(1.782, ro), (2.976, ro), (2.980, 0.197), (3.028, 0.197), (3.030, ro), (3.030, ri + 0.002), (1.782, ri + 0.002)], 32, da0, da1)
    _add_lathe_arc(bm_d, [(3.042, 0.166), (3.758, 0.154), (3.758, 0.116), (3.042, 0.116)], 32, math.pi + 0.44, 2.0 * math.pi - 0.44)
    door = _link_bm("Hero_GBU28_CutawayDoor", bm_d, [mats["gbu_forged_steel"], mats["gbu_cnc_cutaway"]], col, parent=parent, **cnc_kw)

    for obj in (cut_nose, cut_casing, cut_tail, pbxn):
        SA.keyframe_visibility(obj, ((CUT_OPEN_F, CUT_SEALED_F - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(door, ((CUT_OPEN_F, CUT_DOOR_HIDE_F - 1), (CUT_DOOR_CLOSE_START_F, CUT_SEALED_F - 1)), total_frames=C.TOTAL_FRAMES)
    for f, dx in ((CUT_OPEN_F, 0.0), (CUT_DOOR_HIDE_F - 1, -0.34), (CUT_DOOR_CLOSE_START_F, -0.34), (CUT_SEALED_F - 1, 0.0)):
        door.location = Vector((dx, 0.0, 0.0)); door.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(door, interp="BEZIER", data_paths=("location",))
    SA.set_fcurve_interp(door, interp="CONSTANT", frames=(CUT_DOOR_HIDE_F - 1,), data_paths=("location",))
    hw = HT.build_gbu28_machined_hardware(col, parent, mats, cut_open_f=CUT_OPEN_F, cut_sealed_f=CUT_SEALED_F, link_bm=_link_bm, add_box=_add_box)
    return {"cut_nose": cut_nose, "cut_casing": cut_casing, "cut_tail": cut_tail, "pbxn109": pbxn, "door": door, "hardware": hw}


def _animate_gbu28_trajectory(gbu_root: Any, mats: dict[str, Any]) -> None:
    """Animate `gbu_root` along `bunker_contract.gbu28_penetrator_state` & key molten red-amber nose + cutaway heat."""
    dense = ((210, 220), (450, 466), (550, 565), (920, 932), (1290, 1418), (1568, 1656))
    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense):
        gbu_root.location = Vector(C.gbu28_penetrator_state(float(fi))["nose_pos"])
        gbu_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(gbu_root, interp="BEZIER", data_paths=("location",))
    SA.set_fcurve_interp(gbu_root, interp="CONSTANT", frames=C.HARD_CUT_PRE_FRAMES, data_paths=("location",))
    heat_keys = (
        (1, 0.0), (452, 0.0), (468, 5.2), (520, 7.6), (565, 8.2),
        (820, 4.8), (922, 3.0), (960, 2.6), (1315, 6.4), (1332, 3.2), (1360, 2.4),
        (1373, 6.8), (1390, 2.8), (1605, 0.90), (1654, 0.0),
    )
    _set_mat_val(mats["gbu_nose_steel"], "Nose_Heat_Glow", heat_keys)
    _set_mat_val(mats["gbu_cnc_nose_cut"], "Nose_Heat_Glow", heat_keys)


def build_hero_gbu28(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mk-82 surface bomb, B-2 drop silhouette, high-detail machined GBU-28 & smart HTVSF cutaway."""
    gbu_root, fuze_root = local_roots["gbu28"], local_roots["fuze"]
    fuze_root.parent, fuze_root.location = gbu_root, Vector((0.0, 0.0, float(C.TAIL_FUZE_LOCAL_Z)))
    mk82, b2 = _build_mk82_bomb(col, mats), _build_b2_bomber(col, mats)
    glb_ext, stencil = _build_glb_exterior(col, gbu_root, mats), _build_curved_stencil(col, gbu_root, mats["gbu_stencil_mark"])
    cutaway = _build_cutaway_shell_and_fill(col, gbu_root, mats)
    htvsf = HT.build_htvsf_electronics(
        col, fuze_root, mats, cut_open_f=CUT_OPEN_F, cut_sealed_f=CUT_SEALED_F,
        link_bm=_link_bm, add_box=_add_box, set_mat_val=_set_mat_val,
    )
    _animate_gbu28_trajectory(gbu_root, mats)
    print("[Hero_GBU28] Mk-82 + B-2 + 48-seg Machined GBU-28 (Flanges/Bolts/Lugs/Canards/Seeker) + HTVSF Micro-Detail built.", flush=True)
    return {"gbu_root": gbu_root, "fuze_root": fuze_root, "mk82": mk82, "b2": b2, "glb_ext": glb_ext, "stencil": stencil, "cutaway": cutaway, "htvsf": htvsf}
