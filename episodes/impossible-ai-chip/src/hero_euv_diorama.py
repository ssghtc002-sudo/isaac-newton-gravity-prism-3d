"""
hero_euv_diorama.py — Clean Modular V17 Hero-Asset Facade (`<= 70` lines) for
`impossible-ai-chip`: "Why Is This AI Chip Almost Impossible to Copy?"

Delegates the 4 hero assemblies across focused `<= 320`-line modules:
  1. `hero_gpu_zone1`     — Zone 1 (`X = -0.34 m`) RTX 3090 PCB, `814 mm²` die, cooler & caliper
  2. `hero_euv_zone2`     — Zone 2 (`X =  0.00 m`) `1:87` ASML EUV, `0.125 m` bus, `180t` & Zeiss mirror
  3. `hero_plasma_stage2` — Stage 2 (`X = 40.0 m`) LPP tin pancake, `r=0.016 m` plasma star & Zeiss dish
  4. `hero_cuda_zone3`    — Zone 3 (`X = +0.34 m`) Quartz sand, `SINCE 2006` steel rails & 6 AI blocks
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

from diorama_utils import _load_font  # noqa: E402
import hero_cuda_zone3  # noqa: E402
import hero_euv_zone2  # noqa: E402
import hero_gpu_zone1  # noqa: E402
import hero_plasma_stage2  # noqa: E402


def build_hero_assets(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """Build all 4 hero diorama & vacuum-chamber assemblies and return unified asset registry."""
    font_data = _load_font()
    assets: dict[str, Any] = {}
    assets.update(hero_gpu_zone1.build_zone1_gpu(col, mats, local_roots, font_data))
    assets.update(hero_euv_zone2.build_zone2_euv(col, mats, local_roots, font_data))
    assets.update(hero_plasma_stage2.build_stage2_plasma(col, mats, local_roots))
    assets.update(hero_cuda_zone3.build_zone3_cuda(col, mats, local_roots, font_data))
    return assets
