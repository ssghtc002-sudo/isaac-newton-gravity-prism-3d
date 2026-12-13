"""gen_sfx.py — Studio Real-Foley Taser CEW, 50kV Arc, 19Hz Pulse, Heartbeat & Mat Thud (ZERO synth, <= 200 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import studio_sfx_engine as SFX  # noqa: E402
import taser_contract as C  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _place_19hz_pulse_train(buf: np.ndarray, t0: float, t1: float, t_h0: float, t_h1: float) -> None:
    """Authentic Axon X26 exact 19.0 Hz rapid-click pulse train built 100% from real `electric_spark_zap.wav`."""
    period = 1.0 / 19.0
    t_19_hi = _ev_s("pulse_19hz_start")
    rates = (1.06, 1.18, 1.11, 1.24, 1.08, 1.15)
    k = 0
    while t0 + k * period < t1 - 0.025:
        t_abs = t0 + k * period
        if t_abs < t_19_hi:
            gain = 0.46
        elif t_h0 <= t_abs <= t_h1:
            gain = 0.24
        else:
            gain = 0.94
        SFX.place_foley(
            buf, "electric_spark_zap.wav", t_abs, gain=gain,
            pan=-0.16 if (k % 2 == 0) else 0.16, rate=rates[k % len(rates)],
            hp=1350.0, dur=0.044, fade_in=0.001, fade_out=0.012,
        )
        k += 1


def _place_steady_heartbeat(buf: np.ndarray, t_first: float, n_beats: int = 5) -> None:
    """Healthy calm 72 BPM (1.20 Hz / 0.8333s) lub-dub cardiac cycle derived from real low-passed acoustic thuds."""
    period = 1.0 / 1.20
    for b in range(n_beats):
        tb = t_first + b * period
        SFX.place_foley(
            buf, "body_impact_thud.wav", tb, gain=0.96, pan=-0.04, rate=0.68,
            lp=110.0, dur=0.20, fade_in=0.008, fade_out=0.06,
        )
        SFX.place_foley(
            buf, "body_impact_thud.wav", tb + 0.215, gain=0.70, pan=-0.04, rate=0.84,
            lp=132.0, dur=0.16, fade_in=0.007, fade_out=0.05,
        )


def build_sfx_stem(out_wav: Path) -> Path:
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 0. Sterile clinical ballistics lab HVAC air bed
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 0.0, C.DURATION_S, gain=0.028, lo=140.0, hi=1150.0, fade_s=0.35, rate=0.72)

    # 1. Trigger pull micro-switch sear click (f=46)
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.12, "hp": 800.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 24.0, "gain": 0.54, "rate": 1.32, "hp": 1400.0, "dur": 0.14},
        ),
        _ev_s("trigger_pull"), master_gain=0.95, pan=-0.18, reverb=0.08,
    )

    # 2. 1,800 PSI N2 capsule rupture POP + blast-door snap + pressurized cryogenic gas jet (f=138)
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.06, "sub_hz": 56.0, "sub_gain": 0.45},
            {"name": "airbag_pop_deploy.wav", "offset_ms": 4.0, "gain": 0.72, "rate": 1.20, "lp": 3600.0, "dur": 0.34},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 14.0, "gain": 0.90, "rate": 1.14, "hp": 1800.0, "dur": 0.88, "fade_out": 0.22},
        ),
        _ev_s("nitrogen_pop"), master_gain=1.08, pan=-0.12, reverb=0.14,
    )

    # 3. Twin barbed darts launch & 36-AWG copper wire flight zip panning L -> R (f=144..420)
    SFX.place_foley(buf, "bullet_whizz.wav", _ev_s("darts_launch"), gain=0.84, pan=-0.34, rate=1.18, hp=900.0)
    t_zip0 = _ev_s("wire_zip_start")
    for idx, (dt, pan, rate) in enumerate(((0.0, -0.52, 1.16), (0.68, -0.14, 1.08), (1.38, 0.22, 1.02), (2.05, 0.48, 1.14))):
        SFX.place_foley(buf, "bullet_whizz.wav", t_zip0 + dt, gain=0.58, pan=pan, rate=rate, hp=1200.0, dur=0.50, fade_out=0.08)
        SFX.place_foley(buf, "cable_snap_whip.wav", t_zip0 + dt + 0.14, gain=0.42, pan=pan, rate=1.22 - 0.04 * idx, hp=1600.0, dur=0.48, fade_out=0.10)
    SFX.place_foley(buf, "gas_hiss_pressurized.wav", t_zip0, gain=0.22, pan=0.0, rate=1.35, bp=(2600.0, 9500.0), dur=2.65, fade_in=0.12, fade_out=0.20)

    # 4. Double-tap barbed darts punching into thick denim + instant contact spark (f=420)
    SFX.place_layered(
        buf,
        (
            {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.32, "lp": 2200.0, "dur": 0.24, "pan": -0.16},
            {"name": "punch_hit_heavy.wav", "offset_ms": 18.0, "gain": 0.84, "rate": 1.24, "lp": 2000.0, "dur": 0.24, "pan": 0.18},
            {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.92, "rate": 1.16, "hp": 900.0, "dur": 0.36},
        ),
        _ev_s("dart_contact"), master_gain=1.06, reverb=0.12,
    )

    # 5. MASSIVE 50,000 V open-circuit plasma arc breakthrough straight through denim (f=476..716)
    t_50 = _ev_s("arc_50kv_strike")
    SFX.place_layered(
        buf,
        (
            {"name": "electric_taser_arc.wav", "offset_ms": 0.0, "gain": 1.28, "rate": 1.00, "dur": 1.80, "fade_out": 0.14},
            {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "dur": 1.35, "sub_hz": 52.0, "sub_gain": 0.50},
            {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 1.04, "rate": 1.08, "dur": 0.88},
        ),
        t_50, master_gain=1.10, reverb=0.16,
    )
    SFX.place_foley(buf, "cinema_sub_drop.wav", t_50, gain=0.68, lp=145.0, dur=0.95, fade_out=0.22)
    SFX.place_foley(buf, "electric_taser_arc.wav", t_50 + 1.45, gain=1.18, pan=-0.16, rate=1.06, dur=1.65, fade_in=0.05, fade_out=0.18)
    SFX.place_foley(buf, "electric_taser_arc.wav", t_50 + 2.72, gain=1.08, pan=0.16, rate=0.96, dur=1.32, fade_in=0.06, fade_out=0.20)
    for dt, pan, rt in ((0.72, -0.22, 1.14), (1.78, 0.22, 1.04), (2.88, -0.18, 1.18)):
        SFX.place_foley(buf, "electric_spark_zap.wav", t_50 + dt, gain=0.86, pan=pan, rate=rt, hp=1100.0, dur=0.55, fade_out=0.08)

    # 6. Voltage drop -> 1,200 V @ exact 19.0 Hz pulse train through Beat 4 & dead-stop cutoff (f=716..1608)
    t_1200, t_cut = _ev_s("voltage_drop_1200v"), _ev_s("taser_cutoff")
    SFX.place_foley(buf, "railgun_em_discharge.wav", t_1200, gain=0.62, rate=0.82, lp=1850.0, dur=0.68, fade_out=0.18)
    _place_19hz_pulse_train(buf, t_1200, t_cut, _ev_s("heart_focus"), _ev_s("exterior_pullback"))
    # Crackling exterior arc sustain as locked body tips over in Beat 4 (f=1402..1608), cutting dead at taser_cutoff
    t_ext = _ev_s("exterior_pullback")
    SFX.place_foley(buf, "electric_taser_arc.wav", t_ext + 0.08, gain=0.84, pan=-0.12, rate=1.04, dur=1.78, fade_in=0.04, fade_out=0.06)
    SFX.place_foley(buf, "electric_taser_arc.wav", t_ext + 1.68, gain=0.86, pan=0.12, rate=1.08, dur=max(0.20, t_cut - (t_ext + 1.68)), fade_in=0.04, fade_out=0.025)
    SFX.place_foley(buf, "gun_click_sear.wav", t_cut, gain=0.94, rate=0.92, hp=900.0)

    # 7. In-place X-ray dive, motor-nerve hijack & muscle lock + steady 72 BPM heartbeat (f=924..1401)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 0.92, "dur": 1.25},
            {"name": "cinema_sub_drop.wav", "offset_ms": 20.0, "gain": 0.66, "lp": 220.0, "dur": 1.15},
        ),
        _ev_s("xray_dive"), master_gain=0.95, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.26, "bp": (420.0, 4800.0), "dur": 0.95},
            {"name": "electric_spark_zap.wav", "offset_ms": 15.0, "gain": 0.72, "rate": 1.22, "dur": 0.55},
        ),
        _ev_s("nerve_hijack"), master_gain=0.92, reverb=0.12,
    )
    SFX.place_foley(buf, "cinema_sub_drop.wav", _ev_s("muscle_lock"), gain=0.60, rate=1.15, lp=180.0, dur=0.55)
    _place_steady_heartbeat(buf, _ev_s("heartbeat_lub1"), n_beats=5)

    # 8. Exterior pullback, comedic stiff-statue plank fall onto crash mat & limp muscle unlock (f=1402..1812)
    SFX.place_foley(buf, "cinema_whoosh_fast.wav", t_ext, gain=0.52, rate=1.14, dur=0.85)
    SFX.place_layered(
        buf,
        (
            {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.28, "rate": 0.90, "lp": 1800.0, "sub_hz": 48.0, "sub_gain": 0.62},
            {"name": "punch_hit_heavy.wav", "offset_ms": 6.0, "gain": 0.72, "rate": 0.84, "bp": (180.0, 1900.0), "dur": 0.28},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 14.0, "gain": 0.38, "rate": 0.78, "bp": (400.0, 2200.0), "dur": 0.24},
            {"name": "body_impact_thud.wav", "offset_ms": 230.0, "gain": 0.56, "rate": 1.08, "lp": 1400.0, "dur": 0.36},
        ),
        _ev_s("mat_thud"), master_gain=1.18, reverb=0.18,
    )
    SFX.place_foley(
        buf, "fabric_whip_flapping.wav", _ev_s("muscle_unlock"), gain=0.46, rate=0.76,
        bp=(350.0, 3200.0), dur=0.85, fade_in=0.06, fade_out=0.22,
    )

    pk = float(np.max(np.abs(buf)))
    if pk > 0.95:
        buf *= 0.95 / pk
        pk = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={pk:.2f}, 100% real CC0 Foley)", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
