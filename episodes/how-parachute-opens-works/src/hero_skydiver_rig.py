"""hero_skydiver_rig.py — Contoured Skydiving Container Rig, Surface-Snapped Harness/Leg Straps & GOYAL S MO Pack Patch (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import parachute_contract as C

EP_DIR = Path(__file__).resolve().parent.parent


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return _link(col, bpy.data.objects.new(name, me), parent)


def _snap_to_mesh(target: Any, world_pt: Vector, offset_m: float, fallback_dir: Vector) -> tuple[Vector, Vector]:
    """Project `world_pt` onto `target`'s exact surface and lift outward by `offset_m` (ZERO floating gap, ZERO clip!)."""
    if target is None or target.type != "MESH":
        n = fallback_dir.normalized() if fallback_dir.length > 1e-5 else Vector((0.0, -1.0, 0.0))
        return world_pt.copy(), n
    inv = target.matrix_world.inverted()
    hit, loc_l, norm_l, _ = target.closest_point_on_mesh(inv @ world_pt)
    if not hit:
        n = fallback_dir.normalized() if fallback_dir.length > 1e-5 else Vector((0.0, -1.0, 0.0))
        return world_pt.copy(), n
    w_loc = target.matrix_world @ loc_l
    w_nrm = (target.matrix_world.to_3x3() @ norm_l).normalized()
    if fallback_dir.length > 1e-5 and w_nrm.dot(fallback_dir) < 0.0:
        w_nrm = -w_nrm
    return w_loc + w_nrm * offset_m, w_nrm


def _back_y_on_jacket(jacket: Any, sp3_w: Vector, x_off: float, z_off: float) -> float:
    """Raycast from behind the skydiver (`+Y -> -Y`) onto `jacket` back to hug exact spinal/shoulder contour."""
    if jacket is None or jacket.type != "MESH":
        return 0.145
    p_start = sp3_w + Vector((x_off, 0.55, z_off))
    p_end = sp3_w + Vector((x_off, -0.05, z_off))
    inv = jacket.matrix_world.inverted()
    o_l = inv @ p_start
    d_l = ((inv @ p_end) - o_l).normalized()
    hit, loc_l, _, _ = jacket.ray_cast(o_l, d_l, distance=0.70)
    if hit:
        w_hit = jacket.matrix_world @ loc_l
        return max(0.08, (w_hit.y - sp3_w.y))
    return 0.145


def _load_bold_font() -> Any | None:
    for p in (EP_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception:
                continue
    return None


def build_contoured_container_rig(
    col: Any, mats: dict[str, Any], pack_r: Any, jacket: Any, sp3_w: Vector,
) -> dict[str, Any]:
    """Build sleek, low-profile contoured UPT-style skydiving container rig hugging exact back contour + GOYAL S MO patch."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    # Sculpted 3D teardrop/wedge skydiving container (nu=18 across width, nv=22 along torso height)
    nu, nv = 18, 22
    half_w, z_lo, z_hi = 0.158, -0.045, 0.415
    front_grid: list[list[Any]] = []
    back_grid: list[list[Any]] = []
    top_flap_center_y = 0.255

    for iv in range(nv + 1):
        v = iv / float(nv)  # 0=bottom lumbar BOC, 1=top shoulder yoke
        z = z_lo + (z_hi - z_lo) * v
        # Sleek athletic taper: narrower at top shoulder yoke & rounded lower main tray
        w_env = 0.72 + 0.28 * math.sin(math.pi * (0.14 + 0.76 * v))
        # Aerodynamic thickness profile: thin at shoulders/bottom, smooth full volume in reserve+main bays
        thick_v = 0.030 + 0.106 * (max(0.0, math.sin(math.pi * (0.08 + 0.84 * v))) ** 0.78)
        f_row, b_row = [], []
        for iu in range(nu + 1):
            u = -1.0 + 2.0 * (iu / float(nu))  # -1..+1
            x = half_w * w_env * u
            y_skin = _back_y_on_jacket(jacket, sp3_w, x, z)
            y_inner = y_skin + 0.0068  # snug 5mm clearance outside solidified jacket (ZERO floating gap, ZERO BVH clip!)
            edge_round = max(0.0, 1.0 - (u * u) ** 1.65) ** 0.52
            # Subtle central reserve/main division groove around v=0.48
            seam_dip = -0.0065 * math.exp(-((v - 0.48) / 0.045) ** 2)
            y_outer = y_inner + 0.018 + (thick_v + seam_dip) * edge_round
            if iu == nu // 2 and abs(v - 0.70) < 0.04:
                top_flap_center_y = y_outer
            f_row.append(bm.verts.new((x, y_inner, z)))
            b_row.append(bm.verts.new((x, y_outer, z)))
        front_grid.append(f_row)
        back_grid.append(b_row)

    # Material indices: 0=navy cordura, 1=orange piping accent, 2=dark spandex BOC/trim
    for iv in range(nv):
        v_mid = (iv + 0.5) / float(nv)
        for iu in range(nu):
            u_mid = abs(-1.0 + 2.0 * ((iu + 0.5) / float(nu)))
            m_idx = 1 if (0.74 <= u_mid <= 0.86 and 0.14 <= v_mid <= 0.86) else (2 if v_mid < 0.14 else 0)
            bm.faces.new((back_grid[iv][iu], back_grid[iv][iu + 1], back_grid[iv + 1][iu + 1], back_grid[iv + 1][iu])).material_index = m_idx
            bm.faces.new((front_grid[iv][iu], front_grid[iv + 1][iu], front_grid[iv + 1][iu + 1], front_grid[iv][iu + 1])).material_index = 2
    # Stitch side walls, top yoke, and bottom BOC cap watertight
    for iv in range(nv):
        bm.faces.new((front_grid[iv][0], back_grid[iv][0], back_grid[iv + 1][0], front_grid[iv + 1][0])).material_index = 0
        bm.faces.new((back_grid[iv][nu], front_grid[iv][nu], front_grid[iv + 1][nu], back_grid[iv + 1][nu])).material_index = 0
    for iu in range(nu):
        bm.faces.new((front_grid[0][iu], front_grid[0][iu + 1], back_grid[0][iu + 1], back_grid[0][iu])).material_index = 2
        bm.faces.new((back_grid[nv][iu], back_grid[nv][iu + 1], front_grid[nv][iu + 1], front_grid[nv][iu])).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    container = _make_mesh(
        col, "Hero_Parachute_Container", bm,
        [mats.get("container_cordura_navy"), mats.get("container_cordura_orange"), mats.get("container_spandex_dark")],
        pack_r, smooth=True,
    )
    sub = container.modifiers.new("RigSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1

    # Recessed brushed-steel main closing grommet on lower main bay center (v~0.30)
    z_pin = z_lo + (z_hi - z_lo) * 0.30
    y_pin = _back_y_on_jacket(jacket, sp3_w, 0.0, z_pin) + 0.136
    bm_g = bmesh.new()
    segs = 24
    r_in, r_out, t_g = 0.008, 0.015, 0.004
    for s in range(segs):
        a0, a1 = 2.0 * math.pi * s / segs, 2.0 * math.pi * ((s + 1) % segs) / segs
        v0 = bm_g.verts.new((r_in * math.cos(a0), y_pin, z_pin + r_in * math.sin(a0)))
        v1 = bm_g.verts.new((r_out * math.cos(a0), y_pin, z_pin + r_out * math.sin(a0)))
        v2 = bm_g.verts.new((r_out * math.cos(a1), y_pin, z_pin + r_out * math.sin(a1)))
        v3 = bm_g.verts.new((r_in * math.cos(a1), y_pin, z_pin + r_in * math.sin(a1)))
        v0b = bm_g.verts.new((r_in * math.cos(a0), y_pin + t_g, z_pin + r_in * math.sin(a0)))
        v1b = bm_g.verts.new((r_out * math.cos(a0), y_pin + t_g, z_pin + r_out * math.sin(a0)))
        v2b = bm_g.verts.new((r_out * math.cos(a1), y_pin + t_g, z_pin + r_out * math.sin(a1)))
        v3b = bm_g.verts.new((r_in * math.cos(a1), y_pin + t_g, z_pin + r_in * math.sin(a1)))
        bm_g.faces.new((v0b, v1b, v2b, v3b))
        bm_g.faces.new((v1, v1b, v2b, v2))
        bm_g.faces.new((v0b, v0, v3, v3b))
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    pin_grommet = _make_mesh(col, "Hero_Container_PinGrommet", bm_g, [mats.get("hardware_3ring_steel")], pack_r, smooth=True)

    # Sleek surface-conformed curved woven `GOYAL S MO` patch hugging container top reserve flap (ZERO protruding vertical tab!)
    z_patch = z_lo + (z_hi - z_lo) * 0.68
    patch_r = bpy.data.objects.new("Hero_PackBrandPatch_Root", None)
    patch_r.empty_display_type, patch_r.empty_display_size = "PLAIN_AXES", 0.04
    _link(col, patch_r, pack_r)
    patch_r.location = Vector((0.0, 0.0, 0.0))

    def _cont_outer_y(px: float, pz: float) -> float:
        vv = C.clamp((pz - z_lo) / (z_hi - z_lo), 0.0, 1.0)
        w_e = 0.72 + 0.28 * math.sin(math.pi * (0.14 + 0.76 * vv))
        uu = C.clamp(px / max(1e-4, half_w * w_e), -0.96, 0.96)
        th_v = 0.030 + 0.106 * (max(0.0, math.sin(math.pi * (0.08 + 0.84 * vv))) ** 0.78)
        y_sk = _back_y_on_jacket(jacket, sp3_w, px, pz)
        e_rd = max(0.0, 1.0 - (uu * uu) ** 1.65) ** 0.52
        return y_sk + 0.0248 + th_v * e_rd

    bm_p = bmesh.new()
    pw, ph, pnx, pnz = 0.140, 0.038, 12, 4
    p_grid = [
        [bm_p.verts.new((
            -0.5 * pw + pw * ix / pnx,
            _cont_outer_y(-0.5 * pw + pw * ix / pnx, z_patch - 0.5 * ph + ph * iz / pnz) + 0.0020,
            z_patch - 0.5 * ph + ph * iz / pnz,
        )) for iz in range(pnz + 1)] for ix in range(pnx + 1)
    ]
    for ix in range(pnx):
        for iz in range(pnz):
            f = bm_p.faces.new((p_grid[ix][iz], p_grid[ix + 1][iz], p_grid[ix + 1][iz + 1], p_grid[ix][iz + 1]))
            f.material_index = 0 if (ix == 0 or ix == pnx - 1 or iz == 0 or iz == pnz - 1) else 1
    bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))
    patch_mesh = _make_mesh(col, "Hero_PackBrandPatch_Curved", bm_p, [mats.get("stencil_patch_border"), mats.get("stencil_patch_backing")], patch_r, smooth=True)
    psol = patch_mesh.modifiers.new("Solidify", "SOLIDIFY")
    psol.thickness, psol.offset = 0.0016, 1.0

    cv = bpy.data.curves.new("Hero_PackBrandPatch_TxtCurve", type="FONT")
    bold_f = _load_bold_font()
    if bold_f is not None:
        cv.font = bold_f
    cv.body = C.BRAND_MARK
    cv.align_x, cv.align_y, cv.size, cv.extrude, cv.bevel_depth = "CENTER", "CENTER", 0.019, 0.0007, 0.0002
    if mats.get("stencil_brand_patch") is not None:
        cv.materials.append(mats["stencil_brand_patch"])
    to = bpy.data.objects.new("Hero_PackBrandPatch_Text", cv)
    to.location = Vector((0.0, _cont_outer_y(0.0, z_patch) + 0.0034, z_patch))
    to.rotation_euler = Euler((math.radians(-90.0), math.radians(180.0), 0.0), "XYZ")
    to.visible_shadow = False
    _link(col, to, patch_r)

    return {
        "container_meshes": [container, pin_grommet],
        "brand_pack": patch_r,
        "pin_local_offset": (0.0, y_pin + 0.008, z_pin),
    }


def _add_snapped_ribbon(bm: Any, pts_nrms: list[tuple[Vector, Vector]], half_w: float, half_t: float, closed: bool = False) -> None:
    """Build a smooth 3D webbing ribbon whose inner face conforms directly to sampled surface normals."""
    rings = []
    n = len(pts_nrms)
    for i, (p, nrm) in enumerate(pts_nrms):
        p_prev = pts_nrms[(i - 1) % n][0] if closed else pts_nrms[max(0, i - 1)][0]
        p_next = pts_nrms[(i + 1) % n][0] if closed else pts_nrms[min(n - 1, i + 1)][0]
        tang = (p_next - p_prev)
        tang = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        nn = (nrm - tang * nrm.dot(tang))
        nn = nn.normalized() if nn.length > 1e-5 else tang.cross(Vector((1.0, 0.0, 0.0))).normalized()
        w_v = nn.cross(tang).normalized() * half_w
        t_v = nn * half_t
        rings.append((bm.verts.new(p - w_v - t_v), bm.verts.new(p + w_v - t_v), bm.verts.new(p + w_v + t_v), bm.verts.new(p - w_v + t_v)))
    pairs = list(zip(rings, rings[1:] + [rings[0]])) if closed else list(zip(rings[:-1], rings[1:]))
    for r0, r1 in pairs:
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    if not closed:
        bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))


def build_snug_harness_and_legstraps(
    col: Any, mats: dict[str, Any], rig: Any, jacket: Any, pants: Any,
    parent_to_bone_fn: Any, bone_world_pos_fn: Any,
) -> dict[str, Any]:
    """Build surface-snapped shoulder MLW, non-clipping lateral straps, taut flat thigh leg-straps & inner collar liner."""
    bpy.context.view_layer.update()
    sp3 = bone_world_pos_fn(rig, "spine03")
    bm_h = bmesh.new()
    surf_off = 0.0052
    chest_mat = mats.get("harness_chest_webbing") or mats.get("harness_webbing")

    # 1. Left & Right MLW + dense non-clipping lateral rib straps (13 pts + generous side clearance -> ZERO side-torso hole in 0096!)
    for sgn in (-1.0, 1.0):
        x = sgn * 0.110
        raw_mlw = [
            (sp3 + Vector((x, -0.22, 0.145)), Vector((0.0, -1.0, 0.0))), (sp3 + Vector((x, -0.23, 0.185)), Vector((0.0, -1.0, 0.0))),
            (sp3 + Vector((x, -0.23, 0.225)), Vector((0.0, -1.0, 0.05))), (sp3 + Vector((x, -0.22, 0.265)), Vector((0.0, -1.0, 0.15))),
            (sp3 + Vector((x, -0.19, 0.305)), Vector((0.0, -0.88, 0.42))), (sp3 + Vector((x, -0.15, 0.345)), Vector((0.0, -0.72, 0.68))),
            (sp3 + Vector((x, -0.09, 0.390)), Vector((0.0, -0.35, 0.94))), (sp3 + Vector((x, -0.02, 0.418)), Vector((0.0, -0.05, 1.0))),
            (sp3 + Vector((x,  0.05, 0.410)), Vector((0.0,  0.38, 0.92))), (sp3 + Vector((x,  0.11, 0.375)), Vector((0.0,  0.72, 0.68))),
            (sp3 + Vector((x,  0.15, 0.335)), Vector((0.0,  0.90, 0.42))),
        ]
        _add_snapped_ribbon(bm_h, [_snap_to_mesh(jacket, pt, surf_off, d) for pt, d in raw_mlw], 0.020, 0.0024)

        snapped_lat: list[tuple[Vector, Vector]] = []
        for k in range(13):
            th = -0.5 * math.pi + math.pi * (k / 12.0)  # -90deg (front) -> 0deg (side) -> +90deg (back)
            dx, dy = sgn * (0.110 + 0.088 * math.cos(th)), 0.185 * math.sin(th)
            fdir = Vector((sgn * max(0.15, math.cos(th)), math.sin(th), 0.0)).normalized()
            side_lift = surf_off + 0.0046 * max(0.0, math.cos(th))
            snapped_lat.append(_snap_to_mesh(jacket, sp3 + Vector((dx, dy - 0.02, 0.152)), side_lift, fdir))
        _add_snapped_ribbon(bm_h, snapped_lat, 0.016, 0.0024)

    # 2. Snug horizontal Chest Strap connecting Left & Right MLW cleanly across upper sternum
    raw_chest = [(sp3 + Vector((cx, -0.24, 0.220)), Vector((0.0, -1.0, 0.0))) for cx in (-0.110, -0.074, -0.037, 0.0, 0.037, 0.074, 0.110)]
    snapped_chest = [_snap_to_mesh(jacket, pt, surf_off + 0.0018, d) for pt, d in raw_chest]
    _add_snapped_ribbon(bm_h, snapped_chest, 0.018, 0.0026)
    bmesh.ops.recalc_face_normals(bm_h, faces=list(bm_h.faces))
    bmesh.ops.bevel(bm_h, geom=list(bm_h.edges), offset=0.0009, segments=2, affect="EDGES")
    harness = _make_mesh(col, "Hero_Harness_Webbing", bm_h, [chest_mat], None, smooth=True)
    parent_to_bone_fn(harness, rig, "spine03")

    # 3. Snug dark inner thermal collar/chest liner sealing hollow jacket neck gap (kills green farmland peek-through in 0366!)
    bm_nl = bmesh.new()
    for v in bmesh.ops.create_icosphere(bm_nl, subdivisions=2, radius=1.0)["verts"]:
        p = v.co
        taper = C.lerp(1.0, 0.56, C.smoothstep(-0.3, 1.0, p.z))
        v.co = sp3 + Vector((p.x * 0.102 * taper, -0.022 + p.y * 0.064 * taper, 0.285 + p.z * 0.145))
    bmesh.ops.recalc_face_normals(bm_nl, faces=list(bm_nl.faces))
    liner = _make_mesh(col, "Hero_Jumpsuit_CollarLiner", bm_nl, [mats.get("container_spandex_dark") or chest_mat], None, smooth=True)
    parent_to_bone_fn(liner, rig, "spine03")

    # 4. Taut, flattened Upper-Thigh Leg Straps via inward raycast + Laplacian radial smoothing (ZERO wavy lumpy rubber loop!)
    leg_straps: list[Any] = []
    inv_p = pants.matrix_world.inverted() if (pants is not None and pants.type == "MESH") else None
    for side in ("L", "R"):
        b_name = f"upperleg01.{side}"
        h_pt, t_pt = bone_world_pos_fn(rig, b_name, tail=False), bone_world_pos_fn(rig, b_name, tail=True)
        axis = (t_pt - h_pt).normalized()
        ctr = h_pt + axis * 0.145
        v_ax = axis.cross(Vector((1.0, 0.0, 0.0))).normalized()
        u_ax = v_ax.cross(axis).normalized()
        n_ring = 28
        dirs = [(math.cos(2.0 * math.pi * k / n_ring) * u_ax + math.sin(2.0 * math.pi * k / n_ring) * v_ax).normalized() for k in range(n_ring)]
        r_raw: list[float] = []
        for rd in dirs:
            r_hit = 0.092
            if inv_p is not None:
                o_l = inv_p @ (ctr + rd * 0.24)
                d_l = ((inv_p @ ctr) - o_l).normalized()
                hit, loc_l, _, _ = pants.ray_cast(o_l, d_l, distance=0.22)
                if hit:
                    r_hit = C.clamp(((pants.matrix_world @ loc_l) - ctr).dot(rd), 0.068, 0.124)
            r_raw.append(r_hit)
        r_sm = list(r_raw)
        for _ in range(7):
            r_sm = [0.25 * r_sm[(k - 1) % n_ring] + 0.50 * r_sm[k] + 0.25 * r_sm[(k + 1) % n_ring] for k in range(n_ring)]
        ring_pts = [(ctr + dirs[k] * (max(r_sm[k], r_raw[k] + 0.0014) + 0.0028), dirs[k]) for k in range(n_ring)]
        bm_l = bmesh.new()
        _add_snapped_ribbon(bm_l, ring_pts, 0.020, 0.0021, closed=True)
        bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces))
        bmesh.ops.bevel(bm_l, geom=list(bm_l.edges), offset=0.0007, segments=2, affect="EDGES")
        ls = _make_mesh(col, f"Hero_Harness_LegStrap_{side}", bm_l, [chest_mat], None, smooth=True)
        parent_to_bone_fn(ls, rig, b_name)
        leg_straps.append(ls)

    chest_buckle_pos = snapped_chest[len(snapped_chest) // 2][0]
    waist_buckle_pos, _ = _snap_to_mesh(jacket, sp3 + Vector((-0.140, -0.18, 0.085)), surf_off + 0.005, Vector((-0.4, -0.9, 0.0)))
    shackle_l_pos, _ = _snap_to_mesh(jacket, sp3 + Vector(( 0.112, -0.095, 0.395)), surf_off + 0.003, Vector((0.0, -0.5, 0.86)))
    shackle_r_pos, _ = _snap_to_mesh(jacket, sp3 + Vector((-0.112, -0.095, 0.395)), surf_off + 0.003, Vector((0.0, -0.5, 0.86)))
    return {
        "harness": harness, "leg_straps": leg_straps, "chest_buckle_pos": chest_buckle_pos,
        "waist_buckle_pos": waist_buckle_pos, "shackle_l_pos": shackle_l_pos, "shackle_r_pos": shackle_r_pos,
    }
