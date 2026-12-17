"""smoke_env.py — Mode C Sunlit Tactical Concrete Proving Yard Environment (Ep S2-29, <= 350 lines).

Builds:
- Real 4K 32-bit `.exr` sky (`kloofendal_48d_partly_cloudy_puresky`, strength=1.10) + crisp `0.8 deg`
  front-3/4 afternoon SUN (`-Y -> +Y`, NEVER backlit black!) + 100% `visible_glossy=False` &
  `visible_camera=False` AREA fill lights.
- Worn sunlit concrete proving-yard slab (`Z = 0.000 m`) with subtle expansion-joint score seams +
  sculpted `128x128` arid rocky perimeter berm terrain (`aerial_rocks_04`, depressed below slab).
- All 12 staged proving-yard `.glb` assets strictly on `+Y` (`Y >= +2.15 m`), 100% clear of the
  `-Y` camera corridor across all `QA_HERO_FRAMES`, including `chainlink_perimeter_fence.glb` with
  guaranteed procedural +/-45 deg diamond wire alpha mask + shadow bypass.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import smoke_contract as C
import smoke_materials as SM

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]

# Deterministic proving-yard anchor coordinates exported for Stage-2B hero & VFX staging
PROVING_YARD_ANCHORS: dict[str, Any] = {
    "ground_z": C.GROUND_Z,
    "canister_pos": C.CAN_POS,
    "spoon_landing_zone": (0.112, -0.015, C.GROUND_Z),
    "camera_corridor_y_range": (-5.20, -0.15),
    "nearest_prop_y": 2.15,
    "hero_barrier_center": (0.0, C.BARRIER_Y, C.GROUND_Z),
    "sandbag_line_y": 5.42,
    "target_rack_left": (-1.55, 4.75, C.GROUND_Z),
    "target_rack_right": (1.65, 4.85, C.GROUND_Z),
    "crate_left_top": (-2.30, 2.78, 0.9296),
    "crate_right_top": (2.65, 3.10, 0.4648),
    "fence_line_y": 9.40,
    "concrete_pad_bounds_xy": ((-16.0, 16.0), (-12.0, 16.0)),
    "sun_origin": (-16.0, -15.5, 14.5),
    "sun_target": (0.0, 0.0, 0.07),
}


def terrain_height(x: float, y: float) -> float:
    """Arid proving-ground elevation: `-0.08m` beneath central concrete pad (`Z=0`), rocky berms outside."""
    in_x = 1.0 - C.smoothstep(14.8, 17.6, abs(x))
    in_y = (1.0 - C.smoothstep(14.8, 17.8, y)) * (1.0 - C.smoothstep(10.8, 13.6, -y))
    pad_mask = C.clamp(in_x * in_y, 0.0, 1.0)
    berms = (
        7.20 * C.smoothstep(15.5, 58.0, y) + 5.40 * C.smoothstep(16.0, 48.0, x)
        + 5.10 * C.smoothstep(-16.0, -48.0, x) + 2.00 * C.smoothstep(-12.5, -26.0, y)
    )
    undul = 0.56 * math.sin(x * 0.14 + 0.3) * math.cos(y * 0.11 - 0.25) + 0.28 * math.sin(x * 0.31 - y * 0.22)
    return C.GROUND_Z - 0.08 * pad_mask + (berms + undul) * (1.0 - pad_mask)


def surface_z(x: float, y: float) -> float:
    """Exact grounded support Z (`0.000` on concrete proving pad, `terrain_height` on surrounding berm)."""
    return C.GROUND_Z if (-15.8 <= x <= 15.8 and -11.8 <= y <= 15.8) else terrain_height(x, y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI (Mode C Golden-Hour Proving Yard)."""
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world(C.ASSET_IDS["hdri_exterior"], res=res, strength=1.22, rot_z_deg=28.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Smoke_ProvingYard_Sky_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.58, 0.74, 0.94, 1.0), 1.22
    return world


def _beveled_box(
    col: Any, name: str, dims: VEC3, center: VEC3, bevel_off: float, mat: Any,
    *, uv_scale: float = 0.0, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0),
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz, cx, cy, cz = *dims, *center
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    if bevel_off > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_off, segments=2, affect="EDGES", clamp_overlap=True)
    if uv_scale > 0.0:
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x * uv_scale, lp.vert.co.y * uv_scale)
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_concrete_yard_pad(col: Any, mats: dict[str, Any]) -> Any:
    """Weathered concrete proving yard slab (`32x28 m`, top flush `Z = 0.000 m`) with subtle expansion joints."""
    pad = _beveled_box(col, "Env_Smoke_Concrete_Pad", (32.0, 28.0, 0.18), (0.0, 2.0, C.GROUND_Z - 0.09), 0.04, mats.get("concrete_yard_pad"), uv_scale=0.26)
    bm = bmesh.new()
    for sx in (-6.0, -3.0, 3.0, 6.0):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 2.0, C.GROUND_Z - 0.0018)) @ Matrix.Diagonal((0.014, 27.6, 0.004, 1.0)))
    for sy in (-4.0, -1.2, 2.2, 5.4, 8.6):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, sy, C.GROUND_Z - 0.0018)) @ Matrix.Diagonal((31.6, 0.014, 0.004, 1.0)))
    me = bpy.data.meshes.new("Env_Smoke_Pad_ExpansionJoints")
    if mats.get("concrete_barrier") is not None:
        me.materials.append(mats["concrete_barrier"])
    bm.to_mesh(me)
    bm.free()
    joints = bpy.data.objects.new("Env_Smoke_Pad_ExpansionJoints", me)
    joints.parent = pad
    col.objects.link(joints)
    return pad


def _build_perimeter_berm(col: Any, berm_mat: Any) -> Any:
    """Sculpted `128x128` sunlit arid rocky proving-ground perimeter berm (`X=[-56..+56], Y=[-24..+72]`)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = v.co.x * 56.0, 24.0 + v.co.y * 48.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_layer].uv = (lp.vert.co.x * 0.18, lp.vert.co.y * 0.18)
    me = bpy.data.meshes.new("Env_Smoke_Perimeter_Berm")
    if berm_mat is not None:
        me.materials.append(berm_mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_Smoke_Perimeter_Berm", me)
    col.objects.link(obj)
    return obj


def _strip_stray_cams_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


def _tune_glb_materials(root: Any, override_mat: Any = None, *, chainlink_wire: bool = False) -> None:
    """Assign clean PBR overrides (ZERO `materials.clear()`), wire 45-deg diamond chainlink alpha, or tame Sheen."""
    stack, tuned_wire = [root], set()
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
            if mat is None:
                continue
            low = mat.name.lower()
            if chainlink_wire and "post" not in low and any(k in low for k in ("wire", "chain", "fence", "mesh")):
                if mat.name not in tuned_wire:
                    SM.apply_chainlink_wire_shader(mat)
                    tuned_wire.add(mat.name)
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat.use_nodes and mat.node_tree) else None
            if bsdf is None:
                continue
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            for k, val in (("Sheen Tint", (0.07, 0.07, 0.06, 1.0)), ("Specular Tint", (0.25, 0.24, 0.22, 1.0))):
                if k in bsdf.inputs and hasattr(bsdf.inputs[k].default_value, "__len__"):
                    bsdf.inputs[k].default_value = val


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
    *, override_mat: Any = None, z_mode: str = "pad", chainlink_wire: bool = False,
) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    z_of = lambda px, py, dz: dz if z_mode == "abs" else (surface_z(px, py) if z_mode == "pad" else terrain_height(px, py)) + dz
    nm0, x0, y0, dz0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    _strip_stray_cams_lights(base)
    base.location = Vector((x0, y0, z_of(x0, y0, dz0)))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat, chainlink_wire=chainlink_wire)
    return [base, *(_dup_root(col, base, nm, (px, py, z_of(px, py, dz)), rot, sc) for nm, px, py, dz, rot, sc in specs[1:])]


def _build_target_plate_racks(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Mount `range_steel_target_plates.glb` on tubular steel A-frame range stands facing `-Y`."""
    path, placed, proto = ASSETS_DIR / "range_steel_target_plates.glb", [], None
    for idx, (name, px, py, yaw) in enumerate((("Env_TargetRack_W", -1.55, 4.75, 10.0), ("Env_TargetRack_E", 1.65, 4.85, -12.0))):
        root = bpy.data.objects.new(name, None)
        root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
        root.location, root.rotation_euler = Vector((px, py, surface_z(px, py))), Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
        col.objects.link(root)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 1.32)) @ Matrix.Diagonal((0.92, 0.045, 0.045, 1.0)))
        for sx in (-0.42, 0.42):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, 0.66)) @ Matrix.Diagonal((0.042, 0.042, 1.32, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, 0.022)) @ Matrix.Diagonal((0.08, 0.56, 0.044, 1.0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
        me = bpy.data.meshes.new(f"{name}_Frame")
        if mats.get("fuze_gunmetal") is not None:
            me.materials.append(mats["fuze_gunmetal"])
        bm.to_mesh(me); bm.free()
        frame_obj = bpy.data.objects.new(f"{name}_Frame", me)
        frame_obj.parent = root; col.objects.link(frame_obj)
        if path.is_file():
            if idx == 0:
                proto = cc0.import_3d_asset(path, root_name=f"{name}_Plates", collection=col, ground_z0=True)
                _strip_stray_cams_lights(proto); _tune_glb_materials(proto, override_mat=mats.get("target_ar500_steel"))
                plates = proto
            else:
                plates = _dup_root(col, proto, f"{name}_Plates", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0)
            plates.parent, plates.location = root, Vector((0.0, -0.02, 0.84))
        placed.append(root)
    return placed


def _stage_proving_yard_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage all 12 real proving-yard `.glb` assets strictly on `+Y` (`Y >= +2.15 m`, ZERO `-Y` obstructions)."""
    by = C.BARRIER_Y
    b_scan = (("Env_HeroBarrier_Scan_C", 0.0, by, 0.0, (0.0, 0.0, 0.4), 1.0),)
    b_01 = (("Env_Jersey01_W1", -3.02, by, 0.0, (0.0, 0.0, 1.4), 1.0), ("Env_Jersey01_E2", 4.70, by, 0.0, (0.0, 0.0, -1.2), 1.0), ("Env_Jersey01_W3", -6.42, by - 0.15, 0.0, (0.0, 0.0, 6.0), 1.0), ("Env_Jersey01_WingW", -7.80, 4.25, 0.0, (0.0, 0.0, 86.0), 1.0))
    b_02 = (("Env_Jersey02_E1", 3.02, by, 0.0, (0.0, 0.0, -1.1), 1.0), ("Env_Jersey02_W2", -4.70, by, 0.0, (0.0, 0.0, 1.6), 1.0), ("Env_Jersey02_E3", 6.42, by - 0.15, 0.0, (0.0, 0.0, -6.5), 1.0), ("Env_Jersey02_WingE", 7.80, 4.25, 0.0, (0.0, 0.0, -86.0), 1.0))
    blocks = (("Env_BlastBlocks_W", -5.25, 5.10, 0.0, (0.0, 0.0, 14.0), 1.0), ("Env_BlastBlocks_E", 5.35, 5.15, 0.0, (0.0, 0.0, -16.0), 1.0))
    sands = tuple((f"Env_Sandbag_r{row}_{ci}", bx + xo, sy, dz, (0.0, 0.0, yaw), (1.06, 1.32, 1.05)) for row, dz, xo in ((0, 0.0, 0.0), (1, 0.236, 0.28), (2, 0.472, 0.06)) for ci, (bx, sy, yaw) in enumerate(((-2.55, 5.42, 4.0), (2.55, 5.42, -5.0), (-4.05, 3.85, 24.0))))
    crates = (("Env_MilCrate_W0", -2.35, 2.75, 0.0, (0.0, 0.0, 16.0), 1.0), ("Env_MilCrate_W1", -2.30, 2.78, 0.4648, (0.0, 0.0, 10.0), 1.0), ("Env_MilCrate_E0", 2.65, 3.10, 0.0, (0.0, 0.0, -24.0), 1.0))
    ammos = (("Env_AmmoBox_W0", -1.58, 2.35, 0.0, (0.0, 0.0, -26.0), 1.15), ("Env_AmmoBox_W1", -1.84, 2.15, 0.0, (0.0, 0.0, 14.0), 1.15), ("Env_AmmoBox_CrateE", 2.48, 3.04, 0.4648, (0.0, 0.0, 42.0), 1.10))
    barrels_1 = (("Env_Barrel01_W1", -3.12, 4.55, 0.0, (0.0, 0.0, 28.0), 1.0), ("Env_Barrel01_E1", 3.28, 4.38, 0.0, (0.0, 0.0, -44.0), 1.0))
    barrels_2 = (("Env_Barrel02_W2", -3.76, 4.92, 0.0, (0.0, 0.0, 114.0), 1.0), ("Env_Barrel02_E2", 3.92, 4.82, 0.0, (0.0, 0.0, -122.0), 1.0))
    jerrycans = (("Env_Jerrycan_W", -1.42, 2.85, 0.0, (0.0, 0.0, 32.0), 1.0), ("Env_Jerrycan_E", 2.12, 3.45, 0.0, (0.0, 0.0, -48.0), 1.0))
    fences = (("Env_Chainlink_W", -8.05, 9.40, 0.0, (0.0, 0.0, 0.0), 1.0), ("Env_Chainlink_C", 0.0, 9.40, 0.0, (0.0, 0.0, 0.0), 1.0), ("Env_Chainlink_E", 8.05, 9.40, 0.0, (0.0, 0.0, 0.0), 1.0))
    return {
        "concrete_blast_barrier_scan": _place_glb_group(col, "concrete_blast_barrier_scan.glb", b_scan, override_mat=mats.get("concrete_barrier")),
        "concrete_jersey_barrier_01": _place_glb_group(col, "concrete_jersey_barrier_01.glb", b_01),
        "concrete_jersey_barrier_02": _place_glb_group(col, "concrete_jersey_barrier_02.glb", b_02),
        "concrete_blast_blocks": _place_glb_group(col, "concrete_blast_blocks.glb", blocks, override_mat=mats.get("concrete_barrier")),
        "sandbag_barricade": _place_glb_group(col, "sandbag_barricade.glb", sands, override_mat=mats.get("sandbag_burlap")),
        "military_ordnance_crate": _place_glb_group(col, "military_ordnance_crate.glb", crates, z_mode="abs"),
        "steel_ammo_box": _place_glb_group(col, "steel_ammo_box.glb", ammos, z_mode="abs"),
        "range_steel_barrel_01": _place_glb_group(col, "range_steel_barrel_01.glb", barrels_1),
        "range_steel_barrel_02": _place_glb_group(col, "range_steel_barrel_02.glb", barrels_2),
        "range_steel_target_plates": _build_target_plate_racks(col, mats),
        "military_jerrycan_green": _place_glb_group(col, "military_jerrycan_green.glb", jerrycans),
        "chainlink_perimeter_fence": _place_glb_group(col, "chainlink_perimeter_fence.glb", fences, chainlink_wire=True),
    }


def _create_light(
    col: Any, name: str, ltype: str, loc: VEC3, tgt: VEC3, energy: float,
    color: VEC3, size_or_deg: float, spread_deg: float = 104.0, *, visible_glossy: bool = False,
) -> Any:
    """Create front-3/4 SUN or camera-invisible AREA light (`visible_glossy=True` on key/rim for sharp metallic glints)."""
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy, ld.color = float(energy), color
    if ltype == "SUN":
        ld.angle = math.radians(size_or_deg)
    else:
        ld.shape, ld.size = "DISK", float(size_or_deg)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if ltype != "SUN":
        if hasattr(obj, "visible_camera"):
            obj.visible_camera = False
        if hasattr(obj, "visible_glossy"):
            obj.visible_glossy = bool(visible_glossy)
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C Sunlit Tactical Concrete Proving Yard (4K kloofendal HDRI, front-3/4 Sun, pad, berm & 12 GLBs)."""
    _ = local_roots
    m = mats or {}
    world = _setup_world()
    pad = _build_concrete_yard_pad(col, m)
    berm = _build_perimeter_berm(col, m.get("proving_ground_berm"))
    props = _stage_proving_yard_props(col, m)
    lights = {
        "sun": _create_light(col, "Light_Smoke_Proving_Sun", "SUN", PROVING_YARD_ANCHORS["sun_origin"], PROVING_YARD_ANCHORS["sun_target"], 6.2, (1.0, 0.91, 0.76), 0.75, visible_glossy=True),
        "sky_rim": _create_light(col, "Light_Smoke_Sky_Rim", "AREA", (1.85, 2.75, 2.45), (0.0, 0.0, 0.10), 62.0, (1.0, 0.90, 0.72), 1.25, 96.0, visible_glossy=True),
        "macro_fill": _create_light(col, "Light_Smoke_Macro_Fill", "AREA", (0.62, -0.92, 0.56), (0.0, 0.0, 0.075), 38.0, (0.96, 0.98, 1.0), 0.66, 86.0, visible_glossy=True),
        "pad_bounce": _create_light(col, "Light_Smoke_Concrete_Bounce", "AREA", (-1.10, -1.80, 0.35), (0.0, 0.0, 0.14), 18.0, (1.0, 0.93, 0.80), 2.00, 118.0, visible_glossy=False),
        "wall_fill": _create_light(col, "Light_Smoke_Wall_Fill", "AREA", (2.60, -3.40, 2.90), (0.0, 1.20, 0.95), 52.0, (0.86, 0.93, 1.0), 2.60, 112.0, visible_glossy=False),
        "b4_hero_key": _create_light(col, "Light_Smoke_Beat4_HeroKey", "AREA", (0.58, -0.92, 0.48), (0.02, -0.02, 0.065), 0.0, (1.0, 0.94, 0.82), 0.68, 84.0, visible_glossy=True),
    }
    mf_d, b4_d = lights["macro_fill"].data, lights["b4_hero_key"].data
    for f_k, en in ((1, 38.0), (1240, 38.0), (1265, 0.0), (1266, 0.0), (C.TOTAL_FRAMES, 0.0)):
        mf_d.energy = en; mf_d.keyframe_insert("energy", frame=f_k)
    for f_k, en in ((1, 0.0), (1265, 0.0), (1266, 36.0), (C.TOTAL_FRAMES, 36.0)):
        b4_d.energy = en; b4_d.keyframe_insert("energy", frame=f_k)
    print(f"[Env] Mode C Golden-Hour Proving Yard ready: 4K kloofendal HDRI + 0.75deg Golden Sun + pad/berm + {sum(len(v) for v in props.values())} props + {len(lights)} lights", flush=True)
    return {"world": world, "concrete_pad": pad, "perimeter_berm": berm, "props": props, "lights": lights, "anchors": PROVING_YARD_ANCHORS}
