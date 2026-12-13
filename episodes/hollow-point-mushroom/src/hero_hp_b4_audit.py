"""hero_hp_b4_audit.py — Beat-4 (f=760..960) pre-GPU dry-run audit: grounding, stray verts, face raycast (R14)."""
from __future__ import annotations

from typing import Any

from mathutils import Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
from hero_hp_ragdoll import _eval_part_min_z


def audit_beat4_dry_run(scene: Any, deps: Any, built: dict[str, Any]) -> None:
    """Assert ALL V4.3 Round-11 Beat-4 invariants: 0 spikes, distinct garments, f=945 boots+hands |NDC X|<=0.85."""
    import studio_framing_qa as QA

    actor = built["actor"]; arm, meshes = actor["armature"], actor["meshes"]
    suit = next(o for o in meshes if o and "suit" in o.name.lower())
    shoe = next(o for o in meshes if o and "shoe" in o.name.lower())
    assert len(suit.data.materials) >= 4 and len(shoe.data.materials) >= 3, f"Garment materials not separated: suit={len(suit.data.materials)}, shoe={len(shoe.data.materials)}"
    assert any(m.type == "CORRECTIVE_SMOOTH" for m in suit.modifiers) and any(m.type == "CORRECTIVE_SMOOTH" for m in shoe.modifiers), "CorrectiveSmooth missing on suit/shoe!"
    assert sum(1 for v in suit.data.vertices if sum(g.weight for g in v.groups) < 0.5) == 0, "suit_obj has low-weight verts!"
    stray_rep = []
    for fv in (830, 895, 945):
        scene.frame_set(fv); deps.update()
        segs = [(arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail) for pb in arm.pose.bones if pb.name.startswith("DEF-")]
        eo = suit.evaluated_get(deps); me, mw = eo.to_mesh(), eo.matrix_world
        stray, worst = 0, 0.0
        for v in me.vertices:
            wp = mw @ v.co
            dmin = min(((wp - (a + (b - a) * C.clamp((wp - a).dot(b - a) / max(1e-12, (b - a).length_squared), 0.0, 1.0))).length) for a, b in segs)
            worst = max(worst, dmin)
            if dmin > 0.24:
                stray += 1
        eo.to_mesh_clear()
        assert stray == 0, f"f={fv} suit_obj has {stray} stray protruding verts (max_d={worst:.3f}m)!"
        stray_rep.append(f"f{fv}:0(max={worst:.3f}m)")
    scene.frame_set(790); deps.update()
    rib = actor["ribcage"].evaluated_get(deps); me = rib.to_mesh(); rib_max_z = max((rib.matrix_world @ v.co).z for v in me.vertices); rib.to_mesh_clear()
    assert rib_max_z <= 1.496, f"f=790 ribcage pokes above collar: {rib_max_z:.4f}"
    intern = [actor.get(k) for k in ("ribcage", "ribcage_front", "clavicles", "thoracic_backdrop", "sternum_cracks", "tear_filaments")]
    intern += [o for r in (actor["lung_root"], actor["heart_root"]) for o in r.children_recursive if o.type == "MESH"]
    intern += list(actor.get("pulmonary_trees", [])) + list(actor.get("vascular_vessels", [])) + [built["vfx"].get("stretch_cavity"), built["hero"]["jacket_base"], built["hero"]["lead_core"]]
    for fv in (830, 860, 910, 945, 960):
        scene.frame_set(fv); deps.update()
        vis = [o.name for o in intern if o is not None and not o.hide_render]
        assert not vis, f"f={fv} internal/bullet still visible: {vis[:5]}"
        for pm in actor.get("xray_mats", []):
            xe, mf = float(pm.node_tree.nodes["XRayEnable"].outputs[0].default_value), float(pm.node_tree.nodes["MacroXRayFade"].outputs[0].default_value)
            assert xe <= 0.01 and mf <= 0.01, f"f={fv} {pm.name} not opaque (XE={xe:.4f}, MF={mf:.4f})"
    scene.frame_set(945); deps.update()
    zf = _eval_part_min_z(arm, meshes, deps)
    for k in ("pelvis", "back", "shoe_L", "shoe_R", "hand_L", "hand_R"):
        assert 0.000 <= zf[k] <= 0.045, f"f=945 {k}_minZ={zf[k]:+.4f}m not in [0.000, 0.045]!"
    el_l_z = (arm.matrix_world @ arm.pose.bones["DEF-forearm.L"].head).z
    el_r_z = (arm.matrix_world @ arm.pose.bones["DEF-forearm.R"].head).z
    bk_z = (arm.matrix_world @ arm.pose.bones["DEF-spine.003"].head).z
    assert 0.025 <= el_l_z <= 0.135 and 0.025 <= el_r_z <= 0.145, f"f=945 hovering elbows: L={el_l_z:.3f}m R={el_r_z:.3f}m"
    p945 = C.camera_pose_at(945.0)
    eo_sh = shoe.evaluated_get(deps); me_sh, mw_sh = eo_sh.to_mesh(), eo_sh.matrix_world
    sh_ndc = [QA.project_world_to_ndc(tuple(mw_sh @ v.co), p945["loc"], p945["tgt"], p945["lens"], p945["roll_deg"], 36.0, 20.25) for v in me_sh.vertices]
    eo_sh.to_mesh_clear()
    sh_x0, sh_x1, sh_y0 = min(q[0] for q in sh_ndc), max(q[0] for q in sh_ndc), min(q[1] for q in sh_ndc)
    assert max(abs(sh_x0), abs(sh_x1)) <= 0.85 and sh_y0 >= -0.46, f"f=945 boots out of frame: X=[{sh_x0:+.3f},{sh_x1:+.3f}] minY={sh_y0:+.3f}"
    for hbn in ("DEF-hand.L", "DEF-hand.R"):
        hx, hy, _ = QA.project_world_to_ndc(tuple(arm.matrix_world @ arm.pose.bones[hbn].tail), p945["loc"], p945["tgt"], p945["lens"], p945["roll_deg"], 36.0, 20.25)
        assert abs(hx) <= 0.85 and hy >= -0.46, f"f=945 {hbn} out of safe frame: ({hx:+.3f},{hy:+.3f})"
    pb_h, face_ok = arm.pose.bones.get("DEF-spine.006"), []
    for fv in (830, 895, 945):
        scene.frame_set(fv); deps.update()
        cam_p, head_w = scene.camera.matrix_world.translation.copy(), arm.matrix_world @ pb_h.matrix @ Vector((0.0, 0.055, 0.095))
        rd, dist = (head_w - cam_p).normalized(), (head_w - cam_p).length
        ok, _hl, _n, _i, obj, _m = scene.ray_cast(deps, cam_p + rd * 0.01, rd, distance=max(0.05, dist - 0.02))
        if ok and obj.name not in ("Human", "Actor_Eyebrow_L", "Actor_Eyebrow_R", "Default Simple", "Default Simple.001", "Human.eyelashes01"):
            raise RuntimeError(f"f={fv} face raycast BLOCKED by {obj.name}")
        pose = C.camera_pose_at(float(fv))
        nx, ny, _ = QA.project_world_to_ndc(tuple(head_w), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], 36.0, 20.25)
        assert -0.48 <= ny <= 0.86, f"f={fv} face NDC Y={ny:+.3f}"
        face_ok.append(f"f{fv}:({nx:+.2f},{ny:+.2f})")
    import hero_hp_lookdev as ALOOK, hollowpoint_env as HENV
    ALOOK.audit_hair_scalp_materials(meshes); HENV.audit_bay06_stencil_and_sconces(scene, deps)
    print(f"  [B4 R12 PASS] f945 elbowL_Z={el_l_z:.3f}m elbowR_Z={el_r_z:.3f}m back_boneZ={bk_z:.3f}m back_minZ={zf['back']:+.4f}m | stray=[{','.join(stray_rep)}] | bootsX=[{sh_x0:+.2f},{sh_x1:+.2f}] | face={face_ok}", flush=True)
