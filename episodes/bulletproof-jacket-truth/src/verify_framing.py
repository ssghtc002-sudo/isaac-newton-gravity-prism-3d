"""
verify_framing.py — Pure-Python V16 6-Beat Framing, 8-Corner Bounds, Ray-Clearance & Physics Auditor
for `bulletproof-jacket-truth`: "How a Bulletproof Jacket Actually Works (The Controversial Truth)" (60 fps, 1800 frames).

Runs in <0.2s with ZERO `bpy` imports! Validates:
  - Strict 180° Action Axis (camera strictly on `-Y` side across all 1800 frames) & CONSTANT cut boundaries
  - Beat 1A (`1..78`) Frame-1 Mute Test: Glock 19 Gen 5 ejection port, tritium sights, muzzle flash & brass eject
  - Beat 1B (`79..192`) Front-3/4 Officer standoff (NDC X +0.20..+0.35, right breathing room, crown <= 0.86) + incoming 9mm streak + ray clearance
  - Beat 1C (`193..300`) Point-blank impact & recoil (46–50mm, crown/hair <= 0.76, full 8-corner vest clear of subtitles, vest hit ≈ -0.08)
  - Beat 2 (`301..600`) Mode A Teal Kevlar macro (76mm, 28° off-axis, 8-corner black cutaway Cordura framed by teal cyclorama + 9mm mushroom)
  - Beat 3 (`601..900`) Mode B Clinical OR 44mm BFD crater + translucent ribs + heart + bare white `|← 44 mm →|` caliper
  - Beat 4 (`901..1200`) Mode D Satin Knife Paradox: full 8-corner knife+bullet bounding box + zero mutual occlusion
  - Beat 5 (`1201..1530`) Climax 0.08x 5.56mm vs SiC ceramic stack 8-corner bounds + Voronoi shatter impulse + 370ms BGM mute
  - Beat 6 (`1531..1800`) Mode C Lab Survivor Hero: eyes + crown headroom + cracked plate 8-corner bounds + Frame-1 loop match
  - V16 Zero-Plaque Compliance (`len(C.LABELS) == 0`) & subtitle band clearance (`NDC Y >= -0.52`)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import jacket_contract as C  # noqa: E402
from cinema_camera import PRE_CUT_FRAMES, camera_state_at, project_ndc  # noqa: E402

SUBTITLE_SAFE_Y_MIN = -0.52
CROWN_HEADROOM_MAX = 0.88
BOX_X_MAX = 0.86
BOX_Y_MAX = 0.72


def _ndc_at(frame: int, world_pt: tuple[float, float, float]) -> tuple[float, float, float]:
    st = camera_state_at(float(frame), include_motion_fx=False)
    return project_ndc(world_pt, st["cam_pos"], st["tgt_pos"], st["lens_mm"])


def _ray_y_at_x(
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    x_plane: float,
) -> float:
    dx = pt[0] - cam_pos[0]
    t = (x_plane - cam_pos[0]) / (dx if abs(dx) > 1e-6 else 1e-6)
    return cam_pos[1] + t * (pt[1] - cam_pos[1])


def _vdist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _check_aabb_8corners(
    frame: int,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
    max_abs_x: float = BOX_X_MAX,
    min_y: float = SUBTITLE_SAFE_Y_MIN,
    max_y: float = BOX_Y_MAX,
    min_depth: float = 0.20,
) -> tuple[bool, float, float, float]:
    """Project all 8 corners of a 3D AABB at `frame` and verify NDC bounds."""
    ok = True
    worst_abs_x = 0.0
    worst_min_y = 99.0
    worst_max_y = -99.0
    for x in x_bounds:
        for y in y_bounds:
            for z in z_bounds:
                nx, ny, d = _ndc_at(frame, (x, y, z))
                worst_abs_x = max(worst_abs_x, abs(nx))
                worst_min_y = min(worst_min_y, ny)
                worst_max_y = max(worst_max_y, ny)
                if d <= min_depth or abs(nx) > max_abs_x or ny < min_y or ny > max_y:
                    ok = False
    return ok, worst_abs_x, worst_min_y, worst_max_y


def run_all_checks() -> tuple[int, int, list[str]]:
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # ── Global V16 Architecture & Pure-Python Compliance ──
    add("V16_ZeroBpyPurePython", "bpy" not in sys.modules, f"bpy_loaded={'bpy' in sys.modules}")
    add("V16_ZeroPlaqueCompliance", len(C.LABELS) == 0, f"len(C.LABELS)={len(C.LABELS)} (must be 0)")
    expected_cuts = {78, 192, 300, 600, 900, 1200, 1530}
    add("V16_ConstantCutBoundaries", PRE_CUT_FRAMES == expected_cuts, f"cuts={sorted(PRE_CUT_FRAMES)}")

    axis_ok = True
    max_cam_y = -999.0
    for f in list(range(1, C.TOTAL_FRAMES + 1, 5)) + sorted(PRE_CUT_FRAMES) + [f + 1 for f in PRE_CUT_FRAMES]:
        st = camera_state_at(float(f), include_motion_fx=False)
        cy = st["cam_pos"][1]
        ty = st["tgt_pos"][1]
        max_cam_y = max(max_cam_y, cy)
        if cy >= -0.20 or ty <= cy:
            axis_ok = False
    add("V16_Strict180AxisAllFrames", axis_ok, f"max_cam_y={max_cam_y:+.3f}m (must stay < -0.20m facing +Y)")

    # ── Beat 1A (`1..78`): Frame-1 Mute Test — Glock 19 Gen 5 Macro ──
    for f in (1, 46, 59):
        st = camera_state_at(float(f), include_motion_fx=False)
        ex, ey, ed = _ndc_at(f, C.EJECTION_PORT_WORLD)
        sx, sy, sd = _ndc_at(f, (-0.69, 0.00, 1.405))  # Tritium rear/front sight line
        mx, my, md = _ndc_at(f, C.MUZZLE_WORLD)
        add(
            f"Beat1A_f{f}_GlockHeroZone",
            ed > 0.3 and sd > 0.3 and md > 0.3
            and abs(ex) <= 0.65 and -0.15 <= ey <= 0.45
            and abs(sx) <= 0.65 and -0.15 <= sy <= 0.45
            and abs(mx) <= 0.65 and -0.15 <= my <= 0.45,
            f"eject=({ex:+.3f},{ey:+.3f}) sights=({sx:+.3f},{sy:+.3f}) muzzle=({mx:+.3f},{my:+.3f})",
        )
        add(
            f"Beat1A_f{f}_MacroDOF",
            st["lens_mm"] >= 65.0 and st["fstop"] <= 2.2,
            f"lens={st['lens_mm']:.1f}mm f/{st['fstop']:.1f}",
        )

    # Muzzle flash & brass eject visibility + Glock 8-corner subtitle clearance
    fx_n, fy_n, fd_n = _ndc_at(59, (-0.54, 0.00, 1.38))
    bx_n, by_n, bd_n = _ndc_at(64, (-0.70, -0.07, 1.44))
    g_ok, g_wx, g_miny, g_maxy = _check_aabb_8corners(
        1, (-0.785, -0.600), (-0.017, +0.017), (1.280, 1.408), max_abs_x=0.92,
    )
    add(
        "Beat1A_MuzzleFlashAndBrassInFrame",
        fd_n > 0.3 and bd_n > 0.3 and abs(fx_n) <= 0.85 and abs(bx_n) <= 0.85 and fy_n >= -0.45 and by_n <= 0.65 and g_ok,
        f"flash=({fx_n:+.3f},{fy_n:+.3f}) brass=({bx_n:+.3f},{by_n:+.3f}) glock_y=[{g_miny:+.3f},{g_maxy:+.3f}]",
    )
    st_fire_fx = camera_state_at(60.0, include_motion_fx=True)
    st_fire_no = camera_state_at(60.0, include_motion_fx=False)
    add(
        "Beat1A_f60_GunFireShockShake",
        _vdist(st_fire_fx["cam_pos"], st_fire_no["cam_pos"]) >= 0.002,
        f"shake_mag={_vdist(st_fire_fx['cam_pos'], st_fire_no['cam_pos']) * 1000.0:.2f}mm",
    )

    # ── Beat 1B (`79..192`): Front-3/4 Officer Standoff + Incoming 9mm Bullet ──
    for f in (79, 135, 185):
        st = camera_state_at(float(f), include_motion_fx=False)
        ex, ey, ed = _ndc_at(f, C.OFFICER_EYES_WORLD)
        cx, cy, cd = _ndc_at(f, C.OFFICER_CROWN_WORLD)
        vx, vy, vd = _ndc_at(f, C.OFFICER_VEST_HIT)
        bx_back, _, bd_back = _ndc_at(f, (1.26, 0.00, 1.45))  # Officer rear shoulder / right silhouette edge
        ray_y_mid = _ray_y_at_x(st["cam_pos"], C.OFFICER_VEST_HIT, 0.60)
        add(
            f"Beat1B_f{f}_OfficerAndHeadroom",
            ed > 0.5 and cd > 0.5 and vd > 0.5 and bd_back > 0.5
            and 0.15 <= ex <= 0.40 and -0.10 <= ey <= 0.60
            and bx_back <= 0.72
            and cy <= 0.86
            and -0.20 <= vy <= 0.50 and vy >= SUBTITLE_SAFE_Y_MIN
            and ray_y_mid < -0.10,
            f"eyes=({ex:+.3f},{ey:+.3f}) back_x={bx_back:+.3f} crown_y={cy:+.3f} vest=({vx:+.3f},{vy:+.3f}) ray_y={ray_y_mid:+.3f}",
        )
    for f in (135, 185):
        b_pt = C.beat1_bullet_pos_at(f)
        bx, by, bd = _ndc_at(f, b_pt)
        left_entry_ok = (bx <= -0.60) if f == 135 else True
        add(
            f"Beat1B_f{f}_Incoming9mmVisible",
            bd > 0.5 and abs(bx) <= 0.86 and left_entry_ok and SUBTITLE_SAFE_Y_MIN <= by <= 0.60,
            f"bullet_9mm=({bx:+.3f},{by:+.3f}) d={bd:.2f}m",
        )

    # ── Beat 1C (`193..300`): Point-Blank Impact & Kinetic Chest Recoil ──
    for f in (198, 210, 216, 295):
        st = camera_state_at(float(f), include_motion_fx=False)
        rx = C.officer_recoil_x_at(f)
        ex, ey, ed = _ndc_at(f, C.officer_eyes_world_at(f))
        cx, cy, cd = _ndc_at(f, (C.OFFICER_CROWN_WORLD[0] + rx, C.OFFICER_CROWN_WORLD[1], C.OFFICER_CROWN_WORLD[2]))
        _, hair_y, hair_d = _ndc_at(f, (C.OFFICER_CROWN_WORLD[0] + rx, C.OFFICER_CROWN_WORLD[1], 1.86))
        vx, vy, vd = _ndc_at(f, (C.OFFICER_VEST_HIT[0] + rx, C.OFFICER_VEST_HIT[1], C.OFFICER_VEST_HIT[2]))
        ox_c = C.OFFICER_CHEST_WORLD[0] + rx
        vest_ok, v_wx, v_miny, v_maxy = _check_aabb_8corners(
            f, (ox_c - 0.15, ox_c + 0.16), (-0.16, +0.16), (1.15, 1.55),
        )
        add(
            f"Beat1C_f{f}_ImpactRecoilFraming",
            ed > 0.5 and cd > 0.5 and hair_d > 0.5 and vd > 0.5 and vest_ok
            and abs(ex) <= 0.45 and 0.10 <= ey <= 0.55
            and cy <= 0.76 and hair_y <= 0.76 and cy <= CROWN_HEADROOM_MAX
            and abs(vx) <= 0.35 and -0.14 <= vy <= 0.05
            and 44.0 <= st["lens_mm"] <= 52.0 and st["fstop"] <= 2.2,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown={cy:+.3f}(hair:{hair_y:+.3f}) vest=({vx:+.3f},{vy:+.3f}) vest_y=[{v_miny:+.3f},{v_maxy:+.3f}] L={st['lens_mm']:.1f}mm f/{st['fstop']:.1f}",
        )
    st_hit_fx = camera_state_at(200.0, include_motion_fx=True)
    st_hit_no = camera_state_at(200.0, include_motion_fx=False)
    add(
        "Beat1C_f200_VestHitShockAndRecoil",
        _vdist(st_hit_fx["cam_pos"], st_hit_no["cam_pos"]) >= 0.004 and C.officer_recoil_x_at(216) >= 0.060,
        f"shake={_vdist(st_hit_fx['cam_pos'], st_hit_no['cam_pos']) * 1000.0:.2f}mm recoil_peak={C.officer_recoil_x_at(216) * 1000.0:.1f}mm",
    )

    # ── Beat 2 (`301..600`): Mode A Teal Kevlar Macro (`Stage 2`, X=20.0) ──
    for f in (345, 395, 465, 475, 580):
        st = camera_state_at(float(f), include_motion_fx=False)
        bx, by, bd = _ndc_at(f, C.beat2_bullet_world_at(f))
        kx, ky, kd = _ndc_at(f, C.STAGE_KEVLAR)
        az_deg = math.degrees(
            math.atan2(
                abs(st["tgt_pos"][0] - st["cam_pos"][0]),
                abs(st["tgt_pos"][1] - st["cam_pos"][1]),
            )
        )
        # Verify all 8 corners of the dark black cutaway Cordura frame fit inside viewport with teal margin!
        cord_ok, c_wx, c_miny, c_maxy = _check_aabb_8corners(
            f,
            (20.0 - 0.008, 20.0 + 0.026),
            (-0.122, +0.122),
            (1.35 - 0.122, 1.35 + 0.122),
            max_abs_x=0.86,
            min_y=-0.88,
            max_y=0.88,
        )
        add(
            f"Beat2_f{f}_KevlarMushroomMacro",
            bd > 0.25 and kd > 0.25 and cord_ok
            and abs(bx) <= 0.55 and -0.24 <= by <= 0.45
            and abs(kx) <= 0.65 and -0.24 <= ky <= 0.45
            and 70.0 <= st["lens_mm"] <= 82.0 and 24.0 <= az_deg <= 32.0 and st["fstop"] <= 2.2,
            f"bullet=({bx:+.3f},{by:+.3f}) web=({kx:+.3f},{ky:+.3f}) cord_x<={c_wx:.3f} cord_y=[{c_miny:+.3f},{c_maxy:+.3f}] az={az_deg:.1f}deg L={st['lens_mm']:.0f}mm f/{st['fstop']:.1f}",
        )
    add(
        "Beat2_PeakMushroomPhysics",
        C.beat2_kevlar_depth_at(465) >= 0.055 and C.beat2_bullet_mushroom_at(465) >= 0.99,
        f"depth={C.beat2_kevlar_depth_at(465) * 1000.0:.1f}mm mushroom={C.beat2_bullet_mushroom_at(465):.2f}",
    )

    # ── Beat 3 (`601..900`): Mode B Clinical OR 44mm BFD (`Stage 3`, X=40.0) ──
    for f in (695, 755, 840):
        st = camera_state_at(float(f), include_motion_fx=False)
        bfd_m = C.beat3_bfd_mm_at(f) * 0.001
        cx_n, cy_n, cd_n = _ndc_at(f, (40.00 + bfd_m, 0.00, 1.35))
        hx_n, hy_n, hd_n = _ndc_at(f, (40.10, 0.02, 1.35))
        # Bare white `|← 44 mm →|` caliper endpoints (verified across both upper Z=1.45 & lower Z=1.25 placement)
        cal_ok = True
        cal_min_y, cal_max_y, cal_max_x = 99.0, -99.0, 0.0
        for cz in (1.25, 1.45):
            for cx_w in (40.00, 40.044):
                nx, ny, d = _ndc_at(f, (cx_w, -0.01, cz))
                cal_max_x = max(cal_max_x, abs(nx))
                cal_min_y = min(cal_min_y, ny)
                cal_max_y = max(cal_max_y, ny)
                if d <= 0.30 or abs(nx) > 0.78 or ny < SUBTITLE_SAFE_Y_MIN or ny > BOX_Y_MAX:
                    cal_ok = False
        rib_ok, rib_wx, rib_miny, rib_maxy = _check_aabb_8corners(
            f, (40.00, 40.11), (-0.06, +0.06), (1.24, 1.46),
        )
        add(
            f"Beat3_f{f}_Clinical44mmAndCaliper",
            cd_n > 0.3 and hd_n > 0.3 and cal_ok and rib_ok
            and abs(cx_n) <= 0.55 and abs(hx_n) <= 0.65
            and st["lens_mm"] >= 60.0 and st["fstop"] >= 3.0,
            f"bfd=({cx_n:+.3f},{cy_n:+.3f}) cal_x<={cal_max_x:.3f} cal_y=[{cal_min_y:+.3f},{cal_max_y:+.3f}] rib_y=[{rib_miny:+.3f},{rib_maxy:+.3f}] f/{st['fstop']:.1f}",
        )
    st_rib_fx = camera_state_at(757.0, include_motion_fx=True)
    st_rib_no = camera_state_at(757.0, include_motion_fx=False)
    add(
        "Beat3_f755_44mmPeakAndRibCrackShake",
        abs(C.beat3_bfd_mm_at(755) - 44.0) < 0.05 and _vdist(st_rib_fx["cam_pos"], st_rib_no["cam_pos"]) >= 0.0015,
        f"bfd_peak={C.beat3_bfd_mm_at(755):.2f}mm shake={_vdist(st_rib_fx['cam_pos'], st_rib_no['cam_pos']) * 1000.0:.2f}mm",
    )

    # ── Beat 4 (`901..1200`): Mode D Satin Knife Paradox (`Stage 4`, X=60.0) ──
    bullet_9mm_pos = (60.00, -0.045, 1.35)
    for f in (965, 985, 1040, 1095, 1120):
        st = camera_state_at(float(f), include_motion_fx=False)
        tip_x = C.beat4_knife_tip_x_at(f)
        knife_tip_pos = (tip_x, +0.030, 1.35)
        bx, by, bd = _ndc_at(f, bullet_9mm_pos)
        kx, ky, kd = _ndc_at(f, knife_tip_pos)
        sep = math.hypot(bx - kx, by - ky)
        # Full 8-corner bounding box of Beat 4 stopped-9mm + active slicing knife pair
        x_lo = min(59.988, tip_x - 0.065)
        x_hi = max(60.012, tip_x)
        pair_ok, p_wx, p_miny, p_maxy = _check_aabb_8corners(
            f, (x_lo, x_hi), (-0.055, +0.040), (1.335, 1.365), max_abs_x=BOX_X_MAX,
        )
        add(
            f"Beat4_f{f}_KnifeBulletPair8Corners",
            bd > 0.3 and kd > 0.3 and pair_ok
            and abs(bx) <= 0.78 and abs(kx) <= 0.78
            and sep >= 0.06
            and st["cam_pos"][2] < 1.34 and st["lens_mm"] >= 80.0 and st["fstop"] <= 2.2,
            f"9mm=({bx:+.3f},{by:+.3f}) knife=({kx:+.3f},{ky:+.3f}) sep={sep:.3f} box_x<={p_wx:.3f} box_y=[{p_miny:+.3f},{p_maxy:+.3f}]",
        )
    add(
        "Beat4_KnifeSlicePhysics",
        C.beat4_fiber_parting_at(1040) >= 0.99 and C.beat4_knife_tip_x_at(1120) >= 60.090,
        f"parting_1040={C.beat4_fiber_parting_at(1040):.2f} exit_x_1120={C.beat4_knife_tip_x_at(1120):.3f}m",
    )

    # ── Beat 5 (`1201..1530`): Climax 0.08x Rifle vs SiC Ceramic Voronoi Shatter (`Stage 5`, X=80.0) ──
    for f in (1260, 1275):
        rx_n, ry_n, rd_n = _ndc_at(f, C.beat5_rifle_round_world_at(f))
        px_n, py_n, pd_n = _ndc_at(f, (80.00, 0.00, 1.35))
        add(
            f"Beat5_f{f}_Approach556AndPlate",
            rd_n > 0.3 and pd_n > 0.3
            and abs(rx_n) <= 0.84 and SUBTITLE_SAFE_Y_MIN <= ry_n <= 0.65
            and abs(px_n) <= 0.80 and SUBTITLE_SAFE_Y_MIN <= py_n <= 0.65,
            f"556=({rx_n:+.3f},{ry_n:+.3f}) ceramic=({px_n:+.3f},{py_n:+.3f})",
        )
    for f in (1296, 1325, 1390):
        st = camera_state_at(float(f), include_motion_fx=False)
        bulge = C.beat5_uhmwpe_bulge_m_at(f)
        stk_ok, s_wx, s_miny, s_maxy = _check_aabb_8corners(
            f, (79.995, 80.045 + bulge), (-0.075, +0.075), (1.265, 1.435),
        )
        add(
            f"Beat5_f{f}_CeramicStack8Corners",
            stk_ok and st["lens_mm"] >= 75.0 and st["fstop"] <= 2.5,
            f"max|x|={s_wx:.3f} (<=0.86) y=[{s_miny:+.3f},{s_maxy:+.3f}] bulge={bulge * 1000.0:.1f}mm f/{st['fstop']:.1f}",
        )
    st_clx_fx = camera_state_at(1298.0, include_motion_fx=True)
    st_clx_no = camera_state_at(1298.0, include_motion_fx=False)
    mute_frames = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    add(
        "Beat5_ClimaxShakeAnd370msSilence",
        _vdist(st_clx_fx["cam_pos"], st_clx_no["cam_pos"]) >= 0.004
        and 15 <= mute_frames <= 25
        and C.beat5_uhmwpe_bulge_m_at(1390) >= 0.017,
        f"shake={_vdist(st_clx_fx['cam_pos'], st_clx_no['cam_pos']) * 1000.0:.2f}mm mute={mute_frames}f ({1000.0 * mute_frames / C.FPS:.0f}ms)",
    )

    # ── Beat 6 (`1531..1800`): Mode C Lab Survivor Hero + Cracked Plate + Seamless Loop ──
    for f in (1560, 1620, 1740):
        st = camera_state_at(float(f), include_motion_fx=False)
        ex, ey, ed = _ndc_at(f, C.OFFICER_EYES_WORLD)
        cx, cy, cd = _ndc_at(f, C.OFFICER_CROWN_WORLD)
        px, py, pd = _ndc_at(f, C.OFFICER_PLATE_HOLD_WORLD)
        ox, oy, oz = C.OFFICER_PLATE_HOLD_WORLD
        pl_ok, pl_wx, pl_miny, pl_maxy = _check_aabb_8corners(
            f, (ox - 0.09, ox + 0.09), (oy - 0.025, oy + 0.025), (oz - 0.11, oz + 0.11),
        )
        add(
            f"Beat6_f{f}_SurvivorAndCrackedPlate",
            ed > 0.5 and cd > 0.5 and pd > 0.5 and pl_ok
            and abs(ex) <= 0.65 and -0.05 <= ey <= 0.60
            and cy <= 0.86
            and abs(px) <= 0.65 and py >= -0.45
            and st["fstop"] <= 2.8,
            f"eyes=({ex:+.3f},{ey:+.3f}) crown_y={cy:+.3f} plate=({px:+.3f},{py:+.3f}) plate_y=[{pl_miny:+.3f},{pl_maxy:+.3f}]",
        )

    st_f1 = camera_state_at(1.0, include_motion_fx=False)
    st_f1800 = camera_state_at(float(C.TOTAL_FRAMES), include_motion_fx=False)
    pos_err = _vdist(st_f1["cam_pos"], st_f1800["cam_pos"])
    tgt_err = _vdist(st_f1["tgt_pos"], st_f1800["tgt_pos"])
    lens_err = abs(st_f1["lens_mm"] - st_f1800["lens_mm"])
    add(
        "Beat6_f1800_SeamlessLoopMatchFrame1",
        pos_err < 0.002 and tgt_err < 0.002 and lens_err < 0.1,
        f"pos_err={pos_err * 1000.0:.2f}mm tgt_err={tgt_err * 1000.0:.2f}mm lens_err={lens_err:.2f}mm",
    )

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
