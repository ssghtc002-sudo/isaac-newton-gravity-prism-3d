"""bunker_fracture.py — V2.5 Thick Fractured Shaft Walls, Crisp Ceiling Spall (1605), Organic Chimney & Solid 3D Slab Blocks (1850) (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import bunker_borehole as BH
import bunker_contract as C
import bunker_rubble as BR
import studio_animation as SA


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


def _add_bent_rebar(bm: Any, pts: list[Vector], radius: float = 0.019, mat_idx: int = 0) -> None:
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        if d.length < 1e-4: continue
        old_f = set(bm.faces)
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=radius, radius2=radius * 0.94, depth=d.length + radius * 0.6)
        rot, mid = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), 0.5 * (a + b)
        for v in res["verts"]: v.co = (rot @ v.co) + mid
        for f in bm.faces:
            if f not in old_f:
                f.material_index, f.smooth = mat_idx, True


def _make_3d_recessed_breach_wall(
    col: Any, name: str, side: float, z_bot: float, z_top: float,
    cutaway_y: float, mat: Any, rng: random.Random, parent: Any = None,
) -> Any:
    """High-res (`24x8`) fractured concrete shaft wall (`depth 0.42m`) + sharp angular concrete spall ribs."""
    nz, ny = 24, 8
    bm = bmesh.new()
    grid: list[list[Any]] = []
    for iz in range(nz + 1):
        z = C.lerp(z_bot, z_top, iz / float(nz))
        x_edge = BH.shaft_edge_x(z, side)
        row = []
        for iy in range(ny + 1):
            uy = iy / float(ny)
            py = cutaway_y + 0.004 + uy * 0.42
            step_x = 0.036 * (1.0 - uy) + 0.026 * math.sin(z * 11.2 + uy * 4.8 + side * 1.8) + 0.015 * math.cos(z * 25.0 - uy * 9.0)
            px = side * max(0.244, x_edge - 0.002 + step_x * (0.35 + 0.65 * uy))
            row.append(bm.verts.new((px, py, z)))
        grid.append(row)
    for iz in range(nz):
        for iy in range(ny):
            a, b = grid[iz][iy], grid[iz][iy + 1]
            c, d = grid[iz + 1][iy + 1], grid[iz + 1][iy]
            f = bm.faces.new((a, b, c, d) if side < 0 else (b, a, d, c))
            f.smooth = True
    for _ in range(3):
        zc = rng.uniform(z_bot + 0.06, z_top - 0.06)
        xe = BH.shaft_edge_x(zc, side)
        BR.add_displaced_rubble(
            bm, rng.uniform(0.034, 0.064), rng,
            center=(side * (xe + 0.024), cutaway_y + rng.uniform(0.06, 0.30), zc),
            scale=(0.72, 0.90, 0.78), subdiv=2, mat_idx=0,
            y_min=cutaway_y + 0.006, x_side_clamp=(side, 0.245),
        )
    return BR.finalize_rubble_obj(col, name, bm, mat, parent=parent, weighted_normal=True)


def build_fractured_shaft_liners(
    col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, floor_slabs: dict[str, Any],
) -> list[Any]:
    rng = random.Random(23907)
    rubble_m = mats.get("cracked_concrete") or mats.get("crushed_bore_rubble")
    rock_m = mats.get("bedrock_strata") or rubble_m
    out: list[Any] = []
    bands = (
        ("roof_slab", -0.02, C.ROOF_CONCRETE_BOT_Z, 10, rubble_m, 1799),
        ("bedrock_overburden", C.ROOF_CONCRETE_BOT_Z, C.BEDROCK_BOT_Z, 5, rock_m, 1799),
        ("floor1_slab", C.FLOOR1_SLAB_Z[0], C.FLOOR1_SLAB_Z[1], 3, rubble_m, 1793),
        ("floor2_slab", C.FLOOR2_SLAB_Z[0], C.FLOOR2_SLAB_Z[1], 3, rubble_m, 1767),
    )
    for skey, zt, zb, n_seg, lmat, f_end in bands:
        pair = floor_slabs.get(skey) or {}
        for i in range(n_seg):
            z_hi = C.lerp(zt, zb, i / float(n_seg)) + (0.008 if i > 0 else 0.0)
            z_lo = C.lerp(zt, zb, (i + 1) / float(n_seg)) - 0.012
            f_show = min(f_end, BH.first_frame_below(0.5 * (z_hi + z_lo) + 0.04))
            for s_nm, sx in (("left", -1.0), ("right", 1.0)):
                obj = _make_3d_recessed_breach_wall(
                    col, f"Env_ShaftLiner_{skey}_{i:02d}_{s_nm[0].upper()}", sx, z_lo, z_hi,
                    cutaway_y, lmat, rng, parent=pair.get(s_nm),
                )
                SA.keyframe_visibility(obj, ((f_show, f_end),), total_frames=C.TOTAL_FRAMES)
                out.append(obj)
    return out


def _build_single_spall_crater(
    col: Any, name: str, z_plane: float, *, flare_dir_z: float, cutaway_y: float,
    mat_conc: Any, mat_rebar: Any, with_rebar: bool, rng: random.Random, parent_l: Any, parent_r: Any,
) -> list[Any]:
    """Sharp angular concrete breach spall tucked along vertical throat + dark ribbed bent rebar."""
    created: list[Any] = []
    for s_nm, sx, par in (("L", -1.0, parent_l), ("R", 1.0, parent_r)):
        bm = bmesh.new()
        r_in = max(0.248, BH.shaft_edge_x(z_plane, sx))
        n_chunks = 7 if sx < 0 else 6
        for k in range(n_chunks):
            rad = rng.uniform(0.042, 0.088)
            tx = sx * (r_in + 0.02 + k * rng.uniform(0.032, 0.056))
            ty = cutaway_y + rng.uniform(0.05, 0.34)
            tz = z_plane + flare_dir_z * rng.uniform(0.08, 0.26)
            verts_c = BR.add_displaced_rubble(
                bm, rad, rng, center=(tx, ty, tz),
                scale=(rng.uniform(0.85, 1.35), rng.uniform(0.70, 1.15), rng.uniform(0.55, 0.95)),
                subdiv=2, mat_idx=0,
                z_min=(z_plane - 0.015) if flare_dir_z > 0.0 else None,
                y_min=cutaway_y + 0.008, x_side_clamp=(sx, 0.246),
            )
            if flare_dir_z < 0.0:
                for vv in verts_c:
                    if vv.co.z > z_plane: vv.co.z = z_plane
        if with_rebar:
            for ri_k in range(2):
                z_start = z_plane + 0.14 + ri_k * rng.uniform(0.18, 0.26)
                bx = sx * (BH.shaft_edge_x(z_start, sx) + 0.12)
                by = cutaway_y + rng.uniform(0.14, 0.30)
                p0 = Vector((bx, by, z_start))
                p1 = Vector((sx * max(0.252, abs(bx) - 0.13), by + rng.uniform(-0.02, 0.03), z_start - rng.uniform(0.03, 0.08)))
                p2 = Vector((sx * max(0.248, abs(p1.x) - rng.uniform(0.02, 0.06)), p1.y + rng.uniform(-0.03, 0.03), p1.z - rng.uniform(0.09, 0.16)))
                p3 = Vector((sx * max(0.248, abs(p2.x) + rng.uniform(-0.03, 0.05)), p2.y + rng.uniform(-0.02, 0.03), max(z_plane - 0.14, p2.z - rng.uniform(0.05, 0.10))))
                _add_bent_rebar(bm, [p0, p1, p2, p3], radius=rng.uniform(0.018, 0.022), mat_idx=1)
        created.append(BR.finalize_rubble_obj(col, f"{name}_{s_nm}", bm, [mat_conc, mat_rebar], parent=par, weighted_normal=True))
    return created


def build_conical_spall_craters(
    col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float, floor_slabs: dict[str, Any],
) -> list[Any]:
    rng = random.Random(23966)
    rubble_m = mats.get("cracked_concrete") or mats.get("crushed_bore_rubble")
    rock_m = mats.get("bedrock_strata") or rubble_m
    reb_m = mats.get("rebar_steel")
    out: list[Any] = []
    specs = (
        ("Env_SpallCrater_RoofTop", -0.02, -1.0, "roof_slab", rubble_m, False, int(C.EV["concrete_impact"]) + 4, 1799),
        ("Env_SpallCrater_BedrockExit", C.BEDROCK_BOT_Z, +1.0, "bedrock_overburden", rock_m, False, BH.first_frame_below(C.BEDROCK_BOT_Z + 0.08), 1799),
        ("Env_SpallCrater_Floor1Exit", C.FLOOR1_SLAB_Z[1], +1.0, "floor1_slab", rubble_m, True, BH.first_frame_below(C.FLOOR1_SLAB_Z[1] + 0.08), 1793),
        ("Env_SpallCrater_Floor2Exit", C.FLOOR2_SLAB_Z[1], +1.0, "floor2_slab", rubble_m, True, BH.first_frame_below(C.FLOOR2_SLAB_Z[1] + 0.08), 1767),
    )
    for nm, zp, fdir, skey, cmat, wreb, f_show, f_end in specs:
        pair = floor_slabs.get(skey) or {}
        objs = _build_single_spall_crater(
            col, nm, zp, flare_dir_z=fdir, cutaway_y=cutaway_y,
            mat_conc=cmat, mat_rebar=reb_m, with_rebar=wreb, rng=rng,
            parent_l=pair.get("left"), parent_r=pair.get("right"),
        )
        for o in objs:
            SA.keyframe_visibility(o, ((min(f_end, f_show), f_end),), total_frames=C.TOTAL_FRAMES)
            out.append(o)
    return out


def _build_chimney_slab_half(
    col: Any, name: str, side: float, x_outer: float, y0: float, y1: float, z0: float, z1: float,
    mat: Any, edge_mat: Any, *, rng: random.Random, flare_top: float = 0.0, wavy_bot: bool = False, wavy_top: bool = False,
) -> Any:
    """High-res Beat 4B roof/bedrock slab half with sealed outer flank (xo >= x_outer+0.04 -> ZERO black void slits in 1850!)."""
    nz, nx = max(24, int(round(abs(z1 - z0) / 0.14))), 24
    bm = bmesh.new()
    fg, bg = [], []
    for iz in range(nz + 1):
        uz = iz / float(nz)
        z_nom = z0 + (z1 - z0) * uz
        w_half = 1.66 + flare_top * (uz ** 1.35) + 0.20 * math.sin(z_nom * 2.6 + side * 1.7) + 0.11 * math.cos(z_nom * 5.8 - side * 2.3) + 0.05 * math.sin(z_nom * 13.0)
        xi_f = side * max(1.42, w_half)
        xi_b = side * max(1.38, w_half + 0.08 * math.cos(z_nom * 4.2 + side))
        # ALWAYS overlap outward (>= x_outer + 0.04) into side bedrock so ZERO black void slit can open in 1850!
        xo_jag = x_outer + 0.05 + (0.14 * abs(math.sin(z_nom * 1.9 + side * 2.1)) + 0.06 * abs(math.cos(z_nom * 4.8)) if (wavy_bot or wavy_top) else 0.0)
        xo = side * xo_jag
        rf, rb = [], []
        for ix in range(nx + 1):
            ux = ix / float(nx)
            xf = xo + (xi_f - xo) * ux if side < 0 else xi_f + (xo - xi_f) * ux
            xb = xo + (xi_b - xo) * ux if side < 0 else xi_b + (xo - xi_b) * ux
            zb_f, zt_f = BH.bedrock_seam_z(xf) if wavy_bot else z0, BH.bedrock_seam_z(xf) if wavy_top else z1
            zb_b, zt_b = BH.bedrock_seam_z(xb) if wavy_bot else z0, BH.bedrock_seam_z(xb) if wavy_top else z1
            rf.append(bm.verts.new((xf, y0, zb_f + (zt_f - zb_f) * uz)))
            rb.append(bm.verts.new((xb, y1, zb_b + (zt_b - zb_b) * uz)))
        fg.append(rf); bg.append(rb)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix])).material_index = 0
            bm.faces.new((bg[iz][ix + 1], bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1])).material_index = 0
        bm.faces.new((bg[iz][0], fg[iz][0], fg[iz + 1][0], bg[iz + 1][0])).material_index = 1 if side > 0 else 0
        bm.faces.new((fg[iz][nx], bg[iz][nx], bg[iz + 1][nx], fg[iz + 1][nx])).material_index = 1 if side < 0 else 0
    for ix in range(nx):
        bm.faces.new((bg[0][ix], bg[0][ix + 1], fg[0][ix + 1], fg[0][ix])).material_index = 0
        bm.faces.new((fg[nz][ix], fg[nz][ix + 1], bg[nz][ix + 1], bg[nz][ix])).material_index = 0
    return _link_bm(col, name, bm, [mat, edge_mat], smooth=False)


def _build_shaft_charred_backwall(col: Any, mat: Any, *, cutaway_y: float) -> Any:
    """Solid concave charred concrete/rock back wall lining ENTIRE vertical breach shaft (ZERO blue sky leak in 1850!)."""
    nx, nz = 20, 28
    x_half, z0, z1 = 3.45, C.BEDROCK_BOT_Z - 0.45, C.ROOF_SLAB_TOP_Z - 0.04
    bm = bmesh.new()
    fg, bg = [], []
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * (iz / float(nz))
        rf, rb = [], []
        for ix in range(nx + 1):
            x = -x_half + 2.0 * x_half * (ix / float(nx))
            # Concave dark blast-charred rock/concrete shaft rear face recessed behind the fire column
            arch = max(0.0, 1.0 - (x / 2.80) ** 2)
            rough = 0.16 * math.sin(x * 2.6 + z * 2.9) + 0.09 * math.cos(x * 6.4 - z * 5.8)
            yf = cutaway_y + 2.55 + 1.15 * arch + rough
            rf.append(bm.verts.new((x, yf, z)))
            rb.append(bm.verts.new((x, 5.55, z)))
        fg.append(rf); bg.append(rb)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix]))
            bm.faces.new((bg[iz][ix + 1], bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1]))
        bm.faces.new((bg[iz][0], fg[iz][0], fg[iz + 1][0], bg[iz + 1][0]))
        bm.faces.new((fg[iz][nx], bg[iz][nx], bg[iz + 1][nx], fg[iz + 1][nx]))
    for ix in range(nx):
        bm.faces.new((bg[0][ix], bg[0][ix + 1], fg[0][ix + 1], fg[0][ix]))
        bm.faces.new((fg[nz][ix], fg[nz][ix + 1], bg[nz][ix + 1], bg[nz][ix]))
    return _link_bm(col, "VFX_BlownShaft_BackWall", bm, mat, smooth=False)


def build_roof_breach_blowout(col: Any, mats: dict[str, Any], *, cutaway_y: float) -> list[Any]:
    """Beat 4B carved blast chimney + sealed charred shaft back wall (ZERO sky leak!) + sharp blowout rim & rebar (1850)."""
    rng = random.Random(231861)
    slab_m, rock_m = mats.get("concrete_slab_cutaway"), mats.get("bedrock_strata")
    char_m = mats.get("charred_rubble") or mats.get("cracked_concrete")
    conc_m = mats.get("cracked_concrete") or slab_m
    reb_m = mats.get("rebar_steel")
    f0 = 1800
    out: list[Any] = []

    back_wall = _build_shaft_charred_backwall(col, char_m, cutaway_y=cutaway_y)
    SA.keyframe_visibility(back_wall, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    out.append(back_wall)

    for s_nm, sx in (("L", -1.0), ("R", 1.0)):
        r_half = _build_chimney_slab_half(col, f"VFX_BlownRoof_{s_nm}", sx, 6.80, cutaway_y, 5.45, C.ROOF_CONCRETE_BOT_Z, C.ROOF_SLAB_TOP_Z, slab_m, char_m, rng=rng, flare_top=0.58, wavy_bot=True)
        b_half = _build_chimney_slab_half(col, f"VFX_BlownBedrock_{s_nm}", sx, 6.80, cutaway_y, 5.45, C.BEDROCK_BOT_Z, C.ROOF_CONCRETE_BOT_Z, rock_m, char_m, rng=rng, flare_top=0.18, wavy_top=True)
        for obj in (r_half, b_half):
            SA.keyframe_visibility(obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
            out.append(obj)

    bm = bmesh.new()
    rim_specs = (
        (-2.15, 0.34, 0.42, 0.44, (1.45, 0.95, 0.72), 26.0), (2.25, 0.34, 0.48, 0.46, (1.50, 0.98, 0.76), -30.0),
        (-3.05, 0.36, 0.18, 0.38, (1.35, 0.85, 0.55), 14.0), (3.12, 0.35, 0.22, 0.40, (1.38, 0.88, 0.58), -18.0),
        (-1.72, 0.30, -1.65, 0.42, (0.95, 0.85, 1.25), 12.0), (1.78, 0.30, -1.85, 0.44, (0.98, 0.85, 1.28), -14.0),
        (-1.80, 0.32, -4.45, 0.44, (1.02, 0.88, 1.22), 10.0), (1.74, 0.32, -4.65, 0.45, (1.04, 0.88, 1.20), -12.0),
    )
    for idx, (bx, by, bz, rad, sc, ry_deg) in enumerate(rim_specs):
        rot = Euler((math.radians(rng.uniform(-10, 10)), math.radians(ry_deg), math.radians(rng.uniform(-12, 12))), "XYZ").to_matrix()
        BR.add_displaced_rubble(bm, rad, rng, center=(bx, cutaway_y + by, bz), rot=rot, scale=sc, subdiv=3, mat_idx=0 if (idx % 2 == 0) else 1)

    for side in (-1.0, 1.0):
        for k in range(5):
            rx = side * (1.88 + k * rng.uniform(0.18, 0.32))
            p0 = Vector((rx, cutaway_y + 0.28 + k * 0.08, -0.05))
            p1 = p0 + Vector((side * rng.uniform(0.08, 0.22), rng.uniform(-0.04, 0.08), rng.uniform(0.32, 0.62)))
            p2 = p1 + Vector((side * rng.uniform(0.24, 0.48), rng.uniform(-0.08, 0.12), rng.uniform(0.22, 0.48)))
            p3 = p2 + Vector((side * rng.uniform(0.22, 0.44), rng.uniform(-0.06, 0.10), rng.uniform(-0.14, 0.14)))
            p4 = p3 + Vector((side * rng.uniform(0.10, 0.24), rng.uniform(-0.05, 0.08), rng.uniform(-0.24, -0.04)))
            _add_bent_rebar(bm, [p0, p1, p2, p3, p4], radius=rng.uniform(0.020, 0.026), mat_idx=2)
    rim_obj = BR.finalize_rubble_obj(col, "VFX_RoofBreach_BlowoutRim", bm, [char_m, conc_m, reb_m], weighted_normal=True)
    SA.keyframe_visibility(rim_obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    out.append(rim_obj)
    return out


def build_collapse_fracture_slabs_and_rebar(col: Any, mats: dict[str, Any], *, cutaway_y: float) -> list[Any]:
    """Beat 4B jagged fractured reinforced-concrete collapsing slab segments with scorched break faces & bent rebar (1850)."""
    rng = random.Random(231858)
    slab_m, cmat = mats.get("concrete_slab_cutaway"), mats.get("cracked_concrete") or mats.get("concrete_slab_cutaway")
    char_m, rmat = mats.get("charred_rubble") or cmat, mats.get("rebar_steel")
    out: list[Any] = []

    floor_plans = (
        ("Floor1Seg", -9.60, 1794, (
            (-4.48, 1.92, +7.5, 0.20, +15.0, 0.72, False, True, False, False),
            (-2.68, 1.62, +17.0, 0.68, +30.0, 1.85, True, True, False, True),
            (-1.22, 1.28, +26.0, 1.28, +42.0, 2.95, True, True, False, True),
            (+1.26, 1.32, -23.0, 1.12, -38.0, 2.75, True, True, True, False),
            (+2.76, 1.64, -14.0, 0.58, -26.0, 1.68, True, True, True, False),
            (+4.52, 1.88, -6.0, 0.16, -13.0, 0.64, True, False, False, False),
        )),
        ("Floor2Seg", -13.60, 1768, (
            (-4.45, 1.96, +11.5, 0.40, +21.0, 1.20, False, True, False, False),
            (-2.62, 1.64, +24.0, 1.30, +40.0, 2.75, True, True, False, True),
            (-1.16, 1.24, +35.0, 2.05, +50.0, 3.65, True, True, False, True),
            (+1.22, 1.28, -30.0, 1.88, -46.0, 3.45, True, True, True, False),
            (+2.74, 1.66, -20.0, 1.10, -34.0, 2.45, True, True, True, False),
            (+4.48, 1.92, -10.0, 0.34, -19.0, 1.10, True, False, False, False),
        )),
    )
    for tag, z_mid, f0, segs in floor_plans:
        for i, (cx, w_seg, ry18, dz18, ry_end, dz_end, brk_l, brk_r, ch_l, ch_r) in enumerate(segs):
            bm = BR.make_fractured_slab_block_bm(w_seg, 4.25, 0.98, rng, break_left=brk_l, break_right=brk_r, char_left=ch_l, char_right=ch_r)
            for end_s, is_brk in ((-1.0, brk_l), (+1.0, brk_r)):
                if is_brk:
                    for rk in range(3):
                        p0 = Vector((end_s * (0.44 * w_seg), -1.75 + rk * 0.55, rng.uniform(-0.22, 0.18)))
                        _add_bent_rebar(bm, [p0, p0 + Vector((end_s * rng.uniform(0.18, 0.36), rng.uniform(-0.08, 0.08), -rng.uniform(0.05, 0.24)))], radius=0.020, mat_idx=3)
            obj = BR.finalize_rubble_obj(col, f"VFX_FractureBlock_{tag}_{i:02d}", bm, [slab_m, cmat, char_m, rmat], weighted_normal=True, split_deg=28.0)
            p0 = Vector((cx, cutaway_y + 2.15, z_mid))
            p18 = Vector((cx * 0.94, cutaway_y + 2.15 + rng.uniform(-0.06, 0.10), z_mid - dz18))
            p_end = Vector((cx * 0.88, cutaway_y + 2.18, max(C.VAULT_FLOOR_Z + 0.55, z_mid - dz_end)))
            r18 = Euler((math.radians(rng.uniform(-5, 5)), math.radians(ry18), math.radians(rng.uniform(-4, 4))), "XYZ")
            r_end = Euler((r18.x * 1.3, math.radians(ry_end), r18.z * 1.3), "XYZ")
            for fi, loc, rot in ((f0, p0, Euler((0.0, 0.0, 0.0), "XYZ")), (1850, p18, r18), (C.TOTAL_FRAMES, p_end, r_end)):
                obj.location, obj.rotation_euler = loc, rot
                obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))
            SA.keyframe_visibility(obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
            out.append(obj)
        bm_rb = bmesh.new()
        for _ in range(12):
            p0 = Vector((rng.uniform(-3.8, 3.8), cutaway_y + rng.uniform(0.18, 1.05), z_mid + 0.05))
            p1 = p0 + Vector((rng.uniform(-0.26, 0.26), rng.uniform(-0.08, 0.12), -rng.uniform(0.42, 0.88)))
            _add_bent_rebar(bm_rb, [p0, p1, p1 + Vector((rng.uniform(-0.34, 0.34), rng.uniform(-0.08, 0.14), -rng.uniform(0.36, 0.82)))], radius=0.020, mat_idx=0)
        rb_obj = _link_bm(col, f"VFX_CollapseRebar_{tag}", bm_rb, rmat, smooth=True)
        drop_ref = 1.45 if tag == "Floor2Seg" else 0.85
        for fi, dz in ((f0, 0.0), (1850, -drop_ref), (C.TOTAL_FRAMES, -drop_ref * 1.85)):
            rb_obj.location = Vector((0.0, 0.0, dz)); rb_obj.keyframe_insert("location", frame=fi)
        SA.set_fcurve_interp(rb_obj, interp="BEZIER", data_paths=("location",))
        SA.keyframe_visibility(rb_obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        out.append(rb_obj)
    return out
