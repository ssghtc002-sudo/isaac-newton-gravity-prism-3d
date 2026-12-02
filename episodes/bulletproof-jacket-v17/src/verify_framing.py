"""
verify_framing.py — Pure-Python 9:16 Framing, 8-Corner Bounds & 3D Ray-Plane Clearance QA
for `bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet"
(60 fps, 2,280 frames, 38.0 s, 9:16 Portrait Native 4K).

100% Pure Python (ZERO `bpy` imports), runs in < 0.2 s, exits `0` when 100% PASSED!
Verifies across ALL 13 sub-shots (start/mid/end + full `step=5` sweep across `1..2280`):
  1. Strict 180-degree action axis: `cam_y <= -0.32 m` across all frames (with & without shake).
  2. Exact seamless loop lock: `camera_pose_at(TOTAL_FRAMES) == camera_pose_at(1)` (`< 1e-6`).
  3. Hero target framing: `NDC Y in [-0.24, +0.60]`, strictly clear of subtitle zone (`NDC Y >= -0.52`).
  4. Stage 1 Defender 8-corner chest/head bounding box (`|NDC X| <= 0.88`, `NDC Y >= -0.52`)
     and crown headroom (`NDC Y <= 0.88`).
  5. Stage 2 active layer / projectile / heart 8-corner bounding box stays visible & clear of subtitles.
  6. 3D ray-plane clearance (`_ray_y_at_x`) confirming ZERO Stage 1 crates (`Y >= 2.2 m`) or
     Stage 2 backdrops (`Y >= 1.2 m`) intersect camera-to-hero sightlines.
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bpj_contract as C  # noqa: E402
from cinema_camera import (  # noqa: E402
    IMPACT_SHAKE_WINDOWS,
    camera_shake_offset_at,
    collect_camera_keyframes,
)

# ── V17 Portrait 9:16 Framing & Clearance Thresholds ──
MAX_CAM_Y_180_AXIS = -0.32
HERO_NDC_Y_MIN = -0.24
HERO_NDC_Y_MAX = 0.60
SUBTITLE_SAFE_Y_MIN = -0.52
DEFENDER_BOX_ABS_X_MAX = 0.88
DEFENDER_CROWN_Y_MAX = 0.88
STAGE2_BOX_ABS_X_MAX = 0.90
MIN_CAMERA_DEPTH_M = 0.25

STAGE1_CRATE_Y_MIN = 2.20
STAGE2_BACKDROP_Y_MIN = 1.20

STAGE1_SUBSHOTS: frozenset[str] = frozenset({"1A", "1B", "1C", "6A", "6B"})
STAGE2_SUBSHOTS: frozenset[str] = frozenset({"2A", "2B", "3A", "3B", "4A", "4B", "5A", "5B"})


def _ray_y_at_x(
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    x_plane: float,
) -> float:
    """
    Compute the Y coordinate where the 3D sightline ray `cam_pos -> pt` crosses vertical
    plane `X = x_plane`. If the ray is parallel to the plane (`|dx| < 1e-6`), returns
    `max(cam_pos[1], pt[1])` (worst-case Y along the segment).
    """
    dx = pt[0] - cam_pos[0]
    if abs(dx) < 1e-6:
        return max(cam_pos[1], pt[1])
    t = (x_plane - cam_pos[0]) / dx
    t = max(0.0, min(1.0, t))
    return cam_pos[1] + t * (pt[1] - cam_pos[1])


def _ray_max_y_along_segment(
    cam_pos: tuple[float, float, float],
    hero_pt: tuple[float, float, float],
    extra_x_planes: tuple[float, ...] = (),
) -> float:
    """
    Sample `_ray_y_at_x` across intermediate X-planes spanning `[cam_pos[0], hero_pt[0]]`
    (plus any relevant stage obstacle X-planes inside that span) and return max ray Y.
    """
    x0, x1 = cam_pos[0], hero_pt[0]
    lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
    planes = [
        x0 + (x1 - x0) * frac for frac in (0.0, 0.25, 0.50, 0.75, 1.0)
    ]
    for xp in extra_x_planes:
        if lo <= xp <= hi:
            planes.append(xp)
    return max(_ray_y_at_x(cam_pos, hero_pt, xp) for xp in planes)


def _project_at(
    frame: float,
    world_pt: tuple[float, float, float],
) -> tuple[float, float, float]:
    cam, tgt, lens_mm, _fstop, _fdist = C.camera_pose_at(frame)
    return C.project_world_to_ndc(world_pt, cam, tgt, lens_mm)


def _check_aabb_8corners(
    frame: float,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
    max_abs_x: float,
    min_y: float = SUBTITLE_SAFE_Y_MIN,
    max_y: float = 0.92,
    min_depth: float = MIN_CAMERA_DEPTH_M,
) -> tuple[bool, float, float, float, float]:
    """Project all 8 corners of a 3D AABB at `frame` and check NDC bounds & positive depth."""
    ok = True
    worst_abs_x = 0.0
    worst_min_y = 99.0
    worst_max_y = -99.0
    worst_min_d = 999.0
    for bx in x_bounds:
        for by in y_bounds:
            for bz in z_bounds:
                nx, ny, depth = _project_at(frame, (bx, by, bz))
                worst_abs_x = max(worst_abs_x, abs(nx))
                worst_min_y = min(worst_min_y, ny)
                worst_max_y = max(worst_max_y, ny)
                worst_min_d = min(worst_min_d, depth)
                if (
                    depth <= min_depth
                    or abs(nx) > max_abs_x
                    or ny < min_y
                    or ny > max_y
                ):
                    ok = False
    return ok, worst_abs_x, worst_min_y, worst_max_y, worst_min_d


def _stage2_active_aabb(
    subshot: str,
    frame: float,
) -> tuple[str, tuple[float, float], tuple[float, float], tuple[float, float]]:
    """
    Return `(label, x_bounds, y_bounds, z_bounds)` for the active Stage 2 hero armor
    layer, projectile, or beating heart in `subshot` at `frame`.
    """
    zc = C.STAGE2_CENTER_Z
    if subshot == "2A":
        bx = C.stage2_rifle_bullet_world_at(frame)[0]
        # Active Cordura/Ceramic strike interface + incoming 7.62mm rifle round
        return (
            "Cordura+7.62mm",
            (min(bx - 0.006, C.LAYER_X["cordura_shell"]), max(bx + 0.006, C.LAYER_X["ceramic_plate"])),
            (-0.015, 0.015),
            (zc - 0.024, zc + 0.024),
        )
    if subshot == "2B":
        bx = C.stage2_rifle_bullet_world_at(frame)[0]
        # Shattering Boron-Carbide ceramic tile + flattening copper slug
        return (
            "Ceramic+Slug",
            (min(bx - 0.005, C.LAYER_X["ceramic_plate"] - 0.004), max(bx + 0.005, C.LAYER_X["ceramic_plate"] + 0.006)),
            (-0.016, 0.016),
            (zc - 0.026, zc + 0.026),
        )
    if subshot == "3A":
        bx = C.stage2_rifle_bullet_world_at(frame)[0]
        # 30-ply golden Kevlar shockwave impact zone + mushroomed slug
        return (
            "Kevlar30Ply+Slug",
            (min(bx - 0.005, C.LAYER_X["kevlar_weave"] - 0.004), max(bx + 0.005, C.LAYER_X["kevlar_weave"] + 0.008)),
            (-0.018, 0.018),
            (zc - 0.028, zc + 0.028),
        )
    if subshot == "3B":
        bx = C.stage2_rifle_bullet_world_at(frame)[0]
        # Rear-3/4 Kevlar + UHMWPE catcher's-mitt cone & dead-stop slug
        return (
            "CatcherMitt+Slug",
            (C.LAYER_X["kevlar_weave"], max(bx + 0.005, C.LAYER_X["uhmwpe_backer"] + 0.008)),
            (-0.018, 0.018),
            (zc - 0.028, zc + 0.028),
        )
    if subshot in ("4A", "4B"):
        # Trauma foam bulge + sternum/ribs + NIH HRA beating heart
        return (
            "Foam+Ribs+Heart",
            (C.LAYER_X["trauma_foam"], C.LAYER_X["beating_heart"] + 0.008),
            (-0.018, 0.018),
            (zc - 0.032, zc + 0.032),
        )
    if subshot == "5A":
        # Exposed soft Kevlar impact zone at 9mm lane (plus 9mm bullet once on-screen at impact)
        x0 = C.LAYER_X["kevlar_weave"] - 0.005
        x1 = C.LAYER_X["kevlar_weave"] + 0.015
        if frame >= C.EV["pistol_9mm_hit"]:
            px = C.pistol_9mm_world_at(frame)[0]
            x0 = min(x0, px - 0.005)
            x1 = max(x1, px + 0.005)
        return (
            "SoftKevlar+9mm",
            (x0, x1),
            (-0.016, 0.016),
            (C.PISTOL_9MM_Z - 0.024, C.PISTOL_9MM_Z + 0.024),
        )
    # 5B: Ultra-macro Kevlar yarn gap + piercing Chef Knife tip
    x0 = C.LAYER_X["kevlar_weave"] - 0.004
    x1 = C.LAYER_X["kevlar_weave"] + 0.022
    if C.EV["knife_part_threads"] <= frame <= 1985:
        kx = C.chef_knife_tip_world_at(frame)[0]
        x0 = min(x0, kx - 0.004)
        x1 = max(x1, min(kx + 0.003, C.LAYER_X["kevlar_weave"] + 0.032))
    return (
        "YarnGap+KnifeTip",
        (x0, x1),
        (-0.012, 0.012),
        (C.CHEF_KNIFE_Z - 0.018, C.CHEF_KNIFE_Z + 0.018),
    )


def run_all_checks() -> tuple[bool, list[str]]:
    lines: list[str] = []
    failures: list[str] = []

    def record_global(name: str, ok: bool, detail: str) -> None:
        tag = "PASS" if ok else "FAIL"
        lines.append(f"  [{tag}] {name:<36} {detail}")
        if not ok:
            failures.append(f"{name}: {detail}")

    lines.append("=" * 98)
    lines.append(
        f"RAY-VERIFIED FRAMING QA — {C.EPISODE_SLUG} "
        f"({C.TOTAL_FRAMES}f @ {C.FPS}fps, {C.DURATION_S:.1f}s, 9:16 VERTICAL)"
    )
    lines.append("=" * 98)

    # ── 1. Global Checks (Zero bpy, Loop Lock, 180-Deg Axis, Hard-Cut Schedule, Shake) ──
    record_global(
        "ZeroBpyPurePython",
        "bpy" not in sys.modules,
        f"bpy_loaded={'bpy' in sys.modules}",
    )

    # Exact seamless loop lock: camera_pose_at(TOTAL_FRAMES) == camera_pose_at(1) (< 1e-6)
    p1, t1, l1, fs1, fd1 = C.camera_pose_at(1)
    pN, tN, lN, fsN, fdN = C.camera_pose_at(C.TOTAL_FRAMES)
    loop_err = max(
        max(abs(a - b) for a, b in zip(p1, pN)),
        max(abs(a - b) for a, b in zip(t1, tN)),
        abs(l1 - lN),
        abs(fs1 - fsN),
        abs(fd1 - fdN),
    )
    record_global(
        "ExactLoopLock_f2280_eq_f1",
        loop_err < 1e-6,
        f"max_err={loop_err:.2e} (< 1e-6 across cam/tgt/lens/fstop/fdist)",
    )

    # Full step=5 sweep (+ endpoints + all subshot start/mid/end) for 180-deg axis & hero target NDC
    sweep_frames = sorted(
        set(range(1, C.TOTAL_FRAMES + 1, 5))
        | {1, C.TOTAL_FRAMES}
        | {f for f0, f1 in C.SUBSHOTS.values() for f in (f0, (f0 + f1) // 2, f1)}
        | {f for fc in C.HARD_CUT_PRE_FRAMES for f in (fc, fc + 1)}
    )

    max_cam_y = -999.0
    worst_y_frame = 1
    axis_ok = True
    hero_sweep_ok = True
    hero_min_ny, hero_max_ny = 99.0, -99.0
    min_sweep_depth = 999.0

    for f in sweep_frames:
        cam, tgt, lens_mm, _fs, fdist = C.camera_pose_at(float(f))
        sx, sy, sz = camera_shake_offset_at(float(f))
        cy_shaken = cam[1] + sy
        cy_worst = max(cam[1], cy_shaken)
        if cy_worst > max_cam_y:
            max_cam_y = cy_worst
            worst_y_frame = f
        if cy_worst > MAX_CAM_Y_180_AXIS or tgt[1] <= cy_worst or fdist <= MIN_CAMERA_DEPTH_M:
            axis_ok = False

        nx, ny, depth = C.project_world_to_ndc(tgt, cam, tgt, lens_mm)
        hero_min_ny = min(hero_min_ny, ny)
        hero_max_ny = max(hero_max_ny, ny)
        min_sweep_depth = min(min_sweep_depth, depth)
        if not (
            abs(nx) <= 0.85
            and HERO_NDC_Y_MIN <= ny <= HERO_NDC_Y_MAX
            and ny >= SUBTITLE_SAFE_Y_MIN
            and depth > MIN_CAMERA_DEPTH_M
        ):
            hero_sweep_ok = False

    record_global(
        "Strict180Axis_cam_y_le_neg0.32",
        axis_ok and max_cam_y <= MAX_CAM_Y_180_AXIS,
        f"max_cam_y={max_cam_y:+.4f}m at f={worst_y_frame} (limit <= {MAX_CAM_Y_180_AXIS:.2f}m, {len(sweep_frames)} frames)",
    )
    record_global(
        "HeroTargetNDC_FullSweep",
        hero_sweep_ok,
        f"hero_ndc_y=[{hero_min_ny:+.3f}, {hero_max_ny:+.3f}] (in [{HERO_NDC_Y_MIN:+.2f}, {HERO_NDC_Y_MAX:+.2f}], >= -0.52) min_d={min_sweep_depth:.3f}m",
    )

    # Hard-cut keyframe boundaries & impact shake verification
    kf_set = set(collect_camera_keyframes(C.TOTAL_FRAMES))
    cuts_ok = (
        1 in kf_set
        and C.TOTAL_FRAMES in kf_set
        and all((fc in kf_set and (fc + 1) in kf_set) for fc in C.HARD_CUT_PRE_FRAMES)
    )
    record_global(
        "CameraKeyframeCutBoundaries",
        cuts_ok,
        f"hard_cuts={len(C.HARD_CUT_PRE_FRAMES)} all_pairs_scheduled={cuts_ok} total_kfs={len(kf_set)}",
    )

    shake_ok = True
    shake_peaks: list[str] = []
    for label, f0, dur, amp_m, _freq in IMPACT_SHAKE_WINDOWS:
        peak = 0.0
        for f in range(f0, f0 + dur + 1):
            ox, oy, oz = camera_shake_offset_at(float(f))
            peak = max(peak, abs(ox), abs(oy), abs(oz))
        if not (0.0005 <= peak <= 0.0025 + 1e-9):
            shake_ok = False
        shake_peaks.append(f"{label}={peak * 1000.0:.2f}mm")
    # Ensure exact zero shake at loop endpoints and all hard-cut pre-frames
    for f_zero in (1, C.TOTAL_FRAMES, *C.HARD_CUT_PRE_FRAMES):
        if camera_shake_offset_at(float(f_zero)) != (0.0, 0.0, 0.0):
            shake_ok = False
    record_global(
        "ImpactMicroShake_Bounded_2.5mm",
        shake_ok,
        ", ".join(shake_peaks),
    )

    # ── 2. Per-Subshot Evaluation Across ALL 13 Sub-Shots (Start / Mid / End + Step=5) ──
    lines.append("-" * 98)
    lines.append(
        f"{'SUB':<4} {'FRAMES':<11} {'STG':<4} {'CAM_Y':<8} {'HERO_Y':<15} "
        f"{'8-CORNER / SPECIALTY CHECK':<36} {'RAY_CLR':<10} {'STAT'}"
    )
    lines.append("-" * 98)

    for sname, (f0, f1) in C.SUBSHOTS.items():
        fm = (f0 + f1) // 2
        is_stage1 = sname in STAGE1_SUBSHOTS
        eval_frames = sorted(set(range(f0, f1 + 1, 5)) | {f0, fm, f1})

        sub_ok = True
        sub_reasons: list[str] = []
        sub_max_cam_y = -999.0
        sub_min_hy, sub_max_hy = 99.0, -99.0
        sub_min_ray_clr = 999.0

        # Track 8-corner & crown metrics per subshot
        box_max_ax = 0.0
        box_min_y = 99.0
        box_max_y = -99.0
        crown_max_y = -99.0
        box_label = "HeroFocus"

        for f in eval_frames:
            cam, tgt, lens_mm, _fs, fdist = C.camera_pose_at(float(f))
            _, sy, _ = camera_shake_offset_at(float(f))
            cy_cur = max(cam[1], cam[1] + sy)
            sub_max_cam_y = max(sub_max_cam_y, cy_cur)
            if cy_cur > MAX_CAM_Y_180_AXIS:
                sub_ok = False
                sub_reasons.append(f"f={f} cam_y={cy_cur:.3f}>-0.32")

            # Hero target NDC check
            nx_t, ny_t, d_t = C.project_world_to_ndc(tgt, cam, tgt, lens_mm)
            sub_min_hy = min(sub_min_hy, ny_t)
            sub_max_hy = max(sub_max_hy, ny_t)
            if not (HERO_NDC_Y_MIN <= ny_t <= HERO_NDC_Y_MAX and ny_t >= SUBTITLE_SAFE_Y_MIN and d_t > MIN_CAMERA_DEPTH_M):
                sub_ok = False
                sub_reasons.append(f"f={f} tgt_ndc=({nx_t:+.2f},{ny_t:+.2f})")

            # 3D Ray-Plane Clearance via `_ray_y_at_x`
            if is_stage1:
                ray_max_y = _ray_max_y_along_segment(
                    cam,
                    tgt,
                    extra_x_planes=(C.AK47_MUZZLE_WORLD[0], 0.0, C.DEFENDER_CHEST_HIT_WORLD[0]),
                )
                clr = STAGE1_CRATE_Y_MIN - ray_max_y
                sub_min_ray_clr = min(sub_min_ray_clr, clr)
                if ray_max_y >= STAGE1_CRATE_Y_MIN:
                    sub_ok = False
                    sub_reasons.append(f"f={f} crate_hit ray_y={ray_max_y:.2f}")
            else:
                ray_max_y = _ray_max_y_along_segment(
                    cam,
                    tgt,
                    extra_x_planes=tuple(C.LAYER_X.values()),
                )
                clr = STAGE2_BACKDROP_Y_MIN - ray_max_y
                sub_min_ray_clr = min(sub_min_ray_clr, clr)
                if ray_max_y >= STAGE2_BACKDROP_Y_MIN:
                    sub_ok = False
                    sub_reasons.append(f"f={f} backdrop_hit ray_y={ray_max_y:.2f}")

            # Subshot-specific 8-corner & hero checks
            if sname == "1A":
                box_label = "Muzzle+7.62mm"
                bp = C.stage1_bullet_world_at(f)
                # Real 7.62x39mm projectile (26.8mm x 7.92mm) tracked across all of 1A
                ok_b, wx, miny, maxy, _md = _check_aabb_8corners(
                    f,
                    (bp[0] - 0.013, bp[0] + 0.013),
                    (-0.006, 0.006),
                    (bp[2] - 0.008, bp[2] + 0.008),
                    max_abs_x=0.88,
                    min_y=SUBTITLE_SAFE_Y_MIN,
                    max_y=0.72,
                )
                # Before bullet leaves muzzle (f <= 34), verify AK-47 muzzle brake stays in frame
                if f <= C.EV["bullet_exit_muzzle"]:
                    mnx, mny, md = _project_at(f, C.AK47_MUZZLE_WORLD)
                    if md <= MIN_CAMERA_DEPTH_M or abs(mnx) > 0.88 or mny < SUBTITLE_SAFE_Y_MIN:
                        ok_b = False
                        sub_reasons.append(f"f={f} muzzle=({mnx:+.2f},{mny:+.2f})")
                box_max_ax = max(box_max_ax, wx)
                box_min_y = min(box_min_y, miny)
                box_max_y = max(box_max_y, maxy)
                if not ok_b:
                    sub_ok = False
                    sub_reasons.append(f"f={f} 1A_7.62_8c x={wx:.2f} y=[{miny:+.2f},{maxy:+.2f}]")

            elif sname in ("1B", "6A"):
                box_label = "DefChestHead"
                dx, dy, dz = C.defender_recoil_offset_at(f)
                # Defender chest-plate + face/head 8-corner AABB
                ok_b, wx, miny, maxy, _md = _check_aabb_8corners(
                    f,
                    (C.DEFENDER_CHEST_HIT_WORLD[0] + dx, C.DEFENDER_EYES_WORLD[0] + 0.04 + dx),
                    (-0.09, 0.09),
                    (1.28 + dz, 1.74 + dz),
                    max_abs_x=DEFENDER_BOX_ABS_X_MAX,
                    min_y=SUBTITLE_SAFE_Y_MIN,
                    max_y=DEFENDER_CROWN_Y_MAX,
                )
                box_max_ax = max(box_max_ax, wx)
                box_min_y = min(box_min_y, miny)
                box_max_y = max(box_max_y, maxy)
                # Crown headroom <= 0.88 & eyes inside hero zone
                _, cy, cd = _project_at(f, (C.DEFENDER_POS[0] + dx, 0.0, C.DEFENDER_CROWN_Z + dz))
                ex, ey, ed = _project_at(
                    f,
                    (C.DEFENDER_EYES_WORLD[0] + dx, C.DEFENDER_EYES_WORLD[1] + dy, C.DEFENDER_EYES_WORLD[2] + dz),
                )
                crown_max_y = max(crown_max_y, cy)
                sub_min_hy = min(sub_min_hy, ey)
                sub_max_hy = max(sub_max_hy, ey)
                if not ok_b or cd <= MIN_CAMERA_DEPTH_M or cy > DEFENDER_CROWN_Y_MAX:
                    sub_ok = False
                    sub_reasons.append(f"f={f} def8 x={wx:.2f} y=[{miny:+.2f},{maxy:+.2f}] cr={cy:+.2f}")
                if ed <= MIN_CAMERA_DEPTH_M or not (HERO_NDC_Y_MIN <= ey <= HERO_NDC_Y_MAX):
                    sub_ok = False
                    sub_reasons.append(f"f={f} eyes=({ex:+.2f},{ey:+.2f})")
                # In 6A during slug pluck & hold, verify plucked slug is visible & clear of subtitles
                if sname == "6A" and 2115 <= f <= 2190:
                    sx_p, sy_p, sd_p = _project_at(f, C.plucked_slug_world_at(f))
                    if sd_p <= MIN_CAMERA_DEPTH_M or abs(sx_p) > 0.88 or sy_p < SUBTITLE_SAFE_Y_MIN:
                        sub_ok = False
                        sub_reasons.append(f"f={f} slug=({sx_p:+.2f},{sy_p:+.2f})")

            elif sname == "1C":
                box_label = "Chest+Heart"
                # Live peephole zone spanning bullet kiss on vest (1.17) to beating heart (1.24)
                ok_b, wx, miny, maxy, _md = _check_aabb_8corners(
                    f,
                    (C.DEFENDER_CHEST_HIT_WORLD[0], C.DEFENDER_HEART_WORLD[0] + 0.015),
                    (-0.04, 0.04),
                    (1.32, 1.42),
                    max_abs_x=DEFENDER_BOX_ABS_X_MAX,
                    min_y=SUBTITLE_SAFE_Y_MIN,
                    max_y=0.72,
                )
                box_max_ax = max(box_max_ax, wx)
                box_min_y = min(box_min_y, miny)
                box_max_y = max(box_max_y, maxy)
                if not ok_b:
                    sub_ok = False
                    sub_reasons.append(f"f={f} peephole8 x={wx:.2f} y=[{miny:+.2f},{maxy:+.2f}]")

            elif sname == "6B":
                box_label = "WhipPanLoop"
                # Track target box across whip-pan back to AK-47 muzzle
                ok_b, wx, miny, maxy, _md = _check_aabb_8corners(
                    f,
                    (tgt[0] - 0.02, tgt[0] + 0.02),
                    (tgt[1] - 0.02, tgt[1] + 0.02),
                    (tgt[2] - 0.02, tgt[2] + 0.02),
                    max_abs_x=0.88,
                    min_y=SUBTITLE_SAFE_Y_MIN,
                    max_y=0.72,
                )
                box_max_ax = max(box_max_ax, wx)
                box_min_y = min(box_min_y, miny)
                box_max_y = max(box_max_y, maxy)
                if not ok_b:
                    sub_ok = False
                    sub_reasons.append(f"f={f} whip8 x={wx:.2f} y=[{miny:+.2f},{maxy:+.2f}]")

            else:
                # Stage 2 sub-shots (`2A..5B`): active layer / projectile / heart 8-corner check
                box_label, xb, yb, zb = _stage2_active_aabb(sname, f)
                ok_b, wx, miny, maxy, _md = _check_aabb_8corners(
                    f,
                    xb,
                    yb,
                    zb,
                    max_abs_x=STAGE2_BOX_ABS_X_MAX,
                    min_y=SUBTITLE_SAFE_Y_MIN,
                    max_y=0.72,
                )
                box_max_ax = max(box_max_ax, wx)
                box_min_y = min(box_min_y, miny)
                box_max_y = max(box_max_y, maxy)
                if not ok_b:
                    sub_ok = False
                    sub_reasons.append(f"f={f} {box_label} x={wx:.2f} y=[{miny:+.2f},{maxy:+.2f}]")

                # Extra explicit beating-heart check in 4A & 4B
                if sname in ("4A", "4B"):
                    hx, hy, hd = _project_at(f, (C.LAYER_X["beating_heart"], 0.0, C.STAGE2_CENTER_Z))
                    if hd <= MIN_CAMERA_DEPTH_M or abs(hx) > 0.85 or not (HERO_NDC_Y_MIN <= hy <= HERO_NDC_Y_MAX):
                        sub_ok = False
                        sub_reasons.append(f"f={f} heart=({hx:+.2f},{hy:+.2f})")

        if sname in ("1B", "6A"):
            spec_str = f"{box_label} |X|<={box_max_ax:.2f} cr={crown_max_y:+.2f}"
        else:
            spec_str = f"{box_label} |X|<={box_max_ax:.2f} Y[{box_min_y:+.2f},{box_max_y:+.2f}]"

        stage_tag = "S1" if is_stage1 else "S2"
        stat_str = "PASS" if sub_ok else "FAIL"
        lines.append(
            f"{sname:<4} {f0:4d}..{f1:<4d}  {stage_tag:<4} {sub_max_cam_y:+.3f}m  "
            f"[{sub_min_hy:+.2f},{sub_max_hy:+.2f}]   "
            f"{spec_str:<36} +{sub_min_ray_clr:4.2f}m    {stat_str}"
        )
        if not sub_ok:
            failures.append(f"Subshot {sname}: " + "; ".join(sub_reasons[:4]))

    lines.append("=" * 98)
    passed = len(failures) == 0
    if passed:
        lines.append(
            f"ALL CHECKS PASSED — 13/13 sub-shots + {len(sweep_frames)}-frame sweep verified "
            f"(180-deg axis <= -0.32m, loop_err={loop_err:.1e}, 8-corner & 3D ray-plane clear)."
        )
    else:
        lines.append(f"FAILED ({len(failures)} failure(s)):")
        for err in failures:
            lines.append(f"  - {err}")
    return passed, lines


def main() -> int:
    t0 = time.perf_counter()
    passed, lines = run_all_checks()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    for ln in lines:
        print(ln)
    print(f"Elapsed: {elapsed_ms:.1f} ms")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
