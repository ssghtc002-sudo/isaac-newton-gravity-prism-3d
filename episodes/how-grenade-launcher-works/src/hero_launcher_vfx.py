"""hero_launcher_vfx.py — Organic Vent Plumes, Multi-Shell Feathered AgX Blast, Muzzle Flash & Anchored BONK Dust (<= 335 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import grenade_contract as C
import hero_vfx_geom as VG
import studio_animation as SA


def _make_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _key_mat_val(mat: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get(node_name) if (mat is not None and mat.use_nodes) else None
    if nd is not None:
        for f, val in keys:
            nd.outputs[0].default_value = float(val)
            nd.outputs[0].keyframe_insert("default_value", frame=int(f))


def _make_point_light(col: Any, name: str, loc: tuple[float, float, float], color: tuple[float, float, float], radius: float, parent: Any = None) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, float(radius), 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location, obj.parent = Vector(loc), parent
    col.objects.link(obj)
    return obj


def _build_hp_cup_and_vent_vfx(col: Any, mats: dict[str, Any], recoil_root: Any) -> dict[str, Any]:
    """Beat 1B–2B: LOCKED 35k PSI cup flash (f=324) + 6 organic supersonic vent plumes + expanding turbulent LP gas clouds."""
    hp_flash = _make_mesh(col, "VFX_HP_CopperCup_Flash", VG.displaced_blob_bm(0.0054, 4, 0.14, 11, (1.42, 0.90, 0.90)), [mats["hp_ignition_flash"]], parent=recoil_root)
    hp_flash.location = Vector((0.0155, 0.0, 0.0))
    SA.keyframe_visibility(hp_flash, ((C.EV["firing_pin_ignite"], C.EV["cutaway_close"] - 1),), total_frames=C.TOTAL_FRAMES)
    hp_light = _make_point_light(col, "Light_HP_Cup_Flash", (0.016, -0.005, 0.0), (1.0, 0.58, 0.06), 0.008, parent=recoil_root)
    for f in sorted(set([1, 90, 91, 140, 210, 286, 360, 460, 526, 664, 792, 864, C.TOTAL_FRAMES])):
        g = C.high_pressure_cup_state(float(f))["glow"]
        sc = 0.25 + 0.80 * g
        hp_flash.scale, hp_light.data.energy = (sc, sc, sc), (2.4 * g if 111 <= f <= 863 else 0.0)
        hp_flash.keyframe_insert("scale", frame=f); hp_light.data.keyframe_insert("energy", frame=f)
    _key_mat_val(mats["hp_ignition_flash"], "HP_Flash_Strength", [(1, 0.0), (91, 3.2), (210, 7.2), (286, 8.5), (420, 7.8), (526, 6.2), (776, 3.2), (864, 0.0)])

    # 6 organic feathered supersonic vent plumes emerging from discrete machined vent holes (ZERO daisy spokes!)
    vent_jets = []
    len_var = (0.0175, 0.0205, 0.0190, 0.0210, 0.0180, 0.0195)
    for idx, (orig, dvec) in enumerate(C.vent_port_poses()):
        # Bias vent direction slightly more forward (+X) so supersonic plumes sweep cleanly into the expanding chamber
        dv = Vector((dvec[0] + 0.22, dvec[1] * 0.72, dvec[2] * 0.78)).normalized()
        rot_e = dv.to_track_quat("Z", "Y").to_euler()
        jet = _make_mesh(col, f"VFX_VentJet_{idx:02d}", VG.vent_plume_bm(len_var[idx], seed=31 + idx * 7), [mats["vent_jet_plume"]], parent=recoil_root)
        jet.location, jet.rotation_euler = Vector(orig), rot_e
        SA.keyframe_visibility(jet, ((C.EV["vent_gas_bleed"] - 12, C.EV["cutaway_close"] - 1),), total_frames=C.TOTAL_FRAMES)
        vent_jets.append((jet, 0.88 + 0.05 * (idx % 3)))

    # 4 layered billowing wispy propellant gas clouds expanding behind accelerating 40mm projectile base
    lp_specs = (
        (0.0125, 19, 0.16, (1.15, 1.0, 1.0), (0.0, 0.002)),
        (0.0140, 29, 0.42, (1.28, 1.05, 1.05), (0.001, -0.002)),
        (0.0135, 43, 0.68, (1.35, 1.02, 1.02), (-0.001, 0.003)),
        (0.0145, 59, 0.88, (1.18, 1.04, 1.04), (0.0, -0.001)),
    )
    lp_clouds = []
    for idx, sp in enumerate(lp_specs):
        cl = _make_mesh(col, f"VFX_LowPress_Gas_{idx:02d}", VG.cumulus_blob_bm(sp[0], 4, 0.30, sp[1], sp[3], jagged=False), [mats["vent_metering_gas"]], parent=recoil_root)
        SA.keyframe_visibility(cl, ((518, C.EV["cutaway_close"] - 1),), total_frames=C.TOTAL_FRAMES)
        lp_clouds.append((cl, sp))
    lp_light = _make_point_light(col, "Light_LP_Chamber_Fill", (0.045, -0.008, 0.0), (1.0, 0.56, 0.14), 0.014, parent=recoil_root)

    for f in sorted(set([1, 512, 518, 526, 540, 560, 600, 650, 664, 700, 740, 776, 792, 830, 862, 864, C.TOTAL_FRAMES])):
        vs = C.vent_bleed_low_chamber_state(float(f))
        j, fl = vs["jet_intensity"], vs["fill_frac"]
        gx_base = C.grenade_flight_spin_state(float(f))["pos"][0] - 0.025  # Rear base of advancing 40mm warhead
        cav_x0, cav_x1 = 0.029, max(0.043, gx_base)
        cav_len = max(0.014, cav_x1 - cav_x0)
        for jet, j_bias in vent_jets:
            jet.scale = (0.78 + 0.34 * j, 0.78 + 0.34 * j, max(0.06, j * j_bias))
            jet.keyframe_insert("scale", frame=f)
        for idx, (cl, sp) in enumerate(lp_clouds):
            cx = C.lerp(cav_x0 + 0.004, cav_x1 - 0.003, sp[2])
            sx = C.clamp((cav_len / 0.024) * (0.45 + 0.55 * fl), 0.38, 1.85)
            sr = 0.52 + 0.52 * fl
            cl.location = Vector((cx, sp[4][0], sp[4][1]))
            cl.scale = (sx, sr, sr)
            cl.rotation_euler = Euler((f * (0.045 + 0.012 * idx), 0.0, 0.0), "XYZ")
            cl.keyframe_insert("location", frame=f); cl.keyframe_insert("scale", frame=f); cl.keyframe_insert("rotation_euler", frame=f)
        lp_light.location = Vector((0.5 * (cav_x0 + cav_x1), -0.008, 0.0))
        lp_light.data.energy = (1.85 * max(j * 0.75, fl) if 518 <= f <= 863 else 0.0)
        lp_light.keyframe_insert("location", frame=f); lp_light.data.keyframe_insert("energy", frame=f)

    _key_mat_val(mats["vent_jet_plume"], "Vent_Jet_Strength", [(1, 0.0), (512, 0.0), (540, 6.2), (664, 5.8), (792, 5.2), (864, 0.0)])
    # Preserve Beat 3B (f=1398) internal fuze outward arrows strictly on f=1298..1467
    _key_mat_val(mats["flow_arrow_amber_cyan"], "FlowArrow_Strength", [(1, 0.0), (1298, 0.0), (1314, 4.8), (1395, 5.6), (1442, 2.4), (1467, 0.0)])
    _key_mat_val(mats["vent_metering_gas"], "Vent_Gas_Opacity", [(1, 0.0), (516, 0.0), (540, 0.28), (664, 0.36), (792, 0.40), (864, 0.0)])
    _key_mat_val(mats["vent_metering_gas"], "Vent_Gas_Strength", [(1, 0.0), (516, 0.0), (540, 1.05), (664, 1.25), (792, 1.15), (864, 0.0)])
    return {"hp_flash": hp_flash, "hp_light": hp_light, "vent_jets": [j for j, _ in vent_jets], "lp_clouds": [c for c, _ in lp_clouds]}


def _build_muzzle_thoomp_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 2C (f=954): Soft multi-shell feathered billowing gunsmoke (ZERO cellophane ring) + molten muzzle crown flash."""
    mx, my, mz = C.MUZZLE_POS
    f0 = C.EV["thoomp_launch"]
    # 6 nested billowing multi-shell gunsmoke plumes (NO hard torus ring!)
    puff_specs = (
        (0.056, 23, 0.02, 0.00, 0.00, 0.16, 0.03, 1.20),
        (0.078, 29, 0.07, 0.01, 0.01, 0.28, 0.06, 1.48),
        (0.094, 37, 0.13, -0.015, 0.02, 0.38, 0.10, 1.68),
        (0.088, 43, 0.18, 0.02, -0.015, 0.48, 0.12, 1.56),
        (0.074, 53, 0.06, -0.02, -0.01, 0.22, -0.02, 1.38),
        (0.068, 61, 0.22, 0.01, 0.025, 0.54, 0.15, 1.42),
    )
    puffs = []
    for idx, sp in enumerate(puff_specs):
        pf = _make_mesh(col, f"VFX_Muzzle_SmokePuff_{idx:02d}", VG.cumulus_blob_bm(sp[0], 4, 0.34, sp[1], (1.24, 1.02, 1.02), jagged=False), [mats["muzzle_blast_smoke"]])
        SA.keyframe_visibility(pf, ((f0, 1048),), total_frames=C.TOTAL_FRAMES)
        puffs.append((pf, sp))

    # Brief molten amber-gold propellant flash bursting out of M203 muzzle crown + warm muzzle light
    crown_flash = _make_mesh(col, "VFX_Muzzle_CrownFlash", VG.muzzle_crown_flash_bm(), [mats["muzzle_crown_flash"]])
    crown_flash.location = Vector((mx - 0.005, my, mz))
    SA.keyframe_visibility(crown_flash, ((f0, f0 + 28),), total_frames=C.TOTAL_FRAMES)
    muzzle_light = _make_point_light(col, "Light_Muzzle_Flash", (mx + 0.06, my - 0.04, mz + 0.02), (1.0, 0.52, 0.04), 0.06)

    rng, bm_e = random.Random(203), bmesh.new()
    for _ in range(32):
        ang, rad, dx = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.008, 0.078), rng.uniform(0.02, 0.26)
        ln, th = rng.uniform(0.008, 0.022), rng.uniform(0.00032, 0.00058)
        p = Vector((dx, rad * math.cos(ang), rad * math.sin(ang)))
        m = Matrix.Translation(p) @ Vector((0.36, rad * math.cos(ang), rad * math.sin(ang))).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        v_lo, v_hi = bm_e.verts.new(m @ Vector((0.0, 0.0, -0.5 * ln))), bm_e.verts.new(m @ Vector((0.0, 0.0, 0.5 * ln)))
        mid = [bm_e.verts.new(m @ Vector((th * math.cos(k * math.pi * 0.5), th * math.sin(k * math.pi * 0.5), 0.0))) for k in range(4)]
        for k in range(4):
            nk = (k + 1) % 4
            bm_e.faces.new((v_lo, mid[nk], mid[k])); bm_e.faces.new((v_hi, mid[k], mid[nk]))
    bmesh.ops.recalc_face_normals(bm_e, faces=list(bm_e.faces))
    embers = _make_mesh(col, "VFX_Muzzle_Embers", bm_e, [mats["muzzle_embers"]], smooth=False)
    embers.location = Vector((mx, my, mz))
    SA.keyframe_visibility(embers, ((f0, f0 + 36),), total_frames=C.TOTAL_FRAMES)

    for f in range(f0, 1049, 4):
        u = C.clamp((f - f0) / 110.0, 0.0, 1.0); grow = 1.0 - (1.0 - u) ** 2.0
        for idx, (pf, sp) in enumerate(puffs):
            sc = 0.28 + sp[7] * grow
            pf.scale, pf.location, pf.rotation_euler = (sc * 1.15, sc, sc), Vector((mx + sp[2] + sp[5] * u, my + sp[3], mz + sp[4] + sp[6] * u)), Euler((u * (0.8 + 0.22 * idx), 0.0, 0.0), "XYZ")
            pf.keyframe_insert("scale", frame=f); pf.keyframe_insert("location", frame=f); pf.keyframe_insert("rotation_euler", frame=f)
        if f <= f0 + 28:
            uf = C.clamp((f - f0) / 28.0, 0.0, 1.0)
            fsc = 0.55 + 0.72 * math.sin(math.pi * min(1.0, uf * 1.15))
            crown_flash.scale = (fsc * 1.12, fsc * 0.92, fsc * 0.92)
            crown_flash.keyframe_insert("scale", frame=f)
        if f <= f0 + 36:
            ue = C.clamp((f - f0) / 36.0, 0.0, 1.0)
            embers.scale, embers.location = (0.35 + 1.45 * ue, 0.35 + 1.25 * ue, 0.35 + 1.25 * ue), Vector((mx + 0.22 * ue, my, mz))
            embers.keyframe_insert("scale", frame=f); embers.keyframe_insert("location", frame=f)
    for fl_k, e_k in ((1, 0.0), (f0 - 1, 0.0), (f0 + 3, 155.0), (954, 88.0), (f0 + 28, 0.0), (C.TOTAL_FRAMES, 0.0)):
        muzzle_light.data.energy = e_k; muzzle_light.data.keyframe_insert("energy", frame=fl_k)

    _key_mat_val(mats["muzzle_crown_flash"], "Muzzle_Flash_Strength", [(1, 0.0), (f0 - 1, 0.0), (f0 + 3, 13.5), (954, 9.2), (f0 + 26, 0.0)])
    _key_mat_val(mats["muzzle_blast_smoke"], "Muzzle_Smoke_Opacity", [(1, 0.0), (f0, 0.14), (f0 + 10, 0.62), (954, 0.56), (f0 + 52, 0.32), (1048, 0.0)])
    _key_mat_val(mats["muzzle_blast_smoke"], "Muzzle_Heat_Strength", [(1, 0.0), (f0 + 2, 3.2), (954, 2.0), (f0 + 38, 0.0)])
    _key_mat_val(mats["muzzle_embers"], "Ember_Strength", [(1, 0.0), (f0, 14.5), (954, 12.8), (f0 + 36, 0.0), (C.EV["distant_sandbag_puff"] - 1, 0.0), (C.EV["distant_sandbag_puff"] + 2, 15.0), (1482, 13.5), (C.EV["close_range_dud_cut"] - 1, 10.5), (C.EV["close_range_dud_cut"], 0.0)])
    return {"puffs": [p for p, _ in puffs], "crown_flash": crown_flash, "embers": embers}


def _build_spin_arming_and_airburst_vfx(col: Any, mats: dict[str, Any], flight_root: Any) -> dict[str, Any]:
    """Beat 3B: Coaxial 3D helical spin arrow + nose ogive streamlines (f=1398) + multi-shell feathered AgX detonation (f=1482)."""
    spin_arcs = _make_mesh(col, "VFX_SpinArming_ExteriorArcs", VG.spin_ribbon_arrow_bm(), [mats["spin_arming_glow"]], parent=flight_root, smooth=True)
    SA.keyframe_visibility(spin_arcs, ((1265, 1465),), total_frames=C.TOTAL_FRAMES)
    for f in range(1265, 1466, 6):
        spin_arcs.rotation_euler = Euler((0.12 * math.sin((f - 1265) * 0.24), 0.0, 0.0), "XYZ")
        spin_arcs.keyframe_insert("rotation_euler", frame=f)
    _key_mat_val(mats["spin_arming_glow"], "Spin_Glow_Strength", [(1, 0.0), (1265, 0.0), (C.EV["safety_weights_fling"] + 8, 3.4), (C.EV["arming_click_15m"], 4.2), (1440, 2.2), (1466, 0.0)])

    streamlines = _make_mesh(col, "VFX_Grenade_AeroStreamlines", VG.aero_streamlines_bm(), [mats["aero_streamlines"]], parent=flight_root, smooth=True)
    SA.keyframe_visibility(streamlines, ((1265, 1465),), total_frames=C.TOTAL_FRAMES)
    _key_mat_val(mats["aero_streamlines"], "Aero_Stream_Strength", [(1, 0.0), (1265, 0.0), (1300, 0.30), (1398, 0.34), (1455, 0.0)])

    f_det, f_end = C.EV["distant_sandbag_puff"], C.EV["close_range_dud_cut"] - 1
    det_origin = Vector((22.05, 0.0, 0.85))
    # 3 dense high-opacity molten amber-gold core shells filling explosion center (ZERO grass showing through!)
    core_specs = (
        ("Core_00", 0.76, 17, (1.12, 1.04, 1.24), (0.00, 0.00, 0.16), (0.00, 0.00, 0.46), 0.45),
        ("Core_01", 0.64, 29, (1.06, 1.00, 1.38), (-0.22, -0.06, 0.34), (-0.42, -0.10, 0.96), 0.68),
        ("Core_02", 0.58, 37, (1.08, 1.02, 1.30), (0.24, 0.05, 0.28), (0.48, 0.08, 0.82), 0.60),
    )
    core_shells = [_make_mesh(col, f"VFX_Airburst_{sp[0]}", VG.cumulus_blob_bm(sp[1], 4, 0.30, sp[2], sp[3], jagged=True, flame_stretch=sp[6]), [mats["airburst_fireball_core"]]) for sp in core_specs]
    # 6 asymmetric upward-leaping flame tongue & dark-soot mantle shells (breaks round spherical silhouette!)
    mantle_specs = (
        ("FireballCore",    0.92, 41, (1.10, 1.04, 1.22), (0.00, 0.00, 0.14), (0.00, 0.00, 0.46), 0.46, 0.55),
        ("FireballCrownL",  0.74, 67, (0.96, 0.94, 1.56), (-0.26, 0.06, 0.52), (-0.54, 0.10, 1.58), 0.46, 0.88),
        ("FireballCrownR",  0.66, 73, (0.92, 0.92, 1.48), (0.30, 0.04, 0.44), (0.64, 0.08, 1.36), 0.44, 0.84),
        ("FireballTongue",  0.68, 79, (1.14, 1.00, 1.28), (-0.36, -0.08, 0.26), (-0.72, -0.12, 0.92), 0.43, 0.72),
        ("FireballFlank",   0.64, 103, (1.16, 1.02, 1.18), (0.34, -0.06, 0.22), (0.68, -0.10, 0.76), 0.41, 0.62),
        ("FireballBase",    0.84, 117, (1.36, 1.24, 0.76), (0.00, -0.04, -0.18), (0.04, -0.06, -0.04), 0.45, 0.25),
    )
    mantle_shells = [_make_mesh(col, f"VFX_Airburst_{sp[0]}", VG.cumulus_blob_bm(sp[1], 4, 0.36, sp[2], sp[3], jagged=True, flame_stretch=sp[7]), [mats["airburst_fireball"]]) for sp in mantle_specs]
    # 9 dense dark-charcoal/earth-brown HE soot billows: 2 backing center core (zero grass leak!) + 7 rising soot crown
    smoke_specs = (
        (1.08, 47, (0.00, 0.55, 0.42), (0.04, 0.72, 0.84)), (0.98, 51, (-0.42, 0.50, 0.58), (-0.74, 0.68, 1.18)),
        (1.02, 53, (-0.78, 0.42, 0.96), (-1.38, 0.68, 2.02)), (1.06, 61, (0.82, 0.48, 0.98), (1.38, 0.74, 2.12)),
        (1.22, 73, (-0.08, 0.52, 1.38), (-0.18, 0.82, 2.98)), (0.96, 89, (0.48, 0.64, 1.32), (0.86, 0.96, 2.74)),
        (0.92, 97, (0.62, 0.36, 0.68), (1.02, 0.58, 1.56)), (0.88, 109, (-1.04, 0.12, 0.42), (-1.56, 0.22, 1.06)),
        (0.86, 127, (0.92, 0.16, 0.36), (1.40, 0.30, 0.98)),
    )
    smoke_lobes = [_make_mesh(col, f"VFX_Airburst_SmokeLobe_{i:02d}", VG.cumulus_blob_bm(sp[0], 4, 0.38, sp[1], (1.14, 1.04, 1.18), jagged=True, flame_stretch=0.35), [mats["airburst_smoke_plume"]]) for i, sp in enumerate(smoke_specs)]
    dust_skirt = _make_mesh(col, "VFX_Airburst_DustShockRing", VG.dust_skirt_bm(), [mats["mach_shockwave"]])
    fb_light = _make_point_light(col, "Light_Airburst_22m_Flash", tuple(det_origin + Vector((-0.6, -0.7, 0.65))), (1.0, 0.44, 0.04), 0.75)
    molten_sparks = _make_mesh(col, "VFX_Airburst_MoltenSparks", VG.molten_sparks_bm(84, 409), [mats["muzzle_embers"]], smooth=True)
    for obj in (*core_shells, *mantle_shells, dust_skirt, molten_sparks, *smoke_lobes):
        SA.keyframe_visibility(obj, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)

    for f in range(f_det, f_end + 1, 2):
        r = max(0.30, C.close_range_dud_and_sandbag_state(float(f))["sandbag_puff_r"])
        u = C.clamp((f - f_det) / max(1.0, float(f_end - f_det)), 0.0, 1.0)
        for idx, (sh, sp) in enumerate(zip(core_shells, core_specs)):
            sc = r * 0.36
            sh.scale, sh.location, sh.rotation_euler = (sc, sc, sc * 1.10), det_origin + Vector(C.lerp3(sp[4], sp[5], u)), Euler((0.0, 0.0, u * (0.5 - 0.35 * idx)), "XYZ")
            sh.keyframe_insert("scale", frame=f); sh.keyframe_insert("location", frame=f); sh.keyframe_insert("rotation_euler", frame=f)
        for idx, (sh, sp) in enumerate(zip(mantle_shells, mantle_specs)):
            sc = r * sp[6]
            sh.scale, sh.location, sh.rotation_euler = (sc, sc, sc * 1.12), det_origin + Vector(C.lerp3(sp[4], sp[5], u)), Euler((0.0, 0.0, u * (0.50 if idx % 2 == 0 else -0.45)), "XYZ")
            sh.keyframe_insert("scale", frame=f); sh.keyframe_insert("location", frame=f); sh.keyframe_insert("rotation_euler", frame=f)
        for lobe, sp in zip(smoke_lobes, smoke_specs):
            lsc = 0.72 + 0.92 * pow(max(0.0, u), 0.66)
            lobe.scale, lobe.location = (lsc, lsc, lsc * 1.12), det_origin + Vector(C.lerp3(sp[2], sp[3], u))
            lobe.keyframe_insert("scale", frame=f); lobe.keyframe_insert("location", frame=f)
        sw_xy, sw_z = 1.32 + 2.30 * pow(max(0.0, u), 0.68), 0.96 + 0.38 * pow(max(0.0, u), 0.65)
        dust_skirt.scale, dust_skirt.location = (sw_xy, sw_xy, sw_z), Vector((det_origin.x, 0.0, 0.02))
        sp_sc = 0.46 + 1.46 * pow(max(0.0, u), 0.65)
        molten_sparks.scale, molten_sparks.location = (sp_sc, sp_sc, sp_sc), det_origin + Vector((0.0, 0.0, 0.20 * u))
        for o in (dust_skirt, molten_sparks):
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("location", frame=f)
        fb_light.data.energy = 3200.0 * (1.0 - 0.45 * u); fb_light.data.keyframe_insert("energy", frame=f)
    for f0l in (1, f_det - 1, f_end + 1):
        fb_light.data.energy = 0.0; fb_light.data.keyframe_insert("energy", frame=f0l)

    _key_mat_val(mats["airburst_fireball_core"], "Fireball_Core_Strength", [(1, 0.0), (f_det - 1, 0.0), (f_det + 3, 14.5), (1482, 13.5), (f_end, 10.5), (f_end + 1, 0.0)])
    _key_mat_val(mats["airburst_fireball"], "Fireball_Strength", [(1, 0.0), (f_det - 1, 0.0), (f_det + 3, 13.5), (1482, 12.2), (f_end, 9.8), (f_end + 1, 0.0)])
    _key_mat_val(mats["airburst_smoke_plume"], "Airburst_Smoke_Opacity", [(1, 0.0), (f_det - 1, 0.0), (f_det + 4, 0.95), (f_end, 0.92), (f_end + 1, 0.0)])
    _key_mat_val(mats["mach_shockwave"], "Shockwave_Opacity", [(1, 0.0), (f_det - 1, 0.0), (f_det + 3, 0.86), (1482, 0.82), (f_end, 0.62), (f_end + 1, 0.0)])

    rng, shards = random.Random(406), []
    for idx in range(38):
        is_dirt = idx >= 16
        if not is_dirt:
            bm_sh = bmesh.new()
            sx, sy, sz = rng.uniform(0.026, 0.062), rng.uniform(0.016, 0.036), rng.uniform(0.008, 0.020)
            bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
            for v in bm_sh.verts:
                v.co += Vector((rng.uniform(-0.26, 0.26) * sx, rng.uniform(-0.26, 0.26) * sy, rng.uniform(-0.26, 0.26) * sz))
            for face in bm_sh.faces: face.material_index = 0
            for bface in bmesh.ops.bevel(bm_sh, geom=list(bm_sh.edges), offset=0.0022, segments=1, affect="EDGES").get("faces", []):
                bface.material_index = 1
            sh_mats, sm = [mats["anodized_steel"], mats["shrapnel_hot_rim"]], False
        else:
            sx, sy, sz = rng.uniform(0.09, 0.20), rng.uniform(0.08, 0.17), rng.uniform(0.07, 0.15)
            bm_sh, sh_mats, sm = VG.mud_clod_bm(sx, sy, sz, seed=900 + idx), [mats["mud_clod"]], True
        sh_obj = _make_mesh(col, f"VFX_BlastChunk_{idx:02d}", bm_sh, sh_mats, smooth=sm)
        SA.keyframe_visibility(sh_obj, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)
        az, el = rng.uniform(-math.pi, math.pi), rng.uniform(0.35, 1.32) if is_dirt else rng.uniform(0.16, 1.15)
        spd = rng.uniform(7.5, 13.5) if is_dirt else rng.uniform(9.5, 16.5)
        d0 = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el) * 0.58, math.sin(el)))
        vel, spin_v = d0 * spd, Vector((rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-14, 14)))
        for f in (f_det, (f_det + f_end) // 2, f_end):
            dt = (f - f_det) / float(C.FPS)
            sh_obj.location = det_origin + d0 * 0.65 + vel * dt + Vector((0.0, 0.0, -4.9 * dt * dt))
            sh_obj.rotation_euler = Euler((spin_v.x * dt, spin_v.y * dt, spin_v.z * dt), "XYZ")
            sh_obj.keyframe_insert("location", frame=f); sh_obj.keyframe_insert("rotation_euler", frame=f)
        shards.append(sh_obj)
    return {"spin_arcs": spin_arcs, "streamlines": streamlines, "fireball": mantle_shells[0], "crown": mantle_shells[1], "mach_ring": dust_skirt, "smoke_plume": smoke_lobes, "sparks": molten_sparks, "shards": shards}


def _animate_plywood_5m_and_dud_dust(col: Any, mats: dict[str, Any], env_info: dict[str, Any]) -> dict[str, Any]:
    ply_root, ply_board, ply_dent = env_info["plywood_5m_root"], env_info["plywood_5m_board"], env_info.get("plywood_5m_dent")
    f_bonk = C.EV["plywood_bonk_dud"]
    for obj in [ply_root] + list(ply_root.children_recursive):
        win = (1495, f_bonk - 1) if obj.name == "Env_Plywood_5m_IntactPatch" else (f_bonk if obj is ply_dent else 1495, C.TOTAL_FRAMES)
        SA.keyframe_visibility(obj, (win,), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set([1, 1495, f_bonk - 1] + list(range(f_bonk, C.TOTAL_FRAMES + 1, 2)) + [C.TOTAL_FRAMES])):
        ply_board.rotation_euler = Euler((0.0, math.radians(C.close_range_dud_and_sandbag_state(float(f))["plywood_tilt_deg"]), 0.0), "XYZ")
        ply_board.keyframe_insert("rotation_euler", frame=f)

    # Wood-dust puff anchored tightly directly onto the crushed impact dent face (`X=4.96 -> 4.90, Z=1.32`)
    bonk_puff = _make_mesh(col, "VFX_Dud_BonkDustPuff", VG.cumulus_blob_bm(0.088, 4, 0.28, 71, (0.85, 1.15, 1.15), jagged=False), [mats["dud_dust_puff"]])
    bonk_puff.location = Vector((C.PLYWOOD_5M_POS[0] - 0.04, 0.0, 1.32))
    SA.keyframe_visibility(bonk_puff, ((f_bonk, f_bonk + 68),), total_frames=C.TOTAL_FRAMES)

    chips = _make_mesh(col, "VFX_Dud_SawdustChips", VG.wood_splinters_bm(42, 505), [mats["plywood_splinter"]], smooth=False)
    chips.location = Vector((C.PLYWOOD_5M_POS[0] - 0.02, 0.0, 1.32))
    SA.keyframe_visibility(chips, ((f_bonk, f_bonk + 54),), total_frames=C.TOTAL_FRAMES)

    f_gnd = f_bonk + 46
    gnd_puff = _make_mesh(col, "VFX_Dud_GroundBounceDust", VG.cumulus_blob_bm(0.11, 3, 0.26, 83, (1.0, 1.0, 0.72), jagged=False), [mats["dud_dust_puff"]])
    gnd_puff.location = Vector((C.close_range_dud_and_sandbag_state(float(f_gnd))["dud_grenade"]["pos"][0], 0.0, 0.10))
    SA.keyframe_visibility(gnd_puff, ((f_gnd, min(C.TOTAL_FRAMES, f_gnd + 55)),), total_frames=C.TOTAL_FRAMES)

    for f in range(f_bonk, f_bonk + 69, 4):
        u = C.clamp((f - f_bonk) / 68.0, 0.0, 1.0); sc = 0.42 + 1.02 * (1.0 - (1.0 - u) ** 2.0)
        bonk_puff.scale = (sc * 0.65, sc, sc)
        bonk_puff.location = Vector((C.PLYWOOD_5M_POS[0] - 0.035 - 0.055 * u, 0.015 * u, 1.32 + 0.032 * u))
        bonk_puff.keyframe_insert("scale", frame=f); bonk_puff.keyframe_insert("location", frame=f)
        if f <= f_bonk + 54:
            uc = C.clamp((f - f_bonk) / 54.0, 0.0, 1.0)
            chips.scale = (0.58 + 1.05 * uc, 0.58 + 1.08 * uc, 0.58 + 1.05 * uc)
            chips.location = Vector((C.PLYWOOD_5M_POS[0] - 0.02 - 0.18 * uc, 0.0, 1.32 - 0.14 * uc * uc))
            chips.keyframe_insert("scale", frame=f); chips.keyframe_insert("location", frame=f)
    for f in range(f_gnd, min(C.TOTAL_FRAMES, f_gnd + 55) + 1, 4):
        u = C.clamp((f - f_gnd) / 55.0, 0.0, 1.0)
        gnd_puff.scale = (0.24 + 1.30 * u, 0.24 + 1.30 * u, (0.24 + 1.30 * u) * 0.65); gnd_puff.keyframe_insert("scale", frame=f)

    _key_mat_val(mats["dud_dust_puff"], "Dud_Dust_Opacity", [(1, 0.0), (f_bonk - 1, 0.0), (f_bonk + 4, 0.44), (f_bonk + 34, 0.30), (f_gnd + 4, 0.32), (min(C.TOTAL_FRAMES, f_gnd + 52), 0.0)])
    return {"bonk_puff": bonk_puff, "chips": chips, "ground_puff": gnd_puff}


def build_launcher_vfx(col: Any, mats: dict[str, Any], m203_info: dict[str, Any], grenade_info: dict[str, Any], env_info: dict[str, Any]) -> dict[str, Any]:
    hp_vent = _build_hp_cup_and_vent_vfx(col, mats, m203_info["recoil_root"])
    muzzle = _build_muzzle_thoomp_vfx(col, mats)
    airburst = _build_spin_arming_and_airburst_vfx(col, mats, grenade_info["flight_root"])
    dud = _animate_plywood_5m_and_dud_dust(col, mats, env_info)
    print("[Hero VFX] Built organic vent plumes + multi-shell feathered AgX fireball/core/smoke + crown muzzle flash + coaxial 3D helical spin arrow + anchored dent dust.", flush=True)
    return {"hp_vent": hp_vent, "muzzle": muzzle, "airburst": airburst, "dud": dud}
