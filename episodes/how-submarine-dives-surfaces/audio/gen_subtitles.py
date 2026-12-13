"""gen_subtitles.py — Pixel-Locked 1-3 Word Natural-Phrase ASS/SRT Subtitles anchored to voice_manifest.json."""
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

import sub_contract as C  # noqa: E402
from studio_voice_sync import _chunk_words, _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Natural-phrase chunk boundaries (1-3 words, <= 22 chars, zero hanging "the"/"of" splits; verbatim word counts)
PHRASE_SIZES: dict[str, tuple[int, ...]] = {
    "s1_surface_ballast": (2, 2, 3, 2, 2, 3),  # Floating on | the surface | a submarine keeps | giant outer | ballast tanks | packed with air
    "s2_lighter_water": (3, 3, 2, 2, 2),       # That air makes | the whole sub | lighter than | the water | around it
    "s3_open_top_vents": (2, 3, 2, 3, 3),      # To dive | the crew opens | wide vents | along the top | of the tanks
    "s4_air_erupts": (3, 2, 3),                # Trapped air erupts | upward in | foamy white sprays
    "s5_seawater_floods": (1, 2, 2, 2, 2),     # Meanwhile | heavy seawater | floods up | through open | grates underneath
    "s6_loses_buoyancy": (1, 3, 2, 2, 3),      # Soon | the flooded sub | loses buoyancy | and slips | beneath the waves
    "s7_diving_planes": (2, 3, 3, 2, 2),       # Forward diving | planes then tilt | the nose downward | into the | dark ocean
    "s8_surface_air_blow": (2, 2, 2, 2, 2, 3), # To surface | top vents | slam shut | and high-pressure | air blasts | water back out
    "s9_rockets_upward": (1, 2, 2, 1, 2),      # Instantly | buoyant again | the submarine | rockets | straight upward
}


def _split_line(line: dict[str, Any], max_words: int, max_chars: int) -> list[dict[str, Any]]:
    words = line.get("words") or []
    sizes = PHRASE_SIZES.get(str(line.get("id", "")))
    if sizes is None or sum(sizes) != len(words):
        return _chunk_words(words, max_words=max_words, max_chars=max_chars)
    cards: list[dict[str, Any]] = []
    idx = 0
    for n in sizes:
        grp = words[idx : idx + n]
        idx += n
        txt = " ".join(str(w["text"]).strip() for w in grp).strip()
        assert len(grp) <= max_words and len(txt) <= max_chars, f"Card '{txt}' violates ({max_words}w, {max_chars}c)"
        cards.append({"text": txt, "t0": float(grp[0]["t0"]), "t1": float(grp[-1]["t1"])})
    return cards


def generate_subtitles() -> int:
    """Regenerate pixel-locked ASS/SRT from approved voice_manifest.json without touching WAV stems."""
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
    max_words = min(3, int(spec.get("max_words", 3)))
    max_chars = min(22, int(spec.get("max_chars", 22)))
    max_end = C.DURATION_S - 0.08
    all_cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        all_cards.extend(_split_line(line, max_words=max_words, max_chars=max_chars))

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]", f"Title: {C.EPISODE_SLUG}", "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}", f"PlayResY: {C.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec.get('font_name', 'DejaVu Sans')},{int(spec.get('font_size', 62))},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{int(spec.get('outline_px', 4))},{int(spec.get('shadow_px', 2))},2,60,60,{int(spec.get('margin_v', 390))},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} natural-phrase 1-3 word cards -> {ASS_PATH.name}", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
