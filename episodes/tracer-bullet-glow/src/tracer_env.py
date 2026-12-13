"""tracer_env.py — Mode D Nocturnal Range 4K HDRI, Pinpoint Shader Stars, Sculpted Burlap Sandbags & Range Towers (<= 330 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import tracer_contract as C


def _mix_rgba(nt: Any, blend: str, fac: Any, col_a: Any, col_b: Any) -> Any:
    """Blender 5.3 ShaderNodeMix RGBA helper (strictly uses inputs[0],[6],[7] -> outputs[2])."""
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type, node.blend_type = "RGBA", blend
    for idx, val in ((0, fac), (6, col_a), (7, col_b)):
        if isinstance(val, (int, float, tuple)):
            node.inputs[idx].default_value = float(val) if idx == 0 else val
        else:
            nt.links.new(val, node.inputs[idx])
    return node.outputs[2]

def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = True) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "SMOOTHSTEP") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _build_nocturnal_world() -> Any:
    """4K `courtyard_night` .exr IBL + moonlit midnight-indigo atmospheric sky gradient, subtle wisps & pinpoint stars."""
    world = bpy.data.worlds.new("Tracer_NocturnalRangeWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    exr_img = None
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(C.ASSET_IDS.get("hdri_sky", "courtyard_night"), res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None
    bg_ibl, tc = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeTexCoord")
    bg_ibl.inputs["Strength"].default_value = 0.72
    if exr_img is not None:
        mp_i, env_i = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp_i.inputs["Rotation"].default_value, env_i.image = (0.0, 0.0, math.radians(-125.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp_i.inputs["Vector"]); nt.links.new(mp_i.outputs["Vector"], env_i.inputs["Vector"])
        nt.links.new(_mix_rgba(nt, "MULTIPLY", 1.0, env_i.outputs["Color"], (0.68, 0.82, 1.0, 1.0)), bg_ibl.inputs["Color"])
    else:
        bg_ibl.inputs["Color"].default_value = (0.036, 0.052, 0.088, 1.0)
    # Full 9:16 vertical FOV moonlit midnight-indigo atmospheric gradient (lifts dead black upper 45% sky void!)
    bg_cam, sep = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeSeparateXYZ")
    bg_cam.inputs["Strength"].default_value = 0.56
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    cam_col = _mix_rgba(nt, "MIX", _map_range(nt, sep.outputs["Z"], -0.02, 0.24, 0.0, 1.0), (0.095, 0.145, 0.275, 1.0), (0.030, 0.055, 0.132, 1.0))
    cam_col = _mix_rgba(nt, "MIX", _map_range(nt, sep.outputs["Z"], 0.22, 0.68, 0.0, 1.0), cam_col, (0.011, 0.022, 0.062, 1.0))
    cam_col = _mix_rgba(nt, "MIX", _map_range(nt, sep.outputs["Z"], -0.06, -0.01, 0.0, 1.0), (0.004, 0.006, 0.010, 1.0), cam_col)
    mist_band = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], -0.03, 0.04, 0.0, 1.0), _map_range(nt, sep.outputs["Z"], 0.04, 0.18, 1.0, 0.0))
    cam_col = _mix_rgba(nt, "ADD", mist_band, cam_col, (0.042, 0.068, 0.135, 1.0))
    # Subtle moonlit high-altitude nocturnal cloud wisps across upper 45% sky (Z = 0.06..0.72)
    mp_cl, cl_n = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp_cl.inputs["Scale"].default_value = (1.8, 1.8, 8.5)
    cl_n.inputs["Scale"].default_value, cl_n.inputs["Detail"].default_value, cl_n.inputs["Roughness"].default_value = 3.2, 6.0, 0.62
    nt.links.new(tc.outputs["Generated"], mp_cl.inputs["Vector"]); nt.links.new(mp_cl.outputs["Vector"], cl_n.inputs["Vector"])
    cl_vis = _math(nt, "MULTIPLY", _map_range(nt, cl_n.outputs["Fac"], 0.44, 0.78, 0.0, 0.85),
                   _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], 0.05, 0.16, 0.0, 1.0), _map_range(nt, sep.outputs["Z"], 0.55, 0.85, 1.0, 0.25)))
    cam_col = _mix_rgba(nt, "ADD", cl_vis, cam_col, (0.022, 0.038, 0.088, 1.0))
    # Ultra-fine 1-2px distant pinpoint shader micro-stars (strictly above horizon Z > 0.08)
    vor, sparse = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 195.0
    sparse.inputs["Scale"].default_value, sparse.inputs["Detail"].default_value = 38.0, 3.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"]); nt.links.new(tc.outputs["Generated"], sparse.inputs["Vector"])
    pinpoint = _math(nt, "POWER", _map_range(nt, vor.outputs["Distance"], 0.0, 0.052, 1.0, 0.0, "LINEAR"), v1=2.4)
    star_vis = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", pinpoint, _map_range(nt, sparse.outputs["Fac"], 0.56, 0.78, 0.0, 1.0)), _map_range(nt, sep.outputs["Z"], 0.08, 0.22, 0.0, 1.0))
    star_col = _mix_rgba(nt, "MULTIPLY", 1.0, _mix_rgba(nt, "MIX", vor.outputs["Color"], (0.68, 0.82, 1.0, 1.0), (1.0, 0.92, 0.78, 1.0)), (6.5, 6.5, 6.5, 1.0))
    nt.links.new(_mix_rgba(nt, "ADD", star_vis, cam_col, star_col), bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1]); nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world

def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0) -> Any:
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m

def _pbr_mat(name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float, tint: tuple[float, float, float, float], fb_rgba: tuple[float, float, float, float], fb_r: float, coord_obj: Any) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        return cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fb_rgba, fb_r)

def _add_moonlit_ridge_rim(mat: Any) -> Any:
    """Inject subtle moonlit silver-indigo rim emission on upper mountain ridge crests for clear night-sky separation."""
    nt = getattr(mat, "node_tree", None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None) if nt else None
    if nt is None or bsdf is None or "Emission Strength" not in bsdf.inputs:
        return mat
    lw, sep_n = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeSeparateXYZ")
    lw.inputs["Blend"].default_value = 0.28
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], sep_n.inputs["Vector"])
    up_rim = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], v1=2.4), _map_range(nt, sep_n.outputs["Z"], 0.12, 0.72, 0.0, 1.0))
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.24, 0.48, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", up_rim, v1=0.26, clamp=False), bsdf.inputs["Emission Strength"])
    return mat

def _build_range_materials(coord_obj: Any, mats: dict[str, Any]) -> dict[str, Any]:
    burlap, timber, post = mats.get("burlap_sandbag"), mats.get("bench_timber"), mats.get("timber_post")
    if burlap is None or timber is None or post is None:
        import tracer_materials as TM
        burlap, timber, post = burlap or TM.build_burlap_sandbag_mat(coord_obj), timber or TM.build_weathered_timber_mat(), post or TM.build_timber_post_mat()
    ridge = _add_moonlit_ridge_rim(_pbr_mat("Mat_BG_MountainRidge", C.ASSET_IDS.get("pbr_ground", "aerial_rocks_04"), 0.14, 0.95, 1.00, (0.032, 0.046, 0.082, 1.0), (0.012, 0.018, 0.032, 1.0), 0.94, coord_obj))
    return {
        "timber": timber, "timber_post": post, "burlap": burlap, "ridge": ridge,
        "earth": _pbr_mat("Mat_BG_TrenchEarth", C.ASSET_IDS.get("pbr_ground", "aerial_rocks_04"), 0.65, 1.35, 0.98, (0.022, 0.024, 0.018, 1.0), (0.010, 0.011, 0.008, 1.0), 0.95, coord_obj),
        "steel": _simple_mat("Mat_BG_RangeSteel", (0.018, 0.022, 0.030, 1.0), 0.42, met=0.88),
        "beacon_warm": _simple_mat("Mat_BG_TungstenBeacon", (1.0, 0.48, 0.10, 1.0), 0.12, emit=9.0),
        "beacon_red": _simple_mat("Mat_BG_TowerRedBeacon", (1.0, 0.08, 0.03, 1.0), 0.12, emit=6.5),
    }

def _link_mesh(col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, cast_shadow: bool = False, box_uv: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if box_uv:
        bm.normal_update()
        uv_l = bm.loops.layers.uv.verify()
        for f in bm.faces:
            ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                c = lp.vert.co
                lp[uv_l].uv = (c.x, c.y) if az >= ax and az >= ay else ((c.y, c.z) if ax >= ay else (c.x, c.z))
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), bool(cast_shadow)
    col.objects.link(obj)
    return obj

def _build_sandbag_bm(sx: float, sy: float, sz: float, seed: int) -> Any:
    """Heavy slumped burlap sandbag with unique seeded sand lumpiness, cloth fold creases & pinched stitched seam ridge."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=16, use_grid_fill=True)
    ph1, ph2, ph3, ph4 = (rng.uniform(0.0, 6.28) for _ in range(4))
    asym_x, asym_y = rng.uniform(-0.28, 0.28), rng.uniform(-0.22, 0.22)
    sag_w, tilt_x, lump_amp = rng.uniform(0.14, 0.28), rng.uniform(-0.08, 0.08), rng.uniform(0.068, 0.095)
    for v in bm.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        p_yz = max(1e-5, (abs(uy) ** 2.5 + abs(uz) ** 2.5) ** (1.0 / 2.5))
        ry, rz = uy / p_yz, uz / p_yz
        slump = 1.0 + 0.14 * (1.0 - 0.55 * ux * ux) * (0.5 - 0.5 * rz) + tilt_x * ux * (0.5 - 0.5 * rz)
        end_pinch = max(0.0, (abs(ux) - 0.54) / 0.46)
        ear_flare = 1.0 + 0.18 * (end_pinch ** 1.5) * (abs(uy) ** 1.3) - 0.11 * (end_pinch ** 1.2) * (1.0 - uy * uy)
        z_pinch = 1.0 - 0.82 * (end_pinch ** 1.5)
        top_sag = -sag_w * 0.58 * (1.0 - (ux - asym_x) ** 2 * 0.58) * (1.0 - (uy - asym_y) ** 2 * 0.58) * (max(0.0, rz) ** 1.35)
        lump = lump_amp * (0.58 * math.sin(3.2 * ux + ph1) * math.cos(2.8 * uy + ph2) + 0.30 * math.sin(6.5 * ux - 5.4 * uy + ph3) + 0.16 * math.cos(11.2 * ux + 8.6 * uy + ph4))
        fold_c = 0.052 * math.sin(12.5 * uy + 6.5 * ux + ph1) * (end_pinch ** 1.15) + 0.028 * math.sin(9.0 * ux - 11.0 * uy + ph2) * abs(ux) * abs(uy)
        seam_band = math.exp(-((rz - 0.045 * math.sin(3.6 * ux + ph2) * (1.0 - end_pinch)) / 0.105) ** 2)
        seam_lip = seam_band * (0.046 + 0.016 * math.sin(28.0 * ux + 18.0 * uy + ph3))
        v.co = Vector((
            ux * sx * 0.97 * (1.0 - 0.07 * (1.0 - abs(ux)) * (ry * ry)) * (1.0 + 0.04 * lump + 0.85 * seam_lip),
            ry * sy * slump * ear_flare * (1.0 + 0.045 * lump + seam_lip),
            max(-0.88, rz * z_pinch * (1.0 - 0.14 * seam_band) + top_sag + lump + fold_c) * sz,
        ))
    return bm

def _build_firing_bench_and_sandbags(col: Any, bg_mats: dict[str, Any]) -> None:
    """Fortified timber parapet (horizontal planks + vertical-grain posts) + 24 grounded burlap sandbags + seamless earth berm."""
    rng = random.Random(5017)

    def _bevel_box(name: str, dims: tuple[float, float, float], bev: float, mat: Any, loc: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES")
        _link_mesh(col, name, bm, mat, loc, rot, smooth=False, cast_shadow=True, box_uv=True)

    for idx, py in enumerate((0.72, 1.04, 1.36, 1.68, 2.00), start=1):
        _bevel_box(f"BG_Bench_Plank_{idx:02d}", (4.35, 0.295, 0.046), 0.004, bg_mats["timber"], (0.72 + rng.uniform(-0.015, 0.015), py, -0.375 + rng.uniform(-0.002, 0.002)), (rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2), rng.uniform(-0.25, 0.25)))
    _bevel_box("BG_Bench_SteelRail", (4.36, 0.022, 0.052), 0.002, bg_mats["steel"], (0.72, 0.562, -0.376))
    for idx, bx in enumerate((-0.95, -0.20, 0.55, 1.30, 2.05, 2.75), start=1):
        _bevel_box(f"BG_Bench_Bracket_{idx:02d}", (0.068, 0.032, 0.056), 0.0025, bg_mats["steel"], (bx, 0.565, -0.376))
        _bevel_box(f"BG_Bench_Post_{idx:02d}", (0.11, 0.11, 2.50), 0.005, bg_mats["timber_post"], (bx, 0.62, -1.64))
    _bevel_box("BG_Trench_RevetmentWall", (4.50, 0.14, 2.50), 0.006, bg_mats["timber"], (0.72, 0.68, -1.64))

    # Continuous dark earthen berm + foreground trench apron X=[-12,+48], Y=[-4,+35] + solid -8.0m perimeter skirt & floor
    bm_berm = bmesh.new()
    bmesh.ops.create_grid(bm_berm, x_segments=96, y_segments=48, size=1.0)
    for v in bm_berm.verts:
        x = -12.0 + (v.co.x + 1.0) * 30.0  # -12.0 .. +48.0m
        y = -4.0 + (v.co.y + 1.0) * 19.5   #  -4.0 .. +35.0m
        right_slope = max(0.0, (x - 2.45) / 5.0)
        left_slope = max(0.0, (-1.45 - x) / 3.8)
        front_trench = 1.0 - C.smoothstep(0.42, 0.96, y)
        back_dip = 1.55 * min(1.0, max(0.0, (y - 3.0) / 14.0)) ** 1.1
        z_base = -0.395 - 1.40 * (1.0 - math.exp(-right_slope * 1.15)) - 1.05 * (1.0 - math.exp(-left_slope)) - 1.65 * front_trench - back_dip
        undul = 0.16 * math.sin(x * 0.58 + y * 0.44) + 0.08 * math.cos(x * 1.45 - y * 1.15) + 0.03 * math.sin(x * 3.8 + y * 3.1)
        z_final = min(-0.405, z_base + undul * 0.22) if (-1.5 <= x <= 2.95 and 0.66 <= y <= 2.25) else min(-0.42, z_base + undul * (0.45 if y < 0.7 else 1.0))
        v.co = Vector((x, y, z_final))
    b_edges = [e for e in bm_berm.edges if e.is_boundary]
    ext = bmesh.ops.extrude_edge_only(bm_berm, edges=b_edges)
    for ele in ext["geom"]:
        if isinstance(ele, bmesh.types.BMVert):
            ele.co.z = -8.0
    bmesh.ops.create_grid(bm_berm, x_segments=4, y_segments=4, size=36.0, matrix=Matrix.Translation((18.0, 15.5, -8.0)))
    _link_mesh(col, "BG_Trench_Earthen_Berm", bm_berm, bg_mats["earth"], smooth=True, cast_shadow=True)

    # All 24 sandbags clamped strictly inside timber parapet top-deck X=[-1.455,+2.895] (ZERO floating spillover bags!)
    bag_specs = (
        (-0.98, 0.88, -0.309,   5.5,  0.8, -1.2, 0.215, 0.125, 0.054), (-0.54, 0.85, -0.308,  -4.2, -0.6,  1.5, 0.220, 0.128, 0.055),
        (-0.09, 0.87, -0.309,   3.4,  0.5, -0.8, 0.225, 0.126, 0.054), ( 0.36, 0.86, -0.308,  -5.8, -0.7,  1.1, 0.218, 0.128, 0.055),
        ( 0.81, 0.89, -0.309,   4.6,  0.6, -1.4, 0.222, 0.124, 0.054), ( 1.26, 0.87, -0.308,  -3.9, -0.5,  0.9, 0.216, 0.126, 0.055),
        ( 1.70, 0.89, -0.309,   5.8,  0.4, -1.1, 0.218, 0.124, 0.054), ( 2.14, 0.87, -0.308,  -4.5, -0.6,  1.0, 0.216, 0.125, 0.055),
        ( 2.58, 0.89, -0.309,   4.2,  0.8, -1.0, 0.218, 0.126, 0.054), (-0.74, 1.26, -0.307,  -6.5,  0.6,  1.2, 0.224, 0.130, 0.056),
        (-0.26, 1.24, -0.306,   4.8, -0.8, -1.0, 0.228, 0.128, 0.056), ( 0.22, 1.27, -0.307,  -4.4,  0.7,  1.4, 0.220, 0.130, 0.056),
        ( 0.70, 1.25, -0.306,   6.1, -0.6, -1.2, 0.226, 0.128, 0.056), ( 1.18, 1.28, -0.307,  -5.2,  0.5,  0.9, 0.220, 0.126, 0.055),
        ( 1.66, 1.26, -0.306,   4.4, -0.5, -1.1, 0.222, 0.128, 0.056), ( 2.14, 1.27, -0.307,  -3.8,  0.6,  1.0, 0.218, 0.126, 0.055),
        ( 2.58, 1.27, -0.307,   4.8,  0.7, -1.1, 0.218, 0.126, 0.055), (-0.76, 1.04, -0.242,  -2.8,  2.2, -3.5, 0.212, 0.122, 0.052),
        (-0.31, 1.03, -0.241,   3.5, -1.8,  2.8, 0.218, 0.124, 0.052), ( 0.14, 1.05, -0.242,  -3.2,  1.5, -2.4, 0.215, 0.122, 0.051),
        ( 0.59, 1.04, -0.241,   2.9, -2.0,  3.1, 0.216, 0.124, 0.052), ( 1.04, 1.06, -0.242,  -4.1,  1.6, -2.6, 0.212, 0.120, 0.051),
        ( 1.49, 1.04, -0.241,   3.6, -1.6,  2.4, 0.216, 0.122, 0.052), ( 1.94, 1.06, -0.242,  -3.4,  1.4, -2.2, 0.214, 0.122, 0.051),
    )
    for idx, (bx, by, bz, yaw, pitch, roll, sx, sy, sz) in enumerate(bag_specs, start=1):
        bm_bag = _build_sandbag_bm(sx, sy, sz, seed=idx * 29 + 11)
        _link_mesh(col, f"BG_Bench_Sandbag_{idx:02d}", bm_bag, bg_mats["burlap"], (bx, by, bz), (roll, pitch, yaw), smooth=True, cast_shadow=True, box_uv=True)

def _build_ridges_and_range_towers(col: Any, bg_mats: dict[str, Any]) -> list[Any]:
    """Rim-lit elevated nocturnal mountain ridges (X=[-18,+52], Y=+14..+28m) & slender range-tower warm tungsten beacons."""
    bm_near = bmesh.new()
    bmesh.ops.create_grid(bm_near, x_segments=76, y_segments=14, size=1.0)
    for v in bm_near.verts:
        x, y = 16.0 + v.co.x * 34.0, 14.5 + v.co.y * 2.45
        crest = math.exp(-((y - 15.0) / 1.9) ** 2)
        h = 1.15 * math.sin(x * 0.26 + 0.7) + 0.58 * math.cos(x * 0.58 - 0.4) + 0.28 * math.sin(x * 1.3 + y * 0.6)
        skirt = -6.0 * max(0.0, (12.4 - y) / 0.45)
        v.co = Vector((x, y, -3.25 + crest * (2.65 + h) + skirt))
    _link_mesh(col, "BG_RangeBerm_NearRidge", bm_near, bg_mats["ridge"])

    bm_far = bmesh.new()
    bmesh.ops.create_grid(bm_far, x_segments=96, y_segments=18, size=1.0)
    for v in bm_far.verts:
        x, y = 16.0 + v.co.x * 38.0, 23.5 + v.co.y * 3.6
        ridge = math.exp(-((y - 24.0) / 2.6) ** 2)
        peaks = (
            2.95 * math.exp(-((x + 6.5) / 4.2) ** 2) + 2.45 * math.exp(-((x - 1.2) / 3.4) ** 2)
            + 3.40 * math.exp(-((x - 9.8) / 4.8) ** 2) + 2.80 * math.exp(-((x - 19.5) / 5.2) ** 2)
            + 3.10 * math.exp(-((x - 32.0) / 5.8) ** 2) + 0.82 * math.sin(x * 0.34 - 0.5) + 0.44 * math.cos(x * 0.86 + y * 0.35)
        )
        skirt = -5.5 * max(0.0, (20.2 - y) / 0.45)
        v.co = Vector((x, y, -3.60 + ridge * (5.95 + peaks) + skirt))
    _link_mesh(col, "BG_Mountain_FarRidge", bm_far, bg_mats["ridge"])

    beacon_objs: list[Any] = []
    for idx, (bx, by, bz, mat_key) in enumerate(((-1.35, 16.5, -0.15, "beacon_warm"), (2.15, 18.0, 0.05, "beacon_warm"), (5.80, 17.0, -0.05, "beacon_red")), start=1):
        bm_t = bmesh.new()
        for dx in (-0.09, 0.09):
            bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Translation((dx, 0.0, -0.95)) @ Matrix.Diagonal((0.022, 0.022, 1.95, 1.0)))
        for hz in (-0.06, -0.45, -0.95, -1.45):
            bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Translation((0.0, 0.0, hz)) @ Matrix.Diagonal((0.24, 0.024, 0.020, 1.0)))
        bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=12, radius1=0.052, radius2=0.018, depth=0.028, matrix=Matrix.Translation((0.0, 0.0, 0.032)))
        _link_mesh(col, f"BG_RangeTower_{idx:02d}_Frame", bm_t, bg_mats["steel"], (bx, by, bz), smooth=False)
        bm_b = bmesh.new()
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.024)
        beacon_objs.append(_link_mesh(col, f"BG_RangeTower_{idx:02d}_Lamp", bm_b, bg_mats[mat_key], (bx, by, bz)))
    return beacon_objs


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 104.0, specular_factor: float = 0.46,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _create_sun(
    col: Any, name: str, rot_deg: tuple[float, float, float],
    energy: float = 2.4, angle_deg: float = 0.8, color: tuple[float, float, float] = (0.60, 0.78, 1.0),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode D 4K HDRI + moonlit midnight-indigo sky + slumped burlap sandbags + seamless berm + rim-lit ridges."""
    world = _build_nocturnal_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_range_materials(coord_obj, mats)
    _build_firing_bench_and_sandbags(col, bg_mats)
    beacons = _build_ridges_and_range_towers(col, bg_mats)

    lights: dict[str, Any] = {
        "moon": _create_sun(col, "Light_Nocturnal_Moon", (46.0, -26.0, -34.0), 2.8, 0.8, (0.62, 0.80, 1.0)),
        "top_rim": _create_area_light(col, "Light_Moon_TopRim", (0.18, 0.98, 1.15), (0.15, 0.0, 0.0), 22.0, (0.56, 0.78, 1.0), 1.55, 96.0, 0.56),
        "cutaway_key": _create_area_light(col, "Light_Cutaway_Key", (-0.42, -0.68, 0.62), (-0.10, 0.0, 0.0), 11.5, (0.84, 0.90, 1.0), 0.95, 86.0, 0.44),
        "under_bounce": _create_area_light(col, "Light_UnderBench_Bounce", (0.12, -0.64, -0.68), (0.10, 0.0, -0.01), 4.2, (0.48, 0.64, 0.84), 1.50, 114.0, 0.36),
        "downrange_fill": _create_area_light(col, "Light_Downrange_MoonFill", (1.28, -0.92, 0.92), (1.18, 0.0, 0.0), 14.5, (0.64, 0.82, 1.0), 1.45, 100.0, 0.50),
        "arc_rim": _create_area_light(col, "Light_NightArc_Rim", (3.35, 1.35, 1.45), (3.20, 0.0, 0.05), 24.0, (0.58, 0.78, 1.0), 2.10, 110.0, 0.54),
    }
    print(f"[Env] Built Mode D Moonlit Sky + 24 Grounded Burlap Sandbags + Vertical-Grain Posts + Continuous Berm + {len(beacons)} Towers", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "stars": [], "beacons": beacons}
