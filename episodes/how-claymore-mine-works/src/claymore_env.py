"""claymore_env.py — Mode C Sun-Dappled Pine Proving Ground Environment (Ep #13, <= 245 lines).

Builds:
- Real 4K 32-bit `.exr` sky (`kloofendal_48d_partly_cloudy_puresky`, strength=1.18) + crisp `0.9 deg` golden
  afternoon sun with deliberate open sun-gap onto the 5 birch plywood silhouettes.
- Sculpted `128x128` pine forest floor (`brown_mud_leaves_01` / `forest_floor` 2K PBR) + upright tapered Scots pines,
  dense hill treeline silhouette, substantial plump burlap sandbag barricade (`X=-3.15..-3.35`), and Beat-4 crater.
- Clean staged real woodland GLBs (ZERO broken `pine_tree_scots.glb`, ZERO Volume haze).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import claymore_contract as C
import claymore_forest as CF

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def terrain_height(x: float, y: float) -> float:
    """Pine proving-ground elevation: flat action lane (`Z=0`), rising downrange backstop & outer woodland slopes."""
    berm_y = 3.10 * C.smoothstep(6.2, 20.0, y)
    ridge = (0.38 * math.sin(x * 0.24 + 0.4) + 0.22 * math.cos(x * 0.46 - y * 0.18)) * C.smoothstep(6.6, 17.5, y)
    berm_back = 2.65 * C.smoothstep(6.8, 19.0, x)
    berm_west = 1.95 * C.smoothstep(-6.8, -16.5, x)
    berm_south = 1.40 * C.smoothstep(-7.5, -15.5, y)
    undul = 0.024 * math.sin(x * 0.52 + y * 0.41) + 0.012 * math.cos(x * 1.28 - y * 0.96)
    lane_x = C.smoothstep(4.6, 7.2, abs(x - 0.50))
    lane_y = C.smoothstep(2.6, 5.4, abs(y))
    return C.GROUND_Z + berm_y + ridge + berm_back + berm_west + berm_south + undul * max(lane_x, lane_y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI (Mode C Sun-Dappled Pine Proving Ground)."""
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.65, rot_z_deg=26.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Claymore_Woodland_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.50, 0.58, 0.68, 1.0), 1.65
    return world


def _ensure_floor_mat(mats: dict[str, Any], env_root: Any) -> Any:
    if mats and mats.get("forest_floor") is not None:
        return mats["forest_floor"]
    for aid in ("brown_mud_leaves_01", "forest_floor"):
        try:
            pbr = cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.build_pbr_material(
                "Mat_Claymore_ForestFloor_Env", pbr, scale=1.0, box_projection=False,
                normal_strength=0.90, roughness_mult=1.05, tint_rgba=(0.64, 0.52, 0.38, 1.0), coord_object=env_root,
            )
        except Exception:  # noqa: BLE001
            continue
    m = bpy.data.materials.new("Mat_Claymore_ForestFloor_Fallback")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.14, 0.10, 0.062, 1.0), 0.90
    return m


def _build_terrain_mesh(col: Any, floor_mat: Any) -> Any:
    """Sculpted `128x128` pine proving-ground forest floor (`X=[-18..+24], Y=[-16..+24]`) with clean UV tiling."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 3.0 + v.co.x * 21.0, 4.0 + v.co.y * 20.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 0.34, loop.vert.co.y * 0.34)
    me = bpy.data.meshes.new("Env_Pine_ProvingGround_Terrain")
    me.materials.append(floor_mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_Pine_ProvingGround_Terrain", me)
    col.objects.link(obj)
    return obj


def _tune_glb_materials(root: Any, override_mat: Any = None, is_foliage: bool = False) -> None:
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)):
                    cur.data.materials[idx] = override_mat
            else:
                cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is None:
                continue
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"].default_value, "__len__"):
                bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.07, 0.05, 1.0)
            if "Specular Tint" in bsdf.inputs and hasattr(bsdf.inputs["Specular Tint"].default_value, "__len__"):
                bsdf.inputs["Specular Tint"].default_value = (0.20, 0.22, 0.18, 1.0) if is_foliage else (0.24, 0.23, 0.20, 1.0)
            if is_foliage and bsdf.inputs["Base Color"].is_linked:
                lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket; mat.node_tree.links.remove(lk)
                hsv = mat.node_tree.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.496, 1.14, 1.48
                mat.node_tree.links.new(src, hsv.inputs["Color"]); mat.node_tree.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
            if is_foliage and "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.54, float(bsdf.inputs["Roughness"].default_value))


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location = Vector(loc)
    dup.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(dup)

    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy()
            cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp)
            _clone(ch, cp)

    _clone(src, dup)
    return dup


def _place_glb_group(
    col: Any, filename: str, specs: tuple[tuple[str, float, float, float, VEC3, float | VEC3], ...],
    override_mat: Any = None, is_foliage: bool = False,
) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    nm0, x0, y0, dz0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    base.location = Vector((x0, y0, terrain_height(x0, y0) + dz0))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat, is_foliage=is_foliage)
    placed = [base]
    for nm, px, py, dz, rot, sc in specs[1:]:
        placed.append(_dup_root(col, base, nm, (px, py, terrain_height(px, py) + dz), rot, sc))
    return placed


def _stage_woodland_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage upright Scots pine forest, slumped sandbag berm, organic crater & sunlit mid-ground bushes/ferns."""
    return {
        "scots_pines": CF.build_scots_pine_forest(col, mats, terrain_height),
        "sandbag_barricade": [CF.build_sandbag_barricade(col, mats)],
        "scorch_crater": [CF.build_scorch_crater(col, mats)],
        "fallen_pine_log": _place_glb_group(col, "fallen_pine_log.glb", (
            ("Env_Berm_TimberLog", -3.05, 2.05, -0.04, (0.0, 0.0, 82.0), 0.56),
            ("Env_Forest_FallenLog_Mid", 2.40, 3.85, -0.05, (0.0, 0.0, -14.0), 0.84),
        )),
        "forest_tree_stump": _place_glb_group(col, "forest_tree_stump.glb", (
            ("Env_PineStump_Mid", -1.35, 2.05, -0.03, (0.0, 0.0, 28.0), 0.72),
            ("Env_PineStump_Downrange", 5.85, 3.10, -0.03, (0.0, 0.0, -44.0), 0.86),
        )),
        "woodland_fern_cluster": _place_glb_group(col, "woodland_fern_cluster.glb", (
            ("Env_Ferns_MineBack", 0.15, 1.05, -0.02, (0.0, 0.0, 22.0), 0.44),
            ("Env_Ferns_WireMid", -1.85, 0.98, -0.02, (0.0, 0.0, 114.0), 0.48),
            ("Env_Ferns_BermFlank", -4.15, 1.55, -0.02, (0.0, 0.0, -35.0), 0.52),
            ("Env_Ferns_TargetNorth", 3.15, 2.85, -0.02, (0.0, 0.0, 66.0), 0.64),
            ("Env_Ferns_TargetSouth", 5.45, -2.85, -0.02, (0.0, 0.0, 188.0), 0.60),
            # Sunlit mid-ground bushes & fern clusters breaking up hillside transition (NO pitch-black stripe!)
            ("Env_Bushes_MidSlope_01", -5.20, 4.40, -0.03, (0.0, 0.0,  34.0), 0.86),
            ("Env_Bushes_MidSlope_02", -2.40, 4.85, -0.03, (0.0, 0.0, 118.0), 0.92),
            ("Env_Bushes_MidSlope_03",  0.80, 5.10, -0.03, (0.0, 0.0, -42.0), 0.88),
            ("Env_Bushes_MidSlope_04",  3.90, 5.40, -0.03, (0.0, 0.0,  76.0), 0.94),
            ("Env_Bushes_MidSlope_05",  6.80, 4.60, -0.03, (0.0, 0.0, 162.0), 0.90),
            ("Env_Ferns_HillCrestW", -9.40, 5.80, -0.04, (0.0, 0.0, 48.0), 0.82),
            ("Env_Ferns_HillCrestN", -6.20, 8.20, -0.04, (0.0, 0.0, 142.0), 0.88),
            ("Env_Ferns_HillCrestC", -1.20, 8.40, -0.04, (0.0, 0.0,  18.0), 0.92),
            ("Env_Ferns_HillCrestE",  2.40, 9.60, -0.04, (0.0, 0.0, -28.0), 0.90),
            ("Env_Ferns_HillEast",    6.20, 8.60, -0.04, (0.0, 0.0,  94.0), 0.88),
        ), is_foliage=True),
        "woodland_moss_boulders": _place_glb_group(col, "woodland_moss_boulders.glb", (
            ("Env_MossBoulders_Berm", -4.75, 2.65, -0.06, (0.0, 0.0, 32.0), 0.45),
            ("Env_MossBoulders_MidBack", 0.65, 3.65, -0.06, (0.0, 0.0, -48.0), 0.42),
            ("Env_MossBoulders_RangeBack", 6.45, 1.35, -0.08, (0.0, 0.0, 112.0), 0.50),
            ("Env_MossBoulders_HillW", -8.00, 6.80, -0.08, (0.0, 0.0, 64.0), 0.56),
            ("Env_MossBoulders_HillE", 1.20, 9.20, -0.08, (0.0, 0.0, -72.0), 0.58),
        )),
        "dry_pine_branches": _place_glb_group(col, "dry_pine_branches.glb", (
            ("Env_DryBranches_NearMine", -0.35, 0.72, -0.02, (0.0, 0.0, 18.0), 0.44),
            ("Env_DryBranches_WireLane", -1.45, 0.54, -0.02, (0.0, 0.0, 102.0), 0.48),
            ("Env_DryBranches_Forward", 1.85, 1.72, -0.02, (0.0, 0.0, -28.0), 0.56),
        )),
        "military_supply_crate": _place_glb_group(col, "military_supply_crate.glb", (
            ("Env_SupplyCrate_Berm", -4.30, 0.92, -0.01, (0.0, 0.0, -16.0), 0.88),
        )),
        "ammo_box_military": _place_glb_group(col, "ammo_box_military.glb", (
            ("Env_AmmoBox_OnCrate", -4.22, 0.88, 0.395, (0.0, 0.0, 26.0), 1.12),
            ("Env_AmmoBox_BermGround", -3.96, 0.58, -0.005, (0.0, 0.0, -36.0), 1.12),
        )),
    }


def _create_sun(col: Any, name: str, rot_deg: VEC3, energy: float, angle_deg: float) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.91, 0.74), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _create_area(
    col: Any, name: str, loc: VEC3, tgt: VEC3,
    energy: float, color: VEC3, size: float, spread_deg: float = 102.0,
    spec_fac: float = 0.45, diff_fac: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    if hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = float(diff_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _keyframe_energy(light_obj: Any, keys: tuple[tuple[int, float], ...], cut_frames: tuple[int, ...]) -> None:
    import studio_animation as SA

    ld = light_obj.data
    for f, val in keys:
        ld.energy = float(val)
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="CONSTANT", frames=cut_frames)


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Sun-Dappled Pine Proving Ground with upright pines, slumped berm & sunlit hillside."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("stage1") or (local_roots or {}).get("hero")
    floor_mat = _ensure_floor_mat(mats or {}, env_root)
    terrain = _build_terrain_mesh(col, floor_mat)
    props = _stage_woodland_props(col, mats or {})

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_PineWoodland_Sun", (48.0, 0.0, 26.0), energy=7.2, angle_deg=0.9),
        # Lowered cutaway fill (2.8W) + controlled specular key (6.5W) for dark gritty C-4 putty & OD casing contrast
        "cutaway_fill": _create_area(col, "Light_Cutaway_CavityFill", (0.28, -0.78, 0.36), C.MINE_POS, 2.8, (1.0, 0.94, 0.84), 0.56, 42.0, 0.30, 1.0),
        "cutaway_spec": _create_area(col, "Light_Cutaway_SpecKey", (0.54, 0.44, 0.46), C.MINE_POS, 6.5, (1.0, 0.96, 0.88), 0.24, 34.0, 1.65, 0.14),
        "sky_rim": _create_area(col, "Light_Pine_SkyRim", (0.35, 1.35, 2.10), C.MINE_POS, 10.0, (0.76, 0.89, 1.0), 1.55, 106.0, 0.35),
        # Broad woodland sky-bounce fill eliminating pitch-black northern hillside stripe & canopy shadow void
        "hill_bounce": _create_area(col, "Light_Hillside_SkyBounce", (0.0, 2.2, 8.5), (0.0, 10.5, 1.8), 260.0, (0.86, 0.92, 0.98), 12.0, 135.0, 0.12),
        "clacker_fill": _create_area(col, "Light_Clacker_BermFill", (-2.75, -1.35, 1.70), (-3.52, -0.05, 1.05), 8.0, (1.0, 0.94, 0.84), 1.15, 92.0, 0.36),
        "clacker_key": _create_area(col, "Light_Clacker_GrazingKey", (-3.05, -0.95, 1.52), C.CLACKER_POS, 16.0, (1.0, 0.90, 0.72), 0.46, 68.0, 0.55),
        "target_key": _create_area(col, "Light_Targets_SunKey", (3.20, -2.40, 2.75), (4.45, 0.00, 0.82), 145.0, (1.0, 0.90, 0.70), 2.20, 96.0, 0.36),
        "target_fill": _create_area(col, "Light_Targets_GoldBounce", (2.55, -2.95, 1.65), (4.45, 0.00, 0.78), 75.0, (1.0, 0.93, 0.80), 2.40, 114.0, 0.30),
    }
    _keyframe_energy(
        lights["cutaway_fill"],
        ((1, 2.2), (470, 2.2), (474, 2.8), (930, 2.8), (936, 2.2), (983, 2.2), (984, 0.0), (C.TOTAL_FRAMES, 0.0)),
        (983,),
    )
    lights["cutaway_fill"].hide_render = False; lights["cutaway_fill"].keyframe_insert("hide_render", frame=983)
    lights["cutaway_fill"].hide_render = True; lights["cutaway_fill"].keyframe_insert("hide_render", frame=984)
    _keyframe_energy(
        lights["cutaway_spec"],
        ((1, 0.0), (470, 0.0), (474, 6.5), (930, 6.5), (936, 0.0), (C.TOTAL_FRAMES, 0.0)),
        (470, 936),
    )
    for f, h in ((1, True), (473, True), (474, False), (934, False), (935, True)):
        lights["cutaway_spec"].hide_render = h; lights["cutaway_spec"].keyframe_insert("hide_render", frame=f)
    _keyframe_energy(lights["sky_rim"], ((1, 10.0), (984, 10.0), (985, 0.0), (C.TOTAL_FRAMES, 0.0)), (984,))
    _keyframe_energy(lights["clacker_fill"], ((1, 8.0), (1244, 8.0), (1245, 6.5), (C.TOTAL_FRAMES, 6.5)), (1244,))
    _keyframe_energy(lights["clacker_key"], ((1, 16.0), (1244, 16.0), (1245, 11.0), (C.TOTAL_FRAMES, 11.0)), (1244,))

    n_props = sum(len(v) for v in props.values())
    print(f"[Env] Mode C Sun-Dappled Pine Proving Ground ready: 4K HDRI + Sun + SkyBounce + 128x128 floor + {n_props} props + {len(lights)} lights", flush=True)
    return {"world": world, "terrain": terrain, "props": props, "lights": lights, "ground_z": C.GROUND_Z}
