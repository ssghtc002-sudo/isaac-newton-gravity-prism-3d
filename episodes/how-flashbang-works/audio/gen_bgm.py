"""gen_bgm.py — Real FluidSynth Dark Suspenseful Strings, Muted Brass & Shimmer Score (<= 330 lines)."""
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

import flashbang_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_flashbang_works.ogg"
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
            (4, bytes([0xB0 | ch, 91, 52])),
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


def _compose_flashbang_suspense_midi() -> bytes:
    """30.0s C-minor / Phrygian Dark Tactical Strings, Muted Brass & Subtle Tinnitus Shimmer Score."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, MT, BR, SH, TM = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 82, 102),  # Contrabass dark pedal
        (CE, 42, 74, 78, 98),   # Cello suspense pulse
        (TR, 44, 38, 70, 88),   # Tremolo strings tension
        (ST, 48, 66, 68, 86),   # String ensemble swell
        (HN, 60, 44, 76, 92),   # French horns dark motif
        (MT, 59, 78, 64, 84),   # Muted trumpet tactical brass
        (BR, 61, 60, 74, 92),   # Low brass swells
        (SH, 89, 86, 48, 66),   # High warm shimmer pad (subtle artistic tinnitus tension)
        (TM, 47, 50, 88, 114),  # Timpani pulse
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_pin, t_lev, t_spk = ev_s("pin_pull"), ev_s("lever_snap"), ev_s("fuse_spark")
    t_mag, t_str = ev_s("magnesium_ignite"), ev_s("steel_ring_stress")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_ret, t_whi = ev_s("retina_dive"), ev_s("retina_whiteout")
    t_ear, t_sls, t_drp = ev_s("ear_shockwave_hit"), ev_s("canal_fluid_slosh"), ev_s("dummy_mat_thud")

    # ── BEAT 1 (0.00–6.33s): Dark Concrete Breach Tension — C1 Pedal, Tremolo & Fuse Countdown ──
    m.cc_ramp(TR, 11, 0.0, 6.30, 56, 98, 14)
    m.cc_ramp(HN, 11, 0.2, 6.30, 66, 98, 12)
    for t0, t1, bn, hn_p, mt_p in ((0.0, 3.12, 36, 48, 63), (3.12, 6.30, 37, 49, 61)):  # Cm -> Db Phrygian
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=98)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.note(HN, hn_p, t0 + 0.28, dur - 0.40, vel=88)
        m.note(MT, mt_p, t0 + 0.60, dur - 0.85, vel=72)
    b1_pat = (36, 43, 44, 43, 39, 41, 37, 43)
    tc, k = 0.20, 0
    while tc < 6.26:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=94 if k % 4 == 0 else 74)
        tc += 0.22
        k += 1
    for ti, pt, vi in ((t_pin, 36, 96), (t_lev, 43, 108), (t_spk, 37, 112), (5.20, 36, 102)):
        m.note(TM, pt, ti, 0.72, vel=vi)

    # ── BEAT 2 (6.33–13.07s): Magnesium Pressure Escalation & Intact Steel -> 300ms Silence ──
    m.cc_ramp(TR, 11, 6.33, t_sil0 - 0.04, 92, 124, 16)
    m.cc_ramp(BR, 11, 6.33, t_sil0 - 0.04, 78, 122, 16)
    m.cc_ramp(MT, 11, 6.33, t_sil0 - 0.04, 74, 114, 14)
    for t0, t1, bn, br_c, mt_p in (
        (6.33, 9.85, 36, (36, 43, 48, 51), 63),          # Cm magnesium build
        (9.85, 11.60, 37, (37, 43, 49, 55), 64),         # Db Phrygian steel containment
        (11.60, t_sil0 - 0.04, 31, (31, 38, 43, 50), 67),  # G7sus pre-detonation crunch
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=102)
        m.chord(BR, br_c, t0, dur, vel=104)
        m.note(HN, bn + 24, t0, dur, vel=102)
        m.note(MT, mt_p, t0 + 0.12, max(0.2, dur - 0.22), vel=84)
    tc2, q = 6.35, 0
    while tc2 < t_sil0 - 0.06:
        root = 36 if tc2 < 9.85 else (37 if tc2 < 11.60 else 31)
        step = 0.16 if tc2 < 9.85 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.84, vel=min(118, 86 + int((tc2 - 6.3) * 4.8)))
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_mag, 36, 114), (t_str, 37, 118)):
        m.note(TM, pt, ti, 0.75, vel=vi)
    # Accelerating timpani countdown straight into exact 300ms digital silence at 13.07s!
    tr_t = 11.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 11.10) / max(0.1, t_sil0 - 11.14)
        m.note(TM, 36 if int(u * 18) % 2 == 0 else 43, tr_t, 0.11, vel=int(70 + 54 * (u ** 1.15)))
        tr_t += 0.20 * (0.35 ** u)

    # ── BEAT 3 (13.37–21.90s): CLIMAX — Vent Blast Brass Wall + 7M Candela Retina Shimmer ──
    m.cc_ramp(BR, 11, t_sil1, 21.85, 120, 108, 12)
    m.cc_ramp(ST, 11, t_sil1, 21.85, 112, 118, 12)
    m.cc_ramp(SH, 11, t_ret, 21.85, 42, 92, 12)
    for t0, t1, bn, br_c, st_c in (
        (t_sil1, t_ret, 36, (36, 43, 48, 55, 60), (48, 55, 60, 63)),      # Thunderous Cm vent blast
        (t_ret, t_whi, 39, (39, 46, 51, 58), (51, 58, 63, 67, 75)),       # Eb dazzling optical overload
        (t_whi, 21.90, 41, (41, 48, 53), (53, 60, 65, 72, 79)),           # Fsus pure-white peak
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=118)
        m.chord(BR, br_c, t0, dur, vel=114)
        m.chord(ST, st_c, t0, dur, vel=110)
        m.note(HN, bn + 24, t0, dur, vel=114)
    # High-register subtle shimmer pad entering during retina whiteout & acoustic blast
    m.chord(SH, (84, 91), t_ret, 21.88 - t_ret, vel=72)
    tc3, r = t_sil1, 0
    while tc3 < 21.82:
        root = 36 if tc3 < t_ret else (39 if tc3 < t_whi else 41)
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=110 if r % 4 == 0 else 88)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 36, 126), (14.80, 43, 116), (t_ret, 39, 112), (t_whi, 41, 118)):
        m.note(TM, pt, ti, 0.90, vel=vi)

    # ── BEAT 4 (21.90–29.90s): 175-dB Inner-Ear Slam, Swaying Balance Fluid & Comedic Drop Resolve ──
    m.cc_ramp(SH, 11, 21.90, 27.60, 86, 38, 12)
    m.cc_ramp(ST, 11, 21.90, 29.30, 108, 114, 12)
    m.cc_ramp(BR, 11, 21.90, 29.30, 106, 112, 12)
    for t0, t1, bn, st_c, mt_p in (
        (21.90, 24.70, 32, (44, 51, 56, 60), 68),   # Abmaj7 acoustic shockwave build
        (24.70, 27.10, 31, (43, 50, 55, 59), 67),   # G dominant 175-dB inner-ear slam
        (27.10, 29.85, 36, (48, 55, 60, 67), 60),   # C5 tactical drop resolve!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(ST, st_c, t0, dur, vel=104)
        m.chord(BR, (bn, bn + 7, bn + 12), t0, dur, vel=104)
        m.note(HN, bn + 24, t0, dur, vel=106)
        m.note(MT, mt_p, t0 + 0.15, max(0.2, dur - 0.35), vel=82)
    m.chord(SH, (86, 91), 24.65, 2.85, vel=64)  # Brief subtle tinnitus tension chord
    tc4, s = 21.92, 0
    while tc4 < 29.25:
        root = 32 if tc4 < 24.70 else (31 if tc4 < 27.10 else 36)
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, 0.21, vel=94 if s % 4 == 0 else 76)
        tc4 += 0.24
        s += 1
    for ti, pt, vi in ((t_ear, 31, 124), (t_sls, 36, 114), (t_drp, 36, 122)):
        m.note(TM, pt, ti, 0.85, vel=vi)
    for ch in (BR, HN, ST, CB, CE, MT, SH):
        m.cc_ramp(ch, 11, 28.90, C.DURATION_S - 0.10, 108, 12, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + dark diffused tail)."""
    rng = np.random.default_rng(202612)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.6, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.9, 0.21, 0.14), (69.2, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3600.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "fb.mid", Path(td) / "fb.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_flashbang_suspense_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.27)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under climax blast & ear slam
    sub_env = 0.20 + 0.42 * np.clip((t - 6.3) / 6.7, 0.0, 1.0) + 0.38 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=784..802) with 12ms tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.50 * SR) :] *= np.linspace(1.0, 0.0, int(0.50 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Dark Strings & Muted Brass Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
