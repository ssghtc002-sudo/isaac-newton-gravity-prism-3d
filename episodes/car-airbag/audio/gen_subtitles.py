"""gen_subtitles.py — Pixel-locked `@zackdfilms` ASS subtitle generator for `car-airbag`.
Reads `audio/output/voice_manifest.json` -> `subtitles/subtitles.ass` (1080x1920,
Alignment=2, MarginV=416, \\pos(540,1504) -> Y=1504 px / NDC Y=-0.562, DejaVu Sans
62px Bold=-1, natural Sentence Case, 1-4 word single-line chunks, drops <= 29.00s).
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

import car_airbag_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
SUBTITLES_DIR = EP_DIR / "subtitles"
SUBTITLES_PATH = SUBTITLES_DIR / "subtitles.ass"
FONT_DST = SUBTITLES_DIR / "fonts" / "DejaVuSans-Bold.ttf"

PLAY_RES_X, PLAY_RES_Y = 1080, 1920
POS_X, POS_Y = 540, 1504
MARGIN_V = PLAY_RES_Y - POS_Y  # 416 px (Alignment=2 -> Y=1504 px, NDC Y=-0.562)
MAX_SUB_END_S = float(C.EV["subtitles_end"]) / float(C.FPS)  # 29.00 s
MAX_WORDS_PER_CHUNK, MAX_CHARS_PER_CHUNK = 4, 24
KEEP_UPPER = frozenset({"I", "N2", "MEMS", "G", "GS"})

ASS_HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {PLAY_RES_X}
PlayResY: {PLAY_RES_Y}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,2,60,60,{MARGIN_V},1
Style: Watermark,DejaVu Sans,30,&H8CFFFFFF,&H8CFFFFFF,&H96000000,&H96000000,-1,0,0,0,100,100,0,0,1,1.2,1.5,8,40,40,136,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,0:00:{int(C.DURATION_S):02d}.00,Watermark,,0,0,0,,{{\\an8\\pos(540,136)}}Goyal S Mo
"""


def _ensure_font() -> Path:
    FONT_DST.parent.mkdir(parents=True, exist_ok=True)
    if FONT_DST.is_file() and FONT_DST.stat().st_size > 10_000:
        return FONT_DST
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
        *sorted(EP_DIR.parent.glob("*/subtitles/fonts/DejaVuSans-Bold.ttf")),
    ]
    for src in candidates:
        if src.is_file() and src.resolve() != FONT_DST.resolve():
            shutil.copy2(src, FONT_DST)
            return FONT_DST
    raise FileNotFoundError(f"Missing DejaVuSans-Bold.ttf for subtitles: {FONT_DST}")


def _fmt_ass_time(sec: float) -> str:
    cs_total = int(round(max(0.0, sec) * 100.0))
    h, rem = divmod(cs_total, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("\u2014", " - ").replace("\u2013", "-").replace("\n", " ")).strip()
    text = text.replace("{", "(").replace("}", ")")
    letters = [ch for ch in text if ch.isalpha()]
    if len(letters) >= 4 and all(ch.isupper() for ch in letters):
        return " ".join(
            tok if re.sub(r"[^A-Za-z0-9]", "", tok).upper() in KEEP_UPPER
            else (tok.lower().capitalize() if i == 0 else tok.lower())
            for i, tok in enumerate(text.split())
        )
    return text


def _tval(item: dict[str, Any], *keys: str, default: float = 0.0) -> float:
    for k in keys:
        if item.get(k) is not None:
            return float(item[k])
    return default


def _extract_words(seg: dict[str, Any]) -> list[dict[str, Any]]:
    seg_text = str(seg.get("text", "")).strip()
    raw_words = seg.get("words") or []
    if raw_words:
        norm = [
            {"word": wt, "start_s": _tval(w, "start_s", "start", "t0"), "end_s": _tval(w, "end_s", "end", "t1")}
            for w in raw_words
            if (wt := str(w.get("word", w.get("text", ""))).strip())
        ]
        src_tokens = [t for t in re.split(r"\s+", seg_text) if t]
        if len(src_tokens) == len(norm):
            for tok, item in zip(src_tokens, norm):
                item["word"] = tok
        return norm

    tokens = [t for t in re.split(r"\s+", seg_text) if t]
    if not tokens:
        return []
    t0 = _tval(seg, "start_s", "start", "t0")
    t1 = _tval(seg, "end_s", "end", "t1", default=t0 + 0.4)
    span = max(0.08, t1 - t0)
    weights = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", tok))) for tok in tokens]
    total_w, cur, synth = float(sum(weights)), t0, []
    for tok, w in zip(tokens, weights):
        dt = span * (w / total_w)
        synth.append({"word": tok, "start_s": cur, "end_s": cur + dt})
        cur += dt
    return synth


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


def build_subtitles(
    manifest_path: Path = MANIFEST_PATH,
    out_path: Path = SUBTITLES_PATH,
) -> Path:
    """Build pixel-locked `@zackdfilms` ASS subtitles from `voice_manifest.json`."""
    _ensure_font()
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing voice manifest: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    segs = data.get("segments") or data.get("lines") or data.get("beats") or []

    raw_chunks = [c for seg in segs for c in _chunk_words(_extract_words(seg))]
    raw_chunks.sort(key=lambda c: c[0])

    events: list[str] = []
    max_end = 0.0
    for i, (s0, s1, txt) in enumerate(raw_chunks):
        if s0 >= MAX_SUB_END_S:
            break
        end_s = min(MAX_SUB_END_S, max(s0 + 0.16, s1 + 0.04))
        if i + 1 < len(raw_chunks) and raw_chunks[i + 1][0] > s0 + 0.08:
            end_s = min(end_s, raw_chunks[i + 1][0] - 0.01)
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
        f"last_end={max_end:.2f}s <= {MAX_SUB_END_S:.2f}s, "
        f"font={FONT_DST.name}, version={C.AUDIO_VERSION})"
    )
    return out_path


generate_subtitles = build_subtitles

if __name__ == "__main__":
    build_subtitles()
