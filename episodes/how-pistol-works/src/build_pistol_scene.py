"""build_pistol_scene.py — Master Blender 5.3.0 Scene Builder for `how-pistol-works` (<= 240 lines)."""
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
import hero_pistol_body  # noqa: E402
import hero_pistol_internals  # noqa: E402
import hero_pistol_vfx  # noqa: E402
import pistol_contract as C  # noqa: E402
import pistol_env  # noqa: E402
import pistol_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.02
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "chamber": _make_empty("Root_Chamber", (C.CHAMBER_X, C.BORE_Y, C.BORE_Z), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_X, C.BORE_Y, C.BORE_Z), col),
        "mag": _make_empty("Root_Mag", C.MAG_AXIS_BOT, col),
        "dummy": _make_empty("Root_Dummy", (0.0, 0.0, 0.0), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-pistol-works` Blender 5.3.0 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.28,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.04,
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
    scene.cycles.volume_bounces = 0
    if int(scale_pct) >= 200:
        studio_compositor.apply_native_4k_cycles_turbo(scene, scale_pct)
        scene.cycles.transparent_max_bounces = 24

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.25,
        glare_size=0.48,
        glare_strength=0.26,
        dispersion=0.0,
        vignette_factor=0.10,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(pistol_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(pistol_env, "build_environment", "build_environment_and_lighting")(col, mats, local_roots)
    body_info = hero_pistol_body.build_hero_pistol_body(col, mats, local_roots)
    int_info = hero_pistol_internals.build_hero_pistol_internals(col, mats, local_roots, body_info)
    vfx_info = hero_pistol_vfx.build_hero_pistol_vfx(col, mats, local_roots, dummy_info=int_info.get("dummy"))
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objs, {len(bpy.data.materials)} mats)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "body": body_info, "internals": int_info,
        "vfx": vfx_info, "camera": cam_obj,
    }


def _run_dry_run_audit(built: dict[str, Any]) -> None:
    """Fast zero-render scene & animation integrity verification across key hero frames."""
    scene = built["scene"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in meshes)
    assert len(meshes) >= 15, f"Expected >= 15 meshes, got {len(meshes)}"
    assert scene.camera is not None, "Active camera missing"
    assert scene.view_settings.view_transform == "AgX", f"Expected AgX, got {scene.view_settings.view_transform}"
    assert scene.cycles.transparent_max_bounces >= 24, "transparent_max_bounces < 24"
    assert scene.compositing_node_group is not None, "AgX compositor missing"
    for f in (1, 36, 136, 244, 336, 560, 585, 621, 760, 945, 1185, 1345, 1545, C.TOTAL_FRAMES):
        scene.frame_set(f)
        bpy.context.view_layer.update()

    # Hard raycast assertion at f=585: unobstructed line-of-sight from (0.088,-0.05,0.0) hits Ammo_HeroBullet_9mm!
    from mathutils import Vector  # type: ignore[import-not-found]
    scene.frame_set(585)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, _, _, hit_obj, _ = scene.ray_cast(deps, Vector((0.088, -0.05, 0.0)), Vector((0.0, 1.0, 0.0)))
    hit_name = hit_obj.name if hit_obj is not None else "NONE"
    assert hit and hit_name == "Ammo_HeroBullet_9mm", (
        f"[f=585 RAYCAST FAIL] Ray (0.088,-0.05,0.0)->+Y hit `{hit_name}` at {tuple(round(v,4) for v in loc)} instead of Ammo_HeroBullet_9mm!"
    )
    print(f"[RAYCAST PASS] f=585 (0.088,-0.05,0.0)->+Y cleanly hits `{hit_name}` at {tuple(round(v,4) for v in loc)}", flush=True)
    dm = built["internals"]["dummy"]
    assert dm.get("entry_hit") and dm.get("exit_hit"), f"Cap bore raycast miss: entry={dm.get('entry_hit')} exit={dm.get('exit_hit')}"
    print(f"[CAP RAYCAST PASS] entry_hit={dm['entry_hit']} {tuple(round(v,4) for v in dm['entry_pos_w'])} | exit_hit={dm['exit_hit']} {tuple(round(v,4) for v in dm['exit_pos_w'])}", flush=True)

    # V2.6 Beat-4 (f=1545) Surgical Polish Verification: True 20deg Upward Gaze, Lowered Shoulders, Cuffs, Flush Button & Ray Clearance
    scene.frame_set(1545); bpy.context.view_layer.update(); deps4 = bpy.context.evaluated_depsgraph_get()
    cam_pos = scene.camera.matrix_world.translation
    eye_objs = [bpy.data.objects.get("Dummy_Eye_L"), bpy.data.objects.get("Dummy_Eye_R")]
    assert all(o is not None for o in eye_objs), "Separate Dummy_Eye_L / Dummy_Eye_R missing!"
    eye_mat = bpy.data.materials["Mat_Pistol_Dummy_Eye"]
    gaze_v = None
    for nd in eye_mat.node_tree.nodes:
        if nd.type == "MAP_RANGE" and nd.interpolation_type == "SMOOTHSTEP":
            assert nd.inputs["To Min"].default_value <= nd.inputs["To Max"].default_value, f"Inverted SMOOTHSTEP MapRange {nd.name}!"
        if nd.type == "VECT_MATH" and nd.operation == "DOT_PRODUCT":
            gaze_v = Vector(nd.inputs[1].default_value).normalized()
    assert gaze_v is not None, "3D gaze vector missing in Mat_Pistol_Dummy_Eye!"
    gaze_pitch_deg = math.degrees(math.asin(max(-1.0, min(1.0, gaze_v.z))))
    assert 18.0 <= gaze_pitch_deg <= 22.0, f"Eye upward gaze pitch {gaze_pitch_deg:.1f}deg outside [18, 22]deg!"
    ray_occ, eye_diag = 0, []
    for eo in eye_objs:
        ev = eo.evaluated_get(deps4); me_e = ev.to_mesh()
        raw_p = [v.co for v in eo.data.vertices]
        rmin = Vector((min(p.x for p in raw_p), min(p.y for p in raw_p), min(p.z for p in raw_p)))
        rmax = Vector((max(p.x for p in raw_p), max(p.y for p in raw_p), max(p.z for p in raw_p)))
        rsize = rmax - rmin
        best_vi = max(
            range(len(raw_p)),
            key=lambda vi: Vector(((raw_p[vi].x - rmin.x) / rsize.x - 0.5, (raw_p[vi].y - rmin.y) / rsize.y - 0.5, (raw_p[vi].z - rmin.z) / rsize.z - 0.5)).normalized().dot(gaze_v),
        )
        iris_w = ev.matrix_world @ me_e.vertices[best_vi].co
        rd = (iris_w - cam_pos).normalized(); ro = cam_pos; hit_eye = False; hit_ang = 99.0
        for _ in range(4):
            ok, hloc, _, pidx, hobj, _ = scene.ray_cast(deps4, ro, rd)
            if not ok: break
            if "glasses" in hobj.name.lower() or "lash" in hobj.name.lower(): ro = hloc + rd * 0.001; continue
            if hobj.name == eo.name:
                poly = eo.data.polygons[pidx]
                rc = sum((eo.data.vertices[vi].co for vi in poly.vertices), Vector()) / len(poly.vertices)
                gn = Vector(((rc.x - rmin.x) / rsize.x - 0.5, (rc.y - rmin.y) / rsize.y - 0.5, (rc.z - rmin.z) / rsize.z - 0.5)).normalized()
                hit_ang = math.degrees(math.acos(max(-1.0, min(1.0, gn.dot(gaze_v)))))
                hit_eye = hit_ang < 14.0
            break
        ev.to_mesh_clear()
        if not hit_eye: ray_occ += 1
        assert hit_eye, f"[{eo.name}] Upward-gazing iris/pupil obstructed or misaligned: hit={hit_eye} ang={hit_ang:.1f}deg"
        eye_diag.append(f"{eo.name}(pitch={gaze_pitch_deg:.1f}d,err={hit_ang:.1f}d)")
    teeth_o = bpy.data.objects.get("Dummy_Teeth")
    teeth_mat = teeth_o.data.materials[0].name if (teeth_o and teeth_o.data.materials) else "NONE"
    assert teeth_mat == "Mat_Pistol_Dummy_Teeth", f"Teeth mat mismatch: {teeth_mat}"
    rod_shreds = [m.name for m in bpy.data.meshes if "thread" in m.name.lower() or ("cap" in m.name.lower() and ("shred" in m.name.lower() or "rod" in m.name.lower()))]
    flecks = built["vfx"]["cap_shreds"]
    assert len(rod_shreds) == 0 and 10 <= len(flecks) <= 12, f"Shred check fail: rods={rod_shreds} flecks={len(flecks)}"
    h_in, h_out = dm["cap_holes"]
    en_petals = sum(1 for p in h_in.data.polygons if p.material_index == 1)
    ex_flap_polys = sum(1 for p in h_out.data.polygons if p.material_index == 1)
    assert en_petals == 0 and ex_flap_polys == 18 and all(p.use_smooth for p in h_out.data.polygons), f"Cap holes fail: en_petals={en_petals} ex_flap_polys={ex_flap_polys}"
    assert len(dm["decals"]) == 0 and bpy.data.objects.get("RangeDummy_Decal_Chest") is None, "Overlapping chest decal mesh must be removed!"
    sh_mat = bpy.data.materials["Mat_Pistol_Dummy_Shirt"]
    tc_dec = sh_mat.node_tree.nodes.get("ChestDecalCoord")
    assert tc_dec is not None and tc_dec.object is dm.get("chest_ref"), "ChestDecalCoord missing or unbound in Mat_Pistol_Dummy_Shirt!"
    for req_nm in ("Dummy_Shirt_Collar", "Dummy_Shirt_Cuff_L", "Dummy_Shirt_Cuff_R", "Dummy_Shirt_Seams", "Dummy_TearMeniscus", "Dummy_MouthInterior", "VFX_Cap_RimFray_In", "VFX_Cap_RimFray_Out"):
        assert bpy.data.objects.get(req_nm) is not None, f"Missing V2.6 detail mesh: {req_nm}!"
    for ln in ("Light_Dummy_SunFill", "Light_Dummy_EyeCatch", "Light_Beat4_SunRim"):
        lo = bpy.data.objects[ln]
        assert not lo.visible_glossy and not lo.visible_transmission, f"[{ln}] Must disable visible_glossy & visible_transmission for glasses!"
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    hole_dots = {}
    for ho in (h_in, h_out):
        ev_h = ho.evaluated_get(deps4); me_h = ev_h.to_mesh()
        ct_w = sum((ev_h.matrix_world @ v.co for v in me_h.vertices), Vector()) / len(me_h.vertices)
        nm_w = sum((ev_h.matrix_world.to_3x3() @ p.normal for p in me_h.polygons if p.material_index == 0), Vector()).normalized()
        dot_c = nm_w.dot((cam_pos - ct_w).normalized())
        ok_h, _, _, _, hobj_h, _ = scene.ray_cast(deps4, cam_pos, (ct_w - cam_pos).normalized())
        ev_h.to_mesh_clear()
        hole_dots[ho.name] = (dot_c, hobj_h.name if ok_h else "NONE")
        assert dot_c >= 0.22 and ok_h and hobj_h.name == ho.name, f"[{ho.name}] Not facing camera cleanly: dot={dot_c:.3f} hit={hobj_h.name if ok_h else 'NONE'}"
    body_o, shirt_o = bpy.data.objects["Dummy_Body"], next(o for o in dm["parts"] if "shirt" in o.name.lower() and all(k not in o.name.lower() for k in ("collar", "cuff", "seam")))
    ev_b, ev_s = body_o.evaluated_get(deps4), shirt_o.evaluated_get(deps4)
    me_b, me_s = ev_b.to_mesh(), ev_s.to_mesh()
    mbi = bpy.data.objects["RangeDummy_BustRig"].matrix_world.inverted()
    s_loc = [mbi @ (ev_s.matrix_world @ v.co) for v in me_s.vertices]
    z_neck = max(p.z for p in s_loc if 0.05 <= abs(p.x) <= 0.10 and p.z > 0.35)
    z_out_l = max(p.z for p in s_loc if 0.15 <= p.x <= 0.22 and p.z > 0.35)
    z_out_r = max(p.z for p in s_loc if -0.22 <= p.x <= -0.15 and p.z > 0.35)
    assert z_out_l < z_neck - 0.015 and z_out_r < z_neck - 0.015, f"Shoulders still hunched! neck={z_neck:.4f} outL={z_out_l:.4f} outR={z_out_r:.4f}"
    s_bvh = BVHTree.FromPolygons([ev_s.matrix_world @ v.co for v in me_s.vertices], [list(p.vertices) for p in me_s.polygons])
    sleeve_protrusions = 0
    for v in me_b.vertices:
        pr = body_o.data.vertices[v.index].co
        if not ((pr.x > 0.20 and pr.y > -0.202 and 0.04 <= pr.z <= 0.16) or (pr.x < -0.20 and pr.y > -0.264 and 0.10 <= pr.z <= 0.22)):
            continue
        pw = ev_b.matrix_world @ v.co
        sloc, snrm, _, _ = s_bvh.find_nearest(pw, 0.03)
        if sloc is not None and (pw - sloc).dot(snrm) > 0.0005:
            sleeve_protrusions += 1
    ev_b.to_mesh_clear(); ev_s.to_mesh_clear()
    assert sleeve_protrusions == 0, f"[V2.6 SLEEVE FAIL] {sleeve_protrusions} forearm body verts protrude outside shirt sleeves!"
    assert bpy.data.objects.get("Cap_PanelSeams") is not None, "Cap_PanelSeams missing!"
    assert "LipMask" in body_o.data.attributes and "TZoneMask" in body_o.data.attributes, "Skin masks missing on Dummy_Body!"
    assert body_o.data.shape_keys and body_o.data.shape_keys.key_blocks["StartledWideEyes"].value >= 0.90
    assert 3.8 <= bpy.data.objects["Light_Beat4_SunKey"].data.energy <= 5.0, "Beat-4 sun key out of V2.7 range at f=1545!"
    assert 75.0 <= bpy.data.objects["Light_Beat4_SunRim"].data.energy <= 105.0, "Beat-4 sun rim out of V2.7 range at f=1545!"
    crown_o = bpy.data.objects["Cap_Crown"]
    assert not crown_o.data.has_custom_normals and "custom_normal" not in crown_o.data.attributes, "Cap_Crown custom split normals not cleared!"
    ok_l, _, nl, _ = crown_o.ray_cast(Vector((-0.004, -0.20, 0.075)), Vector((0.0, 1.0, 0.0)))
    ok_r, _, nr, _ = crown_o.ray_cast(Vector((0.004, -0.20, 0.075)), Vector((0.0, 1.0, 0.0)))
    assert ok_l and ok_r and abs(nl.x - nr.x) < 0.30, f"Cap_Crown centerline crease still sharp: nl={nl.x:+.3f} nr={nr.x:+.3f}"
    scene.frame_set(585); bpy.context.view_layer.update()
    assert bpy.data.objects["Light_Beat4_SunKey"].data.energy == 0.0 and bpy.data.objects["Light_Beat4_SunRim"].data.energy == 0.0 and abs(bpy.data.objects["Light_Range_Sun"].data.energy - 4.6) < 1e-4, "Beats 1-3 lighting altered!"
    print(f"[V2.7 BEAT-4 PASS] cap_x0_dnx={abs(nl.x-nr.x):.3f} | shoulders neck={z_neck:.3f}->L={z_out_l:.3f}/R={z_out_r:.3f} | entry={hole_dots['VFX_Cap_EntryHole'][0]:+.3f} exit={hole_dots['VFX_Cap_ExitHole'][0]:+.3f} | eyes={', '.join(eye_diag)} | protrusions={sleeve_protrusions}", flush=True)
    print(f"[DRY-RUN PASS] {len(meshes)} meshes, {total_polys:,} polys, 14 timeline frames verified cleanly (0 CPU renders).", flush=True)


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
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/pistol_frames")
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=(not args.use_16bit))
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        _run_dry_run_audit(built)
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
