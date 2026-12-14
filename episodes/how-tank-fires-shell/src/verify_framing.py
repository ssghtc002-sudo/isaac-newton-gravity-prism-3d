#!/usr/bin/env python3
"""verify_framing.py — Fast (<0.2s) Pure-Python 9:16 NDC & Ray-Clearance QA (`how-tank-fires-shell`)."""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_framing_qa as QA  # noqa: E402
import tank_contract as C  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.58
CTR_MIN_Y = -0.45  # Strictly clear of pixel-locked subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.15
MIN_OV_X = 0.45
MIN_OV_Y = 0.30


def _active_focus_aabb(f: int) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active on-screen hero AABB (bridges breech->chamber at f=450 & muzzle lead-in f=919..995)."""
    if 435 <= f <= 450:
        return ((-0.34, -0.18, -0.20), (0.58, 0.18, 0.20))
    if 919 <= f < C.EV["muzzle_exit"]:
        return ((C.MUZZLE_X - 0.55, -0.32, -0.32), (C.MUZZLE_X + 0.65, 0.32, 0.32))
    return C.hero_aabb_at(float(f))


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(
        tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    a0, a1 = _active_focus_aabb(f)
    ctr = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]), 0.5 * (a0[2] + a1[2]))
    cx, cy, _ = QA.project_world_to_ndc(
        ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )

    xs: list[float] = []
    ys: list[float] = []
    ds: list[float] = []
    for x in (a0[0], a1[0]):
        for y in (a0[1], a1[1]):
            for z in (a0[2], a1[2]):
                nx, ny, nd = QA.project_world_to_ndc(
                    (x, y, z), loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
                )
                xs.append(nx)
                ys.append(ny)
                ds.append(nd)

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_d, max_d = min(ds), max(ds)
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.90) - max(min_y, -0.50))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} outside [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.3f},min={min_d:.3f})<{MIN_DEPTH_M}")
    if cy < CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{CTR_MIN_Y} (subtitle intrusion)")
    if cy > 0.72:
        failures.append(f"ctrY={cy:+.3f}>0.72 (upper-crop violation)")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= -0.25:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=-0.25")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.005)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.005")

    advisories: list[str] = []
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
    if not dof["passed"]:
        advisories.append(f"dof={dof['dof_m']*1000:.0f}mm(rec f/{dof['recommended_fstop']:.1f})")
    if min_x < -1.0 or max_x > 1.0:
        advisories.append(f"macro_crop_X=[{min_x:+.2f},{max_x:+.2f}]")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "lens": lens, "fstop": fstop, "passed": not failures,
        "failures": failures, "advisories": advisories,
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.append((f"{name}:start", int(f0)))
        samples.append((f"{name}:mid", (int(f0) + int(f1)) // 2))
        samples.append((f"{name}:end", int(f1)))
    for bname, (f0, f1) in C.BEATS.items():
        samples.append((f"BEAT_{bname}:mid", (int(f0) + int(f1)) // 2))
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def _proj(pt: tuple[float, float, float], pose: dict[str, Any]) -> tuple[float, float, float]:
    return QA.project_world_to_ndc(
        pt, pose["loc"], pose["tgt"], float(pose["lens"]), float(pose["roll_deg"]),
        sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )


def _run_r3_pixel_ticket_checks() -> list[str]:
    """Hard-assert all Round-3 unclipped framing tickets: f=90/320 brand, f=565 clean edge, f=810 gauge, f=1110 dart+petals."""
    errs: list[str] = []
    bx, by, bz = C.BRAND_POS
    brand_half_w = 0.110  # "GOYAL S MO 120MM" @ size=0.021 spans ~0.215m

    # 1. f=90 & f=320: full unclipped "GOYAL S MO 120MM" inside |NDC X| <= 0.82
    for f in (90, 320):
        pose = C.camera_pose_at(float(f))
        lx, ly, _ = _proj((bx - brand_half_w, by, bz), pose)
        rx, ry, _ = _proj((bx + brand_half_w, by, bz), pose)
        print(f"  [R3_BRAND f={f:4d}] NDC_X=[{lx:+.3f}, {rx:+.3f}] NDC_Y=[{ly:+.3f}, {ry:+.3f}] (req |X|<=0.82)")
        if abs(lx) > 0.82 or abs(rx) > 0.82:
            errs.append(f"f={f} brand clipped X=[{lx:+.3f},{rx:+.3f}]")
    # f=90 exposed shell stub & "120MM M829A1" stencil inside |NDC X| <= 0.82
    p90 = C.camera_pose_at(90.0)
    sx0 = C.shell_load_x(90.0)
    sh_l, _, _ = _proj((sx0, -0.078, 0.0), p90)
    sh_r, _, _ = _proj((C.BREECH_FRONT_X, -0.078, 0.0), p90)
    st_l, _, _ = _proj((sx0 + 0.395 - 0.075, -0.073, 0.000), p90)
    st_r, _, _ = _proj((sx0 + 0.395 + 0.075, -0.073, 0.000), p90)
    print(f"  [R3_SHELL f=  90] shell_X=[{sh_l:+.3f}, {sh_r:+.3f}] stencil_X=[{st_l:+.3f}, {st_r:+.3f}] (req |X|<=0.82)")
    if max(abs(sh_l), abs(sh_r), abs(st_l), abs(st_r)) > 0.82:
        errs.append(f"f=90 shell/stencil clipped shell=[{sh_l:+.3f},{sh_r:+.3f}] stencil=[{st_l:+.3f},{st_r:+.3f}]")

    # 2. f=565: zero cropped "MM" top-left (brand right edge strictly off-screen left NDC X < -1.04)
    p565 = C.camera_pose_at(565.0)
    br_r, br_y, _ = _proj((bx + brand_half_w, by, bz), p565)
    print(f"  [R3_F565  f= 565] brand_right NDC=({br_r:+.3f}, {br_y:+.3f}) (req X<-1.04)")
    if br_r > -1.04:
        errs.append(f"f=565 brand right edge peeks into frame X={br_r:+.3f}>-1.04")

    # 3. f=565 gauge strictly off-screen right (X > +1.05); f=810 & f=1265 entire gauge bezel unclipped inside NDC Y <= 0.85
    gl_x, gl_y, _ = _proj((0.52 - 0.058, -0.052, 0.182 + 0.098), p565)
    print(f"  [R4_GAUGE f= 565] gauge_left NDC=({gl_x:+.3f}, {gl_y:+.3f}) (req X>+1.05 off-screen)")
    if gl_x < 1.05:
        errs.append(f"f=565 gauge bezel peeks into right edge X={gl_x:+.3f}<+1.05")
    gauge_top = (0.52, -0.052, 0.182 + 0.098 + 0.058)
    for f in (810, 1265):
        pose = C.camera_pose_at(float(f))
        gx, gy, _ = _proj(gauge_top, pose)
        print(f"  [R4_GAUGE f={f:4d}] gauge_top NDC=({gx:+.3f}, {gy:+.3f}) (req |X|<=0.82, Y<=0.85)")
        if gy > 0.85 or abs(gx) > 0.82:
            errs.append(f"f={f} gauge clipped NDC=({gx:+.3f},{gy:+.3f})")

    # 3b. f=1020 muzzle tip & blast core cleanly inside frame
    p1020 = C.camera_pose_at(1020.0)
    mb_l, _, _ = _proj((C.MUZZLE_X, 0.0, 0.0), p1020)
    mb_r, _, _ = _proj((C.MUZZLE_X + 1.25, 0.0, 0.0), p1020)
    print(f"  [R4_BLAST f=1020] muzzle_core NDC_X=[{mb_l:+.3f}, {mb_r:+.3f}] (req |X|<=0.85)")
    if max(abs(mb_l), abs(mb_r)) > 0.85:
        errs.append(f"f=1020 muzzle blast core clipped X=[{mb_l:+.3f},{mb_r:+.3f}]")

    # 4. f=1110: entire tungsten dart (tail..tip) AND all 3 discarding sabot petals inside |NDC X| <= 0.80 + ZERO 2D overlap!
    p1110 = C.camera_pose_at(1110.0)
    _, dx = C.dart_pose(1110.0)
    fin_pts = [
        (dx + lx, 0.0565 * math.cos(math.radians(a)), 0.0565 * math.sin(math.radians(a)))
        for lx in (0.004, 0.118) for a in range(0, 360, 60)
    ]
    fxs, fys = zip(*[(_proj(pt, p1110)[0], _proj(pt, p1110)[1]) for pt in fin_pts])
    fin_box = (min(fxs), max(fxs), min(fys), max(fys))
    print(f"  [F7_FINS f=1110] dart_fins  NDC_X=[{fin_box[0]:+.3f}, {fin_box[1]:+.3f}] NDC_Y=[{fin_box[2]:+.3f}, {fin_box[3]:+.3f}]")

    def _rot_xz(v: tuple[float, float, float], peel: float, ang: float) -> tuple[float, float, float]:
        cp, sp, ca, sa = math.cos(peel), math.sin(peel), math.cos(ang), math.sin(ang)
        x1, y1, z1 = v[0] * cp - v[1] * sp, v[0] * sp + v[1] * cp, v[2]
        return (x1, y1 * ca - z1 * sa, y1 * sa + z1 * ca)

    pboxes: list[tuple[float, float, float, float]] = []
    all_x = [_proj((dx, 0.0, 0.0), p1110)[0], _proj((dx + C.DART_LEN_M, 0.0, 0.0), p1110)[0]]
    all_y = [_proj((dx, 0.0, 0.0), p1110)[1], _proj((dx + C.DART_LEN_M, 0.0, 0.0), p1110)[1]]
    for pd in C.sabot_petal_poses(1110.0):
        px, py, pz = pd["loc"]
        ang, peel = float(pd["angle_rad"]), float(pd["peel_pitch_rad"])
        pts = [
            (px + 0.305 + rv[0], py + rv[1], pz + rv[2])
            for lx in (-0.145, 0.0, 0.148) for da in (-57.5, 0.0, 57.5) for r in (0.012, 0.058)
            for rv in (_rot_xz((lx, r * math.cos(math.radians(da)), r * math.sin(math.radians(da))), peel, ang),)
        ]
        pxs, pys = zip(*[(_proj(pt, p1110)[0], _proj(pt, p1110)[1]) for pt in pts])
        pb = (min(pxs), max(pxs), min(pys), max(pys))
        pboxes.append(pb)
        all_x.extend([pb[0], pb[1]]); all_y.extend([pb[2], pb[3]])
        print(f"  [F7_PETL f=1110] petal_{pd['id']} ({math.degrees(ang):5.1f}deg) NDC_X=[{pb[0]:+.3f}, {pb[1]:+.3f}] NDC_Y=[{pb[2]:+.3f}, {pb[3]:+.3f}]")
    print(f"  [R3_DART  f=1110] dart+3petals NDC_X=[{min(all_x):+.3f}, {max(all_x):+.3f}] NDC_Y=[{min(all_y):+.3f}, {max(all_y):+.3f}] (req |X|<=0.80)")
    if max(abs(min(all_x)), abs(max(all_x))) > 0.80:
        errs.append(f"f=1110 dart+petals clipped X=[{min(all_x):+.3f},{max(all_x):+.3f}]")
    def _gap(b1: tuple[float, float, float, float], b2: tuple[float, float, float, float]) -> float:
        return max(max(b1[0] - b2[1], b2[0] - b1[1]), max(b1[2] - b2[3], b2[2] - b1[3]))
    for i in range(3):
        if _gap(pboxes[i], fin_box) <= 0.0:
            errs.append(f"f=1110 petal_{i} overlaps dart fins!")
        for j in range(i + 1, 3):
            if _gap(pboxes[i], pboxes[j]) <= 0.0:
                errs.append(f"f=1110 petal_{i} overlaps petal_{j}!")
    return errs


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(
        f"9:16 FRAMING & RAY-CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} "
        f"({SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks"
    )
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':36s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
        f"{'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':9s}"
    )
    print("-" * 116)

    failed = [r for r in results if not r["passed"]]
    for r in results:
        st = "PASS" if r["passed"] else "FAIL"
        tx, ty, _ = r["tgt"]
        cx, cy = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{st:4s} | {r['tag']:36s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['min_d']:5.2f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )

    print("-" * 116)
    r3_errs = _run_r3_pixel_ticket_checks()
    print(bar)
    if failed or r3_errs:
        print(f"FAILED: {len(failed)}/{len(results)} framing + {len(r3_errs)} R3 checks failed ({ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for e in r3_errs:
            print(f"  [R3_FAIL] {e}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) + R3 pixel-ticket framing QA in {ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
