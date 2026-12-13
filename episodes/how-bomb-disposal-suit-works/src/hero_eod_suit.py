"""hero_eod_suit.py — Tactical EOD-9 Suit, Clean Un-Recessed X-Ray Vest Source, Green-Edge Visor & Blast Stagger (<= 210 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_armor_mesh as AM
import hero_eod_blast_vfx as BV
import hero_eod_cutaway as CUT


def _configure_helmet_and_lowered_visor(col: Any, parent: Any, mats: dict[str, Any], z_off: float = 0.0) -> tuple[list[Any], Any, Any]:
    """Raise EOD helmet to Z=1.526m (>= 35mm chin-vent clearance above collar!) & mount 22mm green-edged anti-reflective visor."""
    helm_root, helm_m = BV.import_glb_meshes(col, "eod_blast_helmet_real.glb", "Hero_EOD9_Helmet", parent, (0.015, 0.0, 1.526 + z_off), (0.0, 0.0, 90.0), 1.12, True)
    visor_pivot = bpy.data.objects.new("EOD_Visor_Lower_Pivot", None)
    visor_pivot.parent, visor_pivot.location = helm_root, Vector((0.0, -0.025, 0.132))
    col.objects.link(visor_pivot)

    clean_helm: list[Any] = []
    for o in helm_m:
        nm = o.name.lower()
        if "visor" in nm:
            o.hide_render = o.hide_viewport = True
            continue
        BV.set_mat(o, mats["mannequin_body"] if "inner" in nm else (mats["parkerized_steel"] if ("net" in nm or "button" in nm) else mats["helmet_shell"]))
        clean_helm.append(o)

    bm = bmesh.new()
    nu, nv, rad, z_h = 32, 16, 0.165, 0.104
    grid = [[bm.verts.new((rad * math.sin(math.radians(-52.0 + 104.0 * iu / nu)), -rad * math.cos(math.radians(-52.0 + 104.0 * iu / nu)), -0.5 * z_h + z_h * iv / nv)) for iu in range(nu + 1)] for iv in range(nv + 1)]
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.019)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        r_xy = Vector((c.x, c.y, 0.0))
        radial = r_xy.normalized() if r_xy.length > 1e-5 else Vector((0.0, -1.0, 0.0))
        f.material_index = 1 if abs(n.dot(radial)) < 0.55 else 0
    visor_obj = BV.mesh_from_bm(col, "EOD_Visor_Polycarbonate", bm, [mats["visor_polycarbonate"], mats["visor_edge_green"]], visor_pivot, loc=(0.0, -0.013, -0.022), shadow=False)
    clean_helm.append(visor_obj)
    return clean_helm, visor_obj, visor_pivot


def _recess_vest_cutaway_cavity(vest_m: list[Any], suit_root: Any) -> list[Any]:
    """Save clean un-recessed vest source for Beat 3B X-ray, then recess opaque vest strictly `<= 0.068m` behind Kevlar cutaway."""
    bpy.context.view_layer.update()
    inv_suit = suit_root.matrix_world.inverted()
    xray_vest_srcs: list[Any] = []
    for o in vest_m:
        if o.type != "MESH" or o.data is None:
            continue
        # Clone pristine un-recessed outer vest mesh for Beat 3B X-ray shell (0 BVH collision with NIH lungs!)
        src_cp = o.copy()
        src_cp.data = o.data.copy()
        src_cp.name = f"{o.name}_CleanXRaySrc"
        src_cp.parent = o.parent
        src_cp.matrix_basis = o.matrix_basis.copy()
        src_cp.hide_render = src_cp.hide_viewport = True
        xray_vest_srcs.append(src_cp)

        m_to_suit = inv_suit @ o.matrix_world
        m_from_suit = m_to_suit.inverted()
        for v in o.data.vertices:
            p = m_to_suit @ v.co
            if p.x > 0.068 and abs(p.y) < 0.132 and 1.11 < p.z < 1.44:
                p.x = 0.068
                v.co = m_from_suit @ p
        o.data.update()
    return xray_vest_srcs


def _animate_suit_and_blast(
    suit_root: Any, upper_pivot: Any, pivot_z: float, arm_pivots: list[Any], buckles: list[Any],
    crouch_objs: list[Any], visor_pivot: Any, chest: dict[str, Any], vfx: dict[str, Any], mats: dict[str, Any],
) -> None:
    """Animate Beat 1A locks, -18deg blast stagger + reflexive forearm guard + knee crouch, grounded fireball rollout & Beat 2 shards."""
    nomex_glow = mats["nomex_olive"].node_tree.nodes.get("Nomex_Flash_Glow")
    kev_glow = mats["kevlar_weave"].node_tree.nodes.get("Kevlar_Stress_Glow")
    fb_str = mats["blast_fireball"].node_tree.nodes.get("Fireball_Strength")
    sh_heat = mats["shrapnel_steel"].node_tree.nodes.get("Shrapnel_Heat")
    k_frames = sorted(set(
        [1, 12, 54, 104, 294, 295, 304, 324, 372, 445, 460, 510, 511, 519, 558, 581, 624, 700, 732, 738,
         767, 860, 876, 1008, 1040, 1110, 1140, 1238, 1239, 1255, 1260, 1344, 1348, 1554, 1680, C.TOTAL_FRAMES]
        + list(range(1, 1020, 6)) + list(range(294, 460, 3)) + list(range(1040, 1346, 4))
    ))
    for f in k_frames:
        ff = float(f)
        sp, g_arm, cr_w = C.strap_lock_progress(ff), C.suit_arm_guard_factor(ff), C.suit_knee_crouch_factor(ff)
        suit_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        suit_root.keyframe_insert("rotation_euler", frame=f)
        dx_r, dz_r = C.suit_recoil_shift(ff)
        upper_pivot.location = Vector((dx_r, 0.0, pivot_z + dz_r))
        upper_pivot.rotation_euler = Euler((0.0, math.radians(C.suit_recoil_pitch_deg(ff)), 0.0), "XYZ")
        upper_pivot.keyframe_insert("location", frame=f)
        upper_pivot.keyframe_insert("rotation_euler", frame=f)
        for idx, ap in enumerate(arm_pivots):
            sy = -1.0 if idx == 0 else 1.0
            ap.rotation_euler = Euler((math.radians(sy * 12.0 * g_arm), math.radians(-68.0 * g_arm), math.radians(-sy * 24.0 * g_arm)), "XYZ")
            ap.keyframe_insert("rotation_euler", frame=f)
        for co in crouch_objs:
            sk = co.data.shape_keys.key_blocks["Impact_Crouch"]
            sk.value = float(cr_w)
            sk.keyframe_insert("value", frame=f)
        for idx, bk in enumerate(buckles):
            sy = -1.0 if idx == 0 else 1.0
            bk.location = Vector((0.215 - 0.012 * sp, sy * (0.158 - 0.008 * sp), 1.404 - pivot_z - 0.010 * sp))
            bk.keyframe_insert("location", frame=f)
        visor_pivot.rotation_euler = Euler((math.radians(C.lerp(-14.0, 0.0, sp) if f <= 104 else 0.0), 0.0, 0.0), "XYZ")
        visor_pivot.keyframe_insert("rotation_euler", frame=f)
        tf = C.thermal_flash_intensity(ff)
        det_spike = math.exp(-((ff - 304.0) / 20.0) ** 2) if 295 <= f <= 368 else 0.0
        flash_env = max(tf, 0.94 * det_spike) if 295 <= f <= 510 else 0.0
        if nomex_glow:
            nomex_glow.outputs[0].default_value = float(0.82 * flash_env)
            nomex_glow.outputs[0].keyframe_insert("default_value", frame=f)
        fr = C.blast_fireball_radius(ff)
        sc_fb, sc_ro, sc_sm, sc_du = max(0.06, fr * 0.78), max(0.10, fr * 0.88), max(0.08, fr * 0.94), max(0.12, fr * 1.18)
        vfx["fireball"].scale = (sc_fb * 1.15, sc_fb * 0.98, sc_fb * 1.06)
        vfx["fireball"].rotation_euler = Euler((0.0, 0.0, ff * 0.006), "XYZ")
        vfx["fireball"].keyframe_insert("scale", frame=f)
        vfx["fireball"].keyframe_insert("rotation_euler", frame=f)
        vfx["rollout"].scale = (sc_ro * 1.12, sc_ro * 1.08, 0.65 + 0.55 * min(1.0, fr / 3.2))
        vfx["rollout"].rotation_euler = Euler((0.0, 0.0, -ff * 0.005), "XYZ")
        vfx["rollout"].keyframe_insert("scale", frame=f)
        vfx["rollout"].keyframe_insert("rotation_euler", frame=f)
        vfx["smoke"].scale = (sc_sm * 1.08, sc_sm * 1.00, sc_sm * 1.26)
        vfx["smoke"].location = Vector((C.BOMB_POS[0], 0.0, 0.92 + 0.54 * min(1.0, fr / 3.5)))
        vfx["smoke"].keyframe_insert("scale", frame=f)
        vfx["smoke"].keyframe_insert("location", frame=f)
        vfx["dust"].scale = (sc_du * 1.14, sc_du * 1.14, 0.62 + 0.44 * min(1.0, fr / 3.0))
        vfx["dust"].keyframe_insert("scale", frame=f)
        if fb_str:
            fb_str.outputs[0].default_value = float((22.0 + 10.0 * flash_env) if (fr > 0.0 and f <= 510) else 0.0)
            fb_str.outputs[0].keyframe_insert("default_value", frame=f)
        vfx["blast_light"].data.energy = float(7200.0 * flash_env)
        vfx["blast_light"].data.keyframe_insert("energy", frame=f)
        peel_sk = chest["flap"].data.shape_keys.key_blocks["Peel_Open"]
        peel_sk.value = float(C.nomex_cutaway_peel(ff))
        peel_sk.keyframe_insert("value", frame=f)
        ks = C.kevlar_shrapnel_state(ff)
        bulge_w = C.clamp(ks["bulge_m"] / 0.032, 0.0, 1.0)
        for k_obj in chest["kevlar_plies"]:
            sk = k_obj.data.shape_keys.key_blocks["Bulge_Impact"]
            sk.value = float(bulge_w)
            sk.keyframe_insert("value", frame=f)
        if kev_glow:
            kev_glow.outputs[0].default_value = float(1.45 * bulge_w * ks["caught"])
            kev_glow.outputs[0].keyframe_insert("default_value", frame=f)
        for idx, sh in enumerate(vfx["kev_shards"]):
            off_y, off_z = (0.0, -0.040, 0.036, -0.025)[idx], (0.0, 0.026, -0.022, -0.028)[idx]
            lag = idx * 0.052 if ks["caught"] < 0.5 else 0.0
            sh.location = Vector((ks["x"] + lag, off_y, ks["z"] + off_z))
            sh.rotation_euler = Euler((ff * 0.14 * (1.0 - ks["caught"]), idx * 0.9, idx * 0.6), "XYZ")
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
    """Assemble full-body 80-lb tactical EOD-9 suit with recessed cutaway cavity, clean X-ray vest & grounded fireball."""
    suit_root = local_roots.get("suit") or bpy.data.objects.new("Hero_EOD_Suit_Root", None)
    if suit_root.name not in col.objects:
        col.objects.link(suit_root)
    suit_root.location = Vector(C.TECH_POS)
    suit_root.hide_render = suit_root.hide_viewport = False

    pivot_z = 0.86
    upper_pivot = bpy.data.objects.new("EOD_UpperBody_Recoil_Pivot", None)
    upper_pivot.parent, upper_pivot.location = suit_root, Vector((0.0, 0.0, pivot_z))
    col.objects.link(upper_pivot)

    _, vest_m = BV.import_glb_meshes(col, "tactical_armor_vest.glb", "Hero_EOD9_Vest", upper_pivot, (0.01, 0.0, 0.90 - pivot_z), (0.0, 0.0, 90.0), (1.44, 1.48, 1.12), True)
    for o in vest_m:
        BV.set_mat(o, mats["nomex_olive"])
    xray_vest_srcs = _recess_vest_cutaway_cavity(vest_m, suit_root)

    helm_m, visor_obj, visor_pivot = _configure_helmet_and_lowered_visor(col, upper_pivot, mats, z_off=-pivot_z)
    padded_objs, arm_pivots, buckles, crouch_objs, _ = AM.build_sculpted_eod9_armor(col, suit_root, mats, upper_pivot=upper_pivot, pivot_z=pivot_z)
    chest = CUT.build_chest_plate_and_cutaway(col, upper_pivot, mats, z_off=-pivot_z)
    vfx = BV.build_explosive_and_blast_vfx(col, suit_root, mats)
    _animate_suit_and_blast(suit_root, upper_pivot, pivot_z, arm_pivots, buckles, crouch_objs, visor_pivot, chest, vfx, mats)

    opaque_suit_objs = vest_m + helm_m + padded_objs + [chest["plate"], chest["cavity"], chest["bolts"], chest["brand"], chest["frame"], chest["flap"]] + chest["kevlar_plies"]
    xray_source_objs = xray_vest_srcs + [o for o in helm_m if any(k in o.name.lower() for k in ("helmet_base", "visor"))]
    print(f"[HeroSuit] Built tactical EOD-9 suit ({len(opaque_suit_objs)} parts), recessed cutaway cavity, articulated blast stagger & grounded fireball.", flush=True)
    return {
        "suit_root": suit_root, "upper_pivot": upper_pivot, "arm_pivots": arm_pivots, "mannequin_objs": [],
        "vest_objs": vest_m, "helmet_objs": helm_m, "visor_obj": visor_obj, "visor_laminate": visor_obj,
        "opaque_suit_objs": opaque_suit_objs, "xray_source_objs": xray_source_objs,
        "chest": chest, "vfx": vfx, "sparks": vfx["sparks"],
    }
