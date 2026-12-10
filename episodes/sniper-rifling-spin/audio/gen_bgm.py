"""gen_bgm.py — V19 Soaring Alpine Tension Orchestral Score (FluidR3_GM + Hall IR, <= 290 lines)."""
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

import sniper_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sniper.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 68, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 46])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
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


def _compose_alpine_sniper_midi() -> bytes:
    """16.0s Soaring Alpine Tension Score (E minor -> heroic E major / Lydian flight)."""
    m = _MidiScore()
    CB, CE, TR, VN, ST, HN, BR, CH, TM, TK, SB = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 76, 98), (CE, 42, 76, 74, 94), (TR, 44, 42, 66, 82), (VN, 40, 34, 68, 88),
        (ST, 48, 64, 68, 86), (HN, 60, 44, 74, 90), (BR, 61, 82, 70, 84), (CH, 52, 64, 60, 74),
        (TM, 47, 52, 84, 112), (TK, 116, 72, 78, 106), (SB, 39, 64, 52, 78),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_fire, t_bite = C.EV["shot_fire"] / C.FPS, C.EV["rifling_bite"] / C.FPS
    t_peak, t_sil0 = C.EV["spin_peak"] / C.FPS, C.EV["bgm_silence_start"] / C.FPS
    t_res, t_cru = C.EV["bgm_resume"] / C.FPS, C.EV["flight_cruise"] / C.FPS

    # ── BEAT 1 (0.00..3.91s): High-Altitude Ridge Tension (E2 Pedal + Cello Pulse + French Horn Call) ──
    m.cc_ramp(ST, 11, 0.0, 2.2, 74, 98, 8)
    m.cc_ramp(TR, 11, t_fire, t_bite, 66, 92, 10)
    m.cc_ramp(HN, 11, t_fire, t_bite, 82, 102, 10)
    m.note(CB, 40, 0.0, 1.96, vel=102)               # E2
    m.note(CB, 36, 1.98, 1.90, vel=104)              # C2
    m.chord(ST, (52, 59, 64, 67), 0.0, 1.96, vel=82) # Em
    m.chord(ST, (48, 55, 60, 67), 1.98, 1.90, vel=86)# Cmaj7/E
    m.chord(TR, (64, 71, 76), t_fire, 3.24, vel=80)  # Icy alpine high tremolo
    for k in range(15):  # Taut 8th-note bowed cello pulse
        tc = 0.15 + k * 0.25
        if tc >= t_bite - 0.06:
            break
        root = 40 if tc < 1.98 else 36
        p = root if (k % 4) in (0, 2) else (root + 7 if (k % 4) == 1 else root + 3)
        m.note(CE, p, tc, 0.21, vel=96 if (k % 4) == 0 else 80)
    # Noble Alpine French Horn opening call (E4 -> B4 -> A4 -> G4)
    for th, ph, dh, vh in ((t_fire, 64, 1.25, 96), (1.92, 71, 0.92, 100), (2.86, 69, 0.50, 96), (3.38, 67, 0.50, 98)):
        m.note(HN, ph, th, dh, vel=vh)
    m.note(TM, 40, t_fire, 0.90, vel=112)
    m.note(TK, 40, t_fire, 0.65, vel=110)

    # ── BEAT 2 & 3 (3.92..11.04s): Crystal-Sapphire Rifling Spin-Up (Accelerating Ostinato + Tremolo + Timpani Roll) ──
    for ch, v0, v1 in ((TR, 84, 120), (VN, 84, 122), (HN, 90, 118), (BR, 62, 116), (ST, 86, 118)):
        m.cc_ramp(ch, 11, t_bite, t_sil0 - 0.03, v0, v1, 16)
    harm_spans = (
        (t_bite, 6.20, 40, (52, 59, 64, 67)),         # Em
        (6.20, t_peak, 38, (50, 57, 62, 69)),         # D5/A tension
        (t_peak, t_sil0 - 0.03, 35, (47, 54, 59, 66)),# B5 dominant cliffhanger
    )
    for t0, t1, bn, st_c in harm_spans:
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=108 if t0 < t_peak else 116)
        m.note(SB, bn, t0, dur, vel=82 if t0 < t_peak else 94)
        m.chord(ST, st_c, t0, dur, vel=94 if t0 < t_peak else 108)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=94 if t0 < t_peak else 112)
        step = 0.18 if t0 < 6.20 else (0.14 if t0 < t_peak else 0.105)
        tc, k = t0, 0
        while tc < t1 - 0.04:
            p = bn + (0 if k % 3 == 0 else (7 if k % 3 == 1 else 12))
            m.note(CE, p, tc, step * 0.86, vel=min(116, 90 + int((tc - t_bite) * 3.4)))
            tc += step; k += 1

    # Spiral ascending violin arpeggios locked to rifling spin acceleration (4.20..11.02s)
    arp_pat = (64, 67, 71, 74, 76, 79, 83, 86)
    ta, ai = 4.20, 0
    while ta < t_sil0 - 0.05:
        u = (ta - 4.20) / max(0.1, (t_sil0 - 0.05) - 4.20)
        dt = 0.165 * (0.55 ** u)
        pn = arp_pat[ai % len(arp_pat)] + (12 if (u > 0.72 and arp_pat[ai % len(arp_pat)] < 76) else 0)
        m.note(VN, pn, ta, dt * 0.90, vel=min(120, int(86 + 32 * u)))
        ta += dt; ai += 1

    # Heroic rising French Horn melody & Brass climb into muzzle cliff
    for th, ph, dh, vh in (
        (t_bite, 64, 1.10, 102), (5.05, 66, 1.10, 106), (6.20, 69, 1.20, 108),
        (7.42, 71, 1.20, 112), (t_peak, 74, 1.15, 116), (9.84, 75, 1.16, 120),
    ):
        m.note(HN, ph, th, dh, vel=vh)
    m.chord(BR, (38, 45, 50, 57), 6.20, t_peak - 6.23, vel=94)
    m.chord(BR, (35, 42, 47, 54, 59), t_peak, (t_sil0 - 0.03) - t_peak, vel=112)
    m.note(TM, 40, t_bite, 0.85, vel=114); m.note(TK, 42, t_bite, 0.60, vel=112)
    m.note(TM, 38, t_peak, 0.90, vel=118); m.note(TK, 40, t_peak, 0.65, vel=118)

    # Accelerating Timpani + Taiko crescendo roll cutting sharp into 11.067s silence!
    tr_t = 9.45
    while tr_t < t_sil0 - 0.045:
        u = (tr_t - 9.45) / max(0.1, (t_sil0 - 0.045) - 9.45)
        vr = int(68 + 54 * (u ** 1.2))
        m.note(TM, 35 if int(u * 18) % 2 == 0 else 42, tr_t, 0.12, vel=vr)
        if u > 0.30:
            m.note(TK, 40, tr_t, 0.14, vel=min(122, vr + 2))
        tr_t += 0.19 * (0.34 ** u)

    # ── BEAT 4 (11.40..15.85s): Soaring Luminous E-Major Alpine Flight Climax ──
    for ch, v0, v1 in ((BR, 98, 118), (HN, 102, 120), (ST, 96, 118), (CH, 82, 110), (VN, 94, 116)):
        m.cc_ramp(ch, 11, t_res, t_cru + 0.8, v0, v1, 10)
    # Triumph E-major -> A/E -> Badd4 -> radiant E-major resolution
    for t0, dur, bn, br_c, st_c, ch_c in (
        (t_res, 1.56, 40, (40, 47, 52, 56, 59), (52, 59, 64, 68, 71, 76), (64, 68, 71, 76)),
        (t_cru, 1.38, 45, (45, 52, 57, 61), (57, 64, 69, 73, 76), (64, 69, 73, 76)),
        (14.40, 1.40, 40, (40, 47, 52, 56, 59), (52, 59, 64, 68, 71, 76), (64, 68, 71, 76, 80)),
    ):
        m.note(CB, bn, t0, dur, vel=112); m.note(SB, bn, t0, dur, vel=94)
        m.chord(BR, br_c, t0, dur, vel=110); m.chord(ST, st_c, t0, dur, vel=108)
        m.chord(CH, ch_c, t0, dur, vel=100); m.chord(CE, (bn + 12, bn + 19), t0, dur, vel=102)
    # Soaring French Horn + High Violin Alpine Hero Anthem (E5 -> F#5 -> G#5 -> B5)
    for th, ph, dh, vh in ((t_res, 76, 0.90, 118), (12.32, 78, 0.66, 116), (t_cru, 80, 1.36, 120), (14.40, 76, 1.36, 114)):
        m.note(HN, ph - 12, th, dh, vel=vh)
        m.note(VN, ph, th, dh, vel=vh - 4)
    for ti, pt, pk, vh in ((t_res, 40, 38, 122), (12.20, 47, 42, 102), (t_cru, 45, 40, 116), (14.40, 40, 38, 118)):
        m.note(TM, pt, ti, 0.95, vel=vh); m.note(TK, pk, ti, 0.72, vel=vh)
    for ch in (BR, ST, CH, HN, VN):
        m.cc_ramp(ch, 11, 14.95, 15.85, 112, 18, 10)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo symphony-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202609)
    ir_n = int(1.80 * SR)
    t_ir = np.linspace(0.0, 1.80, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.42, 0.18), (17.2, 0.16, 0.39), (24.1, 0.34, 0.22), (31.4, 0.20, 0.33),
        (39.0, 0.28, 0.19), (47.5, 0.18, 0.26), (56.2, 0.21, 0.14), (65.8, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4400.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.022) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache bgm_sniper.ogg; fallback to cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_alpine_sniper_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.28)
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle warm 41.203 Hz E1 foundation swelling into Beat 3 & 4
    sub_env = 0.22 + 0.45 * np.clip((t - 3.9) / 7.0, 0.0, 1.0) + 0.35 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.2 dB around 1.2..3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 333ms TRUE DIGITAL SILENCE (664..684) with smooth 14ms cosine tapers outside [s0:s1]
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.014 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.12 * SR)] *= np.linspace(0.0, 1.0, int(0.12 * SR), dtype=np.float32)
    mute[-int(0.32 * SR) :] *= np.linspace(1.0, 0.0, int(0.32 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence across EV window
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM V19] FluidR3_GM Alpine Orchestra (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence pk={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
