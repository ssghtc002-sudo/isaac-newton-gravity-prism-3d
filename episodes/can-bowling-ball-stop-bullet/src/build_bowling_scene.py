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
import studio_bullet_cinema as SBC  # noqa: E402
import studio_cinema_lookdev as V3LOOK  # noqa: E402
import studio_compositor  # noqa: E402

_KEEP_TOKS = (
    "neon", "led", "muzzle", "flash", "flame", "fire", "spark", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "cornea", "lash", "iris", "pupil", "eye", "bulb", "sky", "glow",
)
_V3_NEON_BARS: tuple[tuple[str, tuple[float, float, float], tuple[float, float, float], float, tuple[float, float, float], float], ...] = (
    ("V3_NeonGutterGoldL", (-0.785, 1.75, 0.074), (-0.785, 8.58, 0.074), 0.012, (1.00, 0.62, 0.18), 20.0),
    ("V3_NeonGutterCoralR", (0.785, 1.75, 0.074), (0.785, 8.58, 0.074), 0.012, (1.00, 0.34, 0.22), 20.0),
    ("V3_NeonOuterAmbL", (-1.200, 2.20, 0.032), (-1.200, 8.58, 0.032), 0.010, (1.00, 0.48, 0.18), 16.0),
    ("V3_NeonOuterGoldR", (1.200, 2.20, 0.032), (1.200, 8.58, 0.032), 0.010, (1.00, 0.64, 0.22), 16.0),
    ("V3_NeonWallGoldL", (-2.360, 1.80, 2.920), (-2.360, 8.55, 2.920), 0.014, (1.00, 0.60, 0.20), 14.0),
    ("V3_NeonWallCoralR", (2.360, 1.80, 2.920), (2.360, 8.55, 2.920), 0.014, (1.00, 0.36, 0.24), 14.0),
    ("V3_NeonMaskAmbLow", (-1.850, 8.61, 1.040), (1.850, 8.61, 1.040), 0.016, (1.00, 0.46, 0.22), 22.0),
    ("V3_NeonMaskGoldMid", (-2.050, 8.61, 2.980), (2.050, 8.61, 2.980), 0.016, (1.00, 0.68, 0.26), 24.0),
    ("V3_NeonMaskCoralHigh", (-1.850, 8.61, 3.180), (1.850, 8.61, 3.180), 0.014, (1.00, 0.32, 0.20), 20.0),
    ("V3_NeonMaskPostL", (-0.660, 8.61, 0.960), (-0.660, 8.61, 3.220), 0.012, (1.00, 0.64, 0.24), 18.0),
    ("V3_NeonMaskPostR", (0.660, 8.61, 0.960), (0.660, 8.61, 3.220), 0.012, (1.00, 0.38, 0.24), 18.0),
    ("V3_NeonKickGoldL", (-0.750, 7.65, 0.140), (-0.750, 8.58, 0.140), 0.010, (1.00, 0.64, 0.22), 18.0),
    ("V3_NeonKickCoralR", (0.750, 7.65, 0.140), (0.750, 8.58, 0.140), 0.010, (1.00, 0.34, 0.22), 18.0),
)
_V3_ALLEY_BOKEH: list[tuple[float, float, float, float, tuple[float, float, float], float]] = [
    (-1.35, 8.40, 2.55, 0.048, (1.00, 0.66, 0.24), 26.0), (-0.68, 8.35, 2.72, 0.044, (1.00, 0.56, 0.20), 28.0),
    (0.00, 8.42, 2.52, 0.052, (1.00, 0.38, 0.24), 26.0), (0.68, 8.35, 2.72, 0.044, (1.00, 0.56, 0.20), 28.0),
    (1.35, 8.40, 2.55, 0.048, (1.00, 0.66, 0.24), 26.0), (-1.05, 7.65, 2.28, 0.042, (1.00, 0.38, 0.22), 24.0),
    (-0.36, 7.80, 2.42, 0.040, (1.00, 0.72, 0.32), 24.0), (0.36, 7.80, 2.42, 0.040, (1.00, 0.72, 0.32), 24.0),
    (1.05, 7.65, 2.28, 0.042, (1.00, 0.38, 0.22), 24.0), (-1.62, 5.85, 2.48, 0.046, (1.00, 0.66, 0.24), 24.0),
    (-0.92, 6.20, 2.68, 0.042, (1.00, 0.58, 0.22), 24.0), (0.92, 6.20, 2.68, 0.042, (1.00, 0.38, 0.24), 24.0),
    (1.62, 5.85, 2.48, 0.046, (1.00, 0.66, 0.24), 24.0), (-1.75, 4.10, 2.18, 0.042, (1.00, 0.62, 0.22), 22.0),
    (-1.18, 4.55, 1.92, 0.038, (1.00, 0.38, 0.24), 22.0), (1.75, 4.10, 2.18, 0.042, (1.00, 0.38, 0.24), 22.0),
    (-1.85, 5.20, 1.62, 0.040, (1.00, 0.68, 0.26), 22.0), (-1.42, 6.60, 1.72, 0.044, (1.00, 0.58, 0.24), 24.0),
]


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


def _effective_fstop_at(f: float, C: Any, wide_bokeh_fstop: float = 2.0) -> float:
    """Use f/2.0 cinema alley bokeh on wide hero beats (1B, 5B); keep macro/X-ray/pin-deck crisp (f/2.0..18)."""
    fi = int(round(f))
    for bkey in ("1B_HERO_SHIELD", "5B_BALL_CLEAVE_EXPLODE"):
        a, b = C.BEATS[bkey]
        if a <= fi <= b:
            return max(1.8, float(wide_bokeh_fstop))
    return max(1.8, float(C.camera_pose_tuple(f)[3]))


def _build_p15_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 9:16 6-blade `Camera_P15` via `SBC.bake_camera_with_roll` with dense whip/shake windows & CONSTANT cuts."""
    cam_data = bpy.data.cameras.new("Camera_P15")
    cam_data.sensor_fit = "VERTICAL"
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
        ("6A_HALVES_ROLL_LANE", 0.45), ("6B_SHOCK_HEADSHOT", 0.42),
    )
    for bkey, sh in shutter_map:
        f0, f1 = b[bkey]
        for fr in (f0, f1):
            scene.render.motion_blur_shutter = sh
            scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    def _pose_at(f: float) -> dict[str, Any]:
        cp = C.camera_pose_at(f)
        cp["fstop"] = _effective_fstop_at(f, C)
        return cp

    dense_w = [
        (1, 80), (ev["ball_hit_9mm"] - 4, ev["ball_hit_9mm"] + 16), b["2_XRAY_9MM_STOP"],
        (703, 780), b["4B_MACH_BULLET_CAM"], b["5A_XRAY_CORE_SNAP"],
        (ev["ball_explode"] - 8, ev["ball_explode"] + 34), (ev["headshot_fire"] - 2, tf),
    ]
    SBC.bake_camera_with_roll(cam_obj, _pose_at, tf, C.HARD_CUT_PRE_FRAMES, dense_windows=dense_w)
    return cam_obj


def _keep_animatic_mat(mat: Any) -> bool:
    if not mat: return False
    if any(tok in mat.name.lower() for tok in _KEEP_TOKS): return True
    if not (mat.use_nodes and mat.node_tree): return False
    for n in mat.node_tree.nodes:
        if n.type in ("BSDF_TRANSPARENT", "BSDF_GLASS", "EMISSION"): return True
        if n.type == "BSDF_PRINCIPLED":
            tr, al = n.inputs.get("Transmission Weight") or n.inputs.get("Transmission"), n.inputs.get("Alpha")
            if (tr and tr.default_value > 0.2) or (al and al.default_value < 0.95): return True
    return False


def _apply_animatic_clay() -> None:
    """Fast clay override for EEVEE animatics (preserving neon, muzzle, bullet, ball contrast & X-ray)."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72, metal: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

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
        if obj.type not in ("MESH", "CURVE", "FONT"): continue
        onm = obj.name.lower()
        for slot in obj.material_slots:
            if _keep_animatic_mat(slot.material): continue
            t = f"{onm} {slot.material.name.lower() if slot.material else ''}"
            if any(k in t for k in ("bullet", "casing", "brass", "copper")): slot.material = clays["bullet"]
            elif any(k in t for k in ("pin", "neck_stripe")): slot.material = clays["pin"]
            elif any(k in t for k in ("ball", "core", "coverstock", "half", "chunk")): slot.material = clays["ball"]
            elif any(k in t for k in ("lane", "maple", "floor", "approach")): slot.material = clays["lane"]
            elif any(k in t for k in ("glock", "rifle", "m4", "gun", "slide", "barrel", "hair")): slot.material = clays["dark"]
            else: slot.material = clays["warm"] if any(k in t for k in ("hero", "goyal", "mpfb", "skin", "shirt")) else clays["cool"]


def _configure_engine(scene: Any, engine: str, samples: int, animatic: bool) -> str:
    """Configure Cycles OPTIX (`transparent_max_bounces=28`) or EEVEE (`BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`)."""
    req = (engine or "CYCLES").strip().upper()
    engs = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    eng = next((c for c in (req, "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if c in engs), "CYCLES") if "EEVEE" in req else (req if req in engs else "CYCLES")
    scene.render.engine = eng
    if "EEVEE" in eng and hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = min(max(1, int(samples)), 8) if animatic else max(1, int(samples))
        for k, v in (("use_shadows", True), ("use_raytracing", not animatic), ("shadow_ray_count", 1), ("shadow_step_count", 4), ("motion_blur_steps", 1)):
            if hasattr(scene.eevee, k): setattr(scene.eevee, k, v)
        if animatic: scene.render.use_motion_blur = False
    elif hasattr(scene, "cycles"):
        scene.cycles.samples = max(1, int(samples))
        if hasattr(scene.cycles, "use_light_tree"): scene.cycles.use_light_tree = True
        bnc = (14, 4, 2, 2, 6, 0) if animatic else (28, 8, 4, 4, 8, 0)
        (scene.cycles.transparent_max_bounces, scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transmission_bounces, scene.cycles.volume_bounces) = bnc
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    return eng


def _add_neon_alley_bars() -> int:
    """Add V3/V4 neon alley gutter & masking accent bars."""
    return len([V3LOOK.add_cinema_accent_bar(nm, p0, p1, radius=rad, rgb=rgb, energy=en) for nm, p0, p1, rad, rgb, en in _V3_NEON_BARS])


def build_scene(
    samples: int = 36,
    scale_pct: int = 100,
    use_8bit: bool = True,
    out_blend: str = "",
    animatic: bool = False,
    engine: str = "CYCLES",
) -> dict[str, Any]:
    """Assemble S3-15 Blender 5.3 V6 AgX Bowling Ball vs Bullet scene (1296f / 21.60s, 1080x1920 @ 60fps)."""
    import p15_alley_env, p15_ball_and_pins, p15_contract as C, p15_hero_acting, p15_v5_upgrade, p15_v6_upgrade, p15_weapons_vfx, p15_xray_core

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
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0

    col_env, col_wep, col_props, col_xray, col_hero, col_cam = (_make_subcol(scene, nm) for nm in ("P15_Alley_Env", "P15_Weapons_VFX", "P15_Ball_And_Pins", "P15_XRay_Core", "P15_Hero_Acting", "P15_Camera"))
    _orig_comp = studio_compositor.setup_agx_compositor
    studio_compositor.setup_agx_compositor = lambda *a, **kw: None
    try: env = _call_builder(p15_alley_env.build_alley_environment, scene, col_env) or {}
    finally: studio_compositor.setup_agx_compositor = _orig_comp
    wep = _call_builder(p15_weapons_vfx.build_weapons_and_vfx, scene, col_wep) or {}
    props = _call_builder(p15_ball_and_pins.build_ball_and_pins, scene, col_props) or {}
    intact_ball = props.get("intact_ball") if isinstance(props, dict) else None
    xray = _call_builder(p15_xray_core.build_xray_core, scene, col_xray, intact_ball_obj=intact_ball) or {}
    eye_catchlight = env.get("eye_catchlight") if isinstance(env, dict) else None
    eyes_only_col = (env.get("eyes_only_col") or env.get("eye_ll_col")) if isinstance(env, dict) else None
    hero = _call_builder(p15_hero_acting.build_hero_acting, scene, col_hero, eye_catchlight=eye_catchlight, eyes_only_col=eyes_only_col) or {}
    cam_obj = _build_p15_camera(scene, col_cam, C)
    if animatic:
        studio_compositor.setup_agx_compositor(scene, mode="cinema", look="AgX - Punchy", halation=False, grain_fac=0.0, dispersion=0.0, vignette_factor=0.12)
        _apply_animatic_clay()
    eng = _configure_engine(scene, engine, samples, animatic)
    neon_bars = 0 if animatic else _add_neon_alley_bars()
    v5_info = {} if animatic else p15_v5_upgrade.apply_p15_v5_upgrade(
        scene, env=env, weapons=wep, props=props, xray=xray, hero=hero,
        camera=cam_obj, C=C, samples=samples, bokeh_points=_V3_ALLEY_BOKEH,
    )
    v6_info = p15_v6_upgrade.apply_p15_v6_upgrade(
        scene, env=env, weapons=wep, props=props, xray=xray, hero=hero,
        camera=cam_obj, C=C, animatic=animatic,
    )
    scene.frame_end = tf
    if not animatic and "EEVEE" in eng: _configure_engine(scene, engine, samples, animatic)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    ph = v5_info.get("physics") or {}
    print(f"[Build DONE] S3-15 V6 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} bars={neon_bars} shards={ph.get('voronoi_shards', 0)} v6_aud={v6_info.get('audit_s1', {}).get('passed')}/{v6_info.get('audit_s2', {}).get('passed')} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env, "weapons": wep, "props": props, "xray": xray, "hero": hero, "camera": cam_obj, "engine": eng, "v4": v5_info, "v5": v5_info, "v6": v6_info}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    import p15_contract as C

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", "--out", "--save-blend", dest="out_blend", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=36)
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
