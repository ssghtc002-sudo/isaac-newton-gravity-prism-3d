"""hero_crossbow_bolt_vfx.py — Sleek Helical Carbon Bolt, Kinetic Launch Surge & Aar-Paar Flight VFX (<= 290 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import hero_crossbow_bolt_mesh as BM_BOLT
import studio_animation as SA


def _make_mesh(col: Any, name: str, bm: Any, mat: Any, parent: Any = None, smooth: bool = True) -> Any:
    """Finalize BMesh with material appended BEFORE `to_mesh` (Blender 5.3 safe)."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_hero_and_spare_bolts(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Build sleek CNC carbon bolt (`+X` forward), continuous ballistic spin & aar-paar pass-through trajectory."""
    bolt_root = bpy.data.objects.new("Hero_Crossbow_BoltRoot", None)
    bolt_root.empty_display_type, bolt_root.empty_display_size = "PLAIN_AXES", 0.08
    col.objects.link(bolt_root)
    bolt_mesh = BM_BOLT.build_sleek_hero_bolt(col, mats, bolt_root, name="Hero_Bolt_CNC")

    # Dedicated moving specular rim light on bolt_root for crisp broadhead & carbon-shaft rim catch
    ld = bpy.data.lights.new("Light_Bolt_FlightRim", type="AREA")
    ld.energy, ld.color, ld.size = 42.0, (1.0, 0.96, 0.88), 0.30
    if hasattr(ld, "spread"):
        ld.spread = math.radians(48.0)
    rim_obj = bpy.data.objects.new("Light_Bolt_FlightRim", ld)
    rim_obj.parent = bolt_root
    rim_obj.location = Vector((0.60, -0.22, 0.18))
    rim_obj.rotation_euler = (Vector((0.50, 0.0, 0.0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
    for attr, val in (("visible_camera", False), ("visible_diffuse", True), ("visible_glossy", True)):
        if hasattr(rim_obj, attr):
            setattr(rim_obj, attr, val)
    col.objects.link(rim_obj)
    SA.keyframe_visibility(rim_obj, ((C.EV["bolt_muzzle_exit"] - 2, C.EV["apple_exit_back"] + 6),), total_frames=C.TOTAL_FRAMES)

    # Animate hero bolt: rail seat -> explosive launch -> 305 mph flight -> slow-mo AAR-PAAR apple pierce -> clean exit!
    f_exit, f_hit, f_back = float(C.EV["bolt_muzzle_exit"]), float(C.EV["target_bullseye_hit"]), float(C.EV["apple_exit_back"])
    dense = ((C.BOLT_LOAD_START - 2, C.BOLT_LOAD_END + 2), (C.EV["limb_snap_start"] - 2, C.EV["bolt_muzzle_exit"] + 45), (C.EV["target_bullseye_hit"] - 6, C.EV["apple_exit_back"] + 20))
    frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)
    aim_pitch = -math.degrees(math.atan2(C.TARGET_POS[2] - C.RAIL_Z, max(0.5, (C.TARGET_POS[0] - C.APPLE_RADIUS_M - C.BOLT_LENGTH_M) - 0.560)))
    for f in frames:
        ff = float(f)
        bp = C.bolt_pose_at(ff)
        loc = Vector(bp["nock"])
        pitch_deg, roll_deg = 0.0, 0.0
        if f_exit < ff < f_hit:
            u = C.clamp((ff - f_exit) / max(1.0, f_hit - f_exit), 0.0, 1.0)
            pitch_deg, roll_deg = aim_pitch * (1.0 - 0.55 * u), 4320.0 * u
        elif f_hit <= ff <= f_back:
            u_p = C.clamp((ff - f_hit) / max(1.0, f_back - f_hit), 0.0, 1.0)
            pitch_deg, roll_deg = 0.0, 4320.0 + 360.0 * u_p
        elif ff > f_back:
            u_o = C.clamp((ff - f_back) / max(1.0, float(C.TOTAL_FRAMES) - f_back), 0.0, 1.0)
            pitch_deg, roll_deg = 1.4 * u_o, 4680.0 + 1800.0 * u_o
        bolt_root.location = loc
        bolt_root.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), 0.0), "XYZ")
        bolt_root.keyframe_insert("location", frame=f)
        bolt_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bolt_root, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bolt_mesh, ((C.BOLT_LOAD_START, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)  # V40: loaded AFTER cocking
    return {"bolt_root": bolt_root, "bolt_mesh": bolt_mesh, "spares": []}


def _build_sear_and_string_vfx(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Vivid golden latch/sear/spring highlights (0510/0960), sear micro-flash + 14 sparks & snap whip ribbons (1146)."""
    for mat_k, node_k, pk1, pk2 in (
        ("hardened_steel_sear", "Pulse_Emit", 7.50, 11.50),
        ("sear_lever_steel", "Sear_Lever_Emit", 5.50, 10.50),
        ("spring_steel", "Sear_Pulse_Emit", 3.20, 5.50),
        ("contact_amber_highlight", "Contact_Pulse_Emit", 8.50, 13.00),
    ):
        vp = mats[mat_k].node_tree.nodes.get(node_k) if mat_k in mats else None
        if vp is not None:
            SA.animate_highlight_pulse(vp, C.EV["latch_clack_lock"] - 24, C.EV["latch_clack_lock"] + 24, C.EV["latch_clack_lock"] + 165, peak_val=pk1)
            SA.animate_highlight_pulse(vp, C.EV["trigger_sear_drop"] - 22, C.EV["trigger_sear_drop"] + 10, C.EV["trigger_sear_drop"] + 95, peak_val=pk2)

    f_drop = C.EV["trigger_sear_drop"]
    bm_sh = bmesh.new(); bmesh.ops.create_uvsphere(bm_sh, u_segments=20, v_segments=14, radius=0.011)
    sear_halo = _make_mesh(col, "VFX_SearReleaseHalo", bm_sh, mats["sear_release_flash"], parent=hero_root, smooth=True)
    sear_halo.location = Vector((-0.080, -0.005, -0.026))
    for fr, sc in ((f_drop - 1, 0.30), (f_drop + 8, 1.15), (f_drop + 24, 0.40)):
        sear_halo.scale = (sc, sc * 0.45, sc); sear_halo.keyframe_insert("scale", frame=fr)
    SA.keyframe_visibility(sear_halo, ((f_drop - 1, f_drop + 24),), total_frames=C.TOTAL_FRAMES)
    v_sf = mats["sear_release_flash"].node_tree.nodes.get("Sear_Flash_Strength")
    if v_sf is not None:
        SA.animate_highlight_pulse(v_sf, f_drop - 1, f_drop + 9, f_drop + 24, peak_val=1.0)

    sear_sparks: list[Any] = [sear_halo]
    for i in range(14):
        ln = 0.0042 + 0.0036 * ((i * 5) % 4) / 3.0
        bm_ss = bmesh.new()
        bmesh.ops.create_cone(bm_ss, cap_ends=True, segments=6, radius1=0.00026, radius2=0.00005, depth=ln, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        ss = _make_mesh(col, f"VFX_SearSpark_{i + 1:02d}", bm_ss, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        ang_z = math.radians(-58.0 + 108.0 * (i / 13.0) + (4.0 if i % 2 else -4.0))
        spd = 0.015 + 0.022 * ((i * 7 % 11) / 10.0)
        dy_s = -0.003 - 0.005 * ((i * 3) % 4) / 3.0
        s0, s1 = f_drop + (i % 4), f_drop + 14 + (i % 5)
        p0 = Vector((-0.080, -0.005, -0.027))
        def _st(fr: float, a=p0, az=ang_z, sp=spd, dy=dy_s, t0=s0, t1=s1) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            u = C.clamp((fr - t0) / max(1.0, t1 - t0), 0.0, 1.0)
            px, py, pz = a.x + sp * math.cos(az) * u, a.y + dy * u, a.z + sp * math.sin(az) * u - 0.0065 * u * u
            vx, vz = sp * math.cos(az), sp * math.sin(az) - 0.013 * u
            return (px, py, pz), (0.0, -math.atan2(vz, max(1e-4, vx)), math.atan2(dy, max(1e-4, abs(vx))))
        SA.animate_world_handoff(ss, _st, [s0, s0 + 3, (s0 + s1) // 2, s1 - 3, s1], interp="LINEAR", vis_windows=((s0, s1),), total_frames=C.TOTAL_FRAMES)
        sear_sparks.append(ss)

    f_snap, f_brace = C.EV["limb_snap_start"], C.EV["limb_snap_start"] + 28
    whip_mat = mats.get("string_whip_streamline", mats["bolt_slipstream_ribbon"])

    def _add_slip_ribbon(bm_s: Any, uv_l: Any, pts: list[Vector], half_w: float) -> None:
        rows: list[tuple[Any, Any, Any]] = []
        up_v = Vector((0.0, 0.0, 1.0))
        for idx, p in enumerate(pts):
            u = idx / max(1.0, float(len(pts) - 1))
            w = half_w * (0.35 + 0.65 * math.sin(math.pi * C.clamp(u, 0.0, 1.0)))
            tang = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
            lat = tang.cross(up_v).normalized()
            rows.append((bm_s.verts.new(p - lat * w - Vector((0, 0, 0.0012))), bm_s.verts.new(p + Vector((0, 0, 0.0018))), bm_s.verts.new(p + lat * w - Vector((0, 0, 0.0012)))))
        for i in range(len(rows) - 1):
            u0, u1 = i / max(1.0, float(len(rows) - 1)), (i + 1) / max(1.0, float(len(rows) - 1))
            for a0, b0, a1, b1, v0, v1 in ((rows[i][0], rows[i][1], rows[i + 1][0], rows[i + 1][1], 0.0, 0.5), (rows[i][1], rows[i][2], rows[i + 1][1], rows[i + 1][2], 0.5, 1.0)):
                f_q = bm_s.faces.new((a0, a1, b1, b0))
                for lp, uv_c in zip(f_q.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_l].uv = uv_c

    whip_ribbons: list[Any] = []
    for side_lbl, sy in (("L", +1.0), ("R", -1.0)):
        bm_wr = bmesh.new(); uv_wr = bm_wr.loops.layers.uv.new("UVMap")
        for x0, x1, y0, y1, dz, hw in ((0.068, 0.196, 0.158, 0.186, +0.004, 0.011), (0.140, 0.236, 0.258, 0.304, -0.003, 0.013)):
            pts = [Vector((C.lerp(x0, x1, ix / 17.0), sy * (C.lerp(y0, y1, ix / 17.0) + 0.005 * math.sin(math.pi * ix / 17.0)), dz + 0.002 * math.sin(math.pi * ix / 17.0))) for ix in range(18)]
            _add_slip_ribbon(bm_wr, uv_wr, pts, hw)
        bmesh.ops.recalc_face_normals(bm_wr, faces=list(bm_wr.faces))
        wr_obj = _make_mesh(col, f"VFX_StringSlipstream_{side_lbl}", bm_wr, whip_mat, parent=hero_root, smooth=True)
        SA.keyframe_visibility(wr_obj, ((f_snap + 2, f_snap + 24),), total_frames=C.TOTAL_FRAMES)
        whip_ribbons.append(wr_obj)

    bm_vb = bmesh.new()
    ny, nx = 28, 8
    verts = [[bm_vb.verts.new((C.STRING_BRACE_X + (-1.0 + 2.0 * ix / nx) * (0.064 * max(0.0, 1.0 - (-1.0 + 2.0 * iy / ny) ** 2)), (-1.0 + 2.0 * iy / ny) * 0.402,
                               0.011 * math.sin((-1.0 + 2.0 * ix / nx) * math.pi * 0.85) * math.cos((-1.0 + 2.0 * iy / ny) * math.pi * 1.5) * max(0.0, 1.0 - (-1.0 + 2.0 * iy / ny) ** 2)))
              for ix in range(nx + 1)] for iy in range(ny + 1)]
    for iy in range(ny):
        for ix in range(nx):
            bm_vb.faces.new((verts[iy][ix], verts[iy + 1][ix], verts[iy + 1][ix + 1], verts[iy][ix + 1]))
    bmesh.ops.recalc_face_normals(bm_vb, faces=list(bm_vb.faces))
    vib_blur = _make_mesh(col, "VFX_Bowstring_VibBlur", bm_vb, mats["bowstring_vibration_blur"], parent=hero_root, smooth=True)
    SA.keyframe_visibility(vib_blur, ((f_brace - 4, f_brace + 82),), total_frames=C.TOTAL_FRAMES)
    v_vb = mats["bowstring_vibration_blur"].node_tree.nodes.get("String_Blur_Opacity")
    if v_vb is not None:
        SA.animate_highlight_pulse(v_vb, f_brace - 4, f_brace + 6, f_brace + 78, peak_val=0.82)

    sparks: list[Any] = []
    for i in range(10):
        bm_sp = bmesh.new()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=8, radius1=0.0010, radius2=0.00022, depth=0.024, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        sp = _make_mesh(col, f"VFX_RailSpark_{i + 1:02d}", bm_sp, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        f0, f1 = f_snap + 2 + (i * 3), f_snap + 18 + (i * 3)
        dy_s = -0.014 + 0.028 * ((i * 37 % 11) / 10.0)
        sp.rotation_euler = Euler((0.0, math.radians(-10.0 - (i % 4) * 4.0), dy_s * 4.0), "XYZ")
        p_start = Vector((C.lerp(0.02, 0.36, i / 9.0), dy_s * 0.35, 0.006))
        p_end = p_start + Vector((0.28 + 0.04 * (i % 3), dy_s * 2.2, 0.030 + 0.010 * (i % 4)))
        SA.animate_world_handoff(sp, lambda fr, a=p_start, b=p_end, s0=f0, s1=f1: C.lerp3(a, b, C.clamp((fr - s0) / max(1.0, s1 - s0), 0.0, 1.0)),
                                 [f0, (f0 + f1) // 2, f1], interp="LINEAR", vis_windows=((f0, f1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)
    return {"sear_sparks": sear_sparks, "whip_ribbons": whip_ribbons, "vib_blur": vib_blur, "sparks": sparks}


def _build_flight_vfx(col: Any, mats: dict[str, Any], bolt_root: Any) -> dict[str, Any]:
    """Glowing kinetic launch surge sleeve (1146) & slender helical air-vortex ribbons along spinning bolt."""
    f_snap, f_exit, f_back = C.EV["limb_snap_start"], C.EV["bolt_muzzle_exit"], C.EV["apple_exit_back"]

    # 1. Feathered glowing amber-gold kinetic surge cone wrapping bolt during rail whip (f=1134..1225)
    bm_ks = bmesh.new()
    n_u, n_seg = 24, 20
    rings = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        x = C.lerp(-0.08, 0.54, u)
        rad = 0.012 + 0.018 * math.sin(math.pi * u) * (1.0 - 0.35 * u)
        rings.append([bm_ks.verts.new((x, rad * math.cos(2 * math.pi * k / n_seg), rad * math.sin(2 * math.pi * k / n_seg))) for k in range(n_seg)])
    for iu in range(n_u):
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_ks.faces.new((rings[iu][k], rings[iu + 1][k], rings[iu + 1][k2], rings[iu][k2]))
    bmesh.ops.recalc_face_normals(bm_ks, faces=list(bm_ks.faces))
    surge = _make_mesh(col, "VFX_BoltKineticSurge", bm_ks, mats["bolt_kinetic_surge"], parent=bolt_root, smooth=True)
    SA.keyframe_visibility(surge, ((f_snap - 2, f_exit + 6),), total_frames=C.TOTAL_FRAMES)
    v_ks = mats["bolt_kinetic_surge"].node_tree.nodes.get("Bolt_Surge_Strength")
    if v_ks is not None:
        SA.animate_highlight_pulse(v_ks, f_snap - 2, f_snap + 12, f_exit + 4, peak_val=8.2)

    # 2. Three slender helical air-vortex ribbons trailing off spinning helical vanes through flight & apple pierce
    bm_sr = bmesh.new()
    for rib in range(3):
        base_a = math.radians(rib * 120.0 + 30.0)
        prev = None
        for ix in range(36):
            u = ix / 35.0
            x, r = C.lerp(0.08, -0.64, u), C.lerp(0.013, 0.038, u ** 0.85)
            a, da = base_a + u * (5.6 * math.pi), C.lerp(0.088, 0.042, u)
            v0, v1 = bm_sr.verts.new((x, r * math.cos(a - da), r * math.sin(a - da))), bm_sr.verts.new((x, r * math.cos(a + da), r * math.sin(a + da)))
            if prev is not None: bm_sr.faces.new((prev[0], v0, v1, prev[1]))
            prev = (v0, v1)
    bmesh.ops.recalc_face_normals(bm_sr, faces=list(bm_sr.faces))
    slip = _make_mesh(col, "VFX_Bolt_Slipstream", bm_sr, mats["bolt_slipstream_ribbon"], parent=bolt_root, smooth=True)
    SA.keyframe_visibility(slip, ((f_snap + 6, f_back + 24),), total_frames=C.TOTAL_FRAMES)
    v_sl = mats["bolt_slipstream_ribbon"].node_tree.nodes.get("Slipstream_Opacity")
    if v_sl is not None:
        for fr, val in ((f_snap, 0.0), (f_snap + 12, 0.30), (f_exit, 0.34), (f_back, 0.28), (f_back + 24, 0.0)):
            v_sl.outputs[0].default_value = val; v_sl.outputs[0].keyframe_insert("default_value", frame=fr)
    return {"kinetic_surge": surge, "slipstream": slip}


def build_bolt_and_vfx(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble sleek CNC carbon bolt, vivid trigger/kinetic highlights & aerodynamic slipstream VFX."""
    hero_root = crossbow_info["hero_root"]
    bolt_info = _build_hero_and_spare_bolts(col, mats, hero_root)
    sear_vfx = _build_sear_and_string_vfx(col, mats, hero_root)
    flight_vfx = _build_flight_vfx(col, mats, bolt_info["bolt_root"])
    print("[Bolt & VFX] Sleek CNC bolt + golden latch/sear highlights + kinetic surge + aar-paar trajectory ready.", flush=True)
    return {**bolt_info, **sear_vfx, **flight_vfx}
