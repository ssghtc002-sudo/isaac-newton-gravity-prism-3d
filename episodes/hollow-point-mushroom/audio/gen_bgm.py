"""gen_bgm.py — Real FluidSynth D-Minor / Dorian High-Tech Scientific Suspense Orchestral Score (<= 315 lines)."""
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

import hollowpoint_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_hollowpoint.ogg"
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


def _compose_dorian_lab_midi() -> bytes:
    """16.0s D-minor / Dorian high-tech ballistics lab suspense orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, VN, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 96), (CE, 42, 74, 76, 94), (PZ, 45, 36, 74, 92),
        (TR, 44, 82, 64, 82), (VN, 40, 46, 66, 86), (HN, 60, 42, 72, 88),
        (BR, 61, 80, 68, 84), (TM, 47, 52, 84, 112), (TK, 116, 72, 80, 108),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_lock, t_imp, t_hyd = ev_s("nose_macro_lock"), ev_s("gel_impact"), ev_s("hydraulic_fill")
    t_peel, t_peak = ev_s("petals_start_peel"), ev_s("cavity_peak")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_col, t_stop = ev_s("cavity_collapse"), ev_s("bullet_stop")

    # ── BEAT 1 (0.00–4.33s): Glassy Phantom Lab Clockwork — D Dorian Pizzicato + Cello Pulse + Solo Violin ──
    m.cc_ramp(TR, 11, 0.0, t_imp, 58, 92, 12)
    m.cc_ramp(VN, 11, 0.4, t_imp, 64, 94, 10)
    m.note(CB, 38, 0.0, 2.20, vel=96); m.note(CB, 36, 2.20, t_imp - 2.23, vel=100)  # D2 -> C2
    m.chord(TR, (50, 57, 62), 0.15, t_imp - 0.18, vel=76)
    # Crisp scientific pizzicato arpeggio (D Dorian: D4-A4-E5-F5-B4-A4-G4-E4)
    piz_pat = (62, 69, 76, 77, 71, 69, 67, 64)
    tp, k = 0.12, 0
    while tp < t_imp - 0.06:
        m.note(PZ, piz_pat[k % len(piz_pat)], tp, 0.12, vel=92 if k % 4 == 0 else 74)
        tp += 0.1875; k += 1
    # Measured cello laboratory pulse
    ce1 = (38, 45, 50, 45, 47, 45, 43, 45)
    tc, j = 0.25, 0
    while tc < t_imp - 0.06:
        m.note(CE, ce1[j % len(ce1)], tc, 0.20, vel=94 if j % 4 == 0 else 76)
        tc += 0.25; j += 1
    # Solo Violin Dorian phrase entering on nose_macro_lock (1.60s)
    for note_p, t0, dur, v in ((74, t_lock, 0.65, 86), (76, t_lock + 0.66, 0.55, 90), (77, t_lock + 1.22, 0.72, 94), (81, t_lock + 1.96, 0.72, 98)):
        m.note(VN, note_p, t0, dur, vel=v)
    m.note(HN, 57, t_lock + 0.10, t_imp - t_lock - 0.16, vel=84)

    # ── BEAT 2 (4.33–8.08s): Gel Impact & Hydraulic Wedge Surge (Dm -> G/D Dorian -> Bb -> A7sus4) ──
    m.cc_ramp(TR, 11, t_imp, t_peel, 90, 112, 12)
    m.cc_ramp(HN, 11, t_imp, t_peel, 88, 110, 12)
    m.note(TM, 38, t_imp, 0.85, vel=118); m.note(TK, 38, t_imp, 0.60, vel=116)
    for t0, t1, bn, tr_c, hn_n in (
        (t_imp, t_hyd, 38, (50, 57, 62, 65), 57),      # Dm hydraulic entry
        (t_hyd, 6.85, 43, (50, 55, 59, 67), 59),       # G Dorian lift (B-natural color)
        (6.85, t_peel, 34, (46, 53, 57, 62), 60),      # Bbmaj7 pressure surge
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=106)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=92)
        m.note(HN, hn_n, t0, t1 - t0 - 0.04, vel=98)
        t_c, q = t0, 0
        while t_c < t1 - 0.04:
            m.note(CE, bn + (0, 7, 12, 7)[q % 4], t_c, 0.14, vel=102 if q % 4 == 0 else 82)
            m.note(PZ, bn + 24 + (0, 7, 10, 14)[q % 4], t_c, 0.10, vel=84 if q % 2 == 0 else 68)
            t_c += 0.1667; q += 1
    m.note(TM, 43, t_hyd, 0.70, vel=110); m.note(TK, 40, t_hyd, 0.50, vel=108)
    m.note(BR, 50, t_hyd + 0.05, 1.15, vel=92)
    m.note(VN, 79, t_hyd, 1.10, vel=96); m.note(VN, 81, 6.85, t_peel - 6.90, vel=102)

    # ── BEAT 3 (8.08–12.24s): 6-Petal Copper Rose Bloom & Accelerating Cavitation Crescendo ──
    m.cc_ramp(TR, 11, t_peel, t_sil0 - 0.03, 100, 124, 14)
    m.cc_ramp(BR, 11, t_peel, t_sil0 - 0.03, 84, 118, 14)
    m.cc_ramp(HN, 11, t_peel, t_sil0 - 0.03, 94, 120, 14)
    m.note(CB, 38, t_peel, 2.05, vel=112); m.note(CB, 33, 10.15, t_sil0 - 10.18, vel=116)  # D -> A dominant tension
    m.chord(TR, (50, 57, 62, 65), t_peel, 2.05, vel=104)
    m.chord(TR, (52, 57, 64, 67), 10.15, t_sil0 - 10.18, vel=112)
    m.chord(BR, (38, 45, 50), t_peel, 1.85, vel=104)
    m.chord(BR, (33, 40, 45, 52), 10.15, t_sil0 - 10.18, vel=114)
    m.note(HN, 62, t_peel, 1.80, vel=106); m.note(HN, 64, 10.15, t_sil0 - 10.18, vel=114)
    m.note(VN, 86, t_peel, 1.95, vel=106); m.note(VN, 88, 10.15, t_sil0 - 10.18, vel=114)
    # Rapid 16th-note cello expansion sprint
    tc3, q3 = t_peel, 0
    while tc3 < t_sil0 - 0.05:
        rt = 38 if tc3 < 10.15 else 33
        m.note(CE, rt + (0, 7, 12, 15)[q3 % 4], tc3, 0.10, vel=min(118, 92 + int((tc3 - t_peel) * 6)))
        tc3 += 0.125; q3 += 1
    m.note(TM, 38, t_peel, 0.75, vel=114); m.note(TK, 38, t_peel, 0.55, vel=114)
    m.note(TM, 45, t_peak, 0.75, vel=120); m.note(TK, 40, t_peak, 0.55, vel=120)
    # Accelerating timpani + taiko roll straight into the exact 333ms digital silence (f=735)
    tr_t = 10.25
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 10.25) / max(0.1, t_sil0 - 10.29)
        vr = int(68 + 54 * (u ** 1.2))
        m.note(TM, 38 if int(u * 18) % 2 == 0 else 45, tr_t, 0.11, vel=vr)
        if u > 0.32:
            m.note(TK, 38, tr_t, 0.13, vel=min(122, vr + 2))
        tr_t += 0.20 * (0.38 ** u)

    # ── BEAT 4 (12.58–15.88s): Cavitation Implosion Brass Swell & Authoritative D-Minor Resolve ──
    dur4 = C.DURATION_S - t_sil1 - 0.16
    m.cc_ramp(BR, 11, t_sil1, t_stop, 96, 120, 10)
    m.cc_ramp(HN, 11, t_sil1, t_stop, 96, 118, 10)
    m.cc_ramp(TR, 11, t_sil1, t_stop, 92, 114, 10)
    m.note(CB, 38, t_sil1, dur4, vel=116)
    m.chord(BR, (38, 45, 50, 57), t_sil1, dur4, vel=116)
    m.chord(TR, (50, 57, 62, 65, 69), t_sil1, dur4, vel=108)
    m.chord(CE, (50, 57), t_sil1, dur4, vel=104)
    m.note(HN, 62, t_sil1, t_stop - t_sil1, vel=114)
    m.note(HN, 69, t_stop, C.DURATION_S - t_stop - 0.18, vel=118)
    m.note(VN, 86, t_col, C.DURATION_S - t_col - 0.22, vel=110)
    for ti, pt, pk, vi in ((t_col, 38, 38, 124), (t_stop, 38, 40, 116)):
        m.note(TM, pt, ti, 0.90, vel=vi); m.note(TK, pk, ti, 0.65, vel=vi)
    for ch in (BR, HN, TR, CB, CE, VN):
        m.cc_ramp(ch, 11, t_stop + 0.25, C.DURATION_S - 0.10, 114, 16, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + clean scientific hall tail)."""
    rng = np.random.default_rng(202606)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.6, 0.42, 0.18), (15.8, 0.18, 0.40), (22.4, 0.34, 0.20), (29.8, 0.20, 0.34),
        (38.2, 0.26, 0.18), (46.5, 0.18, 0.26), (55.4, 0.20, 0.14), (65.0, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.35
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.35
    b_lp, a_lp = butter(2, 4400.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "hp.mid", Path(td) / "hp.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_dorian_lab_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.26)

    # Gentle 2.3:1 bus glue so lab clockwork stays taut while Beat 4 blooms cleanly
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 36.71 Hz (D1) sub-foundation under gel cavitation & implosion climax
    sub_env = 0.20 + 0.50 * np.clip((t - 4.33) / 6.0, 0.0, 1.0) + 0.35 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) with 12ms raised-cosine tapers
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
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.000000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM D-Dorian Lab Suspense Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
