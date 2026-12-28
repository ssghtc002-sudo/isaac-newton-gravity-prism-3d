#!/usr/bin/env python3
"""verify_framing_p20.py — Pure-Python V1 (ZERO bpy) S3-20 9:16 Framing, Bullet-Cam Lock & Macro-DoF QA (<= 240L)."""
from __future__ import annotations

import math, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p20_contract as C, studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = tuple(
    C.BEATS[k] for k in ("1B_POCKET_DECK_SHRED", "6A_HERO_RELIEF", "6B_POCKET_HAND_REVEAL", "6C_DEADPAN_FOLD")
)


def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return C.camera_pose_tuple(float(f))


def _is_hero_beat(f: int) -> bool:
    return any(a <= f <= b for a, b in HERO_WINDOWS)


def _active_sub_windows() -> list[tuple[float, float]]:
    ass = _EP_SRC.parent / "subtitles" / "subtitles.ass"
    if not ass.is_file():
        return []
    t = lambda s: sum(float(v) * m for v, m in zip(s.strip().split(":"), (3600.0, 60.0, 1.0)))
    raw = sorted((t(ln.split(",", 9)[1]), t(ln.split(",", 9)[2])) for ln in ass.read_text(encoding="utf-8").splitlines() if ln.startswith("Dialogue:"))
    merged: list[tuple[float, float]] = []
    for a, b in raw:
        if merged and a <= merged[-1][1] + 0.02:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def _check_room_and_continuity() -> list[str]:
    issues, cuts, prev_loc = [], set(C.HARD_CUT_PRE_FRAMES), None
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, _, _, fstop, focus, _ = _pose(float(fr))
        if not (C.ROOM_X_MIN <= loc[0] <= C.ROOM_X_MAX): issues.append(f"f={fr}: cam_x={loc[0]:+.3f} outside room")
        if not (C.ROOM_Y_MIN <= loc[1] <= C.ROOM_Y_MAX): issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside room")
        if not (C.ROOM_Z_MIN <= loc[2] <= C.ROOM_Z_MAX): issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside room")
        if abs(fstop - C.dof_fstop_at(fr)) > 1e-9 or abs(focus - C.dof_dist_at(fr)) > 1e-9: issues.append(f"f={fr}: dof mismatch")
        if prev_loc is not None and (fr - 1) not in cuts and math.dist(prev_loc, loc) > 0.35:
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
    if C.N_CLAMP_DECKS != 8 or abs(C.Y_STACK_BACK - (C.Y_STACK_FRONT + C.CLAMP_STACK_LEN)) > 1e-9:
        issues.append("clamped_stack_geometry_mismatch")
    if not (C.Y_DECK8_FRONT < C.Y_BULLET_STOP < C.Y_STACK_BACK):
        issues.append("bullet_stop_outside_deck8")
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
        ("shot1_pocket", range(2, 166), False),
        ("shot1_five_decks", range(167, 392), False),
        ("rewind", range(C.EV["rewind_start"], C.EV["rewind_end"] + 1), True),
        ("shot2_to_stop", range(C.EV["shot2_fire"], C.EV["bullet_stop"] + 1), False),
    ):
        ys = [C.bullet_pos_at(fr)[1] for fr in rng]
        if not all((ys[i + 1] <= ys[i] + 1e-9) if dec else (ys[i + 1] >= ys[i] - 1e-9) for i in range(len(ys) - 1)):
            issues.append(f"{lbl}_monotonicity_fail")
    for fr, exp_y in (
        (2, C.Y_MUZZLE), (C.EV["deck1_hit"], C.Y_POCKET_DECK), (C.EV["five_deck_1"], C.FIVE_DECK_YS[0]),
        (C.EV["five_deck_5"], C.FIVE_DECK_YS[-1]), (C.EV["rewind_end"], C.Y_MUZZLE),
        (C.EV["shot2_fire"], C.Y_MUZZLE), (C.EV["stack_entry"], C.Y_STACK_FRONT), (C.EV["bullet_stop"], C.Y_BULLET_STOP),
    ):
        if abs(C.bullet_pos_at(fr)[1] - exp_y) > 1e-4:
            issues.append(f"bullet_y({fr})={C.bullet_pos_at(fr)[1]:.4f} != {exp_y:.4f}")
    vs = [C.bullet_pos_at(fr + 1)[1] - C.bullet_pos_at(fr)[1] for fr in range(C.EV["stack_entry"], C.EV["bullet_stop"])]
    if not all(vs[i + 1] <= vs[i] + 1e-7 for i in range(len(vs) - 1)):
        issues.append("clamped_drag_not_decelerating")
    pr, pl = C.bullet_pancake_at(C.EV["bullet_stop"])
    if pr < 1.80 or pl > 0.60:
        issues.append(f"bullet_pancake_weak=({pr:.2f},{pl:.2f})")

    # Beat 1A Shot-1 & Beat 4A Shot-2 locked V38 Bullet-Cam d(cam-bullet)/df == 0 & NDC X in [-0.36, +0.05]
    def _chk_bcam(lbl: str, f0: int, f1: int) -> tuple[float, float, float]:
        b0, l0 = C.bullet_pos_at(float(f0)), _pose(float(f0))[0]
        off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
        ang_d, drift, last_nx = math.degrees(math.atan2(abs(off0[0]), -off0[1])), 0.0, 0.0
        for fr in range(f0, f1 + 1):
            loc, tgt, lens, _, foc, roll = _pose(float(fr)); bp = C.bullet_pos_at(float(fr))
            drift = max(drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
            nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM); last_nx = nx
            if not (-0.36 <= nx <= 0.05): issues.append(f"{lbl}_bullet_ndc_x_f{fr}={nx:+.3f}"); break
            if abs(foc - math.dist(loc, bp)) > 0.005: issues.append(f"{lbl}_focus_drift_f{fr}={abs(foc - math.dist(loc, bp)):.4f}"); break
        if drift > 1e-6: issues.append(f"{lbl}_bullet_cam_drift={drift:.2e} > 1e-6")
        return drift, last_nx, ang_d

    s1_drift, s1_nx, s1_ang = _chk_bcam("1A", 22, C.BEATS["1A_GLOCK_MACRO"][1])
    bc0, bc1 = int(C.EV["bullet_cam_2"]), C.BEATS["4A_SHOT2_BULLET_CAM"][1]
    max_lock_drift, bcam_ndc_x, bcam_ang_deg = _chk_bcam("4A", bc0, bc1)
    stack_dist_m = C.Y_STACK_FRONT - _pose(float(bc1))[0][1]
    if stack_dist_m < 0.16 or C.bullet_pos_at(float(bc1))[1] >= C.Y_STACK_FRONT:
        issues.append(f"4A_stack_crash_f{bc1}: cam_dist={stack_dist_m:.3f}m bullet_y={C.bullet_pos_at(float(bc1))[1]:.3f}")
    if abs(C.bullet_hero_scale_at(42.0) - 1.38) > 1e-4 or abs(C.bullet_hero_scale_at(860.0) - 1.0) > 1e-4 or abs(C.bullet_hero_scale_at(1098.0) - 1.0) > 1e-4:
        issues.append(f"bullet_hero_scale_err(42={C.bullet_hero_scale_at(42.0):.2f},860={C.bullet_hero_scale_at(860.0):.2f})")
    rw_roll = _pose(430.5)[5]
    if not (-4.6 <= rw_roll <= -4.4):
        issues.append(f"rewind_bank_err={rw_roll:+.2f}")

    # Beat 4B centered +X Optical X-Ray (+0.06 vertical offset, bezel |NDC X| <= 0.85)
    x0, x1 = C.BEATS["4B_XRAY_PANCAKE"]
    max_xray_err, max_rim_x = 0.0, 0.0
    for fr in range(x0, x1 + 1):
        loc, tgt, lens, fstop, _, roll = _pose(float(fr)); bp = C.bullet_pos_at(float(fr))
        nx, ny, nd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        rx, _, _ = QA.project_world_to_ndc((0.012, bp[1] + C.XRAY_LENS_RAD + 0.006, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        max_xray_err, max_rim_x = max(max_xray_err, abs(nx), abs(ny - 0.06)), max(max_rim_x, abs(rx))
        if C.XRAY_CAM_SIDE != 1 or lens < 110.0 or abs(rx) > 0.86 or not (16.0 <= fstop <= 28.0) or nd < 0.20:
            issues.append(f"4B_xray_optics_f{fr}: {lens:.0f}mm f/{fstop:.1f} rim={abs(rx):.2f}"); break
    if max_xray_err > 0.01: issues.append(f"xray_ndc_err={max_xray_err:.4f} > 0.01")
    return issues, {
        "s1_drift": s1_drift, "s1_nx": s1_nx, "s1_ang": s1_ang,
        "max_lock_drift": max_lock_drift, "bcam_ndc_x": bcam_ndc_x, "bcam_ang_deg": bcam_ang_deg,
        "stack_dist_m": stack_dist_m, "max_xray_err": max_xray_err, "max_rim_x": max_rim_x, "rw_roll": rw_roll,
    }


def _dof_span_for_frame(f: int, box_span: float) -> float:
    for bname, sp in (
        ("1A_GLOCK_MACRO", 0.080), ("4A_SHOT2_BULLET_CAM", 0.018),
        ("4B_XRAY_PANCAKE", 0.022), ("5_FRICTION_DEAD_STOP", 0.060), ("6B_POCKET_HAND_REVEAL", 0.090),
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

    b, sc_b = C.BEATS, float(C.bullet_hero_scale_at(float(f)))
    hl = 0.5 * C.BULLET_LEN * sc_b
    if f <= b["1A_GLOCK_MACRO"][1]:
        if f <= 12:
            _req((("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])), ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])), ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE))), 0.82, -0.52, 0.72)
        elif f >= 22:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", (0.0, bp[1] + hl, C.Z_LINE)), ("bullet_tail", (0.0, bp[1] - hl, C.Z_LINE))), 0.72, -0.52, 0.45)
    elif f <= b["1B_POCKET_DECK_SHRED"][1]:
        _req((("pocket_deck", C.HERO_POCKET_WORLD), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["1C_FIVE_DECKS_SHRED"][1]:
        if 286 <= f <= 345: _req((("pen_bullet", C.bullet_pos_at(f)),), 0.78, -0.52, 0.65)
        else: _req((("deck1", (0.0, C.FIVE_DECK_YS[0], C.Z_LINE)), ("deck5", (0.0, C.FIVE_DECK_YS[-1], C.Z_LINE))), 0.86, -0.52, 0.68)
    elif f <= b["2_REWIND_TRACK"][1]:
        _req((("rewind_bullet", C.bullet_pos_at(f)),), 0.82, -0.52, 0.62)
        if f == 396:
            _req((("f396_rackL", (0.0, C.FIVE_DECK_YS[0] - 0.065, C.Z_TABLE)), ("f396_deck1", (0.0, C.FIVE_DECK_YS[0], C.Z_LINE)), ("f396_deck5", (0.0, C.FIVE_DECK_YS[-1], C.Z_LINE)), ("f396_rackR", (0.0, C.FIVE_DECK_YS[-1] + 0.065, C.Z_TABLE))), 0.86, -0.56, 0.68)
    elif f <= b["3_EIGHT_DECK_CLAMP"][1]:
        _req((("stack_front", (0.0, C.Y_STACK_FRONT, C.Z_LINE)), ("stack_back", (0.0, C.Y_STACK_BACK, C.Z_LINE))), 0.86, -0.52, 0.68)
    elif f <= b["4A_SHOT2_BULLET_CAM"][1]:
        if f <= 746:
            _req((("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),), 0.86, -0.52, 0.65)
        elif f >= 756:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", (0.0, bp[1] + hl, C.Z_LINE)), ("bullet_tail", (0.0, bp[1] - hl, C.Z_LINE))), 0.72, -0.52, 0.45)
    elif f <= b["4B_XRAY_PANCAKE"][1]:
        _req((("xray_bullet", C.bullet_pos_at(f)),), 0.75, -0.52, 0.55)
    elif f <= b["5_FRICTION_DEAD_STOP"][1]:
        _req((("dead_stop", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("bullet", C.bullet_pos_at(f))), 0.84, -0.52, 0.62)
    elif f <= b["6A_HERO_RELIEF"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("stack_back", (0.0, C.Y_STACK_BACK, C.Z_LINE))), 0.84, -0.52, 0.65)
    elif f <= b["6B_POCKET_HAND_REVEAL"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("card_reveal", C.CARD_REVEAL_WORLD)), 0.84, -0.52, 0.65)
    else:
        _req((("eyes", C.HERO_EYES_WORLD), ("card_drop", C.CARD_DROP_WORLD)), 0.84, -0.52, 0.65)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f)); cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3))); is_hero = _is_hero_beat(f)
    is_whip = (12 < f < 22) or (746 < f < 756)
    is_bcam = (22 <= f <= 74) or (756 <= f <= 784)
    box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.86, min_y=-0.52, max_y=(0.86 if is_hero else 0.72), min_depth=0.12, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    fails: list[str] = []
    if td < 0.12: fails.append(f"hero_depth={td:.3f}<0.12")
    if not is_whip:
        if not box["passed"]: fails.extend(box["violations"])
        if not (-0.24 <= cy <= 0.62): fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.62]")
    eyes_y, crown_y = None, None
    if is_hero:
        ex, eyes_y, ed = proj(C.HERO_EYES_WORLD); _, crown_y, cd = proj(C.HERO_CROWN_WORLD)
        if ed < 0.12 or abs(ex) > 0.84 or not (-0.24 <= eyes_y <= 0.62): fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[-0.24,+0.62]")
        if cd < 0.12 or crown_y > 0.86: fails.append(f"crown_y={crown_y:+.2f} > 0.86")
    dof_cov = 9.99
    if is_bcam:
        bp = C.bullet_pos_at(float(f))
        if abs(focus - math.dist(loc, bp)) > 0.005: fails.append(f"bcam_focus_err={abs(focus - math.dist(loc, bp)):.4f}")
    elif focus < 0.90 and not is_whip:
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, _dof_span_for_frame(f, box["depth_span_m"]), min_coverage_ratio=0.75); dof_cov = dof["coverage"]
        if not dof["passed"]: fails.append(f"macro_dof cov={dof_cov:.2f} (rec f/{dof['recommended_fstop']:.1f})")
    fails.extend(_check_anchors(f, proj))
    return {"tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y, "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]), "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails}


def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend((f"V38_BCAM_f{f}", f) for f in (12, 24, 42, 60, 765))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]; phys_issues, m = _check_physics_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 116
    print(f"{bar}\nS3-20 V38 PLAYING CARDS BALLISTICS FRAMING, BULLET-LOCK & MACRO-DOF QA — {C.SLUG} | {len(results)} checks\n{bar}")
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
    print(f"PASSED: 100% ({len(results)}/{len(results)}) | s1_bc={m['s1_ang']:.1f}deg x={m['s1_nx']:+.3f} | s2_bc={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} stack_d={m['stack_dist_m']:.2f}m | rw={m['rw_roll']:+.1f}deg | xray_err={m['max_xray_err']:.4f} rimX={m['max_rim_x']:.2f} | {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
