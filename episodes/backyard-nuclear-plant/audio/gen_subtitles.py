"""
gen_subtitles.py — Strict V16 `@zackdfilms` Pixel-Locked Subtitle Generator for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s @ 60 fps, 900 frames).

Design rules enforced:
  - Reads `audio/output/voice_manifest.json` (falls back to `config/timeline.json`
    or `nuclear_contract.NARRATION_LINES` if manifest is missing).
  - Outputs `subtitles/subtitles.ass` and `subtitles/subtitles.srt` at
    `PlayResX: 1080`, `PlayResY: 1920`.
  - Pixel-locked vertical placement: `Alignment=2`, `MarginV=390`
    (single-line baseline ~Y=1502-1530 px => NDC Y = -0.562).
  - Font: `DejaVu Sans`, Bold (`-1`), Size `62` (`3.2% H`), Natural Sentence Case
    (never ALL-CAPS).
  - Clean `#FFFFFF` primary fill (`&H00FFFFFF`), `4 px` `#000000` outline
    (`&H00000000`), `BorderStyle=1`, tight drop shadow `Shadow=2.0`,
    zero box background, zero multi-color clutter.
  - Strictly `1-4` word single-line cards (`<= 24` chars/line), tightly synced
    to word timestamps with zero temporal overlap, dropping cleanly before the
    silent tail (`<= 14.65s`).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import nuclear_contract as C  # noqa: E402

MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"
TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
SUBTITLES_DIR = EPISODE_ROOT / "subtitles"
ASS_PATH = SUBTITLES_DIR / "subtitles.ass"
SRT_PATH = SUBTITLES_DIR / "subtitles.srt"

# Strict V16 `@zackdfilms` pixel-locked ASS geometry & styling
PLAY_RES_X: int = int(getattr(C, "RES_X", 1080))
PLAY_RES_Y: int = int(getattr(C, "RES_Y", 1920))
DURATION_S: float = float(getattr(C, "DURATION_S", 15.0))
MAX_SUBTITLE_END_S: float = min(14.65, DURATION_S - 0.35)

FONT_NAME: str = "DejaVu Sans"
FONT_SIZE: int = 62            # 62 / 1920 = 3.23% H
PRIMARY_COLOUR: str = "&H00FFFFFF"    # Pure white (#FFFFFF)
SECONDARY_COLOUR: str = "&H00FFFFFF"  # Uniform white (zero multi-color clutter)
OUTLINE_COLOUR: str = "&H00000000"    # Pure black (#000000)
BACK_COLOUR: str = "&H80000000"       # Tight shadow color only (BorderStyle=1, zero box)
BOLD: int = -1
BORDER_STYLE: int = 1                 # Outline + drop shadow (no opaque box)
OUTLINE_PX: int = 4
SHADOW_PX: float = 2.0
ALIGNMENT: int = 2                    # Bottom-center
MARGIN_L: int = 60
MARGIN_R: int = 60
MARGIN_V: int = 390                   # Baseline ~Y=1502-1530 px => NDC Y = -0.562

MIN_CARD_WORDS: int = 1
MAX_CARD_WORDS: int = 4
MAX_LINE_CHARS: int = 24
MIN_CARD_DUR_S: float = 0.08
BRIDGE_GAP_MAX_S: float = 0.14        # Smooth tiny intra-clause gaps without flicker

# Words we strongly prefer not to strand at the end of a card
HANGING_WORDS: set[str] = {
    "a", "an", "the", "of", "on", "in", "to", "with", "and", "or", "as",
    "your", "into", "for", "by", "at", "this", "that", "these", "those",
    "he", "his", "it", "its", "my", "our", "their", "from", "up", "down",
    "out", "off", "over", "under", "until", "while", "but", "if", "is",
    "are", "was", "were", "can", "yet", "so", "one", "than", "not", "when",
    "then", "just",
}

_PUNCT_STRIP = ".,!?\u2014\u2013\u2026:;\"'"
_CLAUSE_END_PUNCT = (".", ",", "!", "?", ";", ":", "\u2026", "\u2014")
_ASS_OVERRIDE_RE = re.compile(r"\{\\[^}]*\}")


def _fmt_ass_time(sec: float) -> str:
    """Format seconds into ASS `H:MM:SS.cc` (centiseconds)."""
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
    """Format seconds into SRT `HH:MM:SS,mmm` (milliseconds)."""
    ms_tot = max(0, int(round(sec * 1000.0)))
    h = ms_tot // 3600000
    m = (ms_tot % 3600000) // 60000
    s = (ms_tot % 60000) // 1000
    ms = ms_tot % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _is_hanging(word: str) -> bool:
    if word.endswith(_CLAUSE_END_PUNCT):
        return False
    return word.lower().strip(_PUNCT_STRIP) in HANGING_WORDS


def _extract_line_bounds(item: dict[str, Any]) -> tuple[float, float]:
    t0 = item.get("t0", item.get("start", item.get("start_s", item.get("actual_start_s", 0.0))))
    t1 = item.get("t1", item.get("end", item.get("end_s", item.get("actual_end_s", 0.0))))
    return float(t0), float(t1)


def _extract_word_token(tok: dict[str, Any]) -> tuple[str, float, float]:
    txt = str(tok.get("text", tok.get("word", ""))).strip()
    t0 = float(tok.get("t0", tok.get("start", tok.get("start_s", 0.0))))
    t1 = float(tok.get("t1", tok.get("end", tok.get("end_s", t0))))
    return txt, t0, t1


def _distribute_words(text: str, t0: float, t1: float) -> list[dict[str, Any]]:
    """Proportionally time words across [t0, t1] when exact TTS word timings are absent."""
    cleaned = re.sub(r"\s*[\u2014\u2013]\s*", ", ", text.strip())
    cleaned = re.sub(r"\s+", " ", cleaned)
    raw_words = [w for w in cleaned.split(" ") if w]
    if not raw_words:
        return []

    span = max(0.05, t1 - t0)
    weights: list[float] = []
    for w in raw_words:
        alnum_len = len(re.sub(r"[^A-Za-z0-9]", "", w))
        pause_bonus = 1.4 if w.endswith((".", "!", "?")) else (0.9 if w.endswith((",", ";", ":")) else 0.0)
        weights.append(max(1.8, float(alnum_len)) + pause_bonus)

    total_wt = sum(weights) or 1.0
    cur = t0
    out: list[dict[str, Any]] = []
    for idx, (w, wt) in enumerate(zip(raw_words, weights)):
        nxt = t1 if idx == len(raw_words) - 1 else cur + span * (wt / total_wt)
        out.append({"text": w, "t0": round(cur, 4), "t1": round(nxt, 4)})
        cur = nxt
    return out


def _normalize_words(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Split attached em-dash compounds (e.g. `underwater—it`) or >24-char hyphenated
    tokens into cleanly timed natural sentence-case tokens.
    """
    normalized: list[dict[str, Any]] = []
    for tok in words:
        txt, t0, t1 = _extract_word_token(tok)
        if not txt:
            continue

        # Replace embedded em/en-dashes with clean clause split ("underwater—it" -> "underwater,", "it")
        if "\u2014" in txt or "\u2013" in txt:
            pieces = [p.strip() for p in re.split(r"[\u2014\u2013]+", txt) if p.strip()]
            if len(pieces) >= 2:
                pieces_fmt = [
                    (p if p.endswith(_CLAUSE_END_PUNCT) else f"{p},") if i < len(pieces) - 1 else p
                    for i, p in enumerate(pieces)
                ]
                sub = _distribute_words(" ".join(pieces_fmt), t0, max(t1, t0 + 0.04))
                normalized.extend(sub)
                continue
            txt = txt.replace("\u2014", ",").replace("\u2013", ",").strip()
            if not txt or txt == ",":
                continue

        # Split overlong hyphenated compound only if a single word exceeds MAX_LINE_CHARS
        if len(txt) > MAX_LINE_CHARS and "-" in txt:
            parts = [p for p in txt.split("-") if p]
            if len(parts) >= 2:
                sub = _distribute_words(" ".join(parts), t0, max(t1, t0 + 0.04))
                normalized.extend(sub)
                continue

        normalized.append({"text": txt, "t0": round(t0, 4), "t1": round(max(t1, t0 + 0.02), 4)})
    return normalized


def _load_narration_lines(
    manifest_path: Path | None = None,
    timeline_path: Path | None = None,
    *,
    from_timeline: bool = False,
    manifest: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], str]:
    """
    Load timed narration lines from `voice_manifest.json`, falling back cleanly
    to `config/timeline.json` and then `nuclear_contract.NARRATION_LINES`.
    """
    m_path = manifest_path or MANIFEST_PATH
    if m_path.is_dir():
        m_path = m_path / "audio" / "output" / "voice_manifest.json"
    t_path = timeline_path or TIMELINE_PATH

    raw_data: dict[str, Any] | None = None
    source_label = ""

    if manifest is not None and not from_timeline:
        raw_data = manifest
        source_label = "in-memory voice_manifest"
    elif not from_timeline and m_path.exists():
        raw_data = json.loads(m_path.read_text(encoding="utf-8"))
        source_label = str(m_path)
    elif t_path.exists():
        raw_data = json.loads(t_path.read_text(encoding="utf-8"))
        source_label = str(t_path)
    else:
        raw_data = {"narration_lines": list(getattr(C, "NARRATION_LINES", []))}
        source_label = "nuclear_contract.NARRATION_LINES"

    raw_lines = (
        raw_data.get("lines")
        or raw_data.get("narration_lines")
        or raw_data.get("segments")
        or []
    )

    parsed: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_lines):
        text = str(item.get("text", "")).strip()
        t0, t1 = _extract_line_bounds(item)
        raw_words = item.get("words") or item.get("word_timings") or []
        if raw_words:
            words = _normalize_words(raw_words)
        else:
            words = _normalize_words(_distribute_words(text, t0, t1))
        if not words:
            continue
        parsed.append(
            {
                "id": str(item.get("id", f"L{idx + 1}")),
                "beat": str(item.get("beat", "")),
                "text": text,
                "t0": words[0]["t0"],
                "t1": words[-1]["t1"],
                "words": words,
            }
        )
    return parsed, source_label


def _chunk_line_into_cards(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Dynamic-programming chunker that partitions one narration line into crisp
    1-4 word single-line cards (`<= 24` chars) honoring clause punctuation and
    avoiding orphaned articles/prepositions.
    """
    n = len(words)
    if n == 0:
        return []

    inf = 1e9
    dp = [inf] * (n + 1)
    prev = [-1] * (n + 1)
    dp[0] = 0.0

    for i in range(n):
        if dp[i] >= inf:
            continue
        for k in range(MIN_CARD_WORDS, MAX_CARD_WORDS + 1):
            j = i + k
            if j > n:
                break
            chunk = words[i:j]
            text = " ".join(w["text"] for w in chunk)
            if len(text) > MAX_LINE_CHARS and k > 1:
                continue

            # Cost shaping: favor crisp 2-3 word natural phrases, respect clause breaks
            cost = 0.0
            if k == 1:
                cost += 5.5
            elif k == 2:
                cost += 1.0
            elif k == 3:
                cost += 0.6
            else:  # k == 4
                cost += 1.6

            # Mild penalty for very short or nearly maxed lines
            if len(text) < 8:
                cost += 2.0
            elif len(text) > 22:
                cost += 0.8

            # Strong penalty for ending a non-final card on a hanging function word
            last_w = chunk[-1]["text"]
            if j < n and _is_hanging(last_w):
                cost += 9.0

            # Bonus for ending a card cleanly on clause punctuation
            if last_w.endswith(_CLAUSE_END_PUNCT):
                cost -= 3.2

            # Penalty for swallowing an internal clause punctuation mid-card
            for mid_w in chunk[:-1]:
                if mid_w["text"].endswith(_CLAUSE_END_PUNCT):
                    cost += 7.5

            # Respect noticeable vocal pause (>120ms) between adjacent words
            if j < n:
                gap = words[j]["t0"] - chunk[-1]["t1"]
                if gap >= 0.12:
                    cost -= 2.5
            for m in range(i, j - 1):
                internal_gap = words[m + 1]["t0"] - words[m]["t1"]
                if internal_gap >= 0.16:
                    cost += 5.0

            cand = dp[i] + cost
            if cand < dp[j]:
                dp[j] = cand
                prev[j] = i

    # Backtrack optimal card spans
    spans: list[tuple[int, int]] = []
    cur = n
    while cur > 0:
        p = prev[cur]
        if p < 0:
            p = max(0, cur - 1)
        spans.append((p, cur))
        cur = p
    spans.reverse()

    cards: list[dict[str, Any]] = []
    for s_idx, e_idx in spans:
        chunk = words[s_idx:e_idx]
        text = " ".join(w["text"] for w in chunk)
        cards.append(
            {
                "text": text,
                "word_count": len(chunk),
                "t0": float(chunk[0]["t0"]),
                "t1": float(chunk[-1]["t1"]),
            }
        )
    return cards


def _finalize_card_timings(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Enforce tight word-synced timings, smooth micro-gaps inside continuous
    clauses, guarantee zero temporal overlap at centisecond ASS precision,
    and drop cleanly before the silent tail (`<= MAX_SUBTITLE_END_S`).
    """
    if not cards:
        return []

    # 1. Clamp to valid [0.0, MAX_SUBTITLE_END_S] range
    cleaned: list[dict[str, Any]] = []
    for card in cards:
        t0 = max(0.0, float(card["t0"]))
        t1 = min(MAX_SUBTITLE_END_S, float(card["t1"]))
        if t0 >= MAX_SUBTITLE_END_S - 0.04:
            # Pull back slightly only if needed to keep final card legible before tail
            t0 = max(0.0, MAX_SUBTITLE_END_S - MIN_CARD_DUR_S)
            t1 = MAX_SUBTITLE_END_S
        if t1 - t0 < MIN_CARD_DUR_S:
            t1 = min(MAX_SUBTITLE_END_S, t0 + MIN_CARD_DUR_S)
        cleaned.append(
            {
                "text": card["text"],
                "word_count": card["word_count"],
                "t0": t0,
                "t1": t1,
            }
        )

    # 2. Bridge tiny intra-clause gaps & enforce monotonic non-overlapping bounds
    for idx in range(len(cleaned) - 1):
        cur = cleaned[idx]
        nxt = cleaned[idx + 1]
        gap = nxt["t0"] - cur["t1"]
        if 0.0 < gap <= BRIDGE_GAP_MAX_S and not cur["text"].endswith((".", "!", "?")):
            cur["t1"] = nxt["t0"]
        elif cur["t1"] > nxt["t0"]:
            cur["t1"] = nxt["t0"]

    # 3. Quantize strictly to centiseconds (ASS resolution) with zero overlap
    max_cs = int(round(MAX_SUBTITLE_END_S * 100.0))
    min_dur_cs = max(4, int(round(MIN_CARD_DUR_S * 100.0)))
    prev_end_cs = 0

    for idx, card in enumerate(cleaned):
        t0_cs = max(prev_end_cs, int(round(card["t0"] * 100.0)))
        t1_cs = min(max_cs, int(round(card["t1"] * 100.0)))

        # Reserve minimum room for remaining cards if near tail
        remaining = len(cleaned) - 1 - idx
        latest_end_cs = max_cs - remaining * min_dur_cs
        if t1_cs > latest_end_cs:
            t1_cs = latest_end_cs
        if t0_cs > t1_cs - min_dur_cs:
            t0_cs = max(prev_end_cs, t1_cs - min_dur_cs)
        if t1_cs <= t0_cs:
            t1_cs = min(max_cs, t0_cs + min_dur_cs)

        card["t0"] = t0_cs / 100.0
        card["t1"] = t1_cs / 100.0
        prev_end_cs = t1_cs

    return cleaned


def _escape_ass_text(text: str) -> str:
    """Escape ASS control braces while preserving clean natural punctuation."""
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def _render_ass(cards: list[dict[str, Any]]) -> str:
    title = str(getattr(C, "EPISODE_TITLE", "Backyard Nuclear Plant"))
    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"Title: {title}",
        f"PlayResX: {PLAY_RES_X}",
        f"PlayResY: {PLAY_RES_Y}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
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
            f"{OUTLINE_COLOUR},{BACK_COLOUR},{BOLD},0,0,0,100,100,0,0,"
            f"{BORDER_STYLE},{OUTLINE_PX},{SHADOW_PX:.1f},{ALIGNMENT},"
            f"{MARGIN_L},{MARGIN_R},{MARGIN_V},1"
        ),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    events: list[str] = []
    for card in cards:
        start_str = _fmt_ass_time(card["t0"])
        end_str = _fmt_ass_time(card["t1"])
        clean_text = _escape_ass_text(card["text"])
        events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{clean_text}")

    return "\n".join(header + events) + "\n"


def _render_srt(cards: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for idx, card in enumerate(cards, start=1):
        start_str = _fmt_srt_time(card["t0"])
        end_str = _fmt_srt_time(card["t1"])
        blocks.append(f"{idx}\n{start_str} --> {end_str}\n{card['text']}\n")
    return "\n".join(blocks)


def _validate_outputs(ass_text: str, srt_text: str, expected_count: int) -> None:
    """Strict self-audit against V16 `@zackdfilms` pixel-locked subtitle rules."""
    assert f"PlayResX: {PLAY_RES_X}" in ass_text, "Missing PlayResX: 1080"
    assert f"PlayResY: {PLAY_RES_Y}" in ass_text, "Missing PlayResY: 1920"
    assert f",{FONT_NAME},{FONT_SIZE},{PRIMARY_COLOUR}," in ass_text, "Style font/fill mismatch"
    assert f",{BORDER_STYLE},{OUTLINE_PX},{SHADOW_PX:.1f},{ALIGNMENT},{MARGIN_L},{MARGIN_R},{MARGIN_V},1" in ass_text, (
        "Style alignment/margin/outline mismatch"
    )

    dialogue_lines = [ln for ln in ass_text.splitlines() if ln.startswith("Dialogue:")]
    assert len(dialogue_lines) == expected_count and expected_count > 0, (
        f"Expected {expected_count} dialogue lines, found {len(dialogue_lines)}"
    )

    prev_end = 0.0
    for idx, ln in enumerate(dialogue_lines, start=1):
        parts = ln.split(",", 9)
        t0 = _parse_ass_time(parts[1])
        t1 = _parse_ass_time(parts[2])
        txt = parts[9]

        assert "\\N" not in txt and "\n" not in txt, f"Card {idx} must be single-line: {txt!r}"
        assert not _ASS_OVERRIDE_RE.search(txt), f"Card {idx} contains unexpected ASS override tags: {txt!r}"
        words = [w for w in txt.split(" ") if w]
        assert MIN_CARD_WORDS <= len(words) <= MAX_CARD_WORDS, (
            f"Card {idx} has {len(words)} words (allowed 1-4): {txt!r}"
        )
        assert len(txt) <= MAX_LINE_CHARS, f"Card {idx} exceeds {MAX_LINE_CHARS} chars: {txt!r}"
        letters = [c for c in txt if c.isalpha()]
        if len(letters) > 1:
            assert any(c.islower() for c in letters), f"Card {idx} must not be ALL-CAPS: {txt!r}"
        assert t1 > t0, f"Card {idx} non-positive duration: {t0}..{t1}"
        assert t0 >= prev_end - 1e-6, f"Card {idx} overlaps previous card: {t0} < {prev_end}"
        assert t1 <= MAX_SUBTITLE_END_S + 1e-6, f"Card {idx} exceeds silent-tail cutoff ({MAX_SUBTITLE_END_S}s): {t1}"
        prev_end = t1

    srt_blocks = [b for b in srt_text.strip().split("\n\n") if b.strip()]
    assert len(srt_blocks) == expected_count, f"SRT block count mismatch: {len(srt_blocks)} vs {expected_count}"


def build_subtitles(
    manifest_path: Path | None = None,
    timeline_path: Path | None = None,
    *,
    from_timeline: bool = False,
    manifest: dict[str, Any] | None = None,
) -> Path:
    """
    Generate pixel-locked V16 `subtitles/subtitles.ass` and `subtitles/subtitles.srt`.
    Returns the path to `subtitles/subtitles.ass`.
    """
    lines, source_label = _load_narration_lines(
        manifest_path=manifest_path,
        timeline_path=timeline_path,
        from_timeline=from_timeline,
        manifest=manifest,
    )
    if not lines:
        raise RuntimeError(f"No narration lines loaded from {source_label}")

    all_cards: list[dict[str, Any]] = []
    for line in lines:
        all_cards.extend(_chunk_line_into_cards(line["words"]))

    cards = _finalize_card_timings(all_cards)
    ass_text = _render_ass(cards)
    srt_text = _render_srt(cards)
    _validate_outputs(ass_text, srt_text, expected_count=len(cards))

    SUBTITLES_DIR.mkdir(parents=True, exist_ok=True)
    ASS_PATH.write_text(ass_text, encoding="utf-8")
    SRT_PATH.write_text(srt_text, encoding="utf-8")

    max_chars = max(len(c["text"]) for c in cards)
    print(
        f"[Subtitles] Source: {source_label}\n"
        f"[Subtitles] Wrote {len(cards)} single-line cards "
        f"({cards[0]['t0']:.2f}s..{cards[-1]['t1']:.2f}s, max {max_chars}/{MAX_LINE_CHARS} chars)\n"
        f"[Subtitles] ASS -> {ASS_PATH}\n"
        f"[Subtitles] SRT -> {SRT_PATH}"
    )
    return ASS_PATH


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate strict V16 pixel-locked ASS/SRT subtitles for backyard-nuclear-plant."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Optional override path to voice_manifest.json",
    )
    parser.add_argument(
        "--timeline",
        type=Path,
        default=None,
        help="Optional override path to config/timeline.json",
    )
    parser.add_argument(
        "--from-timeline",
        action="store_true",
        help="Ignore voice_manifest.json and build directly from config/timeline.json",
    )
    args = parser.parse_args(argv)
    build_subtitles(
        manifest_path=args.manifest,
        timeline_path=args.timeline,
        from_timeline=args.from_timeline,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
