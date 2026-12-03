"""
ch_officer_b6_arm.py — Beat 6 Pluck, Hold & Flick Right-Arm Choreography Solver
for `Target_Officer` (`how-bulletproof-vest-works`).
"""
from __future__ import annotations

import math

import vest_contract as C
from ch_rig_utils import _lerp, _lerp3, _smoothstep

_GUARD_R = ((-0.06, 0.36, -0.93), (0.54, 0.22, -0.81), (0.66, 0.14, -0.74))
_RECOIL_R = ((-0.22, 0.48, -0.85), (0.50, 0.26, -0.83), (0.62, 0.16, -0.77))
_PLUCK_R = ((0.36, 0.24, -0.90), (0.64, -0.58, 0.16), (0.46, -0.66, 0.12))
_HOLD_R = ((0.54, 0.12, -0.82), (0.78, -0.22, 0.46), (0.82, -0.14, 0.36))
_WIND_R = ((0.52, 0.08, -0.85), (0.74, -0.28, 0.44), (0.76, -0.26, 0.40))
_FLICK_R = ((0.48, 0.42, -0.77), (0.74, 0.48, 0.42), (0.86, 0.62, 0.16))
_RELAX_R = ((-0.03, 0.22, -0.97), (0.28, 0.10, -0.95), (0.32, 0.06, -0.95))


def solve_beat6_right_arm(
    ef: float,
    recoil_env: float,
) -> tuple[
    tuple[float, float, float],
    tuple[float, float, float],
    tuple[float, float, float],
    float,
    bool,
    float,
    float,
]:
    """
    Solve Beat 6 (`f=1261..1560`) right-arm FK vectors, finger curl, pinch flag,
    wrist twist, and right shoulder elevation:
      - `1261..1345`: Kinetic punch recoil & recovery (`EV["defender_punch"]=1272`)
      - `1345..1400`: Open (`1365..1388`) then pinch mid-chest grab (`EV["slug_pluck"]=1400`)
      - `1401..1448`: Heroic centered slug hold (`1418..1448`) with subtle poise
      - `1453..1459`: Crisp cock-back windup
      - `1460..1480`: Brisk wrist flick (`EV["slug_flick"]=1460 -> 1480`, `Q12=1480`)
      - `1480..1560`: Follow-through (`1504`) & smooth hero lower (`1504..1554..1560`)
    """
    f_punch = float(C.EV["defender_punch"])    # 1272.0
    f_reach = float(C.EV["slug_reach_start"])  # 1345.0
    f_pluck = float(C.EV["slug_pluck"])        # 1400.0
    f_flick = float(C.EV["slug_flick"])        # 1460.0

    f_hold_ready = 1418.0
    f_hold_end = 1448.0
    f_wind_start = 1453.0
    f_flick_peak = 1480.0
    f_lower_start = 1504.0
    f_lower_end = 1554.0

    guard_r_ua, guard_r_fa, guard_r_ha = _GUARD_R
    recoil_r_ua, recoil_r_fa, recoil_r_ha = _RECOIL_R
    pluck_r_ua, pluck_r_fa, pluck_r_ha = _PLUCK_R
    hold_r_ua, hold_r_fa, hold_r_ha = _HOLD_R
    wind_r_ua, wind_r_fa, wind_r_ha = _WIND_R
    flick_r_ua, flick_r_fa, flick_r_ha = _FLICK_R
    relax_r_ua, relax_r_fa, relax_r_ha = _RELAX_R

    r_sh_elev = (
        2.0 * _smoothstep(f_reach, f_pluck, ef)
        + 2.4 * _smoothstep(f_pluck, f_hold_ready, ef)
    ) * (1.0 - _smoothstep(f_lower_start, f_lower_end, ef))

    r_hand_twist = 0.0

    if ef <= f_reach:
        r_settle = _smoothstep(f_punch + 38.0, f_reach, ef)
        r_base_ua = _lerp3(guard_r_ua, relax_r_ua, 0.35 * r_settle)
        r_base_fa = _lerp3(guard_r_fa, relax_r_fa, 0.35 * r_settle)
        r_base_ha = _lerp3(guard_r_ha, relax_r_ha, 0.35 * r_settle)
        r_ua = _lerp3(r_base_ua, recoil_r_ua, recoil_env)
        r_fa = _lerp3(r_base_fa, recoil_r_fa, recoil_env)
        r_ha = _lerp3(r_base_ha, recoil_r_ha, recoil_env)
        r_curl = 34.0 - 16.0 * recoil_env
        r_pinch = False
    elif ef <= f_pluck:
        u = _smoothstep(f_reach, f_pluck, ef)
        r_ua = _lerp3(_lerp3(guard_r_ua, relax_r_ua, 0.35), pluck_r_ua, u)
        r_fa = _lerp3(_lerp3(guard_r_fa, relax_r_fa, 0.35), pluck_r_fa, u)
        r_ha = _lerp3(_lerp3(guard_r_ha, relax_r_ha, 0.35), pluck_r_ha, u)
        if ef <= 1365.0:
            r_curl = _lerp(34.0, 18.0, _smoothstep(f_reach, 1365.0, ef))
            r_pinch = False
        elif ef <= 1388.0:
            r_curl = 18.0
            r_pinch = False
        else:
            r_curl = _lerp(18.0, 42.0, _smoothstep(1388.0, f_pluck, ef))
            r_pinch = ef >= 1392.0
    elif ef <= f_hold_ready:
        u = _smoothstep(f_pluck, f_hold_ready, ef)
        r_ua = _lerp3(pluck_r_ua, hold_r_ua, u)
        r_fa = _lerp3(pluck_r_fa, hold_r_fa, u)
        r_ha = _lerp3(pluck_r_ha, hold_r_ha, u)
        r_curl, r_pinch = 42.0, True
    elif ef <= f_hold_end:
        sway = 0.008 * math.sin((ef - f_hold_ready) * 0.09)
        r_ua = (hold_r_ua[0], hold_r_ua[1], hold_r_ua[2] + sway)
        r_fa = (hold_r_fa[0], hold_r_fa[1], hold_r_fa[2] + sway)
        r_ha = hold_r_ha
        r_curl, r_pinch = 42.0, True
    elif ef <= f_wind_start:
        sway_end = 0.008 * math.sin((f_hold_end - f_hold_ready) * 0.09)
        u = _smoothstep(f_hold_end, f_wind_start, ef)
        r_ua = (hold_r_ua[0], hold_r_ua[1], hold_r_ua[2] + sway_end * (1.0 - u))
        r_fa = (hold_r_fa[0], hold_r_fa[1], hold_r_fa[2] + sway_end * (1.0 - u))
        r_ha = hold_r_ha
        r_curl, r_pinch = 42.0, True
    elif ef < f_flick:
        u = _smoothstep(f_wind_start, f_flick, ef)
        r_ua = _lerp3(hold_r_ua, wind_r_ua, u)
        r_fa = _lerp3(hold_r_fa, wind_r_fa, u)
        r_ha = _lerp3(hold_r_ha, wind_r_ha, u)
        r_curl, r_pinch = 42.0, True
    elif ef <= f_flick_peak:
        u = _smoothstep(f_flick, f_flick_peak, ef)
        r_ua = _lerp3(wind_r_ua, flick_r_ua, u)
        r_fa = _lerp3(wind_r_fa, flick_r_fa, u)
        r_ha = _lerp3(wind_r_ha, flick_r_ha, u)
        r_curl = _lerp(42.0, 6.0, u)
        r_hand_twist = -22.0 * u
        r_pinch = False
    elif ef <= f_lower_start:
        u_ft = _smoothstep(f_flick_peak, f_lower_start, ef)
        r_ua = (flick_r_ua[0], flick_r_ua[1] + 0.02 * u_ft, flick_r_ua[2] - 0.03 * u_ft)
        r_fa = (flick_r_fa[0], flick_r_fa[1] + 0.03 * u_ft, flick_r_fa[2] - 0.06 * u_ft)
        r_ha = (flick_r_ha[0], flick_r_ha[1] + 0.02 * u_ft, flick_r_ha[2] - 0.08 * u_ft)
        r_curl = _lerp(6.0, 14.0, u_ft)
        r_hand_twist = _lerp(-22.0, -12.0, u_ft)
        r_pinch = False
    else:
        u = _smoothstep(f_lower_start, f_lower_end, ef)
        ft_ua = (flick_r_ua[0], flick_r_ua[1] + 0.02, flick_r_ua[2] - 0.03)
        ft_fa = (flick_r_fa[0], flick_r_fa[1] + 0.03, flick_r_fa[2] - 0.06)
        ft_ha = (flick_r_ha[0], flick_r_ha[1] + 0.02, flick_r_ha[2] - 0.08)
        r_ua = _lerp3(ft_ua, relax_r_ua, u)
        r_fa = _lerp3(ft_fa, relax_r_fa, u)
        r_ha = _lerp3(ft_ha, relax_r_ha, u)
        r_curl = _lerp(14.0, 28.0, u)
        r_hand_twist = _lerp(-12.0, 0.0, u)
        r_pinch = False

    return r_ua, r_fa, r_ha, r_curl, r_pinch, r_hand_twist, r_sh_elev
