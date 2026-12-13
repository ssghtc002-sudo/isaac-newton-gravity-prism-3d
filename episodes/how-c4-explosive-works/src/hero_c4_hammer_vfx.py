"""hero_c4_hammer_vfx.py — Beat 2A Grounded Warm-Tan Concrete Dust Shock Jet & Micro-Fine Grit + 3 Putty Flakes (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat and mat.use_nodes and mat.node_tree:
        n = mat.node_tree.nodes.get(node_name)
        if n is not None:
            sock = n.outputs[0]
            for f, v in pairs:
                sock.default_value = float(v)
                sock.keyframe_insert("default_value", frame=int(f))


def build_hammer_impact_vfx(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Thick grounded warm-tan concrete dust shock jet + 28 micro-fine dark/tan concrete grit + 3 low putty flakes."""
    f_imp = C.EV["hammer_impact"]
    bm_d = bmesh.new()
    segs, p_segs = 48, 16
    for r_base, r_tube, h_mul, z_off, ph in ((0.072, 0.032, 0.019, 0.012, 0.0), (0.044, 0.022, 0.014, 0.008, 1.7)):
        grid = []
        for i in range(segs):
            a = 2.0 * math.pi * i / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            row = []
            for j in range(p_segs + 1):
                th = 2.0 * math.pi * j / float(p_segs)
                puff = 1.0 + 0.22 * math.sin(a * 7.0 + th * 2.0 + ph) + 0.14 * math.cos(a * 11.0 - th * 3.0)
                r = (r_base + r_tube * math.cos(th)) * puff
                z = max(0.002, z_off + h_mul * math.sin(th) * puff)
                row.append(bm_d.verts.new((r * ca, r * sa * 0.78, z)))
            grid.append(row)
        for i in range(segs):
            i2 = (i + 1) % segs
            for j in range(p_segs):
                bm_d.faces.new((grid[i][j], grid[i2][j], grid[i2][j + 1], grid[i][j + 1]))
    me_d = bpy.data.meshes.new("VFX_Hammer_Impact_Dust")
    if mats.get("hammer_impact_dust") is not None:
        me_d.materials.append(mats["hammer_impact_dust"])
    bm_d.to_mesh(me_d); bm_d.free()
    for p in me_d.polygons:
        p.use_smooth = True
    dust = bpy.data.objects.new("VFX_Hammer_Impact_Dust", me_d)
    dust.parent, dust.location = root, Vector((C.HAMMER_STRIKE_POS[0], 0.0, C.BENCH_TOP_Z + 0.004))
    col.objects.link(dust)
    for f in (f_imp, f_imp + 2, f_imp + 3, f_imp + 6, f_imp + 12, f_imp + 22, f_imp + 30):
        u = C.clamp((f - f_imp) / 30.0, 0.0, 1.0)
        sc_xy = 0.65 + 2.45 * (u ** 0.50)
        sc_z = 0.55 + 1.25 * math.sin(math.pi * min(1.0, u * 1.12))
        dust.scale = (sc_xy, sc_xy * 0.85, max(0.22, sc_z))
        dust.location = Vector((C.HAMMER_STRIKE_POS[0], -0.008 * u, C.BENCH_TOP_Z + 0.004 + 0.012 * u))
        dust.rotation_euler = Euler((0.0, 0.0, 0.36 * u), "XYZ")
        dust.keyframe_insert("scale", frame=f); dust.keyframe_insert("location", frame=f); dust.keyframe_insert("rotation_euler", frame=f)
    _key_val(mats.get("hammer_impact_dust"), "Hammer_Dust_Opacity", [(1, 0.0), (f_imp - 1, 0.0), (f_imp, 0.60), (f_imp + 3, 0.78), (f_imp + 10, 0.56), (f_imp + 28, 0.0)])
    SA.keyframe_visibility(dust, [(f_imp, f_imp + 30)], C.TOTAL_FRAMES)

    # 28 micro-fine matte dark/tan concrete grit chips (rad=0.0008..0.0015, low speed near bench) + 3 low white putty flakes
    protos = []
    proto_specs = (
        ("VFX_Dust_Grit_Dark_Proto", "concrete_cracked_wall", 0.0010, (1.15, 0.85, 0.52)),
        ("VFX_Dust_Grit_Tan_Proto", "desert_gravel_terrain", 0.0013, (1.05, 0.90, 0.58)),
        ("VFX_Putty_Flake_Proto", "c4_putty", 0.0014, (1.20, 0.92, 0.32)),
    )
    for pnm, mk, rad, sq in proto_specs:
        bm_g = bmesh.new()
        bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=rad)
        for vi, v in enumerate(bm_g.verts):
            f1 = 1.0 + 0.36 * math.sin(vi * 3.1)
            v.co = Vector((v.co.x * sq[0] * f1, v.co.y * sq[1] * f1, v.co.z * sq[2] * f1))
        me_g = bpy.data.meshes.new(pnm)
        if mats.get(mk) is not None:
            me_g.materials.append(mats[mk])
        bm_g.to_mesh(me_g); bm_g.free()
        protos.append(me_g)

    grains: list[Any] = []
    for idx in range(31):
        is_flake = idx >= 28  # strictly 3 soft white putty flakes hugging low
        p_idx = 2 if is_flake else (idx % 2)
        ob = bpy.data.objects.new(f"VFX_Hammer_Putty_Flake_{idx-28:02d}" if is_flake else f"VFX_Hammer_Concrete_Grit_{idx:02d}", protos[p_idx])
        ob.parent = root; col.objects.link(ob)
        ang = (idx * 2.39996) % (2.0 * math.pi)
        spd = (0.15 + 0.04 * (idx - 28)) if is_flake else (0.26 + 0.06 * (idx % 6))
        ox = C.HAMMER_STRIKE_POS[0] + (0.044 if is_flake else (0.048 + 0.018 * (idx % 4))) * math.cos(ang)
        oy = (0.025 if is_flake else 0.032) * math.sin(ang)
        oz = (C.HAMMER_STRIKE_POS[2] - 0.004) if is_flake else (C.BENCH_TOP_Z + 0.007 + 0.004 * (idx % 3))
        vx, vy = spd * math.cos(ang), 0.62 * spd * math.sin(ang) - 0.06
        vz = (0.11 + 0.03 * (idx - 28)) if is_flake else (0.15 + 0.035 * (idx % 5))
        sc = (0.82 + 0.32 * ((idx % 4) / 3.0)) if not is_flake else (0.90 + 0.14 * (idx - 28))
        ob.scale = (sc, sc * 0.88, sc * 0.78)
        for f in (f_imp, f_imp + 3, f_imp + 7, f_imp + 13, f_imp + 20, f_imp + 28):
            t = (f - f_imp) / float(C.FPS)
            ob.location = Vector((ox + vx * t, oy + vy * t, max(C.BENCH_TOP_Z + 0.003, oz + vz * t - 3.90 * t * t)))
            ob.rotation_euler = Euler((t * 11.0 + idx, t * 9.0, t * 7.5), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f_imp, f_imp + 28)], C.TOTAL_FRAMES)
        grains.append(ob)
    return {"impact_dust": dust, "impact_grains": grains}
