#!/usr/bin/env python3
"""verify_framing_p17.py — Pure-Python V1 (ZERO bpy) S3-17 9:16 Framing, Bullet-Cam Lock & EV QA (<= 350L)."""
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

import p17_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["1B_BRICK_VS_BAG"],
    C.BEATS["7A_EMPTY_SACK"],
    C.BEATS["6B_SHOCK_HEADSHOT"],
)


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
        if not (-C.CAM_X_LIMIT <= loc[0] <= C.CAM_X_LIMIT):
            issues.append(f"f={fr}: cam_x={loc[0]:+.3f} outside [{-C.CAM_X_LIMIT},{C.CAM_X_LIMIT}]")
        if not (C.CAM_Y_MIN <= loc[1] <= C.CAM_Y_MAX):
            issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside [{C.CAM_Y_MIN},{C.CAM_Y_MAX}]")
        if not (C.CAM_Z_MIN <= loc[2] <= C.CAM_Z_MAX):
            issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside [{C.CAM_Z_MIN},{C.CAM_Z_MAX}]")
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
    if C.TOTAL_FRAMES != 1308:
        issues.append(f"total_frames_mismatch: {C.TOTAL_FRAMES} != 1308")
    ev_order = (
        "trigger_pull", "shot1_fire", "brass_casing_1", "brick_hit_1", "sandbag_stop_1",
        "brick_hit_2", "brick_hit_3", "brick_shatter", "shot2_fire", "brass_casing_2",
        "bullet_cam_2", "bag_entry", "xray_start", "chains_lock", "bullet_stop", "xray_end",
        "bgm_silence_start", "bgm_resume", "burst_shot_1", "burst_shot_2", "burst_shot_3",
        "sand_pour_start", "sand_pour_peak", "sack_collapse_end", "hero_shock",
        "headshot_fire", "headshot_impact", "headshot_exit",
    )
    for k0, k1 in zip(ev_order, ev_order[1:]):
        if ev[k0] > ev[k1]:
            issues.append(f"EV_order_fail: {k0}={ev[k0]} > {k1}={ev[k1]}")
    if ev["bgm_resume"] - ev["bgm_silence_start"] != 18:
        issues.append(f"climax_silence_mismatch: {ev['bgm_resume'] - ev['bgm_silence_start']}f != 18f (300ms)")
    if len(C.QA_HERO_FRAMES) != 69 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"qa_count_mismatch: qa={len(C.QA_HERO_FRAMES)} sub_qa={len(C.SUBTITLE_QA_FRAMES)}")
    if C.Z_BAG_BASE != C.Z_BENCH or C.Z_BRICK_BASE != C.Z_BENCH:
        issues.append(f"bench_ground_fail: bag={C.Z_BAG_BASE:.3f} brick={C.Z_BRICK_BASE:.3f} bench={C.Z_BENCH:.3f}")
    if C.HERO_EYES_WORLD[2] <= C.Z_BAG_TOP + 0.035:
        issues.append(f"hero_eyes_clearance_fail: eyes_z={C.HERO_EYES_WORLD[2]:.3f} bag_top={C.Z_BAG_TOP:.3f}")
    if C.brick_damage_at(ev["brick_hit_1"] - 1) > 1e-6 or C.brick_damage_at(ev["brick_shatter"] + 14) < 0.999:
        issues.append("brick_damage_curve_mismatch")
    if C.hole_diameter_at(ev["bag_entry"] - 1) > 1e-6 or C.hole_diameter_at(ev["burst_shot_3"] + 6) < 0.057:
        issues.append("hole_diameter_curve_mismatch")
    if C.bag_deflate_at(ev["sand_pour_start"] - 1) > 1e-6 or C.bag_deflate_at(ev["sack_collapse_end"]) < 0.999:
        issues.append("bag_deflate_curve_mismatch")
    if C.bag_top_z_at(C.TOTAL_FRAMES) >= 0.96:
        issues.append(f"empty_bag_too_tall: z={C.bag_top_z_at(C.TOTAL_FRAMES):.3f}")

    # Subtitle overlap, finale hold, and QA burn-in frame verification
    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for (a0, b0), (a1, b1) in zip(sub_wins, sub_wins[1:]):
        if a1 < b0 - 1e-4:
            issues.append(f"subtitle_overlap: {b0:.2f}s > {a1:.2f}s")
    if sub_wins and sub_wins[-1][1] > float(C.SUBTITLE_SPEC["max_end_s"]) + 1e-4:
        issues.append(f"subtitle_late_end: {sub_wins[-1][1]:.2f}s > {C.SUBTITLE_SPEC['max_end_s']:.2f}s")
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"subtitle_qa_frame_f{sf}_silent_or_missing")

    # Projectile horizontal Z_LINE & EV position locks
    if any(abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for fr, exp_x, exp_y in (
        (ev["shot1_fire"], 0.0, C.Y_MUZZLE),
        (ev["brick_hit_1"], C.X_BRICK, C.Y_BRICK_FRONT),
        (ev["sandbag_stop_1"], C.X_BAG, C.Y_BULLET_STOP),
        (ev["shot2_fire"], C.X_BAG, C.Y_MUZZLE),
        (ev["bag_entry"], C.X_BAG, C.Y_BAG_FRONT),
        (ev["bullet_stop"], C.X_BAG, C.Y_BULLET_STOP),
    ):
        bx, by, _ = C.bullet_pos_at(fr)
        if abs(bx - exp_x) > 1e-4 or abs(by - exp_y) > 1e-4:
            issues.append(f"bullet_xy(f={fr})=({bx:.4f},{by:.4f}) != ({exp_x:.4f},{exp_y:.4f})")

    # Shot-1 Bullet-Cam (f22..72) lock d(cam - bullet)/df == 0, f/7.1 target sharpness & V6 hero bullet scale
    s1_b0, s1_l0 = C.bullet_pos_at(22.0), _pose(22.0)[0]
    s1_off0 = (s1_l0[0] - s1_b0[0], s1_l0[1] - s1_b0[1], s1_l0[2] - s1_b0[2])
    s1_drift, s1_ndc_x = 0.0, 0.0
    for fr in range(22, C.BEATS["1A_GLOCK_MACRO"][1] + 1):
        loc, tgt, lens, fstop, _, roll = _pose(float(fr))
        if abs(fstop - 7.1) > 1e-4:
            issues.append(f"1A_bulletcam_fstop_f{fr}={fstop:.2f} != 7.1")
            break
        bp = C.bullet_pos_at(float(fr))
        s1_drift = max(s1_drift, *(abs((loc[i] - bp[i]) - s1_off0[i]) for i in range(3)))
        nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if fr == 42:
            s1_ndc_x = nx
        if not (-0.36 <= nx <= 0.05):
            issues.append(f"1A_bullet_ndc_x_f{fr}={nx:+.3f}")
            break
    if s1_drift > 1e-6:
        issues.append(f"1A_bullet_cam_drift={s1_drift:.2e} > 1e-6")
    if abs(C.bullet_hero_scale_at(42) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(632) - 1.60) > 1e-6 or abs(C.bullet_hero_scale_at(828) - 1.60) > 1e-6:
        issues.append("bullet_hero_scale_curve_mismatch")

    # Shot-2 Bullet-Cam (Beat 2: lock0=404..540) lock d(cam - bullet)/df == 0, f/7.1 & >= 0.20m clearance before sandbag!
    b2_lock0, b2_end = ev["bullet_cam_2"], C.BEATS["2_BULLET_CAM"][1]
    b0, l0 = C.bullet_pos_at(float(b2_lock0)), _pose(float(b2_lock0))[0]
    off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
    bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
    max_lock_drift, bcam_ndc_x, min_clear_m = 0.0, 0.0, 99.0
    for fr in range(b2_lock0, b2_end + 1):
        loc, tgt, lens, fstop, _, roll = _pose(float(fr))
        if abs(fstop - 7.1) > 1e-4:
            issues.append(f"2_bulletcam_fstop_f{fr}={fstop:.2f} != 7.1")
            break
        bp = C.bullet_pos_at(float(fr))
        if bp[1] <= C.Y_BAG_FRONT - 0.02:
            max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
        min_clear_m = min(min_clear_m, C.Y_BAG_FRONT - loc[1])
        nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bcam_ndc_x = nx
        if not (-0.28 <= nx <= 0.15):
            issues.append(f"2_bullet_ndc_x_f{fr}={nx:+.3f}")
            break
    if max_lock_drift > 1e-6:
        issues.append(f"2_bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    if min_clear_m < 0.20:
        issues.append(f"2_sandbag_clearance: min_cam_clear={min_clear_m:.3f}m < 0.20m")

    # Full-shell slow-mo sandbag teardown beats (3 & 4) crisp aperture & +X side placement
    for bkey in ("3_XRAY_CHAINS", "4_XRAY_STOP"):
        f0, f1 = C.BEATS[bkey]
        for fr in (f0, (f0 + f1) // 2, f1):
            loc, _, _, fstop, _, _ = _pose(float(fr))
            if C.XRAY_CAM_SIDE != 1 or loc[0] <= 0.40 or not (20.0 <= fstop <= 28.0):
                issues.append(f"{bkey}_xray_optics_f{fr}: cam_x={loc[0]:.2f} f/{fstop:.1f}")
                break
    return issues, {
        "max_lock_drift": max(max_lock_drift, s1_drift), "bcam_ndc_x": bcam_ndc_x,
        "s1_ndc_x": s1_ndc_x, "bcam_ang_deg": bcam_ang_deg, "cam_clear_m": min_clear_m,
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
        else:
            bp = C.bullet_pos_at(f)
            _req((("s1_bullet", bp),), 0.78, -0.52, 0.52)
    elif f <= b["1B_BRICK_VS_BAG"][1]:
        _req((
            ("brick_hit", C.BRICK_HIT_POS),
            ("bag_top", (C.X_BAG, C.Y_BAG_FRONT, C.Z_BAG_TOP)),
            ("eyes", C.HERO_EYES_WORLD),
        ), 0.84, -0.52, 0.65)
    elif f <= b["1C_BRICK_CHIPS"][1]:
        _req((
            ("brick_hit", C.BRICK_HIT_POS),
            ("brick_top", (C.X_BRICK, C.Y_BRICK_FRONT, C.Z_BRICK_TOP)),
        ), 0.80, -0.52, 0.65)
    elif f <= b["2_BULLET_CAM"][1]:
        if f < C.EV["shot2_fire"]:
            _req((("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),), 0.82, -0.52, 0.68)
        else:
            bp, hl = C.bullet_pos_at(f), 0.5 * C.BULLET_LEN * C.bullet_hero_scale_at(f)
            _req((("bullet_nose", (bp[0], bp[1] + hl, bp[2])), ("bullet_tail", (bp[0], bp[1] - hl, bp[2]))), 0.78, -0.52, 0.52)
    elif f <= b["4_XRAY_STOP"][1]:
        _req((("xray_bullet", C.bullet_pos_at(f)),), 0.35, -0.52, 0.45)
    elif f <= b["5_REPEAT_HOLE"][1]:
        _req((("bag_hole", C.BAG_HOLE_POS),), 0.78, -0.52, 0.60)
    elif f <= b["6_SAND_POUR"][1]:
        _req((("bag_hole", C.BAG_HOLE_POS), ("sand_base", (C.X_BAG, C.Y_BAG_FRONT, C.Z_BENCH))), 0.82, -0.52, 0.60)
    elif f <= b["7A_EMPTY_SACK"][1]:
        _req((
            ("eyes", C.HERO_EYES_WORLD),
            ("lifted_eyes", C.hero_eyes_world_at(f)),
            ("head", C.HERO_HEAD_CENTER),
            ("empty_bag", (C.X_BAG, C.Y_BAG_FRONT, C.Z_BENCH + C.BAG_HEIGHT_EMPTY)),
        ), 0.80, -0.52, 0.62)
    else:
        _req((
            ("eyes", C.HERO_EYES_WORLD),
            ("head", C.HERO_HEAD_CENTER),
        ), 0.84, -0.52, 0.65)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, _, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3)))
    is_hero = _is_hero_beat(f)
    is_7a = C.BEATS["7A_EMPTY_SACK"][0] <= f <= C.BEATS["7A_EMPTY_SACK"][1]
    is_6b = f >= int(C.BEATS["6B_SHOCK_HEADSHOT"][0])
    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll, max_abs_x=0.88,
        min_y=-0.52, max_y=(0.86 if is_hero else 0.78), min_depth=0.12,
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
        ep = C.hero_eyes_world_at(f) if (is_7a or is_6b) else C.HERO_EYES_WORLD
        cp = (0.0, ep[1] + 0.08, ep[2] + 0.145) if (is_7a or is_6b) else C.HERO_CROWN_WORLD
        ex, eyes_y, ed = proj(ep)
        _, crown_y, cd = proj(cp)
        y_lo, y_hi = (0.10, 0.42) if is_7a else (-0.24, 0.60)
        if ed < 0.12 or abs(ex) > 0.84 or not (y_lo <= eyes_y <= y_hi):
            fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[{y_lo:+.2f},{y_hi:+.2f}]")
        if cd < 0.12 or crown_y > 0.86:
            fails.append(f"crown_y={crown_y:+.2f} > 0.86")
    fails.extend(_check_anchors(f, proj))
    return {
        "tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y,
        "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]),
        "lens": lens, "fstop": fstop, "passed": not fails, "failures": fails,
    }


def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend([("1A_BULLET_CAM:f24", 24), ("1A_BULLET_CAM:f42", 42), ("1A_BULLET_CAM:f60", 60), ("2_BULLET_CAM:lock0", int(C.EV["bullet_cam_2"]))])
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_ev_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 112
    print(f"{bar}\nS3-17 V38 SANDBAGS FRAMING, BULLET-CAM LOCK & EV QA — {C.SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        ey = f" eye={r['eyes_y']:+.2f}" if r["eyes_y"] is not None else "         "
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:26s} | f={r['frame']:4d} | CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{ey}{cr} | {r['lens']:4.1f}mm/f{r['fstop']:4.1f}")
    print(bar)
    if failed or phys_issues:
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for pi in phys_issues:
            print(f"  [FAIL] physics/lock: {pi}")
        return 1
    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) | s1_x={m['s1_ndc_x']:+.3f} bcam={m['bcam_ang_deg']:.1f}deg "
        f"x={m['bcam_ndc_x']:+.3f} drift={m['max_lock_drift']:.1e} clear(cam={m['cam_clear_m']:.3f}m>=0.20m) | {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
