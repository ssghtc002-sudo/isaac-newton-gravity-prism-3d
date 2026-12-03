"""
hero_macrophages_laser.py — Thin Compatibility Facade for Stage 2 Macrophages & Picosecond Laser
Episode: `tattoo-macrophage-war` (delegates to `hero_macrophages` + `hero_laser_shatter`, <= 45 lines).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

from hero_laser_shatter import build_laser_and_shatter  # noqa: E402
from hero_macrophages import build_macrophages_and_ink  # noqa: E402


def build_hero_macrophages_and_laser(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any],
) -> dict[str, Any]:
    """Assemble Stage 2 (X = +40 m) ink clumps, amoebic macrophages, clinical laser & Voronoi shatter."""
    macro_out = build_macrophages_and_ink(col, mats, local_roots)
    laser_out = build_laser_and_shatter(col, mats, macro_out["hero_ink_boulder"], local_roots)
    return {**macro_out, **laser_out}


__all__ = [
    "build_hero_macrophages_and_laser",
    "build_macrophages_and_ink",
    "build_laser_and_shatter",
]
