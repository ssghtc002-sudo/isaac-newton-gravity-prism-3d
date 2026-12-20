"""gen_subtitles.py — Natural 1-4 Word Phrase-Chunked Pixel-Locked ASS/SRT Generator (<= 110 lines)."""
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

import cardoor_contract as C  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Exact natural 1-4 word phrase boundaries (100% verbatim locked script, zero orphans or dangling prepositions)
PHRASE_CHUNKS: dict[str, tuple[tuple[int, str], ...]] = {
    "b1a_hook_hit": ((3, "A 9mm bullet"), (4, "hits a car door.")),
    "b1b_myth_bust": ((3, "Most people think"), (3, "the steel door"), (3, "will stop it."), (2, "It won't.")),
    "b2a_hollow_inside": (
        (4, "Inside, a car door"),
        (4, "is mostly empty air,"),
        (4, "just two thin sheets"),
        (2, "of metal"),
        (4, "and a window motor."),
    ),
    "b2b_punch_through": ((3, "The bullet punches"), (2, "straight through"), (2, "both sides.")),
    "b3_engine_block": (
        (3, "Only one part"),
        (3, "of a car"),
        (2, "stops bullets:"),
        (2, "the solid"),
        (2, "engine block."),
    ),
}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def generate_subtitles() -> int:
    """Emit pixel-locked natural phrase ASS + SRT anchored to existing voice_manifest.json (zero audio edits)."""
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
    all_cards: list[dict[str, Any]] = []
    max_end = C.DURATION_S - 0.08

    for line in manifest["lines"]:
        lid = str(line["id"])
        words = line.get("words") or []
        chunks = PHRASE_CHUNKS[lid]
        assert sum(n for n, _ in chunks) == len(words), f"Word count mismatch in {lid}: {len(words)}"
        idx = 0
        for n_words, text in chunks:
            w_slice = words[idx : idx + n_words]
            idx += n_words
            all_cards.append({"text": text, "t0": float(w_slice[0]["t0"]), "t1": float(w_slice[-1]["t1"])})

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            if 0.0 <= nxt0 - c["t1"] <= 0.08:
                c["t1"] = max(c["t0"] + 0.06, nxt0)
            else:
                c["t1"] = min(c["t1"], nxt0 - 0.01)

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
        f"Style: Default,{spec['font_name']},{int(spec['font_size'])},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{int(spec['outline_px'])},{int(spec['shadow_px'])},2,60,60,{int(spec['margin_v'])},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [
        f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards
    ]
    srt_lines = [
        f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, start=1)
    ]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} natural phrase cards -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
