"""build_bullet_scene.py — Blender 5.3.0 Master Scene Assembler for `how-bullet-works` (<= 240 lines)."""
from __future__ import annotations

import argparse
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

import bullet_contract as C  # noqa: E402
import bullet_env  # noqa: E402
import bullet_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_bullet_barrel  # noqa: E402
import hero_bullet_cartridge  # noqa: E402
import hero_bullet_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.025
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "cartridge": _make_empty("Root_Cartridge", (C.CASE_BASE_X, 0.0, 0.0), col),
        "primer": _make_empty("Root_Primer", (C.PELLET_X0, 0.0, 0.0), col),
        "chamber": _make_empty("Root_Chamber", (C.CASE_BASE_X, 0.0, 0.0), col),
        "barrel": _make_empty("Root_Barrel", (C.BARREL_START_X, 0.0, 0.0), col),
        "bullet": _make_empty("Root_Bullet", (C.BULLET_START_BASE_X, 0.0, 0.0), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_X, 0.0, 0.0), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-bullet-works` Blender 5.3 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.15,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.35,
        glare_size=0.52,
        glare_strength=0.25,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(bullet_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(bullet_env, "build_environment", "build_environment_and_lighting")(col, mats, local_roots)
    cart_info = hero_bullet_cartridge.build_hero_cartridge(col, mats, local_roots)
    barrel_info = hero_bullet_barrel.build_hero_barrel(col, mats, local_roots)
    vfx_info = hero_bullet_vfx.build_hero_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "cartridge": cart_info,
        "barrel": barrel_info,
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


_CHAMBER_VFX_NAMES = ("VFX_Chamber_35kPSI_Gas", "VFX_Chamber_Core_Fire", "VFX_Chamber_Ember_Flecks")


def _audit_dry_run_clearances(scene: Any, cam: Any, f: int) -> tuple[int, int, float]:
    """Verify camera-to-hero ray clearance, pressure-VFX bounds, and chamber-VFX vertex `max_abs_z <= CHAMBER_INNER_R`."""
    from mathutils import Vector  # type: ignore[import-not-found]

    deps = bpy.context.evaluated_depsgraph_get()
    pose = C.camera_pose_at(float(f))
    cam_p = cam.matrix_world.translation.copy()
    tgt_p = Vector(pose["tgt"])
    dv = tgt_p - cam_p
    dist = dv.length
    ray_occ = 0
    if dist > 0.02:
        hit, hit_loc, _nrm, _idx, hit_obj, _m = scene.ray_cast(deps, cam_p, dv.normalized(), distance=max(0.01, dist - 0.012))
        if hit and hit_obj is not None and not hit_obj.name.startswith("VFX_") and (hit_obj.name.startswith("BG_") or hit_loc.y < -0.055):
            ray_occ += 1

    cols, peak_ch_z = 0, 0.0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if obj.name in _CHAMBER_VFX_NAMES:
            eval_o = obj.evaluated_get(deps)
            mw = eval_o.matrix_world
            max_z = max((abs((mw @ v.co).z) for v in eval_o.data.vertices), default=0.0)
            peak_ch_z = max(peak_ch_z, max_z)
            if max_z > C.CHAMBER_INNER_R:
                print(f"  [CLEARANCE FAIL] f={f} {obj.name} max_abs_z={max_z:.5f}m > CHAMBER_INNER_R={C.CHAMBER_INNER_R:.5f}m", flush=True)
                cols += 1
        elif obj.name.startswith(("VFX_Radial_", "VFX_Rear_Block_", "VFX_Rear_Bounce_", "VFX_Thrust_")):
            eval_o = obj.evaluated_get(deps)
            corners = [eval_o.matrix_world @ Vector(c) for c in eval_o.bound_box]
            max_z = max(abs(v.z) for v in corners)
            min_y = min(v.y for v in corners)
            if max_z > C.CHAMBER_INNER_R + 0.002 or min_y < -0.008:
                cols += 1
        elif obj.name.startswith("BG_Prop_"):
            min_y = min((obj.matrix_world @ Vector(c)).y for c in obj.bound_box)
            if min_y < 0.45:
                cols += 1
    if f >= C.EV["muzzle_exit"]:
        b_obj = bpy.data.objects.get("Bullet_Copper_Jacket")
        if b_obj is not None:
            eb = b_obj.evaluated_get(deps)
            b_min_x = min(((eb.matrix_world @ v.co).x for v in eb.data.vertices), default=0.0)
            for fname in ("VFX_Muzzle_Crown_Core", "VFX_Muzzle_Crown_Flash"):
                fo = bpy.data.objects.get(fname)
                if fo is not None and not fo.hide_render:
                    ef = fo.evaluated_get(deps)
                    f_max_x = max(((ef.matrix_world @ v.co).x for v in ef.data.vertices), default=-99.0)
                    if f_max_x > b_min_x - 0.0010:
                        print(f"  [MUZZLE CLIP FAIL] f={f} {fname} max_x={f_max_x:.5f}m > bullet_min_x-1mm={b_min_x-0.0010:.5f}m", flush=True)
                        cols += 1
                    elif f == 1492:
                        print(f"  [MUZZLE CLEAR PASS] f=1492 {fname} max_x={f_max_x:.5f}m < min_x(bullet)={b_min_x:.5f}m (gap={(b_min_x - f_max_x)*1000:.2f}mm)", flush=True)
    return cols, ray_occ, peak_ch_z


def _print_dry_run_telemetry(built: dict[str, Any]) -> tuple[int, int]:
    scene, cam = built["scene"], built["camera"]
    b_root = built["local_roots"]["bullet"]
    case_obj = built["cartridge"]["case"]
    pin_obj = built["barrel"]["pin"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats ===", flush=True)
    tot_cols, tot_occ, max_ch_z = 0, 0, 0.0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        bx = b_root.matrix_world.translation.x
        spin_deg = b_root.rotation_euler.x * 57.2957795
        swell_v = case_obj.data.shape_keys.key_blocks["Obturation_Swell"].value
        px = pin_obj.matrix_world.translation.x
        cam_p = cam.matrix_world.translation
        c_f, o_f, ch_z = _audit_dry_run_clearances(scene, cam, f)
        vis_vfx = sum(1 for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("VFX_") and not o.hide_render)
        tot_cols += c_f
        tot_occ += o_f
        max_ch_z = max(max_ch_z, ch_z)
        print(
            f"  [f={f:4d}] pin_x={px:+.4f} swell={swell_v:.2f} psi={C.chamber_psi(f):7.0f} "
            f"bullet_x={bx:+.4f} spin={spin_deg:6.1f}deg ({C.spin_rpm_at(f):6.0f} RPM) "
            f"vfx={vis_vfx:2d} ch_z={ch_z:.4f} cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f}) cols={c_f} occ={o_f}",
            flush=True,
        )
    print(
        f"=== QA CLEARANCE SUMMARY: collisions={tot_cols} | ray_occlusions={tot_occ} "
        f"| chamber_vfx_max_abs_z={max_ch_z:.5f}m <= {C.CHAMBER_INNER_R:.5f}m ===",
        flush=True,
    )
    return tot_cols, tot_occ


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/bullet_frames")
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
        tot_cols, tot_occ = _print_dry_run_telemetry(built)
        return 1 if (tot_cols > 0 or tot_occ > 0) else 0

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
