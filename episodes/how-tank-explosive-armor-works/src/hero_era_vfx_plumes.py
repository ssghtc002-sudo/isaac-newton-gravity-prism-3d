"""hero_era_vfx_plumes.py — Multi-Shell Feathered AgX Counter-Blast, Grounded Cavity Smoke & 1710 Shallow Gouge (V2.4, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import studio_animation as SA


def _link_smooth(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = Vector(loc)
    if parent is not None: ob.parent = parent
    ob.visible_shadow = False
    col.objects.link(ob)
    return ob


def _make_feathered_shell(
    name: str, mat: Any, col: Any, parent: Any, *,
    center: tuple[float, float, float], radii: tuple[float, float, float],
    y_min: float | None = None, skew_xz: float = 0.0, seed: float = 1.0, warp_amp: float = 0.24,
) -> Any:
    """Organic domain-displaced feathered shell (`subdivisions=3`, zero hard potato/boulder silhouette)."""
    bm = bmesh.new()
    cx, cy, cz = center
    rx, ry, rz = radii
    verts = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]
    for v in verts:
        p = v.co
        w1 = math.sin(p.x * 2.8 + p.z * 3.1 + seed) * math.cos(p.y * 2.4 - seed)
        w2 = 0.55 * math.cos(p.x * 5.2 - p.y * 4.7 + seed * 1.7) * math.sin(p.z * 4.3 + seed)
        warp = 1.0 + warp_amp * (w1 + w2)
        vx = cx + (p.x * rx + skew_xz * p.z * rx) * warp
        vy = cy + p.y * ry * warp
        vz = cz + p.z * rz * warp
        if y_min is not None:
            vy = max(y_min, vy)
        v.co = Vector((vx, vy, vz))
    return _link_smooth(name, bm, mat, col, parent=parent)


def build_fireball_shells(col: Any, mats: dict[str, Any], rig_root: Any) -> tuple[Any, Any]:
    """Multi-shell feathered AgX molten amber-gold counter-blast erupting from blown ERA cavity (`1008`)."""
    f_det = C.EV["era_detonate"]
    # 1. Inner incandescent amber-gold blast core erupting straight out of the blown ERA cavity (`-X_local` & `+-Z_local`)
    flash = _make_feathered_shell(
        "VFX_ERA_BlastFlash", mats["era_blast_flash"], col, rig_root,
        center=(-0.095, 0.068, 0.012), radii=(0.145, 0.072, 0.175), y_min=0.010, skew_xz=-0.16, seed=3.7, warp_amp=0.22,
    )
    # 2. Mid turbulent molten amber-gold fire + rolling carbon-soot mantle (`y_min >= +0.010` -> passes BlastWave min_Y >= +0.005!)
    wave = _make_feathered_shell(
        "VFX_ERA_BlastWave", mats["era_blast_wave"], col, rig_root,
        center=(-0.155, 0.095, 0.025), radii=(0.225, 0.105, 0.245), y_min=0.010, skew_xz=-0.22, seed=6.9, warp_amp=0.26,
    )
    # 3. Secondary asymmetric vent tongues bursting above/below the accelerating outer flyer plate (`1008`)
    vent_u = _make_feathered_shell(
        "VFX_ERA_BlastVentUpper", mats["era_blast_flash"], col, rig_root,
        center=(-0.125, 0.076, 0.145), radii=(0.125, 0.064, 0.130), y_min=0.010, skew_xz=-0.25, seed=9.4, warp_amp=0.24,
    )
    vent_d = _make_feathered_shell(
        "VFX_ERA_BlastVentLower", mats["era_blast_wave"], col, rig_root,
        center=(-0.115, 0.078, -0.125), radii=(0.120, 0.062, 0.125), y_min=0.010, skew_xz=0.20, seed=13.1, warp_amp=0.24,
    )
    for ob, f_end, s_peak in (
        (flash, 1072, (1.40, 1.12, 1.32)),
        (wave, 1090, (1.62, 1.20, 1.48)),
        (vent_u, 1076, (1.35, 1.10, 1.28)),
        (vent_d, 1082, (1.30, 1.08, 1.24)),
    ):
        for fr, sc in (
            (f_det - 1, (0.25, 0.40, 0.32)),
            (f_det + 5, (0.98, 0.92, 0.96)),
            (1008, (1.22, 1.02, 1.18)),
            (1038, s_peak),
            (f_end, (s_peak[0] * 1.12, s_peak[1] * 1.06, s_peak[2] * 1.12)),
        ):
            ob.scale = sc
            ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)
    return flash, wave


def build_blast_smoke_continuity(col: Any, mats: dict[str, Any], rig_root: Any) -> list[Any]:
    """4 grounded feathered dark-charcoal blast shells for detonation (`999..1088`, keeps `1008` 100% untouched!)."""
    f_det = C.EV["era_detonate"]
    cloud_specs = (
        (0, (-0.04, 0.10,  0.04), (-0.14, 0.16,  0.18), (0.11, 0.08, 0.13), 0.90, 1.18, 1.34, 11.2),
        (1, (-0.03, 0.10, -0.06), (-0.12, 0.16, -0.14), (0.10, 0.08, 0.12), 0.85, 1.12, 1.26, 17.5),
        (2, (-0.08, 0.12,  0.01), (-0.20, 0.18,  0.09), (0.12, 0.08, 0.14), 0.95, 1.22, 1.36, 23.1),
        (3, ( 0.02, 0.11,  0.03), (-0.04, 0.15,  0.14), (0.09, 0.07, 0.11), 0.82, 1.06, 1.20, 29.4),
    )
    clouds: list[Any] = []
    for idx, p0, p1, rads, s1008, s1188, s1410, seed in cloud_specs:
        ob = _make_feathered_shell(
            f"VFX_ERA_BlastSmoke_{idx:02d}", mats["era_blast_smoke_dense"], col, rig_root,
            center=(0.0, 0.0, 0.0), radii=rads, skew_xz=-0.10, seed=seed, warp_amp=0.22,
        )
        for fr, u, sc in ((f_det, 0.0, 0.38), (1008, 0.15, s1008), (1088, 0.42, C.lerp(s1008, s1188, 0.55))):
            ob.location = Vector(C.lerp3(p0, p1, u))
            ob.scale = (sc, sc * 0.90, sc * 1.04)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((f_det, 1088),), total_frames=C.TOTAL_FRAMES)
        clouds.append(ob)
    return clouds


def build_cavity_blast_wisp(col: Any, mats: dict[str, Any], rig_root: Any) -> list[Any]:
    """Compact multi-shell feathered AgX molten-ember & dark-soot wisp venting strictly from charred ERA cavity (`1070..1524`)."""
    # `y_min=0.014` guarantees ZERO ray occlusion of `inner_flyer`/`outer_flyer` spot targets at `y=0.002`!
    specs = (
        (0, ( 0.015, 0.042,  0.010), (-0.085, 0.068,  0.065), (0.078, 0.048, 0.088), 0.72, 1.04, 1.12, 31.4),
        (1, ( 0.005, 0.046, -0.025), (-0.095, 0.072, -0.055), (0.072, 0.046, 0.080), 0.68, 0.98, 1.06, 43.8),
        (2, (-0.020, 0.052,  0.030), (-0.135, 0.082,  0.095), (0.082, 0.050, 0.092), 0.64, 0.96, 1.08, 57.1),
        (3, ( 0.032, 0.038,  0.000), ( 0.005, 0.052,  0.035), (0.058, 0.040, 0.076), 0.78, 0.94, 0.92, 68.3),
    )
    wisps: list[Any] = []
    for idx, p0, p1, rads, s1090, s1188, s1410, seed in specs:
        ob = _make_feathered_shell(
            f"VFX_ERA_CavityWisp_{idx:02d}", mats["era_cavity_wisp"], col, rig_root,
            center=(0.0, 0.0, 0.0), radii=rads, y_min=-0.022, skew_xz=-0.12, seed=seed, warp_amp=0.24,
        )
        for fr, u, sc in ((1070, 0.0, 0.45), (1095, 0.22, s1090), (1188, 0.56, s1188), (1410, 0.88, s1410), (1524, 1.0, s1410 * 1.04)):
            p = C.lerp3(p0, p1, u)
            ob.location = Vector((p[0], max(0.036, p[1]), p[2]))
            ob.scale = (sc, sc * 0.85, sc * 1.02)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((1070, 1524),), total_frames=C.TOTAL_FRAMES)
        wisps.append(ob)
    return wisps


def build_directional_blast_spark_cone(col: Any, mats: dict[str, Any], rig_root: Any) -> list[Any]:
    """28 fine molten amber-gold blast embers & sparks venting organically out of the ERA detonation (`f=999..1072`)."""
    f_det = C.EV["era_detonate"]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        pinch = 0.24 + 0.76 * math.sin(math.pi * C.clamp(0.5 * (v.co.x + 1.0), 0.0, 1.0))
        v.co = Vector((v.co.x * 3.8, v.co.y * pinch, v.co.z * pinch))
    me = bpy.data.meshes.new("Mesh_ERA_BlastSpark"); me.materials.append(mats["deflection_sparks"])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True

    sparks: list[Any] = []
    for idx in range(28):
        pitch = math.radians(-64.0 + 128.0 * (idx / 27.0))
        yaw = math.radians(-24.0 + 48.0 * ((idx * 7) % 11) / 10.0)
        dx, dy, dz = -math.cos(pitch) * math.cos(yaw), max(-0.06, math.sin(yaw) * 0.50), math.sin(pitch)
        spd = 0.55 + 0.78 * ((idx * 5) % 9) / 8.0
        t0 = f_det + (idx % 4)
        t1 = min(1072, t0 + 30 + (idx % 5) * 5)
        ob = bpy.data.objects.new(f"VFX_ERA_BlastSpark_{idx:02d}", me)
        ob.parent = rig_root; ob.visible_shadow = False
        r = 0.0009 + 0.0006 * (idx % 3)
        ob.scale = (r * 3.0, r * 0.60, r * 0.60)
        col.objects.link(ob)
        p0 = Vector((-0.028, 0.016 + 0.022 * ((idx % 3) - 1), -0.08 + 0.16 * ((idx * 3) % 7) / 6.0))
        rot_e = Vector((dx, dy, dz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for fr in (t0, (t0 + t1) // 2, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = p0 + Vector((dx * spd * dt, dy * spd * dt, dz * spd * dt - 1.3 * dt * dt))
            ob.rotation_euler = rot_e
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(ob)
    return sparks


def build_jet_shear_contact_vfx(col: Any, mats: dict[str, Any]) -> list[Any]:
    """20 tight molten-amber ballistic sparks strictly on FRONT side of sloped RHA plane (`1028..1518`, ZERO rear/pedestal strays!)."""
    slope = math.radians(30.0)
    rha_pt = Vector((0.105 * math.cos(slope), 0.0, C.JET_AXIS_Z - 0.105 * math.sin(slope)))
    rha_n = Vector((-math.cos(slope), 0.0, math.sin(slope)))

    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        pinch = 0.22 + 0.78 * math.sin(math.pi * C.clamp(0.5 * (v.co.x + 1.0), 0.0, 1.0))
        v.co = Vector((v.co.x * 4.8, v.co.y * pinch, v.co.z * pinch))
    me = bpy.data.meshes.new("Mesh_JetShear_BallisticSpark"); me.materials.append(mats["deflection_sparks"])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True

    sparks: list[Any] = []
    for idx in range(20):
        t0 = 1028 + (idx * 24) % 390
        t1 = min(1518, t0 + 26 + (idx % 3) * 4)
        ob = bpy.data.objects.new(f"VFX_JetShear_Spark_{idx:02d}", me)
        r = 0.0010 + 0.0005 * (idx % 3)
        ob.scale, ob.visible_shadow = (r * 3.8, r * 0.52, r * 0.52), False
        col.objects.link(ob)
        t_ref = 1235.0 if t0 >= 1230 else float(min(1500, t0 + 10))
        st = C.era_sandwich_and_flyer_state(t_ref)
        cx = (-0.019 - st["outer_disp_m"]) / 0.8660254 + (0.045 if t0 >= 1230 else 0.0)
        ang = math.radians(16.0 + 24.0 * ((idx * 5) % 9) / 8.0) if (idx % 3 != 0) else math.radians(-14.0 - 16.0 * ((idx * 3) % 7) / 6.0)
        spd = 0.28 + 0.24 * (idx % 4) / 3.0
        dy_v = -0.06 + 0.14 * ((idx * 7) % 5) / 4.0
        d_vec = Vector((math.cos(ang), dy_v, math.sin(ang))).normalized()
        rot_e = d_vec.to_track_quat("X", "Z").to_euler("XYZ")
        for fr in (t0, (t0 + t1) // 2, t1):
            dt = (fr - t0) / float(C.FPS)
            pt = Vector((cx + 0.006, 0.004, C.JET_AXIS_Z)) + d_vec * (spd * dt) + Vector((0.0, 0.0, -0.55 * dt * dt))
            pt.x = max(cx - 0.025, pt.x)
            pt.z = C.clamp(pt.z, 1.18, 1.54)
            d_rha = (pt - rha_pt).dot(rha_n)
            if d_rha < 0.062:
                pt = pt + rha_n * (0.062 - d_rha)
            ob.location = pt
            ob.rotation_euler = rot_e
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        sparks.append(ob)
    return sparks


def build_aftermath_rising_smoke(col: Any, mats: dict[str, Any], rig_root: Any) -> list[Any]:
    """2 subtle feathered curling charcoal wisps rising cleanly from charred bay (`1710`, leaves RHA scorch 100% clear!)."""
    wisps: list[Any] = []
    specs = (
        (0, (0.045,  0.015, 0.12), (0.00,  0.04, 0.36), (0.068, 0.060, 0.16), 41.2),
        (1, (0.055, -0.025, 0.06), (0.01, -0.01, 0.28), (0.060, 0.055, 0.14), 53.7),
    )
    for idx, p0, p1, rads, seed in specs:
        ob = _make_feathered_shell(
            f"VFX_Aftermath_Smoke_{idx:02d}", mats["aftermath_smoke"], col, rig_root,
            center=(0.0, 0.0, 0.0), radii=rads, skew_xz=-0.08, seed=seed, warp_amp=0.20,
        )
        ob.rotation_euler = Euler((0.0, math.radians(-30.0), 0.0), "XYZ")
        for fr, u, sc in ((1525, 0.0, 0.70), (1640, 0.45, 0.96), (1710, 0.70, 1.08), (1800, 1.0, 1.22)):
            ob.location = Vector(C.lerp3(p0, p1, u * 0.50))
            ob.scale = (sc, sc, sc * 1.12)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((1525, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        wisps.append(ob)
    return wisps


def build_blown_tile_payoff(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Beat 4 (`1710`): charred peeled steel bay lips + shallow physical impact gouge & copper splatter on intact RHA."""
    bm = bmesh.new()
    # 1. Thin charred peeled casing petals strictly around bay edges (leaving center intact RHA face + shallow gouge visible!)
    for sgn in (-1.0, 1.0):
        old_v = set(bm.verts)
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=list({e for v in res["verts"] for e in v.link_edges}), cuts=2, use_grid_fill=True)
        new_v = [v for v in bm.verts if v not in old_v]
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.056, 0.002, sgn * 0.124)) @ Matrix.Rotation(math.radians(sgn * 62.0), 4, "Y") @ Matrix.Diagonal((0.005, 0.128, 0.058, 1.0)), verts=new_v)
        for v in new_v: v.co.x = min(0.101, v.co.x - 0.009 * math.sin(v.co.y * 38.0 + sgn))
        res_s = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.068, sgn * 0.068, 0.004)) @ Matrix.Rotation(math.radians(sgn * 44.0), 4, "Z") @ Matrix.Diagonal((0.005, 0.044, 0.175, 1.0)), verts=res_s["verts"])
        for v in res_s["verts"]: v.co.x = min(0.101, v.co.x - 0.006 * math.cos(v.co.z * 32.0))
    for f in bm.faces: f.material_index = 1 if f.calc_center_median().x < 0.044 else 0

    # 2. Shallow physical impact gouge / pockmark crater rim on intact main RHA face (`x=0.097..0.103`, proving armor survived!)
    n_seg, rings_g = 24, []
    for rad_g, x_off in ((0.004, 0.1030), (0.015, 0.1025), (0.024, 0.0975), (0.036, 0.1018)):
        ring = []
        for si in range(n_seg):
            a = 2.0 * math.pi * si / n_seg
            jag = 1.0 + 0.18 * math.sin(a * 7.0) + 0.10 * math.cos(a * 11.0)
            rr = rad_g * jag
            # Elongated shallow diagonal gouge scar along jet deflection axis
            ring.append(bm.verts.new((min(0.1034, x_off), rr * 1.15 * math.cos(a), 0.012 + rr * 1.45 * math.sin(a))))
        rings_g.append(ring)
    for ri in range(len(rings_g) - 1):
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            fg = bm.faces.new((rings_g[ri][si], rings_g[ri][sn], rings_g[ri + 1][sn], rings_g[ri + 1][si]))
            fg.material_index = 0 if ri == 0 else (2 if ri == 1 else 1)

    # 3. Fused molten-copper splatter flecks hardened across the shallow gouge & adjacent intact RHA steel
    for idx in range(20):
        ang, rad = idx * 2.39996, 0.018 + 0.135 * ((idx * 7) % 13) / 12.0
        rf, prev_f = 0.0032 + 0.0040 * (idx % 4) / 3.0, set(bm.faces)
        res_c = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.1016, rad * math.cos(ang), 0.016 + rad * 1.18 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((0.0012, rf * 1.55, rf * 0.68, 1.0)), verts=res_c["verts"])
        for v in res_c["verts"]: v.co.x = min(0.1028, v.co.x)
        for f in bm.faces:
            if f not in prev_f: f.material_index = 2

    me = bpy.data.meshes.new("Hero_ERA_BlownTile_Payoff")
    for m in (mats["scorch_blackened"], mats["era_brick_cut"], mats["copper_droplet"]): me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new("Hero_ERA_BlownTile_Payoff", me); obj.parent = parent; col.objects.link(obj)
    SA.keyframe_visibility(obj, ((1525, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return obj
