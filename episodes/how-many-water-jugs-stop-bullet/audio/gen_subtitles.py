"""gen_subtitles.py — Pixel-Locked 1-4 Word Zero-Dangling ASS/SRT Subtitle Builder (V2 Phrase-Clean, <= 145 lines)."""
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

import waterjugs_contract as C  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Never split right after articles, prepositions, numerals ("two", "three", "800") or compound modifiers!
DANGLING = {
    "a", "an", "the", "of", "in", "to", "with", "and", "or", "at", "on", "for",
    "that", "this", "its", "is", "are", "all", "into", "than", "so", "while",
    "few", "two", "three", "800", "first", "way", "straight", "through", "fire", "times",
    "slower", "rifle",
}
# Natural phrase-ending breaks so "You'd expect", "the faster rifle bullet", "while the slower 9mm" stay intact!
PHRASE_FLUSH = {"expect", "9mm", "faster", "rows", "jugs", "deeper", "air", "it", "harder", "back", "round", "inside", "intact"}
CLAUSE_END = (".", ",", "!", "?", ";", ":", "—")


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _clean_word(txt: str) -> str:
    return txt.lower().strip(".,!?;:—")


def _chunk_line_clean(words: list[dict[str, Any]], max_words: int = 4, max_chars: int = 26) -> list[dict[str, Any]]:
    """Group 1-4 words per single line with ZERO dangling prepositions/numerals (never splits 'two rows')."""
    cards: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []

    def _flush() -> None:
        if not buf:
            return
        txt = " ".join(w["text"] for w in buf).strip().rstrip("—")
        cards.append({"text": txt, "t0": float(buf[0]["t0"]), "t1": float(buf[-1]["t1"])})
        buf.clear()

    n = len(words)
    for i, w in enumerate(words):
        tok = str(w["text"]).strip()
        if not tok:
            continue
        cand = " ".join([*(x["text"] for x in buf), tok])
        if buf and (len(buf) >= max_words or len(cand) > max_chars):
            carry: list[dict[str, Any]] = []
            while len(buf) >= 2 and _clean_word(buf[-1]["text"]) in DANGLING and _clean_word(buf[-1]["text"]) != "times":
                carry.insert(0, buf.pop())
            _flush()
            buf.extend(carry)

        buf.append({"text": tok, "t0": float(w["t0"]), "t1": float(w["t1"])})
        is_last = (i == n - 1)
        last_clean = _clean_word(tok)
        nxt_clean = _clean_word(words[i + 1]["text"]) if (i + 1 < n) else ""
        rem = n - 1 - i
        cur_txt = " ".join(x["text"] for x in buf)

        if tok.endswith(CLAUSE_END) or is_last:
            _flush()
        elif last_clean in PHRASE_FLUSH and len(buf) >= 2 and rem >= 2 and not (last_clean == "faster" and nxt_clean == "rifle"):
            _flush()
        elif last_clean == "bullet" and len(buf) >= 2 and rem >= 3 and nxt_clean == "to":
            _flush()
        elif len(buf) >= 3 and last_clean not in DANGLING and len(cur_txt) >= 15 and rem >= 2:
            _flush()
    _flush()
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
        all_cards.extend(_chunk_line_clean(line.get("words") or [], max_words=4, max_chars=25))

    max_end = C.DURATION_S - 1.05  # Guaranteed >= 1.0s clean visual finale!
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
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [
        f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards
    ]
    srt_lines = [
        f"{idx}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for idx, c in enumerate(all_cards, start=1)
    ]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} zero-dangling 1-4 word cards -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
