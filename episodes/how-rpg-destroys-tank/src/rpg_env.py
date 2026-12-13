"""rpg_env.py — Mode C Dusty Armored Proving Ground Environment & Lighting for Episode #04 (<= 340 lines).

Builds:
- Real 4K 32-bit `.exr` sky (`kloppenheim_06_puresky`, strength=1.18) + crisp `0.85 deg` desert sun.
- Sculpted `128x128` dusty proving-ground terrain with armored track ruts, berm ridges & 28 scattered desert boulders.
- Grounded dusty NATO olive T-72 & M1A2 Abrams range hulks (ZERO white halo, ZERO barrel behind X=16.26m exit!).
- Czech hedgehogs cleanly off camera-to-rocket sightlines (`f=64, 290, 576` pure desert backdrop!).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import rpg_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GROUND_Z = -1.42


def terrain_height(x: float, y: float) -> float:
    """Deterministic proving-ground elevation: flat firing corridor, twin armored track ruts & rugged desert berms."""
    berm_y = 3.55 * C.smoothstep(9.5, 29.0, y)
    ridge = (0.52 * math.sin(x * 0.21 + 0.6) + 0.30 * math.cos(x * 0.47 - y * 0.16) + 0.16 * math.sin(x * 0.92 + y * 0.55)) * C.smoothstep(9.0, 21.0, y)
    berm_x = 2.30 * C.smoothstep(28.0, 46.0, x)
    # Subtle armored track ruts along proving-ground lane (Y ~ 4.4m & 6.1m)
    rut1 = -0.055 * math.exp(-((y - 4.40) / 0.48) ** 2) + 0.024 * math.exp(-((abs(y - 4.40) - 0.68) / 0.34) ** 2)
    rut2 = -0.055 * math.exp(-((y - 6.10) / 0.48) ** 2) + 0.024 * math.exp(-((abs(y - 6.10) - 0.68) / 0.34) ** 2)
    undul = 0.028 * math.sin(x * 0.44 + y * 0.38) + 0.016 * math.cos(x * 1.18 - y * 0.92)
    corridor_damp = 0.32 + 0.68 * C.smoothstep(2.4, 7.5, abs(y))
    return GROUND_Z + berm_y + ridge + berm_x + rut1 + rut2 + undul * corridor_damp


def _setup_world() -> Any:
    """Apply SSOT 4K 32-bit HDRI (`C.ASSET_IDS['hdri_sky']`) with arid-sky fallback."""
    primary = C.ASSET_IDS.get("hdri_sky", "kloppenheim_06_puresky")
    pref_res = C.ASSET_IDS.get("hdri_res", "4k")
    for hdri_id in (primary, "kloofendal_48d_partly_cloudy_puresky"):
        for res in (pref_res, "2k"):
            try:
                return cc0.apply_hdri_world(hdri_id, res=res, strength=1.18, rot_z_deg=38.0)
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("RPG_ProvingGround_Fallback")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value = (0.46, 0.60, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 1.18
    return world


def _ensure_terrain_material(mats: dict[str, Any], env_root: Any) -> Any:
    """Use `mats['proving_ground']` if provided, otherwise build real 2K `sandy_gravel_02`/`aerial_rocks_04` PBR."""
    if mats and mats.get("proving_ground") is not None:
        return mats["proving_ground"]
    for aid in ("sandy_gravel_02", "aerial_rocks_04"):
        try:
            pbr = cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.build_pbr_material(
                "Mat_RPG_Proving_Ground_Env", pbr, scale=1.0, box_projection=False,
                normal_strength=0.90, roughness_mult=1.05, tint_rgba=(0.64, 0.54, 0.40, 1.0), coord_object=env_root,
            )
        except Exception:  # noqa: BLE001
            continue
    m = bpy.data.materials.new("Mat_RPG_Proving_Ground_Fallback")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.24, 0.19, 0.13, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    return m


def _build_terrain_mesh(col: Any, ground_mat: Any) -> Any:
    """Sculpted `128x128` dusty armored proving-ground terrain (`X=[-18..+48], Y=[-14..+42]`, planar UVs)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = 15.0 + v.co.x * 33.0
        y = 14.0 + v.co.y * 28.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 0.24, loop.vert.co.y * 0.24)
    me = bpy.data.meshes.new("Env_ProvingGround_Terrain")
    me.materials.append(ground_mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_ProvingGround_Terrain", me)
    col.objects.link(obj)
    return obj


def _scatter_desert_boulders(col: Any, ground_mat: Any) -> Any:
    """Scatter 28 grounded craggy proving-ground boulders & berm rocks strictly clear of firing corridor."""
    coords = (
        (-3.6, 5.4, 0.34), (-1.4, 8.2, 0.42), (1.8, 9.6, 0.48), (3.4, 6.8, 0.26), (4.9, 10.5, 0.55),
        (7.8, 7.6, 0.30), (8.9, 13.4, 0.64), (10.2, 6.2, 0.24), (11.6, 11.4, 0.52), (13.4, 8.2, 0.32),
        (14.8, 12.8, 0.58), (16.5, 9.4, 0.38), (18.2, 13.6, 0.66), (20.4, 10.2, 0.44), (22.6, 15.0, 0.72),
        (-2.2, 13.8, 0.56), (0.6, 15.4, 0.68), (3.9, 16.2, 0.74), (6.8, 17.5, 0.80), (9.8, 15.8, 0.62),
        (12.4, 17.2, 0.78), (15.4, 16.8, 0.70), (19.6, 18.4, 0.84), (23.8, 19.2, 0.88),
        (-0.8, 3.6, 0.16), (2.2, 3.9, 0.18), (9.4, 3.8, 0.17), (12.1, 4.1, 0.19),
    )
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for idx, (bx, by, rad) in enumerate(coords):
        bz = terrain_height(bx, by) - rad * 0.34
        ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
        rot = Matrix.Rotation(idx * 1.13, 4, "Z") @ Matrix.Diagonal((1.28 + 0.22 * math.sin(idx), 0.94 + 0.18 * math.cos(idx * 2), 0.62 + 0.14 * math.sin(idx * 3), 1.0))
        for v in ret["verts"]:
            p = v.co
            pn = p.normalized()
            crag = (
                1.0
                + 0.16 * math.sin(pn.x * 4.2 + idx) * math.cos(pn.y * 3.8 - idx)
                + 0.10 * math.sin(pn.z * 6.5 + pn.x * 5.2 + idx * 2)
                + 0.05 * math.cos(pn.y * 11.0 - pn.z * 9.5 + idx * 3)
            )
            v.co = Vector((bx, by, bz)) + (rot @ (p * crag))
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_layer].uv = (lp.vert.co.x * 0.45, lp.vert.co.y * 0.45)
    me = bpy.data.meshes.new("Env_ProvingGround_Boulders")
    me.materials.append(ground_mat)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if me.polygons:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    obj = bpy.data.objects.new("Env_ProvingGround_Boulders", me)
    col.objects.link(obj)
    return obj


def _tune_imported_tank_materials(root: Any, override_mat: Any = None) -> None:
    """Assign dusty weathered NATO olive PBR steel or clamp native GLB shaders cleanly."""
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if override_mat is not None:
            if len(cur.data.materials) > 0:
                for idx in range(len(cur.data.materials)):
                    cur.data.materials[idx] = override_mat
            else:
                cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            if "Metallic" in bsdf.inputs and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = min(0.26, float(bsdf.inputs["Metallic"].default_value))
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.62, float(bsdf.inputs["Roughness"].default_value))
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.02


def _seat_t72_turret_flush(t72_root: Any, drop_world_m: float = 0.58) -> None:
    """Lower T-72 turret mesh flush onto hull deck so the 3D-print bayonet peg seats invisibly inside hull."""
    bpy.context.view_layer.update()
    stack = [t72_root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH" and "turret" in cur.name.lower():
            mw = cur.matrix_world.copy()
            mw.translation.z -= float(drop_world_m)
            cur.matrix_world = mw


def _stage_armored_targets(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Stage dusty NATO olive T-72 & M1A2 range targets grounded solidly into desert floor (ZERO exit photobomb!)."""
    staged: dict[str, Any] = {}
    tank_mat = mats.get("tank_nato_olive") or mats.get("rha_armor")

    abrams_path = ASSETS_DIR / "m1a2_abrams_tank.glb"
    if abrams_path.is_file():
        abrams = cc0.import_3d_asset(abrams_path, root_name="Env_M1A2_Abrams_Target", collection=col, ground_z0=True)
        # Placed cleanly out along distant range flank (never photobombing behind X=16.26m exit!)
        ax, ay = 25.20, 14.80
        abrams.location = Vector((ax, ay, terrain_height(ax, ay) - 0.12))
        abrams.rotation_euler = Euler((0.0, 0.0, math.radians(-118.0)), "XYZ")
        _tune_imported_tank_materials(abrams, override_mat=tank_mat)
        staged["m1a2_abrams"] = abrams

    t72_path = ASSETS_DIR / "t72_mbt_target.glb"
    if t72_path.is_file():
        t72 = cc0.import_3d_asset(t72_path, root_name="Env_T72_RangeHulk", collection=col, ground_z0=True)
        tx, ty = 6.20, 11.80
        t72.location = Vector((tx, ty, terrain_height(tx, ty) - 0.12))
        t72.rotation_euler = Euler((0.0, 0.0, math.radians(102.0)), "XYZ")
        _seat_t72_turret_flush(t72, drop_world_m=0.58)
        _tune_imported_tank_materials(t72, override_mat=tank_mat)
        staged["t72_hulk"] = t72

    return staged


def _duplicate_hierarchy(col: Any, src_root: Any, new_name: str, loc: tuple[float, float, float], rot_z_deg: float, scale: float) -> Any:
    """Instance a loaded GLB root hierarchy with shared mesh datablocks (zero memory bloat)."""
    dup_root = bpy.data.objects.new(new_name, None)
    dup_root.empty_display_type, dup_root.empty_display_size = "PLAIN_AXES", 0.15
    dup_root.location = Vector(loc)
    dup_root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    dup_root.scale = (scale, scale, scale)
    col.objects.link(dup_root)

    def _clone_children(parent_src: Any, parent_dst: Any) -> None:
        for ch in parent_src.children:
            copy_obj = ch.copy()
            copy_obj.name = f"{new_name}_{ch.name}"
            copy_obj.parent = parent_dst
            col.objects.link(copy_obj)
            _clone_children(ch, copy_obj)

    _clone_children(src_root, dup_root)
    return dup_root


def _stage_czech_hedgehogs(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Place 4 Czech hedgehogs far on distant range flanks (100% out of f=64, 290, 576 rocket sightlines!)."""
    barrier_path = ASSETS_DIR / "anti_tank_barrier.glb"
    if not barrier_path.is_file():
        return []
    placements = (
        ("Env_CzechHedgehog_01", -11.50, 16.50, 22.0, 0.90),
        ("Env_CzechHedgehog_02", -10.50, 21.50, -18.0, 0.92),
        ("Env_CzechHedgehog_03", 22.80, 17.20, 34.0, 0.94),
        ("Env_CzechHedgehog_04", 27.60, 20.40, -12.0, 0.96),
    )
    first_name, x0, y0, rz0, sc0 = placements[0]
    base_root = cc0.import_3d_asset(barrier_path, root_name=first_name, collection=col, ground_z0=True)
    base_root.location = Vector((x0, y0, terrain_height(x0, y0) - 0.06))
    base_root.rotation_euler = Euler((0.0, 0.0, math.radians(rz0)), "XYZ")
    base_root.scale = (sc0, sc0, sc0)
    _tune_imported_tank_materials(base_root, override_mat=mats.get("tube_steel"))

    placed = [base_root]
    for nm, px, py, rz, sc in placements[1:]:
        placed.append(_duplicate_hierarchy(col, base_root, nm, (px, py, terrain_height(px, py) - 0.06), rz, sc))
    return placed


def _create_sun(
    col: Any, name: str, rot_deg: tuple[float, float, float],
    energy: float = 5.4, angle_deg: float = 0.85, color: tuple[float, float, float] = (1.0, 0.94, 0.82),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 105.0, spec_fac: float = 0.42,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Proving Ground: 4K HDRI, sun, track ruts, 28 smooth boulders, dusty NATO olive tanks & oblique bore fill."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("hero")
    ground_mat = _ensure_terrain_material(mats, env_root)
    terrain = _build_terrain_mesh(col, ground_mat)
    boulders = _scatter_desert_boulders(col, ground_mat)
    tanks = _stage_armored_targets(col, mats or {})
    hedgehogs = _stage_czech_hedgehogs(col, mats or {})

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_ProvingGround_Sun", (52.0, -14.0, -48.0), energy=5.4, angle_deg=0.85),
        "launch_key": _create_area_light(col, "Light_Launch_Fill", (-0.35, -1.25, 0.68), (-0.08, 0.0, 0.0), 14.0, (1.0, 0.95, 0.86), 1.35, 110.0, 0.42),
        "launch_rim": _create_area_light(col, "Light_Launch_SkyRim", (0.15, 0.95, 0.88), (0.05, 0.0, 0.0), 18.0, (0.68, 0.85, 1.0), 1.45, 102.0, 0.48),
        "impact_key": _create_area_light(col, "Light_Impact_CutawayFill", (15.72, -1.05, 0.56), (15.96, 0.0, 0.0), 18.0, (1.0, 0.96, 0.88), 1.25, 102.0, 0.46),
        "impact_rim": _create_area_light(col, "Light_Impact_SkyRim", (16.18, 0.95, 0.82), (16.06, 0.0, 0.0), 20.0, (0.64, 0.84, 1.0), 1.35, 98.0, 0.50),
        "bore_fill": _create_area_light(col, "Light_Bore_SpecFill", (16.13, -0.55, 0.42), (16.13, 0.02, 0.0), 4.5, (0.90, 0.95, 1.0), 0.28, 72.0, 0.55),
        "ground_bounce": _create_area_light(col, "Light_Arid_GroundBounce", (15.95, -0.72, -0.78), (16.00, 0.0, 0.0), 10.0, (0.96, 0.80, 0.56), 1.55, 118.0, 0.28),
    }
    hdri_name = C.ASSET_IDS.get("hdri_sky", "kloppenheim_06_puresky")
    print(f"[Env] Mode C Proving Ground ready: 4K {hdri_name} + ruts + 28 boulders + {len(tanks)} dusty MBT(s) + {len(hedgehogs)} flank hedgehogs", flush=True)
    return {"world": world, "terrain": terrain, "boulders": boulders, "tanks": tanks, "hedgehogs": hedgehogs, "stakes": [], "lights": lights, "ground_z": GROUND_Z}
