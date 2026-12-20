"""hero_cutaway_bills.py — Lit Concave Torn Cavity, Curved Parabolic Nose-Pocket (Zero 90-deg Corners), Ragged Torn Lips & Seamless Y_CUT Stack (<= 275 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dollars_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

X_SLOT_END = 0.3280      # Rear pristine unslotted wall starts past 600 + bowing cushion
BOW_CLEAR_X = 0.0014     # Strict apex clearance: parabolic apex sits +1.4mm ahead of lead nose!
BOW_SPAN_X = 0.0220      # Solid bowed-bill front sheet width ahead of apex
X_POCKET_BACK = -0.0140  # Parabolic nose-pocket merges seamlessly into ragged tunnel walls here
X_POCKET_FRONT = BOW_CLEAR_X + BOW_SPAN_X
Z_POCKET_LIP = 0.0188    # Exact tunnel-to-pocket half-height at x = X_POCKET_BACK
TROUGH_DEPTH_Y = 0.0170  # True 17mm recessed concave trough (clears Y=+0.038 backing wall by >28mm!)
N_ARC = 22               # Shared arc ring count for vertex-exact cavity <-> nose-pocket join


def _cutaway_kfs() -> list[int]:
    f_open = C.EV["cutaway_open"]
    return sorted(set(
        list(range(f_open, C.TOTAL_FRAMES + 1, 2))
        + list(range(1305, 1350))
        + [int(f) for f in C.QA_HERO_FRAMES if int(f) >= f_open]
        + [C.TOTAL_FRAMES]
    ))


def nose_pocket_dx(z: float) -> float:
    """Smooth curved parabolic/ogive nose-pocket contour `x_cut(z)` relative to bullet nose (ZERO 90-deg corners!)."""
    t = C.clamp(abs(z) / Z_POCKET_LIP, 0.0, 1.0)
    jag = (0.00040 * math.sin(z * 540.0 + 0.7) + 0.00024 * math.cos(z * 1120.0 - 1.3)) * math.sin(math.pi * t)
    return BOW_CLEAR_X - (BOW_CLEAR_X - X_POCKET_BACK) * (t ** 2.10) + jag


def _add_torn_flap(bm: bmesh.types.BMesh, p0: tuple[float, float, float], p1: tuple[float, float, float],
                   pmid: tuple[float, float, float], ptip: tuple[float, float, float], mat_idx: int) -> None:
    """2-segment curled torn-paper micro-flap along cutaway rims for rich shredded 3D edge depth."""
    v0, v1 = bm.verts.new(p0), bm.verts.new(p1)
    vm0 = bm.verts.new((0.65 * pmid[0] + 0.35 * p0[0], pmid[1], 0.65 * pmid[2] + 0.35 * p0[2]))
    vm1 = bm.verts.new((0.65 * pmid[0] + 0.35 * p1[0], pmid[1], 0.65 * pmid[2] + 0.35 * p1[2]))
    vt = bm.verts.new(ptip)
    for f_vs in ((v0, v1, vm1, vm0), (vm0, vm1, vt)):
        f = bm.faces.new(f_vs)
        f.material_index, f.smooth = mat_idx, True


def _build_uncut_ahead_plug(col: Any, mats: dict[str, Any], bills_root: Any, finish_mesh: Any) -> bpy.types.Object:
    """100% flush single-plane uncut bill-edge sheet ahead of `Hero_Nose_BowingBills` to `X_SLOT_END` (ZERO seam wall!)."""
    f_open = C.EV["cutaway_open"]
    bm = bmesh.new()
    bz = C.BORE_SLOT_Z
    # Flush Y_CUT plane ONLY (no dark internal -X box face that could ever create a vertical seam line!)
    vs = [
        bm.verts.new((-1.0, C.Y_CUT, -bz)), bm.verts.new((0.0, C.Y_CUT, -bz)),
        bm.verts.new((0.0, C.Y_CUT,  bz)), bm.verts.new((-1.0, C.Y_CUT,  bz)),
    ]
    f = bm.faces.new(vs)
    f.material_index, f.smooth = 0, False
    plug = finish_mesh("Hero_Uncut_AheadBills", bm, [mats["bill_edge"]], col, bills_root)
    plug.location = Vector((X_SLOT_END, 0.0, 0.0))

    for fr in _cutaway_kfs():
        nx = min(C.X_STOP_600, C.bullet_nose_x(float(fr)))
        rem = max(0.0004, X_SLOT_END - (nx + X_POCKET_FRONT))
        plug.scale = Vector((rem, 1.0, 1.0))
        plug.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(plug, "BEZIER")
    SA.keyframe_visibility(plug, [(f_open, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return plug


def _build_nose_bowing_bills(col: Any, mats: dict[str, Any], bills_root: Any, finish_mesh: Any) -> tuple[bpy.types.Object, Any]:
    """Curved parabolic/ogive nose-pocket cutout + 3D concave paraboloid inner wall + flush Y_CUT front bills (ZERO seam!)."""
    f_open = C.EV["cutaway_open"]
    bm = bmesh.new()
    rng = random.Random(60512)
    bz = C.BORE_SLOT_Z
    n_cap = 10

    # 1. Curved 3D concave paraboloid nose-pocket interior (t_cap=0 joins tunnel vertex-for-vertex -> t_cap=1 parabolic rim!)
    cap_rings: list[list[Any]] = []
    rim_pts: list[tuple[float, float]] = []
    for ic in range(n_cap + 1):
        t_cap = ic / float(n_cap)
        sx, cy = math.sin(0.5 * math.pi * t_cap), math.cos(0.5 * math.pi * t_cap)
        ring: list[Any] = []
        for ia in range(N_ARC):
            ang = C.lerp(-0.5 * math.pi, 0.5 * math.pi, ia / float(N_ARC - 1))
            ca, sa = max(0.0, math.cos(ang)), math.sin(ang)
            zr = Z_POCKET_LIP * sa
            xr = nose_pocket_dx(zr)
            if ic == n_cap:
                rim_pts.append((xr, zr))
            xv = X_POCKET_BACK + (xr - X_POCKET_BACK) * sx
            delam = (rng.uniform(-0.0004, 0.0005) * ca * math.sin(math.pi * t_cap)) if (0 < ic < n_cap and 0 < ia < N_ARC - 1) else 0.0
            yv = C.Y_CUT if (ic == n_cap or ia in (0, N_ARC - 1)) else (C.Y_CUT + max(0.0003, TROUGH_DEPTH_Y * (ca ** 0.82) * cy + delam))
            ring.append(bm.verts.new((xv, yv, zr)))
        cap_rings.append(ring)

    for ic in range(n_cap):
        for ia in range(N_ARC - 1):
            f_in = bm.faces.new((cap_rings[ic][ia], cap_rings[ic + 1][ia], cap_rings[ic + 1][ia + 1], cap_rings[ic][ia + 1]))
            f_in.material_index, f_in.smooth = 1, True

    # 2. 100% flush Y=Y_CUT bill-edge sheet wrapping seamlessly around parabolic nose-pocket (separate verts -> pure (0,-1,0) normals!)
    f_rim = [bm.verts.new((xr, C.Y_CUT, zr)) for xr, zr in rim_pts]
    r_col = [bm.verts.new((X_POCKET_FRONT, C.Y_CUT, zr)) for _xr, zr in rim_pts]
    for ia in range(N_ARC - 1):
        fq = bm.faces.new((f_rim[ia], r_col[ia], r_col[ia + 1], f_rim[ia + 1]))
        fq.material_index, fq.smooth = 0, False

    # Upper & lower flush Y_CUT cheek panels closing [-bz..-Z_POCKET_LIP] & [+Z_POCKET_LIP..+bz] across X_POCKET_BACK..X_POCKET_FRONT
    for z0, z1 in ((-bz, -Z_POCKET_LIP), (Z_POCKET_LIP, bz)):
        vs_c = [
            bm.verts.new((X_POCKET_BACK, C.Y_CUT, z0)), bm.verts.new((X_POCKET_FRONT, C.Y_CUT, z0)),
            bm.verts.new((X_POCKET_FRONT, C.Y_CUT, z1)), bm.verts.new((X_POCKET_BACK, C.Y_CUT, z1)),
        ]
        fc = bm.faces.new(vs_c)
        fc.material_index, fc.smooth = 0, False

    # 3. 24 tight ragged torn-paper micro-flaps seamlessly hugging the curved parabolic rim (ZERO dark cutout outline!)
    for k in range(24):
        zr = C.lerp(-Z_POCKET_LIP * 0.94, Z_POCKET_LIP * 0.94, (k + 0.5) / 24.0)
        if abs(zr) < 0.0048:
            continue
        dz = rng.uniform(0.0004, 0.0010)
        xa, xb = nose_pocket_dx(zr - dz), nose_pocket_dx(zr + dz)
        xm = 0.5 * (xa + xb)
        f_len = rng.uniform(0.0007, 0.0015)
        _add_torn_flap(
            bm,
            (xa, C.Y_CUT + 0.0001, zr - dz), (xb, C.Y_CUT + 0.0001, zr + dz),
            (xm - 0.55 * f_len, C.Y_CUT + rng.uniform(0.0004, 0.0010), zr + rng.uniform(-0.0003, 0.0003)),
            (xm - f_len, C.Y_CUT + rng.uniform(0.0009, 0.0019), zr + rng.uniform(-0.0005, 0.0005)),
            0 if (k % 3 != 0) else 1,
        )

    bow_obj = finish_mesh("Hero_Nose_BowingBills", bm, [mats["bill_edge"], mats["cavity_fray"]], col, bills_root)
    bow_obj.shape_key_add(name="Basis", from_mix=False)
    sk_b = bow_obj.shape_key_add(name="CompressBulge", from_mix=False)
    # Keep front Y=Y_CUT strictly planar (ZERO seam step!); flex ONLY deep recessed pocket back wall slightly forward
    for i, v in enumerate(bow_obj.data.vertices):
        dy = -0.00035 * C.smoothstep(C.Y_CUT + 0.003, C.Y_CUT + TROUGH_DEPTH_Y, v.co.y)
        sk_b.data[i].co = Vector((v.co.x, v.co.y + dy, v.co.z))

    for fr in _cutaway_kfs():
        nx = min(C.X_STOP_600, C.bullet_nose_x(float(fr)))
        bow_obj.location = Vector((nx, 0.0, 0.0))
        bow_obj.keyframe_insert("location", frame=fr)
        sk_b.value = C.bill_compression_bulge(float(fr))
        sk_b.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(bow_obj, "BEZIER")
    SA.set_fcurve_interp(bow_obj.data.shape_keys, "BEZIER")
    SA.keyframe_visibility(bow_obj, [(f_open, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return bow_obj, sk_b


def _organic_lip_z(u: float, top: bool, rng_seed: float) -> float:
    """Shredded paper cavity rim tapering smoothly from entry to exact `+-Z_POCKET_LIP` at `u=1.0` (0.0mm seam!)."""
    base = C.lerp(0.0114, Z_POCKET_LIP, C.smoothstep(0.04, 0.90, u))
    s = 1.0 if top else -1.0
    env = 1.0 - C.smoothstep(0.92, 1.0, u)
    jag = env * (
        0.00050 * math.sin(u * 41.3 + rng_seed)
        + 0.00034 * math.cos(u * 89.7 - 1.7 * rng_seed)
        + 0.00024 * math.sin(u * 163.1 + 2.3 * rng_seed)
    )
    return s * C.clamp(base + jag, 0.0098, C.BORE_SLOT_Z - 0.0012)


def _build_progressive_cavity_wake(col: Any, mats: dict[str, Any], bills_root: Any, finish_mesh: Any) -> bpy.types.Object:
    """Lit recessed 17mm concave trough w/ inward normals, sealed entry collar & ragged layered torn-paper rim lips."""
    f_open = C.EV["cutaway_open"]
    bm = bmesh.new()
    rng = random.Random(60041)
    n_x = 76
    bz = C.BORE_SLOT_Z

    rings, top_lip, bot_lip = [], [], []
    for ix in range(n_x + 1):
        u = ix / float(n_x)
        zt, zb = _organic_lip_z(u, True, 0.7), _organic_lip_z(u, False, 3.1)
        zc, rz = 0.5 * (zt + zb), 0.5 * (zt - zb)
        ring = []
        end_fade = 1.0 - C.smoothstep(0.94, 1.0, u)
        for ia in range(N_ARC):
            ang = C.lerp(-0.5 * math.pi, 0.5 * math.pi, ia / float(N_ARC - 1))
            ca, sa = max(0.0, math.cos(ang)), math.sin(ang)
            delam = rng.uniform(-0.0006, 0.0008) * ca * end_fade
            depth_y = TROUGH_DEPTH_Y * (ca ** 0.82) + delam
            yv = C.Y_CUT + max(0.0003, depth_y) if (0 < ia < N_ARC - 1) else C.Y_CUT
            zv = zb if ia == 0 else (zt if ia == N_ARC - 1 else (zc + (rz + rng.uniform(-0.0004, 0.0005) * ca * end_fade) * sa))
            ring.append(bm.verts.new((u, yv, zv)))
        rings.append(ring)
        bot_lip.append(ring[0])
        top_lip.append(ring[-1])

    # Recessed concave interior wall (inward-facing normals toward camera)
    for ix in range(n_x):
        for ia in range(N_ARC - 1):
            f = bm.faces.new((rings[ix][ia], rings[ix + 1][ia], rings[ix + 1][ia + 1], rings[ix][ia + 1]))
            f.material_index, f.smooth = 0, True

    # Sealed left entry cap (u=0.0, X=STACK_X0) -> ZERO teal background bleed in f=515!
    v_ctr = bm.verts.new((0.0, C.Y_CUT + TROUGH_DEPTH_Y + 0.001, 0.0))
    for ia in range(N_ARC - 1):
        f_cap = bm.faces.new((v_ctr, rings[0][ia + 1], rings[0][ia]))
        f_cap.material_index, f_cap.smooth = 0, True

    # Seamless flush Y_CUT cheek skirts (separate verts from smooth trough so normals stay pure (0,-1,0)!)
    t_sk = [bm.verts.new((ix / float(n_x), C.Y_CUT, _organic_lip_z(ix / float(n_x), True, 0.7))) for ix in range(n_x + 1)]
    b_sk = [bm.verts.new((ix / float(n_x), C.Y_CUT, _organic_lip_z(ix / float(n_x), False, 3.1))) for ix in range(n_x + 1)]
    top_out = [bm.verts.new((ix / float(n_x), C.Y_CUT,  bz)) for ix in range(n_x + 1)]
    bot_out = [bm.verts.new((ix / float(n_x), C.Y_CUT, -bz)) for ix in range(n_x + 1)]
    for ix in range(n_x):
        ft = bm.faces.new((t_sk[ix], t_sk[ix + 1], top_out[ix + 1], top_out[ix]))
        fb = bm.faces.new((bot_out[ix], bot_out[ix + 1], b_sk[ix + 1], b_sk[ix]))
        ft.material_index = fb.material_index = 1
        ft.smooth = fb.smooth = False

    # 96 ragged curled torn-paper rim shreds along top & bottom lips (alternating lit torn cotton & pale shredded edges!)
    for k in range(96):
        u_c = rng.uniform(0.015, 0.985)
        top = (k % 2 == 0)
        sgn = 1.0 if top else -1.0
        z_edge = _organic_lip_z(u_c, top, 0.7 if top else 3.1)
        du_half = rng.uniform(0.0020, 0.0062)
        u0, u1 = max(0.003, u_c - du_half), min(0.996, u_c + du_half)
        f_len = rng.uniform(0.0012, 0.0034)
        tip_u = C.clamp(u_c + rng.uniform(-0.007, 0.005), 0.003, 0.996)
        _add_torn_flap(
            bm,
            (u0, C.Y_CUT + 0.0002, z_edge), (u1, C.Y_CUT + 0.0002, z_edge),
            (0.5 * (u_c + tip_u), C.Y_CUT + rng.uniform(0.0008, 0.0022), z_edge - sgn * 0.55 * f_len),
            (tip_u, C.Y_CUT + rng.uniform(0.0016, 0.0042), z_edge - sgn * f_len),
            0 if (k % 3 != 0) else 1,
        )

    cavity = finish_mesh("Hero_Cavity_FrayTunnel", bm, [mats["cavity_fray"], mats["bill_edge"]], col, bills_root)
    cavity.location = Vector((C.STACK_X0, 0.0, 0.0))

    for fr in _cutaway_kfs():
        nx = min(C.X_STOP_600, C.bullet_nose_x(float(fr)))
        wake_len = max(0.006, (nx + X_POCKET_BACK) - C.STACK_X0)
        cavity.scale = Vector((wake_len, 1.0, 1.0))
        cavity.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cavity, "BEZIER")
    SA.keyframe_visibility(cavity, [(f_open, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return cavity


def build_progressive_cutaway_bills(col: Any, mats: dict[str, Any], bills_root: Any) -> dict[str, Any]:
    """Assemble seamless zero-seam cutaway brick, lit concave trough, ragged lips & curved parabolic nose-pocket."""
    import hero_clamp_and_bills as CB

    f_open = C.EV["cutaway_open"]
    yc, bz = C.Y_CUT, C.BORE_SLOT_Z

    bm = bmesh.new()
    # Continuous full-width upper & lower bulk (STACK_X0..STACK_X1) -> ZERO top-to-bottom vertical seam at X_SLOT_END!
    CB.uv_box_bill_brick(bm, C.STACK_X0, C.STACK_X1, yc, C.BILL_HALF_W,  bz, C.BILL_HALF_H, 0, 1)
    CB.uv_box_bill_brick(bm, C.STACK_X0, C.STACK_X1, yc, C.BILL_HALF_W, -C.BILL_HALF_H, -bz, 0, 1)
    # Rear unslotted right-end slot core (X_SLOT_END..STACK_X1, strictly inside -bz..+bz) + deep rear wall behind trough
    CB.uv_box_bill_brick(bm, X_SLOT_END, C.STACK_X1, yc, C.BILL_HALF_W, -bz, bz, 0, 1)
    CB.uv_box_bill_brick(bm, C.STACK_X0, X_SLOT_END, 0.0380, C.BILL_HALF_W, -bz, bz, 0, 1)
    # Sealed left entry side-cheek back baffle (ZERO teal bleed in f=515!)
    CB.uv_box_bill_brick(bm, C.STACK_X0, C.STACK_X0 + 0.0022, yc + TROUGH_DEPTH_Y, 0.0380, -bz, bz, 0, 1)
    # Remove purely internal hidden -X face of right slot plug at X=X_SLOT_END touching Y=Y_CUT so zero AO/shadow crease forms
    dead_fs = [f for f in bm.faces if f.material_index == 0 and abs(f.calc_center_median().x - X_SLOT_END) < 1e-4 and abs(f.calc_center_median().z) < bz]
    if dead_fs:
        bmesh.ops.delete(bm, geom=dead_fs, context="FACES_ONLY")

    # Razor-thin 1.5mm top/bottom wrapped paper strap edges ONLY (LOCKED 10/10!)
    CB.add_printed_currency_straps(bm, yc, C.BILL_HALF_W, 2, cutaway=True)
    cut_bulk = CB.finish_mesh("Hero_BillBrick_Cutaway", bm, [mats["bill_front"], mats["bill_edge"], mats["bill_strap"]], col, bills_root)
    SA.keyframe_visibility(cut_bulk, [(f_open, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    uncut_plug = _build_uncut_ahead_plug(col, mats, bills_root, CB.finish_mesh)
    bow_obj, sk_b = _build_nose_bowing_bills(col, mats, bills_root, CB.finish_mesh)
    cavity = _build_progressive_cavity_wake(col, mats, bills_root, CB.finish_mesh)
    return {
        "cut_bulk": cut_bulk,
        "uncut_plug": uncut_plug,
        "bulge": bow_obj,
        "bulge_sk": sk_b,
        "cavity": cavity,
    }
