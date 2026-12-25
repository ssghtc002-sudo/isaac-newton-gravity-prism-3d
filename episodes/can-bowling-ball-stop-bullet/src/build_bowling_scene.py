"""build_bowling_scene.py — Master Blender 5.3.0 Assembler for S3-15 Bowling Ball vs Bullet V1 (<= 230 lines)."""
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
    "neon", "led", "muzzle", "flash", "flame", "fire", "spark", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "cornea", "lash", "iris", "pupil", "eye", "bulb", "sky", "glow",
)


def _make_subcol(scene: Any, name: str) -> Any:
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _call_builder(fn: Any, *pos: Any, **kw: Any) -> Any:
    """Invoke a sibling module builder passing only supported keyword arguments."""
    sig = inspect.signature(fn)
    has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
    filtered_kw = kw if has_var_kw else {k: v for k, v in kw.items() if k in sig.parameters}
    return fn(*pos, **filtered_kw)


def _p15_shake_offset(f: float, ev: dict[str, int], beats: dict[str, tuple[int, int]], tf: int, cuts: set[int]) -> tuple[float, float, float]:
    """Damped recoil/impact micro-shake; strictly 0 on Bullet-Cam, X-Rays, hard cuts & deadpan finale."""
    fi = int(round(f))
    if f <= 1.0 or fi >= tf or fi in cuts:
        return (0.0, 0.0, 0.0)
    for bkey in ("2_XRAY_9MM_STOP", "4B_MACH_BULLET_CAM", "5A_XRAY_CORE_SNAP", "6C_DEADPAN_PAYOFF"):
        a, b = beats[bkey]
        if a <= fi <= b:
            return (0.0, 0.0, 0.0)
    ff, sx, sy, sz = float(f), 0.0, 0.0, 0.0
    for f0, dur, amp in (
        (float(ev["shot1_fire"]), 10.0, 0.50),
        (float(ev["ball_hit_9mm"]), 9.0, 0.55),
        (float(ev["rifle_fire"]), 10.0, 0.65),
        (float(ev["ball_explode"]), 16.0, 0.85),
        (float(ev["pins_hit"]), 10.0, 0.50),
    ):
        if f0 <= ff <= f0 + dur:
            dt = ff - f0
            u = dt / dur
            env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0014 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0006 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0018 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _effective_fstop_at(f: float, C: Any, wide_bokeh_fstop: float = 0.95) -> float:
    """Use f/0.95 creamy alley bokeh on wide hero beats (1B, 5B); keep macro/X-ray/pin-deck crisp (f/8..18)."""
    fi = int(round(f))
    for bkey in ("1B_HERO_SHIELD", "5B_BALL_CLEAVE_EXPLODE"):
        a, b = C.BEATS[bkey]
        if a <= fi <= b:
            return float(wide_bokeh_fstop)
    return float(C.camera_pose_tuple(f)[3])


def _build_p15_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 9:16 6-blade `Camera_P15` across `1..TOTAL_FRAMES` with CONSTANT cuts & beat-locked shutter."""
    cam_data = bpy.data.cameras.new("Camera_P15")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width, cam_data.sensor_height = 36.0, 36.0
    cam_data.clip_start, cam_data.clip_end = 0.003, 150.0
    p1 = C.camera_pose_tuple(1.0)
    studio_compositor.configure_cinema_dof(
        cam_data, focus_distance=float(p1[4]), fstop=_effective_fstop_at(1.0, C),
        blades=6, ratio=1.05, rotation_rad=0.22,
    )
    cam_obj = bpy.data.objects.new("Camera_P15", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42

    tf, ev, b = int(C.TOTAL_FRAMES), dict(C.EV), dict(C.BEATS)
    shutter_map = (
        ("1A_GLOCK_MACRO", 0.42), ("1B_HERO_SHIELD", 0.40), ("1C_9MM_CRACK_SHELL", 0.24),
        ("2_XRAY_9MM_STOP", 0.06), ("3_SWAP_RIFLE", 0.40), ("4A_RIFLE_BLAST", 0.48),
        ("4B_MACH_BULLET_CAM", 0.58), ("5A_XRAY_CORE_SNAP", 0.06), ("5B_BALL_CLEAVE_EXPLODE", 0.45),
        ("6A_HALVES_ROLL_LANE", 0.45), ("6B_SEVEN_TEN_STRIKE", 0.42), ("6C_DEADPAN_PAYOFF", 0.36),
    )
    for bkey, sh in shutter_map:
        f0, f1 = b[bkey]
        for fr in (f0, f1):
            scene.render.motion_blur_shutter = sh
            scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = tuple(int(x) for x in C.HARD_CUT_PRE_FRAMES)
    cuts_set = set(cuts_tuple)

    def _pose_at(f: float) -> tuple[Any, Any, float, float, float, float]:
        loc, tgt, lens_mm, _, focus_dist, roll_deg = C.camera_pose_tuple(f)
        return (loc, tgt, float(lens_mm), _effective_fstop_at(f, C), float(focus_dist), float(roll_deg))

    dense_w = (
        (1, ev["shot1_fire"] + 22),
        (ev["ball_hit_9mm"] - 4, ev["ball_hit_9mm"] + 16),
        b["2_XRAY_9MM_STOP"],
        (ev["rifle_fire"] - 4, b["4B_MACH_BULLET_CAM"][1]),
        b["5A_XRAY_CORE_SNAP"],
        (ev["ball_explode"] - 8, ev["ball_explode"] + 34),
        (ev["pins_hit"] - 6, ev["pins_hit"] + 24),
    )
    kfs = SA.collect_adaptive_keyframes(total_frames=tf, hard_cut_pre_frames=cuts_tuple, base_step=3, dense_windows=dense_w)
    SA.bake_camera_track(
        cam_obj, _pose_at, kfs, hard_cut_pre_frames=cuts_tuple,
        shake_fn=lambda fr: _p15_shake_offset(fr, ev, b, tf, cuts_set),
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
            tr = n.inputs.get("Transmission Weight") or n.inputs.get("Transmission")
            al = n.inputs.get("Alpha")
            if (tr and tr.default_value > 0.2) or (al and al.default_value < 0.95):
                return True
    return False


def _apply_animatic_clay() -> None:
    """Fast clay override for EEVEE animatics (preserving neon, muzzle, bullet, ball contrast & X-ray)."""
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
        "warm": _mk("Mat_P15_Animatic_Warm", (0.58, 0.52, 0.46, 1.0)),
        "lane": _mk("Mat_P15_Animatic_Lane", (0.68, 0.50, 0.28, 1.0), 0.45),
        "ball": _mk("Mat_P15_Animatic_Ball", (0.14, 0.26, 0.62, 1.0), 0.30),
        "pin": _mk("Mat_P15_Animatic_Pin", (0.90, 0.88, 0.84, 1.0), 0.40),
        "dark": _mk("Mat_P15_Animatic_Dark", (0.18, 0.20, 0.24, 1.0), 0.55, 0.25),
        "bullet": _mk("Mat_P15_Animatic_Bullet", (0.95, 0.55, 0.14, 1.0), 0.28, 0.65),
        "cool": _mk("Mat_P15_Animatic_Cool", (0.32, 0.36, 0.42, 1.0)),
    }
    for obj in bpy.data.objects:
        if obj.type not in ("MESH", "CURVE", "FONT"):
            continue
        onm = obj.name.lower()
        for slot in obj.material_slots:
            if _keep_animatic_mat(slot.material):
                continue
            t = f"{onm} {slot.material.name.lower() if slot.material else ''}"
            if any(k in t for k in ("bullet", "casing", "brass", "copper")):
                slot.material = clays["bullet"]
            elif any(k in t for k in ("pin", "neck_stripe")):
                slot.material = clays["pin"]
            elif any(k in t for k in ("ball", "core", "coverstock", "half", "chunk")):
                slot.material = clays["ball"]
            elif any(k in t for k in ("lane", "maple", "floor", "approach")):
                slot.material = clays["lane"]
            elif any(k in t for k in ("glock", "rifle", "m4", "gun", "slide", "barrel", "hair")):
                slot.material = clays["dark"]
            else:
                slot.material = clays["warm"] if any(k in t for k in ("hero", "goyal", "mpfb", "skin", "shirt")) else clays["cool"]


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
    """Assemble S3-15 Blender 5.3 AgX Bowling Ball vs Bullet V1 scene (1440f / 24.00s, 1080x1920 @ 60fps)."""
    import p15_alley_env
    import p15_ball_and_pins
    import p15_contract as C
    import p15_hero_acting
    import p15_weapons_vfx
    import p15_xray_core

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

    col_env = _make_subcol(scene, "P15_Alley_Env")
    col_wep = _make_subcol(scene, "P15_Weapons_VFX")
    col_props = _make_subcol(scene, "P15_Ball_And_Pins")
    col_xray = _make_subcol(scene, "P15_XRay_Core")
    col_hero = _make_subcol(scene, "P15_Hero_Acting")
    col_cam = _make_subcol(scene, "P15_Camera")

    env = _call_builder(p15_alley_env.build_alley_environment, scene, col_env) or {}
    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.35, glare_size=0.50,
        glare_strength=0.22, dispersion=0.0, vignette_factor=0.12,
    )
    wep = _call_builder(p15_weapons_vfx.build_weapons_and_vfx, scene, col_wep) or {}
    props = _call_builder(p15_ball_and_pins.build_ball_and_pins, scene, col_props) or {}
    intact_ball = props.get("intact_ball") if isinstance(props, dict) else None
    xray = _call_builder(p15_xray_core.build_xray_core, scene, col_xray, intact_ball_obj=intact_ball) or {}
    eye_catchlight = env.get("eye_catchlight") if isinstance(env, dict) else None
    eyes_only_col = (env.get("eyes_only_col") or env.get("eye_ll_col")) if isinstance(env, dict) else None
    hero = _call_builder(
        p15_hero_acting.build_hero_acting, scene, col_hero,
        eye_catchlight=eye_catchlight, eyes_only_col=eyes_only_col,
    ) or {}

    cam_obj = _build_p15_camera(scene, col_cam, C)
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
    print(f"[Build DONE] S3-15 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} animatic={animatic} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env, "weapons": wep, "props": props, "xray": xray, "hero": hero, "camera": cam_obj, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    import p15_contract as C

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
    ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p15_bowling_frames")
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
