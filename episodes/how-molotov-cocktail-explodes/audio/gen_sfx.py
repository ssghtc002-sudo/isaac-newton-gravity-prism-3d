"""gen_sfx.py — Real Studio Foley for Ep #21 Molotov Cocktail V2 (`studio_sfx_engine`, ZERO synth, <= 200 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import molotov_contract as C  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.18 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.12) / np.tanh(1.12)).astype(np.float32)
    pk_out = float(np.max(np.abs(buf)))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return pk_out


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Mode D twilight proving-yard wind bed + continuous burning cotton wick crackle across Beat 1
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.020, lo=90.0, hi=950.0, fade_s=0.35, rate=0.72)
    place_bed(buf, "fire_crackle_loop.wav", 0.04, _t("bottle_toss") + 0.10, gain=0.38, lo=160.0, hi=8200.0, fade_s=0.14, rate=1.04)

    # Beat 1A: Macro wick flame bloom & crisp burning cloth hook (f=4)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.24, "hp": 180.0, "dur": 0.85},
        {"name": "fire_crackle_loop.wav", "offset_ms": 15.0, "gain": 0.48, "rate": 1.10, "hp": 1200.0, "dur": 1.15},
    ], _t("wick_flame_hook"), master_gain=0.86, pan=0.0, reverb=0.10)

    # Beat 1B: Seamless direct transparent glass transition -> sloshing golden gasoline & vapor crowding O2
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.48, "rate": 1.20, "bp": (180.0, 2600.0), "dur": 0.55},
        {"name": "cc0_glass_tap.wav", "offset_ms": 12.0, "gain": 0.56, "rate": 1.32, "hp": 1400.0, "dur": 0.28},
        {"name": "underwater_bubbles.wav", "offset_ms": 60.0, "gain": 0.30, "rate": 0.92, "bp": (220.0, 1650.0), "dur": 2.10, "fade_in": 0.14, "fade_out": 0.22},
    ], _t("cutaway_open"), master_gain=0.82, pan=-0.04, reverb=0.12)

    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 0.92, "bp": (850.0, 6400.0), "dur": 2.85, "fade_in": 0.18, "fade_out": 0.25},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 40.0, "gain": 0.36, "rate": 0.84, "bp": (600.0, 4400.0), "dur": 2.40, "fade_in": 0.20, "fade_out": 0.25},
    ], _t("vapor_crowds_o2") - 0.10, master_gain=0.82, pan=0.0, reverb=0.10)

    place_foley(buf, "water_plunge_submerge.wav", _t("liquid_inert_beat"), gain=0.38, pan=-0.06, rate=1.08,
                bp=(200.0, 1850.0), dur=0.95, fade_in=0.06, fade_out=0.14, reverb=0.10)

    # Beat 1C: Vapor-air rule hiss -> flame trapped outside on wick -> glass seals solid
    place_foley(buf, "gas_hiss_pressurized.wav", _t("vapor_air_rule"), gain=0.38, pan=0.04, rate=1.08,
                bp=(1200.0, 6800.0), dur=1.65, fade_in=0.12, fade_out=0.20, reverb=0.10)

    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 1.28, "bp": (260.0, 4800.0), "dur": 0.78},
        {"name": "fire_crackle_loop.wav", "offset_ms": 10.0, "gain": 0.44, "rate": 1.12, "hp": 1400.0, "dur": 1.65},
    ], _t("flame_trapped_wick"), master_gain=0.86, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "cc0_glass_tap.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 1.18, "hp": 1200.0, "dur": 0.22},
        {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.48, "rate": 1.06, "hp": 260.0, "dur": 0.24},
    ], _t("cutaway_close"), master_gain=0.80, pan=0.05, reverb=0.10)

    # Beat 2A: Robotic proving-yard launcher toss whoosh + flaming bottle tail (f=834)
    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 1.06, "hp": 140.0, "dur": 0.36},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 18.0, "gain": 0.98, "rate": 1.12, "dur": 0.68},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 34.0, "gain": 0.76, "rate": 1.18, "hp": 200.0, "dur": 0.64},
    ], _t("bottle_toss"), master_gain=1.02, pan=-0.12, reverb=0.14)

    # Beat 2B: VIOLENT concrete bottle smash + heavy glass shatter + fuel splash + bullet-time sub drop (f=874)
    place_layered(buf, [
        {"name": "bottle_smash.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.98, "hp": 160.0},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 6.0, "gain": 1.10, "rate": 0.94, "hp": 580.0, "dur": 1.85},
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "hp": 1200.0},
        {"name": "water_splash_heavy.wav", "offset_ms": 14.0, "gain": 1.02, "rate": 0.92, "bp": (180.0, 4800.0), "dur": 1.55},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.96, "lp": 220.0, "dur": 0.95},
    ], _t("glass_shatter"), master_gain=1.08, pan=0.10, reverb=0.18)

    # Beat 2B-mid: 1/50x bullet-time radial fuel mist shear & cascading slow-mo glass shards (f=953)
    place_layered(buf, [
        {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.62, "bp": (320.0, 5600.0), "dur": 2.20, "fade_in": 0.06, "fade_out": 0.25},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 40.0, "gain": 0.62, "rate": 0.68, "hp": 1600.0, "dur": 1.90, "pan": 0.26},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 80.0, "gain": 0.66, "rate": 0.82, "bp": (1050.0, 7400.0), "dur": 2.40, "fade_in": 0.14, "fade_out": 0.28},
    ], _t("mist_atomize"), master_gain=0.96, pan=0.06, reverb=0.16)

    # Beat 2C: Evaporating droplets into oxygen-rich vapor cloud + eerie riser into 300ms silence (f=1157)
    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.88, "bp": (800.0, 6800.0), "dur": 2.65, "fade_in": 0.18, "fade_out": 0.22},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 40.0, "gain": 0.54, "rate": 0.78, "bp": (320.0, 3800.0), "dur": 2.55, "fade_in": 0.22, "fade_out": 0.22},
        {"name": "cinema_riser_tension.wav", "offset_ms": 220.0, "gain": 0.48, "rate": 1.08, "bp": (90.0, 2600.0), "dur": 2.18, "fade_in": 0.24, "fade_out": 0.08},
    ], _t("vapor_cloud_bloom"), master_gain=0.90, pan=0.0, reverb=0.14)

    # Beat 3A: Tumbling flaming rag grazes vapor halo -> flash-over ignition streak (f=1342)
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 1.08, "hp": 120.0, "dur": 1.25},
        {"name": "flamethrower_roar.wav", "offset_ms": 28.0, "gain": 0.80, "rate": 1.12, "bp": (180.0, 5200.0), "dur": 1.20, "fade_in": 0.04, "fade_out": 0.15},
        {"name": "fire_crackle_loop.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.05, "hp": 1400.0, "dur": 1.10},
    ], _t("wick_vapor_touch"), master_gain=1.00, pan=-0.06, reverb=0.16)

    # Beat 3B CLIMAX: COLOSSAL Molotov vapor WHOOMP concussion + roaring cauliflower fireball (f=1409)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.92, "sub_hz": 42.0, "sub_gain": 0.82},
        {"name": "flamethrower_roar.wav", "offset_ms": 10.0, "gain": 1.16, "rate": 0.88, "dur": 2.45, "fade_in": 0.02, "fade_out": 0.24},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 0.84, "dur": 1.65},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.86, "lp": 180.0, "dur": 1.35},
        {"name": "explosion_deep_boom.wav", "offset_ms": 18.0, "gain": 0.96, "rate": 0.90, "lp": 950.0, "dur": 2.20},
    ], _t("fireball_ignite"), master_gain=1.12, pan=0.0, reverb=0.22)

    # Beat 3B Payoff: Roaring clinging flames & sizzling burning fuel droplets across concrete wall (f=1453..1560)
    place_layered(buf, [
        {"name": "flamethrower_roar.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.96, "bp": (120.0, 4600.0), "dur": 1.72, "fade_in": 0.08, "fade_out": 0.22},
        {"name": "fire_crackle_loop.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.04, "hp": 600.0, "dur": 1.72, "fade_in": 0.06, "fade_out": 0.22},
        {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 0.40, "rate": 1.36, "hp": 1800.0, "dur": 1.45, "fade_in": 0.08, "fade_out": 0.24},
    ], _t("wall_gel_burn"), master_gain=0.96, pan=0.04, reverb=0.16)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Molotov V2 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
