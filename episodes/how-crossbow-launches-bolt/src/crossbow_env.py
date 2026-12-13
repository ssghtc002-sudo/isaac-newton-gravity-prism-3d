"""crossbow_env.py — Mode C Sunlit Pine-Forest Archery Range Environment (Ep #20, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]

# Verified canonical prop coordinates exported for Stage-2B (Hero / Camera / Master)
BENCH_POS: VEC3 = (0.38, 1.82, 0.000)
BENCH_TOP_Z = 0.7200  # Rugged weathered-pine outdoor archery timber bench top height (pushed back out of macro foreground)
TARGET_SCALE = C.TARGET_POS[2] / 1.2094  # 1.12452 -> aligns local bullseye Z=1.2094m to exact 1.3600m
TARGET_FACE_OFFSET_X = 0.4826 * TARGET_SCALE  # 0.5427 m from root to front strike face (local -Y -> -X)
TARGET_CENTER_OFFSET_Y = 0.0048 * TARGET_SCALE  # 0.0054 m lateral alignment to Y = 0.000m
TARGET_ROOT_POS: VEC3 = (C.TARGET_POS[0] + TARGET_FACE_OFFSET_X, C.TARGET_POS[1] + TARGET_CENTER_OFFSET_Y, C.GROUND_Z)


def terrain_height(x: float, y: float) -> float:
    """Sunlit pine range elevation: strictly flat action lane (`Z=0`), rising woodland `+Y` & `+X` berms."""
    berm_n = 4.90 * C.smoothstep(3.2, 26.0, y)
    ridge = (0.48 * math.sin(x * 0.19 + 0.5) + 0.28 * math.cos(x * 0.34 - y * 0.14)) * C.smoothstep(4.2, 16.0, y)
    berm_e = 4.20 * C.smoothstep(10.8, 22.0, x)
    berm_w = 1.90 * C.smoothstep(-3.6, -10.5, x)
    berm_s = 1.40 * C.smoothstep(-5.8, -12.0, y)
    micro = 0.028 * math.sin(x * 0.52 + y * 0.41) + 0.014 * math.cos(x * 1.15 - y * 0.92)
    flat_x = max(C.smoothstep(-2.2, -4.0, x), C.smoothstep(9.8, 11.4, x))
    flat_y = max(C.smoothstep(2.6, 4.4, y), C.smoothstep(-4.2, -6.2, y))
    return C.GROUND_Z + berm_n + ridge + berm_e + berm_w + berm_s + micro * max(flat_x, flat_y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI (Mode C Sunlit Pine Range)."""
    for aid in ("kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            try:
                return cc0.apply_hdri_world(aid, res=res, strength=1.32, rot_z_deg=34.0)
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Crossbow_PineRange_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.50, 0.62, 0.78, 1.0), 1.12
    return world


def _strip_stray_cameras_lights(root: Any) -> None:
    """Guarantee zero stray cameras/lights survive inside any imported GLB hierarchy."""
    stack = list(root.children)
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


def _tune_glb_materials(root: Any, *, is_foliage: bool = False) -> None:
    """Preserve embedded UV textures, warm pine bark to reddish-brown & keep foliage matte/alpha-intact."""
    stack, seen = [root], set()
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        for slot in cur.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes and mat.node_tree) or mat.name in seen:
                continue
            seen.add(mat.name)
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            if "Sheen Weight" in bsdf.inputs and not bsdf.inputs["Sheen Weight"].is_linked:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            if is_foliage and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.62, float(bsdf.inputs["Roughness"].default_value))
            if "pine_tree" in mat.name.lower() and bsdf.inputs["Base Color"].is_linked:
                src = bsdf.inputs["Base Color"].links[0].from_socket
                nt.links.remove(bsdf.inputs["Base Color"].links[0])
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
                mx.inputs[0].default_value = 1.0
                mx.inputs[7].default_value = (1.55, 0.86, 0.50, 1.0)
                nt.links.new(src, mx.inputs[6])
                nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    """Instance an imported GLB hierarchy sharing mesh datablocks cleanly."""
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.scale = Vector(loc), (scale if isinstance(scale, tuple) else (scale, scale, scale))
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(dup)
    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp); _clone(ch, cp)
    _clone(src, dup)
    return dup


def _place_glb_group(col: Any, filename: str, specs: tuple[tuple[str, float, float, float, VEC3, float | VEC3], ...], *, is_foliage: bool = False, absolute_z: bool = False) -> list[Any]:
    """Import a staged GLB once, strip stray cameras/lights, and place 1..N grounded instances."""
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    nm0, x0, y0, z0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    _strip_stray_cameras_lights(base)
    base.location = Vector((x0, y0, z0 if absolute_z else terrain_height(x0, y0) + z0))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, is_foliage=is_foliage)
    return [base] + [_dup_root(col, base, nm, (px, py, pz if absolute_z else terrain_height(px, py) + pz), rot, sc) for nm, px, py, pz, rot, sc in specs[1:]]


def _mesh_obj(col: Any, name: str, bm: Any, mat: Any = None, parent: Any = None, smooth: bool = False) -> Any:
    """Finalize BMesh with material appended BEFORE `to_mesh` (Blender 5.3 safe)."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_terrain(col: Any, mats: dict[str, Any]) -> Any:
    """Build `128x128` sunlit pine-forest terrain (`X=[-10..28], Y=[-12..34]`, flat lane `Z=0.000m`)."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 9.0 + v.co.x * 19.0, 11.0 + v.co.y * 23.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x * 0.28, loop.vert.co.y * 0.28)
    return _mesh_obj(col, "Env_Forest_Range_Terrain", bm, mats.get("forest_floor_terrain"), smooth=True)


def _build_range_lane_trim(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Build oiled-pine range boundary posts (`Y=+2.25m`) & compressed straw backstop bales behind target."""
    bm_p = bmesh.new()
    for px in (-1.2, 2.2, 5.4, 8.4):
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((px, 2.25, terrain_height(px, 2.25) + 0.40)) @ Matrix.Diagonal((0.11, 0.11, 0.84, 1.0)))
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((3.6, 2.25, 0.68)) @ Matrix.Diagonal((9.8, 0.055, 0.09, 1.0)))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.006, segments=2, affect="EDGES")
    rail = _mesh_obj(col, "Env_Range_Timber_Fence", bm_p, mats.get("oiled_pine_bench"))

    bm_b = bmesh.new()
    for by, bz, yaw in ((-0.58, 0.34, 4.0), (0.58, 0.34, -5.0), (0.0, 0.98, 2.0)):
        bmesh.ops.create_cube(
            bm_b, size=1.0,
            matrix=(Matrix.Translation((10.25, by, bz)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Diagonal((0.58, 1.12, 0.66, 1.0))),
        )
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.035, segments=2, affect="EDGES")
    bales = _mesh_obj(col, "Env_Target_Straw_Bales", bm_b, mats.get("straw_target_backstop"))
    return rail, bales


def _build_outdoor_timber_bench(col: Any, mats: dict[str, Any]) -> Any:
    """Build weathered-pine outdoor archery timber bench tucked back at `BENCH_POS` (out of foreground macros)."""
    bm = bmesh.new()
    for oy in (-0.205, 0.0, 0.205):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, oy, 0.698)) @ Matrix.Diagonal((1.36, 0.190, 0.044, 1.0)))
    for lx in (-0.56, 0.56):
        for ly in (-0.23, 0.23):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx, ly, 0.338)) @ Matrix.Diagonal((0.085, 0.085, 0.676, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx, 0.0, 0.635)) @ Matrix.Diagonal((0.070, 0.52, 0.082, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx, 0.0, 0.220)) @ Matrix.Diagonal((0.065, 0.50, 0.065, 1.0)))
    for oy in (-0.15, 0.0, 0.15):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, oy, 0.258)) @ Matrix.Diagonal((1.16, 0.135, 0.032, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES")
    bench = _mesh_obj(col, "Env_ShootingBench_Main", bm, mats.get("oiled_pine_bench"), smooth=False)
    bench.location, bench.rotation_euler = Vector(BENCH_POS), Euler((0.0, 0.0, math.radians(-6.0)), "XYZ")
    return bench


def _override_target_materials(target_root: Any, mats: dict[str, Any]) -> None:
    """Assign `target_bullseye_face` to ALL front-facing target polygons (p.normal.y < -0.35) for seamless shader blend."""
    m_pine, m_straw, m_face = mats.get("oiled_pine_bench"), mats.get("straw_target_coiled"), mats.get("target_bullseye_face")
    m_rope = mats.get("dyneema_bowstring") or m_straw
    for obj in target_root.children_recursive:
        if obj.type != "MESH" or obj.data is None:
            continue
        low, me = obj.name.lower(), obj.data
        if "bullseye" in low and m_straw is not None and m_face is not None:
            if len(me.materials) == 0: me.materials.append(m_straw)
            else: me.materials[0] = m_straw
            if len(me.materials) < 2: me.materials.append(m_face)
            else: me.materials[1] = m_face
            for p in me.polygons:
                p.material_index, p.use_smooth = (1 if p.normal.y < -0.35 else 0), True
            me.update()
        elif ("stand" in low and m_pine is not None) or ("rope" in low and m_rope is not None):
            m_use = m_pine if "stand" in low else m_rope
            if len(me.materials) == 0: me.materials.append(m_use)
            else:
                for idx in range(len(me.materials)): me.materials[idx] = m_use
            for p in me.polygons: p.material_index = 0


def _stage_range_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage real `.glb` props, clear f=1260 bokeh sightline & dense upper-ridge pine treeline (Y=16..27m)."""
    tx, ty, tz = TARGET_ROOT_POS
    target_list = _place_glb_group(col, "archery_straw_target.glb", (("Env_ArcheryTarget_Hero", tx, ty, tz, (0.0, 0.0, -90.0), TARGET_SCALE),), absolute_z=True)
    if target_list:
        _override_target_materials(target_list[0], mats)
    ferns = (
        ("Env_Fern_01", -1.65, 2.55, -0.02, (0, 0, 18), 0.88), ("Env_Fern_02", 0.88, 2.60, -0.02, (0, 0, 94), 0.92),
        ("Env_Fern_03", 2.80, 2.65, -0.02, (0, 0, 162), 0.95), ("Env_Fern_04", 4.85, 2.75, -0.02, (0, 0, 236), 0.86),
        ("Env_Fern_05", 6.85, 2.45, -0.02, (0, 0, 310), 0.90), ("Env_Fern_06", 8.90, 1.50, -0.02, (0, 0, 52), 0.82),
        ("Env_Fern_07", 9.70, -1.18, -0.02, (0, 0, 128), 0.84), ("Env_Fern_08", 10.25, 1.25, -0.02, (0, 0, 204), 0.94),
        ("Env_Fern_09", 10.45, -1.72, -0.02, (0, 0, 282), 0.90), ("Env_Fern_10", 7.45, 2.55, -0.02, (0, 0, 76), 0.86),
        ("Env_Fern_11", -3.10, 4.10, -0.03, (0, 0, 34), 1.12), ("Env_Fern_12", -0.45, 4.35, -0.03, (0, 0, 118), 1.08),
        ("Env_Fern_13", 1.85, 4.60, -0.03, (0, 0, 196), 1.16), ("Env_Fern_14", 4.15, 5.20, -0.03, (0, 0, 268), 1.14),
        ("Env_Fern_15", 6.40, 4.80, -0.03, (0, 0, 44), 1.18), ("Env_Fern_16", 9.10, 4.65, -0.03, (0, 0, 146), 1.10),
        ("Env_Fern_17", 11.40, 4.95, -0.03, (0, 0, 224), 1.16), ("Env_Fern_18", -1.90, 6.80, -0.04, (0, 0, 88), 1.24),
        ("Env_Fern_19", 2.95, 7.60, -0.04, (0, 0, 174), 1.26), ("Env_Fern_20", 7.80, 6.90, -0.04, (0, 0, 302), 1.22),
    )
    # Foreground/midground pines shifted clear of f=1260 bolt sightline + dense ridge canopy treeline (Y=16..27m)!
    pines = (
        ("Env_PineTree_01", -6.40, 6.20, -0.22, (0, 0, 22), 0.86), ("Env_PineTree_02", -5.20, 8.20, -0.24, (0, 0, 88), 0.92),
        ("Env_PineTree_03", 1.60, 7.20, -0.22, (0, 0, 152), 0.88), ("Env_PineTree_04", 5.20, 7.80, -0.24, (0, 0, 214), 0.96),
        ("Env_PineTree_05", 8.60, 7.20, -0.24, (0, 0, 278), 0.90), ("Env_PineTree_06", 12.20, 6.80, -0.26, (0, 0, 46), 0.98),
        ("Env_PineTree_07", -4.80, 14.50, -0.32, (0, 0, 118), 1.04), ("Env_PineTree_08", -0.60, 15.80, -0.34, (0, 0, 184), 1.08),
        ("Env_PineTree_09", 3.80, 16.40, -0.34, (0, 0, 248), 1.02), ("Env_PineTree_10", 8.60, 15.60, -0.34, (0, 0, 316), 1.10),
        ("Env_PineTree_11", 13.80, 14.20, -0.34, (0, 0, 62), 1.06), ("Env_PineTree_12", 14.60, 2.80, -0.28, (0, 0, 134), 0.94),
        ("Env_PineTree_13", 15.40, -2.40, -0.28, (0, 0, 206), 0.96), ("Env_PineTree_14", 14.20, -7.20, -0.28, (0, 0, 288), 0.90),
        ("Env_PineSapling_01", -4.60, 4.90, -2.20, (0, 0, 54), 0.56), ("Env_PineSapling_02", -0.35, 5.40, -2.50, (0, 0, 140), 0.58),
        ("Env_PineSapling_03", 2.95, 5.55, -2.40, (0, 0, 232), 0.56), ("Env_PineSapling_04", 6.40, 5.20, -2.50, (0, 0, 318), 0.62),
        ("Env_PineSapling_05", 10.15, 5.30, -2.30, (0, 0, 74), 0.58),
        *tuple((f"Env_MidPine_{i + 1:02d}", -5.8 + i * 2.1, 9.2 + (i % 3) * 2.1, -2.8 - (i % 2) * 0.5, (0, 0, (i * 47 + 19) % 360), 0.60 + 0.08 * (i % 3)) for i in range(10)),
        # Dense distant pine treeline along upper ridge (Y=18..27m, lowered needle canopies sealing bald mud horizon!)
        *tuple((f"Env_RidgePine_{i + 1:02d}", -9.5 + i * 2.15, 19.0 + (i % 3) * 3.4, -3.8 - (i % 2) * 0.9, (0, 0, (i * 53) % 360), 0.88 + 0.14 * (i % 3)) for i in range(16)),
        *tuple((f"Env_FarPine_{i + 1:02d}", -7.5 + i * 2.6, 25.2 + (i % 2) * 2.2, -2.6 - (i % 3) * 0.8, (0, 0, (i * 71) % 360), 1.05 + 0.12 * (i % 2)) for i in range(12)),
    )
    return {
        "archery_straw_target": target_list,
        "range_wooden_crate": _place_glb_group(col, "range_wooden_crate.glb", (("Env_RangeCrate_01", -1.42, 1.75, 0.0, (0, 0, 16), 1.0), ("Env_RangeCrate_02", 1.95, 1.85, 0.0, (0, 0, -24), 0.95)), absolute_z=True),
        "range_picnic_bench": _place_glb_group(col, "range_picnic_bench.glb", (("Env_RangePicnicBench", 3.85, 3.45, -0.02, (0, 0, 84), 0.92),)),
        "pine_stump_range": _place_glb_group(col, "pine_stump_range.glb", (("Env_PineStump_01", -2.35, 2.85, -0.05, (0, 0, 24), 0.85), ("Env_PineStump_02", 5.95, 2.85, -0.05, (0, 0, 138), 0.92), ("Env_PineStump_03", 10.10, 2.35, -0.06, (0, 0, 245), 0.96))),
        "fallen_pine_log": _place_glb_group(col, "fallen_pine_log.glb", (("Env_BackstopLog_Base", 11.15, 0.05, -0.06, (0, 0, 92), 1.05), ("Env_BackstopLog_Upper", 11.55, -0.15, 0.72, (0, 0, 87), 0.96), ("Env_BackstopLog_North", 10.85, 3.35, -0.08, (0, 0, 68), 0.92), ("Env_ForestLog_BermN", 2.45, 5.10, -0.08, (0, 0, 12), 0.88))),
        "forest_fern": _place_glb_group(col, "forest_fern.glb", ferns, is_foliage=True),
        "pine_tree_range": _place_glb_group(col, "pine_tree_range.glb", pines, is_foliage=True),
    }


def _create_sun(col: Any, name: str, rot_deg: VEC3, energy: float, angle_deg: float) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.94, 0.83), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _align_target_strike_face(target_root: Any) -> float:
    """Shift target along X so bullseye center strike face (`|Z - 1.36| <= 0.12`) sits at exact `TARGET_POS[0]`."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    tmesh = next((o for o in target_root.children_recursive if o.type == "MESH" and "bullseye" in o.name.lower()), None)
    if tmesh is None:
        return C.TARGET_POS[0]
    ev = tmesh.evaluated_get(deps)
    me = ev.to_mesh()
    try:
        me.transform(ev.matrix_world)
        xs = [v.co.x for v in me.vertices if abs(v.co.z - C.TARGET_POS[2]) <= 0.12]
        actual_x = min(xs) if xs else min(v.co.x for v in me.vertices)
    finally:
        ev.to_mesh_clear()
    target_root.location.x += C.TARGET_POS[0] - actual_x
    bpy.context.view_layer.update()
    return float(target_root.location.x)


def _create_area(col: Any, name: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size: float, spread_deg: float = 92.0, glossy: bool = False) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.size = float(energy), color, float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = bool(glossy)
    col.objects.link(obj)
    return obj


def build_environment(col: Any = None, mats: dict[str, Any] | None = None, local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C Sunlit Pine-Forest Archery Range, 4K HDRI, dense ridge treeline, fixed target & raking lights."""
    if col is None:
        col = bpy.data.collections.get("Env_Pine_Archery_Range") or bpy.data.collections.new("Env_Pine_Archery_Range")
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
    env_root = bpy.data.objects.new("Env_Range_Root", None)
    env_root.empty_display_type, env_root.empty_display_size = "PLAIN_AXES", 0.25
    col.objects.link(env_root)
    if local_roots is not None:
        local_roots.setdefault("env", env_root)
    if mats is None:
        import crossbow_materials as CM
        mats = CM.build_all_materials({"env": env_root})

    world, terrain = _setup_world(), _build_terrain(col, mats)
    fence, bales = _build_range_lane_trim(col, mats)
    bench_obj, props = _build_outdoor_timber_bench(col, mats), _stage_range_props(col, mats)
    target_obj = props["archery_straw_target"][0] if props.get("archery_straw_target") else None
    aligned_root_pos = TARGET_ROOT_POS
    if target_obj is not None:
        aligned_root_pos = (_align_target_strike_face(target_obj), float(target_obj.location.y), float(target_obj.location.z))
    lights = {
        "sun_key": _create_sun(col, "Light_PineRange_SunKey", (44.0, 14.0, -134.0), 5.0, 0.9),
        "trigger_cutaway_key": _create_area(col, "Light_Trigger_CutawayKey", (-0.28, -0.56, 1.66), C.LATCH_POS, 12.0, (1.0, 0.94, 0.84), 0.40, 52.0, glossy=True),
        "trigger_cutaway_fill": _create_area(col, "Light_Trigger_CutawayFill", (0.14, -0.60, 1.48), C.LATCH_POS, 6.0, (0.84, 0.92, 1.0), 0.34, 56.0, glossy=True),
        "crossbow_sky_rim": _create_area(col, "Light_Crossbow_SkyRim", (0.24, 1.25, 2.08), C.CROSSBOW_POS, 42.0, (0.82, 0.91, 1.0), 1.15, 96.0, glossy=True),
        "crossbow_rail_rim": _create_area(col, "Light_Crossbow_RailRim", (0.32, -1.25, 2.18), (0.24, 0.0, 1.38), 18.0, (0.94, 0.96, 1.0), 0.95, 84.0, glossy=True),
        "target_bullseye_key": _create_area(col, "Light_Target_BullseyeKey", (6.50, -2.35, 2.42), C.TARGET_POS, 96.0, (1.0, 0.94, 0.82), 1.75, 88.0, glossy=True),
    }
    print(f"[Env] Mode C Sunlit Pine Archery Range ready: 4K HDRI + 0.9deg Sun + dense ridge treeline + {sum(len(v) for v in props.values())} GLB props", flush=True)
    return {
        "env_root": env_root, "world": world, "terrain": terrain, "timber_fence": fence, "straw_bales": bales,
        "props": props, "target_obj": target_obj, "bench_obj": bench_obj, "lights": lights,
        "bench_pos": BENCH_POS, "bench_top_z": BENCH_TOP_Z, "target_root_pos": aligned_root_pos, "target_strike_pos": C.TARGET_POS, "ground_z": C.GROUND_Z,
    }


build_environment_and_lighting = build_environment
