"""build_sandbags_scene.py — Master Blender 5.3.0 Assembler for S3-17 How Many Sandbags Stop a Bullet V1 (<= 350L)."""
from __future__ import annotations

import argparse
import inspect
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_compositor  # noqa: E402

_KEEP_TOKS = (
    "muzzle", "flash", "flame", "fire", "spark", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "cornea", "lash", "iris", "pupil", "eye",
    "sky", "glow", "chain", "force", "optic", "dust", "spall",
)


def _make_subcol(scene: Any, name: str) -> Any:
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _call_builder(mod: Any, candidates: tuple[str, ...], *pos: Any, **kw: Any) -> Any:
    """Resolve and invoke a sibling module builder passing only supported positional & keyword arguments."""
    fn = next((getattr(mod, nm) for nm in candidates if callable(getattr(mod, nm, None))), None)
    if fn is None:
        fn = next((getattr(mod, nm) for nm in dir(mod) if nm.startswith("build_") and callable(getattr(mod, nm))), None)
    if fn is None:
        raise AttributeError(f"No builder entry point found in {mod.__name__} (tried {candidates})")
    sig = inspect.signature(fn)
    params = list(sig.parameters.values())
    has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params)
    has_var_pos = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
    pos_cap = sum(p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD) for p in params)
    use_pos = pos if has_var_pos else pos[:pos_cap]
    used = {p.name for p in params[: len(use_pos)]}
    fkw = {k: v for k, v in kw.items() if k not in used and (has_var_kw or k in sig.parameters)}
    return fn(*use_pos, **fkw)


def _p17_shake_offset(
    f: float, ev: dict[str, int], beats: dict[str, tuple[int, int]], tf: int, cuts: set[int],
) -> tuple[float, float, float]:
    """Damped recoil/impact micro-shake; strictly 0 on Bullet-Cam lock, X-Rays, hard cuts & finale."""
    fi = int(round(f))
    if f <= 1.0 or fi >= tf or fi in cuts or (ev["bullet_cam_2"] <= fi <= beats["2_BULLET_CAM"][1]):
        return (0.0, 0.0, 0.0)
    if any(beats[k][0] <= fi <= beats[k][1] for k in ("3_XRAY_CHAINS", "4_XRAY_STOP", "7A_EMPTY_SACK", "7B_BRICK_GLANCE")):
        return (0.0, 0.0, 0.0)
    ff, sx, sy, sz = float(f), 0.0, 0.0, 0.0
    for f0, dur, amp in (
        (float(ev["shot1_fire"]), 10.0, 0.50), (float(ev["brick_hit_1"]), 8.0, 0.44),
        (float(ev["sandbag_stop_1"]), 8.0, 0.36), (float(ev["brick_hit_2"]), 8.0, 0.44),
        (float(ev["brick_hit_3"]), 8.0, 0.48), (float(ev["brick_shatter"]), 10.0, 0.56),
        (float(ev["shot2_fire"]), 10.0, 0.48), (float(ev["burst_shot_1"]), 8.0, 0.45),
        (float(ev["burst_shot_2"]), 8.0, 0.48), (float(ev["burst_shot_3"]), 9.0, 0.52),
    ):
        if f0 <= ff <= f0 + dur:
            dt, u = ff - f0, (ff - f0) / dur
            env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0014 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0006 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0018 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _audit_camera_cuts(C: Any) -> tuple[int, ...]:
    """Audit `1..TOTAL_FRAMES` for unflagged jumps > 0.30m and return sorted CONSTANT cut pre-frames."""
    cuts, prev_loc, unflagged = set(int(x) for x in C.HARD_CUT_PRE_FRAMES), None, []
    for fr in range(1, int(C.TOTAL_FRAMES) + 1):
        loc = C.camera_pose_tuple(float(fr))[0]
        if prev_loc is not None and (fr - 1) not in cuts and math.dist(prev_loc, loc) > 0.30:
            unflagged.append(fr - 1)
            cuts.add(fr - 1)
        prev_loc = loc
    if unflagged:
        raise ValueError(f"Unflagged camera jump(s) > 0.30m at pre-frames: {unflagged}")
    return tuple(sorted(cuts))


def _build_p17_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 9:16 6-blade `Camera_P17` across `1..TOTAL_FRAMES` with CONSTANT cuts & beat-locked shutter."""
    cam_data = bpy.data.cameras.new("Camera_P17")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = cam_data.sensor_height = float(C.SENSOR_H_MM)
    cam_data.clip_start, cam_data.clip_end = 0.003, 150.0
    p1 = C.camera_pose_tuple(1.0)
    studio_compositor.configure_cinema_dof(
        cam_data, focus_distance=float(p1[4]), fstop=float(p1[3]),
        blades=6, ratio=1.05, rotation_rad=0.22,
    )
    cam_obj = bpy.data.objects.new("Camera_P17", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42

    tf, ev, b = int(C.TOTAL_FRAMES), dict(C.EV), dict(C.BEATS)
    shutter_map = (
        ("1A_GLOCK_MACRO", 0.42), ("1B_BRICK_VS_BAG", 0.40), ("1C_BRICK_CHIPS", 0.42),
        ("2_BULLET_CAM", 0.58), ("3_XRAY_CHAINS", 0.06), ("4_XRAY_STOP", 0.06),
        ("5_REPEAT_HOLE", 0.44), ("6_SAND_POUR", 0.40), ("7A_EMPTY_SACK", 0.36), ("7B_BRICK_GLANCE", 0.38),
    )
    for bkey, sh in shutter_map:
        for fr in b[bkey]:
            scene.render.motion_blur_shutter = sh
            scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = _audit_camera_cuts(C)
    cuts_set = set(cuts_tuple)
    dense_w = (
        (1, ev["shot1_fire"] + 20), (ev["brick_hit_1"] - 6, ev["brick_hit_1"] + 12),
        (ev["brick_hit_2"] - 4, ev["brick_shatter"] + 16),
        (ev["shot2_fire"] - 5, b["2_BULLET_CAM"][1]),
        (ev["xray_start"], ev["chains_lock"] + 12),
        (ev["bullet_stop"] - 10, ev["xray_end"] + 6),
        (ev["burst_shot_1"] - 4, ev["burst_shot_3"] + 14),
        (ev["sand_pour_start"] - 4, ev["sand_pour_peak"] + 12),
    )
    kfs = SA.collect_adaptive_keyframes(total_frames=tf, hard_cut_pre_frames=cuts_tuple, base_step=3, dense_windows=dense_w)
    SA.bake_camera_track(
        cam_obj, C.camera_pose_tuple, kfs, hard_cut_pre_frames=cuts_tuple,
        shake_fn=lambda fr: _p17_shake_offset(fr, ev, b, tf, cuts_set),
    )
    SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="BEZIER", handle_type="AUTO_CLAMPED")
    if cuts_tuple:
        SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=cuts_tuple)
    return cam_obj


def _keep_animatic_mat(mat: Any) -> bool:
    if not mat:
        return False
    if any(tok in mat.name.lower() for tok in _KEEP_TOKS):
        return True
    if not (mat.use_nodes and mat.node_tree):
        return False
    for n in mat.node_tree.nodes:
        if n.type in ("BSDF_TRANSPARENT", "BSDF_GLASS", "EMISSION"):
            return True
        if n.type == "BSDF_PRINCIPLED":
            tr, al = n.inputs.get("Transmission Weight") or n.inputs.get("Transmission"), n.inputs.get("Alpha")
            if (tr and tr.default_value > 0.2) or (al and al.default_value < 0.95):
                return True
    return False


def _apply_animatic_clay() -> None:
    """Fast clay override for EEVEE animatics (preserving brick, burlap, sand, gun, hero & X-ray cues)."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72, metal: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    clays = {
        "warm": _mk("Mat_P17_Animatic_Warm", (0.58, 0.50, 0.44, 1.0)),
        "wood": _mk("Mat_P17_Animatic_Wood", (0.48, 0.34, 0.20, 1.0), 0.62),
        "brick": _mk("Mat_P17_Animatic_Brick", (0.64, 0.22, 0.14, 1.0), 0.80),
        "burlap": _mk("Mat_P17_Animatic_Burlap", (0.66, 0.56, 0.38, 1.0), 0.88),
        "sand": _mk("Mat_P17_Animatic_Sand", (0.86, 0.72, 0.42, 1.0), 0.74),
        "dark": _mk("Mat_P17_Animatic_Dark", (0.16, 0.18, 0.22, 1.0), 0.55, 0.25),
        "bullet": _mk("Mat_P17_Animatic_Bullet", (0.95, 0.55, 0.14, 1.0), 0.28, 0.65),
        "ground": _mk("Mat_P17_Animatic_Ground", (0.40, 0.36, 0.30, 1.0), 0.90),
    }
    rules = (
        (("bullet", "casing", "brass", "copper"), "bullet"),
        (("brick", "clay", "terracotta", "chunk"), "brick"),
        (("burlap", "hessian", "sandbag", "sack", "seam"), "burlap"),
        (("sand", "quartz", "grain", "pile", "stream", "pour"), "sand"),
        (("bench", "crate", "wood", "timber", "plank", "post"), "wood"),
        (("glock", "gun", "slide", "barrel", "hair", "rest"), "dark"),
        (("hero", "goyal", "mpfb", "skin", "shirt", "jeans"), "warm"),
    )
    for obj in bpy.data.objects:
        if obj.type not in ("MESH", "CURVE", "FONT"):
            continue
        onm = obj.name.lower()
        for slot in obj.material_slots:
            if _keep_animatic_mat(slot.material):
                continue
            t = f"{onm} {slot.material.name.lower() if slot.material else ''}"
            slot.material = clays[next((ck for toks, ck in rules if any(k in t for k in toks)), "ground")]


def _configure_engine(scene: Any, engine: str, samples: int, animatic: bool) -> str:
    """Configure Cycles OPTIX (`transparent_max_bounces=24`) or EEVEE (`BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`)."""
    req = (engine or "CYCLES").strip().upper()
    engs = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    eng = next((c for c in (req, "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if c in engs), "CYCLES") if "EEVEE" in req else (req if req in engs else "CYCLES")
    scene.render.engine = eng
    if "EEVEE" in eng and hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = min(max(1, int(samples)), 8) if animatic else max(1, int(samples))
        for k, v in (("use_shadows", True), ("use_raytracing", not animatic), ("shadow_ray_count", 1), ("shadow_step_count", 4), ("motion_blur_steps", 1)):
            if hasattr(scene.eevee, k):
                setattr(scene.eevee, k, v)
        if animatic:
            scene.render.use_motion_blur = False
    elif hasattr(scene, "cycles"):
        scene.cycles.samples = max(1, int(samples))
        if hasattr(scene.cycles, "use_light_tree"):
            scene.cycles.use_light_tree = True
        bnc = (14, 4, 2, 2, 6, 0) if animatic else (24, 10, 4, 4, 12, 0)
        (
            scene.cycles.transparent_max_bounces, scene.cycles.max_bounces,
            scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces,
            scene.cycles.transmission_bounces, scene.cycles.volume_bounces,
        ) = bnc
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"
    return eng


def build_scene(
    samples: int = 16,
    scale_pct: int = 100,
    use_8bit: bool = True,
    out_blend: str = "",
    animatic: bool = False,
    engine: str = "CYCLES",
) -> dict[str, Any]:
    """Assemble S3-17 Blender 5.3 AgX Sandbags vs Bullet V1 scene (1440f / 24.00s, 1080x1920 @ 60fps)."""
    import p17_brick_and_sandbag
    import p17_contract as C
    import p17_gun_and_vfx
    import p17_hero_acting
    import p17_range_env
    import p17_xray_sand

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf,
        shutter=0.42, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.frame_start, scene.frame_end, scene.render.fps = 1, tf, fps
    scene.render.resolution_x, scene.render.resolution_y = int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    scene.render.use_persistent_data = False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0

    col_env = _make_subcol(scene, "P17_Range_Env")
    col_gun = _make_subcol(scene, "P17_Gun_VFX")
    col_props = _make_subcol(scene, "P17_Brick_Sandbag")
    col_xray = _make_subcol(scene, "P17_XRay_Sand")
    col_hero = _make_subcol(scene, "P17_Hero_Acting")
    col_cam = _make_subcol(scene, "P17_Camera")

    env = _call_builder(p17_range_env, ("build_range_environment", "build_range_env"), scene, col_env, C=C) or {}
    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.35, glare_size=0.50,
        glare_strength=0.22, dispersion=0.0, vignette_factor=0.10,
    )
    env_root = env.get("env_root") if isinstance(env, dict) else None
    gun = _call_builder(p17_gun_and_vfx, ("build_gun_and_vfx", "build_weapons_and_vfx"), scene, col_gun, C=C, env_root=env_root) or {}
    props = _call_builder(p17_brick_and_sandbag, ("build_brick_and_sandbag", "build_props"), scene, col_props, C=C, env_root=env_root) or {}
    sandbag_obj = (props.get("sandbag_obj") or props.get("sandbag")) if isinstance(props, dict) else None
    bullet_obj = (gun.get("bullet") or gun.get("bullet_obj")) if isinstance(gun, dict) else None
    xray = _call_builder(
        p17_xray_sand, ("build_xray_sand", "build_xray_and_sand"), scene, col_xray,
        sandbag_obj=sandbag_obj, bullet_obj=bullet_obj, C=C,
    ) or {}
    eye_catchlight = env.get("eye_catchlight") if isinstance(env, dict) else None
    eyes_col = (env.get("eyes_only_col") or env.get("eye_ll_col") or env.get("LL_P17_EyesOnly")) if isinstance(env, dict) else None
    hero = _call_builder(
        p17_hero_acting, ("build_hero_acting", "build_hero"), scene, col_hero,
        eye_catchlight=eye_catchlight, eyes_only_col=eyes_col, eye_ll_col=eyes_col, sandbag_obj=sandbag_obj, C=C,
    ) or {}

    cam_obj = _build_p17_camera(scene, col_cam, C)
    if animatic:
        _apply_animatic_clay()
    eng = _configure_engine(scene, engine, samples, animatic)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    if out_blend:
        bp = Path(out_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-17 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} animatic={animatic} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env, "gun": gun, "props": props, "xray": xray, "hero": hero, "camera": cam_obj, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    import p17_contract as C

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", "--out", "--save-blend", dest="out_blend", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False)
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p17_sandbags_frames")
    args = ap.parse_args(argv)
    built = build_scene(
        samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0):
        return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
