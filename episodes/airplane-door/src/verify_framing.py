"""
verify_framing.py — Pure-Python V14 6-Beat Framing, Ray-Visibility & Physics Auditor (V3)
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps / 30 fps draft).

Validates zero-bpy:
  - Beat 1A Frame-1 Mute Test (crimson handle macro + porthole, f/1.9)
  - Beat 1B & 1C front-3/4 passenger face + full feathered hair headroom + handle
  - Beat 2 Wedge Plug Door X-Ray cutaway + f/8.0 crisp plaque depth
  - Beat 3 ALL 3 Cybertrucks (full bounding corners strictly inside 9:16 NDC, zero left-edge clip!) + f/8.0
  - Beat 4 2023 twist descent + Cybertruck shatter + sunset transition (100% plaque-free)
  - Beat 5A 700 ft 0.1 PSI + f/8.0 plaque -> Beat 5B door pop -> Beat 5C Hero Panic Close-Up -> Beat 5D ray-verified unobstructed open doorway!
  - Beat 6 Safe landing showcase + surviving Hero Passenger clearly visible + 100% plaque-free!
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import airplane_contract as C  # noqa: E402
from cinema_camera import camera_state_at, project_ndc  # noqa: E402


def _ndc_at(frame: int, world_pt: tuple[float, float, float]) -> tuple[float, float, float]:
    st = camera_state_at(float(frame), include_motion_fx=False)
    return project_ndc(world_pt, st["cam_pos"], st["tgt_pos"], st["lens_mm"])


def _ray_y_at_x(cam_pos: tuple[float, float, float], pt: tuple[float, float, float], x_plane: float) -> float:
    dx = pt[0] - cam_pos[0]
    t = (x_plane - cam_pos[0]) / (dx if abs(dx) > 1e-6 else 1e-6)
    return cam_pos[1] + t * (pt[1] - cam_pos[1])


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── Beat 1A: Frame-1 Mute Test ──
    for f in (1, 45):
        st = camera_state_at(float(f), include_motion_fx=False)
        hx, hy, hd = _ndc_at(f, C.handle_grip_world_at(f))
        px, py, pd = _ndc_at(f, C.PORTHOLE_CENTER_CLOSED)
        add(f"Beat1A_f{f}_HandleHeroNDC", hd > 0.25 and abs(hx) <= 0.65 and -0.48 <= hy <= 0.50, f"handle=({hx:+.3f},{hy:+.3f}) d={hd:.2f}m")
        add(f"Beat1A_f{f}_PortholeNDC", pd > 0.25 and abs(px) <= 0.65 and -0.25 <= py <= 0.72, f"porthole=({px:+.3f},{py:+.3f}) d={pd:.2f}m")
        add(f"Beat1A_f{f}_MacroDOF", st["lens_mm"] >= 65.0 and st["fstop"] <= 2.2, f"lens={st['lens_mm']:.1f}mm f/{st['fstop']:.1f}")

    # ── Beat 1B & 1C: Front-3/4 Straining Face + Hair Headroom + Handle ──
    ex, ey, ed = _ndc_at(140, C.ACTOR_EYES_WORLD)
    cx, cy, cd = _ndc_at(140, C.ACTOR_CROWN_WORLD)
    hx, hy, hd = _ndc_at(140, C.handle_grip_world_at(140))
    add("Beat1B_f140_EyesAndHeadroom", ed > 0.5 and abs(ex) <= 0.65 and -0.10 <= ey <= 0.65 and cy <= 0.88, f"eyes=({ex:+.3f},{ey:+.3f}) crown_y={cy:+.3f}")
    add("Beat1B_f140_HandleClearOfSubs", hd > 0.5 and abs(hx) <= 0.80 and hy >= -0.50, f"handle=({hx:+.3f},{hy:+.3f})")

    st1c = camera_state_at(240.0, include_motion_fx=False)
    ex1c, ey1c, _ = _ndc_at(240, C.ACTOR_EYES_WORLD)
    hx1c, hy1c, _ = _ndc_at(240, C.handle_grip_world_at(240))
    hrot = C.handle_rot_deg_at(240)
    inw = C.door_inward_m_at(240)
    add("Beat1C_f240_CloseUpAndLockedPhysics", abs(ex1c) <= 0.85 and abs(hx1c) <= 0.88 and st1c["fstop"] <= 2.4 and 2.0 < hrot <= 22.0 and inw < 0.005,
        f"eyes=({ex1c:+.2f},{ey1c:+.2f}) handle=({hx1c:+.2f},{hy1c:+.2f}) rot={hrot:.1f}deg inw={inw:.4f}m")

    # ── Beat 2: Wedge Plug Door X-Ray + f/8.0 Plaque Depth ──
    for f in (390, 520):
        st = camera_state_at(float(f), include_motion_fx=False)
        dx, dy, dd = _ndc_at(f, (C.DOOR_X_CLOSED, C.DOOR_Y_CENTER, C.DOOR_Z_CENTER))
        xr = C.fuselage_xray_at(f)
        add(f"Beat2_f{f}_DoorXRayAndF8", dd > 0.5 and abs(dx) <= 0.45 and abs(dy) <= 0.45 and xr >= 0.85 and st["fstop"] >= 7.5,
            f"door=({dx:+.3f},{dy:+.3f}) xray={xr:.2f} f/{st['fstop']:.1f}")

    # ── Beat 3: ALL 3 CYBERTRUCKS + Full Bounding Corners Strictly Inside 9:16 NDC ──
    for f in (760, 840):
        st = camera_state_at(float(f), include_motion_fx=False)
        dx, dy, dd = _ndc_at(f, (C.DOOR_X_CLOSED, C.DOOR_Y_CENTER, C.DOOR_Z_CENTER))
        max_abs_x = 0.0
        min_vis = 1.0
        all_in = True
        for idx, (tx, ty, tz, _lf) in enumerate(C.CYBERTRUCK_FORMATIONS):
            min_vis = min(min_vis, C.truck_visibility_at(f, idx))
            for sx in (-1.20, +1.20):
                for sy in (-0.48, +0.48):
                    for sz in (-0.40, +0.40):
                        cx_n, cy_n, cd_n = _ndc_at(f, (tx + sx, ty + sy, tz + sz))
                        max_abs_x = max(max_abs_x, abs(cx_n))
                        if cd_n <= 0.5 or abs(cx_n) > 0.86 or cy_n < -0.52 or cy_n > 0.72:
                            all_in = False
        add(f"Beat3_f{f}_ThreeCybertrucksZeroClip",
            all_in and dd > 0.5 and abs(dx) <= 0.65 and C.pressure_diff_psi_at(f) >= 8.0 and min_vis >= 0.95 and st["fstop"] >= 7.5,
            f"max|corner_x|={max_abs_x:.3f} (<=0.86) door=({dx:+.2f},{dy:+.2f}) min_vis={min_vis:.2f} f/{st['fstop']:.1f}")

    # ── Beat 4: 2023 Twist Descent & Cybertruck Shatter ──
    alt_a, alt_b = C.altitude_ft_at(990), C.altitude_ft_at(1130)
    sun_b = C.sky_sunset_blend_at(1130)
    st4 = camera_state_at(1130.0, include_motion_fx=False)
    add("Beat4_DescentAndSunsetTransition", alt_a > alt_b and alt_b < 8000.0 and sun_b > 0.60 and st4["fstop"] <= 2.8,
        f"alt={alt_a:.0f}->{alt_b:.0f}ft sunset={sun_b:.2f} f/{st4['fstop']:.1f}")

    # ── Beat 5A/5B/5C/5D: 700ft Unlock -> Blast -> Hero Panic Close-Up -> Unobstructed Exterior Doorway! ──
    st5a = camera_state_at(1275.0, include_motion_fx=False)
    add("Beat5A_f1275_ZeroPsiAndF8", C.pressure_diff_psi_at(1275) <= 0.2 and st5a["fstop"] >= 7.5,
        f"psi={C.pressure_diff_psi_at(1275):.2f} f/{st5a['fstop']:.1f}")

    st5b = camera_state_at(1340.0, include_motion_fx=False)
    add("Beat5B_f1340_ClimaxDoorPop", C.handle_rot_deg_at(1340) == 180.0 and C.door_swing_deg_at(1340) > 8.0 and st5b["fstop"] <= 2.4,
        f"rot={C.handle_rot_deg_at(1340):.0f}deg swing={C.door_swing_deg_at(1340):.1f}deg f/{st5b['fstop']:.1f}")

    # Shot 5C: Hero Passenger Extreme Panic Close-Up (`f=1420`)
    st5c = camera_state_at(1420.0, include_motion_fx=False)
    ex5c, ey5c, ed5c = _ndc_at(1420, C.actor_eyes_world_at(1420))
    add("Beat5C_f1420_HeroPanicCloseUp", ed5c > 0.4 and abs(ex5c) <= 0.25 and abs(ey5c) <= 0.25 and st5c["fstop"] <= 2.2,
        f"panic_eyes=({ex5c:+.3f},{ey5c:+.3f}) d={ed5c:.2f}m lens={st5c['lens_mm']:.1f}mm f/{st5c['fstop']:.1f}")

    # Shot 5D: Ray-Verified Unobstructed Exterior Looking Straight At Hero Passenger Inside Open Doorway!
    st5d = camera_state_at(1510.0, include_motion_fx=False)
    hero_eye_5d = C.actor_eyes_world_at(1510)
    hx5d, hy5d, hd5d = _ndc_at(1510, hero_eye_5d)
    y_cut = _ray_y_at_x(st5d["cam_pos"], hero_eye_5d, -1.94)
    add("Beat5D_f1510_RayVerifiedNonEmptyDoorway",
        hd5d > 0.5 and abs(hx5d) <= 0.45 and -0.25 <= hy5d <= 0.55 and (-0.415 <= y_cut <= 0.415) and C.door_swing_deg_at(1510) >= 80.0,
        f"hero_ndc=({hx5d:+.3f},{hy5d:+.3f}) ray_y_at_skin={y_cut:+.3f} (doorway -0.415..+0.415) swing={C.door_swing_deg_at(1510):.1f}deg")

    # ── Beat 6: Safe Landing Showcase (Unobstructed Survivor + Zero X-Ray + Plaque-Free) ──
    st6 = camera_state_at(1640.0, include_motion_fx=False)
    hero_eye_6 = C.actor_eyes_world_at(1640)
    hx6, hy6, hd6 = _ndc_at(1640, hero_eye_6)
    y_cut6 = _ray_y_at_x(st6["cam_pos"], hero_eye_6, -1.94)
    add("Beat6_f1640_ShowcaseSurvivorVisible",
        C.fuselage_xray_at(1640) == 0.0 and hd6 > 0.5 and abs(hx6) <= 0.55 and (-0.415 <= y_cut6 <= 0.415),
        f"hero_ndc=({hx6:+.3f},{hy6:+.3f}) ray_y={y_cut6:+.3f} xray={C.fuselage_xray_at(1640):.2f}")

    # ── V14 Action-First Plaque Discipline ──
    forbidden = [C.BEATS["beat1"], C.BEATS["beat4"], (1285, 1530), C.BEATS["beat6"]]
    viol = [lid for lid, _t, (a, b) in C.LABELS if any(a <= e and b >= s for s, e in forbidden)]
    add("V14_ActionBeatsPlaqueFree", len(viol) == 0 and len(C.LABELS) == 3, f"labels={len(C.LABELS)} overlaps={viol}")

    passed = sum(1 for _n, ok, _d in checks if ok)
    lines = [f"[{'PASS' if ok else 'FAIL'}] {n}: {d}" for n, ok, d in checks]
    return passed, len(checks), lines


def main() -> int:
    passed, total, lines = run_all_checks()
    for ln in lines:
        print(ln)
    print(f"\nSUMMARY: {passed}/{total} checks PASSED ({100.0 * passed / max(1, total):.1f}%)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
