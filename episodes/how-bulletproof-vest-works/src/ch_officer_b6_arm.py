"""
ch_officer_b6_arm.py — V7 Beat 6 Pluck, Swallow & Belly-Blast Right-Arm Solver
for `Target_Officer` (`how-bulletproof-vest-works`, 1590f / 26.5s).
"""
from __future__ import annotations

import vest_contract as C
from ch_rig_utils import _lerp, _lerp3, _smoothstep

# Character-space (fwd, anatomical_right, up) FK limb target vectors
_GUARD_R = ((-0.06, 0.36, -0.93), (0.54, 0.22, -0.81), (0.66, 0.14, -0.74))
_RECOIL_R = ((-0.22, 0.48, -0.85), (0.50, 0.26, -0.83), (0.62, 0.16, -0.77))
_PLUCK_R = ((0.24, 0.26, -0.94), (0.44, -0.76, 0.48), (0.10, -0.88, 0.26))
_INSPECT_R = ((0.50, 0.14, -0.85), (0.64, -0.34, 0.69), (0.52, -0.44, 0.73))
_MOUTH_R = ((0.68, 0.18, -0.28), (-0.30, -0.62, 0.72), (-0.34, -0.66, 0.67))
_MOUTH_DROP_R = ((0.69, 0.17, -0.27), (-0.31, -0.63, 0.71), (-0.30, -0.68, 0.67))
_BLAST_FLINCH_R = ((0.08, 0.44, -0.89), (0.48, 0.36, -0.80), (0.58, 0.32, -0.75))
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
    Solve V7.2 Beat 6 (`f=1207..1590`) right-arm FK vectors, finger curl, pinch flag,
    wrist twist, and right shoulder elevation:
      - `1207..1288`: Heavy chest punch recoil (`EV["defender_punch"]=1218`) & settle.
      - `1288..1336`: Reach to torn vest crater, pinch grab (`EV["slug_pluck"]=1336`).
      - `1336..1362`: Pull flattened copper slug cleanly off vest & glance curiously.
      - `1362..1386`: Raise hand straight up to mouth height (`z~1.57`, 2cm in front of lips).
      - `1386..1404`: Hold at lips (`1386..1393`), release pinch (`f=1394`) as slug drops in (`1404`).
      - `1404..1432`: Smoothly lower right arm down to relaxed side (`_RELAX_R`).
      - `1432..1472`: Brief startled comic flinch wide on `EV["belly_blast"]=1434`, then settle relaxed.
    """
    f_punch = float(C.EV["defender_punch"])     # 1218.0
    f_reach = float(C.EV["slug_reach_start"])   # 1288.0
    f_pluck = float(C.EV["slug_pluck"])         # 1336.0
    f_inspect = float(C.EV["slug_inspect_peak"])  # 1362.0
    f_mouth = float(C.EV["slug_mouth"])         # 1386.0
    f_swallow = float(C.EV["slug_swallow"])     # 1404.0
    f_blast = float(C.EV["belly_blast"])        # 1434.0

    f_lower_end = f_blast - 2.0                 # 1432.0
    f_blast_peak = f_blast + 8.0                # 1442.0
    f_blast_end = f_blast + 38.0                # 1472.0

    guard_r_ua, guard_r_fa, guard_r_ha = _GUARD_R
    recoil_r_ua, recoil_r_fa, recoil_r_ha = _RECOIL_R
    pluck_r_ua, pluck_r_fa, pluck_r_ha = _PLUCK_R
    insp_r_ua, insp_r_fa, insp_r_ha = _INSPECT_R
    mouth_r_ua, mouth_r_fa, mouth_r_ha = _MOUTH_R
    drop_r_ua, drop_r_fa, drop_r_ha = _MOUTH_DROP_R
    flinch_r_ua, flinch_r_fa, flinch_r_ha = _BLAST_FLINCH_R
    relax_r_ua, relax_r_fa, relax_r_ha = _RELAX_R

    # Natural shoulder elevation during chest reach -> inspect -> mouth feed, relaxing by 1432
    r_sh_elev = (
        1.8 * _smoothstep(f_reach, f_pluck, ef)
        + 2.2 * _smoothstep(f_pluck, f_inspect, ef)
        + 4.2 * _smoothstep(f_inspect, f_mouth, ef)
    ) * (1.0 - _smoothstep(f_swallow, f_lower_end, ef))

    r_hand_twist = 0.0

    if ef <= f_reach:
        r_settle = _smoothstep(f_punch + 34.0, f_reach, ef)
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
        start_ua = _lerp3(guard_r_ua, relax_r_ua, 0.35)
        start_fa = _lerp3(guard_r_fa, relax_r_fa, 0.35)
        start_ha = _lerp3(guard_r_ha, relax_r_ha, 0.35)
        r_ua = _lerp3(start_ua, pluck_r_ua, u)
        r_fa = _lerp3(start_fa, pluck_r_fa, u)
        r_ha = _lerp3(start_ha, pluck_r_ha, u)
        f_open_mid = f_reach + 18.0   # 1306
        f_close_st = f_pluck - 10.0   # 1326
        if ef <= f_open_mid:
            r_curl = _lerp(34.0, 16.0, _smoothstep(f_reach, f_open_mid, ef))
            r_pinch = False
        elif ef <= f_close_st:
            r_curl = 16.0
            r_pinch = False
        else:
            r_curl = _lerp(16.0, 42.0, _smoothstep(f_close_st, f_pluck, ef))
            r_pinch = ef >= (f_pluck - 5.0)

    elif ef <= f_inspect:
        u = _smoothstep(f_pluck, f_inspect, ef)
        r_ua = _lerp3(pluck_r_ua, insp_r_ua, u)
        r_fa = _lerp3(pluck_r_fa, insp_r_fa, u)
        r_ha = _lerp3(pluck_r_ha, insp_r_ha, u)
        r_curl = 42.0
        r_pinch = True
        r_hand_twist = _lerp(0.0, 10.0, u)

    elif ef <= f_mouth:
        u = _smoothstep(f_inspect, f_mouth, ef)
        r_ua = _lerp3(insp_r_ua, mouth_r_ua, u)
        r_fa = _lerp3(insp_r_fa, mouth_r_fa, u)
        r_ha = _lerp3(insp_r_ha, mouth_r_ha, u)
        r_curl = 42.0
        r_pinch = True
        r_hand_twist = _lerp(10.0, 26.0, u)

    elif ef <= f_swallow:
        # Hold right at open lips while releasing pinch at f=1394 so slug drops into mouth
        u_drop = _smoothstep(f_mouth, f_swallow, ef)
        u_open = _smoothstep(f_mouth + 6.0, f_swallow, ef)
        r_ua = _lerp3(mouth_r_ua, drop_r_ua, u_drop)
        r_fa = _lerp3(mouth_r_fa, drop_r_fa, u_drop)
        r_ha = _lerp3(mouth_r_ha, drop_r_ha, u_drop)
        r_curl = _lerp(42.0, 14.0, u_open)
        r_pinch = ef < 1394.0
        r_hand_twist = _lerp(26.0, 18.0, u_drop)

    elif ef <= f_lower_end:
        u = _smoothstep(f_swallow, f_lower_end, ef)
        r_ua = _lerp3(drop_r_ua, relax_r_ua, u)
        r_fa = _lerp3(drop_r_fa, relax_r_fa, u)
        r_ha = _lerp3(drop_r_ha, relax_r_ha, u)
        r_curl = _lerp(14.0, 28.0, u)
        r_pinch = False
        r_hand_twist = _lerp(18.0, 0.0, u)

    elif ef <= f_blast_end:
        # Brief startled comic flinch wide on internal belly blast (f=1434), then settle relaxed
        u_in = _smoothstep(f_lower_end, f_blast_peak, ef)
        u_out = 1.0 - _smoothstep(f_blast_peak + 4.0, f_blast_end, ef)
        flinch_w = u_in * u_out
        r_ua = _lerp3(relax_r_ua, flinch_r_ua, flinch_w)
        r_fa = _lerp3(relax_r_fa, flinch_r_fa, flinch_w)
        r_ha = _lerp3(relax_r_ha, flinch_r_ha, flinch_w)
        r_curl = _lerp(28.0, 10.0, flinch_w)
        r_pinch = False
        r_hand_twist = -10.0 * flinch_w

    else:
        r_ua, r_fa, r_ha = relax_r_ua, relax_r_fa, relax_r_ha
        r_curl = 28.0
        r_pinch = False
        r_hand_twist = 0.0

    return r_ua, r_fa, r_ha, r_curl, r_pinch, r_hand_twist, r_sh_elev
