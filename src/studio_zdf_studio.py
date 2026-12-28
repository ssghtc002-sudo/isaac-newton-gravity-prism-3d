"""studio_zdf_studio.py — Reusable `@zackdfilms` Vibrant Turquoise-Cyan Infinite Studio & Floor Plaque (Blender 5.3)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

# Linear sRGB palette calibrated for Cycles `AgX - Punchy`
_SPOT_CENTER_LIN = (0.0232, 0.6584, 0.8879)  # #2AD4F2 glowing overhead center
_BASE_TURQ_LIN = (0.0120, 0.3600, 0.5600)    # vibrant rich turquoise-cyan base
_EDGE_TURQ_LIN = (0.0030, 0.1559, 0.2623)    # #0A6E8C deep rich turquoise edges
_FONT_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def _wire(nt: Any, *pairs: tuple[Any, Any]) -> None:
    for src, dst in pairs:
        nt.links.new(src, dst)


def _build_world_hdri() -> Any:
    """Real 4K `studio_small_09.exr` IBL with `Is Camera Ray` seamless turquoise sky fallback."""
    import bpy  # type: ignore[import-not-found]
    try:
        try:
            import cc0_assets  # type: ignore[import-not-found]
        except ImportError:
            from . import cc0_assets  # type: ignore[no-redef]
        world = cc0_assets.apply_hdri_world(
            asset_id="studio_small_09", res="4k", strength=0.52, rot_z_deg=28.0,
            camera_bg_linear=_EDGE_TURQ_LIN, camera_bg_strength=0.82,
        )
        nt = world.node_tree
        n_env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
        n_bg = next((n for n in nt.nodes if n.type == "BACKGROUND" and n.inputs["Color"].is_linked), None)
        if n_env and n_bg:
            clamp = nt.nodes.new("ShaderNodeVectorMath")
            clamp.operation, clamp.inputs[1].default_value = "MINIMUM", (2.2, 2.2, 2.2)
            _wire(nt, (n_env.outputs["Color"], clamp.inputs[0]), (clamp.outputs["Vector"], n_bg.inputs["Color"]))
        return world
    except Exception:  # noqa: BLE001 — offline fallback keeps camera rays seamlessly turquoise
        world = bpy.context.scene.world or bpy.data.worlds.new("World_ZDF_Turquoise")
        bpy.context.scene.world, world.use_nodes = world, True
        nt = world.node_tree; nt.nodes.clear()
        out, lp, mix = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
        bg_i, bg_c = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
        bg_i.inputs["Color"].default_value, bg_i.inputs["Strength"].default_value = (0.72, 0.84, 0.92, 1.0), 0.45
        bg_c.inputs["Color"].default_value, bg_c.inputs["Strength"].default_value = (*_EDGE_TURQ_LIN, 1.0), 0.82
        _wire(nt, (lp.outputs["Is Camera Ray"], mix.inputs["Fac"]), (bg_i.outputs["Background"], mix.inputs[1]),
              (bg_c.outputs["Background"], mix.inputs[2]), (mix.outputs["Shader"], out.inputs["Surface"]))
        return world


def _build_cyclorama_mat(cyc_obj: Any, spotlight_radius: float) -> Any:
    """Local-space radial `#2AD4F2 -> (0.012,0.36,0.56) -> #0A6E8C` studio shader (Rough 0.52, micro-grain)."""
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new("Mat_ZDF_Turquoise_Cyclorama")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Specular IOR Level"].default_value, bsdf.inputs["Coat Weight"].default_value = 0.0, 0.06, 0.0
    tc, sep, comb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    tc.object = cyc_obj
    r_len, mr = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange")
    r_len.operation, mr.interpolation_type, mr.clamp = "LENGTH", "SMOOTHSTEP", True
    mr.inputs["From Max"].default_value = max(spotlight_radius * 3.2, 1.5)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (*_SPOT_CENTER_LIN, 1.0)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 1.0, (*_EDGE_TURQ_LIN, 1.0)
    ramp.color_ramp.elements.new(0.36).color = (*_BASE_TURQ_LIN, 1.0)
    em_mr = nt.nodes.new("ShaderNodeMapRange")
    em_mr.clamp, em_mr.inputs["To Min"].default_value, em_mr.inputs["To Max"].default_value = True, 0.07, 0.36
    noise, r_mr, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 46.0, 6.0, 0.62
    r_mr.inputs["To Min"].default_value, r_mr.inputs["To Max"].default_value = 0.49, 0.55
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.04, 0.0004
    _wire(
        nt,
        (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]), (sep.outputs["Y"], comb.inputs["Y"]),
        (comb.outputs["Vector"], r_len.inputs[0]), (r_len.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], ramp.inputs["Fac"]),
        (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (ramp.outputs["Color"], bsdf.inputs["Emission Color"]),
        (mr.outputs["Result"], em_mr.inputs["Value"]), (em_mr.outputs["Result"], bsdf.inputs["Emission Strength"]),
        (tc.outputs["Object"], noise.inputs["Vector"]), (noise.outputs["Fac"], r_mr.inputs["Value"]),
        (r_mr.outputs["Result"], bsdf.inputs["Roughness"]), (noise.outputs["Fac"], bump.inputs["Height"]),
        (bump.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    )
    return mat


def _build_cyclorama_mesh(
    col: Any, parent: Any, floor_z: float, cyc_radius: float, cyc_height: float, spot_xy: tuple[float, float], spotlight_radius: float,
) -> tuple[Any, Any]:
    """360-deg seamless elliptical infinity cove (`X=-12..+30m, Z=floor_z..+12m` at defaults)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    sc = cyc_radius / 24.0
    x_off, rx, ry = 9.0 * sc, 21.0 * sc, float(cyc_radius)
    cove_r, n_az, n_cove = min(4.2, cyc_height * 0.40, min(rx, ry) * 0.28), 64, 18
    profile = [(0.15, 0.0), (0.55, 0.0), (1.0 - cove_r / max(rx, 1e-4), 0.0)]
    for i in range(1, n_cove + 1):
        ang = -0.5 * math.pi + 0.5 * math.pi * (i / float(n_cove))
        profile.append((1.0 - (cove_r * (1.0 - math.cos(ang))) / max(rx, 1e-4), cove_r * (1.0 + math.sin(ang))))
    profile.append((1.0, float(cyc_height)))

    bm = bmesh.new()
    v_ctr = bm.verts.new((x_off, 0.0, 0.0))
    rings = [
        [bm.verts.new((x_off + rx * rf * math.cos(2.0 * math.pi * j / n_az), ry * (1.0 - (1.0 - rf) * (rx / max(ry, 1e-4))) * math.sin(2.0 * math.pi * j / n_az), pz)) for j in range(n_az)]
        for rf, pz in profile
    ]
    for j in range(n_az):
        bm.faces.new((v_ctr, rings[0][j], rings[0][(j + 1) % n_az])).smooth = True
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_az):
            jn = (j + 1) % n_az
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn])).smooth = True

    mesh = bpy.data.meshes.new("ZDF_Turquoise_Cyclorama_Mesh")
    obj = bpy.data.objects.new("ZDF_Turquoise_Cyclorama", mesh)
    obj.location, obj.parent = (float(spot_xy[0]), float(spot_xy[1]), float(floor_z)), parent
    col.objects.link(obj)
    mat = _build_cyclorama_mat(obj, spotlight_radius=float(spotlight_radius))
    mesh.materials.append(mat)
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    return obj, mat


def _add_studio_area(
    col: Any, parent: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, size_y: float, spread_deg: float, vis_diff: bool, vis_gloss: bool,
) -> Any:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = energy, color, "RECTANGLE", size, size_y
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.parent = loc, parent
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_camera, lo.visible_diffuse, lo.visible_glossy, lo.visible_transmission = False, vis_diff, vis_gloss, False
    col.objects.link(lo)
    return lo


def build_zdf_turquoise_studio(
    col: Any, floor_z: float = 0.0, cyc_radius: float = 24.0, cyc_height: float = 12.0,
    spotlight_center: tuple[float, float] = (0.0, 0.0), spotlight_radius: float = 2.8,
) -> dict[str, Any]:
    """Build the `@zackdfilms` glowing turquoise-cyan infinite studio, 4K HDRI & 3-light rig."""
    import bpy  # type: ignore[import-not-found]
    target_col = col or bpy.context.scene.collection
    cx, cy = float(spotlight_center[0]), float(spotlight_center[1])
    root = bpy.data.objects.new("ZDF_Turquoise_Studio_Root", None)
    target_col.objects.link(root)

    world = _build_world_hdri()
    cyc_obj, cyc_mat = _build_cyclorama_mesh(target_col, root, floor_z, cyc_radius, cyc_height, (cx, cy), spotlight_radius)
    tgt = (cx, cy, floor_z + 0.35)
    key = _add_studio_area(target_col, root, "ZDF_Key_OverheadSoftbox", (cx - 0.35, cy - 0.45, floor_z + 3.10), tgt, 68.0, (0.98, 0.99, 1.00), 2.1, 2.1, 66.0, True, False)
    rim_l = _add_studio_area(target_col, root, "ZDF_RimStrip_Warm_L", (cx - 2.6, cy + 2.1, floor_z + 1.85), tgt, 85.0, (1.00, 0.94, 0.86), 0.36, 2.2, 62.0, False, True)
    rim_r = _add_studio_area(target_col, root, "ZDF_RimStrip_Cool_R", (cx + 2.6, cy + 1.9, floor_z + 1.65), tgt, 78.0, (0.80, 0.95, 1.00), 0.36, 2.0, 62.0, False, True)
    return {"root": root, "world": world, "cyclorama": cyc_obj, "cyclorama_mat": cyc_mat, "lights": {"key_softbox": key, "rim_left": rim_l, "rim_right": rim_r}}


def _make_plaque_mat(name: str, rgba: tuple[float, float, float, float], metal: float, rough: float, spec: float, coord_obj: Any = None) -> Any:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = rgba, metal
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = rough, spec
    if coord_obj is not None:
        tc, noise, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = coord_obj, 90.0, 5.0
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.03, 0.0003
        _wire(nt, (tc.outputs["Object"], noise.inputs["Vector"]), (noise.outputs["Fac"], bump.inputs["Height"]), (bump.outputs["Normal"], bsdf.inputs["Normal"]))
    return mat


def build_goyal_floor_plaque(col: Any, location: tuple[float, float, float], rotation_z: float = 0.0, scale: float = 1.0) -> bpy.types.Object:
    """Build sleek beveled matte dark-slate embedded floor plaque with 3D extruded matte white `GOYAL S MO`."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]
    target_col = col or bpy.context.scene.collection
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.002)) @ Matrix.Diagonal((0.42, 0.095, 0.008, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0022, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index, f.smooth = 0, False

    mesh = bpy.data.meshes.new("Goyal_Floor_Plaque_Mesh")
    plaque = bpy.data.objects.new("Goyal_Floor_Plaque", mesh)
    plaque.location, plaque.rotation_euler, plaque.scale = location, (0.0, 0.0, float(rotation_z)), (float(scale),) * 3
    target_col.objects.link(plaque)
    mat_slate = _make_plaque_mat("Mat_GoyalPlaque_DarkSlate", (0.018, 0.021, 0.026, 1.0), 0.14, 0.58, 0.24, coord_obj=plaque)
    mat_white = _make_plaque_mat("Mat_GoyalPlaque_MatteWhite", (0.86, 0.88, 0.90, 1.0), 0.0, 0.42, 0.16)
    mesh.materials.append(mat_slate)
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()

    curve = bpy.data.curves.new("Goyal_Floor_Plaque_TextCurve", type="FONT")
    curve.body, curve.align_x, curve.align_y, curve.size, curve.space_character = "GOYAL S MO", "CENTER", "CENTER", 0.044, 1.08
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.0014, 0.0003, 2
    if _FONT_PATH.is_file():
        curve.font = bpy.data.fonts.load(str(_FONT_PATH))
    text_obj = bpy.data.objects.new("Goyal_Floor_Plaque_GOYAL_S_MO", curve)
    text_obj.data.materials.append(mat_white)
    text_obj.location, text_obj.parent = (0.0, 0.0, 0.0068), plaque
    target_col.objects.link(text_obj)
    return plaque
