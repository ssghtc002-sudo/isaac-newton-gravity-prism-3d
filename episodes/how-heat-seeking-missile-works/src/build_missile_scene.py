"""build_missile_scene.py — Blender 5.3.0 Master Scene Assembler for `how-heat-seeking-missile-works` (#06, <= 240 lines)."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import hero_jet_flares  # noqa: E402
import hero_missile  # noqa: E402
import hero_missile_vfx  # noqa: E402
import missile_contract as C  # noqa: E402
import missile_env  # noqa: E402
import missile_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.06
    obj.location = loc
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    """Origin-locked & animated local roots for TexCoord(Object) shaders across missile, drone & env."""
    return {
        "stage": _make_empty("Root_Stage", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "missile": _make_empty("Root_Missile", (0.0, 0.0, 0.0), col),
        "drone": _make_empty("Root_Drone", (0.0, 0.0, 0.0), col),
        "env": _make_empty("Root_Env", (0.0, 0.0, 0.0), col),
        "vfx": _make_empty("Root_VFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full Episode #06 Cycles AgX-Punchy scene (`2160x3840 @ 60fps` at scale=200)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.02,
    )
    scene.render.use_motion_blur = True
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 5
    scene.cycles.volume_bounces = 4
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 0.6
    if hasattr(scene.cycles, "volume_max_steps"):
        scene.cycles.volume_max_steps = 256

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.32,
        glare_size=0.52,
        glare_strength=0.28,
        dispersion=0.0,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = missile_materials.build_materials(local_roots)
    env_info = missile_env.build_environment(col, mats, local_roots)
    missile_info = hero_missile.build_missile(col, mats, local_roots)
    jet_info = hero_jet_flares.build_jet_and_flares(col, mats, local_roots)
    vfx_info = hero_missile_vfx.build_vfx(col, mats, local_roots, missile_info, jet_info)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(
        f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s "
        f"({len(bpy.data.objects)} objs, {len(mats)} mats)",
        flush=True,
    )
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "missile": missile_info,
        "jet": jet_info,
        "vfx": vfx_info,
        "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in csv_str.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if "-" in tok:
            a, b = tok.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def _print_dry_run_telemetry(built: dict[str, Any]) -> None:
    from mathutils import Vector  # type: ignore[import-not-found]

    scene = built["scene"]
    missile, jet, vfx, cam = built["missile"], built["jet"], built["vfx"], built["camera"]
    stencil = missile["stencil"]
    m_root, d_root = missile["root"], jet["root"]
    hatch = missile["hatch"]
    fin0, vane0 = missile["tail"]["fin_pivots"][0], missile["tail"]["vane_pivots"][0]
    fb = vfx["blast"]["fireball"]

    def _xbounds_at(frame: int, root_obj: Any, key: str) -> tuple[float, float]:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        inv_d = d_root.matrix_world.inverted()
        xs: list[float] = []
        for ch in root_obj.children_recursive:
            if ch.type == "MESH" and key in ch.name.lower():
                for b in ch.bound_box:
                    xs.append((inv_d @ (ch.matrix_world @ Vector(b))).x)
        return (min(xs), max(xs)) if xs else (0.0, 0.0)

    sn_nose, sn_noz = _xbounds_at(1, jet["jet"]["sun_root"], "front body rod"), _xbounds_at(1, jet["jet"]["sun_root"], "motor shield")
    ir_nose, ir_noz = _xbounds_at(620, jet["jet"]["ir_root"], "front body rod"), _xbounds_at(620, jet["jet"]["ir_root"], "motor shield")
    decal_left = sum(1 for o in bpy.data.objects if "decal" in o.name.lower())
    cloud_lumps = sum(1 for o in bpy.data.objects if "horizon_cumulus" in o.name.lower() or "clouddeck" in o.name.lower())

    print(
        f"=== DRY-RUN TELEMETRY | mats={len(built['materials'])} | flares={len(jet['flares'])} "
        f"| stencil='{stencil.data.body}' @ ({stencil.location.x:+.3f},{stencil.location.y:+.3f},{stencil.location.z:+.3f}) "
        f"| comp_dev={getattr(scene.render, 'compositor_device', 'CPU')} "
        f"| trans_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )
    print(
        f"  [F16-ORIENT] Sunlit noseX=[{sn_nose[0]:+.2f},{sn_nose[1]:+.2f}] nozX=[{sn_noz[0]:+.2f},{sn_noz[1]:+.2f}] | "
        f"IR noseX=[{ir_nose[0]:+.2f},{ir_nose[1]:+.2f}] nozX=[{ir_noz[0]:+.2f},{ir_noz[1]:+.2f}] | "
        f"belly_decals={decal_left} (stripped={jet['jet'].get('removed_decals', 0)}) | cloud_lumps={cloud_lumps}",
        flush=True,
    )
    assert sn_nose[1] > 2.2 and sn_noz[0] < -2.1, f"Sunlit F-16 backwards: nose={sn_nose} noz={sn_noz}"
    assert ir_nose[1] > 2.2 and ir_noz[0] < -2.1, f"IR F-16 backwards: nose={ir_nose} noz={ir_noz}"
    assert decal_left == 0, f"Stray decal/belly quads remaining: {decal_left}"
    assert cloud_lumps == 0, f"Origami cloud lumps remaining: {cloud_lumps}"

    depsgraph = bpy.context.evaluated_depsgraph_get()
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(int(f))
        bpy.context.view_layer.update()
        a0, a1 = C.hero_aabb_at(float(f))
        ctr = Vector(((a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5, (a0[2] + a1[2]) * 0.5))
        c_pos = cam.matrix_world.translation
        ray_v = ctr - c_pos
        dist = ray_v.length
        hit, h_loc, _, _, h_obj, _ = scene.ray_cast(depsgraph, c_pos, ray_v.normalized(), distance=max(0.05, dist - 0.15))
        occ = f"HIT:{h_obj.name}@{ (h_loc - c_pos).length:.2f}m" if (hit and h_obj and "env" in h_obj.name.lower()) else "CLEAR"
        hatch_vis = int(not hatch.hide_render)
        fin_deg = math.degrees(fin0.rotation_euler.y)
        vane_deg = math.degrees(vane0.rotation_euler.y)
        blast_vis = int(not fb.hide_render)
        print(
            f"  [f={f:4d}] missileX={m_root.location.x:5.2f}m | droneX={d_root.location.x:5.2f}m "
            f"| hatch={hatch_vis} | fin={fin_deg:+5.1f}deg | vane={vane_deg:+5.1f}deg "
            f"| ir={C.ir_vision_blend(float(f)):.2f} | blast={blast_vis} | ray={occ}",
            flush=True,
        )

    for hf in (1892, int(C.EV["tail_blast"])):
        scene.frame_set(hf)
        bpy.context.view_layer.update()
        mn = m_root.matrix_world @ Vector((C.NOSE_APEX_X, 0.0, 0.0))
        dt = d_root.matrix_world @ Vector((C.TAIL_IMPACT_LOCAL_X, 0.0, 0.0))
        err = (mn - dt).length
        print(
            f"  [HIT-CHECK f={hf:4d}] missile_nose=({mn.x:.3f},{mn.y:.3f},{mn.z:.3f}) "
            f"| drone_tail=({dt.x:.3f},{dt.y:.3f},{dt.z:.3f}) | dist={err:.4f}m",
            flush=True,
        )
        if hf == int(C.EV["tail_blast"]):
            assert err < 0.05, f"Missile missed dead-center tail impact at f={hf}: dist={err:.4f}m >= 0.05m"


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/missile_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        _print_dry_run_telemetry(built)
        return 0

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames, max_out_f)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    )
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
            fi = int(src_f)
            scene.frame_set(fi, subframe=src_f - fi)
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
