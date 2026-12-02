"""
gen_subtitles.py — V17 Pixel-Locked `@zackdfilms` Subtitle Engine for `bulletproof-jacket-v17`
("How 1 Inch of Armor Stops an AK-47 Bullet", 38.0 s @ 60 fps).

Strictly enforces AGENTS.md V17 Pixel-Locked `@zackdfilms` Subtitle Standard:
  - Canvas: `PlayResX: 1080`, `PlayResY: 1920`, `WrapStyle: 2` (strict single-line, ZERO wrapping)
  - Exact Vertical Lock: `Alignment = 5` (middle-center) + `{\\an5\\pos(540,1504)}`
    -> exact `center Y = 1504 px` (`NDC Y = -0.5667`, locked inside `1470–1540 px` band)
  - Typography: `DejaVu Sans`, `Bold: -1`, `Fontsize: 62` (`3.2%` of 1920),
    pure `#FFFFFF` (`&H00FFFFFF`) fill, `3.5 px` `#000000` (`&H00000000`) outline,
    tight drop shadow (`Shadow: 2`), **ZERO background box** (`BorderStyle: 1`)
  - ZERO flashy multi-color karaoke clutter (no `\\kf`, no color overrides)
  - Natural Sentence Case (NEVER ALL-CAPS; preserves proper tokens like `AK-47` and `Kevlar`)
  - Clean 1–4 word single-line chunks (max 22 chars per chunk, ZERO `\\N`, ZERO overlaps)
  - Clean Loop Finale Drop: final subtitle ends cleanly at or before `37.05 s`
    (`>= 0.95 s` before `38.0 s` seamless whip-pan loop)
  - Reads `audio/output/voice_manifest.json` and writes BOTH `subtitles/subtitles.ass`
    AND `subtitles/subtitles.srt`
  - Exports `build_subtitles(manifest: dict | None = None) -> Path`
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

import bpj_contract as C  # noqa: E402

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

# ── Timing & Chunking Constants ──
DURATION_S = float(C.DURATION_S)
FINALE_DROP_MAX_S = 37.05        # Final subtitle MUST end <= 37.05s (~0.95s before 38.0s loop whip-pan)
FINALE_DROP_MAX_CS = int(round(FINALE_DROP_MAX_S * 100.0))
MIN_CHUNK_CS = 8                 # 80 ms floor per chunk for legibility

MIN_CHUNK_WORDS = 1
MAX_CHUNK_WORDS = 4
MAX_CHUNK_CHARS = 22             # Guaranteed single-line inside 1080px canvas with generous L/R margin

# Proper acronyms/model codes that are legitimately uppercase in Natural Sentence Case
ALLOWED_UPPER_TOKENS = {"AK-47", "NIJ", "UHMWPE", "EVA", "RPM", "I"}

STRICT_HANGING_FUNCTION_WORDS = {
    "a", "an", "the", "of", "on", "in", "to", "with", "and", "or", "as",
    "your", "into", "for", "by", "at", "this", "that", "these", "those",
    "he", "his", "it", "its", "it's", "you're", "they're", "we're", "here's",
    "my", "our", "their", "from", "up", "down", "out", "off", "over",
    "under", "until", "while", "but", "if", "is", "are", "was", "were",
    "can", "can't", "yet", "so", "than", "not", "when", "per", "below", "which",
    "like", "has", "have", "had", "what", "between", "before", "without",
}

SOFT_HANGING_MODIFIERS = {
    "only", "still", "even", "just", "barely",
    "beating", "rifle", "diamond-hard", "ceramic", "sharp", "train",
    "giant", "catcher's", "leftover", "trauma", "wild", "hard", "soft",
    "pistol", "kitchen", "dead-center",
}

NUMBER_MODIFIERS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "twenty", "thirty", "forty", "forty-four", "fifty", "sixty", "seventy",
    "eighty", "ninety", "hundred", "thousand", "thousands",
}

_PUNCT_STRIP = ".,!?\u2014\u2013\u2026:;\"()"
_CLAUSE_END_PUNCT = (".", ",", "!", "?", ";", ":", "\u2014", "\u2013", "\u2026")
_ASS_TAG_RE = re.compile(r"\{[^}]*\}")
_FORBIDDEN_KARAOKE_RE = re.compile(r"\\(?:kf|ko|k|1c|2c|3c|4c|c)(?=[0-9&\\}])", re.IGNORECASE)
_SRT_TIME_RE = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})\s+-->\s+(\d{2}):(\d{2}):(\d{2}),(\d{3})$"
)


def _alnum_norm(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).lower()


def _sanitize_word(text: str) -> str:
    cleaned = re.sub(r"[\r\n\t]+", " ", str(text)).strip()
    cleaned = cleaned.replace("{", "").replace("}", "").replace("\\", "")
    return cleaned


def _display_tokens_from_text(text: str) -> list[str]:
    """
    Tokenize natural sentence-case narration text while preserving proper nouns/codes
    (`AK-47`, `Kevlar`), hyphens (`diamond-hard`, `dead-center`), ellipses (`bruise...`),
    and splitting glued em-dashes (`shatters—flattening` -> `shatters—`, `flattening`).
    """
    raw = str(text).strip()
    if not raw:
        return []
    # Attach em-dash / en-dash to the preceding word and break cleanly before the next word
    spaced = re.sub(r"\s*([\u2014\u2013])\s*", r"\1 ", raw)
    tokens: list[str] = []
    for tok in spaced.split():
        s = _sanitize_word(tok)
        if not s:
            continue
        if s in ("\u2014", "\u2013") and tokens:
            tokens[-1] = tokens[-1] + s
        else:
            tokens.append(s)
    return tokens


def _align_words_weighted(words: list[str], t0: float, t1: float) -> list[dict[str, Any]]:
    if not words:
        return []
    t0 = max(0.0, float(t0))
    t1 = max(t0 + 0.08 * len(words), float(t1))
    weights: list[float] = []
    for w in words:
        core = max(1.8, float(len(_alnum_norm(w))))
        punct_bonus = (
            1.4
            if w.endswith((".", "!", "?", "\u2014", "\u2026"))
            else (0.9 if w.endswith((",", ":", ";")) else 0.0)
        )
        weights.append(core + punct_bonus)
    tot_w = sum(weights) or 1.0
    cur = t0
    out: list[dict[str, Any]] = []
    for idx, (w, wt) in enumerate(zip(words, weights)):
        nxt = t1 if idx == len(words) - 1 else cur + (t1 - t0) * (wt / tot_w)
        out.append({"text": w, "t0": round(cur, 4), "t1": round(nxt, 4)})
        cur = nxt
    return out


def _extract_raw_token(tok: Any) -> dict[str, Any] | None:
    if not isinstance(tok, dict):
        return None
    txt = ""
    for k in ("text", "word", "token", "w"):
        if k in tok and tok[k] is not None:
            txt = _sanitize_word(str(tok[k]))
            break
    if not txt:
        return None

    t0: float | None = None
    for k in ("t0", "start_s", "start", "offset_s", "offset"):
        if k in tok and tok[k] is not None:
            t0 = float(tok[k])
            break
    t1: float | None = None
    for k in ("t1", "end_s", "end"):
        if k in tok and tok[k] is not None:
            t1 = float(tok[k])
            break
    if t0 is None:
        return None
    if t1 is None:
        for dk in ("duration_s", "duration", "dur"):
            if dk in tok and tok[dk] is not None:
                t1 = t0 + max(0.015, float(tok[dk]))
                break
    if t1 is None:
        t1 = t0 + 0.12
    return {"text": txt, "t0": t0, "t1": max(t0 + 0.01, t1)}


def _split_compound_tokens(tokens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Split any token containing glued em-dashes (`shatters—flattening`) or exceeding
    `MAX_CHUNK_CHARS` on hyphens into proportionally timed tokens.
    """
    out: list[dict[str, Any]] = []
    for tok in tokens:
        txt = _sanitize_word(str(tok["text"]))
        if not txt:
            continue
        t0 = float(tok["t0"])
        t1 = max(t0 + 0.01, float(tok["t1"]))

        if re.search(r"[^\s][\u2014\u2013][^\s]", txt):
            parts = _display_tokens_from_text(txt)
            if len(parts) >= 2:
                out.extend(_align_words_weighted(parts, t0, t1))
                continue

        if len(txt) > MAX_CHUNK_CHARS and "-" in txt:
            parts = [p for p in txt.split("-") if p]
            if len(parts) >= 2:
                out.extend(_align_words_weighted(parts, t0, t1))
                continue

        out.append({"text": txt, "t0": round(t0, 4), "t1": round(t1, 4)})
    return out


def _merge_tokens_to_display(
    display_words: list[str],
    raw_tokens: list[dict[str, Any]],
) -> list[dict[str, Any]] | None:
    """
    Project exact neural word-boundary timings onto canonical natural sentence-case
    display tokens (preserving `AK-47`, `Kevlar`, hyphens, commas, and em-dashes even if
    upstream TTS emitted raw unpunctuated or hyphen-split WordBoundary tokens).
    """
    if not display_words or not raw_tokens:
        return None
    cleaned = [t for t in raw_tokens if _alnum_norm(str(t["text"]))]
    if not cleaned:
        return None

    merged: list[dict[str, Any]] = []
    j = 0
    for dw in display_words:
        target = _alnum_norm(dw)
        if not target or j >= len(cleaned):
            return None
        acc = ""
        seg_t0 = float(cleaned[j]["t0"])
        seg_t1 = float(cleaned[j]["t1"])
        while j < len(cleaned):
            tok = cleaned[j]
            acc += _alnum_norm(str(tok["text"]))
            seg_t1 = max(seg_t0 + 0.01, float(tok["t1"]))
            j += 1
            if acc == target:
                break
            if len(acc) > len(target) or not target.startswith(acc):
                return None
        if acc != target:
            return None
        merged.append({"text": dw, "t0": round(seg_t0, 4), "t1": round(seg_t1, 4)})
    return merged if j == len(cleaned) else None


def _extract_line_bounds(item: dict[str, Any]) -> tuple[float, float]:
    t0: float | None = None
    for k in ("actual_start_s", "t0", "start_s", "start", "begin_s", "begin"):
        if k in item and item[k] is not None:
            t0 = float(item[k])
            break
    t1: float | None = None
    for k in ("actual_end_s", "t1", "end_s", "end", "stop_s"):
        if k in item and item[k] is not None:
            t1 = float(item[k])
            break
    if t0 is None:
        t0 = 0.0
    if t1 is None:
        for dk in ("actual_duration_s", "duration_s", "duration"):
            if dk in item and item[dk] is not None:
                t1 = t0 + float(item[dk])
                break
    if t1 is None:
        t1 = t0 + 1.0
    return (t0, max(t0 + 0.1, t1))


def _load_canonical_texts() -> tuple[str, dict[str, str]]:
    title = C.EPISODE_TITLE
    by_id: dict[str, str] = {}
    for seg in C.VOICE_SEGMENTS:
        if "id" in seg and "text" in seg:
            by_id[str(seg["id"])] = str(seg["text"])
    return title, by_id


def _normalize_manifest_lines(
    raw_source: dict[str, Any] | list[dict[str, Any]],
    canonical_by_id: dict[str, str],
) -> list[dict[str, Any]]:
    if isinstance(raw_source, list):
        raw_lines = raw_source
    else:
        raw_lines = []
        for key in ("segments", "lines", "narration_lines", "entries", "items"):
            val = raw_source.get(key)
            if isinstance(val, list) and val:
                raw_lines = val
                break

        # Support flat word-level manifest if no segment container exists
        if not raw_lines and isinstance(raw_source.get("words"), list) and raw_source["words"]:
            raw_lines = [{
                "id": "seg01",
                "text": " ".join(str(w.get("text") or w.get("word") or "") for w in raw_source["words"]),
                "words": raw_source["words"],
            }]

    if not raw_lines:
        raise ValueError("No narration segments found in voice_manifest.json or bpj_contract.VOICE_SEGMENTS")

    normalized_lines: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_lines):
        lid = str(item.get("id", f"seg{idx + 1:02d}"))
        line_t0, line_t1 = _extract_line_bounds(item)
        canonical_text = canonical_by_id.get(lid) or str(item.get("text", "")).strip()
        display_words = _display_tokens_from_text(canonical_text) if canonical_text else []

        raw_word_list = (
            item.get("words")
            or item.get("word_boundaries")
            or item.get("word_timings")
            or item.get("tokens")
            or []
        )
        extracted: list[dict[str, Any]] = []
        if isinstance(raw_word_list, list):
            for tok in raw_word_list:
                parsed = _extract_raw_token(tok)
                if parsed is not None:
                    extracted.append(parsed)

        # Detect segment-relative word timestamps (raw edge-tts offsets starting near 0.0)
        if extracted and line_t0 > 0.02:
            min_w = min(float(w["t0"]) for w in extracted)
            max_w = max(float(w["t1"]) for w in extracted)
            line_dur = max(0.1, line_t1 - line_t0)
            if min_w < line_t0 - 0.03 and max_w <= line_dur + 0.35:
                extracted = [
                    {
                        "text": w["text"],
                        "t0": round(float(w["t0"]) + line_t0, 4),
                        "t1": round(float(w["t1"]) + line_t0, 4),
                    }
                    for w in extracted
                ]

        extracted = _split_compound_tokens(extracted)

        if extracted and display_words:
            merged = _merge_tokens_to_display(display_words, extracted)
            if merged is not None:
                words = merged
            else:
                # Preserve exact canonical sentence-case text aligned across the spoken span
                span_t0 = min(line_t0, float(extracted[0]["t0"])) if line_t0 <= float(extracted[0]["t0"]) + 0.25 else float(extracted[0]["t0"])
                span_t1 = max(span_t0 + 0.1, float(extracted[-1]["t1"]))
                words = _align_words_weighted(display_words, span_t0, span_t1)
        elif extracted:
            words = extracted
        elif display_words:
            words = _align_words_weighted(display_words, line_t0, line_t1)
        else:
            continue

        words = _split_compound_tokens(words)
        if not words:
            continue

        normalized_lines.append({
            "id": lid,
            "beat": str(item.get("beat", "")),
            "text": canonical_text,
            "t0": min(line_t0, float(words[0]["t0"])),
            "t1": max(line_t1, float(words[-1]["t1"])),
            "words": words,
        })

    return normalized_lines


def _hanging_end_penalty(word: str) -> float:
    if word.endswith(_CLAUSE_END_PUNCT):
        return 0.0
    norm = word.lower().strip(_PUNCT_STRIP)
    if norm in STRICT_HANGING_FUNCTION_WORDS:
        return 9.0
    if norm in SOFT_HANGING_MODIFIERS:
        return 3.5
    return 0.0


def _is_number_modifier(word: str) -> bool:
    if word.endswith(_CLAUSE_END_PUNCT):
        return False
    return word.lower().strip(_PUNCT_STRIP) in NUMBER_MODIFIERS


def _is_forbidden_all_caps(plain: str) -> bool:
    """
    Forbid ALL-CAPS shouting chunks while permitting legitimate uppercase proper tokens
    such as `AK-47` or `NIJ` if they ever appear as a standalone 1-word chunk.
    """
    tokens = plain.split()
    non_acronym = [t for t in tokens if t.strip(_PUNCT_STRIP) not in ALLOWED_UPPER_TOKENS]
    if not non_acronym:
        return False
    alpha_only = re.sub(r"[^A-Za-z]", "", " ".join(non_acronym))
    return len(alpha_only) >= 2 and alpha_only.isupper()


def _chunk_line_single_line(words: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """
    Dynamic-programming chunker guaranteeing EVERY subtitle chunk is:
      - 1 to 4 words (`MIN_CHUNK_WORDS .. MAX_CHUNK_WORDS`)
      - <= `MAX_CHUNK_CHARS` (22 chars) so it NEVER wraps onto 2 lines
      - Breaks naturally at punctuation (`.,!?;:—…`) and avoids hanging articles/modifiers
    """
    n = len(words)
    if n == 0:
        return []

    dp: list[tuple[float, int] | None] = [None] * (n + 1)
    dp[n] = (0.0, n)

    for i in range(n - 1, -1, -1):
        best_cost = 1e9
        best_j = -1
        for k in range(MIN_CHUNK_WORDS, MAX_CHUNK_WORDS + 1):
            j = i + k
            if j > n or dp[j] is None:
                continue
            chunk = words[i:j]
            ws = [str(w["text"]) for w in chunk]
            joined = " ".join(ws)
            if len(joined) > MAX_CHUNK_CHARS and k > 1:
                continue

            # Encourage punchy 2–3 word single-line beats over fragmented single-word flashes
            cost = 1.4
            if k == 3:
                cost += 0.0
            elif k == 2:
                cost += 0.25
            elif k == 4:
                cost += 0.55
            else:  # k == 1
                if ws[0].endswith(_CLAUSE_END_PUNCT) and (j < n or len(ws[0]) >= 9):
                    cost += 1.35
                elif len(ws[0]) >= 10:
                    cost += 2.2
                else:
                    cost += 5.2

            # Strongly prefer breaking RIGHT AFTER clause punctuation; avoid mid-chunk punctuation
            if any(w.endswith(_CLAUSE_END_PUNCT) for w in ws[:-1]):
                cost += 7.0
            if j < n and ws[-1].endswith(_CLAUSE_END_PUNCT):
                cost -= 2.6

            # Avoid stranding hanging articles/prepositions/modifiers at chunk end
            if j < n:
                cost += _hanging_end_penalty(ws[-1])
                if _is_number_modifier(ws[-1]):
                    cost += 4.5

            tot = cost + dp[j][0]  # type: ignore[index]
            if tot < best_cost:
                best_cost = tot
                best_j = j

        if best_j != -1:
            dp[i] = (best_cost, best_j)

    if dp[0] is not None:
        chunks: list[list[dict[str, Any]]] = []
        idx = 0
        while idx < n:
            nxt = dp[idx][1]  # type: ignore[index]
            chunks.append(words[idx:nxt])
            idx = nxt
        return chunks

    # Guaranteed-valid greedy fallback
    chunks = []
    idx = 0
    while idx < n:
        end = idx + 1
        while end < n and (end - idx) < MAX_CHUNK_WORDS:
            cand = " ".join(str(w["text"]) for w in words[idx : end + 1])
            if len(cand) > MAX_CHUNK_CHARS:
                break
            end += 1
        chunks.append(words[idx:end])
        idx = end
    return chunks


def _apply_finale_drop_and_quantize(
    raw_chunks: list[tuple[int, float, float, list[dict[str, Any]]]],
    max_end_s: float = FINALE_DROP_MAX_S,
) -> list[tuple[float, float, list[dict[str, Any]]]]:
    """
    Enforce clean loop finale drop (`<= 37.05 s`) and quantize all chunk timestamps
    to centiseconds with ZERO overlaps so `.ass` and `.srt` match 100% identically.
    """
    if not raw_chunks:
        return []

    max_end_s = min(float(max_end_s), FINALE_DROP_MAX_S)
    max_end_cs = int(round(max_end_s * 100.0))

    adjusted = [(lid, max(0.0, c0), max(c0 + 0.08, c1), ch) for lid, c0, c1, ch in raw_chunks]
    if adjusted[-1][2] > max_end_s:
        last_lid = adjusted[-1][0]
        first_idx = next(i for i, row in enumerate(adjusted) if row[0] == last_lid)
        min_span_needed = 0.12 * (len(adjusted) - first_idx)
        while first_idx > 0 and adjusted[first_idx][1] > max_end_s - min_span_needed:
            first_idx -= 1
            min_span_needed = 0.12 * (len(adjusted) - first_idx)
        anchor = min(adjusted[first_idx][1], max(0.0, max_end_s - min_span_needed))
        orig_span = max(1e-4, adjusted[-1][2] - anchor)
        new_span = max(min_span_needed, max_end_s - anchor)
        scale = new_span / orig_span
        for i in range(first_idx, len(adjusted)):
            lid, c0, c1, ch = adjusted[i]
            nc0 = anchor + max(0.0, c0 - anchor) * scale
            nc1 = anchor + max(0.0, c1 - anchor) * scale
            adjusted[i] = (lid, nc0, min(max_end_s, nc1), ch)

    # Quantize to centiseconds (forward pass)
    cs_rows: list[list[Any]] = []
    prev_cs = 0
    for _lid, c0, c1, ch in adjusted:
        cs0 = max(prev_cs, int(round(c0 * 100.0)))
        cs1 = max(cs0 + MIN_CHUNK_CS, int(round(c1 * 100.0)))
        cs_rows.append([cs0, cs1, ch])
        prev_cs = cs1

    # Backward pass guarantee: final chunk ends <= max_end_cs and all chunks >= MIN_CHUNK_CS
    if cs_rows[-1][1] > max_end_cs:
        cs_rows[-1][1] = max_end_cs
        for i in range(len(cs_rows) - 1, -1, -1):
            if cs_rows[i][0] > cs_rows[i][1] - MIN_CHUNK_CS:
                cs_rows[i][0] = max(0, cs_rows[i][1] - MIN_CHUNK_CS)
            if i > 0 and cs_rows[i - 1][1] > cs_rows[i][0]:
                cs_rows[i - 1][1] = cs_rows[i][0]

    return [(row[0] / 100.0, row[1] / 100.0, row[2]) for row in cs_rows]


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
    title: str = C.EPISODE_TITLE,
    max_end_s: float = FINALE_DROP_MAX_S,
) -> dict[str, Any]:
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.parent.mkdir(parents=True, exist_ok=True)

    raw_chunks: list[tuple[int, float, float, list[dict[str, Any]]]] = []
    for line_idx, ln in enumerate(lines):
        for ch in _chunk_line_single_line(ln["words"]):
            raw_chunks.append((line_idx, float(ch[0]["t0"]), float(ch[-1]["t1"]), ch))

    final_chunks = _apply_finale_drop_and_quantize(raw_chunks, max_end_s=max_end_s)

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

        # Pure white single-line text pixel-locked to exact center (540, 1504)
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
    max_end_s: float = FINALE_DROP_MAX_S,
) -> dict[str, Any]:
    assert ass_path.is_file() and srt_path.is_file(), "Missing generated subtitles.ass or subtitles.srt"

    # Verify exact V17 NDC vertical lock math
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

    # Verify SRT mirrors ASS identically (single-line, zero overlaps, <= 37.05 s)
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


def build_subtitles(
    manifest: dict[str, Any] | None = None,
    *,
    ep_dir: Path = EPISODE_ROOT,
) -> Path:
    """
    Build & verify V17 pixel-locked `subtitles/subtitles.ass` (and `subtitles/subtitles.srt`).

    Reads `manifest` if provided, otherwise `ep_dir/audio/output/voice_manifest.json`
    (falling back cleanly to `bpj_contract.VOICE_SEGMENTS` if voice synthesis has not run yet).
    Returns the verified `Path` to `subtitles/subtitles.ass`.
    """
    ep_path = Path(ep_dir).resolve()
    manifest_path = ep_path / "audio" / "output" / "voice_manifest.json"
    ass_path = ep_path / "subtitles" / "subtitles.ass"
    srt_path = ep_path / "subtitles" / "subtitles.srt"

    title, canonical_by_id = _load_canonical_texts()

    if manifest is not None:
        raw_source: dict[str, Any] | list[dict[str, Any]] = manifest
    elif manifest_path.is_file():
        raw_source = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        raw_source = {"title": title, "segments": C.VOICE_SEGMENTS}

    if isinstance(raw_source, dict) and raw_source.get("title"):
        title = str(raw_source["title"])

    lines = _normalize_manifest_lines(raw_source, canonical_by_id)
    write_subtitle_files(
        lines,
        ass_path=ass_path,
        srt_path=srt_path,
        title=title,
        max_end_s=FINALE_DROP_MAX_S,
    )
    stats = verify_subtitles(
        ass_path=ass_path,
        srt_path=srt_path,
        lines=lines,
        max_end_s=FINALE_DROP_MAX_S,
    )

    font_file = ep_path / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font_note = "font OK" if font_file.is_file() else f"WARN: missing {font_file.name}"
    print(
        f"[Subtitles V17] Verified {stats['events']} single-line chunks "
        f"({stats['words']} words, max={stats['max_chars']}/{MAX_CHUNK_CHARS} chars, "
        f"pos=({POS_X},{POS_Y}) NDC_Y={stats['center_ndc_y']:.4f}, "
        f"final_end={stats['final_end_s']:.2f}s <= {FINALE_DROP_MAX_S:.2f}s, {font_note})"
    )
    print(f"  ASS: {ass_path}")
    print(f"  SRT: {srt_path}")
    return ass_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate V17 pixel-locked @zackdfilms ASS & SRT subtitles for bulletproof-jacket-v17."
    )
    parser.add_argument(
        "--ep-dir",
        type=Path,
        default=EPISODE_ROOT,
        help="Episode root directory (defaults to bulletproof-jacket-v17).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Optional explicit path to voice_manifest.json.",
    )
    parser.add_argument(
        "--from-contract",
        action="store_true",
        help="Force alignment directly from bpj_contract.VOICE_SEGMENTS instead of voice_manifest.json.",
    )
    args = parser.parse_args(argv)

    manifest_override: dict[str, Any] | None = None
    if args.from_contract:
        manifest_override = {"title": C.EPISODE_TITLE, "segments": C.VOICE_SEGMENTS}
    elif args.manifest is not None:
        manifest_override = json.loads(Path(args.manifest).resolve().read_text(encoding="utf-8"))

    build_subtitles(manifest=manifest_override, ep_dir=Path(args.ep_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
