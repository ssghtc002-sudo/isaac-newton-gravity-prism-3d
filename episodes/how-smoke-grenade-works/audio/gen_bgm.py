"""gen_bgm.py — Real FluidSynth D-Minor Tactical Military Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import smoke_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_smoke.ogg"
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
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 46]))]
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


def _compose_tactical_smoke_midi() -> bytes:
    """25.75s D-Minor / A-Phrygian Tactical Military Orchestral Score synced +/-0f to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, MR, TR, ST, HN, TB, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 46, 86, 108),  # Contrabass tactical D1=38 grounding pedal
        (CE, 42, 74, 84, 106),  # Cello pulsing mechanical striker & pressure ostinato
        (PZ, 45, 34, 78, 98),   # Pizzicato Strings crisp tactical ticking tension
        (MR, 12, 86, 74, 94),   # Marimba / crystalline dye-speck condensation shimmer
        (TR, 44, 30, 74, 96),   # Tremolo Strings chemical sublimation pressure build
        (ST, 48, 66, 84, 104),  # Full String Ensemble billowing colored dust wall sweep
        (HN, 60, 44, 92, 112),  # French Horns bold military brass motif
        (TB, 57, 80, 86, 108),  # Trombones heavy tactical weight
        (TM, 47, 50, 96, 120),  # Timpani pin/striker/vent eruption accents
        (TK, 116, 76, 94, 118), # Taiko billowing dust-wall impact hits
        (DR, 0,  64, 78, 102),  # GM Military Snare / Rimshot / Kick / Cymbal swells
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_strk, t_cut = ev_s("striker_snap"), ev_s("cutaway_open")
    t_chm, t_sub = ev_s("chem_burn_start"), ev_s("dye_sublimate")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_cnd, t_wll = ev_s("dust_condense_burst"), ev_s("smoke_wall_surge")
    t_blw = ev_s("wall_full_billow")

    # ── BEAT 1 (0.00–6.58s): Tactical Proving-Yard Hook — Crisp D-Minor Pulse (Zero Blast!) ──
    m.cc_ramp(ST, 11, 0.0, 6.50, 64, 100, 12)
    m.note(CB, 38, 0.0, 3.35, vel=98)   # D1 pedal
    m.note(CB, 36, 3.38, 3.16, vel=102) # C1 -> striker tension
    m.chord(ST, (50, 57, 62, 65), 0.0, 3.32, vel=82)
    m.chord(ST, (48, 55, 60, 64), 3.38, 3.14, vel=86)
    for i, hn_n in enumerate((62, 65, 69, 67, 64, 62)):
        m.note(HN, hn_n, 0.12 + i * 1.05, 0.92, vel=92)
    tc1, p = 0.08, 0
    while tc1 < 6.50:
        root = 50 if tc1 < 3.35 else 48
        m.note(PZ, root + (0, 7, 12, 7)[p % 4], tc1, 0.14, vel=92 if p % 4 == 0 else 74)
        if p % 2 == 0:
            m.note(DR, 37 if p % 4 == 0 else 42, tc1, 0.06, vel=82 if p % 4 == 0 else 64)
        tc1 += 0.20
        p += 1
    m.note(TM, 38, 0.06, 0.70, vel=102)
    m.note(TM, 38, t_strk, 0.72, vel=112)
    m.note(TK, 38, t_strk, 0.50, vel=106)

    # ── BEAT 2 (6.58–14.900s): Cool Chemical Burn & Dye Sublimation -> Accelerating Pressure Roll ──
    m.cc_ramp(TR, 11, 6.60, t_sil0 - 0.04, 68, 127, 18)
    m.cc_ramp(TB, 11, 6.60, t_sil0 - 0.04, 72, 124, 16)
    for t0, t1, bn, st_c, tb_c, hn_p in (
        (6.60, 10.48, 34, (46, 53, 58, 62), (34, 41, 46), 65),  # Bbmaj7 cutaway: sugar + oxidizer
        (10.48, 12.60, 36, (48, 55, 60, 64), (36, 43, 48), 67), # C5 dye vaporizes without charring
        (12.60, t_sil0 - 0.03, 33, (45, 46, 52, 57), (33, 40, 45, 52), 69),  # A-Phrygian plenum pressure!
    ):
        dur = max(0.15, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(ST, st_c, t0, dur, vel=92)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=96)
        m.chord(TB, tb_c, t0, dur * 0.85, vel=98)
        m.note(HN, hn_p, t0, dur, vel=106)
    tc2, q = 6.64, 0
    while tc2 < t_sil0 - 0.06:
        root = 34 if tc2 < 10.48 else (36 if tc2 < 12.60 else 33)
        step = 0.18 if tc2 < t_sub else 0.145
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.82, vel=106 if q % 4 == 0 else 86)
        if tc2 >= t_sub:
            m.note(MR, 69 + (0, 3, 7, 12, 7, 3)[q % 6], tc2, 0.14, vel=76)
        if q % 2 == 0:
            m.note(DR, 36 if q % 4 == 0 else 38, tc2, 0.06, vel=94 if q % 4 == 0 else 76)
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_cut, 34, 112), (t_chm, 34, 108), (t_sub, 36, 116)):
        m.note(TM, pt, ti, 0.72, vel=vi)
        m.note(TK, 38, ti, 0.52, vel=vi - 4)
    # Accelerating military snare + timpani + taiko roll slicing abruptly into EXACT 300ms silence at t_sil0!
    tr_t = t_sil0 - 2.25
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.25)) / 2.21
        vr = int(68 + 56 * (u ** 1.15))
        m.note(TM, 33 if int(u * 20) % 2 == 0 else 40, tr_t, 0.10, vel=vr)
        m.note(DR, 38, tr_t, 0.05, vel=min(126, vr + 2))
        if u > 0.22:
            m.note(TK, 38, tr_t, 0.10, vel=min(126, vr + 2))
        tr_t += 0.165 * (0.34 ** u)

    # ── BEAT 3 (15.200–21.10s): CLIMAX DROP — 4-Port Top Vent Eruption & Billions of Colored Dye Specks ──
    m.cc_ramp(TB, 11, t_sil1, 21.05, 127, 122, 12)
    m.cc_ramp(HN, 11, t_sil1, 21.05, 126, 122, 12)
    m.note(DR, 49, t_sil1, 2.20, vel=127)
    m.note(DR, 49, t_cnd, 1.90, vel=118)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_cnd, 38, (50, 57, 62, 65), 69),   # Dm explosive 4-port pressurized vapor jet rush!
        (t_cnd, 21.08, 34, (46, 53, 58, 62), 70),    # Bbmaj7 shimmering billions of condensed dye specks!
    ):
        dur = max(0.20, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=125)
        m.chord(ST, st_c, t0, dur, vel=120)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=124)
        m.note(HN, hn_p, t0, dur, vel=126)
    tc3, r = t_sil1, 0
    while tc3 < 21.02:
        root = 38 if tc3 < t_cnd else 34
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.13, vel=120 if r % 4 == 0 else 96)
        if tc3 >= t_cnd:
            m.note(MR, 74 + (0, 3, 7, 10, 12, 7)[r % 6], tc3, 0.16, vel=94 if r % 2 == 0 else 78)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=116 if r % 4 == 0 else 94)
        tc3 += 0.15
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 127), (t_cnd, 34, 124)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 38, ti, 0.72, vel=vi)

    # ── BEAT 4 (21.10–25.65s): Blinding Wall of Colored Dust — Sweeping Heroic Resolve (C -> D5) ──
    m.note(DR, 49, t_wll, 2.10, vel=122)
    m.note(DR, 49, t_blw, 2.50, vel=126)
    m.note(CB, 36, 21.12, 1.85, vel=122)
    m.chord(ST, (48, 55, 60, 64), 21.12, 1.85, vel=116)
    m.chord(TB, (36, 43, 48, 55), 21.12, 1.85, vel=120)
    m.note(HN, 67, t_wll, 1.75, vel=124)
    m.note(CB, 38, t_blw, 2.65, vel=126)
    m.chord(TB, (38, 45, 50, 57), t_blw, 2.60, vel=124)
    m.chord(ST, (50, 57, 62, 66), t_blw, 2.65, vel=122)  # Bold Picardy D-major sunlit smoke wall triumph!
    m.note(HN, 74, t_blw, 2.55, vel=126)
    m.note(TM, 38, t_blw, 1.10, vel=126)
    m.note(TK, 38, t_blw, 0.90, vel=125)
    for ch in (ST, HN, TB, CB, CE, PZ, MR, TR):
        m.cc_ramp(ch, 11, 24.30, C.DURATION_S - 0.08, 122, 10, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo concert-hall IR convolution (tight early reflections + crisp orchestral brass/string space)."""
    rng = np.random.default_rng(202629)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.8, 0.16, 0.40), (25.6, 0.34, 0.22), (33.5, 0.20, 0.34),
        (41.8, 0.28, 0.18), (50.6, 0.18, 0.26), (60.2, 0.21, 0.14), (71.0, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.020) / 0.036, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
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
            mid_p, raw_p, trim_p = Path(td) / "smoke.mid", Path(td) / "smoke.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_tactical_smoke_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.24)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Deep 36.71 Hz D1 tactical sub-foundation swelling cleanly into 4-port vent & smoke wall climax
    sub_env = 0.14 + 0.30 * np.clip((t - 6.6) / 7.5, 0.0, 1.0) + 0.56 * np.clip((t - t_sil1) / 1.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.016)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms (18f) TRUE DIGITAL SILENCE (peak == 0.00000 across bgm_silence_start..bgm_resume)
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
        f"[BGM] FluidR3_GM Tactical D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
