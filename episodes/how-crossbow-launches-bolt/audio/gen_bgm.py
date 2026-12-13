"""gen_bgm.py — Real FluidSynth D-Minor Taut Pizzicato, Cello & French Horn Crossbow Score (<= 345 lines)."""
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

import crossbow_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_crossbow_launches_bolt.ogg"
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
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 42]))]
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


def _compose_crossbow_pizzicato_midi() -> bytes:
    """26.0s D-Minor Taut Rhythmic Pizzicato-Strings + Cello + French Horn Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, ST, HN, BR, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 48, 78, 100),  # Contrabass anchored low D/A foundation
        (CE, 42, 74, 84, 104),  # Driving Cello bowed ostinato
        (PZ, 45, 58, 90, 114),  # Signature Taut Pizzicato Strings (bowstring tension pulse!)
        (TR, 44, 34, 68, 86),   # Tremolo Strings rising limb strain
        (ST, 48, 68, 74, 92),   # Heroic String Ensemble
        (HN, 60, 42, 86, 106),  # French Horns (noble hunting/ballistic motif)
        (BR, 61, 78, 74, 92),   # Full Brass climax stabs
        (TM, 47, 46, 90, 116),  # Timpani latch & snap punctuation
        (TK, 116, 76, 84, 110), # Taiko ballistic power accents
        (DR, 0,  64, 66, 92),   # GM Rim/Snare/Kick/Crash precision ticks
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_eg, t_lck, t_aim = ev_s("elastic_glow_peak"), ev_s("latch_clack_lock"), ev_s("calm_aim_settle")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_snp, t_ex, t_hit = ev_s("limb_snap_start"), ev_s("bolt_muzzle_exit"), ev_s("target_bullseye_hit")

    # ── BEAT 1 (0.00–7.40s): 200-lb Draw & Elastic Strain — Taut D-Minor Pizzicato + Rising Cello ──
    m.cc_ramp(TR, 11, 0.0, 7.35, 52, 106, 14)
    m.cc_ramp(HN, 11, 0.4, 7.35, 68, 104, 14)
    for t0, t1, bn, hn_mel in (
        (0.00, 3.72, 38, (50, 57, 62)),  # Dm taut string draw
        (3.72, 7.40, 34, (53, 57, 60)),  # BbMaj7 huge elastic limb energy
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=96)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=82)
        for idx, hp in enumerate(hn_mel):
            m.note(HN, hp, t0 + 0.20 + idx * 1.12, 1.00, vel=90)
    pizz_b1 = (50, 57, 62, 57, 53, 57, 60, 57)
    ce_b1 = (38, 45, 46, 45, 41, 45, 43, 45)
    tc, k = 0.12, 0
    while tc < 7.34:
        m.note(PZ, pizz_b1[k % len(pizz_b1)], tc, 0.12, vel=104 if k % 4 == 0 else 82)
        if k % 2 == 0:
            m.note(CE, ce_b1[(k // 2) % len(ce_b1)], tc, 0.24, vel=96 if k % 4 == 0 else 78)
            m.note(DR, 37 if k % 4 == 2 else 36, tc, 0.06, vel=72 if k % 4 == 0 else 58)
        tc += 0.1667
        k += 1
    m.note(TM, 38, t_eg, 0.70, vel=108)

    # ── BEAT 2 (7.40–14.85s): Steel Latch Lock & Calm Shooter Aim — Clockwork Precision -> Poised Hold ──
    m.cc_ramp(TR, 11, 7.40, t_sil0 - 0.04, 78, 122, 16)
    m.cc_ramp(HN, 11, 7.40, t_sil0 - 0.04, 88, 118, 16)
    for t0, t1, bn, st_c, hn_p in (
        (7.40, 11.38, 36, (48, 55, 60, 64), 57),   # Csus2 steel latch locked solid
        (11.38, t_sil0 - 0.04, 33, (45, 52, 57, 61), 61),  # A7(b9) poised calm aim -> knife-edge tension
    ):
        dur = max(0.20, t1 - t0 - 0.04)
        m.note(CB, bn, t0, dur, vel=104)
        m.chord(ST, st_c, t0, dur, vel=84)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=90)
        m.note(HN, hn_p, t0 + 0.12, max(0.20, dur - 0.16), vel=100)
    tc2, q = 7.42, 0
    while tc2 < t_sil0 - 0.06:
        in_aim = tc2 >= 11.38
        root = 45 if in_aim else 48
        step_dt = 0.1667 if tc2 < 13.60 else 0.125  # Tightening pizzicato heartbeat right into trigger squeeze!
        pizz_notes = (root + 12, root + 19, root + 24, root + 19)
        m.note(PZ, pizz_notes[q % 4], tc2, 0.10, vel=108 if q % 4 == 0 else 86)
        if q % 2 == 0:
            m.note(CE, root + (0, 7, 12, 7)[(q // 2) % 4], tc2, 0.18, vel=100 if q % 4 == 0 else 82)
            m.note(DR, 37 if q % 4 == 2 else 36, tc2, 0.06, vel=78 if q % 4 == 0 else 64)
        tc2 += step_dt
        q += 1
    m.note(TM, 36, t_lck, 0.65, vel=116)
    m.note(TK, 38, t_lck, 0.45, vel=104)
    m.note(HN, 62, t_aim, 1.35, vel=104)

    # Accelerating timpani & snare tension roll cutting cleanly into EXACT 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 1.55
    while tr_t < t_sil0 - 0.03:
        u = (tr_t - (t_sil0 - 1.55)) / 1.52
        vr = int(64 + 58 * (u ** 1.15))
        m.note(TM, 33 if int(u * 18) % 2 == 0 else 40, tr_t, 0.09, vel=vr)
        m.note(DR, 38, tr_t, 0.05, vel=min(120, vr))
        tr_t += 0.15 * (0.36 ** u)

    # ── BEAT 3B & 4 (t_sil1=15.833s..25.88s): CLIMAX — <1 ms Sear Drop, Limb Snap & 305 mph Bullseye! ──
    m.cc_ramp(HN, 11, t_sil1, 24.80, 124, 116, 14)
    m.cc_ramp(BR, 11, t_sil1, 24.80, 122, 114, 14)
    m.cc_ramp(ST, 11, t_sil1, 24.80, 120, 110, 14)
    m.note(DR, 49, t_sil1, 1.60, vel=112)  # Crash on <1 ms sear drop release!
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, t_snp, 38, (38, 45, 50, 57, 62), 62),  # Dm <1 ms steel catch drops!
        (t_snp,  t_hit, 34, (34, 41, 46, 53, 58), 65),  # Bb5 violent limb snap & 305 mph bolt flight!
        (t_hit,  25.82, 38, (38, 45, 50, 54, 62), 62),  # D major triumphant bullseye resolve!
    ):
        dur = max(0.20, t1 - t0 - 0.04)
        m.note(CB, bn, t0, dur, vel=122)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 28 if t0 >= t_hit else bn + 27), t0, dur, vel=114)
        m.note(HN, hn_p, t0, dur, vel=122)
    tc3, r = t_sil1, 0
    while tc3 < t_hit - 0.05:
        root = 38 if tc3 < t_snp else 34
        m.note(PZ, root + 24 + (0, 7, 12, 7)[r % 4], tc3, 0.09, vel=114 if r % 4 == 0 else 92)
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.13, vel=116 if r % 4 == 0 else 94)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.06, vel=102 if r % 4 == 0 else 84)
        tc3 += 0.145
        r += 1
    for ti, pt, vi in ((t_sil1, 38, 126), (t_snp, 34, 127), (t_ex, 41, 118), (t_hit, 38, 127)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.65, vel=vi)
    m.note(DR, 49, t_hit, 1.85, vel=110)

    # Clean orchestral tail fade out after bullseye impact
    for ch in (BR, HN, ST, CB, CE, PZ):
        m.cc_ramp(ch, 11, t_hit + 0.55, C.DURATION_S - 0.10, 114, 8, 12)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202620)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.6, 0.16, 0.40), (24.4, 0.34, 0.22), (32.0, 0.20, 0.34),
        (40.2, 0.28, 0.18), (48.9, 0.18, 0.26), (58.1, 0.20, 0.14), (68.5, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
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
            mid_p, raw_p, trim_p = Path(td) / "xbow.mid", Path(td) / "xbow.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_crossbow_pizzicato_midi())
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

    # Subtle 36.71 Hz D1 sub-foundation under elastic draw & ballistic launch
    sub_env = 0.16 + 0.36 * np.clip((t - 3.7) / 8.0, 0.0, 1.0) + 0.44 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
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
        f"[BGM] FluidR3_GM D-Minor Pizzicato+Cello+Horns Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
