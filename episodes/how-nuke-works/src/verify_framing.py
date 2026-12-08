#!/usr/bin/env python3
"""verify_framing.py — Zero-bpy Pre-Flight 9:16 Framing, DoF & Continuity QA Gate for `how-nuke-works`."""
from __future__ import annotations

import sys
from pathlib import Path

EP_SRC = Path(__file__).resolve().parent
if str(EP_SRC) not in sys.path:
    sys.path.insert(0, str(EP_SRC))

import nuke_contract as C  # noqa: E402
from studio_camera_presets import audit_camera_motion_continuity  # noqa: E402
from studio_framing_qa import run_contract_framing_qa  # noqa: E402


def main() -> int:
    fr = run_contract_framing_qa(C, subshot_aabbs=C.SUBSHOT_AABBS, max_cam_y=-0.05, step=5)
    mo = audit_camera_motion_continuity(
        C.camera_pose_at,
        C.TOTAL_FRAMES,
        C.FPS,
        C.HARD_CUT_PRE_FRAMES,
        check_loop_closure=True,
    )
    st = mo["stats"]
    print(
        f"Framing QA: passed={fr['passed']} | checked={fr['checked_frames']}f | "
        f"dof_warns={len(fr['dof_warnings'])}"
    )
    for tag, items in (
        ("DoF WARN", fr["dof_warnings"]),
        ("FRAMING FAIL", fr["hard_issues"]),
        ("MOTION WARN", mo["warnings"]),
        ("MOTION FAIL", mo["hard_issues"]),
    ):
        for msg in items[:20]:
            print(f"  [{tag}] {msg}")
    print(
        f"Motion QA:  passed={mo['passed']} | pos={st['max_pos_step_m']:.4f}m/f | "
        f"rot={st['max_rot_step_deg']:.2f}deg/f | lens={st['max_lens_step_mm']:.2f}mm/f | "
        f"static={st['longest_static_sec']:.2f}s | loop={st['loop_err']:.2e}"
    )
    if not (fr["passed"] and mo["passed"]):
        return 1
    print("PASSED: 100% 9:16 Framing, 8-Corner AABB, 180-deg Axis, DoF & Motion Continuity QA!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
