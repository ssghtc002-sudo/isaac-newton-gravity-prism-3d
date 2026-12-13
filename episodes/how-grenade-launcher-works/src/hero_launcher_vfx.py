"""hero_launcher_vfx.py — 3D Vent-Flow Arrows, Emerald-Cyan LP Swirl, Massive 22m Detonation & 5m BONK Dust (<= 350 lines)."""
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
    """Beat 1B–2B: Rich amber-gold 35k PSI cup flash (peak 8.5) + 6 contained vent arrows + deep LP swirl (peak 1.8)."""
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

    vent_jets, flow_arrows = [], []
    for idx, (orig, dvec) in enumerate(C.vent_port_poses()):
        bm_j = bmesh.new()
        n_ring, n_ax, length, rings = 16, 8, 0.0148, []
        for iz in range(n_ax + 1):
            u = iz / float(n_ax)
            rad = C.lerp(0.00055, 0.0016, pow(u, 0.78))
            rings.append([bm_j.verts.new((rad * (1.0 + 0.12 * u * math.sin(6.0 * math.pi * k / n_ring + idx * 1.4 + u * 6.0)) * math.cos(2.0 * math.pi * k / n_ring), rad * (1.0 + 0.12 * u * math.sin(6.0 * math.pi * k / n_ring + idx * 1.4 + u * 6.0)) * math.sin(2.0 * math.pi * k / n_ring), u * length)) for k in range(n_ring)])
        for iz in range(n_ax):
            for k in range(n_ring):
                nk = (k + 1) % n_ring
                bm_j.faces.new((rings[iz][k], rings[iz + 1][k], rings[iz + 1][nk], rings[iz][nk]))
        bmesh.ops.recalc_face_normals(bm_j, faces=list(bm_j.faces))
        rot_e = Vector(dvec).to_track_quat("Z", "Y").to_euler()
        jet = _make_mesh(col, f"VFX_VentJet_{idx:02d}", bm_j, [mats["vent_jet_plume"]], parent=recoil_root)
        jet.location, jet.rotation_euler = Vector(orig), rot_e
        SA.keyframe_visibility(jet, ((C.EV["vent_gas_bleed"] - 14, C.EV["cutaway_close"] - 1),), total_frames=C.TOTAL_FRAMES)
        vent_jets.append(jet)

        arr = _make_mesh(col, f"VFX_VentFlowArrow_{idx:02d}", VG.vent_arrow_bm(), [mats["flow_arrow_amber_cyan"]], parent=recoil_root)
        arr.location, arr.rotation_euler = Vector(orig), rot_e
        SA.keyframe_visibility(arr, ((518, 862),), total_frames=C.TOTAL_FRAMES)
        flow_arrows.append((arr, Vector(orig), Vector(dvec)))

    lp_swirl = _make_mesh(col, "VFX_LowPress_Swirl", VG.displaced_torus_x_bm(0.0124, 0.0042, 32, 14, 0.22, 19, 2.05), [mats["vent_metering_gas"]], parent=recoil_root)
    lp_swirl.location = Vector((0.0355, 0.0, 0.0))
    SA.keyframe_visibility(lp_swirl, ((520, C.EV["cutaway_close"] - 1),), total_frames=C.TOTAL_FRAMES)

    for f in sorted(set([1, 512, 520, 526, 540, 560, 600, 640, 664, 710, 750, 776, 792, 830, 862, C.TOTAL_FRAMES])):
        vs = C.vent_bleed_low_chamber_state(float(f))
        j, fl = vs["jet_intensity"], vs["fill_frac"]
        for jet in vent_jets:
            jet.scale = (0.85 + 0.15 * j, 0.85 + 0.15 * j, max(0.05, j)); jet.keyframe_insert("scale", frame=f)
        pulse = 0.5 + 0.5 * math.sin((f - 520) * 0.16)
        for arr, orig_v, dir_v in flow_arrows:
            arr.location = orig_v + dir_v * (0.0006 + 0.0016 * pulse * max(0.25, j))
            arr.scale = (0.85 + 0.15 * j, 0.85 + 0.15 * j, max(0.15, 0.50 + 0.50 * j))
            arr.keyframe_insert("location", frame=f); arr.keyframe_insert("scale", frame=f)
        lp_swirl.scale = (0.48 + 0.56 * fl, 0.54 + 0.48 * fl, 0.54 + 0.48 * fl)
        lp_swirl.rotation_euler = Euler((f * 0.055, 0.0, 0.0), "XYZ")
        lp_swirl.keyframe_insert("scale", frame=f); lp_swirl.keyframe_insert("rotation_euler", frame=f)

    _key_mat_val(mats["vent_jet_plume"], "Vent_Jet_Strength", [(1, 0.0), (512, 0.0), (540, 9.5), (664, 8.2), (792, 6.8), (864, 0.0)])
    _key_mat_val(mats["flow_arrow_amber_cyan"], "FlowArrow_Strength", [(1, 0.0), (516, 0.0), (532, 5.2), (664, 4.6), (792, 3.8), (863, 0.0), (1298, 0.0), (1314, 4.8), (1395, 5.6), (1442, 2.4), (1467, 0.0)])
    _key_mat_val(mats["vent_metering_gas"], "Vent_Gas_Opacity", [(1, 0.0), (516, 0.0), (540, 0.15), (664, 0.20), (792, 0.22), (864, 0.0)])
    _key_mat_val(mats["vent_metering_gas"], "Vent_Gas_Strength", [(1, 0.0), (516, 0.0), (540, 1.45), (664, 1.80), (792, 1.65), (864, 0.0)])
    return {"hp_flash": hp_flash, "hp_light": hp_light, "vent_jets": vent_jets, "flow_arrows": [a for a, _, _ in flow_arrows], "lp_clouds": [lp_swirl]}


def _build_muzzle_thoomp_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    mx, my, mz = C.MUZZLE_POS
    f0 = C.EV["thoomp_launch"]
    puff_specs = ((0.068, 23, 0.03, 0.00, 0.00, 0.22, 0.04, 1.35), (0.092, 29, 0.09, 0.01, 0.01, 0.34, 0.08, 1.65), (0.108, 37, 0.16, -0.01, 0.02, 0.44, 0.11, 1.85), (0.082, 43, 0.22, 0.015, -0.01, 0.56, 0.14, 1.55))
    puffs = []
    for idx, sp in enumerate(puff_specs):
        pf = _make_mesh(col, f"VFX_Muzzle_SmokePuff_{idx:02d}", VG.displaced_blob_bm(sp[0], 4, 0.28, sp[1], (1.22, 1.0, 1.0)), [mats["muzzle_blast_smoke"]])
        SA.keyframe_visibility(pf, ((f0, 1048),), total_frames=C.TOTAL_FRAMES)
        puffs.append((pf, sp))
    ring = _make_mesh(col, "VFX_Muzzle_VortexRing", VG.displaced_torus_x_bm(0.072, 0.028, 32, 14, 0.22, 51, 1.10), [mats["muzzle_blast_smoke"]])
    SA.keyframe_visibility(ring, ((f0, 1048),), total_frames=C.TOTAL_FRAMES)

    rng, bm_e = random.Random(203), bmesh.new()
    for _ in range(28):
        ang, rad, dx = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.012, 0.088), rng.uniform(0.03, 0.28)
        ln, th = rng.uniform(0.006, 0.014), rng.uniform(0.00042, 0.00072)
        p = Vector((dx, rad * math.cos(ang), rad * math.sin(ang)))
        m = Matrix.Translation(p) @ Vector((0.32, rad * math.cos(ang), rad * math.sin(ang))).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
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
            sc = 0.26 + sp[7] * grow
            pf.scale, pf.location, pf.rotation_euler = (sc * 1.15, sc, sc), Vector((mx + sp[2] + sp[5] * u, my + sp[3], mz + sp[4] + sp[6] * u)), Euler((u * (0.9 + 0.25 * idx), 0.0, 0.0), "XYZ")
            pf.keyframe_insert("scale", frame=f); pf.keyframe_insert("location", frame=f); pf.keyframe_insert("rotation_euler", frame=f)
        ring.scale, ring.location, ring.rotation_euler = (0.55 + 0.9 * u, 0.45 + 2.1 * grow, 0.45 + 2.1 * grow), Vector((mx + 0.05 + 0.46 * u, my, mz + 0.07 * u)), Euler((u * 1.4, 0.0, 0.0), "XYZ")
        ring.keyframe_insert("scale", frame=f); ring.keyframe_insert("location", frame=f); ring.keyframe_insert("rotation_euler", frame=f)
        if f <= f0 + 36:
            ue = C.clamp((f - f0) / 36.0, 0.0, 1.0)
            embers.scale, embers.location = (0.35 + 1.55 * ue, 0.35 + 1.35 * ue, 0.35 + 1.35 * ue), Vector((mx + 0.24 * ue, my, mz))
            embers.keyframe_insert("scale", frame=f); embers.keyframe_insert("location", frame=f)

    _key_mat_val(mats["muzzle_blast_smoke"], "Muzzle_Smoke_Opacity", [(1, 0.0), (f0, 0.08), (f0 + 10, 0.58), (f0 + 22, 0.52), (f0 + 52, 0.30), (1048, 0.0)])
    _key_mat_val(mats["muzzle_blast_smoke"], "Muzzle_Heat_Strength", [(1, 0.0), (f0 + 2, 3.8), (f0 + 19, 1.8), (f0 + 42, 0.0)])
    _key_mat_val(mats["muzzle_embers"], "Ember_Strength", [(1, 0.0), (f0, 14.5), (f0 + 19, 12.5), (f0 + 36, 0.0), (C.EV["distant_sandbag_puff"] - 1, 0.0), (C.EV["distant_sandbag_puff"] + 2, 14.0), (1482, 12.0), (C.EV["close_range_dud_cut"] - 1, 9.5), (C.EV["close_range_dud_cut"], 0.0)])
    return {"puffs": [p for p, _ in puffs], "ring": ring, "embers": embers}


def _build_spin_arming_and_airburst_vfx(col: Any, mats: dict[str, Any], flight_root: Any) -> dict[str, Any]:
    """Beat 3B: 18deg tilted 3/4 spin arrow + 4 jagged subdiv=5 fireball lobes + dark smoke crown + wide khaki dust skirt + 64 varied sparks."""
    spin_arcs = _make_mesh(col, "VFX_SpinArming_ExteriorArcs", VG.spin_ribbon_arrow_bm(), [mats["spin_arming_glow"]], parent=flight_root, smooth=False)
    SA.keyframe_visibility(spin_arcs, ((1265, 1465),), total_frames=C.TOTAL_FRAMES)
    for f in range(1265, 1466, 6):
        spin_arcs.rotation_euler = Euler((0.08 * math.sin((f - 1265) * 0.22), 0.0, 0.0), "XYZ")
        spin_arcs.keyframe_insert("rotation_euler", frame=f)
    _key_mat_val(mats["spin_arming_glow"], "Spin_Glow_Strength", [(1, 0.0), (1265, 0.0), (C.EV["safety_weights_fling"] + 8, 3.6), (C.EV["arming_click_15m"], 4.4), (1440, 2.2), (1466, 0.0)])

    f_det, f_end = C.EV["distant_sandbag_puff"], C.EV["close_range_dud_cut"] - 1
    det_origin = Vector((22.05, 0.0, 0.85))
    fb_core = _make_mesh(col, "VFX_Airburst_FireballCore", VG.cumulus_blob_bm(0.84, 5, 0.56, 41, (1.08, 1.02, 1.06), jagged=True), [mats["airburst_fireball"]])
    fb_crown = _make_mesh(col, "VFX_Airburst_FireballCrown", VG.cumulus_blob_bm(0.72, 5, 0.58, 67, (1.12, 1.04, 1.16), jagged=True), [mats["airburst_fireball"]])
    fb_tongue = _make_mesh(col, "VFX_Airburst_FireballTongue", VG.cumulus_blob_bm(0.64, 5, 0.54, 79, (1.16, 0.98, 1.08), jagged=True), [mats["airburst_fireball"]])
    fb_flank = _make_mesh(col, "VFX_Airburst_FireballFlank", VG.cumulus_blob_bm(0.58, 5, 0.55, 103, (1.10, 1.02, 1.04), jagged=True), [mats["airburst_fireball"]])
    # Dense dark charcoal smoke crown wrapping visibly behind (+Y) and above (+Z) fireball upper shoulders (ZERO sky curtain)
    smoke_specs = (
        (0.92, 53, (-0.72, 0.42, 0.88), (-1.18, 0.65, 1.72)), (0.98, 61, (0.74, 0.48, 0.92), (1.18, 0.72, 1.84)),
        (1.08, 73, (0.04, 0.52, 1.24), (0.12, 0.78, 2.48)), (0.86, 89, (-0.42, 0.68, 1.10), (-0.72, 0.98, 2.18)),
        (0.84, 97, (0.52, 0.36, 0.68), (0.88, 0.58, 1.44)),
    )
    smoke_lobes = [_make_mesh(col, f"VFX_Airburst_SmokeLobe_{i:02d}", VG.cumulus_blob_bm(sp[0], 4, 0.42, sp[1], (1.12, 1.04, 1.06), jagged=False), [mats["airburst_smoke_plume"]]) for i, sp in enumerate(smoke_specs)]
    dust_skirt = _make_mesh(col, "VFX_Airburst_DustShockRing", VG.dust_skirt_bm(), [mats["mach_shockwave"]])
    fb_light = _make_point_light(col, "Light_Airburst_22m_Flash", tuple(det_origin + Vector((-0.5, -0.6, 0.55))), (1.0, 0.44, 0.04), 0.70)
    molten_sparks = _make_mesh(col, "VFX_Airburst_MoltenSparks", VG.molten_sparks_bm(64, 409), [mats["muzzle_embers"]], smooth=False)
    for obj in (fb_core, fb_crown, fb_tongue, fb_flank, dust_skirt, molten_sparks, *smoke_lobes):
        SA.keyframe_visibility(obj, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)

    for f in range(f_det, f_end + 1, 2):
        r = max(0.30, C.close_range_dud_and_sandbag_state(float(f))["sandbag_puff_r"])
        u = C.clamp((f - f_det) / max(1.0, float(f_end - f_det)), 0.0, 1.0)
        fb_core.scale, fb_core.location, fb_core.rotation_euler = (r * 0.42, r * 0.42, r * 0.46), det_origin + Vector((0.0, 0.0, 0.32 * u)), Euler((0.0, 0.0, u * 0.75), "XYZ")
        fb_crown.scale, fb_crown.location, fb_crown.rotation_euler = (r * 0.43, r * 0.42, r * 0.48), det_origin + Vector((0.14 * u, 0.08, 0.34 + 0.86 * u)), Euler((0.0, 0.0, -u * 0.65), "XYZ")
        fb_tongue.scale, fb_tongue.location = (r * 0.40, r * 0.38, r * 0.42), det_origin + Vector((-0.30 * u, -0.10, 0.22 + 0.52 * u))
        fb_flank.scale, fb_flank.location = (r * 0.38, r * 0.36, r * 0.40), det_origin + Vector((0.32 * u, -0.08, 0.18 + 0.42 * u))
        for lobe, sp in zip(smoke_lobes, smoke_specs):
            lsc = 0.64 + 0.82 * pow(u, 0.68)
            lobe.scale, lobe.location = (lsc, lsc, lsc * 1.05), det_origin + Vector(C.lerp3(sp[2], sp[3], u))
            lobe.keyframe_insert("scale", frame=f); lobe.keyframe_insert("location", frame=f)
        # Wide ground-hugging radial khaki dust skirt (r ~ 1.6x-2.3x fireball radius, h ~ 0.34-0.44m)
        sw_xy, sw_z = 1.25 + 2.15 * pow(u, 0.68), 1.02 + 0.42 * pow(u, 0.65)
        dust_skirt.scale, dust_skirt.location = (sw_xy, sw_xy, sw_z), Vector((det_origin.x, 0.0, 0.02))
        sp_sc = 0.48 + 1.42 * pow(u, 0.65)
        molten_sparks.scale, molten_sparks.location = (sp_sc, sp_sc, sp_sc), det_origin + Vector((0.0, 0.0, 0.18 * u))
        for o in (fb_core, fb_crown, fb_tongue, fb_flank, dust_skirt, molten_sparks):
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("location", frame=f)
        fb_core.keyframe_insert("rotation_euler", frame=f); fb_crown.keyframe_insert("rotation_euler", frame=f)
        fb_light.data.energy = 2600.0 * (1.0 - 0.48 * u); fb_light.data.keyframe_insert("energy", frame=f)
    for f0l in (1, f_det - 1, f_end + 1):
        fb_light.data.energy = 0.0; fb_light.data.keyframe_insert("energy", frame=f0l)

    _key_mat_val(mats["airburst_fireball"], "Fireball_Strength", [(1, 0.0), (f_det - 1, 0.0), (f_det + 3, 12.6), (1482, 11.2), (f_end, 8.6), (f_end + 1, 0.0)])
    _key_mat_val(mats["airburst_smoke_plume"], "Airburst_Smoke_Opacity", [(1, 0.0), (f_det - 1, 0.0), (f_det + 4, 0.94), (f_end, 0.90), (f_end + 1, 0.0)])
    _key_mat_val(mats["mach_shockwave"], "Shockwave_Opacity", [(1, 0.0), (f_det - 1, 0.0), (f_det + 3, 0.82), (1482, 0.78), (f_end, 0.58), (f_end + 1, 0.0)])

    rng, shards = random.Random(406), []
    for idx in range(42):
        is_dirt = idx >= 18
        if not is_dirt:
            bm_sh = bmesh.new()
            sx, sy, sz = rng.uniform(0.030, 0.068), rng.uniform(0.018, 0.040), rng.uniform(0.010, 0.022)
            bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
            for v in bm_sh.verts:
                v.co += Vector((rng.uniform(-0.26, 0.26) * sx, rng.uniform(-0.26, 0.26) * sy, rng.uniform(-0.26, 0.26) * sz))
            for face in bm_sh.faces: face.material_index = 0
            for bface in bmesh.ops.bevel(bm_sh, geom=list(bm_sh.edges), offset=0.0024, segments=1, affect="EDGES").get("faces", []):
                bface.material_index = 1
            sh_mats = [mats["anodized_steel"], mats["shrapnel_hot_rim"]]
        else:
            # Irregular dark muddy brown-black soil/rock clods (ZERO bright cream rectangular post-it wafers!)
            sx, sy, sz = rng.uniform(0.11, 0.24), rng.uniform(0.09, 0.20), rng.uniform(0.08, 0.18)
            bm_sh, sh_mats = VG.mud_clod_bm(sx, sy, sz, seed=900 + idx), [mats["mud_clod"]]
        sh_obj = _make_mesh(col, f"VFX_BlastChunk_{idx:02d}", bm_sh, sh_mats, smooth=False)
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
    return {"spin_arcs": spin_arcs, "fireball": fb_core, "crown": fb_crown, "mach_ring": dust_skirt, "smoke_plume": smoke_lobes, "sparks": molten_sparks, "shards": shards}


def _animate_plywood_5m_and_dud_dust(col: Any, mats: dict[str, Any], env_info: dict[str, Any]) -> dict[str, Any]:
    ply_root, ply_board, ply_dent = env_info["plywood_5m_root"], env_info["plywood_5m_board"], env_info.get("plywood_5m_dent")
    f_bonk = C.EV["plywood_bonk_dud"]
    for obj in [ply_root] + list(ply_root.children_recursive):
        SA.keyframe_visibility(obj, ((f_bonk if obj is ply_dent else 1495, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set([1, 1495, f_bonk - 1] + list(range(f_bonk, C.TOTAL_FRAMES + 1, 2)) + [C.TOTAL_FRAMES])):
        ply_board.rotation_euler = Euler((0.0, math.radians(C.close_range_dud_and_sandbag_state(float(f))["plywood_tilt_deg"]), 0.0), "XYZ")
        ply_board.keyframe_insert("rotation_euler", frame=f)

    bonk_puff = _make_mesh(col, "VFX_Dud_BonkDustPuff", VG.displaced_blob_bm(0.125, 4, 0.24, 71), [mats["dud_dust_puff"]])
    bonk_puff.location = Vector((C.PLYWOOD_5M_POS[0] - 0.06, 0.09, 1.38))
    SA.keyframe_visibility(bonk_puff, ((f_bonk, f_bonk + 68),), total_frames=C.TOTAL_FRAMES)

    chips = _make_mesh(col, "VFX_Dud_SawdustChips", VG.wood_splinters_bm(34, 505), [mats["plywood_splinter"]], smooth=False)
    chips.location = Vector((C.PLYWOOD_5M_POS[0] - 0.03, 0.0, 1.32))
    SA.keyframe_visibility(chips, ((f_bonk, f_bonk + 54),), total_frames=C.TOTAL_FRAMES)

    f_gnd = f_bonk + 46
    gnd_puff = _make_mesh(col, "VFX_Dud_GroundBounceDust", VG.displaced_blob_bm(0.13, 3, 0.20, 83), [mats["dud_dust_puff"]])
    gnd_puff.location = Vector((C.close_range_dud_and_sandbag_state(float(f_gnd))["dud_grenade"]["pos"][0], 0.0, 0.10))
    SA.keyframe_visibility(gnd_puff, ((f_gnd, min(C.TOTAL_FRAMES, f_gnd + 55)),), total_frames=C.TOTAL_FRAMES)

    for f in range(f_bonk, f_bonk + 69, 4):
        u = C.clamp((f - f_bonk) / 68.0, 0.0, 1.0); sc = 0.24 + 1.35 * (1.0 - (1.0 - u) ** 2.0)
        bonk_puff.scale, bonk_puff.location = (sc * 0.72, sc, sc), Vector((C.PLYWOOD_5M_POS[0] - 0.07 - 0.15 * u, 0.09 + 0.08 * u, 1.38 + 0.10 * u))
        bonk_puff.keyframe_insert("scale", frame=f); bonk_puff.keyframe_insert("location", frame=f)
        if f <= f_bonk + 54:
            uc = C.clamp((f - f_bonk) / 54.0, 0.0, 1.0)
            chips.scale, chips.location = (0.55 + 1.10 * uc, 0.55 + 1.15 * uc, 0.55 + 1.10 * uc), Vector((C.PLYWOOD_5M_POS[0] - 0.03 - 0.28 * uc, 0.0, 1.32 - 0.22 * uc * uc))
            chips.keyframe_insert("scale", frame=f); chips.keyframe_insert("location", frame=f)
    for f in range(f_gnd, min(C.TOTAL_FRAMES, f_gnd + 55) + 1, 4):
        u = C.clamp((f - f_gnd) / 55.0, 0.0, 1.0)
        gnd_puff.scale = (0.22 + 1.35 * u, 0.22 + 1.35 * u, (0.22 + 1.35 * u) * 0.65); gnd_puff.keyframe_insert("scale", frame=f)

    _key_mat_val(mats["dud_dust_puff"], "Dud_Dust_Opacity", [(1, 0.0), (f_bonk - 1, 0.0), (f_bonk + 4, 0.34), (f_bonk + 34, 0.22), (f_gnd + 4, 0.28), (min(C.TOTAL_FRAMES, f_gnd + 52), 0.0)])
    return {"bonk_puff": bonk_puff, "chips": chips, "ground_puff": gnd_puff}


def build_launcher_vfx(col: Any, mats: dict[str, Any], m203_info: dict[str, Any], grenade_info: dict[str, Any], env_info: dict[str, Any]) -> dict[str, Any]:
    hp_vent = _build_hp_cup_and_vent_vfx(col, mats, m203_info["recoil_root"])
    muzzle = _build_muzzle_thoomp_vfx(col, mats)
    airburst = _build_spin_arming_and_airburst_vfx(col, mats, grenade_info["flight_root"])
    dud = _animate_plywood_5m_and_dud_dust(col, mats, env_info)
    print("[Hero VFX] Built jagged 4-lobe AgX fireball + charcoal smoke crown + wide khaki dust skirt + 64 sparks + dark mud clods + 16 sharp wood splinters.", flush=True)
    return {"hp_vent": hp_vent, "muzzle": muzzle, "airburst": airburst, "dud": dud}
