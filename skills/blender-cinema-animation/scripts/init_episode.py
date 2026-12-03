#!/usr/bin/env python3
"""init_episode.py — 1-Second V17 Modular Episode Scaffolder (ZERO `bpy`, <= 270 lines).

Usage: python3 skills/blender-cinema-animation/scripts/init_episode.py <slug> [--mode A|B|C|D] [--out-root episodes] [--dry-run] [--force]
"""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path

# mode -> (label, hdri, bg_linear, bg_desc, comp_mode, vignette, exposure)
MODES: dict[str, tuple[str, str, str, str, str, str, str]] = {
    "A": ("Mode A — Teal Cyclorama", "studio_small_09", "(0.016, 0.210, 0.286)", "Matte teal (#227e92) vs warm hero key", "cinema", "0.16", "-0.20"),
    "B": ("Mode B — Clinical OR", "hospital_room_2", "(0.240, 0.500, 0.780)", "Bright clinical OR (p50=0.62-0.72, p05>=0.28)", "clinical", "0.0", "0.0"),
    "C": ("Mode C — Architectural / Outdoor", "kloppenheim_06_puresky", "None", "32-bit .exr sky (6000-8000K) + sun vs practicals", "cinema", "0.14", "-0.35"),
    "D": ("Mode D — Nocturnal / Satin / Space", "studio_small_09", "(0.002, 0.003, 0.008)", "2000-2200K micro-practical vs sRGB(6,9,20)", "cinema", "0.20", "-0.45"),
}


def sanitize_slug(slug: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", slug.strip().lower()).strip("_")
    if not clean:
        raise ValueError(f"Invalid episode slug: {slug!r}")
    return f"ep_{clean}" if clean[0].isdigit() else clean


def _production_contract_md(slug: str, safe: str, mode: str) -> str:
    label, hdri, _, bg_desc, comp, vig, _ = MODES[mode]
    return f"""# PRODUCTION CONTRACT — `{slug}` (V17 Native 4K)

**Title:** {slug.replace("-", " ").title()} | **Format:** Native 4K (`2160×3840`), 9:16, `60 fps` (`1800f` / `30.0s`) | **SSOT:** `src/{safe}_contract.py`

## Zero-Clone DNA
- **Lighting Mode:** `{label}` — `.exr` HDRI `{hdri}` (`cc0_assets.apply_hdri_world`); {bg_desc}; compositor `mode="{comp}", vignette={vig}`.
- **Hero Money-Shot:** `[DEFINE UNIQUE VISUAL SIGNATURE — ZERO CLONES]`
- **Narrative Angle:** `[IN-MEDIAS-RES 0-3s HOOK -> 10-15s RE-HOOK -> 28-30s SEAMLESS LOOP]`
- **Sonic Palette:** `[3-LAYER FOLEY + CC0 SAMPLES + 250-400ms CLIMAX BGM MUTE @ -14.0 LUFS]`

## 6-Beat + 3-Shot Hook Map
| Subshot | Frames | Grammar |
| :--- | :--- | :--- |
| `1A_hook_macro` / `1B_reaction_ots` / `1C_cutaway_dive` | `1–78` / `79–192` / `193–300` | Macro Mute Test -> 55%-OTS -> Cutaway dive |
| `2_mechanism_orbit` / `3_stage2_climax` | `301–600` / `601–1080` | Mechanism orbit -> Stage-2 `+40m` chase |
| `4_worms_eye_scale` / `5_fpv_payoff` / `6_loop_return` | `1081–1440` / `1441–1740` / `1741–1800` | Worm's-eye rise -> 3-tier FPV -> C2 loop (`<1e-9`) |
"""


def _contract_py(slug: str, safe: str) -> str:
    return f'''"""{safe}_contract.py — Pure-Python SSOT (ZERO `bpy`) for `{slug}`."""
from __future__ import annotations
import os, sys
from pathlib import Path
from typing import Any

def _ensure_studio_src() -> None:
    here = Path(__file__).resolve().parent
    cands = [here, *(p / "src" for p in here.parents), Path.cwd() / "src", Path("/opt/newton_repo/src")]
    if env_src := os.environ.get("STUDIO_SRC"): cands.insert(1, Path(env_src))
    for p in cands:
        if (p / "studio_camera_presets.py").is_file() and str(p) not in sys.path: sys.path.insert(0, str(p))

_ensure_studio_src()
from studio_camera_presets import (  # noqa: E402
    CameraPose, shot_bullet_ride, shot_cutaway_orbit, shot_fpv_three_tier,
    shot_macro_push_in, shot_ots_55_occluded, shot_whip_pan_loop, shot_worms_eye_rise,
)

FPS, TOTAL_FRAMES, AUDIO_VERSION, SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 60, 1800, "v1", 36.0, 20.25
HERO_ORIGIN, STAGE2_ORIGIN, HERO_BASE, HERO_TOP = (0.0, 0.0, 1.00), (40.0, 0.0, 1.00), (0.0, 0.0, 0.50), (0.0, 0.0, 1.50)
BEATS: dict[str, tuple[int, int]] = {{"B1": (1, 300), "B2": (301, 600), "B3": (601, 900), "B4": (901, 1200), "B5": (1201, 1500), "B6": (1501, 1800)}}
SUBSHOTS: dict[str, tuple[int, int]] = {{
    "1A_hook_macro": (1, 78), "1B_reaction_ots": (79, 192), "1C_cutaway_dive": (193, 300),
    "2_mechanism_orbit": (301, 600), "3_stage2_climax": (601, 1080),
    "4_worms_eye_scale": (1081, 1440), "5_fpv_payoff": (1441, 1740), "6_loop_return": (1741, 1800),
}}
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({{78, 192, 300, 600, 1080, 1440}})
EV: dict[str, int] = {{"hook_impact": 60, "rehook_pivot": 601, "bgm_silence_start": 882, "climax_peak": 900, "bgm_resume": 904, "payoff_reveal": 1441}}
SHAKE_WINDOWS = (("hook", EV["hook_impact"], 22, 0.0018, 0.30), ("climax", EV["climax_peak"], 32, 0.0024, 0.33))

def projectile_pos_at(f: float) -> tuple[float, float, float]:
    u = max(0.0, min(1.0, (float(f) - 601.0) / 479.0))
    return (STAGE2_ORIGIN[0] - 1.2 + 2.4 * u, STAGE2_ORIGIN[1], STAGE2_ORIGIN[2])

def camera_pose_at(f: float) -> CameraPose:
    """Canonical 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)` with `<1e-9` loop."""
    fi = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    if fi <= 78.0: return shot_macro_push_in(HERO_ORIGIN, 0.56, 0.48, -14.0, 12.0, 72.0, 8.0, (fi - 1.0) / 77.0)
    if fi <= 192.0: return shot_ots_55_occluded((-0.34, -0.45, 1.06), HERO_ORIGIN, 1.0, 0.72, 0.05, 70.0, 2.2, (fi - 79.0) / 113.0)
    if fi <= 300.0: return shot_cutaway_orbit(HERO_ORIGIN, 0.96, -24.0, 18.0, 16.0, 56.0, 5.6, (fi - 193.0) / 107.0)
    if fi <= 600.0: return shot_cutaway_orbit(HERO_ORIGIN, 1.15, 22.0, -26.0, 14.0, 50.0, 6.3, (fi - 301.0) / 299.0)
    if fi <= 1080.0: return shot_bullet_ride(projectile_pos_at, fi, 0.46, 0.72, 0.08, 0.05, 50.0, 4.0, -5.0)
    if fi <= 1440.0: return shot_worms_eye_rise(HERO_BASE, HERO_TOP, 1.65, -10.0, -0.32, 0.22, 24.0, 6.8, (fi - 1081.0) / 359.0)
    if fi <= 1740.0:
        u = (fi - 1441.0) / 299.0
        return shot_fpv_three_tier((0.0, -1.35 + 0.24 * u, 1.16 - 0.06 * u), (0.0, 1.0, -0.10), 14.0, 26.0, 22.0, 4.0, u)
    return shot_whip_pan_loop(camera_pose_at(1740.0), camera_pose_at(1.0), (fi - 1740.0) / 60.0)

def _box(c: tuple[float, float, float], r: float) -> dict[str, Any]:
    return {{"min": (c[0] - r, c[1] - r, c[2] - r), "max": (c[0] + r, c[1] + r, c[2] + r), "hero_pt": c}}

SUBSHOT_AABBS: dict[str, Any] = {{
    "1A_hook_macro": {{"min": (-0.01, -0.01, 0.99), "max": (0.01, 0.01, 1.01), "hero_pt": HERO_ORIGIN, "depth_span_m": 0.018}},
    "1B_reaction_ots": _box(HERO_ORIGIN, 0.08), "1C_cutaway_dive": _box(HERO_ORIGIN, 0.08),
    "2_mechanism_orbit": _box(HERO_ORIGIN, 0.09), "3_stage2_climax": lambda f: _box(projectile_pos_at(f), 0.06),
    "4_worms_eye_scale": _box((0.0, 0.0, 1.12), 0.14), "5_fpv_payoff": _box((0.0, 0.0, 1.00), 0.10),
    "6_loop_return": {{"min": (-0.01, -0.01, 0.99), "max": (0.01, 0.01, 1.01), "depth_span_m": 0.018}},
}}
'''

def _cinema_camera_py(safe: str) -> str:
    return f'''"""cinema_camera.py — Slotted-Action-Safe 9:16 Camera Baker (lazy `import bpy`)."""
from __future__ import annotations
from typing import Any
import {safe}_contract as C
from studio_animation import bake_camera_track, collect_adaptive_keyframes, impact_shake_offset, iter_action_fcurves, set_fcurve_interp
from studio_compositor import configure_cinema_dof

def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 cinema camera with `CONSTANT` hard cuts and 6-blade DoF."""
    import bpy  # type: ignore[import-not-found]
    cam_data = bpy.data.cameras.new("CinemaCam")
    cam_data.sensor_fit, cam_data.sensor_height, cam_data.sensor_width = "VERTICAL", C.SENSOR_H_EFF_MM, C.SENSOR_W_EFF_MM
    cam_data.clip_start, cam_data.clip_end = 0.01, 500.0
    configure_cinema_dof(cam_data, focus_distance=0.56, fstop=4.0, blades=6, ratio=1.05)
    cam_obj = bpy.data.objects.new("CinemaCam", cam_data); col.objects.link(cam_obj)
    dense = [(int(f0), int(f0 + dur)) for _, f0, dur, *_ in C.SHAKE_WINDOWS] + [(1740, C.TOTAL_FRAMES)]
    kfs = collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)
    shake = lambda f: impact_shake_offset(f, C.SHAKE_WINDOWS, C.HARD_CUT_PRE_FRAMES, C.TOTAL_FRAMES)
    bake_camera_track(cam_obj, C.camera_pose_at, kfs, C.HARD_CUT_PRE_FRAMES, shake_fn=shake)
    set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=C.HARD_CUT_PRE_FRAMES)
    n_fc = sum(len(iter_action_fcurves(b.animation_data.action, getattr(b.animation_data, "action_slot", None))) for b in (cam_obj, cam_data) if b.animation_data and b.animation_data.action)
    print(f"[CinemaCam] Baked {{len(kfs)}} keyframes across {{n_fc}} Slotted F-curves.", flush=True)
    return cam_obj
'''

def _verify_framing_py(safe: str) -> str:
    return f'''#!/usr/bin/env python3
"""verify_framing.py — Zero-bpy Pre-Flight 9:16 Framing, DoF & Continuity QA Gate."""
from __future__ import annotations
import sys
from pathlib import Path

EP_SRC = Path(__file__).resolve().parent
if str(EP_SRC) not in sys.path: sys.path.insert(0, str(EP_SRC))
import {safe}_contract as C  # noqa: E402
from studio_camera_presets import audit_camera_motion_continuity  # noqa: E402
from studio_framing_qa import run_contract_framing_qa  # noqa: E402

def main() -> int:
    fr = run_contract_framing_qa(C, subshot_aabbs=C.SUBSHOT_AABBS, max_cam_y=-0.05, step=5)
    mo = audit_camera_motion_continuity(C.camera_pose_at, C.TOTAL_FRAMES, C.FPS, C.HARD_CUT_PRE_FRAMES, check_loop_closure=True)
    st = mo["stats"]
    print(f"Framing QA: passed={{fr['passed']}} | checked={{fr['checked_frames']}}f | dof_warns={{len(fr['dof_warnings'])}}")
    for tag, items in (("DoF WARN", fr["dof_warnings"]), ("FRAMING FAIL", fr["hard_issues"]), ("MOTION WARN", mo["warnings"]), ("MOTION FAIL", mo["hard_issues"])):
        for msg in items: print(f"  [{{tag}}] {{msg}}")
    print(f"Motion QA:  passed={{mo['passed']}} | pos={{st['max_pos_step_m']:.4f}}m/f | rot={{st['max_rot_step_deg']:.2f}}deg/f | lens={{st['max_lens_step_mm']:.2f}}mm/f | static={{st['longest_static_sec']:.2f}}s | loop={{st['loop_err']:.2e}}")
    if not (fr["passed"] and mo["passed"]): return 1
    print("PASSED: 100% 9:16 Framing, 8-Corner AABB, 180-deg Axis, DoF & Motion Continuity QA!")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''


def _build_scene_py(slug: str, safe: str, mode: str) -> str:
    _, hdri, bg_linear, _, comp, vig, exp = MODES[mode]
    return f'''"""build_{safe}_scene.py — Deterministic 9-Step Blender 5.3 Cycles Assembler for `{slug}`."""
from __future__ import annotations
import argparse, sys, time
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

EP_SRC = Path(__file__).resolve().parent
if str(EP_SRC) not in sys.path: sys.path.insert(0, str(EP_SRC))
import {safe}_contract as C, cc0_assets, cinema_camera, studio_compositor  # noqa: E402

def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.04, loc
    obj.hide_render = obj.hide_viewport = True; col.objects.link(obj)
    return obj

def _build_placeholder_hero(roots: dict[str, Any]) -> Any:
    mat = bpy.data.materials.new("Mat_Hero_Placeholder"); mat.use_nodes = True
    if bsdf := mat.node_tree.nodes.get("Principled BSDF"):
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.72, 0.32, 0.16, 1.0), 0.32
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.08, location=C.HERO_ORIGIN)
    hero = bpy.context.active_object; hero.name, hero.parent = "Hero_Proxy_ReplaceMe", roots["stage1"]
    hero.data.materials.append(mat); return hero

def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    """Deterministic 9-step V17 scene assembly."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # 1. Clean reset
    scene = studio_compositor.configure_16bit_agx_render(samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES, shutter=0.42, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure={exp})  # 2. 16-bit AgX + Motion Blur
    scene.render.use_persistent_data, scene.cycles.transparent_max_bounces = True, 20
    studio_compositor.setup_agx_compositor(mode="{comp}", glare_threshold=1.35, glare_size=0.50, glare_strength=0.25, dispersion=0.0, vignette_factor={vig})  # 3. Linear-light CPU compositor
    col = scene.collection
    roots = {{"stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col), "hero": _make_empty("Root_Hero", C.HERO_ORIGIN, col), "stage2": _make_empty("Root_Stage2", C.STAGE2_ORIGIN, col)}}  # 4. Local roots
    mats: dict[str, Any] = {{}}  # 5. Plug in {safe}_materials.build_all_materials(roots)
    cc0_assets.apply_hdri_world(asset_id="{hdri}", res="2k", strength=1.0, camera_bg_linear={bg_linear})  # 6. 32-bit .exr HDRI (Mode {mode})
    hero = _build_placeholder_hero(roots)  # 7. Plug in hero_*.py (real cc0_assets .blend/.glb/.stl)
    chars: dict[str, Any] = {{}}  # 8. Plug in characters.build_characters(col, mats, roots)
    cam_obj = cinema_camera.build_cinema_camera(col)  # 9. Camera + depsgraph lock
    scene.camera = cam_obj; scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[Build DONE] `{slug}` assembled in {{time.time() - t0:.1f}}s", flush=True)
    return {{"scene": scene, "local_roots": roots, "materials": mats, "hero": hero, "chars": chars, "camera": cam_obj}}

def _parse_frames(csv_str: str) -> list[int]:
    out = [f for t in (x.strip() for x in csv_str.split(",") if x.strip()) for f in (range(int(t.split("-")[0]), int(t.split("-")[1]) + 1) if "-" in t else [int(t)])]
    return sorted({{f for f in out if 1 <= f <= C.TOTAL_FRAMES}})

def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    for flag, kw in (("--preview-frames", {{"default": ""}}), ("--frame-start", {{"type": int, "default": 1}}), ("--frame-end", {{"type": int, "default": C.TOTAL_FRAMES}}), ("--samples", {{"type": int, "default": 16}}), ("--scale", {{"type": int, "default": 200}}), ("--frames-dir", {{"default": "/tmp/{safe}_frames"}}), ("--use-8bit", {{"action": "store_true"}}), ("--save-blend", {{"default": ""}})):
        ap.add_argument(flag, **kw)
    args = ap.parse_args(argv)
    scene = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    out_dir = Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = _parse_frames(args.preview_frames) if args.preview_frames else list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))
    for f in flist:
        scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{{f:04d}}.png"); bpy.ops.render.render(write_still=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Scaffold a V17 modular 3D episode directory.")
    ap.add_argument("slug", help="Episode directory slug (e.g. demo-v2)")
    ap.add_argument("--mode", choices=("A", "B", "C", "D"), default="A")
    ap.add_argument("--out-root", default="episodes")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    safe, ep_dir = sanitize_slug(args.slug), Path(args.out_root) / args.slug
    if ep_dir.exists() and not args.force and not args.dry_run:
        print(f"ERROR: Episode directory already exists: {ep_dir} (pass --force to overwrite)", file=sys.stderr)
        return 1
    files = {
        ep_dir / "PRODUCTION_CONTRACT.md": _production_contract_md(args.slug, safe, args.mode),
        ep_dir / "src" / f"{safe}_contract.py": _contract_py(args.slug, safe),
        ep_dir / "src" / "cinema_camera.py": _cinema_camera_py(safe),
        ep_dir / "src" / "verify_framing.py": _verify_framing_py(safe),
        ep_dir / "src" / f"build_{safe}_scene.py": _build_scene_py(args.slug, safe, args.mode),
    }
    tag = "[DRY-RUN]" if args.dry_run else "[CREATED]"
    print(f"{tag} Episode '{args.slug}' (safe='{safe}', {MODES[args.mode][0]}) -> {ep_dir}")
    for path, content in files.items():
        print(f"  {tag} {path} ({len(content.splitlines())} lines)")
        if not args.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_text(content, encoding="utf-8")
            if path.name == "verify_framing.py": path.chmod(0o755)
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
