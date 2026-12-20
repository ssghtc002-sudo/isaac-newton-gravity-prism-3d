"""gen_bgm.py — FluidSynth Japanese Koto, Shakuhachi, Shamisen & Taiko Dramatic Tension Score (<= 260 lines)."""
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

import katana_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_can_katana_cut_bullet_in_half.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 74, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 48])),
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


def _compose_dojo_katana_midi() -> bytes:
    """20.60s D-Hirajoshi Koto, Shakuhachi, Shamisen, Taiko & Orchestral Tension Score w/ exact 300ms silence."""
    m = _MidiScore()
    KOTO, SHAM, SHAK, TAIKO, CB, TRM, STR, BELL = 0, 1, 2, 3, 4, 5, 6, 7
    for ch, prog, pan, vol, ex in (
        (KOTO,  107, 38, 86, 98),   # GM 107 Koto — razor plucked Japanese ostinato
        (SHAM,  106, 86, 78, 92),   # GM 106 Shamisen — crisp rhythmic counterpoint
        (SHAK,   77, 64, 72, 88),   # GM 77 Shakuhachi — breathy dojo bamboo flute
        (TAIKO, 116, 52, 92, 110),  # GM 116 Taiko Drum — deep ceremonial tension strikes
        (CB,     43, 58, 76, 92),   # GM 43 Contrabass — ominous low pedal
        (TRM,    44, 34, 64, 82),   # GM 44 Tremolo Strings — steel-edge tension swell
        (STR,    48, 70, 68, 86),   # GM 48 String Ensemble — heroic payoff sustain
        (BELL,   14, 94, 62, 88),   # GM 14 Tubular Bells — harmonic sword chime
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_kiss = C.EV["blade_kiss"] / C.FPS
    t_cut = C.EV["cutaway_enter"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS
    t_end = C.DURATION_S - 0.16

    # D Hirajoshi Japanese scale: D(62), E(64), F(65), A(69), Bb(70), D(74), E(76), F(77)
    koto_pat = (62, 69, 65, 64, 62, 70, 69, 65)
    sham_pat = (50, 57, 53, 52, 50, 58, 57, 53)

    # Phase 1 (0.04..8.90s): Taut Koto & Shamisen ostinato + breathy Shakuhachi + ceremonial Taiko pulses
    tp, k = 0.04, 0
    while tp < t_cut - 0.08:
        step = 0.21 if tp < 4.10 else 0.17
        m.note(KOTO, koto_pat[k % len(koto_pat)], tp, step * 0.90, vel=94 if (k % 4 == 0) else 74)
        if k % 2 == 0:
            m.note(SHAM, sham_pat[k % len(sham_pat)], tp, step * 0.72, vel=82 if (k % 4 == 0) else 66)
        if k % 8 == 0:
            m.note(TAIKO, 42 if (k % 16 == 0) else 46, tp, 0.42, vel=96 if (k % 16 == 0) else 78)
        tp += step
        k += 1

    # Shakuhachi haunting motif across Shot 1A-1C
    for pitch, t0, dur, vel in (
        (74, 0.35, 1.35, 76), (70, 1.85, 0.95, 72), (69, 2.95, 1.05, 78),
        (65, 4.30, 1.40, 74), (64, 5.85, 1.15, 72), (62, 7.15, 1.55, 84),
    ):
        m.note(SHAK, pitch, t0, dur, vel=vel)
    for t0, dur, bn, sc in (
        (0.06, 4.00, 38, (50, 57, 62, 65)),      # Dm poise
        (4.12, 3.65, 34, (46, 53, 58, 62)),      # Bb snap illusion
        (7.82, 1.05, 33, (45, 52, 57, 61)),      # A7 pivot on "Instead, the opposite happens."
    ):
        m.note(CB, bn, t0, dur, vel=94)
        m.chord(STR, sc, t0, dur, vel=68)
    m.note(TAIKO, 38, t_kiss, 0.65, vel=112)
    m.note(BELL, 74, t_kiss, 0.85, vel=94)

    # Phase 2 (8.95..12.97s): Accelerating Koto + Tremolo Strings + Taiko heartbeat -> hard stop into 300ms silence
    end_2 = t_sil0 - 0.03
    m.cc_ramp(TRM, 11, t_cut, end_2, 72, 122, 12)
    m.note(CB, 38, t_cut, end_2 - t_cut, vel=104)
    m.chord(TRM, (62, 65, 69, 70), t_cut, end_2 - t_cut, vel=96)
    m.note(SHAK, 76, t_cut + 0.45, 1.85, vel=82)
    m.note(SHAK, 77, t_cut + 2.40, 1.35, vel=92)
    tc, j = t_cut + 0.03, 0
    while tc < end_2 - 0.06:
        u = (tc - t_cut) / max(0.1, end_2 - t_cut)
        dt = 0.17 * (0.56 ** u)
        note_k = (62, 65, 69, 70, 74, 76, 77, 81)[j % 8]
        m.note(KOTO, note_k, tc, dt * 0.85, vel=min(120, int(86 + 32 * u)))
        m.note(SHAM, note_k - 12, tc, dt * 0.65, vel=min(116, int(80 + 32 * u)))
        if j % 4 == 0:
            m.note(TAIKO, 40, tc, 0.34, vel=min(122, int(88 + 30 * u)))
        tc += dt
        j += 1

    # Phase 3 (13.30..20.44s): Heroic D-Hirajoshi Taiko barrage + soaring Koto & Strings clean-split payoff!
    m.note(TAIKO, 36, t_res, 0.95, vel=126)
    m.note(BELL, 74, t_res, 1.35, vel=118)
    m.note(BELL, 86, t_res + 0.05, 1.30, vel=96)
    for t0, t1, bn, st_c in (
        (t_res, 15.80, 38, (50, 57, 62, 69, 74)),    # D5 razor slice climax
        (15.84, 18.00, 34, (46, 53, 58, 65, 70)),    # Bb5 diverging halves
        (18.04, t_end, 38, (50, 57, 62, 69, 74)),    # D5 samurai resolution
    ):
        dur = max(0.2, t1 - t0 - 0.04)
        m.note(CB, bn, t0, dur, vel=114)
        m.chord(STR, st_c, t0, dur, vel=96)

    tp, k = t_res + 0.06, 0
    while tp < 19.25:
        p = (74, 69, 65, 69, 76, 74, 70, 69)[k % 8]
        m.note(KOTO, p, tp, 0.16, vel=104 if (k % 4 == 0) else 84)
        m.note(SHAM, p - 12, tp, 0.12, vel=92 if (k % 4 == 0) else 74)
        if k % 4 == 0:
            m.note(TAIKO, 38 if (k % 8 == 0) else 44, tp, 0.45, vel=116 if (k % 8 == 0) else 94)
        tp += 0.175
        k += 1

    m.note(SHAK, 74, t_res + 0.25, 2.20, vel=94)
    m.note(SHAK, 77, 16.00, 1.65, vel=90)
    m.note(SHAK, 74, 18.10, 1.95, vel=86)
    m.note(TAIKO, 36, 19.40, 0.90, vel=108)
    m.note(BELL, 74, 19.42, 1.05, vel=92)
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
    n_fi, n_fo = int(round(0.05 * SR)), int(round(0.45 * SR))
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
        arr = _apply_bgm_envelope_and_silence(_render_fluidsynth_stereo(_compose_dojo_katana_midi(), C.DURATION_S))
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
