"""flamethrower_env.py — Mode D Warm-Earth Dusk Proving Range, Concrete Bunker, Military Test Stands & Lighting (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import flamethrower_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GROUND_Z = 0.0


def terrain_height(x: float, y: float) -> float:
    berm_y = 2.45 * C.smoothstep(11.5, 29.0, y)
    ridge = (0.44 * math.sin(x * 0.17 + 0.5) + 0.26 * math.cos(x * 0.38 - y * 0.14)) * C.smoothstep(11.5, 24.5, y)
    berm_x = 2.50 * C.smoothstep(34.5, 51.0, x)
    undul = 0.018 * math.sin(x * 0.45 + y * 0.38) + 0.011 * math.cos(x * 1.12 - y * 0.86)
    pad_damp = C.smoothstep(1.2, 4.2, math.hypot(x + 0.1, y)) * C.smoothstep(1.5, 5.0, abs(x - C.WALL_X))
    return GROUND_Z + berm_y + ridge + berm_x + undul * pad_damp


def _setup_world() -> Any:
    world = None
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=0.36, rot_z_deg=255.0)
            break
        except Exception:  # noqa: BLE001
            continue
    if world is None:
        world = bpy.context.scene.world or bpy.data.worlds.new("FT_DuskRange_Fallback")
        bpy.context.scene.world, world.use_nodes = world, True
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg is not None:
            bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.05, 0.08, 0.16, 1.0), 0.36
        return world
    nt = world.node_tree
    env_n = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
    bg_n = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    out_n = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    if env_n is not None and bg_n is not None:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.65
        mx.inputs[7].default_value = (0.44, 0.56, 0.88, 1.0)
        nt.links.new(env_n.outputs["Color"], mx.inputs[6])
        nt.links.new(mx.outputs[2], bg_n.inputs["Color"])
        if out_n is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            bg_gl = nt.nodes.new("ShaderNodeBackground")
            bg_gl.inputs["Strength"].default_value = 1.05
            nt.links.new(env_n.outputs["Color"], bg_gl.inputs["Color"])
            msh = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lp.outputs["Is Glossy Ray"], msh.inputs["Fac"])
            nt.links.new(bg_n.outputs["Background"], msh.inputs[1])
            nt.links.new(bg_gl.outputs["Background"], msh.inputs[2])
            nt.links.new(msh.outputs["Shader"], out_n.inputs["Surface"])
    return world


def _ensure_ground_material(mats: dict[str, Any], env_root: Any) -> Any:
    if mats and mats.get("gravel_ground") is not None:
        return mats["gravel_ground"]
    for aid in ("aerial_rocks_04", "sandy_gravel_02", "gravel_concrete_03"):
        try:
            return cc0.build_pbr_material(
                "Mat_FT_Gravel_Ground_Env", cc0.fetch_polyhaven_pbr(aid, res="2k"), scale=1.0, box_projection=False,
                normal_strength=0.90, roughness_mult=1.0, tint_rgba=(0.72, 0.56, 0.40, 1.0), coord_object=env_root,
            )
        except Exception:  # noqa: BLE001
            continue
    m = bpy.data.materials.new("Mat_FT_Gravel_Fallback")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.24, 0.19, 0.14, 1.0), 0.88
    return m


def _build_terrain_mesh(col: Any, ground_mat: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 19.0 + v.co.x * 37.0, 8.0 + v.co.y * 30.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 0.24, loop.vert.co.y * 0.24)
    me = bpy.data.meshes.new("Env_ProvingYard_Terrain")
    me.materials.append(ground_mat)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new("Env_ProvingYard_Terrain", me)
    col.objects.link(obj)
    return obj


def _tune_imported_materials(root: Any) -> None:
    stack = [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        for slot in cur.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes and mat.node_tree):
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            for k, val in (("Sheen Tint", (0.04, 0.045, 0.055, 1.0)), ("Specular Tint", (0.18, 0.20, 0.24, 1.0))):
                if k in bsdf.inputs and hasattr(bsdf.inputs[k].default_value, "__len__"):
                    bsdf.inputs[k].default_value = val


def _dup_root(col: Any, src: Any, name: str, loc: tuple[float, float, float], rz: float, sc: tuple[float, float, float]) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.rotation_euler, dup.scale = Vector(loc), Euler((0.0, 0.0, math.radians(rz)), "XYZ"), sc
    col.objects.link(dup)
    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp); _clone(ch, cp)
    _clone(src, dup)
    return dup


def _apply_box_metric_uvs(bm: Any, scale: float = 0.42) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for loop in f.loops:
            p = loop.vert.co
            loop[uv_layer].uv = (p.y * scale, p.z * scale) if (nx >= ny and nx >= nz) else ((p.x * scale, p.z * scale) if (ny >= nx and ny >= nz) else (p.x * scale, p.y * scale))


def _stage_bunker_target_wall(col: Any, mats: dict[str, Any]) -> list[Any]:
    wall_mat, placed = mats.get("concrete_wall"), []
    bm = bmesh.new()
    panel_w, panel_h, depth = 1.40, 1.15, 1.90
    for iy in range(-3, 3):
        for iz in range(4):
            r1 = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(depth, panel_w - 0.006, panel_h - 0.006), verts=r1["verts"])
            bmesh.ops.translate(bm, vec=(C.WALL_X + 0.5 * depth, (iy + 0.5) * panel_w, (iz + 0.5) * panel_h), verts=r1["verts"])
    for dim, pos in (
        ((2.15, C.WALL_WIDTH_M + 0.40, 0.24), (C.WALL_X + 1.00, 0.0, C.WALL_HEIGHT_M + 0.12)),
        ((2.20, C.WALL_WIDTH_M + 0.40, 0.14), (C.WALL_X + 0.96, 0.0, 0.05)),
        ((1.80, 0.55, C.WALL_HEIGHT_M), (C.WALL_X + 0.45, -4.35, 0.5 * C.WALL_HEIGHT_M)),
        ((1.80, 0.55, C.WALL_HEIGHT_M), (C.WALL_X + 0.45, +4.35, 0.5 * C.WALL_HEIGHT_M)),
    ):
        r2 = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=dim, verts=r2["verts"]); bmesh.ops.translate(bm, vec=pos, verts=r2["verts"])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    _apply_box_metric_uvs(bm, scale=0.42)
    me = bpy.data.meshes.new("Env_Bunker_Monolith")
    if wall_mat is not None:
        me.materials.append(wall_mat)
    bm.to_mesh(me); bm.free()
    monolith = bpy.data.objects.new("Env_Bunker_Monolith", me)
    col.objects.link(monolith); placed.append(monolith)

    bm_t = bmesh.new()
    for iy in (-2.1, -0.7, 0.7, 2.1):
        for iz in (0.58, 1.73, 2.88):
            xf = Matrix.Translation((C.WALL_X - 0.004, iy, iz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            bmesh.ops.create_cone(bm_t, cap_ends=True, segments=12, radius1=0.022, radius2=0.016, depth=0.014, matrix=xf)
    mt = bpy.data.meshes.new("Env_Bunker_TieBolts")
    m_bolt = bpy.data.materials.get("Mat_FT_TieBolt_DustSteel") or bpy.data.materials.new("Mat_FT_TieBolt_DustSteel")
    m_bolt.use_nodes = True
    b_bsdf = next(n for n in m_bolt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b_bsdf.inputs["Base Color"].default_value, b_bsdf.inputs["Roughness"].default_value, b_bsdf.inputs["Metallic"].default_value = (0.018, 0.019, 0.021, 1.0), 0.88, 0.18
    if "Specular IOR Level" in b_bsdf.inputs:
        b_bsdf.inputs["Specular IOR Level"].default_value = 0.10
    if "Sheen Weight" in b_bsdf.inputs:
        b_bsdf.inputs["Sheen Weight"].default_value = 0.0
    mt.materials.append(m_bolt); bm_t.to_mesh(mt); bm_t.free()
    ties = bpy.data.objects.new("Env_Bunker_TieBolts", mt); col.objects.link(ties); placed.append(ties)
    return placed


def _build_military_aframe_stand(name: str, cx: float, cy: float, top_z: float, cross_w: float, leg_span: float, mat: Any, col: Any, slim: bool = False) -> Any:
    """Build heavy matte dark-gunmetal military box-section steel proving-ground stand with gusseted clamp cradle."""
    bm = bmesh.new()
    bd, bo, lt, cw = (0.10, 0.032, 0.026, max(cross_w, 0.42 * leg_span)) if slim else (0.26, 0.090, 0.044, max(cross_w, 0.42 * leg_span))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, 0.015)) @ Matrix.Diagonal((leg_span + 0.14, bd, 0.028, 1.0)))
    for bx in (-0.5 * leg_span - 0.03, 0.5 * leg_span + 0.03):
        for by in (-bo, bo):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.011 if slim else 0.013, radius2=0.011 if slim else 0.013, depth=0.018, matrix=Matrix.Translation((cx + bx, cy + by, 0.033)))
    tilt, leg_len = math.atan2(0.24 * leg_span, top_z - 0.04), math.hypot(0.24 * leg_span, top_z - 0.04)
    for sx in (-1.0, 1.0):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx + sx * 0.34 * leg_span, cy, 0.5 * top_z)) @ Matrix.Rotation(-sx * tilt, 4, "Y") @ Matrix.Diagonal((lt, lt, leg_len, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx + sx * 0.42 * leg_span, cy, 0.075)) @ Matrix.Diagonal((0.055 if slim else 0.065, 0.014, 0.085, 1.0)))
    for z_tie, w_frac in ((0.28 * top_z, 0.78), (0.66 * top_z, 0.58)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, z_tie)) @ Matrix.Diagonal((leg_span * w_frac, lt * 0.78, lt * 0.82, 1.0)))
    cd = 0.038 if slim else 0.072
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy - 0.008, top_z - 0.018)) @ Matrix.Diagonal((cw, cd, 0.026 if slim else 0.032, 1.0)))
    if slim:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy - 0.032, top_z - 0.014)) @ Matrix.Diagonal((0.036, 0.052, 0.020, 1.0)))
    for sx in (-0.42, 0.42):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx + sx * cw, cy - 0.008, top_z - 0.038)) @ Matrix.Diagonal((0.018 if slim else 0.022, cd * 0.78, 0.044, 1.0)))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0075 if slim else 0.0085, radius2=0.0075 if slim else 0.0085, depth=0.010,
                              matrix=Matrix.Translation((cx + sx * cw, cy - 0.008 - 0.5 * cd - 0.004, top_z - 0.018)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0020, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); col.objects.link(obj)
    return obj


def _stage_range_props(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Stage angled Jersey barriers cleanly off the firing lane (`Y>=8.2m`) & slim recessed matte steel A-frame stands."""
    staged: dict[str, Any] = {"barriers": [], "tripods": [], "tanks_cart": None}
    bar_path = ASSETS_DIR / "concrete_barrier_real.glb"
    if bar_path.is_file():
        bar_slots = (
            ("Env_Barrier_01", -5.20, 8.20, 14.0), ("Env_Barrier_02", 6.40, 8.40, -12.0), ("Env_Barrier_03", 11.80, 8.50, 9.0),
            ("Env_Barrier_04", 17.40, 8.45, -8.0), ("Env_Barrier_05", 22.80, 8.40, 7.0), ("Env_Barrier_06", 28.20, 8.25, -14.0), ("Env_Barrier_07", 31.60, 7.60, 72.0),
        )
        nm0, x0, y0, rz0 = bar_slots[0]
        b0 = cc0.import_3d_asset(bar_path, root_name=nm0, collection=col, ground_z0=True)
        b0.location, b0.rotation_euler, b0.scale = Vector((x0, y0, terrain_height(x0, y0) - 0.02)), Euler((0.0, 0.0, math.radians(rz0)), "XYZ"), (1.05, 1.05, 1.05)
        _tune_imported_materials(b0); staged["barriers"].append(b0)
        for nm, px, py, rz in bar_slots[1:]:
            staged["barriers"].append(_dup_root(col, b0, nm, (px, py, terrain_height(px, py) - 0.02), rz, (1.05, 1.05, 1.05)))
    steel_mat = mats.get("tripod_steel")
    staged["tripods"].extend([
        _build_military_aframe_stand("Env_TestStand_Pack", C.PACK_X, 0.175, 1.050, 0.48, 0.42, steel_mat, col),
        _build_military_aframe_stand("Env_TestStand_Wand", 0.485, 0.095, 1.240, 0.075, 0.14, steel_mat, col, slim=True),
    ])
    return staged


def _build_range_bollards(col: Any, mats: dict[str, Any]) -> list[Any]:
    post_mat, cap_mat = mats.get("tripod_steel") or mats.get("wand_gunmetal"), mats.get("gold_highlight")
    bollards: list[Any] = []
    for idx, px in enumerate((10.0, 20.0, 30.0), start=1):
        py, h = 5.40, 0.92
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.045, radius2=0.040, depth=h)
        me = bpy.data.meshes.new(f"Env_RangeBollard_{idx:02d}")
        if post_mat is not None:
            me.materials.append(post_mat)
        if cap_mat is not None and cap_mat != post_mat:
            me.materials.append(cap_mat)
            for face in bm.faces:
                if face.calc_center_median().z > h * 0.36:
                    face.material_index = 1
        bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        obj = bpy.data.objects.new(f"Env_RangeBollard_{idx:02d}", me)
        obj.location = Vector((px, py, terrain_height(px, py) + 0.46 * h))
        col.objects.link(obj); bollards.append(obj)
    return bollards


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 100.0, spec_fac: float = 0.45, hide_glossy: bool = True,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA"); ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc); d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    for attr in (("visible_camera", "visible_glossy", "visible_transmission") if hide_glossy else ("visible_camera", "visible_transmission")):
        if hasattr(obj, attr): setattr(obj, attr, False)
    col.objects.link(obj); return obj


def _create_sun_light(col: Any, name: str, energy: float, color: tuple[float, float, float], elev_deg: float, azim_deg: float, angle_deg: float = 1.1) -> Any:
    ld = bpy.data.lights.new(name, type="SUN"); ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld); obj.rotation_euler = Euler((math.radians(90.0 - elev_deg), 0.0, math.radians(azim_deg)), "XYZ")
    col.objects.link(obj); return obj


def _create_fire_point(col: Any, name: str, loc: tuple[float, float, float], radius: float, color: tuple[float, float, float], spec_fac: float = 1.0, hide_glossy: bool = False) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.energy, ld.color, ld.shadow_soft_size = 0.0, color, float(radius)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if hide_glossy and hasattr(obj, "visible_glossy"): obj.visible_glossy = False
    col.objects.link(obj); return obj


def _animate_fire_practicals(muzzle_pt: Any, arc_pt: Any, splash_pt: Any) -> None:
    for pt, f_off in ((muzzle_pt, 1098), (arc_pt, 1170), (splash_pt, 1468)):
        for f in (1, f_off):
            pt.data.energy = 0.0; pt.data.keyframe_insert(data_path="energy", frame=f)
    for f in range(1100, 1665, 5):
        fl, jet = C.flare_ignition_intensity(f), C.smoothstep(1124.0, 1142.0, f) * (1.0 - C.smoothstep(1595.0, 1648.0, f))
        muzzle_pt.data.energy = 52.0 * fl + 165.0 * jet * (0.86 + 0.14 * math.sin(f * 0.77))
        muzzle_pt.data.keyframe_insert(data_path="energy", frame=f)
    for f in range(1180, 1660, 10):
        ut, uh = C.gel_jet_progress(f)
        px, py, pz = C.gel_arc_point(C.clamp(0.5 * (ut + uh), 0.04, 0.96))
        arc_pt.location = Vector((px, py - 0.65, pz + 0.25)); arc_pt.keyframe_insert(data_path="location", frame=f)
        arc_pt.data.energy = 1600.0 * C.smoothstep(0.04, 0.25, max(0.0, uh - ut)) * (0.88 + 0.12 * math.sin(f * 0.63))
        arc_pt.data.keyframe_insert(data_path="energy", frame=f)
    for f in range(1474, C.TOTAL_FRAMES + 1, 6):
        burn = C.concrete_splash_state(f)["burn_intensity"]
        splash_pt.data.energy = 135.0 * burn * (0.88 + 0.12 * math.cos(f * 0.58))
        splash_pt.data.keyframe_insert(data_path="energy", frame=f)


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Warm-Earth Dusk Proving Range: 4K HDRI, grazing sun, concrete monolith, side barriers & lifted lighting."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("hero")
    terrain = _build_terrain_mesh(col, _ensure_ground_material(mats, env_root))
    bunker_wall, props, bollards = _stage_bunker_target_wall(col, mats or {}), _stage_range_props(col, mats or {}), _build_range_bollards(col, mats or {})

    fire_amber = (1.0, 0.40, 0.012)
    muzzle_pt = _create_fire_point(col, "Light_Muzzle_Flare_2200K", (1.08, -0.34, 1.32), 0.22, fire_amber, spec_fac=0.95)
    arc_pt = _create_fire_point(col, "Light_Arc_MidFlight_2200K", (8.0, -0.65, 1.50), 0.72, fire_amber, spec_fac=0.40, hide_glossy=True)
    splash_pt = _create_fire_point(col, "Light_Splash_Burn_2200K", (C.WALL_X - 0.34, -0.18, C.WALL_HIT_Z + 0.24), 0.28, (1.0, 0.34, 0.04), spec_fac=0.0, hide_glossy=True)
    _animate_fire_practicals(muzzle_pt, arc_pt, splash_pt)

    lights: dict[str, Any] = {
        "twilight_sun": _create_sun_light(col, "Light_Dusk_TwilightSun", 1.55, (1.0, 0.68, 0.40), 12.0, -46.0, 1.1),
        "dusk_sky_rim": _create_area_light(col, "Light_Dusk_SkyRim", (-0.15, 2.10, 3.00), (-0.15, 0.0, 1.30), 76.0, (0.58, 0.76, 1.0), 1.80, 102.0, 0.55, False),
        "wand_rim": _create_area_light(col, "Light_Wand_TwilightRim", (0.52, -1.42, 1.96), (0.36, 0.0, 1.26), 62.0, (0.86, 0.90, 1.0), 0.55, 62.0, 0.78, False),
        "barrel_key": _create_area_light(col, "Light_Barrel_SteelKey", (0.64, -1.04, 1.68), (0.56, 0.0, 1.26), 52.0, (0.88, 0.92, 1.0), 0.45, 58.0, 0.80, False),
        "range_flood": _create_area_light(col, "Light_Range_Flood", (-1.95, -2.55, 2.85), (-0.30, 0.0, 1.34), 46.0, (1.0, 0.82, 0.60), 1.65, 96.0, 0.35, True),
        "cutaway_fill": _create_area_light(col, "Light_Cutaway_Interior", (-0.50, -1.35, 1.48), (-0.48, -0.04, 1.32), 18.0, (1.0, 0.90, 0.76), 0.85, 80.0, 0.28, True),
        "ground_bounce": _create_area_light(col, "Light_Ground_Bounce", (-0.45, -1.60, 0.38), (-0.45, 0.0, 0.96), 30.0, (0.86, 0.72, 0.56), 1.80, 110.0, 0.25, True),
        "gel_backlight": _create_area_light(col, "Light_Gel_Backlight", (-0.96, 0.14, 1.42), (-0.825, 0.0, 1.24), 22.0, (1.0, 0.62, 0.14), 0.22, 62.0, 0.40, True),
        "bunker_rim": _create_area_light(col, "Light_Bunker_TwilightRim", (28.50, 3.20, 5.20), (C.WALL_X, 0.0, 1.40), 108.0, (0.56, 0.72, 0.96), 3.40, 110.0, 0.0, True),
        "muzzle_fire": muzzle_pt, "arc_fire": arc_pt, "splash_fire": splash_pt,
    }
    print(f"[Env] Warm-Earth Dusk Range ready: 4K HDRI + GlossyBoost + GrazingSun + GroundBounce + {len(lights)} lights", flush=True)
    return {
        "world": world, "terrain": terrain, "bunker_wall": bunker_wall, "barriers": props["barriers"],
        "tanks_cart": None, "tripods": props["tripods"], "bollards": bollards, "lights": lights, "ground_z": GROUND_Z,
    }
