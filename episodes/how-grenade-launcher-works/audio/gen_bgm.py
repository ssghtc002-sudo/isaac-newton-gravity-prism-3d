"""gen_bgm.py — Real FluidSynth Punchy D-Minor Tactical Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import grenade_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_grenade_launcher_works.ogg"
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


def _compose_grenade_tactical_midi() -> bytes:
    """28.0s D-Minor / A-Phrygian Punchy Tactical Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, ST, HN, TB, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 82, 104),  # Contrabass tactical foundation
        (CE, 42, 74, 84, 106),  # Driving Cello 16th/8th mechanical pulse
        (PZ, 45, 52, 78, 100),  # Pizzicato Strings precision engineering ticks & comedic BONK sting
        (TR, 44, 34, 68, 88),   # Tremolo Strings high-pressure tension
        (ST, 48, 68, 72, 94),   # Heroic String Ensemble
        (HN, 60, 42, 84, 104),  # French Horns tactical motif
        (TB, 57, 80, 76, 98),   # Trombone punchy low-brass stabs
        (TM, 47, 46, 94, 118),  # Timpani ballistic punctuation
        (TK, 116, 76, 88, 114), # Tactical Taiko impacts
        (DR, 0,  64, 74, 98),   # GM Military Snare / Kick / Rimshot / Crash
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_trg, t_ign, t_35k = ev_s("trigger_pull_click"), ev_s("firing_pin_ignite"), ev_s("high_pressure_spike")
    t_bld, t_3k, t_tmp = ev_s("vent_gas_bleed"), ev_s("low_pressure_3000"), ev_s("thoomp_launch")
    t_rif = ev_s("rifled_barrel_spin")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_arm, t_puf, t_dud = ev_s("arming_click_15m"), ev_s("distant_sandbag_puff"), ev_s("plywood_bonk_dud")

    # ── BEAT 1 (0.00–7.00s): Trigger Pull & 35,000 PSI Copper Cup Spike — D-Minor High-Tension Pulse ──
    m.cc_ramp(TR, 11, 0.0, 6.95, 64, 112, 14)
    m.cc_ramp(HN, 11, 0.2, 6.95, 76, 112, 14)
    for t0, t1, bn, hn_mel in (
        (0.0, 3.85, 38, (50, 57, 62)),   # Dm sealed copper cup ignition
        (3.85, 7.00, 34, (53, 57, 60)),  # Bbmaj7 35,000 PSI spike
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=104)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.chord(ST, (bn + 12, bn + 15, bn + 19), t0, dur, vel=76)
        for idx, hp in enumerate(hn_mel):
            m.note(HN, hp, t0 + 0.18 + idx * 1.05, 0.92, vel=96)
    b1_pat = (38, 45, 46, 45, 41, 43, 40, 45)
    tc, k = 0.12, 0
    while tc < 6.94:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.17, vel=104 if k % 4 == 0 else 82)
        if k % 2 == 0:
            m.note(DR, 37 if k % 4 == 2 else 36, tc, 0.07, vel=86 if k % 4 == 0 else 68)
        tc += 0.20
        k += 1
    for ti, pt, vi in ((t_trg, 38, 108), (t_ign, 38, 118), (t_35k, 34, 126)):
        m.note(TM, pt, ti, 0.72, vel=vi)
        m.note(TK, 38, ti, 0.52, vel=vi)
    m.chord(TB, (38, 45, 50), t_35k, 1.35, vel=112)

    # ── BEAT 2 (7.00–17.50s): 6-Port Gas Bleed -> 3,000 PSI Expansion -> Hollow THOOMP Launch ──
    m.cc_ramp(TR, 11, 7.00, 17.44, 78, 114, 16)
    m.cc_ramp(HN, 11, 7.00, 17.44, 86, 116, 16)
    for t0, t1, bn, tb_c, hn_p in (
        (7.00, 10.80, 36, (36, 43, 48), 57),   # C5 metered bleed through small vent holes
        (10.80, 14.40, 34, (34, 41, 46), 58),  # Bb5 wide 3,000 PSI low-pressure chamber
        (14.40, 17.50, 38, (38, 45, 50), 62),  # Dm gentle shoulder push & THOOMP launch
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.chord(TB, tb_c, t0, dur * 0.78, vel=98)
        m.note(HN, hn_p, t0, dur, vel=106)
    tc2, q = 7.00, 0
    while tc2 < 17.44:
        root = 36 if tc2 < 10.80 else (34 if tc2 < 14.40 else 38)
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.14, vel=106 if q % 4 == 0 else 86)
        m.note(PZ, root + 24 + (0, 7, 10, 7)[q % 4], tc2, 0.09, vel=84 if q % 4 == 0 else 66)
        if q % 2 == 0:
            m.note(DR, 38 if q % 4 == 2 else 36, tc2, 0.06, vel=92 if q % 4 == 0 else 74)
        tc2 += 0.1667
        q += 1
    for ti, pt, vi in ((t_bld, 36, 114), (t_3k, 34, 118), (t_tmp, 38, 127)):
        m.note(TM, pt, ti, 0.78, vel=vi)
        m.note(TK, 38, ti, 0.56, vel=vi)
    m.note(DR, 49, t_tmp, 1.30, vel=104)

    # ── BEAT 3A (17.50–20.70s): Rifled 3,600 RPM Spin Buildup -> EXACT 300ms 0.00000 Digital Silence ──
    m.cc_ramp(TR, 11, t_rif, t_sil0 - 0.04, 94, 126, 14)
    m.cc_ramp(TB, 11, t_rif, t_sil0 - 0.04, 92, 124, 14)
    m.note(CB, 33, 17.50, t_sil0 - 17.54, vel=116)  # A1 Phrygian dominant pedal building spin tension
    m.chord(TR, (45, 46, 52, 57), 17.50, t_sil0 - 17.54, vel=108)
    m.chord(TB, (33, 40, 45, 50), 17.50, t_sil0 - 17.54, vel=112)
    m.note(HN, 58, 17.65, t_sil0 - 17.70, vel=112)
    # Accelerating snare + timpani + taiko roll slicing abruptly into exact 300ms silence at t_sil0!
    tr_t = t_sil0 - 2.35
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.35)) / 2.31
        vr = int(68 + 56 * (u ** 1.15))
        m.note(TM, 33 if int(u * 20) % 2 == 0 else 40, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(122, vr))
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.11, vel=min(125, vr + 2))
        tr_t += 0.18 * (0.34 ** u)

    # ── BEAT 3B (21.00–24.90s): CLIMAX — Centrifugal Safety Weights & 15m Spin-Arming -> 22m Sandbag Puff ──
    m.cc_ramp(TB, 11, t_sil1, 24.85, 124, 112, 12)
    m.cc_ramp(HN, 11, t_sil1, 24.85, 124, 116, 12)
    m.cc_ramp(ST, 11, t_sil1, 24.85, 118, 110, 12)
    m.note(DR, 49, t_sil1, 1.75, vel=114)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_arm, 38, (50, 57, 62, 65), 62),   # Dm spinning force flings weights outward
        (t_arm, 24.88, 34, (46, 53, 58, 62), 65),    # Bb major heroic arming past 15m -> 22m impact!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=122)
        m.chord(ST, st_c, t0, dur, vel=112)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=118)
        m.note(HN, hn_p, t0, dur, vel=122)
    tc3, r = t_sil1, 0
    while tc3 < 24.84:
        root = 38 if tc3 < t_arm else 34
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=116 if r % 4 == 0 else 94)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=106 if r % 4 == 0 else 86)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 127), (t_arm, 34, 124), (t_puf, 38, 126)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.62, vel=vi)

    # ── BEAT 3C (24.90–27.85s): Close-Range 5m Plywood BONK Dud — Dry Crisp Pizzicato Tag & Clean Resolve ──
    m.note(CB, 38, 24.92, 0.55, vel=100)
    m.chord(PZ, (50, 57, 62), 24.96, 0.25, vel=98)
    # Tight dry pizzicato / staccato comedic tag synced to the 5m plywood BONK dud!
    m.note(PZ, 62, t_dud, 0.14, vel=112)
    m.note(PZ, 57, t_dud + 0.18, 0.14, vel=96)
    m.note(PZ, 50, t_dud + 0.36, 0.18, vel=104)
    m.note(CB, 38, t_dud + 0.36, 1.35, vel=106)
    m.chord(ST, (50, 57, 62, 66), t_dud + 0.36, 1.40, vel=94)  # D-major wry crisp closing chord
    m.note(HN, 62, t_dud + 0.36, 1.35, vel=100)
    m.note(TM, 38, t_dud + 0.36, 0.70, vel=108)
    for ch in (ST, HN, TB, CB, CE, PZ):
        m.cc_ramp(ch, 11, 26.85, C.DURATION_S - 0.10, 108, 10, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.25) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202619)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.6, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.9, 0.21, 0.14), (69.2, 0.14, 0.19),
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
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "gl.mid", Path(td) / "gl.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_grenade_tactical_midi())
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

    # Subtle 36.71 Hz D1 analog sub-foundation under high-low launch & spin-arming climax
    sub_env = 0.16 + 0.36 * np.clip((t - 7.0) / 8.0, 0.0, 1.0) + 0.44 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    sub_env *= (1.0 - 0.85 * np.clip((t - 24.9) / 0.25, 0.0, 1.0))  # Tightens out for dry comedic BONK dud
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
        f"[BGM] FluidR3_GM Tactical D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
