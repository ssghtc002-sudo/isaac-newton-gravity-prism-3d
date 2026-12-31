"""studio_wave4_qa.py — Pure-Python Day-1 V7 Wave-4 QA Frame Generator & Contract Gate (ZERO bpy; <= 220L)."""
from __future__ import annotations

import math, sys, time
from pathlib import Path
from typing import Any, Mapping, Sequence

if str(_SRC := Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(_SRC))

import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]


def _extract_ev_frames(ev_dict: Mapping[str, Any] | None) -> list[int]:
    out: list[int] = []
    for v in (ev_dict or {}).values():
        vals = v if isinstance(v, (tuple, list, set)) else (v,)
        out.extend(int(round(x)) for x in vals if isinstance(x, (int, float)) and not isinstance(x, bool))
    return out


def make_wave4_qa_frames(
    total_frames: int, ev_dict: Mapping[str, Any] | None = None, *, fps: int = 60,
    extra_frames: Sequence[int] = (), cuts: Sequence[int] = (), step_s: float = 0.25,
) -> list[int]:
    """Guarantee EVERY 0.25s frame (15,30,...,tf) + {1,2,4,6} + cut triples + EV + last 3 frames in QA_HERO_FRAMES."""
    tf, step = max(1, int(total_frames)), max(1, int(round(float(fps) * float(step_s))))
    cut_triples = {f for c in cuts for f in (int(c) - 1, int(c), int(c) + 1)}
    frames = set(range(step, tf + 1, step)) | {1, 2, 4, 6, tf - 2, tf - 1, tf} | cut_triples | set(_extract_ev_frames(ev_dict)) | {int(f) for f in extra_frames}
    return sorted(f for f in frames if 1 <= f <= tf)


def _unpack_pose(raw: Any) -> tuple[Vec3, Vec3, float, float, float, float]:
    if isinstance(raw, Mapping):
        loc, tgt = tuple(float(v) for v in raw["loc"][:3]), tuple(float(v) for v in raw["tgt"][:3])
        return loc, tgt, float(raw["lens"]), float(raw["fstop"]), float(raw["focus"]) if raw.get("focus") is not None else math.dist(loc, tgt), float(raw.get("roll_deg", 0.0))  # type: ignore[return-value]
    loc, tgt = (float(raw[0][0]), float(raw[0][1]), float(raw[0][2])), (float(raw[1][0]), float(raw[1][1]), float(raw[1][2]))
    return loc, tgt, float(raw[2]), float(raw[3]), (float(raw[4]) if len(raw) >= 5 and raw[4] is not None else math.dist(loc, tgt)), (float(raw[5]) if len(raw) >= 6 else 0.0)


def _pt_ray_err_mm(pt: Sequence[float], orig: Sequence[float], d_u: Vec3) -> float:
    vx, vy, vz = float(pt[0]) - float(orig[0]), float(pt[1]) - float(orig[1]), float(pt[2]) - float(orig[2])
    pr = vx * d_u[0] + vy * d_u[1] + vz * d_u[2]
    return math.sqrt((vx - pr * d_u[0]) ** 2 + (vy - pr * d_u[1]) ** 2 + (vz - pr * d_u[2]) ** 2) * 1000.0


def _check_act1_ray_mm(C: Any, tf: int) -> tuple[float, list[str]]:
    ev = getattr(C, "EV", {}) or {}
    p_muz = getattr(C, "ACT1_MUZZLE_POS", None) or getattr(C, "MUZZLE_POS", None) or ((0.0, float(C.Y_MUZZLE), float(C.Z_LINE)) if hasattr(C, "Y_MUZZLE") and hasattr(C, "Z_LINE") else None)
    p_tgt = getattr(C, "ACT1_TARGET_POS", None) or getattr(C, "TARGET_POS", None) or getattr(C, "HERO_FOREHEAD_WORLD", None) or getattr(C, "HERO_POCKET_WORLD", None) or ((0.0, float(C.Y_SINGLE_FRONT), float(C.Z_LINE)) if hasattr(C, "Y_SINGLE_FRONT") and hasattr(C, "Z_LINE") else None)
    if p_muz is None or p_tgt is None: return 0.0, []
    dx, dy, dz = float(p_tgt[0]) - float(p_muz[0]), float(p_tgt[1]) - float(p_muz[1]), float(p_tgt[2]) - float(p_muz[2])
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6: return 999.0, ["act1_ray_degenerate_zero_length"]
    d_u, max_err = (dx / ln, dy / ln, dz / ln), 0.0
    if (aim := getattr(C, "ACT1_MUZZLE_DIR", None) or getattr(C, "GLOCK_AIM_DIR", None)) is not None:
        al = math.sqrt(sum(float(c) ** 2 for c in aim[:3])) or 1.0
        max_err = max(max_err, _pt_ray_err_mm(p_tgt, p_muz, (float(aim[0]) / al, float(aim[1]) / al, float(aim[2]) / al)))
    bpos_fn = getattr(C, "act1_bullet_pos_at", None) or getattr(C, "bullet_pos_at", None)
    if callable(bpos_fn):
        f0 = max(2, int(ev.get("shot1_fire", 2)))
        f1 = next((int(ev[k]) for k in ("act1_hit", "shot1_hit", "deck1_hit", "single_nokia_hit", "target1_hit") if k in ev), int(next(iter((getattr(C, "BEATS", {}) or {}).values()), (1, min(tf, 74)))[1]))
        f1 = max(f0, min(tf, f1))
        for fr in sorted(set(range(f0, f1 + 1, max(1, (f1 - f0) // 16))) | {f0, f1}):
            max_err = max(max_err, _pt_ray_err_mm(bpos_fn(float(fr)), p_muz, d_u))
    return max_err, ([f"act1_collinear_ray_err={max_err:.3f}mm > 1.000mm"] if max_err > 1.0 else [])


def _hero_windows(C: Any) -> list[tuple[int, int]]:
    if hasattr(C, "HERO_WINDOWS"): return [(int(a), int(b)) for a, b in C.HERO_WINDOWS]
    toks = ("HERO", "REVEAL", "HEADSHOT", "RELIEF", "STARE", "PAYOFF", "SMIRK", "FACE")
    return [(int(v[0]), int(v[1])) for k, v in (getattr(C, "BEATS", {}) or {}).items() if any(t in str(k).upper() for t in toks)]


def verify_wave4_contract(C: Any, *, verbose: bool = True) -> dict[str, Any]:
    """<0.2s pure-Python Wave-4 contract framing, ray-alignment, QA coverage, subtitle & last-frame safety gate."""
    t0, issues, warnings = time.perf_counter(), [], []
    tf, fps, ev = int(getattr(C, "TOTAL_FRAMES", 1440)), int(getattr(C, "FPS", 60)), (getattr(C, "EV", {}) or {})
    sh, sw = float(getattr(C, "SENSOR_H_MM", 36.0)), float(getattr(C, "SENSOR_W_MM", 20.25))

    # 1. 100% QA_HERO_FRAMES coverage (every 0.5s + 1,2,4,6 + all EV values + TOTAL_FRAMES)
    req_qa, qa_list = set(make_wave4_qa_frames(tf, ev, fps=fps)), [int(f) for f in (getattr(C, "QA_HERO_FRAMES", ()) or ())]
    qa_set, missing_qa = set(qa_list), sorted(req_qa - set(qa_list))
    if missing_qa: issues.append(f"qa_frames_missing({len(missing_qa)}): {missing_qa[:10]}")
    if any(f < 1 or f > tf for f in qa_list): issues.append("qa_frames_out_of_range")

    # 2. Act-1 collinear ray error <= 1.0 mm
    ray_err_mm, ray_issues = _check_act1_ray_mm(C, tf); issues.extend(ray_issues)

    # 3. HARD_CUT_PRE_FRAMES, SUBTITLE_QA_FRAMES & inclusive last-frame visibility safety
    cuts = [int(x) for x in (getattr(C, "HARD_CUT_PRE_FRAMES", ()) or ())]
    if cuts != sorted(set(cuts)) or any(c < 1 or c >= tf for c in cuts): issues.append(f"hard_cut_pre_frames_invalid: {cuts}")
    cut_set, sub_qa = set(cuts), [int(x) for x in (getattr(C, "SUBTITLE_QA_FRAMES", ()) or ())]
    if len(sub_qa) < 3: issues.append(f"subtitle_qa_frames_lt_3: {sub_qa}")
    else:
        max_end_s = float((getattr(C, "SUBTITLE_SPEC", {}) or {}).get("max_end_s", tf / float(fps)))
        for sf in sub_qa:
            if not (1 <= sf <= tf) or sf not in qa_set: issues.append(f"subtitle_qa_frame_f{sf}_missing_from_QA_HERO_FRAMES")
            elif (sf / float(fps)) > max_end_s + 1e-6: issues.append(f"subtitle_qa_frame_f{sf}_past_max_end_s({max_end_s:.2f}s)")
    if hasattr(C, "STACK_DROP_FRAME") and int(C.STACK_DROP_FRAME) <= tf:
        issues.append(f"STACK_DROP_FRAME={int(C.STACK_DROP_FRAME)} <= TOTAL_FRAMES({tf}) (final-frame pop!)")
    for attr in dir(C):
        if attr.endswith(("_DROP_FRAME", "_HIDE_FRAME")) and attr != "STACK_DROP_FRAME" and isinstance(getattr(C, attr, None), int) and getattr(C, attr) == tf:
            issues.append(f"{attr}={tf} == TOTAL_FRAMES({tf}) (inclusive last-frame pop!)")

    # 4. Framing, subtitle clearance, crown <= 0.88, camera clearance > 0.12m & zero room-wall clipping
    pose_fn = getattr(C, "camera_pose_at", None) or getattr(C, "camera_pose_tuple", None)
    max_abs_x, min_ndc_y, max_crown_y, min_clear = 0.0, 999.0, -999.0, 999.0
    if not callable(pose_fn):
        issues.append("missing_camera_pose_at")
    else:
        beats, hero_wins = (getattr(C, "BEATS", {}) or {}), _hero_windows(C)
        sample_fs = set(qa_list) | {1, tf} | {fr for a, b in beats.values() for fr in (max(1, int(a)), min(tf, (int(a) + int(b)) // 2), min(tf, int(b)))}
        is_hero_fn, aabb_fn, eyes_w, crown_w = getattr(C, "is_hero_beat", None), getattr(C, "hero_aabb_at", None), getattr(C, "HERO_EYES_WORLD", None), getattr(C, "HERO_CROWN_WORLD", None)
        cam_xlim, rx0, rx1 = getattr(C, "CAM_X_LIMIT", None), getattr(C, "ROOM_X_MIN", None), getattr(C, "ROOM_X_MAX", None)
        ry0, ry1 = getattr(C, "CAM_Y_MIN", getattr(C, "ROOM_Y_MIN", None)), getattr(C, "CAM_Y_MAX", getattr(C, "ROOM_Y_MAX", None))
        rz0, rz1 = getattr(C, "CAM_Z_MIN", getattr(C, "ROOM_Z_MIN", None)), getattr(C, "CAM_Z_MAX", getattr(C, "ROOM_Z_MAX", None))
        wm = 0.0 if hasattr(C, "CAM_Y_MIN") else 0.05

        for fr in sorted(f for f in sample_fs if 1 <= f <= tf):
            loc, tgt, lens, _fs, _foc, roll = _unpack_pose(pose_fn(float(fr)))
            if cam_xlim is not None and abs(loc[0]) > float(cam_xlim): issues.append(f"f={fr}: |cam_x|={abs(loc[0]):.3f} > CAM_X_LIMIT({cam_xlim})")
            elif rx0 is not None and rx1 is not None and not (float(rx0) + 0.05 <= loc[0] <= float(rx1) - 0.05): issues.append(f"f={fr}: cam_x={loc[0]:+.3f} clips room X")
            if ry0 is not None and ry1 is not None and not (float(ry0) + wm <= loc[1] <= float(ry1) - wm): issues.append(f"f={fr}: cam_y={loc[1]:+.3f} clips room Y")
            if rz0 is not None and rz1 is not None and not (float(rz0) + wm <= loc[2] <= float(rz1) - wm): issues.append(f"f={fr}: cam_z={loc[2]:+.3f} clips room Z")
            tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, sh, sw)
            min_clear, max_abs_x, min_ndc_y = min(min_clear, td), max(max_abs_x, abs(tx)), min(min_ndc_y, ty)
            if td <= 0.12: issues.append(f"f={fr}: cam_clearance={td:.3f}m <= 0.12m")
            is_h = bool(is_hero_fn(fr)) if callable(is_hero_fn) else any(a <= fr <= b for a, b in hero_wins)
            if callable(aabb_fn):
                a0, a1 = aabb_fn(float(fr))
                box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.86, min_y=-0.52, max_y=(0.88 if is_h else 0.78), min_depth=0.12, sensor_h_mm=sh, sensor_w_mm=sw)
                max_abs_x, min_ndc_y, min_clear = max(max_abs_x, box["max_abs_x"]), min(min_ndc_y, box["min_y"]), min(min_clear, box["min_depth"])
                if not box["passed"]: issues.append(f"f={fr}: aabb({'; '.join(box['violations'])})")
            if is_h and eyes_w is not None:
                ex, ey, ed = QA.project_world_to_ndc(eyes_w, loc, tgt, lens, roll, sh, sw)
                max_abs_x, min_ndc_y, min_clear = max(max_abs_x, abs(ex)), min(min_ndc_y, ey), min(min_clear, ed)
                if ed <= 0.12 or abs(ex) > 0.86 or ey < -0.52: issues.append(f"f={fr}: hero_eyes({ex:+.2f},{ey:+.2f},d={ed:.2f}) unsafe")
                elif not (-0.24 <= ey <= 0.62): warnings.append(f"f={fr}: hero_eyes_y={ey:+.2f} outside [-0.24,+0.62]")
            if is_h and crown_w is not None:
                _, cy, cd = QA.project_world_to_ndc(crown_w, loc, tgt, lens, roll, sh, sw)
                max_crown_y, min_clear = max(max_crown_y, cy), min(min_clear, cd)
                if cd <= 0.12 or cy > 0.88: issues.append(f"f={fr}: hero_crown_y={cy:+.2f} > 0.88 (d={cd:.2f})")
            if fr < tf and fr not in cut_set and (jmp := math.dist(loc, _unpack_pose(pose_fn(float(fr + 1)))[0])) > 0.35:
                issues.append(f"f={fr}->{fr + 1}: unflagged cam jump {jmp:.3f}m (add {fr} to HARD_CUT_PRE_FRAMES)")

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    rep = {"passed": len(issues) == 0, "issues": issues[:32], "warnings": warnings[:16], "metrics": {
        "qa_frames_count": len(qa_list), "missing_qa_frames": missing_qa[:10], "act1_ray_err_mm": round(ray_err_mm, 4),
        "max_abs_ndc_x": round(max_abs_x, 3), "min_ndc_y": round(min_ndc_y, 3) if min_ndc_y < 900 else 0.0,
        "max_crown_ndc_y": round(max_crown_y, 3) if max_crown_y > -900 else 0.0,
        "min_cam_clearance_m": round(min_clear, 3) if min_clear < 900 else 0.0, "elapsed_ms": round(elapsed_ms, 2),
    }}
    if verbose:
        print(f"[Wave4 QA {'PASS' if rep['passed'] else f'FAIL({len(issues)})'}] qa={len(qa_list)} ray={ray_err_mm:.3f}mm |X|<={rep['metrics']['max_abs_ndc_x']:.2f} minY={rep['metrics']['min_ndc_y']:+.2f} crY={rep['metrics']['max_crown_ndc_y']:+.2f} clr={rep['metrics']['min_cam_clearance_m']:.2f}m ({elapsed_ms:.1f}ms)")
        for it in rep["issues"][:12]: print(f"  [FAIL] {it}")
    return rep
