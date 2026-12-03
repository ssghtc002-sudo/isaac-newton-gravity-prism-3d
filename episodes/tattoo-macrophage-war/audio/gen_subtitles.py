"""
gen_subtitles.py — Pixel-locked `@zackdfilms` ASS subtitle generator for `tattoo-macrophage-war`.
Copies DejaVuSans-Bold.ttf, reads `audio/output/voice_manifest.json`, and writes
`subtitles/subtitles.ass` (1080x1920, Alignment=5, \\pos(540,1504) -> NDC Y=-0.567,
natural Sentence Case, 1-4 word single-line chunks, drops >=1.2s before 30.0s loop).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import tmw_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUBTITLES_DIR = EP_DIR / "subtitles"
SUBTITLES_PATH = SUBTITLES_DIR / "subtitles.ass"
FONT_SRC = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_DST = SUBTITLES_DIR / "fonts" / "DejaVuSans-Bold.ttf"

POS_X, POS_Y = 540, 1504  # NDC Y = 1 - 2*(1504/1920) = -0.5667 (inside Y=1470..1540 px)
MAX_SUB_END_S = 28.75     # >= 1.25s silent finale before 30.0s loop
MAX_WORDS_PER_CHUNK = 4
MAX_CHARS_PER_CHUNK = 24

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVuSans-Bold,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3.5,1.5,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ensure_font() -> Path:
    FONT_DST.parent.mkdir(parents=True, exist_ok=True)
    if not FONT_SRC.is_file():
        raise FileNotFoundError(f"Missing system font: {FONT_SRC}")
    if not FONT_DST.is_file() or FONT_DST.stat().st_size != FONT_SRC.stat().st_size:
        shutil.copy2(FONT_SRC, FONT_DST)
    return FONT_DST


def _fmt_ass_time(sec: float) -> str:
    cs_total = int(round(max(0.0, sec) * 100.0))
    h = cs_total // 360000
    m = (cs_total % 360000) // 6000
    s = (cs_total % 6000) // 100
    cs = cs_total % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean_text(text: str) -> str:
    text = text.replace("\u2014", " - ").replace("\u2013", "-")
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("{", "(").replace("}", ")")


def _align_punctuation(words: list[dict[str, Any]], seg_text: str) -> list[dict[str, Any]]:
    """Preserve natural sentence punctuation and casing from segment text onto WordBoundary tokens."""
    src_tokens = [t for t in re.split(r"\s+", seg_text.strip()) if t]
    if len(src_tokens) != len(words):
        return words
    aligned: list[dict[str, Any]] = []
    for tok, w in zip(src_tokens, words):
        aligned.append({"word": tok, "start_s": float(w["start_s"]), "end_s": float(w["end_s"])})
    return aligned


def _chunk_words(words: list[dict[str, Any]]) -> list[tuple[float, float, str]]:
    chunks: list[tuple[float, float, str]] = []
    buf: list[dict[str, Any]] = []

    def flush() -> None:
        if not buf:
            return
        txt = _clean_text(" ".join(str(w["word"]) for w in buf))
        if txt:
            chunks.append((float(buf[0]["start_s"]), float(buf[-1]["end_s"]), txt))
        buf.clear()

    for w in words:
        wtxt = str(w.get("word", "")).strip()
        if not wtxt:
            continue
        projected = " ".join([str(x["word"]) for x in buf] + [wtxt])
        if buf and (len(buf) >= MAX_WORDS_PER_CHUNK or len(projected) > MAX_CHARS_PER_CHUNK):
            flush()
        buf.append(w)
        if wtxt[-1] in ".?!,;:\u2014":
            flush()
    flush()
    return chunks


def generate_subtitles(
    manifest_path: Path = MANIFEST_PATH,
    out_path: Path = SUBTITLES_PATH,
) -> Path:
    _ensure_font()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    segs = data.get("segments") or data.get("lines") or []
    raw_chunks: list[tuple[float, float, str]] = []

    for seg in segs:
        seg_text = str(seg.get("text", ""))
        words = seg.get("words") or []
        if words:
            raw_chunks.extend(_chunk_words(_align_punctuation(words, seg_text)))
        else:
            txt = _clean_text(seg_text)
            if txt:
                raw_chunks.append((float(seg["start_s"]), float(seg["end_s"]), txt))

    events: list[str] = []
    max_end = 0.0
    for i, (s0, s1, txt) in enumerate(raw_chunks):
        if s0 >= MAX_SUB_END_S:
            break
        end_s = min(MAX_SUB_END_S, max(s0 + 0.16, s1 + 0.04))
        if i + 1 < len(raw_chunks):
            next_s0 = raw_chunks[i + 1][0]
            if next_s0 > s0 + 0.08:
                end_s = min(end_s, next_s0 - 0.01)
        if end_s <= s0 + 0.04:
            continue
        max_end = max(max_end, end_s)
        events.append(
            f"Dialogue: 0,{_fmt_ass_time(s0)},{_fmt_ass_time(end_s)},"
            f"Default,,0,0,0,,{{\\pos({POS_X},{POS_Y})}}{txt}"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")
    print(
        f"[gen_subtitles] Wrote {out_path} ({len(events)} cues, "
        f"last_end={max_end:.2f}s <= {MAX_SUB_END_S:.2f}s, font={FONT_DST.name}, version={C.AUDIO_VERSION})"
    )
    return out_path


build_subtitles = generate_subtitles


def main() -> None:
    generate_subtitles()


if __name__ == "__main__":
    main()
