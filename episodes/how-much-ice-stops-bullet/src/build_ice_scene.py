"""build_ice_scene.py — V7 Overhaul Blender 5.3.0 Master Assembler for S3-22 `how-much-ice-stops-bullet` (<= 255L)."""
from __future__ import annotations

import argparse, os, sys, time
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p22_contract as C  # noqa: E402
import p22_env_props_teardown as P22ENV  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_core as W4CORE  # noqa: E402
import studio_wave4_hero as W4HERO  # noqa: E402

_KEEP_TOKS = ("muzzle", "flash", "ice", "snow", "crack", "frost", "eye", "cornea", "lash", "led", "freezer", "bullet", "slipstream", "shimmer")


def _animate_bullet_mushroom(gun_info: dict[str, Any]) -> None:
    """Widen 9mm mushroom flare 1.25x & keyframe flattening (`0->1` peaking at 'the nose into slush' f735..885)."""
    bullet, sk_ref = gun_info.get("bullet"), gun_info.get("mushroom_sk")
    if bullet is None or not sk_ref or not getattr(bullet.data, "shape_keys", None):
        return
    kb = sk_ref if hasattr(sk_ref, "value") else bullet.data.shape_keys.key_blocks.get(str(sk_ref))
    basis = bullet.data.shape_keys.key_blocks.get("Basis")
    if kb is None:
        return
    if basis is not None and len(basis.data) == len(kb.data):
        y_floor = 0.5 * C.BULLET_LEN - 0.34 * C.BULLET_LEN
        for b_pt, m_pt in zip(basis.data, kb.data):
            b0, m0 = b_pt.co, m_pt.co
            dx, dy, dz = m0.x - b0.x, m0.y - b0.y, m0.z - b0.z
            m_pt.co = (b0.x + 1.48 * dx, max(y_floor, b0.y + 1.22 * dy) if dy < -1e-6 else m0.y, b0.z + 1.48 * dz)
    f0, f1 = int(C.EV["teardown_start"]), int(C.EV["bullet_stop"])
    for fr in sorted(set(range(f0, f1 + 1, 12)) | {1, f0 - 1, f0, 672, 765, 816, 840, 885, 942, f1, C.TOTAL_FRAMES}):
        kb.value = float(C.bullet_mushroom_at(float(fr)))
        kb.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(bullet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")


def _keyframe_shutter_profile(scene: Any) -> None:
    """Lock adaptive motion blur shutter: 0.42 normal, 0.56 Bullet-Cam, 0.16 rewind, 0.04 cutaway, 0.08 arrest orbit."""
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    for fr, sh in (
        (1, 0.42), (21, 0.42), (22, 0.56), (74, 0.56), (75, 0.42),
        (363, 0.16), (416, 0.16), (417, 0.42), (546, 0.56), (574, 0.56),
        (575, 0.04), (944, 0.04), (945, 0.08), (1114, 0.08), (1115, 0.42), (C.TOTAL_FRAMES, 0.42),
    ):
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))


def _apply_animatic_clay() -> None:
    """Replace heavy non-optical opaque shaders with clean matte clay for fast EEVEE timing animatics."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72) -> Any:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = rgba, rough
        return m

    clays = {
        "warm": _mk("Mat_P22_ClayWarm", (0.58, 0.50, 0.44, 1.0)),
        "cool": _mk("Mat_P22_ClayCool", (0.34, 0.42, 0.50, 1.0)),
        "dark": _mk("Mat_P22_ClayDark", (0.16, 0.19, 0.24, 1.0)),
    }
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.material_slots:
            continue
        onm = ob.name.lower()
        for sl in ob.material_slots:
            mnm = sl.material.name.lower() if sl.material else ""
            if any(t in onm or t in mnm for t in _KEEP_TOKS):
                continue
            sl.material = clays["warm"] if any(k in onm for k in ("hero", "driver", "shirt", "body")) else (
                clays["dark"] if any(k in onm for k in ("glock", "gun", "rest", "vise")) else clays["cool"]
            )


def _configure_engine(scene: Any, engine: str, samples: int, animatic: bool, use_8bit: bool) -> str:
    req = (engine or "CYCLES").strip().upper()
    engs = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    eng = next((c for c in (req, "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if c in engs), "CYCLES") if "EEVEE" in req else (req if req in engs else "CYCLES")
    scene.render.engine = eng
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if "EEVEE" in eng and hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = min(max(1, int(samples)), 8) if animatic else max(1, int(samples))
        for k, v in (("use_shadows", True), ("use_raytracing", not animatic), ("motion_blur_steps", 1)):
            if hasattr(scene.eevee, k):
                setattr(scene.eevee, k, v)
        if animatic:
            scene.render.use_motion_blur = False
    elif hasattr(scene, "cycles"):
        c = scene.cycles
        c.samples = max(1, int(samples))
        c.transparent_max_bounces = max(32, int(c.transparent_max_bounces))
        c.transmission_bounces = 10 if animatic else max(24, int(c.transmission_bounces))
        c.max_bounces = 8 if animatic else max(32, int(c.max_bounces))
        c.glossy_bounces = 4 if animatic else max(10, int(c.glossy_bounces))
        c.volume_bounces = 0 if animatic else 2
        c.blur_glossy = 0.0
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"
    return eng


def _add_ice_glacial_accent_light(
    col: Any, C: Any, macro_lights: dict[str, Any], env_pkg: dict[str, Any], bullet_obj: Any,
) -> Any:
    """Light-link cutaway macro/glacial lights strictly to LL_P22_CutawayCore (ZERO milky diffuse splash on flat optical ice!)."""
    import math
    from mathutils import Vector  # type: ignore[import-not-found]
    ll_core = bpy.data.collections.get("LL_P22_CutawayCore") or bpy.data.collections.new("LL_P22_CutawayCore")
    core_objs = [env_pkg.get("snow_plug"), env_pkg.get("nose_slush_cap"), bullet_obj] + list(env_pkg.get("crack_fins") or ()) + list(env_pkg.get("ice_chips") or ()) + list(env_pkg.get("nose_cracks") or ())
    for ob in core_objs:
        if ob is not None and ob.name not in ll_core.objects:
            ll_core.objects.link(ob)
    for k, kelv, en in (("key", 5000.0, 1.4), ("rim", 7600.0, 1.8)):
        if (ob := macro_lights.get(k)) is not None and ob.data is not None:
            if hasattr(ob.data, "temperature"):
                ob.data.temperature = float(kelv)
            ob.visible_glossy = False
            ob.visible_transmission = False
            if hasattr(ob, "light_linking"):
                ob.light_linking.receiver_collection = ll_core
            if ob.data.animation_data and ob.data.animation_data.action:
                for fc in SA.iter_action_fcurves(ob.data.animation_data.action, getattr(ob.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points:
                            if kp.co.y > 0.01:
                                kp.co.y = kp.handle_left.y = kp.handle_right.y = float(en)
                        fc.update()
    nm = "L_P22_IceGlacialAccent"
    if (old := bpy.data.objects.get(nm)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(f"{nm}_Data", type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.24, 0.56, 1.5
    for a, v in (("use_temperature", True), ("temperature", 7600.0), ("color", (1.0, 1.0, 1.0)),
                 ("spread", math.radians(62.0)), ("diffuse_factor", 0.85), ("specular_factor", 0.35)):
        if hasattr(ld, a):
            setattr(ld, a, v)
    lo = bpy.data.objects.new(nm, ld)
    loc, tgt = Vector((0.14, C.Y_BLOCK24_CTR, C.Z_LINE + 0.26)), Vector((0.0, C.Y_BLOCK24_CTR, C.Z_LINE))
    lo.location = loc
    lo.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    if hasattr(lo, "visible_volume_scatter"):
        lo.visible_volume_scatter = False
    if hasattr(lo, "light_linking"):
        lo.light_linking.receiver_collection = ll_core
    col.objects.link(lo)
    SA.keyframe_visibility(lo, [(int(C.EV["teardown_start"]), 1114)], total_frames=C.STACK_DROP_FRAME)
    return lo


def _pitch_bulletcam1_crown_safe(scene: Any, cam: Any, C: Any, pitch_deg: float = 1.6) -> None:
    """Smoothly pitch Bullet-Cam 1 (+1.6deg local X across f=45..74) so hero crown stays <= 0.86 at f=73..74."""
    import math
    from mathutils import Matrix  # type: ignore[import-not-found]
    qs = {}
    for fr in range(45, 75):
        scene.frame_set(fr); bpy.context.view_layer.update()
        w = C.smoothstep(45.0, 74.0, float(fr))
        q = cam.rotation_quaternion.copy().normalized()
        qs[fr] = (q @ Matrix.Rotation(math.radians(float(pitch_deg) * w), 3, "X").to_quaternion()).normalized()
    prev = None
    for fr in range(45, 75):
        q = qs[fr]
        if prev is not None and prev.dot(q) < 0.0:
            q = -q
        prev = q.copy()
        cam.rotation_quaternion = q
        cam.keyframe_insert("rotation_quaternion", frame=fr)
    SA.set_fcurve_interp(cam, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(cam, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))


def _add_relief_elbow_weight_shift(scene: Any, hero_info: dict[str, Any], C: Any) -> None:
    """Layer subtle relaxed elbow bend & shoulder weight shift strictly inside f=1115..1204 (f=1207..1284 untouched)."""
    import math
    from mathutils import Euler  # type: ignore[import-not-found]
    rig = hero_info.get("rig")
    if rig is None or rig.type != "ARMATURE":
        return
    deltas = (
        ("clavicle.L", (0.0, 1.4, 0.4)), ("clavicle.R", (0.0, -2.2, -0.6)),
        ("upperarm01.L", (-2.6, 2.2, 2.4)), ("lowerarm01.L", (8.5, 0.0, 1.8)), ("lowerarm02.L", (0.0, 3.0, 0.0)),
        ("upperarm01.R", (3.2, -2.6, -2.8)), ("lowerarm01.R", (11.0, 0.0, -2.2)), ("lowerarm02.R", (0.0, -4.5, 0.0)),
    )
    kfs = sorted(set(range(1114, 1207, 4)) | {1114, 1115, 1140, 1152, 1170, 1185, 1200, 1204, 1206})
    baked: dict[int, dict[str, Any]] = {}
    for fr in kfs:
        scene.frame_set(fr); bpy.context.view_layer.update()
        baked[fr] = {bn: rig.pose.bones[bn].rotation_quaternion.copy().normalized() for bn, _ in deltas if bn in rig.pose.bones}
    pq: dict[str, Any] = {}
    for fr in kfs:
        w = C.smoothstep(1114.0, 1144.0, float(fr)) * (1.0 - C.smoothstep(1188.0, 1206.0, float(fr)))
        for bn, (dx, dy, dz) in deltas:
            if bn not in baked[fr] or bn not in rig.data.bones:
                continue
            mr = rig.data.bones[bn].matrix_local.to_3x3()
            dq = (mr.inverted() @ Euler((math.radians(dx * w), math.radians(dy * w), math.radians(dz * w)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
            q = (dq @ baked[fr][bn]).normalized()
            if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
                q = -q
            pq[bn] = q.copy()
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))


def _tune_hero_shirt_navy(hero_info: dict[str, Any]) -> None:
    """Keep 2K UV cloth PBR graph intact while deepening hero shirt to dark moody navy/slate (zero chalk-white wash)."""
    shirt = hero_info.get("shirt")
    if shirt is None or not getattr(shirt, "data", None) or not shirt.data.materials:
        return
    mat = shirt.data.materials[0]
    if mat is None or mat.node_tree is None:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    for nd in nt.nodes:
        if nd.type == "HUE_SAT" and nd.inputs["Color"].is_linked:
            nd.inputs["Saturation"].default_value = 0.94
            nd.inputs["Value"].default_value = 0.78
        elif nd.name == "V5_Cloth_SheenTint" and nd.type == "MIX" and not nd.inputs[6].is_linked:
            nd.inputs[6].default_value = (0.09, 0.15, 0.25, 1.0)
    if bsdf is not None and "Sheen Weight" in bsdf.inputs and not bsdf.inputs["Sheen Weight"].is_linked:
        bsdf.inputs["Sheen Weight"].default_value = 0.22


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES",
) -> dict[str, Any]:
    """Build complete S3-22 V7 Overhaul Blender 5.3 scene (1284f / 21.40s, 1080x1920 @ 60fps)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection
    scene.frame_start, scene.frame_end, scene.render.fps = 1, int(C.TOTAL_FRAMES), int(C.FPS)

    env_pkg = P22ENV.build_p22_env_props_teardown(scene, col, C)
    gun_info = W4CORE.build_wave4_gun_and_bullet(
        scene, col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_hero_scale_at,
        bullet_vis_ranges=C.bullet_vis_ranges(), table_z=C.Z_BENCH, prefix="P22", add_mushroom_sk="Mushroom",
    )
    _animate_bullet_mushroom(gun_info)

    dense_w = [
        (1, 74), (134, 172), (363, 450), (525, 628),
        (C.EV["bullet_stop"] - 14, C.EV["bullet_stop"] + 14), (1208, 1236),
    ]
    cam = W4CORE.build_wave4_camera(scene, col, C, dense_windows=dense_w, name="Camera_P22")
    _pitch_bulletcam1_crown_safe(scene, cam, C, pitch_deg=1.6)
    _keyframe_shutter_profile(scene)

    macro_lights = W4CORE.build_wave4_macro_cavity_lights(
        scene, col, center=(0.0, C.Y_BLOCK24_CTR, C.Z_LINE),
        key_w=1.4, rim_w=1.8, bullet_rim_w=2.4,
        active_range=(C.EV["teardown_start"], 1114), prefix="P22",
        bullet_tracker=gun_info["bullet_tracker"],
    )
    macro_lights["ice_accent"] = _add_ice_glacial_accent_light(col, C, macro_lights, env_pkg, gun_info["bullet"])
    hero_info = W4HERO.build_wave4_hero_with_headshot(
        scene, col, C,
        hero_pos=C.HERO_ROOT_POS, archetype="clean_espresso", shirt_rgb=(0.012, 0.022, 0.042),
        gaze_fn=C.hero_gaze_at, expr_beats=C.hero_expr_beats(),
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=env_pkg["keep_prop_objs"], yaw_rad=0.0,
    )
    _add_relief_elbow_weight_shift(scene, hero_info, C)
    _tune_hero_shirt_navy(hero_info)
    render_info = W4CORE.finalize_wave4_render(
        scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.15,
        lift=(0.976, 0.992, 1.018, 1.0), gain=(1.012, 1.008, 1.002, 1.0),
    )
    if animatic:
        _apply_animatic_clay()
    eng = _configure_engine(scene, engine=engine, samples=int(samples), animatic=bool(animatic), use_8bit=bool(use_8bit))

    if out_blend:
        bp = Path(out_blend).expanduser().resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp), compress=True)

    summary = {
        "episode": C.SLUG, "total_frames": int(C.TOTAL_FRAMES), "fps": int(C.FPS), "engine": eng,
        "samples": int(samples), "scale_pct": int(scale_pct), "objects": len(bpy.data.objects),
        "ray_err_mm": float(gun_info["ray_err_mm"]), "render": render_info,
        "max_bounces": int(scene.cycles.max_bounces) if hasattr(scene, "cycles") else 0,
        "macro_lights": list(macro_lights.keys()), "headshot": bool(hero_info.get("headshot")),
        "build_s": round(time.time() - t0, 2),
    }
    print(f"[build_ice_scene V7] {summary}", flush=True)
    return {"scene": scene, "camera": cam, "env": env_pkg, "gun": gun_info, "hero": hero_info, "summary": summary}


def _parse_cli() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build S3-22 how-much-ice-stops-bullet Blender 5.3 scene.")
    ap.add_argument("--dry-run", action="store_true", help="Assemble & verify scene without rendering.")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--engine", type=str, default="CYCLES")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--out-blend", type=str, default="")
    return ap.parse_args(argv)


if __name__ == "__main__":
    args = _parse_cli()
    res = build_scene(
        samples=args.samples, scale_pct=args.scale, use_8bit=True,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    if args.dry_run:
        from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
        assert res["summary"]["ray_err_mm"] <= 0.1, f"Collinear ray err too high: {res['summary']['ray_err_mm']}mm"
        assert res["summary"]["max_bounces"] >= 28, f"Cycles max_bounces too low: {res['summary']['max_bounces']}"
        assert bpy.context.scene.camera is not None and res["summary"]["headshot"], "Missing camera or V7 headshot!"
        scn, cam, bul = res["scene"], res["camera"], res["gun"]["bullet"]
        scn.frame_set(575); bpy.context.view_layer.update()
        b_ndc_x = 2.0 * float(world_to_camera_view(scn, cam, bul.matrix_world.translation).x) - 1.0
        vol_scat = sum(1 for m in bpy.data.materials if "ice" in m.name.lower() and m.node_tree for n in m.node_tree.nodes if n.type == "VOLUME_SCATTER")
        assert abs(b_ndc_x) <= 0.80, f"f=575 bullet |NDC X|={abs(b_ndc_x):.3f} > 0.80!"
        assert vol_scat == 0, f"Found {vol_scat} VolumeScatter nodes on ice!"
        print(f"[DRY-RUN PASS] S3-22 ray_err={res['summary']['ray_err_mm']:.4f}mm f575_bul_ndc_x={b_ndc_x:+.3f} ice_vol_scatter={vol_scat} bounces={res['summary']['max_bounces']} objs={res['summary']['objects']}", flush=True)
