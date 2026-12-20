"""waterjugs_qa_audit.py — V6 Blender 5.3 Dry-Run Physics, Ray-Cast, Settling, Water-Bounds & Shader QA Gate (<= 260 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import studio_framing_qa as QA
import waterjugs_contract as C


def _obj_bvh(obj: Any, depsgraph: Any) -> BVHTree | None:
    if obj is None or obj.type != "MESH" or obj.hide_render:
        return None
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    if not mesh.polygons:
        eval_obj.to_mesh_clear()
        return None
    mw = eval_obj.matrix_world
    verts, polys = [mw @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
    eval_obj.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def _eval_world_verts(obj: Any, dg: Any) -> list[Vector]:
    eo = obj.evaluated_get(dg)
    m = eo.to_mesh()
    pts = [eo.matrix_world @ v.co for v in m.vertices]
    eo.to_mesh_clear()
    return pts


def _audit_v6_materials(errs: list[str]) -> None:
    """Assert clear refractive Glass water droplets/jets (ZERO Translucent/Emission) & toned bow-ribbon emission <= 2.4."""
    for m_name in ("Mat_VFX_WaterDroplet", "Mat_VFX_WaterJet"):
        mat = bpy.data.materials.get(m_name)
        if mat is None or not mat.use_nodes:
            errs.append(f"Missing material {m_name}")
            continue
        nodes = mat.node_tree.nodes
        has_glass = any(n.type == "BSDF_GLASS" for n in nodes)
        has_trans_bsdf = any(n.type == "BSDF_TRANSLUCENT" for n in nodes)
        has_em = any(n.type == "EMISSION" for n in nodes)
        princ_em = [n.inputs["Emission Strength"].default_value for n in nodes if n.type == "BSDF_PRINCIPLED"]
        if not has_glass:
            errs.append(f"{m_name}: missing BSDF_GLASS clear refractive shader")
        if has_trans_bsdf:
            errs.append(f"{m_name}: contains opaque-white BSDF_TRANSLUCENT node")
        if has_em or any(e > 0.0 for e in princ_em):
            errs.append(f"{m_name}: non-zero Emission found")

    sp_mat = bpy.data.materials.get("Mat_VFX_AeratedWaterSplash")
    if sp_mat is None or not any(n.type == "BSDF_GLASS" for n in sp_mat.node_tree.nodes):
        errs.append("Mat_VFX_AeratedWaterSplash: missing BSDF_GLASS base water shader")
    else:
        for n in sp_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Strength"].default_value > 0.0:
                errs.append("Mat_VFX_AeratedWaterSplash: non-zero Principled Emission")

    dr_mat = bpy.data.materials.get("Mat_VFX_HydroDragRibbons")
    if dr_mat is not None:
        ems = [n.inputs["Strength"].default_value for n in dr_mat.node_tree.nodes if n.type == "EMISSION"]
        if not ems or max(ems) > 2.4:
            errs.append(f"Mat_VFX_HydroDragRibbons: emission {ems} > 2.4")


def _audit_v6_gates(built: dict[str, Any], errs: list[str]) -> None:
    """Explicit V6 checks: f<=350 lock, f=1410 9mm floor settle + shard settle, f=910 ribbons, f=1245/1410 0 sand beads, f=586 petals."""
    scene = built["scene"]
    _audit_v6_materials(errs)

    # Gate A: f <= 350 untouched lock
    for f_lk in (36, 118, 220, 320):
        scene.frame_set(f_lk); bpy.context.view_layer.update()
        z9 = built["local_roots"]["bullet_9mm"].matrix_world.translation.z
        if abs(z9 - C.Z_BOT_LINE) > 1e-5:
            errs.append(f"f={f_lk} locked 9mm Z drifted: {z9:+.5f} != {C.Z_BOT_LINE:+.5f}")
        vis_vfx = [o.name for o in bpy.data.objects if o.name.startswith(("Hero_VFX_SplashSheet_", "Hero_VFX_SplashDrop_", "Hero_VFX_SweptBowRibbon_", "Hero_VFX_SunlitWaterJet_", "Env_Wet")) and not o.hide_render]
        if vis_vfx:
            errs.append(f"f={f_lk} locked frame has late VFX visible: {vis_vfx[:3]}")

    # Gate B: f=586 Top Jug #1 jagged PET petals visible & rising well above remaining pooled water!
    scene.frame_set(586); bpy.context.view_layer.update()
    dg586 = bpy.context.evaluated_depsgraph_get()
    w1_586 = bpy.data.objects.get("Hero_JugWater_Top_1")
    w1_max_z = max(p.z for p in _eval_world_verts(w1_586, dg586)) if w1_586 else 0.0
    pet_vis, pet_max_z = 0, -99.0
    for k in range(10):
        po = bpy.data.objects.get(f"Hero_TopJug1_Petal{k}")
        if po is not None and not po.hide_render:
            pet_vis += 1
            pet_max_z = max(pet_max_z, max(p.z for p in _eval_world_verts(po, dg586)))
    if pet_vis != 10:
        errs.append(f"f=586 Top Jug #1 visible PET petals={pet_vis} != 10")
    if pet_max_z < w1_max_z + 0.032:
        errs.append(f"f=586 Top Jug #1 petals ({pet_max_z:+.4f}) do not clear water top ({w1_max_z:+.4f}) by >=32mm")

    # Gate C: f=760 & f=910 bow-pressure ribbons strictly inside Top Jug #3 water bounds
    j3_in_x = C.JUG_XS[2] - 0.5 * C.JUG_W
    j3_sh_z = C.Z_TOP_SHELF + 0.198
    for f_rb in (760, 910):
        scene.frame_set(f_rb); bpy.context.view_layer.update()
        dg_rb = bpy.context.evaluated_depsgraph_get()
        ribs = [o for o in bpy.data.objects if o.name.startswith("Hero_VFX_SweptBowRibbon_") and not o.hide_render]
        if not ribs:
            errs.append(f"f={f_rb}: no visible bow-pressure ribbons")
            continue
        all_pts = [p for r in ribs for p in _eval_world_verts(r, dg_rb)]
        rx_min, rz_max, ry_abs = min(p.x for p in all_pts), max(p.z for p in all_pts), max(abs(p.y) for p in all_pts)
        print(f"  [V6 BowRibbons f={f_rb}] min_x={rx_min:+.4f} (>={j3_in_x:+.4f}) | max_z={rz_max:+.4f} (<={j3_sh_z:+.4f}) | max|y|={ry_abs:.4f}", flush=True)
        if rx_min < j3_in_x or rz_max > j3_sh_z or ry_abs > 0.068:
            errs.append(f"f={f_rb} bow ribbons outside Jug #3 water: min_x={rx_min:+.4f}, max_z={rz_max:+.4f}, max|y|={ry_abs:.4f}")

    # Gate D: 0 sand-puddle droplet spheres at f=1245 & f=1410
    for f_sd in (1245, 1410):
        scene.frame_set(f_sd); bpy.context.view_layer.update()
        sand_dots = [
            o.name for o in bpy.data.objects
            if ("Drop" in o.name or "Glint" in o.name) and not o.hide_render and o.matrix_world.translation.z < C.Z_GROUND + 0.12
        ]
        if sand_dots:
            errs.append(f"f={f_sd}: {len(sand_dots)} droplet spheres sitting near desert sand ({sand_dots[:3]})")

    # Gate E: f=1245 lock + f=1410 9mm flush floor settle + Light Linking + Jug #3 shards settled downward
    scene.frame_set(1245); bpy.context.view_layer.update()
    r9 = built["local_roots"]["bullet_9mm"]
    p1245 = r9.matrix_world.translation
    if abs(p1245.y) > 1e-6 or abs(p1245.z - C.Z_BOT_LINE) > 1e-5:
        errs.append(f"f=1245 locked 9mm pose drifted: ({p1245.x:+.4f},{p1245.y:+.4f},{p1245.z:+.4f})")
    f1245_z = sum(o.matrix_world.translation.z for o in built["bullets"]["fragments"]) / max(1, len(built["bullets"]["fragments"]))

    scene.frame_set(1410); bpy.context.view_layer.update()
    dg14 = bpy.context.evaluated_depsgraph_get()
    bench, j6, w6 = bpy.data.objects["Hero_DualTier_RangeBench"], bpy.data.objects["Hero_JugShell_Bot_6"], bpy.data.objects["Hero_JugWater_Bot_6"]
    _, l_sh, _, _ = bench.ray_cast(bench.matrix_world.inverted() @ Vector((C.JUG_XS[5], 0.0, -0.30)), Vector((0.0, 0.0, -1.0)))
    _, l_j6, _, _ = j6.ray_cast(j6.matrix_world.inverted() @ Vector((C.JUG_XS[5], 0.0, -0.30)), Vector((0.0, 0.0, -1.0)))
    _, l_w6, _, _ = w6.ray_cast(w6.matrix_world.inverted() @ Vector((C.JUG_XS[5], 0.0, -0.30)), Vector((0.0, 0.0, -1.0)))
    shelf_top_z = (bench.matrix_world @ l_sh).z
    jug6_inner_floor_z = (j6.matrix_world @ l_j6).z
    water6_min_z = (w6.matrix_world @ l_w6).z
    b9_objs = (built["bullets"]["bullet_9mm"]["obj"], built["bullets"]["bullet_9mm"]["petals"], built["bullets"]["bullet_9mm"]["lead_face"])
    b9_pts = [p for o in b9_objs for p in _eval_world_verts(o, dg14)]
    b9_min_z, b9_max_z = min(p.z for p in b9_pts), max(p.z for p in b9_pts)
    yaw_14, pitch_14 = math.degrees(r9.rotation_euler.z), math.degrees(r9.rotation_euler.y)
    clr_mm = (b9_min_z - jug6_inner_floor_z) * 1000.0
    sh_clr_mm = (b9_min_z - shelf_top_z) * 1000.0
    print(
        f"  [V7 9mm Settle f=1410] shelf_top_z={shelf_top_z:+.5f} | jug6_inner_floor_z={jug6_inner_floor_z:+.5f} | "
        f"water6_min_z={water6_min_z:+.5f} | b9mm_min_z={b9_min_z:+.5f} (floor_clr={clr_mm:+.2f}mm, shelf_clr={sh_clr_mm:+.2f}mm) | "
        f"center=({r9.matrix_world.translation.x:+.4f},{r9.matrix_world.translation.y:+.4f},{r9.matrix_world.translation.z:+.4f}) | yaw={yaw_14:+.1f}deg pitch={pitch_14:+.1f}deg",
        flush=True,
    )
    if not (jug6_inner_floor_z + 0.0005 <= b9_min_z <= jug6_inner_floor_z + 0.0015):
        errs.append(f"f=1410 9mm floor clearance out of [0.5,1.5]mm: clr={clr_mm:+.2f}mm (b9mm_min_z={b9_min_z:+.5f}, floor={jug6_inner_floor_z:+.5f})")
    if b9_min_z <= shelf_top_z + 0.0020:
        errs.append(f"f=1410 9mm too close to wooden shelf: shelf_clr={sh_clr_mm:+.2f}mm <= 2.0mm")
    if not (-38.5 <= yaw_14 <= -37.5) or not (-21.5 <= pitch_14 <= -20.5):
        errs.append(f"f=1410 9mm hero 3/4 orientation out of range: yaw={yaw_14:+.1f}deg, pitch={pitch_14:+.1f}deg")

    glint_o = bpy.data.objects.get("Key_9mmMushroomGlint")
    rc = glint_o.light_linking.receiver_collection if glint_o is not None else None
    rc_names = sorted(o.name for o in rc.objects) if rc is not None else []
    exp_ll = sorted(o.name for o in b9_objs)
    rc_states = [co.light_linking.link_state for co in rc.collection_objects] if rc is not None else []
    print(f"  [V7 LightLinking] Key_9mmMushroomGlint -> {rc.name if rc else None}: {rc_names} (states={rc_states})", flush=True)
    if rc is None or rc_names != exp_ll or any(st != "INCLUDE" for st in rc_states):
        errs.append(f"Key_9mmMushroomGlint Light Linking invalid: rc={rc}, objs={rc_names}, states={rc_states}")

    fr_zs = [o.matrix_world.translation.z for o in built["bullets"]["fragments"]]
    f1410_z = sum(fr_zs) / max(1, len(fr_zs))
    fr_min_v = min(p.z for o in built["bullets"]["fragments"] for p in _eval_world_verts(o, dg14))
    print(f"  [V6 Jug3 Shards] mean_z 1245={f1245_z:+.4f} -> 1410={f1410_z:+.4f} | min_vert_z={fr_min_v:+.4f} (floor={C.TOP_JUG_INTERIOR_FLOOR_Z:+.4f})", flush=True)
    if f1410_z > f1245_z - 0.030:
        errs.append(f"f=1410 Jug #3 shards did not settle downward enough: {f1245_z:+.4f} -> {f1410_z:+.4f}")
    if fr_min_v < C.TOP_JUG_INTERIOR_FLOOR_Z + 0.0005:
        errs.append(f"f=1410 Jug #3 shards clip top floor: min_vert_z={fr_min_v:+.4f} < {C.TOP_JUG_INTERIOR_FLOOR_Z + 0.0005:+.4f}")


def audit_v6_physics_and_raycast(built: dict[str, Any]) -> tuple[int, int, int, int, list[str]]:
    """Run all V5 + V6 physics, causality, ray-cast, settling, water-bounds, and clear-shader checks."""
    scene, cam = built["scene"], built["camera"]
    scene.frame_set(1); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    collisions = 0
    for row_lbl in ("top", "bottom"):
        bvhs = [_obj_bvh(j["shell"], dg) for j in built["jugs"][row_lbl]]
        for i in range(len(bvhs) - 1):
            if bvhs[i] and bvhs[i + 1] and bvhs[i].overlap(bvhs[i + 1]):
                collisions += 1

    ray_occlusions, errs = 0, []
    playdoh_bushes = sum(1 for o in bpy.data.objects if ("scrub" in o.name.lower() or "bush" in o.name.lower()))
    if playdoh_bushes > 0: errs.append(f"Play-Doh bushes found ({playdoh_bushes})")
    for banned in ("JetShelfSplash", "JetShelfGlint", "_Shard", "Hero_VFX_HydroFlowStreamlines", "Hero_VFX_WaterCrown", "Hero_VFX_SplashTendril", "Hero_VFX_9mm_MushroomPocket"):
        if any(banned in o.name for o in bpy.data.objects):
            errs.append(f"Banned legacy object matching `{banned}` still present")
    for idx in range(5):
        sp = bpy.data.objects.get(f"Hero_VFX_WaterSplashRing_{idx + 1}")
        if sp is None or len(sp.data.polygons) < 200:
            errs.append(f"Missing or low-poly smooth WaterSplashRing_{idx + 1}")

    ground, berm = built["env"]["ground"], built["env"]["berm"]
    floating_rocks = 0
    for boulder in built["env"]["bg_props"]["boulders"]:
        mw, cx, cy = boulder.matrix_world, boulder.location.x, boulder.location.y
        min_z = min((mw @ Vector(c)).z for c in boulder.bound_box)
        zs = [C.Z_GROUND]
        for surf in (ground, berm):
            hit, loc, _nrm, _idx = surf.ray_cast(surf.matrix_world.inverted() @ Vector((cx, cy, C.Z_GROUND + 14.0)), Vector((0.0, 0.0, -1.0)))
            if hit: zs.append((surf.matrix_world @ loc).z)
        if min_z > max(zs) - 0.06:
            floating_rocks += 1
            errs.append(f"Floating rock {boulder.name}: min_z={min_z:+.3f} vs terrain_z={max(zs):+.3f}")

    scene.frame_set(118); bpy.context.view_layer.update()
    if built["local_roots"]["bullet_556"].matrix_world.translation.x <= built["local_roots"]["bullet_9mm"].matrix_world.translation.x + 0.08:
        errs.append("f=118 5.56 overtake failed")

    scene.frame_set(490); bpy.context.view_layer.update()
    cav1 = bpy.data.objects.get("Hero_VFX_Cav556_J1")
    if cav1 is not None:
        pts1 = _eval_world_verts(cav1, bpy.context.evaluated_depsgraph_get())
        if max(abs(p.x - C.JUG_XS[0]) for p in pts1) > 0.064 or max(abs(p.y) for p in pts1) > 0.064:
            errs.append("f=490 Cav556_J1 outside jug clamp > 0.064")

    for f_c3 in (760, 910):
        scene.frame_set(f_c3); bpy.context.view_layer.update()
        cav3 = bpy.data.objects.get("Hero_VFX_Cav556_J3")
        if cav3 is not None and not cav3.hide_render:
            if max(p.x for p in _eval_world_verts(cav3, bpy.context.evaluated_depsgraph_get())) > C.rifle_bullet_pose(float(f_c3))["x"] - 0.011:
                errs.append(f"f={f_c3} Cav556_J3 ahead of nose")

    scene.frame_set(910); bpy.context.view_layer.update()
    if sum(1 for o in bpy.data.objects if o.name.startswith(("Hero_VFX_SplashSheet_", "Hero_VFX_SplashArc_")) and not o.hide_render) > 0:
        errs.append("f=910 active eruption sheets/arcs != 0")

    jet_sigs = set()
    for idx in range(5):
        f_exit = C.bottom_jug_exit_frame(idx)
        jet_obj = bpy.data.objects.get(f"Hero_VFX_SunlitWaterJet_{idx + 1}")
        if jet_obj is None: errs.append(f"Missing Jet #{idx + 1}"); continue
        for f_chk in (320, max(1, f_exit - 1)):
            scene.frame_set(f_chk); bpy.context.view_layer.update()
            if f_chk < f_exit and not jet_obj.hide_render: errs.append(f"CAUSALITY FAIL: Jet #{idx + 1} visible at f={f_chk}")
        bb = [Vector(c) for c in jet_obj.bound_box]
        jet_sigs.add(tuple(int(round((max(getattr(p, ax) for p in bb) - min(getattr(p, ax) for p in bb)) * 1000)) for ax in ("x", "y", "z")))
    scene.frame_set(1410); bpy.context.view_layer.update()
    if sum(1 for i in range(5) if not bpy.data.objects[f"Hero_VFX_SunlitWaterJet_{i + 1}"].hide_render) != 5 or len(jet_sigs) < 5:
        errs.append("f=1410 exit jets count/distinctness failed")
    cav9_6 = bpy.data.objects.get("Hero_VFX_9mmCav_J6")
    if cav9_6 is not None and not cav9_6.hide_render:
        errs.append("f=1410 Hero_VFX_9mmCav_J6 still visible")

    sh, sw = 36.0, 36.0 * (float(C.RES_X) / float(C.RES_Y))
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        dg_f, pose = bpy.context.evaluated_depsgraph_get(), C.camera_pose_at(float(f))
        orig, tgt = cam.matrix_world.translation, Vector(pose["tgt"])
        hit, _hl, _n, _i, hit_obj, _m = scene.ray_cast(dg_f, orig, (tgt - orig).normalized(), distance=max(0.05, (tgt - orig).length - 0.02))
        if hit and hit_obj is not None and not hit_obj.name.startswith("Hero_"):
            ray_occlusions += 1
        for row_lbl in ("top", "bottom"):
            for j_i, jd in enumerate(built["jugs"][row_lbl]):
                is_burst = (row_lbl == "top") and (j_i < 2) and (f >= C.top_jug_burst_frame(j_i))
                if not is_burst:
                    if jd["shell"].hide_render or (jd["cap"].location - Vector((0.0, 0.0, C.JUG_H - 0.002))).length > 0.002:
                        errs.append(f"Floating cap risk: {row_lbl} Jug #{j_i + 1} at f={f}")
                elif f in (1035, 1245, 1410):
                    cp = jd["cap"].matrix_world.translation
                    nx, ny, nd = QA.project_world_to_ndc((cp.x, cp.y, cp.z), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], sh, sw)
                    if not (C.Z_TOP_SHELF <= cp.z <= C.Z_TOP_SHELF + 0.035) or nd < 0.2 or abs(nx) > 0.88 or abs(ny) > 0.88:
                        errs.append(f"Blue cap #{j_i + 1} bad settle/NDC at f={f}")

    for f_pet in (586, 760, 1410):
        scene.frame_set(f_pet); bpy.context.view_layer.update()
        for j_i in range(2):
            j_ctr = Vector((C.JUG_XS[j_i], 0.0, 0.0))
            for k in range(10):
                pet = bpy.data.objects.get(f"Hero_TopJug{j_i + 1}_Petal{k}")
                if pet is None or pet.hide_render: continue
                if f_pet in (586, 760):
                    base_r = (Vector((pet.matrix_world.translation.x, pet.matrix_world.translation.y, 0.0)) - j_ctr).length
                    tip_w = pet.matrix_world @ Vector((0.0, 0.011, 0.030))
                    if (Vector((tip_w.x, tip_w.y, 0.0)) - j_ctr).length <= base_r:
                        errs.append(f"Inward petal {pet.name} at f={f_pet}")
                if min((pet.matrix_world @ v.co).x for v in pet.data.vertices) < C.RACK_X0:
                    errs.append(f"Petal overhang left of rack: {pet.name} at f={f_pet}")

    _audit_v6_gates(built, errs)
    return collisions, ray_occlusions, playdoh_bushes, floating_rocks, errs


def run_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    r556, r9mm = built["local_roots"]["bullet_556"], built["local_roots"]["bullet_9mm"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"=== DRY-RUN TELEMETRY V6: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats ===", flush=True)
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        x5, p9, cam_p = r556.matrix_world.translation.x, r9mm.matrix_world.translation, cam.matrix_world.translation
        n_jets = sum(1 for i in range(5) if not bpy.data.objects[f"Hero_VFX_SunlitWaterJet_{i + 1}"].hide_render)
        print(f"  [f={f:4d}] x556={x5:+.4f} p9mm=({p9.x:+.4f},{p9.z:+.4f}) jets={n_jets} cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f})", flush=True)
    collisions, ray_occlusions, playdoh_bushes, floating_rocks, errs = audit_v6_physics_and_raycast(built)
    for err in errs:
        print(f"  [V6 ASSERT FAIL] {err}", flush=True)
    print(
        f"=== DRY-RUN QA GATE V6: collisions={collisions} | playdoh_bushes={playdoh_bushes} | "
        f"floating_rocks={floating_rocks} | ray_occlusions={ray_occlusions} | v6_assert_errors={len(errs)} ===",
        flush=True,
    )
    return 0 if (collisions == 0 and playdoh_bushes == 0 and floating_rocks == 0 and ray_occlusions == 0 and not errs) else 1
