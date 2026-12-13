"""gen_bgm.py — Real FluidSynth Dark-Tension & Brass Swell Orchestral Score (<= 320 lines)."""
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

import rpg_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_rpg_destroys_tank.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 48])),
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


def _compose_rpg_tension_midi() -> bytes:
    """32.0s D-minor / Phrygian armored-warfare dark-tension & brass-swell orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, BR, TM, TK, CH = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 54, 80, 98), (CE, 42, 76, 76, 96), (TR, 44, 40, 64, 82),
        (ST, 48, 68, 64, 82), (HN, 60, 44, 74, 88), (BR, 61, 82, 70, 86),
        (TM, 47, 50, 86, 114), (TK, 116, 74, 84, 112), (CH, 52, 64, 56, 74),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_fire, t_fin = ev_s("booster_fire"), ev_s("fin_snap")
    t_10m, t_ign = ev_s("ten_meter_mark"), ev_s("sustainer_ignite")
    t_hit, t_piezo = ev_s("nose_impact"), ev_s("piezo_crush")
    t_jolt, t_det = ev_s("electric_jolt"), ev_s("he_detonation")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_strk, t_spl = ev_s("spear_strike_armor"), ev_s("hydro_splash_peak")
    t_exit = ev_s("armor_breach_exit")

    # ── BEAT 1 (0.00..7.20s): D-minor Contrabass Pedal + Taut Cello 8th Ostinato + Horn Call ──
    m.cc_ramp(TR, 11, 0.0, t_10m, 58, 92, 12)
    m.cc_ramp(HN, 11, 0.4, t_10m, 68, 94, 12)
    m.note(CB, 38, 0.0, 3.60, vel=100); m.note(CB, 34, 3.60, 3.55, vel=104)
    m.chord(TR, (50, 57, 65), 0.35, 3.30, vel=78); m.chord(TR, (46, 53, 62), 3.65, 3.50, vel=84)
    m.chord(ST, (50, 57, 62), 0.50, 6.60, vel=72)
    b1_pat = (38, 45, 46, 45, 43, 41, 40, 45)
    tc, k = 0.40, 0
    while tc < t_10m - 0.06:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.20, vel=98 if k % 4 == 0 else (82 if k % 2 == 0 else 70))
        tc += 0.25; k += 1
    m.note(HN, 57, 0.80, 2.20, vel=86); m.note(HN, 58, 3.70, 3.30, vel=92)
    m.note(TM, 38, t_fire, 0.90, vel=112); m.note(TK, 38, t_fire, 0.55, vel=110)
    m.note(TM, 45, t_fin, 0.65, vel=100); m.note(TK, 40, t_fin, 0.45, vel=102)

    # ── BEAT 2 (7.20..11.60s): 10m Safe Standoff -> Sustainer Rocket Ignition Brass Surge ──
    m.cc_ramp(BR, 11, t_10m, t_hit, 76, 114, 12)
    m.cc_ramp(TR, 11, t_10m, t_hit, 88, 116, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (t_10m - 0.35, t_ign, 34, (46, 53, 58, 65), 58),  # Bb dark build
        (t_ign, t_hit - 0.10, 33, (45, 52, 57, 64), 57),  # A Phrygian drive on sustainer ignition
    ):
        dur = max(0.4, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(TR, tr_c, t0, dur, vel=96)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.note(HN, hn_n, t0, dur, vel=104)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.05:
            p_ce = bn + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 8))
            m.note(CE, p_ce, t_ce, 0.14, vel=104 if j % 4 == 0 else 82)
            t_ce += 0.1667; j += 1
    m.chord(BR, (38, 45, 50), t_ign, t_hit - t_ign - 0.08, vel=112)
    m.note(TM, 38, t_ign, 0.90, vel=120); m.note(TK, 38, t_ign, 0.65, vel=122)

    # ── BEAT 3 (11.60..23.20s): Bullet-Time Piezo -> Electric Jolt -> RDX Blast -> Climax Roll ──
    m.cc_ramp(TR, 11, t_hit, t_det, 84, 116, 14)
    m.cc_ramp(BR, 11, t_det, t_sil0 - 0.04, 96, 124, 14)
    m.cc_ramp(HN, 11, t_det, t_sil0 - 0.04, 98, 122, 14)
    # 3A: Bullet-time eerie precision tension (nose impact -> piezo -> electric jolt)
    m.note(CB, 38, t_hit - 0.08, t_det - t_hit, vel=106)
    m.chord(TR, (50, 57, 62, 69), t_hit - 0.08, t_det - t_hit, vel=94)
    m.chord(CH, (50, 57, 65), t_piezo, t_det - t_piezo, vel=84)
    m.note(HN, 62, t_jolt, t_det - t_jolt, vel=102)
    tc3, q = t_hit, 0
    while tc3 < t_det - 0.06:
        m.note(CE, 38 + (0, 7, 13, 7)[q % 4], tc3, 0.13, vel=94 if q % 4 == 0 else 76)
        tc3 += 0.1875; q += 1
    for ti, pt, vi in ((t_hit, 38, 116), (t_piezo, 45, 102), (t_jolt, 43, 106)):
        m.note(TM, pt, ti, 0.70, vel=vi)
        m.note(TK, 40, ti, 0.45, vel=vi)

    # 3B: RDX Detonation -> Munroe Copper Cone Collapse -> Accelerating Roll into 300ms Silence
    d_3b = max(0.6, t_sil0 - t_det - 0.04)
    m.note(CB, 39, t_det, d_3b, vel=118)  # Eb Phrygian dissonance crunch!
    m.chord(TR, (51, 57, 63, 69), t_det, d_3b, vel=114)
    m.chord(BR, (39, 45, 51, 57), t_det, d_3b, vel=118)
    m.note(HN, 63, t_det, d_3b, vel=116)
    m.chord(CH, (51, 57, 63), t_det, d_3b, vel=96)
    tc4, q4 = t_det, 0
    while tc4 < t_sil0 - 0.06:
        m.note(CE, 39 + (0, 6, 12, 6)[q4 % 4], tc4, 0.10, vel=min(120, 96 + int((tc4 - t_det) * 5)))
        tc4 += 0.125; q4 += 1
    m.note(TM, 38, t_det, 0.90, vel=124); m.note(TK, 38, t_det, 0.70, vel=124)
    tr_t = t_det + 1.25
    while tr_t < t_sil0 - 0.05:
        u = (tr_t - (t_det + 1.25)) / max(0.2, t_sil0 - (t_det + 1.30))
        vr = int(68 + 56 * (u ** 1.2))
        m.note(TM, 38 if int(u * 22) % 2 == 0 else 45, tr_t, 0.12, vel=vr)
        if u > 0.28:
            m.note(TK, 38, tr_t, 0.14, vel=min(124, vr + 2))
        tr_t += 0.22 * (0.36 ** u)

    # ── BEAT 4 (23.50..31.85s): Post-Silence Climax Brass Swell + Hydrodynamic Armor Splash Finale ──
    m.cc_ramp(BR, 11, t_sil1, t_spl, 94, 124, 14)
    m.cc_ramp(HN, 11, t_sil1, t_spl, 96, 124, 14)
    m.cc_ramp(ST, 11, t_sil1, t_spl, 92, 118, 14)
    m.cc_ramp(CH, 11, t_sil1, t_spl, 86, 112, 14)
    d4a = max(0.6, t_spl - t_sil1 - 0.03)
    d4b = max(0.6, C.DURATION_S - t_spl - 0.18)
    # 4A: Counter-intuitive reveal (Dm -> Bb heroic dark power)
    m.note(CB, 38, t_sil1, d4a, vel=116)
    m.chord(BR, (38, 45, 50, 57), t_sil1, d4a, vel=114)
    m.chord(ST, (50, 57, 62, 65, 69), t_sil1, d4a, vel=110)
    m.chord(CH, (50, 57, 62), t_sil1, d4a, vel=100)
    m.note(HN, 62, t_sil1, d4a, vel=116)
    tc5, q5 = t_sil1, 0
    while tc5 < t_spl - 0.05:
        m.note(CE, 38 + (0, 7, 12, 7)[q5 % 4], tc5, 0.14, vel=106 if q5 % 4 == 0 else 86)
        tc5 += 0.1667; q5 += 1
    # 4B: Hydrodynamic steel splash Money-Shot resolution (D5 massive heroic brass + choir)
    m.note(CB, 38, t_spl, d4b, vel=122)
    m.chord(BR, (38, 45, 50, 57, 62), t_spl, d4b, vel=122)
    m.chord(ST, (50, 57, 62, 69, 74), t_spl, d4b, vel=116)
    m.chord(CH, (50, 57, 62, 69), t_spl, d4b, vel=110)
    m.note(HN, 69, t_spl, d4b, vel=122)
    for ti, pt, pk, vi in (
        (t_sil1, 38, 38, 120), (t_strk, 45, 40, 114),
        (t_spl, 38, 38, 126), (t_exit, 38, 40, 120),
    ):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.70, vel=vi)
    for ch in (BR, HN, ST, CB, CE, CH):
        m.cc_ramp(ch, 11, t_exit + 0.15, C.DURATION_S - 0.10, 116, 16, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202604)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.2, 0.44, 0.18), (17.8, 0.16, 0.40), (24.6, 0.34, 0.22), (32.0, 0.20, 0.34),
        (40.4, 0.28, 0.18), (48.6, 0.18, 0.26), (58.1, 0.21, 0.14), (67.8, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4000.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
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
            mid_p, raw_p, trim_p = Path(td) / "rpg.mid", Path(td) / "rpg.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_rpg_tension_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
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
    stereo = _concert_hall_reverb(orch, wet=0.28)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 36.71 Hz D1 analog sub-foundation under sustainer ignition & climax
    sub_env = 0.20 + 0.40 * np.clip((t - 8.5) / 8.0, 0.0, 1.0) + 0.40 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000) with 12ms raised-cosine tapers outside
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
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM RPG Dark-Tension Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
