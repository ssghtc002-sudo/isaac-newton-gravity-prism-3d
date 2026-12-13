"""gen_subtitles.py — Pixel-Locked 1-3 Word ASS/SRT Subtitles via studio_voice_sync."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import mg_contract as C  # noqa: E402
import json
from studio_voice_sync import _fmt_ass, _fmt_srt, build_synced_subtitles  # noqa: E402

SUB_DIR = EP_ROOT / "subtitles"
ASS_PATH = SUB_DIR / "subtitles.ass"
SRT_PATH = SUB_DIR / "subtitles.srt"


def _fix_ten_rounds_orphan() -> None:
    """Split 'ten rounds a' / 'second' -> 'ten rounds' / 'a second.' using exact manifest timings."""
    mf = json.loads((EP_ROOT / "audio/output/voice_manifest.json").read_text(encoding="utf-8"))
    words = next((l.get("words", []) for l in mf["lines"] if l.get("id") == "s7_burst"), [])
    by_tok = {str(w["text"]).strip().lower(): w for w in words}
    if not all(k in by_tok for k in ("ten", "rounds", "a", "second")):
        return
    t_ten0, t_a0, t_sec1 = float(by_tok["ten"]["t0"]), float(by_tok["a"]["t0"]), float(by_tok["second"]["t1"])
    ass = ASS_PATH.read_text(encoding="utf-8")
    old_ass = f"Dialogue: 0,{_fmt_ass(t_ten0)},{_fmt_ass(t_sec1 - (t_sec1 - float(by_tok['second']['t0'])))},Default,,0,0,0,,ten rounds a\nDialogue: 0,{_fmt_ass(float(by_tok['second']['t0']))},{_fmt_ass(t_sec1)},Default,,0,0,0,,second"
    new_ass = f"Dialogue: 0,{_fmt_ass(t_ten0)},{_fmt_ass(t_a0)},Default,,0,0,0,,ten rounds\nDialogue: 0,{_fmt_ass(t_a0)},{_fmt_ass(t_sec1)},Default,,0,0,0,,a second."
    if old_ass in ass:
        ASS_PATH.write_text(ass.replace(old_ass, new_ass, 1), encoding="utf-8")
    else:
        lines = ass.splitlines()
        for i in range(len(lines) - 1):
            if lines[i].endswith(",,ten rounds a") and lines[i + 1].endswith(",,second"):
                lines[i], lines[i + 1] = new_ass.splitlines()
                ASS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
                break
    srt = SRT_PATH.read_text(encoding="utf-8")
    t_sec0 = float(by_tok["second"]["t0"])
    old_srt = f"{_fmt_srt(t_ten0)} --> {_fmt_srt(t_sec0)}\nten rounds a"
    if old_srt in srt:
        srt = srt.replace(old_srt, f"{_fmt_srt(t_ten0)} --> {_fmt_srt(t_a0)}\nten rounds", 1)
        srt = srt.replace(f"{_fmt_srt(t_sec0)} --> {_fmt_srt(t_sec1)}\nsecond", f"{_fmt_srt(t_a0)} --> {_fmt_srt(t_sec1)}\na second.", 1)
        SRT_PATH.write_text(srt, encoding="utf-8")


def generate_subtitles() -> int:
    n = build_synced_subtitles(C, EP_ROOT)
    _fix_ten_rounds_orphan()
    return n


if __name__ == "__main__":
    generate_subtitles()
