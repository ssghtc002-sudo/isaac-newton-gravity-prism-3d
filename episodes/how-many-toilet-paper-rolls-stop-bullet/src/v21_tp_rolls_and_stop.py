"""v21_tp_rolls_and_stop.py — S3-11 V21 Soft-Quilted 2-Ply Roll, Synced 4-Packs, Continuous Cutaway + Circular Punched Cores & Solid Dome (<= 340 lines, Blender 5.3)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA, v21_tp_contract as C, v21_tp_cutaway_fx as FX  # type: ignore[import-not-found]  # noqa: E402

_TF, _FPS, _ROLL_RAD, _ROLL_H, _CORE_RAD = int(C.TOTAL_FRAMES), float(C.FPS), float(C.ROLL_RAD), float(C.ROLL_H), float(C.CORE_RAD)
_CORE_IN, _STACK_N, _STACK_X0, _STACK_X1 = _CORE_RAD - 0.0020, int(C.STACK_N), float(C.STACK_X0), float(C.STACK_X1)
_DOME_PEAK, _DOME_MAX_X, _EV, _clamp, _lerp, _smooth = float(C.DOME_BULGE_MAX_M), float(C.REAR_BULGE_X_MAX), dict(C.EV), C.clamp, C.lerp, C.smoothstep

def _resolve_root(lr: Any) -> Any:
    return next((lr[k] for k in ("rolls", "stack", "stage", "hero", "env") if lr.get(k) is not None), next((v for v in lr.values() if v is not None), None)) if isinstance(lr, dict) else lr

def _pack_t0(i: int) -> float:
    return float(C.pack_t0(i)) if hasattr(C, "pack_t0") else (472.0, 506.0, 528.0, 558.0)[i // 4]

def _add_punched_core_and_rin(bm: Any, uv_l: Any, r_in: float, rc_o: float, hh: float, r_hole: float = 0.0128) -> None:
    """Watertight 24-seg circular pre-punched kraft core (vertical-column panels, nz==0) + crisp flat bore/cut rims."""
    a_sp, nh, nzh, n_sd, n_bk = 0.44 * math.pi, 12, 6, 4, 6
    bk_z = [-hh + 2.0 * hh * (j / 12.0) for j in range(13)]
    def _f(vs: tuple[Any, ...], mi: int, uv: tuple[float, float], sm: bool = True) -> None:
        fc = bm.faces.new(vs); fc.smooth, fc.material_index = sm, mi
        for lp in fc.loops: lp[uv_l].uv = uv
    def _cyl_punched(r: float, sx: float, mi: int, uv: tuple[float, float], out: bool) -> tuple[list[Any], list[Any], list[Any], list[Any], list[Any]]:
        rev, a0_r = (out ^ (sx > 0.0)), math.asin(min(0.9999, r_hole / r))
        bg, tg, sg = [], [], []
        for k in range(nh + 1):
            th = -0.5 * math.pi + 0.5 * math.pi * (k / float(nh))
            yv = 0.0 if k == 0 else (r_hole if k == nh else r_hole * math.cos(th))
            zb = -r_hole if k == 0 else (0.0 if k == nh else r_hole * math.sin(th))
            xv = sx * math.sqrt(max(1e-9, r * r - yv * yv))
            bg.append([bm.verts.new((xv, yv, _lerp(-hh, zb, j / float(nzh)))) for j in range(nzh + 1)])
            tg.append([bm.verts.new((xv, yv, _lerp(-zb, hh, j / float(nzh)))) for j in range(nzh + 1)])
        for i in range(n_sd + 1):
            a = _lerp(a0_r, a_sp, i / float(n_sd)); xv, yv = sx * r * math.cos(a), r * math.sin(a)
            sg.append([bm.verts.new((xv, yv, z)) for z in bk_z])
        for g in (bg, tg, sg):
            for i in range(len(g) - 1):
                for j in range(len(g[0]) - 1):
                    vs = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])
                    _f(tuple(reversed(vs)) if rev else vs, mi, uv, sm=True)
        rim = [bg[k][nzh] for k in range(nh + 1)] + [tg[k][0] for k in range(nh - 1, -1, -1)]
        bot_e = [bg[k][0] for k in range(nh + 1)] + [sg[i][0] for i in range(1, n_sd + 1)]
        top_e = [tg[k][nzh] for k in range(nh + 1)] + [sg[i][12] for i in range(1, n_sd + 1)]
        return rim, bg[0], tg[0], bot_e, top_e
    for sx in (-1.0, 1.0):
        rim_o, y0_bo, y0_to, bot_o, top_o = _cyl_punched(rc_o, sx, 1, (0.05, 0.15), True)
        rim_i, y0_bi, y0_ti, bot_i, top_i = _cyl_punched(_CORE_IN, sx, 1, (0.05, 0.15), False)
        _cyl_punched(r_in, sx, 0, (0.0, 0.20), False)
        for k in range(2 * nh):  # 1.82mm thick circular punched kraft bore rim (flat, sharp-split)
            _f((rim_o[k], rim_o[k + 1], rim_i[k + 1], rim_i[k]) if sx > 0 else (rim_o[k], rim_i[k], rim_i[k + 1], rim_o[k + 1]), 1, (0.05, 0.12), sm=False)
        for yo_l, yi_l in ((y0_bo, y0_bi), (y0_to, y0_ti)):  # y=0 kraft cut-edge strips outside bore
            for j in range(nzh):
                vs = (yi_l[j], yi_l[j + 1], yo_l[j + 1], yo_l[j])
                _f(tuple(reversed(vs)) if sx > 0 else vs, 1, (0.05, 0.12), sm=False)
        for eo, ei, flip in ((top_o, top_i, sx > 0), (bot_o, bot_i, sx < 0)):  # top/bottom kraft rims
            for i in range(len(eo) - 1):
                vs = (ei[i], ei[i + 1], eo[i + 1], eo[i])
                _f(tuple(reversed(vs)) if flip else vs, 1, (0.05, 0.15), sm=False)
    bk_a = [a_sp + (math.pi - 2.0 * a_sp) * (i / float(n_bk)) for i in range(n_bk + 1)]
    for rad, mi, uv, rev in ((rc_o, 1, (0.05, 0.15), False), (_CORE_IN, 1, (0.05, 0.15), True), (r_in, 0, (0.0, 0.20), True)):
        g = [[bm.verts.new((rad * math.cos(a), rad * math.sin(a), z)) for z in (list(reversed(bk_z)) if rev else bk_z)] for a in bk_a]
        for i in range(n_bk):
            for j in range(12): _f((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]), mi, uv)
    for zv, flip in ((hh, False), (-hh, True)):
        go = [bm.verts.new((rc_o * math.cos(a), rc_o * math.sin(a), zv)) for a in bk_a]
        gi = [bm.verts.new((_CORE_IN * math.cos(a), _CORE_IN * math.sin(a), zv)) for a in bk_a]
        for i in range(n_bk):
            vs = (go[i], go[i + 1], gi[i + 1], gi[i]); _f(tuple(reversed(vs)) if flip else vs, 1, (0.05, 0.15), sm=False)

def _add_roll_sector(bm: Any, uv_l: Any, a0: float, a1: float, n_seg: int, r_out: float, r_in: float, hh: float, nz: int, cap_cuts: bool, nr_cut: int = 24, split_core: bool = False, r_out_right: float | None = None) -> None:
    """Watertight hollow TP roll sector with flush right-only recess for Roll #16 rear domes & pre-punched circular core."""
    bv, closed, rc_o = 0.0016, abs((a1 - a0) - 2.0 * math.pi) < 1e-4, r_in - 0.00018
    z_r, z_c = [-hh + bv + 2.0 * (hh - bv) * (k / float(nz)) for k in range(nz + 1)], [-hh + 2.0 * hh * (k / float(nz)) for k in range(nz + 1)]
    z_rd = [-hh + 0.00015 + 2.0 * (hh - 0.00015) * (k / float(nz)) for k in range(nz + 1)]
    angs = [a0 + (a1 - a0) * (i / float(n_seg)) for i in range(n_seg if closed else n_seg + 1)]
    def _ro(a: float) -> float: return r_out if (r_out_right is None or a >= 0.48 * math.pi) else _lerp(r_out_right, r_out, _smooth(0.458 * math.pi, 0.479 * math.pi, a))
    def _bv(a: float) -> float: return bv if (r_out_right is None or a >= 0.48 * math.pi) else _lerp(0.00015, bv, _smooth(0.458 * math.pi, 0.479 * math.pi, a))
    def _loft_fn(rz_fn: Any, mi: int, uv_v: float, cyl: bool = False, inset_ends: bool = False) -> None:
        g = []
        for idx_a, a in enumerate(angs):
            ca, sa, ro_a, bv_a, row = math.cos(a), math.sin(a), _ro(a), _bv(a), []
            for r, z in rz_fn(ro_a, bv_a):
                yv = r * sa
                if inset_ends and not closed and ((idx_a == 0 and r_out_right is None) or idx_a == len(angs) - 1) and abs(r - ro_a) < 1e-5: yv = 0.00025 if a0 < 1.0 else -0.00025
                row.append(bm.verts.new((r * ca, yv, z)))
            g.append(row)
        for i in range(n_seg):
            in_ = (i + 1) % n_seg if closed else (i + 1)
            for j in range(len(g[0]) - 1):
                f = bm.faces.new((g[i][j], g[in_][j], g[in_][j + 1], g[i][j + 1])); f.smooth, f.material_index = True, mi
                for lp in f.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh) if cyl else ((math.hypot(lp.vert.co.x, lp.vert.co.y) - r_in) / max(1e-5, r_out - r_in), uv_v)
    _loft_fn(lambda ro_a, bv_a: [(ro_a, -hh + bv_a + 2.0 * (hh - bv_a) * (k / float(nz))) for k in range(nz + 1)], 0, 0.20, cyl=True, inset_ends=cap_cuts)
    _loft_fn(lambda ro_a, bv_a: [(ro_a, hh - bv_a)] + [(r_in + (ro_a - bv_a - r_in) * (k / 5.0), hh) for k in range(5, -1, -1)], 0, 0.90, inset_ends=cap_cuts)
    _loft_fn(lambda ro_a, bv_a: [(r_in + (ro_a - bv_a - r_in) * (k / 5.0), -hh) for k in range(6)] + [(ro_a, -hh + bv_a)], 0, 0.90, inset_ends=cap_cuts)
    if split_core and not closed: _add_punched_core_and_rin(bm, uv_l, r_in, rc_o, hh, r_hole=0.0128)
    else:
        _loft_fn(lambda _r, _b: [(r_in, z) for z in reversed(z_c)], 0, 0.20)
        _loft_fn(lambda _r, _b: [(rc_o, z) for z in z_c], 1, 0.15); _loft_fn(lambda _r, _b: [(_CORE_IN, z) for z in reversed(z_c)], 1, 0.15)
        _loft_fn(lambda _r, _b: [(rc_o, hh), (_CORE_IN, hh)], 1, 0.15); _loft_fn(lambda _r, _b: [(_CORE_IN, -hh), (rc_o, -hh)], 1, 0.15)
    if cap_cuts and not closed:
        for ang, flip in ((a0, False), (a1, True)):
            ca, sa, ro_a, no_ch = math.cos(ang), math.sin(ang), _ro(ang), (r_out_right is not None and ang < 0.5 * math.pi)
            r_cap_hi, z_e = (ro_a if no_ch else ro_a - 0.00025), (z_rd if no_ch else z_r)
            cg = [[bm.verts.new(((r_in + (r_cap_hi - r_in) * ir / nr_cut) * ca, (r_in + (r_cap_hi - r_in) * ir / nr_cut) * sa, z_e[iz] if ir == nr_cut else z_c[iz])) for iz in range(nz + 1)] for ir in range(nr_cut + 1)]
            if not no_ch: cg.append([bm.verts.new((ro_a * ca, 0.00025 if a0 < 1.0 else -0.00025, z_r[iz])) for iz in range(nz + 1)])
            for ir in range(len(cg) - 1):
                for iz in range(nz):
                    vs = (cg[ir][iz], cg[ir + 1][iz], cg[ir + 1][iz + 1], cg[ir][iz + 1])
                    f = bm.faces.new(list(reversed(vs)) if flip else vs); f.smooth, f.material_index = (abs(0.25 * sum(v.co.z for v in vs)) < 0.028), 0
                    for lp in f.loops: lp[uv_l].uv = ((math.hypot(lp.vert.co.x, lp.vert.co.y) - r_in) / max(1e-5, r_out - r_in), 0.92)
            if not split_core:
                nrc = 3; kg = [[bm.verts.new(((_CORE_IN + (rc_o - _CORE_IN) * ir / nrc) * ca, (_CORE_IN + (rc_o - _CORE_IN) * ir / nrc) * sa, z_c[iz])) for iz in range(nz + 1)] for ir in range(nrc + 1)]
                for ir in range(nrc):
                    for iz in range(nz):
                        vs = (kg[ir][iz], kg[ir + 1][iz], kg[ir + 1][iz + 1], kg[ir][iz + 1])
                        f = bm.faces.new(list(reversed(vs)) if flip else vs); f.smooth, f.material_index = True, 1
                        for lp in f.loops: lp[uv_l].uv = (0.05, 0.12)

def _build_single_roll_and_confetti(col: Any, root: Any, mats: dict[str, Any]) -> tuple[bpy.types.Object, list[bpy.types.Object], bpy.types.Object]:
    """Soft-quilted 2-ply roll with widened warm fibrous cavity (rr=0.0205, mi=2 from rim), tucked tail & coaxial hide (241..335)."""
    R, hh, nu, nz, bv = _ROLL_RAD, 0.5 * _ROLL_H, 64, 16, 0.0016; bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); blast_map: dict[int, Vector] = {}
    def _nv(co: tuple[float, float, float], bco: tuple[float, float, float] | None = None) -> Any:
        v = bm.verts.new(co); v.index = len(bm.verts) - 1
        if bco is not None: blast_map[v.index] = Vector(bco)
        return v

    z_r, z_c = [-hh + bv + 2.0 * (hh - bv) * (k / float(nz)) for k in range(nz + 1)], [-hh + 2.0 * hh * (k / float(nz)) for k in range(nz + 1)]
    r_r, angs = [_CORE_RAD + (R - bv - _CORE_RAD) * (k / 5.0) for k in range(6)], [2.0 * math.pi * i / nu for i in range(nu)]
    og, win_i, ent_i = [[_nv((R * math.cos(a), R * math.sin(a), z)) for z in z_r] for a in angs], {(nu + k) % nu for k in range(-7, 7)}, {(nu // 2 + k) % nu for k in range(-5, 5)}
    for i in range(nu):
        in_ = (i + 1) % nu
        for iz in range(nz):
            if (i in win_i and 3 <= iz <= 12) or (i in ent_i and 4 <= iz <= 11): continue
            f = bm.faces.new((og[i][iz], og[in_][iz], og[in_][iz + 1], og[i][iz + 1])); f.smooth, f.material_index = True, 0
            for lp in f.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
    def _add_crater(pm: list[Any], sx: float, rr0: float, rw: tuple[float, ...], cspec: tuple[tuple[float, float], ...], x_end: float, n_pet: int, n_s: int, pl0: float, pld: float, cr0: float, crd: float, rdx: float, rsc: float, cr_a: float) -> None:
        rv, cv, rth, rrr, np_ = [], [[], [], []], [], [], len(pm)
        for pv in pm:
            th = math.atan2(pv.co.z, sx * pv.co.y); rr = rr0 * (1.0 + rw[0] * math.sin(rw[1] * th + rw[2]) + rw[3] * math.cos(rw[4] * th))
            yr, zr = sx * rr * math.cos(th), rr * math.sin(th); xr = sx * math.sqrt(max(1e-5, R * R - yr * yr))
            rth.append(th); rrr.append(rr); rv.append(_nv((xr, yr, zr), (xr + sx * rdx, yr * rsc, zr * rsc)))
            for ci, (dx, sc) in enumerate(cspec): cv[ci].append(_nv((xr - sx * dx, yr * sc, zr * sc)))
        ce = _nv((x_end, 0.0, 0.0))
        for k in range(np_):
            kn = (k + 1) % np_; f = bm.faces.new((pm[k], pm[kn], rv[kn], rv[k])); f.smooth, f.material_index = True, 0
            for lp in f.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
            for ra, rb, sm_c in ((rv, cv[0], False), (cv[0], cv[1], True), (cv[1], cv[2], True)):
                fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k])); fc.smooth, fc.material_index = sm_c, 2
                for lp in fc.loops: lp[uv_l].uv = (0.5, 0.2)
            fe = bm.faces.new((cv[2][k], cv[2][kn], ce)); fe.smooth, fe.material_index = True, 2
            for lp in fe.loops: lp[uv_l].uv = (0.5, 0.2)
        for fp in range(n_pet):
            k0, pl, cr, th_m = fp * 4, pl0 + pld * (fp % 3), cr0 + crd * ((fp + 1) % 3), rth[(fp * 4 + 2) % np_]
            fg = [[_nv((sx * (math.sqrt(max(1e-5, R * R - (r0 * math.cos(th)) ** 2)) + 0.00018), sx * r0 * math.cos(th), r0 * math.sin(th)), (sx * (math.sqrt(max(1e-5, R * R - (rr * math.cos(th)) ** 2)) + rdx + pl * math.sin(0.82 * math.pi * u) * tip + cr_a * math.sin(fp * 3.7 + s * 2.3 + j * 2.5) * (u ** 1.15)), sx * (rr * rsc + cr * (u ** 1.15) * tip * crk) * math.cos(th_b), (rr * rsc + cr * (u ** 1.15) * tip * crk) * math.sin(th_b))) for j in range(5) for idx in ((k0 + j) % np_,) for th, rr in ((rth[idx], rrr[idx]),) for dth in (math.atan2(math.sin(th - th_m), math.cos(th - th_m)),) for th_b in (th_m + dth * (1.0 - 0.62 * u),) for tip in (1.0 + 0.14 * (1.0 - 0.5 * abs(j - 2)) * (u ** 1.5) + 0.08 * math.sin(fp * 2.3 + j * 1.9) * (u ** 2.0),) for crk in (1.0 + 0.08 * math.sin(fp * 4.3 + s * 2.9 + j * 2.1) * (u ** 1.25),) for r0 in (rr * (1.0 - u),)] for s in range(n_s) for u in (s / float(n_s - 1),)]
            for s in range(n_s - 1):
                for j in range(4):
                    ff = bm.faces.new((fg[s][j], fg[s][j + 1], fg[s + 1][j + 1], fg[s + 1][j])); ff.smooth, ff.material_index = (s == 0 and j in (1, 2)), 0
                    for lp in ff.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
    perim = [og[(nu + k) % nu][3] for k in range(-7, 7)] + [og[7][iz] for iz in range(3, 13)] + [og[(nu + k) % nu][13] for k in range(7, -7, -1)] + [og[nu - 7][iz] for iz in range(13, 3, -1)]
    epm = [og[27 + k][4] for k in range(10)] + [og[37][iz] for iz in range(4, 12)] + [og[37 - k][12] for k in range(10)] + [og[27][iz] for iz in range(12, 4, -1)]
    _add_crater(perim, 1.0, 0.0205, (0.08, 6.0, 0.3, 0.05, 11.0), ((0.004, 0.96), (0.018, 0.88), (0.042, 0.78)), -0.005, 12, 8, 0.008, 0.0025, 0.012, 0.0028, 0.0032, 1.06, 0.0011)
    _add_crater(epm, -1.0, 0.0162, (0.09, 5.0, 0.7, 0.06, 9.0), ((0.004, 0.94), (0.014, 0.84), (0.028, 0.72)), -0.011, 9, 6, 0.0058, 0.0018, 0.0055, 0.0018, 0.0024, 1.07, 0.0008)
    def _cap(rzs: list[tuple[float, float]], mi: int, uv_v: float, punch_x: bool = False) -> None:
        g = [[_nv((r * math.cos(a), r * math.sin(a), z)) for r, z in rzs] for a in angs]
        for i in range(nu):
            in_ = (i + 1) % nu
            for j in range(len(rzs) - 1):
                if punch_x and abs(g[i][j].co.x) > 0.005 and math.hypot(g[i][j].co.y, g[i][j].co.z) < (0.0208 if g[i][j].co.x > 0.0 else 0.0175): continue
                f = bm.faces.new((g[i][j], g[in_][j], g[in_][j + 1], g[i][j + 1])); f.smooth, f.material_index = True, mi
                for lp in f.loops: lp[uv_l].uv = ((math.hypot(lp.vert.co.x, lp.vert.co.y) - _CORE_RAD) / max(1e-5, R - _CORE_RAD), uv_v)
    rc_o = _CORE_RAD - 0.0002; _cap([(R, hh - bv)] + [(r, hh) for r in reversed(r_r)], 0, 0.90); _cap([(r, -hh) for r in r_r] + [(R, -hh + bv)], 0, 0.90)
    _cap([(rc_o, z) for z in z_c], 1, 0.15, True); _cap([(_CORE_IN, z) for z in reversed(z_c)], 1, 0.15, True); _cap([(rc_o, hh), (_CORE_IN, hh)], 1, 0.15); _cap([(_CORE_IN, -hh), (rc_o, -hh)], 1, 0.15)
    # Full-height (-hh+bv..+hh-bv), thin 0.25mm loose tail with tight <=1.2mm radial lift (zero corner notch or black slit)
    a_t0, thk_t = -0.58 * math.pi, 0.00025; tgo, tgi = [], []
    for iu in range(15):
        u, ro_l, ri_l = iu / 14.0, [], []
        for iv in range(9):
            v = iv / 8.0; z_t = (-hh + bv) + 2.0 * (hh - bv) * v
            ang_b, ang_w = a_t0 - 0.56 * u, a_t0 - 0.66 * u + 0.04 * math.sin(2.0 * math.pi * u + 0.7 * v) * (u ** 1.2)
            rad_b = R + 0.00028 + 0.00062 * (u ** 1.55) * (0.88 + 0.12 * math.sin(math.pi * v)) + 0.00012 * (0.5 + 0.5 * math.sin(2.0 * math.pi * u + 0.8 * v)) * (u ** 1.3)
            rad_w = R + 0.00028 + 0.00072 * math.sin(0.62 * math.pi * (u ** 1.15)) + 0.00016 * (0.5 + 0.5 * math.sin(2.6 * math.pi * u + 1.1 * v)) * (u ** 1.3)
            z_w = _clamp(z_t + 0.0003 * math.sin(math.pi * v) * math.sin(1.8 * math.pi * u) * (u ** 1.4), -hh + bv, hh - bv)
            ro_l.append(_nv((rad_b * math.cos(ang_b), rad_b * math.sin(ang_b), z_t), (rad_w * math.cos(ang_w), rad_w * math.sin(ang_w), z_w)))
            ri_l.append(_nv(((rad_b - thk_t) * math.cos(ang_b), (rad_b - thk_t) * math.sin(ang_b), z_t), ((rad_w - thk_t) * math.cos(ang_w), (rad_w - thk_t) * math.sin(ang_w), z_w)))
        tgo.append(ro_l); tgi.append(ri_l)
    def _tfc(vs: tuple[Any, ...], sm: bool) -> None:
        ft = bm.faces.new(vs); ft.smooth, ft.material_index = sm, 0
        for lp in ft.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
    for iu in range(14):
        for iv in range(8):
            _tfc((tgo[iu][iv], tgo[iu][iv + 1], tgo[iu + 1][iv + 1], tgo[iu + 1][iv]), True)
            _tfc((tgi[iu][iv], tgi[iu + 1][iv], tgi[iu + 1][iv + 1], tgi[iu][iv + 1]), True)
        _tfc((tgo[iu][8], tgi[iu][8], tgi[iu + 1][8], tgo[iu + 1][8]), False); _tfc((tgo[iu][0], tgo[iu + 1][0], tgi[iu + 1][0], tgi[iu][0]), False)
    for iv in range(8):
        _tfc((tgo[14][iv], tgo[14][iv + 1], tgi[14][iv + 1], tgi[14][iv]), False); _tfc((tgi[0][iv], tgi[0][iv + 1], tgo[0][iv + 1], tgo[0][iv]), False)
    roll = FX.finish_mesh("Hero_V21_SingleRoll", bm, [mats["tp_2ply"], mats["core"], mats["cavity"]], col, root, weld=False, recalc=False, split_sharp=False); FX.set_blur(roll, False); prev_rot: tuple[float, float, float] | None = None
    for fr in sorted(set([1, 108] + list(range(108, 158, 2)) + [156, 168, 172, 240, 336, 374, 394] + list(range(394, 427, 2)) + [425, 437])):
        pos, rot = C.single_roll_pose(float(fr)); u_rot = SA.unwrap_euler_xyz(rot, prev_rot); prev_rot = u_rot; FX.kf(roll, fr, location=Vector(pos), rotation_euler=Euler(u_rot, "XYZ"))
    SA.set_fcurve_interp(roll, "BEZIER", handle_type="AUTO_CLAMPED"); roll.shape_key_add(name="Basis", from_mix=False); sk = roll.shape_key_add(name="BlastBurst", from_mix=False)
    for idx, v in enumerate(roll.data.vertices): sk.data[idx].co = blast_map.get(idx, v.co.copy())
    for fr, val in ((1, 0.0), (int(_EV["single_roll_hit"]) - 1, 0.0), (int(_EV["single_roll_hit"]), 0.24), (int(_EV["single_roll_shred"]), 0.96), (int(_EV["single_roll_shred"]) + 4, 1.0), (374, 1.0), (int(_EV["rewind_roll_heal"]), 0.48), (406, 0.0), (437, 0.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(roll.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(roll, [(1, 240), (366, 437)], total_frames=_TF)
    pieces, dust_puff = FX.build_single_shred_burst(col, root, mats); return roll, pieces, dust_puff

def _build_16roll_stack_and_plug(col: Any, stack_root: Any, mats: dict[str, Any]) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object], bpy.types.Object, list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object]]:
    """Synced 4-pack uncut rolls -> world-continuous bore cutaway + pre-punched circular cores with CoreIntactL/R + layered tissue wad."""
    full_rolls, rolls, cut_halves, breaches, intacts, breach_ev, rng_st = [], [], [], [], [], [], random.Random(21016)
    bx_eff = {fr: C.bullet_x(float(fr)) - C.stack_kick_x(float(fr)) for fr in range(875, 1106)}
    bx_max, cur_m = {}, -1e9
    for fr in range(875, 1106): cur_m = max(cur_m, bx_eff[fr]); bx_max[fr] = cur_m
    for i in range(_STACK_N):
        xc, is_last, vis_start = C.roll_center_x(i), (i == _STACK_N - 1), int(_pack_t0(i))
        rz_i, tx_i, ty_i, dy_i, sz_i = (0.0, 0.0, 0.0, 0.0, 1.0) if is_last else (rng_st.uniform(0.68 * math.pi, 1.32 * math.pi), rng_st.uniform(-0.032, 0.032), rng_st.uniform(-0.032, 0.032), rng_st.uniform(-0.0045, 0.0045), rng_st.uniform(0.975, 1.022))
        t_land = next((f for f in range(vis_start, 600) if C.stack_roll_progress(i, float(f)) >= 0.999), vis_start + 22)
        bm_u = bmesh.new(); _add_roll_sector(bm_u, bm_u.loops.layers.uv.verify(), 0.0, 2.0 * math.pi, 64, _ROLL_RAD, _CORE_RAD, 0.5 * _ROLL_H, 12, False)
        rf = FX.finish_mesh(f"Hero_V21_RollFull_{i:02d}", bm_u, [mats["tp_1ply"], mats["core"]], col, stack_root, split_sharp=False); FX.set_blur(rf, False)
        kfs = sorted(set(list(range(vis_start, max(586, t_land + 8), 2)) + [f for f in (vis_start, t_land, t_land + 3, t_land + 7, 530, 570, 586, 598, 600, 604) if f >= vis_start]))
        for fr in kfs:
            ff, prog = float(fr), C.stack_roll_progress(i, float(fr)); sq = math.sin(math.pi * _clamp((ff - t_land) / 7.0, 0.0, 1.0)) if t_land <= ff <= t_land + 7.0 else 0.0
            p_rf = C.stack_roll_pos(i, ff); FX.kf(rf, fr, location=Vector((p_rf[0], p_rf[1] + dy_i * prog, p_rf[2] + 0.5 * _ROLL_H * (sz_i - 1.0))), rotation_euler=Euler((0.12 * math.sin(math.pi * prog) + tx_i * prog, ty_i * prog, rz_i), "XYZ"), scale=Vector((1.0 + 0.005 * sq, 1.0 + 0.005 * sq, sz_i * (1.0 - 0.015 * sq))))
        SA.set_fcurve_interp(rf, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rf, [(vis_start, 645 if i in (12, 13) else 875)], total_frames=_TF); full_rolls.append(rf)

        bm_b = bmesh.new(); _add_roll_sector(bm_b, bm_b.loops.layers.uv.verify(), 0.0, math.pi, 48, _ROLL_RAD, _CORE_RAD, 0.5 * _ROLL_H, 44, True, nr_cut=24, split_core=True, r_out_right=(0.0394 if is_last else None))
        ro = FX.finish_mesh(f"Hero_V21_Roll_{i:02d}", bm_b, [mats["tp_1ply_cut"], mats["core"]], col, stack_root, recalc=False); ro.location = Vector((xc, 0.0, 0.0))
        ro.shape_key_add(name="Basis", from_mix=False)
        x_r1, n_r = ((float(C.BULLET_PEAK_X) - xc + 0.0020) if is_last else _ROLL_RAD), (4 if is_last else 5)
        xl_knots = [-_ROLL_RAD + j * (_ROLL_RAD - _CORE_RAD) / 4.0 for j in range(5)]
        xr_knots = [_CORE_RAD + j * (x_r1 - _CORE_RAD) / float(n_r) for j in range(n_r + 1)]
        dl, dr = (_ROLL_RAD - _CORE_RAD) / 4.0, (x_r1 - _CORE_RAD) / float(n_r)
        sk_ls = [ro.shape_key_add(name=f"TunnelLeft_{j}", from_mix=False) for j in range(len(xl_knots))]
        sk_rs = [ro.shape_key_add(name=f"TunnelRight_{j}", from_mix=False) for j in range(len(xr_knots))]
        for idx, v in enumerate(ro.data.vertices):
            co = v.co.copy(); r_xy = math.hypot(co.x, co.y)
            if r_xy < _CORE_RAD - 0.00009 or (r_xy < _CORE_RAD + 0.00015 and co.y > 0.0001): continue
            if abs(co.z) >= 0.0215 or co.y >= 0.0205: continue
            wx = xc + co.x; u_st = _clamp((wx - _STACK_X0) / max(1e-5, _STACK_X1 - _STACK_X0), 0.0, 1.0)
            r_edge = 0.0394 if (is_last and co.x > 0.0) else _ROLL_RAD
            edge_d = _smooth(0.0008, 0.0032, r_edge - abs(co.x)) * _smooth(0.0, 0.0030, abs(co.x) - _CORE_RAD)
            r_base = _lerp(0.0130, 0.0130 + 0.0004 * u_st, _smooth(0.0, 0.0030, abs(co.x) - _CORE_RAD))
            r_b, az = r_base * (1.0 + edge_d * (0.055 * math.sin(145.0 * wx) + 0.038 * math.cos(210.0 * co.z))), abs(co.z)
            if az < r_b: y_req, z_off = math.sqrt(max(0.0, r_b * r_b - co.z * co.z)) + 0.0008 * edge_d, 0.0014 * edge_d * _smooth(0.005, r_b, az) * (1.0 if co.z >= 0.0 else -1.0)
            elif az < r_b + 0.0042: lip = _smooth(r_b + 0.0042, r_b, az); y_req, z_off = 0.0022 * (lip ** 1.35), 0.0011 * lip * (1.0 if co.z >= 0.0 else -1.0)
            else: continue
            if y_req <= co.y: continue
            sx, seam_ok, w_c = (-1.0 if co.x <= 0.0 else 1.0), ((co.x < 0.0 and i > 0) or (co.x > 0.0 and not is_last)), _smooth(_CORE_RAD + 0.0045, _CORE_RAD, abs(co.x))
            dx_c = (sx * math.sqrt(max(1e-6, _CORE_RAD * _CORE_RAD - min(y_req, _CORE_RAD * 0.94) ** 2)) - co.x) * w_c if w_c > 0.0 else 0.0
            dx_o = (sx * (r_edge + 0.0002) - co.x) if (seam_ok and abs(co.x) >= r_edge - 0.0008) else ((sx * (r_edge - 0.00025) - co.x) if (not seam_ok and abs(co.x) > r_edge - 0.00025) else 0.0)
            delta = Vector((dx_c + dx_o, y_req - co.y, z_off))
            if co.x <= 0.0:
                x_cl = _clamp(co.x, xl_knots[0], xl_knots[-1])
                for j, xk in enumerate(xl_knots):
                    w = max(0.0, 1.0 - abs(x_cl - xk) / dl)
                    if w > 0.0: sk_ls[j].data[idx].co = co + delta * w
            elif co.x <= x_r1 + 0.0012:
                x_cr = _clamp(co.x, xr_knots[0], xr_knots[-1])
                for j, xk in enumerate(xr_knots):
                    w = max(0.0, 1.0 - abs(x_cr - xk) / dr)
                    if w > 0.0: sk_rs[j].data[idx].co = co + delta * w

        f_cl = next((f for f in range(876, 1046) if bx_eff[f] >= xc - _CORE_RAD - 0.0025), 1044)
        f_cr = next((f for f in range(876, 1046) if bx_eff[f] >= xc + _CORE_RAD + 0.0025), 1044)
        f_a0 = next((f for f in range(876, 1045) if bx_eff[f] >= xc - _ROLL_RAD - 0.018), 980)
        f_a1 = 1046 if is_last else next((f for f in range(f_a0, 1046) if bx_eff[f] >= xc + _ROLL_RAD + 0.018), 1045)
        for fr in sorted(set([1, max(875, f_a0 - 1), max(875, f_cr - 1), f_cr] + list(range(f_a0, f_a1 + 1)) + [min(1104, f_a1 + 1), 1104])):
            x_cur = -1.0 if fr < 876 else ((bx_max[fr] if is_last else bx_eff[fr]) - xc)
            for sk_k, xk in zip(sk_ls, xl_knots): sk_k.value = _smooth(xk, xk + 0.0036, x_cur + 0.0020); sk_k.keyframe_insert("value", frame=fr)
            for sk_k, xk in zip(sk_rs, xr_knots):
                lead_r = 0.0020 if not is_last else _lerp(0.0020, 0.0012, _smooth(_CORE_RAD, x_r1, xk))
                sk_k.value = 0.0 if fr < f_cr else _smooth(xk, xk + 0.0036, x_cur + lead_r); sk_k.keyframe_insert("value", frame=fr)

        intacts.extend((FX.build_core_intact_plug(f"Hero_V21_CoreIntactL_{i:02d}", -1.0, f_cl, mats["core"], col, ro), FX.build_core_intact_plug(f"Hero_V21_CoreIntactR_{i:02d}", 1.0, f_cr, mats["core"], col, ro)))
        breaches.extend((FX.build_core_breach(f"Hero_V21_CoreBreachL_{i:02d}", i, -1.0, f_cl, mats["core_breach"], col, ro), FX.build_core_breach(f"Hero_V21_CoreBreachR_{i:02d}", i, 1.0, f_cr, mats["core_breach"], col, ro)))
        breach_ev.append((f_cl, xc - _CORE_RAD))
        if not is_last: breach_ev.append((f_cr, xc + _CORE_RAD))
        if is_last:
            sk_d = ro.shape_key_add(name="DomeBackBulge", from_mix=False); cap_loc = (_DOME_MAX_X - xc) - 0.0026
            for idx, v in enumerate(ro.data.vertices):
                co = v.co.copy(); g = math.exp(-((math.hypot(co.y, co.z) / 0.0235) ** 2.0)) * _smooth(0.0, 0.006, 0.5 * _ROLL_H - abs(co.z)) * _smooth(0.014, 0.036, co.x) if co.x > 0.014 else 0.0
                if g > 0.0: sk_d.data[idx].co = Vector((min(cap_loc, co.x + _DOME_PEAK * 0.66 * g), co.y * (1.0 - 0.018 * g), co.z * (1.0 - 0.018 * g)))
            for fr in sorted(set([1, 994, 995] + list(range(996, 1084, 2)) + [1005, 1042, 1062, 1080, 1104])): sk_d.value = C.rear_bulge_factor(float(fr)); sk_d.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(ro.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(876, 1104)], total_frames=_TF)
        bm_f = bmesh.new(); _add_roll_sector(bm_f, bm_f.loops.layers.uv.verify(), math.pi, 2.0 * math.pi, 32, _ROLL_RAD, _CORE_RAD, 0.5 * _ROLL_H, 10, True, nr_cut=10, split_core=False)
        ch = FX.finish_mesh(f"Hero_V21_RollCutHalf_{i:02d}", bm_f, [mats["tp_1ply"], mats["core"]], col, ro); lag = 0.0 if i < 8 else float(i - 7) * 0.45
        for fr in sorted(set([1, 875, 876] + list(range(876, 892, 2)) + [892])):
            w = C.cutaway_open_weight(max(876.0, float(fr) - lag)) if fr >= 876 else 0.0; FX.kf(ch, fr, location=Vector((0.0, -0.036 * w, -0.240 * (w ** 1.35))), rotation_euler=Euler((0.46 * w, 0.0, 0.0), "XYZ"))
        SA.set_fcurve_interp(ch, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ch, [(876, 885 + int(math.ceil(lag)))], total_frames=_TF); rolls.append(ro); cut_halves.append(ch)
    return full_rolls, rolls, cut_halves, FX.build_pulp_plug(col, stack_root, mats), FX.build_cutaway_shreds(col, stack_root, mats, breach_ev), breaches, intacts

def _build_rear_dome_and_lint(col: Any, stack_root: Any, roll_last: bpy.types.Object, mats: dict[str, Any]) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """4 strictly non-overlapping watertight capped rear stop domes (>0.0394, zero y=0 overlap) + eye-clear rear lint flecks."""
    xc16, hh, hh_d, domes = C.roll_center_x(_STACK_N - 1), 0.5 * _ROLL_H, 0.5 * _ROLL_H - 0.00015, []
    for k, (r_sh, thk, amp_k) in enumerate(((0.0430, 0.00088, 1.00), (0.0421, 0.00088, 0.90), (0.0412, 0.00088, 0.80), (0.0403, 0.00088, 0.72))):
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); nu, nv, a0, a1 = 40, 36, 0.0, 0.457 * math.pi
        g_o = [[bm.verts.new((r_sh * math.cos(a0 + (a1 - a0) * iu / nu), r_sh * math.sin(a0 + (a1 - a0) * iu / nu), -hh_d + 2.0 * hh_d * iv / nv)) for iv in range(nv + 1)] for iu in range(nu + 1)]
        g_i = [[bm.verts.new(((r_sh - thk) * math.cos(a0 + (a1 - a0) * iu / nu), (r_sh - thk) * math.sin(a0 + (a1 - a0) * iu / nu), -hh_d + 2.0 * hh_d * iv / nv)) for iv in range(nv + 1)] for iu in range(nu + 1)]
        for iu in range(nu):
            for iv in range(nv):
                f1, f2 = bm.faces.new((g_o[iu][iv], g_o[iu + 1][iv], g_o[iu + 1][iv + 1], g_o[iu][iv + 1])), bm.faces.new((g_i[iu][iv + 1], g_i[iu + 1][iv + 1], g_i[iu + 1][iv], g_i[iu][iv])); f1.smooth = f2.smooth = True
                for lp in list(f1.loops) + list(f2.loops): lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
            for vs_tb in ((g_o[iu][nv], g_o[iu + 1][nv], g_i[iu + 1][nv], g_i[iu][nv]), (g_i[iu][0], g_i[iu + 1][0], g_o[iu + 1][0], g_o[iu][0])):
                ftb = bm.faces.new(vs_tb); ftb.smooth = False
                for lp in ftb.loops: lp[uv_l].uv = (0.94 - 0.03 * k, 0.90)
        for iv in range(nv):
            ff, fr_f = bm.faces.new((g_i[0][iv], g_o[0][iv], g_o[0][iv + 1], g_i[0][iv + 1])), bm.faces.new((g_o[nu][iv], g_i[nu][iv], g_i[nu][iv + 1], g_o[nu][iv + 1])); ff.smooth = fr_f.smooth = False
            for lp in ff.loops: lp[uv_l].uv = (0.88 - 0.06 * k, 0.92)
            for lp in fr_f.loops: lp[uv_l].uv = FX.cyl_uv(lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, hh)
        sh = FX.finish_mesh(f"Hero_V21_RearDome_{k}", bm, [mats["tp_1ply_cut"]], col, roll_last); sh.visible_shadow = True; sh.shape_key_add(name="Basis", from_mix=False); sk = sh.shape_key_add(name="DomeBulge", from_mix=False); local_cap = (_DOME_MAX_X - xc16) - 0.00028 * k
        for idx, v in enumerate(sh.data.vertices):
            co = v.co.copy(); r_d, th = math.hypot(co.y, co.z), math.atan2(co.z, co.y); g = math.exp(-((r_d / 0.0235) ** 2.0)) * _smooth(0.0, 0.006, hh - abs(co.z))
            sk.data[idx].co = Vector((min(local_cap, co.x + _DOME_PEAK * amp_k * g + 0.00020 * math.cos(8.0 * th + 0.5 * k) * _smooth(0.004, 0.011, r_d) * g), co.y * (1.0 - 0.020 * g), co.z * (1.0 - 0.020 * g)))
        for fr in sorted(set([1, 994, 995] + list(range(996, 1084, 2)) + [1005, 1042, 1062, 1080, 1104])): sk.value = C.rear_bulge_factor(float(fr)); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(sh.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(876, 1104)], total_frames=_TF); domes.append(sh)
    rng, flecks = random.Random(21042), []
    for k in range(24):
        fl = FX.make_torn_flake(f"Hero_V21_RearLint_{k:02d}", rng.uniform(0.0012, 0.0024), rng.uniform(0.0007, 0.0014), rng.uniform(0.0002, 0.0005), 21400 + k, mats["lint"], col, stack_root, shadow=False, blur=True)
        f0 = 1040 + (k % 5); f1 = min(1092, f0 + rng.randint(24, 34)); ang = -0.44 * math.pi + 0.88 * math.pi * (k / 23.0) + rng.uniform(-0.05, 0.05)
        r_rim, rv = rng.uniform(0.010, 0.022), rng.uniform(0.018, 0.042)
        p0 = Vector((min(0.2950, _STACK_X1 - 0.0060 + 0.0010 * math.exp(-((r_rim / 0.022) ** 2.0))), max(-0.0030, r_rim * math.cos(ang)), r_rim * math.sin(ang)))
        vel, spn = Vector((rng.uniform(-0.028, -0.008), rv * math.cos(ang), rv * math.sin(ang))), Vector((rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(-20, 20)))
        for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f0 + 2, f1])):
            t, u = (fr - f0) / _FPS, _clamp((fr - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            pos = p0 + vel * ((1.0 - math.exp(-5.8 * t)) / 5.8) + Vector((0.0, 0.0, -0.03 * t * t))
            pos.y, pos.x = max(-0.0040, pos.y), min(pos.x, 0.2960 - max(0.0, C.stack_kick_x(float(fr))))
            sc = 1.10 * _smooth(0.0, 0.12, u) * (1.0 - 0.85 * _smooth(0.68, 1.0, u))
            FX.kf(fl, fr, location=pos, rotation_euler=Euler((spn.x * t, spn.y * t, spn.z * t), "XYZ"), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(f0, f1)], total_frames=_TF); flecks.append(fl)
    return domes, flecks

def build_v21_rolls_and_stop(scene: Any, col: Any, local_root: Any) -> dict[str, Any]:
    """Build V21 soft-quilted 2-ply roll + conical burst/dust, synced 4-packs, continuous bore + circular punched cores, folded wad & 4-layer dome."""
    _ = scene; root_obj = _resolve_root(local_root); mats = FX.build_materials(); stack_root = bpy.data.objects.new("Hero_V21_StackRoot", None)
    stack_root.parent, stack_root.hide_render, stack_root.hide_viewport = root_obj, True, True; col.objects.link(stack_root)
    for fr in sorted(set([1, 875] + list(range(876, 918, 2)) + [1056] + list(range(1058, 1100, 2)) + [1104, 1105, _TF])): FX.kf(stack_root, fr, location=Vector((C.stack_kick_x(float(fr)), 0.0, 0.0)))
    SA.set_fcurve_interp(stack_root, "BEZIER", handle_type="AUTO_CLAMPED"); single_roll, single_ribbons, dust_puff = _build_single_roll_and_confetti(col, root_obj, mats)
    full_rolls, stack_rolls, cut_halves, pulp_plug, shreds, breaches, intacts = _build_16roll_stack_and_plug(col, stack_root, mats); rear_domes, rear_lint = _build_rear_dome_and_lint(col, stack_root, stack_rolls[-1], mats)
    return {"stack_root": stack_root, "single_roll": single_roll, "single_ribbons": single_ribbons, "dust_puff": dust_puff, "stack_rolls_full": full_rolls, "stack_rolls": stack_rolls, "stack_cut_halves": cut_halves, "stack_front_caps": cut_halves, "cutaway_shreds": shreds, "bore_trough": None, "core_breaches": breaches, "core_intacts": intacts, "pulp_plug": pulp_plug, "rear_domes": rear_domes, "rear_lint": rear_lint, "materials": mats}

build_v21_tp_rolls_and_stop = build_v21_rolls_and_stop
