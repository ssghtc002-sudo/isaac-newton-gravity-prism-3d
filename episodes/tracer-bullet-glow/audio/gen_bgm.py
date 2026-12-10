"""gen_bgm.py — Real FluidSynth Nocturnal Sci-Fi Epic Orchestral Score (B-minor, <= 315 lines)."""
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

import tracer_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_tracer.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 96, rev: int = 52) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, rev & 0x7F])),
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


def _compose_nocturnal_tracer_midi() -> bytes:
    """16.0s B-minor nocturnal sci-fi epic orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, LS, PD, CH, CE, VN, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10  # skip GM ch 9
    for ch, prog, pan, vol, ex, rev in (
        (CB, 43, 56, 78, 96, 44), (LS, 49, 46, 68, 86, 60), (PD, 89, 78, 56, 80, 74),
        (CH, 52, 64, 58, 76, 76), (CE, 42, 74, 74, 94, 48), (VN, 40, 38, 66, 86, 64),
        (HN, 60, 44, 72, 88, 54), (BR, 61, 82, 72, 86, 52), (TM, 47, 50, 84, 112, 46), (TK, 116, 72, 82, 110, 44),
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_lock, t_pow = ev_s("chamber_lock"), ev_s("powder_ignite")
    t_ign, t_bar, t_muz = ev_s("sub_igniter_lit"), ev_s("barrel_travel"), ev_s("muzzle_exit")
    t_del, t_eru = ev_s("delay_burn_end"), ev_s("strontium_eruption")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_pk, t_fin = ev_s("laser_streak_peak"), ev_s("night_arc_finale")

    # ── BEAT 1 (0.00–4.00s): Nocturnal B-Minor Atmospheric Swell + Solo Violin Night Motif ──
    m.cc_ramp(LS, 11, 0.0, 3.95, 58, 94, 12); m.cc_ramp(PD, 11, 0.0, 3.95, 52, 92, 12); m.cc_ramp(CH, 11, 0.4, 3.95, 42, 84, 10)
    m.note(CB, 35, 0.0, 2.10, vel=98); m.note(CB, 31, 2.10, 1.90, vel=100)
    m.chord(LS, (47, 54, 59, 62), 0.05, 2.05, vel=78); m.chord(LS, (43, 50, 55, 59), 2.10, 1.90, vel=82)
    m.chord(PD, (59, 66, 73), 0.05, 3.92, vel=68); m.chord(CH, (59, 62, 66), 1.40, 2.55, vel=66)
    for pitch, t0, dur, vel in ((78, 0.50, 0.72, 78), (74, 1.24, 0.56, 74), (73, 1.82, 0.62, 76), (71, 2.46, 0.85, 82), (78, 3.34, 0.64, 86)):
        m.note(VN, pitch, t0, dur, vel=vel)
    b1_ce, tc, k = (47, 54, 59, 54, 50, 54, 57, 54), 0.48, 0
    while tc < 3.94:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.20, vel=90 if k % 4 == 0 else 72)
        tc += 0.25; k += 1
    m.note(TM, 35, t_lock, 0.85, vel=100)

    # ── BEAT 2 (4.00–8.00s): Chamber Blast & Rifled Barrel Climb (Bm -> A/F#) ──
    m.cc_ramp(LS, 11, 4.00, t_muz, 90, 114, 12); m.cc_ramp(HN, 11, 4.00, t_muz, 82, 112, 12); m.cc_ramp(CH, 11, 4.20, t_muz, 74, 102, 10)
    for t0, t1, bn, ls_c, hn_n in ((4.00, 6.00, 35, (47, 54, 59, 62), 59), (6.00, 7.98, 33, (45, 52, 57, 61), 61)):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=108); m.chord(LS, ls_c, t0, t1 - t0 - 0.03, vel=92)
        m.chord(PD, (bn + 24, bn + 31, bn + 36), t0, t1 - t0 - 0.03, vel=76); m.note(HN, hn_n, t0, t1 - t0 - 0.05, vel=100)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.04:
            m.note(CE, bn + (12, 19, 24, 19)[j % 4], t_ce, 0.145, vel=102 if j % 4 == 0 else 82)
            t_ce += 0.1667; j += 1
    m.note(VN, 74, t_ign, 1.05, vel=84); m.note(VN, 76, 6.05, 1.80, vel=92)
    m.note(BR, 47, t_pow, 1.35, vel=98); m.note(BR, 45, 6.10, 1.75, vel=102)
    for ti, pt, pk, vi in ((t_pow, 35, 38, 118), (t_ign, 42, 40, 102), (t_bar, 35, 38, 108), (t_muz, 33, 38, 120)):
        m.note(TM, pt, ti, 0.75, vel=vi); m.note(TK, pk, ti, 0.55, vel=min(124, vi + 2))

    # ── BEAT 3 (8.00–12.24s): Strontium Eruption Blazing Brass + Accelerating Taiko/Timpani Roll ──
    m.cc_ramp(LS, 11, 8.00, t_sil0 - 0.03, 96, 124, 14); m.cc_ramp(CH, 11, 8.00, t_sil0 - 0.03, 86, 120, 14)
    m.cc_ramp(BR, 11, t_del, t_sil0 - 0.03, 92, 124, 12); m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.03, 94, 120, 12)
    m.note(CB, 31, 8.00, t_eru - 8.02, vel=110); m.note(CB, 30, t_eru, t_sil0 - t_eru - 0.03, vel=118)
    m.chord(LS, (43, 50, 55, 59), 8.00, t_eru - 8.02, vel=98)
    m.chord(LS, (42, 49, 54, 58, 66), t_eru, t_sil0 - t_eru - 0.03, vel=112)
    m.chord(CH, (54, 59, 66, 71), t_eru, t_sil0 - t_eru - 0.03, vel=108)
    m.chord(PD, (54, 61, 66), t_eru, t_sil0 - t_eru - 0.03, vel=90)
    m.chord(BR, (42, 49, 54, 58), t_eru, t_sil0 - t_eru - 0.03, vel=116)
    m.note(HN, 62, 8.00, t_eru - 8.04, vel=104); m.note(HN, 66, t_eru, t_sil0 - t_eru - 0.04, vel=116)
    m.note(VN, 81, t_eru + 0.08, 1.40, vel=98); m.note(VN, 82, 10.65, t_sil0 - 10.69, vel=104)
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.06:
        root = 43 if tc3 < t_eru else 42
        m.note(CE, root + (0, 7, 12, 15)[q % 4], tc3, 0.105, vel=min(118, 92 + int((tc3 - 8.0) * 6)))
        tc3 += 0.125; q += 1
    m.note(TM, 30, t_eru, 0.90, vel=124); m.note(TK, 38, t_eru, 0.65, vel=124)
    tr_t = 10.10
    while tr_t < t_sil0 - 0.05:
        u = (tr_t - 10.10) / max(0.1, t_sil0 - 10.15)
        vr = int(68 + 56 * (u ** 1.2))
        m.note(TM, 30 if int(u * 18) % 2 == 0 else 37, tr_t, 0.12, vel=vr)
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.14, vel=min(124, vr + 2))
        tr_t += 0.20 * (0.38 ** u)

    # ── BEAT 4 (12.58–15.88s): Soaring Nocturnal Laser-Arc Climax (Bm -> B5 Heroic Anthem) ──
    for ch, v0, v1 in ((BR, 96, 124), (HN, 96, 122), (LS, 94, 120), (CH, 92, 118)):
        m.cc_ramp(ch, 11, t_sil1, t_pk, v0, v1, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.16
    m.note(CB, 35, t_sil1, dur4, vel=118); m.chord(BR, (35, 42, 47, 54, 59), t_sil1, dur4, vel=116)
    m.chord(LS, (47, 54, 59, 62, 66), t_sil1, dur4, vel=110); m.chord(CH, (59, 66, 71), t_sil1, dur4, vel=106)
    m.chord(PD, (59, 66, 73), t_sil1, dur4, vel=94); m.chord(CE, (47, 54), t_sil1, dur4, vel=104)
    m.note(HN, 59, t_sil1, t_pk - t_sil1, vel=114); m.note(HN, 66, t_pk, C.DURATION_S - t_pk - 0.16, vel=120)
    m.note(VN, 83, t_sil1 + 0.04, t_pk - t_sil1, vel=104); m.note(VN, 78, t_pk + 0.04, C.DURATION_S - t_pk - 0.20, vel=108)
    for ti, pt, pk, vi in ((t_sil1, 35, 38, 122), (t_pk, 42, 40, 116), (t_fin, 35, 38, 120)):
        m.note(TM, pt, ti, 0.90, vel=vi); m.note(TK, pk, ti, 0.65, vel=vi)
    for ch in (BR, HN, LS, CH, PD, CB, CE, VN):
        m.cc_ramp(ch, 11, t_fin + 0.18, C.DURATION_S - 0.10, 112, 16, 10)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.30) -> np.ndarray:
    """Stereo nocturnal concert-hall IR convolution (early reflections + lush diffused tail)."""
    rng = np.random.default_rng(202650)
    ir_n = int(1.90 * SR)
    t_ir = np.linspace(0.0, 1.90, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.42, 0.18), (18.6, 0.16, 0.42), (25.8, 0.34, 0.22), (33.2, 0.20, 0.34),
        (42.5, 0.28, 0.18), (51.8, 0.18, 0.28), (62.0, 0.22, 0.15), (73.4, 0.14, 0.20),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.45) * np.clip((t_ir - 0.022) / 0.038, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.80 + wr * 0.20) * wet, stereo[:, 1] + (wr * 0.80 + wl * 0.20) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable OGG; fallback to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "tracer.mid", Path(td) / "tracer.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_nocturnal_tracer_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.82", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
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

    # Gentle 2.3:1 orchestral bus glue so nocturnal Beats 1-2 stay atmospheric and Beats 3-4 soar
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle B0/B1 (30.87 Hz + 61.74 Hz) nocturnal sub-foundation under eruption & laser finale
    sub_env = 0.22 + 0.48 * np.clip((t - 4.25) / 5.0, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 1.4, 0.0, 1.0)
    sub_sig = (0.55 * np.sin(2.0 * np.pi * 30.868 * t) + 0.45 * np.sin(2.0 * np.pi * 61.735 * t)) * sub_env * 0.020
    stereo += sub_sig[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.42 * SR) :] *= np.linspace(1.0, 0.0, int(0.42 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.000000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM B-Minor Nocturnal Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
