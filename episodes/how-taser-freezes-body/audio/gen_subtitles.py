"""gen_subtitles.py — Pixel-Locked 1-4 Word Natural-Phrase ASS/SRT Subtitles (zero dangling words)."""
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

import taser_contract as C  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Exact word-count chunking per narration line (1-4 words, <=23 chars, zero dangling articles/prepositions)
_PHRASE_SPLITS: dict[str, tuple[int, ...]] = {
    "s1_trigger_nitrogen": (4, 4, 2, 3),
    "s2_copper_wires": (4, 2, 2),
    "s3_50kv_arc": (2, 2, 3, 3),
    "s4_1200v_19hz": (2, 2, 4, 3, 2),
    "s5_muscle_lock": (3, 3, 3, 3),
    "s6_steady_heart": (3, 2, 3, 3),
    "s7_statue_fall": (3, 3, 2, 3),
    "s8_unlock": (3, 3, 1),
}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _chunk_line(line: dict[str, Any]) -> list[dict[str, Any]]:
    words = [w for w in (line.get("words") or []) if str(w.get("text", "")).strip()]
    splits = _PHRASE_SPLITS.get(str(line.get("id", "")))
    cards: list[dict[str, Any]] = []
    if splits and sum(splits) == len(words):
        idx = 0
        for cnt in splits:
            seg = words[idx : idx + cnt]
            idx += cnt
            cards.append({
                "text": " ".join(str(w["text"]).strip() for w in seg),
                "t0": float(seg[0]["t0"]),
                "t1": float(seg[-1]["t1"]),
            })
        return cards
    for i in range(0, len(words), 3):
        seg = words[i : i + 3]
        cards.append({
            "text": " ".join(str(w["text"]).strip() for w in seg),
            "t0": float(seg[0]["t0"]),
            "t1": float(seg[-1]["t1"]),
        })
    return cards


def generate_subtitles() -> int:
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

    manifest = json.loads((EP_ROOT / "audio/output/voice_manifest.json").read_text(encoding="utf-8"))
    all_cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        all_cards.extend(_chunk_line(line))

    max_end = C.DURATION_S - 0.08
    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    font_name = str(spec.get("font_name", "DejaVu Sans"))
    font_size = int(spec.get("font_size", 62))
    margin_v = int(spec.get("margin_v", 390))
    outline_px = int(spec.get("outline_px", 4))
    shadow_px = int(spec.get("shadow_px", 2))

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
        srt_lines.extend([str(idx), f"{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}", c["text"], ""])

    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[Subtitles] Wrote {len(all_cards)} tight 1-4 word cards -> {ASS_PATH.name} & {SRT_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
