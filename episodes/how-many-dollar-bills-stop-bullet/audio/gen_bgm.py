"""gen_bgm.py — FluidSynth Tension Marimba, Cello Ostinato & Orchestral Percussion (E Minor, <= 255 lines)."""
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

import dollars_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_many_dollar_bills_stop_bullet.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 40])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 78) -> None:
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


def _compose_ballistics_midi() -> bytes:
    """25.0s FluidSynth Tension Marimba + Cello Ostinato + Orchestral Percussion (E Minor)."""
    m = _MidiScore()
    # GM Programs: 12 Marimba, 42 Cello, 43 Contrabass, 45 Pizzicato Strings,
    # 48 String Ensemble, 11 Vibraphone, 47 Timpani, 116 Taiko Drum, 115 Woodblock
    MAR, CEL, CBS, PIZ, STR, VIB, TMP, TAI, WDB = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (MAR, 12, 44, 88, 100),
        (CEL, 42, 68, 84, 96),
        (CBS, 43, 56, 80, 92),
        (PIZ, 45, 78, 72, 90),
        (STR, 48, 64, 62, 82),
        (VIB, 11, 86, 66, 86),
        (TMP, 47, 50, 86, 104),
        (TAI, 116, 60, 82, 98),
        (WDB, 115, 34, 68, 90),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_sil0 = C.EV["bgm_silence_start"] / float(C.FPS)  # 21.933s
    t_res = C.EV["bgm_resume"] / float(C.FPS)          # 22.233s
    t_imp = C.EV["front_impact"] / float(C.FPS)        # 1.400s
    t_cut = C.EV["cutaway_open"] / float(C.FPS)        # 4.317s
    t_wrap = C.EV["fiber_wrap_start"] / float(C.FPS)   # 10.833s
    t_conf = C.EV["confetti_burst_2"] / float(C.FPS)   # 16.533s

    # Harmonic progression (E minor tension): Em -> Cmaj7 -> Am7 -> B7sus4 -> Em9 -> B7 -> [300ms SILENCE] -> Em(add9)
    chords = (
        (0.00, 4.25, 40, (52, 59, 64, 67)),   # Em (Hook + impact)
        (4.30, 3.20, 36, (48, 55, 59, 64)),   # Cmaj7 (Cotton 75%)
        (7.55, 3.15, 45, (52, 57, 60, 64)),   # Am7 (Linen 25% fabric)
        (10.75, 5.45, 47, (54, 59, 64, 66)),  # B7sus4 (Fibers wrapping & mushrooming)
        (16.25, 3.10, 40, (52, 59, 66, 67)),  # Em9 (Confetti burst)
        (19.40, 2.40, 47, (54, 59, 63, 66)),  # B7 rising tension into 600-bill dead stop!
    )
    for t0, dur, bass_n, st_c in chords:
        d_cl = min(dur, max(0.10, t_sil0 - t0 - 0.08))
        m.note(CBS, bass_n, t0, d_cl, vel=88)
        m.note(CEL, bass_n + 12, t0, d_cl, vel=82)
        m.chord(STR, st_c, t0, d_cl, vel=68)

    # Driving tension marimba + cello rhythmic ostinato & crisp woodblock/taiko percussion (0.04s..21.82s)
    mar_pat = (64, 71, 67, 76, 71, 67, 66, 71)
    cel_pat = (52, 52, 55, 52, 59, 55, 54, 52)
    tp, k = 0.05, 0
    while tp < t_sil0 - 0.12:
        step = 0.1875 if tp < 10.75 else (0.165 if tp < 16.25 else 0.145)
        shift = 0 if tp < 4.30 else (-4 if tp < 7.55 else (-2 if tp < 10.75 else (2 if tp < 16.25 else 0)))
        vel = 88 if (k % 4 == 0) else 68
        m.note(MAR, mar_pat[k % len(mar_pat)] + shift, tp, step * 0.72, vel=vel)
        if k % 2 == 0:
            m.note(CEL, cel_pat[k % len(cel_pat)] + shift, tp, step * 1.45, vel=76)
            m.note(PIZ, mar_pat[k % len(mar_pat)] - 12 + shift, tp, step * 0.85, vel=70)
        if k % 4 == 0:
            m.note(TAI, 40 if k % 8 == 0 else 43, tp, 0.20, vel=84 if tp > 16.0 else 70)
        if k % 4 == 2:
            m.note(WDB, 76 if k % 8 == 2 else 72, tp, 0.08, vel=64)
        if k % 6 == 3:
            m.note(VIB, mar_pat[k % len(mar_pat)] + 12 + shift, tp, step * 1.35, vel=62)
        tp += step
        k += 1

    # Orchestral timpani hits locked to ballistic milestones
    for t_hit, p_n, v_n in (
        (t_imp, 40, 96), (t_cut, 36, 84), (t_wrap, 47, 88), (t_conf, 40, 94), (t_sil0 - 0.18, 47, 100),
    ):
        m.note(TMP, p_n, t_hit, 0.34, vel=v_n)
    m.cc_ramp(CEL, 11, 18.20, t_sil0 - 0.06, 78, 116, 12)
    m.cc_ramp(STR, 11, 18.20, t_sil0 - 0.06, 70, 110, 12)

    # ── POST-SILENCE HEROIC PAYOFF (22.233s..24.90s): Em(add9) Resolve on "around 600 bills deep." ──
    m.note(CBS, 40, t_res, 2.55, vel=98)
    m.note(CEL, 52, t_res, 2.55, vel=94)
    m.chord(STR, (52, 59, 66, 71), t_res, 2.55, vel=88)
    m.note(TMP, 40, t_res, 0.55, vel=104)
    m.note(TAI, 40, t_res, 0.38, vel=96)
    for j, t_p in enumerate((t_res + 0.06, t_res + 0.32, t_res + 0.60, t_res + 0.92, t_res + 1.28, t_res + 1.66)):
        m.note(MAR, (64, 67, 71, 76, 71, 64)[j], t_p, 0.34, vel=84 - j * 4)
        m.note(VIB, (76, 79, 83, 88, 83, 76)[j], t_p + 0.04, 0.55, vel=68 - j * 4)

    return m.to_bytes()


def _enforce_digital_silence(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across `bgm_silence_start..bgm_resume` (300ms)."""
    n_tot = int(round(C.DURATION_S * SR))
    if len(sig) < n_tot:
        sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant")
    else:
        sig = sig[:n_tot].copy()
    s0 = max(0, min(n_tot, int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))))
    s1 = max(s0, min(n_tot, int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))))
    fade_n = int(round(0.016 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
    n_fi, n_fo = int(round(0.04 * SR)), int(round(0.32 * SR))
    sig[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    sig[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    return sig


def _render_fluidsynth_ogg(midi_bytes: bytes, out_ogg: Path) -> None:
    if not SF2_PATH.is_file():
        raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None:
        raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_wav = Path(td) / "score.mid", Path(td) / "raw.wav"
        mid_p.write_bytes(midi_bytes)
        subprocess.run(
            ["fluidsynth", "-ni", "-F", str(raw_wav), "-r", str(SR), "-g", "0.85", str(SF2_PATH), str(mid_p)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_wav), "-c:a", "libvorbis", "-q:a", "7", str(out_ogg), "-loglevel", "error"],
            check=True,
        )


def _decode_ogg_f32(ogg_path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        tmp_wav = Path(td) / "dec.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_ballistics_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    b_hp, a_hp = butter(2, 32.0 / (SR * 0.5), btype="high")
    sig = np.column_stack([filtfilt(b_hp, a_hp, sig[:, c]).astype(np.float32) for c in range(2)])
    pk = float(np.max(np.abs(sig))) or 1.0
    sig = sig * (0.88 / pk)
    sig = _enforce_digital_silence(sig)

    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    print(f"[gen_bgm] FluidSynth Marimba/Cello/Perc -> {BGM_WAV.name} (sil={(s1 - s0) / SR * 1000:.0f}ms, pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
