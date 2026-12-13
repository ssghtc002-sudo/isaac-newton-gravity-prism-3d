"""build_revolver_scene.py — Blender 5.3.0 Master Scene Assembler for `revolver-cylinder-timing` (<= 220 lines)."""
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
import hero_revolver  # noqa: E402
import hero_revolver_target  # noqa: E402
import hero_revolver_vfx  # noqa: E402
import revolver_contract as C  # noqa: E402
import revolver_env  # noqa: E402
import revolver_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "cylinder": _make_empty("Root_Cylinder", (C.CYL_CENTER_X, C.BORE_Y, C.CYL_AXIS_Z), col),
        "gap": _make_empty("Root_Gap", (C.CYL_GAP_X, C.BORE_Y, C.BORE_Z), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_X, C.BORE_Y, C.BORE_Z), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.40,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.05,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.15
    scene.cycles.volume_max_steps = 64

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.30,
        glare_size=0.48,
        glare_strength=0.26,
        dispersion=0.0,
        vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(revolver_materials, "build_all_materials", "build_revolver_materials", "build_materials")(
        local_roots,
    )
    env_info = _resolve(revolver_env, "build_environment_and_lighting", "build_revolver_environment", "build_env")(
        col, mats, local_roots,
    )
    revolver_info = _resolve(hero_revolver, "build_hero_revolver", "build_revolver")(col, mats, local_roots)
    vfx_info = _resolve(
        hero_revolver_vfx, "build_hero_revolver_vfx", "build_hero_vfx", "build_revolver_vfx", "build_vfx",
    )(col, mats, local_roots)
    target_info = hero_revolver_target.build_hero_revolver_target(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col, face_track=target_info.get("face_track"))
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "revolver": revolver_info,
        "vfx": vfx_info,
        "target": target_info,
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
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    import studio_animation as SA
    import studio_framing_qa as QA

    scene, rev, tgt, env, cam = built["scene"], built["revolver"], built["target"], built["env"], built["camera"]
    arm, body, bul, cyl, eng = tgt["armature"], tgt["body"], rev["active_bullet"], rev["cylinder"], rev["engraving"]
    eye_objs = [o for o in tgt["meshes"] if "default simple" in o.name.lower()]
    face_track, fh_track = tgt.get("face_track", {}), tgt.get("forehead_track", {})

    # 1. Verify BOTH eyeballs front-pole iris/pupil material eval (0 white cornea blocking, Rough=0.02, pupil Em=0)
    eye_reports: list[str] = []
    for tag, eo_i in zip(("L", "R"), eye_objs):
        info = tgt.get("eye_info", {}).get(tag, {})
        ctr_s, gaze = Vector(info.get("center", (0, 0, 0))), Vector(info.get("gaze_local", (0, -1, 0)))
        mat0, mat1 = eo_i.material_slots[0].material, eo_i.material_slots[1].material
        same_unified = (mat0 is mat1 and mat0 is not None)
        ramps = [n for n in mat0.node_tree.nodes if n.type == "VALTORGB"] if mat0 else []
        s1_vs = [eo_i.data.vertices[vi].co for p in eo_i.data.polygons if p.material_index == 1 for vi in p.vertices]
        front_v = max(s1_vs, key=lambda v: (v - ctr_s).normalized().dot(gaze))
        cos_pole = (front_v - ctr_s).normalized().dot(gaze)
        col_pole = tuple(round(c, 4) for c in ramps[0].color_ramp.evaluate(cos_pole)[:3]) if len(ramps) >= 3 else ()
        col_iris = tuple(round(c, 4) for c in ramps[0].color_ramp.evaluate(0.88)[:3]) if len(ramps) >= 3 else ()
        rgh_pole = round(ramps[1].color_ramp.evaluate(cos_pole)[0], 3) if len(ramps) >= 3 else -1.0
        em_pole = round(ramps[2].color_ramp.evaluate(cos_pole)[0], 4) if len(ramps) >= 3 else -1.0
        assert same_unified and not eo_i.visible_shadow and cos_pole > 0.99 and max(col_pole) <= 0.006 and em_pole == 0.0 and rgh_pole <= 0.025, f"Eye {tag} check failed!"
        eye_reports.append(f"{tag}(cos={cos_pole:.4f},pupil={col_pole},iris={col_iris},R={rgh_pole},Em={em_pole},shad={eo_i.visible_shadow},cornea_block=0)")
    print(f"=== EYE FRONT-POLE VERIFIED: {' | '.join(eye_reports)} ===", flush=True)

    # 2. Verify Beats 1-4 (f<=870) strict preservation
    for f in (24, 390, 558, 856):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        vis_t = sum(1 for o in tgt["meshes"] if not o.hide_render)
        print(f"  [B1-4 f={f:3d}] target_vis={vis_t} (0) | bx={bul.location.x:+.4f} | brand_Z={eng.location.z:+.4f}", flush=True)

    # 3. Verify Beat-5 DoF lock (f=875..960), cap/hair clearances, f=902 iris gaze, midline bonk VFX & f=928/952 boots NDC
    s_w, s_h = 36.0 * (C.RES_X / float(C.RES_Y)), 36.0
    for f in (875, 885, 892, 896, 902, 915, 928, 952):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        face_w = Vector(face_track[f])
        d_face = (cam.matrix_world.translation - face_w).length
        dof_d, fstop = cam.data.dof.focus_distance, cam.data.dof.aperture_fstop
        delta_m = dof_d - d_face
        assert abs(delta_m) < 0.02, f"DoF delta {delta_m:.4f}m >= 0.02m at f={f}!"
        extra = ""
        if f == 892:
            eo_b = body.evaluated_get(deps)
            me_b, mw_b = eo_b.to_mesh(), eo_b.matrix_world
            pb_h = arm.pose.bones.get("DEF-spine.006")
            hmw = arm.matrix_world @ pb_h.matrix
            h_up, h_fwd = (hmw.to_3x3() @ Vector((0, 1, 0))).normalized(), (hmw.to_3x3() @ Vector((0, 0, 1))).normalized()
            head_ctr = face_w - h_fwd * 0.075 + h_up * 0.025
            cap_bvh, cap_inv = BVHTree.FromObject(tgt["cap"], deps), tgt["cap"].matrix_world.inverted()
            cap_clrs = []
            for v in me_b.vertices:
                pw = mw_b @ v.co
                if (pw - face_w).dot(h_up) < 0.032:
                    continue
                d_out = (pw - head_ctr).normalized()
                hc, _, _, _ = cap_bvh.ray_cast(cap_inv @ head_ctr, (cap_inv.to_3x3() @ d_out).normalized())
                if hc is not None:
                    cap_clrs.append(((tgt["cap"].matrix_world @ hc) - head_ctr).length - (pw - head_ctr).length)
            eo_b.to_mesh_clear()
            cap_min_clr = min(cap_clrs) if cap_clrs else 0.0
            assert cap_min_clr > 0.008, f"cap_forehead_min_clr={cap_min_clr:.4f}m <= 0.008m!"
            extra += f" | cap_forehead_min_clr={cap_min_clr:+.4f}m"
        if f in (896, 902):
            spk = tgt["sparks"]
            bonk_err = (spk.matrix_world.translation - fh_track[896]).length
            assert bonk_err < 0.015 and bpy.data.objects.get("VFX_Bonk_ShockRing") is None, f"Sparks/ShockRing fail f={f}!"
            ad_sp = getattr(spk, "animation_data", None)
            rot_fcs = [fc for fc in (SA.iter_action_fcurves(ad_sp.action, getattr(ad_sp, "action_slot", None)) if (ad_sp and ad_sp.action) else ()) if "rotation" in fc.data_path]
            assert not rot_fcs, f"VFX_Bonk_Sparks has rotation keyframes: {len(rot_fcs)}!"
            if f == 902:
                assert tgt["core_flash"].hide_render, "VFX_Bonk_CoreFlash must be hidden at f=902!"
            extra += f" | spk_w_err={bonk_err*1000:.1f}mm(rotK=0,ring=0)"
        if f == 902:
            pb_h = arm.pose.bones.get("DEF-spine.006")
            h_up = ((arm.matrix_world @ pb_h.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
            g_tags = []
            for tag, eo_i in zip(("L", "R"), eye_objs):
                info = tgt.get("eye_info", {}).get(tag, {})
                ctr_s, gaze_l = Vector(info.get("center", (0, 0, 0))), Vector(info.get("gaze_local", (0, -1, 0)))
                front_vi = max(range(len(eo_i.data.vertices)), key=lambda vi: (eo_i.data.vertices[vi].co - ctr_s).normalized().dot(gaze_l))
                ev = eo_i.evaluated_get(deps)
                em, emw = ev.to_mesh(), ev.matrix_world
                ec_w = sum((emw @ v.co for v in em.vertices), Vector()) / float(len(em.vertices))
                ip_w = emw @ em.vertices[front_vi].co
                ev.to_mesh_clear()
                gw = (ip_w - ec_w).normalized()
                dc, pitch_d = gw.dot((cam.matrix_world.translation - ec_w).normalized()), math.degrees(math.asin(C.clamp(gw.dot(h_up), -1.0, 1.0)))
                assert dc >= 0.72 and 10.0 <= pitch_d <= 14.0, f"Eye {tag} f=902 gaze off-aperture (dot_cam={dc:.3f}, pitch={pitch_d:+.1f}deg)!"
                g_tags.append(f"{tag}(cam={dc:.3f},pitch={pitch_d:+.1f}d)")
            pose902 = C.camera_pose_at(902.0)
            rh_w, lh_w = arm.matrix_world @ arm.pose.bones["hand_fk.R"].head, arm.matrix_world @ arm.pose.bones["hand_fk.L"].head
            rh_n = QA.project_world_to_ndc(tuple(rh_w), pose902["loc"], pose902["tgt"], pose902["lens"], pose902["roll_deg"], sensor_h_mm=s_h, sensor_w_mm=s_w)
            lh_n = QA.project_world_to_ndc(tuple(lh_w), pose902["loc"], pose902["tgt"], pose902["lens"], pose902["roll_deg"], sensor_h_mm=s_h, sensor_w_mm=s_w)
            extra += f" | iris={','.join(g_tags)} | hands902_X=(L:{lh_n[0]:+.2f},R:{rh_n[0]:+.2f})"
        if f in (902, 952):
            hair = bpy.data.objects.get("Target_MHCLO_Hair")
            if hair is not None:
                eh = hair.evaluated_get(deps)
                hm, hmw_h = eh.to_mesh(), eh.matrix_world
                b_bvh, b_inv = BVHTree.FromObject(body, deps), body.matrix_world.inverted()
                hclrs, crown_clrs = [], []
                for hi, hv in enumerate(hm.vertices):
                    pw = hmw_h @ hv.co
                    loc_n, nrm_n, _, _ = b_bvh.find_nearest(b_inv @ pw)
                    if loc_n is not None:
                        sd = (pw - (body.matrix_world @ loc_n)).dot((body.matrix_world.to_3x3() @ nrm_n).normalized())
                        hclrs.append(sd)
                        if hi < len(hair.data.vertices) and hair.data.vertices[hi].co.z >= 1.68:
                            crown_clrs.append(sd)
                eh.to_mesh_clear()
                h_min = min(crown_clrs) if crown_clrs else (min(hclrs) if hclrs else 0.0)
                assert h_min > 0.004, f"hair_scalp_min_clr={h_min:.4f}m <= 0.004m at f={f}!"
                extra += f" | hair_clr={h_min:+.4f}m"
        if f == 928:
            cap_mw = tgt["cap"].matrix_world
            to_cam_c = (cam.matrix_world.translation - cap_mw.translation).normalized()
            c_up = (cap_mw.to_3x3() @ Vector((0, 0, 1))).normalized()
            c_vis = (cap_mw.to_3x3() @ Vector((0, -1, 0))).normalized()
            assert c_up.dot(to_cam_c) > 0.15 and abs(c_vis.x) > 0.75, f"Cap f=928 not 3/4 profile! up.cam={c_up.dot(to_cam_c):.2f} vis.x={c_vis.x:.2f}"
            extra += f" | cap928(up.cam={c_up.dot(to_cam_c):+.2f},up.z={c_up.z:+.2f},vis.x={c_vis.x:+.2f})"
        if f == 952:
            eb_h = body.evaluated_get(deps)
            bm_h, bmw_h = eb_h.to_mesh(), eb_h.matrix_world
            f_vgs = {g.index for g in body.vertex_groups if any(k in g.name.lower() for k in ("f_index", "f_middle", "f_ring", "f_pinky", "thumb", "palm", "hand"))}
            f_zs = [(bmw_h @ v.co).z for v in bm_h.vertices if any(ge.group in f_vgs and ge.weight > 0.25 for ge in v.groups)]
            eb_h.to_mesh_clear()
            f_min_z = min(f_zs) if f_zs else 0.0
            pel_z = (arm.matrix_world @ arm.pose.bones["DEF-spine"].head).z
            ch_z = (arm.matrix_world @ arm.pose.bones["DEF-spine.003"].head).z
            hd_z = (arm.matrix_world @ arm.pose.bones["DEF-spine.006"].head).z
            hl_z = (arm.matrix_world @ arm.pose.bones["DEF-foot.L"].head).z
            hr_z = (arm.matrix_world @ arm.pose.bones["DEF-foot.R"].head).z
            extra += f" | fingZ={f_min_z:+.3f}(pel={pel_z:+.3f},ch={ch_z:+.3f},hd={hd_z:+.3f},hl={hl_z:+.3f},hr={hr_z:+.3f})"
        if f in (928, 952):
            pose = C.camera_pose_at(float(f))
            boots = bpy.data.objects.get("Target_MHCLO_Boots")
            eb = boots.evaluated_get(deps)
            bm_m, bmw = eb.to_mesh(), eb.matrix_world
            b_checks = []
            for bt, pts in (("L_boot", [bmw @ v.co for v in bm_m.vertices if v.co.x >= 0.0]), ("R_boot", [bmw @ v.co for v in bm_m.vertices if v.co.x < 0.0])):
                ndcs = [QA.project_world_to_ndc(tuple(p), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], sensor_h_mm=s_h, sensor_w_mm=s_w) for p in pts]
                bx0, bx1, by0, by1 = min(q[0] for q in ndcs), max(q[0] for q in ndcs), min(q[1] for q in ndcs), max(q[1] for q in ndcs)
                bz_min = min(p.z for p in pts)
                b_checks.append((bt, bx0, bx1, by0, by1))
                extra += f" | {bt}_X=[{bx0:+.2f},{bx1:+.2f}]_Z={bz_min:+.3f}"
            eb.to_mesh_clear()
        print(f"  [B5 f={f:3d}] cam2face={d_face:.4f}m dof={dof_d:.4f}m delta={delta_m*1000:+.1f}mm f/{fstop:.2f}{extra}", flush=True)
        if f == 952:
            assert f_min_z >= -1.715, f"f=952 fingers clip sand! minZ={f_min_z:.4f} < -1.715"
        if f in (928, 952):
            for bt, bx0, bx1, by0, by1 in b_checks:
                assert max(abs(bx0), abs(bx1)) <= 0.82 and -0.48 <= by0 and by1 <= 0.72, f"{bt} f={f} NDC out of bounds X=[{bx0:.2f},{bx1:.2f}] Y=[{by0:.2f},{by1:.2f}]!"


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/revolver_frames")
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
    flist = _parse_frames_csv(args.preview_frames, max_out_f) if args.preview_frames else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
            scene.frame_set(int(src_f), subframe=src_f - int(src_f))
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
