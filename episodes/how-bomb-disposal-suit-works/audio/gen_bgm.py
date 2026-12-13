"""gen_bgm.py — Real FluidSynth Industrial-Heroic E-Minor/B-Phrygian EOD Orchestral Score (<= 345 lines)."""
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

import eod_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_bomb_disposal_suit_works.ogg"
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


def _compose_eod_industrial_midi() -> bytes:
    """32.0s E-Minor / B-Phrygian Tense Industrial-Heroic EOD Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TB, BR, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 80, 102),  # Contrabass heavy industrial floor
        (CE, 42, 74, 82, 104),  # Driving Cello 16th/8th tactical pulse
        (TR, 44, 36, 68, 88),   # Tremolo strings explosive tension
        (ST, 48, 66, 74, 94),   # Heroic String Ensemble
        (HN, 60, 42, 84, 104),  # French Horns (EOD stoic hero motif)
        (TB, 57, 80, 74, 96),   # Trombone heavy low-brass stabs
        (BR, 61, 78, 76, 94),   # Full Brass Section
        (TM, 47, 46, 92, 118),  # Timpani blast punctuation
        (TK, 116, 76, 86, 114), # Industrial Taiko impact
        (DR, 0,  64, 72, 96),   # GM Military Snare / Kick / Crash
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_det, t_nmx, t_kev = ev_s("blast_detonation"), ev_s("nomex_flash_block"), ev_s("kevlar_shrapnel_catch")
    t_vis, t_chs, t_hid = ev_s("visor_shard_ricochet"), ev_s("chest_plate_deflect"), ev_s("hidden_threat_swell")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_pas, t_lng, t_ear = ev_s("pressure_wave_pass"), ev_s("lung_squeeze_peak"), ev_s("eardrum_rupture_ring")
    t_rob = ev_s("robot_standoff_cut")

    # ── BEAT 1 (0.00–8.50s): 80-lb Armor Strapping & Live Detonation Flash — E-Minor Tactical Pulse ──
    m.cc_ramp(TR, 11, 0.0, 8.45, 62, 104, 14)
    m.cc_ramp(HN, 11, 0.2, 8.45, 76, 108, 14)
    for t0, t1, bn, hn_mel in (
        (0.0, 4.55, 40, (52, 59, 64)),  # Em heavy armored walk
        (4.55, 8.50, 36, (55, 59, 62)), # Cmaj7 blistering detonation heat
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=102)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.chord(ST, (bn + 12, bn + 15, bn + 19), t0, dur, vel=76)
        for idx, hp in enumerate(hn_mel):
            m.note(HN, hp, t0 + 0.25 + idx * 1.25, 1.10, vel=94)
    b1_pat = (40, 47, 48, 47, 43, 45, 42, 47)
    tc, k = 0.16, 0
    while tc < 8.42:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=102 if k % 4 == 0 else 80)
        if k % 2 == 0:
            m.note(DR, 38 if k % 4 == 2 else 36, tc, 0.08, vel=84 if k % 4 == 0 else 66)
        tc += 0.22
        k += 1
    for ti, pt, vi in ((t_det, 40, 124), (t_nmx, 36, 112)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 40, ti, 0.65, vel=vi)
    m.chord(TB, (40, 47, 52), t_det, 1.50, vel=108)

    # ── BEAT 2 (8.50–16.80s): Woven Kevlar Shrapnel Catch & Visor/Plate Deflection — Tight Precision ──
    m.cc_ramp(TR, 11, 8.50, 16.75, 88, 114, 14)
    m.cc_ramp(BR, 11, 8.50, 16.75, 82, 112, 14)
    for t0, t1, bn, br_c, hn_p in (
        (8.50, 12.35, 38, (38, 45, 50, 54), 59),  # D5 Kevlar ballistic catch
        (12.35, 16.80, 40, (40, 47, 52, 55), 64), # Em visor & angled plate deflection
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=94)
        m.chord(BR, br_c, t0, dur, vel=100)
        m.note(HN, hn_p, t0, dur, vel=104)
    tc2, q = 8.50, 0
    while tc2 < 16.74:
        root = 38 if tc2 < 12.35 else 40
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.145, vel=106 if q % 4 == 0 else 86)
        if q % 2 == 0:
            m.note(DR, 38 if q % 4 == 2 else 36, tc2, 0.06, vel=90 if q % 4 == 0 else 72)
        tc2 += 0.1667
        q += 1
    for ti, pt, vi in ((t_kev, 38, 118), (t_vis, 40, 116), (t_chs, 40, 120)):
        m.note(TM, pt, ti, 0.60, vel=vi)
        m.note(TK, 40, ti, 0.48, vel=vi)

    # ── BEAT 3A (16.80–20.35s): Hidden Threat Buildup -> EXACT 300ms 0.00000 Digital Silence ──
    m.cc_ramp(TR, 11, t_hid, t_sil0 - 0.04, 94, 126, 16)
    m.cc_ramp(BR, 11, t_hid, t_sil0 - 0.04, 92, 124, 16)
    m.cc_ramp(TB, 11, t_hid, t_sil0 - 0.04, 92, 124, 16)
    m.note(CB, 35, 16.80, t_sil0 - 16.84, vel=116)  # B1 ominous Phrygian dominant pedal
    m.chord(TR, (47, 48, 54, 59), 16.80, t_sil0 - 16.84, vel=106)
    m.chord(TB, (35, 42, 47, 52), 16.80, t_sil0 - 16.84, vel=110)
    m.note(HN, 60, 16.95, t_sil0 - 17.00, vel=112)
    # Accelerating timpani + snare + taiko roll cutting cleanly into exact 300ms silence at t_sil0!
    tr_t = t_sil0 - 2.35
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.35)) / 2.31
        vr = int(66 + 58 * (u ** 1.15))
        m.note(TM, 35 if int(u * 20) % 2 == 0 else 42, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(122, vr))
        if u > 0.28:
            m.note(TK, 40, tr_t, 0.12, vel=min(125, vr + 2))
        tr_t += 0.19 * (0.34 ** u)

    # ── BEAT 3B (20.65–28.00s): CLIMAX — Invisible Supersonic Overpressure Wave & Barotrauma X-Ray ──
    m.cc_ramp(BR, 11, t_sil1, 27.95, 124, 112, 14)
    m.cc_ramp(HN, 11, t_sil1, 27.95, 124, 114, 14)
    m.cc_ramp(ST, 11, t_sil1, 27.95, 118, 108, 14)
    m.note(DR, 49, t_sil1, 1.90, vel=114)  # Crash cymbal on supersonic shock onset!
    for t0, t1, bn, br_c, hn_p, tb_p in (
        (t_sil1, 24.10, 40, (40, 47, 52, 59, 64), 64, 52),  # E5 Supersonic overpressure hit
        (24.10, 26.20, 36, (36, 43, 48, 55, 60), 60, 48),   # C5 Air-filled lung squeeze
        (26.20, 28.00, 38, (38, 45, 50, 57, 62), 62, 50),   # D5 Eardrum barotrauma
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=122)
        m.chord(BR, br_c, t0, dur, vel=120)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=122)
        m.note(TB, tb_p, t0, 1.40, vel=114)
    tc3, r = t_sil1, 0
    while tc3 < 27.92:
        root = 40 if tc3 < 24.10 else (36 if tc3 < 26.20 else 38)
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=116 if r % 4 == 0 else 94)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=104 if r % 4 == 0 else 86)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 40, 127), (t_pas, 40, 122), (t_lng, 36, 124), (t_ear, 38, 120)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 40, ti, 0.65, vel=vi)

    # ── BEAT 4 (28.00–31.88s): Safe Standoff Distance & EOD Robot — Heroic E-Major Resolution ──
    m.cc_ramp(BR, 11, t_rob, 30.80, 110, 118, 10)
    m.cc_ramp(HN, 11, t_rob, 30.80, 114, 122, 10)
    for t0, t1, bn, st_c, hn_p in (
        (t_rob, 29.85, 38, (50, 57, 62, 66), 62),  # D major noble lift
        (29.85, 31.82, 40, (52, 59, 64, 68), 64),  # E major heroic survival resolve!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=114)
        m.chord(ST, st_c, t0, dur, vel=108)
        m.chord(BR, (bn, bn + 7, bn + 12, bn + 16), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=118)
    m.note(TM, 40, 29.85, 1.00, vel=120)
    m.note(TK, 40, 29.85, 0.65, vel=116)
    m.note(DR, 49, 29.85, 1.80, vel=102)
    for ch in (BR, HN, TB, ST, CB, CE):
        m.cc_ramp(ch, 11, 30.85, C.DURATION_S - 0.12, 114, 10, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202618)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.2, 0.44, 0.18), (18.4, 0.16, 0.40), (25.2, 0.34, 0.22), (33.1, 0.20, 0.34),
        (41.5, 0.28, 0.18), (50.2, 0.18, 0.26), (59.8, 0.21, 0.14), (70.4, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3900.0 / (SR * 0.5), btype="low")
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
            mid_p, raw_p, trim_p = Path(td) / "eod.mid", Path(td) / "eod.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_eod_industrial_midi())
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

    # Subtle 41.20 Hz E1 analog sub-foundation under blast & supersonic pressure wave
    sub_env = 0.18 + 0.40 * np.clip((t - 8.5) / 10.0, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.018)[:, None]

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
        f"[BGM] FluidR3_GM Industrial-Heroic E-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
