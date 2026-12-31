"""gen_subtitles.py — S3-25 V7 Pixel-Locked 1-4 Word Sentence-Case ASS/SRT (MarginV=400, Y=1520px)."""
from __future__ import annotations

import json, shutil, sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
STUDIO_ROOT = EP_ROOT.parents[1]
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(STUDIO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"
REF_FONT = STUDIO_ROOT / "episodes" / "can-nokia-3310-stop-bullet" / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"

_CARD_GROUPS: dict[str, tuple[tuple[int, str], ...]] = {
    "b1a_hook": ((3, "A 9mm detonates"), (2, "a watermelon"), (3, "into crimson mist.")),
    "b1b_fail": ((3, "It's 92 percent water,"), (2, "so impact"), (3, "blows it apart.")),
    "b2_pivot": ((2, "Now rewind,"), (3, "and line up"), (2, "five ripe"), (2, "watermelons tight.")),
    "b3_tear1": ((4, "Slice the row open"), (2, "to see"), (3, "water drag work.")),
    "b4_tear2": ((3, "Dense liquid hits"), (3, "800 times harder"), (2, "than air,"), (2, "draining speed.")),
    "b5a_pre":  ((4, "Melons one through four"), (1, "explode,"), (3, "until melon five")),
    "b5b_stop": ((3, "stops it dead."),),
    "b6_pay":   ((2, "You survive,"), (3, "soaked in juice.")),
}


def _fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    return f"{cs // 360000}:{(cs % 360000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def _fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    return f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:{(ms % 60000) // 1000:02d},{ms % 1000:03d}"


def _group_fallback(words: list[dict[str, Any]], max_words: int = 3) -> list[dict[str, Any]]:
    return [
        {"text": " ".join(str(w["text"]) for w in words[i : i + max_words]),
         "t0": float(words[i]["t0"]), "t1": float(words[min(len(words), i + max_words) - 1]["t1"])}
        for i in range(0, len(words), max_words)
    ]


def generate_subtitles() -> int:
    fonts_dir = SUB_DIR / "fonts"
    fonts_dir.mkdir(parents=True, exist_ok=True)
    spec = {**V.SUBTITLE_SPEC, "margin_v": 400}  # Y = 1920 - 400 = 1520 px exact!
    font_file = str(spec.get("font_file", "DejaVuSans-Bold.ttf"))
    dst = fonts_dir / font_file
    if not dst.is_file():
        src = REF_FONT if REF_FONT.is_file() else (Path("/usr/share/fonts/truetype/dejavu") / font_file)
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
            total_w, acc = len(words), 0
            for n_w, label in groups:
                i0 = min(total_w - 1, int(round(acc * total_w / float(expected_n))))
                acc += n_w
                i1 = max(i0 + 1, min(total_w, int(round(acc * total_w / float(expected_n)))))
                sl = words[i0:i1]
                cards.append({"text": label, "t0": float(sl[0]["t0"]), "t1": float(sl[-1]["t1"])})
        else:
            cards.extend(_group_fallback(words))

    hs_s = float(V.EV["headshot_fire"]) / float(V.FPS)
    max_end = min(float(spec.get("max_end_s", hs_s - 0.03)), V.DURATION_S - 1.05)
    sil0 = float(V.EV["bgm_silence_start"]) / float(V.FPS)
    sil1 = float(V.EV["bgm_resume"]) / float(V.FPS)
    for i, c in enumerate(cards):
        c["t0"] = max(0.48, min(max_end - 0.06, c["t0"]))
        c["t1"] = max(c["t0"] + 0.06, min(max_end, c["t1"]))
        if c["t0"] < sil0 and c["t1"] > sil0 - 0.02:
            c["t1"] = max(c["t0"] + 0.06, sil0 - 0.02)
        if sil0 <= c["t0"] < sil1:
            c["t0"] = sil1 + 0.02
            c["t1"] = max(c["t0"] + 0.06, c["t1"])
        if i + 1 < len(cards):
            nxt0 = cards[i + 1]["t0"]
            c["t1"] = max(c["t0"] + 0.06, nxt0) if 0.0 <= nxt0 - c["t1"] <= 0.08 else min(c["t1"], nxt0 - 0.01)

    header = "\n".join([
        "[Script Info]", f"Title: {V.EPISODE_SLUG} ({V.AUDIO_VERSION})", "ScriptType: v4.00+",
        f"PlayResX: {V.RES_X}", f"PlayResY: {V.RES_Y}", "ScaledBorderAndShadow: yes", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{spec['font_name']},{spec['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,{spec['outline_px']},{spec['shadow_px']},2,60,60,{spec['margin_v']},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    ASS_PATH.write_text("\n".join([header] + [f"Dialogue: 0,{_fmt_ass(c['t0'])},{_fmt_ass(c['t1'])},Default,,0,0,0,,{c['text']}" for c in cards]) + "\n", encoding="utf-8")
    SRT_PATH.write_text("\n".join(f"{i}\n{_fmt_srt(c['t0'])} --> {_fmt_srt(c['t1'])}\n{c['text']}\n" for i, c in enumerate(cards, 1)), encoding="utf-8")
    last_end = cards[-1]["t1"] if cards else 0.0
    print(f"[SubSyncP25-V7] Wrote {len(cards)} cards -> {ASS_PATH.name} (MarginV=400, Y={V.RES_Y - 400}px, end={last_end:.2f}s <= {max_end:.2f}s)", flush=True)
    return len(cards)


if __name__ == "__main__":
    generate_subtitles()
