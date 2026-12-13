"""hero_glass_bullet_mesh.py — 9x19mm FMJ CNC Lathe Bullet + 6 Asymmetric Torn Copper Jacket Petals (<= 235 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402


def _engrave_bullet_rifling_and_crimp(bm: Any) -> None:
    """Engrave subtle 6-groove diagonal Glock rifling (1:10 twist), crisp base cannelure groove & recessed lead heel."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        u = C.clamp((x + L) / max(1e-6, L), 0.0, 1.0)
        r, ang = math.hypot(y, z), math.atan2(z, y)
        if r > 1e-5:
            bearing = C.smoothstep(0.16, 0.21, u) * (1.0 - C.smoothstep(0.49, 0.56, u))
            g_raw = max(0.0, (math.sin(6.0 * ang + x * 240.0) - 0.35) / 0.65)
            cannelure = math.exp(-(((u - 0.145) / 0.012) ** 2))
            knurl = 0.85 + 0.15 * math.sin(48.0 * ang)
            r_new = r - 0.016 * R * bearing * (g_raw ** 0.85) - 0.032 * R * cannelure * knurl
            if u < 0.055:
                r_new -= 0.055 * R * (1.0 - u / 0.055)
            s = max(1e-4, r_new) / r
            y, z = y * s, z * s
        if u < 0.030 and r < 0.80 * R:
            x = -L + 0.034 * L * max(0.0, 1.0 - (r / (0.80 * R)) ** 2)
        v.co = Vector((x, y, z))


def _assign_bullet_face_mats(bm: Any) -> None:
    """Assign `lead_core` (slot 1) ONLY to recessed interior heel base faces (`r < 0.80*R`); outer jacket stays copper."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    for f in bm.faces:
        c = f.calc_center_median()
        u_f = (c.x + L) / max(1e-6, L)
        r_f = math.hypot(c.y, c.z)
        is_lead_base = (u_f < 0.035) and (r_f < 0.80 * R)
        f.material_index = 1 if is_lead_base else 0
        f.smooth = not is_lead_base


def build_bullet_cnc_lathe(copper_mat: Any, lead_mat: Any) -> Any:
    """Build a dense 46x128 CNC lathe 9x19mm FMJ bullet supporting nose blunting & asymmetric flattened lead core."""
    bm = bmesh.new()
    n_seg, L, R = 128, C.BULLET_LEN, C.BULLET_RADIUS
    profile = (
        (-L, 0.0004), (-L, R * 0.42), (-L, R * 0.76), (-L, R * 0.88), (-L * 0.96, R * 0.975),
        (-L * 0.91, R), (-L * 0.875, R), (-L * 0.855, R * 0.972), (-L * 0.835, R),
        (-L * 0.78, R), (-L * 0.71, R), (-L * 0.64, R), (-L * 0.58, R),
        (-L * 0.53, R * 0.996), (-L * 0.48, R * 0.988), (-L * 0.44, R * 0.974),
        (-L * 0.40, R * 0.955), (-L * 0.365, R * 0.930), (-L * 0.33, R * 0.900),
        (-L * 0.30, R * 0.866), (-L * 0.27, R * 0.828), (-L * 0.242, R * 0.786),
        (-L * 0.216, R * 0.740), (-L * 0.192, R * 0.692), (-L * 0.170, R * 0.642),
        (-L * 0.148, R * 0.590), (-L * 0.128, R * 0.538), (-L * 0.110, R * 0.486),
        (-L * 0.094, R * 0.436), (-L * 0.079, R * 0.388), (-L * 0.066, R * 0.342),
        (-L * 0.054, R * 0.298), (-L * 0.044, R * 0.256), (-L * 0.035, R * 0.218),
        (-L * 0.027, R * 0.182), (-L * 0.020, R * 0.148), (-L * 0.014, R * 0.116),
        (-L * 0.0095, R * 0.088), (-L * 0.0060, R * 0.062), (-L * 0.0034, R * 0.040),
        (-L * 0.0016, R * 0.022), (-L * 0.0005, R * 0.009), (0.0, 0.0004),
    )
    rings = [
        [bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)]
        for xv, rad in profile
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    _engrave_bullet_rifling_and_crimp(bm)
    _assign_bullet_face_mats(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new("Hero_9mm_FMJ_Bullet_Mesh")
    for m in (copper_mat, lead_mat):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_torn_copper_petals(copper_mat: Any, col: Any, parent: Any) -> tuple[Any, Any]:
    """Build 6 continuous-root, razor-thin (0.54-0.74mm) torn sheet-copper petals anchored seamlessly into the bullet skirt."""
    R = C.BULLET_RADIUS
    rng, bm = random.Random(9197), bmesh.new()
    # Full 2*pi angular partition so petal roots form ONE unbroken copper skirt around the bullet body (ZERO air gaps!)
    ang_splits = (0.00, 1.06, 2.02, 3.14, 4.16, 5.22, 2.0 * math.pi)
    # (peel_len_m, flare_r_mul, curl_back_m, skew_rad, thick_m)
    flap_specs = (
        (0.0235, 1.98, 0.0155,  0.11, 0.00068),
        (0.0165, 1.76, 0.0105, -0.14, 0.00056),
        (0.0255, 2.06, 0.0175,  0.13, 0.00072),
        (0.0155, 1.72, 0.0095, -0.11, 0.00054),
        (0.0215, 1.92, 0.0145,  0.09, 0.00066),
        (0.0185, 1.82, 0.0120, -0.12, 0.00060),
    )

    def _asym_rad(ang: float) -> float:
        return (
            1.0 + 0.14 * math.sin(ang + 0.55) + 0.11 * math.cos(2.0 * ang - 0.92)
            + 0.07 * math.sin(3.0 * ang + 1.65) - 0.05 * math.cos(4.0 * ang + 0.30)
        )

    def _peel_xr(u: float, a_p: float, flare_mul: float, curl_back: float, tip_k: float, f_idx: int, v: float) -> tuple[float, float]:
        asym = _asym_rad(a_p)
        # u in [0..0.30]: anchored inside copper shank (x=-0.024, r=1.04*R) sweeping seamlessly over mushroom shoulder
        # u in [0.30..1.0]: thin torn copper peels radially outward & curls BACKWARD (-X) (ZERO forward crab claws!)
        shoulder = C.smoothstep(0.0, 0.34, u)
        peel = C.smoothstep(0.24, 1.0, u)
        r_sh = R * C.lerp(1.04, 1.54 * asym, shoulder ** 0.85)
        r_tip = R * (flare_mul * asym * (0.86 + 0.14 * tip_k))
        pr = C.lerp(r_sh, r_tip, peel ** 0.88) + 0.00085 * math.sin(3.2 * v + f_idx * 1.4) * peel
        px_fwd = C.lerp(-0.0240, -0.0122, shoulder ** 0.90)
        px = px_fwd - (curl_back * tip_k) * (peel ** 1.38)
        return px, pr

    peeled_cos: list[Vector] = []
    u_attr: list[float] = []
    scorch_attr: list[float] = []
    n_u, n_v = 12, 8

    for f_idx, (flen, flare_mul, curl_back, skew, thick) in enumerate(flap_specs):
        _ = flen
        a0, a1 = ang_splits[f_idx], ang_splits[f_idx + 1]
        c_ang, h_span = 0.5 * (a0 + a1), 0.5 * (a1 - a0) + 0.022
        tip_jag = [rng.uniform(0.76, 1.14) for _ in range(n_v + 1)]
        tip_jag[0] *= 0.72
        tip_jag[-1] *= 0.76

        outer_g: list[list[Any]] = []
        inner_g: list[list[Any]] = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            du = 0.02
            u_next = min(1.0, u + du)
            u_prev = max(0.0, u - du)
            # Root u=0..0.18 stays continuous (width=1.0), then tears open cleanly into jagged tapered strips
            tear_open = C.smoothstep(0.14, 0.95, u)
            w_tap = 1.0 - 0.34 * (tear_open ** 1.15) + 0.05 * math.sin(f_idx * 1.9 + 5.0 * u)
            # Match bullet mushroom off-axis lateral extrusion so root never detaches on any side
            lat_k = C.smoothstep(0.05, 0.55, u)
            off_y, off_z = 0.0014 * lat_k, -0.0017 * lat_k
            t_here = thick * C.lerp(1.0, 0.46, u ** 1.2)
            o_row, i_row = [], []
            for iv in range(n_v + 1):
                v = iv / float(n_v)
                a_peel = c_ang + (2.0 * v - 1.0) * h_span * w_tap + skew * (tear_open ** 1.2)
                px, pr = _peel_xr(u, a_peel, flare_mul, curl_back, tip_jag[iv], f_idx, v)
                px0, pr0 = _peel_xr(u_prev, a_peel, flare_mul, curl_back, tip_jag[iv], f_idx, v)
                px1, pr1 = _peel_xr(u_next, a_peel, flare_mul, curl_back, tip_jag[iv], f_idx, v)
                tx, tr_v = px1 - px0, pr1 - pr0
                t_len = max(1e-6, math.hypot(tx, tr_v))
                nx_l, nr_l = -tr_v / t_len, tx / t_len
                ca, sa = math.cos(a_peel), math.sin(a_peel)
                p_out = Vector((px, ca * pr + off_y, sa * pr + off_z))
                n_ext = Vector((nx_l, ca * nr_l, sa * nr_l)).normalized()
                p_in = p_out - n_ext * t_here

                # Tucked pre-peel state snugly wrapped inside bullet shank/ogive (Basis at f=248)
                tx_b = C.lerp(-0.028, -0.007, u)
                tr_b = C.lerp(R * 0.90, R * 0.40, u)
                a_tuck = c_ang + (2.0 * v - 1.0) * h_span * 0.88
                t_out = Vector((tx_b, math.cos(a_tuck) * tr_b, math.sin(a_tuck) * tr_b))
                t_in = Vector((tx_b, math.cos(a_tuck) * (tr_b - t_here * 0.65), math.sin(a_tuck) * (tr_b - t_here * 0.65)))

                o_row.append(bm.verts.new(t_out))
                i_row.append(bm.verts.new(t_in))
                peeled_cos.extend((p_out, p_in))
                u_attr.extend((0.40 + 0.42 * u, 0.40 + 0.42 * u))
                rim_sc = C.clamp(0.20 + 0.80 * max(tear_open ** 1.3, abs(2.0 * v - 1.0) ** 1.8 * tear_open), 0.0, 1.0)
                scorch_attr.extend((rim_sc, rim_sc))
            outer_g.append(o_row)
            inner_g.append(i_row)

        for iu in range(n_u):
            for iv in range(n_v):
                bm.faces.new((outer_g[iu][iv], outer_g[iu][iv + 1], outer_g[iu + 1][iv + 1], outer_g[iu + 1][iv])).smooth = True
                bm.faces.new((inner_g[iu][iv], inner_g[iu + 1][iv], inner_g[iu + 1][iv + 1], inner_g[iu][iv + 1])).smooth = True
        for iu in range(n_u):
            bm.faces.new((outer_g[iu][0], outer_g[iu + 1][0], inner_g[iu + 1][0], inner_g[iu][0])).smooth = False
            bm.faces.new((outer_g[iu][n_v], inner_g[iu][n_v], inner_g[iu + 1][n_v], outer_g[iu + 1][n_v])).smooth = False
        for iv in range(n_v):
            bm.faces.new((outer_g[n_u][iv], outer_g[n_u][iv + 1], inner_g[n_u][iv + 1], inner_g[n_u][iv])).smooth = False
            bm.faces.new((outer_g[0][iv], inner_g[0][iv], inner_g[0][iv + 1], outer_g[0][iv + 1])).smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new("Hero_Bullet_Copper_Petals_Mesh")
    if copper_mat is not None:
        mesh.materials.append(copper_mat)
    bm.to_mesh(mesh)
    bm.free()

    n_vtx = len(mesh.vertices)
    for nm, vals in (("bullet_u", u_attr), ("lead_expose", [0.0] * n_vtx), ("scorch_edge", scorch_attr), ("grit_dust", [0.0] * n_vtx)):
        attr = mesh.attributes.new(name=nm, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", vals[:n_vtx])

    obj = bpy.data.objects.new("Hero_Bullet_Copper_Petals", mesh)
    obj.parent = parent
    col.objects.link(obj)
    obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name="Petal_Peel", from_mix=False)
    for i in range(n_vtx):
        kb.data[i].co = peeled_cos[i]
    kb.value = 0.0
    return obj, kb
