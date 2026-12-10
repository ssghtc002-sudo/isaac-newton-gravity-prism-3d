"""gen_bgm.py — Real FluidSynth E-Minor High-RPM Mechanical Thriller Orchestral Score (<= 315 lines)."""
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

import glockswitch_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_glockswitch.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 44])),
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


def _compose_high_rpm_em_midi() -> bytes:
    """16.0s E-minor high-RPM mechanical thriller orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, VN, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 98), (CE, 42, 74, 78, 98), (PZ, 45, 44, 74, 96),
        (TR, 44, 38, 66, 84), (VN, 48, 68, 62, 82), (HN, 60, 48, 74, 88),
        (BR, 61, 80, 70, 86), (TM, 47, 52, 84, 112), (TK, 116, 72, 84, 112),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_semi, t_catch = ev_s("semi_shot_fire"), ev_s("semi_sear_catch")
    t_sw = ev_s("switch_click_on")
    t_a1, t_trip = ev_s("auto_shot_1"), ev_s("auto_sear_trip")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_b1, t_b2, t_b3, t_b4 = ev_s("burst_1"), ev_s("burst_2"), ev_s("burst_3"), ev_s("burst_4")

    # ── BEAT 1 (0.00–4.00s): Controlled E-Minor Precision Pulse (Semi-Auto Single-Shot Lock) ──
    m.cc_ramp(TR, 11, 0.0, 3.95, 58, 86, 10)
    m.cc_ramp(HN, 11, 0.4, 3.95, 68, 90, 10)
    m.note(CB, 40, 0.0, 2.35, vel=100); m.note(CB, 35, 2.36, 1.60, vel=104)  # E2 -> B1
    m.chord(TR, (52, 59, 64), 0.30, 3.65, vel=78)
    m.chord(VN, (52, 59, 67), 0.30, 3.65, vel=72)
    m.note(HN, 59, 0.65, 1.65, vel=84); m.note(HN, 57, 2.36, 1.55, vel=90)
    b1_ce = (40, 47, 48, 47, 45, 43, 42, 47)
    tc, k = 0.25, 0
    while tc < 3.92:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.16, vel=98 if k % 4 == 0 else (82 if k % 2 == 0 else 72))
        m.note(PZ, (64, 71, 67, 71)[k % 4], tc, 0.09, vel=86 if k % 2 == 0 else 68)
        tc += 0.25; k += 1
    m.note(BR, 40, t_semi, 0.55, vel=96)
    m.note(TM, 40, t_semi, 0.70, vel=110); m.note(TK, 40, t_semi, 0.45, vel=106)
    m.note(TM, 35, t_catch, 0.50, vel=94); m.note(TK, 43, t_catch, 0.35, vel=96)

    # ── BEAT 2 (4.00–8.00s): CNC Switch Install Tension Climb (C -> B -> Em Clockwork) ──
    m.cc_ramp(TR, 11, 4.00, 7.95, 84, 108, 12)
    m.cc_ramp(HN, 11, 4.00, 7.95, 86, 110, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (4.00, t_sw, 36, (48, 55, 60, 67), 60),    # Cmaj7 dark mechanical suspense
        (t_sw, 8.00, 35, (47, 54, 59, 66), 59),    # B dominant tension after switch click ON
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=106)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=92)
        m.chord(VN, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=84)
        m.note(HN, hn_n, t0, t1 - t0 - 0.05, vel=100)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.04:
            p_ce = bn + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 12))
            m.note(CE, p_ce, t_ce, 0.125, vel=104 if j % 4 == 0 else 82)
            m.note(PZ, bn + 24 + (0, 7, 12, 7)[j % 4], t_ce, 0.075, vel=92 if j % 2 == 0 else 74)
            t_ce += 0.1667; j += 1
    m.chord(BR, (35, 42, 47), t_sw, 1.35, vel=106)
    m.note(TM, 36, 4.02, 0.65, vel=104); m.note(TK, 40, 4.02, 0.45, vel=102)
    m.note(TM, 35, t_sw, 0.75, vel=118); m.note(TK, 38, t_sw, 0.55, vel=120)

    # ── BEAT 3 (8.00–12.25s): Auto-Sear Trip Escalation + High-RPM 16th Sprint into Silence ──
    m.cc_ramp(TR, 11, 8.00, t_sil0 - 0.03, 100, 124, 14)
    m.cc_ramp(BR, 11, 8.00, t_sil0 - 0.03, 88, 120, 14)
    m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.03, 96, 122, 14)
    m.note(CB, 40, 8.00, t_trip - 8.02, vel=112)
    m.note(CB, 41, t_trip, t_sil0 - t_trip - 0.03, vel=116)  # F2 Phrygian crunch into climax!
    m.chord(TR, (52, 59, 64, 67), 8.00, t_trip - 8.02, vel=104)
    m.chord(TR, (53, 59, 65, 71), t_trip, t_sil0 - t_trip - 0.03, vel=114)
    m.chord(BR, (40, 47, 52), t_a1, 1.25, vel=106)
    m.chord(BR, (41, 47, 53, 59), t_trip, t_sil0 - t_trip - 0.03, vel=116)
    m.note(HN, 64, t_a1, t_trip - t_a1 - 0.04, vel=108)
    m.note(HN, 65, t_trip, t_sil0 - t_trip - 0.03, vel=116)
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.06:
        rt = 40 if tc3 < t_trip else 41
        vel_c = min(120, 92 + int((tc3 - 8.0) * 6.5))
        m.note(CE, rt + (0, 7, 12, 7)[q % 4], tc3, 0.095, vel=vel_c)
        m.note(PZ, rt + 24 + (0, 7, 15, 12)[q % 4], tc3, 0.06, vel=min(116, vel_c - 4))
        tc3 += 0.125; q += 1
    m.note(TM, 40, t_a1, 0.70, vel=114); m.note(TK, 38, t_a1, 0.50, vel=116)
    m.note(TM, 41, t_trip, 0.75, vel=120); m.note(TK, 38, t_trip, 0.55, vel=122)
    # Accelerating Taiko/Timpani mechanical ratchet roll straight into 333ms guillotine silence
    tr_t = t_trip + 0.08
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_trip + 0.08)) / max(0.1, t_sil0 - (t_trip + 0.12))
        vr = int(72 + 52 * (u ** 1.15))
        m.note(TM, 40 if int(u * 18) % 2 == 0 else 47, tr_t, 0.10, vel=vr)
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.11, vel=min(124, vr + 2))
        tr_t += 0.18 * (0.36 ** u)

    # ── BEAT 4 (12.58–15.88s): 1,200 RPM Full-Auto Power Brass & High-Speed Cello Resolve (E5 / Em) ──
    m.cc_ramp(BR, 11, t_sil1, t_b4, 96, 122, 10)
    m.cc_ramp(HN, 11, t_sil1, t_b4, 96, 122, 10)
    m.cc_ramp(VN, 11, t_sil1, t_b4, 92, 116, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.18
    m.note(CB, 40, t_sil1, dur4, vel=118)
    m.chord(BR, (40, 47, 52, 59), t_sil1, dur4, vel=116)
    m.chord(VN, (52, 59, 64, 67, 71), t_sil1, dur4, vel=110)
    m.note(HN, 64, t_sil1, t_b3 - t_sil1, vel=114)
    m.note(HN, 71, t_b3, C.DURATION_S - t_b3 - 0.18, vel=120)
    # Blazing 16th-note cello & pizzicato machine-gun engine under burst_1..4
    tc4, r = t_sil1, 0
    while tc4 < C.DURATION_S - 0.45:
        m.note(CE, 40 + (0, 12, 7, 12)[r % 4], tc4, 0.085, vel=114 if r % 4 == 0 else 96)
        m.note(PZ, 64 + (0, 7, 12, 15)[r % 4], tc4, 0.055, vel=106 if r % 2 == 0 else 88)
        tc4 += 0.112; r += 1
    for ti, pt, pk, vi in (
        (t_sil1, 40, 38, 120), (t_b1, 40, 40, 118), (t_b2, 47, 38, 116),
        (t_b3, 40, 40, 120), (t_b4, 40, 38, 124),
    ):
        m.note(TM, pt, ti, 0.55, vel=vi)
        m.note(TK, pk, ti, 0.40, vel=vi)
    for ch in (BR, HN, VN, CB, CE, PZ):
        m.cc_ramp(ch, 11, t_b4 + 0.45, C.DURATION_S - 0.10, 114, 18, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (tight early reflections + controlled orchestral tail)."""
    rng = np.random.default_rng(202610)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.6, 0.44, 0.18), (15.8, 0.16, 0.40), (22.4, 0.34, 0.22), (29.8, 0.20, 0.34),
        (37.5, 0.28, 0.18), (45.8, 0.18, 0.26), (55.2, 0.21, 0.14), (64.4, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _write_stereo_wav(path: Path, stereo: np.ndarray) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "glockswitch.mid", Path(td) / "glockswitch.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_high_rpm_em_midi())
            subprocess.run(["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            _write_stereo_wav(trim_p, out)
            subprocess.run(["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"], check=True)
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"], check=True)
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
    stereo = _concert_hall_reverb(orch, wet=0.26)

    # Gentle 2.3:1 orchestral bus glue so mechanical ostinato stays taut while Beat 4 blooms
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    stereo *= np.where(rms > 0.055, (rms / 0.055) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 41.20 Hz E1 analog sub-foundation under auto-sear trip & 1,200 RPM climax
    sub_env = 0.22 + 0.45 * np.clip((t - 4.00) / 6.0, 0.0, 1.0) + 0.38 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) with 12ms cosine tapers outside
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.06 * SR)] *= np.linspace(0.0, 1.0, int(0.06 * SR), dtype=np.float32)
    mute[-int(0.40 * SR) :] *= np.linspace(1.0, 0.0, int(0.40 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.000000 digital silence
    _write_stereo_wav(BGM_WAV, stereo)

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(f"[BGM] FluidR3_GM E-Minor High-RPM Score (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
