"""
prd_env.py — Mode D Nocturnal Optical Polariscope Studio & Stage 2 Quench Bench
for `prince-ruperts-drop` (`<= 330` lines, Blender 5.3.0 Cycles AgX).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import prd_contract as C  # Ensures shared studio `src/` is on `sys.path`
import cc0_assets as cc0
import studio_animation as sa

STAGE1_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["B1"], (C.BEATS["B3"][0], C.BEATS["B6"][1]))
STAGE2_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["B2"],)
POLARISCOPE_WINDOWS: tuple[tuple[int, int], ...] = (C.SUBSHOTS["3A"], C.SUBSHOTS["4A"])
TORCH_FLAME_WINDOWS: tuple[tuple[int, int], ...] = (C.SUBSHOTS["2A"],)
_CAM_BG_LINEAR: tuple[float, float, float] = (0.008, 0.012, 0.022)


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _mesh_obj(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append material slots BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    return _link_obj(obj, col)


def _make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.45, trans: float = 0.0, ior: float = 1.45, emit: tuple[float, float, float, float] | None = None, emit_str: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = rgba, metallic
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = rough, ior
    if trans > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = trans
    if emit is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = emit, emit_str
    if trans > 0.5 or emit_str > 0.5:
        lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _append_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            vset.update(bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True).get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _append_cone(bm: bmesh.types.BMesh, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 28, cap_ends: bool = True, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xform = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=cap_ends, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xform @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _append_ring_x(bm: bmesh.types.BMesh, cx: float, cy: float, cz: float, r_in: float, r_out: float, width_x: float, segs: int = 36, mat_idx: int = 0) -> None:
    hx = 0.5 * width_x
    rings = [
        [bm.verts.new((cx + ox, cy + rad * math.cos(2.0 * math.pi * i / segs), cz + rad * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
        for ox, rad in ((-hx, r_in), (hx, r_in), (hx, r_out), (-hx, r_out))
    ]
    for k in range(4):
        ra, rb = rings[k], rings[(k + 1) % 4]
        for i in range(segs):
            ni = (i + 1) % segs
            face = bm.faces.new((ra[i], ra[ni], rb[ni], rb[i]))
            face.material_index, face.smooth = mat_idx, True


def create_area_light(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 65.0) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "SQUARE", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location, obj.rotation_euler = Vector(loc), d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    obj.visible_camera = False
    return _link_obj(obj, col)


def create_point_light(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], energy: float, color: tuple[float, float, float], radius: float = 0.016) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    obj = bpy.data.objects.new(name, ld)
    obj.location, obj.visible_camera = Vector(loc), False
    return _link_obj(obj, col)


def keyframe_light_windows(light_obj: bpy.types.Object, on_energy: float, windows: tuple[tuple[int, int], ...]) -> None:
    ld, frames = light_obj.data, {1, C.TOTAL_FRAMES}
    for f0, f1 in windows:
        frames.update(f for f in (f0 - 1, f0, f1, f1 + 1) if 1 <= f <= C.TOTAL_FRAMES)
    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in windows)
        ld.energy, light_obj.hide_render, light_obj.hide_viewport = float(on_energy if is_on else 0.0), not is_on, not is_on
        ld.keyframe_insert("energy", frame=f)
        light_obj.keyframe_insert("hide_render", frame=f)
        light_obj.keyframe_insert("hide_viewport", frame=f)
    sa.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    sa.set_fcurve_interp(light_obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))


def _build_world_hdri() -> bpy.types.World:
    hdri_id = C.ASSET_IDS.get("hdri") or C.ASSET_IDS.get("hdri_studio", "studio_small_09")
    try:
        return cc0.apply_hdri_world(hdri_id, res="2k", strength=0.72, rot_z_deg=25.0, camera_bg_linear=_CAM_BG_LINEAR, camera_bg_strength=1.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[prd_env] HDRI {hdri_id!r} offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("PRD_NocturnalFallbackWorld")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*_CAM_BG_LINEAR, 1.0), 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_bench_and_backdrop(col: bpy.types.Collection, prefix: str, sx: float, cyc_top_z: float, slate_mat: bpy.types.Material, cyc_mat: bpy.types.Material) -> tuple[bpy.types.Object, bpy.types.Object]:
    bm_b = bmesh.new()
    _append_box(bm_b, (sx, 0.05, -0.02), (1.50, 1.00, 0.04), bev=0.003, segs=3)
    bench = _mesh_obj(f"{prefix}_SlateBench", bm_b, [slate_mat], col)
    cyc_h = cyc_top_z + 0.04
    bm_c = bmesh.new()
    _append_box(bm_c, (sx, 0.53, -0.04 + 0.5 * cyc_h), (2.20, 0.02, cyc_h), bev=0.002, segs=2)
    backdrop = _mesh_obj(f"{prefix}_RearCyclorama", bm_c, [cyc_mat], col)
    return bench, backdrop


def _build_stage1(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    slate_mat = mats.get("slate_bench") or _make_mat("Mat_PRD_SlateFallback", (0.025, 0.028, 0.036, 1.0), rough=0.46)
    steel_mat = mats.get("steel_clamp") or _make_mat("Mat_PRD_SteelFallback", (0.76, 0.78, 0.82, 1.0), metallic=0.95, rough=0.22)
    cyc_mat = mats.get("backdrop_slate") or _make_mat("Mat_PRD_BackdropSlate", (0.010, 0.014, 0.022, 1.0), metallic=0.06, rough=0.88)
    rubber_mat = mats.get("clamp_rubber") or _make_mat("Mat_PRD_ClampRubber", (0.016, 0.018, 0.022, 1.0), rough=0.76)

    bench, backdrop = _build_bench_and_backdrop(col, "Stage1", C.STAGE1_ORIGIN[0], 0.75, slate_mat, cyc_mat)

    # Machined stainless optical lab rail + precision tick-marks along front lip
    bm_r = bmesh.new()
    _append_box(bm_r, (0.0, 0.0, 0.006), (0.92, 0.056, 0.012), bev=0.0014, segs=2, mat_idx=0)
    _append_box(bm_r, (0.0, 0.0, 0.013), (0.92, 0.036, 0.003), bev=0.0006, segs=2, mat_idx=0)
    for idx in range(-16, 17):
        major = (idx % 4 == 0)
        _append_box(bm_r, (idx * 0.025, -0.023, 0.0124), (0.0012 if major else 0.0008, 0.008 if major else 0.005, 0.0008), mat_idx=1)
    rail = _mesh_obj("Stage1_OpticalLabRail", bm_r, [steel_mat, rubber_mat], col)

    # Precision mid-neck clamp stand at X=+0.055 (leaves head [-0.105..-0.030] & tail [+0.110..+0.215] 100% open)
    r_neck = C.drop_profile_radius((C.CLAMP_X - C.DROP_NOSE_X) / C.DROP_LENGTH)
    cx, cz = C.CLAMP_X, C.DROP_CENTER[2]
    bm_c = bmesh.new()
    _append_box(bm_c, (cx, 0.0, 0.021), (0.034, 0.068, 0.015), bev=0.0015, segs=2, mat_idx=0)
    _append_cone(bm_c, (cx, 0.034, 0.021), (cx, 0.048, 0.021), 0.0055, 0.0055, segs=18, mat_idx=0)
    _append_cone(bm_c, (cx, 0.0, 0.028), (cx, 0.0, 0.044), 0.0095, 0.0085, segs=24, mat_idx=0)
    _append_cone(bm_c, (cx, 0.0, 0.044), (cx, 0.0, cz - r_neck - 0.0038), 0.0052, 0.0046, segs=24, mat_idx=0)
    _append_ring_x(bm_c, cx, 0.0, cz, r_neck + 0.0022, r_neck + 0.0056, 0.014, segs=36, mat_idx=0)
    _append_ring_x(bm_c, cx, 0.0, cz, r_neck + 0.0003, r_neck + 0.0023, 0.015, segs=36, mat_idx=1)
    _append_box(bm_c, (cx, 0.0, cz + r_neck + 0.0072), (0.011, 0.007, 0.0055), bev=0.0007, segs=2, mat_idx=0)
    clamp = _mesh_obj("Stage1_MidNeckClampStand", bm_c, [steel_mat, rubber_mat], col)
    return {"bench": bench, "backdrop": backdrop, "rail": rail, "clamp": clamp}


def _has_ancestor(obj: bpy.types.Object, anc: bpy.types.Object) -> bool:
    cur = obj.parent
    while cur is not None:
        if cur == anc:
            return True
        cur = cur.parent
    return False


def _build_stage2(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    sx = C.STAGE2_ORIGIN[0]
    slate_mat = mats.get("slate_bench") or _make_mat("Mat_PRD_SlateFallback", (0.025, 0.028, 0.036, 1.0), rough=0.46)
    cyc_mat = mats.get("backdrop_slate") or _make_mat("Mat_PRD_BackdropSlate", (0.010, 0.014, 0.022, 1.0), metallic=0.06, rough=0.88)
    water_mat = mats.get("cold_water") or _make_mat("Mat_PRD_ColdWaterFallback", (0.68, 0.90, 1.00, 1.0), rough=0.02, trans=0.98, ior=1.333)
    meniscus_mat = mats.get("water_meniscus") or _make_mat("Mat_PRD_CausticMeniscus", (0.28, 0.78, 1.00, 1.0), rough=0.04, trans=0.85, ior=1.333, emit=(0.14, 0.68, 1.00, 1.0), emit_str=1.6)
    flame_mat = mats.get("torch_flame") or _make_mat("Mat_PRD_TorchFlameFallback", (0.25, 0.68, 1.00, 1.0), rough=0.20, trans=0.72, emit=(0.24, 0.62, 1.00, 1.0), emit_str=9.0)
    quartz_mat = mats.get("quartz_rod") or _make_mat("Mat_PRD_QuartzRod", (0.94, 0.96, 1.00, 1.0), rough=0.14, trans=0.86, ior=1.46)

    bench, backdrop = _build_bench_and_backdrop(col, "Stage2", sx, 0.78, slate_mat, cyc_mat)

    # Real Blendkit Lab Beaker (with sleek thin-walled glass fallback)
    beaker_id = C.ASSET_IDS.get("beaker") or C.ASSET_IDS.get("blendkit_beaker", "9c18c6cf-7adb-4a8b-8bd2-401895aa4c3d")
    water_r = 0.064
    try:
        beaker = cc0.load_blendkit_model(beaker_id, root_name="Stage2_LabBeaker", collection=col, target_max_dim_m=0.24, ground_z0=True)
        beaker.location = Vector((sx, 0.0, 0.0))
        bpy.context.view_layer.update()
        b_meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and _has_ancestor(o, beaker)]
        if b_meshes:
            pts = [m.matrix_world @ Vector(c) for m in b_meshes for c in m.bound_box]
            water_r = sa.clamp(0.41 * min(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts)), 0.042, 0.068)
    except Exception as exc:  # noqa: BLE001
        print(f"[prd_env] Beaker Blendkit fallback ({exc})", flush=True)
        glass_mat = mats.get("beaker_glass") or _make_mat("Mat_PRD_BeakerGlass", (0.94, 0.98, 1.00, 1.0), rough=0.03, trans=0.98, ior=1.47)
        bm_bk = bmesh.new()
        _append_cone(bm_bk, (0.0, 0.0, 0.0), (0.0, 0.0, 0.005), 0.070, 0.070, segs=40, cap_ends=True)
        _append_cone(bm_bk, (0.0, 0.0, 0.005), (0.0, 0.0, 0.236), 0.070, 0.071, segs=40, cap_ends=False)
        _append_cone(bm_bk, (0.0, 0.0, 0.236), (0.0, 0.0, 0.240), 0.071, 0.074, segs=40, cap_ends=False)
        beaker = _mesh_obj("Stage2_LabBeaker_Fallback", bm_bk, [glass_mat], col, (sx, 0.0, 0.0))
        beaker.visible_shadow = False

    # Crystal cold water cylinder (Z=0.006..0.195) + glowing sapphire caustic meniscus at Z=0.195
    bm_w, bm_m = bmesh.new(), bmesh.new()
    _append_cone(bm_w, (sx, 0.0, 0.006), (sx, 0.0, 0.195), water_r, water_r, segs=40, cap_ends=True)
    water = _mesh_obj("Stage2_ColdWaterVolume", bm_w, [water_mat], col)
    _append_cone(bm_m, (sx, 0.0, 0.1945), (sx, 0.0, 0.1958), water_r * 0.99, water_r * 0.96, segs=40, cap_ends=True)
    meniscus = _mesh_obj("Stage2_CausticMeniscus", bm_m, [meniscus_mat], col)
    water.visible_shadow = meniscus.visible_shadow = False

    # Real Blendkit Brass Blowtorch at (39.82, 0.02, 0.305) aimed toward (40.0, 0.0, 0.30)
    torch_id = C.ASSET_IDS.get("blowtorch") or C.ASSET_IDS.get("blendkit_blowtorch", "1caec4c8-f008-4db1-9b0f-ae150a7bd8b4")
    torch_pos, torch_tgt = Vector((39.82, 0.02, 0.305)), Vector((sx, 0.0, 0.30))
    aim_dir = (torch_tgt - torch_pos).normalized()
    yaw_eul = Euler((0.0, 0.0, math.atan2(aim_dir.y, aim_dir.x)), "XYZ")
    try:
        blowtorch = cc0.load_blendkit_model(torch_id, root_name="Stage2_BrassBlowtorch", collection=col, target_max_dim_m=0.28, ground_z0=False)
        blowtorch.location, blowtorch.rotation_euler = torch_pos, yaw_eul
    except Exception as exc:  # noqa: BLE001
        print(f"[prd_env] Blowtorch Blendkit fallback ({exc})", flush=True)
        brass_mat = _make_mat("Mat_PRD_BrassNozzle", (0.86, 0.66, 0.28, 1.0), metallic=0.96, rough=0.24)
        bm_t = bmesh.new()
        _append_cone(bm_t, (0.0, 0.0, -0.11), (0.0, 0.0, 0.02), 0.034, 0.032, segs=28)
        _append_cone(bm_t, (0.0, 0.0, 0.02), (0.095, 0.0, 0.0), 0.009, 0.006, segs=20)
        blowtorch = _mesh_obj("Stage2_BrassBlowtorch_Fallback", bm_t, [brass_mat], col, tuple(torch_pos))
        blowtorch.rotation_euler = yaw_eul

    # 3-layer animated blue-orange torch flame cone (open cones, hidden outside Beat 2A 301..450)
    bm_fl = bmesh.new()
    for r_base, length in ((0.0042, 0.048), (0.0072, 0.072), (0.0110, 0.095)):
        _append_cone(bm_fl, (0.0, 0.0, 0.0), (0.0, 0.0, length), r_base, 0.0008, segs=24, cap_ends=False)
    flame = _mesh_obj("Stage2_TorchFlameCones", bm_fl, [flame_mat], col, (39.908, 0.009, 0.303))
    flame.rotation_euler, flame.visible_shadow = aim_dir.to_track_quat("Z", "Y").to_euler("XYZ"), False
    for f in range(C.SUBSHOTS["2A"][0], C.SUBSHOTS["2A"][1] + 1, 3):
        t = (f - 301) * 0.55
        s_rad = 1.0 + 0.05 * math.cos(t * 3.1)
        flame.scale = Vector((s_rad, s_rad, 1.0 + 0.07 * math.sin(t * 2.3) + 0.04 * math.sin(t * 5.7)))
        flame.keyframe_insert("scale", frame=f)
    sa.keyframe_visibility(flame, TORCH_FLAME_WINDOWS, C.TOTAL_FRAMES)

    # Glassblower quartz rod holding molten glass tip at (40.0, 0.0, 0.315)
    bm_q = bmesh.new()
    _append_cone(bm_q, (sx, 0.0, 0.315), (sx + 0.055, 0.012, 0.545), 0.0045, 0.0052, segs=24, cap_ends=True)
    quartz_rod = _mesh_obj("Stage2_QuartzPuntyRod", bm_q, [quartz_mat], col)
    quartz_rod.visible_shadow = False
    return {"bench": bench, "backdrop": backdrop, "beaker": beaker, "water": water, "meniscus": meniscus, "blowtorch": blowtorch, "torch_flame": flame, "quartz_rod": quartz_rod}


def _keyframe_flash_spikes(flash_obj: bpy.types.Object) -> None:
    ld, keys, vis_wins = flash_obj.data, {1: 0.0, C.TOTAL_FRAMES: 0.0}, []
    for f_pk, peak_w, tail_f in ((C.EV["bullet1_impact"], 55.0, 12), (C.EV["bullet2_impact"], 48.0, 12), (C.EV["head_explode"], 95.0, 22)):
        vis_wins.append((max(1, f_pk - 2), min(C.TOTAL_FRAMES, f_pk + tail_f)))
        keys.update({max(1, f_pk - 2): 0.0, f_pk: peak_w, min(C.TOTAL_FRAMES, f_pk + 2): peak_w * 0.56, min(C.TOTAL_FRAMES, f_pk + tail_f // 2): peak_w * 0.16, min(C.TOTAL_FRAMES, f_pk + tail_f): 0.0})
    for f, val in sorted(keys.items()):
        ld.energy = float(val)
        ld.keyframe_insert("energy", frame=f)
    sa.set_fcurve_interp(ld, "LINEAR", data_paths=("energy",))
    sa.keyframe_visibility(flash_obj, vis_wins, C.TOTAL_FRAMES)


def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    s1_rim = create_area_light(col, "S1_RimBacklight_6500K", (0.0, 0.34, 0.34), (0.0, 0.0, 0.16), 38.0, (0.91, 0.96, 1.00), 0.42, 48.0)
    s1_key = create_area_light(col, "S1_TopLeftKey_5600K", (-0.35, -0.30, 0.55), (-0.04, 0.0, 0.16), 28.0, (1.00, 0.98, 0.95), 0.44, 62.0)
    s1_fill = create_area_light(col, "S1_CopperFill_3200K", (-0.32, -0.22, 0.18), (-0.06, 0.0, 0.16), 14.0, (1.00, 0.74, 0.46), 0.32, 70.0)
    s1_polar = create_area_light(col, "S1_PolariscopeUnder_Cyan", (0.0, 0.05, 0.03), (0.0, 0.0, 0.16), 22.0, (0.12, 0.86, 1.00), 0.26, 58.0)
    s1_flash = create_point_light(col, "S1_HeadImpactFlash", (-0.075, -0.05, 0.18), 0.0, (0.72, 0.94, 1.00), radius=0.016)
    for obj, watts in ((s1_rim, 38.0), (s1_key, 28.0), (s1_fill, 14.0)):
        keyframe_light_windows(obj, watts, STAGE1_WINDOWS)
    keyframe_light_windows(s1_polar, 22.0, POLARISCOPE_WINDOWS)
    _keyframe_flash_spikes(s1_flash)

    sx = C.STAGE2_ORIGIN[0]
    s2_furnace = create_area_light(col, "S2_MoltenFurnace_2400K", (sx, -0.08, 0.30), (sx, 0.0, 0.28), 32.0, (1.00, 0.56, 0.22), 0.16, 76.0)
    s2_aqua = create_area_light(col, "S2_SapphireUnderwater_7200K", (sx + 0.26, 0.22, 0.22), (sx, 0.0, 0.11), 24.0, (0.35, 0.76, 1.00), 0.26, 52.0)
    s2_aqua.visible_transmission = False
    s2_aqua.visible_glossy = False
    keyframe_light_windows(s2_furnace, 32.0, STAGE2_WINDOWS)
    keyframe_light_windows(s2_aqua, 24.0, STAGE2_WINDOWS)
    return {"s1_rim": s1_rim, "s1_key": s1_key, "s1_fill": s1_fill, "s1_polariscope": s1_polar, "s1_flash": s1_flash, "s2_furnace": s2_furnace, "s2_underwater": s2_aqua}


def build_environment_and_lighting(col: bpy.types.Collection, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode D HDRI world, Stage 1 optical bench, Stage 2 quench bench & window-keyframed lights."""
    _ = local_roots
    return {"world": _build_world_hdri(), "stage1": _build_stage1(col, mats), "stage2": _build_stage2(col, mats), "lights": _build_lights(col)}
