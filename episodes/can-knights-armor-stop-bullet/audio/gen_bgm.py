"""gen_bgm.py — FluidSynth Medieval Brass, Bowed Low Cello & War Timpani BGM (C Minor, <= 240 lines)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import armor_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_can_knights_armor_stop_bullet.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 56])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 88) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 82) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 12) -> None:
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


def _compose_medieval_midi() -> bytes:
    """19.0s Medieval Dark Brass, Bowed Low Cello & War Timpani Score (C Minor)."""
    m = _MidiScore()
    # 0=Contrabass(43), 1=Cello(42), 2=French Horn(60), 3=Brass Section(61),
    # 4=Strings(48), 5=Tuba/Low Brass(58), 6=War Timpani(47), 7=Taiko War Drum(116), 8=Tubular Bells(14)
    CB, CE, HN, BR, ST, TB, TM, TK, BL = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 54, 82, 98), (CE, 42, 74, 86, 102), (HN, 60, 44, 84, 100),
        (BR, 61, 66, 78, 94), (ST, 48, 60, 68, 86), (TB, 58, 52, 80, 96),
        (TM, 47, 50, 94, 114), (TK, 116, 62, 92, 112), (BL, 14, 28, 62, 86),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_imp = C.EV["bullet_plate_impact"] / C.FPS   # 3.20s
    t_shk = C.EV["shockwave_start"] / C.FPS       # 5.30s
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS    # 13.70s
    t_res = C.EV["bgm_resume"] / C.FPS            # 14.00s
    t_crk = C.EV["rib_crack_snap"] / C.FPS        # 15.77s

    # ── BEAT 1 (0.00..13.65s): Medieval Brass Stature + Bowed Low Cello Ostinato + War Timpani ──
    m.cc_ramp(CE, 11, 0.0, 13.5, 84, 108, 16)
    m.cc_ramp(HN, 11, 0.0, 13.5, 76, 104, 14)
    for t0, dur, bn, st_c, hn_p in (
        (0.00, 3.15, 36, (48, 55, 60, 63), 55),    # Cm dark forge opening
        (3.20, 3.40, 32, (44, 51, 56, 60), 60),    # Abmaj7 armor impact stature
        (6.65, 3.20, 34, (46, 53, 58, 62), 58),    # Bb medieval pride
        (9.90, 3.70, 36, (48, 55, 60, 63), 55),    # Cm false safety cadence
    ):
        m.note(CB, bn, t0, dur, vel=98)
        m.note(TB, bn, t0, dur, vel=86)
        m.chord(ST, st_c, t0, dur, vel=74)
        m.note(HN, hn_p, t0 + 0.06, dur - 0.12, vel=88)

    # Driving bowed low cello 8th-note medieval ostinato (C2-G2-Eb2-G2 pattern)
    ost = (48, 55, 51, 55, 48, 55, 53, 51)
    t_cur = 0.04
    idx = 0
    while t_cur < t_sil0 - 0.16:
        vel = 96 if (idx % 4 == 0) else 78
        m.note(CE, ost[idx % len(ost)], t_cur, 0.24, vel=vel)
        if idx % 4 == 0:
            m.note(TM, 36 if (idx % 8 == 0) else 43, t_cur, 0.42, vel=94)
        if idx % 8 == 0:
            m.note(TK, 40, t_cur, 0.35, vel=90)
        t_cur += 0.28
        idx += 1

    # Impact & shockwave brass swells
    m.chord(BR, (48, 55, 60), t_imp, 1.35, vel=106)
    m.note(TM, 36, t_imp, 0.75, vel=116)
    m.note(BL, 60, t_imp, 1.80, vel=84)
    m.chord(HN, (55, 62, 67), t_shk, 1.60, vel=94)

    # ── BEAT 2B & 3 (14.00..18.90s): Post-Silence Dark Brass Slam -> Sledgehammer Trauma Finale ──
    m.cc_ramp(BR, 11, t_res, 18.8, 118, 86, 12)
    m.chord(BR, (36, 48, 55, 60), t_res, 1.72, vel=118)
    m.note(CB, 36, t_res, 1.75, vel=114)
    m.note(TB, 36, t_res, 1.75, vel=110)
    m.note(TM, 36, t_res, 0.85, vel=122)
    m.note(TK, 38, t_res, 0.55, vel=118)

    # Massive rib-crack & sledgehammer cadence
    m.chord(BR, (38, 50, 56, 62), t_crk, 1.55, vel=120)   # Ddim7 dark trauma tension
    m.note(TM, 36, t_crk, 0.90, vel=124)
    m.note(TK, 36, t_crk, 0.65, vel=120)
    m.note(BL, 55, t_crk, 2.20, vel=94)

    # Final dark Cm brass + bowed cello resolution (17.30..18.90s)
    m.note(CB, 36, 17.30, 1.60, vel=92)
    m.chord(ST, (48, 55, 60, 63), 17.30, 1.60, vel=76)
    m.note(CE, 48, 17.30, 1.58, vel=88)
    m.note(HN, 55, 17.35, 1.50, vel=80)
    m.note(TM, 36, 17.32, 0.90, vel=96)
    return m.to_bytes()


def _apply_hall_reverb(sig: np.ndarray) -> np.ndarray:
    """Short dark medieval stone-vault impulse response (clean low-end, zero mud)."""
    n_ir = int(0.85 * SR)
    t = np.arange(n_ir, dtype=np.float32) / SR
    rng = np.random.default_rng(3202)
    ir_l = rng.standard_normal(n_ir).astype(np.float32) * np.exp(-t * 5.2)
    ir_r = rng.standard_normal(n_ir).astype(np.float32) * np.exp(-t * 5.4)
    b, a = butter(2, [180.0 / (SR * 0.5), 4200.0 / (SR * 0.5)], btype="band")
    ir_l, ir_r = filtfilt(b, a, ir_l).astype(np.float32), filtfilt(b, a, ir_r).astype(np.float32)
    wet_l = fftconvolve(sig[:, 0], ir_l, mode="full")[: sig.shape[0]]
    wet_r = fftconvolve(sig[:, 1], ir_r, mode="full")[: sig.shape[0]]
    wet = np.stack([wet_l, wet_r], axis=1)
    wp = float(np.max(np.abs(wet))) or 1.0
    return sig * 0.84 + wet * (0.18 / wp) * (float(np.max(np.abs(sig))) or 1.0)


def _render_fluidsynth_ogg() -> Path:
    if not SF2_PATH.is_file():
        raise FileNotFoundError(f"Missing FluidSynth SoundFont: {SF2_PATH}")
    if shutil.which("fluidsynth") is None:
        raise RuntimeError("fluidsynth binary not found on PATH")
    CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_wav = Path(td) / "score.mid", Path(td) / "raw.wav"
        mid_p.write_bytes(_compose_medieval_midi())
        subprocess.run(
            ["fluidsynth", "-ni", "-F", str(raw_wav), "-r", str(SR), "-g", "0.75", str(SF2_PATH), str(mid_p)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_wav), "-c:a", "libvorbis", "-q:a", "6", str(CACHE_OGG), "-loglevel", "error"],
            check=True,
        )
    return CACHE_OGG


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg()
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = BGM_WAV.with_suffix(".tmp.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
        check=True,
    )
    with wave.open(str(tmp_wav), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0
    tmp_wav.unlink(missing_ok=True)

    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)
    n_copy = min(n_tot, raw.shape[0])
    buf[:n_copy] = raw[:n_copy]
    buf = _apply_hall_reverb(buf)

    # Gentle high-pass + smooth fade-in/out
    b_hp, a_hp = butter(2, 34.0 / (SR * 0.5), btype="high")
    buf[:, 0] = filtfilt(b_hp, a_hp, buf[:, 0]).astype(np.float32)
    buf[:, 1] = filtfilt(b_hp, a_hp, buf[:, 1]).astype(np.float32)
    n_fi, n_fo = int(0.06 * SR), int(0.35 * SR)
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]

    # ENFORCE EXACT 300ms DIGITAL SILENCE (peak = 0.00000) across EV["bgm_silence_start"]..EV["bgm_resume"]
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade_n = int(0.015 * SR)
    if s0 > fade_n:
        buf[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    buf[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        buf[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    pk = float(np.max(np.abs(buf))) or 1.0
    buf = (buf * (0.86 / pk)).astype(np.float32)
    sil_pk = float(np.max(np.abs(buf[s0:s1])))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[BGM] Rendered FluidSynth {BGM_WAV.name} + {CACHE_OGG.name} (silence_peak={sil_pk:.6f}, {(s1 - s0) * 1000 / SR:.0f}ms)", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
