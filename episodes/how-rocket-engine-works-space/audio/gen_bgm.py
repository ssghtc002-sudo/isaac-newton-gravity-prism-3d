"""gen_bgm.py — Real FluidSynth C-Minor Orbital Aerospace Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import rocket_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_rocket.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 78, expr: int = 98) -> None:
        ev = [(1, bytes([0xB0 | ch, 7, vol & 0x7F])), (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 52]))]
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


def _compose_orbital_rocket_midi() -> bytes:
    """32.5s C-Minor / G-Phrygian Orbital Aerospace Orchestral Score synced +/-0f to C.EV."""
    m = _MidiScore()
    CB, CE, HP, CL, TR, ST, HN, TB, CH, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 86, 108),  # Contrabass deep orbital vacuum pedal (C1=36)
        (CE, 42, 72, 82, 104),  # Cello pulsing turbopump / propellant ostinato
        (HP, 46, 36, 76, 96),   # Orchestral Harp weightless orbital arpeggios
        (CL, 8,  86, 72, 92),   # Celesta crystalline -183C cryogenic frost shimmer
        (TR, 44, 32, 70, 92),   # Tremolo Strings pressurized chamber tension
        (ST, 48, 66, 82, 102),  # Full String Ensemble cosmic Earth-horizon majesty
        (HN, 60, 44, 90, 110),  # French Horns heroic spaceflight motif
        (TB, 57, 80, 84, 106),  # Trombones heavy main-engine brass weight
        (CH, 52, 64, 78, 100),  # Choir Aahs celestial orbital vacuum awe
        (TM, 47, 50, 96, 120),  # Timpani ignition & Newton's 3rd Law hits
        (TK, 116, 76, 94, 118), # Taiko thrust-dome shockwave punctuation
        (DR, 0,  64, 74, 98),   # GM Snare / Kick / Cymbal swells
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_cut, t_cryo = ev_s("cutaway_open"), ev_s("cryo_valve_hiss")
    t_lox, t_pmp = ev_s("lox_frost_boil"), ev_s("turbopump_spool")
    t_ign, t_thr = ev_s("chamber_ignite_3300c"), ev_s("throat_choke_squeeze")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_rec, t_vac = ev_s("newton_recoil_surge"), ev_s("vacuum_peak_thrust")

    # ── BEAT 1 (0.00–3.53s): Deep Orbital Space Hook — Weightless C-Minor Vastness ──
    m.cc_ramp(ST, 11, 0.0, 3.50, 62, 98, 10)
    m.note(CB, 36, 0.0, 3.50, vel=100)  # C1 orbital pedal
    m.chord(ST, (48, 55, 60, 63), 0.0, 3.50, vel=84)
    m.chord(CH, (60, 67, 72), 0.0, 3.45, vel=72)
    for i, hp_n in enumerate((60, 67, 72, 75, 72, 67, 63, 67, 70, 74, 70, 67)):
        m.note(HP, hp_n, 0.06 + i * 0.28, 0.65, vel=78)
    for i, hn_n in enumerate((60, 63, 67, 62)):
        m.note(HN, hn_n, 0.10 + i * 0.85, 0.80, vel=94)
    m.note(TM, 36, 0.08, 0.80, vel=104)

    # ── BEAT 2 (3.53–16.07s): Cryo Tanks (-183C LOX) & 36,000 RPM Turbopump Drive ──
    m.cc_ramp(TR, 11, 3.53, 16.02, 66, 112, 18)
    for t0, t1, bn, st_c, tb_c, hn_p in (
        (3.53, 7.70, 36, (48, 55, 60, 63), (36, 43, 48), 60),    # Cm CNC fairing open -> twin tanks
        (7.70, 12.00, 32, (44, 51, 56, 60), (32, 39, 44), 63),   # Abmaj7 icy -183C LOX frost wonder
        (12.00, 16.05, 39, (51, 58, 63, 67), (39, 46, 51), 67),  # Eb5 turbopump spooling momentum
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(ST, st_c, t0, dur, vel=88)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.chord(TB, tb_c, t0, dur * 0.72, vel=92)
        m.note(HN, hn_p, t0, dur, vel=102)
    tc2, q = 3.56, 0
    while tc2 < 16.00:
        root = 36 if tc2 < 7.70 else (32 if tc2 < 12.00 else 39)
        step = 0.22 if tc2 < t_pmp else 0.1667  # Cello ostinato accelerates when turbopumps spool!
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.82, vel=104 if q % 4 == 0 else 82)
        if tc2 >= t_lox and tc2 < t_pmp:
            m.note(CL, 72 + (0, 3, 7, 12, 7, 3)[q % 6], tc2, 0.35, vel=78 if q % 2 == 0 else 62)
        elif tc2 >= t_pmp:
            m.note(HP, 63 + (0, 7, 12, 15)[q % 4], tc2, 0.22, vel=82)
        if q % 2 == 0:
            m.note(DR, 36 if q % 4 == 0 else 37, tc2, 0.07, vel=90 if q % 4 == 0 else 72)
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_cut, 36, 114), (t_cryo, 36, 108), (t_lox, 32, 116), (t_pmp, 39, 122)):
        m.note(TM, pt, ti, 0.75, vel=vi)
        m.note(TK, 36, ti, 0.55, vel=vi - 4)

    # ── BEAT 3A (16.07–20.400s): 3,300C Pressurized Chamber -> Accelerating Roll into EXACT 300ms Silence ──
    m.cc_ramp(TR, 11, 16.07, t_sil0 - 0.04, 88, 127, 16)
    m.cc_ramp(TB, 11, 16.07, t_sil0 - 0.04, 88, 126, 16)
    m.note(CB, 31, 16.07, t_sil0 - 16.11, vel=118)  # G0 dominant pedal building immense chamber pressure
    m.chord(TR, (43, 44, 50, 55), 16.07, t_sil0 - 16.11, vel=108)
    m.chord(TB, (31, 38, 43, 50), 16.07, t_sil0 - 16.11, vel=112)
    m.note(HN, 62, 16.15, t_sil0 - 16.20, vel=114)
    m.note(TM, 31, t_ign, 0.75, vel=122)
    m.note(TK, 36, t_thr, 0.65, vel=118)
    # Accelerating timpani + snare + taiko pressure roll slicing abruptly into exact 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 2.60
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.60)) / 2.56
        vr = int(66 + 58 * (u ** 1.15))
        m.note(TM, 31 if int(u * 22) % 2 == 0 else 38, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(124, vr))
        if u > 0.20:
            m.note(TK, 36, tr_t, 0.11, vel=min(126, vr + 2))
        tr_t += 0.175 * (0.33 ** u)

    # ── BEAT 3B & 4A (20.700–27.90s): CLIMAX DROP — 7,000+ MPH Supersonic Bell & Newton's 3rd Law Recoil ──
    m.cc_ramp(TB, 11, t_sil1, 27.85, 127, 122, 14)
    m.cc_ramp(HN, 11, t_sil1, 27.85, 126, 122, 14)
    m.cc_ramp(CH, 11, t_sil1, 27.85, 118, 126, 14)
    m.note(DR, 49, t_sil1, 2.20, vel=126)
    m.note(DR, 49, t_rec, 2.20, vel=124)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_rec, 36, (48, 55, 60, 63), 67),   # Cm roaring supersonic bell expansion past 7,000 mph!
        (t_rec, 27.88, 32, (44, 51, 56, 60), 68),    # Abmaj7 soaring Newton's 3rd Law vacuum recoil!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=125)
        m.chord(ST, st_c, t0, dur, vel=120)
        m.chord(CH, st_c, t0, dur, vel=114)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=124)
        m.note(HN, hn_p, t0, dur, vel=126)
    tc3, r = t_sil1, 0
    while tc3 < 27.82:
        root = 36 if tc3 < t_rec else 32
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=120 if r % 4 == 0 else 98)
        m.note(HP, root + 24 + (0, 7, 12, 15)[r % 4], tc3, 0.24, vel=86)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=114 if r % 4 == 0 else 92)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 36, 127), (t_rec, 32, 126)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, 36, ti, 0.78, vel=vi)

    # ── BEAT 4B (27.90–32.35s): Pure Vacuum Superiority — Soaring Earth-Horizon Resolve (Eb -> C5) ──
    m.note(DR, 49, t_vac, 2.50, vel=124)
    m.note(CB, 36, 27.90, 4.45, vel=124)
    m.chord(TB, (36, 43, 48, 55), 27.90, 4.30, vel=120)
    m.chord(ST, (48, 55, 60, 64), 27.90, 4.40, vel=118)  # Triumphant Picardy C-major orbital horizon glow!
    m.chord(CH, (60, 67, 72, 76), 27.90, 4.30, vel=116)
    m.note(HN, 67, t_vac, 2.10, vel=124)
    m.note(HN, 72, t_vac + 2.15, 2.20, vel=122)
    m.note(TM, 36, t_vac, 1.15, vel=126)
    m.note(TK, 36, t_vac, 0.90, vel=124)
    for ch in (ST, HN, TB, CH, CB, CE, HP, CL):
        m.cc_ramp(ch, 11, 30.80, C.DURATION_S - 0.08, 120, 10, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm cosmic diffused tail)."""
    rng = np.random.default_rng(202628)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (12.2, 0.44, 0.18), (19.6, 0.16, 0.40), (26.4, 0.34, 0.22), (34.8, 0.20, 0.34),
        (43.2, 0.28, 0.18), (52.4, 0.18, 0.26), (62.0, 0.21, 0.14), (73.5, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 80.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.45) * np.clip((t_ir - 0.022) / 0.038, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "rocket.mid", Path(td) / "rocket.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_orbital_rocket_midi())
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

    # Deep 32.70 Hz C1 orbital sub-foundation swelling cleanly into supersonic bell & Earth-horizon payoff
    sub_env = 0.16 + 0.30 * np.clip((t - 3.6) / 10.0, 0.0, 1.0) + 0.54 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.017)[:, None]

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
    mute[-int(0.55 * SR) :] *= np.linspace(1.0, 0.0, int(0.55 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Orbital C-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
