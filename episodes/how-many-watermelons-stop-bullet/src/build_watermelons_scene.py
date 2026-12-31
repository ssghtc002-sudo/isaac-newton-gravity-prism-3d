"""build_watermelons_scene.py — Master Blender 5.3.0 Assembler for S3-25 Watermelons Ballistics V7 (<= 330L)."""
from __future__ import annotations

import argparse, math, sys, time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p25_acting_polish as P25ACT  # noqa: E402
import p25_contract as C  # noqa: E402
import p25_env_props_teardown as P25ENV  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_core as W4C  # noqa: E402
import studio_wave4_hero as W4H  # noqa: E402


def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _key_shutter_curve(scene: Any) -> None:
    """Adaptive cinema shutter: 0.42 normal, 0.55 Bullet-Cam, 0.18 Rewind, 0.06 razor cutaway."""
    tf = int(C.TOTAL_FRAMES)
    marks = (
        (1, 0.42), (22, 0.55), (124, 0.55), (125, 0.42), (377, 0.18), (434, 0.18),
        (435, 0.42), (557, 0.55), (582, 0.55), (583, 0.06), (1154, 0.06), (1155, 0.38), (tf, 0.38),
    )
    for fr, sh in marks:
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))


def _animate_macro_lights_along_row(lights: dict[str, Any]) -> None:
    """Track calibrated 1.8W/1.4W diffuse-only cavity lights smoothly across Melons #1-#5 (ZERO white glossy glare boxes!)."""
    f0, f1 = int(C.CUTAWAY_RANGE[0]), int(C.CUTAWAY_RANGE[1])
    key_l, rim_l = lights.get("key"), lights.get("rim")
    if key_l is None or rim_l is None:
        return
    for fr in sorted(set(range(f0, f1 + 1, 16)) | {f0, f1}):
        cy = SA.clamp(C.bullet_pos_at(float(fr))[1], C.MELON_CENTERS_Y[0], C.MELON_CENTERS_Y[-1])
        ctr = Vector((0.0, cy, C.Z_LINE))
        for ob, off in ((key_l, Vector((0.36, -0.22, 0.22))), (rim_l, Vector((0.28, 0.20, 0.12)))):
            ob.location = ctr + off
            ob.rotation_euler = (ctr - ob.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            ob.keyframe_insert("location", frame=fr)
            ob.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp([key_l, rim_l], "BEZIER", handle_type="AUTO_CLAMPED")


def _sculpt_progressive_mushroom_sk(bullet: Any, m_sk: Any) -> None:
    """Enhance copper-jacket Mushroom shape key into unmistakable 5-petal flared bloom (+65% flare, -28% axial crush)."""
    if bullet is None or m_sk is None or not bullet.data:
        return
    L, R = float(C.BULLET_LEN), float(C.BULLET_RAD)
    y_off = 0.5 * L
    for idx, v in enumerate(bullet.data.vertices):
        av = float(v.co.y - y_off)  # -L (heel) .. 0.0 (nose)
        uc, wc = float(v.co.x), float(v.co.z)
        ang = math.atan2(wc, uc)
        rn = SA.clamp(math.hypot(uc, wc) / max(1e-5, R), 0.0, 1.0)
        nose_w = SA.smoothstep(-0.52 * L, -0.04 * L, av)
        petal = 1.0 + 0.14 * math.sin(5.0 * ang + 0.7) + 0.08 * math.cos(10.0 * ang - 1.1)
        da = -0.0044 * (nose_w ** 1.15) * (1.0 + 0.12 * rn * math.sin(5.0 * ang + 1.2))
        rsc = 1.0 + 0.66 * SA.smoothstep(-0.50 * L, -0.18 * L, av) * petal
        m_sk.data[idx].co = Vector((uc * rsc, av + y_off + da, wc * rsc))
    for fr in (1, 682, 756, 826, 864, 930, 966, 1020, 1068, int(C.EV["bullet_stop"]), 1154, int(C.TOTAL_FRAMES)):
        m_sk.value = float(C.bullet_mushroom_at(float(fr)))
        m_sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(bullet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")


def _kill_cavitation_softbox_glare_and_balance_lights(hero: dict[str, Any]) -> None:
    """Kill ALL unlinked AREA softbox reflections inside wet cavitation channel & calm hero forehead frontal fill."""
    ll_hero = bpy.data.collections.get("LL_P25_HeroOnly") or bpy.data.collections.new("LL_P25_HeroOnly")
    for ho in (hero.get("objects") or ()):
        if ho is not None and ho.name not in ll_hero.objects:
            ll_hero.objects.link(ho)
    ll_glock = bpy.data.collections.get("LL_GlockSpecOnly")

    for lo in bpy.data.objects:
        if lo.type != "LIGHT" or lo.data is None or lo.data.type != "AREA":
            continue
        if lo.name == "L_W4_HeroHairRim" and hasattr(lo, "light_linking"):
            lo.light_linking.receiver_collection = ll_hero
            continue
        if lo.name == "L_W4_GlockRim" and ll_glock is not None and hasattr(lo, "light_linking"):
            lo.light_linking.receiver_collection = ll_glock
            continue
        ll_cur = getattr(getattr(lo, "light_linking", None), "receiver_collection", None)
        if ll_cur is None:
            # EVERY fill/cavity AREA light hitting melons MUST have visible_glossy=False & specular_factor=0.0!
            lo.visible_glossy = False
            if hasattr(lo.data, "specular_factor"):
                lo.data.specular_factor = 0.0
            if lo.name == "L_P25_MacroRim":
                if hasattr(lo.data, "diffuse_factor"):
                    lo.data.diffuse_factor = 0.55
            elif lo.name == "L_W4_HeroBaseKey":
                lo.data.energy = 14.0
            elif lo.name == "L_P25_HeroSkyFill":
                lo.data.energy = 9.0


def _apply_animatic_override(scene: Any) -> None:
    """Fast grey-clay EEVEE animatic mode for quick timing checks."""
    mat = bpy.data.materials.get("Mat_P25_AnimaticClay") or bpy.data.materials.new("Mat_P25_AnimaticClay")
    mat.use_nodes = True
    bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is not None:
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.52, 0.54, 0.56, 1.0), 0.72
    if hasattr(scene.view_layers[0], "material_override"):
        scene.view_layers[0].material_override = mat


def _p25_expr_beats() -> list[dict[str, Any]]:
    """Tuned S3-25 acting arc: natural flinch wince, active 5-melon drop tracking & calm warm relief smirk."""
    return [
        {"frame": 1, "mood": "curious", "jaw": 0.0},
        {"frame": 122, "mood": "tense", "jaw": 0.0},
        {"frame": 136, "mood": "flinch", "head": (-6.8, 0.8, 1.6), "neck": (-3.4, 0.0, 0.0), "spine": (-6.8, 0.0, 0.0), "jaw": 3.0, "lid": 8.0, "facs": {"FACS_BrowFurrow": 0.76, "FACS_LipPress": 0.42, "FACS_NeckTension": 0.62, "FACS_JawOpen_Gasp": 0.06}},
        {"frame": 190, "mood": "curious", "head": (-2.4, -1.2, 2.8), "neck": (-1.0, 0.0, 1.0), "spine": (-2.2, 0.0, 0.5), "jaw": 3.6, "lid": 0.4, "facs": {"FACS_BrowUp_Inner": 0.48, "FACS_BrowUp_Outer": 0.44, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_JawOpen_Gasp": 0.10, "FACS_Smirk_Cheeky": 0.0}},
        {"frame": 240, "mood": "curious", "head": (0.8, -0.6, 2.2), "jaw": 1.2, "lid": 0.6, "facs": {"FACS_BrowUp_Outer": 0.30, "FACS_Smirk_Cheeky": 0.14, "FACS_JawOpen_Gasp": 0.02}},
        {"frame": 438, "mood": "curious", "head": (3.2, -1.8, 6.4), "neck": (1.2, 0.0, 2.2), "spine": (1.8, 0.0, 1.2), "jaw": 0.0, "lid": 0.4},
        {"frame": 468, "mood": "curious", "head": (4.8, -0.5, 2.2), "neck": (1.6, 0.0, 0.8), "spine": (1.4, 0.0, 0.5), "jaw": 0.0, "lid": 0.6},
        {"frame": 498, "mood": "tense", "head": (5.8, 0.8, -2.6), "neck": (2.0, 0.0, -0.8), "spine": (0.8, 0.0, -0.4), "jaw": 0.0, "lid": 1.8},
        {"frame": 518, "mood": "flinch", "head": (-4.5, 1.2, -4.2), "neck": (-2.4, 0.0, -1.2), "spine": (-4.8, 0.0, -0.8), "jaw": 2.2, "lid": 7.5, "facs": {"FACS_BrowFurrow": 0.62, "FACS_LipPress": 0.38, "FACS_JawOpen_Gasp": 0.05}},
        {"frame": 534, "mood": "tense", "head": (2.2, 0.4, -1.6), "neck": (0.8, 0.0, -0.4), "spine": (-0.8, 0.0, 0.0), "jaw": 0.0, "lid": 1.6},
        {"frame": 1097, "mood": "relief", "jaw": 0.0, "lid": 1.0, "facs": {"FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
        {"frame": 1156, "mood": "relief", "head": (1.2, 0.8, 3.6), "neck": (0.4, 0.0, 1.2), "spine": (1.0, 0.0, 0.8), "jaw": 0.0, "lid": 1.0, "facs": {"FACS_Smirk_Cheeky": 0.46, "FACS_BrowUp_Outer": 0.24, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
        {"frame": 1198, "mood": "relief_smirk", "head": (-0.8, 1.5, 5.0), "neck": (0.2, 0.0, 1.6), "spine": (0.8, 0.0, 1.2), "jaw": 0.0, "lid": 1.2, "facs": {"FACS_Smirk_Cheeky": 0.78, "FACS_Smile_Big": 0.18, "FACS_BrowUp_Outer": 0.30, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
        {"frame": 1240, "mood": "smirk", "head": (-0.5, 1.2, 4.4), "neck": (0.1, 0.0, 1.4), "spine": (0.6, 0.0, 1.0), "jaw": 0.0, "lid": 1.0, "facs": {"FACS_Smirk_Cheeky": 0.76, "FACS_Smile_Big": 0.16, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
    ]


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True, out_blend: str = "", animatic: bool = False, engine: str = "CYCLES",
) -> dict[str, Any]:
    """Build complete S3-25 V7 Watermelons Ballistics 3D scene in Blender 5.3.0."""
    t0 = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = int(C.FPS), 1.0
    scene.frame_start, scene.frame_end, scene.frame_current = 1, int(C.TOTAL_FRAMES), 1
    scene.render.use_motion_blur = True

    env_col = _ensure_col(scene, "Env_P25_Range")
    prop_col = _ensure_col(scene, "Props_P25_Watermelons")
    gun_col = _ensure_col(scene, "Gun_P25_Glock")
    hero_col = _ensure_col(scene, "Hero_P25_Actor")
    cam_col = _ensure_col(scene, "Cam_P25_Cinema")

    # 1. Bright sunlit backyard range (ZERO Play-Doh trees!), pale-pine cradles, Subsurf-L2 melons & continuous radial cutaway
    props = P25ENV.build_p25_env_and_props(scene, env_col, prop_col, C)

    # 2. Exact collinear GOYAL S MO Glock 9mm, Ransom Rest, 0ms flash, brass, 144-seg bullet + progressive mushrooming
    gun = W4C.build_wave4_gun_and_bullet(
        scene, gun_col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=C.BULLET_VIS_RANGES, table_z=C.Z_TABLE, prefix="P25", add_mushroom_sk="Mushroom",
    )
    _sculpt_progressive_mushroom_sk(gun["bullet"], gun.get("mushroom_sk"))

    # 3. 9:16 VERTICAL cinema camera with 6-blade DoF, roll baker, dense windows & CONSTANT hard cuts
    dense_w = [
        (1, 34), (124, 152), (190, 204), (374, 434), (534, 588),
        (750, 772), (858, 876), (980, 1008), (1090, 1154), (1240, 1264),
    ]
    cam = W4C.build_wave4_camera(scene, cam_col, C, dense_windows=dense_w, name="Camera_P25")
    _key_shutter_curve(scene)

    # 4. Calibrated V7 1.8W/1.4W/2.4W macro cavity lights strictly diffuse-only on melons (ZERO white softbox glare boxes!)
    cavity_lights = W4C.build_wave4_macro_cavity_lights(
        scene, prop_col, center=(0.0, C.MELON_CENTERS_Y[2], C.Z_LINE),
        key_w=1.8, rim_w=1.4, bullet_rim_w=2.4, active_range=C.CUTAWAY_RANGE,
        prefix="P25", bullet_tracker=gun["bullet_tracker"],
    )
    _animate_macro_lights_along_row(cavity_lights)

    # 5. Photoreal Hero (`rugged_chestnut`, olive Henley) + V7 headshot + coaxial sky-through-hole & binocular eye polish
    hero = W4H.build_wave4_hero_with_headshot(
        scene, hero_col, C,
        hero_pos=C.HERO_POS, archetype="rugged_chestnut", shirt_rgb=(0.09, 0.14, 0.055),
        gaze_fn=C.hero_gaze_target_at, expr_beats=_p25_expr_beats(),
        headshot_frame=int(C.EV["headshot_fire"]), cam_obj=cam,
        keep_prop_objs=[props["melon5_intact"]], yaw_rad=0.0,
    )
    _kill_cavitation_softbox_glare_and_balance_lights(hero)
    polish_info = P25ACT.polish_p25_hero_and_headshot(scene, hero, cam, C, int(C.EV["headshot_fire"]))

    # 6. AgX - Punchy compositor + Cycles 5.3 OptiX lock (or EEVEE animatic mode)
    render_info = W4C.finalize_wave4_render(scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy")
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if animatic or "EEVEE" in str(engine or "CYCLES").upper():
        scene.render.engine = "BLENDER_EEVEE"
        if animatic:
            _apply_animatic_override(scene)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    if out_blend:
        out_p = Path(out_blend).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out_p))

    return {
        "episode": C.EPISODE_SLUG, "total_frames": int(C.TOTAL_FRAMES), "elapsed_s": round(time.perf_counter() - t0, 2),
        "ray_err_mm": float(gun["ray_err_mm"]), "render": render_info, "polish": polish_info,
        "headshot_ray_hit": bool((hero.get("headshot") or {}).get("ray_hit", True)),
        "objects": len(bpy.data.objects), "materials": len(bpy.data.materials),
        "hdri": props["env"].get("hdri", ""), "out_blend": out_blend,
    }


def _run_dry_probe(info: dict[str, Any]) -> None:
    """Zero-render local 3D probe verifying EVERY qa3 micro-fix (radial cutaway, zero origami/trees/glare, mushroom, sky-hole)."""
    scene = bpy.context.scene
    assert info["ray_err_mm"] <= 0.1, f"Act-1 collinear ray error {info['ray_err_mm']:.4f}mm > 0.1mm"
    # 1. ZERO Play-Doh sphere trees, ZERO origami splash wings, ZERO unlinked glossy AREA softbox glare!
    for bad in ("Env_P25_TreeRow", "Env_P25_OrganicFoliage"):
        assert bpy.data.objects.get(bad) is None, f"Play-Doh foliage {bad} still present!"
    bad_sheets = [o.name for o in bpy.data.objects if "SpraySheet" in o.name or "CutSheet" in o.name]
    assert not bad_sheets, f"Origami splash sheets still present: {bad_sheets[:4]}"
    for lo in bpy.data.objects:
        if lo.type == "LIGHT" and lo.data.type == "AREA":
            ll = getattr(getattr(lo, "light_linking", None), "receiver_collection", None)
            assert ll is not None or not lo.visible_glossy, f"Unlinked AREA light {lo.name} still has visible_glossy=True!"

    cradle = bpy.data.objects.get("Env_P25_MelonCradle")
    m1 = bpy.data.objects.get("Hero_P25_Melon1_Intact")
    m5 = bpy.data.objects.get("Hero_P25_Melon5_Intact")
    tube = bpy.data.objects.get("V7_HeadHole_Tube")
    bul = bpy.data.objects.get("Hero_P25_Bullet")
    cm1 = bpy.data.objects.get("Hero_P25_CutMelon_1")
    cm5 = bpy.data.objects.get("Hero_P25_CutMelon_5")
    rig = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    assert all(x is not None for x in (cradle, m1, m5, tube, bul, cm1, cm5, rig)), "Missing critical S3-25 objects!"
    assert any(m.type == "SUBSURF" and m.render_levels >= 2 for m in cm1.modifiers), "CutMelon missing Subsurf L2!"
    assert bpy.data.materials.get("Mat_P25_CutawayUnified") is not None, "Missing continuous radial cutaway shader!"

    # 2. Melon elevation, cradle persistence, exact nose contact at f=134 & f=582, progressive mushroom 0->1
    scene.frame_set(1); bpy.context.view_layer.update()
    clr_mm = (min((m1.matrix_world @ v.co).z for v in m1.data.vertices) - C.Z_TABLE) * 1000.0
    assert 8.0 <= clr_mm <= 10.5, f"Melon clearance {clr_mm:.2f}mm outside [8.0, 10.5]mm!"
    for fr in (134, 582):
        nose_y = C.bullet_pos_at(float(fr))[1] + 0.5 * C.BULLET_LEN
        assert abs(nose_y) <= 0.004, f"f={fr}: bullet nose_y={nose_y:+.4f}m not contacting front rind y=0!"
    m_sk = bul.data.shape_keys.key_blocks["Mushroom"]
    scene.frame_set(680); bpy.context.view_layer.update(); assert m_sk.value <= 0.02, f"f=680 mushroom={m_sk.value}"
    scene.frame_set(1097); bpy.context.view_layer.update(); assert m_sk.value >= 0.99, f"f=1097 mushroom={m_sk.value}"
    for fr in (1, 160, 480, 750, 1185, int(C.TOTAL_FRAMES)):
        scene.frame_set(fr); bpy.context.view_layer.update(); assert not cradle.hide_render, f"Cradle hidden at f={fr}!"

    # 3. Wrists clear of bench, binocular eye convergence, cutaway bullet unoccluded & jaw <= 14 deg
    for fr in (134, 196, 480, 1185, 1240):
        scene.frame_set(fr); bpy.context.view_layer.update()
        wy = min((rig.matrix_world @ rig.pose.bones["wrist.L"].head).y, (rig.matrix_world @ rig.pose.bones["wrist.R"].head).y)
        assert wy >= C.BENCH_Y1 + 0.14, f"f={fr}: wrist clips bench ({wy:.3f})"
    for fr in (196, 1185, 1220):
        scene.frame_set(fr); bpy.context.view_layer.update()
        dl = ((rig.matrix_world @ rig.pose.bones["eye.L"].matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
        dr = ((rig.matrix_world @ rig.pose.bones["eye.R"].matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
        assert dl.x < dr.x, f"f={fr}: eyes walleyed!"
    cam = scene.camera
    for fr in (660, 864, 1050, 1097, 1154):
        scene.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        cp, bp = cam.matrix_world.translation, bul.matrix_world.translation
        hit, _, _, _, hobj, _ = scene.ray_cast(deps, cp, (bp - cp).normalized(), distance=(bp - cp).length + 0.05)
        assert not bul.hide_render and hit and hobj == bul, f"f={fr}: Cutaway bullet occluded by {hobj.name if hobj else None}!"
        if fr == 1050:
            assert cm5.data.shape_keys.key_blocks["Carve_0"].value >= 0.99, "f=1050: M5 front pith unbreached!"
    for fr in (176, 196, 1254, 1300):
        scene.frame_set(fr); bpy.context.view_layer.update()
        assert math.degrees(rig.pose.bones["jaw"].rotation_quaternion.angle) <= 14.0, f"f={fr}: jaw > 14deg!"

    # 4. STRICT FULL-PATH CAMERA-TO-HOLE SKY RAYCAST at f=1252 & f=1320 (ZERO tube wall hit + NONE pure sky behind!)
    ax = bpy.data.objects.get("V7_HeadHole_Axis")
    for fr in (1252, 1280, int(C.TOTAL_FRAMES)):
        scene.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        p_mid, c_p = ax.matrix_world.translation, cam.matrix_world.translation
        ax_dir = (ax.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        rd = (p_mid - c_p).normalized()
        ang = math.degrees(rd.angle(ax_dir))
        assert ang <= 2.0 and rd.z >= 0.06, f"f={fr}: Forehead tunnel misaligned (ang={ang:.2f}deg, rd.z={rd.z:+.3f})!"
        cur, blockers = c_p.copy(), []
        for _ in range(12):
            ok, loc, _, _, obj, _ = scene.ray_cast(deps, cur, rd, distance=40.0)
            if not ok:
                break
            nm_l = obj.name.lower()
            is_cut_shell = any(k in nm_l for k in ("driver_body", "scalpcap", "hair", "headshock_exit"))
            if not is_cut_shell:
                blockers.append(obj.name)
            elif "scalpcap" in nm_l or "driver_body" in nm_l:
                assert any(m and m.use_nodes and any(n.name == "V7HH_CutMix" for n in m.node_tree.nodes) for m in obj.data.materials), f"{obj.name} missing V7HH_CutMix!"
            cur = loc + rd * 0.002
        ok_bg, _, _, _, obj_bg, _ = scene.ray_cast(deps, p_mid + rd * 0.20, rd, distance=40.0)
        assert not blockers and not ok_bg, f"f={fr}: Forehead sky hole blocked by {blockers or (obj_bg.name if obj_bg else None)}!"
    assert not m5.hide_render and not tube.hide_render, "Final-frame visibility pop on Melon #5 or V7_HeadHole_Tube!"
    print(f"[P25 DRY-RUN 100% PASS] objs={info['objects']} mats={info['materials']} ray={info['ray_err_mm']:.4f}mm clr={clr_mm:.1f}mm mush=1.00 sky_hole=PURE_SKY(ang<=2deg) ({info['elapsed_s']:.2f}s)", flush=True)


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []) if argv is None else list(argv)
    ap = argparse.ArgumentParser(description="Build S3-25 Watermelons Ballistics V7 Blender 5.3 scene.")
    ap.add_argument("--dry-run", action="store_true", help="Build + run <1s local 3D probes (ZERO local render).")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale-pct", type=int, default=100)
    ap.add_argument("--out-blend", type=str, default="")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", type=str, default="CYCLES")
    args = ap.parse_args(raw)
    info = build_scene(samples=args.samples, scale_pct=args.scale_pct, out_blend=args.out_blend, animatic=args.animatic, engine=args.engine)
    if args.dry_run:
        _run_dry_probe(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
