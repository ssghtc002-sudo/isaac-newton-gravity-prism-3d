"""eod_env.py — Mode C Sunlit Concrete Desert EOD Proving Pad Environment (Ep #18, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_contract as C
import eod_env_props as EP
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
    return C.PAD_Z if (-17.9 <= x <= 17.9 and -15.9 <= y <= 19.9) else terrain_height(x, y)


def _setup_world() -> Any:
    world = None
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.12, rot_z_deg=26.0)
            break
        except Exception:  # noqa: BLE001
            continue
    if world is None:
        world = bpy.context.scene.world or bpy.data.worlds.new("EOD_Desert_Fallback")
        bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        if bg.inputs["Color"].is_linked:
            src_sock = bg.inputs["Color"].links[0].from_socket
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs[7].default_value = (0.28, 0.42, 0.64, 1.0)
            nt.links.new(src_sock, mx.inputs[6])
            nt.links.new(mx.outputs[2], bg.inputs["Color"])
            for f, v in ((1, 0.0), (1338, 0.0), (1348, 0.78), (1672, 0.78), (1676, 0.0), (C.TOTAL_FRAMES, 0.0)):
                mx.inputs[0].default_value = v; mx.inputs[0].keyframe_insert("default_value", frame=f)
        for f, s in ((1, 1.12), (1338, 1.12), (1348, 0.065), (1672, 0.065), (1676, 1.12), (C.TOTAL_FRAMES, 1.12)):
            bg.inputs["Strength"].default_value = s; bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
    return world


def _beveled_box(col: Any, name: str, dims: VEC3, center: VEC3, bevel_off: float, mat: Any, *, taper_top: float = 1.0, uv_scale: float = 0.0, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = dims; cx, cy, cz = center
    for v in bm.verts:
        tp = taper_top if v.co.z > 0.0 else 1.0
        v.co = Vector((cx + v.co.x * sx * tp, cy + v.co.y * sy * tp, cz + v.co.z * sz))
    if bevel_off > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_off, segments=2, affect="EDGES", clamp_overlap=True)
    if uv_scale > 0.0:
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops: lp[uv_layer].uv = (lp.vert.co.x * uv_scale, lp.vert.co.y * uv_scale)
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location = Vector(loc)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_desert_terrain(col: Any, desert_mat: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 2.0 + v.co.x * 54.0, 15.0 + v.co.y * 51.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for lp in f.loops: lp[uv_layer].uv = (lp.vert.co.x * 0.42, lp.vert.co.y * 0.42)
    me = bpy.data.meshes.new("Env_Desert_ProvingTerrain")
    if desert_mat is not None: me.materials.append(desert_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_ProvingTerrain", me)
    col.objects.link(obj)
    return obj


def _build_pedestal_scorch(col: Any, mats: dict[str, Any]) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.225, radius2=0.195, depth=0.012, matrix=Matrix.Translation((0.0, 0.0, 0.006)))
    for idx, (dx, dy, ang, sx, sy, sz) in enumerate(((-0.08, 0.06, 22.0, 0.075, 0.022, 0.010), (0.09, -0.05, -38.0, 0.068, 0.018, 0.009), (-0.02, -0.09, 64.0, 0.055, 0.026, 0.008), (0.05, 0.08, -14.0, 0.048, 0.020, 0.008))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((dx, dy, 0.014 + (idx % 2) * 0.003)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new("Env_Pedestal_BlastScorch_Mesh")
    if mats.get("scorch_char") is not None: me.materials.append(mats["scorch_char"])
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Env_Pedestal_BlastScorch", me)
    obj.location = Vector((C.BOMB_POS[0], C.BOMB_POS[1], C.PEDESTAL_TOP_Z + 0.001))
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj


def _tune_glb_materials(root: Any, override_mat: Any = None) -> None:
    stack = [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None: continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)): cur.data.materials[idx] = override_mat
            else: cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is None: continue
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"].default_value, "__len__"): bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.06, 0.05, 1.0)
            if "Specular Tint" in bsdf.inputs and hasattr(bsdf.inputs["Specular Tint"].default_value, "__len__"): bsdf.inputs["Specular Tint"].default_value = (0.24, 0.23, 0.20, 1.0)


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


def _place_glb_group(col: Any, filename: str, specs: tuple[tuple[str, float, float, float, VEC3, float | VEC3], ...], override_mat: Any = None, use_pad_z: bool = True) -> list[Any]:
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
    path = ASSETS_DIR / "explosive_warning_sign.glb"
    placed, sign_proto = [], None
    for idx, (name, px, py, yaw) in enumerate((("Env_WarnSign_East", 6.50, 4.60, -14.0), ("Env_WarnSign_West", -4.85, 3.95, 12.0))):
        root = bpy.data.objects.new(name, None)
        root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
        root.location, root.rotation_euler = Vector((px, py, _surface_z(px, py))), Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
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
        bm_s.to_mesh(me_s); bm_s.free()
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
        if idx == 1:
            for ch in root.children_recursive:
                if ch.type == "MESH": SA.keyframe_visibility(ch, [(1, 1680)], total_frames=C.TOTAL_FRAMES)
        placed.append(root)
    return placed


def _stage_proving_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage grounded proving-pad props: concrete barriers, plump pillowed burlap sandbags & deeply embedded boulders."""
    barrier_specs = tuple(
        (f"Env_Barrier_N{i+1:02d}", -6.30 + i * 2.15, 5.45, 0.0, (0.0, 0.0, (1.2, -0.8, 0.6, -1.1, 0.9, -0.6, 1.4)[i]), 1.0)
        for i in range(7)
    ) + (
        ("Env_Barrier_E01", 7.90, 2.95, 0.0, (0.0, 0.0, 88.0), 1.0),
        ("Env_Barrier_E02", 7.95, 0.80, 0.0, (0.0, 0.0, 91.5), 1.0),
        ("Env_Barrier_E03", 7.90, -1.35, 0.0, (0.0, 0.0, 89.0), 1.0),
        ("Env_Barrier_Beat4_Standoff", 0.72, 3.65, 0.0, (0.0, 0.0, -22.0), (0.95, 0.95, 0.72)),
    )
    b_rows = (
        ("N01", -16.5, 22.8, 22.0, 1.55), ("N02", -12.0, 21.6, 78.0, 1.15), ("N03", -7.2, 24.4, 114.0, 1.85), ("N04", -4.2, 22.2, 165.0, 1.32),
        ("N05",   0.8, 25.8, 208.0, 1.95), ("N06",  3.4, 23.0, 254.0, 1.28), ("N07",  7.8, 23.6, 292.0, 1.72), ("N08", 11.6, 21.8,  36.0, 1.22),
        ("N09",  16.2, 24.0, 144.0, 1.82), ("R01", -10.5, 31.5, 52.0, 2.40), ("R02", -1.8, 33.2, 188.0, 2.65), ("R03",  9.4, 30.8, 310.0, 2.35),
        ("E01",  20.4,  4.2,  64.0, 1.52), ("E02",  21.8, -4.4, 152.0, 1.68), ("W01", -20.6, 8.8, 240.0, 1.48), ("W02", -21.8, 15.2, 96.0, 1.78),
    )
    boulder_specs = []
    for k, x, y, yaw, sc in b_rows:
        loc_b, rot_b = EP.compute_grounded_boulder_pose(x, y, sc, yaw, terrain_height)
        boulder_specs.append((f"Env_DesertBoulder_{k}", loc_b[0], loc_b[1], loc_b[2] - terrain_height(x, y), rot_b, sc))
    ammo_specs = (
        ("Env_AmmoBox_Pad01", -3.72, 3.65, 0.0, (0.0, 0.0,  18.0), 1.25), ("Env_AmmoBox_Pad02", -3.40, 3.78, 0.0, (0.0, 0.0, -24.0), 1.25),
        ("Env_AmmoBox_Pad03",  5.85, 3.62, 0.0, (0.0, 0.0,  76.0), 1.25), ("Env_AmmoBox_Beat4", -0.88, 3.78, 0.0, (0.0, 0.0,  28.0), 1.15),
    )
    return {
        "concrete_blast_barrier": _place_glb_group(col, "concrete_blast_barrier.glb", barrier_specs, override_mat=mats.get("concrete_barrier"), use_pad_z=True),
        "sandbag_barricade": EP.build_sandbag_walls(col, mats.get("sandbag_burlap")),
        "desert_boulder_rock": _place_glb_group(col, "desert_boulder_rock.glb", tuple(boulder_specs), override_mat=None, use_pad_z=False),
        "ordnance_ammo_box": _place_glb_group(col, "ordnance_ammo_box.glb", ammo_specs, override_mat=None, use_pad_z=True),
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
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
        if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if ltype != "SUN":
        for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
            if hasattr(obj, attr): setattr(obj, attr, False)
    col.objects.link(obj)
    return obj


def _build_ordnance_crate_pedestal(col: Any, mats: dict[str, Any], ped_loc: VEC3, ped_h: float) -> Any:
    """Weathered pine timber military ordnance crate with individual plank slats & dark steel corner brackets."""
    bm_w = bmesh.new()
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.0, 0.0, ped_h * 0.5)) @ Matrix.Diagonal((0.52, 0.52, ped_h, 1.0)))
    for pi in range(5):
        pz = 0.07 + pi * ((ped_h - 0.14) / 4.0)
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.0, 0.0, pz)) @ Matrix.Diagonal((0.556, 0.556, 0.115, 1.0)))
    for sx in (-0.262, 0.262):
        for sy in (-0.262, 0.262):
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((sx, sy, ped_h * 0.5)) @ Matrix.Diagonal((0.064, 0.064, ped_h, 1.0)))
    for bz in (0.044, ped_h - 0.044):
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.0, 0.0, bz)) @ Matrix.Diagonal((0.588, 0.588, 0.066, 1.0)))
    bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    n_wood = len(bm_w.faces)
    for sx in (-0.285, 0.285):
        for sy in (-0.285, 0.285):
            for bz in (0.046, ped_h - 0.046):
                bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((sx, sy, bz)) @ Matrix.Diagonal((0.052, 0.052, 0.078, 1.0)))
    for fi, f in enumerate(bm_w.faces):
        f.material_index = 1 if fi >= n_wood else 0
    me_w = bpy.data.meshes.new("Env_Concrete_BlastPedestal")
    for m_k in ("wood_crate", "parkerized_steel"):
        if mats.get(m_k) is not None: me_w.materials.append(mats[m_k])
    bm_w.to_mesh(me_w); bm_w.free()
    crate = bpy.data.objects.new("Env_Concrete_BlastPedestal", me_w)
    crate.location = Vector(ped_loc)
    col.objects.link(crate)
    _beveled_box(col, "Env_BlastPedestal_SteelCap", (0.50, 0.50, 0.018), (0.0, 0.0, ped_h + 0.009), 0.004, mats.get("parkerized_steel"), loc=ped_loc)
    return crate


def _key_xray_dim(light_obj: Any, base_e: float, xray_e: float) -> None:
    for f, e in ((1, base_e), (1338, base_e), (1348, xray_e), (1672, xray_e), (1676, base_e), (C.TOTAL_FRAMES, base_e)):
        light_obj.data.energy = e; light_obj.data.keyframe_insert("energy", frame=f)


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Concrete Desert EOD Pad: 4K HDRI (Beat 3B dimmed), 0.9deg sun, timber crate & plump sandbags."""
    _ = local_roots
    m = mats or {}
    world = _setup_world()
    pad = _beveled_box(col, "Env_Concrete_ProvingPad", (36.0, 36.0, 0.16), (0.0, 2.0, C.PAD_Z - 0.08), 0.04, m.get("concrete_pad"), uv_scale=0.28)
    ped_h, ped_loc = C.PEDESTAL_TOP_Z - 0.018, (C.BOMB_POS[0], C.BOMB_POS[1], C.PAD_Z)
    pedestal, scorch, terrain, props = _build_ordnance_crate_pedestal(col, m, ped_loc, ped_h), _build_pedestal_scorch(col, m), _build_desert_terrain(col, m.get("desert_terrain")), _stage_proving_props(col, m)
    xray_bg = EP.build_xray_backdrop_vignette(col, m)
    rear_fill = _create_light(col, "Light_EOD_Rear_Fill", "AREA", (-2.65, -1.65, 1.72), (0.0, 0.0, 1.02), 115.0, (0.95, 0.91, 0.85), 2.60, 118.0, 0.25)
    for f, e in ((1, 35.0), (104, 35.0), (105, 118.0), (510, 118.0), (511, 38.0), (1338, 38.0), (1348, 2.0), (1672, 2.0), (1676, 38.0), (C.TOTAL_FRAMES, 38.0)):
        rear_fill.data.energy = e; rear_fill.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(rear_fill.data, interp="CONSTANT", frames=(104, 510))
    # Targeted shadow-lift bounce/rim lights strictly 0.0W at locked 0372 & 1140!
    front_bounce = _create_light(col, "Light_EOD_FrontGround_Bounce", "AREA", (1.25, -1.65, 0.28), (0.05, 0.0, 0.92), 0.0, (1.0, 0.94, 0.84), 2.10, 118.0, 0.22)
    for f, e in ((1, 72.0), (104, 72.0), (105, 0.0), (1680, 0.0), (1681, 98.0), (C.TOTAL_FRAMES, 98.0)):
        front_bounce.data.energy = e; front_bounce.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(front_bounce.data, interp="CONSTANT", frames=(104, 1680))
    b1b_rim = _create_light(col, "Light_EOD_Beat1B_RearRim", "AREA", (-1.95, -2.30, 1.88), (0.0, 0.0, 1.12), 0.0, (0.92, 0.96, 1.0), 1.60, 96.0, 0.34)
    b1b_low = _create_light(col, "Light_EOD_Beat1B_LowBounce", "AREA", (-1.45, -1.60, 0.26), (0.05, 0.0, 0.66), 0.0, (1.0, 0.93, 0.82), 1.80, 114.0, 0.24)
    for lo_obj, peak_e in ((b1b_rim, 210.0), (b1b_low, 130.0)):
        for f, e in ((1, 0.0), (104, 0.0), (105, peak_e), (278, peak_e), (290, 0.0), (C.TOTAL_FRAMES, 0.0)):
            lo_obj.data.energy = e; lo_obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(lo_obj.data, interp="CONSTANT", frames=(104,))
    lights: dict[str, Any] = {
        "sun": _create_light(col, "Light_EOD_Desert_Sun", "SUN", (18.0, -14.0, 22.0), (1.0, 0.0, 1.0), 5.6, (1.0, 0.94, 0.84), 0.9),
        "sky_rim": _create_light(col, "Light_EOD_Desert_SkyRim", "AREA", (-0.85, 2.35, 2.75), C.TECH_CHEST_POS, 42.0, (0.74, 0.88, 1.0), 1.80, 108.0, 0.45),
        "cutaway_fill": _create_light(col, "Light_EOD_Cutaway_Fill", "AREA", (0.95, -1.35, 1.42), C.TECH_CHEST_POS, 48.0, (1.0, 0.95, 0.86), 0.82, 92.0, 0.48),
        "pad_bounce": _create_light(col, "Light_EOD_Pad_Bounce", "AREA", (1.60, -2.40, 0.35), (0.80, 0.0, 1.15), 34.0, (1.0, 0.92, 0.78), 2.40, 120.0, 0.30),
        "range_fill": _create_light(col, "Light_EOD_Range_Fill", "AREA", (3.20, -2.20, 1.85), (4.10, 0.0, 0.96), 72.0, (1.0, 0.96, 0.90), 1.60, 96.0, 0.40),
        "rear_fill": rear_fill, "front_bounce": front_bounce, "b1b_rim": b1b_rim, "b1b_low": b1b_low,
    }
    for k, be, xe in (("sun", 5.6, 0.14), ("sky_rim", 42.0, 6.0), ("cutaway_fill", 48.0, 3.0), ("pad_bounce", 34.0, 1.5), ("range_fill", 72.0, 2.0)):
        _key_xray_dim(lights[k], be, xe)
    print(f"[Env] Mode C Concrete Desert EOD Pad ready: woven burlap sandbags, grounded boulders + Beat 1B/4 shadow lifts", flush=True)
    return {"world": world, "concrete_pad": pad, "pedestal": pedestal, "scorch": scorch, "terrain": terrain, "props": props, "lights": lights, "xray_bg": xray_bg, "pad_z": C.PAD_Z}
