"""gen_bgm.py — Real FluidSynth D-Minor Naval Electromagnetic Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import railgun_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_railgun.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 98) -> None:
        ev = [(1, bytes([0xB0 | ch, 7, vol & 0x7F])), (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 44]))]
        if ch != 9:
            ev.insert(0, (0, bytes([0xC0 | ch, prog & 0x7F])))
        for pr, msg in ev:
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 90) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 86) -> None:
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


def _compose_railgun_orchestral_midi() -> bytes:
    """32.0s D-Minor / A-Phrygian Naval Electromagnetic Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, CL, TR, ST, HN, TB, CH, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 46, 86, 108),  # Contrabass naval steel foundation (D1=38)
        (CE, 42, 74, 84, 106),  # Driving Cello 16th-note pulse-power ostinato
        (CL, 8,  56, 74, 96),   # Celesta crystalline high-voltage magnetic harmonics
        (TR, 44, 34, 72, 92),   # Tremolo Strings electromagnetic tension
        (ST, 48, 68, 78, 100),  # Full String Ensemble maritime grandeur
        (HN, 60, 42, 88, 108),  # French Horns naval motif
        (TB, 57, 82, 84, 106),  # Trombones heavy low-brass stabs
        (CH, 52, 64, 76, 98),   # Choir Aahs Lorentz launch & Mach-7 plasma swell
        (TM, 47, 48, 96, 120),  # Timpani naval barrage punctuation
        (TK, 116, 78, 94, 118), # Taiko massive armor-punch impacts
        (DR, 0,  64, 76, 100),  # GM Military Snare / Kick / Crash
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_lck, t_cut = ev_s("barrel_lock_hum"), ev_s("cutaway_open")
    t_cnt, t_arm = ev_s("contactor_slam"), ev_s("armature_arc_jump")
    t_ret, t_mag = ev_s("return_rail_complete"), ev_s("magnetic_rings_ignite")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_mch, t_p1, t_p3 = ev_s("mach7_plasma_crack"), ev_s("armor_plate1_punch"), ev_s("armor_plate3_punch")

    # ── BEAT 1 (0.00–4.20s): Destroyer EMRG Macro Hook & CNC Cutaway — D-Minor Naval Tension ──
    m.cc_ramp(TR, 11, 0.0, 4.15, 60, 98, 10)
    m.note(CB, 38, 0.0, 4.16, vel=100)  # D1 foundation
    m.chord(TR, (50, 57, 62), 0.0, 4.16, vel=84)
    m.chord(ST, (50, 53, 57), 0.0, 4.16, vel=74)
    for idx, hp in enumerate((57, 62, 60, 57)):
        m.note(HN, hp, 0.14 + idx * 0.98, 0.88, vel=94)
    b1_pat = (38, 45, 46, 45, 41, 43, 40, 45)
    tc, k = 0.06, 0
    while tc < 4.12:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.17, vel=98 if k % 4 == 0 else 78)
        if k % 2 == 0:
            m.note(DR, 37 if k % 4 == 2 else 36, tc, 0.07, vel=84 if k % 4 == 0 else 66)
        tc += 0.20
        k += 1
    m.note(TM, 38, t_lck, 0.65, vel=108)
    m.note(CL, 74, t_cut, 0.85, vel=88)

    # ── BEAT 2 (4.20–15.23s): 32-MJ Capacitor Dump -> Rail 1 -> Armature Sled -> Rail 2 Return ──
    m.cc_ramp(TR, 11, 4.20, 15.18, 76, 112, 16)
    for t0, t1, bn, tb_c, hn_p in (
        (4.20, 7.90, 34, (34, 41, 46), 58),    # Bb5 massive capacitor bank discharge
        (7.90, 11.10, 36, (36, 43, 48), 60),   # C5 current arcing across conductive sled
        (11.10, 15.20, 38, (38, 45, 50), 62),  # D5 return rail completes closed circuit
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.chord(TB, tb_c, t0, dur * 0.74, vel=96)
        m.note(HN, hn_p, t0, dur, vel=104)
    tc2, q = 4.20, 0
    while tc2 < 15.16:
        root = 34 if tc2 < 7.90 else (36 if tc2 < 11.10 else 38)
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.14, vel=106 if q % 4 == 0 else 84)
        if tc2 >= t_cnt:
            m.note(CL, 62 + (0, 7, 12, 15, 12, 7)[q % 6], tc2, 0.20, vel=84 if q % 3 == 0 else 66)
        if q % 2 == 0:
            m.note(DR, 38 if q % 4 == 2 else 36, tc2, 0.06, vel=92 if q % 4 == 0 else 74)
        tc2 += 0.1667
        q += 1
    for ti, pt, vi in ((t_cnt, 34, 124), (t_arm, 36, 118), (t_ret, 38, 120)):
        m.note(TM, pt, ti, 0.75, vel=vi)
        m.note(TK, 38, ti, 0.58, vel=vi)

    # ── BEAT 3A (15.23–20.317s): Crushing Magnetic Field Rings -> Accelerating Roll into EXACT 300ms Silence ──
    m.cc_ramp(TR, 11, 15.23, t_sil0 - 0.04, 90, 127, 16)
    m.cc_ramp(TB, 11, 15.23, t_sil0 - 0.04, 90, 126, 16)
    m.note(CB, 33, 15.23, t_sil0 - 15.27, vel=116)  # A0 Phrygian dominant pedal building magnetic tension
    m.chord(TR, (45, 46, 52, 57), 15.23, t_sil0 - 15.27, vel=108)
    m.chord(TB, (33, 40, 45, 50), 15.23, t_sil0 - 15.27, vel=112)
    m.note(HN, 58, 15.40, t_sil0 - 15.45, vel=112)
    m.note(TM, 33, t_mag, 0.65, vel=116)
    m.chord(CL, (69, 74, 81), t_mag, 0.55, vel=102)
    # Accelerating snare + timpani + taiko roll slicing abruptly into exact 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 2.65
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.65)) / 2.61
        vr = int(66 + 58 * (u ** 1.15))
        m.note(TM, 33 if int(u * 22) % 2 == 0 else 40, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(124, vr))
        if u > 0.22:
            m.note(TK, 38, tr_t, 0.11, vel=min(126, vr + 2))
        tr_t += 0.18 * (0.33 ** u)

    # ── BEAT 3B & 4A (20.617–29.10s): CLIMAX DROP — Lorentz Force Launch -> Mach-7 Plasma Flight ──
    m.cc_ramp(TB, 11, t_sil1, 29.08, 127, 126, 14)
    m.cc_ramp(HN, 11, t_sil1, 29.08, 126, 126, 14)
    m.cc_ramp(CH, 11, t_sil1, 29.08, 120, 127, 14)
    m.note(DR, 49, t_sil1, 1.90, vel=124)
    m.note(DR, 49, t_mch, 2.20, vel=126)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_mch, 38, (50, 57, 62, 65), 62),    # Dm crushing Lorentz launch down barrel!
        (t_mch, 26.86, 34, (46, 53, 58, 62), 65),     # Bbmaj7 Mach-7 vaporized copper plasma eruption!
        (26.86, 29.10, 36, (48, 55, 60, 64), 67),     # C5 rising supersonic approach over coastal bay!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=125)
        m.chord(ST, st_c, t0, dur, vel=118)
        m.chord(CH, st_c, t0, dur, vel=114)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=124)
        m.note(HN, hn_p, t0, dur, vel=126)
    tc3, r = t_sil1, 0
    while tc3 < 29.06:
        root = 38 if tc3 < t_mch else (34 if tc3 < 26.86 else 36)
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=122 if r % 4 == 0 else 100)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=116 if r % 4 == 0 else 94)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 127), (t_mch, 34, 127)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 38, ti, 0.72, vel=vi)

    # ── BEAT 4B (29.10–30.50s): Blistering Supersonic Armor Impact Stinger Finale! ──
    m.note(CB, 38, 29.10, 1.34, vel=127)
    m.chord(TB, (38, 45, 50, 53), 29.10, 1.34, vel=126)
    m.chord(ST, (50, 57, 62, 65), 29.10, 1.34, vel=122)
    m.chord(CH, (50, 57, 62), 29.10, 1.34, vel=120)
    m.note(HN, 62, t_p1, 0.65, vel=127)
    m.note(DR, 49, t_p1, 0.68, vel=126)
    m.note(DR, 49, t_p3, 0.50, vel=127)
    for ti, pt, vi in ((t_p1, 38, 127), (t_p3, 38, 127)):
        m.note(TM, pt, ti, 0.48, vel=vi)
        m.note(TK, 38, ti, 0.46, vel=vi)
    for ch in (ST, HN, TB, CH, CB, CE, CL):
        m.cc_ramp(ch, 11, C.DURATION_S - 0.18, C.DURATION_S - 0.02, 124, 16, 8)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.25) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202625)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.6, 0.44, 0.18), (18.9, 0.16, 0.40), (25.8, 0.34, 0.22), (33.5, 0.20, 0.34),
        (42.0, 0.28, 0.18), (50.8, 0.18, 0.26), (59.9, 0.21, 0.14), (70.8, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3900.0 / (SR * 0.5), btype="low")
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
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "railgun.mid", Path(td) / "railgun.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_railgun_orchestral_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.25)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 36.71 Hz D1 analog sub-foundation swelling cleanly into Lorentz launch & armor punch
    sub_env = 0.14 + 0.34 * np.clip((t - 4.2) / 9.0, 0.0, 1.0) + 0.52 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.017)[:, None]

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
    mute[-int(0.16 * SR) :] *= np.linspace(1.0, 0.0, int(0.16 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Naval D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
