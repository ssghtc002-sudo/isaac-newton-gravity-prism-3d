"""gen_subtitles.py — S3-19 V1 Pixel-Locked 1-4 Word Natural Sentence-Case ASS/SRT Generator (Y=1510px, <= 340 lines)."""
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

# Zero-dangling 1-4 word Natural Sentence Case single-line cards locked to exact S3-19 73-word script
_CARD_GROUPS: dict[str, tuple[tuple[int, str], ...]] = {
    "b1_hook": (
        (3, "Shoot a solid"),
        (2, "gold bar,"),
        (3, "and a 9mm"),
        (2, "won't ricochet."),
    ),
    "b2_sparks_punch": (
        (2, "You'd expect"),
        (2, "steel sparks,"),
        (3, "but it punches"),
        (2, "straight in."),
    ),
    "b3_slowdown": (
        (3, "Slow it down"),
        (3, "to see why."),
    ),
    "b4_soft_nail": (
        (3, "Pure 24-karat gold"),
        (3, "is as soft"),
        (3, "as your fingernail."),
    ),
    "b5_carves_clay": (
        (3, "The bullet carves"),
        (3, "a deep crater,"),
        (4, "peeling gold like clay."),
    ),
    "b6_denser_steel": (
        (4, "Yet gold is 2.5"),
        (4, "times denser than steel."),
    ),
    "b7a_weight_buries": (
        (2, "That weight"),
        (3, "buries the slug"),
    ),
    "b7b_dead_bar": (
        (4, "dead inside one bar."),
    ),
    "b8a_27lb": (
        (3, "Still, a 27-pound,"),
        (2, "million-dollar bar"),
    ),
    "b8b_worst_armor": (
        (3, "makes the worst"),
        (4, "body armor on Earth."),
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
    spec = {**V.SUBTITLE_SPEC, "margin_v": 410}  # Y = 1920 - 410 = 1510 px exact!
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

    max_end = float(spec.get("max_end_s", 22.88))  # End cleanly >=1.12s before 24.00s slump finale!
    sil0 = float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)  # 17.40s
    sil1 = float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)         # 17.70s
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
    print(f"[SubSyncP19-V1] Wrote {len(cards)} zero-dangling 1-4 word cards -> {ASS_PATH.name} (Y={y_px}px, end={last_end:.2f}s <= {max_end:.2f}s)", flush=True)
    return len(cards)


if __name__ == "__main__":
    generate_subtitles()
