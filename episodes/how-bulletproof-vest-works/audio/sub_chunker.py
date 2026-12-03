"""
sub_chunker.py — 1–4 word Natural Sentence-Case chunking & timing layout for
`how-bulletproof-vest-works` ("How a Bulletproof Vest Works").
"""
from __future__ import annotations

import re
from typing import Any

MIN_CHUNK_WORDS = 1
MAX_CHUNK_WORDS = 4
MAX_CHUNK_CHARS = 22             # Guaranteed single-line inside 1080px canvas with generous L/R margin
MIN_CHUNK_CS = 8                 # 80 ms floor per chunk for legibility

# Proper acronyms/model codes that are legitimately uppercase in Natural Sentence Case
ALLOWED_UPPER_TOKENS = {"NIJ", "FMJ", "FPS", "MPH", "I"}

STRICT_HANGING_FUNCTION_WORDS = {
    "a", "an", "the", "of", "on", "in", "to", "with", "and", "or", "as",
    "your", "into", "for", "by", "at", "this", "that", "these", "those",
    "he", "his", "it", "its", "it's", "you", "you'll", "you're", "they're",
    "we're", "here's", "my", "our", "their", "from", "up", "down", "out",
    "off", "over", "under", "until", "while", "but", "if", "is", "are",
    "was", "were", "can", "can't", "aren't", "should", "yet", "so", "than",
    "not", "when", "per", "below", "which", "like", "has", "have", "had",
    "what", "between", "before", "without", "through", "now",
}

SOFT_HANGING_MODIFIERS = {
    "only", "still", "even", "just", "barely", "maybe", "straight",
    "bulletproof", "nine-millimeter", "solid", "metal", "tightly", "woven",
    "soft", "foam", "outer", "first", "few", "super-strong", "spinning",
    "deeper", "complete", "nasty", "wide",
}

NUMBER_MODIFIERS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
    "hundred", "thousand", "thousands",
}

_PUNCT_STRIP = ".,!?\u2014\u2013\u2026:;\"()"
_CLAUSE_END_PUNCT = (".", ",", "!", "?", ";", ":", "\u2014", "\u2013", "\u2026")


def _alnum_norm(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).lower()


def _sanitize_word(text: str) -> str:
    cleaned = re.sub(r"[\r\n\t]+", " ", str(text)).strip()
    return cleaned.replace("{", "").replace("}", "").replace("\\", "")


def _display_tokens_from_text(text: str) -> list[str]:
    """Tokenize natural sentence-case narration text while preserving proper nouns & hyphens."""
    raw = str(text).strip()
    if not raw:
        return []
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
    """Split glued em-dashes or tokens exceeding `MAX_CHUNK_CHARS` on hyphens proportionally."""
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
    """Project neural word-boundary timings onto canonical natural sentence-case display tokens."""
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
    return (not word.endswith(_CLAUSE_END_PUNCT)) and (word.lower().strip(_PUNCT_STRIP) in NUMBER_MODIFIERS)


def _is_forbidden_all_caps(plain: str) -> bool:
    """Forbid ALL-CAPS shouting chunks while permitting legitimate uppercase acronyms."""
    non_acronym = [t for t in plain.split() if t.strip(_PUNCT_STRIP) not in ALLOWED_UPPER_TOKENS]
    if not non_acronym:
        return False
    alpha_only = re.sub(r"[^A-Za-z]", "", " ".join(non_acronym))
    return len(alpha_only) >= 2 and alpha_only.isupper()


def _chunk_line_single_line(words: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Dynamic-programming chunker guaranteeing 1..4 words and <= MAX_CHUNK_CHARS per chunk."""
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
            ws = [str(w["text"]) for w in words[i:j]]
            if len(" ".join(ws)) > MAX_CHUNK_CHARS and k > 1:
                continue
            cost = 1.4
            if k == 2:
                cost += 0.25
            elif k == 4:
                cost += 0.55
            elif k == 1:
                if ws[0].endswith(_CLAUSE_END_PUNCT) and (j < n or len(ws[0]) >= 9):
                    cost += 1.35
                elif len(ws[0]) >= 10:
                    cost += 2.2
                else:
                    cost += 5.2
            if any(w.endswith(_CLAUSE_END_PUNCT) for w in ws[:-1]):
                cost += 7.0
            if j < n:
                if ws[-1].endswith(_CLAUSE_END_PUNCT):
                    cost -= 2.6
                cost += _hanging_end_penalty(ws[-1])
                if _is_number_modifier(ws[-1]):
                    cost += 4.5
            tot = cost + dp[j][0]  # type: ignore[index]
            if tot < best_cost:
                best_cost, best_j = tot, j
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

    chunks = []
    idx = 0
    while idx < n:
        end = idx + 1
        while end < n and (end - idx) < MAX_CHUNK_WORDS:
            if len(" ".join(str(w["text"]) for w in words[idx : end + 1])) > MAX_CHUNK_CHARS:
                break
            end += 1
        chunks.append(words[idx:end])
        idx = end
    return chunks


def _apply_finale_drop_and_quantize(
    raw_chunks: list[tuple[int, float, float, list[dict[str, Any]]]],
    max_end_s: float,
    finale_drop_max_s: float | None = None,
) -> list[tuple[float, float, list[dict[str, Any]]]]:
    """Enforce clean loop finale drop and quantize timestamps to centiseconds with ZERO overlaps."""
    if not raw_chunks:
        return []
    cap_s = float(max_end_s) if finale_drop_max_s is None else min(float(max_end_s), float(finale_drop_max_s))
    max_end_cs = int(round(cap_s * 100.0))

    adjusted = [(lid, max(0.0, c0), max(c0 + 0.08, c1), ch) for lid, c0, c1, ch in raw_chunks]
    if adjusted[-1][2] > cap_s:
        last_lid = adjusted[-1][0]
        first_idx = next(i for i, row in enumerate(adjusted) if row[0] == last_lid)
        min_span_needed = 0.12 * (len(adjusted) - first_idx)
        while first_idx > 0 and adjusted[first_idx][1] > cap_s - min_span_needed:
            first_idx -= 1
            min_span_needed = 0.12 * (len(adjusted) - first_idx)
        anchor = min(adjusted[first_idx][1], max(0.0, cap_s - min_span_needed))
        scale = max(min_span_needed, cap_s - anchor) / max(1e-4, adjusted[-1][2] - anchor)
        for i in range(first_idx, len(adjusted)):
            lid, c0, c1, ch = adjusted[i]
            adjusted[i] = (lid, anchor + max(0.0, c0 - anchor) * scale, min(cap_s, anchor + max(0.0, c1 - anchor) * scale), ch)

    cs_rows: list[list[Any]] = []
    prev_cs = 0
    for _lid, c0, c1, ch in adjusted:
        cs0 = max(prev_cs, int(round(c0 * 100.0)))
        cs1 = max(cs0 + MIN_CHUNK_CS, int(round(c1 * 100.0)))
        cs_rows.append([cs0, cs1, ch])
        prev_cs = cs1

    if cs_rows[-1][1] > max_end_cs:
        cs_rows[-1][1] = max_end_cs
        for i in range(len(cs_rows) - 1, -1, -1):
            if cs_rows[i][0] > cs_rows[i][1] - MIN_CHUNK_CS:
                cs_rows[i][0] = max(0, cs_rows[i][1] - MIN_CHUNK_CS)
            if i > 0 and cs_rows[i - 1][1] > cs_rows[i][0]:
                cs_rows[i - 1][1] = cs_rows[i][0]

    return [(row[0] / 100.0, row[1] / 100.0, row[2]) for row in cs_rows]
