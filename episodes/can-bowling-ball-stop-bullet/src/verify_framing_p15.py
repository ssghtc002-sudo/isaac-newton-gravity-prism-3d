#!/usr/bin/env python3
"""verify_framing_p15.py — Pure-Python V1 (ZERO bpy) S3-15 9:16 Framing, Mach Bullet-Cam Lock & EV QA (<= 240 lines)."""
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

import p15_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["1B_HERO_SHIELD"],
    (649, C.BEATS["3_SWAP_RIFLE"][1]),
    C.BEATS["5B_BALL_CLEAVE_EXPLODE"],
    C.BEATS["6C_DEADPAN_PAYOFF"],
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
    return [(parse_t(ln.split(",", 9)[1]), parse_t(ln.split(",", 9)[2])) for ln in ass.read_text(encoding="utf-8").splitlines() if ln.startswith("Dialogue:")]


def _check_alley_and_continuity() -> list[str]:
    issues, cuts, prev_loc = [], set(C.HARD_CUT_PRE_FRAMES), None
    for cf in C.HARD_CUT_PRE_FRAMES:
        if not (1 <= cf < C.TOTAL_FRAMES):
            issues.append(f"invalid_hard_cut_frame={cf}")
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, _, _, fstop, focus, _ = _pose(float(fr))
        if not (C.ALLEY_X_MIN <= loc[0] <= C.ALLEY_X_MAX):
            issues.append(f"f={fr}: cam_x={loc[0]:+.3f} outside alley [{C.ALLEY_X_MIN},{C.ALLEY_X_MAX}]")
        if not (C.ALLEY_Y_MIN <= loc[1] <= C.ALLEY_Y_MAX):
            issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside alley [{C.ALLEY_Y_MIN},{C.ALLEY_Y_MAX}]")
        if not (0.05 <= loc[2] <= 3.50):
            issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside [0.05,3.50]")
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
    issues = _check_alley_and_continuity()
    ev = C.EV
    # EV ordering, exact 300ms silence, QA counts & subtitle overlap checks
    ev_order = (
        "trigger_pull", "shot1_fire", "hero_brace", "ball_hit_9mm", "xray1_start",
        "bullet9_stop", "xray1_end", "swap_rifle", "rifle_fire", "rifle_cam",
        "xray2_start", "rifle_impact", "core_fracture", "xray2_end",
        "ball_explode", "halves_land", "pins_hit", "spare_glow",
    )
    for k0, k1 in zip(ev_order, ev_order[1:]):
        if ev[k0] > ev[k1]:
            issues.append(f"EV_order_fail: {k0}={ev[k0]} > {k1}={ev[k1]}")
    if ev["bgm_resume"] - ev["bgm_silence_start"] != 18:
        issues.append(f"climax_silence_mismatch: {ev['bgm_resume'] - ev['bgm_silence_start']}f != 18f (300ms)")
    if not (ev["bgm_silence_start"] <= ev["ball_explode"] <= ev["bgm_resume"]):
        issues.append("ball_explode_outside_bgm_silence")
    if len(C.QA_HERO_FRAMES) != 71 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"qa_count_mismatch: qa={len(C.QA_HERO_FRAMES)} sub_qa={len(C.SUBTITLE_QA_FRAMES)}")
    if C.HERO_EYES_WORLD[2] <= C.Z_BALL_TOP + 0.18:
        issues.append(f"hero_eyes_too_low: {C.HERO_EYES_WORLD[2]:.3f} <= {C.Z_BALL_TOP + 0.18:.3f}")

    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"subtitle_qa_frame_f{sf}_silent_or_missing")

    # Projectile straight-line & EV position locks
    if any(abs(C.bullet_pos_at(fr)[0]) > 1e-9 or abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for fr, exp_y in (
        (ev["shot1_fire"], C.Y_MUZZLE_9MM),
        (ev["ball_hit_9mm"], C.Y_BALL_FRONT),
        (ev["bullet9_stop"], C.Y_9MM_STOP),
        (ev["rifle_fire"], C.Y_MUZZLE_RIFLE),
        (ev["rifle_impact"], C.Y_BALL_FRONT),
    ):
        got_y = C.bullet_pos_at(fr)[1]
        if abs(got_y - exp_y) > 1e-4:
            issues.append(f"bullet_y(f={fr})={got_y:.4f} != {exp_y:.4f}")
    lh_pin, rh_pin = C.ball_half_pos_at(-1, ev["pins_hit"]), C.ball_half_pos_at(1, ev["pins_hit"])
    if abs(lh_pin[0] - C.PIN7_POS[0]) > 1e-4 or abs(lh_pin[1] - C.Y_PIN_DECK) > 1e-4:
        issues.append(f"left_half_miss_pin7: {lh_pin} vs {C.PIN7_POS}")
    if abs(rh_pin[0] - C.PIN10_POS[0]) > 1e-4 or abs(rh_pin[1] - C.Y_PIN_DECK) > 1e-4:
        issues.append(f"right_half_miss_pin10: {rh_pin} vs {C.PIN10_POS}")

    # Shot-1 9mm Hero Bullet-Cam (f=22..76) lock d(cam-bullet)/df == 0, NDC X & hero scale (1.38x flight / 1.00x X-ray)
    b1_0, l1_0 = C.bullet_pos_at(22.0), _pose(22.0)[0]
    off1 = tuple(l1_0[i] - b1_0[i] for i in range(3))
    s1_drift = 0.0
    for fr in range(22, 77):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        bp = C.bullet_pos_at(float(fr))
        s1_drift = max(s1_drift, *(abs((loc[i] - bp[i]) - off1[i]) for i in range(3)))
        nx1, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if not (-0.36 <= nx1 <= 0.05):
            issues.append(f"1A_bullet_cam_ndc_x_f{fr}={nx1:+.3f}")
            break
    if s1_drift > 1e-6:
        issues.append(f"1A_bullet_cam_drift={s1_drift:.2e} > 1e-6")
    if abs(C.bullet_hero_scale_at(42.0) - 1.38) > 1e-4 or abs(C.bullet_hero_scale_at(516.0) - 1.00) > 1e-4:
        issues.append(f"9mm_scale_mismatch: f42={C.bullet_hero_scale_at(42.0):.3f} f516={C.bullet_hero_scale_at(516.0):.3f}")

    # Mach Rifle Bullet-Cam (4A locked f731..768 -> 4B f769..912) exact lock d(cam - bullet)/df == 0 & >= 0.30m clearance!
    b4b_0, b4b_1 = C.BEATS["4B_MACH_BULLET_CAM"]
    b0, l0 = C.bullet_pos_at(731.0), _pose(731.0)[0]
    off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
    bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
    max_lock_drift, bcam_ndc_x = 0.0, 0.0
    for fr in range(731, b4b_1 + 1):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        bp = C.bullet_pos_at(float(fr))
        max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
        nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bcam_ndc_x = nx
        if not (-0.25 <= nx <= 0.10):
            issues.append(f"4B_bullet_ndc_x_f{fr}={nx:+.3f}")
            break
    if max_lock_drift > 1e-6:
        issues.append(f"4B_bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    bullet_clear_m = C.Y_BALL_FRONT - C.bullet_pos_at(float(b4b_1))[1]
    cam_clear_m = C.Y_BALL_FRONT - _pose(float(b4b_1))[0][1]
    if bullet_clear_m < 0.30 or cam_clear_m < 0.30:
        issues.append(f"4B_ball_clearance_f{b4b_1}: bullet={bullet_clear_m:.3f}m cam={cam_clear_m:.3f}m < 0.30m")

    # X-Ray beats (2 & 5A) crisp optical aperture & +X placement
    for bkey in ("2_XRAY_9MM_STOP", "5A_XRAY_CORE_SNAP"):
        f0, f1 = C.BEATS[bkey]
        for fr in (f0, (f0 + f1) // 2, f1):
            loc, _, _, fstop, _, _ = _pose(float(fr))
            if C.XRAY_CAM_SIDE != 1 or loc[0] <= 0.40 or not (16.0 <= fstop <= 22.0):
                issues.append(f"{bkey}_xray_optics_f{fr}: cam_x={loc[0]:.2f} f/{fstop:.1f}")
                break
    return issues, {
        "max_lock_drift": max(max_lock_drift, s1_drift), "bcam_ndc_x": bcam_ndc_x, "bcam_ang_deg": bcam_ang_deg,
        "bullet_clear_m": bullet_clear_m, "cam_clear_m": cam_clear_m,
    }


def _check_anchors(f: int, proj: Any) -> list[str]:
    fails: list[str] = []
    def _req(pts: tuple[tuple[str, Vec3], ...], mx: float, y0: float, y1: float) -> None:
        for lbl, pt in pts:
            nx, ny, nd = proj(pt)
            if nd < 0.12 or abs(nx) > mx or not (y0 <= ny <= y1):
                fails.append(f"{lbl}({nx:+.2f},{ny:+.2f},d={nd:.2f})")

    b = C.BEATS
    if f <= 12:
        _req((
            ("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])),
            ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])),
            ("muzzle", (0.0, C.Y_MUZZLE_9MM, C.Z_LINE)),
        ), 0.82, -0.52, 0.72)
    elif f < 22:
        bp = C.bullet_pos_at(f)
        _req((("bullet9_nose", bp),), 0.86, -0.52, 0.72)
    elif f <= b["1A_GLOCK_MACRO"][1]:
        bp, sc = C.bullet_pos_at(f), C.bullet_hero_scale_at(f)
        _req((("bullet9_nose", bp), ("bullet9_tail", (0.0, bp[1] - C.BULLET9_LEN * sc, C.Z_LINE))), 0.72, -0.52, 0.45)
    elif f <= b["1B_HERO_SHIELD"][1]:
        _req((("ball_front", (0.0, C.Y_BALL_FRONT, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["1C_9MM_CRACK_SHELL"][1]:
        _req((("ball_front", (0.0, C.Y_BALL_FRONT, C.Z_LINE)), ("ball_ctr", C.BALL_CENTER_WORLD)), 0.84, -0.52, 0.68)
    elif f <= b["2_XRAY_9MM_STOP"][1]:
        _req((("stop_9mm", (0.0, C.Y_9MM_STOP, C.Z_LINE)), ("ball_ctr", C.BALL_CENTER_WORLD)), 0.55, -0.52, 0.55)
    elif f <= 648:
        _req((("rifle_rear", (0.0, C.Y_RIFLE_REAR, C.Z_LINE)), ("rifle_muzzle", (0.0, C.Y_MUZZLE_RIFLE, C.Z_LINE))), 0.86, -0.52, 0.68)
    elif f <= b["3_SWAP_RIFLE"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("nose", C.HERO_NOSE_WORLD)), 0.70, -0.52, 0.60)
    elif f <= b["4A_RIFLE_BLAST"][1]:
        if f <= 720:
            _req((("rifle_rear", (0.0, C.Y_RIFLE_REAR, C.Z_LINE)), ("rifle_muzzle", (0.0, C.Y_MUZZLE_RIFLE, C.Z_LINE))), 0.86, -0.52, 0.68)
        elif f < 731:
            _req((("bullet_nose", C.bullet_pos_at(f)),), 0.86, -0.52, 0.68)
        else:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET556_LEN, C.Z_LINE))), 0.78, -0.52, 0.52)
    elif f <= b["4B_MACH_BULLET_CAM"][1]:
        bp = C.bullet_pos_at(f)
        _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET556_LEN, C.Z_LINE))), 0.70, -0.52, 0.45)
    elif f <= b["5A_XRAY_CORE_SNAP"][1]:
        _req((("ball_ctr", C.BALL_CENTER_WORLD),), 0.35, -0.52, 0.45)
    elif f <= b["5B_BALL_CLEAVE_EXPLODE"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("ball_ctr", C.BALL_CENTER_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["6A_HALVES_ROLL_LANE"][1]:
        _req((("halfL", C.ball_half_pos_at(-1, f)), ("halfR", C.ball_half_pos_at(1, f))), 0.84, -0.52, 0.55)
    elif f <= b["6B_SEVEN_TEN_STRIKE"][1]:
        _req((("pin7", (C.PIN7_POS[0], C.Y_PIN_DECK, 0.18)), ("pin10", (C.PIN10_POS[0], C.Y_PIN_DECK, 0.18))), 0.84, -0.52, 0.55)
    else:
        _req((("eyes", C.HERO_EYES_WORLD), ("nose", C.HERO_NOSE_WORLD)), 0.70, -0.52, 0.60)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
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
    samples.extend((
        ("1A_WHIP:f12", 12), ("1A_WHIP:f16", 16), ("1A_WHIP:f20", 20),
        ("1A_BULLET_CAM:f24", 24), ("1A_BULLET_CAM:f42", 42), ("1A_BULLET_CAM:f60", 60),
        ("3_SWAP_RIFLE:cut_end", 648), ("3_SWAP_RIFLE:hero_start", 649),
        ("4A_WHIP:f726", 726), ("4A_BULLET_CAM:f731", 731),
    ))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_ev_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 112
    print(f"{bar}\nS3-15 V38 BOWLING BALL FRAMING, HERO BULLET-CAMS & EV QA — {C.SLUG} | {len(results)} checks\n{bar}")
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
        f"PASSED: 100% ({len(results)}/{len(results)}) | bcam={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} "
        f"drift={m['max_lock_drift']:.1e} clear(b={m['bullet_clear_m']:.2f}m,c={m['cam_clear_m']:.2f}m) | {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
