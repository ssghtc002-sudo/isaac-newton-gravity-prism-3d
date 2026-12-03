"""
gen_subtitles.py — V17 Pixel-Locked `@zackdfilms` Subtitle Engine for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works", 36.0 s @ 60 fps).

Strictly enforces AGENTS.md V17 Pixel-Locked `@zackdfilms` Subtitle Standard:
  - 1–4 word Natural Sentence-Case chunking & timing layout (`sub_chunker.py`)
  - Pixel-locked `PlayRes 1080x1920`, `pos(540,1504)` (`NDC Y = -0.5667`) `.ass` & `.srt`
    generation + strict verification (`sub_ass.py`)
  - Exports `build_subtitles(manifest: dict | None = None, *, ep_dir: Path = EPISODE_ROOT) -> Path`
    and `main(argv: list[str] | None = None) -> int`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vest_contract as C  # noqa: E402
from sub_ass import (  # noqa: E402
    ALIGNMENT,
    BACK_COLOUR,
    BOLD_FLAG,
    BORDER_STYLE,
    FONT_NAME,
    FONT_SIZE,
    MARGIN_L,
    MARGIN_R,
    MARGIN_V,
    OUTLINE_COLOUR,
    OUTLINE_PX,
    PLAY_RES_X,
    PLAY_RES_Y,
    POS_TAG,
    POS_X,
    POS_Y,
    PRIMARY_COLOUR,
    SECONDARY_COLOUR,
    SHADOW_PX,
    verify_subtitles as _verify_subtitles_impl,
    write_subtitle_files as _write_subtitle_files_impl,
)
from sub_chunker import (  # noqa: E402
    ALLOWED_UPPER_TOKENS,
    MAX_CHUNK_CHARS,
    MAX_CHUNK_WORDS,
    MIN_CHUNK_CS,
    MIN_CHUNK_WORDS,
    _align_words_weighted,
    _display_tokens_from_text,
    _extract_raw_token,
    _merge_tokens_to_display,
    _split_compound_tokens,
)

DURATION_S = float(C.DURATION_S)
FINALE_DROP_MAX_S = round(DURATION_S - 0.95, 2)
FINALE_DROP_MAX_CS = int(round(FINALE_DROP_MAX_S * 100.0))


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
    by_id = {str(seg["id"]): str(seg["text"]) for seg in C.VOICE_SEGMENTS if "id" in seg and "text" in seg}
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
        if not raw_lines and isinstance(raw_source.get("words"), list) and raw_source["words"]:
            raw_lines = [{
                "id": "beat1",
                "text": " ".join(str(w.get("text") or w.get("word") or "") for w in raw_source["words"]),
                "words": raw_source["words"],
            }]

    if not raw_lines:
        raise ValueError("No narration segments found in voice_manifest.json or vest_contract.VOICE_SEGMENTS")

    normalized_lines: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_lines):
        lid = str(item.get("id", f"beat{idx + 1}"))
        line_t0, line_t1 = _extract_line_bounds(item)
        canonical_text = canonical_by_id.get(lid) or str(item.get("text", "")).strip()
        display_words = _display_tokens_from_text(canonical_text) if canonical_text else []

        raw_word_list = (
            item.get("words") or item.get("word_boundaries") or item.get("word_timings") or item.get("tokens") or []
        )
        extracted: list[dict[str, Any]] = []
        if isinstance(raw_word_list, list):
            for tok in raw_word_list:
                parsed = _extract_raw_token(tok)
                if parsed is not None:
                    extracted.append(parsed)

        if extracted and line_t0 > 0.02:
            min_w = min(float(w["t0"]) for w in extracted)
            max_w = max(float(w["t1"]) for w in extracted)
            if min_w < line_t0 - 0.03 and max_w <= max(0.1, line_t1 - line_t0) + 0.35:
                extracted = [
                    {"text": w["text"], "t0": round(float(w["t0"]) + line_t0, 4), "t1": round(float(w["t1"]) + line_t0, 4)}
                    for w in extracted
                ]

        extracted = _split_compound_tokens(extracted)

        if extracted and display_words:
            merged = _merge_tokens_to_display(display_words, extracted)
            if merged is not None:
                words = merged
            else:
                span_t0 = (
                    min(line_t0, float(extracted[0]["t0"]))
                    if line_t0 <= float(extracted[0]["t0"]) + 0.25
                    else float(extracted[0]["t0"])
                )
                words = _align_words_weighted(display_words, span_t0, max(span_t0 + 0.1, float(extracted[-1]["t1"])))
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


def write_subtitle_files(
    lines: list[dict[str, Any]],
    ass_path: Path,
    srt_path: Path,
    title: str = C.EPISODE_TITLE,
    max_end_s: float = FINALE_DROP_MAX_S,
) -> dict[str, Any]:
    return _write_subtitle_files_impl(
        lines, ass_path=ass_path, srt_path=srt_path,
        title=title, max_end_s=max_end_s, finale_drop_max_s=FINALE_DROP_MAX_S,
    )


def verify_subtitles(
    ass_path: Path,
    srt_path: Path,
    lines: list[dict[str, Any]] | None = None,
    max_end_s: float = FINALE_DROP_MAX_S,
) -> dict[str, Any]:
    return _verify_subtitles_impl(ass_path=ass_path, srt_path=srt_path, lines=lines, max_end_s=max_end_s)


def build_subtitles(
    manifest: dict[str, Any] | None = None,
    *,
    ep_dir: Path = EPISODE_ROOT,
) -> Path:
    """Build & verify V17 pixel-locked `subtitles/subtitles.ass` (and `subtitles/subtitles.srt`)."""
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
    write_subtitle_files(lines, ass_path=ass_path, srt_path=srt_path, title=title, max_end_s=FINALE_DROP_MAX_S)
    stats = verify_subtitles(ass_path=ass_path, srt_path=srt_path, lines=lines, max_end_s=FINALE_DROP_MAX_S)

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
        description="Generate V17 pixel-locked @zackdfilms ASS & SRT subtitles for how-bulletproof-vest-works."
    )
    parser.add_argument("--ep-dir", type=Path, default=EPISODE_ROOT, help="Episode root directory.")
    parser.add_argument("--manifest", type=Path, default=None, help="Optional explicit path to voice_manifest.json.")
    parser.add_argument("--from-contract", action="store_true", help="Force alignment from vest_contract.VOICE_SEGMENTS.")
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
