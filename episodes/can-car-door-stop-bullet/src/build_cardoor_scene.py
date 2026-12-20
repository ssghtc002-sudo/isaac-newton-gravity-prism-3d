"""build_cardoor_scene.py — Blender 5.3.0 Master Scene Assembler for S3-06 `can-car-door-stop-bullet` (<= 220 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import cardoor_env  # noqa: E402
import cardoor_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_bullet_vfx  # noqa: E402
import hero_cardoor  # noqa: E402
import hero_engine  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_Desert_Env", (0.0, 0.0, 0.0), col),
        "pistol": _make_empty("Root_Pistol_9mm", (0.0, 0.0, 0.0), col),
        "door": _make_empty("Root_Car_Door", (0.0, 0.0, 0.0), col),
        "engine": _make_empty("Root_V8_Engine_Bay", (0.0, 0.0, 0.0), col),
        "bullet_door": _make_empty("Root_Bullet_Door", (C.PISTOL_MUZZLE_X, 0.0, C.DOOR_HIT_Z), col),
        "bullet_engine": _make_empty("Root_Bullet_Engine", (C.ENGINE_BULLET_START_X, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-06 `can-car-door-stop-bullet` Blender 5.3 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.55,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.12,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.sample_clamp_direct = 60.0
    scene.cycles.sample_clamp_indirect = 7.0
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 12
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.35,
        glare_size=0.56,
        glare_strength=0.34,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    roots = _create_local_roots(col)
    mats = cardoor_materials.build_all_materials(roots)
    env_info = cardoor_env.build_environment(col, mats, roots)
    door_info = hero_cardoor.build_hero_cardoor(col, mats, roots)
    engine_info = hero_engine.build_hero_engine(col, mats, roots)
    bullet_info = hero_bullet_vfx.build_hero_bullet_vfx(col, mats, roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "roots": roots, "materials": mats, "env": env_info,
        "door": door_info, "engine": engine_info, "bullet_vfx": bullet_info, "camera": cam_obj,
    }


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    b1_root = built["roots"]["bullet_door"]
    b2_root = built["roots"]["bullet_engine"]
    coin_sk = built["bullet_vfx"]["coin_sk"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | "
        f"{len(built['materials'])} mats | transparent_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )

    ray_occlusions = 0
    ok_prefixes = ("Hero_", "VFX_")
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, vec.length - 0.03))
        occ_tag = "ok"
        if hit and hit_obj is not None and not hit_obj.name.startswith(ok_prefixes):
            ray_occlusions += 1
            occ_tag = f"BLOCKED({hit_obj.name}@{((hit_loc - orig).length):.2f}m)"
        print(
            f"  [f={f:4d}] b1_x={b1_root.matrix_world.translation.x:+.3f} cut={C.door_cutaway_open(f):.2f} "
            f"b2_x={b2_root.matrix_world.translation.x:+.3f} b2_z={b2_root.matrix_world.translation.z:+.3f} "
            f"coin={coin_sk.value:.2f} ray={occ_tag}",
            flush=True,
        )
    # V7 Automated Evaluated-Mesh & Shader Sanity Assertions
    import hero_cardoor_ext as HCE  # noqa: E402
    v7_fails: list[str] = []

    def _eval_world_pts(obj: Any) -> list[Vector]:
        dg = bpy.context.evaluated_depsgraph_get()
        eo = obj.evaluated_get(dg)
        em = eo.to_mesh()
        pts = [eo.matrix_world @ v.co for v in em.vertices]
        eo.to_mesh_clear()
        return pts

    for m_key in ("door_paint_outer", "door_upholstery", "wire_loom"):
        mat = built["materials"][m_key]
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None or bsdf.inputs["Emission Strength"].is_linked or float(bsdf.inputs["Emission Strength"].default_value) > 1e-5:
            v7_fails.append(f"emission_on_{m_key}")
    loom_bsdf = next((n for n in built["materials"]["wire_loom"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if loom_bsdf is None or float(loom_bsdf.inputs["Metallic"].default_value) > 1e-5:
        v7_fails.append("wire_loom_metallic_nonzero")

    # P0-1: Crash beam & bracket EVERY evaluated vertex >= x_outer_skin(z) + 0.010m
    scene.frame_set(265)
    bpy.context.view_layer.update()
    for nm in ("Hero_Door_Crash_Beam", "Hero_Door_Crash_Beam_Bracket"):
        ob = bpy.data.objects.get(nm)
        if ob is None:
            v7_fails.append(f"missing_{nm}")
        else:
            min_clr = min(p.x - (C.DOOR_X_OUTER + HCE.skin_curve_dx(p.z)) for p in _eval_world_pts(ob))
            print(f"  [V7-P0-1] {nm} min_clearance_behind_skin = {min_clr * 1000.0:+.2f} mm (req >= +10.0 mm)", flush=True)
            if min_clr < 0.010:
                v7_fails.append(f"{nm}_clr={min_clr*1000:.2f}mm<10mm")

    # P0-4: Acoustic mat flushness (base face gap <= 3mm, above crash beam)
    ac_obj = bpy.data.objects.get("Hero_Door_Acoustic_Mat")
    if ac_obj is None:
        v7_fails.append("missing_Hero_Door_Acoustic_Mat")
    else:
        max_gap = max(abs(v.co.x - (C.DOOR_X_OUTER + HCE.skin_curve_dx(v.co.z) + 0.0025)) for v in ac_obj.data.vertices)
        min_z_ac = min(v.co.z for v in ac_obj.data.vertices)
        print(f"  [V7-P0-4] Hero_Door_Acoustic_Mat max_gap = {max_gap * 1000.0:.2f} mm (req <= 3.0 mm) | min_z = {min_z_ac:.3f}m", flush=True)
        if max_gap > 0.003:
            v7_fails.append(f"acoustic_mat_gap={max_gap*1000:.2f}mm>3mm")
        if min_z_ac < 0.755:
            v7_fails.append(f"acoustic_mat_min_z={min_z_ac:.3f}<0.755")

    # P0-5a: V8 gouge diameter <= 24mm
    scene.frame_set(948)
    bpy.context.view_layer.update()
    g_obj = bpy.data.objects.get("Hero_V8_Impact_Gouge")
    if g_obj is None:
        v7_fails.append("missing_Hero_V8_Impact_Gouge")
    else:
        g_pts = _eval_world_pts(g_obj)
        g_dia = max(max(p.y for p in g_pts) - min(p.y for p in g_pts), max(p.z for p in g_pts) - min(p.z for p in g_pts))
        print(f"  [V7-P0-5a] Hero_V8_Impact_Gouge diameter = {g_dia * 1000.0:.2f} mm (req <= 24.0 mm)", flush=True)
        if g_dia > 0.024:
            v7_fails.append(f"v8_gouge_dia={g_dia*1000:.2f}mm>24mm")

    # P0-5b: f=1045 flattened coin seated FLAT (`|min_z - rail_top_z| <= 0.001m`, dia <= 23mm, thick 2.2..3.8mm)
    scene.frame_set(1045)
    bpy.context.view_layer.update()
    c_obj = bpy.data.objects.get("Hero_Bullet_Engine")
    if c_obj is None:
        v7_fails.append("missing_Hero_Bullet_Engine")
    else:
        c_pts = _eval_world_pts(c_obj)
        c_min_z, c_max_z = min(p.z for p in c_pts), max(p.z for p in c_pts)
        c_dia = max(max(p.x for p in c_pts) - min(p.x for p in c_pts), max(p.y for p in c_pts) - min(p.y for p in c_pts))
        c_thk = c_max_z - c_min_z
        z_err = abs(c_min_z - C.ENGINE_TRAY_Z)
        print(f"  [V7-P0-5b] f=1045 Coin: min_z={c_min_z:.5f} (rail={C.ENGINE_TRAY_Z:.5f}, err={z_err*1000:.2f}mm) | dia={c_dia*1000:.2f}mm | thk={c_thk*1000:.2f}mm", flush=True)
        if z_err > 0.001:
            v7_fails.append(f"coin_z_err={z_err*1000:.2f}mm>1.0mm")
        if c_dia > 0.023 or c_dia < 0.017:
            v7_fails.append(f"coin_dia={c_dia*1000:.2f}mm")
        if not (0.0020 <= c_thk <= 0.0040):
            v7_fails.append(f"coin_thk={c_thk*1000:.2f}mm")

    vc_obj = bpy.data.objects.get("Hero_V8_Valve_Covers")
    if vc_obj is None:
        v7_fails.append("missing_Hero_V8_Valve_Covers")
    else:
        vc_pts = _eval_world_pts(vc_obj)
        vc_min_x, vc_min_z = min(p.x for p in vc_pts), min(p.z for p in vc_pts)
        print(f"  [V7-P1-2] Hero_V8_Valve_Covers: min_x={vc_min_x:.3f}m, min_z={vc_min_z:.3f}m (n_verts={len(vc_pts)})", flush=True)
        if vc_min_x < 1.90 or vc_min_z < 0.95:
            v7_fails.append(f"valve_cover_stray=({vc_min_x:.2f},{vc_min_z:.2f})")

    cg_obj = bpy.data.objects.get("Hero_Door_Window_Closed")
    if cg_obj is None or min(v.co.y for v in cg_obj.data.vertices) > -0.310:
        v7_fails.append("closed_glass_apillar_fail")
    print(f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} | v7_checks={'PASS' if not v7_fails else 'FAIL:' + ','.join(v7_fails)} ===", flush=True)
    return 0 if (ray_occlusions == 0 and not v7_fails) else 1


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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/cardoor_frames")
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
        return _print_dry_run_telemetry(built)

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
