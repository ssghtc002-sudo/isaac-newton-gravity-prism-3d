"""gen_subtitles.py — Pixel-Locked 1-3 Word ASS/SRT Subtitles via `studio_voice_sync` (<= 35 lines)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import glockswitch_contract as C  # noqa: E402
from studio_voice_sync import build_synced_subtitles  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
FONTS_DIR = SUB_DIR / "fonts"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"


def generate_subtitles() -> int:
    return build_synced_subtitles(C, EP_ROOT)


if __name__ == "__main__":
    generate_subtitles()
