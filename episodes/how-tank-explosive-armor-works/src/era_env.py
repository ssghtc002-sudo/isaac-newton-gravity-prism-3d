"""era_env.py — Mode C Sunlit Arid Proving Ground Environment & Clean M1A2 Staging for S2-24 V2.4 (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import era_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GROUND_Z = C.RANGE_GROUND_Z  # 0.000 m

HERO_MBT_POSE: tuple[float, float, float] = (4.15, 5.55, -52.0)
FLANK_T72_POSE: tuple[float, float, float] = (12.40, 17.50, 128.0)
HERO_T72_POSE = HERO_MBT_POSE


def terrain_height(x: float, y: float) -> float:
    """Deterministic proving-ground elevation: flat tank/firing lane (`Z=0.0`), track ruts & rugged distant berms."""
    lane_x = C.smoothstep(7.5, 16.0, abs(x))
    lane_y = C.smoothstep(8.5, 15.0, y) if y > 0.0 else C.smoothstep(7.5, 16.0, abs(y))
    outside = max(lane_x, lane_y)
    berm_y = 5.40 * C.smoothstep(C.PROVE_BERM_Y - 1.5, 48.0, y)
    ridge = (0.78 * math.sin(x * 0.17 + 0.5) + 0.44 * math.cos(x * 0.39 - y * 0.14) + 0.24 * math.sin(x * 0.82 + y * 0.48)) * C.smoothstep(C.PROVE_BERM_Y - 3.0, 26.0, y)
    flank_x = 2.60 * C.smoothstep(22.0, 44.0, abs(x))
    rut_mask = C.smoothstep(5.2, 9.0, abs(x)) * (1.0 - C.smoothstep(10.0, 16.0, abs(y - 4.2)))
    ruts = (-0.055 * math.exp(-((y - 3.6) / 0.45) ** 2) - 0.055 * math.exp(-((y - 5.4) / 0.45) ** 2)) * rut_mask
    undul = (0.045 * math.sin(x * 0.36 + y * 0.31) + 0.025 * math.cos(x * 0.95 - y * 0.84)) * outside
    return GROUND_Z + berm_y + ridge + flank_x + ruts + undul


def _setup_world() -> Any:
    """Apply 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI rotated for crisp front-3/4 sunlit desert sky."""
    primary = C.ASSET_IDS.get("hdri_exterior", "kloofendal_48d_partly_cloudy_puresky")
    for hdri_id in (primary, "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            try:
                return cc0.apply_hdri_world(hdri_id, res=res, strength=1.20, rot_z_deg=210.0)
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("ERA_ProvingGround_Fallback")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.52, 0.66, 0.88, 1.0), 1.20
    return world


def _ensure_mat(mats: dict[str, Any], key: str, ph_id: str, tint: tuple[float, float, float, float], env_root: Any) -> Any:
    if mats and mats.get(key) is not None:
        return mats[key]
    try:
        return cc0.build_pbr_material(f"Mat_ERA_Env_{key}", cc0.fetch_polyhaven_pbr(ph_id, res="2k"), scale=1.0, box_projection=False, normal_strength=0.82, tint_rgba=tint, coord_object=env_root)
    except Exception:  # noqa: BLE001
        m = bpy.data.materials.new(f"Mat_ERA_EnvFallback_{key}"); m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = tint, 0.90
        return m


def _build_terrain_mesh(col: Any, ground_mat: Any) -> Any:
    """Sculpted `128x128` arid desert proving ground (`X=[-42..+48], Y=[-24..+62]`, planar UVs)."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 3.0 + v.co.x * 45.0, 19.0 + v.co.y * 43.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for lp in f.loops: lp[uv_layer].uv = (lp.vert.co.x * 0.18, lp.vert.co.y * 0.18)
    me = bpy.data.meshes.new("Env_ProvingGround_Terrain"); me.materials.append(ground_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_ProvingGround_Terrain", me); col.objects.link(obj)
    return obj


def _build_range_apron(col: Any, pad_mat: Any) -> Any:
    """Flush concrete proving-range testing apron (`32x32`) with organic noise-perturbed skirt sinking beneath desert sand."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=32, y_segments=32, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        nx, ny = v.co.x, v.co.y
        px, py = 0.5 + nx * 5.2, 0.6 + ny * 5.2
        wob = 0.08 * math.sin(px * 1.4 + py * 0.9) + 0.05 * math.cos(px * 2.7 - py * 2.1)
        edge = C.smoothstep(0.68, 0.98, max(abs(nx), abs(ny)) + wob)
        v.co = Vector((px, py, terrain_height(px, py) + 0.003 - 0.058 * edge))
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for lp in f.loops: lp[uv_layer].uv = (lp.vert.co.x * 0.32, lp.vert.co.y * 0.32)
    me = bpy.data.meshes.new("Env_Range_ConcretePad"); me.materials.append(pad_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_Range_ConcretePad", me); col.objects.link(obj)
    return obj


def _iter_hierarchy(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop(); out.append(cur); stack.extend(cur.children)
    return out


def _sanitize_imported(root: Any, *, strip_ground: bool = False) -> None:
    """Strip any stray cameras/lights and (optionally) baked ground-plane meshes from imported `.glb` assets."""
    bpy.context.view_layer.update()
    to_remove: list[Any] = []
    for obj in _iter_hierarchy(root):
        if obj is root: continue
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"): to_remove.append(obj); continue
        if strip_ground and obj.type == "MESH" and obj.data is not None:
            pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            dx, dy, dz = max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts), max(p.z for p in pts) - min(p.z for p in pts)
            if any(k in obj.name.lower() for k in ("ground", "floor", "plane", "backdrop")) or (dz < 0.08 and max(dx, dy) > 4.2):
                to_remove.append(obj)
    for obj in to_remove: bpy.data.objects.remove(obj, do_unlink=True)


def _set_mesh_mats(me: Any, mat_list: list[Any]) -> None:
    """Assign material slots in place without calling `materials.clear()` (Blender 5.3 safe)."""
    for idx, m in enumerate(mat_list):
        if idx < len(me.materials):
            me.materials[idx] = m
        else:
            me.materials.append(m)


def _recalc_mesh_normals_outside(obj: Any, me: Any) -> None:
    """Recalculate normals outside + EdgeSplit(30deg) & WeightedNormal to eliminate side-skirt shading pinches."""
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if hasattr(me, "update"): me.update()
    if not any(m.type == "EDGE_SPLIT" for m in obj.modifiers):
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(30.0)
    if not any(m.type == "WEIGHTED_NORMAL" for m in obj.modifiers):
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 100, False


def _paint_m1a2_multimaterial(root: Any, mats: dict[str, Any]) -> None:
    """Assign weathered CARC desert tan, dark honed steel barrel bore, gunmetal & rubber (ZERO blue mirror mantlet!)."""
    m_tan, m_rub, m_gun = mats.get("tank_desert_camo"), mats.get("tank_rubber_track"), mats.get("tank_gunmetal")
    m_bore = mats.get("tank_barrel_bore") or m_gun
    if not (m_tan and m_rub and m_gun and m_bore):
        return
    bpy.context.view_layer.update()
    inv_r = root.matrix_world.inverted()
    for obj in _iter_hierarchy(root):
        if obj.type != "MESH" or obj.data is None: continue
        nm, me = obj.name.lower(), obj.data
        if any(k in nm for k in ("caterpillar", "track", "support")):
            _set_mesh_mats(me, [m_rub]); continue
        if "wheel" in nm:
            if nm.endswith(("001", "011")): _set_mesh_mats(me, [m_gun])
            else:
                _set_mesh_mats(me, [m_rub, m_tan])
                for p in me.polygons: p.material_index = 1 if abs(p.normal.x) >= 0.65 else 0
            continue
        _recalc_mesh_normals_outside(obj, me)
        to_root = inv_r @ obj.matrix_world
        if "tower" in nm or "turret" in nm:
            # Slots: 0=CARC tan armor/mantlet/roof shields, 1=weathered gunmetal hardware, 2=dark honed bare steel barrel bore
            _set_mesh_mats(me, [m_tan, m_gun, m_bore])
            for p in me.polygons:
                c = to_root @ p.center
                if c.y < -2.65 and abs(c.x) < 0.28 and 1.74 < c.z < 2.20:
                    p.material_index = 2
                elif (-2.65 <= c.y < -1.84 and abs(c.x) < 0.26 and 1.74 < c.z < 2.20) or (abs(c.x) > 1.32 and -1.15 < c.y < 0.25 and c.z > 1.82) or (c.y > 2.45 and c.z > 2.15):
                    p.material_index = 1
                elif c.z > 2.62 and (abs(c.x) < 0.24 or p.normal.y < -0.78):
                    p.material_index = 1
                else:
                    p.material_index = 0
        else:
            # Sink detached flat circular hull-deck fuel-cap disks cleanly inside hull (`0036-0120` zero protruding disk!)
            from_root = to_root.inverted()
            for v in me.vertices:
                rc = to_root @ v.co
                if 0.80 <= abs(rc.x) <= 1.12 and -1.68 <= rc.y <= -1.26 and 1.38 <= rc.z <= 1.52:
                    v.co = from_root @ Vector((rc.x, rc.y, rc.z - 0.12))
            if hasattr(me, "update"): me.update()
            _set_mesh_mats(me, [m_tan, m_gun, m_rub])
            for p in me.polygons:
                c = to_root @ p.center
                if c.z < 0.60 and abs(c.x) > 1.80 and c.y > -2.30: p.material_index = 2
                elif c.y > 4.25 and c.z > 0.85: p.material_index = 1
                else: p.material_index = 0


def _apply_or_tune_materials(root: Any, override_mat: Any = None, max_metallic: float = 0.30, min_roughness: float = 0.62) -> None:
    """Assign 2K PBR override material (when requested) or clamp native GLB shaders cleanly for AgX."""
    for obj in _iter_hierarchy(root):
        if obj.type != "MESH" or obj.data is None: continue
        if override_mat is not None:
            _set_mesh_mats(obj.data, [override_mat] * max(1, len(obj.data.materials))); continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None: continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None: continue
            if "Metallic" in bsdf.inputs and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = min(max_metallic, float(bsdf.inputs["Metallic"].default_value))
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(min_roughness, float(bsdf.inputs["Roughness"].default_value))
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02
            if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0


def _duplicate_hierarchy(col: Any, src_root: Any, new_name: str, loc: tuple[float, float, float], rot_z_deg: float, scale: float) -> Any:
    """Instance a loaded GLB hierarchy with shared mesh datablocks (zero memory bloat)."""
    dup_root = bpy.data.objects.new(new_name, None)
    dup_root.empty_display_type, dup_root.empty_display_size = "PLAIN_AXES", 0.15
    dup_root.location, dup_root.rotation_euler, dup_root.scale = Vector(loc), Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ"), (scale, scale, scale)
    col.objects.link(dup_root)
    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            c = ch.copy(); c.name = f"{new_name}_{ch.name}"; c.parent = p_dst; col.objects.link(c); _clone(ch, c)
    _clone(src_root, dup_root)
    return dup_root


def _stage_instanced_glb(
    col: Any, filename: str, placements: tuple[tuple[str, float, float, float, float, float], ...], *,
    override_mat: Any = None, strip_ground: bool = False,
) -> list[Any]:
    """Import one `.glb` from `assets/`, sanitize, tune materials, and place grounded instances."""
    glb_path = ASSETS_DIR / filename
    if not glb_path.is_file() or not placements:
        return []
    n0, x0, y0, dz0, rz0, sc0 = placements[0]
    base = cc0.import_3d_asset(glb_path, root_name=n0, collection=col, ground_z0=True)
    _sanitize_imported(base, strip_ground=strip_ground)
    _apply_or_tune_materials(base, override_mat=override_mat)
    base.location = Vector((x0, y0, terrain_height(x0, y0) + dz0))
    base.rotation_euler = Euler((0.0, 0.0, math.radians(rz0)), "XYZ")
    base.scale = (sc0, sc0, sc0)
    return [base] + [_duplicate_hierarchy(col, base, nm, (px, py, terrain_height(px, py) + dz), rz, sc) for nm, px, py, dz, rz, sc in placements[1:]]


def _seat_t72_turret(t72_roots: list[Any]) -> None:
    """Seat `T72_Turret` flush onto `T72_Hull` ring (zero floating peg gap)."""
    for root in t72_roots:
        for obj in _iter_hierarchy(root):
            if obj.type == "MESH" and "turret" in obj.name.lower():
                obj.location.z -= 0.14


def _stage_proving_ground_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage all 8 real `.glb` props from `ASSET_MANIFEST.json`, 100% clear of `-Y` cameras & firing corridor."""
    mx, my, mrz = HERO_MBT_POSE
    tx, ty, trz = FLANK_T72_POSE
    hh = (("Env_Hedgehog_01", -6.8, 12.6, -0.06, 22.0, 0.92), ("Env_Hedgehog_02", 7.4, 14.2, -0.06, -18.0, 0.94),
          ("Env_Hedgehog_03", -11.2, 18.4, -0.06, 35.0, 0.96), ("Env_Hedgehog_04", 13.8, 21.0, -0.06, -14.0, 0.98))
    cb = (("Env_ConcreteBarrier_01", -4.8, 6.4, -0.03, 18.0, 1.0), ("Env_ConcreteBarrier_02", 5.6, 7.8, -0.03, -22.0, 1.0),
          ("Env_ConcreteBarrier_03", -7.4, 10.2, -0.03, 12.0, 1.0), ("Env_ConcreteBarrier_04", 8.4, 11.4, -0.03, -15.0, 1.0))
    sb = (("Env_Sandbag_L1", -3.4, 4.6, -0.01, 16.0, 1.0), ("Env_Sandbag_L2", -3.42, 4.64, 0.21, 19.0, 0.96),
          ("Env_Sandbag_R1", 4.8, 5.4, -0.01, -20.0, 1.0), ("Env_Sandbag_R2", 4.82, 5.44, 0.21, -17.0, 0.96),
          ("Env_Sandbag_L3", -5.6, 7.6, -0.01, 10.0, 1.05))
    rk = (("Env_DesertBoulder_01", -5.2, 8.8, -0.14, 28.0, 0.72), ("Env_DesertBoulder_02", 4.4, 11.2, -0.16, -42.0, 0.85),
          ("Env_DesertBoulder_03", -2.6, 15.6, -0.18, 65.0, 0.95), ("Env_DesertBoulder_04", 7.6, 16.8, -0.20, -18.0, 1.10),
          ("Env_DesertBoulder_05", -9.2, 19.2, -0.22, 112.0, 1.25), ("Env_DesertBoulder_06", 1.6, 20.4, -0.20, -76.0, 1.15),
          ("Env_DesertBoulder_07", 12.6, 22.8, -0.24, 44.0, 1.35), ("Env_DesertBoulder_08", -5.8, 24.4, -0.24, -125.0, 1.40))
    cr = (("Env_MilitaryCrate_01", -3.0, 4.0, 0.0, 24.0, 1.0), ("Env_MilitaryCrate_02", 4.3, 4.7, 0.0, -31.0, 1.0))
    ab = (("Env_AmmoBox_01", -2.45, 3.75, 0.0, 14.0, 1.0), ("Env_AmmoBox_02", 3.85, 4.35, 0.0, -18.0, 1.0))
    import studio_animation as SA
    hero_mbt = _stage_instanced_glb(col, "m1a2_abrams_tank.glb", (("Env_Hero_M1A2_MBT", mx, my, -0.03, mrz, 0.88),), strip_ground=True)
    beat1_mbt: list[Any] = []
    if hero_mbt:
        _paint_m1a2_multimaterial(hero_mbt[0], mats)
        bx, by, bz = C.BEAT1_MBT_LOC
        b1 = _duplicate_hierarchy(col, hero_mbt[0], "Hero_Beat1_M1A2_MBT", (bx, by, terrain_height(bx, by) + bz - 0.02), C.BEAT1_MBT_ROT_Z_DEG, C.BEAT1_MBT_SCALE)
        beat1_mbt.append(b1)
        for ob in _iter_hierarchy(b1): SA.keyframe_visibility(ob, ((1, 268),), total_frames=C.TOTAL_FRAMES)
        for ob in _iter_hierarchy(hero_mbt[0]): SA.keyframe_visibility(ob, ((269, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    flank_t72 = _stage_instanced_glb(col, "t72_mbt_target.glb", (("Env_Flank_T72_MBT", tx, ty, -0.05, trz, 1.0),), override_mat=mats.get("tank_nato_olive"))
    _seat_t72_turret(flank_t72)
    return {
        "m1a2_abrams": hero_mbt, "beat1_mbt": beat1_mbt, "t72_mbt": flank_t72,
        "hedgehogs": _stage_instanced_glb(col, "anti_tank_barrier.glb", hh),
        "concrete_barriers": _stage_instanced_glb(col, "concrete_blast_barrier.glb", cb, override_mat=mats.get("concrete_barrier")),
        "sandbags": _stage_instanced_glb(col, "sandbag_barricade.glb", sb, override_mat=mats.get("sandbag_burlap")),
        "boulders": _stage_instanced_glb(col, "desert_boulder_rock.glb", rk),
        "crates": _stage_instanced_glb(col, "military_crate.glb", cr),
        "ammo_boxes": _stage_instanced_glb(col, "ordnance_ammo_box.glb", ab),
    }


def _create_sun(col: Any, name: str, ray_dir: tuple[float, float, float], energy: float, angle_deg: float, color: tuple[float, float, float]) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = Vector(ray_dir).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(obj)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 105.0,
    spec_fac: float = 0.40, visible_glossy: bool = False,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    if hasattr(obj, "visible_glossy"): obj.visible_glossy = bool(visible_glossy)
    col.objects.link(obj)
    return obj


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C Sunlit Arid Armored Proving Ground: 4K HDRI, sun, lifted desert bounce, terrain & 8 GLB prop groups."""
    world = _setup_world()
    env_root = (local_roots or {}).get("env") or (local_roots or {}).get("hero")
    ground_mat = _ensure_mat(mats, "arid_terrain", "aerial_rocks_04", (0.68, 0.56, 0.42, 1.0), env_root)
    pad_mat = _ensure_mat(mats, "concrete_pad", "concrete_floor_worn_001", (0.56, 0.50, 0.43, 1.0), env_root)
    terrain, apron = _build_terrain_mesh(col, ground_mat), _build_range_apron(col, pad_mat)
    props = _stage_proving_ground_props(col, mats or {})
    hero_pt = C.ERA_BRICK_CENTER
    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_ProvingGround_Sun", (0.44, 0.60, -0.66), energy=5.4, angle_deg=0.85, color=(1.0, 0.93, 0.80)),
        "key_fill": _create_area_light(col, "Light_ERA_KeyFill", (-0.95, -1.65, 1.98), hero_pt, 42.0, (1.0, 0.94, 0.84), 1.45, 104.0, 0.32, visible_glossy=False),
        "cutaway_spec": _create_area_light(col, "Light_Cutaway_SpecAccent", (-0.28, -0.92, 1.62), (0.04, 0.0, 1.35), 32.0, (0.98, 0.99, 1.0), 0.34, 70.0, 0.92, visible_glossy=True),
        "sky_rim": _create_area_light(col, "Light_Desert_SkyRim", (0.38, 1.45, 2.40), hero_pt, 46.0, (0.72, 0.88, 1.0), 1.55, 100.0, 0.40, visible_glossy=False),
        "ground_bounce": _create_area_light(col, "Light_Arid_GroundBounce", (-0.15, -1.25, 0.28), (0.06, 0.0, 1.25), 52.0, (1.0, 0.86, 0.62), 2.10, 122.0, 0.20, visible_glossy=False),
        "track_bounce": _create_area_light(col, "Light_Desert_TrackBounce", (-1.55, -2.60, 0.30), (0.65, 0.95, 0.72), 125.0, (1.0, 0.87, 0.64), 3.00, 132.0, 0.16, visible_glossy=False),
    }
    import studio_animation as SA
    for lk in ("key_fill", "cutaway_spec", "ground_bounce", "track_bounce"):
        ld, fe = lights[lk].data, float(lights[lk].data.energy)
        for fr, ev in ((1, 0.0), (268, 0.0), (269, fe)):
            ld.energy = ev; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, interp="CONSTANT", frames=(268,))
    print(f"[Env] Mode C Proving Ground V2.6 ready ({sum(len(v) for v in props.values())} GLB props)", flush=True)
    return {"world": world, "terrain": terrain, "apron": apron, "props": props, "lights": lights, "ground_z": GROUND_Z}
