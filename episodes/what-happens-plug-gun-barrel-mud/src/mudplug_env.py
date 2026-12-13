"""mudplug_env.py — Mode C Muddy Outdoor Proving Range, 4K HDRI & Real GLB Set (S2-30, <= 350 lines).

4K `.exr` HDRI (`kloofendal_48d_partly_cloudy_puresky`) + crisp 0.9 deg Sun + glossy/camera-invisible AREA fills,
sculpted 128x128 wet muddy range terrain + concrete firing pad + all 10 staged real `.glb` props from `assets/`
with 100% clear `-Y` camera corridor and exact `BENCH_TOP_Z = 0.880m` alignment.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import mudplug_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

BENCH_POS: tuple[float, float, float] = (0.020, 0.000, C.GROUND_Z)
BENCH_ANCHOR: tuple[float, float, float] = (0.020, 0.000, C.BENCH_TOP_Z)
VISE_BASE_ANCHOR: tuple[float, float, float] = (C.VISE_POS[0], C.VISE_POS[1], C.BENCH_TOP_Z)
MUD_TROUGH_ANCHOR: tuple[float, float, float] = (C.MUD_TROUGH_POS[0], C.MUD_TROUGH_POS[1], C.BENCH_TOP_Z)
SHIELD_ANCHOR: tuple[float, float, float] = (C.SHIELD_X, 0.120, C.GROUND_Z)


def terrain_height(x: float, y: float) -> float:
    """Deterministic Mode C muddy proving-range elevation (flat pad zone, rising +Y/+X earthen berms)."""
    pad_x = C.smoothstep(-3.8, -2.9, x) * (1.0 - C.smoothstep(1.3, 2.2, x))
    pad_y = C.smoothstep(-4.0, -3.1, y) * (1.0 - C.smoothstep(1.2, 2.1, y))
    pad_mask = pad_x * pad_y
    cam_clear = 1.0 - C.smoothstep(-0.6, 0.4, y)
    mound = max(3.10 * C.smoothstep(3.8, 14.5, y), 3.60 * C.smoothstep(8.2, 19.5, x) * C.smoothstep(-4.5, 1.5, y))
    undul = 0.045 * math.sin(x * 0.62 + y * 0.48) + 0.024 * math.cos(x * 1.45 - y * 1.15) + 0.014 * math.sin(x * 2.8 + y * 2.4)
    rough_h = mound + undul * (1.0 - 0.88 * cam_clear) * (1.0 - pad_mask)
    return C.GROUND_Z - 0.026 * pad_mask + rough_h * (1.0 - pad_mask)


def _resolve_hdri_path() -> Path:
    hdri_id = C.ASSET_IDS["hdri_exterior"]
    cached = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{hdri_id}_4k.exr"
    return cached if (cached.is_file() and cached.stat().st_size > 0) else cc0.fetch_polyhaven_hdri(hdri_id, res="4k", fmt="exr")


def _build_mode_c_world() -> bpy.types.World:
    """Mode C 4K `.exr` outdoor sky (`kloofendal_48d_partly_cloudy_puresky`), dual-branch IBL + camera sky."""
    world = bpy.data.worlds.get("MudPlug_ProvingRangeWorld") or bpy.data.worlds.new("MudPlug_ProvingRangeWorld")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    exr_img = bpy.data.images.load(str(_resolve_hdri_path()), check_existing=True)

    def _branch(strength: float, rot_deg: tuple[float, float, float], sat: float = 1.0, val: float = 1.0) -> Any:
        tc, mp, env, bg = (
            nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"),
            nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeBackground"),
        )
        mp.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot_deg)
        env.image, bg.inputs["Strength"].default_value = exr_img, float(strength)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        col = env.outputs["Color"]
        if abs(sat - 1.0) > 1e-3 or abs(val - 1.0) > 1e-3:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, float(sat), float(val)
            nt.links.new(col, hsv.inputs["Color"])
            col = hsv.outputs["Color"]
        nt.links.new(col, bg.inputs["Color"])
        return bg

    bg_ibl, bg_cam = _branch(1.25, (0.0, 0.0, 28.0), 1.02, 1.00), _branch(0.92, (-2.5, 0.0, 208.0), 1.08, 0.86)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _link_bm(
    col: Any, name: str, bm: Any, mat_list: list[Any],
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh!
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode, obj.location = "XYZ", Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _build_muddy_terrain(col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Sculpted 128x128 wet muddy range floor + downrange earthen rocky berm (`aerial_rocks_04` / `brown_mud_leaves_01`)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_lay = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 7.0 + v.co.x * 17.0, 6.0 + v.co.y * 16.0  # X in [-10, +24], Y in [-10, +22]
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        f.material_index = 1 if f.calc_center_median().z > 0.42 else 0
        for lp in f.loops:
            lp[uv_lay].uv = (lp.vert.co.x * 0.35, lp.vert.co.y * 0.35)
    return _link_bm(col, "Env_MuddyRange_Terrain", bm, [mats["muddy_range_ground"], mats["wet_berm_rocks"]], smooth=True)


def _build_concrete_pad(col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Weathered concrete firing-line pad with exact top surface at `GROUND_Z = 0.000m`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((4.70, 4.75, 0.070)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=2, affect="EDGES")
    return _link_bm(col, "Env_ConcreteFiringPad", bm, [mats["concrete_pad"]], loc=(-0.85, -1.025, C.GROUND_Z - 0.035), smooth=False)


def _force_xyz_and_clean(root: bpy.types.Object) -> list[bpy.types.Object]:
    root.rotation_mode = "XYZ"
    kept: list[bpy.types.Object] = []
    stack = list(root.children)
    while stack:
        o = stack.pop()
        stack.extend(list(o.children))
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.rotation_mode = "XYZ"
        kept.append(o)
    return kept


def _override_materials(objs: list[bpy.types.Object], default_mat: Any = None, name_map: dict[str, Any] | None = None) -> None:
    for o in objs:
        if o.type != "MESH" or o.data is None:
            continue
        matched = next((m for tok, m in (name_map or {}).items() if tok.lower() in o.name.lower()), None)
        mat = matched or default_mat
        if mat is None:
            continue
        if len(o.data.materials) == 0:
            o.data.materials.append(mat)
        else:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = mat


def _place_glb(
    col: Any, filename: str, root_name: str, loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), scale: float = 1.0,
    ground_z0: bool = True, default_mat: Any = None, name_map: dict[str, Any] | None = None,
) -> bpy.types.Object:
    root = cc0.import_3d_asset(ASSETS_DIR / filename, root_name=root_name, collection=col, ground_z0=ground_z0)
    children = _force_xyz_and_clean(root)
    if default_mat is not None or name_map:
        _override_materials(children, default_mat=default_mat, name_map=name_map)
    root.location, root.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if abs(scale - 1.0) > 1e-5:
        root.scale = (scale, scale, scale)
    return root


def _clone_root(
    col: Any, src_root: bpy.types.Object, new_name: str,
    loc: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), scale: float = 1.0,
) -> bpy.types.Object:
    new_root = bpy.data.objects.new(new_name, None)
    new_root.empty_display_type, new_root.empty_display_size, new_root.rotation_mode = "PLAIN_AXES", 0.15, "XYZ"
    new_root.location, new_root.rotation_euler, new_root.scale = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"), (scale, scale, scale)
    col.objects.link(new_root)

    def _dup(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            d = ch.copy()
            d.name, d.rotation_mode, d.parent = f"{new_name}_{ch.name}", "XYZ", p_dst
            col.objects.link(d)
            _dup(ch, d)

    _dup(src_root, new_root)
    return new_root


def _add_target_stakes(col: Any, prefix: str, tx: float, ty: float, rot_z_deg: float, mat: Any) -> None:
    tz, rad = terrain_height(tx, ty), math.radians(rot_z_deg)
    dx, dy = math.cos(rad) * 0.14, math.sin(rad) * 0.14
    for idx, sign in enumerate((-1.0, 1.0), start=1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((0.042, 0.042, 1.15)), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
        _link_bm(col, f"{prefix}_Stake_{idx}", bm, [mat], (tx + dx * sign, ty + dy * sign, tz + 0.50), (0.0, 0.0, rot_z_deg), False)


def _place_group(
    col: Any, filename: str, prefix: str, specs: tuple[tuple[float, float, float, float], ...],
    default_mat: Any = None, z_mode: str = "terrain",
) -> list[bpy.types.Object]:
    """Place a primary `.glb` and lightweight clones from `(x, y, z_off, rot_z_deg)` specs."""
    out: list[bpy.types.Object] = []
    for i, (x, y, z_off, rz) in enumerate(specs, start=1):
        z = (terrain_height(x, y) + z_off) if z_mode == "terrain" else z_off
        if i == 1:
            out.append(_place_glb(col, filename, f"{prefix}_01", (x, y, z), (0.0, 0.0, rz), ground_z0=True, default_mat=default_mat))
        else:
            out.append(_clone_root(col, out[0], f"{prefix}_{i:02d}", (x, y, z), (0.0, 0.0, rz)))
    return out


def _stage_environment_props(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Stage all 10 real `.glb` props from `assets/` strictly keeping the `-Y` camera corridor clear."""
    crate_z = terrain_height(-0.95, 1.48)
    props: dict[str, Any] = {
        "bench": _place_glb(col, "wooden_shooting_bench.glb", "Env_WoodenShootingBench", BENCH_POS, ground_z0=True),
        "shield": _place_glb(
            col, "ballistic_safety_shield.glb", "Env_BallisticSafetyShield", SHIELD_ANCHOR, (0.0, 0.0, 90.0),
            ground_z0=True, name_map={"shield_glass": mats["ballistic_shield_glass"]},
        ),
        "timber_barriers": _place_group(col, "range_timber_barrier.glb", "Env_TimberBarrier", ((-1.55, 2.35, 0.0, 86.0), (2.55, 2.25, 0.0, 94.0))),
        "sandbags": _place_group(
            col, "sandbag_barricade.glb", "Env_Sandbag",
            ((0.35, 1.65, 0.0, 4.0), (0.38, 1.67, 0.215, -3.0), (2.30, 1.78, 0.0, -8.0), (-2.55, 1.88, 0.0, 14.0)),
            default_mat=mats["burlap_sandbag"],
        ),
        "military_crate": _place_glb(col, "tactical_military_crate.glb", "Env_TacticalMilitaryCrate", (-0.95, 1.48, crate_z), (0.0, 0.0, -14.0), ground_z0=True),
        "ammo_boxes": _place_group(
            col, "ammo_box_308.glb", "Env_AmmoBox",
            ((-0.54, 0.22, C.BENCH_TOP_Z, 88.0), (-0.88, 1.46, crate_z + 0.464, 18.0)), z_mode="abs",
        ),
        "targets": _place_group(
            col, "uspsa_target_stand.glb", "Env_USPSATarget",
            ((6.20, 0.55, 0.80, -90.0), (7.10, 1.55, 0.80, -84.0)), default_mat=mats["cardboard_target"],
        ),
        "concrete_barriers": _place_group(
            col, "concrete_range_barrier.glb", "Env_ConcreteBarrier",
            ((-2.90, 3.05, 0.0, 12.0), (1.45, 3.35, 0.0, -4.0), (4.90, 3.55, 0.0, -10.0)),
        ),
        "boulders": _place_group(
            col, "muddy_range_boulders.glb", "Env_MuddyBoulders",
            ((2.40, 6.20, -0.14, 6.0), (-3.20, 6.40, -0.14, -24.0)),
        ),
        "ferns": _place_group(
            col, "range_woodland_fern.glb", "Env_WoodlandFern",
            ((-0.35, 3.95, -0.02, 18.0), (3.65, 3.85, -0.02, -32.0), (6.50, 3.10, -0.02, 44.0)),
        ),
    }
    _add_target_stakes(col, "Env_Target01", 6.20, 0.55, -90.0, mats["bench_wood"])
    _add_target_stakes(col, "Env_Target02", 7.10, 1.55, -84.0, mats["bench_wood"])
    _add_shield_base_stand(col, mats)
    return props


def _add_shield_base_stand(col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """Heavy steel/aluminum H-base stand & clamping channel grounding the polycarbonate blast shield."""
    sx, sy, sz = SHIELD_ANCHOR
    bm = bmesh.new()
    parts = (
        ((0.0,  0.0,  0.032), (0.070, 0.860, 0.044)),  # central shield clamping channel
        ((0.0, -0.34, 0.018), (0.640, 0.056, 0.036)),  # -Y floor stabilizer rail
        ((0.0,  0.34, 0.018), (0.640, 0.056, 0.036)),  # +Y floor stabilizer rail
        ((-0.28, -0.34, 0.008), (0.090, 0.090, 0.016)),  # 4 grounded leveling feet
        (( 0.28, -0.34, 0.008), (0.090, 0.090, 0.016)),
        ((-0.28,  0.34, 0.008), (0.090, 0.090, 0.016)),
        (( 0.28,  0.34, 0.008), (0.090, 0.090, 0.016)),
        ((-0.12, -0.34, 0.075), (0.200, 0.032, 0.085)),  # gusset brackets
        (( 0.12, -0.34, 0.075), (0.200, 0.032, 0.085)),
        ((-0.12,  0.34, 0.075), (0.200, 0.032, 0.085)),
        (( 0.12,  0.34, 0.075), (0.200, 0.032, 0.085)),
    )
    for pos, dim in parts:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Euler((0.0, 0.0, 0.0)).to_matrix().to_4x4())
        for v in bm.verts[-8:]:
            v.co = Vector((v.co.x * dim[0] + pos[0], v.co.y * dim[1] + pos[1], v.co.z * dim[2] + pos[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
    return _link_bm(col, "Env_BallisticShield_SteelStand", bm, [mats["gunmetal_barrel"]], (sx, sy, sz), (0.0, 0.0, 0.0), False)


def _create_sun(
    col: Any, name: str, rot_deg: tuple[float, float, float],
    energy: float = 5.4, angle_deg: float = 0.9, color: tuple[float, float, float] = (1.0, 0.94, 0.85),
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_mode, obj.rotation_euler = "XYZ", Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 105.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.rotation_mode, obj.location = "XYZ", Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C muddy outdoor proving range, 4K HDRI, terrain, 10 real GLBs & studio lighting."""
    del local_roots
    world = _build_mode_c_world()
    terrain, concrete_pad = _build_muddy_terrain(col, mats), _build_concrete_pad(col, mats)
    props = _stage_environment_props(col, mats)

    lights: dict[str, bpy.types.Object] = {
        "sun": _create_sun(col, "Light_Range_Sun", (58.0, -16.0, -32.0), energy=5.4, angle_deg=0.9, color=(1.0, 0.94, 0.85)),
        "hero_key": _create_area_light(col, "Light_Range_HeroKey", (-0.30, -1.05, 1.72), (0.10, 0.0, C.BORE_Z), 55.0, (1.0, 0.96, 0.90), 1.35, 110.0),
        "sky_rim": _create_area_light(col, "Light_Range_SkyRim", (0.28, 1.10, 1.92), (0.18, 0.0, C.BORE_Z), 28.0, (0.64, 0.82, 1.0), 1.50, 102.0),
        "cutaway_fill": _create_area_light(col, "Light_Range_CutawayFill", (-0.35, -0.65, 1.68), (0.18, 0.0, C.BORE_Z), 16.0, (0.94, 0.96, 1.0), 0.95, 96.0),
        "operator_fill": _create_area_light(col, "Light_Range_OperatorFill", (-2.25, -1.55, 2.05), (-2.15, 0.14, 1.35), 26.0, (0.98, 0.96, 0.92), 1.45, 108.0),
    }
    anchors = {
        "bench_pos": BENCH_POS, "bench_top": BENCH_ANCHOR, "vise_base": VISE_BASE_ANCHOR,
        "mud_trough_base": MUD_TROUGH_ANCHOR, "shield_pos": SHIELD_ANCHOR, "operator_pos": C.OPERATOR_POS,
    }
    print(f"[MudPlugEnv] Mode C 4K HDRI + 128x128 terrain + {len(props)} GLB groups + {len(lights)} lights ready", flush=True)
    return {"world": world, "lights": lights, "terrain": terrain, "concrete_pad": concrete_pad, "props": props, "anchors": anchors}


build_environment_and_lighting = build_environment
