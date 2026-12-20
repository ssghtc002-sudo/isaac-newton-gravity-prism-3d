"""gen_subtitles.py — Pixel-Locked 1-4 Word Natural-Phrase ASS/SRT Subtitles (ZERO dangling prepositions, <= 95 lines)."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gastank_contract as C  # noqa: E402
from studio_voice_sync import HANGING, _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"


def _chunk_clean_phrases(words: list[dict[str, Any]], max_words: int = 4, max_chars: int = 23) -> list[dict[str, Any]]:
    """Group waveform-locked words into 1-4 word single-line cards with ZERO dangling prepositions/articles."""
    cards: list[dict[str, Any]] = []
    i, n = 0, len(words)
    while i < n:
        end = min(n, i + max_words)
        while end > i + 1 and len(" ".join(w["text"] for w in words[i:end])) > max_chars:
            end -= 1
        # Avoid leaving a dangling preposition/article at the end of a card if next word exists
        while end > i + 1 and end < n and words[end - 1]["text"].lower().strip(".,!?—") in HANGING:
            end -= 1
        # Avoid stranding a single word when it cleanly joins the previous card or can split 2+2
        if n - end == 1 and end - i >= 3:
            end -= 1
            while end > i + 1 and words[end - 1]["text"].lower().strip(".,!?—") in HANGING:
                end -= 1
        seg = words[i:end]
        cards.append({"text": " ".join(w["text"] for w in seg).strip(), "t0": float(seg[0]["t0"]), "t1": float(seg[-1]["t1"])})
        i = end
    return cards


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
    all_cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        all_cards.extend(_chunk_clean_phrases(line.get("words") or [], max_words=4, max_chars=23))

    max_end = C.DURATION_S - 1.0  # Drop >= 1.0s early on silent finale
    for idx, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if idx + 1 < len(all_cards):
            nxt0 = all_cards[idx + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]", f"Title: {C.EPISODE_SLUG}", "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}", f"PlayResY: {C.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} clean 1-4 word cards (zero dangling prepositions) -> subtitles.ass", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
