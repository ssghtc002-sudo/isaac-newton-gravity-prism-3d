"""gen_bgm.py — Real FluidSynth D-Major / B-Minor Soaring Aerial Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import parachute_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_parachute.ogg"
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


def _compose_parachute_aerial_midi() -> bytes:
    """29.0s D-Major / B-Minor High-Altitude Aerial Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, HP, TR, ST, HN, TB, CH, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 84, 104),  # Contrabass aerial gravity foundation (B0=35 / D1=38)
        (CE, 42, 74, 84, 106),  # Driving Cello 120-mph freefall ostinato
        (HP, 46, 52, 80, 102),  # Orchestral Harp sunlit air currents & slider shimmer
        (TR, 44, 34, 72, 92),   # Tremolo Strings 20-G danger & wind tension
        (ST, 48, 68, 82, 104),  # Full String Ensemble soaring sunlit canopy bloom
        (HN, 60, 42, 88, 108),  # French Horns airborne hero theme
        (TB, 57, 80, 80, 102),  # Trombones 20-G hazard & majestic bloom support
        (CH, 52, 64, 78, 100),  # Choir Aahs weightless 4-G sunlit glide
        (TM, 47, 46, 94, 118),  # Timpani aerodynamic punctuation
        (TK, 116, 76, 90, 114), # Taiko skydiving rush accents
        (DR, 0,  64, 74, 98),   # GM Snare / Kick / Cymbal
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_rip, t_pin = ev_s("ripcord_pull"), ev_s("curved_pin_pop")
    t_pil, t_bag = ev_s("pilot_chute_catch"), ev_s("main_bag_yank")
    t_20g, t_rpp = ev_s("twenty_g_shock_warn"), ev_s("fabric_rip_snap")
    t_sld, t_wpin = ev_s("slider_macro_lock"), ev_s("wind_pins_slider")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_psh, t_blm, t_gld = ev_s("slider_slides_down"), ev_s("canopy_bloom_wide"), ev_s("gentle_glide_settle")

    # ── BEAT 1 (0.00–9.40s): 120 MPH Freefall -> Ripcord -> Pilot Chute -> Main Bag Yank (B-Minor Kinetic Rush) ──
    m.cc_ramp(ST, 11, 0.0, 9.35, 70, 108, 14)
    for t0, t1, bn, st_c, hn_p in (
        (0.00, 3.38, 35, (59, 62, 66), 66),    # Bm high-altitude freefall rush
        (3.38, 6.76, 43, (55, 59, 62, 66), 67),# Gmaj7 pilot chute pops into roaring wind
        (6.76, 9.38, 38, (57, 62, 66, 69), 69),# D/A bridle yanks folded main canopy off back
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=100)
        m.chord(ST, st_c, t0, dur, vel=84)
        m.chord(TR, (st_c[0], st_c[1]), t0, dur, vel=72)
        m.note(HN, hn_p, t0 + 0.10, dur - 0.12, vel=98)
    b1_arp = (47, 54, 59, 54, 50, 54, 57, 54)
    tc, k = 0.08, 0
    while tc < 9.34:
        shift = 0 if tc < 3.38 else (-4 if tc < 6.76 else 3)
        m.note(CE, b1_arp[k % len(b1_arp)] + shift, tc, 0.14, vel=100 if k % 4 == 0 else 80)
        if k % 2 == 0:
            m.note(HP, 71 + (0, 2, 4, 7, 11, 7)[(k // 2) % 6], tc, 0.28, vel=76)
            m.note(DR, 36 if k % 4 == 0 else 37, tc, 0.06, vel=84 if k % 4 == 0 else 66)
        tc += 0.1667
        k += 1
    for ti, pt, vi in ((t_rip, 35, 108), (t_pin, 43, 114), (t_pil, 43, 110), (t_bag, 38, 118)):
        m.note(TM, pt, ti, 0.55, vel=vi)
        m.note(TK, 38, ti, 0.45, vel=vi - 4)

    # ── BEAT 2 (9.40–16.67s): Lethal 20-G Snap Warning -> Cloth Slider Secret Reveal ──
    # 2A (9.40–13.30s): Tense F# minor / G minor 20-G shock danger
    m.cc_ramp(TR, 11, 9.40, 13.28, 86, 118, 10)
    m.note(CB, 42, 9.40, 3.85, vel=112)
    m.chord(TR, (54, 57, 61, 66), 9.40, 3.85, vel=102)
    m.chord(TB, (42, 49, 54), 9.40, 3.60, vel=106)
    m.note(TM, 42, t_20g, 0.80, vel=126)
    m.note(TK, 38, t_20g, 0.65, vel=126)
    m.note(TM, 42, t_rpp, 0.60, vel=120)
    m.chord(TB, (42, 48, 54), t_20g, 1.35, vel=118)
    # 2B (13.30–16.67s): Clever engineering reveal — warm G-Lydian / D-Major Harp + Strings slider lock
    m.note(CB, 43, 13.30, 3.32, vel=96)
    m.chord(ST, (55, 59, 62, 66, 69), 13.30, 3.32, vel=88)
    m.note(HN, 66, 13.45, 1.50, vel=96)
    m.note(HN, 69, 15.05, 1.55, vel=100)
    tc2, q = 13.32, 0
    while tc2 < 16.62:
        m.note(HP, 67 + (0, 4, 7, 11, 14, 11)[q % 6], tc2, 0.34, vel=86 if q % 3 == 0 else 70)
        m.note(CE, 43 + (0, 7, 12, 7)[q % 4], tc2, 0.18, vel=88 if q % 4 == 0 else 72)
        tc2 += 0.20
        q += 1
    m.note(HP, 81, t_sld, 0.85, vel=102)

    # ── BEAT 3A (16.67–20.050s): Upward Wind Pins Slider High -> Accelerating Roll into EXACT 300ms Silence ──
    m.cc_ramp(TR, 11, 16.67, t_sil0 - 0.04, 84, 125, 14)
    m.cc_ramp(ST, 11, 16.67, t_sil0 - 0.04, 86, 124, 14)
    m.note(CB, 45, 16.67, t_sil0 - 16.71, vel=112)  # A1 dominant pedal building aerodynamic lift
    m.chord(ST, (57, 61, 64, 69), 16.67, t_sil0 - 16.71, vel=100)
    m.chord(TR, (57, 62, 64, 69), 16.67, t_sil0 - 16.71, vel=98)
    m.note(HN, 69, 16.80, t_sil0 - 16.86, vel=110)
    m.note(TM, 45, t_wpin, 0.55, vel=110)
    # Accelerating timpani + snare + taiko roll slicing abruptly into exact 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 2.30
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.30)) / 2.26
        vr = int(66 + 56 * (u ** 1.15))
        m.note(TM, 45 if int(u * 18) % 2 == 0 else 50, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(120, vr))
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.11, vel=min(124, vr + 2))
        tr_t += 0.18 * (0.34 ** u)

    # ── BEAT 3B & BEAT 4 (20.350–28.90s): SOARING D-MAJOR AERIAL BLOOM & GENTLE 4-G SUNLIT GLIDE ──
    m.cc_ramp(ST, 11, t_sil1, 27.60, 124, 114, 14)
    m.cc_ramp(HN, 11, t_sil1, 27.60, 124, 112, 14)
    m.cc_ramp(CH, 11, t_sil1, 27.60, 116, 112, 14)
    m.note(DR, 49, t_sil1, 2.00, vel=118)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_blm, 38, (50, 57, 62, 66, 69), 69),   # Dmaj9 slider releases down suspension lines!
        (t_blm,  28.60, 38, (50, 57, 62, 66, 74), 74),   # Soaring D-Major full 9-cell canopy bloom & glide!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=120)
        m.chord(ST, st_c, t0, dur, vel=114)
        m.chord(CH, (st_c[1], st_c[2], st_c[3]), t0, dur, vel=106)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, min(dur, 3.60), vel=114)
        m.note(HN, hn_p, t0, min(dur, 2.80), vel=122)
    m.note(HN, 69, t_gld, 2.40, vel=112)
    m.note(DR, 49, t_blm, 2.40, vel=122)
    for ti, pt, vi in ((t_sil1, 38, 124), (t_psh, 45, 118), (t_blm, 38, 126)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.65, vel=vi - 4)
    # Flowing Harp & Cello arpeggio shimmering into peaceful sunlit clouds
    tc3, r = t_sil1, 0
    arp_d = (62, 66, 69, 74, 78, 74, 69, 66)
    while tc3 < 27.80:
        m.note(HP, arp_d[r % len(arp_d)], tc3, 0.42, vel=92 if tc3 < t_gld else 76)
        if tc3 < t_gld:
            m.note(CE, 50 + (0, 7, 12, 7)[r % 4], tc3, 0.18, vel=102 if r % 4 == 0 else 84)
        tc3 += 0.22 if tc3 < t_gld else 0.30
        r += 1
    for ch in (ST, HN, TB, CH, CB, CE, HP):
        m.cc_ramp(ch, 11, 27.10, C.DURATION_S - 0.08, 112, 10, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm airy tail)."""
    rng = np.random.default_rng(202626)
    ir_n = int(1.70 * SR)
    t_ir = np.linspace(0.0, 1.70, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.6, 0.44, 0.18), (19.0, 0.16, 0.40), (26.2, 0.34, 0.22), (34.4, 0.20, 0.34),
        (43.1, 0.28, 0.18), (52.0, 0.18, 0.26), (61.5, 0.21, 0.14), (72.4, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.50) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "para.mid", Path(td) / "para.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_parachute_aerial_midi())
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

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 36.71 Hz D1 warm analog sub-foundation blooming cleanly on canopy open
    sub_env = 0.14 + 0.28 * np.clip((t - 4.0) / 8.0, 0.0, 1.0) + 0.56 * np.clip((t - t_sil1) / 1.4, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.016)[:, None]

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
        f"[BGM] FluidR3_GM Aerial D-Major/B-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
