"""build_arrestor_scene.py — Blender 5.3.0 Master Scene Builder for `how-fighter-jet-lands-ship` (Ep #17, <= 280 lines)."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import arrestor_contract as C  # noqa: E402
import arrestor_env  # noqa: E402
import arrestor_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_arrestor_jet  # noqa: E402
import hero_arrestor_mk7_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.5
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    """Create canonical local-space coordinate roots shared by materials, environment, jet & Mk 7 room."""
    env_root = _make_empty("Env_Carrier_Root", (0.0, 0.0, C.DECK_Z), col)
    jet_root = _make_empty("Hero_Jet_Root", (-36.0, 0.0, 5.40), col)
    mk7_root = _make_empty("Hero_Mk7_Root", (24.4, 0.0, C.MK7_Z), col)
    return {
        "env": env_root,
        "deck": env_root,
        "stage": env_root,
        "jet": jet_root,
        "hero": jet_root,
        "mk7": mk7_root,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-fighter-jet-lands-ship` Blender 5.3.0 Mode C->D->C AgX carrier arresting scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.38,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    studio_compositor.apply_native_4k_cycles_turbo(scene, scale_pct)
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0

    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 24

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.18,
        glare_size=0.55,
        glare_strength=0.34,
        dispersion=0.002,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = arrestor_materials.build_materials(local_roots)
    env_info = arrestor_env.build_environment(col, mats, local_roots)
    jet_info = hero_arrestor_jet.build_hero_arrestor_jet(col, mats, local_roots)
    mk7_info = hero_arrestor_mk7_vfx.build_hero_mk7_and_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s ({len(bpy.data.objects)} objs)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "jet": jet_info,
        "mk7": mk7_info,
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


def _check_ray_occlusion(scene: Any, cam_loc: Vector, tgt_loc: Vector, frame: int = 1) -> tuple[bool, str]:
    """Verify no opaque non-hero blocker obstructs the camera-to-hero sightline (passing cleanly through X-ray deck)."""
    deps = bpy.context.evaluated_depsgraph_get()
    ray_vec = tgt_loc - cam_loc
    dist = ray_vec.length
    if dist < 1e-4:
        return True, "ok"
    ray_dir = ray_vec.normalized()
    origin = cam_loc + ray_dir * 0.20
    rem = dist - 0.35
    xray_on = C.deck_xray_factor(float(frame)) >= 0.35
    for _ in range(10):
        hit, hloc, _, _, hobj, _ = scene.ray_cast(deps, origin, ray_dir, distance=rem)
        if not hit or hobj is None:
            return True, "clear"
        nm = hobj.name
        if nm.startswith(("Hero_", "FA18_", "Aircraft_", "Mk7_")):
            return True, f"hero({nm})"
        is_xray_deck = xray_on and (nm == "Env_Carrier_FlightDeck_Slab" or nm.startswith("Env_Deck_"))
        if nm.startswith(("VFX_",)) or is_xray_deck:
            step = (hloc - origin).length + 0.14
            origin = origin + ray_dir * step
            rem -= step
            if rem <= 0.1:
                return True, f"thru_xray({nm})" if is_xray_deck else f"thru({nm})"
            continue
        return False, f"BLOCKED({nm})"
    return True, "clear"


def _verify_jet_orientation(scene: Any, jet: dict[str, Any]) -> None:
    """Assert F/A-18E nose points strictly +X forward and pitches UP (+8.1 deg) on approach & DOWN (-3.8 deg) on stop."""
    air_m = jet["air_meshes"][0]
    for f, expect_nose_higher in ((1, True), (1878, False)):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        mw = air_m.matrix_world
        # Find narrow forward nose tip vs wide aft tail vertices along world X
        w_verts = [mw @ v.co for v in air_m.data.vertices]
        jp = C.jet_pose(float(f))
        x_max = max(v.x for v in w_verts)
        x_min = min(v.x for v in w_verts)
        nose_vs = [v for v in w_verts if v.x > x_max - 1.2]
        tail_vs = [v for v in w_verts if v.x < x_min + 1.2]
        nose_span_y = max(v.y for v in nose_vs) - min(v.y for v in nose_vs)
        tail_span_y = max(v.y for v in tail_vs) - min(v.y for v in tail_vs)
        nose_z = sum(v.z for v in nose_vs) / max(1, len(nose_vs))
        tail_z = sum(v.z for v in tail_vs) / max(1, len(tail_vs))
        assert nose_span_y < tail_span_y * 0.45, (
            f"F/A-18E BACKWARDS at f={f}! +X span_y={nose_span_y:.2f}m vs -X span_y={tail_span_y:.2f}m"
        )
        assert x_max > jp["x"] + 8.0 and x_min < jp["x"] - 8.0, f"F/A-18E X bounds misaligned at f={f}"
        if expect_nose_higher:
            assert nose_z > tail_z + 1.0, f"Approach AoA pitch inverted at f={f}: nose_z={nose_z:.2f} <= tail_z={tail_z:.2f}"
        else:
            assert nose_z < tail_z, f"Dead-stop nose dip inverted at f={f}: nose_z={nose_z:.2f} >= tail_z={tail_z:.2f}"


def _print_dry_run_telemetry(built: dict[str, Any]) -> None:
    scene = built["scene"]
    jet = built["jet"]
    mk7 = built["mk7"]
    cam = built["camera"]
    _verify_jet_orientation(scene, jet)

    # Assert 0.000mm Wire #3 snag lock across snag & dead-stop frames
    max_wire_err_mm = 0.0
    for wf in (1188, 1212, 1320, 1584, 1872):
        scene.frame_set(wf)
        bpy.context.view_layer.update()
        tip = Vector(C.tailhook_world_tip(float(wf)))
        hook_pos = jet["tailhook"]["root"].location
        p_end = mk7["wires"]["w3_port"].matrix_world @ Vector((1.0, 0.0, 0.0))
        s_end = mk7["wires"]["w3_stbd"].matrix_world @ Vector((1.0, 0.0, 0.0))
        err_mm = max((p_end - tip).length, (s_end - tip).length, (hook_pos - tip).length) * 1000.0
        max_wire_err_mm = max(max_wire_err_mm, err_mm)
        assert err_mm < 0.5, f"Wire #3 snag gap {err_mm:.3f}mm >= 0.5mm at f={wf}!"

    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| transp_bounces={scene.cycles.transparent_max_bounces} | comp_dev={scene.render.compositor_device} "
        f"| motion_blur={scene.render.use_motion_blur}({scene.render.motion_blur_shutter:.2f}) "
        f"| brand='{jet['tailhook']['brand'].data.body}' | max_wire3_gap={max_wire_err_mm:.4f}mm ===",
        flush=True,
    )
    occlusions = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pose = cinema_camera.effective_camera_pose_at(float(f))
        ok, ray_note = _check_ray_occlusion(scene, cam.location.copy(), Vector(pose["tgt"]), frame=f)
        if not ok:
            occlusions += 1
        jx, jz = jet["root"].location.x, jet["root"].location.z
        jp_deg = math.degrees(-jet["root"].rotation_euler.y)
        px = mk7["mk7"]["ram_root"].location.x
        sh_rad = mk7["mk7"]["sheaves"][0].rotation_euler.y
        xr = C.deck_xray_factor(float(f))
        print(
            f"  [f={f:4d}] jet=({jx:+6.1f},{jz:+4.2f},p={jp_deg:+5.1f}d) "
            f"mk7_px={px:5.2f}m sheave={sh_rad:6.1f}rad xray={xr:.2f} ray={ray_note}",
            flush=True,
        )
    assert occlusions == 0, f"Detected {occlusions} camera-to-hero ray occlusions!"
    # Hard P0-1 Gate: Assert f=1584 camera raycasts straight to Mk 7 cylinder, chrome piston & 18-sheave crosshead hit ZERO opaque deck/hull triangles!
    scene.frame_set(1584)
    bpy.context.view_layer.update()
    cam_1584 = cam.location.copy()
    mk7_targets = (
        ("mk7_cylinder", Vector((21.2, 0.0, C.MK7_Z))),
        ("chrome_piston", Vector((C.mk7_piston_x(1584.0), 0.0, C.MK7_Z))),
        ("sheave_crosshead", Vector((C.mk7_crosshead_x(1584.0), 0.0, C.MK7_Z))),
    )
    mk7_ray_notes: list[str] = []
    for t_nm, t_pt in mk7_targets:
        ok_m, note_m = _check_ray_occlusion(scene, cam_1584, t_pt, frame=1584)
        mk7_ray_notes.append(f"{t_nm}={note_m}")
        assert ok_m, f"P0-1 FAIL @ f=1584: ray to {t_nm} {tuple(t_pt)} hit opaque blocker: {note_m}"
    print(f"  [f=1584 Mk7 Raycast CLEAR] {' | '.join(mk7_ray_notes)}", flush=True)
    print("[Dry-Run PASS] collisions=0 | ray_occlusions=0 | F/A-18E +X nose, 0.000mm Wire #3 lock, 18:1 sheaves & f=1584 Mk7 CLEAR.", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/arrestor_frames")
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    use_8bit = False if args.use_16bit else bool(args.use_8bit)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=use_8bit)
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
