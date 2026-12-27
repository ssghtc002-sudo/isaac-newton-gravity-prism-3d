"""p18_v4_upgrade.py — S3-18 Soda Cans V4.2 Real-Physics, 2K GOYAL COLA, Beat-6B Can12/Hand/Sip & Cinema (<= 330L)."""
from __future__ import annotations

from contextlib import contextmanager
import math, random, sys
from pathlib import Path
from typing import Any, Iterator
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC, _EP_ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[1]
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p18_hero_acting as ACT, p18_v4_vfx_polish as V4POL  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402

def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col

def _hide_perm(obj: Any) -> None:
    if obj is not None: obj.animation_data_clear(); obj.hide_viewport = obj.hide_render = True

def _clear_keys_from(id_block: Any, f_min: int) -> None:
    """Clear animation keyframes from `f_min` onward while ALWAYS preserving visibility fcurves."""
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if getattr(fc, "data_path", "") in ("hide_render", "hide_viewport"): continue
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
            fc.update()

def _set_cut_const(id_block: Any, cut_frames: tuple[int, ...]) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                if any(abs(float(kp.co.x) - float(cf)) < 0.25 for cf in cut_frames): kp.interpolation = "CONSTANT"

@contextmanager
def _fast_eval_scope(keep_cols: set[str], rig: Any = None) -> Iterator[None]:
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name not in keep_cols]
    mods = [(m, m.show_viewport) for o in (rig.children_recursive if rig else ()) for m in getattr(o, "modifiers", ())]
    vis = [(o, o.hide_viewport) for o in (rig.children_recursive if rig else ()) if o.type in ("MESH", "CURVES")]
    try:
        for lc, _ in excl: lc.exclude = True
        for m, _ in mods: m.show_viewport = False
        for o, _ in vis: o.hide_viewport = True
        yield
    finally:
        for o, hv in vis: o.hide_viewport = hv
        for m, sv in mods: m.show_viewport = sv
        for lc, prev in excl: lc.exclude = prev

def _upgrade_gun_hands(scene: Any, gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Ground GOYAL S MO Glock in CNC Ransom-Rest ballistic mount (0 floating gun, 0 cyan rewind light)."""
    _hide_perm(gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P18_BallisticRest"))
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="ransom_rest", hide_after_frame=int(C.BEATS["3_BULLET_CAM_ENTRY"][1]))
    if (ll_gun := bpy.data.collections.get("LL_P18_GunOnly")) is not None:
        [ll_gun.objects.link(ob) for ob in (res.get("meshes") or ()) if ob.name not in ll_gun.objects]
    if (rl := gun.get("rewind_light") or bpy.data.objects.get("Light_P18_RewindCyanRim")) is not None and rl.data:
        rl.data.color = (1.0, 0.90, 0.76)
        if rl.data.animation_data and rl.data.animation_data.action:
            for fc in SA.iter_action_fcurves(rl.data.animation_data.action, getattr(rl.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy": [setattr(kp.co, "y", kp.co.y * 0.25) for kp in fc.keyframe_points]
    return res

def _upgrade_cola_cans(col: Any, cans: list[Any], held_can: Any, C: Any) -> dict[str, Any]:
    """Map razor-sharp 2K v4_goyal_cola_2k.png un-mirrored right-side-up UVs + metallic red + fine micro-dew."""
    cands = (_EP_ROOT / "assets" / "v4_goyal_cola_2k.png", Path("/opt/newton_repo/episodes/how-many-soda-cans-stop-bullet/assets/v4_goyal_cola_2k.png"))
    lbl_path = next((p for p in cands if p.is_file()), cands[0])
    img = bpy.data.images.load(str(lbl_path), check_existing=True); img.name, img.colorspace_settings.name = "V4_P18_GoyalCola_2K", "sRGB"
    try: img.pack()
    except Exception: pass
    inv_h, u_logo, rng_uv = 1.0 / (0.114 - 0.011), 1060.0 / 2048.0, random.Random(1804)
    targets = [(i, ob) for i, ob in enumerate(cans or ()) if ob is not None and ob.type == "MESH"] + ([(11, held_can)] if (held_can and held_can.type == "MESH") else [])
    for idx, ob in targets:
        aim_deg = -15.0 if idx == 11 else (-20.0 + (0.0 if idx == 0 else rng_uv.uniform(-16.0, 16.0)))
        u_shift = (u_logo - (math.radians(aim_deg) / math.tau)) % 1.0
        me = ob.data; uv_lay = me.uv_layers.active or me.uv_layers.new(name="UVMap"); verts = me.vertices
        for poly in me.polygons:
            us = [((math.atan2(verts[me.loops[li].vertex_index].co.y, verts[me.loops[li].vertex_index].co.x) / math.tau) + u_shift) % 1.0 for li in poly.loop_indices]
            wrap = (max(us) - min(us)) > 0.5
            for li, u in zip(poly.loop_indices, us): uv_lay.data[li].uv = (u + 1.0 if (wrap and u < 0.5) else u, max(0.0, min(1.0, (float(verts[me.loops[li].vertex_index].co.z) - 0.011) * inv_h)))
        me.update()
    mats_upd = 0
    for mat in list(bpy.data.materials):
        if not (mat and mat.use_nodes and mat.node_tree): continue
        nt = mat.node_tree
        if "Can_Body_Lacquer" in mat.name or "Can12_Held_Lacquer" in mat.name:
            for nd in nt.nodes:
                if nd.type == "TEX_IMAGE": nd.image, nd.interpolation = img, "Cubic"
                elif nd.type == "BSDF_PRINCIPLED":
                    nd.inputs["Metallic"].default_value = 0.72
                    if not nd.inputs["Roughness"].is_linked: nd.inputs["Roughness"].default_value = 0.22
                    if "Coat Weight" in nd.inputs and not nd.inputs["Coat Weight"].is_linked: nd.inputs["Coat Weight"].default_value = 0.45
                    if "Anisotropic" in nd.inputs: nd.inputs["Anisotropic"].default_value = 0.52
                elif nd.type == "TEX_VORONOI": nd.inputs["Scale"].default_value = 240.0
                elif nd.type == "BUMP" and float(nd.inputs["Strength"].default_value) > 0.15: nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = 0.16, 0.00028
                elif nd.type == "MAP_RANGE":
                    tmin, tmax = float(nd.inputs["To Min"].default_value), float(nd.inputs["To Max"].default_value)
                    if abs(tmin - 0.175) < 0.04: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.195, 0.245
                    elif abs(tmax - 1.0) < 0.05 and tmin >= 0.20: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.36, 0.58
                    elif abs(tmin - 0.14) < 0.06 and tmax <= 0.05: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.08, 0.025
            mats_upd += 1
        elif mat.name in ("Mat_P18_Can11_RedAlum", "Mat_P18_XRay_Red") and (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.72, 0.22
            if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = 0.45
    for nm in ("P18_Can12_Condensation", "P18_Can12_Held_P18_Can12_Condensation"): _hide_perm(bpy.data.objects.get(nm))
    m_dew, bm, rng, r_can = (bpy.data.materials.get("P18_Condensation_Water_6B") or bpy.data.materials.get("P18_Condensation_Water")), bmesh.new(), random.Random(1812), float(C.CAN_RAD)
    for k in range(360):
        ang = rng.uniform(-1.95, 1.35) if k < 270 else rng.uniform(-math.pi, math.pi)
        z0, rad, sag = rng.uniform(0.016, 0.104), (rng.uniform(0.00056, 0.00088) if k < 65 else rng.uniform(0.00026, 0.00054)), (1.18 if k < 65 else 1.06)
        nx, ny = math.cos(ang), math.sin(ang); tx, ty, cx, cy = -ny, nx, (r_can - 0.14 * rad) * nx, (r_can - 0.14 * rad) * ny
        for v in bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)["verts"]:
            vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z); dn = (0.58 * vz if vz >= 0.0 else 0.12 * vz) * rad
            v.co = Vector((cx + tx * vx * rad + nx * dn, cy + ty * vx * rad + ny * dn, z0 + vy * rad * sag))
    for f in bm.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me_dew = bpy.data.meshes.new("Mesh_V4_P18_MicroDew"); me_dew.materials.append(m_dew); bm.to_mesh(me_dew); bm.free(); me_dew.update()
    f_6b, tf = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), int(C.TOTAL_FRAMES)
    for nm, par, vis in (("V4_P18_Can12_MicroDew", cans[11] if cans and len(cans) >= 12 else None, [(1, f_6b - 1)]), ("V4_P18_Can12Held_MicroDew", held_can, [(f_6b, tf)])):
        if par is None: continue
        ob = bpy.data.objects.new(nm, me_dew); ob.parent, ob.matrix_parent_inverse, ob.visible_shadow = par, Matrix.Identity(4), False
        col.objects.link(ob); SA.keyframe_visibility(ob, vis, total_frames=tf)
    return {"label": lbl_path.name, "mats_upgraded": mats_upd, "dew_beads": 360}

def _make_debris_meshes(mats: tuple[Any, Any]) -> tuple[list[Any], Any, Any]:
    """Lightweight Bullet-fast curled aluminum petals, pull-tabs & crumpled cartwheeling can crowns."""
    m_red, m_alu = mats; petals = []
    for k in range(3):
        bm, w, ln = bmesh.new(), 0.011 + 0.003 * k, 0.022 + 0.004 * (k % 2)
        g = [[bm.verts.new(((-0.5 + ix / 2.0) * w * (1.0 - 0.32 * (iy / 3.0)), (iy / 3.0 - 0.5) * ln, 0.0052 * ((iy / 3.0) ** 1.8) * (1.0 if k % 2 == 0 else -1.0))) for ix in range(3)] for iy in range(4)]
        for iy in range(3):
            for ix in range(2): f = bm.faces.new((g[iy][ix], g[iy][ix + 1], g[iy + 1][ix + 1], g[iy + 1][ix])); f.smooth, f.material_index = True, (0 if iy < 2 else 1)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_V4_P18_Petal_{k}"); me.materials.append(m_red); me.materials.append(m_alu); bm.to_mesh(me); bm.free(); petals.append(me)
    bm_t = bmesh.new(); bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Diagonal((0.014, 0.022, 0.0018, 1.0)))
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True)
    for f in bm_t.faces: f.smooth = True
    me_tab = bpy.data.meshes.new("Mesh_V4_P18_TabDebris"); me_tab.materials.append(m_alu); bm_t.normal_update(); bm_t.to_mesh(me_tab); bm_t.free()
    bm_c = bmesh.new(); bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=18, radius1=0.032, radius2=0.027, depth=0.034)
    for v in bm_c.verts:
        ang = math.atan2(v.co.y, v.co.x)
        if v.co.z < -0.004: v.co.x *= 1.0 + 0.16 * math.sin(4.0 * ang); v.co.y *= 1.0 + 0.16 * math.cos(3.0 * ang); v.co.z -= 0.006 * abs(math.sin(5.0 * ang))
    for f in bm_c.faces: f.smooth, f.material_index = True, (1 if f.calc_center_median().z > 0.012 else 0)
    me_crn = bpy.data.meshes.new("Mesh_V4_P18_CanCrown"); me_crn.materials.append(m_red); me_crn.materials.append(m_alu); bm_c.normal_update(); bm_c.to_mesh(me_crn); bm_c.free()
    return petals, me_tab, me_crn

def _upgrade_physics_and_cola_bursts(scene: Any, col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Bench/patio passive colliders, baked RigidBody aluminum petals/tabs/crowns & glossy caramel-cola spray ribbons."""
    col_rb, passives = _ensure_col(scene, "P18_V4_RigidBodies"), []
    for nm, fric, rest in (("Env_P18_PatioPad", 0.68, 0.24), *[(f"Env_P18_BenchPlank{i}", 0.56, 0.30) for i in range(1, 6)], ("Env_P18_GuideRailL", 0.50, 0.32), ("Env_P18_GuideRailR", 0.50, 0.32)):
        if (ob := bpy.data.objects.get(nm)) is not None: V4PHYS.ensure_passive_collider(ob, friction=fric, restitution=rest, shape="BOX"); passives.append(ob)
    m_red = bpy.data.materials.get("Mat_P18_Can11_RedAlum") or bpy.data.materials.get("P18_Can_Body_Lacquer")
    petals, me_tab, me_crn = _make_debris_meshes((m_red, bpy.data.materials.get("P18_Can_Raw_Aluminum") or m_red))
    pick_deb = lambda idx, _r: (me_tab if idx % 3 == 2 else petals[idx % len(petals)])
    rb_items: list[Any] = []; cola_rgb, spray_cnt, f_c11 = (0.14, 0.045, 0.012), 0, int(C.EV["can11_entry"])
    for ci, cnt, spd, scnt, sspd in ((0, 4, 2.4, 18, 3.1), (1, 3, 2.7, 14, 3.4), (3, 3, 2.9, 14, 3.6), (5, 3, 3.0, 14, 3.7), (7, 3, 2.9, 14, 3.5), (8, 4, 2.8, 16, 3.4)):
        fh, yc = int(round(C.can_hit_frame_pass1(ci))), float(C.can_center_y(ci))
        its = V4PHYS.spawn_rigidbody_burst_items(pick_deb, (0.0, yc, float(C.Z_LINE) + 0.025), (0.18 if ci % 2 == 0 else -0.18, 0.35, 0.92), fh, count=cnt, speed=spd, spread=0.92, mass=0.008, angular_vel=20.0, restitution=0.38, seed=180 + ci, col=col_rb, name_prefix=f"V4_P18_DebrisC{ci + 1:02d}")
        [SA.keyframe_visibility(o, [(fh, 432)], total_frames=tf) for o in its]; rb_items.extend(its)
        ds = V4PHYS.spawn_liquid_spray_burst(f"V4_P18_ColaSprayC{ci + 1:02d}", (0.0, yc, float(C.Z_LINE) + 0.02), (0.14 if ci % 2 == 0 else -0.14, 0.22, 0.96), fh, count=scnt, color=cola_rgb, speed=sspd, col=col)
        [SA.keyframe_visibility(o, [(fh, 432)], total_frames=tf) for o in ds]; spray_cnt += len(ds)
    for ci, dx in ((2, -0.35), (5, 0.38), (8, -0.32)):
        fh, yc = int(round(C.can_hit_frame_pass1(ci))) + 2, float(C.can_center_y(ci))
        cr = V4PHYS.spawn_rigidbody_burst_items(me_crn, (0.0, yc, float(C.Z_TABLE_TOP) + float(C.CAN_HEIGHT) - 0.01), (dx, 0.28, 0.90), fh, count=1, speed=2.65, spread=0.12, mass=0.022, angular_vel=24.0, restitution=0.42, seed=280 + ci, col=col_rb, name_prefix=f"V4_P18_CrownC{ci + 1:02d}")
        [SA.keyframe_visibility(o, [(fh, 432)], total_frames=tf) for o in cr]; rb_items.extend(cr)
    c11_deb = V4PHYS.spawn_rigidbody_burst_items(pick_deb, (0.0, float(C.Y_CAN11_FRONT) - 0.008, float(C.Z_LINE) + 0.02), (-0.42, -0.20, 0.88), f_c11, count=4, speed=1.45, spread=0.68, mass=0.006, angular_vel=18.0, restitution=0.35, seed=299, col=col_rb, name_prefix="V4_P18_DebrisC11")
    [SA.keyframe_visibility(o, [(f_c11, int(C.BEATS["5_CAN11_DEAD_STOP"][1]))], total_frames=tf) for o in c11_deb]; rb_items.extend(c11_deb)
    ds11 = V4PHYS.spawn_liquid_spray_burst("V4_P18_ColaSprayC11", (0.0, float(C.Y_CAN11_FRONT) - 0.004, float(C.Z_LINE) + 0.02), (-0.36, -0.18, 0.92), f_c11, count=12, color=cola_rgb, speed=1.85, col=col)
    [SA.keyframe_visibility(o, [(f_c11, 1175)], total_frames=tf) for o in ds11]; spray_cnt += len(ds11)
    [col_rb.objects.link(po) for po in passives if po.name not in col_rb.objects]
    try:
        with _fast_eval_scope({col_rb.name, "RigidBodyWorld"}): V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    finally:
        [col_rb.objects.unlink(po) for po in passives if po.name in col_rb.objects]
    return {"passives": len(passives), "rb_items": len(rb_items), "spray_drops": spray_cnt}

def _upgrade_climax_and_ending(scene: Any, col: Any, hero: dict[str, Any], gun: dict[str, Any], env: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beat 5 copper slug gleam + Beat 6B visible Can 12 grip, hinged ring tab crack (f1278), resigned sip (f1350) & closed-mouth deadpan finale (f1410)."""
    if (b_obj := gun.get("bullet") or bpy.data.objects.get("Hero_P18_Bullet")) is not None:
        ll_s = bpy.data.collections.get("LL_P18_V4_Can11Slug") or bpy.data.collections.new("LL_P18_V4_Can11Slug")
        if b_obj.name not in ll_s.objects: ll_s.objects.link(b_obj)
        ld = bpy.data.lights.new("L_P18_V4_Can11SlugRim", "AREA"); ld.shape, ld.size, ld.energy, ld.color = "DISK", 0.045, 2.2, (1.0, 0.80, 0.44)
        lo = bpy.data.objects.new("L_P18_V4_Can11SlugRim", ld); lo.location = Vector((0.14, float(C.Y_BULLET_STOP) - 0.04, float(C.Z_LINE) + 0.07))
        lo.rotation_euler = (Vector((0.0, float(C.Y_BULLET_STOP), float(C.Z_LINE))) - lo.location).to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_transmission = False; col.objects.link(lo)
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_s
        SA.keyframe_visibility(lo, [(1120, int(C.BEATS["5_CAN11_DEAD_STOP"][1]))], total_frames=tf)

    rig, body, held_can, f_6b, f_pop = hero["rig"], hero["body"], hero["held_can12"], int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), 1278
    base_pos = tuple(hero.get("pose_info", {}).get("base_pos", (0.0, 1.3398, -0.0822)))
    loc_off = (sum((Vector(c) for c in held_can.bound_box), Vector()) / 8.0) if (held_can and held_can.type == "MESH") else Vector((0.0, 0.0, float(C.CAN_HEIGHT) * 0.5))
    a_side_l = ((0.242, 1.285, 0.855), (0.255, 1.395, 1.065), (1.0, 7.2, -1.5), ((0.06, -0.15, -0.985), (-0.97, -0.20, -0.10)))
    a_mid_l = ((0.175, 1.155, 1.245), (0.315, 1.255, 1.195), (1.8, 4.0, -2.0), ((-0.75, -0.22, -0.62), (-0.42, 0.25, -0.87)))
    a_tab_l = ((0.068, 1.042, 1.448), (0.335, 1.185, 1.245), (2.2, 3.2, -2.0), ((-0.96, -0.06, -0.26), (-0.22, 0.14, -0.96)))
    _can_rmat = lambda rd: Euler((math.radians(rd[0]), math.radians(rd[1]), math.radians(rd[2])), "XYZ").to_matrix()
    def _arm_r(cp: Vector, rot_d: tuple[float, float, float], sip: bool = False) -> tuple[Any, ...]:
        rm = _can_rmat(rot_d)
        d_fwd_l, d_palm_l = Vector((0.40, -0.91, 0.08)).normalized(), Vector((0.91, 0.40, 0.0)).normalized()
        w_loc = Vector((-0.062, 0.036, -0.034)) if not sip else Vector((-0.062, 0.036, -0.030))
        pole = (-0.335, 1.115, 1.425) if sip else (-0.305, 1.155, 1.185)
        clav = (2.5, -2.5, 1.8) if sip else (1.2, -6.0, 1.5)
        return (tuple(cp + (rm @ w_loc)), pole, clav, (tuple((rm @ d_fwd_l).normalized()), tuple((rm @ d_palm_l).normalized())))
    def _curl_can_fingers_3d(cp: Vector, rot_d: tuple[float, float, float], fr: int) -> None:
        ax, r_tgt = (_can_rmat(rot_d) @ Vector((0.0, 0.0, 1.0))).normalized(), float(C.CAN_RAD) + 0.0025
        for idx, sp_d, lo_d, hi_d, rats in ((1, -24.0, 38.0, 95.0, (0.34, 0.36, 0.30)), (2, 4.0, 58.0, 152.0, (0.36, 0.38, 0.26)), (3, 1.0, 62.0, 156.0, (0.38, 0.38, 0.24)), (4, -2.0, 64.0, 158.0, (0.38, 0.38, 0.24)), (5, -5.0, 66.0, 160.0, (0.36, 0.36, 0.28))):
            pbs = [rig.pose.bones.get(f"finger{idx}-{seg}.R") for seg in (1, 2, 3)]
            if any(pb is None for pb in pbs): continue
            def _err(tot_deg: float) -> float:
                for seg, (pb, rat) in enumerate(zip(pbs, rats), start=1):
                    pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(tot_deg * rat), 0.0, math.radians(-sp_d if seg == 1 else 0.0)), "XYZ")
                bpy.context.view_layer.update(); dv = (rig.matrix_world @ pbs[2].tail) - cp
                return (dv - ax * dv.dot(ax)).length - r_tgt
            lo, hi = lo_d, hi_d; d_lo, d_hi = _err(lo), _err(hi); best = lo if abs(d_lo) < abs(d_hi) else hi
            if d_lo * d_hi <= 0.0:
                for _ in range(11):
                    mid = 0.5 * (lo + hi); d_m = _err(mid); best = mid
                    if (d_lo > 0.0 and d_m > 0.0) or (d_lo < 0.0 and d_m < 0.0): lo, d_lo = mid, d_m
                    else: hi, d_hi = mid, d_m
            _err(best); [pb.keyframe_insert("rotation_euler", frame=int(fr)) for pb in pbs]
    f_wince = {"FACS_Wink_R": 0.72, "FACS_BrowFurrow": 0.52, "FACS_NoseScrunch": 0.34, "FACS_LipCornerDown": 0.22, "FACS_EyeWide_L": 0.14}
    f_crack = {"FACS_Wink_R": 0.20, "FACS_BrowFurrow": 0.24, "FACS_LipPress": 0.24, "FACS_EyeWide_L": 0.12, "FACS_EyeWide_R": 0.12}
    f_sprtz = {"FACS_Wink_R": 0.78, "FACS_BrowFurrow": 0.56, "FACS_NoseScrunch": 0.42, "FACS_LipCornerDown": 0.26, "FACS_NeckTension": 0.24}
    f_roll  = {"FACS_BrowUp_Outer": 0.24, "FACS_LipPress": 0.26, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    f_sblnk = {"FACS_Blink_Both": 0.96, "FACS_BrowFurrow": 0.22, "FACS_LipPress": 0.18}
    f_sip   = {"FACS_BrowFurrow": 0.14, "FACS_LipPart_Teeth": 0.14, "FACS_LipCornerDown": 0.06, "FACS_EyeWide_L": 0.0, "FACS_EyeWide_R": 0.0}
    f_deadp = {"FACS_Smirk_Cheeky": 0.28, "FACS_LipPress": 0.14, "FACS_BrowUp_Outer": 0.16, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10}
    def _p6(cp_t: tuple[float, float, float], rot_d: tuple[float, float, float], sip: bool = False, **ov: Any) -> dict[str, Any]:
        cp = Vector(cp_t)
        return {**dict(spine=(0.6, 0.3, 3.0), neck=(0.8, 0.5, 2.2), head=(2.4, 2.2, 4.2), jaw=0.0, eye_p=1.8, eye_yaw=-4.0, eye_conv=4.2, lid=(-1.0, 0.0), arm_l=a_side_l, arm_r=_arm_r(cp, rot_d, sip=sip), hand_l="side_hang", hand_r="can_grip_v4", can_center=tuple(cp), can_rot_deg=rot_d, leg_l=ACT._STAND_LEG_L, leg_r=ACT._STAND_LEG_R, root_off=(0.0, 0.0, 0.0)), **ov}
    r_sip, r_sip_in = (-46.0, 6.0, 8.0), (-34.0, 4.0, 10.0)
    c_sip = tuple(Vector((0.012, 1.176, 1.512)) - (_can_rmat(r_sip) @ Vector((0.0, 0.030, 0.060))))
    c_sip_in = tuple(Vector((0.008, 1.168, 1.500)) - (_can_rmat(r_sip_in) @ Vector((0.0, 0.030, 0.060))))
    c_low, c_pop, c_hold = (-0.068, 1.045, 1.352), (-0.066, 1.048, 1.364), (-0.064, 1.046, 1.356)
    beats6 = [
        (1255, f_wince, _p6(c_low,  (3.0, -3.5, 12.0), head=(3.4, 4.0, 6.8), eye_p=2.8, eye_yaw=-2.5, lid=(2.2, 0.4), breath=0.45)),
        (1265, {**f_wince, "FACS_Blink_Both": 0.94}, _p6(c_low, (3.5, -3.5, 12.5), head=(3.8, 4.8, 7.6), lid=(13.5, 0.0), arm_l=a_mid_l, hand_l="soft", breath=0.15)),
        (1273, f_crack, _p6(c_pop,  (4.0, -3.5, 13.0), head=(3.0, 2.2, 4.4), eye_p=5.2, eye_yaw=-2.0, arm_l=a_tab_l, hand_l="tab_crack", breath=-0.20)),
        (1278, f_crack, _p6(c_pop,  (4.5, -3.2, 13.5), head=(3.2, 2.0, 4.2), eye_p=5.5, eye_yaw=-2.0, arm_l=a_tab_l, hand_l="tab_crack", breath=-0.30)),
        (1284, f_sprtz, _p6(c_pop,  (2.5, -4.2, 12.0), head=(1.2, 5.2, 8.2), jaw=1.0, eye_p=2.2, eye_yaw=-1.8, lid=(3.5, 0.4), arm_l=a_mid_l, hand_l="soft", breath=0.60)),
        (1292, f_sprtz, _p6(c_pop,  (3.5, -3.8, 12.5), head=(2.0, 4.4, 7.0), jaw=0.4, eye_p=2.0, eye_yaw=-2.8, lid=(2.6, 0.4), arm_l=a_side_l, breath=-0.35)),
        (1312, f_roll,  _p6(c_low,  (4.0, -3.8, 13.0), head=(1.8, -1.6, 3.0), eye_p=-9.5, eye_yaw=6.0, lid=(-1.5, 0.0), breath=0.30)),
        (1326, f_sblnk, _p6(c_low,  (3.5, -3.8, 13.0), head=(3.4, -2.8, 2.4), eye_p=1.5, eye_yaw=-2.2, lid=(14.0, 0.0), breath=-0.65)),
        (1332, f_sblnk, _p6(c_low,  (3.5, -3.8, 13.0), head=(3.6, -2.8, 2.5), eye_p=1.5, eye_yaw=-2.5, lid=(14.0, 0.0), breath=-0.70)),
        (1344, f_sip,   _p6(c_sip_in, r_sip_in, sip=True, head=(-4.5, 0.6, 2.0), jaw=2.2, eye_p=3.2, eye_yaw=-2.5, lid=(3.5, 0.4), breath=0.10)),
        (1352, f_sip,   _p6(c_sip,    r_sip,    sip=True, head=(-7.2, 0.8, 2.2), jaw=2.6, eye_p=4.2, eye_yaw=-2.5, lid=(4.2, 0.5), breath=-0.15)),
        (1366, f_sip,   _p6(c_sip,    r_sip,    sip=True, head=(-6.8, 0.8, 2.2), jaw=2.4, eye_p=4.0, eye_yaw=-2.5, lid=(4.0, 0.5), breath=-0.25)),
        (1390, f_deadp, _p6(c_hold, (4.5, -3.8, 13.0), head=(2.0, 1.6, 3.4), jaw=0.0, eye_p=1.6, eye_yaw=-3.8, lid=(-1.0, 0.0), breath=0.20)),
        (1410, f_deadp, _p6(c_hold, (5.0, -3.6, 13.5), head=(2.2, 2.2, 3.8), jaw=0.0, eye_p=-1.8, eye_yaw=-4.6, lid=(-1.0, 0.0), breath=-0.35)),
        (tf,   f_deadp, _p6(c_hold, (4.5, -3.8, 13.2), head=(2.2, 2.0, 3.6), jaw=0.0, eye_p=1.4, eye_yaw=-4.2, lid=(-1.0, 0.0), breath=-0.25)),
    ]
    with _fast_eval_scope({"P18_Hero_Acting", "P18_V4_Upgrade"}, rig=rig):
        _clear_keys_from(rig, f_6b)
        if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, f_6b)
        if held_can is not None: _clear_keys_from(held_can, f_6b)
        scene.frame_set(288); rig.hide_viewport = rig.hide_render = False; rig.hide_set(False)
        if held_can is not None: held_can.hide_viewport = held_can.hide_render = False
        bpy.context.view_layer.update()
        pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        for fr, facs, kw in beats6:
            hl_mode = kw.get("hand_l", "side_hang")
            ACT._key_beat(rig, body, fr, pq, base_pos, facs, **{**kw, "hand_l": ("relaxed" if hl_mode == "tab_crack" else hl_mode), "hand_r": "relaxed"})
            _curl_can_fingers_3d(Vector(kw["can_center"]), kw["can_rot_deg"], fr)
            if hl_mode == "tab_crack":
                for idx, tot, sp in ((1, 30.0, -14.0), (2, 28.0, 4.0), (3, 98.0, 0.0), (4, 112.0, -3.0), (5, 122.0, -6.0)):
                    for seg, rat in ((1, 0.36), (2, 0.36), (3, 0.28)):
                        if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.L")) is not None:
                            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(tot * rat), 0.0, math.radians(sp if seg == 1 else 0.0)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(fr))
            if held_can is not None:
                cm = _can_rmat(kw["can_rot_deg"]) @ Matrix.Rotation(math.radians(-78.0), 3, "Z")
                held_can.rotation_mode, held_can.rotation_euler, held_can.location = "XYZ", cm.to_euler("XYZ"), Vector(kw["can_center"]) - (cm @ loc_off)
                held_can.keyframe_insert("location", frame=int(fr)); held_can.keyframe_insert("rotation_euler", frame=int(fr))
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(rig, (288, 432, f_6b - 1))
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(body.data.shape_keys, (288, 432, f_6b - 1))
        if held_can is not None: SA.set_fcurve_interp(held_can, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(held_can, [(f_6b, tf)], total_frames=tf)
        SA.keyframe_visibility(rig, [C.BEATS["1B_TWELVE_CANS_LINEUP"], (f_6b, tf)], total_frames=tf)
        ACT._configure_eye_catchlight(scene, col, rig, tuple(C.HERO_EYES_WORLD), hero.get("eyes"), list((hero.get("parts") or {}).get("tear_meniscus") or ()), env.get("eye_catchlight"), env.get("eyes_only_col"), tf)
    return {"beat6b_keyframes": len(beats6), **V4POL.build_hinged_ring_pulltab_and_fizz(col, held_can, C, f_6b, f_pop, tf)}

def _upgrade_drenched_hero_and_cinema(scene: Any, col: Any, hero: dict[str, Any], C: Any, samples: int, tf: int) -> dict[str, Any]:
    """Drenched skin/hair/Henley (softened 0.34 coat in 6B, deep cola stains), Rembrandt 16/0/22 & golden cinema."""
    f_6b, hero_flat = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), {**hero, **(hero.get("parts") or {})}
    rig, body, shirt = hero_flat["rig"], hero_flat["body"], hero_flat.get("shirt")
    skin_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=True)
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree and any(t in m.name.lower() for t in (".body", ".ear", "skin", "lip"))):
        if (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) and (cw := bs.inputs.get("Coat Weight")) and not cw.is_linked:
            [(setattr(cw, "default_value", float(v)), cw.keyframe_insert("default_value", frame=fr)) for fr, v in ((1, 0.0), (f_6b - 1, 0.0), (f_6b, 0.34), (tf, 0.34))]
            SA.set_fcurve_interp(mat.node_tree, "CONSTANT")
    for nm in ("V4_Drenched_FaceDrops", "V4_Drenched_CollarDrops", "P18_Hero_SodaDrops_Head", "P18_Hero_SodaDrops_Shirt", "P18_Hero_NoseDrip"):
        if (ob := bpy.data.objects.get(nm)) is not None: SA.keyframe_visibility(ob, [(f_6b, tf)], total_frames=tf)
    hair_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=True)
    ward_st = V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="patio_drenched", drenched=True)
    _hide_perm(hero_flat.get("pockets"))
    if shirt is not None and shirt.data and len(shirt.data.materials):
        nt = shirt.data.materials[0].node_tree
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX": nd.inputs[6].default_value, nd.inputs[7].default_value = (0.052, 0.072, 0.058, 1.0), (0.034, 0.048, 0.038, 1.0)
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MULTIPLY" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.26, 0.15, 0.08, 1.0)
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "FLOAT" and not nd.inputs[3].is_linked and float(nd.inputs[3].default_value) < 0.55: nd.inputs[3].default_value = 0.34
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and abs(float(nd.inputs[1].default_value) - 0.35) < 0.08: nd.inputs[1].default_value = 0.32
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Min"].default_value) - 0.44) < 0.05:
                nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.40, 0.58
                gate, mul = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
                [(setattr(gate.outputs[0], "default_value", float(v)), gate.outputs[0].keyframe_insert("default_value", frame=fr)) for fr, v in ((1, 0.0), (f_6b - 1, 0.0), (f_6b, 1.0), (tf, 1.0))]
                SA.set_fcurve_interp(nt, "CONSTANT"); dsts = [lk.to_socket for lk in list(nd.outputs["Result"].links)]
                [nt.links.remove(lk) for lk in list(nd.outputs["Result"].links)]; nt.links.new(nd.outputs["Result"], mul.inputs[0]); nt.links.new(gate.outputs[0], mul.inputs[1]); [nt.links.new(mul.outputs["Value"], ds) for ds in dsts]
    for lnm, e_1b, e_6b in (("L_P18_WarmPatioFill", 13.0, 2.2), ("L_P18_SkyFill", 30.0, 8.5)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            [(setattr(lo.data, "energy", float(en)), lo.data.keyframe_insert("energy", frame=fr)) for fr, en in ((1, e_1b), (f_6b - 1, e_1b), (f_6b, e_6b), (tf, e_6b))]; SA.set_fcurve_interp(lo.data, "CONSTANT")
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, tuple(C.HERO_HEAD_CENTER), key_side=1, warm_temp=(1.0, 0.84, 0.62), rim_rgb=(1.0, 0.78, 0.48), char_objs=hero_flat, frame_start=f_6b, frame_end=tf)
    if (dup_cl := bpy.data.objects.get("V4_EyeCatchlight")) is not None:
        if dup_cl.data: dup_cl.data.energy = 0.0
        _hide_perm(dup_cl)
    mm1 = V4CHAR.add_v4_living_micro_motion(rig, 85, 288, breath_amp=0.80, intensity=0.62, seed=18)
    mm2 = V4CHAR.add_v4_living_micro_motion(rig, f_6b, tf, breath_amp=0.35, intensity=0.35, seed=118)
    _set_cut_const(rig, (288, 432, f_6b - 1))
    if body.data.shape_keys: _set_cut_const(body.data.shape_keys, (288, 432, f_6b - 1))
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="golden_outdoor", samples=int(samples), hero_pos=(0.0, 0.95, 1.22), rim_offset=(-1.45, 1.55, 1.08), acc_offset=(1.55, 0.35, 1.05), rim_scale=0.65, acc_scale=0.55, exposure_delta=0.0)
    for lk in ("rim", "accent"):
        if (lo := (cin.get("v3") or {}).get(lk)) is not None:
            lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
            if hasattr(lo.data, "specular_factor"): lo.data.specular_factor = 0.0
    motes = V4CIN.add_atmospheric_dust_motes(scene, (0.0, 0.45, 1.28), (2.2, 2.4, 1.2), count=90, seed=18, color=(1.0, 0.92, 0.76), emission=0.72, col=col)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P18_GoldenSunShaft", (-0.95, 0.65, 1.48), (2.40, 2.20, 1.45), (0.0, math.radians(-24.0), math.radians(-18.0)), density=0.0055, color=(1.0, 0.88, 0.64), anisotropy=0.68, col=col)
    for ob in list(motes.get("layers", ())) + [shaft]: SA.keyframe_visibility(ob, [(1, 636), (1015, tf)], total_frames=tf)
    return {"skin": skin_st, "hair": hair_st, "wardrobe": ward_st, "rembrandt": remb, "micro": (mm1, mm2), "cinema": cin, "dust": motes["count"], "shaft": shaft.name}

def apply_p18_v4_upgrade(
    scene: Any, env: dict[str, Any], gun: dict[str, Any], soda: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36,
) -> dict[str, Any]:
    """Master V4.2 upgrade hook for S3-18 Soda Cans (CNC rest, 2K GOYAL COLA, physics, Beat 6B, X-ray, Can 11 & glossy cola)."""
    _ = cam_obj
    tf, col_v4 = int(C.TOTAL_FRAMES), _ensure_col(scene, "P18_V4_Upgrade")
    hands_st = _upgrade_gun_hands(scene, gun, C)
    cans_st = _upgrade_cola_cans(col_v4, list(soda.get("cans") or ()), hero.get("held_can12"), C)
    phys_st = _upgrade_physics_and_cola_bursts(scene, col_v4, C, tf)
    end_st = _upgrade_climax_and_ending(scene, col_v4, hero, gun, env, C, tf)
    char_st = _upgrade_drenched_hero_and_cinema(scene, col_v4, hero, C, samples=samples, tf=tf)
    xray_st = V4POL.upgrade_xray_and_can11(col_v4, xray, C, tf)
    spray_st = V4POL.upgrade_cola_spray_and_rewind(col_v4, C, tf)
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"hands": len(hands_st.get("meshes") or ()), "cans": cans_st, "physics": phys_st, "ending": end_st, "xray_v42": xray_st, "spray_v42": spray_st, **char_st}
