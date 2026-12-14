"""hero_tank_vfx.py — Cinema V2 Multi-Shell Molten Fire, Muzzle Smoke Ring, Desert Dust Kickup, 28V Arc & Mach Cone (<= 348 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import tank_contract as C  # noqa: E402


def _set_smooth(mesh: Any) -> None:
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _make_point_light(name: str, color: tuple[float, float, float], radius: float, loc: tuple[float, float, float], col: Any) -> Any:
    ld = bpy.data.lights.new(name, "POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, float(radius), 0.0
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    for attr in ("visible_glossy", "visible_transmission", "visible_camera"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)
    col.objects.link(obj)
    return obj


def _subdivide_jagged_pts(pts: list[tuple[float, float, float]], subs: int, jit: float, seed: int) -> list[tuple[float, float, float]]:
    out: list[tuple[float, float, float]] = [pts[0]]
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        for s in range(1, subs + 1):
            u = s / float(subs)
            p = p0.lerp(p1, u)
            if s < subs:
                h1 = math.sin((i * 31 + s * 17 + seed * 13) * 1.618)
                h2 = math.cos((i * 23 + s * 41 + seed * 19) * 2.137)
                h3 = math.sin((i * 19 + s * 29 + seed * 7) * 1.913)
                p = Vector((p.x + h3 * jit * 0.35, p.y + h1 * jit, p.z + h2 * jit))
            out.append((p.x, p.y, p.z))
    return out


def _build_electric_arc(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """8 jagged 28V primer plasma arcs + soft cyan corona sheaths + controlled point-light bounce."""
    root = bpy.data.objects.new("VFX_Electric_Arc_Root", None)
    col.objects.link(root)
    branches = (
        (0.0012, 3, 0.0042, [(0.046, -0.004, 0.001), (0.058, -0.011, 0.007), (0.072, -0.006, -0.008), (0.088, -0.012, 0.006),
                             (0.114, -0.008, -0.006), (0.144, -0.013, 0.009), (0.176, -0.007, -0.008), (0.206, -0.012, 0.006), (0.228, -0.010, 0.003)]),
        (0.00085, 4, 0.0048, [(0.052, -0.006, 0.004), (0.064, -0.018, 0.019), (0.078, -0.022, 0.012), (0.096, -0.014, 0.017), (0.116, -0.018, 0.008), (0.132, -0.011, 0.013)]),
        (0.00085, 4, 0.0048, [(0.052, -0.006, -0.004), (0.065, -0.020, -0.018), (0.080, -0.016, -0.012), (0.098, -0.022, -0.019), (0.120, -0.014, -0.009), (0.142, -0.018, -0.014)]),
        (0.00065, 5, 0.0050, [(0.108, -0.012, 0.009), (0.130, -0.026, 0.024), (0.156, -0.032, 0.016), (0.180, -0.027, 0.031)]),
        (0.00065, 5, 0.0050, [(0.136, -0.006, -0.009), (0.158, -0.024, -0.026), (0.186, -0.030, -0.018), (0.210, -0.025, -0.033)]),
        (0.00095, 5, 0.0046, [(0.220, -0.012, 0.006), (0.236, -0.026, 0.022), (0.250, -0.036, 0.034), (0.264, -0.044, 0.042)]),
        (0.00095, 5, 0.0046, [(0.220, -0.012, -0.006), (0.236, -0.026, -0.022), (0.250, -0.036, -0.034), (0.264, -0.044, -0.042)]),
        (0.00075, 4, 0.0042, [(0.218, -0.014, 0.002), (0.232, -0.028, -0.010), (0.244, -0.038, 0.012), (0.258, -0.042, -0.008)]),
    )
    sheath_mat = mats.get("electric_arc_sheath", mats["electric_arc"])
    for idx, (bdepth, subs, jit, raw_pts) in enumerate(branches):
        pts = _subdivide_jagged_pts(raw_pts, subs, jit, idx + 1)
        for tag, r_val, mat_use, bres in (("Core", bdepth, mats["electric_arc"], 3), ("Sheath", 0.0036, sheath_mat, 4)):
            cd = bpy.data.curves.new(f"Electric_Arc_{tag}_{idx}", "CURVE")
            cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", r_val, bres
            cd.materials.append(mat_use)
            sp = cd.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            n_m1 = max(1, len(pts) - 1)
            for k, p in enumerate(pts):
                sp.points[k].co = (p[0], p[1], p[2], 1.0)
                sp.points[k].radius = 1.0 - 0.50 * (k / float(n_m1))
            obj = bpy.data.objects.new(f"VFX_Electric_Arc_{tag}_{idx}", cd)
            obj.parent, obj.visible_shadow = root, False
            col.objects.link(obj)
    l_gap = _make_point_light("VFX_Primer_Arc_Light", (0.62, 0.84, 1.0), 0.016, (0.115, -0.062, 0.008), col)
    l_bed = _make_point_light("VFX_Primer_Propellant_Light", (0.62, 0.84, 1.0), 0.036, (0.250, -0.055, 0.004), col)
    return root, l_gap, l_bed


def _build_displaced_plume(
    name: str, radius: float, scale_xyz: tuple[float, float, float], subdiv: int, noise_amp: float, mat: Any, col: Any, phase: float = 0.0, taper_x: float = 0.0,
) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in bm.verts:
        p = v.co
        w1 = 0.44 * math.sin(p.x * 11.0 + p.y * 8.5 + phase) + 0.34 * math.cos(p.y * 13.0 - p.z * 10.5 - phase)
        w2 = 0.26 * math.sin(p.z * 21.0 + p.x * 17.0 + phase * 1.7) + 0.14 * math.cos(p.x * 31.0 - p.y * 27.0 + phase * 2.3)
        d, tap = 1.0 + noise_amp * (w1 + w2), (1.0 - taper_x * max(0.0, p.x / max(1e-4, radius))) if taper_x > 0.0 else 1.0
        v.co = Vector((p.x * scale_xyz[0] * d, p.y * scale_xyz[1] * d * tap, p.z * scale_xyz[2] * d * tap))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_billowing_sand_plumes(name: str, lobes: tuple[tuple[float, float, float, float, float, float], ...], mat: Any, col: Any) -> Any:
    """Multi-lobe vertical billowing 3D Mojave sand plumes (Z height 0.8..1.4m, ZERO flat spilled-milk puddles)."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new()
    for idx, (ox, oy, oz, rx, ry, rz) in enumerate(lobes):
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in res["verts"]:
            p = v.co
            w = 1.0 + 0.28 * (0.6 * math.sin(p.x * 4.8 + p.z * 4.2 + idx * 1.7) + 0.4 * math.cos(p.y * 5.6 - p.x * 3.9 - idx))
            z_off = max(0.0, (p.z + 0.75) * 0.55) * rz * w
            v.co = Vector((ox + p.x * rx * w, oy + p.y * ry * w, oz + z_off))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_torus_vortex(name: str, major_r: float, minor_r: float, mat: Any, col: Any, axis: str = "X", n_maj: int = 44, n_min: int = 18, noise_amp: float = 0.14) -> Any:
    """Organic perturbed vortex ring torus for crisp charcoal muzzle smoke ring."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new()
    rings = []
    for i in range(n_maj):
        u = 2.0 * math.pi * i / n_maj
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(n_min):
            v = 2.0 * math.pi * j / n_min
            cv, sv = math.cos(v), math.sin(v)
            w = 1.0 + noise_amp * (0.6 * math.sin(5.0 * u + 2.0 * v) + 0.4 * math.cos(7.0 * u - 3.0 * v))
            rr, zz = major_r + minor_r * cv * w, minor_r * sv * w
            ring.append(bm.verts.new((zz, rr * cu, rr * su) if axis == "X" else (rr * cu, rr * su, zz)))
        rings.append(ring)
    for i in range(n_maj):
        in_ = (i + 1) % n_maj
        for j in range(n_min):
            jn = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_open_lathe_ring(name: str, profile: list[tuple[float, float]], mat: Any, col: Any, segs: int = 56, radial_noise: float = 0.0) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new()
    n_p, rings = max(1, len(profile) - 1), []
    for i, (x, r) in enumerate(profile):
        rear_w, ring = 1.0 - (i / float(n_p)), []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            rd = r * (1.0 + radial_noise * rear_w * (0.58 * math.sin(3.0 * ang + x * 13.0) + 0.42 * math.cos(5.0 * ang - x * 19.0))) if radial_noise > 0.0 else r
            ring.append(bm.verts.new((x, rd * math.cos(ang), rd * math.sin(ang))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_radial_sparks(name: str, count: int, span_x: float, cone_r: float, mat: Any, col: Any, r_tip: float = 0.0024) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new()
    for k in range(count):
        u, ang = (k + 0.5) / float(count), (k * 2.39996) % (2.0 * math.pi)
        rad = cone_r * (0.14 + 0.86 * u) * (0.45 + 0.55 * ((k * 37 % 100) / 100.0))
        slen, x_pos = 0.042 + 0.075 * ((k * 19 % 10) / 10.0), span_x * (0.06 + 0.94 * u)
        pitch = math.atan2(rad, max(0.08, x_pos))
        xf = Matrix.Translation((x_pos, rad * math.cos(ang), rad * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Rotation(pitch, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r_tip, radius2=r_tip * 0.16, depth=slen, matrix=xf)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_stub_smoke(col: Any, mats: dict[str, Any]) -> Any:
    """3 delicate cool blue-grey cordite wisps + 10 irregular scattered amber micro-sparks (NO vertical column!)."""
    root = bpy.data.objects.new("VFX_Stub_Smoke_Root", None)
    col.objects.link(root)
    for idx, (ox, oy, h, rad) in enumerate(((-0.022, 0.0, 0.38, 0.046), (0.026, -0.018, 0.44, 0.056), (0.004, 0.016, 0.34, 0.038))):
        mesh = bpy.data.meshes.new(f"Stub_Smoke_Wisp_{idx}"); mesh.materials.append(mats["stub_smoke"]); bm = bmesh.new()
        n_h, n_a, rings = 16, 24, []
        for i in range(n_h):
            u = i / float(n_h - 1)
            r = rad * (0.38 + 1.18 * u)
            dx, dy = ox + 0.045 * math.sin(u * 4.8 + idx * 1.6), oy + 0.030 * math.cos(u * 4.0 + idx * 1.2)
            rings.append([bm.verts.new((dx + r * math.cos(2.0 * math.pi * j / n_a), dy + r * math.sin(2.0 * math.pi * j / n_a), 0.082 + h * u)) for j in range(n_a)])
        for i in range(n_h - 1):
            for j in range(n_a):
                jn = (j + 1) % n_a
                bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
        obj = bpy.data.objects.new(f"Stub_Smoke_Wisp_{idx}", mesh); obj.parent, obj.visible_shadow = root, False; col.objects.link(obj)
    emb_me = bpy.data.meshes.new("VFX_Stub_Smoke_Embers"); emb_me.materials.append(mats["spark_amber"]); bm = bmesh.new()
    sparks = (
        (-0.095, -0.042, 0.055, 0.0014), (0.088, -0.052, 0.112, 0.0018), (-0.128, 0.025, 0.165, 0.0012),
        (0.115, 0.038, 0.078, 0.0016), (-0.058, -0.068, 0.210, 0.0013), (0.064, -0.032, 0.248, 0.0015),
        (-0.142, -0.015, 0.092, 0.0014), (0.136, -0.024, 0.184, 0.0012), (-0.072, 0.054, 0.295, 0.0015),
        (0.045, -0.074, 0.140, 0.0013),
    )
    for sx, sy, sz, er in sparks:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=er, matrix=Matrix.Translation((sx, sy, sz)))
    bm.to_mesh(emb_me); bm.free()
    emb_obj = bpy.data.objects.new("VFX_Stub_Smoke_Embers", emb_me); emb_obj.parent, emb_obj.visible_shadow = root, False; col.objects.link(emb_obj)
    return root


def _animate_vfx(
    arc_root: Any, arc_light: Any, arc_bed_light: Any,
    chamber_fire: Any, chamber_fire_rear: Any, chamber_sparks: Any, chamber_light: Any,
    muzzle_root: Any, smoke_ring: Any, shock_diamond: Any, muzzle_sparks: Any, dust_wave: Any, dust_ring: Any, muzzle_light: Any,
    bow_shock: Any, tail_shock: Any, nitro_light: Any, smoke_root: Any,
) -> None:
    dense = ((554, 646), (682, 922), (916, 1176), (1200, 1580), (1620, 2040))
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=8, dense_windows=dense)

    for fi in kfs:
        f = float(fi)
        ai, flick = C.primer_arc_intensity(f), 0.84 + 0.16 * abs(math.sin(f * 1.73))
        arc_root.scale = (1.0, max(0.01, ai * flick), max(0.01, ai * flick)); arc_root.keyframe_insert("scale", frame=fi)
        arc_light.data.energy, arc_bed_light.data.energy = 1.8 * ai * flick, 1.2 * ai * flick
        arc_light.data.keyframe_insert("energy", frame=fi); arc_bed_light.data.keyframe_insert("energy", frame=fi)

        bp, rx = C.casing_burn_progress(f), C.breech_recoil_x(f)
        cf_u = 0.0 if f >= 919.0 else max(bp, C.clamp(C.chamber_pressure_psi(f) / 80000.0, 0.0, 1.0))
        chamber_fire.location, chamber_fire.scale = (0.295 + 0.032 * cf_u + rx, 0.0, 0.0), (max(0.01, 0.36 + 0.56 * cf_u), max(0.01, 0.52 + 0.50 * cf_u), max(0.01, 0.52 + 0.50 * cf_u))
        chamber_fire_rear.location, chamber_fire_rear.scale = (0.265 + 0.028 * cf_u + rx, 0.0, 0.0), (max(0.01, 0.40 + 0.52 * cf_u), max(0.01, 0.56 + 0.46 * cf_u), max(0.01, 0.56 + 0.46 * cf_u))
        chamber_sparks.location, chamber_sparks.scale = (0.19 + 0.05 * bp + rx, 0.0, 0.0), (max(0.01, cf_u),) * 3
        chamber_light.data.energy = 8.0 * cf_u; chamber_light.data.keyframe_insert("energy", frame=fi)

        mb_rise = C.smoothstep(918.0, 1004.0, f)
        mb = mb_rise * (1.0 - C.smoothstep(1034.0, 1068.0, f))
        muzzle_root.location, muzzle_root.scale = (C.MUZZLE_X + 0.06 + 0.34 * mb_rise, 0.0, 0.0), (max(0.01, 0.18 + 0.94 * mb), max(0.01, 0.16 + 0.98 * mb), max(0.01, 0.16 + 0.98 * mb))
        sr_u, sr_env = C.clamp((f - 994.0) / 82.0, 0.0, 1.0), C.smoothstep(994.0, 1012.0, f) * (1.0 - C.smoothstep(1048.0, 1076.0, f))
        smoke_ring.location, smoke_ring.scale = (C.MUZZLE_X + 0.16 + 1.15 * sr_u, 0.0, 0.0), (max(0.01, 0.35 + 0.90 * sr_u), max(0.01, 0.32 + 1.35 * sr_u), max(0.01, 0.32 + 1.35 * sr_u) * max(0.25, sr_env))
        sd_u = C.clamp((f - 992.0) / 64.0, 0.0, 1.0)
        sd_env = math.sin(math.pi * sd_u) if 992.0 <= f <= 1056.0 else 0.0
        shock_diamond.location, shock_diamond.scale = (C.MUZZLE_X - 0.10 + 0.06 * sd_u, 0.0, 0.0), (max(0.01, 0.46 + 0.36 * sd_env), max(0.01, 0.44 + 0.48 * sd_env), max(0.01, 0.44 + 0.48 * sd_env))
        ms_u = C.clamp((f - 992.0) / 66.0, 0.0, 1.0)
        muzzle_sparks.location, muzzle_sparks.scale = (C.MUZZLE_X + 0.06 + 0.48 * ms_u, 0.0, 0.0), (max(0.01, 0.40 + 0.85 * ms_u), max(0.01, 0.35 + 1.02 * ms_u), max(0.01, 0.35 + 1.02 * ms_u))
        dw_u, dw_env = C.clamp((f - 994.0) / 84.0, 0.0, 1.0), C.smoothstep(994.0, 1014.0, f) * (1.0 - C.smoothstep(1046.0, 1082.0, f))
        dust_wave.location, dust_wave.scale = (C.MUZZLE_X + 0.35 + 0.72 * dw_u, -0.18, -1.97), (max(0.01, 0.58 + 0.92 * dw_u), max(0.01, 0.55 + 0.86 * dw_u), max(0.01, 0.35 + 0.82 * dw_env))
        dust_ring.location, dust_ring.scale = (C.MUZZLE_X + 0.10 + 0.48 * dw_u, -0.05, -1.97), (max(0.01, 0.62 + 1.05 * dw_u), max(0.01, 0.58 + 0.95 * dw_u), max(0.01, 0.32 + 0.76 * dw_env))
        muzzle_light.data.energy = 0.0 if f <= 918.0 else 1200.0 * max(mb, 0.75 * sd_env); muzzle_light.data.keyframe_insert("energy", frame=fi)

        _, dx = C.dart_pose(f)
        bs_u = C.smoothstep(1010.0, 1040.0, f) * (1.0 - C.smoothstep(1165.0, 1176.0, f))
        bow_shock.location, bow_shock.scale = (dx, 0.0, 0.0), (1.0, max(0.01, bs_u), max(0.01, bs_u))
        tail_shock.location, tail_shock.scale = (dx - 0.18, 0.0, 0.0), (1.0, max(0.01, bs_u * 0.85), max(0.01, bs_u * 0.85))
        n_ret = 0.65 * math.sin(math.pi * C.clamp((f - 1428.0) / 138.0, 0.0, 1.0)) if 1428.0 <= f <= 1566.0 else 0.0
        nitro_light.data.energy = 0.0 if 919.0 <= f <= 1175.0 else 14.0 * C.clamp(C.hydraulic_compression(f) * 0.75 + n_ret, 0.0, 1.0)
        nitro_light.data.keyframe_insert("energy", frame=fi)

        _, sloc, _ = C.stub_eject_pose(f)
        sm_sc = max(0.01, C.smoothstep(1620.0, 1680.0, f) * (1.0 - 0.35 * C.smoothstep(1920.0, 2040.0, f)))
        smoke_root.location, smoke_root.scale = sloc, (sm_sc, sm_sc, sm_sc * (0.85 + 0.15 * math.sin(f * 0.07)))
        for obj in (chamber_fire, chamber_fire_rear, chamber_sparks, muzzle_root, smoke_ring, shock_diamond, muzzle_sparks, dust_wave, dust_ring, bow_shock, tail_shock, smoke_root):
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("scale", frame=fi)

    for o in [arc_root] + list(arc_root.children_recursive): SA.keyframe_visibility(o, [(556, 644)], total_frames=C.TOTAL_FRAMES)
    for o in (chamber_fire, chamber_fire_rear, chamber_sparks): SA.keyframe_visibility(o, [(684, 918)], total_frames=C.TOTAL_FRAMES)
    for o in [muzzle_root] + list(muzzle_root.children_recursive): SA.keyframe_visibility(o, [(919, 1068)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(smoke_ring, [(994, 1076)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shock_diamond, [(992, 1058)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(muzzle_sparks, [(992, 1060)], total_frames=C.TOTAL_FRAMES)
    for o in (dust_wave, dust_ring): SA.keyframe_visibility(o, [(994, 1082)], total_frames=C.TOTAL_FRAMES)
    for o in (bow_shock, tail_shock): SA.keyframe_visibility(o, [(1012, 1175)], total_frames=C.TOTAL_FRAMES)
    for o in [smoke_root] + list(smoke_root.children_recursive): SA.keyframe_visibility(o, [(1620, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)


def build_hero_tank_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    _ = local_roots
    arc_root, arc_light, arc_bed_light = _build_electric_arc(col, mats)
    chamber_fire = _build_displaced_plume("VFX_Chamber_Fire_Core", 0.056, (3.10, 1.06, 1.06), 4, 0.24, mats["chamber_fire"], col, 0.3)
    chamber_fire_rear = _build_displaced_plume("VFX_Chamber_Fire_Rear", 0.044, (3.35, 1.02, 1.02), 4, 0.22, mats["chamber_fire"], col, 2.1)
    chamber_sparks = _build_radial_sparks("VFX_Chamber_Sparks", 44, 0.28, 0.054, mats["spark_amber"], col, 0.0020)
    chamber_light = _make_point_light("VFX_Chamber_Fire_Light", (1.0, 0.42, 0.015), 0.08, (0.34, -0.14, 0.02), col)

    muzzle_root = bpy.data.objects.new("VFX_Muzzle_Blast_Root", None); col.objects.link(muzzle_root)
    mb_throat = _build_displaced_plume("VFX_Muzzle_Blast_Throat", 0.28, (1.35, 0.78, 0.78), 4, 0.22, mats["muzzle_blast"], col, 2.7)
    mb_core = _build_displaced_plume("VFX_Muzzle_Blast_Core", 0.34, (1.50, 0.94, 0.94), 4, 0.24, mats["muzzle_blast"], col, 1.1)
    mb_main = _build_displaced_plume("VFX_Muzzle_Blast_Plume", 0.54, (1.20, 1.10, 1.10), 5, 0.30, mats["muzzle_blast"], col, 0.4)
    mb_wings = _build_displaced_plume("VFX_Muzzle_Blast_Wings", 0.40, (0.74, 1.36, 1.36), 4, 0.30, mats["muzzle_blast"], col, 1.9)
    mb_smoke = _build_displaced_plume("VFX_Muzzle_Smoke_Cloud", 0.64, (1.16, 1.24, 1.24), 4, 0.30, mats["muzzle_smoke"], col, 3.1)
    for o, loc in ((mb_throat, (-0.14, 0.0, 0.0)), (mb_core, (0.24, 0.0, 0.0)), (mb_main, (0.30, 0.0, 0.0)), (mb_wings, (0.06, 0.0, 0.0)), (mb_smoke, (0.38, 0.12, 0.16))):
        o.parent, o.location = muzzle_root, loc

    smoke_ring = _build_torus_vortex("VFX_Muzzle_SmokeRing", 0.54, 0.16, mats["muzzle_smoke"], col, axis="X", n_maj=44, n_min=16, noise_amp=0.18)
    mach_prof = [
        (0.00, 0.008), (0.06, 0.058), (0.12, 0.086), (0.18, 0.056), (0.23, 0.014),
        (0.28, 0.050), (0.35, 0.070), (0.42, 0.046), (0.47, 0.012),
        (0.52, 0.038), (0.59, 0.052), (0.67, 0.032), (0.74, 0.004),
    ]
    shock_diamond = _build_open_lathe_ring("VFX_Muzzle_Shock_Diamond", mach_prof, mats["shock_diamond"], col, 40, radial_noise=0.04)
    muzzle_sparks = _build_radial_sparks("VFX_Muzzle_Sparks", 64, 1.38, 0.64, mats["spark_amber"], col, 0.0026)
    dust_lobes_a = (
        (-0.85, -0.35, 0.0, 0.68, 0.55, 0.95), (0.05, -0.45, 0.0, 0.82, 0.62, 1.25), (0.95, -0.22, 0.0, 0.74, 0.58, 1.10),
        (-0.32, 0.42, 0.0, 0.76, 0.60, 1.35), (0.62, 0.48, 0.0, 0.70, 0.56, 1.05), (1.35, 0.18, 0.0, 0.62, 0.52, 0.85),
    )
    dust_lobes_b = (
        (-1.25, 0.12, 0.0, 0.58, 0.52, 0.88), (-0.55, -0.82, 0.0, 0.64, 0.55, 0.96), (0.45, -0.88, 0.0, 0.68, 0.56, 1.15),
        (1.42, -0.58, 0.0, 0.62, 0.50, 0.92), (0.18, 0.95, 0.0, 0.72, 0.58, 1.28), (1.12, 0.78, 0.0, 0.60, 0.54, 1.02),
    )
    dust_wave = _build_billowing_sand_plumes("VFX_Muzzle_Dust_Wave", dust_lobes_a, mats["dust_wave"], col)
    dust_ring = _build_billowing_sand_plumes("VFX_Muzzle_Dust_Ring", dust_lobes_b, mats["dust_wave"], col)
    muzzle_light = _make_point_light("VFX_Muzzle_Flash_Light", (1.0, 0.44, 0.020), 0.45, (C.MUZZLE_X + 0.65, -0.75, 0.24), col)
    bow_prof = [(0.04, 0.195), (0.12, 0.172), (0.20, 0.148), (0.29, 0.122), (0.38, 0.095), (0.47, 0.068), (0.55, 0.042), (0.61, 0.022), (0.65, 0.010), (C.DART_LEN_M, 0.002)]
    tail_prof = [(0.00, 0.165), (0.12, 0.128), (0.24, 0.092), (0.36, 0.056), (0.46, 0.024)]
    bow_shock = _build_open_lathe_ring("VFX_Dart_BowShock", bow_prof, mats["shock_ring"], col, 56, radial_noise=0.075)
    tail_shock = _build_open_lathe_ring("VFX_Dart_TailShock", tail_prof, mats["shock_ring"], col, 48, radial_noise=0.065)
    nitro_light = _make_point_light("VFX_Nitrogen_Pulse_Light", (1.0, 0.52, 0.06), 0.08, (0.72, -0.10, -0.175), col)
    smoke_root = _build_stub_smoke(col, mats)
    _animate_vfx(arc_root, arc_light, arc_bed_light, chamber_fire, chamber_fire_rear, chamber_sparks, chamber_light,
                 muzzle_root, smoke_ring, shock_diamond, muzzle_sparks, dust_wave, dust_ring, muzzle_light, bow_shock, tail_shock, nitro_light, smoke_root)
    print("[Hero_Tank_VFX] V2 multi-shell AgX fire, muzzle smoke ring, billowing sand plumes & Mach-5 shock cones.", flush=True)
    return {"arc_root": arc_root, "chamber_fire": chamber_fire, "muzzle_blast": muzzle_root, "shock_ring": shock_diamond, "bow_shock": bow_shock, "smoke_root": smoke_root}
