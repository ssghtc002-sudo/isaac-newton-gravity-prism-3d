"""build_cards_scene.py — Master Blender 5.3.0 Assembler for S3-20 Playing Cards Ballistics V1 (<= 240 lines)."""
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
import studio_compositor  # noqa: E402

_KEEP_TOKS = (
    "led", "muzzle", "flash", "flame", "fire", "spark", "arc", "mach", "cone", "smoke", "plume",
    "xray", "x_ray", "lens", "glass", "acrylic", "cornea", "lash", "iris", "pupil", "eye", "bulb", "sky",
    "heat", "glow", "ember",
)
_CTX_KEYS = {
    "scene": "scene", "col": "col", "collection": "col", "c": "C", "contract": "C", "cfg": "C",
    "env_info": "env", "env": "env", "env_root": "env_root", "local_root": "env_root", "root": "env_root",
    "eye_ll_col": "eye_ll_col", "ll_col": "eye_ll_col", "ll_p20_eyesonly": "eye_ll_col",
    "cards_info": "cards", "cards": "cards", "clamp_info": "cards", "deck_info": "cards", "decks_info": "cards",
    "gun_info": "gun", "gun": "gun", "xray_info": "xray", "xray": "xray", "hero_info": "hero", "hero": "hero",
}


def _invoke(mod: Any, preferred: tuple[str, ...], ctx: dict[str, Any]) -> Any:
    """Resolve and invoke a sibling scene module builder with signature-matched arguments."""
    fn = next((getattr(mod, n) for n in preferred if callable(getattr(mod, n, None))), None)
    if fn is None:
        cands = [getattr(mod, n) for n in dir(mod) if n.startswith(("build_", "setup_")) and callable(getattr(mod, n))]
        if not cands: raise AttributeError(f"{mod.__name__} exposes no builder matching {preferred}")
        fn = cands[0]
    args, kwargs = [], {}
    for p in inspect.signature(fn).parameters.values():
        if p.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD): continue
        key = _CTX_KEYS.get(p.name.lower())
        if p.kind == inspect.Parameter.KEYWORD_ONLY:
            if key is not None: kwargs[p.name] = ctx.get(key)
        elif key is not None: args.append(ctx.get(key))
        elif p.default is not inspect.Parameter.empty: break
        else: args.append(ctx["C"])
    return fn(*args, **kwargs)


def _p20_shake_offset(f: float, ev: dict[str, int], tf: int, cuts: set[int]) -> tuple[float, float, float]:
    """Damped recoil shake on gunfire & card impacts; zero on locked Bullet-Cam, X-Ray, cuts & finale."""
    fi = int(round(f))
    if f <= 1.0 or fi >= tf or fi in cuts or (int(ev["bullet_cam_2"]) - 2 <= fi <= int(ev["xray_end"]) + 8) or fi >= int(ev["stare_beat"]) - 6:
        return (0.0, 0.0, 0.0)
    ff, sx, sy, sz = float(f), 0.0, 0.0, 0.0
    for f0, dur, amp in (
        (float(ev["shot1_fire"]), 10.0, 0.55), (float(ev["deck1_hit"]), 8.0, 0.32), (float(ev["five_deck_1"]), 7.0, 0.22),
        (float(ev["five_deck_3"]), 7.0, 0.22), (float(ev["five_deck_5"]), 8.0, 0.26), (float(ev["clamp_lock"]), 8.0, 0.24),
        (float(ev["shot2_fire"]), 10.0, 0.50), (float(ev["bullet_stop"]), 8.0, 0.18),
    ):
        if f0 <= ff <= f0 + dur:
            dt = ff - f0; u = dt / dur; env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0014 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0006 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0018 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _build_p20_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 6-blade `Camera_P20` across `1..TOTAL_FRAMES` with CONSTANT cut keys & beat-locked shutter."""
    cam_data = bpy.data.cameras.new("Camera_P20")
    cam_data.sensor_fit, cam_data.sensor_width, cam_data.sensor_height, cam_data.clip_start, cam_data.clip_end = "AUTO", 36.0, 36.0, 0.003, 120.0
    studio_compositor.configure_cinema_dof(cam_data, focus_distance=float(C.dof_dist_at(1.0)), fstop=float(C.dof_fstop_at(1.0)), blades=6, ratio=1.04, rotation_rad=0.22)
    cam_obj = bpy.data.objects.new("Camera_P20", cam_data); col.objects.link(cam_obj); scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42

    tf, ev, b = int(C.TOTAL_FRAMES), dict(C.EV), dict(C.BEATS)
    b1b, b2, b3, b4a, b4b, b5, b6a = (b[k] for k in ("1B_POCKET_DECK_SHRED", "2_REWIND_TRACK", "3_EIGHT_DECK_CLAMP", "4A_SHOT2_BULLET_CAM", "4B_XRAY_PANCAKE", "5_FRICTION_DEAD_STOP", "6A_HERO_RELIEF"))
    for fr, sh in ((1, 0.42), (b1b[0] - 1, 0.42), (b1b[0], 0.42), (b2[0] - 1, 0.42), (b2[0], 0.18), (b2[1], 0.18), (b3[0], 0.38), (b3[1], 0.38), (b4a[0], 0.55), (b4a[1], 0.55), (b4b[0], 0.02), (b4b[1], 0.02), (b5[0], 0.28), (b5[1], 0.28), (b6a[0], 0.42), (tf, 0.42)):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = tuple(int(x) for x in C.HARD_CUT_PRE_FRAMES); cuts_set = set(cuts_tuple)
    s1, d1, f5_1, f5_5, cl, s2, bs = (int(ev[k]) for k in ("shot1_fire", "deck1_hit", "five_deck_1", "five_deck_5", "clamp_lock", "shot2_fire", "bullet_stop"))
    dense_w = ((1, s1 + 18), (d1 - 6, d1 + 14), (f5_1 - 4, f5_5 + 10), b2, (cl - 6, cl + 12), b4a, (b4b[0], b4b[0] + 55), (bs - 14, bs + 12))
    kfs = SA.collect_adaptive_keyframes(total_frames=tf, hard_cut_pre_frames=cuts_tuple, base_step=3, dense_windows=dense_w)
    SA.bake_camera_track(cam_obj, C.camera_pose_tuple, kfs, hard_cut_pre_frames=cuts_tuple, shake_fn=lambda fr: _p20_shake_offset(fr, ev, tf, cuts_set))
    SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="BEZIER", handle_type="AUTO_CLAMPED")
    if cuts_tuple: SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=cuts_tuple)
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
    """Replace opaque mesh materials with readable matte clay (preserving muzzle, bullet, card & X-ray accents)."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rough: float = 0.72, metal: float = 0.0, em: tuple[float, float, float, float] | None = None, em_str: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.25
        if em is not None and em_str > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em, em_str
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

    clays = {
        "warm": _mk("Mat_P20_Animatic_WarmClay", (0.56, 0.50, 0.45, 1.0)),
        "card": _mk("Mat_P20_Animatic_CardIvory", (0.86, 0.84, 0.79, 1.0), 0.45, 0.0),
        "felt": _mk("Mat_P20_Animatic_EmeraldFelt", (0.06, 0.26, 0.14, 1.0), 0.88, 0.0),
        "metal": _mk("Mat_P20_Animatic_MetalClay", (0.62, 0.66, 0.72, 1.0), 0.42, 0.40),
        "cool": _mk("Mat_P20_Animatic_CoolClay", (0.28, 0.30, 0.36, 1.0)),
        "dark": _mk("Mat_P20_Animatic_DarkClay", (0.14, 0.16, 0.20, 1.0)),
        "bullet": _mk("Mat_P20_Animatic_BulletAccent", (0.96, 0.48, 0.12, 1.0), 0.28, 0.65, (1.0, 0.48, 0.12, 1.0), 0.35),
    }
    def _pick(onm: str, mnm: str) -> Any:
        t = f"{onm} {mnm}"
        if any(k in t for k in ("bullet", "casing", "brass9", "copper", "slug")): return clays["bullet"]
        if any(k in t for k in ("card", "deck", "spade", "diamond", "poker_card", "sheet", "confetti", "shard")): return clays["card"]
        if any(k in t for k in ("felt", "baize")): return clays["felt"]
        if any(k in t for k in ("brand", "clamp", "steel", "bolt", "metal", "cradle", "chip", "brass")): return clays["metal"]
        if any(k in t for k in ("glock", "gun", "slide", "frame", "barrel", "grip", "trigger", "hair", "brow")): return clays["dark"]
        return clays["warm"] if any(k in t for k in ("hero", "mpfb", "human", "goyal", "skin", "body", "face", "shirt", "tee", "pants", "cloth", "hand", "wood", "walnut")) else clays["cool"]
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
    """Resolve `CYCLES` or auto-detected EEVEE (`BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`) & render bounces."""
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


def build_scene(
    samples: int = 16, scale_pct: int = 100, animatic: bool = False,
    use_8bit: bool = True, engine: str = "CYCLES", out_blend: str = "", **kwargs: Any,
) -> dict[str, Any]:
    """Assemble S3-20 Blender 5.3 AgX Playing Cards Ballistics V1 scene (1440f / 24.00s, 1080x1920 @ 60fps)."""
    import p20_contract as C, p20_poker_env, p20_cards_and_clamp, p20_gun_and_vfx, p20_xray_cards, p20_hero_acting

    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf, shutter=0.42, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0)
    scene.frame_start, scene.frame_end, scene.render.fps, scene.render.resolution_x, scene.render.resolution_y = 1, tf, fps, int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.use_persistent_data = True, 0.42, False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0

    col = scene.collection; ctx: dict[str, Any] = {"scene": scene, "col": col, "C": C, "env": None, "env_root": None, "eye_ll_col": None}
    env_info = _invoke(p20_poker_env, ("build_poker_env",), ctx); ctx["env"] = env_info
    if isinstance(env_info, dict):
        ctx["env_root"] = env_info.get("env_root") or env_info.get("local_root")
        ctx["eye_ll_col"] = env_info.get("eye_ll_col") or bpy.data.collections.get("LL_P20_EyesOnly")
    elif isinstance(env_info, (tuple, list)) and len(env_info) >= 2:
        ctx["env_root"], ctx["eye_ll_col"] = env_info[0], env_info[1]
    else:
        ctx["env_root"], ctx["eye_ll_col"] = env_info, bpy.data.collections.get("LL_P20_EyesOnly")

    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.50, glare_size=0.48, glare_strength=0.22, dispersion=0.0, vignette_factor=0.12)
    ctx["cards"] = _invoke(p20_cards_and_clamp, ("build_cards_and_clamp",), ctx)
    ctx["gun"] = _invoke(p20_gun_and_vfx, ("build_gun_and_vfx",), ctx)
    ctx["xray"] = _invoke(p20_xray_cards, ("build_xray_cards",), ctx)
    ctx["hero"] = _invoke(p20_hero_acting, ("build_hero_acting",), ctx)
    cam_obj = _build_p20_camera(scene, col, C)
    if animatic: _apply_animatic_clay()
    eng = _configure_engine(scene, engine, samples, animatic)
    scene.frame_set(1); bpy.context.view_layer.update()
    save_path = out_blend or str(kwargs.get("save_blend", ""))
    if save_path:
        bp = Path(save_path).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-20 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) engine={eng} animatic={animatic} in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env_info, "cards": ctx["cards"], "gun": ctx["gun"], "xray": ctx["xray"], "hero": ctx["hero"], "camera": cam_obj, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    import p20_contract as C
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default=""); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=16); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False); ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p20_cards_frames")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, animatic=args.animatic, use_8bit=args.use_8bit, engine=args.engine, out_blend=args.out_blend)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0): return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True); print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
