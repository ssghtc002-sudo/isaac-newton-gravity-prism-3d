"""p14_v6_upgrade.py — S3-14 V6 Wave-2 Cinema Overhaul: Chest-Mounted 8-Book Stack, Full-Frame Teardown & Headshot Twist (<= 340L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p14_hero_acting as HACT, p14_v3_qa_details as V3QA, p14_v4_choreo as CHOREO, p14_v5_upgrade as V5UP  # noqa: E402
import studio_animation as SA, studio_v6_cinema as V6CIN, studio_v6_headshot as V6HS  # noqa: E402

_PERM_HERO_HIDE = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt")
_STANDALONE_EXACT = ("P14_Stack8_BenchCradle", "P14_Stack8_Clamps", "P14_SixBooks_BenchCradle", "P14_SixBooks_Clamps", "Prop_P14_V5_BrassTray", "Prop_P14_V5_Calipers", "Prop_P14_V5_TapeRoll")
_STANDALONE_PFX = ("Env_P14_Workbench", "Env_P14_Bench")
_COOL_LIGHTS = ("L_P14_SkylightRimCool", "L_P14_SkylightFill", "L_P14_SkylightMullionGobo", "L_P14_HeroRim", "V5_HeroCoolRim", "L_V5_HeroCoolRim", "L_P14_GunRim", "L_P14_BulletCoolRim")

def _prune_fc(id_obj: Any, f_min: int, f_max: int | None = None, tokens: tuple[str, ...] = ()) -> None:
    ad = getattr(id_obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if tokens and not any(t in fc.data_path for t in tokens): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            x = fc.keyframe_points[i].co.x
            if x >= float(f_min) - 0.1 and (f_max is None or x <= float(f_max) + 0.1): fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()

def _reset_vis(obj: Any, windows: list[tuple[int, int]], tf: int) -> None:
    """Clear stale hide_render/hide_viewport F-curves before re-keying visibility windows."""
    _prune_fc(obj, 0, None, tokens=("hide_render", "hide_viewport"))
    SA.keyframe_visibility(obj, windows, total_frames=tf)

def _purge_standalone_rigs_and_tables(scene: Any) -> dict[str, int]:
    """Hide all separate table/workbench/pedestal/clamp rigs & cull Beat 1C exit confetti clipped inside chest."""
    hidden, culled_rb = 0, 0
    for obj in list(bpy.data.objects):
        if obj.name in _STANDALONE_EXACT or obj.name.startswith(_STANDALONE_PFX): V6CIN._hide_permanently(obj); hidden += 1
    scene.frame_set(330); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and obj.name.startswith("V4_RB_SixExit") and not obj.hide_render:
            p = obj.evaluated_get(deps).matrix_world.translation
            if abs(p.x) < 0.16 and 1.20 < p.y < 1.42 and 1.02 < p.z < 1.50: V6CIN._hide_permanently(obj); culled_rb += 1
    return {"hidden_rigs": hidden, "culled_exit_rb": culled_rb}

def _build_six_books_chest_tape(scene: Any, col: Any, C: Any, books_info: dict[str, Any], shirt: Any, rig: Any = None) -> Any:
    """Bind Beat 1C/2 6-book stack onto Goyal's chest: 2 book-binding wraps + 2 taut under-armpit torso straps."""
    six_root = books_info.get("six_books_root") or bpy.data.objects.get("P14_SixBooks_Root")
    if six_root is None: return None
    if (old := bpy.data.objects.get("V6_SixBooks_ChestTape")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    rx, y0, y1 = float(C.BOOK_HALF_X) + 0.0018, float(C.Y_SIX_FRONT) - 0.0018, float(C.Y_STACK_BACK) + 0.0012
    zc, tf, t_w, a_w = float(C.Z_STACK_CENTER), int(C.TOTAL_FRAMES), [], []
    if shirt is not None:
        if rig is not None: rig.hide_viewport = False
        shirt.hide_viewport = False; t_vi, a_vi = CHOREO._shirt_torso_arm_indices(shirt)
        vs_w = CHOREO._eval_shirt_base_world(scene, shirt, 200); t_w, a_w = [vs_w[i] for i in t_vi], [vs_w[i] for i in a_vi]
    bm = bmesh.new()
    book_loop = [(-rx, y0), (0.0, y0 - 0.0005), (rx, y0), (rx, 0.5 * (y0 + y1)), (rx, y1), (0.0, y1 + 0.0005), (-rx, y1), (-rx, 0.5 * (y0 + y1))]
    for dz_b in (0.108, -0.088): V3QA._add_tape_band(bm, book_loop, zc + dz_b, 0.034, 0.0014, 0, 0.00045)
    for dz_t in (0.006, -0.084):
        z_b = zc + dz_t
        arc = CHOREO._taut_torso_arc(t_w, a_w, z_b, 0.015, 0.104, y1, 16, pad=0.0042) if t_w else []
        back = [(px, py) for px, py, _, _ in arc] if arc else [(0.15 * math.cos(math.pi * k / 10.0), 1.25 + 0.12 * math.sin(math.pi * k / 10.0)) for k in range(11)]
        V3QA._add_tape_band(bm, [(-0.104, y1 + 0.001), (0.0, y1 + 0.001), (0.104, y1 + 0.001), *back], z_b, 0.030, 0.0018, 0, 0.00028)
    m_tape = bpy.data.materials.get("Mat_P14_DuctTape") or bpy.data.materials.new("Mat_P14_DuctTape")
    me = bpy.data.meshes.new("Mesh_V6_SixBooks_ChestTape"); me.materials.append(m_tape)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("V6_SixBooks_ChestTape", me); ob.parent = six_root; col.objects.link(ob)
    _reset_vis(ob, [(int(C.BEATS["1C_SIX_BOOKS_RIP"][0]), int(C.BEATS["2_REWIND_TRACK"][1]))], tf)
    return ob


def _mount_stacks_directly_on_chest(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Mount 6-book & 8-book stacks flush on Goyal's chest across all beats; kill heavy-stagger tail."""
    hero, books = ctx["hero"], ctx["books"]
    rig, body, mroot = hero["rig"], hero["body"], books["stack_motion_root"]
    shirt, harness = (hero.get("parts") or {}).get("shirt"), (books.get("stack_harness") or bpy.data.objects.get("P14_Stack8_ChestHarness"))
    tf, y_mid8, zc = int(C.TOTAL_FRAMES), 0.5 * (float(C.Y_STACK_FRONT) + float(C.Y_STACK_BACK)), float(C.Z_STACK_CENTER)
    base_pos = tuple(hero["pose_info"]["base_pos"])
    b3_0, b4a_1, b4b_0, b5_1 = (int(C.BEATS[k][i]) for k, i in (("3_EIGHT_BOOK_STACK", 0), ("4A_SHOT2_BULLET_CAM", 1), ("4B_XRAY_PAPER_PLUG", 0), ("5_BOOK8_DEAD_STOP", 1)))
    f_6a0, f_hs = int(C.BEATS["6A_PROUD_REVEAL"][0]), int(C.EV["headshot_fire"])
    vis_hero_v6 = [(1, b4b_0 - 1), (b5_1 + 1, tf)]  # 100% visible across 1A..4A (incl. 1C, 2, 4A Bullet-Cam) & 6A/6B; preserves 4B/5 X-ray

    # 1. Lock 8-book stack motion root strictly onto Goyal's chest (Y=[0.788, 1.140]) across Beats 3..6B
    mroot.animation_data_clear(); mroot.rotation_mode = "XYZ"
    for fr in (1, b3_0, b4a_1, b4b_0, b5_1, f_6a0, f_hs - 1, f_hs, tf):
        mroot.location, mroot.rotation_euler = Vector((0.0, y_mid8, zc)), Euler((0.0, 0.0, 0.0), "XYZ")
        mroot.keyframe_insert("location", frame=fr); mroot.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(mroot, "CONSTANT")
    for rt_nm in ("P14_Stack8_Root", "P14_Stack8_MotionRoot"):
        if (rt := bpy.data.objects.get(rt_nm)) is not None: _reset_vis(rt, [(b3_0, b4a_1), (f_6a0, tf)], tf)
    if harness is not None: _reset_vis(harness, [(b3_0, b4a_1), (f_6a0, tf)], tf)

    # 2. Prune stale hide_render F-curves & keep Goyal 100% visible across 1A..4A (f1..650) & 6A..6B (f1195..tf)
    hero_flat = {**(hero.get("parts") or {}), **hero}
    hero_objs: set[Any] = {rig, *rig.children_recursive}
    for ob_a in bpy.data.objects:
        if any(m.type == "ARMATURE" and getattr(m, "object", None) == rig for m in getattr(ob_a, "modifiers", ())): hero_objs.add(ob_a)
    for v_h in hero_flat.values():
        if isinstance(v_h, bpy.types.Object): hero_objs.add(v_h)
        elif isinstance(v_h, (list, tuple)): hero_objs.update(x for x in v_h if isinstance(x, bpy.types.Object))
    for ob_h in hero_objs:
        if any(t in ob_h.name.lower() for t in _PERM_HERO_HIDE): V6CIN._hide_permanently(ob_h)
        else: _reset_vis(ob_h, vis_hero_v6, tf)
    for lnm in ("V5_EyeCatchlight", "V5_HeroCoolRim", "L_V5_HeroCoolRim"):
        if (lo := bpy.data.objects.get(lnm)) is not None: _reset_vis(lo, vis_hero_v6, tf)

    # 3. Re-key Beats 1C, 2 & 3..6B for upright chest-mounted grip + smooth rewind + smug 6A + shock 6B
    _side = lambda wx, wy, wz, pz=1.14: HACT._ap(wx, wy, wz, wx + 0.21, 1.24, pz, (5.0, 3.5, 3.5), (0.02, -0.998, 0.02), (-0.998, -0.02, 0.02))
    a_6, a_8, a_8p = _side(0.184, 1.025, 1.235, 1.14), _side(0.186, 0.978, 1.235, 1.14), _side(0.186, 0.985, 1.225, 1.13)
    a_low = HACT._ap(0.255, 1.220, 0.985, 0.40, 1.35, 1.06, (2.0, 2.0, 2.0), (-0.10, -0.90, -0.42), (-0.92, 0.14, -0.34))
    f_br1 = {"FACS_BrowFurrow": 0.46, "FACS_LipPress": 0.40, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_NeckTension": 0.42}
    f_br2 = {"FACS_BrowFurrow": 0.78, "FACS_LipPress": 0.60, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_NeckTension": 0.68}
    f_br3 = {"FACS_BrowFurrow": 0.26, "FACS_Smirk_Cheeky": 0.36, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    f_prd = {"FACS_Smile_Big": 0.62, "FACS_Smirk_Cheeky": 0.44, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.24, "FACS_LipPart_Teeth": 0.18}
    f_shk = {"FACS_EyeWide_L": 0.88, "FACS_EyeWide_R": 0.88, "FACS_BrowUp_Inner": 0.92, "FACS_BrowUp_Outer": 0.80, "FACS_JawOpen_Gasp": 0.72, "FACS_NostrilFlare": 0.64, "FACS_NeckTension": 0.78}
    p_up = dict(spine=(1.5, 0.0, 0.0), neck=(0.5, 0.0, 0.5), head=(3.0, 0.0, 3.0), jaw=0.0, eye_p=4.0, eye_yaw=-2.0, lid=(-1.8, 0.0), hand_l="present", hand_r="present", root_off=(0.0, 0.002, 0.0))

    with CHOREO.mute_heavy_modifiers():
        _prune_fc(rig, 193, None);
        if body.data.shape_keys: _prune_fc(body.data.shape_keys, 193, None)
        rig.hide_viewport = False; scene.frame_set(192); bpy.context.view_layer.update()
        pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        keys: list[tuple[int, dict[str, float], dict[str, Any]]] = [
            (194, f_br1, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "head": (4.2, 0.0, 2.5), "breath": -0.45}),
            (224, f_shk, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (-3.0, -1.0, -2.2), "head": (2.0, 1.4, 3.0), "jaw": 4.2, "root_off": (0.0, 0.008, -0.003), "breath": -0.80}),
            (276, f_shk, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (-5.0, -1.5, -3.5), "head": (0.5, 1.8, 5.5), "jaw": 5.6, "root_off": (0.0, 0.014, -0.005), "breath": -0.60}),
            (316, f_shk, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (-7.2, -2.0, -4.4), "head": (-2.8, 2.2, 8.0), "jaw": 6.8, "root_off": (0.0, 0.018, -0.006), "breath": -0.90}),
            (342, f_shk, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (-5.6, -1.6, -3.4), "head": (-1.4, 1.6, 6.2), "jaw": 5.2, "root_off": (0.0, 0.015, -0.005), "breath": 0.45}),
            (388, f_shk, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (-2.6, -0.8, -1.6), "head": (1.6, 0.8, 4.0), "jaw": 3.2, "eye_p": 3.8, "root_off": (0.0, 0.006, -0.002), "breath": 0.45}),
            (428, f_br1, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (1.2, 0.0, 0.0), "head": (3.8, 0.0, 3.0), "jaw": 0.4, "eye_p": 4.2, "root_off": (0.0, 0.002, 0.0), "breath": -0.45}),
            (438, f_br1, {**p_up, "arm_l": a_6[0], "arm_r": a_6[1], "spine": (1.5, 0.0, 0.0), "head": (4.0, 0.0, 3.2), "jaw": 0.0, "eye_p": 4.5, "root_off": (0.0, 0.002, 0.0), "breath": 0.35}),
            (439, f_br1, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (2.6, 0.0, 0.0), "head": (5.2, 0.0, 4.0), "eye_p": 6.8, "breath": 0.50}),
            *HACT._blink(476, f_br1, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (3.8, 0.4, 1.0), "head": (7.5, -0.8, 5.2), "eye_p": 8.2, "breath": -0.55}),
            (518, f_br2, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (5.0, 0.6, 1.4), "head": (9.2, -1.2, 4.5), "eye_p": 9.0, "breath": -0.65}),
            (556, f_br3, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (1.8, 0.0, -0.8), "head": (2.4, 0.8, 1.2), "eye_p": 3.2, "breath": 0.45}),
            (564, f_br3, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (1.6, 0.0, -0.6), "head": (2.2, 0.6, 1.5), "eye_p": 3.0, "breath": 0.35}),
            (565, f_br2, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (2.2, 0.0, 0.0), "head": (1.8, 0.0, 2.0), "eye_p": 2.4, "breath": -0.40}),
            (650, f_br2, {**p_up, "arm_l": a_8[0], "arm_r": a_8[1], "spine": (2.5, 0.0, 0.0), "head": (1.6, 0.0, 2.2), "eye_p": 2.2, "breath": -0.60}),
            (651, f_br2, {**p_up, "arm_l": a_low[0], "arm_r": a_low[1], "hand_l": "relaxed", "hand_r": "relaxed", "spine": (1.0, 0.0, 0.0), "breath": -0.30}),
            (1194, f_br2, {**p_up, "arm_l": a_low[0], "arm_r": a_low[1], "hand_l": "relaxed", "hand_r": "relaxed", "spine": (1.0, 0.0, 0.0), "breath": 0.30}),
            (1195, f_prd, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-1.8, 0.0, 0.0), "head": (4.0, 0.4, 4.4), "jaw": 1.0, "eye_p": 4.8, "lid": (-2.2, 0.0), "breath": 0.55}),
            *HACT._blink(1234, f_prd, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-2.2, 0.0, 0.4), "head": (3.2, 0.6, 4.8), "jaw": 0.9, "eye_p": 4.2, "lid": (-2.2, 0.0), "breath": -0.45}),
            (1267, f_prd, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-1.8, 0.0, 0.6), "head": (2.0, 0.6, 5.2), "jaw": 0.8, "eye_p": 3.4, "lid": (-2.2, 0.0), "breath": 0.40}),
            (f_hs, f_prd, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-1.8, 0.0, 0.6), "head": (2.0, 0.6, 5.2), "jaw": 0.8, "eye_p": 3.4, "lid": (-2.2, 0.0), "breath": 0.35}),
            (f_hs + 2, f_prd, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-1.8, 0.0, 0.6), "head": (2.0, 0.6, 5.2), "jaw": 0.8, "eye_p": 3.4, "lid": (-2.2, 0.0), "breath": 0.25}),
            (f_hs + 5, f_shk, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-4.8, 1.4, -2.0), "neck": (-5.5, 3.5, -4.0), "head": (2.0, 0.6, 5.2), "jaw": 11.2, "eye_p": 1.0, "lid": (-6.5, 0.0), "breath": -0.95}),
            (f_hs + 12, f_shk, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-5.2, 1.8, -2.4), "neck": (-6.0, 4.0, -4.5), "head": (2.0, 0.6, 5.2), "jaw": 11.5, "eye_p": 0.5, "lid": (-6.8, 0.0), "breath": -0.80}),
            (min(tf, f_hs + 28), f_shk, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-3.6, 1.1, -1.5), "neck": (-4.2, 2.8, -3.2), "head": (2.0, 0.6, 5.2), "jaw": 10.0, "eye_p": 0.8, "lid": (-6.0, 0.0), "breath": -0.40}),
            (tf, f_shk, {**p_up, "arm_l": a_8p[0], "arm_r": a_8p[1], "spine": (-3.4, 1.0, -1.4), "neck": (-4.0, 2.6, -3.0), "head": (2.0, 0.6, 5.2), "jaw": 9.8, "eye_p": 1.0, "lid": (-5.8, 0.0), "breath": -0.30}),
        ]
        for fr, facs, kw in sorted(keys, key=lambda x: x[0]): HACT._key_beat(rig, body, fr, pq, base_pos, facs, **kw)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(rig, "CONSTANT", frames=(192, 438, 650, 1194))
        if body.data.shape_keys:
            SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=(192, 438, 650, 1194))
    twist = V5UP._rebalance_forearm_twist(rig, C)
    conf_8 = CHOREO.conform_harness_multiframe(scene, C, rig, shirt, harness, mroot) if (shirt and harness) else {"tracked": 0}
    six_tape = _build_six_books_chest_tape(scene, col, C, books, shirt, rig)

    l_cl = bpy.data.objects.get("V5_EyeCatchlight") or bpy.data.objects.get("L_P14_EyeCatchlight")
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    if l_cl is not None and el is not None and er is not None:
        l_cl.animation_data_clear(); l_cl.rotation_mode = "XYZ"; off = Vector((-0.34, -0.54, 0.22))
        with CHOREO.mute_heavy_modifiers():
            for fr in (1, 90, 172, 224, 316, 388, 444, 556, 618, 1195, 1234, f_hs, f_hs + 12, tf):
                scene.frame_set(fr); rig.hide_viewport = False; bpy.context.view_layer.update()
                em = ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5
                l_cl.location, l_cl.rotation_euler = em + off, (-off).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
                l_cl.keyframe_insert("location", frame=fr); l_cl.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(l_cl, "BEZIER", handle_type="AUTO_CLAMPED"); _reset_vis(l_cl, vis_hero_v6, tf)
    return {"mroot_y": round(y_mid8, 4), "twist_keys": twist.get("fixed_keys", 0), "harness_conform": conf_8, "six_tape": bool(six_tape)}


def _unclip_xray_material(mat_name: str, widen_bore: bool = False) -> bool:
    """Remove circular lens & box clip masks from X-ray materials while keeping cavity & behind-bullet reveals."""
    mat = bpy.data.materials.get(mat_name)
    if not (mat and mat.use_nodes and mat.node_tree): return False
    nt, unclipped = mat.node_tree, False
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out and out.inputs["Surface"].is_linked:
        mx_s = out.inputs["Surface"].links[0].from_node
        if mx_s.type == "MIX_SHADER" and mx_s.inputs[1].is_linked:
            mx_a = mx_s.inputs[1].links[0].from_node
            if mx_a.type == "MIX_SHADER" and mx_a.inputs["Fac"].is_linked:
                mul_f = mx_a.inputs["Fac"].links[0].from_node
                if mul_f.type == "MATH" and mul_f.operation == "MULTIPLY" and mul_f.inputs[0].is_linked and mul_f.inputs[0].links[0].from_node.type == "MATH":
                    nt.links.remove(mul_f.inputs[0].links[0]); mul_f.inputs[0].default_value = 1.0; unclipped = True
    if widen_bore:
        for nd in nt.nodes:
            if nd.type == "MATH" and nd.operation == "ADD" and not nd.inputs[0].is_linked and abs(nd.inputs[0].default_value - 0.00551) < 0.0005:
                nd.inputs[0].default_value = 0.0086
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and abs(nd.inputs[1].default_value - 0.0078) < 0.0005:
                nd.inputs[1].default_value = 0.0098
    return unclipped


def _upgrade_full_frame_xray_teardown(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Kill circular X-ray lens & box bezels; build full-shell warm cream X-ray books + 1.6x bullet teardown."""
    killed = V6CIN.kill_circular_xray_lens(scene, extra_keys=("titaniumbezel", "opticrim", "opticalglass", "outerfacade", "cutawayframe", "macrohousing"))
    unclipped = sum(int(_unclip_xray_material(m, widen_bore=(m == "Mat_P14_XRay_NewsprintStrata"))) for m in ("Mat_P14_XRay_NewsprintStrata", "Mat_P14_XRay_ShearedPaperBore", "Mat_P14_XRay_PaperFiber"))
    b4b_0, b5_1, tf = int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1]), int(C.TOTAL_FRAMES)
    mroot, hx, hz, thk = ctx["books"]["stack_motion_root"], float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.BOOK_THICK)
    y_mid8, zl = 0.5 * (float(C.Y_STACK_FRONT) + float(C.Y_STACK_BACK)), float(C.Z_LINE)

    # Full-shell translucent architectural X-ray of all 8 chest-mounted Yellow Pages (warm cream, ZERO blue!)
    m_sh = V6CIN.make_full_shell_xray_material("Mat_P14_V6_BookShellXRay", tint_rgb=(0.94, 0.88, 0.72), edge_alpha=0.22, core_alpha=0.05)
    m_cv = V6CIN.make_full_shell_xray_material("Mat_P14_V6_BookCoverXRay", tint_rgb=(0.95, 0.72, 0.20), edge_alpha=0.28, core_alpha=0.06)
    bm = bmesh.new()
    for i in range(int(C.N_BOOKS)):
        yc = float(C.book_stack_y(i)) - y_mid8
        for sz, dy, mi in (((2.0 * hx, thk - 0.0044, 2.0 * hz), 0.0, 0), ((2.0 * hx, 0.0022, 2.0 * hz), -0.5 * thk + 0.0011, 1), ((2.0 * hx, 0.0022, 2.0 * hz), 0.5 * thk - 0.0011, 1)):
            prev = set(bm.faces)
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, yc + dy, 0.0)) @ Matrix.Diagonal((*sz, 1.0)))
            for f in (x for x in bm.faces if x not in prev): f.material_index, f.smooth = mi, False
    me_sh = bpy.data.meshes.new("Mesh_V6_Stack8_XRayShell"); me_sh.materials.append(m_sh); me_sh.materials.append(m_cv)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_sh); bm.free(); me_sh.update()
    sh_ob = bpy.data.objects.new("V6_Stack8_XRayShell", me_sh); sh_ob.parent, sh_ob.visible_shadow = mroot, False
    col.objects.link(sh_ob); SA.keyframe_visibility(sh_ob, [(b4b_0, b5_1)], total_frames=tf)

    if (h_src := bpy.data.objects.get("P14_Stack8_ChestHarness")) is not None and h_src.data:
        m_hx = V6CIN.make_full_shell_xray_material("Mat_P14_V6_HarnessXRay", tint_rgb=(0.88, 0.85, 0.78), edge_alpha=0.14, core_alpha=0.02)
        h_dup = h_src.copy(); h_dup.data = h_src.data.copy(); h_dup.name = "V6_Stack8_HarnessXRay"
        h_dup.animation_data_clear(); h_dup.data.materials.clear(); h_dup.data.materials.append(m_hx)
        h_dup.parent, h_dup.visible_shadow = mroot, False; col.objects.link(h_dup)
        SA.keyframe_visibility(h_dup, [(b4b_0, b5_1)], total_frames=tf)

    if (cush := bpy.data.objects.get("Hero_P14_Book8_RearCushion")) is not None and cush.data:
        def _stretch(co: Vector) -> tuple[float, float]:
            nx = -0.034 - ((abs(co.x) - 0.034) / 0.010) * (hx - 0.034) if co.x < -0.034 else float(co.x)
            dz = float(co.z) - zl
            nz = zl + (math.copysign(0.036 + ((abs(dz) - 0.036) / 0.012) * (hz - 0.036), dz) if abs(dz) > 0.036 else dz)
            return nx, max(float(C.Z_STACK_BASE), min(float(C.Z_STACK_TOP), nz))
        xy_map = [_stretch(v.co) for v in cush.data.vertices]
        for i, (nx, nz) in enumerate(xy_map): cush.data.vertices[i].co.x, cush.data.vertices[i].co.z = nx, nz
        if cush.data.shape_keys:
            for kb in cush.data.shape_keys.key_blocks:
                for i, (nx, nz) in enumerate(xy_map): kb.data[i].co.x, kb.data[i].co.z = nx, nz
        cush.data.update(); SA.keyframe_visibility(cush, [(b4b_0, b5_1)], total_frames=tf)

    # Prominent 1.6x copper Hero Bullet across 4B & 5 + widened bore, tears, blunt cellulose plug & fibers
    if (bul := ctx["gun"].get("bullet")) is not None and bul.animation_data and bul.animation_data.action:
        for fc in SA.iter_action_fcurves(bul.animation_data.action, getattr(bul.animation_data, "action_slot", None)):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    if b4b_0 <= kp.co.x <= b5_1: kp.co.y = kp.handle_left.y = kp.handle_right.y = 1.60
                fc.update()
        for fr_b in (b4b_0, b5_1): bul.scale = Vector((1.60, 1.60, 1.60)); bul.keyframe_insert("scale", frame=fr_b)
        SA.set_fcurve_interp(bul, "CONSTANT", frames=(b4b_0 - 1, b5_1), data_paths=("scale",))
    for nm_r, sc_r in (("Hero_P14_XRay_BoreTunnel", 1.42), ("Hero_P14_XRay_PageTears", 1.40)):
        if (ob_r := bpy.data.objects.get(nm_r)) is not None and ob_r.data:
            for v in ob_r.data.vertices: v.co.x, v.co.z = -0.0002 + (v.co.x + 0.0002) * sc_r, zl + (v.co.z - zl) * sc_r
            ob_r.data.update()
    if (plug := bpy.data.objects.get("Hero_P14_PaperPlug_Core")) is not None:
        plug.location.y = 0.0012
        if plug.animation_data and plug.animation_data.action:
            for fc in SA.iter_action_fcurves(plug.animation_data.action, getattr(plug.animation_data, "action_slot", None)):
                if fc.data_path == "scale":
                    for kp in fc.keyframe_points:
                        if kp.co.y > 0.1: kp.co.y *= 1.48; kp.handle_left.y *= 1.48; kp.handle_right.y *= 1.48
                    fc.update()
    if (fb_me := bpy.data.meshes.get("P14_XRay_PaperFiber_Mesh")) is not None:
        for v in fb_me.vertices: v.co *= 1.35
        fb_me.update()
    for lnm, en_v, col_v in (("L_P14_XRayMicroKey", 2.2, (1.0, 0.95, 0.86)), ("L_P14_XRayMicroRim", 1.2, (1.0, 0.84, 0.62))):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            lo.data.color = col_v
            if lo.data.animation_data and lo.data.animation_data.action:
                for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy":
                        mx_e = max((kp.co.y for kp in fc.keyframe_points), default=1.0)
                        if mx_e > 1e-4:
                            s = en_v / mx_e
                            for kp in fc.keyframe_points: kp.co.y *= s; kp.handle_left.y *= s; kp.handle_right.y *= s
                        fc.update()
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    return {"killed_lens_objs": len(killed), "unclipped_mats": unclipped, "shell": sh_ob.name}


def _purge_blue_and_warm_lights(scene: Any) -> dict[str, Any]:
    """Zero blue/cyan VFX, rewind rings, cool rim washes & cool dust shafts across the entire scene."""
    purged, warmed = V6CIN.purge_all_blue_effects(scene), 0
    for nm in _COOL_LIGHTS:
        if (lo := bpy.data.objects.get(nm)) is not None and lo.type == "LIGHT" and lo.data:
            lo.data.color = (1.0, 0.94, 0.86); _prune_fc(lo.data, 1, tokens=("color",)); warmed += 1
    if (sh := bpy.data.objects.get("V5_P14_LoftDustShaft")) and sh.data and sh.data.materials:
        for m in sh.data.materials:
            if m and m.use_nodes and m.node_tree:
                for nd in m.node_tree.nodes:
                    if "Color" in nd.inputs and len(nd.inputs["Color"].default_value) >= 3:
                        nd.inputs["Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    if (m_sg := bpy.data.materials.get("Mat_P14_SkylightGlass")) and m_sg.use_nodes:
        for nd in m_sg.node_tree.nodes:
            if nd.type == "BSDF_TRANSPARENT" and nd.inputs["Color"].default_value[2] > nd.inputs["Color"].default_value[0] * 1.3:
                nd.inputs["Color"].default_value = (0.24, 0.23, 0.21, 1.0)
    return {**purged, "warmed_cool_lights": warmed}


def _lock_bulletcam_and_headshot(scene: Any, col: Any, C: Any, ctx: dict[str, Any], cam: Any) -> dict[str, Any]:
    """Lock Bullet-Cam f/36 + 0.26m split-focus (crisp bullet + Goyal/books) & invoke shocking headshot twist (1268..1344)."""
    b1a_1, b4a_0, b4a_1 = int(C.BEATS["1A_GLOCK_MACRO"][1]), int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1])
    for blk in (cam.data, cam.data.dof):
        _prune_fc(blk, 21, b1a_1, tokens=("aperture_fstop", "focus_distance"))
        _prune_fc(blk, b4a_0 - 1, b4a_1, tokens=("aperture_fstop", "focus_distance"))
    V6CIN.enforce_bulletcam_target_visibility(cam, [(22, b1a_1)], fstop=36.0, restore_fstop=2.4)
    V6CIN.enforce_bulletcam_target_visibility(cam, [(b4a_0, b4a_1)], fstop=36.0, restore_fstop=6.4)
    for f0, f1, rf in ((22, b1a_1, 2.4), (b4a_0, b4a_1, 6.4)):
        for fr in (f0, (f0 + f1) // 2, f1):
            cam.data.dof.focus_distance = 0.26; cam.data.keyframe_insert("dof.focus_distance", frame=fr)
        cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = rf, float(C.dof_dist_at(f1 + 1))
        cam.data.keyframe_insert("dof.aperture_fstop", frame=f1 + 1); cam.data.keyframe_insert("dof.focus_distance", frame=f1 + 1)
    SA.set_fcurve_interp([cam.data, cam.data.dof], "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES), data_paths=("dof.aperture_fstop", "aperture_fstop", "dof.focus_distance", "focus_distance"))

    hero_rig, f_shot, f_end = ctx["hero"]["rig"], int(C.EV["headshot_fire"]), int(C.TOTAL_FRAMES)
    scene.frame_set(f_shot); bpy.context.view_layer.update()
    pb_h = hero_rig.pose.bones.get("head") if hero_rig else None
    q_h0 = pb_h.rotation_quaternion.copy() if pb_h else Quaternion((1.0, 0.0, 0.0, 0.0))
    hs = V6HS.build_shocking_headshot_twist(scene, col, hero_rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=f_end, cam=cam)
    if pb_h is not None:
        _prune_fc(hero_rig, 1, tokens=('pose.bones["head"].rotation_euler',))
        _prune_fc(hero_rig, f_shot + 2, tokens=('pose.bones["head"].rotation_quaternion',))
        pb_h.rotation_mode, prev_q = "QUATERNION", q_h0.copy()
        for fr_s, de in ((f_shot + 2, (0.0, 0.0, 0.0)), (f_shot + 9, (-0.34, 0.24, -0.18)), (min(f_end, f_shot + 24), (-0.22, 0.18, -0.12)), (f_end, (-0.20, 0.16, -0.10))):
            q = (q_h0 @ Euler(de, "XYZ").to_quaternion()).normalized()
            if prev_q.dot(q) < 0.0: q = -q
            prev_q = q.copy(); pb_h.rotation_quaternion = q; pb_h.keyframe_insert("rotation_quaternion", frame=int(fr_s))
        SA.set_fcurve_interp(hero_rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=('pose.bones["head"].rotation_quaternion',))
    return hs


def apply_p14_v6_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], cam: Any, animatic: bool = False) -> dict[str, Any]:
    """Master S3-14 V6R2 Upgrade: chest-mounted 6/8-book stacks, full-frame teardown, 0 blue, f/36 Bullet-Cam & headshot twist."""
    _ = animatic
    scene.frame_start, scene.frame_end = 1, int(C.TOTAL_FRAMES)
    rigs_st = _purge_standalone_rigs_and_tables(scene)
    chest_st = _mount_stacks_directly_on_chest(scene, col, C, ctx)
    xray_st = _upgrade_full_frame_xray_teardown(scene, col, C, ctx)
    hs_st = _lock_bulletcam_and_headshot(scene, col, C, ctx, cam)
    blue_st = _purge_blue_and_warm_lights(scene)
    audit = V6CIN.audit_v6_scene(scene, f_bulletcam=618, f_xray=840, f_headshot=int(C.EV["headshot_fire"]))
    print(f"[S3-14 V6] passed={audit['passed']} fstop={audit['bulletcam_fstop']} lens={audit['vis_circular_lens']} blue={audit['vis_blue_vfx']} hs_ok={audit['headshot_bullet_ok']}", flush=True)
    return {"rigs": rigs_st, "chest": chest_st, "xray": xray_st, "headshot": hs_st, "blue": blue_st, "audit": audit}
