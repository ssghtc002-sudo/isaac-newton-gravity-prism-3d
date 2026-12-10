"""vector_env.py — Mode C/A Aerospace Ballistics Hangar 4K HDRI, PBR Rig & 6-Light Setup (<= 300 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import vector_contract as C


def _build_hangar_world() -> Any:
    """Real 4K 32-bit `hangar_interior` .exr HDRI with dual-branch IBL (1.48) & camera bay BG (0.88)."""
    world = bpy.data.worlds.new("Vector_AerospaceHangarWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = (
        nt.nodes.new("ShaderNodeOutputWorld"),
        nt.nodes.new("ShaderNodeLightPath"),
        nt.nodes.new("ShaderNodeMixShader"),
    )

    exr_img = None
    hdri_id = C.ASSET_IDS.get("hdri_sky", "hangar_interior")
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hdri_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    def _bg_branch(
        strength: float, rot_deg: tuple[float, float, float], fallback: tuple[float, float, float, float],
        sat: float | None = None, val: float | None = None,
    ) -> Any:
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        if exr_img is None:
            bg.inputs["Color"].default_value = fallback
            return bg
        tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot_deg)
        env.image = exr_img
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        col_out = env.outputs["Color"]
        if sat is not None and val is not None:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, sat, val
            nt.links.new(col_out, hsv.inputs["Color"])
            col_out = hsv.outputs["Color"]
        nt.links.new(col_out, bg.inputs["Color"])
        return bg

    # Non-camera IBL (1.48) throws cool steel-blue skylight + warm hangar lamps on tungsten & sapphire
    bg_ibl = _bg_branch(1.48, (0.0, 0.0, -28.0), (0.14, 0.20, 0.28, 1.0))
    # Camera-ray BG (0.88) frames steel hangar roof trusses & soft sunlit bay depth behind +Y
    bg_cam = _bg_branch(0.88, (-7.0, 0.0, 56.0), (0.04, 0.06, 0.09, 1.0), sat=1.10, val=0.82)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.14, emit: float = 0.0,
) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m


def _pbr_mat(
    name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float,
    tint: tuple[float, float, float, float], met: float, coat: float, coat_rough: float,
    fallback_rgba: tuple[float, float, float, float], fallback_rough: float, coord_obj: Any,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            if not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = met
            if coat > 0.0 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough, met=met, coat=coat, coat_rough=coat_rough)


def _brushed_anodized_mat(
    name: str, base_lo: tuple[float, float, float, float], base_hi: tuple[float, float, float, float],
    met: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_rough: float,
    brush_scale: tuple[float, float, float], bump_str: float, coord_obj: Any,
) -> Any:
    """Smooth matte-anodized brushed CNC metal (local-space Noise, ZERO diamond tread, ZERO Voronoi)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc, mp, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    if coord_obj is not None:
        tc.object = coord_obj
    mp.inputs["Scale"].default_value = brush_scale
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.2, 7.0, 0.56
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = base_lo, base_hi
    nt.links.new(ns.outputs["Fac"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.20, 0.80
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = r_lo, r_hi
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = met
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, 0.00018
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _build_hangar_materials(coord_obj: Any) -> dict[str, Any]:
    """Smooth matte-anodized aerospace bench/rail metal + 2K hangar concrete, columns, laser & bokeh orbs."""
    concrete_id = C.ASSET_IDS.get("pbr_concrete", "concrete_floor_worn_001")
    mats: dict[str, Any] = {
        "bench_metal": _brushed_anodized_mat("Mat_BG_AnodizedBench", (0.034, 0.039, 0.045, 1.0), (0.046, 0.051, 0.059, 1.0), 0.84, 0.30, 0.38, 0.45, 0.12, 0.22, (16.0, 180.0, 180.0), 0.040, coord_obj),
        "rail_steel": _brushed_anodized_mat("Mat_BG_RecoilRailSteel", (0.115, 0.132, 0.155, 1.0), (0.155, 0.175, 0.205, 1.0), 0.92, 0.20, 0.28, 0.52, 0.14, 0.14, (14.0, 220.0, 220.0), 0.032, coord_obj),
        "concrete": _pbr_mat("Mat_BG_HangarConcrete", concrete_id, 0.55, 0.85, 0.88, (0.12, 0.14, 0.17, 1.0), 0.0, 0.18, 0.30, (0.030, 0.034, 0.040, 1.0), 0.68, coord_obj),
        "column_steel": _simple_mat("Mat_BG_HangarColumn", (0.036, 0.045, 0.058, 1.0), 0.42, met=0.86),
        "lamp_hood": _simple_mat("Mat_BG_BayLampHood", (0.022, 0.026, 0.034, 1.0), 0.40, met=0.88),
        "tick_mark": _simple_mat("Mat_BG_RecoilTick", (0.34, 0.44, 0.52, 1.0), 0.30, met=0.82, emit=0.22),
        "amber_orb": _simple_mat("Mat_BG_WorkLamp2800K", (1.0, 0.36, 0.05, 1.0), 0.10, emit=7.2),
        "cyan_orb": _simple_mat("Mat_BG_BayLamp6800K", (0.16, 0.70, 1.0, 1.0), 0.10, emit=6.6),
    }

    # Subtle glowing horizontal laser alignment line with mandatory LightPath shadow-ray bypass
    m_las = bpy.data.materials.new("Mat_BG_LaserAlignLine")
    m_las.use_nodes = True
    lnt = m_las.node_tree
    lnt.nodes.clear()
    lout, lem, llp, ltr, lmix = (
        lnt.nodes.new("ShaderNodeOutputMaterial"), lnt.nodes.new("ShaderNodeEmission"),
        lnt.nodes.new("ShaderNodeLightPath"), lnt.nodes.new("ShaderNodeBsdfTransparent"), lnt.nodes.new("ShaderNodeMixShader"),
    )
    lem.inputs["Color"].default_value, lem.inputs["Strength"].default_value = (0.08, 0.90, 1.0, 1.0), 5.2
    lnt.links.new(llp.outputs["Is Shadow Ray"], lmix.inputs["Fac"])
    lnt.links.new(lem.outputs["Emission"], lmix.inputs[1])
    lnt.links.new(ltr.outputs["BSDF"], lmix.inputs[2])
    lnt.links.new(lmix.outputs["Shader"], lout.inputs["Surface"])
    mats["laser_line"] = m_las
    return mats


def _link_mesh(
    col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), False
    col.objects.link(obj)
    return obj


def _add_beveled_box(
    col: Any, name: str, dims: tuple[float, float, float], mat: Any,
    loc: tuple[float, float, float], bevel_m: float = 0.004, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_m, segments=2, affect="EDGES")
    return _link_mesh(col, name, bm, mat, loc=loc, rot_deg=rot_deg, smooth=False)


def _build_ballistics_bench(col: Any, bg_mats: dict[str, Any]) -> None:
    """Dark charcoal anodized ballistics test bench & recoil-measurement rail (Z=-0.26..-0.38, Y=+0.45..+1.8m)."""
    _add_beveled_box(col, "BG_Ballistics_BenchDeck", (3.40, 1.33, 0.080), bg_mats["bench_metal"], (0.08, 1.135, -0.340), 0.006)
    _add_beveled_box(col, "BG_Ballistics_BenchApron", (3.34, 0.055, 0.068), bg_mats["rail_steel"], (0.08, 0.485, -0.342), 0.004)
    for idx, (lx, ly) in enumerate(((-1.35, 0.66), (1.48, 0.66), (-1.35, 1.62), (1.48, 1.62)), start=1):
        _add_beveled_box(col, f"BG_Bench_Leg_{idx}", (0.095, 0.095, 0.72), bg_mats["column_steel"], (lx, ly, -0.74), 0.005)

    # Precision linear recoil-measurement rail (Y=+0.45..+0.64m, Z=-0.30..-0.26m)
    _add_beveled_box(col, "BG_RecoilRail_Base", (2.72, 0.16, 0.022), bg_mats["bench_metal"], (0.08, 0.545, -0.289), 0.003)
    for idx, ry in enumerate((0.495, 0.595), start=1):
        bm_rod = bmesh.new()
        bmesh.ops.create_cone(bm_rod, cap_ends=True, cap_tris=False, segments=24, radius1=0.009, radius2=0.009, depth=2.66)
        _link_mesh(col, f"BG_RecoilRail_GuideRod_{idx}", bm_rod, bg_mats["rail_steel"], (0.08, ry, -0.269), (0.0, 90.0, 0.0))

    for idx, cx in enumerate((-0.44, 0.54), start=1):
        _add_beveled_box(col, f"BG_RecoilRail_Carriage_{idx}", (0.11, 0.175, 0.036), bg_mats["rail_steel"], (cx, 0.545, -0.278), 0.003)
    for i in range(25):
        h = 0.014 if i % 4 == 0 else 0.008
        _add_beveled_box(col, f"BG_RecoilScale_Tick_{i + 1:02d}", (0.004, 0.004, h), bg_mats["tick_mark"], (-0.96 + i * 0.088, 0.456, -0.286), 0.0006)


def _build_laser_and_floor(col: Any, bg_mats: dict[str, Any]) -> Any:
    """Horizontal laser alignment sightline (Z=0.0, Y=+0.30m) + 2K concrete hangar floor (Y=+0.40..+9.0m)."""
    bm_las = bmesh.new()
    bmesh.ops.create_cone(bm_las, cap_ends=True, cap_tris=False, segments=16, radius1=0.0008, radius2=0.0008, depth=2.10)
    laser_obj = _link_mesh(col, "BG_Laser_AlignmentLine", bm_las, bg_mats["laser_line"], (0.14, 0.30, 0.0), (0.0, 90.0, 0.0))

    for tag, mx in (("Emitter", -0.92), ("Sensor", 1.20)):
        _add_beveled_box(col, f"BG_Laser_{tag}_Mast", (0.028, 0.028, 0.34), bg_mats["column_steel"], (mx, 0.455, -0.14), 0.003)
        _add_beveled_box(col, f"BG_Laser_{tag}_Arm", (0.024, 0.165, 0.024), bg_mats["rail_steel"], (mx, 0.375, 0.0), 0.002)
        bm_opt = bmesh.new()
        bmesh.ops.create_cone(bm_opt, cap_ends=True, cap_tris=False, segments=24, radius1=0.015, radius2=0.015, depth=0.055)
        _link_mesh(col, f"BG_Laser_{tag}_Optic", bm_opt, bg_mats["rail_steel"], (mx, 0.30, 0.0), (0.0, 90.0, 0.0))

    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=16, y_segments=16, size=1.0)
    for v in bm_fl.verts:
        v.co = Vector((v.co.x * 6.5, 4.70 + v.co.y * 4.30, -1.10))
    _link_mesh(col, "BG_Hangar_ConcreteFloor", bm_fl, bg_mats["concrete"], smooth=True)
    return laser_obj


def _build_columns_and_lamps(col: Any, bg_mats: dict[str, Any]) -> None:
    """Distant hangar steel I-beam columns, trusses & 2800K amber / 6800K cyan bokeh orbs (Y=+3.0..+8.5m)."""
    col_specs = ((-1.65, 3.25), (1.78, 3.35), (-2.35, 5.55), (2.48, 5.65), (-2.95, 8.10), (3.10, 8.20))
    for idx, (cx, cy) in enumerate(col_specs, start=1):
        _add_beveled_box(col, f"BG_Hangar_ColWeb_{idx:02d}", (0.09, 0.24, 3.90), bg_mats["column_steel"], (cx, cy, 0.85), 0.006)
        _add_beveled_box(col, f"BG_Hangar_ColFlangeF_{idx:02d}", (0.24, 0.045, 3.90), bg_mats["column_steel"], (cx, cy - 0.11, 0.85), 0.005)
        _add_beveled_box(col, f"BG_Hangar_ColFlangeB_{idx:02d}", (0.24, 0.045, 3.90), bg_mats["column_steel"], (cx, cy + 0.11, 0.85), 0.005)

    for idx, (ty, tz) in enumerate(((3.85, 1.62), (6.45, 1.88)), start=1):
        _add_beveled_box(col, f"BG_Hangar_TrussChordT_{idx}", (7.6, 0.14, 0.10), bg_mats["column_steel"], (0.0, ty, tz + 0.24), 0.006)
        _add_beveled_box(col, f"BG_Hangar_TrussChordB_{idx}", (7.6, 0.14, 0.10), bg_mats["column_steel"], (0.0, ty, tz - 0.24), 0.006)

    # Warm amber (2800K) + cool cyan (6800K) suspended bay work-lamp bokeh orbs at Y=+3.1..+8.3m
    lamp_specs = (
        (-1.12, 3.20, 0.56, 0.062, "amber_orb"), ( 1.18, 3.35, 0.68, 0.064, "cyan_orb"),
        (-0.56, 4.95, 0.92, 0.074, "cyan_orb"),  ( 0.48, 5.25, 0.58, 0.070, "amber_orb"),
        (-1.75, 6.35, 0.44, 0.082, "amber_orb"), ( 1.86, 6.65, 0.48, 0.084, "cyan_orb"),
        (-0.96, 7.95, 1.18, 0.095, "amber_orb"), ( 0.86, 8.30, 1.24, 0.098, "cyan_orb"),
    )
    for idx, (lx, ly, lz, rad, mkey) in enumerate(lamp_specs, start=1):
        rod_h = max(0.35, 2.35 - (lz + rad * 1.1))
        bm_rod = bmesh.new()
        bmesh.ops.create_cone(bm_rod, cap_ends=True, cap_tris=False, segments=10, radius1=0.009, radius2=0.009, depth=rod_h)
        _link_mesh(col, f"BG_BayLamp_Rod_{idx:02d}", bm_rod, bg_mats["lamp_hood"], (lx, ly, lz + rad * 1.1 + rod_h * 0.5))
        bm_hd = bmesh.new()
        bmesh.ops.create_cone(bm_hd, cap_ends=True, cap_tris=False, segments=20, radius1=rad * 1.45, radius2=rad * 0.55, depth=rad * 0.95)
        _link_mesh(col, f"BG_BayLamp_Hood_{idx:02d}", bm_hd, bg_mats["lamp_hood"], (lx, ly, lz + rad * 0.85))
        bm_orb = bmesh.new()
        bmesh.ops.create_icosphere(bm_orb, subdivisions=3, radius=rad)
        _link_mesh(col, f"BG_BayLamp_BokehOrb_{idx:02d}", bm_orb, bg_mats[mkey], (lx, ly, lz))


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 108.0, specular_factor: float = 0.45,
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


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `hangar_interior` HDRI, Aerospace Ballistics Rig & 6-light hangar cinema rig."""
    del mats
    world = _build_hangar_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_hangar_materials(coord_obj)

    _build_ballistics_bench(col, bg_mats)
    laser_line = _build_laser_and_floor(col, bg_mats)
    _build_columns_and_lamps(col, bg_mats)

    lights: dict[str, Any] = {
        "skylight_key": _create_area_light(col, "Light_Hangar_SkylightKey", (-0.18, -0.68, 1.05), (-0.02, 0.0, -0.04), 16.0, (0.86, 0.94, 1.0), 1.45, 108.0, 0.48),
        "worklamp_side_key": _create_area_light(col, "Light_SuperV_WarmSideKey", (-0.42, -0.78, 0.24), (-0.034, 0.0, -0.068), 13.0, (1.0, 0.86, 0.68), 0.95, 95.0, 0.50),
        "steel_top_rim": _create_area_light(col, "Light_Hangar_SteelTopRim", (0.05, 0.82, 0.96), (-0.02, 0.0, 0.02), 25.0, (0.76, 0.89, 1.0), 1.50, 102.0, 0.54),
        "aluminum_bounce": _create_area_light(col, "Light_Rig_AluminumBounce", (-0.04, -0.52, -0.68), (-0.03, 0.0, -0.08), 7.0, (0.78, 0.86, 0.94), 1.40, 118.0, 0.35),
        "muzzle_key": _create_area_light(col, "Light_Downrange_MuzzleKey", (0.58, -0.74, 0.66), (0.24, 0.0, 0.0), 16.0, (1.0, 0.92, 0.80), 1.10, 100.0, 0.45),
        "muzzle_rim": _create_area_light(col, "Light_Downrange_MuzzleRim", (0.62, 0.78, 0.42), (0.22, 0.0, -0.02), 18.5, (0.84, 0.93, 1.0), 1.15, 104.0, 0.50),
    }
    print(f"[Env] Built 4K hangar_interior HDRI + Aerospace Ballistics Hangar Rig + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "laser_line": laser_line}
