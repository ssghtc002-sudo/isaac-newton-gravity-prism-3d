"""build_katana_scene.py — Blender 5.3.0 Master Scene Assembler for S3-03 `can-katana-cut-bullet-in-half` (<= 220 lines)."""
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

import cinema_camera  # noqa: E402
import hero_bullet_split  # noqa: E402
import hero_katana  # noqa: E402
import katana_contract as C  # noqa: E402
import katana_env  # noqa: E402
import katana_materials  # noqa: E402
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
        "katana": _make_empty("Root_Katana_Hero", (0.0, 0.0, 0.0), col),
        "vise": _make_empty("Root_Precision_Vise", (0.0, 0.0, 0.0), col),
        "bench": _make_empty("Root_Dojo_Bench", (0.0, 0.0, C.Z_BENCH_TOP), col),
        "bullet": _make_empty("Root_Bullet_9mm", (C.BULLET_SPAWN_X, 0.0, 0.0), col),
        "cutaway": _make_empty("Root_Bullet_Cutaway", (0.0, 0.0, 0.0), col),
        "vfx": _make_empty("Root_Split_VFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-03 `can-katana-cut-bullet-in-half` Blender 5.3 Cycles AgX Mode D scene."""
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
        exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 12
    scene.cycles.max_bounces = 16
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=2.05,
        glare_size=0.46,
        glare_strength=0.18,
        dispersion=0.0,
        vignette_factor=0.16,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = katana_materials.build_materials(local_roots)
    env_info = katana_env.build_environment(col, mats, local_roots)
    katana_info = hero_katana.build_hero_katana(col, mats, local_roots["katana"])
    bullet_info = hero_bullet_split.build_hero_bullet_and_split(col, mats, local_roots)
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
        "katana": katana_info,
        "bullet": bullet_info,
        "camera": cam_obj,
    }


def _audit_raycast_and_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    b_root = built["local_roots"]["bullet"]
    h_near = built["bullet"]["half_near"]
    h_far = built["bullet"]["half_far"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    n_lights_bad = sum(
        1 for o in bpy.data.objects
        if o.type == "LIGHT" and (o.visible_camera or o.visible_glossy or o.visible_transmission)
    )
    n_ribbons = sum(1 for o in bpy.data.objects if o.name.startswith("Hero_LeadRibbon_"))
    vise_top_z = C.Z_BENCH_TOP
    for o in built["local_roots"]["vise"].children_recursive:
        if o.type == "MESH":
            for corner in o.bound_box:
                wz = (o.matrix_world @ Vector(corner)).z
                if wz > vise_top_z:
                    vise_top_z = wz
    tsuka_exposed_m = C.TSUKA_EXPOSED_TOP_Z - vise_top_z
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats | "
        f"transparent_bounces={scene.cycles.transparent_max_bounces} | bad_lights={n_lights_bad} | "
        f"lead_ribbons={n_ribbons} | tsuka_exposed={tsuka_exposed_m*100:.1f}cm ===",
        flush=True,
    )
    ray_occlusions = 0
    bad_beat3_ang = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, vec.length - 0.03))
        occluded = bool(hit and hit_obj is not None and not hit_obj.name.startswith(("Hero_", "Brand_")))
        if occluded:
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        ang_deg = C.camera_blade_angle_deg(pose)
        if f >= 793 and ang_deg < 30.0:
            bad_beat3_ang += 1
            print(f"  [ANGLE FAIL f={f}] Beat 3 oblique angle={ang_deg:.1f}deg < 30deg", flush=True)
        cut_root = built["local_roots"]["cutaway"]
        if f <= 536:
            bx = b_root.matrix_world.translation.x
        elif f <= 792:
            bx = cut_root.matrix_world.translation.x
        else:
            bx = h_near.matrix_world.translation.x
        hy = h_far.matrix_world.translation.y if f >= 793 else 0.0
        cam_p = cam.matrix_world.translation
        print(
            f"  [f={f:4d}] sub={pose['subshot']:26s} ang={ang_deg:4.1f}d bx={bx:+.4f} half_y={hy:+.4f} "
            f"leadRim={C.lead_rim_intensity(f):.2f} steelRim={C.steel_rim_intensity(f):.2f} "
            f"cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f})",
            flush=True,
        )
    tsuka_ok = tsuka_exposed_m >= 0.08

    # V3 P0/P1 Hard Assertions:
    # 1. Analytical 9mm ogive strictly monotonic non-increasing across cylinder + ogive (x >= -0.955*LEN) with ZERO dips!
    prof = hero_bullet_split.build_9mm_ogive_profile()
    og_pts = [(x, r) for x, r in prof if x >= -0.955 * C.BULLET_LEN - 1e-7]
    ogive_dips = sum(1 for i in range(len(og_pts) - 1) if og_pts[i + 1][1] > og_pts[i][1] + 1e-7 or og_pts[i + 1][0] <= og_pts[i][0])
    # Also assert ALL Hero_Bullet_Cutaway flat cut-plane faces (lead core mat 2 + copper rim mat 0) face cleanly -Y (zero inversions!)
    cut_mesh = built["bullet"]["cutaway"].data
    cut_bad_nrm = sum(
        1 for p in cut_mesh.polygons
        if not p.use_smooth and abs(p.center.y - (-0.0014)) < 1e-4 and abs(p.normal.y) > 0.5 and p.normal.y > -0.95
    )
    # 2. Mat_Silk_TsukaIto has explicit Mix(RGBA, MULTIPLY, fac=1.0) charcoal-indigo node + Sheen <= 0.16
    m_sk = built["materials"]["silk_tsuka_ito"]
    mul_nodes = [
        n for n in m_sk.node_tree.nodes
        if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY"
        and abs(n.inputs[0].default_value - 1.0) < 1e-3
        and max(n.inputs[7].default_value[:3]) <= 0.06
    ]
    sk_bsdf = next(n for n in m_sk.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    silk_ok = bool(mul_nodes) and (sk_bsdf.inputs["Sheen Weight"].default_value <= 0.16 if "Sheen Weight" in sk_bsdf.inputs else True)
    # 3. Hero_Katana_Blade curved spine quads (mat_index == 1, 4 verts) ALL smooth=True!
    bl_mesh = built["katana"]["blade"].data
    spine_quads = [p for p in bl_mesh.polygons if p.material_index == 1 and len(p.vertices) == 4]
    spine_flat = sum(1 for p in spine_quads if not p.use_smooth)
    spine_ok = len(spine_quads) > 0 and spine_flat == 0
    # 4. Shot 1C f=488 orbital push-in distance <= 0.90m
    p488 = C.camera_pose_at(488.0)
    d488 = (Vector(p488["loc"]) - Vector(p488["tgt"])).length
    d488_ok = d488 <= 0.90
    # 5. Dense visible spark counts at f=488, f=835 (dual-sided -Y & +Y), f=975, f=1140 + 28 spall flecks
    def _vis_count(objs: list[Any], fr: int) -> int:
        scene.frame_set(fr)
        return sum(1 for o in objs if not o.hide_render)
    n_kiss_488 = _vis_count(built["bullet"]["vfx"]["kiss_sparks"], 488)
    n_sp_835 = _vis_count(built["bullet"]["vfx"]["sparks"], 835)
    scene.frame_set(835)
    bpy.context.view_layer.update()
    vis_835 = [o for o in built["bullet"]["vfx"]["sparks"] if not o.hide_render]
    sp_835_neg_y = sum(1 for o in vis_835 if o.matrix_world.translation.y < 0.0)
    sp_835_pos_y = sum(1 for o in vis_835 if o.matrix_world.translation.y > 0.0)
    n_sp_975 = _vis_count(built["bullet"]["vfx"]["sparks"], 975)
    n_sp_1140 = _vis_count(built["bullet"]["vfx"]["sparks"], 1140)
    n_fl_835 = _vis_count(built["bullet"]["vfx"]["spall_flecks"], 835)
    wave_c_n = sum(1 for o in built["bullet"]["vfx"]["sparks"] if int(o.name.split("_")[-1]) >= 88)
    sparks_ok = (
        n_kiss_488 >= 24 and n_sp_835 >= 44 and sp_835_neg_y >= 12 and sp_835_pos_y >= 12
        and n_sp_975 >= 35 and n_sp_1140 >= 40 and wave_c_n >= 40 and n_fl_835 >= 28
    )
    # 6. V6 Shader, Wake & Macro-DoF Assertions (Backfacing bypass, r>=1.18*R, fstop(42)>=5.5, contour gains)
    glint_obj = built["bullet"]["vfx"]["glint"]
    glint_rad = max(v.co.length for v in glint_obj.data.vertices)
    gl_nt = built["materials"]["edge_kiss_flash"].node_tree
    gl_has_len = any(n.type == "VECT_MATH" and n.operation == "LENGTH" for n in gl_nt.nodes)
    gl_dot = next((n for n in gl_nt.nodes if n.type == "VECT_MATH" and n.operation == "DOT_PRODUCT"), None)
    gl_socks = {lk.from_socket.name for lk in gl_nt.links if gl_dot and lk.to_node == gl_dot and lk.from_node.type == "NEW_GEOMETRY"}
    glint_ok = (not gl_has_len) and gl_socks == {"Normal", "Incoming"} and (glint_rad <= 0.005)
    ld_gain_nd = built["materials"]["lead_fresh_cut"].node_tree.nodes.get("LeadPeakEmissionGain")
    hm_gain_nd = built["materials"]["katana_steel_hamon"].node_tree.nodes.get("HamonPeakEmissionGain")
    lead_em_peak = float(ld_gain_nd.inputs[1].default_value) if ld_gain_nd else 99.0
    hamon_em_peak = float(hm_gain_nd.inputs[1].default_value) if hm_gain_nd else 99.0
    em_caps_ok = (3.80 <= lead_em_peak <= 5.20) and (2.80 <= hamon_em_peak <= 4.00)
    ox_bsdf = next(n for n in built["materials"]["lead_base_oxidized"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    ox_ior, ox_met = float(ox_bsdf.inputs["IOR"].default_value), float(ox_bsdf.inputs["Metallic"].default_value)
    ox_ok = (ox_ior <= 1.12) and (abs(ox_met) < 1e-6)
    wk_nt = built["materials"]["supersonic_slipstream"].node_tree
    wk_bf_nd = wk_nt.nodes.get("WakeBackfacingBypass")
    wk_bf_ok = bool(
        wk_bf_nd and any(lk.from_node.type == "NEW_GEOMETRY" and lk.from_socket.name == "Backfacing" and lk.to_node == wk_bf_nd for lk in wk_nt.links)
        and any(lk.from_node.type == "BSDF_TRANSPARENT" and lk.to_node == wk_bf_nd and lk.to_socket == wk_bf_nd.inputs[2] for lk in wk_nt.links)
    )
    wk_mesh = built["bullet"]["wake"].data
    wk_min_r = min(math.hypot(v.co.y, v.co.z) for v in wk_mesh.vertices)
    wk_inward = sum(1 for p in wk_mesh.polygons if (p.normal.y * p.center.y + p.normal.z * p.center.z) <= 0.0)
    ws_obj = built["bullet"]["wake_streaks_1a"]
    ws_min_r = min(math.hypot(v.co.y, v.co.z) for v in ws_obj.data.vertices)
    scene.frame_set(42)
    bpy.context.view_layer.update()
    fstop_42 = float(cam.data.dof.aperture_fstop)
    ws_vis_42 = not ws_obj.hide_render
    scene.frame_set(165)
    ws_hid_165 = ws_obj.hide_render
    wk_r_ok = (wk_min_r >= 1.18 * C.BULLET_RADIUS) and (wk_inward == 0) and (ws_min_r >= 1.16 * C.BULLET_RADIUS) and ws_vis_42 and ws_hid_165
    fstop42_ok = fstop_42 >= 5.5

    print(
        f"=== DRY-RUN V7 QA GATE: ray_occlusions={ray_occlusions} bad_lights={n_lights_bad} lead_ribbons={n_ribbons} "
        f"bad_beat3_ang={bad_beat3_ang} tsuka={tsuka_exposed_m*100:.1f}cm(ok={tsuka_ok}) | "
        f"ogive_dips={ogive_dips} cut_bad_nrm={cut_bad_nrm} silk_mul={silk_ok} "
        f"spine_smooth={len(spine_quads)-spine_flat}/{len(spine_quads)}(ok={spine_ok}) d488={d488:.3f}m(ok={d488_ok}) | "
        f"wake_bf={wk_bf_ok} wake_min_r={wk_min_r/C.BULLET_RADIUS:.2f}R streaks_r={ws_min_r/C.BULLET_RADIUS:.2f}R(42={ws_vis_42},165h={ws_hid_165},ok={wk_r_ok}) fstop42={fstop_42:.2f}(ok={fstop42_ok}) | "
        f"glint_r={glint_rad:.4f}m(ok={glint_ok}) em_peak(lead/hamon)={lead_em_peak:.2f}/{hamon_em_peak:.2f}(ok={em_caps_ok}) "
        f"ox_base(IOR={ox_ior:.2f},Met={ox_met:.2f},ok={ox_ok}) | "
        f"sparks(488/835[-Y,+Y]/975/1140/waveC)={n_kiss_488}/{n_sp_835}[{sp_835_neg_y},{sp_835_pos_y}]/{n_sp_975}/{n_sp_1140}/{wave_c_n} "
        f"flecks835={n_fl_835}(ok={sparks_ok}) ===",
        flush=True,
    )
    ok = (
        ray_occlusions == 0 and n_lights_bad == 0 and n_ribbons == 0 and bad_beat3_ang == 0 and tsuka_ok
        and ogive_dips == 0 and cut_bad_nrm == 0 and silk_ok and spine_ok and d488_ok and sparks_ok
        and glint_ok and em_caps_ok and ox_ok and wk_bf_ok and wk_r_ok and fstop42_ok
    )
    return 0 if ok else 1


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
    ap.add_argument("--frames-dir", default="/tmp/katana_frames")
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
        return _audit_raycast_and_telemetry(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.preview_frames:
        frames = _parse_frames_csv(args.preview_frames, C.TOTAL_FRAMES)
    else:
        n_out = int(round(args.frame_end / ratio))
        frames = [max(1, min(C.TOTAL_FRAMES, int(round(1 + (i - 1) * ratio)))) for i in range(args.frame_start, n_out + 1)]

    for idx, fi in enumerate(frames, start=1):
        scene.frame_set(fi)
        out_name = f"frame_{fi:04d}.png" if args.preview_frames else f"frame_{args.frame_start + idx - 1:04d}.png"
        scene.render.filepath = str(out_dir / out_name)
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
