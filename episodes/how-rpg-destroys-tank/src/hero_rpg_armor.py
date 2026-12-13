"""hero_rpg_armor.py — Zero-Seam Dark RHA Slab, Bright Sheared Hydrodynamic Bore, Heavy Steel Splash Crown & Exit Petals."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_rpg_tank_hull
import rpg_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_obj(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None, smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and mesh.polygons:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _build_solid_preimpact_slab(col: Any, mats: dict[str, Any], armor_root: Any) -> Any:
    """100% solid, un-slotted 260mm RHA plate for f=1..1459 (ZERO horizontal slot lines before impact!)."""
    t = C.ARMOR_THICKNESS_M
    bm = bmesh.new()
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((t * 0.5, 0.330, 0.0)) @ Matrix.Diagonal((t, 0.660, 0.860, 1.0)),
    )
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0022, segments=2, affect="EDGES")
    for f_bm in bm.faces:
        f_bm.material_index = 1 if f_bm.normal.y < -0.65 else 0
    return _make_obj("RHA_Armor_Solid_PreImpact", bm, [mats["rha_armor"], mats["rha_cut"]], col, armor_root, smooth=False)


def _hydro_bore_radius(x: float, pen_x: float, theta: float) -> tuple[float, float]:
    """Return `(radius_m, dx_curl_m)` for a realistic irregular tapered hydrodynamic bore (ZERO sinusoidal worm wave!)."""
    if pen_x <= 0.001 or x >= pen_x + 0.004:
        return (0.0, 0.0)
    t = C.ARMOR_THICKNESS_M
    u_tip = C.clamp((pen_x - x) / max(0.015, pen_x), 0.0, 1.0)
    entry_flare = 0.0210 * math.exp(-x / 0.030) * C.smoothstep(0.0, 0.032, pen_x)
    base_bore = 0.0098 + 0.0066 * (u_tip ** 0.72)
    tip_taper = C.smoothstep(pen_x + 0.004, max(0.0, pen_x - 0.020), x)
    exit_flare = 0.0175 * math.exp(-(t - x) / 0.026) * C.smoothstep(t - 0.045, t, pen_x)
    irreg = 1.0 + 0.025 * math.sin(x * 43.0 + theta * 2.0 + 0.7) + 0.016 * math.cos(x * 89.0 - theta * 5.0)
    r = max(0.0, (base_bore + entry_flare + exit_flare) * tip_taper * irreg)

    dx = 0.0
    if x < 0.020 and pen_x > 0.010:
        lip_k = math.exp(-x / 0.010) * C.smoothstep(0.005, 0.045, pen_x)
        lobe = 1.0 + 0.22 * math.sin(theta * 7.0 + 0.4) + 0.14 * math.cos(theta * 11.0)
        dx -= 0.022 * lip_k * lobe
    if x > t - 0.020 and pen_x > t - 0.035:
        bulge_k = math.exp(-(t - x) / 0.011) * C.smoothstep(t - 0.035, t, pen_x)
        dx += 0.022 * bulge_k * (1.0 + 0.20 * math.sin(theta * 6.0))
    return (r, dx)


def _build_hydro_bore_slab(col: Any, mats: dict[str, Any], armor_root: Any) -> tuple[Any, list[tuple[float, Any]]]:
    """Monolithic 260mm dark RHA cutaway slab with flush untouched cut face (ZERO overlay quad!) & 10-stage bore."""
    t = C.ARMOR_THICKNESS_M
    n_x, n_th = 52, 22
    xs = [t * (i / n_x) for i in range(n_x + 1)]
    thetas = [math.pi * (j / n_th) for j in range(n_th + 1)]
    outer_r = 0.44

    bm = bmesh.new()
    shells: list[list[list[Any]]] = []
    vert_meta: list[tuple[int, int, int]] = []

    def _add_v(co: tuple[float, float, float], rtype: int, ix: int, ith: int) -> Any:
        v = bm.verts.new(co)
        vert_meta.append((rtype, ix, ith))
        return v

    for ix, x in enumerate(xs):
        ring_bore, ring_rim, ring_out = [], [], []
        for ith, th in enumerate(thetas):
            sy, cz = math.sin(th), math.cos(th)
            # Keep y=0 cut-plane boundary verts flush at (x,0,0); tuck untouched interior bore verts 2mm behind y=0
            y_tuck = 0.0 if (ith == 0 or ith == n_th) else 0.0022
            ring_bore.append(_add_v((x, y_tuck, 0.0), 0, ix, ith))
            ring_rim.append(_add_v((x, 0.040 * sy, 0.040 * cz), 1, ix, ith))
            oy = min(0.660, outer_r * sy * 1.55)
            oz = C.clamp(outer_r * cz * 1.45, -0.430, 0.430)
            ring_out.append(_add_v((x, oy, oz), 2, ix, ith))
        shells.append([ring_bore, ring_rim, ring_out])

    for ix in range(n_x):
        for ith in range(n_th):
            bm.faces.new((shells[ix][0][ith], shells[ix][0][ith + 1], shells[ix + 1][0][ith + 1], shells[ix + 1][0][ith])).material_index = 2
            bm.faces.new((shells[ix][2][ith + 1], shells[ix][2][ith], shells[ix + 1][2][ith], shells[ix + 1][2][ith + 1])).material_index = 0
        for ith_e, flip in ((0, False), (n_th, True)):
            for q in ((shells[ix][0][ith_e], shells[ix + 1][0][ith_e], shells[ix + 1][1][ith_e], shells[ix][1][ith_e]),
                      (shells[ix][1][ith_e], shells[ix + 1][1][ith_e], shells[ix + 1][2][ith_e], shells[ix][2][ith_e])):
                bm.faces.new(q[::-1] if flip else q).material_index = 1

    for ix_cap, flip in ((0, True), (n_x, False)):
        for ith in range(n_th):
            q_lip = (shells[ix_cap][0][ith], shells[ix_cap][0][ith + 1], shells[ix_cap][1][ith + 1], shells[ix_cap][1][ith])
            bm.faces.new(q_lip[::-1] if flip else q_lip).material_index = 2
            q_ext = (shells[ix_cap][1][ith], shells[ix_cap][1][ith + 1], shells[ix_cap][2][ith + 1], shells[ix_cap][2][ith])
            bm.faces.new(q_ext[::-1] if flip else q_ext).material_index = 0

    obj = _make_obj("RHA_Armor_Slab_260mm", bm, [mats["rha_armor"], mats["rha_cut"], mats["rha_splash"]], col, armor_root, smooth=True)
    for poly in obj.data.polygons:
        poly.use_smooth = poly.material_index == 2
    obj.data.update()

    obj.shape_key_add(name="Basis", from_mix=False)
    stages = (0.026, 0.052, 0.078, 0.104, 0.130, 0.156, 0.182, 0.208, 0.236, t)
    sk_list: list[tuple[float, Any]] = []
    for st_idx, pen_val in enumerate(stages):
        sk = obj.shape_key_add(name=f"Hydro_Pen_{st_idx}", from_mix=False)
        for v_idx, (rtype, ix, ith) in enumerate(vert_meta):
            x, th = xs[ix], thetas[ith]
            sy, cz = math.sin(th), math.cos(th)
            r_b, dx = _hydro_bore_radius(x, pen_val, th)
            if rtype == 0:
                if r_b <= 1e-5:
                    y_tuck = 0.0 if (ith == 0 or ith == n_th) else 0.0022
                    sk.data[v_idx].co = Vector((x, y_tuck, 0.0))
                else:
                    sk.data[v_idx].co = Vector((x + dx, r_b * sy, r_b * cz))
            elif rtype == 1:
                r_shoulder = max(0.040, r_b + 0.018)
                dx_rim = dx * 0.45 if (ix <= 2 or ix >= n_x - 2) else 0.0
                sk.data[v_idx].co = Vector((x + dx_rim, r_shoulder * sy, r_shoulder * cz))
        sk_list.append((pen_val, sk))
    return obj, sk_list


def _build_curved_petal(name: str, mat: Any, col: Any, parent: Any, length: float, flare_x: float, width0: float, thk0: float, seed: int) -> Any:
    """Fluted cold-extruded steel splash petal flaring RADIALLY OUTWARD like a liquid-steel crown lip."""
    bm = bmesh.new()
    prev_r = None
    for k in range(8):
        u = k / 7.0
        zz = length * u
        xx = flare_x * (u ** 1.55)
        w = width0 * (1.0 - 0.54 * u) * (1.0 + 0.16 * math.sin(seed * 2.3 + u * 3.5))
        thk = thk0 * (1.0 - 0.48 * u)
        ring = [
            bm.verts.new((xx - thk, -w, zz)), bm.verts.new((xx + thk, -w, zz)),
            bm.verts.new((xx + thk, w, zz)), bm.verts.new((xx - thk, w, zz)),
        ]
        if prev_r is not None:
            for s in range(4):
                sn = (s + 1) % 4
                bm.faces.new((prev_r[s], prev_r[sn], ring[sn], ring[s]))
        prev_r = ring
    bm.faces.new(prev_r)
    return _make_obj(name, bm, [mat], col, parent, smooth=True)


def _build_splash_crowns_and_spall(col: Any, mats: dict[str, Any], armor_root: Any) -> tuple[list[tuple[Any, Any, float, float, bool]], list[tuple[Any, tuple[float, float, float], tuple[float, float, float], bool]]]:
    """12 outward-flaring entry splash crown petals (38-55 deg) + 12 wider asymmetric exit petals + 48 steel spall shards."""
    petals: list[tuple[Any, Any, float, float, bool]] = []
    # 12 entry splash crown petals flaring RADIALLY OUTWARD (flare_x > 0 opens trumpet lip toward +Z after -Y pivot rot!)
    for i in range(12):
        theta = math.radians(6.0 + i * (168.0 / 11.0))
        piv = _link(col, bpy.data.objects.new(f"Hydro_EntryPetal_Pivot_{i:02d}", None), armor_root)
        piv.location = Vector((-0.002, 0.020 * math.sin(theta), 0.020 * math.cos(theta)))
        piv.rotation_euler = Matrix.Rotation(-theta, 4, "X").to_euler("XYZ")
        p_len = 0.056 + 0.014 * ((i * 5) % 4) / 3.0
        ang_jit = 4.0 * math.sin(i * 1.9 + 0.5)
        p_mesh = _build_curved_petal(f"Hydro_EntrySteel_Petal_{i:02d}", mats["rha_splash"], col, piv, p_len, +0.011, 0.0145, 0.0048, i)
        petals.append((piv, p_mesh, theta, ang_jit, False))

    # 12 wider asymmetric torn exit armor petals blasting forward & radially outward into dark crew cabin at X=0.260
    for i in range(12):
        theta = math.radians(8.0 + i * (164.0 / 11.0))
        piv = _link(col, bpy.data.objects.new(f"Hydro_ExitPetal_Pivot_{i:02d}", None), armor_root)
        piv.location = Vector((C.ARMOR_THICKNESS_M + 0.001, 0.019 * math.sin(theta), 0.019 * math.cos(theta)))
        piv.rotation_euler = Matrix.Rotation(-theta, 4, "X").to_euler("XYZ")
        p_len = 0.058 + 0.024 * ((i * 7 + 2) % 5) / 4.0
        ang_jit = 7.5 * math.cos(i * 2.3)
        p_mesh = _build_curved_petal(f"Hydro_ExitSteel_Petal_{i:02d}", mats["rha_splash"], col, piv, p_len, -0.014, 0.0165, 0.0052, i + 20)
        petals.append((piv, p_mesh, theta, ang_jit, True))

    # 48 sheared steel spall shards & splash droplets (16 entry crater, 32 intense rear cabin spall cone!)
    drops: list[tuple[Any, tuple[float, float, float], tuple[float, float, float], bool]] = []
    for i in range(48):
        is_exit = i >= 16
        ang = math.radians(-82.0 + ((i - 16) * 5.2 if is_exit else i * 10.8))
        bm_d = bmesh.new()
        r_sz = 0.0036 + 0.0048 * ((i * 7) % 6) / 5.0
        aspect = (2.8, 0.65, 0.45, 1.0) if (i % 2 == 0) else (1.9, 1.15, 0.35, 1.0)
        bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=r_sz, matrix=Matrix.Diagonal(aspect) @ Matrix.Rotation(i * 0.73, 4, "Z"))
        d_mat = mats["rha_splash"] if (i % 4 != 0) else mats["rha_cut"]
        d_obj = _make_obj(f"Hydro_Steel_Spall_{i:02d}", bm_d, [d_mat], col, armor_root, smooth=(i % 3 == 0))
        p0 = (C.ARMOR_THICKNESS_M + 0.004 if is_exit else -0.004, 0.012, 0.012 * math.sin(ang))
        vel = (
            (0.16 + 0.28 * ((i * 5) % 7) / 6.0, 0.09 * abs(math.cos(ang)), (0.24 + 0.11 * (i % 3)) * math.sin(ang))
            if is_exit else
            (-0.085 - 0.055 * (i % 4), 0.065 * abs(math.cos(ang)), (0.145 + 0.05 * (i % 3)) * math.sin(ang))
        )
        drops.append((d_obj, p0, vel, is_exit))
    return petals, drops


def build_rha_armor_and_splash(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Assemble grounded cutaway tank hull, flush RHA plate (ZERO overlay cap!), sheared bore, outward splash crown & exit spall."""
    armor_root = _link(col, bpy.data.objects.new("RHA_Armor_Cutaway_Root", None), root)
    armor_root.location = Vector((C.ARMOR_FRONT_X, 0.0, 0.0))

    f_hit = int(C.EV["spear_strike_armor"])
    f_spall = 1752

    tank_hull = hero_rpg_tank_hull.build_grounded_tank_hull(col, mats, armor_root)
    solid_slab = _build_solid_preimpact_slab(col, mats, armor_root)
    hydro_slab, sk_list = _build_hydro_bore_slab(col, mats, armor_root)
    petals, drops = _build_splash_crowns_and_spall(col, mats, armor_root)

    core_plug = _link(col, bpy.data.objects.new("RHA_Penetration_Tracker", None), armor_root)
    core_plug.empty_display_size, core_plug.hide_render = 0.001, True

    SA.keyframe_visibility(solid_slab, [(1, f_hit - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hydro_slab, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for _, p_mesh, _, _, is_exit in petals:
        SA.keyframe_visibility(p_mesh, [(f_spall if is_exit else f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for d_obj, _, _, is_exit in drops:
        SA.keyframe_visibility(d_obj, [(f_spall if is_exit else f_hit + 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    prev_euls: list[Any] = [None] * len(petals)
    stage_vals = [0.0] + [pv for pv, _ in sk_list]
    for f in [1, *range(f_hit - 2, C.TOTAL_FRAMES + 1, 4)]:
        hs = C.hydrodynamic_splash_state(float(f))
        pen = hs["penetration_m"]
        core_plug.location = Vector((pen, 0.0, 0.0))
        core_plug.keyframe_insert("location", frame=f)

        for idx, (_, sk) in enumerate(sk_list):
            p_prev, p_curr = stage_vals[idx], stage_vals[idx + 1]
            p_next = stage_vals[idx + 2] if idx + 2 < len(stage_vals) else None
            if pen <= p_prev:
                w = 0.0
            elif pen <= p_curr:
                w = (pen - p_prev) / max(1e-5, p_curr - p_prev)
            elif p_next is not None and pen < p_next:
                w = 1.0 - (pen - p_curr) / max(1e-5, p_next - p_curr)
            else:
                w = 1.0 if p_next is None else 0.0
            sk.value = C.clamp(w, 0.0, 1.0)
            sk.keyframe_insert("value", frame=f)

        base_entry_deg = C.clamp(hs["petal_curl_deg"], 38.0, 52.0)
        ps_entry = C.clamp(hs["splash_lip_height_m"] / 0.044, 0.08, 1.18)
        u_exit = hs["interior_spall_intensity"]
        base_exit_deg = 36.0 + 20.0 * u_exit
        ps_exit = C.clamp(0.18 + 1.12 * u_exit, 0.12, 1.30)
        for idx, (piv, _, theta, ang_jit, is_exit) in enumerate(petals):
            if is_exit:
                ang_y = math.radians(C.clamp(base_exit_deg + ang_jit, 30.0, 62.0))
            else:
                ang_y = -math.radians(C.clamp(base_entry_deg + ang_jit, 38.0, 55.0))
            mat_p = Matrix.Rotation(-theta, 4, "X") @ Matrix.Rotation(ang_y, 4, "Y")
            eul = mat_p.to_euler("XYZ", prev_euls[idx]) if prev_euls[idx] is not None else mat_p.to_euler("XYZ")
            prev_euls[idx] = eul.copy()
            ps = ps_exit if is_exit else ps_entry
            piv.rotation_euler, piv.scale = eul, Vector((ps, ps, ps))
            piv.keyframe_insert("rotation_euler", frame=f)
            piv.keyframe_insert("scale", frame=f)

        for idx_d, (d_obj, p0, vel, is_exit) in enumerate(drops):
            u = u_exit if is_exit else C.clamp(hs["splash_lip_height_m"] / 0.044, 0.0, 1.0)
            d_obj.location = Vector((p0[0] + vel[0] * u, p0[1] + vel[1] * u, p0[2] + vel[2] * u - 0.022 * u * u))
            d_obj.rotation_euler = Euler((u * 4.8 + idx_d, u * 6.5, u * 3.3), "XYZ")
            d_obj.keyframe_insert("location", frame=f)
            d_obj.keyframe_insert("rotation_euler", frame=f)

    SA.set_fcurve_interp((core_plug, hydro_slab.data.shape_keys, *(p[0] for p in petals), *(d[0] for d in drops)), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"armor_root": armor_root, "tank_hull": tank_hull, "slab": hydro_slab, "solid_slab": solid_slab, "core_plug": core_plug, "petals": [p[0] for p in petals], "drops": drops}
