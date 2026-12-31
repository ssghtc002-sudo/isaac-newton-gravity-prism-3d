"""p25_env_props_teardown.py — S3-25 Modular Environment, Subdivided Melons, Voronoi Blast & 3D CNC Cutaway Orchestrator (<= 80L)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p25_cutaway as P25CUT  # noqa: E402
import p25_env_materials as P25ENV  # noqa: E402
import p25_melons_vfx as P25M  # noqa: E402
import studio_animation as SA  # noqa: E402


def _kf_loc(ob: Any, fr: int, loc: Vector) -> None:
    ob.location = loc
    ob.keyframe_insert("location", frame=int(fr))


def build_p25_env_and_props(scene: Any, env_col: Any, prop_col: Any, C: Any) -> dict[str, Any]:
    """Assemble sunlit range, persistent wooden cradles, 5 subdivided melons, Voronoi blast/rewind & 3D CNC cutaway."""
    env = P25ENV.build_p25_range_env(scene, env_col, C)
    mats = P25ENV.build_p25_materials()

    tf, f_row0, f_cut0, f_cut1 = int(C.TOTAL_FRAMES), int(C.EV["row_start"]), int(C.CUTAWAY_RANGE[0]), int(C.CUTAWAY_RANGE[1])
    melons_intact = []
    for idx, cy in enumerate(C.MELON_CENTERS_Y):
        ob = P25M.build_intact_melon(
            prop_col, f"Hero_P25_Melon{idx + 1}_Intact", (0.0, cy, C.Z_LINE),
            mats, C, yaw_var=0.28 * idx, add_pre_swell=(idx == 0),
        )
        if idx == 0:
            SA.keyframe_visibility(ob, [(1, int(C.SHOT1_IMPACT_FRAME) - 1), (416, f_cut0 - 1)], total_frames=tf)
        else:
            fd0 = f_row0 + (idx - 1) * 20
            fd1 = fd0 + 18
            for fr in sorted(set(range(fd0, fd1 + 1, 3)) | {fd0, fd1, f_cut0 - 1}):
                u = SA.damped_spring_step(SA.clamp((fr - fd0) / float(max(1, fd1 - fd0)), 0.0, 1.0), freq_hz=2.2, decay=4.8)
                _kf_loc(ob, fr, Vector((0.0, cy, C.Z_LINE + 0.22 * (1.0 - u))))
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
            wins = [(fd0, f_cut0 - 1), (f_cut1 + 1, C.STACK_DROP_FRAME)] if idx == 4 else [(fd0, f_cut0 - 1)]
            SA.keyframe_visibility(ob, wins, total_frames=C.STACK_DROP_FRAME)
        melons_intact.append(ob)

    shot1 = P25M.build_shot1_detonation(prop_col, mats, C)
    cutaway = P25CUT.build_solid_cutaway_row(prop_col, mats, C)
    wreckage = P25M.build_payoff_bench_wreckage(prop_col, mats, C)

    return {
        "env": env, "mats": mats, "melons_intact": melons_intact, "melon5_intact": melons_intact[4],
        "shot1": shot1, "cutaway": cutaway, "splatter": wreckage, "cutaway_range": C.CUTAWAY_RANGE,
    }
