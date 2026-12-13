"""eod_env.py — Mode C Sunlit Concrete Desert EOD Proving Pad Environment (Ep #18, <= 340 lines).

Builds:
- Real 4K 32-bit `.exr` sky (`kloofendal_48d_partly_cloudy_puresky`, strength=1.12) + crisp `0.9 deg` desert sun.
- Weathered `36x36 m` concrete proving pad (`Z=0.000`) + beveled blast pedestal (`top Z=0.72 m` + Beat 4 scorch cap)
  + high-frequency rocky `128x128` desert perimeter terrain (`aerial_rocks_04` UV PBR) + 16 ridge boulder clusters.
- Tightly packed 3-course staggered canvas burlap sandbags, concrete blast barriers (incl. Beat 4 standoff barrier
  shielding the kneeling operator), ammo/detonator boxes & steel-posted warning signs — ZERO Volume haze, ZERO occlusions.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def terrain_height(x: float, y: float) -> float:
    """High-frequency rocky desert proving-ground elevation: depressed `-0.06m` under pad, craggy berms outside."""
    in_x = 1.0 - C.smoothstep(17.2, 19.6, abs(x))
    in_y = (1.0 - C.smoothstep(19.2, 21.8, y)) * (1.0 - C.smoothstep(15.2, 17.8, -y))
    pad_mask = C.clamp(in_x * in_y, 0.0, 1.0)
    outside = 1.0 - pad_mask
    berms = (
        7.80 * C.smoothstep(20.0, 56.0, y) + 6.10 * C.smoothstep(18.5, 50.0, x)
        + 5.40 * C.smoothstep(-18.5, -48.0, x) + 2.60 * C.smoothstep(-16.5, -34.0, y)
    )
    ridge = (
        0.92 * abs(math.sin(x * 0.13 + 0.4) * math.cos(y * 0.12 - 0.25))
        + 0.46 * math.sin(x * 0.34 - y * 0.29) * math.cos(x * 0.19 + y * 0.22)
        + 0.22 * math.sin(x * 0.78 + y * 0.64) + 0.12 * math.cos(x * 1.42 - y * 1.18)
    )
    return C.PAD_Z - 0.06 * pad_mask + (berms + ridge) * outside


def _surface_z(x: float, y: float) -> float:
    """Exact grounded support Z (`0.000` on concrete proving pad, `terrain_height` on surrounding desert)."""
    return C.PAD_Z if (-17.9 <= x <= 17.9 and -15.9 <= y <= 19.9) else terrain_height(x, y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI (Mode C Sunlit Concrete Desert)."""
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.12, rot_z_deg=26.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("EOD_Desert_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.58, 0.72, 0.90, 1.0), 1.12
    return world


def _beveled_box(
    col: Any, name: str, dims: VEC3, center: VEC3, bevel_off: float, mat: Any,
    *, taper_top: float = 1.0, uv_scale: float = 0.0, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0),
) -> Any:
    """Create a beveled box mesh with `me.materials.append` strictly before `bm.to_mesh`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = dims
    cx, cy, cz = center
    for v in bm.verts:
        tp = taper_top if v.co.z > 0.0 else 1.0
        v.co = Vector((cx + v.co.x * sx * tp, cy + v.co.y * sy * tp, cz + v.co.z * sz))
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


def _build_desert_terrain(col: Any, desert_mat: Any) -> Any:
    """High-frequency rocky `128x128` arid desert perimeter terrain (`X=[-52..+56], Y=[-36..+66]`)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 2.0 + v.co.x * 54.0, 15.0 + v.co.y * 51.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_layer].uv = (lp.vert.co.x * 0.42, lp.vert.co.y * 0.42)
    me = bpy.data.meshes.new("Env_Desert_ProvingTerrain")
    if desert_mat is not None:
        me.materials.append(desert_mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_ProvingTerrain", me)
    col.objects.link(obj)
    return obj


def _build_pedestal_scorch(col: Any, mats: dict[str, Any]) -> Any:
    """Blast-scorched charred crater cap & blackened debris fragments on pedestal top for Beat 4 (1681..1920)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.225, radius2=0.195, depth=0.012,
                          matrix=Matrix.Translation((0.0, 0.0, 0.006)))
    for idx, (dx, dy, ang, sx, sy, sz) in enumerate((
        (-0.08, 0.06, 22.0, 0.075, 0.022, 0.010), (0.09, -0.05, -38.0, 0.068, 0.018, 0.009),
        (-0.02, -0.09, 64.0, 0.055, 0.026, 0.008), (0.05, 0.08, -14.0, 0.048, 0.020, 0.008),
    )):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((dx, dy, 0.014 + (idx % 2) * 0.003))
                              @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new("Env_Pedestal_BlastScorch_Mesh")
    if mats.get("scorch_char") is not None:
        me.materials.append(mats["scorch_char"])
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("Env_Pedestal_BlastScorch", me)
    obj.location = Vector((C.BOMB_POS[0], C.BOMB_POS[1], C.PEDESTAL_TOP_Z + 0.001))
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj


def _tune_glb_materials(root: Any, override_mat: Any = None) -> None:
    """Replace GLB slots safely (ZERO `materials.clear()`) or tame glossy Sheen/Specular on imported PBR."""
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
                bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.06, 0.05, 1.0)
            if "Specular Tint" in bsdf.inputs and hasattr(bsdf.inputs["Specular Tint"].default_value, "__len__"):
                bsdf.inputs["Specular Tint"].default_value = (0.24, 0.23, 0.20, 1.0)


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    """Instance an imported GLB hierarchy sharing mesh datablocks cleanly."""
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
    override_mat: Any = None, use_pad_z: bool = True,
) -> list[Any]:
    """Import a staged GLB once and place 1..N grounded instances."""
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    z_fn = _surface_z if use_pad_z else terrain_height
    nm0, x0, y0, dz0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    base.location = Vector((x0, y0, z_fn(x0, y0) + dz0))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat)
    placed = [base]
    for nm, px, py, dz, rot, sc in specs[1:]:
        placed.append(_dup_root(col, base, nm, (px, py, z_fn(px, py) + dz), rot, sc))
    return placed


def _build_warning_sign_posts(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Mount `explosive_warning_sign.glb` securely onto real steel posts anchored in concrete plinths."""
    path = ASSETS_DIR / "explosive_warning_sign.glb"
    placed: list[Any] = []
    sign_proto: Any = None
    for idx, (name, px, py, yaw) in enumerate((("Env_WarnSign_East", 1.65, 3.95, -14.0), ("Env_WarnSign_West", -4.85, 3.95, 12.0))):
        root = bpy.data.objects.new(name, None)
        root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
        root.location = Vector((px, py, _surface_z(px, py)))
        root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
        col.objects.link(root)

        _beveled_box(col, f"{name}_Plinth", (0.28, 0.28, 0.12), (0.0, 0.0, 0.06), 0.010, mats.get("concrete_barrier"), parent=root)
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.96)) @ Matrix.Diagonal((0.055, 0.055, 1.76, 1.0)))
        for bz in (1.38, 1.66):
            bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.0, -0.010, bz)) @ Matrix.Diagonal((0.12, 0.072, 0.028, 1.0)))
        bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
        me_s = bpy.data.meshes.new(f"{name}_SteelPost")
        if mats.get("parkerized_steel") is not None:
            me_s.materials.append(mats["parkerized_steel"])
        bm_s.to_mesh(me_s)
        bm_s.free()
        post = bpy.data.objects.new(f"{name}_SteelPost", me_s)
        post.parent = root
        col.objects.link(post)

        if path.is_file():
            if idx == 0:
                sign_proto = cc0.import_3d_asset(path, root_name=f"{name}_Placard", collection=col, ground_z0=True)
                _tune_glb_materials(sign_proto, override_mat=None)
                sign_obj = sign_proto
            else:
                sign_obj = _dup_root(col, sign_proto, f"{name}_Placard", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0)
            sign_obj.parent, sign_obj.location = root, Vector((0.0, -0.036, 1.24))
        placed.append(root)
    return placed


def _stage_proving_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage grounded proving-pad GLBs: barriers (incl. Beat 4 standoff), tight sandbags & 16 deeply seated ridge boulders."""
    barrier_specs = tuple(
        (f"Env_Barrier_N{i+1:02d}", -6.30 + i * 2.15, 5.45, 0.0, (0.0, 0.0, (1.2, -0.8, 0.6, -1.1, 0.9, -0.6, 1.4)[i]), 1.0)
        for i in range(7)
    ) + (
        ("Env_Barrier_E01", 7.90, 2.95, 0.0, (0.0, 0.0, 88.0), 1.0),
        ("Env_Barrier_E02", 7.95, 0.80, 0.0, (0.0, 0.0, 91.5), 1.0),
        ("Env_Barrier_E03", 7.90, -1.35, 0.0, (0.0, 0.0, 89.0), 1.0),
        # Physical standoff concrete blast barrier shielding the Beat 4 kneeling safe operator (clear of Beats 1-3 & operator!)
        ("Env_Barrier_Beat4_Standoff", 0.72, 2.95, 0.0, (0.0, 0.0, -26.0), (0.95, 0.95, 0.72)),
    )
    # Tightly interlocked 3-course canvas burlap sandbags (1.66m pitch < 1.80m width -> zero gaps!)
    sand_specs: list[tuple[str, float, float, float, VEC3, VEC3]] = []
    for row, dz, x_off in ((0, 0.0, 0.0), (1, 0.215, 0.34), (2, 0.430, 0.06)):
        for ci, bx in enumerate((-2.50, -0.84, 0.82, 2.48, 4.14, 5.78)):
            sand_specs.append((f"Env_Sandbag_N_r{row}_{ci}", bx + x_off, 4.55, dz, (0.0, 0.0, (ci % 2) * 1.1 - 0.5), (1.02, 1.24, 1.04)))
        for ci, by in enumerate((2.15, 0.48)):
            sand_specs.append((f"Env_Sandbag_E_r{row}_{ci}", 6.95, by + x_off * 0.4, dz, (0.0, 0.0, 90.0), (1.02, 1.24, 1.04)))
    b_rows = (
        ("N01", -16.5, 22.8, -0.40, 22.0, 1.55), ("N02", -12.0, 21.6, -0.40, 78.0, 1.15), ("N03", -7.2, 24.4, -0.42, 114.0, 1.85), ("N04", -4.2, 22.2, -0.40, 165.0, 1.32),
        ("N05",   0.8, 25.8, -0.42, 208.0, 1.95), ("N06",  3.4, 23.0, -0.40, 254.0, 1.28), ("N07",  7.8, 23.6, -0.42, 292.0, 1.72), ("N08", 11.6, 21.8, -0.40,  36.0, 1.22),
        ("N09",  16.2, 24.0, -0.42, 144.0, 1.82), ("R01", -10.5, 31.5, -0.46, 52.0, 2.40), ("R02", -1.8, 33.2, -0.46, 188.0, 2.65), ("R03",  9.4, 30.8, -0.46, 310.0, 2.35),
        ("E01",  20.4,  4.2, -0.40,  64.0, 1.52), ("E02",  21.8, -4.4, -0.40, 152.0, 1.68), ("W01", -20.6, 8.8, -0.40, 240.0, 1.48), ("W02", -21.8, 15.2, -0.42, 96.0, 1.78),
    )
    boulder_specs = tuple((f"Env_DesertBoulder_{k}", x, y, dz, (0.0, 0.0, yaw), sc) for k, x, y, dz, yaw, sc in b_rows)
    ammo_specs = (
        ("Env_AmmoBox_Pad01", -3.72, 3.65, 0.0, (0.0, 0.0,  18.0), 1.25), ("Env_AmmoBox_Pad02", -3.40, 3.78, 0.0, (0.0, 0.0, -24.0), 1.25),
        ("Env_AmmoBox_Pad03",  5.85, 3.62, 0.0, (0.0, 0.0,  76.0), 1.25), ("Env_AmmoBox_Beat4", -0.88, 3.78, 0.0, (0.0, 0.0,  28.0), 1.15),
    )
    det_specs = (("Env_DetonatorBox_Standoff", -0.58, 4.10, 0.0, (0.0, 0.0, -20.0), 1.05),)
    return {
        "concrete_blast_barrier": _place_glb_group(col, "concrete_blast_barrier.glb", barrier_specs, override_mat=mats.get("concrete_barrier"), use_pad_z=True),
        "sandbag_barricade": _place_glb_group(col, "sandbag_barricade.glb", tuple(sand_specs), override_mat=mats.get("sandbag_burlap"), use_pad_z=True),
        "desert_boulder_rock": _place_glb_group(col, "desert_boulder_rock.glb", boulder_specs, override_mat=None, use_pad_z=False),
        "ordnance_ammo_box": _place_glb_group(col, "ordnance_ammo_box.glb", ammo_specs, override_mat=None, use_pad_z=True),
        "eod_detonator_box": _place_glb_group(col, "eod_detonator_box.glb", det_specs, override_mat=None, use_pad_z=True),
        "explosive_warning_sign": _build_warning_sign_posts(col, mats),
    }


def _create_light(
    col: Any, name: str, ltype: str, loc: VEC3, tgt: VEC3,
    energy: float, color: VEC3, size_or_deg: float, spread_deg: float = 104.0, spec_fac: float = 0.45,
) -> Any:
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy, ld.color = float(energy), color
    if ltype == "SUN":
        ld.angle = math.radians(size_or_deg)
    else:
        ld.shape, ld.size = "DISK", float(size_or_deg)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if ltype != "SUN" and hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Concrete Desert EOD Proving Pad: 4K HDRI, 0.9deg sun, concrete pad, rocky desert & props."""
    _ = local_roots
    m = mats or {}
    world = _setup_world()
    pad = _beveled_box(col, "Env_Concrete_ProvingPad", (36.0, 36.0, 0.16), (0.0, 2.0, C.PAD_Z - 0.08), 0.04, m.get("concrete_pad"), uv_scale=0.28)
    ped_h = C.PEDESTAL_TOP_Z - 0.018
    ped_loc = (C.BOMB_POS[0], C.BOMB_POS[1], C.PAD_Z)
    pedestal = _beveled_box(col, "Env_Concrete_BlastPedestal", (0.56, 0.56, ped_h), (0.0, 0.0, ped_h * 0.5), 0.014, m.get("concrete_barrier"), taper_top=0.90, loc=ped_loc)
    _beveled_box(col, "Env_BlastPedestal_SteelCap", (0.46, 0.46, 0.018), (0.0, 0.0, ped_h + 0.009), 0.004, m.get("parkerized_steel"), loc=ped_loc)
    scorch = _build_pedestal_scorch(col, m)
    terrain = _build_desert_terrain(col, m.get("desert_terrain"))
    props = _stage_proving_props(col, m)

    lights: dict[str, Any] = {
        "sun": _create_light(col, "Light_EOD_Desert_Sun", "SUN", (18.0, -14.0, 22.0), (1.0, 0.0, 1.0), 5.6, (1.0, 0.94, 0.84), 0.9),
        "sky_rim": _create_light(col, "Light_EOD_Desert_SkyRim", "AREA", (-0.85, 2.35, 2.75), C.TECH_CHEST_POS, 36.0, (0.74, 0.88, 1.0), 1.80, 108.0, 0.56),
        "cutaway_fill": _create_light(col, "Light_EOD_Cutaway_Fill", "AREA", (0.95, -1.35, 1.42), C.TECH_CHEST_POS, 42.0, (1.0, 0.95, 0.86), 0.82, 92.0, 0.62),
        "pad_bounce": _create_light(col, "Light_EOD_Pad_Bounce", "AREA", (1.60, -2.40, 0.35), (0.80, 0.0, 1.15), 32.0, (1.0, 0.92, 0.78), 2.40, 120.0, 0.34),
        "range_fill": _create_light(col, "Light_EOD_Range_Fill", "AREA", (2.40, -3.40, 2.20), (2.20, 0.0, 0.85), 32.0, (0.94, 0.96, 1.0), 2.20, 110.0, 0.42),
    }
    n_props = sum(len(v) for v in props.values())
    print(f"[Env] Mode C Concrete Desert EOD Proving Pad ready: 4K HDRI + rocky terrain + {n_props} props + Beat 4 scorch", flush=True)
    return {"world": world, "concrete_pad": pad, "pedestal": pedestal, "scorch": scorch, "terrain": terrain, "props": props, "lights": lights, "pad_z": C.PAD_Z}
