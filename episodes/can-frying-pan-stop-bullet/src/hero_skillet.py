"""hero_skillet.py — V4 Cast-Iron Skillet (Whole / Bulging Cutaway / Jagged Spall Crater), Exit Cracks & Cast-In Rear Brand (<= 270 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import hero_bullet_cracks  # noqa: E402
import pan_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _crater_jagged_delta(ang: float) -> tuple[float, float]:
    """Deterministic multi-notch angular Voronoi-like fracture displacement `(dr_m, dx_m)` for jagged exit crater."""
    # Sharp chipped brittle petals & angular fracture scallops (completely eliminates smooth circle silhouette!)
    s = (
        0.0022 * math.sin(5.0 * ang + 0.4)
        + 0.0015 * math.cos(7.0 * ang - 1.1)
        + 0.0012 * math.sin(11.0 * ang + 2.3)
        + 0.0009 * math.cos(17.0 * ang + 0.6)
    )
    # 5 discrete brittle chip-out notches around circumference
    notch = 0.0
    for ca, w, amp in ((0.42, 0.24, 0.0046), (1.68, 0.20, 0.0038), (2.95, 0.26, 0.0050), (4.35, 0.19, 0.0035), (5.52, 0.22, 0.0042)):
        da = abs(((ang - ca + math.pi) % (2.0 * math.pi)) - math.pi)
        if da < w:
            notch += amp * (1.0 - da / w) ** 1.4
    dr = s + notch
    dx = -0.0014 * max(0.0, notch / 0.0045) + 0.0005 * math.sin(13.0 * ang)
    return dr, dx


def _pan_profile(punched: bool) -> list[tuple[float, float, int]]:
    """Closed 2D `(x, r, mat_idx)` cross-section loop (`mat 0=cast_iron, 1=hot_sheared_rim, 2=cast_iron_cut`)."""
    t, d, rb, rr, hr = C.PAN_WALL_T, C.PAN_DEPTH, C.PAN_BASE_R, C.PAN_RIM_R, C.PAN_HOLE_R
    front = [
        (0.0000, 0.0650, 0), (0.0000, 0.1180, 0), (0.0000, rb - 0.012, 0),
        (-0.0055, rb, 0), (-0.0160, rb + 0.014, 0), (-0.0320, rr - 0.014, 0),
        (-d + 0.002, rr - 0.005, 0), (-d, rr, 0), (-d + 0.003, rr + 0.005, 0),
        (-d + 0.010, rr + 0.005, 0), (-0.0280, rr - 0.005, 0), (-0.0100, rb + 0.012, 0),
        (0.0035, rb + 0.002, 0), (t + 0.0018, rb - 0.006, 0), (t + 0.0018, rb - 0.016, 0),
        (t, rb - 0.022, 0), (t, 0.1000, 0), (t, 0.0500, 0),
    ]
    if punched:
        # Wide irregular chipped rear spall funnel (mat 2 dark fractured iron) + single narrow hot shear lip (mat 1)!
        return [
            (0.0000, hr + 0.0030, 0), *front,
            (t, hr + 0.0130, 0),        # Rear outer cast-iron lip surrounding jagged crater
            (t - 0.0006, hr + 0.0075, 2),  # Outer chipped spall shelf (dark fractured iron)
            (t - 0.0024, hr + 0.0036, 2),  # Mid stepped fracture bevel (dark fractured iron)
            (0.0062, hr + 0.0010, 1),      # Narrow jagged inner shear lip (patchy hot ember rim)
            (0.0042, hr - 0.0004, 2),      # Inner cleaved bore wall (dark fractured iron)
            (0.0014, hr + 0.0002, 2),      # Front entry bore edge
        ]
    return [(0.0000, 0.0000, 0), (0.0000, 0.0110, 0), (0.0000, 0.0240, 0), *front, (t, 0.0240, 0), (t, 0.0110, 0), (t, 0.0000, 0)]


def _spout_radial_boost(r: float, x: float, ang: float) -> tuple[float, float]:
    rim_w = C.smoothstep(C.PAN_BASE_R, C.PAN_RIM_R - 0.005, r) * C.smoothstep(-0.010, -C.PAN_DEPTH + 0.008, -x)
    s_l = math.exp(-(((ang - 0.5 * math.pi) / 0.16) ** 2))
    s_r = math.exp(-(((ang - 1.5 * math.pi) / 0.16) ** 2))
    w = rim_w * max(s_l, s_r)
    return r + 0.0165 * w, x - 0.0045 * w


def _add_skillet_body(bm: Any, punched: bool, cutaway: bool) -> None:
    """Build smooth revolved skillet body (`72` segs when punched for crisp jagged spall crater facets)."""
    prof = _pan_profile(punched=punched)
    n_p = len(prof)
    n_seg = 36 if cutaway else (72 if punched else 64)
    a_max = math.pi if cutaway else 2.0 * math.pi
    n_rings = (n_seg + 1) if cutaway else n_seg
    pole_f = bm.verts.new((0.0, 0.0, 0.0)) if not punched else None
    pole_b = bm.verts.new((C.PAN_WALL_T, 0.0, 0.0)) if not punched else None
    rings: list[list[Any]] = []
    for s in range(n_rings):
        ang = a_max * (s / float(n_seg))
        sy, cz = math.sin(ang), math.cos(ang)
        if cutaway and s in (0, n_seg):
            sy = 0.0
        dr_cr, dx_cr = _crater_jagged_delta(ang) if punched else (0.0, 0.0)
        row = []
        for idx_p, (xv, rv, m_p) in enumerate(prof):
            if (not punched) and idx_p == 0:
                row.append(pole_f)
                continue
            if (not punched) and idx_p == n_p - 1:
                row.append(pole_b)
                continue
            rb, xb = _spout_radial_boost(rv, xv, ang)
            # Apply strong jagged Voronoi-like brittle spall crater displacement around exit bore & funnel
            if punched and rv < C.PAN_HOLE_R + 0.016:
                rear_w = C.smoothstep(0.001, C.PAN_WALL_T, xv)
                w_rad = 1.0 if rv < C.PAN_HOLE_R + 0.009 else 0.65
                rb = max(C.PAN_HOLE_R - 0.0018, rb + dr_cr * w_rad * (0.45 + 0.75 * rear_w))
                xb = C.clamp(xb + dx_cr * rear_w, 0.0002, C.PAN_WALL_T + 0.0004)
            row.append(bm.verts.new((xb, rb * sy, rb * cz)))
        rings.append(row)

    for s in range(n_seg):
        r0 = rings[s]
        r1 = rings[(s + 1) % n_rings] if not cutaway else rings[s + 1]
        for i in range(n_p):
            inxt = (i + 1) % n_p
            if (not punched) and (i == n_p - 1):
                continue
            # Assign fractured dark graphite iron (`2`) to jagged crater funnel, hot rim (`1`) ONLY on narrow inner shear lip
            m0, m1 = prof[i][2], prof[inxt][2]
            if punched and (m0 == 1 and m1 == 2):
                m_idx, is_sm = 1, False
            elif punched and (m0 in (1, 2) or m1 in (1, 2)):
                m_idx, is_sm = 2, False  # Crisp faceted fractured cast-iron crater bevels!
            else:
                m_idx, is_sm = 0, True
            if (not punched) and i == 0:
                f_verts = (pole_f, r1[1], r0[1])
            elif (not punched) and inxt == n_p - 1:
                f_verts = (r0[i], r1[i], pole_b)
            else:
                f_verts = (r0[i], r1[i], r1[inxt], r0[inxt])
            try:
                f = bm.faces.new(f_verts)
                f.material_index, f.smooth = m_idx, is_sm
            except ValueError:
                pass

    if cutaway:
        for end_ring, rev in ((rings[0], False), (rings[-1], True)):
            vs = list(reversed(end_ring)) if rev else list(end_ring)
            try:
                fc = bm.faces.new(vs)
                fc.material_index, fc.smooth = 2, False
            except ValueError:
                pass


def _add_handle_and_lug(bm: Any, cutaway: bool) -> None:
    """Contoured top cast-iron handle w/ teardrop hanging hole & bottom vise helper lug."""
    z0, z1 = C.PAN_RIM_R - 0.008, C.PAN_HANDLE_Z1
    hole_zc, hole_rz, hole_ry = 0.312, 0.024, 0.012
    n_u = 22
    for side in ((1.0,) if cutaway else (-1.0, 1.0)):
        prev_quad = None
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            z = C.lerp(z0, z1, u)
            outer_y = C.lerp(0.032, 0.024, C.smoothstep(0.0, 0.45, u)) * (1.0 - 0.25 * C.smoothstep(0.82, 1.0, u))
            dz = (z - hole_zc) / hole_rz
            inner_y = hole_ry * math.sqrt(max(0.0, 1.0 - dz * dz)) * (1.0 + 0.22 * dz) if abs(dz) < 0.98 else 0.0
            x_ctr = C.lerp(-C.PAN_DEPTH + 0.007, -C.PAN_DEPTH + 0.001, u)
            ht = C.lerp(0.0068, 0.0052, u)
            y_in, y_out = side * inner_y, side * max(outer_y, inner_y + 0.0085)
            q = [
                bm.verts.new((x_ctr - ht, y_in, z)), bm.verts.new((x_ctr - ht, y_out, z)),
                bm.verts.new((x_ctr + ht, y_out, z)), bm.verts.new((x_ctr + ht, y_in, z)),
            ]
            if prev_quad is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    verts = (prev_quad[k], prev_quad[kn], q[kn], q[k]) if side > 0 else (q[k], q[kn], prev_quad[kn], prev_quad[k])
                    try:
                        f = bm.faces.new(verts)
                        f.material_index = 2 if (cutaway and k == 3 and inner_y == 0.0) else 0
                        f.smooth = True
                    except ValueError:
                        pass
            prev_quad = q
        if prev_quad is not None:
            try:
                ft = bm.faces.new(prev_quad if side > 0 else list(reversed(prev_quad)))
                ft.material_index, ft.smooth = 0, True
            except ValueError:
                pass

    y_min, y_max = (0.0 if cutaway else -0.056), 0.056
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * 0.022 + 0.001, C.lerp(y_min, y_max, v.co.y + 0.5), C.lerp(C.PAN_LUG_Z0, -C.PAN_RIM_R + 0.012, v.co.z + 0.5)))
    edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
    if edges:
        res = bmesh.ops.bevel(bm, geom=edges, offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
        vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = 0, True


def _add_cutaway_bulge_shapekey(obj: Any) -> None:
    """Animate subtle brittle rear-wall bulge & spall initiation across Beat 2 (`f=485..612`) as bullet bites 8.7mm deep."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="RearSpallBulge", from_mix=False)
    for v in sk.data:
        r = math.hypot(v.co.y, v.co.z)
        if v.co.x > 0.0062 and r < 0.028:
            w = math.exp(-((r / 0.0145) ** 2))
            v.co.x += 0.0032 * w
        elif v.co.x < 0.0015 and r < 0.014:
            w = math.exp(-((r / 0.0075) ** 2))
            v.co.x += 0.0014 * w
    for fr, val in ((1, 0.0), (465, 0.08), (520, 0.48), (565, 0.88), (612, 1.0)):
        sk.value = float(val)
        sk.keyframe_insert("value", frame=fr)


def _build_rear_exit_cracks(col: Any, mats: dict[str, Any], pan_root: Any) -> Any:
    """7 fine irregular radial hairline exit cracks radiating around the jagged rear spall crater rim (`f >= 626`)."""
    bm = bmesh.new()
    rng = random.Random(65031)
    for idx in range(7):
        ang0 = (2.0 * math.pi * idx / 7.0) + rng.uniform(-0.22, 0.22)
        dr0, _ = _crater_jagged_delta(ang0)
        r_start = C.PAN_HOLE_R + 0.0060 + max(0.0, dr0 * 0.7)
        r_end = r_start + rng.uniform(0.010, 0.024)
        n_s = 6
        prev = None
        for k in range(n_s):
            u = k / float(n_s - 1)
            r = C.lerp(r_start, r_end, u)
            a = ang0 + (1.0 if k % 2 else -1.0) * 0.065 * u
            w = C.lerp(0.00085, 0.00018, u)
            p = Vector((C.PAN_WALL_T + 0.00028, r * math.sin(a), r * math.cos(a)))
            t = Vector((0.0, math.cos(a), -math.sin(a)))
            pair = (bm.verts.new(p - t * w), bm.verts.new(p + t * w))
            if prev is not None:
                f = bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
                f.material_index = 1 if k <= 1 else 0  # Hot inner root cooling down, dark fractured iron hairline outer
                f.smooth = False
            prev = pair
    cracks = _finish_mesh("Hero_Rear_ExitCracks", bm, [mats["cast_iron_cut"], mats["hot_sheared_rim"]], col, pan_root)
    SA.keyframe_visibility(cracks, [(1, False), (C.EV["punch_through"], True)])
    return cracks


def _build_rear_cast_brand(col: Any, mats: dict[str, Any], pan_root: Any) -> Any:
    """Authentic cast-in iron `GOYAL S MO` relief w/ crisp kerning (`space_word=2.25`) molded into rear underside."""
    fc = bpy.data.curves.new("Brand_Rear_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_REAR_TEXT, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.0215, 0.0013, 0.00042
    fc.space_character = 1.08
    fc.space_word = 2.25
    obj = bpy.data.objects.new("Hero_Brand_RearCast", fc)
    obj.location = Vector(C.BRAND_REAR_POS)
    obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.5 * math.pi), "XYZ")
    obj.data.materials.append(mats["cast_brand_rear"])
    obj.parent = pan_root
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1, True), (C.EV["cutaway_enter"], False), (C.EV["rear_cut_seal"], True)])
    return obj


def build_hero_skillet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 3 skillet states (Whole / Bulging Cutaway / Jagged Crater), cracks, cast-in brand, bullet & slipstream."""
    pan_root = local_roots["pan"]
    mat_slots = [mats["cast_iron"], mats["hot_sheared_rim"], mats["cast_iron_cut"]]
    states: dict[str, Any] = {}
    for key, nm, punched, cutaway, vis_keys in (
        ("whole", "Hero_Skillet_Whole", False, False, [(1, True), (C.EV["cutaway_enter"], False)]),
        ("cutaway", "Hero_Skillet_Cutaway", False, True, [(1, False), (C.EV["cutaway_enter"], True), (C.EV["rear_cut_seal"], False)]),
        ("punched", "Hero_Skillet_Punched", True, False, [(1, False), (C.EV["rear_cut_seal"], True)]),
    ):
        bm = bmesh.new()
        _add_skillet_body(bm, punched=punched, cutaway=cutaway)
        _add_handle_and_lug(bm, cutaway=cutaway)
        obj = _finish_mesh(nm, bm, mat_slots, col, pan_root)
        if cutaway:
            _add_cutaway_bulge_shapekey(obj)
        SA.keyframe_visibility(obj, vis_keys)
        states[key] = obj

    veins = hero_bullet_cracks.build_stress_veins(col, mats, pan_root)
    exit_cracks = _build_rear_exit_cracks(col, mats, pan_root)
    rear_brand = _build_rear_cast_brand(col, mats, pan_root)
    bullet, slip = hero_bullet_cracks.build_hero_bullet_and_slipstream(col, mats, local_roots["bullet"])
    return {"states": states, "veins": veins, "exit_cracks": exit_cracks, "rear_brand": rear_brand, "bullet": bullet, "slipstream": slip}
