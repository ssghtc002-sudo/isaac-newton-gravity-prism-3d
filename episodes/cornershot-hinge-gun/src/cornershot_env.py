"""cornershot_env.py — Mode C Urban Tactical Concrete Courtyard HDRI, Corner Pillar & Lighting (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cornershot_contract as C


def _build_courtyard_world() -> Any:
    """Real 4K `courtyard` .exr HDRI: sharp metallic IBL (1.42) + sunlit architecture camera BG (0.92)."""
    world = bpy.data.worlds.new("CornerShot_CourtyardWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")

    exr_img, hdri_id = None, C.ASSET_IDS.get("hdri_sky", "courtyard")
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hdri_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    def _branch(strength: float, rot_deg: tuple[float, float, float], fallback: tuple[float, float, float, float], sat: float | None = None, val: float | None = None) -> Any:
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        if exr_img is None:
            bg.inputs["Color"].default_value = fallback
            return bg
        tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp.inputs["Rotation"].default_value, env.image = tuple(math.radians(a) for a in rot_deg), exr_img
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

    bg_ibl = _branch(1.42, (0.0, 0.0, -42.0), (0.26, 0.30, 0.34, 1.0))
    bg_cam = _branch(0.92, (-2.5, 0.0, -76.0), (0.14, 0.17, 0.21, 1.0), sat=1.12, val=0.85)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.08, emit: float = 0.0) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m


def _pbr_mat(name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float, tint: tuple[float, float, float, float], coat: float, coat_rough: float, fb_rgba: tuple[float, float, float, float], fb_rough: float, coord_obj: Any) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None and coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fb_rgba, fb_rough, coat=coat, coat_rough=coat_rough)


def _add_urban_grime(mat: Any, coord_obj: Any) -> None:
    """Layer local-space urban grime noise + Cycles Ambient Occlusion darkening onto hero concrete."""
    nt, bsdf = mat.node_tree, mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    bc_in = bsdf.inputs["Base Color"]
    src_sock = bc_in.links[0].from_socket if bc_in.is_linked else None
    tc, ns, ao, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB")
    if coord_obj is not None:
        tc.object = coord_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.4, 8.0, 0.68
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.24
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.24, (0.42, 0.41, 0.39, 1.0)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.76, (1.0, 0.99, 0.97, 1.0)
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], ramp.inputs["Fac"])
    mg, ma = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
    mg.data_type, mg.blend_type, mg.inputs[0].default_value = "RGBA", "MULTIPLY", 0.52
    ma.data_type, ma.blend_type, ma.inputs[0].default_value = "RGBA", "MULTIPLY", 0.62
    if src_sock is not None:
        nt.links.remove(bc_in.links[0])
        nt.links.new(src_sock, mg.inputs[6])
    else:
        mg.inputs[6].default_value = tuple(bc_in.default_value)
    nt.links.new(ramp.outputs["Color"], mg.inputs[7])
    nt.links.new(mg.outputs[2], ma.inputs[6])
    nt.links.new(ao.outputs["Color"], ma.inputs[7])
    nt.links.new(ma.outputs[2], bc_in)


def _build_courtyard_materials(coord_obj: Any) -> dict[str, Any]:
    """Poly Haven 2K concrete & dark wet asphalt PBR + rebar, anchor iron, amber lamp & sunlit dust."""
    conc_id, asph_id = C.ASSET_IDS.get("pbr_concrete", "concrete_floor_worn_001"), C.ASSET_IDS.get("pbr_asphalt", "asphalt_pit_lane")
    pillar_mat = _pbr_mat("Mat_Hero_ConcretePillar", conc_id, 1.15, 1.05, 0.96, (0.68, 0.66, 0.62, 1.0), 0.0, 0.2, (0.28, 0.27, 0.25, 1.0), 0.84, coord_obj)
    _add_urban_grime(pillar_mat, coord_obj)

    m_dust = bpy.data.materials.new("Mat_BG_UrbanDustMote")
    m_dust.use_nodes = True
    dnt = m_dust.node_tree
    dnt.nodes.clear()
    dout, dbsdf, dlp, dtr, dmix = (dnt.nodes.new("ShaderNodeOutputMaterial"), dnt.nodes.new("ShaderNodeBsdfPrincipled"), dnt.nodes.new("ShaderNodeLightPath"), dnt.nodes.new("ShaderNodeBsdfTransparent"), dnt.nodes.new("ShaderNodeMixShader"))
    dbsdf.inputs["Base Color"].default_value, dbsdf.inputs["Roughness"].default_value, dbsdf.inputs["Transmission Weight"].default_value = (1.0, 0.94, 0.82, 1.0), 0.18, 0.72
    dbsdf.inputs["Emission Color"].default_value, dbsdf.inputs["Emission Strength"].default_value = (1.0, 0.91, 0.74, 1.0), 0.55
    dnt.links.new(dlp.outputs["Is Shadow Ray"], dmix.inputs["Fac"])
    dnt.links.new(dbsdf.outputs["BSDF"], dmix.inputs[1])
    dnt.links.new(dtr.outputs["BSDF"], dmix.inputs[2])
    dnt.links.new(dmix.outputs["Shader"], dout.inputs["Surface"])

    return {
        "pillar_concrete": pillar_mat,
        "wall_concrete": _pbr_mat("Mat_BG_CourtyardConcrete", conc_id, 0.52, 0.88, 1.04, (0.44, 0.43, 0.41, 1.0), 0.0, 0.2, (0.18, 0.18, 0.17, 1.0), 0.86, coord_obj),
        "asphalt": _pbr_mat("Mat_BG_WetAsphalt", asph_id, 0.45, 0.90, 0.62, (0.18, 0.19, 0.21, 1.0), 0.55, 0.14, (0.045, 0.048, 0.052, 1.0), 0.42, coord_obj),
        "rebar_rust": _simple_mat("Mat_Hero_ExposedRebar", (0.145, 0.052, 0.024, 1.0), 0.62, met=0.72),
        "anchor_steel": _simple_mat("Mat_Env_DarkSteel", (0.055, 0.058, 0.062, 1.0), 0.42, met=0.88),
        "lamp_amber": _simple_mat("Mat_BG_StreetLampAmber", (1.0, 0.58, 0.18, 1.0), 0.10, emit=14.0),
        "dust_mote": m_dust,
    }


def _link_mesh(col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, cast_shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), cast_shadow
    col.objects.link(obj)
    return obj


def _build_hero_concrete_pillar(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Hero tactical concrete corner pillar strictly inside PILLAR_MIN..PILLAR_MAX + rebar & tie anchors."""
    (x0, y0, z0), (x1, y1, z1) = C.PILLAR_MIN, C.PILLAR_MAX
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((x1 - x0, y1 - y0, z1 - z0)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)), verts=bm.verts)
    lead = [e for e in bm.edges if all(abs(v.co.x - x1) < 1e-4 and abs(v.co.y - y0) < 1e-4 for v in e.verts)]
    if lead:
        bmesh.ops.bevel(bm, geom=lead, offset=0.014, segments=3, affect="EDGES")

    for zc in (-1.10, -0.60, -0.34, -0.24, -0.20, -0.16, -0.12, -0.08, -0.04, 0.0, 0.04, 0.08, 0.12, 0.16, 0.20, 0.26, 0.34, 0.56, 0.92, 1.35):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=Vector((0.0, 0.0, zc)), plane_no=Vector((0.0, 0.0, 1.0)))
    for xc in (-0.36, -0.22, -0.09, -0.03):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=Vector((xc, 0.0, 0.0)), plane_no=Vector((1.0, 0.0, 0.0)))
    for yc in (0.22, 0.28, 0.38, 0.56):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=Vector((0.0, yc, 0.0)), plane_no=Vector((0.0, 1.0, 0.0)))

    rng = random.Random(7063)
    for v in bm.verts:
        if (x1 - v.co.x) < 0.048 and (v.co.y - y0) < 0.048 and (-0.22 <= v.co.z <= 0.24):
            spall = 0.014 * math.exp(-((v.co.z - 0.125) / 0.052) ** 2) + 0.011 * math.exp(-((v.co.z + 0.145) / 0.046) ** 2)
            chip = max(0.0, (spall + rng.uniform(0.0, 0.0028)) * (1.0 - max(x1 - v.co.x, v.co.y - y0) / 0.052))
            v.co.x, v.co.y = v.co.x - chip, v.co.y + chip
        if abs(v.co.z + 0.24) < 0.004 or abs(v.co.z - 0.26) < 0.004:
            if abs(v.co.y - y0) < 0.004:
                v.co.y += 0.0035
            if abs(v.co.x - x1) < 0.004:
                v.co.x -= 0.0035
        v.co = Vector((C.clamp(v.co.x, x0, x1), C.clamp(v.co.y, y0, y1), C.clamp(v.co.z, z0, z1)))
    body = _link_mesh(col, "Hero_ConcretePillar", bm, mats["pillar_concrete"], smooth=False, cast_shadow=True)

    bm_rb = bmesh.new()
    for rz, rlen in ((0.125, 0.105), (-0.145, 0.088)):
        cx, cy = x1 - 0.0095, y0 + 0.0095
        bmesh.ops.create_cone(bm_rb, cap_ends=True, cap_tris=False, segments=14, radius1=0.0046, radius2=0.0046, depth=rlen, matrix=Matrix.Translation((cx, cy, rz)))
        for k in range(-3, 4):
            bmesh.ops.create_cone(bm_rb, cap_ends=True, cap_tris=False, segments=12, radius1=0.0054, radius2=0.0054, depth=0.0035, matrix=Matrix.Translation((cx, cy, rz + k * 0.011)))
    rebar = _link_mesh(col, "Hero_ConcretePillar_Rebar", bm_rb, mats["rebar_rust"], smooth=True, cast_shadow=True)

    bm_an, rot_y, rot_x = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "X"), Matrix.Rotation(math.radians(90.0), 4, "Y")
    for az in (0.16, -0.20):
        for seg, rad, dep, mtr in ((16, 0.018, 0.004, Matrix.Translation((-0.22, y0 + 0.004, az)) @ rot_y), (6, 0.0085, 0.005, Matrix.Translation((-0.22, y0 + 0.003, az)) @ rot_y), (16, 0.018, 0.004, Matrix.Translation((x1 - 0.004, 0.36, az)) @ rot_x), (6, 0.0085, 0.005, Matrix.Translation((x1 - 0.003, 0.36, az)) @ rot_x)):
            bmesh.ops.create_cone(bm_an, cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad, depth=dep, matrix=mtr)
    anchors = _link_mesh(col, "Hero_ConcretePillar_Anchors", bm_an, mats["anchor_steel"], smooth=False, cast_shadow=True)
    return {"body": body, "rebar": rebar, "anchors": anchors}


def _build_courtyard_background(col: Any, mats: dict[str, Any]) -> Any:
    """Dark wet asphalt ground (Z=-0.32m), distant barriers/walls, amber street-lamp bokeh & 24 dust motes."""
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=36, y_segments=28, size=1.0)
    for v in bm_g.verts:
        gx, gy = v.co.x * 6.5, 4.45 + v.co.y * 6.05
        v.co = Vector((gx, gy, min(-0.314, -0.320 + 0.004 * math.sin(gx * 1.4 + gy * 0.9) + 0.002 * math.cos(gx * 3.1 - gy * 2.2))))
    _link_mesh(col, "BG_Courtyard_AsphaltGround", bm_g, mats["asphalt"], smooth=True)

    prof = ((-0.24, 0.0), (0.24, 0.0), (0.24, 0.14), (0.11, 0.34), (0.08, 0.78), (-0.08, 0.78), (-0.11, 0.34), (-0.24, 0.14))
    for idx, (bx, by, blen, yaw) in enumerate(((-1.65, 3.35, 1.85, 8.0), (1.15, 3.65, 1.95, -11.0), (2.85, 4.75, 1.90, -24.0), (-2.95, 4.85, 1.90, 18.0)), start=1):
        bm_b = bmesh.new()
        v0, v1 = [bm_b.verts.new((-blen * 0.5, py, pz)) for py, pz in prof], [bm_b.verts.new((blen * 0.5, py, pz)) for py, pz in prof]
        bm_b.faces.new(list(reversed(v0)))
        bm_b.faces.new(v1)
        for i in range(len(prof)):
            bm_b.faces.new((v0[i], v1[i], v1[(i + 1) % len(prof)], v0[(i + 1) % len(prof)]))
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.012, segments=2, affect="EDGES")
        _link_mesh(col, f"BG_JerseyBarrier_{idx:02d}", bm_b, mats["wall_concrete"], (bx, by, -0.32), (0.0, 0.0, yaw), smooth=False)

    for wname, dims, loc, rot in (
        ("BG_Courtyard_WallLeft", (4.8, 0.45, 2.85), (-2.85, 6.85, 1.10), (0.0, 0.0, 3.0)),
        ("BG_Courtyard_WallRight", (4.4, 0.45, 2.95), (3.55, 7.25, 1.15), (0.0, 0.0, -5.0)),
        ("BG_Courtyard_BackCurb", (7.8, 0.42, 0.92), (0.45, 9.20, 0.14), (0.0, 0.0, 0.0)),
        ("BG_Courtyard_PilasterL", (0.44, 0.58, 3.10), (-0.52, 6.62, 1.23), (0.0, 0.0, 3.0)),
        ("BG_Courtyard_PilasterR", (0.44, 0.58, 3.10), (1.42, 7.04, 1.23), (0.0, 0.0, -5.0)),
    ):
        bm_w = bmesh.new()
        bmesh.ops.create_cube(bm_w, size=1.0)
        bmesh.ops.scale(bm_w, vec=Vector(dims), verts=bm_w.verts)
        bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.018, segments=2, affect="EDGES")
        _link_mesh(col, wname, bm_w, mats["wall_concrete"], loc, rot, smooth=False)

    for idx, (lx, ly, lz) in enumerate(((-1.12, 5.20, 0.92), (1.58, 6.35, 1.06), (0.44, 8.65, 1.22)), start=1):
        bm_p, bm_h, bm_o = bmesh.new(), bmesh.new(), bmesh.new()
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=14, radius1=0.036, radius2=0.028, depth=lz + 0.42)
        bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=18, radius1=0.088, radius2=0.034, depth=0.055)
        bmesh.ops.create_icosphere(bm_o, subdivisions=3, radius=0.064)
        _link_mesh(col, f"BG_StreetLamp_{idx}_Pole", bm_p, mats["anchor_steel"], (lx, ly + 0.14, (lz - 0.32) * 0.5))
        _link_mesh(col, f"BG_StreetLamp_{idx}_Hood", bm_h, mats["anchor_steel"], (lx, ly, lz + 0.055))
        _link_mesh(col, f"BG_StreetLamp_{idx}_AmberOrb", bm_o, mats["lamp_amber"], (lx, ly, lz))

    rng, bm_d = random.Random(7077), bmesh.new()
    for _ in range(24):
        bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=rng.uniform(0.0014, 0.0027), matrix=Matrix.Translation((rng.uniform(-0.34, 0.62), rng.uniform(0.50, 2.20), rng.uniform(-0.18, 0.34))))
    dust = _link_mesh(col, "BG_Urban_DustMotes", bm_d, mats["dust_mote"])
    for f, pos in ((1, (0.0, 0.0, 0.0)), (C.TOTAL_FRAMES, (0.024, 0.009, 0.018))):
        dust.location = pos
        dust.keyframe_insert(data_path="location", frame=f)
    return dust


def _create_area_light(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 108.0, specular_factor: float = 0.45) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location, obj.rotation_euler = Vector(loc), d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _create_sun(col: Any, name: str, aim_dir: tuple[float, float, float], energy: float = 6.2, angle_deg: float = 1.1, color: tuple[float, float, float] = (1.0, 0.94, 0.84)) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Vector(aim_dir).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `courtyard` HDRI, hero tactical concrete corner pillar, urban courtyard BG & 6 cinema lights."""
    del mats
    world = _build_courtyard_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_courtyard_materials(coord_obj)
    pillar, dust = _build_hero_concrete_pillar(col, bg_mats), _build_courtyard_background(col, bg_mats)
    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Urban_Sun", (-0.68, 0.28, -0.68), 6.2, 1.1, (1.0, 0.94, 0.84)),
        "hinge_key": _create_area_light(col, "Light_Hinge_SideKey", (0.46, -0.78, 0.62), (0.0, 0.0, -0.01), 20.0, (1.0, 0.95, 0.86), 1.35, 105.0, 0.45),
        "sky_rim": _create_area_light(col, "Light_Urban_SkyTopRim", (0.18, 0.52, 1.05), (-0.02, 0.06, 0.0), 26.0, (0.55, 0.78, 1.0), 1.55, 110.0, 0.48),
        "under_fill": _create_area_light(col, "Light_Chassis_UnderFill", (-0.05, -0.62, -0.68), (0.0, 0.04, -0.03), 11.0, (0.76, 0.84, 0.92), 1.50, 120.0, 0.35),
        "glock_rim": _create_area_light(col, "Light_FrontGlock_Rim", (0.58, 0.64, 0.46), (0.16, 0.24, 0.0), 22.0, (1.0, 0.90, 0.74), 1.05, 92.0, 0.50),
        "cover_fill": _create_area_light(col, "Light_RearCover_Key", (-0.62, -0.74, 0.42), (-0.18, -0.04, 0.0), 14.0, (0.86, 0.91, 0.98), 1.40, 112.0, 0.40),
    }
    print(f"[Env] Built 4K courtyard HDRI + Hero Concrete Corner Pillar + Urban Courtyard BG + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "pillar": pillar, "dust": dust}
