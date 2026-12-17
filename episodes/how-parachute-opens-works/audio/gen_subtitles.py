"""gen_subtitles.py — Pixel-Locked 1-3 Word ASS/SRT Subtitles delegating to `studio_voice_sync`."""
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

import parachute_contract as C  # noqa: E402
from studio_voice_sync import _chunk_words, _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"


def _split_multiword_tokens(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Split multi-word edge-tts WordBoundary tokens proportionally to keep cards crisp 1-3 words."""
    out: list[dict[str, Any]] = []
    for w in words:
        parts = str(w["text"]).strip().split()
        if len(parts) <= 1:
            out.append(w)
            continue
        t0, t1 = float(w["t0"]), float(w["t1"])
        span = max(0.04, t1 - t0)
        tot_ch = max(1, sum(len(p) for p in parts))
        cur = t0
        for p in parts:
            dt = span * (len(p) / tot_ch)
            out.append({"text": p, "t0": round(cur, 4), "t1": round(cur + dt, 4)})
            cur += dt
    return out


DANGLING = {"a", "an", "the", "of", "in", "to", "with", "and", "or", "at", "on", "for", "into", "your", "off"}


def _chunk_clean(words: list[dict[str, Any]], max_words: int = 3, max_chars: int = 22) -> list[dict[str, Any]]:
    """Build crisp 1-4 word single-line lowercase subtitle chunks with zero dangling prepositions."""
    raw = _chunk_words(words, max_words=max_words, max_chars=max_chars)
    cards: list[dict[str, Any]] = []
    # Re-join any single dangling word from end of card onto start of next card cleanly
    w_cards = [c["text"].split() for c in raw]
    i = 0
    while i < len(raw):
        cur_w = w_cards[i]
        while i + 1 < len(raw) and len(cur_w) >= 2 and cur_w[-1].lower().strip(".,!?—") in DANGLING:
            if len(w_cards[i + 1]) < 4 and len(" ".join([cur_w[-1], *w_cards[i + 1]])) <= 24:
                moved = cur_w.pop()
                w_cards[i + 1].insert(0, moved)
                mid = round(0.65 * raw[i]["t1"] + 0.35 * raw[i]["t0"], 4)
                raw[i]["t1"] = mid
                raw[i + 1]["t0"] = mid
            else:
                break
        txt = " ".join(cur_w).strip().lower()
        if txt:
            cards.append({"text": txt, "t0": raw[i]["t0"], "t1": raw[i]["t1"]})
        i += 1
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
    max_words = min(3, int(spec.get("max_words", 3)))
    max_chars = min(22, int(spec.get("max_chars", 22)))
    all_cards: list[dict[str, Any]] = []
    max_end = C.DURATION_S - 1.05  # Drop > 1.0s early on calm sunlit glide finale

    for line in manifest["lines"]:
        words = _split_multiword_tokens(line.get("words") or [])
        all_cards.extend(_chunk_clean(words, max_words=max_words, max_chars=max_chars))

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]", f"Title: {C.EPISODE_SLUG}", "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}", f"PlayResY: {C.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, 1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} tight 1-4 word lowercase cards -> subtitles.ass", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
