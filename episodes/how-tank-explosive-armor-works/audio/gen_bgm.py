"""gen_bgm.py — Real FluidSynth D-Minor Heavy Armored Warfare Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import era_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_era.ogg"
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
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 40]))]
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


def _compose_era_armor_midi() -> bytes:
    """30.0s D-Minor / A-Phrygian Heavy Armored Warfare Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TU, TR, ST, HN, TB, CH, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 46, 86, 108),  # Contrabass heavy armor foundation (D1=38)
        (CE, 42, 74, 84, 106),  # Driving Cello ballistic ostinato
        (TU, 58, 56, 82, 104),  # Tuba / Low Armored Brass weight
        (TR, 44, 34, 72, 92),   # Tremolo Strings incoming-missile tension
        (ST, 48, 68, 78, 100),  # Full String Ensemble
        (HN, 60, 40, 88, 108),  # French Horns military armor motif
        (TB, 57, 82, 84, 106),  # Trombones heavy tactical stabs
        (CH, 52, 64, 74, 96),   # Choir Aahs counter-explosion climax swell
        (TM, 47, 48, 98, 122),  # Timpani ballistic punctuation
        (TK, 116, 76, 94, 118), # Taiko heavy armor hits
        (DR, 0,  64, 78, 102),  # GM Military Snare / Kick / Crash
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_rpg, t_fir, t_ord = ev_s("rpg_incoming_whine"), ev_s("copper_spear_fire"), ev_s("ordinary_armor_pierce")
    t_era, t_cut = ev_s("era_bricks_reveal"), ev_s("cutaway_open")
    t_prc, t_sil0, t_sil1 = ev_s("outer_plate_pierce"), ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_fly, t_chp = ev_s("flyer_plates_launch"), ev_s("copper_jet_chop")
    t_spl, t_rev = ev_s("hull_fragment_splatter"), ev_s("intact_hull_reveal")

    # ── BEAT 1 (0.00–7.97s): Incoming RPG & Mach-25 Copper Spear vs Ordinary Steel — Urgent D-Minor Drive ──
    m.cc_ramp(TR, 11, 0.0, 7.90, 62, 104, 14)
    for t0, t1, bn, tb_c, hn_p in (
        (0.00, 4.44, 38, (38, 45, 50), 62),    # Dm incoming RPG & Mach-25 spear hook
        (4.44, 7.94, 34, (34, 41, 46), 58),    # Bb5 razor-thin jet slicing ordinary steel
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=102)
        m.note(TU, bn, t0, dur * 0.78, vel=92)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.chord(TB, tb_c, t0, dur * 0.72, vel=94)
        m.note(HN, hn_p, t0 + 0.14, dur - 0.18, vel=98)
    tc1, k = 0.06, 0
    b1_pat = (38, 45, 46, 45, 41, 43, 40, 45)
    while tc1 < 7.90:
        shift = 0 if tc1 < 4.44 else -4
        m.note(CE, b1_pat[k % len(b1_pat)] + shift, tc1, 0.15, vel=100 if k % 4 == 0 else 80)
        if k % 2 == 0:
            m.note(DR, 36 if k % 4 == 0 else 38, tc1, 0.06, vel=88 if k % 4 == 0 else 68)
        tc1 += 0.1875
        k += 1
    m.note(TM, 38, t_rpg, 0.65, vel=112)
    m.note(TM, 38, t_fir, 0.70, vel=116)
    m.note(TK, 38, t_ord, 0.65, vel=120)

    # ── BEAT 2 (7.98–15.00s): Angled ERA Bricks & Steel-Explosive-Steel Cutaway — Tactical C-Minor / A-Phrygian ──
    m.cc_ramp(TR, 11, 7.98, 14.95, 76, 112, 14)
    for t0, t1, bn, st_c, hn_p in (
        (7.98, 11.48, 36, (48, 55, 60), 60),   # C5 bolted angled ERA armor reveal
        (11.48, 14.96, 33, (45, 52, 57), 64),  # A-Phrygian internal sandwich cutaway tension
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.note(TU, bn, t0, dur * 0.70, vel=96)
        m.chord(ST, st_c, t0, dur, vel=86)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.note(HN, hn_p, t0, dur, vel=104)
    tc2, q = 7.98, 0
    while tc2 < 14.94:
        root = 36 if tc2 < 11.48 else 33
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.14, vel=106 if q % 4 == 0 else 84)
        if q % 2 == 0:
            m.note(DR, 36 if q % 4 == 0 else 37, tc2, 0.06, vel=92 if q % 4 == 0 else 72)
        tc2 += 0.1667
        q += 1
    m.note(TM, 36, t_era, 0.75, vel=118)
    m.note(TM, 33, t_cut, 0.75, vel=114)

    # ── BEAT 3A (15.00–16.350s): Spear Pierces Outer Plate -> Accelerating Roll into EXACT 300ms Silence ──
    m.cc_ramp(TR, 11, 15.00, t_sil0 - 0.03, 94, 127, 10)
    m.cc_ramp(TB, 11, 15.00, t_sil0 - 0.03, 96, 126, 10)
    m.note(CB, 33, 15.00, t_sil0 - 15.04, vel=118)  # A0 Phrygian dominant pedal building blast dread
    m.chord(TR, (45, 46, 52, 57), 15.00, t_sil0 - 15.04, vel=110)
    m.chord(TB, (33, 40, 45, 50), 15.00, t_sil0 - 15.04, vel=114)
    m.note(TM, 33, t_prc, 0.40, vel=122)
    # Accelerating military snare + timpani + taiko roll slicing abruptly into exact 300ms silence at t_sil0!
    tr_t = 14.20
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 14.20) / max(0.2, (t_sil0 - 0.04) - 14.20)
        vr = int(70 + 55 * (u ** 1.15))
        m.note(TM, 33 if int(u * 20) % 2 == 0 else 40, tr_t, 0.10, vel=vr)
        m.note(DR, 38, tr_t, 0.05, vel=min(124, vr))
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.10, vel=min(126, vr + 2))
        tr_t += 0.17 * (0.34 ** u)

    # ── BEAT 3B-3C (16.650–25.40s): CLIMAX DROP — ERA Counter-Blast & Sideways Steel Flyer-Plate Chop ──
    m.cc_ramp(TB, 11, t_sil1, 25.36, 126, 120, 14)
    m.cc_ramp(HN, 11, t_sil1, 25.36, 124, 120, 14)
    m.cc_ramp(CH, 11, t_sil1, 25.36, 118, 124, 14)
    m.note(DR, 49, t_sil1, 1.90, vel=124)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, 21.74, 38, (50, 57, 62, 65), 62),   # Dm explosive counter-blast & flying steel plates!
        (21.74, 25.36, 34, (46, 53, 58, 62), 65),    # Bbmaj7 continuous sideways steel chopping spear!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=125)
        m.note(TU, bn, t0, dur, vel=118)
        m.chord(ST, st_c, t0, dur, vel=118)
        m.chord(CH, st_c, t0, dur, vel=110)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=124)
        m.note(HN, hn_p, t0, dur, vel=124)
    tc3, r = t_sil1, 0
    while tc3 < 25.32:
        root = 38 if tc3 < 21.74 else 34
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=120 if r % 4 == 0 else 98)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=114 if r % 4 == 0 else 92)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 127), (t_fly, 38, 126), (t_chp, 34, 126)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.65, vel=vi)

    # ── BEAT 4 (25.42–29.88s): Harmless Splatter & Intact Main Tank Hull Triumphant Resolve ──
    m.note(DR, 49, t_spl, 2.00, vel=120)
    m.note(CB, 38, 25.42, 4.30, vel=122)
    m.note(TU, 38, 25.42, 4.10, vel=114)
    m.chord(TB, (38, 45, 50, 54), 25.42, 4.10, vel=118)  # D-Major Picardy triumphant intact armor resolve!
    m.chord(ST, (50, 57, 62, 66), 25.42, 4.20, vel=114)
    m.chord(CH, (50, 57, 62), 25.42, 4.00, vel=108)
    m.note(HN, 62, t_spl, 1.80, vel=120)
    m.note(HN, 66, t_rev, 2.10, vel=118)
    for ti, pt, vi in ((t_spl, 38, 124), (t_rev, 38, 122)):
        m.note(TM, pt, ti, 1.00, vel=vi)
        m.note(TK, 38, ti, 0.75, vel=vi)
    for ch in (ST, HN, TB, TU, CH, CB, CE):
        m.cc_ramp(ch, 11, 28.10, C.DURATION_S - 0.08, 116, 12, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202624)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.6, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.7, 0.21, 0.14), (69.2, 0.14, 0.19),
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
            mid_p, raw_p, trim_p = Path(td) / "era.mid", Path(td) / "era.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_era_armor_midi())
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
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 36.71 Hz D1 analog sub-foundation swelling cleanly into ERA counter-detonation
    sub_env = 0.14 + 0.34 * np.clip((t - 5.0) / 8.0, 0.0, 1.0) + 0.52 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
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
        f"[BGM] FluidR3_GM Armored D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
