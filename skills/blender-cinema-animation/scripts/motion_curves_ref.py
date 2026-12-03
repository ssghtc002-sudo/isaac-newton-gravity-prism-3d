#!/usr/bin/env python3
"""
motion_curves_ref.py — Zero-bpy Verification & ASCII Reference for `src/studio_animation.py`.

Dynamically resolves repo root, runs strict assertions on every pure-Python motion
primitive, and prints a compact ASCII curve summary table.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path


def _find_repo_src() -> Path:
    here = Path(__file__).resolve()
    for parent in (here.parent, *here.parents):
        cand = parent / "src" / "studio_animation.py"
        if cand.is_file():
            return cand.parent
    raise FileNotFoundError("Could not locate src/studio_animation.py in parent hierarchy")


REPO_SRC = _find_repo_src()
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

import studio_animation as SA  # noqa: E402


def _near(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) <= tol


def run_assertions() -> None:
    # 1. Core scalar/vector primitives
    assert SA.clamp(-2.0, 0.0, 1.0) == 0.0
    assert SA.clamp(3.0, 0.0, 1.0) == 1.0
    assert _near(SA.lerp(2.0, 6.0, 0.25), 3.0)
    assert SA.lerp3((0.0, 2.0, 4.0), (2.0, 6.0, 8.0), 0.5) == (1.0, 4.0, 6.0)
    assert SA.smoothstep(0.0, 1.0, 0.0) == 0.0 and SA.smoothstep(0.0, 1.0, 1.0) == 1.0
    assert _near(SA.smoothstep(0.0, 1.0, 0.5), 0.5)
    assert SA.smootherstep(0.0, 1.0, 0.0) == 0.0 and SA.smootherstep(0.0, 1.0, 1.0) == 1.0
    assert _near(SA.smootherstep(0.0, 1.0, 0.5), 0.5)

    # 2. Disney anticipation + overshoot curve
    assert SA.ease_anticipation_overshoot(0.0) == 0.0
    assert SA.ease_anticipation_overshoot(1.0) == 1.0
    samples_ao = [SA.ease_anticipation_overshoot(i / 100.0, 0.08, 0.10) for i in range(101)]
    assert _near(min(samples_ao), -0.08, tol=1e-3), f"Expected -0.08 dip, got {min(samples_ao)}"
    assert _near(max(samples_ao), 1.10, tol=1e-3), f"Expected 1.10 overshoot, got {max(samples_ao)}"
    assert _near(SA.ease_anticipation_overshoot(0.5, 0.0, 0.0), 0.5)

    # 3. Damped physical spring step
    assert SA.damped_spring_step(0.0) == 0.0
    assert SA.damped_spring_step(1.0) == 1.0
    samples_sp = [SA.damped_spring_step(i / 100.0, freq_hz=2.6, decay=4.5) for i in range(101)]
    assert max(samples_sp) > 1.02, f"Expected spring overshoot > 1.02, got {max(samples_sp)}"
    assert abs(samples_sp[-5] - 1.0) < 0.03, "Spring must settle cleanly near 1.0"

    # 4. Recoil impulse envelope
    assert SA.recoil_impulse(-1.0) == 0.0
    assert SA.recoil_impulse(0.0) == 0.0
    assert SA.recoil_impulse(28.0) == 0.0
    assert SA.recoil_impulse(40.0) == 0.0
    assert _near(SA.recoil_impulse(6.0, peak_frame=6.0, settle_frames=28.0), 1.0)
    recoil_vals = [SA.recoil_impulse(float(dt), 6.0, 28.0, 0.12) for dt in range(29)]
    assert min(recoil_vals) < -0.10, f"Expected negative rebound dip, got {min(recoil_vals)}"
    recoil_pos = [SA.recoil_impulse(float(dt), 6.0, 28.0, 0.0) for dt in range(29)]
    assert min(recoil_pos) >= 0.0 and _near(max(recoil_pos), 1.0)

    # 5. Kinetic chain phase (staggered joints)
    assert SA.kinetic_chain_phase(100, 100, lag_frames=4, dur_frames=10) == 0.0
    assert _near(SA.kinetic_chain_phase(109, 100, lag_frames=4, dur_frames=10), 0.5)
    assert SA.kinetic_chain_phase(114, 100, lag_frames=4, dur_frames=10) == 1.0
    p_hand = SA.kinetic_chain_phase(108, 100, lag_frames=0, dur_frames=12)
    p_shoulder = SA.kinetic_chain_phase(108, 100, lag_frames=3, dur_frames=12)
    p_head = SA.kinetic_chain_phase(108, 100, lag_frames=6, dur_frames=12)
    assert p_hand > p_shoulder > p_head

    # 6. Parabolic world handoff arc
    p0, p1 = (0.0, 0.0, 1.0), (1.0, 2.0, 1.0)
    assert SA.parabolic_arc_point(p0, p1, 0.0, 0.06) == p0
    assert SA.parabolic_arc_point(p0, p1, 1.0, 0.06) == p1
    mid = SA.parabolic_arc_point(p0, p1, 0.5, 0.06)
    assert _near(mid[0], 0.5) and _near(mid[1], 1.0) and _near(mid[2], 1.06)

    # 7. Continuous Euler XYZ unwrapping across ±pi seam
    prev = (0.0, 0.0, math.radians(178.0))
    nxt = (0.0, 0.0, math.radians(-179.0))
    unw = SA.unwrap_euler_xyz(nxt, prev)
    assert _near(math.degrees(unw[2]), 181.0, tol=1e-4), f"Expected 181°, got {math.degrees(unw[2])}"

    # 8. Impact shake offset & hard-cut/loop zero-guards
    cuts = frozenset({300, 600, 1200})
    wins = (("impact_a", 295, 20, 0.0020, 0.29), ("impact_b", 1, 20, 0.0020, 0.29), ("impact_c", 1790, 20, 0.0020, 0.29))
    assert SA.impact_shake_offset(1, wins, cuts, total_frames=1800) == (0.0, 0.0, 0.0)
    assert SA.impact_shake_offset(1800, wins, cuts, total_frames=1800) == (0.0, 0.0, 0.0)
    for fc in cuts:
        assert SA.impact_shake_offset(fc, wins, cuts, total_frames=1800) == (0.0, 0.0, 0.0)
    mid_shake = SA.impact_shake_offset(298, wins, cuts, total_frames=1800, max_amp_m=0.0025)
    assert any(abs(v) > 1e-5 for v in mid_shake)
    assert all(abs(v) <= 0.0025 + 1e-12 for v in mid_shake)

    # 9. Adaptive keyframe collector
    kfs = SA.collect_adaptive_keyframes(1800, hard_cut_pre_frames=cuts, base_step=4, dense_windows=((295, 310), (1750, 1800)))
    assert kfs == sorted(set(kfs))
    assert kfs[0] == 1 and kfs[-1] == 1800
    for fc in cuts:
        assert {fc - 1, fc, fc + 1}.issubset(kfs)
    for f in range(1750, 1801):
        assert f in kfs


def _bar(val: float, lo: float = -0.2, hi: float = 1.2, width: int = 18) -> str:
    t = SA.clamp((val - lo) / (hi - lo), 0.0, 1.0)
    idx = int(round(t * (width - 1)))
    zero = int(round((0.0 - lo) / (hi - lo) * (width - 1)))
    chars = [" "] * width
    chars[zero] = "|"
    chars[idx] = "*"
    return "[" + "".join(chars) + "]"


def print_summary_table() -> None:
    print("studio_animation.py — All pure-Python unit assertions PASSED!\n")
    print(f"{'u':>4}  {'smoother':>8}  {'ant+ovr':>8}  {'spring':>8}  {'recoil(dt)':>10}  {'arc_dz(m)':>9}  ANT+OVR CURVE")
    print("-" * 76)
    for i in range(11):
        u = i / 10.0
        sm = SA.smootherstep(0.0, 1.0, u)
        ao = SA.ease_anticipation_overshoot(u, 0.08, 0.10)
        sp = SA.damped_spring_step(u, 2.6, 4.5)
        rc = SA.recoil_impulse(u * 28.0, 6.0, 28.0, 0.12)
        dz = SA.parabolic_arc_point((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), u, 0.06)[2]
        print(f"{u:4.1f}  {sm:8.4f}  {ao:8.4f}  {sp:8.4f}  {rc:10.4f}  {dz:9.4f}  {_bar(ao)}")


def main() -> int:
    run_assertions()
    print_summary_table()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
