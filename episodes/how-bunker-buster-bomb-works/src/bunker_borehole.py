"""bunker_borehole.py — Jagged 3D Fracture Slabs, Slit-Free Intact Covers, Organic Bedrock Seam & Embedded Rusty Rebar (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def shaft_edge_x(z: float, side: float) -> float:
    """High-res asymmetric fractured breach half-width >= 0.244m (0 BVH collision with GBU R<=0.207m)."""
    ph = 1.45 if side > 0 else -2.30
    jag = (
        0.044 * math.sin(z * 4.7 + ph)
        + 0.032 * math.cos(z * 10.8 - ph * 1.4)
        + 0.022 * math.sin(z * 21.5 + side * 0.95)
        + 0.012 * math.cos(z * 38.0 - ph * 0.7)
    )
    base, flare = 0.305 + jag, 0.0
    if -0.60 <= z <= C.ROOF_SLAB_TOP_Z + 0.05:
        flare = max(flare, 0.25 * (C.smoothstep(-0.60, C.ROOF_SLAB_TOP_Z, z) ** 1.25))
    if C.BEDROCK_BOT_Z - 0.05 <= z <= C.BEDROCK_BOT_Z + 0.65:
        flare = max(flare, 0.22 * (C.smoothstep(C.BEDROCK_BOT_Z + 0.65, C.BEDROCK_BOT_Z, z) ** 1.25))
    for zt, zb in (C.FLOOR1_SLAB_Z, C.FLOOR2_SLAB_Z):
        if zb - 0.05 <= z <= zt + 0.05:
            u_mid = abs((z - 0.5 * (zt + zb)) / max(0.1, 0.5 * (zt - zb)))
            flare = max(flare, 0.12 + 0.22 * (u_mid ** 1.35))
    return max(0.244, base + flare)


def bedrock_seam_z(x: float) -> float:
    """Multi-octave jagged geological concrete/bedrock interface around Z=-4.20m (kills flat pasted band in 0960)."""
    return (
        C.ROOF_CONCRETE_BOT_Z
        + 0.24 * math.sin(x * 0.82 + 0.45)
        + 0.14 * math.cos(x * 2.10 - 0.72)
        + 0.080 * math.sin(x * 4.80 + 1.35)
        + 0.042 * math.cos(x * 9.40 - 0.55)
    )


def first_frame_below(z_thresh: float) -> int:
    for fi in range(int(C.EV["gbu28_dive_start"]), C.TOTAL_FRAMES + 1):
        if float(C.gbu28_penetrator_state(float(fi))["nose_pos"][2]) <= z_thresh:
            return fi
    return C.TOTAL_FRAMES + 1


def _link_bm(col: Any, name: str, bm: Any, mats: Any, *, smooth: bool = False, parent: Any = None) -> Any:
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_box(col: Any, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: Any, *, bevel: float = 0.0, parent: Any = None, top_mat: Any = None) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    for v in bm.verts: v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bm.normal_update()
    if top_mat is not None:
        for f in bm.faces:
            if f.normal.z > 0.7: f.material_index = 1
        return _link_bm(col, name, bm, [mat, top_mat], smooth=False, parent=parent)
    return _link_bm(col, name, bm, mat, smooth=False, parent=parent)


def build_jagged_slab_half(
    col: Any, name: str, side: float, x_outer: float, y0: float, y1: float, z0: float, z1: float,
    mat: Any, *, top_mat: Any = None, edge_mat: Any = None, step_z: float = 0.048,
    wavy_bot: bool = False, wavy_top: bool = False, wavy_bot_rock: bool = False, min_breach_x: float = 0.0,
) -> Any:
    """High-res (>=32-96 seg) watertight slab half with fine fractured breach contour & rough rocky strata seam."""
    nz = max(32, int(round(abs(z1 - z0) / step_z)))
    nx = 40 if (wavy_bot or wavy_top or wavy_bot_rock) else 4
    bm = bmesh.new()
    mat_list, top_idx, edge_idx = [mat], 0, 0
    if top_mat is not None: top_idx = len(mat_list); mat_list.append(top_mat)
    if edge_mat is not None: edge_idx = len(mat_list); mat_list.append(edge_mat)

    front_g, back_g = [], []
    for iz in range(nz + 1):
        uz = iz / float(nz)
        z_nom = z0 + (z1 - z0) * uz
        xi_f = side * max(min_breach_x, shaft_edge_x(z_nom, side))
        xi_b = side * max(max(0.244, min_breach_x), abs(xi_f) + 0.042 * math.cos(z_nom * 8.4 + side * 2.1))
        xo = side * x_outer
        row_f, row_b = [], []
        for ix in range(nx + 1):
            ux = ix / float(nx)
            xf = xo + (xi_f - xo) * ux if side < 0 else xi_f + (xo - xi_f) * ux
            xb = xo + (xi_b - xo) * ux if side < 0 else xi_b + (xo - xi_b) * ux
            zb_l = bedrock_seam_z(xf) if wavy_bot else (z0 - (0.075 * abs(math.sin(xf * 2.8 + 0.7)) + 0.04 * abs(math.cos(xf * 6.3))) if wavy_bot_rock else z0)
            zt_l = bedrock_seam_z(xf) if wavy_top else z1
            zb_b = bedrock_seam_z(xb) if wavy_bot else z0
            zt_b = bedrock_seam_z(xb) if wavy_top else z1
            zf, zb = zb_l + (zt_l - zb_l) * uz, zb_b + (zt_b - zb_b) * uz
            seam_bump = 0.030 * math.sin(xf * 4.2 + zf * 5.8) if ((wavy_bot and uz < 0.08) or (wavy_top and uz > 0.92)) else 0.0
            row_f.append(bm.verts.new((xf, y0 + max(0.0, seam_bump), zf)))
            row_b.append(bm.verts.new((xb, y1, zb)))
        front_g.append(row_f); back_g.append(row_b)

    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((front_g[iz][ix], front_g[iz][ix + 1], front_g[iz + 1][ix + 1], front_g[iz + 1][ix])).material_index = 0
            bm.faces.new((back_g[iz][ix + 1], back_g[iz][ix], back_g[iz + 1][ix], back_g[iz + 1][ix + 1])).material_index = 0
        bm.faces.new((back_g[iz][0], front_g[iz][0], front_g[iz + 1][0], back_g[iz + 1][0])).material_index = edge_idx if side > 0 else 0
        bm.faces.new((front_g[iz][nx], back_g[iz][nx], back_g[iz + 1][nx], front_g[iz + 1][nx])).material_index = edge_idx if side < 0 else 0
    for ix in range(nx):
        bm.faces.new((back_g[0][ix], back_g[0][ix + 1], front_g[0][ix + 1], front_g[0][ix])).material_index = 0
        bm.faces.new((front_g[nz][ix], front_g[nz][ix + 1], back_g[nz][ix + 1], back_g[nz][ix])).material_index = top_idx
    return _link_bm(col, name, bm, mat_list, smooth=False)


def build_ragged_shaft_back(
    col: Any, name: str, y_front: float, y_back: float, z0: float, z1: float,
    slab_mat: Any, edge_mat: Any, *, top_mat: Any = None,
) -> Any:
    import bunker_rubble as BR
    return BR.build_ragged_shaft_back(col, name, y_front, y_back, z0, z1, slab_mat, edge_mat, top_mat=top_mat)


def build_intact_slab_covers(
    col: Any, mats: dict[str, Any], floor_slabs: dict[str, Any], *, cutaway_y: float, bunker_x_half: float, rear_y: float,
) -> list[Any]:
    """Solid 1-piece intact apron/concrete/bedrock slabs visible BEFORE nose pierces each layer."""
    apron_m = mats.get("roof_concrete_apron")
    slab_m, rock_m, floor_m = mats.get("concrete_slab_cutaway"), mats.get("bedrock_strata"), mats.get("bunker_floor_soot")
    covers: list[Any] = []
    f_roof_imp = max(2, first_frame_below(C.ROOF_SLAB_TOP_Z + 0.15))

    ap_cov = _make_box(col, "Env_IntactCover_apron_back", -6.80, 6.80, cutaway_y, 5.60, -0.05, C.ROOF_SLAB_TOP_Z, apron_m, bevel=0.02)
    SA.keyframe_visibility(ap_cov, ((1, f_roof_imp - 1),), total_frames=C.TOTAL_FRAMES)
    covers.append(ap_cov)
    for part_k in ("left", "right", "rear"):
        part = (floor_slabs.get("apron_back") or {}).get(part_k)
        if part is not None: SA.keyframe_visibility(part, ((f_roof_imp, 1799),), total_frames=C.TOTAL_FRAMES)
    roof_rear = (floor_slabs.get("roof_slab") or {}).get("rear")
    if roof_rear is not None: SA.keyframe_visibility(roof_rear, ((f_roof_imp, 1799),), total_frames=C.TOTAL_FRAMES)

    cover_specs = (
        ("bedrock_overburden", 6.80, 5.40, C.BEDROCK_BOT_Z, C.ROOF_CONCRETE_BOT_Z, rock_m, None, True, 1799),
        ("floor1_slab", bunker_x_half - 0.02, rear_y + 0.02, C.FLOOR1_SLAB_Z[1], C.FLOOR1_SLAB_Z[0], slab_m, floor_m, False, 1793),
        ("floor2_slab", bunker_x_half - 0.02, rear_y + 0.02, C.FLOOR2_SLAB_Z[1], C.FLOOR2_SLAB_Z[0], slab_m, floor_m, False, 1767),
    )
    for skey, xh, yb, z0, z1, mat, tmat, wavy_top, f_end_vis in cover_specs:
        z_trig = (bedrock_seam_z(0.0) + 0.14) if wavy_top else (z1 + 0.12)
        f_enter = max(2, first_frame_below(z_trig))
        if wavy_top:
            nx, bm = 48, bmesh.new()
            fg0, fg1, bg0, bg1 = [], [], [], []
            for ix in range(nx + 1):
                x = -xh + (2.0 * xh) * (ix / float(nx))
                zt = bedrock_seam_z(x)
                fg0.append(bm.verts.new((x, cutaway_y, z0))); fg1.append(bm.verts.new((x, cutaway_y, zt)))
                bg0.append(bm.verts.new((x, yb, z0))); bg1.append(bm.verts.new((x, yb, zt)))
            for ix in range(nx):
                bm.faces.new((fg0[ix], fg0[ix + 1], fg1[ix + 1], fg1[ix]))
                bm.faces.new((bg0[ix + 1], bg0[ix], bg1[ix], bg1[ix + 1]))
                bm.faces.new((bg0[ix], bg0[ix + 1], fg0[ix + 1], fg0[ix]))
                bm.faces.new((fg1[ix], fg1[ix + 1], bg1[ix + 1], bg1[ix]))
            bm.faces.new((bg0[0], fg0[0], fg1[0], bg1[0])); bm.faces.new((fg0[nx], bg0[nx], bg1[nx], fg1[nx]))
            cov = _link_bm(col, f"Env_IntactCover_{skey}", bm, mat, smooth=False)
        else:
            cov = _make_box(col, f"Env_IntactCover_{skey}", -xh, xh, cutaway_y, yb, z0, z1, mat, bevel=0.012, top_mat=tmat)
        SA.keyframe_visibility(cov, ((1, f_enter - 1),), total_frames=C.TOTAL_FRAMES)
        covers.append(cov)
        for part_k in ("left", "right", "rear"):
            part = (floor_slabs.get(skey) or {}).get(part_k)
            if part is not None: SA.keyframe_visibility(part, ((f_enter, f_end_vis),), total_frames=C.TOTAL_FRAMES)

    for part_k in ("left", "right"):
        part = (floor_slabs.get("roof_slab") or {}).get(part_k)
        if part is not None: SA.keyframe_visibility(part, ((1, 1799),), total_frames=C.TOTAL_FRAMES)
    return covers


def _add_bar(bm: Any, p0: Vector, p1: Vector, radius: float = 0.018, mat_idx: int = 0) -> None:
    d = p1 - p0
    if d.length < 1e-4: return
    old_f = set(bm.faces)
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=radius, radius2=radius, depth=d.length)
    rot, mid = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), 0.5 * (p0 + p1)
    for v in res["verts"]: v.co = (rot @ v.co) + mid
    for f in bm.faces:
        if f not in old_f: f.material_index = mat_idx


def _uniform_edges(z_top: float, z_bot: float, step_m: float = 0.16) -> list[float]:
    n = max(1, int(round(abs(z_top - z_bot) / step_m)))
    return [z_top + (z_bot - z_top) * (i / float(n)) for i in range(n + 1)]


def _make_flush_plug(col: Any, name: str, y0: float, y1: float, z_bot: float, z_top: float, mat: Any, *, top_mat: Any = None, conical_top: bool = False) -> Any:
    """Flush concrete/bedrock borehole slice with 5mm Z overlap (ZERO stacked horizontal black wedge bars in 0520!)."""
    bm = bmesh.new()
    xl = -max(shaft_edge_x(z_bot, -1.0), shaft_edge_x(z_top, -1.0)) - 0.14
    xr = max(shaft_edge_x(z_bot, +1.0), shaft_edge_x(z_top, +1.0)) + 0.14
    zb, zt, yf, nx = z_bot - 0.004, z_top + 0.002, y0 + 0.0004, 12
    mat_list, t_idx = ([mat], 0) if top_mat is None else ([mat, top_mat], 1)
    fg0, fg1, bg0, bg1 = [], [], [], []
    for ix in range(nx + 1):
        x = xl + (xr - xl) * (ix / float(nx))
        fg0.append(bm.verts.new((x, yf, zb)))
        fg1.append(bm.verts.new((x, yf, zt)))
        bg0.append(bm.verts.new((x, y1, zb)))
        bg1.append(bm.verts.new((x, y1, zt)))
    for ix in range(nx):
        bm.faces.new((fg0[ix], fg0[ix + 1], fg1[ix + 1], fg1[ix])).material_index = 0
        bm.faces.new((bg0[ix + 1], bg0[ix], bg1[ix], bg1[ix + 1])).material_index = 0
        bm.faces.new((bg0[ix], bg0[ix + 1], fg0[ix + 1], fg0[ix])).material_index = 0
        bm.faces.new((fg1[ix], fg1[ix + 1], bg1[ix + 1], bg1[ix])).material_index = t_idx
    bm.faces.new((bg0[0], fg0[0], fg1[0], bg1[0])).material_index = 0
    bm.faces.new((fg0[nx], bg0[nx], bg1[nx], fg1[nx])).material_index = 0
    return _link_bm(col, name, bm, mat_list, smooth=False)


def build_dynamic_borehole_plugs(col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, floor_slabs: dict[str, Any] | None = None) -> list[Any]:
    """Slit-free flush concrete/bedrock borehole slices behind jagged walls (ZERO horizontal dark wedge ladder in 0520!)."""
    y0, y1 = cutaway_y, 0.44
    slab_m, rock_m = mats.get("concrete_slab_cutaway"), mats.get("bedrock_strata")
    floor_m, crushed_m = mats.get("bunker_floor_soot"), mats.get("crushed_bore_rubble") or mats.get("concrete_slab_cutaway")
    plugs: list[Any] = []

    z_seam_0 = bedrock_seam_z(0.0)
    for prefix, zt, zb, mat, tmat, gated in (
        ("Roof", 0.00, z_seam_0, slab_m, None, False),
        ("Bedrock", z_seam_0, C.BEDROCK_BOT_Z, rock_m, None, True),
        ("Floor1", C.FLOOR1_SLAB_Z[0], C.FLOOR1_SLAB_Z[1], slab_m, floor_m, True),
        ("Floor2", C.FLOOR2_SLAB_Z[0], C.FLOOR2_SLAB_Z[1], slab_m, floor_m, True),
    ):
        f_show = max(2, first_frame_below(zt + 0.14)) if gated else 1
        edges = _uniform_edges(zt, zb, 0.16)
        for i in range(len(edges) - 1):
            z_hi, z_lo = edges[i], edges[i + 1]
            top_m = (tmat if i == 0 else crushed_m)
            obj = _make_flush_plug(col, f"Env_BoreholePlug_{prefix}_{i:02d}", y0, y1, z_lo, z_hi, mat, top_mat=top_m, conical_top=False)
            f_hide = max(f_show + 1, first_frame_below(z_hi + 0.015))
            SA.keyframe_visibility(obj, ((f_show, f_hide - 1),), total_frames=C.TOTAL_FRAMES)
            plugs.append(obj)
    return plugs


def build_static_rebar_grid(col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, bunker_x_half: float) -> dict[str, dict[str, Any]]:
    """Empty parent anchors for sheared rebar stubs (ZERO chrome bars protruding in front of intact concrete!)."""
    def _anchor(name: str) -> Any:
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.05
        col.objects.link(emp)
        return emp
    return {
        "roof_slab": {"left": _anchor("Env_Rebar_Roof_L"), "right": _anchor("Env_Rebar_Roof_R")},
        "floor1_slab": {"left": _anchor("Env_Rebar_Floor1_L"), "right": _anchor("Env_Rebar_Floor1_R")},
        "floor2_slab": {"left": _anchor("Env_Rebar_Floor2_L"), "right": _anchor("Env_Rebar_Floor2_R")},
    }


def build_dynamic_rebar_bridges_and_stubs(col: Any, mats: dict[str, Any], rebar_grid: dict[str, dict[str, Any]], *, cutaway_y: float, borehole_r: float, bunker_x_half: float = 5.48) -> dict[str, list[Any]]:
    """Asymmetric dark rusty rebar stubs embedded INSIDE slab thickness (Y=cutaway_y+0.12..0.28 -> ZERO foreground chrome!)."""
    mat_bar = mats.get("rebar_steel")
    rng = random.Random(23749)
    # Staggered independent left vs right Z positions inside the breached cavities
    stub_specs = (
        ("roof_slab", 1799, (-0.42, -0.96, -1.52, -2.14, -2.68, -3.32, -3.88), (-0.64, -1.22, -1.84, -2.40, -3.02, -3.56, -4.04)),
        ("floor1_slab", 1793, (-9.34, -9.82), (-9.46, -9.90)),
        ("floor2_slab", 1767, (-13.36, -13.82), (-13.48, -13.92)),
    )
    sheared_stubs: list[Any] = []
    for slab_key, f_end, z_left, z_right in stub_specs:
        r_pair = rebar_grid.get(slab_key, {})
        for side_nm, side_s, z_list in (("left", -1.0, z_left), ("right", 1.0, z_right)):
            for idx, z_row in enumerate(z_list):
                bm_s = bmesh.new()
                edge_x = shaft_edge_x(z_row, side_s)
                y_emb = cutaway_y + rng.uniform(0.11, 0.26)
                bar_r = rng.uniform(0.014, 0.019)
                # Anchor 0.16m deep inside broken concrete wall, curl organically downward into breach cavity
                p_in = Vector((side_s * (edge_x + 0.16), y_emb, z_row))
                p0 = Vector((side_s * (edge_x - 0.004), y_emb, z_row))
                bend_deg = rng.uniform(18.0, 58.0)
                stub_len = rng.uniform(0.11, 0.28)
                dx1 = -side_s * min(max(0.015, edge_x - 0.242), stub_len * math.sin(math.radians(bend_deg)) * 0.42)
                dy1 = rng.uniform(-0.035, 0.045)
                dz1 = -stub_len * 0.55 * math.cos(math.radians(bend_deg))
                p1 = p0 + Vector((dx1, dy1, dz1))
                dx2 = -side_s * min(max(0.0, edge_x - 0.242 - abs(dx1)), rng.uniform(0.005, 0.045))
                p2 = p1 + Vector((dx2, rng.uniform(-0.04, 0.04), -stub_len * rng.uniform(0.32, 0.55)))
                _add_bar(bm_s, p_in, p0, bar_r, mat_idx=0)
                _add_bar(bm_s, p0, p1, bar_r * 0.96, mat_idx=0)
                _add_bar(bm_s, p1, p2, bar_r * 0.88, mat_idx=0)
                stub = _link_bm(col, f"Env_RebarStub_{slab_key}_{idx:02d}_{side_nm[0].upper()}", bm_s, mat_bar, smooth=True, parent=r_pair.get(side_nm))
                f_break = max(2, first_frame_below(z_row + 0.02))
                SA.keyframe_visibility(stub, ((f_break, f_end),), total_frames=C.TOTAL_FRAMES)
                sheared_stubs.append(stub)
    return {"intact_rebar": [], "sheared_stubs": sheared_stubs}


def build_industrial_conduits(col: Any, mats: dict[str, Any], *, bunker_x_half: float, rear_y: float) -> list[Any]:
    import bunker_vault_props as VP
    return VP.build_industrial_conduits(col, mats, bunker_x_half=bunker_x_half, rear_y=rear_y)


def build_roof_apron_joints(col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float) -> list[Any]:
    import bunker_vault_props as VP
    return VP.build_roof_apron_joints(col, mats, cutaway_y=cutaway_y, borehole_r=borehole_r)
