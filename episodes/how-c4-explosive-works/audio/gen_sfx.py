"""gen_sfx.py — Studio Real-Foley SFX Engine for Ep S2-22 `how-c4-explosive-works` (ZERO synth, +/-0f C.EV, <= 220 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_SRC = EP_ROOT.parents[1] / "src"
for _p in (str(EP_ROOT / "src"), str(REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import c4_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _place_range_beds(buf: np.ndarray) -> None:
    """Ambient desert concrete proving-range wind bed + tight sub-molecular cutaway tension bed."""
    t_open, t_close = _ev_s("cutaway_open"), _ev_s("cutaway_close")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_open + 0.15, gain=0.042, lo=120.0, hi=960.0, fade_s=0.22)
    SFX.place_bed(buf, "underwater_rumble.wav", t_open - 0.08, t_close + 0.08, gain=0.045, lo=45.0, hi=280.0, fade_s=0.18)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_close - 0.10, C.DURATION_S, gain=0.048, lo=110.0, hi=1050.0, fade_s=0.22)


def _place_beat1_torch_and_wax(buf: np.ndarray) -> None:
    """Beat 1: Propane blowtorch piezo ignition + roaring blue jet -> calm waxy candle crackle."""
    SFX.place_layered(
        buf,
        [
            {"name": "metal_latch_snap.wav", "offset_ms": 0, "gain": 0.72, "hp": 2200.0, "rate": 1.35, "dur": 0.12},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 12, "gain": 0.88, "bp": (180.0, 4800.0), "dur": 1.15},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 22, "gain": 0.56, "bp": (820.0, 6200.0), "dur": 1.92, "fade_out": 0.24},
            {"name": "flamethrower_roar.wav", "offset_ms": 28, "gain": 0.44, "bp": (160.0, 1450.0), "dur": 1.85, "fade_out": 0.28},
        ],
        _ev_s("torch_ignite"),
        master_gain=0.92,
        pan=0.10,
        reverb=0.08,
    )
    SFX.place_bed(
        buf,
        "fire_crackle_loop.wav",
        _ev_s("wax_burn_calm"),
        _ev_s("wax_burn_calm") + 1.52,
        gain=0.38,
        lo=220.0,
        hi=5400.0,
        fade_s=0.16,
    )


def _place_beat2_hammer_and_lattice(buf: np.ndarray) -> None:
    """Beat 2: Heavy robotic sledgehammer swing, massive non-detonating putty/steel impact & RDX lattice cutaway."""
    SFX.place_foley(
        buf, "cinema_whoosh_fast.wav", _ev_s("hammer_swing_start"),
        gain=0.78, pan=-0.22, rate=0.74, bp=(140.0, 2200.0), dur=0.90, fade_in=0.04, fade_out=0.12, reverb=0.08,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "punch_hit_heavy.wav", "offset_ms": 0, "gain": 1.18, "lp": 1600.0, "sub_hz": 48.0, "sub_gain": 0.80},
            {"name": "metal_impact_clang.wav", "offset_ms": 3, "gain": 0.96, "rate": 0.86, "bp": (260.0, 5800.0), "dur": 0.95},
            {"name": "concrete_crush.wav", "offset_ms": 8, "gain": 0.72, "lp": 1150.0, "dur": 0.65},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0, "gain": 0.78, "lp": 135.0, "dur": 0.46},
            {"name": "debris_fall_dirt.wav", "offset_ms": 42, "gain": 0.38, "hp": 480.0, "dur": 0.58, "pan": 0.18},
        ],
        _ev_s("hammer_impact"),
        master_gain=1.08,
        pan=0.04,
        reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "pneumatic_release.wav", "offset_ms": 0, "gain": 0.42, "bp": (320.0, 4200.0), "dur": 0.55},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 15, "gain": 0.48, "rate": 1.15, "bp": (180.0, 2800.0), "dur": 0.62},
        ],
        _ev_s("cutaway_open"),
        master_gain=0.72,
        reverb=0.12,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "sonar_ping.wav", "offset_ms": 0, "gain": 0.34, "rate": 0.72, "bp": (160.0, 1400.0), "dur": 1.40},
            {"name": "cinema_riser_tension.wav", "offset_ms": 120, "gain": 0.28, "lp": 1200.0, "dur": 1.85},
        ],
        _ev_s("molecules_vibrate"),
        master_gain=0.72,
        reverb=0.16,
    )


def _place_beat3_cap_and_shockwave(buf: np.ndarray) -> None:
    """Beat 3: Blasting cap click -> electric spark (alone in 300ms BGM mute) -> 8,092 m/s supersonic wave & bond shatter."""
    SFX.place_layered(
        buf,
        [
            {"name": "mud_squelch.wav", "offset_ms": 0, "gain": 0.42, "bp": (180.0, 1400.0), "dur": 0.22},
            {"name": "metal_latch_snap.wav", "offset_ms": 42, "gain": 1.12, "rate": 1.08, "hp": 450.0},
            {"name": "gun_click_sear.wav", "offset_ms": 50, "gain": 0.85, "hp": 1400.0},
        ],
        _ev_s("cap_insert_click"),
        master_gain=0.96,
        pan=-0.06,
        reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "electric_spark_zap.wav", "offset_ms": 0, "gain": 1.24, "hp": 800.0},
            {"name": "electric_taser_arc.wav", "offset_ms": 20, "gain": 0.90, "hp": 1400.0, "dur": 0.56},
        ],
        _ev_s("blasting_cap_spark"),
        master_gain=1.06,
        pan=0.05,
        reverb=0.10,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "railgun_em_discharge.wav", "offset_ms": 0, "gain": 1.18, "hp": 160.0},
            {"name": "explosion_crack_c4.wav", "offset_ms": 4, "gain": 1.06, "hp": 240.0, "dur": 0.92},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0, "gain": 0.90, "lp": 125.0, "dur": 0.68},
        ],
        _ev_s("shockwave_launch"),
        master_gain=1.12,
        reverb=0.14,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "railgun_em_discharge.wav", "offset_ms": 0, "gain": 0.86, "rate": 0.78, "pan": -0.45, "dur": 1.35},
            {"name": "explosion_concussion.wav", "offset_ms": 95, "gain": 0.78, "bp": (160.0, 3400.0), "pan": 0.35, "dur": 1.45},
            {"name": "cinema_riser_tension.wav", "offset_ms": 180, "gain": 0.52, "hp": 220.0, "dur": 1.80},
        ],
        _ev_s("shockwave_8092_rip"),
        master_gain=0.98,
        reverb=0.14,
    )
    t_bnd = _ev_s("bonds_snap_cascade")
    for idx, (off_s, pan_i, rate_i) in enumerate(((0.00, -0.45, 1.18), (0.07, -0.22, 1.05), (0.14, 0.0, 0.96), (0.22, 0.24, 1.12), (0.31, 0.44, 0.90))):
        SFX.place_layered(
            buf,
            [
                {"name": "glass_crack_impact.wav", "offset_ms": 0, "gain": 0.72 * (0.93 ** idx), "rate": rate_i, "hp": 1200.0, "dur": 0.22},
                {"name": "electric_spark_zap.wav", "offset_ms": 8, "gain": 0.48 * (0.92 ** idx), "rate": rate_i * 1.1, "hp": 1800.0, "dur": 0.16},
            ],
            t_bnd + off_s,
            master_gain=0.88,
            pan=pan_i,
            reverb=0.12,
        )
    SFX.place_foley(buf, "glass_shatter_heavy.wav", t_bnd + 0.08, gain=0.68, hp=950.0, dur=0.75, reverb=0.14)
    SFX.place_foley(buf, "metal_latch_snap.wav", _ev_s("cutaway_close"), gain=0.58, rate=0.92, reverb=0.08)


def _place_beat4_detonation_and_shear(buf: np.ndarray) -> None:
    """Beat 4: Colossal C-4 brisance detonation boom, concrete pulverization, steel I-beam shear & rubble rain."""
    SFX.place_layered(
        buf,
        [
            {"name": "explosion_crack_c4.wav", "offset_ms": 0, "gain": 1.38},
            {"name": "flashbang_bang.wav", "offset_ms": 6, "gain": 0.74, "hp": 850.0, "dur": 0.72},
            {"name": "explosion_deep_boom.wav", "offset_ms": 14, "gain": 1.42, "sub_hz": 42.0, "sub_gain": 0.98},
            {"name": "explosion_concussion.wav", "offset_ms": 44, "gain": 1.18, "dur": 2.40},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0, "gain": 0.98, "lp": 115.0, "dur": 1.45},
            {"name": "concrete_crush.wav", "offset_ms": 38, "gain": 0.96, "pan": -0.18, "dur": 1.55},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 72, "gain": 0.86, "rate": 0.64, "lp": 1900.0, "dur": 1.75},
            {"name": "debris_fall_dirt.wav", "offset_ms": 240, "gain": 0.74, "pan": 0.24, "dur": 1.85},
        ],
        _ev_s("c4_detonation_boom"),
        master_gain=1.22,
        reverb=0.22,
    )
    SFX.place_layered(
        buf,
        [
            {"name": "metal_tear_rupture.wav", "offset_ms": 0, "gain": 1.32, "pan": -0.16},
            {"name": "metal_impact_clang.wav", "offset_ms": 16, "gain": 1.08, "rate": 0.72, "pan": 0.22},
            {"name": "ship_hull_groan.wav", "offset_ms": 38, "gain": 0.68, "bp": (110.0, 1650.0), "dur": 1.35},
            {"name": "concrete_crush.wav", "offset_ms": 170, "gain": 0.88, "pan": -0.28, "dur": 1.25},
            {"name": "metal_clank_heavy.wav", "offset_ms": 560, "gain": 0.96, "rate": 0.84, "pan": -0.34},
            {"name": "metal_clank_heavy.wav", "offset_ms": 720, "gain": 0.92, "rate": 0.78, "pan": 0.36},
            {"name": "debris_fall_dirt.wav", "offset_ms": 420, "gain": 0.72, "pan": 0.14, "dur": 1.95},
        ],
        _ev_s("steel_beam_shear"),
        master_gain=1.12,
        reverb=0.18,
    )


def build_sfx_stem(out_wav: Path) -> Path:
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    _place_range_beds(buf)
    _place_beat1_torch_and_wax(buf)
    _place_beat2_hammer_and_lattice(buf)
    _place_beat3_cap_and_shockwave(buf)
    _place_beat4_detonation_and_shear(buf)

    buf = (np.tanh(buf * 1.12) / np.tanh(1.12)).astype(np.float32)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(buf * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_sfx] Wrote {out_wav.name} via studio_sfx_engine ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
