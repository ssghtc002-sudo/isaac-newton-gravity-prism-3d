#!/usr/bin/env python3
"""verify_framing_p19.py — Pure-Python V1 (ZERO bpy) S3-19 9:16 Framing, Bullet-Cam Lock & Macro-DoF QA (<= 240L)."""
from __future__ import annotations

import math, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p19_contract as C, studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["6B_SHOCK_HEADSHOT"],)


def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return C.camera_pose_tuple(float(f))


def _is_hero_beat(f: int) -> bool:
    return any(a <= f <= b for a, b in HERO_WINDOWS)


def _active_sub_windows() -> list[tuple[float, float]]:
    ass = _EP_SRC.parent / "subtitles" / "subtitles.ass"
    if not ass.is_file():
        return []
    t = lambda s: sum(float(v) * m for v, m in zip(s.strip().split(":"), (3600.0, 60.0, 1.0)))
    return [(t(ln.split(",", 9)[1]), t(ln.split(",", 9)[2])) for ln in ass.read_text(encoding="utf-8").splitlines() if ln.startswith("Dialogue:")]


def _check_room_and_continuity() -> list[str]:
    issues, cuts, prev_loc = [], set(C.HARD_CUT_PRE_FRAMES), None
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, _, _, fstop, focus, _ = _pose(float(fr))
        if abs(loc[0]) > C.CAM_X_LIMIT: issues.append(f"f={fr}: |cam_x|={abs(loc[0]):.3f} > {C.CAM_X_LIMIT}")
        if not (C.CAM_Y_MIN <= loc[1] <= C.CAM_Y_MAX): issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside room")
        if not (C.CAM_Z_MIN <= loc[2] <= C.CAM_Z_MAX): issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside room")
        if abs(fstop - C.dof_fstop_at(fr)) > 1e-9 or abs(focus - C.dof_dist_at(fr)) > 1e-9: issues.append(f"f={fr}: dof mismatch")
        if prev_loc is not None and (fr - 1) not in cuts and math.dist(prev_loc, loc) > 0.30:
            issues.append(f"f={fr}: unflagged cam jump {math.dist(prev_loc, loc):.3f}m after f={fr - 1}")
        prev_loc = loc
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 24):
            a, b = _pose(fr), _pose(fr + 12)
            if math.dist(a[0], b[0]) < 0.0005 and math.dist(a[1], b[1]) < 0.0005 and abs(b[2] - a[2]) < 0.02:
                issues.append(f"frozen_hold {name} f={fr}..{fr + 12}")
    return issues[:24]


def _check_physics_and_locks() -> tuple[list[str], dict[str, float]]:
    issues = _check_room_and_continuity()
    if C.TOTAL_FRAMES != 1212:
        issues.append(f"total_frames={C.TOTAL_FRAMES} != 1212")
    if abs(C.Z_BAR_CENTER - C.Z_LINE) > 1e-9 or abs((C.Y_BULLET_STOP - C.Y_BAR_FRONT) - C.CRATER_DEPTH) > 1e-9:
        issues.append("gold_bar_axis_or_crater_mismatch")
    if (C.Y_BAR_BACK - C.Y_BULLET_STOP) < 0.020:
        issues.append("gold_bar_back_cushion_too_thin")
    if C.EV["bgm_resume"] - C.EV["bgm_silence_start"] != 18 or len(C.QA_HERO_FRAMES) != 65 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"silence/QA count mismatch (qa={len(C.QA_HERO_FRAMES)})")
    if max(C.QA_HERO_FRAMES) > C.TOTAL_FRAMES:
        issues.append(f"qa_frame_exceeds_total: {max(C.QA_HERO_FRAMES)} > {C.TOTAL_FRAMES}")
    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"subtitle_qa_frame_f{sf}_silent_or_missing")

    if any(abs(C.bullet_pos_at(fr)[0]) > 1e-9 or abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for lbl, rng, dec in (
        ("shot1_fwd", range(2, 307), False),
        ("rewind", range(C.EV["rewind_start"], C.EV["rewind_end"] + 1), True),
        ("slow_carve", range(625, C.EV["bullet_stop"] + 1), False),
    ):
        ys = [C.bullet_pos_at(fr)[1] for fr in rng]
        if not all((ys[i + 1] <= ys[i] + 1e-9) if dec else (ys[i + 1] >= ys[i] - 1e-9) for i in range(len(ys) - 1)):
            issues.append(f"{lbl}_monotonicity_fail")
    for fr, exp_y in (
        (2, C.Y_MUZZLE), (4, C.Y_MUZZLE + 0.060), (6, C.Y_MUZZLE + 0.120),
        (C.EV["live_impact"], C.Y_BAR_FRONT), (C.EV["rewind_end"], C.Y_SLOW_START),
        (C.EV["slow_impact"], C.Y_BAR_FRONT), (C.EV["bullet_stop"], C.Y_BULLET_STOP),
    ):
        if abs(C.bullet_pos_at(fr)[1] - exp_y) > 1e-4:
            issues.append(f"bullet_y({fr})={C.bullet_pos_at(fr)[1]:.4f} != {exp_y:.4f}")
    vs = [C.bullet_pos_at(fr + 1)[1] - C.bullet_pos_at(fr)[1] for fr in range(C.EV["slow_impact"], C.EV["bullet_stop"])]
    if not all(vs[i + 1] <= vs[i] + 1e-7 for i in range(len(vs) - 1)):
        issues.append("slow_carve_not_decelerating")

    # V6 Shot-1 Continuous Bullet-Cam lock (f=22..210, f/7.1 gold bar target visibility, seamless across 78->79)
    if 78 in C.HARD_CUT_PRE_FRAMES: issues.append("frame_78_should_be_seamless_not_hard_cut")
    if abs(C.bullet_hero_scale_at(48) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(1056) - 1.0) > 1e-6:
        issues.append("v38_bullet_hero_scale_mismatch")
    rw_roll = _pose(408.5)[5]
    if not (-4.6 <= rw_roll <= -4.4): issues.append(f"rewind_bank_roll={rw_roll:+.2f} != -4.5")
    b1b_1 = C.BEATS["1B_BULLET_FLIGHT_BAR"][1]
    b0, l0 = C.bullet_pos_at(22.0), _pose(22.0)[0]
    off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
    bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
    max_lock_drift, bcam_ndc_x = 0.0, 0.0
    for fr in range(22, b1b_1 + 1):
        loc, tgt, lens, fstop, foc, roll = _pose(float(fr)); bp = C.bullet_pos_at(float(fr))
        max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
        bctr = (0.0, bp[1] - 0.5 * C.BULLET_LEN * C.bullet_hero_scale_at(float(fr)), C.Z_LINE)
        nx, _, _ = QA.project_world_to_ndc(bctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM); bcam_ndc_x = nx
        gx, gy, gd = QA.project_world_to_ndc((0.0, C.Y_BAR_FRONT, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if fstop < 7.0: issues.append(f"shot1_bulletcam_fstop_f{fr}={fstop:.1f}<7.0"); break
        if not (-0.36 <= nx <= 0.05): issues.append(f"shot1_bullet_ndc_x_f{fr}={nx:+.3f}"); break
        if gd < 0.25 or abs(gx) > 0.85 or not (-0.50 <= gy <= 0.50): issues.append(f"shot1_goldbar_vis_f{fr}=({gx:+.2f},{gy:+.2f},d={gd:.2f})"); break
        if abs(foc - math.dist(loc, bctr)) > 0.005: issues.append(f"shot1_bullet_focus_f{fr}={foc:.4f}"); break
    if max_lock_drift > 1e-6: issues.append(f"shot1_bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    bar_dist_m = C.Y_BAR_FRONT - _pose(float(b1b_1))[0][1]
    if bar_dist_m < 0.25: issues.append(f"1B_bar_crash_f{b1b_1}: dist={bar_dist_m:.3f}m < 0.25m")

    # Beats 4B & 5 centered +X Full-Frame Gold Bar X-Ray
    max_xray_err, max_rim_x = 0.0, 0.0
    for bname, cy_world in (("4B_DENSITY_XRAY", C.Y_BAR_CENTER), ("5_DEAD_STOP_XRAY", C.Y_BULLET_STOP)):
        x0, x1 = C.BEATS[bname]
        for fr in range(x0, x1 + 1):
            loc, tgt, lens, fstop, _, roll = _pose(float(fr))
            nx, ny, nd = QA.project_world_to_ndc((0.0, cy_world, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            rx, _, _ = QA.project_world_to_ndc((0.020, cy_world + C.XRAY_LENS_RAD + 0.006, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            max_xray_err, max_rim_x = max(max_xray_err, abs(nx), abs(ny - 0.05)), max(max_rim_x, abs(rx))
            if C.XRAY_CAM_SIDE != 1 or lens < 104.0 or abs(rx) > 0.86 or not (16.0 <= fstop <= 28.0) or nd < 0.20:
                issues.append(f"{bname}_optics_f{fr}: {lens:.0f}mm f/{fstop:.1f} rim={abs(rx):.2f}"); break
    if max_xray_err > 0.01: issues.append(f"xray_ndc_err={max_xray_err:.4f} > 0.01")
    return issues, {"max_lock_drift": max_lock_drift, "bcam_ndc_x": bcam_ndc_x, "bcam_ang_deg": bcam_ang_deg, "bar_dist_m": bar_dist_m, "max_xray_err": max_xray_err, "max_rim_x": max_rim_x}


def _dof_span_for_frame(f: int, box_span: float) -> float:
    for bname, sp in (
        ("1A_GLOCK_MACRO", 0.080), ("1B_BULLET_FLIGHT_BAR", 0.016), ("1C_LIVE_PUNCH_IN", 0.080),
        ("2_REWIND_TRACK", 0.080), ("3_FINGERNAIL_SCRATCH", 0.060), ("4A_CLAY_CRATER_PEEL", 0.060),
        ("4B_DENSITY_XRAY", 0.024), ("5_DEAD_STOP_XRAY", 0.024),
    ):
        a, b = C.BEATS[bname]
        if a <= f <= b: return sp
    return min(box_span, 0.140)


def _check_anchors(f: int, proj: Any) -> list[str]:
    fails: list[str] = []
    def _req(pts: tuple[tuple[str, Vec3], ...], mx: float, y0: float, y1: float) -> None:
        for lbl, pt in pts:
            nx, ny, nd = proj(pt)
            if nd < 0.12 or abs(nx) > mx or not (y0 <= ny <= y1):
                fails.append(f"{lbl}({nx:+.2f},{ny:+.2f},d={nd:.2f})")

    b = C.BEATS
    if f <= 12:
        _req((("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])), ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])), ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE))), 0.82, -0.52, 0.72)
    elif f < 22:
        return fails
    elif f <= b["1B_BULLET_FLIGHT_BAR"][1]:
        bp, ln = C.bullet_pos_at(f), C.BULLET_LEN * C.bullet_hero_scale_at(f)
        _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - ln, C.Z_LINE))), 0.72, -0.52, 0.45)
        _req((("gold_bar_tgt", (0.0, C.Y_BAR_FRONT, C.Z_LINE)),), 0.85, -0.50, 0.50)
    elif f <= b["1C_LIVE_PUNCH_IN"][1]:
        _req((("bar_front", (0.0, C.Y_BAR_FRONT, C.Z_LINE)), ("bar_back", (0.0, C.Y_BAR_BACK, C.Z_LINE)), ("bullet", C.bullet_pos_at(f))), 0.86, -0.52, 0.68)
    elif f <= b["2_REWIND_TRACK"][1]:
        _req((("rewind_bullet", C.bullet_pos_at(f)), ("bar_front", (0.0, C.Y_BAR_FRONT, C.Z_LINE))), 0.82, -0.52, 0.62)
    elif f <= b["3_FINGERNAIL_SCRATCH"][1]:
        _req((("scratch_corner", C.SCRATCH_CORNER_WORLD),), 0.75, -0.52, 0.62)
    elif f <= b["4A_CLAY_CRATER_PEEL"][1]:
        pts: tuple[tuple[str, Vec3], ...] = (("crater", (0.0, C.Y_BAR_FRONT, C.Z_LINE)),)
        if f >= C.EV["slow_impact"] - 6:
            pts = pts + (("bullet", C.bullet_pos_at(f)),)
        _req(pts, 0.84, -0.52, 0.62)
    elif f <= b["4B_DENSITY_XRAY"][1]:
        _req((("bar_ctr", (0.0, C.Y_BAR_CENTER, C.Z_LINE)), ("bullet", C.bullet_pos_at(f))), 0.75, -0.52, 0.55)
    elif f <= b["5_DEAD_STOP_XRAY"][1]:
        _req((("dead_stop", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("bullet", C.bullet_pos_at(f))), 0.75, -0.52, 0.55)
    else:
        _req((("eyes", C.hero_eyes_world_at(f)),), 0.84, 0.10, 0.42)
        if f <= 1160:
            _req((("gold_bar_side", (0.0, C.Y_BAR_CENTER, C.Z_LINE)),), 0.86, -0.50, 0.40)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f)); cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3))); is_hero = _is_hero_beat(f)
    box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.86, min_y=(-0.56 if is_hero else -0.52), max_y=(0.86 if is_hero else 0.72), min_depth=0.12, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    fails: list[str] = []
    if td < 0.12: fails.append(f"hero_depth={td:.3f}<0.12")
    if not box["passed"]: fails.extend(box["violations"])
    if not (-0.24 <= cy <= 0.62): fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.62]")
    eyes_y, crown_y = None, None
    if is_hero:
        ex, eyes_y, ed = proj(C.hero_eyes_world_at(f)); _, crown_y, cd = proj(C.hero_crown_world_at(f))
        if ed < 0.12 or abs(ex) > 0.84 or not (0.10 <= eyes_y <= 0.42): fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[+0.10,+0.42]")
        if cd < 0.12 or crown_y > 0.86: fails.append(f"crown_y={crown_y:+.2f} > 0.86")
    dof_cov = 9.99
    if focus < 0.90 and not (13 <= f <= 210):
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, _dof_span_for_frame(f, box["depth_span_m"]), min_coverage_ratio=0.75); dof_cov = dof["coverage"]
        if not dof["passed"]: fails.append(f"macro_dof cov={dof_cov:.2f} (rec f/{dof['recommended_fstop']:.1f})")
    fails.extend(_check_anchors(f, proj))
    return {"tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y, "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]), "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails}


def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend((f"Shot1_BulletCam_f{fr}", fr) for fr in (24, 48, 72, 145))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]; phys_issues, m = _check_physics_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 116
    print(f"{bar}\nS3-19 V6 GOLD BAR BALLISTICS FRAMING, BULLET-LOCK & HEADSHOT QA — {C.SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        ey = f" eye={r['eyes_y']:+.2f}" if r["eyes_y"] is not None else "         "
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        dc = f" dof={r['dof_cov']:.2f}" if r["dof_cov"] < 9.0 else "         "
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:28s} | f={r['frame']:4d} | CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{ey}{cr}{dc} | {r['lens']:4.1f}mm/f{r['fstop']:4.1f}")
    print(bar)
    if failed or phys_issues:
        for r in failed: print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for pi in phys_issues: print(f"  [FAIL] physics/lock: {pi}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) | bcam={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} bar_d={m['bar_dist_m']:.2f}m | xray_err={m['max_xray_err']:.4f} rimX={m['max_rim_x']:.2f} | {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
