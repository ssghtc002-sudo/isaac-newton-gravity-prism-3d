"""hero_catapult_jet.py — Hero F/A-18E Launch Bar, Holdback Bar, Shuttle, JBD & Blazing F414 Afterburners (Ep #16, <= 255 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import hero_jet_airframe as JA
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_NOZZLE_LOCAL_X = -9.034
_NOZZLE_LOCAL_Y = 0.535
_NOZZLE_LOCAL_Z = 1.855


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


def _make_open_plume(col: Any, name: str, length: float, r_base: float, r_mid: float, r_tip: float, mat: Any, parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    """Smooth high-res open-ended supersonic flame lathe along `-X` (ZERO corrugated rings)."""
    bm, n_ax, n_rad, rings = bmesh.new(), 24, 32, []
    for i in range(n_ax + 1):
        u = i / float(n_ax)
        rad = C.lerp(r_base, r_mid, u / 0.22) if u < 0.22 else C.lerp(r_mid, r_tip, ((u - 0.22) / 0.78) ** 1.15)
        rings.append([bm.verts.new((-u * length, rad * math.cos(2.0 * math.pi * j / n_rad), rad * math.sin(2.0 * math.pi * j / n_rad))) for j in range(n_rad)])
    for i in range(n_ax):
        for j in range(n_rad):
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % n_rad], rings[i][(j + 1) % n_rad]))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = loc, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ"), False
    return _link(col, obj, parent)


def _make_jbd_wash_layer(col: Any, name: str, mat: Any, parent: Any, *, z_off: float, y_scale: float, curl: float) -> Any:
    """Curved 3D volumetric deflected fire-wash layer splashing up the 48-deg JBD face."""
    bm = bmesh.new()
    nu, nv = 16, 18
    uv_l = bm.loops.layers.uv.new("UVMap")
    grid: list[list[Any]] = []
    for i in range(nu + 1):
        u = i / float(nu)
        x = C.lerp(-0.40, -4.55, u)
        half_y = C.lerp(1.55, 3.25, u ** 0.82) * y_scale
        z = z_off + curl * (u ** 1.45)
        grid.append([bm.verts.new((x, C.lerp(-half_y, half_y, j / float(nv)), z + 0.08 * math.sin(math.pi * j / float(nv)) + 0.04 * math.sin(u * 9.0 + j * 0.7))) for j in range(nv + 1)])
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (uu, vv) in zip(f.loops, ((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))):
                lp[uv_l].uv = (uu, vv)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    return _link(col, obj, parent)


def _make_mach_diamond_chain(col: Any, name: str, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """5 discrete supersonic Mach shock-diamond bicones aligned along `-X` inside each F414 afterburner plume."""
    bm, n_rad = bmesh.new(), 24
    for cx, half_l, rad in ((-0.36, 0.24, 0.215), (-0.94, 0.26, 0.185), (-1.54, 0.27, 0.155), (-2.18, 0.27, 0.122), (-2.84, 0.26, 0.088)):
        v_fwd = bm.verts.new((cx + half_l, 0.0, 0.0))
        v_aft = bm.verts.new((cx - half_l, 0.0, 0.0))
        ring = [bm.verts.new((cx, rad * math.cos(2.0 * math.pi * j / n_rad), rad * math.sin(2.0 * math.pi * j / n_rad))) for j in range(n_rad)]
        for j in range(n_rad):
            jn = (j + 1) % n_rad
            bm.faces.new((v_fwd, ring[j], ring[jn]))
            bm.faces.new((v_aft, ring[jn], ring[j]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def _build_launch_bar_and_afterburners(col: Any, mats: dict[str, Any], jet_root: Any, sprung_mount: Any) -> dict[str, Any]:
    """Articulated CNC nose launch bar + twin F414 Mach-diamond afterburners (0.0 W strictly for f<=617)."""
    lbar = _link(col, bpy.data.objects.new("Hero_LaunchBar_Root", None), jet_root)
    lbar.location = (C.JET_NOSE_OFFSET_X + 0.06, 0.0, 0.34)
    st_m, ch_m = mats["shuttle_forged_steel"], mats["gear_oleo_chrome"]
    for side, sy in (("L", 0.088), ("R", -0.088)):
        _make_cyl(col, f"Hero_LaunchBar_Arm_{side}", (0.0, sy, 0.0), (0.50, sy * 0.85, 0.0), 0.024, 0.020, st_m, lbar, segs=20)
    _make_cyl(col, "Hero_LaunchBar_SpreaderTip", (0.50, -0.125, 0.0), (0.50, 0.125, 0.0), 0.024, 0.024, ch_m, lbar, segs=20)
    _make_cyl(col, "Hero_LaunchBar_PivotPin", (0.0, -0.11, 0.0), (0.0, 0.11, 0.0), 0.022, 0.022, ch_m, lbar, segs=20)
    for fi in sorted({1, 120, 155, 175, 187, 189, 194, 202, 1850, 1852, 1862, 1882, 1910, C.TOTAL_FRAMES}):
        sp_step = min(1.02, SA.damped_spring_step((fi - 155.0) / 34.0, freq_hz=2.0, decay=4.5))
        ang = 12.0 if fi < 155 else (C.lerp(12.0, 21.0, sp_step) if fi <= 189 else (21.0 if fi <= 1852 else C.lerp(21.0, -36.0, C.smoothstep(1852.0, 1886.0, float(fi)))))
        lbar.rotation_euler = Euler((0.0, math.radians(ang), 0.0), "XYZ")
        lbar.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(lbar, ((1, 1935),), total_frames=C.TOTAL_FRAMES)
    for lc in lbar.children_recursive:
        SA.keyframe_visibility(lc, ((1, 1935),), total_frames=C.TOTAL_FRAMES)

    plumes, cores, diamonds, lights = [], [], [], []
    for side, sy in (("L", _NOZZLE_LOCAL_Y), ("R", -_NOZZLE_LOCAL_Y)):
        loc = (_NOZZLE_LOCAL_X, sy, _NOZZLE_LOCAL_Z)
        plumes.append(_make_open_plume(col, f"Hero_Afterburner_Plume_{side}", 4.40, 0.34, 0.45, 0.14, mats["afterburner_plume"], sprung_mount, loc))
        cores.append(_make_open_plume(col, f"Hero_Afterburner_Core_{side}", 2.45, 0.24, 0.20, 0.05, mats["afterburner_core"], sprung_mount, (loc[0] + 0.04, sy, _NOZZLE_LOCAL_Z)))
        diamonds.append(_make_mach_diamond_chain(col, f"Hero_Afterburner_Diamonds_{side}", mats["afterburner_diamond"], sprung_mount, (loc[0] + 0.02, sy, _NOZZLE_LOCAL_Z)))
        ld = bpy.data.lights.new(f"Hero_Afterburner_Glow_{side}", type="POINT")
        ld.color, ld.shadow_soft_size = (1.0, 0.54, 0.12), 0.60
        lo = _link(col, bpy.data.objects.new(f"Hero_Afterburner_Glow_{side}", ld), sprung_mount)
        lo.location = (_NOZZLE_LOCAL_X - 1.55, sy, _NOZZLE_LOCAL_Z)
        lo.visible_glossy = True
        lights.append(lo)

    # Pulsing hot tungsten JBD blast reflection light (5400W -> 9500W, strictly 0W for f<=651 & f>=1185)
    jbd_ld = bpy.data.lights.new("Hero_JBD_BlastReflect", type="POINT")
    jbd_ld.color, jbd_ld.shadow_soft_size = (1.0, 0.48, 0.08), 0.85
    jbd_lo = _link(col, bpy.data.objects.new("Hero_JBD_BlastReflect", jbd_ld), sprung_mount)
    jbd_lo.location = (_NOZZLE_LOCAL_X - 3.35, 0.0, _NOZZLE_LOCAL_Z + 0.22)
    jbd_lo.visible_glossy = True
    lights.append(jbd_lo)

    ab_kfs = sorted(set(SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((616, 718), (1174, 1205)))) | {1, 520, 617, 618, 651, 652, 680, 1185, 1620})
    for fi in ab_kfs:
        ab = C.afterburner_intensity(float(fi))
        launch_boost = 1.48 if fi > 1177 else 1.0
        rad_boost = 1.18 if fi > 1177 else 1.0
        flicker = 0.88 + 0.12 * math.sin(fi * 1.45)
        sx_len = (0.28 + 0.72 * ab) * launch_boost
        s_rad = (0.48 + 0.52 * ab) * rad_boost
        for pl in plumes:
            pl.scale = (sx_len, s_rad, s_rad); pl.keyframe_insert("scale", frame=fi)
        for co in cores:
            co.scale = ((0.28 + 0.72 * ab) * (1.38 if fi > 1177 else 1.0), (0.58 + 0.42 * ab) * rad_boost, (0.58 + 0.42 * ab) * rad_boost)
            co.keyframe_insert("scale", frame=fi)
        for dm in diamonds:
            dm.scale = (sx_len * (0.96 + 0.04 * math.sin(fi * 1.9)), (0.56 + 0.44 * ab) * rad_boost, (0.56 + 0.44 * ab) * rad_boost)
            dm.keyframe_insert("scale", frame=fi)
        for lo in lights[:2]:
            lo.data.energy = 0.0 if fi <= 617 else 9500.0 * (ab ** 1.35) * flicker
            lo.data.keyframe_insert("energy", frame=fi)
        jbd_pulse = 3500.0 + 1700.0 * (0.5 + 0.5 * math.sin(fi * 1.65))
        jbd_lo.data.energy = 0.0 if (fi <= 651 or fi >= 1185) else jbd_pulse * (ab ** 1.25)
        jbd_lo.data.keyframe_insert("energy", frame=fi)
    for lo in lights:
        SA.set_fcurve_interp(lo.data, "LINEAR", data_paths=("energy",))
    for obj in (*plumes, *cores, *diamonds):
        SA.keyframe_visibility(obj, ((618, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return {"launch_bar": lbar, "plumes": plumes, "cores": cores, "diamonds": diamonds, "ab_lights": lights}


def _build_shuttle_and_holdback(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Forged C-13 deck shuttle + holdback bar stowed aft (-158 deg) until f=220 AFTER nose tires clear X=-0.58."""
    sh_root = _link(col, bpy.data.objects.new("Hero_Shuttle_Root", None), root)
    st_m, ch_m = mats["shuttle_forged_steel"], mats["piston_chrome"]
    _make_box(col, "Hero_Shuttle_MainBlock", (0.12, 0.84, -0.22, 0.22, 0.005, 0.135), st_m, sh_root, bevel_w=0.018)
    _make_box(col, "Hero_Shuttle_SpreaderLipL", (0.36, 0.68, 0.130, 0.220, 0.1355, 0.210), st_m, sh_root, bevel_w=0.010)
    _make_box(col, "Hero_Shuttle_SpreaderLipR", (0.36, 0.68, -0.220, -0.130, 0.1355, 0.210), st_m, sh_root, bevel_w=0.010)
    _make_box(col, "Hero_Shuttle_SlotNeck", (0.16, 0.72, -0.055, 0.055, -0.339, 0.004), st_m, sh_root, bevel_w=0.006)
    for bx, by in ((0.22, 0.16), (0.22, -0.16), (0.74, 0.16), (0.74, -0.16)):
        _make_cyl(col, f"Hero_Shuttle_Bolt_{int(bx*100)}_{int((by+1)*10)}", (bx, by, 0.1355), (bx, by, 0.162), 0.020, 0.020, ch_m, sh_root, segs=6)

    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=((1174, 1210), (1848, 1892))):
        sh_root.location = (C.shuttle_x(float(fi)), 0.0, 0.0)
        sh_root.keyframe_insert("location", frame=fi)

    hb_root = _link(col, bpy.data.objects.new("Hero_Holdback_Root", None), root)
    hb_root.location = (C.HOLDBACK_X0, 0.0, 0.032)
    _make_box(col, "Hero_Holdback_DeckCleat", (-0.12, 0.10, -0.13, 0.13, -0.032, 0.052), st_m, hb_root, bevel_w=0.010)
    hb_arm = _link(col, bpy.data.objects.new("Hero_Holdback_Arm", None), hb_root)
    _make_cyl(col, "Hero_Holdback_AftShaft", (0.0, 0.0, 0.0), (0.34, 0.0, 0.0), 0.034, 0.034, mats["holdback_steel"], hb_arm, segs=24)
    _make_cyl(col, "Hero_Holdback_YellowBand", (0.24, 0.0, 0.0), (0.35, 0.0, 0.0), 0.044, 0.044, mats["holdback_band_yellow"], hb_arm, segs=24)
    hb_pin = _link(col, bpy.data.objects.new("Hero_Holdback_ReleasePin", None), hb_arm)
    _make_cyl(col, "Hero_Holdback_FwdPin", (0.35, 0.0, 0.0), (0.58, 0.0, 0.0), 0.028, 0.024, mats["holdback_steel"], hb_pin, segs=24)
    _make_cyl(col, "Hero_Holdback_TensionRing", (0.35, 0.0, 0.0), (0.41, 0.0, 0.0), 0.042, 0.042, mats["holdback_band_yellow"], hb_pin, segs=24)

    stowed_pitch = -158.0
    engaged_pitch = -math.degrees(math.atan2(0.288, 0.54))
    for fi in sorted({1, 120, 189, 219, 220, 232, 246, 265, 282, 297, 656, 702, 1074, 1159, 1175, 1176, 1177, 1180, 1188, 1196, 1205, 1212, C.TOTAL_FRAMES}):
        hs = C.holdback_state(float(fi))
        if fi <= 220:
            ang = stowed_pitch
        elif fi < 246:
            ang = C.lerp(stowed_pitch, -74.0, C.smoothstep(220.0, 246.0, float(fi)))
        elif not hs["popped"]:
            ang = C.lerp(-74.0, engaged_pitch, hs["engaged"]) + (0.45 * hs["strain"] * math.sin(fi * 1.7) if hs["pinned"] else 0.0)
        else:
            ang = engaged_pitch + hs["drop_deg"]
        hb_pin.location = (0.0 if not hs["popped"] else hs["sep_m"], 0.0, 0.0)
        hb_arm.rotation_euler = Euler((0.0, math.radians(ang), 0.0), "XYZ")
        hb_arm.keyframe_insert("rotation_euler", frame=fi)
        hb_pin.keyframe_insert("location", frame=fi)
    SA.keyframe_visibility(hb_pin, ((1, 1205),), total_frames=C.TOTAL_FRAMES)
    return {"shuttle_root": sh_root, "holdback_root": hb_root, "holdback_arm": hb_arm, "holdback_pin": hb_pin}


def _build_jbd(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Armored hydraulic 48-deg JBD + rear-seated hydraulic rams + 3-layer volumetric fire wash & 24 spark streaks."""
    jbd_hinge = _link(col, bpy.data.objects.new("Hero_JBD_Hinge", None), root)
    jbd_hinge.location = (C.JBD_HINGE_X, 0.0, 0.0)
    arm_m, sc_m, hz_m = mats["jbd_baffle_armor"], mats["jbd_scorch_steel"], mats["jbd_stripe_hazard"]

    n_panels, pw = 6, C.JBD_WIDTH_M / 6.0
    for i in range(n_panels):
        y0, y1 = -0.5 * C.JBD_WIDTH_M + i * pw + 0.025, -0.5 * C.JBD_WIDTH_M + (i + 1) * pw - 0.025
        _make_box(col, f"Hero_JBD_Panel_{i+1}", (-C.JBD_CHORD_M, 0.0, y0, y1, -0.22, 0.02), arm_m, jbd_hinge, bevel_w=0.016)
        _make_box(col, f"Hero_JBD_Hazard_{i+1}", (-C.JBD_CHORD_M - 0.02, -C.JBD_CHORD_M + 0.24, y0, y1, 0.015, 0.036), hz_m, jbd_hinge, bevel_w=0.005)
        if 1 <= i <= 4:
            _make_box(col, f"Hero_JBD_Scorch_{i+1}", (-C.JBD_CHORD_M + 0.35, -0.35, y0 + 0.06, y1 - 0.06, 0.016, 0.034), sc_m, jbd_hinge, bevel_w=0.008)
        _make_cyl(col, f"Hero_JBD_HingePin_{i+1}", (0.0, y0 + 0.12, -0.02), (0.0, y1 - 0.12, -0.02), 0.065, 0.065, mats["shuttle_forged_steel"], jbd_hinge, segs=20)

    ram_x0, ram_z0, rams = C.JBD_HINGE_X - 3.30, -0.26, []
    for side, sy in (("L", 2.85), ("R", -2.85)):
        ram_r, ram_m = _import_glb(col, "hydraulic_steam_piston.glb", f"Hero_JBD_Ram_{side}", root)
        ram_r.location = (ram_x0, sy, ram_z0)
        for m_obj in ram_m:
            for si, sl in enumerate(m_obj.material_slots):
                m_obj.data.materials[si] = mats["piston_chrome"] if sl.name == "Metal" else mats["jbd_baffle_armor"]
        SA.keyframe_visibility(ram_r, ((438, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        for rc in ram_r.children_recursive:
            SA.keyframe_visibility(rc, ((438, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        rams.append(ram_r)

    # 3-layer 3D volumetric fire wash splashing upward along the 48-deg JBD face + 24 hot spark streaks
    washes = [
        _make_jbd_wash_layer(col, f"Hero_JBD_BlastWash_{wi}", mats["jbd_blast_wash"], jbd_hinge, z_off=zo, y_scale=ys, curl=cr)
        for wi, (zo, ys, cr) in enumerate(((0.08, 0.92, 0.26), (0.24, 1.08, 0.52), (0.44, 1.22, 0.84)), start=1)
    ]
    for w in washes:
        SA.keyframe_visibility(w, ((652, 1180),), total_frames=C.TOTAL_FRAMES)
    embers: list[Any] = []
    for i in range(24):
        eb = _make_cyl(col, f"Hero_JBD_Ember_{i+1:02d}", (0.0, 0.0, 0.0), (-0.34, 0.0, 0.05), 0.011, 0.003, mats["spark_amber"], jbd_hinge, segs=6)
        eb.visible_shadow = False
        SA.keyframe_visibility(eb, ((656, 1178),), total_frames=C.TOTAL_FRAMES)
        ey0 = C.lerp(-2.25, 2.25, (i + 0.5) / 24.0)
        for fi in range(656, 1179, 8):
            ph = ((fi - 656) * 0.054 + i * 0.23) % 1.0
            eb.location = (C.lerp(-0.45, -4.65, ph), ey0 * (1.0 + 0.42 * ph), 0.12 + 0.46 * (ph ** 1.4))
            eb.keyframe_insert("location", frame=fi)
        embers.append(eb)

    for fi in sorted({1, 430, 432, 460, 490, 515, 528, 536, 544, 652, 702, 1177, C.TOTAL_FRAMES}):
        ang = C.jbd_angle_deg(float(fi))
        rad = math.radians(ang)
        jbd_hinge.rotation_euler = Euler((0.0, rad, 0.0), "XYZ")
        jbd_hinge.keyframe_insert("rotation_euler", frame=fi)
        dx = (C.JBD_HINGE_X - 2.75 * math.cos(rad) - 0.26 * math.sin(rad)) - ram_x0
        dz = (2.75 * math.sin(rad) - 0.26 * math.cos(rad)) - ram_z0
        for rr in rams:
            rr.scale = (1.35, 1.35, max(0.18, math.hypot(dx, max(0.05, dz)) / 1.12))
            rr.rotation_euler = Euler((0.0, math.atan2(dx, max(0.05, dz)), 0.0), "XYZ")
            rr.keyframe_insert("scale", frame=fi); rr.keyframe_insert("rotation_euler", frame=fi)
        ab = C.afterburner_intensity(float(fi)) if 652 <= fi <= 1180 else 0.0
        for w in washes:
            w.scale = (0.48 + 0.56 * ab, 0.62 + 0.42 * ab, 0.68 + 0.36 * ab); w.keyframe_insert("scale", frame=fi)
    return {"jbd_hinge": jbd_hinge, "jbd_rams": rams, "jbd_washes": washes, "jbd_embers": embers}


def build_hero_catapult_jet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble & animate Hero F/A-18E Super Hornet, Launch Bar, Holdback Bar, Shuttle, JBD & Afterburners."""
    hero_root = (local_roots or {}).get("hero") or bpy.data.objects.new("Hero_CatapultSystem_Root", None)
    _link(col, hero_root)
    jet_root = (local_roots or {}).get("jet") or bpy.data.objects.new("Hero_Jet_Root", None)
    _link(col, jet_root, hero_root)

    out: dict[str, Any] = {"hero_root": hero_root, "jet_root": jet_root}
    out.update(JA.build_airframe_and_gear(col, mats, jet_root, _make_box, _make_cyl, _import_glb))
    out.update(_build_launch_bar_and_afterburners(col, mats, jet_root, out["sprung_mount"]))
    out.update(_build_shuttle_and_holdback(col, mats, hero_root))
    out.update(_build_jbd(col, mats, hero_root))

    air_root = out["air_root"]
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=3,
        dense_windows=((178, 198), (650, 710), (1174, 1205), (1848, 1895), (1950, 1975)),
    )
    for fi in kfs:
        jp = C.jet_pose(float(fi))
        jet_root.location = jp["loc"]
        jet_root.rotation_euler = Euler((0.0, -math.radians(float(jp["pitch_deg"])), 0.0), "XYZ")
        jet_root.keyframe_insert("location", frame=fi); jet_root.keyframe_insert("rotation_euler", frame=fi)
        air_root.location = (JA.GEAR_SHIFT_X, 0.0, JA.BELLY_LIFT_Z + float(jp["airframe_squat_z"]))
        air_root.rotation_euler = Euler((math.radians(float(jp["airframe_pitch_deg"])), 0.0, -0.5 * math.pi), "XYZ")
        air_root.keyframe_insert("location", frame=fi); air_root.keyframe_insert("rotation_euler", frame=fi)
    return out
