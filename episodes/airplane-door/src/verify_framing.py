"""
verify_framing.py — Pure-Python V14 6-Beat Framing, Headroom, Physics & Plaque-Discipline Auditor
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Runs without Blender (`bpy`) and validates:
  1. Beat 1A Frame-1 Mute Test (`f=1, 45`): crimson handle + oval porthole in 9:16 NDC, lens >= 65mm, f/ <= 2.2
  2. Beat 1B Wide Cabin Tension (`f=140`): passenger eyes, full hair headroom (`ndc_y <= +0.88`), handle above subtitles (`ndc_y >= -0.50`)
  3. Beat 1C Close-Up Face & Handle (`f=240`): handle + eyes framed at f/ <= 2.4, trembling handle (`2° < rot <= 22°`), locked door (`< 0.005m`)
  4. Beat 2 Wedge Plug Door X-Ray (`f=390, 520`): door center framed, `fuselage_xray >= 0.85`, `fstop >= 7.1` for Plaque #1
  5. Beat 3 5-SUV Scale Reveal (`f=760, 840`): door + all 5 SUVs in 9:16 NDC, `pressure_diff_psi >= 8.0`, all 5 SUVs visible (`>= 0.95`), `fstop >= 7.1`
  6. Beat 4 2023 Twist Descent (`f=990, 1130`): altitude drop `35,000 -> 700 ft`, SUVs dissolving, sunset blend `> 0.6`, shallow DOF `f/ <= 2.8`, plaque-free
  7. Beat 5 Climax 700-ft Door Pop (`f=1275, 1340, 1460`): low pressure `<= 0.2 PSI` + Plaque #3 `f/ >= 7.1`, 0.08x slow-mo unseal (`handle=180°`, inward/swing active, `f/ <= 2.4`, plaque-free), full 80°+ hurricane open + passenger & door framed
  8. Beat 6 Safe Landing Showcase (`f=1640`): `fuselage_xray == 0.0`, open door framed cleanly, plaque-free
  9. V14 Action-First Plaque Discipline: zero labels overlapping Beat 1 (`1..300`), Beat 4 (`901..1200`), Beat 5B (`1285..1530`), or Beat 6 (`1531..1800`)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import airplane_contract as C  # noqa: E402
from cinema_camera import camera_state_at, project_ndc  # noqa: E402

DOOR_CENTER_CLOSED: tuple[float, float, float] = (
    C.DOOR_X_CLOSED,
    C.DOOR_Y_CENTER,
    C.DOOR_Z_CENTER,
)


def _ndc_at(frame: int, world_pt: tuple[float, float, float]) -> tuple[float, float, float]:
    st = camera_state_at(float(frame), include_motion_fx=False)
    return project_ndc(world_pt, st["cam_pos"], st["tgt_pos"], st["lens_mm"])


def _door_center_world_at(frame: int) -> tuple[float, float, float]:
    """Compute exact world-space center of the plug door panel (including inward pull + outward hinge swing)."""
    inw = C.door_inward_m_at(float(frame))
    gx = C.DOOR_X_CLOSED + inw
    gy = C.DOOR_Y_CENTER
    gz = C.DOOR_Z_CENTER
    swing_rad = math.radians(C.door_swing_deg_at(float(frame)))
    if abs(swing_rad) > 1e-5:
        hx, hy, _hz = C.DOOR_HINGE_WORLD
        dx = gx - hx
        dy = gy - hy
        ca, sa = math.cos(-swing_rad), math.sin(-swing_rad)
        gx = hx + dx * ca - dy * sa
        gy = hy + dx * sa + dy * ca
    return (gx, gy, gz)


def _labels_overlapping(start_f: int, end_f: int) -> list[str]:
    return [
        lid
        for lid, _txt, (l0, l1) in C.LABELS
        if l0 <= end_f and l1 >= start_f
    ]


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── 1. Beat 1A: Frame-1 Mute Test (`f=1, 45`) ──
    for f in (1, 45):
        st = camera_state_at(float(f), include_motion_fx=False)
        hx, hy, hd = _ndc_at(f, C.handle_grip_world_at(float(f)))
        px, py, pd = _ndc_at(f, C.PORTHOLE_CENTER_CLOSED)
        add(
            f"Beat1A_f{f}_HandleHeroNDC",
            hd > 0.25 and abs(hx) <= 0.65 and -0.45 <= hy <= 0.72,
            f"handle_ndc=({hx:+.3f}, {hy:+.3f}), depth={hd:.2f}m",
        )
        add(
            f"Beat1A_f{f}_PortholeHeroNDC",
            pd > 0.25 and abs(px) <= 0.65 and -0.45 <= py <= 0.72,
            f"porthole_ndc=({px:+.3f}, {py:+.3f}), depth={pd:.2f}m",
        )
        add(
            f"Beat1A_f{f}_MacroShallowDOF",
            st["lens_mm"] >= 65.0 and st["fstop"] <= 2.2,
            f"lens={st['lens_mm']:.1f}mm (>=65), f/{st['fstop']:.1f} (<=2.2)",
        )

    # ── 2. Beat 1B: Wide Cabin Tension (`f=140`) ──
    f1b = 140
    ex, ey, ed = _ndc_at(f1b, C.ACTOR_EYES_WORLD)
    cx, cy, cd = _ndc_at(f1b, C.ACTOR_CROWN_WORLD)
    hx, hy, hd = _ndc_at(f1b, C.handle_grip_world_at(float(f1b)))
    add(
        "Beat1B_f140_EyesFramed",
        ed > 0.5 and abs(ex) <= 0.85 and -0.50 <= ey <= 0.78,
        f"eyes_ndc=({ex:+.3f}, {ey:+.3f}), depth={ed:.2f}m",
    )
    add(
        "Beat1B_f140_FullHairHeadroom",
        cd > 0.5 and abs(cx) <= 0.88 and -0.50 <= cy <= 0.88,
        f"crown_ndc=({cx:+.3f}, {cy:+.3f}) (y <= +0.88 zero scalp chop)",
    )
    add(
        "Beat1B_f140_HandleAboveSubtitles",
        hd > 0.5 and abs(hx) <= 0.85 and -0.50 <= hy <= 0.72,
        f"handle_ndc=({hx:+.3f}, {hy:+.3f}) (y >= -0.50 above subtitles)",
    )

    # ── 3. Beat 1C: Close-Up Face & Handle (`f=240`) ──
    f1c = 240
    st1c = camera_state_at(float(f1c), include_motion_fx=False)
    ex1c, ey1c, ed1c = _ndc_at(f1c, C.ACTOR_EYES_WORLD)
    hx1c, hy1c, hd1c = _ndc_at(f1c, C.handle_grip_world_at(float(f1c)))
    hrot1c = C.handle_rot_deg_at(float(f1c))
    inw1c = C.door_inward_m_at(float(f1c))
    add(
        "Beat1C_f240_FaceAndHandleNDC",
        (
            ed1c > 0.4 and abs(ex1c) <= 0.85 and -0.50 <= ey1c <= 0.80
            and hd1c > 0.4 and abs(hx1c) <= 0.85 and -0.50 <= hy1c <= 0.75
        ),
        f"eyes_ndc=({ex1c:+.3f}, {ey1c:+.3f}), handle_ndc=({hx1c:+.3f}, {hy1c:+.3f})",
    )
    add(
        "Beat1C_f240_ShallowDOF",
        st1c["fstop"] <= 2.4,
        f"lens={st1c['lens_mm']:.1f}mm, f/{st1c['fstop']:.1f} (<=2.4)",
    )
    add(
        "Beat1C_f240_HandleTrembleLockedDoor",
        (2.0 < hrot1c <= 22.0) and (inw1c < 0.005),
        f"handle_rot={hrot1c:.2f}deg (2..22), door_inward={inw1c:.4f}m (<0.005m)",
    )

    # ── 4. Beat 2: Wedge Plug Door X-Ray (`f=390, 520`) ──
    for f in (390, 520):
        st = camera_state_at(float(f), include_motion_fx=False)
        dx, dy, dd = _ndc_at(f, DOOR_CENTER_CLOSED)
        xr = C.fuselage_xray_at(float(f))
        add(
            f"Beat2_f{f}_DoorXRayFramed",
            dd > 0.5 and abs(dx) <= 0.50 and -0.45 <= dy <= 0.55 and xr >= 0.85,
            f"door_ndc=({dx:+.3f}, {dy:+.3f}), depth={dd:.2f}m, xray={xr:.2f}",
        )
        add(
            f"Beat2_f{f}_Plaque1CrispDOF",
            st["fstop"] >= 7.1,
            f"lens={st['lens_mm']:.1f}mm, f/{st['fstop']:.1f} (>=7.1 for Plaque #1)",
        )

    # ── 5. Beat 3: 5-SUV Scale Reveal (`f=760, 840`) ──
    for f in (760, 840):
        st = camera_state_at(float(f), include_motion_fx=False)
        dx, dy, dd = _ndc_at(f, DOOR_CENTER_CLOSED)
        psi = C.pressure_diff_psi_at(float(f))
        suv_ndcs = []
        suv_vis_list = []
        all_suvs_framed = True
        for idx, (sx, sy, sz, _lf) in enumerate(C.SUV_FORMATIONS):
            ux, uy, ud = _ndc_at(f, (sx, sy, sz))
            vis = C.suv_visibility_at(float(f), idx)
            suv_ndcs.append(f"#{idx + 1}({ux:+.2f},{uy:+.2f})")
            suv_vis_list.append(vis)
            if not (ud > 0.5 and abs(ux) <= 0.92 and -0.52 <= uy <= 0.88):
                all_suvs_framed = False
        door_ok = dd > 0.5 and abs(dx) <= 0.92 and -0.52 <= dy <= 0.88
        add(
            f"Beat3_f{f}_DoorAnd5SUVsNDC",
            door_ok and all_suvs_framed,
            f"door=({dx:+.2f},{dy:+.2f}) | " + " ".join(suv_ndcs),
        )
        add(
            f"Beat3_f{f}_PressureAndVisibility",
            psi >= 8.0 and all(v >= 0.95 for v in suv_vis_list) and st["fstop"] >= 7.1,
            f"psi={psi:.2f} (>=8.0), min_suv_vis={min(suv_vis_list):.2f} (>=0.95), f/{st['fstop']:.1f} (>=7.1)",
        )

    # ── 6. Beat 4: 2023 Twist Descent (`f=990, 1130`) ──
    alt_990 = C.altitude_ft_at(990.0)
    alt_1130 = C.altitude_ft_at(1130.0)
    suv_max_990 = max(C.suv_visibility_at(990.0, i) for i in range(len(C.SUV_FORMATIONS)))
    suv_min_990 = min(C.suv_visibility_at(990.0, i) for i in range(len(C.SUV_FORMATIONS)))
    suv_max_1130 = max(C.suv_visibility_at(1130.0, i) for i in range(len(C.SUV_FORMATIONS)))
    sunset_1130 = C.sky_sunset_blend_at(1130.0)
    st4a = camera_state_at(990.0, include_motion_fx=False)
    st4b = camera_state_at(1130.0, include_motion_fx=False)
    b4_overlaps = _labels_overlapping(*C.BEATS["beat4"])
    add(
        "Beat4_DescentAndSUVDissolve",
        (
            700.0 < alt_1130 < alt_990 < 35000.0
            and suv_min_990 < 0.95
            and suv_max_1130 == 0.0
            and sunset_1130 > 0.6
        ),
        (
            f"alt_990={alt_990:.0f}ft -> alt_1130={alt_1130:.0f}ft, "
            f"suv_990=[{suv_min_990:.2f}..{suv_max_990:.2f}], suv_1130={suv_max_1130:.2f}, "
            f"sunset_1130={sunset_1130:.2f} (>0.6)"
        ),
    )
    add(
        "Beat4_ShallowDOF_PlaqueFree",
        st4a["fstop"] <= 2.8 and st4b["fstop"] <= 2.8 and len(b4_overlaps) == 0,
        f"f990=f/{st4a['fstop']:.1f}, f1130=f/{st4b['fstop']:.1f} (<=2.8), overlaps={b4_overlaps}",
    )

    # ── 7. Beat 5: Climax 700-ft Door Pop (`f=1275, 1340, 1460`) ──
    # 7A: f=1275 (Plaque #3 window)
    st5a = camera_state_at(1275.0, include_motion_fx=False)
    psi_1275 = C.pressure_diff_psi_at(1275.0)
    hx5a, hy5a, hd5a = _ndc_at(1275, C.handle_grip_world_at(1275.0))
    add(
        "Beat5A_f1275_LowPressureAndPlaque3DOF",
        psi_1275 <= 0.2 and st5a["fstop"] >= 7.1 and hd5a > 0.4 and abs(hx5a) <= 0.70 and -0.50 <= hy5a <= 0.70,
        f"psi={psi_1275:.2f} (<=0.2), f/{st5a['fstop']:.1f} (>=7.1), handle_ndc=({hx5a:+.3f}, {hy5a:+.3f})",
    )

    # 7B: f=1340 (0.08x slow-mo unseal, plaque-free)
    st5b = camera_state_at(1340.0, include_motion_fx=False)
    hrot_1340 = C.handle_rot_deg_at(1340.0)
    inw_1340 = C.door_inward_m_at(1340.0)
    swing_1340 = C.door_swing_deg_at(1340.0)
    dx5b, dy5b, dd5b = _ndc_at(1340, _door_center_world_at(1340))
    b5b_overlaps = _labels_overlapping(1285, 1530)
    add(
        "Beat5B_f1340_SlowMoUnsealPhysics",
        (
            abs(hrot_1340 - 180.0) <= 1e-4
            and (inw_1340 > 0.05 or swing_1340 > 10.0)
            and st5b["fstop"] <= 2.4
            and len(b5b_overlaps) == 0
        ),
        (
            f"handle_rot={hrot_1340:.1f}deg, inward={inw_1340:.3f}m, swing={swing_1340:.1f}deg, "
            f"f/{st5b['fstop']:.1f} (<=2.4), overlaps={b5b_overlaps}"
        ),
    )
    add(
        "Beat5B_f1340_UnsealDoorNDC",
        dd5b > 0.5 and abs(dx5b) <= 0.75 and -0.50 <= dy5b <= 0.75,
        f"door_ndc=({dx5b:+.3f}, {dy5b:+.3f}), depth={dd5b:.2f}m",
    )

    # 7C: f=1460 (170-mph hurricane full open + passenger bracing)
    swing_1460 = C.door_swing_deg_at(1460.0)
    wind_1460 = C.windstorm_intensity_at(1460.0)
    dx5c, dy5c, dd5c = _ndc_at(1460, _door_center_world_at(1460))
    owx5c, owy5c, owd5c = _ndc_at(1460, DOOR_CENTER_CLOSED)
    px5c, py5c, pd5c = _ndc_at(1460, C.ACTOR_CHEST_WORLD)
    ex5c, ey5c, ed5c = _ndc_at(1460, C.ACTOR_EYES_WORLD)
    add(
        "Beat5C_f1460_HurricaneOpenPhysics",
        swing_1460 >= 80.0 and wind_1460 >= 0.95,
        f"door_swing={swing_1460:.1f}deg (>=80), windstorm={wind_1460:.2f} (>=0.95)",
    )
    add(
        "Beat5C_f1460_DoorAndPassengerNDC",
        (
            dd5c > 0.5 and abs(dx5c) <= 0.90 and -0.52 <= dy5c <= 0.80
            and owd5c > 0.5 and abs(owx5c) <= 0.85 and -0.52 <= owy5c <= 0.80
            and pd5c > 0.5 and abs(px5c) <= 0.85 and -0.50 <= py5c <= 0.80
            and ed5c > 0.5 and abs(ex5c) <= 0.85 and -0.50 <= ey5c <= 0.85
        ),
        (
            f"open_door=({dx5c:+.3f},{dy5c:+.3f}), doorway=({owx5c:+.3f},{owy5c:+.3f}), "
            f"chest=({px5c:+.3f},{py5c:+.3f}), eyes=({ex5c:+.3f},{ey5c:+.3f})"
        ),
    )

    # ── 8. Beat 6: Safe Landing Showcase (`f=1640`) ──
    f6 = 1640
    xr6 = C.fuselage_xray_at(float(f6))
    dx6, dy6, dd6 = _ndc_at(f6, _door_center_world_at(f6))
    owx6, owy6, owd6 = _ndc_at(f6, DOOR_CENTER_CLOSED)
    b6_overlaps = _labels_overlapping(*C.BEATS["beat6"])
    add(
        "Beat6_f1640_ShowcaseOpenDoorClean",
        (
            xr6 == 0.0
            and dd6 > 0.5 and abs(dx6) <= 0.90 and -0.52 <= dy6 <= 0.80
            and owd6 > 0.5 and abs(owx6) <= 0.85 and -0.52 <= owy6 <= 0.80
            and len(b6_overlaps) == 0
        ),
        (
            f"xray={xr6:.2f} (==0.0), open_door=({dx6:+.3f},{dy6:+.3f}), "
            f"doorway=({owx6:+.3f},{owy6:+.3f}), overlaps={b6_overlaps}"
        ),
    )

    # ── 9. V14 Action-First Plaque Discipline ──
    forbidden_windows = (
        ("Beat1", 1, 300),
        ("Beat4", 901, 1200),
        ("Beat5B", 1285, 1530),
        ("Beat6", 1531, 1800),
    )
    plaque_violations: list[str] = []
    for win_name, w0, w1 in forbidden_windows:
        for lid in _labels_overlapping(w0, w1):
            plaque_violations.append(f"{lid}@{win_name}")
    add(
        "V14_ActionBeatsPlaqueFree",
        len(plaque_violations) == 0 and len(C.LABELS) == 3,
        f"labels={len(C.LABELS)}, forbidden_overlaps={plaque_violations}",
    )

    # ── Continuity Check: Exact 60fps / 1800 Frames ──
    add(
        "Timeline_60fps_1800Frames",
        (
            C.FPS == 60
            and C.TOTAL_FRAMES == 1800
            and C.BEATS["beat1"][0] == 1
            and C.BEATS["beat6"][1] == 1800
        ),
        f"FPS={C.FPS}, TOTAL_FRAMES={C.TOTAL_FRAMES}",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    lines = [f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks]
    return passed, total, lines


def main() -> int:
    passed, total, lines = run_all_checks()
    print(f"[Framing Audit] Episode #17 ({C.EPISODE_SLUG}): {passed}/{total} PASSED")
    for ln in lines:
        print(ln)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
