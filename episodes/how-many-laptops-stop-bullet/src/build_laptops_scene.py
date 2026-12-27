"""build_laptops_scene.py — Master Blender 5.3.0 Assembler for S3-13 Laptops Ballistics V1 (<= 230 lines)."""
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
from mathutils import Vector  # type: ignore[import-not-found]  # noqa: E402

_KEEP_TOKS = (
    "led", "muzzle", "flash", "flame", "fire", "spark", "arc", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "screen", "acrylic", "cornea", "lash", "iris", "pupil", "eye", "bulb", "sky",
)
_CTX_KEYS = {
    "scene": "scene", "col": "col", "collection": "col", "c": "C", "contract": "C", "cfg": "C",
    "env_root": "env_root", "local_root": "env_root", "root": "env_root", "eye_ll_col": "eye_ll_col", "ll_col": "eye_ll_col",
    "laptops_info": "laptops", "laptops": "laptops", "gun_info": "gun", "gun": "gun", "xray_info": "xray", "xray": "xray", "hero_info": "hero", "hero": "hero",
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

def _build_p13_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 6-blade `Camera_P13` via `SBC.bake_camera_with_roll` with dense whip/shake keys & CONSTANT cuts."""
    cam_data = bpy.data.cameras.new("Camera_P13")
    cam_data.sensor_fit, cam_data.sensor_width, cam_data.sensor_height, cam_data.clip_start, cam_data.clip_end = "AUTO", 36.0, 36.0, 0.003, 120.0
    studio_compositor.configure_cinema_dof(cam_data, focus_distance=float(C.dof_dist_at(1.0)), fstop=float(C.dof_fstop_at(1.0)), blades=6, ratio=1.04, rotation_rad=0.22)
    cam_obj = bpy.data.objects.new("Camera_P13", cam_data); col.objects.link(cam_obj); scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.34

    tf, ev, b = int(C.TOTAL_FRAMES), dict(C.EV), dict(C.BEATS)
    b1c, b2a, b2b, b3, b4a, b4b, b5 = (
        b[k] for k in ("1C_LAPTOP2_BATTERY_SLICE", "2A_THERMAL_RUNAWAY_FIRE", "2B_REWIND_TRACK", "3_THREE_LAPTOP_STACK", "4A_SHOT2_BULLET_CAM", "4B_XRAY_FLATTEN", "5_SHELL3_DENT_TRAP")
    )
    for fr, sh in (
        (1, 0.34), (21, 0.34), (22, 0.16), (72, 0.16), (73, 0.34), (b1c[0] - 1, 0.34), (b1c[0], 0.16), (b1c[1], 0.16),
        (b2a[0], 0.34), (b2a[1], 0.34), (b2b[0], 0.16), (b2b[1], 0.16), (b3[0], 0.34), (b3[1], 0.34),
        (b4a[0], 0.16), (b4a[1], 0.16), (b4b[0], 0.02), (b4b[1], 0.02), (b5[0], 0.34), (tf, 0.34),
    ):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = tuple(int(x) for x in C.HARD_CUT_PRE_FRAMES)
    l1, l2, fj, sh2, sh3, bst = (int(ev[k]) for k in ("lap1_hit", "lap2_hit", "fire_jet", "shell2_hit", "shell3_hit", "bullet_stop"))
    dense_w = [
        (1, 76), (l1 - 2, l1 + 12), (l2 - 2, l2 + 12), (fj - 2, fj + 12),
        b2b, b4a, (sh2 - 2, sh2 + 12), (sh3 - 2, bst + 14),
    ]
    SBC.bake_camera_with_roll(cam_obj, C.camera_pose_at, tf, cuts_tuple, dense_windows=dense_w)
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
    """Replace opaque mesh materials with fast matte clay (preserving sparks, fire, muzzle, bullet & X-ray accents)."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72, metal: float = 0.0, em: tuple[float, float, float, float] | None = None, em_str: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.25
        if em is not None and em_str > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em, em_str
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

    clays = {
        "warm": _mk("Mat_P13_Animatic_WarmClay", (0.56, 0.51, 0.47, 1.0)), "metal": _mk("Mat_P13_Animatic_AluminumClay", (0.72, 0.74, 0.77, 1.0), 0.45, 0.30),
        "cool": _mk("Mat_P13_Animatic_CoolClay", (0.36, 0.41, 0.48, 1.0)), "dark": _mk("Mat_P13_Animatic_DarkClay", (0.18, 0.21, 0.26, 1.0)),
        "bullet": _mk("Mat_P13_Animatic_BulletAccent", (0.96, 0.56, 0.14, 1.0), 0.28, 0.65, (1.0, 0.54, 0.12, 1.0), 0.35),
    }
    def _pick(onm: str, mnm: str) -> Any:
        t = f"{onm} {mnm}"
        if any(k in t for k in ("bullet", "casing", "brass9", "copper", "slug")): return clays["bullet"]
        if any(k in t for k in ("brand", "laptop", "aluminum", "chassis", "lid", "shell", "battery", "pouch", "pcb")): return clays["metal"]
        if any(k in t for k in ("backpack", "pack", "strap", "glock", "gun", "slide", "frame", "barrel", "grip", "trigger", "hair", "brow")): return clays["dark"]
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
        bnc = (14, 4, 2, 2, 6, 0) if animatic else (24, 8, 4, 4, 8, 0)
        scene.cycles.transparent_max_bounces, scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transmission_bounces, scene.cycles.volume_bounces = bnc
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    return eng

def _apply_p13_v3_lookdev(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Apply V3 Hollywood Photoreal lookdev (`study_noir`), subtle soft-cyan LED bias bars & gentle slat wash."""
    res = V3LOOK.apply_v3_cinema_lookdev(
        scene, preset="study_noir", hero_pos=(0.0, 1.20, 1.32),
        rim_offset=(1.15, 0.92, 0.88), acc_offset=(-1.35, -0.45, 0.55),
        rim_scale=1.00, acc_scale=0.75, bokeh_points=None,
    )
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    for k, scale_6b in (("rim", 0.28), ("accent", 0.65)):
        if (ob := res.get(k)) is not None:
            ob.visible_camera = False
            e0 = float(ob.data.energy)
            for fr, en in ((1, e0), (1236, e0), (1237, e0 * scale_6b), (tf, e0 * scale_6b)):
                ob.data.energy = en; ob.data.keyframe_insert("energy", frame=fr)
            SA.set_fcurve_interp(ob.data, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.set_fcurve_interp(ob.data, "CONSTANT", frames=(1236,))
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    bar_slat = V3LOOK.add_cinema_accent_bar("V3_P13_SlatBiasBar", (-2.28, 2.316, 1.06), (1.95, 2.316, 1.06), radius=0.008, rgb=(0.10, 0.58, 1.00), energy=5.0)
    bar_desk = V3LOOK.add_cinema_accent_bar("V3_P13_DeskBiasBar", (-1.04, 1.018, 0.888), (1.04, 1.018, 0.888), radius=0.006, rgb=(0.10, 0.58, 1.00), energy=5.0)
    ld = bpy.data.lights.new("L_P13_V3_SlatBiasWash", type="AREA")
    ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", 2.80, 0.14, (0.12, 0.54, 1.00), 26.0
    if hasattr(ld, "spread"): ld.spread = math.radians(88.0)
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.18
    lw = bpy.data.objects.new("L_P13_V3_SlatBiasWash", ld); col.objects.link(lw)
    lw.location = Vector((-0.70, 2.21, 1.06))
    lw.rotation_euler = (Vector((-0.70, 2.34, 1.72)) - lw.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lw.visible_camera = lw.visible_glossy = lw.visible_transmission = False
    res.update({"slat_bar": bar_slat, "desk_bar": bar_desk, "slat_wash": lw})
    return res

def build_scene(samples: int = 36, scale_pct: int = 100, use_8bit: bool = True, out_blend: str = "", animatic: bool = False, engine: str = "CYCLES") -> dict[str, Any]:
    """Assemble S3-13 Blender 5.3 AgX Laptops Ballistics V4 scene (1440f / 24.00s, 1080x1920 @ 60fps)."""
    import p13_contract as C, p13_studio_env, p13_laptops_backpack, p13_gun_and_vfx, p13_xray_aluminum, p13_hero_acting, p13_v4_upgrade

    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf, shutter=0.34, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0)
    scene.frame_start, scene.frame_end, scene.render.fps, scene.render.resolution_x, scene.render.resolution_y = 1, tf, fps, int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.use_persistent_data = True, 0.34, False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0

    col = scene.collection; ctx: dict[str, Any] = {"scene": scene, "col": col, "C": C, "env_root": None, "eye_ll_col": None}
    env_info = _invoke(p13_studio_env, ("build_studio_env",), ctx)
    if isinstance(env_info, dict):
        ctx["env_root"], ctx["eye_ll_col"] = env_info.get("env_root") or env_info.get("local_root"), env_info.get("eye_ll_col") or bpy.data.collections.get("LL_P13_EyesOnly")
    elif isinstance(env_info, (tuple, list)) and len(env_info) >= 2:
        ctx["env_root"], ctx["eye_ll_col"] = env_info[0], env_info[1]
    else:
        ctx["env_root"], ctx["eye_ll_col"] = env_info, bpy.data.collections.get("LL_P13_EyesOnly")

    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10)
    ctx["laptops"] = _invoke(p13_laptops_backpack, ("build_laptops_and_backpack",), ctx)
    ctx["gun"] = _invoke(p13_gun_and_vfx, ("build_gun_and_vfx",), ctx)
    ctx["xray"] = _invoke(p13_xray_aluminum, ("build_xray_aluminum",), ctx)
    ctx["hero"] = _invoke(p13_hero_acting, ("build_hero_acting",), ctx)
    cam_obj = _build_p13_camera(scene, col, C)
    if animatic: _apply_animatic_clay()
    eng = _configure_engine(scene, engine, samples, animatic)
    v3_info = _apply_p13_v3_lookdev(scene, col, C) if not animatic else None
    v4_info = p13_v4_upgrade.apply_p13_v4_upgrade(scene, col, C, env_info, ctx["laptops"], ctx["gun"], ctx["hero"], samples=samples) if not animatic else None
    scene.frame_set(1); bpy.context.view_layer.update()
    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-13 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} animatic={animatic} v4={bool(v4_info)} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env_info, "laptops": ctx["laptops"], "gun": ctx["gun"], "xray": ctx["xray"], "hero": ctx["hero"], "camera": cam_obj, "engine": eng, "v3": v3_info, "v4": v4_info}

def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})

def main() -> int:
    import p13_contract as C
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default=""); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=36); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False); ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p13_laptops_frames")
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
