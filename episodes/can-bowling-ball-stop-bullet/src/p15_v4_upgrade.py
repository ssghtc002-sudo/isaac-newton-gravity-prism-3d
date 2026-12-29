"""p15_v4_upgrade.py — S3-15 Bowling Ball V4.2 Upgrade: Anti-Spoiler Scoreboard, Resin Shards, Asymmetric Pins & Clean Beat 6C (<= 350L)."""
from __future__ import annotations
import json, math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, goyal_hero_rig_facs as hero_facs, mpfb_characters as mc  # noqa: E402
import p15_v4_shaders as V4SH, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
_MANIFEST_FALLBACK = {"bowling_pin": "08463ec6-36f6-4f33-8758-89a5ef47daa7", "bowling_ball": "f6cb7d11-86d2-4ce7-8eb3-802933461517", "bowling_ball_return": "0c835f9e-6c96-44ad-9433-1e4c7bf416cc"}
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
def _load_manifest_id(key: str) -> str:
    for mp in (_REPO_ROOT / "assets" / "v4_asset_manifest.json", Path("/opt/newton_repo/assets/v4_asset_manifest.json")):
        if mp.is_file():
            try:
                if (pid := str(json.loads(mp.read_text(encoding="utf-8")).get("props", {}).get(key, {}).get("id", "")).strip()): return pid
            except Exception: pass
    return _MANIFEST_FALLBACK[key]
def _hide_perm(obj: Any) -> None:
    if obj is None: return
    for o in [obj, *getattr(obj, "children_recursive", ())]: o.animation_data_clear(); o.hide_render = o.hide_viewport = True
def _set_mblur(obj: Any, on: bool = True) -> None:
    if obj is not None and hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = bool(on)
def _make_uv_quad(name: str, hw: float, hh: float, mat: Any, col: Any, parent: Any = None) -> Any:
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new(p) for p in ((-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh))]); f.smooth = False
    for lp, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uvl].uv = uv
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.parent, ob.visible_glossy = parent, False; col.objects.link(ob); return ob

def _load_merged_bk_mesh(key: str, mesh_name: str, target_dim: float, col: Any, z_com_frac: float | None = None, mats: list[Any] | None = None, pin_bands: bool = False) -> bpy.types.Mesh:
    root = cc0_assets.load_blendkit_model(_load_manifest_id(key), root_name=f"_V4Tmp_{key}", collection=col, target_max_dim_m=target_dim, ground_z0=(z_com_frac is not None))
    bpy.context.view_layer.update(); bm = bmesh.new()
    for m in (o for o in root.children_recursive if o.type == "MESH" and o.data and o.data.vertices):
        tmp = bmesh.new(); tmp.from_mesh(m.data); tmp.transform(m.matrix_world)
        me_t = bpy.data.meshes.new("_v4_mt"); tmp.to_mesh(me_t); tmp.free(); bm.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    for o in [root, *list(root.children_recursive)]: bpy.data.objects.remove(o, do_unlink=True)
    xs, ys, zs = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts], [v.co.z for v in bm.verts]
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    if z_com_frac is not None:
        z0, dz = min(zs), max(1e-5, max(zs) - min(zs)); sc, z_com = target_dim / dz, z_com_frac * target_dim
        for v in bm.verts: v.co = Vector(((v.co.x - cx) * sc, (v.co.y - cy) * sc, (v.co.z - z0) * sc - z_com))
    else:
        cz, z_com = 0.5 * (min(zs) + max(zs)), 0.0
        sc = target_dim / max(1e-5, max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
        for v in bm.verts: v.co = Vector(((v.co.x - cx) * sc, (v.co.y - cy) * sc, (v.co.z - cz) * sc))
    for f in bm.faces:
        f.smooth = True
        if pin_bands:
            fz = f.calc_center_median().z + z_com
            f.material_index = 1 if ((0.240 <= fz <= 0.256) or (0.264 <= fz <= 0.280)) else 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(mesh_name)
    for m in (mats or ()): me.materials.append(m)  # Blender 5.3: append BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update(); me["v4_z_com"] = z_com; return me

def _ground_weapons(scene: Any, wep: dict[str, Any], C: Any, col: Any) -> dict[str, Any]:
    """Ground Shot-1 Glock on CNC Ransom-Rest & bolt ballistic baseplate + connected gussets to Shot-2 M4 rest."""
    tf, glock_root = int(C.TOTAL_FRAMES), (wep.get("glock_root") or bpy.data.objects.get("GOYAL_ZEV_GLOCK_Root"))
    _hide_perm(wep.get("glock_rest") or bpy.data.objects.get("Prop_P15_GlockRest"))
    gun_res = V4GUN.auto_ground_episode_gun(scene, glock_root, fire_frames=[int(C.EV["shot1_fire"])], mode="hands", glove_style="tactical_black", table_z=float(C.Z_FLOOR), hide_after_frame=558) if glock_root else {}
    r_rest, base_plate = (wep.get("rifle_rest") or bpy.data.objects.get("Prop_P15_RifleRest")), None
    if r_rest is not None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.012)) @ Matrix.Diagonal((0.38, 0.48, 0.024, 1.0)))
        for bx in (-0.15, 0.15):
            for by in (-0.19, 0.19): bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.010, radius2=0.009, depth=0.014, matrix=Matrix.Translation((bx, by, 0.030)))
        for p0, p1 in ((Vector((0.0, 0.0, 0.77)), Vector((0.0, -0.135, 0.955))), (Vector((0.0, 0.0, 0.77)), Vector((0.0, 0.135, 0.955)))):
            dv = p1 - p0
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.012, radius2=0.011, depth=dv.length, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
        for f in list(bm.faces): f.smooth = f.calc_area() < 0.0005
        me = bpy.data.meshes.new("Mesh_V4_RifleBasePlate")
        if r_rest.data and len(r_rest.data.materials): me.materials.append(r_rest.data.materials[0])
        bm.normal_update(); bm.to_mesh(me); bm.free()
        base_plate = bpy.data.objects.new("V4_RifleRest_BasePlate", me); base_plate.location = Vector((r_rest.location.x, r_rest.location.y, 0.0)); col.objects.link(base_plate)
        SA.keyframe_visibility(base_plate, [(559, tf)], total_frames=tf)
    return {"glock_hands": len(gun_res.get("meshes", ())), "rifle_base": base_plate.name if base_plate else ""}

def _upgrade_scoreboard_and_alley_props(env: dict[str, Any], props: dict[str, Any], C: Any, col: Any) -> dict[str, Any]:
    """Mount anti-spoiler 2K scoreboard (OFF < f1305 / ON >= f1305), dark pit curtain & BlendKit neighbor pins/balls."""
    tf, f_on = int(C.TOTAL_FRAMES), int(V4SH.SCOREBOARD_ON_F)
    sb_mat, st_mat = V4SH.build_scoreboard_materials(C)
    env_mats = env.get("materials") or {}
    steel_mat = env_mats.get("steel") or bpy.data.materials.get("Mat_P15_AlleySteel")
    neon_mat = env_mats.get("neon_magenta") or bpy.data.materials.get("Mat_P15_NeonMagenta")
    _hide_perm(bpy.data.objects.get("Env_P15_MaskingBadge"))
    hw, hh, bm_f = 0.66, 0.56, bmesh.new()
    bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((0.0, 0.032, 0.0)) @ Matrix.Diagonal((hw * 2.0 + 0.07, 0.060, hh * 2.0 + 0.07, 1.0)))
    bmesh.ops.bevel(bm_f, geom=list(bm_f.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
    for f in list(bm_f.faces): f.smooth = False
    me_f = bpy.data.meshes.new("Mesh_V4_ScoreboardFrame")
    if steel_mat: me_f.materials.append(steel_mat)
    bm_f.normal_update(); bm_f.to_mesh(me_f); bm_f.free()
    sb_frame = bpy.data.objects.new("V4_HeroScoreboard_Frame", me_f); sb_frame.location, sb_frame.rotation_euler = Vector((0.0, 8.54, 1.56)), Euler((math.radians(-3.5), 0.0, 0.0), "XYZ"); col.objects.link(sb_frame)
    sb_screen = _make_uv_quad("V4_HeroScoreboard_Screen", hw, hh, sb_mat, col, sb_frame)
    sb_standby = _make_uv_quad("V4_HeroScoreboard_Standby", hw, hh, st_mat, col, sb_frame)
    SA.keyframe_visibility(sb_standby, [(1, f_on - 1)], total_frames=tf)
    SA.keyframe_visibility(sb_screen, [(f_on, tf)], total_frames=tf)
    if neon_mat:
        bm_t = bmesh.new()
        for zz in (hh + 0.025, -hh - 0.025): bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Translation((0.0, 0.002, zz)) @ Matrix.Diagonal((hw * 2.0 + 0.06, 0.012, 0.012, 1.0)))
        me_t = bpy.data.meshes.new("Mesh_V4_ScoreboardTrim"); me_t.materials.append(neon_mat); bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free()
        sb_trim = bpy.data.objects.new("V4_HeroScoreboard_Trim", me_t); sb_trim.parent = sb_frame; col.objects.link(sb_trim)
    for i in range(4):
        if (scr := bpy.data.objects.get(f"Env_P15_ScoreMon{i}_Screen")) is None or scr.type != "MESH": continue
        pts = [scr.matrix_world @ Vector(c) for c in scr.bound_box]
        mhw, mhh = 0.5 * (max(p.x for p in pts) - min(p.x for p in pts)), 0.5 * (max(p.z for p in pts) - min(p.z for p in pts))
        mloc = Vector((0.5 * (min(p.x for p in pts) + max(p.x for p in pts)), min(p.y for p in pts) - 0.002, 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))))
        mo_st, mo = _make_uv_quad(f"V4_SideMon_{i}_Standby", mhw, mhh, st_mat, col), _make_uv_quad(f"V4_SideMon_{i}", mhw, mhh, sb_mat, col)
        mo_st.location = mo.location = mloc; SA.keyframe_visibility(mo_st, [(1, f_on - 1)], total_frames=tf); SA.keyframe_visibility(mo, [(f_on, tf)], total_frames=tf); _hide_perm(scr)
    pit_bar = V4SH.upgrade_pit_and_curtain(col)
    pmats = props.get("materials") or {"pin_white": bpy.data.materials.get("Mat_P15_PinWhite"), "pin_red": bpy.data.materials.get("Mat_P15_PinRed")}
    pin_mesh = _load_merged_bk_mesh("bowling_pin", "Mesh_V4_RegulationPin", float(C.PIN_HEIGHT), col, z_com_frac=0.44, mats=[pmats["pin_white"], pmats["pin_red"]], pin_bands=True)
    z_com, bg_pins = float(pin_mesh.get("v4_z_com", 0.44 * float(C.PIN_HEIGHT))), []
    for lane_x, tag in ((-1.76, "L"), (1.76, "R")):
        for idx, (dx, dy) in enumerate(((0.0, -0.45), (-0.15, -0.18), (0.15, -0.18), (-0.30, 0.09), (0.0, 0.09), (0.30, 0.09))):
            po = bpy.data.objects.new(f"V4_BgPin_{tag}_{idx:02d}", pin_mesh); po.location = Vector((lane_x + dx, float(C.Y_PIN_DECK) + dy, z_com)); col.objects.link(po); bg_pins.append(po)
    ball_mesh, house_balls = _load_merged_bk_mesh("bowling_ball", "Mesh_V4_HouseBall", 0.216, col), []
    ball_cols = ((0.55, 0.03, 0.04, 1.0), (0.02, 0.36, 0.16, 1.0), (0.72, 0.38, 0.02, 1.0), (0.28, 0.04, 0.48, 1.0), (0.02, 0.24, 0.42, 1.0), (0.58, 0.08, 0.28, 1.0))
    for si, nm in enumerate(("Env_P15_BallReturnLeft", "Env_P15_BallReturnRight")):
        if (br := bpy.data.objects.get(nm)) is None: continue
        pts = [o.matrix_world @ Vector(c) for o in br.children_recursive if o.type == "MESH" for c in o.bound_box]
        rx, rz = (0.5 * (min(p.x for p in pts) + max(p.x for p in pts)) if pts else (-1.48 if si == 0 else 1.48)), ((max(p.z for p in pts) - 0.16) if pts else 0.52)
        for k in range(3):
            bm_mat = bpy.data.materials.new(f"Mat_V4_HouseBall_{si}_{k}"); bm_mat.use_nodes = True
            bs = next(n for n in bm_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = ball_cols[si * 3 + k], 0.09, 0.18
            if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value, bs.inputs["Coat Roughness"].default_value = 0.95, 0.04
            me_b = ball_mesh.copy(); me_b.materials.append(bm_mat)
            bo = bpy.data.objects.new(f"V4_HouseBall_{si}_{k}", me_b); bo.location = Vector((rx, 2.70 + k * 0.24, rz + 0.108)); bo.rotation_euler = Euler((0.4 * k, 0.7 * si, 1.1 * k), "XYZ"); col.objects.link(bo); house_balls.append(bo)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return {"scoreboard": sb_screen.name, "pit_bar": pit_bar, "pin_mesh": pin_mesh, "bg_pins": len(bg_pins), "house_balls": len(house_balls)}

def _setup_v4_physics_and_vfx(scene: Any, props: dict[str, Any], pin_mesh: bpy.types.Mesh, C: Any, col: Any) -> dict[str, Any]:
    """Real Bullet RigidBody: cleave-seam Voronoi chips (zero double-volume), gutter-aware floors, grounded shard audit & clean 7-10 pins."""
    tf, f_exp, f_land, f_pin = int(C.TOTAL_FRAMES), int(C.EV["ball_explode"]), int(C.EV["halves_land"]), int(C.EV["pins_hit"])
    for nm, fric, rest in (("Env_P15_OiledMapleLane", 0.18, 0.24), ("Env_P15_DeckLeft", 0.45, 0.20), ("Env_P15_DeckRight", 0.45, 0.20), ("Env_P15_KickbackL", 0.42, 0.28), ("Env_P15_KickbackR", 0.42, 0.28), ("Env_P15_SweepCurtain", 0.65, 0.08), ("Env_P15_WallRearPit", 0.70, 0.08)):
        if (rb := V4PHYS.ensure_passive_collider(bpy.data.objects.get(nm), friction=fric, restitution=rest, shape="MESH")) is not None: rb.collision_collections = tuple(i in (0, 1) for i in range(20))
    colliders = (
        ("V4_PhysLaneFloor", (0.0, 3.10, -0.05), (1.054, 13.60, 0.10), 0.18, 0.24), ("V4_PhysGutterL", (-0.644, 3.10, -0.145), (0.235, 13.60, 0.10), 0.42, 0.14),
        ("V4_PhysGutterR", (0.644, 3.10, -0.145), (0.235, 13.60, 0.10), 0.42, 0.14), ("V4_PhysDeckL", (-1.58, 3.10, -0.05), (1.64, 13.60, 0.10), 0.45, 0.20),
        ("V4_PhysDeckR", (1.58, 3.10, -0.05), (1.64, 13.60, 0.10), 0.45, 0.20), ("V4_PhysKickL", (-0.82, 8.55, 0.55), (0.08, 2.20, 1.10), 0.42, 0.28),
        ("V4_PhysKickR", (0.82, 8.55, 0.55), (0.08, 2.20, 1.10), 0.42, 0.28), ("V4_PhysPitWall", (0.0, 9.30, 0.55), (2.20, 0.10, 1.10), 0.65, 0.08),
    )
    for c_nm, c_loc, c_dim, fric, rest in colliders:
        bm_c = bmesh.new(); bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Diagonal((*c_dim, 1.0))); me_c = bpy.data.meshes.new(f"Mesh_{c_nm}"); bm_c.to_mesh(me_c); bm_c.free()
        co = bpy.data.objects.new(c_nm, me_c); co.location, co.hide_render, co.display_type = Vector(c_loc), True, "WIRE"; col.objects.link(co)
        if (rb_c := V4PHYS.ensure_passive_collider(co, friction=fric, restitution=rest, shape="BOX")) is not None: rb_c.collision_collections = tuple(i in (0, 1) for i in range(20))
    for ob in [*(props.get("cleave_chunks") or ()), props.get("pin_7"), props.get("pin_10")]: _hide_perm(ob)
    pmats = props.get("materials") or {}; cov_mat, resin_inner = (pmats.get("coverstock") or bpy.data.materials.get("Mat_P15_Coverstock")), V4SH.build_shard_resin_inner_mat()
    bm_src = bmesh.new(); bmesh.ops.create_icosphere(bm_src, subdivisions=2, radius=float(C.BALL_RAD) * 0.90)
    bmesh.ops.scale(bm_src, vec=(0.18, 0.96, 0.96), verts=list(bm_src.verts))  # Thin central cleave-seam spall belt (ZERO duplicate full-ball volume!)
    for f in bm_src.faces: f.smooth = True
    me_src = bpy.data.meshes.new("_V4_ShatterBallSrcMesh"); (me_src.materials.append(cov_mat) if cov_mat else None); bm_src.normal_update(); bm_src.to_mesh(me_src); bm_src.free()
    src_obj = bpy.data.objects.new("_V4_ShatterBallSrc", me_src); src_obj.location = Vector(C.BALL_CENTER_WORLD); col.objects.link(src_obj); bpy.context.view_layer.update()
    shards = V4PHYS.spawn_voronoi_impact_burst(src_obj, (0.0, float(C.Y_BALL_FRONT), float(C.Z_LINE)), (0.0, 1.0, 0.16), f_exp, shard_count=18, speed=3.8, spread=0.78, inner_mat=resin_inner, bevel_width=0.0009, mass=0.055, seed=15, col=col, hide_original=False)
    bpy.data.objects.remove(src_obj, do_unlink=True); bpy.data.meshes.remove(me_src, do_unlink=True)
    for sh in shards:
        if sh.data and len(sh.data.materials) >= 2: sh.data.materials[0], sh.data.materials[1] = cov_mat, resin_inner
        _set_mblur(sh, True)
        if sh.rigid_body is not None: sh.rigid_body.collision_collections = tuple(i == 0 for i in range(20))
    plumes = [
        V4PHYS.spawn_volumetric_smoke_plume("V4_ResinExplosionPlume", C.BALL_CENTER_WORLD, (0.0, 1.0, 0.24), f_exp, f_exp + 20, f_exp + 106, scale_end=0.58, color=(0.56, 0.72, 0.92), density=3.0, emission_hot=4.2, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_HalfSmoke_L", C.ball_half_pos_at(-1, f_land), (-0.15, 0.9, 0.35), f_land, f_land + 28, f_pin + 12, scale_end=0.34, color=(0.50, 0.78, 0.96), density=2.1, emission_hot=0.0, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_HalfSmoke_R", C.ball_half_pos_at(1, f_land), (0.15, 0.9, 0.35), f_land, f_land + 28, f_pin + 12, scale_end=0.34, color=(0.92, 0.56, 0.78), density=2.1, emission_hot=0.0, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_PinBurstSmoke_L", (C.PIN7_POS[0], C.Y_PIN_DECK, 0.16), (-0.4, 0.8, 0.5), 1305, 1319, 1357, scale_end=0.36, color=(0.88, 0.80, 0.68), density=2.4, emission_hot=0.0, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_PinBurstSmoke_R", (C.PIN10_POS[0], C.Y_PIN_DECK, 0.16), (0.4, 0.8, 0.5), 1306, 1320, 1358, scale_end=0.36, color=(0.88, 0.80, 0.68), density=2.4, emission_hot=0.0, col=col),
    ]
    for h_obj in (props.get("ball_half_l"), props.get("ball_half_r")):
        if h_obj is not None:
            rb_h = V4PHYS._safe_add_rb(h_obj, "ACTIVE", mass=3.4, shape="CONVEX_HULL", friction=0.18, restitution=0.62, margin=0.002, col=col)
            rb_h.kinematic, rb_h.collision_collections = True, tuple(i == 1 for i in range(20))
    z_com, rb_pins = float(pin_mesh.get("v4_z_com", 0.44 * float(C.PIN_HEIGHT))), []
    for p_name, pos0, f_kin, vel, ang_v in (("V4_Pin_7", C.PIN7_POS, 1305, Vector((-1.12, 1.75, 1.95)), Vector((-14.0, 12.0, -18.0))), ("V4_Pin_10", C.PIN10_POS, 1306, Vector((1.22, 1.92, 2.08)), Vector((-14.8, -16.0, 18.5)))):
        po = bpy.data.objects.new(p_name, pin_mesh); _set_mblur(po, True); col.objects.link(po)
        rb_p = V4PHYS._safe_add_rb(po, "ACTIVE", mass=0.85, shape="CONVEX_HULL", friction=0.36, restitution=0.20, margin=0.0015, kin_until=f_kin, col=col)
        rb_p.linear_damping, rb_p.angular_damping, rb_p.collision_collections = 0.04, 0.04, tuple(i in (0, 1) for i in range(20))
        V4PHYS._apply_kinematic_launch(po, Vector((float(pos0[0]), float(pos0[1]), z_com)), Euler((0.0, 0.0, 0.0), "XYZ"), vel, ang_v, f_kin, float(C.FPS))
        SA.keyframe_visibility(po, [(1, 1368)], total_frames=tf)  # Hide cleanly before Beat 6C (ZERO stray ceiling pin at f1380!)
        rb_pins.append(po)
    keep_c = {"P15_Alley_Env", "P15_Ball_And_Pins", col.name}
    mods_sv = [(m, True) for o in bpy.data.objects if o.rigid_body is None for m in o.modifiers if m.show_viewport]
    unlinked = [c for c in list(scene.collection.children) if c.name not in keep_c]
    try:
        for m, _ in mods_sv: m.show_viewport = False
        for c in unlinked: scene.collection.children.unlink(c)
        V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
        bad_sh: set[Any] = set()
        for af in tuple(f for f in (1220, 1260, 1290, 1314, 1350) if f <= tf):
            scene.frame_set(af); bpy.context.view_layer.update()
            for sh in shards:
                if sh in bad_sh or not sh.data or not sh.data.vertices: continue
                pts = [sh.matrix_world @ v.co for v in sh.data.vertices]
                xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
                zmin, zmax, cx = min(zs), max(zs), 0.5 * (min(xs) + max(xs))
                dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), zmax - zmin
                if zmin > 0.014 or (abs(cx) > 0.49 and zmin > -0.055) or (dz > 0.034 and dz > 1.35 * min(dx, dy)): bad_sh.add(sh)
        for sh in bad_sh: SA.keyframe_visibility(sh, [(f_exp, 1205)], total_frames=tf)
    finally:
        for c in unlinked: scene.collection.children.link(c)
        for m, sv in mods_sv: m.show_viewport = sv
    return {"voronoi_shards": len(shards), "shards_pruned": len(bad_sh), "smoke_plumes": len(plumes), "rb_pins": [p.name for p in rb_pins]}

def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    qn = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn; pb.keyframe_insert("rotation_quaternion", frame=int(f))

def _apply_victory_fist(rig: Any, side: str, f: int, relaxed: bool = False) -> None:
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    f_specs = ((2, 16.0, 1.0), (3, 21.0, 0.0), (4, 25.0, -1.0), (5, 29.0, -2.0)) if relaxed else ((2, 76.0, 0.0), (3, 82.0, 0.0), (4, 86.0, 0.0), (5, 90.0, 0.0))
    for f_idx, deg, z_sp in f_specs:
        for seg, mult in ((1, 0.82), (2, 0.96 if relaxed else 1.05), (3, 0.58 if relaxed else 0.72)):
            if (pb := rig.pose.bones.get(f"finger{f_idx}-{seg}.{s}")) is not None: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg * mult), 0.0, math.radians(z_sp * sgn if seg == 1 else 0.0)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, deg in (((1, 12.0), (2, 15.0), (3, 10.0)) if relaxed else ((1, 34.0), (2, 54.0), (3, 46.0))):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg), 0.0, 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))

def _retract_tongue(tongue: Any) -> None:
    if tongue is None or tongue.type != "MESH" or not tongue.data or tongue.get("_v4_retracted"): return
    co = np.empty(len(tongue.data.vertices) * 3, dtype=np.float32); tongue.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ctr = co.mean(axis=0); co = ctr + (co - ctr) * np.array((0.86, 0.85, 0.78), dtype=np.float32) + np.array((0.0, 0.016, -0.014), dtype=np.float32)
    tongue.data.vertices.foreach_set("co", co.ravel()); tongue.data.update(); tongue["_v4_retracted"] = True

def _upgrade_beat6c_celebration(rig: Any, body: Any, base_pos: tuple[float, float, float], C: Any) -> int:
    """Beat 6C (1369..1440): double-take -> clear-eye fist-pump -> somatic blink -> relaxed lowered hips stance at f1440."""
    tf = int(C.TOTAL_FRAMES)
    for target in (rig, getattr(body.data, "shape_keys", None)):
        ad = getattr(target, "animation_data", None)
        if ad and ad.action:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                if fc.data_path.startswith("hide_"): continue
                for idx in reversed([i for i, k in enumerate(fc.keyframe_points) if k.co.x >= 1369.0]): fc.keyframe_points.remove(fc.keyframe_points[idx], fast=True)
                fc.update()
    f_gasp = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.68, "FACS_BrowUp_Outer": 0.54, "FACS_JawOpen_Gasp": 0.34, "FACS_NostrilFlare": 0.30, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_Blink_Both": 0.0}
    f_grin1 = {"FACS_Smile_Big": 0.66, "FACS_Smirk_Cheeky": 0.22, "FACS_LipPart_Teeth": 0.10, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.30, "FACS_BrowUp_Outer": 0.40, "FACS_NostrilFlare": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_Blink_Both": 0.0}
    f_grin2 = {**f_grin1, "FACS_Smile_Big": 0.72, "FACS_LipPart_Teeth": 0.12, "FACS_BrowUp_Outer": 0.46}
    f_smug = {"FACS_Smile_Big": 0.32, "FACS_Smirk_Cheeky": 0.60, "FACS_LipPart_Teeth": 0.04, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_BrowUp_Inner": 0.10, "FACS_BrowUp_Outer": 0.44, "FACS_NostrilFlare": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_Blink_Both": 0.0}
    # (fr, facs, jaw, spine, head, eye_p, eye_y, lid_up, rdz, (wx,wy,wz,ey,ez,cy), (wx,wy,wz,ey,ez,cy), is_fist)
    keys = (
        (1369, f_gasp, 3.8, (-2.2, 0.0, 1.2), (-1.4, -1.0, 3.6), 0.6, 3.2, -2.2, 0.000, (0.208, 1.005, 1.24, 1.06, 1.09, 4.5), (-0.198, 1.005, 1.22, 1.06, 1.08, 4.0), False),
        (1380, f_grin1, 2.0, (2.2, -1.8, 3.2), (-3.2, -2.8, 4.4), -2.0, 4.6, -2.4, 0.022, (0.208, 1.000, 1.33, 1.05, 1.14, 9.0), (-0.192, 0.998, 1.48, 1.05, 1.23, 13.0), True),
        (1395, f_grin1, 1.8, (0.4, 1.2, 1.8), (1.6, 1.8, 5.8), -1.2, 5.0, -2.0, 0.004, (0.218, 1.010, 1.29, 1.06, 1.12, 7.5), (-0.200, 1.005, 1.35, 1.06, 1.16, 9.0), True),
        (1399, {**f_grin1, "FACS_Blink_Both": 0.94}, 1.8, (0.8, 1.6, 2.2), (1.8, 2.2, 6.2), -1.4, 5.2, 13.5, 0.006, (0.228, 1.015, 1.33, 1.07, 1.14, 9.0), (-0.196, 1.005, 1.36, 1.06, 1.17, 9.5), True),
        (1404, f_grin2, 2.0, (1.6, 1.8, 2.6), (-0.8, 2.4, 6.5), -1.8, 5.4, -2.4, 0.016, (0.234, 1.020, 1.44, 1.08, 1.20, 11.5), (-0.202, 1.004, 1.32, 1.06, 1.14, 8.5), True),
        (1410, f_grin2, 2.2, (2.4, 1.8, 2.8), (-2.4, 2.6, 6.6), -2.2, 5.8, -2.4, 0.024, (0.238, 1.024, 1.51, 1.08, 1.25, 13.5), (-0.205, 1.004, 1.30, 1.06, 1.12, 7.5), True),
        (1426, f_smug, 0.8, (1.4, -0.8, 2.2), (3.4, -1.6, 7.6), -1.0, 6.2, -1.8, 0.010, (0.244, 1.088, 1.09, 1.17, 1.12, 3.0), (-0.236, 1.088, 1.06, 1.17, 1.11, 2.5), False),
        (tf, f_smug, 0.4, (0.8, -1.2, 2.4), (-1.4, -2.0, 8.4), -1.8, 6.8, -1.8, 0.006, (0.246, 1.150, 0.875, 1.24, 1.10, -2.5), (-0.240, 1.154, 0.865, 1.24, 1.10, -2.5), False),
    )
    pq: dict[str, Quaternion] = {}
    sv_m = [(o, o.hide_viewport) for o in rig.children_recursive if o is not None]
    sv_lc = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name != "P15_Hero_Acting"]
    try:
        for lc, _ in sv_lc: lc.exclude = True
        for o, _ in sv_m: o.hide_viewport = True
        for fr, facs, jaw, sp, hd, ep, ey, lid_u, rdz, arm_l, arm_r, is_fist in keys:
            rig.location = Vector(base_pos) + Vector((0.0, 0.024, rdz)); rig.keyframe_insert("location", frame=fr)
            for bn, rx, ry, rz in (("spine05", sp[0] * 0.28, sp[1] * 0.25, sp[2] * 0.25), ("spine04", sp[0] * 0.28, sp[1] * 0.25, sp[2] * 0.25), ("spine03", sp[0] * 0.26, sp[1] * 0.30, sp[2] * 0.30), ("spine02", sp[0] * 0.18, sp[1] * 0.20, sp[2] * 0.20), ("neck01", -0.5, sp[1] * 0.35, 2.2), ("head", *hd), ("jaw", jaw, 0.0, 0.0), ("orbicularis03.L", lid_u, 0.0, 0.0), ("orbicularis04.L", 0.8, 0.0, 0.0), ("orbicularis03.R", lid_u, 0.0, 0.0), ("orbicularis04.R", 0.8, 0.0, 0.0)):
                _set_q(rig, bn, rx, ry, rz, fr, pq)
            bpy.context.view_layer.update()
            pb_hd, pb_el, pb_er = rig.pose.bones.get("head"), rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
            if pb_hd and pb_el and pb_er:
                hf = rig.matrix_world.to_3x3() @ pb_hd.matrix.to_3x3() @ rig.data.bones["head"].matrix_local.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0))
                y_hd, el_w, er_w = math.degrees(math.atan2(hf.x, -hf.y)), rig.matrix_world @ pb_el.head, rig.matrix_world @ pb_er.head
                em = 0.5 * (el_w + er_w); tgt3 = em + (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized() * 3.2
                [_set_q(rig, bn_e, ep, 0.0, math.degrees(math.atan2((tgt3 - ew).x, -(tgt3 - ew).y)) - y_hd - r_off, fr, pq) for bn_e, ew, r_off in (("eye.L", el_w, -0.60), ("eye.R", er_w, 0.60))]
                bpy.context.view_layer.update()
            for side, sgn, (wx, wy, wz, p_y, ez, cy) in (("L", 1.0, arm_l), ("R", -1.0, arm_r)):
                _set_q(rig, f"clavicle.{side}", 1.0 if cy < 0.0 else 6.0, -sgn * cy, -sgn * (1.8 if cy < 0.0 else 3.2), fr, pq)
                up, up_tw, lo, lo_tw, wr = f"upperarm01.{side}", f"upperarm02.{side}", f"lowerarm01.{side}", f"lowerarm02.{side}", f"wrist.{side}"
                for bn in (up, up_tw, lo, lo_tw, wr):
                    if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
                bpy.context.view_layer.update()
                rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, Vector((wx, wy, wz)), Vector((sgn * max(0.24, abs(wx) + 0.04), p_y, ez)), twist_names=(up_tw, lo_tw))
                bpy.context.view_layer.update()
                for bn in (up, up_tw, lo, lo_tw, wr):
                    if (pb := rig.pose.bones.get(bn)) is not None: pb.keyframe_insert("rotation_quaternion", frame=fr)
                _apply_victory_fist(rig, side, fr, relaxed=(not is_fist))
            hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, fr)
    finally:
        for o, hv in sv_m: o.hide_viewport = hv
        for lc, ex in sv_lc: lc.exclude = ex
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(174, 702, 1188)); return len(keys)
def _lock_finale_blink_zero(body: Any, tf: int) -> None:
    sk = getattr(getattr(body, "data", None), "shape_keys", None)
    if sk is None or "FACS_Blink_Both" not in sk.key_blocks: return
    if (ad := getattr(sk, "animation_data", None)) and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == 'key_blocks["FACS_Blink_Both"].value':
                for idx in reversed([i for i, k in enumerate(fc.keyframe_points) if k.co.x >= 1369.0]): fc.keyframe_points.remove(fc.keyframe_points[idx], fast=True)
                fc.update()
    kb = sk.key_blocks["FACS_Blink_Both"]
    for fr, val in ((1369, 0.0), (1380, 0.0), (1395, 0.0), (1399, 0.94), (1404, 0.0), (1410, 0.0), (tf, 0.0)):
        kb.value = val; kb.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(sk, "BEZIER", handle_type="AUTO_CLAMPED")

def _upgrade_hero_and_cinema(scene: Any, hero: dict[str, Any], C: Any, samples: int, bokeh_points: Any, col: Any) -> dict[str, Any]:
    """Photoreal skin/eyes, solid charcoal-burgundy woven shirt, hidden pockets, clean Beat 6C & CUDA-safe hair."""
    tf, rig, body, parts = int(C.TOTAL_FRAMES), hero.get("rig"), hero.get("body"), dict(hero.get("parts") or {})
    hero_dict = {"rig": rig, "body": body, "eyes": hero.get("eyes"), **parts, "objects": list({rig, *(rig.children_recursive if rig else ())})}
    base_pos = tuple((hero.get("pose_info") or {}).get("base_pos") or (0.0, 1.19, -0.08))
    vis_wins = list((hero.get("pose_info") or {}).get("visible_windows") or [(77, 174), (649, 702), (1045, 1188), (1369, tf)])
    _retract_tongue(parts.get("tongue"))
    celeb_keys = _upgrade_beat6c_celebration(rig, body, base_pos, C) if (rig and body) else 0
    skin_res = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_dict, drenched=False)
    ward_res = V4CHAR.apply_v4_wardrobe_variety(scene, hero_dict, style="alley_bowling")
    for o in [parts.get("pockets"), *(c for c in (rig.children_recursive if rig else ()) if "pocket" in c.name.lower())]: _hide_perm(o)
    V4SH.override_bowling_shirt(parts.get("shirt"))
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, C.HERO_HEAD_CENTER, key_side=1, warm_temp=(1.0, 0.88, 0.74), rim_rgb=(0.24, 0.82, 1.0), char_objs=hero_dict, frame_start=1369, frame_end=tf)
    if (v4_cl := bpy.data.objects.get(remb.get("catchlight", "V4_EyeCatchlight"))) is not None: _hide_perm(v4_cl)
    micro_tot = 0
    if rig is not None:
        for idx, (w0, w1) in enumerate(vis_wins): micro_tot += int(V4CHAR.add_v4_living_micro_motion(rig, w0, w1, breath_amp=0.80, intensity=0.85, seed=15 + idx * 7).get("blinks", 0))
        SA.set_fcurve_interp(rig, "CONSTANT", frames=(174, 702, 1188))
    if body is not None: _lock_finale_blink_zero(body, tf)
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="neon_alley", samples=max(1, int(samples)), hero_pos=(0.0, 1.08, 1.42), rim_offset=(-1.32, 1.15, 0.86), acc_offset=(1.32, 1.08, 0.72), rim_scale=0.72, acc_scale=0.82, bokeh_points=bokeh_points)
    for lk in ("rim", "accent"):
        if (cin.get("v3") or {}).get(lk) is not None: cin["v3"][lk].visible_camera = False
    glare_killed = V4SH.disable_overhead_glare_lights()
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 2.20, 1.55), bounds=(2.2, 5.2, 1.5), count=90, seed=15, color=(1.0, 0.90, 0.82), emission=0.75, col=col)
    V4CIN.add_bounded_light_shaft_volume(scene, "V4_NeonAlleyShaft_Hero", location=(0.0, 3.05, 2.25), scale=(2.4, 2.2, 1.9), rotation=(0.0, 0.16, 0.0), density=0.0045, color=(0.52, 0.88, 1.0), anisotropy=0.64, col=col)
    V4CIN.add_bounded_light_shaft_volume(scene, "V4_NeonAlleyShaft_PinDeck", location=(0.0, 7.65, 1.45), scale=(2.3, 2.1, 2.2), rotation=(0.0, -0.10, 0.0), density=0.0052, color=(1.0, 0.56, 0.80), anisotropy=0.66, col=col)
    hair_res = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_dict, wet=False)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(28, int(getattr(scene.cycles, "transparent_max_bounces", 28)))
    return {"celeb_keys": celeb_keys, "skin": skin_res, "wardrobe": ward_res["style"], "hair": hair_res, "motes": motes["count"], "micro_blinks": micro_tot, "glare_killed": glare_killed, "cinema": cin["preset"]}

def apply_p15_v4_upgrade(
    scene: Any, env: dict[str, Any], weapons: dict[str, Any], props: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, samples: int = 36, bokeh_points: Any = None,
) -> dict[str, Any]:
    """Master S3-15 V4.2 upgrade hook: grounded weapons, anti-spoiler scoreboard, resin shards, asymmetric pins & Beat 6C."""
    v4_col = bpy.data.collections.get("P15_V4_Upgrade") or bpy.data.collections.new("P15_V4_Upgrade")
    if v4_col.name not in scene.collection.children: scene.collection.children.link(v4_col)
    w_res = _ground_weapons(scene, weapons, C, v4_col)
    p_res = _upgrade_scoreboard_and_alley_props(env, props, C, v4_col)
    ph_res = _setup_v4_physics_and_vfx(scene, props, p_res["pin_mesh"], C, v4_col)
    hc_res = _upgrade_hero_and_cinema(scene, hero, C, samples, bokeh_points, v4_col)
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"weapons": w_res, "props": {k: v for k, v in p_res.items() if k != "pin_mesh"}, "physics": ph_res, "hero_cinema": hc_res}
