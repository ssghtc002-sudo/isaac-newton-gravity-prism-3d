"""gen_bgm.py — FluidSynth Driving Acoustic Guitar, Strings & Percussion Desert Proving-Range Score (E Minor, <= 255 lines)."""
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

import waterjugs_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_many_water_jugs_stop_bullet.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 78, expr: int = 96) -> None:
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


def _compose_range_midi() -> bytes:
    """24.50s Sunlit Proving-Range Acoustic Guitar, Strings, Acoustic Bass & Percussion (E Minor)."""
    m = _MidiScore()
    # GM Programs: 25 Steel Acoustic Guitar, 24 Nylon Guitar, 32 Acoustic Bass, 48 Strings Ensemble,
    # 45 Pizzicato Strings, 42 Cello, 47 Timpani, Ch 9 Standard Percussion Kit
    GTR, NYL, BAS, STR, PIZ, CEL, TMP, DRM = 0, 1, 2, 3, 4, 5, 6, 9
    for ch, prog, pan, vol, ex in (
        (GTR, 25, 42, 92, 102),
        (NYL, 24, 86, 78, 94),
        (BAS, 32, 62, 86, 98),
        (STR, 48, 64, 68, 86),
        (PIZ, 45, 76, 72, 90),
        (CEL, 42, 54, 76, 92),
        (TMP, 47, 50, 82, 100),
    ):
        m.setup(ch, prog, pan, vol, ex)
    m._add(DRM, 0.0, 1, bytes([0xB0 | DRM, 7, 84]))

    t_sil0 = C.EV["bgm_silence_start"] / float(C.FPS)   # 9.40 s
    t_res = C.EV["bgm_resume"] / float(C.FPS)           # 9.70 s
    t_shat = C.EV["rifle_shatter"] / float(C.FPS)       # 16.60 s
    t_pay = C.EV["payoff_pullback"] / float(C.FPS)      # 19.32 s

    # Pre-silence driving proving-range chords (0.00..9.28s): Em -> Cmaj7 -> Am7 -> B7sus4
    pre_chords = (
        (0.00, 2.45, 40, (52, 59, 64, 67)),  # Em (Shot 1A race)
        (2.50, 2.30, 36, (48, 55, 60, 64)),  # Cmaj7 (Shot 1B 6-jug reveal)
        (4.85, 2.20, 45, (52, 57, 60, 64)),  # Am7 (Impacts)
        (7.10, 2.15, 47, (54, 59, 64, 66)),  # B7sus4 -> tension into 300ms silence
    )
    for t0, dur, bass_n, st_c in pre_chords:
        d = min(dur, max(0.1, t_sil0 - t0 - 0.08))
        m.note(BAS, bass_n, t0, d, vel=90)
        m.note(CEL, bass_n + 12, t0, d, vel=76)
        m.chord(STR, st_c, t0, d, vel=68)

    # Driving acoustic guitar & crisp outdoor percussion pulse (0.06s..9.22s)
    gtr_em = (52, 59, 64, 67, 64, 59, 62, 59)
    nyl_em = (64, 67, 71, 76, 71, 67, 66, 71)
    tp, k = 0.06, 0
    while tp < t_sil0 - 0.16:
        step = 0.20 if tp < 4.85 else 0.175
        shift = 0 if tp < 2.50 else (-4 if tp < 4.85 else (-7 if tp < 7.10 else -5))
        vel = 88 if (k % 4 == 0) else 68
        m.note(GTR, gtr_em[k % len(gtr_em)] + shift, tp, step * 0.86, vel=vel)
        if k % 2 == 0:
            m.note(NYL, nyl_em[k % len(nyl_em)] + shift, tp, step * 1.15, vel=66)
            m.note(DRM, 42, tp, 0.06, vel=54 if (k % 4) else 70)  # Closed hi-hat tick
        if k % 4 == 0:
            m.note(DRM, 36, tp, 0.10, vel=78)  # Acoustic kick pulse
        if k % 4 == 2:
            m.note(DRM, 37, tp, 0.08, vel=64)  # Crisp rim/sidestick
        if k % 3 == 0:
            m.note(PIZ, gtr_em[k % len(gtr_em)] + shift, tp, step * 0.72, vel=66)
        tp += step
        k += 1

    m.note(TMP, 40, C.EV["rifle_jug1_hit"] / float(C.FPS), 0.35, vel=92)
    m.cc_ramp(STR, 11, 7.10, t_sil0 - 0.08, 76, 110, 12)

    # Post-silence explosive burst & Beat 2/3 hydrodynamic comparison (9.70s..24.20s)
    post_chords = (
        (t_res, 3.20, 40, (52, 59, 64, 67)),     # Em slam on "It doesn't."
        (13.00, 3.45, 36, (48, 55, 60, 64)),     # Cmaj7 (800x denser hydrodynamic drag)
        (t_shat, 2.65, 45, (52, 57, 60, 64)),    # Am7 (5.56 shatters inside Jug #2-#3)
        (t_pay, 4.80, 40, (52, 59, 66, 71)),     # Em9 wide sunlit 6-jug payoff resolution!
    )
    for t0, dur, bass_n, st_c in post_chords:
        d = min(dur, max(0.2, C.DURATION_S - t0 - 0.35))
        m.note(BAS, bass_n, t0, d, vel=94)
        m.note(CEL, bass_n + 12, t0, d, vel=82)
        m.chord(STR, st_c, t0, d, vel=76)

    m.note(TMP, 40, t_res, 0.45, vel=98)
    m.note(TMP, 45, t_shat, 0.42, vel=96)
    m.note(TMP, 40, t_pay, 0.55, vel=98)
    m.note(DRM, 49, t_res, 0.85, vel=72)   # Accent cymbal shimmer on twist reveal
    m.note(DRM, 49, t_pay, 1.10, vel=68)   # Open sunlit payoff crash

    tp2, j = t_res + 0.04, 0
    while tp2 < C.DURATION_S - 0.55:
        step = 0.19 if tp2 < t_pay else 0.22
        shift = 0 if tp2 < 13.00 else (-4 if tp2 < t_shat else (-7 if tp2 < t_pay else 0))
        m.note(GTR, gtr_em[j % len(gtr_em)] + shift, tp2, step * 0.90, vel=86 if (j % 4 == 0) else 66)
        if j % 2 == 0:
            m.note(NYL, nyl_em[j % len(nyl_em)] + shift, tp2, step * 1.25, vel=70)
            m.note(DRM, 70, tp2, 0.06, vel=52)  # Crisp desert shaker
        if j % 4 == 0:
            m.note(DRM, 36, tp2, 0.10, vel=80)
        if j % 4 == 2:
            m.note(DRM, 37, tp2, 0.08, vel=66)
        tp2 += step
        j += 1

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
    n_fi, n_fo = int(round(0.04 * SR)), int(round(0.35 * SR))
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
        _render_fluidsynth_ogg(_compose_range_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    b_hp, a_hp = butter(2, 34.0 / (SR * 0.5), btype="high")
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
    print(f"[gen_bgm] FluidSynth AcousticGtr/Strings/Perc -> {BGM_WAV.name} (sil={(s1 - s0) / SR * 1000:.0f}ms, pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
