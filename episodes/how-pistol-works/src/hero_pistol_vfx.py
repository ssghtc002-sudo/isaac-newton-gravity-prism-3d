"""hero_pistol_vfx.py — Visible Primer Spark Flash, Igniting Embers, 35,000 PSI Gas Jet, Casing Smoke & Cap Graze (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import pistol_contract as C
import studio_animation as SA

_AMBER_LIGHT_RGB = (1.0, 0.48, 0.04)


def _mat(mats: dict[str, Any], key: str, fallback: str = "muzzle_flame") -> Any:
    return mats.get(key) or mats.get(fallback)


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)


def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = False, "XYZ"
    col.objects.link(obj); return obj


def _loft_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 24, n_t: int = 24) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(1, n_u):
        u, x = i / float(n_u), x_fn(i / float(n_u))
        rings.append([bm.verts.new((x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t), max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t): bm.faces.new((r0[j], r0[(j + 1) % n_t], r1[(j + 1) % n_t], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True
    return _finish_vfx_mesh(name, bm, mat, col)


def _make_spark_mesh(name: str, radius: float, stretch: tuple[float, float, float], mat: Any) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(stretch), verts=bm.verts); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free(); mesh.update(); return mesh


def _make_flash_light(name: str, loc: tuple[float, float, float], radius: float, col: Any) -> Any:
    ld = bpy.data.lights.new(f"{name}_Data", type="POINT")
    ld.color, ld.energy, ld.shadow_soft_size = _AMBER_LIGHT_RGB, 0.0, radius
    obj = bpy.data.objects.new(name, ld); obj.location = loc; col.objects.link(obj); return obj


def _build_primer_and_chamber_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    tf = C.TOTAL_FRAMES
    # Positioned VISIBLY in front of cutaway primer pocket (`Y = -0.0038`) shooting into powder bed!
    primer_flash = _loft_x(
        "VFX_Primer_SparkFlash", _mat(mats, "primer_spark"), col, lambda u: 0.0108 * u,
        lambda u, th: (0.00065 + 0.00205 * math.sin(math.pi * u)) * (0.56 + 0.44 * (abs(math.sin(5.0 * th + 3.0 * u)) ** 1.6)),
        n_u=20, n_t=24,
    )
    primer_flash.location = (C.PRIMER_X - 0.0002, -0.0032, C.BORE_Z)

    # 35,000 PSI molten amber-gold gas jet positioned unobstructed in front of cutaway bore back wall (`Y = -0.0022`)!
    chamber_gas = _loft_x(
        "VFX_Chamber_GasSurge", _mat(mats, "chamber_blast"), col, lambda u: 1.0 * u,
        lambda u, th: (0.0034 + 0.0015 * math.sin(math.pi * u)) * (0.82 + 0.22 * math.sin(4.0 * th + 9.0 * u)),
        n_u=32, n_t=24,
    )
    chamber_gas.location = (C.PRIMER_X + 0.0020, -0.0022, C.BORE_Z)
    lt_chamber = _make_flash_light("Light_Chamber_Flash", (C.CHAMBER_X + 0.008, -0.0045, 0.001), 0.004, col)

    for f in sorted(set(range(238, 342, 2)) | set(range(316, 654, 3)) | {1, 242, 244, 323, 336, 440, 551, 560, 585, 621, tf}):
        ff = float(f)
        p_env = SA.smoothstep(239.0, 243.0, ff) * (1.0 - SA.smoothstep(268.0, 332.0, ff))
        ps = max(0.06, 1.05 * p_env)
        _key(primer_flash, f, rot=(0.9 * ff, 0.0, 0.0), scale=(ps, ps, ps))
        g_env = C.powder_glow_u(ff)
        gas_len = max(0.013, min(C.MUZZLE_X + 0.006, C.bullet_x(ff) - 0.0045) - (C.PRIMER_X + 0.0020))
        rad_s = max(0.15, 0.72 + 0.52 * g_env)
        _key(chamber_gas, f, rot=(0.55 * ff, 0.0, 0.0), scale=(gas_len, rad_s, rad_s))
        lt_chamber.data.energy = 2.8 * p_env + 6.5 * g_env
        lt_chamber.data.keyframe_insert("energy", frame=f)

    SA.keyframe_visibility(primer_flash, [(240, 332)], total_frames=tf)
    SA.keyframe_visibility(chamber_gas, [(318, 650)], total_frames=tf)
    for ob in (primer_flash, chamber_gas):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("rotation_euler", "scale"))

    def _gas_opacity(ff: float) -> float:
        # Keep f=336 subtle (0.10) so glowing orange-amber powder granules shine cleanly; full surge f=440..585!
        return (0.10 * SA.smoothstep(318.0, 340.0, ff) + 0.90 * SA.smoothstep(410.0, 480.0, ff)) * (1.0 - SA.smoothstep(600.0, 650.0, ff))

    for mkey, nname, fn in (
        ("primer_spark", "SparkGain", lambda ff: SA.smoothstep(240.0, 243.0, ff) * (1.0 - SA.smoothstep(268.0, 332.0, ff))),
        ("chamber_blast", "BlastGain", C.powder_glow_u),
        ("chamber_blast", "GasOpacity", _gas_opacity),
    ):
        mat = mats.get(mkey)
        nd = mat.node_tree.nodes.get(nname) if (mat and mat.use_nodes) else None
        if nd is not None:
            for f in sorted(set(range(238, 656, 3)) | {1, 242, 244, 323, 336, 440, 551, 560, 585, 621, tf}):
                nd.outputs[0].default_value = float(fn(float(f)))
                nd.outputs[0].keyframe_insert("default_value", frame=f)
    return {"primer_flash": primer_flash, "chamber_gas": chamber_gas, "chamber_light": lt_chamber}


def _build_muzzle_and_smoke_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    tf = C.TOTAL_FRAMES
    m_flame = _loft_x(
        "VFX_Muzzle_Flame", _mat(mats, "muzzle_flame"), col, lambda u: 0.068 * u,
        lambda u, th: (0.0045 + 0.0220 * math.sin(math.pi * u) * (1.0 - 0.25 * u)) * (0.64 + 0.68 * (abs(math.cos(3.0 * th + 2.4 * u)) ** 2.2) + 0.30 * (abs(math.sin(4.0 * th - 3.0 * u)) ** 2.0)),
        n_u=24, n_t=26,
    )
    m_flame.location = (C.MUZZLE_X + 0.002, C.BORE_Y, C.BORE_Z)
    m_smoke = _loft_x("VFX_Muzzle_Smoke", _mat(mats, "smoke_wisp"), col, lambda u: 0.095 * u, lambda u, th: (0.0050 + 0.0260 * math.sin(math.pi * u) * (0.65 + 0.45 * u)) * (1.0 + 0.22 * math.sin(3.0 * th + 5.0 * u)), n_u=20, n_t=20)
    # Crisp dual silvery-grey hot gunsmoke plume trailing directly from spinning ejected brass casing at f=945!
    m_cs = _mat(mats, "casing_smoke", "smoke_wisp")
    c_smoke = _loft_x("VFX_Casing_Smoke", m_cs, col, lambda u: 0.056 * u, lambda u, th: (0.0038 + 0.0135 * math.sin(math.pi * u) * (0.7 + 0.4 * u)) * (1.0 + 0.28 * math.cos(3.0 * th + 5.0 * u)), n_u=20, n_t=18)
    c_tail = _loft_x("VFX_Casing_SmokeTail", m_cs, col, lambda u: 0.044 * u, lambda u, th: (0.0032 + 0.0105 * math.sin(math.pi * u)) * (1.0 + 0.26 * math.sin(4.0 * th + 4.0 * u)), n_u=18, n_t=16)
    lt_muzzle = _make_flash_light("Light_Muzzle_Flash", (C.MUZZLE_X + 0.028, -0.015, 0.005), 0.016, col)

    for f in sorted(set(range(614, 658)) | {1, tf}):
        env = C.muzzle_flash(float(f))
        s = max(0.03, 1.15 * env)
        _key(m_flame, f, rot=(1.1 * f, 0.0, 0.0), scale=(s, s * 0.92, s * 0.92))
        lt_muzzle.data.energy = 110.0 * env
        lt_muzzle.data.keyframe_insert("energy", frame=f)

    for f in sorted(set(range(620, 748, 3)) | {620, 748}):
        u = SA.clamp((f - 620.0) / 128.0, 0.0, 1.0)
        e = SA.smoothstep(0.0, 0.14, u) * (1.0 - SA.smoothstep(0.32, 1.0, u))
        _key(m_smoke, f, loc=(C.MUZZLE_X + 0.005 + 0.060 * u, 0.0, 0.028 * u), rot=(0.05 * f, 0.0, 0.0), scale=(0.4 + 1.2 * e, 0.4 + 0.9 * e, 0.4 + 0.9 * e))

    for f in sorted(set(range(922, 1060, 2)) | {922, 945, 1058}):
        _, cloc, _ = C.spent_casing_pose(float(f))
        u = SA.clamp((f - 922.0) / 136.0, 0.0, 1.0)
        s = max(0.28, 0.75 + 0.85 * math.sin(math.pi * u))
        # Trail curls smoothly back toward ejection port & upward from the hot spinning casing!
        _key(c_smoke, f, loc=(cloc[0] - 0.004, cloc[1] + 0.005, cloc[2] - 0.006), rot=(0.0, 0.95, -0.35), scale=(s, s, s))
        _key(c_tail, f, loc=(cloc[0] + 0.006, cloc[1] + 0.016, cloc[2] - 0.022), rot=(0.0, 1.15, 0.25), scale=(0.85 * s, 0.85 * s, 0.85 * s))

    SA.keyframe_visibility(m_flame, [(615, 654)], total_frames=tf)
    SA.keyframe_visibility(m_smoke, [(620, 748)], total_frames=tf)
    SA.keyframe_visibility(c_smoke, [(922, 1058)], total_frames=tf)
    SA.keyframe_visibility(c_tail, [(924, 1058)], total_frames=tf)
    for ob in (m_flame, m_smoke, c_smoke, c_tail):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))

    mat_mf = mats.get("muzzle_flame")
    fg_nd = mat_mf.node_tree.nodes.get("FlameGain") if (mat_mf and mat_mf.use_nodes) else None
    if fg_nd is not None:
        for f in sorted(set(range(614, 658)) | {1, tf}):
            fg_nd.outputs[0].default_value = float(C.muzzle_flash(float(f)))
            fg_nd.outputs[0].keyframe_insert("default_value", frame=f)
    return {"muzzle_flame": m_flame, "muzzle_smoke": m_smoke, "casing_smoke": c_smoke, "casing_tail": c_tail, "muzzle_light": lt_muzzle}


def _make_shock_ring_mesh(name: str, mat: Any) -> Any:
    """Slim swept 32x12 schlieren shockwave torus (r_min=0.0009, inverted Fresnel vapor shader)."""
    bm, n_u, n_v, r_maj, r_min = bmesh.new(), 32, 12, 0.015, 0.0009
    rings = []
    for i in range(n_u):
        th = 2.0 * math.pi * i / n_u
        cy, cz = math.cos(th), math.sin(th)
        rings.append([bm.verts.new((r_min * 1.35 * math.sin(2.0 * math.pi * j / n_v), (r_maj + r_min * math.cos(2.0 * math.pi * j / n_v)) * cy, (r_maj + r_min * math.cos(2.0 * math.pi * j / n_v)) * cz)) for j in range(n_v)])
    for i in range(n_u):
        r0, r1 = rings[i], rings[(i + 1) % n_u]
        for j in range(n_v):
            bm.faces.new((r0[j], r0[(j + 1) % n_v], r1[(j + 1) % n_v], r1[j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    return me


def _make_polymer_fleck_mesh(name: str, mat: Any, variant: int = 0) -> Any:
    """Subdivided 2-4mm matte synthetic ballistic polymer-foam fleck (100% non-gory, ZERO rods/threads)."""
    bm, n_pts = bmesh.new(), 8
    rx, ry, cup, th = (0.0019, 0.0014, 0.00036, 0.00025) if variant == 0 else (0.0014, 0.0011, 0.00028, 0.00020)
    c_top, c_bot = bm.verts.new((0.0, 0.0, cup + th)), bm.verts.new((0.0, 0.0, cup - th))
    r_top, r_bot = [], []
    for k in range(n_pts):
        a = 2.0 * math.pi * k / n_pts
        wob = 0.78 + 0.24 * math.sin(2.0 * a + 1.3 * variant) + 0.14 * math.cos(3.0 * a - 0.7 * variant)
        px, py, pz = rx * wob * math.cos(a), ry * wob * math.sin(a), -cup * (0.45 * math.cos(2.0 * a) + 0.55)
        r_top.append(bm.verts.new((px, py, pz + th))); r_bot.append(bm.verts.new((px, py, pz - th)))
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        bm.faces.new((c_top, r_top[k], r_top[kn])).smooth = True
        bm.faces.new((c_bot, r_bot[kn], r_bot[k])).smooth = True
        bm.faces.new((r_top[k], r_bot[k], r_bot[kn], r_top[kn])).smooth = True
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    for p in mesh.polygons: p.use_smooth = True
    return mesh


def _build_sparks_and_head_pierce(
    col: Any, mats: dict[str, Any],
    en_pos: tuple[float, float, float] = (1.3797, 0.0, 0.0),
    ex_pos: tuple[float, float, float] = (1.5020, 0.0, 0.0),
) -> dict[str, Any]:
    tf, by, bz = C.TOTAL_FRAMES, C.BORE_Y, C.BORE_Z
    en_x, en_y, en_z = en_pos
    ex_x, ex_y, ex_z = ex_pos
    fe, fx = C.EV["head_entry"], C.EV["head_exit"]
    sp_mesh = _make_spark_mesh("VFX_SparkStreak_Mesh", 0.00040, (6.4, 0.36, 0.36), _mat(mats, "spark_amber"))
    configs = [
        (241 + (i % 3), 14 + (i % 8), (C.PRIMER_X + 0.0004, -0.0044 - 0.0002 * (i % 4), 0.0), math.radians(-26.0 + 52.0 * i / 9.0), math.radians(-24.0 + 48.0 * ((i * 3) % 10) / 9.0), 0.015 + 0.007 * (i % 3))
        for i in range(10)
    ] + [
        (320 + (i % 8), 26 + (i % 12), (C.PRIMER_X + 0.004 + 0.0014 * i, -0.0042, -0.0015 + 0.0004 * (i % 7)), math.radians(-30.0 + 60.0 * ((i * 5) % 9) / 8.0), math.radians(-20.0 + 44.0 * ((i * 7) % 9) / 8.0), 0.016 + 0.008 * (i % 3))
        for i in range(10)
    ] + [
        (619 + (i % 4), 20 + (i % 12), (C.MUZZLE_X + 0.004, 0.0, 0.0), math.radians(-28.0 + 56.0 * ((i * 5 + 1) % 12) / 11.0), math.radians(-24.0 + 48.0 * ((i * 7 + 3) % 12) / 11.0), 0.14 + 0.09 * ((i * 3) % 5) / 4.0)
        for i in range(12)
    ] + [
        # 4. Crisp blazing golden entry kinetic sparks erupting off -X cheek rim right at f=1466!
        (fe + (k % 2) - 1, 14 + (k % 5), (en_x - 0.003, en_y - 0.002, en_z), math.radians(136.0 + 10.5 * k), math.radians(-28.0 + 56.0 * ((k * 3 + 1) % 10) / 9.0), 0.09 + 0.07 * (k % 3))
        for k in range(10)
    ] + [
        # 5. Blazing exit kinetic sparks tearing out +X exit cavity (f=1470..1498!)
        (fx + (k % 3), 20 + (k % 8), (ex_x + 0.003, ex_y, ex_z), math.radians(-26.0 + 52.0 * k / 11.0), math.radians(-20.0 + 40.0 * ((k * 3 + 1) % 12) / 11.0), 0.22 + 0.16 * (k % 3))
        for k in range(12)
    ]
    sparks: list[Any] = []
    for idx, (f0, dur, orig, az, el, dist) in enumerate(configs):
        obj = bpy.data.objects.new(f"VFX_Spark_{idx:02d}", sp_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        vx, vy, vz, f1 = math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el), min(tf, f0 + dur)
        for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, 1466, f1}):
            if f < f0 or f > f1: continue
            u = (f - f0) / float(max(1, dur))
            s = max(0.10, 1.0 - 0.80 * u)
            _key(obj, f, loc=(orig[0] + vx * dist * u, orig[1] + vy * dist * u, orig[2] + vz * dist * u - 0.025 * u * u), rot=(0.0, -el, az), scale=(s, s, s))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
        sparks.append(obj)

    # 3 Compact delicate schlieren Mach shock rings with animated distance fade via Object.color.R (ZERO plastic O-rings!)
    sr_mesh = _make_shock_ring_mesh("VFX_ShockRing_Mesh", _mat(mats, "shock_ring", "bullet_wake"))
    shock_rings: list[Any] = []
    for idx, (f0, f1, x0, x1, r0, r1) in enumerate((
        (fe, min(tf, fe + 16), en_x - 0.016, en_x - 0.056, 0.55, 1.95),
        (fx, min(tf, fx + 20), ex_x + 0.014, ex_x + 0.125, 0.65, 2.95),
        (fx + 3, min(tf, fx + 22), ex_x + 0.055, ex_x + 0.220, 0.55, 2.35),
    )):
        ob = bpy.data.objects.new(f"VFX_ShockRing_{idx:02d}", sr_mesh)
        ob.rotation_mode, ob.visible_shadow = "XYZ", False
        col.objects.link(ob)
        for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, 1466, 1478, f1}):
            if f < f0 or f > f1: continue
            u = SA.clamp((f - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            sc = r0 + (r1 - r0) * (u ** 0.78)
            fade = SA.smoothstep(0.0, 0.14, u) * (1.0 - SA.smoothstep(0.32, 1.0, u))
            _key(ob, f, loc=(x0 + (x1 - x0) * u, by, bz), rot=(0.0, 0.0, 0.0), scale=(0.75 + 0.35 * u, sc, sc))
            ob.color = (fade, 1.0, 1.0, 1.0); ob.keyframe_insert("color", frame=f)
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("location", "scale", "color"))
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=tf)
        shock_rings.append(ob)

    # 12 crisp matte charcoal-tan synthetic ballistic polymer flecks bursting out +X exit cavity
    fleck_meshes = [
        _make_polymer_fleck_mesh("VFX_PolymerFleck_Tan", _mat(mats, "cap_shred", "polymer_frame"), 0),
        _make_polymer_fleck_mesh("VFX_PolymerFleck_Char", _mat(mats, "cap_strap", "polymer_frame"), 1),
    ]
    shreds: list[Any] = []
    for k in range(12):
        obj = bpy.data.objects.new(f"VFX_Polymer_Fleck_{k:02d}", fleck_meshes[0 if k % 3 != 2 else 1])
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        f0, dur = fx + (k % 3), 38 + 3 * (k % 4)
        f1 = min(tf, f0 + dur)
        ang, cone_r = k * 2.39996323, 0.14 + 0.28 * ((k + 0.5) / 12.0)
        az, el, dist = cone_r * math.cos(ang) - 0.06, cone_r * math.sin(ang) + 0.05, 0.050 + 0.165 * (k / 11.0)
        vx, vy, vz, sc0 = math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el), 0.90 + 0.42 * ((k * 3) % 5) / 4.0
        for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, 1478, 1502, f1}):
            if f < f0 or f > f1: continue
            u = SA.clamp((f - f0) / float(max(1, dur)), 0.0, 1.0)
            u_drag = 1.0 - (1.0 - u) ** 1.65
            s_fade = sc0 * (1.0 - 0.48 * SA.smoothstep(0.68, 1.0, u))
            _key(obj, f, loc=(ex_x + 0.005 + vx * dist * u_drag, ex_y - 0.002 + vy * dist * u_drag, ex_z + vz * dist * u_drag - 0.044 * u * u), rot=(0.35 * (k + 1) * u * 8.0, -0.26 * (k + 2) * u * 7.0, 0.38 * (k + 1) * u * 6.0), scale=(s_fade, s_fade, s_fade))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
        shreds.append(obj)

    # Enriched +X exit dust cone + tight -X entry dust puff + anchored exit rim smoke wisp (NEVER detached beside cap!)
    m_cs = _mat(mats, "casing_smoke", "smoke_wisp")
    ex_smoke = _loft_x("VFX_Head_ExitSmoke", m_cs, col, lambda u: 0.24 * u, lambda u, th: (0.0068 + 0.032 * math.sin(math.pi * u) * (0.65 + 0.50 * u)) * (1.0 + 0.24 * math.sin(3.0 * th + 5.0 * u)), n_u=20, n_t=18)
    for f in sorted(set(range(fx, tf + 1, 2)) | {fx, 1478, 1502, tf}):
        u = SA.clamp((f - float(fx)) / max(1.0, float(tf - fx)), 0.0, 1.0)
        sx = 0.36 + 1.18 * SA.smoothstep(0.0, 0.24, u)
        sr = (0.42 + 1.02 * SA.smoothstep(0.0, 0.28, u)) * (1.0 - 0.38 * SA.smoothstep(0.58, 1.0, u))
        _key(ex_smoke, f, loc=(ex_x + 0.003 + 0.058 * u, ex_y - 0.004 * u, ex_z + 0.014 * u), rot=(0.05 * f, -0.10, -0.08), scale=(sx, sr, sr))
    en_smoke = _loft_x("VFX_Head_EntrySmoke", m_cs, col, lambda u: -0.056 * u, lambda u, th: (0.0054 + 0.016 * math.sin(math.pi * u)) * (1.0 + 0.22 * math.cos(3.0 * th + 4.0 * u)), n_u=14, n_t=14)
    for f in sorted(set(range(fe, min(tf, fe + 38) + 1, 2)) | {fe, 1466, 1478}):
        u = SA.clamp((f - float(fe)) / 38.0, 0.0, 1.0)
        s = (0.48 + 0.72 * SA.smoothstep(0.0, 0.22, u)) * (1.0 - 0.62 * SA.smoothstep(0.48, 1.0, u))
        _key(en_smoke, f, loc=(en_x - 0.003 - 0.018 * u, en_y - 0.003 * u, en_z + 0.010 * u), rot=(0.04 * f, 0.0, 0.0), scale=(s, s, s))
    wisp = _loft_x("VFX_Head_HoleWisp", _mat(mats, "smoke_wisp"), col, lambda u: 0.105 * u, lambda u, th: (0.0042 + 0.014 * math.sin(math.pi * u)) * (1.0 + 0.26 * math.sin(3.0 * th + 6.0 * u)), n_u=16, n_t=14)
    for f in sorted(set(range(1476, tf + 1, 3)) | {1476, 1502, tf}):
        u = SA.clamp((f - 1476.0) / float(max(1, tf - 1476)), 0.0, 1.0)
        s = 0.62 + 0.68 * SA.smoothstep(0.0, 0.35, u) * (1.0 - 0.20 * SA.smoothstep(0.78, 1.0, u))
        _key(wisp, f, loc=(ex_x + 0.002, ex_y - 0.001, ex_z + 0.001), rot=(0.04 * f, -0.52 - 0.16 * u, -0.06), scale=(s, s, s))
    for ob, win in ((ex_smoke, (fx, tf)), (en_smoke, (fe, min(tf, fe + 38))), (wisp, (1476, tf))):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(ob, [win], total_frames=tf)

    # Supersonic bullet wake: approach + piercing f=1466 (f=1448..1466) & blazing exit-side ONLY (f=1471..1496)
    wake = _loft_x("VFX_Bullet_WakeStreak", _mat(mats, "bullet_wake", "spark_amber"), col, lambda u: -1.0 + 1.0 * u, lambda u, th: (0.0010 + 0.0038 * math.sin(math.pi * u) * (1.15 - 0.45 * u)) * (0.85 + 0.15 * math.sin(5.0 * th + 8.0 * u)), n_u=24, n_t=18)
    for f in range(1448, 1497, 1):
        ff = float(f)
        bx_f = C.bullet_x(ff) - 0.0055
        env = SA.smoothstep(1448.0, 1456.0, ff) * (1.0 - SA.smoothstep(1488.0, 1496.0, ff))
        sw_r = max(0.18, 0.50 + 0.58 * env)
        w_len = SA.clamp(bx_f - 0.90, 0.03, 0.22) if ff < float(fx) else max(0.016, bx_f - (ex_x + 0.016))
        _key(wake, f, loc=(bx_f, by, bz), rot=(0.75 * ff, 0.0, 0.0), scale=(w_len, sw_r, sw_r))
    SA.set_fcurve_interp(wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wake, [(1448, 1466), (fx + 1, 1496)], total_frames=tf)
    return {"sparks": sparks, "shock_rings": shock_rings, "cap_shreds": shreds, "exit_smoke": ex_smoke, "entry_smoke": en_smoke, "hole_wisp": wisp, "bullet_wake": wake}


def build_hero_pistol_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], dummy_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble primer flash, igniting embers, 35,000 PSI gas jet, muzzle blast, casing smoke & blazing head-pierce VFX."""
    _ = local_roots
    en_pos = tuple(float(v) for v in dummy_info["entry_pos_w"]) if (dummy_info and "entry_pos_w" in dummy_info) else (C.DUMMY_HEAD_ENTRY_X, 0.0, 0.0)
    ex_pos = tuple(float(v) for v in dummy_info["exit_pos_w"]) if (dummy_info and "exit_pos_w" in dummy_info) else (C.DUMMY_HEAD_EXIT_X, 0.0, 0.0)
    return {**_build_primer_and_chamber_vfx(col, mats), **_build_muzzle_and_smoke_vfx(col, mats), **_build_sparks_and_head_pierce(col, mats, en_pos=en_pos, ex_pos=ex_pos)}
