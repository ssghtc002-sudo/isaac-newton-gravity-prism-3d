"""hero_arrestor_vfx.py — Grounded Main-Wheel Tire Smoke, Dual-Tone Sparks & Sleek Hydraulic Flow Micro-Chevrons (Ep #17, <= 275 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import studio_animation as SA


def _make_puff_mesh(name: str, seed: int, mat: Any) -> Any:
    """Create a smooth 2-shell concentric feathered smoke puff (ZERO intersecting lobe creases or spikes!)."""
    bm = bmesh.new()
    p1, p2, p3 = seed * 1.73, seed * 2.41, seed * 0.89
    for rad, subdiv, amp in ((0.40, 4, 0.065), (0.23, 3, 0.055)):
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=rad)
        for v in res["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            d = amp * (
                math.sin(x * 3.1 + p1) * math.cos(y * 2.9 - p2)
                + 0.65 * math.cos(z * 3.6 + x * 2.4 + p3)
            )
            v.co = v.co * (1.0 + d)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    return me


def _make_spark_mesh(name: str, r1: float, r2: float, length: float, mat: Any) -> Any:
    """Create a fine ballistic amber/orange spark needle/ember streak aligned along local +X."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6, radius1=r1, radius2=r2, depth=length,
        matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    return me


def build_deck_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 36 grounded main-wheel tire smoke clusters, 132 vivid titanium friction sparks, spark point & under-tail fill."""
    puff_meshes = [_make_puff_mesh(f"VFX_TireSmoke_Mesh_{k}", k + 1, mats["tire_smoke"]) for k in range(5)]
    smokes: list[Any] = []
    for i in range(36):
        obj = bpy.data.objects.new(f"VFX_TireSmoke_{i:02d}", puff_meshes[i % 5])
        obj.visible_shadow = False
        obj.rotation_euler = Euler((0.04 * ((i % 3) - 1), 0.04 * ((i % 5) - 2), 0.61 * i), "XYZ")
        col.objects.link(obj); smokes.append(obj)

    me_streak = _make_spark_mesh("VFX_SparkStreak_Mesh", 0.015, 0.003, 0.68, mats["spark_amber"])
    me_ember = _make_spark_mesh("VFX_SparkEmber_Mesh", 0.016, 0.005, 0.34, mats.get("spark_ember", mats["spark_amber"]))
    me_fine = _make_spark_mesh("VFX_SparkFine_Mesh", 0.011, 0.003, 0.52, mats["spark_amber"])
    sparks: list[Any] = []
    for i in range(132):
        me_s = me_streak if (i % 3 == 0) else (me_ember if (i % 3 == 1) else me_fine)
        obj = bpy.data.objects.new(f"VFX_SparkNeedle_{i:03d}", me_s)
        obj.visible_shadow = False
        col.objects.link(obj); sparks.append(obj)

    ld = bpy.data.lights.new("Light_Tailhook_SparkGlow", type="POINT")
    ld.color, ld.energy, ld.shadow_soft_size = (1.0, 0.56, 0.12), 0.0, 0.24
    spark_light = bpy.data.objects.new("Light_Tailhook_SparkGlow", ld)
    spark_light.location = Vector((C.WIRE3_X - 0.35, -0.45, 0.20))
    col.objects.link(spark_light)

    # Dedicated tracking under-tail bounce AREA light illuminating GOYAL S MO HOOK-3, jaw throat & jet belly!
    ld_b = bpy.data.lights.new("Light_Tailhook_UnderBounce", type="AREA")
    ld_b.color, ld_b.energy, ld_b.shape, ld_b.size = (1.0, 0.88, 0.72), 0.0, "DISK", 2.0
    if hasattr(ld_b, "spread"): ld_b.spread = math.radians(105.0)
    under_bounce = bpy.data.objects.new("Light_Tailhook_UnderBounce", ld_b)
    if hasattr(under_bounce, "visible_camera"): under_bounce.visible_camera = False
    if hasattr(under_bounce, "visible_glossy"): under_bounce.visible_glossy = False
    under_bounce.location = Vector((C.WIRE3_X + 0.8, -2.35, 0.42))
    col.objects.link(under_bounce)
    return {"smokes": smokes, "sparks": sparks, "spark_light": spark_light, "under_bounce": under_bounce}


def _set_constant_wrap_keys(obj: Any, wrap_frames: set[int]) -> None:
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None or not wrap_frames: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in wrap_frames:
                kp.interpolation = "CONSTANT"
        if hasattr(fc, "update"): fc.update()


def animate_deck_vfx(vfx: dict[str, Any], mats: dict[str, Any]) -> None:
    """Animate soft horizontal deck-hugging main-wheel tire smoke, vivid titanium sparks & under-tail lighting."""
    smk_val = mats["tire_smoke"].node_tree.nodes.get("Tire_Smoke_Opacity")
    if smk_val is not None:
        for fi in range(190, 474, 6):
            ff = float(fi)
            op = 0.38 * C.smoothstep(194.0, 212.0, ff) * (1.0 - C.smoothstep(380.0, 462.0, ff))
            smk_val.outputs[0].default_value = op
            smk_val.outputs[0].keyframe_insert("default_value", frame=fi)

    for i, smk in enumerate(vfx["smokes"]):
        dur = 22 + (i % 4) * 2
        y_wheel = 1.62 if (i % 2 == 0) else -1.62
        y_jit = ((i % 5) - 2.0) * 0.07
        z_rise = 0.13 + (i % 4) * 0.025
        trail_dx = 0.72 + (i % 5) * 0.18
        wrap_frames: set[int] = set()
        vis_ranges: list[tuple[int, int]] = []
        c0 = 196 + ((i * 5) % dur)
        while c0 < 452:
            c1 = min(460, c0 + dur - 1)
            vis_ranges.append((c0, c1)); wrap_frames.add(c1)
            x_spawn = C.jet_pose(float(c0))["x"] - 1.46
            for f in list(range(c0, c1, 3)) + [c1]:
                u = (f - c0) / max(1.0, float(c1 - c0))
                env = (max(0.0, math.sin(math.pi * C.clamp(u, 0.01, 0.99))) ** 0.80)
                sc = (0.36 + 0.58 * (u ** 0.65)) * env * (0.90 + 0.07 * (i % 3))
                swirl = 0.08 * math.sin(u * math.pi * 2.0 + i)
                smk.location = Vector((x_spawn - trail_dx * u, y_wheel + y_jit + (0.24 if y_wheel > 0 else -0.26) * u + swirl, 0.06 + z_rise * (u ** 0.75)))
                smk.rotation_euler = Euler((0.04 * ((i % 3) - 1), 0.05 * ((i % 5) - 2), 0.61 * i + 0.45 * u), "XYZ")
                smk.scale = (sc * 1.52, sc * 0.92, sc * 0.34)
                for prop in ("location", "rotation_euler", "scale"): smk.keyframe_insert(prop, frame=f)
            c0 += dur
        SA.keyframe_visibility(smk, vis_ranges, total_frames=C.TOTAL_FRAMES)
        _set_constant_wrap_keys(smk, wrap_frames)

    scrape_vis: list[tuple[int, int]] = []
    run_s: int | None = None
    for fi in range(432, 1188):
        contact = C.tailhook_world_tip(float(fi))[2] <= 0.075
        if contact and run_s is None: run_s = fi
        elif not contact and run_s is not None: scrape_vis.append((run_s, fi - 1)); run_s = None
    if run_s is not None: scrape_vis.append((run_s, 1187))

    # 132 vivid hot-titanium friction sparks spraying across non-skid deck on scrape (1038) & Wire #3 snag (1212, 1320)!
    for i, spk in enumerate(vfx["sparks"]):
        is_scrape = i < 44
        win0, win1 = (432, 1187) if is_scrape else (1188, 1440)
        dur = (13 + (i % 5)) if is_scrape else (12 + (i % 8))
        v_rel = (4.8 + (i % 7) * 1.45) if is_scrape else (4.2 + (i % 11) * 1.35)
        vy = (((i % 11) - 5.0) * 0.65 - 0.30) if is_scrape else (((i % 13) - 6.0) * 0.95 - 0.35)
        vz0 = (1.6 + (i % 5) * 0.62) if is_scrape else (1.8 + (i % 9) * 0.92)
        x_lag = 0.04 + (i % 5) * 0.038
        y_off = ((i % 7) - 3.0) * 0.036
        l_sc = 0.85 + (i % 5) * 0.24
        r_sc = 0.92 + (i % 4) * 0.16
        wrap_frames = set()
        c0 = win0 + ((i * 3) % dur)
        while c0 < win1 - 2:
            c1 = min(win1, c0 + dur - 1)
            wrap_frames.add(c1)
            step = 3 if (c1 - c0) >= 6 else 2
            for f in list(range(c0, c1, step)) + [c1]:
                dt = (f - c0) / float(C.FPS)
                hx, _, hz = C.tailhook_world_tip(float(f))
                lifted = is_scrape and (hz > 0.075)
                x = hx - x_lag - v_rel * dt
                y = y_off + vy * dt
                z_raw = hz + 0.020 + vz0 * dt - 4.9 * dt * dt
                if z_raw < 0.020:
                    z = 0.020 + 0.56 * (0.020 - z_raw)
                    vz_eff = abs(vz0 - 9.8 * dt) * 0.56
                else:
                    z = z_raw
                    vz_eff = vz0 - 9.8 * dt
                fade = 0.0001 if lifted else (1.0 if f < c1 else 0.002)
                spk.location = Vector((x, y, -1.5 if lifted else z))
                spk.rotation_euler = Euler((0.0, -math.atan2(vz_eff, math.hypot(v_rel, vy)), math.atan2(vy, -v_rel)), "XYZ")
                spk.scale = (l_sc * fade, r_sc * fade, r_sc * fade)
                for prop in ("location", "rotation_euler", "scale"): spk.keyframe_insert(prop, frame=f)
            c0 += dur
        SA.keyframe_visibility(spk, scrape_vis if is_scrape else [(win0, win1)], total_frames=C.TOTAL_FRAMES)
        _set_constant_wrap_keys(spk, wrap_frames)

    # Dynamic hot amber spark bounce + dedicated tracking under-tail bounce light for HOOK-3 & jet belly!
    sp_l, ub_l = vfx["spark_light"], vfx["under_bounce"]
    for fi in sorted({1, 336, 430, 624, 1020, 1038, 1053, 1066, 1212, 1320, 1441, C.TOTAL_FRAMES} | set(range(432, 1188, 8)) | set(range(1188, 1441, 4))):
        ff = float(fi)
        hx, _, hz = C.tailhook_world_tip(ff)
        sp_l.location = Vector((hx - 0.30, -0.45, max(0.18, hz + 0.16)))
        if 1188 <= fi <= 1420:
            flicker = 0.72 + 0.28 * abs(math.sin(ff * 0.93) * math.cos(ff * 0.41))
            energy = (440.0 + 240.0 * flicker) * (1.0 - 0.30 * C.smoothstep(1340.0, 1420.0, ff))
        elif 432 <= fi < 1188:
            energy = 0.0 if (hz > 0.075) else (180.0 + 80.0 * abs(math.sin(ff * 0.67)))
        elif 1420 < fi <= 1440:
            energy = C.lerp(280.0, 0.0, C.smoothstep(1420.0, 1440.0, ff))
        else:
            energy = 0.0
        sp_l.data.energy = energy
        sp_l.keyframe_insert("location", frame=fi); sp_l.data.keyframe_insert("energy", frame=fi)

        ub_loc = Vector((hx + 0.90, -2.35, 0.42))
        ub_tgt = Vector((hx + 0.65, 0.0, 0.78))
        ub_l.location = ub_loc
        ub_l.rotation_euler = (ub_tgt - ub_loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        ub_l.data.energy = 560.0 if (200 <= fi <= 1435) else (220.0 if fi < 200 else 0.0)
        ub_l.keyframe_insert("location", frame=fi); ub_l.keyframe_insert("rotation_euler", frame=fi); ub_l.data.keyframe_insert("energy", frame=fi)


def build_hydraulic_pressure_arrows(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build 12 crisp glowing cyan-gold V-chevron flow indicators surging from piston face into CRCV control valve."""
    bm = bmesh.new()
    for sgn in (1.0, -1.0):
        m_wing = Matrix.Translation((0.0, sgn * 0.064, 0.0)) @ Matrix.Rotation(math.radians(sgn * 34.0), 4, "Z")
        bmesh.ops.create_cube(bm, size=1.0, matrix=m_wing @ Matrix.Diagonal((0.185, 0.022, 0.024, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("VFX_Mk7_HydMicroChevron_Mesh")
    me.materials.append(mats["hydraulic_arrow"])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    arrows: list[Any] = []
    for i in range(12):
        obj = bpy.data.objects.new(f"VFX_Mk7_HydMicroChevron_{i:02d}", me)
        obj.visible_shadow = False
        col.objects.link(obj); arrows.append(obj)
    return arrows


def animate_xray_and_hyd_arrows(arrows: list[Any], mats: dict[str, Any]) -> None:
    """Animate crystal-clear deck cutaway & 12 glowing cyan-gold surge chevrons along 3 chamber streamlines into CRCV."""
    xray_nodes = []
    for key in ("flight_deck_nonskid", "deck_paint_white", "deck_paint_yellow", "deck_paint_red", "padeye_steel"):
        m = mats.get(key)
        if m and m.use_nodes and (n := m.node_tree.nodes.get("Deck_XRay_Factor")) is not None:
            xray_nodes.append(n)
    x_kfs = sorted({1, 1400, 1405, 1448, 1728, 1729, C.TOTAL_FRAMES} | set(range(1405, 1452, 3)))
    for fi in x_kfs:
        val = C.deck_xray_factor(float(fi))
        for n in xray_nodes:
            n.outputs[0].default_value = val; n.outputs[0].keyframe_insert("default_value", frame=fi)
    for key in ("flight_deck_nonskid", "deck_paint_white", "deck_paint_yellow", "deck_paint_red", "padeye_steel"):
        m = mats.get(key)
        if m and m.node_tree and getattr(m.node_tree, "animation_data", None):
            _set_constant_wrap_keys(m.node_tree, {1728})

    if (an := mats["hydraulic_arrow"].node_tree.nodes.get("Hyd_Arrow_Glow")) is not None:
        for fi in sorted({1, 1405, 1445, 1584, 1728, 1729, C.TOTAL_FRAMES}):
            xr = C.deck_xray_factor(float(fi))
            psi_k = C.clamp(C.hydraulic_pressure_psi(float(fi)) / 4200.0, 0.0, 1.0)
            an.outputs[0].default_value = (3.6 + 1.8 * psi_k) * xr
            an.outputs[0].keyframe_insert("default_value", frame=fi)

    win0, win1, cycle_f = 1412, 1728, 44
    lanes = ((-0.16, 0.145), (-0.12, 0.0), (-0.15, -0.145))
    for idx, arr in enumerate(arrows):
        y_lane, dz_lane = lanes[idx % 3]
        z_lane = C.MK7_Z + dz_lane
        wrap_frames: set[int] = set()
        phase0 = ((idx // 3) * cycle_f) // 4 + (idx % 3) * 5
        for fi in range(win0, win1 + 1, 2):
            age = (fi - win0 + phase0) % cycle_f
            u = age / float(cycle_f)
            if age >= cycle_f - 2: wrap_frames.add(fi)
            px = C.mk7_piston_x(float(fi))
            x_start = max(19.6, px - 0.34)
            x = C.lerp(x_start, 18.08, u)
            sc = 1.10 * C.deck_xray_factor(float(fi)) * (max(0.0, math.sin(math.pi * C.clamp(u, 0.04, 0.96))) ** 0.30)
            arr.location = Vector((x, y_lane, z_lane))
            arr.rotation_euler = Euler((math.radians(32.0), 0.0, 0.0), "XYZ")
            arr.scale = (sc, sc, sc)
            for prop in ("location", "rotation_euler", "scale"): arr.keyframe_insert(prop, frame=fi)
        SA.keyframe_visibility(arr, [(win0, win1)], total_frames=C.TOTAL_FRAMES)
        _set_constant_wrap_keys(arr, wrap_frames)
