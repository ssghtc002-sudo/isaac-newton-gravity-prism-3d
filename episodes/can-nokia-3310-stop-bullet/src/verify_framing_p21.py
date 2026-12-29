#!/usr/bin/env python3
"""verify_framing_p21.py — Pure-Python V6 (ZERO bpy) S3-21 9:16 Framing, Bullet-Cam Lock & Shock-Headshot QA (<= 250L)."""
from __future__ import annotations

import math, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p21_contract as C, studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["6A_PHONE4_REVEAL"], C.BEATS["6C_SHOCK_HEADSHOT"])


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
    if C.TOTAL_FRAMES != 1416 or C.EV.get("headshot_fire") != 1344 or C.BEATS.get("6C_SHOCK_HEADSHOT") != (1344, 1416):
        issues.append(f"v6_timeline_mismatch(tf={C.TOTAL_FRAMES}, hs={C.EV.get('headshot_fire')})")
    if C.N_NOKIAS != 4 or abs(C.Y_STACK_BACK - (C.Y_STACK_FRONT + C.N_NOKIAS * C.NOKIA_THICK)) > 1e-9:
        issues.append("nokia_stack_dimensions_mismatch")
    if not (C.Y_PHONE3_FRONT < C.Y_BULLET_STOP < C.Y_PHONE3_BACK) or C.Y_BULLET_STOP >= C.Y_PHONE4_FRONT:
        issues.append("bullet_stop_not_inside_phone3_before_phone4")
    if C.EV["bgm_resume"] - C.EV["bgm_silence_start"] != 18 or len(C.QA_HERO_FRAMES) != 71 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"silence/QA count mismatch (qa={len(C.QA_HERO_FRAMES)})")
    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"subtitle_qa_frame_f{sf}_silent_or_missing")

    if any(abs(C.bullet_pos_at(fr)[0]) > 1e-9 or abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for lbl, rng, dec in (
        ("shot1_fwd", range(2, 349), False),
        ("rewind", range(C.EV["rewind_start"], C.EV["rewind_end"] + 1), True),
        ("shot2_fwd", range(C.EV["shot2_fire"], C.EV["bullet_stop"] + 1), False),
    ):
        ys = [C.bullet_pos_at(fr)[1] for fr in rng]
        if not all((ys[i + 1] <= ys[i] + 1e-9) if dec else (ys[i + 1] >= ys[i] - 1e-9) for i in range(len(ys) - 1)):
            issues.append(f"{lbl}_monotonicity_fail")
    for fr, exp_y in (
        (2, C.Y_MUZZLE), (C.EV["single_nokia_hit"], C.Y_SINGLE_FRONT), (C.EV["single_nokia_exit"], C.Y_SINGLE_BACK),
        (C.EV["rewind_end"], C.Y_MUZZLE), (C.EV["shot2_fire"], C.Y_MUZZLE),
        (C.EV["stack_entry"], C.Y_STACK_FRONT), (C.EV["bullet_stop"], C.Y_BULLET_STOP),
    ):
        if abs(C.bullet_pos_at(fr)[1] - exp_y) > 1e-4:
            issues.append(f"bullet_y({fr})={C.bullet_pos_at(fr)[1]:.4f} != {exp_y:.4f}")
    vs = [C.bullet_pos_at(fr + 1)[1] - C.bullet_pos_at(fr)[1] for fr in range(C.EV["stack_entry"], C.EV["bullet_stop"])]
    if not all(vs[i + 1] <= vs[i] + 1e-7 for i in range(len(vs) - 1)):
        issues.append("stack_penetration_not_decelerating")

    # Shot-1 (22..78) & Shot-2 (662..708) Bullet-Cam exact lock d(cam-bullet)/df == 0 + f/7.1 target visibility
    max_lock_drift, bcam_ndc_x, bcam_ang_deg = 0.0, 0.0, 0.0
    for tag, bc0, bc1 in (("1A", 22, int(C.BEATS["1A_GLOCK_MACRO"][1])), ("4A", 662, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))):
        b0, l0 = C.bullet_pos_at(float(bc0)), _pose(float(bc0))[0]
        off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
        bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
        for fr in range(bc0, bc1 + 1):
            loc, tgt, lens, fstop, _, roll = _pose(float(fr)); bp = C.bullet_pos_at(float(fr))
            bm = (bp[0], bp[1] - 0.5 * C.BULLET_LEN, bp[2])
            max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
            nx, _, _ = QA.project_world_to_ndc(bm, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM); bcam_ndc_x = nx
            if not (-0.36 <= nx <= 0.05): issues.append(f"{tag}_bullet_ndc_x_f{fr}={nx:+.3f}"); break
            if fstop < 6.8: issues.append(f"{tag}_bcam_fstop_f{fr}={fstop:.1f}<7.1"); break
    if max_lock_drift > 1e-6: issues.append(f"bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    stack_dist_m = C.Y_STACK_FRONT - _pose(float(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))[0][1]
    if stack_dist_m < 0.25: issues.append(f"4A_stack_crash_f708: dist={stack_dist_m:.3f}m < 0.25m")
    if abs(C.bullet_hero_scale_at(42.0) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(690.0) - 1.38) > 1e-6:
        issues.append("v38_bullet_flight_scale_mismatch")
    if any(abs(C.bullet_hero_scale_at(float(fr)) - 1.0) > 1e-6 for fr in (2, 712, 842, 1110)):
        issues.append("v38_bullet_xray_or_stop_scale_not_1.00")
    rw_mid = _pose(515.5)[5]
    if abs(rw_mid - (-4.5)) > 0.05: issues.append(f"rewind_bank_deg={rw_mid:+.2f} != -4.5")
    for lbl, fr in (("1B_head", 120), ("3B_head", 592)):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        hx, hy, hd = QA.project_world_to_ndc((0.0, 0.250, 1.150), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if hd < 0.20 or abs(hx) > 0.65 or not (-0.24 <= hy <= 0.60):
            issues.append(f"v6_{lbl}_off_frame=({hx:+.2f},{hy:+.2f},d={hd:.2f})")

    # Beats 4B & 4C centered +X Full-Frame X-Ray (bullet centered in X, stack unclipped)
    max_xray_x, max_xray_y, max_rim_x = 0.0, 0.0, 0.0
    for bname in ("4B_XRAY_SHELLS_BATT", "4C_XRAY_STEEL_FRAMES"):
        x0, x1 = C.BEATS[bname]
        for fr in range(x0, x1 + 1):
            loc, tgt, lens, fstop, _, roll = _pose(float(fr)); by = C.bullet_pos_at(float(fr))[1]
            nx, ny, nd = QA.project_world_to_ndc((0.0, by, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            rx, _, _ = QA.project_world_to_ndc((0.012, by + C.XRAY_LENS_RAD + 0.006, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            max_xray_x, max_xray_y, max_rim_x = max(max_xray_x, abs(nx)), max(max_xray_y, abs(ny)), max(max_rim_x, abs(rx))
            if C.XRAY_CAM_SIDE != 1 or lens < 108.0 or abs(rx) > 0.86 or not (16.0 <= fstop <= 28.0) or nd < 0.20:
                issues.append(f"{bname}_optics_f{fr}: {lens:.0f}mm f/{fstop:.1f} rim={abs(rx):.2f}"); break
    if max_xray_x > 0.02 or max_xray_y > 0.12:
        issues.append(f"xray_ndc_offcenter=({max_xray_x:.3f},{max_xray_y:.3f})")
    return issues, {"max_lock_drift": max_lock_drift, "bcam_ndc_x": bcam_ndc_x, "bcam_ang_deg": bcam_ang_deg, "stack_dist_m": stack_dist_m, "max_xray_x": max_xray_x, "max_rim_x": max_rim_x}


def _dof_span_for_frame(f: int, box_span: float) -> float:
    for bname, sp in (
        ("1A_GLOCK_MACRO", 0.080), ("1B_SINGLE_NOKIA_STAKES", 0.055), ("1C_SINGLE_SHRED", 0.060),
        ("2_PCB_SHRED_MACRO", 0.048), ("3A_REWIND_TRACK", 0.070), ("3B_FOUR_NOKIA_STACK", 0.088),
        ("4A_SHOT2_BULLET_CAM", 0.016), ("4B_XRAY_SHELLS_BATT", 0.024), ("4C_XRAY_STEEL_FRAMES", 0.024),
        ("5_PHONE3_DEAD_STOP", 0.044), ("6B_PHONE4_BOOT_MACRO", 0.030),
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
    if f <= b["1A_GLOCK_MACRO"][1]:
        if f <= 12:
            _req((("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])), ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])), ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE))), 0.82, -0.52, 0.72)
        elif f >= 22:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN, C.Z_LINE))), 0.75, -0.52, 0.50)
    elif f <= b["1B_SINGLE_NOKIA_STAKES"][1]:
        _req((("nokia_front", (0.0, C.Y_SINGLE_FRONT, C.Z_LINE)), ("nokia_top", (0.0, C.Y_SINGLE_NOKIA, C.Z_NOKIA_TOP))), 0.84, -0.52, 0.68)
    elif f <= b["1C_SINGLE_SHRED"][1]:
        _req((("nokia_front", (0.0, C.Y_SINGLE_FRONT, C.Z_LINE)), ("nokia_back", (0.0, C.Y_SINGLE_BACK, C.Z_LINE))), 0.86, -0.52, 0.68)
    elif f <= b["2_PCB_SHRED_MACRO"][1]:
        _req((("pcb_center", (0.0, C.Y_SINGLE_NOKIA, C.Z_LINE)), ("exit_back", (0.0, C.Y_SINGLE_BACK, C.Z_LINE))), 0.82, -0.52, 0.65)
    elif f <= b["3A_REWIND_TRACK"][1]:
        _req((("rewind_bullet", C.bullet_pos_at(f)),), 0.82, -0.52, 0.62)
    elif f <= b["3B_FOUR_NOKIA_STACK"][1]:
        _req((("stack_front", (0.0, C.Y_STACK_FRONT, C.Z_LINE)), ("stack_back", (0.0, C.Y_STACK_BACK, C.Z_LINE))), 0.84, -0.52, 0.65)
    elif f <= b["4A_SHOT2_BULLET_CAM"][1]:
        if f <= 652:
            _req((("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])), ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])), ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE))), 0.82, -0.52, 0.72)
        else:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN, C.Z_LINE))), 0.75, -0.52, 0.50)
    elif f <= b["4C_XRAY_STEEL_FRAMES"][1]:
        _req((("xray_bullet", C.bullet_pos_at(f)),), 0.75, -0.52, 0.55)
    elif f <= b["5_PHONE3_DEAD_STOP"][1]:
        _req((("phone3_stop", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("phone4_front", (0.0, C.Y_PHONE4_FRONT, C.Z_LINE))), 0.82, -0.52, 0.62)
    elif f <= b["6A_PHONE4_REVEAL"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("phone4", C.stack_nokia_pos_at(3, f))), 0.84, -0.52, 0.68)
    elif f <= b["6B_PHONE4_BOOT_MACRO"][1]:
        _req((("phone4_lcd", C.PHONE4_HERO_POS),), 0.75, -0.52, 0.62)
    else:
        _req((("eyes", C.HERO_EYES_WORLD), ("phone4", C.PHONE4_HERO_POS)), 0.84, -0.52, 0.68)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f)); cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3))); is_hero = _is_hero_beat(f)
    box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.86, min_y=-0.52, max_y=(0.86 if is_hero else 0.72), min_depth=0.12, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    fails: list[str] = []
    if td < 0.12: fails.append(f"hero_depth={td:.3f}<0.12")
    if not box["passed"]: fails.extend(box["violations"])
    if not (-0.24 <= cy <= 0.62): fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.62]")
    eyes_y, crown_y = None, None
    if is_hero:
        ex, eyes_y, ed = proj(C.HERO_EYES_WORLD); _, crown_y, cd = proj(C.HERO_CROWN_WORLD)
        if ed < 0.12 or abs(ex) > 0.84 or not (-0.24 <= eyes_y <= 0.62): fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[-0.24,+0.62]")
        if cd < 0.12 or crown_y > 0.86: fails.append(f"crown_y={crown_y:+.2f} > 0.86")
    dof_cov = 9.99
    is_bcam = (22 <= f <= 78) or (653 <= f <= 708)
    if is_bcam:
        bm = (0.0, C.bullet_pos_at(float(f))[1] - 0.5 * C.BULLET_LEN, C.Z_LINE)
        if f >= 22 and (f <= 78 or f >= 662) and abs(focus - math.dist(loc, bm)) > 0.005:
            fails.append(f"bcam_focus_err={abs(focus - math.dist(loc, bm)):.4f}")
        if not (4.5 <= fstop <= 14.0): fails.append(f"bcam_fstop={fstop:.1f}")
    elif focus < 0.90:
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, _dof_span_for_frame(f, box["depth_span_m"]), min_coverage_ratio=0.75); dof_cov = dof["coverage"]
        if not dof["passed"]: fails.append(f"macro_dof cov={dof_cov:.2f} (rec f/{dof['recommended_fstop']:.1f})")
    fails.extend(_check_anchors(f, proj))
    return {"tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y, "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]), "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails}


def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend([("1A_BCAM_f24", 24), ("1A_BCAM_f42", 42), ("1A_BCAM_f62", 62)])
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]; phys_issues, m = _check_physics_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 116
    print(f"{bar}\nS3-21 V38 NOKIA 3310 BALLISTICS FRAMING, BULLET-LOCK & MACRO-DOF QA — {C.SLUG} | {len(results)} checks\n{bar}")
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
    print(f"PASSED: 100% ({len(results)}/{len(results)}) | bcam={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} stack_d={m['stack_dist_m']:.2f}m | xrayX={m['max_xray_x']:.4f} rimX={m['max_rim_x']:.2f} | {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
