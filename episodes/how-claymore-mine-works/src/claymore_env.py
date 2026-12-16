"""claymore_env.py — Mode C Sun-Dappled Pine Proving Ground Environment (Ep #13, <= 345 lines)."""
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
    lane_x, lane_y = C.smoothstep(4.6, 7.2, abs(x - 0.50)), C.smoothstep(2.6, 5.4, abs(y))
    return C.GROUND_Z + berm_y + ridge + berm_back + berm_west + berm_south + undul * max(lane_x, lane_y)


def _setup_world() -> Any:
    """Apply real 4K `.exr` HDRI with boosted diffuse skylight & lifted lower-hemisphere forest bounce (ZERO black hills)."""
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.65, rot_z_deg=26.0)
            nt = world.node_tree
            out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
            bg_cam = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
            env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
            if out is not None and bg_cam is not None and env is not None:
                lp, bg_ibl, add_c, mx = (nt.nodes.new(t) for t in ("ShaderNodeLightPath", "ShaderNodeBackground", "ShaderNodeMix", "ShaderNodeMixShader"))
                add_c.data_type, add_c.blend_type, add_c.inputs[0].default_value = "RGBA", "ADD", 1.0
                add_c.inputs[7].default_value, bg_ibl.inputs["Strength"].default_value = (0.10, 0.13, 0.09, 1.0), 2.85
                for a, b in ((env.outputs["Color"], add_c.inputs[6]), (add_c.outputs[2], bg_ibl.inputs["Color"]), (lp.outputs["Is Camera Ray"], mx.inputs["Fac"]), (bg_ibl.outputs["Background"], mx.inputs[1]), (bg_cam.outputs["Background"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
                    nt.links.new(a, b)
            return world
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Claymore_Woodland_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.50, 0.58, 0.68, 1.0), 2.2
    return world


def _ensure_floor_mat(mats: dict[str, Any], env_root: Any) -> Any:
    if mats and mats.get("forest_floor") is not None:
        return mats["forest_floor"]
    for aid in ("brown_mud_leaves_01", "forest_floor"):
        try:
            pbr = cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.build_pbr_material("Mat_Claymore_ForestFloor_Env", pbr, scale=1.0, box_projection=False, normal_strength=0.90, roughness_mult=1.05, tint_rgba=(0.64, 0.52, 0.38, 1.0), coord_object=env_root)
        except Exception:  # noqa: BLE001
            continue
    m = bpy.data.materials.new("Mat_Claymore_ForestFloor_Fallback"); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.14, 0.10, 0.062, 1.0), 0.90
    return m


def _build_terrain_mesh(col: Any, floor_mat: Any) -> Any:
    """Sculpted `128x128` pine proving-ground floor (`X=[-18..+24], Y=[-16..+24]`) + `Crater_Indent` Beat-4 3D bowl."""
    import studio_animation as SA
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 3.0 + v.co.x * 21.0, 4.0 + v.co.y * 20.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for loop in f.loops: loop[uv_layer].uv = (loop.vert.co.x * 0.34, loop.vert.co.y * 0.34)
    me = bpy.data.meshes.new("Env_Pine_ProvingGround_Terrain"); me.materials.append(floor_mat)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Env_Pine_ProvingGround_Terrain", me); col.objects.link(obj)
    sk0, sk1 = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Crater_Indent", from_mix=False)
    for i, v in enumerate(sk0.data):
        dx, dy = v.co.x - 0.12, v.co.y; r = math.hypot(dx, dy)
        if r < 1.25:
            # Depress coarse 33cm terrain cleanly BELOW sculpted high-res crater bowl (ZERO triangle poke-through!)
            sk1.data[i].co = Vector((v.co.x, v.co.y, v.co.z - 0.18 * C.smoothstep(1.20, 0.48, r)))
    for f, val in ((1, 0.0), (984, 0.0), (985, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sk1.value = val; sk1.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="CONSTANT", frames=(984,))
    return obj


def _tune_glb_materials(root: Any, override_mat: Any = None, is_foliage: bool = False) -> None:
    seen: set[int] = set()
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)): cur.data.materials[idx] = override_mat
            else:
                cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes and mat.node_tree) or id(mat) in seen: continue
            seen.add(id(mat)); nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if bsdf is None: continue
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"].default_value, "__len__"):
                bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.07, 0.04, 1.0)
            if "Specular Tint" in bsdf.inputs and hasattr(bsdf.inputs["Specular Tint"].default_value, "__len__"):
                bsdf.inputs["Specular Tint"].default_value = (0.16, 0.17, 0.12, 1.0) if is_foliage else (0.24, 0.23, 0.20, 1.0)
            if is_foliage:
                col_sock = None
                if bsdf.inputs["Base Color"].is_linked:
                    lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket; nt.links.remove(lk)
                    hsv, mx_ol = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.475, 0.68, 1.48
                    mx_ol.data_type, mx_ol.inputs[0].default_value, mx_ol.inputs[7].default_value = "RGBA", 0.22, (0.095, 0.092, 0.042, 1.0)
                    nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], mx_ol.inputs[6])
                    nt.links.new(mx_ol.outputs[2], bsdf.inputs["Base Color"]); col_sock = mx_ol.outputs[2]
                else:
                    bsdf.inputs["Base Color"].default_value = (0.092, 0.088, 0.040, 1.0)
                if "Roughness" in bsdf.inputs:
                    if bsdf.inputs["Roughness"].is_linked:
                        rlk = bsdf.inputs["Roughness"].links[0]; rsrc = rlk.from_socket; nt.links.remove(rlk)
                        rmr = nt.nodes.new("ShaderNodeMapRange"); rmr.clamp = True
                        rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.64, 0.84
                        nt.links.new(rsrc, rmr.inputs["Value"]); nt.links.new(rmr.outputs["Result"], bsdf.inputs["Roughness"])
                    else:
                        bsdf.inputs["Roughness"].default_value = max(0.68, float(bsdf.inputs["Roughness"].default_value))
                if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.14
                if out is not None:
                    has_a = "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].is_linked
                    a_sock = bsdf.inputs["Alpha"].links[0].from_socket if has_a else None
                    if a_sock is not None:
                        nt.links.remove(bsdf.inputs["Alpha"].links[0]); bsdf.inputs["Alpha"].default_value = 1.0
                    trans, mx_t, tr = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
                    if col_sock is not None: nt.links.new(col_sock, trans.inputs["Color"])
                    else: trans.inputs["Color"].default_value = (0.11, 0.10, 0.045, 1.0)
                    mx_t.inputs["Fac"].default_value = 0.38
                    nt.links.new(bsdf.outputs["BSDF"], mx_t.inputs[1]); nt.links.new(trans.outputs["BSDF"], mx_t.inputs[2])
                    surf = mx_t.outputs["Shader"]
                    if a_sock is not None:
                        mx_a = nt.nodes.new("ShaderNodeMixShader")
                        nt.links.new(a_sock, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2])
                        surf = mx_a.outputs["Shader"]
                    lp, mul_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMixShader")
                    mul_s.operation, mul_s.inputs[1].default_value = "MULTIPLY", 0.78
                    nt.links.new(lp.outputs["Is Shadow Ray"], mul_s.inputs[0]); nt.links.new(mul_s.outputs["Value"], mx_s.inputs["Fac"])
                    nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])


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
    """Stage Scots pines, varied berm, 3D crater, grounded logs/stumps & dense treeline underbrush."""
    return {
        "scots_pines": CF.build_scots_pine_forest(col, mats, terrain_height),
        "sandbag_barricade": [CF.build_sandbag_barricade(col, mats)],
        "scorch_crater": [CF.build_scorch_crater(col, mats)],
        "wire_lane_detail": [CF.build_wire_lane_micro_detail(col, mats)],
        "woodland_moss_boulders": CF.build_sculpted_moss_boulders(col, mats, terrain_height),
        "fallen_pine_log": _place_glb_group(col, "fallen_pine_log.glb", (
            ("Env_Berm_TimberLog", -3.05, 2.05, -0.22, (4.0, -4.0, 82.0), 0.56),
            ("Env_Forest_FallenLog_Mid", 2.40, 3.85, -0.26, (-5.0, 4.0, -14.0), 0.84),
        )),
        "forest_tree_stump": _place_glb_group(col, "forest_tree_stump.glb", (
            ("Env_PineStump_Mid", -1.35, 2.05, -0.18, (0.0, 0.0, 28.0), 0.72),
            ("Env_PineStump_Downrange", 5.85, 3.10, -0.20, (0.0, 0.0, -44.0), 0.86),
        )),
        "woodland_fern_cluster": _place_glb_group(col, "woodland_fern_cluster.glb", (
            ("Env_Ferns_MineBack", -1.15, 2.35, -0.04, (0.0, 0.0, 22.0), 0.52),
            ("Env_Ferns_StumpBase", -1.55, 1.85, -0.04, (0.0, 0.0, 140.0), 0.50),
            ("Env_Ferns_LogBase1", 1.95, 3.55, -0.04, (0.0, 0.0, 45.0), 0.62),
            ("Env_Ferns_LogBase2", 2.85, 3.70, -0.04, (0.0, 0.0, 195.0), 0.58),
            ("Env_Ferns_WireMid", -2.15, 1.90, -0.02, (0.0, 0.0, 114.0), 0.46),
            ("Env_Ferns_BermFlank", -4.15, 1.55, -0.02, (0.0, 0.0, -35.0), 0.52),
            ("Env_Ferns_TargetNorth", 3.15, 2.85, -0.02, (0.0, 0.0, 66.0), 0.60),
            ("Env_Ferns_TargetSouth", 5.45, -2.85, -0.02, (0.0, 0.0, 188.0), 0.58),
            ("Env_Bushes_MidSlope_01", -5.20, 4.40, -0.03, (0.0, 0.0,  34.0), 0.88),
            ("Env_Bushes_MidSlope_02", -2.40, 4.85, -0.03, (0.0, 0.0, 118.0), 0.94),
            ("Env_Bushes_MidSlope_03",  0.80, 5.10, -0.03, (0.0, 0.0, -42.0), 0.92),
            ("Env_Bushes_MidSlope_04",  3.90, 5.40, -0.03, (0.0, 0.0,  76.0), 0.96),
            ("Env_Bushes_MidSlope_05",  6.80, 4.60, -0.03, (0.0, 0.0, 162.0), 0.94),
            ("Env_Bushes_Treeline_01", -3.40, 8.80, -0.06, (0.0, 0.0,  22.0), 1.35),
            ("Env_Bushes_Treeline_02", -0.20, 9.40, -0.06, (0.0, 0.0, 110.0), 1.42),
            ("Env_Bushes_Treeline_03",  3.20, 9.80, -0.06, (0.0, 0.0, -54.0), 1.45),
            ("Env_Bushes_Treeline_04",  6.60, 9.40, -0.06, (0.0, 0.0,  86.0), 1.40),
            ("Env_Bushes_Treeline_05",  9.80, 8.20, -0.06, (0.0, 0.0, 174.0), 1.38),
            ("Env_Ferns_HillCrestW", -9.40, 5.80, -0.04, (0.0, 0.0, 48.0), 0.88),
            ("Env_Ferns_HillCrestN", -6.20, 8.20, -0.04, (0.0, 0.0, 142.0), 0.96),
        ), is_foliage=True),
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
    ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.92, 0.78), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld); obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj); return obj


def _create_area(col: Any, name: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size: float, spread_deg: float = 102.0, spec_fac: float = 0.45, diff_fac: float = 1.0) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj); return obj


def _keyframe_energy(light_obj: Any, keys: tuple[tuple[int, float], ...], cut_frames: tuple[int, ...]) -> None:
    import studio_animation as SA
    ld = light_obj.data
    for f, val in keys: ld.energy = float(val); ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="CONSTANT", frames=cut_frames)


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Pine Proving Ground with lifted shadow bounce, front-3/4 Claymore key & Beat-4 soldier lighting."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("stage1") or (local_roots or {}).get("hero")
    terrain, props = _build_terrain_mesh(col, _ensure_floor_mat(mats or {}, env_root)), _stage_woodland_props(col, mats or {})
    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_PineWoodland_Sun", (48.0, 0.0, 26.0), energy=5.4, angle_deg=1.0),
        "front_key": _create_area(col, "Light_Claymore_FrontKey", (0.76, -0.58, 0.54), C.MINE_POS, 24.0, (1.0, 0.94, 0.82), 0.52, 62.0, 0.72, 1.0),
        "cutaway_fill": _create_area(col, "Light_Cutaway_CavityFill", (0.34, -0.78, 0.36), C.MINE_POS, 4.5, (1.0, 0.95, 0.86), 0.62, 56.0, 0.32, 1.0),
        "cutaway_spec": _create_area(col, "Light_Cutaway_SpecKey", (0.54, 0.44, 0.46), C.MINE_POS, 4.0, (1.0, 0.96, 0.88), 0.28, 38.0, 0.85, 0.16),
        "sky_rim": _create_area(col, "Light_Pine_SkyRim", (0.35, 1.35, 2.10), C.MINE_POS, 12.0, (0.78, 0.90, 1.0), 1.55, 106.0, 0.35),
        "hill_bounce": _create_area(col, "Light_Hillside_SkyBounce", (1.5, 1.8, 9.5), (2.5, 11.5, 2.0), 2600.0, (0.84, 0.91, 0.98), 14.0, 145.0, 0.08),
        "canopy_bounce": _create_area(col, "Light_Canopy_GroundBounce", (1.5, 3.8, 0.6), (3.5, 11.0, 5.8), 1800.0, (0.78, 0.86, 0.68), 14.0, 150.0, 0.05),
        "clacker_fill": _create_area(col, "Light_Clacker_BermFill", (-2.65, -1.25, 1.72), (-3.55, -0.04, 1.12), 14.0, (1.0, 0.94, 0.85), 1.25, 96.0, 0.32),
        "clacker_key": _create_area(col, "Light_Clacker_GrazingKey", (-2.85, -0.85, 1.62), (-3.55, -0.10, 1.16), 24.0, (1.0, 0.91, 0.74), 0.60, 74.0, 0.48),
        "target_key": _create_area(col, "Light_Targets_SunKey", (3.20, -2.40, 2.75), (4.45, 0.00, 0.82), 155.0, (1.0, 0.91, 0.72), 2.20, 96.0, 0.36),
        "target_fill": _create_area(col, "Light_Targets_GoldBounce", (2.55, -2.95, 1.65), (4.45, 0.00, 0.78), 85.0, (1.0, 0.93, 0.80), 2.40, 114.0, 0.30),
        "wire_sun_fill": _create_area(col, "Light_WireLane_SunFill", (-1.35, -1.75, 2.20), (-1.70, -0.15, 0.05), 115.0, (1.0, 0.93, 0.78), 2.10, 108.0, 0.62, 1.0),
        "finale_gold_rim": _create_area(col, "Light_Finale_GoldenRim", (-4.85, 1.45, 2.35), (-3.58, 0.00, 1.18), 0.0, (1.0, 0.78, 0.44), 1.35, 76.0, 0.75, 1.0),
    }
    for lname in ("hill_bounce", "canopy_bounce", "wire_sun_fill"):
        if hasattr(lights[lname], "visible_glossy"): lights[lname].visible_glossy = (lname == "wire_sun_fill")
    _keyframe_energy(lights["front_key"], ((1, 18.0), (255, 18.0), (256, 24.0), (470, 24.0), (474, 11.0), (983, 11.0), (984, 0.0), (C.TOTAL_FRAMES, 0.0)), (255, 983))
    lights["front_key"].hide_render = False; lights["front_key"].keyframe_insert("hide_render", frame=983)
    lights["front_key"].hide_render = True; lights["front_key"].keyframe_insert("hide_render", frame=984)
    _keyframe_energy(lights["cutaway_fill"], ((1, 4.5), (470, 4.5), (474, 5.2), (983, 5.2), (984, 0.0), (C.TOTAL_FRAMES, 0.0)), (983,))
    lights["cutaway_fill"].hide_render = False; lights["cutaway_fill"].keyframe_insert("hide_render", frame=983)
    lights["cutaway_fill"].hide_render = True; lights["cutaway_fill"].keyframe_insert("hide_render", frame=984)
    _keyframe_energy(lights["cutaway_spec"], ((1, 0.0), (470, 0.0), (474, 5.2), (928, 5.2), (936, 0.0), (C.TOTAL_FRAMES, 0.0)), (470, 936))
    for f, h in ((1, True), (473, True), (474, False), (934, False), (935, True)):
        lights["cutaway_spec"].hide_render = h; lights["cutaway_spec"].keyframe_insert("hide_render", frame=f)
    _keyframe_energy(lights["wire_sun_fill"], ((1, 115.0), (278, 115.0), (284, 0.0), (C.TOTAL_FRAMES, 0.0)), (284,))
    for f, h in ((1, False), (282, False), (284, True)):
        lights["wire_sun_fill"].hide_render = h; lights["wire_sun_fill"].keyframe_insert("hide_render", frame=f)
    _keyframe_energy(lights["sky_rim"], ((1, 12.0), (984, 12.0), (985, 0.0), (C.TOTAL_FRAMES, 0.0)), (984,))
    _keyframe_energy(lights["clacker_fill"], ((1, 16.0), (1244, 16.0), (1245, 34.0), (C.TOTAL_FRAMES, 34.0)), (1244,))
    _keyframe_energy(lights["clacker_key"], ((1, 26.0), (1244, 26.0), (1245, 52.0), (C.TOTAL_FRAMES, 52.0)), (1244,))
    _keyframe_energy(lights["finale_gold_rim"], ((1, 0.0), (1244, 0.0), (1245, 165.0), (C.TOTAL_FRAMES, 165.0)), (1244,))
    for f, h in ((1, True), (1244, True), (1245, False)):
        lights["finale_gold_rim"].hide_render = h; lights["finale_gold_rim"].keyframe_insert("hide_render", frame=f)
    print(f"[Env] Mode C Pine Proving Ground ready: 4K HDRI + Sun + Sky/CanopyBounce + 128x128 floor + {sum(len(v) for v in props.values())} props + {len(lights)} lights", flush=True)
    return {"world": world, "terrain": terrain, "props": props, "lights": lights, "ground_z": C.GROUND_Z}
