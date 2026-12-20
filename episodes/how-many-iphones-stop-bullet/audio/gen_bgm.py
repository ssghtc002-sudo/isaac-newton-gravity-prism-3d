"""gen_bgm.py — FluidSynth Crisp Synth-Marimba, Glass Harp & Tense Sub Bass Score (D Minor, <= 260 lines)."""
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

import iphones_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_many_iphones_stop_bullet.ogg"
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


def _compose_tech_lab_midi() -> bytes:
    """20.0s Crisp Synth-Marimba Pulse + Glass Harp + Tense Sub Bass (D Minor -> Thermal Tension)."""
    m = _MidiScore()
    # GM Programs: 12 Marimba, 11 Vibraphone, 46 Orchestral Harp, 98 FX Crystal (Glass Harp),
    # 38 Synth Bass 1, 43 Contrabass, 45 Pizzicato, 48 Strings Ensemble, 47 Timpani
    MAR, VIB, HRP, GLH, SUB, CBS, PIZ, STR, TMP = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (MAR, 12, 46, 86, 98),
        (VIB, 11, 82, 72, 90),
        (HRP, 46, 88, 76, 94),
        (GLH, 98, 34, 68, 86),
        (SUB, 38, 64, 82, 96),
        (CBS, 43, 58, 74, 92),
        (PIZ, 45, 76, 68, 88),
        (STR, 48, 64, 62, 82),
        (TMP, 47, 52, 80, 102),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_sil0 = C.EV["bgm_silence_start"] / float(C.FPS)  # 13.50s
    t_res = C.EV["bgm_resume"] / float(C.FPS)          # 13.85s
    t_hiss = C.EV["battery_hiss"] / float(C.FPS)       # 16.30s
    t_smoke = C.EV["smoke_burst"] / float(C.FPS)       # 17.47s

    # Harmonic progression (D minor clinical precision): Dm -> Bbmaj7 -> Gm7 -> A7sus4 -> [SILENCE] -> Dm(add9)
    chords = (
        (0.00, 4.05, 38, (50, 57, 62, 65)),   # Dm (Hook + 7-phone reveal)
        (4.10, 2.60, 34, (46, 53, 57, 62)),   # Bbmaj7 (Cutaway glass/aluminum)
        (6.75, 2.75, 43, (50, 55, 58, 62)),   # Gm7 (Dense lithium battery)
        (9.55, 3.80, 45, (52, 57, 62, 64)),   # A7sus4 -> rising stop tension into Phone #5
    )
    for t0, dur, bass_n, st_c in chords:
        m.note(SUB, bass_n, t0, min(dur, max(0.1, t_sil0 - t0 - 0.08)), vel=92)
        m.note(CBS, bass_n + 12, t0, min(dur, max(0.1, t_sil0 - t0 - 0.08)), vel=76)
        m.chord(STR, st_c, t0, min(dur, max(0.1, t_sil0 - t0 - 0.08)), vel=70)
        m.chord(GLH, tuple(p + 12 for p in st_c[:3]), t0 + 0.04, min(dur * 0.75, max(0.1, t_sil0 - t0 - 0.12)), vel=66)

    # Crisp synth-marimba 16th/8th kinetic pulse driving 0.05s..13.38s (stops cleanly before 13.50s silence!)
    mar_pat = (62, 69, 65, 74, 69, 65, 64, 69)
    hrp_pat = (74, 77, 81, 86, 81, 77, 76, 81)
    tp, k = 0.06, 0
    while tp < t_sil0 - 0.14:
        step = 0.1875 if tp < 4.10 else (0.165 if tp < 9.55 else 0.150)
        shift = 0 if tp < 4.10 else (-4 if tp < 6.75 else (-2 if tp < 9.55 else 2))
        vel = 86 if (k % 4 == 0) else 68
        m.note(MAR, mar_pat[k % len(mar_pat)] + shift, tp, step * 0.72, vel=vel)
        if k % 2 == 0:
            m.note(PIZ, mar_pat[k % len(mar_pat)] - 12 + shift, tp, step * 0.85, vel=70)
        if k % 3 == 0:
            m.note(HRP, hrp_pat[k % len(hrp_pat)] + shift, tp, step * 1.4, vel=72)
        if k % 4 == 2:
            m.note(VIB, mar_pat[k % len(mar_pat)] + 12 + shift, tp, step * 1.2, vel=64)
        tp += step
        k += 1

    # Timpani accent on Phone #1 impact, cutaway entry, and tension build before Phone #5 stop
    m.note(TMP, 38, C.EV["phone1_impact"] / float(C.FPS), 0.35, vel=94)
    m.note(TMP, 38, C.EV["phone3_impact"] / float(C.FPS), 0.32, vel=84)
    m.note(TMP, 45, C.EV["phone5_impact"] / float(C.FPS), 0.40, vel=96)
    m.cc_ramp(STR, 11, 9.55, t_sil0 - 0.08, 72, 108, 12)

    # ── BEAT 4 POST-SILENCE RESUME (13.85s..19.90s): Ominous Thermal-Runaway Swell & Payoff ──
    m.note(SUB, 38, t_res, 2.35, vel=96)
    m.note(CBS, 50, t_res, 2.35, vel=84)
    m.chord(STR, (50, 57, 62, 65), t_res, 2.40, vel=82)
    m.note(TMP, 38, t_res, 0.45, vel=98)

    # Thermal hiss & swell pulsing synth-marimba + crystalline glass harp shimmer -> finale resolve
    m.note(SUB, 34, t_hiss, 1.15, vel=94)
    m.note(SUB, 38, t_smoke, 2.35, vel=98)
    m.note(CBS, 50, t_smoke, 2.35, vel=86)
    m.chord(STR, (50, 57, 64, 69), t_smoke, 2.35, vel=88)  # Dm(add9) dramatic payoff chord
    m.chord(GLH, (74, 81, 88), t_smoke + 0.06, 2.15, vel=76)
    m.note(TMP, 38, t_smoke, 0.55, vel=100)

    tp2, j = t_res + 0.08, 0
    while tp2 < C.DURATION_S - 0.55:
        step = 0.20 if tp2 < t_smoke else 0.25
        m.note(MAR, mar_pat[j % len(mar_pat)], tp2, step * 0.78, vel=82 if j % 2 == 0 else 66)
        if j % 2 == 0:
            m.note(HRP, hrp_pat[j % len(hrp_pat)], tp2, step * 1.35, vel=74)
        tp2 += step
        j += 1

    return m.to_bytes()


def _enforce_digital_silence(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across `bgm_silence_start..bgm_resume` (350ms)."""
    n_tot = int(round(C.DURATION_S * SR))
    if len(sig) < n_tot:
        sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant")
    else:
        sig = sig[:n_tot].copy()
    s0 = max(0, min(n_tot, int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))))
    s1 = max(s0, min(n_tot, int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))))
    fade_n = int(round(0.018 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
    n_fi, n_fo = int(round(0.04 * SR)), int(round(0.30 * SR))
    sig[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    sig[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    # Re-assert strict zero across exact silence window after any filtering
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
        _render_fluidsynth_ogg(_compose_tech_lab_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    # Clean clinical polish: gentle 32 Hz rumble HPF + airy top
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
    print(f"[gen_bgm] FluidSynth Marimba/GlassHarp/Sub -> {BGM_WAV.name} (sil={(s1 - s0) / SR * 1000:.0f}ms, pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
