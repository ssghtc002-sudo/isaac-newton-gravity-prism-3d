"""bunker_borehole.py — Flush Dynamic Borehole Plugs, Jagged Spall Collars, Asymmetric Rebar & Conduits (<= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def _first_frame_below(z_thresh: float) -> int:
    """First integer frame where the GBU-28 nose tip Z reaches or passes below `z_thresh`."""
    for fi in range(int(C.EV["gbu28_dive_start"]), C.TOTAL_FRAMES + 1):
        if float(C.gbu28_penetrator_state(float(fi))["nose_pos"][2]) <= z_thresh:
            return fi
    return C.TOTAL_FRAMES + 1


def _link_bm(col: Any, name: str, bm: Any, mats: Any, *, smooth: bool = False, parent: Any = None) -> Any:
    me = bpy.data.meshes.new(name)
    mat_list = mats if isinstance(mats, (list, tuple)) else [mats]
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_box(
    col: Any, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mat: Any, *, bevel: float = 0.0, parent: Any = None, top_mat: Any = None,
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bm.normal_update()
    if top_mat is not None:
        for f in bm.faces:
            if f.normal.z > 0.7:
                f.material_index = 1
        return _link_bm(col, name, bm, [mat, top_mat], smooth=False, parent=parent)
    return _link_bm(col, name, bm, mat, smooth=False, parent=parent)


def _add_bar(bm: Any, p0: Vector, p1: Vector, radius: float = 0.022, mat_idx: int = 0) -> None:
    d = p1 - p0
    if d.length < 1e-4:
        return
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=radius, radius2=radius, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    mid = 0.5 * (p0 + p1)
    vset = set(res["verts"])
    for v in res["verts"]:
        v.co = (rot @ v.co) + mid
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _uniform_edges(z_top: float, z_bot: float, step_m: float = 0.18) -> list[float]:
    n = max(1, int(round(abs(z_top - z_bot) / step_m)))
    return [z_top + (z_bot - z_top) * (i / float(n)) for i in range(n + 1)]


def build_dynamic_borehole_plugs(
    col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, floor_slabs: dict[str, Any] | None = None,
) -> list[Any]:
    """Flush bevel=0 concrete/bedrock slices (~0.18m) hidden only as nose enters + jagged fractured spall collars."""
    x0, x1 = -borehole_r, +borehole_r
    y0, y1 = cutaway_y, borehole_r + 0.022
    apron_m, slab_m, rock_m = mats.get("roof_concrete_apron"), mats.get("concrete_slab_cutaway"), mats.get("bedrock_strata")
    floor_m, spall_m = mats.get("bunker_floor_soot"), mats.get("charred_rubble") or mats.get("cracked_concrete")

    slices: list[tuple[str, float, float, Any, Any]] = [("Apron_00", -0.05, C.ROOF_SLAB_TOP_Z, apron_m, None)]
    for prefix, zt, zb, mat, tmat in (
        ("Roof", 0.00, C.ROOF_CONCRETE_BOT_Z, slab_m, None),
        ("Bedrock", C.ROOF_CONCRETE_BOT_Z, C.BEDROCK_BOT_Z, rock_m, None),
        ("Floor1", C.FLOOR1_SLAB_Z[0], C.FLOOR1_SLAB_Z[1], slab_m, floor_m),
        ("Floor2", C.FLOOR2_SLAB_Z[0], C.FLOOR2_SLAB_Z[1], slab_m, floor_m),
    ):
        edges = _uniform_edges(zt, zb, 0.18)
        for i in range(len(edges) - 1):
            slices.append((f"{prefix}_{i:02d}", edges[i + 1], edges[i], mat, tmat if i == 0 else None))

    plugs: list[Any] = []
    for tag, z_bot, z_top, mat, tmat in slices:
        obj = _make_box(col, f"Env_BoreholePlug_{tag}", x0, x1, y0, y1, z_bot, z_top, mat, bevel=0.0, top_mat=tmat)
        f_hide = max(2, _first_frame_below(z_top - 0.015))
        SA.keyframe_visibility(obj, ((1, f_hide - 1),), total_frames=C.TOTAL_FRAMES)
        plugs.append(obj)

    # Jagged fractured concrete spall collars revealed strictly BEHIND passing nose (|X| >= borehole_r + 0.014 -> 0 BVH)
    rng = random.Random(23521)
    collar_bands = (
        ("roof_slab", 0.00, C.ROOF_CONCRETE_BOT_Z, 12, spall_m),
        ("bedrock_overburden", C.ROOF_CONCRETE_BOT_Z, C.BEDROCK_BOT_Z, 6, rock_m),
        ("floor1_slab", C.FLOOR1_SLAB_Z[0], C.FLOOR1_SLAB_Z[1], 4, spall_m),
        ("floor2_slab", C.FLOOR2_SLAB_Z[0], C.FLOOR2_SLAB_Z[1], 4, spall_m),
    )
    for skey, zt, zb, cnt, cmat in collar_bands:
        pair = (floor_slabs or {}).get(skey) or {}
        for i in range(cnt):
            zc = zt + (zb - zt) * ((i + 0.5) / float(cnt))
            f_show = min(C.TOTAL_FRAMES, _first_frame_below(zc - 0.06))
            for s_nm, sx in (("left", -1.0), ("right", 1.0)):
                bm_s = bmesh.new()
                for _ in range(2):
                    res = bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=rng.uniform(0.036, 0.062))
                    ox = sx * (borehole_r + rng.uniform(0.048, 0.095))
                    oy = cutaway_y + rng.uniform(-0.016, 0.022)
                    oz = zc + rng.uniform(-0.06, 0.06)
                    for v in res["verts"]:
                        vx = v.co.x * rng.uniform(0.55, 1.05)
                        vy = v.co.y * rng.uniform(0.45, 0.85)
                        vz = v.co.z * rng.uniform(0.85, 1.65)
                        px = ox + vx
                        if sx < 0.0 and px > -(borehole_r + 0.014):
                            px = -(borehole_r + 0.014)
                        elif sx > 0.0 and px < (borehole_r + 0.014):
                            px = +(borehole_r + 0.014)
                        v.co = Vector((px, oy + vy, oz + vz))
                sp = _link_bm(col, f"Env_SpallCollar_{skey}_{i:02d}_{s_nm[0].upper()}", bm_s, cmat, smooth=False, parent=pair.get(s_nm))
                SA.keyframe_visibility(sp, ((f_show, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return plugs


def build_dynamic_rebar_bridges_and_stubs(
    col: Any, mats: dict[str, Any], rebar_grid: dict[str, dict[str, Any]], *, cutaway_y: float, borehole_r: float,
) -> dict[str, list[Any]]:
    """Intact rebar bridges hidden ahead of nose + asymmetric bent gunmetal stubs (-16..-40 deg) with silver sheared tips."""
    y_f, bar_r = cutaway_y + 0.015, 0.022
    mat_bar, mat_tip = mats.get("rebar_steel"), mats.get("gbu_bolt_steel")
    rows_by_slab: tuple[tuple[str, tuple[float, ...]], ...] = (
        ("roof_slab", (-0.35, -0.82, -1.30, -1.78, -2.26, -2.74, -3.22, -3.72, -4.02)),
        ("floor1_slab", (-9.32, -9.84)),
        ("floor2_slab", (-13.32, -13.84)),
    )
    rng = random.Random(23740)
    intact_bars, sheared_stubs = [], []

    for slab_key, z_rows in rows_by_slab:
        r_pair = rebar_grid.get(slab_key, {})
        for idx, z_row in enumerate(z_rows):
            bm_i = bmesh.new()
            _add_bar(bm_i, Vector((-(borehole_r + 0.005), y_f, z_row)), Vector((borehole_r + 0.005, y_f, z_row)), bar_r)
            bar_obj = _link_bm(col, f"Env_RebarIntact_{slab_key}_{idx:02d}", bm_i, mat_bar, smooth=True)
            f_hide = max(2, _first_frame_below(z_row + 0.02) - 1)
            SA.keyframe_visibility(bar_obj, ((1, f_hide - 1),), total_frames=C.TOTAL_FRAMES)
            intact_bars.append(bar_obj)

            f_show = min(C.TOTAL_FRAMES, _first_frame_below(z_row - 0.02))
            for side_nm, side_s in (("left", -1.0), ("right", 1.0)):
                parent_bar = r_pair.get(side_nm)
                bm_s = bmesh.new()
                bend_deg = rng.uniform(16.0, 40.0)
                stub_len = rng.uniform(0.11, 0.21)
                rad_b = math.radians(bend_deg)
                p0 = Vector((side_s * (borehole_r + 0.014), y_f, z_row))
                # Bend downward & slightly outward so stub stays strictly clear of |X| <= borehole_r + 0.012
                dx = side_s * (stub_len * math.sin(rad_b) * 0.42 + 0.012)
                dy = rng.uniform(-0.018, 0.008)
                dz = -stub_len * math.cos(rad_b)
                p_mid = p0 + Vector((dx * 0.86, dy * 0.86, dz * 0.86))
                p_tip = p0 + Vector((dx, dy, dz))
                _add_bar(bm_s, p0, p_mid, bar_r, mat_idx=0)
                # Sharp sheared bright silver steel fracture tip
                d_tip = p_tip - p_mid
                res = bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=bar_r, radius2=bar_r * 0.35, depth=max(0.018, d_tip.length))
                rot = d_tip.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
                mid_t = 0.5 * (p_mid + p_tip)
                vset = set(res["verts"])
                for v in res["verts"]:
                    v.co = (rot @ v.co) + mid_t
                for f in bm_s.faces:
                    if all(v in vset for v in f.verts):
                        f.material_index = 1
                stub = _link_bm(col, f"Env_RebarStub_{slab_key}_{idx:02d}_{side_nm[0].upper()}", bm_s, [mat_bar, mat_tip], smooth=True, parent=parent_bar)
                SA.keyframe_visibility(stub, ((f_show, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
                sheared_stubs.append(stub)
    return {"intact_rebar": intact_bars, "sheared_stubs": sheared_stubs}


def build_static_rebar_grid(
    col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, bunker_x_half: float,
) -> dict[str, dict[str, Any]]:
    """Embedded 3D `#11` ribbed gunmetal steel rebar split per slab L/R (stubs built dynamically after nose passes)."""
    bar_r, y_f, mat = 0.022, cutaway_y + 0.015, mats.get("rebar_steel")

    def _build_half(name: str, side: float, z_rows: tuple[float, ...], x_out: float, verts_x: tuple[float, ...] = ()) -> Any:
        bm = bmesh.new()
        for z in z_rows:
            _add_bar(bm, Vector((side * x_out, y_f, z)), Vector((side * (borehole_r + 0.014), y_f, z)), bar_r)
        for x in verts_x:
            _add_bar(bm, Vector((side * x, y_f + 0.03, -0.20)), Vector((side * x, y_f + 0.03, -4.12)), bar_r)
        return _link_bm(col, name, bm, mat, smooth=True)

    rz = (-0.35, -0.82, -1.30, -1.78, -2.26, -2.74, -3.22, -3.72, -4.02)
    vx = (0.65, 1.5, 2.4, 3.3, 4.2, 5.1, 6.0)
    return {
        "roof_slab": {"left": _build_half("Env_Rebar_Roof_L", -1.0, rz, 6.60, vx), "right": _build_half("Env_Rebar_Roof_R", 1.0, rz, 6.60, vx)},
        "floor1_slab": {"left": _build_half("Env_Rebar_Floor1_L", -1.0, (-9.32, -9.84), bunker_x_half), "right": _build_half("Env_Rebar_Floor1_R", 1.0, (-9.32, -9.84), bunker_x_half)},
        "floor2_slab": {"left": _build_half("Env_Rebar_Floor2_L", -1.0, (-13.32, -13.84), bunker_x_half), "right": _build_half("Env_Rebar_Floor2_R", 1.0, (-13.32, -13.84), bunker_x_half)},
    }


def build_industrial_conduits(
    col: Any, mats: dict[str, Any], *, bunker_x_half: float, rear_y: float,
) -> list[Any]:
    """Continuous floor-to-ceiling / wall-to-wall bolted industrial steel conduit runs (distinct per floor, ZERO floating kits)."""
    y_w = rear_y - 0.08
    pipe_m, clamp_m = mats.get("gbu_tail_steel"), mats.get("gbu_bolt_steel")

    def _add_clamp(bm: Any, loc: Vector, r_p: float, horiz: bool) -> None:
        res = bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (0.045, 0.14, r_p * 2.5) if horiz else (r_p * 2.5, 0.14, 0.045)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=res["verts"])
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 1

    # Distinct realistic utility runs per floor: (name, horiz_runs[(x0,x1,z,r)], vert_runs[(x,z0,z1,r)], jbox[(x,z,w,h)])
    f1t, f1b = C.FLOOR1_AIR_Z
    f2t, f2b = C.FLOOR2_AIR_Z
    f3t, f3b = C.VAULT_AIR_Z
    xh = bunker_x_half - 0.02
    floor_specs = (
        ("Env_Conduit_Floor1",
         ((-xh, xh, f1t - 0.34, 0.042), (-xh, xh, f1t - 0.56, 0.028)),
         ((4.62, f1b, f1t, 0.045), (4.84, f1b, f1t, 0.032), (-4.72, f1b, f1t - 0.34, 0.030)),
         ((4.73, f1t - 0.95, 0.34, 0.28),)),
        ("Env_Conduit_Floor2",
         ((-xh, -0.45, f2t - 0.36, 0.040), (-xh, -0.45, f2t - 0.56, 0.026), (0.65, xh, f2t - 0.32, 0.052)),
         ((-4.85, f2b, f2t, 0.042), (-4.62, f2b, f2t, 0.028), (4.78, f2b, f2t - 0.32, 0.048)),
         ((-4.74, f2b + 1.35, 0.36, 0.30), (1.10, f2t - 0.32, 0.28, 0.24))),
        ("Env_Conduit_Floor3_Vault",
         ((-xh, xh, f3t - 0.38, 0.058), (-xh, xh, f3t - 0.68, 0.036), (-1.15, xh, f3t - 0.94, 0.024)),
         ((-5.08, f3b, f3t, 0.052), (3.18, f3b, f3t, 0.046), (3.42, f3b, f3t, 0.030)),
         ((3.30, f3b + 2.10, 0.40, 0.34), (-5.08, f3t - 1.15, 0.30, 0.28))),
    )
    out: list[Any] = []
    for nm, h_runs, v_runs, jboxes in floor_specs:
        bm = bmesh.new()
        for xa, xb, zr, rad in h_runs:
            _add_bar(bm, Vector((xa, y_w, zr)), Vector((xb, y_w, zr)), rad, mat_idx=0)
            n_cl = max(2, int(abs(xb - xa) / 1.85))
            for k in range(n_cl):
                cx = xa + (xb - xa) * ((k + 0.5) / float(n_cl))
                _add_clamp(bm, Vector((cx, y_w + 0.04, zr)), rad, horiz=True)
        for xr, za, zb, rad in v_runs:
            _add_bar(bm, Vector((xr, y_w, za)), Vector((xr, y_w, zb)), rad, mat_idx=0)
            for k in range(3):
                cz = za + (zb - za) * ((k + 0.5) / 3.0)
                _add_clamp(bm, Vector((xr, y_w + 0.04, cz)), rad, horiz=False)
        for jx, jz, jw, jh in jboxes:
            res = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((jx, y_w + 0.02, jz)) @ Matrix.Diagonal((jw, 0.14, jh, 1.0)), verts=res["verts"])
            vset = set(res["verts"])
            for f in bm.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = 1
        out.append(_link_bm(col, nm, bm, [pipe_m, clamp_m], smooth=True))
    return out


def build_roof_apron_joints(col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float) -> list[Any]:
    """Crisp recessed dark concrete expansion joints on bunker roof apron (strictly clear of Mk-82 & borehole)."""
    j_mat = mats.get("apron_expansion_joint") or mats.get("gbu_tail_steel")
    z0, z1 = C.ROOF_SLAB_TOP_Z + 0.001, C.ROOF_SLAB_TOP_Z + 0.0045
    joints: list[Any] = []
    for i, jx in enumerate((-4.40, -1.10, 1.85, 4.40)):
        joints.append(_make_box(col, f"Env_ApronJoint_BackX_{i}", jx - 0.014, jx + 0.014, cutaway_y + 0.04, 5.55, z0, z1, j_mat))
    for i, jy in enumerate((1.75, 3.75)):
        joints.append(_make_box(col, f"Env_ApronJoint_BackYL_{i}", -6.72, -(borehole_r + 0.12), jy - 0.014, jy + 0.014, z0, z1, j_mat))
        joints.append(_make_box(col, f"Env_ApronJoint_BackYR_{i}", borehole_r + 0.12, 6.72, jy - 0.014, jy + 0.014, z0, z1, j_mat))
    for i, jx in enumerate((-4.40, -1.10, 1.85, 4.40)):
        jf = _make_box(col, f"Env_Beat1A_ApronJointX_{i}", jx - 0.014, jx + 0.014, -4.72, cutaway_y - 0.02, z0, z1, j_mat)
        SA.keyframe_visibility(jf, ((1, 210),), total_frames=C.TOTAL_FRAMES)
        joints.append(jf)
    for i, jy in enumerate((-2.80, -1.25)):
        jf = _make_box(col, f"Env_Beat1A_ApronJointY_{i}", -6.72, 6.72, jy - 0.014, jy + 0.014, z0, z1, j_mat)
        SA.keyframe_visibility(jf, ((1, 210),), total_frames=C.TOTAL_FRAMES)
        joints.append(jf)
    return joints
