"""build_tp_scene.py — Blender 5.3.0 Master Scene Assembler & Dry-Run Auditor for S3-11 `how-many-toilet-paper-rolls-stop-bullet` (<= 340 lines)."""
from __future__ import annotations

import argparse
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
import hero_bullets_vfx  # noqa: E402
import hero_caliper_gauge  # noqa: E402
import hero_deagle_guns  # noqa: E402
import hero_tp_cutaways  # noqa: E402
import hero_tp_rolls  # noqa: E402
import studio_compositor  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
import tp_contract as C  # noqa: E402
import tp_env  # noqa: E402
import tp_materials  # noqa: E402


def _make_local_root(col: Any) -> Any:
    obj = bpy.data.objects.new("TP_LocalRoot", None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = (0.0, 0.0, 0.0)
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-11 `how-many-toilet-paper-rolls-stop-bullet` Blender 5.3 Cycles AgX Mode C scene."""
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
        exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 16
    scene.cycles.max_bounces = 16
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    local_root = _make_local_root(scene.collection)
    mats = tp_materials.build_all_materials(local_root)
    env_root, brand_obj = tp_env.build_environment(scene, mats)
    guns = hero_deagle_guns.build_desert_eagles(scene, mats)
    bullets_vfx = hero_bullets_vfx.build_bullets_and_vfx(scene, mats)
    rolls = hero_tp_rolls.build_twin_lane_rolls(scene, mats)
    cutaways = hero_tp_cutaways.build_roll_cutaways(scene, mats)
    caliper = hero_caliper_gauge.build_caliper_and_gates(scene, mats)
    cam_obj, tgt_obj = cinema_camera.build_camera(scene)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_root": local_root, "materials": mats,
        "env_root": env_root, "brand": brand_obj, "guns": guns,
        "bullets_vfx": bullets_vfx, "rolls": rolls, "cutaways": cutaways,
        "caliper": caliper, "camera": cam_obj, "camera_target": tgt_obj,
    }


def _cam_ndc(scene: Any, cam: Any, pt_world: Vector) -> tuple[float, float, float]:
    """Project `pt_world` using Blender's exact evaluated camera matrix & lens (9:16 NDC in -1..+1)."""
    from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]

    co = world_to_camera_view(scene, cam, pt_world)
    return (float(co.x) * 2.0 - 1.0, float(co.y) * 2.0 - 1.0, float(co.z))


def _audit_scene_invariants(built: dict[str, Any]) -> tuple[list[str], int]:
    """Real Blender 5.3 geometric, muzzle-alignment, raycast occlusion, zero-parallax & brand audit."""
    scene, cam = built["scene"], built["camera"]
    errs: list[str] = []
    ray_occlusions = 0

    # 1. Stealth AREA/POINT lights (zero camera/glossy/transmission mirror bars)
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type in ("AREA", "POINT"):
            if getattr(o, "visible_camera", False) or getattr(o, "visible_glossy", False) or getattr(o, "visible_transmission", False):
                errs.append(f"light_vis_flag:{o.name}")

    # 2. Neutral matte GOYAL S MO silver material (Emission == 0.0)
    bsdf_b = next((n for n in built["materials"]["brand_silver"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_b is None or float(bsdf_b.inputs["Emission Strength"].default_value) > 0.0:
        errs.append("brand_silver_emissive")

    # 3. Gun 1 & Gun 2 world muzzle alignment <= 2.0 mm at rest (f=1) & fire frames (f=18, 1138)
    g1_root, g2_root = built["guns"]["gun1_root"], built["guns"]["gun2_root"]
    mz_local = Vector(hero_deagle_guns.DE_MUZZLE_LOCAL)
    for lbl, gro, yl, f_chk in (("G1_rest", g1_root, C.Y_LANE1, 1), ("G1_fire", g1_root, C.Y_LANE1, C.EV["shot1_fire"]),
                                ("G2_rest", g2_root, C.Y_LANE2, 1), ("G2_fire", g2_root, C.Y_LANE2, C.EV["shot2_fire"])):
        scene.frame_set(f_chk)
        bpy.context.view_layer.update()
        mw = gro.matrix_world @ mz_local
        exp = Vector((C.X_MUZZLE, yl, 0.0))
        d_mm = (mw - exp).length * 1000.0
        print(f"  [MUZZLE {lbl} f={f_chk:4d}] world=({mw.x:+.4f},{mw.y:+.4f},{mw.z:+.4f}) err={d_mm:.2f}mm", flush=True)
        if d_mm > 2.0:
            errs.append(f"muzzle_misalign_{lbl}:{d_mm:.2f}mm>2.0mm")

    b1_root, b2_root = built["bullets_vfx"]["bullet1_root"], built["bullets_vfx"]["bullet2_root"]
    sl1, sl2 = built["caliper"]["slider_l1"], built["caliper"]["slider_l2"]
    b_front = bpy.data.objects.get("Brand_GoyalSMo")
    b_payoff = bpy.data.objects.get("Brand_GoyalSMo_Payoff")
    if b_front is None or b_payoff is None:
        errs.append("missing_brand_nameplates")

    # 4. Sweep all 12 QA_HERO_FRAMES for raycast occlusion, zero-parallax caliper, subtitle clearance & brand clip
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cam_p = cam.matrix_world.translation
        lane = 1 if f < C.EV["shot2_fire"] else 2
        b_root = b1_root if lane == 1 else b2_root
        slider = sl1 if lane == 1 else sl2
        b_pos = b_root.matrix_world.translation
        s_x = float(slider.matrix_world.translation.x)
        ry = C.Y_RAIL1_FRONT if lane == 1 else C.Y_RAIL2_FRONT

        # 4a. Camera -> Hero target & Camera -> Active bullet raycast check
        tgt_p = Vector(C.camera_pose_at(float(f))["tgt"])
        for ray_tag, dst_p in (("tgt", tgt_p), ("bul", b_pos)):
            if ray_tag == "bul" and f == 1050:
                continue  # Shot 6A shows central 1-vs-2-ply comparison rolls, bullet1 is frozen at 16 off-right
            dv = dst_p - cam_p
            if dv.length < 0.06:
                continue
            hit, hloc, _hn, _hi, hobj, _hm = scene.ray_cast(dg, cam_p, dv.normalized(), distance=max(0.05, dv.length - 0.018))
            if hit and hobj is not None:
                nm = hobj.name
                ok_prefix = ("Hero_", "VFX_", "DE1_", "DE2_", "Cutaway_")
                if f in (128, 336, 1050, 1214, 1416):
                    ok_prefix = ok_prefix + ("TP_",)
                elif f == 1146 and ray_tag == "tgt":
                    ok_prefix = ok_prefix + ("TP_L2_",)
                if not nm.startswith(ok_prefix):
                    ray_occlusions += 1
                    print(f"  [OCCLUSION f={f:4d} {ray_tag}] blocked by {nm} at d={(hloc - cam_p).length:.3f}m", flush=True)

        # 4b. Orthogonal zero-parallax caliper + bench-apron sightline + subtitle clearance
        if f in (510, 660, 862, 1296):
            bnx, bny, _ = _cam_ndc(scene, cam, b_pos)
            snx, sny, _ = _cam_ndc(scene, cam, Vector((s_x, ry, C.Z_RAIL_CTR)))
            _, rbot_y, _ = _cam_ndc(scene, cam, Vector((s_x, ry, C.Z_RAIL_BOT)))
            dx_par = abs(bnx - snx)
            if dx_par > 0.015:
                errs.append(f"parallax_f{f}:dx={dx_par:.4f}>0.015")
            if rbot_y < -0.44:
                errs.append(f"gauge_low_f{f}:botY={rbot_y:+.3f}<-0.44")
            rv = Vector((s_x, ry - 0.002, C.Z_RAIL_BOT + 0.002)) - cam_p
            rh, rloc, _rn, _ri, robj, _rm = scene.ray_cast(dg, cam_p, rv.normalized(), distance=max(0.05, rv.length - 0.005))
            if rh and robj is not None and not robj.name.startswith("Hero_"):
                ray_occlusions += 1
                print(f"  [CALIPER_OCCLUSION f={f:4d}] blocked by {robj.name} at d={(rloc - cam_p).length:.3f}m", flush=True)
            print(f"  [ORTHO f={f:4d}] bul=({bnx:+.3f},{bny:+.3f}) cal_x={snx:+.3f} dx={dx_par:.4f} rail_botY={rbot_y:+.3f}", flush=True)

        # 4c. Dead-stop accuracy on Gold 16 (f=862) & Gold 26 (f=1296)
        if f in (862, 1296):
            exp_x = C.LANE1_STOP_X if f == 862 else C.LANE2_STOP_X
            err_mm = abs(float(b_pos.x) - exp_x) * 1000.0
            if err_mm > 2.0:
                errs.append(f"deadstop_err_f{f}:{err_mm:.2f}mm>2.0mm")

        # 4d. GOYAL S MO nameplate clip & ray visibility check across ALL 12 QA frames
        for b_tag, b_obj, pos, hx, hz, expect_vis in (
            ("front", b_front, C.BRAND_POS, C.BRAND_PLATE_HALF_X, C.BRAND_PLATE_HALF_Z, f == 128),
            ("payoff", b_payoff, C.BRAND_PAYOFF_POS, C.BRAND_PAYOFF_HALF_X, C.BRAND_PAYOFF_HALF_Z, f == 1416),
        ):
            if b_obj is None:
                continue
            pts = [Vector((pos[0] + dx, pos[1], pos[2] + dz)) for dx in (-hx, hx) for dz in (-hz, hz)]
            ndcs = [_cam_ndc(scene, cam, pt) for pt in pts]
            xs, ys, ds = [p[0] for p in ndcs], [p[1] for p in ndcs], [p[2] for p in ndcs]
            any_in = min(ds) > 0.10 and max(xs) > -1.01 and min(xs) < 1.01 and max(ys) > -1.01 and min(ys) < 1.01
            if expect_vis:
                if min(ds) < 0.10 or max(abs(min(xs)), abs(max(xs))) > 0.82 or min(ys) < -0.44:
                    errs.append(f"brand_{b_tag}_clip_f{f}:X=[{min(xs):+.2f},{max(xs):+.2f}],Y=[{min(ys):+.2f},{max(ys):+.2f}]")
                bv = Vector(pos) - cam_p
                bh, bloc, _bn, _bi, bhit, _bm = scene.ray_cast(dg, cam_p, bv.normalized(), distance=max(0.05, bv.length - 0.012))
                if bh and bhit is not None and not bhit.name.startswith("Brand_"):
                    ray_occlusions += 1
                    print(f"  [BRAND_OCCLUSION f={f:4d} {b_tag}] blocked by {bhit.name}", flush=True)
            elif any_in:
                if max(abs(min(xs)), abs(max(xs))) > 0.86 or min(ys) < -0.46:
                    errs.append(f"brand_{b_tag}_halfclip_f{f}:X=[{min(xs):+.2f},{max(xs):+.2f}],Y=[{min(ys):+.2f},{max(ys):+.2f}]")

    return errs, ray_occlusions


def _audit_v5_tickets(built: dict[str, Any]) -> list[str]:
    scene, cam, errs = built["scene"], built["camera"], []
    mf = built["materials"]["muzzle_fireball"]
    nt_types, n_princ = {n.type for n in mf.node_tree.nodes}, sum(1 for n in mf.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if n_princ != 0 or not {"EMISSION", "BSDF_TRANSPARENT", "LIGHT_PATH"}.issubset(nt_types): errs.append(f"v6_fireball_shader:princ={n_princ}")
    mfs = built["bullets_vfx"]["muzzle_flashes"]
    all_sh = [o for m in mfs for o in m["shells"]]
    all_sp = [o for m in mfs for o in m["sparks"]]
    bad_vis = [o.name for o in (all_sh + all_sp) if getattr(o, "visible_diffuse", True) or getattr(o, "visible_shadow", True)]
    if bad_vis or len(all_sh) != 6 or len(all_sp) != 128: errs.append(f"v6_muzzle_vis:bad={len(bad_vis)},sh={len(all_sh)},sp={len(all_sp)}")
    l1, l2 = bpy.data.objects.get("Light_MuzzleFlash_L1"), bpy.data.objects.get("Light_MuzzleFlash_L2")
    scene.frame_set(22); bpy.context.view_layer.update(); e22 = float(l1.data.energy) if l1 else -1.0
    xmax1 = max((sh.matrix_world @ v.co).x - C.X_MUZZLE for sh in mfs[0]["shells"] for v in sh.data.vertices)
    scene.frame_set(1146); bpy.context.view_layer.update(); e1146 = float(l2.data.energy) if l2 else -1.0
    xmax2 = max((sh.matrix_world @ v.co).x - C.X_MUZZLE for sh in mfs[1]["shells"] for v in sh.data.vertices)
    if not (abs(e22 - 2.2) < 0.05 and abs(e1146 - 2.2) < 0.05 and e22 <= 2.5 and e1146 <= 2.5): errs.append(f"v6_muzzle_light:f22={e22:.2f},f1146={e1146:.2f}")
    if max(xmax1, xmax2) > 0.070: errs.append(f"v6_muzzle_xmax:L1={xmax1:.4f},L2={xmax2:.4f}>0.070")
    print(f"  [V6 f=22 & 1146] Light_MuzzleFlash=({e22:.2f}W,{e1146:.2f}W <=2.5W) | blast_x_max=({xmax1:.4f}m,{xmax2:.4f}m <=0.070m) | shells={len(all_sh)} sparks={len(all_sp)} bad_vis={len(bad_vis)} | princ={n_princ}", flush=True)
    l2_sn = built["bullets_vfx"]["snow_shreds"]["lane2"]
    l2_sn_1146 = sum(1 for o in l2_sn if not o.hide_render)
    r12_carve = max(float(bpy.data.objects[nm].data.shape_keys.key_blocks[k].value) for nm in ("Cutaway_L2_R01", "Cutaway_L2_R02") for k in ("BoreCarve_L", "BoreCarve_R"))
    cal_hid = bool(bpy.data.objects["Hero_SliderGlowPod_L2"].hide_render and bpy.data.objects["Hero_GaugeFill_L2"].hide_render)
    if l2_sn_1146 != 0 or r12_carve > 1e-4 or not cal_hid: errs.append(f"v6_f1146:sn={l2_sn_1146},carve={r12_carve:.3f},cal_hid={cal_hid}")
    print(f"  [V6 f=1146] L2_snow_vis={l2_sn_1146} | R1/R2 carve={r12_carve:.3f} | L2 caliper hidden={cal_hid}", flush=True)
    scene.frame_set(1214); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    b2p, cam_p = built["bullets_vfx"]["bullet2_root"].matrix_world.translation.copy(), cam.matrix_world.translation.copy()
    dv = b2p - cam_p
    hit, _hl, _hn, _hi, hobj, _hm = scene.ray_cast(dg, cam_p, dv.normalized(), distance=dv.length + 0.03)
    hnm = hobj.name if (hit and hobj is not None) else "NONE"
    b2_clear = hnm in ("Hero_50AE_JHP_L2", "Hero_CelluloseBrakePlug_L2")
    r16 = bpy.data.objects["Cutaway_L2_R16"].data.shape_keys.key_blocks
    cl, cr = float(r16["BoreCarve_L"].value), float(r16["BoreCarve_R"].value)
    p16_vis = [o.matrix_world.translation.copy() for o in l2_sn[56:] if not o.hide_render]
    cx_sn = sum(p.x for p in p16_vis) / max(1, len(p16_vis))
    max_z, min_z = max(p.z for p in p16_vis), min(p.z for p in p16_vis)
    sky_out = sum(1 for p in p16_vis if p.x < 1.80 or p.x > 2.04 or p.z > 0.075)
    p3d = pndc = 0; cam1214 = C.camera_pose_at(1214.0)
    for fc in (1213, 1214, 1215):
        scene.frame_set(fc); bpy.context.view_layer.update()
        for o in l2_sn[56:]:
            if o.hide_render: continue
            p = o.matrix_world.translation
            if 1.62 <= p.x <= 1.88 and -0.15 <= p.y <= 0.42 and 0.055 <= p.z <= 0.215: p3d += 1
            nx, ny, dp = QA.project_world_to_ndc((p.x, p.y, p.z), cam1214["loc"], cam1214["tgt"], cam1214["lens"], cam1214["roll_deg"])
            if dp > 0.05 and (-0.79 <= nx <= 0.05) and (0.15 <= ny <= 0.57): pndc += 1
    wk = built["bullets_vfx"]["cyan_wake"]
    wk_ok = (not wk.visible_diffuse) and (not wk.visible_shadow)
    if not (1.825 <= b2p.x <= 1.845 and b2_clear and cl >= 0.85 and cr >= 0.85 and 1.84 <= cx_sn <= 1.96 and max_z <= 0.075 and sky_out == 0 and p3d == 0 and pndc == 0 and wk_ok):
        errs.append(f"v6_f1214:x={b2p.x:.3f},hit={hnm},carve=({cl:.2f},{cr:.2f}),cx={cx_sn:.3f},maxZ={max_z:.4f},sky={sky_out},p3d={p3d},pndc={pndc},wk={wk_ok}")
    print(f"  [V6 f=1214] Bullet2 nose_x={b2p.x:.3f}m | ray_hit={hnm} (unoccluded={b2_clear}) | L2_R16 carve=({cl:.2f},{cr:.2f}) | p16_snow n={len(p16_vis)} cx={cx_sn:.3f}m Z=[{min_z:+.4f},{max_z:+.4f}]<=0.075m sky={sky_out} plaque3D={p3d} plaqueNDC={pndc} | wake_nodiff={wk_ok}", flush=True)
    return errs


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    n_mesh, n_polys = sum(1 for o in bpy.data.objects if o.type == "MESH"), sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats | transparent_bounces={scene.cycles.transparent_max_bounces} ===", flush=True)
    b1_r, b2_r = built["bullets_vfx"]["bullet1_root"], built["bullets_vfx"]["bullet2_root"]
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        st = C.bullet1_state_at(float(f)) if f < C.EV["shot2_fire"] else C.bullet2_state_at(float(f))
        bp, cp = (b1_r if f < C.EV["shot2_fire"] else b2_r).matrix_world.translation, cam.matrix_world.translation
        print(f"  [f={f:4d}] L{st['lane']} bul=({bp.x:+.3f},{bp.y:+.3f}) roll={st['roll_count']:4.1f} mush={st['mushroom']:.2f} cam=({cp.x:+.2f},{cp.y:+.2f},{cp.z:+.2f}) {cam.data.lens:4.1f}mm f/{cam.data.dof.aperture_fstop:.1f}", flush=True)
    errs, ray_occlusions = _audit_scene_invariants(built)
    errs.extend(_audit_v5_tickets(built))
    print(f"=== DRY-RUN QA GATE: invariant_errs={len(errs)} {errs} | ray_occlusions={ray_occlusions} ===", flush=True)
    return 0 if (not errs and ray_occlusions == 0) else 1


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        out.extend(range(int(tok.split("-", 1)[0]), int(tok.split("-", 1)[1]) + 1) if "-" in tok else (int(tok),))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default=""); ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--start", "--frame-start", dest="frame_start", type=int, default=1)
    ap.add_argument("--end", "--frame-end", dest="frame_end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", "--out-dir", "--output-dir", dest="frames_dir", default="/tmp/tp_rolls_frames")
    ap.add_argument("--use-8bit", action="store_true"); ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0); ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        return _print_dry_run_telemetry(built)
    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else (_parse_frames_csv(args.preview_frames, max_out_f) if args.preview_frames else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio); fi = int(src_f); scene.frame_set(fi, subframe=src_f - fi)
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
