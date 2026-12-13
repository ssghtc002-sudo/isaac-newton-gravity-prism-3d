"""revolver_env.py — Mode C Sun-Baked Desert Stone Quarry 4K HDRI, PBR Depth & Golden-Hour Lighting (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import revolver_contract as C
import studio_animation as SA


def _build_quarry_world() -> Any:
    """Real 4K 32-bit `quarry_02` .exr HDRI with dual-branch LightPath IBL & golden-hour canyon camera BG."""
    world = bpy.data.worlds.new("Revolver_DesertQuarryWorld")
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
    hdri_id = C.ASSET_IDS.get("hdri_sky", "quarry_02")
    for res in (C.ASSET_IDS.get("hdri_res", "4k"), "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hdri_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    def _bg_branch(
        strength: float, rot_deg: tuple[float, float, float], fallback: tuple[float, float, float, float],
        tint: tuple[float, float, float, float], sat: float | None = None, val: float | None = None,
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
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs[0].default_value, mul.inputs[7].default_value = 1.0, tint
        nt.links.new(col_out, mul.inputs[6])
        nt.links.new(mul.outputs[2], bg.inputs["Color"])
        return bg

    # Non-camera IBL (0.92): warm golden quarry reflections rotated so flat -Y frame reflects rich rock midtones, not blown zenith.
    bg_ibl = _bg_branch(0.92, (0.0, 0.0, 38.0), (0.28, 0.22, 0.15, 1.0), (1.04, 0.92, 0.78, 1.0))
    # Camera-ray BG (0.96): sunlit quarry canyon rock ridge & warm golden sky behind +Y (water tower out of view).
    bg_cam = _bg_branch(0.96, (-3.5, 0.0, 12.0), (0.22, 0.17, 0.11, 1.0), (1.10, 0.86, 0.60, 1.0), sat=1.15, val=0.88)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0) -> Any:
    m = bpy.data.materials.new(name)
    if getattr(m, "node_tree", None) is None:
        m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    return m


def _pbr_mat(
    name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float,
    tint: tuple[float, float, float, float], fallback_rgba: tuple[float, float, float, float],
    fallback_rough: float, coord_obj: Any,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        return cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough)


def _build_quarry_materials(coord_obj: Any) -> dict[str, Any]:
    """2K box-projected Poly Haven PBR espresso-walnut bench, weathered sandstone boulders, floor & dust motes."""
    wood_id, rock_id = C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), C.ASSET_IDS.get("pbr_rock", "aerial_rocks_04")
    mats: dict[str, Any] = {
        "bench_timber": _pbr_mat("Mat_BG_EspressoBench", wood_id, 0.72, 0.90, 0.96, (0.13, 0.068, 0.032, 1.0), (0.048, 0.026, 0.014, 1.0), 0.84, coord_obj),
        "bench_shadow": _pbr_mat("Mat_BG_BenchUnderTrestle", wood_id, 0.68, 0.75, 0.98, (0.045, 0.024, 0.012, 1.0), (0.022, 0.012, 0.007, 1.0), 0.92, coord_obj),
        "sandstone": _pbr_mat("Mat_BG_QuarrySandstone", rock_id, 0.54, 1.05, 0.96, (0.64, 0.44, 0.27, 1.0), (0.28, 0.19, 0.11, 1.0), 0.88, coord_obj),
        "quarry_floor": _pbr_mat("Mat_BG_QuarryFloor", rock_id, 0.42, 0.90, 0.98, (0.28, 0.19, 0.12, 1.0), (0.14, 0.095, 0.058, 1.0), 0.92, coord_obj),
        "desert_sand": _pbr_mat("Mat_BG_Beat5_DesertSand", rock_id, 1.85, 0.92, 0.98, (0.76, 0.58, 0.38, 1.0), (0.34, 0.24, 0.14, 1.0), 0.94, coord_obj),
        "bench_iron": _simple_mat("Mat_BG_BenchIron", (0.028, 0.024, 0.020, 1.0), 0.52, met=0.84),
    }
    # Break up Beat-5 desert sand tiling via dual-scale noise-blended Mapping A (1.8) vs rotated Mapping B (0.65, 37 deg)
    ds_mat = mats["desert_sand"]
    nt_d = ds_mat.node_tree if ds_mat else None
    bsdf_d = next((n for n in nt_d.nodes if n.type == "BSDF_PRINCIPLED"), None) if nt_d else None
    mp_a = next((n for n in nt_d.nodes if n.type == "MAPPING"), None) if nt_d else None
    tc_src = mp_a.inputs["Vector"].links[0].from_socket if (mp_a and mp_a.inputs["Vector"].is_linked) else None
    if bsdf_d is not None and mp_a is not None and tc_src is not None:
        mp_a.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
        mp_b, ns_tile, mr_tile = (nt_d.nodes.new(t) for t in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
        mp_b.inputs["Scale"].default_value, mp_b.inputs["Rotation"].default_value = (0.65, 0.65, 0.65), (0.0, 0.0, math.radians(37.0))
        ns_tile.inputs["Scale"].default_value, ns_tile.inputs["Detail"].default_value, ns_tile.inputs["Roughness"].default_value = 0.35, 4.0, 0.55
        mr_tile.clamp, mr_tile.inputs["From Min"].default_value, mr_tile.inputs["From Max"].default_value = True, 0.32, 0.68
        for a, b in ((tc_src, mp_b.inputs["Vector"]), (tc_src, ns_tile.inputs["Vector"]), (ns_tile.outputs["Fac"], mr_tile.inputs["Value"])):
            nt_d.links.new(a, b)
        for tex_a in [n for n in nt_d.nodes if n.type == "TEX_IMAGE" and n.image is not None and n.outputs["Color"].is_linked]:
            targets = [lk.to_socket for lk in list(tex_a.outputs["Color"].links)]
            tex_b, mx_ab = nt_d.nodes.new("ShaderNodeTexImage"), nt_d.nodes.new("ShaderNodeMix")
            tex_b.image, tex_b.projection, tex_b.projection_blend, mx_ab.data_type = tex_a.image, tex_a.projection, tex_a.projection_blend, "RGBA"
            for lk in list(tex_a.outputs["Color"].links):
                nt_d.links.remove(lk)
            for a, b in ((mp_b.outputs["Vector"], tex_b.inputs["Vector"]), (mr_tile.outputs["Result"], mx_ab.inputs[0]), (tex_a.outputs["Color"], mx_ab.inputs[6]), (tex_b.outputs["Color"], mx_ab.inputs[7])):
                nt_d.links.new(a, b)
            for dst in targets:
                nt_d.links.new(mx_ab.outputs[2], dst)
        ns_d, vr_d, mx_d, bp_d = (nt_d.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeMix", "ShaderNodeBump"))
        ns_d.inputs["Scale"].default_value, ns_d.inputs["Detail"].default_value, ns_d.inputs["Roughness"].default_value = 180.0, 10.0, 0.75
        vr_d.inputs["Scale"].default_value, mx_d.data_type, mx_d.inputs[0].default_value = 95.0, "FLOAT", 0.42
        bp_d.inputs["Strength"].default_value, bp_d.inputs["Distance"].default_value = 0.48, 0.008
        n_in = bsdf_d.inputs["Normal"]
        if n_in.is_linked:
            prev_n = n_in.links[0].from_socket
            nt_d.links.remove(n_in.links[0])
            nt_d.links.new(prev_n, bp_d.inputs["Normal"])
        for a, b in ((tc_src, ns_d.inputs["Vector"]), (tc_src, vr_d.inputs["Vector"]), (ns_d.outputs["Fac"], mx_d.inputs[2]), (vr_d.outputs["Distance"], mx_d.inputs[3]), (mx_d.outputs[0], bp_d.inputs["Height"]), (bp_d.outputs["Normal"], n_in)):
            nt_d.links.new(a, b)

    m_dust = bpy.data.materials.new("Mat_BG_DesertDustMote")
    m_dust.use_nodes = True
    nt = m_dust.node_tree
    nt.nodes.clear()
    out, bsdf, lp, tr, mix_sh = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Alpha"].default_value = (1.0, 0.78, 0.40, 1.0), 0.60, 0.42
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (1.0, 0.74, 0.34, 1.0), 0.65
    for a, b in ((lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"]), (bsdf.outputs["BSDF"], mix_sh.inputs[1]), (tr.outputs["BSDF"], mix_sh.inputs[2]), (mix_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    mats["dust_mote"] = m_dust
    return mats


def _link_mesh(
    col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), False
    col.objects.link(obj)
    return obj


def _build_shooting_bench(col: Any, bg_mats: dict[str, Any]) -> list[Any]:
    """Dark espresso-walnut timber shooting bench (Y=+0.55..+2.20m, Z=-0.18..-0.32m) + shaded trestle base."""
    rng, objs = random.Random(35711), []

    def _plank(name: str, dims: tuple[float, float, float], loc: tuple[float, float, float], rot: tuple[float, float, float], mat: Any, bev: float = 0.007) -> Any:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES")
        return _link_mesh(col, name, bm, mat, loc, rot, smooth=False)

    # 5 weathered espresso-walnut tabletop planks spanning Y = +0.55..+2.20m, top Z = -0.185..-0.194m
    for idx, py in enumerate((0.715, 1.045, 1.375, 1.705, 2.035), start=1):
        pz = -0.214 + rng.uniform(-0.003, 0.003)
        rot = (rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3), rng.uniform(-0.25, 0.25))
        objs.append(_plank(f"BG_Bench_Plank_{idx:02d}", (4.40, 0.318, 0.054), (0.0, py, pz), rot, bg_mats["bench_timber"]))

    # Heavy beveled front apron (Z=-0.24..-0.32m) + recessed shaded timber trestle skirt grounding lower third
    objs.append(_plank("BG_Bench_FrontApron", (4.36, 0.068, 0.072), (0.0, 0.588, -0.282), (0.0, 0.0, 0.0), bg_mats["bench_timber"], 0.005))
    objs.append(_plank("BG_Bench_TrestleSkirt", (4.30, 0.090, 0.720), (0.0, 0.680, -0.680), (0.0, 0.0, 0.0), bg_mats["bench_shadow"], 0.006))
    for idx, lx in enumerate((-0.78, 0.84), start=1):
        objs.append(_plank(f"BG_Bench_LegPost_{idx:02d}", (0.115, 0.115, 0.720), (lx, 0.655, -0.680), (0.0, 0.0, 0.0), bg_mats["bench_timber"], 0.005))
        objs.append(_plank(f"BG_Bench_IronStrap_{idx:02d}", (0.160, 0.012, 0.054), (lx, 0.556, -0.280), (0.0, 0.0, 0.0), bg_mats["bench_iron"], 0.002))
    return objs


def _build_quarry_ground_and_boulders(col: Any, bg_mats: dict[str, Any]) -> list[Any]:
    """Quarry range floor (Y=+1.4..+10.0m) + 4 sculpted subdiv=3 sandstone boulders (Y=+3.5..+8.0m)."""
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=38, y_segments=26, size=1.0)
    for v in bm_g.verts:
        x, y = v.co.x * 6.4, 5.7 + v.co.y * 4.3  # spans Y = +1.4m .. +10.0m
        shelf = 0.52 / (1.0 + math.exp(-(y - 6.8) * 0.95))
        ripple = 0.055 * math.sin(x * 0.95 + y * 0.72) + 0.032 * math.cos(x * 2.3 - y * 1.6)
        v.co = Vector((x, y, -0.92 + shelf + ripple))
    floor = _link_mesh(col, "BG_Quarry_RangeFloor", bm_g, bg_mats["quarry_floor"], smooth=True)

    # 4 natural sculpted weathered sandstone quarry boulders (subdiv=3 crag displacement, 2K box PBR)
    specs = (
        (-1.38, 3.85, -0.44, (0.96, 0.72, 0.58), (4.0, -6.0, 22.0), 1.3),
        (1.52, 4.55, -0.38, (1.08, 0.80, 0.64), (-5.0, 7.0, -34.0), 2.7),
        (-0.88, 6.45, -0.18, (1.58, 1.08, 0.92), (3.0, 5.0, 48.0), 4.1),
        (1.34, 7.75, -0.06, (1.82, 1.18, 1.04), (-4.0, -5.0, -18.0), 5.9),
    )
    boulders: list[Any] = []
    for idx, (bx, by, bz, scl, rot, seed) in enumerate(specs, start=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        sx, sy, sz = scl
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            strata = 0.095 * math.sin(uz * 7.5 + seed) + 0.055 * math.cos(ux * 4.2 + uy * 3.8 + seed)
            crag = 0.13 * math.sin(ux * 3.1 - uz * 2.6 + seed * 1.7) * math.cos(uy * 2.9 + seed)
            rad_mul = 1.0 + strata + crag
            v.co = Vector((ux * sx * rad_mul, uy * sy * rad_mul, uz * sz * rad_mul * (0.68 if uz < -0.35 else 1.0)))
        boulders.append(_link_mesh(col, f"BG_Quarry_Boulder_{idx:02d}", bm, bg_mats["sandstone"], (bx, by, bz), rot, smooth=True))
    return [floor, *boulders]


def _build_beat5_desert_range(col: Any, bg_mats: dict[str, Any]) -> list[Any]:
    """Seamless Beat-5 desert floor (Z=-1.720 pad) with undulating rear berm into cliff + 3 deeply grounded boulders."""
    bm_d = bmesh.new()
    bmesh.ops.create_grid(bm_d, x_segments=68, y_segments=68, size=1.0)
    for v in bm_d.verts:
        x, y = 7.0 + v.co.x * 11.5, 5.0 + v.co.y * 17.0  # X=[-4.5..+18.5], Y=[-12..+22]
        ridge = 0.62 * math.sin(x * 0.34 + 0.6) + 0.36 * math.cos(x * 0.78 - 1.1) + 0.22 * math.sin(x * 1.62 + 2.2)
        berm = (2.68 + ridge) * (C.smoothstep(5.2, 21.2, y) ** 1.22)
        und = (0.045 * math.sin(x * 0.55 + y * 0.42) + 0.024 * math.cos(x * 1.4 - y * 1.1)) * C.smoothstep(1.2, 3.2, math.hypot(x - 1.65, y))
        berm_crag = (0.16 * math.sin(x * 0.92 + y * 0.58) + 0.10 * math.cos(x * 2.1 - y * 1.3)) * C.smoothstep(5.0, 14.5, y)
        v.co = Vector((x, y, -1.720 + berm + und + berm_crag))
    sand_floor = _link_mesh(col, "BG_Beat5_DesertFloor", bm_d, bg_mats["desert_sand"], smooth=True)
    sand_floor.visible_shadow = True
    objs, b_specs = [sand_floor], (
        (-0.85, 7.20, -1.56, (1.30, 0.94, 0.76), (3.0, -5.0, 18.0), 1.9, False),
        ( 4.05, 8.80, -1.32, (1.42, 1.08, 0.96), (-6.0, 9.0, -34.0), 3.7, True),
        ( 1.95, 11.60, -0.90, (2.15, 1.40, 1.08), (2.0, 4.0, 42.0), 5.3, False),
    )
    for idx, (bx, by, bz, (sx, sy, sz), rot, seed, jagged) in enumerate(b_specs, start=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            rad = 1.0 + 0.10 * math.sin(uz * 6.8 + seed) + 0.12 * math.sin(ux * 3.1 - uz * 2.5 + seed) * math.cos(uy * 2.8 + seed)
            if jagged:
                rad += 0.18 * math.sin(ux * 2.4 + uz * 3.2 + 0.9) * math.cos(uy * 2.3 - 0.6) + 0.12 * math.cos(ux * 4.5 - uy * 3.4 + seed)
                ux = ux * (1.0 - 0.24 * max(0.0, uz)) - 0.16 * max(0.0, uz)
            sk = 1.14 if uz < -0.15 else 1.0
            v.co = Vector((ux * sx * rad * sk, uy * sy * rad * sk, uz * sz * rad * (0.78 if uz < -0.35 else 1.0)))
        bo = _link_mesh(col, f"BG_Beat5_Boulder_{idx:02d}", bm, bg_mats["sandstone"], (bx, by, bz), rot, smooth=True)
        bo.visible_shadow = True
        objs.append(bo)
    return objs


def _build_desert_dust_motes(col: Any, bg_mats: dict[str, Any]) -> Any:
    """28 sunlit warm desert dust motes (Y=+0.45..+2.0m) drifting slowly across frames 1..960."""
    rng, bm = random.Random(35728), bmesh.new()
    for _ in range(28):
        px, py, pz = rng.uniform(-0.46, 0.54), rng.uniform(0.45, 2.00), rng.uniform(-0.15, 0.34)
        rad = rng.uniform(0.0010, 0.0020)
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((rad, rad, rad * 0.85, 1.0)))
    motes = _link_mesh(col, "BG_Desert_DustMotes", bm, bg_mats["dust_mote"], smooth=True)
    motes.location, motes.rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    motes.keyframe_insert(data_path="location", frame=1)
    motes.keyframe_insert(data_path="rotation_euler", frame=1)
    motes.location, motes.rotation_euler = (0.034, 0.012, 0.026), (0.0, 0.0, math.radians(1.8))
    motes.keyframe_insert(data_path="location", frame=C.TOTAL_FRAMES)
    motes.keyframe_insert(data_path="rotation_euler", frame=C.TOTAL_FRAMES)
    return motes


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 104.0, specular_factor: float = 0.45,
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
    energy: float = 4.2, angle_deg: float = 1.0, color: tuple[float, float, float] = (1.0, 0.88, 0.68),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `quarry_02` HDRI, Mode C Desert Stone Quarry PBR depth & 6 golden-hour cinema lights."""
    del mats
    world = _build_quarry_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_quarry_materials(coord_obj)

    bench = _build_shooting_bench(col, bg_mats)
    boulders = _build_quarry_ground_and_boulders(col, bg_mats)
    beat5_range = _build_beat5_desert_range(col, bg_mats)
    dust_motes = _build_desert_dust_motes(col, bg_mats)

    # STRICT BEAT 1-4 PRESERVATION: bench & Beats 1-4 quarry floor visible f=1..879; seamless Beat-5 desert range visible f=880..960!
    for obj in (*bench, *boulders):
        SA.keyframe_visibility(obj, [(1, 879)], total_frames=C.TOTAL_FRAMES)
    for obj in beat5_range:
        SA.keyframe_visibility(obj, [(880, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Desert_Sun", (64.0, -24.0, -32.0), 4.2, 1.0, (1.0, 0.88, 0.68)),
        "clockwork_key": _create_area_light(col, "Light_Clockwork_SideKey", (-0.42, -0.44, 0.54), (-0.032, 0.0, -0.025), 8.5, (1.0, 0.90, 0.72), 0.65, 86.0, 0.16),
        "sky_rim": _create_area_light(col, "Light_DesertSky_TopRim", (0.04, 0.68, 0.96), (0.01, 0.0, 0.005), 18.0, (0.55, 0.78, 1.0), 1.25, 100.0, 0.36),
        "bench_bounce": _create_area_light(col, "Light_Bench_WarmBounce", (-0.04, -0.52, -0.68), (-0.02, 0.0, -0.032), 5.0, (1.0, 0.78, 0.52), 1.15, 110.0, 0.16),
        "gap_fill": _create_area_light(col, "Light_CylinderGap_RimFill", (0.24, -0.46, 0.34), (C.CYL_GAP_X, 0.0, -0.006), 5.5, (1.0, 0.92, 0.76), 0.58, 74.0, 0.18),
        "muzzle_rim": _create_area_light(col, "Light_Muzzle_RimFill", (0.44, 0.48, 0.28), (C.MUZZLE_X - 0.03, 0.0, 0.004), 12.0, (1.0, 0.84, 0.58), 0.88, 86.0, 0.44),
    }
    print(f"[Env] Built 4K quarry_02 HDRI + Mode C Quarry (f=1..879) + Seamless Beat-5 Desert Range (f=880..960) + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "bench": bench, "boulders": boulders, "beat5_range": beat5_range, "dust_motes": dust_motes}
