"""
gen_subtitles.py — Pixel-locked `@zackdfilms` ASS subtitle generator for `impossible-ai-chip`.
Reads `audio/output/voice_manifest.json` and writes `subtitles/subtitles.ass`
(1080x1920, DejaVuSans-Bold 62px, MarginV=385 -> Y~1502px / NDC Y~-0.565, 1-3 word chunks).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import chip_contract as C

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUBTITLES_PATH = EP_DIR / "subtitles" / "subtitles.ass"
MAX_SUB_END_S = 29.0  # 1.0s silent finale before 30.0s loop
MAX_WORDS_PER_CHUNK = 3
MAX_CHARS_PER_CHUNK = 22

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVuSans-Bold,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,3.5,1.5,2,60,60,385,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    cs_total = int(round(sec * 100.0))
    h = cs_total // 360000
    m = (cs_total % 360000) // 6000
    s = (cs_total % 6000) // 100
    cs = cs_total % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean_text(text: str) -> str:
    text = text.replace("\u2014", " — ").replace("\u2013", "-")
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("{", "(").replace("}", ")")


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
        projected_len = len(" ".join([str(x["word"]) for x in buf] + [wtxt]))
        if buf and (len(buf) >= MAX_WORDS_PER_CHUNK or projected_len > MAX_CHARS_PER_CHUNK):
            flush()
        buf.append(w)
        if wtxt[-1] in ".?!,;:\u2014":
            flush()
    flush()
    return chunks


def build_subtitles(
    manifest_path: Path = MANIFEST_PATH,
    out_path: Path = SUBTITLES_PATH,
) -> Path:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_chunks: list[tuple[float, float, str]] = []
    for line in data.get("lines", []):
        words = line.get("words") or []
        if words:
            raw_chunks.extend(_chunk_words(words))
        else:
            txt = _clean_text(str(line.get("text", "")))
            if txt:
                raw_chunks.append((float(line["start_s"]), float(line["end_s"]), txt))

    events: list[str] = []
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
        events.append(
            f"Dialogue: 0,{_fmt_ass_time(s0)},{_fmt_ass_time(end_s)},Default,,0,0,0,,{txt}"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")
    print(f"[gen_subtitles] Wrote {out_path} ({len(events)} cues, audioVersion={C.AUDIO_VERSION})")
    return out_path


def main() -> None:
    build_subtitles()


if __name__ == "__main__":
    main()
