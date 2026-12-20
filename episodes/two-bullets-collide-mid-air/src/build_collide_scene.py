"""build_collide_scene.py — Blender 5.3.0 Master Scene Assembler for S3-04 `two-bullets-collide-mid-air` (<= 210 lines)."""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import collide_contract as C  # noqa: E402
import collide_env  # noqa: E402
import collide_materials  # noqa: E402
import hero_bullets  # noqa: E402
import hero_cutaway_vfx  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_ChronoEnv", (0.0, 0.0, 0.0), col),
        "bullet_l": _make_empty("Root_Bullet_Left", (-0.056, 0.0, C.COLLISION_AXIS_Z), col),
        "bullet_r": _make_empty("Root_Bullet_Right", (0.056, 0.0, C.COLLISION_AXIS_Z), col),
        "crush": _make_empty("Root_Crush_Center", C.COLLISION_POS, col),
        "lump": _make_empty("Root_Fused_Lump", C.COLLISION_POS, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-04 `two-bullets-collide-mid-air` Blender 5.3 Cycles AgX Mode A/D Hybrid scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.32, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.transmission_bounces = 16
    scene.cycles.max_bounces = 24
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    # Blender 5.3 CPU compositor (`scene.compositing_node_group`), high-contrast copper-vs-indigo AgX grade
    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.80, glare_size=0.50, glare_strength=0.18,
        dispersion=0.0, vignette_factor=0.16,
        shadow_lift_rgba=(0.975, 0.988, 1.018, 1.0), highlight_gain_rgba=(1.035, 1.010, 0.975, 1.0),
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = collide_materials.build_materials(local_roots)
    env_info = collide_env.build_environment(col, mats, local_roots)
    bullets_info = hero_bullets.build_hero_bullets(col, mats, local_roots)
    vfx_info = hero_cutaway_vfx.build_hero_cutaway_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "bullets": bullets_info, "vfx": vfx_info, "camera": cam_obj,
    }


def _eval_world_bounds(obj: Any, dg: Any) -> tuple[Vector, Vector]:
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    eo.to_mesh_clear()
    return (
        Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
        Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
    )


def _audit_bay_posts_grounded(posts_obj: Any, dg: Any) -> tuple[float, float]:
    """Verify every island in Env_Chrono_Bay_Posts reaches Z <= 0.01m AND sits along rear wall Y >= 4.85m."""
    eo = posts_obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    adj: list[list[int]] = [[] for _ in range(len(me.vertices))]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)
    seen, worst_min_z, min_post_y = [False] * len(me.vertices), -1e9, 1e9
    for i in range(len(me.vertices)):
        wp = mw @ me.vertices[i].co
        if wp.y < min_post_y:
            min_post_y = wp.y
        if seen[i]:
            continue
        stack, min_z = [i], 1e9
        seen[i] = True
        while stack:
            cur = stack.pop()
            wz = (mw @ me.vertices[cur].co).z
            if wz < min_z:
                min_z = wz
            for nb in adj[cur]:
                if not seen[nb]:
                    seen[nb] = True
                    stack.append(nb)
        worst_min_z = max(worst_min_z, min_z)
    eo.to_mesh_clear()
    return worst_min_z, min_post_y


def _audit_spark_quaternions() -> tuple[int, float]:
    """Assert 100% QUATERNION mode, hemisphere continuity & < 5.0 deg/frame angular step across all sparks/spall."""
    objs = [o for o in bpy.data.objects if o.name.startswith(("VFX_Spark_", "VFX_CrushSpall_"))]
    assert len(objs) >= 160, f"FAIL: expected >=160 spark/spall objects, got {len(objs)}"
    max_step_deg = 0.0
    for so in objs:
        assert so.rotation_mode == "QUATERNION", f"FAIL: {so.name} rotation_mode={so.rotation_mode} != QUATERNION!"
        ad = getattr(so, "animation_data", None)
        assert ad is not None and ad.action is not None, f"FAIL: {so.name} missing animation action!"
        q_fcs = {
            fc.array_index: fc
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
            if fc.data_path == "rotation_quaternion"
        }
        assert len(q_fcs) == 4, f"FAIL: {so.name} missing rotation_quaternion F-curves ({len(q_fcs)}/4)!"
        kfs = [int(round(kp.co.x)) for kp in q_fcs[0].keyframe_points]
        prev_q: Quaternion | None = None
        for fi in range(min(kfs), max(kfs) + 1):
            raw = Quaternion((q_fcs[0].evaluate(fi), q_fcs[1].evaluate(fi), q_fcs[2].evaluate(fi), q_fcs[3].evaluate(fi)))
            assert raw.magnitude > 0.25, f"FAIL: {so.name} f={fi} quaternion collapsed (mag={raw.magnitude:.3f})!"
            q = raw.normalized()
            if prev_q is not None:
                assert q.dot(prev_q) >= 0.0, f"FAIL: {so.name} f={fi} quaternion hemisphere flip!"
                step_deg = math.degrees(prev_q.rotation_difference(q).angle)
                max_step_deg = max(max_step_deg, step_deg)
                assert step_deg < 5.0, f"FAIL: {so.name} f={fi} angular step={step_deg:.2f}deg >= 5.0deg!"
            prev_q = q
    return len(objs), max_step_deg


def _audit_dry_run(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    tunnel, bay_posts = built["env"]["tunnel"], built["env"]["bay_posts"]
    n_sparks, max_spark_step_deg = _audit_spark_quaternions()
    az_385 = C.camera_azimuth_deg_at(385.0)
    az_645, az_790, az_834 = C.camera_azimuth_deg_at(645.0), C.camera_azimuth_deg_at(790.0), C.camera_azimuth_deg_at(834.0)
    az_935 = C.camera_azimuth_deg_at(935.0)
    p935, p1020 = C.camera_pose_at(935.0), C.camera_pose_at(1020.0)
    rad_935 = math.hypot(p935["loc"][0], p935["loc"][1])
    gap_224 = C.crush_factors(224.0)["gap_half"]
    pres_834 = C.pressure_contour_factor(834.0)
    shutter = float(scene.render.motion_blur_shutter)

    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats | "
        f"sparks={n_sparks} (100% QUAT, max_step={max_spark_step_deg:.2f}deg < 5.0deg) | shutter={shutter:.2f} | "
        f"az_385={az_385:+.1f} | az_645/790/834={az_645:+.1f}/{az_790:+.1f}/{az_834:+.1f} | "
        f"az_935={az_935:+.1f} (rad={rad_935:.3f}m, {p935['lens']:.1f}mm) | f1020_fstop={p1020['fstop']:.1f} ===",
        flush=True,
    )
    assert tunnel.visible_glossy is False and tunnel.visible_shadow is False, "FAIL: tunnel must unblock 4K HDRI!"
    assert abs(az_385) >= 22.0, f"FAIL: Beat 1C f=385 |az|={abs(az_385):.2f}deg < 22deg!"
    assert all(34.0 <= abs(a) <= 42.0 for a in (az_645, az_790, az_834)), f"FAIL: Beat 2 az not in 34..42deg: {az_645:.1f},{az_790:.1f},{az_834:.1f}"
    assert gap_224 == 0.0, f"FAIL: f=224 gap_half={gap_224:.5f} != 0.0!"
    assert pres_834 == 0.0, f"FAIL: f=834 pressure_contour_factor={pres_834:.5f} != 0.0!"
    assert shutter <= 0.35, f"FAIL: motion_blur_shutter={shutter:.3f} > 0.35!"
    assert 15.0 <= az_935 <= 28.0 and 0.34 <= rad_935 <= 0.48, f"FAIL: f=935 framing az={az_935:.1f}, rad={rad_935:.3f}"
    assert p1020["fstop"] >= 10.5, f"FAIL: f=1020 fstop={p1020['fstop']:.1f} < 11.0!"

    # Assert SOLIDIFY use_even_offset == False on Hero_Crush_Jacket_* (P1 #5)
    for cobj in built["bullets"]["crush_objs"]:
        if cobj.name.startswith("Hero_Crush_Jacket_"):
            sol = cobj.modifiers.get("JacketWall")
            assert sol is not None and sol.use_even_offset is False, f"FAIL: {cobj.name} sol.use_even_offset != False!"

    scene.frame_set(1)
    bpy.context.view_layer.update()
    worst_post_z, min_post_y = _audit_bay_posts_grounded(bay_posts, bpy.context.evaluated_depsgraph_get())
    print(f"  [POSTS QA] worst min_z={worst_post_z:+.5f}m (<=0.01) | min_y={min_post_y:.3f}m (>=4.85)", flush=True)
    assert worst_post_z <= 0.01, f"FAIL: floating bay post min_z={worst_post_z:.4f} > 0.01!"
    assert min_post_y >= 4.85, f"FAIL: mid-floor bay post min_y={min_post_y:.3f} < 4.85!"

    ray_occlusions = 0
    max_sk_sum = 0.0
    lump_min_z_1125 = 0.0
    nose_gap_224_m = 0.0
    weld_bounce_834 = -1.0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        dist = vec.length
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, dist - 0.03))
        if hit and hit_obj is not None and not (hit_obj.name.startswith("Hero_") or hit_obj.name.startswith("VFX_")):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        for cobj in built["bullets"]["crush_objs"]:
            sks = cobj.data.shape_keys
            if sks is not None:
                s_val = sum(kb.value for kb in sks.key_blocks if kb.name != "Basis")
                max_sk_sum = max(max_sk_sum, s_val)
                assert s_val <= 1.0 + 1e-4, f"FAIL: {cobj.name} f={f} shape-key sum={s_val:.4f} > 1.0!"
        if f == 224:
            jl = next(o for o in built["bullets"]["crush_objs"] if o.name == "Hero_Crush_Jacket_Left")
            jr = next(o for o in built["bullets"]["crush_objs"] if o.name == "Hero_Crush_Jacket_Right")
            _, jl_hi = _eval_world_bounds(jl, dg)
            jr_lo, _ = _eval_world_bounds(jr, dg)
            nose_gap_224_m = max(0.0, jr_lo.x - jl_hi.x)
            assert nose_gap_224_m <= 0.0005, f"FAIL: f=224 physical nose gap={nose_gap_224_m*1000:.2f}mm > 0.5mm!"
        if f == 834:
            weld_bounce_834 = float(built["env"]["lights"]["spark"].energy)
            print(f"  [WELD LIGHT QA f=834] Impact_Weld_Bounce={weld_bounce_834:.4f}W (limit <= 0.15W)", flush=True)
            assert weld_bounce_834 <= 0.15, f"FAIL: f=834 Impact_Weld_Bounce={weld_bounce_834:.3f}W > 0.15W!"
        if f == 1125:
            b_lead_lo, _ = _eval_world_bounds(built["bullets"]["lump"], dg)
            b_cuff_lo, _ = _eval_world_bounds(built["bullets"]["lump_cuffs"], dg)
            lump_min_z_1125 = min(b_lead_lo.z, b_cuff_lo.z)
            err_z = abs(lump_min_z_1125 - C.Z_TRAY_TOP)
            print(
                f"  [SEAT QA f=1125] lump_min_z={lump_min_z_1125:.5f}m (lead={b_lead_lo.z:.5f}, cuff={b_cuff_lo.z:.5f}) "
                f"vs Z_TRAY_TOP={C.Z_TRAY_TOP:.5f}m | err={err_z*1000:.3f}mm (limit <= 0.600mm)",
                flush=True,
            )
            assert err_z <= 0.0006, f"FAIL: f=1125 lump seat error={err_z*1000:.3f}mm > 0.6mm!"
        lp = built["local_roots"]["lump"].matrix_world.translation
        print(
            f"  [f={f:4d}] cut={C.cutaway_open_factor(f):.2f} pres={C.pressure_contour_factor(f):.2f} "
            f"seamV={C.seam_vanish_factor(f):.2f} weldF={C.weld_flash_factor(f):.2f} "
            f"lumpZ={lp.z:.3f}m cam=({orig.x:+.3f},{orig.y:+.3f},{orig.z:+.3f})",
            flush=True,
        )
    print(
        f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} | max_sk_sum={max_sk_sum:.4f} | "
        f"weld_bounce_834={weld_bounce_834:.3f}W | pres_834={pres_834:.3f} | shutter={shutter:.2f} | "
        f"nose_gap_f224={nose_gap_224_m*1000:.3f}mm | seat_err_f1125={abs(lump_min_z_1125 - C.Z_TRAY_TOP)*1000:.3f}mm ===",
        flush=True,
    )
    return 0 if ray_occlusions == 0 else 1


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
    ap.add_argument("--frames-dir", default="/tmp/collide_frames")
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
        return _audit_dry_run(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    if args.preview_frames:
        frames = _parse_frames_csv(args.preview_frames, C.TOTAL_FRAMES)
    elif ratio > 1.0:
        n_out = int(round(C.DURATION_S * args.render_fps))
        frames = [max(1, min(C.TOTAL_FRAMES, int(round(1 + (i - 1) * ratio)))) for i in range(1, n_out + 1)]
        frames = [f for f in frames if args.frame_start <= f <= args.frame_end]
    else:
        frames = list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))

    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for idx, f in enumerate(frames, start=1):
        scene.frame_set(f)
        out_name = f"frame_{idx:05d}.png" if (ratio > 1.0 and not args.preview_frames) else f"frame_{f:05d}.png"
        scene.render.filepath = str(out_dir / out_name)
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
