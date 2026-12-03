"""
verify_framing.py — Pure-Python 9:16 Framing, 8-Corner Bounds & 3D Ray-Plane Clearance QA
for `impossible-ai-chip`: "Why Is This AI Chip Almost Impossible to Copy?"
(60 fps, 1,800 frames, 30.0 s, 9:16 Portrait Native 4K).

100% Pure Python (ZERO `bpy` imports), runs in < 0.2 s, exits `0` when 100% PASSED!
Verifies across ALL 10 sub-shots (`1A..6A`) at start/mid/end AND a full `step=5` sweep (`1..1800`):
  a. Strict 180-degree front-of-workbench axis: `cam_y <= -0.20 m` on every frame (with & without shake).
  b. Exact seamless loop closure: `camera_pose_at(1800) == camera_pose_at(1)` (`< 1e-9`).
  c. Active hero target point inside `NDC Y in [-0.24, +0.60]`, strictly clear of subtitle lower-third (`NDC Y >= -0.52`).
  d. Active hero 3D bounding box (8 corners for each sub-shot's hero subject: GPU die/cooler in `1A..1C`,
     EUV+Bus in `2A..2B`, Tin/Plasma in `3A..3B`, Germany mirror in `4A`, CUDA railway stack in `5A`,
     Workbench trio in `6A`) stays inside `|NDC X| <= 0.90, -0.50 <= NDC Y <= 0.86` with positive
     camera depth (`>= 0.12 m`).
  e. 3D ray-plane clearance (`_ray_y_at_x` / `_ray_max_y_along_segment`) confirming ZERO pegboard
     (`Y >= 0.44 m`) or Stage 2 chamber rear wall (`Y >= 0.55 m`) obstructions intersect camera-to-hero sightlines!
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import chip_contract as C  # noqa: E402
from cinema_camera import (  # noqa: E402
    IMPACT_SHAKE_WINDOWS,
    MAX_SHAKE_AMP_M,
    camera_shake_offset_at,
    collect_camera_keyframes,
)

# ── V17 Portrait 9:16 Framing & Ray-Clearance Thresholds ──
MAX_CAM_Y_180_AXIS = -0.20
LOOP_CLOSURE_TOL = 1e-9
HERO_NDC_Y_MIN = -0.24
HERO_NDC_Y_MAX = 0.60
SUBTITLE_SAFE_Y_MIN = -0.52

BOX_ABS_X_MAX = 0.90
BOX_NDC_Y_MIN = -0.50
BOX_NDC_Y_MAX = 0.86
MIN_CAMERA_DEPTH_M = 0.12

STAGE1_PEGBOARD_Y_MIN = C.PEGBOARD_Y       # 0.440 m
STAGE2_REAR_WALL_Y_MIN = 0.550             # 0.550 m

STAGE1_SUBSHOTS: frozenset[str] = frozenset({"1A", "1B", "1C", "2A", "2B", "4A", "5A", "6A"})
STAGE2_SUBSHOTS: frozenset[str] = frozenset({"3A", "3B"})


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


def _active_cam_at(
    frame: float,
    with_shake: bool = False,
) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    cam, tgt, lens_mm, fstop, fdist = C.camera_pose_at(frame)
    if with_shake:
        sx, sy, sz = camera_shake_offset_at(frame)
        cam = (cam[0] + sx, cam[1] + sy, cam[2] + sz)
    return cam, tgt, lens_mm, fstop, fdist


def _project_at(
    frame: float,
    world_pt: tuple[float, float, float],
    with_shake: bool = False,
) -> tuple[float, float, float]:
    cam, tgt, lens_mm, _fstop, _fdist = _active_cam_at(frame, with_shake=with_shake)
    return C.project_world_to_ndc(world_pt, cam, tgt, lens_mm)


def _hero_subject_aabb(
    subshot: str,
    frame: float,
) -> tuple[str, tuple[float, float], tuple[float, float], tuple[float, float]]:
    """
    Return `(label, x_bounds, y_bounds, z_bounds)` for the active 3D hero subject in
    each of the 10 sub-shots (`1A..6A`), bound to `chip_contract.py` coordinates & kinematics.
    """
    if subshot == "1A":
        # GPU 814 mm² Silicon Die + Lifting Triple-Fan Anodized Cooler Shroud over Socket
        dx, dy, _dz = C.GPU_DIE_WORLD
        clz = C.gpu_cooler_lift_z_at(frame)
        return (
            "GPUDie+Cooler",
            (dx - 0.024, dx + 0.032),
            (dy - 0.024, dy + 0.026),
            (C.GPU_PCB_Z, C.GPU_PCB_Z + min(clz + 0.012, 0.095)),
        )
    if subshot == "1B":
        # 814 mm² Rainbow Silicon Die (28.5 × 28.5 mm) + Digital Caliper Jaws around Die Package
        dx, dy, dz = C.GPU_DIE_WORLD
        return (
            "GPUDie+Caliper",
            (dx - 0.020, dx + 0.020),
            (dy - 0.018, dy + 0.018),
            (C.GPU_PCB_Z, dz + 0.018),
        )
    if subshot == "1C":
        # Ultra-Macro 814 mm² Silicon Die Golden 80B-Transistor Lattice
        dx, dy, dz = C.GPU_DIE_WORLD
        return (
            "GPUDie814mm2",
            (dx - 0.0143, dx + 0.0143),
            (dy - 0.0143, dy + 0.0143),
            (dz - 0.002, dz + 0.004),
        )
    if subshot == "2A":
        # Miniature 1:87 ASML EUV Lithography Machine + Scale Zone (`EUV+Bus`)
        ex, ey, ez = C.EUV_MINI_CENTER
        euv_dz = min(0.055, C.spring_drop_z_offset(frame, 304.0, 24.0, 0.055))
        return (
            "EUV+BusZone",
            (ex - 0.062, ex + 0.052),
            (ey - 0.035, ey + 0.035),
            (ez + 0.010, ez + 0.105 + euv_dz),
        )
    if subshot == "2B":
        # EUV Sliding Side Cutaway Door & Glowing Internal Vacuum Optics (`EUV+Bus` Zone 2)
        ex, ey, ez = C.EUV_MINI_CENTER
        slide_x = min(0.018, C.euv_door_slide_x_at(frame) * 0.20)
        return (
            "EUVCutaway",
            (ex - 0.018, ex + 0.022 + slide_x),
            (ey - 0.016, ey + 0.020),
            (ez + 0.038, ez + 0.102),
        )
    if subshot == "3A":
        # Stage 2 Vacuum Chamber: 50,000/s Molten Tin Stream + Laser Pulse 1 Silver Pancake
        cx, cy, cz = C.DROPLET_IMPACT_WORLD
        pf = C.tin_droplet_pancake_factor_at(frame)
        rad_xy = 0.010 + 0.008 * pf
        return (
            "Tin+Pancake",
            (cx - rad_xy, cx + rad_xy),
            (cy - rad_xy, cy + rad_xy),
            (cz - 0.020, cz + 0.026),
        )
    if subshot == "3B":
        # Stage 2 Vacuum Chamber: 220,000°C 13.5nm EUV Plasma Star + Zeiss Collector Focus
        cx, cy, cz = C.DROPLET_IMPACT_WORLD
        ps = C.plasma_explosion_strength_at(frame)
        t_pull = C._smoothstep(841.0, 1050.0, frame)
        return (
            "Tin+EUVPlasma",
            (cx - 0.020, cx + 0.022 + 0.024 * t_pull),
            (cy - 0.018, cy + 0.018 + 0.020 * t_pull),
            (cz - 0.020, cz + 0.022 + 0.018 * max(ps, t_pull)),
        )
    if subshot == "4A":
        # Tabletop Germany Relief Optical Mirror Disc + < 0.1 mm Micro-Caliper Ridge
        gx, gy, gz = C.GERMANY_MIRROR_CENTER
        return (
            "GermanyMirror",
            (gx - 0.022, gx + 0.026),
            (gy - 0.014, gy + 0.032),
            (gz - 0.004, gz + 0.028),
        )
    if subshot == "5A":
        # CUDA `SINCE 2006` Steel Railway Gauge + 6 Color-Coded Anodized AI Cargo Blocks Stack
        rx, ry, rz = C.CUDA_RAIL_CENTER
        t_pan = C._smoothstep(1351.0, 1650.0, frame)
        cx_mid = C._lerp(0.320, rx, t_pan)
        return (
            "CUDARailStack",
            (cx_mid - 0.056, cx_mid + 0.056),
            (ry - 0.035, ry + 0.035),
            (rz + 0.008, rz + 0.108),
        )
    # 6A: Wide Maker Workbench Trio (`1651..1752`) -> Seamless Loop Glide (`1752..1800`) into Frame-1 GPU
    if frame <= 1752.0:
        t_w = C._smoothstep(1651.0, 1752.0, frame)
        cx_w = C._lerp(0.000, -0.040, t_w)
        return (
            "WorkbenchTrio",
            (cx_w - 0.145, cx_w + 0.145),
            (-0.055, 0.065),
            (C.MAT_TOP_Z, C.MAT_TOP_Z + 0.145),
        )
    t_loop = C._smoothstep(1752.0, float(C.TOTAL_FRAMES), frame)
    dx, dy, _dz = C.GPU_DIE_WORLD
    x0 = C._lerp(-0.185, dx - 0.024, t_loop)
    x1 = C._lerp(0.105, dx + 0.032, t_loop)
    y0 = C._lerp(-0.055, dy - 0.024, t_loop)
    y1 = C._lerp(0.065, dy + 0.026, t_loop)
    z0 = C._lerp(C.MAT_TOP_Z, C.GPU_PCB_Z, t_loop)
    z1 = C._lerp(C.MAT_TOP_Z + 0.145, C.GPU_PCB_Z + 0.030, t_loop)
    return ("WorkbenchTrio", (x0, x1), (y0, y1), (z0, z1))


def _subshot_for_frame(frame: float) -> str:
    fi = int(round(frame))
    for sname, (f0, f1) in C.SUBSHOTS.items():
        if f0 <= fi <= f1:
            return sname
    return "6A"


def _hero_world_anchor(subshot: str, frame: float) -> tuple[float, float, float]:
    """Return the primary 3D world anchor point of the active hero prop for `subshot` at `frame`."""
    if subshot == "1A":
        dx, dy, _dz = C.GPU_DIE_WORLD
        clz = C.gpu_cooler_lift_z_at(frame)
        return (dx, dy, C.GPU_PCB_Z + min(clz, 0.032))
    if subshot in ("1B", "1C"):
        return C.GPU_DIE_WORLD
    if subshot == "2A":
        ex, ey, ez = C.EUV_MINI_CENTER
        return (ex, ey, ez + 0.060)
    if subshot == "2B":
        ex, ey, ez = C.EUV_MINI_CENTER
        return (ex + 0.008, ey, ez + 0.068)
    if subshot == "3A":
        return C.DROPLET_IMPACT_WORLD
    if subshot == "3B":
        t_pull = C._smoothstep(841.0, 1050.0, frame)
        return C._lerp3(C.DROPLET_IMPACT_WORLD, (40.025, 0.020, 1.215), t_pull)
    if subshot == "4A":
        gx, gy, gz = C.GERMANY_MIRROR_CENTER
        return (gx, gy, gz + 0.008)
    if subshot == "5A":
        rx, ry, rz = C.CUDA_RAIL_CENTER
        return (rx, ry, rz + 0.055)
    # 6A: Workbench Diorama Trio -> Loop Glide into Frame-1 GPU
    if frame <= 1752.0:
        t_w = C._smoothstep(1651.0, 1752.0, frame)
        return (C._lerp(0.000, -0.040, t_w), 0.010, C.MAT_TOP_Z + 0.065)
    t_loop = C._smoothstep(1752.0, float(C.TOTAL_FRAMES), frame)
    dx, dy, _dz = C.GPU_DIE_WORLD
    return C._lerp3((-0.040, 0.010, C.MAT_TOP_Z + 0.065), (dx, dy, C.GPU_PCB_Z + 0.018), t_loop)


def _check_aabb_8corners(
    frame: float,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
    max_abs_x: float = BOX_ABS_X_MAX,
    min_y: float = BOX_NDC_Y_MIN,
    max_y: float = BOX_NDC_Y_MAX,
    min_depth: float = MIN_CAMERA_DEPTH_M,
) -> tuple[bool, float, float, float, float, list[tuple[float, float, float]]]:
    """
    Project all 8 corners of a 3D AABB at `frame` (both unshaken and shaken camera poses)
    and check NDC bounds & positive camera depth.
    """
    ok = True
    worst_abs_x = 0.0
    worst_min_y = 99.0
    worst_max_y = -99.0
    worst_min_d = 999.0
    corners = [
        (bx, by, bz)
        for bx in x_bounds
        for by in y_bounds
        for bz in z_bounds
    ]
    for shake_flag in (False, True):
        for pt in corners:
            nx, ny, depth = _project_at(frame, pt, with_shake=shake_flag)
            worst_abs_x = max(worst_abs_x, abs(nx))
            worst_min_y = min(worst_min_y, ny)
            worst_max_y = max(worst_max_y, ny)
            worst_min_d = min(worst_min_d, depth)
            if (
                depth < min_depth
                or abs(nx) > max_abs_x
                or ny < min_y
                or ny > max_y
            ):
                ok = False
    return ok, worst_abs_x, worst_min_y, worst_max_y, worst_min_d, corners


def run_all_checks() -> tuple[bool, list[str]]:
    lines: list[str] = []
    failures: list[str] = []

    def record_global(name: str, ok: bool, detail: str) -> None:
        tag = "PASS" if ok else "FAIL"
        lines.append(f"  [{tag}] {name:<36} {detail}")
        if not ok:
            failures.append(f"{name}: {detail}")

    lines.append("=" * 102)
    lines.append(
        f"RAY-VERIFIED FRAMING QA — {C.EPISODE_SLUG} "
        f"({C.TOTAL_FRAMES}f @ {C.FPS}fps, {C.DURATION_S:.1f}s, 9:16 VERTICAL)"
    )
    lines.append("=" * 102)

    # ── 1. Global Checks (Zero bpy, Loop Closure, 180-Deg Axis, Keyframe Schedule, Shake) ──
    record_global(
        "ZeroBpyPurePython",
        "bpy" not in sys.modules,
        f"bpy_loaded={'bpy' in sys.modules}",
    )

    p1, t1, l1, fs1, fd1 = C.camera_pose_at(1)
    pN, tN, lN, fsN, fdN = C.camera_pose_at(C.TOTAL_FRAMES)
    loop_err = max(
        max(abs(a - b) for a, b in zip(p1, pN)),
        max(abs(a - b) for a, b in zip(t1, tN)),
        abs(l1 - lN),
        abs(fs1 - fsN),
        abs(fd1 - fdN),
    )
    shake_loop_ok = (
        camera_shake_offset_at(1.0) == (0.0, 0.0, 0.0)
        and camera_shake_offset_at(float(C.TOTAL_FRAMES)) == (0.0, 0.0, 0.0)
    )
    record_global(
        f"ExactLoopClosure_f{C.TOTAL_FRAMES}_eq_f1",
        loop_err < LOOP_CLOSURE_TOL and shake_loop_ok,
        f"max_err={loop_err:.2e} (< {LOOP_CLOSURE_TOL:.0e}, shake_endpoints_zero={shake_loop_ok})",
    )

    # Full `step=5` sweep across `1..1800` + all subshot start/mid/end + hard cuts + hero QA frames
    sweep_frames = sorted(
        set(range(1, C.TOTAL_FRAMES + 1, 5))
        | {1, C.TOTAL_FRAMES}
        | set(C.HERO_QA_FRAMES)
        | {f for f0, f1 in C.SUBSHOTS.values() for f in (f0, (f0 + f1) // 2, f1)}
        | {f for fc in C.HARD_CUT_PRE_FRAMES for f in (fc, fc + 1)}
    )

    # Check 180° front-of-workbench axis on EVERY integer frame 1..1800 (with & without shake)
    max_cam_y_all = -999.0
    worst_y_frame = 1
    axis_ok = True
    for f_int in range(1, C.TOTAL_FRAMES + 1):
        cam, tgt, _lens, _fs, fdist = C.camera_pose_at(float(f_int))
        _sx, sy, _sz = camera_shake_offset_at(float(f_int))
        cy_unshaken = cam[1]
        cy_shaken = cam[1] + sy
        cy_worst = max(cy_unshaken, cy_shaken)
        if cy_worst > max_cam_y_all:
            max_cam_y_all = cy_worst
            worst_y_frame = f_int
        if (
            cy_unshaken > MAX_CAM_Y_180_AXIS
            or cy_shaken > MAX_CAM_Y_180_AXIS
            or tgt[1] <= cy_worst
            or fdist < MIN_CAMERA_DEPTH_M
        ):
            axis_ok = False

    record_global(
        "Strict180Axis_cam_y_le_neg0.20",
        axis_ok and max_cam_y_all <= MAX_CAM_Y_180_AXIS,
        f"max_cam_y={max_cam_y_all:+.4f}m at f={worst_y_frame} (limit <= {MAX_CAM_Y_180_AXIS:.2f}m across 1800/1800 frames)",
    )

    hero_sweep_ok = True
    hero_min_ny, hero_max_ny = 99.0, -99.0
    min_sweep_depth = 999.0
    for f in sweep_frames:
        sname_f = _subshot_for_frame(float(f))
        hero_anchor = _hero_world_anchor(sname_f, float(f))
        for shake_flag in (False, True):
            cam, tgt, lens_mm, _fs, _fdist = _active_cam_at(float(f), with_shake=shake_flag)
            for hpt in (tgt, hero_anchor):
                nx, ny, depth = C.project_world_to_ndc(hpt, cam, tgt, lens_mm)
                hero_min_ny = min(hero_min_ny, ny)
                hero_max_ny = max(hero_max_ny, ny)
                min_sweep_depth = min(min_sweep_depth, depth)
                if not (
                    abs(nx) <= 0.85
                    and HERO_NDC_Y_MIN <= ny <= HERO_NDC_Y_MAX
                    and ny >= SUBTITLE_SAFE_Y_MIN
                    and depth >= MIN_CAMERA_DEPTH_M
                ):
                    hero_sweep_ok = False

    record_global(
        "HeroTargetNDC_FullSweep",
        hero_sweep_ok,
        f"hero_ndc_y=[{hero_min_ny:+.3f}, {hero_max_ny:+.3f}] (in [{HERO_NDC_Y_MIN:+.2f}, {HERO_NDC_Y_MAX:+.2f}], >= -0.52) min_d={min_sweep_depth:.3f}m",
    )

    kf_set = set(collect_camera_keyframes(C.TOTAL_FRAMES))
    cuts_ok = (
        1 in kf_set
        and C.TOTAL_FRAMES in kf_set
        and all((fc in kf_set and (fc + 1) in kf_set) for fc in C.HARD_CUT_PRE_FRAMES)
        and all(f in kf_set for f in range(1750, C.TOTAL_FRAMES + 1))
    )
    record_global(
        "CameraKeyframeCutAndLoopSchedule",
        cuts_ok,
        f"hard_cuts={len(C.HARD_CUT_PRE_FRAMES)} loop_1750_1800=1f_dense total_kfs={len(kf_set)}",
    )

    shake_ok = len(IMPACT_SHAKE_WINDOWS) == 3
    shake_peaks: list[str] = []
    for label, f0, dur, amp_m, _freq in IMPACT_SHAKE_WINDOWS:
        peak = 0.0
        for f in range(f0, f0 + dur + 1):
            ox, oy, oz = camera_shake_offset_at(float(f))
            peak = max(peak, abs(ox), abs(oy), abs(oz))
        if not (0.0003 <= peak <= MAX_SHAKE_AMP_M + 1e-9 and amp_m <= MAX_SHAKE_AMP_M + 1e-9):
            shake_ok = False
        shake_peaks.append(f"{label}={peak * 1000.0:.2f}mm")
    for f_zero in (1, C.TOTAL_FRAMES, *C.HARD_CUT_PRE_FRAMES):
        if camera_shake_offset_at(float(f_zero)) != (0.0, 0.0, 0.0):
            shake_ok = False
    record_global(
        "MicroTactileShake_Bounded_1.5mm",
        shake_ok,
        ", ".join(shake_peaks),
    )

    # ── 2. Per-Subshot Evaluation Across ALL 10 Sub-Shots (`1A..6A`: Start / Mid / End + Step=5) ──
    lines.append("-" * 102)
    lines.append(
        f"{'SUB':<4} {'FRAMES':<11} {'STG':<4} {'CAM_Y':<8} {'HERO_Y':<15} "
        f"{'8-CORNER HERO SUBJECT BOUNDS':<39} {'RAY_CLR':<10} {'STAT'}"
    )
    lines.append("-" * 102)

    stage1_extra_x = (
        C.GPU_DIE_WORLD[0],
        C.EUV_MINI_CENTER[0],
        C.BUS_MINI_CENTER[0],
        C.GERMANY_MIRROR_CENTER[0],
        C.CUDA_RAIL_CENTER[0],
    )
    stage2_extra_x = (
        C.DROPLET_IMPACT_WORLD[0],
        C.ZEISS_MIRROR_STAGE2[0],
    )

    for sname, (f0, f1) in C.SUBSHOTS.items():
        fm = (f0 + f1) // 2
        is_stage1 = sname in STAGE1_SUBSHOTS
        # Evaluate start/mid/end + subshot step=5 + any global step=5 frames inside [f0, f1]
        eval_frames = sorted(
            set(range(f0, f1 + 1, 5))
            | {f for f in range(1, C.TOTAL_FRAMES + 1, 5) if f0 <= f <= f1}
            | {f0, fm, f1}
        )

        sub_ok = True
        sub_reasons: list[str] = []
        sub_max_cam_y = -999.0
        sub_min_hy, sub_max_hy = 99.0, -99.0
        sub_min_ray_clr = 999.0

        box_max_ax = 0.0
        box_min_y = 99.0
        box_max_y = -99.0
        box_min_d = 999.0
        box_label = "HeroSubject"

        for f in eval_frames:
            cam_u, tgt, lens_mm, _fs, _fdist = _active_cam_at(float(f), with_shake=False)
            cam_s, _, _, _, _ = _active_cam_at(float(f), with_shake=True)
            hero_anchor = _hero_world_anchor(sname, float(f))

            cy_cur = max(cam_u[1], cam_s[1])
            sub_max_cam_y = max(sub_max_cam_y, cy_cur)
            if cy_cur > MAX_CAM_Y_180_AXIS:
                sub_ok = False
                sub_reasons.append(f"f={f} cam_y={cy_cur:.3f}>-0.20")

            for cam_eval in (cam_u, cam_s):
                for hpt in (tgt, hero_anchor):
                    nx_t, ny_t, d_t = C.project_world_to_ndc(hpt, cam_eval, tgt, lens_mm)
                    sub_min_hy = min(sub_min_hy, ny_t)
                    sub_max_hy = max(sub_max_hy, ny_t)
                    if not (
                        abs(nx_t) <= 0.85
                        and HERO_NDC_Y_MIN <= ny_t <= HERO_NDC_Y_MAX
                        and ny_t >= SUBTITLE_SAFE_Y_MIN
                        and d_t >= MIN_CAMERA_DEPTH_M
                    ):
                        sub_ok = False
                        sub_reasons.append(f"f={f} hero_ndc=({nx_t:+.2f},{ny_t:+.2f},d={d_t:.2f})")

            # 8-Corner Active Hero Subject Bounding Box Check
            box_label, xb, yb, zb = _hero_subject_aabb(sname, float(f))
            ok_b, wx, miny, maxy, mind, corners = _check_aabb_8corners(
                float(f),
                xb,
                yb,
                zb,
                max_abs_x=BOX_ABS_X_MAX,
                min_y=BOX_NDC_Y_MIN,
                max_y=BOX_NDC_Y_MAX,
                min_depth=MIN_CAMERA_DEPTH_M,
            )
            box_max_ax = max(box_max_ax, wx)
            box_min_y = min(box_min_y, miny)
            box_max_y = max(box_max_y, maxy)
            box_min_d = min(box_min_d, mind)
            if not ok_b:
                sub_ok = False
                sub_reasons.append(
                    f"f={f} {box_label} |X|={wx:.2f} Y=[{miny:+.2f},{maxy:+.2f}] d={mind:.2f}"
                )

            # 3D Ray-Plane Clearance (`_ray_y_at_x` / `_ray_max_y_along_segment`) to target & all 8 hero corners
            ray_targets = [tgt, *corners]
            if is_stage1:
                for cam_eval in (cam_u, cam_s):
                    for rpt in ray_targets:
                        ray_max_y = _ray_max_y_along_segment(
                            cam_eval,
                            rpt,
                            extra_x_planes=stage1_extra_x,
                        )
                        clr = STAGE1_PEGBOARD_Y_MIN - ray_max_y
                        sub_min_ray_clr = min(sub_min_ray_clr, clr)
                        if ray_max_y >= STAGE1_PEGBOARD_Y_MIN:
                            sub_ok = False
                            sub_reasons.append(f"f={f} pegboard_hit ray_y={ray_max_y:.3f}")
            else:
                for cam_eval in (cam_u, cam_s):
                    for rpt in ray_targets:
                        ray_max_y = _ray_max_y_along_segment(
                            cam_eval,
                            rpt,
                            extra_x_planes=stage2_extra_x,
                        )
                        clr = STAGE2_REAR_WALL_Y_MIN - ray_max_y
                        sub_min_ray_clr = min(sub_min_ray_clr, clr)
                        if ray_max_y >= STAGE2_REAR_WALL_Y_MIN:
                            sub_ok = False
                            sub_reasons.append(f"f={f} chamber_wall_hit ray_y={ray_max_y:.3f}")

        spec_str = (
            f"{box_label:<14} |X|<={box_max_ax:.2f} Y[{box_min_y:+.2f},{box_max_y:+.2f}] d>={box_min_d:.2f}"
        )
        stage_tag = "S1" if is_stage1 else "S2"
        stat_str = "PASS" if sub_ok else "FAIL"
        lines.append(
            f"{sname:<4} {f0:4d}..{f1:<4d}  {stage_tag:<4} {sub_max_cam_y:+.3f}m  "
            f"[{sub_min_hy:+.2f},{sub_max_hy:+.2f}]   "
            f"{spec_str:<39} +{sub_min_ray_clr:4.2f}m    {stat_str}"
        )
        if not sub_ok:
            failures.append(f"Subshot {sname}: " + "; ".join(sub_reasons[:4]))

    lines.append("=" * 102)
    passed = len(failures) == 0
    if passed:
        lines.append(
            f"100% PASSED — 10/10 sub-shots + {len(sweep_frames)}-frame sweep verified "
            f"(180-deg axis <= -0.20m, loop_err={loop_err:.1e}, 8-corner & 3D ray-plane clear)."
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
    if elapsed_ms >= 200.0:
        print(f"FAIL: Runtime {elapsed_ms:.1f} ms exceeded 200 ms budget!")
        return 1
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
