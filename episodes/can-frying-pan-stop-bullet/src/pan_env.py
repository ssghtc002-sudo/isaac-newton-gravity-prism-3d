"""pan_env.py — Mode A Teal Cyclorama Ballistic Studio, Butcher-Block Bench, Real Vise & Bokeh Lab Props (<= 315 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import pan_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _link(obj: Any, col: Any) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    return _link(obj, col)


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=min(bev, 0.25 * min(dims)), segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 24, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _build_world() -> Any:
    """Mode A Teal Cyclorama: 4K `studio_small_09.exr` IBL gated via `LightPath.Is Camera Ray`."""
    try:
        world = cc0.apply_hdri_world(
            "studio_small_09", res="4k", strength=0.82, rot_z_deg=32.0,
            camera_bg_linear=C.CYC_TEAL_LINEAR, camera_bg_strength=1.0,
        )
        nt = world.node_tree
        lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        mx = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        if lp is not None and mx is not None and mx.inputs[2].is_linked:
            bg_cam = mx.inputs[2].links[0].from_node
            tc, d_vm = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
            d_vm.operation = "DISTANCE"
            d_vm.inputs[1].default_value = (0.0, 1.0, 0.0)
            nt.links.new(tc.outputs["Generated"], d_vm.inputs[0])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.12, 0.72
            nt.links.new(d_vm.outputs["Value"], mr.inputs["Value"])
            vig = nt.nodes.new("ShaderNodeMix")
            vig.data_type, vig.clamp_factor = "RGBA", True
            vig.inputs[6].default_value = (*C.CYC_TEAL_LINEAR, 1.0)
            vig.inputs[7].default_value = (0.007, 0.095, 0.142, 1.0)
            nt.links.new(mr.outputs["Result"], vig.inputs[0])
            nt.links.new(vig.outputs[2], bg_cam.inputs["Color"])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[pan_env] HDRI offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("Pan_TealStudio")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.CYC_TEAL_LINEAR, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_butcher_bench(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Heavy 88mm oiled butcher-block ballistic test bench + dark steel frame + matte teal studio floor."""
    bm = bmesh.new()
    zt, th = C.Z_BENCH_TOP, 0.088
    # Butcher-block hardwood tabletop: X [-0.96..+1.16] (w=2.12), Y [-0.28..+1.18] (d=1.46)
    _add_box(bm, (0.10, 0.45, zt - 0.5 * th), (2.12, 1.46, th), bev=0.006, segs=3, mat_idx=0)
    # Recessed steel T-track rail inset along bench front edge
    _add_box(bm, (0.10, -0.22, zt + 0.002), (1.96, 0.036, 0.004), bev=0.001, segs=2, mat_idx=1)
    # Heavy welded dark-steel bench apron & 4 tubular legs
    _add_box(bm, (0.10, 0.45, zt - th - 0.044), (1.90, 1.24, 0.088), bev=0.004, segs=2, mat_idx=1)
    for lx in (-0.76, 0.96):
        for ly in (-0.08, 0.98):
            _add_cyl(bm, (lx, ly, C.Z_STUDIO_FLOOR), (lx, ly, zt - th - 0.030), 0.042, 0.042, 24, 1)
    bench = _finish_mesh("Env_ButcherBlockBench", bm, [mats["butcher_block"], mats["vise_steel"]], col)

    bm_fl = bmesh.new()
    _add_box(bm_fl, (0.0, 1.20, C.Z_STUDIO_FLOOR - 0.012), (9.60, 7.60, 0.024), 0.0, 1, 0)
    m_fl = bpy.data.materials.new("Mat_Teal_StudioFloor")
    m_fl.use_nodes = True
    bsdf = next(n for n in m_fl.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.013, 0.168, 0.230, 1.0), 0.88
    floor = _finish_mesh("Env_TealStudioFloor", bm_fl, [m_fl], col)
    return bench, floor


def _iter_tree_meshes(root: Any):
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        cur = obj
        while cur is not None:
            if cur == root:
                yield obj
                break
            cur = cur.parent


def _assign_tree_mat(root: Any, mat: Any) -> None:
    for obj in _iter_tree_meshes(root):
        mats_slots = obj.data.materials
        if len(mats_slots) > 0:
            for idx in range(len(mats_slots)):
                mats_slots[idx] = mat
        else:
            mats_slots.append(mat)


def _stage_vise_and_brand_plaque(col: Any, mats: dict[str, Any], vise_root: Any) -> dict[str, Any]:
    """Import real `machinist_bench_vise.glb` rotated +90 deg Z clamping skillet lug + front `GOYAL S MO` cast plaque."""
    staged: dict[str, Any] = {}
    fp = _ASSETS_DIR / C.ASSET_IDS["vise_glb"]
    if fp.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(fp))
        added = [o for o in bpy.data.objects if o not in pre]
        top_objs = [o for o in added if o.parent is None]
        vise_holder = bpy.data.objects.new("Hero_Machinist_Vise", None)
        col.objects.link(vise_holder)
        for o in top_objs:
            o.parent = vise_holder
        # Scale vise so height 0.232 -> 0.242 m (base sits flush on Z_BENCH_TOP = -0.438, jaw top at -0.196 m)
        sc = 1.045
        vise_holder.scale = (sc, sc, sc)
        # Original jaw gap center is at (x=-0.070, y=-0.114, z=0.216). Rotate +90 deg Z -> (x'=+0.114, y'=-0.070)
        vise_holder.rotation_euler = Euler((0.0, 0.0, 0.5 * math.pi), "XYZ")
        vise_holder.location = Vector((-0.114 * sc + 0.004, +0.070 * sc, C.Z_BENCH_TOP))
        vise_holder.parent = vise_root
        _assign_tree_mat(vise_holder, mats["vise_steel"])
        staged["vise"] = vise_holder

    # Heavy beveled cast-iron front test-rig plaque right on vise jaw side facing Shot 1B camera
    bm_p = bmesh.new()
    px, py, pz = C.BRAND_FRONT_POS
    _add_box(bm_p, (px, py + 0.006, pz), (0.148, 0.012, 0.034), bev=0.0025, segs=3, mat_idx=0)
    for sx in (-0.062, 0.062):
        _add_cyl(bm_p, (px + sx, py - 0.001, pz), (px + sx, py + 0.006, pz), 0.0038, 0.0038, 16, 1)
    plaque = _finish_mesh("Hero_Brand_FrontPlaque", bm_p, [mats["cast_iron"], mats["vise_steel"]], col)
    SA.keyframe_visibility(plaque, [(1, True), (C.EV["rear_cut_seal"], False)])
    staged["front_plaque"] = plaque

    # Crisp 3D extruded "GOYAL S MO" raised lettering on front plaque (100% unclipped in Shot 1B, hidden in Beat 3!)
    fc = bpy.data.curves.new("Brand_Front_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_FRONT_TEXT, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.0170, 0.0014, 0.00035
    fc.space_character, fc.space_word = 1.04, 1.65
    f_obj = bpy.data.objects.new("Hero_Brand_FrontText", fc)
    f_obj.location = Vector((px, py - 0.0012, pz))
    f_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ")
    f_obj.data.materials.append(mats["brand_lettering"])
    _link(f_obj, col)
    SA.keyframe_visibility(f_obj, [(1, True), (C.EV["rear_cut_seal"], False)])
    staged["front_brand_text"] = f_obj
    return staged


def _stage_lab_props(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Stage real `.glb` 9mm Glock on Ransom rest (`X=-0.580`) + bokeh high-speed camera & floodlight (`Y>=+0.88`)."""
    staged: dict[str, Any] = {}
    hero_aim = Vector((0.0, 0.0, 0.0))

    def _load(fname: str, rname: str, dim_m: float, ground_z0: bool = True) -> Any:
        fp = _ASSETS_DIR / fname
        if not fp.is_file():
            return None
        try:
            return cc0.import_3d_asset(fp, root_name=rname, collection=col, target_max_dim_m=dim_m, ground_z0=ground_z0)
        except Exception as exc:  # noqa: BLE001
            print(f"[pan_env] Asset import skipped ({fname}): {exc}", flush=True)
            return None

    # 1. Coaxial 9mm Glock pistol on dark steel Ransom test mount (aimed +X at skillet face)
    glock = _load(C.ASSET_IDS["pistol_glb"], "Env_Pistol_Glock9mm", 0.42, ground_z0=False)
    if glock is not None:
        glock.rotation_euler = Euler((0.5 * math.pi, -0.5 * math.pi, 0.0), "XYZ")
        glock.location = Vector((C.PISTOL_MUZZLE_X - 0.145, 0.0, -0.052))
        _assign_tree_mat(glock, mats["pistol_dark"])
        staged["pistol"] = glock
        bm_r = bmesh.new()
        _add_box(bm_r, (C.PISTOL_MUZZLE_X - 0.18, 0.0, C.Z_BENCH_TOP + 0.022), (0.24, 0.14, 0.044), bev=0.004, segs=2, mat_idx=0)
        _add_cyl(bm_r, (C.PISTOL_MUZZLE_X - 0.18, 0.0, C.Z_BENCH_TOP + 0.040), (C.PISTOL_MUZZLE_X - 0.18, 0.0, -0.175), 0.024, 0.020, 24, 0)
        _add_box(bm_r, (C.PISTOL_MUZZLE_X - 0.18, 0.0, -0.165), (0.095, 0.072, 0.055), bev=0.003, segs=2, mat_idx=0)
        staged["pistol_rest"] = _finish_mesh("Env_Ransom_PistolRest", bm_r, [mats["vise_steel"]], col)

    # 2. High-speed Phantom-style camera + optical bench tripod strictly at Y >= +0.88 m (100% ray-clear bokeh!)
    tripod = _load(C.ASSET_IDS["tripod_glb"], "Env_OpticalTripod", 0.36, ground_z0=True)
    if tripod is not None:
        tripod.location = Vector((0.52, 0.92, C.Z_BENCH_TOP))
        tripod.rotation_euler = Euler((0.0, 0.0, math.radians(-135.0)), "XYZ")
        staged["tripod"] = tripod

    hs_cam = _load(C.ASSET_IDS["camera_glb"], "Env_HighSpeedCamera", 0.34, ground_z0=True)
    if hs_cam is not None:
        c_pos = Vector((0.52, 0.92, C.Z_BENCH_TOP + 0.345))
        d = hero_aim - c_pos
        hs_cam.location = c_pos
        hs_cam.rotation_euler = Euler((0.0, 0.0, math.atan2(d.y, d.x) + 0.5 * math.pi), "XYZ")
        staged["high_speed_camera"] = hs_cam

    flood = _load(C.ASSET_IDS["flood_glb"], "Env_StudioFloodLight", 1.80, ground_z0=True)
    if flood is not None:
        f_pos = Vector((2.65, 1.55, C.Z_STUDIO_FLOOR))
        df = hero_aim - f_pos
        flood.location = f_pos
        flood.rotation_euler = Euler((0.0, 0.0, math.atan2(df.y, df.x) + 0.5 * math.pi), "XYZ")
        staged["flood_light"] = flood

    return staged


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float | None = None,
    spread_deg: float = 68.0, visible_glossy: bool = False,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    if sy is not None:
        ld.shape, ld.size, ld.size_y = "RECTANGLE", float(sx), float(sy)
    else:
        ld.shape, ld.size = "SQUARE", float(sx)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = False
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = bool(visible_glossy)
    return _link(obj, col)


def _build_lights(col: Any) -> dict[str, Any]:
    """Calibrated Mode A warm-key vs cool-teal lighting rig revealing dark cast-iron texture, copper 9mm & spall."""
    lights = {
        "key_warm": _create_area_light(col, "Env_Key_WarmSoftbox_4800K", (-0.68, -0.92, 0.88), (0.0, 0.0, -0.02), 42.0, (1.00, 0.94, 0.86), 1.10, 0.65, 78.0, visible_glossy=False),
        "rim_top_strip": _create_area_light(col, "Env_Top_RimStrip_6400K", (0.04, 0.42, 1.05), (0.0, 0.0, 0.04), 34.0, (0.90, 0.96, 1.00), 0.95, 0.10, 56.0, visible_glossy=True),
        "rim_rear_spall": _create_area_light(col, "Env_Rear_SpallRim_4600K", (0.98, 0.46, 0.56), (0.08, 0.0, 0.02), 46.0, (1.00, 0.92, 0.80), 0.72, 0.22, 62.0, visible_glossy=True),
        "fill_cutaway": _create_area_light(col, "Env_Front_CutawayFill_5800K", (-0.12, -0.98, 0.14), (0.0, 0.0, -0.04), 11.0, (0.94, 0.97, 1.00), 0.90, 0.48, 84.0, visible_glossy=False),
        "kick_copper": _create_area_light(col, "Env_Copper_Kick_3600K", (-0.52, -0.58, -0.18), (-0.12, 0.0, 0.0), 18.0, (1.00, 0.84, 0.58), 0.44, None, 60.0, visible_glossy=False),
        "rear_brand_fill": _create_area_light(col, "Env_Rear_BrandFill_5400K", (0.76, -0.78, 0.28), (0.02, 0.0, 0.04), 26.0, (0.98, 0.96, 0.92), 0.64, 0.36, 72.0, visible_glossy=False),
    }
    # Step down frontal fill during Beat 2 (385..612) ONLY so dark graphite-iron cutaway stays rich & contrasted
    fill_ld = lights["fill_cutaway"].data
    for fr, en in ((1, 11.0), (384, 11.0), (385, 4.5), (612, 4.5), (613, 11.0), (C.TOTAL_FRAMES, 11.0)):
        fill_ld.energy = float(en)
        fill_ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(fill_ld, "CONSTANT")
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode A Teal Cyclorama, butcher-block bench, machinist vise, front brand plaque & bokeh props."""
    world = _build_world()
    bench, floor = _build_butcher_bench(col, mats)
    vise_info = _stage_vise_and_brand_plaque(col, mats, local_roots["vise"])
    lab_props = _stage_lab_props(col, mats)
    lights = _build_lights(col)
    return {"world": world, "bench": bench, "floor": floor, "vise": vise_info, "props": lab_props, "lights": lights}
