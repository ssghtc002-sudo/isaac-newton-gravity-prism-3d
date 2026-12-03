"""
hero_drop_quench.py — Hero Intact Crystal Drop, Polariscope Cutaway & Stage 2 Molten Quench
Episode: `prince-ruperts-drop` (Blender 5.3.0 Cycles AgX Standard, <= 330 lines).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import prd_contract as C  # noqa: E402
import studio_animation as sa  # noqa: E402

DROP_Z, DROP_NOSE_X, DROP_TAIL_X = float(getattr(C, "DROP_Z", C.DROP_CENTER[2])), float(C.DROP_NOSE_X), float(getattr(C, "DROP_TAIL_X", C.DROP_TAIL_TIP_X))
HERO_VIS = [(1, 300), (751, 900), (1051, 1351), (1531, 1800)]
CUTAWAY_VIS, QUENCH_VIS = [(601, 750), (901, 1050)], [(301, 600)]


def _new_obj(name: str, mesh: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.visible_shadow = Vector(loc), shadow
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _key_val_node(mat: Any, name: str, pairs: list[tuple[int, float]], interp: str = "LINEAR") -> None:
    if not mat or not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return
    nt = mat.node_tree
    node = nt.nodes.get(name) or next((n for n in nt.nodes if n.type == "VALUE" and name in (n.name, n.label)), None)
    if node is None:
        return
    sock = node.outputs[0]
    for fr, val in pairs:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=int(fr))
    sa.set_fcurve_interp(nt, interp=interp, data_paths=(f'nodes["{node.name}"].outputs[0].default_value',))


def _finalize_mesh(name: str, bm: Any, mat: Any, flat_cut_y: bool = False) -> Any:
    """Append material BEFORE `bm.to_mesh()` (Blender 5.3 rule) & assign smooth normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = not (flat_cut_y and poly.normal.y < -0.95)
    mesh.update()
    return mesh


def _ring_x(bm: Any, x: float, r: float, angles: list[float]) -> list[Any]:
    return [bm.verts.new((x, r * math.cos(t), r * math.sin(t))) for t in angles]


def _bridge(bm: Any, r0: list[Any], r1: list[Any], closed: bool = True, flip: bool = False) -> None:
    for j in range(len(r0) if closed else len(r0) - 1):
        jn = (j + 1) % len(r0)
        bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip else (r0[j], r0[jn], r1[jn], r1[j]))


def _fan(bm: Any, pole: Any, ring: list[Any], closed: bool = True, flip: bool = False) -> None:
    for j in range(len(ring) if closed else len(ring) - 1):
        jn = (j + 1) % len(ring)
        bm.faces.new((pole, ring[j], ring[jn]) if flip else (pole, ring[jn], ring[j]))


def _build_drop_mesh(
    name: str, mat: Any, u_rings: int = 56, theta_segs: int = 40,
    half_cutaway: bool = False, radius_scale: float = 1.0,
    u_start: float = 0.0, u_end: float = 1.0, inner_scale: float = 0.0,
) -> Any:
    """Axisymmetric Prince Rupert's Drop lathe along `X` (local `Y=0, Z=0` -> world `Z=DROP_Z`)."""
    bm = bmesh.new()
    u_vals = [sa.lerp(u_start, u_end, (i / max(1, u_rings - 1)) ** 1.38) for i in range(u_rings)]
    rs, xs = [radius_scale * C.drop_profile_radius(u) for u in u_vals], [sa.lerp(DROP_NOSE_X, DROP_TAIL_X, u) for u in u_vals]

    if not half_cutaway:
        ang = [math.tau * j / theta_segs for j in range(theta_segs)]
        rings = [_ring_x(bm, x, r, ang) for x, r in zip(xs[1:], rs[1:])]
        _fan(bm, bm.verts.new((xs[0], 0.0, 0.0)), rings[0], closed=True)
        for i in range(len(rings) - 1):
            _bridge(bm, rings[i], rings[i + 1], closed=True)
        _fan(bm, bm.verts.new((xs[-1] + max(0.0008, rs[-1]), 0.0, 0.0)), rings[-1], closed=True, flip=True)
        return _finalize_mesh(name, bm, mat, flat_cut_y=False)

    # Half cutaway: back half `theta in [-pi/2, +pi/2]` (`y >= 0`), flat slice faces `-Y` camera
    thetas = [-0.5 * math.pi + math.pi * j / theta_segs for j in range(theta_segs + 1)]
    if inner_scale > 0.0:
        o_nose, i_nose = bm.verts.new((xs[0], 0.0, 0.0)), bm.verts.new((xs[0] + 0.0034, 0.0, 0.0))
        o_rings = [_ring_x(bm, x, r, thetas) for x, r in zip(xs[1:], rs[1:])]
        i_rings = [_ring_x(bm, x + 0.0034 * max(0.0, 1.0 - u / 0.035), inner_scale * r, thetas) for u, x, r in zip(u_vals[1:], xs[1:], rs[1:])]
        _fan(bm, o_nose, o_rings[0], False)
        _fan(bm, i_nose, i_rings[0], False, True)
        bm.faces.new((o_nose, o_rings[0][0], i_rings[0][0], i_nose))
        bm.faces.new((o_nose, i_nose, i_rings[0][-1], o_rings[0][-1]))
        for i in range(len(o_rings) - 1):
            o0, o1, i0, i1 = o_rings[i], o_rings[i + 1], i_rings[i], i_rings[i + 1]
            _bridge(bm, o0, o1, False)
            _bridge(bm, i0, i1, False, True)
            bm.faces.new((o0[0], o1[0], i1[0], i0[0]))
            bm.faces.new((o0[-1], i0[-1], i1[-1], o1[-1]))
        _bridge(bm, o_rings[-1], i_rings[-1], False)
        return _finalize_mesh(name, bm, mat, flat_cut_y=True)

    nose_v = bm.verts.new((xs[0] - 0.0055, 0.0, 0.0))
    rings = [_ring_x(bm, x, r, thetas) for x, r in zip(xs, rs)]
    _fan(bm, nose_v, rings[0], False)
    bm.faces.new((nose_v, rings[0][0], rings[0][-1]))
    for i in range(len(rings) - 1):
        _bridge(bm, rings[i], rings[i + 1], False)
        bm.faces.new((rings[i][0], rings[i + 1][0], rings[i + 1][-1], rings[i][-1]))
    bm.faces.new(rings[-1])
    return _finalize_mesh(name, bm, mat, flat_cut_y=True)


def _build_arrow_mesh(
    name: str, mat: Any, length: float, shaft_r: float, head_r: float, head_len: float, segs: int = 16,
) -> Any:
    bm, s_end = bmesh.new(), max(0.002, length - head_len)
    ang = [math.tau * j / segs for j in range(segs)]
    rings = [_ring_x(bm, x, r, ang) for x, r in ((0.0, shaft_r), (s_end, shaft_r), (s_end, head_r))]
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        _bridge(bm, rings[i], rings[i + 1], closed=True)
    _fan(bm, bm.verts.new((length, 0.0, 0.0)), rings[-1], closed=True, flip=True)
    return _finalize_mesh(name, bm, mat)


def _build_hero_drop(col: Any, mats: dict[str, Any], drop_root: Any) -> Any:
    """Hero crystal Prince Rupert's Drop with impact tremor & Mach-5 fracture wavefront."""
    mesh = _build_drop_mesh("PRD_HeroDrop_Mesh", mats["crystal_drop"], u_rings=56, theta_segs=40)
    drop = _new_obj("PRD_HeroDrop", mesh, col, parent=drop_root, loc=(0.0, 0.0, 0.0), shadow=True)
    sa.keyframe_visibility(drop, HERO_VIS, C.TOTAL_FRAMES)

    # Subtle 1.5 mm damped impact tremor after bullet1 (92), bullet2 (810), and snap (1145)
    tremors = ((C.EV["bullet1_impact"], 24, 0.0015), (C.EV["bullet2_impact"], 24, 0.0015), (C.EV["pliers_snap"], 12, 0.0006))
    kfs: set[int] = {1, 750, 900, 1051, 1531, C.TOTAL_FRAMES}
    for f0, dur, _ in tremors:
        kfs.update(range(f0 - 1, f0 + dur + 3, 2))
        kfs.update((f0 - 1, f0, f0 + dur + 2))
    for fr in sorted(kfs):
        dx = dy = dz = 0.0
        for f0, dur, amp in tremors:
            if f0 <= fr <= f0 + dur:
                dt = float(fr - f0)
                env = math.exp(-3.4 * (dt / dur)) * (1.0 - dt / dur)
                dx += amp * env * math.cos(math.tau * 0.34 * dt)
                dy += 0.28 * amp * env * math.sin(math.tau * 0.29 * dt)
                dz += 0.45 * amp * env * math.sin(math.tau * 0.42 * dt)
        drop.location = Vector((dx, dy, dz))
        drop.keyframe_insert("location", frame=fr)

    mat = mats["crystal_drop"]
    _key_val_node(mat, "CrackActive", [(1, 0.0), (1145, 0.0), (1146, 1.0), (1351, 1.0), (1352, 0.0), (C.TOTAL_FRAMES, 0.0)], "CONSTANT")
    wave_frames = sorted(set(range(1145, 1352, 2)) | {1, 1145, 1351, 1352, C.TOTAL_FRAMES})
    _key_val_node(mat, "CrackWaveX", [(f, C.crack_wave_x_at(f)) for f in wave_frames], "LINEAR")
    return drop


def _build_deflect_crack(col: Any, mat: Any, drop_root: Any) -> Any:
    """Beat 3B glowing curved crack arcs deflecting sideways along outer compressed nose."""
    bm, u_pts = bmesh.new(), [sa.lerp(0.004, 0.145, i / 18.0) for i in range(19)]
    for sign in (1.0, -1.0):
        prev_ring = None
        for idx, u in enumerate(u_pts):
            x, r = sa.lerp(DROP_NOSE_X, DROP_TAIL_X, u) - DROP_NOSE_X, C.drop_profile_radius(u) + 0.0012
            ang = math.radians(180.0 - sign * sa.lerp(10.0, 58.0, idx / 18.0))
            cy, cz, tr = r * math.cos(ang), r * math.sin(ang), 0.0013 * (1.0 - 0.65 * (idx / 18.0))
            ring = [bm.verts.new((x, cy + tr * math.cos(math.tau * k / 8), cz + tr * math.sin(math.tau * k / 8))) for k in range(8)]
            if prev_ring is not None:
                _bridge(bm, prev_ring, ring, closed=True)
            prev_ring = ring
    obj = _new_obj("PRD_DeflectCrack", _finalize_mesh("PRD_DeflectCrack_Mesh", bm, mat), col, drop_root, (DROP_NOSE_X, 0.0, 0.0), False)
    f0 = C.EV["bullet2_impact"]
    for fr, sc in ((808, 0.04), (f0, 0.08), (f0 + 12, 0.72), (f0 + 28, 1.0), (900, 1.0)):
        obj.scale = Vector((sc, sc, sc))
        obj.keyframe_insert("scale", frame=fr)
    sa.keyframe_visibility(obj, [(808, 900)], C.TOTAL_FRAMES)
    return obj


def _build_polariscope_cutaway(col: Any, mats: dict[str, Any], drop_root: Any) -> dict[str, Any]:
    """Laminated cyan armor + crimson core + 3 vacuum voids + 14 pulsing 3D stress arrows."""
    armor = _new_obj("PRD_Cutaway_Armor", _build_drop_mesh("PRD_Cutaway_Armor_Mesh", mats["armor_cyan"], 56, 40, True, 1.0, 0.0, 1.0, 0.88), col, drop_root)
    core = _new_obj("PRD_Cutaway_Core", _build_drop_mesh("PRD_Cutaway_Core_Mesh", mats["core_crimson"], 52, 36, True, 0.86, 0.04, 0.98, 0.0), col, drop_root)
    for o, w in ((armor, 0.00045), (core, 0.00035)):
        bev = o.modifiers.new("CutawayBevel", "BEVEL")
        bev.width, bev.segments, bev.limit_method, bev.angle_limit, bev.use_clamp_overlap = w, 2, "ANGLE", math.radians(38.0), True
        sa.keyframe_visibility(o, CUTAWAY_VIS, C.TOTAL_FRAMES)
    _key_val_node(mats["core_crimson"], "TensionPhase", [(601, 0.0), (1050, 18.0)], "LINEAR")

    # 3 glossy Purdue-2017 vacuum void micro-bubbles (`r = 2.0..2.8 mm`) inside head core
    bm_v = bmesh.new()
    bmesh.ops.create_icosphere(bm_v, subdivisions=3, radius=1.0)
    m_void = _finalize_mesh("PRD_VacuumVoid_Mesh", bm_v, mats.get("water_bubble") or mats["crystal_drop"])
    vac_bubbles = []
    for idx, (pos, rad) in enumerate((((-0.078, -0.0004, 0.007), 0.0028), ((-0.066, -0.0004, -0.006), 0.0024), ((-0.055, -0.0004, 0.004), 0.0020))):
        vb = _new_obj(f"PRD_VacuumVoid_{idx}", m_void, col, parent=drop_root, loc=pos, shadow=False)
        vb.scale = Vector((rad, rad * 0.85, rad))
        sa.keyframe_visibility(vb, CUTAWAY_VIS, C.TOTAL_FRAMES)
        vac_bubbles.append(vb)

    # 8 inward cyan arrows around head rim + 6 outward crimson arrows (4 head + 2 tail)
    m_ac = _build_arrow_mesh("PRD_ArrowCyan_Mesh", mats["arrow_cyan"], 0.0135, 0.0010, 0.0025, 0.0048)
    m_ar = _build_arrow_mesh("PRD_ArrowCrimson_Mesh", mats["arrow_crimson"], 0.0115, 0.0009, 0.0023, 0.0044)
    p_frames = sorted(set(range(601, 751, 3)) | set(range(901, 1051, 3)) | {601, 750, 901, 1050})
    hc_x = C.DROP_HEAD_CENTER_X

    def _pulse(name: str, mesh: Any, base_p: Vector, dv: Vector, amp: float, phase: float) -> Any:
        obj = _new_obj(name, mesh, col, parent=drop_root, shadow=False)
        obj.rotation_mode, obj.rotation_euler = "XYZ", Euler((0.0, -math.atan2(dv.z, dv.x), 0.0), "XYZ")
        for fr in p_frames:
            cyc = (((fr - 601) / 36.0) + phase) % 1.0
            p = sa.ease_anticipation_overshoot(cyc * 2.0 if cyc < 0.5 else (1.0 - cyc) * 2.0, 0.08, 0.12)
            obj.location, sc = base_p + dv * (amp * p), sa.lerp(0.92, 1.12, p)
            obj.scale = Vector((sc, sc, sc))
            obj.keyframe_insert("location", frame=fr)
            obj.keyframe_insert("scale", frame=fr)
        sa.keyframe_visibility(obj, CUTAWAY_VIS, C.TOTAL_FRAMES)
        return obj

    def _dir(deg: float) -> Vector:
        return Vector((math.cos(math.radians(deg)), 0.0, math.sin(math.radians(deg))))

    cyan_arrows = [
        _pulse(f"PRD_StressArrow_Cyan_{i}", m_ac, Vector((hc_x, -0.0018, 0.0)) + _dir(d) * 0.0455, -_dir(d), 0.0034, 0.0)
        for i, d in enumerate((162.0, 126.0, 88.0, 48.0, -48.0, -88.0, -126.0, -162.0))
    ]
    c_specs = [(Vector((hc_x, -0.0018, 0.0)) + _dir(d) * 0.0045, _dir(d), 0.0028) for d in (135.0, 45.0, -45.0, -135.0)] + [
        (Vector((0.095, -0.0016, 0.0)), Vector((-1.0, 0.0, 0.0)), 0.0026),
        (Vector((0.115, -0.0016, 0.0)), Vector((1.0, 0.0, 0.0)), 0.0026),
    ]
    crimson_arrows = [_pulse(f"PRD_StressArrow_Crimson_{i}", m_ar, bp, dv, amp, 0.25) for i, (bp, dv, amp) in enumerate(c_specs)]
    return {
        "cutaway_armor": armor, "cutaway_core": core, "vacuum_bubbles": vac_bubbles,
        "stress_arrows_cyan": cyan_arrows, "stress_arrows_crimson": crimson_arrows,
        "deflect_crack": _build_deflect_crack(col, mats["crack_deflect"], drop_root),
    }


def _build_molten_quench(col: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    """Stage 2 vertical molten glass gob -> tadpole quench drop + 22 rising steam bubbles."""
    u_rings, segs = 44, 32
    u_vals = [(i / (u_rings - 1)) ** 1.32 for i in range(u_rings)]
    bm, angs = bmesh.new(), [math.tau * j / segs for j in range(segs)]
    b_bot = bm.verts.new((0.0, 0.0, -0.021))
    rings = [
        [bm.verts.new((0.021 * math.sin(math.pi * u) * (1.0 - 0.15 * u) * math.cos(t),
                       0.021 * math.sin(math.pi * u) * (1.0 - 0.15 * u) * math.sin(t),
                       -0.021 * math.cos(math.pi * u))) for t in angs]
        for u in u_vals[1:-1]
    ]
    b_top = bm.verts.new((0.0, 0.0, 0.022))
    _fan(bm, b_bot, rings[0], True)
    for i in range(len(rings) - 1):
        _bridge(bm, rings[i], rings[i + 1], True)
    _fan(bm, b_top, rings[-1], True, True)

    drop = _new_obj("PRD_MoltenDrop", _finalize_mesh("PRD_MoltenDrop_Mesh", bm, mats["molten_glass"]), col, loc=(40.0, 0.0, C.molten_drop_z_at(301)))
    drop.shape_key_add(name="Basis", from_mix=False)
    sk = drop.shape_key_add(name="Stretched", from_mix=False)
    sk.data[0].co = Vector((0.0, 0.0, -0.022))
    idx_v = 1
    for u in u_vals[1:-1]:
        r_s, z_s = 0.74 * C.drop_profile_radius(u), -0.022 + 0.125 * u
        for t in angs:
            sk.data[idx_v].co = Vector((r_s * math.cos(t), r_s * math.sin(t), z_s))
            idx_v += 1
    sk.data[idx_v].co = Vector((0.0, 0.0, 0.105))

    for fr in sorted(set(range(360, 461, 4)) | {301, 360, 460, 600}):
        sk.value = sa.smootherstep(360.0, 460.0, float(fr))
        sk.keyframe_insert("value", frame=fr)
    for fr in sorted(set(range(301, 601, 3)) | {301, C.EV["molten_drip_start"], C.EV["water_plunge"], 540, 600}):
        drop.location = Vector((40.0, 0.0, C.molten_drop_z_at(fr)))
        drop.keyframe_insert("location", frame=fr)
    sa.keyframe_visibility(drop, QUENCH_VIS, C.TOTAL_FRAMES)
    cool_pairs = [(301, 0.0), (455, 0.0)] + [(f, sa.smootherstep(455.0, 555.0, float(f))) for f in range(465, 556, 10)] + [(600, 1.0)]
    _key_val_node(mats["molten_glass"], "QuenchCool", cool_pairs, "LINEAR")

    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=1.0)
    m_bub, rng, bubbles = _finalize_mesh("PRD_SteamBubble_Mesh", bm_b, mats["water_bubble"]), random.Random(2017), []
    for i in range(22):
        f0 = 455 + int(i * 3.6)
        f1 = min(600, f0 + rng.randint(52, 88))
        ang, rad_xy, r_b = rng.uniform(0.0, math.tau), rng.uniform(0.010, 0.032), rng.uniform(0.0012, 0.0040)
        z0 = max(0.068, min(0.165, C.molten_drop_z_at(f0) + rng.uniform(-0.015, 0.025)))
        z1 = min(C.WATER_SURFACE_Z - 0.003, z0 + rng.uniform(0.065, 0.118))
        bub = _new_obj(f"PRD_SteamBubble_{i:02d}", m_bub, col, shadow=False)
        bub.scale = Vector((r_b, r_b, r_b * 0.85))
        for k in range(7):
            u = k / 6.0
            wob = 0.0045 * math.sin(math.tau * (u * 2.2 + i * 0.19))
            bub.location = Vector((40.0 + (rad_xy + wob) * math.cos(ang + u * 1.4), (rad_xy + wob) * math.sin(ang + u * 1.4), sa.lerp(z0, z1, u ** 0.85)))
            bub.keyframe_insert("location", frame=int(round(sa.lerp(f0, f1, u))))
        sa.keyframe_visibility(bub, [(f0, f1)], C.TOTAL_FRAMES)
        bubbles.append(bub)
    return drop, bubbles


def build_hero_drop_and_quench(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 3 Prince Rupert's Drop states (Intact, Polariscope Cutaway, Molten Quench)."""
    drop_root = local_roots.get("drop_root")
    if drop_root is None:
        drop_root = _new_obj("Root_Drop", None, col, loc=(0.0, 0.0, DROP_Z), shadow=False)
        drop_root.hide_render = drop_root.hide_viewport = True
        local_roots["drop_root"] = drop_root
    hero_drop = _build_hero_drop(col, mats, drop_root)
    cut_info = _build_polariscope_cutaway(col, mats, drop_root)
    molten_drop, steam_bubbles = _build_molten_quench(col, mats)
    bpy.context.view_layer.update()
    return {"hero_drop": hero_drop, **cut_info, "molten_drop": molten_drop, "steam_bubbles": steam_bubbles}
