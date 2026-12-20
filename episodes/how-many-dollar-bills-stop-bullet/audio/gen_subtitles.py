"""gen_subtitles.py — Pixel-Locked Zero-Dangling 1-4 Word Natural Sentence-Case ASS/SRT Generator (<= 105 lines)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import dollars_contract as C  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Zero-dangling 1-4 word display chunks mapped cleanly to exact manifest word counts per segment
_CARD_GROUPS: dict[str, tuple[tuple[int, str], ...]] = {
    "b1_hook": (
        (3, "A 9mm bullet"),
        (2, "slams straight"),
        (3, "into a stack"),
        (3, "of one-dollar bills."),
    ),
    "b2_cotton": (
        (2, "Dollar bills"),
        (2, "aren't paper—"),
        (3, "they're 75% cotton"),
        (3, "and 25% linen,"),
        (3, "just like fabric."),
    ),
    "b2_fibers": (
        (3, "Every single bill"),
        (3, "wraps tough fibers"),
        (3, "around the nose,"),
        (2, "draining energy"),
        (3, "as the bullet"),
        (2, "mushrooms wider."),
    ),
    "b3_confetti": (
        (3, "The front bills"),
        (3, "explode into confetti"),
        (3, "then the stack"),
        (3, "grabs it tighter"),
        (2, "and tighter"),
        (4, "until it finally stops—"),
    ),
    "b3_600": (
        (4, "around 600 bills deep."),
    ),
}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def generate_subtitles() -> int:
    fonts_dir = SUB_DIR / "fonts"
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)
    spec = C.SUBTITLE_SPEC
    font_file = str(spec.get("font_file", "DejaVuSans-Bold.ttf"))
    dst = fonts_dir / font_file
    if not dst.is_file():
        src = Path("/usr/share/fonts/truetype/dejavu") / font_file
        if src.is_file():
            shutil.copy2(src, dst)

    manifest = json.loads((EP_ROOT / "audio/output/voice_manifest.json").read_text(encoding="utf-8"))
    cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        words = line.get("words") or []
        groups = _CARD_GROUPS[line["id"]]
        idx = 0
        for n_w, label in groups:
            sl = words[idx : idx + n_w]
            idx += n_w
            if sl:
                cards.append({"text": label, "t0": float(sl[0]["t0"]), "t1": float(sl[-1]["t1"])})

    max_end = C.DURATION_S - 0.10
    for i, c in enumerate(cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(cards):
            nxt0 = cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if (0.0 <= nxt0 - c["t1"] <= 0.09) else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]",
        f"Title: {C.EPISODE_SLUG}",
        "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}",
        f"PlayResY: {C.RES_Y}",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(cards)} zero-dangling 1-4 word cards -> subtitles.ass", flush=True)
    return len(cards)


if __name__ == "__main__":
    generate_subtitles()
