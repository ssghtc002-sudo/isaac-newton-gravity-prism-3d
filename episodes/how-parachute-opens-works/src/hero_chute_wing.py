"""hero_chute_wing.py — Open Curved 9-Cell Ram-Air Airfoil Wing w/ Smooth Elliptical Cross-Ports & Brake Deflection (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import parachute_contract as C

CELL_MAT_IDX: tuple[int, ...] = (0, 1, 2, 1, 0, 1, 2, 1, 0)  # 0=cobalt-teal, 1=sunlit-orange, 2=ivory-white


def naca_ram_air_z(uc: float, pil: float) -> tuple[float, float]:
    """Pressurized curved ram-air airfoil profile (wide arched open nose inlet, smooth cambered tail)."""
    u = max(0.0, min(1.0, uc))
    if u >= 0.995:
        return 0.018, 0.018
    taper_te = max(0.0, 1.0 - u) ** 0.72
    camber = max(0.0, math.sin(math.pi * (0.10 + 0.90 * u)))
    pil_s = max(0.0, pil) ** 0.72
    chord_fade = max(0.0, 1.0 - 0.88 * (u * u))
    # Curved pressurized upper dome curving slightly down at leading edge lip (u < 0.12)
    nose_droop = -0.028 * max(0.0, 1.0 - u / 0.14) ** 1.6
    top_z = 0.185 * taper_te + 0.175 * camber + 0.135 * pil_s * chord_fade + nose_droop
    bot_z = -0.100 * taper_te - 0.062 * camber - 0.048 * pil_s * chord_fade
    return top_z, bot_z


def _rib_panel_with_oval_vent(
    bm: Any, t_verts: list[Any], b_verts: list[Any], x_pos: float, mat_idx: int,
) -> None:
    """Build one chord bay of an internal rib containing a true smooth recessed elliptical cross-port aperture!"""
    n_seg = len(t_verts) - 1
    # Boundary loop around the bay (counter-clockwise in Y-Z plane): bottom left->right, right up, top right->left, left down
    p_bl, p_br = b_verts[0].co, b_verts[-1].co
    p_tl, p_tr = t_verts[0].co, t_verts[-1].co
    y_ctr = 0.25 * (p_bl.y + p_br.y + p_tl.y + p_tr.y)
    z_ctr = 0.25 * (p_bl.z + p_br.z + p_tl.z + p_tr.z)
    ry = 0.29 * abs(p_br.y - p_bl.y)
    rz = 0.26 * min(abs(p_tl.z - p_bl.z), abs(p_tr.z - p_br.z))

    # Build closed outer boundary ring (2 * n_seg + 2 verts)
    outer: list[Any] = list(b_verts)
    outer.append(bm.verts.new(p_br.lerp(p_tr, 0.5)))
    outer.extend(reversed(t_verts))
    outer.append(bm.verts.new(p_tl.lerp(p_bl, 0.5)))
    n_out = len(outer)

    # Matching inner smooth oval ring (exact 1:1 vertex count -> crisp clean quad web around elliptical vent!)
    inner: list[Any] = []
    for ov in outer:
        ang = math.atan2(ov.co.z - z_ctr, ov.co.y - y_ctr)
        inner.append(bm.verts.new((x_pos, y_ctr + ry * math.cos(ang), z_ctr + rz * math.sin(ang))))
    for k in range(n_out):
        nk = (k + 1) % n_out
        f = bm.faces.new((outer[k], outer[nk], inner[nk], inner[k]))
        f.material_index = mat_idx


def _add_internal_or_end_rib(
    bm: Any, tg_col: list[Any], bg_col: list[Any], nc: int, is_end_rib: bool, mat_idx: int,
) -> None:
    """Build smooth curved load-bearing airfoil rib: solid matching-color end ribs, recessed oval-vented internal ribs."""
    if is_end_rib:
        for ic in range(nc):
            bm.faces.new((bg_col[ic], tg_col[ic], tg_col[ic + 1], bg_col[ic + 1])).material_index = mat_idx
        return
    # Bay split along nc=24: [0..6] solid curved nose rib, [6..12] oval port #1, [12..14] web, [14..19] oval port #2, [19..24] solid tail
    x_pos = tg_col[0].co.x
    for ic in (0, 1, 2, 3, 4, 5, 12, 13, 19, 20, 21, 22, 23):
        bm.faces.new((bg_col[ic], tg_col[ic], tg_col[ic + 1], bg_col[ic + 1])).material_index = mat_idx
    _rib_panel_with_oval_vent(bm, tg_col[6:13], bg_col[6:13], x_pos, mat_idx)
    _rib_panel_with_oval_vent(bm, tg_col[14:20], bg_col[14:20], x_pos, mat_idx)


def build_ram_air_canopy_wing(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Smooth open curved 9-cell ram-air wing (`ns_cell=16, nc=24`) w/ recessed oval cross-ports & flush tapered wingtip stabilizers."""
    bm = bmesh.new()
    n_cells, ns_cell, nc = C.CANOPY_CELLS, 16, 24
    span, chord = C.CANOPY_SPAN_M, C.CANOPY_CHORD_M
    n_cols = n_cells * ns_cell
    tg: list[list[Any]] = []
    bg: list[list[Any]] = []
    for col_i in range(n_cols + 1):
        u_span = -1.0 + 2.0 * (col_i / float(n_cols))
        x = 0.5 * span * u_span
        z_arch = -0.58 * (u_span * u_span)
        local_u = (col_i % ns_cell) / float(ns_cell)
        pil = max(0.0, math.sin(math.pi * local_u))
        tr, br = [], []
        for ic in range(nc + 1):
            uc = ic / float(nc)
            y_top_lip = -0.056 * (pil ** 0.78) * max(0.0, 1.0 - uc * 3.4)
            y_top = -0.5 * chord + chord * uc + y_top_lip
            uc_bot = 0.075 + 0.925 * uc
            y_bot = -0.5 * chord + chord * uc_bot
            zt, zb = naca_ram_air_z(uc, pil)
            if ic == 0:
                zt -= 0.016 * (1.0 - pil)
                zb += 0.010 * (1.0 - pil)
            tr.append(bm.verts.new((x, y_top, z_arch + zt)))
            br.append(bm.verts.new((x, y_bot, z_arch + zb)))
        tg.append(tr)
        bg.append(br)

    for col_i in range(n_cols):
        cell_idx = min(n_cells - 1, col_i // ns_cell)
        m_idx = CELL_MAT_IDX[cell_idx]
        for ic in range(nc):
            bm.faces.new((tg[col_i][ic], tg[col_i + 1][ic], tg[col_i + 1][ic + 1], tg[col_i][ic + 1])).material_index = m_idx
            bm.faces.new((bg[col_i][ic], bg[col_i][ic + 1], bg[col_i + 1][ic + 1], bg[col_i + 1][ic])).material_index = m_idx
        bm.faces.new((tg[col_i][nc], bg[col_i][nc], bg[col_i + 1][nc], tg[col_i + 1][nc])).material_index = m_idx

    for rib_c in range(n_cells + 1):
        ci = rib_c * ns_cell
        is_end = rib_c in (0, n_cells)
        _add_internal_or_end_rib(bm, tg[ci], bg[ci], nc, is_end_rib=is_end, mat_idx=(0 if is_end else 3))

    # Smooth 4-row gently tapered flush wingtip stabilizers (tucked slightly inward along arch — kills 1488 far-right flap artifact!)
    for end_ci, sgn in ((0, -1.0), (n_cols, 1.0)):
        stab_rows: list[list[Any]] = [bg[end_ci]]
        for r_step in range(1, 5):
            rf = r_step / 4.0
            row = []
            for ic in range(nc + 1):
                u_c = ic / float(nc)
                env = (max(0.0, math.sin(math.pi * u_c)) ** 1.35)
                base_p = bg[end_ci][ic].co
                row.append(bm.verts.new((
                    base_p.x - sgn * 0.018 * rf * env,
                    base_p.y,
                    base_p.z - 0.145 * rf * env,
                )))
            stab_rows.append(row)
        for r_i in range(4):
            for ic in range(nc):
                v0, v1, v2, v3 = stab_rows[r_i][ic], stab_rows[r_i + 1][ic], stab_rows[r_i + 1][ic + 1], stab_rows[r_i][ic + 1]
                if (v0.co - v1.co).length < 1e-4 and (v3.co - v2.co).length < 1e-4:
                    continue
                f = bm.faces.new((v0, v1, v2, v3))
                f.material_index = 0
                if (end_ci == 0 and f.normal.x > 0.0) or (end_ci == n_cols and f.normal.x < 0.0):
                    f.normal_flip()

    me = bpy.data.meshes.new("Hero_Canopy_RamAirWing_Mesh")
    for m in (
        mats.get("canopy_nylon_navy"), mats.get("canopy_nylon_orange"),
        mats.get("canopy_nylon_white"), mats.get("canopy_rib_fabric"),
    ):
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    wing = bpy.data.objects.new("Hero_Canopy_RamAirWing", me)
    wing.visible_shadow = True
    if col not in wing.users_collection:
        col.objects.link(wing)
    if parent is not None:
        wing.parent = parent

    wing.shape_key_add(name="Basis", from_mix=False)
    sk_reef = wing.shape_key_add(name="Reefed", from_mix=False)
    sk_turn = wing.shape_key_add(name="TurnRight", from_mix=False)
    for v_idx, v in enumerate(wing.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        u_abs = min(1.0, abs(x) / max(0.1, 0.5 * span))
        sk_reef.data[v_idx].co = Vector((x * 0.28, y * 0.38, z * 0.24 - 0.12 * u_abs))
        # Beat 4B right steering toggle pull: deflects right trailing edge (x > 0.2, y > 0.35) cleanly downward!
        u_te = C.smoothstep(0.28, 0.5 * chord, y)
        u_rt = C.smoothstep(0.15, 0.42 * span, x) * (1.0 - 0.25 * C.smoothstep(0.42 * span, 0.50 * span, x))
        sk_turn.data[v_idx].co = Vector((x, y - 0.10 * u_te * u_rt, z - 0.36 * (u_te ** 1.35) * u_rt))
    sk_reef.value = 0.0
    sk_turn.value = 0.0
    return wing
