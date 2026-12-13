"""hero_c4_aftermath.py — Unified Opaque Cauliflower Fireball, Smooth Smoke Column, Fractured Bench & Concrete Dust Impact (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]

# Smooth radial metaball lobes (dx, dy, dz, weight, power) -> ONE closed manifold cauliflower shell (ZERO overlapping spheres)
_FIREBALL_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.00,  0.00,  1.00, 0.44, 3.6),  # towering upper mushroom crown
    (-0.58, -0.10,  0.76, 0.32, 4.2),  # upper-left cauliflower lobe
    ( 0.62, -0.08,  0.74, 0.34, 4.2),  # upper-right cauliflower lobe
    (-0.88, -0.16,  0.22, 0.34, 4.0),  # left shoulder billow
    ( 0.90, -0.14,  0.28, 0.35, 4.0),  # right shoulder billow
    ( 0.04, -0.92,  0.24, 0.28, 4.4),  # forward billowing front face
    (-0.74, -0.24, -0.46, 0.26, 4.2),  # lower-left blast skirt
    ( 0.72, -0.20, -0.44, 0.28, 4.2),  # lower-right blast skirt
    ( 0.00,  0.86,  0.42, 0.30, 3.8),  # rear volume lobe
    (-0.34, -0.52,  0.76, 0.22, 5.0),  # front-left upper knuckle
    ( 0.36, -0.50,  0.78, 0.24, 5.0),  # front-right upper knuckle
)

_COLUMN_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.00,  0.00,  1.00, 0.56, 2.8),  # billowing mushroom cap
    (-0.62, -0.10,  0.76, 0.34, 4.0),  # left cap billow
    ( 0.64, -0.08,  0.74, 0.32, 4.0),  # right cap billow
    ( 0.00, -0.68,  0.54, 0.24, 4.2),  # front cap puff
    (-0.52, -0.14,  0.08, 0.18, 4.6),  # mid-stem left puff
    ( 0.50, -0.12,  0.14, 0.19, 4.6),  # mid-stem right puff
    ( 0.00,  0.10, -0.95, 0.26, 3.2),  # lower stem anchor
)

_PUFF_LOBES: tuple[tuple[float, float, float, float, float], ...] = (
    ( 0.00,  0.00,  1.00, 0.26, 3.4), (-0.75, -0.15,  0.45, 0.22, 4.0),
    ( 0.78, -0.12,  0.38, 0.24, 4.0), ( 0.05, -0.82, -0.10, 0.18, 4.2),
    (-0.40,  0.55, -0.45, 0.20, 3.8),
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
    mat: Any, parent: Any, loc: VEC3, phase: float = 0.0,
) -> Any:
    """Single closed manifold high-subdiv displaced cauliflower/smoke shell via smooth radial lobe field."""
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
        z_lift = 0.16 * max(0.0, d.z) ** 1.4
        v.co = Vector((d.x * r, d.y * r * 0.86, (d.z * r + z_lift) * z_stretch))
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.parent = Vector(loc), parent
    col.objects.link(obj)
    return obj


def build_three_layer_fireball(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Single unified opaque `subdiv=5` cauliflower fireball + `subdiv=4` center-bounded smoke column & 9 puffs."""
    shell = _make_metaball_shell(col, "VFX_Detonation_Fireball", _FIREBALL_LOBES, 0.58, 5, 0.13, 0.055, 1.16, mats.get("detonation_fireball"), root, C.C4_POS, 0.3)
    soot_col = _make_metaball_shell(col, "VFX_Volcanic_Soot_Column", _COLUMN_LOBES, 0.44, 4, 0.12, 0.045, 1.62, mats.get("fireball_soot_wisps"), root, C.C4_POS, 1.1)

    ld = bpy.data.lights.new("Light_C4_Detonation_Flash", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.68, 0.22), 0.55, 0.0
    fb_l_obj = bpy.data.objects.new("Light_C4_Detonation_Flash", ld)
    fb_l_obj.parent, fb_l_obj.location = root, Vector((0.0, -0.65, 1.58))
    col.objects.link(fb_l_obj)

    # 9 discrete smooth rising smoke puffs strictly bounded within |X| <= 1.05m so clean blue sky frames BOTH edges
    plume_specs = (
        (-0.56, 0.78, 1.55, 0.38), ( 0.60, 0.82, 1.65, 0.36),
        (-0.78, 0.88, 2.28, 0.44), ( 0.82, 0.86, 2.38, 0.42),
        (-0.42, 0.94, 2.95, 0.48), ( 0.46, 0.92, 3.05, 0.46),
        (-0.72, 1.00, 3.55, 0.46), ( 0.68, 0.98, 3.62, 0.44),
        ( 0.04, 1.05, 3.98, 0.52),
    )
    plumes = [
        _make_metaball_shell(col, f"VFX_Aftermath_Plume_{i}", _PUFF_LOBES, 0.72, 4, 0.11, 0.04, 1.06, mats.get("fireball_soot_wisps"), root, C.C4_POS, 0.8 * i)
        for i in range(len(plume_specs))
    ]

    f_det = C.EV["c4_detonation_boom"]
    fb_str, emb_str = [(1362, 0.0)], [(1362, 0.0)]
    key_fs = sorted(set(list(range(f_det, f_det + 16)) + list(range(1378, 1681, 4)) + [1364, 1398, 1456, 1495, 1520, 1548, 1680]))
    for f in key_fs:
        st = C.detonation_and_ibeam_state(float(f))
        dt = (f - f_det) / float(C.FPS)
        r_fb = st["fireball_r"]
        cool_fb = 1.0 - C.smoothstep(1475.0, 1538.0, float(f))
        shrink_fb = 1.0 - 0.55 * C.smoothstep(1505.0, 1544.0, float(f))
        pos_fb = Vector((0.0, 0.18 + 0.55 * C.smoothstep(1380.0, 1535.0, float(f)), st["fireball_z"]))

        sc_fb = max(0.01, r_fb * 0.86 * shrink_fb)
        shell.scale = (sc_fb * 0.98, sc_fb * 0.86, sc_fb * (0.98 + 0.12 * min(1.0, dt * 0.85)))
        shell.location = pos_fb
        shell.rotation_euler = Euler((dt * 0.12, dt * 0.10, dt * 0.22), "XYZ")
        shell.keyframe_insert("scale", frame=f); shell.keyframe_insert("location", frame=f); shell.keyframe_insert("rotation_euler", frame=f)

        u_sc = C.smoothstep(float(f_det + 12), 1548.0, float(f))
        u_sc2 = C.smoothstep(1548.0, 1680.0, float(f))
        soot_col.location = Vector((0.02, 0.82 + 0.28 * u_sc, 1.38 + 1.18 * u_sc + 0.55 * u_sc2))
        sc_w = max(0.05, 0.42 + 0.62 * u_sc + 0.14 * u_sc2)  # total width strictly <= 2.2m in center-back
        sc_h = max(0.05, 0.48 + 0.92 * u_sc + 0.24 * u_sc2)
        soot_col.scale = (sc_w, sc_w * 0.88, sc_h)
        soot_col.rotation_euler = Euler((0.04 * u_sc, -0.04 * u_sc2, 0.30 * u_sc + 0.20 * u_sc2), "XYZ")
        soot_col.keyframe_insert("location", frame=f); soot_col.keyframe_insert("scale", frame=f); soot_col.keyframe_insert("rotation_euler", frame=f)

        # Calibrated AgX flash: ~9.5kW at f=1363 -> ~2,340 W at f=1398 (ZERO bleached haze!)
        ld.energy = (9500.0 * math.exp(-dt * 2.40)) * cool_fb
        ld.keyframe_insert("energy", frame=f)
        # True AgX molten amber-gold strength: peak 28.0 at f=1364 -> ~18.0 at f=1398 -> 0.0 at f=1538
        fb_str.append((f, (14.5 + 13.8 * math.exp(-dt * 2.25)) * cool_fb))
        emb_str.append((f, 5.5 * C.smoothstep(1425.0, 1465.0, float(f)) * (0.50 + 0.50 * (1.0 - C.smoothstep(1465.0, 1660.0, float(f))))))

        u_pl = C.smoothstep(1425.0, 1548.0, float(f))
        u_dr = C.smoothstep(1548.0, 1680.0, float(f))
        for i, (px, py, pz, sr) in enumerate(plume_specs):
            pl = plumes[i]
            pl.location = Vector((px * (0.35 + 0.65 * u_pl + 0.16 * u_dr), py * (0.50 + 0.50 * u_pl), 1.05 + (pz - 0.95) * u_pl + 0.55 * u_dr))
            sc = max(0.01, sr * (0.42 + 0.64 * u_pl + 0.22 * u_dr))
            pl.scale = (sc * 1.06, sc * 0.92, sc * 1.04)
            pl.rotation_euler = Euler((0.18 * u_pl + i * 0.5, 0.22 * u_dr, 0.38 * u_pl + i * 0.9), "XYZ")
            pl.keyframe_insert("location", frame=f); pl.keyframe_insert("scale", frame=f); pl.keyframe_insert("rotation_euler", frame=f)

    ld.energy = 0.0; ld.keyframe_insert("energy", frame=1362)
    _key_val(mats.get("detonation_fireball"), "Fireball_Strength", fb_str)
    _key_val(mats.get("fireball_soot_wisps"), "Smoke_Ember_Strength", emb_str)
    SA.keyframe_visibility(shell, [(f_det, 1544)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(soot_col, [(f_det + 14, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    for pl in plumes:
        SA.keyframe_visibility(pl, [(1430, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return {"fireball": shell, "soot_column": soot_col, "aftermath_plumes": plumes, "fireball_light": fb_l_obj}


def _build_fractured_bench_halves(col: Any, mats: dict[str, Any], root: Any, f_det: int) -> list[Any]:
    """Swap intact bench slab at f=1363 for two ragged cratered concrete halves + blackened central crater mound."""
    for nm in ("Env_TestTable_TopSlab", "Env_TestTable_SteelRim"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            SA.keyframe_visibility(ob, [(1, f_det - 1)], C.TOTAL_FRAMES)
    pier_specs = (
        ("Env_TestTable_Pier_L", (-0.18, 0.16, -0.05), (14.0, -22.0, 12.0)),
        ("Env_TestTable_Pier_R", ( 0.22, 0.24, -0.04), (-11.0, 18.0, -16.0)),
        ("Env_TestTable_SteelBrace", (0.04, 0.22, -0.08), (18.0, -9.0, 14.0)),
    )
    for nm, dloc, drot in pier_specs:
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            l0, r0 = ob.location.copy(), ob.rotation_euler.copy()
            for f in (1, f_det, f_det + 14, 1460, 1548, 1680):
                u = C.smoothstep(float(f_det + 2), 1535.0, float(f))
                ob.location = l0 + Vector((dloc[0] * u, dloc[1] * u, dloc[2] * u))
                ob.rotation_euler = Euler((r0.x + math.radians(drot[0] * u), r0.y + math.radians(drot[1] * u), r0.z + math.radians(drot[2] * u)), "XYZ")
                ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)

    halves: list[Any] = []
    tb_y, tb_d, top_t = 0.13, 0.68, 0.140
    for side, sgn, dloc, drot in (
        ("L", -1.0, (-0.54, 0.28, -0.36), (22.0, -34.0, 18.0)),
        ("R",  1.0, ( 0.46, 0.48, -0.24), (-16.0, 26.0, -24.0)),
    ):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=6, use_grid_fill=True)
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            x = (sgn * 0.52) + ux * 0.88
            y = tb_y + uy * tb_d
            z = (C.BENCH_TOP_Z - top_t * 0.5) + uz * top_t
            if (sgn < 0 and ux > 0.35) or (sgn > 0 and ux < -0.35):
                jag = 0.065 * math.sin(y * 19.0 + z * 24.0 + sgn) + 0.032 * math.cos(y * 41.0 - z * 33.0)
                x += sgn * (-0.06 - abs(jag))
                z -= 0.025 * max(0.0, uz) * (0.5 + 0.5 * math.sin(y * 28.0))
            v.co = Vector((x, y, z))
        for fa in bm.faces:
            fa.material_index = 1 if abs(fa.calc_center_median().x) < 0.34 else 0
        me = bpy.data.meshes.new(f"VFX_Table_Slab_Fractured_{side}")
        for mk in ("concrete_table_macro", "concrete_scorched_crater"):
            if mats.get(mk) is not None:
                me.materials.append(mats[mk])
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"VFX_Table_Slab_Fractured_{side}", me)
        ob.parent = root
        col.objects.link(ob)
        for f in (f_det, f_det + 10, 1430, 1500, 1548, 1680):
            u = C.smoothstep(float(f_det + 1), 1540.0, float(f))
            ob.location = Vector((dloc[0] * u, dloc[1] * u, dloc[2] * u))
            ob.rotation_euler = Euler((math.radians(drot[0] * u), math.radians(drot[1] * u), math.radians(drot[2] * u)), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        halves.append(ob)

    # Blackened scorched crater debris apron on concrete pad beneath shattered bench
    bm_cr = bmesh.new()
    bmesh.ops.create_cone(bm_cr, cap_ends=True, cap_tris=False, segments=32, radius1=1.25, radius2=0.65, depth=0.045)
    for v in bm_cr.verts:
        if v.co.z > 0.0:
            r = math.hypot(v.co.x, v.co.y)
            v.co.z = 0.015 + 0.055 * math.exp(-((r - 0.72) ** 2) / 0.14) + 0.014 * math.sin(v.co.x * 11.0) * math.cos(v.co.y * 13.0)
        else:
            v.co.z = 0.002
    me_cr = bpy.data.meshes.new("VFX_Blast_Crater_Scorch")
    if mats.get("concrete_scorched_crater") is not None:
        me_cr.materials.append(mats["concrete_scorched_crater"])
    bm_cr.to_mesh(me_cr); bm_cr.free()
    cr = bpy.data.objects.new("VFX_Blast_Crater_Scorch", me_cr)
    cr.parent, cr.location = root, Vector((0.0, 0.14, 0.002))
    col.objects.link(cr)
    SA.keyframe_visibility(cr, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return [*halves, cr]


def _make_concrete_chunk_protos(mats: dict[str, Any]) -> list[Any]:
    specs = (
        ("VFX_Concrete_Chunk_Proto_0", (0.068, 0.044, 0.032), "concrete_table_macro", 0.34),
        ("VFX_Concrete_Chunk_Proto_1", (0.056, 0.052, 0.040), "concrete_scorched_crater", 0.42),
        ("VFX_Concrete_Chunk_Proto_2", (0.082, 0.036, 0.026), "concrete_cracked_wall", 0.38),
    )
    protos: list[Any] = []
    for idx, (nm, dims, mat_key, jag) in enumerate(specs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for vi, v in enumerate(bm.verts):
            f1 = 1.0 + jag * math.sin(vi * 2.7 + idx * 1.9) * math.cos(vi * 1.4 - idx)
            v.co = Vector((v.co.x * dims[0] * f1, v.co.y * dims[1] * f1, v.co.z * dims[2] * f1))
        me = bpy.data.meshes.new(nm)
        if mats.get(mat_key) is not None:
            me.materials.append(mats[mat_key])
        bm.to_mesh(me); bm.free()
        protos.append(me)
    return protos


def animate_aftermath_destruction(col: Any, mats: dict[str, Any], root: Any, env_info: dict[str, Any] | None) -> list[Any]:
    """Shatter concrete test bench into 2 ragged cratered halves, topple cinder blocks asymmetrically + 64 chunks."""
    f_det = C.EV["c4_detonation_boom"]
    bench_parts = _build_fractured_bench_halves(col, mats, root, f_det)
    if env_info:
        props = env_info.get("props") or {}
        # Distinct asymmetric blast trajectories for all 6 cinder blocks (knocked onto their sides amidst rubble)
        cb_trajs = (
            (-1.28, 0.42, 0.09, ( 92.0, -48.0,  36.0)), ( 1.04, 0.78, 0.11, (-84.0,  64.0, -52.0)),
            (-0.62, 0.56, 0.10, ( 88.0,  28.0,  72.0)), (-1.12, 0.92, 0.12, (-96.0, -74.0,  44.0)),
            ( 0.74, 0.34, 0.10, ( 86.0, -56.0, -68.0)), ( 1.36, 0.88, 0.11, (-92.0,  42.0,  84.0)),
        )
        for idx, cb in enumerate(props.get("cinder_block_target", ())):
            loc0, rot0 = cb.location.copy(), cb.rotation_euler.copy()
            dx, dy, z_end, drot = cb_trajs[idx % len(cb_trajs)]
            for f in (1, f_det, f_det + 14, 1455, 1548, 1680):
                u = C.smoothstep(float(f_det + 1), 1542.0, float(f))
                arc = (0.28 + 0.14 * (idx % 3)) * math.sin(math.pi * min(1.0, u))
                cb.location = Vector((loc0.x + dx * u, loc0.y + dy * u, max(z_end, C.lerp(loc0.z, z_end, u) + arc)))
                cb.rotation_euler = Euler((rot0.x + math.radians(drot[0] * u), rot0.y + math.radians(drot[1] * u), rot0.z + math.radians(drot[2] * u)), "XYZ")
                cb.keyframe_insert("location", frame=f); cb.keyframe_insert("rotation_euler", frame=f)

        for idx, dr in enumerate(props.get("explosive_steel_drum", ())):
            loc0, rot0 = dr.location.copy(), dr.rotation_euler.copy()
            sgn = -1.0 if loc0.x < 0.0 else 1.0
            for f in (1, f_det, f_det + 18, 1470, 1548, 1680):
                u = C.smoothstep(float(f_det + 5), 1540.0, float(f))
                dr.location = Vector((loc0.x + sgn * (0.55 + 0.18 * idx) * u, loc0.y + 0.48 * u, max(0.0, loc0.z + 0.30 * u)))
                dr.rotation_euler = Euler((rot0.x + math.radians((84.0 + 14.0 * idx) * u), rot0.y + math.radians(sgn * 70.0 * u), rot0.z), "XYZ")
                dr.keyframe_insert("location", frame=f); dr.keyframe_insert("rotation_euler", frame=f)

    protos = _make_concrete_chunk_protos(mats)
    debris: list[Any] = list(bench_parts)
    for idx in range(64):
        ob = bpy.data.objects.new(f"VFX_Concrete_Chunk_{idx:02d}", protos[idx % len(protos)])
        ob.parent = root
        col.objects.link(ob)
        ang = (idx * 2.39996) % (2.0 * math.pi)
        spd = 2.0 + (idx % 8) * 0.54
        ox, oy, oz = 0.45 * math.cos(ang * 1.7) * ((idx % 5) / 4.0), 0.08 + 0.20 * math.sin(ang * 1.3), 0.82 + 0.18 * ((idx % 4) / 3.0)
        vx, vy, vz = spd * math.cos(ang), 0.42 * spd * math.sin(ang) + 0.32, 1.95 + (idx % 7) * 0.58
        sc = 0.52 + 0.88 * ((idx % 6) / 5.0)
        ob.scale = (sc, sc * (0.78 + 0.14 * (idx % 3)), sc * (0.70 + 0.15 * ((idx + 1) % 3)))
        f0 = f_det + 1 + (idx % 4)
        for f in range(f0, C.TOTAL_FRAMES + 1, 8):
            t_raw = (f - f0) / float(C.FPS)
            t = t_raw if t_raw < 0.52 else 0.52 + (t_raw - 0.52) * 0.40
            z_raw = oz + vz * t - 4.40 * t * t
            z_pos = z_raw if z_raw >= 0.04 else (0.04 + abs(z_raw - 0.04) * 0.22 * math.exp(-max(0.0, t - 0.8) * 2.0))
            ob.location = Vector((ox + vx * t, oy + vy * t, max(0.035, z_pos)))
            ob.rotation_euler = Euler((t * (6.2 + (idx % 5) * 0.9), t * (4.8 - (idx % 4) * 0.8), t * (5.1 + (idx % 3))), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f0, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        debris.append(ob)
    return debris


from hero_c4_hammer_vfx import build_hammer_impact_vfx  # noqa: E402, F401
