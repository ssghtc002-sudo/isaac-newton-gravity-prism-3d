"""hero_smoke_clouds.py — Beat 1C Ignition Puff, Beat 3 Vent Volume, Fine Aerosol Motes & Beat 4 Smoke Wall Volume (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import smoke_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    n = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes and mat.node_tree) else None
    if n is None:
        return
    sock = n.outputs[0]
    for f, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))


def _make_volume_box(
    col: Any, name: str,
    x_rng: tuple[float, float], y_rng: tuple[float, float], z_rng: tuple[float, float],
    mat: Any, root: Any,
) -> Any:
    """Create a clean axis-aligned Cycles volume domain mesh in canister local space."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    cx, sx = 0.5 * (x_rng[0] + x_rng[1]), (x_rng[1] - x_rng[0])
    cy, sy = 0.5 * (y_rng[0] + y_rng[1]), (y_rng[1] - y_rng[0])
    cz, sz = 0.5 * (z_rng[0] + z_rng[1]), (z_rng[1] - z_rng[0])
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.rotation_mode = "XYZ"
    obj.parent = root
    obj.display_type = "WIRE"
    col.objects.link(obj)
    return obj


def build_primer_ignition_puff(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Beat 1C wispy translucent grey-amber primer ignition puff rising from M201A1 cutaway (`f=236..385`)."""
    mat = mats.get("primer_ignition_puff")
    puff = _make_volume_box(col, "VFX_Primer_Ignition_Puff", (-0.026, 0.026), (-0.026, 0.022), (0.116, 0.168), mat, root)
    d_pairs, p_pairs = [(1, 0.0), (234, 0.0)], [(234, 0.0)]
    for f in sorted(set(list(range(236, 392, 6)) + [238, 255, 270, 295, 340, 385])):
        u_in = C.smoothstep(236.0, 260.0, float(f))
        u_out = 1.0 - C.smoothstep(305.0, 385.0, float(f))
        d_pairs.append((f, 0.88 * u_in * u_out))
        p_pairs.append((f, -0.0014 * (f - 234)))
    _key_val(mat, "Puff_Density", [*d_pairs, (395, 0.0)])
    _key_val(mat, "Puff_Phase", p_pairs)
    SA.keyframe_visibility(puff, [(235, 388)], C.TOTAL_FRAMES)
    return puff


def build_beat3_vent_volume(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Beat 3A/3B unified Cycles `Principled Volume` 4-port curling plumes & cool-air condensation mist."""
    mat = mats.get("beat3_vent_volume")
    vol_obj = _make_volume_box(col, "VFX_Beat3_Vent_Volume", (-0.20, 0.20), (-0.18, 0.22), (0.106, 0.40), mat, root)

    jp_pairs, ph_pairs, cd_pairs = [(1, 0.0), (908, 0.0)], [(908, 0.0)], [(1, 0.0), (998, 0.0)]
    for f in sorted(set(list(range(910, 1268, 8)) + [912, 918, 948, 998, 1034, 1058, 1118, 1146, 1245, 1265])):
        st = C.smoke_mechanism_state(float(f))
        fade_out = 1.0 - C.smoothstep(1258.0, 1266.0, float(f))
        jp = C.clamp(st["vent_jet_power"], 0.0, 1.05) * fade_out
        cond = C.smoothstep(1002.0, 1126.0, float(f))
        jp_pairs.append((f, jp))
        ph_pairs.append((f, -0.0034 * (f - 908)))
        cd_pairs.append((f, cond))
    _key_val(mat, "Vent_Jet_Power", [*jp_pairs, (1268, 0.0)])
    _key_val(mat, "Vent_Phase", ph_pairs)
    _key_val(mat, "Condense_Amount", cd_pairs)
    SA.keyframe_visibility(vol_obj, [(909, 1265)], C.TOTAL_FRAMES)
    return vol_obj


def build_condensed_dye_specks_burst(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Beat 3B ultra-fine (`0.06-0.14mm`, <=15% old size) emerald aerosol motes strictly INSIDE turbulent vapor core."""
    bm, n_specks, v_spans = bmesh.new(), 320, []
    ga = 2.399963229728653
    for i in range(n_specks):
        u = (i + 0.5) / float(n_specks)
        ang = i * ga
        rad = 0.00006 + 0.00008 * ((i * 37) % 19) / 18.0
        # Keep strictly inside the dense vapor plume core & near focal plane (|y| <= 0.014m -> ZERO bokeh hexagons!)
        r0 = 0.004 + 0.014 * math.sqrt(u)
        p0 = Vector((r0 * math.cos(ang), r0 * math.sin(ang) * 0.45, 0.148 + 0.044 * ((i * 13) % 23) / 22.0))
        ang1 = ang + 1.15 + 0.65 * ((i % 7) / 6.0)
        r1 = 0.008 + 0.022 * (u ** 0.68)
        p1 = Vector((r1 * math.cos(ang1), r1 * math.sin(ang1) * 0.48, 0.168 + 0.072 * ((i * 17) % 29) / 28.0))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Translation(p0))
        v_spans.append((len(ret["verts"]), p1 - p0))

    me = bpy.data.meshes.new("VFX_Condensed_Dye_Specks")
    if mats.get("condensed_dye_specks") is not None:
        me.materials.append(mats["condensed_dye_specks"])
    bm.to_mesh(me)
    bm.free()
    specks = bpy.data.objects.new("VFX_Condensed_Dye_Specks", me)
    specks.rotation_mode, specks.parent = "XYZ", root
    col.objects.link(specks)

    specks.shape_key_add(name="Basis", from_mix=False)
    sk_burst = specks.shape_key_add(name="Burst", from_mix=False)
    vi = 0
    for cnt, delta in v_spans:
        for _ in range(cnt):
            sk_burst.data[vi].co = specks.data.vertices[vi].co + delta
            vi += 1

    sp_op = [(1, 0.0), (1054, 0.0)]
    for f in sorted(set(list(range(1056, 1246, 6)) + [1058, 1118, 1146, 1210, 1242])):
        ub = C.smoothstep(1056.0, 1190.0, float(f))
        fade = C.smoothstep(1056.0, 1088.0, float(f)) * (1.0 - C.smoothstep(1218.0, 1244.0, float(f)))
        sk_burst.value = C.clamp(ub, 0.0, 1.0)
        sk_burst.keyframe_insert("value", frame=f)
        specks.rotation_euler = Euler((0.0, 0.0, 0.012 * (f - 1056)), "XYZ")
        specks.keyframe_insert("rotation_euler", frame=f)
        sp_op.append((f, 0.52 * fade))
    _key_val(mats.get("condensed_dye_specks"), "Dye_Speck_Glow", [*sp_op, (1248, 0.0)])
    SA.keyframe_visibility(specks, [(1056, 1244)], C.TOTAL_FRAMES)
    return specks


def build_beat4_smoke_wall_volume(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Beat 4 Payoff: cumulus smoke-wall domain + tight vent-stem plume domain (same field, split for fine biased steps)."""
    mat, stem_mat = mats.get("beat4_smoke_wall_volume"), mats.get("beat4_smoke_stem_volume")
    wall = _make_volume_box(col, "VFX_SmokeWall_VolumeDomain", (-3.6, 4.0), (-0.12, 3.8), (-0.06, 3.4), mat, root)
    stem = _make_volume_box(col, "VFX_SmokeStem_VolumeDomain", *C.BEAT4_STEM_BOX, stem_mat, root) if (stem_mat and C.BEAT4_SPLIT) else None

    g_pairs, p_pairs, d_pairs = [(1, 0.0), (1258, 0.0)], [(1258, 0.0)], [(1, 0.0), (1258, 0.0)]
    for f in sorted(set(list(range(1260, C.TOTAL_FRAMES + 1, 10)) + [1262, 1266, 1275, 1314, 1383, 1476, C.TOTAL_FRAMES])):
        u_in = C.smoothstep(1259.0, 1274.0, float(f))
        u_grow = C.clamp(0.28 + 0.72 * C.smoothstep(1262.0, 1515.0, float(f)), 0.0, 1.0)
        g_pairs.append((f, u_grow))
        p_pairs.append((f, 0.0105 * (f - 1258)))
        d_pairs.append((f, u_in))
    for m in (mat, stem_mat):
        _key_val(m, "Wall_Growth", g_pairs)
        _key_val(m, "Wall_Phase", p_pairs)
        _key_val(m, "Wall_Density", d_pairs)
    for ob in (wall, stem):
        if ob is not None:
            SA.keyframe_visibility(ob, [(1260, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return wall
