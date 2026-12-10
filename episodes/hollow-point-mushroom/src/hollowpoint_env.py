"""hollowpoint_env.py — Mode A/B High-Speed Phantom Ballistics Lab 4K HDRI, Bench & Lighting (<= 300 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hollowpoint_contract as C

_CAM_BG_SLATE_NAVY = (0.0029, 0.0063, 0.0116, 1.0)     # Exact linear RGB for #0a131c
_BACKDROP_BASE_LINEAR = (0.0029, 0.0063, 0.0116, 1.0)  # Exact linear RGB for #0a131c
_FONT_CANDIDATES = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf")


def _build_studio_world() -> Any:
    """4K `studio_small_09` .exr IBL (0.38) for copper/metal speculars + #0a131c camera & transmission gate."""
    world = bpy.data.worlds.new("HollowPoint_PhantomLabWorld")
    bpy.context.scene.world = world
    nt = _node_tree(world)
    nt.nodes.clear()
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")

    exr_img, hdri_id = None, C.ASSET_IDS.get("hdri_studio", "studio_small_09")
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hdri_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    bg_ibl, bg_cam = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
    bg_ibl.inputs["Strength"].default_value = 0.38
    bg_cam.inputs["Color"].default_value, bg_cam.inputs["Strength"].default_value = _CAM_BG_SLATE_NAVY, 0.35
    if exr_img is not None:
        tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp.inputs["Rotation"].default_value, env.image = (0.0, 0.0, math.radians(-38.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg_ibl.inputs["Color"])
    else:
        bg_ibl.inputs["Color"].default_value = (0.18, 0.24, 0.32, 1.0)

    cam_or_trans = _math_node(nt, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Transmission Ray"])
    nt.links.new(cam_or_trans, mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _node_tree(id_blk: Any) -> Any:
    if getattr(id_blk, "node_tree", None) is None:
        id_blk.use_nodes = True
    return id_blk.node_tree


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, emit: tuple[float, float, float, float] | None = None, emit_str: float = 0.0,
) -> Any:
    m = bpy.data.materials.new(name)
    bsdf = _node_tree(m).nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, 0.08
    if emit is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = emit, emit_str
    return m


def _math_node(nt: Any, op: str, a: Any, b: Any) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for idx, val in ((0, a), (1, b)):
        if isinstance(val, (int, float)):
            n.inputs[idx].default_value = float(val)
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs["Value"]


def _grid_axis_line(nt: Any, axis_sock: Any, step: float, half_w: float) -> Any:
    """Anti-aliased local-space procedural grid line mask (1.0 on line, 0.0 off)."""
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = half_w * 0.50, half_w * 1.25
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(_math_node(nt, "PINGPONG", axis_sock, step * 0.5), mr.inputs["Value"])
    return _math_node(nt, "SUBTRACT", 1.0, mr.outputs["Result"])


def _build_grid_backdrop_mat(coord_obj: Any) -> Any:
    """#0a131c deep matte slate-navy backdrop with crisp glowing cyan 1cm/5cm metric grid."""
    m = bpy.data.materials.new("Mat_HP_MetricBackdropGrid")
    nt = _node_tree(m)
    bsdf, tc, sep = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.16, 0.72
    if coord_obj is not None:
        tc.object = coord_obj
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    s1 = C.LASER_GRID_STEP_M
    minor = _math_node(nt, "MAXIMUM", _grid_axis_line(nt, sep.outputs["X"], s1, 0.00042), _grid_axis_line(nt, sep.outputs["Z"], s1, 0.00042))
    major = _math_node(nt, "MAXIMUM", _grid_axis_line(nt, sep.outputs["X"], s1 * 5.0, 0.00095), _grid_axis_line(nt, sep.outputs["Z"], s1 * 5.0, 0.00095))
    emit_str = _math_node(nt, "MAXIMUM", _math_node(nt, "MULTIPLY", minor, 0.52), _math_node(nt, "MULTIPLY", major, 1.55))

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type, mix_col.clamp_factor = "RGBA", True
    mix_col.inputs[6].default_value, mix_col.inputs[7].default_value = _BACKDROP_BASE_LINEAR, (0.04, 0.28, 0.40, 1.0)
    nt.links.new(emit_str, mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (0.08, 0.72, 0.96, 1.0)
    nt.links.new(emit_str, bsdf.inputs["Emission Strength"])
    return m


def _resolve_env_mats(mats: dict[str, Any], coord_obj: Any) -> dict[str, Any]:
    """Use hero `mats['lab_steel']` & `mats['brand_white']` with smooth dark anodized aluminum fallbacks."""
    lab_steel = mats.get("lab_steel") or _simple_mat("Mat_HP_LabSteel_Fallback", (0.06, 0.07, 0.08, 1.0), 0.29, met=0.88)
    brand_white = mats.get("brand_white") or _simple_mat(
        "Mat_HP_BrandWhite_Fallback", (0.94, 0.96, 1.0, 1.0), 0.22, met=0.18, emit=(0.82, 0.92, 1.0, 1.0), emit_str=0.55,
    )
    return {
        "lab_steel": lab_steel, "brand_white": brand_white, "grid_backdrop": _build_grid_backdrop_mat(coord_obj),
        "anodized_rail": _simple_mat("Mat_HP_AnodizedRail", (0.018, 0.026, 0.036, 1.0), 0.25, met=0.92, coat=0.18),
        "chrome_bolt": _simple_mat("Mat_HP_ChromeBolt", (0.76, 0.80, 0.86, 1.0), 0.16, met=0.98),
        "gantry_steel": _simple_mat("Mat_HP_GantrySteel", (0.014, 0.019, 0.027, 1.0), 0.44, met=0.86),
        "strobe_cyan": _simple_mat("Mat_HP_StrobeCyan6800K", (0.36, 0.82, 1.0, 1.0), 0.10, emit=(0.36, 0.82, 1.0, 1.0), emit_str=7.5),
        "strobe_amber": _simple_mat("Mat_HP_StrobeAmber2800K", (1.0, 0.56, 0.16, 1.0), 0.10, emit=(1.0, 0.56, 0.16, 1.0), emit_str=6.5),
    }


def _link_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _assign_mat(bm: Any, vset: set[Any], mat_idx: int) -> None:
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, mat_idx: int = 0) -> None:
    vset = set(bmesh.ops.create_cube(bm, size=1.0)["verts"])
    for v in vset:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            vset.update(bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True).get("verts", ()))
    _assign_mat(bm, vset, mat_idx)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], rad: float, segs: int = 24, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    vset = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=axis.length)["verts"])
    for v in vset:
        v.co = xf @ v.co
    _assign_mat(bm, vset, mat_idx)


def _build_lab_bench_and_clamps(col: Any, emats: dict[str, Any]) -> dict[str, Any]:
    """Brushed-steel test table (Z=-0.080m), beveled aluminum rails & unobstructed gel base clamps."""
    tz, bm_t, bm_c = C.TABLE_TOP_Z, bmesh.new(), bmesh.new()
    _add_box(bm_t, (0.070, 0.155, tz - 0.014), (1.36, 0.46, 0.028), 0.0020, 0)
    _add_box(bm_t, (0.070, 0.145, tz - 0.056), (1.24, 0.40, 0.056), 0.0025, 1)
    for lx in (-0.48, 0.62):
        for ly in (-0.01, 0.30):
            _add_box(bm_t, (lx, ly, tz - 0.28), (0.048, 0.048, 0.40), 0.002, 1)
    # Full-height beveled front anodized calibration rail (Y=-0.0955m) + rear & T-slot rails
    _add_box(bm_t, (0.070, -0.0865, tz - 0.014), (1.36, 0.018, 0.028), 0.0016, 1)
    _add_box(bm_t, (0.070, 0.092, tz - 0.008), (1.34, 0.024, 0.016), 0.0014, 1)
    _add_box(bm_t, (0.070, 0.240, tz - 0.002), (1.34, 0.016, 0.004), 0.0006, 1)
    table = _link_mesh(col, "Lab_BrushedSteelBench", bm_t, [emats["lab_steel"], emats["anodized_rail"]])

    # Rear +Y L-clamps, far +X stop & ultra-low (7mm) front corner retainers (ZERO -Y gel obstruction)
    for cx in (-0.065, 0.070, 0.205):
        _add_box(bm_c, (cx, 0.095, tz + 0.005), (0.036, 0.028, 0.010), 0.0010, 0)
        _add_box(bm_c, (cx, 0.084, tz + 0.017), (0.036, 0.007, 0.022), 0.0008, 0)
        _add_cyl(bm_c, (cx, 0.088, tz + 0.019), (cx, 0.114, tz + 0.019), 0.0042, 18, 1)
        _add_cyl(bm_c, (cx, 0.114, tz + 0.019), (cx, 0.122, tz + 0.019), 0.0080, 24, 1)
        _add_cyl(bm_c, (cx, 0.100, tz + 0.010), (cx, 0.100, tz + 0.015), 0.0038, 12, 1)
    _add_box(bm_c, (0.268, 0.0, tz + 0.011), (0.015, 0.132, 0.022), 0.0012, 0)
    for fx in (-0.108, 0.248):
        _add_box(bm_c, (fx, -0.086, tz + 0.0035), (0.022, 0.011, 0.007), 0.0007, 0)
        _add_cyl(bm_c, (fx, -0.087, tz + 0.007), (fx, -0.087, tz + 0.009), 0.0024, 12, 1)
    clamps = _link_mesh(col, "Lab_GelBaseClamps", bm_c, [emats["anodized_rail"], emats["chrome_bolt"]])
    return {"table": table, "clamps": clamps}


def _build_brand_plate(col: Any, emats: dict[str, Any]) -> dict[str, Any]:
    """3D engraved metal plate `GOYAL S MO LAB-06` flush on the front anodized rail (Z=-0.086m)."""
    bx, by, bz = C.RAIL_BRAND_POS
    bm_p = bmesh.new()
    _add_box(bm_p, (bx, by + 0.0008, bz - 0.001), (0.148, 0.0022, 0.0145), 0.0005, 0)
    for rx in (bx - 0.066, bx + 0.066):
        _add_cyl(bm_p, (rx, by - 0.0004, bz - 0.001), (rx, by + 0.0010, bz - 0.001), 0.0018, 12, 1)
    plate = _link_mesh(col, "Lab_BrandPlate_Frame", bm_p, [emats["anodized_rail"], emats["chrome_bolt"]])

    cu = bpy.data.curves.new("Lab_BrandPlate_TextCurve", type="FONT")
    cu.body, cu.align_x, cu.align_y = C.RAIL_BRAND_MARK, "CENTER", "CENTER"
    cu.size, cu.space_character, cu.extrude, cu.bevel_depth, cu.bevel_resolution = 0.0080, 1.05, 0.00040, 0.00009, 2
    for fp in _FONT_CANDIDATES:
        if Path(fp).exists():
            cu.font = bpy.data.fonts.load(fp, check_existing=True)
            break
    cu.materials.append(emats["brand_white"])
    txt = bpy.data.objects.new("Lab_BrandPlate_Text", cu)
    txt.location, txt.rotation_euler, txt.visible_shadow = Vector((bx, by - 0.0005, bz - 0.001)), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), False
    col.objects.link(txt)
    return {"plate": plate, "text": txt}


def _build_backdrop_and_lab_depth(col: Any, emats: dict[str, Any]) -> dict[str, Any]:
    """Calibrated 1cm/5cm metric backdrop (Y=+0.42m) + bokeh Phantom strobe lightbars & gantry (Y=+0.85..2.20m)."""
    by, tz, bm_b, bm_g = C.BACKDROP_Y, C.TABLE_TOP_Z, bmesh.new(), bmesh.new()
    _add_box(bm_b, (0.070, by, tz + 0.165), (0.86, 0.010, 0.330), 0.0012, 0)
    _add_box(bm_b, (0.070, by - 0.002, tz + 0.334), (0.88, 0.018, 0.014), 0.0015, 1)
    for sx in (-0.364, 0.504):
        _add_box(bm_b, (sx, by - 0.002, tz + 0.165), (0.018, 0.020, 0.348), 0.0015, 1)
        _add_box(bm_b, (sx, by - 0.032, tz + 0.018), (0.020, 0.068, 0.034), 0.0015, 1)
    backdrop = _link_mesh(col, "Lab_MetricBackdropPanel", bm_b, [emats["grid_backdrop"], emats["anodized_rail"]])

    for gy, xspan, ztop in ((1.02, 0.62, 0.54), (1.78, 0.92, 0.70), (2.18, 1.16, 0.80)):
        for sgn in (-1.0, 1.0):
            _add_box(bm_g, (0.070 + sgn * xspan, gy, ztop * 0.5 - 0.22), (0.056, 0.056, ztop + 0.44), 0.003, 0)
        _add_box(bm_g, (0.070, gy, ztop), (xspan * 2.12, 0.058, 0.052), 0.003, 0)
    for sx, sy, sz, bw, m_idx in ((-0.20, 0.96, 0.42, 0.34, 1), (0.34, 0.96, 0.42, 0.34, 2), (-0.32, 1.58, 0.56, 0.42, 2), (0.46, 1.58, 0.56, 0.42, 1)):
        _add_box(bm_g, (sx, sy, sz), (bw, 0.055, 0.052), 0.003, 0)
        _add_box(bm_g, (sx, sy - 0.029, sz), (bw * 0.86, 0.008, 0.018), 0.001, m_idx)
        _add_cyl(bm_g, (sx + bw * 0.44, sy - 0.030, sz + 0.016), (sx + bw * 0.44, sy - 0.022, sz + 0.016), 0.007, 16, m_idx)
    for ox, oy, oz, m_idx in ((-0.46, 1.32, 0.32, 2), (0.60, 1.38, 0.34, 1), (-0.70, 2.08, 0.44, 1), (0.82, 2.12, 0.42, 2)):
        _add_cyl(bm_g, (ox, oy - 0.012, oz), (ox, oy + 0.012, oz), 0.016, 18, m_idx)
    gantry = _link_mesh(col, "Lab_PhantomGantryAndStrobes", bm_g, [emats["gantry_steel"], emats["strobe_cyan"], emats["strobe_amber"]])
    return {"backdrop": backdrop, "gantry": gantry}


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float,
    size_y: float | None = None, spread_deg: float = 85.0, specular_factor: float = 0.45, vis_trans: bool = True,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.spread, ld.specular_factor = float(energy), color, math.radians(spread_deg), float(specular_factor)
    ld.shape, ld.size = ("RECTANGLE", float(size)) if size_y is not None else ("DISK", float(size))
    if size_y is not None:
        ld.size_y = float(size_y)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location, obj.visible_camera, obj.visible_transmission = Vector(loc), False, vis_trans
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    col.objects.link(obj)
    return obj


def _build_cinema_lights(col: Any) -> dict[str, Any]:
    """5 sculpted Phantom overhead & side-rim AREA strips (ZERO white backlight, ZERO gel blowout)."""
    return {
        "key_overhead": _create_area_light(col, "Light_Phantom_OverheadKey", (0.05, -0.04, 0.42), (0.05, 0.0, 0.0), 9.5, (1.0, 0.96, 0.90), 0.46, 0.10, 52.0, 0.72, vis_trans=False),
        "copper_kicker": _create_area_light(col, "Light_Copper_FrontKicker", (0.26, -0.24, 0.14), (0.04, 0.0, 0.0), 7.0, (1.0, 0.92, 0.76), 0.14, None, 44.0, 0.85, vis_trans=False),
        "rim_amber": _create_area_light(col, "Light_Amber_CopperRim", (-0.26, 0.18, 0.12), (-0.02, 0.0, 0.0), 6.8, (1.0, 0.62, 0.22), 0.22, None, 56.0, 0.75, vis_trans=False),
        "rim_cyan": _create_area_light(col, "Light_Cyan_TopRim", (0.08, 0.22, 0.36), (0.06, 0.0, 0.01), 6.0, (0.32, 0.78, 1.0), 0.44, 0.08, 54.0, 0.70, vis_trans=False),
        "bench_accent": _create_area_light(col, "Light_Bench_GrazingAccent", (-0.22, -0.32, 0.04), (-0.06, 0.0, -0.02), 2.8, (0.82, 0.90, 1.0), 0.20, None, 58.0, 0.45, vis_trans=False),
    }


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `studio_small_09` HDRI, Phantom Ballistics Lab bench, metric grid, brand plate & 6 lights."""
    world = _build_studio_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    emats = _resolve_env_mats(mats or {}, coord_obj)
    bench, brand, depth, lights = _build_lab_bench_and_clamps(col, emats), _build_brand_plate(col, emats), _build_backdrop_and_lab_depth(col, emats), _build_cinema_lights(col)
    print(f"[Env] Built 4K studio_small_09 HDRI + Phantom Ballistics Lab + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "env_mats": emats, **bench, **brand, **depth}
