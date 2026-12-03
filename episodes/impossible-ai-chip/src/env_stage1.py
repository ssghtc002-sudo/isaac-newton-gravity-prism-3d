"""
env_stage1.py — Stage 1 Photoreal Maker Workbench, Pegboard & Calibrated Cinema Lighting
for `impossible-ai-chip` (`<= 320` lines, zero white clipping).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterator

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import cc0_assets as cc0
import chip_contract as C

STAGE1_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.BEATS["beat1"][0], C.BEATS["beat2"][1]),
    (C.BEATS["beat4"][0], C.BEATS["beat6"][1]),
)
_WARM_STUDIO_BG: tuple[float, float, float] = (0.078, 0.072, 0.064)
_DEJAVU_FONTS: tuple[str, ...] = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
)


def iter_action_fcurves(action: Any) -> Iterator[Any]:
    if action is None:
        return
    if getattr(action, "fcurves", None) is not None:
        try:
            yield from action.fcurves
            return
        except Exception:  # noqa: BLE001
            pass
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for cbag in getattr(strip, "channelbags", ()):
                yield from getattr(cbag, "fcurves", ())


def set_action_interpolation(id_block: Any, interp: str = "CONSTANT", prefix: str = "") -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in iter_action_fcurves(ad.action):
            if not prefix or fc.data_path.startswith(prefix):
                for kp in fc.keyframe_points:
                    kp.interpolation = interp


def link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def make_solid_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.45) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgba, metallic, rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def append_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    for f in faces:
        f.material_index, f.smooth = mat_idx, (bev > 0.0)
    if bev > 0.0 and edges:
        for f in bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True).get("faces", ()):
            f.material_index, f.smooth = mat_idx, True


def create_area_light(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 92.0) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "SQUARE", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    return link_obj(obj, col)


def keyframe_light_windows(light_obj: bpy.types.Object, on_energy: float, windows: tuple[tuple[int, int], ...]) -> None:
    ld = light_obj.data
    frames: set[int] = {1, C.TOTAL_FRAMES}
    for f0, f1 in windows:
        frames.update(f for f in (f0 - 1, f0, f1, f1 + 1) if 1 <= f <= C.TOTAL_FRAMES)
    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in windows)
        ld.energy = float(on_energy if is_on else 0.0)
        ld.keyframe_insert("energy", frame=f)
        light_obj.hide_render = light_obj.hide_viewport = not is_on
        light_obj.keyframe_insert("hide_render", frame=f)
        light_obj.keyframe_insert("hide_viewport", frame=f)
    set_action_interpolation(ld, "CONSTANT", "energy")
    set_action_interpolation(light_obj, "CONSTANT", "hide_")


def _mesh_obj(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    return link_obj(obj, col)


def _build_world_hdri() -> bpy.types.World:
    for aid in (C.ASSET_IDS.get("hdri_workshop", "aircraft_workshop_01"), C.ASSET_IDS.get("hdri_studio", "studio_small_09")):
        try:
            return cc0.apply_hdri_world(asset_id=aid, res="2k", strength=0.28, rot_z_deg=32.0, camera_bg_linear=_WARM_STUDIO_BG, camera_bg_strength=1.0)
        except Exception as exc:  # noqa: BLE001
            print(f"[env_stage1] HDRI {aid!r} fallback ({exc})", flush=True)
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("StudioWorkshopFallbackWorld")
    scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*_WARM_STUDIO_BG, 1.0), 0.28
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_bench_mat_wall_pegboard(
    col: bpy.types.Collection,
    desk_mat: bpy.types.Material,
    cut_mat: bpy.types.Material,
    wall_mat: bpy.types.Material,
    peg_mat: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    bm_d, top_t, leg_h = bmesh.new(), 0.045, C.DESK_TOP_Z - 0.045
    append_box(bm_d, (0.0, 0.0, 0.0), (1.80, 0.95, top_t), bev=0.003, segs=3)
    for lx in (-0.805, 0.805):
        for ly in (-0.385, 0.385):
            append_box(bm_d, (lx, ly, -top_t * 0.5 - leg_h * 0.5), (0.078, 0.078, leg_h), bev=0.002)
    for ay in (-0.385, 0.385):
        append_box(bm_d, (0.0, ay, -top_t * 0.5 - 0.034), (1.532, 0.034, 0.068), bev=0.002)
    desk_obj = _mesh_obj("Stage1_OakWorkbench", bm_d, [desk_mat], col, (0.0, 0.020, C.DESK_TOP_Z - top_t * 0.5))

    bm_c = bmesh.new()
    append_box(bm_c, (0.0, 0.0, 0.0), (0.96, 0.56, 0.004), bev=0.0012, segs=2)
    uv = bm_c.loops.layers.uv.verify()
    for f in bm_c.faces:
        for lp in f.loops:
            lp[uv].uv = ((lp.vert.co.x + 0.48) / 0.96, (lp.vert.co.y + 0.28) / 0.56)
    mat_obj = _mesh_obj("Stage1_SkyBlueCuttingMat", bm_c, [cut_mat], col, (0.0, 0.020, C.MAT_TOP_Z - 0.002))

    bm_w = bmesh.new()
    append_box(bm_w, (0.0, 0.510, 1.450), (5.60, 0.060, 2.90))
    wall_obj = _mesh_obj("Stage1_MintWorkshopWall", bm_w, [wall_mat], col)

    bm_f = bmesh.new()
    append_box(bm_f, (0.0, -0.80, -0.020), (5.60, 2.80, 0.040), mat_idx=0)
    append_box(bm_f, (0.0, 0.476, 0.876), (2.40, 0.010, 0.036), bev=0.0015, mat_idx=1)
    floor_obj = _mesh_obj("Stage1_WorkshopFloor", bm_f, [make_solid_mat("Mat_Env_WorkshopFloor", (0.095, 0.102, 0.110, 1.0), rough=0.72), desk_mat], col)

    bm_p = bmesh.new()
    append_box(bm_p, (0.0, 0.006, 0.0), (1.30, 0.012, 0.58), mat_idx=0)
    for sx in (-0.688, 0.688):
        append_box(bm_p, (sx, 0.009, 0.0), (0.075, 0.018, 0.68), bev=0.002, mat_idx=1)
    for sz in (-0.315, 0.315):
        append_box(bm_p, (0.0, 0.009, sz), (1.30, 0.018, 0.050), bev=0.002, mat_idx=1)
    for ir in range(14):
        for ic in range(32):
            px, pz = -0.589 + ic * 0.038, -0.247 + ir * 0.038
            hv = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=8, radius1=0.0033, radius2=0.0028, depth=0.002)["verts"]
            hset = set(hv)
            for v in hv:
                v.co = Vector((px + v.co.x, 0.0005 + v.co.z, pz + v.co.y))
            for f in bm_p.faces:
                if all(v in hset for v in f.verts):
                    f.material_index, f.smooth = 2, True
    peg_obj = _mesh_obj("Stage1_MaplePegboard", bm_p, [peg_mat, desk_mat, make_solid_mat("Mat_Env_PegHoleCavity", (0.015, 0.012, 0.010, 1.0), rough=0.90)], col, (0.0, C.PEGBOARD_Y, 1.300))
    return desk_obj, mat_obj, wall_obj, floor_obj, peg_obj


def _has_ancestor(obj: bpy.types.Object, anc: bpy.types.Object) -> bool:
    cur = obj.parent
    while cur:
        if cur == anc:
            return True
        cur = cur.parent
    return False


def _mount_pegboard_tools_and_hooks(col: bpy.types.Collection, steel_mat: bpy.types.Material) -> tuple[dict[str, bpy.types.Object], bpy.types.Object]:
    grip_mat = make_solid_mat("Mat_Env_ToolGrip", (0.58, 0.05, 0.04, 1.0), rough=0.44)
    specs = (
        ("ph_screwdrivers", "screwdrivers_02", "Stage1_PH_Screwdrivers", -0.415, 1.255, 0.215, -1.5, 0.044),
        ("ph_pliers", "tongue_groove_pliers", "Stage1_PH_Pliers", -0.145, 1.270, 0.225, 2.0, 0.038),
        ("ph_ratchet", "ratchet_wrench", "Stage1_PH_Ratchet", 0.155, 1.265, 0.240, -1.0, 0.028),
        ("ph_wrench", "combination_wrench", "Stage1_PH_Wrench", 0.425, 1.250, 0.205, 1.5, 0.000),
    )
    loaded: dict[str, bpy.types.Object] = {}
    bm_h = bmesh.new()
    for c_key, def_id, r_name, sx, sz, tgt_len, tilt, h_span in specs:
        aid = C.ASSET_IDS.get(c_key, def_id)
        try:
            root = cc0.load_polyhaven_model(aid, res="2k", root_name=r_name, collection=col, target_max_dim_m=None, ground_z0=False)
        except Exception as exc:  # noqa: BLE001
            print(f"[env_stage1] Tool {aid!r} fallback ({exc})", flush=True)
            root = link_obj(bpy.data.objects.new(r_name, None), col)
            bm_t = bmesh.new()
            append_box(bm_t, (0.0, 0.0, 0.045), (0.024, 0.014, 0.090), bev=0.004, mat_idx=1)
            append_box(bm_t, (0.0, 0.0, -0.055), (0.009, 0.006, 0.115), bev=0.002, mat_idx=0)
            _mesh_obj(f"{r_name}_Fallback", bm_t, [steel_mat, grip_mat], col).parent = root
        root.location, root.rotation_euler, root.scale = Vector((0, 0, 0)), Euler((0, 0, 0), "XYZ"), Vector((1, 1, 1))
        bpy.context.view_layer.update()
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and _has_ancestor(o, root)]
        if meshes:
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dims = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
            ti, mi, li = sorted((0, 1, 2), key=lambda i: dims[i])
            em, et, el = [Vector([1.0 if j == idx else 0.0 for j in range(3)]) for idx in (mi, ti, li)]
            if em.cross(et).dot(el) < 0.0:
                el = -el
            sc = tgt_len / max(dims[li], 1e-6)
            root.scale, root.rotation_euler = Vector((sc, sc, sc)), (Matrix.Rotation(math.radians(tilt), 3, "Y") @ Matrix((em, et, el))).to_euler("XYZ")
            bpy.context.view_layer.update()
            pts2 = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            w_min, w_max = Vector((min(p.x for p in pts2), min(p.y for p in pts2), min(p.z for p in pts2))), Vector((max(p.x for p in pts2), max(p.y for p in pts2), max(p.z for p in pts2)))
            cz = max(1.12 + 0.5 * (w_max.z - w_min.z), min(1.42 - 0.5 * (w_max.z - w_min.z), sz))
            root.location = Vector((sx - 0.5 * (w_min.x + w_max.x), (C.PEGBOARD_Y - 0.003) - w_max.y, cz - 0.5 * (w_min.z + w_max.z)))
            bpy.context.view_layer.update()
        loaded[c_key] = root
        for ox in ((-h_span * 0.5, h_span * 0.5) if h_span > 1e-4 else (0.0,)):
            append_box(bm_h, (sx + ox, 0.432, sz + tgt_len * 0.30), (0.004, 0.030, 0.004), bev=0.001)
            append_box(bm_h, (sx + ox, 0.418, sz + tgt_len * 0.30 + 0.006), (0.004, 0.004, 0.013), bev=0.001)
    return loaded, _mesh_obj("Stage1_PegboardSteelHooks", bm_h, [steel_mat], col)


def _build_screw_bin(col: bpy.types.Collection, bin_mat: bpy.types.Material, steel_mat: bpy.types.Material) -> dict[str, Any]:
    root = link_obj(bpy.data.objects.new("Stage1_ScrewBin_Root", None), col)
    root.location = Vector(C.SCREW_BIN_WORLD)
    w, d, h, wt, fh = 0.085, 0.060, 0.034, 0.0028, 0.0215
    bm_b = bmesh.new()
    append_box(bm_b, (0.0, 0.0, wt * 0.5), (w, d, wt), bev=0.0007, mat_idx=0)
    append_box(bm_b, (0.0, d * 0.5 - wt * 0.5, h * 0.5), (w, wt, h), bev=0.0008, mat_idx=0)
    append_box(bm_b, (0.0, -d * 0.5 + wt * 0.5, fh * 0.5), (w, wt, fh), bev=0.0008, mat_idx=0)
    for s in (-1.0, 1.0):
        append_box(bm_b, (s * (w * 0.5 - wt * 0.5), d * 0.19, h * 0.5), (wt, d * 0.62, h), bev=0.0008, mat_idx=0)
        append_box(bm_b, (s * (w * 0.5 - wt * 0.5), -d * 0.31, fh * 0.5), (wt, d * 0.38, fh), bev=0.0008, mat_idx=0)
    append_box(bm_b, (0.0, -d * 0.5 - 0.0002, fh * 0.52), (0.064, 0.0008, 0.0125), bev=0.0003, mat_idx=1)
    body = _mesh_obj("Stage1_ScrewBin_Body", bm_b, [bin_mat, make_solid_mat("Mat_Env_ScrewBin_Card", (0.018, 0.020, 0.024, 1.0), rough=0.52)], col)
    body.parent = root

    fc = bpy.data.curves.new("Stage1_ScrewBin_LabelFont", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.align_x, fc.align_y = "M2 SCREWS", 0.0068, 0.0004, 0.00007, "CENTER", "CENTER"
    for fp in _DEJAVU_FONTS:
        if Path(fp).is_file():
            fc.font = bpy.data.fonts.load(fp, check_existing=True)
            break
    fc.materials.append(make_solid_mat("Mat_Env_ScrewBin_Text", (0.86, 0.88, 0.90, 1.0), rough=0.34))
    lbl = link_obj(bpy.data.objects.new("Stage1_ScrewBin_LabelText", fc), col)
    lbl.parent, lbl.location, lbl.rotation_euler = root, Vector((0.0, -d * 0.5 - 0.0007, fh * 0.52)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ")

    bm_s = bmesh.new()
    for i in range(8):
        pos, rot = Vector((-0.024 + (i % 4) * 0.016, -0.010 + (i // 4) * 0.020, 0.0048)), Euler((1.48, 0.1 * (i - 3.5), 0.7 * i), "XYZ").to_matrix()
        for v in bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=12, radius1=0.0019, radius2=0.0016, depth=0.0014)["verts"]:
            v.co = rot @ (v.co + Vector((0, 0, 0.0028))) + pos
        for v in bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=10, radius1=0.0010, radius2=0.00095, depth=0.0055)["verts"]:
            v.co = rot @ (v.co + Vector((0, 0, -0.0006))) + pos
    for f in bm_s.faces:
        f.smooth = True
    screws = _mesh_obj("Stage1_ScrewBin_M2Screws", bm_s, [steel_mat], col)
    screws.parent = root
    return {"root": root, "body": body, "label": lbl, "screws": screws}


def build_stage1(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    world = _build_world_hdri()
    desk_mat = mats.get("desk_wood") or make_solid_mat("Mat_Env_DeskFallback", (0.28, 0.16, 0.08, 1.0), rough=0.42)
    cut_mat = mats.get("cutting_mat") or make_solid_mat("Mat_Env_CutMatFallback", (0.05, 0.25, 0.42, 1.0), rough=0.56)
    wall_mat = mats.get("mint_wall") or make_solid_mat("Mat_Env_MintWall", (0.355, 0.495, 0.445, 1.0), rough=0.84)
    peg_mat = mats.get("pegboard") or make_solid_mat("Mat_Env_MaplePegboard", (0.520, 0.375, 0.215, 1.0), rough=0.48)
    bin_mat = mats.get("screw_bin_yellow") or make_solid_mat("Mat_Env_BinYellow", (0.82, 0.485, 0.022, 1.0), rough=0.38)
    steel_mat = mats.get("anodized_silver") or make_solid_mat("Mat_Env_ChromeSteel", (0.82, 0.84, 0.87, 1.0), metallic=0.96, rough=0.16)

    desk_obj, mat_obj, wall_obj, floor_obj, peg_obj = _build_bench_mat_wall_pegboard(col, desk_mat, cut_mat, wall_mat, peg_mat)
    tools, hooks_obj = _mount_pegboard_tools_and_hooks(col, steel_mat)
    bin_info = _build_screw_bin(col, bin_mat, steel_mat)

    s1_key = create_area_light(col, "Stage1_OverheadDeskKey_3800K", (-0.25, -0.48, 1.65), (-0.06, 0.01, C.MAT_TOP_Z + 0.03), 18.0, (1.000, 0.825, 0.640), 0.65, 92.0)
    s1_fill = create_area_light(col, "Stage1_WorkshopWindowFill_6500K", (0.55, -0.58, 1.55), (0.04, 0.02, C.MAT_TOP_Z + 0.04), 9.5, (0.945, 0.978, 1.000), 0.90, 108.0)
    s1_rim = create_area_light(col, "Stage1_SpecularRimKicker_5400K", (0.0, 0.36, 1.48), (0.0, -0.02, C.MAT_TOP_Z + 0.04), 11.0, (1.000, 0.968, 0.920), 0.55, 88.0)
    keyframe_light_windows(s1_key, 18.0, STAGE1_WINDOWS)
    keyframe_light_windows(s1_fill, 9.5, STAGE1_WINDOWS)
    keyframe_light_windows(s1_rim, 11.0, STAGE1_WINDOWS)

    return {
        "world": world, "desk": desk_obj, "cutting_mat": mat_obj, "rear_wall": wall_obj,
        "floor": floor_obj, "pegboard": peg_obj, "pegboard_hooks": hooks_obj, "tools": tools,
        "screw_bin": bin_info, "lights": {"desk_key": s1_key, "window_fill": s1_fill, "rim_kicker": s1_rim},
    }
