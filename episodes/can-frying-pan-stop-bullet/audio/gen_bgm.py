"""gen_bgm.py — FluidSynth Taut Marimba, Pizzicato Strings & Metallic Anvil Orchestra Score (<= 240 lines)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import pan_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_can_frying_pan_stop_bullet.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _vlq(val: int) -> bytes:
    v = max(0, int(val))
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dependency Type-1 Standard MIDI File builder (120 BPM => 960 ticks/sec)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * 960.0))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 44])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 80) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 10) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            val = max(0, min(127, int(round(v0 + (v1 - v0) * u))))
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, val]))

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + (500000).to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
        chunks = [b"MTrk" + struct.pack(">I", len(t0_ev)) + t0_ev]
        for ch in sorted(self.tracks):
            buf, prev = bytearray(), 0
            for tick, _, msg in sorted(self.tracks[ch], key=lambda x: (x[0], x[1])):
                buf.extend(_vlq(tick - prev))
                buf.extend(msg)
                prev = tick
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_cast_iron_midi() -> bytes:
    """16.40s D-minor taut marimba + pizzicato strings + metallic anvil/timpani score w/ 300ms silence."""
    m = _MidiScore()
    MAR, PIZ, CB, CEL, STR, TRM, BR, TMP, ANV = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (MAR, 12, 42, 82, 96),   # Marimba — crisp wooden/ballistic pulse
        (PIZ, 45, 82, 78, 94),   # Pizzicato Strings — taut tension ostinato
        (CB,  43, 56, 76, 94),   # Contrabass — iron weight
        (CEL, 42, 70, 72, 90),   # Cello — dark mid tension
        (STR, 48, 64, 66, 84),   # String Ensemble — harmonic glue
        (TRM, 44, 34, 64, 82),   # Tremolo Strings — brittle fracture build
        (BR,  61, 86, 78, 90),   # Brass Section — payoff punch
        (TMP, 47, 50, 88, 108),  # Timpani — impact hits
        (ANV, 14, 96, 68, 92),   # Tubular Bells / metallic anvil strikes
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_imp = C.EV["front_impact"] / C.FPS
    t_cut = C.EV["cutaway_enter"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS
    t_end = C.DURATION_S - 0.15

    # Phase 1 (0.00..6.40s): Taut D-minor marimba & pizzicato ostinato + metallic anvil accents
    mar_pat = (62, 65, 69, 65, 67, 65, 64, 62)
    piz_pat = (50, 57, 53, 57, 55, 53, 52, 50)
    tp, k = 0.04, 0
    while tp < t_cut - 0.08:
        step = 0.18 if tp < 3.8 else 0.15
        vel_m = 92 if (k % 4 == 0) else 74
        m.note(MAR, mar_pat[k % len(mar_pat)], tp, step * 0.85, vel=vel_m)
        m.note(PIZ, piz_pat[k % len(piz_pat)], tp, step * 0.65, vel=84 if (k % 2 == 0) else 66)
        tp += step
        k += 1
    for t0, dur, bn, sc in (
        (0.04, 3.70, 38, (50, 57, 62, 65)),      # Dm poise
        (3.80, 1.95, 34, (46, 53, 58, 62)),      # Bb thick-iron illusion
        (5.78, 0.56, 33, (45, 52, 57, 61)),      # A7 twist on "It isn't."
    ):
        m.note(CB, bn, t0, dur, vel=96)
        m.chord(STR, sc, t0, dur, vel=72)
    m.note(ANV, 74, 0.10, 0.55, vel=92)
    m.note(TMP, 38, 1.32, 0.50, vel=96)
    m.note(ANV, 69, t_imp, 0.65, vel=112)
    m.note(TMP, 33, t_imp, 0.70, vel=114)

    # Phase 2 (6.42..10.07s): Accelerating brittle cutaway tension -> hard stop into 300ms silence
    end_2 = t_sil0 - 0.03
    m.cc_ramp(TRM, 11, t_cut, end_2, 74, 122, 12)
    m.cc_ramp(CEL, 11, t_cut, end_2, 80, 118, 10)
    m.note(CB, 38, t_cut, end_2 - t_cut, vel=106)
    m.chord(TRM, (62, 65, 69, 73), t_cut, end_2 - t_cut, vel=98)
    tc, j = t_cut + 0.02, 0
    while tc < end_2 - 0.06:
        u = (tc - t_cut) / max(0.1, end_2 - t_cut)
        dt = 0.16 * (0.58 ** u)
        note_m = (62, 65, 69, 70, 73, 74, 77, 81)[j % 8]
        m.note(MAR, note_m, tc, dt * 0.80, vel=min(120, int(86 + 32 * u)))
        m.note(PIZ, note_m - 12, tc, dt * 0.60, vel=min(118, int(82 + 32 * u)))
        if j % 4 == 0:
            m.note(CEL, 50 + (j % 3) * 2, tc, dt * 1.6, vel=96)
        if j % 8 == 0:
            m.note(ANV, 81, tc, 0.28, vel=88)
        tc += dt
        j += 1

    # Phase 3 (10.40..16.25s): Explosive D-minor -> D-power brass, anvil, timpani & driving marimba payoff
    m.note(TMP, 38, t_res, 0.90, vel=124)
    m.note(ANV, 74, t_res, 1.20, vel=120)
    m.note(ANV, 62, t_res + 0.04, 1.20, vel=112)
    for t0, t1, bn, br_c, st_c in (
        (t_res, 12.60, 38, (38, 45, 50, 57), (50, 57, 62, 69)),   # D5 punch-through
        (12.64, 14.40, 34, (34, 41, 46, 53), (46, 53, 58, 65)),   # Bb5 spall cascade
        (14.44, t_end, 38, (38, 45, 50, 57, 62), (50, 57, 62, 69)),  # D5 heroic resolution
    ):
        dur = max(0.2, t1 - t0 - 0.04)
        m.note(CB, bn, t0, dur, vel=116)
        m.chord(BR, br_c, t0, dur, vel=108)
        m.chord(STR, st_c, t0, dur, vel=96)
    tp, k = t_res + 0.06, 0
    while tp < 14.90:
        p = (62, 69, 74, 69, 65, 69)[k % 6]
        m.note(MAR, p, tp, 0.14, vel=98 if k % 3 == 0 else 80)
        m.note(PIZ, p - 12, tp, 0.11, vel=90 if k % 3 == 0 else 72)
        tp += 0.165
        k += 1
    m.note(TMP, 38, 11.60, 0.85, vel=116)
    m.note(ANV, 74, 15.02, 1.15, vel=96)
    return m.to_bytes()


def _render_fluidsynth_stereo(midi_bytes: bytes, dur_s: float) -> np.ndarray:
    fs = shutil.which("fluidsynth")
    if not fs or not SF2_PATH.is_file():
        raise RuntimeError(f"FluidSynth or FluidR3_GM.sf2 missing ({fs}, {SF2_PATH})")
    with tempfile.TemporaryDirectory() as td:
        mid, raw_wav = Path(td) / "score.mid", Path(td) / "raw.wav"
        mid.write_bytes(midi_bytes)
        subprocess.run(
            [fs, "-ni", "-g", "0.75", "-r", str(SR), "-F", str(raw_wav), str(SF2_PATH), str(mid)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(raw_wav), "rb") as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            arr = pcm.reshape(-1, wf.getnchannels())[:, :2].copy()
    n_tot = int(round(dur_s * SR))
    out = np.zeros((n_tot, 2), dtype=np.float32)
    out[: min(n_tot, len(arr))] = arr[: min(n_tot, len(arr))]
    return out


def _apply_bgm_envelope_and_silence(arr: np.ndarray) -> np.ndarray:
    n_tot = len(arr)
    b_hp, a_hp = butter(2, 34.0 / (SR * 0.5), btype="high")
    arr = np.column_stack([filtfilt(b_hp, a_hp, arr[:, c]).astype(np.float32) for c in range(2)])
    n_fi, n_fo = int(round(0.05 * SR)), int(round(0.42 * SR))
    arr[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    arr[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]

    # Enforce EXACT 300 ms digital silence (peak == 0.00000) across bgm_silence_start..bgm_resume
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    n_ramp = int(round(0.014 * SR))
    if s0 > n_ramp:
        arr[s0 - n_ramp : s0] *= np.linspace(1.0, 0.0, n_ramp, dtype=np.float32)[:, None]
    arr[s0:s1, :] = 0.0
    if s1 + n_ramp < n_tot:
        arr[s1 : s1 + n_ramp] *= np.linspace(0.0, 1.0, n_ramp, dtype=np.float32)[:, None]

    pk = float(np.max(np.abs(arr))) or 1.0
    arr = (arr * (0.86 / pk)).astype(np.float32)
    arr[s0:s1, :] = 0.0
    return arr


def generate_bgm(force_render: bool = False) -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
    if CACHE_OGG.is_file() and not force_render:
        tmp_wav = BGM_WAV.with_suffix(".dec.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
        tmp_wav.unlink(missing_ok=True)
        n_tot = int(round(C.DURATION_S * SR))
        buf = np.zeros((n_tot, 2), dtype=np.float32)
        buf[: min(n_tot, len(arr))] = arr[: min(n_tot, len(arr))]
        arr = _apply_bgm_envelope_and_silence(buf)
    else:
        arr = _apply_bgm_envelope_and_silence(_render_fluidsynth_stereo(_compose_cast_iron_midi(), C.DURATION_S))
        pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(str(BGM_WAV), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(BGM_WAV), "-c:a", "libvorbis", "-q:a", "7", str(CACHE_OGG), "-loglevel", "error"],
            check=True,
        )
        return BGM_WAV

    pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_render=True)
