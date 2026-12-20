"""hero_crush.py — Coaxial Two-Shell Crushing 9mm Bullets: Crimped Base, Asymmetric Torn Copper Petals & Thick Lead Core (<= 215 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import collide_contract as C  # noqa: E402


def fmj_ogive_radius(u: float) -> float:
    """Smooth 9x19mm Parabellum FMJ radial profile (u=0 tail -> u=1 copper nose tip)."""
    u = C.clamp(u, 0.0, 1.0)
    R = C.BULLET_RADIUS
    if u <= 0.44:
        return R * (0.97 + 0.03 * C.smoothstep(0.0, 0.08, u))
    t = (u - 0.44) / 0.56
    return max(0.00035, R * ((1.0 - (t ** 1.75)) ** 0.54))


def _finish(name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any) -> Any:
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


def build_crush_copper_jacket(
    name: str, sign_x: float, phase: float, weights: tuple[float, ...], mat: Any, col: Any, parent: Any,
) -> tuple[Any, tuple[Any, Any, Any]]:
    """Thin 0.46mm split-seam copper jacket: crimped 9mm rear base, ZERO solidify spikes, irregular strips peeling OUTSIDE lead."""
    bm = bmesh.new()
    sub_p, n_body = 10, 16
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    R_lead, T_half = C.PANCAKE_RADIUS * 0.96, C.PANCAKE_HALF_T * 0.94
    x_rim_mush = C.LUMP_BASE_EXTENT - 0.00030
    tot_w = sum(weights)
    acc = phase
    # Dramatic asymmetric strip lengths (short peeled stubs vs 1-2 jagged torn tongues)
    strip_lens = (0.58, 1.06, 0.64, 0.98, 0.72)
    v_meta: list[tuple[float, int, float, float, float, float, int]] = []

    for pk, w in enumerate(weights):
        span = 2.0 * math.pi * (w / tot_w)
        a0, a1 = acc, acc + span
        a_mid = 0.5 * (a0 + a1)
        acc = a1
        grid: list[list[Any]] = []

        # Rows 0..1 form the rolled rear 9mm copper crimp base cap enclosing the recessed dark lead base!
        crimp_rows = ((R * 0.77, -L + 0.0010, 1), (R * 0.92, -L, 2))
        for r_c, x_c, tag in crimp_rows:
            row = []
            for isub in range(sub_p + 1):
                sv = isub / float(sub_p)
                ang = C.lerp(a0, a1, sv)
                row.append(bm.verts.new((sign_x * x_c, math.cos(ang) * r_c, math.sin(ang) * r_c)))
                v_meta.append((0.0, tag, ang, a_mid, sv, span, pk))
            grid.append(row)

        for iu in range(n_body + 1):
            u = iu / float(n_body)
            xv = sign_x * (-L * (1.0 - u))
            # P1 #5: Clamp minimum nose tip radius >= 0.0009m on split petals to prevent SOLIDIFY spike smears!
            rad = max(0.0009, fmj_ogive_radius(u))
            row = []
            for isub in range(sub_p + 1):
                sv = isub / float(sub_p)
                ang = C.lerp(a0, a1, sv)
                row.append(bm.verts.new((xv, math.cos(ang) * rad, math.sin(ang) * rad)))
                v_meta.append((u, 0, ang, a_mid, sv, span, pk))
            grid.append(row)

        for ir in range(len(grid) - 1):
            for isub in range(sub_p):
                v00, v01 = grid[ir][isub], grid[ir][isub + 1]
                v11, v10 = grid[ir + 1][isub + 1], grid[ir + 1][isub]
                vf = (v00, v01, v11, v10) if sign_x > 0 else (v01, v00, v10, v11)
                bm.faces.new(vf).smooth = True

    obj = _finish(name, bm, (mat,), col, parent)
    sol = obj.modifiers.new("JacketWall", "SOLIDIFY")
    # P1 #5: use_even_offset=False + outward offset=+1.0 completely eliminates f=224 motion-blur spike smears!
    sol.thickness, sol.offset, sol.use_even_offset = 0.00046, 1.0, False

    obj.shape_key_add(name="Basis", from_mix=False)
    sk_n = obj.shape_key_add(name="NoseFlatten", from_mix=False)
    sk_p = obj.shape_key_add(name="JacketPeel", from_mix=False)
    sk_m = obj.shape_key_add(name="LeadMushroom", from_mix=False)

    for idx, (u, crimp, ang, a_mid, sv, span, pk) in enumerate(v_meta):
        tear = C.clamp((u - 0.22) / 0.78, 0.0, 1.0)
        lobe = C.pancake_rim_lobe(ang)
        len_var = strip_lens[pk % len(strip_lens)]
        gap_var = 0.24 + 0.18 * (0.5 + 0.5 * math.cos(2.1 * pk - phase))
        tip_jag = 1.0 - 0.11 * ((2.0 * sv - 1.0) ** 2) + 0.075 * math.sin(5.0 * math.pi * sv + pk * 1.9) * tear

        # Stage 1 (NoseFlatten): copper nose flattens DEAD-FLUSH at X=0 (ZERO air gap, min tip r >= 0.0009m!)
        if crimp == 1:
            r1, x1 = R * 0.77, sign_x * (-L * 0.78 + 0.0010)
        elif crimp == 2:
            r1, x1 = R * 0.92, sign_x * (-L * 0.78)
        else:
            r1 = max(0.0009, fmj_ogive_radius(u) * (1.0 + 0.36 * (u ** 1.25)))
            x1 = sign_x * (-L * 0.78 * (1.0 - u))
        sk_n.data[idx].co = Vector((x1, math.cos(ang) * r1, math.sin(ang) * r1))

        # Stage 2 (JacketPeel — f=385): torn copper strips peel violently OUTSIDE extruding lead core!
        if crimp == 1:
            r2, x2, ang2 = R * 0.78, sign_x * (-L * 0.46 + 0.0010), ang
        elif crimp == 2:
            r2, x2, ang2 = R * 0.95, sign_x * (-L * 0.46), ang
        else:
            ang2 = a_mid + (sv - 0.5) * span * (1.0 - gap_var * (tear ** 1.05))
            # Guaranteed strictly outside extruding lead shoulder (r_jacket >= r_lead_shoulder + 0.0012m) & flared back!
            r_lead_sh = R * (0.98 + 0.95 * (tear ** 0.78)) * lobe
            r_peel = max(r_lead_sh + 0.0014, R * (1.06 + (0.68 + 0.92 * len_var) * tip_jag * (tear ** 0.82)) * lobe)
            r2 = r_peel
            curl_b = (0.0085 + 0.0050 * len_var) * (tear ** 1.55)
            wrinkle = 0.0006 * math.sin(3.0 * math.pi * sv + pk) * tear
            x2 = sign_x * (-L * 0.46 * (1.0 - 0.82 * u) - 0.0038 - curl_b - wrinkle)
        sk_p.data[idx].co = Vector((x2, math.cos(ang2) * r2, math.sin(ang2) * r2))

        # Stage 3 (LeadMushroom — Beat 2 3D rear half): crimped 9mm base + jagged ripped strips hugging outside lead!
        if crimp == 1:
            r3, x3, ang3 = R * 0.77, -sign_x * (x_rim_mush - 0.0008), ang
        elif crimp == 2:
            r3, x3, ang3 = R * 0.94, -sign_x * x_rim_mush, ang
        else:
            ang3 = a_mid + (sv - 0.5) * span * (1.0 - gap_var * (tear ** 1.15))
            if u <= 0.24:
                uu = u / 0.24
                r3 = C.lerp(R * 1.00, R * 1.08, uu)
                x3 = -sign_x * C.lerp(x_rim_mush, T_half + 0.0009, uu)
            else:
                r_max = min(R_lead * 0.88 * lobe, max(R * 1.18, R_lead * 0.85 * len_var * tip_jag * lobe))
                r3 = C.lerp(R * 1.08, r_max, tear ** 0.85)
                rn3 = C.clamp(r3 / max(1e-5, R_lead * lobe), 0.0, 0.94)
                curl3 = 0.0022 * max(0.0, (tear - 0.68) / 0.32)
                x3 = -sign_x * (C.pancake_half_x(rn3, T_half) + 0.00095 + curl3)
        sk_m.data[idx].co = Vector((x3, math.cos(ang3) * r3, math.sin(ang3) * r3))

    return obj, (sk_n, sk_p, sk_m)


def build_crush_lead_core(
    name: str, sign_x: float, phase: float, mat_lead: Any, mat_base: Any, col: Any, parent: Any,
) -> tuple[Any, tuple[Any, Any, Any]]:
    """Inner dark pewter-lead core with recessed dark scorched 9mm base (`mat_base`) & thick blunted mushroom flange."""
    bm = bmesh.new()
    n_seg, n_u = 72, 20
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    R_lead, T_half = C.PANCAKE_RADIUS * 0.96, C.PANCAKE_HALF_T * 0.94
    v_meta: list[tuple[int, float, float]] = []
    rings: list[list[Any]] = []

    for iu in range(n_u + 1):
        u = iu / float(n_u)  # 0..1 = recessed rear base disc; 2..n_u = core body to nose
        if iu == 0:
            xv, rad = sign_x * (-L + 0.0014), 0.00035
        elif iu == 1:
            xv, rad = sign_x * (-L + 0.0013), R * 0.78
        else:
            ub = (iu - 1) / float(n_u - 1)
            xv = sign_x * (-L * 0.96 * (1.0 - ub) - 0.0006)
            rad = max(0.00035, fmj_ogive_radius(ub) * 0.88)
        row = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            row.append(bm.verts.new((xv, math.cos(ang) * rad, math.sin(ang) * rad)))
            v_meta.append((iu, u, ang))
        rings.append(row)

    for iu in range(n_u):
        r0, r1 = rings[iu], rings[iu + 1]
        is_base = (iu == 0)
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            vf = (r0[s], r0[sn], r1[sn], r1[s]) if sign_x > 0 else (r0[sn], r0[s], r1[s], r1[sn])
            f = bm.faces.new(vf)
            f.material_index = 1 if is_base else 0
            f.smooth = not is_base

    obj = _finish(name, bm, (mat_lead, mat_base), col, parent)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_n = obj.shape_key_add(name="NoseFlatten", from_mix=False)
    sk_p = obj.shape_key_add(name="JacketPeel", from_mix=False)
    sk_m = obj.shape_key_add(name="LeadMushroom", from_mix=False)

    for idx, (iu, u, ang) in enumerate(v_meta):
        lobe = C.pancake_rim_lobe(ang)
        ub = max(0.0, (iu - 1) / float(n_u - 1))

        # Stage 1 (NoseFlatten): core compresses inside copper ogive with recessed dark scorched rear base
        if iu == 0:
            r1, x1 = 0.00035, sign_x * (-L * 0.78 + 0.0014)
        elif iu == 1:
            r1, x1 = R * 0.78, sign_x * (-L * 0.78 + 0.0013)
        else:
            r1 = max(0.00035, fmj_ogive_radius(ub) * (0.89 + 0.34 * (ub ** 1.35)))
            x1 = sign_x * (-L * 0.74 * (1.0 - ub) - 0.0002)
        sk_n.data[idx].co = Vector((x1, math.cos(ang) * r1, math.sin(ang) * r1))

        # Stage 2 (JacketPeel — f=385): thick hammered lead bulges radially through torn copper petals
        if iu == 0:
            r2, x2 = 0.00035, sign_x * (-L * 0.44 + 0.0014)
        elif iu == 1:
            r2, x2 = R * 0.78, sign_x * (-L * 0.44 + 0.0012)
        else:
            rn2 = C.clamp(math.sin(0.5 * math.pi * ub), 0.0, 1.0)
            fold2 = 1.0 + 0.048 * math.sin(6.0 * ang + phase) * rn2
            r2 = max(0.00035, R * 1.98 * (rn2 ** 0.80) * lobe * fold2)
            x2 = -sign_x * (L * 0.42 * (max(0.0, 1.0 - rn2 ** 4) ** 0.38))
        sk_p.data[idx].co = Vector((x2, math.cos(ang) * r2, math.sin(ang) * r2))

        # Stage 3 (LeadMushroom — Beat 2 3D rear half): exact thick blunted pancake_half_x + recessed rear base!
        if iu == 0:
            r3, x3 = 0.00035, -sign_x * (T_half + 0.0011)
        elif iu == 1:
            r3, x3 = R * 0.78, -sign_x * (T_half + 0.0015)
        else:
            rn3 = C.clamp(math.sin(0.5 * math.pi * ub), 0.0, 1.0)
            r3 = max(0.00035, R_lead * rn3 * lobe)
            fold3 = 0.00055 * math.sin(6.0 * ang - 3.0 * rn3 + phase) * (rn3 ** 1.1)
            x3 = -sign_x * max(0.0001, C.pancake_half_x(rn3, T_half) + fold3)
        sk_m.data[idx].co = Vector((x3, math.cos(ang) * r3, math.sin(ang) * r3))

    return obj, (sk_n, sk_p, sk_m)
