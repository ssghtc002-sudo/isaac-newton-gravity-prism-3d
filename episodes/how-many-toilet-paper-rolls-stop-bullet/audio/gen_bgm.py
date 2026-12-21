"""gen_bgm.py — FluidSynth D-Minor Kinetic Lab Strings, Harp, Brass & Timpani Score (<= 245 lines)."""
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

import tp_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 128 BPM => 1024 ticks/sec (tempo = 468750 us/beat)
TEMPO_US = 468750
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_tp_rolls.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (128 BPM)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_S))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 38])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 76) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 10) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            val = max(0, min(127, int(round(v0 + (v1 - v0) * u))))
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, val]))

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + TEMPO_US.to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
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


def _compose_tp_ballistics_midi() -> bytes:
    """24.0s D-Minor Kinetic Lab Score: Orchestral Harp, Pizzicato, Horns, Xylophone, Contrabass & Timpani."""
    m = _MidiScore()
    # Distinct S3-11 Sonic Palette (Zero-Clone DNA vs S3-01):
    # 46 Orchestral Harp, 45 Pizzicato, 43 Contrabass, 48 Strings, 60 French Horn, 13 Xylophone, 47 Timpani, 116 Taiko, 9 Glockenspiel
    HRP, PIZ, CBS, STR, HRN, XYL, TMP, TAI, GLK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (HRP, 46, 40, 88, 98),
        (PIZ, 45, 76, 84, 96),
        (CBS, 43, 56, 82, 94),
        (STR, 48, 64, 64, 84),
        (HRN, 60, 52, 74, 88),
        (XYL, 13, 86, 68, 88),
        (TMP, 47, 48, 88, 102),
        (TAI, 116, 60, 82, 98),
        (GLK, 9, 82, 64, 86),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_sil0 = C.EV["bgm_silence_start"] / float(C.FPS)  # 21.100s
    t_res = C.EV["bgm_resume"] / float(C.FPS)          # 21.400s
    t_imp1 = C.EV["shot1_impact"] / float(C.FPS)       # 1.600s
    t_snow = C.EV["roll_explode_snow"] / float(C.FPS)  # 5.383s
    t_s16 = C.EV["lane1_stop_16"] / float(C.FPS)       # 14.150s
    t_f2 = C.EV["shot2_fire"] / float(C.FPS)           # 18.967s
    t_p16 = C.EV["shot2_pass_16"] / float(C.FPS)       # 20.233s

    # Harmonic arc (D minor): Dm -> Bbmaj7 -> Gm7 -> A7sus4 -> Dm(16!) -> Fmaj7(2-ply) -> A7(surge!) -> [300ms SILENCE] -> Dm(add9)
    chords = (
        (0.04, 4.50, 38, (50, 57, 62, 65)),   # Dm (Hook + .50 AE shot)
        (4.56, 4.80, 34, (46, 53, 57, 62)),   # Bbmaj7 (Snow burst + X-ray layers)
        (9.40, 4.70, 43, (50, 55, 58, 62)),   # Gm7 (Single-ply dense drag)
        (14.15, 0.72, 38, (50, 57, 62, 69)),  # Dm accent on Gold 16 stop!
        (14.90, 4.00, 41, (53, 57, 60, 64)),  # Fmaj7 (Airy 2-ply comparison)
        (18.92, 2.08, 45, (52, 57, 61, 67)),  # A7 driving surge past Gold 16 -> 300ms cut!
    )
    for t0, dur, bass_n, st_c in chords:
        d_cl = min(dur, max(0.10, t_sil0 - t0 - 0.06))
        m.note(CBS, bass_n, t0, d_cl, vel=88)
        m.chord(STR, st_c, t0, d_cl, vel=68)
        m.note(HRN, bass_n + 12, t0, min(d_cl, 1.8), vel=74)

    # Kinetic lab ostinato: harp arpeggio + pizzicato drive + xylophone precision ticks
    harp_pat = (62, 69, 65, 74, 69, 65, 64, 69)
    piz_pat = (50, 50, 53, 50, 57, 53, 52, 50)
    tp, k = 0.04, 0
    while tp < t_sil0 - 0.10:
        step = 0.175 if tp < 14.90 else (0.165 if tp < 18.92 else 0.132)
        shift = 0 if tp < 4.56 else (-4 if tp < 9.40 else (5 if tp < 14.15 else (3 if tp < 18.92 else 7)))
        vel = 88 if (k % 4 == 0) else 68
        m.note(HRP, harp_pat[k % len(harp_pat)] + shift, tp, step * 0.85, vel=vel)
        if k % 2 == 0:
            m.note(PIZ, piz_pat[k % len(piz_pat)] + shift, tp, step * 0.90, vel=76)
        if k % 4 == 0:
            m.note(TAI, 38 if k % 8 == 0 else 41, tp, 0.18, vel=86 if tp > 18.8 else 70)
        if k % 4 == 2:
            m.note(XYL, harp_pat[k % len(harp_pat)] + 12 + shift, tp, 0.08, vel=64)
        tp += step
        k += 1

    # Timpani & horn milestone accents
    for t_hit, p_n, v_n in (
        (t_imp1, 38, 94), (t_snow, 34, 88), (t_s16, 38, 96), (t_f2, 45, 96), (t_p16, 45, 98), (t_sil0 - 0.14, 45, 102),
    ):
        m.note(TMP, p_n, t_hit, 0.30, vel=v_n)
    m.note(GLK, 74, t_s16, 0.45, vel=82)  # Crisp sparkle on Gold 16
    m.cc_ramp(HRN, 11, 18.90, t_sil0 - 0.05, 76, 118, 10)
    m.cc_ramp(STR, 11, 18.90, t_sil0 - 0.05, 72, 114, 10)

    # POST-SILENCE HEROIC PAYOFF (21.400s..23.90s): Authoritative Dm(add9) Resolve on "26."!
    m.note(CBS, 38, t_res, 2.40, vel=98)
    m.note(HRN, 50, t_res, 2.40, vel=94)
    m.chord(STR, (50, 57, 64, 69), t_res, 2.40, vel=90)
    m.note(TMP, 38, t_res, 0.55, vel=106)
    m.note(TAI, 38, t_res, 0.36, vel=98)
    for j, t_p in enumerate((t_res + 0.04, t_res + 0.28, t_res + 0.56, t_res + 0.88, t_res + 1.24, t_res + 1.62)):
        m.note(HRP, (62, 65, 69, 74, 69, 62)[j], t_p, 0.38, vel=86 - j * 4)
        m.note(GLK, (74, 77, 81, 86, 81, 74)[j], t_p + 0.03, 0.50, vel=72 - j * 4)

    return m.to_bytes()


def _enforce_digital_silence(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across `bgm_silence_start..bgm_resume` (300ms)."""
    n_tot = int(round(C.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    s0 = max(0, min(n_tot, int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))))
    s1 = max(s0, min(n_tot, int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))))
    fade_n = int(round(0.015 * SR))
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
        _render_fluidsynth_ogg(_compose_tp_ballistics_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    b_hp, a_hp = butter(2, 32.0 / (SR * 0.5), btype="high")
    sig = np.column_stack([filtfilt(b_hp, a_hp, sig[:, c]).astype(np.float32) for c in range(2)])
    pk = float(np.max(np.abs(sig))) or 1.0
    sig = _enforce_digital_silence(sig * (0.88 / pk))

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
    print(f"[gen_bgm] FluidSynth D-Minor Harp/Strings/Horns -> {BGM_WAV.name} (sil={(s1 - s0) / SR * 1000:.0f}ms, pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
