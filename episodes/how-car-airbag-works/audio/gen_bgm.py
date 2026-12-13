"""gen_bgm.py — Real FluidSynth D-Minor Crash-Lab Precision Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import airbag_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_airbag.ogg"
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


def _compose_airbag_crashlab_midi() -> bytes:
    """28.0s D-Minor / A-Phrygian High-Speed Crash-Lab Precision Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, MR, TR, ST, HN, TB, CH, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 84, 106),  # Contrabass precision low foundation (D1=38)
        (CE, 42, 74, 84, 106),  # Driving Cello millisecond stopwatch ostinato
        (MR, 12, 56, 78, 100),  # Marimba high-speed telemetry tick & sensor arpeggio
        (TR, 44, 34, 72, 92),   # Tremolo Strings mounting crash-millisecond tension
        (ST, 48, 68, 78, 100),  # Full String Ensemble (warm cushion resolution in Beat 4)
        (HN, 60, 42, 86, 106),  # French Horns hero safety-engineering motif
        (TB, 57, 80, 82, 104),  # Trombones pyrotechnic blast stabs
        (CH, 52, 64, 74, 96),   # Choir Aahs 30ms inflation bloom & soft-landing halo
        (TM, 47, 46, 96, 120),  # Timpani barrier impact & seam-pop punctuation
        (TK, 116, 76, 92, 116), # Taiko 200 mph deployment kinetic punch
        (DR, 0,  64, 76, 100),  # GM Rimshot/Snare stopwatch & Crash Cymbal
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_imp, t_mems = ev_s("bumper_barrier_impact"), ev_s("mems_sensor_trigger")
    t_pls, t_cut = ev_s("electric_pulse_fire"), ev_s("hub_cutaway_open")
    t_spk, t_n2 = ev_s("squib_igniter_spark"), ev_s("nitrogen_surge_flash")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_blst, t_full = ev_s("bag_200mph_blast"), ev_s("bag_full_30ms")
    t_vent, t_soft = ev_s("rear_vents_bleed"), ev_s("soft_sink_stop")

    # ── BEAT 1 (0.00–6.60s): 35 mph Barrier Slam -> MEMS Sensor <3ms Pulse — D-Minor Telemetry Clock ──
    m.cc_ramp(TR, 11, 0.0, 6.55, 62, 104, 14)
    for t0, t1, bn, st_c, hn_p in (
        (0.00, 3.30, 38, (50, 57, 62), 62),    # Dm high-speed sled & concrete barrier slam
        (3.30, 6.56, 34, (46, 53, 58), 65),    # Bb5 electric pulse racing up steering column
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=100)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.chord(ST, st_c, t0, dur, vel=74)
        m.note(HN, hn_p, t0 + 0.12, dur - 0.14, vel=94)
    b1_pat = (50, 57, 58, 57, 53, 55, 52, 57)
    tc, k = 0.06, 0
    while tc < 6.52:
        root = 38 if tc < 3.30 else 34
        m.note(CE, root + (0, 7, 12, 7)[k % 4], tc, 0.14, vel=98 if k % 4 == 0 else 78)
        m.note(MR, b1_pat[k % len(b1_pat)] + (12 if tc >= t_mems else 0), tc, 0.11, vel=84 if k % 2 == 0 else 66)
        if k % 2 == 0:
            m.note(DR, 37 if k % 4 == 2 else 36, tc, 0.06, vel=86 if k % 4 == 0 else 66)
        tc += 0.1667
        k += 1
    m.note(TM, 38, t_imp, 0.72, vel=122)
    m.note(TK, 38, t_imp, 0.52, vel=118)
    m.note(MR, 74, t_mems, 0.25, vel=108)
    m.note(MR, 81, t_pls, 0.25, vel=112)

    # ── BEAT 2 (6.60–13.667s): CNC Inflator Canister -> Solid Pellets -> Accelerating Roll into 300ms Silence ──
    m.cc_ramp(TR, 11, 6.60, t_sil0 - 0.04, 82, 126, 16)
    m.cc_ramp(TB, 11, 6.60, t_sil0 - 0.04, 82, 124, 16)
    for t0, t1, bn, tb_c, hn_p in (
        (6.60, 10.06, 36, (36, 43, 48), 60),        # C5 solid chemical propellant pellets reveal
        (10.06, t_sil0 - 0.04, 33, (33, 40, 45, 50), 64),  # A0 Phrygian dominant ignition swell
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=96)
        m.chord(TB, tb_c, t0, dur * 0.85, vel=102)
        m.note(HN, hn_p, t0, dur, vel=108)
    tc2, q = 6.60, 0
    while tc2 < t_sil0 - 0.10:
        root = 36 if tc2 < 10.06 else 33
        m.note(CE, root + (0, 7, 12, 15)[q % 4], tc2, 0.13, vel=108 if q % 4 == 0 else 86)
        if q % 2 == 0:
            m.note(MR, 62 + (0, 7, 10, 12, 15, 12)[q % 6], tc2, 0.12, vel=84 if tc2 < t_spk else 98)
            m.note(DR, 38 if q % 4 == 2 else 36, tc2, 0.06, vel=92 if q % 4 == 0 else 74)
        tc2 += 0.15
        q += 1
    m.note(TM, 36, t_cut, 0.55, vel=112)
    m.note(TM, 33, t_spk, 0.65, vel=120)
    m.note(TK, 38, t_n2, 0.55, vel=122)
    # Accelerating snare + timpani + taiko ignition roll cutting abruptly into exact 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 2.25
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.25)) / 2.21
        vr = int(70 + 55 * (u ** 1.15))
        m.note(TM, 33 if int(u * 20) % 2 == 0 else 40, tr_t, 0.10, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(122, vr))
        if u > 0.25:
            m.note(TK, 38, tr_t, 0.10, vel=min(125, vr + 2))
        tr_t += 0.17 * (0.34 ** u)

    # ── BEAT 3 (13.967–20.50s): CLIMAX DROP — 200 mph Bag Explosion & Full Inflation in 30 ms ──
    m.cc_ramp(TB, 11, t_sil1, 20.46, 126, 118, 12)
    m.cc_ramp(HN, 11, t_sil1, 20.46, 124, 118, 12)
    m.cc_ramp(CH, 11, t_sil1, 20.46, 118, 124, 12)
    m.note(DR, 49, t_sil1, 1.90, vel=124)
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, 17.24, 38, (50, 57, 62, 65), 69),   # Dm explosive 200 mph nylon eruption!
        (17.24, 20.46, 34, (46, 53, 58, 62), 70),    # Bbmaj7 full in 30 ms — faster than a blink!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=124)
        m.chord(ST, st_c, t0, dur, vel=116)
        m.chord(CH, st_c, t0, dur, vel=110)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=122)
        m.note(HN, hn_p, t0, dur, vel=124)
    tc3, r = t_sil1, 0
    while tc3 < 20.42:
        root = 38 if tc3 < 17.24 else 34
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.13, vel=118 if r % 4 == 0 else 96)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.06, vel=112 if r % 4 == 0 else 92)
        tc3 += 0.15
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 127), (t_blst, 38, 124), (t_full, 34, 126)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.65, vel=vi)

    # ── BEAT 4 (20.50–27.85s): Rear Vent Bleed -> Warm D-Major / Dsus2 Soft-Cushion Rescue Resolve ──
    m.note(DR, 49, t_vent, 1.80, vel=106)
    m.note(CB, 38, 20.52, 6.80, vel=108)
    m.chord(ST, (50, 57, 62, 66), 20.52, 6.70, vel=110)  # D major warm rescue cushion!
    m.chord(CH, (50, 57, 62, 66), 20.52, 6.60, vel=104)
    m.chord(TB, (38, 45, 50), 20.52, 3.60, vel=98)
    m.note(HN, 69, 20.60, 3.00, vel=112)
    m.note(HN, 66, t_soft - 0.80, 3.40, vel=106)
    m.note(MR, 74, t_vent, 0.70, vel=88)
    m.note(MR, 78, t_soft, 1.20, vel=82)
    m.note(TM, 38, t_vent, 0.90, vel=110)
    for ch in (ST, HN, TB, CH, CB, CE, MR):
        m.cc_ramp(ch, 11, 25.90, C.DURATION_S - 0.08, 112, 10, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202627)
    ir_n = int(1.60 * SR)
    t_ir = np.linspace(0.0, 1.60, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.6, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.7, 0.21, 0.14), (69.2, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.75) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "airbag.mid", Path(td) / "airbag.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_airbag_crashlab_midi())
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

    # Subtle 36.71 Hz D1 analog sub-foundation swelling cleanly into 200 mph deployment climax
    sub_env = 0.14 + 0.34 * np.clip((t - 3.5) / 7.5, 0.0, 1.0) + 0.52 * np.clip((t - t_sil1) / 1.0, 0.0, 1.0)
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
        f"[BGM] FluidR3_GM Crash-Lab D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
