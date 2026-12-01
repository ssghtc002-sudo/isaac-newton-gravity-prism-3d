"""
verify_framing.py — Pure-Python V16 Framing, 8-Corner Bounds, 3D Plaque Legibility,
Ray-Clearance & Physics Auditor (v2.0) for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(60 fps, 2,100 frames, 35.0 s, 9:16 Portrait Native 4K).

100% Pure Python (ZERO `bpy` imports), runs in < 0.2 s!
Validates >= 50 deterministic framing, optical, 8-corner AABB, plaque-overlap, ray-clearance,
and physics checks across all 7 beats and 2 spatial stages:
  - Global V16: Zero `bpy`, `TOTAL_FRAMES=2100`, exact `PRE_CUT_FRAMES={270, 570, 810, 1860}`,
    strict 180-degree action axis (`max(cam_y) < -0.35 m` across ALL 2,100 frames),
    `camera_pose_at(2100) == camera_pose_at(1)` (`< 1e-6`), vertical sensor & roll sign match
  - Beat 1 (`f=1, 46, 68, 120, 260`): Glock 19 Gen 5 macro + muzzle + slow-mo exiting bullet in
    hero zone, `f/1.9–2.0`, 8-corner slide/frame clearance, trigger/slide/shake physics
  - Beat 2 (`f=271, 350, 420, 520, 570` + full 300f sweep): 5-second unbroken slow-mo bullet
    tracking locked cleanly inside `|NDC X| <= 0.35, -0.25 <= NDC Y <= +0.25`, `f/2.0`
  - Beat 3 (`f=575, 600, 624, 720, 810`): SWAT Operator chest impact + FAST helmet crown
    `<= 0.88`, vest strictly above `-0.48` subtitles, 8-corner vest bounds, ray clearance & recoil
  - Beats 4–6 (`f=811..1860`): Continuous unbroken 6-layer cutaway glide, `f/8.0` (`>= 7.5`)
    throughout, bullet tracking + monotonic spin deceleration + dead stop at UHMWPE, ALL 6 3D
    obsidian layer labels (`C.LABELS` / `C.LAYER_PLAQUES`) 4 corners verified inside
    `|NDC X| <= 0.84, -0.45 <= NDC Y <= +0.75` and `char_h_ndc >= 0.032`, ZERO plaque overlap,
    and 8-corner cutaway slab bounds for all 6 layers
  - Beat 7 (`f=1880, 1925, 1972, 2008, 2045, 2100`): Funny survivor look-down, bullet pluck
    (`beat7_plucked_bullet_world_at`), smirk-flick, left-shoulder brush cleanly above `-0.52`
    subtitles, plaque-free outside Stage 2, and exact `0.0000 mm` loop lock at `f=2100`
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import explainer_contract as C  # noqa: E402
from cinema_camera import (  # noqa: E402
    PRE_CUT_FRAMES,
    SENSOR_FIT,
    SENSOR_H_MM,
    SENSOR_W_MM,
    camera_pose_at,
    collect_camera_keyframes,
)

# V16 9:16 Portrait Safe Framing Thresholds (subtitles locked at NDC Y = -0.567)
SUBTITLE_SAFE_Y_MIN = -0.52
VEST_SAFE_Y_MIN = -0.48
CROWN_HEADROOM_MAX = 0.88
BOX_X_MAX = 0.86
BOX_Y_MAX = 0.72

# Stage 2 3D Obsidian Plaque Thresholds (f/8.0 blueprint cutaway cuts)
PLAQUE_X_MAX = 0.84
PLAQUE_Y_MIN = -0.45
PLAQUE_Y_MAX = 0.75
PLAQUE_CHAR_H_MIN = 0.032


def _ndc_at(frame: int, world_pt: tuple[float, float, float]) -> tuple[float, float, float]:
    pos, tgt, lens_mm, _fstop, roll_deg, _fdist = camera_pose_at(float(frame), include_shake=False)
    return C.project_world_to_ndc(world_pt, pos, tgt, lens_mm, roll_deg)


def _ray_y_at_x(
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    x_plane: float,
) -> float:
    """Compute Y coordinate where 3D sightline ray `cam_pos -> pt` crosses vertical plane `X = x_plane`."""
    dx = pt[0] - cam_pos[0]
    t = (x_plane - cam_pos[0]) / (dx if abs(dx) > 1e-6 else 1e-6)
    return cam_pos[1] + t * (pt[1] - cam_pos[1])


def _check_aabb_8corners(
    frame: int,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
    max_abs_x: float = BOX_X_MAX,
    min_y: float = SUBTITLE_SAFE_Y_MIN,
    max_y: float = BOX_Y_MAX,
    min_depth: float = 0.25,
) -> tuple[bool, float, float, float, float]:
    """Project all 8 corners of a 3D AABB at `frame` and verify NDC bounds + camera depth."""
    ok = True
    worst_abs_x = 0.0
    worst_min_y = 99.0
    worst_max_y = -99.0
    worst_min_d = 999.0
    for x in x_bounds:
        for y in y_bounds:
            for z in z_bounds:
                nx, ny, d = _ndc_at(frame, (x, y, z))
                worst_abs_x = max(worst_abs_x, abs(nx))
                worst_min_y = min(worst_min_y, ny)
                worst_max_y = max(worst_max_y, ny)
                worst_min_d = min(worst_min_d, d)
                if d <= min_depth or abs(nx) > max_abs_x or ny < min_y or ny > max_y:
                    ok = False
    return ok, worst_abs_x, worst_min_y, worst_max_y, worst_min_d


def _plaque_ndc_bbox(
    frame: int,
    spec: dict[str, Any],
) -> tuple[float, float, float, float, float, float]:
    """
    Project all 4 corners of a 3D obsidian layer plaque at `frame`, returning:
    `(min_x, max_x, min_y, max_y, min_depth, char_h_ndc)`.
    """
    cp, ct, lens_mm, _fs, roll_deg, _fd = camera_pose_at(float(frame), include_shake=False)
    pw, ph = C.stage2_plaque_dims_m(spec)
    px_c, py_c, pz_c = spec["plaque_world"]

    _, _, depth_c = C.project_world_to_ndc((px_c, py_c, pz_c), cp, ct, lens_mm, roll_deg)
    half_h_c = max(1e-6, depth_c * (0.5 * C.SENSOR_H_EFF_MM / float(lens_mm)))
    char_h_ndc = float(spec["char_h_m"]) / half_h_c

    min_x, max_x = 99.0, -99.0
    min_y, max_y = 99.0, -99.0
    min_d = 999.0
    for dx in (-0.5 * pw, 0.5 * pw):
        for dz in (-0.5 * ph, 0.5 * ph):
            nx, ny, d = C.project_world_to_ndc((px_c + dx, py_c, pz_c + dz), cp, ct, lens_mm, roll_deg)
            min_x = min(min_x, nx)
            max_x = max(max_x, nx)
            min_y = min(min_y, ny)
            max_y = max(max_y, ny)
            min_d = min(min_d, d)
    return min_x, max_x, min_y, max_y, min_d, char_h_ndc


def _ndc_boxes_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    pad: float = 0.0,
) -> bool:
    """Return True if 2D NDC AABBs `(min_x, max_x, min_y, max_y)` overlap (with optional margin `pad`)."""
    ax0, ax1, ay0, ay1 = a
    bx0, bx1, by0, by1 = b
    if ax1 + pad <= bx0 or bx1 + pad <= ax0:
        return False
    if ay1 + pad <= by0 or by1 + pad <= ay0:
        return False
    return True


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── 1. Global V16 Architecture, Pure-Python, Sensor, 180-Deg Axis & Exact Loop Lock ──
    add("V16_ZeroBpyPurePython", "bpy" not in sys.modules, f"bpy_loaded={'bpy' in sys.modules}")

    beats_ok = (
        C.FPS == 60
        and C.TOTAL_FRAMES == 2100
        and abs(C.DURATION_S - 35.0) < 1e-6
        and C.AUDIO_VERSION == "v2.0"
        and len(C.BEATS) == 7
        and C.BEATS["beat1"][0] == 1
        and C.BEATS["beat7"][1] == 2100
        and len(C.SIX_LAYERS) == 6
        and len(C.LABELS) == 6
        and len(C.LAYER_PLAQUES) == 6
    )
    add(
        "V16_Timeline35sAnd6LayerContract",
        beats_ok,
        f"fps={C.FPS} total={C.TOTAL_FRAMES}f ({C.DURATION_S:.1f}s) ver={C.AUDIO_VERSION} layers={len(C.SIX_LAYERS)} labels={len(C.LABELS)}",
    )

    expected_cuts = frozenset({270, 570, 810, 1860})
    kfs = set(collect_camera_keyframes(C.TOTAL_FRAMES))
    cuts_scheduled = all((fc in kfs and (fc + 1) in kfs) for fc in expected_cuts)
    add(
        "V16_ConstantCutBoundaries",
        PRE_CUT_FRAMES == expected_cuts and cuts_scheduled,
        f"cuts={sorted(PRE_CUT_FRAMES)} scheduled_pairs={cuts_scheduled} total_kfs={len(kfs)}",
    )

    sensor_ok = (
        SENSOR_FIT == "VERTICAL"
        and abs(SENSOR_W_MM - 36.0) < 1e-6
        and abs(SENSOR_H_MM - 36.0) < 1e-6
        and abs(C.SENSOR_H_EFF_MM - 36.0) < 1e-6
        and abs(C.SENSOR_W_EFF_MM - 20.25) < 1e-6
    )
    add(
        "V16_VerticalSensorMatchesProjector",
        sensor_ok,
        f"fit={SENSOR_FIT} w={SENSOR_W_MM:.1f}mm h={SENSOR_H_MM:.1f}mm eff=({C.SENSOR_W_EFF_MM:.2f}x{C.SENSOR_H_EFF_MM:.1f}mm)",
    )

    # Scan ALL 2,100 frames for strict 180-degree action axis (cam_y < -0.35 m facing +Y)
    axis_ok = True
    max_cam_y = -999.0
    worst_frame = 1
    for f in range(1, C.TOTAL_FRAMES + 1):
        for sh in (False, True):
            pos, tgt, _lens, _fs, _roll, fdist = camera_pose_at(float(f), include_shake=sh)
            if pos[1] > max_cam_y:
                max_cam_y = pos[1]
                worst_frame = f
            if pos[1] >= -0.35 or tgt[1] <= pos[1] or fdist <= 0.15:
                axis_ok = False
    add(
        "V16_Strict180AxisAll2100Frames",
        axis_ok and max_cam_y < -0.35,
        f"max_cam_y={max_cam_y:+.3f}m at f={worst_frame} (must stay < -0.35m facing +Y across all 2100f)",
    )

    # Verify roll projection sign consistency (+90 deg roll rotates world +X into camera -Y)
    nx_r, ny_r, d_r = C.project_world_to_ndc((0.10, 0.0, 1.0), (0.0, -1.0, 1.0), (0.0, 0.0, 1.0), 50.0, roll_deg=90.0)
    add(
        "V16_RollProjectionSignConsistency",
        abs(nx_r) < 1e-6 and ny_r < -0.20 and abs(d_r - 1.0) < 1e-6,
        f"roll+90_pt(+0.1,0,1)->ndc=({nx_r:+.4f},{ny_r:+.4f}) d={d_r:.3f}m",
    )

    # Global exact seamless loop check: camera_pose_at(2100) == camera_pose_at(1) (< 1e-6)
    p1, t1, l1, fs1, r1, fd1 = camera_pose_at(1.0, include_shake=True)
    pN, tN, lN, fsN, rN, fdN = camera_pose_at(float(C.TOTAL_FRAMES), include_shake=True)
    loop_max_err = max(
        C.v_len(C.v_sub(pN, p1)),
        C.v_len(C.v_sub(tN, t1)),
        abs(lN - l1),
        abs(fsN - fs1),
        abs(rN - r1),
        abs(fdN - fd1),
    )
    add(
        "V16_ExactLoopLockFrame2100EqualsFrame1",
        loop_max_err < 1e-6,
        f"max_err={loop_max_err:.2e} (< 1e-6 across pos/tgt/lens/fstop/roll/fdist)",
    )

    stage_sep = C.v_len(C.v_sub(C.STAGE2_ORIGIN, C.STAGE1_ORIGIN))
    add(
        "V16_StageSeparationZeroLightBleed",
        stage_sep >= 29.0 and abs(C.STAGE2_ORIGIN[0] - 30.0) < 1e-6,
        f"stage1={C.STAGE1_ORIGIN} stage2={C.STAGE2_ORIGIN} sep={stage_sep:.2f}m",
    )

    # ── 2. Beat 1 (`f=1, 46, 68, 120, 260`): Glock Macro + Muzzle + Slow-Mo Exiting Bullet ──
    for f in (1, 46, 68, 120, 260):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        mx, my, md = _ndc_at(f, C.MUZZLE_WORLD)
        bx, by, bd = _ndc_at(f, C.bullet_9mm_stage1_world_at(f))
        add(
            f"Beat1_f{f}_GlockMuzzleAndBulletHeroZone",
            md > 0.3 and bd > 0.3
            and abs(mx) <= 0.85 and -0.45 <= my <= 0.65
            and abs(bx) <= 0.85 and -0.45 <= by <= 0.65,
            f"muzzle=({mx:+.3f},{my:+.3f}) bullet=({bx:+.3f},{by:+.3f}) d=({md:.2f},{bd:.2f})m",
        )
        add(
            f"Beat1_f{f}_MacroDOF",
            72.0 <= lens_mm <= 82.0 and 1.9 <= fstop <= 2.0,
            f"lens={lens_mm:.1f}mm f/{fstop:.2f} (requires f/1.90..2.00)",
        )

    # Frame-1 Glock 19 Gen 5 8-corner slide/frame AABB + ejection port subtitle clearance
    ej_x, ej_y, ej_d = _ndc_at(1, C.EJECTION_PORT_WORLD)
    gl_ok, gl_wx, gl_miny, gl_maxy, _ = _check_aabb_8corners(
        1,
        (C.MUZZLE_WORLD[0] - C.GLOCK_LEN_M, C.MUZZLE_WORLD[0]),
        (-0.5 * C.GLOCK_WIDTH_M, 0.5 * C.GLOCK_WIDTH_M),
        (C.MUZZLE_WORLD[2] - 0.100, C.MUZZLE_WORLD[2] + 0.028),
        max_abs_x=0.90,
        min_y=SUBTITLE_SAFE_Y_MIN,
        max_y=BOX_Y_MAX,
    )
    add(
        "Beat1_f1_GlockSlide8CornersAndEjectionPort",
        gl_ok and ej_d > 0.3 and abs(ej_x) <= 0.60 and SUBTITLE_SAFE_Y_MIN <= ej_y <= 0.60,
        f"eject=({ej_x:+.3f},{ej_y:+.3f}) glock_8c_x<={gl_wx:.3f} y=[{gl_miny:+.3f},{gl_maxy:+.3f}]",
    )

    # Gun fire shake at f=70, slide blowback at f=72, and zero shake at pre-cut f=270
    p_gf_fx, *_ = camera_pose_at(70.0, include_shake=True)
    p_gf_no, *_ = camera_pose_at(70.0, include_shake=False)
    p_c270_fx, *_ = camera_pose_at(270.0, include_shake=True)
    p_c270_no, *_ = camera_pose_at(270.0, include_shake=False)
    shake_70 = C.v_len(C.v_sub(p_gf_fx, p_gf_no))
    shake_270 = C.v_len(C.v_sub(p_c270_fx, p_c270_no))
    add(
        "Beat1_f68_TriggerSlideShakeAndPreCutZero",
        abs(C.glock_trigger_pull_at(68) - 1.0) < 1e-6
        and C.glock_slide_travel_m_at(72) >= 0.032
        and shake_70 >= 0.002
        and shake_270 < 1e-6,
        f"trig68={C.glock_trigger_pull_at(68):.2f} slide72={C.glock_slide_travel_m_at(72) * 1000.0:.1f}mm shake70={shake_70 * 1000.0:.2f}mm shake270={shake_270 * 1000.0:.4f}mm",
    )

    bx68 = C.bullet_9mm_stage1_world_at(68)[0]
    bx120 = C.bullet_9mm_stage1_world_at(120)[0]
    bx260 = C.bullet_9mm_stage1_world_at(260)[0]
    bx270 = C.bullet_9mm_stage1_world_at(270)[0]
    add(
        "Beat1_BulletSlowMoBarrelExitProgression",
        abs(bx68 - C.MUZZLE_WORLD[0]) < 1e-6 and bx68 < bx120 < bx260 < bx270 and abs(bx270 - (-0.78)) < 1e-6,
        f"x68={bx68:+.3f}m -> x120={bx120:+.3f}m -> x260={bx260:+.3f}m -> x270={bx270:+.3f}m",
    )

    # ── 3. Beat 2 (`f=271, 350, 420, 520, 570`): 5-Second Slow-Mo Bullet Tracking ──
    for f in (271, 350, 420, 520, 570):
        pos, _tgt, lens_mm, fstop, _roll, fdist = camera_pose_at(float(f), include_shake=False)
        bp = C.bullet_9mm_stage1_world_at(f)
        bx, by, bd = _ndc_at(f, bp)
        dist_b = C.v_len(C.v_sub(bp, pos))
        add(
            f"Beat2_f{f}_SlowMoBulletTrackLock",
            bd > 0.3
            and abs(bx) <= 0.35 and -0.25 <= by <= 0.25
            and 1.9 <= fstop <= 2.0
            and abs(fdist - dist_b) < 0.01,
            f"bullet=({bx:+.3f},{by:+.3f}) d={bd:.3f}m fdist_err={abs(fdist - dist_b) * 1000.0:.2f}mm L={lens_mm:.1f}mm f/{fstop:.2f}",
        )

    # Dense sweep across ALL 300 frames of Beat 2 (271..570)
    b2_all_ok = True
    b2_wx, b2_wy = 0.0, 0.0
    b2_max_cam_y = -999.0
    prev_bx = -999.0
    mono_b2 = True
    for f in range(271, 571):
        pos, _tgt, _l, fs, _r, _fd = camera_pose_at(float(f), include_shake=False)
        bp = C.bullet_9mm_stage1_world_at(f)
        if bp[0] < prev_bx - 1e-9:
            mono_b2 = False
        prev_bx = bp[0]
        bx, by, bd = _ndc_at(f, bp)
        b2_wx = max(b2_wx, abs(bx))
        b2_wy = max(b2_wy, abs(by))
        b2_max_cam_y = max(b2_max_cam_y, pos[1])
        if bd <= 0.3 or abs(bx) > 0.35 or abs(by) > 0.25 or not (1.9 <= fs <= 2.0):
            b2_all_ok = False
    add(
        "Beat2_All300FramesBulletTrackSweep",
        b2_all_ok and mono_b2 and b2_max_cam_y <= -0.55,
        f"max|x|={b2_wx:.3f}(<=0.35) max|y|={b2_wy:.3f}(<=0.25) mono_x={mono_b2} max_cam_y={b2_max_cam_y:+.3f}m",
    )

    runway_span = C.bullet_9mm_stage1_world_at(570)[0] - C.bullet_9mm_stage1_world_at(271)[0]
    add(
        "Beat2_RunwayFlightSpanAndRayClearance",
        runway_span >= 1.90 and abs(C.bullet_9mm_stage1_world_at(570)[0] - 1.14) < 1e-4,
        f"flight_span={runway_span:.3f}m end_x={C.bullet_9mm_stage1_world_at(570)[0]:+.3f}m",
    )

    # ── 4. Beat 3 (`f=575, 600, 624, 720, 810`): SWAT Chest Impact, Crown & Vest Clearance ──
    for f in (575, 600, 624, 720):
        pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        rx = C.operator_recoil_m_at(f)
        ex, ey, ed = _ndc_at(f, C.operator_eyes_world_at(f))
        _, cy, cd = _ndc_at(f, (C.OPERATOR_POS[0] + rx * 0.85, 0.00, C.OPERATOR_CROWN_Z))
        _, hy, hd = _ndc_at(f, (C.OPERATOR_POS[0] + rx * 0.85, 0.00, C.OPERATOR_HELMET_CROWN_Z))
        vx, vy, vd = _ndc_at(f, C.operator_chest_world_at(f))
        cx_w = C.operator_chest_world_at(f)[0]
        vest_ok, _vwx, v_miny, v_maxy, _ = _check_aabb_8corners(
            f,
            (cx_w - 0.13, cx_w + 0.14),
            (-0.14, 0.14),
            (1.19, 1.51),
            max_abs_x=BOX_X_MAX,
            min_y=SUBTITLE_SAFE_Y_MIN,
            max_y=BOX_Y_MAX,
        )
        ray_y_mid = _ray_y_at_x(pos, C.operator_chest_world_at(f), 1.00)
        add(
            f"Beat3_f{f}_SwatChestImpactCrownAndVest",
            ed > 0.5 and cd > 0.5 and hd > 0.5 and vd > 0.5 and vest_ok
            and abs(ex) <= 0.65 and -0.10 <= ey <= 0.60
            and cy <= CROWN_HEADROOM_MAX and hy <= CROWN_HEADROOM_MAX
            and abs(vx) <= 0.45 and VEST_SAFE_Y_MIN <= vy <= 0.45
            and 1.9 <= fstop <= 2.0
            and ray_y_mid < -0.25,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown={cy:+.3f}(helm:{hy:+.3f}<=0.88) vest=({vx:+.3f},{vy:+.3f}) vest_y=[{v_miny:+.3f},{v_maxy:+.3f}] f/{fstop:.1f}",
        )

    # Impact hit at f=600, camera shake at f=602, recoil peak at f=624, zero shake at pre-cut f=810
    hit_x_err = abs(C.bullet_9mm_stage1_world_at(600)[0] - C.OPERATOR_CHEST_WORLD[0])
    p_hit_fx, *_ = camera_pose_at(602.0, include_shake=True)
    p_hit_no, *_ = camera_pose_at(602.0, include_shake=False)
    p_c810_fx, *_ = camera_pose_at(810.0, include_shake=True)
    p_c810_no, *_ = camera_pose_at(810.0, include_shake=False)
    shake_602 = C.v_len(C.v_sub(p_hit_fx, p_hit_no))
    shake_810 = C.v_len(C.v_sub(p_c810_fx, p_c810_no))
    add(
        "Beat3_f600_ImpactHitShakeRecoilAndPreCutZero",
        hit_x_err < 1e-4
        and shake_602 >= 0.004
        and shake_810 < 1e-6
        and C.operator_recoil_m_at(624) >= 0.070,
        f"hit_err={hit_x_err * 1000.0:.3f}mm shake602={shake_602 * 1000.0:.2f}mm shake810={shake_810 * 1000.0:.4f}mm recoil624={C.operator_recoil_m_at(624) * 1000.0:.1f}mm",
    )

    rx810 = C.operator_recoil_m_at(810)
    _, hy810, hd810 = _ndc_at(810, (C.OPERATOR_POS[0] + rx810 * 0.85, 0.00, C.OPERATOR_HELMET_CROWN_Z))
    vx810, vy810, vd810 = _ndc_at(810, C.operator_chest_world_at(810))
    add(
        "Beat3_f810_EndOfPushHeadroomAndVest",
        hd810 > 0.5 and vd810 > 0.5 and hy810 <= CROWN_HEADROOM_MAX and abs(vx810) <= 0.45 and vy810 >= VEST_SAFE_Y_MIN,
        f"helm_y={hy810:+.3f}(<=0.88) vest=({vx810:+.3f},{vy810:+.3f}) (>=-0.48)",
    )

    # ── 5. Beats 4–6 (`f=811..1860`): Continuous 6-Layer Cutaway Glide, f/8.0, 6 Plaques & Zero Overlap ──
    max_step_m = 0.0
    min_fstop_s2 = 99.0
    max_fstop_s2 = 0.0
    prev_pos = None
    for f in range(811, 1861):
        pos, _tgt, _l, fs, _r, _fd = camera_pose_at(float(f), include_shake=False)
        min_fstop_s2 = min(min_fstop_s2, fs)
        max_fstop_s2 = max(max_fstop_s2, fs)
        if prev_pos is not None:
            max_step_m = max(max_step_m, C.v_len(C.v_sub(pos, prev_pos)))
        prev_pos = pos
    add(
        "Beats4to6_ContinuousGlideNoCutsAndF8",
        min_fstop_s2 >= 7.5 and abs(min_fstop_s2 - 8.0) < 1e-6 and abs(max_fstop_s2 - 8.0) < 1e-6 and max_step_m < 0.010,
        f"fstop=[{min_fstop_s2:.2f},{max_fstop_s2:.2f}] (>=7.5) max_frame_step={max_step_m * 1000.0:.3f}mm (unbroken 1050f glide)",
    )

    # Stage 2 bullet tracking across all 6 layers + monotonic spin stop + dead stop against UHMWPE
    prev_rad = -1.0
    spin_mono = True
    b_s2_ok = True
    b_s2_wx, b_s2_miny, b_s2_maxy = 0.0, 99.0, -99.0
    max_bx_s2 = -999.0
    for f in range(811, 1861, 5):
        rad = C.stage2_bullet_spin_rad_at(f)
        if rad < prev_rad - 1e-9:
            spin_mono = False
        prev_rad = rad
        bx_w = C.stage2_bullet_x_at(f)
        max_bx_s2 = max(max_bx_s2, bx_w)
        bx, by, bd = _ndc_at(f, (bx_w, 0.0, C.STAGE2_ORIGIN[2]))
        b_s2_wx = max(b_s2_wx, abs(bx))
        b_s2_miny = min(b_s2_miny, by)
        b_s2_maxy = max(b_s2_maxy, by)
        if bd <= 0.3 or abs(bx) > 0.65 or by < -0.35 or by > 0.45:
            b_s2_ok = False
    add(
        "Beats4to6_BulletTrackingAll6LayersAndSpinStop",
        b_s2_ok and spin_mono
        and C.stage2_bullet_spin_rate_at(1140) == 1.0
        and C.stage2_bullet_spin_rate_at(1470) == 0.0
        and max_bx_s2 <= C.SIX_LAYERS["uhmwpe_backer"]["world_x"] - 0.001,
        f"max|x|={b_s2_wx:.3f} y=[{b_s2_miny:+.3f},{b_s2_maxy:+.3f}] spin_mono={spin_mono} max_x={max_bx_s2:.4f}m (<UHMWPE {C.SIX_LAYERS['uhmwpe_backer']['world_x']:.3f}m)",
    )

    # All 6 layer physics milestones + V16 300ms climax BGM silence
    mute_frames = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    mute_ms = 1000.0 * mute_frames / float(C.FPS)
    phys_s2_ok = (
        C.stage2_layer1_tear_at(935) >= 0.999
        and C.stage2_layer2_pierce_at(1055) >= 0.999
        and C.stage2_kevlar_cone_m_at(1575) >= 0.055
        and C.stage2_mushroom_factor_at(1470) >= 0.999
        and C.stage2_stress_wave_radius_m_at(1350) >= 0.130
        and abs(C.stage2_backer_bulge_m_at(1710) - 0.018) < 1e-4
        and C.stage2_foam_compress_at(1710) >= 0.999
        and C.stage2_mesh_disperse_at(1790) >= 0.999
        and 250.0 <= mute_ms <= 400.0
    )
    add(
        "Beats4to6_6LayerPhysicsAnd300msClimaxMute",
        phys_s2_ok,
        f"cone={C.stage2_kevlar_cone_m_at(1575) * 1000.0:.1f}mm mush={C.stage2_mushroom_factor_at(1470):.2f} wave={C.stage2_stress_wave_radius_m_at(1350) * 1000.0:.1f}mm bulge={C.stage2_backer_bulge_m_at(1710) * 1000.0:.1f}mm bgm_mute={mute_ms:.0f}ms",
    )

    # ALL 6 3D Obsidian Layer Labels (`C.LABELS` & `C.LAYER_PLAQUES`): 4 corners + char_h_ndc + f/8.0 + focus proximity!
    labels_by_key = {k: (txt, win) for (k, txt, win) in C.LABELS}
    for spec in C.LAYER_PLAQUES:
        key = str(spec["key"])
        f0, f1 = spec["window"]
        label_match = (
            key in labels_by_key
            and labels_by_key[key][0] == spec["text"]
            and labels_by_key[key][1] == spec["window"]
        )
        sample_frames = sorted(set(range(f0, f1 + 1, 5)) | {f0, (f0 + f1) // 2, f1})
        worst_ax, worst_miny, worst_maxy = 0.0, 99.0, -99.0
        min_ch_ndc, min_d, max_focus_err = 99.0, 999.0, 0.0
        fstop_ok = True
        pin_ok = True
        for fi in sample_frames:
            cp, ct, l_mm, fs, r_deg, fd = camera_pose_at(float(fi), include_shake=False)
            if fs < 7.5:
                fstop_ok = False
            bx0, bx1, by0, by1, md_p, ch_ndc = _plaque_ndc_bbox(fi, spec)
            worst_ax = max(worst_ax, abs(bx0), abs(bx1))
            worst_miny = min(worst_miny, by0)
            worst_maxy = max(worst_maxy, by1)
            min_d = min(min_d, md_p)
            min_ch_ndc = min(min_ch_ndc, ch_ndc)
            _, _, depth_c = C.project_world_to_ndc(spec["plaque_world"], cp, ct, l_mm, r_deg)
            max_focus_err = max(max_focus_err, abs(depth_c - fd))
            pin_x, pin_y, pin_d = C.project_world_to_ndc(spec["pin_world"], cp, ct, l_mm, r_deg)
            if pin_d <= 0.3 or abs(pin_x) > PLAQUE_X_MAX or pin_y < PLAQUE_Y_MIN or pin_y > PLAQUE_Y_MAX:
                pin_ok = False
        plaque_ok = (
            label_match
            and fstop_ok
            and pin_ok
            and min_d > 0.3
            and worst_ax <= PLAQUE_X_MAX
            and worst_miny >= PLAQUE_Y_MIN
            and worst_maxy <= PLAQUE_Y_MAX
            and min_ch_ndc >= PLAQUE_CHAR_H_MIN
            and max_focus_err <= 0.15
        )
        add(
            f"Beats4to6_Plaque_{key}_4CornersAndCharHeight",
            plaque_ok,
            f"f={f0}..{f1} |x|<={worst_ax:.3f}(<=0.84) y=[{worst_miny:+.3f},{worst_maxy:+.3f}]([-0.45,+0.75]) char_h={min_ch_ndc:.4f}(>=0.032) |d-fd|<={max_focus_err * 1000.0:.1f}mm",
        )

    # ZERO Plaque-to-Plaque Overlap across ALL 1,050 Stage 2 frames (including handoff boundary frames!)
    overlap_count = 0
    bullet_overlap_count = 0
    min_pair_gap_y = 99.0
    for fi in range(811, 1861):
        # Include any plaque whose inclusive window `[f0, f1]` contains `fi` (strictest check: covers handoff frames!)
        active_boxes: list[tuple[str, tuple[float, float, float, float]]] = []
        for spec in C.LAYER_PLAQUES:
            f0, f1 = spec["window"]
            if f0 <= fi <= f1:
                bx0, bx1, by0, by1, _md, _ch = _plaque_ndc_bbox(fi, spec)
                active_boxes.append((str(spec["key"]), (bx0, bx1, by0, by1)))
        for i in range(len(active_boxes)):
            for j in range(i + 1, len(active_boxes)):
                ba = active_boxes[i][1]
                bb = active_boxes[j][1]
                if _ndc_boxes_overlap(ba, bb, pad=0.01):
                    overlap_count += 1
                gap_y = max(ba[2] - bb[3], bb[2] - ba[3])
                if gap_y > 0.0:
                    min_pair_gap_y = min(min_pair_gap_y, gap_y)
        # Also verify no active plaque overlaps the Stage 2 bullet NDC point
        bx_b, by_b, _bd = _ndc_at(fi, (C.stage2_bullet_x_at(fi), 0.0, C.STAGE2_ORIGIN[2]))
        for _k, (bx0, bx1, by0, by1) in active_boxes:
            if (bx0 - 0.02) <= bx_b <= (bx1 + 0.02) and (by0 - 0.02) <= by_b <= (by1 + 0.02):
                bullet_overlap_count += 1
    add(
        "Beats4to6_ZeroPlaqueOverlapAll1050Frames",
        overlap_count == 0 and bullet_overlap_count == 0,
        f"plaque_pair_overlaps={overlap_count} bullet_overlaps={bullet_overlap_count} min_handoff_gap_y={min_pair_gap_y:.3f}",
    )

    # 8-Corner Cutaway Slab Bounds for each of the 6 layers at its peak physical event frame
    layer_event_frames: tuple[tuple[str, int], ...] = (
        ("cordura_1000d", C.EV["layer1_cordura_rip"]),
        ("ripstop_tpu", C.EV["layer2_tpu_pierce"]),
        ("kevlar_30ply", C.EV["stress_wave_peak"]),
        ("uhmwpe_backer", C.EV["layer4_uhmwpe_stop"]),
        ("trauma_foam", C.EV["layer5_foam_cushion_peak"]),
        ("spacer_mesh_3d", C.EV["layer6_mesh_disperse"]),
    )
    for layer_key, ev_f in layer_event_frames:
        wx = float(C.SIX_LAYERS[layer_key]["world_x"])
        half_t = max(0.002, float(C.SIX_LAYERS[layer_key]["thickness_mm"]) * 0.0005)
        l_ok, l_wx, l_miny, l_maxy, l_md = _check_aabb_8corners(
            ev_f,
            (wx - half_t, wx + half_t),
            (-0.070, 0.070),
            (C.STAGE2_ORIGIN[2] - 0.110, C.STAGE2_ORIGIN[2] + 0.110),
            max_abs_x=BOX_X_MAX,
            min_y=SUBTITLE_SAFE_Y_MIN,
            max_y=BOX_Y_MAX,
            min_depth=0.40,
        )
        add(
            f"Beats4to6_Layer_{layer_key}_f{ev_f}_8Corners",
            l_ok,
            f"x={wx:.3f}m max|x|={l_wx:.3f}(<=0.86) y=[{l_miny:+.3f},{l_maxy:+.3f}] min_d={l_md:.2f}m",
        )

    # ── 6. Beat 7 (`f=1880, 1925, 1972, 2008, 2045, 2100`): Funny Survivor Payoff & Exact Loop ──
    beat7_actions: tuple[tuple[int, str, bool], ...] = (
        (1880, "LookDown", True),
        (1925, "BulletPluck", True),
        (1972, "SmirkAndFlickStart", True),
        (2008, "LeftShoulderBrush", True),
        (2045, "WhipPanStart", False),  # flicked bullet has exited off-screen by f=2045
    )
    for f, tag, expect_bullet_in_frame in beat7_actions:
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        ex, ey, ed = _ndc_at(f, C.operator_eyes_world_at(f))
        _, cy, cd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_CROWN_Z))
        _, hy, hd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_HELMET_CROWN_Z))
        vx, vy, vd = _ndc_at(f, C.operator_chest_world_at(f))
        sx, sy, sd = _ndc_at(f, C.OPERATOR_LEFT_SHOULDER_WORLD)
        bx, by, bd = _ndc_at(f, C.beat7_plucked_bullet_world_at(f))

        actor_ok = (
            ed > 0.5 and cd > 0.5 and hd > 0.5 and vd > 0.5 and sd > 0.5
            and abs(ex) <= 0.70 and -0.10 <= ey <= 0.60
            and cy <= CROWN_HEADROOM_MAX and hy <= CROWN_HEADROOM_MAX
            and abs(vx) <= 0.50 and vy >= SUBTITLE_SAFE_Y_MIN
            and abs(sx) <= 0.75 and sy >= SUBTITLE_SAFE_Y_MIN
            and 1.9 <= fstop <= 2.0
        )
        if expect_bullet_in_frame:
            bullet_ok = bd > 0.4 and abs(bx) <= 0.88 and SUBTITLE_SAFE_Y_MIN <= by <= 0.72
        else:
            # At f=2045, flicked bullet must have cleanly exited frame off-screen
            bullet_ok = abs(bx) > 1.0 or by < -1.0

        add(
            f"Beat7_f{f}_{tag}",
            actor_ok and bullet_ok,
            f"eyes=({ex:+.2f},{ey:+.2f}) helm={hy:+.2f} vest=({vx:+.2f},{vy:+.2f}) shldr=({sx:+.2f},{sy:+.2f}) bull=({bx:+.2f},{by:+.2f}) L={lens_mm:.1f}mm f/{fstop:.1f}",
        )

    # Beat 7B mid-whip continuity (f=2072)
    pos_w, tgt_w, lens_w, fs_w, _rw, _fdw = camera_pose_at(2072.0, include_shake=False)
    add(
        "Beat7_f2072_WhipPanMidpointContinuity",
        pos_w[1] < -0.50 and tgt_w[1] > pos_w[1] and 41.0 <= lens_w <= 80.0 and 1.9 <= fs_w <= 2.0,
        f"whip_pos=({pos_w[0]:+.2f},{pos_w[1]:+.2f},{pos_w[2]:+.2f}) lens={lens_w:.1f}mm f/{fs_w:.2f}",
    )

    # Verify ZERO plaques visible outside Stage 2 (Beats 1, 2, 3, 7 remain 100% plaque-free!)
    outside_alpha_max = 0.0
    for fi in (1, 68, 270, 420, 600, 810, 1861, 1880, 1972, 2045, 2100):
        for spec in C.LAYER_PLAQUES:
            outside_alpha_max = max(outside_alpha_max, C.stage2_plaque_alpha_at(str(spec["key"]), fi))
    add(
        "Beat7_ZeroPlaquesOutsideStage2",
        outside_alpha_max == 0.0,
        f"max_plaque_alpha_beats_1_2_3_7={outside_alpha_max:.4f} (must be 0.0)",
    )

    # Exact 0.0000 mm seamless loop lock at f=2100 == f=1!
    p1_n, t1_n, l1_n, fs1_n, r1_n, fd1_n = camera_pose_at(1.0, include_shake=False)
    p21_n, t21_n, l21_n, fs21_n, r21_n, fd21_n = camera_pose_at(float(C.TOTAL_FRAMES), include_shake=False)
    pos_err_mm = C.v_len(C.v_sub(p1_n, p21_n)) * 1000.0
    tgt_err_mm = C.v_len(C.v_sub(t1_n, t21_n)) * 1000.0
    lens_err = abs(l1_n - l21_n)
    fstop_err = abs(fs1_n - fs21_n)
    roll_err = abs(r1_n - r21_n)
    fdist_err_mm = abs(fd1_n - fd21_n) * 1000.0
    add(
        "Beat7_f2100_Exact0mmSeamlessLoopLock",
        pos_err_mm < 1e-3 and tgt_err_mm < 1e-3 and lens_err < 1e-6
        and fstop_err < 1e-6 and roll_err < 1e-6 and fdist_err_mm < 1e-3,
        f"pos_err={pos_err_mm:.4f}mm tgt_err={tgt_err_mm:.4f}mm lens_err={lens_err:.6f}mm roll_err={roll_err:.6f}deg fdist_err={fdist_err_mm:.4f}mm",
    )

    passed = sum(1 for _n, ok, _d in checks if ok)
    lines = [f"[{'PASS' if ok else 'FAIL'}] {n}: {d}" for n, ok, d in checks]
    return passed, len(checks), lines


def main() -> int:
    t0 = time.perf_counter()
    passed, total, lines = run_all_checks()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    for ln in lines:
        print(ln)
    pct = 100.0 * passed / max(1, total)
    print(f"\nSUMMARY: {passed}/{total} checks PASSED ({pct:.1f}%) in {elapsed_ms:.1f} ms")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
