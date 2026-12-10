"""gen_subtitles.py — V19 Pixel-Locked `@zackdfilms` ASS/SRT Subtitle Generator (<= 160 lines)."""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
if str(EP_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(EP_ROOT / "src"))

import minigun_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUB_DIR = EP_ROOT / "subtitles"
FONTS_DIR = SUB_DIR / "fonts"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"
SYS_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

HANGING = {
    "a", "an", "the", "of", "in", "to", "with", "and", "or", "at",
    "that", "this", "its", "is", "are", "all", "into", "until", "before", "when", "but", "as",
}
CLAUSE_END = (".", ",", "!", "?", ";", ":", "—")


def _ensure_font() -> Path:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    dst = FONTS_DIR / C.SUBTITLE_SPEC["font_file"]
    if not dst.is_file() and SYS_FONT.is_file():
        shutil.copy2(SYS_FONT, dst)
    return dst


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _expand_em_dash(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Split any compound 'word1—word2' token cleanly while keeping proportional timestamps."""
    out: list[dict[str, Any]] = []
    for w in words:
        tok = str(w["text"]).strip()
        if "—" in tok and tok != "—":
            parts = [p for p in tok.split("—") if p]
            if len(parts) >= 2:
                t0, t1 = float(w["t0"]), float(w["t1"])
                span = max(0.08, t1 - t0)
                for i, p in enumerate(parts):
                    lbl = f"{p}—" if i < len(parts) - 1 else p
                    out.append({"text": lbl, "t0": t0 + span * i / len(parts), "t1": t0 + span * (i + 1) / len(parts)})
                continue
        out.append(w)
    return out


def _chunk_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group into natural 1-4 word single-line sentence-case cards (<= max_chars)."""
    max_words = int(C.SUBTITLE_SPEC["max_words"])
    max_chars = int(C.SUBTITLE_SPEC["max_chars"])
    cards: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []

    def _flush() -> None:
        if not buf:
            return
        txt = " ".join(w["text"] for w in buf).strip().replace("—", "")
        if txt:
            cards.append({"text": txt, "t0": float(buf[0]["t0"]), "t1": float(buf[-1]["t1"])})
        buf.clear()

    for w in _expand_em_dash(words):
        tok = str(w["text"]).strip()
        if not tok:
            continue
        cand = " ".join([*(x["text"] for x in buf), tok]).replace("—", "")
        if buf and (len(buf) >= max_words or len(cand) > max_chars):
            _flush()
        buf.append({"text": tok, "t0": w["t0"], "t1": w["t1"]})
        clean_low = tok.lower().strip(".,!?;:—")
        if tok.endswith(CLAUSE_END) or (len(buf) >= 3 and clean_low not in HANGING):
            _flush()
    _flush()
    return cards


def generate_subtitles() -> int:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    font_dst = _ensure_font()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_cards: list[dict[str, Any]] = []
    max_end = C.DURATION_S - 0.12

    for line in manifest["lines"]:
        words = line.get("words") or []
        if not words:
            toks = re.findall(r"\S+", line["text"])
            span = max(0.1, float(line["t1"]) - float(line["t0"]))
            words = [
                {"text": t, "t0": line["t0"] + span * i / len(toks), "t1": line["t0"] + span * (i + 1) / len(toks)}
                for i, t in enumerate(toks)
            ]
        all_cards.extend(_chunk_words(words))

    # Enforce monotonic, zero-overlap timings & slight micro-gap smoothing
    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.08, c["t0"]))
        c["t1"] = max(c["t0"] + 0.08, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            if nxt0 - c["t1"] <= 0.14:
                c["t1"] = max(c["t0"] + 0.08, nxt0)
            else:
                c["t1"] = min(c["t1"], nxt0 - 0.01)

    sp = C.SUBTITLE_SPEC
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
        # Pixel-locked MarginV=390 -> NDC Y = -0.562, Size=62, White + 4px Black outline, ZERO 2D watermark
        f"Style: Default,{sp['font_name']},{sp['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{sp['outline_px']},{sp['shadow_px']},2,60,60,{sp['margin_v']},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    ass_lines = [header]
    srt_lines: list[str] = []
    for idx, c in enumerate(all_cards, start=1):
        ass_lines.append(f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}")
        srt_lines.append(f"{idx}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n")

    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(
        f"[Subtitles] Wrote {len(all_cards)} pixel-locked cards -> {ASS_PATH.name} "
        f"(MarginV={sp['margin_v']}, Size={sp['font_size']}, font={font_dst.name})",
        flush=True,
    )
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
