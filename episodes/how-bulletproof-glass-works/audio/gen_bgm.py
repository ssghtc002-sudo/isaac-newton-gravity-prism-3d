"""gen_bgm.py — V19 Crystalline Strings, Harp/Mallet & Deep Brass Orchestra Score (F Minor -> F Major, <= 340 lines)."""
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

import glass_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_bulletproof_glass_works.ogg"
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
            (4, bytes([0xB0 | ch, 91, 48])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 80) -> None:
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


def _compose_glass_orchestra_midi() -> bytes:
    """26.0s Crystalline Chamber-Orchestra Score (F minor glass/harp/mallet tension -> radiant F major trap)."""
    m = _MidiScore()
    CB, CE, PZ, TR, VN, ST, HN, BR, CH, TM, HP, CL, GL = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 74, 94), (CE, 42, 74, 72, 92), (PZ, 45, 44, 70, 90), (TR, 44, 38, 62, 82),
        (VN, 40, 30, 68, 88), (ST, 48, 64, 68, 86), (HN, 60, 48, 72, 88), (BR, 61, 82, 74, 86),
        (CH, 52, 64, 62, 78), (TM, 47, 54, 82, 110), (HP, 46, 86, 74, 96), (CL, 8, 28, 64, 90),
        (GL, 9, 92, 54, 82),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_imp = C.EV["outer_impact"] / C.FPS
    t_shat = C.EV["outer_shatter"] / C.FPS
    t_mush = C.EV["mushroom_peak"] / C.FPS
    t_cone = C.EV["cone_spread"] / C.FPS
    t_pvb = C.EV["pvb_engage"] / C.FPS
    t_poly = C.EV["polycarb_engage"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS

    # ── BEAT 1 (0.00..7.93s): Outer Glass Impact & Blunt Mushroom (Crystalline Harp + Celesta + Glassy Pizz) ──
    m.cc_ramp(ST, 11, 0.0, t_mush, 66, 98, 12)
    m.cc_ramp(HP, 11, 0.0, t_mush, 78, 104, 10)
    for t0, dur, bn, st_c in (
        (0.0, 3.32, 41, (53, 60, 65, 68)),        # Fm crystalline poise
        (3.34, 2.50, 37, (49, 56, 61, 65)),       # Dbmaj7 outer shatter shimmer
        (5.86, 2.02, 36, (48, 55, 60, 64)),       # C7 dominant tension
    ):
        m.note(CB, bn, t0, dur, vel=96)
        m.chord(ST, st_c, t0, dur, vel=78)
    harp_pat = (65, 68, 72, 77, 72, 68, 70, 72)
    tp, k = 0.05, 0
    while tp < 7.85:
        step = 0.24 if tp < t_shat else 0.18
        note_p = harp_pat[k % len(harp_pat)]
        m.note(HP, note_p, tp, step * 1.4, vel=88 if (k % 4) == 0 else 72)
        m.note(PZ, note_p - 12, tp, step * 0.65, vel=82 if (k % 4) == 0 else 68)
        if k % 2 == 0:
            m.note(CL, note_p + 12, tp, 0.22, vel=68 if (k % 4) == 0 else 54)
        tp += step
        k += 1
    m.note(TM, 41, t_imp, 0.70, vel=106)
    m.note(GL, 89, t_shat, 0.45, vel=96)
    m.note(GL, 84, t_shat + 0.14, 0.45, vel=86)
    m.note(TM, 37, t_shat, 0.75, vel=108)
    for th, ph, dh, vh in ((1.15, 65, 1.50, 90), (3.40, 68, 1.40, 96), (5.00, 67, 1.35, 100), (6.45, 72, 1.35, 102)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 2 (7.95..12.20s): Hertzian Fracture Cone (Spreading Crystalline Arpeggios + Bowed Cello) ──
    for ch, v0, v1 in ((TR, 74, 106), (CE, 86, 108), (HP, 86, 110), (VN, 76, 104)):
        m.cc_ramp(ch, 11, 7.95, 12.18, v0, v1, 12)
    for t0, t1, bn, st_c in (
        (7.95, 10.10, 41, (53, 60, 65, 68)),      # Fm Hertzian spread
        (10.12, 12.18, 39, (51, 58, 63, 70)),     # Eb5 wide cone expansion
    ):
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=104)
        m.chord(ST, st_c, t0, dur, vel=90)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=88)
        tc, j = t0, 0
        while tc < t1 - 0.04:
            p = bn + (0 if j % 4 in (0, 2) else (7 if j % 4 == 1 else 12))
            m.note(CE, p, tc, 0.14, vel=96 + (6 if j % 4 == 0 else 0))
            if j % 2 == 0:
                m.note(CL, p + 24, tc, 0.16, vel=76)
                m.note(HP, p + 19, tc + 0.07, 0.22, vel=84)
            tc += 0.155
            j += 1
    m.note(TM, 41, t_cone, 0.85, vel=112)
    m.note(GL, 92, t_cone, 0.55, vel=94)
    for th, ph, dh, vh in ((8.10, 68, 1.40, 100), (9.65, 70, 1.25, 104), (10.95, 72, 1.20, 108)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 3 (12.22..16.53s): Tough PVB Plastic Layers Stretch (Elastic Low Brass + Driving Strings) ──
    for ch, v0, v1 in ((BR, 74, 110), (HN, 90, 114), (TR, 92, 114), (ST, 88, 112)):
        m.cc_ramp(ch, 11, 12.22, 16.50, v0, v1, 12)
    for t0, t1, bn, br_c, st_c in (
        (12.22, 14.38, 37, (37, 44, 49, 56), (49, 56, 61, 65)),  # Db elastic absorption
        (14.40, 16.50, 34, (34, 41, 46, 53), (46, 53, 58, 65)),  # Bbm taut stretch load
    ):
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(BR, br_c, t0, dur, vel=98)
        m.chord(ST, st_c, t0, dur, vel=96)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=98)
        tc, j = t0, 0
        while tc < t1 - 0.04:
            m.note(CE, bn + (0 if j % 3 == 0 else (7 if j % 3 == 1 else 12)), tc, 0.115, vel=102)
            tc += 0.135
            j += 1
    m.note(TM, 37, t_pvb, 0.85, vel=114)
    for th, ph, dh, vh in ((12.40, 72, 1.50, 106), (14.10, 70, 1.20, 110), (15.35, 73, 1.10, 114)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 4A (16.55..20.97s): Polycarbonate Trampoline Swell -> Hard Cut into 300ms Digital Silence ──
    end_a = t_sil0 - 0.03
    for ch, v0, v1 in ((VN, 92, 124), (BR, 98, 122), (TR, 100, 122), (HN, 98, 122), (HP, 90, 118)):
        m.cc_ramp(ch, 11, 16.55, end_a, v0, v1, 14)
    for t0, t1, bn, br_c in (
        (16.55, 18.85, 39, (39, 46, 51, 58)),                     # Eb pressure bend
        (18.87, end_a, 36, (36, 43, 48, 55, 60)),                 # C5/C7 cliff into trampoline stop
    ):
        dur = max(0.2, t1 - t0 - 0.02)
        m.note(CB, bn, t0, dur, vel=116)
        m.chord(BR, br_c, t0, dur, vel=112)
        m.chord(TR, (bn + 24, bn + 31, bn + 36), t0, dur, vel=112)
    arp_pat = (65, 68, 72, 75, 77, 80, 84, 88)
    ta, ai = t_poly, 0
    while ta < end_a - 0.04:
        u = (ta - t_poly) / max(0.1, (end_a - 0.04) - t_poly)
        dt = 0.145 * (0.48 ** u)
        p = arp_pat[ai % len(arp_pat)]
        m.note(VN, p, ta, dt * 0.90, vel=min(122, int(88 + 34 * u)))
        if ai % 2 == 0:
            m.note(HP, p, ta, 0.16, vel=min(118, int(84 + 32 * u)))
        ta += dt
        ai += 1
    tr_t = 19.35
    while tr_t < end_a - 0.04:
        u = (tr_t - 19.35) / max(0.1, (end_a - 0.04) - 19.35)
        vr = int(76 + 48 * (u ** 1.15))
        m.note(TM, 36 if int(u * 16) % 2 == 0 else 43, tr_t, 0.11, vel=vr)
        tr_t += 0.16 * (0.38 ** u)

    # ── BEAT 4B (21.300..25.92s): Radiant F-Major Full-Orchestra Safe-Trap Payoff & Outro Decay ──
    rem = max(0.5, (C.DURATION_S - 0.12) - t_res)
    m.note(CB, 41, t_res, rem, vel=118)
    m.chord(BR, (41, 48, 53, 57, 60), t_res, rem, vel=116)        # Radiant F Major brass
    m.chord(ST, (53, 60, 65, 69, 72, 77), t_res, rem, vel=114)
    m.chord(CH, (65, 69, 72, 77), t_res, rem, vel=106)
    m.note(HN, 65, t_res, rem, vel=118)
    m.note(VN, 77, t_res, rem, vel=116)
    m.note(TM, 41, t_res, 0.95, vel=124)
    # Sparkling ascending F-major harp & celesta flourish celebrating safe containment
    for idx, p in enumerate((65, 69, 72, 77, 81, 84, 89)):
        m.note(HP, p, t_res + idx * 0.095, 1.20, vel=108 - idx * 3)
        m.note(CL, p, t_res + idx * 0.095 + 0.03, 0.95, vel=92 - idx * 3)
    m.note(GL, 89, t_res + 0.62, 1.40, vel=94)
    for ch in (BR, ST, CH, HN, VN, CB):
        m.cc_ramp(ch, 11, C.DURATION_S - 1.40, C.DURATION_S - 0.10, 114, 12, 12)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (crystalline early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202611)
    ir_n = int(1.80 * SR)
    t_ir = np.linspace(0.0, 1.80, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.42, 0.18), (18.2, 0.17, 0.39), (25.8, 0.34, 0.22), (33.5, 0.20, 0.33),
        (41.8, 0.27, 0.19), (50.6, 0.18, 0.25), (60.2, 0.20, 0.14), (70.0, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.35
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.35
    b_lp, a_lp = butter(2, 4600.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.70) * np.clip((t_ir - 0.022) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable .ogg; fallback to cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_glass_orchestra_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.27)
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle warm 43.654 Hz F1 orchestral sub-foundation swelling through Beats 3-4
    sub_env = 0.16 + 0.44 * np.clip((t - 12.2) / 8.5, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 0.8, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 43.654 * t) * sub_env * 0.018)[:, None]

    # Surgical vocal-pocket dip (-3.2 dB around 1.2..3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (1260..1278) with smooth 14ms cosine tapers outside [s0:s1]
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.014 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.12 * SR)] *= np.linspace(0.0, 1.0, int(0.12 * SR), dtype=np.float32)
    mute[-int(0.35 * SR) :] *= np.linspace(1.0, 0.0, int(0.35 * SR), dtype=np.float32)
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
        f"[BGM V19] FluidR3_GM Crystalline Orchestra (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence pk={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
