"""p20_v6_upgrade.py — S3-20 Playing Cards V6 Cinema Overhaul (Blender 5.3.0, <= 340L).

1. Act 1 (`f1..166`): Poker deck on/in front of Goyal's head -> clean non-gore headshot + shock recoil.
2. Act 2 (`f393..468`): Crisp natural rewind with ZERO blue rings/trails/casts (`purge_all_blue_effects`).
3. Act 3-5 (`f469..1180`): Clamped 8-deck card stack shielding Goyal's head (peering behind/over it) + `f/7.1` Bullet-Cam.
4. Beat 4B (`f785..966`): Kill circular X-ray lens -> full-frame warm-ivory architectural X-ray + `1.6x` flattening bullet.
5. Finale (`f1147..1296`): Cut 7S/2D reveal; relieved MCU `"You'll survive."` -> `build_shocking_headshot_twist` (`f1222..1296`).
"""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, p20_cards_and_clamp as P20C, p20_hero_acting as HACT  # noqa: E402
import studio_animation as SA, studio_v6_cinema as V6C, studio_v6_headshot as V6H  # noqa: E402

_PERM_HIDE_HERO = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt", "undershirt", "shirtpockets")
_LENS_EXTRA = ("steelbezel", "opticrim", "opticalglass", "xray_steel", "xray_optic")
_COOL_LIGHTS = (
    "L_P20_HeroRim6500K", "L_P20_LoungeRim6500K", "L_P20_GlockRearRimCool", "Light_P20_Shot2SlideRearRim",
    "L_P20_Beat6_LowerTorsoRim", "L_P20_Beat6_BackRimHair", "V5_HeroCoolRim", "L_P20_V5_LouverGobo",
    "L_P20_LoungeSoftFill", "L_P20_BulletCoolRim",
)
_LEGACY_EXACT = (
    "P20_PocketDeck_Root", "P20_PocketDeck", "P20_PocketDeck_Welt", "P20_PocketDeck_Crater",
    "P20_PocketHand_Root", "V4_P20_ShoulderCharCard", "VFX_P20_RewindWake", "Light_P20_RewindCyanRim",
)
_LEGACY_PFX = (
    "P20_PocketShred_Leaf_", "V4_RB_PocketCards", "VFX_P20_PocketShard_", "P20_RevealCard_", "P20_Reveal_",
    "V4_P20_RevealCard_", "V5_P20_Reveal_", "VFX_P20_RewindRing_", "VFX_P20_R4_RewindRing_",
)


def _hide_perm(obj: Any) -> None:
    if obj is not None: V6C._hide_permanently(obj)


def _prune_range(id_obj: Any, f_lo: int, f_hi: int, paths: tuple[str, ...] | None = None) -> None:
    if (ad := getattr(id_obj, "animation_data", None)) is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if paths and not any(fc.data_path.startswith(p) for p in paths): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            if float(f_lo) - 0.1 <= float(fc.keyframe_points[i].co.x) <= float(f_hi) + 0.1:
                fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()


def _mk_cone(col: Any, nm: str, mat: Any, loc: Vector, q: Quaternion, r1: float, r2: float, dp: float, segs: int, cap: bool, shadow: bool) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dp)
    me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nm, me); ob.location, ob.rotation_mode, ob.rotation_quaternion, ob.visible_shadow = loc, "QUATERNION", q, shadow
    col.objects.link(ob); return ob


def _purge_blue_and_legacy(scene: Any) -> dict[str, Any]:
    """Purge all blue/cyan effects, kill circular X-ray lens, hide chest pocket deck & legacy 7S/2D reveal."""
    blue_st = V6C.purge_all_blue_effects(scene)
    lens_hid = V6C.kill_circular_xray_lens(scene, extra_keys=_LENS_EXTRA)
    leg_hid = 0
    for ob in list(bpy.data.objects):
        if ob.name in _LEGACY_EXACT or ob.name.startswith(_LEGACY_PFX):
            if ob.type == "LIGHT" and ob.data: ob.data.energy = 0.0
            _hide_perm(ob); leg_hid += 1
    for lnm in _COOL_LIGHTS:
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.type == "LIGHT" and lo.data:
            if getattr(lo.data, "use_temperature", False) and float(getattr(lo.data, "temperature", 5000.0)) > 4800.0: lo.data.temperature = 4600.0
            if lo.data.color[2] > lo.data.color[0]: lo.data.color = (1.0, 0.96, 0.90)
    for mnm in ("Mat_P20_MachCone", "Mat_P20_RiflingWake", "Mat_P20_R3_Shot2Slipstream"):
        if (mat := bpy.data.materials.get(mnm)) is not None and mat.use_nodes and mat.node_tree:
            for nd in mat.node_tree.nodes:
                if nd.type == "EMISSION": nd.inputs["Color"].default_value = (1.0, 0.95, 0.88, 1.0)
    return {**blue_st, "lens_hidden": len(lens_hid), "legacy_hidden": leg_hid}


def _splice_full_shell_xray_switch(mat: Any, tint_rgb: tuple[float, float, float], edge_a: float, core_a: float, f0: int, f1: int, tf: int) -> bool:
    """Splice CONSTANT f0..f1 full-shell warm-ivory architectural X-ray switch (bypassing legacy circular cutout)."""
    if mat is None or not mat.use_nodes or mat.node_tree is None or mat.node_tree.nodes.get("V6_FullShellXRay_Sw") is not None: return False
    nt = mat.node_tree
    out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_n is None or not out_n.inputs["Surface"].is_linked: return False
    orig_sock = out_n.inputs["Surface"].links[0].from_socket
    if mat.name.endswith("_P20XRayCut") and orig_sock.node.type == "MIX_SHADER" and orig_sock.node.inputs[1].is_linked:
        orig_sock = orig_sock.node.inputs[1].links[0].from_socket
    nt.links.remove(out_n.inputs["Surface"].links[0])
    tr_sh, lp, lw, mp, bsdf, mx_vis, mx_shd, sw_v, sw_mx = (nt.nodes.new(t) for t in (
        "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMapRange",
        "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue", "ShaderNodeMixShader",
    ))
    sw_v.name, lw.inputs["Blend"].default_value = "V6_FullShellXRay_Sw", 0.28
    mp.clamp, mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = True, float(core_a), float(edge_a)
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*tint_rgb, 1.0), 0.34
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.34
    for a, b in (
        (lw.outputs["Facing"], mp.inputs["Value"]), (mp.outputs["Result"], mx_vis.inputs["Fac"]),
        (tr_sh.outputs["BSDF"], mx_vis.inputs[1]), (bsdf.outputs["BSDF"], mx_vis.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_shd.inputs["Fac"]), (mx_vis.outputs["Shader"], mx_shd.inputs[1]),
        (tr_sh.outputs["BSDF"], mx_shd.inputs[2]), (sw_v.outputs[0], sw_mx.inputs["Fac"]),
        (orig_sock, sw_mx.inputs[1]), (mx_shd.outputs["Shader"], sw_mx.inputs[2]), (sw_mx.outputs["Shader"], out_n.inputs["Surface"]),
    ): nt.links.new(a, b)
    for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (min(tf, f1 + 1), 0.0), (tf, 0.0)):
        sw_v.outputs[0].default_value = float(val); sw_v.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT"); return True


def _upgrade_beat4b_full_shell_xray(C: Any, cards_info: dict[str, Any], gun_info: dict[str, Any], cam: Any) -> dict[str, Any]:
    """Beat 4B full-frame translucent architectural X-ray teardown + 1.6x flattening copper Hero Bullet."""
    f0, f1, f_stp, tf = int(C.BEATS["4B_XRAY_PANCAKE"][0]), int(C.BEATS["4B_XRAY_PANCAKE"][1]), int(C.EV["bullet_stop"]), int(C.TOTAL_FRAMES)
    V6C.make_full_shell_xray_material("Mat_P20_V6_FullShellXRay_Cards", tint_rgb=(0.95, 0.91, 0.84), edge_alpha=0.22, core_alpha=0.05)
    V6C.make_full_shell_xray_material("Mat_P20_V6_FullShellXRay_Clamp", tint_rgb=(0.92, 0.88, 0.82), edge_alpha=0.24, core_alpha=0.06)
    patched_c = sum(int(_splice_full_shell_xray_switch(sl.material, (0.95, 0.91, 0.84), 0.22, 0.05, f0, f1, tf)) for dk in (cards_info.get("stack_decks") or []) for sl in getattr(dk, "material_slots", ()))
    patched_m = sum(int(_splice_full_shell_xray_switch(bpy.data.materials.get(nm), (0.92, 0.88, 0.82), 0.24, 0.06, f0, f1, tf)) for nm in ("P20_Clamp_Steel", "P20_Clamp_DarkSteel", "P20_Clamp_Brass"))
    unclipped = 0
    for mnm in ("Mat_P20_XRay_CardBackplate", "Mat_P20_R3_XRayPaperFiber", "Mat_P20_XRay_FrictionHeat"):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes or not mat.node_tree: continue
        for nd in mat.node_tree.nodes:
            if nd.type == "MAP_RANGE" and 0.018 <= float(nd.inputs["From Min"].default_value) <= 0.036 and float(nd.inputs["To Min"].default_value) > float(nd.inputs["To Max"].default_value):
                nd.inputs["To Min"].default_value = nd.inputs["To Max"].default_value = 1.0; unclipped += 1
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[7].is_linked:
                c7 = nd.inputs[7].default_value
                if c7[2] > c7[0] * 1.20 and c7[2] > 0.20: nd.inputs[7].default_value = (0.22, 0.19, 0.16, 1.0)
    bul = (gun_info.get("bullet") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("Hero_P20_Bullet")
    if bul is not None:
        _prune_range(bul, f0, f1, ("scale",))
        for fr in (f0, (f0 + f1) // 2, f1): bul.scale = Vector((1.60, 1.60, 1.60)); bul.keyframe_insert("scale", frame=fr)
        bul.scale = Vector((1.0, 1.0, 1.0)); bul.keyframe_insert("scale", frame=min(tf, f1 + 1))
        SA.set_fcurve_interp(bul, "CONSTANT", frames=(f0 - 1, f1))
        if bul.data and bul.data.shape_keys and (sk := bul.data.shape_keys.key_blocks.get("Pancake")) is not None:
            bul.data.shape_keys.animation_data_clear()
            for fr, val in ((1, 0.0), (f0, 0.0), (820, 0.24), (860, 0.48), (912, 0.70), (f1, 0.86), (f_stp, 1.0), (tf, 1.0)):
                sk.value = float(val); sk.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(bul.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if cam is not None and cam.data:
        _prune_range(cam, f0, f1); _prune_range(cam.data, f0, f1)
        y_mid, z_l, prev_q = float(C.Y_STACK_FRONT) + 0.5 * float(C.CLAMP_STACK_LEN), float(C.Z_LINE), None
        for fr in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            u, by = (fr - f0) / float(max(1, f1 - f0)), float(C.bullet_pos_at(float(fr))[1])
            d_x, lens_mm, y_t = SA.lerp(0.84, 0.76, u), SA.lerp(92.0, 100.0, u), SA.lerp(y_mid, by, 0.48)
            loc = Vector((d_x, y_t, z_l)); q = (Vector((0.0, y_t, z_l)) - loc).normalized().to_track_quat("-Z", "Y")
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q = q.copy(); cam.location, cam.rotation_quaternion = loc, q
            cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = lens_mm, d_x, 18.0
            for p in ("location", "rotation_quaternion"): cam.keyframe_insert(p, frame=fr)
            for p in ("lens", "dof.focus_distance", "dof.aperture_fstop"): cam.data.keyframe_insert(p, frame=fr)
        SA.set_fcurve_interp(cam, "CONSTANT", frames=(f0 - 1, f1)); SA.set_fcurve_interp(cam.data, "CONSTANT", frames=(f0 - 1, f1))
    for lnm, sz, mult in (("L_P20_XRayMicroKey", 0.14, 1.8), ("L_P20_XRayInteriorFill", 0.18, 1.8), ("L_P20_R3_XRayBulletFill", 0.08, 1.5)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            lo.data.size = sz
            if lo.data.animation_data and lo.data.animation_data.action:
                for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy": [setattr(kp.co, "y", kp.co.y * mult) for kp in fc.keyframe_points]; fc.update()
            else: lo.data.energy *= mult
    return {"xray_cards": patched_c, "xray_clamp": patched_m, "unclipped_masks": unclipped}


def _build_act1_head_card_and_headshot(scene: Any, col: Any, C: Any, hero_info: dict[str, Any], gun_info: dict[str, Any]) -> dict[str, Any]:
    """Act 1 (`f22..166`): Mount poker deck directly on Goyal's forehead + route Shot 1 straight through deck & head."""
    rig, tf, f_hit, f_end = hero_info["rig"], int(C.TOTAL_FRAMES), int(C.EV["deck1_hit"]), int(C.BEATS["1B_POCKET_DECK_SHRED"][1])
    hw, hh, thk, cr = float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.DECK_THICK_LOOSE), float(C.CARD_CORNER_R)
    scene.frame_set(90); bpy.context.view_layer.update(); hb = rig.pose.bones.get("head")
    head0 = (rig.matrix_world @ hb.head.lerp(hb.tail, 0.50)) if hb else Vector(C.HERO_HEAD_CENTER)
    fh_pos0 = Vector((head0.x, head0.y - 0.122, head0.z + 0.018))
    hc_root = bpy.data.objects.new("V6_HeadCard_Root", None); hc_root.empty_display_type, hc_root.empty_display_size = "PLAIN_AXES", 0.02; col.objects.link(hc_root)
    m_band = bpy.data.materials.get("Mat_P20_V6_Headband") or bpy.data.materials.new("Mat_P20_V6_Headband"); m_band.use_nodes = True
    bs_b = next(n for n in m_band.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); bs_b.inputs["Base Color"].default_value, bs_b.inputs["Roughness"].default_value = (0.018, 0.018, 0.022, 1.0), 0.84
    if "Sheen Weight" in bs_b.inputs: bs_b.inputs["Sheen Weight"].default_value = 0.35
    bm_b, ns_b, y_ctr = bmesh.new(), 48, 0.118
    ri = [[bm_b.verts.new((rx * math.cos(a), y_ctr + ry * math.sin(a), zv)) for i in range(ns_b) for a in (math.tau * i / ns_b,)] for rx, ry, zv in ((0.086, 0.106, -0.009), (0.086, 0.106, 0.009), (0.090, 0.110, 0.009), (0.090, 0.110, -0.009))]
    for k in range(4):
        for i in range(ns_b): bm_b.faces.new((ri[k][i], ri[k][(i + 1) % ns_b], ri[(k + 1) % 4][(i + 1) % ns_b], ri[(k + 1) % 4][i])).smooth = True
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((0.0, 0.010, 0.0)) @ Matrix.Diagonal((2.0 * hw + 0.008, 0.018, 0.018, 1.0)))
    bmesh.ops.recalc_face_normals(bm_b, faces=list(bm_b.faces)); me_b = bpy.data.meshes.new("Mesh_V6_HeadCard_Band"); me_b.materials.append(m_band); bm_b.to_mesh(me_b); bm_b.free()
    band = bpy.data.objects.new("V6_HeadCard_Band", me_b); band.parent = hc_root; col.objects.link(band)
    m_7s = bpy.data.materials.get("Mat_P20_V4_Card7S") or bpy.data.materials.get("P20_Card_7D")
    m_bk = bpy.data.materials.get("Mat_P20_V4_CardBack") or bpy.data.materials.get("P20_Card_Back")
    m_ed, m_sc, m_tp = bpy.data.materials.get("P20_Card_DeckEdge"), bpy.data.materials.get("P20_Crater_Scorch") or m_band, bpy.data.materials.get("P20_Torn_Cardstock") or m_7s
    hc_deck = P20C._build_deck_mesh("V6_HeadCard_Deck", col, [m_7s, m_bk, m_ed], hw, hh, thk, cr, hc_root, (0.0, 0.0, 0.0), grid_faces=1, ny_segs=4)
    hc_sk = P20C._apply_shred_sk(hc_deck, z_off=0.0, seed=7.3)
    for fr, val in ((22, 0.0), (f_hit - 2, 0.0), (f_hit, 0.88), (f_hit + 3, 1.0), (f_end, 1.0)): hc_sk.value = val; hc_sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(hc_deck.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    hc_crater = P20C._add_torn_crater_collar("V6_HeadCard_Crater", hc_root, col, {"scorch": m_sc, "torn_paper": m_tp, "back": m_bk}, f_hit, f_end, tf, (0.0, 0.0, 0.0), 0.5 * thk, 7.3, entry_only=False)
    for fr in (22, 74, 75, 97, 126, 132, 136, 140, 148, 154, 166):
        scene.frame_set(fr); bpy.context.view_layer.update()
        if hb:
            q_r = ((rig.matrix_world @ hb.matrix).to_3x3().normalized() @ rig.data.bones["head"].matrix_local.to_3x3().inverted()).to_quaternion()
            hc_root.location, hc_root.rotation_euler = (rig.matrix_world @ hb.head.lerp(hb.tail, 0.50)) + q_r @ Vector((0.0, -0.122, 0.018)), q_r.to_euler("XYZ")
        else: hc_root.location, hc_root.rotation_euler = fh_pos0, Euler((0.0, 0.0, 0.0), "XYZ")
        hc_root.keyframe_insert("location", frame=fr); hc_root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(hc_root, "BEZIER", handle_type="AUTO_CLAMPED")
    for ob in (hc_root, band, hc_deck): SA.keyframe_visibility(ob, [(22, f_end)], total_frames=tf)
    m_sh = (bpy.data.materials.get("Mat_P20_V4_Card7S_Char") or m_7s, m_bk, m_ed)
    for k in range(20):
        ang, u = k * 2.39996323, (k + 0.5) / 20.0; ln, wd = 0.014 + 0.012 * ((k * 5) % 7) / 6.0, 0.009 + 0.008 * ((k * 3) % 5) / 4.0
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
        pts = [(-0.5 * ln, -0.5 * wd, 0.0), (0.5 * ln, -0.36 * wd, 0.0009), (0.42 * ln, 0.52 * wd, -0.0007), (-0.48 * ln, 0.44 * wd, 0.0005)]
        f1_ = bm.faces.new([bm.verts.new((px, py, pz + 0.0002)) for px, py, pz in pts]); f1_.material_index, f1_.smooth = 0, True
        f2_ = bm.faces.new(list(reversed([bm.verts.new((px, py, pz - 0.0002)) for px, py, pz in pts]))); f2_.material_index, f2_.smooth = 1, True
        for fc_ in (f1_, f2_): [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(fc_.loops, ((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)))]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_V6_HCardSh_{k:02d}")
        for mm_ in m_sh: me.materials.append(mm_)
        bm.to_mesh(me); bm.free(); sh = bpy.data.objects.new(f"V6_HeadCard_Shard_{k:02d}", me); sh.visible_shadow = False; col.objects.link(sh)
        vel = Vector((math.cos(ang) * (0.55 + 0.70 * u), (-0.75 if k % 3 == 0 else 0.95) * (0.65 + 0.60 * u), math.sin(ang) * (0.42 + 0.55 * u) + 0.35))
        for fr in (f_hit, f_hit + 6, f_hit + 16, f_end):
            t = max(0.0, (fr - f_hit) / 60.0); dg = (1.0 - math.exp(-3.5 * t)) / 3.5
            sh.location, sh.rotation_euler = fh_pos0 + vel * dg + Vector((0.0, 0.0, -0.5 * 3.8 * t * t)), Euler((ang + 14.0 * t, ang * 1.3 + 11.0 * t, ang * 0.7 + 9.0 * t), "XYZ")
            sh.keyframe_insert("location", frame=fr); sh.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(f_hit, f_end)], total_frames=tf)
    bul = (gun_info.get("bullet") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("Hero_P20_Bullet")
    trk = (gun_info.get("bullet_tracker") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("VFX_P20_BulletTrackRoot")
    y_fh, z_fh = float(fh_pos0.y), float(fh_pos0.z)
    b1b_pts = ((75, 0.420), (105, 0.755), (126, 0.985), (130, 1.032), (132, y_fh), (135, y_fh + 0.048), (138, y_fh + 0.125), (142, y_fh + 0.228), (152, y_fh + 0.480), (166, y_fh + 0.800))
    for ob, do_sc in ((bul, True), (trk, False)):
        if ob is None: continue
        _prune_range(ob, 75, f_end, ("location", "scale") if do_sc else ("location",))
        for fr, yv in b1b_pts:
            ob.location = Vector((fh_pos0.x, yv, z_fh)); ob.keyframe_insert("location", frame=fr)
            if do_sc: ob.scale = Vector((1.55, 1.55, 1.55)); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, "CONSTANT", frames=(74, f_end))
    m_ring, m_wake = V6H._make_shock_mat("Mat_V6_Act1HeadShock", (1.0, 0.94, 0.84), 0.25, 1.5), V6H._make_shock_mat("Mat_V6_Act1HeadWake", (0.98, 0.96, 0.92), 0.14, 0.55)
    m_hole = bpy.data.materials.get("Mat_V6_CleanSilhouetteHole") or bpy.data.materials.new("Mat_V6_CleanSilhouetteHole"); m_hole.use_nodes = True
    bh = next(n for n in m_hole.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); bh.inputs["Base Color"].default_value, bh.inputs["Roughness"].default_value = (0.012, 0.010, 0.010, 1.0), 0.92
    q_y = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector((0.0, 1.0, 0.0)))
    for tag, dy_s, fr_s in (("Entry", 0.038, f_hit + 3), ("Exit", 0.212, f_hit + 8)):
        SA.keyframe_visibility(_mk_cone(col, f"V6_Act1_Head{tag}Mark", m_hole, Vector((fh_pos0.x, y_fh + dy_s, z_fh)), q_y, 0.009, 0.009, 0.010, 24, True, True), [(fr_s, f_end)], total_frames=tf)
        for ri in range(2):
            ob_r = _mk_cone(col, f"V6_Act1_HeadShock_{tag}_{ri}", m_ring, Vector((fh_pos0.x, y_fh + dy_s + (0.020 * (ri + 1) if dy_s > 0.1 else -0.012), z_fh)), q_y, 0.020, 0.026, 0.006, 36, False, False)
            for fr_r, sc in ((fr_s + ri * 2, 0.45), (fr_s + ri * 2 + 8, 2.3), (min(f_end, fr_s + ri * 2 + 22), 4.0)): ob_r.scale = (sc, sc, 1.0); ob_r.keyframe_insert("scale", frame=fr_r)
            SA.keyframe_visibility(ob_r, [(fr_s + ri * 2, min(f_end, fr_s + 26))], total_frames=tf)
    SA.keyframe_visibility(_mk_cone(col, "V6_Act1_HeadVaporTunnel", m_wake, Vector((fh_pos0.x, y_fh + 0.34, z_fh)), q_y, 0.012, 0.024, 0.44, 32, False, False), [(f_hit + 7, f_end)], total_frames=tf)
    ld = bpy.data.lights.new("L_V6_Act1_HeadFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.68, 0.28), 0.08
    lo = bpy.data.objects.new("L_V6_Act1_HeadFlash", ld); lo.location = Vector((0.28, y_fh - 0.18, z_fh + 0.08)); col.objects.link(lo)
    for fr_l, en in ((1, 0.0), (f_hit - 1, 0.0), (f_hit, 95.0), (f_hit + 3, 35.0), (f_hit + 6, 0.0), (tf, 0.0)): ld.energy = en; ld.keyframe_insert("energy", frame=fr_l)
    SA.set_fcurve_interp(ld, "CONSTANT")
    return {"head_card": hc_deck.name, "crater": hc_crater.name, "forehead_xyz": tuple(round(v, 3) for v in fh_pos0)}


def _convert_head_quat_to_euler(rig: Any, f_max: int, cuts: tuple[int, ...]) -> int:
    """Convert `head` rotation_quaternion fcurves (1..f_max) to XYZ Euler for seamless `build_shocking_headshot_twist`."""
    ad, pb = getattr(rig, "animation_data", None), rig.pose.bones.get("head")
    if pb is None or ad is None or ad.action is None: return 0
    fcs = [fc for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if fc.data_path == 'pose.bones["head"].rotation_quaternion']
    if len(fcs) < 4: pb.rotation_mode = "XYZ"; return 0
    fcs_i = {int(fc.array_index): fc for fc in fcs}
    frs = sorted({int(round(kp.co.x)) for fc in fcs for kp in fc.keyframe_points if 1 <= kp.co.x <= f_max} | {1, f_max})
    euls = [(fr, Quaternion([float(fcs_i[i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("XYZ")) for fr in frs]
    for fc in fcs:
        for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
    pb.rotation_mode = "XYZ"
    for fr, eu in euls: pb.rotation_euler = eu; pb.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=('pose.bones["head"].rotation_euler',))
    SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=('pose.bones["head"].rotation_euler',)); return len(euls)


def _choreograph_hero_behind_stack_and_finale(scene: Any, col: Any, C: Any, hero_info: dict[str, Any], cards_info: dict[str, Any], cam: Any) -> dict[str, Any]:
    """Keep 8-deck stack visible through f1221 (hide f1222..1296); Goyal behind/over stack (f469..784) + Beat 6A -> f1222 headshot."""
    rig, body, tf, f6a1 = hero_info["rig"], hero_info["body"], int(C.TOTAL_FRAMES), int(C.BEATS["6A_HERO_RELIEF"][1])
    base_pos, z_rail = tuple(hero_info["pose_info"]["base_pos"]), float(C.Z_TABLE) + 0.042
    for ob in [bpy.data.objects.get(n) for n in ("P20_ClampStack_Root", "P20_Clamp_Frame", "P20_Clamp_JawFront", "P20_Clamp_JawRear", "P20_Clamp_Bolt_1", "P20_Clamp_Bolt_2", "P20_R3_ClampTieRods", "L_P20_ClampWarmFill")] + list(cards_info.get("stack_decks") or []):
        if ob is not None: SA.keyframe_visibility(ob, [(int(C.BEATS["3_EIGHT_DECK_CLAMP"][0]), f6a1)], total_frames=tf)
    for ob in (cards_info.get("deck8_splay"), cards_info.get("deck8_slug")):
        if ob is not None: SA.keyframe_visibility(ob, [(985, f6a1)], total_frames=tf)
    vis_wins = [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1])), (469, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1])), (int(C.BEATS["6A_HERO_RELIEF"][0]), tf)]
    for ob in {rig, *(rig.children_recursive if rig else ())} | {v for v in (hero_info.get("parts") or {}).values() if isinstance(v, bpy.types.Object)}:
        if ob is None or ob.type == "LIGHT": continue
        _hide_perm(ob) if any(t in ob.name.lower() for t in _PERM_HIDE_HERO) else SA.keyframe_visibility(ob, vis_wins, total_frames=tf)
    fk = HACT._RigFK(rig); _prune_range(rig, 132, tf); _prune_range(body.data.shape_keys, 132, tf)
    scene.frame_set(126); bpy.context.view_layer.update()
    pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
    _nc = {"FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    a_fl = (((0.26, 0.99, z_rail + 0.20), (0.29, 1.18, z_rail + 0.14), (3.2, 1.8, -1.5), ((0.16, -0.93, -0.32), (-0.95, 0.12, -0.26))),
            ((-0.28, 1.04, z_rail + 0.17), (-0.34, 1.22, z_rail + 0.12), (3.6, -1.8, 1.8), ((0.18, -0.82, 0.54), (0.86, 0.26, 0.44))))
    a_stk = HACT._ap(0.245, 0.780, z_rail + 0.025, 0.290, 1.050, z_rail + 0.075, (1.2, -5.0, 2.0), (-0.14, -0.99, 0.01), (0.0, 0.01, -0.9999))
    a_b6 = HACT._ap(0.215, 0.880, z_rail + 0.036, 0.248, 1.180, z_rail + 0.072, (0.6, -5.5, 1.8), (-0.12, -0.992, 0.01), (0.0, 0.01, -0.9999))
    f_shk = {**_nc, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.42, "FACS_JawOpen_Gasp": 0.44, "FACS_NostrilFlare": 0.42, "FACS_NeckTension": 0.56}
    f_foc = {**_nc, "FACS_BrowFurrow": 0.44, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_LipPress": 0.26}
    f_brc = {**_nc, "FACS_BrowFurrow": 0.58, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_LipPress": 0.34, "FACS_NeckTension": 0.36}
    f_stn = {**_nc, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_BrowUp_Inner": 0.36, "FACS_JawOpen_Gasp": 0.14}
    f_rel = {**_nc, "FACS_Smirk_Cheeky": 0.66, "FACS_Smile_Big": 0.22, "FACS_BrowUp_Outer": 0.20, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    p_hs = dict(spine=(-9.5, -2.0, -3.5), neck=(-5.5, 0.0, 2.5), head=(-16.5, 3.5, 8.0), jaw=8.5, eye_p=-2.0, eye_yaw=-1.5, lid=(1.6, 0.0), arm_l=a_fl[0], arm_r=a_fl[1], hand_l="shock", hand_r="shock", leg_l=HACT._FLINCH_LEG_L, leg_r=HACT._FLINCH_LEG_R, root_off=(0.0, 0.045, -0.010))
    p_st = dict(spine=(4.5, 0.0, 0.8), neck=(-1.5, 0.0, 0.4), head=(-2.5, 0.0, 1.2), jaw=0.0, eye_p=-1.0, eye_yaw=0.5, lid=(-1.2, 0.0), arm_l=a_stk[0], arm_r=a_stk[1], hand_l="table_rest", hand_r="table_rest", root_off=(0.0, -0.240, -0.140))
    p_6a = dict(spine=(2.0, 0.0, 1.4), neck=(0.2, 0.0, 1.0), head=(2.8, 0.4, 3.2), jaw=0.0, eye_p=2.2, eye_yaw=1.4, lid=(-1.4, 0.0), arm_l=a_b6[0], arm_r=a_b6[1], hand_l="table_rest", hand_r="table_rest", root_off=(0.0, -0.140, -0.040))
    v6_beats = [
        (132, f_shk, {**p_hs, "head": (-8.5, 2.0, 5.5), "jaw": 5.5, "breath": -0.8}), (138, f_shk, {**p_hs, "head": (-22.0, 4.5, 9.5), "jaw": 10.5, "breath": 0.6}),
        (150, f_shk, {**p_hs, "head": (-15.0, 3.0, 7.0), "jaw": 7.5, "breath": 0.4}), (166, f_shk, {**p_hs, "head": (-12.0, 2.2, 6.0), "jaw": 6.0, "breath": 0.2}),
        (469, f_foc, {**p_st, "breath": -0.3}), *HACT._blink(557, 560, 565, f_foc, {**p_st, "head": (-1.8, 0.6, 1.6), "breath": 0.4}),
        *HACT._blink(657, 660, 665, f_foc, {**p_st, "head": (-2.2, -0.5, 1.0), "breath": -0.3}), (734, f_brc, {**p_st, "spine": (5.2, 0.0, 0.6), "head": (-3.0, 0.0, 0.8), "breath": 0.5}),
        (742, f_brc, {**p_st, "spine": (5.8, 0.0, 0.5), "head": (-3.8, 0.0, 0.6), "breath": 0.7}), (784, f_brc, {**p_st, "spine": (6.2, 0.0, 0.5), "head": (-4.2, 0.0, 0.5), "breath": 0.8}),
        (1147, f_stn, {**p_6a, "head": (5.2, 0.6, 3.6), "eye_p": 5.5, "jaw": 2.2, "breath": 0.7}), *HACT._blink(1176, 1179, 1184, f_rel, {**p_6a, "head": (1.8, 0.6, 3.8), "eye_p": 1.6, "breath": -0.6}),
        (1204, f_rel, {**p_6a, "head": (-0.6, 0.8, 4.4), "eye_p": 0.4, "eye_yaw": 1.8, "breath": 0.3}), (1221, f_rel, {**p_6a, "head": (-1.2, 1.0, 4.6), "eye_p": 0.2, "eye_yaw": 1.8, "breath": -0.2}),
    ]
    for fr, facs, kw in v6_beats: HACT._key_beat(rig, body, fk, fr, pq, base_pos, facs, **kw)
    cuts = (166, 468, 784, 1146); SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts)
    if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    for lnm, tgt_p in (("L_P20_Beat6_RembrandtKey", (0.0, 1.00, 1.33)), ("L_P20_Beat6_BackRimHair", (0.0, 1.04, 1.35))):
        if (lo := bpy.data.objects.get(lnm)) is not None: lo.rotation_euler = (Vector(tgt_p) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    eu_n, f_hs = _convert_head_quat_to_euler(rig, 1221, cuts), int(C.EV["headshot_fire"])
    hs_info = V6C.build_shocking_headshot_twist(scene, col, rig, head_fallback=(0.0, 1.04, 1.345), f_shot=f_hs, f_end=tf, cam=cam)
    f_hs_shk = {**_nc, "FACS_Smirk_Cheeky": 0.0, "FACS_Smile_Big": 0.0, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_BrowUp_Inner": 0.58, "FACS_BrowUp_Outer": 0.44, "FACS_JawOpen_Gasp": 0.48, "FACS_NeckTension": 0.58}
    hero_facs.keyframe_facs_values(body, {k: float(f_rel.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f_hs + 1)
    for fr_f in (f_hs + 5, f_hs + 16, tf): hero_facs.keyframe_facs_values(body, {k: float(f_hs_shk.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, fr_f)
    if "jaw" in rig.pose.bones:
        qtmp: dict[str, Quaternion] = {}; HACT._set_q(rig, "jaw", 0.0, 0.0, 0.0, f_hs + 2, pq, qtmp)
        for fr_j, deg in ((f_hs + 8, 11.5), (f_hs + 22, 9.5), (tf, 8.5)): HACT._set_q(rig, "jaw", deg, 0.0, 0.0, fr_j, pq, qtmp)
    if cam is not None and cam.data and cam.data.dof:
        f6a0 = int(C.BEATS["6A_HERO_RELIEF"][0]); _prune_range(cam.data, f6a0, tf, ("dof.focus_distance",))
        eye_b6 = Vector((0.0, 0.980, 1.335))
        for fr_d in sorted(set(range(f6a0, tf + 1, 6)) | {tf}):
            cam.data.dof.focus_distance = max(0.30, (Vector(C.camera_pose_tuple(float(fr_d))[0]) - eye_b6).length); cam.data.keyframe_insert("dof.focus_distance", frame=fr_d)
    return {"head_euler_keys": eu_n, "headshot_twist": hs_info}


def apply_p20_v6_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Master S3-20 V6 Overhaul: Head-Card Headshot, Zero-Blue Rewind, Stack-In-Front-Of-Head, Full-Shell X-Ray & Twist."""
    tf, cam = int(C.TOTAL_FRAMES), scene.camera or ctx.get("camera")
    scene.frame_start, scene.frame_end = 1, tf
    v6_col = bpy.data.collections.get("P20_V6_Upgrade") or bpy.data.collections.new("P20_V6_Upgrade")
    if v6_col.name not in scene.collection.children: scene.collection.children.link(v6_col)
    purge_st = _purge_blue_and_legacy(scene)
    bc_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]) - 2, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    if cam is not None and cam.data:
        for w0, w1 in bc_wins: _prune_range(cam.data, w0, w1, ("dof.aperture_fstop",))
    dof_n = V6C.enforce_bulletcam_target_visibility(cam, bc_wins, fstop=7.1, restore_fstop=5.6)
    hero_st = _choreograph_hero_behind_stack_and_finale(scene, v6_col, C, ctx["hero"], ctx["cards"], cam)
    act1_st = _build_act1_head_card_and_headshot(scene, v6_col, C, ctx["hero"], ctx["gun"])
    xray_st = _upgrade_beat4b_full_shell_xray(C, ctx["cards"], ctx["gun"], cam)
    f_hs = int(C.EV["headshot_fire"]); scene.frame_set(f_hs - 1); bpy.context.view_layer.update()
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name != "V6_Headshot_Bullet" and any(k in ob.name.lower() for k in ("bullet", "slug", "shard")):
            hr0, hv0 = bool(ob.hide_render), bool(ob.hide_viewport); _prune_range(ob, f_hs, tf, ("hide_render", "hide_viewport"))
            for fr_h, h_r, h_v in ((f_hs - 1, hr0, hv0), (f_hs, True, True), (tf, True, True)):
                ob.hide_render, ob.hide_viewport = h_r, h_v; ob.keyframe_insert("hide_render", frame=fr_h); ob.keyframe_insert("hide_viewport", frame=fr_h)
            SA.set_fcurve_interp(ob, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    audit_1 = V6C.audit_v6_scene(scene, f_bulletcam=42, f_xray=860, f_headshot=f_hs)
    audit_2 = V6C.audit_v6_scene(scene, f_bulletcam=765, f_xray=860, f_headshot=f_hs)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V6 S3-20 {'PASS' if (audit_1['passed'] and audit_2['passed']) else 'WARN'}] purge={purge_st} | bcam_dof={dof_n} | act1={act1_st} | xray={xray_st} | a1={audit_1} | a2={audit_2}", flush=True)
    return {"purge": purge_st, "bcam_dof_wins": dof_n, "act1": act1_st, "xray": xray_st, "hero_finale": hero_st, "audit_s1": audit_1, "audit_s2": audit_2}
