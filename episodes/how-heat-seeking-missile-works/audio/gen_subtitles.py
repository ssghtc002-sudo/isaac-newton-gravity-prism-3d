"""gen_subtitles.py — Pixel-Locked 2-4 Word Phrase-Clean ASS/SRT Subtitles (Zero Dangling Prepositions, <= 120 lines)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import missile_contract as C  # noqa: E402
from studio_voice_sync import HANGING, _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"
MANIFEST_PATH = AUDIO_DIR / "output" / "voice_manifest.json"

# Exact grammatical 2-4 word phrase spans per segment (<= 22 chars/line, ZERO dangling prepositions/articles/orphans!)
PHRASE_WORD_SPLITS: dict[str, tuple[int, ...]] = {
    "s1_ir_eye": (3, 3, 3, 2),          # Inside a heat-seeking | missile's clear nose | sits an ice-cold | infrared eye
    "s2_cryo_cooler": (3, 3, 4, 3),     # A tiny cryo-cooler | chills that sensor | so its own heat | never blinds it
    "s3_scan_plume": (2, 3, 3, 3),      # Scanning ahead | it sees more | than just one | hot exhaust plume
    "s4_wing_shape": (3, 4, 2, 2),      # Its thermal camera | maps the target jet's | exact glowing | wing shape
    "s5_decoy_flares": (3, 2, 2, 3, 3), # When the drone | dumps blinding | decoy flares | the missile spots | the fake dots
    "s6_ignores_flares": (4, 3, 4),     # It ignores every flare | and stays locked | onto the real aircraft
    "s7_fins_vanes": (3, 4, 3, 2),      # Its computer adjusts | fins and exhaust vanes | dozens of times | each second
    "s8_50g_laser_blast": (3, 4, 3, 3), # Pulling fifty-G turns | no human could survive | its laser fuse | blasts the tail
}

FORBIDDEN_TRAILING = HANGING | {"own", "every", "onto", "so", "than", "no"}


def _chunk_line_words(line_id: str, words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group word timestamps into clean grammatical 2-4 word single-line cards."""
    if not words:
        return []
    splits = PHRASE_WORD_SPLITS.get(line_id)
    if splits and sum(splits) == len(words):
        cards: list[dict[str, Any]] = []
        idx = 0
        for count in splits:
            chunk = words[idx : idx + count]
            idx += count
            txt = " ".join(str(w["text"]).strip() for w in chunk).strip()
            cards.append({"text": txt, "t0": float(chunk[0]["t0"]), "t1": float(chunk[-1]["t1"])})
        return cards

    # Fallback phrase-aware chunker preventing dangling prepositions & 1-word orphans
    out: list[list[dict[str, Any]]] = []
    buf: list[dict[str, Any]] = []
    for w in words:
        tok = str(w["text"]).strip()
        if not tok:
            continue
        cand = " ".join([*(x["text"] for x in buf), tok])
        if buf and (len(buf) >= 4 or (len(cand) > 22 and buf[-1]["text"].lower().strip(".,!?—") not in FORBIDDEN_TRAILING)):
            out.append(buf)
            buf = []
        buf.append({"text": tok, "t0": float(w["t0"]), "t1": float(w["t1"])})
    if buf:
        if len(buf) == 1 and out and len(out[-1]) < 4:
            out[-1].extend(buf)
        else:
            out.append(buf)
    return [{"text": " ".join(w["text"] for w in c), "t0": c[0]["t0"], "t1": c[-1]["t1"]} for c in out]


def generate_subtitles() -> int:
    """Regenerate pixel-locked ASS & SRT directly from existing voice_manifest.json (zero audio regen!)."""
    fonts_dir = SUB_DIR / "fonts"
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)
    spec = C.SUBTITLE_SPEC
    font_file = str(spec.get("font_file", "DejaVuSans-Bold.ttf"))
    dst = fonts_dir / font_file
    if not dst.is_file():
        src = Path("/usr/share/fonts/truetype/dejavu") / font_file
        if src.is_file():
            shutil.copy2(src, dst)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_cards: list[dict[str, Any]] = []
    max_end = C.DURATION_S - 0.08
    for line in manifest["lines"]:
        all_cards.extend(_chunk_line_words(str(line.get("id", "")), line.get("words") or []))

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)
        toks = c["text"].split()
        assert 2 <= len(toks) <= 4, f"Bad subtitle word count ({len(toks)}): {c['text']!r}"
        assert toks[-1].lower().strip(".,!?—") not in FORBIDDEN_TRAILING, f"Dangling trailing word: {c['text']!r}"

    font_name = str(spec.get("font_name", "DejaVu Sans"))
    font_size, margin_v = int(spec.get("font_size", 62)), int(spec.get("margin_v", 390))
    outline_px, shadow_px = int(spec.get("outline_px", 4)), int(spec.get("shadow_px", 2))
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
    print(f"[SubSync] Wrote {len(all_cards)} phrase-clean 2-4 word cards (0 dangling) -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
