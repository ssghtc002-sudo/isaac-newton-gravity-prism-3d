"""launcher_env.py — Mode C Sunlit Hillside Firing Range Environment (Ep #19, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import grenade_contract as C

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]
BENCH_TOP_Z = 0.6325  # Concrete pad (0.005) + crate height (0.4648 * 1.35)


def terrain_height(x: float, y: float) -> float:
    """Sunlit hillside elevation: flat action lane (`Z=0`), rising `+Y` hillside & `+X` 22m impact berm."""
    hill_n = 9.20 * C.smoothstep(4.2, 38.0, y)
    ridge = (0.75 * math.sin(x * 0.14 + 0.6) + 0.42 * math.cos(x * 0.28 - y * 0.11)) * C.smoothstep(5.5, 22.0, y)
    berm_e = 6.10 * C.smoothstep(23.0, 36.5, x)
    sh_w, sh_s = 2.60 * C.smoothstep(-5.5, -12.0, x), 1.85 * C.smoothstep(-7.5, -14.0, y)
    micro = 0.032 * math.sin(x * 0.44 + y * 0.36) + 0.016 * math.cos(x * 1.10 - y * 0.85)
    flat_x = max(C.smoothstep(-2.8, -5.2, x), C.smoothstep(22.4, 24.4, x))
    flat_y = max(C.smoothstep(2.8, 5.0, y), C.smoothstep(-5.6, -7.8, y))
    return C.RANGE_GROUND_Z + hill_n + ridge + berm_e + sh_w + sh_s + micro * max(flat_x, flat_y)


def _setup_world() -> Any:
    """Apply real 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI (Mode C Sunlit Hillside)."""
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world("kloofendal_48d_partly_cloudy_puresky", res=res, strength=1.15, rot_z_deg=38.0)
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Launcher_Hillside_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.52, 0.62, 0.76, 1.0), 1.15
    return world


def _strip_stray_cameras_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


def _tune_glb_materials(root: Any, override_mat: Any = None, slot_map: dict[str, Any] | None = None, is_foliage: bool = False) -> None:
    """Assign clean PBR materials (ZERO `materials.clear()`) or tame glossy Sheen/Roughness on GLB props."""
    stack = [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if slot_map:
            for idx, m in enumerate(cur.data.materials):
                if m is not None and m.name in slot_map and slot_map[m.name] is not None:
                    cur.data.materials[idx] = slot_map[m.name]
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
            if is_foliage:
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = max(0.58, float(bsdf.inputs["Roughness"].default_value))
                if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                    bsdf.inputs["Specular IOR Level"].default_value = min(0.26, float(bsdf.inputs["Specular IOR Level"].default_value))


def _z_bounds(root: Any) -> tuple[float, float]:
    bpy.context.view_layer.update()
    lo, hi, stack = 1e9, -1e9, [root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH" and not cur.hide_render:
            for c in cur.bound_box:
                z = (cur.matrix_world @ Vector(c)).z
                lo, hi = min(lo, z), max(hi, z)
    return lo, hi


def _ground_root_to_z(root: Any, target_z: float) -> None:
    lo, _ = _z_bounds(root)
    if lo < 1e8:
        root.location.z += target_z - lo
        bpy.context.view_layer.update()


def _top_z_of(root: Any, default_z: float) -> float:
    _, hi = _z_bounds(root)
    return hi if hi > -1e8 else default_z


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3, scale: float | VEC3 = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size, dup.location = "PLAIN_AXES", 0.15, Vector(loc)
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
    col: Any, filename: str, specs: tuple[tuple[str, float, float, float, VEC3, float | VEC3], ...], *,
    override_mat: Any = None, slot_map: dict[str, Any] | None = None, is_foliage: bool = False, absolute_z: bool = False,
) -> list[Any]:
    path = ASSETS_DIR / filename
    if not path.is_file() or not specs:
        return []
    nm0, x0, y0, z0, rot0, sc0 = specs[0]
    base = cc0.import_3d_asset(path, root_name=nm0, collection=col, ground_z0=True)
    _strip_stray_cameras_lights(base)
    base.location = Vector((x0, y0, z0 if absolute_z else terrain_height(x0, y0) + z0))
    base.scale = sc0 if isinstance(sc0, tuple) else (sc0, sc0, sc0)
    base.rotation_euler = Euler(tuple(math.radians(a) for a in rot0), "XYZ")
    _tune_glb_materials(base, override_mat=override_mat, slot_map=slot_map, is_foliage=is_foliage)
    return [base] + [_dup_root(col, base, nm, (px, py, pz if absolute_z else terrain_height(px, py) + pz), rot, sc) for nm, px, py, pz, rot, sc in specs[1:]]


def _mesh_obj(col: Any, name: str, bm: Any, mat: Any = None, parent: Any = None, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_terrain_and_pad(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Build `128x128` hillside range terrain (`X=[-12..42], Y=[-14..48]`) + beveled concrete firing pad."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x, y = 15.0 + v.co.x * 27.0, 17.0 + v.co.y * 31.0
        v.co = Vector((x, y, terrain_height(x, y)))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x * 0.24, loop.vert.co.y * 0.24)
    terrain = _mesh_obj(col, "Env_Hillside_Terrain", bm, mats.get("hillside_terrain"), smooth=True)

    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((0.075, 0.35, -0.045)) @ Matrix.Diagonal((2.55, 3.60, 0.10, 1.0)))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.014, segments=2, affect="EDGES")
    pad = _mesh_obj(col, "Env_Concrete_Firing_Pad", bm_p, mats.get("range_concrete"))
    return terrain, pad


def _build_plywood_5m_barrier(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """5m close-range plywood dud-test barrier: flush painted bullseye & 48mm crushed birch splinter crater."""
    root = bpy.data.objects.new("Env_Plywood_5m_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.18
    root.location = Vector((C.PLYWOOD_5M_POS[0], C.PLYWOOD_5M_POS[1], C.RANGE_GROUND_Z))
    col.objects.link(root)
    bm_b = bmesh.new()
    for sy in (-0.48, 0.48):
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0.0, sy, 0.035)) @ Matrix.Diagonal((0.68, 0.09, 0.07, 1.0)))
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.055)) @ Matrix.Diagonal((0.09, 1.06, 0.06, 1.0)))
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.004, segments=2, affect="EDGES")
    _mesh_obj(col, "Env_Plywood_5m_Base", bm_b, mats.get("wood_post"), parent=root)
    pivot = bpy.data.objects.new("Env_Plywood_5m_Board", None)
    pivot.empty_display_type, pivot.empty_display_size = "PLAIN_AXES", 0.15
    pivot.location, pivot.parent = Vector((0.0, 0.0, 0.06)), root
    col.objects.link(pivot)
    bm_p = bmesh.new()
    for sy in (-0.48, 0.48):
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((0.04, sy, 0.85)) @ Matrix.Diagonal((0.075, 0.075, 1.70, 1.0)))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.003, segments=2, affect="EDGES")
    _mesh_obj(col, "Env_Plywood_5m_Posts", bm_p, mats.get("wood_post"), parent=pivot)
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 1.22)) @ Matrix.Diagonal((0.019, 1.06, 1.08, 1.0)))
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.002, segments=2, affect="EDGES")
    _mesh_obj(col, "Env_Plywood_5m_Sheet", bm_s, mats.get("plywood_target"), parent=pivot)
    # Flush 0-thickness painted bullseye quads at X=-0.00965 (0.15mm offset, visible_shadow=False -> zero gasket shadow!)
    bm_r, xb = bmesh.new(), -0.00965
    for rad_o, rad_i in ((0.30, 0.26), (0.16, 0.125), (0.045, 0.001)):
        for k in range(36):
            a0, a1 = 2.0 * math.pi * k / 36, 2.0 * math.pi * (k + 1) / 36
            bm_r.faces.new([bm_r.verts.new(p) for p in (
                (xb, rad_i * math.cos(a0), 1.26 + rad_i * math.sin(a0)), (xb, rad_i * math.cos(a1), 1.26 + rad_i * math.sin(a1)),
                (xb, rad_o * math.cos(a1), 1.26 + rad_o * math.sin(a1)), (xb, rad_o * math.cos(a0), 1.26 + rad_o * math.sin(a0)),
            )])
    bull = _mesh_obj(col, "Env_Plywood_5m_Bullseye", bm_r, mats.get("plywood_bullseye"), parent=pivot)
    bull.visible_shadow = False
    # Bigger 60mm crushed circular plywood crater at X=-0.0098: recessed bruised hollow (mat 0) + torn jagged wood-fiber rim & 10 cracks (mat 1)
    bm_d, xd, zc = bmesh.new(), -0.0098, 1.26
    vc = bm_d.verts.new((xd + 0.0045, 0.0, zc))
    rim_in = [bm_d.verts.new((xd - 0.0005, (0.030 + 0.0042 * math.sin(k * 2.3 + 0.4)) * math.cos(2 * math.pi * k / 28), zc + (0.030 + 0.0042 * math.sin(k * 2.3 + 0.4)) * math.sin(2 * math.pi * k / 28))) for k in range(28)]
    rim_out = [bm_d.verts.new((xd - 0.0028 - 0.0014 * abs(math.sin(k * 3.7)), (0.038 + 0.0048 * math.cos(k * 3.1 - 0.5)) * math.cos(2 * math.pi * k / 28), zc + (0.038 + 0.0048 * math.cos(k * 3.1 - 0.5)) * math.sin(2 * math.pi * k / 28))) for k in range(28)]
    for k in range(28):
        nk = (k + 1) % 28
        bm_d.faces.new((vc, rim_in[nk], rim_in[k])).material_index = 0
        bm_d.faces.new((rim_in[k], rim_in[nk], rim_out[nk], rim_out[k])).material_index = 1
    for deg, r_tip, hw in ((12, 0.072, 0.0044), (48, 0.054, 0.0030), (86, 0.064, 0.0040), (124, 0.068, 0.0042), (160, 0.052, 0.0032), (196, 0.074, 0.0045), (232, 0.056, 0.0030), (268, 0.066, 0.0038), (304, 0.060, 0.0036), (338, 0.058, 0.0032)):
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        v0 = bm_d.verts.new((xd - 0.0012, 0.026 * ca - hw * sa, zc + 0.026 * sa + hw * ca))
        v1 = bm_d.verts.new((xd - 0.0012, 0.026 * ca + hw * sa, zc + 0.026 * sa - hw * ca))
        vt = bm_d.verts.new((xd - 0.0042, r_tip * ca, zc + r_tip * sa))
        bm_d.faces.new((v0, vt, v1)).material_index = 1
    dent = _mesh_obj(col, "Env_Plywood_5m_BonkDent", bm_d, [mats.get("plywood_dent"), mats.get("plywood_splinter")], parent=pivot)
    return root, pivot, dent


def _stage_range_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Stage firing crates, 40mm rounds, ammo cans, 22m sandbag berm (rows 3-5 flung outward at f=1468), boulders & pines."""
    crates = _place_glb_group(col, "military_range_crate.glb", (
        ("Env_FiringBench_Main",  0.34, 1.32, 0.005, (0.0, 0.0, 175.0), 1.35),
        ("Env_FiringBench_Side", -0.96, 1.44, 0.005, (0.0, 0.0, 194.0), 1.05),
    ), absolute_z=True)
    bench_z = _top_z_of(crates[0], BENCH_TOP_Z) if crates else BENCH_TOP_Z
    round_slots = {"M406_Aluminum_Case": mats.get("aluminum_casing"), "M406_Gold_Ogive": mats.get("gold_ogive_nose"), "M406_Olive_Body": mats.get("olive_grenade_body")}
    rounds = _place_glb_group(col, "m406_40mm_grenade.glb", (
        ("Env_Staged40mm_Stand_01", -0.08, 1.22, bench_z, (-90.0, 0.0,  15.0), 1.0),
        ("Env_Staged40mm_Stand_02",  0.02, 1.28, bench_z, (-90.0, 0.0, -25.0), 1.0),
        ("Env_Staged40mm_Lie_03",    0.20, 1.20, bench_z, (  0.0, 0.0,  62.0), 1.0),
        ("Env_Staged40mm_Lie_04",    0.34, 1.26, bench_z, (  0.0, 0.0,  78.0), 1.0),
    ), slot_map=round_slots, absolute_z=True)
    for r_obj in rounds: _ground_root_to_z(r_obj, bench_z)
    cans = _place_glb_group(col, "ammo_can_40mm.glb", (
        ("Env_AmmoCan_Bench",  0.74, 1.26, bench_z, (0.0, 0.0, -28.0), 1.30),
        ("Env_AmmoCan_Pad",   -0.62, 0.96, 0.005,   (0.0, 0.0,  36.0), 1.35),
    ), absolute_z=True)
    if cans: _ground_root_to_z(cans[0], bench_z)

    bx = C.SANDBAG_22M_POS[0]
    berm = _place_glb_group(col, "sandbag_barricade.glb", (
        ("Env_Berm_Row1",     bx + 0.14,  0.00, -0.02, (0.0, 0.0,  90.0), (1.18, 1.15, 1.12)),
        ("Env_Berm_Row2",     bx + 0.18,  0.12,  0.22, (0.0, 0.0,  91.5), (1.16, 1.15, 1.12)),
        ("Env_Berm_Row3",     bx + 0.22, -0.10,  0.46, (0.0, 0.0,  88.5), (1.14, 1.15, 1.12)),
        ("Env_Berm_Row4",     bx + 0.26,  0.06,  0.70, (0.0, 0.0,  90.5), (1.06, 1.12, 1.10)),
        ("Env_Berm_Row5_Cap", bx + 0.30,  0.00,  0.92, (0.0, 0.0,  89.5), (0.90, 1.05, 1.02)),
        ("Env_Berm_WingN_R1", bx + 0.62,  1.62, -0.02, (0.0, 0.0, 118.0), (1.05, 1.10, 1.10)),
        ("Env_Berm_WingN_R2", bx + 0.66,  1.64,  0.22, (0.0, 0.0, 117.0), (1.02, 1.10, 1.10)),
        ("Env_Berm_WingN_R3", bx + 0.70,  1.60,  0.46, (0.0, 0.0, 119.0), (0.96, 1.08, 1.08)),
        ("Env_Berm_WingS_R1", bx + 0.62, -1.62, -0.02, (0.0, 0.0,  62.0), (1.05, 1.10, 1.10)),
        ("Env_Berm_WingS_R2", bx + 0.66, -1.64,  0.22, (0.0, 0.0,  63.0), (1.02, 1.10, 1.10)),
        ("Env_Berm_WingS_R3", bx + 0.70, -1.60,  0.46, (0.0, 0.0,  61.0), (0.96, 1.08, 1.08)),
    ), override_mat=mats.get("sandbag_burlap"), absolute_z=True)
    # Visibly shatter & fling sandbag rows 3-5 outward/tilted at detonation (f=1468..1494)
    blast_throw = {
        "Env_Berm_Row2": (Vector((0.28, -0.18, 0.05)), (10.0, 14.0, 102.0)),
        "Env_Berm_Row3": (Vector((-1.35, -1.55, 0.82)), (-44.0, 32.0, 136.0)),
        "Env_Berm_Row4": (Vector((1.45, 1.35, 1.55)), (52.0, -38.0, 48.0)),
        "Env_Berm_Row5_Cap": (Vector((-0.95, 0.90, 2.35)), (76.0, 58.0, 162.0)),
    }
    f_det = C.EV["distant_sandbag_puff"]
    for b_root in berm:
        if b_root.name not in blast_throw: continue
        p0, r0 = b_root.location.copy(), b_root.rotation_euler.copy()
        dloc, erot = blast_throw[b_root.name]
        for f_k, loc_k, rot_k in ((1, p0, r0), (f_det - 1, p0, r0), (1494, p0 + dloc, Euler(tuple(math.radians(a) for a in erot), "XYZ"))):
            b_root.location, b_root.rotation_euler = loc_k, rot_k
            b_root.keyframe_insert("location", frame=f_k); b_root.keyframe_insert("rotation_euler", frame=f_k)
    return {
        "military_range_crate": crates, "ammo_can_40mm": cans, "staged_40mm_rounds": rounds, "sandbag_barricade": berm,
        "hillside_boulder": _place_glb_group(col, "hillside_boulder.glb", (
            ("Env_Boulder_Hill_01", -2.60,  6.80, -0.10, (0.0, 0.0,  22.0), 0.95), ("Env_Boulder_Hill_02",  3.20,  8.40, -0.12, (0.0, 0.0, 114.0), 1.15),
            ("Env_Boulder_Hill_03",  9.80,  7.60, -0.10, (0.0, 0.0, 205.0), 1.25), ("Env_Boulder_Hill_04", 16.40,  9.20, -0.14, (0.0, 0.0,  58.0), 1.35),
            ("Env_Boulder_Hill_05",  6.50, 16.50, -0.18, (0.0, 0.0, 148.0), 1.65), ("Env_Boulder_Hill_06", 18.80, 18.20, -0.18, (0.0, 0.0, 290.0), 1.80),
            ("Env_Boulder_Berm_N",  24.40,  3.80, -0.12, (0.0, 0.0,  76.0), 1.20), ("Env_Boulder_Berm_S",  24.80, -3.40, -0.12, (0.0, 0.0, 182.0), 1.10),
        )),
        "pine_tree_range": _place_glb_group(col, "pine_tree_range.glb", (
            ("Env_Pine_Ridge_01", -7.80, 16.80, -0.28, (0.0, 0.0,  18.0), 0.78), ("Env_Pine_Ridge_02", -1.40, 19.20, -0.30, (0.0, 0.0,  82.0), 0.86),
            ("Env_Pine_Ridge_03",  5.60, 18.40, -0.28, (0.0, 0.0, 146.0), 0.82), ("Env_Pine_Ridge_04", 12.20, 20.40, -0.32, (0.0, 0.0, 212.0), 0.90),
            ("Env_Pine_Ridge_05", 19.20, 18.80, -0.30, (0.0, 0.0,  44.0), 0.88), ("Env_Pine_Ridge_06", 25.40, 19.60, -0.32, (0.0, 0.0, 118.0), 0.94),
            ("Env_Pine_Ridge_07",  1.60, 29.50, -0.40, (0.0, 0.0, 194.0), 1.02), ("Env_Pine_Ridge_08", 10.40, 31.20, -0.40, (0.0, 0.0, 268.0), 1.06),
            ("Env_Pine_Ridge_09", 19.60, 29.80, -0.40, (0.0, 0.0,  36.0), 1.04), ("Env_Pine_Berm_01",  30.20,  9.60, -0.32, (0.0, 0.0,  64.0), 0.88),
            ("Env_Pine_Berm_02",  32.40,  2.20, -0.35, (0.0, 0.0, 134.0), 0.92), ("Env_Pine_Berm_03",  30.80, -5.20, -0.32, (0.0, 0.0, 224.0), 0.84),
        ), is_foliage=True),
    }


def _create_sun(col: Any, name: str, rot_deg: VEC3, energy: float, angle_deg: float) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), (1.0, 0.94, 0.84), math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld); obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"); col.objects.link(obj)
    return obj

def _create_area(col: Any, name: str, loc: VEC3, tgt: VEC3, energy: float, color: VEC3, size: float, spread_deg: float = 95.0, glossy: bool = False) -> Any:
    ld = bpy.data.lights.new(name, type="AREA"); ld.energy, ld.color, ld.size = float(energy), color, float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location, obj.rotation_euler = Vector(loc), (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_glossy, obj.visible_camera = bool(glossy), False; col.objects.link(obj)
    return obj

def build_environment(col: Any = None, mats: dict[str, Any] | None = None, local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode C Sunlit Hillside Firing Range, 4K HDRI, terrain, props, 5m barrier, and 22m berm."""
    if col is None:
        col = bpy.data.collections.get("Env_Hillside_Range") or bpy.data.collections.new("Env_Hillside_Range")
        if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    env_root = bpy.data.objects.new("Env_Range_Root", None)
    env_root.empty_display_type, env_root.empty_display_size = "PLAIN_AXES", 0.25; col.objects.link(env_root)
    if local_roots is not None: local_roots.setdefault("env", env_root)
    if mats is None:
        import launcher_materials as LM; mats = LM.build_all_materials({"env": env_root})
    world, (terrain, pad) = _setup_world(), _build_terrain_and_pad(col, mats)
    plywood_root, plywood_board, plywood_dent = _build_plywood_5m_barrier(col, mats)
    props = _stage_range_props(col, mats)
    lights = {
        "sun_key": _create_sun(col, "Light_Range_SunKey", (46.0, 12.0, -138.0), 4.6, 0.9),
        "m203_cutaway_key": _create_area(col, "Light_M203_CutawayKey", (-0.35, -0.95, 1.85), C.BREECH_POS, 26.0, (1.0, 0.95, 0.86), 0.75, 88.0),
        "m203_bore_grazing": _create_area(col, "Light_M203_BoreGrazing", (0.34, -0.34, 1.54), (0.17, 0.0, 1.42), 3.6, (0.94, 0.97, 1.0), 0.14, 52.0, glossy=True),
        "m203_sky_rim": _create_area(col, "Light_M203_SkyRim", (0.35, 1.15, 2.05), C.BREECH_POS, 18.0, (0.76, 0.89, 1.0), 1.10, 105.0),
        "plywood_5m_key": _create_area(col, "Light_Plywood5m_Key", (3.40, -2.20, 2.50), C.PLYWOOD_5M_POS, 85.0, (1.0, 0.93, 0.80), 1.80, 96.0),
        "sandbag_22m_key": _create_area(col, "Light_Sandbag22m_Key", (19.50, -3.50, 3.20), C.SANDBAG_22M_POS, 140.0, (1.0, 0.92, 0.78), 2.40, 100.0),
    }
    print(f"[Env] Mode C Sunlit Hillside Range ready: 4K HDRI + 0.9deg Sun + 128x128 terrain + {sum(len(v) for v in props.values())} props + alpha pines + bore fill", flush=True)
    return {"env_root": env_root, "world": world, "terrain": terrain, "concrete_pad": pad, "plywood_5m_root": plywood_root, "plywood_5m_board": plywood_board, "plywood_5m_dent": plywood_dent, "props": props, "lights": lights, "bench_top_z": BENCH_TOP_Z, "ground_z": C.RANGE_GROUND_Z}
