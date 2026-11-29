"""
verify_framing.py — Automated 6-Beat 9:16 NDC Sightline, Cutaway-Openness & Exposure QA (V14 Overhaul)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Pure-Python verification checking:
  1. Beat 1: Real 4K human character's hands (`HAND_HERO_WORLD`) AND eyes/face (`ACTOR_EYES_WORLD`)
     project cleanly inside 9:16 NDC above subtitles (`NDC Y >= -0.52`) during the opening portrait,
     transitioning smoothly into the macro X-ray knuckle push-in.
  2. Beats 2-5: Full-finger cutaway Metacarpal, Center Cavity, and Proximal Phalanx stay cleanly framed
     in 9:16 NDC with shallow `f/2.2` on Beat 4 climax and deep `f/7.6` on labeled beats.
  3. Beat 6: Real 4K human character's BOTH raised hands (`DUAL_RIGHT_HAND_POS` Screen Left &
     `DUAL_LEFT_HAND_POS` Screen Right) AND smiling face (`ACTOR_EYES_WORLD`) project cleanly inside
     9:16 NDC with `f/7.6` crisp depth.
  4. Anti-Regression Geometry & Exposure Gates:
     - Cutaway shell arc (`CUTAWAY_ARC_DEG`) has `cos(ang) > 0.0` at every angle (`+Y` back wall ONLY,
       guaranteeing the camera-facing `-Y` side is 100% OPEN with zero blocking membrane!).
     - Stage B macro lighting budget (`<= 36.0 W`) prevents the whiteout overexposure seen in v1 draft!
  5. Verified Kawchuk (2015) + Chandran Suja (2018) cavitation partial-collapse & shockwave physics checks!
"""
from __future__ import annotations

import ast
import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import knuckle_contract as C  # noqa: E402
from cinema_camera import camera_state_at, project_ndc  # noqa: E402

SUBTITLE_SAFE_Y = -0.52


def _parse_stage_b_total_watts() -> float:
    """Read STAGE_B_LIGHTS_SPEC directly from knuckle_env.py AST without importing bpy."""
    env_path = SCRIPT_DIR / "knuckle_env.py"
    tree = ast.parse(env_path.read_text(encoding="utf-8"))
    for node in tree.body:
        target_name = None
        val_node = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            val_node = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            val_node = node.value
        if target_name == "STAGE_B_LIGHTS_SPEC" and val_node is not None:
            spec = ast.literal_eval(val_node)
            return float(sum(float(item[1]) for item in spec))
    return -1.0


def run_audit() -> int:
    checks: list[tuple[str, bool, str]] = []

    def add(label: str, ok: bool, detail: str) -> None:
        checks.append((label, ok, detail))
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label:32s} | {detail}")

    print("=== Episode #6 Knuckle Cracking — 6-Beat Framing, Cutaway & Exposure Audit ===")

    # 1. Beat 1: Khatarnak 3-Shot Hook — Shot 1A Macro Hands (f=1, 55) -> Shot 1B Portrait Reveal (f=145) -> Shot 1C X-Ray Dive (f=265)
    for f, tag, check_face in (
        (1, "Beat1A MacroHook", False),
        (55, "Beat1A CrackImpact", False),
        (145, "Beat1B PortraitReveal", True),
        (265, "Beat1C XRayDive", False),
    ):
        st = camera_state_at(float(f), include_motion_fx=True)
        hnx, hny, hd = project_ndc(C.HAND_HERO_WORLD, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        enx, eny, ed = project_ndc(C.ACTOR_EYES_WORLD, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        hand_ok = (hd > 0.32) and (abs(hnx) <= 0.45) and (SUBTITLE_SAFE_Y <= hny <= 0.45) and (st["fstop"] <= 2.6)
        face_ok = (not check_face) or ((ed > 0.50) and (abs(enx) <= 0.45) and (0.05 <= eny <= 0.85))
        add(
            f"{tag} f={f:04d}",
            hand_ok and face_ok,
            f"Hands({hnx:+.2f},{hny:+.2f}) Eyes({enx:+.2f},{eny:+.2f}) f/{st['fstop']:.1f}",
        )

    # 2. Beats 2-5: Stage B Full-Finger Cutaway (Metacarpal, Center Cavity, Proximal Phalanx)
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    stage_b_frames = [
        ("Beat2 FullFingerCutaway", 340, True),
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
            ("Meta", (ox - 0.5 * gap - 0.06, oy, oz)),
            ("Center", (ox, oy, oz)),
            ("Phal", (ox + 0.5 * gap + 0.06, oy, oz)),
        ]
        all_ok = True
        desc_parts = []
        for pname, wp in pts:
            nx, ny, d = project_ndc(wp, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
            in_b = (d > 0.35) and (abs(nx) <= 0.85) and (SUBTITLE_SAFE_Y <= ny <= 0.65)
            all_ok = all_ok and in_b
            desc_parts.append(f"{pname}({nx:+.2f},{ny:+.2f})")
        # Ensure Stage B camera ALWAYS stays strictly on the open -Y side!
        cam_open_ok = st["cam_pos"][1] < oy - 0.50
        dof_ok = (st["fstop"] >= 7.1) if expect_deep_dof else (st["fstop"] <= 2.5)
        add(f"{tag} f={f:04d}", all_ok and dof_ok and cam_open_ok, f"{' '.join(desc_parts)} f/{st['fstop']:.1f}")

    # 3. Beat 6: Unified 4K Character Holding BOTH Hands Up With X-Ray Scan Overlay
    for f in (1560, 1680, 1790):
        st = camera_state_at(float(f), include_motion_fx=True)
        rnx, rny, rd = project_ndc(C.DUAL_RIGHT_HAND_POS, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        lnx, lny, ld = project_ndc(C.DUAL_LEFT_HAND_POS, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        enx, eny, ed = project_ndc(C.ACTOR_EYES_WORLD, st["cam_pos"], st["tgt_pos"], st["lens_mm"])
        ok = (
            rd > 0.45 and ld > 0.45 and ed > 0.60
            and abs(rnx) <= 0.82 and abs(lnx) <= 0.82
            and SUBTITLE_SAFE_Y <= rny <= 0.45 and SUBTITLE_SAFE_Y <= lny <= 0.45
            and 0.10 <= eny <= 0.78
            and rnx < lnx  # Screen Left (Right Hand Control) < Screen Right (Left Hand 60 Yrs)
            and st["fstop"] >= 7.1
        )
        add(
            f"Beat6 CharDualXRay f={f:04d}",
            ok,
            f"R({rnx:+.2f},{rny:+.2f}) L({lnx:+.2f},{lny:+.2f}) Eyes({enx:+.2f},{eny:+.2f}) f/{st['fstop']:.1f}",
        )

    # 4. Anti-Regression Geometry & Exposure Gates (Directly prevents the v1 draft render flaws!)
    a0, a1 = C.CUTAWAY_ARC_DEG
    min_cos_y = min(math.cos(math.radians(a0 + (a1 - a0) * k / 24.0)) for k in range(25))
    add(
        "Geom CutawayOpenMinusY",
        min_cos_y > 0.05,
        f"arc=({a0:+.0f}°..{a1:+.0f}°) min_cos_y={min_cos_y:+.3f} (strictly +Y back wall, -Y OPEN!)",
    )

    stage_b_w = _parse_stage_b_total_watts()
    add(
        "Lighting StageBExposureBudget",
        0.0 < stage_b_w <= C.STAGE_B_LIGHT_BUDGET_W,
        f"total={stage_b_w:.1f}W <= budget={C.STAGE_B_LIGHT_BUDGET_W:.1f}W (anti-whiteout!)",
    )

    # 5. Verified Kawchuk (2015) + Chandran Suja (2018) Cavitation Physics Checks
    g_rest = C.joint_gap_at(450.0)
    g_pull = C.joint_gap_at(920.0)
    add("Physics JointGapWidening", g_pull - g_rest >= 0.055, f"rest={g_rest:.3f}m -> stretched={g_pull:.3f}m")

    b_peak = C.bubble_state_at(1035.0)["radius"]
    b_col = C.bubble_state_at(1050.0)["radius"]
    b_res = C.bubble_state_at(1180.0)["radius"]
    b_end = C.bubble_state_at(1525.0)["radius"]
    add(
        "Physics PartialCollapse",
        (b_peak > 0.042) and (b_col < b_peak * 0.55) and (b_res >= 0.022) and (b_end <= 0.008),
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
