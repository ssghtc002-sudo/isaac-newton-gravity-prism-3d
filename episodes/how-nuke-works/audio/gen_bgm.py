"""gen_bgm.py — V5 Real-Sampled Hollywood Orchestral Score (FluidR3_GM + Hall Reverb, <= 300 lines)."""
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

import nuke_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_orchestra_v5.ogg"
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

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 85) -> None:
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


def _compose_oppenheimer_midi() -> bytes:
    """35.0s Oppenheimer / Hans Zimmer D-minor -> luminous D-major orchestral cinema score."""
    m = _MidiScore()
    # Balanced studio CC7 volumes (44..78) preserve full acoustic headroom at fluidsynth -g 0.85
    CB, CE, TR, VN, ST, HN, BR, CH, TM, TK, WB, TB, SB = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 74, 96), (CE, 42, 78, 72, 92), (TR, 44, 44, 62, 78), (VN, 40, 36, 66, 86),
        (ST, 48, 64, 64, 82), (HN, 60, 42, 68, 82), (BR, 61, 84, 68, 80), (CH, 52, 64, 64, 76),
        (TM, 47, 50, 82, 110), (TK, 116, 74, 80, 108), (WB, 115, 58, 38, 64), (TB, 14, 76, 56, 88),
        (SB, 39, 64, 54, 78),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_cut, t_exp, t_shk = C.EV["cutaway_open"] / C.FPS, C.EV["explosives_fire"] / C.FPS, C.EV["shockwave_start"] / C.FPS
    t_crt, t_st2 = C.EV["critical_mass"] / C.FPS, C.EV["stage2_reveal"] / C.FPS
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS
    t_wrp, t_fus, t_bls = C.EV["xray_wrap_stage2"] / C.FPS, C.EV["fusion_star_ignite"] / C.FPS, C.EV["shell_break_blast"] / C.FPS

    # ── ACT 1 (0.00–12.00s): Bowed Contrabass + Cello 8th Ostinato (D2->A1->Bb1->C2) + Timpani/Taiko ──
    m.cc_ramp(ST, 11, 0.0, 2.5, 76, 98, 8)
    m.cc_ramp(TR, 11, 2.4, 11.5, 74, 104, 12)
    m.cc_ramp(HN, 11, 4.1, 11.4, 78, 106, 12)
    for t_seg, bn, hn in ((0.0, 38, 50), (3.0, 33, 45), (6.0, 34, 46), (9.0, 36, 48)):
        m.note(CB, bn, t_seg, 2.94, vel=104)
        m.chord(ST, (hn, hn + 7, 65 if bn != 36 else 64), t_seg, 2.95, vel=84)
        for k in range(12):  # 8th-note bowed cello ostinato
            p_ce = bn if (k % 4) in (0, 2) else (bn + 7 if (k % 4) == 1 else bn + 3)
            m.note(CE, p_ce, t_seg + k * 0.25, 0.21, vel=98 if (k % 4) == 0 else (84 if (k % 2) == 0 else 72))
    m.chord(TR, (50, 57, 62), t_cut, 3.55, vel=82)
    m.chord(TR, (46, 53, 62), 6.0, 5.4, vel=90)
    for th, ph, dh, vh in ((4.17, 57, 1.85, 92), (6.08, 55, 1.85, 96), (8.0, 53, 1.8, 98), (9.8, 52, 1.6, 102)):
        m.note(HN, ph, th, dh, vel=vh)
    for ti, pt, pk, vi in ((t_cut, 38, 42, 104), (t_exp, 38, 40, 116), (t_shk, 34, 42, 108), (9.0, 36, 42, 100), (t_crt, 38, 38, 122)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.65, vel=min(124, vi + 2))
    for idx in range(68):  # subtle warm wooden chronograph pulse (0.50..17.50s, ZERO harsh beeps)
        m.note(WB, 62 if (idx % 4) == 0 else 57, 0.50 + idx * 0.25, 0.05, vel=52 if (idx % 4) == 0 else 36)

    # ── ACT 2 (12.00–24.22s): Oppenheimer Accelerating Tremolo + Ascending Violin Arpeggios + Horns ──
    for ch, t0, v0, v1 in ((TR, 12.0, 86, 120), (VN, 12.0, 88, 122), (HN, 12.0, 84, 116),
                           (BR, 19.8, 56, 112), (ST, 12.0, 86, 116), (CH, t_st2, 52, 96)):
        m.cc_ramp(ch, 11, t0, 24.20, v0, v1, 16)
    for t0, t1, bn in ((12.0, 15.0, 38), (15.0, 18.0, 34), (18.0, 20.65, 36), (20.67, 24.20, 38)):
        m.note(CB, bn, t0, t1 - t0 - 0.04, vel=104 if t0 < 20.0 else 112)
        m.note(SB, bn, t0, t1 - t0 - 0.04, vel=76 if t0 < 20.0 else 90)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=90 if t0 < 20.0 else 104)
        step = 0.25 if t0 < 15.0 else (0.1667 if t0 < 20.5 else 0.125)
        tc, k = t0, 0
        while tc < t1 - 0.04:
            m.note(CE, bn + (0 if k % 2 == 0 else 7), tc, step * 0.85, vel=min(112, 86 + int((tc - 12.0) * 2.2)))
            tc += step; k += 1
    for t0, t1, dt, pat, bv in (
        (12.0, 15.0, 0.20, (62, 65, 69, 74, 72, 69), 90),
        (15.0, 18.0, 0.14, (62, 69, 74, 76, 77, 81, 79, 77), 96),
        (18.0, 20.5, 0.16, (70, 69, 67, 65, 64, 69, 73, 76), 92),
        (20.67, 24.20, 0.105, (62, 69, 74, 77, 81, 82, 85, 86), 104),
    ):
        ta, i = t0, 0
        while ta < t1 - 0.03:
            u = (ta - t0) / max(0.1, t1 - t0)
            pn = pat[i % len(pat)] + (12 if (t0 > 20.0 and u > 0.65 and pat[i % len(pat)] < 76) else 0)
            m.note(VN, pn, ta, dt * 0.92, vel=min(118, int(bv + 14 * u)))
            ta += dt * (1.0 - 0.18 * u if t0 > 20.0 else 1.0); i += 1
    for th, ph, dh, vh in ((12.5, 57, 2.4, 92), (15.0, 58, 2.8, 98), (18.0, 60, 2.4, 94), (20.67, 62, 3.50, 108)):
        m.note(HN, ph, th, dh, vel=vh)
    m.chord(BR, (38, 45, 50), 20.67, 3.52, vel=98)
    m.chord(ST, (50, 57, 62, 65), 20.67, 3.52, vel=100)
    m.chord(CH, (62, 69, 74), t_st2, 3.52, vel=82)
    m.note(TB, 50, t_st2, 2.4, vel=92)
    m.note(TM, 38, t_st2, 1.1, vel=110); m.note(TK, 40, t_st2, 0.8, vel=114)
    # Accelerating Timpani + Taiko crescendo roll into exact 24.25s guillotine silence
    tr_t = 21.40
    while tr_t < t_sil0 - 0.05:
        u = (tr_t - 21.40) / max(0.1, t_sil0 - 21.45)
        vr = int(60 + 58 * (u ** 1.25))
        m.note(TM, 38 if int(u * 20) % 2 == 0 else 45, tr_t, 0.14, vel=vr)
        if u > 0.35:
            m.note(TK, 40, tr_t, 0.16, vel=min(118, vr + 2))
        tr_t += 0.24 * (0.34 ** u)

    # ── ACT 3 (24.60–34.80s): Towering Brass + Horns + Choir + Full Strings + D-Major Star Bloom ──
    for ch, t1, v0, v1 in ((BR, t_fus, 86, 114), (HN, t_fus, 90, 116), (ST, t_fus, 88, 114), (CH, t_fus + 0.8, 82, 114), (CB, t_bls, 98, 114)):
        m.cc_ramp(ch, 11, t_sil1, t1, v0, v1, 14)
    for t0, dur, bn, br_c, st_c, hn_n in (
        (t_sil1, 1.46, 38, (38, 45, 50, 57), (50, 57, 62, 65, 69), 62),            # Dm surge
        (t_wrp, 1.24, 34, (34, 41, 46, 53), (46, 53, 58, 62, 65), 65),             # Bb major lift
        (t_wrp + 1.25, 1.24, 36, (36, 43, 48, 55), (48, 55, 60, 64, 67), 67),      # C major lift
    ):
        m.note(CB, bn, t0, dur, vel=106); m.note(SB, bn, t0, dur, vel=92)
        m.chord(BR, br_c, t0, dur, vel=104); m.chord(ST, st_c, t0, dur, vel=102)
        m.chord(CH, (bn + 24, bn + 31, bn + 36), t0, dur, vel=96)
        m.note(HN, hn_n, t0, dur, vel=106); m.note(CE, bn + 12, t0, dur, vel=100)
    # Luminous D-Major Star Ignition (28.58s: D-A-D-F#) peaking on shell_break_blast (32.83s)
    m.note(CB, 38, t_fus, 5.95, vel=112); m.note(SB, 38, t_fus, 5.85, vel=96)
    m.chord(BR, (38, 45, 50, 54, 57), t_fus, 4.22, vel=110)
    m.chord(ST, (50, 57, 62, 66, 69, 74), t_fus, 5.95, vel=108)
    m.chord(CH, (62, 66, 69, 74, 78), t_fus, 5.85, vel=106)
    m.chord(CE, (50, 57), t_fus, 5.85, vel=102); m.chord(TB, (62, 69), t_fus, 3.2, vel=94)
    m.note(HN, 69, t_fus, 2.0, vel=112); m.note(HN, 74, t_fus + 2.0, 2.2, vel=114); m.note(HN, 66, t_bls, 1.75, vel=106)
    m.chord(BR, (38, 45, 50, 54, 57), t_bls, 1.75, vel=116)
    for ch, v0, v1 in ((BR, 114, 18), (ST, 114, 16), (CH, 114, 14), (HN, 114, 18)):
        m.cc_ramp(ch, 11, t_bls + 0.35, 34.70, v0, v1, 12)
    for ti, pt, pk, vh in (
        (t_sil1, 38, 38, 116), (25.35, 45, 42, 94), (t_wrp, 34, 40, 108), (27.33, 36, 40, 112),
        (28.05, 43, 42, 106), (t_fus, 38, 38, 118), (30.10, 45, 42, 98), (31.50, 38, 40, 104),
        (32.30, 45, 42, 110), (t_bls, 38, 38, 120),
    ):
        m.note(TM, pt, ti, 0.95, vel=vh); m.note(TK, pk, ti, 0.75, vel=vh)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo symphony-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202605)
    ir_n = int(1.90 * SR)
    t_ir = np.linspace(0.0, 1.90, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((11.2, 0.42, 0.18), (17.8, 0.16, 0.39), (24.5, 0.34, 0.22), (31.0, 0.20, 0.33),
                       (39.4, 0.28, 0.19), (47.2, 0.18, 0.26), (56.8, 0.21, 0.14), (66.4, 0.14, 0.19)):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.55) * np.clip((t_ir - 0.022) / 0.035, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_oppenheimer_midi())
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.30)
    # Gentle 2.4:1 orchestral bus glue so Act 1-2 stay lush & felt while Act 3 still towers by +6 dB
    win = int(0.32 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.4 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]
    # Subtle warm 36.71 Hz D1 analog sub-foundation swelling under Acts 2-3
    sub_env = 0.25 + 0.45 * np.clip((t - 10.0) / 14.0, 0.0, 1.0) + 0.35 * np.clip((t - t_sil1) / 3.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.025)[:, None]

    # Gentle surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz) so voice sits ON TOP cleanly
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 350ms PURE VACUUM SILENCE (24.25s..24.60s) with smooth 15ms cosine tapers + loop fade
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.015 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.14 * SR)] *= np.linspace(0.0, 1.0, int(0.14 * SR), dtype=np.float32)
    mute[-int(0.45 * SR) :] *= np.linspace(1.0, 0.0, int(0.45 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(f"[BGM V5] FluidR3_GM Orchestra (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
