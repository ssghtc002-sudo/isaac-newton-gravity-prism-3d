"""
workbench_env.py — Thin Environment & Cinema Lighting Facade (`<= 80` lines) for
`impossible-ai-chip` ("Why Is This AI Chip Almost Impossible to Copy?").
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy

_THIS_DIR = Path(__file__).resolve().parent
for _p in (_THIS_DIR, _THIS_DIR.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import env_stage1  # noqa: E402
import env_stage2  # noqa: E402


def build_environment_and_lighting(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """Assemble Stage 1 Maker Workbench + HDRI and Stage 2 EUV Vacuum Chamber + Plasma Lighting."""
    _ = local_roots
    mats_dict = mats if mats is not None else {}

    s1 = env_stage1.build_stage1(col, mats_dict)
    s2 = env_stage2.build_stage2(col, mats_dict)
    s1_lights = s1["lights"]
    s2_lights = s2["lights"]

    return {
        "world": s1["world"],
        "desk": s1["desk"],
        "cutting_mat": s1["cutting_mat"],
        "rear_wall": s1["rear_wall"],
        "floor": s1["floor"],
        "pegboard": s1["pegboard"],
        "pegboard_hooks": s1["pegboard_hooks"],
        "pegboard_tools": s1["tools"],
        "screw_bin": s1["screw_bin"]["root"],
        "screw_bin_info": s1["screw_bin"],
        "vacuum_chamber": s2["chamber"],
        "vacuum_ports": s2["vacuum_ports"],
        "stage1": {
            "desk": s1["desk"],
            "cutting_mat": s1["cutting_mat"],
            "rear_wall": s1["rear_wall"],
            "floor": s1["floor"],
            "pegboard": s1["pegboard"],
            "pegboard_hooks": s1["pegboard_hooks"],
            "tools": s1["tools"],
            "screw_bin": s1["screw_bin"],
            "lights": s1_lights,
        },
        "stage2": s2,
        "lights": {
            "stage1_desk_key": s1_lights["desk_key"],
            "stage1_window_fill": s1_lights["window_fill"],
            "stage1_rim_kicker": s1_lights["rim_kicker"],
            "stage2_overhead_grazing": s2_lights["overhead_grazing"],
            "stage2_cool_rim": s2_lights["cool_rim"],
            "stage2_plasma_flash": s2_lights["plasma_flash"],
        },
    }
