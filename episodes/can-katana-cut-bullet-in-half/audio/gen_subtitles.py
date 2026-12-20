"""gen_subtitles.py — Pixel-Locked 1-4 Word Natural Sentence-Case Zero-Dangling ASS/SRT Generator (<= 130 lines)."""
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

import katana_contract as C  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Exact zero-dangling 1-4 word single-line cards (100% verbatim natural sentence case)
PHRASE_GROUPS: dict[str, tuple[tuple[int, int, str], ...]] = {
    "s1a_bullet_approach": (
        (0, 3, "A 9mm bullet"),
        (3, 5, "flies straight"),
        (5, 9, "toward the razor edge"),
        (9, 12, "of a katana."),
    ),
    "s1b_snap_illusion": (
        (0, 2, "It looks"),
        (2, 5, "like the bullet"),
        (5, 7, "should snap"),
        (7, 10, "the thin blade"),
        (10, 13, "clean in two."),
    ),
    "s1c_opposite": (
        (0, 1, "Instead,"),
        (1, 4, "the opposite happens."),
    ),
    "s2_soft_vs_steel": (
        (0, 2, "The bullet"),
        (2, 5, "is soft lead,"),
        (5, 9, "while the katana's edge"),
        (9, 13, "is hardened folded steel."),
    ),
    "s3_clean_split": (
        (0, 3, "The blade slices"),
        (3, 7, "straight down the center,"),
        (7, 10, "splitting the bullet"),
        (10, 14, "cleanly into two halves"),
        (14, 17, "that fly past"),
        (17, 20, "on both sides."),
    ),
}

DANGLING_END = {"the", "a", "an", "to", "of", "in", "is", "are", "and", "but", "out", "at", "for", "with", "into", "on"}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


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
    # Drop >= 1.0s before silent finale end
    max_end = C.DURATION_S - 1.05

    for line in manifest["lines"]:
        words = line.get("words") or []
        groups = PHRASE_GROUPS[line["id"]]
        assert groups[-1][1] == len(words), f"Word count mismatch in {line['id']}: {groups[-1][1]} != {len(words)}"
        for i0, i1, label in groups:
            last_w = label.split()[-1].lower().strip(".,!?")
            assert last_w not in DANGLING_END, f"Dangling cue end detected: {label!r}"
            all_cards.append({"text": label, "t0": float(words[i0]["t0"]), "t1": float(words[i1 - 1]["t1"])})

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if (0.0 <= nxt0 - c["t1"] <= 0.08) else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]", f"Title: {C.EPISODE_SLUG}", "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}", f"PlayResY: {C.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{int(spec['font_size'])},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{int(spec['outline_px'])},{int(spec['shadow_px'])},2,50,50,{int(spec['margin_v'])},1", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards]
    srt_lines = [f"{idx}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for idx, c in enumerate(all_cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} zero-dangling cards (last_end={all_cards[-1]['t1']:.2f}s / {C.DURATION_S:.2f}s) -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
