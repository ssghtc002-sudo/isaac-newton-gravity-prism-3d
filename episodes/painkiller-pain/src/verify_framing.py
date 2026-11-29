"""
verify_framing.py — Pure-Python V14 6-Beat Framing, Headroom, Physics & Light-Budget Auditor
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Runs without Blender (`bpy`) and validates:
  - Beat 1A Frame-1 Mute Test (foreground crimson-ivory pill macro + f/1.9 DOF)
  - Beat 1B & Beat 6 full feathered hair headroom (`z = 1.46 m` strictly inside frame, zero scalp chop!)
  - Beat 1C throat X-ray dive & pill tracking
  - Beat 2 bloodstream dissolve + arterial highway framing + Stage B light budget <= 42 W
  - Beat 3 COX-2 enzyme + sapphire nerve framing + Stage C light budget <= 40 W
  - Beat 4 plaque-free climax 0.08x lock-and-key snap physics (`f=1068`), 4 lock rings, COX-2 quench
  - Beat 5 calming sapphire nerve highway framing + pain signal extinction
  - Beat 6 relieved portrait showcase (whole-body X-ray cleanly faded back to 0.0 by `f=1785`)
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
EPISODE_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import painkiller_contract as C  # noqa: E402
from cinema_camera import camera_state_at, project_ndc  # noqa: E402


def _extract_light_watts(py_path: Path, const_name: str) -> float:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    for node in tree.body:
        target_name = None
        value_node = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            value_node = node.value
        if target_name == const_name and value_node is not None:
            data = ast.literal_eval(value_node)
            return float(sum(float(entry[1]) for entry in data))
    raise KeyError(f"Could not find light spec {const_name!r} in {py_path}")


def _ndc_at(frame: int, world_pt: tuple[float, float, float]) -> tuple[float, float, float]:
    st = camera_state_at(float(frame), include_motion_fx=False)
    return project_ndc(world_pt, st["cam_pos"], st["tgt_pos"], st["lens_mm"])


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── Beat 1A: Frame-1 Mute Test (Hero Pill Macro + Shallow f/1.9 DOF) ──
    for f in (1, 45):
        st = camera_state_at(float(f), include_motion_fx=False)
        px, py, pd = _ndc_at(f, C.pill_world_pos_at(f))
        add(
            f"Beat1A_f{f}_PillHeroNDC",
            pd > 0.25 and abs(px) <= 0.65 and -0.45 <= py <= 0.45,
            f"pill_ndc=({px:+.3f}, {py:+.3f}), depth={pd:.2f}m",
        )
        add(
            f"Beat1A_f{f}_ShallowMacroDOF",
            st["fstop"] <= 2.2 and st["lens_mm"] >= 70.0,
            f"lens={st['lens_mm']:.1f}mm, f/{st['fstop']:.1f}",
        )

    # ── Beat 1B: 3/4 Swallow Reveal (Full Hair Headroom + Eyes + Mouth) ──
    f1b = 145
    ex, ey, ed = _ndc_at(f1b, C.ACTOR_EYES_WORLD)
    hx, hy, hd = _ndc_at(f1b, (C.ACTOR_EYES_WORLD[0], C.ACTOR_EYES_WORLD[1] + 0.02, 1.46))
    mx, my, md = _ndc_at(f1b, C.ACTOR_MOUTH_WORLD)
    add(
        "Beat1B_f145_EyesFramed",
        ed > 0.5 and abs(ex) <= 0.45 and 0.02 <= ey <= 0.58,
        f"eyes_ndc=({ex:+.3f}, {ey:+.3f})",
    )
    add(
        "Beat1B_f145_FullHairHeadroom",
        hd > 0.5 and hy <= 0.88,
        f"hair_crown_ndc_y={hy:+.3f} (<= +0.88 zero scalp chop)",
    )
    add(
        "Beat1B_f145_MouthFramed",
        md > 0.5 and abs(mx) <= 0.45 and -0.25 <= my <= 0.40,
        f"mouth_ndc=({mx:+.3f}, {my:+.3f})",
    )

    # ── Beat 1C: Throat X-Ray Dive ──
    f1c = 230
    px, py, pd = _ndc_at(f1c, C.pill_world_pos_at(f1c))
    txr = C.throat_xray_at(f1c)
    add(
        "Beat1C_f230_XRayThroatDive",
        pd > 0.25 and abs(px) <= 0.45 and -0.45 <= py <= 0.45 and txr >= 0.85,
        f"pill_ndc=({px:+.3f}, {py:+.3f}), throat_xray={txr:.2f}",
    )

    # ── Beat 2: Stage B Bloodstream Dissolve & Highway + Light Budget ──
    ox, oy, oz = C.ARTERY_STAGE_ORIGIN
    st2a = camera_state_at(340.0, include_motion_fx=False)
    dx, dy, dd = _ndc_at(340, (ox - 0.35, oy + 0.02, oz + 0.02))
    add(
        "Beat2A_f340_DissolveBurstFramed",
        dd > 0.25 and abs(dx) <= 0.55 and -0.45 <= dy <= 0.45 and st2a["fstop"] >= 7.1,
        f"dissolve_ndc=({dx:+.3f}, {dy:+.3f}), f/{st2a['fstop']:.1f}",
    )
    st2b = camera_state_at(490.0, include_motion_fx=False)
    hx2, hy2, hd2 = _ndc_at(490, st2b["tgt_pos"])
    add(
        "Beat2B_f490_ArteryHighwayCenter",
        hd2 > 0.35 and abs(hx2) <= 0.20 and abs(hy2) <= 0.20 and st2b["fstop"] >= 7.1,
        f"highway_tgt_ndc=({hx2:+.3f}, {hy2:+.3f}), lens={st2b['lens_mm']:.1f}mm, f/{st2b['fstop']:.1f}",
    )
    env_path = SCRIPT_DIR / "painkiller_env.py"
    stage_b_w = _extract_light_watts(env_path, "STAGE_B_LIGHTS_SPEC")
    add(
        "StageB_LightBudget",
        0.0 < stage_b_w <= C.STAGE_B_LIGHT_BUDGET_W,
        f"Stage B total={stage_b_w:.1f}W <= {C.STAGE_B_LIGHT_BUDGET_W:.1f}W",
    )

    # ── Beat 3: Stage C COX-2 Pain Alarm + Sapphire Nerve + Light Budget ──
    f3 = 740
    st3 = camera_state_at(float(f3), include_motion_fx=False)
    cx3, cy3, cd3 = _ndc_at(f3, C.COX2_HERO_POS)
    nx3, ny3, nd3 = _ndc_at(f3, (C.COX2_HERO_POS[0], C.COX2_HERO_POS[1], C.NERVE_AXON_Z))
    heat3 = C.cox2_heat_at(f3)
    add(
        "Beat3_f740_COX2HeroFramed",
        cd3 > 0.4 and abs(cx3) <= 0.45 and -0.45 <= cy3 <= 0.35 and st3["fstop"] >= 7.1,
        f"cox2_ndc=({cx3:+.3f}, {cy3:+.3f}), f/{st3['fstop']:.1f}",
    )
    add(
        "Beat3_f740_NerveAxonAndAlarmHeat",
        nd3 > 0.4 and abs(nx3) <= 0.45 and -0.10 <= ny3 <= 0.65 and heat3 >= 0.85,
        f"nerve_ndc=({nx3:+.3f}, {ny3:+.3f}), cox2_heat={heat3:.2f}",
    )
    stage_c_w = _extract_light_watts(env_path, "STAGE_C_LIGHTS_SPEC")
    add(
        "StageC_LightBudget",
        0.0 < stage_c_w <= C.STAGE_C_LIGHT_BUDGET_W,
        f"Stage C total={stage_c_w:.1f}W <= {C.STAGE_C_LIGHT_BUDGET_W:.1f}W",
    )

    # ── Beat 4: Plaque-Free 0.08x Climax Lock-and-Key Slam (`f=1068`) ──
    f4 = 1068
    st4 = camera_state_at(float(f4), include_motion_fx=False)
    cx4, cy4, cd4 = _ndc_at(f4, C.COX2_HERO_POS)
    add(
        "Beat4_f1068_ClimaxLockHeroNDC",
        cd4 > 0.4 and abs(cx4) <= 0.30 and -0.30 <= cy4 <= 0.30 and st4["fstop"] <= 2.2,
        f"cox2_ndc=({cx4:+.3f}, {cy4:+.3f}), lens={st4['lens_mm']:.1f}mm, f/{st4['fstop']:.1f}",
    )
    p_pre = C.key_lock_progress_at(900)
    p_slow = C.key_lock_progress_at(1042)
    p_slam = C.key_lock_progress_at(1068)
    add(
        "Beat4_LockAndKeyKinematics",
        p_pre == 0.0 and 0.68 <= p_slow <= 0.78 and abs(p_slam - 1.0) <= 0.01,
        f"pre={p_pre:.2f}, slowmo_end={p_slow:.2f}, slam_f1068={p_slam:.3f}",
    )
    ring_peak = C.lock_ring_state(1084, 0)
    quench_heat = C.cox2_heat_at(1210)
    add(
        "Beat4_LockRingsAndCOX2Quench",
        ring_peak["visible"] > 0.5 and ring_peak["alpha"] >= 0.60 and quench_heat <= 0.12,
        f"ring0_alpha={ring_peak['alpha']:.2f}, post_slam_heat={quench_heat:.2f}",
    )

    # ── V14 Action-First Plaque Discipline (Beats 1 & 4 strictly plaque-free!) ──
    b1_0, b1_1 = C.BEATS["beat1"]
    b4_0, b4_1 = C.BEATS["beat4"]
    plaque_viol = [
        lid
        for lid, _txt, (l0, l1) in C.LABELS
        if (l0 <= b1_1 and l1 >= b1_0) or (l0 <= b4_1 and l1 >= b4_0)
    ]
    add(
        "V14_ActionBeatsPlaqueFree",
        len(plaque_viol) == 0 and len(C.LABELS) == 4,
        f"labels={len(C.LABELS)}, beat1_or_beat4_overlaps={plaque_viol}",
    )

    # ── Beat 5: Calming Sapphire Nerve Highway + Pain Signal Extinguished ──
    f5 = 1380
    st5 = camera_state_at(float(f5), include_motion_fx=False)
    nx5, ny5, nd5 = _ndc_at(f5, (C.COX2_HERO_POS[0], C.COX2_HERO_POS[1], C.NERVE_AXON_Z))
    npain5 = C.nerve_pain_at(f5)
    add(
        "Beat5_f1380_CalmingNerveFramed",
        nd5 > 0.4 and abs(nx5) <= 0.45 and -0.25 <= ny5 <= 0.55 and st5["fstop"] >= 7.1 and npain5 <= 0.06,
        f"nerve_ndc=({nx5:+.3f}, {ny5:+.3f}), nerve_pain={npain5:.3f}, f/{st5['fstop']:.1f}",
    )

    # ── Beat 6: Relieved Warm Portrait + Full Hair Headroom + Clean Showcase Finale ──
    f6 = 1660
    st6 = camera_state_at(float(f6), include_motion_fx=False)
    ex6, ey6, ed6 = _ndc_at(f6, C.ACTOR_EYES_WORLD)
    hx6, hy6, hd6 = _ndc_at(f6, (C.ACTOR_EYES_WORLD[0], C.ACTOR_EYES_WORLD[1] + 0.02, 1.46))
    add(
        "Beat6_f1660_RelievedPortraitEyes",
        ed6 > 0.5 and abs(ex6) <= 0.35 and 0.05 <= ey6 <= 0.50 and st6["fstop"] >= 7.1,
        f"eyes_ndc=({ex6:+.3f}, {ey6:+.3f}), f/{st6['fstop']:.1f}",
    )
    add(
        "Beat6_f1660_FullHairHeadroom",
        hd6 > 0.5 and hy6 <= 0.85,
        f"hair_crown_ndc_y={hy6:+.3f} (<= +0.85 zero scalp chop)",
    )
    wx_mid = C.whole_body_xray_at(1640)
    wx_end = C.whole_body_xray_at(1785)
    add(
        "Beat6_WholeBodyXRayShowcaseFadeout",
        wx_mid >= 0.55 and wx_end == 0.0,
        f"xray_f1640={wx_mid:.2f}, xray_f1785={wx_end:.2f} (clean showcase finale)",
    )

    # ── Continuity Check: All 6 Beats Covered & Exact 1800 Frames @ 60fps ──
    add(
        "Timeline_60fps_1800Frames",
        C.FPS == 60 and C.TOTAL_FRAMES == 1800 and C.BEATS["beat1"][0] == 1 and C.BEATS["beat6"][1] == 1800,
        f"FPS={C.FPS}, TOTAL_FRAMES={C.TOTAL_FRAMES}",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    lines = [f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks]
    return passed, total, lines


def main() -> int:
    passed, total, lines = run_all_checks()
    print(f"[Framing Audit] Episode #7 ({C.EPISODE_SLUG}): {passed}/{total} PASSED")
    for ln in lines:
        print(ln)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
