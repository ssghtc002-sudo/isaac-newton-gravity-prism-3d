"""
sub_ass.py — V17 Pixel-Locked `.ass` & `.srt` generation + pixel/NDC verification
for `how-bulletproof-vest-works` ("How a Bulletproof Vest Works").
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sub_chunker import (
    MAX_CHUNK_CHARS,
    MAX_CHUNK_WORDS,
    MIN_CHUNK_WORDS,
    _apply_finale_drop_and_quantize,
    _chunk_line_single_line,
    _is_forbidden_all_caps,
    _sanitize_word,
)

# ── V17 Pixel-Locked `@zackdfilms` Visual Constants ──
PLAY_RES_X = 1080
PLAY_RES_Y = 1920
POS_X = 540
POS_Y = 1504  # Exact center Y = 1504 px -> NDC Y = 1 - 2*(1504/1920) = -0.5667 (inside 1470..1540 px)
POS_TAG = f"{{\\an5\\pos({POS_X},{POS_Y})}}"

FONT_NAME = "DejaVu Sans"
FONT_SIZE = 62                   # 3.23% of 1920 px
BOLD_FLAG = -1
PRIMARY_COLOUR = "&H00FFFFFF"    # Pure white (#FFFFFF)
SECONDARY_COLOUR = "&H00FFFFFF"  # Pure white (ZERO multi-color karaoke)
OUTLINE_COLOUR = "&H00000000"    # Pure black (#000000)
BACK_COLOUR = "&H80000000"       # Tight 50% black shadow
BORDER_STYLE = 1                 # Outline + drop shadow (ZERO background box)
OUTLINE_PX = 3.5
SHADOW_PX = 2
ALIGNMENT = 5                    # Middle-center (mathematically guaranteed Y = 1504 px with \pos)
MARGIN_L = 60
MARGIN_R = 60
MARGIN_V = PLAY_RES_Y - POS_Y    # 416 px reference margin

_ASS_TAG_RE = re.compile(r"\{[^}]*\}")
_FORBIDDEN_KARAOKE_RE = re.compile(r"\\(?:kf|ko|k|1c|2c|3c|4c|c)(?=[0-9&\\}])", re.IGNORECASE)
_SRT_TIME_RE = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})\s+-->\s+(\d{2}):(\d{2}):(\d{2}),(\d{3})$"
)


def _fmt_ass_time(sec: float) -> str:
    cs_tot = max(0, int(round(sec * 100.0)))
    h = cs_tot // 360000
    m = (cs_tot % 360000) // 6000
    s = (cs_tot % 6000) // 100
    cs = cs_tot % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _parse_ass_time(ts: str) -> float:
    h, m, rest = ts.strip().split(":")
    s, cs = rest.split(".")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(cs) / 100.0


def _fmt_srt_time(sec: float) -> str:
    ms_tot = max(0, int(round(sec * 1000.0)))
    h = ms_tot // 3600000
    m = (ms_tot % 3600000) // 60000
    s = (ms_tot % 60000) // 1000
    ms = ms_tot % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_subtitle_files(
    lines: list[dict[str, Any]],
    ass_path: Path,
    srt_path: Path,
    title: str,
    max_end_s: float,
    finale_drop_max_s: float | None = None,
) -> dict[str, Any]:
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.parent.mkdir(parents=True, exist_ok=True)

    raw_chunks: list[tuple[int, float, float, list[dict[str, Any]]]] = []
    for line_idx, ln in enumerate(lines):
        for ch in _chunk_line_single_line(ln["words"]):
            raw_chunks.append((line_idx, float(ch[0]["t0"]), float(ch[-1]["t1"]), ch))

    final_chunks = _apply_finale_drop_and_quantize(
        raw_chunks, max_end_s=max_end_s, finale_drop_max_s=finale_drop_max_s
    )

    ass_header = "\n".join([
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        f"PlayResX: {PLAY_RES_X}",
        f"PlayResY: {PLAY_RES_Y}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        (
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding"
        ),
        (
            f"Style: Default,{FONT_NAME},{FONT_SIZE},{PRIMARY_COLOUR},{SECONDARY_COLOUR},"
            f"{OUTLINE_COLOUR},{BACK_COLOUR},{BOLD_FLAG},0,0,0,100,100,0,0,"
            f"{BORDER_STYLE},{OUTLINE_PX:.1f},{SHADOW_PX},{ALIGNMENT},{MARGIN_L},{MARGIN_R},{MARGIN_V},1"
        ),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    ass_events: list[str] = []
    srt_blocks: list[str] = []
    total_words = 0
    max_chars = 0

    for idx, (c0, c1, ch) in enumerate(final_chunks, start=1):
        words_txt = [_sanitize_word(str(w["text"])) for w in ch]
        text_line = " ".join(words_txt)
        total_words += len(words_txt)
        max_chars = max(max_chars, len(text_line))

        ass_events.append(
            f"Dialogue: 0,{_fmt_ass_time(c0)},{_fmt_ass_time(c1)},Default,,0,0,0,,{POS_TAG}{text_line}"
        )
        srt_blocks.append(f"{idx}\n{_fmt_srt_time(c0)} --> {_fmt_srt_time(c1)}\n{text_line}")

    ass_path.write_text(ass_header + "\n" + "\n".join(ass_events) + "\n", encoding="utf-8")
    srt_path.write_text("\n\n".join(srt_blocks) + "\n", encoding="utf-8")

    return {
        "events": len(final_chunks),
        "words": total_words,
        "max_chars": max_chars,
        "final_end_s": final_chunks[-1][1] if final_chunks else 0.0,
    }


def verify_subtitles(
    ass_path: Path,
    srt_path: Path,
    lines: list[dict[str, Any]] | None = None,
    max_end_s: float = 35.05,
) -> dict[str, Any]:
    assert ass_path.is_file() and srt_path.is_file(), "Missing generated subtitles.ass or subtitles.srt"

    center_ndc_y = 1.0 - 2.0 * (POS_Y / float(PLAY_RES_Y))
    assert 1470 <= POS_Y <= 1540, f"POS_Y {POS_Y} outside V17 band 1470..1540 px"
    assert -0.568 <= center_ndc_y <= -0.560, f"Center NDC Y {center_ndc_y:.4f} outside -0.568..-0.560"

    ass_raw = ass_path.read_text(encoding="utf-8")
    assert f"PlayResX: {PLAY_RES_X}" in ass_raw and f"PlayResY: {PLAY_RES_Y}" in ass_raw
    assert "WrapStyle: 2" in ass_raw

    style_lines = [ln for ln in ass_raw.splitlines() if ln.startswith("Style: Default,")]
    assert len(style_lines) == 1, "Expected exactly one Default ASS style"
    sf = style_lines[0].split(",")
    assert sf[1] == FONT_NAME, f"Bad Fontname: {sf[1]!r}"
    assert int(sf[2]) == FONT_SIZE, f"Bad Fontsize: {sf[2]!r}"
    assert sf[3] == PRIMARY_COLOUR and sf[4] == SECONDARY_COLOUR, f"Bad Primary/Secondary colour: {sf[3:5]}"
    assert sf[5] == OUTLINE_COLOUR and sf[6] == BACK_COLOUR, f"Bad Outline/Back colour: {sf[5:7]}"
    assert int(sf[7]) == BOLD_FLAG, f"Bold must be -1, got {sf[7]!r}"
    assert int(sf[15]) == BORDER_STYLE, f"BorderStyle must be 1 (boxless), got {sf[15]!r}"
    assert abs(float(sf[16]) - OUTLINE_PX) < 1e-6, f"Bad Outline: {sf[16]!r}"
    assert abs(float(sf[17]) - float(SHADOW_PX)) < 1e-6, f"Bad Shadow: {sf[17]!r}"
    assert int(sf[18]) == ALIGNMENT, f"Alignment must be 5, got {sf[18]!r}"

    dialogue_lines = [ln for ln in ass_raw.splitlines() if ln.startswith("Dialogue:")]
    assert dialogue_lines, "No ASS Dialogue lines generated"

    expected_words = [
        _sanitize_word(str(w["text"]))
        for ln in (lines or [])
        for w in ln["words"]
    ]

    ass_words: list[str] = []
    prev_end = -1.0
    max_chars = 0

    for d_line in dialogue_lines:
        fields = d_line.split(",", 9)
        t0, t1, payload = _parse_ass_time(fields[1]), _parse_ass_time(fields[2]), fields[9]
        assert 0.0 <= t0 < t1 <= max_end_s + 1e-6, f"Invalid ASS time range {t0:.2f}..{t1:.2f} (max {max_end_s:.2f}s)"
        assert t0 >= prev_end - 1e-9, f"ASS subtitle overlap: {t0:.2f} < {prev_end:.2f}"
        prev_end = t1

        assert payload.startswith(POS_TAG), f"Missing exact pixel-lock tag {POS_TAG!r}: {payload!r}"
        assert "\\N" not in payload and "\\n" not in payload, f"Multi-line wrap forbidden: {payload!r}"
        assert _FORBIDDEN_KARAOKE_RE.search(payload) is None, f"Forbidden karaoke/color override in {payload!r}"

        plain = _ASS_TAG_RE.sub("", payload).strip()
        assert plain, "Empty subtitle chunk"
        max_chars = max(max_chars, len(plain))
        assert len(plain) <= MAX_CHUNK_CHARS, f"Chunk > {MAX_CHUNK_CHARS} chars ({len(plain)}): {plain!r}"
        assert not _is_forbidden_all_caps(plain), f"ALL-CAPS forbidden by V17: {plain!r}"

        c_words = plain.split()
        assert MIN_CHUNK_WORDS <= len(c_words) <= MAX_CHUNK_WORDS, f"Chunk word count out of 1..4: {c_words!r}"
        ass_words.extend(c_words)

    if expected_words:
        assert ass_words == expected_words, f"ASS word mismatch:\n  got: {ass_words}\n  exp: {expected_words}"

    srt_raw = srt_path.read_text(encoding="utf-8").strip()
    srt_blocks = [b.strip() for b in srt_raw.split("\n\n") if b.strip()]
    assert len(srt_blocks) == len(dialogue_lines), "SRT block count mismatch vs ASS"

    srt_words: list[str] = []
    srt_prev_end = -1.0
    for idx, blk in enumerate(srt_blocks, start=1):
        b_lines = blk.splitlines()
        assert len(b_lines) == 3, f"SRT block {idx} must be strictly single-line (3 lines total), got {len(b_lines)}"
        assert int(b_lines[0].strip()) == idx, f"Bad SRT block index: {b_lines[0]!r}"
        m = _SRT_TIME_RE.match(b_lines[1].strip())
        assert m is not None, f"Malformed SRT timecode: {b_lines[1]!r}"
        s0 = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0
        s1 = int(m.group(5)) * 3600 + int(m.group(6)) * 60 + int(m.group(7)) + int(m.group(8)) / 1000.0
        assert 0.0 <= s0 < s1 <= max_end_s + 1e-3, f"Invalid SRT time range {s0:.3f}..{s1:.3f}"
        assert s0 >= srt_prev_end - 1e-6, f"SRT overlap: {s0:.3f} < {srt_prev_end:.3f}"
        srt_prev_end = s1

        txt_line = b_lines[2].strip()
        assert len(txt_line) <= MAX_CHUNK_CHARS, f"SRT line > {MAX_CHUNK_CHARS}: {txt_line!r}"
        c_ws = txt_line.split()
        assert MIN_CHUNK_WORDS <= len(c_ws) <= MAX_CHUNK_WORDS
        srt_words.extend(c_ws)

    assert srt_words == ass_words, "SRT word sequence differs from ASS"

    return {
        "events": len(dialogue_lines),
        "words": len(ass_words),
        "max_chars": max_chars,
        "final_end_s": round(prev_end, 3),
        "center_ndc_y": round(center_ndc_y, 4),
    }
