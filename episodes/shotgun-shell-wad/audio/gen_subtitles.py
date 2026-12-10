"""gen_subtitles.py — V19 Pixel-Locked `@zackdfilms` ASS/SRT Subtitle Generator (<= 170 lines)."""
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

import shotgun_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUB_DIR = EP_ROOT / "subtitles"
FONTS_DIR = SUB_DIR / "fonts"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

HANGING = {
    "a", "an", "the", "of", "in", "to", "with", "and", "or", "at", "while",
    "that", "this", "its", "is", "are", "all", "into", "until", "before", "when", "but", "like",
}
CLAUSE_END = (".", ",", "!", "?", ";", ":", "—")


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _ensure_font() -> Path:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    font_file = str(C.SUBTITLE_SPEC.get("font_file", "DejaVuSans-Bold.ttf"))
    dst = FONTS_DIR / font_file
    if not dst.is_file():
        src = Path("/usr/share/fonts/truetype/dejavu") / font_file
        if src.is_file():
            shutil.copy2(src, dst)
    return dst


def _normalize_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Split joined em-dash tokens cleanly while preserving natural sentence-case casing."""
    out: list[dict[str, Any]] = []
    for w in words:
        tok = str(w["text"]).strip()
        if not tok:
            continue
        t0, t1 = float(w["t0"]), float(w["t1"])
        if "—" in tok and len(tok) > 1:
            parts = [p for p in re.split(r"(—)", tok) if p]
            merged: list[str] = []
            for p in parts:
                if p == "—" and merged:
                    merged[-1] += "—"
                elif p != "—":
                    merged.append(p)
            span = max(0.08, t1 - t0)
            for i, m in enumerate(merged):
                out.append({"text": m, "t0": t0 + span * i / len(merged), "t1": t0 + span * (i + 1) / len(merged)})
        else:
            out.append({"text": tok, "t0": t0, "t1": t1})
    return out


def _chunk_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group into natural 1-4 word single-line sentence-case cards (<= max_chars/line)."""
    max_words = int(C.SUBTITLE_SPEC.get("max_words", 4))
    max_chars = int(C.SUBTITLE_SPEC.get("max_chars", 24))
    cards: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []

    def _flush() -> None:
        if not buf:
            return
        txt = " ".join(w["text"] for w in buf).strip()
        cards.append({"text": txt, "t0": float(buf[0]["t0"]), "t1": float(buf[-1]["t1"])})
        buf.clear()

    for w in _normalize_words(words):
        tok = w["text"].strip()
        cand = " ".join([*(x["text"] for x in buf), tok])
        if buf and (len(buf) >= max_words or len(cand) > max_chars):
            # Avoid leaving a dangling article/preposition at the end of the previous card
            carry = buf.pop() if len(buf) >= 3 and buf[-1]["text"].lower().strip(".,!?—") in HANGING else None
            _flush()
            if carry is not None:
                buf.append(carry)
        buf.append({"text": tok, "t0": w["t0"], "t1": w["t1"]})
        if tok.endswith(CLAUSE_END) or (len(buf) >= 3 and tok.lower().strip(".,!?—") not in HANGING):
            _flush()
    _flush()
    return cards


def generate_subtitles() -> int:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    _ensure_font()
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

    # Pass 1: clamp bounds strictly within [0, max_end]
    for c in all_cards:
        c["t0"] = max(0.0, min(max_end - 0.08, c["t0"]))
        c["t1"] = max(c["t0"] + 0.08, min(max_end, c["t1"]))
    # Pass 2: strictly non-overlapping monotonic stitching
    for i in range(len(all_cards) - 1):
        c, nxt = all_cards[i], all_cards[i + 1]
        if nxt["t0"] < c["t0"] + 0.08:
            nxt["t0"] = min(max_end - 0.08, c["t0"] + 0.08)
            nxt["t1"] = max(nxt["t0"] + 0.08, nxt["t1"])
        gap = nxt["t0"] - c["t1"]
        c["t1"] = nxt["t0"] if gap <= 0.14 else min(c["t1"], nxt["t0"] - 0.01)

    spec = C.SUBTITLE_SPEC
    font_name = str(spec.get("font_name", "DejaVu Sans"))
    font_size = int(spec.get("font_size", 62))
    margin_v = int(spec.get("margin_v", 390))
    outline_px = int(spec.get("outline_px", 4))
    shadow_px = int(spec.get("shadow_px", 2))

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
        # Pixel-locked MarginV=390 -> baseline ~Y=1502px (NDC Y = -0.562), Size=62, White + 4px Black outline, ZERO 2D watermark
        f"Style: Default,{font_name},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline_px},{shadow_px},2,60,60,{margin_v},1",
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
    print(f"[Subtitles] Wrote {len(all_cards)} pixel-locked cards -> {ASS_PATH.name} (MarginV={margin_v}, Size={font_size})", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
