"""hero_fused_lump.py — Authentic Gallipoli Cold-Welded 9mm Bullets: Rifled Cylindrical Bases & Jagged Ripped Shards (<= 225 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import collide_contract as C  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_hammered_lead_core(col: Any, mats: dict[str, Any], parent: Any, r_lead: float, t_half: float) -> Any:
    """Thick, blunted hammered metallic-lead mushroom flange with asymmetric Gallipoli shear & recessed rear bases."""
    bm = bmesh.new()
    n_seg, n_rings = 96, 36
    r_base_in = C.BULLET_RADIUS * 0.79
    rings: list[list[Any]] = []

    for ir in range(n_rings + 1):
        t = ir / float(n_rings)  # 0 = -X rear base pole, 0.5 = equator rim, 1 = +X rear base pole
        theta = (t - 0.5) * math.pi
        sin_t = math.sin(theta)
        sign_s = -1.0 if sin_t < 0.0 else 1.0
        r_norm = C.clamp(math.cos(theta), 0.0, 1.0)
        eq_band = math.exp(-(((t - 0.5) / 0.11) ** 2))
        # Authentic Gallipoli asymmetric off-axis impact shear (Y/Z shift, keeping +X contact plane strictly level!)
        dy_off = 0.00210 * sin_t
        dz_off = -0.00145 * sin_t

        row = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            lobe = C.pancake_rim_lobe(ang + 0.22 * sin_t)
            flow_ridge = 0.00068 * math.cos(15.0 * ang + 2.6 * r_norm + 0.7 * sign_s) * (r_norm ** 1.2)
            fold = 0.00084 * math.sin(6.0 * ang - 3.2 * r_norm + 0.9 * sign_s) * (r_norm ** 1.1)
            rim_flash = eq_band * 0.00155 * (0.64 + 0.36 * math.sin(7.0 * ang + 0.5))
            rad = max(0.00030, r_lead * r_norm * lobe + rim_flash)

            if rad <= r_base_in and abs(sin_t) > 0.5:
                u_b = C.clamp(rad / max(1e-5, r_base_in), 0.0, 1.0)
                # Slightly prouder -X upper bullet base recess vs level +X tray-contact base recess
                base_extra = 0.0019 if sign_s < 0.0 else 0.0
                x_mag = t_half + 0.00110 + base_extra + 0.00045 * (u_b * u_b)
                xv = sign_s * x_mag
            else:
                x_mag = C.pancake_half_x(r_norm, t_half) + (fold + flow_ridge) * (0.35 + 0.65 * r_norm)
                if sign_s > 0.0:
                    x_mag = min(x_mag, C.LUMP_BASE_EXTENT - 0.00105)
                xv = (fold * 0.25) if abs(sin_t) < 1e-6 else (sign_s * max(0.0001, x_mag))

            row.append(bm.verts.new((xv, math.cos(ang) * rad + dy_off, math.sin(ang) * rad + dz_off)))
        rings.append(row)

    for ir in range(n_rings):
        r0, r1 = rings[ir], rings[ir + 1]
        t_mid = (ir + 0.5) / float(n_rings)
        r_mid = r_lead * math.cos((t_mid - 0.5) * math.pi)
        is_base = (r_mid <= r_base_in * 1.02) and (t_mid < 0.22 or t_mid > 0.78)
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 1 if is_base else 0
            f.smooth = not is_base

    return _finish_mesh("Hero_Fused_Lump", bm, (mats["fused_lead"], mats["fused_lead_base"]), col, parent)


def _add_copper_base_and_torn_shards(
    bm: Any, sign_x: float, phase: float, strip_specs: tuple[tuple[float, float, float], ...],
    r_lead: float, t_half: float, wall_half: float,
) -> None:
    """Recognizable cylindrical rifled 9mm rear copper cup + 4-5 wildly irregular jagged ripped copper shards."""
    r_b = C.BULLET_RADIUS
    # Keep +X tray-contact ring strictly level at LUMP_BASE_EXTENT; let -X upper cup protrude slightly prouder with subtle tilt!
    x_rim = (C.LUMP_BASE_EXTENT - wall_half) if sign_x > 0.0 else (C.LUMP_BASE_EXTENT + 0.0020 - wall_half)
    dy_off = 0.00210 * sign_x
    dz_off = -0.00145 * sign_x
    tilt_y = 0.0 if sign_x > 0.0 else 0.062  # ~3.5deg Gallipoli asymmetric tilt on upper -X bullet ONLY!

    # 1. Deeper cylindrical 9mm copper jacket base cup with 6 helical rifling land-and-groove scores
    n_cseg = 72
    cup_prof = (
        (r_b * 0.76, x_rim - 0.00105, 0.0),
        (r_b * 0.86, x_rim - 0.00018, 0.0),
        (r_b * 0.94, x_rim, 0.0),
        (r_b * 1.00, x_rim - 0.00028, 0.4),
        (r_b * 1.00, x_rim - 0.00185, 1.0),
        (r_b * 1.01, x_rim - 0.00345, 1.0),
        (r_b * 1.06, x_rim - 0.00465, 0.5),
    )
    cup_rings: list[list[Any]] = []
    for rad, xv_mag, rifle_w in cup_prof:
        row = []
        for s in range(n_cseg):
            ang = 2.0 * math.pi * s / n_cseg
            # Subtle 6-groove helical rifling engraving indentations along cylindrical 9mm jacket wall
            rifle = 1.0 - 0.016 * rifle_w * (0.5 + 0.5 * math.sin(6.0 * ang + 0.25 * (x_rim - xv_mag) * 180.0))
            fl = 1.0 + (0.020 * math.sin(3.0 * ang + phase) if xv_mag < x_rim - 0.0036 else 0.0)
            r_eff = rad * rifle * fl
            yv, zv = math.cos(ang) * r_eff, math.sin(ang) * r_eff
            x_tilt = tilt_y * yv if sign_x < 0.0 else 0.0
            xv = sign_x * xv_mag + x_tilt
            row.append(bm.verts.new((xv, yv + dy_off, zv + dz_off)))
        cup_rings.append(row)
    for ir in range(len(cup_rings) - 1):
        r0, r1 = cup_rings[ir], cup_rings[ir + 1]
        for s in range(n_cseg):
            sn = (s + 1) % n_cseg
            vf = (r0[s], r0[sn], r1[sn], r1[s]) if sign_x > 0 else (r0[sn], r0[s], r1[s], r1[sn])
            f = bm.faces.new(vf)
            f.material_index, f.smooth = 0, True

    # 2. 4-5 highly irregular, jagged, razor-thin ripped copper strips/shards (ZERO symmetrical flower petals!)
    tot_w = sum(sp[0] for sp in strip_specs)
    acc = phase
    n_sub, n_u = 10, 12
    for pk, (w_span, r_ratio, gap_k) in enumerate(strip_specs):
        span = 2.0 * math.pi * (w_span / tot_w)
        a0_base, a1_base = acc, acc + span
        a_mid = 0.5 * (a0_base + a1_base)
        acc = a1_base
        curl_k = 0.0018 + 0.0020 * (0.5 + 0.5 * math.sin(2.9 * pk + phase))

        grid: list[list[Any]] = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            row = []
            for isub in range(n_sub + 1):
                sv = isub / float(n_sub)
                # Aggressive asymmetric split widening into dark lead gaps between jagged torn copper strips
                taper = 1.0 - gap_k * (u ** 1.05)
                skew = 0.08 * math.sin(1.7 * pk + 0.4) * u
                ang = a_mid + ((sv - 0.5) * taper + skew) * span
                # Sharp ragged sawtooth torn edge contour (ZERO plump rounded cookie petals!)
                saw = 0.12 * math.sin(5.0 * math.pi * sv + pk * 2.1) - 0.08 * abs(2.0 * sv - 1.0)
                tip_jag = max(0.72, 1.0 + saw * (u ** 0.9))
                lobe = C.pancake_rim_lobe(ang + 0.22 * sign_x)
                r_start = r_b * 1.06 * (1.0 + 0.020 * math.sin(3.0 * ang + phase))
                r_target = min(r_lead * 0.90 * lobe, max(r_b * 1.15, r_lead * r_ratio * tip_jag * lobe))

                if u <= 0.76:
                    uu = u / 0.76
                    rad = C.lerp(r_start, r_target, uu ** 0.85)
                    r_norm = C.clamp(rad / max(1e-5, r_lead * lobe), 0.0, 0.94)
                    x_surf = C.pancake_half_x(r_norm, t_half) + 0.00055 + 0.00080 * ((1.0 - uu) ** 1.3)
                else:
                    uu = (u - 0.76) / 0.24  # Sharp curled-back ripped copper lip
                    rad = r_target - 0.0011 * (1.0 - math.cos(0.5 * math.pi * uu))
                    r_norm = C.clamp(rad / max(1e-5, r_lead * lobe), 0.0, 0.94)
                    x_surf = C.pancake_half_x(r_norm, t_half) + 0.00055 + curl_k * math.sin(0.5 * math.pi * uu)

                crease = 0.00055 * math.sin(4.0 * math.pi * sv + pk * 1.3) * (u ** 1.1)
                x_cap = (x_rim - 0.00040) if sign_x > 0.0 else (x_rim - 0.00025)
                xv_mag = min(x_cap, max(0.0010, x_surf + crease))
                yv, zv = math.cos(ang) * rad, math.sin(ang) * rad
                x_tilt = tilt_y * yv * (1.0 - 0.65 * u) if sign_x < 0.0 else 0.0
                row.append(bm.verts.new((sign_x * xv_mag + x_tilt, yv + dy_off, zv + dz_off)))
            grid.append(row)

        for iu in range(n_u):
            for isub in range(n_sub):
                v00, v01 = grid[iu][isub], grid[iu][isub + 1]
                v11, v10 = grid[iu + 1][isub + 1], grid[iu + 1][isub]
                vf = (v00, v01, v11, v10) if sign_x > 0 else (v01, v00, v10, v11)
                f = bm.faces.new(vf)
                f.material_index, f.smooth = 0, True


def build_sculpted_fused_lump(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Authentic Gallipoli fused 9mm bullets: rifled cylindrical rear cups + 4-5 irregular jagged torn copper shards."""
    r_lead = C.PANCAKE_RADIUS * 0.96
    t_half = C.PANCAKE_HALF_T * 0.94
    wall_t = 0.00044  # Razor-thin 0.44mm ripped copper jacket wall

    lead_lump = _build_hammered_lead_core(col, mats, parent, r_lead, t_half)

    bm_c = bmesh.new()
    # (angular_weight, r_lead_ratio, gap_taper): short peeled-back stubs (1.15*R) mixed with 1-2 jagged long torn tongues!
    specs_neg = ((0.68, 0.46, 0.38), (1.38, 0.86, 0.30), (0.62, 0.52, 0.42), (1.26, 0.78, 0.34), (0.86, 0.48, 0.40))
    specs_pos = ((0.76, 0.48, 0.36), (1.42, 0.84, 0.32), (0.66, 0.54, 0.42), (1.22, 0.74, 0.35))
    _add_copper_base_and_torn_shards(bm_c, -1.0, 0.38, specs_neg, r_lead, t_half, wall_t * 0.5)
    _add_copper_base_and_torn_shards(bm_c, +1.0, 1.92, specs_pos, r_lead, t_half, wall_t * 0.5)

    cuffs_obj = _finish_mesh("Hero_Fused_Copper_Cuffs", bm_c, (mats["fused_copper"],), col, parent)
    sol = cuffs_obj.modifiers.new("CuffWall", "SOLIDIFY")
    sol.thickness = wall_t
    sol.offset = 0.0
    sol.use_even_offset = False
    return lead_lump, cuffs_obj
