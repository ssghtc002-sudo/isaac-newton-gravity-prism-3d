"""hero_arrestor_vfx.py — Moving-Wake Tailhook Sparks, Spark Point Light & Dense Tire Smoke (Ep #17, <= 165 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import studio_animation as SA


def _make_puff_mesh(name: str, seed: int, mat: Any) -> Any:
    """Create a billowing 3D multi-lobe cauliflower smoke-cluster mesh (5 overlapping displaced icospheres)."""
    bm = bmesh.new()
    p1, p2, p3 = seed * 1.73, seed * 2.41, seed * 0.89
    lobes = (
        ((0.0, 0.0, 0.02), 0.42),
        ((0.28, 0.14, 0.16), 0.30),
        ((-0.26, -0.15, 0.12), 0.31),
        ((0.12, -0.22, -0.05), 0.27),
        ((-0.14, 0.20, 0.20), 0.26),
    )
    for (ox, oy, oz), rad in lobes:
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad, matrix=Matrix.Translation((ox, oy, oz)))
        for v in res["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            d = (
                0.22 * math.sin(x * 5.2 + p1) * math.cos(y * 4.8 - p2)
                + 0.16 * math.cos(z * 6.4 + x * 4.1 + p3)
                + 0.10 * math.sin(y * 8.2 - z * 7.4 + p1)
            )
            v.co = Vector((ox, oy, oz)) + (v.co - Vector((ox, oy, oz))) * max(0.62, 1.0 + d)
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def _make_spark_mesh(name: str, r1: float, r2: float, length: float, mat: Any) -> Any:
    """Create a molten-amber ballistic spark needle/ember streak aligned along local +X."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6, radius1=r1, radius2=r2, depth=length,
        matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    return me


def build_deck_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 36 billowing 3D smoke puff clusters, 108 moving-wake sparks & dynamic spark point light."""
    puff_meshes = [_make_puff_mesh(f"VFX_TireSmoke_Mesh_{k}", k + 1, mats["tire_smoke"]) for k in range(5)]
    smokes: list[Any] = []
    for i in range(36):
        obj = bpy.data.objects.new(f"VFX_TireSmoke_{i:02d}", puff_meshes[i % 5])
        obj.visible_shadow = False
        obj.rotation_euler = Euler((0.18 * (i % 4), 0.14 * (i % 5), 0.61 * i), "XYZ")
        col.objects.link(obj)
        smokes.append(obj)

    me_needle = _make_spark_mesh("VFX_SparkNeedle_Mesh", 0.018, 0.004, 0.54, mats["spark_amber"])
    me_ember = _make_spark_mesh("VFX_SparkEmber_Mesh", 0.022, 0.007, 0.36, mats["spark_amber"])
    sparks: list[Any] = []
    for i in range(108):
        obj = bpy.data.objects.new(f"VFX_SparkNeedle_{i:03d}", me_needle if (i % 3 != 0) else me_ember)
        obj.visible_shadow = False
        col.objects.link(obj)
        sparks.append(obj)

    ld = bpy.data.lights.new("Light_Tailhook_SparkGlow", type="POINT")
    ld.color, ld.energy, ld.shadow_soft_size = (1.0, 0.44, 0.05), 0.0, 0.18
    spark_light = bpy.data.objects.new("Light_Tailhook_SparkGlow", ld)
    spark_light.location = Vector((C.WIRE3_X - 0.35, -0.35, 0.16))
    col.objects.link(spark_light)
    return {"smokes": smokes, "sparks": sparks, "spark_light": spark_light}


def _set_constant_wrap_keys(obj: Any, wrap_frames: set[int]) -> None:
    """Mark cycle-wrap frames CONSTANT across Blender 5.3 Slotted F-curves to prevent motion-blur teleport streaks."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None or not wrap_frames:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in wrap_frames:
                kp.interpolation = "CONSTANT"
        if hasattr(fc, "update"):
            fc.update()


def animate_deck_vfx(vfx: dict[str, Any], mats: dict[str, Any]) -> None:
    """Animate wispy low-deck tire smoke anchored to main tire patches, contact-gated sparks & spark light."""
    smk_val = mats["tire_smoke"].node_tree.nodes.get("Tire_Smoke_Opacity")
    if smk_val is not None:
        for fi in range(190, 472, 6):
            ff = float(fi)
            op = 0.36 * C.smoothstep(194.0, 212.0, ff) * (1.0 - C.smoothstep(348.0, 456.0, ff))
            smk_val.outputs[0].default_value = op
            smk_val.outputs[0].keyframe_insert("default_value", frame=fi)

    # 36 wispy low aft rubber-smoke puffs anchored strictly to main tire contact patches (ZERO tailhook/brand occlusion @ f=336!)
    for i, smk in enumerate(vfx["smokes"]):
        is_main = i < 30
        f0 = (196 + i * 5) if is_main else (370 + (i - 30) * 12)
        f1 = min(456, f0 + (96 if is_main else 78))
        y_base = (1.62 if i % 2 == 0 else -1.62) if is_main else (0.24 if i % 2 == 0 else -0.24)
        y_jit = ((i % 5) - 2.0) * 0.08
        x_base = C.jet_pose(float(f0))["x"] + (-1.38 if is_main else 4.45)
        # Keep starboard (-Y) smoke extra low & flat along deck so GOYAL S MO HOOK-3 (Z=0.35..0.75) stays 100% razor-sharp!
        z_cap = (0.14 + (i % 3) * 0.04) if (is_main and y_base < 0.0) else ((0.24 + (i % 4) * 0.05) if is_main else 0.14)
        trail_dx = (1.8 + (i % 4) * 0.48) if (is_main and y_base < 0.0) else (2.4 + (i % 5) * 0.55)
        for f in range(f0, f1 + 1, 8):
            u = (f - f0) / max(1.0, float(f1 - f0))
            sc = (0.28 + 0.62 * (u ** 0.60)) * (0.85 + 0.10 * (i % 3))
            smk.location = Vector((x_base - trail_dx * u, y_base + y_jit + (0.42 if y_base > 0 else -0.46) * u, 0.06 + z_cap * (u ** 0.65)))
            smk.scale = (sc * 1.45, sc * 0.85, sc * 0.42)
            smk.keyframe_insert("location", frame=f)
            smk.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(smk, [(f0, f1)], total_frames=C.TOTAL_FRAMES)

    # Compute exact deck-contact visibility windows for scrape sparks (zero mid-air sparks when hz > 0.065m!)
    scrape_vis: list[tuple[int, int]] = []
    run_s: int | None = None
    for fi in range(432, 1188):
        contact = (C.tailhook_world_tip(float(fi))[2] <= 0.065) and not (995 <= fi <= 1085)
        if contact and run_s is None:
            run_s = fi
        elif not contact and run_s is not None:
            scrape_vis.append((run_s, fi - 1))
            run_s = None
    if run_s is not None:
        scrape_vis.append((run_s, 1187))

    # 108 active moving-wake ballistic molten-amber spark needles & hot ember streaks (10-15f tight cycles)
    for i, spk in enumerate(vfx["sparks"]):
        is_scrape = i < 32
        win0, win1 = (432, 1187) if is_scrape else (1188, 1436)
        dur = (12 + (i % 5)) if is_scrape else (10 + (i % 6))
        v_rel = (4.8 + (i % 7) * 1.35) if is_scrape else (5.5 + (i % 9) * 1.15)
        vy = (((i % 11) - 5.0) * 0.42 - 0.35) if is_scrape else (((i % 13) - 6.0) * 0.56 - 0.45)
        vz0 = (1.6 + (i % 5) * 0.58) if is_scrape else (1.9 + (i % 7) * 0.78)
        y_off = (((i % 5) - 2.0) * 0.025)
        l_sc = 0.78 + (i % 5) * 0.18
        r_sc = 0.90 + (i % 4) * 0.12
        wrap_frames: set[int] = set()
        c0 = win0 + ((i * 5) % dur)
        while c0 < win1 - 2:
            c1 = min(win1, c0 + dur - 1)
            wrap_frames.add(c1)
            step = 3 if (c1 - c0) >= 6 else 2
            frames = list(range(c0, c1, step)) + [c1]
            for f in frames:
                dt = (f - c0) / float(C.FPS)
                hx, _, hz = C.tailhook_world_tip(float(f))
                lifted = is_scrape and (hz > 0.065 or 995 <= f <= 1085)
                x = hx - 0.06 - v_rel * dt
                y = y_off + vy * dt
                z_raw = hz + 0.015 + vz0 * dt - 4.9 * dt * dt
                if z_raw < 0.018:
                    z = 0.018 + 0.52 * (0.018 - z_raw)
                    vz_eff = abs(vz0 - 9.8 * dt) * 0.52
                else:
                    z = z_raw
                    vz_eff = vz0 - 9.8 * dt
                fade = 0.0001 if lifted else (1.0 if f < c1 else 0.002)
                spk.location = Vector((x, y, -1.5 if lifted else z))
                spk.rotation_euler = Euler((0.0, -math.atan2(vz_eff, math.hypot(v_rel, vy)), math.atan2(vy, -v_rel)), "XYZ")
                spk.scale = (l_sc * fade, r_sc * fade, r_sc * fade)
                for prop in ("location", "rotation_euler", "scale"):
                    spk.keyframe_insert(prop, frame=f)
            c0 += dur
        SA.keyframe_visibility(spk, scrape_vis if is_scrape else [(win0, win1)], total_frames=C.TOTAL_FRAMES)
        _set_constant_wrap_keys(spk, wrap_frames)

    # Keyed dynamic amber spark point light tracking active tailhook wake (suppressed when hook lifted > 0.065m)
    sp_l = vfx["spark_light"]
    for fi in sorted({1, 430, 980, 995, 1038, 1085, 1100, 1441, C.TOTAL_FRAMES} | set(range(432, 1188, 12)) | set(range(1188, 1441, 4))):
        ff = float(fi)
        hx, _, hz = C.tailhook_world_tip(ff)
        sp_l.location = Vector((hx - 0.35, -0.35, max(0.14, hz + 0.12)))
        if 1188 <= fi <= 1420:
            flicker = 0.72 + 0.28 * abs(math.sin(ff * 0.93) * math.cos(ff * 0.41))
            energy = (190.0 + 130.0 * flicker) * (1.0 - 0.35 * C.smoothstep(1340.0, 1420.0, ff))
        elif 432 <= fi < 1188:
            energy = 0.0 if (hz > 0.065 or 995 <= fi <= 1085) else (50.0 + 30.0 * abs(math.sin(ff * 0.67)))
        elif 1420 < fi <= 1440:
            energy = C.lerp(140.0, 0.0, C.smoothstep(1420.0, 1440.0, ff))
        else:
            energy = 0.0
        sp_l.data.energy = energy
        sp_l.keyframe_insert("location", frame=fi)
        sp_l.data.keyframe_insert("energy", frame=fi)


def build_hydraulic_pressure_arrows(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build 5 bold sculpted 3D double-chevron glowing directional pressure arrows inside/beside Mk 7 chamber."""
    bm = bmesh.new()
    rot_y_neg = Matrix.Rotation(-math.pi * 0.5, 4, "Y")
    # Bold shaft + rear chevron flare + prominent sharp arrowhead cone pointing -X toward metered control valve
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.056, radius2=0.056, depth=0.44, matrix=Matrix.Translation((-0.18, 0.0, 0.0)) @ rot_y_neg)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.120, radius2=0.048, depth=0.18, matrix=Matrix.Translation((-0.02, 0.0, 0.0)) @ rot_y_neg)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.165, radius2=0.006, depth=0.36, matrix=Matrix.Translation((-0.56, 0.0, 0.0)) @ rot_y_neg)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("VFX_Mk7_HydArrow_Mesh")
    me.materials.append(mats["hydraulic_arrow"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    arrows: list[Any] = []
    for i in range(5):
        obj = bpy.data.objects.new(f"VFX_Mk7_HydArrow_{i}", me)
        obj.visible_shadow = False
        col.objects.link(obj)
        arrows.append(obj)
    return arrows


def animate_xray_and_hyd_arrows(arrows: list[Any], mats: dict[str, Any]) -> None:
    """Animate crystal-clear flight-deck X-ray fade & bold golden directional pressure arrows into brass valve."""
    xray_nodes = []
    for key in ("flight_deck_nonskid", "deck_paint_white", "deck_paint_yellow", "deck_paint_red", "padeye_steel"):
        m = mats.get(key)
        if m and m.use_nodes and (n := m.node_tree.nodes.get("Deck_XRay_Factor")) is not None:
            xray_nodes.append(n)
    x_kfs = sorted({1, 1400, 1405, 1448, 1705, 1758, C.TOTAL_FRAMES} | set(range(1405, 1452, 3)) | set(range(1702, 1762, 3)))
    for fi in x_kfs:
        val = C.deck_xray_factor(float(fi))
        for n in xray_nodes:
            n.outputs[0].default_value = val
            n.outputs[0].keyframe_insert("default_value", frame=fi)

    if (an := mats["hydraulic_arrow"].node_tree.nodes.get("Hyd_Arrow_Glow")) is not None:
        for fi in sorted({1, 1405, 1445, 1584, 1705, 1758, C.TOTAL_FRAMES}):
            xr = C.deck_xray_factor(float(fi))
            psi_k = max(0.85, C.hydraulic_pressure_psi(float(fi)) / 4200.0)
            an.outputs[0].default_value = 5.8 * xr * psi_k
            an.outputs[0].keyframe_insert("default_value", frame=fi)

    # Stream 5 bold glowing directional chevron arrows proudly along cutaway bore -> brass orifice valve (X=18.35)
    win0, win1, cycle_f = 1412, 1754, 48
    for idx, arr in enumerate(arrows):
        wrap_frames: set[int] = set()
        phase0 = (idx * cycle_f) // len(arrows)
        for fi in range(win0, win1 + 1, 2):
            age = (fi - win0 + phase0) % cycle_f
            u = age / float(cycle_f)
            if age >= cycle_f - 2:
                wrap_frames.add(fi)
            px = C.mk7_piston_x(float(fi))
            x_start = max(19.6, px - 0.36)
            if u < 0.74:
                s = u / 0.74
                x = C.lerp(x_start, 18.46, s)
                y = -0.38 - 0.05 * (idx % 2)
                z = C.MK7_Z + 0.24 + 0.06 * ((idx % 3) - 1)
                pitch = 0.0
            else:
                s = (u - 0.74) / 0.26
                x = C.lerp(18.46, 18.35, s)
                y = -0.40
                z = C.lerp(C.MK7_Z + 0.26, C.MK7_Z + 0.88, s)
                pitch = math.radians(90.0 * s)  # Curves sharply UP into brass metered valve!
            sc = 1.24 * C.deck_xray_factor(float(fi)) * (max(0.0, math.sin(math.pi * C.clamp(u, 0.04, 0.96))) ** 0.30)
            arr.location = Vector((x, y, z))
            arr.rotation_euler = Euler((0.0, pitch, 0.0), "XYZ")
            arr.scale = (sc, sc, sc)
            for prop in ("location", "rotation_euler", "scale"):
                arr.keyframe_insert(prop, frame=fi)
        SA.keyframe_visibility(arr, [(win0, win1)], total_frames=C.TOTAL_FRAMES)
        _set_constant_wrap_keys(arr, wrap_frames)

