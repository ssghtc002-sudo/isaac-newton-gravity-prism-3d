"""bunker_env.py — Mode C Sunlit Desert -> Mode D Subterranean 3-Floor Geological Cutaway for S2-23 (<= 350 lines).

Continuous 3D world (ZERO void teleports):
- 4K 32-bit `kloofendal_48d_partly_cloudy_puresky` HDRI + front-3/4 desert sun shining from `-Y` camera side.
- Sculpted `128x128` rocky desert plateau (`Z = 0.000m`) + Beat 1A foreground cap (`CONSTANT` hidden at `f = 211`).
- Surgical `Y = +0.04m` geological cross-section (`Z = +0.15..-26.0m`): 14 ft rebar-laced concrete slab, 6 ft stratified
  granite bedrock, 3 open bunker decks (Floors 1, 2, 3 Command Vault) dressed with all 9 staged `.glb` environment props.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import cc0_assets as cc0

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
CUTAWAY_Y = 0.04        # Midplane cutaway right behind GBU-28 -Y half (100% clear -Y camera corridor)
BOREHOLE_R = 0.215      # Semicircular penetration shaft clearing GBU-28 casing (R=0.184m)
BUNKER_X_HALF = 5.50    # Floors 1-3 interior half-width (X = -5.50 .. +5.50 m)
BUNKER_REAR_Y = 4.50    # Rear interior concrete wall plane (Y = +4.50 m)
EARTH_X_HALF = 26.0     # Geological bedrock cutaway flank half-width (zero Beat 4B edge leak)
EARTH_BOT_Z = -38.0     # Deep granite bedrock bottom (zero sky/void leak in wide Beat 4B)

ENV_ANCHORS: dict[str, Any] = {
    "cutaway_y": CUTAWAY_Y, "borehole_r": BOREHOLE_R,
    "bunker_x_range": (-BUNKER_X_HALF, BUNKER_X_HALF), "bunker_y_range": (CUTAWAY_Y, BUNKER_REAR_Y),
    "floor1_z": C.FLOOR1_AIR_Z, "floor2_z": C.FLOOR2_AIR_Z, "vault_z": C.VAULT_AIR_Z,
    "vault_columns_x": (-3.80, 3.80), "vault_center": C.VAULT_DETONATION_POS, "foreground_hide_frame": 211,
}


def terrain_height(x: float, y: float) -> float:
    """Deterministic Mode C rocky mountain desert plateau: flat bunker apron (`Z=0`), rugged surrounding mesas."""
    outside = max(C.smoothstep(7.2, 14.5, abs(x)), C.smoothstep(6.2, 13.5, y) if y > 0.0 else C.smoothstep(6.2, 14.0, abs(y)))
    mesa_back = 9.50 * C.smoothstep(14.0, 52.0, y)
    ridge = (1.45 * math.sin(x * 0.14 + 0.6) + 0.85 * math.cos(x * 0.31 - y * 0.12) + 0.42 * math.sin(x * 0.68 + y * 0.41)) * C.smoothstep(12.0, 28.0, y)
    flank = 4.20 * C.smoothstep(18.0, 44.0, abs(x))
    undul = (0.09 * math.sin(x * 0.34 + y * 0.29) + 0.04 * math.cos(x * 0.85 - y * 0.72)) * outside
    return C.SURFACE_Z + mesa_back + ridge + flank + undul


def _setup_world() -> Any:
    primary = C.ASSET_IDS.get("hdri_exterior", "kloofendal_48d_partly_cloudy_puresky")
    for hdri_id in (primary, "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            try:
                return cc0.apply_hdri_world(hdri_id, res=res, strength=1.15, rot_z_deg=210.0)
            except Exception:  # noqa: BLE001
                continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Bunker_Desert_Fallback")
    bpy.context.scene.world, world.use_nodes = world, True
    return world


def _link_bm(col: Any, name: str, bm: Any, mats: Any, smooth: bool = False) -> Any:
    """Finalize bmesh -> Blender mesh (`materials.append` BEFORE `bm.to_mesh`) and link to collection."""
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); col.objects.link(obj)
    return obj


def _make_box(col: Any, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: Any, bevel: float = 0.015, top_mat: Any = None) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    for v in bm.verts: v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bm.normal_update()
    if top_mat is not None:
        for f in bm.faces:
            if f.normal.z > 0.7: f.material_index = 1
        return _link_bm(col, name, bm, [mat, top_mat])
    return _link_bm(col, name, bm, mat)


def _keyframe_vis(obj: Any, keyframes: tuple[tuple[int, bool], ...]) -> None:
    """Keyframe `hide_render` & `hide_viewport` with strict `CONSTANT` interpolation on `obj` and all children."""
    for target in _iter_tree(obj):
        for f, hidden in keyframes:
            target.hide_render = target.hide_viewport = hidden
            target.keyframe_insert("hide_render", frame=f); target.keyframe_insert("hide_viewport", frame=f)
        ad = getattr(target, "animation_data", None)
        if ad and ad.action:
            try:
                import studio_animation as sa
                for fc in sa.iter_action_fcurves(ad.action):
                    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
            except Exception:  # noqa: BLE001
                pass


def _build_desert_terrain(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    def _grid(name: str, y0: float, y1: float, nx: int, ny: int, carve_apron: bool = False) -> Any:
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=1.0)
        uv = bm.loops.layers.uv.new("UVMap")
        for v in bm.verts:
            x, y = -48.0 + 48.0 * (v.co.x + 1.0), y0 + 0.5 * (y1 - y0) * (v.co.y + 1.0)
            if carve_apron:
                if abs(abs(x) - 6.75) < 0.05: x = math.copysign(6.805, x)
                if abs(y - 5.537) < 0.05: y = 5.605
            v.co = Vector((x, y, terrain_height(x, y)))
        if carve_apron:
            cut_f = [f for f in bm.faces if abs(f.calc_center_median().x) < 6.80 and f.calc_center_median().y < 5.60]
            if cut_f: bmesh.ops.delete(bm, geom=cut_f, context="FACES")
        for f in bm.faces:
            if f.normal.z < 0.0: f.normal_flip()
            for lp in f.loops: lp[uv].uv = (lp.vert.co.x * 0.16, lp.vert.co.y * 0.16)
        return _link_bm(col, name, bm, mats.get("desert_terrain"), smooth=True)
    back = _grid("Env_Desert_Plateau_Main", CUTAWAY_Y, 66.0, 128, 96, carve_apron=True)
    fore = _grid("Env_Beat1A_Desert_Fore", -28.0, CUTAWAY_Y + 0.02, 64, 40, carve_apron=False)
    _keyframe_vis(fore, ((1, False), (210, False), (211, True)))
    return back, fore


def _build_notched_slab(col: Any, prefix: str, z0: float, z1: float, x_half: float, y_back: float, mat: Any, *, top_mat: Any = None, shaft_mat: Any = None) -> dict[str, Any]:
    r = BOREHOLE_R
    return {
        "left": _make_box(col, f"{prefix}_L", -x_half, -r, CUTAWAY_Y, y_back, z0, z1, mat, 0.0, top_mat=top_mat),
        "right": _make_box(col, f"{prefix}_R", r, x_half, CUTAWAY_Y, y_back, z0, z1, mat, 0.0, top_mat=top_mat),
        "rear": _make_box(col, f"{prefix}_ShaftBack", -r - 0.02, r + 0.02, r + 0.02, y_back, z0, z1, shaft_mat or mat, 0.0, top_mat=top_mat),
    }


def _build_bunker_structure(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build bunker roof cap, 20-ft overburden, 3 subterranean decks, blast columns, dynamic plugs & granite surround."""
    import bunker_borehole as BH

    apron_m, slab_m = mats.get("roof_concrete_apron"), mats.get("concrete_slab_cutaway")
    wall_m, vault_m = mats.get("bunker_interior_wall"), mats.get("vault_formwork_wall")
    col_m, floor_m = mats.get("bunker_column_concrete"), mats.get("bunker_floor_soot")
    rock_s, rock_d, desk_m = mats.get("bedrock_strata"), mats.get("bedrock_deep"), mats.get("gbu_tail_steel")
    shaft_m = mats.get("charred_rubble") or floor_m

    apron_back = _build_notched_slab(col, "Env_Roof_Apron_Back", -0.05, C.ROOF_SLAB_TOP_Z, 6.80, 5.60, apron_m, shaft_mat=shaft_m)
    apron_fore = _make_box(col, "Env_Beat1A_Roof_Apron_Fore", -6.80, 6.80, -4.80, CUTAWAY_Y + 0.02, -0.05, C.ROOF_SLAB_TOP_Z, apron_m, 0.03)
    _keyframe_vis(apron_fore, ((1, False), (210, False), (211, True)))

    roof_slab = _build_notched_slab(col, "Env_Roof_Concrete_Slab", C.ROOF_CONCRETE_BOT_Z, 0.0, 6.80, 5.40, slab_m, shaft_mat=shaft_m)
    bedrock_ob = _build_notched_slab(col, "Env_Bedrock_Overburden", C.BEDROCK_BOT_Z, C.ROOF_CONCRETE_BOT_Z, 6.80, 5.40, rock_s, shaft_mat=shaft_m)
    f1_slab = _build_notched_slab(col, "Env_Floor1_Slab", C.FLOOR1_SLAB_Z[1], C.FLOOR1_SLAB_Z[0], BUNKER_X_HALF + 0.5, BUNKER_REAR_Y + 0.4, slab_m, top_mat=floor_m, shaft_mat=shaft_m)
    f2_slab = _build_notched_slab(col, "Env_Floor2_Slab", C.FLOOR2_SLAB_Z[1], C.FLOOR2_SLAB_Z[0], BUNKER_X_HALF + 0.5, BUNKER_REAR_Y + 0.4, slab_m, top_mat=floor_m, shaft_mat=shaft_m)
    vault_floor = _make_box(col, "Env_Vault_Floor_Slab", -BUNKER_X_HALF - 0.8, BUNKER_X_HALF + 0.8, CUTAWAY_Y, BUNKER_REAR_Y + 0.8, C.VAULT_FLOOR_Z - 1.2, C.VAULT_FLOOR_Z, floor_m, 0.02)

    static_boxes = (
        ("Env_Roof_Vent_Block", 3.60, 5.60, 2.20, 4.10, C.ROOF_SLAB_TOP_Z, 1.35, col_m, 0.04),
        ("Env_Roof_Hatch_Frame", -5.60, -3.90, 2.40, 4.10, C.ROOF_SLAB_TOP_Z, 0.55, desk_m, 0.02),
        ("Env_Bunker_RearWall_Upper", -BUNKER_X_HALF - 0.4, BUNKER_X_HALF + 0.4, BUNKER_REAR_Y, BUNKER_REAR_Y + 0.8, C.FLOOR2_SLAB_Z[1], C.BEDROCK_BOT_Z, wall_m, 0.01),
        ("Env_Vault_RearWall", -BUNKER_X_HALF - 0.4, BUNKER_X_HALF + 0.4, BUNKER_REAR_Y, BUNKER_REAR_Y + 0.9, C.VAULT_FLOOR_Z, C.VAULT_AIR_Z[0], vault_m, 0.01),
        ("Env_Bunker_SideWall_L", -BUNKER_X_HALF - 0.75, -BUNKER_X_HALF, CUTAWAY_Y, BUNKER_REAR_Y + 0.8, C.VAULT_FLOOR_Z, C.BEDROCK_BOT_Z, wall_m, 0.02),
        ("Env_Bunker_SideWall_R", BUNKER_X_HALF, BUNKER_X_HALF + 0.75, CUTAWAY_Y, BUNKER_REAR_Y + 0.8, C.VAULT_FLOOR_Z, C.BEDROCK_BOT_Z, wall_m, 0.02),
        ("Env_Bedrock_Upper_L", -EARTH_X_HALF, -6.80, CUTAWAY_Y, 14.0, C.BEDROCK_BOT_Z, 0.02, rock_s, 0.02),
        ("Env_Bedrock_Upper_R", 6.80, EARTH_X_HALF, CUTAWAY_Y, 14.0, C.BEDROCK_BOT_Z, 0.02, rock_s, 0.02),
        ("Env_Bedrock_Deep_L", -EARTH_X_HALF, -BUNKER_X_HALF - 0.75, CUTAWAY_Y, 14.0, EARTH_BOT_Z, C.BEDROCK_BOT_Z, rock_d, 0.02),
        ("Env_Bedrock_Deep_R", BUNKER_X_HALF + 0.75, EARTH_X_HALF, CUTAWAY_Y, 14.0, EARTH_BOT_Z, C.BEDROCK_BOT_Z, rock_d, 0.02),
        ("Env_Bedrock_Bottom", -BUNKER_X_HALF - 0.8, BUNKER_X_HALF + 0.8, CUTAWAY_Y, 14.0, EARTH_BOT_Z, C.VAULT_FLOOR_Z - 1.2, rock_d, 0.02),
    )
    for spec in static_boxes:
        _make_box(col, *spec)

    vault_cols = [
        _make_box(col, f"Env_Vault_Col_{tag}_{cx:+.1f}", cx - 0.34, cx + 0.34, y0, y1, C.VAULT_FLOOR_Z, C.VAULT_AIR_Z[0], col_m, 0.025)
        for cx in (-3.80, 3.80) for tag, y0, y1 in (("F", 0.55, 1.25), ("B", 3.45, 4.15))
    ]
    for fi, (zt, zb) in enumerate((C.FLOOR1_AIR_Z, C.FLOOR2_AIR_Z), start=1):
        for cx in (-4.10, 4.10):
            _make_box(col, f"Env_F{fi}_Col_{cx:+.1f}", cx - 0.28, cx + 0.28, 0.65, 1.22, zb, zt, col_m, 0.02)
    for nm, dx, dy, dz in (("Env_Desk_F2", -2.15, 2.55, C.FLOOR2_AIR_Z[1]), ("Env_Desk_F3_L", -2.15, 2.25, C.VAULT_FLOOR_Z), ("Env_Desk_F3_R", 1.45, 1.82, C.VAULT_FLOOR_Z)):
        _make_box(col, nm, dx - 0.62, dx + 0.62, dy - 0.42, dy + 0.42, dz + 0.74, dz + 0.82, desk_m, 0.012)
        for lx in (-0.54, 0.54):
            _make_box(col, f"{nm}_Leg_{lx:+.1f}", dx + lx - 0.04, dx + lx + 0.04, dy - 0.36, dy + 0.36, dz, dz + 0.74, desk_m, 0.008)

    floor_slabs = {"apron_back": apron_back, "roof_slab": roof_slab, "bedrock_overburden": bedrock_ob, "floor1_slab": f1_slab, "floor2_slab": f2_slab, "vault_floor": vault_floor}
    rebar_grid = BH.build_static_rebar_grid(col, mats, cutaway_y=CUTAWAY_Y, borehole_r=BOREHOLE_R, bunker_x_half=BUNKER_X_HALF)
    plugs = BH.build_dynamic_borehole_plugs(col, mats, cutaway_y=CUTAWAY_Y, borehole_r=BOREHOLE_R, floor_slabs=floor_slabs)
    dyn_rebar = BH.build_dynamic_rebar_bridges_and_stubs(col, mats, rebar_grid, cutaway_y=CUTAWAY_Y, borehole_r=BOREHOLE_R)
    apron_joints = BH.build_roof_apron_joints(col, mats, cutaway_y=CUTAWAY_Y, borehole_r=BOREHOLE_R)

    return {
        "apron_back": apron_back, "apron_fore": apron_fore, "rebar_grid": rebar_grid,
        "borehole_plugs": plugs, "intact_rebar": dyn_rebar["intact_rebar"],
        "sheared_stubs": dyn_rebar["sheared_stubs"], "apron_joints": apron_joints,
        "floor_slabs": floor_slabs, "vault_columns": vault_cols,
    }


def _iter_tree(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack: cur = stack.pop(); out.append(cur); stack.extend(cur.children)
    return out

def _sanitize_glb(root: Any, *, keep_only: tuple[str, ...] = ()) -> None:
    for o in [o for o in _iter_tree(root) if o is not root and (o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE") or (keep_only and o.type == "MESH" and o.name not in keep_only))]:
        bpy.data.objects.remove(o, do_unlink=True)

def _override_tree_mat(root: Any, mat: Any) -> None:
    if mat is None: return
    for o in _iter_tree(root):
        if o.type == "MESH" and o.data is not None:
            if not o.data.materials: o.data.materials.append(mat)
            else:
                for i in range(len(o.data.materials)): o.data.materials[i] = mat

def _tune_caged_glass_only(root: Any, col: Any, bulb_mat: Any, add_inner_tube: bool = False) -> None:
    import bunker_mat_vfx as MV
    for o in _iter_tree(root):
        if o.type != "MESH" or o.data is None: continue
        for slot in o.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes and mat.node_tree): continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf or "Emission Strength" not in bsdf.inputs: continue
            m_in, c_in = bsdf.inputs.get("Metallic"), bsdf.inputs.get("Base Color")
            if m_in and m_in.is_linked and c_in and c_in.is_linked:
                non_met = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=m_in.links[0].from_socket, clamp=True)
                bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(c_in.links[0].from_socket, bw.inputs["Color"])
                glass = MV.math_n(nt, "MULTIPLY", non_met, MV.map_range(nt, bw.outputs["Val"], 0.56, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.30, 1.0)
                nt.links.new(MV.math_n(nt, "MULTIPLY", glass, v1=11.0), bsdf.inputs["Emission Strength"])
    if add_inner_tube and bulb_mat is not None:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.032, radius2=0.032, depth=0.76)
        rot = Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix().to_4x4()
        for v in bm.verts: v.co = (rot @ v.co) + Vector((0.0, 0.0, 0.17))
        _link_bm(col, f"{root.name}_TungstenTube", bm, bulb_mat, smooth=True).parent = root

def _dup_tree(col: Any, src: Any, name: str, loc: tuple[float, float, float], rz: float, sc: float) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.rotation_euler, dup.scale = Vector(loc), Euler((0.0, 0.0, math.radians(rz)), "XYZ"), (sc, sc, sc)
    col.objects.link(dup)
    def _cl(ps: Any, pd: Any) -> None:
        for ch in ps.children:
            c = ch.copy(); c.name, c.parent = f"{name}_{ch.name}", pd; col.objects.link(c); _cl(ch, c)
    _cl(src, dup)
    return dup

def _stage_glb(col: Any, filename: str, specs: tuple[tuple[str, float, float, float, float, float], ...], *, keep_only: tuple[str, ...] = (), on_base: Any = None) -> list[Any]:
    glb_path = ASSETS_DIR / filename
    if not glb_path.is_file() or not specs: return []
    n0, x0, y0, z0, rz0, sc0 = specs[0]
    base = cc0.import_3d_asset(glb_path, root_name=n0, collection=col, ground_z0=True)
    _sanitize_glb(base, keep_only=keep_only)
    if on_base is not None: on_base(base)
    base.location, base.rotation_euler, base.scale = Vector((x0, y0, z0)), Euler((0.0, 0.0, math.radians(rz0)), "XYZ"), (sc0, sc0, sc0)
    return [base] + [_dup_tree(col, base, nm, (px, py, pz), rz, sc) for nm, px, py, pz, rz, sc in specs[1:]]

def _stage_all_bunker_props(col: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    import bunker_borehole as BH
    f1z, f2z, f3z, bulb_m, lh = C.FLOOR1_AIR_Z[1], C.FLOOR2_AIR_Z[1], C.VAULT_FLOOR_Z, mats.get("caged_bulb_glass"), 0.7501
    boulders = tuple((f"Env_DesertBoulder_{i:02d}", bx, by, terrain_height(bx, by) - 0.38 - 0.08 * bsc, brz, bsc) for i, (bx, by, brz, bsc) in enumerate((
        (-9.2, 5.8, 24.0, 0.95), (8.8, 6.4, -36.0, 1.05), (-5.4, 9.6, 58.0, 1.15), (6.2, 11.4, -22.0, 1.25),
        (-12.5, 13.8, 105.0, 1.45), (12.0, 15.2, -68.0, 1.50), (-2.8, 17.5, 40.0, 1.35), (3.4, 21.0, -95.0, 1.65),
    ), start=1))
    cl_specs = (
        ("Env_CagedLight_F1_L", -2.25, 1.85, C.FLOOR1_AIR_Z[0] - lh * 0.78, 0.0, 0.78), ("Env_CagedLight_F1_R", 2.25, 1.85, C.FLOOR1_AIR_Z[0] - lh * 0.78, 0.0, 0.78),
        ("Env_CagedLight_F2_L", -2.25, 1.85, C.FLOOR2_AIR_Z[0] - lh * 0.78, 0.0, 0.78), ("Env_CagedLight_F2_R", 2.25, 1.85, C.FLOOR2_AIR_Z[0] - lh * 0.78, 0.0, 0.78),
        ("Env_CagedLight_F3_L", -2.55, 2.15, C.VAULT_AIR_Z[0] - lh * 0.86, 0.0, 0.86), ("Env_CagedLight_F3_R", 2.05, 1.95, C.VAULT_AIR_Z[0] - lh * 0.86, 0.0, 0.86),
    )
    props = {
        "boulders": _stage_glb(col, "desert_boulder.glb", boulders),
        "blast_doors": _stage_glb(col, "bunker_blast_door.glb", (("Env_BlastDoor_F1", -2.90, 4.22, f1z, 0.0, 0.96), ("Env_BlastDoor_F2", 2.90, 4.22, f2z, 0.0, 0.96), ("Env_BlastDoor_F3", -4.78, 4.26, f3z, 0.0, 0.92))),
        "server_racks": _stage_glb(col, "bunker_server_rack.glb", (("Env_ServerRack_Vault_R", 1.32, 3.82, f3z, -6.0, 0.72), ("Env_ServerRack_Vault_L", -1.72, 3.55, f3z, 0.0, 0.80))),
        "command_consoles": _stage_glb(col, "bunker_command_console.glb", (("Env_Console_F2", -2.15, 2.55, f2z + 0.82, 0.0, 1.28), ("Env_Console_F3_L", -2.15, 2.25, f3z + 0.82, 14.0, 1.35), ("Env_Console_F3_R", 1.45, 1.82, f3z + 0.82, -6.0, 1.32))),
        "elec_panels": _stage_glb(col, "bunker_elec_panel.glb", (("Env_ElecPanel_F1", 3.35, 4.24, f1z, 0.0, 1.00), ("Env_ElecPanel_F2", -3.65, 4.24, f2z, 0.0, 1.00), ("Env_ElecPanel_F3", 4.65, 4.24, f3z, 0.0, 1.08))),
        "caged_lights": _stage_glb(col, "bunker_caged_light.glb", cl_specs, on_base=lambda r: _tune_caged_glass_only(r, col, bulb_m, add_inner_tube=True)),
        "wall_sconces": _stage_glb(col, "bunker_wall_sconce.glb", (("Env_WallSconce_F1", -1.75, 4.30, f1z + 2.05, 0.0, 0.90), ("Env_WallSconce_F2", 1.75, 4.30, f2z + 2.05, 0.0, 0.90), ("Env_WallSconce_F3_L", -3.35, 4.30, f3z + 2.75, 0.0, 1.00), ("Env_WallSconce_F3_R", 4.00, 4.30, f3z + 2.75, 0.0, 1.00)), keep_only=("industrial_caged_sconce_c",), on_base=lambda r: _tune_caged_glass_only(r, col, bulb_m, add_inner_tube=False)),
        "pipes": BH.build_industrial_conduits(col, mats, bunker_x_half=BUNKER_X_HALF, rear_y=BUNKER_REAR_Y),
        "ammo_crates": _stage_glb(col, "bunker_ammo_crate.glb", (("Env_AmmoCrate_F1_A", 2.45, 2.95, f1z, 18.0, 2.80), ("Env_AmmoCrate_F1_B", 2.78, 3.05, f1z, -12.0, 2.60), ("Env_AmmoCrate_F2_A", -2.95, 2.90, f2z, 26.0, 2.80), ("Env_AmmoCrate_F3_A", 2.80, 2.55, f3z, -24.0, 2.85), ("Env_AmmoCrate_F3_B", -4.60, 2.35, f3z, 18.0, 3.00))),
        "rubble_piles": _stage_glb(col, "concrete_rubble_pile.glb", (("Env_Roof_Rubble_R", 5.20, 3.10, C.SURFACE_Z - 0.02, 35.0, 1.65), ("Env_Roof_Rubble_L", -5.80, 3.40, C.SURFACE_Z - 0.02, -48.0, 1.80), ("Env_Vault_Collapse_Rubble", -0.35, 2.35, f3z, 18.0, 1.95))),
    }
    if len(props["rubble_piles"]) >= 3:
        _override_tree_mat(props["rubble_piles"][2], mats.get("charred_rubble"))
        _keyframe_vis(props["rubble_piles"][2], ((1, True), (1779, True), (1780, False)))
    return props

def _make_light(col: Any, name: str, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], *, size: float = 1.0, visible_glossy: bool = False, spread_deg: float = 112.0) -> Any:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "SUN": ld.angle = math.radians(0.85)
    else:
        ld.shape, ld.size = "DISK", float(size)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    if hasattr(obj, "visible_glossy"): obj.visible_glossy = bool(visible_glossy)
    col.objects.link(obj)
    return obj


def _build_lighting(col: Any, gbu_root: Any = None) -> dict[str, Any]:
    """Desert sun + glossy subterranean cutaway/tungsten practicals + flanking strata lift + bomb-tracking rim lights."""
    specs = (
        ("sun", "Light_Desert_Sun", "SUN", (0.0, 0.0, 20.0), (0.38, 0.64, 19.34), 5.4, (1.0, 0.94, 0.84), 1.0, True, 108.0),
        ("surface_fill", "Light_Surface_Fill", "AREA", (-4.5, -9.5, 6.2), (0.0, 0.0, 0.5), 140.0, (0.94, 0.96, 1.0), 4.0, False, 118.0),
        ("cutaway_fill", "Light_Cutaway_StrataFill", "AREA", (-1.5, -8.5, -3.5), (0.0, 0.2, -3.5), 260.0, (0.84, 0.90, 0.98), 6.0, True, 126.0),
        ("geo_fill_mid", "Light_GeoCutaway_MidFill", "AREA", (-1.2, -15.5, -12.0), (0.0, 0.8, -12.0), 4400.0, (0.78, 0.85, 0.94), 15.0, False, 136.0),
        ("geo_fill_deep", "Light_GeoCutaway_DeepFill", "AREA", (1.2, -17.5, -21.0), (0.0, 0.8, -20.5), 5800.0, (0.78, 0.84, 0.92), 18.0, False, 142.0),
        ("geo_flank_l", "Light_GeoBedrock_FlankL", "AREA", (-11.5, -13.5, -13.5), (-9.5, 0.2, -13.5), 2600.0, (0.82, 0.86, 0.92), 10.0, False, 130.0),
        ("geo_flank_r", "Light_GeoBedrock_FlankR", "AREA", (11.5, -13.5, -13.5), (9.5, 0.2, -13.5), 2600.0, (0.82, 0.86, 0.92), 10.0, False, 130.0),
        ("f1_wall_wash", "Light_F1_RearWallWash", "AREA", (0.0, 0.65, -7.25), (0.0, 4.5, -7.75), 340.0, (0.90, 0.93, 0.98), 4.6, True, 130.0),
        ("f2_wall_wash", "Light_F2_RearWallWash", "AREA", (0.0, 0.65, -11.25), (0.0, 4.5, -11.75), 360.0, (0.90, 0.93, 0.98), 4.6, True, 130.0),
        ("f3_wall_wash", "Light_F3_RearWallWash", "AREA", (0.0, 0.65, -15.65), (0.0, 4.5, -16.55), 520.0, (0.86, 0.92, 1.0), 5.6, True, 130.0),
        ("f3_console_cool", "Light_F3_ServerTelemetry", "AREA", (0.0, 2.40, -16.8), (0.0, 0.5, -16.4), 135.0, (0.48, 0.82, 1.0), 2.20, True, 118.0),
    ) + tuple(
        (f"f{fi}_tungsten_{sd.lower()}", f"Light_F{fi}_Tungsten_{sd}", "AREA", (sx, ly, lz), (sx, ly + 0.35, tz), en, (1.0, 0.77, 0.46), sz, True, 122.0)
        for fi, ly, lz, tz, en, sz in ((1, 1.85, -6.92, -9.1, 250.0, 1.15), (2, 1.85, -10.92, -13.1, 270.0, 1.15), (3, 2.10, -14.95, -18.5, 350.0, 1.45))
        for sd, sx in (("L", -2.25), ("R", 2.25))
    )
    lights = {k: _make_light(col, nm, lt, loc, tgt, en, rgb, size=sz, visible_glossy=vg, spread_deg=sp) for k, nm, lt, loc, tgt, en, rgb, sz, vg, sp in specs}
    rim_specs = (
        ("gbu_spec_rim", "Light_GBU_SpecAccent", (1.35, -1.65, 2.35), (0.0, 0.0, 1.55), 145.0, (1.0, 0.95, 0.88), 0.55, 86.0),
        ("gbu_spec_rim_l", "Light_GBU_SpecRim_L", (-1.45, -1.50, 1.05), (0.0, 0.0, 1.35), 115.0, (0.82, 0.92, 1.0), 0.55, 88.0),
    )
    f_det = int(C.EV["vault_detonation"])
    for key, nm, loc, tgt, en, rgb, sz, sp in rim_specs:
        l_obj = _make_light(col, nm, "AREA", loc, tgt, en, rgb, size=sz, visible_glossy=True, spread_deg=sp)
        if gbu_root is not None:
            l_obj.parent = gbu_root
        for fi, e_val in ((1, 0.0), (210, 0.0), (211, en), (f_det + 2, en), (f_det + 5, 0.0)):
            l_obj.data.energy = e_val; l_obj.data.keyframe_insert("energy", frame=fi)
        lights[key] = l_obj
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble seamless Mode C Desert -> Mode D Subterranean 3-Floor Bunker Cutaway & all prop groups."""
    gbu_root = (local_roots or {}).get("gbu28")
    world, (t_main, t_fore), structure = _setup_world(), _build_desert_terrain(col, mats), _build_bunker_structure(col, mats)
    props, lights = _stage_all_bunker_props(col, mats), _build_lighting(col, gbu_root=gbu_root)
    print(f"[Env] Mode C Desert -> Mode D 3-Floor Bunker Cutaway ready: 4K kloofendal HDRI + {len(structure['borehole_plugs'])} flush plugs + {len(lights)} lights + {sum(len(v) for v in props.values())} props", flush=True)
    return {"world": world, "terrain": t_main, "terrain_fore": t_fore, "structure": structure, "props": props, "lights": lights, "anchors": ENV_ANCHORS}
