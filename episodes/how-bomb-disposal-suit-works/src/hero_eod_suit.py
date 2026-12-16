"""hero_eod_suit.py — Flush Hinged Visor, Zero-Clip EOD-9 Suit, Braced Guard, Full-Suit X-Ray Sources & Blast Soot (<= 270 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_armor_mesh as AM
import hero_eod_blast_vfx as BV
import hero_eod_cutaway as CUT
import hero_eod_gear_parts as GP


def _configure_helmet_and_lowered_visor(col: Any, parent: Any, mats: dict[str, Any], z_off: float = 0.0) -> tuple[list[Any], Any, Any]:
    """Mount pebbled matte olive EOD helmet with chin vent, ARC rails, rubber gasket & flush Fresnel visor."""
    helm_root, helm_m = BV.import_glb_meshes(col, "eod_blast_helmet_real.glb", "Hero_EOD9_Helmet", parent, (0.015, 0.0, 1.526 + z_off), (0.0, 0.0, 90.0), 1.12, True)
    visor_pivot = bpy.data.objects.new("EOD_Visor_Lower_Pivot", None)
    visor_pivot.parent, visor_pivot.location = helm_root, Vector((0.0, -0.004, 0.140))
    col.objects.link(visor_pivot)

    clean_helm: list[Any] = []
    for o in helm_m:
        nm = o.name.lower()
        if "visor" in nm:
            o.hide_render = o.hide_viewport = True
            continue
        BV.set_mat(o, mats["helmet_liner"] if "inner" in nm else (mats["parkerized_steel"] if ("net" in nm or "button" in nm) else mats["helmet_shell"]))
        clean_helm.append(o)

    bm, nu, nv, rx, ry, z_lo, z_hi = bmesh.new(), 36, 16, 0.130, 0.148, -0.056, 0.052
    grid = [
        [bm.verts.new((rx * math.sin(math.radians(-74.0 + 148.0 * iu / nu)), -ry * math.cos(math.radians(-74.0 + 148.0 * iu / nu)), C.lerp(z_lo, z_hi, iv / nv))) for iu in range(nu + 1)]
        for iv in range(nv + 1)
    ]
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.014)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        r_xy = Vector((c.x, c.y, 0.0))
        radial = r_xy.normalized() if r_xy.length > 1e-5 else Vector((0.0, -1.0, 0.0))
        f.material_index = 1 if abs(n.dot(radial)) < 0.52 else 0
    visor_obj = BV.mesh_from_bm(col, "EOD_Visor_Polycarbonate", bm, [mats["visor_polycarbonate"], mats["visor_edge_green"]], visor_pivot, shadow=False)

    bm_fr, bm_hg = bmesh.new(), bmesh.new()
    for z_rail in (z_lo - 0.005, z_hi + 0.005):
        r_g = [
            [bm_fr.verts.new(((rx + dr) * math.sin(math.radians(-78.0 + 156.0 * iu / nu)), -(ry + dr) * math.cos(math.radians(-78.0 + 156.0 * iu / nu)), z_rail + dz)) for iu in range(nu + 1)]
            for dr, dz in ((-0.009, -0.005), (0.008, -0.005), (0.008, 0.005), (-0.009, 0.005))
        ]
        for k in range(4):
            nk = (k + 1) % 4
            for iu in range(nu):
                bm_fr.faces.new((r_g[k][iu], r_g[k][iu + 1], r_g[nk][iu + 1], r_g[nk][iu]))
    for sx in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_hg, size=1.0, matrix=Matrix.Translation((sx * 0.132, -0.022, 0.0)) @ Matrix.Diagonal((0.012, 0.068, 0.044, 1.0)))
        bmesh.ops.create_cone(bm_hg, cap_ends=True, segments=20, radius1=0.020, radius2=0.018, depth=0.014, matrix=Matrix.Translation((sx * 0.136, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
        bmesh.ops.create_cone(bm_fr, cap_ends=True, segments=16, radius1=0.012, radius2=0.011, depth=0.010, matrix=Matrix.Translation((sx * 0.143, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    bmesh.ops.bevel(bm_hg, geom=list(bm_hg.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_fr, faces=list(bm_fr.faces))
    bmesh.ops.recalc_face_normals(bm_hg, faces=list(bm_hg.faces))
    frame_obj = BV.mesh_from_bm(col, "EOD_Visor_Gasket_Frame", bm_fr, [mats["mannequin_body"]], visor_pivot)
    hinge_obj = BV.mesh_from_bm(col, "EOD_Visor_Hinge_Mount", bm_hg, [mats["parkerized_steel"]], visor_pivot)
    tact_hw = GP.build_helmet_tactical_hardware(col, helm_root, mats)
    clean_helm.extend([visor_obj, frame_obj, hinge_obj] + tact_hw)
    return clean_helm, visor_obj, visor_pivot


def _animate_suit_and_blast(
    suit_root: Any, upper_pivot: Any, pivot_z: float, arm_pivots: list[tuple[Any, Any]], buckles: list[Any],
    crouch_objs: list[Any], visor_pivot: Any, chest: dict[str, Any], vfx: dict[str, Any], mats: dict[str, Any],
) -> None:
    """Animate flush visor, active 0054 ready stance, 0210 stride, 1140 brace, ZERO-clip 1812 aftermath, fireball & Kevlar."""
    _ = suit_root
    nomex_glow = mats["nomex_olive"].node_tree.nodes.get("Nomex_Flash_Glow")
    soot_nodes = (
        (mats["nomex_olive"].node_tree.nodes.get("Suit_Soot_Mix"), 0.36, 0.96),
        (mats["tactical_pad"].node_tree.nodes.get("Pad_Soot_Mix"), 0.36, 0.96),
        (mats["nomex_webbing"].node_tree.nodes.get("Web_Soot_Mix"), 0.34, 0.92),
        (mats["ceramic_chest_plate"].node_tree.nodes.get("Plate_Soot_Mix"), 0.30, 0.94),
        (mats["helmet_shell"].node_tree.nodes.get("Helmet_Soot_Mix"), 0.28, 0.92),
        (mats["visor_polycarbonate"].node_tree.nodes.get("Visor_Soot_Mix"), 0.20, 0.72),
        (mats["mannequin_body"].node_tree.nodes.get("Boot_Soot_Mix"), 0.24, 0.88),
    )
    kev_glow = mats["kevlar_weave"].node_tree.nodes.get("Kevlar_Stress_Glow")
    kev_glow_alt = mats["kevlar_weave_alt"].node_tree.nodes.get("Kevlar_Stress_Glow_Alt")
    kev_ring_gl = mats["kevlar_kinetic_ring"].node_tree.nodes.get("Kevlar_Ring_Glow")
    foam_gl = mats["blast_foam"].node_tree.nodes.get("Foam_Damp_Glow")
    cer_crk_gl = mats["ceramic_crack"].node_tree.nodes.get("Ceramic_Crack_Glow")
    fb_str = mats["blast_fireball"].node_tree.nodes.get("Fireball_Strength")
    fc_str = mats["blast_firecore"].node_tree.nodes.get("FireCore_Strength")
    sh_heat = mats["shrapnel_steel"].node_tree.nodes.get("Shrapnel_Heat")
    k_frames = sorted(set(
        [1, 12, 54, 104, 105, 165, 210, 260, 294, 295, 304, 324, 372, 445, 460, 510, 511, 519, 548, 581, 624, 704, 732, 738,
         767, 860, 876, 1008, 1025, 1095, 1140, 1238, 1239, 1255, 1260, 1344, 1348, 1554, 1680, 1681, 1812, C.TOTAL_FRAMES]
        + list(range(1, 1020, 6)) + list(range(294, 460, 3)) + list(range(1030, 1346, 4))
    ))
    for f in k_frames:
        ff = float(f)
        sp, g_arm, cr_w = C.strap_lock_progress(ff), C.suit_arm_guard_factor(ff), C.suit_knee_crouch_factor(ff)
        st_w, af_w = C.suit_stride_factor(ff), (1.0 if f >= 1681 else 0.0)
        dx_r, dz_r = C.suit_recoil_shift(ff)
        upper_pivot.location = Vector((dx_r, 0.0, pivot_z + dz_r))
        upper_pivot.rotation_euler = Euler((0.0, math.radians(C.suit_recoil_pitch_deg(ff)), math.radians(C.suit_brace_yaw_deg(ff))), "XYZ")
        upper_pivot.keyframe_insert("location", frame=f)
        upper_pivot.keyframe_insert("rotation_euler", frame=f)

        # Authentic arms: ready (0054), stride (0210), LOCKED blast guard (0372/1140), chest-impact brace (0876), heroic survivor (1812)!
        is_b1a, is_b4 = (f <= 104), (f >= 1681)
        brace_2b = C.smoothstep(852.0, 866.0, ff) * (1.0 - C.smoothstep(906.0, 950.0, ff)) if 850 <= f <= 955 else 0.0
        for idx, (ap, ep) in enumerate(arm_pivots):
            sy = -1.0 if idx == 0 else 1.0  # idx=0 right (-Y), idx=1 left (+Y)
            if is_b1a:
                # Active two-handed EOD tactical ready stance cleanly inside 9:16 frame with curled right grip
                if idx == 0:
                    ap.rotation_euler = Euler((math.radians(-14.0), math.radians(-18.0), math.radians(10.0)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(-14.0), math.radians(-30.0), math.radians(16.0)), "XYZ")
                else:
                    ap.rotation_euler = Euler((math.radians(16.0), math.radians(-26.0), math.radians(-18.0)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(10.0), math.radians(-36.0), math.radians(-24.0)), "XYZ")
            elif is_b4:
                # Heroic post-blast survivor stance: R hand curled on front waist belt, L arm naturally lowered at left hip/thigh!
                if idx == 0:
                    ap.rotation_euler = Euler((math.radians(-18.0), math.radians(22.0), math.radians(10.0)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(8.0), math.radians(-46.0), math.radians(28.0)), "XYZ")
                else:
                    ap.rotation_euler = Euler((math.radians(16.0), math.radians(10.0), math.radians(-3.0)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(-6.0), math.radians(15.0), math.radians(-20.0)), "XYZ")
            elif brace_2b > 0.01:
                # Bracing recoil posture during Beat 2B chest shrapnel impact (0876: left forearm raised bracing!)
                if idx == 0:
                    ap.rotation_euler = Euler((math.radians(-6.0 * brace_2b), math.radians(-16.0 * brace_2b), math.radians(8.0 * brace_2b)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(-6.0 * brace_2b), math.radians(-30.0 * brace_2b), math.radians(12.0 * brace_2b)), "XYZ")
                else:
                    ap.rotation_euler = Euler((math.radians(18.0 * brace_2b), math.radians(-26.0 * brace_2b), math.radians(-4.0 * brace_2b)), "XYZ")
                    ep.rotation_euler = Euler((math.radians(8.0 * brace_2b), math.radians(-48.0 * brace_2b), math.radians(-12.0 * brace_2b)), "XYZ")
            elif st_w > 0.01 and f < 295:
                sw = 18.0 * st_w * (-sy)
                ap.rotation_euler = Euler((math.radians(-sy * 6.0 * st_w), math.radians(sw), math.radians(sy * 6.0 * st_w)), "XYZ")
                ep.rotation_euler = Euler((0.0, math.radians(-16.0 * st_w), math.radians(-sy * 6.0 * st_w)), "XYZ")
            else:
                ap.rotation_euler = Euler((math.radians(-sy * 12.0 * g_arm), math.radians(-62.0 * g_arm), math.radians(sy * 14.0 * g_arm)), "XYZ")
                ep.rotation_euler = Euler((math.radians(sy * 14.0 * g_arm), math.radians(-68.0 * g_arm), math.radians(-sy * 36.0 * g_arm)), "XYZ")
            ap.keyframe_insert("rotation_euler", frame=f)
            ep.keyframe_insert("rotation_euler", frame=f)

        for g_nm in ("EOD_Arm_Glove_R", "EOD_Arm_Glove_L"):
            glv = bpy.data.objects.get(g_nm)
            if glv is not None and glv.data.shape_keys and "Beat4_Grip_Curl" in glv.data.shape_keys.key_blocks:
                sk_g = glv.data.shape_keys.key_blocks["Beat4_Grip_Curl"]
                sk_g.value = 1.0 if is_b4 else 0.0
                sk_g.keyframe_insert("value", frame=f)
        for co in crouch_objs:
            for sk_nm, val in (("Impact_Crouch", cr_w), ("Approach_Stride", st_w), ("Heroic_Aftermath", af_w)):
                sk = co.data.shape_keys.key_blocks[sk_nm]
                sk.value = float(val)
                sk.keyframe_insert("value", frame=f)
        for idx, bk in enumerate(buckles):
            sy = -1.0 if idx == 0 else 1.0
            bk.location = Vector((0.180 - 0.008 * sp, sy * (0.126 - 0.004 * sp), 1.418 - pivot_z - 0.006 * sp))
            bk.keyframe_insert("location", frame=f)
        vis_ang = C.lerp(-16.0, 0.0, sp) if f <= 104 else (-6.0 if is_b4 else 0.0)
        visor_pivot.rotation_euler = Euler((math.radians(vis_ang), 0.0, 0.0), "XYZ")
        visor_pivot.keyframe_insert("rotation_euler", frame=f)

        soot_u = 0.0 if f < 310 else (C.smoothstep(310.0, 420.0, ff) if f < 1681 else 2.0)
        for s_nd, mid_v, b4_v in soot_nodes:
            if s_nd is not None:
                s_nd.outputs[0].default_value = float(b4_v if soot_u > 1.5 else mid_v * soot_u)
                s_nd.outputs[0].keyframe_insert("default_value", frame=f)

        tf = C.thermal_flash_intensity(ff)
        det_spike = math.exp(-((ff - 304.0) / 20.0) ** 2) if 295 <= f <= 368 else 0.0
        flash_env = max(tf, 0.94 * det_spike) if 295 <= f <= 510 else 0.0
        if nomex_glow:
            nomex_glow.outputs[0].default_value = float(0.76 * flash_env)
            nomex_glow.outputs[0].keyframe_insert("default_value", frame=f)

        # Blazing AgX molten amber-gold fireball core (`emission 9-13`) + feathered volcanic smoke plume
        fr = C.blast_fireball_radius(ff)
        sc_fc, sc_fb, sc_ro, sc_sm = max(0.05, fr * 0.66), max(0.06, fr * 0.80), max(0.10, fr * 0.88), max(0.08, fr * 0.96)
        sc_du = min(1.72, max(0.12, fr * 0.60))
        for obj, sc_t, rz in (
            (vfx["firecore"], (sc_fc * 1.12, sc_fc * 0.96, sc_fc * 1.04), -ff * 0.008),
            (vfx["fireball"], (sc_fb * 1.15, sc_fb * 0.98, sc_fb * 1.06), ff * 0.006),
            (vfx["rollout"], (sc_ro * 1.12, sc_ro * 1.08, 0.65 + 0.55 * min(1.0, fr / 3.2)), -ff * 0.005),
        ):
            obj.scale, obj.rotation_euler = sc_t, Euler((0.0, 0.0, rz), "XYZ")
            obj.keyframe_insert("scale", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
        vfx["smoke"].scale = (sc_sm * 1.08, sc_sm * 1.00, sc_sm * 1.28)
        vfx["smoke"].location = Vector((C.BOMB_POS[0], 0.0, 0.95 + 0.56 * min(1.0, fr / 3.5)))
        vfx["smoke"].keyframe_insert("scale", frame=f)
        vfx["smoke"].keyframe_insert("location", frame=f)
        vfx["dust"].scale = (sc_du * 1.05, sc_du * 1.02, 0.68 + 0.42 * min(1.0, fr / 3.0))
        vfx["dust"].rotation_euler = Euler((0.0, 0.0, ff * 0.004), "XYZ")
        vfx["dust"].keyframe_insert("scale", frame=f)
        vfx["dust"].keyframe_insert("rotation_euler", frame=f)
        if vfx.get("dust_outer") is not None:
            vfx["dust_outer"].scale = (sc_du * 1.28, sc_du * 1.24, 0.50 + 0.34 * min(1.0, fr / 3.0))
            vfx["dust_outer"].rotation_euler = Euler((0.0, 0.0, -ff * 0.003), "XYZ")
            vfx["dust_outer"].keyframe_insert("scale", frame=f)
            vfx["dust_outer"].keyframe_insert("rotation_euler", frame=f)
        if fb_str:
            fb_str.outputs[0].default_value = float((9.4 + 2.6 * flash_env) if (fr > 0.0 and f <= 510) else 0.0)
            fb_str.outputs[0].keyframe_insert("default_value", frame=f)
        if fc_str:
            fc_str.outputs[0].default_value = float((10.8 + 2.4 * flash_env) if (fr > 0.0 and f <= 510) else 0.0)
            fc_str.outputs[0].keyframe_insert("default_value", frame=f)
        vfx["blast_light"].data.energy = float(6800.0 * flash_env)
        vfx["blast_light"].data.keyframe_insert("energy", frame=f)

        peel_sk = chest["flap"].data.shape_keys.key_blocks["Peel_Open"]
        peel_sk.value = float(C.nomex_cutaway_peel(ff))
        peel_sk.keyframe_insert("value", frame=f)
        ks = C.kevlar_shrapnel_state(ff)
        bulge_w = C.clamp(ks["bulge_m"] / 0.036, 0.0, 1.0)
        for k_obj in chest["kevlar_plies"]:
            sk = k_obj.data.shape_keys.key_blocks["Bulge_Impact"]
            sk.value = float(bulge_w)
            sk.keyframe_insert("value", frame=f)
        for kg, kg_m in ((kev_glow, 4.2), (kev_glow_alt, 3.2), (kev_ring_gl, 3.6)):
            if kg is not None:
                kg.outputs[0].default_value = float(kg_m * bulge_w * ks["caught"])
                kg.outputs[0].keyframe_insert("default_value", frame=f)
        if foam_gl is not None:
            fm_env = C.smoothstep(594.0, 624.0, ff) * (1.0 - C.smoothstep(705.0, 734.0, ff)) if 592 <= f <= 736 else 0.0
            foam_gl.outputs[0].default_value = float(2.6 * fm_env)
            foam_gl.outputs[0].keyframe_insert("default_value", frame=f)
        if cer_crk_gl is not None:
            crk_env = C.smoothstep(858.0, 864.0, ff) * (0.48 + 0.52 * math.exp(-max(0.0, ff - 864.0) / 28.0)) if 856 <= f <= 1008 else 0.0
            cer_crk_gl.outputs[0].default_value = float(7.2 * crk_env)
            cer_crk_gl.outputs[0].keyframe_insert("default_value", frame=f)
        for r_i, ro in enumerate(chest.get("kevlar_rings", ())):
            pulse = 0.92 + 0.12 * math.sin((ff - 581.0) * 0.22 - r_i * 1.1)
            ro.scale = (1.0, pulse, pulse)
            ro.keyframe_insert("scale", frame=f)
        # 5 sharp dark-gunmetal splinters visibly snagged inside the torn concave Kevlar pocket framed by all 7 stepped plies!
        shard_offs = ((0.020, 0.000, 0.000), (0.024, -0.022, 0.017), (0.023, 0.020, -0.015), (0.022, -0.016, -0.018), (0.024, 0.018, 0.018))
        for idx, sh in enumerate(vfx["kev_shards"]):
            ox, oy, oz = shard_offs[idx % len(shard_offs)]
            lag = idx * 0.052 if ks["caught"] < 0.5 else 0.0
            sh.location = Vector((ks["x"] + ox + lag, oy, ks["z"] + oz))
            sh.rotation_euler = Euler((ff * 0.14 * (1.0 - ks["caught"]) + idx * 0.65, 0.30 + idx * 0.55, -0.40 + idx * 0.75), "XYZ")
            sh.keyframe_insert("location", frame=f)
            sh.keyframe_insert("rotation_euler", frame=f)
        rs = C.shard_ricochet_state(ff)
        vfx["vis_shard"].location, vfx["vis_shard"].rotation_euler = Vector(rs["visor_pos"]), Euler((ff * 0.12, ff * 0.09, 0.4), "XYZ")
        vfx["ch_shard"].location, vfx["ch_shard"].rotation_euler = Vector(rs["chest_pos"]), Euler((-ff * 0.11, ff * 0.10, -0.5), "XYZ")
        for s_o in (vfx["vis_shard"], vfx["ch_shard"]):
            s_o.keyframe_insert("location", frame=f)
            s_o.keyframe_insert("rotation_euler", frame=f)
        if sh_heat:
            sh_heat.outputs[0].default_value = 0.0
            sh_heat.outputs[0].keyframe_insert("default_value", frame=f)


def build_hero_eod_suit(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V3.0 EOD-9 suit: matte-black helmet + dark visor, ripstop Nomex, 4-layer cutaway & clean X-ray."""
    suit_root = local_roots.get("suit") or bpy.data.objects.new("Hero_EOD_Suit_Root", None)
    if suit_root.name not in col.objects:
        col.objects.link(suit_root)
    suit_root.location = Vector(C.TECH_POS)
    suit_root.hide_render = suit_root.hide_viewport = False

    pivot_z = 0.86
    upper_pivot = bpy.data.objects.new("EOD_UpperBody_Recoil_Pivot", None)
    upper_pivot.parent, upper_pivot.location = suit_root, Vector((0.0, 0.0, pivot_z))
    col.objects.link(upper_pivot)

    vest_m: list[Any] = []
    helm_m, visor_obj, visor_pivot = _configure_helmet_and_lowered_visor(col, upper_pivot, mats, z_off=-pivot_z)
    padded_objs, arm_pivots, buckles, crouch_objs, _ = AM.build_sculpted_eod9_armor(col, suit_root, mats, upper_pivot=upper_pivot, pivot_z=pivot_z)
    chest = CUT.build_chest_plate_and_cutaway(col, upper_pivot, mats, z_off=-pivot_z)
    vfx = BV.build_explosive_and_blast_vfx(col, suit_root, mats)
    _animate_suit_and_blast(suit_root, upper_pivot, pivot_z, arm_pivots, buckles, crouch_objs, visor_pivot, chest, vfx, mats)

    opaque_suit_objs = helm_m + padded_objs + [chest["shroud"], chest["plate"], chest["cavity"], chest["blast_foam"], chest["tier1"], chest["tier2"], chest["bolts"], chest["brand"], chest["frame"]] + chest["kevlar_plies"]
    # Clean outer silhouette ONLY for Beat 3B X-ray (hide chest plate/visor clutter so real organs & ear read crystal-clear!)
    xray_keep = ("EOD_Torso_Backpack", "EOD_Blast_Collar", "EOD_Groin_Blast_Guard", "EOD_Padded_Limbs", "EOD_ArmUpper_Nomex_", "EOD_Forearm_Nomex_", "EOD_Arm_Glove_")
    xray_source_objs = (
        [o for o in padded_objs if o.name.startswith(xray_keep) and "Beat4Fist" not in o.name]
        + [o for o in helm_m if "helmet_base" in o.name.lower()]
    )
    print(f"[HeroSuit] Built V2.6 EOD-10 suit ({len(opaque_suit_objs)} parts, {len(xray_source_objs)} clean X-ray shells).", flush=True)
    return {
        "suit_root": suit_root, "upper_pivot": upper_pivot, "arm_pivots": arm_pivots, "mannequin_objs": [],
        "vest_objs": vest_m, "helmet_objs": helm_m, "visor_obj": visor_obj, "visor_laminate": visor_obj,
        "opaque_suit_objs": opaque_suit_objs, "xray_source_objs": xray_source_objs, "ctrl_objs": [],
        "chest": chest, "vfx": vfx, "sparks": vfx["sparks"],
    }
