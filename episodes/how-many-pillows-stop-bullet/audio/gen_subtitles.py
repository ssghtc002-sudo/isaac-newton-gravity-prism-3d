"""gen_subtitles.py — S3-12 V2 Pixel-Locked 1-4 Word Natural Sentence-Case ASS/SRT Generator (<= 340 lines)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"

# Zero-dangling 1-4 word Natural Sentence Case single-line cards locked to exact V2 78-word script
_CARD_GROUPS: dict[str, tuple[tuple[int, str], ...]] = {
    "b1_hook": (
        (3, "If someone shoots"),
        (4, "at you in bed,"),
        (2, "one pillow"),
        (3, "won't save you."),
    ),
    "b2_air_thru": (
        (3, "It's mostly air."),
        (3, "The bullet goes"),
        (3, "straight through it,"),
        (4, "and straight through you."),
    ),
    "b3a_survive": (
        (4, "So if you want"),
        (4, "to save your life,"),
    ),
    "b3b_press_seven": (
        (3, "press seven pillows"),
        (4, "together, with zero gaps."),
    ),
    "b4_xray_cotton": (
        (2, "Every layer"),
        (3, "tears off cotton"),
        (2, "that snowballs"),
        (4, "around the bullet's tip,"),
        (3, "killing its speed…"),
    ),
    "b5a_stretch": (
        (3, "until pillow seven"),
        (3, "stretches an inch"),
        (3, "from your face —"),
    ),
    "b5b_traps": (
        (3, "and traps it."),
    ),
    "b6a_alive": (
        (2, "Still alive,"),
    ),
    "b6b_clock": (
        (4, "you check the clock…"),
    ),
    "b6c_sleep": (
        (2, "and go"),
        (4, "right back to sleep."),
    ),
}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _group_fallback(words: list[dict[str, Any]], max_words: int = 3) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    i = 0
    while i < len(words):
        sl = words[i : i + max_words]
        cards.append({
            "text": " ".join(str(w["text"]) for w in sl),
            "t0": float(sl[0]["t0"]),
            "t1": float(sl[-1]["t1"]),
        })
        i += max_words
    return cards


def generate_subtitles() -> int:
    fonts_dir = SUB_DIR / "fonts"
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)
    spec = {**V.SUBTITLE_SPEC, "margin_v": 388}
    font_file = str(spec.get("font_file", "DejaVuSans-Bold.ttf"))
    dst = fonts_dir / font_file
    if not dst.is_file():
        src = Path("/usr/share/fonts/truetype/dejavu") / font_file
        if src.is_file():
            shutil.copy2(src, dst)

    manifest = json.loads(V.MANIFEST_JSON.read_text(encoding="utf-8"))
    cards: list[dict[str, Any]] = []
    for line in manifest["lines"]:
        words = line.get("words") or []
        groups = _CARD_GROUPS.get(line["id"])
        expected_n = sum(n_w for n_w, _ in groups) if groups else -1
        if groups and len(words) == expected_n:
            idx = 0
            for n_w, label in groups:
                sl = words[idx : idx + n_w]
                idx += n_w
                if sl:
                    cards.append({"text": label, "t0": float(sl[0]["t0"]), "t1": float(sl[-1]["t1"])})
        elif groups and words:
            total_w = len(words)
            acc = 0
            for n_w, label in groups:
                i0 = min(total_w - 1, int(round(acc * total_w / float(expected_n))))
                acc += n_w
                i1 = max(i0 + 1, min(total_w, int(round(acc * total_w / float(expected_n)))))
                sl = words[i0:i1]
                cards.append({"text": label, "t0": float(sl[0]["t0"]), "t1": float(sl[-1]["t1"])})
        else:
            cards.extend(_group_fallback(words))

    max_end = float(spec.get("max_end_s", 22.72))  # End cleanly >=1.28s before 24.00s sleep finale!
    sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)  # 18.10s
    sil1 = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)         # 18.40s
    for i, c in enumerate(cards):
        c["t0"] = max(0.46, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        # Keep 300ms climax silence completely subtitle-free!
        if c["t0"] < sil0 and c["t1"] > sil0 - 0.02:
            c["t1"] = max(c["t0"] + 0.06, sil0 - 0.02)
        if sil0 <= c["t0"] < sil1:
            c["t0"] = sil1 + 0.02
            c["t1"] = max(c["t0"] + 0.06, c["t1"])
        if i + 1 < len(cards):
            nxt0 = cards[i + 1]["t0"]
            if 0.0 <= nxt0 - c["t1"] <= 0.08:
                c["t1"] = max(c["t0"] + 0.06, nxt0)
            else:
                c["t1"] = min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]",
        f"Title: {V.EPISODE_SLUG} ({V.AUDIO_VERSION})",
        "ScriptType: v4.00+",
        f"PlayResX: {V.RES_X}",
        f"PlayResY: {V.RES_Y}",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ass_lines = [header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in cards]
    srt_lines = [f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(cards, start=1)]
    ASS_PATH.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    last_end = cards[-1]["t1"] if cards else 0.0
    y_px = V.RES_Y - int(spec["margin_v"])
    print(f"[SubSyncP12-V2] Wrote {len(cards)} zero-dangling 1-4 word cards -> {ASS_PATH.name} (Y={y_px}px, end={last_end:.2f}s <= {max_end:.2f}s)", flush=True)
    return len(cards)


if __name__ == "__main__":
    generate_subtitles()
