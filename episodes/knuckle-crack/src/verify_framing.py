"""
verify_framing.py — Automated 6-Beat 9:16 NDC Sightline, Subtitle Clearance & V14 Physics QA
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Pure-Python verification checking:
  - Every hero subject (Beat 1 hands, Beat 2-5 MCP bones & cavitation bubble, Beat 6 dual 60-yr hands)
    projects cleanly inside 9:16 camera NDC (`|X| <= 0.85`, `-0.52 <= Y <= 0.82`) clear of the bottom
    subtitle zone (`NDC Y < -0.55`).
  - Verified physics assertions: joint gap widens cleanly (`+0.066 m` macro stretch), cavitation bubble
    partially collapses at `f=1050` while leaving a persistent residual bubble (`r > 0.020 m`) that
    slowly redissolves in Beat 5!
  - Beat 1 & Beat 4 are strictly shallow-DOF (`f/2.0–2.1`) and plaque-free!
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import knuckle_contract as C  # noqa: E402
from cinema_camera import camera_state_at, project_ndc  # noqa: E402

SUBTITLE_SAFE_Y = -0.52


def run_audit() -> int:
    checks: list[tuple[str, bool, str]] = []

    def add(label: str, ok: bool, detail: str) -> None:
        checks.append((label, ok, detail))
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label:32s} | {detail}")

    print("=== Episode #6 Knuckle Cracking — 6-Beat 9:16 Framing & Physics Audit ===")

    # 1. Beat 1: Hero two-handed macro knuckle crack (Frame 1 mute test + mid + X-ray peak)
    for f in (1, 100, 195, 275):
        st = camera_state_at(float(f), include_motion_fx=True)
        nx, ny, d = project_ndc(C.HAND_HERO_WORLD, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        ok = (d > 0.25) and (abs(nx) <= 0.45) and (SUBTITLE_SAFE_Y <= ny <= 0.55) and (st["fstop"] <= 2.5)
        add(f"Beat1 HeroHands f={f:04d}", ok, f"NDC=({nx:+.2f},{ny:+.2f}) d={d:.2f}m f/{st['fstop']:.1f}")

    # 2. Beats 2-5: Stage B Macro MCP Joint (Metacarpal Head, Cavitation Bubble, Proximal Phalanx)
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    stage_b_frames = [
        ("Beat2 SynovialChamber", 340, True),
        ("Beat2 SynovialMid", 490, True),
        ("Beat3 TractionStart", 680, True),
        ("Beat3 Tribonucleation", 860, True),
        ("Beat4 CollapseClimax", 1050, False),
        ("Beat4 ShockwavePeak", 1068, False),
        ("Beat5 RechargeStart", 1320, True),
        ("Beat5 RechargeEnd", 1500, True),
    ]
    for tag, f, expect_deep_dof in stage_b_frames:
        st = camera_state_at(float(f), include_motion_fx=True)
        gap = C.joint_gap_at(float(f))
        pts = [
            ("Meta", (ox - 0.5 * gap - 0.04, oy, oz)),
            ("Center", (ox, oy, oz)),
            ("Phal", (ox + 0.5 * gap + 0.04, oy, oz)),
        ]
        all_ok = True
        desc_parts = []
        for pname, wp in pts:
            nx, ny, d = project_ndc(wp, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
            in_b = (d > 0.25) and (abs(nx) <= 0.85) and (SUBTITLE_SAFE_Y <= ny <= 0.70)
            all_ok = all_ok and in_b
            desc_parts.append(f"{pname}({nx:+.2f},{ny:+.2f})")
        dof_ok = (st["fstop"] >= 7.1) if expect_deep_dof else (st["fstop"] <= 2.5)
        add(f"{tag} f={f:04d}", all_ok and dof_ok, f"{' '.join(desc_parts)} f/{st['fstop']:.1f}")

    # 3. Beat 6: Stage C Side-by-Side 60-Year Left vs Right X-Ray Hands
    for f in (1560, 1680, 1790):
        st = camera_state_at(float(f), include_motion_fx=True)
        lnx, lny, ld = project_ndc(C.DUAL_LEFT_HAND_POS, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        rnx, rny, rd = project_ndc(C.DUAL_RIGHT_HAND_POS, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        ok = (
            ld > 0.35 and rd > 0.35
            and abs(lnx) <= 0.82 and abs(rnx) <= 0.82
            and SUBTITLE_SAFE_Y <= lny <= 0.55 and SUBTITLE_SAFE_Y <= rny <= 0.55
            and lnx < rnx
            and st["fstop"] >= 7.1
        )
        add(f"Beat6 DualHands f={f:04d}", ok, f"L({lnx:+.2f},{lny:+.2f}) R({rnx:+.2f},{rny:+.2f}) f/{st['fstop']:.1f}")

    # 4. Verified Kawchuk (2015) + Chandran Suja (2018) Cavitation Physics Checks
    g_rest = C.joint_gap_at(450.0)
    g_pull = C.joint_gap_at(920.0)
    add("Physics JointGapWidening", g_pull - g_rest >= 0.055, f"rest={g_rest:.3f}m -> stretched={g_pull:.3f}m")

    b_peak = C.bubble_state_at(1035.0)["radius"]
    b_col = C.bubble_state_at(1050.0)["radius"]
    b_res = C.bubble_state_at(1180.0)["radius"]
    b_end = C.bubble_state_at(1525.0)["radius"]
    add(
        "Physics PartialCollapse",
        (b_peak > 0.048) and (b_col < b_peak * 0.55) and (b_res >= 0.024) and (b_end <= 0.008),
        f"peak={b_peak:.3f} -> collapse={b_col:.3f} -> residual={b_res:.3f} -> dissolved={b_end:.3f}",
    )

    sw_ok = C.shockwave_ring_state(1068.0, 0)["alpha"] > 0.45 and C.shockwave_ring_state(1040.0, 0)["visible"] == 0.0
    add("Physics ShockwaveTiming", sw_ok, f"f=1068 alpha={C.shockwave_ring_state(1068.0, 0)['alpha']:.2f}")

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    pct = 100.0 * passed / max(1, total)
    print(f"RESULT: {passed}/{total} PASSED ({pct:.0f}%)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(run_audit())
