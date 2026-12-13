"""hero_c4_aftermath.py — 3-Shell Feathered Fireball, Grounded Wind-Sheared Smoke, Obliterated Bench & Star-Ray Crater (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]

# Asymmetric billowing lobe fields (dx, dy, dz, weight, power) — ZERO mirror symmetry or hard potato shell
_CORE_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.08, -0.18,  0.92, 0.36, 3.4), (-0.72, -0.22,  0.34, 0.28, 3.8),
    ( 0.84, -0.12,  0.42, 0.32, 3.6), ( 0.14, -0.88,  0.10, 0.26, 4.0),
    (-0.56,  0.32, -0.45, 0.24, 3.8), ( 0.62,  0.26, -0.38, 0.26, 3.8),
)
_FIREBALL_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.14, -0.06,  0.98, 0.44, 3.2), (-0.64, -0.14,  0.68, 0.34, 3.8),
    ( 0.72, -0.08,  0.66, 0.38, 3.6), (-0.92, -0.18,  0.14, 0.36, 3.8),
    ( 0.96, -0.12,  0.26, 0.40, 3.6), ( 0.08, -0.94,  0.18, 0.32, 4.0),
    (-0.78, -0.26, -0.52, 0.30, 3.8), ( 0.76, -0.22, -0.48, 0.34, 3.8),
    ( 0.10,  0.88,  0.36, 0.30, 3.6), (-0.30, -0.56,  0.74, 0.24, 4.4),
    ( 0.44, -0.48,  0.72, 0.28, 4.4),
)
_COLUMN_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.28, -0.06,  0.96, 0.64, 2.4), (-0.54, -0.14,  0.78, 0.42, 3.2),
    ( 0.82, -0.10,  0.62, 0.48, 3.0), ( 0.16, -0.74,  0.52, 0.34, 3.6),
    (-0.48, -0.18,  0.04, 0.28, 3.8), ( 0.66, -0.12,  0.18, 0.34, 3.6),
    (-0.22, -0.16, -0.78, 0.46, 2.6), ( 0.34, -0.12, -0.82, 0.50, 2.6),
)
_SKIRT_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    (-0.88, -0.32,  0.18, 0.42, 3.0), ( 0.94, -0.24,  0.26, 0.48, 2.8),
    ( 0.14, -0.86,  0.16, 0.36, 3.4), (-0.42,  0.72,  0.22, 0.34, 3.2),
    ( 0.58,  0.68,  0.24, 0.36, 3.2), ( 0.12, -0.08,  0.94, 0.30, 3.4),
)
_PUFF_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.18, -0.08,  0.96, 0.30, 3.2), (-0.72, -0.18,  0.42, 0.26, 3.6),
    ( 0.84, -0.12,  0.34, 0.30, 3.4), ( 0.12, -0.84, -0.12, 0.22, 3.8),
    (-0.36,  0.58, -0.44, 0.24, 3.6),
)


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat and mat.use_nodes and mat.node_tree:
        n = mat.node_tree.nodes.get(node_name)
        if n is not None:
            sock = n.outputs[0]
            for f, v in pairs:
                sock.default_value = float(v)
                sock.keyframe_insert("default_value", frame=int(f))


def _make_metaball_shell(
    col: Any, name: str, lobes: tuple[tuple[float, float, float, float, float], ...],
    base_r: float, subdiv: int, amp1: float, amp2: float, z_stretch: float,
    mat: Any, parent: Any, loc: VEC3, phase: float = 0.0, x_shear: float = 0.0, floor_z: float | None = None,
) -> Any:
    """Closed manifold displaced billowing shell with optional +X wind shear and ground skirt flattening."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    norm_lobes = [(Vector((lx, ly, lz)).normalized(), w, p) for lx, ly, lz, w, p in lobes]
    for v in bm.verts:
        d = v.co.normalized()
        r = base_r
        for ld, w, pw in norm_lobes:
            dp = d.dot(ld)
            if dp > 0.0:
                r += w * (dp ** pw)
        n1 = math.sin(d.x * 4.4 + d.z * 3.8 + phase) * math.cos(d.y * 4.6 - d.z * 3.1 - phase)
        n2 = math.sin(d.x * 9.2 - d.y * 8.6 + phase * 1.4) * math.cos(d.z * 8.8 + d.x * 6.4)
        n3 = math.sin((d.x - d.y + d.z) * 14.5 + phase * 0.7) * 0.35
        r *= (1.0 + amp1 * n1 + amp2 * (n2 + n3))
        x = d.x * r + x_shear * (max(0.0, d.z + 0.55) ** 1.30)
        z = (d.z * r + 0.14 * (max(0.0, d.z) ** 1.35)) * z_stretch
        if floor_z is not None and z < floor_z:
            z = floor_z + 0.06 * (z - floor_z)
        v.co = Vector((x, d.y * r * 0.88, z))
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.parent = Vector(loc), parent
    col.objects.link(obj)
    return obj


def build_three_layer_fireball(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """3-shell nested feathered fireball (core + roaring mantle + grounded soot veil) + grounded wind-sheared smoke."""
    core = _make_metaball_shell(col, "VFX_Detonation_Fireball_Core", _CORE_LOBES, 0.52, 4, 0.14, 0.06, 0.96, mats.get("detonation_fireball_core"), root, C.C4_POS, 0.7)
    shell = _make_metaball_shell(col, "VFX_Detonation_Fireball", _FIREBALL_LOBES, 0.62, 5, 0.14, 0.06, 1.06, mats.get("detonation_fireball"), root, C.C4_POS, 0.3, x_shear=0.14)
    veil = _make_metaball_shell(col, "VFX_Detonation_Outer_Veil", _FIREBALL_LOBES, 0.76, 4, 0.15, 0.05, 1.02, mats.get("detonation_outer_veil"), root, C.C4_POS, 1.9, x_shear=0.22, floor_z=-0.92)
    base_skirt = _make_metaball_shell(col, "VFX_Smoke_Base_Skirt", _SKIRT_LOBES, 0.78, 4, 0.14, 0.05, 0.52, mats.get("fireball_soot_wisps"), root, (0.12, 0.25, 0.36), 2.4, x_shear=0.18, floor_z=-0.30)
    soot_col = _make_metaball_shell(col, "VFX_Volcanic_Soot_Column", _COLUMN_LOBES, 0.56, 4, 0.14, 0.05, 1.32, mats.get("fireball_soot_wisps"), root, C.C4_POS, 1.1, x_shear=0.46)

    ld = bpy.data.lights.new("Light_C4_Detonation_Flash", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.48, 0.10), 0.75, 0.0
    fb_l_obj = bpy.data.objects.new("Light_C4_Detonation_Flash", ld)
    fb_l_obj.parent, fb_l_obj.location = root, Vector((0.0, -1.35, 1.38))
    col.objects.link(fb_l_obj)

    # 7 strictly asymmetric overlapping billows tracing the +X wind-sheared mushroom column (ZERO detached boulders)
    plume_specs = (
        (-0.52, 0.35, 0.58, 0.68), ( 0.68, 0.28, 0.62, 0.72), (-0.36, 0.52, 1.36, 0.66),
        ( 0.54, 0.44, 1.54, 0.74), (-0.48, 0.64, 2.38, 0.78), ( 0.78, 0.58, 2.52, 0.86),
        ( 0.34, 0.68, 3.12, 0.88),
    )
    plumes = [
        _make_metaball_shell(col, f"VFX_Aftermath_Plume_{i}", _PUFF_LOBES, 0.74, 4, 0.13, 0.045, 0.92, mats.get("fireball_soot_wisps"), root, C.C4_POS, 0.9 * i, x_shear=0.18)
        for i in range(len(plume_specs))
    ]

    f_det = C.EV["c4_detonation_boom"]
    core_s, fb_s, fb_op, vl_op, sm_op, emb_s = [(1362, 0.0)], [(1362, 0.0)], [(1362, 0.0)], [(1362, 0.0)], [(1362, 0.0)], [(1362, 0.0)]
    key_fs = sorted(set(list(range(f_det, f_det + 16)) + list(range(1378, 1681, 4)) + [1364, 1398, 1456, 1495, 1520, 1548, 1680]))
    for f in key_fs:
        st = C.detonation_and_ibeam_state(float(f))
        dt = (f - f_det) / float(C.FPS)
        r_fb = st["fireball_r"]
        cool_c = 1.0 - C.smoothstep(1435.0, 1495.0, float(f))
        cool_fb = 1.0 - C.smoothstep(1475.0, 1538.0, float(f))
        shrink_fb = 1.0 - 0.50 * C.smoothstep(1505.0, 1544.0, float(f))
        drift_x = 0.22 * C.smoothstep(1380.0, 1548.0, float(f))

        # (a) Inner blinding core low over bench (r~0.65x)
        sc_c = max(0.01, r_fb * 0.64 * (1.0 - 0.45 * C.smoothstep(1450.0, 1495.0, float(f))))
        core.scale, core.location = (sc_c * 1.08, sc_c * 0.90, sc_c * 0.88), Vector((drift_x * 0.3, 0.10, 1.14 + 0.24 * C.smoothstep(float(f_det), 1420.0, float(f))))
        core.rotation_euler = Euler((dt * 0.14, dt * 0.12, dt * 0.26), "XYZ")
        core.keyframe_insert("scale", frame=f); core.keyframe_insert("location", frame=f); core.keyframe_insert("rotation_euler", frame=f)

        # (b) Mid turbulent roaring flame mantle (r~1.0x, feathered rim)
        sc_fb = max(0.01, r_fb * 0.94 * shrink_fb)
        shell.scale = (sc_fb * 1.04, sc_fb * 0.88, sc_fb * (0.94 + 0.14 * min(1.0, dt * 0.85)))
        shell.location = Vector((drift_x * 0.6, 0.16 + 0.46 * C.smoothstep(1380.0, 1535.0, float(f)), st["fireball_z"] - 0.08))
        shell.rotation_euler = Euler((dt * 0.10, dt * 0.09, dt * 0.20), "XYZ")
        shell.keyframe_insert("scale", frame=f); shell.keyframe_insert("location", frame=f); shell.keyframe_insert("rotation_euler", frame=f)

        # (c) Outer grounded dark charcoal billowing soot veil connecting seamlessly to bench
        sc_v = max(0.01, r_fb * 1.16)
        veil.scale = (sc_v * 1.12, sc_v * 0.94, sc_v * 0.96)
        veil.location = Vector((drift_x * 0.9, 0.24 + 0.40 * C.smoothstep(1380.0, 1548.0, float(f)), 1.06 + 0.42 * C.smoothstep(1395.0, 1548.0, float(f))))
        veil.rotation_euler = Euler((dt * 0.06, -dt * 0.05, dt * 0.14), "XYZ")
        veil.keyframe_insert("scale", frame=f); veil.keyframe_insert("location", frame=f); veil.keyframe_insert("rotation_euler", frame=f)

        # Grounded base skirt (Z=0.05..0.85m, ZERO air gap!) + wind-sheared mushroom column
        u_sc = C.smoothstep(float(f_det + 10), 1548.0, float(f))
        u_sc2 = C.smoothstep(1548.0, 1680.0, float(f))
        base_skirt.location = Vector((0.12 + 0.28 * u_sc + 0.16 * u_sc2, 0.28 + 0.18 * u_sc, 0.34 + 0.10 * u_sc))
        base_skirt.scale = (1.05 + 0.62 * u_sc + 0.18 * u_sc2, 0.92 + 0.44 * u_sc, 0.72 + 0.42 * u_sc)
        base_skirt.rotation_euler = Euler((0.0, 0.0, 0.18 * u_sc + 0.12 * u_sc2), "XYZ")
        base_skirt.keyframe_insert("location", frame=f); base_skirt.keyframe_insert("scale", frame=f); base_skirt.keyframe_insert("rotation_euler", frame=f)

        soot_col.location = Vector((0.16 + 0.34 * u_sc + 0.26 * u_sc2, 0.56 + 0.22 * u_sc, 1.18 + 0.68 * u_sc + 0.42 * u_sc2))
        soot_col.scale = (0.72 + 0.56 * u_sc + 0.18 * u_sc2, 0.66 + 0.46 * u_sc, 0.78 + 0.68 * u_sc + 0.22 * u_sc2)
        soot_col.rotation_euler = Euler((0.03 * u_sc, 0.05 * u_sc, 0.24 * u_sc + 0.16 * u_sc2), "XYZ")
        soot_col.keyframe_insert("location", frame=f); soot_col.keyframe_insert("scale", frame=f); soot_col.keyframe_insert("rotation_euler", frame=f)

        # Boosted warm orange bounce on foreground concrete pad & rubble (~24kW -> ~7.2kW at f=1398)
        ld.energy = (24000.0 * math.exp(-dt * 2.05)) * cool_fb
        ld.keyframe_insert("energy", frame=f)
        core_s.append((f, (24.0 + 22.0 * math.exp(-dt * 2.2)) * cool_c))
        fb_s.append((f, (18.0 + 14.0 * math.exp(-dt * 1.9)) * cool_fb))
        fb_op.append((f, 0.96 * cool_fb))
        vl_op.append((f, 0.78 * C.smoothstep(float(f_det), float(f_det + 14), float(f)) * (1.0 - C.smoothstep(1500.0, 1556.0, float(f)))))
        sm_op.append((f, 0.90 * C.smoothstep(float(f_det + 12), 1460.0, float(f))))
        emb_s.append((f, 6.2 * C.smoothstep(1425.0, 1465.0, float(f)) * (0.48 + 0.52 * (1.0 - C.smoothstep(1465.0, 1660.0, float(f))))))

        u_pl, u_dr = C.smoothstep(1415.0, 1548.0, float(f)), C.smoothstep(1548.0, 1680.0, float(f))
        for i, (px, py, pz, sr) in enumerate(plume_specs):
            pl = plumes[i]
            pl.location = Vector((px * (0.35 + 0.65 * u_pl) + 0.24 * u_pl + 0.28 * u_dr, py * (0.55 + 0.45 * u_pl), 0.36 + (pz - 0.36) * u_pl + 0.42 * u_dr))
            sc = max(0.01, sr * (0.48 + 0.62 * u_pl + 0.20 * u_dr))
            pl.scale = (sc * 1.14, sc * 0.94, sc * 0.92)
            pl.rotation_euler = Euler((0.14 * u_pl + i * 0.5, 0.16 * u_dr, 0.32 * u_pl + i * 0.8), "XYZ")
            pl.keyframe_insert("location", frame=f); pl.keyframe_insert("scale", frame=f); pl.keyframe_insert("rotation_euler", frame=f)

    ld.energy = 0.0; ld.keyframe_insert("energy", frame=1362)
    _key_val(mats.get("detonation_fireball_core"), "Fireball_Core_Strength", core_s)
    _key_val(mats.get("detonation_fireball"), "Fireball_Strength", fb_s)
    _key_val(mats.get("detonation_fireball"), "Fireball_Opacity", fb_op)
    _key_val(mats.get("detonation_outer_veil"), "Outer_Veil_Opacity", vl_op)
    _key_val(mats.get("fireball_soot_wisps"), "Smoke_Opacity", sm_op)
    _key_val(mats.get("fireball_soot_wisps"), "Smoke_Ember_Strength", emb_s)
    SA.keyframe_visibility(core, [(f_det, 1495)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(shell, [(f_det, 1544)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(veil, [(f_det + 2, 1556)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(base_skirt, [(f_det + 8, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(soot_col, [(f_det + 12, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    for pl in plumes:
        SA.keyframe_visibility(pl, [(1420, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return {"fireball_core": core, "fireball": shell, "fireball_veil": veil, "smoke_skirt": base_skirt, "soot_column": soot_col, "aftermath_plumes": plumes, "fireball_light": fb_l_obj}


from hero_c4_hammer_vfx import build_hammer_impact_vfx  # noqa: E402, F401
from hero_c4_rubble import animate_aftermath_destruction  # noqa: E402, F401
