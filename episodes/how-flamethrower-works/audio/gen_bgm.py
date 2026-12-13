"""gen_bgm.py — Real FluidSynth Dark Industrial Strings, Deep Brass & Timpani Score (<= 330 lines)."""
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

import flamethrower_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_flamethrower_works.ogg"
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
            (4, bytes([0xB0 | ch, 91, 46])),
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


def _compose_industrial_inferno_midi() -> bytes:
    """28.0s C-minor / C-Phrygian Dark Industrial Strings, Deep Brass & Timpani score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TB, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 50, 82, 102),  # Contrabass dark pedal
        (CE, 42, 74, 80, 100),  # Cello industrial ostinato
        (TR, 44, 38, 66, 86),   # Tremolo strings (pressure tension)
        (ST, 49, 70, 68, 88),   # Slow string ensemble (dark twilight swell)
        (HN, 60, 44, 78, 96),   # French horns
        (TB, 58, 60, 78, 96),   # Tuba deep industrial brass
        (BR, 61, 82, 76, 94),   # Brass section (fire climax)
        (TM, 47, 46, 90, 118),  # Timpani
        (TK, 116, 78, 88, 114), # War Taiko
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_clk, t_n2, t_pk = ev_s("valve_clack"), ev_s("nitrogen_valve_open"), ev_s("nitrogen_push_peak")
    t_gel, t_vlv = ev_s("gel_reveal"), ev_s("valve_open")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_ign, t_arc, t_spl, t_clg = ev_s("muzzle_ignite"), ev_s("arc_apex"), ev_s("concrete_splash"), ev_s("gel_cling_burn")

    # ── BEAT 1 (0.00–4.08s): Hook Mystery — Low C1 Industrial Pulse & Dark Tremolo Strings ──
    m.cc_ramp(TR, 11, 0.0, 4.05, 56, 92, 10)
    m.cc_ramp(HN, 11, 0.3, 4.05, 66, 96, 10)
    m.note(CB, 36, 0.0, 4.04, vel=100)
    m.note(TB, 36, 0.0, 4.04, vel=94)
    m.chord(TR, (48, 55, 60, 63), 0.0, 4.04, vel=82)  # Cm dark bed
    m.note(HN, 48, 0.35, 3.55, vel=90)
    b1_pat = (36, 43, 44, 43, 39, 41, 37, 43)  # C-Phrygian brooding cellos
    tc, k = 0.25, 0
    while tc < 4.02:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.20, vel=98 if k % 4 == 0 else 76)
        tc += 0.25
        k += 1
    for ti, pt, vi in ((0.30, 36, 96), (t_clk, 36, 114), (2.50, 37, 102)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, 38, ti, 0.55, vel=vi)

    # ── BEAT 2 (4.08–11.90s): Nitrogen Pressure Build & Sealed Zero-Oxygen Tension ──
    m.cc_ramp(TR, 11, 4.08, 11.86, 80, 110, 14)
    m.cc_ramp(ST, 11, 4.08, 11.86, 74, 104, 14)
    m.cc_ramp(HN, 11, 4.08, 11.86, 82, 110, 14)
    for t0, t1, bn, br_c, hn_p in (
        (4.08, 8.60, 36, (36, 43, 48, 51), 55),  # Cm nitrogen pressurization
        (8.60, 11.88, 32, (32, 39, 44, 48), 51), # Abmaj7/Ab dark sealed tank resolve
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=106)
        m.note(TB, bn, t0, dur, vel=100)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=92)
        m.chord(ST, br_c, t0, dur, vel=88)
        m.note(HN, hn_p, t0 + 0.15, dur - 0.20, vel=98)
    tc2, q = 4.08, 0
    while tc2 < 11.82:
        root = 36 if tc2 < 8.60 else 32
        m.note(CE, root + (0, 7, 12, 8)[q % 4], tc2, 0.19, vel=102 if q % 4 == 0 else 80)
        tc2 += 0.22
        q += 1
    for ti, pt, vi in ((t_n2, 36, 112), (t_pk, 43, 116), (ev_s("zero_o2_seal"), 32, 108)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, 38, ti, 0.55, vel=vi)

    # ── BEAT 3A (11.90–18.20s): Sticky Gel Reveal & Barrel Valve Crescendo -> 300ms Silence ──
    m.cc_ramp(TR, 11, 11.90, t_sil0 - 0.04, 92, 126, 16)
    m.cc_ramp(BR, 11, 11.90, t_sil0 - 0.04, 84, 124, 16)
    m.cc_ramp(HN, 11, 11.90, t_sil0 - 0.04, 90, 122, 16)
    for t0, t1, bn, br_c in (
        (11.90, 15.35, 34, (34, 41, 46, 53)),          # Bb5 sticky gel weight
        (15.35, 16.95, 37, (37, 43, 49, 55)),          # Db Phrygian barrel surge
        (16.95, t_sil0 - 0.04, 31, (31, 38, 43, 50)),  # G7/G suspended ignition crunch
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=114)
        m.note(TB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=104)
        m.chord(BR, br_c, t0, dur, vel=108)
        m.note(HN, bn + 24, t0, dur, vel=106)
    tc3, r = 11.90, 0
    while tc3 < t_sil0 - 0.06:
        root = 34 if tc3 < 15.35 else (37 if tc3 < 16.95 else 31)
        step = 0.1667 if tc3 < 15.35 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, step * 0.84, vel=min(122, 90 + int((tc3 - 11.9) * 5.0)))
        tc3 += step
        r += 1
    for ti, pt, vi in ((t_gel, 34, 110), (t_vlv, 37, 118)):
        m.note(TM, pt, ti, 0.70, vel=vi)
        m.note(TK, 38, ti, 0.52, vel=vi)
    # Accelerating timpani + war-taiko roll straight into the exact 300ms digital silence at 18.20s!
    tr_t = 16.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 16.10) / max(0.1, t_sil0 - 16.14)
        vr = int(72 + 52 * (u ** 1.15))
        m.note(TM, 36 if int(u * 18) % 2 == 0 else 43, tr_t, 0.11, vel=vr)
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.13, vel=min(124, vr + 2))
        tr_t += 0.20 * (0.34 ** u)

    # ── BEAT 3B + BEAT 4 (18.50–27.85s): MUZZLE IGNITION CLIMAX, 100-FT ARC & CONCRETE PAYOFF ──
    m.cc_ramp(BR, 11, t_sil1, 26.80, 122, 112, 14)
    m.cc_ramp(HN, 11, t_sil1, 26.80, 124, 116, 14)
    m.cc_ramp(ST, 11, t_sil1, 26.80, 114, 106, 14)
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, 21.30, 36, (36, 43, 48, 55, 60), 60),  # Thunderous C5 muzzle ignition inferno
        (21.30, 24.55, 32, (32, 39, 44, 51, 56), 56),   # Ab5 soaring 100-ft wind-slicing arc
        (24.55, 27.80, 36, (36, 43, 48, 55, 60), 60),   # C5 concrete impact & relentless burning cling!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=122)
        m.note(TB, bn, t0, dur, vel=118)
        m.chord(BR, br_c, t0, dur, vel=120)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=120)
    tc4, s = t_sil1, 0
    while tc4 < 27.30:
        root = 36 if (tc4 < 21.30 or tc4 >= 24.55) else 32
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, 0.14, vel=114 if s % 4 == 0 else 94)
        tc4 += 0.1667
        s += 1
    for ti, pt, pk, vi in (
        (t_sil1, 36, 38, 126), (t_ign, 43, 40, 122),
        (t_arc, 32, 38, 118), (t_spl, 36, 38, 126), (t_clg, 36, 40, 116),
    ):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.70, vel=vi)
    for ch in (BR, HN, ST, CB, TB, CE):
        m.cc_ramp(ch, 11, 26.80, C.DURATION_S - 0.10, 112, 16, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + dark diffused tail)."""
    rng = np.random.default_rng(202609)
    ir_n = int(1.70 * SR)
    t_ir = np.linspace(0.0, 1.70, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.8, 0.16, 0.40), (26.1, 0.34, 0.22), (34.0, 0.20, 0.34),
        (42.2, 0.28, 0.18), (51.0, 0.18, 0.26), (60.5, 0.21, 0.14), (71.2, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3600.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.55) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "flame.mid", Path(td) / "flame.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_industrial_inferno_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.28)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under gel surge & roaring inferno
    sub_env = 0.20 + 0.40 * np.clip((t - 11.9) / 6.3, 0.0, 1.0) + 0.45 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=1092..1110) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.45 * SR) :] *= np.linspace(1.0, 0.0, int(0.45 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Dark Industrial Strings & Brass (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
