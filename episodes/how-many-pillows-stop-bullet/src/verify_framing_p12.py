#!/usr/bin/env python3
"""verify_framing_p12.py — Pure-Python (ZERO bpy) S3-12 9:16 Framing, Ray-Clearance & Macro DoF QA (<= 350 lines)."""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p12_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
PORTRAIT_WINDOWS: tuple[tuple[int, int], ...] = (
    (73, 165), (166, 255), (346, 495), (861, 990), (991, 1141), (1226, C.TOTAL_FRAMES),
)


def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    p = C.camera_pose_at(float(f))
    return (p["loc"], p["tgt"], float(p["lens_mm"]), float(p["fstop"]), float(p["focus_dist"]), float(p["roll_deg"]))


def _is_portrait(f: int) -> bool:
    return any(a <= f <= b for a, b in PORTRAIT_WINDOWS)


def _ray_hits_aabb(p0: Vec3, p1: Vec3, bmin: Vec3, bmax: Vec3) -> bool:
    tmin, tmax = 0.0, 1.0
    for i in range(3):
        d = p1[i] - p0[i]
        if abs(d) < 1e-12:
            if p0[i] < bmin[i] or p0[i] > bmax[i]:
                return False
        else:
            t1, t2 = (bmin[i] - p0[i]) / d, (bmax[i] - p0[i]) / d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return False
    return True


def _check_room_and_continuity() -> list[str]:
    issues: list[str] = []
    cuts = set(C.HARD_CUT_PRE_FRAMES)
    prev_loc: Vec3 | None = None
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, _, lens, fstop, focus, _ = _pose(float(fr))
        if abs(loc[0]) > C.CAM_X_LIMIT:
            issues.append(f"f={fr}: |cam_x|={abs(loc[0]):.3f} > {C.CAM_X_LIMIT}")
        if not (C.CAM_Y_MIN <= loc[1] <= C.CAM_Y_MAX):
            issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside [{C.CAM_Y_MIN},{C.CAM_Y_MAX}]")
        if not (C.CAM_Z_MIN <= loc[2] <= C.CAM_Z_MAX):
            issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside [{C.CAM_Z_MIN},{C.CAM_Z_MAX}]")
        if abs(fstop - C.dof_fstop_at(fr)) > 1e-9 or abs(focus - C.dof_dist_at(fr)) > 1e-9:
            issues.append(f"f={fr}: dof helper mismatch")
        if prev_loc is not None and (fr - 1) not in cuts and math.dist(prev_loc, loc) > 0.30:
            issues.append(f"f={fr}: unflagged cam jump {math.dist(prev_loc, loc):.3f}m after f={fr-1}")
        prev_loc = loc
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 24):
            a, b = _pose(fr), _pose(fr + 12)
            if math.dist(a[0], b[0]) < 0.0005 and math.dist(a[1], b[1]) < 0.0005 and abs(b[2] - a[2]) < 0.02:
                issues.append(f"frozen_hold {name} f={fr}..{fr+12}")
    return issues[:24]


def _check_physics_and_locks() -> tuple[list[str], dict[str, float]]:
    issues = _check_room_and_continuity()
    # 1. Exact locked scalar anchors & curves
    if abs(C.Y_STACK_BACK - (C.Y_STACK_FRONT + C.N_PILLOWS * C.PILLOW_THICK)) > 1e-9:
        issues.append("Y_STACK_BACK mismatch")
    if C.EV["bgm_resume"] - C.EV["bgm_silence_start"] != 18 or len(C.QA_HERO_FRAMES) != 45:
        issues.append("bgm_silence or QA_HERO_FRAMES count mismatch")
    for idx in range(C.N_PILLOWS):
        exp_y = C.Y_STACK_FRONT + (idx + 0.5) * C.PILLOW_THICK
        if abs(C.pillow_stack_y(idx) - exp_y) > 1e-9:
            issues.append(f"pillow_stack_y({idx}) mismatch")
    if C.stack_pillow_progress(0, 350) != 0.0 or any(C.stack_pillow_progress(i, 480) != 1.0 for i in range(C.N_PILLOWS)):
        issues.append("stack_pillow_progress bounds error")
    if C.pillow8_bulge_at(862) != 0.0 or C.pillow8_bulge_at(878) != 1.0 or C.pillow8_bulge_at(1141) != 1.0 or abs(C.pillow8_bulge_at(1250) - 0.75) > 1e-6:
        issues.append("pillow8_bulge_at curve error")
    if C.blanket_pull_at(1230) != 0.0 or not (0.45 <= C.blanket_pull_at(1257.5) <= 0.55) or C.blanket_pull_at(1285) != 1.0:
        issues.append("blanket_pull_at curve error")

    # 2. Bullet trajectory monotonicity, exact event hits, deceleration & visibility
    for lbl, rng, dec in (("shot1", range(2, 256), False), ("rewind", range(258, 341), True), ("shot2", range(502, 877), False)):
        ys = [C.bullet_pos_at(fr)[1] for fr in rng]
        if not all((ys[i + 1] <= ys[i] + 1e-9) if dec else (ys[i + 1] >= ys[i] - 1e-9) for i in range(len(ys) - 1)):
            issues.append(f"{lbl}_monotonicity_fail")
    for fr, exp_y in (
        (2, C.Y_MUZZLE), (148, C.Y_SINGLE_PILLOW), (200, C.Y_FOREHEAD), (228, C.Y_HEAD_EXIT),
        (340, C.Y_MUZZLE), (502, C.Y_MUZZLE), (562, C.Y_STACK_FRONT), (876, C.Y_STACK_BACK + 0.032),
    ):
        got = C.bullet_pos_at(fr)[1]
        if abs(got - exp_y) > 1e-4:
            issues.append(f"bullet_y({fr})={got:.4f} != {exp_y:.4f}")
    # Verify decelerating drag across 576..876
    vs = [C.bullet_pos_at(fr + 1)[1] - C.bullet_pos_at(fr)[1] for fr in range(576, 876)]
    if not all(vs[i + 1] <= vs[i] + 1e-7 for i in range(len(vs) - 1)):
        issues.append("shot2_drag_not_decelerating")
    if C.bullet_visible_at(1) or not C.bullet_visible_at(2) or not C.bullet_visible_at(340) or C.bullet_visible_at(341) or C.bullet_visible_at(501) or not C.bullet_visible_at(502) or not C.bullet_visible_at(1141) or C.bullet_visible_at(1142):
        issues.append("bullet_visible_at window mismatch")

    # 3. Beat 4A exact d(cam - bullet)/df == 0 lock on 520..565 & gun/pillow clearance
    gun_min, gun_max = (-0.018, C.Y_GUN_REAR, 1.140), (0.018, C.Y_MUZZLE, 1.305)
    b520 = C.bullet_pos_at(520.0)
    l520 = _pose(520.0)[0]
    off0 = (l520[0] - b520[0], l520[1] - b520[1], l520[2] - b520[2])
    max_lock_drift = 0.0
    for fr in range(520, 566):
        loc = _pose(float(fr))[0]
        bp = C.bullet_pos_at(float(fr))
        drift = max(abs((loc[0] - bp[0]) - off0[0]), abs((loc[1] - bp[1]) - off0[1]), abs((loc[2] - bp[2]) - off0[2]))
        max_lock_drift = max(max_lock_drift, drift)
        if _ray_hits_aabb(loc, bp, gun_min, gun_max):
            issues.append(f"bullet_cam_gun_occ_f{fr}")
            break
    if max_lock_drift > 1e-6:
        issues.append(f"bullet_cam_lock_drift={max_lock_drift:.2e} > 1e-6")
    if _pose(570.0)[0][1] >= C.Y_STACK_FRONT - 0.04:
        issues.append(f"bullet_cam_clips_pillow1_f570 cam_y={_pose(570.0)[0][1]:.3f}")

    # 4. Beat 4B (571..860) X-ray lens & bullet lock at NDC (0.0, +0.06) + f/16..f/22
    max_xray_err = 0.0
    for fr in range(571, 861):
        loc, tgt, lens, fstop, focus, roll = _pose(float(fr))
        nx, ny, nd = QA.project_world_to_ndc(C.bullet_pos_at(float(fr)), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        err = max(abs(nx), abs(ny - 0.06))
        max_xray_err = max(max_xray_err, err)
        if not (16.0 <= fstop <= 22.0):
            issues.append(f"4B_fstop_f{fr}={fstop:.1f} outside [16,22]")
            break
        if loc[0] < C.PILLOW_HALF_X + 0.20 or nd < 0.20:
            issues.append(f"4B_pillow_clip_f{fr} cam_x={loc[0]:.3f}")
            break
    if max_xray_err > 0.005:
        issues.append(f"4B_xray_ndc_err={max_xray_err:.4f} > 0.005")

    # 5. Ray-clearance from camera to BOTH hero eyes past single pillow (1B) & 8-pillow stack (3, 5, 6A)
    single_min = (-C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW - 0.5 * C.PILLOW_THICK, C.Z_LINE - C.PILLOW_HALF_Z)
    single_max = (C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW + 0.5 * C.PILLOW_THICK, C.Z_LINE + C.PILLOW_HALF_Z)
    stack_min = (-C.PILLOW_HALF_X, C.Y_STACK_FRONT, C.Z_LINE - C.PILLOW_HALF_Z)
    stack_max = (C.PILLOW_HALF_X, C.Y_STACK_BACK, C.Z_LINE + C.PILLOW_HALF_Z)
    eyes_lr = ((-0.032, C.HERO_EYES_WORLD[1], C.HERO_EYES_WORLD[2]), (0.032, C.HERO_EYES_WORLD[1], C.HERO_EYES_WORLD[2]))
    for fr in (90, 120, 150):
        loc = _pose(float(fr))[0]
        if any(_ray_hits_aabb(loc, ep, single_min, single_max) for ep in eyes_lr):
            issues.append(f"eye_occluded_single_pillow_f{fr}")
    for fr in (385, 445, 475, 868, 915, 975, 1008, 1080, 1115):
        loc = _pose(float(fr))[0]
        if any(_ray_hits_aabb(loc, ep, stack_min, stack_max) for ep in eyes_lr):
            issues.append(f"eye_occluded_8stack_f{fr}")

    return issues, {
        "max_lock_drift": max_lock_drift,
        "max_xray_err": max_xray_err,
        "forehead_gap_mm": (C.Y_FOREHEAD - C.Y_BULLET_STOP) * 1000.0,
    }


def _dof_span_for_frame(f: int, box_span: float) -> float:
    for a, b, sp in (
        (1, 72, 0.085), (496, 519, 0.065), (520, 570, 0.016),
        (571, 860, 0.022), (861, 990, 0.042), (991, 1141, 0.095),
        (1142, 1225, 0.080), (1226, C.TOTAL_FRAMES, 0.045),
    ):
        if a <= f <= b:
            return sp
    return min(box_span, 0.140)


def _check_anchors(f: int, proj: Any) -> list[str]:
    fails: list[str] = []

    def _req(pts: tuple[tuple[str, Vec3], ...], mx: float, y0: float, y1: float) -> None:
        for lbl, pt in pts:
            nx, ny, nd = proj(pt)
            if nd < 0.12 or abs(nx) > mx or not (y0 <= ny <= y1):
                fails.append(f"{lbl}({nx:+.2f},{ny:+.2f},d={nd:.2f})")

    if f <= 72:
        _req((
            ("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])),
            ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])),
            ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),
        ), 0.82, -0.48, 0.72)
    elif 73 <= f <= 165:
        _req((("single_pillow", (0.0, C.Y_SINGLE_PILLOW, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.65)
    elif 166 <= f <= 255:
        _req((("forehead", C.HERO_FOREHEAD_WORLD), ("bullet", C.bullet_pos_at(f))), 0.82, -0.46, 0.65)
    elif 256 <= f <= 345:
        _req((("rewind_bullet", C.bullet_pos_at(f)),), 0.50, -0.35, 0.55)
    elif 346 <= f <= 495:
        _req((("stack_front", (0.0, C.Y_STACK_FRONT, C.Z_LINE)), ("stack_back", (0.0, C.Y_STACK_BACK, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.46, 0.68)
    elif 496 <= f <= 519:
        _req((("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)), ("bullet", C.bullet_pos_at(f))), 0.82, -0.46, 0.68)
    elif 520 <= f <= 570:
        bp = C.bullet_pos_at(f)
        _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN, C.Z_LINE))), 0.72, -0.35, 0.45)
    elif 571 <= f <= 860:
        bx, by, bd = proj(C.bullet_pos_at(f))
        if bd < 0.20 or abs(bx) > 0.005 or abs(by - 0.06) > 0.005:
            fails.append(f"xray_center({bx:+.4f},{by:+.4f})")
    elif 861 <= f <= 990:
        _req((("bulge", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("nose", C.HERO_NOSE_WORLD), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.60)
    elif 991 <= f <= 1141:
        _req((("bulge", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.60)
    elif 1142 <= f <= 1225:
        _req((
            ("clockL", (C.CLOCK_POS[0] - 0.08, C.CLOCK_POS[1], C.CLOCK_POS[2] + 0.045)),
            ("clockR", (C.CLOCK_POS[0] + 0.08, C.CLOCK_POS[1], C.CLOCK_POS[2] + 0.045)),
            ("lamp", (C.LAMP_POS[0], C.LAMP_POS[1], C.LAMP_POS[2] + 0.22)),
        ), 0.84, -0.48, 0.72)
    else:
        _req((("eyes", C.HERO_EYES_WORLD), ("chin_duvet", (0.0, 1.155, 1.135))), 0.78, -0.48, 0.58)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = tuple(0.5 * (a0[i] + a1[i]) for i in range(3))
    cx, cy, td = proj(ctr)
    max_y_box = 0.86 if _is_portrait(f) else 0.72
    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll,
        max_abs_x=0.86, min_y=-0.48, max_y=max_y_box, min_depth=0.12,
        sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )

    fails: list[str] = []
    if td < 0.12:
        fails.append(f"hero_depth={td:.3f}<0.12")
    if not box["passed"]:
        fails.extend(box["violations"])
    if not (-0.24 <= cy <= 0.60):
        fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.60]")

    eyes_y, crown_y = None, None
    if _is_portrait(f):
        ex, eyes_y, ed = proj(C.HERO_EYES_WORLD)
        _, crown_y, cd = proj(C.HERO_CROWN_WORLD)
        if ed < 0.12 or abs(ex) > 0.82 or not (-0.15 <= eyes_y <= 0.58):
            fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[-0.15,+0.58]")
        if cd < 0.12 or crown_y > 0.86:
            fails.append(f"crown_y={crown_y:+.2f} > 0.86")

    dof_cov = 9.99
    if focus < 0.90:
        span_m = _dof_span_for_frame(f, box["depth_span_m"])
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, span_m, min_coverage_ratio=0.75)
        dof_cov = dof["coverage"]
        if not dof["passed"]:
            fails.append(f"macro_dof cov={dof_cov:.2f} (rec f/{dof['recommended_fstop']:.1f})")

    fails.extend(_check_anchors(f, proj))
    return {
        "tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y,
        "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]),
        "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails,
    }


def main() -> int:
    t0 = time.perf_counter()
    samples: list[tuple[str, int]] = [
        (f"{name}:{k}", fr)
        for name, f0, f1 in C.SUBSHOTS
        for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))
    ]
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_and_locks()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    failed = [r for r in results if not r["passed"]]
    bar = "=" * 120
    print(f"{bar}\nS3-12 PILLOWS FRAMING, RAY-CLEARANCE, BULLET-LOCK & MACRO-DOF QA — {C.SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        ey = f" eye={r['eyes_y']:+.2f}" if r["eyes_y"] is not None else "         "
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        dc = f" dof={r['dof_cov']:.2f}" if r["dof_cov"] < 9.0 else "         "
        print(
            f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:26s} | f={r['frame']:4d} | "
            f"CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{ey}{cr}{dc} | "
            f"{r['lens']:4.1f}mm/f{r['fstop']:4.1f}"
        )
    print(bar)
    if failed or phys_issues:
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for pi in phys_issues:
            print(f"  [FAIL] physics/room: {pi}")
        return 1
    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) | forehead_gap={m['forehead_gap_mm']:.1f}mm | "
        f"bcam_drift={m['max_lock_drift']:.1e} | xray_err={m['max_xray_err']:.4f} | {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
