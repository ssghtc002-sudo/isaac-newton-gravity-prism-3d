"""hero_crossbow_bolt_vfx.py — Sleek Helical Carbon Bolt, Spare Bolts & Realistic Ballistic/Impact VFX (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import crossbow_env as ENV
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
    """Build sleek CNC carbon bolt (`+X` forward, visible from f=445 in latch cutaway), flight spin & 1260 tracking rim."""
    bolt_root = bpy.data.objects.new("Hero_Crossbow_BoltRoot", None)
    bolt_root.empty_display_type, bolt_root.empty_display_size = "PLAIN_AXES", 0.08
    col.objects.link(bolt_root)

    bolt_mesh = BM_BOLT.build_sleek_hero_bolt(col, mats, bolt_root, name="Hero_Bolt_CNC")

    # Dedicated moving specular rim light on bolt_root for crisp 1260 broadhead & woven carbon-shaft rim catch
    ld = bpy.data.lights.new("Light_Bolt_FlightRim", type="AREA")
    ld.energy, ld.color, ld.size = 36.0, (1.0, 0.96, 0.88), 0.28
    if hasattr(ld, "spread"):
        ld.spread = math.radians(46.0)
    rim_obj = bpy.data.objects.new("Light_Bolt_FlightRim", ld)
    rim_obj.parent = bolt_root
    rim_obj.location = Vector((0.60, -0.22, 0.18))
    rim_obj.rotation_euler = (Vector((0.50, 0.0, 0.0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
    for attr, val in (("visible_camera", False), ("visible_diffuse", True), ("visible_glossy", True)):
        if hasattr(rim_obj, attr):
            setattr(rim_obj, attr, val)
    col.objects.link(rim_obj)
    SA.keyframe_visibility(rim_obj, ((223, 444), (C.EV["bolt_muzzle_exit"] - 2, C.EV["target_bullseye_hit"] - 10)), total_frames=C.TOTAL_FRAMES)

    # Animate hero bolt: visible seated on rail from f=1 (0312!) -> flat ballistic flight -> crisp 1464 bolt-tail vibration
    dense = ((C.EV["limb_snap_start"] - 2, C.EV["bolt_muzzle_exit"] + 45), (C.EV["target_bullseye_hit"] - 4, C.TOTAL_FRAMES))
    frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)
    f_exit, f_hit = float(C.EV["bolt_muzzle_exit"]), float(C.EV["target_bullseye_hit"])
    for f in frames:
        ff = float(f)
        bp = C.bolt_pose_at(ff)
        loc = Vector(bp["nock"])
        pitch_deg, yaw_deg, roll_deg = 0.0, 0.0, 0.0
        if f_exit < ff < f_hit:
            u = C.clamp((ff - f_exit) / max(1.0, f_hit - f_exit), 0.0, 1.0)
            pitch_deg, roll_deg = 0.75 * u, 4320.0 * u
        elif ff >= f_hit:
            dt = (ff - f_hit) / float(C.FPS)
            extra_embed = 0.018 * (1.0 - math.exp(-dt * 24.0))
            pitch_deg = 4.8 * math.exp(-dt * 3.4) * math.sin(dt * 115.0)
            yaw_deg = 2.4 * math.exp(-dt * 3.8) * math.cos(dt * 124.0)
            roll_deg = 4320.0
            rot_q = Euler((0.0, math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ").to_matrix()
            tip_anchor = Vector((bp["nock"][0] + C.BOLT_LENGTH_M + extra_embed, 0.0, bp["nock"][2]))
            loc = tip_anchor - (rot_q @ Vector((C.BOLT_LENGTH_M, 0.0, 0.0)))
        bolt_root.location = loc
        bolt_root.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
        bolt_root.keyframe_insert("location", frame=f)
        bolt_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bolt_root, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bolt_mesh, ((1, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    # ZERO stray parked/parented spare bolt copies (only single active Hero_Bolt_CNC exists in-world)
    return {"bolt_root": bolt_root, "bolt_mesh": bolt_mesh, "spares": []}


def _build_sear_and_string_vfx(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Calmed Fresnel molten-amber latch highlight (0510/0960), feathered micro-flash + 14 curved micro-sparks, & snap whip ribbons (1146)."""
    for mat_k, node_k, pk1, pk2 in (
        ("hardened_steel_sear", "Pulse_Emit", 1.80, 2.80),
        ("spring_steel", "Sear_Pulse_Emit", 0.35, 0.75),
        ("contact_amber_highlight", "Contact_Pulse_Emit", 1.80, 2.80),
    ):
        vp = mats[mat_k].node_tree.nodes.get(node_k) if mat_k in mats else None
        if vp is not None:
            SA.animate_highlight_pulse(vp, C.EV["latch_clack_lock"] - 16, C.EV["latch_clack_lock"] + 24, C.EV["latch_clack_lock"] + 135, peak_val=pk1)
            SA.animate_highlight_pulse(vp, C.EV["trigger_sear_drop"] - 12, C.EV["trigger_sear_drop"] + 10, C.EV["trigger_sear_drop"] + 58, peak_val=pk2)

    f_drop = C.EV["trigger_sear_drop"]
    # Thin feathered transparent Fresnel micro-flash right at sear-latch notch (alpha <= 0.32, sear gap 100% visible!)
    bm_sh = bmesh.new(); bmesh.ops.create_uvsphere(bm_sh, u_segments=20, v_segments=14, radius=0.0085)
    sear_halo = _make_mesh(col, "VFX_SearReleaseHalo", bm_sh, mats["sear_release_flash"], parent=hero_root, smooth=True)
    sear_halo.location = Vector((-0.080, -0.005, -0.026))
    for fr, sc in ((f_drop - 1, 0.25), (f_drop + 8, 0.90), (f_drop + 22, 0.35)):
        sear_halo.scale = (sc, sc * 0.45, sc); sear_halo.keyframe_insert("scale", frame=fr)
    SA.keyframe_visibility(sear_halo, ((f_drop - 1, f_drop + 22),), total_frames=C.TOTAL_FRAMES)
    v_sf = mats["sear_release_flash"].node_tree.nodes.get("Sear_Flash_Strength")
    if v_sf is not None:
        SA.animate_highlight_pulse(v_sf, f_drop - 1, f_drop + 9, f_drop + 22, peak_val=1.0)

    # 14 fine tapered glowing metal micro-sparks arcing out of the sear-latch shear gap
    sear_sparks: list[Any] = [sear_halo]
    for i in range(14):
        ln = 0.0038 + 0.0032 * ((i * 5) % 4) / 3.0
        bm_ss = bmesh.new()
        bmesh.ops.create_cone(bm_ss, cap_ends=True, segments=6, radius1=0.00022, radius2=0.00004, depth=ln, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        ss = _make_mesh(col, f"VFX_SearSpark_{i + 1:02d}", bm_ss, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        ang_z = math.radians(-58.0 + 108.0 * (i / 13.0) + (4.0 if i % 2 else -4.0))
        spd = 0.014 + 0.020 * ((i * 7 % 11) / 10.0)
        dy_s = -0.003 - 0.005 * ((i * 3) % 4) / 3.0
        s0, s1 = f_drop + (i % 4), f_drop + 13 + (i % 5)
        p0 = Vector((-0.080, -0.005, -0.027))
        def _st(fr: float, a=p0, az=ang_z, sp=spd, dy=dy_s, t0=s0, t1=s1) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            u = C.clamp((fr - t0) / max(1.0, t1 - t0), 0.0, 1.0)
            px = a.x + sp * math.cos(az) * u
            py = a.y + dy * u
            pz = a.z + sp * math.sin(az) * u - 0.0065 * u * u
            vx, vz = sp * math.cos(az), sp * math.sin(az) - 0.013 * u
            return (px, py, pz), (0.0, -math.atan2(vz, max(1e-4, vx)), math.atan2(dy, max(1e-4, abs(vx))))
        SA.animate_world_handoff(ss, _st, [s0, s0 + 3, (s0 + s1) // 2, s1 - 3, s1], interp="LINEAR", vis_windows=((s0, s1),), total_frames=C.TOTAL_FRAMES)
        sear_sparks.append(ss)

    # 4 ultra-delicate, feather-soft UV-mapped aerodynamic slipstream ribbons trailing cleanly behind sweeping bowstring wings (ZERO cam whiskers, ZERO rail/stencil crossing!)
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
            c_v = bm_s.verts.new(p + Vector((0.0, 0.0, 0.0018)))
            l_v = bm_s.verts.new(p - lat * w - Vector((0.0, 0.0, 0.0012)))
            r_v = bm_s.verts.new(p + lat * w - Vector((0.0, 0.0, 0.0012)))
            rows.append((l_v, c_v, r_v))
        for i in range(len(rows) - 1):
            u0, u1 = i / max(1.0, float(len(rows) - 1)), (i + 1) / max(1.0, float(len(rows) - 1))
            for a0, b0, a1, b1, v0, v1 in (
                (rows[i][0], rows[i][1], rows[i + 1][0], rows[i + 1][1], 0.0, 0.5),
                (rows[i][1], rows[i][2], rows[i + 1][1], rows[i + 1][2], 0.5, 1.0),
            ):
                f_q = bm_s.faces.new((a0, a1, b1, b0))
                for lp, uv_c in zip(f_q.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_l].uv = uv_c

    whip_ribbons: list[Any] = []
    for side_lbl, sy in (("L", +1.0), ("R", -1.0)):
        bm_wr = bmesh.new(); uv_wr = bm_wr.loops.layers.uv.new("UVMap")
        # 2 ribbons per wing (4 total): inner mid-string wake & outer near-tip wake, strictly |Y|=0.155..0.320m (clear of cams & stencil!)
        for x0, x1, y0, y1, dz, hw in (
            (0.068, 0.196, 0.158, 0.186, +0.004, 0.011),
            (0.140, 0.236, 0.258, 0.304, -0.003, 0.013),
        ):
            pts = [Vector((C.lerp(x0, x1, ix / 17.0), sy * (C.lerp(y0, y1, ix / 17.0) + 0.005 * math.sin(math.pi * ix / 17.0)), dz + 0.002 * math.sin(math.pi * ix / 17.0))) for ix in range(18)]
            _add_slip_ribbon(bm_wr, uv_wr, pts, hw)
        bmesh.ops.recalc_face_normals(bm_wr, faces=list(bm_wr.faces))
        wr_obj = _make_mesh(col, f"VFX_StringSlipstream_{side_lbl}", bm_wr, whip_mat, parent=hero_root, smooth=True)
        SA.keyframe_visibility(wr_obj, ((f_snap + 2, f_snap + 22),), total_frames=C.TOTAL_FRAMES)
        whip_ribbons.append(wr_obj)
    str_whip = whip_ribbons[0]

    # Multi-harmonic standing-wave bowstring vibration blur fan between braced limb tips after whip snap
    bm_vb = bmesh.new()
    ny, nx = 28, 8
    verts: list[list[Any]] = []
    for iy in range(ny + 1):
        u = -1.0 + 2.0 * (iy / float(ny))
        y = u * 0.402
        amp_x = 0.064 * max(0.0, 1.0 - u * u) * (1.0 + 0.18 * abs(math.sin(math.pi * u)))
        row = []
        for ix in range(nx + 1):
            v = -1.0 + 2.0 * (ix / float(nx))
            x = C.STRING_BRACE_X + v * amp_x
            z = 0.011 * math.sin(v * math.pi * 0.85) * math.cos(u * math.pi * 1.5) * max(0.0, 1.0 - u * u)
            row.append(bm_vb.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm_vb.faces.new((verts[iy][ix], verts[iy + 1][ix], verts[iy + 1][ix + 1], verts[iy][ix + 1]))
    bmesh.ops.recalc_face_normals(bm_vb, faces=list(bm_vb.faces))
    vib_blur = _make_mesh(col, "VFX_Bowstring_VibBlur", bm_vb, mats["bowstring_vibration_blur"], parent=hero_root, smooth=True)
    SA.keyframe_visibility(vib_blur, ((f_brace - 4, f_brace + 82),), total_frames=C.TOTAL_FRAMES)
    v_vb = mats["bowstring_vibration_blur"].node_tree.nodes.get("String_Blur_Opacity")
    if v_vb is not None:
        SA.animate_highlight_pulse(v_vb, f_brace - 4, f_brace + 6, f_brace + 78, peak_val=0.82)

    # Subtle rail friction sparks streaking down anodized aluminum rail during launch
    sparks: list[Any] = []
    for i in range(8):
        bm_sp = bmesh.new()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=8, radius1=0.0008, radius2=0.00020, depth=0.020, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        sp = _make_mesh(col, f"VFX_RailSpark_{i + 1:02d}", bm_sp, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        f0, f1 = f_snap + 4 + (i * 4), f_snap + 18 + (i * 4)
        ang_y = math.radians(-10.0 - (i % 4) * 4.0)
        dy_s = -0.012 + 0.024 * ((i * 37 % 11) / 10.0)
        sp.rotation_euler = Euler((0.0, ang_y, dy_s * 4.0), "XYZ")
        p_start = Vector((C.lerp(0.02, 0.34, i / 7.0), dy_s * 0.35, 0.006))
        p_end = p_start + Vector((0.26 + 0.04 * (i % 3), dy_s * 2.2, 0.028 + 0.010 * (i % 4)))
        SA.animate_world_handoff(sp, lambda fr, a=p_start, b=p_end, s0=f0, s1=f1: C.lerp3(a, b, C.clamp((fr - s0) / max(1.0, s1 - s0), 0.0, 1.0)),
                                 [f0, (f0 + f1) // 2, f1], interp="LINEAR", vis_windows=((f0, f1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)
    return {"sear_sparks": sear_sparks, "whip_ribbons": [*whip_ribbons, str_whip], "vib_blur": vib_blur, "sparks": sparks}


def _animate_target_recoil(f_hit: int) -> None:
    """Apply realistic damped recoil kick & backward tripod rock to `Env_ArcheryTarget_Hero` at `f=1442`."""
    target_root = bpy.data.objects.get("Env_ArcheryTarget_Hero")
    if target_root is None:
        return
    base_loc, base_rot = target_root.location.copy(), target_root.rotation_euler.copy()
    frames = [1, f_hit - 1, f_hit] + list(range(f_hit + 2, min(C.TOTAL_FRAMES, f_hit + 96), 3)) + [C.TOTAL_FRAMES]
    for f in sorted(set(frames)):
        if f <= f_hit:
            target_root.location, target_root.rotation_euler = base_loc.copy(), base_rot.copy()
        else:
            dt = (f - f_hit) / float(C.FPS)
            atk = 1.0 - math.exp(-dt * 30.0)
            dx = 0.016 * atk * math.exp(-dt * 5.6) * (0.42 + 0.58 * math.cos(dt * 18.0))
            tilt = -math.radians(2.1) * atk * math.exp(-dt * 5.2) * (0.38 + 0.62 * math.cos(dt * 16.5))
            target_root.location = Vector((base_loc.x + dx, base_loc.y, base_loc.z))
            target_root.rotation_euler = Euler((base_rot.x + tilt, base_rot.y, base_rot.z), "XYZ")
        target_root.keyframe_insert("location", frame=f)
        target_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(target_root, interp="BEZIER", handle_type="AUTO_CLAMPED")


def _build_flight_and_impact_vfx(col: Any, mats: dict[str, Any], bolt_root: Any) -> dict[str, Any]:
    """Helical air-vortex wake (1260), subtle dust & razor-sharp fine straw fibers + tiny paper shards bursting out of bullseye (1464)."""
    f_snap, f_exit, f_hit = C.EV["limb_snap_start"], C.EV["bolt_muzzle_exit"], C.EV["target_bullseye_hit"]
    tx, ty, tz = C.TARGET_POS

    # 1. Three slender crisp helical air-vortex ribbons trailing off spinning helical vanes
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
    SA.keyframe_visibility(slip, ((f_snap + 6, f_hit + 2),), total_frames=C.TOTAL_FRAMES)
    v_sl = mats["bolt_slipstream_ribbon"].node_tree.nodes.get("Slipstream_Opacity")
    if v_sl is not None:
        for fr, val in ((f_snap, 0.0), (f_snap + 12, 0.28), (f_exit, 0.34), (f_hit - 2, 0.30), (f_hit + 2, 0.0)):
            v_sl.outputs[0].default_value = val; v_sl.outputs[0].keyframe_insert("default_value", frame=fr)

    # 2. Subtle fine warm straw-chaff wisp strictly around impact entry (max_op=0.07)
    dust_plumes: list[Any] = []
    for idx, (dx0, dx1, delay) in enumerate(((-0.018, -0.052, 0), (-0.024, -0.070, 4))):
        bm_d = bmesh.new(); bmesh.ops.create_grid(bm_d, x_segments=12, y_segments=12, size=0.10)
        for v in bm_d.verts:
            py, pz = v.co.x, v.co.y
            v.co = Vector((0.008 * math.sin(py * 28.0 + idx) * math.cos(pz * 28.0), py, pz))
        bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces))
        dp = _make_mesh(col, f"VFX_Target_StrawDust_{idx + 1:02d}", bm_d, mats["target_straw_burst_dust"], smooth=True)
        for fr, loc_x, sc in ((f_hit + delay, tx + dx0, 0.50), (f_hit + delay + 14, tx + C.lerp(dx0, dx1, 0.55), 0.85), (f_hit + delay + 34, tx + dx1, 1.00)):
            dp.location, dp.scale = Vector((loc_x, ty, tz)), (sc, sc, sc)
            dp.keyframe_insert("location", frame=fr); dp.keyframe_insert("scale", frame=fr)
        SA.keyframe_visibility(dp, ((f_hit + delay, min(C.TOTAL_FRAMES, f_hit + delay + 46)),), total_frames=C.TOTAL_FRAMES)
        dust_plumes.append(dp)
    v_sd = mats["target_straw_burst_dust"].node_tree.nodes.get("Straw_Dust_Opacity")
    if v_sd is not None:
        for fr, val in ((f_hit, 0.0), (f_hit + 4, 0.07), (f_hit + 22, 0.05), (f_hit + 46, 0.0)):
            v_sd.outputs[0].default_value = val; v_sd.outputs[0].keyframe_insert("default_value", frame=fr)

    # 3. 56 razor-sharp fine golden straw fibers spraying radially directly out of the yellow bullseye hole (NO blurry bottom clumps!)
    fibers: list[Any] = []
    f_frames = list(range(f_hit, C.TOTAL_FRAMES + 1, 4)) + [C.TOTAL_FRAMES]
    for i in range(56):
        bm_fb = bmesh.new()
        r_base = 0.00052 + 0.00038 * ((i * 5 % 7) / 6.0)
        ln = 0.026 + 0.032 * ((i * 11 % 9) / 8.0)
        az = (2.0 * math.pi * i) / 56.0 + 0.13 * (i % 5)
        r_dir = Vector((-0.55 - 0.35 * (i % 3) / 2.0, math.cos(az), math.sin(az))).normalized()
        bmesh.ops.create_cone(bm_fb, cap_ends=True, segments=6, radius1=r_base, radius2=r_base * 0.25, depth=ln, matrix=r_dir.to_track_quat("Z", "Y").to_matrix().to_4x4())
        fb = _make_mesh(col, f"VFX_StrawFiber_{i + 1:02d}", bm_fb, mats["straw_target_coiled"], smooth=False)
        f0_i = f_hit + (i % 3) * 4
        spd = 0.34 + 0.72 * ((i * 13 % 17) / 16.0)
        vx, vy, vz = -0.30 - 0.42 * ((i * 7 % 11) / 10.0), spd * math.cos(az), spd * math.sin(az) + 0.14
        spin = (1.6 + (i % 5) * 0.3, -1.4 - (i % 4) * 0.3, 1.8 + (i % 3) * 0.4)
        def _traj(fr: float, v_=(vx, vy, vz), sp_=spin, fs=f0_i) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            dt = max(0.0, (fr - float(fs)) / float(C.FPS))
            dr = (1.0 - math.exp(-dt * 4.8)) / 4.8
            return (tx - 0.012 + v_[0] * dr, ty + v_[1] * dr, max(C.GROUND_Z + 0.012, tz + v_[2] * dr - 0.85 * dt * dt)), (sp_[0] * dt, sp_[1] * dt, sp_[2] * dt)
        SA.animate_world_handoff(fb, _traj, [f for f in f_frames if f >= f0_i] or [C.TOTAL_FRAMES], interp="LINEAR", vis_windows=((f0_i, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        fibers.append(fb)

    # 4. 26 crisp tiny torn bullseye paper shards (2.6-5.2mm sharp triangles/quads) spraying radially right around the bullseye hole
    paper_shreds: list[Any] = []
    for i in range(26):
        bm_ps = bmesh.new()
        w, h = 0.0026 + 0.0022 * (i % 3), 0.0032 + 0.0024 * ((i * 3) % 4)
        v0, v1 = bm_ps.verts.new((-w * 0.5, 0.0, -h * 0.4)), bm_ps.verts.new((w * 0.55, 0.0005, -h * 0.3))
        v2, v3 = bm_ps.verts.new((w * 0.20, -0.0006, h * 0.55)), bm_ps.verts.new((-w * 0.40, 0.0004, h * 0.35))
        bm_ps.faces.new((v0, v1, v2, v3))
        ps = _make_mesh(col, f"VFX_PaperShred_{i + 1:02d}", bm_ps, mats["target_bullseye_face"], smooth=False)
        f0_i = f_hit + (i % 4) * 3
        az = (2.0 * math.pi * i) / 26.0 + 0.21 * (i % 3)
        spd = 0.26 + 0.56 * ((i * 11 % 13) / 12.0)
        vx, vy, vz = -0.24 - 0.32 * ((i * 5 % 7) / 6.0), spd * math.cos(az), spd * math.sin(az) + 0.12
        spin = (2.4 + (i % 5) * 0.4, -2.2 - (i % 4) * 0.4, 2.8 + (i % 3) * 0.5)
        def _ptraj(fr: float, v_=(vx, vy, vz), sp_=spin, fs=f0_i) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            dt = max(0.0, (fr - float(fs)) / float(C.FPS))
            dr = (1.0 - math.exp(-dt * 5.6)) / 5.6
            return (tx - 0.014 + v_[0] * dr, ty + v_[1] * dr, max(C.GROUND_Z + 0.012, tz + v_[2] * dr - 0.65 * dt * dt)), (sp_[0] * dt, sp_[1] * dt, sp_[2] * dt)
        SA.animate_world_handoff(ps, _ptraj, [f for f in f_frames if f >= f0_i] or [C.TOTAL_FRAMES], interp="LINEAR", vis_windows=((f0_i, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        paper_shreds.append(ps)

    _animate_target_recoil(f_hit)
    return {"slipstream": slip, "dust_plumes": dust_plumes, "fibers": fibers, "paper_shreds": paper_shreds}


def build_bolt_and_vfx(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble sleek CNC carbon bolt, bench spares & realistic ballistic/straw/paper impact VFX (ZERO metal target sparks!)."""
    hero_root = crossbow_info["hero_root"]
    bolt_info = _build_hero_and_spare_bolts(col, mats, hero_root)
    sear_vfx = _build_sear_and_string_vfx(col, mats, hero_root)
    flight_vfx = _build_flight_and_impact_vfx(col, mats, bolt_info["bolt_root"])
    print(f"[Bolt & VFX] Sleek CNC helical bolt + {len(bolt_info['spares'])} bench spares + {len(flight_vfx['fibers'])} sharp straw fibers + {len(flight_vfx['paper_shreds'])} torn paper shards ready.", flush=True)
    return {**bolt_info, **sear_vfx, **flight_vfx}
