"""
verify_framing.py — Pure-Python V16 7-Beat / 4-Stage Framing, 8-Corner Bounds,
Ray-Clearance & Physics Auditor for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
(60 fps, 2700 frames, 45.0 s, 9:16 Portrait Native 4K).

100% Pure Python (ZERO `bpy` imports), runs in < 0.2 s!
Validates >= 50 deterministic framing, optical, 8-corner AABB, ray-clearance, and physics checks:
  - Global V16: Zero `bpy`, Zero floating plaques (`len(C.LABELS) == 0`), exact `PRE_CUT_FRAMES`,
    strict 180-degree action axis (`max(cam_y) < -0.25 m` across ALL 2700 frames), sensor/roll math match
  - Beat 1A (`f=1, 48, 60`): Glock 19 Gen 5 muzzle, ejection port, tritium sights in hero zone + macro DOF
  - Beat 1B (`f=95, 140`): Front-3/4 SWAT Operator eyes, helmet crown (`<= 0.88`), chest vest (`>= -0.48`),
    ray clearance & incoming `9mm` bullet visible left-to-right
  - Beat 1C (`f=204, 224, 295`): Point-blank chest hit, SWAT recoil, vest 8-corner subtitle clearance
  - Beat 2 (`f=320, 400, 468, 620`): ALL 7 exploded floating layers' 8 bounding corners inside safe bounds
  - Beat 3 (`f=780, 900, 1050, 1170`): Kevlar web impact center + 9mm mushroom + supersonic 7,500 m/s wave
  - Beat 4 (`f=1300, 1420, 1500, 1620`): NIJ ballistic clay dent (`34 mm`) + `44 mm` caliper + 7-layer stack
  - Beat 5A & 5B (`f=1764, 1818, 1944, 1992`): `5.56mm` soft pierce, AR500 steel plate + witness neck/crown
  - Beat 6 (`f=2148, 2178, 2240, 2280`): Level IV SiC ceramic + UHMWPE/Foam/3D-Mesh 8 corners + 320 ms silence
  - Beat 7 (`f=2560, 2620, 2700`): SWAT survivor + cracked plate headroom + exact 0.00 mm loop `f=2700 == f=1`
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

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


def _ray_x_at_y(
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    y_plane: float,
) -> float:
    """Compute X coordinate where 3D sightline ray `cam_pos -> pt` crosses vertical plane `Y = y_plane`."""
    dy = pt[1] - cam_pos[1]
    t = (y_plane - cam_pos[1]) / (dy if abs(dy) > 1e-6 else 1e-6)
    return cam_pos[0] + t * (pt[0] - cam_pos[0])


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


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── 1. Global V16 Architecture, Pure-Python, Sensor & 180-Degree Axis Audit ──
    add("V16_ZeroBpyPurePython", "bpy" not in sys.modules, f"bpy_loaded={'bpy' in sys.modules}")
    add("V16_ZeroPlaqueCompliance", len(C.LABELS) == 0, f"len(C.LABELS)={len(C.LABELS)} (must be 0)")

    expected_cuts = frozenset({84, 198, 300, 720, 1230, 1680, 1875, 2070, 2520})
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

    # Scan ALL 2700 frames for strict 180-degree action axis (camera always on -Y side facing +Y)
    axis_ok = True
    max_cam_y = -999.0
    worst_frame = 1
    for f in range(1, C.TOTAL_FRAMES + 1):
        pos, tgt, _lens, _fs, _roll, fdist = camera_pose_at(float(f), include_shake=False)
        if pos[1] > max_cam_y:
            max_cam_y = pos[1]
            worst_frame = f
        if pos[1] >= -0.25 or tgt[1] <= pos[1] or fdist <= 0.15:
            axis_ok = False
    add(
        "V16_Strict180AxisAll2700Frames",
        axis_ok and max_cam_y < -0.25,
        f"max_cam_y={max_cam_y:+.3f}m at f={worst_frame} (must stay < -0.25m facing +Y across all 2700f)",
    )

    # Verify roll projection symmetry (+90 deg roll rotates world +X into camera -Y, world +Z into +X)
    nx_r, ny_r, d_r = C.project_world_to_ndc((0.10, 0.0, 1.0), (0.0, -1.0, 1.0), (0.0, 0.0, 1.0), 50.0, roll_deg=90.0)
    add(
        "V16_RollProjectionSignConsistency",
        abs(nx_r) < 1e-6 and ny_r < -0.20 and abs(d_r - 1.0) < 1e-6,
        f"roll+90_pt(+0.1,0,1)->ndc=({nx_r:+.4f},{ny_r:+.4f}) d={d_r:.3f}m",
    )

    # ── 2. Beat 1A (`f=1, 48, 60`): Stage 1 Glock 19 Gen 5 Frame-1 Mute Test Macro ──
    sights_world = (-0.69, 0.00, 1.405)
    for f in (1, 48, 60):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        mx, my, md = _ndc_at(f, C.MUZZLE_WORLD)
        ex, ey, ed = _ndc_at(f, C.EJECTION_PORT_WORLD)
        sx, sy, sd = _ndc_at(f, sights_world)
        add(
            f"Beat1A_f{f}_GlockHeroZone",
            md > 0.3 and ed > 0.3 and sd > 0.3
            and abs(mx) <= 0.85 and -0.45 <= my <= 0.65
            and abs(ex) <= 0.85 and -0.45 <= ey <= 0.65
            and abs(sx) <= 0.85 and -0.45 <= sy <= 0.65,
            f"muzzle=({mx:+.3f},{my:+.3f}) eject=({ex:+.3f},{ey:+.3f}) sights=({sx:+.3f},{sy:+.3f})",
        )
        add(
            f"Beat1A_f{f}_MacroDOF",
            lens_mm >= 65.0 and 1.8 <= fstop <= 2.2,
            f"lens={lens_mm:.1f}mm f/{fstop:.2f}",
        )

    # Muzzle flash (f=60), spinning brass eject (f=64), and Frame-1 Glock slide/barrel subtitle clearance
    fl_x, fl_y, fl_d = _ndc_at(60, (-0.55, 0.00, 1.38))
    br_x, br_y, br_d = _ndc_at(64, (-0.70, -0.06, 1.43))
    gl_ok, gl_wx, gl_miny, gl_maxy, _ = _check_aabb_8corners(
        1, (-0.785, -0.600), (-0.017, 0.017), (1.280, 1.408), max_abs_x=0.90, min_y=SUBTITLE_SAFE_Y_MIN,
    )
    add(
        "Beat1A_FlashBrassAndSlideBounds",
        fl_d > 0.3 and br_d > 0.3 and abs(fl_x) <= 0.88 and abs(br_x) <= 0.88
        and SUBTITLE_SAFE_Y_MIN <= fl_y <= 0.65 and SUBTITLE_SAFE_Y_MIN <= br_y <= 0.65 and gl_ok,
        f"flash=({fl_x:+.3f},{fl_y:+.3f}) brass=({br_x:+.3f},{br_y:+.3f}) glock_y=[{gl_miny:+.3f},{gl_maxy:+.3f}]",
    )

    p_gf_fx, *_ = camera_pose_at(62.0, include_shake=True)
    p_gf_no, *_ = camera_pose_at(62.0, include_shake=False)
    p_cut84_fx, *_ = camera_pose_at(84.0, include_shake=True)
    p_cut84_no, *_ = camera_pose_at(84.0, include_shake=False)
    shake_62 = C.v_len(C.v_sub(p_gf_fx, p_gf_no))
    shake_84 = C.v_len(C.v_sub(p_cut84_fx, p_cut84_no))
    add(
        "Beat1A_f62_GunFireShakeAndPreCutZero",
        shake_62 >= 0.002 and shake_84 < 1e-6 and C.glock_slide_travel_m_at(64) >= 0.030,
        f"shake_f62={shake_62 * 1000.0:.2f}mm shake_f84={shake_84 * 1000.0:.3f}mm slide_f64={C.glock_slide_travel_m_at(64) * 1000.0:.1f}mm",
    )

    # ── 3. Beat 1B (`f=95, 140`): Stage 1 Front-3/4 SWAT Standoff + Incoming 9mm ──
    for f in (95, 140):
        pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        ex, ey, ed = _ndc_at(f, C.operator_eyes_world_at(f))
        _, cy, cd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_CROWN_Z))
        _, hy, hd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_HELMET_CROWN_Z))
        vx, vy, vd = _ndc_at(f, C.operator_chest_world_at(f))
        ray_y_mid = _ray_y_at_x(pos, C.operator_chest_world_at(f), 0.70)
        add(
            f"Beat1B_f{f}_SwatEyesCrownChest",
            ed > 0.5 and cd > 0.5 and hd > 0.5 and vd > 0.5
            and abs(ex) <= 0.85 and -0.20 <= ey <= 0.60
            and cy <= CROWN_HEADROOM_MAX and hy <= CROWN_HEADROOM_MAX
            and abs(vx) <= 0.85 and vy >= VEST_SAFE_Y_MIN and vy <= 0.50
            and ray_y_mid < -0.10,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown={cy:+.3f}(helm:{hy:+.3f}) chest=({vx:+.3f},{vy:+.3f}) ray_y={ray_y_mid:+.3f} L={lens_mm:.1f}mm f/{fstop:.1f}",
        )

        bx, by, bd = _ndc_at(f, C.bullet_9mm_stage1_world_at(f))
        add(
            f"Beat1B_f{f}_Incoming9mmVisible",
            bd > 0.4 and abs(bx) <= 0.88 and VEST_SAFE_Y_MIN <= by <= 0.60 and bx < vx,
            f"bullet_9mm=({bx:+.3f},{by:+.3f}) left_of_chest({vx:+.3f}) d={bd:.2f}m",
        )

    b95_x = C.bullet_9mm_stage1_world_at(95)[0]
    b140_x = C.bullet_9mm_stage1_world_at(140)[0]
    b185_x = C.bullet_9mm_stage1_world_at(185)[0]
    add(
        "Beat1B_BulletLeftToRightProgression",
        b95_x < b140_x < b185_x < C.OPERATOR_CHEST_WORLD[0],
        f"x95={b95_x:+.3f}m -> x140={b140_x:+.3f}m -> x185={b185_x:+.3f}m -> chest={C.OPERATOR_CHEST_WORLD[0]:+.3f}m",
    )

    # ── 4. Beat 1C (`f=204, 224, 295`): Point-Blank 9mm Chest Impact & Kinetic Recoil ──
    for f in (204, 224, 295):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        rx = C.operator_recoil_m_at(f)
        ex, ey, ed = _ndc_at(f, C.operator_eyes_world_at(f))
        _, cy, cd = _ndc_at(f, (C.OPERATOR_POS[0] + rx * 0.85, 0.00, C.OPERATOR_CROWN_Z))
        _, hy, hd = _ndc_at(f, (C.OPERATOR_POS[0] + rx * 0.85, 0.00, C.OPERATOR_HELMET_CROWN_Z))
        vx, vy, vd = _ndc_at(f, C.operator_chest_world_at(f))
        cx_w = C.operator_chest_world_at(f)[0]
        vest_ok, v_wx, v_miny, v_maxy, _ = _check_aabb_8corners(
            f, (cx_w - 0.14, cx_w + 0.15), (-0.15, 0.15), (1.18, 1.52),
        )
        add(
            f"Beat1C_f{f}_ImpactRecoilAndVestClearance",
            ed > 0.5 and cd > 0.5 and hd > 0.5 and vd > 0.5 and vest_ok
            and abs(ex) <= 0.55 and -0.10 <= ey <= 0.60
            and cy <= CROWN_HEADROOM_MAX and hy <= CROWN_HEADROOM_MAX
            and abs(vx) <= 0.45 and vy >= VEST_SAFE_Y_MIN and vy <= 0.45
            and 44.0 <= lens_mm <= 52.0 and fstop <= 2.2,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown={cy:+.3f}(helm:{hy:+.3f}) chest=({vx:+.3f},{vy:+.3f}) vest_y=[{v_miny:+.3f},{v_maxy:+.3f}]",
        )

    p_hit_fx, *_ = camera_pose_at(206.0, include_shake=True)
    p_hit_no, *_ = camera_pose_at(206.0, include_shake=False)
    shake_206 = C.v_len(C.v_sub(p_hit_fx, p_hit_no))
    add(
        "Beat1C_VestHitShakeAndRecoilPeak",
        shake_206 >= 0.004 and C.operator_recoil_m_at(224) >= 0.065,
        f"shake_f206={shake_206 * 1000.0:.2f}mm recoil_f224={C.operator_recoil_m_at(224) * 1000.0:.1f}mm",
    )

    # ── 5. Beat 2 (`f=320, 400, 468, 620`): Stage 2 Exploded 7-Layer Floating Bench ──
    for f in (320, 400, 468, 620):
        offs = C.stage2_layer_x_offsets_at(f)
        all_layers_ok = True
        worst_x, worst_miny, worst_maxy, worst_d = 0.0, 99.0, -99.0, 999.0
        for key in C.LAYER_ORDER:
            cx = C.STAGE2_ORIGIN[0] + offs[key]
            half_t = max(0.003, C.SEVEN_LAYERS[key]["thickness_mm"] * 0.0005)
            l_ok, lx, lminy, lmaxy, ld = _check_aabb_8corners(
                f,
                (cx - half_t, cx + half_t),
                (-0.14, +0.14),
                (C.STAGE2_ORIGIN[2] - 0.16, C.STAGE2_ORIGIN[2] + 0.16),
                max_abs_x=0.88,
                min_y=-0.50,
                max_y=0.72,
                min_depth=0.50,
            )
            all_layers_ok = all_layers_ok and l_ok
            worst_x = max(worst_x, lx)
            worst_miny = min(worst_miny, lminy)
            worst_maxy = max(worst_maxy, lmaxy)
            worst_d = min(worst_d, ld)
        add(
            f"Beat2_f{f}_All7Layers8Corners",
            all_layers_ok and len(offs) == 7,
            f"layers=7 max|x|={worst_x:.3f}(<=0.88) y=[{worst_miny:+.3f},{worst_maxy:+.3f}] min_d={worst_d:.2f}m",
        )

    offs_peak = C.stage2_layer_x_offsets_at(468)
    span_468 = offs_peak["spacer_mesh_3d"] - offs_peak["cordura_1000d"]
    add(
        "Beat2_f468_FullExplodeSeparation",
        C.stage2_explode_factor_at(468) >= 0.999 and span_468 >= 0.590,
        f"explode_f468={C.stage2_explode_factor_at(468):.3f} span={span_468 * 1000.0:.1f}mm",
    )

    hl_seq_ok = (
        C.stage2_layer_highlight_at(380)["cordura_1000d"] > 0.5
        and C.stage2_layer_highlight_at(455)["ripstop_tpu"] > 0.5
        and C.stage2_layer_highlight_at(545)["kevlar_30ply"] > 0.5
        and C.stage2_layer_highlight_at(640)["sic_ceramic"] > 0.5
    )
    add(
        "Beat2_SequentialLayerHighlightSweep",
        hl_seq_ok,
        f"cordura={C.stage2_layer_highlight_at(380)['cordura_1000d']:.2f} tpu={C.stage2_layer_highlight_at(455)['ripstop_tpu']:.2f} kevlar={C.stage2_layer_highlight_at(545)['kevlar_30ply']:.2f} sic={C.stage2_layer_highlight_at(640)['sic_ceramic']:.2f}",
    )

    # ── 6. Beat 3 (`f=780, 900, 1050, 1170`): Stage 3 Signature Stress-Wave Macro ──
    for f in (780, 900, 1050, 1170):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        kx, ky, kd = _ndc_at(f, C.STAGE3_ORIGIN)
        bx_w = C.stage3_bullet_x_at(f)
        bx, by, bd = _ndc_at(f, (bx_w, 0.00, C.STAGE3_ORIGIN[2]))
        r = C.stage3_stress_wave_radius_m_at(f)
        wave_ok = True
        w_max_x, w_min_y, w_max_y = 0.0, 99.0, -99.0
        for dy, dz in ((r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)):
            wx, wy, wd = _ndc_at(f, (C.STAGE3_ORIGIN[0], dy, C.STAGE3_ORIGIN[2] + dz))
            w_max_x = max(w_max_x, abs(wx))
            w_min_y = min(w_min_y, wy)
            w_max_y = max(w_max_y, wy)
            if wd <= 0.30 or abs(wx) > 0.78 or wy < -0.56 or wy > 0.65:
                wave_ok = False
        add(
            f"Beat3_f{f}_KevlarBulletAndStressWave",
            kd > 0.3 and bd > 0.3 and wave_ok
            and abs(kx) <= 0.45 and -0.25 <= ky <= 0.45
            and abs(bx) <= 0.45 and -0.25 <= by <= 0.45
            and 68.0 <= lens_mm <= 86.0 and fstop <= 2.6,
            f"web=({kx:+.3f},{ky:+.3f}) 9mm=({bx:+.3f},{by:+.3f}) wave_r={r * 1000.0:.1f}mm y=[{w_min_y:+.3f},{w_max_y:+.3f}]",
        )

    add(
        "Beat3_SupersonicWaveAndConePhysics",
        C.stage3_stress_wave_radius_m_at(786) == 0.0
        and C.stage3_stress_wave_radius_m_at(1050) >= 0.120
        and C.stage3_kevlar_cone_depth_m_at(1170) >= 0.031
        and C.stage3_mushroom_factor_at(1170) >= 0.54,
        f"wave_1050={C.stage3_stress_wave_radius_m_at(1050) * 1000.0:.1f}mm cone_1170={C.stage3_kevlar_cone_depth_m_at(1170) * 1000.0:.1f}mm mush_1170={C.stage3_mushroom_factor_at(1170):.2f}",
    )

    # ── 7. Beat 4 (`f=1300, 1420, 1500, 1620`): Stage 3 Side Cutaway & NIJ Clay 34mm/44mm ──
    for f in (1300, 1420, 1500, 1620):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        dent = C.stage3_clay_dent_m_at(f)
        dx_n, dy_n, dd_n = _ndc_at(f, (C.STAGE3_CLAY_FRONT_X + dent, 0.00, C.STAGE3_ORIGIN[2]))
        c1x, c1y, c1d = _ndc_at(f, (C.STAGE3_CLAY_FRONT_X, 0.00, C.STAGE3_CALIPER_Z))
        c2x, c2y, c2d = _ndc_at(f, (C.STAGE3_CLAY_FRONT_X + C.NIJ_BFD_LIMIT_M, 0.00, C.STAGE3_CALIPER_Z))
        stk_ok, s_wx, s_miny, s_maxy, _ = _check_aabb_8corners(
            f,
            (49.995, C.STAGE3_CLAY_BACK_X),
            (-0.075, +0.075),
            (1.26, C.STAGE3_CALIPER_Z + 0.01),
            max_abs_x=BOX_X_MAX,
            min_y=SUBTITLE_SAFE_Y_MIN,
            max_y=BOX_Y_MAX,
        )
        add(
            f"Beat4_f{f}_ClayDentCaliperAnd7LayerStack",
            dd_n > 0.3 and c1d > 0.3 and c2d > 0.3 and stk_ok
            and abs(dx_n) <= 0.60 and -0.30 <= dy_n <= 0.45
            and abs(c1x) <= 0.78 and abs(c2x) <= 0.78
            and SUBTITLE_SAFE_Y_MIN <= c1y <= 0.68 and SUBTITLE_SAFE_Y_MIN <= c2y <= 0.68
            and lens_mm >= 60.0 and fstop >= 3.0,
            f"dent={dent * 1000.0:.1f}mm({dx_n:+.3f},{dy_n:+.3f}) cal_x=[{c1x:+.3f},{c2x:+.3f}] cal_y={c1y:+.3f} stack_y=[{s_miny:+.3f},{s_maxy:+.3f}]",
        )

    add(
        "Beat4_NIJClay34mmUnder44mmLimit",
        C.stage3_mushroom_factor_at(1350) >= 0.99
        and abs(C.stage3_clay_dent_m_at(1500) - 0.034) < 1e-4
        and abs(C.stage3_clay_dent_m_at(1620) - 0.034) < 1e-4
        and C.STAGE3_CLAY_PEAK_DENT_M < C.NIJ_BFD_LIMIT_M,
        f"mush_1350={C.stage3_mushroom_factor_at(1350):.2f} dent_1500={C.stage3_clay_dent_m_at(1500) * 1000.0:.1f}mm dent_1620={C.stage3_clay_dent_m_at(1620) * 1000.0:.1f}mm < 44.0mm",
    )

    # ── 8. Beat 5A & 5B (`f=1764, 1818, 1944, 1992`): Stage 4A Soft Fail & 4B AR500 Spall ──
    for f in (1764, 1818):
        bx_w = C.stage4a_556_x_at(f)
        bx, by, bd = _ndc_at(f, (bx_w, 0.00, C.STAGE4_SOFT_ORIGIN[2]))
        kx, ky, kd = _ndc_at(f, C.STAGE4_SOFT_ORIGIN)
        add(
            f"Beat5A_f{f}_556SoftKevlarPierce",
            bd > 0.3 and kd > 0.3
            and abs(bx) <= 0.70 and -0.35 <= by <= 0.45
            and abs(kx) <= 0.70 and -0.35 <= ky <= 0.45,
            f"556=({bx:+.3f},{by:+.3f}) x={bx_w:.3f}m soft_kevlar=({kx:+.3f},{ky:+.3f})",
        )
    add(
        "Beat5A_CleanPenetrationPhysics",
        abs(C.stage4a_556_x_at(1764) - 75.000) < 1e-3 and C.stage4a_556_x_at(1818) >= 75.040,
        f"x_pierce={C.stage4a_556_x_at(1764):.3f}m x_exit={C.stage4a_556_x_at(1818):.3f}m",
    )

    for f in (1944, 1992):
        pos, _tgt, _lens, _fs, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        bx_w = C.stage4b_556_x_at(f)
        bx, by, bd = _ndc_at(f, (bx_w, C.STAGE4_STEEL_ORIGIN[1], C.STAGE4_STEEL_ORIGIN[2]))
        sx, sy, sd = _ndc_at(f, C.STAGE4_STEEL_ORIGIN)
        nx, ny, nd = _ndc_at(f, C.STAGE4_MANNEQUIN_NECK_WORLD)
        _, cy, cd = _ndc_at(f, (75.02, C.STAGE4_STEEL_ORIGIN[1], C.STAGE4_MANNEQUIN_CROWN_Z))
        ray_x_y0 = _ray_x_at_y(pos, C.STAGE4_MANNEQUIN_NECK_WORLD, 0.0)
        add(
            f"Beat5B_f{f}_AR500SteelAndWitnessNeck",
            bd > 0.4 and sd > 0.4 and nd > 0.4 and cd > 0.4
            and abs(bx) <= 0.60 and SUBTITLE_SAFE_Y_MIN <= by <= 0.45
            and abs(sx) <= 0.60 and SUBTITLE_SAFE_Y_MIN <= sy <= 0.45
            and abs(nx) <= 0.60 and -0.20 <= ny <= 0.55
            and cy <= CROWN_HEADROOM_MAX
            and pos[1] < -0.45,
            f"steel=({sx:+.3f},{sy:+.3f}) neck=({nx:+.3f},{ny:+.3f}) crown={cy:+.3f} cam_y={pos[1]:+.2f}m ray_x@y0={ray_x_y0:.2f}",
        )

    p_sp_fx, *_ = camera_pose_at(1946.0, include_shake=True)
    p_sp_no, *_ = camera_pose_at(1946.0, include_shake=False)
    shake_1946 = C.v_len(C.v_sub(p_sp_fx, p_sp_no))
    add(
        "Beat5B_SpallTrajectoryAndShake",
        C.stage4b_spall_progress_at(1944) == 0.0
        and 0.35 <= C.stage4b_spall_progress_at(1992) <= 0.55
        and shake_1946 >= 0.002,
        f"spall_1992={C.stage4b_spall_progress_at(1992):.2f} shake_1946={shake_1946 * 1000.0:.2f}mm",
    )

    # ── 9. Beat 6 (`f=2148, 2178, 2240, 2280`): Stage 4C CLIMAX Level IV SiC Ceramic Stack ──
    for f in (2148, 2178, 2240, 2280):
        _pos, _tgt, lens_mm, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        bx_w = C.stage4c_556_x_at(f)
        bx, by, bd = _ndc_at(f, (bx_w, C.STAGE4_CERAMIC_ORIGIN[1], C.STAGE4_CERAMIC_ORIGIN[2]))
        bulge = C.stage4c_uhmwpe_bulge_m_at(f)
        # Full Level IV stack: 10mm SiC + 16mm UHMWPE + 8mm EVA foam + 5mm 3D mesh + backface bulge
        stk_ok, s_wx, s_miny, s_maxy, _ = _check_aabb_8corners(
            f,
            (C.STAGE4C_CERAMIC_FRONT_X - 0.005, C.STAGE4C_UHMWPE_FRONT_X + 0.032 + bulge),
            (C.STAGE4_CERAMIC_ORIGIN[1] - 0.075, C.STAGE4_CERAMIC_ORIGIN[1] + 0.075),
            (C.STAGE4_CERAMIC_ORIGIN[2] - 0.090, C.STAGE4_CERAMIC_ORIGIN[2] + 0.090),
            max_abs_x=BOX_X_MAX,
            min_y=SUBTITLE_SAFE_Y_MIN,
            max_y=BOX_Y_MAX,
        )
        add(
            f"Beat6_f{f}_LevelIVCeramicStack8Corners",
            bd > 0.3 and stk_ok
            and abs(bx) <= 0.55 and -0.35 <= by <= 0.45
            and lens_mm >= 65.0 and fstop <= 2.9,
            f"556=({bx:+.3f},{by:+.3f}) stack_x<={s_wx:.3f} y=[{s_miny:+.3f},{s_maxy:+.3f}] bulge={bulge * 1000.0:.1f}mm f/{fstop:.1f}",
        )

    mute_frames = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    mute_ms = 1000.0 * mute_frames / float(C.FPS)
    p_clx_fx, *_ = camera_pose_at(2180.0, include_shake=True)
    p_clx_no, *_ = camera_pose_at(2180.0, include_shake=False)
    shake_2180 = C.v_len(C.v_sub(p_clx_fx, p_clx_no))
    add(
        "Beat6_Climax320msSilenceDwellAndCatch",
        250.0 <= mute_ms <= 400.0
        and C.stage4c_dwell_factor_at(2168) >= 0.90
        and abs(C.stage4c_uhmwpe_bulge_m_at(2280) - 0.018) < 1e-4
        and shake_2180 >= 0.004,
        f"bgm_mute={mute_frames}f({mute_ms:.0f}ms) dwell_2168={C.stage4c_dwell_factor_at(2168):.2f} bulge_2280={C.stage4c_uhmwpe_bulge_m_at(2280) * 1000.0:.1f}mm shake={shake_2180 * 1000.0:.2f}mm",
    )

    # ── 10. Beat 7 (`f=2560, 2620, 2700`): Stage 1 SWAT Survivor & Exact Seamless Loop ──
    px_w, py_w, pz_w = C.OPERATOR_PLATE_HOLD_WORLD
    for f in (2560, 2620):
        _pos, _tgt, _lens, fstop, _roll, _fd = camera_pose_at(float(f), include_shake=False)
        ex, ey, ed = _ndc_at(f, C.operator_eyes_world_at(f))
        _, cy, cd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_CROWN_Z))
        _, hy, hd = _ndc_at(f, (C.OPERATOR_POS[0], 0.00, C.OPERATOR_HELMET_CROWN_Z))
        plx, ply, pld = _ndc_at(f, C.OPERATOR_PLATE_HOLD_WORLD)
        pl_ok, pl_wx, pl_miny, pl_maxy, _ = _check_aabb_8corners(
            f,
            (px_w - 0.080, px_w + 0.080),
            (py_w - 0.020, py_w + 0.020),
            (pz_w - 0.095, pz_w + 0.095),
            max_abs_x=BOX_X_MAX,
            min_y=-0.535,  # keeps entire 19cm held plate safely above -0.567 subtitle center
            max_y=BOX_Y_MAX,
        )
        add(
            f"Beat7_f{f}_SwatSurvivorAndCrackedPlate",
            ed > 0.5 and cd > 0.5 and hd > 0.5 and pld > 0.5 and pl_ok
            and abs(ex) <= 0.65 and -0.10 <= ey <= 0.60
            and cy <= CROWN_HEADROOM_MAX and hy <= CROWN_HEADROOM_MAX
            and abs(plx) <= 0.65 and ply >= VEST_SAFE_Y_MIN
            and fstop <= 2.8,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown={cy:+.3f}(helm:{hy:+.3f}) plate=({plx:+.3f},{ply:+.3f}) plate_y=[{pl_miny:+.3f},{pl_maxy:+.3f}]",
        )

    # Mid-whip sanity (f=2670)
    pos_whip, tgt_whip, lens_whip, _fs_w, _r_w, _fd_w = camera_pose_at(2670.0, include_shake=False)
    add(
        "Beat7_f2670_SmoothLoopWhipContinuity",
        pos_whip[1] < -0.50 and tgt_whip[1] > pos_whip[1] and 49.0 <= lens_whip <= 85.0,
        f"whip_pos=({pos_whip[0]:+.2f},{pos_whip[1]:+.2f},{pos_whip[2]:+.2f}) lens={lens_whip:.1f}mm",
    )

    # Exact 0.00 mm seamless loop match f=2700 == f=1!
    p1, t1, l1, fs1, r1, fd1 = camera_pose_at(1.0, include_shake=False)
    p27, t27, l27, fs27, r27, fd27 = camera_pose_at(float(C.TOTAL_FRAMES), include_shake=False)
    pos_err_mm = C.v_len(C.v_sub(p1, p27)) * 1000.0
    tgt_err_mm = C.v_len(C.v_sub(t1, t27)) * 1000.0
    lens_err = abs(l1 - l27)
    fstop_err = abs(fs1 - fs27)
    roll_err = abs(r1 - r27)
    fdist_err_mm = abs(fd1 - fd27) * 1000.0
    add(
        "Beat7_f2700_Exact0mmSeamlessLoopMatchFrame1",
        pos_err_mm < 1e-3 and tgt_err_mm < 1e-3 and lens_err < 1e-4
        and fstop_err < 1e-4 and roll_err < 1e-4 and fdist_err_mm < 1e-3,
        f"pos_err={pos_err_mm:.4f}mm tgt_err={tgt_err_mm:.4f}mm lens_err={lens_err:.4f}mm roll_err={roll_err:.4f}deg fdist_err={fdist_err_mm:.4f}mm",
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
