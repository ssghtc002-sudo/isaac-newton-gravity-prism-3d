"""hero_airbag_inflator_vfx.py — MEMS 20G Chip, CNC Cutaway NaN3 Inflator, 200 mph Nylon Bag & Vent VFX (<= 350 lines).

Builds Beat-1B MEMS silicon accelerometer & electric-cyan steering-column pulse, Beat-2 CNC sectioned
stainless pyrotechnic inflator (copper squib + bridgewire spark, 38 pressed solid NaN3 tablets, braided
wire cooling filter mesh, filtered N2 gas rush, retractable cutaway seal), and Beat 3–4 sculpted woven
Nylon 6,6 airbag cushion with head-impact dimple shape key & twin glowing rear nitrogen vent jets.
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import hero_airbag_bag
import hero_talc_puffs
import studio_animation as SA

STEERING_TILT_RAD = math.radians(22.0)


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat is None or not mat.use_nodes:
        return
    n = mat.node_tree.nodes.get(node_name)
    if n is None:
        return
    sock = n.outputs[0]
    for fi, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(fi))


def _finish_mesh(col: Any, name: str, bm: Any, mats_list: list[Any], parent: Any, smooth: bool = True, loc: tuple[float, float, float] | None = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if loc is not None:
        obj.location = Vector(loc)
    return _link(col, obj, parent)


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, bevel_w: float = 0.001) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    m = Matrix.Scale(max(1e-4, x1 - x0), 4, (1, 0, 0)) @ Matrix.Scale(max(1e-4, y1 - y0), 4, (0, 1, 0)) @ Matrix.Scale(max(1e-4, z1 - z0), 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    return _finish_mesh(col, name, bm, [mat], parent, smooth=False, loc=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))


def _make_spline_tube(col: Any, name: str, pts: list[Vector], radius: float, mat: Any, parent: Any, segs: int = 16) -> Any:
    bm, rings = bmesh.new(), []
    for i, p in enumerate(pts):
        t = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius) for a in (2.0 * math.pi * k / segs for k in range(segs))])
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish_mesh(col, name, bm, [mat], parent)


def _make_sectioned_ring(col: Any, name: str, r_in: float, r_out: float, x0: float, x1: float, deg0: float, deg1: float, mat_body: Any, mat_rim: Any, parent: Any, segs: int = 36) -> Any:
    bm = bmesh.new()
    va, vb, vc, vd = [], [], [], []
    for i in range(segs + 1):
        ang = math.radians(deg0 + (deg1 - deg0) * (i / segs))
        cy, cz = math.sin(ang), math.cos(ang)
        va.append(bm.verts.new((x0, r_in * cy, r_in * cz)))
        vb.append(bm.verts.new((x0, r_out * cy, r_out * cz)))
        vc.append(bm.verts.new((x1, r_out * cy, r_out * cz)))
        vd.append(bm.verts.new((x1, r_in * cy, r_in * cz)))
    for i in range(segs):
        for quad in ((va[i], vb[i], vb[i + 1], va[i + 1]), (vb[i], vc[i], vc[i + 1], vb[i + 1]), (vc[i], vd[i], vd[i + 1], vc[i + 1]), (vd[i], va[i], va[i + 1], vd[i + 1])):
            bm.faces.new(quad).material_index = 0
    for idx_end in (0, segs):
        bm.faces.new((va[idx_end], vb[idx_end], vc[idx_end], vd[idx_end])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish_mesh(col, name, bm, [mat_body, mat_rim], parent)


def _make_open_plume(col: Any, name: str, length: float, r0: float, r1: float, mat: Any, parent: Any, rings_n: int = 14, segs: int = 24) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(rings_n):
        u = i / float(rings_n - 1)
        x = u * length
        rad = C.lerp(r0, r1, u ** 0.72) * (1.0 + 0.14 * math.sin(u * math.pi * 2.5))
        rings.append([
            bm.verts.new((x, rad * (1.0 + 0.08 * math.sin(3.0 * a + u * 5.0)) * math.cos(a), rad * (1.0 + 0.08 * math.sin(3.0 * a + u * 5.0)) * math.sin(a)))
            for a in (2.0 * math.pi * k / segs for k in range(segs))
        ])
    for i in range(rings_n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish_mesh(col, name, bm, [mat], parent)


def _build_mems_and_pulse(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Beat-1B 20G silicon MEMS accelerometer & electric-cyan steering-column pulse."""
    mems_root = _link(col, bpy.data.objects.new("Hero_MEMS_Root", None), sled_root)
    mems_root.location = Vector(C.MEMS_SENSOR_POS)
    _make_box(col, "Hero_MEMS_Housing", (-0.044, 0.044, 0.004, 0.024, -0.030, 0.030), mats["cnc_machined_steel"], mems_root, bevel_w=0.002)
    _make_box(col, "Hero_MEMS_PCB", (-0.038, 0.038, -0.002, 0.004, -0.024, 0.024), mats["mems_pcb_board"], mems_root, bevel_w=0.0005)
    _make_box(col, "Hero_MEMS_Silicon_Die", (-0.022, 0.022, -0.006, -0.002, -0.015, 0.015), mats["mems_silicon_die"], mems_root, bevel_w=0.0004)
    combs: list[Any] = []
    for idx in range(5):
        fz = -0.010 + idx * 0.005
        combs.append(_make_box(col, f"Hero_MEMS_Comb_{idx:02d}", (0.009, 0.020, -0.0085, -0.006, fz - 0.0008, fz + 0.0008), mats["mems_gold_traces"], mems_root, bevel_w=0.0))
    proof = _make_box(col, "Hero_MEMS_ProofMass", (-0.014, 0.003, -0.0095, -0.006, -0.011, 0.011), mats["mems_gold_traces"], mems_root, bevel_w=0.0005)
    for fi in sorted({1, 88, *range(92, 120, 2), 258, C.TOTAL_FRAMES}):
        d = C.crash_and_mems_state(float(fi))["mems_deflect"]
        proof.location = (-0.0055 + 0.0055 * d, -0.0077, 0.0)
        proof.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(proof, interp="BEZIER", handle_type="AUTO_CLAMPED")

    pts = [Vector(C.harness_point_at(i / 28.0)) + Vector((0.0, -0.005, 0.0)) for i in range(29)]
    pulse_core = _make_spline_tube(col, "VFX_MEMS_Pulse_Core", pts, 0.0085, mats["mems_telemetry_pulse"], sled_root)
    pulse_halo = _make_spline_tube(col, "VFX_MEMS_Pulse_Halo", pts, 0.022, mats["mems_pulse_halo"], sled_root)
    win_p = ((C.EV["electric_pulse_fire"] - 8, C.EV["hub_cutaway_open"] + 16),)
    SA.keyframe_visibility(pulse_core, win_p, C.TOTAL_FRAMES)
    SA.keyframe_visibility(pulse_halo, win_p, C.TOTAL_FRAMES)

    bm_p = bmesh.new()
    bmesh.ops.create_uvsphere(bm_p, u_segments=24, v_segments=16, radius=1.0, matrix=Matrix.Diagonal((0.032, 0.013, 0.013, 1.0)))
    packet = _finish_mesh(col, "VFX_MEMS_Pulse_Packet", bm_p, [mats["mems_telemetry_pulse"]], sled_root)
    f_p0, f_p1 = C.EV["electric_pulse_fire"], C.EV["hub_cutaway_open"]
    for fi in sorted({f_p0 - 4, *range(f_p0, f_p1 + 4, 4), f_p1 + 6}):
        u = C.crash_and_mems_state(float(fi))["pulse_u"]
        packet.location = Vector(C.harness_point_at(u)) + Vector((0.0, -0.006, 0.0))
        packet.keyframe_insert("location", frame=fi)
    SA.keyframe_visibility(packet, ((f_p0 - 2, f_p1 + 6),), C.TOTAL_FRAMES)

    _key_val(mats["mems_gold_traces"], "MEMS_Trace_Glow", [(1, 0.0), (96, 0.0), (108, 4.8), (258, 6.2), (404, 1.2), (430, 0.0)])
    _key_val(mats["mems_telemetry_pulse"], "Pulse_Phase", [(250, 0.0), (410, -28.0)])
    _key_val(mats["mems_telemetry_pulse"], "Pulse_Intensity", [(248, 0.0), (262, 1.6), (380, 1.8), (416, 0.0)])
    _key_val(mats["mems_pulse_halo"], "Pulse_Halo_Strength", [(248, 0.0), (264, 1.2), (380, 1.3), (416, 0.0)])
    return {"mems_root": mems_root, "proof_mass": proof, "combs": combs, "pulse_core": pulse_core, "pulse_packet": packet}


def _build_pyrotechnic_inflator(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Beat-2 CNC sectioned stainless inflator, squib spark, 31 NaN3 pellets, wire filter & N2 surge."""
    inf_root = _link(col, bpy.data.objects.new("Hero_Inflator_Root", None), sled_root)
    inf_root.location = Vector(C.INFLATOR_POS)
    inf_root.rotation_euler = Euler((0.0, STEERING_TILT_RAD, 0.0), "XYZ")

    canister = _make_sectioned_ring(col, "Hero_Inflator_Canister", 0.036, 0.043, -0.018, 0.020, -20.0, 200.0, mats["inflator_brushed_stainless"], mats["cutaway_section_rim"], inf_root)
    _make_sectioned_ring(col, "Hero_Inflator_Liner", 0.0345, 0.036, -0.016, 0.018, -18.0, 198.0, mats["obsidian_chamber_liner"], mats["obsidian_chamber_liner"], inf_root, segs=32)
    filter_mesh = _make_sectioned_ring(col, "Hero_Inflator_Filter_Mesh", 0.0295, 0.0328, -0.015, 0.016, -20.0, 200.0, mats["inflator_wire_mesh"], mats["cutaway_section_rim"], inf_root, segs=36)
    seal = _make_sectioned_ring(col, "Hero_Inflator_Cutaway_Seal", 0.0365, 0.0432, -0.018, 0.020, 202.0, 338.0, mats["inflator_brushed_stainless"], mats["cutaway_section_rim"], inf_root, segs=24)
    SA.keyframe_visibility(seal, ((1, C.EV["hub_cutaway_open"] - 1), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), C.TOTAL_FRAMES)

    for sgn, nm in ((-1, "L"), (1, "R")):
        _make_box(col, f"Hero_Squib_Lead_{nm}", (-0.004, 0.026, -0.002, 0.002, sgn * 0.004 - 0.0012, sgn * 0.004 + 0.0012), mats["copper_squib_leads"], inf_root, bevel_w=0.0003)

    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=0.010)
    for v in bm_sp.verts:
        v.co *= 1.0 + 0.22 * math.sin(v.co.x * 190.0) * math.cos(v.co.z * 210.0)
    spark = _finish_mesh(col, "VFX_Squib_Spark", bm_sp, [mats["squib_bridgewire_spark"]], inf_root)
    f_spk = C.EV["squib_igniter_spark"]
    SA.keyframe_visibility(spark, ((f_spk - 4, f_spk + 64),), C.TOTAL_FRAMES)
    for fi in (f_spk - 4, f_spk + 4, f_spk + 24, f_spk + 60):
        sv = max(0.05, C.inflator_cutaway_state(float(fi))["spark"])
        spark.scale = (sv * 1.2, sv * 1.2, sv * 1.2)
        spark.keyframe_insert("scale", frame=fi)

    # 31 Pressed Solid NaN3 Propellant Pellets on staggered rings (r=2.4mm, zero self-overlap)
    bm_pel = bmesh.new()
    for ring_r, count, x_off, deg0, span_d in ((0.0145, 9, -0.005, -12.0, 204.0), (0.0145, 9, 0.0055, -2.0, 194.0), (0.0225, 13, 0.0005, -12.0, 204.0)):
        for k in range(count):
            ang = math.radians(deg0 + span_d * (k / max(1, count - 1)))
            m_p = Matrix.Translation((x_off, ring_r * math.sin(ang), ring_r * math.cos(ang))) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
            bmesh.ops.create_cone(bm_pel, cap_ends=True, cap_tris=False, segments=16, radius1=0.0024, radius2=0.0023, depth=0.0040, matrix=m_p)
    pellets = _finish_mesh(col, "Hero_NaN3_Pellets", bm_pel, [mats["nan3_pellets"]], inf_root)

    # Blazing organic molten amber-gold ignition burst (multi-shell, zero solid walnut look)
    bm_fl = bmesh.new()
    bmesh.ops.create_icosphere(bm_fl, subdivisions=4, radius=0.022)
    for v in bm_fl.verts:
        p = v.co
        v.co *= 1.0 + 0.22 * math.sin(p.x * 160.0 + p.z * 110.0) * math.cos(p.y * 140.0)
    flash = _finish_mesh(col, "VFX_NaN3_Thermal_Flash", bm_fl, [mats["nan3_thermal_flash"]], inf_root)
    SA.keyframe_visibility(flash, ((f_spk + 2, C.EV["cover_seam_pop"] + 20),), C.TOTAL_FRAMES)

    # Synchronized 2100K deep amber-orange POINT light (120W) illuminating machined dark steel canister & NaN3 pellets
    f_n2, f_pop = C.EV["nitrogen_surge_flash"], C.EV["cover_seam_pop"]
    ld_ig = bpy.data.lights.new("VFX_Inflator_Ignition_Light", type="POINT")
    ld_ig.color, ld_ig.shadow_soft_size = (1.00, 0.38, 0.03), 0.008
    ig_light = _link(col, bpy.data.objects.new("VFX_Inflator_Ignition_Light", ld_ig), inf_root)
    ig_light.location = (-0.004, -0.012, 0.002)
    for fi, pw in ((1, 0.0), (f_spk - 2, 0.0), (f_spk + 6, 55.0), (f_n2, 115.0), (714, 125.0), (f_n2 + 65, 110.0), (f_pop + 14, 0.0)):
        ld_ig.energy = float(pw)
        ld_ig.keyframe_insert("energy", frame=fi)

    # 26 sharp golden-orange motion-blurred spark streaks blasting cleanly through steel filter mesh into folded bag throat!
    rng_ig = random.Random(2714)
    bm_em = bmesh.new()
    bmesh.ops.create_icosphere(bm_em, subdivisions=1, radius=1.0, matrix=Matrix.Diagonal((0.0125, 0.0011, 0.0011, 1.0)))
    me_em = bpy.data.meshes.new("VFX_Inflator_Ember_Mesh"); me_em.materials.append(mats["ember_spark"])
    bm_em.to_mesh(me_em); bm_em.free()
    for k in range(26):
        e_obj = _link(col, bpy.data.objects.new(f"VFX_Inflator_Ember_{k:02d}", me_em), inf_root)
        ang = rng_ig.uniform(-1.55, 1.55)
        d_vec = Vector((-rng_ig.uniform(0.62, 1.00), -rng_ig.uniform(0.10, 0.58), math.sin(ang) * 0.68)).normalized()
        # Stagger across f=702..713 (life 16..24) so 24+ sharp streaks are mid-flight through filter mesh right at f=714!
        t0, life = 702 + (k % 12), rng_ig.randint(16, 24)
        e_obj.rotation_euler = d_vec.to_track_quat("X", "Z").to_euler("XYZ")
        for u in (0.0, 0.5, 1.0):
            fi = t0 + int(round(life * u))
            e_obj.location = d_vec * (0.016 + 0.056 * u)
            s = (1.15 - 0.55 * u) * rng_ig.uniform(0.80, 1.40)
            e_obj.scale = (s, s, s)
            e_obj.keyframe_insert("location", frame=fi); e_obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(e_obj, interp="LINEAR")
        SA.keyframe_visibility(e_obj, ((t0, t0 + life),), C.TOTAL_FRAMES)

    # Beat-2B N2 jets strictly bounded inside plenum until flaps pop at f=838 (kept translucent so amber ignition pops!)
    n2_root = _link(col, bpy.data.objects.new("VFX_N2_Gas_Rush_Root", None), inf_root)
    n2_win = ((f_n2 - 8, C.EV["bag_full_30ms"] + 6),)
    jet_kfs = ((f_n2 - 8, 0.08, 0.35), (f_n2 + 12, 0.28, 0.52), (f_pop - 1, 0.28, 0.52), (f_pop, 0.34, 0.64), (f_pop + 18, 1.00, 1.00), (C.EV["bag_full_30ms"] + 6, 1.00, 1.00))
    for k, ang_deg in enumerate((-55.0, -25.0, 0.0, 25.0, 55.0)):
        jet = _make_open_plume(col, f"VFX_N2_Gas_Jet_{k:02d}", 0.11, 0.008, 0.030, mats["n2_gas_rush"], n2_root)
        jet.location = (-0.015, 0.0, 0.0)
        jet.rotation_euler = Euler((0.0, math.radians(180.0 + ang_deg * 0.45), math.radians(ang_deg * 0.55)), "XYZ")
        SA.keyframe_visibility(jet, n2_win, C.TOTAL_FRAMES)
        for fi, sx, syz in jet_kfs:
            jet.scale = (sx, syz, syz)
            jet.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(jet, interp="BEZIER", handle_type="AUTO_CLAMPED")

    _key_val(mats["nan3_pellets"], "Pellet_Heat", [(1, 0.0), (f_spk + 2, 0.0), (f_n2, 8.5), (f_n2 + 50, 11.5), (C.EV["bag_full_30ms"], 2.0)])
    _key_val(mats["squib_bridgewire_spark"], "Spark_Intensity", [(f_spk - 4, 0.0), (f_spk + 4, 1.8), (f_spk + 32, 1.2), (f_spk + 62, 0.0)])
    _key_val(mats["nan3_thermal_flash"], "Flash_Intensity", [(f_spk, 0.0), (f_n2, 0.95), (714, 1.05), (f_n2 + 45, 0.95), (f_pop + 16, 0.0)])
    _key_val(mats["n2_gas_rush"], "N2_Core_Heat", [(f_n2 - 8, 0.48), (714, 0.72), (f_pop + 12, 0.18)])
    _key_val(mats["n2_gas_rush"], "N2_Rush_Opacity", [(f_n2 - 10, 0.0), (f_n2 + 18, 0.36), (C.EV["bag_full_30ms"], 0.30), (C.EV["cutaway_close"], 0.0)])
    return {"inflator_root": inf_root, "canister": canister, "filter_mesh": filter_mesh, "seal": seal, "pellets": pellets, "ignition_light": ig_light}


def _build_crash_sparks(col: Any, mats: dict[str, Any], sled_root: Any) -> list[Any]:
    """Beat-1A 38 sharp molten-amber sheet-metal impact sparks spraying from the bumper-barrier seam (f=42..88)."""
    rng = random.Random(2701)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=Matrix.Diagonal((0.036, 0.0028, 0.0028, 1.0)))
    me = bpy.data.meshes.new("VFX_Crash_Spark_Mesh")
    me.materials.append(mats["ember_spark"])
    bm.to_mesh(me)
    bm.free()
    sparks: list[Any] = []
    for k in range(38):
        obj = _link(col, bpy.data.objects.new(f"VFX_Crash_Spark_{k:02d}", me), sled_root)
        t0 = 42 + (k % 12)
        life = rng.randint(14, 26)
        p0 = Vector((1.622 + rng.uniform(-0.015, 0.015), rng.uniform(-0.48, 0.06), rng.uniform(0.30, 0.66)))
        vel = Vector((-rng.uniform(0.45, 1.45), rng.uniform(-0.95, 0.18), rng.uniform(0.18, 1.25)))
        obj.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for u in (0.0, 0.45, 1.0):
            fi = t0 + int(round(life * u))
            dt = (life * u) / 60.0
            obj.location = p0 + vel * dt + Vector((0.0, 0.0, -4.9 * dt * dt))
            s = (1.15 - 0.72 * u) * rng.uniform(0.75, 1.55)
            obj.scale = (s, s, s)
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(obj, interp="LINEAR")
        SA.keyframe_visibility(obj, ((t0, t0 + life),), C.TOTAL_FRAMES)
        sparks.append(obj)
    return sparks


def build_inflator_and_airbag_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], car_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat-1A sparks, MEMS 20G sensor, CNC NaN3 inflator cutaway, Nylon 6,6 shape-key bag & chalk talc puffs."""
    sled_root = car_info["sled_root"]
    bag_info = hero_airbag_bag.build_airbag_cushion(col, mats, sled_root)
    bag_info["talc_puffs"] = hero_talc_puffs.build_talc_puffs(col, mats, sled_root)
    return {
        "sparks": _build_crash_sparks(col, mats, sled_root),
        "mems": _build_mems_and_pulse(col, mats, sled_root),
        "inflator": _build_pyrotechnic_inflator(col, mats, sled_root),
        "airbag": bag_info,
    }
