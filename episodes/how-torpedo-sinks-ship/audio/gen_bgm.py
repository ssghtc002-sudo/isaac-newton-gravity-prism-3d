"""gen_bgm.py — Real FluidSynth Deep Naval Brass & Submarine Tension Score (<= 335 lines)."""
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

import torpedo_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_torpedo_sinks_ship.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 74, expr: int = 96) -> None:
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

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 84) -> None:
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


def _compose_naval_submarine_midi() -> bytes:
    """32.0s C-minor / Phrygian Deep Naval Brass, Low Cello & Contrabass Submarine Tension Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TB, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 82, 102),  # Contrabass abyssal pedal
        (CE, 42, 74, 80, 98),   # Low Cello submarine ostinato
        (TR, 44, 42, 62, 84),   # Tremolo strings sonar tension
        (ST, 48, 66, 66, 86),   # Dark string ensemble
        (HN, 60, 44, 80, 96),   # Deep French horns
        (TB, 58, 60, 78, 96),   # Tuba naval hull anchor
        (BR, 61, 80, 74, 92),   # Low naval brass section
        (TM, 47, 48, 88, 116),  # Deep Timpani
        (TK, 116, 76, 84, 112), # Subsea Taiko hits
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_dive, t_mag = ev_s("torpedo_dive"), ev_s("magnetic_flux_lock")
    t_det, t_heave = ev_s("warhead_detonate"), ev_s("bubble_heave_peak")
    t_crush = ev_s("hydrostatic_crush")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_whip, t_snap, t_plunge = ev_s("hull_whip_impact"), ev_s("keel_snap"), ev_s("ocean_plunge")

    # ── BEAT 1 (0.00–11.00s): Subsea Stalking & Magnetic Fuse Lock — C1 Pedal, Stealth Cello & Dark Horns ──
    m.cc_ramp(TR, 11, 0.0, 10.95, 52, 98, 16)
    m.cc_ramp(HN, 11, 0.3, 10.95, 64, 106, 16)
    for t0, t1, bn, hn_p in (
        (0.00, 3.60, 36, 48),   # Cm deep stalking
        (3.60, 6.60, 32, 51),   # Ab diving beneath hull
        (6.60, 11.00, 37, 55),  # Db Phrygian magnetic lock tension
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=98)
        m.note(TB, bn, t0, dur, vel=92)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=80)
        m.note(HN, hn_p, t0 + 0.35, dur - 0.40, vel=92)
    b1_pat = (36, 43, 44, 43, 39, 41, 37, 43)
    tc, k = 0.25, 0
    while tc < 10.90:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.22, vel=96 if k % 4 == 0 else 76)
        tc += 0.25
        k += 1
    for ti, pt, vi in ((0.40, 36, 92), (t_dive, 32, 106), (t_mag, 37, 112), (9.60, 43, 108)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 36, ti, 0.60, vel=vi - 4)
    m.chord(BR, (37, 43, 48), t_mag, 1.85, vel=96)

    # ── BEAT 2 (11.00–18.20s): Open-Water Detonation & 23m Gas Bubble Heave — Swelling Naval Brass ──
    m.cc_ramp(BR, 11, 11.00, 18.10, 88, 118, 14)
    m.cc_ramp(ST, 11, 11.00, 18.10, 84, 112, 14)
    for t0, t1, bn, br_c, hn_p in (
        (11.00, 14.40, 36, (36, 43, 48, 51), 55),  # Cm warhead detonation surge
        (14.40, 18.20, 32, (32, 39, 44, 51), 56),  # Abmaj colossal gas bubble heave
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=114)
        m.note(TB, bn, t0, dur, vel=110)
        m.chord(BR, br_c, t0, dur, vel=108)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, dur, vel=102)
        m.note(HN, hn_p, t0, dur, vel=110)
    tc2, q = 11.00, 0
    while tc2 < 18.12:
        root = 36 if tc2 < 14.40 else 32
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.15, vel=106 if q % 4 == 0 else 86)
        tc2 += 0.1667
        q += 1
    for ti, pt, vi in ((t_det, 36, 124), (14.40, 32, 116), (t_heave, 39, 122)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, 36, ti, 0.70, vel=vi)

    # ── BEAT 3A (18.20–22.20s): Crushing Hydrostatic Implosion Crescendo -> Exact 300ms Void Silence ──
    m.cc_ramp(TR, 11, 18.20, t_sil0 - 0.04, 92, 125, 14)
    m.cc_ramp(BR, 11, 18.20, t_sil0 - 0.04, 90, 124, 14)
    for t0, t1, bn, br_c in (
        (18.20, 20.20, 34, (34, 41, 46, 53)),          # Bbm hydrostatic squeeze
        (20.20, t_sil0 - 0.04, 31, (31, 38, 43, 49)),  # G7b5 vacuum-collapse suspension
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=116)
        m.note(TB, bn, t0, dur, vel=112)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=108)
        m.chord(BR, br_c, t0, dur, vel=112)
    tc3a, r0 = 18.20, 0
    while tc3a < t_sil0 - 0.06:
        root = 34 if tc3a < 20.20 else 31
        m.note(CE, root + (0, 7, 12, 7)[r0 % 4], tc3a, 0.10, vel=min(122, 92 + int((tc3a - 18.2) * 7.5)))
        tc3a += 0.125
        r0 += 1
    m.note(TM, 34, t_crush, 0.80, vel=116)
    tr_t = 19.80
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 19.80) / max(0.1, t_sil0 - 19.84)
        vr = int(70 + 55 * (u ** 1.15))
        m.note(TM, 36 if int(u * 18) % 2 == 0 else 43, tr_t, 0.12, vel=vr)
        if u > 0.25:
            m.note(TK, 36, tr_t, 0.14, vel=min(125, vr + 2))
        tr_t += 0.22 * (0.34 ** u)

    # ── BEAT 3B + BEAT 4 (22.50–31.88s): CLIMAX Water-Hammer Jet, Spine Snap & Abyssal V-Sink Resolve ──
    m.cc_ramp(BR, 11, t_sil1, 29.80, 122, 114, 14)
    m.cc_ramp(HN, 11, t_sil1, 29.80, 124, 116, 14)
    m.cc_ramp(ST, 11, t_sil1, 29.80, 114, 108, 14)
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, 25.90, 36, (36, 43, 48, 55, 60), 60),  # Thunderous C5 water-hammer jet & hull whip
        (25.90, 29.85, 32, (32, 39, 44, 51, 56), 56),   # Monumental Ab/Cm steel spine snaps in half!
        (29.85, 31.82, 36, (36, 43, 48, 51), 48),       # Deep solemn C-minor ocean swallows the rest
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=122)
        m.note(TB, bn, t0, dur, vel=118)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=120)
    tc4, s = t_sil1, 0
    while tc4 < 31.20:
        root = 36 if tc4 < 25.90 else (32 if tc4 < 29.85 else 36)
        step = 0.1667 if tc4 < 29.85 else 0.25
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, step * 0.84, vel=114 if s % 4 == 0 else 90)
        tc4 += step
        s += 1
    for ti, pt, pk, vi in (
        (t_sil1, 36, 36, 126), (t_whip, 43, 38, 120),
        (26.10, 32, 36, 118), (t_snap, 36, 36, 126), (t_plunge, 36, 38, 114),
    ):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.70, vel=vi)
    for ch in (BR, HN, ST, CB, TB, CE):
        m.cc_ramp(ch, 11, 30.20, C.DURATION_S - 0.10, 110, 12, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.30) -> np.ndarray:
    """Deep maritime concert-hall IR convolution (spacious early reflections + dark diffused tail)."""
    rng = np.random.default_rng(202608)
    ir_n = int(1.90 * SR)
    t_ir = np.linspace(0.0, 1.90, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (12.5, 0.44, 0.18), (20.1, 0.16, 0.40), (28.4, 0.34, 0.22), (37.2, 0.20, 0.34),
        (46.8, 0.28, 0.18), (57.5, 0.18, 0.26), (68.9, 0.21, 0.14), (81.4, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3400.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 75.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.35) * np.clip((t_ir - 0.022) / 0.038, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "torpedo.mid", Path(td) / "torpedo.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_naval_submarine_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(SR)
                wf.writeframes(np.clip(out * 32767.0, -32768, 32767).astype(np.int16).tobytes())
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"],
                check=True,
            )
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(dec_p), "rb") as wf:
            raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
    out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
    return out


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    t = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / float(C.FPS), C.EV["bgm_resume"] / float(C.FPS)

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.30)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Deep 32.70 Hz C1 abyssal sub-foundation under blast, water-hammer & keel snap
    sub_env = 0.20 + 0.42 * np.clip((t - 11.0) / 7.0, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 1.8, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across bgm_silence_start..bgm_resume)
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.55 * SR) :] *= np.linspace(1.0, 0.0, int(0.55 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Naval Brass & Submarine Tension Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
