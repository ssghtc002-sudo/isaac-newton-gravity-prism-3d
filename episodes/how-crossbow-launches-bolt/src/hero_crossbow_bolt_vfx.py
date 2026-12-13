"""hero_crossbow_bolt_vfx.py — Hero Crossbow Bolt, Spare Bolts & 8 AgX Ballistic/Impact VFX (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_contract as C
import crossbow_env as ENV
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
BOLT_RAW_LEN_M = 0.5446
BOLT_SHAFT_SCALE = C.BOLT_LENGTH_M / BOLT_RAW_LEN_M  # Exact 0.500 m length matching crossbow_contract


def _strip_cameras_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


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


def _map_bolt_slots(mesh_obj: Any, mats: dict[str, Any]) -> None:
    """Wire `crossbow_bolt_hero.glb` material slots to smooth 2K carbon, stainless & crimson PBR."""
    slot_map = {
        "Carbon Fiber": mats["bolt_carbon_shaft"],
        "Klinge-Glatt": mats["bolt_stainless_broadhead"],
        "Klinge-rau": mats["bolt_stainless_broadhead"],
        "Alluminium-rot": mats["bolt_fletching_crimson"],
        "Nocke": mats["bolt_fletching_crimson"],
    }
    for idx, mat in enumerate(mesh_obj.data.materials):
        if mat is not None and mat.name in slot_map:
            mesh_obj.data.materials[idx] = slot_map[mat.name]


def _build_hero_and_spare_bolts(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Import hero carbon bolt (`+X` forward, nock at local X=0) + 5 instanced spares in quiver/bench."""
    bolt_root = bpy.data.objects.new("Hero_Crossbow_BoltRoot", None)
    bolt_root.empty_display_type, bolt_root.empty_display_size = "PLAIN_AXES", 0.08
    col.objects.link(bolt_root)

    glb_root = cc0.import_3d_asset(ASSETS_DIR / "crossbow_bolt_hero.glb", root_name="Hero_Bolt_GLB", collection=col, ground_z0=False)
    _strip_cameras_lights(glb_root)
    glb_root.parent = bolt_root
    # Local +Y is broadhead tip -> rot_z=-90 deg aligns tip to +X; shift +0.5*BOLT_LENGTH_M so nock=0.000
    glb_root.rotation_euler = Euler((0.0, 0.0, math.radians(-90.0)), "XYZ")
    glb_root.scale = (0.95, BOLT_SHAFT_SCALE, 0.95)
    glb_root.location = Vector((0.5 * C.BOLT_LENGTH_M, 0.0, 0.0))

    bolt_mesh = next(o for o in glb_root.children_recursive if o.type == "MESH")
    _map_bolt_slots(bolt_mesh, mats)

    # Crisp hi-vis orange half-moon string nock seated right at local X=0.006 for macro contrast
    bm_n = bmesh.new()
    rot_y = Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_n, cap_ends=True, segments=20, radius1=0.0046, radius2=0.0042, depth=0.014, matrix=Matrix.Translation((0.008, 0.0, 0.0)) @ rot_y)
    nock_cap = _make_mesh(col, "Hero_Bolt_HiVisNock", bm_n, mats["bolt_nock_hivis"], parent=bolt_root, smooth=True)

    # Animate hero bolt: Beat 2B loaded rail seat -> 305 mph vane spin -> broadhead-anchored 16.3cm bullseye quiver
    dense = ((C.EV["limb_snap_start"] - 2, C.EV["bolt_muzzle_exit"] + 16), (C.EV["target_bullseye_hit"] - 4, C.TOTAL_FRAMES))
    frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)
    f_exit, f_hit = float(C.EV["bolt_muzzle_exit"]), float(C.EV["target_bullseye_hit"])
    for f in frames:
        ff = float(f)
        bp = C.bolt_pose_at(ff)
        loc = Vector(bp["nock"])
        pitch_deg, yaw_deg, roll_deg = 0.0, 0.0, 0.0
        if f_exit < ff < f_hit:
            u = C.clamp((ff - f_exit) / max(1.0, f_hit - f_exit), 0.0, 1.0)
            pitch_deg, roll_deg = 0.48 * u, 540.0 * u
        elif ff >= f_hit:
            dt = (ff - f_hit) / float(C.FPS)
            extra_embed = 0.018 * (1.0 - math.exp(-dt * 24.0))
            pitch_deg = 4.4 * math.exp(-dt * 6.5) * math.sin(dt * 78.0)
            yaw_deg = 2.2 * math.exp(-dt * 7.2) * math.cos(dt * 86.0)
            roll_deg = 540.0
            rot_q = Euler((0.0, math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ").to_matrix()
            tip_anchor = Vector((bp["nock"][0] + C.BOLT_LENGTH_M + extra_embed, 0.0, bp["nock"][2]))
            loc = tip_anchor - (rot_q @ Vector((C.BOLT_LENGTH_M, 0.0, 0.0)))
        bolt_root.location = loc
        bolt_root.rotation_euler = Euler((math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)), "XYZ")
        bolt_root.keyframe_insert("location", frame=f)
        bolt_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bolt_root, interp="BEZIER", handle_type="AUTO_CLAMPED")
    # Loaded cleanly starting Beat 2B (zero string-through-bolt overlap in Beat 1; unobstructed latch in Beat 2A)
    for obj in (bolt_mesh, nock_cap):
        SA.keyframe_visibility(obj, ((683, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    # Keep 2 spare bolts resting neatly on distant outdoor timber bench (ZERO muzzle quiver clutter — clean single bolt silhouette!)
    spares: list[Any] = []
    bx, by, bz = ENV.BENCH_POS[0], ENV.BENCH_POS[1], ENV.BENCH_TOP_Z + 0.014
    for idx, (ox, oy, yaw) in enumerate(((-0.24, -0.08, -82.0), (-0.18, 0.04, -97.0))):
        sp = bolt_mesh.copy()
        sp.animation_data_clear(); sp.hide_render = sp.hide_viewport = False; sp.rotation_mode = "XYZ"
        sp.name, sp.location = f"Env_BenchSpareBolt_{idx + 1}", Vector((bx + ox, by + oy, bz))
        sp.rotation_euler, sp.scale = Euler((0.0, 0.0, math.radians(yaw)), "XYZ"), (0.95, BOLT_SHAFT_SCALE, 0.95)
        col.objects.link(sp); spares.append(sp)
    return {"bolt_root": bolt_root, "bolt_mesh": bolt_mesh, "nock_cap": nock_cap, "spares": spares}


def _build_sear_and_string_vfx(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Animate rolling-nut & sear amber-gold pulses, 5 micro sear sparks, string whip blur & rail friction sparks."""
    for mat_k, node_k, pk1, pk2 in (
        ("hardened_steel_sear", "Pulse_Emit", 1.85, 2.40),
        ("spring_steel", "Sear_Pulse_Emit", 1.45, 2.10),
    ):
        vp = mats[mat_k].node_tree.nodes.get(node_k)
        if vp is not None:
            SA.animate_highlight_pulse(vp, C.EV["latch_clack_lock"] - 14, C.EV["latch_clack_lock"] + 24, C.EV["latch_clack_lock"] + 96, peak_val=pk1)
            SA.animate_highlight_pulse(vp, C.EV["trigger_sear_drop"] - 18, C.EV["trigger_sear_drop"] + 6, C.EV["trigger_sear_drop"] + 48, peak_val=pk2)

    f_drop = C.EV["trigger_sear_drop"]
    sear_sparks: list[Any] = []
    for i in range(5):
        bm_ss = bmesh.new()
        bmesh.ops.create_cone(bm_ss, cap_ends=True, segments=6, radius1=0.0004, radius2=0.00012, depth=0.010, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        ss = _make_mesh(col, f"VFX_SearSpark_{i + 1:02d}", bm_ss, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        ang_p = math.radians(-35.0 + 18.0 * i)
        ss.rotation_euler = Euler((0.0, ang_p, math.radians(-12.0 + 6.0 * i)), "XYZ")
        p0 = Vector((-0.076, -0.005, -0.017))
        p1 = p0 + Vector((0.018 * math.cos(ang_p), -0.004, -0.018 * math.sin(ang_p)))
        SA.animate_world_handoff(
            ss, lambda fr, a=p0, b=p1, s0=f_drop, s1=f_drop + 5: C.lerp3(a, b, C.clamp((fr - s0) / max(1.0, s1 - s0), 0.0, 1.0)),
            [f_drop, f_drop + 2, f_drop + 5], interp="LINEAR", vis_windows=((f_drop, f_drop + 5),), total_frames=C.TOTAL_FRAMES,
        )
        sear_sparks.append(ss)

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
    f_snap = C.EV["limb_snap_start"]
    f_brace = f_snap + 44
    SA.keyframe_visibility(vib_blur, ((f_brace - 4, f_brace + 82),), total_frames=C.TOTAL_FRAMES)
    v_vb = mats["bowstring_vibration_blur"].node_tree.nodes.get("String_Blur_Opacity")
    if v_vb is not None:
        SA.animate_highlight_pulse(v_vb, f_brace - 4, f_brace + 6, f_brace + 78, peak_val=0.82)

    # Rail friction micro-sparks streaking forward during 447 fps rail acceleration
    sparks: list[Any] = []
    for i in range(12):
        bm_sp = bmesh.new()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=8, radius1=0.0010, radius2=0.00025, depth=0.024, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"))
        sp = _make_mesh(col, f"VFX_RailSpark_{i + 1:02d}", bm_sp, mats["rail_friction_sparks"], parent=hero_root, smooth=True)
        f0, f1 = f_snap + 4 + (i * 4), f_snap + 20 + (i * 4)
        ang_y = math.radians(-10.0 - (i % 5) * 4.5)
        dy_s = -0.014 + 0.028 * ((i * 37 % 11) / 10.0)
        sp.rotation_euler = Euler((0.0, ang_y, dy_s * 4.0), "XYZ")
        p_start = Vector((C.lerp(0.02, 0.34, i / 11.0), dy_s * 0.35, 0.006))
        p_end = p_start + Vector((0.28 + 0.04 * (i % 3), dy_s * 2.4, 0.032 + 0.012 * (i % 4)))
        SA.animate_world_handoff(sp, lambda fr, a=p_start, b=p_end, s0=f0, s1=f1: C.lerp3(a, b, C.clamp((fr - s0) / max(1.0, s1 - s0), 0.0, 1.0)),
                                 [f0, (f0 + f1) // 2, f1], interp="LINEAR", vis_windows=((f0, f1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)
    return {"sear_sparks": sear_sparks, "vib_blur": vib_blur, "sparks": sparks}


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
    """Build subtle Fresnel air-vortex ribbons, wake rings, flash, radial-feathered micro dust puff & 56 chaff/straw splinters."""
    f_launch, f_exit, f_hit = C.EV["bolt_rail_launch"], C.EV["bolt_muzzle_exit"], C.EV["target_bullseye_hit"]
    tx, ty, tz = C.TARGET_POS

    # 1. Three slender helical Fresnel air-vortex shear ribbons off spinning crimson vanes (ZERO thick white smoke body!)
    bm_sr = bmesh.new()
    for rib in range(3):
        base_a = math.radians(rib * 120.0 + 18.0)
        prev = None
        for ix in range(36):
            u = ix / 35.0
            x, r = C.lerp(0.11, -0.64, u), C.lerp(0.015, 0.040, u ** 0.85)
            a, da = base_a + u * (5.2 * math.pi), C.lerp(0.11, 0.055, u)
            v0 = bm_sr.verts.new((x, r * math.cos(a - da), r * math.sin(a - da)))
            v1 = bm_sr.verts.new((x, r * math.cos(a + da), r * math.sin(a + da)))
            if prev is not None:
                bm_sr.faces.new((prev[0], v0, v1, prev[1]))
            prev = (v0, v1)
    bmesh.ops.recalc_face_normals(bm_sr, faces=list(bm_sr.faces))
    slip = _make_mesh(col, "VFX_Bolt_Slipstream", bm_sr, mats["bolt_slipstream_ribbon"], parent=bolt_root, smooth=True)
    SA.keyframe_visibility(slip, ((f_launch + 8, f_hit + 2),), total_frames=C.TOTAL_FRAMES)
    v_sl = mats["bolt_slipstream_ribbon"].node_tree.nodes.get("Slipstream_Opacity")
    if v_sl is not None:
        for fr, val in ((f_launch + 8, 0.0), (f_exit, 0.18), (f_hit - 2, 0.16), (f_hit + 2, 0.0)):
            v_sl.outputs[0].default_value = val; v_sl.outputs[0].keyframe_insert("default_value", frame=fr)

    # 2. Four subtle feathered aerodynamic wake vortex rings
    wake_rings: list[Any] = []
    for idx, (wx, wf) in enumerate(((0.46, f_exit), (1.45, f_exit + 36), (4.65, f_exit + 108), (7.86, f_hit - 12))):
        bm_wr = bmesh.new()
        n_s, r_in, r_out = 36, 0.022, 0.072
        ring_a = [bm_wr.verts.new((-0.026, r_in * math.cos(2 * math.pi * k / n_s), r_in * math.sin(2 * math.pi * k / n_s))) for k in range(n_s)]
        ring_b = [bm_wr.verts.new((0.026, r_out * math.cos(2 * math.pi * k / n_s), r_out * math.sin(2 * math.pi * k / n_s))) for k in range(n_s)]
        for k in range(n_s):
            k2 = (k + 1) % n_s
            bm_wr.faces.new((ring_a[k], ring_b[k], ring_b[k2], ring_a[k2]))
        bmesh.ops.recalc_face_normals(bm_wr, faces=list(bm_wr.faces))
        wr = _make_mesh(col, f"VFX_Bolt_WakeRing_{idx + 1}", bm_wr, mats["bolt_wake_vortex_ring"], smooth=True)
        wr.location = Vector((wx, 0.0, C.RAIL_Z + 0.006 if idx < 2 else C.TARGET_POS[2]))
        for fr, sc in ((wf, 0.35), (wf + 14, 1.45), (wf + 28, 2.20)):
            wr.scale = (1.0, sc, sc); wr.keyframe_insert("scale", frame=fr)
        SA.keyframe_visibility(wr, ((wf, wf + 28),), total_frames=C.TOTAL_FRAMES)
        wake_rings.append(wr)

    # 3. Crisp momentary bullseye impact flash (`f_hit..f_hit+10`)
    bm_if = bmesh.new()
    bmesh.ops.create_icosphere(bm_if, subdivisions=4, radius=0.052)
    for v in bm_if.verts:
        v.co.x *= 0.52; v.co *= 1.0 + 0.24 * math.sin(v.co.y * 46.0 + v.co.z * 42.0)
    imp_flash = _make_mesh(col, "VFX_Target_ImpactFlash", bm_if, mats["target_impact_splinter_glow"], smooth=True)
    imp_flash.location = Vector((tx - 0.018, ty, tz))
    for fr, sc in ((f_hit, 0.28), (f_hit + 3, 1.05), (f_hit + 10, 1.38)):
        imp_flash.scale = (sc, sc, sc); imp_flash.keyframe_insert("scale", frame=fr)
    SA.keyframe_visibility(imp_flash, ((f_hit, f_hit + 10),), total_frames=C.TOTAL_FRAMES)
    v_if = mats["target_impact_splinter_glow"].node_tree.nodes.get("Impact_Flash_Strength")
    if v_if is not None:
        SA.animate_highlight_pulse(v_if, f_hit, f_hit + 2, f_hit + 10, peak_val=15.0)

    # 4. Organically radial-feathered micro dust puff (soft planar radial discs; 0 for r<0.03 & r>0.14, max_opacity<=0.21, ZERO lampshade!)
    dust_plumes: list[Any] = []
    for idx, (dx0, dx1, delay) in enumerate(((-0.024, -0.072, 0), (-0.036, -0.105, 3))):
        bm_d = bmesh.new()
        bmesh.ops.create_grid(bm_d, x_segments=14, y_segments=14, size=0.145)
        for v in bm_d.verts:
            py, pz = v.co.x, v.co.y
            px = 0.010 * math.sin(py * 24.0 + idx) * math.cos(pz * 24.0)
            v.co = Vector((px, py, pz))
        bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces))
        dp = _make_mesh(col, f"VFX_Target_StrawDust_{idx + 1:02d}", bm_d, mats["target_straw_burst_dust"], smooth=True)
        for fr, loc_x, sc in ((f_hit + delay, tx + dx0, 0.65), (f_hit + delay + 10, tx + C.lerp(dx0, dx1, 0.55), 0.96), (f_hit + delay + 28, tx + dx1, 1.04), (f_hit + delay + 54, tx + dx1 - 0.02, 1.08)):
            dp.location, dp.scale = Vector((loc_x, ty, tz)), (sc, sc, sc)
            dp.keyframe_insert("location", frame=fr); dp.keyframe_insert("scale", frame=fr)
        SA.keyframe_visibility(dp, ((f_hit + delay, min(C.TOTAL_FRAMES, f_hit + delay + 56)),), total_frames=C.TOTAL_FRAMES)
        dust_plumes.append(dp)
    v_sd = mats["target_straw_burst_dust"].node_tree.nodes.get("Straw_Dust_Opacity")
    if v_sd is not None:
        for fr, val in ((f_hit, 0.0), (f_hit + 4, 0.13), (f_hit + 24, 0.08), (f_hit + 56, 0.0)):
            v_sd.outputs[0].default_value = val; v_sd.outputs[0].keyframe_insert("default_value", frame=fr)

    # 5. 56 crisp sunlit tapered golden straw splinters & fine chaff bursting radially from (tx, 0, tz)
    fibers: list[Any] = []
    f_frames = list(range(f_hit, C.TOTAL_FRAMES + 1, 5)) + [C.TOTAL_FRAMES]
    for i in range(56):
        bm_fb = bmesh.new()
        is_chaff = (i % 3 == 0)
        r_base = (0.0012 if is_chaff else 0.0018) + 0.0010 * ((i * 5 % 7) / 6.0)
        ln = (0.012 + 0.014 * ((i * 7 % 5) / 4.0)) if is_chaff else (0.036 + 0.044 * ((i * 11 % 9) / 8.0))
        bmesh.ops.create_cone(bm_fb, cap_ends=True, segments=6, radius1=r_base, radius2=r_base * 0.25, depth=ln)
        fb = _make_mesh(col, f"VFX_StrawFiber_{i + 1:02d}", bm_fb, mats["straw_target_coiled"], smooth=False)
        az = (2.0 * math.pi * i) / 56.0 + 0.19 * (i % 5)
        spd = 0.44 + 1.05 * ((i * 13 % 17) / 16.0)
        vx = -0.36 - 0.82 * ((i * 7 % 11) / 10.0)
        vy, vz = spd * math.cos(az), spd * math.sin(az) + 0.48
        spin = (5.0 + (i % 7) * 0.8, -3.8 - (i % 5) * 0.7, 5.8 + (i % 4) * 0.9)
        def _traj(fr: float, v_=(vx, vy, vz), sp_=spin) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            dt = max(0.0, (fr - float(f_hit)) / float(C.FPS))
            return (tx - 0.020 + v_[0] * dt, ty + v_[1] * dt, max(C.GROUND_Z + 0.012, tz + v_[2] * dt - 4.905 * dt * dt)), (sp_[0] * dt, sp_[1] * dt, sp_[2] * dt)
        SA.animate_world_handoff(fb, _traj, f_frames, interp="LINEAR", vis_windows=((f_hit, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        fibers.append(fb)
    _animate_target_recoil(f_hit)
    return {"slipstream": slip, "wake_rings": wake_rings, "impact_flash": imp_flash, "dust_plumes": dust_plumes, "fibers": fibers}


def build_bolt_and_vfx(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble hero carbon bolt, bench spare bolts & all crisp AgX ballistic/impact VFX systems."""
    hero_root = crossbow_info["hero_root"]
    bolt_info = _build_hero_and_spare_bolts(col, mats, hero_root)
    sear_vfx = _build_sear_and_string_vfx(col, mats, hero_root)
    flight_vfx = _build_flight_and_impact_vfx(col, mats, bolt_info["bolt_root"])
    print(f"[Bolt & VFX] Single hero bolt + {len(bolt_info['spares'])} bench spares + {len(sear_vfx['sear_sparks'])} sear sparks + {len(sear_vfx['sparks'])} rail sparks + 2 radial dust puffs + {len(flight_vfx['fibers'])} straw/chaff splinters ready.", flush=True)
    return {**bolt_info, **sear_vfx, **flight_vfx}
