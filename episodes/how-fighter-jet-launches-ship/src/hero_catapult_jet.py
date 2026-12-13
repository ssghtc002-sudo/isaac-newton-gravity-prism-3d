"""hero_catapult_jet.py — Hero F/A-18E Launch Bar, Jagged-Shear Holdback Bar, Shuttle, Ribbed JBD & Feathered Afterburners (Ep #16, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import hero_jet_airframe as JA
import hero_jet_vfx_meshes as JVM
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_NOZZLE_LOCAL_X = -9.14
_NOZZLE_LOCAL_Y = 0.555
_NOZZLE_LOCAL_Z = 1.85


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection: col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, bevel_w: float = 0.008) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1)))
    if bevel_w > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _make_cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, mat: Any, parent: Any = None, segs: int = 28) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=max(1e-4, d.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    if d.length > 1e-6: obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = _link(col, bpy.data.objects.new(root_name, None), parent)
    root.empty_display_type = "PLAIN_AXES"
    imp_set = set(imported)
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True); continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set: obj.parent = root
    return root, [o for o in imported if o.name in bpy.data.objects and o.type == "MESH"]


def _build_launch_bar_and_afterburners(col: Any, mats: dict[str, Any], jet_root: Any, sprung_mount: Any) -> dict[str, Any]:
    """Articulated CNC nose launch bar + diegetic amber lock pulse + feathered multi-shell F414 afterburners."""
    lbar = _link(col, bpy.data.objects.new("Hero_LaunchBar_Root", None), jet_root)
    lbar.location = (C.JET_NOSE_OFFSET_X + 0.05, 0.0, 0.335)
    st_m, ch_m = mats["shuttle_forged_steel"], mats["gear_oleo_chrome"]
    for side, sy in (("L", 0.086), ("R", -0.086)):
        _make_cyl(col, f"Hero_LaunchBar_Arm_{side}", (0.0, sy, 0.0), (0.54, sy * 0.84, 0.0), 0.023, 0.019, st_m, lbar, segs=20)
    _make_cyl(col, "Hero_LaunchBar_SpreaderTip", (0.54, -0.122, 0.0), (0.54, 0.122, 0.0), 0.021, 0.021, ch_m, lbar, segs=20)
    _make_cyl(col, "Hero_LaunchBar_PivotPin", (0.0, -0.11, 0.0), (0.0, 0.11, 0.0), 0.022, 0.022, ch_m, lbar, segs=20)
    hl_bar = _make_cyl(col, "Hero_LaunchBar_LockGlow", (0.14, 0.0, 0.0), (0.48, 0.0, 0.0), 0.044, 0.040, mats["diegetic_lock_glow"], lbar, segs=20)
    hl_bar.visible_shadow = False
    SA.keyframe_visibility(hl_bar, ((186, 355), (925, 1176)), total_frames=C.TOTAL_FRAMES)

    for fi in sorted({1, 120, 155, 168, 178, 185, 189, 196, 204, 1850, 1852, 1862, 1882, 1910, C.TOTAL_FRAMES}):
        if fi <= 155: ang = 33.6
        elif fi <= 178: ang = C.lerp(33.6, 27.8, C.smoothstep(155.0, 178.0, float(fi)))
        elif fi <= 189: ang = C.lerp(27.8, 32.6, min(1.02, SA.damped_spring_step((fi - 178.0) / 11.0, freq_hz=2.0, decay=4.8)))
        elif fi <= 1852: ang = 32.6
        else: ang = C.lerp(32.6, -32.0, C.smoothstep(1852.0, 1886.0, float(fi)))
        lbar.rotation_euler = Euler((0.0, math.radians(ang), 0.0), "XYZ")
        lbar.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(lbar, ((1, 1935),), total_frames=C.TOTAL_FRAMES)
    for lc in lbar.children_recursive:
        if lc != hl_bar:
            SA.keyframe_visibility(lc, ((1, 1935),), total_frames=C.TOTAL_FRAMES)

    plumes, cores, diamonds, lights = [], [], [], []
    for side, sy in (("L", _NOZZLE_LOCAL_Y), ("R", -_NOZZLE_LOCAL_Y)):
        loc = (_NOZZLE_LOCAL_X, sy, _NOZZLE_LOCAL_Z)
        plumes.append(JVM.make_open_plume(col, f"Hero_Afterburner_Plume_{side}", 4.55, 0.34, 0.056, 0.76, mats["afterburner_plume"], sprung_mount, loc))
        cores.append(JVM.make_open_plume(col, f"Hero_Afterburner_Core_{side}", 3.45, 0.20, 0.030, 0.72, mats["afterburner_core"], sprung_mount, (loc[0] + 0.04, sy, _NOZZLE_LOCAL_Z)))
        diamonds.append(JVM.make_mach_diamond_pods(col, f"Hero_Afterburner_Diamonds_{side}", mats["afterburner_diamond"], sprung_mount, (loc[0] + 0.02, sy, _NOZZLE_LOCAL_Z)))
        ld = bpy.data.lights.new(f"Hero_Afterburner_Glow_{side}", type="POINT")
        ld.color, ld.shadow_soft_size = (1.0, 0.46, 0.08), 1.05
        lo = _link(col, bpy.data.objects.new(f"Hero_Afterburner_Glow_{side}", ld), sprung_mount)
        lo.location = (_NOZZLE_LOCAL_X - 1.55, sy, _NOZZLE_LOCAL_Z)
        lo.visible_glossy = False
        lights.append(lo)

    jbd_ld = bpy.data.lights.new("Hero_JBD_BlastReflect", type="POINT")
    jbd_ld.color, jbd_ld.shadow_soft_size = (1.0, 0.44, 0.06), 1.15
    jbd_lo = _link(col, bpy.data.objects.new("Hero_JBD_BlastReflect", jbd_ld), sprung_mount)
    jbd_lo.location = (_NOZZLE_LOCAL_X - 3.35, 0.0, _NOZZLE_LOCAL_Z + 0.35)
    jbd_lo.visible_glossy = False
    lights.append(jbd_lo)

    fh_val = mats["flameholder_glow"].node_tree.nodes.get("Flameholder_Glow")
    ab_kfs = sorted(set(SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((616, 718), (1174, 1205)))) | {1, 520, 617, 618, 651, 652, 680, 1185, 1620, 1955})
    for fi in ab_kfs:
        ab = C.afterburner_intensity(float(fi))
        launch_boost = 1.24 if fi > 1177 else 0.96
        rad_boost = 1.16 if fi > 1177 else 1.00
        flicker = 0.90 + 0.10 * math.sin(fi * 1.45)
        sx_len, s_rad = (0.28 + 0.72 * ab) * launch_boost, (0.54 + 0.46 * ab) * rad_boost
        for pl in plumes: pl.scale = (sx_len, s_rad, s_rad); pl.keyframe_insert("scale", frame=fi)
        for co in cores: co.scale = ((0.28 + 0.72 * ab) * (1.26 if fi > 1177 else 0.96), s_rad, s_rad); co.keyframe_insert("scale", frame=fi)
        for dm in diamonds: dm.scale = (sx_len * (0.96 + 0.04 * math.sin(fi * 1.9)), s_rad, s_rad); dm.keyframe_insert("scale", frame=fi)
        e_base = 5200.0 if fi <= 1185 else (2600.0 if fi <= 1852 else 1100.0)
        for lo in lights[:2]:
            lo.data.energy = 0.0 if fi <= 617 else e_base * (ab ** 1.35) * flicker
            lo.data.keyframe_insert("energy", frame=fi)
        jbd_lo.data.energy = 0.0 if (fi <= 651 or fi >= 1185) else (4800.0 + 1800.0 * (0.5 + 0.5 * math.sin(fi * 1.65))) * (ab ** 1.25)
        jbd_lo.data.keyframe_insert("energy", frame=fi)
        if fh_val is not None:
            fh_val.outputs[0].default_value = 0.0 if fi <= 617 else 9.5 * ab
            fh_val.outputs[0].keyframe_insert("default_value", frame=fi)
    for lo in lights:
        SA.set_fcurve_interp(lo.data, "LINEAR", data_paths=("energy",))
    for obj in (*plumes, *cores, *diamonds):
        SA.keyframe_visibility(obj, ((618, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return {"launch_bar": lbar, "plumes": plumes, "cores": cores, "diamonds": diamonds, "ab_lights": lights}


def _build_shuttle_and_holdback(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Low-profile forged deck shuttle + crisp jagged-shearing two-piece steel holdback bar & diegetic highlight."""
    sh_root = _link(col, bpy.data.objects.new("Hero_Shuttle_Root", None), root)
    st_m, ch_m = mats["shuttle_forged_steel"], mats["piston_chrome"]
    _make_box(col, "Hero_Shuttle_MainBlock", (0.14, 0.82, -0.185, 0.185, -0.026, 0.022), st_m, sh_root, bevel_w=0.008)
    _make_box(col, "Hero_Shuttle_AftRamp", (0.16, 0.44, -0.175, 0.175, 0.018, 0.044), st_m, sh_root, bevel_w=0.010)
    _make_box(col, "Hero_Shuttle_FwdCatch", (0.54, 0.78, -0.175, 0.175, 0.018, 0.076), st_m, sh_root, bevel_w=0.012)
    _make_box(col, "Hero_Shuttle_SpreaderLipL", (0.34, 0.68, 0.130, 0.195, 0.020, 0.086), st_m, sh_root, bevel_w=0.008)
    _make_box(col, "Hero_Shuttle_SpreaderLipR", (0.34, 0.68, -0.195, -0.130, 0.020, 0.086), st_m, sh_root, bevel_w=0.008)
    _make_box(col, "Hero_Shuttle_SlotNeck", (0.24, 0.62, -0.036, 0.036, -0.345, -0.022), st_m, sh_root, bevel_w=0.005)
    for bx, by in ((0.24, 0.13), (0.24, -0.13), (0.72, 0.13), (0.72, -0.13)):
        bz0 = 0.044 if bx < 0.4 else 0.076
        _make_cyl(col, f"Hero_Shuttle_Bolt_{int(bx*100)}_{int((by+1)*10)}", (bx, by, bz0), (bx, by, bz0 + 0.014), 0.015, 0.015, ch_m, sh_root, segs=6)

    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=((1174, 1210), (1848, 1892))):
        sh_root.location = (C.shuttle_x(float(fi)), 0.0, 0.0)
        sh_root.keyframe_insert("location", frame=fi)

    hb_root = _link(col, bpy.data.objects.new("Hero_Holdback_Root", None), root)
    hb_root.location = (C.HOLDBACK_X0, 0.0, 0.032)
    _make_box(col, "Hero_Holdback_DeckCleat", (-0.12, 0.10, -0.13, 0.13, -0.032, 0.052), st_m, hb_root, bevel_w=0.010)
    hb_arm = _link(col, bpy.data.objects.new("Hero_Holdback_Arm", None), hb_root)
    _make_cyl(col, "Hero_Holdback_AftShaft", (0.0, 0.0, 0.0), (0.31, 0.0, 0.0), 0.034, 0.034, mats["holdback_steel"], hb_arm, segs=24)
    _make_cyl(col, "Hero_Holdback_YellowBand", (0.21, 0.0, 0.0), (0.30, 0.0, 0.0), 0.043, 0.043, mats["holdback_band_yellow"], hb_arm, segs=24)
    jag_aft = JVM.make_jagged_shear_cap(col, "Hero_Holdback_ShearAft", 0.305, 1.0, 0.034, mats["holdback_steel"], mats["holdback_shear_rim"], hb_arm)
    SA.keyframe_visibility(jag_aft, ((1177, 1390),), total_frames=C.TOTAL_FRAMES)

    hb_pin = _link(col, bpy.data.objects.new("Hero_Holdback_ReleasePin", None), hb_arm)
    _make_cyl(col, "Hero_Holdback_FwdPin", (0.35, 0.0, 0.0), (0.58, 0.0, 0.0), 0.028, 0.024, mats["holdback_steel"], hb_pin, segs=24)
    _make_cyl(col, "Hero_Holdback_TensionRing", (0.35, 0.0, 0.0), (0.41, 0.0, 0.0), 0.040, 0.040, mats["holdback_band_yellow"], hb_pin, segs=24)
    jag_fwd = JVM.make_jagged_shear_cap(col, "Hero_Holdback_ShearFwd", 0.352, -1.0, 0.032, mats["holdback_steel"], mats["holdback_shear_rim"], hb_pin)
    SA.keyframe_visibility(jag_fwd, ((1177, 1208),), total_frames=C.TOTAL_FRAMES)

    # Subtle glowing diegetic amber lock highlight around holdback collar on f=280..360 & f=925..1176 (ZERO marshmallow glow at 1192!)
    hl_hb = _make_cyl(col, "Hero_Holdback_LockGlow", (0.20, 0.0, 0.0), (0.42, 0.0, 0.0), 0.056, 0.054, mats["diegetic_lock_glow"], hb_arm, segs=24)
    hl_hb.visible_shadow = False
    SA.keyframe_visibility(hl_hb, ((280, 360), (925, 1176)), total_frames=C.TOTAL_FRAMES)

    stowed_pitch, engaged_pitch = -158.0, -math.degrees(math.atan2(0.288, 0.54))
    for fi in sorted({1, 120, 189, 219, 220, 232, 246, 265, 282, 297, 656, 702, 1074, 1159, 1175, 1176, 1177, 1180, 1188, 1192, 1196, 1205, 1212, C.TOTAL_FRAMES}):
        hs = C.holdback_state(float(fi))
        if fi <= 220: ang = stowed_pitch
        elif fi < 246: ang = C.lerp(stowed_pitch, -74.0, C.smoothstep(220.0, 246.0, float(fi)))
        elif not hs["popped"]: ang = C.lerp(-74.0, engaged_pitch, hs["engaged"]) + (0.45 * hs["strain"] * math.sin(fi * 1.7) if hs["pinned"] else 0.0)
        else: ang = engaged_pitch + hs["drop_deg"]
        hb_pin.location = (0.0, 0.0, 0.0) if not hs["popped"] else (hs["sep_m"], 0.0, 0.14 * C.smoothstep(1177.0, 1196.0, float(fi)))
        hb_pin.rotation_euler = Euler((0.0, math.radians(-38.0 * C.smoothstep(1177.0, 1200.0, float(fi))), 0.0), "XYZ") if hs["popped"] else Euler((0.0, 0.0, 0.0), "XYZ")
        hb_arm.rotation_euler = Euler((0.0, math.radians(ang), 0.0), "XYZ")
        hb_arm.keyframe_insert("rotation_euler", frame=fi)
        hb_pin.keyframe_insert("location", frame=fi); hb_pin.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(hb_pin, ((1, 1208),), total_frames=C.TOTAL_FRAMES)
    for hc in hb_pin.children_recursive:
        if hc != jag_fwd:
            SA.keyframe_visibility(hc, ((1, 1208),), total_frames=C.TOTAL_FRAMES)
    return {"shuttle_root": sh_root, "holdback_root": hb_root, "holdback_arm": hb_arm, "holdback_pin": hb_pin}


def _build_jbd(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Armored corrugated 48-deg JBD + hydraulic rams + violent 5-layer upward fire wash & 56 fine spark streaks."""
    jbd_hinge = _link(col, bpy.data.objects.new("Hero_JBD_Hinge", None), root)
    jbd_hinge.location = (C.JBD_HINGE_X, 0.0, 0.0)
    arm_m, sc_m, hz_m, st_m = mats["jbd_baffle_armor"], mats["jbd_scorch_steel"], mats["jbd_stripe_hazard"], mats["shuttle_forged_steel"]

    n_panels, pw = 6, C.JBD_WIDTH_M / 6.0
    for i in range(n_panels):
        y0, y1 = -0.5 * C.JBD_WIDTH_M + i * pw + 0.025, -0.5 * C.JBD_WIDTH_M + (i + 1) * pw - 0.025
        _make_box(col, f"Hero_JBD_Panel_{i+1}", (-C.JBD_CHORD_M, 0.0, y0, y1, -0.22, 0.02), arm_m, jbd_hinge, bevel_w=0.016)
        _make_box(col, f"Hero_JBD_Hazard_{i+1}", (-C.JBD_CHORD_M - 0.02, -C.JBD_CHORD_M + 0.24, y0, y1, 0.015, 0.036), hz_m, jbd_hinge, bevel_w=0.005)
        if 1 <= i <= 4:
            _make_box(col, f"Hero_JBD_Scorch_{i+1}", (-C.JBD_CHORD_M + 0.35, -0.35, y0 + 0.06, y1 - 0.06, 0.016, 0.034), sc_m, jbd_hinge, bevel_w=0.008)
        # Rear corrugated steel structural stiffening ribs & cross-beams (read cleanly under Env_JBD_RearSkyBounce!)
        for r_k in range(3):
            ry = C.lerp(y0 + 0.24, y1 - 0.24, r_k / 2.0)
            _make_box(col, f"Hero_JBD_RearRib_{i+1}_{r_k}", (-C.JBD_CHORD_M + 0.14, -0.18, ry - 0.045, ry + 0.045, -0.34, -0.20), st_m, jbd_hinge, bevel_w=0.008)
        _make_box(col, f"Hero_JBD_RearBeam_{i+1}", (-2.85, -2.55, y0 + 0.04, y1 - 0.04, -0.36, -0.20), st_m, jbd_hinge, bevel_w=0.008)
        _make_cyl(col, f"Hero_JBD_HingePin_{i+1}", (0.0, y0 + 0.12, -0.02), (0.0, y1 - 0.12, -0.02), 0.065, 0.065, st_m, jbd_hinge, segs=20)

    ram_x0, ram_z0, rams = C.JBD_HINGE_X - 3.30, -0.26, []
    for side, sy in (("L", 2.85), ("R", -2.85)):
        ram_r, ram_m = _import_glb(col, "hydraulic_steam_piston.glb", f"Hero_JBD_Ram_{side}", root)
        ram_r.location = (ram_x0, sy, ram_z0)
        for m_obj in ram_m:
            for si, sl in enumerate(m_obj.material_slots):
                m_obj.data.materials[si] = mats["piston_chrome"] if sl.name == "Metal" else mats["shuttle_forged_steel"]
        for obj_v in (ram_r, *ram_r.children_recursive):
            SA.keyframe_visibility(obj_v, ((438, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        rams.append(ram_r)

    # 4 multi-shell feathered turbulent flame-to-heat-shimmer layers hugging the JBD crease & dispersing above the lip (0680)
    wash_specs = ((0.06, 0.86, 0.24, -3.95, 1.3), (0.20, 1.00, 0.48, -4.35, 3.7), (0.38, 1.12, 0.78, -4.75, 6.2), (0.58, 1.04, 1.12, -5.05, 8.9))
    washes = [JVM.make_jbd_wash_layer(col, f"Hero_JBD_BlastWash_{wi}", mats["jbd_blast_wash"], jbd_hinge, z_off=zo, y_scale=ys, curl=cr, x_end=xe, seed=sd) for wi, (zo, ys, cr, xe, sd) in enumerate(wash_specs, start=1)]
    for w in washes: SA.keyframe_visibility(w, ((652, 1180),), total_frames=C.TOTAL_FRAMES)

    # 44 fine, needle-tapered, organically scattered high-speed embers/sparks swirling off the angled JBD face (ZERO thick parallel sticks!)
    embers: list[Any] = []
    for i in range(44):
        elen = 0.075 + 0.085 * ((i * 5) % 7) / 6.0
        eb = _make_cyl(col, f"Hero_JBD_Ember_{i+1:02d}", (0.0, 0.0, 0.0), (0.0, 0.0, elen), 0.0019, 0.00028, mats["spark_amber"], jbd_hinge, segs=6)
        eb.visible_shadow = False
        SA.keyframe_visibility(eb, ((656, 1178),), total_frames=C.TOTAL_FRAMES)
        ey0 = C.lerp(-2.15, 2.15, (i + 0.5) / 44.0) + 0.36 * math.sin(i * 3.1)
        y_fan = 0.52 * ey0 + 1.15 * math.sin(i * 4.7)
        z_jit = 0.08 + 0.30 * ((i * 7) % 11) / 10.0
        z_lift = 0.72 + 1.35 * ((i * 3) % 9) / 8.0
        x_reach = -4.25 - 1.45 * ((i * 11) % 13) / 12.0
        for fi in range(656, 1179, 6):
            ph = ((fi - 656) * 0.068 + i * 0.23) % 1.0
            ex = C.lerp(-0.32, x_reach, ph)
            ey = ey0 + y_fan * (ph ** 1.15) + 0.22 * math.sin(ph * 6.0 + i)
            ez = z_jit + z_lift * (ph ** 1.42)
            eb.location = (ex, ey, ez)
            vx, vy, vz = x_reach + 0.32, y_fan * 1.15 * max(0.15, ph ** 0.15), z_lift * 1.42 * max(0.18, ph ** 0.42)
            eb.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            eb.keyframe_insert("location", frame=fi); eb.keyframe_insert("rotation_euler", frame=fi)
        embers.append(eb)

    for fi in sorted({1, 430, 432, 460, 490, 515, 528, 536, 544, 652, 680, 702, 1177, C.TOTAL_FRAMES}):
        rad = math.radians(C.jbd_angle_deg(float(fi)))
        jbd_hinge.rotation_euler = Euler((0.0, rad, 0.0), "XYZ"); jbd_hinge.keyframe_insert("rotation_euler", frame=fi)
        dx, dz = (C.JBD_HINGE_X - 2.75 * math.cos(rad) - 0.26 * math.sin(rad)) - ram_x0, (2.75 * math.sin(rad) - 0.26 * math.cos(rad)) - ram_z0
        for rr in rams:
            rr.scale = (1.35, 1.35, max(0.18, math.hypot(dx, max(0.05, dz)) / 1.12))
            rr.rotation_euler = Euler((0.0, math.atan2(dx, max(0.05, dz)), 0.0), "XYZ")
            rr.keyframe_insert("scale", frame=fi); rr.keyframe_insert("rotation_euler", frame=fi)
        ab = C.afterburner_intensity(float(fi)) if 652 <= fi <= 1180 else 0.0
        for w in washes:
            w.scale = (0.58 + 0.48 * ab, 0.68 + 0.36 * ab, 0.72 + 0.34 * ab); w.keyframe_insert("scale", frame=fi)
    return {"jbd_hinge": jbd_hinge, "jbd_rams": rams, "jbd_washes": washes, "jbd_embers": embers}


def build_hero_catapult_jet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble & animate Hero F/A-18E Super Hornet, Launch Bar, Jagged-Shear Holdback, Shuttle, Ribbed JBD & Afterburners."""
    hero_root = _link(col, (local_roots or {}).get("hero") or bpy.data.objects.new("Hero_CatapultSystem_Root", None))
    jet_root = _link(col, (local_roots or {}).get("jet") or bpy.data.objects.new("Hero_Jet_Root", None), hero_root)
    out: dict[str, Any] = {"hero_root": hero_root, "jet_root": jet_root}
    out.update(JA.build_airframe_and_gear(col, mats, jet_root, _make_box, _make_cyl, _import_glb))
    out.update(_build_launch_bar_and_afterburners(col, mats, jet_root, out["sprung_mount"]))
    out.update(_build_shuttle_and_holdback(col, mats, hero_root))
    out.update(_build_jbd(col, mats, hero_root))

    air_root = out["air_root"]
    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=((178, 198), (650, 710), (1174, 1205), (1848, 1895), (1950, 1975))):
        jp = C.jet_pose(float(fi))
        jet_root.location, jet_root.rotation_euler = jp["loc"], Euler((0.0, -math.radians(float(jp["pitch_deg"])), 0.0), "XYZ")
        jet_root.keyframe_insert("location", frame=fi); jet_root.keyframe_insert("rotation_euler", frame=fi)
        air_root.location = (JA.GEAR_SHIFT_X, 0.0, JA.BELLY_LIFT_Z + float(jp["airframe_squat_z"]))
        air_root.rotation_euler = Euler((math.radians(float(jp["airframe_pitch_deg"])), 0.0, -0.5 * math.pi), "XYZ")
        air_root.keyframe_insert("location", frame=fi); air_root.keyframe_insert("rotation_euler", frame=fi)
    return out
