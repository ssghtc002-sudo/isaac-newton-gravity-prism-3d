#!/usr/bin/env python3
"""verify_framing_p18.py — Pure-Python V1 (ZERO bpy) S3-18 9:16 Framing, Bullet-Cam Lock & EV QA (<= 350L)."""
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

import p18_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["1B_TWELVE_CANS_LINEUP"],
    C.BEATS["6B_DRENCHED_HERO_PAYOFF"],
    C.BEATS["6C_SHOCK_HEADSHOT_CAN_BOOM"],
)
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.60, -2.40, 2.20, 0.45, 2.40


def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return C.camera_pose_tuple(float(f))


def _is_hero_beat(f: int) -> bool:
    return any(a <= f <= b for a, b in HERO_WINDOWS)


def _active_sub_windows() -> list[tuple[float, float]]:
    ass = _EP_SRC.parent / "subtitles" / "subtitles.ass"
    if not ass.is_file():
        return []
    parse_t = lambda s: sum(float(v) * m for v, m in zip(s.strip().split(":"), (3600.0, 60.0, 1.0)))
    return [
        (parse_t(ln.split(",", 9)[1]), parse_t(ln.split(",", 9)[2]))
        for ln in ass.read_text(encoding="utf-8").splitlines()
        if ln.startswith("Dialogue:")
    ]


def _check_range_and_continuity() -> list[str]:
    issues, cuts, prev_loc = [], set(C.HARD_CUT_PRE_FRAMES), None
    for cf in C.HARD_CUT_PRE_FRAMES:
        if not (1 <= cf < C.TOTAL_FRAMES):
            issues.append(f"invalid_hard_cut_frame={cf}")
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, _, _, fstop, focus, _ = _pose(float(fr))
        if not (-CAM_X_LIMIT <= loc[0] <= CAM_X_LIMIT):
            issues.append(f"f={fr}: cam_x={loc[0]:+.3f} outside [{-CAM_X_LIMIT},{CAM_X_LIMIT}]")
        if not (CAM_Y_MIN <= loc[1] <= CAM_Y_MAX):
            issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside [{CAM_Y_MIN},{CAM_Y_MAX}]")
        if not (CAM_Z_MIN <= loc[2] <= CAM_Z_MAX):
            issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside [{CAM_Z_MIN},{CAM_Z_MAX}]")
        if abs(fstop - C.dof_fstop_at(fr)) > 1e-9 or abs(focus - C.dof_dist_at(fr)) > 1e-9:
            issues.append(f"f={fr}: dof mismatch")
        if prev_loc is not None and (fr - 1) not in cuts and math.dist(prev_loc, loc) > 0.30:
            issues.append(f"f={fr}: unflagged cam jump {math.dist(prev_loc, loc):.3f}m after f={fr - 1}")
        prev_loc = loc
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 24):
            a, b = _pose(fr), _pose(fr + 12)
            if math.dist(a[0], b[0]) < 0.0005 and math.dist(a[1], b[1]) < 0.0005 and abs(b[2] - a[2]) < 0.02:
                issues.append(f"frozen_hold {name} f={fr}..{fr + 12}")
    return issues[:24]


def _check_physics_ev_and_locks() -> tuple[list[str], dict[str, float]]:
    issues = _check_range_and_continuity()
    ev = C.EV
    if int(C.TOTAL_FRAMES) != 1344:
        issues.append(f"total_frames_mismatch: {C.TOTAL_FRAMES} != 1344")
    ev_order = (
        "trigger_pull", "shot1_fire", "brass_casing_1", "can1_hit", "can_burst_start",
        "can9_burst", "rewind_start", "rewind_end", "shot2_fire", "brass_casing_2",
        "bullet_cam_2", "can1_reentry", "xray_start", "xray_mid", "xray_end",
        "can11_entry", "bgm_silence_start", "bullet_stop", "bgm_resume",
        "bullet_drop_floor", "can12_hero", "payoff_cut",
        "headshot_fire", "headshot_impact", "headshot_exit", "hero_blink", "drip_nose",
    )
    for k0, k1 in zip(ev_order, ev_order[1:]):
        if ev[k0] > ev[k1]:
            issues.append(f"EV_order_fail: {k0}={ev[k0]} > {k1}={ev[k1]}")
    if ev["bgm_resume"] - ev["bgm_silence_start"] != 18:
        issues.append(f"climax_silence_mismatch: {ev['bgm_resume'] - ev['bgm_silence_start']}f != 18f (300ms)")
    if len(C.QA_HERO_FRAMES) != 71 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"qa_count_mismatch: qa={len(C.QA_HERO_FRAMES)} sub_qa={len(C.SUBTITLE_QA_FRAMES)}")
    if not (C.Y_CAN11_FRONT < C.Y_BULLET_STOP < C.Y_CAN11_BACK < C.Y_CAN12_FRONT < C.Y_CAN12_BACK):
        issues.append("can11_can12_y_geometry_mismatch")
    if any(C.can_burst_weight(11, fr) > 1e-6 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("can12_not_sealed")
    if C.can_burst_weight(0, ev["rewind_end"]) > 1e-6 or C.can_burst_weight(8, ev["can9_burst"] + 24) < 0.999:
        issues.append("can_burst_or_rewind_curve_mismatch")
    if C.bullet_flatten_at(ev["can1_reentry"] - 1) > 1e-6 or C.bullet_flatten_at(ev["bullet_stop"]) < 0.999:
        issues.append("bullet_flatten_curve_mismatch")
    if C.xray_weight_at(ev["xray_start"] + 4) < 0.99 or C.xray_weight_at(ev["xray_end"] + 8) > 1e-6:
        issues.append("xray_weight_window_mismatch")

    # Subtitle overlap, finale hold & QA burn-in frame verification
    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for (a0, b0), (a1, _) in zip(sub_wins, sub_wins[1:]):
        if a1 < b0 - 1e-4:
            issues.append(f"subtitle_overlap: {b0:.2f}s > {a1:.2f}s")
    if sub_wins and sub_wins[-1][1] > float(C.SUBTITLE_SPEC["max_end_s"]) + 1e-4:
        issues.append(f"subtitle_late_end: {sub_wins[-1][1]:.2f}s > {C.SUBTITLE_SPEC['max_end_s']:.2f}s")
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"subtitle_qa_frame_f{sf}_silent_or_missing")

    # Projectile horizontal Z_LINE flight up to bullet_stop & EV position locks
    if any(abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, ev["bullet_stop"] + 1)):
        issues.append("bullet_not_horizontal_on_Z_LINE_before_stop")
    for fr, exp_y, exp_z in (
        (ev["shot1_fire"], C.Y_MUZZLE, C.Z_LINE),
        (ev["can1_hit"], C.Y_CAN_FIRST_FRONT, C.Z_LINE),
        (ev["rewind_end"], C.Y_MUZZLE, C.Z_LINE),
        (ev["shot2_fire"], C.Y_MUZZLE, C.Z_LINE),
        (ev["can1_reentry"], C.Y_CAN_FIRST_FRONT, C.Z_LINE),
        (ev["bullet_stop"], C.Y_BULLET_STOP, C.Z_LINE),
        (ev["bullet_drop_floor"], C.Y_BULLET_STOP, C.Z_CAN_FLOOR),
    ):
        bx, by, bz = C.bullet_pos_at(fr)
        if abs(bx) > 1e-6 or abs(by - exp_y) > 1e-4 or abs(bz - exp_z) > 1e-4:
            issues.append(f"bullet_xyz(f={fr})=({bx:.4f},{by:.4f},{bz:.4f}) != (0,{exp_y:.4f},{exp_z:.4f})")

    # Shot-1 Bullet-Cam (Beat 1A: lock0=22..84) lock d(cam-bullet)/df == 0, f/7.1, NDC X & V6 hero bullet scale
    s1_lock0, s1_end = 22, C.BEATS["1A_GLOCK_MACRO"][1]
    sb0, sl0 = C.bullet_pos_at(float(s1_lock0)), _pose(float(s1_lock0))[0]
    soff0 = (sl0[0] - sb0[0], sl0[1] - sb0[1], sl0[2] - sb0[2])
    s1_drift = 0.0
    for fr in range(s1_lock0, s1_end + 1):
        loc, tgt, lens, fs1, _, roll = _pose(float(fr))
        bp = C.bullet_pos_at(float(fr))
        s1_drift = max(s1_drift, *(abs((loc[i] - bp[i]) - soff0[i]) for i in range(3)))
        if fs1 < 6.8:
            issues.append(f"1A_bulletcam_fstop_f{fr}={fs1:.1f}<7.1")
            break
        nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if not (-0.36 <= nx <= 0.05):
            issues.append(f"1A_bullet_ndc_x_f{fr}={nx:+.3f}")
            break
    if s1_drift > 1e-6:
        issues.append(f"1A_bullet_cam_drift={s1_drift:.2e} > 1e-6")
    if (abs(C.bullet_hero_scale_at(48) - 1.38) > 1e-6
            or any(abs(C.bullet_hero_scale_at(fr) - 1.70) > 1e-6 for fr in (588, 660, 750, 954))
            or abs(C.bullet_hero_scale_at(1131) - 1.48) > 1e-6):
        issues.append("bullet_hero_scale_mismatch")

    # Shot-2 Bullet-Cam (Beat 3: lock0=558..636) lock d(cam-bullet)/df == 0, f/7.1 & clearance before Can #1
    b3_lock0, b3_end = ev["bullet_cam_2"], C.BEATS["3_BULLET_CAM_ENTRY"][1]
    b0, l0 = C.bullet_pos_at(float(b3_lock0)), _pose(float(b3_lock0))[0]
    off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
    bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
    max_lock_drift, bcam_ndc_x, min_clear_y, min_clear_3d = 0.0, 0.0, 99.0, 99.0
    for fr in range(b3_lock0, b3_end + 1):
        loc, tgt, lens, fs3, _, roll = _pose(float(fr))
        bp = C.bullet_pos_at(float(fr))
        max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
        if fs3 < 6.8:
            issues.append(f"3_bulletcam_fstop_f{fr}={fs3:.1f}<7.1")
            break
        min_clear_y = min(min_clear_y, C.Y_CAN_FIRST_FRONT - loc[1])
        min_clear_3d = min(min_clear_3d, math.dist(loc, (0.0, C.Y_CAN_FIRST_FRONT, C.Z_LINE)))
        nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bcam_ndc_x = nx
        if not (-0.28 <= nx <= 0.15):
            issues.append(f"3_bullet_ndc_x_f{fr}={nx:+.3f}")
            break
    if max_lock_drift > 1e-6:
        issues.append(f"3_bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    if min_clear_y < 0.153:
        issues.append(f"3_can1_y_clearance: {min_clear_y:.3f}m < 0.153m (clip_start+0.15m)")

    # V6 Post-9s tight teardown beats (4A & 4B): standoff 0.38..0.50m, focal 92..108mm, f/18..24
    for bkey in ("4A_XRAY_SHOCKWAVE", "4B_XRAY_MUSHROOM_DRAG"):
        f0, f1 = C.BEATS[bkey]
        for fr in (f0, (f0 + f1) // 2, f1):
            loc, _, lens, fstop, _, _ = _pose(float(fr))
            if C.XRAY_CAM_SIDE != 1 or not (0.38 <= loc[0] <= 0.50) or not (92.0 <= lens <= 108.0) or not (18.0 <= fstop <= 24.0):
                issues.append(f"{bkey}_xray_optics_f{fr}: cam_x={loc[0]:.3f} lens={lens:.1f} f/{fstop:.1f}")
                break
    return issues, {
        "max_lock_drift": max(s1_drift, max_lock_drift), "bcam_ndc_x": bcam_ndc_x,
        "bcam_ang_deg": bcam_ang_deg, "cam_clear_y": min_clear_y, "cam_clear_3d": min_clear_3d,
    }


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
            _req((
                ("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])),
                ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])),
                ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),
            ), 0.82, -0.52, 0.72)
        elif f >= 22:
            bp, sc = C.bullet_pos_at(f), C.bullet_hero_scale_at(f)
            _req((("s1_nose", bp), ("s1_tail", (bp[0], bp[1] - C.BULLET_LEN * sc, bp[2]))), 0.78, -0.52, 0.52)
    elif f <= b["1B_TWELVE_CANS_LINEUP"][1]:
        _req((
            ("can1", (0.0, C.Y_CAN_FIRST_FRONT, C.Z_LINE)),
            ("can12_top", (0.0, C.Y_CAN12_CENTER, C.Z_TABLE_TOP + C.CAN_HEIGHT)),
            ("eyes", C.HERO_EYES_WORLD),
        ), 0.84, -0.52, 0.65)
    elif f <= b["1C_NINE_CANS_EXPLODE"][1]:
        _req((
            ("can1", (0.0, C.Y_CAN1_CENTER, C.Z_LINE)),
            ("can9", (0.0, C.can_center_y(8), C.Z_LINE)),
        ), 0.84, -0.52, 0.65)
    elif f <= b["2_REWIND_TRACK"][1]:
        _req((("rewind_bullet", C.bullet_pos_at(f)),), 0.82, -0.52, 0.60)
    elif f <= b["3_BULLET_CAM_ENTRY"][1]:
        if f < C.EV["shot2_fire"]:
            _req((("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),), 0.82, -0.52, 0.68)
        else:
            bp, sc = C.bullet_pos_at(f), C.bullet_hero_scale_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (bp[0], bp[1] - C.BULLET_LEN * sc, bp[2]))), 0.78, -0.52, 0.52)
    elif f <= b["4B_XRAY_MUSHROOM_DRAG"][1]:
        _req((("xray_bullet", C.bullet_pos_at(f)),), 0.35, -0.52, 0.45)
    elif f <= b["5_CAN11_DEAD_STOP"][1]:
        bp = C.bullet_pos_at(f)
        _req((
            ("can11", (0.0, C.Y_CAN11_CENTER, C.Z_LINE)),
            ("can12", (0.0, C.Y_CAN12_CENTER, C.Z_LINE)),
            ("slug_z", (0.0, C.Y_BULLET_STOP, bp[2])),
        ), 0.82, -0.52, 0.60)
    elif f <= b["6A_CAN12_SEALED"][1]:
        _req((
            ("can12_top", (0.0, C.Y_CAN12_CENTER, C.Z_TABLE_TOP + C.CAN_HEIGHT)),
            ("can12_base", (0.0, C.Y_CAN12_CENTER, C.Z_TABLE_TOP)),
        ), 0.80, -0.52, 0.65)
    else:
        _req((
            ("eyes", C.HERO_EYES_WORLD),
            ("head", C.HERO_HEAD_CENTER),
            ("nose", C.HERO_NOSE_WORLD),
        ), 0.82, -0.52, 0.62)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, _, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3)))
    is_hero = _is_hero_beat(f)
    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll, max_abs_x=0.88, min_y=-0.52,
        max_y=(0.88 if is_hero else 0.78), min_depth=0.12,
        sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    fails: list[str] = []
    if td < 0.12:
        fails.append(f"hero_depth={td:.3f}<0.12")
    if not box["passed"]:
        fails.extend(box["violations"])
    if not (-0.28 <= cy <= 0.60):
        fails.append(f"ctrY={cy:+.3f} outside [-0.28,+0.60]")
    eyes_y, crown_y = None, None
    if is_hero:
        ex, eyes_y, ed = proj(C.HERO_EYES_WORLD)
        _, crown_y, cd = proj(C.HERO_CROWN_WORLD)
        if ed < 0.12 or abs(ex) > 0.84 or not (-0.24 <= eyes_y <= 0.60):
            fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[-0.24,+0.60]")
        if cd < 0.12 or crown_y > 0.88:
            fails.append(f"crown_y={crown_y:+.2f} > 0.88")
    fails.extend(_check_anchors(f, proj))
    return {
        "tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y,
        "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]),
        "lens": lens, "fstop": fstop, "passed": not fails, "failures": fails,
    }


def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend((("1A_GLOCK_MACRO:bcam24", 24), ("1A_GLOCK_MACRO:bcam48", 48), ("1A_GLOCK_MACRO:bcam70", 70), ("3_BULLET_CAM_ENTRY:lock0", int(C.EV["bullet_cam_2"]))))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_ev_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 114
    print(f"{bar}\nS3-18 V1 SODA CANS FRAMING, BULLET-CAM LOCK & EV QA — {C.SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        ey = f" eye={r['eyes_y']:+.2f}" if r["eyes_y"] is not None else "         "
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:28s} | f={r['frame']:4d} | CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{ey}{cr} | {r['lens']:4.1f}mm/f{r['fstop']:4.1f}")
    print(bar)
    if failed or phys_issues:
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for pi in phys_issues:
            print(f"  [FAIL] physics/lock: {pi}")
        return 1
    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) | bcam={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} "
        f"drift={m['max_lock_drift']:.1e} clear(y={m['cam_clear_y']:.3f}m 3d={m['cam_clear_3d']:.3f}m) | {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
