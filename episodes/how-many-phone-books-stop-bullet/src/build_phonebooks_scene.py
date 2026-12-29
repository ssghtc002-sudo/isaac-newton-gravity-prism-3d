"""build_phonebooks_scene.py — Master Blender 5.3.0 Assembler for S3-14 Phone Books Ballistics V1 (<= 230 lines)."""
from __future__ import annotations

import argparse, inspect, math, os, sys, time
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
    "led", "muzzle", "flash", "flame", "fire", "spark", "arc", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "acrylic", "cornea", "lash", "iris", "pupil", "eye", "bulb", "sky",
)
_CTX_KEYS = {
    "scene": "scene", "col": "col", "collection": "col", "c": "C", "contract": "C", "cfg": "C",
    "env_root": "env_root", "local_root": "env_root", "root": "env_root", "eye_ll_col": "eye_ll_col", "ll_col": "eye_ll_col",
    "books_info": "books", "books": "books", "phone_books": "books", "gun_info": "gun", "gun": "gun",
    "xray_info": "xray", "xray": "xray", "hero_info": "hero", "hero": "hero",
}


def _invoke(mod: Any, preferred: tuple[str, ...], ctx: dict[str, Any]) -> Any:
    """Resolve and invoke a sibling scene module builder with signature-matched arguments."""
    fn = next((getattr(mod, n) for n in preferred if callable(getattr(mod, n, None))), None)
    if fn is None:
        cands = [getattr(mod, n) for n in dir(mod) if n.startswith(("build_", "setup_")) and callable(getattr(mod, n))]
        if not cands: raise AttributeError(f"{mod.__name__} exposes no builder matching {preferred}")
        fn = cands[0]
    args: list[Any] = []
    for p in inspect.signature(fn).parameters.values():
        key = _CTX_KEYS.get(p.name.lower())
        if key is not None: args.append(ctx.get(key))
        elif p.default is not inspect.Parameter.empty: break
        else: args.append(ctx["C"])
    return fn(*args)


def _build_p14_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 6-blade `Camera_P14` via SBC.bake_camera_with_roll across `1..TOTAL_FRAMES` with CONSTANT cuts & beat shutter."""
    cam_data = bpy.data.cameras.new("Camera_P14")
    cam_data.sensor_fit, cam_data.sensor_width, cam_data.sensor_height, cam_data.clip_start, cam_data.clip_end = "AUTO", 36.0, 36.0, 0.003, 120.0
    studio_compositor.configure_cinema_dof(cam_data, focus_distance=float(C.dof_dist_at(1.0)), fstop=float(C.dof_fstop_at(1.0)), blades=6, ratio=1.04, rotation_rad=0.22)
    cam_obj = bpy.data.objects.new("Camera_P14", cam_data); col.objects.link(cam_obj); scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.34

    tf, ev, b = int(C.TOTAL_FRAMES), dict(C.EV), dict(C.BEATS)
    b1a, b1b, b1c, b2, b3, b4a, b4b, b5 = (
        b[k] for k in ("1A_GLOCK_MACRO", "1B_CHEST_TWO_BOOKS", "1C_SIX_BOOKS_RIP", "2_REWIND_TRACK", "3_EIGHT_BOOK_STACK", "4A_SHOT2_BULLET_CAM", "4B_XRAY_PAPER_PLUG", "5_BOOK8_DEAD_STOP")
    )
    for fr, sh in (
        (1, 0.34), (13, 0.16), (b1a[1], 0.16), (b1b[0], 0.34), (b1b[1], 0.34),
        (b1c[0], 0.16), (b1c[1], 0.16), (b2[0], 0.16), (b2[1], 0.16),
        (b3[0], 0.34), (b3[1], 0.34), (b4a[0], 0.16), (b4a[1], 0.16),
        (b4b[0], 0.02), (b4b[1], 0.02), (b5[0], 0.34), (tf, 0.34),
    ):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    t2, s6e, s6x, slk = int(ev["two_books_hit"]), int(ev["six_books_entry"]), int(ev["six_books_exit"]), int(ev["stack_lock"])
    bst, hs0 = int(ev["bullet_stop"]), int(ev.get("headshot_fire", ev.get("walk_attempt", tf - 76)))
    dense_w = [
        (1, 82), (t2 - 4, t2 + 12), (s6e - 4, s6e + 12), (s6x - 4, s6x + 12), b2,
        (slk - 4, min(b3[1], slk + 10)), b4a, b4b, (bst - 14, bst + 14), (hs0 - 4, tf),
    ]
    SBC.bake_camera_with_roll(cam_obj, C.camera_pose_at, tf, C.HARD_CUT_PRE_FRAMES, dense_windows=dense_w)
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
    """Replace opaque mesh materials with fast matte clay (preserving muzzle, bullet, paper contrast & X-ray accents)."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72, metal: float = 0.0, em: tuple[float, float, float, float] | None = None, em_str: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.25
        if em is not None and em_str > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em, em_str
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

    clays = {
        "warm": _mk("Mat_P14_Animatic_WarmClay", (0.56, 0.51, 0.47, 1.0)), "book": _mk("Mat_P14_Animatic_YellowBookClay", (0.86, 0.68, 0.14, 1.0), 0.76),
        "metal": _mk("Mat_P14_Animatic_MetalClay", (0.68, 0.70, 0.74, 1.0), 0.45, 0.30), "cool": _mk("Mat_P14_Animatic_CoolClay", (0.36, 0.41, 0.48, 1.0)),
        "dark": _mk("Mat_P14_Animatic_DarkClay", (0.18, 0.21, 0.26, 1.0)),
        "bullet": _mk("Mat_P14_Animatic_BulletAccent", (0.96, 0.56, 0.14, 1.0), 0.28, 0.65, (1.0, 0.54, 0.12, 1.0), 0.35),
    }
    def _pick(onm: str, mnm: str) -> Any:
        t = f"{onm} {mnm}"
        if any(k in t for k in ("bullet", "casing", "brass9", "copper", "slug")): return clays["bullet"]
        if any(k in t for k in ("book", "page", "paper", "yellow", "cover", "spine", "plug", "confetti", "shred")): return clays["book"]
        if any(k in t for k in ("brand", "clamp", "vise", "steel", "metal", "tape", "duct", "bracket", "cradle")): return clays["metal"]
        if any(k in t for k in ("harness", "strap", "glock", "gun", "slide", "frame", "barrel", "grip", "trigger", "hair", "brow")): return clays["dark"]
        return clays["warm"] if any(k in t for k in ("hero", "mpfb", "human", "goyal", "skin", "body", "face", "shirt", "tee", "pants", "cloth")) else clays["cool"]
    for obj in bpy.data.objects:
        if obj.type not in ("MESH", "CURVE", "FONT"): continue
        onm = obj.name.lower()
        if not obj.material_slots:
            if obj.type == "MESH": obj.data.materials.append(_pick(onm, ""))
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if _keep_animatic_mat(mat):
                if mat and mat.use_nodes and mat.node_tree:
                    for nd in mat.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED" and "Subsurface Weight" in nd.inputs: nd.inputs["Subsurface Weight"].default_value = 0.0
                continue
            slot.material = _pick(onm, mat.name.lower() if mat else "")

def _configure_engine(scene: Any, engine: str, samples: int, animatic: bool) -> str:
    """Resolve `CYCLES` or auto-detected EEVEE (`BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`) & render settings."""
    req, engs = (engine or "CYCLES").strip().upper(), [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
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
        bnc = (14, 4, 2, 2, 6, 0) if animatic else (24, 10, 4, 4, 12, 0)
        scene.cycles.transparent_max_bounces, scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transmission_bounces, scene.cycles.volume_bounces = bnc
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    return eng

def build_scene(samples: int = 36, scale_pct: int = 100, use_8bit: bool = True, out_blend: str = "", animatic: bool = False, engine: str = "CYCLES") -> dict[str, Any]:
    """Assemble S3-14 Blender 5.3 AgX Phone Books Ballistics V6 scene (1344f / 22.40s, 1080x1920 @ 60fps)."""
    import p14_contract as C, p14_garage_env, p14_phone_books, p14_gun_and_vfx, p14_xray_paper_plug, p14_hero_acting, p14_v3_loft_upgrade, p14_v4_upgrade, p14_v5_upgrade, p14_v6_upgrade

    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf, shutter=0.34, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0)
    scene.frame_start, scene.frame_end, scene.render.fps, scene.render.resolution_x, scene.render.resolution_y = 1, tf, fps, int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.34
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0

    col = scene.collection; ctx: dict[str, Any] = {"scene": scene, "col": col, "C": C, "env_root": None, "eye_ll_col": None}
    # Suppress duplicate legacy setup_agx_compositor inside p14_garage_env so V5 builds ONE authoritative compositor graph
    _orig_comp = studio_compositor.setup_agx_compositor
    studio_compositor.setup_agx_compositor = lambda *a, **kw: None
    try: env_info = _invoke(p14_garage_env, ("build_garage_env",), ctx)
    finally: studio_compositor.setup_agx_compositor = _orig_comp
    if isinstance(env_info, dict):
        ctx["env_root"], ctx["eye_ll_col"] = env_info.get("env_root") or env_info.get("local_root"), env_info.get("eye_ll_col") or bpy.data.collections.get("LL_P14_EyesOnly")
    elif isinstance(env_info, (tuple, list)) and len(env_info) >= 2:
        ctx["env_root"], ctx["eye_ll_col"] = env_info[0], env_info[1]
    else:
        ctx["env_root"], ctx["eye_ll_col"] = env_info, bpy.data.collections.get("LL_P14_EyesOnly")

    if (bench_mat := bpy.data.materials.get("Mat_P14_BallisticTimber")) and bench_mat.use_nodes and bench_mat.node_tree:
        for nd in bench_mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if "Coat Weight" in nd.inputs: nd.inputs["Coat Weight"].default_value = 0.0
                if "Coat Roughness" in nd.inputs: nd.inputs["Coat Roughness"].default_value = 0.35

    ctx["books"] = _invoke(p14_phone_books, ("build_phone_books",), ctx)
    ctx["gun"] = _invoke(p14_gun_and_vfx, ("build_gun_and_vfx",), ctx)
    ctx["xray"] = _invoke(p14_xray_paper_plug, ("build_xray_paper_plug",), ctx)
    ctx["hero"] = _invoke(p14_hero_acting, ("build_hero_acting",), ctx)
    ctx["v3_loft"] = p14_v3_loft_upgrade.apply_v3_loft_and_props(scene, col, C, ctx["env_root"], animatic=animatic)
    cam_obj = _build_p14_camera(scene, col, C)
    if animatic:
        ctx["v4_geom"] = p14_v4_upgrade.apply_v4_geometry_and_physics(scene, col, C, ctx)
        _apply_animatic_clay()
        studio_compositor.setup_agx_compositor(scene, mode="cinema", look="AgX - Punchy", halation=False, grain_fac=0.0, vignette_factor=0.10, dispersion=0.0)
    eng = _configure_engine(scene, engine, samples, animatic)
    v5_info: dict[str, Any] = {}
    if not animatic:
        v5_info = p14_v5_upgrade.apply_p14_v5_upgrade(scene, col, C, ctx, samples=samples)
        if "EEVEE" in eng: _configure_engine(scene, engine, samples, animatic)
    v6_info = p14_v6_upgrade.apply_p14_v6_upgrade(scene, col, C, ctx, cam_obj, animatic=animatic)
    scene.frame_end = tf
    scene.frame_set(1); bpy.context.view_layer.update()
    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-14 V6 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} animatic={animatic} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env_info, "books": ctx["books"], "gun": ctx["gun"], "xray": ctx["xray"], "hero": ctx["hero"], "v3_loft": ctx["v3_loft"], "v5": v5_info, "v6": v6_info, "camera": cam_obj, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    import p14_contract as C
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default=""); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=36); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False); ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p14_phonebooks_frames")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, out_blend=args.out_blend, animatic=args.animatic, engine=args.engine)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0): return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True); print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
