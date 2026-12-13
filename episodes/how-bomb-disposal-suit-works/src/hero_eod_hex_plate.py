"""hero_eod_hex_plate.py — Real Shattered/Cratered Boron-Carbide Hex Strike Plate, Hairline Spiderweb Cracks & Flying Chips (<= 195 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA


def _add_beveled_hex_tile(bm: Any, mat_m: Matrix, radius: float, depth: float) -> None:
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius, radius2=radius, depth=depth, matrix=mat_m)
    bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.00068, segments=2, affect="EDGES", clamp_overlap=True)


def _add_backing_with_crater_hole(bm: Any, z_ctr: float, hy_hit: float, hz_hit: float, hole_r: float) -> None:
    """Thin ceramic backing sub-plate with a real jagged circular crater cutout exposing underlying scorched Kevlar."""
    nu, nv = 20, 18
    bmesh.ops.create_grid(bm, x_segments=nu, y_segments=nv, size=1.0)
    for v in bm.verts:
        v.co = Vector((0.0190, v.co.x * 0.085, z_ctr + v.co.y * 0.073))
    del_f = []
    for f in bm.faces:
        c = f.calc_center_median()
        dy, dz = c.y - hy_hit, c.z - hz_hit
        ang = math.atan2(dz, dy)
        r_j = hole_r * (1.0 + 0.22 * math.sin(ang * 5.0 + 0.7) + 0.14 * math.cos(ang * 8.0))
        if math.hypot(dy, dz) < r_j:
            del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context="FACES")
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0020)


def _add_crater_rim_shards(
    bm: Any, cy: float, cz: float, hy_hit: float, hz_hit: float, r_hex: float, dist: float, seed: int, aftermath: bool = False,
) -> None:
    """Displaced, steeply tilted jagged ceramic hex fragments bursting outward along surface normal around real crater."""
    n_w = 4
    span = 360.0 / n_w
    dy_h, dz_h = cy - hy_hit, cz - hz_hit
    rad_ang = math.atan2(dz_h, dy_h)
    for w_i in range(n_w):
        if aftermath and ((w_i + seed) % 3 == 0):
            continue
        a0 = math.radians(w_i * span + (seed * 29) % 32)
        a1 = a0 + math.radians(span - 16.0)
        am = 0.5 * (a0 + a1)
        # Inner crater-facing shards burst outward more steeply along +X; outer rim shards crack & tilt upward!
        inner_bias = 1.0 if math.cos(am - rad_ang) < 0.0 else 0.45
        if dist < 0.028 and inner_bias > 0.7:
            # Physically remove innermost center fragments so dark crater & scorched golden Kevlar shine cleanly!
            continue
        r_w = r_hex * (0.76 if dist < 0.032 else 0.88)
        out_s = (0.0046 if dist < 0.034 else 0.0024) * (0.85 if aftermath else 1.25)
        tilt_mag = math.radians((32.0 if dist < 0.034 else 18.0) * inner_bias + (w_i - 1.5) * 6.0)
        tilt_y = math.cos(rad_ang) * tilt_mag
        tilt_z = math.sin(rad_ang) * tilt_mag
        push_x = (0.0228 if aftermath else 0.0258) + (0.0065 if (not aftermath and dist < 0.034) else 0.0018) * inner_bias
        m_s = Matrix.Translation((push_x, cy + out_s * math.cos(am), cz + out_s * math.sin(am))) @ Euler((0.0, tilt_z, -tilt_y), "XYZ").to_matrix().to_4x4()
        p_f = [bm.verts.new(m_s @ Vector((0.0028, y, z))) for y, z in ((0.0, 0.0), (r_w * math.cos(a0), r_w * math.sin(a0)), (r_w * math.cos(a1), r_w * math.sin(a1)))]
        p_b = [bm.verts.new(m_s @ Vector((-0.0028, y, z))) for y, z in ((0.0, 0.0), (r_w * math.cos(a0), r_w * math.sin(a0)), (r_w * math.cos(a1), r_w * math.sin(a1)))]
        bm.faces.new((p_f[0], p_f[1], p_f[2])).material_index = 0
        bm.faces.new((p_b[0], p_b[2], p_b[1])).material_index = 0
        for k in range(3):
            nk = (k + 1) % 3
            bm.faces.new((p_f[k], p_b[k], p_b[nk], p_f[nk])).material_index = 1 if (k == 0 or dist < 0.034) else 0


def build_hex_ceramic_strike_plate(col: Any, plate_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Intact 3D B4C hex array (0054), real cratered shatter + hairline cracks (0876) & battle-damaged crater (1812)."""
    f_hit, hy_hit, hz_hit, z_ctr = C.EV["chest_plate_deflect"], -0.010, -0.008, -0.028
    bm_outer, bm_center_intact, bm_shat, bm_crk, bm_after = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Backing sub-plates: intact pre-hit backing in bm_center_intact, crater-holed backing in bm_outer & bm_after!
    _add_backing_with_crater_hole(bm_outer, z_ctr, hy_hit, hz_hit, hole_r=0.031)
    _add_backing_with_crater_hole(bm_after, z_ctr, hy_hit, hz_hit, hole_r=0.034)
    bmesh.ops.create_cone(bm_center_intact, cap_ends=True, segments=24, radius1=0.034, radius2=0.034, depth=0.0022, matrix=Matrix.Translation((0.0189, hy_hit, hz_hit)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))

    r_hex = 0.0156
    dx_y, dx_z = 1.54 * r_hex, math.sqrt(3.0) * 0.515 * r_hex
    for row in range(-6, 7):
        for col_i in range(-6, 7):
            cy, cz = col_i * dx_y, z_ctr + row * dx_z * 2.0 + (dx_z if (col_i % 2) else 0.0)
            if abs(cy) > 0.081 or cz < -0.097 or cz > 0.041:
                continue
            dist = math.hypot(cy - hy_hit, cz - hz_hit)
            m_flat = Matrix.Translation((0.0224, cy, cz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
            if dist > 0.044:
                _add_beveled_hex_tile(bm_outer, m_flat, r_hex * 0.94, 0.0052)
                _add_beveled_hex_tile(bm_after, m_flat, r_hex * 0.94, 0.0052)
            elif dist >= 0.024:
                # Crater rim ring: intact before hit, tilted/cracked shattered fragments on hit & aftermath!
                _add_beveled_hex_tile(bm_center_intact, m_flat, r_hex * 0.94, 0.0052)
                _add_crater_rim_shards(bm_shat, cy, cz, hy_hit, hz_hit, r_hex, dist, row * 17 + col_i * 31, aftermath=False)
                _add_crater_rim_shards(bm_after, cy, cz, hy_hit, hz_hit, r_hex, dist, row * 19 + col_i * 23, aftermath=True)
            else:
                # Innermost 3-4 center hex tiles: intact before hit -> PHYSICALLY REMOVED on hit & aftermath to form real deep crater!
                _add_beveled_hex_tile(bm_center_intact, m_flat, r_hex * 0.94, 0.0052)

    for b in (bm_outer, bm_center_intact, bm_shat, bm_after):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    hex_plate = BV.mesh_from_bm(col, "EOD_Ceramic_Hex_StrikePlate", bm_outer, [mats["boron_ceramic"]], plate_root, smooth=False)
    hex_pre = BV.mesh_from_bm(col, "EOD_Ceramic_Hex_CenterPre", bm_center_intact, [mats["boron_ceramic"]], plate_root, smooth=False)
    hex_shat = BV.mesh_from_bm(col, "EOD_Ceramic_Hex_CenterShatter", bm_shat, [mats["boron_ceramic"], mats["ceramic_crack"]], plate_root, smooth=False)
    hex_after = BV.mesh_from_bm(col, "EOD_Ceramic_Hex_Aftermath", bm_after, [mats["boron_ceramic"], mats["scorch_char"]], plate_root, smooth=False)

    # Recessed scorched golden Kevlar aramid layer visibly exposed inside the real missing-tile crater in BOTH 0876 & 1812!
    bm_ak = bmesh.new()
    bmesh.ops.create_cube(bm_ak, size=1.0, matrix=Matrix.Translation((0.0158, 0.0, z_ctr)) @ Matrix.Diagonal((0.0022, 0.162, 0.140, 1.0)))
    after_kev = BV.mesh_from_bm(col, "EOD_Aftermath_Exposed_Kevlar", bm_ak, [mats["kevlar_weave_alt"]], plate_root, smooth=False)

    SA.keyframe_visibility(hex_plate, [(1, 514), (735, 1008)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hex_pre, [(1, 514), (735, f_hit - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hex_shat, [(f_hit, 1008)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hex_after, [(1009, 1347), (1676, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(after_kev, [(f_hit, 1347), (1676, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 14 sharp branching dark+molten-amber hairline spiderweb crack veins radiating FROM crater rim ON adjacent intact tiles (ZERO center starburst!)
    for idx in range(14):
        ang = 2.0 * math.pi * idx / 14.0 + 0.18 * math.sin(idx * 2.7)
        ca, sa = math.cos(ang), math.sin(ang)
        r_start = 0.025 + (idx % 3) * 0.003
        cr_len = 0.036 + (idx % 4) * 0.009
        for seg_k in range(4):
            u0, u1 = seg_k * 0.25, (seg_k + 1) * 0.26
            k0 = 0.0026 * (1 if idx % 2 else -1) * seg_k
            k1 = 0.0034 * (-1 if (idx + seg_k) % 2 else 1) * (seg_k + 1) * 0.55
            r0, r1 = r_start + cr_len * u0, r_start + cr_len * u1
            y0, z0 = hy_hit + r0 * ca - k0 * sa, hz_hit + r0 * sa + k0 * ca
            y1, z1 = hy_hit + r1 * ca - k1 * sa, hz_hit + r1 * sa + k1 * ca
            if abs(y1) > 0.082 or z1 < -0.097 or z1 > 0.041:
                continue
            d = Vector((0.0, y1 - y0, z1 - z0))
            if d.length > 1e-5:
                m = Matrix.Translation((0.0252, 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ d.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
                w_cr = 0.00068 * (1.0 - 0.18 * seg_k)
                bmesh.ops.create_cube(bm_crk, size=1.0, matrix=m @ Matrix.Diagonal((0.0009, w_cr, d.length, 1.0)))
    bmesh.ops.recalc_face_normals(bm_crk, faces=list(bm_crk.faces))
    hex_cracks = BV.mesh_from_bm(col, "EOD_Ceramic_Fracture_Cracks", bm_crk, [mats["ceramic_crack"]], plate_root, smooth=False, shadow=False)
    SA.keyframe_visibility(hex_cracks, [(f_hit, 1008)], total_frames=C.TOTAL_FRAMES)

    # 30 flying angular faceted ceramic shards & chips bursting cleanly outward from the crater
    chips: list[Any] = []
    for i in range(30):
        bm_c, r_sh, th_sh = bmesh.new(), 0.0046 + (i % 4) * 0.0020, 0.0026 + (i % 3) * 0.0008
        pts2 = [(r_sh * math.cos(a), r_sh * (0.60 + 0.48 * ((i + k) % 2)) * math.sin(a)) for k, a in enumerate((0.0, 1.25, 2.55, 4.10, 5.25))]
        vf, vb = [bm_c.verts.new((th_sh * 0.5, y, z)) for y, z in pts2], [bm_c.verts.new((-th_sh * 0.5, y * 0.84, z * 0.84)) for y, z in pts2]
        bm_c.faces.new(vf).material_index = 0
        bm_c.faces.new(list(reversed(vb))).material_index = 0
        for k in range(5):
            nk = (k + 1) % 5
            bm_c.faces.new((vf[k], vb[k], vb[nk], vf[nk])).material_index = 1 if (k == 0) else 0
        bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.00038, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
        ch = BV.mesh_from_bm(col, f"VFX_Ceramic_Chip_{i:02d}", bm_c, [mats["boron_ceramic"], mats["ceramic_crack"]], plate_root, smooth=False, shadow=False)
        az, el = math.radians(-76.0 + ((i * 19.0) % 152.0)), math.radians(-44.0 + ((i * 23.0) % 88.0))
        vdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).normalized()
        spd = 0.18 + (i % 6) * 0.075
        for dt in (0, 5, 16, 30, 48):
            u = dt / 48.0
            ch.location = Vector((0.028, hy_hit, hz_hit)) + vdir * (spd * (u ** 0.72)) + Vector((0.0, 0.0, -0.11 * u * u))
            ch.rotation_euler = Euler((u * 9.5 + i, u * 12.0 + i * 0.7, u * 7.2), "XYZ")
            ch.keyframe_insert("location", frame=f_hit + dt)
            ch.keyframe_insert("rotation_euler", frame=f_hit + dt)
        SA.keyframe_visibility(ch, [(f_hit, f_hit + 50)], total_frames=C.TOTAL_FRAMES)
        chips.append(ch)
    return {
        "hex_plate": hex_plate, "hex_pre": hex_pre, "hex_shat": hex_shat,
        "hex_after": hex_after, "after_kev": after_kev, "hex_cracks": hex_cracks, "hex_chips": chips,
    }


def build_battle_damage_scorch(col: Any, plate_root: Any, mats: dict[str, Any]) -> list[Any]:
    """Heavy feathered radial carbon-black blast scorching across Beat 4 battle-damaged hex ceramic plate."""
    bm_sc = bmesh.new()
    bmesh.ops.create_grid(bm_sc, x_segments=10, y_segments=10, size=1.0)
    for v in bm_sc.verts:
        v.co = Vector((0.0004, v.co.x * 0.132, v.co.y * 0.118))
    bmesh.ops.recalc_face_normals(bm_sc, faces=list(bm_sc.faces))
    scorch = BV.mesh_from_bm(col, "EOD_Chest_Carbon_Scorch", bm_sc, [mats["chest_carbon_scorch"]], plate_root, loc=(0.0268, -0.008, -0.018), shadow=False)
    SA.keyframe_visibility(scorch, [(1009, 1347), (1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [scorch]
