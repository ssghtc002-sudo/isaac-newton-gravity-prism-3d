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

import sniper_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUB_DIR = EP_ROOT / "subtitles"
FONTS_DIR = SUB_DIR / "fonts"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

HANGING = {
    "a", "an", "the", "of", "in", "to", "with", "and", "or", "at",
    "that", "this", "its", "is", "are", "all", "into", "until", "before",
    "when", "but", "for", "as", "would", "called",
}
CLAUSE_END = (".", ",", "!", "?", ";", ":", "\u2014")


def _ensure_font() -> Path:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    dst = FONTS_DIR / str(C.SUBTITLE_SPEC["font_file"])
    if dst.is_file():
        return dst
    candidates = (
        Path("/usr/share/fonts/truetype/dejavu") / dst.name,
        EP_ROOT.parent / "how-silencer-works" / "subtitles" / "fonts" / dst.name,
    )
    for src in candidates:
        if src.is_file():
            shutil.copy2(src, dst)
            return dst
    raise FileNotFoundError(f"Could not locate font {dst.name}")


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _split_emdash(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for w in words:
        tok = str(w["text"]).strip()
        if "\u2014" in tok and len(tok) > 1:
            parts = [p for p in tok.split("\u2014") if p]
            if len(parts) == 2:
                mid = 0.5 * (float(w["t0"]) + float(w["t1"]))
                out.append({"text": f"{parts[0]}\u2014", "t0": float(w["t0"]), "t1": mid})
                out.append({"text": parts[1], "t0": mid, "t1": float(w["t1"])})
                continue
        out.append({"text": tok, "t0": float(w["t0"]), "t1": float(w["t1"])})
    return out


def _chunk_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group into natural 1-4 word single-line sentence-case cards (<= max_chars)."""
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

    for w in _split_emdash(words):
        tok = w["text"].strip()
        if not tok:
            continue
        cand = " ".join([*(x["text"] for x in buf), tok])
        if buf and (len(buf) >= max_words or len(cand) > max_chars):
            _flush()
        buf.append({"text": tok, "t0": w["t0"], "t1": w["t1"]})
        clean = tok.lower().strip(".,!?;:\u2014")
        if tok.endswith(CLAUSE_END) or (len(buf) >= 3 and clean not in HANGING):
            _flush()
    _flush()
    return cards


def generate_subtitles() -> int:
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    _ensure_font()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_cards: list[dict[str, Any]] = []
    max_end = C.DURATION_S - 0.15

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

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.08, c["t0"]))
        c["t1"] = max(c["t0"] + 0.08, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            if nxt0 - c["t1"] <= 0.14:
                c["t1"] = max(c["t0"] + 0.08, nxt0)
            else:
                c["t1"] = min(c["t1"], nxt0 - 0.01)

    spec = C.SUBTITLE_SPEC
    style_line = (
        f"Style: Default,{spec['font_name']},{spec['font_size']},"
        "&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,"
        f"{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1"
    )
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
        style_line,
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
        f"(MarginV={spec['margin_v']}, Size={spec['font_size']})",
        flush=True,
    )
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
