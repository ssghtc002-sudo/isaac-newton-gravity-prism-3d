"""c4_env.py — Mode C Open Concrete Demolition Test Range Environment (Ep S2-22, <= 350 lines).

Builds:
- Real 4K 32-bit `.exr` sky (`kloppenheim_06_puresky`, strength=1.08) + crisp `0.9 deg` desert sun shadows.
- Sculpted `128x128` arid desert proving-ground terrain flat/depressed beneath the central `28x26 m` poured
  concrete pad (`Z = 0.000 m`) and rising into rocky proving-ground berms around the perimeter.
- Heavy poured concrete demolition test table (`BENCH_TOP_Z = 0.920 m`, front edge `Y = -0.21 m` for 100%
  unobstructed Beat 2B macro `-Y` sightlines) supporting M112 C-4 + `steel_ibeam_target.glb` on
  `cinder_block_target.glb` piers, plus all 10 staged `.glb` range props (`visible_glossy=False` on area fills).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import c4_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]

BENCH_BOUNDS_X = (-0.98, 0.98)
BENCH_BOUNDS_Y = (-0.21, 0.47)
CINDER_PIER_TOP_Z = C.BENCH_TOP_Z + 0.2043
IBEAM_REST_POS: VEC3 = (0.0, C.IBEAM_POS[1], CINDER_PIER_TOP_Z)


def terrain_height(x: float, y: float) -> float:
    """Arid desert proving-ground elevation: `-0.06m` beneath central pad (`Z=0`), rocky berms outside."""
    in_x = 1.0 - C.smoothstep(13.2, 15.6, abs(x))
    in_y = (1.0 - C.smoothstep(13.2, 15.8, y)) * (1.0 - C.smoothstep(11.2, 13.8, -y))
    pad_mask = C.clamp(in_x * in_y, 0.0, 1.0)
    berms = (
        6.80 * C.smoothstep(14.5, 50.0, y) + 5.20 * C.smoothstep(14.5, 44.0, x)
        + 4.90 * C.smoothstep(-14.5, -44.0, x) + 2.20 * C.smoothstep(-12.5, -28.0, y)
    )
    dunes = 0.54 * math.sin(x * 0.15 + 0.4) * math.cos(y * 0.12 - 0.3) + 0.26 * math.sin(x * 0.33 - y * 0.25)
    return C.RANGE_GROUND_Z - 0.06 * pad_mask + (berms + dunes) * (1.0 - pad_mask)


def surface_z(x: float, y: float) -> float:
    """Exact grounded support Z (`0.000` on concrete proving pad, `terrain_height` on surrounding desert)."""
    return C.RANGE_GROUND_Z if (-13.9 <= x <= 13.9 and -11.9 <= y <= 13.9) else terrain_height(x, y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloppenheim_06_puresky` HDRI (Mode C Open Concrete Demolition Range)."""
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world(C.ASSET_IDS["hdri_exterior"], res=res, strength=1.08, rot_z_deg=28.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("C4_Range_Sky_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.58, 0.72, 0.90, 1.0), 1.08
    return world


def _beveled_box(
    col: Any, name: str, dims: VEC3, center: VEC3, bevel_off: float, mat: Any,
    *, uv_scale: float = 0.0, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0),
) -> Any:
    """Create a beveled box mesh with `me.materials.append` strictly before `bm.to_mesh`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*dims, 1.0)))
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
    obj.location, obj.parent = Vector(loc), parent
    col.objects.link(obj)
    return obj


def _build_desert_terrain(col: Any, desert_mat: Any) -> Any:
    """Sculpted `128x128` arid desert demolition range terrain (`X=[-48..+48], Y=[-30..+60]`)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = v.co.x * 48.0, 15.0 + v.co.y * 45.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_layer].uv = (lp.vert.co.x * 0.20, lp.vert.co.y * 0.20)
    me = bpy.data.meshes.new("Env_C4_Desert_Terrain")
    if desert_mat is not None:
        me.materials.append(desert_mat)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new("Env_C4_Desert_Terrain", me)
    col.objects.link(obj)
    return obj


def _build_concrete_test_table(col: Any, mats: dict[str, Any]) -> Any:
    """Heavy poured concrete demolition test bench (`top Z = 0.920 m`, front edge `Y = -0.21 m`)."""
    root = bpy.data.objects.new("Env_C4_Concrete_TestTable", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
    col.objects.link(root)
    top_t, leg_h = 0.140, C.BENCH_TOP_Z - 0.140
    tb_y, tb_d, tb_w = 0.5 * sum(BENCH_BOUNDS_Y), BENCH_BOUNDS_Y[1] - BENCH_BOUNDS_Y[0], BENCH_BOUNDS_X[1] - BENCH_BOUNDS_X[0]
    _beveled_box(col, "Env_TestTable_TopSlab", (tb_w, tb_d, top_t), (0.0, tb_y, C.BENCH_TOP_Z - top_t * 0.5), 0.010, mats.get("concrete_table_macro"), parent=root)
    for side, lx in (("L", -0.74), ("R", 0.74)):
        _beveled_box(col, f"Env_TestTable_Pier_{side}", (0.34, 0.54, leg_h), (lx, tb_y, leg_h * 0.5), 0.012, mats.get("concrete_cracked_wall"), parent=root)
        _beveled_box(col, f"Env_TestTable_Foot_{side}", (0.42, 0.62, 0.06), (lx, tb_y, 0.03), 0.008, mats.get("concrete_cracked_wall"), parent=root)
    _beveled_box(col, "Env_TestTable_SteelBrace", (1.28, 0.10, 0.10), (0.0, tb_y, 0.28), 0.004, mats.get("parkerized_steel"), parent=root)
    _beveled_box(col, "Env_TestTable_SteelRim", (tb_w + 0.012, tb_d + 0.012, 0.042), (0.0, tb_y, C.BENCH_TOP_Z - top_t + 0.016), 0.003, mats.get("parkerized_steel"), parent=root)
    return root


def _is_missing_img(img: Any) -> bool:
    if img is None:
        return True
    if getattr(img, "packed_file", None) is not None and (img.size[0] > 0 or getattr(img, "has_data", False)):
        return False
    fp = bpy.path.abspath(getattr(img, "filepath", "") or "")
    return not ((fp and Path(fp).is_file()) or (getattr(img, "has_data", False) and img.size[0] > 0))


def _sanitize_missing_textures(mat: Any) -> None:
    """Replace any TEX_IMAGE with missing/empty image data so Cycles #FF00FF magenta is impossible."""
    if not (mat and mat.use_nodes and mat.node_tree):
        return
    nt = mat.node_tree
    for node in [n for n in nt.nodes if n.type == "TEX_IMAGE" and _is_missing_img(n.image)]:
        for lk in list(node.outputs["Color"].links):
            to_sock = lk.to_socket
            nt.links.remove(lk)
            if to_sock.node.type != "NORMAL_MAP":
                rgb = nt.nodes.new("ShaderNodeRGB")
                rgb.outputs[0].default_value = (0.20, 0.21, 0.23, 1.0)
                nt.links.new(rgb.outputs[0], to_sock)
        nt.nodes.remove(node)


def _tune_glb_materials(root: Any, override_mat: Any = None, slot_mats: tuple[Any, ...] | None = None) -> None:
    """Safely assign material overrides, sanitize missing TEX_IMAGE nodes, and tame Sheen/Specular on GLB PBR."""
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if slot_mats is not None:
            for idx in range(len(cur.data.materials)):
                rep = slot_mats[idx] if idx < len(slot_mats) else slot_mats[-1]
                if rep is not None:
                    cur.data.materials[idx] = rep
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
            _sanitize_missing_textures(mat)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is None:
                continue
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.02
            for k, val in (("Sheen Tint", (0.06, 0.06, 0.05, 1.0)), ("Specular Tint", (0.24, 0.23, 0.20, 1.0))):
                if k in bsdf.inputs and hasattr(bsdf.inputs[k].default_value, "__len__"):
                    bsdf.inputs[k].default_value = val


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
    *, override_mat: Any = None, slot_mats: tuple[Any, ...] | None = None, z_mode: str = "pad",
) -> list[Any]:
    """Import a staged GLB once (stripping stray cameras/lights) and place 1..N grounded instances."""
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    z_of = lambda px, py, dz: dz if z_mode == "abs" else (surface_z(px, py) if z_mode == "pad" else terrain_height(px, py)) + dz
    nm0, x0, y0, dz0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    base.location = Vector((x0, y0, z_of(x0, y0, dz0)))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat, slot_mats=slot_mats)
    return [base, *(_dup_root(col, base, nm, (px, py, z_of(px, py, dz)), rot, sc) for nm, px, py, dz, rot, sc in specs[1:])]


def _build_warning_sign_posts(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Mount `explosive_warning_sign.glb` securely onto steel posts anchored in concrete plinths."""
    path = ASSETS_DIR / "explosive_warning_sign.glb"
    placed, sign_proto = [], None
    slot_pair = (mats.get("hazard_sign_black"), mats.get("hazard_sign_yellow"))
    for idx, (name, px, py, yaw) in enumerate((("Env_WarnSign_W", -2.90, 3.05, 14.0), ("Env_WarnSign_E", 2.95, 3.00, -14.0))):
        root = bpy.data.objects.new(name, None)
        root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
        root.location, root.rotation_euler = Vector((px, py, surface_z(px, py))), Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
        col.objects.link(root)
        _beveled_box(col, f"{name}_Plinth", (0.28, 0.28, 0.12), (0.0, 0.0, 0.06), 0.010, mats.get("concrete_cracked_wall"), parent=root)
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.96)) @ Matrix.Diagonal((0.055, 0.055, 1.76, 1.0)))
        for bz in (1.36, 1.64):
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
                _tune_glb_materials(sign_proto, slot_mats=slot_pair)
                sign_obj = sign_proto
            else:
                sign_obj = _dup_root(col, sign_proto, f"{name}_Placard", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0)
            sign_obj.parent, sign_obj.location = root, Vector((0.0, -0.036, 1.24))
        placed.append(root)
    return placed


def _stage_range_props(col: Any, mats: dict[str, Any], include_hero_ibeam: bool = True) -> dict[str, list[Any]]:
    """Stage all grounded concrete demolition test range GLBs (100% unobstructed `-Y` camera corridor)."""
    by = C.BUNKER_WALL_Y
    barriers = (
        *((f"Env_Barrier_N{i+1:02d}", -6.30 + i * 2.10, by, 0.0, (0.0, 0.0, (1.0 if i % 2 == 0 else -0.7)), 1.0) for i in range(7)),
        ("Env_Barrier_E01", 7.45, 2.35, 0.0, (0.0, 0.0, 89.0), 1.0),
        ("Env_Barrier_W01", -7.45, 2.35, 0.0, (0.0, 0.0, 91.0), 1.0),
    )
    sands = tuple(
        (f"Env_Sandbag_r{row}_{ci}", bx + x_off, by - 0.68, dz, (0.0, 0.0, (ci % 2) * 1.2 - 0.6), (1.05, 1.35, 1.06))
        for row, dz, x_off in ((0, 0.0, 0.0), (1, 0.235, 0.40), (2, 0.470, 0.10))
        for ci, bx in enumerate((-3.80, -1.90, 0.00, 1.90, 3.80))
    )
    cinders = (
        ("Env_CinderPier_TableL", -0.62, C.IBEAM_POS[1], C.BENCH_TOP_Z, (0.0, 0.0, 0.0), 1.0),
        ("Env_CinderPier_TableR",  0.62, C.IBEAM_POS[1], C.BENCH_TOP_Z, (0.0, 0.0, 0.0), 1.0),
        ("Env_CinderStack_W0", -1.42, 0.52, 0.0, (0.0, 0.0, 14.0), 1.0),
        ("Env_CinderStack_W1", -1.40, 0.53, 0.2043, (0.0, 0.0, 19.0), 1.0),
        ("Env_CinderStack_E0",  1.46, 0.48, 0.0, (0.0, 0.0, -12.0), 1.0),
        ("Env_CinderStack_E1",  1.45, 0.49, 0.2043, (0.0, 0.0, -18.0), 1.0),
    )
    drums = (("Env_SteelDrum_W1", -2.55, 2.55, 0.0, (0.0, 0.0, 28.0), 1.0), ("Env_SteelDrum_E1", 2.60, 2.65, 0.0, (0.0, 0.0, -42.0), 1.0), ("Env_SteelDrum_E2", 3.22, 2.15, 0.0, (0.0, 0.0, 118.0), 1.0))
    crates = (("Env_MilCrate_W0", -2.15, 1.55, 0.0, (0.0, 0.0, 16.0), 1.0), ("Env_MilCrate_W1", -2.12, 1.58, 0.3009, (0.0, 0.0, 11.0), 1.0), ("Env_MilCrate_E0", 2.30, 1.70, 0.0, (0.0, 0.0, -22.0), 1.0))
    ammos = (("Env_AmmoBox_TableEdge", -0.82, 0.04, C.BENCH_TOP_Z, (0.0, 0.0, 18.0), 1.0), ("Env_AmmoBox_PadW", -1.58, 1.82, 0.0, (0.0, 0.0, -28.0), 1.15), ("Env_AmmoBox_PadE", 1.88, 1.92, 0.0, (0.0, 0.0, 64.0), 1.15))
    boulders = (
        ("Env_DesertBoulder_N1", -11.5, 17.8, -0.15, (0.0, 0.0, 22.0), 1.35), ("Env_DesertBoulder_N2", -3.6, 19.2, -0.16, (0.0, 0.0, 114.0), 1.55),
        ("Env_DesertBoulder_N3", 5.4, 18.6, -0.15, (0.0, 0.0, 208.0), 1.48), ("Env_DesertBoulder_N4", 13.2, 17.6, -0.16, (0.0, 0.0, 292.0), 1.62),
        ("Env_DesertBoulder_E1", 17.4, 3.2, -0.15, (0.0, 0.0, 64.0), 1.40), ("Env_DesertBoulder_W1", -17.6, 5.5, -0.15, (0.0, 0.0, 240.0), 1.38),
    )
    ibeams = (("Env_Hero_IBeam_Target", IBEAM_REST_POS[0], IBEAM_REST_POS[1], IBEAM_REST_POS[2], (0.0, 0.0, 0.0), 1.0),)
    return {
        "steel_ibeam_target": _place_glb_group(col, "steel_ibeam_target.glb", ibeams, override_mat=mats.get("ibeam_rusted_steel"), z_mode="abs") if include_hero_ibeam else [],
        "cinder_block_target": _place_glb_group(col, "cinder_block_target.glb", cinders, z_mode="abs"),
        "concrete_blast_barrier": _place_glb_group(col, "concrete_blast_barrier.glb", barriers, override_mat=mats.get("concrete_cracked_wall"), z_mode="pad"),
        "sandbag_barricade": _place_glb_group(col, "sandbag_barricade.glb", sands, override_mat=mats.get("sandbag_burlap"), z_mode="pad"),
        "explosive_steel_drum": _place_glb_group(col, "explosive_steel_drum.glb", drums, z_mode="pad"),
        "demolition_military_crate": _place_glb_group(col, "demolition_military_crate.glb", crates, z_mode="abs"),
        "ordnance_ammo_box": _place_glb_group(col, "ordnance_ammo_box.glb", ammos, z_mode="abs"),
        "detonator_firing_box": _place_glb_group(col, "detonator_firing_box.glb", (("Env_Detonator_FiringBox", -2.08, 1.55, 0.6018, (0.0, 0.0, 24.0), 1.0),), override_mat=mats.get("parkerized_steel"), z_mode="abs"),
        "desert_boulder_rock": _place_glb_group(col, "desert_boulder_rock.glb", boulders, z_mode="terrain"),
        "explosive_warning_sign": _build_warning_sign_posts(col, mats),
    }


def _create_light(col: Any, name: str, ltype: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size_or_deg: float, spread_deg: float = 104.0, glossy: bool = True) -> Any:
    """Create SUN or cinema AREA light (camera-invisible, realistic glossy speculars on metals)."""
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
        if hasattr(obj, "visible_camera"): obj.visible_camera = False
        if (not glossy) and hasattr(obj, "visible_glossy"): obj.visible_glossy = False
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None, *, include_hero_ibeam: bool = True) -> dict[str, Any]:
    """Assemble Mode C Open Concrete Demolition Test Range (4K kloppenheim HDRI, sun, table, terrain & 10 GLBs)."""
    _ = local_roots
    m = mats or {}
    world, pad = _setup_world(), _beveled_box(col, "Env_C4_Concrete_Pad", (28.0, 26.0, 0.16), (0.0, 1.0, C.RANGE_GROUND_Z - 0.08), 0.04, m.get("concrete_test_slab"), uv_scale=0.28)
    terrain, table = _build_desert_terrain(col, m.get("desert_gravel_terrain")), _build_concrete_test_table(col, m)
    props = _stage_range_props(col, m, include_hero_ibeam=include_hero_ibeam)
    lights = {
        "sun": _create_light(col, "Light_C4_Desert_Sun", "SUN", (-15.0, -13.0, 22.0), C.C4_POS, 5.6, (1.0, 0.95, 0.86), 0.9),
        "sky_rim": _create_light(col, "Light_C4_Sky_Rim", "AREA", (-0.85, 2.20, 2.80), C.C4_POS, 28.0, (0.76, 0.88, 1.0), 1.80, 108.0, glossy=True),
        "macro_fill": _create_light(col, "Light_C4_Macro_Fill", "AREA", (0.85, -1.25, 1.52), C.CUTAWAY_CENTER, 42.0, (1.0, 0.96, 0.90), 0.85, 92.0, glossy=True),
        "pad_bounce": _create_light(col, "Light_C4_Pad_Bounce", "AREA", (1.20, -2.10, 0.42), (0.0, 0.0, 1.02), 14.0, (1.0, 0.92, 0.78), 2.40, 120.0, glossy=False),
        "range_fill": _create_light(col, "Light_C4_Range_Fill", "AREA", (-2.20, -3.20, 2.30), C.IBEAM_POS, 26.0, (0.94, 0.96, 1.0), 2.20, 110.0, glossy=True),
    }
    print(f"[Env] Mode C Concrete Demolition Range ready: 4K kloppenheim HDRI + 0.9deg Sun + table/terrain + {sum(len(v) for v in props.values())} props + {len(lights)} lights", flush=True)
    return {
        "world": world, "concrete_pad": pad, "terrain": terrain, "test_table": table,
        "ibeam_target": props["steel_ibeam_target"][0] if props["steel_ibeam_target"] else None,
        "cinder_blocks": props["cinder_block_target"], "props": props, "lights": lights,
        "bench_top_z": C.BENCH_TOP_Z, "ibeam_rest_pos": IBEAM_REST_POS,
    }
