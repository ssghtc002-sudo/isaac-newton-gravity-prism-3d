"""gen_subtitles.py — Pixel-Locked 1-3 Word ASS/SRT Subtitles (Zero Dangling Prepositions, Exact Manifest Sync)."""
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

import arrestor_contract as C  # noqa: E402
from studio_voice_sync import CLAUSE_END, HANGING, _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"
HANGING_EXT = set(HANGING) | {"per", "onto", "can"}


def _clean_chunks(words: list[dict[str, Any]], max_words: int = 3, max_chars: int = 22) -> list[dict[str, Any]]:
    """Group manifest words into 1-3 word single-line cards without ending on a dangling preposition/article."""
    clean_w = [w for w in words if str(w.get("text", "")).strip()]
    groups: list[list[dict[str, Any]]] = []
    buf: list[dict[str, Any]] = []

    def _flush() -> None:
        if buf:
            groups.append(list(buf))
            buf.clear()

    for idx, w in enumerate(clean_w):
        tok = str(w["text"]).strip()
        tok_low = tok.lower().strip(".,!?—")
        has_next = idx + 1 < len(clean_w)
        cand = " ".join([*(str(x["text"]).strip() for x in buf), tok])
        # Never park a hanging preposition/article as the trailing 3rd word when more words follow!
        if buf and (
            len(buf) >= max_words
            or len(cand) > max_chars
            or (len(buf) == max_words - 1 and has_next and tok_low in HANGING_EXT)
        ):
            _flush()
        buf.append(w)
        cur_txt = " ".join(str(x["text"]).strip() for x in buf)
        if tok.endswith(CLAUSE_END) or (len(buf) >= 2 and tok_low not in HANGING_EXT and len(cur_txt) >= 12):
            _flush()
    _flush()

    # Post-pass: pull any remaining trailing hanging word onto the next card if within limits
    for i in range(len(groups) - 1):
        while len(groups[i]) >= 2:
            last_low = str(groups[i][-1]["text"]).strip().lower().strip(".,!?—")
            if last_low not in HANGING_EXT:
                break
            nxt_cand = " ".join(str(x["text"]).strip() for x in [groups[i][-1], *groups[i + 1]])
            if len(groups[i + 1]) + 1 <= max_words and len(nxt_cand) <= max_chars:
                groups[i + 1].insert(0, groups[i].pop())
            else:
                break

    return [
        {
            "text": " ".join(str(x["text"]).strip() for x in g),
            "t0": float(g[0]["t0"]),
            "t1": float(g[-1]["t1"]),
        }
        for g in groups if g
    ]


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
    max_end = C.DURATION_S - 0.08
    all_cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        all_cards.extend(_clean_chunks(line.get("words") or [], max_words=max_words, max_chars=max_chars))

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
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} clean 1-3 word cards -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
