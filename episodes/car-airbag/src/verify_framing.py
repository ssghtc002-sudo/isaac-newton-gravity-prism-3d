"""verify_framing.py — Pure-Python 8-Corner AABB, Macro-DoF & Continuity QA for `car-airbag`."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import car_airbag_contract as C  # noqa: E402
import studio_camera_presets  # noqa: E402
import studio_framing_qa  # noqa: E402


def main() -> int:
    qa = studio_framing_qa.run_contract_framing_qa(C, C.SUBSHOT_AABBS)
    cont = studio_camera_presets.audit_camera_motion_continuity(
        C.camera_pose_at,
        total_frames=C.TOTAL_FRAMES,
        fps=C.FPS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
    )
    print(f"[Framing QA] checked={qa['checked_frames']} passed={qa['passed']}")
    for w in qa.get("dof_warnings", ()):
        print(f"  [DOF WARN] {w}")
    for err in qa.get("hard_issues", ()):
        print(f"  [FAIL] {err}")
    print(f"[Continuity QA] passed={cont['passed']}")
    for w in cont.get("warnings", ()):
        print(f"  [CONT WARN] {w}")
    for err in cont.get("hard_issues", ()):
        print(f"  [FAIL] {err}")
    if not (qa["passed"] and cont["passed"]):
        print("RESULT: FAILED")
        return 1
    print("RESULT: 100% PASSED — All 9 Subshots, 8-Corner AABBs, Macro-DoF & Continuity Audits PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
