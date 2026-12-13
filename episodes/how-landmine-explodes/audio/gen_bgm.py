"""gen_bgm.py — Real FluidSynth Tense Strings, Snare & Timpani Orchestral Score (<= 330 lines)."""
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

import landmine_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_landmine_explodes.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 96) -> None:
        if ch != 9:
            self._add(ch, 0.0, 0, bytes([0xC0 | ch, prog & 0x7F]))
        for pr, msg in (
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


def _compose_landmine_suspense_midi() -> bytes:
    """26.0s C-minor / Phrygian Tense Strings, Military Snare & Timpani score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, VL, PZ, HN, BR, TM, DR = 0, 1, 2, 3, 4, 5, 6, 7, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 50, 82, 102),  # Contrabass dark pedal
        (CE, 42, 74, 80, 98),   # Cello taut ostinato
        (TR, 44, 38, 72, 90),   # Tremolo strings suspense
        (VL, 48, 84, 70, 90),   # High string ensemble tension
        (PZ, 45, 64, 82, 104),  # Pizzicato strings (cutaway tick + playful dummy payoff)
        (HN, 60, 44, 76, 94),   # French horns weight
        (BR, 61, 78, 74, 92),   # Low brass swells
        (TM, 47, 52, 92, 118),  # Timpani hits & crescendo roll
        (DR,  0, 62, 90, 116),  # GM Percussion: Snare (38/40) & Bass Drum (36)
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_boot, t_pin = ev_s("boot_step_crunch"), ev_s("pin_snap")
    t_strk, t_prim = ev_s("striker_slam"), ev_s("primer_pop")
    t_lift, t_dirt, t_apex = ev_s("lifting_charge_fire"), ev_s("dirt_burst"), ev_s("waist_height_apex")
    t_zip, t_yank, t_det = ev_s("tether_zip"), ev_s("tether_yank"), ev_s("detonator_click")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_ring, t_dum, t_th1, t_hlm = ev_s("shrapnel_ring"), ev_s("dummy_launch"), ev_s("dummy_thud_1"), ev_s("helmet_clatter")

    # ── BEAT 1 (0.00–6.60s): Boot Step, Prong Bend, Brass Pin Snap & Spring Striker (Cm -> Db Phrygian) ──
    m.cc_ramp(TR, 11, 0.0, 6.55, 54, 102, 12)
    m.cc_ramp(VL, 11, 0.2, 6.55, 48, 92, 12)
    for t0, t1, bn, tr_c in ((0.0, 3.60, 36, (48, 55, 60, 63)), (3.60, 6.60, 37, (49, 55, 61, 64))):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=98)
        m.chord(TR, tr_c, t0, dur, vel=86)
        m.note(HN, bn + 24, t0 + 0.30, dur - 0.35, vel=84)
    b1_pat = (36, 43, 44, 43, 39, 43, 37, 43)
    tc, k = 0.20, 0
    while tc < 6.50:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=94 if k % 4 == 0 else 74)
        if k % 2 == 0:
            m.note(PZ, 48 + (0, 7, 3, 1)[(k // 2) % 4], tc, 0.14, vel=80)
        if k % 4 == 2:
            m.note(DR, 38, tc, 0.08, vel=64)  # Crisp marching snare ghost tick
        tc += 0.25
        k += 1
    for ti, pt, vi in ((t_boot, 36, 98), (t_pin, 43, 112), (t_strk, 37, 110), (t_prim, 43, 116)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(DR, 38, ti, 0.10, vel=min(122, vi))

    # ── BEAT 2 (6.60–13.70s): Subterranean Cutaway -> Lifting Charge & 3-ft Waist-Height Launch ──
    m.cc_ramp(TR, 11, 6.60, 13.65, 86, 114, 14)
    m.cc_ramp(VL, 11, 6.60, 13.65, 82, 112, 14)
    for t0, t1, bn, vl_c in (
        (6.60, 9.90, 36, (60, 63, 67, 72)),    # Cm underground containment
        (9.90, 13.70, 34, (58, 62, 65, 70)),   # Bb rising canister lift
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=96)
        m.chord(VL, vl_c, t0, dur, vel=92)
        m.note(HN, bn + 24, t0, dur, vel=98)
    tc2, q = 6.60, 0
    while tc2 < 13.62:
        root = 36 if tc2 < 9.90 else 34
        step = 0.20 if tc2 < 9.90 else 0.1667
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.82, vel=98 if q % 4 == 0 else 80)
        m.note(DR, 38 if q % 2 == 1 else 36, tc2, 0.08, vel=82 if q % 4 == 0 else 64)
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_lift, 36, 118), (t_dirt, 43, 122), (t_apex, 34, 116)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(DR, 36, ti, 0.14, vel=vi)
    m.chord(BR, (34, 41, 46, 53), t_dirt, 2.20, vel=106)

    # ── BEAT 3A (13.70–19.50s): Anchored Steel Tether Zip-Snap -> Detonator -> Exact 300ms Silence ──
    m.cc_ramp(TR, 11, 13.70, t_sil0 - 0.03, 98, 126, 16)
    m.cc_ramp(VL, 11, 13.70, t_sil0 - 0.03, 96, 126, 16)
    m.cc_ramp(BR, 11, 13.70, t_sil0 - 0.03, 88, 124, 16)
    for t0, t1, bn, vl_c in (
        (13.70, 16.05, 32, (60, 63, 68, 75)),         # Ab suspense wire uncoil
        (16.05, t_sil0 - 0.03, 31, (59, 62, 67, 74)), # G7 sharp yank crescendo!
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=114)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=110)
        m.chord(VL, vl_c, t0, dur, vel=112)
        m.chord(BR, (bn, bn + 7, bn + 12), t0, dur, vel=108)
    tc3, r = 13.70, 0
    while tc3 < t_sil0 - 0.05:
        root = 32 if tc3 < 16.05 else 31
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.105, vel=min(122, 92 + int((tc3 - 13.7) * 5.0)))
        tc3 += 0.125
        r += 1
    for ti, pt, vi in ((t_zip, 32, 108), (t_yank, 31, 122), (t_det, 43, 124)):
        m.note(TM, pt, ti, 0.55, vel=vi)
        m.note(DR, 40, ti, 0.09, vel=vi)
    # Accelerating military snare + timpani roll straight into exact 300ms digital silence at 19.50s!
    tr_t = 17.20
    while tr_t < t_sil0 - 0.03:
        u = (tr_t - 17.20) / max(0.1, t_sil0 - 17.23)
        vr = int(70 + 54 * (u ** 1.12))
        m.note(DR, 38 if int(u * 24) % 2 == 0 else 40, tr_t, 0.07, vel=vr)
        m.note(TM, 31 if int(u * 18) % 2 == 0 else 38, tr_t, 0.11, vel=min(124, vr + 2))
        tr_t += 0.19 * (0.30 ** u)

    # ── BEAT 3B (19.80–23.20s): CLIMAX — 360° Waist-Height Airburst Orchestral Eruption ──
    m.cc_ramp(BR, 11, t_sil1, 23.15, 124, 114, 10)
    m.cc_ramp(VL, 11, t_sil1, 23.15, 122, 110, 10)
    m.cc_ramp(HN, 11, t_sil1, 23.15, 124, 112, 10)
    dur_c = 23.18 - t_sil1
    m.note(CB, 36, t_sil1, dur_c, vel=124)
    m.chord(BR, (36, 43, 48, 55, 60), t_sil1, dur_c, vel=122)
    m.chord(VL, (60, 63, 67, 72, 75), t_sil1, dur_c, vel=118)
    m.note(HN, 60, t_sil1, dur_c, vel=122)
    tc4, s = t_sil1, 0
    while tc4 < 23.14:
        m.note(CE, 36 + (0, 7, 12, 7)[s % 4], tc4, 0.13, vel=116 if s % 4 == 0 else 96)
        m.note(DR, 38 if s % 2 == 1 else 36, tc4, 0.09, vel=114 if s % 4 == 0 else 92)
        tc4 += 0.1667
        s += 1
    for ti, pt, vi in ((t_sil1, 36, 127), (t_ring, 43, 122), (22.40, 36, 114)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(DR, 36, ti, 0.14, vel=vi)

    # ── BEAT 4 (23.22–25.92s): Comedic Crash-Test Dummy Tumble Staccato Pizzicato + Brass Button ──
    m.cc_ramp(BR, 11, 23.22, 25.88, 104, 18, 10)
    m.cc_ramp(VL, 11, 23.22, 25.88, 96, 16, 10)
    m.note(CB, 36, 23.22, 2.35, vel=106)
    m.chord(BR, (36, 43, 48), 23.22, 0.42, vel=108)
    for dt_p, p_note in ((0.00, 60), (0.22, 58), (0.44, 55), (0.66, 51), (0.88, 48), (1.12, 55), (1.36, 48)):
        m.note(PZ, p_note, t_dum + dt_p, 0.16, vel=108)
        m.note(CE, p_note - 12, t_dum + dt_p, 0.14, vel=94)
    for ti, pt, vi in ((t_dum, 36, 112), (t_th1, 31, 114), (t_hlm, 36, 118)):
        m.note(TM, pt, ti, 0.50, vel=vi)
        m.note(DR, 38, ti, 0.08, vel=102)
    m.chord(BR, (36, 43, 48, 55), t_hlm, 0.45, vel=110)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo orchestral scoring-stage IR convolution (crisp early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202607)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.42, 0.18), (17.6, 0.17, 0.39), (24.5, 0.33, 0.21), (32.4, 0.19, 0.32),
        (40.9, 0.26, 0.17), (49.3, 0.17, 0.25), (58.7, 0.20, 0.14), (69.1, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.35
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.35
    b_lp, a_lp = butter(2, 3900.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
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
            mid_p, raw_p, trim_p = Path(td) / "mine.mid", Path(td) / "mine.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_landmine_suspense_midi())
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
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under tether tension & airburst climax
    sub_env = 0.18 + 0.45 * np.clip((t - 10.0) / 8.5, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2-3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=1170..1188) with 12ms raised-cosine tapers outside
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
        f"[BGM] FluidR3_GM Tense Strings, Snare & Timpani Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
