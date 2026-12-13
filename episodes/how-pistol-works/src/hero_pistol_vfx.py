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
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = False, "XYZ"
    col.objects.link(obj)
    return obj


def _loft_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 24, n_t: int = 24) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(1, n_u):
        u, x = i / float(n_u), x_fn(i / float(n_u))
        rings.append([bm.verts.new((x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t), max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            bm.faces.new((r0[j], r0[(j + 1) % n_t], r1[(j + 1) % n_t], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True
    return _finish_vfx_mesh(name, bm, mat, col)


def _make_spark_mesh(name: str, radius: float, stretch: tuple[float, float, float], mat: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(stretch), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _make_flash_light(name: str, loc: tuple[float, float, float], radius: float, col: Any) -> Any:
    ld = bpy.data.lights.new(f"{name}_Data", type="POINT")
    ld.color, ld.energy, ld.shadow_soft_size = _AMBER_LIGHT_RGB, 0.0, radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    col.objects.link(obj)
    return obj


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


def _make_cotton_fleck_mesh(name: str, mat: Any, variant: int = 0) -> Any:
    """Subdivided 2-4mm organic curved cotton-twill confetti/lint fleck (smooth-shaded, ZERO straight sticks/rods)."""
    bm = bmesh.new()
    rx, ry, cup, th = (0.00165, 0.00120, 0.00032, 0.00022) if variant == 0 else (0.00125, 0.00095, 0.00024, 0.00018)
    n_pts = 8
    c_top, c_bot = bm.verts.new((0.0, 0.0, cup + th)), bm.verts.new((0.0, 0.0, cup - th))
    r_top, r_bot = [], []
    for k in range(n_pts):
        a = 2.0 * math.pi * k / n_pts
        wob = 0.78 + 0.24 * math.sin(2.0 * a + 1.3 * variant) + 0.14 * math.cos(3.0 * a - 0.7 * variant)
        px, py = rx * wob * math.cos(a), ry * wob * math.sin(a)
        pz = -cup * (0.45 * math.cos(2.0 * a) + 0.55)
        r_top.append(bm.verts.new((px, py, pz + th)))
        r_bot.append(bm.verts.new((px, py, pz - th)))
    for k in range(n_pts):
        kn = (k + 1) % n_pts
        bm.faces.new((c_top, r_top[k], r_top[kn])).smooth = True
        bm.faces.new((c_bot, r_bot[kn], r_bot[k])).smooth = True
        bm.faces.new((r_top[k], r_bot[k], r_bot[kn], r_top[kn])).smooth = True
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    for p in mesh.polygons: p.use_smooth = True
    return mesh


def _build_sparks_and_hat_graze(
    col: Any, mats: dict[str, Any],
    en_pos: tuple[float, float, float] = (1.364, 0.0, 0.0),
    ex_pos: tuple[float, float, float] = (1.468, -0.052, -0.002),
) -> dict[str, Any]:
    tf = C.TOTAL_FRAMES
    by, bz = C.BORE_Y, C.BORE_Z
    en_x, en_y, en_z = en_pos
    ex_x, ex_y, ex_z = ex_pos
    sp_mesh = _make_spark_mesh("VFX_SparkStreak_Mesh", 0.00038, (6.0, 0.35, 0.35), _mat(mats, "spark_amber"))
    configs = [
        # 1. Primer anvil spark burst shooting forward into powder bed (visibly bursting at f=244!)
        (241 + (i % 3), 14 + (i % 8), (C.PRIMER_X + 0.0004, -0.0044 - 0.0002 * (i % 4), 0.0), math.radians(-26.0 + 52.0 * i / 9.0), math.radians(-24.0 + 48.0 * ((i * 3) % 10) / 9.0), 0.015 + 0.007 * (i % 3))
        for i in range(10)
    ] + [
        # 2. Powder ignition hot embers leaping across exposed charcoal granules (visible at f=336!)
        (320 + (i % 8), 26 + (i % 12), (C.PRIMER_X + 0.004 + 0.0014 * i, -0.0042, -0.0015 + 0.0004 * (i % 7)), math.radians(-30.0 + 60.0 * ((i * 5) % 9) / 8.0), math.radians(-20.0 + 44.0 * ((i * 7) % 9) / 8.0), 0.016 + 0.008 * (i % 3))
        for i in range(10)
    ] + [
        # 3. Muzzle exit spark shower (f=619..655)
        (619 + (i % 4), 20 + (i % 12), (C.MUZZLE_X + 0.004, 0.0, 0.0), math.radians(-28.0 + 56.0 * ((i * 5 + 1) % 12) / 11.0), math.radians(-24.0 + 48.0 * ((i * 7 + 3) % 12) / 11.0), 0.14 + 0.09 * ((i * 3) % 5) / 4.0)
        for i in range(12)
    ] + [
        # 4. Crisp ballistic exit sparks blasting directly from pierced front-right cap exit rim (f=1530..1560!)
        (1530 + (k % 3), 24 + (k % 8), (ex_x + 0.003, ex_y, ex_z), math.radians(-24.0 + 40.0 * k / 9.0), math.radians(-14.0 + 32.0 * ((k * 3 + 1) % 10) / 9.0), 0.18 + 0.12 * (k % 3))
        for k in range(10)
    ]
    sparks: list[Any] = []
    for idx, (f0, dur, orig, az, el, dist) in enumerate(configs):
        obj = bpy.data.objects.new(f"VFX_Spark_{idx:02d}", sp_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        vx, vy, vz, f1 = math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el), min(tf, f0 + dur)
        for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, f1}):
            u = (f - f0) / float(max(1, dur))
            s = max(0.10, 1.0 - 0.80 * u)
            _key(obj, f, loc=(orig[0] + vx * dist * u, orig[1] + vy * dist * u, orig[2] + vz * dist * u - 0.025 * u * u), rot=(0.0, -el, az), scale=(s, s, s))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
        sparks.append(obj)

    # 11 tiny 2-4.5mm organic curved cotton-twill confetti/lint flecks connected directly to exit rim (0 rods/threads!)
    m_shred, m_char = _mat(mats, "cap_shred", "cap_red"), _mat(mats, "cap_strap", "cap_shred")
    fleck_meshes = [
        _make_cotton_fleck_mesh("VFX_CapFleck_Crimson", m_shred, 0),
        _make_cotton_fleck_mesh("VFX_CapFleck_Char", m_char, 1),
    ]
    shreds: list[Any] = []
    for k in range(11):
        obj = bpy.data.objects.new(f"VFX_Cap_Fleck_{k:02d}", fleck_meshes[0 if k % 3 != 2 else 1])
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        f0, dur = 1530 + (k % 3), 46 + 5 * (k % 4)
        f1 = min(tf, f0 + dur)
        ang = k * 2.39996323
        cone_r = 0.16 + 0.24 * ((k + 0.5) / 11.0)
        az, el = cone_r * math.cos(ang) - 0.10, cone_r * math.sin(ang) + 0.08
        dist = 0.022 + 0.082 * (k / 10.0)
        vx, vy, vz = math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)
        sc0 = 0.80 + 0.36 * ((k * 3) % 5) / 4.0
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, 1545, f1}):
            u = SA.clamp((f - f0) / float(max(1, dur)), 0.0, 1.0)
            u_drag = 1.0 - (1.0 - u) ** 1.75
            s_fade = sc0 * (1.0 - 0.55 * SA.smoothstep(0.65, 1.0, u))
            _key(
                obj, f,
                loc=(ex_x + 0.004 + vx * dist * u_drag, ex_y - 0.003 + vy * dist * u_drag, ex_z + vz * dist * u_drag - 0.042 * u * u),
                rot=(0.30 * (k + 1) * u * 8.0, -0.24 * (k + 2) * u * 7.0, 0.36 * (k + 1) * u * 6.0),
                scale=(s_fade, s_fade, s_fade),
            )
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
        shreds.append(obj)

    # Soft feathered translucent exit smoke puff anchored directly to exit rim + compact entry puff + lingering wisp
    m_cs = _mat(mats, "casing_smoke", "smoke_wisp")
    ex_smoke = _loft_x("VFX_Cap_ExitSmoke", m_cs, col, lambda u: 0.18 * u, lambda u, th: (0.0048 + 0.022 * math.sin(math.pi * u) * (0.65 + 0.50 * u)) * (1.0 + 0.22 * math.sin(3.0 * th + 5.0 * u)), n_u=20, n_t=18)
    for f in sorted(set(range(1530, 1604, 2)) | {1530, 1545, 1602}):
        u = SA.clamp((f - 1530.0) / 72.0, 0.0, 1.0)
        sx = 0.28 + 0.96 * SA.smoothstep(0.0, 0.22, u)
        sr = (0.35 + 0.85 * SA.smoothstep(0.0, 0.30, u)) * (1.0 - 0.55 * SA.smoothstep(0.55, 1.0, u))
        _key(ex_smoke, f, loc=(ex_x + 0.002 + 0.052 * u, ex_y - 0.004 - 0.006 * u, ex_z + 0.020 * u), rot=(0.04 * f, 0.0, -0.14), scale=(sx, sr, sr))
    en_smoke = _loft_x("VFX_Cap_EntrySmoke", m_cs, col, lambda u: -0.048 * u, lambda u, th: (0.0048 + 0.015 * math.sin(math.pi * u)) * (1.0 + 0.22 * math.cos(3.0 * th + 4.0 * u)), n_u=14, n_t=14)
    for f in sorted(set(range(1530, 1580, 3)) | {1530, 1545, 1578}):
        u = SA.clamp((f - 1530.0) / 48.0, 0.0, 1.0)
        s = (0.28 + 0.78 * SA.smoothstep(0.0, 0.25, u)) * (1.0 - 0.65 * SA.smoothstep(0.50, 1.0, u))
        _key(en_smoke, f, loc=(en_x - 0.003 - 0.016 * u, en_y - 0.004 * u, en_z + 0.018 * u), rot=(0.03 * f, 0.0, 0.0), scale=(s, s, s))
    wisp = _loft_x("VFX_Cap_HoleWisp", _mat(mats, "smoke_wisp"), col, lambda u: 0.13 * u, lambda u, th: (0.004 + 0.014 * math.sin(math.pi * u)) * (1.0 + 0.25 * math.sin(3.0 * th + 6.0 * u)), n_u=16, n_t=14)
    for f in sorted(set(range(1542, tf + 1, 6)) | {1542, 1545, 1600, tf}):
        u = SA.clamp((f - 1542.0) / float(tf - 1542), 0.0, 1.0)
        s = 0.55 + 0.75 * SA.smoothstep(0.0, 0.35, u) * (1.0 - 0.30 * SA.smoothstep(0.70, 1.0, u))
        _key(wisp, f, loc=(ex_x + 0.004 + 0.014 * u, ex_y - 0.003, ex_z + 0.003 + 0.045 * u), rot=(0.0, -1.32, 0.04 * f), scale=(s, s, s))
    for ob, win in ((ex_smoke, (1530, 1602)), (en_smoke, (1530, 1578)), (wisp, (1542, tf))):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(ob, [win], total_frames=tf)

    # Wispy supersonic bullet wake (r <= 0.0042m): cleanly exit-side ONLY (`x > ex_x`) after f=1532 (NEVER paints across cap!)
    wake = _loft_x(
        "VFX_Bullet_WakeStreak", _mat(mats, "bullet_wake", "spark_amber"), col,
        lambda u: -1.0 + 1.0 * u,
        lambda u, th: (0.0008 + 0.0033 * math.sin(math.pi * u) * (1.15 - 0.45 * u)) * (0.85 + 0.15 * math.sin(5.0 * th + 8.0 * u)),
        n_u=24, n_t=18,
    )
    for f in sorted(set(range(1506, 1570, 2)) | {1508, 1526, 1530, 1532, 1534, 1545, 1558, 1568}):
        ff = float(f)
        bx_f = C.bullet_x(ff) - 0.004
        env = SA.smoothstep(1508.0, 1522.0, ff) * (1.0 - SA.smoothstep(1556.0, 1569.0, ff))
        sw_r = max(0.15, 0.45 + 0.55 * env)
        if ff <= 1532.0:
            w_len = SA.clamp(bx_f - 1.10, 0.03, 0.24)
        else:
            w_len = max(0.015, bx_f - (ex_x + 0.022))  # Strictly clear of cap silhouette on exit side!
        _key(wake, f, loc=(bx_f, by, bz), rot=(0.68 * ff, 0.0, 0.0), scale=(w_len, sw_r, sw_r))
    SA.set_fcurve_interp(wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wake, [(1508, 1529), (1534, 1568)], total_frames=tf)
    return {"sparks": sparks, "cap_shreds": shreds, "exit_smoke": ex_smoke, "entry_smoke": en_smoke, "hole_wisp": wisp, "bullet_wake": wake}


def build_hero_pistol_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], dummy_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble primer flash, igniting embers, 35,000 PSI gas jet, muzzle blast, casing smoke & cap-pierce VFX."""
    _ = local_roots
    en_pos = tuple(float(v) for v in dummy_info["entry_pos_w"]) if (dummy_info and "entry_pos_w" in dummy_info) else (1.364, 0.0, 0.0)
    ex_pos = tuple(float(v) for v in dummy_info["exit_pos_w"]) if (dummy_info and "exit_pos_w" in dummy_info) else (1.468, -0.052, -0.002)
    return {**_build_primer_and_chamber_vfx(col, mats), **_build_muzzle_and_smoke_vfx(col, mats), **_build_sparks_and_hat_graze(col, mats, en_pos=en_pos, ex_pos=ex_pos)}
