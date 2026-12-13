"""hero_c4_hammer_vfx.py — Beat 2A Sledgehammer Concrete-Dust Shock Ring & 22 Dust/Putty Crumbs (ZERO Sparks, <= 350 lines)."""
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
    """Visceral horizontal concrete-dust shock ring + 22 flying concrete dust grains & white putty crumbs (ZERO sparks!)."""
    f_imp = C.EV["hammer_impact"]
    bm_d = bmesh.new()
    segs, p_segs = 44, 16
    grid = []
    for i in range(segs):
        a = 2.0 * math.pi * i / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(p_segs + 1):
            th = 2.0 * math.pi * j / float(p_segs)
            puff = 1.0 + 0.20 * math.sin(a * 6.0 + th * 2.0) + 0.12 * math.cos(a * 11.0 - th * 3.0)
            r = (0.056 + 0.022 * math.cos(th)) * puff
            z = 0.012 + 0.015 * math.sin(th) * puff
            row.append(bm_d.verts.new((r * ca, r * sa * 0.72, z)))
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
    dust.parent, dust.location = root, Vector((C.HAMMER_STRIKE_POS[0], 0.0, C.BENCH_TOP_Z + 0.022))
    col.objects.link(dust)
    for f in (f_imp, f_imp + 2, f_imp + 3, f_imp + 6, f_imp + 12, f_imp + 22, f_imp + 30):
        u = C.clamp((f - f_imp) / 30.0, 0.0, 1.0)
        sc_xy = 0.55 + 2.35 * (u ** 0.52)
        sc_z = 0.45 + 1.35 * math.sin(math.pi * min(1.0, u * 1.15))
        dust.scale = (sc_xy, sc_xy * 0.82, max(0.18, sc_z))
        dust.location = Vector((C.HAMMER_STRIKE_POS[0], -0.005 * u, C.BENCH_TOP_Z + 0.024 + 0.024 * u))
        dust.rotation_euler = Euler((0.0, 0.0, 0.42 * u), "XYZ")
        dust.keyframe_insert("scale", frame=f); dust.keyframe_insert("location", frame=f); dust.keyframe_insert("rotation_euler", frame=f)
    _key_val(mats.get("hammer_impact_dust"), "Hammer_Dust_Opacity", [(1, 0.0), (f_imp - 1, 0.0), (f_imp, 0.48), (f_imp + 3, 0.62), (f_imp + 10, 0.46), (f_imp + 28, 0.0)])
    SA.keyframe_visibility(dust, [(f_imp, f_imp + 30)], C.TOTAL_FRAMES)

    # 22 flying grey concrete dust grains & tiny white putty crumbs bursting outward around strike zone
    protos = []
    for pnm, mk, rad in (("VFX_Dust_Grain_Proto", "concrete_table_macro", 0.0032), ("VFX_Putty_Crumb_Proto", "c4_putty", 0.0026)):
        bm_g = bmesh.new()
        bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=rad)
        for vi, v in enumerate(bm_g.verts):
            v.co *= 1.0 + 0.34 * math.sin(vi * 3.1)
        me_g = bpy.data.meshes.new(pnm)
        if mats.get(mk) is not None:
            me_g.materials.append(mats[mk])
        bm_g.to_mesh(me_g); bm_g.free()
        protos.append(me_g)
    grains: list[Any] = []
    for idx in range(22):
        is_crumb = idx >= 14
        ob = bpy.data.objects.new(f"VFX_Hammer_Dust_Grain_{idx:02d}", protos[1 if is_crumb else 0])
        ob.parent = root
        col.objects.link(ob)
        ang = idx * (2.0 * math.pi / 22.0) + 0.22 * (idx % 3)
        spd = 0.72 + 0.14 * (idx % 6)
        ox = C.HAMMER_STRIKE_POS[0] + 0.048 * math.cos(ang)
        oy = 0.026 * math.sin(ang)
        oz = C.HAMMER_STRIKE_POS[2] + (0.003 if is_crumb else -0.006)
        vx, vy, vz = spd * math.cos(ang), 0.58 * spd * math.sin(ang) - 0.12, 0.42 + 0.12 * (idx % 5)
        sc = (0.75 + 0.65 * ((idx % 4) / 3.0)) * (1.15 if not is_crumb else 0.90)
        ob.scale = (sc, sc * 0.85, sc * 0.78)
        for f in (f_imp, f_imp + 3, f_imp + 7, f_imp + 13, f_imp + 20, f_imp + 28):
            t = (f - f_imp) / float(C.FPS)
            ob.location = Vector((ox + vx * t, oy + vy * t, max(C.BENCH_TOP_Z + 0.004, oz + vz * t - 3.60 * t * t)))
            ob.rotation_euler = Euler((t * 14.0 + idx, t * 11.0, t * 9.0), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f_imp, f_imp + 28)], C.TOTAL_FRAMES)
        grains.append(ob)
    return {"impact_dust": dust, "impact_grains": grains}
