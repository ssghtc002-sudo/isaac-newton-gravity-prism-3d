"""gen_bgm.py — V19 Gunsmith Chamber-Orchestra Score (D Minor -> D Major, FluidR3_GM + Hall IR, <= 325 lines)."""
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

import bullet_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_bullet_works.ogg"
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
            (4, bytes([0xB0 | ch, 91, 44])),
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


def _compose_bullet_orchestra_midi() -> bytes:
    """26.0s Gunsmith Chamber-Orchestra Score (D minor horological tension -> explosive D major exit)."""
    m = _MidiScore()
    CB, CE, PZ, TR, VN, ST, HN, BR, CH, TM, TK, MA = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 76, 96), (CE, 42, 74, 74, 94), (PZ, 45, 48, 72, 92), (TR, 44, 40, 64, 82),
        (VN, 40, 32, 68, 88), (ST, 48, 64, 66, 86), (HN, 60, 44, 74, 90), (BR, 61, 82, 72, 86),
        (CH, 52, 64, 62, 76), (TM, 47, 54, 84, 112), (TK, 116, 72, 78, 106), (MA, 12, 86, 62, 84),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_pin = C.EV["pin_strike"] / C.FPS
    t_spark = C.EV["primer_spark"] / C.FPS
    t_jet = C.EV["flash_jet"] / C.FPS
    t_pow = C.EV["powder_ignite"] / C.FPS
    t_seal = C.EV["seal_lock"] / C.FPS
    t_shov = C.EV["bullet_shove"] / C.FPS
    t_bite = C.EV["rifling_bite"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS

    # ── BEAT 1 (0.00..7.73s): Precision Gunsmith Macro (D minor pizzicato + marimba clockwork + brooding horn) ──
    m.cc_ramp(ST, 11, 0.0, t_spark, 68, 98, 12)
    m.cc_ramp(HN, 11, t_pin, t_spark, 76, 104, 10)
    for t0, dur, bn, st_c in (
        (0.0, 3.80, 38, (50, 57, 62, 65)),        # Dm
        (3.82, 2.90, 34, (46, 53, 58, 62)),       # Bbmaj7 tension
        (6.74, 0.98, 33, (45, 52, 57, 61)),       # A7 dominant spark cliff
    ):
        m.note(CB, bn, t0, dur, vel=98)
        m.chord(ST, st_c, t0, dur, vel=80)
    # Taut horological pizzicato + marimba pulse leading straight into primer anvil spark
    piz_pat = (50, 57, 62, 57, 53, 57, 60, 57)
    tp, k = 0.06, 0
    while tp < t_spark - 0.06:
        step = 0.25 if tp < 3.80 else 0.185
        m.note(PZ, piz_pat[k % len(piz_pat)], tp, step * 0.72, vel=90 if (k % 4) == 0 else 76)
        if k % 2 == 0:
            m.note(MA, piz_pat[k % len(piz_pat)] + 12, tp, 0.12, vel=72 if (k % 4) == 0 else 58)
        tp += step
        k += 1
    for th, ph, dh, vh in ((t_pin, 62, 1.45, 92), (2.60, 65, 1.15, 96), (3.85, 69, 1.40, 100), (5.35, 67, 1.35, 102)):
        m.note(HN, ph, th, dh, vel=vh)
    m.note(TM, 38, t_pin, 0.80, vel=106)
    m.note(TM, 45, t_spark, 0.75, vel=116)
    m.note(TK, 40, t_spark, 0.55, vel=112)

    # ── BEAT 2 (7.75..14.60s): Flash-Hole Flame & Smokeless Powder Combustion (Driving Cello + Tremolo) ──
    for ch, v0, v1 in ((TR, 76, 108), (CE, 88, 110), (HN, 86, 110), (ST, 84, 108)):
        m.cc_ramp(ch, 11, t_jet, t_seal, v0, v1, 14)
    for t0, t1, bn, st_c in (
        (t_jet, 10.05, 38, (50, 57, 62, 65)),     # Dm ignition
        (10.06, 12.40, 36, (48, 55, 60, 67)),     # C5 surge
        (12.42, 14.58, 34, (46, 53, 58, 65)),     # Bb5 brass expansion
    ):
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=106)
        m.chord(ST, st_c, t0, dur, vel=92)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=90)
        tc, j = t0, 0
        while tc < t1 - 0.04:
            p = bn + (0 if j % 4 in (0, 2) else (7 if j % 4 == 1 else 12))
            m.note(CE, p, tc, 0.145, vel=94 + (8 if j % 4 == 0 else 0))
            tc += 0.165
            j += 1
    m.note(TM, 38, t_pow, 0.90, vel=114)
    m.note(TK, 38, t_pow, 0.65, vel=110)
    for th, ph, dh, vh in ((t_jet, 62, 1.10, 98), (9.40, 65, 1.25, 102), (11.10, 67, 1.20, 106), (12.60, 69, 1.80, 110)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 3 (14.62..21.90s): 35,000 PSI Obturation Seal & Bullet Shove (Full Low Brass + Taiko Pulse) ──
    for ch, v0, v1 in ((BR, 78, 114), (VN, 82, 116), (TR, 96, 118), (HN, 96, 116)):
        m.cc_ramp(ch, 11, t_seal, t_bite, v0, v1, 14)
    for t0, t1, bn, br_c, st_c in (
        (14.62, 17.80, 38, (38, 45, 50, 57), (50, 57, 62, 65)),      # Dm 35,000 PSI lock
        (17.82, 20.10, 35, (35, 42, 47, 54), (47, 54, 59, 66)),      # Bdim/half-step drive
        (20.12, 21.90, 33, (33, 40, 45, 52), (45, 52, 57, 64)),      # A5 pressure shove
    ):
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(BR, br_c, t0, dur, vel=102)
        m.chord(ST, st_c, t0, dur, vel=98)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=100)
        tc, j = t0, 0
        while tc < t1 - 0.04:
            m.note(CE, bn + (0 if j % 3 == 0 else (7 if j % 3 == 1 else 12)), tc, 0.115, vel=104)
            if j % 2 == 0:
                m.note(TK, 38 if (j % 4 == 0) else 42, tc, 0.18, vel=102 if (j % 4 == 0) else 86)
            tc += 0.135
            j += 1
    m.note(TM, 38, t_seal, 0.90, vel=118)
    m.note(TM, 33, t_shov, 0.90, vel=118)
    for th, ph, dh, vh in ((t_seal, 69, 1.45, 110), (17.00, 70, 1.40, 112), (t_shov, 72, 1.25, 114), (20.60, 73, 1.25, 118)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 4A (21.92..24.44s): 80,000 RPM Helical Rifling Spiral Climb -> Hard Cut into 300ms Silence ──
    for ch, v0, v1 in ((VN, 98, 124), (BR, 104, 122), (TR, 106, 122), (HN, 104, 122)):
        m.cc_ramp(ch, 11, 21.92, t_sil0 - 0.03, v0, v1, 10)
    m.note(CB, 33, 21.92, (t_sil0 - 0.03) - 21.92, vel=118)
    m.chord(BR, (33, 40, 45, 52, 57), 21.92, (t_sil0 - 0.03) - 21.92, vel=114)
    m.chord(TR, (57, 64, 69, 73), 21.92, (t_sil0 - 0.03) - 21.92, vel=114)
    arp_pat = (62, 65, 69, 72, 74, 77, 81, 85)
    ta, ai = 21.94, 0
    while ta < t_sil0 - 0.04:
        u = (ta - 21.94) / max(0.1, (t_sil0 - 0.04) - 21.94)
        dt = 0.135 * (0.50 ** u)
        m.note(VN, arp_pat[ai % len(arp_pat)], ta, dt * 0.88, vel=min(122, int(92 + 30 * u)))
        ta += dt
        ai += 1
    tr_t = 22.90
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 22.90) / max(0.1, (t_sil0 - 0.04) - 22.90)
        vr = int(76 + 48 * (u ** 1.15))
        m.note(TM, 33 if int(u * 16) % 2 == 0 else 40, tr_t, 0.11, vel=vr)
        m.note(TK, 38, tr_t, 0.12, vel=min(122, vr + 2))
        tr_t += 0.16 * (0.36 ** u)

    # ── BEAT 4B (24.767..25.92s): Radiant D-Major Full-Orchestra Muzzle Climax & Outro Decay ──
    rem = max(0.4, (C.DURATION_S - 0.12) - t_res)
    m.note(CB, 38, t_res, rem, vel=118)
    m.chord(BR, (38, 45, 50, 54, 57), t_res, rem, vel=116)
    m.chord(ST, (50, 57, 62, 66, 69, 74), t_res, rem, vel=114)
    m.chord(CH, (62, 66, 69, 74), t_res, rem, vel=106)
    m.note(HN, 62, t_res, rem, vel=118)
    m.note(VN, 74, t_res, rem, vel=116)
    m.note(TM, 38, t_res, 0.90, vel=124)
    m.note(TK, 38, t_res, 0.72, vel=122)
    for ch in (BR, ST, CH, HN, VN, CB):
        m.cc_ramp(ch, 11, t_res + 0.35, C.DURATION_S - 0.10, 116, 14, 10)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo symphony-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202602)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.2, 0.42, 0.18), (18.0, 0.17, 0.39), (25.4, 0.34, 0.22), (33.1, 0.20, 0.33),
        (41.2, 0.27, 0.19), (50.0, 0.18, 0.25), (59.5, 0.20, 0.14), (69.0, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.35
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.35
    b_lp, a_lp = butter(2, 4300.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.75) * np.clip((t_ir - 0.022) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache bgm_how_bullet_works.ogg; fallback to cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_bullet_orchestra_midi())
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.26)
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle warm 36.708 Hz D1 orchestral sub-foundation swelling through Beats 2-4
    sub_env = 0.18 + 0.44 * np.clip((t - 7.8) / 10.0, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 0.8, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.2 dB around 1.2..3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (1468..1486) with smooth 14ms cosine tapers outside [s0:s1]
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
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM V19] FluidR3_GM Gunsmith Orchestra (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence pk={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
