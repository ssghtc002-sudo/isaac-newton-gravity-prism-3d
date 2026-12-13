"""gen_subtitles.py — Pixel-Locked 1-4 Word Balanced Grammatical Phrase ASS/SRT Subtitles."""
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

import eod_contract as C  # noqa: E402
from studio_voice_sync import _fmt_ass, _fmt_srt  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Balanced 1-4 word grammatical phrases (single-line <= 24 chars, ZERO dangling articles/possessives)
PHRASE_COUNTS: dict[str, tuple[int, ...]] = {
    "s1_armor_face": (2, 2, 3, 3, 4),      # Strapping into | 80 pounds | of heavy armor | a bomb technician | faces a live explosive
    "s2_nomex_flash": (3, 2, 2, 2, 3),     # When it blows | fire-resistant Nomex | fabric blocks | the blistering? -> use (3, 1, 2, 3, 3) below!
    "s3_kevlar_catch": (3, 3, 3, 2),       # Woven Kevlar layers | catch supersonic shrapnel | before it can | pierce skin
    "s4_visor_plate": (3, 4, 3, 4),        # A thick visor | and angled chest plate | deflect bigger shards | away from vital organs
    "s5_hidden_threat": (4, 2, 3, 2),      # Yet even full armor | cannot stop | the explosion's deadliest | hidden threat
    "s6_pressure_wave": (2, 3, 2, 3),      # An invisible | supersonic pressure wave | passes straight | through the suit
    "s7_lungs_eardrums": (2, 3, 3, 3),     # Too close | and it violently | squeezes air-filled lungs | and ruptures eardrums
    "s8_safe_distance": (3, 2, 3, 2, 2),   # That is why | bomb techs | still rely on | safe distance | to survive
}
# Fix s2_nomex_flash cleanly: When it blows (3) | fire-resistant (1) | Nomex fabric (2) | blocks the blistering (3) -> wait: "blocks the blistering" ends on adjective!
# Better s2_nomex_flash (12 words): When it blows (3) | fire-resistant Nomex (2) | fabric blocks (2) | blistering? No: "the blistering flash of heat" (5 words) ->
# When it blows (3) | fire-resistant (1) | Nomex fabric blocks (3) | the blistering flash (3) | of heat (2) -> 3+1+3+3+2 = 12 words! ZERO dangling modifiers!
PHRASE_COUNTS["s2_nomex_flash"] = (3, 1, 3, 3, 2)


def _split_multiword_tokens(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Split multi-word edge-tts WordBoundary tokens (e.g., '80 pounds') proportionally into single words."""
    out: list[dict[str, Any]] = []
    for w in words:
        parts = str(w["text"]).strip().split()
        if len(parts) <= 1:
            out.append(w)
            continue
        t0, t1 = float(w["t0"]), float(w["t1"])
        span = max(0.04, t1 - t0)
        tot_ch = max(1, sum(len(p) for p in parts))
        cur = t0
        for p in parts:
            dt = span * (len(p) / tot_ch)
            out.append({"text": p, "t0": round(cur, 4), "t1": round(cur + dt, 4)})
            cur += dt
    return out


def _chunk_by_counts(words: list[dict[str, Any]], counts: tuple[int, ...] | None) -> list[dict[str, Any]]:
    if counts and sum(counts) == len(words):
        cards: list[dict[str, Any]] = []
        idx = 0
        for n in counts:
            grp = words[idx : idx + n]
            cards.append({"text": " ".join(w["text"] for w in grp), "t0": float(grp[0]["t0"]), "t1": float(grp[-1]["t1"])})
            idx += n
        return cards
    cards, buf = [], []
    for w in words:
        cand = " ".join(x["text"] for x in buf + [w])
        if buf and (len(buf) >= 3 or len(cand) > 24):
            cards.append({"text": " ".join(x["text"] for x in buf), "t0": float(buf[0]["t0"]), "t1": float(buf[-1]["t1"])})
            buf = [w]
        else:
            buf.append(w)
    if buf:
        cards.append({"text": " ".join(x["text"] for x in buf), "t0": float(buf[0]["t0"]), "t1": float(buf[-1]["t1"])})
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
    max_end = C.DURATION_S - 0.08
    for line in manifest["lines"]:
        words = _split_multiword_tokens(line.get("words") or [])
        all_cards.extend(_chunk_by_counts(words, PHRASE_COUNTS.get(str(line.get("id", "")))))

    for i, c in enumerate(all_cards):
        c["t0"] = max(0.0, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if i + 1 < len(all_cards):
            nxt0 = all_cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    font_size = min(58, int(spec.get("font_size", 58)))
    header = "\n".join([
        "[Script Info]", f"Title: {C.EPISODE_SLUG}", "ScriptType: v4.00+",
        f"PlayResX: {C.RES_X}", f"PlayResY: {C.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,50,50,{spec['margin_v']},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in all_cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(all_cards, 1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SubSync] Wrote {len(all_cards)} balanced 1-4 word cards -> subtitles.ass", flush=True)
    return len(all_cards)


if __name__ == "__main__":
    generate_subtitles()
