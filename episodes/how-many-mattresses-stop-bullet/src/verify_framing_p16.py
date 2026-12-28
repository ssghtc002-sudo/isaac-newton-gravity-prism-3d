#!/usr/bin/env python3
"""verify_framing_p16.py — Pure-Python V1 (ZERO bpy) S3-16 9:16 Framing, Bullet-Cam Lock & EV QA (<= 350L)."""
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

import p16_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["1B_FLIPPED_MATTRESS"],
    C.BEATS["1D_CLEAN_EXIT"],
    C.BEATS["3_THREE_MATTRESS_STACK"],
    C.BEATS["6A_SURVIVE_RELIEF"],
    C.BEATS["6C_LADDER_CLIMB"],
)


def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return C.camera_pose_tuple(float(f))


def _is_hero_beat(f: int) -> bool:
    return any(a <= f <= b for a, b in HERO_WINDOWS)


def _hero_head_pts(f: int) -> tuple[Vec3, Vec3]:
    if f >= C.BEATS["6C_LADDER_CLIMB"][0]:
        px, py, pz = C.hero_climb_pelvis_at(float(f))
        u = C.smoothstep(1394.0, 1408.0, float(f))
        return (
            C._lv((px, py - 0.08, pz + 0.68), (-0.55, 1.17, 1.59), u),
            C._lv((px, py - 0.08, pz + 0.82), (-0.65, 1.19, 1.61), u),
        )
    return (C.HERO_EYES_WORLD, C.HERO_CROWN_WORLD)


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


def _check_room_and_continuity() -> list[str]:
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
    issues = _check_room_and_continuity()
    ev = C.EV
    ev_order = (
        "trigger_pull", "shot1_fire", "brass_casing_1", "single_cutaway_on", "mattress1_entry",
        "spring_clip_1", "mattress1_exit", "hero_pass", "rewind_start", "rewind_end",
        "stack_start", "stack_lock", "shot2_fire", "brass_casing_2", "bullet_cam_2",
        "stack_entry", "xray_start", "coil_clip", "tumble_90", "foam_wrap_start",
        "bgm_silence_start", "bullet_stop", "bgm_resume", "xray_end",
        "relief_exhale", "tower_swap", "ladder_step_1", "ladder_step_2", "ladder_step_3", "bed_top_flop",
    )
    for k0, k1 in zip(ev_order, ev_order[1:]):
        if ev[k0] > ev[k1]:
            issues.append(f"EV_order_fail: {k0}={ev[k0]} > {k1}={ev[k1]}")
    if ev["bgm_resume"] - ev["bgm_silence_start"] != 18:
        issues.append(f"climax_silence_mismatch: {ev['bgm_resume'] - ev['bgm_silence_start']}f != 18f (300ms)")
    if not (ev["bgm_silence_start"] <= ev["bullet_stop"] <= ev["bgm_resume"]):
        issues.append("bullet_stop_outside_bgm_silence")
    if len(C.QA_HERO_FRAMES) != 71 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"qa_count_mismatch: qa={len(C.QA_HERO_FRAMES)} sub_qa={len(C.SUBTITLE_QA_FRAMES)}")
    if C.Z_MATTRESS_BASE != 0.0 or C.HERO_EYES_WORLD[2] <= C.Z_MATTRESS_TOP + 0.10:
        issues.append(f"mattress_ground_or_eyes_fail: base={C.Z_MATTRESS_BASE:.3f} eyes_z={C.HERO_EYES_WORLD[2]:.3f}")
    if C.stack_visible_at(C.TOWER_SWAP_FRAME) or not C.tower_visible_at(C.TOWER_SWAP_FRAME):
        issues.append("tower_swap_visibility_mismatch")
    if C.bullet_tumble_yaw_deg(ev["coil_clip"] - 2) != 0.0 or C.bullet_tumble_yaw_deg(ev["tumble_90"]) < 87.9:
        issues.append("bullet_tumble_yaw_mismatch")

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

    # Projectile straight-line & EV position locks
    if any(abs(C.bullet_pos_at(fr)[0]) > 1e-9 or abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for fr, exp_y in (
        (ev["shot1_fire"], C.Y_MUZZLE),
        (ev["mattress1_entry"], C.Y_SINGLE_FRONT),
        (ev["mattress1_exit"], C.Y_SINGLE_BACK),
        (ev["hero_pass"], C.Y_HERO_CHEST),
        (ev["rewind_start"], 1.720),
        (ev["rewind_end"], C.Y_MUZZLE),
        (ev["shot2_fire"], C.Y_MUZZLE),
        (ev["stack_entry"], C.Y_STACK_FRONT),
        (ev["bullet_stop"], C.Y_BULLET_STOP),
    ):
        got_y = C.bullet_pos_at(fr)[1]
        if abs(got_y - exp_y) > 1e-4:
            issues.append(f"bullet_y(f={fr})={got_y:.4f} != {exp_y:.4f}")

    # Shot-1 (22..78) & Shot-2 (698..742) V38 Rear-3/4 Hero Bullet-Cam locks: d(cam-bullet)/df == 0 & NDC X in [-0.36, +0.05]
    max_lock_drift, bcam_ndc_x, bcam_ang_deg = 0.0, 0.0, 0.0
    for lbl, l0_f, l1_f in (("1A", 22, C.BEATS["1A_GLOCK_MACRO"][1]), ("4A", ev["bullet_cam_2"], C.BEATS["4A_SHOT2_BULLET_CAM"][1])):
        b0, c0 = C.bullet_pos_at(float(l0_f)), _pose(float(l0_f))[0]
        off0 = (c0[0] - b0[0], c0[1] - b0[1], c0[2] - b0[2])
        bcam_ang_deg = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
        for fr in range(l0_f, l1_f + 1):
            loc, tgt, lens, _, _, roll = _pose(float(fr))
            bp = C.bullet_pos_at(float(fr))
            max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
            nx, _, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            bcam_ndc_x = nx
            if not (-0.36 <= nx <= 0.05):
                issues.append(f"{lbl}_bullet_ndc_x_f{fr}={nx:+.3f} outside [-0.36,+0.05]")
                break
    if max_lock_drift > 1e-6:
        issues.append(f"bullet_cam_drift={max_lock_drift:.2e} > 1e-6")
    b4_end = C.BEATS["4A_SHOT2_BULLET_CAM"][1]
    cam_clear_m = C.Y_STACK_FRONT - _pose(float(b4_end))[0][1]
    if cam_clear_m < 0.12:
        issues.append(f"4A_mattress_clearance_f{b4_end}: cam={cam_clear_m:.3f}m < 0.12m")
    if abs(C.bullet_hero_scale_at(42) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(864) - 1.0) > 1e-6:
        issues.append("bullet_hero_scale_mismatch")

    # X-Ray beats (4B & 5) crisp optical aperture & +X placement
    for bkey in ("4B_XRAY_COIL_TUMBLE", "5_XRAY_FOAM_STOP"):
        f0, f1 = C.BEATS[bkey]
        for fr in (f0, (f0 + f1) // 2, f1):
            loc, _, _, fstop, _, _ = _pose(float(fr))
            if C.XRAY_CAM_SIDE != 1 or loc[0] <= 0.40 or not (20.0 <= fstop <= 28.0):
                issues.append(f"{bkey}_xray_optics_f{fr}: cam_x={loc[0]:.2f} f/{fstop:.1f}")
                break
    return issues, {
        "max_lock_drift": max_lock_drift, "bcam_ndc_x": bcam_ndc_x,
        "bcam_ang_deg": bcam_ang_deg, "cam_clear_m": cam_clear_m,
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
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN, C.Z_LINE))), 0.78, -0.52, 0.52)
    elif f <= b["1B_FLIPPED_MATTRESS"][1]:
        _req((("m1_top", (0.0, C.Y_SINGLE_FRONT, C.Z_MATTRESS_TOP)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["1C_HOLLOW_SPRINGS"][1]:
        _req((("m1_ctr", (0.0, C.Y_SINGLE_MATTRESS, C.Z_LINE)),), 0.75, -0.52, 0.65)
    elif f <= b["1D_CLEAN_EXIT"][1]:
        _req((("m1_exit", (0.0, C.Y_SINGLE_BACK, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["2_REWIND_TRACK"][1]:
        _req((("bullet", C.bullet_pos_at(f)),), 0.84, -0.52, 0.55)
    elif f <= b["3_THREE_MATTRESS_STACK"][1]:
        _req((("stack_front", (0.0, C.Y_STACK_FRONT, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.52, 0.65)
    elif f <= b["4A_SHOT2_BULLET_CAM"][1]:
        if f <= 688:
            _req((
                ("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])),
                ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])),
                ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)),
            ), 0.82, -0.52, 0.68)
        elif f >= 698:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN, C.Z_LINE))), 0.78, -0.52, 0.52)
    elif f <= b["5_XRAY_FOAM_STOP"][1]:
        _req((("xray_bullet", C.bullet_pos_at(f)),), 0.35, -0.52, 0.45)
    elif f <= b["6A_SURVIVE_RELIEF"][1]:
        _req((("eyes", C.HERO_EYES_WORLD), ("head", C.HERO_HEAD_CENTER)), 0.70, -0.52, 0.60)
    elif f <= b["6B_LADDER_REVEAL"][1]:
        _req((("tower_top", (C.TOWER_CENTER_XY[0], C.TOWER_CENTER_XY[1], C.Z_TOWER_TOP)), ("ladder_top", C.LADDER_TOP_POS)), 0.86, -0.52, 0.72)
    else:
        eyes_pt, _ = _hero_head_pts(f)
        if f >= 1416:
            _req((("mcu_upper_chest", (-0.36, 1.16, 1.48)), ("climb_eyes", eyes_pt)), 0.84, -0.52, 0.65)
        else:
            _req((("climb_pelvis", C.hero_climb_pelvis_at(f)), ("climb_eyes", eyes_pt)), 0.84, -0.52, 0.65)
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
        eyes_pt, crown_pt = _hero_head_pts(f)
        ex, eyes_y, ed = proj(eyes_pt)
        _, crown_y, cd = proj(crown_pt)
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
    samples.extend((f"1A_BULLET_CAM:f{fr}", fr) for fr in (24, 42, 62))
    samples.append(("4A_BULLET_CAM:lock0", int(C.EV["bullet_cam_2"])))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_ev_and_locks()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 112
    print(f"{bar}\nS3-16 V1 MATTRESSES FRAMING, BULLET-CAM LOCK & EV QA — {C.SLUG} | {len(results)} checks\n{bar}")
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
        f"drift={m['max_lock_drift']:.1e} clear(cam={m['cam_clear_m']:.3f}m>=0.12m) | {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
